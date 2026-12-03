# STEP 17 — UI verification results

## Environment

- Branch: `feature/frontend`
- Reference HEAD before work: `b697233c0781fc0cd39ce1dfa3e6a828c05394a9`
- UI scope: Desktop Only MVP
- Browser used for responsive checks: integrated Playwright browser
- Screenshot capture: local headless Chrome 158.0.8127.38
- API, Backend and Agent integration: not attempted

## Automated commands

| Command | Result |
|---|---|
| `npm --prefix .\frontend run build` | PASS — TypeScript project build and Vite production build completed after the final local-state changes |
| `npm --prefix .\frontend run lint` | PASS — ESLint completed after the final local-state changes |
| `git diff --check` | PASS — no whitespace errors after the final documentation update |

No unit-test command is configured in `frontend/package.json`.

## Browser checks

The following 12 routes were opened directly at each of 1280×720, 1440×900,
and 1920×1080 (36 route/viewport checks):

- `/dashboard`
- `/inbox`
- `/projects`
- `/projects/demo-project-a`
- `/estimates`
- `/estimates/estimate-sample-a`
- `/approvals`
- `/approvals/review`
- `/invoices`
- `/invoices/draft`
- `/agent-log`
- `/agent-log/details`

Result: PASS. Each route rendered its page heading and UI MOCK notice. No
horizontal document overflow was observed at any tested viewport. A direct
root visit redirected to `/dashboard`. Header, Sidebar, and the seven
navigation destinations rendered at the supported Desktop widths.

Evidence panel checks at 1280×720: PASS. The panel opened on demand at 380px,
the main content retained 645px, and the document did not overflow
horizontally.

## Interaction checks

| Check | Result |
|---|---|
| Dashboard status filter | PASS — selected filter reduced the demo table to one row |
| Projects status filter and project detail navigation | PASS |
| Browser Back from project detail | PASS |
| Inquiry registration form | PASS — local preview notice only; no record created |
| Reply draft editing | PASS — local edit persisted while switching the inbox status filter; email send remains disabled |
| Estimate item add/edit and version navigation | PASS — local estimate A edits remained isolated from estimate B and were retained when returning to A; fixed amount display remains separate from edited inputs |
| Approval confirmation dialog | PASS — Escape closes and focus returns to the trigger |
| Agent status filter and retry confirmation | PASS — confirmation is local only; no Agent request |
| Evidence local search | PASS — unmatched search shows the empty state |
| Evidence loading and error previews | PASS — no network request was issued |
| Evidence open/close accessibility | PASS — focus moves to the heading, Escape/close returns it to the trigger |
| Invoice print/export | PASS — disabled; DRAFT/UI MOCK watermark is visible |
| External API requests during Evidence preview | PASS — none observed |
| Browser console/page errors during final 36 route/viewport sweep | PASS — none observed |

## Screenshots

Screenshot storage location: the local STEP 17 test evidence folder outside
the repository. The local user and Coding Assistant session path is omitted
from this shared document.

Official shared location: NOT_REGISTERED — no verified shared location is
recorded.

| Screen / viewport | Screenshot |
|---|---|
| Existing desktop capture — 1280×720 | `hope_frontend_desktop_1280x720.png` |
| Existing desktop capture — 1440 | `hope_frontend_desktop_1440.png` |
| Existing desktop capture — 1440×900 | `hope_frontend_desktop_1440x900.png` |
| Existing desktop capture — 1920×1080 | `hope_frontend_desktop_1920x1080.png` |
| Existing mobile capture — 390 | `hope_frontend_mobile_390.png` |
| Existing tablet capture — 1100 | `hope_frontend_tablet_1100.png` |
| Dashboard — 1280×720 | `hope-step17-dashboard-1280x720.png` |
| Dashboard — 1440×900 | `hope-step17-dashboard-1440x900.png` |
| Dashboard — 1920×1080 | `hope-step17-dashboard-1920x1080.png` |
| Dashboard Chrome — 1440×900 | `hope-step17-dashboard-chrome-1440x900.png` |
| AI Inbox — 1440×900 | `hope-step17-inbox-1440x900.png` |
| Project Detail — 1440×900 | `hope-step17-project-detail-1440x900.png` |
| Estimate Detail — 1440×900 | `hope-step17-estimate-detail-1440x900.png` |
| Approval Review — 1440×900 | `hope-step17-approval-review-1440x900.png` |
| Invoice Draft — 1440×900 | `hope-step17-invoice-draft-1440x900.png` |
| Agent Run Detail — 1440×900 | `hope-step17-agent-run-1440x900.png` |
| Evidence panel open — 1440×900 | `hope-step17-evidence-panel-1440x900.png` |

## Not tested / limitations

- Full WCAG 2.2 AA audit, assistive-technology testing, and formal keyboard
  coverage of every control: NOT_TESTED.
- Tablet- and Mobile-specific support: out of scope for the Desktop-only MVP;
  no support claim is made.
- Real API, Backend, Agent, authentication, authorization, polling, persistence,
  email, approval, financial calculation, payment, invoice, and RAG behavior:
  NOT_TESTED / BLOCKED pending approved contract sources.
- GitHub Actions: NOT_TESTED in this local UI task.

Passing these checks verifies the Frontend demonstration only. It does not mean
that any business workflow or production integration is complete.
