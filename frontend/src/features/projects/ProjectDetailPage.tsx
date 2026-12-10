import { projectStatusLabel } from './projectStatusLabel'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import {
  CalendarDays,
  CircleDollarSign,
  ClipboardList,
  FileCheck2,
  Mail,
} from 'lucide-react'
import { demoProjects } from '../../mocks/ui-demo/demoData'
import {
  describeProjectReadError,
  projectReadEnabled,
  type ProjectDetailDto,
} from '../../shared/api/projectReadApi'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import StatePanel from '../../shared/ui/StatePanel'
import { usesBackendProjectData } from './projectReadMode'
import { useBackendProject } from './useProjectReadQueries'

function ProjectDetailPage() {
  const { projectKey } = useParams()
  const [searchParams] = useSearchParams()
  const mockProject = demoProjects.find((item) => item.key === projectKey)
  const useBackend = usesBackendProjectData(searchParams, projectKey)
  const { health, project: backendProject } = useBackendProject(
    projectKey,
    useBackend,
  )

  if (searchParams.get('source') === 'backend' && !projectReadEnabled) {
    return <FeaturePage title="프로젝트 상세" description="Backend 조회 미연결" showDemoNotice={false}>
      <StatePanel state="blocked" title="Backend 조회가 활성화되지 않았습니다." message="Reader 연결 설정을 확인해 주세요." />
    </FeaturePage>
  }

  if (mockProject && !useBackend) {
    const project = mockProject

    return (
      <FeaturePage
        title={project.title}
        description={project.description}
        breadcrumb={['Projects', 'Detail']}
        actions={
          <>
            <DemoBadge tone={project.statusTone}>
              {project.statusLabel}
            </DemoBadge>
            <Button type="button" disabled>
              상태 변경은 API 연결 후 제공
            </Button>
          </>
        }
      >
        <Card className="col-span-full p-5 xl:col-span-7">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-sm text-muted-text">고객 · 합성 표시</p>
              <h3 className="mt-1 text-xl font-semibold text-navigation">
                {project.clientLabel}
              </h3>
              <p className="mt-2 text-sm text-muted-text">
                {project.categoryLabel}
              </p>
            </div>
            <DemoBadge tone="info">프로젝트 상세 · UI MOCK</DemoBadge>
          </div>
          <dl className="mt-6 grid gap-4 border-t border-slate-200 pt-5 sm:grid-cols-2">
            <div>
              <dt className="flex items-center gap-2 text-sm font-medium text-muted-text">
                <CalendarDays aria-hidden="true" className="size-4" />
                예정일 표시
              </dt>
              <dd className="mt-1 text-navigation">{project.dueLabel}</dd>
            </div>
            <div>
              <dt className="flex items-center gap-2 text-sm font-medium text-muted-text">
                <ClipboardList aria-hidden="true" className="size-4" />
                담당
              </dt>
              <dd className="mt-1 text-navigation">{project.ownerLabel}</dd>
            </div>
            <div>
              <dt className="flex items-center gap-2 text-sm font-medium text-muted-text">
                <CircleDollarSign aria-hidden="true" className="size-4" />
                계약 정보
              </dt>
              <dd className="mt-1 text-navigation">
                {project.contractTotalLabel}
              </dd>
            </div>
            <div>
              <dt className="flex items-center gap-2 text-sm font-medium text-muted-text">
                <FileCheck2 aria-hidden="true" className="size-4" />
                진행
              </dt>
              <dd className="mt-1 text-navigation">
                {project.progressLabel}
              </dd>
            </div>
          </dl>
          <StatePanel
            state="blocked"
            title="운영 상태 변경은 사용할 수 없습니다."
            message="상태 변경에는 Backend 권한 확인, 검증, 저장 및 감사 로그가 필요합니다."
          />
        </Card>

        <Card className="col-span-full p-5 xl:col-span-5">
          <h3 className="text-lg font-semibold text-navigation">요구사항</h3>
          <ul className="mt-3 grid gap-2">
            {project.requirements.map((requirement) => (
              <li
                key={requirement}
                className="rounded-input bg-background px-3 py-2 text-sm text-text"
              >
                {requirement}
              </li>
            ))}
          </ul>
          {project.missingRequirements.length > 0 && (
            <div className="mt-4">
              <StatePanel
                state="waiting_human"
                title="누락 정보 확인 필요"
                message={project.missingRequirements.join(' · ')}
              />
            </div>
          )}
        </Card>

        <Card className="col-span-full p-5 xl:col-span-6">
          <h3 className="text-lg font-semibold text-navigation">제작 기획</h3>
          <ol className="mt-4 grid gap-3">
            {project.productionPlan.map((step, index) => (
              <li
                key={step}
                className="flex items-start gap-3 rounded-card border border-slate-200 p-3"
              >
                <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-blue-50 text-sm font-semibold text-primary">
                  {index + 1}
                </span>
                <span className="pt-1 text-sm leading-5 text-text">{step}</span>
              </li>
            ))}
          </ol>
          <p className="mt-3 text-xs text-muted-text">
            UI 기획 예시입니다. 승인된 제작 계획이 아닙니다.
          </p>
        </Card>

        <Card className="col-span-full p-5 xl:col-span-6">
          <div className="flex items-center gap-2">
            <Mail aria-hidden="true" className="size-5 text-primary" />
            <h3 className="text-lg font-semibold text-navigation">고객 응답</h3>
          </div>
          {project.customerMessages.length ? (
            <ul className="mt-4 grid gap-3">
              {project.customerMessages.map((message) => (
                <li
                  key={message}
                  className="rounded-card bg-background p-4 text-sm leading-6 text-text"
                >
                  {message}
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-sm text-muted-text">
              합성 응답 자료가 없습니다.
            </p>
          )}
          <Link
            to="/inbox"
            className="mt-4 inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
          >
            AI Inbox 열기
          </Link>
        </Card>

        <Card className="col-span-full p-5 xl:col-span-5">
          <h3 className="text-lg font-semibold text-navigation">
            계약 및 지급 요약
          </h3>
          <dl className="mt-4 grid gap-3">
            <div className="flex flex-wrap justify-between gap-2">
              <dt className="text-muted-text">계약 총액</dt>
              <dd className="font-medium text-navigation">
                {project.contractTotalLabel}
              </dd>
            </div>
            <div className="flex flex-wrap justify-between gap-2">
              <dt className="text-muted-text">확인 지급</dt>
              <dd className="font-medium text-navigation">
                {project.confirmedPaymentsLabel}
              </dd>
            </div>
            <div className="flex flex-wrap justify-between gap-2 border-t border-slate-200 pt-3">
              <dt className="text-muted-text">잔액</dt>
              <dd className="font-medium text-navigation">
                {project.balanceLabel}
              </dd>
            </div>
          </dl>
          <p className="mt-4 text-xs leading-5 text-muted-text">
            합성 예시이며 공식 계약·지급 원장이나 Backend 계산 결과가 아닙니다.
          </p>
        </Card>

        <Card className="col-span-full p-5 xl:col-span-7">
          <h3 className="text-lg font-semibold text-navigation">업무 타임라인</h3>
          <ol className="mt-4 grid gap-4">
            {project.timeline.map((item) => (
              <li key={item.label} className="flex gap-3">
                <span
                  aria-hidden="true"
                  className="mt-1 size-2 shrink-0 rounded-full bg-primary"
                />
                <div>
                  <p className="font-medium text-navigation">{item.label}</p>
                  <p className="mt-1 text-sm text-muted-text">{item.dateLabel}</p>
                </div>
              </li>
            ))}
          </ol>
        </Card>

        <section className="col-span-full flex flex-wrap gap-3">
          <Link
            to="/estimates"
            className="inline-flex min-h-11 items-center rounded-input border border-slate-300 bg-surface px-4 font-medium text-navigation hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
          >
            견적 화면
          </Link>
          <Link
            to="/approvals"
            className="inline-flex min-h-11 items-center rounded-input border border-slate-300 bg-surface px-4 font-medium text-navigation hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
          >
            승인 검토 화면
          </Link>
          <Link
            to="/invoices"
            className="inline-flex min-h-11 items-center rounded-input border border-slate-300 bg-surface px-4 font-medium text-navigation hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
          >
            청구서 화면
          </Link>
        </section>
      </FeaturePage>
    )
  }

  if (!useBackend) {
    return (
      <FeaturePage
        title="프로젝트 상세"
        description="요청한 시연 프로젝트를 찾을 수 없습니다."
        breadcrumb={['Projects', 'Detail']}
      >
        <section className="col-span-full">
          <StatePanel
            state="error"
            title="합성 프로젝트를 찾을 수 없습니다."
            message="목록에서 선택하거나 알려진 UI 시연 경로로 이동하세요."
          />
          <Link
            to="/projects"
            className="mt-4 inline-flex min-h-11 items-center font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
          >
            프로젝트 목록으로
          </Link>
        </section>
      </FeaturePage>
    )
  }

  const healthError =
    health.isError ? describeProjectReadError(health.error) : null
  const projectError =
    backendProject.isError
      ? describeProjectReadError(backendProject.error)
      : null

  if (health.isPending) {
    return (
      <BackendProjectState
        projectId={projectKey}
        state="loading"
        message="Backend 상태를 확인하는 중입니다."
      />
    )
  }
  if (healthError) {
    return (
      <BackendProjectState
        projectId={projectKey}
        state={healthError.state}
        title={healthError.title}
        message={healthError.message}
      />
    )
  }
  if (backendProject.isPending) {
    return (
      <BackendProjectState
        projectId={projectKey}
        state="loading"
        message="프로젝트 상세를 불러오는 중입니다."
      />
    )
  }
  if (projectError) {
    return (
      <BackendProjectState
        projectId={projectKey}
        state={projectError.state}
        title={projectError.title}
        message={projectError.message}
      />
    )
  }

  return (
    backendProject.data ? (
      <BackendProjectDetail project={backendProject.data} />
    ) : (
      <BackendProjectState
        projectId={projectKey}
        state="error"
        title="Backend 응답이 없습니다."
        message="상세 데이터가 없어 화면 표시를 중단했습니다."
      />
    )
  )
}

function BackendProjectState({
  projectId,
  state,
  title,
  message,
}: {
  projectId: string | undefined
  state: 'loading' | 'error' | 'blocked'
  title?: string
  message?: string
}) {
  return (
    <FeaturePage
      title="프로젝트 상세"
      description="Backend 조회 · 합성 데이터"
      breadcrumb={['Projects', 'Detail']}
      showDemoNotice={false}
    >
      <section className="col-span-full">
        <Card className="p-5">
          {state === 'loading' ? (
            <StatePanel state="loading" message={message} />
          ) : (
            <StatePanel
              state={state}
              title={title ?? 'Backend 조회 오류'}
              message={message ?? '요청을 완료하지 못했습니다.'}
            />
          )}
          <p className="mt-3 text-sm text-muted-text">
            요청 프로젝트 ID: {projectId ?? '없음'}
          </p>
          <Link
            to="/projects?source=backend"
            className="mt-4 inline-flex min-h-11 items-center font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
          >
            프로젝트 목록으로
          </Link>
        </Card>
      </section>
    </FeaturePage>
  )
}

function BackendProjectDetail({ project }: { project: ProjectDetailDto }) {
  const formatKrw = (amount: number) =>
    `₩${new Intl.NumberFormat('ko-KR').format(amount)}`
  const contractMissing =
    project.contract_id === null && project.contract === null

  return (
    <FeaturePage
      title={project.title}
      description="Backend 조회 · 합성 데이터"
      breadcrumb={['Projects', 'Detail']}
      showDemoNotice={false}
      actions={
        <>
          <DemoBadge tone="info">{projectStatusLabel(project.status)}</DemoBadge>
          <DemoBadge tone="neutral">revision {project.revision}</DemoBadge>
          <Button type="button" disabled>
            상태 변경 비활성화
          </Button>
        </>
      }
    >
      <Card className="col-span-full p-5 xl:col-span-7">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-sm text-muted-text">프로젝트 ID</p>
            <h3 className="mt-1 text-xl font-semibold text-navigation">
              {project.project_id}
            </h3>
            <p className="mt-2 text-sm text-muted-text">
              project family: {project.project_family_id}
            </p>
          </div>
          <DemoBadge tone="info">Backend 조회 · 합성 데이터</DemoBadge>
        </div>
        <dl className="mt-6 grid gap-4 border-t border-slate-200 pt-5 sm:grid-cols-2">
          <div>
            <dt className="text-sm font-medium text-muted-text">상태</dt>
            <dd className="mt-1 text-navigation">{projectStatusLabel(project.status)}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">Revision</dt>
            <dd className="mt-1 text-navigation">{project.revision}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">영상 유형</dt>
            <dd className="mt-1 text-navigation">
              {project.requirements.video_type ?? '정보 없음'}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">예산</dt>
            <dd className="mt-1 text-navigation">
              {project.requirements.budget_krw === null
                ? '정보 없음'
                : formatKrw(project.requirements.budget_krw)}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">촬영 희망일</dt>
            <dd className="mt-1 text-navigation">
              {project.requirements.shoot_date ?? '정보 없음'}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">촬영 장소</dt>
            <dd className="mt-1 text-navigation">
              {project.requirements.location_label ?? '정보 없음'}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">납품 희망일</dt>
            <dd className="mt-1 text-navigation">
              {project.requirements.delivery_date ?? '정보 없음'}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-muted-text">납품 사양</dt>
            <dd className="mt-1 text-navigation">
              {project.requirements.deliverable_spec ?? '정보 없음'}
            </dd>
          </div>
        </dl>
        {project.requirements.missing_fields.length > 0 && (
          <div className="mt-5">
            <StatePanel
              state="waiting_human"
              title="누락 정보 확인 필요"
              message={project.requirements.missing_fields.join(' · ')}
            />
          </div>
        )}
      </Card>

      <Card className="col-span-full p-5 xl:col-span-5">
        <h3 className="text-lg font-semibold text-navigation">계약 정보</h3>
        {contractMissing ? (
          <p className="mt-3 text-sm text-muted-text">계약 정보 없음</p>
        ) : (
          <dl className="mt-4 grid gap-3">
            <div className="flex flex-wrap justify-between gap-2">
              <dt className="text-muted-text">계약 ID</dt>
              <dd className="font-medium text-navigation">
                {project.contract_id ?? '정보 없음'}
              </dd>
            </div>
            {project.contract ? (
              <>
                <div className="flex flex-wrap justify-between gap-2">
                  <dt className="text-muted-text">계약 상태</dt>
                  <dd className="font-medium text-navigation">
                    {project.contract.status}
                  </dd>
                </div>
                <div className="flex flex-wrap justify-between gap-2">
                  <dt className="text-muted-text">계약 총액</dt>
                  <dd className="font-medium text-navigation">
                    {formatKrw(project.contract.total_krw)}
                  </dd>
                </div>
                <div className="flex flex-wrap justify-between gap-2">
                  <dt className="text-muted-text">확인 지급</dt>
                  <dd className="font-medium text-navigation">
                    {formatKrw(project.contract.confirmed_paid_krw)}
                  </dd>
                </div>
                <div className="flex flex-wrap justify-between gap-2 border-t border-slate-200 pt-3">
                  <dt className="text-muted-text">잔액</dt>
                  <dd className="font-medium text-navigation">
                    {formatKrw(project.contract.outstanding_krw)}
                  </dd>
                </div>
              </>
            ) : (
              <p className="text-sm text-muted-text">계약 상세 정보 없음</p>
            )}
          </dl>
        )}
        <p className="mt-4 text-xs leading-5 text-muted-text">
          금액은 Backend 응답값 그대로 표시하며 Frontend에서 계산하지 않습니다.
        </p>
      </Card>
    </FeaturePage>
  )
}

export default ProjectDetailPage
