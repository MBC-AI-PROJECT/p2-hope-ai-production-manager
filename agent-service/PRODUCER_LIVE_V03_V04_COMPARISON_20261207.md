# V0.3 / V0.4 실제 LIVE 결과 비교
2026-12-07 · TEAM HOPE · 김형석 · STEP04

출처: 첫 LIVE 공식 V0.2 보고서 및 로컬 evidence/first-live-20261204; 두 번째 LIVE 지정 결과3개와 evidence/second-live-20261207/analysis.json. Stub 결과는 사용하지 않았다.

| 항목 | 첫 LIVE V0.3 | 두 번째 LIVE V0.4 |
|---|---|---|
| 실행일 | 2026-12-04 | 2026-12-07 |
| L03-01 | FAIL / TIME_LIMIT | FAIL / RUNTIME_MODEL_TIMEOUT |
| L03-03 | NOT_EXECUTED | NOT_EXECUTED / PREVIOUS_CASE_FAILED |
| CLI / exit | REVIEW_REQUIRED / 0 | REVIEW_REQUIRED / 0 |
| 모델/Provider 요청 기록 | 5 | 2 |
| Usage 확보 | 4 | 1 |
| Usage 미확인 요청 | 1 | 1 |
| Mock Tool 합계 | 6 | 5 |
| Host / 모델요청 Tool | 2 / 4 | 2 / 3 |
| 모델의 B04/B06 중복 | 2 | 0 |
| B12 근거 조회 | 0 | 1, PASS, memory_mock |
| B13 단가 조회 | 2, crew/equipment | 2, crew/equipment |
| B13 as_of | 2026-12-21 | 2026-12-21 |
| 한 응답의 복수 Tool | 관측되지 않음 | 요청1 응답에3개, 실제 순차 검증·실행 PASS |
| L03-01 Runtime | 40.375초 | 36.203초 |
| 전체 운영 스크립트 | 41.2178252초 | 37.0177464초 |
| 확인된 Input / Output / Reasoning | 33458 / 109 / 13 | 8020 / 167 / 43 |
| 총 예약 USD | 0.620898 | 0.246194 |
| 확보 Usage 추정 USD | 0.034003 (4회) | 0.008855 (1회) |
| Usage 미확인 예약 차액 USD | 0.130746 | 0.130074 |
| 실제 공급자 총청구 | NOT_RECORDED | NOT_RECORDED |
| 최종 ProducerOutput | NOT_RECORDED | NOT_RECORDED |
| SavePlan Preview / Human Evaluation | 미확보 / 평가 불가 | 미확보 / 평가 불가 |

두 번 모두 계획 생성에 실패했다. 요청 수·실행 시간·확보 Usage 비용은 서로 다른 실패 진행 지점의 관측값이다. 이를 성공 작업당 비용 절감, 모델 성능 향상 또는 제작 품질 개선으로 일반화하지 않는다.
확인된 변화는 중복 Host 조회2→0, 한 응답에서3개 읽기 도구 요청, B12 조회 도달, 중단 계층 식별이다.
총 요청 수2는 애플리케이션 전송 시도 기록이며 공급자 청구 완료 횟수가 아니다.
Reasoning은 Output에 포함되며 다시 더하지 않는다. 불확실한 예약을 환급하거나0으로 처리하지 않는다.
