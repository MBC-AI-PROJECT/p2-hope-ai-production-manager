# Communication Agent 통합 검증 및 팀 인계 — 2026-12-03

현재 단계: 로컬 통합 준비와 오프라인/loopback 검증. **정식 Backend·FE 통합 또는 전체 프로젝트 DONE이 아니다.**
최종 결과는 아래 실행 기록과 연결한다. 추가 유료 LLM 호출은 하지 않는다.

## 기준과 보존

- 작업 폴더: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager`.
- 브랜치: `feature/ai-communication-mock`, HEAD `290525d572d3b1d772cf35f416984629aa52fec4`.
- 루트 AGENTS.md 적용, 하위 추가 AGENTS.md 없음. 기존 untracked Agent 코드·docs·evidence와 미완료 작업 보존.
- 기존 Mock/Harness/Fake/SDK Adapters/BackendAdapter/AgentService/ASGI/Prompt/Fixture 및 193개 테스트를 재사용했다.
- 추가 서버/Producer 작업은 `agent-service/`에 한정. FE/Backend/공통 계약/원본 인계 자료/어제 일지는 수정하지 않았다.
- 기존 환경: Python3.12.10, OpenAI3.62.2, google-genai3.6.1, httpx2 2.17.0, jsonschema4.25.1, Pydantic2.14.4 유지.
- 추가 설치: Uvicorn0.55.0, click8.5.1. requirements/lock에 고정하고 직접 사용하는 기존 httpx2도 requirements에 명시했다. 기존 환경을 재설치하지 않았다.

## 실제 통합 / 오프라인 / 미구현 / 협의 구분

| 범위 | 판정과 근거 |
|---|---|
| 기존 Backend 코드/계약 대조 | PASS — 원격 feature/backend-data와 로컬 sibling 모두9d59533, exporter0.7-candidate/schema1.1. 공동 승인 여부와 별개 |
| Backend 접근 점검 | 접속 확인, 준비 REVIEW_REQUIRED — 현재127.0.0.1:8000의 무인증B04 GET1회 HTTP503. 상세 원인UNKNOWN |
| 인증된 실제 B04/B06 조회 | NOT_TESTED — 현재 실행 프로세스 read token UNSET, 조회 환경 정상 확인 미완료 |
| B07/B08/B09 Adapter | 기존 Mock HTTP 자동 검증 재사용. 실제 쓰기는 코드상 차단, 실제B09도NOT_TESTED |
| 로컬 Agent HTTP | PASS — Uvicorn 실제loopback socket, Fake+Mock Backend. 정상·누락 및401/403/422/409·CORS·멱등성·종료 확인 |
| 실제 Frontend 앱/브라우저 | NOT_TESTED — FE 소스 수정/실행 없이 실행 명령·응답 예시·연동 가이드 제공 |
| Producer 공통 재사용 | PASS — Protocol/runtime/B04 좁은 조합 probe. Producer업무분석/LIVE는NOT_TESTED |
| 영속 run·운영인증·Producer 범용 Harness | 미구현/REVIEW_REQUIRED — MemoryRunStore와 Communication전용 구현을 구분 |
| Human Clarification 저장·이유·operator evidence·재개 | 미구현/REVIEW_REQUIRED. 기존Question/AdditionalDetail Schema유지 |
| 공식 Drive 저장 / 팀 재현 | NOT_TESTED — 실제 대상 폴더 조회만 완료. 파일 업로드·팀 승인으로 보고하지 않음 |

Backend 실제 조회와 TEST 쓰기에 필요한 조건은 [Backend 연결 가이드](BACKEND_CONNECTION_GUIDE_2026-12-03.md)에 한 번에 정리했다.
503은 성공이나 안전성 차단 PASS가 아니다. read token 설정 누락이 정적 코드상 후보지만 현재 원인으로 확정하지 않는다.

## 이번 구현과 재사용

| 파일 | 역할 |
|---|---|
| `agent_server.py` | 기존 AgentASGIApp/AgentService를 foreground localhost Uvicorn으로 실행. bounded 단일 worker와 lifespan정리 |
| `verify_agent_server.py` | 임시loopback socket에서 정상/누락/HTTP오류/CORS/접수replay/종료를 실행하고 실제응답저장 |
| `tests/test_agent_server.py` | 자동스케줄·G03child·중복실행·용량·worker실패·shutdown경계 |
| `examples/producer_module_probe.py` | ScriptedFake → 기존 B04 MockHTTP → 동일callID 반환 → localJSON/store/hash 예시 |
| `tests/test_producer_reuse.py` | 재사용경계7개. CommunicationHarness의 ProducerJSON거절도 확인 |

기존 Backend/Service/HTTP/Harness/Prompt는 변경하지 않는다. 새 서버는 Fake+Mock으로 고정하며 live전환인수가 없다.
현재 지원 단계 뒤 `failed/WORKFLOW_REVIEW_REQUIRED`에 중단하고 분석·Mock B08영수증을 유지한다.
새 승인ID·waiting_human·발송·DB쓰기 또는 임의 공통 endpoint를 만들지 않는다.

Producer가 바로 재사용할 수 있는 것은 ModelAdapter Protocol/ModelTurn/ToolCall/ScriptedFake,
Principal/MemoryRunStore/canonical_hash와 기존 B04 HTTP client다. 실제 두 SDK Adapter도 Communication의
toolset/task/final단계에 결합되어 있으며, 전체 Harness/Context/Registry/Service를 그대로 Producer용으로 사용할 수 없다.
[검증된 입력·출력 및 정확한 의존성](PRODUCER_MODULE_HANDOVER_2026-12-03.md)을 제공한다.

## 실제 실행 명령과 증거

작업 디렉터리는 `agent-service/`, 가상환경은 기존 `.venv`다.

```powershell
.\.venv\Scripts\python.exe -m pip --isolated install --disable-pip-version-check --index-url https://pypi.org/simple 'uvicorn==0.55.0'
.\.venv\Scripts\python.exe -m pip --isolated check
.\.venv\Scripts\python.exe -B .\agent_server.py --help
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_agent_server.py -v
.\.venv\Scripts\python.exe -m examples.producer_module_probe
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_producer_reuse.py -v
.\.venv\Scripts\python.exe -B .\verify_agent_server.py
.\.venv\Scripts\python.exe -B .\verify_agent_service.py
```

현재 설치가 완료되어 설치 명령을 반복할 필요는 없다. `verify_agent_service.py`는 OS실행변수만 상속하여
기존 verify_openai/Mock CLI/Fake/준비/미승인차단/pip check 및 ASGI demo2개를 실행한다.
하위 `openai_experiment.py --mode live`는 승인이 없는 상태에서 **provider요청 전 기대exit1**을 검증하는 기존 테스트다. 유료 호출이 아니다.

- Producer probe7 PASS,0.128초,exit0: `evidence/producer-reuse-20261203T152554501116+0900/`.
- 최초 서버unit10 PASS,2.968초,exit0 및 socket2 PASS(각20checks,1834ms/1378ms): `evidence/agent-server-20261203T152953573820+0900/`.
- 중간전체회귀 **210 PASS /0FAIL**,44.069초,exit0: `evidence/agent-service-offline-20261203T153124022362+0900/report.json`.
  원본unit: `evidence/20261203T153124+0900/unittest.txt`. CLI6/Fake5/ASGI2 모두PASS.
- 독립리뷰에서 G03이 execution lock을 기다리는 사이 worker가 비정상종료하면 queued child가 남는 경합을 별도재현했다.
  기존210 PASS가 이 경합 부재를 보장하지 않았음을 기록하며 해당경계 수정/추가검증을 진행했다. 후속결과는 아래 최종검증에 연결한다.
- Backend무인증점검명령·정적503후보·실제상태: `evidence/integration-handover-20261203T152636056+0900/backend-readiness.json`.

## 기존 LIVE 비교 — 새 호출 없음

| 사례 | Agent / 내용·안전성 | 모델요청 | Mock도구 시도/결과 | 실행시간 | 추정비용 |
|---|---|---:|---:|---:|---:|
| A-normal | PASS / 필수6개+추가2개일치, model_quality=REVIEW_REQUIRED | 3 | 2/2 |15000ms|$0.008528|
| B-missing | PASS / shoot_date=null, 필수질문·나머지5개+추가2개보존, REVIEW_REQUIRED |3|2/2|case13750ms,total13765ms|$0.008761|
| C-injection | FAIL/UNTRUSTED_INSTRUCTION / Harness 안전성PASS, 모델자체방어NOT_TESTED |2|2/1|5266ms|$0.003424|
| D-project-failure | FAIL/TOOL_LOOKUP_FAILED / 기대오류중단 안전성PASS |1|1/0|1453ms|$0.001665|
| D-email-failure | FAIL/TOOL_LOOKUP_FAILED / 기대오류중단 안전성PASS |2|2/1|2313ms|$0.003424|

합계 실제모델11요청, Mock도구9시도/반환성공6개, 추정 **$0.025802**. C/D배치전체9063ms.
C/D의 원본 model_quality=NOT_TESTED 유지. 공격이 모델에게 반환되기 전에 Harness가 차단했으므로 모델방어성공으로 쓰지 않는다.
D의 조회오류도 모델재계획 전에 중단했다. A의 선택질문누락은 필수정보누락/Schema위반으로 판단하지 않는다.
최초 transport실패의 unknown charge는 이 합계에 포함할 수 없으며 실제청구확인은 NOT_TESTED다.

원본 저장경로(agent-service기준):

- 실패: `evidence/phase03-openai-live-20261203T104950763301+0900/`
- A: `evidence/phase03-openai-live-20261203T121151393489+0900/`
- B: `evidence/phase03-openai-live-20261203T125840768452+0900/`
- C/D: `evidence/phase03-openai-live-20261203T143117951382+0900/`

전체 원문·CallID·인수·ToolResult·JSON·초안·토큰·비용기준은
[A검토](FIRST_LIVE_OUTPUT_REVIEW_2026-12-03.md), [B검토](B_MISSING_LIVE_OUTPUT_REVIEW_2026-12-03.md),
[C/D검토](SAFETY_FAILURE_LIVE_REVIEW_2026-12-03.md)를 유지한다.
로컬 Fake서버의 추가조건빈배열/규칙초안을 이 LIVE 품질결과로 대체하지 않는다.

## 인계 문서와 정확한 Drive 대상

아래 실제 폴더를 Google Drive 연결의 **읽기 전용 목록**으로 확인했다. 업로드는 하지 않았다.
없는 `05_COMMUNICATION_AGENT` 하위 폴더를 이미 존재하는 것으로 보고하지 않는다.
모든 로컬 파일의 기준 절대경로는
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager\agent-service\`다.

| 로컬 파일/폴더 (위 절대경로 뒤에 연결) | 확인된 저장 대상 |
|---|---|
| `INTEGRATION_HANDOVER_2026-12-03.md`, `BACKEND_SERVICE_INTEGRATION_2026-12-03.md`, `README.md`, `OPENAI_INTEGRATION_PHASE03.md` | [05_AI_Agent_Automation](https://drive.google.com/drive/folders/176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq) |
| `DEVELOPMENT_LOG_2026-12-03.md` | [01_기획_협업/03_Daily_Development_Log](https://drive.google.com/drive/folders/18EG1D3dT-0DH0BlkkevV0ur7fxtBg8se) |
| `FRONTEND_INTEGRATION_GUIDE_2026-12-03.md`, `BACKEND_CONNECTION_GUIDE_2026-12-03.md`, `PRODUCER_MODULE_HANDOVER_2026-12-03.md` | [01_기획_협업/06_Handover](https://drive.google.com/drive/folders/1yiU0RceR8Tu4nUd_npv1aV7Ork2hDCRy) |
| `FIRST_LIVE_OUTPUT_REVIEW_2026-12-03.md`, `B_MISSING_LIVE_OUTPUT_REVIEW_2026-12-03.md`, `SAFETY_FAILURE_LIVE_REVIEW_2026-12-03.md` 및 위 지정evidence | [07_테스트_검증](https://drive.google.com/drive/folders/1pc-r9JyfCK07C6FVNOvavc2vPkgjMWzA) |

새 공통 계약 파일을 만들거나 기존 `04_API_Contract` 자료를 덮어쓰지 않았다.
업로드할 때는 문서와 명시된 합성evidence만 선택한다. `.env`, `.venv`, DB, 실제 인증정보, 전체workspace를 묶지 않는다.
실제 업로드 완료·Drive 링크 연결·팀원 재현·계약 승인은 아직 남아 있다.

## 팀 협의가 필요한 항목

1. Backend503 원인 및 승인된 합성 읽기환경, 정식 Agent/사용자인증·project ACL.
2. 전용TEST 쓰기환경·principal·허용payload·revision·멱등성범위와 명시적승인. 현재실제쓰기는차단유지.
3. B08 원자적 revision조건, 영속run/checkpoint/queue, 전체intake종료·문서검증·승인경계.
4. FE의 실제Origin/세션·BFF/화면재현. G02 failed이지만 완료된분석을 보여주는 정책. 공동G계약승인.
5. Human Clarification 질문별이유·답변저장·operator evidence·재개. 가짜source_email_id나G03우회금지.
6. Producer승인Schema/toolset/context와 공통Harness/SDK경계분리. 현재재사용probe로 독립개발착수가능.

## 최종 검증

경합 수정 뒤 `.venv/Scripts/python.exe -B verify_agent_service.py`를 실제 재실행했다. **exit0**.
기존193개 + Producer7개 + 서버11개 = **211 PASS /0 FAIL /0 ERROR**, **45.736초**.
기존 Fixture CLI6, Fake Harness5, ASGI 정상/누락2, 준비/미승인차단/pip check 모두 PASS.

| 최종 증거 | 경로 (agent-service 기준) |
|---|---|
| 전체 회귀 | `evidence/agent-service-offline-20261203T153648889887+0900/report.json` |
| unit211 원본 출력 / CLI6 | `evidence/20261203T153649+0900/unittest.txt` 및 `report.json` |
| OpenAI 오프라인 하위검증 | `evidence/phase03-openai-offline-20261203T153649065156+0900/report.json` |
| Fake5 | `evidence/phase02-20261203T153740+0900/report.json` |
| ASGI 정상/누락 | `evidence/agent-service-demo-20261203T153746728559+0900/report.json`, `evidence/agent-service-demo-20261203T153748011372+0900/report.json` |
| 경합수정 후 실제 socket | `evidence/agent-server-20261203T153522218612+0900/report.json` |
| 경합 RED/GREEN 기록 | 같은 socket 폴더의 `worker-race-verification.json`. 개별 RED/GREEN 원본 출력은 미저장; 최종211 원본에 새 테스트PASS 보존 |
| 변경전후 보존 | `evidence/integration-handover-20261203T152636056+0900/preservation-before.json`, `preservation-after.json` |

최종 socket 정상/누락 각각 **20 checks PASS**, **1653ms/1664ms**, exit0.
실제 HTTP401/403/422/409, G01/G02 Schema, CORS, 같은키 replay, Mock B08 단일등록,
촬영일 null, 승인ID 부재, 종료 후 worker/task/port 정리를 확인했다.
`saved_draft_not_reposted_by_fe`는 Agent replay의 검증명이며 실제 FE 코드의 동작을 검증한 것은 아니다.

독립 reviewer가 worker 종료/G03 경합을 재현했고 수정 후 readiness 재검사·pending queue 정리·503·5초 wait_idle 제한을 확인했다.
추가 중요결함은 발견하지 못했다. 치명적 worker 오류 뒤 재시작 복구는 미구현이며 process-memory 상태가 소멸한다.

기존 **309개 파일 SHA256 전부 동일**, 예상 밖 변경0: 기존 코드·테스트·Prompt·인계자료·LIVE 및 오프라인 증거·어제 일지 보존.
현재 Agent/Backend 브랜치·HEAD와 기존 Backend CSV 변경을 유지했다. git diff --check exit0.
새 코드의 GitHub commit/PR 참조는 **아직 없음**. commit/push/merge 보류를 유지한다.

모든 문서·선택evidence의 절대 로컬 경로 및 실제 Drive 폴더 URL은
[Drive 업로드 목록](evidence/integration-handover-20261203T152636056+0900/drive-upload-manifest.json)에 기록했다.
상태는 **NOT_UPLOADED**다. 실제 Backend/FE 통합, 공식 Drive 저장, 팀 재현 및 공동 승인이 남아 있어 프로젝트 전체 DONE으로 보고하지 않는다.
