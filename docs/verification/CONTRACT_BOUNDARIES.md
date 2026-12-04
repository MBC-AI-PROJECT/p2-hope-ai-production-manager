# Contract Boundaries
참고 계약은 17b7b321f34accadadea7c224f43067bd6352c89의 OpenAPI V0.13-candidate 및 Invoice EXPECTED V0.1이다. 독립 Mock 참고 기준이며 공동 승인된 운영 계약이 아니다.

B18 body는 expected_target_version, content_hash 두 필드만 가진다. target/project/document는 내부 요청 context다.
응답 data.validation_id/data.result/data.errors[].code/meta는 원본 구조를 유지한다. 내부 설명, severity, 담당 후보, coverage, provenance는 별도 Output Schema다.
HTTP 200 + failed는 실패다. passed+errors, failed+빈 errors, 누락 meta, 잘못된 result는 비정상 응답이다. 미지 오류는 원본 code 보존 후 VER_UNKNOWN_BACKEND_ERROR 계열 내부 진단으로 처리한다(정확한 매핑은 explanations.py/runtime.py).
문서 ID/hash/rule version을 응답에 삽입하지 않는다. 신뢰 고정 sidecar와 요청 context로 연결한다. source RULE_VERSION=p2-document-validation-v1과 Backend commit은 provenance에 기록하되 response_rule_version=null, runtime_rule_version_verified=false를 유지한다.
Backend 자체 stale 오류 변형은 Mock HTTP409 STALE_VERSION을 사용한다. 사전 version/hash 불일치는 adapter 전 차단한다.
승인된 Invoice의 고정 validation ID 재사용은 approved_invoice 합성 Fixture로 표현한다. 실제 기존 validation 조회/재검증 증거가 아니며 미승인 draft Payment Snapshot 검사와 다르다.

## Five Gates
- Document Validation: 필수 coverage와 유효 응답/연결을 모두 만족해야 PASS.
- Approval Request Eligibility: ELIGIBLE/INELIGIBLE/UNKNOWN은 Mock 진단. B19 호출 없음.
- Human Approval: ABSENT 또는 고정 SYNTHETIC 참조. 실제 B20 결정 없음.
- Execution Precheck: 항상 BLOCKED, execution_enabled=false.
- Revalidation: 변경/불명확성은 재검토 대상으로 표시; 실제 B18 재호출 없음.
B21 pagination/validation 상세 획득은 구현하지 않았다. B29 연결은 미구현이다. B12/B18/B19는 읽기 API로 호출하지 않는다.

## Error / remediation
Schema/지원/바인딩/무결성 오류는 VER_ 코드로 분리한다. Backend HTTP/validation 오류 code는 backend_code로 보존한다.
timeout은 REVIEW_REQUIRED/UNKNOWN으로 Backend 확인을 권고하고 재시도하지 않는다. 권한 오류도 재시도하지 않는다.
Producer 원본 REVIEW_REQUIRED 및 Production KB REVIEW-only는 승인 또는 DB/RAG 적재 권한으로 승격하지 않는다.

## STEP 03 V0.2 계약 경계
B18 wire request/response는 그대로다. 금액 관측 backend_amount는 내부 합성 조회 sidecar이며 B18 응답 필드가 아니다. 1200 고정 기대값은 별도 diagnostic_reference_v02.json, 변조 관측값 999는 별도 Fixture에 위치한다. 합산/세금/지급 계산 엔진 없음.
B19 합성 pending 응답은 OpenAPI Success_ApprovalRequested_로 명시적 검사한다. 정확한 필드는 data.approval_id, data.approval_status=pending, meta다. 요청/쓰기/자동 호출은 하지 않으며 provenance의 단독 Fixture 검사로 표시한다.
B21 합성 pagination은 내부 scope/start/records/next/items 구조다. 공식 HTTP 응답 구현 또는 live approval 조회가 아니다. 완료/누락/cursor 순환/scope 불일치/고정 상한 4페이지 도달을 구분한다. 불완전하면 human status UNKNOWN; validation 상세나 rule version을 복원하지 않는다.
Workflow 진단 PASS는 B18 passed를 생성하지 않는다. B29는 고정 SYNTHETIC request/result 동등성만 검사하며 실제 전이를 실행하지 않는다. B30/B33/B34 EXPECTED는 실행 증거로 사용하지 않는다.
Legacy Invoice 미지원 X10은 과거 capability를 표현한 별도 SYNTHETIC 목록 시험이다. 과거 Backend 실제 실행 재현이 아니다.
기존 approved Invoice와 draft snapshot 변경은 별도 사례다. 추가 입금만으로 approved Invoice를 무효화하지 않는다.

## STEP 04 T34 계약 구분
A: B18 failed + data.errors[].code=payment_snapshot_stale → Agent FAIL.
B: B18 passed + 최신 지급 참조와 draft 불일치 → Agent REVIEW_REQUIRED.
C: 승인된 Invoice 원본 snapshot/validation 유지 + 추가 입금 → Agent PASS, 실제 실행 금지. 승인 연결 변조는 FAIL.
소문자 payment_snapshot_stale는 pinned invoice_service.py:155와 document_checks 위임 경로의 validation 오류다. approval_service.py:61의 HTTP PAYMENT_SNAPSHOT_STALE와 별개다.
기존 STEP03은 B만 시험했다. A/C 실패 변형을 별도 합성 Fixture로 보완했다. 공식 B18 응답에는 Agent 필드를 추가하지 않았다.
Handoff의 coverage/missing_checks는 내부 인계 정보다. B21 행으로 validation/rule version을 만들지 않는다.
