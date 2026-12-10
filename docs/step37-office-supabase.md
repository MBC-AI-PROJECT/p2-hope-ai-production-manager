# STEP 37 공동 Supabase Office 적용 준비

## 서비스와 권한

Migration `0007_office_service`는 `0006_analytics_approval` 다음에 private `office` 스키마와 세 테이블을 추가한다.

| 테이블 | 제약과 용도 | Runtime 권한 |
|---|---|---|
| account | 계정 PK, CLIENT의 기존 client FK, ADMIN의 client NULL, salt·verifier 길이 검사 | SELECT |
| session | 해시 PK, 계정 FK, 만료 및 계정 인덱스 | SELECT, INSERT, DELETE |
| message | 메시지 PK, 프로젝트·작성 계정 FK, 작성자와 멱등 키 유일, 본문·요청 해시 검사 | SELECT, INSERT |

공동 업무 스키마에서는 revision 확인, 고객 ID·합성 여부 조회, 프로젝트 목록·상세 조회 및 최초 프로젝트 삽입에 필요한 열만 부여한다. Runtime은 기존 `p2_backend`와 분리한 `p2_office_runtime` PostgreSQL 로그인이다. 업무 권한의 `principal`과 Office 로그인 계정은 독립적이다. 기존 Operator·Approver 토큰은 그대로 관리한다.

Office의 RLS 정책은 전용 Backend 역할에만 필요한 명령을 허용한다. HTTP 고객 소유권은 기존 세션에서 읽은 client_id로 확인한다. 요청 작성과 project/message 저장은 같은 트랜잭션이다. Hosted에서는 작성자별 트랜잭션 advisory lock과 UNIQUE를 사용한다. 신규 프로젝트의 synthetic 값은 연결 고객에서 가져온다. 기존 B13/B14 등 합성 범위 제한이 있는 업무는 별도 검증·합의 대상이다.

`office`를 Supabase Data API 노출 스키마에서 제외하고 PUBLIC, anon, authenticated, service_role 사용 권한이 없는지 확인한다. RLS와 스키마·테이블 ACL은 별개다. Agent는 서명된 Reader HTTP를 사용한다. 계정 비밀번호와 세션 토큰은 각각 기존 PBKDF2 검증자와 SHA-256 다이제스트로 저장한다. hosted 쿠키는 Secure/HttpOnly/SameSite=Strict 브라우저 세션 쿠키로 발급한다. 브라우저 쓰기는 정확히 일치하는 HTTPS Origin과 기존 커스텀 헤더를 요구한다. 공개 전 프록시에서 로그인 시도 제한과 TLS를 검증한다.

[Supabase Data API 보안](https://supabase.com/docs/guides/api/securing-your-api)
[Supabase PostgreSQL 및 TLS 연결](https://supabase.com/docs/guides/database/connecting-to-postgres)

## 승인 후 적용

1. 최신 백업의 해시·복원 가능성, 프로젝트·참조·업무 데이터 기준값, 현재 migration 0006을 확인한다. 가능하면 별도 승인한 복원 환경에서 DDL·ACL과 롤백을 먼저 검증한다.
2. 유지보수 권한으로 멤버십, BYPASSRLS, SUPERUSER, CREATEDB, CREATEROLE이 없는 `p2_office_runtime` LOGIN을 별도 발급한다. 비밀번호는 psql의 `\password p2_office_runtime` 등 숨김 입력으로 설정한다. 마이그레이션과 계정 발급은 유지보수 역할에서 수행한다. 기존 역할 권한은 관리 범위 밖이다.
3. `P2_OFFICE_SUPABASE_CA`를 승인된 CA 경로로 설정한다. 유지보수 DSN은 프롬프트에 숨김 입력한다. 승인된 현재 revision과 공용 프로젝트를 확인한 뒤 명시적 upgrade 명령을 사용한다. 프로젝트 ref는 공동 프로젝트의 식별자다.

```powershell
.venv\Scripts\python.exe -B -m scripts.migrate_office_service
.venv\Scripts\python.exe -B -m scripts.migrate_office_service --action upgrade --confirm "upgrade:<project-ref>:0007_office_service"
```

4. Office 스키마를 Data API에 노출하지 않은 상태에서 런타임/유지보수 역할과 외부 역할의 ACL을 확인한다. 유지보수 역할로 승인된 고객 FK에 대해 Office 계정을 발급한다. 기존 `backend.api.office_candidate.register`와 같은 PBKDF2 방식으로 검증자를 만든다. 실제 암호, 토큰, DSN은 인수나 업무 기록에 남기지 않는다.
5. 해당 서비스 프로세스에 `P2_OFFICE_MODE=supabase`, `P2_DB_TARGET=supabase`, 전용 Runtime의 `DATABASE_URL`, `P2_OFFICE_SUPABASE_CA`, `P2_OFFICE_PUBLIC_ORIGIN`을 보안 채널로 주입한다. Session pooler 5432 또는 승인 프로젝트의 direct endpoint만 허용한다. 별도 프로세스 설정을 사용하여 기존 Business DB 역할과 DSN을 보호한다. 시작 확인은 읽기 전용이며 연결 또는 권한 오류에서 실패한다.

```powershell
.venv\Scripts\python.exe -B -m uvicorn backend.api.office_hosted:create_app --factory --host 127.0.0.1 --port 8003 --workers 1 --no-access-log
```

프록시는 HTTPS 동일 출처의 `/api/v1/office/*`만 이 프로세스에 전달한다. PM 연결은 기존 `P2_OFFICE_PM_ENABLED`, `P2_OFFICE_READER_ENABLED`, `P2_PM_SERVICE_TOKEN`, `P2_PM_ACTOR_HMAC_KEY`, `P2_OFFICE_READER_SERVICE_TOKEN`, `P2_OFFICE_READER_HMAC_KEY`, `P2_OFFICE_READER_AUDIENCE`를 사용한다. Agent의 `P2_OFFICE_READER_BASE_URL`은 실제 Backend loopback 포트, Audience는 Backend와 동일한 값으로 설정한다. Reader HMAC 키와 DB 자격증명은 Backend만 보유한다. 실제 OpenAI 실행은 팀 승인과 Agent 설정 검증 이후 별도 진행한다.

## 중단과 롤백

문제가 생기면 HTTPS Office 라우팅을 끄고 신규 세션 및 문의 접수를 중단한다. 마이그레이션 도구는 단일 트랜잭션을 사용한다. 공유 DB의 Office 테이블에 행이 하나라도 있으면 downgrade는 중단된다. 데이터가 있으면 백업·복구 계획을 승인받을 때까지 보존한다. 승인된 빈 Office 스키마에만 다음 명령을 사용한다. Runtime 역할 자체와 기존 업무 테이블은 삭제하지 않는다.

```powershell
.venv\Scripts\python.exe -B -m scripts.migrate_office_service --action downgrade --confirm "downgrade:<project-ref>:0007_office_service"
```

## 검증과 인계

`python -B -m pytest -q tests/test_office_hosted.py`의 검증 범위는 DB 테스트 대역을 사용한 시작 차단, HTTPS Origin/쿠키, 대상 설정 및 Alembic 그래프다. 실제 PostgreSQL에서의 DDL·ACL·롤백, 고객 격리·문의 트랜잭션·멱등성의 hosted E2E는 NOT_TESTED다.

Frontend 기존 관리자 라우팅은 localhost에 제한된다. 공개 도메인 관리자 경로와 동일 출처 프록시는 FE 담당자가 기존 관리자 인증 가드를 보존하며 연결한다. Agent HTTP Adapter는 기존 서버 간 서명 계약을 유지한다. 공동 DB 적용과 공개 테스트 전에 FE·Agent 담당자가 각각 해당 경로를 확인한다.

## STEP 37-E 적용 순서

0007, 전용 역할 및 정책, 합성 QA 계정과 데이터에 한해 김형석 담당자의 조건부 승인을 확보했다. 아래 명령은 사용자 코드 검토와 최종 실행 통제 후 사용한다. 백업 실제 복원 시험은 NOT_TESTED이며 Data API는 비활성으로 유지한다.

### 1. 기준값과 Runtime Role

```powershell
$env:P2_OFFICE_SUPABASE_CA = '<승인된 CA 절대 경로>'
$env:PGSSLMODE = 'verify-full'
$env:PGSSLROOTCERT = $env:P2_OFFICE_SUPABASE_CA
$env:PGHOST = '<승인된 Seoul Session pooler DNS>'
$env:PGPORT = '5432'
$env:PGDATABASE = 'postgres'
$env:PGUSER = 'postgres.rpttezfaefshyjqcnnnu'
psql -X -W -v ON_ERROR_STOP=1
```

psql에서 적용 전후 아래 결과를 보관하고 비교한다. count는 10/10/4여야 하며, 합성 문의 생성 전까지 지문이 일치해야 한다. 차이가 있으면 중단한다.

```sql
BEGIN READ ONLY;
SELECT version_num FROM public.alembic_version;
SELECT 'client' AS entity, count(*), md5(string_agg(to_jsonb(c)::text, E'\n' ORDER BY c.id)) FROM public.client c
UNION ALL SELECT 'project', count(*), md5(string_agg(to_jsonb(p)::text, E'\n' ORDER BY p.id)) FROM public.project p
UNION ALL SELECT 'principal', count(*), md5(string_agg(to_jsonb(a)::text, E'\n' ORDER BY a.id)) FROM public.principal a;
COMMIT;
```

역할이 미존재하는 경우에만 유지보수 psql에서 발급한다. 기존 역할이 검색되면 먼저 속성과 멤버십을 검토한다.

```sql
CREATE ROLE p2_office_runtime LOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB NOREPLICATION;
\password p2_office_runtime
\q
```

### 2. Migration과 적용 직후 확인

```powershell
.venv\Scripts\python.exe -B -m scripts.migrate_office_service
.venv\Scripts\python.exe -B -m scripts.migrate_office_service --action upgrade --confirm 'upgrade:rpttezfaefshyjqcnnnu:0007_office_service'
```

도구의 유지보수 DSN은 숨김 입력한다. 일반 Alembic 경로에서도 Runtime Role이 없으면 0007이 중단된다. 새로운 public 정책은 Office Runtime 전용이며 기존 정책과 테이블 구조를 유지한다. project INSERT는 inquiry, revision 1, 연결 고객과 같은 synthetic 값으로 제한한다. Hosted는 작성자별 advisory lock과 FK를 사용하며 project INSERT에 암시적 RETURNING과 SELECT FOR UPDATE를 사용하지 않는다. 기존 source에서 project 직접 Trigger는 확인되지 않았다. 운영 DB Trigger·ACL·RLS가 제약을 추가하고 있다면 권한을 확대하지 않고 중단한다.

```sql
BEGIN READ ONLY;
SELECT schemaname, tablename, policyname, roles, cmd, qual, with_check
FROM pg_policies WHERE schemaname IN ('public','office') AND 'p2_office_runtime'=ANY(roles)
ORDER BY schemaname, tablename, policyname;
SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolreplication
FROM pg_roles WHERE rolname='p2_office_runtime';
SELECT r.rolname, has_schema_privilege(r.oid,'office','USAGE') AS office_usage
FROM pg_roles r WHERE r.rolname IN ('anon','authenticated','service_role','p2_office_runtime');
SELECT has_any_column_privilege('p2_office_runtime','public.project','UPDATE') AS project_update,
       has_table_privilege('p2_office_runtime','public.project','DELETE') AS project_delete;
COMMIT;
```

### 3. 합성 계정과 Backend

```powershell
.venv\Scripts\python.exe -B -m scripts.register_office_synthetic
$env:P2_DB_TARGET = 'supabase'
$env:P2_OFFICE_MODE = 'supabase'
$env:P2_OFFICE_PUBLIC_ORIGIN = 'https://127.0.0.1:5176'
$env:P2_OFFICE_READER_AUDIENCE = 'office-backend-8003'
$env:P2_OFFICE_PM_EXECUTION_MODE = 'openai_live'
$env:DATABASE_URL = [Net.NetworkCredential]::new('', (Read-Host 'Office runtime PostgreSQL URI' -AsSecureString)).Password
.venv\Scripts\python.exe -B -m uvicorn backend.api.office_hosted:create_app --factory --host 127.0.0.1 --port 8003 --workers 1 --no-access-log
```

계정 도구에 기존 합성 고객 두 ID와 별도의 시험 암호 세 개를 입력한다. STEP37-QA-A, STEP37-QA-B, STEP37-QA-ADMIN만 한 트랜잭션으로 만들며 중복 시 전체가 롤백된다. 실제 Agent 연결은 기존 PM/Reader 비밀값과 두 활성화 플래그를 서버 환경에 주입한 뒤 진행한다. Agent는 8012, Gateway Audience는 pm-agent-8012, Reader Audience는 office-backend-8003, 모델 모드는 openai_live다. 유료 호출 승인 전 PM Command 실행은 보류한다.

### 4. HTTPS API 스모크

PowerShell 7 및 신뢰된 인증서로 실행한다. 아래는 적용 승인을 받은 뒤 합성 문의를 명시적으로 저장하는 명령이다.

```powershell
$office = 'https://127.0.0.1:5176/api/v1/office'
(Invoke-WebRequest "$office/session" -SkipHttpErrorCheck).StatusCode # 401
$hdr = @{ Origin = 'https://127.0.0.1:5176'; 'X-Office-Request' = '1' }
$pw = [Net.NetworkCredential]::new('', (Read-Host 'STEP37-QA-A password' -AsSecureString)).Password
Invoke-RestMethod "$office/login" -Method Post -Headers $hdr -ContentType 'application/json' -SessionVariable crm -Body (@{username='STEP37-QA-A';password=$pw} | ConvertTo-Json -Compress)
Remove-Variable pw
$key = [guid]::NewGuid().ToString()
$payload = @{title='STEP37 QA 합성 문의';body='STEP37 합성 검증 전용';shoot_date=$null;budget_krw=$null} | ConvertTo-Json -Compress
$first = Invoke-RestMethod "$office/inquiries" -Method Post -WebSession $crm -Headers ($hdr + @{'Idempotency-Key'=$key}) -ContentType 'application/json' -Body $payload
$retry = Invoke-RestMethod "$office/inquiries" -Method Post -WebSession $crm -Headers ($hdr + @{'Idempotency-Key'=$key}) -ContentType 'application/json' -Body $payload
if ($first.project_id -ne $retry.project_id -or $first.message_id -ne $retry.message_id) { throw 'Idempotency mismatch' }
Invoke-RestMethod "$office/logout" -Method Post -WebSession $crm -Headers $hdr -ContentType 'application/json' -Body '{}'
```

별도 세션으로 QA-B의 해당 프로젝트·메시지 조회가 404인지, QA-ADMIN 문의함에 동일한 두 ID가 보이는지 확인한다. 합성 계정 또는 문의가 한 건이라도 저장되면 downgrade를 실행하지 않는다. 문제가 있으면 Office 라우팅을 비활성화하고 데이터를 보존한다.


## OFFICE-SESSION-01

2026-12-10 이진욱의 결정에 따라 교육용 Office의 ADMIN 및 CLIENT 세션에 시간 제한을 두지 않는다. 신규 로그인은 기존 `expires_at timestamptz NOT NULL` 열에 PostgreSQL `infinity`를 기록한다. 인증은 만료 제한 없이 발급된 세션의 다이제스트와 계정 관계로 확인한다. 로그아웃은 세션 행을 삭제하고 쿠키를 지운다. 로그인할 때 브라우저가 제시한 기존 세션 행을 교체한다. 기존 Runtime Role의 SELECT, INSERT, DELETE 권한으로 실행한다.

로그인 쿠키는 Max-Age와 Expires를 생략한다. 열린 브라우저에서는 유휴 시간이나 로그인 후 경과 시간으로 Office가 로그아웃시키지 않는다. 브라우저 종료, 사이트 데이터 삭제, 자체 저장 정책에 따라 쿠키가 사라질 수 있고, 세션 복원 설정에 따라 재시작 후 유지될 수도 있다. 전환 시 구버전의 유한한 만료값을 가진 세션은 인증 대상에서 제외한다. 기존 사용자도 한 번 다시 로그인하면 시간 제한 없는 세션 쿠키를 받는다. [브라우저 쿠키 수명](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)

토큰이 유출되면 로그아웃이나 관리자가 해당 세션을 회수할 때까지 재사용될 수 있고, 브라우저 종료만으로 DB 세션이 정리되지 않는다. 장기 운영 시 세션 회수와 보존 정책이 필요하다.
