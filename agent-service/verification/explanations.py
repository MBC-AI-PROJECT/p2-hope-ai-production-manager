"""Deterministic explanations; no model inference or dispatch."""
TEMPLATES={
 "VER_INVALID_INPUT":("입력 구조 또는 타입이 올바르지 않습니다.","필수 필드와 엄격한 타입을 수정해 새 요청을 준비하세요.",None,"$"),
 "VER_DOCUMENT_BINDING":("문서가 고정된 프로젝트·버전·내용 참조와 일치하지 않습니다.","최신 문서와 수신자를 확인하고 다시 검토하세요.",None,"target_context"),
 "VER_UNKNOWN_FIXTURE":("등록된 합성 사례를 찾을 수 없습니다.","호스트의 고정 fixture 선택을 검토하세요.","Backend",None),
 "VER_REFERENCE_INTEGRITY":("참조 manifest 또는 파일 hash가 일치하지 않습니다.","원본 공급 기록과 파일 무결성을 확인하세요.","Backend",None),
 "VER_EVIDENCE_UNVERIFIED":("고정 registry에서 필요한 근거 연결을 확인할 수 없습니다.","검수된 근거와 프로젝트 연결을 보완하세요.",None,"evidence_ids"),
 "VER_EVIDENCE_HASH":("근거 원문 또는 chunk hash가 일치하지 않습니다.","근거 원본을 보존하고 공급 담당자에게 확인하세요.","Backend","evidence_ids"),
 "VER_BACKEND_VALIDATION_FAILED":("합성 Backend 검증이 업무 실패를 반환했습니다.","원본 오류 code에 해당하는 문서를 수정하도록 PM에 권고하세요.",None,None),
 "VER_UNKNOWN_BACKEND_CODE":("알려지지 않은 Backend 오류입니다. 실패 판정은 유지됩니다.","오류 code의 계약 정의를 Backend 담당자와 확인하세요.","Backend",None),
 "VER_BACKEND_HTTP_ERROR":("합성 Backend 요청이 HTTP 오류를 반환했습니다.","권한 또는 버전 오류 원인을 확인하고 자동 재시도하지 마세요.","Backend",None),
 "VER_RESPONSE_INVALID":("응답 구조 또는 passed/errors 의미가 충돌합니다.","응답 참조와 공식 계약을 확인하세요.","Backend",None),
 "VER_OUTCOME_UNKNOWN":("Timeout으로 요청 결과를 알 수 없습니다.","기존 요청 결과를 확인하기 전 새 key로 재실행하지 마세요.","Backend",None),
 "VER_BINDING_MISSING":("응답과 대상 문서를 연결할 신뢰 참조가 없습니다.","문서·hash·validation ID 연결 근거를 보완하세요.","Backend",None),
 "VER_VALIDATION_BINDING":("Validation ID가 다른 문서 또는 버전에 연결되어 있습니다.","해당 문서의 검증 참조를 다시 확인하세요.","Backend",None),
 "VER_CHECKS_INCOMPLETE":("대상별 필수 검사 중 미수행 항목이 있습니다.","coverage의 missing_checks를 확인하세요.",None,"coverage"),
 "VER_APPROVAL_BINDING":("사람 승인 참조가 현재 문서와 일치하지 않습니다.","변경 범위의 재검증과 사람 검토를 요청하세요.","Human",None),
 "VER_PROVENANCE_PROMOTION":("Mock 근거를 실제 Backend 근거로 승격할 수 없습니다.","합성 provenance를 유지하고 실제 연결은 별도 검토하세요.","Human","provenance"),
 "VER_IDEMPOTENCY_CONFLICT":("같은 key에 다른 요청이 전달되었습니다.","기존 요청을 확인하고 충돌을 해결하세요.","PM Orchestrator",None),
 "VER_WORKFLOW_NOT_IMPLEMENTED":("이 대상의 Workflow 진단은 아직 구현되지 않았습니다.","STEP 03/04의 진단 범위로 검토하세요.",None,None),
 "VER_UNSUPPORTED_TARGET":("B18 handler가 지원하지 않는 대상입니다.","검증 지원 계약을 검토하세요.","Backend","target"),
 "VER_CAPACITY_EXCEEDED":("단일 Runtime의 메모리 처리 한도에 도달했습니다.","기존 미확정 결과를 보존하고 호스트에서 검토하세요.","PM Orchestrator",None)
}
def explain(code,default_role):
    description,action,role,path=TEMPLATES.get(code,(
        "오프라인 진단을 중단했습니다.","입력과 고정 참조를 검토하세요.",None,None))
    return description,action,role or default_role,path
