# STEP02 isolated candidate reproduction — 2026-12-08

Main is pinned to `0d2fcdbce97a7cf49b9746dea494cdac114427c3`; Integration Freeze is `244164a5665069cebaeb45ee238b8ab827ed07b7`. This is an **uncommitted merge candidate**, not a published release. PR #9 README, ENV, instructor 30-case plan and `scripts/verify_shared_api.py` are preserved. Analytics stays off.

## Exact-byte checkout required

Pinned JSON/reference files use byte-level hashes and include mixed historical line endings. Clone with automatic newline conversion disabled; do not reformat fixtures or references:

```powershell
git -c core.autocrlf=false clone --branch release/day06-main-integration https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager.git
```

This avoids checkout conversion invalidating original source/reference hashes. The branch is only available after successful publication.

## Environment and offline verification

Verified tooling: CPython 3.12.10, Node.js 24.21.0, Windows. Existing compatible Python environment was reused; Frontend dependencies were copied only after lockfile equality. A clean dependency installation has NOT been verified. On a separately approved new machine, create a virtual environment and install the existing pins (do not change versions):

```powershell
py -3.12 -m venv .venv-release
$python = (Resolve-Path .venv-release/Scripts/python.exe).Path
& $python -m pip install -r agent-service/integration/requirements-preflight.txt -r agent-service/requirements-negotiator-step02a.txt
# Finance pins are hash-locked; preserve its requirements file.
& $python -m pip install --require-hashes -r agent-service/finance/requirements.txt
Push-Location frontend
npm.cmd ci
Pop-Location
& $python -B scripts/prepare_readonly_snapshot.py
Push-Location agent-service
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = '.;tests;negotiator/src;negotiator/tests'
$env:P2_FINANCE_SOURCE_ROOT = (Resolve-Path finance).Path
& $python -B -m unittest test_release_reproduction test_negotiator_handoff test_finance_handoff test_final_readonly_flow test_service_final_readonly -v
Pop-Location
```

All these Agent tests use Mock/ASGI transport. No live Backend is contacted. Missing required configuration, wrong approval reference, tampered input hashes, stale baseline and forbidden Finance effects are negative cases. Original QA88 and FE-R counts remain separate.

## Snapshot provenance

`scripts/prepare_readonly_snapshot.py` verifies the published v30/v31 file hashes, then creates exactly `approved`, `verification_bundle`, `expected_target`, `historical_receipts`, `offline_records` in `.release-local/final-readonly-input.json`. It refuses to overwrite an existing output. It neither runs a workflow nor creates execution receipts. Historical receipt references are retained from the existing test structure; they do not establish that all referenced receipt files are included in this clone. Negotiator/Finance offline records are explicitly prior synthetic runs. Current Backend mismatch must remain BLOCKED; do not edit evidence to make it pass.

## Coordinated service launch (commands only; not executed on this candidate)

The current presentation services on 5173/8000/8010 must remain untouched. Use a separate machine/VM with these ports available after Backend-owner approval. Existing proxies and factory bind to loopback 8000/8010; changing the listener port alone does not reconfigure them. Backend V0.16 live compatibility remains unverified.

Backend owner provisions the existing `requirements.txt` environment and approved DB target; do not run migration/seed. Keep Analytics disabled. The Backend command from PR #9 is preserved:

```powershell
$env:P2_ANALYTICS_DATA = '0'
# Owner supplies protected Backend .env; never copy it from a teammate or publish it.
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --env-file .env
```

Agent Service requires four explicit process variables. Credentials are supplied through secure prompts in the relevant terminal, never `VITE_*`, source, logs or command history:

```powershell
$reader = Read-Host 'Approved Backend Reader token' -AsSecureString
$client = Read-Host 'Separate Agent client token (32-256 letters/digits/_/-)' -AsSecureString
$env:P2_READ_TOKEN = [System.Net.NetworkCredential]::new('', $reader).Password
$env:P2_AGENT_SERVICE_CLIENT_TOKEN = [System.Net.NetworkCredential]::new('', $client).Password
$env:P2_FINAL_READONLY_INPUT_PATH = (Resolve-Path .release-local/final-readonly-input.json).Path
$env:P2_FINAL_READONLY_APPROVAL_REFERENCE = 'USER_V3.2_FINAL_READONLY_DIAGNOSTIC'
Push-Location agent-service
python -B -m uvicorn integration.service_final_readonly:from_env --factory --host 127.0.0.1 --port 8010 --no-access-log
Pop-Location
```

Frontend uses its own terminal with the same Reader and separate client tokens injected securely as above:

```powershell
$env:P2_ENABLE_PROJECT_READ = '1'
$env:P2_ENABLE_AGENT_PREFLIGHT = '1'
$env:P2_PREFLIGHT_SCOPE_MODE = 'final_readonly'
Push-Location frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
Pop-Location
```

The factory does not load .env automatically. On terminal teardown remove the token environment variables. `P2_FINANCE_SOURCE_ROOT` remains explicit and must resolve to this repository's `agent-service/finance`; its path and audit checks are unchanged. Runtime results remain read-only diagnostics, not customer approval, contract, payment or complete seven-agent execution.

## PR #9 test mapping and remaining gates

The instructor's 30 cases remain in `docs/teacher-integration-test-cases-20261208.md`. No instructor case is newly marked PASS just because helper unit tests pass. Health/read/auth/estimate cases map to MERGE-T03/T09/T10; integrated display/reproduction to T12/T14. Mutation, DB infrastructure and Analytics cases are excluded from this authorization. MERGE-T08 is static contract comparison only. FE-R04/05 and full seven-agent live E2E remain REVIEW_REQUIRED.

Backend owner: confirm isolated data target, credentials, V0.16 runtime and read-only regression slot. Frontend owner: coordinate later FE-R04/05 and deployment proxy behavior; no additional Frontend product edits in STEP02. Commit/Push/PR/Main merge require separate approval.
