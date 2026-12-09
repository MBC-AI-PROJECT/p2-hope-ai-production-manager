import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'

import { request, type Role, type Project, type Message } from './officeApi'

export default function OfficeCandidate({ role, children }: { role: Role; children?: (logout: () => Promise<void>, error: string) => ReactNode }) {
  const { pathname } = useLocation()
  const [active, setActive] = useState<Role | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [projects, setProjects] = useState<Project[]>([])
  const [messages, setMessages] = useState<Message[]>([])
  const [receipt, setReceipt] = useState<{project_id: string; message_id: string} | null>(null)
  const [refresh, setRefresh] = useState(0)
  const [busy, setBusy] = useState(false)
  const retry = useRef({ body: '', key: '' })
  const home = '/client'
  const inquiry = pathname === '/client/inquiry'
  const list = pathname === '/client/projects'
  const conversation = pathname.startsWith('/client/messages/')
  const projectPath = '/projects/' + encodeURIComponent(pathname.split('/').at(-1) ?? '')
  function fail(e: unknown) {
    if (e instanceof Error && e.message === '401') {
      setActive(null); setReceipt(null); setProjects([]); setMessages([])
      setError('로그인이 필요합니다. 계정과 세션을 확인해 주세요.')
    } else setError('요청을 완료하지 못했습니다. 입력과 연결을 확인해 주세요.')
  }
  useEffect(() => {
    let live = true
    request<{role: Role}>('/session').then(s => { if (live) setActive(s.role) })
      .catch(e => { if (live && e.message !== '401') fail(e) })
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
        if (live) setProjects(data.items)
      } else if (conversation) {
        const data = await request<{items: Message[]}>(projectPath + '/messages')
        if (live) setMessages(data.items)
      }
    }
    load().catch(e => { if (live) fail(e) })
    return () => { live = false }
  }, [active, role, list, conversation, projectPath, refresh])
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
    } catch (e) { fail(e) } finally { setBusy(false) }
  }
  const login = active !== role
  const input = 'block w-full rounded border p-2'
  async function logout() {
    try { await request('/logout', {}); window.location.assign('/') } catch (e) { fail(e) }
  }
  if (!loading && !login && role === 'ADMIN' && children) return children(logout, error)
  return <main className="mx-auto max-w-4xl space-y-5 p-6 text-navigation">
    <header className="flex items-center justify-between"><Link to="/">HOPE</Link>
      <span>격리 개발 DB · {role === 'CLIENT' ? '고객' : '관리자'}</span>
      {active && <button onClick={logout}>로그아웃</button>}
    </header>
    {error && <p role="alert">{error}</p>}
    {loading ? <p>세션 확인 중</p> : login ? <form onSubmit={submit} className="grid max-w-md gap-4">
      <h1>로그인</h1><label>계정<input name="username" required autoComplete="username" className={input}/></label>
      <label>비밀번호<input name="password" required type="password" autoComplete="current-password" className={input}/></label>
      <button disabled={busy}>로그인</button>
    </form> : <>
      <nav className="flex flex-wrap gap-4"><Link to={home}>홈</Link><Link to="/client/inquiry">제작 문의</Link><Link to="/client/projects">내 프로젝트</Link></nav>
        <h1 className="text-2xl font-semibold">{list ? '내 프로젝트' : inquiry ? '제작 문의' : conversation ? '프로젝트 메시지' : '고객 홈'}</h1>
        {(inquiry || conversation) && <form onSubmit={submit} className="grid gap-3">
          {inquiry && <><label>프로젝트 제목<input className={input} name="title" required maxLength={160}/></label>
            <label>희망 촬영일 (선택)<input className={input} type="date" name="shoot_date"/></label>
            <label>예상 예산 (원, 선택)<input className={input} type="number" min="0" step="1" name="budget"/></label></>}
          <label>요청 원문<textarea className={input} name="body" required maxLength={4000}/></label>
          <button disabled={busy}>{inquiry ? '문의 등록' : '답변 등록'}</button>
          {receipt && <p role="status">저장 완료 · {receipt.project_id} · {receipt.message_id}</p>}
        </form>}
        {list && <ul>{projects.map(p => <li key={p.project_id}><Link to={'/client/messages/'+p.project_id}>{p.title} · {p.project_id}</Link></li>)}</ul>}
        {(conversation) && <ul>{messages.map(m => <li key={m.message_id} className="mb-3 rounded border p-3">
          <p>{m.body}</p><small>{m.author} · {m.created_at} · {m.project_id} · {m.message_id} · revision {m.project_revision}</small>
        </li>)}</ul>}
    </>}
  </main>
}
