import { FlaskConical } from 'lucide-react'

function DemoNotice() {
  return (
    <aside
      role="note"
      className="col-span-full flex items-start gap-3 rounded-card border border-amber-200 bg-amber-50 p-4 text-amber-950"
    >
      <FlaskConical aria-hidden="true" className="mt-0.5 size-5 shrink-0" />
      <div>
        <p className="font-semibold">UI MOCK · 합성 시연 화면</p>
        <p className="mt-1 text-sm leading-5">
          표시된 상태와 수치는 고정된 UI 예시입니다. 실제 고객·프로젝트 데이터,
          AI 실행, 승인, 저장, 발송 또는 금액 계산 결과가 아닙니다.
        </p>
      </div>
    </aside>
  )
}

export default DemoNotice
