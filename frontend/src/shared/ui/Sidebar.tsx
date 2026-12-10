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
        className={office ? 'editorial-sidebar editorial-admin-sidebar' : 'sticky top-0 hidden h-screen shrink-0 flex-col bg-navigation text-white lg:flex lg:w-20 xl:w-sidebar'}
      >
        {office ? (
          <div className="editorial-sidebar-brand">
            <Link to="/">MY AI OFFICE</Link>
            <p>ADMIN</p>
          </div>
        ) : (
          <div className="mx-4 my-5 flex items-center gap-3 xl:mx-5">
            <span
              aria-hidden="true"
              className="flex size-10 shrink-0 items-center justify-center rounded-card bg-primary font-bold"
            >
              H
            </span>
            <div className="hidden min-w-0 xl:block">
              <p className="font-semibold leading-tight">HOPE</p>
              <p className="mt-1 text-xs leading-tight text-slate-300">
                AI Production Manager
              </p>
            </div>
          </div>
        )}
        <div className={office ? undefined : 'px-3'}>
          <FeatureNavigation office={office} compact />
        </div>
        {office && <div className="editorial-sidebar-footer">TEAM HOPE</div>}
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
        className={"fixed inset-y-0 left-0 m-0 h-dvh max-h-none w-sidebar max-w-[85vw] border-0 bg-navigation p-0 text-white shadow-xl backdrop:bg-slate-950/60 lg:hidden" + (office ? " editorial-mobile-sidebar" : "")}
      >
        <div className="flex h-full flex-col px-4 py-5">
          <div className="mb-6 flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <span
                aria-hidden="true"
                className="flex size-10 items-center justify-center rounded-card bg-primary font-bold"
              >
                H
              </span>
              <div>
                <h2
                  id="mobile-navigation-title"
                  className="font-semibold leading-tight"
                >
                  {office ? 'MY AI OFFICE' : 'HOPE'}
                </h2>
                <p className="mt-1 text-xs text-slate-300">
                  {office ? 'ADMIN' : 'AI Production Manager'}
                </p>
              </div>
            </div>
            <button
              ref={closeButtonRef}
              type="button"
              aria-label={office ? "메뉴 닫기" : "Close navigation menu"}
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
