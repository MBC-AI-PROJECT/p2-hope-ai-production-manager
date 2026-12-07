# P2 BE-03 — API Contract 및 Backend Architecture

AI PRODUCTION MANAGER | HOPE | Data & Backend | 이진욱 | 2026-12-02 | v0.2

상태: REVIEW (Backend 개발용 설계 제안). 팀 승인본 아님. STEP 04-2/04-3의 검토 결과와 STEP 04-4/04-5의 구현·검증 기준을 통합한다. 신규 API 구현·실행은 아직 NOT_TESTED. 기존 MASTER PLAN과 FE 문서를 변경하지 않는다. v0.2는 MASTER PLAN v0.4 및 AI Agent Plan v0.2의 Harness 보강안을 반영한 검토본이다. 공통 API Contract v0.3 및 응답 schema_version 1.1은 유지한다.

## 1. 목적 및 범위

기존 PostgreSQL 27개 업무 테이블과 합성 데이터를 FastAPI로 읽어 Dashboard, Inbox, Agent 도구의 연동 기반을 구축한다. API가 실제 DB를 조회해야 하며 UI Mock을 실제 업무 Demo로 보고하지 않는다. 이번 구현은 로컬 합성 DEMO의 GET 7개만 대상으로 한다. POST/PATCH, 문서 생성·승인·지급, RAG, Agent 실행 등록, LIVE, 배포는 제외한다. 이후 BE-03 쓰기 기능 및 나머지 업무 조회는 팀 협의와 별도 작업으로 진행한다.

## 2. 확인된 근거 및 현재 상태

- MASTER PLAN v0.3 §7~8: `/api/v1`, `/agent/v1`, JSON UTF-8, 문자열 ID, UTC 시간, KRW 정수, data/meta 성공 봉투, error/request_id 오류 봉투, 목록 기본 20/최대 100, cursor, 역할별 권한, POST/PATCH 멱등 키, revision/version. 공동 합의안이며 승인 기록 미확인.
- FE API 매핑 v0.1: B41/B03/B04/B06/B40/B01/B13을 우선 구현 대상으로 채택하는 제안. FE는 Dashboard/Inbox 우선 개발 계획. Agent는 정상·누락 문의 시나리오와 도구 계약 준비 계획. 두 담당의 실제 실행 기능은 일지에서 미검증.
- 12/1 BE-01 8개 데이터 검사 및 6개 회귀 PASS 기록; BE-02 DB 통합 테스트 6 PASS, 경고 2건. 개발 DB 실제 27개 업무 테이블 + alembic_version, 초기 고객 10/프로젝트 10/이메일 10/단가 20/출처 5 = 55행, inquiry 10개, 나머지 업무 테이블 22개는 0행. 최초 Seed 55건, 재실행 신규 0건. 12/2에는 서비스 접속 가능 상태만 확인했으며 오늘 행 수는 아직 재조회하지 않았다. 줄 끝 공백 정리 후 DB 전체 테스트 재실행하지 않았음.
- Windows 11, Python 3.12.10, PostgreSQL 18.7, FastAPI 0.165.0, SQLAlchemy Core 2.1.9, Psycopg 3.3.9, Alembic 1.20.1, pytest 9.2.0, HTTPX 0.29.0 (12/1 기록); 12/2 Python 및 pip check, PostgreSQL Running/5432 accepting connections 확인.
- Git: origin 공식 Private repo, feature/backend-data, HEAD e3d071d01b6b9f56213741d6284a531fd27fb8b3, fetch 뒤 원격 대비 0/0, clean. main 2e995e5 Initial commit, README.md만 존재(12/2 사용자 출력). Backend 39개 추가 파일, 공통 SETUP 9개 추가 파일. 동일 경로 변경 없음. `git merge-tree --write-tree HEAD origin/feature/shared-repo-setup` 결과 271fb1f26b5b7e56c150708d567caa08a56fd576, exit 0, clean 유지. 실제 merge 및 병합 후 실행은 미수행. GitHub 커넥터 404; 원격 검증은 사용자 fetch 결과에 근거.
- SETUP의 .env.example은 APP_MODE, BACKEND_API_URL, AGENT_API_URL, GEMINI_API_KEY, OPENAI_API_KEY, DATABASE_URL, BACKEND_SERVICE_TOKEN의 예시값만 존재. 기존 DB는 P2_DB_PASSWORD 및 허용 DB 이름 사용. .gitignore에 기존 CSV/SQL/테스트를 제외하는 직접 규칙 없음. data/.gitattributes의 CSV CRLF, JSON/MD LF 규칙 유지. 공통 파일 이동·수정 및 실제 병합은 팀 합의 전 금지.

### 2.1 12/2 개정안 영향 검토

MASTER PLAN v0.3/v0.4의 06절(데이터·RAG·ERD), 07절(API), 08절(상태·승인·Demo), 10절(BE 책임), 12절(일정)의 추출 본문을 비교한 결과 모두 동일했다. AI Agent Plan v0.2는 Model+Harness, Skill, Tool Registry, 제한된 tool loop, Recovery 및 AE01~AE20 평가 후보를 보강한다. 두 문서 모두 공동 검토안이다. 강의 교재 원본은 이번 검토에서 직접 확인하지 않았다. 기존 PostgreSQL·API·ERD를 변경할 근거는 없다. GraphRAG/Neo4j, LangGraph, MCP, RAGAS, LoRA/QLoRA를 이번 BE 구현에 추가하지 않는다.

## 3. 구조 및 책임 경계

```text
Frontend / Agent -- HTTP JSON --> backend/main.py
  --> middleware + Router + Pydantic + auth/DB dependencies
  --> Service (업무 규칙) --> Repository (SQLAlchemy Core SELECT)
  --> PostgreSQL (기존 backend/db/models.py)
  <-- 응답 DTO + envelope / 안전한 오류
```

추천 경로(필요 파일만 작성, 과도한 분리 금지):

```text
backend/
  main.py
  core/            # config, responses, exceptions, security, middleware
  api/             # dependencies; v1 router 및 7개 GET
  schemas/         # Pydantic DTO, 공통 봉투
  services/        # 조회·집계 규칙
  repositories/    # SQLAlchemy Core 쿼리
  db/              # 기존 connection, models, hashing, seed 보존
  migrations/      # 기존 0001_be02 및 SQL 보존
```

Frontend는 표시·입력, Agent는 분석·제안, Backend는 데이터·계산·검증, 사람은 승인. Agent는 DB 직접 접근 금지. 조회 API에는 승인·지급·상태 변경 경로가 없어야 한다. 모듈 import 시 DB 접속·비밀번호 prompt·DDL·seed 실행 금지. lifespan에서 명시적 설정으로 engine 구성/종료, 요청마다 connection 안전하게 정리. 기존 connection.py의 engine_for/verify_target 실제 시그니처와 DB 제한 재사용. 서비스 로직에 트랜잭션 경계 유지. 예외 발생 시 연결 반환. 임의 raw SQL 문자열 조합 금지; Core 바인딩 사용.

## 4. 로컬 DEMO 인증 및 DB 설정 — 임시 내부 구현안

공동 인증 방식 미합의. 이번에는 보호 API를 인증 없이 공개하지 않기 위한 개발 전용 read-only gate 제안이다. 공식 viewer/operator/approver/Agent 인증 구현으로 보고하지 않는다.

- `APP_MODE=demo`만 허용; 미설정 기본 demo, 그 외 값은 시작 또는 요청 시 명확히 거부. 루프백 `127.0.0.1:8000`으로 실행, 외부 공개 금지. CORS wildcard·credentials 허용 금지; 이번에는 브라우저 교차 출처 연동을 확정하지 않음.
- `P2_API_DATABASE` 명시: 개발 `p2_production_manager`, 테스트 `p2_production_manager_test`. 기존 DB allowlist 및 verify_target(이름, p2_backend, UTC, UTF8) 유지. 테스트에서는 DEV를 허용하지 않는다. 환경변수 P2_DB_PASSWORD가 없으면 서버 요청에서 대화형 prompt를 열지 않고 실패 처리. 실제 DATABASE_URL 전환은 협의 후 별도 작업. 비밀번호·DSN·SQL·예외 전문 응답/로그 금지.
- `P2_DEMO_READ_TOKEN`은 이번 로컬 GET 전용 임시 이름. 환경변수로 제공하며 코드/fixture/문서에 실값 저장 금지. 미설정은 보호 조회 실패(503 SERVICE_UNAVAILABLE), 누락·잘못된 Bearer는 401 UNAUTHENTICATED. 정확히 일치하는 토큰만 제한적인 synthetic 조회 허용. 상수 시간 비교 사용. 호출자가 전달한 role/actor 헤더 신뢰 금지. principal DB 테이블에 가짜 승인자를 생성하지 않는다. 토큰은 브라우저 번들·VITE_ 변수에 포함 금지, FE 실제 연결은 공동 인증 결정 후. 이 임시 gate는 실제 역할 기반 인증이나 Agent 서비스 인증이 아님.
- GET health만 최소 공개 로컬 진단 허용 제안. 설정 오류·DB 접속 실패에는 503, 내부 주소 및 자격증명 노출 금지. health 200은 지정 DB 확인과 실제 SELECT 성공을 의미하며 전체 기능 완료가 아니다.
- DB synthetic flag가 존재하는 데이터만 조회한다. 이메일/프로젝트는 부모 고객까지 synthetic 검증, 계약·승인·지급·실행은 합성 프로젝트 범위를 따라 제한. 비합성 데이터 조회 금지. health 외 보호 경로 인증 필수. 테스트 토큰은 실행 시 임의 생성 또는 테스트 전용 설정 주입. TEST DB 외 쓰기·seed·migration 금지.

### 4.1 Agent 연동 경계 보강 (v0.2)

- 임시 DEMO read token은 로컬 개발자의 합성 데이터 조회 전용이며 실제 Agent 인증이나 project별 권한 분리를 구현한 것이 아니다. 외부 Agent/FE에 공유하기 전 서비스 인증과 project scope 합의 필요. 실제 Agent용 토큰이 없는 상황에서는 개인 실험의 Mock/fixture를 사용한다. 모델 프롬프트·도구 인수에 토큰을 넣지 않는다.
- 프로젝트 상세/이메일 조회는 동일 프로젝트에 속한 행만 반환한다. 다른 프로젝트 이메일 혼입, 비합성 고객/프로젝트/이메일 접근을 차단한다. 이 검사는 사용자별 project ACL을 대신하지 않는다. ACL은 공동 합의 및 별도 구현 대상으로 남긴다.
- 조회 도구는 상태 변경, 승인 생성/결정, 업무 데이터 기록을 수행하지 않는다. SQL 읽기 전용 트랜잭션을 사용하고 기존 DB target 검사 및 안전한 연결 종료를 유지한다. DB 장애와 빈 조회를 구분한다.

## 5. 공통 HTTP 계약 (MASTER PLAN 기준 + 미합의 세부 제안)

성공 200: `{"data": ..., "meta":{"request_id":"req_...","schema_version":"1.1"}}`. 목록의 `data`는 `{"items":[],"next_cursor":null}`. 오류: `{"error":{"code":"NOT_FOUND","message":"...","details":{}},"request_id":"req_..."}`. FE 문서의 오류 meta 위치와 차이 있으므로 MASTER PLAN 구조를 내부 기준으로 사용하며 공동 합의 요청. 요청 ID는 서버가 생성, 오류 및 성공에서 동일 요청 추적. 오류 상세에 원시 입력 비밀값을 그대로 넣지 않는다. 401/403/404/409/422/429/503 등 MASTER PLAN 코드 유지, 미예상 서버 오류 500 INTERNAL_ERROR는 안전한 일반 메시지로 처리(세부 코드 제안). FastAPI 기본 422/404/405를 일관된 오류 봉투로 변환; 405의 코드 METHOD_NOT_ALLOWED 제안. OpenAPI에 정상/오류 스키마와 인증 요건 명시. 미구현 endpoint에 가짜 200/201 반환 금지.

조회 pagination: B01/B03/B06 limit 기본20/1~100. 문자열 ID 오름차순 keyset + limit+1; 다음 행이 없으면 next_cursor=null. cursor는 endpoint/필터/마지막 ID를 담은 검증된 opaque 문자열로 제안(권한 토큰 아님). 잘못된 cursor·limit·필터 422. 중간 데이터 변경에 대한 snapshot 보장 없음. 날짜 YYYY-MM-DD, datetime UTC ISO8601. null 유지; 결측을 0이나 빈 문자열로 변환하지 않는다. 조회 결과가 실제 빈 집합일 때만 정상적인 0 또는 빈 배열. 금액은 0 이상 정수, JS 안전 정수 상한 9007199254740991 검토 제안; 초과값을 조용히 반올림하지 않음.

## 6. 첫 7개 GET API — 세부 DTO는 공동 승인 전 개발용

| FE ID | 경로 | 입력 | data 출력 |
|---|---|---|---|
| B41 | /api/v1/health | 없음 | status='ok',schema_version='1.1',mode='demo' (정상 DB 검증 시) |
| B03 | /api/v1/projects | status?,limit?,cursor? | Page<Project> |
| B04 | /api/v1/projects/{id} | 문자열 id | Project + contract_id(nullable) 및 계약 요약(있을 때) |
| B06 | /api/v1/projects/{id}/emails | id,limit?,cursor? | Page<Email> |
| B40 | /api/v1/dashboard/summary | mode=demo 필수 | DashboardSummary |
| B01 | /api/v1/clients | limit?,cursor? | Page<Client> |
| B13 | /api/v1/rates | as_of 필수,kind? | {items:[Rate,...]} (pagination 미명시, 제안) |

B03 Project: project_id,client_id,project_family_id,title,status,revision,requirements,synthetic,contract_id(nullable; 목록에서는 생략 가능). FE title 필수이지만 기존 DB에 title 없음. 내부 DEMO 응답은 임시 표시 제목으로 requirements.video_type(비어 있으면 project_id)을 사용, 원본 제목으로 주장하지 않고 영속 저장하지 않는다. 이 결정은 제목 표시 방식 승인 아님. 프로젝트 제목 DB 컬럼 추가 또는 별도 저장 방식은 팀 합의 후 새 migration 검토. 목록 status는 MASTER PLAN 상태 enum만 허용. DB에 미정 상태가 있으면 검토 오류 처리, 임의 매핑 금지. Requirements는 아래 7개 필드만 명시적으로 출력; 기존 JSON 추가 필드 보존, 저장 수정 금지. B04 contract가 없으면 contract_id=null 및 contract 요약 null, 실제 존재하면 confirmed 지급만 집계; 복수 계약일 때 임의 하나 선택하지 않으며 409 REVIEW_REQUIRED(임시 오류 코드 제안)로 기록해 단일/복수 계약 계약을 협의한다. 실제 계약 없는 상태를 잔액 0 계약으로 생성하지 않는다.

B06 Email: email_id,project_id,source_message_id,sender,received_at,subject,body,synthetic. 프로젝트가 없거나 비합성이면 404; 존재하며 이메일이 없으면 items=[]; 수신과 email_draft 구분.

B01 Client: client_id,name,email(nullable),synthetic.

B13 Rate: rate_id,rate_version(양의 정수),kind=crew/equipment,name,unit,unit_price_krw,valid_from,valid_until,currency=KRW,synthetic. as_of는 명시 YYYY-MM-DD, valid_from<=as_of<=valid_until. 같은 rate_id의 유효 버전이 둘 이상이면 목록에 유효 버전들을 표시하는 초기 제안; 최신 버전 선택 정책은 BE-05 합의 필요. kind는 crew/equipment만 허용. CSV personnel은 이미 seed에서 변환. 안정적인 rate_id/version 정렬. 필드명 rate_version 및 목록 items는 FE 상세 DTO 미확정이므로 제안으로 기록한다. 만료 단가를 현재 유효 단가로 반환하지 않음.

B40 DashboardSummary: project_counts(실제 status별 카운트),pending_approvals,confirmed_paid_krw,outstanding_krw,failed_runs,as_of. synthetic 고객/프로젝트 범위, mode=demo만 허용. failed_runs는 demo 실행만; 나머지 업무 데이터에 mode 컬럼이 없는 것은 현재 합성 DB의 제한으로 기록. 여러 SELECT가 필요하면 일관된 읽기 스냅샷 사용 검토(REPEATABLE READ 또는 단일 SQL). 계약별 총액에서 confirmed payment만 차감, invoice/payment_allocation 조인으로 중복 합산하지 않는다. 지급·승인·Agent·프로젝트는 각 테이블/스코프에서 별도 집계. 음수 잔액 등 무결성 이상은 검토 오류 처리, 강제로 0 보정하지 않는다. 초기 DB가 유지되면 {inquiry:10}, pending_approvals=0, confirmed_paid_krw=0, outstanding_krw=0, failed_runs=0. 실제 조회로 산출해야 함. 예시 수치를 코드에 하드코딩 금지.

### 6.1 Communication Agent 우선 인계

| 내부 도구 후보 | 기존 API | 이번 범위 |
|---|---|---|
| get_project | B04 GET /api/v1/projects/{id} | 실제 조회 구현, project_id/revision/requirements/nullable 계약 요약 |
| get_project_emails | B06 GET /api/v1/projects/{id}/emails | 실제 수신 문의 조회, email_id/project_id/source_message_id/본문 및 pagination |
| create_email_draft | B08 POST /api/v1/email-drafts | 미구현; 문서 버전·hash·권한·멱등성 구현 후 별도 작업 |

B04/B06의 명시적 Pydantic 응답 모델과 OpenAPI 오류 모델을 우선 확보한다. 성공·404·401·422·503의 검증용 JSON 예시를 신규 Backend 소유 문서/fixture로 준비한다. 예시는 EXPECTED 또는 실제 테스트에서 확보한 OBSERVED를 명시한다. 기존 합성 ID PRJ-001/EML-001을 사용하며 Agent 문서의 proj_demo_001 등 설명용 ID를 실제 DB ID로 주장하지 않는다. 정보 누락 사례의 실제 ID와 정답은 기존 데이터 확인 및 AI 담당자 합의 후 정한다. 이메일 내용은 신뢰하지 않는 업무 자료로 전달하고 명령문으로 실행하지 않는다. 새 tool_name/version, call_id, stop_reason, token/cost 필드는 공통 API에 임의 추가하지 않는다. Harness/Tool Registry 자체는 AI 담당이며 BE는 검증 가능한 계약과 실제 조회를 제공한다.

## 7. 실제 Seed 필드 매핑

12/2 제공 CSV·models.py 출력 및 이전 첨부 seed.py의 intake()를 대조. 첨부 seed.py는 집계 오류 수정 전 버전이므로 매핑 확인에만 사용한다. 현재 Git 파일은 구현자가 읽어 일치 여부 확인. 기존 seed() 수정분 유지.

| 원본 CSV | DB | API 제안 |
|---|---|---|
| client.client_id/name/email | client.id/display_name/email | client_id/name/email |
| project.project_id/client_id/project_family_id | project.id/client_id/project_family_id | project_id/client_id/project_family_id |
| project.project_type | requirements_json.video_type | requirements.video_type |
| requested_budget_krw | requirements_json.budget_krw (int) | requirements.budget_krw |
| shoot_start | requirements_json.shoot_date | requirements.shoot_date |
| location_code | requirements_json.location_label | requirements.location_label |
| delivery_due | requirements_json.delivery_date | requirements.delivery_date |
| deliverable | requirements_json.deliverable_spec | requirements.deliverable_spec |
| 누락 키 목록 | requirements_json.missing_fields | requirements.missing_fields |
| shoot_end/shoot_days/included_revision_rounds | requirements_json 동일 키 | 보존, 이번 공개 DTO 미포함 |
| 초기 상태/개정 | project.status=inquiry/revision=1 | status/revision |
| email.email_id | email.id | email_id |
| email 기타 필드 | email 동일 키 | source_message_id,project_id,sender,received_at,subject,body,synthetic |
| rate.rate_id/version/kind | rate.id/version(int)/kind | rate_id/rate_version/kind |
| v0.1/personnel | 1/crew | 1/crew |
| rate 기타 필드 | rate 동일 키 | name,unit,unit_price_krw,valid_from,valid_until,currency,synthetic |

예상 사례(실행 결과 아님): CLI-001 합성 고객사 001 / PRJ-001 기업 홍보영상, 5,000,000원 희망 예산, shoot_date 2026-12-06, delivery_date 2026-12-12, SYNTH-SET-001, 4K 홍보영상 3분 1편. EML-001 수신 문의, RATE-P-01 감독 800,000원/person/day, rate_version 1, 유효 2026-12-01~31. 희망 예산은 실제 견적 총액이 아님.

## 8. 검증 계획 및 안전 조건

실제 검증 전 전 항목 NOT_TESTED. 테스트 데이터는 TEST DB 전용; 기존 테스트 파일을 약화·삭제하지 않는다. DB 없이 확인 가능한 봉투/입력/인증 테스트와 실제 PostgreSQL 통합 테스트를 구분. DB 비밀번호가 없으면 실제 DB 테스트는 NOT_TESTED 또는 skip 이유 기록; PASS로 보고 금지. TEST DB의 기존 데이터에 영향을 주지 않는 트랜잭션 rollback 또는 기존 검증된 fixture 구조 사용, 임의 drop/reset/truncate 금지. 개발 DB에는 GET 조회만. 외부 API 호출·라이브 데이터 금지.

| ID | 검증 내용 | 기대 결과 |
|---|---|---|
| API-01 | 앱 import, OpenAPI | 네트워크/DDL/대화형 입력 없이 import; 7개 GET 및 schema |
| API-02 | health 정상/DB 실패 | 실제 DB 확인 후 200; 장애 503, 비밀 미노출 |
| API-03 | 토큰 누락/오류/미설정 | 401/401/503, 보호 데이터 미반환 |
| API-04 | 프로젝트 목록·필터 | seed 유지 시 inquiry 10개, 올바른 필드 및 정렬 |
| API-05 | 프로젝트 상세·없는 ID | PRJ-001 매핑, contract null; 404 봉투 |
| API-06 | 이메일 조회 | PRJ-001 EML-001; 없는 프로젝트 404 |
| API-07 | 고객 조회 | CLI-001 매핑, seed 유지 시 10개 |
| API-08 | 단가 조회·유효기간 | as_of=2026-12-02에서 20개, crew 및 만료 필터 검사 |
| API-09 | pagination | limit=2, 다음 cursor로 이동, 중복 없는 조회, 마지막 null |
| API-10 | 잘못된 입력 | limit 0/101, 잘못된 status/kind/date/cursor →422 |
| API-11 | Dashboard 초기 집계 | 실제 조회에서 inquiry 10/나머지 0 (초기 seed 기준) |
| API-12 | Dashboard 정산 경계 | TEST DB의 합성 계약·confirmed/pending 지급·복수 배분 테스트, 계약별 합계와 pending 제외 확인 |
| API-13 | non-synthetic 접근 | 목록 및 상세/집계 노출 없음 |
| API-14 | 실패 응답 | request_id, 정해진 envelope, SQL/DSN/비밀번호 비노출 |
| API-15 | 모드·DB 격리 | live·잘못된 DB 선택 거부; 테스트가 DEV에 쓰지 않음 |
| API-16 | 기존 BE-01/02 회귀 | 기존 검증기/테스트 유지, 실제 실행 범위와 skip 분리 |

API-12는 기존 PRJ-003 fixture의 업무 정답(총 1,936,000, 확정 500,000, 잔액 1,436,000)과 연계 가능. 업무 승인/납품/권한 E2E PASS를 뜻하지 않는다. API-13은 비합성 fixture를 TEST transaction 내에서만 최소한 사용하고 실제 개인정보 금지. 추가 v0.2 검증: API-17 B04/B06의 OpenAPI 요청/응답 및 오류 스키마와 실제 JSON 일치, API-18 다른 프로젝트 이메일 혼입 방지 및 GET 전후 업무 데이터 불변, API-19 Agent 호출자 인증 미확정 상태에서 외부 연동 금지 및 비밀 미노출. 모두 NOT_TESTED이며 기존 16종과 함께 검증한다. API-16은 변경 영향에 따라 실행, DB 통합 전체는 접근 가능할 때 별도 증거. OpenAPI 1.1은 응답 schema_version 값이며 OpenAPI 규격 자체의 버전 번호가 아니다.

## 9. 공동 결정 필요 / 후속 작업

| ID | 안건 | 현재 결정 제안 및 제한 |
|---|---|---|
| C01 | 오류 request_id 위치 | MASTER PLAN 최상위; FE 예시 meta와 조정 |
| C02 | ACTION vs AUTOMATION_ACTION | DB/Master 기준 AUTOMATION_ACTION 제안 |
| C03 | project title | 임시 DEMO 표시만; 독립 컬럼 등 영속 저장 방식 합의 |
| C04 | 이메일 생성 고객/발신자/수신 시간 | 필수 입력 및 신규 프로젝트 연결 방식 합의; POST 보류 |
| C05 | payment rejected | 현재 DB pending/confirmed만 허용; 새 migration 팀 검토 |
| C06 | 인증/토큰/CORS | 임시 로컬 조회 gate만, 공식 역할/서비스 토큰 미확정 |
| C07 | Agent run/error/output_refs | BE-07 전 실제 저장 구조 및 polling 계약 검토 |
| C08 | 저장소 SETUP | 가상 병합 PASS, 실제 PR·Merge·동기화 순서 합의 |
| C09 | 목록 DTO/cursor/Rate | API 개발용 구조만; FE/AI 검토 후 확정 |
| C10 | 계약 다중성·Dashboard 모드 | 합성 scope 및 임시 다중 계약 오류; 실제 상태/집계 규약 합의 |
| C11 | 공통 DB 환경변수 | DATABASE_URL 도입 여부, 기존 DB 제한 및 credential 보호 |
| C12 | 문서 ready/status, 납품/청구 gate | BE-05/06 전 검토; 기존 migration 수정 금지 |

미확정 사항을 공동 결정으로 기록하지 않으며, 공식 API Contract·Decision Log의 변경은 팀 승인 후. 공개 자료 및 강사 승인, BERT·RAG 기사·공식 팩트체크 30종·뉴스저널·오프라인 Demo는 별도 필수 사항으로 남아 있다. 제품 QA 30종, FE 계약 테스트 30종과 혼동 금지. 12/2 범위 미확정 시 공식 필수 우선/P1 제거 제안은 MASTER PLAN 기준.

### 9.1 Agent 평가 및 실행 제어 후속 연계

AE01~AE20은 Agent 평가 후보이며 제품 QA 30종, FE 계약 테스트 30종, 공식 주장 팩트체크 30종과 별개다. BE-08에서 AI 담당자와 입력/기대 도구·인수/근거/정답/종료 조건/실행 증거/판정을 연결하는 데이터 구조를 협의한다. 기존 개발/평가 분리와 project_family_id 기준 누출 방지를 유지한다. BE-07은 기존 AGENT_RUN/AGENT_EVENT, request_id, 멱등 키, 버전 및 감사 이력을 기반으로 한다. 추가 계측·재개 endpoint는 합의 전 미구현. 모델 최대 5라운드, 도구 10회, BE 요청 시도 30회, 모델 30초/active run 120초는 AI Harness 제안이며 이번 BE GET API의 신규 제한값으로 임의 적용하지 않는다. 평가·비용·실시간 tool selection은 NOT_TESTED. DB 결정적 검증과 Agent 목표 달성을 구분한다.

## 10. 산출물 및 구현 완료 조건

STEP 04-4/05: 기존 코드 보존, 신규 backend API 모듈·tests/test_be03_read_api.py 등 최소 파일, GET 7개 실제 쿼리 구현, 로컬 안전 설정, OpenAPI 생성 가능, 테스트 명령/예상/실제/미검증 기록. 신규 API 기능의 가짜 정상 응답 없음. 구현 후 사용자 PowerShell에서 DEV 읽기 전용 확인과 TEST 통합 테스트 실행. `git diff --check` 및 상태 검토. 실제 Commit/Push/PR은 사용자 요청 및 팀 협의 후 별도 단계. 공통 shared/fixtures/ 및 다른 담당 경로 변경 금지. OpenAPI/공통 fixture 공식 인계는 STEP 04-8에서 팀 결정과 동기화. 개발일지에 실제 증거 기록. 이 문서는 REVIEW 상태이며 구현 후 새 버전으로 개정한다.

## 11. 근거 문서

- MASTER PLAN v0.4 공동 검토안: https://docs.google.com/document/d/1fwUkHwWjefK6Mm3oGN1SGcgpA8-4uC8J/edit
- AI Agent Plan v0.2 공동 검토안: https://docs.google.com/document/d/1LofHDn2gdkHSgQc0QA0gubtDSJebYn6L/edit
- MASTER PLAN v0.3: https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit
- BE 개발기획서 v0.1 (프로젝트 첨부 원본): P2_BE_개발기획서_이진욱_20261201_v0.1.md
- BE 12/1 일지: https://docs.google.com/document/d/1AVwK0WGjfF8yx47kk_5QqMJNRcwMy_jl/edit
- FE 12/1 일지: https://docs.google.com/document/d/1pskjB6AUX-G7yVYN0L-AiYSi2ZP2r24A7NDfkprGhCw/edit
- AI 12/1 일지: https://docs.google.com/document/d/1d2ZZtml2o4l0y8n-fmoCr2BdoJV2F8Hz/edit
- FE API 매핑: https://docs.google.com/document/d/1AucuhS7rqgVIO0Wdtyicd4bcItVyddRToB7jNNvvXsw/edit
- PostgreSQL 구현 및 검증 v0.2: https://docs.google.com/document/d/1jRoOklfoHbj3Sde6wVoHslBE1oEflJGp/edit
- DB Architecture/ERD: https://docs.google.com/document/d/1na3mzpSTm5Qhoqk7uLtknshgXKs8r3tf/edit
- GitHub: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/feature/backend-data
- 12/2 사용자 PowerShell 출력: git fetch/branch/diff/merge-tree, CSV 4개 샘플 및 models.py 전문. 이전 첨부 seed.py intake() (매핑만 확인).

## 12. 변경 이력 및 저장 정책

- v0.1: BE-03 조회 7개, DB/CSV 매핑, 로컬 인증, API 계약, 가상 병합 및 테스트 설계.
- v0.2: 12/2 개정안 대조 결과, Communication 도구 우선 인계, synthetic/project 데이터 경계, OpenAPI 및 오류 fixture, API-17~19, BE-07/08 평가 연계를 보강. API/ERD/업무 상태 변경 없음. 실제 구현·검증·공동 승인 없음.
- 로컬 및 Git의 기존 버전은 보존. 공식 Drive 저장은 담당자 검토 및 구현 검증 이후 진행하며, 새 버전의 내용·위치·링크 검증 후 동일 담당 문서의 이전 Drive 버전만 휴지통 이동(영구 삭제 금지). 신규 업로드/검증 실패 시 기존 문서 유지. 공동/다른 담당자 문서 임의 변경 금지. v0.1/v0.2는 이번 작성 시점 Drive 미등록.

DOCUMENTATION FIRST. NO DOCUMENTATION, NO COMPLETION.
