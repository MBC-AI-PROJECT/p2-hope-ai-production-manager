import { useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Plus, Trash2 } from 'lucide-react'
import { demoEstimates, demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoEstimateLine } from '../../mocks/ui-demo/types'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import FormField from '../../shared/ui/FormField'
import StatePanel from '../../shared/ui/StatePanel'
import TextAreaField from '../../shared/ui/TextAreaField'

function EstimateDetailPage() {
  const { estimateKey } = useParams()
  const navigate = useNavigate()
  const localLineCounter = useRef(0)
  const estimate = demoEstimates.find(
    (item) => item.scenarioKey === estimateKey,
  )
  const [linesByEstimate, setLinesByEstimate] = useState<
    Record<string, DemoEstimateLine[]>
  >({})
  const [noticesByEstimate, setNoticesByEstimate] = useState<
    Record<string, string>
  >({})
  const lines = estimate
    ? linesByEstimate[estimate.scenarioKey] ?? estimate.lines
    : []
  const notice = estimate
    ? noticesByEstimate[estimate.scenarioKey] ?? ''
    : ''
  const project = estimate
    ? demoProjects.find((item) => item.key === estimate.projectKey)
    : undefined

  if (!estimate || !project) {
    return (
      <FeaturePage
        title="Estimate Detail"
        description="합성 견적 상세를 찾을 수 없습니다."
        breadcrumb={['Estimates', 'Detail']}
      >
        <section className="col-span-full">
          <StatePanel
            state="error"
            title="견적 화면 예시를 찾을 수 없습니다."
            message="견적 목록에서 시연 항목을 선택하세요."
          />
          <Link
            to="/estimates"
            className="mt-4 inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
          >
            견적 목록으로
          </Link>
        </section>
      </FeaturePage>
    )
  }

  function updateLine(
    scenarioKey: string,
    property: 'description' | 'quantityLabel' | 'daysLabel',
    value: string,
  ) {
    if (!estimate) return
    setLinesByEstimate((current) => ({
      ...current,
      [estimate.scenarioKey]: (
        current[estimate.scenarioKey] ?? estimate.lines
      ).map((line) =>
        line.scenarioKey === scenarioKey ? { ...line, [property]: value } : line,
      ),
    }))
  }

  function addLine() {
    if (!estimate) return
    localLineCounter.current += 1
    setLinesByEstimate((current) => ({
      ...current,
      [estimate.scenarioKey]: [
        ...(current[estimate.scenarioKey] ?? estimate.lines),
        {
          scenarioKey: `local-line-${localLineCounter.current}`,
          description: '',
          unitLabel: '미지정',
          unitPriceLabel: '서버 조회 전',
          quantityLabel: '',
          daysLabel: '',
          amountLabel: '서버 계산 전',
        },
      ],
    }))
    setNoticesByEstimate((current) => ({
      ...current,
      [estimate.scenarioKey]:
        '새 항목은 이 화면의 로컬 미리보기에만 추가되었습니다.',
    }))
  }

  function removeLine(scenarioKey: string) {
    if (!estimate) return
    setLinesByEstimate((current) => ({
      ...current,
      [estimate.scenarioKey]: (
        current[estimate.scenarioKey] ?? estimate.lines
      ).filter((line) => line.scenarioKey !== scenarioKey),
    }))
    setNoticesByEstimate((current) => ({
      ...current,
      [estimate.scenarioKey]: '항목은 로컬 미리보기에서만 제거되었습니다.',
    }))
  }

  return (
    <FeaturePage
      title="Estimate Detail"
      description={`${project.title} · 견적 항목 입력과 서버 계산 영역의 UI 예시입니다.`}
      breadcrumb={['Estimates', 'Detail']}
      actions={
        <DemoBadge tone="warning">합성 초안 · 저장 불가</DemoBadge>
      }
    >
      <Card className="col-span-full p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h3 className="text-lg font-semibold text-navigation">
              견적 버전 및 단가 기준
            </h3>
            <p className="mt-2 text-sm text-muted-text">
              {estimate.revisionLabel} · {estimate.rateCardLabel}
            </p>
          </div>
          <label className="grid gap-2 text-sm font-medium text-text">
            견적 버전 선택
            <select
              aria-label="견적 버전 선택"
              value={estimate.scenarioKey}
              onChange={(event) =>
                navigate(`/estimates/${event.target.value}`)
              }
              className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              {demoEstimates.map((item) => {
                const itemProject = demoProjects.find(
                  (entry) => entry.key === item.projectKey,
                )
                return (
                  <option key={item.scenarioKey} value={item.scenarioKey}>
                    {item.revisionLabel} · {itemProject?.title}
                  </option>
                )
              })}
            </select>
          </label>
        </div>
        <div className="mt-5 grid gap-3 xl:grid-cols-2">
          {demoEstimates.map((item) => (
            <div
              key={item.scenarioKey}
              className="rounded-card border border-slate-200 p-4"
            >
              <p className="font-semibold text-navigation">{item.revisionLabel}</p>
              <p className="mt-2 text-sm text-muted-text">
                고정 표시: {item.totalLabel}
              </p>
            </div>
          ))}
        </div>
      </Card>

      <Card className="col-span-full p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-navigation">견적 항목</h3>
            <p className="mt-1 text-sm text-muted-text">
              수량·일수 입력은 로컬 UI 상태이며 금액 재계산에 사용되지 않습니다.
            </p>
          </div>
          <Button type="button" onClick={addLine}>
            <Plus aria-hidden="true" className="size-4" />
            항목 추가 미리보기
          </Button>
        </div>
        <ul className="grid gap-4">
          {lines.map((line) => (
            <li
              key={line.scenarioKey}
              className="grid gap-4 rounded-card border border-slate-200 p-4 xl:grid-cols-12"
            >
              <div className="xl:col-span-4">
                <FormField
                  id={`${line.scenarioKey}-description`}
                  label="항목"
                  value={line.description}
                  onChange={(event) =>
                    updateLine(line.scenarioKey, 'description', event.target.value)
                  }
                  placeholder="항목 설명"
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-2 xl:col-span-4">
                <FormField
                  id={`${line.scenarioKey}-quantity`}
                  label="수량"
                  inputMode="decimal"
                  value={line.quantityLabel}
                  onChange={(event) =>
                    updateLine(line.scenarioKey, 'quantityLabel', event.target.value)
                  }
                />
                <FormField
                  id={`${line.scenarioKey}-days`}
                  label="일수"
                  inputMode="numeric"
                  value={line.daysLabel}
                  onChange={(event) =>
                    updateLine(line.scenarioKey, 'daysLabel', event.target.value)
                  }
                />
              </div>
              <div className="grid content-end gap-1 text-sm xl:col-span-3">
                <p className="font-medium text-muted-text">단가 표시</p>
                <p className="text-text">{line.unitPriceLabel}</p>
                <p className="font-medium text-muted-text">항목 금액</p>
                <p className="text-text">{line.amountLabel}</p>
              </div>
              <div className="flex items-end xl:col-span-1">
                <Button
                  type="button"
                  aria-label={`${line.description || '새 항목'} 삭제 미리보기`}
                  onClick={() => removeLine(line.scenarioKey)}
                  className="w-full !bg-slate-100 !text-navigation hover:!bg-slate-200"
                >
                  <Trash2 aria-hidden="true" className="size-4" />
                  삭제
                </Button>
              </div>
            </li>
          ))}
        </ul>
        {notice && (
          <p role="status" className="mt-3 text-sm text-muted-text">
            {notice}
          </p>
        )}
      </Card>

      <section className="col-span-full grid gap-6 xl:grid-cols-2">
        <StatePanel
          state="blocked"
          title="서버 계산 금액 미연결"
          message="공식 단가, 검증된 수량 및 견적 계산은 Backend에서 수행해야 합니다. 표시된 금액은 고정 합성 문구이며 총액을 계산하지 않습니다."
        />
        <StatePanel
          state="waiting_human"
          title="검증 결과 및 근거 확인 대기"
          message={estimate.validationLabel}
        />
      </section>

      <Card className="col-span-full p-5 xl:col-span-7">
        <h3 className="text-lg font-semibold text-navigation">검증 결과</h3>
        <p className="mt-2 leading-6 text-muted-text">
          계약된 검증 규칙과 응답 데이터가 없어 실제 검증 결과를 표시하지
          않습니다.
        </p>
        <TextAreaField
          id="estimate-validation-preview"
          label="검증 설명 미리보기"
          value="Backend 검증 API 및 승인된 단가 버전이 연결되지 않았습니다."
          readOnly
          rows={3}
          className="mt-3"
        />
      </Card>
      <Card className="col-span-full p-5 xl:col-span-5">
        <h3 className="text-lg font-semibold text-navigation">Evidence</h3>
        <p className="mt-2 text-sm leading-6 text-muted-text">
          근거 출처는 아직 연결되지 않았습니다. 상단 Evidence 버튼에서 합성 UI
          미리보기만 확인할 수 있습니다.
        </p>
        <Button type="button" disabled className="mt-4">
          근거 조회는 계약 검토 후 제공
        </Button>
      </Card>

      <div className="col-span-full flex flex-wrap gap-3">
        <Button
          type="button"
          disabled
          className="!bg-slate-200 !text-slate-600 hover:!bg-slate-200"
        >
          저장 비활성화
        </Button>
        <Link
          to="/estimates"
          className="inline-flex min-h-11 items-center rounded-input border border-slate-300 px-4 font-medium text-navigation hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
        >
          견적 목록으로
        </Link>
      </div>
    </FeaturePage>
  )
}

export default EstimateDetailPage
