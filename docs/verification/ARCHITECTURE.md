# Architecture
## 네 계층
1. Input & Schema Guard: contracts.py + schemas/input.json. JSON 중복 키, 비유한 값, 순환값, 누락/추가 필드, 엄격한 타입과 Enum, 1..2147483647 정수 version(bool 제외), 소문자 64 hex hash를 검사한다. 사용자 입력 256KB 제한.
2. Backend Validation Mock Adapter: mock_adapter.py. 고정 Manifest/Fixture에 연결된 요청만 처리한다. HTTP client, URL 연결, Token, LLM은 없다.
3. Evidence & Workflow Diagnostics: runtime.py + references.py. 프로젝트/문서/version/hash/content 바인딩, Registry source/chunk 원문 SHA, mock_only 범위, coverage, 응답 sidecar, 승인 연결을 확인한다.
4. Explanation & Remediation: explanations.py. 결정적 한국어 설명과 PM 검토 권고만 반환한다.

## 신뢰 경계
프로그램이 고정한 Profile은 schema/document_binding/evidence/response_binding/backend_integrity다. 호출자가 필수 검사나 권한을 덮어쓸 수 없다. Fixture 키는 호스트 함수 인자/CLI 옵션이며 문서 필드가 아니다. 임의 키는 거부한다.
Manifest 자체 SHA를 pins.py로 고정하고 모든 참조/Schema/Fixture SHA를 검사한다. 신뢰 참조만 4MB 한도를 사용한다. Manifest와 코드까지 바꿀 수 있는 호스트 공격자를 방어하는 서명 체계는 아니다.
backend_integrity는 합성 Mock attestation이다. 실제 Backend 계산을 수행했다는 뜻이 아니다. source/chunk hash와 문서 content_hash, Runtime 입력 fingerprint는 서로 다른 값이다. a/b/c 반복 문서 hash는 합성 식별값이며 공식 hash 계산 결과가 아니다.

## Scope
EMAIL/ESTIMATE/INVOICE만 B18 Mock. 다른 Workflow 5개는 명시적 REVIEW_REQUIRED/NOT_IMPLEMENTED, AUTOMATION_ACTION은 미지원 FAIL. 금액 계산/권한 엔진/DB 상태 전이는 없다.
Input content의 text/recipients는 공통 합성 Fixture payload이다. 공식 견적/Invoice 전체 문서 Schema를 재현하거나 운영 호환성을 주장하지 않는다.
Schema validator는 사용 중인 제한된 JSON Schema 부분집합(type, required, additionalProperties, local ref, anyOf, enum, const, bounds, pattern, items)을 구현했다. 범용 JSON Schema 검증기라는 주장은 하지 않는다.

## State
in-memory ledger: attempted_calls, blocked_calls, replayed_calls, mock_calls, actual_external_calls, approval_requests, approval_decisions, business_executions.
attempted는 Runtime 호출 수다. blocked는 adapter 진입 전 거부 수이며 실제 B19 차단 횟수라는 뜻이 아니다. Backend failed 응답은 mock_calls=1, blocked=0이다.
동일 키/동일 입력은 방어적 복사 결과 재사용, 신규 handoff 없음. 동일 키/다른 입력은 conflict. timeout은 결과 불명, 같은 입력의 새 키도 같은 Runtime 안에서는 재실행하지 않는다. 100개 cache 제한. 프로세스 종료 후 및 여러 Runtime/Worker 사이 중복 방지는 보장하지 않는다.

## STEP 03 V0.2 — 현재 동작 (위 V0.1 미구현 설명을 대체)
새 multi_target.py가 기존 Runtime의 입력 Guard/ledger/cache/MockAdapter 뒤에서 고정 V0.2 시나리오를 진단한다. 기존 v0.1 Fixture 경로는 그대로 동작한다.
- EMAIL: 수신자/본문 승인 범위, 견적 version/hash, 명확한 주장 충돌과 미확인 약속.
- PRODUCTION_PLAN: revision/snapshot/plan version/hash/option, 합성 사람 검토, B29 request/result 연결, 미해결 조건, 비용 검토/가용성. GO는 승인 아님.
- ESTIMATE: plan 연결, 단가 참조, 자원 수량/일수, 정책, 비용 누락, 독립 고정 금액과 관측값 비교.
- CUSTOMER_RESPONSE: 7개 유형 분리. explicit_acceptance 외에는 REVIEW_REQUIRED. 출처/dispatch/견적/내부 승인/조건/중복 계약 진단. 명시적 수락도 계약 실행 권한 아님.
- CONTRACT/PAYMENT/DELIVERY/INVOICE: 계약 연결 및 고정 총액/지급 조건 참조, pending/confirmed, 지급 reference/차감 중복, 납품 승인, draft snapshot, 승인 불변 invoice 구분.

기존 schemas/input.json은 합성 문서 envelope, schemas/output.json은 0.1 호환 결과 envelope를 유지한다. 제품 버전 0.2가 공식 Backend Schema 버전 변경을 의미하지 않는다.
고정 Profile별 검사 결과는 check_id마다 가장 강한 실패/검토 상태로 집계한다. 세부 issue는 별도 보존한다. 이는 한 검사 ID에서 PASS와 FAIL이 중복 표시되는 모호성을 제거한다.
추가 승인된 Invoice는 기존 고정 validation ID와 원본 approved snapshot을 사용하며 새 confirmed 입금을 추가해도 자동 무효화하지 않는다.
새 Fixture/독립 reference는 별도 manifest_v02.json 및 pins_v02.py로 보호한다. 원래 Manifest 및 공식 사본은 수정하지 않았다.

## STEP 04 — 현재 구현 보완
구조는 유지하고 runtime.py/multi_target.py의 판정 경계를 수정했다. 필수 검사 누락은 전체 PASS를 금지하며 Handoff에 coverage/missing_checks를 전달한다. 조기 바인딩 차단은 재검증 REQUIRED다.
V0.2 Profile은 MappingProxyType으로 고정했다. Backend HTTP/validation 실패 원본 code를 보존하고 timeout은 UNKNOWN으로 유지한다. 미해석 승인 행을 ABSENT로 단정하지 않는다. malformed pagination 구조는 불완전 판정으로 처리한다.
기존 Fixture·Manifest는 불변이다. 별도 hardening_v03.json과 pins_hardening.py가 추가 시험을 공급하고 해당 Hash를 provenance에 기록한다.
audit_support.py는 테스트 전용 계측이며 production 기능이 아니다. 실제 결과/호출 delta와 메서드·subtest를 연결한다.

STEP04 H14: revalidation UNKNOWN remains null in Handoff; it is not false. Final 76 methods PASS / 95 subtests. No automatic retry or execution.
