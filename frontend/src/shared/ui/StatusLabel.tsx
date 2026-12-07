import {
  Ban,
  CircleCheck,
  CircleDot,
  CircleX,
  LoaderCircle,
  UserRound,
} from 'lucide-react'

export type AgentExecutionStatus =
  | 'queued'
  | 'running'
  | 'waiting_human'
  | 'succeeded'
  | 'failed'
  | 'cancelled'

const statusDetails: Record<
  AgentExecutionStatus,
  {
    label: string
    className: string
    Icon: typeof CircleDot
  }
> = {
  queued: {
    label: 'Queued',
    className: 'border-slate-300 bg-slate-100 text-slate-800',
    Icon: CircleDot,
  },
  running: {
    label: 'Running',
    className: 'border-blue-300 bg-blue-50 text-blue-900',
    Icon: LoaderCircle,
  },
  waiting_human: {
    label: 'Waiting for human',
    className: 'border-amber-300 bg-amber-50 text-amber-900',
    Icon: UserRound,
  },
  succeeded: {
    label: 'Succeeded',
    className: 'border-emerald-300 bg-emerald-50 text-emerald-900',
    Icon: CircleCheck,
  },
  failed: {
    label: 'Failed',
    className: 'border-red-300 bg-red-50 text-red-900',
    Icon: CircleX,
  },
  cancelled: {
    label: 'Cancelled',
    className: 'border-slate-300 bg-slate-100 text-slate-700',
    Icon: Ban,
  },
}

type StatusLabelProps = {
  status: AgentExecutionStatus
}

function StatusLabel({ status }: StatusLabelProps) {
  const { label, className, Icon } = statusDetails[status]

  return (
    <span
      className={[
        'inline-flex min-h-8 items-center gap-2 rounded-full border px-3 text-sm font-medium',
        className,
      ].join(' ')}
    >
      <Icon aria-hidden="true" className="size-4" />
      {label}
    </span>
  )
}

export default StatusLabel
