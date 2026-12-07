# HOPE Frontend

## Scope

React, TypeScript, and Vite frontend for the HOPE AI Production Manager.
The desktop routes open in UI MOCK mode using Frontend-only synthetic
ViewModels. The project list and detail can also read synthetic data from
the local Backend through an opt-in Vite proxy during development.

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
npm --prefix .\frontend test
```

`npm run build` runs the TypeScript project build and Vite production build.
`npm run lint` runs ESLint. `npm test` checks how the Vite development proxy
handles the current and legacy Backend read-token settings.

### Projects read-only integration

Start the approved synthetic Backend at `http://127.0.0.1:8000` using the
[Backend startup instructions](../README.md#102-db-설정과-backend-실행).
Confirm that `GET /api/v1/health` returns HTTP 200.

Open a separate PowerShell terminal in `frontend`. Enter the same read token
that is configured in the Backend. The input is masked and the token is
passed to the Vite server process.

```powershell
$readToken = Read-Host 'Backend Read token' -AsSecureString
$env:P2_ENABLE_PROJECT_READ = '1'
try {
    $env:P2_READ_TOKEN = [System.Net.NetworkCredential]::new('', $readToken).Password
    npm.cmd run dev -- --host localhost --port 5173 --strictPort
} finally {
    Remove-Item Env:P2_READ_TOKEN, Env:P2_ENABLE_PROJECT_READ -ErrorAction SilentlyContinue
    $readToken.Dispose()
}
```

Open [Projects](http://localhost:5173/projects) and choose **Backend 조회**.
The header shows **INTEGRATION DEMO** on Backend project screens. The proxy
handles only the health, project list, and project detail GET requests. Health
is unauthenticated, and the project reads use the server-side token. Keep
the token out of `VITE_*` variables, source files, logs, and screenshots.

`P2_DEMO_READ_TOKEN` still works for older setups when `P2_READ_TOKEN` is
unset. The current name takes precedence when both are set. If you change
these settings, restart both affected servers before trying again.

With the STEP 05-1 fixture, check all 10 projects and open PRJ-001
(`기업 홍보영상`). The detail should show status `inquiry`, revision `1`, and
`계약 정보 없음`. Confirm that direct navigation and refreshing show the same
record. Use UI MOCK mode for the default screen and portfolio links.

## Architecture

- `src/app/`: Nested Router and TanStack Query client configuration.
- `src/features/`: Dashboard, Inbox, Projects, Estimates, Approvals, Invoices,
  Agent Logs, and the shared Evidence panel.
- `src/shared/ui/`: AppShell, navigation, common controls, tables, demo notices,
  and state panels.
- `src/shared/api/`: HTTP transport and runtime response validation for the
  Projects read-only integration.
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

The default QueryClient permits one query retry and disables mutation retries.
Project reads use their own queries with automatic retries disabled. Business
writes, approvals, email sending, Agent execution, and financial operations
remain UI demonstrations.

## Design tokens

Tailwind CSS v4 theme tokens define the shared color palette, 4px spacing scale,
240px expanded Sidebar, 64px Header, 380px Evidence panel, and card/input/modal
radii. Existing narrower-screen behavior remains in the code, while the MVP
support and validation scope is desktop-only. The Header shows the current
screen's `UI MOCK` or `INTEGRATION DEMO` mode.

Mock screens carry a UI MOCK notice. The Projects read-only screens identify
the data as synthetic Backend data. Read
[`docs/ui-implementation.md`](./docs/ui-implementation.md) for screen scope,
[`docs/ui-test-results.md`](./docs/ui-test-results.md) for executed verification,
and [`docs/integration-review.md`](./docs/integration-review.md) for API items
that remain blocked pending approved source documents.
