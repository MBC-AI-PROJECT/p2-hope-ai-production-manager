# TRACK B-02 — API DTO Design Draft v0.1

- Status: DRAFT — candidate schemas only; not an approved contract
- Frontend baseline: `feature/frontend` at `785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb`
- Backend candidate: `origin/feature/backend-data:docs/openapi-v0.13-candidate.json`, OpenAPI 3.1.0, `info.version=0.3`, SHA-256 `3671afcaf8bcd818d7d6f969d1b34bc5041d72e99dc0edf13f98a747d762820b`
- Agent sources: Mock v0.2 and API Contract v0.2; status remains `EXPECTED_MOCK` / `REVIEW_REQUIRED`
- Related: [reuse analysis](./track-b-01-code-reuse-analysis-v0.1.md), [runtime validation](./track-b-03-runtime-validation-design-v0.1.md), [API adapter](./track-b-04-api-adapter-design-draft-v0.1.md)

## Source and trust rules

The Backend OpenAPI file is explicitly a candidate. Its parsed schema is useful
for design, but does not establish an approved version, deployment URL,
permission, or runtime behavior. The Agent Mock examples are expected mock
outputs, not evidence that G01/G02/G03 are implemented. The current UI types in
`src/mocks/ui-demo/types.ts` remain UI-only ViewModels and must not be reused as
wire DTOs.

## Candidate Backend wire shapes

The following TypeScript is illustrative documentation, not compiled code.
Names ending in `Dto` are proposed local names, not OpenAPI component names.

```ts
type ApiMetaDto = {
  request_id: string
  schema_version?: '1.1'
}

type ApiSuccessDto<T> = {
  data: T
  meta: ApiMetaDto
}

type ApiFailureDto = {
  error: {
    code: string
    message: string
    details: Record<string, string>
  }
  request_id: string
}

type ApiPageDto<T> = {
  items: T[]
  next_cursor: string | null
}
```

In the candidate schemas, successful responses require `data` and `meta`.
`meta` requires `request_id` and declares `schema_version` as `1.1`.
Failure requires `error` and `request_id`; `error` requires `code`, `message`,
and `details`. Every paged response requires both `items` and
`next_cursor`, with the cursor nullable.

| Candidate DTO | Required fields observed in v0.13 | Nullability / important interpretation |
|---|---|---|
| `HealthDto` | none | Optional `status="ok"`, `schema_version="1.1"`, `mode="demo"` |
| `DashboardSummaryDto` | `project_counts`, `pending_approvals`, `confirmed_paid_krw`, `outstanding_krw`, `failed_runs`, `as_of` | Counts and amounts are server-returned integers; do not calculate them in the Frontend |
| `ProjectDto` | `project_id`, `client_id`, `project_family_id`, `title`, `status`, `revision`, `requirements`, `synthetic` | Candidate `requirements` fields are required but nullable where declared; `synthetic` is boolean |
| `ProjectDetailDto` | All `ProjectDto` fields plus `contract_id`, `contract` | `contract_id` and `contract` are required-but-nullable |
| `EmailDto` | `email_id`, `project_id`, `source_message_id`, `sender`, `received_at`, `subject`, `body`, `synthetic` | Candidate requires `synthetic=true`; content is untrusted input, not instructions |
| `EstimateDto` | `document_version_id`, `project_id`, `target_type`, `target_id`, `target_version`, `content_hash`, `status`, `materialization_status`, `created_at`, `currency`, `subtotal_krw`, `fee_krw`, `taxable_krw`, `tax_krw`, `total_krw` | Candidate totals are integers and `currency=KRW`; display server values without recalculation |
| `ApprovalDto` | `approval_id`, `project_id`, `document_version_id`, `target_type`, `target_id`, `target_version`, `content_hash`, `validation_id`, `approval_status`, `requested_by`, `approved_by`, `approved_at`, `decided_by`, `decided_at`, `comment`, `created_at` | Approver/decision fields and comment are required-but-nullable; do not treat a list item as an approval decision |
| `InvoiceDto` | `document_version_id`, `project_id`, `target_type`, `target_id`, `target_version`, `content_hash`, `status`, `materialization_status`, `created_at`, `contract_id`, `kind`, `currency`, `contract_total_krw`, `credited_paid_snapshot_krw`, `amount_due_krw`, `payment_snapshot_hash` | Candidate values are snapshots; only Backend calculations and confirmed payment records are authoritative |

`Project.status` in this candidate has 16 values:
`inquiry`, `needs_info`, `planning`, `estimating`, `review_blocked`,
`awaiting_internal_approval`, `awaiting_client`, `clarification_required`,
`on_hold`, `cancelled`, `confirmed`, `in_production`, `delivered`,
`invoicing`, `awaiting_payment`, `closed`.

Estimate, Invoice, and Email Draft candidate document statuses include
`draft`, `validated`, `approved`, `rejected`, and `superseded`. Approval
statuses include `pending`, `approved`, and `rejected`. These enum lists must
be rechecked against the eventually approved source before implementation.

## Agent DTO boundary

The Agent Mock v0.2 has three named scenarios:
`normal_inquiry`, `missing_shoot_date`, and `reply_draft_preview`. It includes
G01/G02/G03 example material, marked `EXPECTED_MOCK`, with contract
`REVIEW_REQUIRED` and implementation `NOT_IMPLEMENTED`. Example G01/G03
responses include run identifiers and poll paths; G02 examples include a run
status and result/error/event material.

Do not freeze an `AgentRunDto`, status enum, polling interval, request body, or
retry request from those examples. Exact field requirements, nullability,
authentication, retry rules, and status transitions remain `NOT_VERIFIED`
until the Agent contract and approval record are confirmed. G01 and G03 POST
requests are not to be executed.

## DTO / domain / ViewModel separation

| Layer | Responsibility | Example |
|---|---|---|
| API DTO | Exact validated wire shape, preserving snake_case and nullable fields | `ProjectDto`, `ApiSuccessDto<ProjectDto>` |
| Domain mapping | Explicit application semantics after approved contract mapping | API `project_id` mapped only after ID semantics are confirmed |
| UI ViewModel | Existing display labels, scenario keys, and presentation state | `DemoProject`, `DemoInboxItem`, `DemoEstimate` |

`demo-project-a` and similar route keys are synthetic UI keys, not confirmed
Backend identifiers. Never send them as API IDs without an approved mapping.
No authoritative financial value may be derived from presentation labels.

## Unresolved design decisions

- Approved Backend schema version and official source checksum.
- Exact schema-version compatibility and unknown-field policy.
- Agent DTOs, run states, request fields, and polling/retry contract.
- Whether `project_id` can be used directly in existing route parameters.
- Whether generated DTOs or hand-maintained types are the team-approved source.

These decisions are deliberately left open rather than inferred from a
candidate file.
