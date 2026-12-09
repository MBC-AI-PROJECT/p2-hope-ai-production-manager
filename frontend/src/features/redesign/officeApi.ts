export type Role = 'CLIENT' | 'ADMIN'
export type Project = { project_id: string; title: string; revision: number; status: string }
export type Message = { project_id: string; message_id: string; author: string; created_at: string; body: string; project_revision: number }

export async function request<T>(path: string, body?: object, key?: string): Promise<T> {
  const response = await fetch('/api/v1/office' + path, {
    method: body ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store',
    headers: body ? { 'Content-Type': 'application/json', 'X-Office-Request': '1', ...(key && { 'Idempotency-Key': key }) } : {},
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw new Error(String(response.status))
  return response.json()
}
