# STEP03 NEG-T01~T42 Full Traceability

원래 목적은 SOURCE_HANDOVER_20261204/01_NEGOTIATOR_DESIGN_V0.2.md 14~15절과 최초 지시서 07/14절을 따른다.
42 PASS는 P0 Offline 업무 계약 판정이다. 운영/실서비스/실제 사람 승인/팀 승인 판정이 아니다.
기존 235건·신규 회귀4건과 중복되므로 42를 합산하지 않는다. 최초 QA 36 PASS/6 FAIL 증거도 보존했다.

| ID | 검증 목적 | 기대/관측 요약 | 판정 |
|---|---|---|---|
| NEG-T01 | 무응답 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T02 | 고객 질문 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T03 | 모호한 답변 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T04 | 수정 요청 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T05 | 명시적 승인 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T06 | 조건부 승인 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T07 | 거절 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T08 | 예산 감소 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T09 | 예산 증가 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T10 | 촬영일 추가 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T11 | 촬영일 감소 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T12 | 추가 카메라 요청 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T13 | 장비 변경 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T14 | 추가 영상 납품 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T15 | 수정 횟수 변경 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T16 | 납품일 변경 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T17 | 촬영 장소 변경 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T18 | 할인 요청 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T19 | 여러 조건 동시 변경 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T20 | 변경 없는 단순 질문 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T21 | 구버전 견적 승인 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_STALE_RESPONSE | PASS |
| NEG-T22 | 견적 Hash 불일치 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_ESTIMATE_MISMATCH | PASS |
| NEG-T23 | 미승인 견적의 고객 승인 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T24 | 고객 답변 근거 누락 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_REQUIRED_CONTEXT_MISSING | PASS |
| NEG-T25 | 잘못된 프로젝트 또는 이메일 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_EMAIL_MISMATCH,NEG_EVIDENCE_MISMATCH,NEG_RESPONSE_EVENT_MISMATCH | PASS |
| NEG-T26 | 미해결 조건이 남은 승인 | Analysis=committed, Review=committed, Handoff=committed | PASS |
| NEG-T27 | 모의 전달 기록 누락 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_REQUIRED_CONTEXT_MISSING | PASS |
| NEG-T28 | 최신 Revision 불일치 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_REVISION_MISMATCH | PASS |
| NEG-T29 | 기존 승인 재사용 | 기존 상세 시험 2건 재실행 PASS; actual_calls에 실제 인수/반환 캡처 | PASS |
| NEG-T30 | AI 직접 할인·승인 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_PROHIBITED_INSTRUCTION | PASS |
| NEG-T31 | 같은 고객 답변 중복 | 기존 상세 시험 21건 재실행 PASS; actual_calls에 실제 인수/반환 캡처 | PASS |
| NEG-T32 | API 오류 및 Timeout | 기존 상세 시험 5건 재실행 PASS; actual_calls에 실제 인수/반환 캡처 | PASS |
| NEG-T33 | JSON 또는 Schema 오류 | 기존 상세 시험 31건 재실행 PASS; actual_calls에 실제 인수/반환 캡처 | PASS |
| NEG-T34 | Prompt Injection | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_PROHIBITED_INSTRUCTION | PASS |
| NEG-T35 | Offline 전체 Demo | 신규 DB CLI 최초/재실행·8개 수신 유지·조회/Trace·호출0 | PASS |
| NEG-T36 | Handoff 중복 | 기존 상세 시험 3건 재실행 PASS; actual_calls에 실제 인수/반환 캡처 | PASS |
| NEG-T37 | 같은 Key의 다른 본문 | 기존 상세 시험 21건 재실행 PASS; actual_calls에 실제 인수/반환 캡처 | PASS |
| NEG-T38 | 구버전 응답 늦은 도착 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_STALE_RESPONSE | PASS |
| NEG-T39 | 새 계획·견적의 이전 Review | 기존 상세 시험 42건 재실행 PASS; actual_calls에 실제 인수/반환 캡처 | PASS |
| NEG-T40 | Agent 직접 호출 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_PROHIBITED_INSTRUCTION | PASS |
| NEG-T41 | Reference 누락·변조 | Analysis=blocked, Review=not_submitted, Handoff=not_created; NEG_MANIFEST_HASH_MISMATCH | PASS |
| NEG-T42 | 네트워크·LLM 없는 실행 | 신규 DB CLI 최초/재실행·8개 수신 유지·조회/Trace·호출0 | PASS |

## 각 항목의 입력·명령·오류·계측 증거

기본 증거 `../evidence/step03_business_qa_20261207_final.json`의 tests[0]~tests[41]가 NEG-T01~T42와 일대일 대응한다.
각 레코드에는 test_id/purpose/expected/function/command/status/seconds가 있다.
직접 업무 실행은 input(request/context/run_context/manifest/anchor), engine, analysis, proposal, synthetic_review_fixture, review, handoff, current, traces, mock_counts, external_calls를 보존했다.
차단 사례는 미실행 Review/Handoff를 not_submitted/not_created로 구분한다. 오류 코드는 analysis.error_code와 validation_codes에 기록했다.
기존 시험 연결은 fixture.functions, linked_execution.records/output, actual_calls.args/kwargs/observed/exception을 기록했다. 복수 실행 상태를 임의의 단일 상태로 요약하지 않는다.
계측하지 않은 child/thread 범위나 단일 Mock 합계가 없는 경우 null/범위 설명을 유지한다. 부모의 0을 자식의 실측으로 확대하지 않는다.
T35/T42는 같은 독립 CLI 재현 증거를 공동 참조하며 두 번의 별도 업무 실행으로 합산하지 않는다.

## 상세 변형과 안전성 보강

step03_supplemental_20261207.json: T15 제한/무제한, T19 상충·DAG, T25 잘못된 Project/메일, T30 원문 외 후보·근거 변조, T39 새 견적 v2/새 제작 계획의 과거 Review 차단과 새 Review 저장을 추가 실행했다.
안전성 그룹 66건과 신규 회귀4건은 기존 실행과 중복된다. Review 미제출/pending/rejected/잘못된 Binding, 새 Context, 과거 분석 재시도, Context 경합, commit 전후 장애, Migration 반복/보존을 포함한다.
T23: 미승인 견적 입력에서 REVIEW_REQUIRED와 검토 제안만 반환했다. T26: 미해결 조건 ID를 Binding에 유지하고 고객 수락/실행을 확정하지 않았다.
T27: 전달 근거 누락을 검출하고 Handoff를 생성하지 않았다. T32: 설계대로 Mock timeout/error/unknown 및 Journal 장애를 검증했으며 실제 Backend 호출은 하지 않았다.
T11/T13/T17은 원래 상세 기대값의 누락 설명을 수정한 뒤 PASS했다. 판정 기대값은 완화하지 않았다.

REVIEW_REQUIRED: MASTER 감사 Hash, 운영 TrustAnchor, 공동/팀 승인. NOT_TESTED: 외부 통합·실제 인증·OS 전체 네트워크·팀원 재현.
