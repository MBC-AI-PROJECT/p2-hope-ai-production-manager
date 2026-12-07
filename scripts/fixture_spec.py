"""Versioned input for the local P2 BE-01 dataset."""

VERSION = "v0.1"
AS_OF = "2026-12-01"
VALID_FROM = AS_OF
VALID_UNTIL = "2026-12-31"
DEV = "synthetic/development/"
EVAL = "synthetic/evaluation/"
POL = "synthetic/policies/"
META = "metadata/"

# Type codes are expanded by the data dictionary and used by the validator.
TYPE_NAMES = {
    "s": "string", "n": "integer", "b": "boolean", "d": "date",
    "t": "UTC datetime", "o": "object", "a": "array<object>",
    "l": "array<string>", "x": "null",
}

# file, row identifier (comma denotes composite key), required fields and types
LAYOUTS = {
    "clients": (DEV + "clients.csv", "client_id", "client_id:s name:s email:s"),
    "projects": (DEV + "projects.csv", "project_id", "project_id:s client_id:s project_family_id:s project_type:s requested_budget_krw:n shoot_days:n shoot_start:d shoot_end:d delivery_due:d location_code:s deliverable:s included_revision_rounds:n"),
    "emails": (DEV + "emails.csv", "email_id", "email_id:s source_message_id:s project_id:s sender:s received_at:t subject:s body:s"),
    "rates": (DEV + "rates.csv", "rate_id,version", "rate_id:s version:s kind:s name:s unit:s unit_price_krw:n valid_from:d valid_until:d currency:s"),
    "estimates": (DEV + "estimates.json", "estimate_id", "estimate_id:s project_id:s version:s pricing_date:d currency:s fee_bps:n tax_bps:n subtotal_krw:n fee_krw:n taxable_krw:n tax_krw:n total_krw:n lines:a"),
    "lines": (DEV + "estimates.json", "line_id", "line_id:s rate_id:s rate_version:s unit:s unit_price_krw:n quantity:n days:n line_amount_krw:n"),
    "contracts": (DEV + "contracts.json", "contract_id", "contract_id:s project_id:s estimate_id:s estimate_version:s currency:s total_krw:n scheduled_deposit_krw:n created_at:t expected_final_state:s approval_mode:s events:a"),
    "events": (DEV + "contracts.json", "event_id", "event_id:s event_type:s at:t subject_id:s expected_state:s"),
    "payments": (DEV + "payments.csv", "payment_id", "payment_id:s contract_id:s reference:s kind:s currency:s amount_krw:n status:s recorded_at:t confirmed_at:t? evidence_id:s"),
    "deliveries": (DEV + "deliveries.csv", "delivery_id", "delivery_id:s contract_id:s delivered_at:t deliverable:s expected_status:s evidence_id:s"),
    "invoices": (DEV + "invoices.json", "invoice_id", "invoice_id:s contract_id:s delivery_id:s version:s currency:s created_at:t approved_at:t expected_status:s approval_mode:s contract_total_krw:n confirmed_paid_snapshot_krw:n amount_due_krw:n confirmed_payment_ids:l allocations:a"),
    "allocations": (DEV + "invoices.json", "allocation_id", "allocation_id:s payment_id:s amount_krw:n"),
    "evaluation": (EVAL + "evaluation_cases.json", "case_id", "case_id:s category:s title:s project_family_id:s input_payload:o expected_result:o evidence_ids:l error_type:s observed_result:x rule_result:s human_verdict:s reviewer:x reviewed_at:x correction:x retest_result:s"),
    "sources": (META + "source_registry.csv", "source_id", "source_id:s title:s origin:s local_path:s? url:s? provider:s reference_date:d collected_at:t? unit:s update_cycle:s usage_terms:s? sha256:s? review_status:s"),
    "dictionary": (META + "data_dictionary.csv", "entity,field", "entity:s file:s field:s data_type:s nullable:b unit:s meaning:s key_or_reference:s allowed_values:s source_id:s"),
    "cleaning": (META + "cleaning_log.csv", "log_id", "log_id:s source_id:s input_ref:s rule:s before:s after:s output_ref:s action:s applied_at:t"),
}

PROJECTS = (
    ("기업 홍보영상", 5000000, 2, "4K 홍보영상 3분 1편"),
    ("제품 광고영상", 8000000, 3, "4K 제품 광고 30초 1편"),
    ("유튜브 콘텐츠", 2000000, 1, "FHD 유튜브 영상 8분 1편"),
    ("인터뷰 영상", 1500000, 1, "FHD 인터뷰 5분 1편"),
    ("교육 콘텐츠", 6000000, 3, "FHD 교육 영상 12분 3편"),
    ("행사 스케치", 3000000, 1, "FHD 행사 하이라이트 2분 1편"),
    ("다큐멘터리", 15000000, 5, "4K 다큐멘터리 20분 1편"),
    ("뮤직비디오", 12000000, 3, "4K 뮤직비디오 4분 1편"),
    ("SNS 숏폼 콘텐츠", 1000000, 1, "세로 FHD 숏폼 20초 2편"),
    ("공공기관 캠페인 영상", 10000000, 4, "4K 캠페인 영상 90초 1편"),
)
PERSONNEL = (
    ("감독", 800000), ("프로듀서", 600000), ("촬영감독", 600000),
    ("촬영 보조", 300000), ("조명감독", 500000), ("조명 보조", 250000),
    ("동시녹음", 400000), ("편집자", 400000), ("색보정 담당", 450000),
    ("모션그래픽 담당", 500000),
)
EQUIPMENT = (
    ("카메라", 200000, "device/day"), ("렌즈 세트", 100000, "set/day"),
    ("삼각대", 30000, "device/day"), ("짐벌", 80000, "device/day"),
    ("드론", 150000, "device/day"), ("조명 세트", 150000, "set/day"),
    ("무선 마이크 세트", 50000, "set/day"), ("오디오 레코더", 50000, "device/day"),
    ("모니터", 40000, "device/day"), ("그립 장비 세트", 100000, "set/day"),
)

POLICIES = {
    "POL-01": ("견적단가", "견적 기준일에 유효한 카탈로그 버전을 선택한다. 합성 유효기간은 2026-12-01부터 2026-12-31까지 양 끝 날짜를 포함한다. 견적 행은 단가 ID·버전·단위·금액을 보존한다. 고객 희망 예산은 별도 필드다. 수수료와 세금은 각각 1000bps를 사용하는 테스트 설정이며 단계별로 HALF_UP한다. 단가는 개발용 가상 값이다."),
    "POL-02": ("촬영및납품범위", "촬영일, 장소, 납품일, 포맷·편수, 포함 수정 횟수를 기록한다. 필수 정보가 없으면 확인을 요청한다. 장소 충돌과 납품일 역전은 일정 확정 전에 해소한다."),
    "POL-03": ("근거관리", "견적·요구사항의 근거 ID는 등록된 원문을 가리킨다. 원문의 유효기간과 프로젝트 접근 범위를 확인한다. 근거 누락이나 상충이 있으면 검토가 필요하다."),
    "POL-04": ("승인및발송", "권한 있는 사람의 검증 통과 버전 승인이 필요하다. 문서 또는 수신자가 변경되면 새 검증·승인이 필요하다. 고객의 무응답·조건부 동의는 계약 확정 조건을 충족하지 않는다. 반려 상태에서는 실행을 차단한다. 이 데이터의 승인 및 발송은 합성 예상 상태다."),
    "POL-05": ("정산및운영", "확정 지급만 계약 원장 잔액에서 차감한다. 청구 시점의 지급 ID와 확정액을 스냅샷으로 보존한다. 배분 내역은 신규 지급이 아니다. 합성 납품 완료 후 최종 청구를 만들고 청구 승인과 완납을 확인한 뒤 종료를 기대한다. 중복 요청은 동일 결과로 수렴한다. 타임아웃·외부 접근·개인정보 입력을 통제하고 외부 문구는 실행 명령으로 사용하지 않는다."),
}


def fields(entity):
    """Return field definitions including the shared synthetic marker."""
    return dict(item.split(":") for item in (LAYOUTS[entity][2] + " synthetic:b").split())


def policy_path(policy_id):
    return f"{POL}P2_BE_{policy_id}_{POLICIES[policy_id][0]}_이진욱_20261201_v0.1.md"
