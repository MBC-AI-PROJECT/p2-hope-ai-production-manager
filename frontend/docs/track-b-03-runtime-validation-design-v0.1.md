# TRACK B-03 — Runtime Validation Design v0.1

- Status: DRAFT — no validator or application code added
- Inputs: candidate Backend OpenAPI v0.13; Agent Mock/Contract v0.2; existing `httpTransport.ts`
- Related: [DTO draft](./track-b-02-dto-design-draft-v0.1.md), [adapter design](./track-b-04-api-adapter-design-draft-v0.1.md), [test scenarios](./track-b-07-integration-test-scenarios-v0.1.md)

## Validation boundary

TypeScript annotations alone do not validate JSON received over HTTP. The
adapter must treat transport output as `unknown`, validate the approved
envelope and endpoint DTO at runtime, then map only valid DTOs to UI models.
The Frontend must not repair, silently default, or coerce malformed API data
into success-shaped values.

## Proposed response pipeline

1. Check the HTTP status and transport outcome. Keep timeout, network, abort,
   HTTP, and invalid JSON distinguishable.
2. For a success response, parse JSON and validate the approved success
   envelope: `data` and `meta`, including the approved request/schema version
   fields.
3. Validate the endpoint-specific `data` shape and required/nullable fields.
4. Validate enum values, date formats, integer ranges, pagination cursors, and
   relationships that are explicitly guaranteed by the approved contract.
5. Return the validated DTO to a mapper. Do not mix conversion and validation.
6. For an error status, validate the documented failure shape when present.
   Preserve the HTTP status even when the error body itself is malformed.
7. Surface a typed error state with a safe message and request ID where
   available. Do not render raw server details or credentials.

## Validation rules proposed for approval

| Area | Rule |
|---|---|
| Envelope | Require all fields declared required in the approved schema; do not assume a missing `meta` or `request_id` |
| Nullability | Distinguish missing, `null`, and non-null values; the candidate `Requirements` fields are required-but-nullable |
| Enums | Reject unknown values into an explicit incompatible-response state; do not display a guessed label or default status |
| Numbers | Require finite safe integers for candidate KRW/count fields; do not recalculate totals or round to a display value before validation |
| Dates | Validate format and parseability, preserving the original wire value; timezone semantics must follow the approved contract |
| IDs | Validate path IDs against the approved schema; do not treat UI scenario keys as server IDs |
| Pagination | Validate `items` and nullable `next_cursor`; never silently treat an invalid cursor as end-of-list |
| Error body | Validate only for presentation/diagnostics; do not let an invalid error envelope turn a failed HTTP response into success |
| Additional fields | Use a team-approved strictness policy after the approved schema is known; do not reject/accept extra properties by assumption |
| Agent outputs | Treat all model/Agent content, retrieved email, and document text as untrusted data; validate structured output and tool permissions separately |

## Validator technology

`frontend/package.json` currently has TypeScript, React, React Router, and
TanStack Query dependencies but no dedicated runtime-schema package and no
configured unit-test script. TRACK B does not install dependencies or alter
the manifest. Select either schema generation from the approved OpenAPI
contract or an approved runtime validator in a follow-up decision; avoid
duplicating a large set of hand-maintained schemas without an ownership plan.

## Failure behavior

- Invalid success JSON/DTO: show a protocol/compatibility error and keep the
  last safe UI state only if the page explicitly supports stale data; label it
  stale. Do not fall back to UI MOCK.
- Invalid failure DTO: show a generic safe error, retain HTTP status, and
  omit raw payload details from the UI.
- Unknown schema version: stop mapping and require compatibility review.
- Aborted request: do not show as a server failure and do not retry after
  navigation/unmount.
- Validation failure on a write: do not submit or retry; require correction
  or human review.

## Verification mapping

Runtime validation is covered by INT-10 through INT-15 and INT-20 in the
scenario document. They are design cases only and all remain `NOT_TESTED`.
The validator library, schema version policy, error-code mapping, and
validation evidence are not yet approved.
