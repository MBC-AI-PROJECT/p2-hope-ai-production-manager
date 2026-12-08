"""Strict JSON boundary and a deliberately bounded schema checker (not a general engine)."""
import json
import re

class ContractError(ValueError):
    pass

def unique_object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj: raise ContractError("duplicate_key")
        obj[key]=value
    return obj

def reject_constant(value):
    raise ContractError("nonfinite_number")

def decode(value, *, max_bytes=262144):
    try:
        raw=value if isinstance(value,str) else json.dumps(value,allow_nan=False,ensure_ascii=False)
        if len(raw.encode("utf-8")) > max_bytes: raise ContractError("input_too_large")
        return json.loads(raw,object_pairs_hook=unique_object,parse_constant=reject_constant)
    except (ValueError,TypeError,UnicodeError,RecursionError) as exc:
        raise ContractError("invalid_json") from exc

def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)

def check(value,schema,root=None,path="$"):
    root=schema if root is None else root
    if "$ref" in schema:
        ref=schema["$ref"]
        if not ref.startswith("#/"): raise ContractError("external_schema_ref")
        resolved=root
        for part in ref[2:].split("/"): resolved=resolved[part]
        return check(value,resolved,root,path)
    if "anyOf" in schema:
        for candidate in schema["anyOf"]:
            try:
                check(value,candidate,root,path)
                return
            except ContractError: pass
        raise ContractError(path+":anyOf")
    kind=schema.get("type")
    types={"object":dict,"array":list,"string":str,"integer":int,"boolean":bool,"null":type(None)}
    if kind and (kind not in types or type(value) is not types[kind]):
        raise ContractError(path+":type")
    if "enum" in schema and value not in schema["enum"]: raise ContractError(path+":enum")
    if "const" in schema and value != schema["const"]: raise ContractError(path+":const")
    if type(value) is int:
        for key,wrong in (("minimum",lambda n:value<n),("maximum",lambda n:value>n),
                          ("exclusiveMinimum",lambda n:value<=n)):
            if key in schema and wrong(schema[key]): raise ContractError(path+":"+key)
    if type(value) is str:
        if len(value)<schema.get("minLength",0) or len(value)>schema.get("maxLength",262144):
            raise ContractError(path+":length")
        if "pattern" in schema and not re.fullmatch(schema["pattern"],value):
            raise ContractError(path+":pattern")
    if type(value) is list:
        if len(value)>schema.get("maxItems",10000): raise ContractError(path+":maxItems")
        if schema.get("uniqueItems") and len({canonical(v) for v in value})!=len(value):
            raise ContractError(path+":duplicates")
        for i,item in enumerate(value): check(item,schema.get("items",{}),root,f"{path}/{i}")
    if type(value) is dict:
        if not set(schema.get("required",[]))<=value.keys(): raise ContractError(path+":required")
        props=schema.get("properties",{})
        extras=value.keys()-props.keys()
        if schema.get("additionalProperties") is False and extras: raise ContractError(path+":extra")
        for key,item in value.items():
            if key in props: check(item,props[key],root,path+"/"+key)
            elif isinstance(schema.get("additionalProperties"),dict):
                check(item,schema["additionalProperties"],root,path+"/"+key)
