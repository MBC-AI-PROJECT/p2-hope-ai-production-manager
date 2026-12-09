# DAY07 AI PM — REAL SERVICE MODE (2026-12-09)

GitHub AI source is now the shared delivery baseline. This DAY07 change adds PM/Office/Live runtime and tests; unchanged native agents are reused. Existing AI branch is based on 244164a; full specialist assets already merged into Main4449c02 are prerequisites for broader specialist tests and must be combined by the integration owner, not copied as new DAY07 changes. Prior ZIP314-file count is not this commit file count.

## Install on Lee Jinwook's integration PC

Backend127.0.0.1:8003, Agent127.0.0.1:8012, Frontend5175, PostgreSQL50114 on that PC. Agent never connects to PostgreSQL. Do not run database initialization, seed or migration scripts from this repository. Do not copy Kim Hyungseok's credentials. No remote-access or PostgreSQL exposure is required.

From the repository root (existing AI branch or team-approved combined integration checkout):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\agent-service\pm_commands\requirements-step03-lock.txt
.\.venv\Scripts\python.exe -m pip check
New-Item -ItemType Directory -Path .\.release-local/r1-results -ErrorAction SilentlyContinue
```

Python3.12.10 / OpenAI SDK3.62.2 and 26 locked packages match the development environment. Recipient fresh install is NOT_TESTED. No venv, credentials, cache or actual environment file is committed. API calls are authorized by CENTRAL PM's 2026-12-09 instruction; API permission is not human business approval.

## Safe local credentials and LIVE launch

Use a dedicated Agent PowerShell terminal. Do not enable a transcript, SDK debugging or environment dumps. The following function reads a hidden local prompt into process memory only; it does not print/write the credential:

```powershell
function Read-ProcessSecret([string]$Name) {
  $secureValue = Read-Host $Name -AsSecureString
  $secretPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureValue)
  try {
    [Environment]::SetEnvironmentVariable($Name, [Runtime.InteropServices.Marshal]::PtrToStringBSTR($secretPointer), 'Process')
  } finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($secretPointer)
    $secureValue.Dispose()
  }
}
Read-ProcessSecret 'P2_PM_SERVICE_TOKEN'
Read-ProcessSecret 'P2_PM_ACTOR_HMAC_KEY'
Read-ProcessSecret 'P2_OFFICE_READER_SERVICE_TOKEN'
Read-ProcessSecret 'OPENAI_API_KEY'
$env:P2_OFFICE_READER_BASE_URL = 'http://127.0.0.1:8003'
$env:P2_OFFICE_READER_AUDIENCE = Read-Host 'Exact Reader audience already configured in Backend8003 (non-secret)'
$env:P2_PM_MODEL_MODE = 'openai_live'
$env:OPENAI_MODEL = 'gpt-6.1-terra'
$env:P2_PM_LIVE_APPROVED = '1'
$env:P2_PM_LIVE_LEDGER = Join-Path (Resolve-Path .\.release-local/r1-results) 'R1-live-usage.json'
Set-Location .\agent-service
..\.venv\Scripts\python.exe -B -m pm_commands.serve_office_http
```

Working directory: `<repository>\agent-service`. Uses real Office HTTP reads and real OpenAI on this command; no fixture/fake fallback. Only the approved integration project's key is entered on this PC. This entry point does not read .env/.env.openai.local. Never pass P2_OFFICE_READER_HMAC_KEY into Agent; startup rejects it.

### Variables and required Backend alignment

| Variable | Scope |
|---|---|
| P2_PM_SERVICE_TOKEN | Backend+Agent, identical distinct service credential, >=32 characters |
| P2_PM_ACTOR_HMAC_KEY | Backend+Agent, identical ADMIN delegation signing credential, >=32 characters |
| P2_OFFICE_READER_SERVICE_TOKEN | Backend+Agent, identical Reader service credential, >=32 characters |
| P2_OFFICE_READER_HMAC_KEY | Backend ONLY, never Agent |
| P2_OFFICE_READER_AUDIENCE | Backend+Agent exactly identical explicit string, not inferred from URL |
| P2_OFFICE_READER_BASE_URL | Agent: http://127.0.0.1:8003 |
| P2_PM_MODEL_MODE | Agent AND Backend: openai_live for LIVE; deterministic_fake for DEMO |
| OPENAI_API_KEY | Agent only, approved project credential via hidden local prompt |
| OPENAI_MODEL | Agent: gpt-6.1-terra |
| P2_PM_LIVE_APPROVED | Agent: 1 records the granted CENTRAL PM authorization |
| P2_PM_LIVE_LEDGER | Agent: new local JSON path for one R1 experiment, contains no secrets |

Backend must enable P2_OFFICE_PM_ENABLED=1 and P2_OFFICE_READER_ENABLED=1. Reader permissions are ordered ['project:read','messages:read']; old office:read is rejected. The development test audience was http://127.0.0.1:8003; use the exact value chosen by Backend owner in both processes.

**Required FE/BE integration change:** Backend owner must configure PMGateway to validate against explicit P2_PM_MODEL_MODE and retain V3.4 schema/binding/human-review checks; Live rejects Fake responses. Frontend owner must accept natural-language text and label openai_live. AI commit contains none of those FE/BE files. CENTRAL PM has DAY07_FE_BE_AI_COMPATIBILITY.md/.patch for the final FE/BE cumulative-patch baseline (four files; recipient branches feature/backend-data and feature/frontend). Apply after owner review; do not overwrite unrelated work. See API_CONTRACT.md.

Frontend: VITE_OFFICE_CANDIDATE=1, VITE_OFFICE_PM_ENABLED=1, P2_OFFICE_BACKEND_ORIGIN=http://127.0.0.1:8003, P2_OFFICE_FRONTEND_PORT=5175. Backend: P2_OFFICE_FRONTEND_ORIGIN=http://127.0.0.1:5175. Internal credentials never go to the browser.

## Cost control / execution record

R1 deliberately remains a small experiment: one synthetic inquiry, one generation, input<=8000, output<=2048, retries0, total SDK operations<=3 (model access check + exact-input token-count endpoint + generation). The complete model input including instructions/tools/output-schema is counted before generation; >8000 or any preflight failure stops. Wrong model, malformed output, tool calls in final phase and invalid usage stop. No automatic Fake response.

Model gpt-6.1-terra Standard: input USD1 / 1M, output USD5 / 1M. One generation token maximum USD0.01824. Local reservation USD0.03648 includes an additional full-size token-priced allowance for counting, below USD0.50. No caching writes requested; unexpected cache/tier usage blocks. Reservation is a local conservative control, not a provider billing receipt. Actual token-priced usage estimate and model/request metadata are recorded. Model-access/token-count requests are counted in the three-operation limit; model access on recipient account remains unverified until execution.

Sources checked 2026-12-09: https://developers.openai.com/api/docs/models/gpt-6.1-terra and https://developers.openai.com/api/docs/guides/token-counting . Review rates before later experiments if they change.

`.release-local/r1-results/R1-live-usage.json` is written before network operations and after usage. It records reservations, HTTP/generation counts, input/output/reasoning usage, actual model ID, duration and allowlisted errors. It does not store API keys, auth headers, raw prompts or model responses. Existing ledger causes startup to stop: do not delete/reset it to silently replenish the budget. Preserve the prior result and review total spend before a further separately named experiment. This file is a COST ledger, not Project Memory. SDK/HTTP debug logging is suppressed for Live execution.

## R1 execution and result handover

1. Confirm Backend8003 is using the new integration DB50114 and its valid ADMIN/CLIENT accounts; Agent must not receive DB credentials.
2. CLIENT logs in on Frontend5175 and registers one new synthetic inquiry. ADMIN logs in and selects the saved inquiry. Use its actual new project_id/message_id/project_revision.
3. ADMIN submits: 고객 문의를 확인하고 어떤 영상 제작을 원하는지 분석해 줘. 부족한 정보와 고객에게 확인해야 할 질문을 정리해서 나에게 보고해 줘.
4. Check POST202 and poll through Backend. ADMIN report must show purpose, video/delivery scope, supplied information, missing information, customer questions and next action; mode must be OpenAI, status REVIEW_REQUIRED and customer delivery NOT_REQUESTED. Do not approve/send automatically.
5. Preserve .release-local/r1-results/R1-live-usage.json. Save ONLY the Backend PM GET response JSON (no request headers/cookies/HAR/environment dump) as .release-local/r1-results/R1-admin-report.json and an ADMIN report screenshot as R1-admin-report.png. Only synthetic data. Return these files plus error code if blocked to CENTRAL PM. Never send credentials or the complete browser network capture.

No separate health endpoint exists; unauthenticated Agent GET returns401 (liveness only). PM session authentication, scope, Reader signatures, input binding and Run ownership remain mandatory. The default Actor and Reader assertions last<=60seconds; expiration results in a blocked run, not an unsigned retry.

## DEMO / Offline modes, explicitly separate

- Actual Office Backend + Mock LLM: in a separate local process set P2_PM_MODEL_MODE=deterministic_fake; use the same serve_office_http command and valid Backend credentials. Set Backend to the same mode. This is **not offline**, because Reader still calls Backend.
- Fully offline approved fixtures/demo: from agent-service run `..\.venv\Scripts\python.exe -B -m pm_commands.run_local`. This uses the existing mock Backend/Agent path and does not require OpenAI credentials. Results are demo evidence, not real service evidence.
- Existing fixture_replay stays available only through the existing offline test/executor interface. Office service accepts only deterministic_fake or openai_live. No silent mode conversion.

## Current verified scope and limits

New changes: 7 Agent SDK MockTransport/ASGI tests PASS (including explicit Live HTTP gate) +1 Backend mode boundary test PASS = 8 unique PASS. Final affected success/error smoke2 PASS are repeats, not extra unique acceptance. UI typecheck/lint/build PASS. Earlier10 integration tests are historical and were not rerun wholesale. No real paid API call, DB connection, or server startup occurred for this change. Actual recipient Full Stack and R1 are NOT_TESTED pending returned evidence.

PM Router stays conservative/deterministic; Communication uses the real OpenAI adapter in LIVE. Existing specialists are shipped, not newly declared live-connected. R2 approval/customer delivery/reply loop, R3 Producer/Estimator/Verification actual Backend calculations, and R4 persistent Project Memory/Invoice remain follow-up integration. Real RAG is not in R1. Human review boundaries are implemented; actual Backend human-approval workflow is not completed here. PROCESS_LOCAL_ONLY is not persistent Memory and is lost on restart.

See repository CHANGES.md for detailed development history and exact commit path table. Historical logs/ZIPs/Snapshots are excluded. Never commit .release-local/r1-results. No DB or old server mutation is performed by these Agent startup instructions.

## Focused verification

From repository root run `python -B agent-service/pm_commands/verify_r1.py`. Network/DB/model calls are blocked by the runner; it uses SDK MockTransport. Broader specialist tests require the unchanged specialist assets from the combined Main source.
