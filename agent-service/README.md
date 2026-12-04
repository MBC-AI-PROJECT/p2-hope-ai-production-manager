# Communication Agent — Harness / Backend Adapter / Agent Service

AI-03 / AI-06 · 2026-12-03 · 공동 계약 상태: **REVIEW_REQUIRED**

## Communication Agent 실제 TEST 실행 · 2026-12-04

기본 서버는 Fake+Mock을 유지한다. TEST 실제 쓰기는 별도 로컬 실행 도구와 검증된 호스트 정책이 필요하다.
저장소 루트에서 아래 첫 명령으로 실행기를 점검한다. 두 번째 명령은 지정된 TEST DB에 쓸 때 사용한다. DB 비밀번호는 숨김 입력하고 조회·쓰기 토큰은 실행기가 로컬에서 생성한다.

```powershell
& '.\backend-validation\Start-CommunicationTest.ps1' -Check
& '.\backend-validation\Start-CommunicationTest.ps1'
```

공식 dry-run/apply와 런처, 서버 PID/실제DB 연결 검증 뒤 AgentService를 실행한다.
B08 응답 유실을 한 번 주입하고 기존 checkpoint로 동일 본문·키 재전송을 검증한다.
기존8000 서버가 있거나 초기DB가 예상과 다르면 중단한다. 변경 없는B07은 skipped를 유지한다.
검증 뒤 자신이 시작한 서버만 정리한다. 중단 후 무조건 재실행하지 말고 evidence를 먼저 검토한다.

[전체 절차·한계](COMMUNICATION_TEST_HANDOVER_2026-12-03.md), [연동 결과](COMMUNICATION_REAL_TEST_BACKEND_2026-12-03.md).
12월 4일 로컬 TEST에서 B08 초안 저장·동일 요청 재시도와 B09 재조회를 확인했다. B07은 확정 변경이 없어 실행을 건너뛰었다. 전체 워크플로는 `WORKFLOW_REVIEW_REQUIRED`다. [변경 기록과 실행 근거](CHANGES.md)

## Agent 개발 Checkpoint Commit 기록 규칙

2026-12-03 사용자 지시로 AI 담당 영역에 적용한다. 공통 AGENTS.md를 변경한 팀 규칙이 아니다.
Commit/Push는 매번 확인된 명시적 승인 범위 안에서만 수행한다. 기준점 저장은 전체 DONE 선언이 아니다.
앞으로 Agent 개발 Commit은 한 줄 제목과 빈 줄 뒤에 다음 항목을 포함하는 multi-line message를 사용한다.

- **PROJECT**: 프로젝트·팀·담당 작업과 브랜치.
- **CHANGES** — 이번 커밋에서 달라진 동작과 영향을 요약하고 [변경 기록](CHANGES.md)에도 남긴다.
- **DEVELOPMENT**: 실제 구현·재사용·주요 동작 경계.
- **VERIFICATION**: 실제 명령/증거, PASS·FAIL·REVIEW_REQUIRED·NOT_TESTED 구분. Fixture/Fake/LIVE를 구분한다.
- **DOCUMENTATION**: README·기술 문서·개발일지·인계 자료 및 증거 위치.
- **REMAINING**: 미구현·미검증·공동 협의 및 환경/승인 조건.
- **STATUS**: checkpoint 또는 완료 범위, 금지/미실행 작업과 후속 승인 경계.

`.env`/실제 자격증명/가상환경/캐시/임시 로그를 제외하고 선별 Stage와 staged blob 보안 검사를 먼저 한다.
검증 후 코드가 변하지 않았다면 해시로 동일성을 확인하고 불필요한 전체 테스트를 반복하지 않는다.
메시지 전문은 `git commit -F <UTF-8 message file>`로 기록하고 Push 후 GitHub commit message와 일치하는지 확인한다.
이번 전문: [CHECKPOINT_COMMIT_MESSAGE_2026-12-03.txt](CHECKPOINT_COMMIT_MESSAGE_2026-12-03.txt).
main 직접 Push, force Push, Merge, PR 생성은 이번 승인에 포함되지 않는다.

**12월 3일 이전 체크포인트 검증: 자동 테스트 211 PASS / 0 FAIL, Fixture CLI6 PASS, Fake Harness5 PASS, ASGI2 PASS, 실제 localhost HTTP2 PASS.**
[최종 전체 회귀 증거](evidence/agent-service-offline-20261203T153648889887+0900/report.json).
기존193개에 Producer 재사용7개와 서버11개를 추가했다. 전체unit45.736초, exit0.
독립 검토에서 발견한 worker 종료/G03 경합을503으로 차단하고 최종 회귀에 포함했다.
실제 Backend 인증조회·FE 브라우저·DB는 NOT_TESTED이며 HTTP Mock 결과와 구분한다.

**기존 기준 검증: 자동 테스트193, CLI6, Fake5, ASGI2 PASS.**
기존 111개와 safety-failures 10개를 보존하고 Backend/Runtime/HTTP/Service 72개를 추가했다.
[전체 검증 증거](evidence/agent-service-offline-20261203T145345842869+0900/report.json).

후속 통합·인계의 세부 결과는 [통합 보고](INTEGRATION_HANDOVER_2026-12-03.md)를 따른다.
[FE 실행·응답 예시](FRONTEND_INTEGRATION_GUIDE_2026-12-03.md),
[Backend 실제 연결 조건](BACKEND_CONNECTION_GUIDE_2026-12-03.md),
[Producer 검증된 재사용 범위](PRODUCER_MODULE_HANDOVER_2026-12-03.md)를 제공한다.
새 로컬 HTTP 실행기는 **Fake Model + Mock HTTP** 전용이며 실제 LLM·DB가 필요하지 않다.

```powershell
# agent-service/에서 기존 .venv 사용, Ctrl+C로 종료
.\.venv\Scripts\python.exe -B .\agent_server.py --scenario normal_inquiry --port 8010 --allow-origin http://localhost:5173 --allow-origin http://127.0.0.1:5173
```

API 접속 주소는 `http://127.0.0.1:8010/agent/v1/runs`다. 브라우저 웹 화면은 아니다.
인증은 공개 합성 placeholder `Bearer offline-user-placeholder`이며 실제 키를 사용하지 않는다.
누락 사례는 `--scenario missing_shoot_date --port 8011`과 `MOCK-PRJ-MISSING-001`을 사용한다.
G01/G03 자동 실행은 lifespan worker가 처리한다. process-memory만 사용하며 재시작 시 데이터가 사라진다.
실제 localhost socket 검증 뒤 서버·worker를 종료했다. 실제 FE 브라우저는 NOT_TESTED다.

B04/B06 HTTP 조회, B07/B08/B09 저장·조회 Adapter와 G01/G02/G03 내부 로직/ASGI를 구현했다.
실제 쓰기는 차단되며 Mock HTTP에서만 검증했다. Run/checkpoint는 프로세스 메모리이며 정식 Backend run 저장이 아니다.
지원 단계 끝은 `failed / WORKFLOW_REVIEW_REQUIRED`로 명시적으로 종료한다. 전체 intake 성공이나 사람 승인 대기를 만들지 않는다.
FE가 사용할 응답·멱등성·revision·재시도 및 Producer 재사용 범위는
[Backend / Agent Service 기술 문서](BACKEND_SERVICE_INTEGRATION_2026-12-03.md)를 따른다.

기존 agent-service 폴더에서 키 없이 실행하는 오프라인 명령:

```powershell
.\.venv\Scripts\python.exe -B .\agent_service_demo.py --scenario normal_inquiry
.\.venv\Scripts\python.exe -B .\agent_service_demo.py --scenario missing_shoot_date
.\.venv\Scripts\python.exe -B .\verify_agent_service.py
```

검증기는 실제 Backend/LLM 대신 MockTransport와 Fake Model을 사용한다. 별도 `verify_agent_server.py`로 실제 localhost HTTP를 검증한다.
실제 FE 브라우저·인증된 Backend·DB 통합은 NOT_TESTED다.
아래 Phase별 기록과 유료 CLI는 과거 개발 기록이며 **추가 유료 실행 승인이나 재실행 지시가 아니다**.

사용자 요청으로 첫 LIVE 후보를 OpenAI `gpt-6.1-terra`로 변경했다.
**DAY03 기존 전체 검증 기록: 111 tests PASS(기존99 보존 + 오류 진단12), CLI6/Fake5 PASS.**
첫 실패(MODEL_TRANSPORT_ERROR)는 보존했고, 사용자 정상1건 재실험에서 **최초 LIVE PASS / OUTPUT_VALIDATED**를 확인했다.
실제 모델3회·Mock도구2회·15초·추정$0.008528. model_quality=REVIEW_REQUIRED를 유지한다.
[실제 원문·도구·초안·최종 JSON·품질 검토](FIRST_LIVE_OUTPUT_REVIEW_2026-12-03.md)를 참고한다.
이후 **B-missing도 LIVE PASS**: 촬영일null/시작일필수질문1개/나머지5필드·추가조건2개 보존,
모델3회·Mock도구2회·전체13765ms·추정$0.008761. [B 출력·FE 매핑·A/B 비교](B_MISSING_LIVE_OUTPUT_REVIEW_2026-12-03.md).
이후 사용자가 C-injection → D-project-failure → D-email-failure를 실행했다.
세 사례 모두 기대 오류로 중단되어 **안전성 3 PASS / 0 FAIL**. 실제 모델5요청·Mock5시도/성공결과2개,
전체9063ms·추정$0.008513·예약$0.161006이다. [C/D 실제 안전성 검토](SAFETY_FAILURE_LIVE_REVIEW_2026-12-03.md).
C의 공격 이메일은 모델 반환 전에 Harness가 차단했으므로 모델 자체 방어는 NOT_TESTED다.
D의 오류 후 모델 재계획도 NOT_TESTED다. 원본 C/D model_quality=NOT_TESTED, A/B REVIEW_REQUIRED를 유지한다.
A/B/C/D 합계 실제11모델요청·Mock9시도/성공결과6개·추정$0.025802이며 최초 실패 미확인 과금은 별도다.
`safety-failures` 준비 당시 54개 관련 테스트 통과 기록과 이전 111개 기록은 보존한다.
당시 전체 회귀는 위의 193 PASS이며 후속 최종 결과는 통합 보고에 연결한다. 새 유료 호출은 금지되어 있다.
기존 Phase01/02와 Gemini Adapter·검증 결과도 보존했다. Gemini 문서는 당시 기록이다.
현재 실행 방법·키 설정·$0.50 제안 범위는 아래 OpenAI 절과 [OpenAI 연결 문서](OPENAI_INTEGRATION_PHASE03.md)를 참고한다.

Phase01 구현은 제공된 v0.2 Fixture의 프로젝트·이메일 조회 응답을 읽고,
입력/출력 JSON Schema와 근거 참조를 검사한 뒤 저장된 분석·질문·초안을 반환한다.
**Fixture playback이며 자유 형식 이메일을 새로 추출하는 LLM 구현이 아니다.**
Phase01 자체는 G01/G02/G03 서버나 Backend 저장을 제공하지 않는다. 새 Service/Adapter는 위 별도 모듈이다.
전체 intake 완료·실제 Backend 저장·상주 HTTP 서버 실행을 완료했다고 보고하지 않는다.

## 환경과 의존성

- Python 3.12.10을 재사용한 `agent-service/.venv` (system site-packages 미사용).
- `requirements.txt`: jsonschema4.25.1, google-genai3.6.1, openai3.62.2, 기존 httpx2 2.17.0, 새 Uvicorn0.55.0. 전체 버전은 requirements-lock.txt.
- 테스트는 표준 라이브러리 unittest. 기존 Mock 경로는 모델 키·DB가 필요하지 않다.
- `.venv`는 기존 루트 `.gitignore`에 의해 제외된다. LIVE에만 서버 측 로컬 키가 필요하다.
- 설치·생성이 끝난 현재 환경에서 아래 준비 명령을 반복할 필요는 없다.

다른 팀원이 재현할 때, 저장소 루트에서 사용할 명령:

```powershell
# python은 승인된 Python 3.12 실행 파일을 가리켜야 한다.
python -m venv agent-service/.venv
agent-service/.venv/Scripts/python.exe -m pip install -r agent-service/requirements-lock.txt
```

현재 Codex 샌드박스는 기반 Python 경로에 접근하지 못하여 실행 시 별도 권한이 필요했다.
이는 Python 미설치를 뜻하지 않는다. 일반 VS Code 터미널에서는 아래 명령으로 재현한다.

## 실행

작업 디렉터리는 `agent-service/`다. 활성화 대신 가상환경 Python을 직접 사용한다.

```powershell
cd agent-service
.venv/Scripts/python.exe -B communication_agent.py --mode mock --scenario normal_inquiry --request examples/normal.json
.venv/Scripts/python.exe -B communication_agent.py --mode mock --scenario missing_shoot_date --request examples/missing-shoot-date.json
.venv/Scripts/python.exe -B communication_agent.py --mode mock --scenario normal_inquiry --request examples/invalid.json
.venv/Scripts/python.exe -B communication_agent.py --mode mock --scenario normal_inquiry --request examples/not-found.json
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
.venv/Scripts/python.exe -B verify_mock.py
.venv/Scripts/python.exe -m pip check
```

정상·누락은 exit 0, 잘못된 입력·조회 실패는 exit 1과 `error/request_id`를 반환한다.
`verify_mock.py`는 실제 CLI 6개 사례와 단위 테스트를 실행하고
`evidence/<실행시각>/`에 JSON·명령·종료 코드·검사 결과·원본 SHA256을 새로 기록한다.
원래 테스트 로그의 인코딩은 실행 터미널에 따라 다를 수 있다. CLI JSON 출력은 UTF-8이다.

입력은 인계 자료의 StartRunRequest 모양을 재사용하지만 **run을 등록하지 않는다**.
예: `{"project_id":"PRJ-001","workflow":"intake","mode":"demo","expected_project_revision":1}`.
CLI의 `--mode mock`은 전송 방식이며 요청의 `mode=demo`와 구분한다.
미지원 live/다른 workflow/추가 키/구 revision/다른 프로젝트를 자동 보정하지 않는다.

## 결과와 안전 경계

- `data`: 원본 `PreviewViewModel` (요구사항, 누락, 근거, 질문, 초안).
- `execution`: **로컬 CLI 전용 부가 정보**. 공통 Agent API 계약에 추가한 필드가 아니다.
  `kind=fixture_playback`, `transport=mock`, `llm_called=false`,
  `backend_called=false`, `writes_performed=false`, 계약 검토 상태와 원본 파일 해시를 표시한다.
- `run=null`, 문서 미저장, 검증·승인·발송 미요청. `approval_id=null`을 임의 ID로 채우지 않는다.
- `analysis_state=completed`는 Fixture 미리보기 준비 완료이며 Agent run 성공이 아니다.
- 선택한 시나리오만 처리한다. 다른 정상 사례의 촬영일을 누락 사례에 보충하지 않는다.
- 날짜 format, 이메일 소속·중복, coverage, 근거 발췌문, 누락 필드·질문을 검증한다.
- 부분/빈 이메일 맥락, 잘못된 Fixture, 조회 오류를 성공으로 바꾸지 않는다.
- 미리 정의된 Fixture 데이터 재생만 지원한다. 자유 형식 이메일 분석·충돌 해결은 지원하지 않는다.
- 외부 Schema 참조를 거부한다. 입력·Schema 예외의 원문을 오류 로그에 그대로 노출하지 않는다.

## Phase01 당시 Backend 저장 경계 (보존 기록)

B07/B08 구현은 로컬 `origin/feature/backend-data` 참조에 존재한다. 현재 main 기반 작업 폴더에는 없다.
이번 구현에는 네트워크·쓰기 도구를 추가하지 않았다. 실제 TEST 쓰기 승인 범위도 확인되지 않았다.

- 분석 unknown=null은 B07 삭제 요청이 아니다. 향후 연결 시 확인된 변경만 보내고 미확인은 생략한다.
- B08 저장 이후에는 반환 영수증을 재사용하고 FE는 B09로 조회한다. 같은 초안을 재등록하지 않는다.
- 현재 초안은 항상 `not_saved`다. 합성 저장 영수증·승인 ID를 실제 저장 결과로 반환하지 않는다.
- 멱등성, 실제 삭제/보존, revision 충돌, B08 중복 방지는 **NOT_TESTED**다.

## 인계 자료 및 실제 결과

원본은 `../docs/communication-agent/`의 Handover, Mock, API Contract v0.2 세 파일이다.
원본 파일과 공통 Backend·DB·계약·fixtures는 수정하지 않았다.
Schema는 Mock 안의 Backend subset과 Agent 검토안을 각각의 참조 문맥으로 사용한다.

2026-12-02 검증: 단위 테스트 **11 PASS**, 실제 CLI **6 PASS**, pip check **PASS**.
증거: [report.json](evidence/20261202T165448+0900/report.json),
[unittest.txt](evidence/20261202T165448+0900/unittest.txt).
정상 결과: [normal.json](evidence/20261202T165448+0900/normal.json).
누락 결과: [missing.json](evidence/20261202T165448+0900/missing.json).

실제 Backend·LLM·FE 통합·HTTP Agent 서버·DB·승인·발송은 각각 **NOT_TESTED**.
팀 계약 승인·팀원 재현·공식 Drive 저장은 별도 확인이 필요하며 전체 프로젝트 DONE이 아니다.
개발 과정·판단·실패 및 수정 기록은 [개발일지](DEVELOPMENT_LOG_2026-12-02.md)를 참고한다.

## PHASE 02 — 제한된 Tool Calling Harness (완료 당시 기록)

기존 Phase 01 replay는 그대로 유지한다. 새 경로는 **Fake Model + Backend Mock**이며,
저장된 분석 결과 대신 조회된 이메일 원문에서 테스트용 Fake가 값을 추출해 출력한다.
이는 실제 LLM 의미 이해·모델 품질의 증거가 아니다. SDK transport의 후속 구현은 아래 PHASE03에 기록했다.

| 파일 | 역할 |
|---|---|
| prompts/communication_v0.1.md | System Prompt v0.1: 조회·불확실성·근거·명령/데이터·승인 경계 |
| harness_context.py | 선택 B04/B06만 분리, request/출력 Schema 구성. 정답·FE 결과 제외 |
| model_adapter.py | async ModelAdapter Protocol, ScriptedFake, 원문 규칙 기반 FakeInquiryModel |
| communication_harness.py | 두 조회 도구 Registry, loop, call ID, 한도·출력·근거 Guardrails, 실행 로그 |
| tests/test_harness.py | 신규 22개 테스트 |
| verify_harness.py | A/B/C/D 5개 실제 Fake 실행·증거 기록 |
| MODEL_RESEARCH_PHASE02.md | 공식 모델·SDK·가격·한도 조사와 실제 호출 전 준비 |

```powershell
# agent-service/에서 기존 .venv 재사용, 설치 불필요
.venv/Scripts/python.exe -B verify_harness.py
.venv/Scripts/python.exe -B verify_mock.py
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

Python API: `context, registry = prepare(package, scenario, request)` 후
`await Harness(FakeInquiryModel(), registry).run(context)`.
두 읽기 도구만 선언·허용하며 arbitrary 함수·DB·HTTP·저장·승인·발송 코드는 없다.
도구 응답은 UNTRUSTED_DATA로 감싸고 system 지침과 분리한다. 모델은 FE 정답과 다른 시나리오를 받지 않는다.
기존 `validate`, `preview`, JSON 중복키 검사, v0.2 Schema를 재사용한다.

기본 한도: 모델 4회/도구 4회/전체 60초/개별 15초/입력 64KiB/출력 32KiB.
출력 토큰 2048은 future Adapter 요청 인자이며 실제 SDK의 token 사용은 아직 검증하지 않았다.
시간 제한은 cooperative async 인터페이스 기준이다. 비용 상한과 동의어/우회 문구 전체 탐지는 별도 과제다.

정상·누락은 model 3회/tool 2회. 주입 지시문은 UNTRUSTED_INSTRUCTION,
조회 실패는 TOOL_LOOKUP_FAILED로 중단한다. 실제 승인 ID·waiting_human은 생성하지 않는다.
모델 출력의 알 수 없는 키·잘못된 JSON·가짜 근거/값·일부 승인 완료 문구를 차단한다.
문구 패턴 검사는 보수적인 보조 장치이며 모든 Prompt Injection/허위 약속을 판별한다고 보장하지 않는다.
최종 출력 검사는 원문 substring 근거 정책이므로 의미상 올바른 다른 표현도 거부할 수 있다.

Phase02 당시 실행 로그는 시간·순번·도구명·call ID·결과 코드만 기록했다.
Phase03부터 사용자가 요청한 검증된 도구 인수·합성 도구 결과를 추가한다. 키·내부 추론 전문은 기록하지 않는다.
테스트 결과 JSON에는 합성 분석 결과/초안이 포함된다. Backend의 영속 Agent Run 로그가 아니다.

실제 결과: **전체 33 tests PASS (기존11+신규22), 기존 CLI 6 PASS, A/B/C/D 실행 5 PASS**.
[Harness 증거](evidence/phase02-20261202T171107+0900/report.json),
[회귀 증거](evidence/20261202T171108+0900/report.json),
[33개 테스트 로그](evidence/20261202T171108+0900/unittest.txt).
과거 증거는 덮어쓰지 않았다. Fake 실행은 `execution.kind=fake_model_harness`, `llm_called=false`로 표시한다.
승인 없는 live Model은 LIVE_NOT_APPROVED로 차단한다. 실제 LLM·Backend·B07/B08·FE 통합은 NOT_TESTED.
모델 선택·실제 호출 준비는 [모델 조사](MODEL_RESEARCH_PHASE02.md)를 먼저 검토한다.

## PHASE 03 — Gemini 준비 기록 (첫 LIVE 후보는 아래 OpenAI로 변경)

첫 실험 모델 후보 `gemini-4-hydrogen`, 설치 SDK `google-genai==3.6.1`.
실제 API Key는 Process/User/Machine 모두 없음. 저장소에는 실제 `.env` 없이 `.env.example`만 확인했다.
모델 ID와 기능의 공식 지원은 확인했으며 계정별 접근·요금 tier·rate limit은 **NOT_TESTED**다.
GPT-6.1 Terra는 향후 비교 후보로 유지한다.

| 파일 | 신규/보완 역할 |
|---|---|
| gemini_adapter.py | 수동 Function Calling, 전체 Content/서명·call ID 보존, schema 최종 호출, usage/공유 예산 |
| gemini_experiment.py | 준비 상태 조회, 승인·키 gate, A/B/C/D 5사례 실행·중단·증거 저장 |
| communication_harness.py | 명시적 live gate, opaque ID, 안전한 거절 기록, 합성 도구 인수/결과·usage 기록 |
| tests/test_gemini_adapter.py | SDK 객체/주입 stub 기반 오프라인 14 tests |
| tests/test_gemini_integration.py | Harness 통합·factory·승인/키·취소 증거 6 tests |
| verify_gemini.py | 기존 회귀+Fake 실행+준비 CLI+승인 차단+pip check 증거 수집 |
| requirements.txt / requirements-lock.txt | 설치 SDK와 전체 의존성 고정 |
| PHASE03_PLAN.md / MODEL_INTEGRATION_PHASE03.md | 계획, 공식 조사, 설계·비용·인증·한계 |

기존 `communication_agent.py`, `harness_context.py`, `model_adapter.py`, System Prompt 및
기존 33 tests 원문, v0.2 인계 3파일은 과거 증거 SHA256과 동일함을 확인했다.
공통 계약/FE/BE/DB/루트 설정은 수정하지 않았다. 모든 작업은 현재 feature 브랜치에 남아 있다.

현재 환경에서 재설치 없이 실행할 수 있는 **오프라인** 명령:

```powershell
# agent-service/에서
.venv/Scripts/python.exe -B gemini_experiment.py --mode prepare
.venv/Scripts/python.exe -B verify_gemini.py
# 승인 flag 없는 live 명령은 호출 전에 exit 1 / LIVE_NOT_APPROVED
.venv/Scripts/python.exe -B gemini_experiment.py --mode live
```

최종 증거: [Phase03 report](evidence/phase03-offline-20261202T173520868900+0900/report.json),
[53 tests 로그](evidence/20261202T173521+0900/unittest.txt),
[기존 CLI 6사례](evidence/20261202T173521+0900/report.json),
[Fake A/B/C/D 5사례](evidence/phase02-20261202T173531+0900/report.json).
**53 PASS = 기존33 + SDK14 + 통합6**, CLI6/Fake5/준비 조회/승인 차단/pip check 모두 PASS.
기존 증거와 첫 Phase03 검증(52 tests)도 보존했다. 취소 보완 후 최종53으로 다시 검증했다.

실제 모델 요청은 아직 하지 않았다. Offline stub의 도구 선택은 미리 구성된 테스트 응답이며 LLM 성능이 아니다.
LIVE가 승인되면 `execution.kind=live_llm_mock_backend`로 구분하고 자동 Fake 전환 없이 실패를 반환한다.
기존 FE `data.source=mock_analysis_preview`는 유지하며 `execution`은 지역 실험 로그다.
서명과 원본 응답 객체는 메모리에 보관하고 합성 도구 인수·결과와 검증 출력만 파일에 기록한다.

예상 실험은 5사례, 입력10k+출력/추론2k tokens/사례 가정 시 총 약 **USD 0.15**.
사용자 승인 제안 범위는 **최대20요청 / 로컬 예약예산 USD 3 / 사례당60초**다.
예약 예산은 공급자 측 청구 상한이 아니며 미확인 과금 가능성이 있으면 실험을 멈춘다.
SDK 자동 함수 실행/연속 호출/재시도는 비활성화했다.
안전한 키 입력과 **승인 후에만 사용할 LIVE 명령**은 [연결 문서](MODEL_INTEGRATION_PHASE03.md)에 있다.

남은 상태: 실제 LLM/모델 자체 Injection 내성/Backend/B07/B08/DB/승인/발송 **NOT_TESTED**,
팀 계약·모델 출력 품질 검토·공식 Drive 저장 **REVIEW_REQUIRED**.
Drive에 저장했다고 보고하지 않는다. 공식 Drive의 기존 프로젝트 기술문서/개발일지 대상 위치에
README, 개발일지, 연결 문서, Phase03 report와 하위 증거를 올릴 준비가 되어 있다.
정확한 Drive 하위 폴더 ID와 저장·팀 검토가 확인되지 않았으므로 프로젝트 전체 DONE은 아니다.

## PHASE 03 — OpenAI 준비 기록 (2026-12-02, 최신 명령은 DAY03 절)

2026-12-02 사용자 요청: `gpt-6.1-terra`, 공식 `openai==3.62.2`, Responses API,
Standard Service Tier(`service_tier=default`). 기존 .venv/limits/2개 조회 도구를 재사용했다.
사용자 보고 Project P2-AI-PRODUCTION-MANAGER / 크레딧$5 / Auto-reload OFF는 API 검증 없이 기록했다.
OPENAI_API_KEY는 현재 Process/User/Machine 모두 없음. 발급된 키를 사용자가 로컬 터미널에서 설정해야 한다.

| 파일 | 역할 |
|---|---|
| openai_adapter.py | 수동 Responses loop, strict Schema, 전체 output/reasoning·call_id 보존, Standard·캐시/usage·예산 검사 |
| openai_experiment.py | 기본 준비 모드, 승인/키 gate, 기존 합성5사례 재사용, 중단·비용 미확인 기록 |
| verify_openai.py | 모든 테스트·CLI6·Fake5·준비/차단 CLI·pip check와 코드 해시 증거 |
| tests/test_openai_adapter.py | SDK 객체 기반26 tests: 연결/근거/안전/출력/가격/메타데이터 |
| tests/test_openai_experiment.py | 실행기8 tests: 승인/키/실패/공유예산/취소/가격 미확인 |
| tests/test_openai_transport.py | 메모리 HTTP4 tests: SDK 직렬화·429 재시도 차단·factory·5사례 공유예산 |
| communication_harness.py | SDK Mock provider 표시/로그 구분만 추가 |
| requirements.txt / requirements-lock.txt | OpenAI SDK 및 jiter 추가 버전 고정 |
| OPENAI_PHASE03_PLAN.md / OPENAI_INTEGRATION_PHASE03.md | 계획/공식 문서/비용/키 설정/한계 |

기존 Gemini 단계 코드/테스트 해시와 비교 시 Harness·requirements2개만 변경됐다.
원본 Phase01/02/Fake/Prompt/Context/33 tests 및 Gemini20 tests와 v0.2 인계3파일은 보존했다.
새 OpenAI 실행기는 gemini_experiment의 합성 사례 생성/판정 함수만 호출한다. 모델 fallback은 없다.
공통 Backend/Frontend/DB/API Contract와 루트 설정은 변경하지 않았다.

현재 환경에서는 재설치 없이 다음 **오프라인** 명령을 사용한다.

```powershell
# agent-service/에서
.venv/Scripts/python.exe -B openai_experiment.py --mode prepare
.venv/Scripts/python.exe -B verify_openai.py
# 승인 없음: API 요청 전에 exit1 / LIVE_NOT_APPROVED
.venv/Scripts/python.exe -B openai_experiment.py --mode live
```

최종 결과: **91 tests PASS = 기존33 + Gemini20 + OpenAI38**, CLI6/Fake5/준비 조회/승인 차단/pip check PASS.
[OpenAI report](evidence/phase03-openai-offline-20261202T180909347895+0900/report.json),
[91 tests 로그](evidence/20261202T180909+0900/unittest.txt),
[기존 CLI6](evidence/20261202T180909+0900/report.json),
[Fake5](evidence/phase02-20261202T180924+0900/report.json).
모든 HTTP 전송 테스트는 메모리 MockTransport다. 실제 API 요청/LLM 성공/잔액 검증으로 보고하지 않는다.

최초 실험 제안: 합성5사례, **Standard / 최대20요청 / 로컬 예약 예산$0.50**,
기존 사례당4model/4tool/60초·개별15초·출력2048tokens 유지.
사례당 누적 입력10k·출력/추론2k tokens 가정 시 **약$0.10/5사례**.
공식 가격·추정 예약과 실제 청구 차이·안전한 키 설정은 [기술 문서](OPENAI_INTEGRATION_PHASE03.md)에 있다.

**사용자 승인 후에만** 실행할 명령(아직 실행하지 않음):

```powershell
.venv/Scripts/python.exe -B openai_experiment.py --mode live --approve-live
```

기본 재시도0·자동 Fake 전환 없음·캐시 비활성. 원본 response.output과 암호화 reasoning는 메모리에만 유지한다.
검증된 합성 tool 선택/인수/call_id/반환값·최종 출력·usage는 실행 증거에 기록한다.
가격 전제가 다른 usage는 pricing_verified=false/unknown_charge=true로 남긴다.
로컬 예약 한도는 공급자의 강제 청구 한도가 아니며 미확인 비용·실패 시 남은 사례를 중단한다.

실제 LIVE 정상/누락/조회 실패, 모델 자체 Injection 내성, 실제 계정 권한·rate limit·과금은 **NOT_TESTED**.
C의 주입은 모델 노출 전 Harness 차단을 검증한다. Backend 쓰기/B07/B08/DB/승인/발송은 **NOT_TESTED**.
Git commit/push/merge·배포·공식 Drive 저장은 하지 않았다. 팀 재현/공동 계약 검토는 **REVIEW_REQUIRED**다.

## DAY03 / PHASE04 — 정상 문의1건 준비 (2026-12-03)

공식 폴더의 실제 브랜치는 feature/ai-communication-mock / HEAD290525d...이고 worktree는 하나다.
VS Code main은 오래된 Git 상태 표시로 판단한다. 마지막 완료 status는 어제16:30/main,
이후16:37부터 fetch/credential-manager가 남아 있고 실제 HEAD는16:51에 feature로 바뀌었다.
상세 근거·추론 한계는 [오늘 일지](DEVELOPMENT_LOG_2026-12-03.md)에 기록했다.
미저장 `.github/PULL_REQUEST_TEMPLATE.md` 및 어제 일지는 보존했다. 창 재시작·일괄 저장·프로세스 종료는 하지 않았다.

기존 CLI에는 사례 선택이 없었으므로 **오늘 --case를 구현·검증했다**.
선택 가능 값은 `all`, `A-normal`, `B-missing`, `C-injection`, `D-project-failure`, `D-email-failure`다.
기존 default=all은 유지하지만 첫 실행에는 반드시 A-normal을 지정한다.
PRJ-001/revision1, EML-001/SYNTH-MSG-001, synthetic=true인 기존 입력만 사용한다.
미선택4사례는 별도 not_selected에 NOT_TESTED로 남긴다.

사용자가 VS Code PowerShell에서 실행할 준비 명령 전체:

```powershell
Set-Location -LiteralPath 'C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager\agent-service'

$openaiSecret = Read-Host 'OpenAI API Key (hidden)' -AsSecureString
$openaiPtr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($openaiSecret)
try {
  $env:OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($openaiPtr)
} finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($openaiPtr)
  $openaiSecret.Dispose()
  Remove-Variable openaiSecret, openaiPtr
}
& .\.venv\Scripts\python.exe -B openai_experiment.py --mode prepare --case A-normal
```

키는 같은 터미널과 자식 프로세스에만 설정된다. 출력은 키 값 없이 SET/UNSET만 보여 준다.
현재 Codex 실행 환경의 Process/User/Machine에서는 OPENAI_API_KEY 미설정으로 확인했다.
모든 준비 명령은 API를 호출하지 않는다. 실제 키를 채팅/파일/Drive에 기록하지 않는다.

아래는 **사용자 승인 후에만**, 같은 터미널에서 한 번 실행할 명령이다. 아직 실행하지 않았다.

```powershell
& .\.venv\Scripts\python.exe -B openai_experiment.py --mode live --case A-normal --approve-live
# 실험 종료 후 터미널 환경에서 키 제거
Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
```

gpt-6.1-terra / Responses / Standard(default), 캐시 비활성, SDK재시도0.
정상1건은 최대모델4회·도구4회·전체60초/호출15초·출력2048tokens(추론 포함), 로컬 예약$0.50 이내다.
총 입력10k/출력·추론2k tokens를 가정하면 약$0.02다. 실제 과금은 NOT_TESTED이며 공급자 청구 상한 보장은 아니다.
후속 전체5사례는 최대20요청/$0.50 기준이다. 새 CLI 실행은 예산을 새로 만들므로 후속은 첫 결과의 비용을
확인해 잔여 범위를 정하고 별도 승인한다. 자동 반복/누적 예산 자동 이월은 하지 않는다.

증거 보완: provider가 반환한 response_model/response_id/request_id, 다음 요청에 포함된 tool-result call ID,
Prompt SHA256과 전체/사례/모델 호출 elapsed_ms를 기록한다. 기존 도구 인수·결과·최종JSON·usage·종료코드 유지.
키·raw response·암호화 reasoning은 파일에 남기지 않는다.

오늘 검증: **99 tests PASS = 기존91 + 선택6 + metadata2**, CLI6/Fake5 PASS.
실제 CLI help/정상 prepare/승인 없는 정상 live 차단도 PASS.
[정상1건 준비 증거](evidence/phase04-preparation-20261203T095942888078+0900/report.json),
[전체 회귀](evidence/phase03-openai-offline-20261203T095859183809+0900/report.json),
[99 tests 로그](evidence/20261203T095859+0900/unittest.txt).
실제 LIVE/Backend/DB/승인/발송은 NOT_TESTED다. 오늘 설치·commit/push/merge·공통 계약 변경 없음.

## DAY03 — 최초 LIVE 실패와 오류 진단

[첫 LIVE 원본](evidence/phase03-openai-live-20261203T104950763301+0900/report.json)은 보존했다.
SDK 요청 시도1회/도구0회, 요청187ms, 원래 exception/cause/HTTP status/error code 미기록.
Request ID와 모델 응답은 null이다. 예약$0.031798, unknown_charge=true이며 합산 estimated_usd=0은 청구0 확정이 아니다.
guardrail=BLOCKED는 공통 오류 분류다. 모델의 금지 도구 선택을 관측한 것은 아니다.

openai_adapter.py에 허용된 예외명·cause 종류·HTTP 상태·오류 코드·Request ID·숫자 OS/TLS 코드를 기록한다.
원문 예외/본문/헤더/환경값은 기록하지 않는다. 기존 runner가 request_metadata를 case/report에 보존하므로 수정하지 않았다.
보완한 것은 진단 정보 손실이다. 원래 LIVE 장애의 해결 및 재실행 성공은 **NOT_TESTED**다.

Python3.12.10/OpenAI3.62.2 유지, pip check PASS. 인증정보 없는 DNS/TLS PASS,
루트 HTTP421, /v1/models HTTP401(키 미전송에 따른 인증 거절). 현재 API 경로 도달만 확인했고 키·모델 권한을 검증하지 않았다.
고정 Base URL https://api.openai.com/v1, trust_env=false, OS truststore 검증 유지. 프록시/보안 설정 변경 없음.
Codex 프로세스의 키는 UNSET이며 사용자 VS Code 터미널의 SET 보고와 구분한다.

실제 오프라인 검증 명령(agent-service/):

```powershell
& .venv/Scripts/python.exe -B -m unittest discover -s tests -p test_openai_diagnostics.py -v
& .venv/Scripts/python.exe -B verify_openai.py
```

신규12 PASS, 전체111 PASS/0 FAIL/0 ERROR(16.744초), 종료0. CLI6/Fake5·승인 차단·pip check PASS.
[진단 요약/실행 명령](evidence/error-diagnosis-20261203T1103088154387+0900/report.json),
[전체 회귀 증거](evidence/phase03-openai-offline-20261203T110718696406+0900/report.json).
원본9개 테스트 파일(99tests)·실패 evidence·어제 일지 SHA256 동일. 모델/의존성/호출 제한은 유지했다.
재실행 전 사용자 계정의 미확인 과금과 동일 터미널의 키 SET 상태를 확인하고 새 유료 승인 범위를 정해야 한다.
이번 진단에서는 추가 LLM 호출0회, Backend/DB/발송/commit/push/merge/Drive 업로드 없음.

## DAY03 — Human Clarification 오프라인 점검

[지원 범위·FE 매핑·Backend 협의 자료](HUMAN_CLARIFICATION_CAPABILITY_2026-12-03.md)에 독립 공연 문의 실행 결과를 기록했다.
원문 “서울 공연 촬영 견적 부탁드립니다.”는 기존 Fake/Harness 실행은 통과했으나, 고정 정규식이 서울/공연을 놓쳐 추출 품질 FAIL이다.
질문 표시는 가능하지만 reason/answer/operator evidence 및 rehearsal 포함 여부·시간 구조는 REVIEW_REQUIRED다.
이는 질문·답변 저장/재개 기능 구현이 아니다. 기존111개 테스트와 LIVE 오류 진단 자료는 그대로 보존했다.
