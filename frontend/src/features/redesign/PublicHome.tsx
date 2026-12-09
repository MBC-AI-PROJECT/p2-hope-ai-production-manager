import { Link } from 'react-router-dom'
import PortfolioShowcase from '../dashboard/PortfolioShowcase'

export default function PublicHome() {
  return (
    <main className="min-h-screen bg-background text-navigation">
      <header className="border-b border-slate-200 bg-surface">
        <div className="mx-auto max-w-6xl px-5 py-5 font-bold">HOPE</div>
      </header>
      <div className="mx-auto max-w-6xl space-y-8 px-5 py-9 sm:py-12">
        <section className="rounded-card bg-navigation px-6 py-10 text-white sm:px-12 sm:py-14">
          <p className="text-sm font-semibold text-sky-200">HOPE 영상 제작</p>
          <h1 className="mt-3 text-3xl font-bold sm:text-5xl">영상 제작을 한곳에서</h1>
          <p className="mt-4 max-w-xl leading-relaxed text-slate-200">
            브랜드와 제품의 이야기를 영상으로 만듭니다. HOPE는 영상 기획부터 제작, 납품까지 함께합니다.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/client" className="rounded-input bg-white px-5 py-3 font-semibold text-navigation hover:bg-sky-100">CLIENT · {import.meta.env.VITE_OFFICE_CANDIDATE === '1' ? '고객 로그인' : '고객 시연'}</Link>
            <Link to="/admin" className="rounded-input border border-white/60 px-5 py-3 font-semibold hover:bg-white/10">ADMIN · {import.meta.env.VITE_OFFICE_CANDIDATE === '1' ? '관리자 로그인' : '내부 시연'}</Link>
          </div>
        </section>
        <PortfolioShowcase showProjectLinks={false} />
      </div>
    </main>
  )
}
