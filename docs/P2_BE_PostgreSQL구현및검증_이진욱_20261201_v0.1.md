# P2 BE-02 PostgreSQL 구현 및 검증 v0.1

HOPE · 이진욱 · 2026-12-01 · STEP 03-7 및 03-8

기준 문서 본문을 확인했다. 내부 스키마와 테스트 값은 팀 검토용이다. [DB Architecture & ERD](https://docs.google.com/document/d/1na3mzpSTm5Qhoqk7uLtknshgXKs8r3tf/edit) · [MASTER PLAN v0.3](https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit)

## 구현 구조

- `backend/db/models.py`의 SQLAlchemy Core 테이블 모델 27개를 `0001_be02`의 동결 SQL에 반영했다. Alembic 추적 테이블과 `contract_balance` 뷰가 추가된다. DB에 적용된 실측 수는 아직 없다.
- PostgreSQL 금액은 BIGINT KRW, 기록 시각은 TIMESTAMPTZ, 구조화 필드는 JSONB다. 연결은 로컬 PostgreSQL의 P2 개발·테스트 DB 이름을 제한하고 실제 연결에서 DB·사용자·UTF8·UTC를 확인한다.
- 문서와 자식 행은 문서 행을 잠가 조립 완료를 검증한다. ready 문서와 견적 항목·근거는 고정한다. 검증·승인은 문서 키 및 해시와 일치해야 한다. RATE 버전은 추가 방식으로 관리하며 항목은 복합 FK와 견적일·스냅샷 단가 검사에 의존한다.
- 지급과 배분은 계약 행에서 잠금을 획득한다. 계약 행의 값이 같은 UPDATE를 사용해 반복 읽기 격리 수준에서 오래된 스냅샷의 후속 쓰기도 직렬화 오류로 차단한다. 배분은 계약 잔액 계산에서 제외한다. 인보이스는 생성 시점의 확정 지급 총액을 검사하고 고정된 최종 청구 논리 ID를 사용한다.
- 권한 주체 원장, 멱등 키와 요청 해시, append-only 감사 로그를 둔다. 인증, 최신 견적 계약 승인 정책, 실제 업무 상태 전이, 호출 주체 권한, 스냅샷 본문 생성과 해시 검증의 서비스 통합은 이후 단계에서 검토한다. DB에는 해시 형식과 연결 동일성 제약을 둔다. 초기 revision은 삭제를 수반하는 downgrade를 제공하지 않는다.

## 전체 ERD

```mermaid
erDiagram
    CLIENT ||--o{ PROJECT : owns
    PROJECT ||--o{ EMAIL : receives
    PROJECT ||--o{ SOURCE : scopes
    PROJECT ||--o{ DOCUMENT_VERSION : owns
    DOCUMENT_VERSION ||--o| EMAIL_DRAFT : payload
    DOCUMENT_VERSION ||--o| ESTIMATE : payload
    DOCUMENT_VERSION ||--o| INVOICE : payload
    DOCUMENT_VERSION ||--o| AUTOMATION_ACTION : payload
    DOCUMENT_VERSION ||--o{ VALIDATION : checks
    DOCUMENT_VERSION ||--o{ APPROVAL : binds
    VALIDATION ||--o{ APPROVAL : supports
    ESTIMATE ||--o{ ESTIMATE_ITEM : includes
    RATE ||--o{ ESTIMATE_ITEM : prices
    ESTIMATE o|--o{ EMAIL_DRAFT : attaches
    ESTIMATE ||--o{ CUSTOMER_RESPONSE : receives
    EMAIL o|--o{ CUSTOMER_RESPONSE : records
    SOURCE ||--o{ CUSTOMER_RESPONSE : evidences
    CUSTOMER_RESPONSE ||--o| CONTRACT : authorizes
    ESTIMATE ||--o| CONTRACT : prices
    APPROVAL ||--o{ CONTRACT : authorizes
    EMAIL_DRAFT ||--o{ SEND_RECORD : records
    APPROVAL ||--o{ SEND_RECORD : authorizes
    CONTRACT ||--o{ PAYMENT : receives
    CONTRACT ||--o{ DELIVERY : records
    CONTRACT ||--o{ INVOICE : generates
    CONTRACT ||--o| FINAL_INVOICE_IDENTITY : identifies
    SOURCE ||--o{ PAYMENT : evidences
    SOURCE o|--o{ DELIVERY : evidences
    PAYMENT ||--o{ PAYMENT_ALLOCATION : allocates
    INVOICE ||--o{ PAYMENT_ALLOCATION : receives
    SOURCE ||--o{ CHUNK : contains
    CHUNK ||--o{ EVIDENCE_LINK : supports
    DOCUMENT_VERSION ||--o{ EVIDENCE_LINK : cites
    PROJECT ||--o{ AGENT_RUN : tracks
    AGENT_RUN ||--o{ AGENT_EVENT : emits
    AGENT_RUN o|--o{ AGENT_RUN : retries
    PROJECT o|--o{ AUDIT_LOG : tracks
    PRINCIPAL ||--o{ AUDIT_LOG : acts
    PRINCIPAL ||--o{ IDEMPOTENCY_RECORD : owns
```

## 내용 해시 규약

Canonical JSON v1은 Python 유니코드 코드 포인트 순으로 객체 키를 정렬한다. 구분자는 공백 없는 쉼표와 콜론이며 배열 순서를 유지한다. 문자열은 유니코드 정규화 없이 UTF-8로 인코딩한다. 정수, 불리언, null을 허용하며 부동소수점과 비문자열 객체 키를 거부한다. 시간대가 있는 datetime은 UTC 및 마이크로초 6자리와 Z 표기로 직렬화한다. SHA-256 결과는 소문자 64자리다. 버전 및 결제 스냅샷 본문의 공통 필드 결정은 팀 검토 대상으로 남긴다.

## 합성 Seed 매핑

`clients.csv` 10건은 이름과 이메일을, `projects.csv` 10건은 inquiry/revision 1과 요구사항 JSON을, `emails.csv` 10건은 원본 메시지 ID와 UTC 시각을 저장한다. `rates.csv` 20건은 원본 `v0.1 → 1`, `personnel → crew`로 변환한다. 원본 문자열 버전 참조는 Seed의 RATE_VERSIONS와 이 문서에 유지한다. 원장의 POL-01~05 5건만 저장하고 파일 경로·SHA-256을 검증한다. 예상 계약·승인·정산 및 견적 fixture와 QA 30건은 기존 파일에서 유지한다. Seed는 단일 트랜잭션이며 동일 키와 내용은 건너뛰고 동일 키에 다른 내용이 발견되면 전체 롤백한다.

## 초기화 및 집 PC 재현

검토 후 팀 브랜치에 반영된 작업 파일을 확보하고, 로컬 Python 3.12 가상환경과 현재 저장소의 `requirements.txt`를 사용한다. 관리자에게 아래 테스트 DB 생성을 요청한다. 기존 테스트 DB가 있으면 소유자·인코딩·격리를 먼저 확인한다.

```sql
CREATE DATABASE p2_production_manager_test OWNER p2_backend ENCODING 'UTF8' TEMPLATE template0;
```

저장소 루트의 PowerShell 7에서 실행한다. 비밀번호는 마스킹 입력 후 현재 프로세스 환경에만 넣고 끝나면 제거한다.

```powershell
$env:P2_DB_PASSWORD = Read-Host -MaskInput 'p2_backend password'
try {
    $env:P2_RUN_DB_TESTS = '1'
    .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q tests/test_be02_postgresql.py
} finally {
    Remove-Item Env:P2_RUN_DB_TESTS, Env:P2_DB_PASSWORD -ErrorAction SilentlyContinue
}
```

통합 검증 통과와 담당자 확인 후 비어 있는 개발 DB에 적용한다. 각각 실행할 때 getpass로 비밀번호를 입력한다. 첫 명령이 성공한 뒤 Seed를 실행한다.

```powershell
.venv/Scripts/python.exe -B -m alembic -x database=p2_production_manager upgrade head
.venv/Scripts/python.exe -B -m backend.db.seed --database p2_production_manager
```

## 실제 결과

| 확인 | 결과 |
|---|---|
| 기존 BE-01 자동 검사 및 회귀 | PASS 8개, PASS 6개. 각 명령 1회 |
| BE-02 DB 미연결 검사 | PASS 2개. Canonical JSON 및 Seed 입력 수량·정책 해시 |
| Alembic revision 탐색 | PASS, `0001_be02 (head)` |
| Migration 최초 적용 및 재실행 | NOT_TESTED |
| Seed 실제 적재·재실행·충돌 롤백·QA 분리 | NOT_TESTED |
| PK/FK/UNIQUE/CHECK, RATE·문서·승인·지급·배분 제약 및 PRJ-003 잔액 | NOT_TESTED |
| 두 연결의 계약 잠금 및 초과 지급 방지 | NOT_TESTED. 테스트 DB 안에서 테스트가 생성한 임의 이름의 스키마만 사용 후 제거 |
| 공통 문서 상태·enum, 권한, canonical hash 필드, 팀 검토 | REVIEW_REQUIRED |
| 업무 API, 제품 QA 30개, 공식 팩트체크 30개 | NOT_TESTED |

이 실행 세션에서 `P2_DB_PASSWORD`와 `.env`가 없었다. 서버 수신은 확인했으며 테스트 DB 생성·인증 및 개발 DB의 빈 스키마 여부는 확인하지 못했다. STEP 03-7과 03-8은 로컬 산출물 작성 상태이며 DB 적용, 실제 Seed 적재, 통합 판정이 남아 있다.

## 테이블 및 컬럼 명세

아래는 모델에서 출력한 타입과 키다. 복합 제약의 컬럼 순서, CHECK 식, 고유 인덱스는 동결 DDL에 기록했다.

### client

- `id` — TEXT, PK, required
- `display_name` — TEXT, required
- `email` — TEXT, nullable
- `synthetic` — BOOLEAN, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required

### principal

- `id` — TEXT, PK, required
- `kind` — TEXT, required
- `role` — TEXT, required
- `active` — BOOLEAN, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required

### rate

- `id` — TEXT, PK, required
- `version` — INTEGER, PK, required
- `kind` — TEXT, required
- `name` — TEXT, required
- `unit` — TEXT, required
- `unit_price_krw` — BIGINT, required
- `valid_from` — DATE, required
- `valid_until` — DATE, required
- `currency` — TEXT, required
- `synthetic` — BOOLEAN, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required

### idempotency_record

- `principal_id` — TEXT, PK, required
- `route` — TEXT, PK, required
- `key` — TEXT, PK, required
- `body_hash` — TEXT, required
- `http_status` — INTEGER, nullable
- `response_json` — JSONB, nullable
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (principal_id) → (principal.id)

### project

- `id` — TEXT, PK, required
- `client_id` — TEXT, required
- `project_family_id` — TEXT, required
- `status` — TEXT, required
- `revision` — INTEGER, required
- `requirements_json` — JSONB, required
- `synthetic` — BOOLEAN, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (client_id) → (client.id)

### agent_run

- `id` — TEXT, PK, required
- `project_id` — TEXT, required
- `workflow` — TEXT, required
- `status` — TEXT, required
- `mode` — TEXT, required
- `prompt_version` — TEXT, required
- `revision` — INTEGER, required
- `parent_run_id` — TEXT, nullable
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (project_id) → (project.id)
- FK (parent_run_id) → (agent_run.id)

### audit_log

- `id` — TEXT, PK, required
- `project_id` — TEXT, nullable
- `actor_id` — TEXT, required
- `action` — TEXT, required
- `target_id` — TEXT, required
- `request_id` — TEXT, required
- `occurred_at` — TIMESTAMP WITH TIME ZONE, required
- `details` — JSONB, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (actor_id) → (principal.id)
- FK (project_id) → (project.id)

### document_version

- `id` — TEXT, PK, required
- `project_id` — TEXT, required
- `target_type` — TEXT, required
- `target_id` — TEXT, required
- `target_version` — INTEGER, required
- `content_hash` — TEXT, required
- `materialization_status` — TEXT, required
- `status` — TEXT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (project_id) → (project.id)

### email

- `id` — TEXT, PK, required
- `project_id` — TEXT, required
- `source_message_id` — TEXT, required
- `sender` — TEXT, required
- `received_at` — TIMESTAMP WITH TIME ZONE, required
- `subject` — TEXT, required
- `body` — TEXT, required
- `synthetic` — BOOLEAN, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (project_id) → (project.id)

### source

- `id` — TEXT, PK, required
- `project_id` — TEXT, nullable
- `uri` — TEXT, required
- `license` — TEXT, nullable
- `synthetic` — BOOLEAN, required
- `title` — TEXT, required
- `provider` — TEXT, nullable
- `source_hash` — TEXT, nullable
- `review_status` — TEXT, required
- `reference_date` — DATE, nullable
- `collected_at` — TIMESTAMP WITH TIME ZONE, nullable
- `unit` — TEXT, nullable
- `update_cycle` — TEXT, nullable
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (project_id) → (project.id)

### agent_event

- `id` — TEXT, PK, required
- `run_id` — TEXT, required
- `sequence` — INTEGER, required
- `stage` — TEXT, required
- `tool_name` — TEXT, nullable
- `result_code` — TEXT, required
- `event_type` — TEXT, required
- `evidence_ids` — JSONB, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (run_id) → (agent_run.id)

### automation_action

- `document_version_id` — TEXT, PK, required
- `target_type` — TEXT, required
- `provider` — TEXT, required
- `scope_json` — JSONB, required
- `payload_json` — JSONB, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (document_version_id, target_type) → (document_version.id, document_version.target_type)

### chunk

- `id` — TEXT, PK, required
- `source_id` — TEXT, required
- `text` — TEXT, required
- `source_hash` — TEXT, required
- `ordinal` — INTEGER, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (source_id, source_hash) → (source.id, source.source_hash)

### estimate

- `document_version_id` — TEXT, PK, required
- `target_type` — TEXT, required
- `project_id` — TEXT, required
- `currency` — TEXT, required
- `pricing_date` — DATE, required
- `scope_json` — JSONB, required
- `fee_bps` — INTEGER, required
- `tax_bps` — INTEGER, required
- `subtotal_krw` — BIGINT, required
- `fee_krw` — BIGINT, required
- `taxable_krw` — BIGINT, required
- `tax_krw` — BIGINT, required
- `total_krw` — BIGINT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (document_version_id, target_type) → (document_version.id, document_version.target_type)
- FK (document_version_id, project_id) → (document_version.id, document_version.project_id)

### validation

- `id` — TEXT, PK, required
- `document_version_id` — TEXT, required
- `content_hash` — TEXT, required
- `result` — TEXT, required
- `rule_version` — TEXT, required
- `errors_json` — JSONB, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (document_version_id, content_hash) → (document_version.id, document_version.content_hash)

### approval

- `id` — TEXT, PK, required
- `document_version_id` — TEXT, required
- `validation_id` — TEXT, required
- `target_type` — TEXT, required
- `target_id` — TEXT, required
- `target_version` — INTEGER, required
- `content_hash` — TEXT, required
- `approval_status` — TEXT, required
- `requested_by` — TEXT, required
- `approved_by` — TEXT, nullable
- `approved_at` — TIMESTAMP WITH TIME ZONE, nullable
- `decided_by` — TEXT, nullable
- `decided_at` — TIMESTAMP WITH TIME ZONE, nullable
- `comment` — TEXT, nullable
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (validation_id, document_version_id, content_hash) → (validation.id, validation.document_version_id, validation.content_hash)
- FK (document_version_id, target_type, target_id, target_version, content_hash) → (document_version.id, document_version.target_type, document_version.target_id, document_version.target_version, document_version.content_hash)

### customer_response

- `id` — TEXT, PK, required
- `project_id` — TEXT, required
- `estimate_document_id` — TEXT, required
- `email_id` — TEXT, nullable
- `response_type` — TEXT, required
- `evidence_id` — TEXT, required
- `unresolved_conditions_json` — JSONB, required
- `verified_by` — TEXT, nullable
- `observed_at` — TIMESTAMP WITH TIME ZONE, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (evidence_id, project_id) → (source.id, source.project_id)
- FK (email_id, project_id) → (email.id, email.project_id)
- FK (estimate_document_id, project_id) → (estimate.document_version_id, estimate.project_id)

### email_draft

- `document_version_id` — TEXT, PK, required
- `target_type` — TEXT, required
- `recipients_json` — JSONB, required
- `subject` — TEXT, required
- `body` — TEXT, required
- `related_estimate_document_id` — TEXT, nullable
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (related_estimate_document_id) → (estimate.document_version_id)
- FK (document_version_id, target_type) → (document_version.id, document_version.target_type)

### estimate_item

- `id` — TEXT, PK, required
- `estimate_document_id` — TEXT, required
- `rate_id` — TEXT, required
- `rate_version` — INTEGER, required
- `quantity` — INTEGER, required
- `days` — INTEGER, required
- `unit_price_krw` — BIGINT, required
- `amount_krw` — BIGINT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (estimate_document_id) → (estimate.document_version_id)
- FK (rate_id, rate_version) → (rate.id, rate.version)

### evidence_link

- `id` — TEXT, PK, required
- `document_version_id` — TEXT, required
- `chunk_id` — TEXT, required
- `claim` — TEXT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (chunk_id) → (chunk.id)
- FK (document_version_id) → (document_version.id)

### contract

- `id` — TEXT, PK, required
- `project_id` — TEXT, required
- `estimate_document_id` — TEXT, required
- `customer_response_id` — TEXT, required
- `internal_approval_id` — TEXT, required
- `currency` — TEXT, required
- `total_krw` — BIGINT, required
- `payment_terms_json` — JSONB, required
- `deposit_due_krw` — BIGINT, required
- `status` — TEXT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (customer_response_id, project_id, estimate_document_id) → (customer_response.id, customer_response.project_id, customer_response.estimate_document_id)
- FK (internal_approval_id) → (approval.id)

### send_record

- `id` — TEXT, PK, required
- `email_document_id` — TEXT, required
- `approval_id` — TEXT, required
- `content_hash` — TEXT, required
- `mode` — TEXT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (approval_id, email_document_id, content_hash) → (approval.id, approval.document_version_id, approval.content_hash)
- FK (email_document_id) → (email_draft.document_version_id)

### delivery

- `id` — TEXT, PK, required
- `contract_id` — TEXT, required
- `status` — TEXT, required
- `delivered_at` — TIMESTAMP WITH TIME ZONE, nullable
- `evidence_id` — TEXT, nullable
- `confirmed_by` — TEXT, nullable
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (evidence_id) → (source.id)
- FK (contract_id) → (contract.id)

### final_invoice_identity

- `contract_id` — TEXT, PK, required
- `target_id` — TEXT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (contract_id) → (contract.id)

### invoice

- `document_version_id` — TEXT, PK, required
- `target_type` — TEXT, required
- `contract_id` — TEXT, required
- `kind` — TEXT, required
- `currency` — TEXT, required
- `contract_total_krw` — BIGINT, required
- `credited_paid_snapshot_krw` — BIGINT, required
- `amount_due_krw` — BIGINT, required
- `payment_snapshot_hash` — TEXT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (document_version_id, target_type) → (document_version.id, document_version.target_type)
- FK (contract_id, currency) → (contract.id, contract.currency)

### payment

- `id` — TEXT, PK, required
- `contract_id` — TEXT, required
- `reference` — TEXT, required
- `kind` — TEXT, required
- `amount_krw` — BIGINT, required
- `currency` — TEXT, required
- `paid_at` — TIMESTAMP WITH TIME ZONE, required
- `confirmation_status` — TEXT, required
- `evidence_id` — TEXT, required
- `confirmed_by` — TEXT, nullable
- `confirmed_at` — TIMESTAMP WITH TIME ZONE, nullable
- `revision` — INTEGER, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (evidence_id) → (source.id)
- FK (contract_id, currency) → (contract.id, contract.currency)

### payment_allocation

- `id` — TEXT, PK, required
- `payment_id` — TEXT, required
- `invoice_document_id` — TEXT, required
- `amount_krw` — BIGINT, required
- `created_at` — TIMESTAMP WITH TIME ZONE, required
- FK (invoice_document_id) → (invoice.document_version_id)
- FK (payment_id) → (payment.id)
