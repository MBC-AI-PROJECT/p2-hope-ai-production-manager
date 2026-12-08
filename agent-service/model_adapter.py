"""Provider-neutral boundary. Only fake implementations are enabled in Phase 02."""
import asyncio
from copy import deepcopy
from dataclasses import dataclass, field
import json
import re
from typing import Protocol


@dataclass
class ToolCall:
    call_id: str
    name: str
    arguments: dict


@dataclass
class ModelTurn:
    calls: list[ToolCall] = field(default_factory=list)
    final: str | None = None


class ModelAdapter(Protocol):
    kind: str

    async def complete(self, context: dict, tools: list[dict], *, max_output_tokens: int) -> ModelTurn:
        """One async, cancellation-cooperative request; no hidden retries/tool execution.

        Future SDK adapters must preserve provider call IDs and thought/signature state,
        disable SDK automatic function execution, honor timeout/token caps, and normalize
        refusal/incomplete responses to errors. Never put credentials into context.
        """
        ...


class ScriptedFake:
    kind = 'fake'

    def __init__(self, turns, delay=0):
        self.turns = deepcopy(turns)
        self.delay = delay
        self.contexts = []

    async def complete(self, context, tools, *, max_output_tokens):
        self.contexts.append(deepcopy(context))
        await asyncio.sleep(self.delay)
        turn = self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        return turn


class FakeInquiryModel:
    """Deterministic test model, regex extraction from tool results, NEVER an LLM.

    Supports the supplied Korean synthetic syntax only. No stored expected outputs.
    This is a harness test double, not a production language-understanding fallback.
    """
    kind = 'fake'

    def __init__(self):
        self.contexts = []

    async def complete(self, context, tools, *, max_output_tokens):
        self.contexts.append(deepcopy(context))
        results = {m['name']: m['content']['data'] for m in context['messages'] if m['role'] == 'tool'}
        project_id = context['request']['project_id']
        for name, call_id in (('get_project', 'fake_project'), ('get_project_emails', 'fake_emails')):
            if name not in results:
                return ModelTurn(calls=[ToolCall(call_id, name, {'project_id': project_id})])
        project = results['get_project']
        emails = results['get_project_emails']['items']
        email = emails[0]
        patterns = {
            'video_type': ('subject', r'\[합성 문의\] (.+?) 제작'),
            'budget_krw': ('body', r'희망 예산 (\d+)원'),
            'shoot_date': ('body', r'(\d{4}-\d{2}-\d{2})부터'),
            'location_label': ('body', r'장소 ([A-Z0-9-]+)'),
            'delivery_date': ('body', r'(\d{4}-\d{2}-\d{2})까지'),
            'deliverable_spec': ('body', r'까지 (.+?) 납품'),
        }
        values, evidence = {}, []
        for name, (location, pattern) in patterns.items():
            match = re.search(pattern, email[location])
            values[name] = (int(match[1]) if name == 'budget_krw' else match[1]) if match else None
            if match:
                evidence.append({'field': name, 'source_type': 'email', 'source_id': email['email_id'],
                                 'json_pointer': '/' + location, 'excerpt': match[0]})
        missing = [key for key, value in values.items() if value is None]
        questions = [{'question_id': 'fake_question_' + key, 'field': key, 'kind': 'required_missing',
                      'text': '촬영 시작일을 알려주시겠어요?' if key == 'shoot_date' else key + ' 정보를 알려주세요.'}
                     for key in missing]
        analysis = {'result_version': '0.2', 'project_id': project_id, 'project_revision': project['revision'],
                    'source_email_ids': [e['email_id'] for e in emails],
                    'coverage': {'email_count': len(emails), 'complete': True, 'next_cursor': None},
                    'extracted_requirements': values, 'missing_fields': missing, 'field_evidence': evidence,
                    'conflicts': [], 'questions': questions, 'additional_details': [],
                    'outcome': 'needs_information' if missing else 'requirements_complete',
                    'next_action': 'ask_missing_information' if missing else 'review_reply_draft',
                    'stop_reason': 'READ_ONLY_ANALYSIS_PREVIEW'}
        body = '문의 감사합니다. 다음 희망 사항을 확인했습니다.\n' + '\n'.join(
            key + ': ' + str(value) for key, value in values.items() if value is not None)
        body += '\n' + '\n'.join(q['text'] for q in questions)
        body += '\n제작 가능 일정과 견적은 내부 검토 후 안내드리겠습니다.'
        draft = {'project_id': project_id, 'recipients': sorted({e['sender'] for e in emails}),
                 'subject': 'Re: ' + email['subject'], 'body': body, 'related_estimate_document_id': None}
        return ModelTurn(final=json.dumps({'analysis_result': analysis, 'draft_preview': draft}, ensure_ascii=False))
