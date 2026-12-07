import type { Portfolio } from './types'

export const demoPortfolioItems: Portfolio[] = [
  {
    scenarioKey: 'portfolio-brand-sample',
    projectKey: 'demo-project-a',
    title: '기업 브랜드 홍보영상',
    videoTypeLabel: '브랜드 홍보',
    completedAt: '2026-11-18',
    thumbnailTheme: 'brand',
    source: 'synthetic',
  },
  {
    scenarioKey: 'portfolio-product-sample',
    projectKey: 'demo-project-d',
    title: '제품 홍보영상',
    videoTypeLabel: '제품 소개',
    completedAt: '2026-11-14',
    thumbnailTheme: 'product',
    source: 'synthetic',
  },
  {
    scenarioKey: 'portfolio-public-campaign-sample',
    projectKey: 'demo-project-b',
    title: '공공기관 캠페인',
    videoTypeLabel: '공익 캠페인',
    completedAt: '2026-11-10',
    thumbnailTheme: 'campaign',
    source: 'synthetic',
  },
  {
    scenarioKey: 'portfolio-cultural-event-sample',
    title: '문화 행사 기록',
    videoTypeLabel: '행사 기록',
    completedAt: '2026-11-05',
    thumbnailTheme: 'culture',
    source: 'synthetic',
  },
  {
    scenarioKey: 'portfolio-interview-documentary-sample',
    projectKey: 'demo-project-c',
    title: '인터뷰 다큐멘터리',
    videoTypeLabel: '인터뷰 다큐',
    completedAt: '2026-10-28',
    thumbnailTheme: 'documentary',
    source: 'synthetic',
  },
]
