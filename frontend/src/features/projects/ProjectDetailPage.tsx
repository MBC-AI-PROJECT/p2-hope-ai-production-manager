import { Link, useParams } from 'react-router-dom'
import {
  CalendarDays,
  CircleDollarSign,
  ClipboardList,
  FileCheck2,
  Mail,
} from 'lucide-react'
import { demoProjects } from '../../mocks/ui-demo/demoData'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import StatePanel from '../../shared/ui/StatePanel'

function ProjectDetailPage() {
  const { projectKey } = useParams()
  const project = demoProjects.find((item) => item.key === projectKey)

  if (!project) {
    return (
      <FeaturePage
        title="Project Detail"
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

  return (
    <FeaturePage
      title={project.title}
      description={project.description}
      breadcrumb={['Projects', 'Detail']}
      actions={
        <>
          <DemoBadge tone={project.statusTone}>{project.statusLabel}</DemoBadge>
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
            <p className="mt-2 text-sm text-muted-text">{project.categoryLabel}</p>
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
            <dd className="mt-1 text-navigation">{project.contractTotalLabel}</dd>
          </div>
          <div>
            <dt className="flex items-center gap-2 text-sm font-medium text-muted-text">
              <FileCheck2 aria-hidden="true" className="size-4" />
              진행
            </dt>
            <dd className="mt-1 text-navigation">{project.progressLabel}</dd>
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
          <p className="mt-3 text-sm text-muted-text">합성 응답 자료가 없습니다.</p>
        )}
        <Link
          to="/inbox"
          className="mt-4 inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
        >
          AI Inbox 열기
        </Link>
      </Card>

      <Card className="col-span-full p-5 xl:col-span-5">
        <h3 className="text-lg font-semibold text-navigation">계약 및 지급 요약</h3>
        <dl className="mt-4 grid gap-3">
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="text-muted-text">계약 총액</dt>
            <dd className="font-medium text-navigation">{project.contractTotalLabel}</dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="text-muted-text">확인 지급</dt>
            <dd className="font-medium text-navigation">
              {project.confirmedPaymentsLabel}
            </dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2 border-t border-slate-200 pt-3">
            <dt className="text-muted-text">잔액</dt>
            <dd className="font-medium text-navigation">{project.balanceLabel}</dd>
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

export default ProjectDetailPage
