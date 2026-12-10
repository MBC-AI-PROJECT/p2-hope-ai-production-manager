import OfficePMProvider from './OfficePMProvider'
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'

import Button from '../../shared/ui/Button'
import { formatOfficeTime, OfficeRequestError, officeErrorMessage } from './officePresentation'
import { request, type Role, type Project, type Message } from './officeApi'

export default function OfficeCandidate({ role, children }: { role: Role; children?: (logout: () => Promise<void>, error: string) => ReactNode }) {
  const { pathname } = useLocation()
  const [active, setActive] = useState<Role | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [view, setView] = useState<{key: string; projects: Project[]; messages: Message[]; updated: number} | null>(null)
  const [readError, setReadError] = useState<{key: string; text: string} | null>(null)
  const [receipt, setReceipt] = useState<{project_id: string; message_id: string} | null>(null)
  const [refresh, setRefresh] = useState(0)
  const [busy, setBusy] = useState(false)
  const retry = useRef({ body: '', key: '' })
  const home = '/client'
  const inquiry = pathname === '/client/inquiry'
  const list = pathname === '/client/projects'
  const conversation = pathname.startsWith('/client/messages/')
  const projectPath = '/projects/' + encodeURIComponent(pathname.split('/').at(-1) ?? '')
  function fail(e: unknown, action: 'login' | 'save' | 'session' = 'session') {
    if (e instanceof OfficeRequestError && e.status === 401) {
      setActive(null); setReceipt(null); setView(null)
    }
    setError(officeErrorMessage(e, action))
  }
  useEffect(() => {
    let live = true
    request<{role: Role}>('/session').then(s => { if (live) setActive(s.role) })
      .catch(e => { if (live && !(e instanceof OfficeRequestError && e.status === 401)) fail(e) })
      .finally(() => { if (live) setLoading(false) })
    return () => { live = false }
  }, [])
  useEffect(() => {
    if (active !== role) return
    let live = true
    const check = () => request('/session').catch(e => { if (live) fail(e) })
    const timer = window.setInterval(check, 30000)
    window.addEventListener('focus', check)
    return () => { live = false; window.clearInterval(timer); window.removeEventListener('focus', check) }
  }, [active, role])
  useEffect(() => {
    if (active !== role) return
    let live = true
    const load = async () => {
      if (list) {
        const data = await request<{items: Project[]}>('/projects')
        if (live) setView({key: pathname, projects: data.items, messages: [], updated: Date.now()})
      } else if (conversation) {
        const [project, thread] = await Promise.all([
          request<Project>(projectPath), request<{items: Message[]}>(projectPath + '/messages'),
        ])
        if (live) setView({key: pathname, projects: [project], messages: thread.items, updated: Date.now()})
      } else return
      if (live) setReadError(null)
    }
    load().catch(e => {
      if (!live) return
      if (e instanceof OfficeRequestError && e.status === 401) fail(e)
      else setReadError({key: pathname, text: officeErrorMessage(e, 'read')})
    })
    return () => { live = false }
  }, [active, role, list, conversation, projectPath, pathname, refresh])
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const form = event.currentTarget
    const fields = new FormData(form)
    setBusy(true); setError(''); setReceipt(null)
    try {
      if (active !== role) {
        const result = await request<{role: Role}>('/login', Object.fromEntries(fields))
        if (result.role !== role) {
          await request('/logout', {})
          setActive(null); setError('선택한 업무 공간과 계정 역할이 다릅니다.')
        } else setActive(result.role)
      } else {
        const payload = inquiry ? { title: fields.get('title'), body: fields.get('body'),
          shoot_date: fields.get('shoot_date') || null, budget_krw: fields.get('budget') ? Number(fields.get('budget')) : null } :
          { body: fields.get('body') }
        const path = inquiry ? '/inquiries' : projectPath + '/messages'
        const body = JSON.stringify([path, payload])
        if (retry.current.body !== body) retry.current = { body, key: crypto.randomUUID() }
        const saved = await request<{project_id: string; message_id: string}>(path, payload, retry.current.key)
        setReceipt(saved); retry.current.body = ''; form.reset(); setRefresh(v => v + 1)
      }
    } catch (e) { fail(e, active === role ? 'save' : 'login') } finally { setBusy(false) }
  }
  const login = active !== role
  const input = 'mt-1 block w-full rounded-input border border-slate-300 bg-white p-3'
  const visibleView = view?.key === pathname ? view : null
  const visibleReadError = readError?.key === pathname ? readError.text : null
  async function logout() {
    try { await request('/logout', {}); window.location.assign('/') } catch (e) { fail(e) }
  }
  if (!loading && !login && role === 'ADMIN' && children) return <OfficePMProvider>{children(logout, error)}</OfficePMProvider>
  return <main className="mx-auto max-w-4xl space-y-5 px-4 py-5 sm:px-6 text-navigation">
    <header className="flex flex-wrap items-center justify-between gap-3"><Link to="/">HOPE</Link>
      <span>격리 개발 DB · {role === 'CLIENT' ? '고객' : '관리자'}</span>
      {active && <Button type="button" onClick={logout}>로그아웃</Button>}
    </header>
    {error && <p role="alert" className="rounded-input bg-amber-50 p-3 text-amber-900">{error}</p>}
    {loading ? <p>세션 확인 중</p> : login ? <form onSubmit={submit} className="grid max-w-md gap-4">
      <h1 className="text-2xl font-semibold">{role === 'ADMIN' ? '관리자 로그인' : '고객 로그인'}</h1><label>계정<input name="username" required autoComplete="username" className={input}/></label>
      <label>비밀번호<input name="password" required type="password" autoComplete="current-password" className={input}/></label>
      <Button type="submit" disabled={busy}>{busy ? '확인 중' : '로그인'}</Button>
    </form> : <>
      <nav aria-label="고객 메뉴" className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[[home, '홈'], ['/client/inquiry', '제작 문의'], ['/client/projects', '내 프로젝트']].map(([to, name]) =>
          <NavLink key={to} to={to} end className={({isActive}) =>
            'rounded-input px-3 py-2 font-medium ' + (isActive ? 'bg-slate-100 text-primary' : 'hover:bg-slate-50')}>{name}</NavLink>)}
      </nav>
        <h1 className="text-2xl font-semibold">{list ? '내 프로젝트' : inquiry ? '제작 문의' : conversation ? '프로젝트 메시지' : '고객 홈'}</h1>
        {(inquiry || (conversation && visibleView && !visibleReadError)) && <form onSubmit={submit} className="grid max-w-2xl gap-4 rounded-card border border-slate-200 p-4">
          {inquiry && <><label>프로젝트 제목<input className={input} name="title" required maxLength={160}/></label>
            <label>희망 촬영일 (선택)<input className={input} type="date" name="shoot_date"/></label>
            <label>예상 예산 (원, 선택)<input className={input} type="number" min="0" step="1" name="budget"/></label></>}
          <label>요청 원문<textarea className={input} name="body" rows={5} required maxLength={4000}/></label>
          <Button type="submit" disabled={busy} className="justify-self-start">{busy ? '저장 중' : inquiry ? '문의 등록' : '답변 등록'}</Button>
          {receipt && <p role="status" className="[overflow-wrap:anywhere]">저장 완료 · <Link className="text-primary underline" to={'/client/messages/' + encodeURIComponent(receipt.project_id)}>
            {receipt.project_id}
          </Link> · {receipt.message_id}</p>}
        </form>}
        {!list && !inquiry && !conversation && <p>제작 문의를 등록하거나 내 프로젝트에서 기존 문의를 확인하세요.</p>}
        {(list || conversation) && (visibleReadError
          ? <p role="alert">{visibleReadError}</p>
          : !visibleView ? <p role="status">불러오는 중입니다.</p>
          : <>
            <p className="text-sm text-muted-text">조회 시각 {formatOfficeTime(visibleView.updated)}</p>
            {list && (visibleView.projects.length === 0 ? <p>등록된 프로젝트가 없습니다.</p> :
              <ul className="grid gap-3">{visibleView.projects.map(p => <li key={p.project_id} className="rounded-card border border-slate-200 p-4">
                <Link className="font-semibold text-primary [overflow-wrap:anywhere]" to={'/client/messages/' + encodeURIComponent(p.project_id)}>{p.title}</Link>
                <p className="text-sm text-muted-text [overflow-wrap:anywhere]">{p.project_id}</p>
              </li>)}</ul>)}
            {conversation && <>
              <h2 className="text-lg font-semibold [overflow-wrap:anywhere]">{visibleView.projects[0]?.title}</h2>
              <p className="text-sm text-muted-text [overflow-wrap:anywhere]">{visibleView.projects[0]?.project_id}</p>
              {visibleView.messages.length === 0 ? <p>저장된 메시지가 없습니다.</p> :
                <ul className="grid gap-3">{visibleView.messages.map(m => <li key={m.message_id} className="rounded-card border border-slate-200 p-4">
                  <p className="whitespace-pre-wrap [overflow-wrap:anywhere]">{m.body}</p>
                  <p className="mt-2 text-sm text-muted-text [overflow-wrap:anywhere]">{m.author} · {formatOfficeTime(m.created_at)} · {m.message_id}</p>
                </li>)}</ul>}
            </>}
          </>)}
    </>}
  </main>
}
