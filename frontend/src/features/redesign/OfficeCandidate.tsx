import OfficePMProvider from './OfficePMProvider'
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'

import Button from '../../shared/ui/Button'
import './editorial.css'
import { formatOfficeRequirements, formatOfficeTime, OfficeRequestError, officeErrorMessage } from './officePresentation'
import { request, type Role, type Project, type Message } from './officeApi'

export default function OfficeCandidate({ role, children }: { role: Role; children?: (logout: () => Promise<void>, error: string) => ReactNode }) {
  const { pathname } = useLocation()
  const [active, setActive] = useState<Role | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [view, setView] = useState<{key: string; projects: Project[]; messages: Message[]; updated: number} | null>(null)
  const [readError, setReadError] = useState<{key: string; text: string} | null>(null)
  const [receipt, setReceipt] = useState<{project_id: string; message_id: string; path: string} | null>(null)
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
        setReceipt({ ...saved, path: pathname }); retry.current.body = ''; form.reset(); setRefresh(v => v + 1)
      }
    } catch (e) { fail(e, active === role ? 'save' : 'login') } finally { setBusy(false) }
  }
  const login = active !== role
  const visibleView = view?.key === pathname ? view : null
  const visibleReadError = readError?.key === pathname ? readError.text : null
  async function logout() {
    try { await request('/logout', {}); window.location.assign('/') } catch (e) { fail(e) }
  }
  if (!loading && !login && role === 'ADMIN' && children) return <OfficePMProvider>{children(logout, error)}</OfficePMProvider>
  if (loading || login) {
    return (
      <main className="editorial editorial-login">
        <header className="public-header">
          <Link className="public-brand" to="/">HOPE / STUDIO</Link>
          {active && <Button onClick={logout}>로그아웃</Button>}
        </header>
        <div className="editorial-login-layout">
          <div className="editorial-login-brand">
            <p>HOPE / STUDIO</p>
            <strong>MY AI<br />OFFICE.</strong>
          </div>
          <div className="editorial-login-body">
            <p className="editorial-eyebrow">{role}</p>
            <h1>{role === 'ADMIN' ? '관리자 로그인' : '고객 로그인'}</h1>
            {error && <p role="alert" className="editorial-alert">{error}</p>}
            {loading ? <p role="status">세션 확인 중</p> : (
              <form onSubmit={submit} className="editorial-stack">
                <label>계정<input name="username" required autoComplete="username" className="editorial-field" /></label>
                <label>비밀번호<input name="password" required type="password" autoComplete="current-password" className="editorial-field" /></label>
                <Button type="submit" disabled={busy}>{busy ? '확인 중' : '로그인'}</Button>
              </form>
            )}
          </div>
        </div>
      </main>
    )
  }

  const pageTitle = inquiry ? '어떤 영상을 만들고 싶으신가요?' : list ? '내 프로젝트' : conversation ? '프로젝트 메시지' : '고객 홈'
  const pageLabel = inquiry ? 'NEW INQUIRY' : list ? 'PROJECTS' : conversation ? 'MESSAGES' : 'HOME'
  return (
    <div className="editorial editorial-shell editorial-client">
      <aside className="editorial-sidebar" aria-label="고객 업무 공간">
        <div className="editorial-sidebar-brand">
          <Link to="/">MY AI OFFICE</Link>
          <p>CLIENT</p>
        </div>
        <nav aria-label="고객 메뉴" className="editorial-nav">
          <NavLink to={home} end>홈</NavLink>
          <NavLink to="/client/inquiry">제작 문의</NavLink>
          <NavLink to="/client/projects">내 프로젝트</NavLink>
          {conversation && <NavLink to={pathname}>프로젝트 메시지</NavLink>}
        </nav>
        <div className="editorial-sidebar-footer">TEAM HOPE</div>
      </aside>

      <main className="editorial-page">
        <header className="editorial-page-intro">
          <div className="editorial-page-top">
            <p className="editorial-eyebrow">WORKSPACE / {pageLabel}</p>
            <Button className="editorial-button-quiet" onClick={logout}>로그아웃</Button>
          </div>
          <h1>{pageTitle}</h1>
          {inquiry && <p className="editorial-lead">편하게 작성해 주세요. 필요한 사항은 제작팀과 함께 확인합니다.</p>}
        </header>
        {error && <p role="alert" className="editorial-alert">{error}</p>}
        {inquiry && (
          <form onSubmit={submit} className="editorial-columns client-inquiry">
            <div className="editorial-card editorial-stack">
              <label>프로젝트 제목<input name="title" className="editorial-field" required maxLength={160} placeholder="예시: 브랜드 소개 영상" /></label>
              <label>제작 요청 내용<textarea name="body" className="editorial-field" rows={4} required maxLength={4000} placeholder="영상의 목적이나 원하는 분위기를 알려 주세요." /></label>
              <div className="editorial-field-pair">
                <label>희망 촬영일 <small>(선택)</small><input className="editorial-field" type="date" name="shoot_date" /></label>
                <label>예상 예산 <small>(원, 선택)</small><input className="editorial-field" type="number" min="0" step="1" name="budget" placeholder="미정" /></label>
              </div>
            </div>
            <aside className="editorial-card editorial-next">
              <h2>제작 문의 이후</h2>
              <ol>
                <li>제작팀이 문의를 확인합니다.</li>
                <li>필요한 정보를 질문합니다.</li>
                <li>제작 계획을 함께 검토합니다.</li>
              </ol>
              <Button type="submit" disabled={busy}>{busy ? '저장 중' : '문의 등록'}</Button>
            </aside>
          </form>
        )}

        {!list && !inquiry && !conversation && (
          <section className="editorial-card editorial-client-home">
            <h2>제작팀과 영상 이야기를 시작하세요</h2>
            <p className="editorial-lead">새 제작 문의를 남기거나 내 프로젝트에서 제작팀과 주고받은 메시지를 확인하세요.</p>
            <div className="editorial-actions">
              <Link className="editorial-button" to="/client/inquiry">제작 문의하기</Link>
              <Link className="editorial-button editorial-button-quiet" to="/client/projects">내 프로젝트</Link>
            </div>
          </section>
        )}

        {(list || conversation) && (visibleReadError
          ? <p role="alert" className="editorial-alert">{visibleReadError}</p>
          : !visibleView ? <p role="status">불러오는 중입니다.</p>
          : <section className="editorial-card editorial-stack">
            <p className="editorial-meta">조회 시각 {formatOfficeTime(visibleView.updated)}</p>
            {list && (visibleView.projects.length === 0 ? <p>등록된 프로젝트가 없습니다.</p> :
              <ul className="editorial-list">{visibleView.projects.map(project => (
                <li key={project.project_id}>
                  <Link className="editorial-link" to={'/client/messages/' + encodeURIComponent(project.project_id)}>{project.title}</Link>
                  <p className="editorial-meta">{project.project_id}</p>
                </li>
              ))}</ul>)}
            {conversation && <>
              <div>
                <h2>{visibleView.projects[0]?.title}</h2>
                <p className="editorial-meta">{visibleView.projects[0]?.project_id}</p>
                <p className="editorial-meta">희망 촬영일 {formatOfficeRequirements(visibleView.projects[0]?.requirements).shootDate} · 희망 예산 {formatOfficeRequirements(visibleView.projects[0]?.requirements).budget}</p>
              </div>
              {visibleView.messages.length === 0 ? <p>저장된 메시지가 없습니다.</p> :
                <ul className="editorial-list">{visibleView.messages.map(message => (
                  <li key={message.message_id}>
                    <p className="whitespace-pre-wrap">{message.body}</p>
                    <p className="editorial-meta">{message.author} · {formatOfficeTime(message.created_at)} · {message.message_id}</p>
                  </li>
                ))}</ul>}
              <form onSubmit={submit} className="editorial-stack">
                <label>문의 내용<textarea className="editorial-field" name="body" rows={4} required maxLength={4000} /></label>
                <Button type="submit" disabled={busy} className="justify-self-start">{busy ? '저장 중' : '문의 등록'}</Button>
              </form>
            </>}
          </section>)}
        {receipt?.path === pathname && (
          <p role="status" className="editorial-card editorial-receipt">
            저장 완료 · <Link className="editorial-link" to={'/client/messages/' + encodeURIComponent(receipt.project_id)}>프로젝트 메시지 보기</Link>
            <span className="editorial-meta"> · {receipt.message_id}</span>
          </p>
        )}
      </main>
    </div>
  )
}
