# STEP 05-1 실제 프로젝트 읽기 검증

- 일자: 2026-12-07 (KST)
- Frontend: `feature/frontend` / `785b304`, 기존 미커밋 변경을 포함한 작업 트리
- Backend 검증 기준: `b4fa5561f9816471defd9bb931d4b9ff0586d211`
- 범위: 승인된 합성 시연 DB의 읽기 전용 조회 및 Frontend 오류·Mock 회귀 확인

## 실제 PostgreSQL 연동

| 검증 항목 | 기대 결과 | 실제 결과 | 판정 | 증거 |
| --- | --- | --- | --- | --- |
| Backend 실행 위치와 버전 | 승인 위치에서 기준 SHA 실행 | 기준 Git 객체는 로컬에 존재. 등록된 별도 Backend worktree는 `9d59533`이며 선행 CSV 변경 9개가 있음. 승인 실행 위치 미확인 | REVIEW_REQUIRED | `git cat-file`, `git worktree list`, Backend `git status --short` |
| PostgreSQL 리스너 | 로컬 DB가 TCP 수신 | 서비스 Running, 5432 LISTENING | PASS | `Get-Service '*postgres*'`, `netstat -ano` |
| 승인 합성 DB 연결 | Backend가 승인 DB에 접속 | 설정 프로필과 인증 연결 확인 대기 | NOT_TESTED | 현재 셸·사용자·시스템 범위에서 DB 이름 및 읽기 토큰 설정의 존재 여부만 확인 |
| B41 직접 조회 | 무인증 HTTP 200, `ok`, `demo` | `127.0.0.1:8000` 연결 거부, HTTP 응답 없음 | FAIL | `curl` 종료 코드 7, 8000 리스너 없음 |
| B03 직접 조회 | HTTP 200, 10건, `next_cursor=null` | B41 단계에서 중단 | NOT_TESTED | 실제 B03 응답 없음 |
| B04 직접 조회 | HTTP 200, `기업 홍보영상`, `inquiry`, revision 1, `contract_id=null`, `contract=null` | B41 단계에서 중단 | NOT_TESTED | 실제 B04 응답 없음 |
| Vite 경유 조회 | 5173을 통해 B41/B03/B04 응답 확인 | 기존 5173 Vite는 응답. B03 프록시 사전 점검에서 서버 측 토큰 누락 401 반환 | NOT_TESTED | 리스너 PID 30496, `/projects` HTTP 200, `/api/v1/projects?limit=20` HTTP 401 |
| Chrome 목록 및 상세 | Backend 조회 10건, PRJ-001 클릭·직접 열기·새로고침 모두 같은 상세와 `계약 정보 없음` 표시 | 승인 Backend와 Vite 성공 응답 대기 | NOT_TESTED | 실제 조회 화면 증거 없음 |

## 이전 격리 기록과 이번 Frontend 확인

| 검증 항목 | 기대 결과 | 실제 결과 | 판정 | 증거 |
| --- | --- | --- | --- | --- |
| 이전 인프로세스 검증 | FastAPI fixture B41/B03/B04, Vite 전달, 401/404, 프록시 차단, 기본 비활성화, adapter 검증 | 이전 결과 6개 묶음 PASS | PASS | `C:\workspace\P2_FE_DAY04_VALIDATION_20261207\in-process-test-results.json` |
| 이전 전체 fixture harness | FastAPI fixture 기동 및 Chrome 시나리오 진행 | FastAPI 기동 시간 초과로 중단. 이번 재확인에서 기존 `.venv`가 찾는 Python 3.12 경로를 사용할 수 없었음 | FAIL | 같은 폴더의 `fixture-test-results.json`, Python fixture import 실행 결과 |
| 이번 격리 401 | Projects 화면에 인증 안내 표시 | `Backend 인증이 필요합니다.` | PASS | Chrome 화면 캡처 및 접근성 트리, 5174의 `/projects?source=backend` |
| 이번 격리 404 | 존재하지 않는 합성 ID에 프로젝트 없음 표시 | `프로젝트를 찾을 수 없습니다.`와 `PRJ-999` 표시 | PASS | Chrome 화면 캡처 및 접근성 트리, 5174의 `/projects/PRJ-999?source=backend` |
| Mock 상세 링크 | Dashboard, Portfolio, Inbox의 링크 목적지가 Mock 상세 표시 | 각 화면에서 읽은 href를 Chrome 주소창에서 열어 Dashboard A, Portfolio D, Inbox A의 `프로젝트 상세 · UI MOCK`을 확인. 링크 클릭 자체는 미검증 | PASS | Chrome 접근성 트리의 링크 href와 상세 heading |
| Frontend lint 및 build | 두 명령 모두 종료 코드 0 | 두 명령 모두 종료 코드 0 | PASS | `npm.cmd run lint`, `npm.cmd run build` |

이번 오류 화면 검증에는 8000의 임시 Node HTTP fixture와 5174의 별도 Vite를 사용했다. Fixture는 health 200과 Projects 401, PRJ-999 404를 반환했다. 401·404 화면 캡처는 작업 대화에 남겼으며 브라우저 주소창·프로필·토큰은 캡처에 포함되지 않았다. 두 임시 프로세스를 종료하고 기존 5173 Vite를 보존했다. 제품 소스 변경 없이 이 검증 기록을 추가했다.

## 재개와 인계

승인된 Backend 실행 위치와 로컬 비밀 설정 프로필을 확인한다. 필요한 설정은 `P2_API_DATABASE`, `P2_DB_PASSWORD`, `P2_DEMO_READ_TOKEN`이다. 승인된 기동 절차로 기준 SHA와 PostgreSQL 연결을 확인한 뒤 B41 → B03 → B04를 직접 검증한다. 기존 5173 Vite 사용 여부를 확인하고, 동일한 조회 토큰을 서버 프로세스에 공급한 뒤 Vite API와 Chrome을 순서대로 검증한다. Chrome에서 PRJ-001 클릭, 직접 열기, 새로고침을 각각 B04와 대조하고 화면 증거를 남긴다. 팀 검토와 공식 Drive 등록은 별도 승인 후 진행한다.

## 재실행 · Frontend `00f6e2b`

| 검증 항목 | 기대 결과 | 실제 결과 | 판정 | 증거 |
| --- | --- | --- | --- | --- |
| B41 직접 조회 | 8000에서 무인증 HTTP 200 | 5432는 수신 중이며 8000은 연결 거부. 5173 리스너도 없음 | FAIL | `netstat -ano`, `curl` 종료 코드 7 |
| Backend 시작 전제 | 기준 SHA 실행 위치, Python, 합성 DB·Reader 설정 확인 | 로컬 `.env`에서 DB 비밀번호 항목의 존재를 확인. DB 이름과 Reader 토큰 설정은 미확인. Python Launcher가 설치된 인터프리터를 찾지 못했고 기존 가상환경의 Python 경로도 동작하지 않음 | REVIEW_REQUIRED | 설정명 존재 검사, `git worktree list`, `py -0p`, 가상환경 `python.exe -V` |
| B03·B04 → Vite → Chrome | 실제 목록 10건 및 PRJ-001 상세 확인 | B41 단계에서 계속 중단 | NOT_TESTED | 실제 API 응답 및 화면 증거 없음 |
| 최신 Frontend 회귀 | 프록시 테스트·lint·build 통과 | 테스트 3개 통과, lint·build 종료 코드 0 | PASS | `npm.cmd test`, `npm.cmd run lint`, `npm.cmd run build` |

## PR #4 병합 예상본 검토 · 2026-12-07 KST

`main`은 `9f3226237d6f799d89ee2f9dd5b1aee8b3e3c0be`, Frontend는 `00f6e2b45ffaeab19f2fac2b205eefdb7eacfaae`, Backend 브랜치는 `b2a808cce4c9953eb7bad7596208f2e4a5bab08a`다. Backend PR #2·#3의 병합을 GitHub에서 확인했다. PR #4는 `open`, `draft=true`, `merged=false`, `mergeable=true`였고 리뷰 제출 목록은 비어 있었다.

병합 예상 트리 `fc25aa7a35b198b95a4d1422910df9fa208ceb3b`의 추적 파일 276개를 `git ls-tree -r`로 목록화하고 ZIP archive로 모두 풀었다. PR 변경은 Frontend의 97개 추가 파일이다. 병합 예상본 기준 Frontend 98개는 루트·설정 11개, 문서 25개, 소스 55개, 에셋 5개, 테스트 폴더 2개다. Backend 55개, 루트 테스트 26개, 공통 문서 52개, 데이터 19개도 전체 목록에 포함했다. 정적 교차 검토는 양쪽 실행 가이드, Vite Proxy와 Reader 우선순위, Projects DTO·목록·상세 및 페이지 재시도 분기, Backend 권한·라우트·스키마·DB 연결, OpenAPI v0.14 후보, CI와 계약 테스트에 집중했다.

| 검증 대상 | 기대 결과 | 실제 결과 | 판정 | 증거 |
| --- | --- | --- | --- | --- |
| 기준 및 충돌 | Backend 포함 main과 Frontend의 병합 가능 | Backend ancestor 종료 0. 병합 예상 트리 생성 및 PR `mergeable=true` 확인 | PASS | `git fetch origin`, `git merge-base --is-ancestor`, 격리 `git merge-tree`, GitHub PR #4 |
| 변경과 비밀정보 검사 | 공백 오류와 실제 환경 파일·비밀 패턴 없음 | `git diff --check` 통과. 병합 트리에서 실제 `.env`와 검사한 URI·GitHub 토큰·개인 키 패턴 미검출 | PASS | `git diff --check`, `git ls-tree`, 파일명만 반환하는 `git grep` |
| Frontend 격리 회귀 | 테스트·lint·build 통과 | 프록시 3개 통과, lint·build 종료 0 | PASS | 병합 예상본에서 `npm ci --offline`, `npm.cmd test`, `npm.cmd run lint`, `npm.cmd run build` |
| Backend 소켓 없는 계약 회귀 | 계약 및 오류 경로 통과 | Python 3.12.15에서 7개 통과, Starlette 경고 1개 | PASS | `python -m pytest tests/test_be03_read_api.py -q` |
| Backend DB 회귀 | 일회용 격리 DB에서 읽기 회귀 통과 | DB 케이스 2개 SKIP | NOT_TESTED | `P2_RUN_DB_TESTS=0`, pytest 요약 |
| 실제 B41 | 8000에서 무인증 HTTP 200 | 8000 연결 거부. 5432는 수신 중. 승인된 시연 프로필 미확인 | FAIL | `netstat -ano`, `curl` 종료 7 |
| 실제 B03·B04, Vite, Chrome | 프로젝트 10건과 PRJ-001 상세·새로고침 확인 | 승인된 시연 환경이 없어 B41 다음 단계는 중단 | NOT_TESTED | HTTP 응답과 실화면 증거 없음 |
| 최신 Chrome 오류·Mock 회귀 | 401/404, 연결 실패, 페이지 오류 후 행 유지·재시도, 샘플 링크 | 위 섹션에 이전 화면 증거가 있음. 이번 병합 예상본의 화면 회귀는 미실행 | NOT_TESTED | 최신 트리에서는 프록시 단위 테스트와 UI 분기 정적 검토만 수행 |
| GitHub CI | 해당 head의 Repository CI 성공 | Repository Structure and Security Check 성공. 앱 테스트는 로컬 실행으로 검증 | PASS | [GitHub Actions run 47773002225](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/actions/runs/47773002225) |
| 팀 검토 | 팀원 1명 이상 제출 | GitHub 리뷰 제출 0건, PR 초안 | REVIEW_REQUIRED | PR #4 및 리뷰 목록 |

기존 Backend 가상환경이 가리키는 Python 3.12 실행 파일을 사용할 수 없어 격리 폴더에 Python 3.12.15와 `requirements.txt` 의존성을 설치했다. 이후 실제 연동에는 Backend 담당자가 승인한 합성 시연 프로필 경로와 `P2_READ_TOKEN`(이전 환경은 `P2_DEMO_READ_TOKEN`)이 필요하다. 로컬 DB 설정은 `P2_API_DATABASE`, `P2_DB_PASSWORD`, 공동 Supabase 설정은 승인된 `DATABASE_URL`을 확인한다. 프로필 값은 비밀 설정에서 주입한다. 기존 작업 트리의 기록에 이 섹션만 추가했으며 PR 갱신은 별도 커밋·푸시 승인 후 진행한다.
