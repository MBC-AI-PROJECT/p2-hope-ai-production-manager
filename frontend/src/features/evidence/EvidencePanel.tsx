import { useMemo, useState, type RefObject, type FormEvent } from 'react'
import { BookOpenText, Search, X } from 'lucide-react'
import { demoEvidence } from '../../mocks/ui-demo/demoData'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import StatePanel from '../../shared/ui/StatePanel'
import TextAreaField from '../../shared/ui/TextAreaField'

type EvidencePreviewState = 'results' | 'loading' | 'empty' | 'error'

type EvidencePanelProps = {
  headingRef: RefObject<HTMLHeadingElement | null>
  closeButtonRef: RefObject<HTMLButtonElement | null>
  onClose: () => void
}

function EvidencePanel({
  headingRef,
  closeButtonRef,
  onClose,
}: EvidencePanelProps) {
  const [query, setQuery] = useState('')
  const [submittedQuery, setSubmittedQuery] = useState('')
  const [previewState, setPreviewState] =
    useState<EvidencePreviewState>('results')
  const [selectedKey, setSelectedKey] = useState<string | null>(null)

  const results = useMemo(() => {
    const normalizedQuery = submittedQuery.trim().toLocaleLowerCase()
    if (!normalizedQuery) return demoEvidence

    return demoEvidence.filter((item) =>
      [
        item.title,
        item.projectLabel,
        item.sourceLabel,
        item.excerpt,
      ].some((value) => value.toLocaleLowerCase().includes(normalizedQuery)),
    )
  }, [submittedQuery])

  const selectedEvidence =
    results.find((item) => item.scenarioKey === selectedKey) ?? results[0]

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmittedQuery(query)
    setSelectedKey(null)
    setPreviewState('results')
  }

  return (
    <aside
      id="evidence-panel"
      aria-labelledby="evidence-panel-title"
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          event.preventDefault()
          onClose()
        }
      }}
      className="hidden h-full min-h-0 w-evidence shrink-0 flex-col border-l border-slate-200 bg-surface xl:flex"
    >
      <div className="flex items-start justify-between gap-3 border-b border-slate-200 p-5">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-primary">
            UI MOCK
          </p>
          <h2
            ref={headingRef}
            id="evidence-panel-title"
            tabIndex={-1}
            className="mt-1 text-lg font-semibold text-navigation focus-visible:outline-2 focus-visible:outline-primary"
          >
            Evidence Panel
          </h2>
        </div>
        <button
          ref={closeButtonRef}
          type="button"
          aria-label="근거 패널 닫기"
          onClick={onClose}
          className="flex size-11 shrink-0 items-center justify-center rounded-input text-navigation hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
        >
          <X aria-hidden="true" className="size-5" />
        </button>
      </div>

      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-5">
        <p className="text-sm leading-5 text-muted-text">
          화면 검토용 합성 자료만 표시합니다. 실제 RAG 검색, 출처 검증 또는
          원문 조회는 연결되어 있지 않습니다.
        </p>
        <form onSubmit={handleSearch} className="grid gap-3">
          <TextAreaField
            id="evidence-search-query"
            label="근거 검색 미리보기"
            rows={2}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="합성 자료 안에서 검색"
          />
          <Button type="submit">
            <Search aria-hidden="true" className="size-4" />
            검색 미리보기
          </Button>
        </form>

        <div className="grid gap-2">
          <label
            htmlFor="evidence-preview-state"
            className="text-sm font-medium text-text"
          >
            UI 상태 미리보기
          </label>
          <select
            id="evidence-preview-state"
            value={previewState}
            onChange={(event) =>
              setPreviewState(event.target.value as EvidencePreviewState)
            }
            className="min-h-11 rounded-input border border-slate-300 bg-surface px-3 text-text focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
          >
            <option value="results">검색 결과</option>
            <option value="loading">로딩 상태</option>
            <option value="empty">근거 부족</option>
            <option value="error">오류 상태</option>
          </select>
        </div>

        <section aria-labelledby="evidence-results-title" className="grid gap-3">
          <h3
            id="evidence-results-title"
            className="font-semibold text-navigation"
          >
            검색 결과 미리보기
          </h3>
          {previewState === 'loading' ? (
            <StatePanel
              state="loading"
              message="로딩 UI 미리보기 · 네트워크 요청 없음"
            />
          ) : previewState === 'error' ? (
            <StatePanel
              state="error"
              title="오류 UI 미리보기"
              message="합성 오류 화면입니다. 실제 검색 요청은 발생하지 않았습니다."
            />
          ) : previewState === 'empty' || results.length === 0 ? (
            <StatePanel
              state="empty"
              title="근거 자료가 없습니다."
              message="검색 조건에 맞는 합성 자료가 없거나 원문 근거가 연결되지 않았습니다."
            />
          ) : (
            <ul className="grid gap-3">
              {results.map((item) => (
                <li key={item.scenarioKey}>
                  <button
                    type="button"
                    aria-pressed={selectedEvidence?.scenarioKey === item.scenarioKey}
                    onClick={() => setSelectedKey(item.scenarioKey)}
                    className="w-full rounded-card border border-slate-200 p-3 text-left hover:border-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary aria-pressed:border-primary aria-pressed:bg-blue-50"
                  >
                    <span className="flex items-start gap-2">
                      <BookOpenText
                        aria-hidden="true"
                        className="mt-0.5 size-4 shrink-0 text-primary"
                      />
                      <span>
                        <span className="block font-medium text-navigation">
                          {item.title}
                        </span>
                        <span className="mt-1 block text-xs text-muted-text">
                          {item.projectLabel}
                        </span>
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        {previewState === 'results' && selectedEvidence && (
          <Card className="p-4">
            <p className="text-xs font-semibold text-primary">
              {selectedEvidence.sourceLabel}
            </p>
            <h3 className="mt-2 font-semibold text-navigation">
              {selectedEvidence.title}
            </h3>
            <p className="mt-2 text-sm leading-6 text-text">
              {selectedEvidence.excerpt}
            </p>
            <dl className="mt-4 grid gap-2 border-t border-slate-200 pt-3 text-sm">
              <div>
                <dt className="font-medium text-muted-text">관련 프로젝트</dt>
                <dd className="mt-1 text-text">{selectedEvidence.projectLabel}</dd>
              </div>
              <div>
                <dt className="font-medium text-muted-text">원문 상태</dt>
                <dd className="mt-1 text-text">{selectedEvidence.originLabel}</dd>
              </div>
            </dl>
            <Button
              type="button"
              disabled
              className="mt-4 w-full !bg-slate-200 !text-slate-600 hover:!bg-slate-200"
            >
              원문 링크 미연결
            </Button>
          </Card>
        )}
      </div>
    </aside>
  )
}

export default EvidencePanel
