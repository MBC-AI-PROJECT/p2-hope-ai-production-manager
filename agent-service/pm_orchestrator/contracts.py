"""Read-only candidate contract validation. No network schema resolution."""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from agent_runtime import canonical_hash

FIXTURES = Path(__file__).parent / 'fixtures'


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding='utf-8-sig'))


OPENAPI = fixture('openapi.json')


def validate(value, name):
    root = dict(OPENAPI, **{'$ref': '#/components/schemas/' + name})
    Draft202012Validator(root, format_checker=FormatChecker()).validate(value)


def complete(project):
    validate(project, 'Project')
    r = project['requirements']
    keys = ('video_type', 'budget_krw', 'shoot_date', 'location_label', 'delivery_date', 'deliverable_spec')
    missing = [k for k in keys if r[k] is None or (isinstance(r[k], str) and not r[k].strip())]
    return sorted(set(missing + r['missing_fields']))


def fingerprint(snapshot):
    # Snapshot ID, requirements and evidence references bind the production inputs.
    # Project revision/status deliberately excluded: B29 changes them, not inputs.
    return canonical_hash({'project_id': snapshot['project']['project_id'],
                           'requirements': snapshot['project']['requirements'],
                           'snapshot_id': snapshot['snapshot_id'],
                           'source_refs': snapshot['source_refs']})


def copied(value):
    return deepcopy(value)
