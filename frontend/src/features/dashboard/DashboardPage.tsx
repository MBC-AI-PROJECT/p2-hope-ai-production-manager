import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CircleAlert,
  CircleDollarSign,
  ClipboardCheck,
  FolderKanban,
  Wallet,
} from 'lucide-react'
import { demoAgentRuns, demoApprovals, demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoProject } from '../../mocks/ui-demo/types'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import DemoNotice from '../../shared/ui/DemoNotice'
import FeaturePage from '../../shared/ui/FeaturePage'
import MetricCard from '../../shared/ui/MetricCard'
import PortfolioShowcase from './PortfolioShowcase'
import Step10aAnalysis from './Step10aAnalysis'
import StatePanel from '../../shared/ui/StatePanel'
import StatusLabel from '../../shared/ui/StatusLabel'

const projectColumns: DataTableColumn<DemoProject>[] = [
  {
    key: 'project',
    header: '프로젝트',
    render: (project) => (
      <div>
        <Link
          to={`/projects/${project.key}`}
          className="font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
        >
          {project.title}
        </Link>
        <p className="mt-1 text-xs text-muted-text">{project.clientLabel}</p>
      </div>
    ),
  },
  {
    key: 'status',
    header: '상태',
    render: (project) => (
      <DemoBadge tone={project.statusTone}>{project.statusLabel}</DemoBadge>
    ),
  },
  {
    key: 'due',
    header: '예정일',
    render: (project) => project.dueLabel,
  },
]

function DashboardPage() {
  const [statusFilter, setStatusFilter] = useState('all')
  const projects = useMemo(
    () =>
      demoProjects.filter(
        (project) =>
          statusFilter === 'all' || project.statusLabel === statusFilter,
      ),
    [statusFilter],
  )

  return (
    <FeaturePage
      title="Dashboard"
      description={
        import.meta.env.DEV && import.meta.env.MODE === 'step10a'
          ? '프로젝트와 승인 시연을 확인하고 STEP 10-A 문서 분석 결과를 살펴봅니다.'
          : '샘플 프로젝트 현황과 승인 대기 상태를 확인합니다.'
      }
      showDemoNotice={false}
    >
      <PortfolioShowcase />
      <Step10aAnalysis />
      <DemoNotice />
      <MetricCard
        label="프로젝트 현황"
        value="04"
        helper="합성 목록 · 운영 데이터 아님"
        Icon={FolderKanban}
      />
      <MetricCard
        label="승인 대기"
        value="02"
        helper="사람 확인 예시 · 상태 미연결"
        Icon={ClipboardCheck}
      />
      <MetricCard
        label="확인 지급"
        value="₩4.0M"
        helper="고정 UI 표시값 · 백엔드 미확인"
        Icon={CircleDollarSign}
      />
      <MetricCard
        label="미수 잔액"
        value="미계산"
        helper="Backend 계산 연동 전"
        Icon={Wallet}
      />
      <MetricCard
        label="Agent 실패"
        value="01"
        helper="실패 화면 시연 데이터"
        Icon={CircleAlert}
      />

      <Card className="col-span-full p-5 xl:col-span-7">
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-navigation">
              프로젝트 상태별 현황
            </h3>
            <p className="mt-1 text-sm text-muted-text">
              고정된 UI 시각 예시 · 통계 집계가 아닙니다.
            </p>
          </div>
          <label className="grid gap-1 text-sm font-medium text-text">
            프로젝트 상태 필터
            <select
              aria-label="프로젝트 상태 필터"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <option value="all">전체</option>
              {[...new Set(demoProjects.map((project) => project.statusLabel))].map(
                (status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ),
              )}
            </select>
          </label>
        </div>
        <DataTable
          caption="합성 프로젝트 목록"
          columns={projectColumns}
          rows={projects}
          getRowKey={(project) => project.key}
          emptyMessage="선택한 상태의 합성 프로젝트가 없습니다."
        />
      </Card>

      <Card className="col-span-full p-5 xl:col-span-5">
        <h3 className="text-lg font-semibold text-navigation">
          상태 분포 미리보기
        </h3>
        <p className="mt-1 text-sm text-muted-text">
          막대 길이와 숫자는 합성 UI 예시입니다.
        </p>
        <ul className="mt-5 grid gap-4">
          {[
            { label: '제작 중', count: '02', width: 'w-2/3', tone: 'bg-blue-600' },
            { label: '고객 검토', count: '01', width: 'w-1/3', tone: 'bg-amber-500' },
            { label: '기획 / 납품', count: '01', width: 'w-1/2', tone: 'bg-slate-500' },
          ].map((item) => (
            <li key={item.label}>
              <div className="mb-2 flex justify-between gap-3 text-sm">
                <span className="font-medium text-text">{item.label}</span>
                <span className="text-muted-text">{item.count} · 시연</span>
              </div>
              <div
                role="img"
                aria-label={`${item.label}: 합성 상태 막대 ${item.count}`}
                className="h-2 overflow-hidden rounded-full bg-slate-100"
              >
                <div className={`h-full ${item.width} ${item.tone}`} />
              </div>
            </li>
          ))}
        </ul>
        <Link
          to="/projects"
          className="mt-5 inline-flex min-h-11 items-center font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
        >
          프로젝트 목록 열기
        </Link>
      </Card>

      <Card className="col-span-full p-5 xl:col-span-7">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-navigation">
              승인 대기 목록
            </h3>
            <p className="mt-1 text-sm text-muted-text">
              실제 승인 요청이 아닌 문서 검토 UI 예시입니다.
            </p>
          </div>
          <Link
            to="/approvals"
            className="min-h-11 text-sm font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
          >
            전체 보기
          </Link>
        </div>
        <ul className="grid gap-3">
          {demoApprovals.map((approval) => {
            const project = demoProjects.find(
              (item) => item.key === approval.projectKey,
            )
            return (
              <li
                key={approval.scenarioKey}
                className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-slate-200 p-4"
              >
                <div className="min-w-0">
                  <Link
                    to="/approvals/review"
                    className="font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
                  >
                    {approval.title}
                  </Link>
                  <p className="mt-1 text-sm text-muted-text">
                    {project?.title} · {approval.documentTypeLabel}
                  </p>
                </div>
                <DemoBadge tone="warning">{approval.stateLabel}</DemoBadge>
              </li>
            )
          })}
        </ul>
      </Card>

      <Card className="col-span-full p-5 xl:col-span-5">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-navigation">
              Agent 실행 현황
            </h3>
            <p className="mt-1 text-sm text-muted-text">
              실제 Agent 요청·실행 기록 없음
            </p>
          </div>
          <DemoBadge tone="info">시연 데이터</DemoBadge>
        </div>
        <ul className="grid gap-3">
          {demoAgentRuns.slice(0, 3).map((run) => (
            <li
              key={run.scenarioKey}
              className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3 last:border-0"
            >
              <div>
                <p className="font-medium text-navigation">{run.roleLabel}</p>
                <p className="mt-1 text-xs text-muted-text">{run.resultLabel}</p>
              </div>
              <StatusLabel status={run.status} />
            </li>
          ))}
        </ul>
        <Button
          type="button"
          disabled
          className="mt-4 !bg-slate-200 !text-slate-600 hover:!bg-slate-200"
        >
          Agent 재실행은 API 연동 후 제공
        </Button>
      </Card>

      <section className="col-span-full">
        <StatePanel
          state="waiting_human"
          title="모든 업무 상태는 사람의 확인을 필요로 합니다."
          message="합성 프로젝트 수치와 상태는 운영 데이터가 아니며, 이 화면에서 승인 또는 금액 계산은 실행되지 않습니다."
        />
      </section>
    </FeaturePage>
  )
}

export default DashboardPage
