r"""Offline reuse example only: no Producer business plan, LLM, network, or DB.

Run from agent-service: .\.venv\Scripts\python.exe -m examples.producer_module_probe
This local two-turn caller is not a replacement for the Communication Harness.
"""
import asyncio
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
import platform
import time

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from agent_runtime import MemoryRunStore, Principal, ServiceError, canonical_hash, identifier
from backend_adapter import BackendAdapter
from backend_registry import HttpToolRegistry
from communication_agent import AgentError, load_package, unique_object
from communication_harness import Limits, size
from mock_backend import MockBackend
from model_adapter import ModelTurn, ScriptedFake, ToolCall


PROJECT = 'PRJ-001'
OUTPUT_SCHEMA = {
    'type': 'object',
    'properties': {'project_id': {'const': PROJECT}, 'project_revision': {'const': 1},
                   'context_received': {'const': True}},
    'required': ['project_id', 'project_revision', 'context_received'],
    'additionalProperties': False,
}


def _reject(code):
    raise ServiceError(code)


def _invalid_constant(value):
    raise ValueError('Nonstandard JSON number')


async def run_probe(*, principal=None, model=None):
    """Prove interface wiring for one synthetic B04 read; never accept live adapters."""
    principal = principal or Principal('producer-probe', {PROJECT}, {'project:read'})
    principal.require(PROJECT, 'project:read')
    expected = {'project_id': PROJECT, 'project_revision': 1, 'context_received': True}
    if model is None:
        model = ScriptedFake([
            ModelTurn(calls=[ToolCall('probe_b04', 'get_project', {'project_id': PROJECT})]),
            ModelTurn(final=json.dumps(expected)),
        ])
    if type(model) is not ScriptedFake:
        _reject('OFFLINE_SCRIPTED_FAKE_REQUIRED')
    limits = Limits(max_model_calls=2, max_tool_calls=1, total_seconds=5,
                    call_seconds=2, max_output_tokens=128)
    mock = MockBackend()
    backend = BackendAdapter(base_url='https://backend.invalid', read_token='public-offline-placeholder',
                             project_ids={PROJECT}, transport=mock.transport,
                             principal_id=principal.principal_id)
    request = {'project_id': PROJECT, 'expected_project_revision': 1}
    registry = HttpToolRegistry(request, backend, load_package()['schemas'])
    tools = [tool for tool in registry.declarations if tool['name'] == 'get_project']
    context = {
        'system': 'Offline interface probe. Acknowledge retrieved project metadata only. '
                  'Do not produce a production plan, price, approval, or email.',
        'request': deepcopy(request), 'messages': [], 'output_schema': deepcopy(OUTPUT_SCHEMA),
    }
    initial_context = deepcopy(context)
    events, counts = [], {'model_calls': 0, 'tool_calls': 0}
    started = time.monotonic()

    async def complete():
        if counts['model_calls'] >= limits.max_model_calls:
            _reject('MODEL_CALL_LIMIT')
        if size(context) + size(tools) > limits.max_context_bytes:
            _reject('CONTEXT_LIMIT')
        counts['model_calls'] += 1
        return await asyncio.wait_for(model.complete(deepcopy(context), deepcopy(tools),
                                      max_output_tokens=limits.max_output_tokens), limits.call_seconds)

    async def two_turn_probe():
        turn = await complete()
        if not isinstance(turn, ModelTurn) or turn.final is not None or len(turn.calls) != 1:
            _reject('MODEL_PROTOCOL_INVALID')
        call = turn.calls[0]
        registry.check(call)
        # This example advertises and dispatches B04 only, even though the shared Registry supports B06.
        if call.name != 'get_project':
            _reject('TOOL_NOT_ALLOWED')
        identifier(call.call_id, maximum=256)
        principal.require(call.arguments['project_id'], 'project:read')
        if counts['tool_calls'] >= limits.max_tool_calls:
            _reject('TOOL_CALL_LIMIT')
        counts['tool_calls'] += 1
        events.append({'event': 'tool_request', 'call_id': call.call_id,
                       'name': call.name, 'arguments': deepcopy(call.arguments)})
        result = await asyncio.wait_for(registry.invoke(call), limits.call_seconds)
        context['messages'].extend([
            {'role': 'assistant', 'call_id': call.call_id, 'name': call.name,
             'arguments': deepcopy(call.arguments)},
            {'role': 'tool', 'call_id': call.call_id, 'name': call.name, 'content': deepcopy(result)},
        ])
        events.append({'event': 'tool_result', 'call_id': call.call_id,
                       'name': call.name, 'result': deepcopy(result)})
        final = await complete()
        if not isinstance(final, ModelTurn) or final.calls or not isinstance(final.final, str):
            _reject('MODEL_PROTOCOL_INVALID')
        if len(final.final.encode('utf-8')) > limits.max_output_bytes:
            _reject('OUTPUT_LIMIT')
        try:
            output = json.loads(final.final, object_pairs_hook=unique_object,
                                parse_constant=_invalid_constant)
            Draft202012Validator(OUTPUT_SCHEMA).validate(output)
        except (ValueError, TypeError, ValidationError):
            _reject('OUTPUT_INVALID')
        store = MemoryRunStore(max_runs=1)
        record = {'run_id': 'producer-probe', 'kind': 'offline_interface_example', 'payload': output}
        store.create(record)
        store.remember(principal.principal_id, 'producer-context-probe', 'probe-once', request, output)
        return {'status': 'PASS', 'output': output, 'stored_record': store.get('producer-probe'),
                'idempotent_replay': store.lookup(principal.principal_id, 'producer-context-probe',
                                                 'probe-once', request)}

    try:
        report = await asyncio.wait_for(two_turn_probe(), limits.total_seconds)
    except asyncio.TimeoutError:
        report = {'status': 'FAIL', 'error': {'code': 'TIME_LIMIT'}}
    except AgentError as error:
        report = {'status': 'FAIL', 'error': {'code': error.code}}
    finally:
        await backend.close()
    report.update({
        'scope': 'LOCAL_INTERFACE_EXAMPLE_NOT_PRODUCER_CONTRACT',
        'producer_business_quality': 'NOT_TESTED',
        'input': initial_context, 'input_hash': canonical_hash(initial_context),
        'tools': tools, 'model_contexts': deepcopy(model.contexts),
        'events': events, 'http_events': deepcopy(backend.events), 'mock_requests': deepcopy(mock.calls),
        'execution': {'kind': 'scripted_fake_mock_http', 'llm_called': False,
                      'backend_called': False, 'writes_performed': False, **counts,
                      'mock_http_calls': len(mock.calls), 'provider_requests': 0,
                      'token_usage': None, 'estimated_cost_usd': 0,
                      'elapsed_ms': round((time.monotonic() - started) * 1000),
                      'limits': asdict(limits)},
    })
    return report


def main():
    report = asyncio.run(run_probe())
    stamp = datetime.now().astimezone().strftime('%Y%m%dT%H%M%S%f%z')
    folder = Path(__file__).resolve().parents[1] / 'evidence' / ('producer-reuse-' + stamp)
    folder.mkdir(parents=True, exist_ok=False)
    report['runtime'] = {'python': platform.python_version(),
                         'command': r'.\.venv\Scripts\python.exe -m examples.producer_module_probe'}
    (folder / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'evidence': str(folder),
                      'model': 'ScriptedFake (not LLM)', 'mock_http_calls': report['execution']['mock_http_calls'],
                      'producer_business_quality': 'NOT_TESTED'}, ensure_ascii=False))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
