# Frontend 단일 인계 — 실제 Reader Preflight와 업무 연결 경계

2026-12-08 · TEAM HOPE · 전달 대상 강신영 / Integration 김형석 / Backend 이진욱.

이 문서는 기존 V2.7 인계 파일을 V2.9 현재 소스·증거로 갱신한 단일 전달자료다. **8010은 실제 Backend B04를 읽는 서비스이며, 제작계획 생성·견적·검증·승인을 실행하는 전체 업무 서비스가 아니다.** Frontend 패치는 검토용으로만 준비했고 적용하지 않았다. 이 인계 작성에서는 제품 코드·패키지·서비스·업무 데이터·Git을 변경하거나 기존 QA를 재실행하지 않았다.

## 1. 지금 연결할 수 있는 범위

| 영역 | 확인된 범위 | 제한 |
|---|---|---|
| Agent Service 8010 | `integration.service_business_preflight:from_env`, business mode, 실제 B04 GET | PRJ-001 전용 Reader Preflight. 새 G01 key마다 최신 Project를 읽음 |
| G01/G02/result | 실제 HTTP 상태 202/200/200 확인 | 영속 Backend Run/Event 아님. PROCESS_LOCAL_ONLY |
| 인증 | 별도 Client Bearer, Project scope, 비밀값 없는 오류 | 실제 사용자별 로그인/세션이 아니라 local-preflight-client 하나 |
| Backend 8000 | 기존 승인 서버, Reader B04 | Agent가 B29/Review/B20을 대신하지 않음 |
| Frontend 5173 | 기존 UI와 검토용 Proxy/Client 패치 | 패치 미적용. 설치된 Vite 미확보. 브라우저 E2E NOT_TESTED |
| 실제 계획 | V2.9 PlanSave HTTP201, 반환 Version/Hash 재조회 일치 | 아래 실제 계획 증거를 별도 Backend 문서 조회로 연결해야 함. Preflight result에는 계획이 자동 표시되지 않음 |

V2.8 [실제 HTTP 증거](../../../../../17_SYSTEM_QA_TEST_CASES/evidence/v28-http-20261208T013936Z/results.json)는 9개 경계 관측 성공을 기록한다. 기존 Test ID INT-T27/SQA-018은 남은 범위가 있어 둘 다 REVIEW_REQUIRED이며, 이를 전체 테스트 9 PASS 또는 두 ID PASS로 바꾸지 않는다. [서비스 시작 기록](../v28-business/agent-start-receipt.json)의 PID11764·server_left_running=true는 해당 시작 시점 기록이다. 현재 프로세스 생존을 새로 검증했다는 뜻이 아니다.

## 2. 실행 파일·설정·의존성

| 파일 | 책임 |
|---|---|
| `agent-service/integration/service_business_preflight.py` | 고정 B04 GET grant, 별도 인증, fresh revision, 미승인 정지, scope header |
| `agent-service/integration/service.py` | G01/G02/G03/result, owner scope, process-local key/run 관리 |
| `agent-service/integration/backend.py` | 승인 URL/Project/operation 검증 및 Backend response schema 검증 |
| `agent-service/integration/business.py` | 이미 저장·검토된 candidate의 B14/B17/B18 경계. 현재 8010에 연결되지 않음 |
| `agent-service/integration/requirements-preflight.txt` | 기존 Common Runtime lock에서 복사한 고정 의존성. 설치 실행 기록이 아님 |
| `agent-service/integration/.env.example` | 비밀값 없는 이름 설명. 앱이 자동 로드하지 않음 |

현재 Adapter는 repository `docs/openapi-v0.14-candidate.json`을 고정 참조한다. 실제 Backend는 V0.15이며 이번 실제 확인은 **B04 Reader 경계 호환성**이다. 이를 모든 V0.15 업무 API 호환성으로 확대하지 않는다. 게시 후보에는 tracked OpenAPI 외에도 `docs/communication-agent/P2_AI_Communication_Agent_FE_Mock_김형석_20261202_v0.2.json`, `agent-service/estimator/references/rates-source.csv` 등의 실제 import/원본 의존성이 필요하다. 정확한108경로 manifest에 모두 포함했으며 git check-ignore 대조에서 force-stage 필요 경로는 없었다. 공유 Schema나 원본 값을 변경하는 작업은 아니다. 구 Communication backend_adapter의 선택적 test_write_policy 모드는 별도 미포함 의존성이 있어 지원 범위에서 제외한다.
필수 프로세스 ENV:

| 이름 | Agent 8010 | Frontend Vite 5173 |
|---|---|---|
| `P2_READ_TOKEN` | 승인된 Backend Reader 값, 안전한 주입 | Agent Proxy에는 불필요. 이 인계의 Vite 실행에는 전달하지 않음 |
| `P2_AGENT_SERVICE_CLIENT_TOKEN` | 별도 생성한 `[A-Za-z0-9_-]` 32~256자 | 8010과 같은 값, Vite 서버 프로세스에만 |
| `P2_PREFLIGHT_APPROVAL_REFERENCE` | `USER_MASTER_V2.8_READONLY_PREFLIGHT` | 불필요 |
| `P2_ENABLE_AGENT_PREFLIGHT` | 불필요 | 패치 적용 후 `1` |

Reader 토큰과 Client 토큰은 달라야 한다. 이 Factory의 Backend origin은 `http://127.0.0.1:8000` 고정이다. `BACKEND_API_URL`이나 `P2_AGENT_TOKEN`으로 변경·확장되지 않는다. Operator/Approver/DB/LLM 토큰은 전달하지 않는다. 실제 값을 `.env.example`, 문서, 로그, Git 또는 `VITE_*`에 넣지 않는다.

## 3. 장기 실행 명령 — 담당자 환경에서 재현

현재 작업본은 설치된 Common Runtime을 재사용한다. 다른 PC는 CPython3.12와 고정 requirements를 담당자가 준비한 뒤 `$CommonPython`을 그 환경으로 지정한다. 아래 명령은 개발 서버를 foreground로 계속 실행하며 1회 QA runner가 아니다. 기존 8010 listener가 있으면 중복 시작하지 않는다. 실행 중인 프로세스를 이 명령으로 종료·교체하지 않는다.

```powershell
# Integration 저장소 루트에서 실행. 사용자별 절대 경로를 코드에 넣지 않는다.
$IntegrationRoot = (Resolve-Path '.').Path
$CommonPython = Join-Path (Split-Path $IntegrationRoot -Parent) '12_COMMON_RUNTIME_ENVIRONMENT/.venv-integration/Scripts/python.exe'
Set-Location (Join-Path $IntegrationRoot 'agent-service')
# 승인된 launcher/secret channel이 위 필수 ENV를 이미 안전하게 주입한 상태
& $CommonPython -B -m uvicorn integration.service_business_preflight:from_env --factory --host 127.0.0.1 --port 8010 --no-access-log
```

진단용 무인증 `GET http://127.0.0.1:8010/health`는 HTTP200, `data.mode=business`, `data.durability=PROCESS_LOCAL_ONLY` 및 `X-P2-Execution-Scope: PRJ-001-B04-READONLY-PREFLIGHT`를 확인한다. Health200만으로 Backend 연결·전체 업무 성공을 주장하지 않는다. 실제 Backend 읽기는 인증된 G01에서 발생한다.

### 8010과 Vite에 같은 Client 토큰을 주입하는 재기동 절차

기존 시작 스크립트는 Client 토큰을 파일에 저장하지 않았고 launcher 메모리에만 두었다. 따라서 **현재 실행 토큰을 문서에서 복원해 Vite에 입력할 수 없다.** 로그·프로세스 메모리에서 비밀값을 추출하지 않는다. 담당자가 기존 서비스 종료/새 토큰 교체를 조율한 뒤 두 프로세스를 같은 launcher에서 시작하거나, 승인된 secret channel로 같은 값을 각각 주입한다. 토큰 변경·재시작 시 이전 run/key는 메모리에서 사라지므로 조회 기록을 보존한다. 아래는 패치 검토·적용과 Frontend 의존성 준비 후 실행할 paired-launch 예시이며 이번 인계에서 실행하지 않았다.

```powershell
# Integration 루트; 기존 8010/5173을 종료하지 않으며 점유 시 중단한다.
$IntegrationRoot = (Resolve-Path '.').Path
$CommonPython = Join-Path (Split-Path $IntegrationRoot -Parent) '12_COMMON_RUNTIME_ENVIRONMENT/.venv-integration/Scripts/python.exe'
$ViteScript = Join-Path $IntegrationRoot 'frontend/node_modules/vite/bin/vite.js'
if (!(Test-Path -LiteralPath $CommonPython) -or !(Test-Path -LiteralPath $ViteScript)) { throw 'Approved existing runtimes are required; no install is performed.' }
foreach ($port in @(8010,5173)) {
    if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) { throw "Port $port already occupied; coordinate owner restart first." }
}
$readerInput = Read-Host 'Backend Reader token' -AsSecureString
$randomBytes = New-Object byte[] 32
$random = [Security.Cryptography.RandomNumberGenerator]::Create()
$random.GetBytes($randomBytes)
$clientCredential = ([BitConverter]::ToString($randomBytes)).Replace('-','').ToLowerInvariant()
$random.Dispose()
function New-LocalProcessInfo([string]$program, [string]$arguments, [string]$directory) {
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $program
    $info.Arguments = $arguments
    $info.WorkingDirectory = $directory
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.EnvironmentVariables.Clear()
    foreach ($name in @('SYSTEMROOT','WINDIR','SYSTEMDRIVE','PATH','TEMP','TMP','COMSPEC','PATHEXT')) {
        $value = [Environment]::GetEnvironmentVariable($name)
        if ($null -ne $value) { $info.EnvironmentVariables[$name] = $value }
    }
    return $info
}
try {
    $agentInfo = New-LocalProcessInfo $CommonPython '-B -m uvicorn integration.service_business_preflight:from_env --factory --host 127.0.0.1 --port 8010 --no-access-log' (Join-Path $IntegrationRoot 'agent-service')
    $agentInfo.EnvironmentVariables['P2_READ_TOKEN'] = [Net.NetworkCredential]::new('', $readerInput).Password
    $agentInfo.EnvironmentVariables['P2_AGENT_SERVICE_CLIENT_TOKEN'] = $clientCredential
    $agentInfo.EnvironmentVariables['P2_PREFLIGHT_APPROVAL_REFERENCE'] = 'USER_MASTER_V2.8_READONLY_PREFLIGHT'
    $agentProcess = [Diagnostics.Process]::Start($agentInfo)
    # Frontend inherits only local client auth, not Reader/Agent/Operator/Approver.
    $viteInfo = New-LocalProcessInfo (Get-Command node.exe).Source ('"' + $ViteScript + '" --host 127.0.0.1 --port 5173 --strictPort') (Join-Path $IntegrationRoot 'frontend')
    $viteInfo.EnvironmentVariables['P2_ENABLE_AGENT_PREFLIGHT'] = '1'
    $viteInfo.EnvironmentVariables['P2_AGENT_SERVICE_CLIENT_TOKEN'] = $clientCredential
    $viteProcess = [Diagnostics.Process]::Start($viteInfo)
    [pscustomobject]@{AgentPid=$agentProcess.Id; FrontendPid=$viteProcess.Id; Scope='Reader preflight only'}
} finally {
    $readerInput.Dispose()
    if ($agentInfo) { $agentInfo.EnvironmentVariables.Clear() }
    if ($viteInfo) { $viteInfo.EnvironmentVariables.Clear() }
    $clientCredential = $null
    [Array]::Clear($randomBytes,0,$randomBytes.Length)
}
```

이 예시는 PID만 출력하며 token 값을 출력하지 않는다. 시작 후 각 process exit/health와 실제 연결은 별도 확인해야 한다. Vite 실패를 전체 성공으로 처리하거나 다른 PID를 강제 종료하지 않는다. Backend8000은 기존 담당자가 실행·관리한다. 이 launcher는 Backend를 재시작하지 않는다. 서비스 감독·자동 재시작·배포 서비스 등록은 구현하지 않았다.

## 4. 실제 G01/G02/G03/result 계약

모든 Agent 경로는 별도 `Authorization: Bearer <process-only client token>`을 요구한다. 직접 API Client는 이를 보내고, 브라우저는 패치의 same-origin Vite Proxy가 주입하므로 토큰을 받지 않는다. Health만 예외다. 모든 응답은 `Cache-Control: no-store`, JSON 및 scope header를 가진다.

| API | 요청 | 실제 응답/해석 |
|---|---|---|
| G01 `POST /agent/v1/runs` | Idempotency-Key 1개 + 정확히 project_id/workflow/mode/expected_project_revision 네 필드 | HTTP202, data.run_id/status=queued/poll_path. 내부 실행은 현재 요청 안에서 완료될 수 있으므로 queued를 background worker 증거로 읽지 않음 |
| G02 `GET /agent/v1/runs/{run_id}` | 인증 및 기존 run_id | HTTP200. status=failed, stage=human_review_boundary. `WORKFLOW_REVIEW_REQUIRED` 또는 OUTCOME_UNKNOWN이면 `EXECUTION_INTERRUPTED`. 업무 상태는 result 참조 |
| G03 `POST /agent/v1/runs/{run_id}/retry` | 기존 run_id/권한 확인 | HTTP409 `HUMAN_REVIEW_REQUIRED`. 승인·재개 기능 아님. 준비된 Vite Proxy는 이 경로를 아예 허용하지 않음 |
| result `GET /agent/v1/runs/{run_id}/result` | 인증 및 기존 run_id | state/workspace/blocking_reasons/durability. 실제 scope는 Reader preflight이며 계획/견적 실행결과가 아님 |

G01 body 형식(Revision3은 V2.9 저장 증거 값이며 전송 직전 최신 B04로 확인):

```json
{"project_id":"PRJ-001","workflow":"intake","mode":"live","expected_project_revision":3}
```

`workflow`는 intake만, live는 현재 factory가 실제 Backend GET을 한다는 의미다. Input에 Option/Approval/OperatorToken 등의 필드를 추가하면422다. 필드 중복 JSON·잘못된 key·과도한 body는 거부한다. 같은 owner+같은 key+같은 body는 기존 run 응답을 반환하며 최신 B04를 다시 읽지 않는다. 새 의도적 조회는 새 key로 수행하지만 결과불명 요청을 자동 재시도하기 위해 새 key를 만들지 않는다. 다른 body의 기존 key는409 IDEMPOTENCY_CONFLICT다.

### 비밀값 없는 실제 관측 예시

다음은 2026-12-08 10:39:36 KST의 실제 HTTP 증거에서 그대로 선택한 필드다. 원본 전체 HTTP body를 저장한 것처럼 표현하지 않는다. Revision1/inquiry 시점의 기록이며 현재 계획 상태의 새로운 실행결과가 아니다.

```json
{
  "run_id": "run_0ea02be77b224bf49794cac60d4bf8dd",
  "project_id": "PRJ-001",
  "requested_revision": 1,
  "state": "BLOCKED",
  "blocking_reasons": ["BACKEND_PLANNING_REQUIRED"]
}
```

같은 실제 실행의 G01=202, G02=200, result=200, missing/invalid auth=401, other project=403, extra field=422가 기록되어 있다. poll/result 경로는 위 실제 run_id로 각각 `/agent/v1/runs/run_0ea02be77b224bf49794cac60d4bf8dd`와 `/result` suffix다. 프로세스 재시작 이후에도 이 run이 남아 있다고 가정하지 않는다.

현재 소스가 반환하는 result 구조의 **계약 예시**는 아래와 같다. request_id 등 실행마다 생성되는 값은 생략했고 실제 재호출 결과로 주장하지 않는다.

```json
{
  "data": {
    "run_id": "run_0ea02be77b224bf49794cac60d4bf8dd",
    "state": "BLOCKED",
    "blocking_reasons": ["BACKEND_PLANNING_REQUIRED"],
    "durability": "PROCESS_LOCAL_ONLY",
    "workspace": {
      "schema_version": "integration-workspace-0.1",
      "human_approval": {"approved":false,"execution_enabled":false,"backend_approval_id":null},
      "state": "BLOCKED", "mode": "business",
      "document": {"project_id":null,"document_version_id":null,"target_id":null,"target_version":null,"content_hash":null},
      "selected_option_id":null,"requested_project_revision":1,"project_revision":1,
      "backend_transport":"http","blocking_reasons":["BACKEND_PLANNING_REQUIRED"]
    }
  },
  "meta":{"schema_version":"1.1"}
}
```

실제 meta에는 request_id도 존재한다. G02 `revision=1`은 RunSnapshot 필드이며 현재 Project Revision이 아니다. UI는 result의 `requested_project_revision`/`project_revision` 또는 별도 Backend Project 조회값을 쓴다.

## 5. UI 상태·차단 표시

| result 상태/코드 | 표시 | 금지 동작 |
|---|---|---|
| BLOCKED / BACKEND_PLANNING_REQUIRED | 사람의 계획 단계 전환이 필요함 | Agent가 B29 수행 |
| BLOCKED / STALE_REVISION | 최신 프로젝트를 다시 확인해야 함 | 오래된 Revision으로 자동 새 POST |
| REVIEW_REQUIRED / HUMAN_REVIEW_REQUIRED | Reader 확인 후 후속 업무 검토 필요 | 실제 Plan Review 완료 또는 승인으로 표시 |
| OUTCOME_UNKNOWN | 결과불명, 기존 run/key 보존·담당자 확인 | 성공/실패 추정, 재시작으로 자동 복구 |
| SERVICE_UNAVAILABLE 또는 일반 HOST_BLOCKED_REVIEW_REQUIRED | Backend/업무 차단, 안전한 코드 표시 | 원문 예외·토큰 표시, Mock 성공 대체 |

planning/revision3에서도 preflight는 REVIEW_REQUIRED까지만 간다. 서비스가 Option A 또는 saved plan을 반환하지 않는다고 Backend의 실제 Option/Plan을 없다고 표시하지 않는다. 별도 Backend 조회 없이 문서 ID·Hash·Review·가격을 UI에서 만들어 넣지 않는다. 문서가 null이면 **이 preflight 응답에는 문서 연결 없음**으로 표시한다. 버튼 라벨은 'Reader 연결 확인'처럼 범위를 드러내고 '제작부터 승인까지 실행'으로 표시하지 않는다.

## 6. Frontend 담당 파일과 준비된 패치

[검토용 패치](../v29/frontend-readonly-preflight-review.patch): SHA256 `316823ef835d5af4c42a950f5652336389e3ce965e76fbe03936ae368b2640d2`.

기준 `frontend/vite.config.ts` SHA256 `199facab37c8bfefd09385a262ffa78da1eab82e2ecdd988c6180ad4674af4c4`. 담당자 소스가 다르면 덮어쓰지 말고 diff를 검토한다. 이 패치는 기존 Frontend에 적용되지 않았다.

| 파일 | 변경/현재 상태 |
|---|---|
| `frontend/vite.config.ts` | serve + non-preview + P2_ENABLE_AGENT_PREFLIGHT=1일 때만 새 Proxy 활성화하는 최소 import/plugin 변경안 |
| `frontend/agentPreflightProxy.ts` | 신규 제안. loopback/same-origin, 정확한 G01/G02/result 경로·method·PRJ-001 body만 허용. upstream scope header 검사. 브라우저 Authorization 무시, 서버 Client credential 주입 |
| `frontend/src/shared/api/agentPreflightApi.ts` | 신규 제안. preparePreflight/startPreflight/readPreflightSnapshot/readPreflightResult, 같은 attempt key 유지, 응답검증·timeout·자동 retry 없음 |
| `frontend/src/features/agentLog/AgentLogPage.tsx` | 기존 UI MOCK. 위 Client 연결·loading/차단/결과불명·미승인·Revision 표시를 담당자가 적용해야 함. 이 패치에 UI 수정 없음 |
| `frontend/src/features/evidence/EvidencePanel.tsx` | 기존 합성 preview. Reference 실제 조회·Source/License 표시 미구현 |
| `frontend/src/shared/api/projectReadApi.ts` | 기존 Project Reader. 전체 목록 B03 활성화는 PRJ-001 B04 승인으로 자동 확대되지 않음 |

패치 적용 전 검사만 PASS(`git apply --check`), 신규 TS2개 구문/모듈 import만 기존 Node에서 확인했다. **TypeScript typecheck/Vite build/Proxy 행동검증/브라우저 E2E는 NOT_TESTED**다. Frontend `node_modules/vite/bin/vite.js`는 최근 확인에서 없었다. 설치하거나 설치된 척하지 않았다.

강신영 담당 다음 작업: 패치 검토·적용 → 기존 승인 실행환경 준비 → 같은 Client 토큰의 안전한 프로세스 주입 → 기존 AgentLog UI에 Client 연결 → 5173/8010/8000에서 G01/G02/result·401/403/422·timeout·scope mismatch 검증. 완료 전 기존 합성 화면의 UI MOCK 표시를 유지한다. Reference는 별도 Backend GET proxy/client로 연결하며 public price observation을 B13 운영단가 또는 B12 Evidence로 대체하지 않는다.

## 7. V2.9 실제 업무 상태와 남은 Human Gate

[내부 결정](../v29-business/internal-decision.json)에서 Option A, 촬영12월9~10일, 편집11~12일, 납품12월12일18:00 KST, producer_fee/contingency 제외 사유가 승인되었다. 이는 합성 PRJ-001 내부 시험 결정이며 실제 고객 승인 아님. EML-001은 기존 문의 맥락이고 변경 일정의 승인 근거가 아니다.

[사람 B29 기록](../v29-business/human-planning-result.json): inquiry revision2 → planning revision3, 실제 Human Operator 실행 HTTP200. [Plan Save 기록](../v29-business/plan-save-result.json): HTTP201 한 번, 재조회 일치, 기존 B08 보존, human_review_executed=false, customer_acceptance=false.

- Plan ID: `PLAN-89da2380baca4478853a96ebbb873824`
- Plan Version ID: `PLANV-6ca5c764cd96438e9c25914bc546eafb`, version1
- Content Hash: `73dd11f6443cc12554acf0a9a3bf93519b0f031a0f211d644b8fbe76685aed18`
- 해당 저장 증거의 Project: planning/revision3, `SAVED_WAITING_HUMAN_PLAN_REVIEW`
- 기존 이메일 초안: `DOC-3a8aa62ef4fe4e96a5404f715ff35bcc`, 중복 B08 생성 없음

이 상태는 저장 증거 시점이며 문서를 여는 시점의 최신 DB 상태를 대신하지 않는다. 사람이 저장된 실제 Version/Hash에 대해 Plan Review를 수행하고, Operator B29 planning→estimating Receipt를 만든 뒤 별도 승인 범위에서 `BusinessWorkflow.estimate_reviewed`가 B14/B17/B18을 수행할 수 있다. 해당 메서드를 G01 intake executor에 그대로 붙이면 의미가 달라지므로 현재는 붙이지 않았다. B18은 Backend 검증 경계이고 Native Verification 전체 live 실행과 같지 않다. B19는 현재 Adapter allowlist 밖이며 B20은 실제 사람의 별도 승인이다.

## 8. Git 게시 상태와 승인할 묶음

### 승인된 게시 대상 및 다른 PC 준비 명령

Repository: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager

Branch: `feature/ai-multi-agent-integration`. 게시 검증 후 전달되는 SHA와 아래 `git rev-parse HEAD`를 대조한다. 기존 작업이 있는 checkout에는 덮어쓰지 말고 별도의 빈 작업 디렉터리에서 진행한다.

```powershell
git clone --branch feature/ai-multi-agent-integration --single-branch https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager.git
Set-Location p2-hope-ai-production-manager
git rev-parse HEAD
# 담당자 PC에서 CPython3.12 기존 승인 환경 사용, 없으면 아래 로컬환경 준비
py -3.12 -m venv .venv-agent
& '.\.venv-agent\Scripts\python.exe' -m pip install -r '.\agent-service\integration\requirements-preflight.txt'
& '.\.venv-agent\Scripts\python.exe' -m pip check
$CommonPython = (Resolve-Path '.\.venv-agent\Scripts\python.exe').Path
Set-Location agent-service
# 안전한 채널에서 필수 process ENV 주입 후; 실제 토큰은 명령/문서에 적지 않음
& $CommonPython -B -m uvicorn integration.service_business_preflight:from_env --factory --host 127.0.0.1 --port 8010 --no-access-log
```

설치 명령은 상대 PC 재현 안내이며 이번 게시 작업에서 설치하지 않는다. 위 repo-local interpreter는 앞 절 sibling Common Runtime 경로 대신 사용할 수 있다. Backend는 별도 승인 venv와 V0.15 checkout에서 실행한다. Frontend 담당자는 기존 패치의 기준 파일을 대조한 후 저장소 루트에서 `git apply --check docs/multi-agent-integration/evidence/v29/frontend-readonly-preflight-review.patch`로 확인하고, 본인 소유 변경으로 적용한다. 이번 게시물 자체는 Frontend 제품 파일을 수정하지 않는다.

현재 root 실측: local `feature/ai-multi-agent-integration`, HEAD `31f0501d5ec910eb5283b518d8107d46458c52c9`. 대부분 Integration 소스는 untracked이므로 Clone만으로 현재 기능을 받을 수 있다고 안내하지 않는다. 원격 미게시 상태는 사용자 중앙 확인 근거이며, main `fb8a846`은 사용자 및 이전 조회 근거다. 이번 실시간 원격 재확인은 CLI 비대화 인증 불가·connector link_id 부재로 실패했다. 최신 원격 검증 성공으로 쓰지 않는다.

Root/QA가 작성하는 게시 후보 manifest: [frontend-stage-manifest.txt](../v29/frontend-stage-manifest.txt). 승인 검토는 이 명시 목록과 실제 변경 내용·비밀검사·Reference 보존·실행 의존성 포함 여부를 묶어서 한다. Stage/Commit/Push는 아직 실행 승인이 아니다.

승인 후에만 사용할 제목과 push target:

```text
feat(integration): publish reader preflight service and frontend handover
```

```powershell
# Stage는 manifest의 검토된 개별 파일만. git add . 사용 금지.
# 명시적 Stage/Commit/Push 승인 후에만:
git push origin HEAD:refs/heads/feature/ai-multi-agent-integration
```

main 병합은 별도 승인·팀 검토다. 현재 HEAD가 구버전이라는 이유로 임의 pull/merge/rebase/reset을 수행하지 않는다. 게시 완료 판단은 commit에 실제 포함된 실행 의존성, 원격 SHA 일치 및 상대 환경 재현 근거로 갱신한다. 설치·실제 DB 변경·사람 승인은 Git 게시 승인에 포함되지 않는다.

## 9. 기존 기록 보존

### Backend 담당 실행 조건 및 정상 종료

Backend 담당자가 V0.15 `fb8a846ba473ba1e15b145883145fc4e97ffeb97` checkout의 기존 승인 venv와 보호된 Backend `.env`를 준비한다. 공동 Supabase 대상과 자격증명은 Backend 프로세스에서만 관리한다. Agent/Frontend에 `.env`를 복사하지 않는다. Backend repository 루트의 공식 실행 명령은 다음과 같다.

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --env-file .env
# 별도 터미널에서 확인
Invoke-RestMethod 'http://127.0.0.1:8000/health'
Invoke-RestMethod 'http://127.0.0.1:8010/health'
```

위 python은 Backend 담당자의 기존 venv interpreter다. Agent는 별도 터미널에서 앞의 CommonPython 명령으로 실행한다. 장기실행을 종료할 때 해당 foreground 터미널에서 Ctrl+C하고 Uvicorn 정상 종료를 확인한다. 숨김 paired-launch에는 graceful stop 인터페이스를 구현하지 않았으므로 수동 운영·정상 종료가 필요하면 foreground 두 터미널 실행을 사용한다. 시험용 run_local_service_check는 확인 후 서버를 종료하므로 장기 실행에 사용하지 않는다.

Reference Catalog는 Backend 프로세스의 `P2_REFERENCE_CATALOG=1`로 활성화한다. B12를 다시 실행해야 할 경우 Backend의 공식 requirements-rag.txt와 BAAI/bge-m3 revision `5617a9f61b028005a4858fdac845db406aefb181`의 완전한 기존 캐시가 필요하다. HF_HOME 및 hub/xet 경로는 해당 PC의 승인 workspace 내부 캐시를 가리키며 offline 설정은 완전한 캐시 준비 후 사용한다. 이 인계로 새 설치·다운로드·DB 변경을 실행하지 않는다. Reader는 Bearer로 GET, Agent 쓰기 역할은 별도 승인된 실행기에만 사용하고 현재8010이나 Vite에 주입하지 않는다.

### 발표 가능 범위

| 구분 | 실제 상태 |
|---|---|
| Backend 연결 | B04 실제 조회 검증, 8010 Reader preflight |
| RAG | 실제 B12 HTTP200, POL-01/POL-02 Source·Chunk·본문 근거 검증 완료 |
| 이메일 | B08 실제 초안 저장201 및 재조회 완료, 실제 발송 없음 |
| 제작계획 | Option A 실제 저장201/Version1/Hash 대조 완료 |
| 견적·Verification | 이번 PRJ-001 흐름 미실행, 사람 Plan Review 및 B29 estimating 대기 |
| Offline Fixture/Mock | 기존 독립 검증·합성 UI 용도, 실제 업무 성공으로 표시하지 않음 |
| Live LLM | 미호출, 유료 호출 승인 없음. mode=live는 이 서비스의 실제 Backend 조회 의미 |
| Human approval | Plan Review와 최종 B20 미실행·미승인 |
| Frontend E2E | NOT_TESTED |

이 문서의 raw evidence 링크는 로컬 감사 자료다. 이번 게시108경로에는 실행 receipt나 사람 실행 스크립트를 넣지 않으므로 원격에서 일부 증거 링크는 열리지 않는다. 핵심 비밀제거 관측 및 실행 조건은 본문에 포함했고, 원본은 소유자가 별도 승인된 경로로 공유한다.

V2.7의 [업무 승인 준비 JSON](business-approval-preparation.json)과 [PR 준비](PR_PREPARATION.md)는 당시 준비 기록이다. null을 실제 요청으로 전송하지 않는다. 현재 승인된 일정/Option/실제 Plan 정보는 위 V2.9 증거가 우선한다. 기존 business.py 가격일자 점검은 확정 결함이 아니었고 제품 수정 없이 기존 집중 메서드1 PASS였다([기존 로그](business-existing-focused.txt)). 이번 인계에서 시험을 반복하거나 기존 PASS를 새 결과로 합산하지 않았다.
