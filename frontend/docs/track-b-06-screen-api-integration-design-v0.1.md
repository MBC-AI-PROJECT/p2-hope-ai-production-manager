# TRACK B-06 — Screen/API Integration Design v0.1

- Status: DRAFT — route-to-API mapping only; no endpoint called
- Frontend baseline: `feature/frontend` at `785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb`
- Contract basis: Backend OpenAPI v0.13 candidate and Agent v0.2 review material
- Related: [DTO draft](./track-b-02-dto-design-draft-v0.1.md), [adapter design](./track-b-04-api-adapter-design-draft-v0.1.md), [auth/state](./track-b-05-auth-error-state-design-v0.1.md), [scenario suite](./track-b-07-integration-test-scenarios-v0.1.md)

## Actual Frontend routes

The route names below are read from `src/app/router.tsx`. Local route keys
identify the existing UI demo only; they are not established Backend IDs.
Evidence is a Header panel, not a registered route.

| Existing screen | Route / entry | Current data boundary |
|---|---|---|
| Dashboard | `/dashboard` | Synthetic dashboard and Portfolio Showcase |
| AI Inbox | `/inbox` | Synthetic inbox scenarios |
| Project list/detail | `/projects`, `/projects/:projectKey` | Synthetic projects |
| Estimate list/detail | `/estimates`, `/estimates/:estimateKey` | Synthetic estimates |
| Approval list/review | `/approvals`, `/approvals/review` | Synthetic approval previews |
| Invoice list/draft | `/invoices`, `/invoices/draft` | Synthetic invoice/ledger previews |
| Agent log/detail | `/agent-log`, `/agent-log/details` | Synthetic runs and retry preview |
| Evidence panel | Header-triggered panel | Local synthetic evidence examples |

## Candidate mapping

Every Backend identifier and route below remains a candidate. `NOT_VERIFIED`
means the mapping needs an approved contract or missing source.

| Screen | Read data candidate | Mapping / limitations | Write or action boundary |
|---|---|---|---|
| Dashboard | B40 summary; B03 project list; optionally B21 approval list | Map only server DTO values; Portfolio Showcase remains synthetic and must retain UI MOCK labeling. Failed Agent runs are not confirmed by the dashboard data alone | No state changes; no local financial calculations |
| AI Inbox | B06 project email list for a confirmed project; G02 run lookup only for approved run IDs | B06 is per project and is not a general inbox contract. G01 execution and run-to-email relationship remain `NOT_VERIFIED` | G01 POST and B05 email creation are not executed; draft/send interactions remain previews |
| Project detail | B04 project detail; B06 emails; B16 estimates if approved | Candidate `project_id` mapping to existing `projectKey` unresolved; candidate production-plan list is a separate unapproved operation | No requirement patch, transition, customer acceptance, or payment action |
| Estimate list/detail | B16 list and B17 detail | Display Backend totals as provided; rate-card, line-level response mapping, and view-model fields need approved schema mapping | B14/B15 estimate creation/revision remain disabled |
| Approval list/review | B21 approval list | Candidate offers filters and pagination; v0.13 has no matching `GET /approvals/{id}` detail route | B19 request and B20 decision are not invoked; Frontend does not approve |
| Invoice list/draft | B31 list and B32 detail | Candidate list/detail are read-only; draft route's current local preview is not a server draft | B30/B33/B34 create/revise/payment actions are not invoked |
| Agent log/detail | G02 run lookup | Agent API is `REVIEW_REQUIRED`; no live run IDs, final DTO, polling limits, or terminal-state agreement | G01/G03 POST and automatic retry are prohibited in this phase |
| Evidence panel | No matching approved source identified | No evidence/RAG read endpoint was found in the candidate paths inspected; local examples remain synthetic and cannot become citations | No retrieval, evidence registration, or source assertion |

## View-model mapping constraints

- Keep current `Demo*` ViewModels and demo-data scenarios unchanged.
- Use a separate adapter mapper for server DTOs; retain wire fields and
  nullability until the mapper chooses a display representation.
- Do not use display labels as authoritative statuses or numeric values.
- Do not label Agent Mock playback as live Agent execution.
- Keep internal approval and explicit customer acceptance distinct.
- Do not turn a missing source into a fabricated empty list or a successful
  UI state.

## Mapping readiness

Read-only endpoint shape mapping is possible against candidate schemas for
Dashboard, Projects, Estimates, Approvals, and Invoices. Live screen
integration is not ready because the candidate is not the approved Contract,
authentication/base URL policy is missing, Backend/Agent services were not
available in the prior environment check, and no integration tests have been
run. The Evidence and Agent mappings remain especially incomplete.
