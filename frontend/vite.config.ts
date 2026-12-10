import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { readFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { ServerResponse } from 'node:http'
import { defineConfig, loadEnv, type Plugin } from 'vite'
import { agentPreflightProxy } from './agentPreflightProxy.js'
import { approvedEstimatePath, validateBoundEstimate, boundApprovalPath, validateBoundApprovalPage } from './src/shared/api/agentPreflightApi.js'
import { resolvePreflightScope } from './src/shared/api/preflightScope.js'

const apiPrefix = '/api/v1'
const healthPath = `${apiPrefix}/health`
const projectsPath = `${apiPrefix}/projects`
const detailPrefix = `${projectsPath}/`
const backendOrigin = 'http://127.0.0.1:8000'
const loopbackHost = /^(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?$/i
const loopbackAddresses = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1'])
const projectIdFormat = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$/

function sendProxyError(response: ServerResponse, status: number, message: string) {
  response.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  })
  response.end(JSON.stringify({ error: { message } }))
}

function projectReadProxy(readToken: string | undefined): Plugin {
  return {
    name: 'p2-project-read-proxy',
    configureServer(server) {
      server.middlewares.use(async (request, response, next) => {
        const target = request.url ?? ''
        const [path] = target.split('?', 1)
        if (path !== apiPrefix && !path.startsWith(`${apiPrefix}/`)) {
          next()
          return
        }

        const { host, origin, 'sec-fetch-site': fetchSite } = request.headers
        if (
          !host ||
          !loopbackHost.test(host) ||
          !loopbackAddresses.has(request.socket.remoteAddress ?? '') ||
          (origin !== undefined && origin !== `http://${host}`) ||
          (fetchSite !== undefined && fetchSite !== 'same-origin' && fetchSite !== 'none')
        ) {
          sendProxyError(response, 403, 'Use the local Frontend origin.')
          return
        }
        if (request.method !== 'GET') {
          response.setHeader('Allow', 'GET')
          sendProxyError(response, 405, 'Project read requests must use GET.')
          return
        }
        const contentLength = request.headers['content-length']
        if (
          request.headers['transfer-encoding'] ||
          (contentLength !== undefined && contentLength !== '0')
        ) {
          sendProxyError(response, 400, 'Project read requests must not include a body.')
          return
        }

        const isHealth = path === healthPath
        const isBoundEstimate = target === approvedEstimatePath
        const isBoundApproval = target === boundApprovalPath
        const isDetail =
          path.startsWith(detailPrefix) &&
          projectIdFormat.test(path.slice(detailPrefix.length).replace(/%3a/gi, ':'))
        if (!isHealth && path !== projectsPath && !isDetail && !isBoundEstimate && !isBoundApproval) {
          sendProxyError(response, 404, 'This path is outside the local project read API.')
          return
        }
        if (!isHealth && !readToken) {
          sendProxyError(response, 401, 'The server-side project read token is missing.')
          return
        }

        const disconnected = new AbortController()
        response.once('close', () => disconnected.abort())
        const timeout = AbortSignal.timeout(9_000)

        try {
          const headers = new Headers({ Accept: 'application/json' })
          if (!isHealth && readToken) {
            headers.set('Authorization', `Bearer ${readToken}`)
          }
          const upstream = await fetch(new URL(target, backendOrigin), {
            headers,
            redirect: 'error',
            signal: AbortSignal.any([disconnected.signal, timeout]),
          })
          const body = await upstream.text()
          if (response.destroyed) return
          if (isBoundApproval && upstream.ok) {
            try { validateBoundApprovalPage(JSON.parse(body).data) }
            catch { sendProxyError(response, 502, 'Approval binding unavailable.'); return }
          }
          if (isBoundEstimate && upstream.ok) {
            try { validateBoundEstimate(JSON.parse(body).data) }
            catch { sendProxyError(response, 502, 'Estimate document binding mismatch.'); return }
          }
          response.writeHead(upstream.status, {
            'Content-Type': 'application/json; charset=utf-8',
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
          })
          response.end(body)
        } catch {
          if (response.destroyed) return
          if (timeout.aborted) {
            sendProxyError(response, 504, 'The local Backend did not respond in time.')
            return
          }
          sendProxyError(response, 502, 'The local Backend is unavailable.')
        }
      })
    },
  }
}

export default defineConfig(({ command, isPreview, mode }) => {
  const officeMode = command === 'serve' && !isPreview && process.env.VITE_OFFICE_CANDIDATE === '1'
  const officeHttps = officeMode && process.env.P2_OFFICE_HTTPS === '1'
  const officeBackendPort = process.env.P2_OFFICE_BACKEND_PORT ?? (officeHttps ? '8003' : '8002')
  const officePort = Number(process.env.P2_OFFICE_FRONTEND_PORT ?? (officeHttps ? '5176' : '5174'))
  if (officeMode && (!Number.isInteger(officePort) || officePort < 1024 || officePort > 65535)) {
    throw new Error('Invalid Office frontend port')
  }
  let https: { cert: Buffer; key: Buffer } | undefined
  if (officeHttps) {
    const cert = process.env.P2_OFFICE_TLS_CERT_FILE
    const key = process.env.P2_OFFICE_TLS_KEY_FILE
    if (!cert || !key) throw new Error('Office HTTPS requires a local certificate and private-key file')
    https = { cert: readFileSync(cert), key: readFileSync(key) }
  }
  if (officeMode && officeBackendPort !== '8002' && officeBackendPort !== '8003') {
    throw new Error('Unsupported Office Backend port')
  }
  const preflightMode = resolvePreflightScope(process.env.P2_PREFLIGHT_SCOPE_MODE).mode
  const projectReadEnabled =
    !officeMode && command === 'serve' && !isPreview && process.env.P2_ENABLE_PROJECT_READ === '1'
  const readToken = process.env.P2_READ_TOKEN ?? process.env.P2_DEMO_READ_TOKEN
  // Office mode: enable the AI PM button when the Backend PM gateway flag is set in the same env file.
  // An explicit VITE_OFFICE_PM_ENABLED (frontend .env files or process env) still takes precedence.
  const officePmEnabled = officeMode
    ? loadEnv(mode, dirname(fileURLToPath(import.meta.url)), 'VITE_').VITE_OFFICE_PM_ENABLED ??
      process.env.P2_OFFICE_PM_ENABLED
    : undefined

  return {
    server: officeMode ? { host: '127.0.0.1', port: officePort, strictPort: true, https,
      proxy: { '/api/v1/office/': { target: 'http://127.0.0.1:' + officeBackendPort } } } : undefined,
    plugins: [
      react(),
      tailwindcss(),
      projectReadEnabled && projectReadProxy(readToken?.trim()),
      !officeMode && command === 'serve' && !isPreview && process.env.P2_ENABLE_AGENT_PREFLIGHT === '1' &&
        agentPreflightProxy(process.env.P2_AGENT_SERVICE_CLIENT_TOKEN, preflightMode),
    ],
    define: {
      __P2_PROJECT_READ_ENABLED__: JSON.stringify(projectReadEnabled),
      __P2_PREFLIGHT_SCOPE_MODE__: JSON.stringify(preflightMode),
      ...(officePmEnabled !== undefined && { 'import.meta.env.VITE_OFFICE_PM_ENABLED': JSON.stringify(officePmEnabled) }),
      ...(!officeMode && command === 'serve' && !isPreview && process.env.P2_ENABLE_AGENT_PREFLIGHT === '1' && { 'import.meta.env.P2_AGENT_PREFLIGHT_ENABLED': 'true' }),
    },
  }
})
