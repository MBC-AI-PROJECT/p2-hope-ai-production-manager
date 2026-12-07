# Scenario A~H 실제 Offline 실행 결과

2026-12-07. 최종 증거: `../evidence/step02c_results_20261207_final.json`의 demo/stdout/scenarios.
각 행의 분석·변경·영향·전략·Review·Handoff 전체 JSON을 해당 증거에 보존했다. 실제 승인이나 dispatch가 아니다.

| Scenario | 분류 | Analysis / Review / Handoff / Mock | 최종 Step |
|---|---|---|---|
| A | revision_requested | committed / committed / committed / received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| B | revision_requested | committed / committed / committed / received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| C | revision_requested | committed / committed / committed / received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| D1 | revision_requested | committed / committed / committed / received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| D2 | revision_requested | committed / committed / committed / received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| E | revision_requested | committed / committed / committed / received | REVIEW_ESTIMATE |
| F | conditional_acceptance | committed / committed / committed / received | CLARIFY_CUSTOMER |
| G | explicit_acceptance | committed / committed / committed / received | REVIEW_ACCEPTANCE |
| H | NEG_STALE_RESPONSE 차단 | blocked / 미진행 / 미진행 / 미진행 | 없음 |

A 500만원→350만원, B 촬영2일→3일, C 홍보영상 외 SNS3편, D1 수정1회→3회/D2 무제한, E 10% 할인 요청을 그대로 분석했다.
F의 장비·일정 조건은 추가 확인 대상으로 유지하고 G는 분석 내용 검토만 수락했다. H의 구버전 견적은 재사용하지 않았다.
A~D는 범위·일정·인력·비용의 정성 영향과 재계획/견적 검토, E는 할인 검토만 제안한다. 금액 충족·할인 승인·고객 최종 수락을 보장하지 않는다.

최초 Mock 계수: `{'mock_calls': 8, 'mock_receipts': 8}`. 재실행: `{'mock_calls': 16, 'mock_receipts': 8}`.
재실행은 A~G의 기존 분석·Review·Handoff·수신 receipt를 재사용한다. H는 같은 구버전 오류로 차단된다.
외부 호출 시도/성공: {"network_attempts": 0, "network_successes": 0, "backend_attempts": 0, "backend_successes": 0, "agent_attempts": 0, "agent_successes": 0, "llm_attempts": 0, "llm_successes": 0}.
계측 범위와 한계는 step02c_technical_design.md를 따른다. 실제 외부 통합 성공으로 표시하지 않는다.
