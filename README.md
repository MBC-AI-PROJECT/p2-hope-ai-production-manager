# AI PRODUCTION MANAGER

## V3.5 final verified presentation baseline

Frontend 담당 협의 완료 후 준비된 최소패치 적용, Build 및 지정 화면 집중 브라우저 E2E PASS. 견적 4,912,600원/draft와 별도 Approval approved, 현재8010 읽기전용 Handoff를 확인했다. [최종 결과](docs/multi-agent-integration/evidence/v35-closing/FINAL_RESULT.md)와 [최종 게시 승인 범위](docs/multi-agent-integration/evidence/v34-closing/PUBLICATION_PLAN.md)를 따른다. 기존6캡처 보존·새보안4캡처 확보, 전체7-Agent Live E2E REVIEW_REQUIRED. 코드변경 종료, 15:00 개발동결, Stage·Commit·Push 승인대기. 아래 V3.4/V3.2 상태는 당시 이력이다.

## V3.4 closing / 2026-12-08 — current status

[최신 통합 마감·게시 준비](docs/multi-agent-integration/V34_CLOSING_REPORT_20261208.md)를 기준으로 아래 과거 기록을 해석한다. Backend V0.15 및 Integration f4f1d11 이후 로컬 변경을 유지한다. 견적 4,912,600원/draft와 별도 내부 Approval approved를 B21 GET으로 확인했다. 기존 전용 브라우저 조회는 부분 통과이며 캡처 6장을 보존한다.

Frontend 강신영님 협의 전 제품 수정은 대기한다. Reader Preflight 제목 누락, B21 승인 표시, 현재 run Handoff projection은 전달용 최소 패치만 준비했다. 신규 후보 직렬화 검사 6개 그룹은 메모리 검증이며 live PM 실행이 아니다. 17번 QA·18번 발표 인계와 정확한 Git 후보/Commit Message는 마감 문서에 연결했다. 실제 공개 Handoff, 수정 후 브라우저 E2E·최종 캡처 및 Commit·Push는 미완료/승인 대기다. 기존 전체 QA를 반복하지 않았다.

15:00 DEVELOPMENT FREEZE. Main V0.16은 정적 호환성만 확인했으며 Analytics 활성화·V0.16 실행 전환·DB 변경·merge/rebase/reset은 수행하지 않았다.

## V3.2 current baseline / 2026-12-08

- Published authorized 15-file commit: `f4f1d1108175e0438605cd47476539c2efd5c86f`, branch `feature/ai-multi-agent-integration`. User PowerShell Push completed; independent GitHub branch-ref query confirms Local/Remote SHA MATCH. Older unpublished/8bfb76d notes below are historical.
- Actual human B20 approval, Estimate Version 1 / content hash / KRW 4,912,600 remain preserved. No actual customer acceptance, contract, payment, invoice or email delivery.
- New local `integration/final_readonly_flow.py` reuses existing PM dispatch/state methods for Verification -> Negotiator -> Finance read-only handoffs. Input is a previously fetched actual snapshot, not fresh HTTP business execution. Communication/Producer/Estimator reuse historical actual receipts.
- Three focused methods PASS: normal handoff, stale approval binding block, timeout stop. Result REVIEW_REQUIRED / PM waiting_review / business_api_calls=0. No additional whole-Test-ID PASS counted against the existing 88 designs.
- 8010 remains Reader Preflight. Full PM live Executor, Negotiator/Finance Backend workflows and seven-agent live E2E remain incomplete. Frontend actual connection evidence will be reported separately.
- V3.2 PM/Frontend changes and this documentation supplement are local after f4f1d11, NOT included in that published commit.


### Multi-Agent AI Production Management System

MBC AI Data Journalism Project 2 | TEAM HOPE

**ONE HUMAN. MULTIPLE AI AGENTS. ONE COMPANY.**

---

## 01. PROJECT OVERVIEW — 프로젝트 개요

AI PRODUCTION MANAGER는 영상 제작 회사의
반복적인 운영 및 관리 업무를 AI Agent로 자동화하고,
사람이 최종 의사결정과 승인을 담당하는 웹서비스이다.

영상 자체를 자동 제작하거나 편집하는 서비스가 아니라,
영상 제작 회사의 Business Workflow를 관리하는 시스템이다.

- 프로젝트명: AI PRODUCTION MANAGER
- 팀명: HOPE
- 개발 기간: 2026.12.01 ~ 2026.12.11
- 예비발표: 2026.12.09
- 최종발표: 2026.12.11
- 교육 과정: MBC AI 데이터 저널리즘
- 기준 문서: MASTER PLAN V0.3
- README Version: V0.1
- Updated: 2026.12.02
- Status: Development Setup / Draft

## 02. PROJECT VISION — 프로젝트 비전

ONE HUMAN. MULTIPLE AI AGENTS. ONE COMPANY.

한 사람이 여러 AI 직원과 협력하여
영상 제작 회사의 운영 업무를 효율적으로 관리한다.

핵심 목표:

- 반복적인 고객 응대 업무 자동화
- 제작 요구사항 분석
- 근거 기반 제작 계획
- 견적서 및 업무 문서 초안 생성
- 수정 요청 및 협상 관리
- 승인 및 검증 관리
- 인보이스 및 정산 관리
- 모든 업무 과정의 추적 가능성 확보

AI는 제안하고, Backend는 계산하고 검증하며,
사람이 최종 결정한다.

## 03. TEAM HOPE — 개발팀

| 담당자 | 역할 | 작업 폴더 | 상태 |
|---|---|---|---|
| 강신영 | Frontend & UI/UX | frontend/ | 확정 |
| 이진욱 | Data & Backend | backend/ | 공동 확인 필요 |
| 김형석 | AI Agent & Automation | agent-service/ | 본인 선택 |
| 김은주 | Instructor & Reviewer | - | 강사 |

ONE TEAM. ONE REPOSITORY. ONE MASTER PLAN.

각자 담당 기능을 독립적으로 개발하고,
공통 API Contract를 통해 시스템을 통합한다.

## 04. SYSTEM ARCHITECTURE — 시스템 구조

다음은 MASTER PLAN V0.3 기준 설계 제안이다.

```mermaid
flowchart TD
    H[Human Executive Producer] --> FE[Frontend]
    FE --> AI[AI Agent Service]
    FE --> BE[Backend API]
    AI --> PM[PM Orchestrator]
    PM --> C[Communication Agent]
    PM --> P[Producer Agent]
    PM --> E[Estimator Agent]
    PM --> W[Negotiation and Finance Workflow]
    C --> BE
    P --> BE
    E --> BE
    W --> BE
    BE --> DB[(Database)]
    BE --> RAG[RAG Service]
    BE --> V[Calculation and Validation]
    BE --> A[Approval and Audit Log]
```

Frontend는 화면 및 사용자 상호작용을 담당한다.

Backend는 데이터, 계산, 검증, 권한,
승인 및 업무 상태를 담당한다.

AI Agent는 업무 판단, 구조화된 출력,
도구 호출 및 Workflow를 담당한다.

## 05. AI ORGANIZATION — AI 조직

| AI 직무 | 주요 역할 |
|---|---|
| Project Manager | 업무 배정, 실행 관리, 중단 및 재시도 |
| Communication Manager | 고객 문의 및 요구사항 분석 |
| Producer | 제작 계획 및 근거 검색 |
| Estimator | 견적 항목 구성 및 계산 API 호출 |
| Negotiator | 수정 요청 및 협상 Workflow |
| Verification Manager | 검증 결과 및 오류 설명 |
| Finance Manager | 계약, 지급, 인보이스 초안 관리 |

P0 구현 계획:

- PM Orchestrator
- Communication Agent
- Producer Agent
- Estimator Agent
- Negotiation Workflow
- Verification Rules
- Finance Workflow

7개의 AI 직무가 7개의 독립 모델이나 서버를
의미하는 것은 아니다.

## 06. BUSINESS WORKFLOW — 업무 흐름

```mermaid
flowchart TD
    A[Customer Inquiry] --> B[Requirements Analysis]
    B --> C[Production Planning]
    C --> D[RAG Evidence Search]
    D --> E[Estimate Draft]
    E --> F[Backend Validation]
    F --> G[Human Internal Approval]
    G --> H[Separate Email Approval and Simulated Send]
    H --> I{Customer Response}
    I -->|Revision Requested| E
    I -->|Unclear or Conditional| J[Request Clarification]
    J --> I
    I -->|No Response| K[Wait]
    I -->|Rejected| L[Human Review]
    I -->|Explicit Acceptance| M[Human Confirmation]
    M --> N[Contract Record]
    N --> O[Deposit Conditions]
    O --> P[Production and Delivery]
    P --> Q[Invoice Draft]
    Q --> R[Validation and Human Approval]
    R --> S[Confirmed Payment and Settlement]
    S --> T[Project Completion]
```

고객의 침묵, 불명확한 답변 및 조건부 승인은
최종 승인으로 처리하지 않는다.

## 07. MVP SCOPE — 개발 범위

### P0: Core MVP

- 합성 이메일 및 프로젝트 등록
- 요구사항 분석 및 부족 정보 확인
- 제작 계획 및 RAG 근거 검색
- 견적 초안 및 Backend 계산
- 검증 및 사람 승인
- 수정 견적 및 고객 응답 관리
- 계약 기준 선금 및 지급 관리
- 납품 및 인보이스 초안
- Dashboard 및 Agent 실행 이력
- Offline Demo Mode

### P1: Optional Features

- 테스트 Gmail 및 Google Drive 연동
- n8n Automation
- 고급 협상 Workflow
- 다중 통화
- 클라우드 배포

P1은 P0 및 공식 필수 산출물 확보 후 검토한다.

위 항목은 개발 목표이며 구현 완료 목록이 아니다.

## 08. TECHNOLOGY STACK — 기술 스택

| 영역 | 기술 후보 | 상태 |
|---|---|---|
| Frontend | React, TypeScript, Tailwind CSS | 공동 합의 필요 |
| Backend | Python, FastAPI | 공동 합의 필요 |
| Database | SQLite / PostgreSQL | 공동 합의 필요 |
| AI Model | Gemini API / 승인된 LLM | 공동 합의 필요 |
| Agent | Python Workflow, Tool Calling | 개발 후보 |
| RAG | Chroma / FAISS | 공동 합의 필요 |
| Automation | n8n / Python | 개발 후보 |
| IDE | Visual Studio Code | 사용 중 |
| Version Control | Git / GitHub | 사용 중 |
| Documentation | Google Drive / Markdown | 사용 중 |

기술 버전, 의존성, 실행 포트 및 API Contract는
팀 합의 후 확정한다.

## 09. REPOSITORY STRUCTURE — 코드 구조

    p2-hope-ai-production-manager/
    ├── .github/
    │   └── PULL_REQUEST_TEMPLATE.md
    ├── frontend/
    ├── backend/
    ├── agent-service/
    ├── shared/
    ├── fixtures/
    ├── docs/
    ├── .env.example
    ├── .gitignore
    ├── AGENTS.md
    ├── CONTRIBUTING.md
    └── README.md

각 폴더의 내부 구현 구조는 담당자가 관리한다.

shared/와 fixtures/ 등 공통 영역은
관련 담당자 협의 후 변경한다.

## 10. DEVELOPMENT SETUP — 개발 환경

### 10.1 저장소 및 Python 준비

팀 계정으로 [비공개 GitHub 저장소](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager)에 접근할 수 있어야 한다. Windows 11 PowerShell에서 각자의 작업 경로를 사용한다. 개인 절대 경로는 공통 코드에 넣지 않는다.

처음 설치할 때 실행한다.

```powershell
git clone https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager.git
Set-Location .\p2-hope-ai-production-manager
```

이미 Clone했다면 저장소 루트에서 `git status --short --branch`로 작업 중인 파일을 확인한다. 변경 사항을 정리한 뒤 아래 명령으로 로컬 `main`을 갱신한다. 팀 작업 브랜치에 최신 `main`을 반영할 때는 팀의 PR 절차를 따른다.

```powershell
git fetch origin
git switch main
git pull --ff-only origin main
```

Python 3.12.10 설치를 확인하고 저장소 루트에서 가상환경을 만든다. 이미 같은 버전의 가상환경이 있다면 생성 단계는 생략한다.

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install -r requirements.txt
python -m pip check
```

PowerShell 정책 때문에 활성화가 차단되면 명령의 `python`을 `& .\.venv\Scripts\python.exe`로 바꿔 직접 실행한다.

### 10.2 DB 설정과 Backend 실행

`README.md`와 같은 저장소 루트에 `.env`를 둔다. 최초 한 번만 `.env.example`을 복사하고 필요한 항목을 채운다. 기존 `.env`는 재사용하고, 실제 DB URL·비밀번호·토큰은 Git이나 팀 채팅에 올리지 않는다.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
```

| 접속 대상 | `.env` 설정 | 준비 조건 |
| --- | --- | --- |
| 공동 Supabase (기본) | `APP_MODE=development`, `P2_DB_TARGET=supabase`, `DATABASE_URL=<팀에서 발급한 PostgreSQL 접속 URI>` | 승인된 DB 계정과 Session pooler(5432) 사용. URL에 TLS 설정을 포함한다. |
| LOCAL PostgreSQL (격리 테스트) | `APP_MODE=development`, `P2_DB_TARGET=local`, `P2_API_DATABASE=p2_production_manager_test`, `P2_DB_PASSWORD=<로컬 p2_backend 비밀번호>` | PostgreSQL 서비스가 `localhost:5432`에서 실행 중이고 합성 TEST 데이터가 준비돼 있어야 한다. LOCAL은 `DATABASE_URL`을 사용하지 않는다. |

Supabase URL의 비밀번호에 특수 문자가 있으면 URL 인코딩한다. 팀에서 CA 인증서를 받은 경우 `sslmode=verify-full`과 `sslrootcert`를 설정한다. 공동 DB에는 자료 조회부터 확인하고, 마이그레이션·seed·쓰기 시나리오는 합의된 환경에서만 실행한다. [Supabase PostgreSQL 연결 안내](https://supabase.com/docs/guides/database/connecting-to-postgres)

가상환경을 활성화한 터미널에서 실행한다. 이전 실행에서 같은 이름으로 설정된 PowerShell 프로세스 환경변수는 `.env`보다 우선하므로 대상 전환 시 새 터미널에서 실행하는 편이 안전하다.

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --env-file .env
```

다른 터미널에서 DB 연결을 확인한다. 성공하면 HTTP 200과 `data.status = "ok"`가 반환된다. Swagger는 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)에서 열고, 작업이 끝나면 서버 터미널에서 **Ctrl+C**를 누른다.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

### 10.3 역할별 인증과 팀원 연결

`APP_MODE`, `P2_DB_TARGET=supabase`, 유효한 `DATABASE_URL` 세 가지로 서버 시작, Swagger 열기, 인증이 없는 B41 Health 및 DB 연결 확인이 가능하다. 프로젝트 목록·상세 등 보호된 조회에는 Read 토큰이 필요하고, 쓰기에는 해당 역할의 토큰과 principal 설정이 필요하다.

| 용도 | Backend 서버의 환경변수 | 호출 범위 |
| --- | --- | --- |
| Reader | `P2_READ_TOKEN` | 프로젝트 목록 B03, 상세 B04 등 보호된 GET |
| Operator | `P2_OPERATOR_TOKEN`, `P2_OPERATOR_PRINCIPAL_ID` | 사람 Operator의 쓰기 및 상태 전이 B29 등 |
| Agent | `P2_AGENT_TOKEN`, `P2_AGENT_PRINCIPAL_ID` | 허용된 쓰기. 이메일 초안 B08, 견적 생성 B14 등 |
| Approver | `P2_APPROVER_TOKEN`, `P2_APPROVER_PRINCIPAL_ID` | 사람 Approver의 승인 결정 B20 등 |

토큰은 역할마다 다른 값을 쓰고, 쓰기 principal ID는 대상 DB에 등록된 활성 계정의 종류·역할과 일치해야 한다. Swagger **Authorize**에 `DemoReadToken` 또는 `DemoWriteToken` 값을 입력한다. HTTP 요청에서는 `Authorization: Bearer <토큰>` 헤더를 사용한다. 쓰기 요청의 `Idempotency-Key`는 새 작업마다 새 값으로 지정하고, 동일 요청 재시도에는 기존 키와 동일한 본문을 사용한다.

기존 설치는 `APP_MODE=demo`와 `P2_DEMO_*`로도 계속 실행된다. 전환할 때는 모드를 `development`로 지정하고 서버의 환경변수 이름을 표의 이름으로 바꾼다. 새 Reader 변수가 있으면 그 값이 우선한다. 쓰기 역할은 새 토큰 또는 새 principal 변수가 하나라도 있으면 새 변수에서 두 값을 함께 읽는다. 빈 값도 설정된 변수로 취급하므로 역할별 두 항목을 함께 옮긴다. Backend 모드 이름을 바꿔도 기존 Swagger 인증 이름, HTTP 헤더, Health·Agent Run·모의 발송의 API 필드는 유지된다.

Operator와 Approver는 공동 DB 담당자가 승인된 사람별 ID를 `principal`에 등록한 뒤 연결한다. 각 행은 `kind=human`, `role=operator` 또는 `role=approver`, `active=true`여야 한다. 기존 행을 덮어쓰지 않고 ID·역할·활성 상태를 먼저 확인한다. 토큰은 DB에 저장하지 않고 Backend 실행 환경에만 설정한다.

PowerShell에서 조회할 때는 Backend에 설정한 Read 토큰을 입력한다. 아래 명령은 토큰을 화면에 표시하지 않는다.

```powershell
$secret = Read-Host 'Backend Read 토큰' -AsSecureString
try {
    $token = [System.Net.NetworkCredential]::new('', $secret).Password
    Invoke-RestMethod http://127.0.0.1:8000/api/v1/projects -Headers @{
        Authorization = "Bearer $token"
    }
} finally {
    Remove-Variable token -ErrorAction SilentlyContinue
    $secret.Dispose()
}
```

- **강신영 · Frontend** — 같은 PC의 Backend 주소는 `http://127.0.0.1:8000`이다. 연동 설정에 이 주소와 조회용 토큰을 사용해 `GET /api/v1/projects`의 `data.items`와 `GET /api/v1/projects/{id}`의 `data`를 매핑한다. 별도 포트에서 브라우저로 호출할 때는 Frontend 개발 서버의 프록시를 통해 `/api/v1`을 같은 출처로 전달하는 방식이 필요하다. 공통 템플릿의 `BACKEND_API_URL`은 주소 인계용이며 현재 UI 연결이나 `VITE_*` 변수 적용이 확정됐다는 의미는 아니다.
- **김형석 · AI Agent** — Agent의 실제 HTTP 연동 설정에 Backend 주소를 지정하고, 조회에는 Read 토큰, 쓰기에는 Agent 토큰을 사용한다. Agent principal ID는 Backend 서버에 설정한다. Operator·Approver 토큰은 사람 업무용으로 관리한다. `BACKEND_SERVICE_TOKEN`은 현재 FastAPI 역할별 인증에 사용되지 않는다. Agent 실행 명령과 설정 키는 각 Agent 브랜치의 문서를 따른다.
- 각자의 PC에서 위 방식으로 Backend를 띄우면 같은 공동 Supabase를 사용하면서도 API 주소는 각 PC의 `127.0.0.1:8000`이다. 다른 PC에서 이 주소에 직접 접속할 수 없다. Frontend나 Agent에서 PostgreSQL 자격 증명을 사용할 필요는 없다.

### 10.4 RAG 준비 및 오프라인 Demo

B12 검색이 필요한 PC에서만 인터넷 연결 중 CPU 의존성과 고정 버전 모델을 준비한다. 모델 캐시는 가상환경과 별개로 로컬에 저장된다. B12에는 등록된 합성 정책 코퍼스와 Operator 또는 Agent 인증도 필요하다.

```powershell
python -m pip install 'torch==2.15.0+cpu' --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-rag.txt
python -c "from huggingface_hub import snapshot_download; snapshot_download('BAAI/bge-m3', revision='5617a9f61b028005a4858fdac845db406aefb181')"
```

오프라인에서는 준비된 LOCAL TEST PostgreSQL과 합성 데이터를 사용한다. 아직 준비되지 않은 TEST는 [TEST 도구 및 인계 문서](docs/P2_BE_STEP04-16-E_CommunicationAgent_TEST연동환경_이진욱_20261203_v0.2.md)를 참고한다. 아래 실행 스크립트는 루프백에서 실행되며 로컬 DB 암호와 서로 다른 32자 이상의 조회·Agent 토큰을 입력받는다. Agent 쓰기에는 `DEMO-AGENT`가 등록돼 있어야 한다.

```powershell
$env:P2_DB_TARGET = 'local'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\scripts\run_test_backend.ps1
```

Health → 프로젝트 목록 → 상세 순서로 확인한다. 스크립트는 Operator·Approver 인증을 실행 중 제외하므로 사람이 가진 권한이 필요한 시연은 10.2의 LOCAL `.env` 방식으로 실행한다. Swagger 화면 리소스는 인터넷이 필요한 경우가 있어 오프라인에서는 PowerShell의 `Invoke-RestMethod` 등 HTTP 클라이언트를 사용한다. 전체 Frontend·Agent 오프라인 통합은 별도 검증 대상이다.

### 10.5 내부 Analytics 후보

기본값은 비활성이다. 승인된 서버만 `P2_ANALYTICS_DATA=1`과 별도의 `P2_ANALYTICS_READ_TOKEN`을 설정한다. 운영 조회는 사람이 승인한 배치를 대상으로 한다. 토큰은 Frontend 서버 프록시 또는 Agent 서버 어댑터에서 관리한다. [운영 승인 및 권한 설정](docs/step10b6d-analytics-approval.md)

### 10.6 주요 오류

| 증상 | 확인 방법 |
| --- | --- |
| 포트 8000 사용 중 | 기존 서버를 종료하거나 `--port 8001`처럼 변경하고 호출 주소도 맞춘다. |
| Health `503` | `APP_MODE`, DB 대상, LOCAL 서비스 또는 Supabase URL·TLS·계정, 이전 프로세스 환경변수를 확인한다. |
| 보호된 조회 `503`인데 Health는 정상 | Backend 실행 환경의 `P2_READ_TOKEN`을 확인하고 서버를 재시작한다. |
| `401` 또는 `403` | Bearer 헤더와 역할별 토큰, 쓰기 principal ID 및 DB의 활성 상태를 확인한다. 조회 토큰은 쓰기에 사용할 수 없다. |
| 브라우저에서만 요청 실패 | Backend Health가 열리는지 확인한 뒤 Frontend 개발 프록시와 요청 주소를 확인한다. |
| B12 검색 `503` 또는 검토 필요 응답 | 모델 캐시·고정 버전·로컬 코퍼스와 원문 정합성을 확인한다. |

### 10.7 공동 Supabase 실행 및 통합 검증 (2026-12-08)

기준 main: `405cb80a0f6da88ef0fee38ac3a59d861721554a`. 운영 DB는 공동 Supabase 하나를 사용한다. LOCAL PostgreSQL은 격리 테스트 및 오프라인 시연용이며 운영 DB가 아니다. 조직 Owner/Administrator와 PostgreSQL 로그인은 별개다. 웹서비스는 `p2_backend`, 마이그레이션은 승인된 유지보수 계정으로 분리한다. `p2_backend` 전환은 전체 업무 호환성 검증 후 확정한다.

**환경 준비 — Windows PowerShell, 저장소 루트**

```powershell
py -3.12 --version
# .venv가 없는 경우에만 생성
if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
node --version
npm.cmd --version
npm.cmd --prefix frontend ci
```

Python 3.12.10을 기준으로 한다. Node.js는 설치한 Vite의 engine 조건에 맞는 버전을 사용한다. 기존 .env를 덮어쓰지 않는다. 실제 DB URL, CA 파일, 토큰은 Git 및 브라우저에 공개하지 않는다.

| 환경변수 | 설정 및 사용 위치 |
| --- | --- |
| APP_MODE | development (Backend) |
| P2_DB_TARGET | supabase (Backend) |
| DATABASE_URL | 승인된 p2_backend의 Session pooler URI; TLS verify-full 및 CA 경로 권장 |
| P2_READ_TOKEN | Backend와 신뢰된 Frontend 서버 프록시 및 Agent Reader |
| P2_AGENT_TOKEN / P2_AGENT_PRINCIPAL_ID | Backend의 Agent 인증; Agent에 자신의 토큰만 전달 |
| P2_OPERATOR_TOKEN / P2_OPERATOR_PRINCIPAL_ID | Backend의 사람 Operator 인증 |
| P2_APPROVER_TOKEN / P2_APPROVER_PRINCIPAL_ID | Backend의 사람 Approver 인증 |
| P2_REFERENCE_CATALOG | 1: Reference API 등록, 0 또는 미설정: 비활성 |
| P2_ANALYTICS_DATA | 기본 0; 공동 DB 적용·권한·사람 승인 검증 후 1 |
| P2_ANALYTICS_READ_TOKEN | Analytics 전용 별도 서버 토큰; 다른 역할 토큰과 중복 금지 |
| P2_ENABLE_PROJECT_READ | Frontend Vite 서버에서만 1 |

DATABASE_URL 형식 예시 (비밀값 없음): `postgresql+psycopg://p2_backend.<project-ref>:<URL-encoded-password>@<session-pooler-host>:5432/postgres?sslmode=verify-full&sslrootcert=<URL-encoded-CA-path>`.
환경변수는 .env보다 기존 프로세스 설정이 우선하므로 새 터미널을 사용한다. 검증용 8001 서버는 별도 실행용이며 기존 Frontend는 8000으로 고정 연결된다. 기존 8000 서버를 정식 전환할 때에는 팀원과 조율하고, 중복 실행하지 않는다.

**터미널 A — Backend (공동 Supabase)**

```powershell
$env:P2_REFERENCE_CATALOG = '1'
$env:P2_ANALYTICS_DATA = '0' # 승인된 배포 전에는 0 유지
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --env-file .env
```

Swagger: http://127.0.0.1:8000/docs ; Health: http://127.0.0.1:8000/api/v1/health. Health 200 및 서버 로그 target=SUPABASE 확인. Health만으로 계정 권한 전체를 검증했다고 판단하지 않는다. Swagger의 DemoReadToken에 API Reader 토큰을 입력한다(DB 비밀번호 아님).

**터미널 B — Frontend**

```powershell
cd frontend
$readToken = Read-Host 'Backend Read token' -AsSecureString
$env:P2_ENABLE_PROJECT_READ = '1'
try {
    $env:P2_READ_TOKEN = [System.Net.NetworkCredential]::new('', $readToken).Password
    npm.cmd run dev -- --host localhost --port 5173 --strictPort
} finally {
    Remove-Item Env:P2_READ_TOKEN, Env:P2_ENABLE_PROJECT_READ -ErrorAction SilentlyContinue
    $readToken.Dispose()
}
```

http://localhost:5173/dashboard 및 http://localhost:5173/projects 접속. Projects에서 Backend 조회를 선택한다. 기준 main의 프록시는 Health, 프로젝트 목록·상세 GET만 허용한다. Dashboard·Reference·Analytics 실시간 연동은 후속 Frontend 작업이다. `VITE_*`에 DB URL/토큰을 넣지 않는다. 각 PC에서 localhost는 자기 PC만 가리킨다. Agent는 별도 승인된 서버 어댑터와 담당자의 통합 브랜치 문서를 따른다 (후보 포트 8010). Agent/Frontend에 DB 로그인이나 사람 승인 토큰을 전달하지 않는다.

**터미널 C — 읽기 전용 API 검사**

```powershell
.\.venv\Scripts\python.exe scripts/verify_shared_api.py --port 8000
# 검증 서버를 사용 중일 경우 --port 8001
# Analytics 적재 후 승인 전: --analytics pending
# 실제 사람 승인 후: --analytics approved
```

공동 DB에 POST/PATCH/DELETE를 보내지 않는다. Reference category는 `crew_role`, `equipment_model`, `facility`, `production_type`, `price_observation`이다. 숫자 기준은 2026-12-08 스냅샷이며 팀원의 정상 업무 변경이 생기면 근거 확인 후 테스트 기준을 갱신한다.

**격리 회귀 및 Frontend 검사 — 저장소 루트**

```powershell
$env:P2_TEST_PG_BIN = 'C:\Program Files\PostgreSQL\18\bin'
$env:P2_ANALYTICS_TEST_ZIP = (Read-Host '검증된 STEP10-A ZIP 전체 경로').Trim('"')
$env:P2_IMPORT_TEST_PACKAGE = 'data/imports/step08'
# STEP08-D 및 승인 selection, 고정 RAG 모델 캐시 필요
.\scripts\verify_rag.ps1 -IncludePostgreSQL
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

검증 결과: 기능 커밋 340e3cd에서 전체 회귀 244 PASS / 2 SKIP / 0 FAIL, ZIP 환경변수 설정 후 Analytics 집중 8 PASS. 단일 246 PASS 실행으로 표기하지 않는다. 초기 고객 응답 HTTP 500 3건은 재실행에서 실패 보고 없음, 근본 원인 미확인. 신규 읽기 전용 스크립트 및 팀 통합 최종 코드의 실제 실행은 별도 확인한다.


## 11. GITHUB COLLABORATION — 공동 개발

Feature Branch + Pull Request 방식을 사용한다.

- feature/fe-*
- feature/be-*
- feature/ai-*
- feature/shared-*

main 직접 Push 및 Force Push를 금지한다.

다른 팀원 최소 1명의 Review와 필요한 테스트를 거쳐
합의된 담당자가 main에 병합한다.

AI Coding Assistant는 사람 승인 없이
Commit, Push, Merge, Deploy를 실행하지 않는다.

현재 무료 Private Repository의 Branch Ruleset
강제 적용 제한은 공동 협업 지침으로 보완한다.

이 지침은 기술적인 Branch Protection을 대체하지 않는다.

상세 규칙:

- [AI Development Instructions](AGENTS.md)
- [Team Collaboration Guide](CONTRIBUTING.md)
- [Pull Request Template](.github/PULL_REQUEST_TEMPLATE.md)

## 12. SECURITY AND DATA POLICY

교육용 합성 데이터 및 이용 조건이 확인된
공개 자료만 사용한다.

실제 고객 정보, 회사 기밀, 개인 사업 데이터,
STUDIO45 실무 자료 및 PROJECT 1 데이터는 사용하지 않는다.

AI Agent는 Backend DB를 직접 수정하지 않는다.

AI Agent는 자신의 결과물을 승인할 수 없다.

금액, 세금, 지급 및 잔액의 최종 계산은
Backend가 담당한다.

P0에서는 실제 계약, 외부 이메일 발송,
청구, 결제, 송금 및 세금계산서 발행을 하지 않는다.

## 13. OFFLINE DEMO MODE

인터넷 또는 LLM API 없이 시연할 수 있는
Offline Demo Mode를 개발 목표로 한다.

AI 출력은 저장된 Fixture로 대체할 수 있으며,
RAG는 로컬 검색 또는 저장된 검색 결과를 사용할 수 있다.

다음 기능은 실제 코드로 실행해야 한다.

- Database
- Calculation
- Validation
- Human Approval
- Document Version
- Payment and Balance
- State Transition

실제 API 호출 성공과 Fixture 재생 성공을 구분한다.

## 14. TESTING AND QUALITY ASSURANCE

테스트 상태:

- PASS
- FAIL
- REVIEW_REQUIRED
- NOT_TESTED

정상 및 오류 상황을 모두 테스트한다.

중요 검증 항목:

- 요구사항 누락
- 근거 누락 및 충돌
- 견적 계산
- 승인 우회
- 문서 버전 불일치
- 중복 실행 및 청구
- 선금 및 잔금 계산
- 고객의 모호한 답변
- API 및 모델 장애
- Prompt Injection
- Offline Demo

실행하지 않은 테스트는 PASS로 표시하지 않는다.

## 15. OFFICIAL ASSIGNMENT REQUIREMENTS

공식 과제는 AI 기반 데이터 탐사보도 및 기사 자동화이다.

공식 필수 요구사항:

- 공익적 탐사보도
- 공개 데이터 수집, 정제 및 분석
- BERT 기반 가짜 뉴스 탐지
- RAG 기반 기사 및 근거 추적
- 주장 30종 팩트체크
- 사람 승인 및 정정 이력
- 뉴스저널 및 공식 제출물

도메인 파인튜닝은 권장 항목이며,
AI Agent는 선택적 고도화 기술이다.

AI PRODUCTION MANAGER의 주제 및 공식 필수 과제
대체 인정 여부는 강사의 명시적 승인 확인이 필요하다.

제품 QA 30건은 공식 주장 30종 팩트체크와 다르다.

강사 승인 없이 공식 필수 요구사항을 생략하지 않는다.

## 16. OFFICIAL DOCUMENTATION

### MASTER PLAN V0.3

https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit

### Official Project Instructions V1.5

https://drive.google.com/file/d/1ltuf_zBvG4YwSWD19A_CwCp3ksTeRaYE/view

### TEAM HOPE Google Drive

https://drive.google.com/drive/folders/12i2kVbPpF05v0bwA6YI27f8qarDOxVdR

### API Contract

https://drive.google.com/drive/folders/1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz

### Decision Log

https://drive.google.com/drive/folders/1XInge5F766Hn3fdk8ySc5GuamvGtjvfp

### Daily Development Log

https://drive.google.com/drive/folders/18EG1D3dT-0DH0BlkkevV0ur7fxtBg8se

### Technical Handover

https://drive.google.com/drive/folders/1yiU0RceR8Tu4nUd_npv1aV7Ork2hDCRy

GitHub는 코드와 개발 이력을 관리한다.

Google Drive는 기획, 기술 문서, 테스트 증거,
의사결정 및 공식 제출물을 관리한다.

## 17. DEVELOPMENT STATUS

- [x] GitHub Organization 생성
- [x] Private Repository 생성
- [x] Repository Organization 이전
- [x] 김형석 로컬 VS Code 환경 설정
- [x] 공통 폴더 구조 초기화
- [x] .gitignore 및 .env.example 작성
- [x] AGENTS.md 초안 작성
- [x] CONTRIBUTING.md 초안 작성
- [x] Pull Request Template 초안 작성
- [ ] 공통 문서 최종 검증
- [ ] GitHub Actions 적용 여부 검토
- [ ] 공통 SETUP Pull Request 및 팀원 Review
- [ ] main 병합 및 팀원 환경 동기화
- [ ] 기술 스택 및 공통 API 최종 합의 확인
- [ ] Frontend 구현 및 통합 확인
- [ ] Backend 구현 및 통합 확인
- [ ] AI Agent 구현 및 통합 확인
- [ ] Offline Demo 검증
- [ ] 공식 과제 승인 및 필수 산출물 확인
- [ ] 최종 발표 및 제출

이 목록은 2026.12.02 기준 확인된 공통 SETUP 기록이다.

팀원의 개별 개발 상황은 별도 확인 후 갱신한다.

## 18. DEFINITION OF DONE

- [ ] 구현 완료
- [ ] 실제 실행 확인
- [ ] 정상 및 오류 테스트
- [ ] 개발 과정 문서화
- [ ] 공식 Google Drive 저장
- [ ] GitHub 코드 링크 기록
- [ ] 실행 및 인계 가이드
- [ ] 팀원 검토 및 필요한 재현 확인

본 문서는 팀원 공동 검토 전 초안이다.

---

# TEAM HOPE

**ONE HUMAN. MULTIPLE AI AGENTS. ONE COMPANY.**

**ONE TEAM. ONE REPOSITORY. ONE MASTER PLAN.**

**DEVELOP INDEPENDENTLY. LEARN TOGETHER.**

**DOCUMENTATION FIRST.**

**NO DOCUMENTATION, NO COMPLETION.**

## Integration DAY06 V2.9 — Frontend 인계

**V3.1 최신 업무 상태:** 사람 B20 결과와 실제 재조회 일치. PRJ-001 estimating/revision4, EstimateVersion1 총4,912,600원, Approval `APR-58498eae90a5497ab43f51eef514670c` approved. 문서draft와 별도승인record를 구분한다. 실제 고객수락·계약·지급·청구는 없으며 Negotiator/Finance는 실제승인견적 기반 후속handoff와 기존offline 합성시험으로 연결한다. V3.x 신규코드·문서는 로컬미커밋이며 게시8bfb76d에 포함됐다고 주장하지 않는다.

**최신 게시 상태:** 사용자가 일반 PowerShell에서 Push 완료. Branch `feature/ai-multi-agent-integration`, Local/Remote SHA 모두 `8bfb76d8df687af710c3175ff078745bfd09d06f`, 중앙 Chat GitHub 독립 대조 PASS(사용자 전달). 아래 미게시·인증차단 내용은 이전 기록이다. [원격 Branch](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/feature/ai-multi-agent-integration)에서 해당 commit을 checkout한다. 이 상태 갱신을 포함한 후속 문서는 로컬 미커밋으로 보존하며 재Commit/Push하지 않았다.

강신영님 및 BRAINSTORM #06 전달 자료는 [Frontend 실행·API·게시 인계](docs/multi-agent-integration/evidence/v27-handover/EXECUTOR_FRONTEND_HANDOVER.md) 한 문서에 정리한다. [통합 보고서](docs/multi-agent-integration/SPRINT02_IMPLEMENTATION_REPORT_20261207_v0.1.md)는 실제 업무 증거와 승인 경계를 유지한다.

- 로컬 branch `feature/ai-multi-agent-integration`, HEAD `31f0501d5ec910eb5283b518d8107d46458c52c9`. Agent 소스는 로컬에 있으나 대부분 untracked이며 이 HEAD에 포함되지 않는다. 중앙 확인상 원격 integration branch 미게시; 이번 직접 원격 조회는 인증 불가로 완료하지 못했다. 사용자 제공 최신 main은 `fb8a846ba473ba1e15b145883145fc4e97ffeb97`이다. 현재 HEAD만 checkout해서 동일 실행을 기대하면 안 된다.
- 현재 장기 실행 가능한 8010 factory는 `integration.service_business_preflight:from_env`: 실제 Backend B04 Reader 연결만 수행한다. 전체 Producer–Estimator 업무 Executor 연결 완료가 아니다. G03는 차단되며 사람 승인 API가 아니다.
- 저장소 루트의 `agent-service`를 Working Directory로 사용한다. 별도 승인 환경에 [고정 의존성](agent-service/integration/requirements-preflight.txt)을 준비하고 `python -B -m uvicorn integration.service_business_preflight:from_env --factory --host 127.0.0.1 --port 8010 --no-access-log`로 실행한다. 필수 process env와 frontend paired launch는 위 인계문서 참조. [.env.example](agent-service/integration/.env.example)은 비밀값 없는 템플릿이며 자동 로드되지 않는다.
- RAG 복구와 POL-01/POL-02 실제 검색 검증 완료. PRJ-001 planning/revision3, Option A Plan Version1 실제 저장·재조회 완료, 사람 Plan Review 대기. 견적/최종승인 미실행. Frontend 패치 미적용, 5173 E2E NOT_TESTED. 통합 상태 REVIEW_REQUIRED.
- 게시 승인 대상은 [정확한 stage 파일 목록](docs/multi-agent-integration/evidence/v29/frontend-stage-manifest.txt). DAY06 사용자 승인으로108경로를 확인했고 변경 없는 tracked OpenAPI1개를 제외한107개 파일을 Stage했다. 위 HEAD·untracked 설명은 게시 전 기준 기록이다. 게시 후 실행 기준은 이 문서를 포함한 Integration commit이며 최종 원격 SHA 대조 결과를 따른다. main으로 임의 rebase/merge하지 않는다.

### V3.2 Frontend actual HTTP evidence

Approved lock-only npm ci completed (180 packages); build PASS, no lock version changes. Existing frontend now exposes `/agent-log/reader-preflight`. Actual 5173 -> 8010 / 8000: B04 200, G01 202, G02 200, result 200, B17 200. Run `run_a133580cef45461c9817f055885bbe76` is process-local Reader preflight, not a business execution run. G02 status is `failed` with `WORKFLOW_REVIEW_REQUIRED`; result is a review boundary, NOT completed business work.

B17 uses the document-version resource `DOC-35aeb5273f3b467a8ef678f3b37bfb10`, not the EST logical target. An initial EST-path 404 was corrected against the existing Backend adapter contract. Actual amount/version/hash match the preserved approved estimate. PRJ-001 remains estimating/revision4. Secrets stay server-process-only; new business writes=0.

HTTP evidence: `docs/multi-agent-integration/evidence/v32-frontend/live-http-results.json`. Browser click/screenshot E2E is pending: browser host unavailable and unrelated existing Chrome window access rejected by automatic approval review. Requested a dedicated local Frontend window. Full Frontend E2E is NOT_TESTED. These frontend source changes remain local/unpublished after f4f1d11.

## V3.2 final readonly service connection ? 2026-12-08

Current 8010 explicitly selects `integration.service_final_readonly:from_env`; the original B04 Reader factory remains available unchanged. Current 5173 selects `P2_PREFLIGHT_SCOPE_MODE=final_readonly`. New scope is `PRJ-001-FINAL-READONLY-DIAGNOSTIC-NO-BUSINESS-EXECUTION`; input mode is `FRESH-GET-BASELINE-CHECK-THEN-LOCAL-SNAPSHOT-REPLAY`. No automatic fallback or full business execution claim.

Actual TCP diagnostic and actual Backend B04/B17/B21/B16 GETs PASS: latest project/estimate/approval match the preserved baseline and estimate list. Existing PM dispatches local Verification, Negotiator and Finance handoff functions, returning REVIEW_REQUIRED. Historical Communication/Producer/Estimator receipts and Plan/policy/B18 evidence are reused, not freshly executed. Sequential reads are not an atomic snapshot.

Actual 5173 -> 8010/8000 run `run_1d3d324173814f64bfd06406ac92aa86`: B04 200, G01 202, G02 200, result 200, B17 200. Project estimating/revision4, Estimate Version1/hash unchanged, total KRW4,912,600. Existing B20 record matches. Facade human_approval=false means this execution grants no approval; it does not negate the stored approved B20. Backend writes=0, paid calls=0, tokens persisted=false.

New scoped tests: service factory 4 methods PASS (in-process transport, separate from real HTTP evidence); Frontend display 3 checks PASS; explicit mode 9 assertions PASS; final-mode build PASS. Do not add these counts to the original 88 whole cases or repeat prior suites. G02 failed/human_review_boundary and allowed error codes are now displayed with request/observed revision and bound document tuple. Browser click/render E2E remains NOT_TESTED pending the dedicated local window; no screenshot evidence is claimed.

Evidence: `evidence/v32-flow/live-service-result.json`, `paired-final-http-results.json`; `evidence/v32-frontend/display-check-results.json`, `mode-check-results.json`, `build-final-mode.log`. These changes are local after published f4f1d11, with no additional Stage/Commit/Push. Full seven-agent live business E2E, durable Run/Event, original Negotiator/Finance live business adapters and actual customer/financial stages remain incomplete.


## V3.6 최종 추가 — 2026-12-08

목적: 승인된 FE-FIX-01~03 마감 및 공식 FE-R 매핑. 기존 6개 최소 패치와 미커밋 변경을 보존했고 추가 제품 수정은 없다. 원인/수정: Header route 매핑 누락, 문서/Approval 상태 혼용 및 run 응답 Projection 누락을 기존 패치로 해결했다. 실제 시험: 공식 FE-R PASS11, REVIEW_REQUIRED2(04/05 브라우저 오류 렌더링 미검증); 격리 proxy 오류2건 PASS, Lint exit0, 동일소스 Build PASS 재사용. 재현/Expected/Observed/Evidence는 FE_R01_13_FINAL.md에 기록했다. 기존 디자인·PRJ-001·견적v1/4,912,600원/hash/B20 및 기존6캡처 보존. 전체7-Agent live REVIEW_REQUIRED, 새 B18/업무 쓰기/유료LLM 없음. Runtime5173/8000/8010 유지. Stage/Commit/Push는 미실행, 별도 승인 대기.
# Isolated release candidate — STEP02 (2026-12-08)

Pinned Main `0d2fcdbce97a7cf49b9746dea494cdac114427c3` + Integration Freeze `244164a5665069cebaeb45ee238b8ab827ed07b7`. This working tree is an **uncommitted candidate**. PR #9 setup guidance and instructor tests below are preserved; they do not authorize shared DB changes or Analytics activation.

See [single-repository reproduction](docs/multi-agent-integration/release/REPRODUCTION.md), [focused evidence](docs/multi-agent-integration/release/FOCUSED_RESULTS.json), and [closing report](docs/multi-agent-integration/V34_CLOSING_REPORT_20261208.md). Bundled Negotiator/Finance Mock execution and recorded Snapshot preparation are verified. V0.16 live Backend compatibility and full seven-agent business E2E remain unverified; no presentation service was replaced.
