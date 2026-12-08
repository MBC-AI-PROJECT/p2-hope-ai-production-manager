const scope = 'PRJ-001-B04-READONLY-PREFLIGHT'
const runIdPattern = /^run_[a-f0-9]{32}$/
export const preflightEnabled = import.meta.env.P2_AGENT_PREFLIGHT_ENABLED === true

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

async function request(path: string, init: RequestInit, expectedStatus: number): Promise<RecordValue> {
  // Never retry automatically, even on timeout. Never send a browser credential.
  const response = await fetch(path, { ...init, credentials: 'omit', redirect: 'error',
    signal: AbortSignal.timeout(17_000) })
  if ([400, 401, 403, 404, 413, 422].includes(response.status)) {
    throw new PreflightRejection(response.status)
  }
  if (response.status === 503 && response.headers.get('x-p2-execution-scope') === null) {
    const body = record(await response.json())
    if (record(body.error).code === 'PREFLIGHT_CLIENT_NOT_CONFIGURED') throw new PreflightRejection(503)
  }
  if (response.headers.get('x-p2-execution-scope') !== scope || response.status !== expectedStatus) {
    throw new Error('Preflight unavailable. Preserve the existing key/run ID; do not automatically restart.')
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

export async function startPreflight(attempt: PreflightAttempt): Promise<string> {
  const data = await request('/agent/v1/runs', {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': attempt.idempotencyKey },
    body: JSON.stringify({ project_id: 'PRJ-001', workflow: 'intake', mode: 'live',
      expected_project_revision: attempt.revision }),
  }, 202)
  const runId = validRunId(data.run_id)
  if (data.status !== 'queued' || data.poll_path !== `/agent/v1/runs/${runId}`) {
    throw new Error('Invalid preflight acceptance response.')
  }
  return runId
}

export async function readPreflightSnapshot(runId: string): Promise<void> {
  const id = validRunId(runId)
  const data = await request(`/agent/v1/runs/${id}`, { method: 'GET' }, 200)
  if (data.run_id !== id || data.project_id !== 'PRJ-001' || data.workflow !== 'intake' ||
      data.mode !== 'live' || data.status !== 'failed' || data.stage !== 'human_review_boundary') {
    throw new Error('Unexpected preflight snapshot; no workflow completion is inferred.')
  }
  // G02 failed is an envelope convention. Read /result for the actual review gate.
}

const resultStates = ['BLOCKED', 'REVIEW_REQUIRED', 'OUTCOME_UNKNOWN', 'HUMAN_APPROVAL_REQUIRED'] as const

export type PreflightResult = {
  runId: string
  state: typeof resultStates[number]
  blockingReasons: string[]
  projectRevision: number | null
}

export async function readPreflightResult(runId: string, requestedRevision: number): Promise<PreflightResult> {
  const id = validRunId(runId)
  const data = await request(`/agent/v1/runs/${id}/result`, { method: 'GET' }, 200)
  const state = resultStates.find((candidate) => candidate === data.state)
  if (data.run_id !== id || data.durability !== 'PROCESS_LOCAL_ONLY' ||
      !state ||
      !Array.isArray(data.blocking_reasons) ||
      !data.blocking_reasons.every(value => typeof value === 'string' && /^[A-Z0-9_]{1,100}$/.test(value))) {
    throw new Error('Invalid preflight result.')
  }
  const workspace = data.workspace === null ? null : record(data.workspace)
  let projectRevision: number | null = null
  if (workspace) {
    const approval = record(workspace.human_approval)
    if (workspace.mode !== 'business' || workspace.requested_project_revision !== requestedRevision ||
        approval.approved !== false || approval.execution_enabled !== false) {
      throw new Error('Unexpected preflight approval state.')
    }
    if (typeof workspace.project_revision === 'number' && Number.isInteger(workspace.project_revision) &&
        workspace.project_revision > 0) projectRevision = workspace.project_revision
  }
  return { runId: id, state, blockingReasons: data.blocking_reasons as string[], projectRevision }
}
