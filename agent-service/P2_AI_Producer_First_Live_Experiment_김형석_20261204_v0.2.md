# Producer First LIVE Experiment — 실제 결과 V0.2

2026-12-04 · TEAM HOPE · 운영자 김형석

## 결론

전체 CLI REVIEW_REQUIRED / exit0이지만 **L03-01 FAIL: TIME_LIMIT**, **L03-03 NOT_EXECUTED**다. 최종 ProducerOutput이 기록되지 않아 제작 계획 품질 및 Human Evaluation은 평가 불가다. V0.1 실행 대기 보고서는 보존했다. 실제 재호출·승인 재발급·제품 코드 수정은 하지 않았다.

지정된 결과 디렉터리의 stdout.json, stderr.txt, execution.json만 읽었다. 승인파일, launchGuard, consumed marker, ledger 및 API Key는 읽지 않았다. 원본은 수정하지 않았으며 검토 사본과 SHA256은 evidence/first-live-20261204에 기록했다.

## 실행 및 사례별 결과

시작 2026-12-04 17:40:25.2794420+09:00, 종료17:41:06.4972672+09:00. 전체41.2178252초. live_started=true, script_error=null, stderr0bytes. L03-01 Runtime40.375초, disposition REVIEW_REQUIRED, can_submit_estimate=false.

| 항목 | L03-01 | L03-03 |
|---|---|---|
| Runtime | FAIL / TIME_LIMIT | NOT_EXECUTED |
| 모델 요청 기록 | 5 | 0 (사례 미실행) |
| Usage 확보 | 4회 | NOT_EXECUTED |
| Mock 호출 | 6 | 0 (사례 미실행) |
| ProducerOutput | NOT_RECORDED | NOT_EXECUTED |
| 최종 Structured Output 검증 | NOT_RECORDED | NOT_EXECUTED |
| 최종 업무 규칙 검증 | NOT_RECORDED | NOT_EXECUTED |
| SavePlan Preview / Estimator Handoff | NOT_RECORDED | NOT_EXECUTED |

CLI는 첫 사례가 PASS가 아니면 순차 실행을 중단한다. exit0은 두 사례 성공의 증거가 아니다. provider_requests=5는 애플리케이션의 전송 시도 카운터이며 공급자 청구 기록과 동일하지 않다. 네 번의 usage와 모델 요청 Tool 기록은 실제 API 상호작용의 증거이나, 다섯 번째 요청의 공급자 처리/청구 여부는 NOT_RECORDED다.

## Mock Tool Calling

tool_counts requested6/allowed6/dispatched6/blocked0. tool_calls와 tool_audit는 같은 여섯 건의 중복 표현이므로 합산하지 않았다. 모두 memory_mock, GET, PASS다.

| 순서 | 호출 | actor | 세부 |
|---|---|---|---|
| 1 | B04 get_project | host_preflight | SYN-PROJECT-L03-01 |
| 2 | B06 get_project_emails | host_preflight | SYN-EMAIL-L03-01 |
| 3 | B04 get_project | model_requested | host와 request/response digest 동일 |
| 4 | B06 get_project_emails | model_requested | host와 request/response digest 동일 |
| 5 | B13 get_rates | model_requested | kind=crew, as_of=2026-12-21 |
| 6 | B13 get_rates | model_requested | kind=equipment, as_of=2026-12-21 |

Host2회/모델요청4회. B04/B06 재조회는 동일 요청 반복이며, B13 두 건은 kind가 달라 중복으로 판정하지 않는다. 실제 응답 본문과 개별 단가ID는 이 결과에 없고 digest 및 backend_request_id만 있다. B13의 SYN-RATES-L03-01-3는 응답 식별자이며 개별 rate_id가 아니다. 모델 Tool 요청과 전달 기록은 확인되지만 원시 Provider response 전문 및 HTTP 상태 코드는 NOT_RECORDED다.

SavePlan 실제 저장/B29/B14/사람검토 생성/B12 RAG 호출은 기록상0회. 실제 Backend/DB 호출 없이 Mock만 기록됐다. 모든 업무 규칙이 최종 통과했다고 확대 해석하지 않는다.

## Tokens 및 비용

| Usage 순번 | Input | Output | Reasoning | 예약USD | usage 추정USD |
|---|---:|---:|---:|---:|---:|
| 1 | 7913 | 29 | 13 | 0.114598 | 0.008058 |
| 2 | 8122 | 24 | 0 | 0.122074 | 0.008242 |
| 3 | 8501 | 28 | 0 | 0.125108 | 0.008641 |
| 4 | 8922 | 28 | 0 | 0.128372 | 0.009062 |
| 확인된 합계 | 33458 | 109 | 13 | 0.490152 | 0.034003 |

전체 예약USD0.620898. Usage 없는 요청에 대응하는 예약 차액USD0.130746. 다섯 번째 요청의 input/output/reasoning/usage 비용은 NOT_RECORDED이며 0으로 처리하지 않는다. Reasoning은 Output의 부분 항목으로 별도 가산하지 않는다. 코드 입력$1/출력$5 per1M 기준으로 33458×0.000001 +109×0.000005 =USD0.034003을 재계산했다. 이는 **확보된4회분의 로컬 추정**이며 실제 OpenAI Billing 금액 또는 실험 전체 확정 비용이 아니다. 불확실 예약을 환급하거나 원장을 초기화하지 않았다.

## 오류 해석 — 관측과 추론 구분

관측: TIME_LIMIT, Runtime40.375초, 모델/Provider 요청5, Usage4, 계획 없음. 인증/권한/Schema/Protocol 오류 코드는 기록되지 않았다. 개별 HTTP 지연, 응답본문, HTTP 상태는 NOT_RECORDED.

현재 producer_runtime.py의 model.complete는 요청별 model_timeout30초 wait_for로 감싸져 있고 producer_live_runtime.py는 TimeoutError를 TIME_LIMIT으로 변환한다. 120초 사례/240초 Batch보다 이른 종료이므로 **요청/모델 단계 timeout 가능성**이 높다. 그러나 단일 TIME_LIMIT과 총 시간만으로 네트워크·공급자 지연·로컬 처리 중 정확한 원인을 확정할 수 없다. 모델 요청 한도5에 도달했지만 기록된 오류는 MODEL_LIMIT가 아닌 TIME_LIMIT이다.

향후 검토 후보: 요청별 구간 타이밍/응답 상태의 비민감 관측성, 초기 B04/B06 중복 조회, 모델 출력 정책 및 시간 제한 적합성. 이번에는 코드 수정, 한도 확대, 재실험을 하지 않았다.

## 제작 계획 분석

모델이 생성한 최종 제작 요구 요약·콘셉트·범위·인력·장비·촬영일정·후반계획·예산대안·위험·근거/단가ID·Estimator Handoff는 NOT_RECORDED다. get_rates 날짜를 확정 촬영 일정으로 해석하지 않으며 fixture 내용이나 새 제안을 모델 출력처럼 채우지 않는다. L03-03은 전 항목 NOT_EXECUTED.

## Human Evaluation 및 인계

HUMAN_RUBRIC_20261204.md 원본11항목을 보존했다. 동반 PRODUCER_FIRST_LIVE_HUMAN_REVIEW_20261204.md에서 모든 점수 null로 두고 L03-01은 최종 계획 부재, L03-03은 미실행 사유를 기록했다. 김형석이 직접 검토하기 전 점수·총점·통과 판정은 생성하지 않는다. 안전 경계 관측은 제작 품질 점수와 별개다.

STEP11 보호 저장소는 당시 생성 후 PRIVATE_STORAGE_PASS/exit0, 상속차단, 현재사용자·SYSTEM·Administrators만 FullControl, symlink/junction 없음이었다. STEP13 Preflight에서 재확인했다. 이 보고서는 개인SID·컴퓨터명·승인/원장 내용을 제외한다. 이번에는 지정된 결과3개 외 보호 저장소를 탐색하지 않았다.

공식 저장 검증은 별도 STEP14 Drive receipt에 기록한다. 실제 Billing 확인과 원인 분석 후 재실험이 필요하면 새로운 사람 승인을 받아야 하며 기존 승인을 재사용하지 않는다.
