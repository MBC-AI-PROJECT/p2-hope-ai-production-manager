import { useState } from 'react'
import { ArrowUpRight, CirclePlay, Film } from 'lucide-react'
import { Link } from 'react-router-dom'
import { demoProjects } from '../../mocks/ui-demo/demoData'
import type { Portfolio } from '../../mocks/ui-demo/types'
import DemoBadge from '../../shared/ui/DemoBadge'

type PortfolioCardProps = {
  portfolio: Portfolio
  duplicate?: boolean
  showProjectLinks?: boolean
}

const thumbnailThemes: Record<Portfolio['thumbnailTheme'], string> = {
  brand: 'from-slate-950 via-blue-950 to-blue-700',
  product: 'from-slate-950 via-cyan-950 to-cyan-700',
  campaign: 'from-slate-950 via-emerald-950 to-emerald-700',
  culture: 'from-slate-950 via-violet-950 to-violet-700',
  documentary: 'from-slate-950 via-amber-950 to-amber-700',
}

function PortfolioCard({ portfolio, duplicate = false, showProjectLinks = true }: PortfolioCardProps) {
  const [thumbnailFailed, setThumbnailFailed] = useState(false)
  const project = showProjectLinks && portfolio.projectKey
    ? demoProjects.find((item) => item.key === portfolio.projectKey)
    : undefined
  const showThumbnail = Boolean(portfolio.thumbnailUrl) && !thumbnailFailed
  const completedAtLabel = portfolio.completedAt.replaceAll('-', '.')

  return (
    <article
      role="listitem"
      aria-roledescription="slide"
      aria-label={`${portfolio.title}, ${portfolio.videoTypeLabel}, ${completedAtLabel}`}
      aria-hidden={duplicate || undefined}
      className="w-[84vw] max-w-[360px] shrink-0 overflow-hidden rounded-card border border-slate-200 bg-surface shadow-sm"
    >
      <div className="relative aspect-video overflow-hidden bg-slate-900">
        {showThumbnail ? (
          <img
            src={portfolio.thumbnailUrl}
            alt=""
            loading="lazy"
            className="size-full object-cover"
            onError={() => setThumbnailFailed(true)}
          />
        ) : (
          <div
            aria-hidden="true"
            className={`flex size-full flex-col items-center justify-center gap-2 bg-gradient-to-br ${thumbnailThemes[portfolio.thumbnailTheme]} p-4 text-center text-white`}
          >
            <Film className="size-8 opacity-80" />
            <span className="text-sm font-semibold tracking-wide">
              {portfolio.videoTypeLabel}
            </span>
            <span className="text-xs text-white/75">
              {thumbnailFailed
                ? '이미지 미리보기'
                : '제작 유형 예시'}
            </span>
          </div>
        )}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 flex items-center justify-center bg-slate-950/15"
        >
          <CirclePlay className="size-12 text-white drop-shadow-lg" />
        </div>
        <DemoBadge
          tone="info"
          className="absolute left-3 top-3 border-white/80 bg-white/95 text-navigation"
        >
          합성 예시
        </DemoBadge>
      </div>

      <div className="grid gap-3 p-4">
        <div>
          <h4 className="font-semibold text-navigation">{portfolio.title}</h4>
          <p className="mt-1 text-sm text-muted-text">
            {portfolio.videoTypeLabel}
          </p>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-sm">
          <p className="text-muted-text">
            제작 완료 <time dateTime={portfolio.completedAt}>{completedAtLabel}</time>
          </p>
          {project && !duplicate ? (
            <Link
              to={`/projects/${project.key}`}
              className="inline-flex min-h-11 items-center gap-1 font-semibold text-primary underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
              aria-label={`${portfolio.title} 프로젝트 상세 보기`}
            >
              프로젝트 상세
              <ArrowUpRight aria-hidden="true" className="size-4" />
            </Link>
          ) : showProjectLinks && !duplicate ? (
            <span className="text-xs text-muted-text">
              프로젝트 상세 미연결
            </span>
          ) : null}
        </div>
      </div>
    </article>
  )
}

export default PortfolioCard
