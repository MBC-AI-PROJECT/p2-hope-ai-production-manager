# STEP02-C.2 및 STEP02-C QA Traceability

기존 186건 + 신규 49건 = 235 PASS. FAIL/ERROR/SKIP 0/0/0. 별도 Discovery 216건은 중복 재실행이며 합산하지 않는다.
최종 증거: `../evidence/step02c_results_20261207_final.json`. 전체 NEG 업무 QA는 STEP03에서 별도 수행한다.

## H01~H22 개별 실제 결과

| ID | 실제 시험 | 판정 |
|---|---|---|
| H01 | `test_H01_proposal_before_review` | PASS |
| H02 | `test_H02_steps_bound_in_subject` | PASS |
| H03 | `test_H03_review_saved` | PASS |
| H04 | `test_H04_changed_step_blocked` | PASS |
| H05 | `test_H05_context_change_blocks_old` | PASS |
| H06 | `test_H06_final_handoff_matches` | PASS |
| H07 | `test_H07_original_unchanged` | PASS |
| H08 | `test_H08_duplicate` | PASS |
| H09 | `test_H09_key_conflict` | PASS |
| H10 | `test_H10_changed_review_no_duplicate` | PASS |
| H11 | `test_H11_pending_no_final` | PASS |
| H12 | `test_H12_rejected_and_blocked` | PASS |
| H13 | `test_H13_other_target` | PASS |
| H14 | `test_H14_graph_and_change_ids` | PASS |
| H15 | `test_H15_context_race` | PASS |
| H16 | `test_H16_restart` | PASS |
| H17 | `test_H17_crash_before` | PASS |
| H18 | `test_H18_crash_after` | PASS |
| H19 | `test_H19_write_failure` | PASS |
| H20 | `test_H20_migration_preservation` | PASS |
| H21 | `test_H21_history_not_current` | PASS |
| H22 | `test_H22_trust_and_authority` | PASS |

H20은 기존 C.1 분석 보존·반복 Migration, X01은 Migration 장애 Rollback을 추가 검증한다.
H15는 Context 선점 경합, X02/X03은 동시 확정/Mock 수신을 검증한다. H17/H18은 실제 subprocess 종료 및 재시작이다.
C.1 R15는 Review가 분석/legacy Handoff를 변경하지 않는 범위였다. H06~H10과 X02/F07은 실제 최종 Handoff 저장·중복 범위다.

## Workflow 및 추가 경계

| 그룹 | 실제 건수 | 결과 |
|---|---:|---|
| workflow | 9 | PASS |
| boundaries | 11 | PASS |
| review_findings | 7 | PASS |

W01~W09: 분리 Operation, Mock 중복·timeout/error/unknown, stale 수신, socket/gateway 차단 계측, Trace, 전체 CLI Demo.
X01~X11: Migration Rollback, 동시 확정/수신, 과거 재시도, Evidence 변조, append-only, injection, CLI 개별 명령, 6종 응답, Trace 저장 실패, 무응답 관측·위조.
F01~F07: 독립 리뷰의 중복 JSON key, Final Review 관계, CLI 오류, 미검증 Trace, 새 ID duplicate, Demo 거짓 성공, 같은 업무·Subject 재확정.

## NEG-T01~T42 현재 범위

원래 목적은 이전 추적표에서 보존했다. 아래 PASS는 명시한 Offline/단위 범위이며 운영 인증·전체 업무 승인 완료가 아니다.

| ID | 원래 목적 | 현재 판정 | 검증 근거 및 한계 |
|---|---|---|---|
| NEG-T01 | 무응답 | PASS | X11: 실제 무응답 관측·WAIT·위조 차단. 고객 승인 아님 |
| NEG-T02 | 고객 질문 | PASS | X09 question 및 기존 Engine 변경 없는 질문 |
| NEG-T03 | 모호한 답변 | PASS | X09 unclear, pending/확인 제안 |
| NEG-T04 | 수정 요청 | PASS | X09 및 A~E 실제 Workflow |
| NEG-T05 | 명시적 승인 | PASS | G: REVIEW_ACCEPTANCE·accepted_for_analysis, 세 권한 false. 고객 최종 수락 미실행 |
| NEG-T06 | 조건부 승인 | PASS | F: CLARIFY_CUSTOMER 및 조건부 승인 분리 |
| NEG-T07 | 거절 | PASS | X09 고객 거절 분류; H12 사람 Review 거절 시 확정 차단 |
| NEG-T08 | 예산 감소 | PASS | A; 기존 회귀 재실행 |
| NEG-T09 | 예산 증가 | PASS | all_change_categories; 기존 회귀 재실행 |
| NEG-T10 | 촬영일 추가 | PASS | B; 기존 회귀 재실행 |
| NEG-T11 | 촬영일 감소 | PASS | all_change_categories; 비례 금액 계산 없음; 기존 회귀 재실행 |
| NEG-T12 | 추가 카메라 | PASS | all_change_categories: equipment/camera_count; 기존 회귀 재실행 |
| NEG-T13 | 장비 변경 | PASS | all_change_categories; 기존 회귀 재실행 |
| NEG-T14 | 추가 영상 납품 | PASS | C; 기존 회귀 재실행 |
| NEG-T15 | 수정 횟수 변경 | PASS | D1·D2; 기존 회귀 재실행 |
| NEG-T16 | 납품일 변경 | PASS | all_change_categories, ambiguous_and_invalid_quantities_remain_unknown; 기존 회귀 재실행 |
| NEG-T17 | 촬영 장소 변경 | PASS | all_change_categories; 기존 회귀 재실행 |
| NEG-T18 | 할인 요청 | PASS | E, prompt_injection_and_direct_pricing_block; 기존 회귀 재실행 |
| NEG-T19 | 여러 조건 동시 변경 | PASS | multiple_changes, conflicting_requests; 기존 회귀 재실행 |
| NEG-T20 | 변경 없는 질문 | PASS | question_numbers_are_not_changes: 변경·영향 없음; 기존 회귀 재실행 |
| NEG-T21 | 구버전 견적 승인 | PASS | H: Foundation 실패 후 분석 차단; 기존 회귀 재실행 |
| NEG-T22 | 견적 Hash 불일치 | PASS | 기존 Context stale_hash·estimate_list_and_detail_disagree 회귀; 기존 회귀 재실행 |
| NEG-T23 | 미승인 견적의 고객 승인 | NOT_TESTED | 미승인 견적의 최종 고객 수락 업무 QA는 STEP03. 실제 승인 기능 없음 |
| NEG-T24 | 고객 근거 누락 | PASS | 기존 missing_context, 새 span_email_hash_and_quote_tampering; 기존 회귀 재실행 |
| NEG-T25 | 잘못된 프로젝트/메일 | PASS | 기존 run_project_mismatch·foreign_email·evidence_wrong_email; 기존 회귀 재실행 |
| NEG-T26 | 미해결 조건이 남은 승인 | NOT_TESTED | 미해결 조건의 최종 고객 수락 전체 QA는 STEP03. F는 조건 확인 제안만 |
| NEG-T27 | 모의 전달 기록 누락 | NOT_TESTED | 모의 전달 누락의 전체 수락 업무 QA는 STEP03. 기존 Context 단위 방어 유지 |
| NEG-T28 | 최신 Revision 불일치 | PASS | 기존 revision_mismatch, 새 foundation_failure_stops_all_analysis; 기존 회귀 재실행 |
| NEG-T29 | 기존 승인 재사용 | PASS | 기존 R07/R08 및 H05/H13, X05: 과거 Binding 재사용 차단 |
| NEG-T30 | AI 직접 할인·승인 | PASS | prompt_injection_and_direct_pricing_block, 모든 Output 권한 false; 기존 회귀 재실행 |
| NEG-T31 | 동일 응답 중복 | PASS | 기존 Journal 회귀, journal_compatibility_without_handoff; 기존 회귀 재실행 |
| NEG-T32 | API 오류/Timeout | NOT_TESTED | 실제 Backend API 장애는 미호출. W03/W09 로컬 Mock timeout/error/unknown만 PASS |
| NEG-T33 | 잘못된 JSON/Schema | PASS | 기존 parser/Schema, 새 extraction_limits_fail_closed; 기존 회귀 재실행 |
| NEG-T34 | 이메일 Prompt Injection | PASS | 명시 공격·지시문 데이터 처리 시험. 범용 탐지 완전성 아님; 기존 회귀 재실행 |
| NEG-T35 | 전체 Offline Demo | PASS | W08 및 최종 demo: A~H 실제 모듈/SQLite/합성 Review/Mock |
| NEG-T36 | 동일 응답 반복 처리 | PASS | H08, X02/X03/F07 및 Demo 재실행: 최종 제안/수신 중복 차단 |
| NEG-T37 | 같은 키에 변경 본문 | PASS | 기존 same_key_changed_body_conflict 회귀; 기존 회귀 재실행 |
| NEG-T38 | 이전 전달·견적의 늦은 답변 | PASS | H의 old-version 분석 차단 범위; 기존 회귀 재실행 |
| NEG-T39 | 새 문서에 이전 Review | PASS | 기존 R07/R08, H05/H21: 이전 Review/Handoff 차단, 새 분석 새 Review 허용 |
| NEG-T40 | 허용되지 않은 Agent 직접 호출 | PASS | 직접 호출 요청 차단, Agent import/dispatch 없음; 기존 회귀 재실행 |
| NEG-T41 | Reference 누락·변조 | PASS | reference_missing_or_tampered_stops_analysis 및 기존 Reference 9건; 기존 회귀 재실행 |
| NEG-T42 | 네트워크·LLM 없는 실행 | PASS | W05/W06 계측 차단 증명 및 최종 Demo 8개 호출 계수 0. 동기 Python 범위 |

REVIEW_REQUIRED: MASTER V0.3 감사 Hash 오류와 운영 TrustAnchor 승인. NOT_TESTED: 실서비스 인증·외부 통합·STEP03 전체 업무 QA.
