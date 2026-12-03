# Communication Backend Adapter / Agent Service — 2026-12-03

상태: Adapter/Service 구현·오프라인 검증 완료. 공동 G01/G02/G03 계약과 정식 운영 연결은 **REVIEW_REQUIRED**.
새 유료 LLM 호출, 실제 Backend 쓰기, DB 변경, 이메일 발송은 수행하지 않는다.
이 문서는 로컬 구현과 합성 Mock HTTP 검증을 실제 Backend 통합과 구분한다.

## 계약 및 소스 기준

원격 `feature/backend-data`를 GitHub 연결의 읽기 전용 GET으로 확인했다.
HEAD는 [9d59533b344778234f917ec58987f4b2e9a74ad9](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/9d59533b344778234f917ec58987f4b2e9a74ad9)이며
로컬 sibling `p2-backend-local-9d59533` detached worktree와 일치한다. 해당 worktree의 기존 CSV 변경 9개는 건드리지 않았다.
공식 Agent 작업 경로와 feature/ai-communication-mock 브랜치를 유지했다. Git fetch/pull/checkout/commit을 하지 않았다.

Backend `api/export_contract.py`의 handoff version은 `0.7-candidate`, 응답 `schema_version`은 `1.1`이다.
Backend의 API/Architecture v0.2 및 후속 문서는 REVIEW이며 공동 승인으로 취급하지 않는다.
Backend 실행/설정 로딩으로 OpenAPI를 새로 export하지 않고 소스와 기존 v0.2 handover subset을 대조했다.
G Schema는 기존 FE Mock의 `schemas.agent_proposal.$defs`를 그대로 검증에 사용한다.
원본 인계 문서·JSON·공통 Schema는 변경하지 않는다.

| 기능 | 구현된 HTTP 계약 | 주요 조건 |
|---|---|---|
| B04 | GET `/api/v1/projects/{id}` | 합성 project 소속·revision·requirements 검증 |
| B06 | GET `/api/v1/projects/{id}/emails` | limit/cursor, 모든 페이지 취합, 중복·순환·범위·한도 검사 |
| B07 | PATCH `/api/v1/projects/{id}/requirements` | expected_revision/requirements/source_email_id + Idempotency-Key |
| B08 | POST `/api/v1/email-drafts` | project_id/recipients/subject/body, 관련 견적 ID 선택, Idempotency-Key |
| B09 | GET `/api/v1/email-drafts/{document_version_id}` | project·문서 ID·승인 이력 참조 검사 |

소스: Backend `main.py`, `api/schemas.py`, `api/write_routes.py`, `api/write_schemas.py`,
`api/write_service.py`, `api/history_schemas.py`, `api/history_service.py`, `api/core.py`의 인증 구현.

## 구현 구조와 재사용

```mermaid
flowchart LR
  FE[FE / ASGITransport] --> HTTP[G01 / G02 / G03 ASGI]
  HTTP --> Runtime[인증 / Run Store / 멱등성]
  Runtime --> Service[Communication Service]
  Service --> Harness[기존 Harness / Prompt / Model Adapter]
  Harness --> Registry[조회 도구 두 개]
  Registry --> Backend[Backend HTTP Adapter]
  Service --> Store[B07 / B08 / B09 결정적 단계]
  Store --> Backend
  Backend --> Transport[MockTransport 또는 명시적 실제 읽기]
```

- `backend_adapter.py`: 기존 httpx2로 B04/B06/B07/B08/B09 직렬화, 응답 검증, 안전한 오류·멱등성 기록.
- `backend_registry.py`: 기존 ToolRegistry를 상속하여 실제 읽기 후 소속/revision/합성/주입 검사를 재사용한다.
- `agent_runtime.py`: Principal, 권한 검사, canonical hash, 멱등 응답 및 복사되는 MemoryRunStore.
- `agent_service.py`: 접수·조회·명시적 실행·재시도·체크포인트·저장 영수증 연결.
- `agent_http.py`: 프레임워크 추가 없이 ASGI 경계와 주입식 인증, JSON/body/header 검증, CORS allowlist.
- `mock_backend.py`: 합성 입력 Fixture 기반의 in-memory HTTP demo. Backend DB의 구현 검증이나 실제 저장 결과가 아니다.
- `agent_service_demo.py`: 실제 ASGI 경로와 HTTP Mock Adapter, 기존 FakeInquiryModel을 연결한 실행 예시.
- `verify_agent_service.py`: credential 환경변수를 상속하지 않고 기존 전체 검증기와 새 demo를 실행한다.

기존 communication_agent/communication_harness/harness_context/model_adapter, 두 공급자 Adapter,
System Prompt, Fixture playback, LIVE 실행기 및 기존 테스트는 그대로 재사용한다.
모델에 저장된 분석 정답이나 FE 예상 결과를 전달하지 않는다. 서비스의 기본 모델은 명시적 FakeInquiryModel이며 LLM 결과가 아니다.

## 인증·권한 및 실제 쓰기 제한

BackendAdapter는 host가 명시적으로 주입한 base URL/read token/write token/principal/project 범위를 사용한다.
환경변수나 .env를 로딩하지 않는다. 실제 인증값을 문서·로그·repr에 출력하지 않는다.
read/write token은 서로 달라야 하고 visible ASCII만 허용한다. Backend에서 principal kind/role/active 검사를 수행한다.
Agent의 사전 scope 검사는 Backend 권한을 대체하거나 새 권한을 부여하지 않는다.

실제 읽기는 `allow_network=True`가 있어야 구성할 수 있다. HTTPS 또는 localhost HTTP만 허용하고,
TLS 검증 유지, trust_env=False, redirect=False, 숨은 자동 재시도 없음, 기본 timeout 10초다.
**실제 쓰기는 항상 차단**된다. `allow_writes=True`여도 httpx2.MockTransport와 별도 write credential이 있어야 한다.
향후 TEST 실제 쓰기 연결은 전용 승인·환경을 확인한 별도 작업이다.

ASGI의 TokenAuthenticator는 host가 주입한 토큰의 digest만 보유한다. request의 role/actor 값으로 권한을 만들지 않는다.
G01/G02/G03 모두 인증 및 서비스의 project/owner 권한을 검사한다. OpenAI 키나 Backend 토큰을 FE에 전달하지 않는다.
허용 Origin은 명시적으로 주입하고 기본값은 비어 있다. 요청 크기 제한은 기본 64 KiB다.
오류는 안전한 code/status/request_id로 반환하고 원래 예외·Authorization·Backend message/details를 내보내지 않는다.

## 저장과 재시도 경계

B07의 생략은 보존이고 null은 삭제다. Agent는 분석의 non-null 확인값 중 현재 B04와 달라진 필드만 전송한다.
빈 변경은 skipped이며 additional_details/missing_fields/운영자 답변을 B07 필드로 추가하지 않는다.
여러 이메일의 근거를 임의의 단일 source_email_id로 바꾸지 않고 공동 검토가 필요한 변경으로 중단한다.
B07 성공 revision을 다음 단계에 사용하며 STALE_VERSION이면 숫자만 바꾸어 재실행하지 않는다.
B08에는 expected_revision 필드가 없으므로 임의로 추가하지 않는다. B08의 원자적 project revision 조건은 공동 검토 대상이다.

B08 저장 영수증의 document_version_id/target_id/target_version/content_hash/status를 보존한다.
FE는 G02의 draft_save_receipt/output_refs를 사용하고 B09를 조회한다. FE가 B08로 동일 초안을 재등록하지 않는다.
B09의 approval_status/history는 조회 정보이며 새로운 승인이나 발송 허가를 만들지 않는다.

쓰기 요청의 논리 작업·원래 principal·키·본문·성공/unknown 체크포인트를 보존한다.
응답 유실은 실패 확정이 아니므로 같은 키·같은 본문으로만 확인한다. 새 child run ID를 새 저장 키로 쓰지 않는다.
성공한 B07/B08 체크포인트는 G03 child에서도 재사용한다. 이미 저장된 초안을 B09 실패 때문에 재생성하지 않는다.
G03은 실패 run의 실제 실패 단계와 run revision, 입력/프로젝트 변화, 권한, 재시도 가능한 오류를 검사한다.
사람 확인 답변 또는 승인 후 재개를 G03으로 대신하지 않는다.

## G01/G02/G03와 FE 준비

- G01 POST `/agent/v1/runs`: 기존 StartRunRequest 4필드 + Idempotency-Key. 202/queued는 접수이며 완료가 아니다.
- G02 GET `/agent/v1/runs/{run_id}`: RunSnapshotEnvelope. 업무 실패도 HTTP200 + status=failed/errors다.
- G03 POST `/agent/v1/runs/{run_id}/retry`: failed_stage/expected_revision(부모 run revision) + Idempotency-Key.
- HTTP 응답 `X-Contract-Status: REVIEW_REQUIRED`로 공동 검토 상태를 표시한다.
- 기본 ASGI/Service의 API 접수는 큐 기록만 만든다. 새 `agent_server.py` host의 lifespan worker가 `await service.execute(run_id)`를 호출한다.
- 전체 intake 완료/승인 후 재개가 미합의이므로 지원 단계 끝에서 document_validation의
  WORKFLOW_REVIEW_REQUIRED로 명시적으로 종료한다. 완료된 분석·저장 정보는 G02에 남는다.
- 이를 실제 업무 실패, 정상적인 전체 intake 성공, 또는 사람 승인 대기로 혼동하지 않는다.
- `waiting_human`, approval_id, 발송 기록을 만들지 않는다.

서비스 run/checkpoint 저장소는 **프로세스 메모리**다. 재시작 후 run/멱등성 복원, 다중 worker 저장,
정식 queue와 실행 취소/재개는 구현·합의 대상이다. Backend에 존재하지 않는 run API를 가정하지 않는다.
최초 ASGITransport 검증 당시 fastapi/uvicorn은 미설치였다. 후속 통합 작업에서 Uvicorn0.55.0/click8.5.1만 추가했다.
기존 core를 유지한 `agent_server.py`는 Fake+Mock 전용 loopback foreground 실행기다.
실제 임시 localhost HTTP 검증은 정상/누락 모두 PASS이며 서버·worker 종료까지 확인했다.
실제 Frontend 브라우저/Backend 통합은 NOT_TESTED다. 상주 서버를 남겨두지 않았다.
[정확한 서버 실행 명령·응답 예시](FRONTEND_INTEGRATION_GUIDE_2026-12-03.md)를 참고한다.

## 실행 방법

작업 폴더 `agent-service/`, 기존 `.venv`를 재사용한다. 아래 명령은 키가 필요 없는 **오프라인 실행**이다.

```powershell
.\.venv\Scripts\python.exe -B .\agent_service_demo.py --scenario normal_inquiry
.\.venv\Scripts\python.exe -B .\agent_service_demo.py --scenario missing_shoot_date
.\.venv\Scripts\python.exe -B .\verify_agent_service.py
```

마지막 검증기는 기존 verify_openai.py를 통해 전체 unit/기존 CLI6/Fake5/미승인 LIVE 차단/의존성 검사를 재사용한 뒤
새 두 demo를 실행한다. 생성되는 evidence는 기존 파일을 덮어쓰지 않는 새 timestamp 폴더다.
Mock 저장 호출과 실제 Backend/DB 쓰기를 별도로 기록한다.

## 실제 검증 결과

실제 명령: `.venv/Scripts/python.exe -B verify_agent_service.py` — **exit 0**.
[전체 검증 보고서](evidence/agent-service-offline-20261203T145345842869+0900/report.json),
[unit 원문](evidence/20261203T145346+0900/unittest.txt).

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| 전체 자동 테스트 | 193 PASS / 0 FAIL, 36.978초, exit 0 | unittest.txt |
| 기존 Fixture CLI | 6 PASS | evidence/20261203T145346+0900/report.json |
| 기존 Fake Harness | 5 PASS | evidence/phase02-20261203T145427+0900/report.json |
| OpenAI 준비 / 미승인 호출 차단 / pip check | 모두 PASS, 미승인 명령은 기대 exit 1 | evidence/phase03-openai-offline-20261203T145345994122+0900/report.json |
| 정상 ASGI + Mock HTTP | 8개 체크 PASS, exit 0 | evidence/agent-service-demo-20261203T145434794101+0900/report.json |
| 촬영일 누락 ASGI + Mock HTTP | 8개 체크 PASS, exit 0 | evidence/agent-service-demo-20261203T145436058290+0900/report.json |

193개는 기존121개(원래111+safety selection10)와 Runtime5/Backend25/Registry5/HTTP15/Service22개다.
Service 테스트에서 B07 실제 PATCH 직렬화, 변경 없는 skipped, unknown null 보존,
revision 충돌, B07/B08 응답 유실·취소 후 같은 키 재조정, B09 실패 후 저장 재사용,
동시 실행 격리·권한·주입·조회 실패·시간 제한·live 모델 차단을 검증했다.

두 demo의 실제 흐름은 G01 queued → 명시 execute → G02 HTTP200/failed/WORKFLOW_REVIEW_REQUIRED다.
모두 기존 프로젝트 요구사항과 값이 같아 B07은 skipped, B08 Mock POST 1회와 B09 조회가 연결됐다.
각각 Fake Model 3호출·Mock HTTP 5요청이며 실제 LLM/Backend/DB 호출은 0이다.
정상 missing_fields=[], 누락 missing_fields=[shoot_date]와 null 유지. approval_id/human_wait 없음.
이 정지점에 G03을 요청하면 HTTP409로 거절되며 사람 답변·승인 재개로 오용하지 않는다.

독립 읽기 검토에서 최종 수정을 요구할 중요 결함은 발견하지 못했다.
검토 중 발견한 동시 backend.events 혼입은 실제 async MockHTTP에서 RED를 재현한 뒤
별도 execution lock으로 execute와 retry 사전 조회를 직렬화하여 해결했다.
BackendAdapter는 해당 Service가 소유하며 외부 작업과 같은 인스턴스를 공유하지 않는다.
실제 Backend/DB/FE 브라우저 및 새 LIVE 모델 검증은 여전히 NOT_TESTED다.

## Producer Agent에서 재사용할 부분

`Principal.require`, `MemoryRunStore`, canonical_hash와 멱등성 범위는 모델·업무와 독립적이다.
BackendAdapter의 B04, read/write 분리·HTTP 오류·페이지 제한·증거 정책도 재사용할 수 있다.
기존 ModelAdapter/ToolCall/ModelTurn과 호출 제한 Harness를 계속 사용한다.
Communication 6필드/이메일 Prompt/저장 단계/Question Schema를 Producer 계약으로 바꾸지 않는다.
Producer의 도구 allowlist, 입력/출력 Schema 및 업무 종료 조건은 별도 설계·협의해야 한다.

## 남은 공동 검토 및 미실행 항목

정식 Backend/Agent 인증과 프로젝트 ACL, B08 revision 동시성, 전체 intake 종료 정책,
영속 run/checkpoint 저장, 운영자 답변 출처 및 저장·재개, 추가 제작 조건 저장, FE 계약 승인: REVIEW_REQUIRED.
실제 Backend 인증 조회, 실제 TEST 쓰기, DB 통합, 실제 FE 브라우저, 새 유료 LLM 및 공식 Drive 업로드: NOT_TESTED.
원본 C/D의 Harness 차단과 모델 자체 방어를 구분한 결과는 [C/D LIVE 검토](SAFETY_FAILURE_LIVE_REVIEW_2026-12-03.md)를 따른다.

## 후속 통합·인계

새 [통합 보고](INTEGRATION_HANDOVER_2026-12-03.md)에 최신 전체 회귀, 실제 localhost 검증, worker 경합 수정,
기존 LIVE 비교와 Drive 대상 목록을 통합했다. 위193개 결과는 최초 Backend/Service 구현 시점의 보존 기록이다.
[Backend 준비](BACKEND_CONNECTION_GUIDE_2026-12-03.md)는 현재8000 리스너·무인증503과 실제 인증조회 NOT_TESTED를 구분한다.
[Producer 인계](PRODUCER_MODULE_HANDOVER_2026-12-03.md)는 Protocol/runtime의 독립 재사용과 Communication전용 SDK/Harness의 제한을 실제 probe로 확인했다.
추가 paidLLM/실제쓰기/DB/발송/공통계약/Git변경은 없다.
