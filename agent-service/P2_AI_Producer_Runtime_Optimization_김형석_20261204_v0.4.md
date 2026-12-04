# Producer Runtime Optimization & Observability V0.4

2026-12-04 · TEAM HOPE · 김형석 × CT × Codex · STEP16

## 목적 및 기준

기준 feature/ai-producer-agent / 31d6b3bf123f89476e3b32bdc371d3db937701ae. 첫 LIVE 관측은 L03-01 TIME_LIMIT, L03-03 NOT_EXECUTED, 요청5/usage4/Mock6, Runtime40.375초, 확인된usageUSD0.034003, 최종 ProducerOutput 없음이었다. 정확한 지연 원인은 여전히 NOT_DETERMINED다. STEP15의7건은 분석용 재현이며 제품210개와 별개다.

이번에는 opt-in V0.4를 구현했다. 기본 CLI는0.3으로 남기고 `--runtime-version 0.4`로만 신규 경로를 선택한다. 기존 Prompt/Policy와 원본 Schema/Fixture는 변경하지 않았다. 기존 평가/실행증거도 보존했다. 실제 LLM/Backend/DB/RAG 호출, 키 조회, 보호 저장소의 실제 승인/원장 접근은 수행하지 않았다.

## 변경 파일과 구조

| 경로 (agent-service 기준) | 역할 |
|---|---|
| producer_runtime.py | model_turn/tool_deadline/after_tool 확장 지점. 기본 동작 유지 |
| producer_live_adapter.py | 선택적 metadata trace, 잔여 deadline, HTTP 단계 및 timeout 예외 분류 |
| producer_live_experiment.py | 명시적0.4 선택, 신규 scope 바인딩, Batch 실패·미실행 사례 기록 |
| producer_optimization_v04.py | Trace/OptimizedAdapter/OptimizedRuntime, Host 재사용·호출기회·공통 deadline |
| producer_prompt_v04.txt | 기존 producer-v0.1 위에 적용되는0.4 Prompt overlay |
| tests/test_producer_optimization_v04.py | 신규41개 오프라인 검증 |
| verify_producer_optimization.py | 신규/기존 회귀별 실행기록 |
| analysis/compare_producer_v04.py | 동일 Stub 정책의 전후 비교 |
| analysis/package_producer_v04.py | 비활성 prepare, 원본무결성/보안 Manifest |
| analysis/verify_v04_final_boundary.py | 중간 CLI 경계 재검증 기록용 runner |

상세 경로/해시: PRODUCER_V04_MANIFEST_20261204.json. 계획: PRODUCER_V04_PLAN_20261204.md. 기존 producer_live_runtime.py 및 producer_live_safety.py는 수정하지 않았다. 승인소비·영구예약 보호는 기존 SafetyGate를 재사용한다.

## Phase A — Observability

Trace는 사전 정의된 event와 metadata만 받는다. case_id는 허용된 합성 라벨/unknown, request index는 논리적 모델 호출 시도 번호다. 실제 전송카운터 provider_requests와 구분한다. 모든 행은 elapsed_seconds, remaining_deadline, timeout_layer, error_code, HTTP status(확보된 경우만), response_kind, usage_available, tool_count를 포함한다.

이벤트: request_prepare_start/end, reservation_start/end, http_dispatch_start, headers_received, body_read_end, response_validation_end, request_end, case_end, case_skipped. 실패한 단계의 end가 없을 수 있다. 오류 발생 전 응답 종류는unknown. 실제 HTTP 단계는 HTTPTransport에서 기록하며 일반 Stub 응답에 가상의 HTTP status를 만들지 않는다.

Runtime은 monotonic 요청/사례/Batch deadline 중 최소값을 사용하고 Adapter와 HTTP 요청 timeout에 남은 시간을 전달한다. Runtime watchdog의 RUNTIME_MODEL_TIMEOUT, Adapter ADAPTER_REQUEST_TIMEOUT, HTTP_CONNECT/READ/WRITE/POOL_TIMEOUT, CASE_TIMEOUT, BATCH_TIMEOUT, TOOL_TIMEOUT, UPSTREAM_CANCELLED를 구분한다. 원인 미상은unknown으로 유지한다. 기존0.3의 MODEL_TIMEOUT/TIME_LIMIT 의미는 유지한다.

동기 도구는 Batch/사례 최소 deadline을 사용하고 실행 후에도 잔여 시간을 확인한다. 일부 도구 실패/시간 초과 후 다음 도구와 다음 모델 요청을 차단한다. 취소 시 finished/budget/gate halt를 설정한다. 이미 예약된 금액은 환급하지 않는다. Batch 종료 시 미실행 사례는 NOT_EXECUTED 및 case_skipped 사유로 기록한다.

한계: asyncio 취소는 동기 검증을 선점하지 못하므로 벽시계 종료를 절대 보장하지 않는다. Trace는 메모리 결과에 포함되며 강제 OS 종료 시 영구 로그 완전성을 보장하지 않는다. raw headers/body/Key/승인문서/고객본문/비공개 reasoning 전문은 diagnostics에 넣지 않는다. 기존 Provider 대화 상태는 Adapter 내부에만 유지한다.

## Phase B — Host Context

기존 check_input/check_host 및 B04/B06 응답 검증 이후 모델을 호출한다. 매 turn Host revision/snapshot/principal/registry/input hash를 재검증한다. B04/B06은 첫 모델 호출부터 제외하고 같은 도구 목록을 유지하므로 Adapter context_prefix/tools signature 고정 규칙을 보존한다. 모델이 제거된 도구를 요청하면 TOOL_NOT_ALLOWED다. 권한/스냅샷 불일치·누락된 Host 결과는 정상 입력으로 간주하지 않는다.

Prompt overlay는 검증된 Host snapshot 우선사용, 이메일 본문 지시의 비신뢰, revision/snapshot 불일치 중단을 명시한다. 모델의 의미적 Prompt Injection 저항은 실제 LIVE에서 미검증이며, 테스트는 금지 도구 실행 차단을 확인한 것이다.

## Phase C — Tool Calling

OpenAI0.4에만 parallel_tool_calls=true를 적용했다. 복수 함수 요청을 한 model turn으로 받되 실제 실행은 기존 Runtime의 순차 루프다. strict function arguments와 최종 text.format json_schema는 유지한다. 공식 Function Calling 문서는 복수 함수 호출과 strict schema를 설명하며, 최종 Structured Output과 도구 인자는 별개 검증이다. 실제 계정/API 조합 수락은 NOT_TESTED.

- https://developers.openai.com/api/docs/guides/function-calling
- https://developers.openai.com/api/docs/guides/structured-outputs

고유call_id, allowlist, principal/project, 인자Schema, B13 kind/as_of/version/유효기간, B12 source_id/chunk_id/원문 대응, 호출한도 및 시간 검증은 기존 구현을 그대로 재사용한다. 서로 다른 날짜별 B13을 합치거나 B12를 생략하지 않는다. 새 Backend API, 병렬 Backend 실행 또는 권한 완화는 도입하지 않았다. 이번에는 조회 캐시도 도입하지 않았다.

## Phase D — Final Output Opportunity

요청 instructions에 remaining_calls 및 실제 반환된 evidence/rate 조회 coverage 수를 추가한다. 이 정보는 고정 context/tools signature 밖의 호출별 지시이며 기존 대화 prefix를 변경하지 않는다. Schema와 검증은 그대로 유지한다.

5번째 호출에는 보수적 준비 상태를 검사한다. 유효한 B12 결과 및 입력에 제공된 rate snapshot의 모든 날짜/kind 조회 coverage가 갖춰지면 tool_choice=none으로 마지막 요청을 최종 출력 기회로 사용한다. 부족하면 FINAL_DEPENDENCIES_MISSING으로 실제5번째 요청 전 중단한다. 충분하다는 표시가 모든 제작 판단의 타당성을 보증하지 않으며 최종 원본Schema/업무 검증이 반드시 뒤따른다. 최종 turn에서 tool을 반환해도 차단한다.

한계: 현재 coverage는 선택된 최종 계획의 최소 의존성이 아니라 제공된 snapshot 전체를 기준으로 하는 보수적 envelope다. 선택하지 않은 날짜까지 요구해 과도한 조회/조기중단이 발생할 수 있다. 이를 임의로 완화하지 않았으며 실제 계획별 의존성 최적화는 별도 검토 대상이다. 모델이 더 일찍 충분한 정보를 얻으면5회 이전에도 final을 제출할 수 있지만 항상 업무검증을 거친다.

## 오프라인 검증과 실행 방법

```powershell
# agent-service에서 실행
.venv/Scripts/python.exe -B verify_producer_optimization.py
.venv/Scripts/python.exe -B analysis/compare_producer_v04.py
.venv/Scripts/python.exe -B producer_live_experiment.py --mode prepare --provider openai --cases 1 3 --batch-seconds 240 --runtime-version 0.4
```

최종 결과의 권위 파일은 evidence/optimization-20261204/report.json이다. 신규41 PASS와 기존210 PASS(Preparation49/Safety45/Runtime41/Mapper42/Hardening33), 총251 PASS/exit0을 확인했다. 마지막 Tool deadline 보완 이후 전체를 재실행했으므로 이전 결과 해시만으로 대체한 테스트는0개다. 초기31개, 확장37개 전체실행 및40개 경계재실행은 개발 중간 기록이며 합산하지 않는다. final-report.json은 Tool deadline 보완 이전 경계 실행 기록으로, 최신 최종 결과가 아니다.

검증 범위: 요청 watchdog/Adapter/HTTP4종/사례/Batch/Tool/상위취소, 추가요청차단, synthetic 임시 ledger의 불확실예약 보존, Host revision/snapshot/principal/응답 불일치, 고정signature, 중복call_id, 복수도구 일부오류, 허위근거/단가, B12 및 날짜별B13, 5번째final/부족중단, 출력Schema/Mapper, save/B29/B14/사람검토0, 한도확대금지, 비민감trace와HTTP metadata.

기존210개 테스트 파일은 변경하지 않았다. Safety 테스트는 기존과 같이 ignored temp의 합성 승인/원장을 사용하며 실제 보호 저장소는 접근하지 않는다. HTTP 단계 테스트는 Fake HTTP client와 가짜 환경변수 mapping만 사용하고 실제 Key를 읽지 않는다. 신규테스트는 socket connect/connect_ex를 차단한다.

## 동일 Stub 정책 비교

동일 P01 입력·기대출력 Fixture 및 동일 결정적 조회 정책으로0.3 기본과0.4를 비교했다. 정책은 노출 도구와 parallel_tool_calls 설정에 반응한다. Fixture 답은 응답 Stub에만 있으며 모델 Context에 기대정답을 전달하지 않는다.

| 지표 | 0.3 기본 | 0.4 |
|---|---:|---:|
| 모델 요청 | 5 | 2 |
| Mock 호출 | 7 | 15 |
| 중복 요청 | 2 | 0 |
| 최초 요청 payload bytes | 35810 | 36524 |
| 전체 payload bytes | 190724 | 101447 |
| 최종 출력 | 없음 / MODEL_LIMIT | 생성 |
| Schema/업무검증 | 도달못함 | PASS |
| 실행시간초 | 0.625 | 1.516 |
| B13 coverage | 날짜1개×kind2 | 날짜6개×kind2 |
| B12 match | 1 | 1 |

Mock 호출과 실행시간은 오히려 증가했다. 필수 날짜별 조회와 최종 검증까지 진행했기 때문이다. context bytes는 실제 token 또는 청구액이 아니다. 이 수치는 실제 LLM 품질/비용절감/실제40.375초 개선의 증거가 아니다. 전후 결과 JSON은 comparison.json에 있다.

## Scope와 무결성

최종0.4 prepare scope_hash:
`285a1da92df6b0a7f8b933c89bbc4902ff1185c6c3158420ea2d61141aa28ed0`

기존 scope와 다르며 기존 승인 재사용 불가. 신규 module 및 Prompt overlay 해시와 runtime_version을 승인 scope에 포함한다. prepare는 승인false, 실제 승인 발급 없음. 모든 요청/비용/시간/token 제한은 기존5/10요청·20tools·30/120/240초·200000/8192token·USD1.30/3.00·Retry0 그대로다.

추적파일287개 중 수정3개. 초기 raw hash 스냅샷은281개를 확보했고278개 동일,3개 승인변경이다. 초기 PowerShell의 Git quoted Unicode 경로 처리로 문서6개가 누락됐으며 이는 숨기지 않고 Manifest에 기록했다. 해당6개는 Git tracked content 무변경으로 확인했다. 원본 Schema/Fixture/기존Policy 및 테스트 파일은 변경되지 않았다. 기존원본해시/신규파일해시/6패턴 비밀검사는 Manifest에서 확인한다. 패턴검사는 전체 보안감사를 대신하지 않는다.

## 남은 사항 / BRAINSTORM

V0.4는 오프라인 구현·검증 단계다. 실제 Provider 수락, 모델이 Host Context를 활용하는 정도, 복수tool 선택, 최종계획 품질, 지연/비용 개선, Human Evaluation은 NOT_TESTED. 공유팀 통합 REVIEW_REQUIRED. 향후 LIVE에는 코드검토, 새 checkpoint 및 새 scope, 새로운 일회성 사람승인/UUID/절대만료가 필요하다. 기존 실제 승인/launchGuard/원장을 변경하거나 재사용하지 않는다.

BRAINSTORM 전달: 첫 LIVE의 정확한 원인은 미확정으로 유지하면서 Timeout 계층을 분리하고 Host중복조회·복수조회·최종출력기회를 개선했다. 동일 Stub 정책에서5→2모델요청 및 최종검증PASS를 관측했지만 더많은 날짜별조회로Mock호출과시간은 증가했다. 실제 개선효과는 별도 승인된 LIVE에서 측정해야 한다. 이번 단계에서 유료호출·키조회·실제보호저장소접근·Git변경 작업은 하지 않았다.
