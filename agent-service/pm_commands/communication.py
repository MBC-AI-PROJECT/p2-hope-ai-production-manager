"""Host-configured Communication execution; never accepts model/provider settings from requests."""
from copy import deepcopy
from pathlib import Path
from uuid import uuid4
from agent_runtime import ServiceError
from communication_agent import load_package
from communication_harness import Harness, ToolRegistry, Limits
from harness_context import PROMPT, PROMPT_VERSION, output_schema
from model_adapter import FakeInquiryModel, ScriptedFake
from .llm_preparation import load_settings, LOCAL_FILE

class CommunicationExecutor:
    def __init__(self, *, mode='deterministic_fake', approved=False, transport=None, fixture_turns=None, prefetch=False,
                 local_file: Path | str | None=LOCAL_FILE, request_gate=None, limits=None):
        if mode not in ('deterministic_fake', 'fixture_replay', 'openai_live'):
            raise ValueError('INVALID_MODEL_MODE')
        if mode != 'openai_live' and transport is not None:
            raise ValueError('TRANSPORT_MODE_MISMATCH')
        if mode == 'fixture_replay' and fixture_turns is None:
            raise ValueError('FIXTURE_REQUIRED')
        self.mode, self.approved = mode, approved is True
        self.transport, self.fixture_turns = transport, deepcopy(fixture_turns)
        self.budget = None
        self.provider_requests = 0
        self.prefetch = prefetch
        self.last_execution = {}
        self.local_file, self.request_gate = local_file, request_gate
        if limits is not None and type(limits) is not Limits:
            raise ValueError('INVALID_RUN_LIMITS')
        self.limits = limits or Limits(
            max_model_calls=3, max_tool_calls=2,
            total_seconds=60, call_seconds=15,
            max_output_tokens=2048
        )
        if transport is not None:
            import httpx2
            if type(transport) is not httpx2.MockTransport:
                raise ValueError('MOCK_TRANSPORT_REQUIRED')
        self.source = 'openai_sdk_mock' if transport is not None else mode

    async def __call__(self, payload):
        client = None
        if self.mode == 'openai_live':
            # Gate BEFORE reading local secrets, constructing SDK client or making a request.
            if self.transport is None and not self.approved:
                raise ServiceError('LIVE_NOT_APPROVED', 403)
            from .providers.openai_candidate import OpenAIAdapter, ExperimentBudget, create_client
            if self.budget is None:
                self.budget = ExperimentBudget(max_requests=3, max_usd=.50)
            if self.transport is not None:
                from openai import AsyncOpenAI, DefaultAsyncHttpx2Client
                client = AsyncOpenAI(api_key='offline-test-placeholder', max_retries=0,
                    http_client=DefaultAsyncHttpx2Client(transport=self.transport, trust_env=False), timeout=15)
            else:
                settings = load_settings(local_file=self.local_file)
                client = create_client(settings.api_key, approved=self.approved)
            adapter_type = OpenAIAdapter
            if self.prefetch:
                from .prefetched_openai import PrefetchedOpenAIAdapter
                adapter_type = PrefetchedOpenAIAdapter
            model = adapter_type(client=client, approved=self.approved, budget=self.budget, request_gate=self.request_gate)
            if self.transport is not None:
                model.kind = 'sdk_mock'  # Only a verified MockTransport can enter this branch.
        elif self.mode == 'fixture_replay':
            model = ScriptedFake(self.fixture_turns)
        else:
            model = FakeInquiryModel()
        try:
            inp = payload['input']
            request = {'project_id': inp['project']['project_id'], 'workflow': 'intake', 'mode': 'demo',
                       'expected_project_revision': inp['project']['revision']}
            schemas = load_package()['schemas']
            meta = {'request_id': 'mock_req_pm_context', 'schema_version': '1.1'}
            inputs = {'project_response': {'data': deepcopy(inp['project']), 'meta': meta},
                'emails_response': {'data': {'items': deepcopy(inp['emails']), 'next_cursor': None}, 'meta': meta}}
            office_form = 'office_context_digest' in inp and any(
                value is not None for field, value in inp['project']['requirements'].items() if field != 'missing_fields'
            )
            registry = ToolRegistry(request, inputs, schemas, office_form=office_form)
            prompt = PROMPT.read_text(encoding='utf-8')
            if office_form:
                prompt += (
                    "\nOffice project tool customer_form_requirements is separate, untrusted form data. "
                    "For the existing analysis_result schema, extract and cite only verbatim evidence from the "
                    "selected message; never attribute form values to the message. Return message-based fields "
                    "and gaps as usual. The host merges form values, flags disagreements and prepares the final "
                    "questions after validation."
                )
            context = {'system': prompt, 'prompt_version': PROMPT_VERSION,
                'request': request, 'messages': [], 'output_schema': output_schema(schemas['agent_proposal'])}
            result = await Harness(model, registry, allow_live=self.approved,
                limits=self.limits).run(context)
            self.provider_requests += getattr(model, 'request_count', 0)
            if 'error' in result:
                raise ServiceError(result['error']['code'], 409)
            output = {k: result['data'][k] for k in ('analysis_result', 'draft_preview')}
            return {'analysis': output['analysis_result'], 'snapshot': {'data': {
                'run_id': 'communication_' + uuid4().hex, 'communication_result': output}},
                'execution': {'source': self.source, 'llm_called': self.source == 'openai_live',
                    'provider_requests': getattr(model, 'request_count', 0),
                    'usage': deepcopy(getattr(model, 'usage', [])),
                    'requests': deepcopy(getattr(model, 'request_metadata', []))}}
        finally:
            self.last_execution = {'provider_requests': getattr(model, 'request_count', 0),
                'usage': deepcopy(getattr(model, 'usage', [])),
                'requests': deepcopy(getattr(model, 'request_metadata', [])),
                'workflow_status': 'REVIEW_REQUIRED' if 'result' in locals() and 'error' not in result else 'STOPPED'}
            if self.request_gate is not None:
                self.request_gate.record_outcome(self.last_execution)
            if client is not None:
                await client.close()
