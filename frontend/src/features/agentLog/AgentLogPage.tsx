import { useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { RotateCcw } from 'lucide-react'
import { demoAgentRuns, demoProjects } from '../../mocks/ui-demo/demoData'
import type { AgentExecutionStatus } from '../../shared/ui/StatusLabel'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import ConfirmDialog from '../../shared/ui/ConfirmDialog'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import StatePanel from '../../shared/ui/StatePanel'
import StatusLabel from '../../shared/ui/StatusLabel'

const statusOptions: { value: 'all' | AgentExecutionStatus; label: string }[] = [
  { value: 'all', label: '전체 상태' },
  { value: 'queued', label: 'Queued' },
  { value: 'running', label: 'Running' },
  { value: 'waiting_human', label: 'Waiting for human' },
  { value: 'succeeded', label: 'Succeeded' },
  { value: 'failed', label: 'Failed' },
  { value: 'cancelled', label: 'Cancelled' },
]

const columns: DataTableColumn<(typeof demoAgentRuns)[number]>[] = [
  {
    key: 'role',
    header: 'Agent 직무',
    render: (run) => run.roleLabel,
  },
  {
    key: 'status',
    header: '상태',
    render: (run) => <StatusLabel status={run.status} />,
  },
  {
    key: 'project',
    header: '프로젝트',
    render: (run) =>
      demoProjects.find((project) => project.key === run.projectKey)?.title ??
      '합성 프로젝트',
  },
  {
    key: 'time',
    header: '시작 시각',
    render: (run) => run.startedLabel,
  },
  {
    key: 'action',
    header: '상세',
    render: (run) => (
      <Link
        to={`/agent-log/details?id=${encodeURIComponent(run.scenarioKey)}`}
        className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
      >
        상세 보기
      </Link>
    ),
  },
]

function AgentLogPage() {
  const [statusFilter, setStatusFilter] = useState<'all' | AgentExecutionStatus>(
    'all',
  )
  const rows = useMemo(
    () =>
      demoAgentRuns.filter(
        (run) => statusFilter === 'all' || run.status === statusFilter,
      ),
    [statusFilter],
  )

  return (
    <FeaturePage
      title="Agent Logs"
      description="Agent 실행 상태와 단계별 오류 표시를 검토합니다. 목록은 UI 시나리오이며 실제 실행 기록이나 산출물을 포함하지 않습니다."
      breadcrumb={['Agent Logs']}
    >
      <Link to="/agent-log/reader-preflight" className="col-span-full underline">
        Reader Preflight · PRJ-001 연결 확인
      </Link>
      <Card className="col-span-full p-5">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
          <label className="grid gap-2 font-medium text-text">
            실행 상태 필터
            <select
              aria-label="Agent 실행 상태 필터"
              value={statusFilter}
              onChange={(event) =>
                setStatusFilter(event.target.value as 'all' | AgentExecutionStatus)
              }
              className="min-h-11 min-w-64 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              {statusOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <DemoBadge tone="info">실제 Agent 호출 없음</DemoBadge>
        </div>
        <DataTable
          caption="합성 Agent 실행 상태 목록"
          columns={columns}
          rows={rows}
          getRowKey={(run) => run.scenarioKey}
          emptyMessage="선택한 상태의 시연 자료가 없습니다."
        />
      </Card>
      <section className="col-span-full">
        <StatePanel
          state="blocked"
          title="재실행 요청은 전송되지 않습니다."
          message="권한·중복 실행 방지·실행 로그를 보장하는 승인된 Backend API가 연결되지 않았습니다."
        />
      </section>
    </FeaturePage>
  )
}

export default AgentLogPage

export function AgentRunDetailPage() {
  const [params, setParams] = useSearchParams()
  const selectedKey = params.get('id') ?? ''
  const [retryDialogOpen, setRetryDialogOpen] = useState(false)
  const [notice, setNotice] = useState('')
  const run = demoAgentRuns.find((item) => item.scenarioKey === selectedKey)
  const project = run
    ? demoProjects.find((item) => item.key === run.projectKey)
    : undefined

  function confirmRetryPreview() {
    setRetryDialogOpen(false)
    setNotice(
      'UI MOCK: 재시도 확인 화면만 표시했습니다. 실제 Agent 재실행 요청은 전송되지 않았습니다.',
    )
  }

  return (
    <FeaturePage
      title="Agent Run Detail"
      description="실행 상세와 단계별 타임라인의 UI 시연입니다. Run ID, 요청 로그와 산출물 참조는 연결되지 않았습니다."
      breadcrumb={['Agent Logs', 'Detail']}
    >
      {!run || !project ? (
        <section className="col-span-full">
          <StatePanel
            state="empty"
            title="표시할 실행 시나리오가 없습니다."
            message="Agent Logs 목록에서 확인할 상태를 선택하세요."
          />
        </section>
      ) : (
        <>
          <Card className="col-span-full p-5">
            <div className="grid gap-4 xl:grid-cols-2">
              <label className="grid gap-2 font-medium text-text">
                실행 상태 시나리오
                <select
                  aria-label="실행 상태 시나리오 선택"
                  value={selectedKey}
                  onChange={(event) => {
                    setParams({ id: event.target.value })
                    setNotice('')
                  }}
                  className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                >
                  {demoAgentRuns.map((item) => (
                    <option key={item.scenarioKey} value={item.scenarioKey}>
                      {item.roleLabel} — {item.status}
                    </option>
                  ))}
                </select>
              </label>
              <div className="flex flex-wrap items-end gap-3">
                <StatusLabel status={run.status} />
                <Button
                  type="button"
                  onClick={() => setRetryDialogOpen(true)}
                  className="!bg-slate-100 !text-navigation hover:!bg-slate-200"
                >
                  <RotateCcw aria-hidden="true" className="size-4" />
                  재시도 확인 미리보기
                </Button>
              </div>
            </div>
          </Card>

          <Card className="col-span-full p-5 xl:col-span-5">
            <h3 className="text-lg font-semibold text-navigation">실행 정보</h3>
            <dl className="mt-4 grid gap-4 border-t border-slate-200 pt-4">
              <div>
                <dt className="text-sm font-medium text-muted-text">Agent 직무</dt>
                <dd className="mt-1 text-text">{run.roleLabel}<span className="block">{run.scenarioKey} · {project.key}</span></dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-muted-text">프로젝트</dt>
                <dd className="mt-1">
                  <Link
                    to={`/projects/${project.key}`}
                    className="font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
                  >
                    {project.title}
                  </Link>
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-muted-text">시작 시각</dt>
                <dd className="mt-1 text-text">{run.startedLabel}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-muted-text">실행 시간</dt>
                <dd className="mt-1 text-text">{run.durationLabel}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-muted-text">산출물 참조</dt>
                <dd className="mt-1 text-text">{run.artifactLabel}</dd>
              </div>
            </dl>
            {run.errorMessage && (
              <div className="mt-5">
                <StatePanel
                  state="error"
                  title="오류 상태 미리보기"
                  message={run.errorMessage}
                />
              </div>
            )}
            {notice && (
              <p role="status" className="mt-4 text-sm text-muted-text">
                {notice}
              </p>
            )}
          </Card>

          <Card className="col-span-full p-5 xl:col-span-7">
            <h3 className="text-lg font-semibold text-navigation">
              단계별 타임라인
            </h3>
            <ol className="mt-5 grid gap-4">
              {run.timeline.map((step, index) => (
                <li
                  key={step.label}
                  className="flex items-start gap-3 rounded-card border border-slate-200 p-4"
                >
                  <span
                    className={[
                      'flex size-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold',
                      step.state === 'error'
                        ? 'bg-red-100 text-red-800'
                        : step.state === 'done'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-amber-100 text-amber-900',
                    ].join(' ')}
                  >
                    {index + 1}
                  </span>
                  <div>
                    <p className="font-medium text-navigation">{step.label}</p>
                    <p className="mt-1 text-sm text-muted-text">
                      {step.state === 'done'
                        ? '시연 완료 표시'
                        : step.state === 'error'
                          ? '오류 미리보기'
                          : '사람 확인 또는 후속 단계 대기'}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
            <p className="mt-4 text-sm text-muted-text">
              {run.resultLabel} · 실제 Agent 출력이 아닙니다.
            </p>
          </Card>
        </>
      )}
      <ConfirmDialog
        open={retryDialogOpen}
        title="Agent 재시도 미리보기"
        description="시연 확인을 눌러도 실제 Agent 재실행 요청은 전송되지 않습니다."
        confirmLabel="시연 확인"
        onCancel={() => setRetryDialogOpen(false)}
        onConfirm={confirmRetryPreview}
      />
    </FeaturePage>
  )
}
