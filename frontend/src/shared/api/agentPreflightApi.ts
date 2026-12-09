// Explicit PRJ-001 read-only preflight client. No approval or mutation APIs.
// UI owner must label it "Reader preflight", not whole-workflow execution.
import { preflightConfiguration } from './preflightScope.js'
const scope = preflightConfiguration.scope
export const approvedEstimatePath = '/api/v1/estimates/DOC-35aeb5273f3b467a8ef678f3b37bfb10'
export function validateBoundEstimate(value: unknown): Record<string, unknown> {
  const data = record(value)
  if (data.project_id !== 'PRJ-001' || data.target_type !== 'ESTIMATE' ||
      data.target_id !== 'EST-4c86ef57811845148386cd5f47691321' || data.target_version !== 1 ||
      data.document_version_id !== 'DOC-35aeb5273f3b467a8ef678f3b37bfb10' ||
      data.content_hash !== 'c5716183958bf4a836c945d97c0fdca894a959f97f6c04e69e69cbf44275a2d2' ||
      data.currency !== 'KRW' || !Number.isSafeInteger(data.total_krw) || Number(data.total_krw) < 0) {
    throw new Error('Estimate no longer matches the reviewed document binding.')
  }
  return data
}
export async function readBoundEstimate(): Promise<Record<string, unknown>> {
  const response = await fetch(approvedEstimatePath, { credentials: 'omit', redirect: 'error', signal: AbortSignal.timeout(12_000) })
  if (!response.ok) throw new Error('Estimate read unavailable.')
  const envelope = record(await response.json())
  if (record(envelope.meta).schema_version !== '1.1') throw new Error('Unknown estimate schema.')
  return validateBoundEstimate(envelope.data)
}
const runIdPattern = /^run_[a-f0-9]{32}$/

type RecordValue = Record<string, unknown>
function record(value: unknown): RecordValue {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw new Error('Invalid preflight response.')
  }
  return value as RecordValue
}
function validRunId(value: unknown): string {
  if (typeof value !== 'string' || !runIdPattern.test(value)) {
    throw new Error('Invalid preflight run ID.')
  }
  return value
}

export class PreflightRejection extends Error {
  readonly status: number

  constructor(status: number) {
    super('Preflight request rejected.')
    this.status = status
  }
}

async function request(path: string, init: RequestInit, signal?: AbortSignal): Promise<RecordValue> {
  // Never retry automatically, even on timeout. Never send a browser credential.
  const response = await fetch(path, { ...init, credentials: 'omit', redirect: 'error',
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(17_000)]) : AbortSignal.timeout(17_000) })
  if ([400, 401, 403, 404, 413, 422].includes(response.status)) throw new PreflightRejection(response.status)
  if (response.headers.get('x-p2-execution-scope') !== scope || response.status !== (init.method === 'POST' ? 202 : 200)) {
    throw new Error('Preflight unavailable. Preserve the existing key/run ID; do not automatically restart.')
  }
  if (preflightConfiguration.inputMode && response.headers.get('x-p2-input-mode') !== preflightConfiguration.inputMode) {
    throw new Error('Unknown diagnostic input mode.')
  }
  const envelope = record(await response.json())
  const meta = record(envelope.meta)
  if (meta.schema_version !== '1.1') throw new Error('Unknown preflight response schema.')
  return record(envelope.data)
}

export type PreflightAttempt = Readonly<{ revision: number; idempotencyKey: string }>

// Create once per deliberate operator click, retain until outcome reconciled.
export function preparePreflight(revision: number): PreflightAttempt {
  if (!Number.isInteger(revision) || revision < 1 || revision > 2147483647) {
    throw new Error('Use the freshly read PRJ-001 revision.')
  }
  return Object.freeze({ revision, idempotencyKey: `preflight-${crypto.randomUUID()}` })
}

export async function startPreflight(attempt: PreflightAttempt, signal?: AbortSignal): Promise<string> {
  const data = await request('/agent/v1/runs', {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': attempt.idempotencyKey },
    body: JSON.stringify({ project_id: 'PRJ-001', workflow: 'intake', mode: 'live',
      expected_project_revision: attempt.revision }),
  }, signal)
  const runId = validRunId(data.run_id)
  if (data.status !== 'queued' || data.poll_path !== `/agent/v1/runs/${runId}`) {
    throw new Error('Invalid preflight acceptance response.')
  }
  return runId
}

export type PreflightSnapshot = { status: 'failed'; stage: 'human_review_boundary'; errorCodes: string[] }
export async function readPreflightSnapshot(runId: string, signal?: AbortSignal): Promise<PreflightSnapshot> {
  const id = validRunId(runId)
  const data = await request(`/agent/v1/runs/${id}`, { method: 'GET' }, signal)
  if (data.run_id !== id || data.project_id !== 'PRJ-001' || data.mode !== 'live' || data.status !== 'failed') {
    throw new Error('Unexpected preflight snapshot; no workflow completion is inferred.')
  }
  if (data.stage !== 'human_review_boundary' || !Array.isArray(data.errors)) {
    throw new Error('Unknown preflight stage.')
  }
  const errorCodes = data.errors.map(value => {
    const code = record(value).code
    if (code !== 'WORKFLOW_REVIEW_REQUIRED' && code !== 'EXECUTION_INTERRUPTED') {
      throw new Error('Unknown preflight error code.')
    }
    return code
  })
  // G02 failed is an envelope convention. Read /result for the actual review gate.
  return { status: 'failed', stage: 'human_review_boundary', errorCodes }
}

export type PreflightResult = {
  runId: string
  state: 'BLOCKED' | 'REVIEW_REQUIRED' | 'OUTCOME_UNKNOWN' | 'HUMAN_APPROVAL_REQUIRED'
  blockingReasons: string[]
  workspace: RecordValue | null
  executionScope: typeof scope
}

export async function readPreflightResult(runId: string, signal?: AbortSignal, requestedRevision?: number): Promise<PreflightResult> {
  const id = validRunId(runId)
  const data = await request(`/agent/v1/runs/${id}/result`, { method: 'GET' }, signal)
  if (data.run_id !== id || data.durability !== 'PROCESS_LOCAL_ONLY' ||
      !['BLOCKED', 'REVIEW_REQUIRED', 'OUTCOME_UNKNOWN', 'HUMAN_APPROVAL_REQUIRED'].includes(String(data.state)) ||
      !Array.isArray(data.blocking_reasons) ||
      !data.blocking_reasons.every(value => typeof value === 'string' && /^[A-Z0-9_]{1,100}$/.test(value))) {
    throw new Error('Invalid preflight result.')
  }
  const workspace = data.workspace === null ? null : record(data.workspace)
  if (workspace) {
    const approval = record(workspace.human_approval)
    if (workspace.mode !== 'business' || (requestedRevision !== undefined && workspace.requested_project_revision !== requestedRevision) || approval.approved !== false || approval.execution_enabled !== false) {
      throw new Error('Unexpected preflight approval state.')
    }
  }
  return { runId: id, state: data.state as PreflightResult['state'],
    blockingReasons: data.blocking_reasons as string[], workspace, executionScope: scope }
}


// B21 GET reads the existing B20 decision; it never requests/decides approval.
export const boundApprovalPath = '/api/v1/approvals?project_id=PRJ-001&limit=100'
export function validateBoundApprovalPage(value: unknown): Record<string, unknown> {
  const page = record(value)
  if (!Array.isArray(page.items) || page.next_cursor != null) throw new Error('Incomplete approval list.')
  const matches = page.items.map(record).filter(a => a.approval_id === 'APR-58498eae90a5497ab43f51eef514670c')
  if (matches.length !== 1) throw new Error('Approval record unavailable.')
  const a = matches[0]
  if (a.project_id !== 'PRJ-001' || a.target_type !== 'ESTIMATE' ||
      a.target_id !== 'EST-4c86ef57811845148386cd5f47691321' || a.target_version !== 1 ||
      a.content_hash !== 'c5716183958bf4a836c945d97c0fdca894a959f97f6c04e69e69cbf44275a2d2' ||
      a.validation_id !== 'VAL-3889231e7a5242f1a16f64eaa1329a6b' ||
      !['pending', 'approved', 'rejected'].includes(String(a.approval_status))) {
    throw new Error('Approval document binding mismatch.')
  }
  return { approval_status: a.approval_status, target_version: a.target_version }
}
export async function readBoundApproval(): Promise<Record<string, unknown>> {
  const response = await fetch(boundApprovalPath, { credentials: 'omit', redirect: 'error', signal: AbortSignal.timeout(12_000) })
  if (!response.ok) throw new Error('Approval read unavailable.')
  const envelope = record(await response.json())
  if (record(envelope.meta).schema_version !== '1.1') throw new Error('Unknown approval schema.')
  return validateBoundApprovalPage(envelope.data)
}

export type DiagnosticHandoff = { verification: string; negotiator: string; finance: string }
export function validateDiagnosticHandoff(value: unknown): DiagnosticHandoff | null {
  if (value === undefined || value === null) return null
  const d = record(value)
  if (d.scope !== 'LOCAL_READ_ONLY_DIAGNOSTIC' || d.pm_mode !== 'integration_fixture' ||
      d.input_mode !== 'FRESH_GET_BASELINE_THEN_LOCAL_SNAPSHOT_REPLAY' ||
      d.execution_enabled !== false || d.customer_acceptance !== false || d.business_api_calls !== 0 ||
      !['PASS', 'FAIL', 'BLOCKED', 'NOT_AVAILABLE'].includes(String(d.verification)) ||
      !['PREPARED_READ_ONLY', 'BLOCKED', 'NOT_AVAILABLE'].includes(String(d.negotiator)) ||
      !['CANDIDATE_ONLY', 'BLOCKED', 'NOT_AVAILABLE'].includes(String(d.finance))) {
    throw new Error('Unknown diagnostic handoff projection.')
  }
  return { verification: String(d.verification), negotiator: String(d.negotiator), finance: String(d.finance) }
}
