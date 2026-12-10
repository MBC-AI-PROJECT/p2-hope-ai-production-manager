import { useContext, useEffect, useState, useSyncExternalStore } from 'react'
import Button from '../../shared/ui/Button'
import type { Message } from './officeApi'
import { OfficePMContext } from './officePMContext'
import { officeRunScope, statusLabels, type Run } from './officePMRuns'

const defaultInstruction = '고객 문의를 확인하고 어떤 영상 제작을 원하는지 분석해 줘. 부족한 정보와 고객에게 확인해야 할 질문을 정리해서 나에게 보고해 줘.'

export default function OfficePMCommand({ message }: {message: Message}) {
  const runs = useContext(OfficePMContext)
  if (!runs) throw new Error('Office PM requires an authenticated admin session')
  return <CommandPanel message={message} runs={runs} />
}

function CommandPanel({ message, runs }: {message: Message; runs: NonNullable<React.ContextType<typeof OfficePMContext>>}) {
  const [task, setTask] = useState(defaultInstruction)
  const scope = officeRunScope(message)
  const entries = useSyncExternalStore(runs.subscribe, () => runs.entries(scope))
  const latest = entries.at(-1)
  const phase = latest?.phase
  const blocked = phase !== undefined && phase !== 'finished'
  const enabled = import.meta.env.VITE_OFFICE_PM_ENABLED === '1'

  useEffect(() => {
    if (latest?.phase !== 'waiting' || !enabled) return
    const timer = setTimeout(() => void runs.readRun(scope), 750)
    return () => clearTimeout(timer)
  }, [latest, runs, scope, enabled])

  return <section className="grid min-w-0 content-start gap-3">
    <label className="grid gap-1">관리자 업무 지시
      <textarea rows={5} maxLength={500} className="w-full rounded-input border border-slate-300 bg-white p-3"
        value={task} disabled={blocked} onChange={event => setTask(event.target.value)} />
    </label>
    {!enabled && <p className="text-sm text-muted-text">AI 실행 미연결</p>}
    <Button type="button" disabled={!enabled || blocked || !task.trim() || task.length > 500}
      className="justify-self-start" onClick={() => void runs.start(message, task)}>
      {phase === 'posting' ? '요청 중' : entries.length ? '새 Run 실행' : 'AI 실행'}
    </Button>
    {enabled && phase === 'post-error' && <Button type="button" className="justify-self-start"
      onClick={() => void runs.retryPost(scope)}>기존 요청 다시 확인</Button>}
    {enabled && phase === 'read-error' && <Button type="button" className="justify-self-start"
      onClick={() => void runs.readRun(scope)}>기존 Run 다시 조회</Button>}
    {entries.length > 0 && <div aria-live="polite" className="grid gap-3">
      {[...entries].reverse().map((entry) => <section key={entry.key} className="grid gap-2">
        <h3 className="font-semibold">{entry === latest ? '현재 실행' : '이전 실행 결과'}</h3>
        <p className="whitespace-pre-wrap text-sm text-muted-text">{entry.payload.command}</p>
        {entry.error && <p role="alert">{entry.error}</p>}
        {entry.phase === 'posting' && <p>요청을 보내는 중입니다.</p>}
        {entry.run && <RunReport run={entry.run} />}
      </section>)}
    </div>}
  </section>
}

function RunReport({ run }: {run: Run}) {
  return <div className="grid gap-3 rounded-card border border-slate-200 p-4 [overflow-wrap:anywhere]">
      <h3 className="font-semibold">{statusLabels[run.status]}</h3>
      <p className="text-sm text-muted-text">Run ID · {run.run_id} · {run.source}</p>
      {run.source === 'deterministic_fake' && <p className="text-sm text-muted-text">결정적 테스트 모델 · 내부 업무 보고</p>}
      {run.source === 'openai_live' && <p className="text-sm text-muted-text">OpenAI 실행 · 내부 업무 보고</p>}
      {run.error && <p>업무 실행 결과를 확인할 수 없습니다.</p>}
      {run.report && <>
        <h4 className="font-semibold">PM 업무 보고 · 관리자 내부 전용</h4>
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
    </div>
}
