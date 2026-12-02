import { useRef, useState } from 'react'
import { Outlet } from 'react-router-dom'
import Header from './Header'
import Sidebar from './Sidebar'

function AppShell() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const menuButtonRef = useRef<HTMLButtonElement>(null)

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar
        mobileOpen={mobileMenuOpen}
        onMobileClose={() => setMobileMenuOpen(false)}
      />
      <div className="flex min-w-0 flex-1">
        <div className="min-w-0 flex-1">
          <Header
            menuOpen={mobileMenuOpen}
            onMenuClick={() => setMobileMenuOpen(true)}
            menuButtonRef={menuButtonRef}
          />
          <main id="main-content" className="min-w-0">
            <Outlet />
          </main>
        </div>
        <aside
          aria-label="Evidence panel extension area"
          className="hidden shrink-0 border-l border-slate-200 bg-surface p-6 xl:block xl:w-evidence"
        >
          <h2 className="font-semibold text-navigation">Evidence Panel</h2>
          <p className="mt-2 text-sm leading-6 text-muted-text">
            공통 Evidence 패널 확장 영역입니다. 실제 근거 데이터는 아직
            연결되지 않았습니다.
          </p>
        </aside>
      </div>
    </div>
  )
}

export default AppShell
