import { useMemo, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { MailPlus, Send, Sparkles } from 'lucide-react'
import { demoInboxItems, demoProjects } from '../../mocks/ui-demo/demoData'
import type { DemoInboxState } from '../../mocks/ui-demo/types'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import DemoBadge from '../../shared/ui/DemoBadge'
import FeaturePage from '../../shared/ui/FeaturePage'
import FormField from '../../shared/ui/FormField'
import StatePanel from '../../shared/ui/StatePanel'
import StatusLabel from '../../shared/ui/StatusLabel'
import TextAreaField from '../../shared/ui/TextAreaField'

const stateFilters: { value: 'all' | DemoInboxState; label: string }[] = [
  { value: 'all', label: '전체 상태' },
  { value: 'new', label: '신규 문의' },
  { value: 'analyzing', label: '분석 상태' },
  { value: 'waiting', label: '사람 확인 대기' },
  { value: 'draft', label: '초안 미리보기' },
]

function InboxPage() {
  const [query, setQuery] = useState('')
  const [stateFilter, setStateFilter] = useState<'all' | DemoInboxState>('all')
  const [selectedKey, setSelectedKey] = useState(demoInboxItems[0]?.scenarioKey)
  const [draftsByKey, setDraftsByKey] = useState<Record<string, string>>({})
  const [draftNoticesByKey, setDraftNoticesByKey] = useState<
    Record<string, string>
  >({})
  const [analysisVisible, setAnalysisVisible] = useState(true)
  const [inquiryNotice, setInquiryNotice] = useState('')

  const filteredItems = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase()
    return demoInboxItems.filter((item) => {
      const matchesState = stateFilter === 'all' || item.state === stateFilter
      const matchesQuery =
        !normalizedQuery ||
        `${item.subject} ${item.senderLabel} ${item.originalMessage}`
          .toLocaleLowerCase()
          .includes(normalizedQuery)
      return matchesState && matchesQuery
    })
  }, [query, stateFilter])

  const selectedItem =
    filteredItems.find((item) => item.scenarioKey === selectedKey) ??
    filteredItems[0]
  const selectedProject = selectedItem
    ? demoProjects.find((project) => project.key === selectedItem.projectKey)
    : undefined
  const draft = selectedItem
    ? draftsByKey[selectedItem.scenarioKey] ?? selectedItem.draft
    : ''
  const notice = selectedItem
    ? draftNoticesByKey[selectedItem.scenarioKey] ?? ''
    : ''

  function selectItem(key: string) {
    setSelectedKey(key)
  }

  function handleInquirySubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setInquiryNotice(
      'UI MOCK: 문의는 등록되지 않았습니다. Backend 연결 전 입력 미리보기만 확인했습니다.',
    )
  }

  return (
    <FeaturePage
      title="AI Inbox"
      description="합성 문의를 검토하고 요구사항·답변 초안 UI를 확인합니다. Agent 실행과 이메일 발송은 연결되지 않았습니다."
      breadcrumb={['AI Inbox']}
    >
      <section className="col-span-full grid grid-cols-12 gap-6">
        <Card className="col-span-full p-4 xl:col-span-4">
          <div className="grid gap-4">
            <FormField
              id="inbox-search"
              label="문의 검색"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="제목, 발신자, 문의 내용"
            />
            <label className="grid gap-2 font-medium text-text">
              상태 필터
              <select
                aria-label="문의 상태 필터"
                value={stateFilter}
                onChange={(event) =>
                  setStateFilter(event.target.value as 'all' | DemoInboxState)
                }
                className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
              >
                {stateFilters.map((filter) => (
                  <option key={filter.value} value={filter.value}>
                    {filter.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="mt-4 border-t border-slate-200 pt-2">
            {filteredItems.length === 0 ? (
              <StatePanel
                state="empty"
                title="문의가 없습니다."
                message="검색어나 상태 필터를 변경해 보세요."
              />
            ) : (
              <ul className="grid gap-2">
                {filteredItems.map((item) => (
                  <li key={item.scenarioKey}>
                    <button
                      type="button"
                      aria-pressed={selectedItem?.scenarioKey === item.scenarioKey}
                      onClick={() => selectItem(item.scenarioKey)}
                      className="w-full rounded-card border border-slate-200 p-3 text-left hover:border-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary aria-pressed:border-primary aria-pressed:bg-blue-50"
                    >
                      <span className="flex items-start justify-between gap-2">
                        <span className="min-w-0">
                          <span className="block truncate font-semibold text-navigation">
                            {item.subject}
                          </span>
                          <span className="mt-1 block text-sm text-muted-text">
                            {item.senderLabel} · {item.receivedLabel}
                          </span>
                        </span>
                        <span aria-hidden="true" className="mt-2 size-2 shrink-0 rounded-full bg-primary" />
                      </span>
                      <span className="mt-3 block">
                        <DemoBadge
                          tone={item.state === 'waiting' ? 'warning' : 'neutral'}
                        >
                          {item.stateLabel}
                        </DemoBadge>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <details className="mt-5 border-t border-slate-200 pt-4">
            <summary className="flex min-h-11 cursor-pointer items-center gap-2 font-semibold text-navigation focus-visible:outline-2 focus-visible:outline-primary">
              <MailPlus aria-hidden="true" className="size-4" />
              고객 문의 등록 폼 미리보기
            </summary>
            <form onSubmit={handleInquirySubmit} className="mt-4 grid gap-4">
              <FormField
                id="new-inquiry-sender"
                label="고객 표시명"
                required
                placeholder="샘플 고객명"
              />
              <label className="grid gap-2 font-medium text-text">
                연결할 합성 프로젝트
                <select
                  defaultValue={demoProjects[0]?.key}
                  className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                >
                  {demoProjects.map((project) => (
                    <option key={project.key} value={project.key}>
                      {project.title}
                    </option>
                  ))}
                </select>
              </label>
              <TextAreaField
                id="new-inquiry-message"
                label="문의 내용"
                required
                placeholder="합성 문의 내용을 입력"
              />
              <Button type="submit">
                <MailPlus aria-hidden="true" className="size-4" />
                등록 미리보기
              </Button>
              {inquiryNotice && (
                <p role="status" className="text-sm leading-5 text-muted-text">
                  {inquiryNotice}
                </p>
              )}
            </form>
          </details>
        </Card>

        <div className="col-span-full grid content-start gap-6 xl:col-span-8">
          {!selectedItem ? (
            <StatePanel
              state="empty"
              title="선택된 문의가 없습니다."
              message="목록에서 합성 문의를 선택하거나 검색 조건을 변경하세요."
            />
          ) : (
            <>
              <Card className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <p className="text-sm font-medium text-muted-text">
                      {selectedItem.senderLabel} · {selectedItem.receivedLabel}
                    </p>
                    <h3 className="mt-1 text-xl font-semibold text-navigation">
                      {selectedItem.subject}
                    </h3>
                    {selectedProject && (
                      <Link
                        to={`/projects/${selectedProject.key}`}
                        className="mt-2 inline-flex min-h-11 items-center font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-primary"
                      >
                        프로젝트: {selectedProject.title}
                      </Link>
                    )}
                  </div>
                  <StatusLabel status={selectedItem.agentStatus} />
                </div>
                <div className="mt-5 rounded-card bg-background p-4">
                  <h4 className="font-semibold text-navigation">고객 문의 원문 · 합성</h4>
                  <p className="mt-2 whitespace-pre-wrap leading-6 text-text">
                    {selectedItem.originalMessage}
                  </p>
                </div>
              </Card>

              {selectedItem.agentStatus === 'failed' ? (
                <StatePanel
                  state="error"
                  title="Agent 실패 상태 UI 예시"
                  message="실제 Agent 실행 실패가 아닙니다. 재실행 요청이나 외부 호출은 발생하지 않았습니다."
                />
              ) : (
                <Card className="p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <Sparkles aria-hidden="true" className="size-5 text-primary" />
                      <h3 className="text-lg font-semibold text-navigation">
                        요구사항 분석 결과 미리보기
                      </h3>
                    </div>
                    <Button
                      type="button"
                      className="!bg-slate-100 !text-navigation hover:!bg-slate-200"
                      onClick={() => setAnalysisVisible((visible) => !visible)}
                    >
                      {analysisVisible ? '미리보기 접기' : '미리보기 보기'}
                    </Button>
                  </div>
                  {analysisVisible && (
                    <div className="mt-4 grid gap-4 xl:grid-cols-2">
                      <StatePanel
                        state="content"
                      >
                        <div className="rounded-card border border-slate-200 p-4">
                          <p className="text-sm font-semibold text-navigation">
                            시연용 요약 · 실제 AI 분석 아님
                          </p>
                          <p className="mt-2 leading-6 text-text">
                            {selectedItem.analysisSummary}
                          </p>
                        </div>
                      </StatePanel>
                      <div className="rounded-card border border-amber-200 bg-amber-50 p-4">
                        <h4 className="font-semibold text-amber-950">
                          누락 정보 · 사람 확인 필요
                        </h4>
                        {selectedItem.missingRequirements.length ? (
                          <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-amber-950">
                            {selectedItem.missingRequirements.map((item) => (
                              <li key={item}>{item}</li>
                            ))}
                          </ul>
                        ) : (
                          <p className="mt-2 text-sm text-amber-950">
                            확인이 필요한 항목이 없습니다. (합성 상태)
                          </p>
                        )}
                      </div>
                    </div>
                  )}
                  <p className="mt-4 text-sm text-muted-text">
                    이 화면은 저장된 공식 Agent Mock이 아니라 Frontend 전용 합성 UI
                    시나리오입니다.
                  </p>
                </Card>
              )}

              <Card className="p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-lg font-semibold text-navigation">
                      답변 초안 편집
                    </h3>
                    <p className="mt-1 text-sm text-muted-text">
                      입력은 이 페이지의 로컬 상태에만 반영되며 서버에 저장되지 않습니다.
                    </p>
                  </div>
                  <DemoBadge tone="warning">발송 비활성화</DemoBadge>
                </div>
                {selectedItem.agentStatus === 'waiting_human' ? (
                  <StatePanel
                    state="waiting_human"
                    title="답변을 보내기 전 사람 확인이 필요합니다."
                    message="실제 발송 기능은 구현하지 않았습니다."
                  />
                ) : (
                  <TextAreaField
                    id="inbox-reply-draft"
                    label="답변 초안"
                    rows={5}
                    value={draft}
                    onChange={(event) => {
                      setDraftsByKey((current) => ({
                        ...current,
                        [selectedItem.scenarioKey]: event.target.value,
                      }))
                      setDraftNoticesByKey((current) => ({
                        ...current,
                        [selectedItem.scenarioKey]: '',
                      }))
                    }}
                    placeholder="시연 초안이 없는 상태입니다."
                    helperText="실제 이메일 발송 또는 저장은 실행되지 않습니다."
                  />
                )}
                <div className="mt-4 flex flex-wrap gap-3">
                  <Button
                    type="button"
                    onClick={() =>
                      setDraftNoticesByKey((current) => ({
                        ...current,
                        [selectedItem.scenarioKey]:
                          'UI MOCK: 초안은 저장되지 않았습니다. Backend 연결 전 입력 미리보기만 확인했습니다.',
                      }))
                    }
                  >
                    초안 저장 미리보기
                  </Button>
                  <Button type="button" disabled>
                    <Send aria-hidden="true" className="size-4" />
                    이메일 발송 비활성화
                  </Button>
                </div>
                {notice && (
                  <p role="status" className="mt-3 text-sm text-muted-text">
                    {notice}
                  </p>
                )}
              </Card>
            </>
          )}
        </div>
      </section>
    </FeaturePage>
  )
}

export default InboxPage
