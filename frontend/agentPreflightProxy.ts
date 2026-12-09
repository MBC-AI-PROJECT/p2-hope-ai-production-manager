import type { Plugin } from 'vite'
import type { ServerResponse } from 'node:http'
import { resolvePreflightScope } from './src/shared/api/preflightScope.js'

const prefix = '/agent/v1/'
const runs = '/agent/v1/runs'
const runRead = /^\/agent\/v1\/runs\/run_[a-f0-9]{32}(?:\/result)?$/
const localAddresses = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1'])

function reject(response: ServerResponse, status: number, code: string) {
  response.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  })
  response.end(JSON.stringify({ error: { code } }))
}

// Owner-reviewed candidate only. Backend credentials never enter this proxy.
// Launcher supplies the SAME separate client credential held by the 8010 app.
export function agentPreflightProxy(clientCredential: string | undefined, mode?: string): Plugin {
  const { scope: executionScope, inputMode } = resolvePreflightScope(mode)
  return {
    name: 'p2-agent-readonly-preflight-proxy',
    configureServer(server) {
      server.middlewares.use(async (request, response, next) => {
        const path = request.url ?? ''
        if (!path.startsWith(prefix) && path !== '/agent/v1') {
          next()
          return
        }
        const { host, origin, 'sec-fetch-site': site } = request.headers
        if (!host || !/^(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?$/i.test(host) ||
            !localAddresses.has(request.socket.remoteAddress ?? '') ||
            (origin !== undefined && origin !== `http://${host}`) ||
            (site !== undefined && site !== 'same-origin' && site !== 'none')) {
          reject(response, 403, 'LOCAL_ORIGIN_REQUIRED')
          return
        }
        const isStart = path === runs && request.method === 'POST'
        const isRead = runRead.test(path) && request.method === 'GET'
        if (!isStart && !isRead) {
          // No retry, approval, arbitrary route/query, or project-list forwarding.
          reject(response, 404, 'PREFLIGHT_ROUTE_NOT_ALLOWED')
          return
        }
        if (!clientCredential || !/^[A-Za-z0-9_-]{32,256}$/.test(clientCredential)) {
          reject(response, 503, 'PREFLIGHT_CLIENT_NOT_CONFIGURED')
          return
        }
        if (isRead && (request.headers['transfer-encoding'] ||
            (request.headers['content-length'] !== undefined && request.headers['content-length'] !== '0'))) {
          reject(response, 400, 'GET_BODY_NOT_ALLOWED')
          return
        }
        const disconnect = new AbortController()
        response.once('close', () => disconnect.abort())
        const timeout = AbortSignal.timeout(15_000)
        // A body timeout also breaks an incomplete incoming POST stream.
        const stopBody = () => request.destroy()
        timeout.addEventListener('abort', stopBody, { once: true })
        let body: string | undefined
        const headers = new Headers({ Accept: 'application/json',
          Authorization: `Bearer ${clientCredential}` })
        try {
          if (isStart) {
            const key = request.headers['idempotency-key']
            if (typeof key !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$/.test(key) ||
                !/^application\/json(?:\s*;.*)?$/i.test(request.headers['content-type'] ?? '')) {
              reject(response, 422, 'PREFLIGHT_REQUEST_INVALID')
              return
            }
            const chunks: Buffer[] = []
            let size = 0
            for await (const chunk of request.iterator({ destroyOnReturn: false })) {
              const bytes = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk)
              size += bytes.length
              if (size > 65_536) {
                response.setHeader('Connection', 'close')
                reject(response, 413, 'REQUEST_TOO_LARGE')
                return
              }
              chunks.push(bytes)
            }
            const text = Buffer.concat(chunks).toString('utf8')
            let input: unknown
            try { input = JSON.parse(text) } catch {
              reject(response, 422, 'PREFLIGHT_REQUEST_INVALID')
              return
            }
            if (typeof input !== 'object' || input === null || Array.isArray(input)) {
              reject(response, 422, 'PREFLIGHT_REQUEST_INVALID')
              return
            }
            const value = input as Record<string, unknown>
            if (Object.keys(value).sort().join(',') !== 'expected_project_revision,mode,project_id,workflow' ||
                value.project_id !== 'PRJ-001' || value.workflow !== 'intake' || value.mode !== 'live' ||
                typeof value.expected_project_revision !== 'number' ||
                !Number.isInteger(value.expected_project_revision) ||
                value.expected_project_revision < 1 || value.expected_project_revision > 2147483647) {
              reject(response, 422, 'PREFLIGHT_REQUEST_INVALID')
              return
            }
            // Preserve original JSON for service duplicate-field rejection.
            body = text
            headers.set('Content-Type', 'application/json')
            headers.set('Idempotency-Key', key)
          }
          const upstream = await fetch(`http://127.0.0.1:8010${path}`, {
            method: request.method, headers, body, redirect: 'error',
            signal: AbortSignal.any([disconnect.signal, timeout]),
          })
          if (upstream.headers.get('x-p2-execution-scope') !== executionScope) {
            reject(response, 502, 'UPSTREAM_PREFLIGHT_SCOPE_MISMATCH')
            return
          }
          if (inputMode && upstream.headers.get('x-p2-input-mode') !== inputMode) {
            reject(response, 502, 'UPSTREAM_INPUT_MODE_MISMATCH')
            return
          }
          const text = await upstream.text()
          if (response.destroyed) return
          response.writeHead(upstream.status, {
            'Content-Type': 'application/json; charset=utf-8',
            'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
            'X-P2-Execution-Scope': executionScope,
            ...(inputMode ? { 'X-P2-Input-Mode': inputMode } : {}),
          })
          response.end(text)
        } catch {
          if (!response.destroyed) reject(response, timeout.aborted ? 504 : 502,
            timeout.aborted ? 'PREFLIGHT_OUTCOME_REQUIRES_LOOKUP' : 'PREFLIGHT_UPSTREAM_UNAVAILABLE')
        } finally {
          timeout.removeEventListener('abort', stopBody)
        }
      })
    },
  }
}
