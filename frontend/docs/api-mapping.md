# Frontend API Mapping — STEP 16

Status: BLOCKED pending access to the approved API and Mock source files.
Checked: 2026-12-02
Branch: `feature/frontend`
Reference commit: `b697233c0781fc0cd39ce1dfa3e6a828c05394a9`
User decision: source retrieval and the remaining STEP 16 instructions are
deferred as of 2026-12-02. Contract-dependent implementation remains blocked.

This file records source-access and implementation status only. It is not an
API contract and does not define or approve endpoints, request fields, response
fields, enums, or error payloads.

## Source verification

| Expected source | Version to verify | Source URL | Result | Filename, size, SHA-256, approval |
|---|---|---|---|---|
| Official API Contract folder | Current approved version | [Google Drive folder](https://drive.google.com/drive/folders/1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz) | BLOCKED: Drive requires sign-in | Unavailable; no source file retrieved |
| Communication Agent API Contract | V0.2 | [Google Docs](https://docs.google.com/document/d/1gcrw6G1V1pKhtdWBA6MAHqw-X6FYp_vR/edit) | BLOCKED: HTTP 401 | Unavailable; no source file retrieved |
| Communication Agent Mock JSON | V0.2 | [Google Drive file](https://drive.google.com/file/d/115oqLgA2441Kfr-pBgvTq9MFJxn5B3VW/view) | BLOCKED: HTTP 401 | Unavailable; no source file retrieved |
| Communication Agent Frontend Handover | V0.2 | [Google Docs](https://docs.google.com/document/d/1DLO5-Y_BimwBZSSb-BOI5tE-RvvQ1ZVe/edit) | BLOCKED: HTTP 401 | Unavailable; no source file retrieved |
| Backend OpenAPI | V0.3 provided; newer version must be checked | [Google Drive file](https://drive.google.com/file/d/1IJM7F_VtcvuYytcYm0X479fztn7vEcna/view) | BLOCKED: HTTP 401; V0.4 or newer cannot be checked | Unavailable; no source file retrieved |
| Frontend API Contract & Mapping | Version not stated in the supplied instruction | [Google Docs](https://docs.google.com/document/d/1AucuhS7rqgVIO0Wdtyicd4bcItVyddRToB7jNNvvXsw/edit) | BLOCKED: HTTP 401 | Unavailable; no source file retrieved |
| Local reference directory | N/A | `C:\workspace\P2_HOPE_REFERENCE` | BLOCKED: directory not found | No files available |

Repository search found only `.gitkeep` files under `shared/`, `fixtures/`,
`docs/`, `frontend/src/mocks/`, `frontend/src/shared/api/`, and
`frontend/src/shared/types/`. No login page or HTML error response was saved as
a contract or JSON fixture. No authentication or access-control workaround
was attempted.

## API analysis targets

The following are analysis targets named in the task, not verified API names.
Because their source documents are unavailable, no API ID, endpoint, HTTP
method, parameter, request or response field, status code, error shape, request
ID, idempotency behavior, revision field, permission, or approval rule is
asserted.

| Analysis target | Contract status | Frontend implementation status |
|---|---|---|
| Dashboard Summary | BLOCKED | NOT_IMPLEMENTED |
| Project List | BLOCKED | NOT_IMPLEMENTED |
| Project Detail | BLOCKED | NOT_IMPLEMENTED |
| Pending Approval | BLOCKED | NOT_IMPLEMENTED |
| Agent Run status | BLOCKED | NOT_IMPLEMENTED |
| Customer inquiry registration | BLOCKED | NOT_IMPLEMENTED |
| Project email listing | BLOCKED | NOT_IMPLEMENTED |
| Communication Agent execution | BLOCKED | NOT_IMPLEMENTED |
| Agent Run lookup | BLOCKED | NOT_IMPLEMENTED |
| Requirements analysis result | BLOCKED | NOT_IMPLEMENTED |
| Email reply draft | BLOCKED | NOT_IMPLEMENTED |
| Saved draft lookup | BLOCKED | NOT_IMPLEMENTED |
| Approval request lookup | BLOCKED | NOT_IMPLEMENTED |

No contract approval status can be confirmed. Do not treat any target above as
APPROVED or PROPOSED solely because it appears in the task's analysis list.

## Existing Frontend integration state

- Installed frontend libraries were verified in the local environment.
- A contract-independent HTTP transport is implemented in
  `src/shared/api/httpTransport.ts`. It accepts an explicit base URL and
  timeout, supports HTTP methods, JSON request/response bodies, AbortSignal,
  timeout, and internal network/HTTP/invalid-response errors. Request paths
  must remain on the configured origin, and redirects are not followed.
- The HTTP transport is not wired into the UI and no Backend or Agent endpoint
  is called. No domain response types, Mock adapter, or transport-selection
  configuration are present.
- The transport does not add authentication, request-ID, or idempotency
  headers; their rules require confirmation from the unavailable sources.
- The shared root `.env.example` currently uses `APP_MODE`, `BACKEND_API_URL`,
  and `AGENT_API_URL`. It was not changed. The proposed `VITE_*` variables have
  not been approved or added.
- The existing QueryClient runtime defaults are `queries.retry: 1` and
  `mutations.retry: false`. These defaults do not establish endpoint-specific
  retry rules.

## Contract-independent verification

The HTTP transport was exercised against a temporary local Node 24.21.0 HTTP stub.
The stub data was synthetic test input only and was not saved as an official
Mock fixture; no external API was called.

| Check | Result |
|---|---|
| JSON success response and POST JSON body | PASS |
| HTTP error status and plain-text error body | PASS |
| Malformed JSON success response | PASS |
| Configured timeout | PASS |
| Caller AbortSignal | PASS |
| Network failure | PASS |
| Empty HTTP 204 response | PASS |
| HEAD success and HTTP error status | PASS |
| Cross-origin request path rejected | PASS |

The installed TanStack Query client reports the configured retry defaults.
A separate local behavior probe with those defaults observed two attempts for
a failing query and one attempt for a failing mutation. API-specific retry
conditions and Agent polling remain BLOCKED pending the contract.

Frontend production build and ESLint both passed after adding the generic
transport:

- `npm --prefix .\frontend run build` — PASS
- `npm --prefix .\frontend run lint` — PASS

This does not validate any contract-dependent API behavior.

## Required to unblock implementation

Provide readable, approved copies or grant normal authorized access to:

1. Communication Agent API Contract V0.2, including its approval/status and
   exact source filename.
2. Communication Agent Mock JSON V0.2, including its source filename and
   provenance.
3. Frontend API Contract & Mapping and Communication Agent Frontend Handover.
4. Backend OpenAPI V0.3 and evidence of whether V0.4 or a newer version exists.
5. The agreed transport/environment configuration if it is not defined in
   those sources.

After retrieval, record each original file's size and SHA-256, validate JSON
parsing where applicable, and update this mapping from the source rather than
guessing missing contract details.
