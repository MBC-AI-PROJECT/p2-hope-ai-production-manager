import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ClipboardCheck,
  FolderKanban,
  Inbox,
  ListTodo,
} from 'lucide-react'
import { demoApprovals, demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoProject } from '../../mocks/ui-demo/types'
import {
  describeProjectReadError,
  projectReadEnabled,
  type ProjectDto,
} from '../../shared/api/projectReadApi'
import { useBackendProjectList } from '../projects/useProjectReadQueries'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import MetricCard from '../../shared/ui/MetricCard'
import Step10aAnalysis from './Step10aAnalysis'
import StatePanel from '../../shared/ui/StatePanel'
import { projectStatusLabel } from '../projects/projectStatusLabel'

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

const backendColumns: DataTableColumn<ProjectDto>[] = [
  {
    key: 'project',
    header: '프로젝트',
    render: (project) => (
      <div>
        <Link
          to={`/projects/${encodeURIComponent(project.project_id)}?source=backend`}
          className="font-semibold text-primary hover:underline"
        >
          {project.title}
        </Link>
        <p className="mt-1 text-xs text-muted-text">
          {project.project_id}
        </p>
      </div>
    ),
  },
  {
    key: 'status',
    header: '상태',
    render: (project) => projectStatusLabel(project.status),
  },
  {
    key: 'revision',
    header: '변경 차수',
    render: (project) => project.revision,
  },
]

function DashboardPage() {
  const [source, setSource] = useState<'mock' | 'backend'>('mock')
  const backendMode = source === 'backend' && projectReadEnabled
  const { health, projects: backendProjects } =
    useBackendProjectList(backendMode)

  const backendRows =
    backendProjects.data?.pages.flatMap((page) => page.items) ?? []

  const backendError =
    health.isError
      ? describeProjectReadError(health.error)
      : backendProjects.isError
        ? describeProjectReadError(backendProjects.error)
        : null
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
      title="오늘의 업무"
      description="새로 들어온 문의와 검토할 문서를 확인하고 프로젝트 업무를 이어가세요."
      showDemoNotice={false}
    >
      <Step10aAnalysis />
      <section aria-label="오늘의 업무 바로가기" className="col-span-full grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Link to="/inbox" className="block focus-visible:outline-2 focus-visible:outline-primary">
          <MetricCard label="신규 문의" value="고객 상담" helper="문의 목록 · 화면 시연" Icon={Inbox} />
        </Link>
        <Link to="/approvals" className="block focus-visible:outline-2 focus-visible:outline-primary">
          <MetricCard label="내 검토 필요" value="승인 검토" helper="검토 목록 · 화면 시연" Icon={ClipboardCheck} />
        </Link>
        <a href="#office-projects" className="block focus-visible:outline-2 focus-visible:outline-primary">
          <MetricCard label="진행 중 프로젝트" value="목록 보기" helper="시연 또는 Backend 조회" Icon={FolderKanban} />
        </a>
        <Link to="/admin/manager" className="block focus-visible:outline-2 focus-visible:outline-primary">
          <MetricCard label="다음 업무" value="업무 지시" helper="AI 업무 미리보기" Icon={ListTodo} />
        </Link>
      </section>

      <Card className="col-span-full p-5">
        <div id="office-projects" className="scroll-mt-24" />
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-navigation">
              프로젝트 현황
            </h3>
            <p className="mt-1 text-sm text-muted-text">
              {backendMode
                ? 'Backend 조회 · DB 저장 합성 데이터 · 읽기 전용'
                : '화면 시연 · 합성 프로젝트'}
            </p>
            {!projectReadEnabled && <p className="mt-1 text-sm text-muted-text">Backend 조회 미연결</p>}
          </div>
          {projectReadEnabled && (
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                aria-pressed={!backendMode}
                className={!backendMode ? '' : '!bg-slate-100 !text-navigation'}
                onClick={() => {
                  setSource('mock')
                  setStatusFilter('all')
                }}
              >
                화면 시연
              </Button>
              <Button
                type="button"
                aria-pressed={backendMode}
                className={backendMode ? '' : '!bg-slate-100 !text-navigation'}
                onClick={() => {
                  setSource('backend')
                  setStatusFilter('all')
                }}
              >
                Backend 조회
              </Button>
            </div>
          )}
          <label className="grid gap-1 text-sm font-medium text-text">
            프로젝트 상태 필터
            <select
              aria-label="프로젝트 상태 필터"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <option value="all">전체</option>
              {(backendMode
                ? [...new Set(backendRows.map((project) => project.status))]
                : [...new Set(demoProjects.map((project) => project.statusLabel))]).map(
                (status) => (
                  <option key={status} value={status}>
                    {backendMode ? projectStatusLabel(status) : status}
                  </option>
                ),
              )}
            </select>
          </label>
        </div>
        {!backendMode ? (
          <DataTable
            caption="합성 프로젝트 목록"
            columns={projectColumns}
            rows={projects}
            getRowKey={(project) => project.key}
            emptyMessage="선택한 상태의 합성 프로젝트가 없습니다."
          />
        ) : backendError ? (
          <StatePanel
            state={backendError.state}
            title={backendError.title}
            message={backendError.message}
          />
        ) : health.isPending || backendProjects.isPending ? (
          <StatePanel
            state="loading"
            message="Backend 프로젝트를 불러오는 중입니다."
          />
        ) : (
          <>
            <p className="mb-3 text-sm text-muted-text">
              Backend 조회 · 불러온 프로젝트 {backendRows.length}건
            </p>
            <DataTable
              caption="Backend 조회 프로젝트 목록"
              columns={backendColumns}
              rows={backendRows.filter(
                (project) =>
                  statusFilter === 'all' || project.status === statusFilter,
              )}
              getRowKey={(project) => project.project_id}
              emptyMessage="조건에 맞는 Backend 프로젝트가 없습니다."
            />
            {backendProjects.hasNextPage && (
              <div className="mt-4 flex justify-center">
                <Button
                  type="button"
                  loading={backendProjects.isFetchingNextPage}
                  onClick={() => {
                    void backendProjects.fetchNextPage()
                  }}
                >
                  다음 프로젝트 불러오기
                </Button>
              </div>
            )}
          </>
        )}
      </Card>

      <Card className="col-span-full p-5 xl:col-span-7">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-navigation">
              내 검토 필요 · 예시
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
                    to={`/approvals/review?id=${encodeURIComponent(approval.scenarioKey)}`}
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

    </FeaturePage>
  )
}

export default DashboardPage
