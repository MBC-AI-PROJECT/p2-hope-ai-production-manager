import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import OfficePMCommand from './OfficePMCommand'
import FeaturePage from '../../shared/ui/FeaturePage'
import { projectStatusLabel } from '../projects/projectStatusLabel'
import { formatOfficeRequirements, formatOfficeTime, officeErrorMessage } from './officePresentation'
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
  if (failed) return <p role="alert" className="editorial-alert">{officeErrorMessage(error, 'read')}</p>
  return loading ? <p role="status">불러오는 중입니다.</p> : null
}

export function OfficeDashboard() {
  const projects = useOfficeList<Project>('/projects')
  const inquiries = useOfficeList<Message>('/inquiries')
  return (
    <FeaturePage editorialLabel="DASHBOARD" title="오늘의 업무"
      description="새로운 문의부터 확인하고 필요한 작업을 AI PM에게 요청하세요." showDemoNotice={false}>
      <section className="editorial-metrics" aria-label="업무 현황">
        <div className="editorial-card">
          <Link to="/inbox" className="editorial-link">접수된 메시지</Link>
          <p className="editorial-metric">{inquiries.isError ? '조회 실패' : inquiries.isPending ? '조회 중' : inquiries.data.items.length + '건'}</p>
          <ReadState loading={false} failed={inquiries.isError} error={inquiries.error} />
        </div>
        <div className="editorial-card">
          <Link to="/projects" className="editorial-link">등록된 프로젝트</Link>
          <p className="editorial-metric">{projects.isError ? '조회 실패' : projects.isPending ? '조회 중' : projects.data.items.length + '건'}</p>
        </div>
        <div className="editorial-card editorial-tint">
          <Link to="/admin/manager" className="editorial-link">AI Project Manager</Link>
          <p>고객 문의를 바탕으로 업무를 지시하세요.</p>
        </div>
      </section>
      <ProjectList projects={projects} />
    </FeaturePage>
  )
}

function ProjectList({ projects }: { projects: ReturnType<typeof useOfficeList<Project>> }) {
  return (
    <section className="editorial-card editorial-stack">
      <h2>프로젝트 현황</h2>
      {projects.isSuccess && <p className="editorial-meta">조회 시각 {formatOfficeTime(projects.dataUpdatedAt)}</p>}
      <ReadState loading={projects.isPending} failed={projects.isError} error={projects.error} />
      {projects.isSuccess && (projects.data.items.length === 0 ? <p>등록된 프로젝트가 없습니다.</p> :
        <ul className="editorial-list">{projects.data.items.map(project => (
          <li key={project.project_id}>
            <Link className="editorial-link" to={'/admin/manager?project=' + encodeURIComponent(project.project_id)}>{project.title}</Link>
            <p className="editorial-meta">{project.project_id} · {projectStatusLabel(project.status)} · 리비전 {project.revision}</p>
          </li>
        ))}</ul>)}
    </section>
  )
}

export function OfficeProjects() {
  const projects = useOfficeList<Project>('/projects')
  return (
    <FeaturePage editorialLabel="PROJECTS" title="프로젝트" description="등록된 프로젝트의 상태를 확인하세요." showDemoNotice={false}>
      <ProjectList projects={projects} />
    </FeaturePage>
  )
}

export function OfficeInbox() {
  const [params, setParams] = useSearchParams()
  const inquiries = useOfficeList<Message>('/inquiries')
  const projects = useOfficeList<Project>('/projects')
  const items = inquiries.isSuccess ? inquiries.data.items : []
  const projectTitles = new Map(projects.data?.items.map(project => [project.project_id, project.title]))
  const selected = items.find(message => message.message_id === params.get('message')) ?? items[0]
  const commandPath = selected && '/admin/manager?' + new URLSearchParams({ project: selected.project_id, message: selected.message_id })

  return (
    <FeaturePage editorialLabel="CLIENT INBOX" title="오늘의 업무"
      description="새로운 문의부터 확인하고 필요한 작업을 AI PM에게 요청하세요." showDemoNotice={false}>
      <div className="editorial-columns admin-inbox">
        <section className="editorial-card editorial-stack">
          <div className="editorial-card-heading">
            <h2>고객 문의</h2>
            {inquiries.isSuccess && <span className="editorial-badge">{items.length}건</span>}
          </div>
          <ReadState loading={inquiries.isPending} failed={inquiries.isError} error={inquiries.error} />
          {inquiries.isSuccess && items.length === 0 && <p>접수된 메시지가 없습니다.</p>}
          {selected && <>
            <ul className="editorial-inquiry-picker" aria-label="접수된 문의">
              {items.map(message => {
                const title = projectTitles.get(message.project_id) ?? message.project_id
                const isSelected = message === selected
                return (
                  <li key={message.message_id}>
                    <button type="button" aria-pressed={isSelected} onClick={() => setParams({ message: message.message_id }, { replace: true })}>
                      <span className="editorial-initial" aria-hidden="true">{Array.from(title)[0]}</span>
                      <span className="min-w-0">
                        <strong>{title}</strong>
                        <span className="editorial-meta">{formatOfficeTime(message.created_at)} · {message.body.slice(0, 65)}</span>
                      </span>
                      {isSelected && <span className="editorial-selection">선택됨</span>}
                    </button>
                  </li>
                )
              })}
            </ul>
            <div className="editorial-original">
              <h3>문의 원문</h3>
              <blockquote>{selected.body}</blockquote>
              <details className="editorial-details">
                <summary>문의 상세 정보</summary>
                <p className="editorial-meta">{selected.author} · {formatOfficeTime(selected.created_at)} · {selected.project_id} · {selected.message_id} · 리비전 {selected.project_revision}</p>
              </details>
            </div>
          </>}
        </section>
        <aside className="editorial-card editorial-next editorial-next-neutral">
          <p className="public-kicker">NEXT ACTION</p>
          <h2>AI PM에게 업무 지시</h2>
          <p className="editorial-lead">{selected
            ? '선택한 문의를 바탕으로 요구사항과 추가로 확인할 정보를 정리하도록 요청하세요.'
            : '고객 문의를 선택하면 AI PM에서 업무 지시를 준비할 수 있습니다.'}</p>
          {commandPath && <Link className="editorial-button" to={commandPath}>AI PM에서 업무 준비</Link>}
        </aside>
      </div>
    </FeaturePage>
  )
}

export function OfficeManager() {
  const [params, setParams] = useSearchParams()
  const projects = useOfficeList<Project>('/projects')
  const project = projects.isSuccess ? projects.data.items.find(item => item.project_id === params.get('project')) : undefined
  const detailPath = '/projects/' + encodeURIComponent(project?.project_id ?? '')
  const detail = useQuery({
    queryKey: ['office-admin', detailPath],
    queryFn: ({ signal }) => request<Project>(detailPath, undefined, undefined, signal),
    enabled: Boolean(project),
    retry: false,
  })
  const conditions = formatOfficeRequirements(detail.data?.requirements)
  const messages = useOfficeList<Message>(detailPath + '/messages', Boolean(project))
  const message = messages.isSuccess ? messages.data.items.find(item => item.message_id === params.get('message') && item.project_id === project?.project_id) : undefined
  const field = 'editorial-field'

  return (
    <FeaturePage editorialLabel="PROJECT MANAGER" title="업무 지시와 내부 보고"
      description={project ? '선택된 프로젝트 · ' + project.title : '프로젝트와 고객 문의를 선택해 업무를 시작하세요.'} showDemoNotice={false}>
      <div className="editorial-card editorial-stack pm-workspace">
        <div className="pm-context">
          <div className="editorial-stack">
            <ReadState loading={projects.isPending} failed={projects.isError} error={projects.error} />
            {projects.isSuccess && <label>프로젝트
              <select className={field} value={project?.project_id ?? ''} onChange={event => setParams(event.target.value ? { project: event.target.value } : {})}>
                <option value="">{projects.data.items.length ? '프로젝트 선택' : '등록된 프로젝트 없음'}</option>
                {projects.data.items.map(item => <option key={item.project_id} value={item.project_id}>{item.title}</option>)}
              </select>
            </label>}
            {project && <ReadState loading={messages.isPending} failed={messages.isError} error={messages.error} />}
            {project && messages.isSuccess && <label>고객 메시지
              <select className={field} value={message?.message_id ?? ''} onChange={event => setParams({ project: project.project_id, message: event.target.value })}>
                <option value="">{messages.data.items.length ? '메시지 선택' : '저장된 메시지 없음'}</option>
                {messages.data.items.map(item => <option key={item.message_id} value={item.message_id}>{item.body.slice(0, 55)} · {formatOfficeTime(item.created_at)}</option>)}
              </select>
            </label>}
          </div>
          {project && <div>
            <ReadState loading={detail.isPending} failed={detail.isError} error={detail.error} />
            {detail.isSuccess && <p className="editorial-meta">희망 촬영일 {conditions.shootDate} · 희망 예산 {conditions.budget}</p>}
          </div>}
          {project && messages.isSuccess && params.get('message') && !message && <p role="alert" className="editorial-alert">선택한 프로젝트에서 해당 메시지를 찾을 수 없습니다.</p>}
          {message && (
            <div className="editorial-original pm-source">
              <h2>고객 문의 원문</h2>
              <blockquote>{message.body}</blockquote>
              <details className="editorial-details">
                <summary>문의 상세 정보</summary>
                <p className="editorial-meta">{formatOfficeTime(message.created_at)} · {message.project_id} · {message.message_id} · 리비전 {message.project_revision}</p>
              </details>
            </div>
          )}
        </div>
        {message ? <OfficePMCommand key={JSON.stringify([message.project_id, message.message_id, message.project_revision])} message={message} /> : <p className="editorial-meta">업무를 준비하려면 고객 메시지를 선택하세요.</p>}
      </div>
    </FeaturePage>
  )
}
