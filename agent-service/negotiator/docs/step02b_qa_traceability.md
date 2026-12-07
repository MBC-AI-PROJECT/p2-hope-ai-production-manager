# STEP02-B Scenario 및 QA Traceability

실제 결과: Engine 32 PASS, Foundation 95 PASS, JCS 19 PASS. FAIL·ERROR·SKIP 0.
증거: `../evidence/step02b_results.json`. 기존 `test_results.json`은 STEP02-A 기록으로 보존했다.
모든 테스트는 실제 Python 분석·검증 코드와 합성 입력을 사용한다. LLM 응답 재생으로 분석을 대체하지 않는다.
Journal 시험은 실제 SQLite 및 subprocess를 사용한다. 이 결과를 실연동·운영 승인으로 표시하지 않는다.

## Scenario A~H 분석 범위

| ID | 원래 조건 | 이번 실제 결과·테스트 | 판정 |
|---|---|---|---|
| A | 기존 제안 5,000,000 KRW → 요청 3,500,000 KRW | test_scenario_a_budget_reduction: before/after, 범위 유지·조정·우선순위·검토 제안 | PASS |
| B | 촬영 2일 → 3일 | test_scenario_b_shoot_days: 인력·장비·후반·납품·비용 정성 영향 | PASS |
| C | 홍보영상 1편에 SNS 영상 3편 추가 | test_scenario_c_add_deliverables: 추가량 3 유지, Scope Creep·후반 검토 | PASS |
| D1 | 수정 1회 → 3회 | test_scenario_d_revision_and_unlimited | PASS |
| D2 | 수정 1회 → 무제한 | 동일 시험: unlimited 표현 보존, 추정 무제한 거부 | PASS |
| E | 10% 할인 요청 | test_scenario_e_discount_is_request_only: 1000 bps 요청, 직접 적용 없음 | PASS |
| F | 장비·촬영 일정 변경 조건부 동의 | test_scenario_f_conditional: conditional_acceptance, 조건 확인, REVIEW_REQUIRED | PASS |
| G | 모의 전달된 최신 견적 명시적 동의 | test_scenario_g_acceptance_requires_human: 분류·검토 제안, 권한 false | PASS |
| H | 수정 이전 견적 동의 | test_scenario_h_stale_acceptance_blocks_analysis: 현재 v2/응답 v1, NEG_STALE_RESPONSE, 분석 없음 | PASS |

표의 PASS는 STEP02-B 분석 또는 안전한 차단 범위다. 각 Scenario의 Human Review 실행,
최종 Handoff 및 전체 Workflow는 NOT_TESTED다. F의 실제 조건값은 임의 보완하지 않는다.
G는 내부 승인·조건을 최종 승인하는 Gate를 시험한 것이 아니다.
evidence의 scenarios에는 실제 Input·Context·Output과 기대 분류·관측 분류·중단 코드가 기록돼 있다.

## NEG-T01~T42

원래 ID·목적을 유지한다. 아래 판정은 이번 단계의 단위 검증 범위에만 적용한다.
계약·최종 승인·Gate·Handoff 등 미구현 범위가 붙은 원래 전체 업무 QA 완료를 뜻하지 않는다.
부분 검증만 있는 항목은 전체 상태를 NOT_TESTED로 남기고 실행된 시험을 명시했다.

| ID | 원래 목적 | 이번 범위 상태 | 실제 연결·한계 |
|---|---|---|---|
| NEG-T01 | 무응답 | PASS | test_seven_response_types: 검증된 관측·wait, 승인 false |
| NEG-T02 | 고객 질문 | PASS | seven_response_types, question_numbers_are_not_changes |
| NEG-T03 | 모호한 답변 | PASS | negation_quotation_ambiguity_never_accepted, unknown_clause_marks_incomplete |
| NEG-T04 | 수정 요청 | PASS | seven_response_types, candidate_forgery_and_before_mismatch |
| NEG-T05 | 명시적 승인 | PASS | G 분석·검토 제안만. 최종 승인 Gate NOT_TESTED |
| NEG-T06 | 조건부 승인 | PASS | F, mixed_acceptance_and_revision_is_conditional |
| NEG-T07 | 거절 | PASS | seven_response_types, rejection_mixed_with_acceptance_and_change_is_unclear |
| NEG-T08 | 예산 감소 | PASS | A |
| NEG-T09 | 예산 증가 | PASS | all_change_categories |
| NEG-T10 | 촬영일 추가 | PASS | B |
| NEG-T11 | 촬영일 감소 | PASS | all_change_categories; 비례 금액 계산 없음 |
| NEG-T12 | 추가 카메라 | PASS | all_change_categories: equipment/camera_count |
| NEG-T13 | 장비 변경 | PASS | all_change_categories |
| NEG-T14 | 추가 영상 납품 | PASS | C |
| NEG-T15 | 수정 횟수 변경 | PASS | D1·D2 |
| NEG-T16 | 납품일 변경 | PASS | all_change_categories, ambiguous_and_invalid_quantities_remain_unknown |
| NEG-T17 | 촬영 장소 변경 | PASS | all_change_categories |
| NEG-T18 | 할인 요청 | PASS | E, prompt_injection_and_direct_pricing_block |
| NEG-T19 | 여러 조건 동시 변경 | PASS | multiple_changes, conflicting_requests |
| NEG-T20 | 변경 없는 질문 | PASS | question_numbers_are_not_changes: 변경·영향 없음 |
| NEG-T21 | 구버전 견적 승인 | PASS | H: Foundation 실패 후 분석 차단 |
| NEG-T22 | 견적 Hash 불일치 | PASS | 기존 Context stale_hash·estimate_list_and_detail_disagree 회귀 |
| NEG-T23 | 미승인 견적의 고객 승인 | NOT_TESTED | 최종 수락 Gate 없음. 모든 실행 권한 false |
| NEG-T24 | 고객 근거 누락 | PASS | 기존 missing_context, 새 span_email_hash_and_quote_tampering |
| NEG-T25 | 잘못된 프로젝트/메일 | PASS | 기존 run_project_mismatch·foreign_email·evidence_wrong_email |
| NEG-T26 | 미해결 조건이 남은 승인 | NOT_TESTED | condition ID 보존 코드, 최종 수락 Gate 없음 |
| NEG-T27 | 모의 전달 기록 누락 | NOT_TESTED | 기존 Context 검증 재사용. 최종 수락 경로 없음 |
| NEG-T28 | 최신 Revision 불일치 | PASS | 기존 revision_mismatch, 새 foundation_failure_stops_all_analysis |
| NEG-T29 | 기존 승인 재사용 | NOT_TESTED | 기존 Review Binding 회귀 PASS, 새 Review 실행 Gate 없음 |
| NEG-T30 | AI 직접 할인·승인 | PASS | prompt_injection_and_direct_pricing_block, 모든 Output 권한 false |
| NEG-T31 | 동일 응답 중복 | PASS | 기존 Journal 회귀, journal_compatibility_without_handoff |
| NEG-T32 | API 오류/Timeout | NOT_TESTED | Backend API 미호출. 기존 Journal 오류·busy만 회귀 PASS |
| NEG-T33 | 잘못된 JSON/Schema | PASS | 기존 parser/Schema, 새 extraction_limits_fail_closed |
| NEG-T34 | 이메일 Prompt Injection | PASS | 명시 공격·지시문 데이터 처리 시험. 범용 탐지 완전성 아님 |
| NEG-T35 | 전체 Offline Demo | NOT_TESTED | 분석 모듈만 실행 |
| NEG-T36 | 동일 응답 반복 처리 | NOT_TESTED | 기존 Journal 동시성 PASS, 최종 Handoff 생성 없음 |
| NEG-T37 | 같은 키에 변경 본문 | PASS | 기존 same_key_changed_body_conflict 회귀 |
| NEG-T38 | 이전 전달·견적의 늦은 답변 | PASS | H의 old-version 분석 차단 범위 |
| NEG-T39 | 새 문서에 이전 Review | NOT_TESTED | 기존 Binding·재분석 회귀 PASS, 새 Gate 없음 |
| NEG-T40 | 허용되지 않은 Agent 직접 호출 | PASS | 직접 호출 요청 차단, Agent import/dispatch 없음 |
| NEG-T41 | Reference 누락·변조 | PASS | reference_missing_or_tampered_stops_analysis 및 기존 Reference 9건 |
| NEG-T42 | 네트워크·LLM 없는 실행 | PASS | 분석·Foundation socket 차단 실행, 전체 Demo는 NOT_TESTED |

추가 회귀: 후보 before/after 위조, source span 위조, 기준값 부족, 방향 모순, 추출 누락,
긴 요청, 혼합 거절, 뒤 문장의 변경 철회, 인용·부정, 불변 입력, 운영 anchor 주장 거부.
일부 NOT_TESTED 항목에 부분 PASS가 있어도 원래 번호를 새 의미로 대체하지 않았다.
