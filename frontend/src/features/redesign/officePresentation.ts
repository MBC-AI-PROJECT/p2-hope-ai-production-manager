const seoulTime = new Intl.DateTimeFormat('ko-KR', {
  timeZone: 'Asia/Seoul',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

export function formatOfficeTime(value?: string | number | null) {
  if (value == null || (typeof value === 'string' && !/(?:Z|[+-]\d{2}:\d{2})$/i.test(value))) return '시각 확인 불가'
  const date = new Date(value)
  return Number.isFinite(date.getTime()) ? seoulTime.format(date) + ' KST' : '시각 확인 불가'
}

export class OfficeRequestError extends Error {
  readonly status: number | null
  readonly code?: string

  constructor(status: number | null, code?: string) {
    super('Office request failed')
    this.status = status
    this.code = code
  }
}

export function officeErrorMessage(error: unknown, action: 'login' | 'read' | 'save' | 'session') {
  const status = error instanceof OfficeRequestError ? error.status : null
  if (status === 401) return action === 'login'
    ? '계정 또는 비밀번호를 확인해 주세요.'
    : '세션이 만료되었거나 로그인이 필요합니다. 다시 로그인해 주세요.'
  if (status === 403) return '이 작업을 수행할 권한이 없습니다.'
  if (status === 404) return '프로젝트를 찾을 수 없거나 접근할 수 없습니다.'
  if (error instanceof OfficeRequestError) {
    if (error.code === 'AGENT_INVALID_RESPONSE' || error.code === 'AGENT_RESPONSE_MISMATCH') return 'AI 응답 검증에 실패했습니다.'
    if (error.code === 'AGENT_UNAVAILABLE') return 'AI 서비스에 연결하거나 요청을 확인할 수 없습니다.'
    if (error.code === 'Conflict') return '프로젝트 최신 상태를 확인한 뒤 문의를 다시 선택해 주세요.'
  }
  if (status === 409) return '저장 요청이 충돌했습니다. 기존 접수 내용을 확인해 주세요.'
  if (status === 422 && action === 'save') return '입력값을 확인해 주세요. 문의가 저장되지 않았습니다.'
  if (status === null || status === 502 || status === 503 || status === 504) return 'Backend 연결을 확인해 주세요.'
  return action === 'save' ? '저장 결과를 확인하지 못했습니다. 같은 내용으로 다시 시도할 수 있습니다.'
    : '요청을 완료하지 못했습니다. 잠시 후 다시 시도해 주세요.'
}

export function formatOfficeRequirements(requirements?: { shoot_date: string | null; budget_krw: number | null }) {
  const budget = requirements?.budget_krw
  return {
    shootDate: requirements ? requirements.shoot_date ?? '미입력' : '확인 불가',
    budget: requirements ? budget == null ? '미입력' : new Intl.NumberFormat('ko-KR').format(budget) + '원' : '확인 불가',
  }
}
