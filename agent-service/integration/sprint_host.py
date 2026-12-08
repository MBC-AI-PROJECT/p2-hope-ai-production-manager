"""Chain A plus an explicit separate, reviewed synthetic Estimator context."""
import asyncio
from copy import deepcopy
from agent_runtime import canonical_hash, identifier
from .host import IntegrationHost
from .contracts import IntegrationError, require
from .process import WorkerSession


class SprintHost(IntegrationHost):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.reviewed_cache = {}
        self.reviewed_lock = asyncio.Lock()

    async def extended_worker(self, agent):
        session = await WorkerSession(agent, timeout=self.worker_timeout, scope='reviewed_fixture').start()
        self.sessions.append(session)
        self.launch_count += 1
        return session

    async def run_offline(self, inp, *, key, reviewed=None):
        identifier(key, maximum=100)
        digest = canonical_hash({'input': inp, 'reviewed': reviewed})
        async with self.reviewed_lock:
            if key in self.reviewed_cache:
                previous, result = self.reviewed_cache[key]
                require(previous == digest, 'IDEMPOTENCY_CONFLICT')
                return deepcopy(result)
            unknown = {'state': 'OUTCOME_UNKNOWN', 'error': 'INTERRUPTED_NO_AUTOMATIC_RETRY'}
            self.reviewed_cache[key] = (digest, unknown)
            first = await self.run(inp, key=key + '-preview')
            if first['state'] != 'REVIEW_REQUIRED' or reviewed is None:
                self.reviewed_cache[key] = (digest, deepcopy(first))
                return first
            counts = {**first['counts'], 'verification': 0}
            trace = deepcopy(first['trace'])
            result = {'chain_a': first, 'counts': counts, 'trace': trace,
                'context_boundary': 'SEPARATE_APPROVED_SYNTHETIC_CONTEXT_NOT_PRODUCER_APPROVAL',
                'human_approval': {'approved': False, 'source': 'NOT_REQUESTED'},
                'durability': 'PROCESS_LOCAL_ONLY; RESTART_RECOVERY_NOT_SUPPORTED'}
            try:
                pm = await self.extended_worker('pm')
                counts['pm'] += 1
                reply = await pm.call('reviewed_handoff', {**deepcopy(reviewed), 'key': key + '-gate',
                    'preview_state': first['state'], 'preview_can_submit': first['producer']['output']['handoff']['can_submit_estimate']})
                gate = reply['native'];trace.append(reply['trace']);result['reviewed_pm'] = gate
                require(gate['context_digest'] == canonical_hash(reviewed['context']) and
                        gate['gate_digest'] == canonical_hash(reviewed['gate']), 'REVIEW_HANDOFF_CHANGED')
                estimator = await self.extended_worker('estimator')
                counts['estimator'] += 1
                reply = await estimator.call('estimate', {**deepcopy(reviewed), 'key': key + '-estimate'})
                estimated = reply['native'];trace.append(reply['trace']);result['estimator'] = estimated
                require(estimated['result']['status'] == 'MOCK_DRAFT_READY', 'ESTIMATOR_REVIEW_REQUIRED')
                verifier = await self.extended_worker('verification')
                counts['verification'] += 1
                reply = await verifier.call('verify', {'estimator': estimated, 'key': key + '-verify'})
                verified = reply['native'];trace.append(reply['trace']);result['verification'] = verified
                native = verified['result']
                require(native['diagnostic_status'] == 'PASS', 'VERIFICATION_REVIEW_REQUIRED')
                require(native['execution_enabled'] is False, 'APPROVAL_BYPASS')
                result.update(state='HUMAN_APPROVAL_REQUIRED', selected_option_id=reviewed['context']['selected_option_id'])
            except asyncio.CancelledError:
                result.update(state='OUTCOME_UNKNOWN', error='CANCELLED_AFTER_START')
                self.reviewed_cache[key] = (digest, deepcopy(result))
                raise
            except IntegrationError as exc:
                result.update(state=exc.state, error=exc.code)
            except Exception:
                result.update(state='OUTCOME_UNKNOWN', error='SPRINT_INTERNAL_ERROR')
            finally:
                await self.close()
            for item in trace:
                item['correlation_id'] = key
            self.reviewed_cache[key] = (digest, deepcopy(result))
            return result
