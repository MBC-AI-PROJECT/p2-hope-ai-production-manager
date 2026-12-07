# Proposal Subject & Handoff Contract Addendum V0.1

2026-12-07 · HOPE · 김형석 · AI-05. 사용자 STEP02-C.2 승인에 따른 내부 확장.
원문 V0.2·C.1 Addendum·공통 Backend Schema는 보존한다. 운영 승인 계약이 아니다.

## 기록과 Hash

Analysis 원본은 handoff=null, pending을 유지한다. Proposal Subject는 Analysis와 같은 transaction에서
classification/change_assessments/impacts/strategies/questions/issues/handoff_steps를 완성해 append한다.
Step은 기존 HandoffStep Schema·DAG·verified change_id 관계를 만족해야 한다.
subject_hash=canonical_hash('proposal', 위 7개 필드). envelope ID·시각·Review는 포함하지 않는다.
ReviewBinding은 기존 전체 Binding에서 review_subject_hash만 이 subject_hash로 바인딩한다.
순서: 검증된 Context/Analysis → Subject Hash → Binding Hash → 외부 Review → 최종 Handoff.
Proposal Hash는 위 Subject Hash와 동일한 업무 투영을 사용한다. Envelope 및 Review ID 변경으로 바뀌지 않는다.

## 버전·호환성

새 경로는 ProposalJournal(ReviewJournal 하위 클래스)이다. 기존 Review Operation의 저장·충돌·최신성 검증을 재사용한다.
Input의 prompt/ruleset 고정값은 그대로 둔다. Subject에 schema_version='negotiator.proposal-subject.v0.1'을 기록한다.
동일 과거 요청은 기존 분석을 반환하며 Subject가 없으면 finalize는 NEG_PROPOSAL_REANALYSIS_REQUIRED다.
이전 key로 변경된 업무 요청을 제출하면 기존 계약대로 충돌한다. 과거 분석에 Step을 소급 추가하지 않는다.
새 Proposal이 필요한 경우 새 IDs/key와 검증 가능한 새 Context/as_of로 정당한 신규 분석을 제출해야 한다.
기존 C.1 빈 Step 기록은 기존 클래스 및 신규 클래스에서 그대로 조회 가능하다.
새 Subject가 있는 경우에만 저장 Subject 무결성을 추가 검사한다. 전역 무결성 검사를 삭제하지 않는다.

## Handoff와 멱등성

최종 Handoff는 별도 proposal_handoffs 테이블에 append한다. legacy handoffs 테이블은 건드리지 않는다.
business_key는 기존 canonical_hash('record', {domain:'handoff-business', project_id,event_pk,subject_hash})를 유지한다.
여기서 subject_hash는 기존 analyses.subject_hash(업무 요청 투영)다. Proposal의 업무 Hash와 혼동하지 않는다.
최종 Handoff id는 business_key에서 결정한다. 같은 업무 key에 다른 Subject/Binding/Review 연결이면 충돌 또는 중단한다.
Review ID 변경만으로 새 Handoff를 만들지 않는다. final Review 변경은 C.1 정책 중단을 유지한다.
독립 (project_id,handoff_idempotency_key)에는 analysis_id/subject_hash/binding_hash/review_id/version 요청 Hash를 기록한다.
동일 key 다른 요청은 충돌. stale 대상은 재시도라도 정상 current로 반환하지 않는다. 과거 기록은 history 조회로만 노출한다.

BEGIN IMMEDIATE 안에서 current 순서/CAS, 분석·Subject 무결성, 최신 accepted Review, Binding, Step,
Output/Handoff Schema, 중복·충돌을 검사하고 Handoff와 key를 함께 저장한다.
정상 반환은 commit 후이며 commit 이후 응답 오류는 acknowledgement_unknown이다.
current 조회는 하나의 read transaction에서 현재성·Subject·Review·Handoff를 재검증한다.
Pending에는 CLARIFY_CUSTOMER/RESOLVE_CONTEXT/WAIT/REVIEW_POLICY 등 확인·해결 초안만 별도 draft로 반환한다.
draft는 정상 확정 Handoff가 아니다. rejected/blocked에는 정상 Handoff가 없다.
모든 권한 플래그 false, intent=proposal, integration_status=mock_only, delivery_status=not_dispatched 유지.

## Migration·Mock·Trace

새 테이블은 Subject, 최종 Handoff, Handoff key, Mock receipt/attempt, 실행 trace를 분리한다.
기존 기록 backfill/삭제/수정 없음. SQL FK/UNIQUE/append-only UPDATE·DELETE·REPLACE 방지 및 원자적 migration 적용.
Mock Adapter는 로컬 SQLite receipt만 기록한다. 호출마다 attempt를 기록하며 timeout/error/응답 손실을 분리한다.
수신 중복 범위는 (project_id,response_event_id,proposal_hash)다. 서로 다른 프로젝트/고객 응답을 전역 Hash만으로 합치지 않는다.
같은 범위에서 다른 Handoff/Binding은 충돌로 중단한다. Finalize도 동일 프로젝트·event_pk·Proposal Hash의
기존 확정을 검사하며 다른 Context의 기존 확정을 현재 제안으로 반환하지 않는다. Mock 수신은 dispatch가 아니다.
Runtime은 Analysis/Review/finalize를 별도 Operation으로 노출하고 hash·단계·결과·재시도·시간·호출 계측을 기록한다.
네트워크는 Python audit hook으로 connect/DNS/bind/sendto 시도를 계측·차단한다.
Backend/Agent/LLM gateway는 계측 후 항상 거부한다. 제품에서 승인 record 생성 없음.
Demo의 accepted Review는 별도 명시적 합성 fixture 데이터로 공급하며 실제 인증을 주장하지 않는다.

계측 범위는 CLI 및 Workflow의 동기 Python 문맥에서 발생하는 audit event다. 운영체제 전체 패킷 측정이 아니다.
현재 구현에는 외부 전송 SDK·자식 네트워크 프로세스·외부 호출 스레드가 없다. 이를 추가할 경우 별도 계측 검증이 필요하다.
차단 분석의 validation_codes는 Engine이 검증한 오류 코드만 반환한다. 원래 입력 Trace나 원문은 진단 Trace에 저장하지 않는다.

## 실행 계획 및 완료 조건

1. H01~H22 RED → 최소 확장 → GREEN. 기존 186 회귀·migration 보존 확인.
2. Gate/Builder/Mock/Runtime/Trace/CLI 연결, A~H 및 장애·외부호출 0 계측 시험.
3. 독립 코드 검토, 실패 수정, 전체 회귀·실제 CLI 실행 및 새 증거 저장.
4. QA·개발일지·설계·가이드·최종 보고·README/CHANGES 후 중단. Git/설치/운영 호출/STEP03 없음.
