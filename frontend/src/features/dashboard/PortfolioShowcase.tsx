import { useEffect, useId, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, Pause, Play } from 'lucide-react'
import type { Portfolio } from '../../mocks/ui-demo/types'
import { demoPortfolioItems } from '../../mocks/ui-demo/portfolioData'
import Button from '../../shared/ui/Button'
import Card from '../../shared/ui/Card'
import PortfolioCard from './PortfolioCard'

type PortfolioShowcaseProps = {
  items?: Portfolio[]
  showProjectLinks?: boolean
}

const REDUCED_MOTION_QUERY = '(prefers-reduced-motion: reduce)'
const CARD_GAP = 16
const AUTO_SCROLL_PIXELS_PER_SECOND = 30

function PortfolioShowcase({
  items = demoPortfolioItems,
  showProjectLinks = true,
}: PortfolioShowcaseProps) {
  const headingId = useId()
  const viewportRef = useRef<HTMLDivElement>(null)
  const firstGroupRef = useRef<HTMLDivElement>(null)
  const secondGroupRef = useRef<HTMLDivElement>(null)
  const [loopDistance, setLoopDistance] = useState(0)
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(
    () =>
      typeof window !== 'undefined' &&
      window.matchMedia(REDUCED_MOTION_QUERY).matches,
  )
  const [isPlaying, setIsPlaying] = useState(() => !prefersReducedMotion)
  const [isHovered, setIsHovered] = useState(false)
  const [isFocused, setIsFocused] = useState(false)
  const [isTouching, setIsTouching] = useState(false)
  const isAutomaticallyMoving =
    isPlaying &&
    !prefersReducedMotion &&
    !isHovered &&
    !isFocused &&
    !isTouching &&
    loopDistance > 0

  useEffect(() => {
    const mediaQuery = window.matchMedia(REDUCED_MOTION_QUERY)
    const handlePreferenceChange = (event: MediaQueryListEvent) => {
      setPrefersReducedMotion(event.matches)
      if (event.matches) {
        setIsPlaying(false)
      }
    }

    mediaQuery.addEventListener('change', handlePreferenceChange)
    return () =>
      mediaQuery.removeEventListener('change', handlePreferenceChange)
  }, [])

  useEffect(() => {
    const firstGroup = firstGroupRef.current
    const secondGroup = secondGroupRef.current
    if (!firstGroup || !secondGroup) return

    const updateLoopDistance = () => {
      setLoopDistance(secondGroup.offsetLeft - firstGroup.offsetLeft)
    }
    const observer = new ResizeObserver(updateLoopDistance)

    updateLoopDistance()
    observer.observe(firstGroup)
    observer.observe(secondGroup)

    return () => observer.disconnect()
  }, [items.length])

  useEffect(() => {
    const viewport = viewportRef.current
    if (!viewport || !isAutomaticallyMoving) return

    let frameId = 0
    let previousFrameTime: number | undefined
    let scrollPosition = viewport.scrollLeft

    const advance = (frameTime: number) => {
      if (previousFrameTime !== undefined) {
        const elapsedMs = Math.min(frameTime - previousFrameTime, 100)
        scrollPosition +=
          (elapsedMs / 1000) * AUTO_SCROLL_PIXELS_PER_SECOND
        if (scrollPosition >= loopDistance) {
          scrollPosition %= loopDistance
        }
        viewport.scrollLeft = scrollPosition
      }

      previousFrameTime = frameTime
      frameId = requestAnimationFrame(advance)
    }

    frameId = requestAnimationFrame(advance)
    return () => cancelAnimationFrame(frameId)
  }, [isAutomaticallyMoving, loopDistance])

  const moveByCard = (direction: -1 | 1) => {
    const viewport = viewportRef.current
    const firstCard = firstGroupRef.current?.firstElementChild
    if (!viewport || !firstCard || loopDistance === 0) return

    const cardWidth =
      firstCard.getBoundingClientRect().width + CARD_GAP
    let nextPosition = viewport.scrollLeft + direction * cardWidth

    if (nextPosition < 0) {
      nextPosition += loopDistance
    } else if (nextPosition >= loopDistance) {
      nextPosition -= loopDistance
    }

    viewport.scrollLeft = nextPosition
  }

  const normalizeLoopPosition = (event: React.UIEvent<HTMLDivElement>) => {
    const viewport = event.currentTarget
    if (loopDistance > 0 && viewport.scrollLeft >= loopDistance) {
      viewport.scrollLeft %= loopDistance
    }
  }

  const handleBlur = (event: React.FocusEvent<HTMLElement>) => {
    const nextFocusedElement = event.relatedTarget
    if (
      !(nextFocusedElement instanceof Node) ||
      !event.currentTarget.contains(nextFocusedElement)
    ) {
      setIsFocused(false)
    }
  }

  return (
    <section
      role="region"
      aria-roledescription="carousel"
      aria-labelledby={headingId}
      className="col-span-full"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      onFocusCapture={() => setIsFocused(true)}
      onBlurCapture={handleBlur}
      onPointerDown={(event) => {
        if (event.pointerType === 'touch') setIsTouching(true)
      }}
      onPointerUp={(event) => {
        if (event.pointerType === 'touch') setIsTouching(false)
      }}
      onPointerCancel={() => setIsTouching(false)}
    >
      <Card className="overflow-hidden p-5">
        <div className="mb-4 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-primary">
              OUR WORK / 제작 포트폴리오
            </p>
            <h3
              id={headingId}
              className="mt-1 text-lg font-semibold text-navigation"
            >
              Portfolio Showcase
            </h3>
            <p className="mt-1 max-w-3xl text-sm text-muted-text">
              합성 시연 데이터이며 실제 고객 정보나 제작 실적이 아닙니다.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Button
              type="button"
              onClick={() => moveByCard(-1)}
              disabled={items.length < 2}
              aria-label="이전 포트폴리오"
              className="!size-11 !min-h-11 !px-0 !py-0"
            >
              <ChevronLeft aria-hidden="true" className="size-5" />
            </Button>
            <Button
              type="button"
              onClick={() => setIsPlaying((playing) => !playing)}
              disabled={prefersReducedMotion || items.length < 2}
              aria-label={
                prefersReducedMotion
                  ? '동작 감소 설정으로 자동 이동 중지'
                  : isPlaying
                    ? '자동 이동 일시정지'
                    : '자동 이동 재생'
              }
              aria-pressed={isPlaying && !prefersReducedMotion}
              className="!size-11 !min-h-11 !px-0 !py-0"
            >
              {isPlaying && !prefersReducedMotion ? (
                <Pause aria-hidden="true" className="size-5" />
              ) : (
                <Play aria-hidden="true" className="size-5" />
              )}
            </Button>
            <Button
              type="button"
              onClick={() => moveByCard(1)}
              disabled={items.length < 2}
              aria-label="다음 포트폴리오"
              className="!size-11 !min-h-11 !px-0 !py-0"
            >
              <ChevronRight aria-hidden="true" className="size-5" />
            </Button>
          </div>
        </div>

        {prefersReducedMotion && (
          <p role="status" className="mb-3 text-sm text-muted-text">
            동작 감소 설정이 켜져 있어 자동 이동을 중지했습니다. 직접 좌우로
            스크롤할 수 있습니다.
          </p>
        )}

        {items.length > 0 ? (
          <div
            ref={viewportRef}
            aria-label="포트폴리오 카드 목록"
            tabIndex={0}
            onScroll={normalizeLoopPosition}
            className="overflow-x-auto overscroll-x-contain touch-pan-x focus-visible:rounded-input focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
          >
            <div className="relative flex w-max gap-4 pb-2">
              <div
                ref={firstGroupRef}
                role="list"
                className="flex w-max gap-4"
              >
                {items.map((portfolio) => (
                  <PortfolioCard
                    key={portfolio.scenarioKey}
                    portfolio={portfolio}
                    showProjectLinks={showProjectLinks}
                  />
                ))}
              </div>
              <div
                ref={secondGroupRef}
                aria-hidden="true"
                className="flex w-max gap-4"
              >
                {items.map((portfolio) => (
                  <PortfolioCard
                    key={`duplicate-${portfolio.scenarioKey}`}
                    portfolio={portfolio}
                    showProjectLinks={showProjectLinks}
                    duplicate
                  />
                ))}
              </div>
            </div>
          </div>
        ) : (
          <p className="rounded-card border border-dashed border-slate-300 p-6 text-center text-sm text-muted-text">
            표시할 포트폴리오가 없습니다.
          </p>
        )}
      </Card>
    </section>
  )
}

export default PortfolioShowcase
