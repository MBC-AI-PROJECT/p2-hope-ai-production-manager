# STEP 22 고객 업무 공간 후보

## 격리 실행

개발 Worktree 루트에서 아래 명령을 실행한다. PostgreSQL의 임시 데이터 디렉터리, 서버 주소, 임의 포트, TEST DB 이름을 검사한다. 발표 서버는 그대로 두고 새 터미널 두 개를 사용한다.

```powershell
C:\workspace\p2-hope-ai-production-manager\.venv\Scripts\python.exe -B -m scripts.run_office_candidate
```

client-a, client-b, admin에 사용할 서로 다른 임시 암호를 숨김 입력한다(각 12자 이상). 서버 종료 시 계정과 문의도 사라진다. 공동 DB용 계정이나 접속 URL은 필요하지 않다.

```powershell
cd frontend
$env:VITE_OFFICE_CANDIDATE='1'
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

http://127.0.0.1:5174 에서 고객 공간으로 들어가 client-a로 로그인한다. 제작 문의를 등록하고 내 프로젝트에서 확인한다. 로그아웃 후 관리자 공간에서 admin으로 로그인하여 같은 프로젝트와 메시지 식별자, 원문을 대조한다.

## 후보 API

접두사 `/api/v1/office`. 모든 POST에 `X-Office-Request: 1`을 사용한다. 문의와 추가 메시지는 UUID 형식의 `Idempotency-Key`도 요구한다. 서버가 발급한 쿠키는 브라우저가 같은 출처의 프록시에 보낸다. 목록은 `{"items":[...]}` 형태다.

| 메서드 및 경로 | 접근 | 입력 및 결과 |
|---|---|---|
| POST /login | 임시 계정 | username, password → role |
| GET /session | 로그인 | role |
| POST /logout | 현재 브라우저 | logged_out |
| POST /inquiries | CLIENT | title, body, shoot_date(날짜 또는 null), budget_krw(정수 또는 null) → 201 project_id, message_id |
| GET /inquiries | ADMIN | 메시지 목록 |
| GET /projects | 로그인 | 허용된 프로젝트 목록 |
| GET /projects/{project_id} | 로그인 | project_id, title, status, revision |
| GET /projects/{project_id}/messages | 로그인 | message_id, project_id, author, created_at, body, project_revision |
| POST /projects/{project_id}/messages | CLIENT 소유 프로젝트 | body → 201 project_id, message_id |
| GET /projects/{project_id}/documents | 로그인 | 소유권 검사 후 빈 목록. 승인 버전·수신자별 전달 계약 대기 |

401은 로그인 실패·세션 부재·만료, 403은 역할·요청 출처 제한, 404는 프로젝트 부재 또는 고객 범위 밖, 409는 멱등 키 내용 충돌, 422는 입력 오류다. 고객과 역할은 서버 계정에서 결정한다.

## DB 및 권한

office.account → public.client, office.session → office.account, office.message → office.account 및 public.project. 새 프로젝트는 기존 B02 서비스와 동일한 생성 함수를 사용한다. 작성자 행 잠금과 (author, request_key) 유일 제약을 적용한다. 최초 프로젝트와 메시지는 같은 트랜잭션에서 저장한다. 웹 문의 원문은 별도 메시지 테이블에 저장하며 수신 이메일 원장은 유지한다.

초기 후보의 세션 수명은 30분이었다. 현재 세션 정책은 [Hosted Office 실행 가이드](step37-office-supabase.md#office-session-01)를 따른다. 비밀번호는 계정별 salt와 PBKDF2 검증값으로, 세션은 임의 토큰의 SHA-256으로 저장한다. 브라우저 쿠키에는 HttpOnly와 SameSite=Strict를 적용한다. HTTP loopback 개발 후보이며 운영 HTTPS, 계정 발급·회수, 로그인 시도 제한, 데이터 보존 정책과 정식 마이그레이션은 공동 검토 대상이다. ADMIN은 기존 승인 토큰을 발급받지 않는다.

## AI PM 인계

관리자 조회의 project_id, message_id, project_revision을 이용해 입력 메시지와 현재 프로젝트를 식별한다. 후속 PM 요청의 expected_project_revision에는 업무 실행 직전에 확인한 revision을 사용한다. Agent의 프로젝트 범위, 지시·실행 ID, 실행 endpoint 및 응답 계약은 김형석 담당자와 합의 후 연결한다. 현재 PM은 미리보기다.

## 변경분 반영

Frontend 패치는 STEP 21부터의 변경을 포함한다. 최신 main과 다른 feature/frontend의 router.tsx, DashboardPage.tsx, Header.tsx는 기능 단위로 대조한다. 독자 커밋 전체 적용은 피하고 브랜치의 기존 기능과 합친 후 npm test, lint, build 및 브라우저 검사를 다시 한다. Backend와 계약 문서는 별도 패치다.
