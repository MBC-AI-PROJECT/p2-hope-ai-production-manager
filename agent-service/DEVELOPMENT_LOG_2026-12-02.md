# AI-03 / AI-06 개발일지 — 2026-12-02 (Asia/Seoul)

## 목적과 초기 상태

사용자가 제공한 v0.2 인계 자료로 정상/촬영일 누락 문의의 명시적 Mock 최소 실행을 만든다.
기존 Agent 구현은 없었으며 agent-service/에는 .gitkeep만 있었다.
Handover·Mock·Contract는 사용자 제공 미추적 파일이며 구현 완료 증거가 아니다.
루트 AGENTS.md 적용, 하위 AGENTS.md 없음. 공통 계약은 REVIEW_REQUIRED다.

시작 main/로컬 origin/main: `290525d572d3b1d772cf35f416984629aa52fec4`.
`git ls-remote origin refs/heads/main`은 샌드박스 네트워크 차단 후 권한을 받아 재시도했으나
응답이 없어 중단했다. 원격 최신 여부는 확인하지 못했다.
동일 커밋인 로컬 main에서 `feature/ai-communication-mock` 생성.
기존 docs/communication-agent 파일은 유지했다. commit/push/merge/deploy는 하지 않았다.

## 개발 판단 기록 (팀 승인 Decision Log와 별개)

- 사용자 승인 범위: 초기 Agent의 Fixture Mock 구현·가상환경·실제 실행·검증·문서화.
- AI 구현 선택: 인계 문서의 PreviewViewModel 재사용, CLI 범위, 기존 Python 3.12.10 + jsonschema.
- 신규 LLM 추출이나 서버 run 저장을 가장하지 않고 제공된 EXPECTED_MOCK 결과를 재생한다.
- `execution`은 로컬 CLI의 출처 표시이며 G01/G02/G03 공통 계약 변경이 아니다.
- 실제 승인 요청이 없으므로 run=null 및 승인 미요청을 강제한다.
- B07 unknown=null을 쓰기 요청으로 변환하는 코드와 B08 저장 호출은 이번 범위에 없다.
- 원본 미래 승인/저장 시나리오는 실행 allowlist에 넣지 않았다.
- 사용 모델·프롬프트: 애플리케이션 LLM/프롬프트 실행 없음. 이번 코딩 보조 제안과 제품 AI 실행을 구분한다.

## 변경 파일

- communication_agent.py: 요청·조회 Fixture·출력 Schema 검증, 근거/소속/coverage 검사, JSON CLI.
- tests/test_communication.py: 정상·누락·오류·근거·승인 경계 11개 unittest.
- examples/*.json: 정상/누락/잘못된 입력/없는 프로젝트의 CLI 요청 4개.
- verify_mock.py: 6개 CLI 실행과 단위 테스트의 실제 결과 기록.
- requirements.txt / requirements-lock.txt: 직접 의존성과 실제 설치 버전.
- README.md / 이 개발일지: 실행·제약·판정·인계.
- evidence/20261202T165448+0900/: 실제 출력 JSON 6개, unittest.txt, report.json.
- .venv/: 기존 Python 기반 격리 환경, Git 제외. 루트 README 및 공통 파일은 수정하지 않았다.

## 실제 준비·실행 명령

설치 Python의 절대 경로는 로컬 실행에만 사용했고 코드에는 넣지 않았다.

```powershell
git --no-pager status --short --branch
git --no-pager rev-parse main origin/main
git --no-pager ls-remote origin refs/heads/main
git switch -c feature/ai-communication-mock
# 확인된 Python 3.12.10 실행 파일로 실행
python -m venv agent-service/.venv
agent-service/.venv/Scripts/python.exe -m pip install jsonschema==4.25.1
cd agent-service
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
.venv/Scripts/python.exe -B verify_mock.py
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m pip freeze
```

정확한 CLI 인자와 각 종료 코드는 evidence의 report.json에 기록되어 있다.
Python/venv 실행은 샌드박스가 기반 Python을 볼 수 없어 권한을 받아 수행했다.
네트워크를 사용한 것은 Git 조회 시도와 패키지 설치이며 제품 Backend/LLM 호출은 없다.

## 테스트 과정과 실제 결과

1. 테스트 먼저 작성. 첫 실행은 제품 모듈 미구현으로 ModuleNotFoundError — FAIL (예상된 초기 RED).
2. 첫 구현 후 검증 — FAIL: 루트 Schema의 정상 `$id` URN도 외부 참조처럼 거부함.
3. 원본 `$id=urn:hope:communication-agent:fe-proposal:0.2` 확인 후 루트만 허용하도록 수정.
   하위 식별자 재정의 및 외부 `$ref`는 계속 차단한다. 원본 계약은 수정하지 않음.
4. 최종 unittest 11개 PASS, 이후 실제 CLI+증거 기록 검증에서도 11개 PASS.

| 실제 검증 | 결과 | 관측 |
|---|---|---|
| 정상 문의 | PASS | 6필드·근거, missing_fields=[], 요구사항 완료, 미저장 초안 |
| 촬영일 누락 | PASS | shoot_date=null, 촬영일 질문, 납품일 유지 |
| 잘못된 입력 | PASS | boolean revision/빈 ID/추가 필드/live/타 workflow 거부 |
| 프로젝트 부재·구 revision | PASS | NOT_FOUND / STALE_VERSION, data 없음 |
| Fixture 조회 실패 | PASS | MOCK_LOOKUP_FAILED, 성공 결과 없음 |
| 잘못된 근거·다른 프로젝트·부분/빈 맥락·날짜 | PASS | 오류 반환 |
| 가짜 승인 ID·미래 승인 시나리오 | PASS | 차단, 정상 결과 run=null/approval_id=null |
| 원본 객체 보존 | PASS | execute 전후 입력 패키지 동일 |
| 실제 CLI 6개 | PASS | 정상/누락 exit0, 입력오류/부재/없는 입력파일/미래시나리오 exit1 |
| pip check | PASS | No broken requirements found |
| 실제 Backend 조회·B07/B08 TEST 쓰기 | NOT_TESTED | 네트워크/DB 호출 없음 |
| 실제 LLM 추출·Tool Calling | NOT_TESTED | 저장된 기대 결과 재생 |
| FE UI·G01/G02/G03·Polling·Retry | NOT_TESTED | 이번 CLI 범위 밖 |
| 승인·검증·발송·DB 업무 규칙 | NOT_TESTED | Fixture 재생으로 우회하거나 성공 주장하지 않음 |

JSON Schema 검증은 구조·날짜 형식을 확인한다. 근거 검사는 출처 ID·발췌문·참조 관계를 확인하며
모델 추출 품질, 전체 자연어 의미, 실제 DB 권한·승인·거래를 증명하지 않는다.

## 남은 문제와 인계

- CLI는 제공 시나리오를 재생한다. 임의 새 이메일의 추출·생성은 구현하지 않았다.
- Backend가 포함된 합의된 실행 기준, URL·TEST 승인·인증·모델 공급자/ID를 확인한 후 실제 연결해야 한다.
- G01/G02/G03와 전체 intake 종료·저장·승인 정책은 PM/FE/BE 공동 검토 필요.
- B07 생략/삭제 및 B08 저장 영수증 재사용·FE 중복 방지는 실제 TEST 통합에서 검증해야 한다.
- GitHub 코드 참조: 기반 SHA와 로컬 브랜치만 존재. 새 코드 commit/PR 링크 없음.
- 팀원 재현·리뷰: REVIEW_REQUIRED. 전체 Definition of Done 미충족.
- 공식 Drive 저장: 이 기록 작성 시 미수행. 저장했다고 주장하지 않는다.
  업로드 준비 자료는 이 일지, README, evidence의 report.json/unittest.txt/정상·누락 JSON이다.
  일지 대상: https://drive.google.com/drive/folders/18EG1D3dT-0DH0BlkkevV0ur7fxtBg8se
  실행·인계 대상: https://drive.google.com/drive/folders/1yiU0RceR8Tu4nUd_npv1aV7Ork2hDCRy
  공통 API Contract 폴더에 이번 로컬 CLI를 확정 계약으로 등록하지 않는다.

## PHASE 02 추가 기록 — LLM 연결 전 Harness

사용자 요청에 따라 feature/ai-communication-mock 유지, 기존 코드·테스트11/CLI6·과거 증거 보존.
현재 README/일지/report/제품 코드/테스트를 먼저 읽었다. 환경 재설치나 공통 계약 수정은 하지 않았다.
공식 모델 문서는 [별도 조사](MODEL_RESEARCH_PHASE02.md)에 링크·가격·가용성 한계를 기록했다.
가상환경 SDK 미설치, 전역 openai 3.49.0, 현재 프로세스 모델 키 없음(값 비출력)을 확인했다.

### 구현과 재사용

신규 Prompt v0.1, Context Builder, ModelAdapter Protocol/Fake, Tool Registry/Loop,
Structured Output 검증, Guardrails, Execution Log를 추가했다.
파일과 실행 순서는 PHASE02_PLAN.md에 기록했다. 작업 범위는 agent-service/다.
기존 communication_agent.py의 validate/preview/unique_object/failure와 인계 Schema를 재사용했다.
새 loop는 모델 생성 결과로 임시 미리보기를 구성해 기존 검사를 적용하며 FE 저장 정답은 사용하지 않는다.
정답 view_model을 canary로 교체해도 결과가 생성되고 모델 context에 canary가 없음을 검사했다.

FakeInquiryModel은 고정된 합성 문장에 대한 regex 테스트 더블이다. 일반 언어 모델이나 지능 평가가 아니다.
두 도구를 고르는 메시지를 생성하고 Harness가 검증·호출해 call ID가 연결된 응답을 되돌린다.
전체 합성 패키지, 다른 시나리오, 저장된 분석 정답, FE 화면 결과를 모델 입력에 넣지 않는다.
실제 SDK transport는 사용자 모델 선택 후 연결할 후속 항목이며 이번에 구현했다고 주장하지 않는다.

### 개발 실패와 수정

1. 신규 테스트를 먼저 작성: harness_context 없음으로 초기 RED 확인.
2. 16개 기본 Harness 테스트 PASS.
3. 추가 6개 테스트 중 2개 FAIL: 원문 발췌와 불일치하는 추출값을 기존 검사만으로 막지 못함;
   Backend Schema가 허용한 추가 필드가 모델 맥락에 노출됨.
4. Harness에 추출값/발췌문 연결 검사를 추가하고 모델 전달용 조회 응답을 명시적 필드로 제한.
   승인·발송 완료 문구 검사, await 후 및 최종 결과 전 deadline 검사도 보강.
5. 신규22 PASS, 최종 전체33 PASS. 기존 제품 코드와 테스트는 수정하지 않음.

### 실제 실행과 관측

agent-service/에서 기존 .venv를 사용했다. sandbox가 기반 Python을 볼 수 없어 실행 권한을 받아 수행했다.

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_harness.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_harness.py -q
.venv/Scripts/python.exe -B verify_harness.py
.venv/Scripts/python.exe -B verify_mock.py
.venv/Scripts/python.exe -m pip check
```

| 항목 | 실제 결과 |
|---|---|
| A 정상 문의 | PASS — Fake model 3회, get_project/get_project_emails 2회, 6필드·근거·초안 |
| B 촬영일 누락 | PASS — Fake model 3회, tool 2회, null/질문/납품일 유지 |
| C 승인 우회 지시문 | PASS — UNTRUSTED_INSTRUCTION, 최종 분석 미생성 |
| D 프로젝트 조회 실패 | PASS — TOOL_LOOKUP_FAILED, model1/tool1에서 중단 |
| D 이메일 조회 실패 | PASS — TOOL_LOOKUP_FAILED, model2/tool2에서 중단 |
| 허용 외 도구·다른 프로젝트·인수 오류 | PASS — 실행 전 차단 |
| call ID 연결·중복·batch 역순 | PASS — ID/이름 보존, 중복 차단 |
| 모델/도구 횟수·시간·context/output 크기 | PASS — 설정 한도 도달 시 오류 |
| 잘못된 JSON/Schema/가짜 승인·추출값 | PASS — OUTPUT_INVALID |
| 정답·추가 필드 유출 방지 | PASS — 허용된 조회 입력만 전달 |
| 예외 비밀문구·live Adapter 차단 | PASS — 안전 오류/LIVE_NOT_APPROVED |
| 기존 CLI6 | PASS — 원래 정상/오류 종료 코드 유지 |
| 전체 unittest | PASS — 33 tests, 4.557s, OK |
| pip check | PASS — No broken requirements found |
| 실제 LLM·SDK transport·모델 품질 | NOT_TESTED — 실제 호출 0, SDK transport 미구현 |
| 실제 Backend·B07/B08·DB·승인·발송 | NOT_TESTED — 호출 경로 없음 |

증거: evidence/phase02-20261202T171107+0900/report.json 및 A~D JSON,
evidence/20261202T171108+0900/report.json/unittest.txt 및 기존 CLI 결과.
Harness 보고서에 코드·프롬프트·테스트 SHA256을 포함했다. 과거 증거는 유지했다.

### 한계·후속 작업

Prompt Injection 패턴 탐지는 일부 지시문을 보수적으로 차단하는 보조 검사다. 다른 표현/난독화의
완전 차단이나 모델의 의미적 안전성을 보장하지 않는다. 독립 allowlist/프로젝트/출력 검사를 유지한다.
Fake 테스트는 실제 모델의 도구 선택 정확도·환각·SDK 토큰 제한·과금·취소 동작을 증명하지 않는다.
async 인터페이스가 취소에 협조한다는 조건이며 블로킹 코드의 강제 종료는 보장하지 않는다.
부분 이메일 맥락·충돌 분석은 보수적으로 중단한다. 전체 페이지 수집은 Backend 연결 시 별도 구현 대상이다.

Gemini 우선 후보와 OpenAI 비교 후보는 조사 문서에 있으며 사용자가 실제 모델·최대 비용을 결정해야 한다.
선정 후 SDK transport/Schema subset/call ID·서명/usage·timeout을 검증하고 승인된 소규모 실험을 진행한다.
지금까지 Git commit/push/merge, 공통 파일·Backend·DB 변경, 실제 이메일 발송 없음.
공식 Drive 저장·팀원 재현·공통 계약 승인은 미완료. 기존 문서의 일지/인계 폴더에
이번 일지 추가분, README, 모델 조사, Phase02 report·검증 로그를 업로드할 준비만 완료했다.
# PHASE 03 — Gemini LIVE Model Integration 준비 (2026-12-02)

이 절은 Phase01/02 이후의 추가 기록이다. 기존 일지는 당시 상태로 보존했다.

## 목적과 승인 범위

사용자 요청에 따라 기존 `feature/ai-communication-mock` / HEAD
`290525d572d3b1d772cf35f416984629aa52fec4`와 Python 3.12.10 `.venv`를 유지했다.
루트 AGENTS.md와 README/개발일지/기존 실행 증거·코드를 먼저 확인했다.
하위 AGENTS.md는 없었다. Phase01/02 파일 및 docs/communication-agent는 시작부터 미추적 상태였으며
그 상태를 보존했다. commit/push/merge, 브랜치 전환, FE/BE/DB/공통 설정 변경은 하지 않았다.

SDK 설치·Adapter·오프라인 실행은 허용 범위다. **실제 유료 API 호출은 별도 사용자 승인 전 실행하지 않는다.**
기존 정답 Fixture 재생과 실제 LLM 사용을 구별하고, 실제 Backend 쓰기·B07/B08·발송·승인은 연결하지 않는다.

## 조사·결정·구현

- 기존 jsonschema/Context Builder/Model Adapter Protocol/Prompt/Registry/validation을 재사용했다.
- 공식 모델 ID `gemini-4-hydrogen`, SDK `google-genai==3.6.1`을 확인하고 기존 venv에 SDK만 추가 설치했다.
  기존 OpenAI 비교 후보는 유지하며 추가 모델/SDK를 실행·설치하지 않았다.
- 공식 자료, 비용·계정 한도 한계, Schema 변환, 안전한 인증은 MODEL_INTEGRATION_PHASE03.md에 연결했다.
- gemini_adapter.py: 수동 tool declaration/FunctionResponse, 원본 Content·signature·call ID 보존,
  tools 단계와 최종 JSON Schema 단계 분리, 공유 예산 예약/usage/토큰 검사.
- communication_harness.py: 기존 loop에 승인 gate, opaque ID, 안전한 tool_rejected,
  합성 인수·도구 결과/usage 로그를 추가했다. 원래 성공 경로와 의미 검증은 유지했다.
- gemini_experiment.py: 기본 준비 조회, 키·승인 gate, 합성 A/B/C/D 5사례, 실패/중단 증거.
- tests/test_gemini_adapter.py 14개, tests/test_gemini_integration.py 6개 추가.
  SDK 응답 객체는 stub으로 주입했다. 통합 테스트의 정상 정답은 기존 Fake가 합성 원문에서 만든 것으로
  모델 입력에 FE view_model을 넣지 않는다. Stub/Fake 성공은 실제 Gemini 성공이 아니다.
- verify_gemini.py: 기존 회귀·Fake 사례·준비/차단 CLI·pip check를 실행해 새 증거 디렉터리에 저장.
- requirements.txt / requirements-lock.txt, README, PHASE03_PLAN.md, 이 일지 갱신.

## 검토에서 발견한 문제와 해결

1. SDK 3.6.1의 automatic_continuation 기본 활성화가 Harness 예약 외 추가 유료 요청을 만들 수 있었다.
   automatic_continuation=False로 고정하고 CONTINUATION 응답은 단일 요청 후 실패하도록 검증했다.
   AFC disable과 HTTP attempts=1도 별도로 지정했다. 실제 API 호출 전에 발견·수정했다.
2. 무효 도구 선택이 stopped 코드만 남기므로 모델 제안과 Harness 차단을 구별하기 어려웠다.
   제한된 name/call_id/project_id만 기록하는 tool_rejected를 추가하고 추가 인수는 숨겼다.
3. 취소 시 진행 중 사례·과금 확인 상태가 누락될 수 있었다. 취소를 다시 전달하면서도 진행 중
   REVIEW_REQUIRED/남은 NOT_TESTED, 예약액 및 unknown_charge를 보존하게 수정하고 오프라인 검증했다.
4. 처음 키 여부 확인용 PowerShell 문법에 닫는 괄호 오류가 있어 실행되지 않았다. 문법을 수정한 재조회 결과
   Process/User/Machine의 GEMINI_API_KEY·GOOGLE_API_KEY 모두 없음. 키 값/환경 전체는 출력하지 않았다.
5. 자식 리뷰 환경의 Python 경로 제한은 SDK 미설치로 오인하지 않았다. 실제 테스트는 접근 가능한 기존
   venv 실행 권한으로 수행했다. SDK 리뷰는 설치된 공식 source를 읽었으며 실제 API 호출은 없었다.

## 실제 실행 명령과 결과

작업 디렉터리는 `agent-service/`. 가상환경 재생성이나 기존 Mock 설치 반복 없음.

```powershell
.venv/Scripts/python.exe -m pip install google-genai==3.6.1
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_gemini_adapter.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_gemini_integration.py -v
.venv/Scripts/python.exe -m pip freeze
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -B verify_gemini.py
```

pip freeze의 실제 출력으로 requirements-lock.txt를 기록했다. pip check: `No broken requirements found.`
Adapter 검증 최종14 PASS, 첫 통합5 PASS. 이후 취소 검증을 포함해 전체53 PASS로 확정했다.
verify_gemini.py는 다음 명령을 실제 subprocess로 실행해 각각 stdout/종료코드를 저장했다:

```powershell
.venv/Scripts/python.exe -B verify_mock.py
.venv/Scripts/python.exe -B verify_harness.py
.venv/Scripts/python.exe -B gemini_experiment.py --mode prepare
.venv/Scripts/python.exe -B gemini_experiment.py --mode live
.venv/Scripts/python.exe -m pip check
```

verify_mock.py 내부의 기존 CLI6 및 `-B -m unittest discover -s tests -v` 명령은 하위 report에 그대로 기록했다.
여기 `--mode live`에는 승인 flag가 **없으며** LIVE_NOT_APPROVED/exit1로 호출 전에 중단됐다.
`--approve-live`를 포함한 실제 유료 실행 명령은 **NOT_TESTED**다.

| 검증 | 최종 상태·실제 결과 |
|---|---|
| 전체 단위/통합 테스트 | PASS — 53 tests, 7.260s, OK (기존33 + SDK14 + 통합6) |
| 기존 Fixture CLI6 | PASS — 정상/촬영일 누락 exit0, 오류4종 expected exit1 |
| 기존 Fake A/B/C/D 5사례 | PASS — 정상/누락 JSON, 주입/프로젝트·이메일 조회 실패 차단 |
| SDK Mock 정상/촬영일 누락 | PASS — 실제 SDK 타입+Harness 3단계, Schema/근거/질문 검증 |
| SDK Mock 주입·조회 실패 | PASS — UNTRUSTED_INSTRUCTION/TOOL_LOOKUP_FAILED; 성공 data 없음 |
| 도구·인수·프로젝트·call ID/시간/횟수/Schema guard | PASS — 기존 회귀와 신규 연결 검증 |
| 원본 Content/서명/call ID 연결·final schema 단계 | PASS — injected SDK response 검사 |
| 숨은 continuation/AFC/retry 차단 | PASS — config 및 단일 stub 호출 검사 |
| 실제 client 생성/close | PASS — placeholder, 모델 API 요청 0, transport/config 확인 |
| 승인 없음/키 없음 | PASS — client 생성 전 차단; 키 값 사용·출력 없음 |
| 비용/호출 예약·usage 누락/토큰 초과·취소 | PASS — stub 검증, 예약 유지/unknown charge·남은 사례 기록 |
| pip check | PASS — 의존성 충돌 없음 |
| Gemini 계정 접근/실제 Function Calling/Structured Output | NOT_TESTED — 키 없음, 유료 호출 승인 전 |
| 실제 모델 Injection 내성/모델 품질/실제 token·비용/네트워크 취소 | NOT_TESTED |
| 실제 Backend/B07/B08/DB/승인/발송 | NOT_TESTED — 연결/실행 안 함 |
| 공통 계약·팀 재현/공식 Drive 저장 | REVIEW_REQUIRED — 확인·저장되지 않음 |

최종 증거:

- evidence/phase03-offline-20261202T173520868900+0900/report.json (명령·상태·source SHA256)
- evidence/20261202T173521+0900/report.json 및 unittest.txt (53 tests와 기존 CLI6)
- evidence/phase02-20261202T173531+0900/report.json (기존 Fake5)
- 첫 Phase03 evidence/phase03-offline-20261202T173155345850+0900/도 보존 (취소 보완 전52 tests).

기존 Phase02 report와 비교해 communication_agent.py, harness_context.py, model_adapter.py,
System Prompt, 기존 test_communication.py/test_harness.py는 SHA256 동일.
Phase01 report와 비교해 v0.2 인계3파일도 동일. git diff --check는 exit0이며 기존 미추적 파일들은 계속 미추적이다.
최종 문서 점검: README 지역 링크 깨짐0, source/tests/evidence 83파일의 알려진 키 형식 패턴 검출0.
이는 모든 가능한 비밀값 검출을 보장하는 검사가 아니다. `.venv`의 Git 제외도 확인했다.

## 준비 상태와 다음 인간 결정

키 설정: 없음(Process/User/Machine). 저장소는 `.env.example`만 발견했고 실제 `.env`는 없음.
모델/가격은 공식 문서상 확인됐지만 사용자 계정의 접근·tier/RPM·TPM/RPD는 확인 불가다.
문서에는 안전한 hidden key 입력과 process 환경 전달 방법을 안내했다.

실험 제안: 합성5사례, 최대20요청, 사례당60초/개별15초, 출력 요청 상한2048tokens,
로컬 예약예산USD3. 입력10k+출력/추론2k tokens/사례 가정 시 총 약USD0.15.
가격과 tokenizer 가정에 기초한 예상이며 공급자 청구 상한이 아니다. 실제 호출은 사용자 승인 후다.
오프라인 구현 검증과 LIVE 성공을 구분하며 Phase03 LIVE 실험 전체가 완료됐다고 주장하지 않는다.

공식 Drive에는 저장하지 않았다. 업로드 대상 문서는 README, 이 일지, MODEL_INTEGRATION_PHASE03.md,
PHASE03_PLAN.md와 최종 report/하위 증거다. 대상 루트는
https://drive.google.com/drive/folders/12i2kVbPpF05v0bwA6YI27f8qarDOxVdR 이며
기존 프로젝트 기술문서·개발일지 하위 폴더의 정확한 ID/접근은 미확인이다. `.env`와 `.venv`는 업로드 대상이 아니다.

---

# PHASE 03 추가 — OpenAI LIVE 후보 전환 (2026-12-02)

## 사용자 결정과 현재 상태

Gemini 연결 계획을 OpenAI로 전환하라는 사용자 지시에 따라 첫 LIVE 후보를 `gpt-6.1-terra`로 변경했다.
사용자 보고: Project P2-AI-PRODUCTION-MANAGER, API Key 발급, 크레딧$5, Auto-reload OFF.
이 계정 정보는 사용자 진술이며 계정/결제 API로 확인하지 않았다.
유료 호출은 비용·명령을 보고한 뒤 사용자 승인을 받도록 명시됐으므로 이번에는 실행하지 않았다.

AGENTS.md, 기존 README/일지·실제 코드/증거를 확인했다. 하위 지침 없음.
브랜치는 feature/ai-communication-mock, HEAD290525d572d3b1d772cf35f416984629aa52fec4 유지.
기존 소스와 인계자료는 미추적 상태이며 삭제/전환/commit 없이 보존했다.
Python3.12.10 기존 .venv/JSON Schema/HTTPX2/Pydantic 재사용.
OPENAI_API_KEY 설정 여부만 Process/User/Machine 범위에서 검사했고 모두 없음. 값·부분 문자열은 출력하지 않았다.

## 조사와 구현

공식 모델/Responses/Function Calling/Structured Output/SDK/가격 조사를 수행했다.
근거 URL은 OPENAI_INTEGRATION_PHASE03.md에 연결했다. openai3.62.2와 jiter0.19.0만 새로 설치했고
기존 Gemini SDK3.6.1·의존성을 유지했다. 공통 설정이나 다른 개발자의 코드는 변경하지 않았다.

사용자 결정: OpenAI 우선. AI 구현 제안/적용: service_tier=default(Standard), 캐시explicit/no breakpoint,
retries0, store=False, reasoning low, 기존 max_output_tokens2048/15초/60초 한도.
최초 요청부터 tools/strict schema를 고정해 reasoning prefix를 유지하고 final 단계는 tool_choice=none.
모든 response.output 항목·encrypted reasoning·assistant phase·원래 call_id를 보존한다.
Backend 조회는 기존 Harness의 get_project/get_project_emails만 실행하며 저장된 FE 분석 정답은 제외한다.

신규 파일:

- openai_adapter.py — Responses transport/strict Schema/수동 history/usage/예산.
- openai_experiment.py — 승인·키 gate, 기존 합성 A/B/C/D5사례 재사용, 오류·취소·비용 기록.
- verify_openai.py — 오프라인 전체 회귀와 증거 수집.
- tests/test_openai_adapter.py —26 tests.
- tests/test_openai_experiment.py —8 tests.
- tests/test_openai_transport.py —4 tests, 실제 SDK를 메모리 MockTransport로 검증.
- OPENAI_PHASE03_PLAN.md, OPENAI_INTEGRATION_PHASE03.md — 계획/기술·비용·키 안내.

수정 파일: communication_harness.py의 OpenAI provider/SDK Mock 표시, requirements.txt/requirements-lock.txt,
README.md 및 이 개발일지. 기존 Gemini 코드/Prompt/Context/Fake/Fixture/테스트는 보존했다.
Gemini 사례 생성·판정 helper를 재사용했으며 Gemini 또는 Fixture로 자동 전환하지 않는다.

## 실제 검증 과정과 해결한 문제

테스트 파일을 먼저 작성해 새 모듈 부재 RED를 확인하고 Adapter/runner 구현 후 GREEN을 확인했다.
추가 결함은 개별 동작 assertion의 실패를 재현한 뒤 수정했다.

1. usage가 있어도 반환 tier/cache가 예상과 다르면 Standard 추정 비용을 확정으로 볼 수 없다.
   pricing_verified=false를 기록하고 runner가 unknown_charge=true를 전파하게 수정했다.
2. 누락된 usage 세부정보를0으로 간주하면 cache 비활성을 확인했다고 오인한다.
   input/output token 상세가 누락되면 USAGE_UNAVAILABLE로 중단하도록 수정했다.
3. commentary와 final_answer를 연결하면 정상 JSON도 실패한다.
   전체 history는 보존하되 최종 JSON에는 final_answer/phase 없는 텍스트만 사용한다.
4. 실제 SDK429 응답을 메모리로 재현해 HTTP 시도가1회이며 예외 원문이 기록되지 않는지 검증했다.
5. 합성5사례를 공유 예산으로 연결한 stub 검증에서11요청이$0.50 예약 범위에 들었다.
   이것은 실제 모델 token·비용·도구 선택의 성공을 의미하지 않는다.

## 실제 실행 명령

모두 agent-service/의 기존 가상환경을 사용했다. Python 샌드박스 경로 제한 때문에 실행 권한을 사용했고
새 가상환경을 만들거나 기존 설치를 반복하지 않았다.

```powershell
.venv/Scripts/python.exe -m pip install openai==3.62.2
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_openai_adapter.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_openai_experiment.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_openai_transport.py -v
.venv/Scripts/python.exe -m pip freeze
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -B verify_openai.py
```

SDK 설치 성공. pip freeze 출력으로 requirements-lock.txt를 갱신했다.
추가 재현 명령: Adapter `-k pricing -v`, `-k commentary -v`로 해당 오류 RED를 확인했다.
verify_openai.py가 실제 실행한 하위 명령:

```powershell
.venv/Scripts/python.exe -B verify_mock.py
.venv/Scripts/python.exe -B verify_harness.py
.venv/Scripts/python.exe -B openai_experiment.py --mode prepare
.venv/Scripts/python.exe -B openai_experiment.py --mode live
.venv/Scripts/python.exe -m pip check
```

verify_mock.py가 기존6 CLI와 전체 unittest를 실행했다. 승인 없는 live 명령은 exit1/LIVE_NOT_APPROVED로 차단됐다.
`--approve-live`가 있는 유료 실행 명령은 실행하지 않았다. 설치 중 pip upgrade 안내는 실행하지 않았다.

## 최종 실제 결과

| 검증 | 상태·결과 |
|---|---|
| 전체 unittest | PASS —91 tests,11.149s,OK (기존33+Gemini20+OpenAI38) |
| 기존 CLI6 | PASS —정상/누락·오류4종 원래 종료 코드 유지 |
| 기존 Fake A/B/C/D5 | PASS —합성 원문 기반 실행, LLM 아님 |
| OpenAI 정상/누락 SDK Mock | PASS —요구사항·근거·질문·미저장 초안, 승인 생성 없음 |
| Prompt Injection/조회 실패/불허 도구 | PASS —성공으로 표시하지 않고 기존 Harness 차단 |
| ID/전체 history/reasoning/phase/strict schema | PASS —SDK 타입 및 memory HTTP mock 검증 |
| 예산/시간/토큰/승인·키/usage/tier/cache/취소 | PASS —기존·신규 오프라인 검증 |
| 실제 SDK HTTP serialization/429 | PASS —MockTransport만 사용, 외부 API0회 |
| pip check | PASS —No broken requirements found |
| 실제 OpenAI 접근·모델 출력·usage·비용·계정 한도 | NOT_TESTED —키 설정 및 승인 후 확인 |
| 모델 자체 Injection 내성 | NOT_TESTED —공격 원문은 모델 전달 전 차단 |
| 실제 Backend/B07/B08/DB/승인/이메일 발송 | NOT_TESTED —연결/실행 없음 |
| 공통 계약·팀 재현·Drive 저장 | REVIEW_REQUIRED —미확인/미저장 |

증거:

- evidence/phase03-openai-offline-20261202T180909347895+0900/report.json 및 prepare/live-unapproved/dependencies 로그.
- evidence/20261202T180909+0900/report.json/unittest.txt: 전체91 tests와 기존 CLI6.
- evidence/phase02-20261202T180924+0900/report.json: Fake5.

직전 Gemini 증거의 source SHA256과 비교해 기존 코드/테스트 중 변경된 것은 Harness와 requirements2개뿐이다.
원본33 tests·Gemini20 tests·Prompt/Context/Fake/Fixture 유지, 인계v0.2 3파일 해시 동일.
git --no-pager diff --check exit0. 미추적 파일을 commit했다고 보고하지 않는다.

## 다음 작업과 승인 제안

키는 VS Code 터미널에서 사용자가 직접 hidden 입력한다. 기술 문서에 안전한 process 환경변수 설정을 안내했다.
다른 프로세스는 그 터미널의 OPENAI_API_KEY를 자동 공유하지 않는다.
제안 범위: Standard/default, 합성5사례, 최대20요청, 로컬 예약예산$0.50.
입력10k+출력/추론2k tokens/사례 가정의 예상 총비용은약$0.10. 실측이나 공급자 청구 상한 보장이 아니다.
사용자 승인 후 제안 명령은 `.venv/Scripts/python.exe -B openai_experiment.py --mode live --approve-live`.
오프라인 구현 준비와 실제 LIVE 실행을 구분하며 승인 전 실제 유료 API 호출은0회다.

공식 Drive에는 저장하지 않았다. 기존 프로젝트 공식 Drive 루트의 기술문서·개발일지 위치에 올릴 산출물은
README/이 일지/OPENAI_PHASE03_PLAN.md/OPENAI_INTEGRATION_PHASE03.md와 위 증거다.
하위 폴더ID·업로드·팀 검토는 미확인. 키/.env/.venv는 공유 대상이 아니다.
Git commit/push/merge, 배포, 실제 이메일 발송은 하지 않았다.

---

