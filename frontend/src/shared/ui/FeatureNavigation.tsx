import {
  Activity,
  Calculator,
  FileText,
  Folder,
  Inbox,
  LayoutDashboard,
  ShieldCheck,
  type LucideIcon,
} from 'lucide-react'
import { NavLink } from 'react-router-dom'

const navigationItems: {
  to: string
  label: string
  Icon: LucideIcon
}[] = [
  { to: '/dashboard', label: 'Dashboard', Icon: LayoutDashboard },
  { to: '/inbox', label: 'AI Inbox', Icon: Inbox },
  { to: '/projects', label: 'Projects', Icon: Folder },
  { to: '/estimates', label: 'Estimates', Icon: Calculator },
  { to: '/approvals', label: 'Approvals', Icon: ShieldCheck },
  { to: '/invoices', label: 'Invoices', Icon: FileText },
  { to: '/agent-log', label: 'Agent Logs', Icon: Activity },
]

type FeatureNavigationProps = {
  compact?: boolean
  onNavigate?: () => void
}

function FeatureNavigation({
  compact = false,
  onNavigate,
}: FeatureNavigationProps) {
  return (
    <nav aria-label="Primary navigation">
      <ul className="grid list-none gap-1 p-0">
        {navigationItems.map(({ to, label, Icon }) => (
          <li key={to}>
            <NavLink
              to={to}
              end={to === '/dashboard'}
              title={compact ? label : undefined}
              aria-label={label}
              onClick={onNavigate}
              className={({ isActive }) =>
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
              <Icon aria-hidden="true" className="size-5 shrink-0" />
              <span className={compact ? 'hidden xl:inline' : ''}>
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
