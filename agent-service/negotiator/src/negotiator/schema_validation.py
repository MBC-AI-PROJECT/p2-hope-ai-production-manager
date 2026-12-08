"""로컬 Draft 2020-12 검증. 외부 참조 자동 조회는 금지한다."""
import json
import math
import re
from datetime import datetime, date
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

BASE = Path(__file__).resolve().parents[2]
OPENAPI_NAME = 'P2_BE_OpenAPI_20261204_v0.12-candidate.json'
OPENAPI_SHA256 = '7c93c40d85dbbf4ad2bbb2c7b478513a90c9a8435ac8e044a5fa56a43b5dc7b8'
BACKEND_SCHEMAS = {
    'B04':'Success_ProjectDetail_', 'B06':'Success_Page_Email__',
    'B16':'Success_Page_Estimate__', 'B17':'Success_EstimateDetail_',
    'B21':'Success_Page_Approval__', 'B12':'Success_SearchResponse_',
    'candidateProductionPlanList':'Success_Page_PlanReceipt__',
    'candidateProductionPlanDetail':'Success_PlanDetail_',
}
ALIASES = {'input':'Input','output':'Output','context':'ContextBundle',
    'supporting-record':'SupportingRecord','review':'HumanReviewRecord',
    'review-binding':'ReviewBinding','handoff':'PMHandoff','journal':'JournalRecord',
    'manifest':'ReferenceManifest','trust-anchor':'TrustAnchor','run-context':'RunContext'}

FORMAT_CHECKER = FormatChecker()

@FORMAT_CHECKER.checks('date-time', raises=(ValueError, TypeError))
def _rfc3339(value):
    if not isinstance(value, str): return True
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)', value): return False
    parsed = datetime.fromisoformat(value.upper().replace('Z', '+00:00'))
    return parsed.tzinfo is not None

@FORMAT_CHECKER.checks('date', raises=(ValueError, TypeError))
def _iso_date(value):
    if not isinstance(value, str): return True
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value): return False
    date.fromisoformat(value)
    return True

class SchemaError(ValueError):
    """잘못된 데이터, 고정 계약 누락 또는 로컬 참조 해석 실패."""

def _no_retrieve(uri):
    raise SchemaError('External reference retrieval is prohibited')

def _unique_pairs(pairs):
    out = {}
    for k,v in pairs:
        if k in out: raise SchemaError('Duplicate JSON key in schema document')
        out[k]=v
    return out

def _load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=_unique_pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(SchemaError('Nonfinite JSON number')))

def _json_value(value, depth=0):
    if depth > 32: raise SchemaError('Maximum JSON depth exceeded')
    if value is None or type(value) in (bool,int): return
    if type(value) is float:
        if not math.isfinite(value): raise SchemaError('Nonfinite number')
        return
    if type(value) is str:
        try: value.encode('utf-8')
        except UnicodeError as exc: raise SchemaError('Invalid Unicode scalar') from exc
        return
    if type(value) is list:
        for x in value: _json_value(x, depth+1)
        return
    if type(value) is dict:
        for k,v in value.items():
            if type(k) is not str: raise SchemaError('JSON object keys must be strings')
            _json_value(k, depth+1)
            _json_value(v, depth+1)
        return
    raise SchemaError('Unsupported JSON type')

@lru_cache(maxsize=1)
def _definitions():
    schema = _load(BASE/'schemas'/'defs.schema.json')
    Draft202012Validator.check_schema(schema)
    return schema

def _backend(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != OPENAPI_SHA256:
        raise SchemaError('Pinned OpenAPI raw SHA-256 mismatch')
    document = json.loads(raw, object_pairs_hook=_unique_pairs)
    # 고정 Backend 계약 안의 로컬 JSON Pointer만 해석한다.
    def walk(v):
        if isinstance(v,dict):
            for k,x in v.items():
                if k == '$ref':
                    if not isinstance(x,str) or not x.startswith('#/'):
                        raise SchemaError('Nonlocal Backend reference prohibited')
                    target=document
                    for part in x[2:].split('/'):
                        target=target[part.replace('~1','/').replace('~0','~')]
                walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    walk(document)
    return document

def _registry(openapi_path=None, need_backend=False):
    registry=Registry(retrieve=_no_retrieve).with_resource('urn:negotiator:defs',Resource.from_contents(_definitions()))
    if need_backend:
        path=Path(openapi_path) if openapi_path is not None else BASE/'references'/OPENAPI_NAME
        document=_backend(path)
        registry=registry.with_resource('urn:negotiator:backend',Resource.from_contents(document, default_specification=DRAFT202012))
    return registry

def _needs_backend(name):
    return name in ('ContextBundle','BackendRecord')

def _validate(schema,value,registry,label):
    _json_value(value)
    validator=Draft202012Validator(schema,registry=registry,format_checker=FORMAT_CHECKER)
    error=next(validator.iter_errors(value),None)
    if error is not None:
        # 오류 진단에 고객 본문이나 전체 payload를 노출하지 않는다.
        path='/'+'/'.join(str(x) for x in error.absolute_path)
        raise SchemaError(f'{label}: {error.validator} validation failed at {path}')

def validate(name: str, value: object, *, openapi_path=None) -> None:
    """내부 계약 하나를 검증한다. 업무 관계와 Hash는 별도 검증한다."""
    try:
        key=ALIASES.get(name,name)
        if key not in _definitions()['$defs']: raise SchemaError('Unknown schema name')
        _validate({'$ref':'urn:negotiator:defs#/$defs/'+key},value,
                  _registry(openapi_path,_needs_backend(key)),name)
    except SchemaError: raise
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as exc:
        raise SchemaError('Schema contract could not be validated') from exc
    except Exception as exc:
        raise SchemaError('Local schema resolution failed') from exc

def validate_backend(operation_id: str, payload: object, *, openapi_path=None) -> None:
    """고정 Mock 응답을 수정하지 않은 공식 참조로 검증한다."""
    try:
        if operation_id not in BACKEND_SCHEMAS: raise SchemaError('Unsupported Backend operation')
        schema={'$ref':'urn:negotiator:backend#/components/schemas/'+BACKEND_SCHEMAS[operation_id]}
        _validate(schema,payload,_registry(openapi_path,True),operation_id)
    except SchemaError: raise
    except Exception as exc:
        raise SchemaError('Backend contract could not be validated') from exc
