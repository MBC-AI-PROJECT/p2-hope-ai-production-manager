import {
  createHttpTransport,
  HttpTransportError,
  type ApiTransport,
} from './httpTransport'

declare const __P2_PROJECT_READ_ENABLED__: boolean

export const projectReadEnabled = __P2_PROJECT_READ_ENABLED__

const PROJECT_STATUSES = [
  'inquiry',
  'needs_info',
  'planning',
  'estimating',
  'review_blocked',
  'awaiting_internal_approval',
  'awaiting_client',
  'clarification_required',
  'on_hold',
  'cancelled',
  'confirmed',
  'in_production',
  'delivered',
  'invoicing',
  'awaiting_payment',
  'closed',
] as const

export type ProjectStatus = (typeof PROJECT_STATUSES)[number]

export type ProjectRequirements = {
  video_type: string | null
  budget_krw: number | null
  shoot_date: string | null
  location_label: string | null
  delivery_date: string | null
  deliverable_spec: string | null
  missing_fields: string[]
}

export type ProjectContract = {
  contract_id: string
  status: string
  currency: 'KRW'
  total_krw: number
  confirmed_paid_krw: number
  outstanding_krw: number
}

export type ProjectDto = {
  project_id: string
  client_id: string
  project_family_id: string
  title: string
  status: ProjectStatus
  revision: number
  requirements: ProjectRequirements
  synthetic: true
}

export type ProjectDetailDto = ProjectDto & {
  contract_id: string | null
  contract: ProjectContract | null
}

export type ProjectPageDto = {
  items: ProjectDto[]
  next_cursor: string | null
}

export type HealthDto = {
  status?: 'ok'
  schema_version?: '1.1'
  mode?: 'demo'
}

export class ProjectApiSchemaError extends Error {
  constructor() {
    super('Backend returned a response that does not match the read API schema.')
    this.name = 'ProjectApiSchemaError'
  }
}

type JsonRecord = Record<string, unknown>

function isProjectStatus(value: unknown): value is ProjectStatus {
  return PROJECT_STATUSES.some((status) => status === value)
}

function isRecord(value: unknown): value is JsonRecord {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function requireRecord(value: unknown): JsonRecord {
  if (!isRecord(value)) {
    throw new ProjectApiSchemaError()
  }

  return value
}

function requireString(value: unknown): string {
  if (typeof value !== 'string') {
    throw new ProjectApiSchemaError()
  }

  return value
}

function requireNullableString(value: unknown): string | null {
  if (value === null) {
    return null
  }

  return requireString(value)
}

function requirePositiveInteger(value: unknown): number {
  if (!Number.isSafeInteger(value) || typeof value !== 'number' || value <= 0) {
    throw new ProjectApiSchemaError()
  }

  return value
}

function requireNonNegativeInteger(value: unknown): number {
  if (
    !Number.isSafeInteger(value) ||
    typeof value !== 'number' ||
    value < 0
  ) {
    throw new ProjectApiSchemaError()
  }

  return value
}

function requireDateOrNull(value: unknown): string | null {
  if (value === null) {
    return null
  }

  const date = requireString(value)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
    throw new ProjectApiSchemaError()
  }

  const parsed = new Date(`${date}T00:00:00.000Z`)
  if (Number.isNaN(parsed.getTime()) || parsed.toISOString().slice(0, 10) !== date) {
    throw new ProjectApiSchemaError()
  }

  return date
}

function parseRequirements(value: unknown): ProjectRequirements {
  const requirements = requireRecord(value)
  const missingFields = requirements.missing_fields
  if (
    !Array.isArray(missingFields) ||
    !missingFields.every((field) => typeof field === 'string')
  ) {
    throw new ProjectApiSchemaError()
  }

  const budget =
    requirements.budget_krw === null
      ? null
      : requireNonNegativeInteger(requirements.budget_krw)

  return {
    video_type: requireNullableString(requirements.video_type),
    budget_krw: budget,
    shoot_date: requireDateOrNull(requirements.shoot_date),
    location_label: requireNullableString(requirements.location_label),
    delivery_date: requireDateOrNull(requirements.delivery_date),
    deliverable_spec: requireNullableString(requirements.deliverable_spec),
    missing_fields: missingFields,
  }
}

function parseProject(value: unknown): ProjectDto {
  const project = requireRecord(value)
  const status = project.status
  if (!isProjectStatus(status)) {
    throw new ProjectApiSchemaError()
  }
  if (project.synthetic !== true) {
    throw new ProjectApiSchemaError()
  }

  return {
    project_id: requireString(project.project_id),
    client_id: requireString(project.client_id),
    project_family_id: requireString(project.project_family_id),
    title: requireString(project.title),
    status,
    revision: requirePositiveInteger(project.revision),
    requirements: parseRequirements(project.requirements),
    synthetic: true,
  }
}

function parseContract(value: unknown): ProjectContract {
  const contract = requireRecord(value)
  if (contract.currency !== 'KRW') {
    throw new ProjectApiSchemaError()
  }

  return {
    contract_id: requireString(contract.contract_id),
    status: requireString(contract.status),
    currency: 'KRW',
    total_krw: requireNonNegativeInteger(contract.total_krw),
    confirmed_paid_krw: requireNonNegativeInteger(
      contract.confirmed_paid_krw,
    ),
    outstanding_krw: requireNonNegativeInteger(contract.outstanding_krw),
  }
}

function parseProjectDetail(value: unknown): ProjectDetailDto {
  const project = requireRecord(value)
  const base = parseProject(project)
  const contractValue = project.contract

  return {
    ...base,
    contract_id: requireNullableString(project.contract_id),
    contract:
      contractValue === null ? null : parseContract(contractValue),
  }
}

function parseEnvelope<T>(
  value: unknown,
  parseData: (data: unknown) => T,
): T {
  const envelope = requireRecord(value)
  const meta = requireRecord(envelope.meta)
  requireString(meta.request_id)
  if ('schema_version' in meta && meta.schema_version !== '1.1') {
    throw new ProjectApiSchemaError()
  }

  return parseData(envelope.data)
}

function parseHealth(value: unknown): HealthDto {
  const health = requireRecord(value)
  if (
    ('status' in health && health.status !== 'ok') ||
    ('schema_version' in health && health.schema_version !== '1.1') ||
    ('mode' in health && health.mode !== 'demo')
  ) {
    throw new ProjectApiSchemaError()
  }

  return {
    status: health.status as HealthDto['status'],
    schema_version: health.schema_version as HealthDto['schema_version'],
    mode: health.mode as HealthDto['mode'],
  }
}

function getTransport(): ApiTransport {
  if (typeof window === 'undefined') {
    throw new Error('Project read API is only available in the browser.')
  }

  return createHttpTransport({
    baseUrl: window.location.origin,
    timeoutMs: 10_000,
  })
}

export async function getProjectHealth(
  signal?: AbortSignal,
): Promise<HealthDto> {
  const response = await getTransport().request({
    path: '/api/v1/health',
    method: 'GET',
    signal,
  })

  return parseEnvelope(response, parseHealth)
}

export async function listProjects(
  cursor: string | null,
  signal?: AbortSignal,
): Promise<ProjectPageDto> {
  const query = new URLSearchParams({ limit: '20' })
  if (cursor !== null) {
    query.set('cursor', cursor)
  }

  const response = await getTransport().request({
    path: `/api/v1/projects?${query.toString()}`,
    method: 'GET',
    signal,
  })

  return parseEnvelope(response, (data) => {
    const page = requireRecord(data)
    if (!Array.isArray(page.items)) {
      throw new ProjectApiSchemaError()
    }

    const nextCursor = page.next_cursor
    if (nextCursor !== null && typeof nextCursor !== 'string') {
      throw new ProjectApiSchemaError()
    }

    return {
      items: page.items.map(parseProject),
      next_cursor: nextCursor,
    }
  })
}

export async function getProject(
  projectId: string,
  signal?: AbortSignal,
): Promise<ProjectDetailDto> {
  const response = await getTransport().request({
    path: `/api/v1/projects/${encodeURIComponent(projectId)}`,
    method: 'GET',
    signal,
  })

  return parseEnvelope(response, (data) => {
    const project = parseProjectDetail(data)
    if (project.project_id !== projectId) {
      throw new ProjectApiSchemaError()
    }

    return project
  })
}

export function describeProjectReadError(
  error: unknown,
): { title: string; message: string; state: 'error' | 'blocked' } | null {
  if (
    error instanceof HttpTransportError &&
    error.kind === 'aborted'
  ) {
    return null
  }

  if (error instanceof ProjectApiSchemaError) {
    return {
      title: 'Backend 응답 형식 오류',
      message: '응답이 조회 API 계약과 일치하지 않아 표시를 중단했습니다.',
      state: 'error',
    }
  }

  if (error instanceof HttpTransportError) {
    if (error.status === 401) {
      return {
        title: 'Backend 인증이 필요합니다.',
        message: '서버 측 조회 토큰 설정을 확인하세요. 토큰은 브라우저에 입력하지 않습니다.',
        state: 'blocked',
      }
    }
    if (error.status === 404) {
      return {
        title: '프로젝트를 찾을 수 없습니다.',
        message: 'Backend에서 해당 합성 프로젝트를 찾지 못했습니다.',
        state: 'error',
      }
    }
    if (error.kind === 'timeout' || error.status === 504) {
      return {
        title: 'Backend 응답 시간 초과',
        message: '요청이 제한 시간 안에 완료되지 않았습니다.',
        state: 'error',
      }
    }
    if (error.kind === 'network' || error.status === 502) {
      return {
        title: 'Backend 연결 실패',
        message: '로컬 Backend가 실행 중인지 확인하세요.',
        state: 'error',
      }
    }
    if (error.kind === 'invalid_response') {
      return {
        title: 'Backend 응답 해석 실패',
        message: 'JSON 응답이 비어 있거나 올바른 형식이 아닙니다.',
        state: 'error',
      }
    }
    if (error.status !== undefined && error.status >= 500) {
      return {
        title: 'Backend 서비스 오류',
        message: `조회 요청이 HTTP ${error.status}로 실패했습니다.`,
        state: 'error',
      }
    }
    if (error.status !== undefined) {
      return {
        title: 'Backend 조회 요청 실패',
        message: `조회 요청이 HTTP ${error.status}로 거부되었습니다.`,
        state: 'error',
      }
    }
  }

  return {
    title: 'Backend 조회 실패',
    message: '요청을 완료하지 못했습니다. 로컬 Backend 설정을 확인하세요.',
    state: 'error',
  }
}
