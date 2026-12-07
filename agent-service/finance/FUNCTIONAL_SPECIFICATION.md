# FIN-01~12 구현 추적

상세 업무 정의는 승인 [Architecture V0.2](https://drive.google.com/file/d/1GPwcLGm82D0sG6_4Pl1XoXQnCUrTaZIS/view)를 따른다. 아래는 실제 구현과 개발 테스트 연결이며 STEP 05 시나리오 인증 판정이 아니다.

| 기능 | workflow_engine.py 메서드 | 핵심 판정 | 개발 테스트 |
|---|---|---|---|
| FIN-01 | contract_review | active·KRW·scope·revision·요약/상세·견적 근거 | test_fin01, test_scope_revision, test_money |
| FIN-02 | deposit_review | 선금 필요/충족, pending 제외 | test_fin02_pending, test_fin02_not_required |
| FIN-03 | payment_monitoring | 전체 페이지·중복·confirmed actor/evidence/revision | test_fin03_evidence, test_pagination |
| FIN-04 | billing_review/delivery | delivered와 accepted 구분, 수락 근거 | test_fin04 |
| FIN-05 | mutation(B30) | 준비조건·중복 없음·claim·body 제한 | test_fin05, test_duplicate_invoice |
| FIN-06 | snapshot_review | 현재/역사 Snapshot 근거, 승인본 역사 보존 | test_fin06_fin07, test_snapshot_unchanged |
| FIN-07 | revise/mutation(B33) | 최신 미승인·변경 있음·새 tuple | test_fin06_fin07, test_id_mix, test_approved_immutable |
| FIN-08 | verification_handoff | 최신 tuple 후보, B18 직접 호출 없음 | test_fin08_fin09, test_verification_mapping |
| FIN-09 | approval_review | validation·B21 전체 연결·신뢰 사람, 후보만 | test_bad_validation, test_bad_approval |
| FIN-10 | balance_review | B24/B32 현재 잔액 비교, 역사 청구액 분리 | test_fin10 |
| FIN-11 | allocation_review | 최신 승인·confirmed·가용량 근거·중복쌍 | test_fin11, test_allocation_id_swap |
| FIN-12 | closure_review | awaiting_payment·수락·승인·0잔액·pending없음·조건clear | test_fin12, test_closure_pending_not_zero |

실제 구현 Workflow: contract_review, billing_review, draft_invoice, revise_invoice, settlement_review, allocation_review. FIN-02의 추천은 지급 근거를 검증한 뒤 판정한다. 실패 뒤 downstream 업무를 계속 실행하지 않는다. 미실행 기능을 PASS로 채우지 않는다.

승인본은 수정하지 않는다. 종료 가능 출력도 READY_FOR_HUMAN_REVIEW이며 프로젝트 전이를 실행하지 않는다. 가용 배분량 또는 미해결 고객조건이 불명확하면 UNKNOWN이다. 부분 추가 배분 정책은 임의로 확정하지 않는다.

## STEP 05 최종 업무 검증

위 개발 Method 연결을 유지하고 최종 공식 QA로 개별 기능을 확인했다. 모든 기능은 독립 Mock 범위 PASS다. 입력은 schemas/input.json의 workflow와 문서 tuple, 출력은 schemas/output.json의 function_results/financial_snapshot/handoff다. 공통 Guard 실패 시 downstream 중단, 부족 근거는 UNKNOWN/REVIEW_REQUIRED이며 권한은 CONTRACT_BOUNDARIES를 따른다.

| 기능 | 최종 대응 QA | 관측 핵심 |
|---|---|---|
| FIN-01 | T01~06 | 계약·금액·scope 거부와 정상 판정 |
| FIN-02 | T07~10 | confirmed 선금과 pending 분리 |
| FIN-03 | T11~15 | 지급 근거·중복·pagination·오류 |
| FIN-04 | T16~20 | accepted 근거 전 청구 차단 |
| FIN-05 | T21~25 | B30 1회, 응답 불명확 시 중단 |
| FIN-06 | T26~27 | 현재 Snapshot 변경 검출 |
| FIN-07 | T28~30, ID01~04 | B33 새 tuple·승인본 불변 |
| FIN-08 | T31, ID05 | 최신 tuple 후보, B18 호출 0 |
| FIN-09 | T32~35 | 검증·사람 승인 후보, 우회 차단 |
| FIN-10 | T36~37 | 역사 청구액/현재 잔액 분리 |
| FIN-11 | T38~40, ID06 | 배분 검토만, B34 호출 0 |
| FIN-12 | T41~45 | 종료 근거 부족 시 차단, 전이 0 |

실제 입력·출력·실패 상태·evidence는 QA_MATRIX의 해당 ID와 qa-73.json에 연결된다. 승인·입금·프로젝트 종료의 실행 기능은 제공하지 않는다.
