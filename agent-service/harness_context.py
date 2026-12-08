"""Select input data only; never include FE view models or expected answers."""
from copy import deepcopy
from pathlib import Path

from communication_agent import AgentError, SCENARIOS, validate

PROMPT_VERSION = 'communication-0.1'
PROMPT = Path(__file__).with_name('prompts') / 'communication_v0.1.md'


def output_schema(agent_schema):
    definitions = {}

    def collect(node):
        if isinstance(node, dict):
            if '$ref' in node:
                name = node['$ref'].removeprefix('#/$defs/')
                if name not in definitions:
                    definitions[name] = deepcopy(agent_schema['$defs'][name])
                    collect(definitions[name])
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)
    properties = {'analysis_result': {'$ref': '#/$defs/AnalysisResult'},
                  'draft_preview': {'$ref': '#/$defs/DraftPreview'}}
    collect(properties)
    return {'type': 'object', 'properties': properties, 'required': list(properties),
            'additionalProperties': False, '$defs': definitions}


def prepare(package, scenario, request):
    from communication_harness import ToolRegistry
    schemas = deepcopy(package['schemas'])
    validate(request, schemas['agent_proposal'], '#/$defs/StartRunRequest')
    if scenario not in SCENARIOS or request['workflow'] != 'intake' or request['mode'] != 'demo':
        raise AgentError('INVALID_INPUT', 'Only demo intake is supported.')
    selected = package['scenarios'][scenario]['backend']
    inputs = {key: deepcopy(selected[key]) for key in ('project_response', 'emails_response')}
    registry = ToolRegistry(request, inputs, schemas)
    # No scenario name, expected answer, activity, FE state, or full package enters model context.
    context = {'system': PROMPT.read_text(encoding='utf-8'), 'prompt_version': PROMPT_VERSION,
               'request': deepcopy(request), 'messages': [],
               'output_schema': output_schema(schemas['agent_proposal'])}
    return context, registry
