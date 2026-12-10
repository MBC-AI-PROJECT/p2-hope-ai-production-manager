import { NavLink } from 'react-router-dom'

const navigationItems: {
  to: string
  label: string
}[] = [
  { to: '/dashboard', label: '오늘의 업무' },
  { to: '/admin/manager', label: 'AI PROJECT MANAGER' },
  { to: '/inbox', label: '고객 상담' },
  { to: '/projects', label: '프로젝트' },
  { to: '/admin/center', label: '관리자 센터' },
  { to: '/', label: '시연 종료' },
]

const officeNavigation = [
  navigationItems[0], navigationItems[2], navigationItems[3],
  { ...navigationItems[1], label: 'AI Project Manager' }, navigationItems[4],
]

type FeatureNavigationProps = {
  office?: boolean
  compact?: boolean
  onNavigate?: () => void
}

function FeatureNavigation({
  office,
  onNavigate,
}: FeatureNavigationProps) {
  return (
    <nav aria-label="관리자 메뉴">
      <ul className="editorial-nav m-0 p-0">
        {(office ? officeNavigation : navigationItems).map(({ to, label }) => (
          <li key={to}>
            <NavLink
              to={to}
              end={to === '/dashboard' || to === '/'}
              aria-label={label}
              onClick={onNavigate}
            >
              <span>{label}</span>
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}

export default FeatureNavigation
