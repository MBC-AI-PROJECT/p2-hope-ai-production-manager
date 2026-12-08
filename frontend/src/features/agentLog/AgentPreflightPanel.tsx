import { useState, type FormEvent } from 'react'
import {
  preparePreflight,
  PreflightRejection,
  readPreflightResult,
  readPreflightSnapshot,
  startPreflight,
  type PreflightAttempt,
  type PreflightResult,
} from '../../shared/api/agentPreflightApi'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import StatePanel from '../../shared/ui/StatePanel'

type PendingAttempt = { attempt: PreflightAttempt; runId?: string }

const storageKey = 'p2-agent-preflight-pending'

function loadPending(): PendingAttempt | null {
  try {
    const stored = sessionStorage.getItem(storageKey)
    return stored ? JSON.parse(stored) as PendingAttempt : null
  } catch {
    return null
  }
}

function resultMessage(result: PreflightResult) {
  if (result.state === 'OUTCOME_UNKNOWN') return '결과를 확정할 수 없습니다. Run ID를 담당자에게 전달해 주세요.'
  if (result.blockingReasons.includes('STALE_REVISION')) return '프로젝트가 변경됐습니다. 최신 B04 Revision을 확인해 주세요.'
  if (result.blockingReasons.includes('BACKEND_PLANNING_REQUIRED')) return '담당자가 프로젝트를 계획 단계로 전환해야 합니다.'
  if (result.state === 'BLOCKED') return 'Reader 확인이 차단됐습니다. 아래 사유 코드를 확인해 주세요.'
  return '후속 업무를 진행하려면 사람의 검토가 필요합니다.'
}

function rejectionMessage(status: number) {
  switch (status) {
    case 401:
    case 403:
      return 'Agent Service의 Client 인증 또는 로컬 접근 권한을 확인해 주세요.'
    case 503:
      return 'Vite 서버에 Agent Service와 같은 Client 토큰을 설정해 주세요.'
    default:
      return '요청이 거부됐습니다. 실행·연동 가이드와 B04 Revision을 확인해 주세요.'
  }
}

export default function AgentPreflightPanel() {
  const [revision, setRevision] = useState('')
  const [pending, setPending] = useState(loadPending)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [result, setResult] = useState<PreflightResult | null>(null)

  function savePending(value: PendingAttempt | null) {
    if (value) sessionStorage.setItem(storageKey, JSON.stringify(value))
    else sessionStorage.removeItem(storageKey)
    setPending(value)
  }

  async function showResult(attempt: PreflightAttempt, runId: string) {
    await readPreflightSnapshot(runId)
    const fetched = await readPreflightResult(runId, attempt.revision)
    setResult(fetched)
    setRevision('')
    if (fetched.state !== 'OUTCOME_UNKNOWN') savePending(null)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || pending) return
    setNotice('')
    setResult(null)
    setBusy(true)
    try {
      const attempt = preparePreflight(Number(revision))
      savePending({ attempt })
      let runId: string
      try {
        runId = await startPreflight(attempt)
      } catch (error) {
        if (error instanceof PreflightRejection) {
          savePending(null)
          setNotice(rejectionMessage(error.status))
        } else {
          setNotice('요청 결과를 확인하지 못했습니다. 요청 키를 담당자에게 전달해 주세요.')
        }
        return
      }
      savePending({ attempt, runId })
      await showResult(attempt, runId)
    } catch {
      setNotice('조회 기록을 저장하거나 결과를 읽지 못했습니다. 아래에 남은 요청 정보를 확인해 주세요.')
    } finally {
      setBusy(false)
    }
  }

  async function readExisting() {
    if (busy || !pending?.runId) return
    setNotice('')
    setBusy(true)
    try {
      await showResult(pending.attempt, pending.runId)
    } catch {
      setNotice('기존 Run 결과를 읽지 못했습니다. 서비스가 재시작되면 조회 기록이 사라질 수 있습니다.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card className="col-span-full grid gap-4 p-5">
      <header>
        <h2 className="text-lg font-semibold text-navigation">PRJ-001 Reader 연결 확인</h2>
        <p className="mt-1 text-sm text-muted-text">
          Backend의 프로젝트 정보를 조회합니다. 제작계획, 견적 및 승인은 별도 단계입니다.
        </p>
      </header>
      {!pending && (
        <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
          <label className="grid gap-2 font-medium text-text">
            최신 B04 응답의 프로젝트 Revision
            <input
              type="number"
              min="1"
              max="2147483647"
              step="1"
              required
              value={revision}
              onChange={(event) => setRevision(event.target.value)}
              className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-primary"
            />
          </label>
          <Button type="submit" loading={busy} disabled={!revision}>Reader 연결 확인</Button>
        </form>
      )}
      {busy && <StatePanel state="loading" message="Agent Service에서 조회 결과를 확인하는 중입니다." />}
      {notice && <StatePanel state="error" title="Reader 확인" message={notice} />}
      {pending && !busy && (
        <div className="grid justify-items-start gap-2 text-sm text-muted-text">
          <p className="break-all">요청 키 <code>{pending.attempt.idempotencyKey}</code></p>
          {pending.runId ? (
            <>
              <p className="break-all">Run ID <code>{pending.runId}</code></p>
              <Button onClick={readExisting}>기존 Run 결과 조회</Button>
            </>
          ) : <p>Run ID를 확인할 때까지 이 요청 키를 보관해 주세요.</p>}
        </div>
      )}
      {result && (
        <div className="grid gap-2 text-sm" role="status">
          <p className="font-semibold text-navigation">{result.state} · 미승인</p>
          <p>{resultMessage(result)}</p>
          <p>Backend 프로젝트 Revision {result.projectRevision ?? '미확인'}</p>
          <p className="break-all">Run ID <code>{result.runId}</code> · 프로세스 메모리 기록</p>
          {!!result.blockingReasons.length && <p>사유 {result.blockingReasons.join(', ')}</p>}
        </div>
      )}
    </Card>
  )
}
