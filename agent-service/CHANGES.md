# CHANGES

## 2026-12-07 — Negotiator P0 offline release

- Add strict JSON, JCS hashing, input/output schemas, Reference and Context validation.
- Implement customer response classification, change, impact and negotiation strategy analysis.
- Separate immutable Analysis, append-only Review and Current State operations.
- Store immutable Proposal Subjects before review and finalize Handoffs independently.
- Preserve SQLite transactions, migration compatibility, stale-review protection and independent idempotency.
- Add a local Mock PM receiver, execution traces, offline CLI and synthetic scenarios A through H.
- Keep customer acceptance, internal approval and execution authorization flags false.
- Fix missing impact explanations for reduced shooting days, equipment compatibility and location permits.
- Cover 239 unique regression tests and 42 business QA cases; discovery overlaps are not added to these totals.
- Verify the four pinned Reference JSON contents against the existing private team Backend branch.
- Point Backend schema tests at the identical runtime OpenAPI copy; exclude duplicate handover sources from publication.
- Preserve pinned Reference bytes across Git line-ending conversion with scoped attributes.
- Exclude private local paths, environment files, historical raw evidence and unverified source snapshots.
- Provide release provenance, QA results, integration handover and a 19-document Drive publication index.

## Release boundaries

- This release supports offline synthetic execution and mock proposal receipt only.
- Live LLM is deferred. Actual Backend and product-agent integration remains untested.
- The MASTER V0.3 audit hash and operational TrustAnchor remain REVIEW_REQUIRED.
- Team reproduction and official Drive publication remain pending.
- Historical development records are preserved locally; this English changelog summarizes the published scope.
