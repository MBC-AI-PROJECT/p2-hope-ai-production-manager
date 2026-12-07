import assert from 'node:assert/strict'
import { EventEmitter } from 'node:events'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { loadConfigFromFile } from 'vite'

const configFile = fileURLToPath(new URL('../vite.config.ts', import.meta.url))
const reader = 'fixture-reader-current'
const legacyReader = 'fixture-reader-legacy'

async function loadProxy(env, { command = 'serve', isPreview = false } = {}) {
  const keys = ['P2_ENABLE_PROJECT_READ', 'P2_READ_TOKEN', 'P2_DEMO_READ_TOKEN']
  const previous = Object.fromEntries(keys.map((name) => [name, process.env[name]]))
  for (const name of keys) {
    if (env[name] === undefined) delete process.env[name]
    else process.env[name] = env[name]
  }

  try {
    const { config } = await loadConfigFromFile(
      { command, mode: 'development', isPreview },
      configFile,
    )
    const proxy = config.plugins.find((plugin) => plugin?.name === 'p2-project-read-proxy')
    let middleware
    proxy?.configureServer({ middlewares: { use: (handler) => { middleware = handler } } })
    return { middleware, define: config.define }
  } finally {
    for (const name of keys) {
      if (previous[name] === undefined) delete process.env[name]
      else process.env[name] = previous[name]
    }
  }
}

function request(middleware, path, { method = 'GET', headers = {} } = {}) {
  return new Promise((resolve, reject) => {
    const response = new EventEmitter()
    response.setHeader = () => {}
    response.writeHead = (status) => { response.status = status }
    response.end = () => resolve(response.status)

    middleware(
      { url: path, method, socket: { remoteAddress: '127.0.0.1' }, headers: { host: 'localhost:5173', ...headers } },
      response,
      () => resolve(undefined),
    ).catch(reject)
  })
}

test('development proxy uses the current Reader token for project reads only', async (t) => {
  const forwarded = t.mock.method(globalThis, 'fetch', async () => new Response('{}'))
  const { middleware } = await loadProxy({
    P2_ENABLE_PROJECT_READ: '1',
    P2_READ_TOKEN: reader,
    P2_DEMO_READ_TOKEN: legacyReader,
  })

  for (const path of ['/api/v1/health', '/api/v1/projects?limit=20', '/api/v1/projects/PRJ-001']) {
    assert.equal(await request(middleware, path, {
      headers: { authorization: 'Bearer fixture-browser-value' },
    }), 200)
  }

  const calls = forwarded.mock.calls.map(({ arguments: [url, options] }) => [
    url.href, options.headers.get('authorization'), options.body,
  ])
  assert.deepEqual(calls, [
    ['http://127.0.0.1:8000/api/v1/health', null, undefined],
    ['http://127.0.0.1:8000/api/v1/projects?limit=20', 'Bearer ' + reader, undefined],
    ['http://127.0.0.1:8000/api/v1/projects/PRJ-001', 'Bearer ' + reader, undefined],
  ])
})

test('legacy Reader is used only when the current setting is absent', async (t) => {
  const forwarded = t.mock.method(globalThis, 'fetch', async () => new Response('{}'))
  const env = { P2_ENABLE_PROJECT_READ: '1', P2_DEMO_READ_TOKEN: legacyReader }
  const legacy = await loadProxy(env)
  assert.equal(await request(legacy.middleware, '/api/v1/projects'), 200)
  assert.equal(forwarded.mock.calls[0].arguments[1].headers.get('authorization'), 'Bearer ' + legacyReader)

  const empty = await loadProxy({ ...env, P2_READ_TOKEN: '' })
  assert.equal(await request(empty.middleware, '/api/v1/projects'), 401)
  assert.equal(forwarded.mock.callCount(), 1)
})

test('default serve, preview and build keep project reads disabled', async () => {
  for (const setup of [
    await loadProxy({ P2_READ_TOKEN: reader }),
    await loadProxy({ P2_ENABLE_PROJECT_READ: '1', P2_READ_TOKEN: reader }, { isPreview: true }),
    await loadProxy({ P2_ENABLE_PROJECT_READ: '1', P2_READ_TOKEN: reader }, { command: 'build' }),
  ]) {
    assert.equal(setup.middleware, undefined)
    assert.deepEqual(setup.define, { __P2_PROJECT_READ_ENABLED__: 'false' })
  }
})
