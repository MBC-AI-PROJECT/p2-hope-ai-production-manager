import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoProject } from '../../mocks/ui-demo/types'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import FormField from '../../shared/ui/FormField'

const columns: DataTableColumn<DemoProject>[] = [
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

function ProjectsPage() {
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const rows = useMemo(() => {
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

  return (
    <FeaturePage
      title="Projects"
      description="프로젝트 목록과 상세 정보의 Desktop UI를 검토합니다. 생성·수정·상태 변경은 서버와 연결되어 있지 않습니다."
      breadcrumb={['Projects']}
      actions={
        <Button type="button" disabled>
          <Plus aria-hidden="true" className="size-4" />
          프로젝트 등록은 API 연결 후 제공
        </Button>
      }
    >
      <Card className="col-span-full p-5">
        <div className="mb-5 grid gap-4 xl:grid-cols-3">
          <FormField
            id="projects-search"
            label="프로젝트 검색"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="프로젝트명, 고객, 유형"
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
              {[...new Set(demoProjects.map((project) => project.statusLabel))].map(
                (status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ),
              )}
            </select>
          </label>
          <div className="flex items-end">
            <p className="text-sm text-muted-text">
              필터 결과 {rows.length}건 · 합성 데이터
            </p>
          </div>
        </div>
        <DataTable
          caption="Frontend UI 시연 프로젝트 목록"
          columns={columns}
          rows={rows}
          getRowKey={(project) => project.key}
          emptyMessage="조건에 맞는 합성 프로젝트가 없습니다."
        />
      </Card>
    </FeaturePage>
  )
}

export default ProjectsPage
