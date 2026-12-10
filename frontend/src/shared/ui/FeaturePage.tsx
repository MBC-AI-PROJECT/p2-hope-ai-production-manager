import type { ReactNode } from 'react'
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
    <div className="hope-page mx-auto grid w-full max-w-[98rem] grid-cols-12 content-start gap-6">
      <header className="hope-page-intro col-span-full flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <nav aria-label="Breadcrumb">
            <ol className="editorial-eyebrow m-0 flex list-none flex-wrap items-center gap-1 p-0">
              <li>WORKSPACE</li>
              {breadcrumb.map((item) => (
                <li key={item} className="flex items-center gap-1">
                  <span aria-hidden="true">/</span>
                  <span>{item}</span>
                </li>
              ))}
            </ol>
          </nav>
          <h2 className="hope-page-title">{title}</h2>
          <p className="editorial-lead max-w-4xl">{description}</p>
        </div>
        {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
      </header>
      {showDemoNotice && <DemoNotice />}
      {children}
    </div>
  )
}

export default FeaturePage
