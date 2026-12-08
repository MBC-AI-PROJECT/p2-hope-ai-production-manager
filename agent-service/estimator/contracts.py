"""Read-only source schemas with strict Python integer and local-only references."""
from functools import lru_cache
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker, validators

ROOT = Path(__file__).resolve().parent
StrictValidator = validators.extend(
    Draft202012Validator,
    type_checker=Draft202012Validator.TYPE_CHECKER.redefine(
        'integer', lambda checker, instance: type(instance) is int),
)


class ContractError(ValueError):
    def __init__(self, code, message=None, *, missing_item_refs=()):
        super().__init__(message or code)
        self.code = code
        self.message = message or code
        self.missing_item_refs = list(missing_item_refs)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError('INVALID_INPUT', 'Duplicate JSON key')
        result[key] = value
    return result


def load_json(path):
    def reject_constant(value):
        raise ContractError('INVALID_INPUT', 'Non-finite JSON number')
    try:
        return json.loads(Path(path).read_text(encoding='utf-8-sig'),
                          object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, OSError) as exc:
        if isinstance(exc, ContractError):
            raise
        raise ContractError('INVALID_INPUT', 'JSON input unavailable or malformed') from exc


@lru_cache(maxsize=4)
def source(name):
    return load_json(ROOT / 'references' / name)


def validate(value, schema, code='INVALID_INPUT'):
    # All distributed schemas are local; never resolve an external schema over HTTP.
    def check_refs(node):
        if isinstance(node, dict):
            if '$ref' in node and not node['$ref'].startswith('#/'):
                raise ContractError(code, 'External schema reference forbidden')
            for child in node.values():
                check_refs(child)
        elif isinstance(node, list):
            for child in node:
                check_refs(child)
    check_refs(schema)
    error = next(StrictValidator(schema, format_checker=FormatChecker()).iter_errors(value), None)
    if error:
        # Do not echo raw data, email bodies, or credentials in diagnostics.
        location = '/'.join(map(str, error.absolute_path)) or '<root>'
        raise ContractError(code, f'Schema validation failed at {location}: {error.validator}')


def api_schema(name):
    return {'$ref': '#/components/schemas/' + name,
            'components': source('openapi-v0.7.json')['components']}


def producer_schema(name):
    schemas = source('producer-source.json')['schemas']
    return dict(schemas, **{'$ref': '#/$defs/' + name})


def validate_wire(operation, body):
    if operation not in ('B14', 'B15'):
        raise ContractError('TOOL_NOT_ALLOWED')
    validate(body, api_schema('CreateEstimate' if operation == 'B14' else 'ReviseEstimate'))
    if operation == 'B15' and (not body['change_reason'].strip() or '\x00' in body['change_reason']):
        raise ContractError('INVALID_INPUT', '수정 사유는 공백 또는 NUL일 수 없습니다.')


def validate_response(response):
    validate(response, api_schema('Success_EstimateCreated_'), 'BACKEND_RESPONSE_INVALID')
    if response['meta']['schema_version'] != '1.1':
        raise ContractError('BACKEND_RESPONSE_INVALID', 'Unexpected response schema version')


def validate_context(context):
    validate(context, load_json(ROOT / 'schemas' / 'context.json'))
    plan = context['plan']
    if context['source_kind'] == 'producer_output':
        validate(plan, producer_schema('ProducerOutput'))
    else:
        schema = load_json(ROOT / 'schemas' / 'raw-plan.json')
        schema['$defs'] = source('producer-source.json')['schemas']['$defs']
        validate(plan, schema)


def validate_result(result):
    validate(result, load_json(ROOT / 'schemas' / 'result.json'), 'OUTPUT_INVALID')
    return result
