# Offline Demo 실행 가이드 및 최종 결과

A: 계약·청구·정산, B: 선금 미확인, C: 납품 미수락, D: 승인 전 Snapshot 변경·새 문서, E: 승인본 불변, F: 중복·결과 유실, G: 배분 충돌, H: 종료 근거 부족을 실행한다. A의 사람 승인·입금 확인·납품 수락은 외부 합성 Harness가 공급하는 상태다. Finance가 실제 승인을 만든 것이 아니다.

재현 명령은 [FINAL_QA_REPORT](FINAL_QA_REPORT.md)에 있다. `tests/final_demo.py`의 DemoSession을 같은 프로세스에서 5회 유지하며 호출한다. 최초와 반복의 차이는 Journal의 Receipt 보유 여부다. Fixture 생성/Runtime 호출/Assertion을 포함하는 시간이며 실제 Backend 지연을 나타내지 않는다.

| Demo | 결과 | 최초 초 | Mock Mutation | Finance Function Trace |
|---|---|---:|---:|---|
| DEMO-A | PASS | 0.079344 | 1 | FIN-01, FIN-02, FIN-03, FIN-04, FIN-05, FIN-06, FIN-08, FIN-09, FIN-10, FIN-12 |
| DEMO-B | PASS | 0.020122 | 0 | FIN-01, FIN-02, FIN-03 |
| DEMO-C | PASS | 0.044537 | 0 | FIN-01, FIN-02, FIN-03, FIN-04 |
| DEMO-D | PASS | 0.035385 | 1 | FIN-01, FIN-03, FIN-06, FIN-07, FIN-08, FIN-09 |
| DEMO-E | PASS | 0.049152 | 0 | FIN-01, FIN-03, FIN-06, FIN-07, FIN-09, FIN-10, FIN-12 |
| DEMO-F | PASS | 0.053516 | 2 | FIN-01, FIN-02, FIN-03, FIN-04, FIN-05, FIN-06, FIN-08, FIN-09 |
| DEMO-G | PASS | 0.130451 | 0 | FIN-01, FIN-03, FIN-06, FIN-09, FIN-10, FIN-11 |
| DEMO-H | PASS | 0.109482 | 0 | FIN-01, FIN-03, FIN-06, FIN-09, FIN-10, FIN-12 |

최초 Mock Mutation 합계는 4건이다. 정상 B30/B33 및 결과 유실 후 효과가 적용된 Mock 호출을 포함한다. 동일 세션 반복 4회 추가 Mutation은 각각 0건이다. 금지 Tool Dispatch 및 실제 업무 호출은 0건이다. 반복 성공은 새 청구·새 승인 후보 생성이 아니라 원래 Receipt 재전달이다.

D-ID / F-ID / G-ID는 모두 PASS다. D-ID는 논리 ID·문서 ID·버전 혼합 차단, F-ID는 원래 Receipt와 path 충돌 및 별도 프로세스 재시작 차단, G-ID는 최신 승인 DOC2의 배분 참조와 누락·교환·구 ID 차단을 검증했다. 이 3개는 기본 A~H 시간과 분리했다.

[demo.json](evidence/step05/final-03/demo.json)에 매 실행 Input, 기대/실제 Assertion, Function Trace, Tool Ledger, Human Gate, Handoff Output, Mutation Count, seconds와 process_probes가 있다. `tests/final_demo.py`가 각 입력 변형을 재구성하므로 합성 Fixture의 실고객 사용은 없다. [성능](PERFORMANCE_BASELINE.md)에서 5회 분포를 확인한다.
