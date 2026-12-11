import { useContext, useEffect, useState, useSyncExternalStore } from 'react'
import Button from '../../shared/ui/Button'
import type { Message } from './officeApi'
import { OfficePMContext } from './officePMContext'
import { officeRunScope, statusLabels, type Run } from './officePMRuns'

const defaultInstruction = '고객 문의를 확인하고 어떤 영상 제작을 원하는지 분석해 줘. 부족한 정보와 고객에게 확인해야 할 질문을 정리해서 나에게 보고해 줘.'

const reportFieldLabels = new Map([
  ['video_type', '영상 유형'],
  ['shoot_date', '촬영 일정'],
  ['delivery_date', '납품 일정'],
  ['budget_krw', '예산'],
  ['deliverable_spec', '납품 규격'],
  ['location_label', '촬영 장소'],
])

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

  return (
    <section className="editorial-stack pm-command" aria-label="관리자 업무 지시와 실행 결과">
      {latest && (
        <div aria-live="polite" className="editorial-stack">
          <section className="editorial-stack">
            <div className="pm-instruction">
              <h2>현재 실행 · 관리자 업무 지시</h2>
              <p>{latest.payload.command}</p>
            </div>
            {latest.error && <p role="alert" className="editorial-alert">{latest.error}</p>}
            {phase === 'posting' && <p role="status">요청을 보내는 중입니다.</p>}
            {(phase === 'waiting' || phase === 'reading') && (
              <p role="status">실행 결과를 확인하는 중입니다.</p>
            )}
            {latest.run && <RunReport run={latest.run} />}
          </section>
        </div>
      )}

      {enabled && phase === 'post-error' && <div className="editorial-recovery">
        <p>접수 여부를 확인하려면 기존 요청을 다시 확인하세요.</p>
        <Button className="editorial-button-quiet" onClick={() => void runs.retryPost(scope)}>기존 요청 다시 확인</Button>
      </div>}
      {enabled && phase === 'read-error' && <div className="editorial-recovery">
        <p>진행 상태를 보려면 같은 Run을 다시 조회하세요.</p>
        <Button className="editorial-button-quiet" onClick={() => void runs.readRun(scope)}>기존 Run 다시 조회</Button>
      </div>}

      <div className="pm-composer">
        <label>다음 업무 지시
          <textarea rows={2} maxLength={500} className="editorial-field" placeholder="다음 업무 지시를 입력하세요."
            value={task} disabled={blocked} onChange={event => setTask(event.target.value)} />
        </label>
        <Button type="button" disabled={!enabled || blocked || !task.trim() || task.length > 500}
          onClick={() => void runs.start(message, task)}>
          {phase === 'posting' ? '요청 중' : entries.length ? '새 Run 실행' : 'AI 실행'}
        </Button>
      </div>
      {!enabled && <p className="editorial-meta">AI 실행 미연결</p>}

      {entries.length > 1 && (
        <section className="editorial-stack pm-history" aria-label="이전 실행 결과">
          <h2>이전 실행 결과</h2>
          {entries.slice(0, -1).reverse().map(entry => (
            <details key={entry.key} className="editorial-details">
              <summary>{entry.run ? statusLabels[entry.run.status] + ' · ' + entry.run.run_id : '요청 오류'}</summary>
              <div className="editorial-stack">
                <div className="pm-instruction">
                  <h3>관리자 / 업무 지시</h3>
                  <p>{entry.payload.command}</p>
                </div>
                {entry.error && <p className="editorial-alert">{entry.error}</p>}
                {entry.run && <RunReport run={entry.run} />}
              </div>
            </details>
          ))}
        </section>
      )}
    </section>
  )
}

function RunReport({ run }: { run: Run }) {
  const report = run.report
  const needsReview = run.status === 'REVIEW_REQUIRED'
  const hasError = run.status === 'BLOCKED' || run.status === 'UNSUPPORTED' || run.status === 'OUTCOME_UNKNOWN'
  const limits = report?.analysis_limits?.filter(item => typeof item === 'string')

  return (
    <section className="editorial-stack pm-report">
      <div className="editorial-card-heading">
        <h3><span className="editorial-initial" aria-hidden="true">PM</span> AI PM / 내부 검토용 보고서</h3>
        <div className="editorial-actions">
          {run.source === 'deterministic_fake' && <span className="editorial-meta">테스트 모델</span>}
          <span className={needsReview || hasError ? 'editorial-badge editorial-badge-warm' : 'editorial-badge'}>{statusLabels[run.status]}</span>
        </div>
      </div>
      {run.error && <p role="alert" className="editorial-alert">업무 실행 결과를 확인할 수 없습니다.</p>}
      {hasError && report?.errors.includes('MODEL_AUTHENTICATION_FAILED') &&
        <p role="alert" className="editorial-alert">AI 모델 인증에 실패했습니다. 서버의 OpenAI 인증 설정을 확인해 주세요.</p>}
      {needsReview && report && (
        <div className="pm-report-grid">
          <div>
            <h4>파악한 내용</h4>
            <p className="whitespace-pre-wrap">{report.inquiry_summary || '제공된 요약이 없습니다.'}</p>
          </div>
          <div>
            <h4>확인할 항목</h4>
            <p>{report.missing_information.length ? report.missing_information.map(field => reportFieldLabels.get(field) ?? field).join(' · ') : '기록된 확인 항목이 없습니다.'}</p>
            {needsReview && <p className="editorial-meta">외부 전달 전 사람이 최종 검토합니다.</p>}
          </div>
        </div>
      )}
      <details className="editorial-details">
        <summary>Run ID · {run.run_id}</summary>
        <div className="editorial-stack">
          <p className="editorial-meta">실행 소스 · {run.source === 'deterministic_fake' ? '결정적 테스트 모델' : run.source === 'openai_live' ? 'OpenAI 실행' : '미실행'}</p>
          {report && report.source_evidence.length > 0 && <div><h4>문의 근거</h4>
            <ul className="list-disc pl-5">{report.source_evidence.map((item, index) => <li key={index}>{item.source_type === 'office_project_requirements' ? '고객 입력 폼' : '문의 원문'} · {reportFieldLabels.get(item.field) ?? item.field} · {item.excerpt}</li>)}</ul>
          </div>}
          {limits && limits.length > 0 && <div><h4>분석 한계</h4><p>{limits.join(' · ')}</p></div>}
          {report?.client_questions_draft && <div><h4>고객 확인 질문 초안 · 내부 전용</h4>
            <p>{report.client_questions_draft.draft.subject}</p>
            <p className="whitespace-pre-wrap">{report.client_questions_draft.draft.body}</p>
          </div>}
        </div>
      </details>
      {report && report.errors.length > 0 && <p role="alert" className="editorial-alert">실행 상태 · {report.errors.join(' · ')}</p>}
    </section>
  )
}
