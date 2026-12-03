# Producer 공통 모듈 인계 — 2026-12-03

상태: **오프라인 인터페이스 예시 PASS / Producer 업무 구현 NOT_TESTED / 공동 계약 REVIEW_REQUIRED**.
Communication 구현을 보존했으며 Producer 업무 로직·공통 계약을 변경하지 않았다.

## 검증 목적과 경계

기존 모듈을 실제로 읽고 Producer가 독립 개발에 재사용할 수 있는 경계를 확인한다.
오프라인 예시는 `ScriptedFake` → B04 `MockTransport` → 프로젝트 context 수신 확인만 실행한다.
저장된 분석 정답이나 FE 예상 응답을 모델 context에 전달하지 않는다.
예시의 입출력은 **로컬 인터페이스 설명용**이며 Producer API·업무 Schema의 공동 합의안이 아니다.
공식 Producer Drive 문서는 이번 하위 작업에서 읽지 않았다. Producer 업무 분석 및 LIVE는 NOT_TESTED다.

## 확인한 제한

- ModelAdapter Protocol, ToolCall/ModelTurn, ScriptedFake는 공급자 중립적인 인터페이스/테스트용 객체다.
- 실제 OpenAIAdapter와 GeminiAdapter는 정확히 `get_project`, `get_project_emails` 두 도구 및 두 조회 완료 단계를 요구한다. 현재 그대로 범용 Producer Adapter로 보고할 수 없다.
- Harness는 Communication `analysis_result`, `draft_preview`, 여섯 요구사항 및 `preview()` 의미 검증에 결합되어 있다.
- ToolRegistry/HttpToolRegistry의 B04 읽기 경로는 재사용 가능하지만, 전체 Registry는 고정 도구·합성 입력·revision·이메일 검증에 결합되어 있다.
- Principal은 호스트가 제공한 권한을 검사할 뿐 인증을 수행하지 않는다. MemoryRunStore는 프로세스 메모리이며 durable run 저장소가 아니다.

## 실제 재사용 판정

| 모듈 / 객체 | 재사용 가능한 범위 | 제한 및 Producer 작업 |
|---|---|---|
| `model_adapter.py` / ModelAdapter, ModelTurn, ToolCall | 타입 인터페이스, 한 번의 비동기 모델 응답, tool call ID 연결 | Protocol/데이터 클래스는 권한·Schema·비용을 검증하지 않는다. 호출자가 검증해야 한다. |
| `model_adapter.py` / ScriptedFake | 외부 호출 없는 모델 테스트 대역. 이번 예시에서 직접 사용 | 결과는 사전 지정된 인터페이스 확인값이다. 모델의 업무 판단으로 보고할 수 없다. |
| `model_adapter.py` / FakeInquiryModel | 기존 Communication 회귀 테스트 | 합성 문의 문법, 6개 요구사항, 질문·이메일 초안에 결합. Producer 판단에 재사용 불가. |
| `openai_adapter.py` / OpenAIAdapter | 공급자 응답 상태·call ID·reasoning 메타데이터·usage 처리 구현 참고 | 정확히 두 조회 도구를 요구하고 inquiry task/`communication_preview`/두 조회 후 final 전환을 고정한다. Producer 전용 toolset·task·완료 조건을 분리한 뒤 별도 검증 필요. Producer LIVE NOT_TESTED. |
| `gemini_adapter.py` / GeminiAdapter | FunctionResponse call ID, SDK 대화 상태·signature 보존 구현 참고 | 동일한 두 도구와 inquiry task 및 final 전환에 결합. 그대로 범용 Adapter가 아니다. Producer LIVE NOT_TESTED. |
| `communication_harness.py` / Harness | 제한·call ID·허용 도구·출력 검증의 기존 구현 패턴 | `analysis_result`/`draft_preview`, 두 조회 모두 완료, 원문 근거와 `preview()` 검증에 결합. Producer 최종 JSON은 실제 테스트에서 `OUTPUT_INVALID`로 차단됨. 범용 실행 엔진 분리나 Producer 전용 조합은 후속 개발. |
| `communication_harness.py` / Limits | 양의 유한 count/time/size 제한 설정 객체 | 객체만 전달해도 제한이 실행되는 것은 아니다. 호출자가 시간·횟수·크기를 적용해야 한다. 이번 예시는 작은 고정 2-turn caller에서 적용. |
| `harness_context.py` / prepare, output_schema | Communication intake/demo 전용 | Producer Prompt·Context·Output Schema의 범용 builder가 아니다. 저장된 FE 정답을 context에서 배제하는 패턴을 참고한다. |
| `communication_harness.py` / ToolRegistry | 프로젝트 범위·인수·revision·합성 데이터·주입문 차단 | 두 도구 고정. 이메일 소유권/완전한 페이지 및 Communication Backend schema에 결합. Producer 도구 확장은 별도 계약 필요. |
| `backend_registry.py` / HttpToolRegistry | 현재 B04 읽기를 기존 검증과 함께 호출 가능. 이번 probe에서 실제 재사용 | B04 공개 결과는 ID/revision/title/status/synthetic만 반환한다. 요구사항·예산·제작 조건이 필요하면 승인된 context projection을 별도 설계해야 한다. 전체 Registry는 범용이 아니다. |
| `agent_runtime.py` / Principal | immutable principal/project/permission 집합 및 `require()` 검사 | 인증·토큰 검증·principal 발급을 하지 않는다. 호스트가 신뢰할 수 있는 신원을 주입해야 한다. permission 문자열도 공통 정책으로 합의해야 한다. |
| `agent_runtime.py` / MemoryRunStore | deepcopy run record, bounded run 수, principal/operation/key 기반 replay와 payload 충돌 검사 | 메모리 저장만 제공한다. 재시작·다중 프로세스·외부 DB의 멱등성 보장 없음. 호출 서비스가 lock으로 mutation을 직렬화한다. operation cache는 별도 eviction이 없으므로 장기 운영 설계 필요. |
| `agent_runtime.py` / canonical_hash | 정렬된 UTF-8 JSON의 SHA-256; 키 순서가 다른 같은 payload 비교 | Backend 권위 문서 hash가 아니다. Python JSON 직렬화이므로 언어 간 JCS 표준 계약으로 취급하지 않는다. NaN/Infinity 거부. |
| `backend_adapter.py` / BackendAdapter | 기존 B04/B06 조회 및 안전한 HTTP 처리·범위 검사·오류 분류 | v0.2 Backend subset과 6개 requirement 의미에 결합. B07/B08/B09는 기존 목적에 한해 사용한다. Producer 신규 저장 모델을 임의 대입하지 않는다. 실제 쓰기는 현재 구현상 항상 차단되고 MockTransport opt-in만 가능. |
| `agent_service.py` / AgentService | run/state/idempotency/ownership/retry 처리 구현 참고 | G01/G02/G03 intake/demo, Communication draft 저장 workflow에 결합. Producer Service 전체를 대신하지 않는다. G03는 사람 답변 후 재개 API가 아니다. |

직접 가져다 쓰는 대상도 현재 패키지 구조상 `agent-service/`에서 import한다.
`agent_runtime.py`와 BackendAdapter의 오류/Schema helper가 `communication_agent.py`에 의존한다.
독립된 공용 Python 패키지로 이미 분리되었다고 보고하지 않는다. 이번 작업에서는 이동·리팩터링하지 않았다.

## 확인한 인터페이스

```python
ToolCall(call_id: str, name: str, arguments: dict)
ModelTurn(calls: list[ToolCall] = [], final: str | None = None)
await adapter.complete(context: dict, tools: list[dict], *, max_output_tokens: int) -> ModelTurn

Principal(principal_id: str, project_ids: frozenset, permissions: frozenset)
principal.require(project_id, permission)  # 없으면 ServiceError('FORBIDDEN', 403)

MemoryRunStore(max_runs=100)
store.create(record)  # record['run_id'] 필수
store.get(run_id)     # deepcopy
store.put(record)     # 기존 run만 갱신
store.lookup(principal_id, operation, key, payload)
store.remember(principal_id, operation, key, payload, response)
canonical_hash(payload) -> str  # SHA-256 hex
```

위 `ModelTurn`의 `[]` 표기는 기본값 설명이며 실제 구현은 `field(default_factory=list)`다.
MemoryRunStore의 record 및 permission 이름을 Producer 공통 Schema로 확정하지 않는다.
예시의 `project:read`는 로컬 설명용이다. 현재 Communication AgentService의 permission 검사 문자열과 별도다.

```python
BackendAdapter(
    *, base_url, read_token, write_token=None, project_ids, transport=None,
    allow_network=False, allow_writes=False, principal_id='local-agent',
    timeout=10, max_pages=10, max_emails=200,
)
await backend.get_project(project_id)  # B04 Success_ProjectDetail_ envelope
await backend.get_project_emails(project_id)  # B06 전체 페이지 합친 envelope
await backend.update_requirements(project_id, *, expected_revision, requirements,
                                  source_email_id, idempotency_key)  # B07
await backend.create_draft(payload, *, idempotency_key)  # B08
await backend.get_draft(document_version_id, *, project_id)  # B09
await backend.close()
```

HTTP Adapter는 `.env`/환경변수를 읽지 않고 설정을 명시적으로 받는다.
MockTransport가 아니면 `allow_network=True`가 필요하다. TLS 검증 유지, redirect 및 환경 proxy 상속 비활성화.
HTTP errors는 `BackendError.code/http_status/request_id/uncertain_write`로 전달된다.
공급자 raw error body나 Authorization Header를 Evidence로 넘기지 않는다.
실제 쓰기 승인 여부와 별개로 현재 Adapter는 비-Mock 쓰기 실행 경로가 없으며,
이를 풀어 실제 저장 통합 완료로 보고하려면 별도 승인·구현·TEST 검증이 필요하다.

## 실행 제한, 오류 및 Evidence 재사용

- 기존 `Limits()` 기본값: 모델 4회, 도구 4회, 전체 60초, 호출 15초, context 65,536 bytes, output 32,768 bytes, max output 2,048 tokens.
- 이번 probe는 모델 대역 2회, 도구 1회, 전체 5초, 호출 2초, max output 128 tokens로 더 좁힌다. Fake의 실제 토큰 사용량은 측정하지 않으며 `token_usage=null`이다.
- `OpenAIAdapter.ExperimentBudget`은 별도의 로컬 예약 예산/호출 카운터다. 동일 실험 배치에 동일 인스턴스를 공유해야 합산된다. 공급자 청구 상한을 보장하지 않으며 unknown charge를 환불하지 않는다.
- Gemini budget 기본값은 OpenAI와 다르다. Producer가 현재 잔액이나 승인 범위를 상속한 것으로 간주하면 안 된다. 이번 작업은 어느 공급자에도 호출하지 않았다.
- `AgentError` 기본 code/message, `ServiceError.http_status`, `BackendError` 위 메타데이터를 호출자에게 전달할 수 있다. errors나 HTTP status가 있어도 성공으로 변환하거나 Fixture로 자동 전환하지 않는다.
- Harness `execution.events`는 모델 요청·도구 요청/결과·차단·종료를 기록한다. Prompt 버전 및 출력 검증은 Communication 전용이다. 별도의 공용 logger/evidence writer 패키지는 아직 없다.
- BackendAdapter `events`는 operation/method/path/transport/status/request_id/result를 기록한다. 실제 네트워크 여부는 `transport='http'`와 `mock_http`를 구분해야 한다. 기존 Harness의 `backend_called=False` 고정값만으로 일반 HTTP 환경을 판정하지 않는다.
- 이번 Evidence에는 두 model context, Tool Call ID/인수/반환 결과, HTTP event, memory record 및 canonical hash를 기록했다. 모델의 내부 사고 과정이나 인증정보는 기록하지 않는다.

## 독립 실행 예시 — 실제 실행 결과

기존 `.venv` Python **3.12.10**을 재사용했다. 설치 변경 없음.
`requirements-lock.txt` 확인 의존성: jsonschema 4.25.1, httpx2 2.17.0,
referencing 0.37.0; SDK 후보 구현은 openai 3.62.2, google-genai 3.6.1을 유지한다.
이번 probe 자체는 SDK를 import하거나 호출하지 않는다.

작업 경로:

```powershell
Set-Location -LiteralPath 'C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager\agent-service'
.\.venv\Scripts\python.exe -m examples.producer_module_probe
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_producer_reuse.py -v
```

실행 코드: [examples/producer_module_probe.py](examples/producer_module_probe.py).
테스트 코드: [tests/test_producer_reuse.py](tests/test_producer_reuse.py).
각 probe CLI 실행은 새로운 `evidence/producer-reuse-<timestamp>/report.json`을 만든다.

입력의 local request:

```json
{"project_id":"PRJ-001","expected_project_revision":1}
```

`ScriptedFake` 첫 응답의 도구 선택은 사전 지정된 다음 값이다.
이는 실제 LLM이 독립적으로 선택했다는 뜻이 아니다.

```json
{"call_id":"probe_b04","name":"get_project","arguments":{"project_id":"PRJ-001"}}
```

실제로 실행한 B04: `GET /api/v1/projects/PRJ-001`, transport=`mock_http`, HTTP 200.
HttpToolRegistry가 Fake에 반환한 실제 공개 context:

```json
{
  "trust": "UNTRUSTED_DATA",
  "data": {
    "project_id": "PRJ-001",
    "revision": 1,
    "title": "기업 홍보영상",
    "status": "inquiry",
    "synthetic": true
  }
}
```

assistant/tool 메시지는 같은 `call_id="probe_b04"`로 연결된다.
두 번째 Fake 응답을 로컬 JSON Schema로 검증한 최종 출력:

```json
{"project_id":"PRJ-001","project_revision":1,"context_received":true}
```

이 값은 **메타데이터 수신 확인용 사전 지정 응답**이다. 제작 계획·고객 요구 분석 결과가 아니다.
MemoryRunStore create/get/remember/lookup이 같은 출력을 보존하고 반환하는 것을 실제 검증했다.
run ID `producer-probe`는 로컬 memory example ID이며 실제 Backend run/approval ID가 아니다.

실제 Evidence:

- [report.json](evidence/producer-reuse-20261203T152554501116+0900/report.json)
- [unittest.txt](evidence/producer-reuse-20261203T152554501116+0900/unittest.txt)
- [verification.json](evidence/producer-reuse-20261203T152554501116+0900/verification.json)

CLI: **PASS**, exit **0**, Fake complete **2회**, Mock HTTP **1회**, tool **1회**,
provider **0회**, 실제 Backend/쓰기/DB/발송 **0회**, 비용 **$0**, 측정 elapsed **0ms**(정수 반올림).
실제 LLM 토큰 사용량은 존재하지 않는다.

## 신규 테스트 실제 결과

테스트 작성 직후 probe 모듈 미생성으로 import 오류를 확인했다(exit 1).
구현 뒤 첫 5개 테스트 PASS를 확인하고, LIVE adapter 거부 및 로컬 출력 Schema 차단 두 테스트를 추가했다.
최종 **7 PASS / 0 FAIL**, **0.128초**, exit **0**.
기존 193개 테스트를 수정하지 않았으며 전체 회귀 결과는 상위 통합 보고서에서 별도로 기록한다.

| 테스트 | 실제 검증 및 판정 |
|---|---|
| B04 context/Call ID/Memory store | PASS — Fake 2회, Mock HTTP 1회, 정답/FE 필드 제외 및 동일 call ID 확인 |
| 다른 project의 Principal | PASS — FORBIDDEN, 읽기 시작 전 중단 |
| 금지 도구 선택 | PASS — TOOL_NOT_ALLOWED, Mock HTTP 0회 |
| 다른 project의 tool 인수 | PASS — PROJECT_FORBIDDEN, Mock HTTP 0회 |
| 기존 Communication Harness에 Producer 형태 JSON | PASS — 예상한 OUTPUT_INVALID로 중단. Producer 업무 성공을 의미하지 않음 |
| LIVE/SDK Adapter를 probe에 주입 | PASS — OFFLINE_SCRIPTED_FAKE_REQUIRED, 모델 실행 전 거부 |
| 로컬 수신 확인 Schema 외 업무 JSON | PASS — OUTPUT_INVALID, Memory record 생성 없음 |

PowerShell이 unittest의 stderr를 `NativeCommandError` 형식으로 표시한 부분이 `unittest.txt`에 있다.
이는 Python 종료 코드나 테스트 실패가 아니다. 실제 최종 출력은 `Ran 7 tests ... OK`, exit 0이다.

## Producer 독립 개발 시작점과 공동 협의

지금 사용할 수 있는 것은 ModelAdapter 프로토콜·ScriptedFake, Principal/MemoryRunStore/hash,
B04 HTTP client 및 기존 read 검증의 좁은 조합이다. 이 예시 실행에 Communication의 실제 Backend 통합 완료는 필요하지 않다.
새 공용 모듈을 복제하거나 기존 Communication Adapter를 바꾸지 않고 import해 경계를 검증했다.

다음은 **REVIEW_REQUIRED**다.

1. Producer의 승인된 입력/출력 Schema·필수 도구·조회 데이터 projection과 근거 규칙.
2. Model SDK Adapter의 task/toolset/final-stage 분리 및 Producer structured output 검증.
3. Harness의 공통 실행 엔진과 업무 validator 경계. 기존 Communication 검증 보존 필수.
4. 인증된 principal 공급, permission 명칭, durable run 저장·다중 worker 동시성·멱등성 보존 기간.
5. Producer 문서 저장 API·버전/revision/hash·실제 TEST 쓰기 승인 범위. 현재 B07/B08을 임의로 전용하지 않음.

Producer 계획 생성, 실제 모델 호출, 실제 Backend 조회/쓰기, 운영 인증·DB·FE 연동은 이 인계 예시에서 **NOT_TESTED**다.
공식 Drive 업로드는 이 작업에서 수행하지 않았다. 로컬 파일·Evidence를 상위 통합 인계 목록에 연결한다.
