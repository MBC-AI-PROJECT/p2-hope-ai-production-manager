import { useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { CircleCheck, CircleX } from 'lucide-react'
import { demoApprovals, demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoApproval } from '../../mocks/ui-demo/types'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DataTable, {
  type DataTableColumn,
} from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import ConfirmDialog from '../../shared/ui/ConfirmDialog'
import StatePanel from '../../shared/ui/StatePanel'

const columns: DataTableColumn<DemoApproval>[] = [
  {
    key: 'title',
    header: '검토 대상',
    render: (approval) => approval.title,
  },
  {
    key: 'project',
    header: '프로젝트',
    render: (approval) =>
      demoProjects.find((project) => project.key === approval.projectKey)?.title ??
      '합성 프로젝트',
  },
  {
    key: 'type',
    header: '문서 유형',
    render: (approval) => approval.documentTypeLabel,
  },
  {
    key: 'status',
    header: '상태',
    render: (approval) => (
      <DemoBadge tone={approval.blockers.length ? 'warning' : 'info'}>
        {approval.stateLabel}
      </DemoBadge>
    ),
  },
  {
    key: 'action',
    header: '상세',
    render: (approval) => (
      <Link
        to={`/approvals/review?id=${encodeURIComponent(approval.scenarioKey)}`}
        className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
      >
        검토 화면
      </Link>
    ),
  },
]

function ApprovalsPage() {
  const [typeFilter, setTypeFilter] = useState('all')
  const [stateFilter, setStateFilter] = useState('all')
  const rows = useMemo(
    () =>
      demoApprovals.filter((approval) => {
        const matchesType =
          typeFilter === 'all' || approval.documentTypeLabel === typeFilter
        const matchesState =
          stateFilter === 'all' ||
          (stateFilter === 'blocked'
            ? approval.blockers.length > 0
            : approval.blockers.length === 0)
        return matchesType && matchesState
      }),
    [stateFilter, typeFilter],
  )

  return (
    <FeaturePage
      title="Approvals"
      description="승인 대기 및 검증 상태의 UI 예시입니다. 사람의 최종 결정은 실제 권한·버전 검증을 포함한 Backend 연동 후에만 수행됩니다."
      breadcrumb={['Approvals']}
    >
      <Card className="col-span-full p-5">
        <div className="mb-5 grid gap-4 xl:grid-cols-3">
          <label className="grid gap-2 font-medium text-text">
            문서 유형
            <select
              aria-label="문서 유형 필터"
              value={typeFilter}
              onChange={(event) => setTypeFilter(event.target.value)}
              className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <option value="all">전체 유형</option>
              {[...new Set(demoApprovals.map((item) => item.documentTypeLabel))].map(
                (type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ),
              )}
            </select>
          </label>
          <label className="grid gap-2 font-medium text-text">
            상태 필터
            <select
              aria-label="승인 상태 필터"
              value={stateFilter}
              onChange={(event) => setStateFilter(event.target.value)}
              className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <option value="all">전체 상태</option>
              <option value="ready">검토 UI 예시</option>
              <option value="blocked">정보 부족 / 검토 보류</option>
            </select>
          </label>
          <p className="self-end text-sm text-muted-text">
            {rows.length}건 · 합성 문서만 표시
          </p>
        </div>
        <DataTable
          caption="승인 검토 UI 시연 목록"
          columns={columns}
          rows={rows}
          getRowKey={(approval) => approval.scenarioKey}
          emptyMessage="선택 조건에 맞는 합성 문서가 없습니다."
        />
      </Card>
      <section className="col-span-full grid gap-6 xl:grid-cols-2">
        <StatePanel
          state="waiting_human"
          title="AI는 결과를 승인할 수 없습니다."
          message="내부 검토와 고객의 명시적 수락은 별도이며, 오래된 버전의 승인은 재사용할 수 없습니다."
        />
        <StatePanel
          state="blocked"
          title="승인·반려는 실제로 처리되지 않습니다."
          message="버전·hash·권한·검증 결과가 연결되지 않아 운영 상태를 변경하지 않습니다."
        />
      </section>
    </FeaturePage>
  )
}

export default ApprovalsPage

export function ApprovalReviewPage() {
  const [params, setParams] = useSearchParams()
  const selectedKey = params.get('id') ?? ''
  const [reason, setReason] = useState('')
  const [dialogAction, setDialogAction] = useState<'approve' | 'reject' | null>(
    null,
  )
  const [notice, setNotice] = useState('')
  const [showConflict, setShowConflict] = useState(false)
  const approval = demoApprovals.find(
    (item) => item.scenarioKey === selectedKey,
  )
  const project = approval
    ? demoProjects.find((item) => item.key === approval.projectKey)
    : undefined

  function confirmPreview() {
    setNotice(
      `UI MOCK: ${dialogAction === 'approve' ? '승인' : '반려'} 미리보기만 확인했습니다. 실제 승인 상태는 변경되지 않았습니다.`,
    )
    setDialogAction(null)
  }

  return (
    <FeaturePage
      title="Approval Review"
      description="문서 버전·검증·근거를 확인하는 화면 미리보기입니다. 아래 확인 동작은 실제 승인이나 반려를 수행하지 않습니다."
      breadcrumb={['Approvals', 'Review']}
    >
      {!approval || !project ? (
        <section className="col-span-full">
          <StatePanel
            state="empty"
            title="검토할 합성 문서가 없습니다."
            message="승인 목록으로 돌아가세요."
          />
        </section>
      ) : (
        <>
          <Card className="col-span-full p-5">
            <div className="grid gap-4 xl:grid-cols-2">
              <label className="grid gap-2 font-medium text-text">
                검토 대상 선택
                <select
                  aria-label="검토 대상 선택"
                  value={selectedKey}
                  onChange={(event) => {
                    setParams({ id: event.target.value })
                    setReason('')
                    setNotice('')
                  }}
                  className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                >
                  {demoApprovals.map((item) => (
                    <option key={item.scenarioKey} value={item.scenarioKey}>
                      {item.title}
                    </option>
                  ))}
                </select>
              </label>
              <div className="flex items-end">
                <Link
                  to="/approvals"
                  className="inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
                >
                  승인 목록으로
                </Link>
              </div>
            </div>
          </Card>

          <Card className="col-span-full p-5 xl:col-span-7">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-sm text-muted-text">
                  {project.title} · {approval.documentTypeLabel}
                  <span className="block">{approval.scenarioKey} · {project.key}</span>
                </p>
                <h3 className="mt-1 text-xl font-semibold text-navigation">
                  {approval.title}
                </h3>
              </div>
              <DemoBadge
                tone={approval.blockers.length ? 'warning' : 'info'}
              >
                {approval.stateLabel}
              </DemoBadge>
            </div>
            <dl className="mt-5 grid gap-4 border-t border-slate-200 pt-4 sm:grid-cols-2">
              <div>
                <dt className="text-sm font-medium text-muted-text">문서 버전</dt>
                <dd className="mt-1 text-text">{approval.versionLabel}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-muted-text">Content hash</dt>
                <dd className="mt-1 text-text">{approval.hashLabel}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-muted-text">
                  검증 결과 표시
                </dt>
                <dd className="mt-1 text-text">{approval.validationLabel}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-muted-text">관련 근거</dt>
                <dd className="mt-1 text-text">{approval.evidenceSummary}</dd>
              </div>
            </dl>
            {approval.blockers.length > 0 ? (
              <div className="mt-5">
                <StatePanel
                  state="blocked"
                  title="승인 진행을 보류해야 하는 정보가 있습니다."
                  message={approval.blockers.join(' · ')}
                />
              </div>
            ) : (
              <div className="mt-5">
                <StatePanel
                  state="waiting_human"
                  title="승인 가능 상태를 표현하는 UI 시연입니다."
                  message="실제 문서 검증이나 승인 권한 확인 결과가 아닙니다."
                />
              </div>
            )}
          </Card>

          <Card className="col-span-full p-5 xl:col-span-5">
            <h3 className="text-lg font-semibold text-navigation">
              검토 의견 및 시연 동작
            </h3>
            <label className="mt-4 grid gap-2 font-medium text-text">
              승인 또는 반려 사유
              <textarea
                rows={4}
                value={reason}
                onChange={(event) => {
                  setReason(event.target.value)
                  setNotice('')
                }}
                aria-label="승인 또는 반려 사유"
                className="rounded-input border border-slate-300 bg-surface p-3 font-normal focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                placeholder="시연 확인용 사유를 입력"
              />
            </label>
            <div className="mt-4 flex flex-wrap gap-3">
              <Button
                type="button"
                disabled={!reason.trim() || approval.blockers.length > 0}
                onClick={() => setDialogAction('approve')}
              >
                <CircleCheck aria-hidden="true" className="size-4" />
                승인 미리보기
              </Button>
              <Button
                type="button"
                disabled={!reason.trim()}
                onClick={() => setDialogAction('reject')}
                className="bg-red-700 hover:bg-red-800"
              >
                <CircleX aria-hidden="true" className="size-4" />
                반려 미리보기
              </Button>
            </div>
            {notice && (
              <p role="status" className="mt-3 text-sm text-muted-text">
                {notice}
              </p>
            )}
            <button
              type="button"
              onClick={() => setShowConflict((visible) => !visible)}
              className="mt-5 min-h-11 text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
            >
              {showConflict ? '버전 충돌 예시 숨기기' : '버전 충돌 오류 미리보기'}
            </button>
            {showConflict && (
              <div className="mt-3">
                <StatePanel
                  state="error"
                  title="버전 충돌 · 시연"
                  message="문서 버전이 변경되었을 수 있습니다. 실제 시스템에서는 최신 버전을 다시 확인해야 합니다."
                />
              </div>
            )}
          </Card>
        </>
      )}
      <ConfirmDialog
        open={dialogAction !== null}
        title={dialogAction === 'approve' ? '승인 미리보기 확인' : '반려 미리보기 확인'}
        description={`사유: ${reason || '입력 없음'} · 확인해도 실제 문서 상태나 승인 기록은 변경되지 않습니다.`}
        confirmLabel="시연 확인"
        onCancel={() => setDialogAction(null)}
        onConfirm={confirmPreview}
      />
    </FeaturePage>
  )
}
