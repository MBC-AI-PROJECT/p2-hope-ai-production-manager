import { useState, type SubmitEvent } from 'react'
import { Link, NavLink, useParams } from 'react-router-dom'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import './editorial.css'

const pages = [
  { path: '', label: '홈', example: '제작 문의를 작성하거나 프로젝트 진행 예시를 확인할 수 있습니다.' },
  { path: 'inquiry', label: '제작 문의', example: '' },
  { path: 'messages', label: '메시지', example: '제작팀 예시 메시지 — 제품 소개 영상의 촬영 일정을 협의하고 있습니다.' },
  { path: 'projects', label: '내 프로젝트', example: '제품 소개 영상 — 기획 검토 중' },
  { path: 'documents', label: '내 문서', example: '제품 소개 영상 기획서 — 문서 목록 예시' },
  { path: 'account', label: '내 계정', example: '고객 계정 연결 준비 중' },
  { path: 'schedule', label: '일정', example: '일정 연결 준비 중' },
]

function InquiryPreview() {
  const [preview, setPreview] = useState<{ title: string; details: string } | null>(null)

  function showPreview(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const title = String(data.get('title') ?? '').trim()
    const details = String(data.get('details') ?? '').trim()
    setPreview(title && details ? { title, details } : null)
  }

  return (
    <>
      <form onSubmit={showPreview} onChange={() => setPreview(null)} className="grid gap-4">
        <label className="grid gap-1 text-sm font-bold">
          영상 제목
          <input name="title" required maxLength={100} placeholder="제품 소개 영상" className="editorial-field" />
        </label>
        <label className="grid gap-1 text-sm font-bold">
          제작 요청
          <textarea name="details" required maxLength={1000} rows={4} placeholder="영상 목적과 원하는 납기를 적어 주세요." className="editorial-field" />
        </label>
        <p className="text-sm text-muted-text">예시 내용만 입력해 주세요. 입력은 이 화면의 미리보기에 사용됩니다.</p>
        <Button type="submit" className="justify-self-start">문의 미리보기</Button>
      </form>
      {preview && (
        <section aria-live="polite" className="editorial-receipt space-y-2">
          <h2 className="font-semibold">미리보기 · 전송 전</h2>
          <p className="break-words">{preview.title}</p>
          <p className="whitespace-pre-wrap break-words text-sm">{preview.details}</p>
        </section>
      )}
    </>
  )
}

export default function ClientOffice() {
  const page = useParams()['*'] ?? ''
  const current = pages.find((entry) => entry.path === page)
  return (
    <div className="hope-tone hope-client min-h-screen">
      <header className="public-header">
        <Link className="public-brand" to="/">HOPE / STUDIO</Link>
        <p className="public-nav !ml-auto">CLIENT</p>
        <div className="public-entry">
          <Link to="/" className="editorial-button editorial-button-secondary">시연 종료</Link>
        </div>
      </header>
      <div className="mx-auto max-w-[98rem] py-8">
        <nav aria-label="고객 메뉴" className="mb-7 flex flex-wrap gap-2">
          {pages.map(({ path, label }) => (
            <NavLink key={path} to={path ? `/client/${path}` : '/client'} end
              className={({ isActive }) => `hope-pill ${isActive ? 'hope-pill-active' : ''}`}>
              {label}
            </NavLink>
          ))}
        </nav>
        <main>
          <p className="editorial-eyebrow">CLIENT / {current?.label ?? '—'}</p>
          <h1 className="hope-page-title mb-5">{current?.label ?? '페이지를 찾을 수 없습니다'}</h1>
          <Card className="space-y-4 p-6 sm:p-8">
            <p className="text-sm text-muted-text">고객 화면 시연 · 합성 예시 · 고객 인증과 업무 데이터 연결 준비 중</p>
            {page === 'inquiry' ? <InquiryPreview /> : <p className="text-lg leading-relaxed">{current?.example}</p>}
            {page === '' && <Link to="/client/inquiry" className="editorial-button">제작 문의 작성</Link>}
          </Card>
        </main>
      </div>
    </div>
  )
}
