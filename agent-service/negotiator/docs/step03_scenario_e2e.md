# STEP03 Scenario A~H End-to-End Results

기존 CLI Guide의 명령을 신규 TemporaryDirectory의 합성 SQLite에서 실행했다. 기존 개발 Journal에 의존하지 않았다.
증거: `../evidence/step03_business_qa_20261207_final.json`의 cli_reproduction.commands. 정확한 실행 경로·인수·stdout JSON·exit_code·seconds를 보존했다.

| Scenario | 분류 | 분석/Review/확정/Mock | 제안 |
|---|---|---|---|
| A | revision_requested | committed/committed/committed/received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| B | revision_requested | committed/committed/committed/received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| C | revision_requested | committed/committed/committed/received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| D1 | revision_requested | committed/committed/committed/received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| D2 | revision_requested | committed/committed/committed/received | REVIEW_PRODUCTION_PLAN, REVIEW_ESTIMATE |
| E | revision_requested | committed/committed/committed/received | REVIEW_ESTIMATE |
| F | conditional_acceptance | committed/committed/committed/received | CLARIFY_CUSTOMER |
| G | explicit_acceptance | committed/committed/committed/received | REVIEW_ACCEPTANCE |
| H | NEG_STALE_RESPONSE | blocked/미진행/미진행/미진행 | 없음 |

A 500만원→350만원, B 촬영2일→3일, C 홍보영상 외 SNS3편, D1 수정1회→3회/D2 무제한, E 10% 할인 요청을 보존했다.
F 장비·일정 조건은 확인 제안으로 남기고 G는 최신 견적에 대한 분석 검토 제안만 생성했다. H는 구버전을 현재 견적으로 적용하지 않았다.
A~G에서 입력/Reference/Context, 분류/변경/영향/전략, Immutable Subject, 합성 Review, Handoff, Current State와 Trace를 실제 실행·조회했다.
A~G의 Analysis 원본 handoff=null, Review는 합성 analysis_review_only, Mock은 not_dispatched다. 모든 관측 권한 플래그는 false다.
H 및 차단 사례에서 정상 Handoff/수신 기록은 없다. 실패를 임의 통과시키거나 원래 금액/조건을 변경하지 않았다.
최초 Mock calls/receipts=8/8, 재실행=16/8. 별도 프로세스의 개별 Scenario 실행도 같은 결과를 재현했다.
