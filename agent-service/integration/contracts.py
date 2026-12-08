"""Host-owned context and native handoff checks; no business approvals."""
from copy import deepcopy
from dataclasses import dataclass, asdict
import json

from agent_runtime import canonical_hash, identifier
from producer_plan_mapper import PlanMapper


class IntegrationError(Exception):
    def __init__(self, code, *, state='BLOCKED'):
        self.code, self.state = code, state
        super().__init__(code)


def require(condition, code):
    if not condition:
        raise IntegrationError(code)


@dataclass(frozen=True)
class CommonContext:
    project_id: str
    project_revision: int
    snapshot_id: str
    input_digest: str
    mode: str = 'offline_fixture'

    @classmethod
    def from_input(cls, inp):
        return cls(inp['project']['project_id'], inp['project']['revision'],
                   inp['context']['snapshot_id'], canonical_hash(inp))

    def to_dict(self):
        return asdict(self)


def validate_input(inp, context):
    try:
        mapper = PlanMapper()
        mapper._validate(inp, mapper.producer_schema, '#/$defs/ProducerInput')
        expected = CommonContext.from_input(inp).to_dict()
        require(type(expected['project_revision']) is int, 'REVISION_INVALID')
        require(context == expected, 'STALE_CONTEXT_OR_SNAPSHOT')
        require(inp['project']['synthetic'] is True and all(e['synthetic'] is True for e in inp['emails']), 'SYNTHETIC_ONLY')
        require(inp['context']['expected_project_revision'] == expected['project_revision'], 'STALE_REVISION')
        require(inp['context']['project_id'] == expected['project_id'], 'PROJECT_MISMATCH')
        require(inp['context']['mode'] == 'demo' and inp['context']['transport'] == 'mock', 'OFFLINE_ONLY')
        require(not inp['human_decisions'], 'HUMAN_REVIEW_NOT_ACCEPTED_FROM_AGENT_INPUT')
    except IntegrationError:
        raise
    except Exception:
        raise IntegrationError('NATIVE_INPUT_INVALID') from None


def map_communication(inp, communication):
    analysis = communication['analysis']
    require(analysis['project_id'] == inp['project']['project_id'], 'PROJECT_MISMATCH')
    require(analysis['project_revision'] == inp['project']['revision'], 'STALE_REVISION')
    require(not analysis['conflicts'], 'REQUIREMENTS_CONFLICT')
    require(set(analysis['source_email_ids']) == {e['email_id'] for e in inp['emails']}, 'SOURCE_MISMATCH')
    if analysis['missing_fields']:
        return None
    require(all(inp['project']['requirements'][k] == v for k, v in analysis['extracted_requirements'].items()), 'REQUIREMENTS_CONFLICT')
    mapped = deepcopy(inp)
    mapped['communication_result'] = deepcopy(analysis)
    return mapped


def validate_producer(result, inp):
    require(result.get('status') == 'PASS', 'PRODUCER_FAILED')
    mapper = PlanMapper()
    try:
        mapper._validate(result['output'], mapper.producer_schema, '#/$defs/ProducerOutput')
        out = result['output']
        require(out['project_id'] == inp['project']['project_id'], 'PROJECT_MISMATCH')
        require(out['project_revision'] == inp['project']['revision'], 'STALE_REVISION')
        require(out['snapshot_id'] == inp['context']['snapshot_id'], 'SNAPSHOT_MISMATCH')
        require(result['disposition'] == 'REVIEW_REQUIRED' and out['handoff']['can_submit_estimate'] is False, 'APPROVAL_BYPASS')
        require(all(v == 0 for v in result['forbidden_calls'].values()), 'FORBIDDEN_NATIVE_CALL')
    except IntegrationError:
        raise
    except Exception:
        raise IntegrationError('NATIVE_OUTPUT_INVALID') from None


def record_selection(result, option, *, actor):
    require(actor == 'human', 'HUMAN_REQUIRED')
    require(result['state'] == 'REVIEW_REQUIRED', 'REVIEW_NOT_AVAILABLE')
    options = {o['option_id'] for o in result['producer']['output']['options']}
    require(option in options, 'OPTION_NOT_AVAILABLE')
    return {'selected_option_id': option, 'state': 'REVIEW_REQUIRED',
            'can_dispatch_estimator': False, 'backend_review_record': None,
            'notice': 'Local human selection intent only; authenticated Backend review and B29 required'}
