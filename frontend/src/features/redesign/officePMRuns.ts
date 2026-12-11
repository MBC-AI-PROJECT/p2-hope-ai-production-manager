import type { Message } from './officeApi.ts'
import { OfficeRequestError, officeErrorMessage } from './officePresentation.ts'

export const statusLabels = {
  QUEUED: '접수됨', RUNNING: '분석 중', REVIEW_REQUIRED: '사람 검토 필요',
  BLOCKED: '실행 차단', UNSUPPORTED: '지원하지 않는 요청', OUTCOME_UNKNOWN: '실행 결과 확인 불가',
}

type Scope = Pick<Message, 'project_id' | 'message_id' | 'project_revision'>
type Payload = {
  project_id: string
  message_id: string
  expected_project_revision: number
  command: string
}

export type Run = Scope & {
  run_id: string
  status: keyof typeof statusLabels
  source: 'deterministic_fake' | 'openai_live' | 'not_executed'
  report?: {
    visibility: 'ADMIN_INTERNAL'
    inquiry_summary?: string | null
    missing_information: string[]
    source_evidence: {field: string; excerpt: string; source_type?: string}[]
    analysis_limits?: unknown[]
    errors: string[]
    client_questions_draft: {visibility: 'INTERNAL_ONLY'; draft: {subject: string; body: string}} | null
  } | null
  error?: string | null
}

type Phase = 'posting' | 'post-error' | 'waiting' | 'reading' | 'read-error' | 'finished'
type Entry = { key: string; payload: Payload; phase: Phase; run?: Run; error?: string }
type Request = (path: string, body?: Payload, key?: string) => Promise<{data: Run}>

export function officeRunScope(message: Scope) {
  return JSON.stringify([message.project_id, message.message_id, message.project_revision])
}

function checkRun(result: {data: Run}, payload: Payload, runId?: string): Run {
  const run = result?.data
  if (!run || typeof run.run_id !== 'string' || !run.run_id || !Object.hasOwn(statusLabels, run.status)
      || run.project_id !== payload.project_id || run.message_id !== payload.message_id
      || run.project_revision !== payload.expected_project_revision || (runId !== undefined && runId !== run.run_id)
      || (runId === undefined && run.report != null)
      || (run.report != null && (run.report.visibility !== 'ADMIN_INTERNAL'
        || !Array.isArray(run.report.missing_information) || !Array.isArray(run.report.source_evidence)
        || !Array.isArray(run.report.errors)
        || (run.report.client_questions_draft != null && run.report.client_questions_draft.visibility !== 'INTERNAL_ONLY')))) {
    throw new OfficeRequestError(502, 'AGENT_RESPONSE_MISMATCH')
  }
  return run
}

/** One store per authenticated admin session. Route changes retain the stored requests. */
export function createOfficePMRuns(request: Request, uuid = () => crypto.randomUUID()) {
  const scopes = new Map<string, Entry[]>()
  const listeners = new Set<() => void>()
  const empty: Entry[] = []
  const entries = (scope: string) => scopes.get(scope) ?? empty
  const latest = (scope: string) => entries(scope).at(-1)
  function replace(scope: string, entry: Entry) {
    scopes.set(scope, [...entries(scope).slice(0, -1), entry])
    listeners.forEach(notify => notify())
  }

  async function post(scope: string, entry: Entry) {
    replace(scope, { ...entry, phase: 'posting', error: undefined })
    try {
      const run = checkRun(await request('/pm/commands', entry.payload, entry.key), entry.payload)
      replace(scope, { ...entry, run, phase: 'waiting', error: undefined })
    } catch (error) {
      const rejected = error instanceof OfficeRequestError && error.status !== null
        && [400, 401, 403, 404, 409, 422].includes(error.status)
      replace(scope, { ...entry, error: officeErrorMessage(error, 'read'), phase: rejected ? 'finished' : 'post-error' })
    }
  }

  return {
    entries,
    subscribe(listener: () => void) {
      listeners.add(listener)
      return () => { listeners.delete(listener) }
    },
    start(message: Scope, command: string) {
      const scope = officeRunScope(message)
      const previous = latest(scope)
      if ((previous && previous.phase !== 'finished') || !command.trim() || command.length > 500) return
      const entry: Entry = {
        key: uuid(), phase: 'posting', payload: {
          project_id: message.project_id, message_id: message.message_id,
          expected_project_revision: message.project_revision, command,
        },
      }
      scopes.set(scope, [...entries(scope), entry])
      return post(scope, entry)
    },
    retryPost(scope: string) {
      const entry = latest(scope)
      if (entry?.phase === 'post-error') return post(scope, entry)
    },
    async readRun(scope: string) {
      const entry = latest(scope)
      const runId = entry?.run?.run_id
      if (!entry || !runId || (entry.phase !== 'waiting' && entry.phase !== 'read-error')) return
      replace(scope, { ...entry, phase: 'reading', error: undefined })
      try {
        const path = '/projects/' + encodeURIComponent(entry.payload.project_id) + '/pm/runs/' + encodeURIComponent(runId)
        const run = checkRun(await request(path), entry.payload, runId)
        const waiting = run.status === 'QUEUED' || run.status === 'RUNNING'
        replace(scope, { ...entry, run, phase: waiting ? 'waiting' : 'finished', error: undefined })
      } catch (error) {
        replace(scope, { ...entry, phase: 'read-error', error: officeErrorMessage(error, 'read') })
      }
    },
  }
}

export type OfficePMRuns = ReturnType<typeof createOfficePMRuns>