# STEP06 approved selective Commit preparation

Branch feature/ai-verification-agent; base290525d572d3b1d772cf35f416984629aa52fec4. Stage/Commit/normal branch Push approved by HUMAN. No main or other branch changes.

## Actual pre-stage selection
Included 58 files (prior56 + STEP06_PRECOMMIT_REVIEW.md + scoped .gitattributes). Excluded/local preserved 157 files at this checkpoint (prior148; added execution and Git-review records). Post-commit evidence may increase the local excluded count. Previous proposal preserved in evidence/step041-COMMIT_PREPARATION-before-step06.md.

## Allowlist
- agent-service/verification/.gitattributes
- agent-service/run_verification_offline.py
- agent-service/tests/verification/audit_support.py
- agent-service/tests/verification/run_suite.py
- agent-service/tests/verification/test_boundaries.py
- agent-service/tests/verification/test_hardening.py
- agent-service/tests/verification/test_multi_target.py
- agent-service/tests/verification/test_runtime.py
- agent-service/tests/verification/test_t18_closure.py
- agent-service/tests/verification/test_trace_cli.py
- agent-service/verification/__init__.py
- agent-service/verification/contracts.py
- agent-service/verification/explanations.py
- agent-service/verification/fixtures/cases.json
- agent-service/verification/fixtures/hardening_v03.json
- agent-service/verification/fixtures/multi_target_v02.json
- agent-service/verification/fixtures/t18_closure.json
- agent-service/verification/mock_adapter.py
- agent-service/verification/multi_target.py
- agent-service/verification/pins.py
- agent-service/verification/pins_hardening.py
- agent-service/verification/pins_t18.py
- agent-service/verification/pins_v02.py
- agent-service/verification/references.py
- agent-service/verification/references/diagnostic_reference_v02.json
- agent-service/verification/references/equipment_t18.json
- agent-service/verification/references/invoice-workflow-expected.json
- agent-service/verification/references/manifest.json
- agent-service/verification/references/manifest_t18.json
- agent-service/verification/references/manifest_v02.json
- agent-service/verification/references/openapi-v0.13-candidate.json
- agent-service/verification/references/registry.json
- agent-service/verification/runtime.py
- agent-service/verification/schemas/input.json
- agent-service/verification/schemas/output.json
- docs/verification/ARCHITECTURE.md
- docs/verification/CHANGES.md
- docs/verification/COMMIT_PREPARATION.md
- docs/verification/CONTRACT_BOUNDARIES.md
- docs/verification/HANDOFF.md
- docs/verification/QA_ASSERTION_AUDIT.json
- docs/verification/QA_MATRIX.json
- docs/verification/QA_MATRIX.md
- docs/verification/README.md
- docs/verification/RUNTIME_DEPENDENCY.md
- docs/verification/SOURCE_REGISTER.md
- docs/verification/STEP041_FINAL_CLOSURE_REPORT.md
- docs/verification/STEP04_QA_HARDENING_REPORT.md
- docs/verification/STEP06_PRECOMMIT_REVIEW.md
- docs/verification/evidence/20261204T072131278902Z-report.json
- docs/verification/evidence/20261204T080753569977Z-observations.json
- docs/verification/evidence/20261204T080753569977Z-report.json
- docs/verification/evidence/20261204T080753569977Z-target-handoffs.json
- docs/verification/evidence/step041-portable-reproduction.json
- docs/verification/evidence/step041-protection-after.json
- docs/verification/evidence/step041-protection-before.json
- docs/verification/evidence/step041-repro-package.json
- docs/verification/evidence/step041-security-review.json

## Excluded - preserve in original worktree
Locations: docs/verification/evidence and docs/verification/repro. Do not delete or move.

- docs/verification/evidence/20261204T070613005439Z-report.json
- docs/verification/evidence/20261204T070613005439Z-tests.txt
- docs/verification/evidence/20261204T070748723301Z-report.json
- docs/verification/evidence/20261204T070748723301Z-tests.txt
- docs/verification/evidence/20261204T071542982640Z-report.json
- docs/verification/evidence/20261204T071542982640Z-tests.txt
- docs/verification/evidence/20261204T072131278902Z-tests.txt
- docs/verification/evidence/20261204T072254514886Z-report.json
- docs/verification/evidence/20261204T072254514886Z-tests.txt
- docs/verification/evidence/20261204T072602044255Z-report.json
- docs/verification/evidence/20261204T072602044255Z-tests.txt
- docs/verification/evidence/20261204T072802733327Z-report.json
- docs/verification/evidence/20261204T072802733327Z-tests.txt
- docs/verification/evidence/20261204T072813787596Z-handoffs.json
- docs/verification/evidence/20261204T072813787596Z-report.json
- docs/verification/evidence/20261204T072813787596Z-tests.txt
- docs/verification/evidence/20261204T072939904727Z-handoffs.json
- docs/verification/evidence/20261204T072939904727Z-report.json
- docs/verification/evidence/20261204T072939904727Z-tests.txt
- docs/verification/evidence/20261204T073011445078Z-handoffs.json
- docs/verification/evidence/20261204T073011445078Z-report.json
- docs/verification/evidence/20261204T073011445078Z-tests.txt
- docs/verification/evidence/20261204T073102690801Z-handoffs.json
- docs/verification/evidence/20261204T073102690801Z-report.json
- docs/verification/evidence/20261204T073102690801Z-tests.txt
- docs/verification/evidence/20261204T073159285501Z-handoffs.json
- docs/verification/evidence/20261204T073159285501Z-report.json
- docs/verification/evidence/20261204T073159285501Z-target-handoffs.json
- docs/verification/evidence/20261204T073159285501Z-tests.txt
- docs/verification/evidence/20261204T074234570363Z-handoffs.json
- docs/verification/evidence/20261204T074234570363Z-report.json
- docs/verification/evidence/20261204T074234570363Z-target-handoffs.json
- docs/verification/evidence/20261204T074234570363Z-tests.txt
- docs/verification/evidence/20261204T074532832285Z-handoffs.json
- docs/verification/evidence/20261204T074532832285Z-report.json
- docs/verification/evidence/20261204T074532832285Z-target-handoffs.json
- docs/verification/evidence/20261204T074532832285Z-tests.txt
- docs/verification/evidence/20261204T074602628982Z-handoffs.json
- docs/verification/evidence/20261204T074602628982Z-report.json
- docs/verification/evidence/20261204T074602628982Z-target-handoffs.json
- docs/verification/evidence/20261204T074602628982Z-tests.txt
- docs/verification/evidence/20261204T074707254002Z-handoffs.json
- docs/verification/evidence/20261204T074707254002Z-report.json
- docs/verification/evidence/20261204T074707254002Z-target-handoffs.json
- docs/verification/evidence/20261204T074707254002Z-tests.txt
- docs/verification/evidence/20261204T074801249342Z-handoffs.json
- docs/verification/evidence/20261204T074801249342Z-report.json
- docs/verification/evidence/20261204T074801249342Z-target-handoffs.json
- docs/verification/evidence/20261204T074801249342Z-tests.txt
- docs/verification/evidence/20261204T074910975425Z-handoffs.json
- docs/verification/evidence/20261204T074910975425Z-observations.json
- docs/verification/evidence/20261204T074910975425Z-report.json
- docs/verification/evidence/20261204T074910975425Z-target-handoffs.json
- docs/verification/evidence/20261204T074910975425Z-tests.txt
- docs/verification/evidence/20261204T075145167522Z-handoffs.json
- docs/verification/evidence/20261204T075145167522Z-observations.json
- docs/verification/evidence/20261204T075145167522Z-report.json
- docs/verification/evidence/20261204T075145167522Z-target-handoffs.json
- docs/verification/evidence/20261204T075145167522Z-tests.txt
- docs/verification/evidence/20261204T075158113262Z-handoffs.json
- docs/verification/evidence/20261204T075158113262Z-observations.json
- docs/verification/evidence/20261204T075158113262Z-report.json
- docs/verification/evidence/20261204T075158113262Z-target-handoffs.json
- docs/verification/evidence/20261204T075158113262Z-tests.txt
- docs/verification/evidence/20261204T075725832069Z-handoffs.json
- docs/verification/evidence/20261204T075725832069Z-observations.json
- docs/verification/evidence/20261204T075725832069Z-report.json
- docs/verification/evidence/20261204T075725832069Z-target-handoffs.json
- docs/verification/evidence/20261204T075725832069Z-tests.txt
- docs/verification/evidence/20261204T075739385884Z-handoffs.json
- docs/verification/evidence/20261204T075739385884Z-observations.json
- docs/verification/evidence/20261204T075739385884Z-report.json
- docs/verification/evidence/20261204T075739385884Z-target-handoffs.json
- docs/verification/evidence/20261204T075739385884Z-tests.txt
- docs/verification/evidence/20261204T080517612366Z-handoffs.json
- docs/verification/evidence/20261204T080517612366Z-observations.json
- docs/verification/evidence/20261204T080517612366Z-report.json
- docs/verification/evidence/20261204T080517612366Z-target-handoffs.json
- docs/verification/evidence/20261204T080517612366Z-tests.txt
- docs/verification/evidence/20261204T080652677225Z-handoffs.json
- docs/verification/evidence/20261204T080652677225Z-observations.json
- docs/verification/evidence/20261204T080652677225Z-report.json
- docs/verification/evidence/20261204T080652677225Z-target-handoffs.json
- docs/verification/evidence/20261204T080652677225Z-tests.txt
- docs/verification/evidence/20261204T080708753723Z-handoffs.json
- docs/verification/evidence/20261204T080708753723Z-observations.json
- docs/verification/evidence/20261204T080708753723Z-report.json
- docs/verification/evidence/20261204T080708753723Z-target-handoffs.json
- docs/verification/evidence/20261204T080708753723Z-tests.txt
- docs/verification/evidence/20261204T080753569977Z-handoffs.json
- docs/verification/evidence/20261204T080753569977Z-tests.txt
- docs/verification/evidence/20261204T081951610626Z-handoffs.json
- docs/verification/evidence/20261204T081951610626Z-observations.json
- docs/verification/evidence/20261204T081951610626Z-report.json
- docs/verification/evidence/20261204T081951610626Z-target-handoffs.json
- docs/verification/evidence/20261204T081951610626Z-tests.txt
- docs/verification/evidence/boundaries-red.txt
- docs/verification/evidence/green-first.txt
- docs/verification/evidence/green-second.txt
- docs/verification/evidence/green-third.txt
- docs/verification/evidence/red.txt
- docs/verification/evidence/step02-QA_MATRIX-preserved.json
- docs/verification/evidence/step02-QA_MATRIX-preserved.md
- docs/verification/evidence/step02-test_trace_cli-preserved.txt
- docs/verification/evidence/step03-20261204T073545Z-source-manifest.json
- docs/verification/evidence/step03-QA_MATRIX-before-step04.json
- docs/verification/evidence/step04-COMMIT_PREPARATION-before-step041.md
- docs/verification/evidence/step04-QA_MATRIX-before-step041.json
- docs/verification/evidence/step04-handoff-review.json
- docs/verification/evidence/step04-protection-after.json
- docs/verification/evidence/step04-protection-before.json
- docs/verification/evidence/step04-security-review.json
- docs/verification/evidence/step041-COMMIT_PREPARATION-before-step06.md
- docs/verification/evidence/step06-allowlist.json
- docs/verification/evidence/step06-commit-message.txt
- docs/verification/evidence/step06-prestage-audit.json
- docs/verification/evidence/trace-red.txt
- docs/verification/repro/step041-allowlist/agent-service/run_verification_offline.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/audit_support.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/run_suite.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/test_boundaries.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/test_hardening.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/test_multi_target.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/test_runtime.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/test_t18_closure.py
- docs/verification/repro/step041-allowlist/agent-service/tests/verification/test_trace_cli.py
- docs/verification/repro/step041-allowlist/agent-service/verification/__init__.py
- docs/verification/repro/step041-allowlist/agent-service/verification/contracts.py
- docs/verification/repro/step041-allowlist/agent-service/verification/explanations.py
- docs/verification/repro/step041-allowlist/agent-service/verification/fixtures/cases.json
- docs/verification/repro/step041-allowlist/agent-service/verification/fixtures/hardening_v03.json
- docs/verification/repro/step041-allowlist/agent-service/verification/fixtures/multi_target_v02.json
- docs/verification/repro/step041-allowlist/agent-service/verification/fixtures/t18_closure.json
- docs/verification/repro/step041-allowlist/agent-service/verification/mock_adapter.py
- docs/verification/repro/step041-allowlist/agent-service/verification/multi_target.py
- docs/verification/repro/step041-allowlist/agent-service/verification/pins.py
- docs/verification/repro/step041-allowlist/agent-service/verification/pins_hardening.py
- docs/verification/repro/step041-allowlist/agent-service/verification/pins_t18.py
- docs/verification/repro/step041-allowlist/agent-service/verification/pins_v02.py
- docs/verification/repro/step041-allowlist/agent-service/verification/references.py
- docs/verification/repro/step041-allowlist/agent-service/verification/references/diagnostic_reference_v02.json
- docs/verification/repro/step041-allowlist/agent-service/verification/references/equipment_t18.json
- docs/verification/repro/step041-allowlist/agent-service/verification/references/invoice-workflow-expected.json
- docs/verification/repro/step041-allowlist/agent-service/verification/references/manifest.json
- docs/verification/repro/step041-allowlist/agent-service/verification/references/manifest_t18.json
- docs/verification/repro/step041-allowlist/agent-service/verification/references/manifest_v02.json
- docs/verification/repro/step041-allowlist/agent-service/verification/references/openapi-v0.13-candidate.json
- docs/verification/repro/step041-allowlist/agent-service/verification/references/registry.json
- docs/verification/repro/step041-allowlist/agent-service/verification/runtime.py
- docs/verification/repro/step041-allowlist/agent-service/verification/schemas/input.json
- docs/verification/repro/step041-allowlist/agent-service/verification/schemas/output.json
- docs/verification/repro/step041-allowlist/docs/verification/evidence/20261204T072131278902Z-report.json
- docs/verification/repro/step041-allowlist/docs/verification/evidence/20261204T080915445367Z-handoffs.json
- docs/verification/repro/step041-allowlist/docs/verification/evidence/20261204T080915445367Z-observations.json
- docs/verification/repro/step041-allowlist/docs/verification/evidence/20261204T080915445367Z-report.json
- docs/verification/repro/step041-allowlist/docs/verification/evidence/20261204T080915445367Z-target-handoffs.json
- docs/verification/repro/step041-allowlist/docs/verification/evidence/20261204T080915445367Z-tests.txt

## Confirmed Commit message

feat(verification): complete offline verification and hardening

CHANGES
- Implement deterministic offline Verification Agent runtime.
- Add structured input and output validation guards.
- Implement B18 mock validation for EMAIL, ESTIMATE and INVOICE.
- Add multi-target evidence and workflow diagnostics.
- Separate backend validation, agent diagnostics and human approval.
- Add approval eligibility, execution prechecks and revalidation diagnostics.
- Add customer response, contract, payment and delivery verification.
- Add invoice snapshot and fixed approval validation safeguards.
- Implement deterministic error explanations and structured handoff recommendations.
- Add six offline demo scenarios and PM/frontend handoff examples.
- Complete T18 equipment duration and quantity verification.
- Add adversarial, regression and hardening tests.
- Preserve authoritative mock results and original fixture integrity.
- Document execution evidence, contract boundaries and integration limitations.
- Keep live external calls, approvals and business execution disabled.

VALIDATION
- Pre-commit workspace: 78 test methods and 100 subtests; failures/errors/skips 0.
- VER-T01-T40 and VER-X01-X14: 54 PASS in fixed synthetic scope.
- VER-H01-H14: 14 PASS; six demos and 24 handoff cases verified.
- Local isolated package: 77 PASS / 1 SKIP; only X08 external Producer original audit skips.
- Remote clone reproduction has not yet been performed at commit time.
- Actual external calls, approval requests, decisions and business executions: 0.

LIMITATIONS
- OpenAPI V0.13-candidate is a pinned mock reference, not an approved operating contract.
- No live Backend, DB or multi-agent integration; no persistent multi-worker guarantee.
- Optional LLM explanation omitted from P0.


## Reproduction limit
All Runtime dependencies and mandatory baseline evidence are included. Local isolated package77 PASS/1 SKIP (X08 external Producer original only). Accepted by HUMAN; no other skip/failure accepted. No remote clone has run at pre-commit time.

Packaging correction: preserve exact bytes for pinned Verification assets using a scoped .gitattributes. No global Git setting or original fixture changed. Earlier pre-stage excluded count is a checkpoint; new reproduction/log records remain local.
