# STEP02-C.2 및 Offline Workflow 기술 설계

2026-12-07 · HOPE · 김형석 · AI-05. 공통 Backend API 변경 없이 Negotiator 내부 저장 계약을 확장했다.

## Conflict C/D와 해결

기존 C.1은 `handoff_steps=[]`로 Binding을 고정했다. 검토 후 Step을 추가하면 Subject Hash가 달라지는 C는 정상적인 방어였다.
기존 Analysis의 `handoff=null`과 legacy handoffs 테이블이 일치해야 하므로 사후 INSERT를 거부하는 D도 정상적인 방어였다.
재현 원문은 `step02c_resume_preflight_20261207.md`, 증거는 `../evidence/step02c_resume_contract_20261207.json`에 보존했다.
새 ProposalJournal만 Analysis transaction에서 완성된 Proposal Subject를 함께 저장한다. 기존 Review Operation을 재사용하며,
검토 이후 확정은 별도 proposal_handoffs에 저장한다. 기존 `_stored_result`와 handoff=null 검증을 삭제하지 않았다.

## 네 기록과 Hash 의존 관계

Analysis 원본 → Proposal Subject → ReviewBinding → 외부 Review → 최종 Handoff 순서다.
Subject는 classification, change_assessments, impacts, strategies, questions, issues, handoff_steps의 정확한 Canonical 투영이다.
Hash domain은 `proposal`; ReviewBinding 전체는 `review_binding`; 결과는 `result`; 수신·요청 기록은 `record`다.
Proposal Hash는 Subject Hash와 같다. Review ID, Handoff ID, 실행 시각은 Subject에 들어가지 않아 순환 참조가 없다.
Envelope의 Trace와 Review 연결은 별도로 대조한다. 최종 행의 analysis_id/review_id/review_version/business_key/request_hash/output_hash도 검증한다.
History는 현재성 요구만 제외하며 나머지 관계 검증은 유지한다. 현재 제안이라고 표시하지 않는다.

## Human Review Gate 및 Builder

분석 저장 후 gate는 pending이다. `draft_steps`는 확인·대기 목적의 별도 초안이다.
외부 합성 Review가 실제 저장된 분석/Subject/Binding/현재 Context와 맞을 때만 accepted_for_analysis가 된다.
rejected는 최종 확정을 막고, blocked/구버전/근거 부족은 각각 오류 또는 REVIEW_REQUIRED로 구분한다.
accepted_for_analysis는 분석 검토다. 고객 승인·계약 승인·실행 권한은 모두 false다.
최신 견적 명시적 동의도 REVIEW_ACCEPTANCE 제안이며 실제 고객 최종 수락으로 전환하지 않는다.
조건부 동의·불명확한 변경은 CLARIFY_CUSTOMER, 무응답은 WAIT, 거절은 REVIEW_REJECTION이다.
검증된 변경의 영향에 따라 REVIEW_PRODUCTION_PLAN/REVIEW_ESTIMATE를 구성하고 가격을 계산하거나 확정하지 않는다.
기존 Schema, Step ID 유일성, depends_on 존재·DAG, verified change_id를 검사한다.
새 Step/Evidence/Context는 기존 Review에 붙일 수 없다. 새 분석/검토가 필요하다.

## Transaction 및 Migration

기존 Analysis/Review DB와 legacy handoffs를 보존한다. proposal_migrations v1, proposal_subjects,
proposal_handoffs, proposal_keys를 추가한다. Subject 버전은 negotiator.proposal-subject.v0.1이다.
기존 prompt/ruleset/schema const를 변경하지 않는다. 과거 분석은 자동 backfill하지 않는다.
새 Subject가 없는 과거 분석은 원본 조회가 가능하며 사후 확정은 중단한다.
Migration은 BEGIN IMMEDIATE 안에서 생성·검증하고 실패 시 Rollback한다. H20/X01은 테스트 DB의 반복 Migration과 기존 데이터 보존·Rollback을 검증한다.
최종 확정은 현재 Context, Proposal, 최신 Review, Output Schema, 중복·충돌 검사와 INSERT를 같은 write transaction에서 수행한다.
commit 전 실패는 정상 결과를 주지 않고, commit 후 응답 실패는 acknowledgement_unknown이며 재시도로 저장 결과를 확인한다.
business_key는 기존 요청 투영을 유지한다. 추가로 동일 프로젝트·응답 업무·Subject의 별도 재확정을 차단한다.
모든 신규 업무 기록은 FK/UNIQUE 및 UPDATE/DELETE/REPLACE 방지 trigger로 보호한다.

## Mock Adapter와 Runtime

Workflow는 기존 analyze/submit_review/finalize/current 조회를 연결한다. Review 저장이 재분석을 호출하지 않는다.
Mock PM은 같은 SQLite 안에서 현재 Handoff를 재검증하고 mock_attempts와 mock_receipts/mock_subjects만 저장한다.
수신 scope는 project_id/response_event_id/proposal_hash다. 다른 Handoff가 같은 scope로 오면 충돌한다.
Timeout/error는 receipt 없이 반환하고 unknown은 receipt commit 후 응답 불명확을 모사한다. 재시도는 duplicate다.
Mock receipt는 dispatch나 실제 제품 Agent 호출이 아니다. intent=proposal, integration_status=mock_only, delivery_status=not_dispatched를 유지한다.

## Execution Trace와 계측

workflow_traces는 append-only JSON/Hash다. 검증된 결과 Trace만 프로젝트 기록에 연결하며 검증 전 입력에는 내부 diagnostic_id만 사용한다.
동등 업무의 새 실행 ID 재시도는 제출된 검증 Trace와 original_analysis_id를 분리한다.
Analysis 결과에서 확인된 Reference/Schema/Context 검증, 분류·변경·영향·전략·Gate·저장 단계 결과를 기록한다.
이는 반환 결과에 근거한 단계 투영이며 단계별 소요 시간을 측정한 profiler는 아니다. 전체 Operation elapsed_ms를 측정한다.
Binding/Context/Reference/Subject Hash, 근거 참조, Review ID, 규칙 버전, 재시도 횟수, Journal 결과, Mock 수신/시도 수를 기록한다.
비공개 내부 추론·API Key·실고객 데이터는 기록하지 않는다. Trace 저장 실패도 정상 성공으로 반환하지 않는다.
OfflineMeter는 현재 동기 문맥의 socket.connect/getaddrinfo/bind/sendto audit event를 전송 전에 차단·계측한다.
실제 Backend/Agent/LLM gateway는 시도 수를 올리고 항상 거부한다. Demo에서는 이 시도와 성공 수가 모두 0인지 확인한다.
운영체제 전체 패킷 캡처나 임의 native extension/새 스레드의 네트워크 계측 결과로 확대 해석하지 않는다.

## 한계

자연어 처리는 기존 제한된 규칙 기반 엔진이다. 실제 서비스 인증·운영 TrustAnchor·외부 통합·STEP03 전체 업무 QA는 미검증이다.
MASTER V0.3 65자리 감사 Hash와 운영 TrustAnchor 승인 미확보는 REVIEW_REQUIRED로 유지한다.
합성 config는 로컬 호출자의 신뢰 설정이며 운영 인증을 대체하지 않는다.
