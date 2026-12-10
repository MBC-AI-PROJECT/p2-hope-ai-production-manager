import { projectStatusLabel } from './projectStatusLabel'
import { useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoProject } from '../../mocks/ui-demo/types'
import {
  describeProjectReadError,
  projectReadEnabled,
  type ProjectDto,
  type ProjectStatus,
} from '../../shared/api/projectReadApi'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import FormField from '../../shared/ui/FormField'
import StatePanel from '../../shared/ui/StatePanel'
import { usesBackendProjectData } from './projectReadMode'
import { useBackendProjectList } from './useProjectReadQueries'

const mockColumns: DataTableColumn<DemoProject>[] = [
  {
    key: 'name',
    header: '프로젝트',
    render: (project) => (
      <div>
        <Link
          to={`/projects/${project.key}`}
          className="font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
        >
          {project.title}
        </Link>
        <p className="mt-1 text-xs text-muted-text">{project.categoryLabel}</p>
      </div>
    ),
  },
  {
    key: 'client',
    header: '고객',
    render: (project) => project.clientLabel,
  },
  {
    key: 'status',
    header: '상태',
    render: (project) => (
      <DemoBadge tone={project.statusTone}>{project.statusLabel}</DemoBadge>
    ),
  },
  {
    key: 'owner',
    header: '담당',
    render: (project) => project.ownerLabel,
  },
  {
    key: 'due',
    header: '예정일',
    render: (project) => project.dueLabel,
  },
  {
    key: 'detail',
    header: '상세',
    render: (project) => (
      <Link
        to={`/projects/${project.key}`}
        className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
      >
        열기
      </Link>
    ),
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
          className="font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
        >
          {project.title}
        </Link>
        <p className="mt-1 text-xs text-muted-text">{project.project_id}</p>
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
    header: 'Revision',
    render: (project) => project.revision,
  },
  {
    key: 'detail',
    header: '상세',
    render: (project) => (
      <Link
        to={`/projects/${encodeURIComponent(project.project_id)}?source=backend`}
        className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
      >
        열기
      </Link>
    ),
  },
]

const backendStatuses: ProjectStatus[] = [
  'inquiry',
  'needs_info',
  'planning',
  'estimating',
  'review_blocked',
  'awaiting_internal_approval',
  'awaiting_client',
  'clarification_required',
  'on_hold',
  'cancelled',
  'confirmed',
  'in_production',
  'delivered',
  'invoicing',
  'awaiting_payment',
  'closed',
]

function ProjectsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const mode = usesBackendProjectData(searchParams) ? 'backend' : 'mock'
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const { health, projects } = useBackendProjectList(mode === 'backend')

  function setMode(source: 'mock' | 'backend') {
    if (source === mode) return
    const next = new URLSearchParams(searchParams)
    if (source === 'backend') {
      next.set('source', 'backend')
    } else {
      next.delete('source')
    }
    setStatusFilter('all')
    setSearchParams(next)
  }

  const mockRows = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase()
    return demoProjects.filter((project) => {
      const matchesQuery =
        !normalizedQuery ||
        `${project.title} ${project.clientLabel} ${project.categoryLabel}`
          .toLocaleLowerCase()
          .includes(normalizedQuery)
      const matchesStatus =
        statusFilter === 'all' || project.statusLabel === statusFilter
      return matchesQuery && matchesStatus
    })
  }, [query, statusFilter])
  const backendRows = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase()
    const allProjects = projects.data?.pages.flatMap((page) => page.items) ?? []

    return allProjects.filter((project) => {
      const matchesQuery =
        !normalizedQuery ||
        `${project.title} ${project.project_id} ${projectStatusLabel(project.status)}`
          .toLocaleLowerCase()
          .includes(normalizedQuery)
      const matchesStatus =
        statusFilter === 'all' || project.status === statusFilter
      return matchesQuery && matchesStatus
    })
  }, [projects.data, query, statusFilter])
  const healthError =
    health.isError ? describeProjectReadError(health.error) : null
  const projectsError =
    projects.isError ? describeProjectReadError(projects.error) : null

  const errorPanel = (error: typeof healthError) =>
    error && (
      <StatePanel
        state={error.state}
        title={error.title}
        message={error.message}
      />
    )

  if (searchParams.get('source') === 'backend' && !projectReadEnabled) {
    return <FeaturePage title="프로젝트" description="Backend 조회 미연결" showDemoNotice={false}>
      <StatePanel state="blocked" title="Backend 조회가 활성화되지 않았습니다." message="Reader 연결 설정을 확인해 주세요." />
    </FeaturePage>
  }

  return (
    <FeaturePage
      title="프로젝트"
      description={
        mode === 'mock'
          ? '프로젝트 목록과 상세 정보의 Desktop UI를 검토합니다. 생성·수정·상태 변경은 서버와 연결되어 있지 않습니다.'
          : 'Backend 조회 · 합성 데이터입니다. 읽기 전용이며 생성·수정·상태 변경은 사용할 수 없습니다.'
      }
      breadcrumb={['Projects']}
      showDemoNotice={mode === 'mock'}
      actions={
        <>
          {projectReadEnabled && (
            <>
              <Button
                type="button"
                aria-pressed={mode === 'mock'}
                className={
                  mode === 'mock'
                    ? ''
                    : '!bg-slate-100 !text-navigation hover:!bg-slate-200'
                }
                onClick={() => setMode('mock')}
              >
                UI MOCK
              </Button>
              <Button
                type="button"
                aria-pressed={mode === 'backend'}
                className={
                  mode === 'backend'
                    ? ''
                    : '!bg-slate-100 !text-navigation hover:!bg-slate-200'
                }
                onClick={() => setMode('backend')}
              >
                Backend 조회
              </Button>
            </>
          )}
          <Button type="button" disabled>
            <Plus aria-hidden="true" className="size-4" />
            프로젝트 등록 비활성화
          </Button>
        </>
      }
    >
      <Card className="col-span-full p-5">
        <div className="mb-5 grid gap-4 xl:grid-cols-3">
          <FormField
            id="projects-search"
            label="프로젝트 검색"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={
              mode === 'mock'
                ? '프로젝트명, 고객, 유형'
                : '프로젝트명, 프로젝트 ID, 상태'
            }
          />
          <label className="grid content-start gap-2 font-medium text-text">
            상태 필터
            <select
              aria-label="프로젝트 상태 필터"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <option value="all">전체 상태</option>
              {(mode === 'mock'
                ? [...new Set(demoProjects.map((project) => project.statusLabel))]
                : backendStatuses
              ).map((status) => (
                <option key={status} value={status}>
                  {mode === 'backend' ? projectStatusLabel(status) : status}
                </option>
              ))}
            </select>
          </label>
          <div className="flex items-end">
            <p className="text-sm text-muted-text">
              {mode === 'mock'
                ? `필터 결과 ${mockRows.length}건 · 합성 데이터`
                : `표시 ${backendRows.length}건 · Backend 합성 데이터`}
            </p>
          </div>
        </div>
        {mode === 'mock' ? (
          <DataTable
            caption="Frontend UI 시연 프로젝트 목록"
            columns={mockColumns}
            rows={mockRows}
            getRowKey={(project) => project.key}
            emptyMessage="조건에 맞는 합성 프로젝트가 없습니다."
          />
        ) : health.isPending ? (
          <StatePanel state="loading" message="Backend 상태를 확인하는 중입니다." />
        ) : healthError ? (
          errorPanel(healthError)
        ) : projects.isPending ? (
          <StatePanel state="loading" message="프로젝트 목록을 불러오는 중입니다." />
        ) : projectsError && !projects.data ? (
          errorPanel(projectsError)
        ) : (
          <>
            <DataTable
              caption="Backend 조회 합성 프로젝트 목록"
              columns={backendColumns}
              rows={backendRows}
              getRowKey={(project) => project.project_id}
              emptyMessage={
                projects.hasNextPage
                  ? '현재 불러온 페이지에서 조건에 맞는 프로젝트가 없습니다.'
                  : 'Backend 조회 결과가 없습니다.'
              }
            />
            {projects.isFetchNextPageError && errorPanel(projectsError)}
            {projects.hasNextPage && (
              <div className="mt-4 flex justify-center">
                <Button
                  type="button"
                  loading={projects.isFetchingNextPage}
                  onClick={() => {
                    void projects.fetchNextPage()
                  }}
                >
                  {projects.isFetchNextPageError ? '다음 페이지 다시 시도' : '다음 프로젝트 불러오기'}
                </Button>
              </div>
            )}
          </>
        )}
      </Card>
    </FeaturePage>
  )
}

export default ProjectsPage
