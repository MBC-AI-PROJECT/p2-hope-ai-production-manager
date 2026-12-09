import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import type { ServerResponse } from 'node:http'
import { defineConfig, type Plugin } from 'vite'
import { agentPreflightProxy } from './agentPreflightProxy.ts'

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
        const isDetail =
          path.startsWith(detailPrefix) &&
          projectIdFormat.test(path.slice(detailPrefix.length).replace(/%3a/gi, ':'))
        if (!isHealth && path !== projectsPath && !isDetail) {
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

export default defineConfig(({ command, isPreview }) => {
  const officeMode = command === 'serve' && !isPreview && process.env.VITE_OFFICE_CANDIDATE === '1'
  const projectReadEnabled =
    !officeMode && command === 'serve' && !isPreview && process.env.P2_ENABLE_PROJECT_READ === '1'
  const readToken = process.env.P2_READ_TOKEN ?? process.env.P2_DEMO_READ_TOKEN
  const preflightEnabled =
    !officeMode && command === 'serve' && !isPreview && process.env.P2_ENABLE_AGENT_PREFLIGHT === '1'

  return {
    server: officeMode ? {
      host: '127.0.0.1', port: 5174, strictPort: true,
      proxy: { '/api/v1/office/': { target: 'http://127.0.0.1:8002' } },
    } : undefined,
    plugins: [
      react(),
      tailwindcss(),
      projectReadEnabled && projectReadProxy(readToken?.trim()),
      preflightEnabled && agentPreflightProxy(process.env.P2_AGENT_SERVICE_CLIENT_TOKEN),
    ],
    define: {
      __P2_PROJECT_READ_ENABLED__: JSON.stringify(projectReadEnabled),
      ...(preflightEnabled && { 'import.meta.env.P2_AGENT_PREFLIGHT_ENABLED': 'true' }),
    },
  }
})
