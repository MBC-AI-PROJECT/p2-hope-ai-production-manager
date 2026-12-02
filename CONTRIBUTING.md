# CONTRIBUTING.md

# PROJECT 2 — AI PRODUCTION MANAGER
## 공동 개발 및 GitHub 협업 가이드

- TEAM: HOPE
- VERSION: V0.1
- DATE: 2026-12-02
- AUTHOR: 김형석
- STATUS: DRAFT — Pending Team Review

---

## 01. DEVELOPMENT PHILOSOPHY — 개발 철학

ONE HUMAN. MULTIPLE AI AGENTS. ONE COMPANY.

ONE TEAM. ONE REPOSITORY. ONE MASTER PLAN.

DEVELOP INDEPENDENTLY. LEARN TOGETHER.

DOCUMENTATION FIRST.
NO DOCUMENTATION, NO COMPLETION.

우리는 각자의 전문 영역에서 독립적으로 개발하지만,
하나의 제품과 하나의 공동 목표를 위해 협업한다.

업무는 분담하지만 지식은 공유한다.

다른 팀원이 개발한 기능의 목적, 구조, 작동 방식과
개발 과정도 함께 이해하는 것을 목표로 한다.

AI가 생성한 코드는 개발자가 직접 이해하고 검증한다.

## 02. OFFICIAL DOCUMENTS — 기준 문서

MASTER PLAN V0.3:
https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit

공식 작업지시서 V1.5:
https://drive.google.com/file/d/1ltuf_zBvG4YwSWD19A_CwCp3ksTeRaYE/view

공통 API Contract:
https://drive.google.com/drive/folders/1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz

Decision Log:
https://drive.google.com/drive/folders/1XInge5F766Hn3fdk8ySc5GuamvGtjvfp

공식 지시서 및 강사의 명시적 승인,
최신 공동 승인 MASTER PLAN,
API Contract, ERD, Decision Log 순으로 확인한다.

팀에서 합의하지 않은 기술 스택, API, ERD 및
강사 승인 사항을 확정된 사실로 취급하지 않는다.

AGENTS.md는 AI 코딩 도구를 위한 공통 개발 지침이며,
CONTRIBUTING.md는 팀원을 위한 공동 협업 지침이다.

## 03. TEAM RESPONSIBILITIES — 업무 분담

| 담당자 | 개발 영역 | 작업 폴더 | 상태 |
|---|---|---|---|
| 강신영 | Frontend & UI/UX | frontend/ | 확정 |
| 이진욱 | Data & Backend | backend/ | 공동 확인 필요 |
| 김형석 | AI Agent & Automation | agent-service/ | 본인 선택 |
| 김은주 | Instructor & Reviewer | 해당 없음 | 강사 |

공동 관리 영역:

- shared/
- fixtures/
- docs/
- .github/
- AGENTS.md
- CONTRIBUTING.md
- README.md
- .gitignore
- .env.example

각 담당자는 자신의 개발 영역을 책임진다.

다른 담당자의 코드를 수정해야 할 경우
반드시 해당 담당자와 먼저 협의한다.

공통 파일, API Contract, Schema, ERD 및
공유 Fixture 변경은 팀 합의 후 진행한다.

## 04. OFFICIAL GITHUB REPOSITORY — 공동 저장소

Organization:
MBC-AI-PROJECT

Repository:
p2-hope-ai-production-manager

GitHub:
https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager

Clone URL:
https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager.git

Visibility: Private

Default Branch: main

개발팀은 하나의 공식 Repository를 사용한다.

동일 프로젝트의 새로운 Repository를
임의로 생성하지 않는다.

Repository의 공개 범위, 접근 권한 및
Organization 설정을 임의로 변경하지 않는다.

## 05. LOCAL DEVELOPMENT — 로컬 개발 환경

권장 개발 도구:

- Visual Studio Code
- Git
- GitHub
- 각 담당자가 선택한 AI Coding Assistant

Python, Node.js, 모델 및 라이브러리 버전은
공동 기술 스택 합의 후 기록한다.

김형석 공식 작업 경로:

C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager

김형석은 C:\Users\EZ 폴더에
프로젝트 소스코드를 저장하지 않는다.

다른 팀원은 각자의 승인된 Workspace를 사용한다.

개인 컴퓨터의 절대 경로를 공통 코드에
하드코딩하지 않는다.

최초 Clone은 Repository가 없는 경우에만 진행한다.

이미 Clone한 Repository는 다시 Clone하지 않는다.

## 06. BRANCH STRATEGY — 브랜치 운영

Feature Branch + Pull Request 방식을 사용한다.

브랜치 이름 규칙:

- main
- feature/fe-*
- feature/be-*
- feature/ai-*
- feature/shared-*

브랜치 이름 예시:

- feature/fe-01-dashboard
- feature/be-01-database
- feature/ai-03-communication
- feature/shared-repo-setup

main은 검토 및 통합된 코드를 보관한다.

개발 작업은 Feature Branch에서 진행한다.

main 직접 Push 및 Force Push를 금지한다.

팀원의 Feature Branch를 임의로 수정하거나
삭제하지 않는다.

## 07. DAILY GIT WORKFLOW — 일일 개발 절차

STEP 1. 작업 상태 확인

작업 시작 전 현재 경로, Branch, Git 상태를 확인한다.

    git branch --show-current
    git status
    git remote -v

STEP 2. 최신 Repository 상태 확인

    git fetch origin

기존 미완료 작업이 있는 경우 먼저 보존한다.

새로운 작업을 시작할 때만 안전하게 main을
동기화하고 새로운 Feature Branch를 생성한다.

Working Tree가 깨끗하고 main에 별도 로컬 변경이
없음을 확인한 경우의 명령어 예시:

    git switch main
    git pull --ff-only origin main
    git switch -c feature/ai-03-communication

위 Branch 이름은 김형석의 작업 예시이다.
각 팀원은 자신의 Task ID와 작업에 맞게 변경한다.

진행 중인 Feature Branch가 있다면 해당 작업을
보존하고 이어서 개발한다.

STEP 3. 독립 개발

자신의 담당 폴더에서 기능을 구현한다.

다른 팀원의 API가 준비되지 않은 경우
공동 합의된 Mock Fixture를 사용한다.

STEP 4. 변경 사항 검토

    git status --short
    git --no-pager diff

새로 생성한 미등록 파일은 별도로 내용을 확인한다.

STEP 5. 테스트

정상 시나리오와 오류 시나리오를 테스트한다.

변경된 기능의 실행 방법과 결과를 기록한다.

STEP 6. Commit

변경 파일과 민감정보 포함 여부를 확인한다.

필요한 파일만 명시적으로 Git Stage에 추가한다.

Stage 이후 다음 명령어로 검토한다.

    git --no-pager diff --cached
    git status

검토 및 사람 승인 후 Commit을 진행한다.

STEP 7. Push

사람 승인 후 자신의 Feature Branch에 Push한다.

STEP 8. Pull Request

작업 목적, 변경 내용, 테스트 결과,
다른 팀원에게 미치는 영향과 문서 링크를 작성한다.

STEP 9. Team Review

다른 팀원 최소 1명이 검토한다.

필요한 수정 및 재검증을 진행한다.

STEP 10. Merge

테스트 및 검토 완료 후 합의된 담당자가
main에 병합한다.

진행 중인 작업을 보존하지 않은 상태에서
위 명령어를 일괄 실행하지 않는다.

AI Coding Assistant는 명시적 사람 승인 없이
Commit, Push, Merge, Deploy를 실행하지 않는다.

## 08. COMMIT CONVENTION — 커밋 작성 규칙

작은 기능 또는 명확한 변경 단위로 Commit한다.

Conventional Commits 형식을 기본 제안으로 사용한다.

| Prefix | 의미 |
|---|---|
| feat | 새로운 기능 |
| fix | 오류 수정 |
| docs | 문서 변경 |
| test | 테스트 추가 또는 변경 |
| refactor | 동작을 유지하는 코드 구조 개선 |
| chore | 개발 환경 및 관리 작업 |
| ci | 자동 검사 및 CI 설정 |

예시:

feat(frontend): add project dashboard

feat(backend): implement project API

feat(agent): add communication agent

fix(agent): handle missing requirements

docs: add development setup guide

chore: initialize shared repository structure

Commit 메시지는 변경 목적을 이해할 수 있도록
구체적으로 작성한다.

의미 없이 모든 작업을 하나의 Commit으로
합치지 않는다.

## 09. PULL REQUEST — 코드 통합 요청

Pull Request에는 다음 내용을 작성한다.

- Task ID
- 담당자
- 작업 목적
- 변경 내용
- 변경된 파일 및 담당 영역
- API Contract 변경 여부
- 테스트 실행 방법
- 실제 테스트 결과
- 화면 또는 실행 결과 증거
- 보안 및 개인정보 검토
- 알려진 문제 및 제한사항
- Google Drive 문서 링크
- 다른 팀원에게 필요한 인계 사항

다른 팀원 최소 1명의 검토를 받는다.

미해결 오류나 승인 관련 결함이 있는 기능은
검증된 기능으로 병합하지 않는다.

## 10. CODE REVIEW — 코드 검토

검토자는 다음 내용을 확인한다.

- 담당 영역을 준수했는가?
- 기존 기능을 손상시키지 않았는가?
- 공통 API Contract와 일치하는가?
- 보안 및 권한 규칙을 준수했는가?
- 실제 테스트를 실행했는가?
- 정상 및 오류 상황을 처리하는가?
- 코드와 기술 문서가 일치하는가?
- 다른 팀원이 이해하고 재현할 수 있는가?

AI가 작성했다는 이유만으로
코드의 정확성을 신뢰하지 않는다.

문제가 있으면 수정 이유와 영향을 설명한다.

검토 결과와 필요한 변경을 Pull Request에 남긴다.

## 11. MERGE CONFLICT — 코드 충돌 해결

충돌이 발생하면 작업을 중단하고
충돌한 파일과 변경 목적을 확인한다.

관련 담당자와 협의하여 해결 방향을 결정한다.

다른 팀원의 변경 내용을 이해하지 못한 상태에서
전체 덮어쓰기 또는 삭제를 진행하지 않는다.

Force Push를 사용하지 않는다.

git reset --hard 및 git clean 같은
파괴적 명령어는 명시적 승인 없이 사용하지 않는다.

충돌 해결 후 관련 기능을 다시 테스트한다.

## 12. SHARED API CONTRACT — 공통 인터페이스

Frontend, Backend, Agent는
합의된 API Contract로 연결한다.

다음 항목을 공통으로 관리한다.

- Endpoint
- HTTP Method
- Request Schema
- Response Schema
- Entity ID
- Status Enum
- Error Code
- Authentication
- Document Version
- Content Hash
- Idempotency Key

공통 API와 Schema를 변경하기 전
관련 담당자 모두에게 영향을 설명한다.

변경 후 API Contract, Fixture,
관련 코드 및 기술 문서를 함께 갱신한다.

미구현 API는 합의된 Mock Fixture로 개발한다.

Mock 성공과 실제 API 연동 성공은 구분한다.

## 13. SECURITY — 보안 및 개인정보

다음 정보를 GitHub에 업로드하지 않는다.

- 실제 API Key
- Access Token
- Password
- OAuth Credentials
- 실제 .env 파일
- 개인 및 고객 정보
- 회사 기밀 자료
- 실제 계약서 및 견적서
- 로컬 Database
- 민감정보가 포함된 Log

.env.example에는 실제 비밀 값을 입력하지 않는다.

교육용 합성 데이터와 이용 조건이 확인된
공개 데이터만 사용한다.

STUDIO45 실무 데이터 및 PROJECT 1 데이터를
이번 프로젝트에 혼합하지 않는다.

비밀정보가 노출된 경우 즉시 팀원에게 공유하고
해당 Key 또는 Token의 폐기 및 교체를 진행한다.

Git에서 파일을 삭제하는 것만으로
과거 Commit의 비밀정보가 제거되는 것은 아니다.

## 14. AI DEVELOPMENT RULES — AI 활용 규칙

각 팀원은 자신에게 적합한 AI 도구를 사용할 수 있다.

AI Coding Assistant를 사용하기 전
AGENTS.md의 공통 개발 지침을 제공한다.

자동으로 읽지 않는 AI 도구는
별도 설정 또는 프롬프트로 지침을 적용한다.

AI가 작성한 코드의 책임은 담당 개발자에게 있다.

AI에게 다른 팀원의 코드 수정,
승인 우회 또는 외부 실행 권한을 임의로 부여하지 않는다.

AI의 제안과 실제 사람이 내린 결정을 구분한다.

중요한 개발 과정, 프롬프트, 모델 및
문제 해결 기록은 기술 문서에 남긴다.

API Key와 기밀정보를 AI 프롬프트에 입력하지 않는다.

## 15. HUMAN APPROVAL — 사람의 최종 승인

AI는 업무 초안과 판단을 제안한다.

Backend는 데이터, 계산, 검증 및 권한을 통제한다.

사람은 최종 승인 및 의사결정을 담당한다.

AI는 스스로 견적, 이메일, 인보이스 또는
업무 문서를 승인할 수 없다.

고객의 무응답, 불명확한 답변 및 조건부 승인을
최종 고객 승인으로 처리하지 않는다.

승인 대상의 내용이나 버전이 변경되면
새로운 검증 및 승인이 필요하다.

P0에서는 실제 계약, 청구, 결제, 송금,
세금계산서 발행 및 외부 이메일 발송을 하지 않는다.

## 16. TESTING — 테스트 및 검증

기능 개발 후 반드시 실제 테스트를 실행한다.

테스트 상태:

- PASS
- FAIL
- REVIEW_REQUIRED
- NOT_TESTED

테스트 기록에는 다음을 포함한다.

- 테스트 목적
- 입력 데이터
- 실행 방법
- 예상 결과
- 실제 결과
- 테스트 상태
- 오류 및 해결 방법
- 재검증 결과

실행하지 않은 테스트는 NOT_TESTED로 기록한다.

Demo Mode에서는 AI 응답을 Fixture로
대체할 수 있다.

DB, 계산, 검증, 승인, 버전, 지급 및
상태 변경은 실제 로직으로 실행한다.

제품 QA 30건과 공식 과제의 주장 30종
팩트체크는 별개의 요구사항이다.

강사의 명시적 승인 없이 공식 필수 과제를
생략하거나 대체하지 않는다.

## 17. DAILY TEAM COLLABORATION — 일일 협업

다음 운영 시간은 MASTER PLAN의 제안이며,
실제 팀 합의 후 조정한다.

09:30 — Daily Stand-up

- 오늘의 개발 목표
- 현재 진행 상황
- 선행 작업 및 필요한 자료
- 막힌 문제
- 다른 담당자와 협의할 사항

수업 중 — Independent Development

- 각자 담당 기능 개발
- AI 도구 활용
- 테스트 및 문제 해결
- 개발 과정 기록

17:30 — Daily Documentation

- 오늘 개발 과정 정리
- 결과 및 테스트 기록
- 기술 문서 업데이트
- 다음 작업 정리

수업 종료 전 — Share & Review

- 공식 Google Drive 저장
- 팀원에게 문서 및 코드 링크 공유
- 작업 상황 상호 검토
- 다음 작업 및 인계 사항 확인

## 18. DOCUMENTATION — 문서화 및 저장소

GitHub:

- Source Code
- Commit History
- Pull Request
- Technical README
- Code Review

Google Drive:

- MASTER PLAN
- Decision Log
- Daily Development Log
- API Contract
- Technical Documentation
- Test Evidence
- Handover
- Presentation
- Final Deliverables

공식 TEAM HOPE Google Drive:
https://drive.google.com/drive/folders/12i2kVbPpF05v0bwA6YI27f8qarDOxVdR

일일 개발일지:
https://drive.google.com/drive/folders/18EG1D3dT-0DH0BlkkevV0ur7fxtBg8se

문서 파일명 규칙:

P2_영역_문서명_담당자_YYYYMMDD_vN.N

문서에는 목적, 기획, 개발 과정,
AI 협업, 오류 해결, 테스트, 결과,
코드 링크 및 인계 정보를 포함한다.

기존 공식 문서를 임의로 덮어쓰거나 삭제하지 않는다.

새로운 개정본은 버전을 증가시켜 관리한다.

실제 저장 및 링크 확인 후 팀원에게 공유한다.

## 19. HANDOVER — 팀원 인계

기능 개발을 완료한 담당자는
다음 정보를 다른 팀원에게 제공한다.

- 기능 목적
- 시스템 구조
- 변경된 코드 및 파일
- 설치 방법
- 실행 명령어
- 환경변수 설정 방법
- API 요청 및 응답 예시
- 테스트 방법 및 결과
- 알려진 오류 및 제한사항
- GitHub 및 Google Drive 링크

다른 팀원이 문서를 보고 실행할 수 있어야 한다.

업무를 분담하더라도 시스템 전체의 구조와
작동 방식을 함께 학습한다.

## 20. DEFINITION OF DONE — 완료 기준

- [ ] 기능 구현 완료
- [ ] 실제 실행 확인
- [ ] 정상 및 오류 테스트 완료
- [ ] 개발 과정 문서화
- [ ] 기술 구조 및 구현 방법 설명
- [ ] GitHub 코드 링크 기록
- [ ] 공식 Google Drive 저장
- [ ] 실행 및 인계 가이드 제공
- [ ] 다른 팀원의 검토 및 필요한 재현 확인

구현 완료와 최종 DONE 상태를 구분한다.

문서화, 테스트 및 인계가 완료되지 않은 작업은
최종 DONE으로 표시하지 않는다.

## 21. GITHUB PROTECTION LIMITATIONS

현재 프로젝트의 GitHub Organization 무료 플랜에서는
Private Repository에 설정한 Branch Ruleset을
강제할 수 없음을 이전 설정 과정에서 확인했다.

현재 운영 방향:

- Repository의 Private 상태 유지
- GitHub Team 유료 플랜으로 변경하지 않음
- Feature Branch 사용
- Pull Request 사용
- 팀원 최소 1명 Review
- 테스트 및 사람 승인 후 Merge
- GitHub Actions를 통한 자동 검사 가능성 검토

AGENTS.md와 CONTRIBUTING.md는 협업 지침이며
기술적인 Branch Protection과 동일하지 않다.

GitHub Actions 검사가 추가되더라도
현재 설정에서 Merge를 강제 차단할 수 있다고
가정하지 않는다.

모든 팀원이 공통 규칙을 준수해야 한다.

## 22. GOVERNANCE — 공동 운영 및 개정

본 문서는 팀 검토 전 V0.1 초안이다.

팀원 공동 검토 및 합의 후
공식 협업 지침으로 적용한다.

변경 사항은 Decision Log에 기록하고,
필요한 경우 MASTER PLAN과 AGENTS.md를
함께 업데이트한다.

공통 규칙 변경은 개인이 단독으로 결정하지 않는다.

---

TEAM HOPE

ONE TEAM. ONE REPOSITORY. ONE MASTER PLAN.

DEVELOP INDEPENDENTLY. LEARN TOGETHER.

DOCUMENTATION FIRST.
NO DOCUMENTATION, NO COMPLETION.
