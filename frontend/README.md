# HOPE Frontend

## Scope

React, TypeScript, and Vite frontend for the HOPE AI Production Manager.
The current UI uses placeholders and does not connect to Backend or Agent APIs.

## Development

Run commands from the repository root with the frontend path specified:

```powershell
npm --prefix .\frontend run dev
npm --prefix .\frontend run build
npm --prefix .\frontend run lint
```

## Architecture

- `src/app/`: Nested Router and TanStack Query client configuration.
- `src/features/`: Feature pages and future feature modules.
- `src/shared/ui/`: AppShell, navigation, common controls, tables, and state panels.
- `src/shared/api/`, `src/shared/types/`, `src/shared/lib/`: Shared integration areas.
- `src/styles/`: Tailwind CSS v4 import and design tokens.
- `src/mocks/`: Reserved for approved synthetic fixtures.
- `tests/`: Frontend test location.

The AppShell keeps the Sidebar and Header around nested routes:
`/dashboard`, `/inbox`, `/projects`, `/estimates`, `/approvals`, `/invoices`,
and `/agent-log`. `/` redirects to `/dashboard`. Evidence is a shared panel
extension area and is not a Sidebar route.

The QueryClient permits one query retry and disables mutation retries.
No API requests or business mutations are implemented.

## Design tokens

Tailwind CSS v4 theme tokens define the shared color palette, 4px spacing scale,
240px expanded Sidebar, 64px Header, 380px Evidence panel, and card/input/modal
radii. At tablet widths the Sidebar collapses; below 1024px it uses a modal
navigation drawer. The Header labels the current environment as `UI MOCK`.

The Dashboard includes a clearly labeled UI component preview. Example status
labels and state panels are not live Agent execution or business data.
