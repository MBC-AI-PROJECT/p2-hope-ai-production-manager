import type { ReactNode, RefObject } from 'react'
import { Menu } from 'lucide-react'
import { useLocation, useMatch } from 'react-router-dom'
import { usesBackendProjectData } from '../../features/projects/projectReadMode'
import ModeLabel from './ModeLabel'

const pageTitles: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/inbox': 'AI Inbox',
  '/projects': 'Projects',
  '/estimates': 'Estimates',
  '/approvals': 'Approvals',
  '/invoices': 'Invoices',
  '/agent-log': 'Agent Logs',
  '/approvals/review': 'Approval Review',
  '/invoices/draft': 'Invoice Draft',
  '/agent-log/details': 'Agent Run Detail',
  '/agent-log/reader-preflight': 'Reader Preflight',
}

function getPageTitle(pathname: string) {
  if (pageTitles[pathname]) return pageTitles[pathname]
  if (pathname.startsWith('/projects/')) return 'Project Detail'
  if (pathname.startsWith('/estimates/')) return 'Estimate Detail'
  return 'Page not found'
}

type HeaderProps = {
  menuOpen: boolean
  onMenuClick: () => void
  menuButtonRef: RefObject<HTMLButtonElement | null>
  actions?: ReactNode
}

function Header({
  menuOpen,
  onMenuClick,
  menuButtonRef,
  actions,
}: HeaderProps) {
  const { pathname, search } = useLocation()
  const projects = useMatch('/projects')
  const project = useMatch('/projects/:projectKey')
  const integrationDemo = pathname === '/agent-log/reader-preflight' || ((projects || project) &&
    usesBackendProjectData(new URLSearchParams(search), project?.params.projectKey))
  const title = getPageTitle(pathname)

  return (
    <header className="sticky top-0 z-30 flex h-header items-center justify-between gap-4 border-b border-slate-200 bg-surface px-4 sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          ref={menuButtonRef}
          type="button"
          aria-label="Open navigation menu"
          aria-controls="mobile-navigation"
          aria-expanded={menuOpen}
          onClick={onMenuClick}
          className="flex size-11 shrink-0 items-center justify-center rounded-input text-navigation hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary lg:hidden"
        >
          <Menu aria-hidden="true" className="size-5" />
        </button>
        <div className="min-w-0">
          <p className="hidden text-xs text-muted-text sm:block">
            HOPE / Workspace
          </p>
          <h1 className="truncate text-base font-semibold text-navigation">
            {title}
          </h1>
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-3">
        <ModeLabel mode={integrationDemo ? 'INTEGRATION DEMO' : 'UI MOCK'} />
        {actions}
      </div>
    </header>
  )
}

export default Header
