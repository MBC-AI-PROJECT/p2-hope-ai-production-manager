"""Gemini SDK transport. Network entry requires explicit approval; tests inject a stub."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
import json
import math

from google import genai
from google.genai import types

from communication_agent import AgentError
from model_adapter import ModelTurn, ToolCall

MODEL_ID = 'gemini-4-hydrogen'
INPUT_USD = Decimal('0.0000015')
OUTPUT_USD = Decimal('0.0000075')


class GeminiError(AgentError):
    def __init__(self, code):
        super().__init__(code, 'Gemini adapter stopped: ' + code)


@dataclass
class ExperimentBudget:
    """Conservative local reservation, NOT a provider-side billing guarantee.

    Reserve before sending. Keep reservations even after timeout/error (unknown charge).
    Share one instance across all cases. Never retry automatically.
    """
    max_requests: int = 20
    max_usd: float = 3.0
    requests: int = 0
    reserved_usd: Decimal = Decimal('0')
    halted: bool = False

    def __post_init__(self):
        if type(self.max_requests) is not int or not 1 <= self.max_requests <= 20:
            raise ValueError('Request budget must be 1..20')
        if isinstance(self.max_usd, bool) or not math.isfinite(self.max_usd) or not 0 < self.max_usd <= 3:
            raise ValueError('Budget must be positive and <= USD 3')

    def reserve(self, input_bound, output_bound):
        cost = Decimal(input_bound) * INPUT_USD + Decimal(output_bound) * OUTPUT_USD
        if self.halted or self.requests >= self.max_requests or self.reserved_usd + cost > Decimal(str(self.max_usd)):
            raise GeminiError('COST_OR_CALL_LIMIT')
        self.requests += 1
        self.reserved_usd += cost
        return cost


def provider_schema(schema):
    """Derive a transport subset; full original v0.2 validation remains in Harness."""
    defs = schema.get('$defs', {})
    allowed = {'type', 'properties', 'items', 'required', 'additionalProperties', 'enum',
               'anyOf', 'description', 'format', 'minimum', 'maximum', 'minItems', 'maxItems'}
    def visit(node, stack=()):
        if isinstance(node, list):
            return [visit(item, stack) for item in node]
        if not isinstance(node, dict):
            return node
        if '$ref' in node:
            name = node['$ref'].removeprefix('#/$defs/')
            if name in stack or name not in defs:
                raise GeminiError('OUTPUT_SCHEMA_INVALID')
            return visit(defs[name], stack + (name,))
        result = {}
        for key, value in node.items():
            if key == 'properties':
                result[key] = {name: visit(prop, stack) for name, prop in value.items()}
            elif key in allowed:
                result[key] = visit(value, stack)
        if 'const' in node:
            result['enum'] = [node['const']]
        return result
    return visit(schema)


def create_client(api_key, *, approved=False):
    if not approved:
        raise GeminiError('LIVE_NOT_APPROVED')
    if not api_key:
        raise GeminiError('KEY_NOT_CONFIGURED')
    # Fixed official endpoint, no environment-controlled alternative host or proxy.
    return genai.Client(api_key=api_key, vertexai=False, http_options=types.HttpOptions(
        api_version='v1', base_url='https://generativelanguage.googleapis.com', timeout=15000,
        retry_options=types.HttpRetryOptions(attempts=1),
        client_args={'trust_env': False}, async_client_args={'trust_env': False}))


class GeminiAdapter:
    def __init__(self, *, client, model=MODEL_ID, approved=False, offline=False, budget=None):
        if model != MODEL_ID:
            raise GeminiError('MODEL_NOT_APPROVED')
        # offline is dependency-injection testing only. Do not label a real SDK client offline.
        if offline and isinstance(client, genai.Client):
            raise GeminiError('REAL_CLIENT_IN_OFFLINE_MODE')
        self.client, self.model, self.approved = client, model, approved
        self.kind = 'sdk_mock' if offline else 'live'
        self.budget = budget or ExperimentBudget()
        self.history, self.responses, self.usage = [], [], []
        self.request_count = 0
        self.pending = []
        self.consumed = 0
        self.finished = False
        self.request = None

    async def complete(self, context, tools, *, max_output_tokens):
        if self.kind == 'live' and not self.approved:
            raise GeminiError('LIVE_NOT_APPROVED')
        if self.finished or self.budget.halted:
            raise GeminiError('ADAPTER_FINISHED')
        if type(max_output_tokens) is not int or not 1 <= max_output_tokens <= 2048:
            raise GeminiError('TOKEN_LIMIT_INVALID')
        if {t['name'] for t in tools} != {'get_project', 'get_project_emails'} or len(tools) != 2:
            raise GeminiError('TOOL_NOT_ALLOWED')
        if self.request is None:
            if context['messages']:
                raise GeminiError('CONVERSATION_INVALID')
            self.request = deepcopy(context['request'])
            self.history = [types.Content(role='user', parts=[types.Part.from_text(
                text=json.dumps({'task': 'Analyze project inquiry using the two read tools.',
                                 'request': self.request}, ensure_ascii=False))])]
        elif context['request'] != self.request:
            raise GeminiError('CONVERSATION_INVALID')
        if self.pending:
            added = context['messages'][self.consumed:]
            if len(added) != 2 * len(self.pending):
                raise GeminiError('CALL_ID_MISMATCH')
            parts = []
            for index, call in enumerate(self.pending):
                assistant, result = added[index * 2:index * 2 + 2]
                if (assistant.get('role') != 'assistant' or result.get('role') != 'tool'
                    or any(m.get('call_id') != call.call_id or m.get('name') != call.name for m in (assistant, result))
                    or assistant.get('arguments') != call.arguments):
                    raise GeminiError('CALL_ID_MISMATCH')
                parts.append(types.Part(function_response=types.FunctionResponse(
                    id=call.call_id, name=call.name, response=deepcopy(result['content']))))
            self.history.append(types.Content(role='user', parts=parts))
            self.consumed = len(context['messages'])
            self.pending = []
        elif len(context['messages']) != self.consumed:
            raise GeminiError('CONVERSATION_INVALID')
        final_phase = {m['name'] for m in context['messages'] if m['role'] == 'tool'} == {
            'get_project', 'get_project_emails'}
        config = types.GenerateContentConfig(
            system_instruction=context['system'], candidate_count=1, max_output_tokens=max_output_tokens,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            automatic_continuation=False,
            thinking_config=types.ThinkingConfig(thinking_level='low'),
            http_options=types.HttpOptions(timeout=15000, retry_options=types.HttpRetryOptions(attempts=1)))
        if final_phase:
            config.response_mime_type = 'application/json'
            config.response_json_schema = provider_schema(context['output_schema'])
        else:
            config.tools = [types.Tool(function_declarations=[types.FunctionDeclaration(
                name=t['name'], description=t['description'], parameters_json_schema=deepcopy(t['parameters'])) for t in tools])]
        payload_bytes = len(json.dumps({'contents': [c.model_dump(mode='json', exclude_none=True) for c in self.history],
            'config': config.model_dump(mode='json', exclude_none=True)}, ensure_ascii=False).encode('utf-8'))
        if payload_bytes > 65536:
            raise GeminiError('CONTEXT_LIMIT')
        # Text-only pessimistic accounting including signatures/schema; actual usage checked after response.
        input_bound = 2 * payload_bytes + 4096
        reservation = self.budget.reserve(input_bound, max_output_tokens)
        self.request_count += 1
        try:
            response = await self.client.aio.models.generate_content(model=self.model, contents=deepcopy(self.history), config=config)
        except BaseException as exc:
            # Cancellation and uncertain errors retain the reservation and stop this experiment.
            self.budget.halted = True
            self.finished = True
            import asyncio
            if isinstance(exc, (asyncio.CancelledError, KeyboardInterrupt, SystemExit)):
                raise
            raise GeminiError('MODEL_TRANSPORT_ERROR') from None
        self.responses.append(response)  # Includes opaque metadata; never serialize to logs.
        usage = response.usage_metadata
        if usage is None or usage.prompt_token_count is None or usage.candidates_token_count is None:
            self.budget.halted = True
            raise GeminiError('USAGE_UNAVAILABLE')
        token_values = [usage.prompt_token_count, usage.candidates_token_count,
                        usage.thoughts_token_count or 0, usage.tool_use_prompt_token_count or 0]
        if any(type(value) is not int or value < 0 for value in token_values):
            self.budget.halted = True
            raise GeminiError('USAGE_UNAVAILABLE')
        prompt, candidates, thoughts, tool_tokens = token_values
        estimated_cost = Decimal(prompt + tool_tokens) * INPUT_USD + Decimal(candidates + thoughts) * OUTPUT_USD
        self.usage.append({'prompt_tokens': prompt, 'candidate_tokens': candidates, 'thought_tokens': thoughts,
                           'tool_prompt_tokens': tool_tokens, 'estimated_usd': float(estimated_cost),
                           'reserved_usd': float(reservation)})
        if estimated_cost > reservation or candidates + thoughts > max_output_tokens:
            self.budget.halted = True
            raise GeminiError('USAGE_BOUND_EXCEEDED')
        if not response.candidates or len(response.candidates) != 1:
            raise GeminiError('MODEL_INCOMPLETE')
        candidate = response.candidates[0]
        if candidate.finish_reason != types.FinishReason.STOP or candidate.content is None:
            raise GeminiError('MODEL_INCOMPLETE')
        self.history.append(candidate.content.model_copy(deep=True))  # Preserve ALL parts and thought_signature.
        calls, texts = [], []
        for part in candidate.content.parts or []:
            if part.function_call is not None:
                call = part.function_call
                if not call.id:
                    raise GeminiError('CALL_ID_MISSING')
                calls.append(ToolCall(call.id, call.name, deepcopy(call.args)))
            elif part.text and not part.thought:
                texts.append(part.text)
        if calls:
            if final_phase:
                raise GeminiError('TOOL_IN_FINAL_PHASE')
            self.pending = calls
            return ModelTurn(calls=calls)
        self.finished = True
        if not texts:
            raise GeminiError('MODEL_INCOMPLETE')
        return ModelTurn(final=''.join(texts))
