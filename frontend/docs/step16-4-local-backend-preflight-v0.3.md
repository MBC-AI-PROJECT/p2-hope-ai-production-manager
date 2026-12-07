# STEP 16-4 Local Backend Preflight v0.3

- Executed: 2026-12-03 18:30 KST
- Frontend branch / HEAD: `feature/frontend` /
  `785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb`
- Backend Worktree: `C:\workspace\p2-backend-local-9d59533`
- Backend HEAD: `9d59533b344778234f917ec58987f4b2e9a74ad9`
- Result: Environment setup steps 1–7 PASS; API integration remains BLOCKED

This version records the explicitly approved local Worktree and Python
environment setup. It supplements and preserves
[`step16-4-local-backend-preflight-v0.1.md`](./step16-4-local-backend-preflight-v0.1.md)
and
[`step16-4-local-backend-preflight-v0.2.md`](./step16-4-local-backend-preflight-v0.2.md).
It does not authorize PostgreSQL changes, database operations, Backend
execution, or contract-dependent Frontend implementation.

## Execution record

| Step | Check / action | Result |
|---|---|---|
| 01 | Frontend branch, HEAD, status, and worktrees checked before changes | PASS — expected branch and HEAD matched; existing untracked STEP 16 documents and Vite assets were preserved |
| 02 | Detached Backend Worktree created at the approved path and commit | PASS |
| 03 | Backend HEAD and commit verified; `requirements.txt` and available Backend setup material inspected | PASS — Worktree HEAD matches the specified commit |
| 04 | Backend-only `.venv` created with Python 3.12.10 | PASS |
| 05 | pip upgraded inside Backend `.venv` | PASS — pip 26.3 |
| 06 | Backend `requirements.txt` installed into Backend `.venv` | PASS — all 31 pinned requirements installed |
| 07 | Python version, `pip check`, `pip list`, and pinned versions verified | PASS — Python 3.12.10; no broken requirements; all 31 pinned versions match |

No Frontend packages were installed. The `.venv` is inside the Backend
Worktree and is ignored by that Worktree's `.gitignore`.

## Worktree and file preservation

The Backend Worktree is detached at
`9d59533b344778234f917ec58987f4b2e9a74ad9`, with its expected
`requirements.txt`. No Backend source, requirement, fixture, or database file
was intentionally edited. No Git staging, commit, push, merge, or cleanup
was performed.

Git reports nine CSV paths as modified in the Backend Worktree:

- `data/metadata/cleaning_log.csv`
- `data/metadata/data_dictionary.csv`
- `data/metadata/source_registry.csv`
- `data/synthetic/development/clients.csv`
- `data/synthetic/development/deliveries.csv`
- `data/synthetic/development/emails.csv`
- `data/synthetic/development/payments.csv`
- `data/synthetic/development/projects.csv`
- `data/synthetic/development/rates.csv`

The Worktree has `core.autocrlf=true`; its `data/.gitattributes` declares CSV
text with CRLF line endings. `git diff --ignore-cr-at-eol --quiet` returned
zero for all nine paths. A representative CSV's raw bytes also matched its
committed blob exactly. The paths remain marked modified by normal `git
status`; they were not staged, rewritten, or otherwise corrected.

The Frontend remains on `feature/frontend` at
`785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb`, tracking
`origin/feature/frontend`. It has no tracked or staged changes. Existing
untracked STEP 16 documents and the six Vite template assets remain in place.
The Frontend worktree was not altered by the setup.

## Python and dependencies

| Check | Result |
|---|---|
| Selected interpreter | Python 3.12.10 |
| Backend virtual environment | `C:\workspace\p2-backend-local-9d59533\.venv` |
| pip after upgrade | 26.3 |
| `pip check` | PASS — no broken requirements found |
| Pinned requirement comparison | PASS — all 31 package versions exactly match `requirements.txt` |

The separate RAG dependency file `requirements-rag.txt` was not installed or
validated. No project dependency manifest was modified.

## PostgreSQL read-only verification

| Check | Result |
|---|---|
| Windows service | `postgresql-x64-19`, Running, Automatic |
| TCP `127.0.0.1:5432` | PASS |
| Local `psql.exe` | `C:\Program Files\PostgreSQL\19\bin\psql.exe`, version 19.0 |
| Local `postgres.exe` | Version 19.0 |
| `psql` on PowerShell PATH | Not found; the executable works by its full path |
| PostgreSQL administrator authentication / `SHOW server_version` | User-provided result: PASS / 19.0; not repeated in this session |

The installed server version is 19.0. The Backend's stated PostgreSQL 18.7
baseline remains unchanged. PostgreSQL 19.0 compatibility is
**REVIEW_REQUIRED**. No PostgreSQL installation, removal, service
configuration, credential use, database creation, connection, migration, or
seed operation was performed.

## Backend execution and API boundary

The available Backend commit includes setup and Contract review documents,
but the specified Backend execution/authentication integration guide v0.1
and approved API originals are still not verified in the Reference folders.
See the
[`source registry v0.3`](./step16-4-source-registry-v0.3.md) and
[`contract review v0.3`](./step16-4-contract-review-v0.3.md).

The OpenAPI v0.7-candidate and Communication Mock v0.2 remain unavailable;
their sizes, SHA-256 values, JSON parsing, schema counts, and endpoint counts
remain NOT_VERIFIED / NOT_TESTED. Final joint Contract approval remains
unverified. PostgreSQL connectivity does not authorize or validate an API
contract.

No Backend Uvicorn process or Frontend application was started. No HTTP API,
database, migration, seed, DTO, Adapter, Proxy, or UI integration was tested
or implemented. Backend automated tests were NOT_TESTED.

## Remaining gates and handoff

- Review and approve PostgreSQL 19.0 compatibility against the unchanged
  18.7 Backend baseline before any database or server workflow.
- Provide and verify the official Backend OpenAPI, Communication Contract and
  Mock, collaboration materials, and applicable approval evidence.
- Complete the approved authentication and local execution guidance review.
- Only then reassess DTO, Adapter, Backend HTTP, and Communication Mock work.
- Official Google Drive upload: NOT_UPLOADED. This Markdown file is prepared
  locally only.

No Frontend application code was changed. No Build or Lint was run because
this task only provisioned the Backend environment. This record does not
mark STEP 16 integration complete.
