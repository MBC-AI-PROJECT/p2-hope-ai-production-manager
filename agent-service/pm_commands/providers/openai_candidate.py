"""Responses API transport with manual tools. Paid requests require explicit approval."""
import asyncio
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
import json
import logging
import math
import re
import socket
import ssl
import time

import anyio
import httpcore2
import httpx2
import openai
from openai import AsyncOpenAI, DefaultAsyncHttpx2Client

from communication_agent import AgentError, unique_object
from model_adapter import ModelTurn, ToolCall

MODEL_ID = 'gpt-6.1-terra'
INPUT_USD = Decimal('0.000001')
OUTPUT_USD = Decimal('0.000005')


class OpenAIError(AgentError):
    def __init__(self, code):
        super().__init__(code, 'OpenAI adapter stopped: ' + code)


@dataclass
class ExperimentBudget:
    """Shared conservative reservations; not a provider billing cap. Never refund unknown charges."""
    max_requests: int = 20
    max_usd: float = .50
    requests: int = 0
    reserved_usd: Decimal = Decimal('0')
    halted: bool = False

    def __post_init__(self):
        if type(self.max_requests) is not int or not 1 <= self.max_requests <= 20:
            raise ValueError('Request budget must be 1..20')
        if isinstance(self.max_usd, bool) or not math.isfinite(self.max_usd) or not 0 < self.max_usd <= .50:
            raise ValueError('Budget must be positive and <= USD 0.50')

    def reserve(self, input_bound, output_bound):
        cost = Decimal(input_bound) * INPUT_USD + Decimal(output_bound) * OUTPUT_USD
        if self.halted or self.requests >= self.max_requests or self.reserved_usd + cost > Decimal(str(self.max_usd)):
            self.halted = True
            raise OpenAIError('COST_OR_CALL_LIMIT')
        self.requests += 1
        self.reserved_usd += cost
        return cost


def strict_schema(schema):
    """Transport-only strict subset. Preserve full local Schema validation in Harness."""
    allowed = {'type', 'properties', 'required', 'additionalProperties', 'items', '$defs', '$ref',
               'enum', 'anyOf', 'description', 'format', 'pattern', 'minimum', 'maximum', 'minItems', 'maxItems'}
    def visit(node):
        if isinstance(node, list):
            return [visit(value) for value in node]
        if not isinstance(node, dict):
            return node
        result = {}
        for key, value in node.items():
            if key in ('properties', '$defs'):
                result[key] = {name: visit(prop) for name, prop in value.items()}
            elif key in allowed:
                result[key] = visit(value)
        if 'const' in node:
            result['enum'] = [node['const']]
        if result.get('type') == 'object' or 'properties' in result:
            properties = result.setdefault('properties', {})
            optional = set(properties) - set(node.get('required', []))
            for name in optional:
                properties[name] = {'anyOf': [properties[name], {'type': 'null'}]}
            result['required'] = list(properties)
            result['additionalProperties'] = False
        return result
    return visit(schema)


def create_client(api_key, *, approved=False):
    if not approved:
        raise OpenAIError('LIVE_NOT_APPROVED')
    if not isinstance(api_key, str) or not api_key.strip():
        raise OpenAIError('KEY_NOT_CONFIGURED')
    # Local experiment emits its own safe logs, not raw SDK/HTTP debug output.
    for name in ('openai', 'httpx2', 'httpcore2'):
        logging.getLogger(name).setLevel(logging.CRITICAL + 1)
    return AsyncOpenAI(api_key=api_key, max_retries=0, timeout=15,
                       base_url='https://api.openai.com/v1',
                       http_client=DefaultAsyncHttpx2Client(trust_env=False, follow_redirects=False, timeout=15))


def parse_arguments(raw):
    def invalid_constant(value):
        raise ValueError('Non-standard number')
    try:
        if not isinstance(raw, str) or len(raw.encode('utf-8')) > 4096:
            raise ValueError('Invalid arguments')
        value = json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_constant)
        if not isinstance(value, dict):
            raise ValueError('Arguments must be object')
        return value
    except (ValueError, TypeError, AgentError):
        raise OpenAIError('TOOL_ARGUMENTS_INVALID') from None


def safe_metadata_id(value):
    """Only bounded provider identifiers, never arbitrary response text/headers."""
    if value is None:
        return None
    return value if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:/-]{1,256}', value) else '[redacted]'


def safe_error_diagnostics(exc):
    """Allowlisted classifications only: never stringify an exception or export its payload."""
    known_types = {cls: cls.__name__ for cls in (
        TypeError, ValueError, RuntimeError, OSError, PermissionError, ConnectionRefusedError,
        ConnectionResetError, TimeoutError, asyncio.CancelledError, KeyboardInterrupt, SystemExit,
        socket.gaierror, ssl.SSLError, ssl.SSLCertVerificationError,
        anyio.EndOfStream, anyio.BrokenResourceError, anyio.ClosedResourceError)}
    for module, names in (
        (openai, ('APIError', 'APIStatusError', 'APIConnectionError', 'APITimeoutError',
                  'APIResponseValidationError', 'BadRequestError', 'AuthenticationError',
                  'PermissionDeniedError', 'NotFoundError', 'ConflictError',
                  'UnprocessableEntityError', 'RateLimitError', 'InternalServerError')),
        (httpx2, ('RequestError', 'ConnectError', 'ReadError', 'WriteError', 'CloseError',
                  'ConnectTimeout', 'ReadTimeout', 'WriteTimeout', 'PoolTimeout', 'ProxyError',
                  'LocalProtocolError', 'RemoteProtocolError', 'UnsupportedProtocol')),
        (httpcore2, ('ConnectError', 'ReadError', 'WriteError', 'ConnectTimeout', 'ReadTimeout',
                     'WriteTimeout', 'PoolTimeout', 'ProxyError', 'LocalProtocolError',
                     'RemoteProtocolError', 'UnsupportedProtocol')),
    ):
        known_types.update({getattr(module, name): name for name in names})
    allowed_codes = {'invalid_api_key', 'model_not_found', 'insufficient_quota', 'rate_limit_exceeded',
                     'invalid_request_error', 'unsupported_parameter', 'invalid_value', 'server_error', 'rate_limit'}
    category = 'local_error'
    if isinstance(exc, (asyncio.CancelledError, KeyboardInterrupt, SystemExit)):
        category = 'cancelled'
    elif isinstance(exc, openai.APIStatusError):
        category = 'http_status_error'
    elif isinstance(exc, openai.APIResponseValidationError):
        category = 'response_validation_error'
    elif isinstance(exc, (openai.APITimeoutError, httpx2.TimeoutException,
                          httpcore2.TimeoutException, TimeoutError)):
        category = 'timeout'
    elif isinstance(exc, (openai.APIConnectionError, httpx2.NetworkError, httpx2.ProxyError,
                          ssl.SSLError, socket.gaierror, ConnectionError)):
        category = 'connection_error'
    status = getattr(exc, 'status_code', None) if isinstance(exc, openai.APIError) else None
    code = getattr(exc, 'code', None) if isinstance(exc, openai.APIError) else None
    request_id = getattr(exc, 'request_id', None) if isinstance(exc, openai.APIStatusError) else None
    if request_id is not None and not (isinstance(request_id, str) and re.fullmatch(
            r'(?:req_[0-9a-fA-F]{32}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})', request_id)):
        request_id = '[redacted]'
    result = {'exception_type': known_types.get(type(exc), 'OtherException'), 'category': category,
              'cause_types': [], 'http_status': status if type(status) is int and 100 <= status <= 599 else None,
              'error_code': code if code is None or (isinstance(code, str) and code in allowed_codes) else '[redacted]',
              'request_id': request_id}
    current, seen = exc, set()
    while current is not None and id(current) not in seen and len(seen) < 6:
        seen.add(id(current))
        if current is not exc:
            result['cause_types'].append(known_types.get(type(current), 'OtherException'))
        for source, target in (('errno', 'errno'), ('winerror', 'winerror'), ('verify_code', 'ssl_verify_code')):
            value = getattr(current, source, None) if isinstance(current, OSError) else None
            if target not in result and type(value) is int and -(2 ** 31) <= value < 2 ** 31:
                result[target] = value
        current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
    return result


class OpenAIAdapter:
    provider = 'openai'

    def __init__(self, *, client, model=MODEL_ID, approved=False, offline=False, budget=None, request_gate=None):
        if model != MODEL_ID:
            raise OpenAIError('MODEL_NOT_APPROVED')
        if offline and isinstance(client, AsyncOpenAI):
            raise OpenAIError('REAL_CLIENT_IN_OFFLINE_MODE')
        self.client, self.model, self.approved = client, model, approved
        self.kind = 'sdk_mock' if offline else 'live'
        self.budget = budget or ExperimentBudget()
        self.request_gate = request_gate
        self.history, self.responses, self.usage, self.pending = [], [], [], []
        self.request_metadata = []
        self.request_count, self.consumed = 0, 0
        self.finished, self.prefix = False, None

    async def complete(self, context, tools, *, max_output_tokens):
        if self.kind == 'live' and not self.approved:
            raise OpenAIError('LIVE_NOT_APPROVED')
        if self.finished or self.budget.halted:
            raise OpenAIError('ADAPTER_FINISHED')
        if type(max_output_tokens) is not int or not 1 <= max_output_tokens <= 2048:
            raise OpenAIError('TOKEN_LIMIT_INVALID')
        if len(tools) != 2 or {t['name'] for t in tools} != {'get_project', 'get_project_emails'}:
            raise OpenAIError('TOOL_NOT_ALLOWED')
        prefix = {key: deepcopy(context[key]) for key in ('request', 'system', 'output_schema')}
        prefix['tools'] = deepcopy(tools)
        if self.prefix is None:
            if context['messages']:
                raise OpenAIError('CONVERSATION_INVALID')
            self.prefix = prefix
            self.history = [{'role': 'user', 'content': json.dumps(
                {'task': 'Analyze project inquiry using the two read tools.', 'request': context['request']}, ensure_ascii=False)}]
        elif self.prefix != prefix:
            raise OpenAIError('CONVERSATION_INVALID')
        if self.pending:
            added = context['messages'][self.consumed:]
            if len(added) != 2 * len(self.pending):
                raise OpenAIError('CALL_ID_MISMATCH')
            for index, call in enumerate(self.pending):
                assistant, result = added[2 * index:2 * index + 2]
                if (assistant.get('role') != 'assistant' or result.get('role') != 'tool'
                    or any(m.get('call_id') != call.call_id or m.get('name') != call.name for m in (assistant, result))
                    or assistant.get('arguments') != call.arguments):
                    raise OpenAIError('CALL_ID_MISMATCH')
                self.history.append({'type': 'function_call_output', 'call_id': call.call_id,
                                     'output': json.dumps(result['content'], ensure_ascii=False, allow_nan=False)})
            self.consumed, self.pending = len(context['messages']), []
        elif len(context['messages']) != self.consumed:
            raise OpenAIError('CONVERSATION_INVALID')
        final_phase = {m['name'] for m in context['messages'] if m['role'] == 'tool'} == {
            'get_project', 'get_project_emails'}
        # Keep system/tools/schema unchanged to preserve Terra's reasoning prefix.
        request = dict(model=self.model, input=deepcopy(self.history), instructions=context['system'],
                       service_tier='default', store=False, stream=False, background=False,
                       include=['reasoning.encrypted_content'], reasoning={'effort': 'low'},
                       prompt_cache_options={'mode': 'explicit'}, max_output_tokens=max_output_tokens,
                       parallel_tool_calls=False, tool_choice='none' if final_phase else 'auto',
                       tools=[{'type': 'function', 'name': t['name'], 'description': t['description'],
                               'parameters': strict_schema(t['parameters']), 'strict': True} for t in tools],
                       text={'format': {'type': 'json_schema', 'name': 'communication_preview', 'strict': True,
                                        'schema': strict_schema(context['output_schema'])}})
        payload_bytes = len(json.dumps(request, ensure_ascii=False, allow_nan=False).encode('utf-8'))
        if payload_bytes > 65536:
            raise OpenAIError('CONTEXT_LIMIT')
        reservation = (await self.request_gate(self.client, request) if self.request_gate is not None
                       else self.budget.reserve(2 * payload_bytes + 4096, max_output_tokens))
        self.request_count += 1
        metadata = {'attempt': self.request_count, 'requested_model': self.model,
                    'response_model': None, 'response_id': None, 'request_id': None,
                    'response_status': 'awaiting_response',
                    'tool_result_call_ids_in_request': [safe_metadata_id(item['call_id']) for item in request['input']
                                                       if item.get('type') == 'function_call_output']}
        self.request_metadata.append(metadata)
        request_started = time.monotonic()
        try:
            response = await self.client.responses.create(**request)
        except BaseException as exc:
            self.budget.halted, self.finished = True, True
            metadata['response_status'] = 'transport_error'
            metadata['error_diagnostics'] = safe_error_diagnostics(exc)
            metadata['request_id'] = metadata['error_diagnostics']['request_id']
            if isinstance(exc, (asyncio.CancelledError, KeyboardInterrupt, SystemExit)):
                metadata['response_status'] = 'cancelled'
                raise
            raise OpenAIError('MODEL_TRANSPORT_ERROR') from None
        finally:
            metadata['elapsed_ms'] = round((time.monotonic() - request_started) * 1000)
        metadata.update(response_model=safe_metadata_id(getattr(response, 'model', None)),
                        response_id=safe_metadata_id(getattr(response, 'id', None)),
                        request_id=safe_metadata_id(getattr(response, '_request_id', None)),
                        response_status=safe_metadata_id(getattr(response, 'status', None)))
        self.responses.append(response)  # Full provider state stays in memory, not execution logs.
        usage = getattr(response, 'usage', None)
        if usage is None:
            self.budget.halted = True
            raise OpenAIError('USAGE_UNAVAILABLE')
        prompt, output = getattr(usage, 'input_tokens', None), getattr(usage, 'output_tokens', None)
        reasoning = getattr(getattr(usage, 'output_tokens_details', None), 'reasoning_tokens', None)
        cached = getattr(getattr(usage, 'input_tokens_details', None), 'cached_tokens', None)
        writes = getattr(getattr(usage, 'input_tokens_details', None), 'cache_write_tokens', None)
        if (any(type(n) is not int or n < 0 for n in (prompt, output, reasoning, cached, writes))
            or reasoning > output or cached + writes > prompt):
            self.budget.halted = True
            raise OpenAIError('USAGE_UNAVAILABLE')
        # output_tokens already INCLUDES reasoning; cached input deliberately charged at full price here.
        estimated = Decimal(prompt) * INPUT_USD + Decimal(output) * OUTPUT_USD
        self.usage.append({'input_tokens': prompt, 'output_tokens': output, 'reasoning_tokens': reasoning,
                           'cached_tokens': cached, 'cache_write_tokens': writes,
                           'estimated_usd': float(estimated), 'reserved_usd': float(reservation),
                           'pricing_verified': getattr(response, 'service_tier', None) == 'default' and not (writes or cached)})
        if self.request_gate is not None:
            self.request_gate.record_usage(self.usage[-1], metadata)
        if getattr(response, 'service_tier', None) != 'default':
            self.budget.halted = True
            raise OpenAIError('SERVICE_TIER_INVALID')
        if writes or cached:
            self.budget.halted = True
            raise OpenAIError('CACHE_POLICY_INVALID')
        if estimated > reservation or output > max_output_tokens:
            self.budget.halted = True
            raise OpenAIError('USAGE_BOUND_EXCEEDED')
        if getattr(response, 'status', None) != 'completed' or getattr(response, 'error', None):
            raise OpenAIError('MODEL_INCOMPLETE')
        outputs = getattr(response, 'output', None)
        if not outputs:
            raise OpenAIError('MODEL_INCOMPLETE')
        calls, texts = [], []
        for item in outputs:
            # Includes reasoning.encrypted_content, phase, item.id, call_id, provider metadata.
            self.history.append(item.model_dump(mode='json', exclude_none=True))
            if item.type == 'function_call':
                if not item.call_id:
                    raise OpenAIError('CALL_ID_MISSING')
                if getattr(item, 'status', None) not in (None, 'completed'):
                    raise OpenAIError('MODEL_INCOMPLETE')
                calls.append(ToolCall(item.call_id, item.name, parse_arguments(item.arguments)))
            elif item.type == 'message':
                if item.status != 'completed' or item.role != 'assistant':
                    raise OpenAIError('MODEL_INCOMPLETE')
                for part in item.content:
                    if part.type == 'refusal':
                        raise OpenAIError('MODEL_REFUSAL')
                    if part.type != 'output_text':
                        raise OpenAIError('MODEL_PROTOCOL_INVALID')
                    if getattr(item, 'phase', None) in (None, 'final_answer'):
                        texts.append(part.text)
            elif item.type != 'reasoning':
                raise OpenAIError('MODEL_PROTOCOL_INVALID')
        if calls:
            if final_phase:
                raise OpenAIError('TOOL_IN_FINAL_PHASE')
            self.pending = calls
            return ModelTurn(calls=calls)
        self.finished = True
        if not texts:
            raise OpenAIError('MODEL_INCOMPLETE')
        return ModelTurn(final=''.join(texts))
