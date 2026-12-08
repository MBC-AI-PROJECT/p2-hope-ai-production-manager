"""Adapters invoke the released native implementations, not canned chain results."""
import asyncio
from copy import deepcopy
import os
from agent_runtime import canonical_hash
from .contracts import require, validate_producer
from .registry import resolve


class PendingDispatcher:
    """PM owns assignment; the host executes it in another worker process."""
    def __init__(self):
        self.calls = []

    def dispatch(self, agent, payload):
        require(agent in ('communication', 'producer'), 'ESTIMATOR_NOT_APPROVED')
        self.calls.append({'agent': agent, 'payload': deepcopy(payload)})
        return {'status': 'ACCEPTED'}


class NativeAdapter:
    def __init__(self, agent, *, scope='chain_a'):
        self.spec = resolve(agent, scope=scope)
        self.pm = None

    async def call(self, method, payload):
        if self.spec['agent'] == 'communication' and method == 'analyze':
            result = await self.communication(payload)
        elif self.spec['agent'] == 'producer' and method == 'preview':
            result = await self.producer(payload)
        elif self.spec['agent'] == 'pm' and method == 'reviewed_handoff':
            require(self.spec['scope'] == 'reviewed_fixture', 'SCOPE_NOT_ALLOWED')
            from .pm_review import reviewed_handoff
            result = reviewed_handoff(payload)
        elif self.spec['agent'] == 'estimator' and method == 'estimate':
            from .extended_native import run_estimator
            result = run_estimator(payload)
        elif self.spec['agent'] == 'verification' and method == 'verify':
            from .extended_native import run_verification
            result = run_verification(payload)
        elif self.spec['agent'] == 'pm':
            result = self.orchestrate(method, payload)
        else:
            raise ValueError('METHOD_NOT_ALLOWED')
        return {'native': result, 'trace': {**self.spec, 'cwd': 'agent-service',
                'import_root': 'agent-service', 'pid': os.getpid(),
                'method': method, 'result_digest': canonical_hash(result),
                'model_source': 'FakeInquiryModel regex extraction' if self.spec['agent'] == 'communication'
                    else 'P01 ScriptedFake model response; Native tool/validation executed' if self.spec['agent'] == 'producer'
                    else 'Native policy with explicit synthetic fixtures; no model', 'network_allowed': False}}

    async def communication(self, payload):
        from agent_service import AgentService
        from agent_runtime import Principal
        from backend_adapter import BackendAdapter
        from mock_backend import MockBackend
        inp = payload['input']
        mock = MockBackend()
        mock.project = deepcopy(inp['project'])
        mock.emails = deepcopy(inp['emails'])
        mock.project_id = inp['project']['project_id']
        backend = BackendAdapter(base_url='https://backend.example.invalid',
            read_token='offline-reader', project_ids={mock.project_id}, transport=mock.transport)
        principal = Principal('integration-communication', {mock.project_id}, {'read', 'run'})
        try:
            service = AgentService(backend)
            accepted = await service.start({'project_id': mock.project_id, 'workflow': 'intake',
                'mode': 'demo', 'expected_project_revision': mock.project['revision']}, principal, payload['key'])
            run_id = accepted['data']['run_id']
            result = await service.execute(run_id)
            diagnostic = await service.diagnostics(run_id, principal)
            require(result['data']['communication_result'] is not None, 'COMMUNICATION_FAILED')
            require(all(e['code'] == 'WORKFLOW_REVIEW_REQUIRED' for e in result['data']['errors']), 'COMMUNICATION_FAILED')
            return {'analysis': result['data']['communication_result']['analysis_result'],
                    'snapshot': result, 'diagnostics': diagnostic, 'mock_calls': mock.calls}
        finally:
            await backend.close()

    async def producer(self, payload):
        from agent_runtime import Principal, canonical_hash
        from producer_runtime import ProducerRuntime, HostContext
        from producer_runtime_tools import ProducerMockTools
        from producer_runtime_fixtures import scripted_plan, load_case
        inp, ctx = payload['input'], payload['context']
        require(ctx['input_digest'] == canonical_hash(inp), 'SNAPSHOT_CHANGED')
        # P01 stored model answer only. Native preflight/tools/validation still execute.
        case = load_case(1)
        case['input'] = deepcopy(inp)
        case['backend']['project_response']['data'] = deepcopy(inp['project'])
        case['backend']['emails_response']['data']['items'] = deepcopy(inp['emails'])
        host = HostContext(ctx['project_id'], ctx['project_revision'], ctx['snapshot_id'],
            deepcopy(inp['source_registry']), ctx['input_digest'],
            Principal('integration-producer', {ctx['project_id']}, {'producer:preview'}))
        runtime = ProducerRuntime(scripted_plan(case), ProducerMockTools(inp, case['backend']))
        result = await runtime.run(inp, host)
        validate_producer(result, inp)
        return result

    def orchestrate(self, method, payload):
        from agent_runtime import Principal
        from pm_orchestrator.adapters import MockBackendAdapter
        from pm_orchestrator.orchestrator import PMOrchestrator
        if method == 'init':
            require(self.pm is None, 'SESSION_ALREADY_INITIALIZED')
            self.backend = MockBackendAdapter(payload['snapshot'])
            self.dispatcher = PendingDispatcher()
            pid = payload['snapshot']['project']['project_id']
            self.pm = PMOrchestrator(self.backend, self.dispatcher,
                Principal('integration-pm', {pid}, {'read', 'run'}), mode='integration_fixture')
        elif method == 'producer_result':
            require(self.pm is not None, 'SESSION_NOT_INITIALIZED')
            validate_producer(payload['producer'], payload['input'])
            self.backend.producer_result = {'expected_disposition': 'REVIEW_REQUIRED',
                'request': payload['producer']['save_request'], 'save_receipt': None}
        elif method != 'handle':
            raise ValueError('METHOD_NOT_ALLOWED')
        require(self.pm is not None, 'SESSION_NOT_INITIALIZED')
        result = self.pm.handle(payload['event'])
        return {'snapshot': result, 'assignments': deepcopy(self.dispatcher.calls)}
