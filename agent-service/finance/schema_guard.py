"""승인 Schema와 엄격한 JSON 경계."""
import hashlib
import json
from pathlib import Path

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker, validators

ROOT = Path(__file__).parent
StrictValidator = validators.extend(Draft202012Validator, type_checker=Draft202012Validator.TYPE_CHECKER.redefine('integer', lambda checker, value: type(value) is int))


class GuardError(ValueError):
    def __init__(self, code, status='REVIEW_REQUIRED'):
        self.code, self.status = code, status
        super().__init__(code)


def require(condition, code, status='REVIEW_REQUIRED'):
    if not condition:
        raise GuardError(code, status)


def strict_loads(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'DUPLICATE_JSON_KEY', 'REJECTED')
            result[key] = value
        return result
    def invalid(value):
        raise GuardError('NON_INTEGER_JSON_NUMBER', 'REJECTED')
    return json.loads(text, object_pairs_hook=pairs, parse_float=invalid, parse_constant=invalid)


def canonical_hash(value):
    return hashlib.sha256(rfc8785.dumps(value)).hexdigest()


def validate(schema, value, code='SCHEMA_INVALID'):
    errors = list(StrictValidator(schema, format_checker=FormatChecker()).iter_errors(value))
    require(not errors, code)


def finance_schema(name):
    return json.loads((ROOT / 'schemas' / (name + '.json')).read_text(encoding='utf-8'))


def official_schema(name):
    doc = json.loads((ROOT / 'references/official/P2_BE_OpenAPI_20261204_v0.14-candidate.json').read_text(encoding='utf-8-sig'))
    return {'$ref': '#/components/schemas/' + name, 'components': doc['components']}


def document(value):
    keys = ('document_version_id', 'target_id', 'target_version', 'content_hash', 'payment_snapshot_hash')
    result = {key: value.get(key) for key in keys}
    validate({'$ref': '#/$defs/Document', '$defs': finance_schema('input')['$defs']}, result, 'DOCUMENT_INVALID')
    return result


def scope(value, project, contract):
    require(value.get('project_id', project) == project and value.get('contract_id', contract) == contract, 'SCOPE_MISMATCH', 'BLOCKED')
