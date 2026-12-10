import {
  Bot,
  Folder,
  Inbox,
  LayoutDashboard,
  LogOut,
  ShieldCheck,
  type LucideIcon,
} from 'lucide-react'
import { NavLink } from 'react-router-dom'

const navigationItems: {
  to: string
  label: string
  Icon: LucideIcon
}[] = [
  { to: '/dashboard', label: '오늘의 업무', Icon: LayoutDashboard },
  { to: '/admin/manager', label: 'AI PROJECT MANAGER', Icon: Bot },
  { to: '/inbox', label: '고객 상담', Icon: Inbox },
  { to: '/projects', label: '프로젝트', Icon: Folder },
  { to: '/admin/center', label: '관리자 센터', Icon: ShieldCheck },
  { to: '/', label: '시연 종료', Icon: LogOut },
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
  compact = false,
  onNavigate,
}: FeatureNavigationProps) {
  return (
    <nav aria-label="관리자 메뉴">
      <ul className={office ? 'editorial-nav' : 'grid list-none gap-1 p-0'}>
        {(office ? officeNavigation : navigationItems).map(({ to, label, Icon }) => (
          <li key={to}>
            <NavLink
              to={to}
              end={to === '/dashboard' || to === '/'}
              title={compact ? label : undefined}
              aria-label={label}
              onClick={onNavigate}
              className={office ? undefined : ({ isActive }) =>
                [
                  'flex min-h-11 items-center gap-3 rounded-input px-3 py-2 text-sm font-medium',
                  'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white',
                  isActive
                    ? 'bg-white/15 text-white'
                    : 'text-slate-300 hover:bg-white/10 hover:text-white',
                  compact ? 'justify-center xl:justify-start' : '',
                ].join(' ')
              }
            >
              {!office && <Icon aria-hidden="true" className="size-5 shrink-0" />}
              <span className={compact && !office ? 'hidden xl:inline' : ''}>
                {label}
              </span>
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}

export default FeatureNavigation
