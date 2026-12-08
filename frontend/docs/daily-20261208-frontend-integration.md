# 2026-12-08 Frontend 통합 검증 일지 (KST)

예비발표용 프로젝트 흐름 한 건을 검증했다. 실제 연동은 B41 연결 확인에서 중단됐다. Chrome에서는 UI MOCK으로 Dashboard에서 샘플 A 상세까지 클릭해 확인했다.

- 실행 위치 `C:\workspace\p2-hope-ai-production-manager\frontend`. Frontend `feature/frontend` / `00f6e2b45ffaeab19f2fac2b205eefdb7eacfaae`.
- `origin/main` 로컬 참조 `fb8a846ba473ba1e15b145883145fc4e97ffeb97`. Backend 별도 worktree `C:\workspace\p2-backend-local-9d59533`의 등록 상태는 detached `9d59533`. 전일 기준 `b4fa5561`과 오늘 승인 실행 기준의 일치 여부는 미확인이다. Backend와 Agent Service의 실행 SHA는 확보하지 못했다.
- 시작 시 루트 `README.md`, 12월 7일 검증 문서에 미커밋 변경이 있었고 `frontend/테스트.txt`는 미추적 상태였다. 이번 변경은 이 일지 한 건이다.

| 항목 | 기대 결과 | 실제 결과 | 판정 | 증거 |
| --- | --- | --- | --- | --- |
| PostgreSQL 수신 | 로컬 5432 LISTENING | 서비스 Running, 5432 수신 | PASS | `Get-Service '*postgres*'`, `netstat -ano` PID 7304 |
| 승인 합성 DB 연결 | Backend가 승인 프로필로 연결 | 프로필, Python, 실행 위치 확인 대기 | NOT_TESTED | DB 인증 조회 및 새 기동 미실행, 신규 시작 로그 없음 |
| B41 | 8000에서 HTTP 200 및 `ok` | 8000 리스너 없음. 연결 거부로 HTTP 응답 없음 | FAIL | `curl.exe` 종료 7 및 `HTTP 000` |
| B03 / B04 | Reader 조회 10건 및 PRJ-001 `기업 홍보영상`, `inquiry`, revision 1, 계약 없음 | B41에서 중단 | NOT_TESTED | 실제 API 응답 미수집 |
| Vite / Chrome Backend 조회 | `INTEGRATION DEMO`, 10건, PRJ-001 클릭·직접 열기·새로고침 | 기존 5173 `/projects` HTTP 200. 실제 조회 경로 미실행 | NOT_TESTED | Vite PID 12656, 중복 실행은 Vite lock으로 종료 |
| Chrome Mock 정상 흐름 | Dashboard → Projects → 샘플 A 상세, 직접 열기·새로고침 | 클릭으로 이동. 목록 4건, `브랜드 필름 — 샘플 A`, `프로젝트 상세 · UI MOCK` 확인 | PASS | 작업 대화 Chrome 캡처와 접근성 트리. `/dashboard`, `/projects`, `/projects/demo-project-a` |
| Chrome Mock 오류 | 존재하지 않는 합성 ID에 오류와 복귀 링크 표시 | `합성 프로젝트를 찾을 수 없습니다.` 및 `프로젝트 목록으로` 표시 | PASS | 작업 대화 Chrome 캡처. `/projects/demo-project-missing` |
| Agent Service와 승인 데이터 대조 | 승인된 run ID·상태·결과·오류 및 동일 사례 문서 버전·승인 상태·차단 사유 대조 | `/agent-log`, `/approvals/review`에 `UI MOCK` 표시. 승인된 사례와 실행 API 정보 미확인 | NOT_TESTED | Chrome 접근성 트리 |
| Frontend 회귀 | 테스트·lint·build 통과 | 테스트 3건 통과, lint·build 종료 0 | PASS | `npm.cmd test`, `npm.cmd run lint`, `npm.cmd run build` |

## 팀원 PC 재현

1. `git status --short --branch`, `git rev-parse HEAD`로 각 서비스 실행 위치와 SHA를 기록한다. 다른 버전은 별도 검증 폴더에서 사용한다.
2. 이진욱님이 확인한 Backend 체크아웃, Python, 합성 DB 프로필로 기동한다. `netstat -ano`에서 DB와 8000 수신을 확인한 뒤 `curl.exe --noproxy '*' -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:8000/api/v1/health`로 HTTP 200과 `ok`를 확인한다. 실패하면 시작 로그에서 비밀값을 제외한 오류를 기록한다.
3. Reader 권한으로 `GET /api/v1/projects?limit=20`와 `GET /api/v1/projects/PRJ-001`을 직접 확인한다. [Frontend 가이드](../README.md#projects-read-only-integration)에 따라 `P2_ENABLE_PROJECT_READ=1`과 `P2_READ_TOKEN`(기존 환경은 `P2_DEMO_READ_TOKEN`)을 Vite 서버 프로세스에 공급한다. 같은 조회를 Vite로 대조한 뒤 Chrome에서 Backend 조회를 선택하고 10건 및 상세 클릭·직접 열기·새로고침을 확인한다.
4. 김형석님이 확인한 Agent Service 브랜치·SHA·주소, 최신 API 문서, 승인된 합성 run ID를 받아 상태·결과·오류 필드를 확인한다. 같은 사례의 Backend 문서 버전·승인 상태·차단 사유와 화면을 비교한다. 승인 결정은 지정된 사람이 수행한다.
5. 예비발표 Mock 경로는 Frontend에서 `npm.cmd ci` 후 `npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort`로 열 수 있다. 이미 해당 프로젝트의 Vite가 실행 중이면 그 주소를 사용한다. `/dashboard`에서 사이드바 Projects와 샘플 A를 순서대로 클릭한다. 오류는 `/projects/demo-project-missing`으로 재현한다.

## 인계 및 증거 위치

- Backend 확인 요청 항목은 시연 체크아웃 경로·브랜치·SHA, Python 실행 경로, 승인 프로필 위치와 설정명이다. Agent Service 확인 요청 항목은 실행 브랜치·SHA, 주소, API 문서 링크, 승인된 합성 run ID와 문서 식별자다.
- 화면 증거는 작업 대화에 있고, 일지에는 재현 URL과 관측 문구를 기록했다. 공식 Drive 등록과 팀원 재현 검토는 미완료다.

## 공동 Supabase 재검증 · 11:15 KST

`.hope-demo-20261208`에 detached Git worktree를 만들었다. Frontend·Backend 기준 HEAD는 `fb8a846ba473ba1e15b145883145fc4e97ffeb97`이며 새 worktree의 Git 상태는 깨끗했다. 기존 Backend 가상환경에서 Python 3.12.10, `pip check`, `uvicorn`·`fastapi`·`psycopg`·`dotenv` import를 확인했다. 새 worktree 루트에서 기존 로컬 `.env`의 절대 경로를 `--env-file`로 전달하여 `backend.main:app`을 기동했다.

| 항목 | 기대 결과 | 실제 결과 | 판정 | 증거 |
| --- | --- | --- | --- | --- |
| B41 | HTTP 200, `data.status=ok`, DB 대상 `SUPABASE` | 세 조건 충족, 별도 재호출도 HTTP 200 | PASS | `127.0.0.1:8000` LISTENING PID 24304, 시작 완료, `P2 DB health check passed \| target=SUPABASE` |
| B03 직접 | Reader로 목록 10건 조회 | 기존 승인 `.env`에서 `P2_READ_TOKEN` 미확인으로 호출 생략 | NOT_TESTED | 설정 유무 확인, 응답 미수집 |
| B04 직접 | PRJ-001 `planning`, revision 3 | Reader 설정 대기 | NOT_TESTED | 응답 미수집 |
| Vite 경유 | 동일 Reader 응답 대조 | 시연 worktree의 Vite 실행 대기. 5173의 기존 Frontend 프로세스 유지 | NOT_TESTED | 기존 5173 리스너 PID 12656 |
| 브라우저 목록·상세 | Backend 조회의 목록 건수와 상태·revision을 실제 응답과 대조 | Reader 설정 대기 | NOT_TESTED | 실제 화면 증거 미수집 |
| Agent Service | 실행 버전과 G01·G02·G03 계약으로 검증 | 최신 실행 정보와 계약 대기 | NOT_TESTED | 호출 미실행 |

Backend는 실행 상태로 남겼다. 승인된 로컬 설정에 `P2_READ_TOKEN`이 준비되면 동일 시연 worktree에서 Backend를 재기동하고 직접 조회부터 이어간다. 시연용 Vite는 기존 5173 실행이 종료된 뒤 시작한다. 이번 공동 DB 요청은 B41 Health의 읽기 확인에 한정했다.

## STEP 10-A Dashboard 로컬 시연

`feature/frontend` 작업 트리의 Dashboard에 분석 섹션을 추가했다. 재현 패키지 `out/dashboard_metrics_v02.json`의 `raw_actual_step10a.states`와 `tag_counts`에서 키별로 `today`와 `earlier`를 합산했다. 출처 표기와 기준일에는 원본 파일명과 최상위 `as_of`, `timezone`을 사용했다. 패키지 집계는 Git에서 제외된 모드 전용 로컬 파일에 저장했다.

| 항목 | 기대 결과 | 실제 결과 | 판정 | 증거 |
| --- | --- | --- | --- | --- |
| 처리 현황 | 기준일과 이전 합계 표시 | 전체 318, 판독 완료 213, 실패 91, 중복 13, 보류 1 | PASS | 원본 `states` 기간 합계 및 Chrome 캡처 |
| 라벨별 문서 수 | 모든 라벨의 기간별 건수 합산 | 라벨 26개. `amount` 166, `quantity` 60, `unit` 58. 원본 전체 라벨·문서 쌍 합계 582 | PASS | 원본 `tag_counts` 및 Chrome 접근성 트리 |
| 검증표 | 기준일, 이전, 합계 표시 | Office 60·PDF 31·중복 13·보류 1, 각 이전 0 | PASS | Chrome 접근성 트리 |
| 기준일과 출처 | 2026-12-08 (Asia/Seoul) 및 원본 경로 표시 | 화면 표기 확인 | PASS | Chrome 캡처, `http://127.0.0.1:5174/dashboard` |
| Frontend 회귀 | 테스트·lint·build 통과 | 테스트 3건 통과, lint·build 종료 0 | PASS | `npm.cmd test`, `npm.cmd run lint`, `npm.cmd run build` |

재현 시 `frontend`에서 아래 PowerShell 명령을 실행한다. 첫 줄에 재현 패키지의 실제 JSON 경로를 지정한다. Chrome에서 `http://127.0.0.1:5174/dashboard`를 열고 포트폴리오 아래의 **STEP 10-A 분석**을 확인한다. `--bypass-lock`은 기존 5173 Vite와 나란히 실행할 때 사용한다.

```powershell
$source = 'C:/workspace/p2-step10a-20261208/out/dashboard_metrics_v02.json'
$metrics = Get-Content -LiteralPath $source -Raw -Encoding utf8 | ConvertFrom-Json
$snapshot = [ordered]@{
    as_of = $metrics.as_of
    timezone = $metrics.timezone
    states = $metrics.raw_actual_step10a.states
    tag_counts = $metrics.raw_actual_step10a.tag_counts
}
$localFile = Join-Path (Get-Location) '.env.step10a.local'
[IO.File]::WriteAllText($localFile, ('VITE_STEP10A_SNAPSHOT=' + ($snapshot | ConvertTo-Json -Compress -Depth 10)))
npm.cmd run dev -- --mode step10a --host 127.0.0.1 --port 5174 --strictPort --bypass-lock
```

## Agent Service Reader 실행·연동 가이드

[김형석님의 Frontend 실행·연동 가이드](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/8bfb76d8df687af710c3175ff078745bfd09d06f/docs/multi-agent-integration/evidence/v27-handover/EXECUTOR_FRONTEND_HANDOVER.md)의 계약을 적용했다. Agent Service 소스는 별도 작업 폴더 `C:\workspace\p2-agent-preflight-8bfb76d`에 고정 SHA `8bfb76d8df687af710c3175ff078745bfd09d06f`로 준비했다.

- `agentPreflightProxy.ts`와 `vite.config.ts`에서 Vite 개발 서버에 G01·G02·result만 허용했다. 8010으로 전달하는 Client 토큰은 Vite 서버 프로세스에서 주입한다. G03은 프록시에서 제외했다.
- `agentPreflightApi.ts`, `AgentPreflightPanel.tsx`, `AgentLogPage.tsx`에서 Agent Logs에 PRJ-001 Reader 연결 확인을 추가했다. 별도로 확인한 B04 Revision을 입력하고, 결과의 프로젝트 Revision과 차단 사유를 확인한다. G02의 Run Revision은 프로젝트 Revision으로 사용하지 않는다.
- 요청 직전에 요청 키를 브라우저 탭에 저장한다. 수락 후 조회가 끊기면 기존 Run ID로 상태와 결과만 조회할 수 있다. 화면에서 새 요청을 자동으로 보내지 않는다. 실제 계획 조회, 승인, 견적, DB 쓰기는 이 연결의 범위 밖이다.

### 로컬 실행 순서

1. 승인된 Backend V0.15를 포트 8000에서 실행하고 `GET /api/v1/health`를 확인한다. Reader 권한으로 최신 B04 응답의 PRJ-001 Revision을 확인한다.
2. 별도 Agent 작업 폴더의 가상환경에 `agent-service/integration/requirements-preflight.txt`의 고정 버전을 설치하고 `pip check`를 실행한다. 승인된 로컬 설정으로 `P2_READ_TOKEN`, 별도 `P2_AGENT_SERVICE_CLIENT_TOKEN`, `P2_PREFLIGHT_APPROVAL_REFERENCE=USER_MASTER_V2.8_READONLY_PREFLIGHT`를 Agent 프로세스에 공급한다. `agent-service`에서 `..\.venv-agent\Scripts\python.exe -B -m uvicorn integration.service_business_preflight:from_env --factory --host 127.0.0.1 --port 8010 --no-access-log`로 시작한다. `GET http://127.0.0.1:8010/health`에서 `business`와 `PROCESS_LOCAL_ONLY`를 확인한다.
3. 기존 Frontend 폴더에서 Agent Service와 같은 Client 토큰을 Vite 서버 프로세스에만 공급하고, `$env:P2_ENABLE_AGENT_PREFLIGHT = '1'`과 `npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort`를 실행한다. [Agent Logs](http://127.0.0.1:5173/agent-log)에서 1단계의 Revision으로 **Reader 연결 확인**을 누른다.
4. G01/202, G02/200, result/200을 확인한다. B04가 여전히 planning/revision 3이면 결과의 `REVIEW_REQUIRED`, 미승인, 조회 Revision을 대조한다. 실제 Revision이 바뀌면 확인 시점의 최신 B04에 맞춘다.

### 검증 결과

| 범위 | 결과 | 판정 |
| --- | --- | --- |
| Frontend | 테스트 5건, lint, 기본 빌드 통과 | PASS |
| 테스트 응답을 사용한 Client·Proxy 대조 | G01·G02·result 계약, 개발 서버 옵션, 서버 인증 전달, 401·403·422, G03 차단, 응답 범위 불일치, 504와 자동 재전송 없음 확인 | PASS |
| 실제 Agent 8010·Backend·Chrome 연결 | 승인 Reader 토큰 로컬 미확인. Python 3.12.10 가상환경을 만들었으나 현재 패키지 소스에서 고정 의존성 `jsonschema==4.25.1`을 찾지 못함 | NOT_TESTED |
