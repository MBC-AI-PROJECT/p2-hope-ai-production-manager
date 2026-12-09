import { useEffect, useRef, useState } from 'react'
import Button from '../../shared/ui/Button'
import { request, type Message } from './officeApi'
import { officeErrorMessage } from './officePresentation'

const defaultInstruction = '고객 문의를 확인하고 어떤 영상 제작을 원하는지 분석해 줘. 부족한 정보와 고객에게 확인해야 할 질문을 정리해서 나에게 보고해 줘.'
type Run = {
  run_id: string
  status: 'QUEUED' | 'RUNNING' | 'REVIEW_REQUIRED' | 'BLOCKED' | 'UNSUPPORTED' | 'OUTCOME_UNKNOWN'
  source: 'deterministic_fake' | 'openai_live' | 'not_executed'
  report?: {
    inquiry_summary?: string | null
    missing_information: string[]
    source_evidence: {field: string; excerpt: string}[]
    analysis_limits?: unknown[]
    errors: string[]
    client_questions_draft: {draft: {subject: string; body: string}} | null
  } | null
  error?: string | null
}

const statusLabels: Record<Run['status'], string> = {
  QUEUED: '접수됨', RUNNING: '분석 중', REVIEW_REQUIRED: '사람 검토 필요',
  BLOCKED: '실행 차단', UNSUPPORTED: '지원하지 않는 요청', OUTCOME_UNKNOWN: '실행 결과 확인 불가',
}

const waiting = (run: Run) => run.status === 'QUEUED' || run.status === 'RUNNING'

export default function OfficePMCommand({ message, getRequestKey }: {message: Message; getRequestKey: (identity: string) => string}) {
  const [task, setTask] = useState(defaultInstruction)
  const [run, setRun] = useState<Run | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const sending = useRef(false)
  const runId = run?.run_id
  // A replay can return a terminal 202. Always fetch GET to obtain its report.
  const poll = Boolean(run && (waiting(run) || run.report === undefined) && !error)
  const project = encodeURIComponent(message.project_id)
  const enabled = import.meta.env.VITE_OFFICE_PM_ENABLED === '1'

  useEffect(() => {
    if (!runId || !poll) return
    let active = true
    let timer: ReturnType<typeof setTimeout> | undefined
    const read = async () => {
      try {
        const result = await request<{data: Run}>('/projects/' + project + '/pm/runs/' + encodeURIComponent(runId))
        if (!active) return
        setRun(result.data)
        if (waiting(result.data)) timer = setTimeout(read, 750)
      } catch (failure) {
        if (active) setError(officeErrorMessage(failure, 'read'))
      }
    }
    timer = setTimeout(read, 750)
    return () => { active = false; clearTimeout(timer) }
  }, [poll, project, runId])

  async function execute() {
    if (!enabled || sending.current || poll || !task.trim() || task.length > 500) return
    sending.current = true
    setPending(true)
    setError('')
    setRun(null)
    const identity = JSON.stringify([message.project_id, message.message_id, message.project_revision, task])
    const key = getRequestKey(identity)
    try {
      const result = await request<{data: Run}>('/pm/commands', {
        project_id: message.project_id, message_id: message.message_id,
        expected_project_revision: message.project_revision, command: task,
      }, key)
      setRun(result.data)
    } catch (failure) {
      setError(officeErrorMessage(failure, 'read'))
    } finally {
      sending.current = false
      setPending(false)
    }
  }

  return <section className="grid min-w-0 content-start gap-3">
    <label className="grid gap-1">관리자 업무 지시
      <textarea rows={5} maxLength={500} className="w-full rounded-input border border-slate-300 bg-white p-3"
        value={task} disabled={pending || poll} onChange={event => {
          setTask(event.target.value); setRun(null); setError('')
        }}>


      </textarea>
    </label>
    {!enabled && <p className="text-sm text-muted-text">AI 실행 미연결</p>}
    <Button type="button" disabled={!enabled || pending || poll || !task.trim() || task.length > 500} className="justify-self-start" onClick={() => void execute()}>
      {pending ? '요청 중' : error ? '같은 요청 다시 확인' : 'AI 실행'}
    </Button>
    {error && <p role="alert">{error}</p>}
    {run && <div aria-live="polite" className="grid gap-3 rounded-card border border-slate-200 p-4 [overflow-wrap:anywhere]">
      <h3 className="font-semibold">{statusLabels[run.status]}</h3>
      {run.source === 'deterministic_fake' && <p className="text-sm text-muted-text">결정적 테스트 모델 · 내부 업무 보고</p>}
      {run.source === 'openai_live' && <p className="text-sm text-muted-text">OpenAI 실행 · 내부 업무 보고</p>}
      {run.error && <p>업무 실행 결과를 확인할 수 없습니다.</p>}
      {run.report && <>
        <p className="whitespace-pre-wrap">{run.report.inquiry_summary}</p>
        {run.report.missing_information.length > 0 && <p>확인이 필요한 항목 · {run.report.missing_information.join(', ')}</p>}
        {run.report.source_evidence.length > 0 && <div><h4 className="font-semibold">문의 근거</h4><ul className="list-disc pl-5">
          {run.report.source_evidence.map((item, index) => <li key={index}>{item.excerpt}</li>)}
        </ul></div>}
        {run.report.analysis_limits?.some(item => typeof item === 'string') && <div><h4 className="font-semibold">분석 한계</h4>
          <p>{run.report.analysis_limits.filter(item => typeof item === 'string').join(' · ')}</p></div>}
        {run.report.client_questions_draft && <div><h4 className="font-semibold">고객 확인 질문 초안 · 내부 전용</h4>
          <p>{run.report.client_questions_draft.draft.subject}</p>
          <p className="whitespace-pre-wrap">{run.report.client_questions_draft.draft.body}</p>
        </div>}
        {run.report.errors.length > 0 && <p>실행 상태 · {run.report.errors.join(', ')}</p>}
      </>}
    </div>}
  </section>
}
