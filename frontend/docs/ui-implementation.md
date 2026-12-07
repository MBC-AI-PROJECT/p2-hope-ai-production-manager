# STEP 17 — Frontend UI implementation

## Status and scope

This is a Desktop-only UI demonstration for the HOPE Frontend. The pages use
synthetic, Frontend-specific ViewModels in `src/mocks/ui-demo/`; they are not
official API DTOs, approved fixtures, or production records. No Backend or
Agent endpoint is called.

The UI does not create persisted business records, send email, execute Agents,
approve or reject documents, change project state, issue invoices, confirm
payments, or calculate authoritative financial values. Inputs and confirmations
are local presentation-only interactions.

## Shared layout and behavior

- The existing AppShell, 240px Sidebar, 64px Header, seven navigation entries,
  React Router, Tailwind v4 tokens, and responsive navigation code are retained.
- Main content uses a 12-column desktop grid. The Evidence panel is 380px,
  closed by default, and opened from the Header.
- Opening Evidence moves focus to its heading. Escape or its close button closes
  the panel and returns focus to the Header trigger.
- Every feature page shows a UI MOCK notice. Synthetic values and statuses are
  explicitly labeled; empty, loading, error, blocked, and human-review states
  are presentation examples.
- `ConfirmDialog` remains the shared confirmation control. Confirming an
  approval, rejection, or retry preview never changes business state.

## Screens

| Screen | Implemented UI | Not implemented |
|---|---|---|
| Dashboard | Synthetic portfolio carousel, KPI cards, status distribution, project status filter and table, approval queue preview, Agent status preview, project/approval navigation | Live metrics, authoritative money totals, server filtering, Agent execution |
| AI Inbox | Synthetic inquiry list, search and status filter, registration form preview, message original, requirement summary and missing items, editable local draft, Agent status, project navigation | Inquiry registration, actual Agent analysis, persisted draft, email send |
| Projects | Search and status filters, project table, detail route with requirements, production plan, customer response, contract/payment placeholders, timeline, links to related screens | Project persistence, approved status transitions, contract or payment records |
| Estimates | List and detail routes, project/version selection, local line add/remove/edit, fixed display-only amount, version comparison, blocked calculation and validation areas | Rate-card lookup, authoritative calculation, validation, version persistence, approval |
| Approvals | Type/state filters, review screen, document version/hash placeholders, validation blockers, evidence placeholder, reason input, approve/reject confirmation previews, conflict example | Permission checks, document hash verification, actual approval/rejection or audit record |
| Invoices | List, draft display, fixed synthetic contract/payment labels, payment ledger preview, persistent DRAFT/UI MOCK watermark | Invoice issuance, PDF/print, payment confirmation, balance calculation, tax documents |
| Agent Logs | Status filter, synthetic execution list, detail timeline, error example, artifact placeholder, retry confirmation preview | Agent execution, retry request, run ID, actual logs or artifacts |
| Evidence panel | On-demand panel, local search over synthetic entries, source card, loading/empty/error UI states, unavailable-source message | RAG/retrieval, source verification, citations, original links |

## Synthetic ViewModel structure

- `src/mocks/ui-demo/types.ts` contains UI-only shapes, separate from API
  contracts.
- `src/mocks/ui-demo/demoData.ts` provides static scenarios for the pages.
- Financial values are fixed display strings or explicitly marked uncalculated;
  edited quantities are not used to recalculate totals.
- Evidence entries contain no invented external URL or source citation.
- Internal scenario keys are for rendering and local navigation only; they are
  not production project, approval, payment, document, or Agent identifiers.

## Dashboard Portfolio Showcase (STEP 16-4-UI)

- The Showcase appears between the Dashboard introduction and its existing KPI
  cards, with the existing UI MOCK notice between the Showcase and KPI cards.
  Only its placement changes on Dashboard; the five portfolio entries are
  synthetic examples: brand promotion, product promotion, public campaign,
  cultural event, and interview documentary. They are not actual customer work.
- Cards use a 16:9 CSS-gradient placeholder because no approved thumbnail or
  video assets were supplied. The play icon is decorative; no video is loaded
  or autoplayed.
- Four cards link to existing synthetic project detail routes only when their
  `projectKey` resolves in the existing demo project list. The cultural-event
  example has no project-detail link.
- The carousel scrolls right-to-left at 30px/s with a 16px gap, wraps through a
  duplicated visual group, and hides that duplicate group from assistive
  technology. Previous/next and play/pause controls are available. Hover and
  keyboard focus pause automatic motion; horizontal touch scrolling is enabled.
- `prefers-reduced-motion` disables automatic motion. The animation frame and
  `ResizeObserver` are cleaned up when their effects are stopped or the
  component unmounts.
- No API, Backend, Agent, or external media request was added.

## STEP 16-4-UI-02 — PC MVP validation scope

- The formal acceptance viewport is Desktop 1440×900. Tablet/Mobile-specific
  design and validation are OUT_OF_SCOPE for this step.
- Existing responsive CSS and the mobile navigation drawer are preserved.
  Earlier Tablet/Mobile checks remain historical reference results only.

## Integration boundary

The approved API Contract, Backend OpenAPI version, Communication Agent Mock,
and mapping documents were not accessible during STEP 16. Contract-dependent
integration remains blocked; see [`api-mapping.md`](./api-mapping.md) and
[`integration-review.md`](./integration-review.md). The generic HTTP transport
from STEP 16 is retained but is not used by these screens.
