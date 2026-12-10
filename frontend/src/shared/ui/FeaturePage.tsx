import type { ReactNode } from 'react'
import { ChevronRight } from 'lucide-react'
import DemoNotice from './DemoNotice'

type FeaturePageProps = {
  title: string
  description: string
  breadcrumb?: string[]
  editorialLabel?: string
  actions?: ReactNode
  showDemoNotice?: boolean
  children: ReactNode
}

function FeaturePage({
  title,
  description,
  breadcrumb = [],
  editorialLabel,
  actions,
  showDemoNotice = true,
  children,
}: FeaturePageProps) {
  if (editorialLabel) {
    return (
      <div className="editorial editorial-page">
        <header className="editorial-page-intro">
          <p className="editorial-eyebrow">WORKSPACE / {editorialLabel}</p>
          <h1>{title}</h1>
          <p className="editorial-lead">{description}</p>
          {actions}
        </header>
        {showDemoNotice && <DemoNotice />}
        {children}
      </div>
    )
  }

  return (
    <div className="mx-auto grid w-full max-w-[1600px] grid-cols-12 content-start gap-6 p-6">
      <header className="col-span-full flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <nav aria-label="Breadcrumb" className="mb-2">
            <ol className="flex flex-wrap items-center gap-1 text-xs text-muted-text">
              <li>Workspace</li>
              {breadcrumb.map((item) => (
                <li key={item} className="flex items-center gap-1">
                  <ChevronRight aria-hidden="true" className="size-3" />
                  <span>{item}</span>
                </li>
              ))}
            </ol>
          </nav>
          <h2 className="text-2xl font-bold tracking-tight text-navigation">
            {title}
          </h2>
          <p className="mt-2 max-w-4xl leading-6 text-muted-text">
            {description}
          </p>
        </div>
        {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
      </header>
      {showDemoNotice && <DemoNotice />}
      {children}
    </div>
  )
}

export default FeaturePage
