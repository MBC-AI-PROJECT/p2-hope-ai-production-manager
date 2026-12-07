# TRACK B-04 — API Adapter Design Draft v0.1

- Status: DRAFT — conceptual design only; no source code created
- Reusable transport: `frontend/src/shared/api/httpTransport.ts`
- Contract basis: Backend OpenAPI v0.13 candidate; Agent materials v0.2 review status
- Related: [reuse analysis](./track-b-01-code-reuse-analysis-v0.1.md), [DTO draft](./track-b-02-dto-design-draft-v0.1.md), [auth/state design](./track-b-05-auth-error-state-design-v0.1.md), [screen map](./track-b-06-screen-api-integration-design-v0.1.md)

## Proposed layers

```text
Feature page
  -> query/mutation hook (approved retry and cache rules only)
  -> endpoint adapter (path/query + DTO validation)
  -> ApiTransport (existing generic fetch transport)
  -> approved Backend / Agent access boundary

Validated API DTO -> explicit mapper -> screen ViewModel
```

The page consumes a screen-level result and does not construct endpoint paths,
read credentials, or calculate business values. API DTOs remain separate from
the existing `src/mocks/ui-demo` ViewModels. There is no implicit
`live-or-mock` adapter.

## Read-only candidate adapter surface

These names and endpoints come from the v0.13 candidate and are not an
implementation authorization.

| Proposed adapter operation | Candidate ID / endpoint | Design notes |
|---|---|---|
| `getHealth` | B41 `GET /api/v1/health` | Candidate has no operation-level security declaration; access policy still needs approval |
| `getDashboardSummary` | B40 `GET /api/v1/dashboard/summary` | Candidate requires `mode=demo`; read authorization declared |
| `listProjects` | B03 `GET /api/v1/projects` | Candidate `limit`, `cursor`, nullable `status`; validate query values |
| `getProject` | B04 `GET /api/v1/projects/{id}` | Path ID must satisfy candidate constraints and approved ID mapping |
| `listProjectEmails` | B06 `GET /api/v1/projects/{id}/emails` | Candidate pagination; email text remains untrusted content |
| `listProjectEstimates` | B16 `GET /api/v1/projects/{id}/estimates` | Candidate read endpoint; confirm screen/data ownership |
| `getEstimate` | B17 `GET /api/v1/estimates/{id}` | Candidate read endpoint |
| `listApprovals` | B21 `GET /api/v1/approvals` | Candidate filters include target/project/status plus pagination |
| `listInvoices` | B31 `GET /api/v1/invoices` | Candidate filters include project/contract/status plus pagination |
| `getInvoice` | B32 `GET /api/v1/invoices/{id}` | Candidate read endpoint |
| `getAgentRun` | G02 `GET /agent/v1/runs/{run_id}` | Agent source remains `REVIEW_REQUIRED`; do not implement from Mock examples alone |

## Adapter responsibilities

- Build query strings with `URLSearchParams`, preserving the approved cursor
  encoding and omitting only truly absent optional query parameters.
- Encode path segments and validate identifiers before sending.
- Use the existing transport's configured base URL, timeout, and AbortSignal.
- Validate the envelope and endpoint DTO at runtime before returning data.
- Preserve request IDs and safe error classifications for screen state.
- Keep server-provided totals/statuses authoritative; map to labels without
  recomputing them.
- Avoid logging request/response bodies, authorization values, personal data,
  email bodies, or tokens.

The existing transport currently accepts an `ApiRequest` and returns
`Promise<unknown>`. It does not add auth, request-ID, idempotency headers, or
DTO validation. Any changes to that boundary require later implementation
approval and focused tests.

## Write and Agent actions

No write adapter is authorized in this design phase. Candidate Backend write
operations such as B14/B15 (estimate), B19/B20 (approval), B30/B33/B34
(invoice/payment), and G01/G03 (Agent runs) must not be invoked. Before a
future write adapter is approved, document its request schema, permissions,
idempotency key lifecycle, revision/content-hash preconditions, human
confirmation, audit evidence, duplicate handling, and safe retry policy.

G01/G03 POST must not be executed as part of design validation. An HTTP 202
example indicates accepted work, not successful completion.

## Mock adapter policy

Current UI Mock data can continue to feed the existing pages in an explicitly
selected demo/presentation mode. It must remain visibly marked `UI MOCK`.
Live errors, absent server fields, or unavailable Agent services must not
silently select `demoData.ts`. The Agent Mock JSON is not interchangeable with
the Frontend UI Mock and must not be labeled as a live Agent execution.
