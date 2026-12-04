"""Pure functions reused from Communication checkpoint; no SDK or network import."""

import json

from communication_agent import AgentError, unique_object

class OpenAIError(AgentError):
    def __init__(self, code):
        super().__init__(code, 'OpenAI adapter stopped: ' + code)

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

class GeminiError(AgentError):
    def __init__(self, code):
        super().__init__(code, 'Gemini adapter stopped: ' + code)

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
