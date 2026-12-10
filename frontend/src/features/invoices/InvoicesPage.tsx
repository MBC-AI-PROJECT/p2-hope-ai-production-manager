import { Link, useSearchParams } from 'react-router-dom'
import { FileText } from 'lucide-react'
import { demoInvoices, demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoInvoice } from '../../mocks/ui-demo/types'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import StatePanel from '../../shared/ui/StatePanel'

const columns: DataTableColumn<DemoInvoice>[] = [
  {
    key: 'title',
    header: '청구서 화면',
    render: (invoice) => invoice.title,
  },
  {
    key: 'project',
    header: '프로젝트',
    render: (invoice) =>
      demoProjects.find((project) => project.key === invoice.projectKey)?.title ??
      '합성 프로젝트',
  },
  {
    key: 'state',
    header: '상태',
    render: (invoice) => <DemoBadge tone="warning">{invoice.stateLabel}</DemoBadge>,
  },
  {
    key: 'balance',
    header: '잔액 표시',
    render: (invoice) => invoice.balanceLabel,
  },
  {
    key: 'detail',
    header: '상세',
    render: (invoice) => (
      <Link
        to={`/invoices/draft?id=${encodeURIComponent(invoice.scenarioKey)}`}
        className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
      >
        초안 보기
      </Link>
    ),
  },
]

function InvoicesPage() {
  return (
    <FeaturePage
      title="Invoices"
      description="청구서와 지급 원장 화면의 시연용 레이아웃입니다. 발행·청구·결제·지급 확인은 수행하지 않습니다."
      breadcrumb={['Invoices']}
    >
      <Card className="col-span-full p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-navigation">청구서 목록</h3>
            <p className="mt-1 text-sm text-muted-text">
              표시 금액·상태는 모두 고정 합성 예시이며 공식 장부가 아닙니다.
            </p>
          </div>
          <Button type="button" disabled>
            청구서 발행은 비활성화
          </Button>
        </div>
        <DataTable
          caption="합성 청구서 UI 목록"
          columns={columns}
          rows={demoInvoices}
          getRowKey={(invoice) => invoice.scenarioKey}
          emptyMessage="청구서 시연 자료가 없습니다."
        />
      </Card>
      <section className="col-span-full grid gap-6 xl:grid-cols-2">
        <StatePanel
          state="blocked"
          title="실제 청구 및 결제 기능은 차단되어 있습니다."
          message="P0에서는 실제 청구, 금융 거래, 지급 확인 또는 세금계산서 발행을 수행하지 않습니다."
        />
        <StatePanel
          state="waiting_human"
          title="잔액은 Backend에서 계산해야 합니다."
          message="확인된 지급만 반영하고 중복 지급을 방지하는 API 연결이 필요합니다."
        />
      </section>
    </FeaturePage>
  )
}

export default InvoicesPage

export function InvoiceDraftPage() {
  const [params] = useSearchParams()
  const invoice = demoInvoices.find((item) => item.scenarioKey === params.get('id'))
  const project = demoProjects.find((item) => item.key === invoice?.projectKey)

  if (!invoice || !project) {
    return (
      <FeaturePage
        title="Invoice Draft"
        description="청구서 초안 화면 예시를 찾을 수 없습니다."
        breadcrumb={['Invoices', 'Draft']}
      >
        <section className="col-span-full">
          <StatePanel
            state="empty"
            title="선택한 청구서를 찾을 수 없습니다."
            message="청구서 목록으로 돌아가세요."
          />
        </section>
      </FeaturePage>
    )
  }

  return (
    <FeaturePage
      title="Invoice Draft"
      description={`${invoice.title} · ${project.title} · Backend 미연결`}
      breadcrumb={['Invoices', 'Draft']}
      actions={<DemoBadge tone="warning">DRAFT · UI MOCK</DemoBadge>}
    >
      <Card className="col-span-full p-5 xl:col-span-7">
        <h3 className="text-lg font-semibold text-navigation">청구서 초안</h3>
        <dl className="mt-4 grid gap-4 border-t border-slate-200 pt-4 sm:grid-cols-2">
          <div>
            <dt className="text-sm font-medium text-muted-text">프로젝트</dt>
            <dd className="mt-1 text-text">{project.title}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">문서 버전</dt>
            <dd className="mt-1 text-text">{invoice.versionLabel}</dd>
            <dt className="mt-2 text-sm text-muted-text">청구서 ID · 프로젝트 ID</dt>
            <dd className="break-words text-text">{invoice.scenarioKey} · {project.key}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">계약 총액</dt>
            <dd className="mt-1 text-text">{invoice.contractTotalLabel}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">확인 지급</dt>
            <dd className="mt-1 text-text">{invoice.confirmedPaymentsLabel}</dd>
          </div>
          <div className="sm:col-span-2">
            <dt className="text-sm font-medium text-muted-text">청구 잔액</dt>
            <dd className="mt-1 font-semibold text-navigation">
              {invoice.balanceLabel}
            </dd>
          </div>
        </dl>
        <p className="mt-4 rounded-card bg-amber-50 p-3 text-sm leading-5 text-amber-950">
          모든 표시값은 합성 UI 예시이며, 계약 총액·확인 지급·잔액을 계산하거나
          공식 청구서로 사용하지 않습니다.
        </p>
      </Card>

      <Card className="col-span-full p-5 xl:col-span-5">
        <h3 className="text-lg font-semibold text-navigation">지급 원장 미리보기</h3>
        <ul className="mt-4 grid gap-3">
          {invoice.ledger.map((entry) => (
            <li
              key={entry.label}
              className="rounded-card border border-slate-200 p-4"
            >
              <p className="font-medium text-navigation">{entry.label}</p>
              <p className="mt-1 text-sm text-text">{entry.amountLabel}</p>
              <p className="mt-1 text-xs text-muted-text">{entry.stateLabel}</p>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-sm text-muted-text">
          실제 지급 기록 또는 은행 거래와 연결되어 있지 않습니다.
        </p>
      </Card>

      <section className="col-span-full">
        <div
          role="region"
          aria-label="DRAFT UI MOCK 출력 미리보기"
          className="relative overflow-hidden rounded-card border-2 border-dashed border-slate-300 bg-white p-8"
        >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 flex items-center justify-center overflow-hidden"
          >
            <span className="rotate-[-20deg] text-5xl font-black tracking-widest text-slate-100">
              DRAFT · UI MOCK
            </span>
          </div>
          <div className="relative">
            <div className="flex items-center justify-between gap-3">
              <FileText aria-hidden="true" className="size-8 text-slate-500" />
              <DemoBadge tone="warning">발행되지 않은 시연 화면</DemoBadge>
            </div>
            <h3 className="mt-6 text-2xl font-bold text-navigation">
              INVOICE PREVIEW
            </h3>
            <p className="mt-2 text-muted-text">{project.title}</p>
            <p className="mt-8 border-t border-slate-200 pt-4 text-sm text-muted-text">
              문서 출력 기능은 비활성화되어 있습니다. UI MOCK 표시는 유지됩니다.
            </p>
          </div>
        </div>
        <Button
          type="button"
          disabled
          className="mt-4 !bg-slate-200 !text-slate-600 hover:!bg-slate-200"
        >
          인쇄 / PDF 내보내기 비활성화
        </Button>
      </section>
      <div className="col-span-full">
        <Link
          to="/invoices"
          className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
        >
          청구서 목록으로
        </Link>
      </div>
    </FeaturePage>
  )
}
