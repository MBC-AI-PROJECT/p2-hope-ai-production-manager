# STEP 17 — API integration review

## Review outcome

STEP 17 is intentionally implemented as a Frontend-only UI demonstration.
The approved API Contract, Communication Agent Mock JSON, Frontend mapping,
and current Backend OpenAPI version were not available during the prior STEP
16 source check. Their status and access evidence are recorded in
[`api-mapping.md`](./api-mapping.md). No endpoint, DTO field, enum, approval
rule, or response shape has been inferred from the UI requirements.

The synthetic UI ViewModels in `src/mocks/ui-demo/` must not be used as API
contracts or presented as official Agent fixtures. The existing generic
`src/shared/api/httpTransport.ts` is not wired into the screens. There are no
live API requests or business mutations.

## Required joint review

Before replacing the UI scenarios with API data, the team should jointly
confirm:

1. Approved API Contract and exact version; whether Backend OpenAPI V0.4 or
   newer supersedes V0.3.
2. Communication Agent Contract V0.2, Mock JSON V0.2, Frontend Handover V0.2,
   and Frontend API Mapping source versions and approval status.
3. Exact endpoint, method, request/response fields, nullability, enums, error
   shape, request ID, idempotency, document revision/hash, and permissions for
   each approved operation.
4. Dashboard metric definitions and authoritative financial calculations.
5. Project, inquiry, Agent Run, estimate, approval, invoice, and evidence DTO
   mappings to their screen ViewModels.
6. Human approval and explicit customer acceptance boundaries, including stale
   document/version conflict behavior.
7. Agent polling and retry policy, including failure/permission/conflict
   handling and duplicate-execution prevention.
8. Confirmed-payment semantics, duplicate-payment handling, balance ownership,
   and the prohibition on real billing or payment actions in P0.
9. Evidence provenance, source IDs, permitted excerpts, and behavior when
   evidence is missing or conflicting.
10. Transport selection, approved environment variable names, authentication,
    and the rule that a failed live connection must never silently fall back to
    Demo Mode.

## Screen-level integration backlog

| Screen | Contract-backed data required | Current status |
|---|---|---|
| Dashboard | Approved summary, project, approval, payment and Agent status reads | BLOCKED |
| AI Inbox | Inquiry registration/listing, analysis result, Agent Run, draft read/write and approval request | BLOCKED |
| Projects | Project detail, requirements, plan, customer response, contract, payment and timeline reads | BLOCKED |
| Estimates | Estimate/version, approved rate card, server calculation and validation | BLOCKED |
| Approvals | Pending document, version/hash, evidence, validation, authorization and audit operations | BLOCKED |
| Invoices | Draft/document reads, confirmed payment ledger and server-calculated balance | BLOCKED |
| Agent Logs | Run lookup/list, role/status/timeline/error/artifact and approved retry behavior | BLOCKED |
| Evidence | Authorized retrieval, provenance, source references and missing-evidence behavior | BLOCKED |

## Safety boundary

Do not connect the demo controls to real writes until the contract and
authorization rules are approved. Preserve human review, keep internal
approval separate from explicit customer acceptance, do not treat silence or
conditional acceptance as approval, and do not reuse approval for an outdated
document version. Actual email sending, approval, contracts, billing, payment,
tax invoice issuance, and Agent execution remain out of scope here.
