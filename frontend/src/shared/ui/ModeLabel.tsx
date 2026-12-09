type UiMode = 'UI MOCK' | 'INTEGRATION DEMO' | 'LIVE' | '시연 모드'

type ModeLabelProps = {
  mode?: UiMode
}

const modeStyles: Record<UiMode, string> = {
  'UI MOCK': 'border-amber-300 bg-amber-50 text-amber-900',
  '시연 모드': 'border-slate-300 bg-slate-50 text-slate-700',
  'INTEGRATION DEMO': 'border-violet-300 bg-violet-50 text-violet-900',
  LIVE: 'border-emerald-300 bg-emerald-50 text-emerald-900',
}

const modeLabels: Record<UiMode, string> = {
  'UI MOCK': '화면 시연',
  '시연 모드': '시연 모드',
  'INTEGRATION DEMO': '연동 확인',
  LIVE: '실제 연결',
}

function ModeLabel({ mode = 'UI MOCK' }: ModeLabelProps) {
  return (
    <span
      className={[
        'inline-flex min-h-8 items-center rounded-full border px-3 text-xs font-semibold tracking-wide',
        modeStyles[mode],
      ].join(' ')}
      aria-label={`화면 유형: ${modeLabels[mode]}`}
    >
      {modeLabels[mode]}
    </span>
  )
}

export default ModeLabel
