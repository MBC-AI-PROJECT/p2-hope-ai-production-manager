"""Offline Chain A coordinator. All native agents run in separate processes."""
import asyncio
from copy import deepcopy
from agent_runtime import canonical_hash, identifier
from producer_runtime_fixtures import load_case
from .contracts import (CommonContext, IntegrationError, require, validate_input,
                        map_communication, validate_producer, record_selection)
from .process import WorkerSession


def fixture_input(index=1):
    inp = load_case(index)['input']
    # Explicit synthetic scenario precondition, NOT a Backend state transition.
    # The released original fixture remains byte-identical on disk.
    if index == 1:
        inp['project']['status'] = 'planning'
    return inp


class IntegrationHost:
    def __init__(self, *, worker_timeout=20):
        self.worker_timeout = worker_timeout
        self.sessions = []
        self.cache = {}
        self.lock = asyncio.Lock()
        self.launch_count = 0

    context_for = staticmethod(lambda inp: CommonContext.from_input(inp).to_dict())
    record_selection = staticmethod(record_selection)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def close(self):
        for session in self.sessions:
            await session.close()

    async def worker(self, agent):
        session = WorkerSession(agent, timeout=self.worker_timeout)
        await session.start()
        self.sessions.append(session)
        self.launch_count += 1
        return session

    async def run(self, inp, *, key, context=None):
        try:
            identifier(key, maximum=128)
            context = self.context_for(inp) if context is None else deepcopy(context)
            digest = canonical_hash({'input': inp, 'context': context})
        except Exception:
            raise IntegrationError('NATIVE_INPUT_INVALID') from None
        async with self.lock:
            if key in self.cache:
                old, result = self.cache[key]
                require(old == digest, 'IDEMPOTENCY_CONFLICT')
                require(result is not None, 'OUTCOME_UNKNOWN_NO_RETRY')
                return deepcopy(result)
            validate_input(inp, context)
            self.cache[key] = (digest, None)
            self.current_trace, self.current_counts = [], {}
            try:
                result = await self._chain(deepcopy(inp), context, key)
            except asyncio.CancelledError:
                self.cache[key] = (digest, {'state': 'OUTCOME_UNKNOWN', 'error': 'CANCELLED_AFTER_START'})
                await self.close()
                raise
            except IntegrationError as exc:
                result = {'state': exc.state, 'error': exc.code,
                          'trace': deepcopy(self.current_trace), 'counts': deepcopy(self.current_counts)}
            except Exception:
                result = {'state': 'OUTCOME_UNKNOWN', 'error': 'INTEGRATION_INTERNAL_ERROR',
                          'trace': deepcopy(self.current_trace), 'counts': deepcopy(self.current_counts)}
            finally:
                await self.close()
            self.cache[key] = (digest, deepcopy(result))
            return result

    async def _chain(self, inp, context, key):
        counts = {'communication': 0, 'pm': 0, 'producer': 0, 'estimator': 0,
                  'external_llm': 0, 'backend_mutations': 0}
        trace = []
        self.current_trace, self.current_counts = trace, counts
        comm = await self.worker('communication')
        reply = await comm.call('analyze', {'input': inp, 'key': key})
        communication = reply['native'];trace.append(reply['trace']);counts['communication'] += 1
        require(communication['diagnostics']['llm_called'] is False and
                communication['diagnostics']['backend_called'] is False and
                communication['diagnostics']['writes_performed'] is False, 'EXTERNAL_CALL_FORBIDDEN')
        mapped = map_communication(inp, communication)
        project = deepcopy(inp['project'])
        # Project detail -> PM Project projection; do not invent a Backend transition.
        project.pop('contract', None);project.pop('contract_id', None)
        snapshot = {'project': project, 'snapshot_id': context['snapshot_id'],
                    'source_refs': communication['analysis']['source_email_ids'], 'current_plan_version_id': None}
        event = {'kind': 'inquiry', 'event_id': key, 'project_id': context['project_id'],
                 'project_revision': context['project_revision'], 'snapshot_id': context['snapshot_id']}
        pm = await self.worker('pm')
        reply = await pm.call('init', {'snapshot': snapshot, 'event': event})
        counts['pm'] += 1;trace.append(reply['trace'])
        pm_result = reply['native']
        if mapped is None:
            return {'state': 'BLOCKED', 'reason': 'MISSING_REQUIREMENTS', 'communication': communication,
                    'pm': pm_result['snapshot'], 'counts': counts, 'trace': trace}
        assignments = [a for a in pm_result['assignments'] if a['agent'] == 'producer']
        require(len(assignments) == 1 and pm_result['snapshot']['status'] == 'waiting_producer', 'PM_ASSIGNMENT_REQUIRED')
        assignment = assignments[0]['payload']
        require(assignment['project_revision'] == context['project_revision'] and
                assignment['snapshot_id'] == context['snapshot_id'] and
                assignment['requirements'] == mapped['project']['requirements'], 'HANDOFF_MISMATCH')
        producer_worker = await self.worker('producer')
        reply = await producer_worker.call('preview', {'input': mapped, 'context': self.context_for(mapped)})
        producer = reply['native'];trace.append(reply['trace']);counts['producer'] += 1
        validate_producer(producer, mapped)
        reply = await pm.call('producer_result', {'producer': producer, 'input': mapped,
            'event': {**event, 'kind': 'producer_result', 'event_id': key + '-producer'}})
        counts['pm'] += 1
        trace.append(reply['trace'])
        for entry in trace:
            entry['correlation_id'] = key
        require(reply['native']['snapshot']['status'] == 'waiting_review', 'PM_REVIEW_GATE_REQUIRED')
        return {'state': 'REVIEW_REQUIRED', 'communication': communication, 'producer': producer,
                'pm': reply['native']['snapshot'], 'counts': counts, 'trace': trace,
                'backend_saved': False, 'estimator_dispatched': False,
                'mode': 'offline_fixture', 'durability': 'PROCESS_LOCAL_ONLY'}
