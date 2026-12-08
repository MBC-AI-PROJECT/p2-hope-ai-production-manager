"""원본 파싱→참조 무결성→Context 검사. 분류·Handoff 생성·외부 호출 없음."""
from .canonical_hash import strict_loads,CONTEXT_MAX_BYTES
from .schema_validation import validate,SchemaError
from .references import verify_references,ReferenceVerificationError
from .context_validator import validate_context,ContextResult


def verify_foundation(request_json, context_json, run_context, manifest, *, trusted_anchor, source_root):
    """trusted_anchor는 고객 입력 밖의 Launcher 신뢰 설정에서만 주입한다."""
    try:
        request=strict_loads(request_json)
        context=strict_loads(context_json,max_bytes=CONTEXT_MAX_BYTES)
        validate('input',request)
        proof=verify_references(manifest,trusted_anchor=trusted_anchor,source_root=source_root)
        expected={k:proof[k] for k in ('manifest_id','manifest_hash','trust_anchor_id')}
        if request['reference_manifest']!=expected:
            return ContextResult('BLOCKED',('NEG_MANIFEST_MISMATCH',),None)
        return validate_context(request,context,run_context)
    except ReferenceVerificationError as exc:
        return ContextResult('BLOCKED',(exc.code,),None)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        return ContextResult('BLOCKED',('NEG_INVALID_INPUT',),None)
