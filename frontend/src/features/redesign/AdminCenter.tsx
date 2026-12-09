import { Link } from 'react-router-dom'
import Card from '../../shared/ui/Card'
import FeaturePage from '../../shared/ui/FeaturePage'

const links = [
  { to: '/estimates', label: '견적', detail: '견적 목록과 문서 상세 시연' },
  { to: '/approvals', label: '승인', detail: '승인 대기 및 검토 화면 시연' },
  { to: '/invoices', label: '인보이스', detail: '인보이스 목록과 초안 화면 시연' },
  { to: '/agent-log', label: 'AI 업무 기록', detail: '진행 상태와 근거 표시 예시' },
  { to: '/agent-log/reader-preflight', label: '시스템 연결 확인', detail: '기존 Backend 문서 조회 및 Agent 연결 확인' },
]

export default function AdminCenter() {
  return (
    <FeaturePage title="관리자 센터" description="문서 화면과 시스템 연결 상태를 확인하세요." showDemoNotice={false}>
      <Card className="col-span-full p-5">
        <ul className="grid gap-4 sm:grid-cols-2">
          {links.map(({ to, label, detail }) => (
            <li key={to}>
              <Link to={to} className="block h-full rounded-card border border-slate-200 p-4 hover:border-primary">
                <span className="font-semibold text-primary">{label}</span>
                <p className="mt-1 text-sm text-muted-text">{detail}</p>
              </Link>
            </li>
          ))}
          <li className="rounded-card border border-dashed border-slate-300 p-4">일정 · 준비 중</li>
        </ul>
        <p className="mt-4 text-sm text-muted-text">업무 근거 예시는 상단의 근거 보기에서 확인할 수 있습니다.</p>
      </Card>
    </FeaturePage>
  )
}
