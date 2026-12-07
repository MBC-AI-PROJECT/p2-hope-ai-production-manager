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

## Dashboard Portfolio Showcase checks (STEP 16-4-UI)

| Check | Result |
|---|---|
| Synthetic portfolio content and project links | PASS — five labeled synthetic examples rendered; four linked only to existing demo project routes |
| Automatic direction, speed, and loop | PASS — moved right-to-left at approximately 30px/s and wrapped through the duplicate group |
| Hover and keyboard-focus pause | PASS — automatic motion stopped while hovered/focused and resumed after leaving |
| Previous/next and play/pause controls | PASS — manual navigation worked; pause stopped motion and play resumed at approximately 30px/s |
| Reduced-motion preference | PASS — automatic motion stopped and the control reflected the reduced-motion state |
| Desktop/tablet/mobile layout | PASS — checked at 1440×900, 768×1024, and 390×844; no document-level horizontal overflow |
| Mobile horizontal scrolling | PASS — horizontal scrolling container and `pan-x` touch action are present; horizontal wheel input moved the carousel. Physical touch gesture: NOT_TESTED |
| Duplicate accessibility and video behavior | PASS — duplicated cards expose no focusable links; no video element or autoplay was present |
| Empty data and failed-thumbnail fallback | PASS — exercised with temporary browser test input, then restored; no test-only data remains |
| Existing Dashboard content | PASS — existing KPI and project/status content remained in place |
| Effect cleanup on component unmount | NOT_TESTED at runtime — cleanup is present in the animation and resize-observer effects |

## Dashboard UI MOCK notice placement

| Check | Result |
|---|---|
| Dashboard order and uniqueness | PASS — exactly one existing notice appears after Portfolio Showcase and before the KPI cards |
| Desktop/tablet/mobile spacing | PASS — 1440×900, 768×1024, and 390×844; 24px gap above and below the notice with no document-level horizontal overflow |
| Notice design and content | PASS — existing text and styling classes retained; shared DemoNotice component was not changed |
| Other FeaturePage screen | PASS — Projects still renders exactly one notice with the existing text and styling |

## STEP 16-4-UI-02 — PC final verification

Acceptance viewport: Desktop 1440×900. Tablet/Mobile-specific design and
validation are OUT_OF_SCOPE for this step. The earlier responsive checks above
are retained as historical reference; existing responsive CSS and the mobile
navigation drawer were not changed.

| Check | Result |
|---|---|
| Dashboard content order and 1440×900 overflow | PASS — Header, Portfolio Showcase, one UI MOCK notice, KPI cards, project status, approval queue, and Agent activity retain the requested order; no horizontal overflow |
| Carousel direction, loop, and controls | PASS — prior STEP 16-4-UI browser evidence retained; no carousel implementation changed for this step |
| Hover/focus pause and reduced-motion | PASS — prior STEP 16-4-UI browser evidence retained |
| Four valid project links and unlinked card | PASS — prior browser evidence retained; only existing demo project routes are linked |
| Empty data and duplicate-card accessibility | PASS — prior browser evidence retained |
| Unmount cleanup | PASS — at 1440×900, two mount/unmount cycles each showed one animation frame, one ResizeObserver, and one motion-preference listener while mounted; all were removed/cancelled after unmount |
| Dashboard re-entry | PASS — after each of two re-entries, exactly one carousel animation loop was active |
| Existing screen PC regression | PASS — reused the prior 12-route × 3-desktop-viewport checks recorded above; no shared-screen implementation changed |
| Tablet/Mobile-specific development and validation | OUT_OF_SCOPE — historical viewport results above are preserved, not treated as this step's acceptance |

## Screenshots

Screenshot storage location: the local STEP 17 test evidence folder outside
the repository. The local user and Coding Assistant session path is omitted
from this shared document.

The earlier STEP 16-4-UI desktop and mobile captures remain conversation-only.
The STEP 16-4-UI-02 PC capture was saved in the existing local test evidence
folder outside the repository as
`hope-step16-4-ui-02-dashboard-1440x900.png`. It is not an official shared
upload.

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
| Portfolio Showcase + UI MOCK — 1440×900 | `hope-step16-4-ui-02-dashboard-1440x900.png` |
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
- Native mobile touch gestures for the Portfolio Showcase: NOT_TESTED in the
  earlier reference run; mobile-specific testing is OUT_OF_SCOPE for STEP
  16-4-UI-02.
- Real API, Backend, Agent, authentication, authorization, polling, persistence,
  email, approval, financial calculation, payment, invoice, and RAG behavior:
  NOT_TESTED / BLOCKED pending approved contract sources.
- GitHub Actions: NOT_TESTED in this local UI task.

Passing these checks verifies the Frontend demonstration only. It does not mean
that any business workflow or production integration is complete.
