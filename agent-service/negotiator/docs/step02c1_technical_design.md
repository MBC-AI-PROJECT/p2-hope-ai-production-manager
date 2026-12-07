# Review Lifecycle 기술 설계 — STEP02-C.1

2026-12-07 · 내부 합성 Offline 전용. 계약은 [Addendum](NEGOTIATOR_REVIEW_JOURNAL_CONTRACT_ADDENDUM_V0.1.md)을 따른다.

## 책임과 실제 진입점

`ReviewJournal`은 기존 `Journal`을 상속한다. 별도 DB 서버나 패키지를 추가하지 않는다.

| API | 입력과 책임 | 반환 |
|---|---|---|
| analyze | request/context JSON, RunContext, Manifest, synthetic_test_anchor, source_root, expected_current_analysis_id, attempt_id, diagnostic_id | 기존 CommitResult. pending 분석 원본 저장 또는 duplicate/차단 |
| submit_review | 외부 HumanReviewRecord, 별도 idempotency_key, expected_current_analysis_id | committed/duplicate receipt 또는 blocked/review_required |
| current_state | project_id | current projection 또는 안전 중단 |
| get_analysis | 기존 analysis_id | 기존 불변 Output. Review projection을 덮어쓰지 않음 |

`analyze`는 기존 analyze_offline → verify_foundation → Context/Reference 검증을 재사용한다.
검증된 pending 분석만 등록하며, 검증 실패·anchor 누락·승인 근거 불일치 시 DB 저장에 진입하지 않는다.
동일 업무 재시도는 기존 request_hash와 subject_hash 규칙으로 원분석에 연결된다.
재시도 요청의 새 analysis_id가 아니라 `original_analysis_id`가 Review 대상이다.

## 저장 순서와 최신성

분석 metadata와 current 포인터는 분석 INSERT와 같은 BEGIN IMMEDIATE 트랜잭션에 들어간다.
`expected_current_analysis_id` 비교 실패는 NEG_CURRENT_ANALYSIS_CONFLICT다.
현재 포인터는 독립 append-only `review_analysis_order`의 마지막 프로젝트 분석과 일치해야 한다.
이 순서 표는 analyses AFTER INSERT trigger가 기록하므로 이전 Python writer도 빠지지 않는다.
수정된 legacy Journal.commit은 valid=0으로 명시 무효화하며, 이전 writer는 순서 불일치로 검출된다.
duplicate는 새 analyses 행을 만들지 않으므로 current를 되돌리지 않는다.

프로젝트 Revision·as_of·captured_at 역행을 허용하지 않는다. Context가 달라지면 captured_at은
엄격하게 증가해야 한다. 같은 시각의 다른 Context는 임의 순서를 정하지 않고 REVIEW_REQUIRED다.
RFC3339는 T/Z 대소문자를 정규화하고 정수초 datetime과 Decimal 소수초 tuple로 비교한다.
microsecond 이하 자릿수를 절삭하지 않는다. 이는 새 내부 비교 함수이며 기존 Foundation은 변경하지 않는다.

## 검토의 결합과 출처

review_binding.py는 검증된 request/context/output에서 전체 Binding 및 subject hash만 만든다.
실제 Review decision은 생성하지 않는다. 새 API에는 caller의 accepted Output 입력이 없다.
HumanReviewRecord Schema, 전체 target_trace, Binding 객체 동등성, binding_hash,
subject hash, 저장 분석 최신성, identity/version, decision 및 reviewer 필드를 확인한다.
accepted는 기존 review_matches도 검사한다. reviewed_at은 분석 as_of보다 앞설 수 없다.
조건부 검토는 accepted로 변환하는 별도 경로가 없다. 호출자는 V0.2 pending 규칙을 따라야 한다.

생성자 `synthetic_review_hashes`는 독립 테스트 intake의 allowlist다. 기본값은 빈 집합이므로
origin만 human_review_fixture라고 선언한 accepted는 NEG_REVIEW_SOURCE_UNTRUSTED로 차단된다.
hash가 설정됐더라도 잘못된 Trace/Binding/최신성은 차단한다. 승인되었다고 가정하는 자동 fallback은 없다.
이 방식은 실제 사람 인증, 전자서명, 운영 trust 검증의 대체물이 아니다.

## Review 수명주기와 projection

review_records.sequence는 append 순서다. pending → accepted/rejected는 다른 새 ID 또는 동일 ID의 +1 버전으로 저장한다.
같은 ID는 다른 Binding/분석에 재사용할 수 없다. 최종 검토 후 다른 검토는
NEG_REVIEW_FINAL_CHANGE_REQUIRES_POLICY / REVIEW_REQUIRED다.
정확한 과거 receipt 재요청은 duplicate이며 projection을 갱신하지 않는다.
current_state는 같은 read transaction 안에서 원본 분석 및 최신 해당 분석 Review를 조회한다.
projection에는 analysis, review_receipt, 별도 review_gate를 두므로 원본 pending과 현재 accepted를 혼동하지 않는다.
반환 객체를 변경해도 DB 원본은 바뀌지 않는다.

## 실패·재시작·경쟁

BEGIN IMMEDIATE로 writer를 직렬화한다. Context 변경이 먼저 commit되면 이전 Review는 stale 차단된다.
Review가 먼저 commit되면 당시 current의 검토 이력으로 보존되고 다음 Context의 상태는 pending이다.
쓰기 실패는 transaction rollback. commit 전 프로세스 종료는 미저장, commit 후 종료는 receipt 재시도로 복구한다.
commit 후 callback 예외는 NEG_JOURNAL_ACK_UNKNOWN / acknowledgement_unknown이며 정상 성공을 반환하지 않는다.
busy timeout 및 기타 저장 오류도 정상 분석/Review로 위장하지 않는다.
원본 분석 hash·Review payload hash·receipt hash·metadata hash 및 SQL 관계는 조회/재생 때 다시 검사한다.

## 경계

Handoff Builder, Dispatcher, Mock PM 수신, Workflow/CLI는 구현하지 않는다.
Review Operation은 handoffs 테이블에 쓰지 않는다. 기존 business_key/proposal_hash 및 legacy 저장 로직을 유지한다.
모든 권한 플래그 false. 운영 TrustAnchor와 MASTER Hash 검토는 여전히 별도 blocker다.
저수준 Journal은 이전과 같이 검증 완료한 내부 호출자용이며 독립 운영 승인 API가 아니다.
DB 전체 변경 권한을 가진 공격자나 신뢰된 Python 호출자 자체의 악성 행위를 인증하는 범위는 아니다.
