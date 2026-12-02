import { useState } from 'react'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import ConfirmDialog from '../../shared/ui/ConfirmDialog'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import FormField from '../../shared/ui/FormField'
import StatePanel from '../../shared/ui/StatePanel'
import StatusLabel, {
  type AgentExecutionStatus,
} from '../../shared/ui/StatusLabel'

type PreviewRow = {
  label: string
}

const previewStatuses: AgentExecutionStatus[] = [
  'queued',
  'running',
  'waiting_human',
  'succeeded',
  'failed',
  'cancelled',
]

const previewColumns: DataTableColumn<PreviewRow>[] = [
  {
    key: 'label',
    header: 'Preview column',
    render: (row) => row.label,
  },
]

function DashboardPage() {
  const [dialogOpen, setDialogOpen] = useState(false)

  return (
    <div className="grid grid-cols-4 gap-4 p-4 sm:p-6 lg:grid-cols-8 xl:grid-cols-12">
      <section aria-labelledby="dashboard-title" className="col-span-full">
        <p className="mb-2 text-sm font-semibold tracking-wide text-primary">
          FRONTEND INITIAL SETUP
        </p>
        <h2
          id="dashboard-title"
          className="text-2xl font-bold tracking-tight text-navigation sm:text-3xl"
        >
          HOPE AI PRODUCTION MANAGER
        </h2>
        <p className="mt-3 max-w-3xl leading-7 text-muted-text">
          Dashboard 업무 데이터 연결 예정 상태입니다. 현재 실제 프로젝트 수,
          승인 대기 수, 금액 또는 Agent 실행 데이터는 표시하지 않습니다.
        </p>
      </section>

      <section
        aria-labelledby="connection-state-title"
        className="col-span-full xl:col-span-8"
      >
        <Card className="h-full p-5 sm:p-6">
          <h3
            id="connection-state-title"
            className="mb-4 text-lg font-semibold text-navigation"
          >
            Dashboard data connection
          </h3>
          <StatePanel
            state="empty"
            title="데이터 연결 전"
            message="승인된 API Contract와 Mock 기준이 준비되면 Dashboard 데이터를 연결합니다."
          />
        </Card>
      </section>

      <details className="col-span-full rounded-card border border-slate-200 bg-surface p-5 shadow-sm sm:p-6">
        <summary className="min-h-11 cursor-pointer py-2 font-semibold text-navigation focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary">
          공통 UI 컴포넌트 미리보기 (실제 업무 데이터 아님)
        </summary>
        <div className="mt-5 grid grid-cols-4 gap-4 lg:grid-cols-8 xl:grid-cols-12">
          <section
            aria-labelledby="state-panel-preview"
            className="col-span-full"
          >
            <h3
              id="state-panel-preview"
              className="mb-3 font-semibold text-navigation"
            >
              StatePanel states · preview only
            </h3>
            <div className="grid gap-3 lg:grid-cols-3">
              <StatePanel state="loading" message="Loading preview" />
              <StatePanel
                state="empty"
                title="Empty preview"
                message="표시할 미리보기 데이터가 없습니다."
              />
              <StatePanel
                state="error"
                title="Error preview"
                message="컴포넌트 시각 예시이며 실제 오류가 아닙니다."
              />
            </div>
            <div className="mt-3">
              <StatePanel state="content">
                <p className="rounded-card border border-slate-200 p-4 text-text">
                  Content state preview
                </p>
              </StatePanel>
            </div>
          </section>

          <section
            aria-labelledby="status-preview"
            className="col-span-full"
          >
            <h3
              id="status-preview"
              className="mb-3 font-semibold text-navigation"
            >
              Agent status labels · preview only, not execution data
            </h3>
            <div className="flex flex-wrap gap-2">
              {previewStatuses.map((status) => (
                <StatusLabel key={status} status={status} />
              ))}
            </div>
          </section>

          <section
            aria-labelledby="button-preview"
            className="col-span-full"
          >
            <h3
              id="button-preview"
              className="mb-3 font-semibold text-navigation"
            >
              Button states · preview only
            </h3>
            <div className="flex flex-wrap items-center gap-3">
              <Button>Default button</Button>
              <Button disabled>Disabled button</Button>
              <Button loading>Loading button</Button>
              <Button onClick={() => setDialogOpen(true)}>
                Confirm dialog preview
              </Button>
            </div>
          </section>

          <section
            aria-labelledby="form-field-preview"
            className="col-span-full lg:col-span-4 xl:col-span-6"
          >
            <h3
              id="form-field-preview"
              className="mb-3 font-semibold text-navigation"
            >
              FormField preview
            </h3>
            <FormField
              id="component-preview-field"
              label="Example field"
              required
              helperText="UI 컴포넌트 미리보기 전용 입력입니다."
              placeholder="입력 컴포넌트 미리보기"
            />
            <div className="mt-4">
              <FormField
                id="component-preview-error-field"
                label="Validation error example"
                errorMessage="입력 검증 메시지 미리보기입니다."
                readOnly
                value=""
              />
            </div>
          </section>

          <section
            aria-labelledby="data-table-preview"
            className="col-span-full"
          >
            <h3
              id="data-table-preview"
              className="mb-3 font-semibold text-navigation"
            >
              DataTable empty state · preview only
            </h3>
            <DataTable
              caption="DataTable component preview"
              columns={previewColumns}
              rows={[]}
              getRowKey={(row) => row.label}
              emptyMessage="미리보기 데이터가 없습니다."
            />
            <div className="mt-4">
              <h4 className="mb-3 font-medium text-navigation">
                DataTable loading state · preview only
              </h4>
              <DataTable
                caption="DataTable loading preview"
                columns={previewColumns}
                rows={[]}
                getRowKey={(row) => row.label}
                loading
              />
            </div>
          </section>
        </div>
        <ConfirmDialog
          open={dialogOpen}
          title="ConfirmDialog 미리보기"
          description="미리보기 확인은 저장이나 승인 등 실제 동작을 실행하지 않습니다."
          onCancel={() => setDialogOpen(false)}
          onConfirm={() => setDialogOpen(false)}
        />
      </details>
    </div>
  )
}

export default DashboardPage
