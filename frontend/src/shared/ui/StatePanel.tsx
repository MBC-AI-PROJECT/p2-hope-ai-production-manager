import type { ReactNode } from 'react'
import {
  CircleAlert,
  LoaderCircle,
  ShieldAlert,
  UserRound,
} from 'lucide-react'

type StatePanelProps =
  | {
      state: 'loading'
      message?: string
    }
  | {
      state: 'empty'
      title: string
      message?: string
    }
  | {
      state: 'error'
      title: string
      message: string
    }
  | {
      state: 'blocked'
      title: string
      message: string
    }
  | {
      state: 'waiting_human'
      title: string
      message: string
    }
  | {
      state: 'content'
      children: ReactNode
    }

function StatePanel(props: StatePanelProps) {
  if (props.state === 'content') {
    return <div>{props.children}</div>
  }

  if (props.state === 'loading') {
    return (
      <div
        aria-busy="true"
        aria-live="polite"
        className="flex min-h-20 items-center gap-3 rounded-card bg-background p-4 text-muted-text"
      >
        <LoaderCircle aria-hidden="true" className="size-5 animate-spin" />
        <span>{props.message ?? 'Loading…'}</span>
      </div>
    )
  }

  if (props.state === 'error') {
    return (
      <div
        role="alert"
        className="flex min-h-20 items-start gap-3 rounded-card border border-red-200 bg-red-50 p-4 text-red-900"
      >
        <CircleAlert aria-hidden="true" className="mt-0.5 size-5 shrink-0" />
        <div>
          <h3 className="font-semibold">{props.title}</h3>
          <p className="mt-1 text-sm">{props.message}</p>
        </div>
      </div>
    )
  }

  if (props.state === 'blocked') {
    return (
      <div
        role="status"
        className="flex min-h-20 items-start gap-3 rounded-card border border-red-200 bg-red-50 p-4 text-red-900"
      >
        <ShieldAlert aria-hidden="true" className="mt-0.5 size-5 shrink-0" />
        <div>
          <h3 className="font-semibold">{props.title}</h3>
          <p className="mt-1 text-sm">{props.message}</p>
        </div>
      </div>
    )
  }

  if (props.state === 'waiting_human') {
    return (
      <div
        role="status"
        className="flex min-h-20 items-start gap-3 rounded-card border border-amber-200 bg-amber-50 p-4 text-amber-950"
      >
        <UserRound aria-hidden="true" className="mt-0.5 size-5 shrink-0" />
        <div>
          <h3 className="font-semibold">{props.title}</h3>
          <p className="mt-1 text-sm">{props.message}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-20 rounded-card bg-background p-4">
      <h3 className="font-semibold text-text">{props.title}</h3>
      {props.message && (
        <p className="mt-1 text-sm text-muted-text">{props.message}</p>
      )}
    </div>
  )
}

export default StatePanel
