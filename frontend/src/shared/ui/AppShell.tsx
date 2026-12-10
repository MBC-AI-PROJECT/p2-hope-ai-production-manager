import { useEffect, useRef, useState } from 'react'
import { Outlet } from 'react-router-dom'
import { BookOpenText } from 'lucide-react'
import '../../features/redesign/editorial.css'
import EvidencePanel from '../../features/evidence/EvidencePanel'
import Button from './Button'
import Header from './Header'
import Sidebar from './Sidebar'

function AppShell({ logout, error }: { logout?: () => Promise<void>; error?: string }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [evidenceOpen, setEvidenceOpen] = useState(false)
  const menuButtonRef = useRef<HTMLButtonElement>(null)
  const evidenceButtonRef = useRef<HTMLButtonElement>(null)
  const evidenceHeadingRef = useRef<HTMLHeadingElement>(null)
  const evidenceCloseButtonRef = useRef<HTMLButtonElement>(null)
  const wasEvidenceOpenRef = useRef(false)

  useEffect(() => {
    if (evidenceOpen) {
      evidenceHeadingRef.current?.focus()
    } else if (wasEvidenceOpenRef.current) {
      evidenceButtonRef.current?.focus()
    }
    wasEvidenceOpenRef.current = evidenceOpen
  }, [evidenceOpen])

  return (
    <div className={logout ? 'editorial editorial-shell editorial-admin hope-tone' : 'hope-tone editorial-shell editorial-admin'}>
      <Sidebar
        office={Boolean(logout)}
        mobileOpen={mobileMenuOpen}
        onMobileClose={() => setMobileMenuOpen(false)}
      />
      <div className="flex min-w-0 flex-1">
        <div className="min-w-0 flex-1">
          <Header
            office={Boolean(logout)}
            menuOpen={mobileMenuOpen}
            onMenuClick={() => setMobileMenuOpen(true)}
            menuButtonRef={menuButtonRef}
            actions={
              <>
              <Button
                ref={evidenceButtonRef}
                type="button"
                aria-controls="evidence-panel"
                aria-expanded={evidenceOpen}
                onClick={() => setEvidenceOpen((open) => !open)}
                className="editorial-button-quiet hidden !border !border-slate-200 !bg-transparent !text-primary hover:!bg-slate-100 xl:inline-flex"
              >
                <BookOpenText aria-hidden="true" className="size-4" />
                근거 보기
              </Button>
              {logout && <Button type="button" onClick={logout}>로그아웃</Button>}
              </>
            }
          />
          <main id="main-content" className="min-w-0">
            {error && <p role="alert" className="editorial-alert mx-4 my-3">{error}</p>}
            <Outlet />
          </main>
        </div>
        {evidenceOpen && (
          <EvidencePanel
            headingRef={evidenceHeadingRef}
            closeButtonRef={evidenceCloseButtonRef}
            onClose={() => setEvidenceOpen(false)}
          />
        )}
      </div>
    </div>
  )
}

export default AppShell
