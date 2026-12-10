import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { X } from 'lucide-react'
import FeatureNavigation from './FeatureNavigation'

type SidebarProps = {
  office?: boolean
  mobileOpen: boolean
  onMobileClose: () => void
}

function Sidebar({ office, mobileOpen, onMobileClose }: SidebarProps) {
  const mobileDialogRef = useRef<HTMLDialogElement>(null)
  const closeButtonRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    const dialog = mobileDialogRef.current
    if (!dialog) return

    if (mobileOpen && !dialog.open) {
      dialog.showModal()
      closeButtonRef.current?.focus()
    } else if (!mobileOpen && dialog.open) {
      dialog.close()
    }
  }, [mobileOpen])

  return (
    <>
      <aside
        aria-label="HOPE AI Production Manager navigation"
        className="editorial-sidebar editorial-admin-sidebar"
      >
        <div className="editorial-sidebar-brand">
          <Link to="/">{office ? 'MY AI OFFICE' : 'HOPE / STUDIO'}</Link>
          <p>ADMIN</p>
        </div>
        <FeatureNavigation office={office} />
        <div className="editorial-sidebar-footer">TEAM HOPE</div>
      </aside>

      <dialog
        ref={mobileDialogRef}
        id="mobile-navigation"
        aria-labelledby="mobile-navigation-title"
        onKeyDown={(event) => {
          if (event.key === 'Escape') {
            event.preventDefault()
            onMobileClose()
          }
        }}
        onCancel={(event) => {
          event.preventDefault()
          onMobileClose()
        }}
        className="fixed inset-y-0 left-0 m-0 h-dvh max-h-none w-sidebar max-w-[85vw] border-0 bg-navigation p-0 text-white shadow-xl backdrop:bg-slate-950/60 lg:hidden editorial-mobile-sidebar"
      >
        <div className="flex h-full flex-col px-4 py-5">
          <div className="mb-6 flex items-center justify-between gap-3">
            <div className="editorial-sidebar-brand !m-0 !border-0 !p-0">
              <div>
                <h2
                  id="mobile-navigation-title"
                  className="text-xl font-extrabold leading-tight tracking-tight"
                >
                  {office ? 'MY AI OFFICE' : 'HOPE / STUDIO'}
                </h2>
                <p>ADMIN</p>
              </div>
            </div>
            <button
              ref={closeButtonRef}
              type="button"
              aria-label="메뉴 닫기"
              onClick={onMobileClose}
              className="flex size-11 items-center justify-center rounded-input text-white hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              <X aria-hidden="true" className="size-5" />
            </button>
          </div>
          <FeatureNavigation office={office} onNavigate={onMobileClose} />
        </div>
      </dialog>
    </>
  )
}

export default Sidebar
