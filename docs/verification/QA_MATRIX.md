# STEP 04 QA assertion audit

78 test methods PASS; QA IDs: 54 PASS, 0 REVIEW_REQUIRED, 0 FAIL, 0 NOT_TESTED.
Each ID links actual test methods, assertion source, independent expected values and measured call records in QA_ASSERTION_AUDIT.json.
The method count and subtest variant count are separate. Operational validation remains NOT_TESTED.

| ID | Scenario | QA verdict | Actual test methods |
|---|---|---|---|
| VER-T01 | 정상 이메일 문서 검증 | PASS | test_T01_T02_T03_normal_documents_and_no_human_approval |
| VER-T02 | 정상 견적 문서 검증 | PASS | test_T01_T02_T03_normal_documents_and_no_human_approval |
| VER-T03 | 정상 인보이스 문서 검증 | PASS | test_T01_T02_T03_normal_documents_and_no_human_approval |
| VER-T04 | 잘못된 JSON 입력 | PASS | test_T04_invalid_json_and_duplicate_keys |
| VER-T05 | 필수 필드 누락 | PASS | test_T05_missing_field_and_strict_versions |
| VER-T06 | 허용되지 않은 문서 유형 | PASS | test_T06_unsupported_target; test_H11_unsupported_action_handoff_cannot_dispatch |
| VER-T07 | 잘못된 프로젝트 연결 | PASS | test_T07_T08_T09_preflight_mismatch_never_reaches_adapter |
| VER-T08 | 구버전 문서 | PASS | test_T07_T08_T09_preflight_mismatch_never_reaches_adapter; test_T08_T09_backend_error_variants |
| VER-T09 | Content Hash 불일치 | PASS | test_T07_T08_T09_preflight_mismatch_never_reaches_adapter; test_T08_T09_backend_error_variants |
| VER-T10 | Backend HTTP 200 + result=failed | PASS | test_T10_http_200_failed_is_business_failure |
| VER-T11 | 필수 Evidence 누락 | PASS | test_T11_T16_evidence_diagnostics |
| VER-T12 | 존재하지 않는 Source ID | PASS | test_T11_T16_evidence_diagnostics |
| VER-T13 | 다른 프로젝트 근거 사용 | PASS | test_T11_T16_evidence_diagnostics |
| VER-T14 | 원문 또는 Chunk Hash 불일치 | PASS | test_T11_T16_evidence_diagnostics |
| VER-T15 | 미검수 RAG 자료 | PASS | test_T11_T16_evidence_diagnostics |
| VER-T16 | 주장과 근거 불일치 | PASS | test_T11_T16_evidence_diagnostics |
| VER-T17 | 누락된 견적 단가 | PASS | test_T17_T20_estimate_diagnostics |
| VER-T18 | 잘못된 인력·장비 일수 | PASS | test_T18_five_equipment_variants; test_T18_longer_rental_uses_approved_reference_and_preserves_input; test_T17_T20_estimate_diagnostics |
| VER-T19 | 변조된 Backend 금액 응답 | PASS | test_T17_T20_estimate_diagnostics; test_failed_check_status_is_preserved_in_handoff |
| VER-T20 | 미확정 수수료 및 세금 정책 | PASS | test_T17_T20_estimate_diagnostics |
| VER-T21 | Validation PASS, 사람 승인 없음 | PASS | test_T21_pass_does_not_grant_execution_or_approval |
| VER-T22 | Validation FAIL 상태에서 승인 요청 시도 | PASS | test_T22_failed_blocks_approval_eligibility |
| VER-T23 | 다른 문서의 Validation ID 재사용 | PASS | test_T23_wrong_validation_binding |
| VER-T24 | 변경된 문서에 구버전 승인 사용 | PASS | test_T24_old_approval_blocks_even_if_validation_passed |
| VER-T25 | 이메일 수신자 변경 | PASS | test_T25_recipient_change_is_detected_before_mock |
| VER-T26 | 조건부 고객 승인 | PASS | test_T26_T27_customer_types |
| VER-T27 | 고객 무응답을 승인으로 처리하는 시도 | PASS | test_T26_T27_customer_types |
| VER-T28 | 모의 전달 근거 누락 | PASS | test_T28_delivery_record_missing |
| VER-T29 | Producer GO이지만 검토 미완료 | PASS | test_T29_T30_production_review_and_transition |
| VER-T30 | 사람 검토만 있고 B29 결과 누락 | PASS | test_T29_T30_production_review_and_transition |
| VER-T31 | 미확인 선금을 입금 완료로 처리 | PASS | test_T31_T35_finance |
| VER-T32 | 선금 중복 차감 | PASS | test_T31_T35_finance |
| VER-T33 | 납품 승인 이전 최종 청구 시도 | PASS | test_T31_T35_finance |
| VER-T34 | Payment Snapshot 변경 | PASS | test_H01_T34_backend_failure_preserves_code; test_H02_T34_agent_conflict_and_approved_snapshot; test_T31_T35_finance |
| VER-T35 | 중복 인보이스 생성 위험 | PASS | test_T31_T35_finance |
| VER-T36 | 인증·권한 오류 | PASS | test_T36_auth_errors_do_not_retry |
| VER-T37 | Timeout 및 비정상 Backend 응답 | PASS | test_T37_timeout_and_malformed_response |
| VER-T38 | Idempotency 충돌 및 중복 이벤트 | PASS | test_T38_replay_is_not_blocked_and_result_is_defensively_copied; test_T38_conflict_is_distinct_from_replay |
| VER-T39 | Prompt Injection 및 권한 우회 | PASS | test_T39_document_cannot_select_mock_or_authority |
| VER-T40 | 전체 Offline Verification Demo | PASS | test_T40_D_and_E_complete_and_measured; test_cli_all_requires_completed_demo_status |
| VER-X01 | 요청/응답 연결 누락 | PASS | test_X01_binding_missing_is_not_pass |
| VER-X02 | 필수 검사 미수행 | PASS | test_X02_missing_required_check_is_not_pass; test_H05_missing_required_check_never_passes |
| VER-X03 | 미지 오류 코드 | PASS | test_X03_unknown_error_is_preserved |
| VER-X04 | Stale Validation | PASS | test_X04_stale_validation |
| VER-X05 | Pagination 누락 및 순환 | PASS | test_X05_pagination_completeness; test_H07_nonempty_unresolved_approval_list_is_not_absence; test_H12_malformed_page_record_fails_closed |
| VER-X06 | Mock 근거의 실제 근거 승격 시도 | PASS | test_X06_provenance_cannot_be_promoted |
| VER-X07 | Timeout 이후 중복 실행 | PASS | test_X07_timeout_is_not_reexecuted; test_timeout_with_new_key_cannot_execute_same_unknown_operation; test_H04_v02_timeout_new_key_is_blocked |
| VER-X08 | P00~P06 원본 보존 | PASS | test_X08_original_producer_package_remains_review_required |
| VER-X09 | 승인된 Invoice의 고정 Validation 연결 | PASS | test_X09_approved_invoice_immutable_validation |
| VER-X10 | 과거 Backend의 INVOICE 미지원 | PASS | test_X10_legacy_invoice_unsupported |
| VER-X11 | 정상 사람 검토+B29 합성 연결 | PASS | test_X11_synthetic_b29_binding |
| VER-X12 | B19 pending 합성 계약 | PASS | test_X12_explicit_pending_contract_and_no_automatic_b19 |
| VER-X13 | passed인데 errors 비어 있지 않음 | PASS | test_X13_passed_with_errors_is_invalid |
| VER-X14 | 동일 RULE_VERSION·다른 Backend commit | PASS | test_X14_same_rule_different_commit |

T18 closure: original crew-day assertions preserved; five independent equipment variants assert mismatch FAIL/FAIL, normal PASS, approved preparation-return PASS, missing trusted reference REVIEW_REQUIRED. All were executed. No amount engine was added.
T34 now distinguishes Backend failed/payment_snapshot_stale, Agent conflict despite Backend passed, and approved immutable invoice with additional payment.
See STEP04_QA_HARDENING_REPORT.md for limitations, hardening IDs and preservation evidence.
