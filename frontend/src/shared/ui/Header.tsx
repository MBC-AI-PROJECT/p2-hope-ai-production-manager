import type { ReactNode, RefObject } from 'react'
import { Menu } from 'lucide-react'
import { useLocation, useMatch } from 'react-router-dom'
import { usesBackendProjectData } from '../../features/projects/projectReadMode'
import ModeLabel from './ModeLabel'
import { projectReadEnabled } from '../api/projectReadApi'

const pageTitles: Record<string, string> = {
  '/dashboard': '오늘의 업무',
  '/inbox': '고객 상담',
  '/projects': '프로젝트',
  '/estimates': '견적',
  '/approvals': '승인',
  '/invoices': '인보이스',
  '/agent-log': 'AI 업무 기록',
  '/approvals/review': '승인 검토',
  '/invoices/draft': '인보이스 초안',
  '/agent-log/details': 'AI 업무 기록 상세',
  '/agent-log/reader-preflight': '시스템 연결 확인',
  '/admin/manager': 'AI PROJECT MANAGER',
  '/admin/center': '관리자 센터',
}

function getPageTitle(pathname: string) {
  if (pageTitles[pathname]) return pageTitles[pathname]
  if (pathname.startsWith('/projects/')) return '프로젝트 상세'
  if (pathname.startsWith('/estimates/')) return '견적 상세'
  return 'Page not found'
}

type HeaderProps = {
  menuOpen: boolean
  onMenuClick: () => void
  menuButtonRef: RefObject<HTMLButtonElement | null>
  actions?: ReactNode
  office?: boolean
}

function Header({
  menuOpen,
  onMenuClick,
  menuButtonRef,
  actions,
  office,
}: HeaderProps) {
  const { pathname, search } = useLocation()
  const projects = useMatch('/projects')
  const project = useMatch('/projects/:projectKey')
  const integrationDemo = pathname === '/agent-log/reader-preflight' || ((projects || project) &&
    usesBackendProjectData(new URLSearchParams(search), project?.params.projectKey))
  const readerUnavailable = Boolean((projects || project) && new URLSearchParams(search).get('source') === 'backend' && !projectReadEnabled)
  const title = getPageTitle(pathname)
  const editorialPage = office && ['/dashboard', '/inbox', '/projects', '/admin/manager'].includes(pathname)
  const dashboardWithAnalysis =
    pathname === '/dashboard' && import.meta.env.DEV && import.meta.env.MODE === 'step10a'

  return (
    <header className={office ? 'editorial-admin-header' : 'sticky top-0 z-30 flex h-header items-center justify-between gap-4 border-b border-slate-200 bg-surface px-4 sm:px-6'}>
      <div className="flex min-w-0 items-center gap-3">
        <button
          ref={menuButtonRef}
          type="button"
          aria-label={office ? "메뉴 열기" : "Open navigation menu"}
          aria-controls="mobile-navigation"
          aria-expanded={menuOpen}
          onClick={onMenuClick}
          className="flex size-11 shrink-0 items-center justify-center rounded-input text-navigation hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary lg:hidden"
        >
          <Menu aria-hidden="true" className="size-5" />
        </button>
        <div className="min-w-0">
          <p className="hidden text-xs text-muted-text sm:block">
            {office ? 'HOPE / ADMIN' : 'HOPE / 관리자 시연'}
          </p>
          {!editorialPage && <h1 className="truncate text-base font-semibold text-navigation">{title}</h1>}
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-3">
        {!office && (readerUnavailable ? <span className="text-sm text-muted-text">Backend 미연결</span> : <ModeLabel mode={dashboardWithAnalysis ? '시연 모드' : integrationDemo ? 'INTEGRATION DEMO' : 'UI MOCK'} />)}
        {actions}
      </div>
    </header>
  )
}

export default Header
