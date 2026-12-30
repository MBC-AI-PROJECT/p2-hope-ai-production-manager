<div align="center">

<img src="frontend/readme-review/v0.3/docs/readme-draft-assets/01-cover.png" alt="TEAM HOPE — MY AI OFFICE, V0.2 original editorial cover concept reused in V0.3" width="100%" />

# AI PRODUCTION MANAGER

**영상 제작 회사의 운영 업무를 AI Project Manager와 함께 관리하는 웹서비스**

ONE HUMAN. ONE AI PROJECT MANAGER. SIX SPECIALIZED AI AGENTS. ONE COMPANY.

**TEAM HOPE · 강신영 · 이진욱 · 김형석**  
MBC AI 데이터 저널리즘 PROJECT 2 · 2026.12.01–12.11

[![React](https://img.shields.io/badge/React-19-45695e)](https://react.dev/) [![TypeScript](https://img.shields.io/badge/TypeScript-6-45695e)](https://www.typescriptlang.org/) [![FastAPI](https://img.shields.io/badge/FastAPI-Python-45695e)](https://fastapi.tiangolo.com/) [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-45695e)](https://www.postgresql.org/)

[GitHub Source](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager) · [공식 프로젝트 문서](https://drive.google.com/drive/folders/12i2kVbPpF05v0bwA6YI27f8qarDOxVdR) · [Quick Start](#16-installation--quick-start) · [최종 산출물](#19-data-journalism--final-deliverables)

</div>

> **README · PROFESSIONAL EDITORIAL PORTFOLIO · V0.3 웹 검토본의 구성 적용 · 2026.12.10 (KST)**  
> 기준 Main: [`7b86be9ad120435f7a710e2757f769f2222f3b2e`](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/7b86be9ad120435f7a710e2757f769f2222f3b2e) · [PR #20](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/20) · [Main CI SUCCESS](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/actions/runs/48514605104). 소스 병합과 CI 성공은 실제 업무 E2E 성공과 별개다.
> 12/10 STEP37~39 담당자 검증 보고: 공동 Supabase Office Migration 0007, 로그인·문의 등록·관리자 조회 등 선별 시험 PASS. 화면 증거의 Dashboard 프로젝트 16건·DB 프로젝트 16건 및 메시지 6건 표시를 확인했다. 최초 Live R1은 FAIL, Hotfix 이후 재시험은 Provider 응답 수신 보고이나 최종 업무 결과 NOT VERIFIED. PR #20의 Controlled Multi-Run과 복구 지원 소스는 Main에 병합되었다. 전체 7-Agent Live E2E 및 최종 공동 검증은 REVIEW_REQUIRED. 아래 UI 이미지는 개념 시안이며 실제 최신 화면이 아니다.
> [기존 대표 README 전체 기록](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/7b86be9ad120435f7a710e2757f769f2222f3b2e/README.md) · [V0.3 원본 웹페이지 HTML(파일 보기)](frontend/readme-review/v0.3/index.html) · [원본 검토용 README](frontend/readme-review/v0.3/README.md). 기존 실행 이력과 상세 설치 가이드는 이전 커밋 링크에 보존했다.

<sub>**PART 01  /  THE PRODUCT**</sub>

## 01. Project Cover

### THE PROBLEM — 촬영을 만드는 사람들의 시간

촬영이 끝나도 제작자의 일은 끝나지 않는다. 고객의 문의에 답하고, 일정을 맞추고, 견적을 다시 작성하고, 승인과 납품, 입금 여부를 확인해야 한다. 창작에 집중하고 싶지만 하루의 많은 시간이 이런 관리 업무에 쓰인다.

우리는 이 익숙한 문제에서 출발했다. 기획과 제작을 위해 모인 사람이 관리 업무 때문에 창작에 쓸 시간을 잃지 않으면 좋겠다고 생각했다. 여러 AI 직원에게 일일이 설명하지 않아도, 한 명의 AI Project Manager에게 일을 맡기고 필요한 결과를 보고받는 사무실을 상상했다. 복잡한 기술은 내부에서 일하고, 사람에게는 다음에 해야 할 일이 분명하게 보이는 서비스. **MY AI OFFICE**라는 이름에는 그 생각이 담겨 있다.

**SIMPLE OUTSIDE. INTELLIGENT INSIDE. HUMAN-IN-THE-LOOP.**

### 한눈에 보는 프로젝트

| 우리가 만든 것 | 우리가 확인한 것 | 아직 확인할 것 |
| --- | --- | --- |
| 고객·관리자 업무 공간, AI PM, 전문 직무 6개와 Backend API | FE·BE·AI Main 통합, CI SUCCESS; 공동 Supabase Office 선별 기능 PASS(담당자 보고), 기존 실제 견적·내부 승인 조회 | 실제 OpenAI R1 최종 업무 결과, 전체 업무 E2E·독립 QA |

**읽는 순서:** 제품을 보고 싶다면 [Service Demonstration](#03-service-demonstration), 기술을 이해하고 싶다면 [System Architecture](#06-system-architecture), 직접 실행하려면 [Quick Start](#16-installation--quick-start), 성과와 한계를 확인하려면 [QA](#15-test--quality-assurance)로 이동한다.

### Contents

| PART | CONTENTS |
| --- | --- |
| 01 — The Product | [01. Cover](#01-project-cover) · [02. Overview](#02-project-overview) · [03. Demonstration](#03-service-demonstration) · [04. Workflow](#04-business-workflow) |
| 02 — The Technology | [05. AI Organization](#05-ai-organization) · [06. Architecture](#06-system-architecture) · [07. Stack](#07-tech-stack--technical-decisions) · [08. Frontend](#08-uiux--frontend) · [09. Backend](#09-database--backend) · [10. AI Engineering](#10-ai-engineering) · [11. Data & RAG](#11-data--rag) · [12. Research](#12-bert--llm--hybrid-research) |
| 03 — The Development | [13. History](#13-project-development-history) · [14. Troubleshooting](#14-troubleshooting) · [15. QA](#15-test--quality-assurance) |
| 04 — Getting Started | [16. Quick Start](#16-installation--quick-start) · [17. Repository](#17-repository-structure) |
| 05 — Team & Deliverables | [18. Team](#18-team--contributions) · [19. Deliverables](#19-data-journalism--final-deliverables) · [20. Roadmap](#20-limitations--roadmap) |

---

## 02. Project Overview

### THE IDEA — 관리 업무를 하나의 프로젝트로

소규모 제작사는 한 사람이 여러 역할을 맡는 경우가 있다. 문의 내용은 메일에, 견적은 스프레드시트에, 결정 사항은 메시지에 흩어지기 쉽다. 수정 견적과 최신 승인본을 구분하거나, 누락된 조건을 다시 확인하는 일도 사람의 기억에 의존한다. AI PRODUCTION MANAGER는 이 업무를 하나의 프로젝트 문맥에 모으려는 시도다.

| 기존 업무 방식 | 우리가 지향하는 방식 |
| --- | --- |
| 메일과 메시지를 오가며 요구사항 확인 | 문의에서 필요한 조건과 부족한 정보 추출 |
| 매번 제작 계획과 견적 항목을 새로 작성 | 정책·단가 근거를 찾아 초안 구성 |
| 금액과 문서 버전을 사람이 반복 확인 | Backend의 계산·검증·버전 관리 |
| 승인·수정 여부를 개별 대화에서 확인 | 최신 문서와 명시적 승인 근거 연결 |
| 각 기능을 직접 찾아 실행 | 한 명의 AI PM을 통한 업무 지시와 보고 |

영상 생성·자동 편집 프로그램을 만드는 것이 아니다. 영상이 만들어지기 전과 후의 **사람, 정보, 결정, 돈의 흐름을 연결하는 업무 시스템**이다. 시간 절감률과 상용 서비스 효과는 아직 실측·검증되지 않았다.

**핵심 원칙:** AI는 분석하고 제안한다. Backend는 계산하고 검증한다. 최종 결정은 사람이 내린다.

기획 기준: [MASTER PLAN V0.3](https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit) · [PRODUCT REDESIGN V1.0](https://docs.google.com/document/d/10UCkoRl3G6aJCQMnBtQpEMp-bzEKoTFc/edit). V0.4는 승인 확인 전 공식 기준을 대체하지 않는다.

## 03. Service Demonstration

### THE DESIGN — 처음 방문한 고객부터 관리자의 결정까지

좋은 업무 시스템은 처음 방문한 고객에게 기술 구조를 설명하라고 요구하지 않는다. 고객은 필요한 영상을 이야기하고, 관리자는 무엇을 확인해야 할지 알 수 있어야 한다. 아래 네 화면은 그 경험을 설명하는 **CONCEPT MOCKUP — NOT LIVE**다. 실제 Main의 화면 캡처가 아니며 문의·계정·보고 문구는 합성 시안이다.

### 03.1 Public Home — 첫 만남

![공개 홈페이지 임시 디자인 시안](frontend/readme-review/v0.3/docs/readme-draft-assets/05-public-home-mock.png)

고객이 회사와 서비스를 이해하고 문의를 시작하는 공간. 처음부터 기술 용어를 보여주기보다 제작 의도를 전달할 수 있도록 한다. Main에는 `PublicHome` 경로가 있다. 외부 운영 배포 완료를 뜻하지 않는다.

### 03.2 CLIENT — 제작을 요청하는 사람

![CLIENT 제작 문의 임시 디자인 시안](frontend/readme-review/v0.3/docs/readme-draft-assets/06-client-mock.png)

프로젝트 제목과 제작 요청을 남기고 본인의 프로젝트를 확인한다. 일정과 예산이 미정이어도 문의할 수 있다. 고객별 접근 제한은 서버의 인증·권한 확인에 의존하며, 문서 공개 및 고객 회신의 전체 연결은 검증 대기다.

### 03.3 ADMIN — 일을 관리하는 사람

![ADMIN 고객 상담 임시 디자인 시안](frontend/readme-review/v0.3/docs/readme-draft-assets/07-admin-mock.png)

고객의 원문과 프로젝트를 확인하고 AI PM에게 할 일을 전달한다. 업무 지시와 고객 문의를 구분한다. STEP37에서 고객 문의 등록 및 관리자의 조회·권한 경계를 실제 환경에서 선별 검증했다는 담당자 보고가 있다.

### 03.4 AI Project Manager — 사람과 AI의 대화

![AI PM 업무 보고 임시 디자인 시안](frontend/readme-review/v0.3/docs/readme-draft-assets/08-pm-mock.png)

관리자는 "고객 문의를 분석하고 부족한 정보를 정리해 줘"라고 요청한다. PM은 허용된 명령 범위에서 전문 직무에 업무를 연결하고 검토용 보고서를 제공한다. AI의 내부 보고는 고객에게 보내는 문서나 실제 업무 승인이 아니다.

### 03.5 기존 실제 확인 사례 — 견적과 내부 승인

12월 8일 Reader Preflight의 지정 브라우저 검증 기록에는 실제 조회 견적 **4,912,600원**, 문서 `draft`, 별도 내부 Approval `approved`(version 1)가 남아 있다. 현재 run의 Handoff는 읽기 전용이며 전체 7-Agent Live 업무 완주가 아니다.

[기존 실제 캡처 4종 및 검증 보고서](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/48fac303523cfbd2bc7974b5d1e218b1847e3568/docs/multi-agent-integration/evidence/v35-closing) — 기존 저장소 증거를 재사용할 후보. 이번 초안에서 실제 이미지 픽셀과 최신 화면은 재검증하지 않았다.

### 실제 화면 확보 및 공개 검토 (DAY08)

| 화면 | 적용 기준 | 상태 |
|---|---|---|
| Public Home / CLIENT / ADMIN / AI PM | STEP39 실제 내부 캡처 9장 확인. Dashboard 프로젝트 16건, 메시지 6건; DB 프로젝트 16건 표시 일치 | 공개용 이미지 별도 검토 전 원본 미게시. AI PM 준비 화면은 실행 성공 증거 아님 |
| 기존 Reader Preflight / 견적 / 승인 / 업무 전달 | [12/8 실제 조회 캡처 및 결과](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/docs/multi-agent-integration/evidence/v35-closing/FINAL_RESULT.md) | 기존 범위의 기록, 최신 Office와 혼용 금지 |
| 정적 Dashboard 분석 | STEP 10-A 정적 JSON 결과와 승인 Analytics API 조회 결과 구분 | 12/8 검증 근거 재사용; 최신 화면 대기 |

Mockup 4종은 V0.3 원본 그대로 유지한다. 실제 화면과 혼동하지 않도록 NOT LIVE 표기를 유지한다. STEP39 캡처는 내부 증거이므로 신규 원본과 내부 식별자는 이 공개 README에 포함하지 않는다. 표시 건수 일치는 권한·데이터 경로의 독립 검증이나 전체 E2E 성공을 뜻하지 않는다.

## 04. Business Workflow

아래는 제품의 전체 목표 업무 흐름(TO-BE)이다. 실제 Office R1의 첫 목표는 **고객 문의 저장 → 관리자 확인 → AI PM 분석 → 내부 보고**까지이며 이후 업무는 연결·검증 범위를 따로 확인해야 한다.

```mermaid
flowchart TD
    A[고객 제작 문의] --> B[프로젝트 및 원문 저장]
    B --> C[AI PM 업무 지시]
    C --> D[Communication 요구사항 분석]
    D --> E{필수 정보 충분?}
    E -->|부족| F[추가 질문 초안]
    F --> G[사람 검토 및 별도 전달 승인]
    G --> H[고객 회신]
    H --> D
    E -->|충분| I[Producer 제작 계획 및 RAG]
    I --> J[Estimator 항목 제안]
    J --> K[Backend 계산 및 검증]
    K --> L{내부 승인}
    L -->|반려 또는 수정| J
    L -->|승인| M[별도 전달 승인 및 모의 전달]
    M --> N{고객의 명시적 수락?}
    N -->|질문 또는 수정| D
    N -->|무응답 또는 조건부| O[대기 또는 확인 요청]
    O --> N
    N -->|거절| P[사람의 보류 또는 취소]
    N -->|명시적 수락| Q[사람 확인 및 계약 기록]
    Q --> R[선금 조건 확인 및 제작]
    R --> S[납품 확인]
    S --> T[Finance 인보이스 초안]
    T --> U[Backend 검증 및 사람 승인]
    U --> V[확인 지급 및 정산 조건 검토]
```

고객의 침묵은 동의가 아니다. 조건부 승인은 명시적 수락이 아니다. 새 견적 버전은 재검증과 재승인이 필요하다. 입금은 확인된 것만 합산하며 선금을 두 번 차감하지 않는다. 수업용 P0는 실제 금융 거래·세금계산서 발행·외부 발송을 수행하지 않는다.

---

<sub>**PART 02  /  THE TECHNOLOGY**</sub>

## 05. AI Organization

![Main PM과 전문 AI 직무 6개 시스템 맵 — 설계 개념도](frontend/readme-review/v0.3/docs/readme-draft-assets/02-system-map.png)

실제 제작 현장에서 PM이 촬영감독, 프로듀서, 회계 담당자와 협업하듯, AI 조직도 한 명의 PM이 모든 전문 지식을 흉내 내기보다 역할마다 입력과 출력, 권한과 중단 조건을 나누었다. 이 구조는 7개의 독립 모델이나 서버를 의미하지 않는다.

| AI 직무 | 입력 → 출력 | 허용 업무와 경계 |
| --- | --- | --- |
| Main AI Project Manager | 사람의 명령·프로젝트 → 업무 분류·배정·보고 | 허용된 실행 경로, 상태·중단 관리. 자기 승인 금지 |
| Communication | 고객 원문 → 요구사항·누락·질문 초안 | 원문과 프로젝트 조회, 초안. 명시적 수락 대신 확정 금지 |
| Producer | 요구사항·근거 → 제작 계획·인력·장비 | RAG·정책 조회. 실제 인력 예약 금지 |
| Estimator | 계획·단가 → 견적 항목과 계산 요청 | 단가 및 계산 API. 임의 금액 확정 금지 |
| Negotiator | 수정 조건·견적 → 변경안·확인 질문 | 새 버전 제안. 자동 할인·계약 체결 금지 |
| Verification | 문서·근거·서버 검증 → 오류 설명 | 실패 규칙 무효화 금지 |
| Finance | 계약·납품·확인 지급 → 인보이스 초안 | 청구 조건과 지급 조회. 실제 청구·송금·입금 확인 금지 |

7개 직무의 소스 통합은 확인했으나 7-Agent Live 전체 업무 시험은 `REVIEW_REQUIRED`다. 기존 Verification·Negotiator·Finance의 읽기 전용 Handoff를 실제 계약·청구 실행과 구분한다.

## 06. System Architecture

### THE ENGINEERING — 세 사람이 하나의 시스템을 만들다

사용자에게는 하나의 사무실처럼 보여야 하지만 내부에는 서로 다른 책임이 있다. Frontend는 사람이 일을 맡기는 창구, Backend는 정확한 업무 기록, AI는 요청을 이해하고 정리하는 동료다. 각자의 구현이 같은 계약을 바라볼 때 비로소 서비스가 된다.

### AS-IS — Office 통합 구조

```mermaid
flowchart LR
    C[CLIENT Browser] --> FE[React / Vite]
    H[ADMIN Browser] --> FE
    FE -->|same-origin proxy| BE[FastAPI Backend]
    BE -->|Office session / scope| DB[(PostgreSQL)]
    BE -->|PM Gateway / signed delegation| PM[Agent Service]
    PM --> RT[Command Router / Context]
    RT --> AG[Specialist Runtime]
    AG -->|Scoped Office Reader| BE
    AG -.->|explicit Live mode| LLM[OpenAI API]
    BE --> RAG[Policy RAG / Search]
    PM -->|run report| BE
```

구현 및 계약 구조를 요약한 도식이다. 모든 화살표의 결합 환경 실행이 확인된 것은 아니다. [Hosted Office PR #17](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/17) 및 [Migration 0007 가이드](docs/step37-office-supabase.md) 참조. 실제 0007 적용과 세 포트 연결·선별 업무 PASS는 담당자 검증 보고이며, 최초 Live R1 FAIL, Hotfix 재시험 최종 업무 결과 NOT VERIFIED다. 기존 Reader Preflight는 읽기 전용 진단 경로다.

### Office PM Sequence — 요청 접수와 보고의 분리

```mermaid
sequenceDiagram
    actor A as ADMIN
    participant F as Frontend
    participant B as Backend PM Gateway
    participant P as Agent PM
    participant R as Office Reader
    A->>F: 프로젝트 및 문의 선택 후 명령 입력
    F->>B: PM 업무 요청
    B->>B: Session / CSRF / Revision / Scope 검사
    B->>P: POST commands + signed delegation
    P-->>B: 202 Accepted, run_id
    P->>R: 제한된 프로젝트 및 메시지 조회
    R-->>P: 현재 문맥 및 원문
    P->>P: 분석 / 구조화 / 검토 경계 적용
    F->>B: Run polling
    B->>P: GET run
    P-->>B: 상태 및 내부 report
    B->>B: Schema / ID / Run ownership 검증
    B-->>F: 내부 보고 또는 오류
    F-->>A: 사람 검토 대기
```

HTTP 202는 업무 접수이며 HTTP 200은 상태 조회 성공이다. `REVIEW_REQUIRED`·`BLOCKED`·`OUTCOME_UNKNOWN`을 업무 완료로 표현하지 않는다.

### Deployment map — 환경별 구분

| 환경 | 포트 및 상태 |
| --- | --- |
| **DAY08 실제 통합 환경** | FE HTTPS 5176 / FastAPI 8003 / AI 8012 / 공동 Supabase / `openai_live` (승인된 실행 환경); 실제 연결과 선별 시험 보고, 전체 Live 업무 결과 미확인 |
| 기존 발표 환경 | FE 5173 / BE 8000 / Agent 8010 — 과거 Reader Preflight |
| Office 격리 후보 | FE 5174 / BE 8002 / 별도 TEST PostgreSQL — 이전 검증 환경 |
| DAY07 Live 통합 인계 | FE 5175 / BE 8003 / Agent 8012 — 수신 PC 통합용 기록, 최신 Live R1 미검증 |
| 공동 Supabase | Migration 0007 적용 및 전용 Runtime Role/RLS 확인 보고; 운영 배포·백업 복원은 별도 검증 |

포트는 환경별 기록이다. 실제 실행은 §16의 모드별 안내를 따른다.

## 07. Tech Stack & Technical Decisions

| Layer | 기술 및 선언 버전 | 선택 이유 |
| --- | --- | --- |
| Frontend | React ^19.3.1, TypeScript ~6.0.3 | 화면 재사용 및 데이터 계약의 타입 안정성 |
| UI / Build | Tailwind CSS ^4.3.5, Vite ^8.4.0 | 공통 디자인 및 빠른 개발 피드백 |
| Routing / State | React Router ^7.18.7, TanStack Query ^5.108.4 | 역할별 화면 이동과 서버 상태 구분 |
| Backend | Python 3.12.10(개발 기록), FastAPI 0.165.0, Uvicorn 0.55.0 | 명확한 HTTP 계약 및 Python 기반 AI 연동 |
| Validation | Pydantic 2.14.4, JSON Schema 4.25.1 | 구조화 응답과 오류 경계 검증 |
| Data | PostgreSQL / Supabase, SQLAlchemy 2.1.9, Psycopg 3.3.9, Alembic 1.20.1 | 관계·트랜잭션·문서 버전 및 공통 데이터 관리 |
| RAG | sentence-transformers 6.3.0, FAISS CPU 1.16.0, Transformers 5.25.0 | 고정 모델·근거 검색 실험 |
| AI | OpenAI SDK 3.62.2(Agent 인계 기록), 명시적 Live/Fake Adapter | 분석과 업무 실행 분리, 실패 출처 추적 |
| QA | pytest 9.2.0, Node test, ESLint, GitHub CI | 계약과 회귀·통합 검사 |

버전은 [Frontend package.json](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/frontend/package.json), [Backend requirements](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/requirements.txt), [RAG requirements](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/requirements-rag.txt), Agent 실행 문서의 선언·기록 기준이다. 새 환경 설치 및 FE lockfile 정확한 버전은 최종 검토 항목이다.

기술 선택에서 가장 중요한 것은 기능 수가 아니라 책임의 경계였다. LLM에게 총액을 계산하게 하는 대신 Backend 계산을 사용하고, 직접 DB 접근 대신 제한된 API를 사용했다. 초기 SQLite·Chroma·Gemini·n8n 등은 검토 후보였으며 현재 사용 사실로 기입하지 않는다. 선택 대안의 상세 비교·결정 일시는 팀 기술 문서를 추가 대조한다.

## 08. UI/UX & Frontend

공개 홈은 진입을, CLIENT는 본인의 문의와 프로젝트를, ADMIN은 업무 판단과 AI PM의 보고를 중심으로 구성한다. 사용자가 기술 내부 구조를 몰라도 다음에 할 일을 찾을 수 있는 것이 목표다.

```mermaid
flowchart TD
    HOME[Public Home /] --> CLIENT[CLIENT /client/*]
    HOME --> ADMIN[ADMIN /admin]
    CLIENT --> INQ[제작 문의 / 내 프로젝트]
    CLIENT --> MSG[메시지 / 문서]
    ADMIN --> DASH[Dashboard /dashboard]
    ADMIN --> INBOX[Inbox /inbox]
    ADMIN --> PRJ[Projects /projects]
    ADMIN --> PM[AI PM /admin/manager]
    ADMIN --> CENTER[Admin Center /admin/center]
    PRJ --> EST[Estimates /estimates]
    EST --> APR[Approvals /approvals]
    PRJ --> INV[Invoices /invoices]
    CENTER --> LOG[Agent Log /agent-log]
```

위 Sitemap은 `frontend/src/app/router.tsx`에서 확인한 주요 라우트와 개편 사용자 흐름의 요약이다. 화면 간 실제 메뉴 연결은 최신 실행에서 재확인한다. `VITE_OFFICE_CANDIDATE`에 따라 Office 후보와 기존 UI가 분기하며, 기존 Mock 화면을 Live로 표시하지 않는다.

- [Frontend 설계 문서](https://drive.google.com/drive/folders/1HfnZq5QyGdqhhBJzauz3Sq7aE4sF81Be): Sitemap, Wireframe, User Flow, Design System, API Mapping. 초기 설계와 최신 구현의 차이는 갱신 필요.
- [Frontend 개발일지 12/8](https://drive.google.com/file/d/1lz2hB-sFWwaOaySGIoRGliKyFCXaeMG8/view): Reader Preflight 오류 처리, Dashboard 분석, 화면 시험.
- [현재 router.tsx](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/frontend/src/app/router.tsx): 실제 경로 확인.

**임시 디자인 가이드(README 시안):** 차콜과 아이보리의 대비, 세이지 그린과 테라코타의 절제된 색, 편집 디자인의 여백과 영화 제작의 프레임 감각. 업무 중심의 자연스러운 한국어 문구. 위 Mockup의 색상·배치·카피는 제안이며 실제 제품 Design System을 변경하지 않았다.

### 기존 UI Design System과 개편 검수 기준

| 요소 | 기존 MVP 기준 또는 개편 목표 |
|---|---|
| 레이아웃 | 기존 240px Sidebar, 64px Header, 12-column grid, 380px Evidence panel |
| 화면 범위 | 기존 Desktop 목표 1440×900, 1280×720 / 1920×1080 검증 범위. 개편 최종 viewport 재검증 |
| 색상·글꼴·간격 | 기존 Tailwind v4 디자인 토큰·4px 간격 체계 재사용. 개편 최종 색상·글꼴·반응형은 실제 소스 확인 후 확정 |
| 컴포넌트 | 버튼·카드·테이블·폼·상태 패널 공통화. 오류 및 로딩·빈 목록 구분 |
| 사용자 언어 | 기술 용어 대신 다음 행동을 먼저 안내. 상세 Hash·Run ID·Revision은 기술 상세보기로 이동 |
| 안전한 상태 표현 | 시연, 읽기 전용, 초안, 추가 검토 필요를 실제 승인·처리 완료로 표시하지 않음 |
| 접근성 | 키보드·읽기 쉬운 대비·색상 외 상태 표시 목표. 전체 접근성 인증은 미실행 |

| 기술 표현 | 사용자 안내 |
|---|---|
| UI MOCK | 화면 시연 모드 |
| INTEGRATION DEMO | 데이터 연동 시연 모드 |
| REVIEW_REQUIRED | 추가 검토 필요 |
| PREPARED_READ_ONLY | 검토용 자료 준비 |
| CANDIDATE_ONLY | 초안 후보 준비 |

자료: [Design System](https://docs.google.com/document/d/190AEXKnlvZkQKs-UsBqdzQbvtBswNYpr8F1hzI7Dvcw/edit) · [Wireframe](https://docs.google.com/document/d/1DwNXxhYjOaa7USLRvGr90oNwZnQw_N5Lw3ZtIHO8VGs/edit) · [User Flow](https://docs.google.com/document/d/1f3IBg-GW742kAcJ7MIdM5sdQMemZye-YjCuJp6Un0Ik/edit) · [화면설계서](https://docs.google.com/document/d/1IJWYqg40u1CxdRHSH3ewArQi9jetxFPlVN-uHWHDpws/edit). 모두 기존 설계 기준이며 개편 실제 화면·디자인 변경과 대조한다.

## 09. Database & Backend

Backend는 저장과 계산, 권한·문서 상태의 기준이다. 고객 요청이 바뀌어도 기존 이메일 원장과 새 Office 메시지의 출처를 섞지 않고, 승인된 버전과 현재 버전을 구분하는 것이 중요하다.

### Office ERD — 기존 후보 관계도와 Migration 0007

![Office 후보 데이터 관계도 — 실제 운영 DB 전체 ERD 아님](frontend/readme-review/v0.3/docs/readme-draft-assets/04-office-erd.png)

```mermaid
erDiagram
    CLIENT o|--o{ ACCOUNT : optional_client
    ACCOUNT ||--o{ SESSION : authenticates
    ACCOUNT ||--o{ MESSAGE : authors
    PROJECT ||--o{ MESSAGE : contains
    CLIENT {
        text id PK
    }
    PROJECT {
        text id PK
    }
    ACCOUNT {
        text id PK
        text role
        text client_id FK
        bytea salt
        bytea verifier
    }
    SESSION {
        text digest PK
        text account_id FK
        timestamptz expires_at
    }
    MESSAGE {
        text message_id PK
        text project_id FK
        text author FK
        text body
        timestamptz created_at
        uuid request_key
        text request_hash
    }
```

근거: [기존 후보 SQL](backend/db/office_candidate.sql) 및 [Migration 0007 적용·권한 가이드](docs/step37-office-supabase.md). Office `account`, `session`, `message` 3개 테이블, 각각의 PK/FK와 `(author, request_key)` 유일 제약으로 중복 요청을 제어한다. 위 도식은 전체 DB ERD가 아니다. 공동 Supabase 0007 적용 및 최소 권한 검증은 담당자 보고이며 최신 전체 스키마·백업 복원·실제 운영 배포는 별도 확인한다.

### 업무 데이터 관계 — MASTER PLAN의 설계 목표

```mermaid
erDiagram
    CLIENT ||--o{ PROJECT : requests
    PROJECT ||--o{ DOCUMENT_VERSION : owns
    DOCUMENT_VERSION ||--o{ VALIDATION : validates
    DOCUMENT_VERSION ||--o{ APPROVAL : requests
    PROJECT ||--o{ ESTIMATE : versions
    ESTIMATE ||--o| CONTRACT : accepted_as
    CONTRACT ||--o{ PAYMENT : records
    CONTRACT ||--o{ DELIVERY : tracks
    CONTRACT ||--o{ INVOICE : generates
    PAYMENT ||--o{ PAYMENT_ALLOCATION : allocates
    INVOICE ||--o{ PAYMENT_ALLOCATION : reconciles
```

이 도식은 V0.3의 업무 관계를 단순화한 TO-BE 그림이다. 전체 실제 ERD는 [Backend ERD 패키지](https://drive.google.com/file/d/1y309tiNP-QJVNdWRzDCaetzefhdGWe-s/view)와 최신 Migration·DB introspection 대조 후 교체한다.

### 주요 API와 인증

| 경로 | 목적 | 권한/조건 |
| --- | --- | --- |
| `GET /api/v1/health` | Backend 상태 확인 | 기존 B41 |
| `POST /api/v1/office/login` | Office 로그인 | CLIENT/ADMIN 계정 |
| `POST /api/v1/office/inquiries` | 문의 저장 | CLIENT, 멱등 키 |
| `GET /api/v1/office/inquiries` | 문의 조회 | ADMIN |
| `GET /api/v1/office/projects/{project_id}/messages` | 프로젝트 메시지 | 세션 및 프로젝트 범위, Reader는 별도 서명 |
| `POST /api/v1/office/pm/commands` | PM 업무 접수 | ADMIN session/CSRF 및 프로젝트·메시지 검사 |
| `GET /api/v1/office/projects/{project_id}/pm/runs/{run_id}` | Run 상태 조회 | ADMIN/Run 소유권 |
| `POST /agent/v1/pm/commands` | Agent 업무 접수 | 서비스 Bearer 및 서명된 위임 |
| `GET /agent/v1/pm/runs/{run_id}` | Agent 결과 조회 | 동일 ADMIN·프로젝트 범위 |

상세 계약: [Backend Architecture V0.3](https://docs.google.com/document/d/1cZmouC2DAHpGnzhzKTROr-uFGu_oX6KCIsJygbbwUzY/edit) · [Agent API Contract](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/agent-service/pm_commands/API_CONTRACT.md).

권한은 CLIENT/ADMIN session과 기존 업무 API Reader·Operator·Approver·Agent 역할을 구분한다. 서명된 Reader는 선택한 프로젝트·메시지에 제한되며 최대 60초 유효하다. Backend만 Reader HMAC Key를 보유한다. 문서 버전·hash·revision·Idempotency Key가 일치하지 않으면 진행을 보류한다.

### 식별자와 데이터 규칙

| 식별자/필드 | 규칙·활용 |
|---|---|
| PRJ-001 | 기존 합성 프로젝트 식별 예시. 개편의 실제 생성 ID 형식은 최종 계약 확인 |
| DOC-* / EST-* | 문서 버전 ID와 견적 논리 대상 ID를 구분. B17은 문서 버전 참조 |
| APR-* / run_* | 승인 기록과 Reader 진단 실행 참조. 승인과 실행 성공은 별도 |
| revision / target_version | 변경 충돌 및 버전 관리. 수정의 새 버전 생성과 이전 이력 보존 |
| content_hash | 64자리 SHA-256 형식 문서 해시 연결. 해시 일치가 사람 승인 자체는 아님 |
| Idempotency-Key | 동일 요청 중복 처리 방지. 같은 키·다른 내용 충돌 처리 |
| 미정 날짜·예산 | 개편 선별 시험에서 null 보존, 임의 날짜/0원 생성 금지 |

### 기존 Business API — 개편 Office와 별도

`GET /api/v1/projects` (B03), `GET /api/v1/projects/{id}` (B04), `POST /api/v1/rag/search` (B12), `GET /api/v1/estimates/{id}` (B17), `GET /api/v1/approvals` (B21). [기존 v0.16 후보 OpenAPI](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/docs/openapi-v0.16-candidate.json). 실제 최신 계약의 호환성은 Backend 담당자가 검토한다. 승인·생성·수정 API는 읽기 시연에서 실행하지 않는다.

## 10. AI Engineering

좋은 AI Agent는 말을 그럴듯하게 만드는 모델만으로 완성되지 않는다. 어떤 데이터를 읽을 수 있는지, 어떤 도구를 호출할 수 있는지, 실패했을 때 어디서 멈춰야 하는지까지 설계해야 한다.

```mermaid
flowchart LR
    A[Instruction + IDs] --> B[Context and scope]
    B --> C[Command Router]
    C --> D[Specialist Runtime]
    D --> E[LLM Adapter / Tool Calling]
    E --> F[Structured Output]
    F --> G[Schema and semantic checks]
    G --> H{Allowed outcome?}
    H -->|Yes| I[Internal PM report]
    H -->|No| J[Blocked or review required]
    I --> K[Human review]
```

| 기술 | 이 프로젝트에서의 의미 |
| --- | --- |
| Harness Engineering | 모델 출력·도구·권한·시간 제한·오류를 제어하는 실행 환경 |
| Prompt Engineering | 직무별 목적, 금지 행위, 출력 형식, 누락 처리 정의 |
| Orchestration | PM이 명령을 분류하고 기존 전문 Agent를 재사용 |
| Tool Calling | 허용된 Backend API를 통해 조회·계산·검증 요청 |
| Structured Output | JSON Schema로 입력·응답·상태·대상 ID 및 교차 필드 검증 |
| Project Memory | 프로젝트와 메시지·revision에 연결된 문맥. 현재 Office Run은 process-local이며 재시작 복원 미구현 |
| Error Handling | 권한·스키마 불일치, 연결 실패, timeout, 결과 불명확 시 중단 |
| Human-in-the-loop | AI가 승인하지 않고 사람에게 검토할 근거와 다음 행동 제공 |

주요 파일: `pm_commands/router.py`, `context.py`, `office_bridge.py`, `office_reader_http.py`, `office_response.py`, `business_report.py`, `providers/openai_candidate.py`. 경로 존재는 확인했으며 함수별 호출 관계는 후속 코드 리뷰 대상이다.

실행 모드는 `deterministic_fake`와 `openai_live`를 명시적으로 구분한다. Live 실패를 Fake 성공으로 바꾸지 않는다. 이전 합성 문의 1건의 제한적 OpenAI 시험은 실제 모델 응답 기록이 있으나 Backend Mock 환경이었다. 최신 Office Live 전체 성공의 증거가 아니다.

[AI 기술 문서](https://drive.google.com/drive/folders/176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq) · [DAY07 AI 개발 마감](https://docs.google.com/document/d/1cJbO5aAfxcH7ijhkeF9PHbq9q7pGS5fQ4kUjbAXh76A/edit).

### REAL SERVICE MODE v1.1 — 개발자 보고 및 검증 구분

이전 Office HTTP Reader/Communication SDK Mock·격리 8 PASS 및 [PR #18 Hotfix](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/18)의 집중 9/9 PASS를 실제 Live E2E와 구분한다. 최초 실제 R1은 FAIL, Hotfix 재시험에서 Provider 응답은 수신했으나 최종 업무 결과는 NOT VERIFIED(담당자 보고). 추가 AI Runtime 집중·회귀 66/66 PASS 및 추가 유료 호출 0회는 팀 보고이며 전체 검증 합산 근거가 아니다. [PR #20](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/20)는 명시적 새 Run에 신규 Key, 불확실 POST 재전송에 기존 Key·payload 유지, GET 재조회, 이전/신규 결과 분리, 중복 클릭 차단을 소스에 반영했다. 최종 Live 업무 검증 및 7-Agent Live E2E는 별도 REVIEW_REQUIRED.

### Office Class / Module 관계 (설명용 개념도)

```mermaid
flowchart LR
    HTTP[PMHTTPApp] --> AUTH[OfficeAuthorizer]
    HTTP --> ROUTE[CommandRouter]
    ROUTE --> BRIDGE[OfficeBackendBridge]
    BRIDGE --> VALID[validate_response 함수]
    ROUTE --> COMM[CommunicationExecutor]
    HTTP --> MEM[MemoryRunStore]
```

STEP07의 책임을 설명하는 개념도이며 최신 클래스명·호출 관계의 완전한 실측 다이어그램이 아니다. PR #20의 Admin 세션별 Run 상태 관리 및 복구는 [변경 코드](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/20/files) 참조.

STEP07 클래스·함수 책임을 설명하기 위한 논리적 모듈 관계 초안이다. 입출력 시그니처·정확한 코드 호출 방향·상속 및 의존 관계는 최종 소스 검토 후 확정한다. 함수 중심 부분을 클래스 상속도로 만들어내지 않는다.

## 11. Data & RAG

![분석 기법 및 검증 흐름 개념도](frontend/readme-review/v0.3/docs/readme-draft-assets/09-analysis-methods.png)

데이터는 AI의 답변을 뒷받침하는 근거이자 실제 계산의 출발점이다. 수업용 데이터는 합성 업무 자료와 이용 조건을 확인한 공개 자료를 구분하고, 실제 고객 및 개인 사업 자료를 혼합하지 않는 것을 원칙으로 한다.

| 분석 기법 | 목적 | 검증 경계 |
| --- | --- | --- |
| 데이터 정제 및 구조 집계 | 파일·레코드의 판독, 중복, 누락 파악 | 원본과 정제본·제외 사유 분리 |
| 기술통계·비율 비교 | 품질과 데이터 구성 설명 | 분모·측정 범위 명시, 산업 전체로 일반화 금지 |
| Vector Search / RAG | 정책·제작 지식의 관련 근거 검색 | Source/Evidence ID 추적, 검색 점수는 사실 확률 아님 |
| 6-class 의도 분류 | 고객 응답 유형과 위험 오류 평가 | 합성 holdout test, 공식 가짜뉴스 탐지와 별개 |
| 규칙 검증·Fact-check | 수치·권한·문서 또는 기사 주장 확인 | 제품 QA와 기사 팩트체크 원장 분리 |

기존 검색 기록에는 BGE-M3/FAISS 기반 정책 검색과 근거 복구 시험이 포함되어 있다. 전체 Office RAG 연동은 최신 검증 대기다. `source_id`, `chunk_id` 등은 검색 결과를 원문과 연결하기 위한 참조이며, 실제 기사 생성·교차 검증·사람 승인과 동일하지 않다.

Backend 보고에는 공개 Reference 293건 및 별도 구조 집계가 존재한다. 데이터 저널리즘 최종 보고서에서 원천·라이선스·원본 행의 추가 확인이 필요하다고 명시한다.

### 데이터 수집·정제·분석

12/8 기준 RAW 처리 시도 318개, 성공한 고유 파일 213개, 판독 실패 91개, 제외 14개(정확 중복 13·보류 1). 성공한 파일의 문서 유형은 견적서 44, 인보이스 38, 예산서 20, 미분류 111개다. 분모는 성공 213개이며 전체 산업 분포를 대표하지 않는다. 공개 Reference 293건 및 승인된 운영 단가 20건은 별도 관리한다.

승인 Analytics 배치 STEP10A-20261208-V02 1건 및 지표 4건은 공동 Supabase에 반영하고 승인 후 전용 조회를 검증했다(12/8 보고서). 원본 파일명·개별 거래 금액·개인정보는 Analytics 적재 범위에서 제외했다. 과거 단가·운영 단가를 혼용하지 않는다. 정적 Dashboard 데이터와 DB/API 직접 조회, 실제 운영 정보를 각각 구분한다.

[데이터 재현 패키지](https://drive.google.com/file/d/1LIhKZwdsCxhSymwbYkstMYVFiIGyF89n/view) · [종합 분석 보고서](https://docs.google.com/document/d/1TN96cpPL3OT6wvaxbak6q5k5qguu_IZN7yReKg3Hrrk/edit) · [Analytics 승인·검증](https://docs.google.com/document/d/16cWDdvOQghhHGfZOMWbioNQwfGue6s41X-jrjdbeD-I/edit)

독립 RAG holdout 9질의 중 정답이 있는 6질의 Hit@1 5/6, 평균 Recall@5 0.75, 무정답 질의 3건 오반환 0건(기존 합성 정책 5개). 신규 공개 지식 후보 4건은 원문·버전·이용조건 및 팀 승인 전이며 실제 적재하지 않은 상태로 보고되었다. [후보 매핑](https://drive.google.com/file/d/1E7-0mskTGe3DgxkTYIPp6rcULv0WxmGH/view). 정책 업무 RAG와 RAG 기사 생성은 별개다.

## 12. BERT / LLM / Hybrid Research

![BERT LLM Hybrid 비교 연구 — 보고서 수치 기반](frontend/readme-review/v0.3/docs/readme-draft-assets/03-research.png)

고객의 답장을 분류하는 AI가 "조건을 확인한 뒤 승인하겠다"는 말을 "승인했다"고 해석하면 제작이 잘못 시작될 수 있다. 이 연구에서는 평균 정확도뿐 아니라 **업무상 위험한 오류**를 함께 비교했다.

- 연구 데이터: 합성 고객 응답 총 210건(개발 기록), 최종 Test 60건, 한국어·영어 각각 30건, 6개 클래스 각 10건.
- 클래스: question, unclear, revision_requested, conditional_acceptance, explicit_acceptance, rejected.
- BERT V1.0 checkpoint와 Validation threshold 0.50 고정. LLM 비교 모델은 보고서상 `gpt-6.2-sol`. 제품 Live R1의 모델 기록과 다른 실험이다.
- 평가: Accuracy, Macro Precision, Macro Recall, Macro-F1, 언어별 성능, 클래스별 오류, Confusion Matrix.

| 모델 | Accuracy | Macro Precision | Macro Recall | Macro-F1 | 조건부 → 명시적 오류 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BERT | 60.00% | 57.22% | 60.00% | 0.5606 | 4/10 |
| LLM Only | 98.33% | 98.48% | 98.33% | 0.9833 | 0/10 |
| Hybrid 응답 재사용 | 98.33% | 98.48% | 98.33% | 0.9833 | 0/10 |

```mermaid
flowchart LR
    A[Customer response] --> B[BERT classifier]
    B --> C{Fixed routing rule}
    C -->|Confidence ≥ 0.50| D[BERT result]
    C -->|Confidence < 0.50| E[Stored LLM result]
    D --> F[Human review / Backend gates]
    E --> F
```

**해석의 한계:** 고정 Confidence 0.50, BERT 17건·저장 LLM 응답 43건·추가 호출 0건(연구 원본 비교). Hybrid 수치는 저장 LLM 응답을 재사용한 결과이며 독립 Live Hybrid 비용·시간 절감 실증은 아니다. LLM/Hybrid는 명시적 수락을 unclear로 분류한 오류 1건이 보고됐다. 표본은 합성 데이터이므로 실제 고객 전체로 일반화할 수 없다.

**Confusion Matrix:** 원본 연구 브랜치의 평가 CSV·보고서에서 확인한다. 연구 원본과 일치하는 값만 사용하며 근거 없는 행렬을 만들지 않는다.

[최종 비교분석 V1.0](https://docs.google.com/document/d/17oySddw0xG4rfspNUBeYKkG8V8swkhty/edit) · [BERT 실험 Branch](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert). 독립 연구이며 제품 적용 및 강사 공식 가짜뉴스 탐지 대체 승인은 미확인이다.

---

<sub>**PART 03  /  THE DEVELOPMENT**</sub>

## 13. Project Development History

### THE CHALLENGE — 기능을 만드는 것에서 업무를 연결하는 것으로

각자의 화면과 API, AI Agent를 만들던 첫 며칠에는 자기 모듈이 제대로 작동하는지가 우선이었다. 그러나 한 사람의 업무를 처음부터 끝까지 따라가 보니, 개별 기능이 성공했다는 사실만으로는 부족했다. 읽기 전용 진단과 Mock 화면을 통해 확인한 한계를 바탕으로 12월 8~9일에 MY AI OFFICE 개편을 추진했다. 고객 문의에서 관리자 보고까지를 첫 연결 목표로 좁히고, 이후 업무는 검증된 범위부터 이어가기로 했다.

이 과정에서 중요한 것은 새 코드를 많이 쓰는 것보다 기존 기능을 보존하며 계약을 맞추는 일이었다.

| 일정 | 핵심 과정 |
| --- | --- |
| DAY01 · 12/1 | MASTER PLAN V0.3, 역할 분리, 업무 흐름 및 UI 설계 |
| DAY02 · 12/2 | 공통 환경·API 계약, Communication Agent 및 Backend 기반 |
| DAY03 · 12/3 | Producer·Estimator·RAG·PM 연결 준비 및 조회 통합 |
| DAY04 · 12/4 | 검증 역할, 견적 및 상태 처리, Frontend 연동 기록 |
| DAY05 · 12/7 | Negotiator·Finance, 공통 Runtime 및 Multi-Agent 통합 |
| DAY06 · 12/8 | PR #10 병합, 읽기 전용 발표 기준, BERT 비교 연구 |
| DAY07 · 12/9 | MY AI OFFICE 개편, Office PM Gateway, Live Adapter, PR #12 통합 |
| DAY08 · 12/10 | Hosted Office PR #17, R1 Hotfix PR #18, Controlled Multi-Run/Recovery PR #20 Main 병합; STEP37~39 선별 검증 보고 |
| 12/11 | 최종발표·제출 예정; 최종 공동 QA 및 시연 범위 확인 |

개발일지와 Git 이력의 주요 사건을 요약했다.

- [CHANGES.md — 실제 개발 이력](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/CHANGES.md)
- [PR #10](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/10) · [PR #12](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/12)
- [DAY06–07 중앙 PM 일지](https://docs.google.com/document/d/1Skv4kPS-cFd9kldV29es-vNqMtoZdmW4/edit) · [DAY07 Backend 일지](https://docs.google.com/document/d/1v203H9y2Frhc-g-u97sHQOEldU6_8w9f047o4OuEfdY/edit)

## 14. Troubleshooting

개발 중 가장 어려웠던 것은 AI를 호출하는 코드보다, 여러 시스템의 판단과 권한을 한 업무 흐름으로 연결하는 일이었다. 오류를 감추는 대신 재현하고, 해결된 범위와 아직 남은 문제를 구분했다.

| 문제 | 해결 방법 | 확인 범위 / 남은 한계 |
| --- | --- | --- |
| 개별 Agent 중심 개발과 실제 UX의 간격 | MY AI OFFICE로 개편, 첫 목표를 문의→PM 보고로 좁힘 | Main 코드 통합, 전체 RD18 미실행 |
| 이메일 문맥과 Office Message 계약 불일치 | 원문·project/message/revision을 결합한 Office Adapter | 격리 계약 및 실제 호출 일부 검증; Context 전달 일부 누락·최종 업무 결과 검증 대기 |
| 잘못된 APPROVED/SENT 응답을 정상으로 처리 | 전체 Schema, provenance 및 사람 검토 경계 검사 강화 | V3.4 독립 재시험에서 FIX VERIFIED — ISOLATED MOCK |
| FE 병합 충돌 12건 | 파일 단위 비교, 기존 UI와 최신 Office 및 분석 화면 보존 | PR #12 병합, Main CI SUCCESS |
| Reader 오류를 일반 오류로 표시 | 404·502 구분 및 B04 실패 시 진단 중지 | FE 개발일지의 테스트 응답 브라우저 검증 |
| PostgreSQL 임시 환경 재시작·수명 문제 | DB 소유 프로세스 분리와 reuse 실행기 설계 | 일부 격리 시험. 이후 임시 DB 유실 원인 미확인 |
| Live/Fake 실행 결과 혼동 위험 | 명시적 모드 및 응답 출처 검증, 자동 fallback 금지 | 최초 R1 FAIL; Hotfix 재시험 최종 업무 결과 NOT VERIFIED |
| 중복 실행 및 결과 혼동 | PR #20 신규 Run vs 기술적 재전송·GET 복구·이전 결과 분리 | 소스 병합 및 CI SUCCESS; 최종 통합 검증별도 |

참고: [AI 문제해결 및 회고 V1.0](https://docs.google.com/document/d/1ShtTns6trdxNKCQ8PfwYOJRTpRAtGDa0n953dK7OLIU/edit) · [Backend 문제해결 및 회고](https://docs.google.com/document/d/1if5TXs9S7CXdIUH9nINkmK-5F7gqmZUqZ60vWACwwUU/edit). 상세 사례의 원본 로그와 변경 파일을 최종 검토 때 연결한다.

## 15. Test & Quality Assurance

### THE EVIDENCE — 무엇을 확인했고, 어디서 멈췄는가

AI가 만든 그럴듯한 결과보다 재현할 수 있는 증거가 더 중요하다. 성공한 시험은 정확한 범위로 기록하고, 실패한 시험은 수정 이전의 이력으로 남긴다.

### 확인된 통합 기준과 독립 검증의 구분

| 검증 | 보고된 결과 | 의미 |
| --- | --- | --- |
| PR #12 / Main CI | MERGED / SUCCESS | 소스 통합 및 저장소 검사, 직접 재조회 |
| DAY07 Backend 회귀 | 255 PASS | 담당자 보고, 특정 개발 환경 |
| 최종 통합 Frontend | 7 PASS, Build/Lint PASS | 담당자 보고, 통합 후보 |
| Backend Live provenance | 1 PASS | 집중 시험 |
| AI R1 집중 검증 | 8 PASS | SDK Mock·격리 범위 |
| 명령·Schema·설정 | 5 PASS | 별도 실행 |
| STEP22 독립 FE/BE 격리 API·DB | 10 PASS | QA17 기록 |
| V3.4 독립 재검증 | 15 PASS | 이전 결함 재시험, 격리 Mock |
| DAY07 기존 독립 QA 단위 | 63 PASS / 1 FAIL | 역사 판정 보존, 재시험과 합산 금지 |
| Hosted Office STEP37 선별 시험 | PASS (담당자 보고) | 공동 Supabase 0007, 로그인, 문의 등록/관리자 조회, 고객 격리 및 멱등성 |
| 최초 실제 OpenAI R1 | FAIL | Provider 응답 이후 최종 업무 처리 실패 |
| PR #18 Hotfix 집중 시험 | 9/9 PASS | 격리 회귀 시험 |
| Hotfix 이후 실제 R1 재시험 | NOT VERIFIED | Provider 응답 수신 보고, 최종 업무 결과 미확인 |
| DAY08 AI Runtime 집중·회귀 | 66/66 PASS (담당자 보고) | 추가 OpenAI 호출 0회; 별도 시험 |
| PR #20 Controlled Multi-Run / Recovery | MERGED / [CI SUCCESS](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/actions/runs/48514605104) | 소스 및 저장소 CI만 확인; 최신 실제 Live E2E 미검증 |
| 전체 7-Agent Live E2E | REVIEW_REQUIRED | 미연결 업무·사람 승인 경계 검증 필요 |
| RD-T01~18 전체 인수 | NOT_TESTED | 관련 집중 시험을 전체로 승격 금지 |

시험 대상·분모·환경이 다르므로 PASS 개수를 합산해 제품 정확도나 완성률을 만들지 않는다. 이번 README 제작에서 테스트를 새로 실행하지 않았다.

### DAY07 독립 QA 상세 (기존 고정 스냅샷)

| 시험 단계 | 환경 또는 범위 | PASS | FAIL |
|---|---|---:|---:|
| [AI V2](https://docs.google.com/document/d/1vMl1shUrzDHl10eOMW3zTAkXefxufuMK/edit) | 격리 ASGI·Mock | 10 | 0 |
| [FE/BE STEP22](https://docs.google.com/document/d/1rykSEKnCpsnWPsCJcVkRYtc5UL6N7Ihl/edit) | 격리 PostgreSQL, 실제 로컬 API·선별 브라우저 | 10 | 0 |
| [Office V3.3](https://docs.google.com/document/d/1zwQp_NzVEAahn0YVjePZAuARsxPHzuQS/edit) | 격리 Mock | 28 | 1 |
| [Office V3.4](https://docs.google.com/document/d/1THzVJwr5FlIPu11GjiXFER0h-njPQfqM/edit) | 기존 실패 재실행 및 선별 응답 검증 | 15 | 0 |
| 합계 | 선별 판정 단위 | **63** | **1** |

**63/64 = 98.44%**는 버전별 선별 독립 QA 누적 판정 비율이다. 기존 QA88(15 PASS, 30 REVIEW_REQUIRED, 43 NOT_TESTED), 개발자 자체시험, 공식 RD18과 단순 합산하지 않는다. 실제 전체 제품 통과율도 아니다.

주요 결과: 고정 소스 SHA-256 무결성, 실제 문의 저장·관리자 조회, CLIENT/ADMIN·고객 격리, Revision/Idempotency, Prompt Injection 및 사람 승인 경계, 오류 시 모의 성공 자동 대체 차단. STEP22의 문의 작성 UI 직접 제출은 미실행이다. V3.3 P1 결함은 V3.4의 동일 격리 Mock 시험에서 내부 502 / AGENT_INVALID_RESPONSE 오류로 차단된 것을 확인했다. 공개 HTTP 경로를 실제로 호출해 본 시험은 아니다.

[QA17 공식 증거 Index](https://docs.google.com/document/d/1YBC9kPw1PJizf-ryvpPFwIkhO07ya9Vu/edit) · [기존 QA88](https://docs.google.com/document/d/1_LZGNWAl8TfZj12RZO4CDATn7it73Guv/edit)

### 모드와 증거의 경계

| 구분 | 의미 |
| --- | --- |
| UI MOCK | Frontend 합성 데이터 화면 |
| FIXTURE / REPLAY | 저장 데이터 또는 통제된 대역을 이용한 재현 |
| READ-ONLY | 실제 저장 정보의 조회 및 제한된 진단 |
| LIVE | 실제 외부 모델/API와 업무 환경 연결. 실제 실행 증거 필수 |
| OFFLINE DEMO | 외부 연결 없이 수행. 실제 DB·계산·검증·승인 로직과 대체된 AI 응답을 구분 |

[DAY07 독립 QA Evidence Index](https://docs.google.com/document/d/1YBC9kPw1PJizf-ryvpPFwIkhO07ya9Vu/edit) · [V3.5 실제 확인 보고서](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/docs/multi-agent-integration/evidence/v35-closing/FINAL_RESULT.md).

---

<sub>**PART 04  /  GETTING STARTED**</sub>

## 16. Installation & Quick Start

> **현재 승인된 Hosted Office 환경:** Python 3.12.10, React/Vite HTTPS 5176, FastAPI HTTP 8003, AI Service 8012, 공동 Supabase PostgreSQL. 이전 로컬 TEST/기존 5173·8000 환경은 아래에 이력으로 보존한다. [STEP37 Hosted Office 실행·권한 가이드](docs/step37-office-supabase.md) 및 [Agent Office README](agent-service/pm_commands/README.md)를 먼저 확인한다. 새 PC에서 실행을 직접 재현한 결과는 아니며 FREEZE 중 승인 없는 DB 변경·서버 재시작·유료 호출을 하지 않는다.

읽기 전용 상태 확인(저장소 루트):

```powershell
git rev-parse HEAD
git status --short --branch
.\\.venv\\Scripts\\python.exe --version
Get-NetTCPConnection -State Listen -LocalPort 5176,8003,8012
```

LISTEN은 전체 업무 성공을 뜻하지 않는다. 기존 대표 README의 상세 개발환경·Business API 실행 절차는 [이전 README 기록](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/7b86be9ad120435f7a710e2757f769f2222f3b2e/README.md)에서 확인한다.

### 과거 모드별 재현 안내 (현재 Hosted Office와 구분)

| 목적 | 시작 위치 | 제한 |
| --- | --- | --- |
| 제품 UI와 구조 이해 | §16.1 → §16.3 | 기존 화면·Mock 모드 가능 |
| 기존 업무 조회 | §16.1 → §16.2 → §16.3 | 승인된 DB/Reader 인증 필요 |
| Office 격리 시험 | §16.4 → §16.5 | 승인된 TEST 환경 및 인증 계약 필요 |
| 오프라인 Agent 재현 | §16.6 | 전문 직무 일부의 격리 시험이며 전체 E2E 아님 |

### 16.1 준비 및 저장소

과거 독립 재현 환경은 Windows PowerShell, Python 3.12.10, Node.js/npm, Git, 승인된 DB 접근 권한을 사용한다. 현재 Hosted Office 실행은 위 STEP37 가이드와 팀 승인 절차를 우선하고, 공동 DB를 임의 초기화하지 않는다.

```powershell
git clone https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager.git
Set-Location .\p2-hope-ai-production-manager
git status --short --branch
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

이미 작업 중인 checkout/venv가 있다면 중복 생성하거나 변경 사항을 덮어쓰지 않는다. 권한 문제로 가상환경 활성화가 안 되면 공식 기존 실행 가이드를 참고한다.

### 16.2 Backend — 기존 업무 조회 환경

기존 `.env`를 보존하고 처음에만 `.env.example`을 복사한다. `APP_MODE`, `P2_DB_TARGET`, `DATABASE_URL` 또는 승인된 LOCAL TEST 설정, 역할별 토큰을 담당자에게 안전하게 인계받는다. 실제 값은 문서·Git·브라우저에 넣지 않는다.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --env-file .env
```

별도 터미널에서 확인:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

Swagger: <http://127.0.0.1:8000/docs>. 보호된 조회는 승인된 Reader 인증이 필요하다. 이 실행 명령만으로 Office 기능이 공동 Supabase에 연결되지는 않는다.

### 16.3 Frontend — 기존 실행 및 정적 검사

```powershell
npm --prefix .\frontend ci
npm --prefix .\frontend run dev
npm --prefix .\frontend run build
npm --prefix .\frontend run lint
npm --prefix .\frontend test
```

브라우저에서 Vite가 출력한 로컬 주소를 연다. 기존 발표 환경 기준 FE 5173. `npm ci`는 의존성 설치 작업이므로 기존 개발 환경을 보호하고 승인된 사본에서만 수행한다. 모드에 따라 UI Mock 또는 승인된 Backend 연동이 달라진다.

### 16.4 Office 격리 후보 — 승인된 TEST 환경만

[Office 후보 실행 문서](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/docs/step22-office-candidate.md)와 [DB reuse 안내](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/docs/step23b1b-office-db-reuse.md)를 읽는다. 이전 격리 실행기는 임시 DB를 만들고 소유 터미널 종료 시 정리하므로 **현재 팀의 단일 Supabase 방향과 기존 환경 보호 정책을 확인한 뒤에만** 사용한다. 공동 DB 초기화·Migration·Seed 명령은 제공하지 않는다.

격리 Office FE는 기존 문서의 다음 명령으로 진입할 수 있지만 대응하는 승인된 BE 프록시가 필요하다.

```powershell
Set-Location .\frontend
$env:VITE_OFFICE_CANDIDATE='1'
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

### 16.5 Agent — Office HTTP 인계 실행

[Agent DAY07 README](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/agent-service/pm_commands/README.md)의 별도 의존성·인증 절차를 따른다. 승인된 통합 checkout의 루트에서 설치 후 `agent-service`로 이동한다.

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\agent-service\pm_commands\requirements-step03-lock.txt
.\.venv\Scripts\python.exe -m pip check
Set-Location .\agent-service
..\.venv\Scripts\python.exe -B -m pm_commands.serve_office_http
```

실행 전 Backend와 Agent의 `P2_PM_SERVICE_TOKEN`, `P2_PM_ACTOR_HMAC_KEY`, `P2_OFFICE_READER_SERVICE_TOKEN`, `P2_OFFICE_READER_AUDIENCE`, `P2_PM_MODEL_MODE` 및 Reader 주소를 일치시킨다. `P2_OFFICE_READER_HMAC_KEY`는 Backend 전용이다. Live에서는 승인된 모델 및 OpenAI 키·사용량 기록이 필요하다. 비용이 드는 실제 호출과 사람의 업무 승인은 별개다. 해당 진입점은 8012에 bind하며 필요한 설정이 없으면 중단한다. 실제 Live 실행 성공은 아직 입증되지 않았다.

### 16.6 Offline Demo 및 오류 확인

기존 [Agent integration README](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/agent-service/integration/README.md)는 Communication → PM → Producer의 격리 CLI 및 저장 응답/합성 도구 시험을 안내한다. 이는 전체 DB·승인·정산 Offline E2E가 아니다. 모든 업무 흐름이 외부 연결 없이 완주하는 최종 Demo 가이드는 추가 검증 후 확정한다.

| 문제 | 확인할 사항 |
| --- | --- |
| 포트 충돌 | 기존 발표·QA 서버를 임의 종료하지 말고 담당자와 사용 환경 확인 |
| HTTP 401/403 | 토큰·역할·세션·Reader 범위를 안전하게 확인 |
| 409 / stale revision | 최신 프로젝트 상태 및 기존 run 확인, 무조건 반복 금지 |
| 502 / invalid response | Gateway·Agent schema·실행 모드·서비스 연결 확인 |
| Live 모델 실패 | 실패 원인·모델 접근·비용 제한 확인, Fake 성공 대체 금지 |

### 16.7 로컬 Hosted Office 통합 실행 (FE 5176 · BE 8003 · Agent 8012)

> 📘 처음부터 따라 하는 단계별 가이드: **[docs/RUN_LOCAL_HOSTED.md](docs/RUN_LOCAL_HOSTED.md)** (설정 템플릿: `docs/env-templates/`)

한 PC에서 Frontend·Backend·Agent를 모두 띄우고 DB만 공동 Supabase를 사용하는 실행 절차다. 코드 수정 없이 설정 파일만으로 실행한다. 실제 값(DB 비밀번호, 토큰, 키)은 문서·Git·화면 캡처에 남기지 않는다. `.env.*` 파일은 `.gitignore`로 제외된다.

```text
브라우저 → FE https://127.0.0.1:5176 (Vite Office HTTPS 모드)
             └ /api/v1/office/* 프록시 → BE http://127.0.0.1:8003 (office_hosted, Supabase runtime 계정)
                                             ↕ 서명된 Reader HTTP
                                          Agent http://127.0.0.1:8012 (serve_office_http)
```

#### 사전 준비 (처음 한 번)

| 준비물 | 방법 |
| --- | --- |
| Supabase runtime 계정 | `p2_office_runtime` 역할과 migration `0007_office_service`가 적용되어 있어야 한다. 확인: SQL Editor에서 `select rolname from pg_roles where rolname='p2_office_runtime';`, `select version_num from public.alembic_version;` |
| Supabase CA 인증서 | Dashboard → Project Settings → Database → SSL Configuration → Download certificate → `C:\workspace\certs\prod-ca-2021.crt` |
| 로컬 HTTPS 인증서 | `winget install FiloSottile.mkcert` → **VS Code를 완전히 재시작** → `cd C:\workspace\certs`, `mkcert -install`, `mkcert 127.0.0.1` (`127.0.0.1.pem`, `127.0.0.1-key.pem` 생성) |
| 서비스 토큰·HMAC 키 | Backend와 Agent에 같은 값을 넣는다. 생성: `python -c "import secrets;[print(n+'='+secrets.token_urlsafe(48)) for n in ['P2_PM_SERVICE_TOKEN','P2_PM_ACTOR_HMAC_KEY','P2_OFFICE_READER_SERVICE_TOKEN','P2_OFFICE_READER_HMAC_KEY']]"` |

> 주의
> - 8003의 `DATABASE_URL`은 **`p2_office_runtime.<project-ref>` 계정**이어야 한다. `postgres.` 관리자 계정은 코드에서 거부된다. 포트 5432, DB `postgres`만 허용된다.
> - `P2_OFFICE_PUBLIC_ORIGIN`의 로컬 허용값은 **`https://127.0.0.1:5176`** 하나뿐이다. `http://`나 5173은 거부된다.
> - `P2_OFFICE_READER_HMAC_KEY`는 **Backend 전용**이다. Agent 환경에 있으면 Agent가 실행을 거부한다.
> - 8000 업무 API(§16.2)는 기존 `.env`, 8003 Office는 `.env.office`를 사용해 DB 계정이 섞이지 않게 한다.

#### 1) Backend 8003 — 루트 `.env.office`

```dotenv
P2_DB_TARGET=supabase
P2_OFFICE_MODE=supabase
DATABASE_URL=postgresql://p2_office_runtime.rpttezfaefshyjqcnnnu:<runtime 비밀번호>@aws-0-ap-northeast-2.pooler.supabase.com:5432/postgres
P2_OFFICE_SUPABASE_CA=C:\workspace\certs\prod-ca-2021.crt
P2_OFFICE_PUBLIC_ORIGIN=https://127.0.0.1:5176
P2_OFFICE_READER_AUDIENCE=office-backend-8003
P2_OFFICE_PM_ENABLED=1
P2_OFFICE_READER_ENABLED=1
P2_PM_MODEL_MODE=deterministic_fake
P2_PM_SERVICE_TOKEN=<생성값>
P2_PM_ACTOR_HMAC_KEY=<생성값>
P2_OFFICE_READER_SERVICE_TOKEN=<생성값>
P2_OFFICE_READER_HMAC_KEY=<생성값>
```

```powershell
python -B -m uvicorn backend.api.office_hosted:create_app --factory --host 127.0.0.1 --port 8003 --workers 1 --env-file .env.office
```

#### 2) Frontend 5176 — 같은 루트 `.env.office`에 4줄 추가

Backend와 같은 루트 `.env.office` 파일 아래에 다음을 추가한다. Vite는 `VITE_`로 시작하는 값만 브라우저에 노출하므로 DB 주소는 브라우저로 전달되지 않는다.

```dotenv
VITE_OFFICE_CANDIDATE=1
P2_OFFICE_HTTPS=1
P2_OFFICE_TLS_CERT_FILE=C:\workspace\certs\127.0.0.1.pem
P2_OFFICE_TLS_KEY_FILE=C:\workspace\certs\127.0.0.1-key.pem
```

```powershell
cd frontend
node --env-file=..\.env.office .\node_modules\vite\bin\vite.js
```

Node.js 20.6 이상이 필요하다. 접속: <https://127.0.0.1:5176>

#### 3) Agent 8012 — 루트 `.env.agent`

Agent는 `.env`를 자동으로 읽지 않으므로 별도 파일을 넘겨 실행한다. 토큰 3개와 Audience는 Backend와 같은 값이다.

```dotenv
P2_PM_SERVICE_TOKEN=<Backend와 동일>
P2_PM_ACTOR_HMAC_KEY=<Backend와 동일>
P2_OFFICE_READER_SERVICE_TOKEN=<Backend와 동일>
P2_OFFICE_READER_AUDIENCE=office-backend-8003
P2_OFFICE_READER_BASE_URL=http://127.0.0.1:8003
P2_PM_MODEL_MODE=deterministic_fake
```

```powershell
cd agent-service
# 처음 한 번: Agent 전용 패키지(httpx2 등) 설치
..\.venv\Scripts\python.exe -m pip install -r .\pm_commands\requirements-step03-lock.txt
..\.venv\Scripts\python.exe -m dotenv -f ..\.env.agent run -- ..\.venv\Scripts\python.exe -B -m pm_commands.serve_office_http
```

연결 확인 후 실제 LLM 호출이 필요하면 Backend와 Agent의 `P2_PM_MODEL_MODE`를 함께 `openai_live`로 바꾼다(유료 호출, 팀 승인 필요).

#### 실행 순서와 오류 확인

1. 8003 Backend → 2. 5176 Frontend → 3. 8012 Agent

| 마지막 오류 줄 | 원인 |
| --- | --- |
| `Explicitly select Supabase Office service mode` | `P2_OFFICE_MODE`, `P2_DB_TARGET`이 `supabase`가 아님 |
| `Set P2_OFFICE_PUBLIC_ORIGIN to the exact HTTPS browser origin` | ORIGIN이 `https://127.0.0.1:5176`이 아님 |
| `Invalid Supabase Office target, role, port or CA setting` | runtime 계정이 아님, 포트·DB 이름 오류, CA 파일 경로 오류 |
| `Office service requires revision 0007_office_service` | Office migration 미적용 (docs/step37 참조) |
| `...unsafe` / `...missing` / `...incomplete` | runtime 계정 권한·RLS 설정 미완료 |
| `mkcert` 명령을 찾을 수 없음 | 설치 후 VS Code를 완전히 재시작 |
| `BACKEND_ONLY_READER_KEY_NOT_ALLOWED` | Agent 환경에 `P2_OFFICE_READER_HMAC_KEY`가 들어 있음 |
| `OFFICE_HTTP_AUTH_CONFIGURATION_REQUIRED` | Agent 토큰·Audience 누락 |
| `Invalid Office PM service credentials` (8003) | `.env.office`에 PM 토큰·HMAC 키가 없거나 32자 미만 |
| `No module named 'httpx2'` (Agent) | Agent 패키지 미설치 → `requirements-step03-lock.txt` 설치 |

Agent는 로그를 거의 출력하지 않는다. 오류 없이 대기하면 실행 중이며, `Get-NetTCPConnection -State Listen -LocalPort 5176,8003,8012`로 세 포트를 확인한다.

> 상태: 2026-12-10 작성. 8003·5176·8012 전체 연결은 이 PC에서 재검증 중이다.

## 17. Repository Structure

기준 Main의 실제 tree에서 핵심 경로를 선별했다. 전체 항목은 761개(파일과 폴더 포함)였다.

```text
p2-hope-ai-production-manager/
├── frontend/                  # UI / UX / API adapters
│   ├── src/app/router.tsx      # 주요 화면 라우트
│   ├── src/features/redesign/ # Office UI 및 PM 명령
│   └── tests/                 # Frontend 검사
├── backend/                   # 업무 API / DB / validation
│   ├── api/                   # Office Gateway / Reader / schema
│   ├── db/office_candidate.sql
│   └── migrations/            # 기존 DB migration
├── agent-service/             # 전문 Agent / orchestration
│   ├── pm_commands/           # Router / Context / Office HTTP / Live
│   ├── integration/           # 공통 Runtime 및 Handoff
│   └── tests/
├── data/                      # 데이터 관련 자료
├── docs/                      # 기술 문서 / OpenAPI / evidence
├── fixtures/                  # 합성 입출력 및 계약
├── scripts/                   # 실행 및 검증 도구
├── shared/                    # 공통 자료
├── tests/                     # Backend / 통합 검사
├── requirements.txt
├── requirements-rag.txt
├── .env.example
├── AGENTS.md
├── CHANGES.md
└── README.md
```

[Main 소스 기준](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/7b86be9ad120435f7a710e2757f769f2222f3b2e). V0.3 웹 검토본은 `frontend/readme-review/v0.3/`에 이미 게시되어 있으며 대표 README에서 기존 9개 이미지 자산을 상대 경로로 참조한다. 제품 코드와 기존 웹 검토본 파일을 수정하지 않는다.

---

<sub>**PART 05  /  THE TEAM & DELIVERABLES**</sub>

## 18. Team & Contributions

| 팀원 | 담당과 확인된 개발 기여 |
| --- | --- |
| **강&#8288;신&#8288;영** | Frontend & UI/UX — 정보 구조·화면 설계·Design System·API Mapping·Dashboard·Reader Preflight 표시 및 화면 시험·발표 자료 |
| **이&#8288;진&#8288;욱** | Data & Backend — 데이터·DB·ERD·API·계산·검증·인증·Office Gateway/Reader 및 FE·BE·AI 통합 개발, PR #12 병합 |
| **김&#8288;형&#8288;석** | AI Agent & Automation / 중앙 PM — 제품 기획·업무 흐름·Agent 직무·Prompt/Schema/Tool Calling·PM Orchestration·개편 및 통합 조율·연구·기술 문서 |

기여는 개발일지와 Git 기록 기준이며 최종 문구는 팀 공동 검토 대상이다. AI 도구는 구현·조사·테스트·문서화를 지원했다.

화면을 설계하는 사람은 사용자의 다음 행동을 고민했고, 데이터를 맡은 사람은 기록과 계산의 일관성을 고민했으며, AI를 맡은 사람은 요청을 어떻게 안전한 업무로 연결할지 고민했다. 서로 다른 역할이 같은 계약 안에서 만나야 했다. 그것이 이 프로젝트의 협업 방식이었고, 개발 결과만큼 중요한 학습 경험이었다. 이 문장은 팀의 작업 분담과 개발일지에 근거한 편집 서술이며 개인별 발언을 직접 인용한 것이 아니다.

**ONE TEAM. ONE MAIN. ONE README.**

## 19. Data Journalism & Final Deliverables

연구 질문: **AI는 영상 제작 회사의 업무를 어디까지 자동화할 수 있는가?** 제작 관리 시스템의 사례를 통해 데이터 기반 업무 자동화와 사람 승인 시스템의 필요성을 연구한다. 제품 개발 완료와 공식 데이터 저널리즘 과제 충족은 별도 판정이다.

| 산출물 | 링크 / 현재 확인 범위 |
| --- | --- |
| 공식 기획서 | [MASTER PLAN V0.3](https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit) |
| 소스 및 개발 이력 | [GitHub Main](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/main) · [CHANGES](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/blob/48fac303523cfbd2bc7974b5d1e218b1847e3568/CHANGES.md) |
| 데이터·RAG 자료 | [공식 폴더](https://drive.google.com/drive/folders/11kspXUoqADNiJG4oxrc3flwZi2T_JLsT) — 원천·정제·출처 추가 대조 |
| 모델 비교 연구 | [BERT·LLM·Hybrid](https://docs.google.com/document/d/17oySddw0xG4rfspNUBeYKkG8V8swkhty/edit) — 고객 의도 분류, 대체 승인 미확인 |
| 분석 보고서 및 기사 원고 | [V0.1 REVIEW](https://docs.google.com/document/d/1cNTQYzh7CAD_C5L13mrkiBDrVIRTMRf7ndpVoRWLjWw/edit) — 기사 초안, 실제 RAG 생성 기사 미확인 |
| Evidence Registry / Fact-check | [V0.1 REVIEW](https://docs.google.com/document/d/1HWJHyevkHA8ZxcOBTF5lVi46kfV-NoipRQ4jsHNxksM/edit) — 17개 근거, 기사 주장 30개, 사람 판정 대기 |
| QA | [DAY07 Evidence](https://docs.google.com/document/d/1YBC9kPw1PJizf-ryvpPFwIkhO07ya9Vu/edit) |
| 뉴스저널 | [분석·뉴스저널 폴더](https://drive.google.com/drive/folders/1sxodVREKwm71qzodSTTh9iROnIC0TnDw) — 원고 준비, 최종 승인본 확인 필요 |
| PPT 및 발표 | [발표 폴더](https://drive.google.com/drive/folders/1oYNG8zTbt-B41Ktf1XapzBqWu2BpKS8w) · [AI 기술 Q&A](https://docs.google.com/document/d/1uq7WlnBceL3HATFa0EN6BbnflBChmyqTRKXNDGvx4SU/edit) — 최신 확정 PPT 확인 필요 |
| 통합 README 원자료 | [김형석 README v0.2](https://drive.google.com/file/d/1mNohgchwKzLBRFdo9v3YHBTBnFn6JhS2/view) / [원본 ZIP](https://drive.google.com/file/d/12_BRoEXTvyktlDv9ANujIT1cWuI2ZJV3/view) — 원본 보존 |
| 전체 문서 Index | [김형석 문서 Index](https://docs.google.com/document/d/1NBK6mApZ1ZkLJCglnpM9IWijBtrY4GpSj8HPsy74c88/edit) — 157 문서군 및 별도 46 참고 문서군. 팀 전체 Index는 강신영 자료 확인 필요 |
| 요구사항 검토 | [강사 요구사항 체크리스트](https://drive.google.com/file/d/1FR6UEuuUHwcS7_5HsP9VnTXMX0ARN1_0/view) |

공익 주제 및 공개 데이터, BERT 가짜뉴스 탐지, RAG 기사, 주장 팩트체크, 사람 승인·정정·감사, 뉴스저널 및 전체 Offline Demo에 대한 공식 충족 또는 대체 인정은 미확정 항목을 포함한다. 강사 명시 승인 없이 생략했다고 기록하지 않는다. 외부 평가자가 Drive 링크를 열 수 있는지 최종 검토하되 공유 권한을 임의 변경하지 않는다.

### 뉴스저널 및 제출 보완 현황 (DAY07 기준)

[데이터 저널리즘 최종분석보고서 v0.1 REVIEW](https://docs.google.com/document/d/1cNTQYzh7CAD_C5L13mrkiBDrVIRTMRf7ndpVoRWLjWw/edit) · [Evidence Registry & Fact-check Matrix v0.1 REVIEW](https://docs.google.com/document/d/1HWJHyevkHA8ZxcOBTF5lVi46kfV-NoipRQ4jsHNxksM/edit)

- 17개 연구 근거, 기사 주장 30개(C01~C30), 시각화 수치·캡션 8종, HOPE DATA JOURNAL VOL.01 편집 구성안을 확보했다. 보고서 및 원장은 REVIEW 상태다.
- 기사 근거 상태: VERIFIED 21건(70%), PARTIALLY_VERIFIED 9건(30%). AI 초벌 검토 결과이며 공식 의미 판정·사람 승인·팀 간 상호 검증은 미완료(PENDING_HUMAN). 제품 QA와 합산하지 않는다.
- 8종 시각화 대상: RAW 판독, 성공 파일 문서 유형, 공개 Reference, 응답 모델 비교, BERT 동의 오분류, RAG Recall@5, Hybrid 시뮬레이션, 감사 추적. 원자료·분모·출처 재대조 및 차트 디자인·시각화 연계 CSV 제출본은 보완 필요.
- B12 업무용 RAG 구현 및 기존 검색 시험과 실제 RAG 기사 생성은 별개다. REAL SERVICE 공개 지식 후보 4건은 원문·버전·이용조건·팀 승인 전이며 적재 및 검색 완료로 표기하지 않는다. [후보 매핑](https://drive.google.com/file/d/1E7-0mskTGe3DgxkTYIPp6rcULv0WxmGH/view).
- 공식 과제 인정 범위, 부분 검증 9건, 실제 기사 생성·검색 로그, 뉴스저널 최종 디자인·편집 승인·교차검토는 남아 있다. Hybrid 비용/호출 절감은 시뮬레이션이며 실제 업무 절감은 미측정.

최종 산출물 Index와 발표 PPT는 공동 검토·최종 승인 대상으로 별도 관리한다. 공식 체크리스트 AC-03·AC-04b·AC-05·AC-07·AC-08의 인정 또는 완료 조건을 최종 확인한다.

## 20. Limitations & Roadmap

| 현재 한계 | 다음 단계 |
| --- | --- |
| 공동 Supabase 0007 적용 및 선별 권한 보호 확인 보고 | 최신 전체 DB 스키마, 백업 복원·배포 및 독립 검증 |
| 최초 OpenAI R1 FAIL, Hotfix 재시험 최종 업무 결과 NOT VERIFIED | Run별 증거·Context 전달·최종 승인된 통합 시험 |
| 반복 견적·고객 회신·Finance 전체 연결 미완료 | 승인과 버전을 연결한 정상·오류 E2E |
| Process-local Run / Memory; PR #20 복구·다중 Run 지원 소스 통합 | 재시작 복원 및 실제 공동 E2E 검증 |
| 실제 최신 Office RAG 연동 미검증 | 근거 검색·원문·부족 정보·실패 차단 검증 |
| 운영 배포·보안 미완료 | HTTPS, 계정 수명, rate limit, 비밀 관리 및 독립 보안 검토 |
| 공식 저널리즘 요구 및 산출물 일부 미확정 | 강사 승인·기사 검토·최종 저널·전체 산출물 검증 |

### Security & Ethics

교육용 합성 데이터 및 이용 조건이 확인된 자료를 사용한다. 실제 개인 정보, 기밀 원본, 개별 거래 금액 및 자격증명은 공개하지 않는다. AI는 고객 원문을 관리자 명령으로 승격하지 않으며 무단 계약·외부 이메일 발송·결제·송금·실제 금융 거래를 수행하지 않는다. 사람 승인, 문서 버전, 공개 수신 대상은 구분한다. 고객별 격리와 오류 처리는 최종 통합에서도 재검증한다.

**최종 작업 범위:** 신규 시스템 개발은 이진욱(Frontend/Backend/System Integration) 및 김형석(AI Agent/Automation)이 담당한다. 강신영은 기존 Frontend 기여를 보존하고 최종 README, 발표 PPT, Index, 뉴스저널 및 리허설 구성에 집중한다.

### 다음 버전에서 완성할 README 자산

- [x] STEP39 실제 내부 캡처 9장 확인(공개 원본 미게시)
- [ ] 캡처 실행 SHA·모드 및 공개용 이미지 팀 승인
- [ ] 기존 실제 견적·승인·검증 화면 재사용 검토 및 민감정보 검사
- [ ] 팀원이 확인한 전체 AS-IS ERD, Deployment 및 주요 함수·Module Diagram
- [ ] 연구 원본 6×6 Confusion Matrix 및 차트 데이터 대조
- [ ] 최신 실행 가이드 재현, Office·Live·Offline 모드별 시험 상태 갱신
- [ ] 최종 강사 승인 및 산출물 Index·PPT·뉴스저널·링크 권한 확인
- [ ] 강신영·이진욱·김형석의 공동 검토, GitHub Markdown 렌더링, 게시 승인 및 CHANGES 기록

### 문서 개정 기록

| 버전 | 변경 | 상태 |
| --- | --- | --- |
| V0.1 | 20개 기술 섹션, 초기 그래픽 및 UI 시안 | 공동 검토 초안 |
| V0.2 | 기존 시각 자료 8종(표지 포함) 재디자인, 분석 기법 도식 추가, 읽는 순서와 이야기 흐름·Quick Start 모드 안내 개선 | 김형석 공동 검토 초안 |
| V0.3 | 20개 섹션 및 원본 그래픽 9종 보존, 강신영 기술 문서(v0.2)의 UI/ID/QA/Analytics/저널/한계 보강 | 기존 GitHub 검토 폴더 게시 |
| V0.3 대표 README 적용안 | 기존 웹 검토본의 20개 섹션·9개 그래픽·목차 유지, DAY08 #17/#18/#20 및 검증 상태 갱신, 기존 README 이력 링크 보존 | 공동 검토 / PR 대상 |

### THE FUTURE — 사람이 결정하는 사무실

AI가 사람의 일을 모두 대신한다는 약속보다, 사람이 더 중요한 결정을 할 수 있도록 돕는 기술을 만들고 싶었다. 고객의 말을 잘 이해하고, 빠진 정보를 묻고, 숫자를 정확하게 확인하고, 결정해야 할 순간에는 멈출 수 있는 시스템. 그것이 TEAM HOPE가 생각하는 좋은 AI 사무실이다.

이번 프로젝트에서 배운 것은 기술의 이름만큼이나 역할을 나누고, 근거를 기록하고, 서로의 작업을 이해하는 과정이 중요하다는 점이다. 아직 완성되지 않은 부분도 있다. 어디까지 만들었는지, 무엇을 검증했고 무엇을 다시 확인해야 하는지 남기는 것 자체가 다음 개발의 출발점이다.

<div align="center">

**DOCUMENTATION FIRST. NO DOCUMENTATION, NO COMPLETION.**  
**DEVELOP INDEPENDENTLY. LEARN TOGETHER.**

TEAM HOPE · MBC AI 데이터 저널리즘 · 2026

</div>
