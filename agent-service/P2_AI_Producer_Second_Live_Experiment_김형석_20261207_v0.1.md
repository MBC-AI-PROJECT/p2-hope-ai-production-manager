# P2 AI Producer — Second LIVE Experiment V0.1
2026-12-07 KST · TEAM HOPE · 운영자 김형석 · 분석 Codex

## 결론
CLI exit0 / REVIEW_REQUIRED. **L03-01 FAIL / RUNTIME_MODEL_TIMEOUT**, **L03-03 NOT_EXECUTED / PREVIOUS_CASE_FAILED**.
V0.4의 중복 조회 억제·복수 Tool Calling·계층별 관측성은 실제 실행에서 확인했으나 최종 제작 계획은 확보하지 못했다. 제작 품질 및 Human Evaluation은 평가 불가이며 점수는 미작성이다. 문서화 결과를 사람 검토 단계로 인계하며 재실행하지 않는다.

## 승인·실행·출처 경계
사용자가 STEP03에서 명시 승인한 OpenAI / gpt-6.1-terra / V0.4 / 합성 L03-01,L03-03 / MOCK ONLY 실험을 직접 실행했다.
사용자 보고: Credit USD4.91, auto-reload OFF, 신규 Producer V0.4 Key, 공급자 월간 지출설정 USD3.00. 이는 운영자 확인 진술이며 이번 분석에서 계정·키·Billing을 조회하지 않았다. 공급자 지출설정과 로컬 예약은 실제 청구 상한의 보증으로 다루지 않는다.
모델5/사례·10/전체, Mock Tool20/사례, 요청30/사례120/Batch240초, Input200000/Output8192 tokens, 예약USD1.30/사례·USD3.00/전체, retry0, 신규 일회성 승인 및15분 절대 만료 범위다.
Branch feature/ai-producer-agent / Local HEAD 1910eaba505746a5de6357465ccecb1387feaee8.
코드: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1910eaba505746a5de6357465ccecb1387feaee8
기준 scope 285a1da92df6b0a7f8b933c89bbc4902ff1185c6c3158420ea2d61141aa28ed0.
검토 스크립트 기준 SHA256 ea94bf501cd1d1f6e210ef4b41e45bdaa5f28e66c96a3a53c447c2e38e4b8633.
이 scope·모델은 승인 및 체크포인트 문맥이다. 결과3개에는 전체 승인 바인딩이 포함되지 않으므로 승인파일을 열어 사후 재검증했다고 주장하지 않는다.

보호 저장소에서는 사용자 지정 실험9a82d2b2-35ef-4363-97aa-d1aa7e1f3b15.results의 stdout.json/stderr.txt/execution.json만 읽었다. 최초 sandbox 읽기가 거부돼 해당3개 읽기 권한으로 재실행했다. ACL을 변경하지 않았다. 승인파일·launchGuard·consumed marker·영구 원장·API Key는 조회·변경하지 않았다.
원본3개는 작업 폴더 evidence/second-live-20261207에 byte-identical 사본으로 보존했다. 비민감 내용 수동 검토 및4종 패턴검사 탐지0. 패턴검사는 비밀정보 부재의 절대 보증이 아니다. source-manifest.json에 크기·SHA256·원본 재대조 기록을 남겼다.

## 실행 결과
실행 시작 2026-12-07T12:09:30.9922272+09:00, 종료12:10:08.0099736+09:00.
전체37.0177464초, live_started=true, script_error=null, stderr0bytes, exit_code0, status REVIEW_REQUIRED.
사용자 터미널 SESSION_API_KEY_REMOVED는 사용자 보고이며 키 상태는 별도 조회하지 않았다.

| 항목 | L03-01 | L03-03 |
|---|---|---|
| 상태/오류 | FAIL / RUNTIME_MODEL_TIMEOUT | NOT_EXECUTED / PREVIOUS_CASE_FAILED |
| 실제 실행 | LIVE_LLM, Runtime0.4 | case_skipped |
| 모델/Provider 요청 | 2 / 2 | 실행 없음; 개별 카운터 필드는 NOT_RECORDED |
| Usage | 1회 확보, 요청2 미확인 | NOT_EXECUTED |
| Mock Tool | 5회, 모두PASS | NOT_EXECUTED |
| Runtime | 36.20300000021234초 | NOT_RECORDED |
| disposition / 견적제출 | REVIEW_REQUIRED / false | 필드 NOT_RECORDED, 실행 없음 |
| ProducerOutput | NOT_RECORDED | NOT_EXECUTED |
| 최종 Schema/업무 검증 | 도달 결과 NOT_RECORDED | NOT_EXECUTED |
| SavePlan Preview / Estimator Handoff | NOT_RECORDED | NOT_EXECUTED |

전체 provider_requests2가 L03-01의2와 일치하고 L03-03은 index0 case_skipped다. 실행 안 한 사례를 실패한 제작 계획이나0점으로 취급하지 않는다.
tool_calls와 tool_audit는 동일5개 목록이며 합산하지 않았다. 요청2의 중복 request_end 이벤트도 두 번의 요청으로 세지 않는다.

## 실제 Tool Calling 및 근거 경계
| 순서 | operation / name | actor | 관측 | 시간 |
|---|---|---|---|---:|
|1|B04 get_project|host_preflight|PASS / memory_mock|0.063초|
|2|B06 get_project_emails|host_preflight|PASS / memory_mock|0.078초|
|3|B12 search_evidence|model_requested|PASS / memory_mock / SYN-RAG-L03-01|0.062초|
|4|B13 get_rates|model_requested|crew / as_of2026-12-21 / PASS|0.078초|
|5|B13 get_rates|model_requested|equipment / as_of2026-12-21 / PASS|0.078초|

requested5/allowed5/dispatched5/blocked0. Host2, 모델요청3. B04/B06 모델 재요청0.
요청1의 response_validation_end에서 response_kind=tool, tool_count3, usage_available=true를 확인했다. 세 도구가 한 응답에서 제안됐고 각각 순차 검증·실행됐다. 병렬 Backend 실행으로 표현하지 않는다.
B12는 memory_mock이지 실제 RAG 호출이 아니다. B13도 실제 Backend 조회가 아니다.
각 요청/응답 digest와 backend_request_id는 원문에 보존했다. SYN-RAG-L03-01은 응답 식별자이며 실제 evidence_id/chunk_id가 아니다. SYN-RATES-L03-01-3은 응답 식별자이며 rate_id가 아니다.
원문 결과에는 B12/B13 응답 본문, 개별 Evidence IDs/Rate IDs/금액/valid_from/valid_until이 없다. 도구 PASS는 실행 시 검증 성공 기록이며 본 분석에서 근거 적합성/날짜별 단가를 독립 재검증한 것은 아니다.
as_of2026-12-21은 조회 기준일이며 완성된 촬영 일정으로 해석하지 않는다.
관측된 도구 중 SavePlan 저장/B29/B14/사람검토 생성/고객 발송0. 실제 서비스 호출 없음으로 기록됐다.

## 요청별 Timing 및 Timeout
아래 시간은 diagnostics의 Trace 시작점 상대초다. Runtime 시작점과는 다르므로 trace case_end36.218초와 Runtime36.203초를 같은 측정값으로 취급하지 않는다.

| 항목 | 요청1 | 요청2 |
|---|---:|---:|
| prepare start/end | 0.234 / 0.234 | 6.218 / 6.218 |
| reservation start/end | 0.234 / 0.281 | 6.218 / 6.250 |
| HTTP dispatch start | 0.718 | 6.250 |
| headers received | 5.984 / HTTP200 | NOT_RECORDED |
| body read end | 5.984 | NOT_RECORDED |
| response validation end | 6.000 / tool3 | NOT_RECORDED |
| request end | 6.000 | 36.218 |
| prepare→end | 5.766초 | 30.000초 |
| dispatch→end | 5.282초 | 29.968초 |
| timeout_layer | unknown (오류없음) | runtime_model_watchdog |
| 오류 | 없음 | RUNTIME_MODEL_TIMEOUT |

요청2는 dispatch 이후 헤더·본문·Usage 수신 이벤트 없이 요청 deadline0에서 중단됐다. Runtime의 model watchdog 계층은 식별됐지만 HTTP connect/read/pool, 네트워크, 공급자 queue/생성 지연 중 정확한 원인은 NOT_DETERMINED다. 로그 부재는 공급자가 요청을 받지 않았거나 과금하지 않았다는 증거가 아니다.
요청2의 목적이 최종 계획 작성이었다고 확인할 수 없다. 응답이 없어 response_kind unknown이다. 코드상 마지막 호출 전용 전환은5번째 호출이고 실제로는2번째에서 중단됐다.
120초 사례/240초 Batch 또는 모델5회 한도 초과가 관측된 원인은 아니다. 요청2 request_end가 동일 시간/오류로2개 남았는데 Runtime model_turn과 상위 run 예외 경로에서 기록되는 것으로 코드와 일치한다. 중복 로그를 새로운 재시도나 추가 청구 요청으로 세지 않았다.
현재 관측은 raw HTTP 응답 전문이나 공급자 request ID/서버 시간 분석을 제공하지 않는다.

## Tokens와 비용
| 요청 | Input | Output | Reasoning | 예약USD | 확보 Usage 추정USD |
|---|---:|---:|---:|---:|---:|
|1|8020|167|43|0.116120|0.008855|
|2|NOT_RECORDED|NOT_RECORDED|NOT_RECORDED|0.130074 (차액 산출)|NOT_RECORDED|
|확인된 합계|8020|167|43|총0.246194|1회분0.008855|

Reasoning43은 Output167의 부분 항목이다. 별도 합산하지 않는다.
기록 당시 코드 단가 Input USD1/1M, Output USD5/1M로 8020/1M +167×5/1M =USD0.008855를 Decimal로 재계산해 기록값 일치를 확인했다. 이는 현재 공식 가격 조회나 실제 Billing 검증이 아니다.
Usage 미확인 요청 수=2−1=1. 미확인 요청에 대응하는 예약 차액=0.246194−0.116120=USD0.130074. 영구 원장을 읽어서 확인한 금액이 아니라 결과 JSON에 근거한 산출이다.
USD0.008855는 확보된1회 로컬 비용 추정만 의미하며 실험 전체 실제 비용은 NOT_RECORDED. 미확인 요청 tokens/청구를0으로 처리하거나 예약을 환급하지 않았다. 계정 잔액 변화도 추정하지 않았다.

## V0.3 대비 관측과 한계
동반 PRODUCER_LIVE_V03_V04_COMPARISON_20261207.md의 실제 비교표를 따른다.
첫 실험: 요청5/Usage4/Mock6/중복2/Runtime40.375초/예약USD0.620898/확보 Usage USD0.034003/계획없음.
이번: 요청2/Usage1/Mock5/중복0/Runtime36.203초/예약USD0.246194/확보 Usage USD0.008855/계획없음.
실제 개선으로 확인 가능한 것은 중복 Host 조회 억제, B12 포함3개 읽기 도구의 한 응답 요청, watchdog 계층 진단이다.
두 실험이 서로 다른 실패 진행 지점에서 끝나므로 요청 수·시간·비용 감소를 동일 성공 과업의 성능 개선으로 주장하지 않는다. Stub 비교는 실제 성능 근거로 사용하지 않았다.
복수 Tool 요청 응답은 실제 공급자와 수신·파싱까지 확인됐다. 최종 strict Structured Output의 생성·원본 Schema 수락·업무 검증 성공까지 입증하지 않는다.

## 제작 계획 및 Human Evaluation
stdout의 L03-01 result에는 output 및 save_request가 없다. 다음 전 항목 NOT_RECORDED:
고객 요구사항 요약, 제작 목적/콘셉트, Option A/B, 제작 범위, 인력/장비 구성, 촬영 일정, 후반 계획, 예산 고려/대안, 위험/Contingency, Evidence IDs, Rate IDs/유효기간, Estimator Handoff, SavePlan Preview.
L03-03의 해당 항목은 NOT_EXECUTED. Fixture나 새로운 제안으로 빈 계획을 보충하지 않았다.
최종 ProducerOutput 원본 Schema 검증, 최종 업무 규칙 검증, 최종 근거/단가 연결 검증은 NOT_TESTED(결과 미확보). 실행 중 Tool 검증 PASS와 구분한다. 분석용 JSON 파싱·해시·산술 검증은 정상 종료했으나 제품251개 테스트는 반복하지 않았다.
기존 HUMAN_RUBRIC_20261204.md의11항목을 그대로 유지한 동반 검토 자료를 작성했다. 사례별 score/reviewer/reviewed_at 모두 null, 총점 없음. 김형석에게 실패·미실행 증거를 인계하며 실제 계획 평가 자체는 보류한다.

## 산출물·보존·재현
- 본 기술 보고서.
- PRODUCER_LIVE_V03_V04_COMPARISON_20261207.md.
- PRODUCER_SECOND_LIVE_HUMAN_REVIEW_20261207.md.
- PRODUCER_DEVELOPMENT_LOG_20261207_STEP04.md.
- PRODUCER_SECOND_LIVE_BRAINSTORM_20261207.md.
- evidence/second-live-20261207: 원본3개 비민감 사본, source-manifest.json, analysis.json, 분석 전용 analyze.py.
- PRODUCER_SECOND_LIVE_EVIDENCE_20261207.zip: 공유용 증거 사본3개/manifest/analysis/원본 Rubric만 포함. 보호 저장소의 다른 파일은 포함하지 않음.
분석 스크립트는 지정 결과3개 읽기와 신규 사본 생성만 수행하며 기존 결과 덮어쓰기를 막기 위해 exclusive create를 사용한다. 전체 스크립트를 같은 디렉터리에서 반복 실행하지 않는다. 재검토는 저장된 JSON/manifest/표를 읽는 방식으로 가능하다.
실제 제품 코드 변경/유료 재호출/승인 재발급/보호 원본 변경/실제 Backend·DB·RAG/SavePlan 저장/B29/B14/발송/Commit/Push/PR/Merge 없음.
원격 SHA는 STEP01/사용자 CT 확인 기록에 근거하며 이번에는 로컬 HEAD 보존을 확인했다.
공식 Drive 파일명·부모·크기·SHA256 readback은 별도 receipt에 기록한다. 공식 저장 성공 전에는 저장 완료를 주장하지 않는다.

## 사람에게 남은 판단
계획 평가 보류 상태와 비용 미확인1건을 검토한다. 운영자가 새 Key별 실제 Billing을 확인해 전달하면 로컬 추정과 대조할 수 있다. 첫 LIVE Key별 귀속은 아직 불확실하다.
다음 진단/timeout 정책/재실험은 별도 과업과 신규 승인이 필요하며 이번 분석에서 한도 확대·자동 재시도·모델 전환을 제안 확정하거나 실행하지 않는다.
