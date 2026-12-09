import { useState, type SubmitEvent } from 'react'
import { demoProjects } from '../../mocks/ui-demo/demoData'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import FeaturePage from '../../shared/ui/FeaturePage'

import { OfficeManager } from './OfficeAdmin'

export default function ProjectManager() {
  return import.meta.env.VITE_OFFICE_CANDIDATE === '1' ? <OfficeManager /> : <DemoManager />
}

function DemoManager() {
  const [project, setProject] = useState('')
  const [instruction, setInstruction] = useState('')
  const [preview, setPreview] = useState<{ title: string; instruction: string } | null>(null)

  function showPreview(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const title = demoProjects.find((item) => item.key === project)?.title
    if (title && instruction.trim()) setPreview({ title, instruction: instruction.trim() })
  }

  return (
    <FeaturePage title="AI PROJECT MANAGER" description="프로젝트를 고르고 필요한 업무를 한곳에서 정리하세요." showDemoNotice={false}>
      <Card className="col-span-full mx-auto w-full max-w-3xl space-y-5 p-5 sm:p-7">
        <p className="rounded-input bg-amber-50 p-3 text-sm text-amber-900">화면 시연 · AI 실행 미연결</p>
        <form onSubmit={showPreview} className="grid gap-4">
          <label className="grid gap-1 text-sm font-medium">
            프로젝트
            <select required value={project} onChange={(event) => { setProject(event.target.value); setPreview(null) }} className="min-h-11 rounded-input border border-slate-300 bg-white px-3">
              <option value="">시연 프로젝트 선택</option>
              {demoProjects.map(({ key, title }) => <option key={key} value={key}>{title}</option>)}
            </select>
          </label>
          <label className="grid gap-1 text-sm font-medium">
            업무 지시
            <textarea required rows={4} maxLength={1500} value={instruction} onChange={(event) => { setInstruction(event.target.value); setPreview(null) }}
              placeholder="예시: 고객에게 확인할 제작 조건을 정리해 주세요." className="rounded-input border border-slate-300 p-3" />
          </label>
          <Button type="submit" disabled={!project || !instruction.trim()} className="justify-self-end">업무 지시 미리보기</Button>
        </form>
        {preview && (
          <section aria-live="polite" className="grid gap-3">
            <div className="ml-auto max-w-full rounded-card bg-slate-100 p-4">
              <p className="text-sm font-semibold">{preview.title} · 입력 미리보기</p>
              <p className="whitespace-pre-wrap break-words">{preview.instruction}</p>
            </div>
            <div className="mr-auto rounded-card border border-slate-200 p-4">
              <h2 className="font-semibold">결과 표시 예시</h2>
              <p className="text-sm text-muted-text">결과가 연결되면 이곳에서 작업 요약과 사람 확인이 필요한 항목을 볼 수 있습니다.</p>
            </div>
          </section>
        )}
      </Card>
    </FeaturePage>
  )
}
