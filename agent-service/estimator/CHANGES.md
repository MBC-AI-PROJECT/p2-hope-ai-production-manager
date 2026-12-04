# Estimator Agent changes

## V0.1 — 2026-12-04 (offline)

Repository CONTRIBUTING.md and AGENTS.md require development records; the PR template has a CHANGES section. No existing CHANGELOG/CHANGES file was found. This component-local log avoids modifying shared team files.

- Implement Estimator V0.1 and the Producer input adapter with explicit structured validation.
- Validate B13 rate references; use B14 initial and B15 revised estimate Mock workflows. Backend fixture amounts remain authoritative; the Agent does not calculate financial totals.
- Add Plan Review Gate and EST-T15 protection: changed plans/options/email invalidate review; missing review blocks B14/B15/B29/approval. Preserve prior estimate content and identifiers.
- Stop on STALE_VERSION without automatic retry; block missing rates, unresolved rental days and unresolved policies.
- Preserve official OpenAPI V0.7-candidate, Backend B14/B15 fixtures and Producer schemas.
- Fix four QA defects: incomplete B15 request matching, acceptance of corrupted positive response amounts, insufficient demo assertions and unhandled Unicode input.
- Exclude private planning references from Git; provide raw Drive SHA-256 verification and deterministic reproduction of the unchanged reference snapshots.
- Separate product/references/full verification; absent originals are NOT_TESTED in product mode and FAIL in full/reference modes.
- Verify 52 full offline tests and six CLI scenarios; product scope has 51 tests. Missing and corrupted references correctly return exit 1.
- Preserve private raw evidence; publish derivatives replacing user-home path prefixes only. Record original and shared SHA-256 separately. Preserve result values, error types, traceback layout and exit codes.
- Document implementation, QA, reference provisioning, reproduction and handover.

Actual Backend API, database operations, LLM execution, RAG ingestion and Agent/Frontend integration remain **NOT_TESTED**. Offline PASS does not establish live integration or project completion.

## Shared evidence procedure

Keep raw evidence under the ignored `local-estimator-private/` directory. Never put raw traceback logs directly into the Commit allowlist. From the repository root:

```powershell
python agent-service/share_estimator_evidence.py --source local-estimator-private/step03-raw-evidence --output agent-service/evidence/<new-shared-directory>
```

The destination must not exist. `SHARED_EVIDENCE_MANIFEST.json` labels the files as derivatives and records both hashes plus replacement counts. Re-scan the complete Commit allowlist and staged bytes before publishing. The utility changes no test results and performs no network operations.

The earlier STEP02 manifests preserve historical original hashes. Three shared files now have sanitized derivatives at their existing public paths; `docs/estimator-step03-sanitization-20261204.json` maps those hashes to their private originals. The STEP03 Commit manifest is authoritative for the bytes being committed. Do not change the official reference manifest to accommodate derived evidence.

- Preserve exact Estimator file bytes through scoped Git attributes, preventing core.autocrlf from invalidating fixture and evidence hashes on checkout.
