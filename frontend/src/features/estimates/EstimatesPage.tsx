import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { CirclePlus } from 'lucide-react'
import { demoEstimates, demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoEstimate } from '../../mocks/ui-demo/types'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'

const columns: DataTableColumn<DemoEstimate>[] = [
  {
    key: 'project',
    header: '프로젝트',
    render: (estimate) =>
      demoProjects.find((project) => project.key === estimate.projectKey)?.title ??
      '합성 프로젝트',
  },
  {
    key: 'version',
    header: '버전',
    render: (estimate) => estimate.revisionLabel,
  },
  {
    key: 'total',
    header: '금액 표시',
    render: (estimate) => (
      <span className="font-medium text-navigation">{estimate.totalLabel}</span>
    ),
  },
  {
    key: 'validation',
    header: '검증',
    render: (estimate) => (
      <DemoBadge tone="warning">{estimate.validationLabel}</DemoBadge>
    ),
  },
  {
    key: 'action',
    header: '상세',
    render: (estimate) => (
      <Link
        to={`/estimates/${estimate.scenarioKey}`}
        className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
      >
        상세 보기
      </Link>
    ),
  },
]

function EstimatesPage() {
  const [projectFilter, setProjectFilter] = useState('all')
  const rows = useMemo(
    () =>
      demoEstimates.filter(
        (estimate) =>
          projectFilter === 'all' || estimate.projectKey === projectFilter,
      ),
    [projectFilter],
  )

  return (
    <FeaturePage
      title="Estimates"
      description="견적 초안·항목 편집 UI를 확인합니다. 단가와 합계는 Backend가 계산하며 이 화면은 실제 금액을 계산하거나 저장하지 않습니다."
      breadcrumb={['Estimates']}
      actions={
        <Button type="button" disabled>
          <CirclePlus aria-hidden="true" className="size-4" />
          견적 생성은 API 연결 후 제공
        </Button>
      }
    >
      <Card className="col-span-full p-5">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
          <label className="grid gap-2 font-medium text-text">
            프로젝트 선택
            <select
              aria-label="견적 프로젝트 필터"
              value={projectFilter}
              onChange={(event) => setProjectFilter(event.target.value)}
              className="min-h-11 min-w-64 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <option value="all">전체 프로젝트</option>
              {demoProjects.map((project) => (
                <option key={project.key} value={project.key}>
                  {project.title}
                </option>
              ))}
            </select>
          </label>
          <p className="text-sm text-muted-text">
            샘플 견적 {rows.length}건 · 단가 및 금액은 합성 표시
          </p>
        </div>
        <DataTable
          caption="합성 견적 화면 목록"
          columns={columns}
          rows={rows}
          getRowKey={(estimate) => estimate.scenarioKey}
          emptyMessage="선택한 프로젝트의 견적 시연 자료가 없습니다."
        />
      </Card>
      <section className="col-span-full">
        <Card className="p-5">
          <h3 className="font-semibold text-navigation">견적 데이터 경계</h3>
          <p className="mt-2 leading-6 text-muted-text">
            화면의 고정 표시값은 합성 데이터입니다. 승인된 단가표, 수량 계산,
            서버 검증, 문서 버전 및 저장 기능은 API Contract 공동 검토 후 연결해야
            합니다.
          </p>
        </Card>
      </section>
    </FeaturePage>
  )
}

export default EstimatesPage
