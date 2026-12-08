# Analytics 운영 승인 및 권한

공동 DB에서 검수 대기 배치는 `review_required`로 저장한다. 실제 집계와 승인 대상 해시가 일치하고 활성 human approver가 자신의 유지보수 DB 로그인으로 명시 승인하면 `approved`로 변경한다. 승인 이력에는 배치 ID, SHA-256, principal ID, DB가 부여한 UTC 시각, 검수 결과와 사유가 남는다. 승인과 상태 변경은 한 트랜잭션으로 완료된다. `local_reviewed`는 비표준 포트의 루프백 TEST DB와 데이터 디렉터리까지 확인한 격리 시험에서 사용한다.

## 적용 전 중단 기준

- Supabase Dashboard의 API 설정에서 노출 스키마에 `analytics_data`가 없는지 확인한다. 일반 SQL 세션에서 `current_setting('pgrst.db_schemas', true)`가 NULL이어도 Dashboard 확인은 필요하다.
- 현재 애플리케이션 연결은 `postgres`로 확인됐다. Analytics를 켜기 전에 소유자나 BYPASSRLS 역할보다 권한이 적은 Backend 로그인으로 전환하고 기존 Business 및 Reference 기능을 검증한다. 유지보수 로그인과 애플리케이션 로그인을 분리한다.
- 기록된 백업은 public 및 reference_data의 논리 백업이다. 적용 직전 새 복구 지점을 확보하고 격리 복원에서 스키마, 역할, ACL, 참조 293건 및 실제 PRJ-001 상태를 확인한다. 팀원의 정상 변경이 있을 수 있으므로 PRJ-001 revision을 고정하지 않는다.
- 프로젝트 ref, `postgres` DB, verify-full CA, ZIP SHA-256, 배치 SHA-256, dry-run 및 역할 검증 중 하나라도 확인되지 않으면 중단한다. 현재 원격은 `0004_reference_items`이고 Analytics 스키마가 없다.

## 실제 적용 승인 이후의 명령

PowerShell에서 아래 변수에 로컬 패키지와 인증서 경로, 실제 활성 approver의 ID를 지정한다. DB URI는 명령 인자 대신 숨김 프롬프트에서 입력한다.

```powershell
$py = '.\.venv\Scripts\python.exe'
$zip = 'C:\path\step10a.zip'
$ca = "$HOME\.p2-certificates\supabase-p2-seoul.crt"
$project = 'rpttezfaefshyjqcnnnu'
$batch = 'STEP10A-20261208-V02'
$zipSha = '3860fdacce9e3cb5adda0653839c17fa722786f1dae9715fe0b511e5bf25eaf6'
$hash = '4acdf03e7ae653873600819be324e622a17282ee16e1263cc49cc0d7cc275d03'
$import = @($zip, '--sha256', $zipSha, '--batch-hash', $hash, '--hosted-project-ref', $project, '--ca-cert', $ca)
& $py -m backend.db.import_analytics @import
# 별도 적용 승인 후 DB 마이그레이션 소유 계정으로 실행
& $py -m backend.db.import_analytics @import --apply --migrate --confirm "APPLY $project $batch $hash"
& $py -m backend.db.import_analytics @import
```

최초 적용은 마이그레이션과 지표 4건 적재를 한 트랜잭션에서 수행한다. 재실행의 예정 추가 건수는 0이어야 한다. 승인 전 API 상세는 404다.

DB 관리자가 실제 로그인과 principal을 검증한 후 아래 예시의 이름을 교체한다. `p2_backend`를 예로 사용했다. 기존 역할의 소유권, 상속 권한 및 BYPASSRLS를 먼저 확인한다. 승인자 한 명마다 실제 개인 유지보수 로그인과 활성 human approver를 매핑한다.

```sql
GRANT USAGE ON SCHEMA analytics_data TO p2_backend, analytics_approver_login;
GRANT SELECT ON analytics_data.analysis_batch, analytics_data.analysis_metric
  TO p2_backend, analytics_approver_login;
GRANT SELECT ON analytics_data.approval_actor, analytics_data.analysis_approval
  TO analytics_approver_login;
GRANT SELECT (id, kind, role, active) ON public.principal TO analytics_approver_login;
GRANT SELECT ON public.alembic_version TO analytics_approver_login;
GRANT INSERT ON analytics_data.analysis_approval TO analytics_approver_login;
GRANT UPDATE (review_status) ON analytics_data.analysis_batch TO analytics_approver_login;
INSERT INTO analytics_data.approval_actor (db_role, principal_id)
  VALUES ('analytics_approver_login', '<active-human-approver-id>');

ALTER TABLE analytics_data.analysis_batch ENABLE ROW LEVEL SECURITY;
ALTER TABLE analytics_data.analysis_metric ENABLE ROW LEVEL SECURITY;
CREATE POLICY backend_approved_batches ON analytics_data.analysis_batch FOR SELECT
  TO p2_backend USING (review_status = 'approved');
CREATE POLICY backend_approved_metrics ON analytics_data.analysis_metric FOR SELECT
  TO p2_backend USING (EXISTS (
    SELECT 1 FROM analytics_data.analysis_batch b
    WHERE b.batch_id = analysis_metric.batch_id AND b.review_status = 'approved'
  ));
CREATE POLICY approver_batch_read ON analytics_data.analysis_batch FOR SELECT
  TO analytics_approver_login USING (true);
CREATE POLICY approver_batch_publish ON analytics_data.analysis_batch FOR UPDATE
  TO analytics_approver_login USING (review_status = 'review_required')
  WITH CHECK (review_status = 'approved');
CREATE POLICY approver_metric_read ON analytics_data.analysis_metric FOR SELECT
  TO analytics_approver_login USING (true);

SELECT rolname, rolbypassrls,
       has_schema_privilege(oid, 'analytics_data', 'USAGE') AS schema_access,
       has_table_privilege(oid, 'analytics_data.analysis_batch', 'SELECT') AS batch_read,
       has_table_privilege(oid, 'analytics_data.analysis_metric', 'SELECT') AS metric_read,
       has_column_privilege(oid, 'analytics_data.analysis_batch', 'review_status', 'UPDATE') AS can_publish,
       has_table_privilege(oid, 'analytics_data.analysis_approval', 'INSERT') AS can_approve
FROM pg_roles WHERE rolname IN ('anon','authenticated','p2_backend','analytics_approver_login');
SELECT nspacl FROM pg_namespace WHERE nspname = 'analytics_data';
SELECT relname, relacl FROM pg_class
WHERE relnamespace = 'analytics_data'::regnamespace AND relkind = 'r';
```

PUBLIC, anon, authenticated에는 스키마와 테이블 접근이 없어야 한다. 승인 로그인에는 감사 이력 INSERT와 상태 컬럼 UPDATE만 허용한다. Backend 역할에는 배치와 지표 SELECT만 허용하고 운영 계정으로 직접 SELECT해 검수 대기 행이 보이지 않는지 확인한다. 공개 Data API에서 해당 스키마로 목록 조회도 실패하는지 별도로 확인한다. DB 관리자 권한은 DDL 및 초기 적재 시에만 사용한다.

```powershell
$approver = '<active-human-approver-id>'
$approval = @($zip, '--project', $project, '--ca-cert', $ca, '--batch-hash', $hash,
  '--approver', $approver, '--reason', 'Verified four aggregate counts against the reviewed package')
& $py -m backend.db.approve_analytics @approval
# 실제 사람 검수가 끝난 후 해당 승인자 로그인으로 실행
& $py -m backend.db.approve_analytics @approval --apply --confirm "APPROVE $project $batch $hash $approver"
& $py -m backend.db.import_analytics @import
```

유지보수 계정으로 `analysis_approval`의 배치 ID, 해시, 승인자와 `approved_at AT TIME ZONE 'UTC'`를 확인한다. 승인 후 상세 200과 지표 4건, 인증 누락 401 및 기존 제품 토큰 403을 확인한다. 실패 시 상태와 감사 이력을 재조회한다. 승인이 이미 존재하면 다운그레이드가 이력 삭제를 차단하므로 기능을 끄고 원인을 확인한 뒤 복구 절차를 결정한다.

## Frontend 및 Agent

`P2_ANALYTICS_DATA=1`과 별도의 `P2_ANALYTICS_READ_TOKEN`은 서버에만 설정한다. Frontend 서버 프록시와 Agent 서버 어댑터는 기존 v0.16의 목록 또는 상세 경로에 `Authorization: Bearer <Analytics 전용 토큰>`을 보낸다. 응답 스키마와 오류 형식은 기존 후보 계약을 따른다. 기초 집계, 승인 결정, 원천 파일의 공개 범위는 [Analytics 인계](step10b5-analytics.md)를 참고한다.

## 격리 재현

```powershell
$env:P2_ANALYTICS_TEST_ZIP = 'C:\path\step10a.zip'
$env:P2_IMPORT_TEST_PACKAGE = 'data/imports/step08'
.\scripts\verify_rag.ps1 -IncludePostgreSQL
```

독립 PostgreSQL의 Analytics 집중 검증은 8건 통과했다. 전체 회귀는 246건 통과했고, v0.14·v0.15·v0.16 후보 JSON을 재생성하여 저장본과 일치함을 확인했다. 공동 DB에서 검증한 범위는 TLS 연결, 실제 DB 역할, 현재 revision, 승인 대상 ZIP과 해시의 읽기 전용 dry-run이다. 원격 ACL, Data API 노출 설정 및 실제 승인 적용은 별도 적용 시 확인한다.
