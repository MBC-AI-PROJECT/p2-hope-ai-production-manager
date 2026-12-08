import { useState } from 'react'
import { preflightConfiguration } from '../../shared/api/preflightScope'
import { getProject, projectReadEnabled, type ProjectDetailDto } from '../../shared/api/projectReadApi'
import { preparePreflight, startPreflight, readPreflightSnapshot, readPreflightResult, readBoundEstimate, readBoundApproval, validateDiagnosticHandoff,
  type PreflightAttempt, type PreflightResult, type PreflightSnapshot } from '../../shared/api/agentPreflightApi'

export default function ReaderPreflightPage() {
  const [project, setProject] = useState<ProjectDetailDto | null>(null)
  const [attempt, setAttempt] = useState<PreflightAttempt | null>(null)
  const [runId, setRunId] = useState<string | null>(null)
  const [result, setResult] = useState<PreflightResult | null>(null)
  const [snapshot, setSnapshot] = useState<PreflightSnapshot | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [estimate, setEstimate] = useState<Record<string, unknown> | null>(null)
  const [estimateError, setEstimateError] = useState('')
  const [approval, setApproval] = useState<Record<string, unknown> | null>(null)
  const [approvalError, setApprovalError] = useState('')
  async function loadApproval() {
    setBusy(true); setApproval(null); setApprovalError('')
    try { setApproval(await readBoundApproval()) }
    catch { setApprovalError('내부 승인 조회 미확인: 연결·페이지 완전성·문서 결합을 확인하세요. 미승인으로 판정하지 않습니다.') }
    finally { setBusy(false) }
  }
  let handoff = null
  let handoffError = ''
  try { handoff = validateDiagnosticHandoff(result?.workspace?.diagnostic_handoff) }
  catch { handoffError = 'Handoff 응답 형식 미확인. 실행 성공으로 표시하지 않습니다.' }
  async function loadEstimate() {
    setBusy(true); setEstimateError(''); setEstimate(null)
    try { setEstimate(await readBoundEstimate()) }
    catch { setEstimateError('견적 조회 또는 승인 대상 문서 일치 확인 실패.') }
    finally { setBusy(false) }
  }

  async function lookup(id: string) {
    setSnapshot(await readPreflightSnapshot(id))
    setResult(await readPreflightResult(id))
  }
  async function start() {
    if (busy || attempt) return
    setBusy(true); setError('')
    try {
      const fresh = await getProject('PRJ-001')
      setProject(fresh)
      const next = preparePreflight(fresh.revision)
      setAttempt(next)
      const id = await startPreflight(next)
      setRunId(id)
      await lookup(id)
    } catch {
      setError('연결 또는 결과 확인 실패. 아래 실행 키를 보존하세요. 자동 재실행하지 않습니다.')
    } finally { setBusy(false) }
  }
  async function refreshResult() {
    if (!runId || busy) return
    setBusy(true); setError('')
    try { await lookup(runId) }
    catch { setError('결과 조회 실패. 기존 실행 ID를 보존하세요.') }
    finally { setBusy(false) }
  }

  return <main className="space-y-5 p-6">
    <h1 className="text-2xl font-bold">Reader preflight · 실제 조회 연결</h1>
    <p>범위: {preflightConfiguration.mode === 'reader' ? 'PRJ-001 B04 읽기 전용' : 'PRJ-001 최종 읽기 전용 진단: fresh GET → local snapshot replay'}. 기존 화면의 Demo 데이터와 별도입니다.
      제작·견적·승인·상태 변경은 실행하지 않습니다.</p>
    <p>Source: Backend 8000 → Agent Service 8010 · Process-local result</p>
    {!projectReadEnabled && <p role="alert">서버 측 Project Reader 설정이 꺼져 있습니다.</p>}
    <button className="rounded border px-4 py-2 disabled:opacity-50" disabled={busy || !!attempt || !projectReadEnabled}
      onClick={() => void start()}>PRJ-001 최신 조회 및 preflight</button>
    {runId && <button className="ml-3 rounded border px-4 py-2" disabled={busy}
      onClick={() => void refreshResult()}>기존 결과 재조회</button>}
    {busy && <p role="status">조회 중…</p>}
    {error && <p role="alert">{error}</p>}
    <button className="rounded border px-4 py-2" disabled={busy || !projectReadEnabled}
      onClick={() => void loadEstimate()}>승인 대상 견적 실제 조회 · B17</button>
    {estimateError && <p role="alert">{estimateError}</p>}
    {estimate && <section aria-label="Actual estimate document" className="space-y-2 rounded border p-4">
      <h2 className="text-xl font-bold">실제 견적 문서 · PRJ-001</h2>
      <p>Source: Backend B17 · 총액 {Number(estimate.total_krw).toLocaleString('ko-KR')} KRW</p>
      <p>Document: {String(estimate.document_version_id)} · version {String(estimate.target_version)}</p>
      <p className="break-all">Content hash: {String(estimate.content_hash)}</p>
      <p>문서 상태: {String(estimate.status)}. 내부 승인 상태는 아래 별도 B21 조회 결과를 확인하세요.</p>
      <p>고객 수락·계약·결제 완료를 의미하지 않습니다.</p>
    </section>}
    <section aria-label="Actual internal approval" className="space-y-2 rounded border p-4">
      <h2 className="text-xl font-bold">내부 승인 기록 · 견적 문서 상태와 별개</h2>
      <button className="rounded border px-4 py-2" disabled={busy || !projectReadEnabled}
        onClick={() => void loadApproval()}>기존 B20 승인 기록 조회 · B21 GET</button>
      {approval ? <p>Approval 상태: {String(approval.approval_status)} · 대상 version {String(approval.target_version)} · 문서/hash/Validation 결합 확인</p>
        : <p>Approval 상태: 미조회 또는 미확인</p>}
      {approvalError && <p role="alert">{approvalError}</p>}
      <p>기존 내부 승인 조회이며 고객 수락·계약·결제 승인 또는 새 승인 실행이 아닙니다.</p>
    </section>
    <section aria-label="Actual diagnostic agent handoff" className="space-y-2 rounded border p-4">
      <h2 className="text-xl font-bold">PM → Verification → Negotiator → Finance</h2>
      {handoff ? <>
        <p>8010 현재 run 응답 · PM integration_fixture · fresh GET 기준 확인 후 local snapshot replay</p>
        <p>Verification: {handoff.verification} · Negotiator: {handoff.negotiator} · Finance: {handoff.finance}</p>
        <p>읽기 전용 진단·인계 준비 결과입니다. 7개 Agent live 업무 완료가 아닙니다.</p>
        <p>제작계획·정책·B18 Validation은 기존 자료 재사용이며 최신 Validation 입증이 아닙니다.</p>
        <p>고객 수락 없음 · 업무 실행 비활성 · 업무 API 호출 0</p>
      </> : <p>Handoff 응답 미제공 · 현재 8010 공개 응답에 단계별 결과가 없습니다. 기존 합성 시연으로 대체하지 않습니다.</p>}
      {handoffError && <p role="alert">{handoffError}</p>}
    </section>
    {project && <p>PRJ-001 · revision {project.revision} · {project.status} · synthetic</p>}
    {attempt && <p className="break-all">Idempotency key: {attempt.idempotencyKey}</p>}
    {runId && <p className="break-all">Run ID: {runId}</p>}
    {snapshot && <section aria-label="Actual G02 execution status">
      <p>G02 status: {snapshot.status} · stage: {snapshot.stage}</p>
      <p>Error codes: {snapshot.errorCodes.join(', ') || '없음'}</p>
      <p>failed는 이 읽기 전용 서비스의 검토 경계 표기입니다. 업무 판단은 아래 result 상태를 확인하세요.</p>
    </section>}
    {result && <section aria-label="Actual reader preflight result" className="space-y-2 rounded border p-4">
      <h2 className="text-xl font-bold">{result.state}</h2>
      <p>Scope: {result.executionScope}</p>
      <p>요청 revision: {String(result.workspace?.requested_project_revision ?? attempt?.revision ?? '미확인')} →
        관측 revision: {String(result.workspace?.project_revision ?? '미확인')}</p>
      <p>Blocking reasons: {result.blockingReasons.join(', ') || '추가 업무 실행 및 사람 검토 필요'}</p>
      <p>사람 승인 실행: 없음 · 업무 쓰기: 없음 · 전체 업무 완료: 아님</p>
      <p>이 실행은 사람 승인을 수행하지 않습니다. 기존 B20 승인 여부를 false로 재판정하지 않습니다.</p>
      {preflightConfiguration.mode === 'reader' ? <>
        <p>RAG Reference/Source: 이 B04 preflight의 조회 범위에 포함되지 않음</p>
        <p>Preflight 문서: 생성·연결 없음. 위 B17 견적은 별도로 조회한 문서입니다.</p>
      </> : <>
        <p>입력: fresh GET baseline 확인 후 local snapshot replay. 전체 업무 실행·완료 아님.</p>
        <p>진단의 문서 연결 정보:</p>
        <pre className="whitespace-pre-wrap break-all">{JSON.stringify(result.workspace?.document ?? null, null, 2)}</pre>
        <p>B17 버튼은 별도의 실제 견적 조회입니다. 고객 수락·계약·결제 완료를 추정하지 않습니다.</p>
      </>}
    </section>}
  </main>
}
