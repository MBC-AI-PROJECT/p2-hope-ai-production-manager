# TRACK B-01 — Frontend Code Reuse Analysis v0.1

- Status: DRAFT — design only; no source changes
- Frontend baseline: `feature/frontend` at `785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb`
- Evidence basis: current Frontend tree, STEP 16-4-A v0.2, Backend OpenAPI v0.13 candidate, Agent Mock/Contract v0.2
- Related: [DTO draft](./track-b-02-dto-design-draft-v0.1.md), [adapter design](./track-b-04-api-adapter-design-draft-v0.1.md), [readiness report](./track-b-08-design-readiness-report-v0.1.md)

## Purpose and boundaries

This analysis identifies reusable Frontend code and the missing integration
seams for TRACK B. It does not modify source, package/configuration files,
contracts, mock data, worktrees, or runtime services. The existing UI MOCK
experience remains the fallback only when a user explicitly selects that
mode; a failed live request must never silently display mock data as a live
result.

The Backend OpenAPI v0.13 and Agent materials are candidates / review
materials, not jointly approved contracts. Their paths and fields below are
design inputs only.

## Existing implementation and reuse decision

| Existing source | Verified role | Reuse decision | Gap / guard |
|---|---|---|---|
| `src/app/router.tsx` | React Router routes for Dashboard, Inbox, Projects, Estimates, Approvals, Invoices, Agent Log; Evidence is a Header panel, not a route | Keep routes and navigation; add no route for this design task | Route params and UI scenario keys are not confirmed Backend IDs |
| `src/shared/ui/AppShell` and shared UI | Common layout, notices, dialogs, loading/error presentation | Keep the current shell and UI MOCK notices | Do not imply mock actions changed business state |
| `src/mocks/ui-demo/types.ts` and `demoData.ts` | Synthetic UI ViewModels and local scenarios | Keep unchanged for explicit UI MOCK mode | Not API DTOs, fixtures, persistent records, or authoritative amounts |
| `src/shared/api/httpTransport.ts` | Generic fetch transport; JSON, timeout, AbortSignal, typed transport errors, configured-origin guard, redirect rejection | Reuse as the low-level transport after auth/config policy is approved | Not connected to screens; no auth, DTO validation, request-ID or idempotency behavior |
| Existing query-client configuration | React Query dependency/configuration exists; current defaults are documented in STEP 16-4-A | Reuse only after query keys, error policy, and retry rules are approved | Existing generic retry defaults do not define Agent polling or API retry semantics |
| `frontend/vite.config.ts` | Vite + React/Tailwind plugins | Preserve | No API proxy currently exists; adding one requires approved target and security policy |
| Root `.env.example` | Empty Backend/Agent URL placeholders | Preserve | No secret values in browser variables; no real `.env` was inspected |

## Proposed integration boundary

1. A configuration/auth boundary selects an explicitly approved live transport
   or the existing UI MOCK mode. It must not infer a mode from a network error.
2. Endpoint adapters use the reusable transport and return validated API DTOs.
3. DTO-to-view-model mapping converts API data into presentation-specific
   shapes; mock ViewModels remain separate.
4. Existing pages render the ViewModel and shared loading, empty, error, and
   human-review states. They do not calculate authoritative money or change
   business state.
5. Any write or Agent action stays disabled until its approved contract,
   authorization, idempotency, validation, and human-approval rules are
   recorded.

The detailed DTO, validation, adapter, auth/state, and screen mappings are in
the related documents linked above. No code skeleton is created in this
analysis.

## Reuse conclusion

The generic transport and current presentation layer are reusable. There is
no existing endpoint adapter, approved API DTO layer, runtime validator,
authentication integration, polling controller, or live-to-UI mapper to
reuse. Implementation readiness remains blocked by missing official source
files and approval evidence; this document does not approve any candidate.
