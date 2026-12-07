import type { HTMLAttributes } from 'react'
import type { DemoTone } from '../../mocks/ui-demo/types'

type DemoBadgeProps = HTMLAttributes<HTMLSpanElement> & {
  tone?: DemoTone
}

const toneStyles: Record<DemoTone, string> = {
  neutral: 'border-slate-300 bg-slate-100 text-slate-800',
  info: 'border-blue-300 bg-blue-50 text-blue-900',
  warning: 'border-amber-300 bg-amber-50 text-amber-900',
  success: 'border-emerald-300 bg-emerald-50 text-emerald-900',
  danger: 'border-red-300 bg-red-50 text-red-900',
}

function DemoBadge({
  tone = 'neutral',
  className = '',
  children,
  ...props
}: DemoBadgeProps) {
  return (
    <span
      className={[
        'inline-flex min-h-8 items-center rounded-full border px-3 text-xs font-semibold',
        toneStyles[tone],
        className,
      ].join(' ')}
      {...props}
    >
      {children}
    </span>
  )
}

export default DemoBadge
