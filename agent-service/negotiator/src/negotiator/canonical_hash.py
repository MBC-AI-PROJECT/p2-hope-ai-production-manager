"""엄격 JSON 경계와 용도별 RFC 8785 해시. Backend content_hash는 재계산하지 않는다."""
import hashlib
import json
import math
from decimal import Decimal
import rfc8785

VERSION = 'jcs-rfc8785.v1'
MAX_BYTES = 1024 * 1024
CONTEXT_MAX_BYTES = 10 * MAX_BYTES
MAX_SAFE_INTEGER = 9007199254740991
PURPOSES = frozenset(('request','context','record','manifest','review_binding','proposal','result'))

def _check(value, depth=0, max_depth=32):
    if isinstance(value, (dict,list)):
        if depth >= max_depth: raise ValueError('JSON_DEPTH_EXCEEDED')
        if isinstance(value,dict):
            for key,item in value.items():
                if not isinstance(key,str): raise ValueError('JSON_NON_STRING_KEY')
                _check(key,depth+1,max_depth)
                _check(item,depth+1,max_depth)
        else:
            for item in value: _check(item,depth+1,max_depth)
    elif isinstance(value,str):
        try: value.encode('utf-8',errors='strict')
        except UnicodeError as exc: raise ValueError('JSON_INVALID_UNICODE') from exc
    elif value is None or isinstance(value,bool): pass
    elif isinstance(value,int):
        if abs(value)>MAX_SAFE_INTEGER: raise ValueError('JSON_UNSAFE_INTEGER')
    elif isinstance(value,float):
        if not math.isfinite(value): raise ValueError('JSON_NON_FINITE_NUMBER')
    else: raise ValueError('JSON_UNSUPPORTED_TYPE')

def _float(token):
    exact=Decimal(token)
    value=float(token)
    if not math.isfinite(value): raise ValueError('JSON_NUMBER_OVERFLOW')
    if exact and value == 0:
        raise ValueError('JSON_NUMBER_UNDERFLOW')
    if exact == exact.to_integral_value() and abs(exact)>MAX_SAFE_INTEGER and Decimal(str(value)) != exact:
        raise ValueError('JSON_INTEGER_PRECISION_LOSS')
    return value

def _pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError('JSON_DUPLICATE_KEY')
        result[key]=value
    return result

def _constant(token): raise ValueError('JSON_NON_FINITE_NUMBER')

def strict_loads(data, max_bytes=MAX_BYTES, max_depth=32):
    if not isinstance(data,(str,bytes)): raise ValueError('JSON_EXPECTED_TEXT_OR_BYTES')
    try:
        raw=data.encode('utf-8',errors='strict') if isinstance(data,str) else data
        if len(raw)>max_bytes: raise ValueError('JSON_SIZE_EXCEEDED')
        text=raw.decode('utf-8',errors='strict')
        value=json.loads(text,object_pairs_hook=_pairs,parse_float=_float,parse_constant=_constant)
        _check(value,max_depth=max_depth)
        return value
    except (UnicodeError,RecursionError) as exc: raise ValueError('JSON_INVALID_ENCODING_OR_DEPTH') from exc

def raw_sha256(data):
    if not isinstance(data,bytes): raise ValueError('RAW_BYTES_REQUIRED')
    return hashlib.sha256(data).hexdigest()

def body_hash(body):
    if not isinstance(body,str): raise ValueError('BODY_STRING_REQUIRED')
    _check(body)
    return raw_sha256(body.encode('utf-8'))

def canonical_hash(purpose,payload):
    if purpose not in PURPOSES: raise ValueError('UNKNOWN_HASH_PURPOSE')
    _check(payload)
    try:
        encoded=rfc8785.dumps(payload)
        if len(encoded)>(CONTEXT_MAX_BYTES if purpose=='context' else MAX_BYTES):
            raise ValueError('JSON_SIZE_EXCEEDED')
        return raw_sha256(rfc8785.dumps({'canonicalization_version':VERSION,'purpose':purpose,'payload':payload}))
    except rfc8785.CanonicalizationError as exc: raise ValueError('JCS_INVALID_VALUE') from exc

def record_hash(record):
    if not isinstance(record,dict): raise ValueError('RECORD_OBJECT_REQUIRED')
    return canonical_hash('record',{k:v for k,v in record.items() if k!='record_hash'})

def request_hash(request):
    if not isinstance(request,dict): raise ValueError('REQUEST_OBJECT_REQUIRED')
    payload={k:v for k,v in request.items() if k not in ('run_context_id','idempotency_key')}
    if isinstance(payload.get('trace'),dict):
        payload['trace']={k:v for k,v in payload['trace'].items() if k not in ('run_id','request_id','analysis_id')}
    return canonical_hash('request',payload)
