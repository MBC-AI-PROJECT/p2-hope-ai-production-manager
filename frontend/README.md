# HOPE Frontend

## Scope

React, TypeScript, and Vite frontend for the HOPE AI Production Manager.
The implemented routes provide a Desktop UI demonstration backed by
Frontend-only synthetic ViewModels. They do not connect to Backend or Agent
APIs and do not perform business mutations.

## MVP layout scope

The MVP frontend is a desktop-focused business management web service. The
target viewport is 1440 × 900px, with 1280px as a proposed minimum width and
1920 × 1080px as an additional desktop check. Confirm the proposed minimum
width with the team before treating it as a final product requirement.

Desktop validation covers 1280 × 720px, 1440 × 900px, and 1920 × 1080px.
Tablet- and mobile-specific design work and formal support testing are outside
the MVP scope. Existing responsive styles and the mobile navigation drawer are
preserved, but do not imply formal tablet or mobile support.

The desktop layout uses a 240px Sidebar, 64px Header, 12-column main content
grid, and a 380px Evidence panel area. Keyboard accessibility remains a goal,
with WCAG 2.2 AA as the target.

The shared Evidence panel is closed by default and can be opened from the
Header. Escape closes it and focus returns to its trigger. Search and results
are local synthetic previews only; evidence retrieval and source links are not
implemented.

## Development

Run commands from the repository root with the frontend path specified:

```powershell
npm --prefix .\frontend run dev
npm --prefix .\frontend run build
npm --prefix .\frontend run lint
```

`npm run build` runs the TypeScript project build and Vite production build.
`npm run lint` runs ESLint. There is no automated unit-test script configured
yet.

## Architecture

- `src/app/`: Nested Router and TanStack Query client configuration.
- `src/features/`: Dashboard, Inbox, Projects, Estimates, Approvals, Invoices,
  Agent Logs, and the shared Evidence panel.
- `src/shared/ui/`: AppShell, navigation, common controls, tables, demo notices,
  and state panels.
- `src/shared/api/`, `src/shared/types/`, `src/shared/lib/`: Shared integration
  areas. The generic HTTP transport is not connected to these demo screens.
- `src/styles/`: Tailwind CSS v4 import and design tokens.
- `src/mocks/ui-demo/`: Synthetic UI-only ViewModels, not official API DTOs or
  Communication Agent fixtures.
- `docs/`: UI implementation, test evidence, and contract integration status.
- `tests/`: Frontend test location.

The AppShell keeps the Sidebar and Header around nested routes:
`/dashboard`, `/inbox`, `/projects`, `/estimates`, `/approvals`, `/invoices`,
and `/agent-log`. Project, estimate, approval, invoice, and Agent Log detail
routes are nested under their respective sections. `/` redirects to
`/dashboard`. Evidence is a shared panel and is not a Sidebar route.

The QueryClient permits one query retry and disables mutation retries.
No API requests, persisted writes, email sends, approvals, Agent executions,
payments, invoice issuance, or authoritative financial calculations are
implemented.

## Design tokens

Tailwind CSS v4 theme tokens define the shared color palette, 4px spacing scale,
240px expanded Sidebar, 64px Header, 380px Evidence panel, and card/input/modal
radii. Existing narrower-screen behavior remains in the code, while the MVP
support and validation scope is desktop-only. The Header labels the current
environment as `UI MOCK`.

Every business screen carries a UI MOCK notice. Statuses, counts, messages,
financial labels, and evidence are synthetic display examples and must not be
treated as live Agent execution or business data. Read
[`docs/ui-implementation.md`](./docs/ui-implementation.md) for screen scope,
[`docs/ui-test-results.md`](./docs/ui-test-results.md) for executed verification,
and [`docs/integration-review.md`](./docs/integration-review.md) for API items
that remain blocked pending approved source documents.
