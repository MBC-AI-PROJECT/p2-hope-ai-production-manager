import { useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import OfficePMCommand from './OfficePMCommand'
import Card from '../../shared/ui/Card'
import FeaturePage from '../../shared/ui/FeaturePage'
import { projectStatusLabel } from '../projects/projectStatusLabel'
import { formatOfficeTime, officeErrorMessage } from './officePresentation'
import { request, type Message, type Project } from './officeApi'

function useOfficeList<T>(path: string, enabled = true) {
  return useQuery({
    queryKey: ['office-admin', path],
    queryFn: () => request<{items: T[]}>(path),
    enabled,
    retry: false,
    gcTime: 0,
  })
}

function ReadState({ loading, failed, error }: { loading: boolean; failed: boolean; error: unknown }) {
  if (failed) return <p role="alert">{officeErrorMessage(error, 'read')}</p>
  return loading ? <p role="status">불러오는 중입니다.</p> : null
}

export function OfficeDashboard() {
  const projects = useOfficeList<Project>('/projects')
  const inquiries = useOfficeList<Message>('/inquiries')
  return <FeaturePage title="오늘의 업무" description="격리 Office DB에서 고객 문의와 프로젝트를 조회합니다." showDemoNotice={false}>
    <section className="col-span-full grid gap-4 grid-cols-[repeat(auto-fit,minmax(min(100%,14rem),1fr))]">
      <Card className="min-w-0 p-4"><Link to="/inbox" className="font-semibold">접수된 메시지</Link>
        <p>{inquiries.isError ? '조회 실패' : inquiries.isPending ? '조회 중' : inquiries.data.items.length + '건'}</p>
      </Card>
      <Card className="min-w-0 p-4"><Link to="/projects" className="font-semibold">등록된 프로젝트</Link>
        <p>{projects.isError ? '조회 실패' : projects.isPending ? '조회 중' : projects.data.items.length + '건'}</p>
      </Card>
      <Card className="min-w-0 p-4"><h3 className="font-semibold">내 검토 필요</h3><p>승인 현황 미연결</p></Card>
      <Card className="min-w-0 p-4"><Link to="/admin/manager" className="font-semibold">AI PROJECT MANAGER</Link><p>문의와 업무 지시 준비</p></Card>
    </section>
    <ProjectList />
  </FeaturePage>
}

function ProjectList() {
  const projects = useOfficeList<Project>('/projects')
  return <Card className="col-span-full p-5">
    <h3 className="mb-3 font-semibold">프로젝트 현황</h3>
    {projects.isSuccess && <p className="mb-2 text-sm text-muted-text">조회 시각 {formatOfficeTime(projects.dataUpdatedAt)}</p>}
    <ReadState loading={projects.isPending} failed={projects.isError} error={projects.error} />
    {projects.isSuccess && (projects.data.items.length === 0 ? <p>등록된 프로젝트가 없습니다.</p> :
      <ul className="divide-y divide-slate-200">{projects.data.items.map(p => <li key={p.project_id} className="py-3">
        <Link className="font-semibold text-primary [overflow-wrap:anywhere]" to={'/admin/manager?project=' + encodeURIComponent(p.project_id)}>{p.title}</Link>
        <p className="text-sm text-muted-text [overflow-wrap:anywhere]">{p.project_id} · {projectStatusLabel(p.status)} · revision {p.revision}</p>
      </li>)}</ul>)}
  </Card>
}

export function OfficeProjects() {
  return <FeaturePage title="프로젝트" description="격리 Office DB에 등록된 프로젝트입니다." showDemoNotice={false}><ProjectList /></FeaturePage>
}

export function OfficeInbox() {
  const inquiries = useOfficeList<Message>('/inquiries')
  return <FeaturePage title="접수된 문의" description="고객이 격리 Office DB에 등록한 메시지입니다." showDemoNotice={false}>
    <Card className="col-span-full p-5">
      {inquiries.isSuccess && <p className="mb-2 text-sm text-muted-text">조회 시각 {formatOfficeTime(inquiries.dataUpdatedAt)}</p>}
      <ReadState loading={inquiries.isPending} failed={inquiries.isError} error={inquiries.error} />
      {inquiries.isSuccess && (inquiries.data.items.length === 0 ? <p>접수된 메시지가 없습니다.</p> :
        <ul className="divide-y divide-slate-200">{inquiries.data.items.map(m => <li key={m.message_id} className="space-y-2 py-3">
          <p className="whitespace-pre-wrap [overflow-wrap:anywhere]">{m.body}</p>
          <p className="[overflow-wrap:anywhere] text-sm text-muted-text">{m.author} · {formatOfficeTime(m.created_at)} · {m.project_id} · {m.message_id} · revision {m.project_revision}</p>
          <Link className="text-primary" to={'/admin/manager?' + new URLSearchParams({ project: m.project_id, message: m.message_id })}>AI PM에서 준비</Link>
        </li>)}</ul>)}
    </Card>
  </FeaturePage>
}

export function OfficeManager() {
  const [params, setParams] = useSearchParams()
  const requestKeys = useRef(new Map<string, string>())
  function getRequestKey(identity: string) {
    const key = requestKeys.current.get(identity) ?? crypto.randomUUID()
    requestKeys.current.set(identity, key)
    return key
  }
  const projects = useOfficeList<Project>('/projects')
  const project = projects.isSuccess ? projects.data.items.find(p => p.project_id === params.get('project')) : undefined
  const messages = useOfficeList<Message>('/projects/' + encodeURIComponent(project?.project_id ?? '') + '/messages', Boolean(project))
  const message = messages.isSuccess ? messages.data.items.find(m => m.message_id === params.get('message') && m.project_id === project?.project_id) : undefined
  const field = 'w-full min-w-0 rounded-input border border-slate-300 bg-white p-3'

  return <FeaturePage title="AI PROJECT MANAGER" description="저장된 고객 문의를 선택하고 관리자 업무 지시를 작성하세요." showDemoNotice={false}>
    <Card className="col-span-full grid gap-4 p-5 lg:grid-cols-2">
      <section className="grid min-w-0 content-start gap-3">
        <ReadState loading={projects.isPending} failed={projects.isError} error={projects.error} />
        {projects.isSuccess && <label className="grid gap-1">프로젝트
          <select className={field} value={project?.project_id ?? ''} onChange={e => setParams(e.target.value ? { project: e.target.value } : {})}>
            <option value="">{projects.data.items.length ? '프로젝트 선택' : '등록된 프로젝트 없음'}</option>
            {projects.data.items.map(p => <option key={p.project_id} value={p.project_id}>{p.title} · {p.project_id}</option>)}
          </select>
        </label>}
        {project && <ReadState loading={messages.isPending} failed={messages.isError} error={messages.error} />}
        {project && messages.isSuccess && <label className="grid gap-1">고객 메시지
          <select className={field} value={message?.message_id ?? ''} onChange={e => setParams({ project: project.project_id, message: e.target.value })}>
            <option value="">{messages.data.items.length ? '메시지 선택' : '저장된 메시지 없음'}</option>
            {messages.data.items.map(m => <option key={m.message_id} value={m.message_id}>{m.body.slice(0, 65)} · {m.message_id}</option>)}
          </select>
        </label>}
        {project && messages.isSuccess && params.get('message') && !message && <p role="alert">선택한 프로젝트에서 해당 메시지를 찾을 수 없습니다.</p>}
        {message && <div className="rounded-input bg-slate-100 p-3">
          <h3 className="font-semibold">고객 문의 원문 · 분석 자료</h3>
          <p className="whitespace-pre-wrap [overflow-wrap:anywhere]">{message.body}</p>
          <p className="[overflow-wrap:anywhere] text-sm text-muted-text">{formatOfficeTime(message.created_at)} · {message.project_id} · {message.message_id} · revision {message.project_revision}</p>
        </div>}
      </section>
      {message ? <OfficePMCommand key={message.message_id + ':' + message.project_revision}
        message={message} getRequestKey={getRequestKey} />
        : <p className="text-sm text-muted-text">업무를 준비하려면 고객 메시지를 선택하세요.</p>}
    </Card>
  </FeaturePage>
}
