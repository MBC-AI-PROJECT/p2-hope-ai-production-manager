# AI PRODUCTION MANAGER

> **2026-12-08 / 독립 BERT 실험 Branch** — `experiment/ai-communication-bert`
>
> 환경 구축·210건 합성 데이터 준비와 검증은 [BERT 실행 안내](experiments/communication_bert/README.md),
> [DAY 06 보고서](docs/bert/DAY06_REPORT.md), [라벨 검수 안내](docs/bert/LABEL_REVIEW_GUIDE.md)를 참고하세요.
> 사람의 정답 검수 전에는 학습·최종 평가를 실행하지 않습니다.
> 김형석의 사용자 일괄 승인 반영 후 학습·최종 평가 완료: Test Accuracy 60.0%, Macro-F1 0.5606.
> [실측 보고서](docs/bert/TRAINING_EVALUATION_REPORT_20261208.md) · [그래프 Dashboard](outputs/bert/head-seed42/dashboard/index.html).
> $1.25 상향 승인 후 LLM 60건 및 Hybrid 재사용 비교 완료: 각각 Accuracy 98.33%, Macro-F1 0.9833.
> [최종 비교·인계 보고](docs/bert/COMPARISON_FINAL_20261208.md) · [비교 Dashboard](outputs/bert/head-seed42/comparison-handover/index.html).
> **Git 게시용:** [최종 Checkpoint·담당자별 인계](docs/bert/FINAL_CHECKPOINT_HANDOVER.md) · [추적 가능한 Dashboard](docs/bert/evidence/release/results/head-seed42/comparison-handover/index.html).
> 원본 예측을 표준 Python으로 재계산: `python -B -m experiments.communication_bert.final_checkpoint` (모델/API 불필요).
> [공식 Drive 문서6건·내용/부모 검증](docs/bert/drive-publication/verified-publication.json). 팀원 검토·재현은 대기 상태입니다.
> 이전 $1 예산 중단은 [역사적 기록](docs/bert/COMPARISON_HANDOVER_20261208.md)으로 보존했습니다.
> [CT AI 사전 검토 기록](docs/bert/CT_AI_PRE_REVIEW_20261208.md)은 승인 전 역사적 기록입니다.
> 전체 210건을 한 번에 검수하려면 [클래스별 검수 화면](docs/bert/review/LABEL_REVIEW_ALL_210.html)을 여세요.
> BERT는 여덟 번째 Agent가 아니며 기존 제품 Agent/API Contract는 변경하지 않습니다.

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

Official Repository:

https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager

Visibility: Private

Default Branch: main

최초 설치가 필요한 팀원만 Repository를 Clone한다.

    git clone https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager.git

이미 Clone한 팀원은 다시 Clone하지 않는다.

김형석 Windows Workspace:

    C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager

다른 팀원은 각자의 승인된 Workspace를 사용한다.

개인 절대 경로를 공통 코드에 하드코딩하지 않는다.

### Environment Variables

공통 환경변수의 초기 양식은 .env.example을 참고한다.

실제 API Key와 Token은 보호된 로컬 환경에서 관리한다.

실제 인증정보가 포함된 .env 파일을 Commit하지 않는다.

### Application Installation and Execution

Frontend, Backend 및 Agent 서비스의 설치 방법,
의존성 및 실행 명령어는 실제 구현 후 추가한다.

현재 공통 SETUP 단계에서는 전체 애플리케이션의
실행 가능 여부가 검증되지 않았다.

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
