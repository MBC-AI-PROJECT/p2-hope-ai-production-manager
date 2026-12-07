# STEP 16-4-A-5 Backend DB Readiness v0.1

- Executed: 2026-12-03 18:39 KST
- Frontend: `feature/frontend` at `785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb`
- Backend Worktree: `C:\workspace\p2-backend-local-9d59533`
- Backend commit: `9d59533b344778234f917ec58987f4b2e9a74ad9` (detached)
- Scope: read-only repository, environment, package, and compatibility checks
- Overall status: REVIEW_REQUIRED; no database initialization performed

This record supplements the preserved STEP 16 preflight documents. It does
not approve PostgreSQL 19.0 for the Backend, authorize database or role
changes, or confirm the official API Contract.

## 1. Verification results

| Check | Result | Evidence |
|---|---|---|
| Frontend branch and HEAD | PASS | `feature/frontend`; expected HEAD `785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb` |
| Frontend tracked/staged changes | PASS | None observed. Existing untracked STEP 16 documents and Vite template assets were preserved. |
| Backend commit | PASS | Detached HEAD matches `9d59533b344778234f917ec58987f4b2e9a74ad9`. |
| Backend source changes | PASS | No source changes observed. Nine CSV paths remain marked modified by Git because of line-ending handling. |
| CSV content preservation | PASS | All nine worktree files were byte-for-byte equal to their Git blobs. `git diff --ignore-cr-at-eol --quiet` also returned zero. No CSV was rewritten. |
| Python / pip | PASS | Python 3.12.10; pip 26.3 in the Backend `.venv`. |
| DB package pins | PASS | SQLAlchemy 2.1.9, Psycopg 3.3.9, and Alembic 1.20.1 match `requirements.txt`; `pip check` reported no broken requirements. |
| Migration graph | PASS | `python -m alembic -c alembic.ini heads` from the Backend Worktree reports `0002_project_title (head)`. This is static revision discovery, not a database migration. |
| PostgreSQL Windows service | PASS | `postgresql-x64-19` was Running. |
| TCP listener | PASS | `127.0.0.1:5432` connection test succeeded. |
| Local PostgreSQL client | PASS | `psql.exe --version` reports 19.0. |
| PostgreSQL server version | REVIEW_REQUIRED | The user previously reported administrator authentication and `SHOW server_version` as PASS / 19.0. That result was not repeated in this session. |
| Database and role inventory | NOT_TESTED | No authenticated, read-only SQL query completed. Existence, ownership, encoding, and role attributes are unknown. |
| Database initialization | NOT_TESTED | No role, database, schema, migration, seed, or application process was changed or run. |

### CSV files checked

Each listed working file was byte-identical to the blob at the Backend commit:

- `data/metadata/cleaning_log.csv`
- `data/metadata/data_dictionary.csv`
- `data/metadata/source_registry.csv`
- `data/synthetic/development/clients.csv`
- `data/synthetic/development/deliveries.csv`
- `data/synthetic/development/emails.csv`
- `data/synthetic/development/payments.csv`
- `data/synthetic/development/projects.csv`
- `data/synthetic/development/rates.csv`

Git's modified markers were retained; this task did not normalize or otherwise
change the files.

## 2. Backend DB configuration and seed baseline

The inspected implementation is in the Backend Worktree:

- `backend/db/connection.py`
- `backend/db/models.py`
- `backend/db/seed.py`
- `backend/db/prepare_dev.py`
- `backend/migrations/env.py`
- `backend/migrations/versions/0002_project_title.py`
- `alembic.ini`

`backend/db/connection.py` allows only these database names:

| Purpose | Candidate database | Runtime user |
|---|---|---|
| Development / synthetic data | `p2_production_manager` | `p2_backend` |
| Isolated tests | `p2_production_manager_test` | `p2_backend` |

These are source-defined targets, not confirmation that the databases or role
exist on this machine. The connection is built with SQLAlchemy's
`postgresql+psycopg` driver for `localhost:5432`. The password is read from
`P2_DB_PASSWORD`; when absent, the connection helper prompts with `getpass`.
`verify_target()` checks the selected database, user, `UTC` timezone, and
`UTF8` encoding. The generic root `.env.example` has an empty `DATABASE_URL`;
the inspected DB connection code does not use it.

The API reads `APP_MODE`, `P2_API_DATABASE`, and `P2_DEMO_READ_TOKEN`.
`P2_API_DATABASE` must be one of the allowlisted names and the API's
configuration must be `demo`. No credential or token value was read, printed,
or recorded.

The model metadata has 27 application tables. Alembic adds its version table.
The verified migration graph head is `0002_project_title`. The `0002`
migration contains PostgreSQL-specific SQL, including JSONB operations, a
PL/pgSQL trigger, and a check constraint; discovering the migration head does
not prove that it applies to PostgreSQL 19.

The source-only Seed intake check passed with the following expected synthetic
rows:

| Table | Rows |
|---|---:|
| client | 10 |
| project | 10 |
| email | 10 |
| rate | 20 |
| source | 5 |
| **Seed total** | **55** |

`backend/db/prepare_dev.py` is a separate operation. Its source describes
additional planned rows (five policy chunks and three demo principals) after
the 55-row baseline, but it was not run. Its dry-run/apply procedure requires
separate review; no 63-row database state is asserted here.

## 3. PostgreSQL 19.0 compatibility review

The Backend baseline remains PostgreSQL 18.7. The installed local client and
service are version 19.0; this review does not change the baseline or approve
the newer major version.

| Area | Finding | Status |
|---|---|---|
| Python imports | SQLAlchemy, Psycopg, and Alembic imported and their installed versions were read. | PASS |
| Psycopg server-version support | Psycopg's official supported-systems page lists PostgreSQL 10 through 19 and says currently supported PostgreSQL releases are actively tested in its CI. | Positive evidence; not an application integration test |
| SQLAlchemy dialect | Official SQLAlchemy 2.1 PostgreSQL dialect documentation was reviewed. It documents the PostgreSQL dialect and version-specific features, but does not certify this Backend's complete PostgreSQL 19 behavior. | REVIEW_REQUIRED |
| Alembic / migrations | Alembic's official documentation describes its migration integration with SQLAlchemy. No PostgreSQL 19 migration was executed. | NOT_TESTED |
| SQL and migration behavior | The Backend uses PostgreSQL-specific JSONB, constraints, `ON CONFLICT`, `RETURNING`, and PL/pgSQL migration logic. | NOT_TESTED |
| Types and constraints | No live schema was inspected or created. | NOT_TESTED |
| Backend integration tests | No PostgreSQL-backed test ran in this task. | NOT_TESTED |
| Backend maintainer approval | No approval to change the 18.7 baseline was recorded. | REVIEW_REQUIRED |

The official PostgreSQL 19 release notes identify compatibility changes,
including `standard_conforming_strings` being forced on and changes to
`inet`/`cidr` default index operator classes. The Backend's inspected model
uses JSONB and standard PostgreSQL types; that source review is not a substitute
for exercising every migration, constraint, query, and test on PostgreSQL 19.

Official references checked:

- PostgreSQL 19 release notes: <https://www.postgresql.org/docs/19/release-19.html>
- PostgreSQL versioning policy: <https://www.postgresql.org/support/versioning/>
- SQLAlchemy 2.1 PostgreSQL dialect: <https://docs.sqlalchemy.org/en/21/dialects/postgresql.html>
- Psycopg supported systems: <https://www.psycopg.org/psycopg3/docs/basic/install.html>
- Alembic documentation: <https://alembic.sqlalchemy.org/en/latest/>

## 4. Read-only database inventory and execution errors

The service and TCP listener were verified, but a listening port does not
prove that the server accepts the candidate credentials or that the target
objects exist.

An earlier non-interactive `psql -w` attempt ended with `fe_sendauth: no
password supplied`. The DB client had no configured connection. A local
hidden-password prompt was not completed in this session; no password was
collected. Consequently, these queries were not run:

- `SHOW server_version;`
- PostgreSQL database inventory (`pg_database`)
- PostgreSQL role inventory (`pg_roles`)
- Existence, owner, encoding, and attributes of the candidate databases/role

Do not treat the user's earlier server-version result as an inventory of
database or role existence. The following candidate objects remain
**NOT_TESTED**:

- Role: `p2_backend`
- Development DB: `p2_production_manager`
- Test DB: `p2_production_manager_test`

An initial Alembic command used the nonexistent path
`backend\alembic.ini`; the actual config is the Backend Worktree root
`alembic.ini`. Re-running with the correct config path succeeded and found
`0002_project_title (head)`. No migration was executed.

## 5. Proposed next-stage procedure — not approved or executed

The following is a preparation checklist only. It must not be run until the
PostgreSQL 19 compatibility review, object inventory, Backend-owner review,
and explicit DB-initialization approval are complete.

### 5.1 Read-only inventory first

Use an authorized local PostgreSQL administrator login and read-only SQL to
confirm the server version, databases, and roles. Do not include a password in
the command, SQL, shell history, or this document. Stop if the server version
or any existing object differs from the reviewed target. The following
interactive connection prompts for the password locally; do not type it into
chat or a command argument:

```powershell
& 'C:\Program Files\PostgreSQL\19\bin\psql.exe' -X -W -h 127.0.0.1 -p 5432 -U postgres -d postgres
```

After connecting, run only this read-only inventory:

```sql
BEGIN READ ONLY;
SHOW server_version;
SELECT datname, pg_get_userbyid(datdba) AS owner,
       pg_encoding_to_char(encoding) AS encoding, datallowconn
FROM pg_database
ORDER BY datname;
SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolcanlogin
FROM pg_roles
ORDER BY rolname;
ROLLBACK;
```

### 5.2 Role and database provisioning candidates

The Backend source names `p2_backend` and both database targets. The existing
Backend PostgreSQL guide documents the TEST database creation statement below.
It does not establish that the current machine's objects are absent or
authorize creating them.

Candidate role command, only if the role is confirmed absent and the Backend
owner approves the required attributes:

```sql
CREATE ROLE p2_backend LOGIN;
```

Set the role password through the PostgreSQL client's interactive password
command (`\password p2_backend`); never put a real password in SQL or a
command line. Do not grant superuser or additional privileges as part of this
preparation.

The existing guide documents this TEST database statement:

```sql
CREATE DATABASE p2_production_manager_test OWNER p2_backend ENCODING 'UTF8' TEMPLATE template0;
```

The following DEV database statement follows the same settings but was not
found as an approved command in the inspected guide. Treat it as a proposal
requiring Backend-owner review, not as a confirmed instruction:

```sql
CREATE DATABASE p2_production_manager OWNER p2_backend ENCODING 'UTF8' TEMPLATE template0;
```

`CREATE DATABASE` must be issued outside a transaction. If a target database
already exists, do not recreate, drop, or modify it; inspect and obtain owner
approval first. Prefer validating against the isolated TEST database before
considering DEV.

### 5.3 Migration and Seed validation after approval

Run from the Backend Worktree root, with the approved database selected
explicitly. `heads` is a static, read-only revision listing. `current` connects
and reads the selected database; `upgrade` and `seed` connect and can modify
it. They were **not** run in this task.

```powershell
.\.venv\Scripts\python.exe -m alembic -c alembic.ini heads
.\.venv\Scripts\python.exe -m alembic -x database=p2_production_manager_test upgrade head
.\.venv\Scripts\python.exe -m alembic -x database=p2_production_manager_test current
.\.venv\Scripts\python.exe -m backend.db.seed --database p2_production_manager_test
.\.venv\Scripts\python.exe -m backend.db.seed --database p2_production_manager_test
```

Expected migration head: `0002_project_title`. Expected Seed baseline:
55 synthetic rows. Per `seed.py`, a clean repeat should report zero newly
inserted and 55 unchanged rows. Confirm `verify_target()` settings before
proceeding. Stop on any unexpected schema, revision, owner, encoding, row
count, conflict, or command error. Do not run `backend.db.prepare_dev --apply`
without its separately required backup verification and explicit approval.

### 5.4 Local API and HTTP checks after DB validation

The application entry point is `backend.main:app`; the source documents
binding Uvicorn to `127.0.0.1:8000`. For any future local run, use the
documented process-local environment settings (`APP_MODE=demo`,
`P2_API_DATABASE`, `P2_DB_PASSWORD`, and `P2_DEMO_READ_TOKEN`) and masked
interactive input. Do not put credentials in the command, source, frontend,
or logs. Stop Uvicorn and remove process-local variables after testing.

The inspected routes include `GET /api/v1/health` (B41), `GET
/api/v1/dashboard/summary?mode=demo` (B40), `GET /api/v1/projects` (B03),
`GET /api/v1/projects/{id}` (B04), and `GET
/api/v1/projects/{id}/emails` (B06). Run the existing API normal/error tests
and authenticated local HTTP checks only after the TEST database is approved,
migrated, seeded, and verified. Do not treat route presence as confirmation of
the jointly approved Frontend API Contract.

The existing guide's PostgreSQL-backed HTTP test command is below. It selects
the TEST database, creates a masked local password prompt, and removes
process-local variables afterward. The tests generate their own test token.
Run it only after the TEST database is approved, migrated, seeded, and
verified; it was **not** run in this task.

```powershell
$securePassword = Read-Host "p2_backend password" -AsSecureString
try {
    $env:P2_DB_PASSWORD = [System.Net.NetworkCredential]::new("", $securePassword).Password
    $env:P2_RUN_DB_TESTS = "1"
    $env:APP_MODE = "demo"
    $env:P2_API_DATABASE = "p2_production_manager_test"
    .\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -v --tb=short tests/test_be03_read_api.py tests/test_be02_postgresql.py
} finally {
    Remove-Item Env:P2_DB_PASSWORD, Env:P2_RUN_DB_TESTS, Env:APP_MODE, Env:P2_API_DATABASE -ErrorAction SilentlyContinue
    Remove-Variable securePassword -ErrorAction SilentlyContinue
}
```

No Uvicorn process, live HTTP request, API adapter, or Frontend integration was
run or implemented in this task.

## 6. Separate unresolved gates

- **PostgreSQL compatibility:** REVIEW_REQUIRED; Backend baseline stays 18.7.
- **Database/role existence and configuration:** NOT_TESTED pending a local
  authenticated read-only inventory.
- **Role/database creation, migration, seed, DEV preparation:** not authorized
  by this task and NOT_TESTED.
- **Official API originals and joint Contract approval:** remains BLOCKED as
  recorded in the existing STEP 16 source registry and contract review.
- **Google Drive:** NOT_UPLOADED. This Markdown file is prepared locally only.

No Backend or Frontend application source was changed. No Git staging, commit,
push, merge, database write, migration, seed, or server execution occurred.
