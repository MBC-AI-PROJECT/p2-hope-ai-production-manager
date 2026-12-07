import type { LucideIcon } from 'lucide-react'
import Card from './Card'

type MetricCardProps = {
  label: string
  value: string
  helper: string
  Icon: LucideIcon
}

function MetricCard({ label, value, helper, Icon }: MetricCardProps) {
  return (
    <Card className="col-span-6 flex min-h-36 flex-col justify-between p-5 xl:col-span-4 2xl:col-span-3">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-medium text-muted-text">{label}</p>
        <span className="flex size-10 items-center justify-center rounded-card bg-blue-50 text-primary">
          <Icon aria-hidden="true" className="size-5" />
        </span>
      </div>
      <div>
        <p className="text-2xl font-bold tracking-tight text-navigation">{value}</p>
        <p className="mt-1 text-xs text-muted-text">{helper}</p>
      </div>
    </Card>
  )
}

export default MetricCard
