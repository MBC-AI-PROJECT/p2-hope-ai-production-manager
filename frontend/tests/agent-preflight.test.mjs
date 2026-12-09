import assert from 'node:assert/strict'
import { EventEmitter } from 'node:events'
import { Readable } from 'node:stream'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { createServer, loadConfigFromFile } from 'vite'

const configFile = fileURLToPath(new URL('../vite.config.ts', import.meta.url))
const scope = 'PRJ-001-B04-READONLY-PREFLIGHT'
const runs = '/agent/v1/runs'
const runId = 'run_' + 'a'.repeat(32)
const poll = runs + '/' + runId
const fixtureCredential = 'fixture-local-client-credential-1234'
const startBody = {
  project_id: 'PRJ-001',
  workflow: 'intake',
  mode: 'live',
  expected_project_revision: 3,
}

async function load({ enabled = true, command = 'serve', isPreview = false } = {}) {
  const previous = process.env.P2_ENABLE_AGENT_PREFLIGHT
  process.env.P2_ENABLE_AGENT_PREFLIGHT = enabled ? '1' : '0'
  try {
    const { config } = await loadConfigFromFile({ command, isPreview, mode: 'development' }, configFile)
    return config
  } finally {
    if (previous === undefined) delete process.env.P2_ENABLE_AGENT_PREFLIGHT
    else process.env.P2_ENABLE_AGENT_PREFLIGHT = previous
  }
}

function send(middleware, url, { method = 'GET', headers = {}, body } = {}) {
  return new Promise((resolve, reject) => {
    const request = Readable.from(body === undefined ? [] : [Buffer.from(body)])
    Object.assign(request, {
      url, method, socket: { remoteAddress: '127.0.0.1' },
      headers: { host: 'localhost:5173', ...headers },
    })
    const response = new EventEmitter()
    response.setHeader = () => {}
    response.writeHead = (status, headers) => { Object.assign(response, { status, headers }) }
    response.end = (body) => resolve(new Response(body, { status: response.status, headers: response.headers }))
    middleware(request, response, () => resolve(undefined)).catch(reject)
  })
}

function agentResponse(status, data, marker = scope) {
  return Response.json({ data, meta: { schema_version: '1.1' } }, {
    status, headers: { 'x-p2-execution-scope': marker },
  })
}

test('Agent proxy and UI are enabled only on explicitly opted-in development servers', async () => {
  for (const setup of [{ enabled: false }, { command: 'build' }, { isPreview: true }]) {
    const config = await load(setup)
    assert.equal(config.plugins.some((plugin) => plugin?.name === 'p2-agent-readonly-preflight-proxy'), false)
    assert.equal(config.define['import.meta.env.P2_AGENT_PREFLIGHT_ENABLED'], undefined)
  }
  const enabled = await load()
  assert.equal(enabled.plugins.some((plugin) => plugin?.name === 'p2-agent-readonly-preflight-proxy'), true)
  assert.equal(enabled.define['import.meta.env.P2_AGENT_PREFLIGHT_ENABLED'], 'true')
})

test('Client and Proxy use the pinned Agent Reader contract without treating G02 as workflow status', async (t) => {
  const vite = await createServer({ configFile, server: { middlewareMode: true, ws: false, bypassLock: true } })
  try {
    const { agentPreflightProxy } = await vite.ssrLoadModule('/agentPreflightProxy.ts')
    const client = await vite.ssrLoadModule('/src/shared/api/agentPreflightApi.ts')
    let middleware
    agentPreflightProxy(fixtureCredential).configureServer({ middlewares: { use: (handler) => { middleware = handler } } })
    const fixture = new Map([
      [runs, () => agentResponse(202, { run_id: runId, status: 'queued', poll_path: poll })],
      [poll, () => agentResponse(200, {
        run_id: runId, project_id: 'PRJ-001', workflow: 'intake', mode: 'live',
        status: 'failed', revision: 1, stage: 'human_review_boundary', errors: [{ code: 'WORKFLOW_REVIEW_REQUIRED' }],
      })],
      [poll + '/result', () => agentResponse(200, {
        run_id: runId, state: 'REVIEW_REQUIRED', blocking_reasons: ['HUMAN_REVIEW_REQUIRED'],
        durability: 'PROCESS_LOCAL_ONLY',
        workspace: {
          mode: 'business', requested_project_revision: 3, project_revision: 3,
          human_approval: { approved: false, execution_enabled: false },
        },
      })],
    ])
    const forwarded = []
    t.mock.method(globalThis, 'fetch', async (url, options) => {
      if (url.startsWith('/')) {
        assert.equal(options.credentials, 'omit')
        return send(middleware, url, {
          ...options, headers: {
            ...Object.fromEntries(new Headers(options.headers)), authorization: 'Bearer browser-fixture',
          },
        })
      }
      const address = new URL(url)
      assert.equal(address.origin, 'http://127.0.0.1:8010')
      assert.equal(options.headers.get('authorization'), 'Bearer ' + fixtureCredential)
      forwarded.push({ path: address.pathname, ...options })
      return fixture.get(address.pathname)(options)
    })

    const attempt = client.preparePreflight(3)
    assert.equal(await client.startPreflight(attempt), runId)
    await client.readPreflightSnapshot(runId)
    const result = await client.readPreflightResult(runId, undefined, 3)
    assert.deepEqual({ runId: result.runId, state: result.state, blockingReasons: result.blockingReasons, projectRevision: result.workspace?.project_revision }, {
      runId, state: 'REVIEW_REQUIRED', blockingReasons: ['HUMAN_REVIEW_REQUIRED'], projectRevision: 3,
    })
    assert.deepEqual(forwarded.map(({ path, method }) => [path, method]), [
      [runs, 'POST'], [poll, 'GET'], [poll + '/result', 'GET'],
    ])
    assert.deepEqual(JSON.parse(forwarded[0].body), startBody)
    assert.equal(forwarded[0].headers.get('idempotency-key'), attempt.idempotencyKey)

    const g01 = { method: 'POST', headers: { 'content-type': 'application/json', 'idempotency-key': 'fixture-key' } }
    assert.equal((await send(middleware, poll + '/retry', { method: 'POST' })).status, 404)
    assert.equal((await send(middleware, poll, { headers: { origin: 'http://other.test' } })).status, 403)
    assert.equal((await send(middleware, runs, { ...g01, body: JSON.stringify({ ...startBody, project_id: 'PRJ-002' }) })).status, 422)
    assert.equal(forwarded.length, 3)

    fixture.set(poll, () => agentResponse(200, {}, 'OTHER_SCOPE'))
    assert.equal((await send(middleware, poll)).status, 502)
    fixture.set(runs, () => Response.json({ error: { code: 'UNAUTHENTICATED' } }, {
      status: 401, headers: { 'x-p2-execution-scope': scope },
    }))
    await assert.rejects(client.startPreflight(attempt), { status: 401 })
    const beforeFailure = forwarded.length
    fixture.set(runs, () => { throw new Error('upstream connection closed') })
    await assert.rejects(client.startPreflight(attempt), /Preserve the existing key/)
    assert.equal(forwarded.length, beforeFailure + 1)

    const timeout = AbortSignal.timeout
    t.mock.method(AbortSignal, 'timeout', (milliseconds) => timeout(milliseconds === 15_000 ? 1 : milliseconds))
    fixture.set(runs, ({ signal }) => new Promise((_, reject) => {
      signal.addEventListener('abort', () => reject(signal.reason), { once: true })
    }))
    const watchdog = setTimeout(() => {}, 1_000)
    try {
      assert.equal((await send(middleware, runs, { ...g01, body: JSON.stringify(startBody) })).status, 504)
    } finally {
      clearTimeout(watchdog)
    }
  } finally {
    await vite.close()
  }
})
