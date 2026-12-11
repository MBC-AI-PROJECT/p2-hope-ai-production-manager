import { OfficeRequestError } from './officePresentation'

export type Role = 'CLIENT' | 'ADMIN'
export type Project = { project_id: string; title: string; revision: number; status: string; requirements?: {
  shoot_date: string | null
  budget_krw: number | null
} }
export type Message = { project_id: string; message_id: string; author: string; created_at: string; body: string; project_revision: number }

export async function request<T>(path: string, body?: object, key?: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch('/api/v1/office' + path, {
    signal,
    method: body ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store',
    headers: body ? { 'Content-Type': 'application/json', 'X-Office-Request': '1', ...(key && { 'Idempotency-Key': key }) } : {},
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    const pmRequest = path.startsWith('/pm/') || path.includes('/pm/runs/')
    const payload = pmRequest ? await response.json().catch(() => null) : null
    const code = payload?.error?.code
    throw new OfficeRequestError(response.status, typeof code === 'string' ? code : undefined)
  }
  if (!response.headers.get('content-type')?.includes('application/json')) throw new OfficeRequestError(null)
  return response.json()
}
