import type { AgentExecutionStatus } from '../../shared/ui/StatusLabel'

export type DemoTone = 'neutral' | 'info' | 'warning' | 'success' | 'danger'

export type DemoProject = {
  key: string
  title: string
  clientLabel: string
  categoryLabel: string
  statusLabel: string
  statusTone: DemoTone
  dueLabel: string
  ownerLabel: string
  progressLabel: string
  description: string
  requirements: string[]
  missingRequirements: string[]
  productionPlan: string[]
  customerMessages: string[]
  timeline: { label: string; dateLabel: string }[]
  contractTotalLabel: string
  confirmedPaymentsLabel: string
  balanceLabel: string
}

export type Portfolio = {
  scenarioKey: string
  projectKey?: DemoProject['key']
  title: string
  videoTypeLabel: string
  completedAt: string
  thumbnailUrl?: string
  thumbnailTheme: 'brand' | 'product' | 'campaign' | 'culture' | 'documentary'
  source: 'synthetic'
}

export type DemoInboxState = 'new' | 'analyzing' | 'waiting' | 'draft'

export type DemoInboxItem = {
  scenarioKey: string
  projectKey: string
  subject: string
  senderLabel: string
  receivedLabel: string
  state: DemoInboxState
  stateLabel: string
  agentStatus: AgentExecutionStatus
  originalMessage: string
  analysisSummary: string
  missingRequirements: string[]
  draft: string
}

export type DemoEstimateLine = {
  scenarioKey: string
  description: string
  unitLabel: string
  unitPriceLabel: string
  quantityLabel: string
  daysLabel: string
  amountLabel: string
}

export type DemoEstimate = {
  scenarioKey: string
  projectKey: string
  revisionLabel: string
  rateCardLabel: string
  validationLabel: string
  totalLabel: string
  lines: DemoEstimateLine[]
}

export type DemoApproval = {
  scenarioKey: string
  projectKey: string
  title: string
  documentTypeLabel: string
  stateLabel: string
  versionLabel: string
  hashLabel: string
  validationLabel: string
  blockers: string[]
  evidenceSummary: string
}

export type DemoInvoice = {
  scenarioKey: string
  projectKey: string
  title: string
  stateLabel: string
  versionLabel: string
  contractTotalLabel: string
  confirmedPaymentsLabel: string
  balanceLabel: string
  ledger: { label: string; amountLabel: string; stateLabel: string }[]
}

export type DemoAgentRun = {
  scenarioKey: string
  projectKey: string
  roleLabel: string
  status: AgentExecutionStatus
  startedLabel: string
  durationLabel: string
  resultLabel: string
  errorMessage?: string
  artifactLabel: string
  timeline: { label: string; state: 'done' | 'current' | 'error' }[]
}

export type DemoEvidence = {
  scenarioKey: string
  title: string
  sourceLabel: string
  projectLabel: string
  excerpt: string
  originLabel: string
}
