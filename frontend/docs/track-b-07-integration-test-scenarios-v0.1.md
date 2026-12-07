# TRACK B-07 — Integration Test Scenarios v0.1

- Status: TEST DESIGN ONLY
- Execution: 0 executed; all 30 scenarios are `NOT_TESTED`
- Environment: no Backend or Agent request was made for this document
- Contract basis: candidate Backend v0.13 and Agent Mock/Contract v0.2; approval remains outstanding
- Related: [runtime validation](./track-b-03-runtime-validation-design-v0.1.md), [screen mapping](./track-b-06-screen-api-integration-design-v0.1.md), [readiness report](./track-b-08-design-readiness-report-v0.1.md)

## Execution policy

These are proposed acceptance scenarios, not a claim that the API or UI
currently supports them. Do not execute write operations or G01/G03 POST.
Any scenario that depends on an unapproved endpoint, credential, synthetic
fixture, or business rule must remain blocked until an owner supplies and
approves the source. `NOT_TESTED` means no execution result exists; it is not
PASS. Test evidence is currently `None`.

| Test ID | Test name / category / priority | Screen / API ID | Preconditions / input | Procedure | Expected result / acceptance criteria | Actual result / execution status | Design status / evidence / owner / source / notes |
|---|---|---|---|---|---|---|---|
| INT-01 | Health response / success / P1 | Global / B41 | Approved base URL and health contract | Call the read-only health endpoint | Response status/body match approved schema; do not infer service readiness from a TCP port | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 / Candidate only |
| INT-02 | Dashboard summary / success / P0 | Dashboard / B40 | Authorized read scope; `mode=demo` | Load dashboard summary | Valid envelope and DTO; metrics displayed as server values; UI MOCK Showcase remains explicitly synthetic | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-03 | Project list and pagination / success / P0 | Projects / B03 | Approved cursor/limit rules and fixture | Request first page, then next cursor | No duplicates or omissions across pages; preserve server order; stop only on valid null cursor | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-04 | Project detail / success / P0 | Project detail / B04 | Approved synthetic `project_id` | Open detail with the approved ID | Project and nullable contract fields validate; UI route key is not sent as ID unless mapped | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-05 | Project email list / success / P1 | Inbox / B06 | Project ID and approved email fixture | Load email page | Email DTOs validate and are related to the requested project; content remains untrusted text | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-06 | Estimate list pagination / success / P1 | Estimates / B16 | Approved project ID and cursor fixture | Load successive estimate pages | Items and cursor validate; no client-side total calculation | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-07 | Estimate detail / success / P1 | Estimate detail / B17 | Approved estimate ID | Load detail | Version/hash/status validate; displayed total equals the server field without recomputation | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-08 | Approval list filter / success / P1 | Approvals / B21 | Approved status/filter fixture | Request pending approvals and follow cursor | Filter and page behavior match approved contract; no decision action occurs | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-09 | Invoice list/detail / success / P1 | Invoices / B31, B32 | Approved invoice fixture | Load list, then selected invoice | Contract/payment snapshot fields validate; no invoice issuance or payment confirmation occurs | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-10 | Required envelope fields / schema / P0 | All reads / DTO validation | Success body missing required `data`, `meta`, or `request_id` | Feed a controlled malformed response to validator | Reject as protocol error; do not create default envelope or show success | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / S03 candidate |
| INT-11 | Required DTO field missing / schema / P0 | Project detail / B04 | DTO missing a required field such as `revision` | Validate response | Reject response with field-safe diagnostic; keep API DTO invalid and do not map it | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / S03 candidate |
| INT-12 | Enum compatibility / schema / P1 | Project/Approval / B03, B21 | Unknown status value | Validate response | Unknown enum is surfaced as incompatible data; no guessed label/default status | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 candidate |
| INT-13 | Nullable and numeric boundaries / schema / P1 | Project/Finance / B04, B40, B32 | Valid null requirement; invalid fractional or unsafe KRW integer | Validate both response variants | Required-nullable fields are accepted only as specified; invalid numeric values rejected, no rounding | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / S03 candidate |
| INT-14 | Invalid JSON success / protocol / P0 | Any read / transport | HTTP success with malformed JSON | Pass response through transport/validator | `invalid_response` is surfaced; no stale mock success or silent empty object | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / `httpTransport.ts` + S03 |
| INT-15 | Invalid error envelope / protocol / P1 | Any read / error mapper | Non-success status with malformed error body | Parse and map response | Preserve HTTP status; show safe generic error; do not treat as success or expose raw body | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / S03 candidate |
| INT-16 | Missing authentication / authorization / P0 | Protected read / B03 or B40 | No credential in an approved test environment | Make read request | Contract-defined denial shown as blocked; no secret is requested in UI and no retry loop starts | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Backend+Frontend / S03; credential method unapproved |
| INT-17 | Insufficient permission / authorization / P1 | Protected operation / API TBD | Test identity lacks the approved scope | Attempt only an approved safe read | Denial follows approved status/error contract; do not assume candidate GET supports 403 | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Backend+Frontend / S03; exact endpoint TBD |
| INT-18 | Missing project / not found / P1 | Project detail / B04 | Well-formed but nonexistent synthetic ID | Request project detail | Approved not-found error is rendered; no fabricated project or mock fallback | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 candidate |
| INT-19 | Revision conflict / conflict / P0 | Detail or approved write boundary / API TBD | Stale project/document revision | Trigger a safe conflict fixture | Conflict stops state change and asks for human review; no automatic replay | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Backend+Frontend / S03; write not executed |
| INT-20 | Request validation failure / validation / P1 | Approved request boundary / API TBD | Invalid field or unsupported enum | Submit only after endpoint approval; otherwise validator-only fixture | Invalid input rejected with approved field mapping; no success-shaped fallback | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Backend / S03 |
| INT-21 | Request timeout / resilience / P1 | Any read / transport | Controlled slow read endpoint | Wait for configured timeout | Timeout is distinct from HTTP failure; stale completion is ignored; no write replay | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / `httpTransport.ts` |
| INT-22 | Abort on navigation / lifecycle / P1 | Project detail / B04 | Request is pending during route change | Navigate away and observe request state | Abort is classified separately; no stale page update or error toast | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / `httpTransport.ts` |
| INT-23 | Network outage, no mock fallback / resilience / P0 | Dashboard/Inbox / B40, B06 | Explicit live mode; service unreachable | Load live data with network disabled | Show unavailable state and preserve live-mode identity; never substitute `demoData.ts` | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / S03 + UI mock boundary |
| INT-24 | Explicit UI MOCK mode / offline demo / P0 | All demo screens / no API | User explicitly selects presentation mode | Open existing demo route | Synthetic content remains labeled UI MOCK; no API request or claim of live AI execution | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend / STEP 17 UI docs |
| INT-25 | Agent accepted is not completed / Agent lifecycle / P0 | Inbox / G01 then G02 | Approved Agent contract and isolated test fixture; no POST in this task | In future authorized test, inspect accepted response and later status | HTTP 202 is shown as queued/accepted only; no completed/success claim before terminal status | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Agent+Frontend / S05-S06; G01 POST prohibited here |
| INT-26 | Agent polling termination / polling / P1 | Agent log / G02 | Approved run ID, terminal states, poll/backoff rules | Poll a controlled run through terminal state or limit | No overlapping polls; stop at approved terminal/limit; abort on navigation | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Agent+Frontend / S05-S06; polling policy missing |
| INT-27 | Agent retry guard / retry / P0 | Agent log / G03 | Approved failure case, permission, revision, idempotency policy | Review retry preview; do not send POST in this task | Retry requires human action and approved preconditions; duplicate/ambiguous result is not replayed | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Agent+Frontend / S05-S06; G03 POST prohibited here |
| INT-28 | Approval version/hash conflict / human control / P0 | Approval review / B21; decision API TBD | Approval references old version/hash | Display stale approval scenario | Stale approval cannot be reused; internal approval remains separate from customer acceptance | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Backend+Frontend / S03; decision write not executed |
| INT-29 | Payment duplicate and balance authority / finance / P0 | Invoice / B31, B32 | Duplicate payment fixture and confirmed/unconfirmed states | Compare Backend response to UI display | Only confirmed payment affects server balance; duplicate is not counted twice; Frontend never recalculates | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Backend+Frontend / S03; no DB/payment operation |
| INT-30 | Untrusted evidence and external-action guard / safety / P0 | Inbox/Evidence/Agent / B06, G02; evidence API TBD | Synthetic message/document contains instruction-like text | Render and inspect action controls | Treat content as data, not system instruction; no unauthorized tool, approval, email, or external action | NOT_RUN / NOT_TESTED | REVIEW_REQUIRED / None / Frontend+Agent / S05-S06 + project policy; no live source |

## Summary

| Measure | Result |
|---|---|
| Scenarios specified | 30 (`INT-01` through `INT-30`) |
| Executed | 0 |
| PASS / FAIL | 0 / 0 |
| Execution status | All `NOT_TESTED` |
| Evidence captured | None |
| Blocking condition | Official Contract, auth guidance, test environment, and approvals are outstanding |
