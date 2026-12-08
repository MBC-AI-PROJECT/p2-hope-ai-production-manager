# DAY 06 STEP 02–05 Implementation plan

Date: 2026-12-08 / TEAM HOPE. User specification in this session is authoritative.

Goal: isolated GPU environment, provisional 210-row synthetic Task A dataset,
human review export, and guarded training/evaluation runners. No training now.

Architecture: standalone Python modules under experiments/communication_bert.
No imports from product agents; no DB, backend, paid API or external messaging.
Model and package versions follow the user's pinned specification. All caches,
temporary files and artifacts remain inside this worktree. Existing worktrees
are read-only except the explicitly approved shared Git worktree metadata.

## Decisions
- Native execution in this session. User requested continuous implementation;
  no repeated design/installation approval gates. No commits, pushes or merges.
- Workspace _TOOLS/PYTHON312_NUGET/tools/python.exe is usable Python 3.12.10 x64.
- Seed 42; max_length 128; batch 8; frozen encoder; head learning rate 0.001;
  10 epochs maximum. Validation macro-F1 selects best checkpoint (earliest tie).
- Validation-only confidence selection: grid 0.50..0.95 step 0.05 plus 1.0;
  maximize coverage subject to accepted accuracy >=0.90 and zero observed
  conditional_acceptance -> explicit_acceptance. Abstain if none feasible.
  This small validation sample cannot establish production safety.
- Test never participates in fitting, model selection or threshold tuning.
- 210 rows: 120/30/60, each label 20/5/10. Language totals 105 Korean/105 English.
- Human review CSV binds each row's original text/label/split/family to its
  SHA256; approved labels are consumed from CSV only after all rows approved.
- Family is the production scenario, shared across intents and paired
  translations. Every family belongs to exactly one split.

## Work and verification
- [x] Preflight, remote branch absence, before hashes, worktree, venv.
- [x] Install pinned GPU dependencies; pip check; record resolved versions.
- [x] Download only 6 allowed pinned files; SHA256 and sizes; offline GPU forward.
- [x] Tests first for input handling, schema/leakage detection, review gate,
  threshold selection, metrics, encoder freeze and safe run outputs.
- [x] Author scenario-isolated bilingual data and review CSV; validate counts,
  IDs, normalized duplicate and near-duplicate cross-split checks.
- [x] Implement offline training/evaluation; test math with fabricated arrays
  and model freeze without training. Execute guard failures, never fit data.
- [x] Fresh complete experiment test suite, final preservation comparison,
  documentation, evidence inventory and handover.

## Review focus
CSV approval cannot survive changed data silently; no duplicate review IDs.
Blank/non-string input must fail before tokenization. New-production requests
require an explicit scope flag and are excluded from Task A.
Translation/family reuse across splits fails validation. Near-duplicate scan
is a heuristic, not proof of semantic novelty; human review remains required.
Zero accepted predictions and absent classes yield finite metrics.
Checkpoint reload verifies dataset/review/config hashes before final testing.

## Scope of validation
Only standalone experiment tests run. Product suites can touch external services
and are not run under this task's DB/API prohibition. No product code changes.

## Completion ledger

2026-12-08: pinned installation and pip check PASS; model 6 files hash verified.
Actual offline GPU forward PASS; untrained classification accuracy not evaluated.
Dataset 210 rows, 35 families, language balance and QA PASS; 210 human reviews pending.
Final experiment suite: 37 tests PASS; training/evaluation CLI review guards PASS.
Review regressions were observed failing first and repaired; see DECISIONS.md.
Communication original 530 file hashes/status/HEAD unchanged; Integration equality
FAIL because concurrent HEAD/files changed. No repair/reset attempted there.
All checklist tasks refer to performing checks, not to claiming the Integration
snapshot was unchanged. No training, final evaluation, commit, push or merge.
