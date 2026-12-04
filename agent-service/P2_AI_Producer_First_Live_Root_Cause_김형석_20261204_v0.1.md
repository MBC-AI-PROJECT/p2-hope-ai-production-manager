# First LIVE Root Cause / Optimization Plan

2026-12-04 · TEAM HOPE · 기준31d6b3bf123f89476e3b32bdc371d3db937701ae

## 결론

첫 LIVE의 정확한 지연 원인은 **NOT_DETERMINED**. 관측된 TIME_LIMIT은 요청/모델 단계와 사례 단계가 공유하는 오류이므로 공급자 지연·네트워크·준비/검증 지연을 구분할 수 없다. 마지막 요청이 최종 제작계획 생성이었는지도 NOT_DETERMINED다. 원본 결과는 요청5/usage4/Mock6/Runtime40.375초이며120초 사례·240초 Batch 한도까지 도달한 기록은 없다.

확인된 구조적 문제는 동일30초의 중첩 wait_for와 오류 계층 정보 손실, 검증된 Host 결과가 있음에도 B04/B06 재노출, parallel_tool_calls=false 및 최종 출력용 호출 기회 별도 확보 부재다. 이것들은 개선 대상이지 실제 지연의 확정 원인은 아니다.

## Timeout 경로

| 계층 | 시작/범위 | 처리 |
|---|---|---|
| Runtime 외부 wait_for | producer_runtime._run, model.complete 전체30초 | Adapter CancelledError 재전파, 외부 TimeoutError → live wrapper TIME_LIMIT |
| Adapter 내부 wait_for | payload 준비·예약 후 transport.send30초 또는 batch 잔여 | TimeoutError → MODEL_TIMEOUT; gate.remaining이 소진됐으면 BATCH_TIMEOUT |
| HTTP client | httpx2.AsyncClient timeout, 연결/읽기 등 client 계층 | httpx2.ReadTimeout은 asyncio TimeoutError와 다르며 현재 일반 MODEL_RESPONSE_OR_TRANSPORT_ERROR로 축약 |
| 사례 asyncio.timeout | live Runtime run의120초, Host/모델/도구 포함 | 취소가 context 밖 TimeoutError가 되면 TIME_LIMIT |
| Tool deadline | Runtime 시작+active_seconds | 동기 도구 수행 중에도 TIME_LIMIT 가능 |
| Batch | SafetyGate 생성부터 monotonic240초, CLI asyncio.timeout(remaining) | CLI catch TimeoutError → BATCH_TIMEOUT; gate 검사에서도 BATCH_TIMEOUT |

Runtime 외부 타이머가 Adapter 내부보다 먼저 시작하고 준비·예약 시간을 포함한다. 같은30초라도 외부가 먼저 취소하여 MODEL_TIMEOUT 대신 TIME_LIMIT이 보일 수 있다. asyncio timeout은 동기 작업을 선점하지 못하며 취소 정리에 시간이 더 걸릴 수 있어 물리적 벽시계 종료를 절대 보장하지 않는다. Adapter는 BaseException에서 halt를 표시하고 CancelledError를 재전파한다. 실제 요청 이후 예약은 유지한다. CLI는 실패 사례 후 다음 사례를 시작하지 않는다.

## 제한된 오프라인 재현

새 분석용 파일 analysis/step15_timeout_reproduction.py. socket connect/connect_ex 차단, StubTransport와 합성 L03-01 사용, 보호 저장소 접근/실제 승인 없음. 제품 파일 수정 없음. 명령:
```powershell
.venv/Scripts/python.exe -B analysis/step15_timeout_reproduction.py
```
최종 실행 exit0, 약2.736초. **신규 분석7 PASS / 기존 회귀 실행0**. 기존210개 결과를 이번 실행으로 재검증했다고 주장하지 않는다.

| 재현 | 관측 |
|---|---|
| Runtime 외부 제한을 더 짧게 | TIME_LIMIT, requests1/usage0 |
| Adapter 내부 제한을 더 짧게 | MODEL_TIMEOUT, requests1/usage0 |
| Stub에 httpx2.ReadTimeout 주입 | MODEL_RESPONSE_OR_TRANSPORT_ERROR |
| 모델 대기 중 사례 deadline | TIME_LIMIT, requests1/usage0,0.5초 |
| B04/B06/B13crew/B13equipment 후5번째 지연 | TIME_LIMIT, requests5/usage4/Mock6 |
| SafetyGate.remaining 만료 | BATCH_TIMEOUT |
| 별도 Batch asyncio.timeout + 지연Stub | TimeoutError; CLI의BATCH_TIMEOUT 매핑은 코드 추적으로 확인 |

HTTP 재현은 실제 HTTP client의 소켓 타임아웃 시험이 아니라 같은 예외형 주입이다. Batch 재현은 실제 asyncio 취소 primitive 및 gate.remaining 단위 동작이며 승인·영구원장·전체 CLI를 실행한 테스트가 아니다. 첫 분석 실행의 사례 제한0.08초는 Host 단계에서 만료되었다. 분석용 한도만0.5초로 조정하고 요청1회가 진행된 후 사례timeout임을 assertion으로 확인하여7건을 재실행했다. 실제 승인 한도는 변경하지 않았다. 재현7개는 모델 행동/생성 품질을 평가하지 않는다.

## 중복 조회 원인 및 대안

Runtime은 Host B04/B06 결과를 context.messages로 제공한다. Adapter는 이를 user task.untrusted_preflight_results로 넣는다. 그러나 tools.definitions(allowed)는 동일한 허용 목록을 매 turn 다시 노출한다. 소진된 조회/이미 충족된 의존성 구분이 없고 Prompt에도 검증된 Host snapshot 우선사용을 명확히 지시하지 않는다. untrusted는 이메일 내용의 지시 권한 제한이며 Host 검증 자체를 불신하라는 의미로 혼동하지 않게 해야 한다.

| 대안 | 효과/모델 비용 | 위험·계약 영향 |
|---|---|---|
| A Prompt Host 우선사용 | 불필요B04/B06 모델 turn 최대2회 절약 후보; 보장 없음 | freshness/revision/근거 표시 필요. Prompt만으로 권한 보장 불가. API 변경 없음 |
| B 충족된 조회 재노출 제한 | 중복 요청 자체 차단 가능 | revision/snapshot 재검증·갱신경로 필요. Runtime allowlist 변경 및 Adapter context_prefix/tools signature 고정 규칙 고려; 단순 turn별 tool제거는 CONVERSATION_INVALID 유발 가능 |
| C 동일 실행 검증 캐시 | 조회 backend 비용/지연 감소 | 모델 요청/응답 turn 수는 그대로일 수 있음. principal/project/revision/snapshot/tool/정규화args/kind/as_of/단가version/유효기간별 키, 실패/권한오류 캐시 금지, 감사 로그 cache_hit 분리 |
| D 한 turn 독립 조회 | crew/equipment 등 병렬 function calls이면2turn→1turn 후보 | 현재 OpenAI parallel_tool_calls=false. 허용 전 호출별 권한·call_id·횟수·deadline/동시예산 검증. 기존 Runtime은 복수calls를 순차처리 가능하나 실제 동시 Backend 실행은 별도 설계 |

B12 근거검색을 토큰절약 때문에 삭제하지 않는다. evidence 부족/검토 필요 시 기존 중단을 유지한다. B13은 kind 및 작업일 as_of에 따라 조회해야 하며 날짜가 다른 요청을 합치지 않는다. 프로젝트 scope·revision·단가 유효기간을 검증하지 않은 전역 캐시는 금지한다. 신규 Backend API나 원본 계약 변경은 제안하지 않는다.

## Structured Output

원본 ProducerOutput root 필수21개: result_version, project_id, project_revision, snapshot_id, production_purpose, production_summary, options, missing_information, clarification_questions, conflicts, global_risks, contingency, producer_fee, decision, decision_reason, handoff, proposed_next_step, stop_reason, source_refs, evidence_ids, rate_refs.

현재 OpenAI 변환 Schema는 compact UTF8 **9050bytes**, reachable $defs11개. 내부 option별 crew/equipment/schedule/post-production와 근거 참조 등 중첩 구조가 있어 최종 응답은 tool 인수보다 크다. 실제 생성 output 크기는 NOT_RECORDED이며 schema bytes를 output tokens로 간주하지 않는다. 모델에 매 요청 schema/tools/history가 전달되고 실제 input7913→8922tokens 증가가 관측됐다.

출력8192tokens 제한은 코드상 유효하지만 실제 최종 출력이 없으므로 적합성은 NOT_DETERMINED. reasoning.effort='low'가 명시돼 있다. reasoning token은 출력 예산에 포함되며 낮은 effort만으로30초 완료를 보장하지 않는다. 실제 확보된4응답 output109tokens/reasoning13은 최종계획 길이 근거가 아니다.

tool call과 최종 message는 Adapter에서 구분하고 혼합 turn은 MIXED_MODEL_TURN으로 차단한다. tool 요청4회를 단일요청으로 순차 소비하면 호출5개 한도 중 최종응답 기회는1회뿐이다. 5번째가 추가tool을 원했을 수도 있으므로 실제 최종생성 시도라고 단정하지 않는다. 끝까지 tool을 요청하면 MODEL_LIMIT로 종료할 수 있다. 필수 조회를 생략하거나 근거 없는 final을 강제하는 방식은 금지한다.

## 권장 변경 범위 — 다음 승인 후 구현

1. Runtime/Adapter/Transport에 계층별 구조화 timing을 추가하고 한 요청의 공통 deadline을 전달한다. 외부 watchdog/전송timeout을 구분하되 기존30/120/240초와 비용/token 한도는 확대하지 않는다. HTTP Read/Connect/Pool/Write timeout과 요청취소·사례·batch 원인을 구분하여 보존한다.
2. Prompt에 검증된 Host snapshot 우선사용 및 untrusted 본문 지시 무시를 명시한다. B04/B06 초기 tool 노출 제한은 freshness 실패 시 중단/재검증 설계와 함께 검토한다.
3. 독립 B13 조회를 복수 tool call 한 turn으로 허용하는 Adapter 설정을 검토한다. 실제 병렬 실행은 우선 도입하지 않고 기존 순차 검증을 유지하는 후보가 낮은 변경 범위다.
4. 최종응답에 필요한 근거/단가 의존성을 추적하고 호출잔여를 알리되, 불충분하면 REVIEW_REQUIRED로 종료한다. 원본 Schema는 유지한다.

목표 예시(보장 아님): 중복B04/B06 제거 시5요청 흐름을3요청으로, 독립B13 묶기까지 가능하면2요청으로 줄일 여지가 있다. B12/추가날짜/추가질문이 필요하면 절감폭은 줄거나 없어질 수 있다. Cache 단독은 모델 요청 감소 목표를0으로 잡는다. 오프라인 스크립트형 응답으로 호출/근거 보존을 비교한 후, 별도 승인된 LIVE에서 실제 모델 요청 수와 schema/업무검증 성공률을 측정해야 한다.

## 비민감 Observability 설계

이벤트: request_prepare_start/end, reservation_start/end, http_dispatch_start, headers_received, body_read_end, response_validation_end, request_end, case_skipped. 공통 필드: run_alias, case_id, request_index, monotonic_elapsed, deadline_remaining, stage, status/error_code, timeout_layer, cancelled_by, usage_available, response_kind(tool/final/unknown), tool_count, HTTP status(있을 때만), schema_version/hash, request/response byte수. Key/header/승인원문/고객본문/비공개추론전문 및 encrypted reasoning blob은 기록하지 않는다. 기록 불가/응답 전 timeout은unknown으로 표시한다. 실제 usage 비용과 예약을 별도 필드로 유지하고 기록실패가 청구0을 뜻하지 않음을 명시한다. 미실행 사례에는 predecessor failure 및 stop reason을 남긴다.

## 새 실험 승인 조건과 영향

이번에는 개선 설계만 했다. 구현 승인 후 제품/Prompt/Provider 설정 변경을 커밋 및 오프라인 검증하고 새 code/input/backend/scope hash를 확정해야 한다. 기존 승인·ID·launchGuard·원장은 재사용/삭제하지 않는다. 새 사람 승인에 변경사항, 새UUIDv4,15분 이내 절대만료, MOCK ONLY, 기존5/10요청·20tools·30/120/240초·200000/8192token·USD1.30/3.00·Retry0을 명시한다. 한도 변경은 이번 범위 밖이다. 실제 공급자 청구 한도 불확실성은 유지한다.

기존 Communication/Mapper/Backend API·공식Schema·Fixture는 이번에 변경하지 않았다. 향후 Runtime/Adapter 변경은 Producer 경로에 한정하고 공유모듈 수정이 필요하면 별도 조정한다. 현재 결과는 신규분석7PASS/기존회귀0실행, 실제원인NOT_DETERMINED, 모델품질NOT_TESTED. 코드수정·유료재호출·승인/원장접근·Git변경 작업 없이 중단한다.
