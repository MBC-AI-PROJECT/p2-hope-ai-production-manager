import Card from '../../shared/ui/Card'
import DataTable from '../../shared/ui/DataTable'
import DemoBadge from '../../shared/ui/DemoBadge'

type CountsByPeriod = Record<'today' | 'earlier', Record<string, number>>

type Snapshot = {
  as_of: string
  timezone: string
  states: CountsByPeriod
  tag_counts: CountsByPeriod
}

const verification = [
  { label: '판독 실패 · Office 컨테이너 오류', key: 'INVALID_OFFICE_CONTAINER' },
  { label: '판독 실패 · PDF 읽기 오류', key: 'PDF_READ_ERROR' },
  { label: '정확히 일치하는 중복', key: 'EXACT_DUPLICATE' },
  { label: '보류 · 계약서 가능성', key: 'POSSIBLE_CONTRACT' },
]

const number = new Intl.NumberFormat('ko-KR')

function combinedCounts({ today, earlier }: CountsByPeriod) {
  const keys = new Set([...Object.keys(today), ...Object.keys(earlier)])
  return Object.fromEntries([...keys].map((key) => [key, (today[key] ?? 0) + (earlier[key] ?? 0)]))
}

function Step10aAnalysis() {
  if (!import.meta.env.DEV || import.meta.env.MODE !== 'step10a') return null

  const rawSnapshot = import.meta.env.VITE_STEP10A_SNAPSHOT as string | undefined
  if (!rawSnapshot) {
    return (
      <Card className="col-span-full p-5">
        <h2 className="text-xl font-semibold text-navigation">STEP 10-A 분석</h2>
        <p className="mt-2 text-sm text-muted-text">로컬 재현 패키지의 집계가 필요합니다.</p>
      </Card>
    )
  }

  const snapshot = JSON.parse(rawSnapshot) as Snapshot
  const states = combinedCounts(snapshot.states)
  const tags = Object.entries(combinedCounts(snapshot.tag_counts))
    .sort(([left, leftCount], [right, rightCount]) => rightCount - leftCount || left.localeCompare(right))
  const maxCount = tags[0]?.[1] || 1
  const metrics = [
    ['전체 처리 대상', Object.values(states).reduce((sum, count) => sum + count, 0)],
    ['판독 완료', states.PARSED ?? 0],
    ['판독 실패', (states.INVALID_OFFICE_CONTAINER ?? 0) + (states.PDF_READ_ERROR ?? 0)],
    ['정확 중복', states.EXACT_DUPLICATE ?? 0],
    ['보류', states.POSSIBLE_CONTRACT ?? 0],
  ] as const
  const rows = verification.map(({ key, label }) => ({
    key,
    label,
    today: snapshot.states.today[key] ?? 0,
    earlier: snapshot.states.earlier[key] ?? 0,
    total: states[key] ?? 0,
  }))

  return (
    <section aria-labelledby="step10a-title" className="col-span-full">
      <Card className="grid gap-5 p-5">
        <header>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="step10a-title" className="text-xl font-semibold text-navigation">STEP 10-A 분석</h2>
            <DemoBadge tone="info">실제 자료 기반 · 정적 분석</DemoBadge>
          </div>
          <p className="mt-1 text-sm text-muted-text">
            기준일 <time dateTime={snapshot.as_of}>{snapshot.as_of}</time> ({snapshot.timezone}) · 기준일과 이전 집계 합산
          </p>
          <p className="mt-1 break-all text-sm text-muted-text">
            출처 <code>out/dashboard_metrics_v02.json</code>의 <code>raw_actual_step10a</code>
          </p>
        </header>

        <dl className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5" aria-label="처리 현황">
          {metrics.map(([label, count]) => (
            <div key={label} className="rounded-card border border-slate-200 bg-background p-4">
              <dt className="text-sm font-medium text-muted-text">{label}</dt>
              <dd className="mt-1 text-2xl font-semibold tabular-nums text-navigation">{number.format(count)}건</dd>
            </div>
          ))}
        </dl>

        <div className="grid items-start gap-5 xl:grid-cols-2">
          <section className="min-w-0" aria-labelledby="step10a-tags">
            <h3 id="step10a-tags" className="font-semibold text-navigation">라벨별 문서 수</h3>
            <p className="mt-1 text-sm text-muted-text">한 문서가 여러 라벨에 포함될 수 있습니다.</p>
            <ul className="mt-3 grid gap-2">
              {tags.map(([tag, count]) => (
                <li key={tag} className="grid grid-cols-[minmax(0,2fr)_minmax(0,1fr)_3rem] items-center gap-3 text-sm">
                  <span className="break-words">{tag}</span>
                  <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div className="h-full rounded-full bg-blue-600" style={{ width: `${count / maxCount * 100}%` }} />
                  </div>
                  <span className="text-right tabular-nums">{number.format(count)}건</span>
                </li>
              ))}
            </ul>
          </section>
          <section className="min-w-0" aria-labelledby="step10a-verification">
            <h3 id="step10a-verification" className="mb-3 font-semibold text-navigation">판독 실패·중복·보류 검증표</h3>
            <DataTable
              caption="STEP 10-A 처리 예외 검증표 · 단위 건"
              rows={rows}
              getRowKey={(row) => row.key}
              columns={[
                { key: 'label', header: '검증 항목', render: (row) => row.label },
                { key: 'today', header: '기준일', render: (row) => number.format(row.today) },
                { key: 'earlier', header: '이전', render: (row) => number.format(row.earlier) },
                { key: 'total', header: '합계', render: (row) => number.format(row.total) },
              ]}
            />
          </section>
        </div>
      </Card>
    </section>
  )
}

export default Step10aAnalysis
