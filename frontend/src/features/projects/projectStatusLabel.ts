const labels: Readonly<Record<string, string>> = {
  inquiry: '신규 문의',
  needs_info: '추가 정보 필요',
  planning: '제작 기획 중',
  estimating: '견적 작성 중',
  review_blocked: '추가 검토 필요',
  awaiting_internal_approval: '내부 승인 대기',
  awaiting_client: '고객 답변 대기',
  clarification_required: '고객 확인 필요',
  on_hold: '보류',
  cancelled: '취소',
  confirmed: '제작 확정',
  in_production: '제작 중',
  delivered: '납품 완료',
  invoicing: '청구 준비 중',
  awaiting_payment: '입금 대기',
  closed: '종료',
}

export function projectStatusLabel(status: string) {
  return Object.hasOwn(labels, status) ? labels[status] : status
}
