# TRACK B-05 — Auth, Error, and State Design v0.1

- Status: DRAFT — security policy and contract approvals are outstanding
- Evidence: STEP 16-4-A v0.2, current Vite/transport code, candidate Backend OpenAPI v0.13, Agent review materials v0.2
- Related: [API adapter](./track-b-04-api-adapter-design-draft-v0.1.md), [screen mapping](./track-b-06-screen-api-integration-design-v0.1.md), [tests](./track-b-07-integration-test-scenarios-v0.1.md)

## Authentication and proxy

The candidate Backend OpenAPI declares `DemoReadToken` for several read
operations and `DemoWriteToken` for writes. This is not an approved
credential-delivery policy. The existing `httpTransport.ts` does not add
Authorization; `vite.config.ts` has no proxy; and browser-side code must not
contain a real token.

Do not add `VITE_*_TOKEN`, hardcode credentials, inspect a local `.env`, or
write secrets to logs/docs. Before live integration, the team must choose an
approved access boundary, for example a server-side/BFF proxy that injects a
least-privilege credential, or an explicitly approved browser-safe demo
authorization design. A Vite development proxy alone is not a production
security boundary. Origin, CORS, token rotation, user permissions, and
environment separation require an approved guide.

## Error classification and UX

| Failure | Proposed handling | Retry / fallback |
|---|---|---|
| 401 / missing or invalid credential | Show access-required state; preserve no sensitive body | No automatic retry; no Mock fallback |
| 403 / permission denied | Explain action is unavailable; keep human decision boundary | No retry; endpoint support/status must match approved contract |
| 404 / entity absent | Show not-found state and safe navigation back | No retry |
| 409 / revision or state conflict | Mark stale/conflict, reload only through an approved read, ask human to review | Never replay a write automatically |
| 422 / invalid request | Show field-level messages only when mapped from approved safe error details | Correct input; no automatic retry |
| 5xx / service unavailable | Show service error with request ID if available | Retry only if endpoint policy explicitly allows |
| Network / timeout | Distinguish unavailable from business failure | No write retry unless approved idempotency semantics permit |
| Invalid JSON / DTO | Show protocol/compatibility error; retain HTTP status | Stop mapping; no silent defaults |
| Abort / navigation | Cancel pending work and suppress stale completion | No error toast, no retry |

Do not expose raw stack traces, raw response bodies, token material, or
untrusted email/document text as trusted system instructions. A Backend
candidate failure has an `error` and `request_id`; exact user-facing messages
and logging/redaction rules still require approval.

## Screen state model

Each screen should represent `idle`, `loading`, `loaded`, `empty`, `error`,
`blocked`, and (where appropriate) `stale` or `human_review_required` as
distinct states. A zero-item successful response is not a network error.
Unavailable authentication or unapproved functionality is `blocked`, not a
faux empty result. Any retained stale value must be labeled with its age and
must not be presented as current.

The existing UI MOCK notice remains visible for the presentation dataset.
Selecting an API mode must be explicit, and the UI must not switch modes after
a failed request.

## Agent polling and retry

G02 polling is only appropriate after an approved flow provides a trustworthy
run ID. Candidate/mock content does not establish a fixed interval, timeout,
backoff, or terminal-state contract. Until the Agent contract and owner agree:

- do not start a poll loop or call G01/G03;
- if later approved, allow at most one in-flight poll per run, honor abort on
  navigation, and stop on approved terminal states or an approved time limit;
- use server retry hints only if the approved contract defines them;
- do not automatically replay G01/G03 POST after timeout; require the
  approved idempotency policy and surface ambiguous outcomes for human review;
- keep retry as a human-confirmed action with the existing UI preview only
  until the business operation is explicitly approved.

## Human authority and financial safety

Frontend states may display approval or payment status returned by an approved
Backend endpoint but may not approve documents, confirm customer acceptance,
confirm payment, issue invoices, or calculate balances. A changed document
version/content hash invalidates any prior approval as defined by the
approved Backend contract. Silence or conditional acceptance is not approval.
