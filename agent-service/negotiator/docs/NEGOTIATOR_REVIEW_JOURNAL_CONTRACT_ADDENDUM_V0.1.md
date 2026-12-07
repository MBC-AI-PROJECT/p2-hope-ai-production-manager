# Review & Journal Contract Addendum V0.1

2026-12-07 · HOPE · 김형석 · AI-05 · 내부 합성 Offline 계약 확장.
사용자의 STEP 02-C.1 지시를 구현 기준으로 삼는다. V0.2 원문·공통 Backend API·승인 상태는 변경하지 않는다.
공식 개발일지: https://docs.google.com/document/d/18kvFQozebMzJC1ulIN0Ccssl9_TiyreQ/edit
해당 문서의 CT 제안 11절을 조회했다. CT 제안 자체를 운영 승인으로 취급하지 않는다.

## 선택한 구조와 이유

분석 원본을 수정하는 방식은 불변성과 재시도 계약을 깨므로 제외한다.
Review를 request_hash에 넣는 방식도 기존 분석 멱등성을 바꾸므로 제외한다.
별도 Review 기록과 조회 projection을 추가한다. 기존 Journal.commit 및 V0.2 JSON Schema를 유지하고
ReviewJournal 내부 API와 보조 SQL 테이블을 추가한다. Python·SQLite·기존 의존성만 사용한다.

## 세 Operation

1. `ReviewJournal.analyze`: 기존 analyze_offline 검증 후 Journal에 pending 분석과 검증된 Binding을 원자적으로 저장.
   `expected_current_analysis_id`를 반드시 전달한다(None은 최초 프로젝트 분석만).
   request_hash, 분석 중복·충돌, 원본 반환 계약은 기존 구현을 사용한다.
   duplicate는 현재 분석 포인터를 변경하지 않는다. 기존 legacy 분석에 검증 metadata가 없으면 자동 승격하지 않는다.
2. `submit_review`: 저장된 분석의 전체 Trace·Binding·subject hash와 외부 합성 Review를 비교한다.
   별도 `(project_id, idempotency_key)`와 전역 `(review_id, review_version)` 유일성을 적용한다.
   내용이 같은 재제출은 receipt를 재사용하며, key 또는 ID/version 내용 충돌은 차단한다.
3. `current_state(project_id)`: 원본 Output과 현재 분석에 유효한 최신 Review를 별도 필드로 반환한다.
   이는 V0.2 Output을 덮어쓰거나 기존 분석 조회 응답을 변경하는 API가 아니다.

## 최신성 및 신뢰 경계

현재 상태는 프로젝트 단위 로컬 합성 snapshot이다. 새 Review의 존재로 최신성을 판단하지 않는다.
Analysis의 현재 ID 비교(CAS), Context captured_at 및 project_revision/as_of 비역행,
Review의 현재 대상 확인은 모두 BEGIN IMMEDIATE 트랜잭션 아래 수행한다.
다른 Context가 같은/이전 captured_at을 가지면 최신성을 입증할 수 없어 REVIEW_REQUIRED로 중단한다.
외부 시스템의 현재 상태나 실시간 최신성을 인증하지 않는다. 실운영 진입점은 제공하지 않는다.
기존 저수준 Journal.commit으로 새 분석이 저장되면 확장 현재 상태를 무효화한다.
검증 metadata 없는 legacy 분석과 경쟁한 Review는 자동 승인하지 않는다.

Review는 origin=human_review_fixture, authority=analysis_review_only, execution_authorized=false여야 한다.
추가로 로컬 테스트 호출자가 독립적으로 주입한 `synthetic_review_hashes` allowlist와 전체 record hash가 일치해야 한다.
제품 코드에는 accepted Review 발급 함수가 없다. 합성 fixture 생성은 tests/ 및 기존
tools/check_step02c_preflight.py의 진단 함수에 한정한다. 진단 함수는 운영 API가 아니다.
allowlist는 P0 합성 출처 경계이며 실제 사용자 인증·전자서명·운영 TrustAnchor를 대체하지 않는다.
Python 호출자나 SQLite 파일 자체를 장악한 공격자에 대한 보안 장벽이라고 주장하지 않는다.

## Binding과 검토 수명주기

저장 분석과 검증된 request/context에서 Binding을 산출한다. 목록 순서는 원본 순서 그대로 유지한다.
subject는 classification, change_assessments, impacts, strategies, questions, issues,
handoff_steps(이번 범위는 빈 배열)를 포함하고 기존 proposal 도메인 canonical_hash를 사용한다.
Review state·run 시각·Journal 상태는 subject에 넣지 않는다. 전체 ExecutionTrace는 별도로 정확히 비교한다.
ReviewBinding의 모든 근거 링크·조건 ID·Manifest·ruleset·prompt·Context Hash를 비교한다.
accepted일 때 기존 review_matches도 통과해야 한다. pending/rejected도 동일한 Binding 비교를 수행한다.
최초 Review version은 1. 같은 ID는 Binding·대상을 바꿀 수 없고 다음 version은 정확히 +1이다.
pending 이후 최종 검토는 새 ID/version=1 또는 동일 ID의 다음 version으로 append한다.
accepted/rejected 이후 다른 내용·변경·철회는 정책 부재로 REVIEW_REQUIRED다.
과거 pending의 정확한 재제출은 과거 receipt를 반환하며 현재 상태를 되돌리지 않는다.
오래된 대상의 정확한 재제출도 과거 receipt일 뿐이며 current_state로 표시하지 않는다.

## 저장·호환성·실패

확장 SQL 테이블은 분석 metadata, 현재 포인터, 분석 저장 순서, Review 기록, Review idempotency, migration version이다.
기존 테이블·기존 레코드는 재작성하지 않는다. Review/metadata/idempotency는 UPDATE/DELETE 방지 trigger를 둔다.
원자적 migration, foreign key, unique 제약, 저장 payload hash와 관계 검증을 적용한다.
analyses INSERT 관찰 SQL trigger는 구버전 writer도 포착한다. 현재 ID는 append-only 저장 순서와 비교한다.
UPDATE/DELETE뿐 아니라 기존 identity에 대한 INSERT OR REPLACE도 차단한다.
저장 실패는 정상 receipt를 반환하지 않는다. commit 후 응답 전 장애는 재시도로 저장 receipt를 복구한다.
commit 이후 예외 응답의 durability는 acknowledgement_unknown이다. not_committed로 단정하지 않는다.
이 진단 응답은 기존 V0.2 Output이 아니며 외부 실행 가능한 Handoff를 포함하지 않는다.
과거 분석 데이터의 보존과 신규 metadata 부재를 구분한다. 자동으로 운영 신뢰를 부여하는 migration은 없다.

## Handoff와 권한

Review 제출·조회는 Handoff를 생성하거나 갱신하지 않는다. 기존 business_key·proposal_hash는 그대로다.
customer_acceptance_confirmed/internal_approval_granted/execution_authorized는 항상 false다.
accepted_for_analysis는 분석 검토이며 고객 수락·계약·실행 승인이 아니다.
Handoff Builder·Dispatcher·전체 Workflow·CLI는 범위 밖이며 자동 진행하지 않는다.

## 검증 및 계획

- [x] R01~R18 및 추가 안전성 테스트를 먼저 작성하고 RED 확인.
- [x] ReviewJournal·Binding·migration과 기존 Journal의 최소 transaction hook 구현.
- [x] 신규 테스트 GREEN, 기존 95+32+19, 전체 unittest discovery 실행.
- [x] 보존 Hash, 이전 두 문제의 새 Operation 해결 증거, migration·race·crash 기록.
- [x] 기술 설계·QA·개발일지·최종 보고서·README·CHANGES 작성.

실행 계획에는 Git 작업·설치·공식 Drive 쓰기·다른 Agent 호출을 포함하지 않는다.
집중 검토 항목: legacy writer 경쟁, 과거 duplicate의 상태 역행, final Review 변경,
allowlist 없는 자기 선언 fixture, DB 변조/응답 손실. 이들은 각각 추가 회귀로 확인한다.
