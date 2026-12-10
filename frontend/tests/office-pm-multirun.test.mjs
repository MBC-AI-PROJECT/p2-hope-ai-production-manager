import assert from 'node:assert/strict'
import test from 'node:test'
import { createOfficePMRuns, officeRunScope } from '../src/features/redesign/officePMRuns.ts'

const message = { project_id: 'project-a', message_id: 'message-a', project_revision: 3 }
const scope = officeRunScope(message)
const other = { ...message, message_id: 'message-b' }
const reply = (run_id, status = 'QUEUED', report) => ({
  data: { ...message, run_id, status, source: 'deterministic_fake', ...(report !== undefined && {report}) },
})
const goodReport = {
  visibility: 'ADMIN_INTERNAL', missing_information: [], source_evidence: [], errors: [],
  client_questions_draft: null, inquiry_summary: 'Finished run one',
}

test('new execution gets a fresh key, duplicate clicks are blocked, and earlier results remain', async () => {
  let seq = 0
  const calls = []
  let resolve
  const runs = createOfficePMRuns((path, body, key) => {
    calls.push({path, body, key})
    if (path.includes('/runs/')) return Promise.resolve(reply('one', 'REVIEW_REQUIRED', goodReport))
    return new Promise(done => { resolve = done })
  }, () => 'key-' + ++seq)
  const first = runs.start(message, 'same task')
  assert.equal(runs.start(message, 'same task'), undefined)
  assert.equal(calls.length, 1)
  resolve(reply('one'))
  await first
  await runs.readRun(scope)
  const second = runs.start(message, 'same task')
  assert.equal(runs.entries(scope)[0].run.report.inquiry_summary, 'Finished run one')
  assert.equal(runs.entries(scope)[1].run, undefined)
  resolve(reply('two'))
  await second
  assert.deepEqual(calls.filter(c => c.body).map(c => c.key), ['key-1', 'key-2'])
  assert.equal(runs.entries(officeRunScope(other)).length, 0)
  assert.deepEqual(runs.entries(scope).map(entry => entry.run.run_id), ['one', 'two'])
})

test('an uncertain POST repeats only its original key and payload; GET failure recovers with GET', async () => {
  const calls = []
  let keys = 0
  const runs = createOfficePMRuns((path, body, key) => {
    calls.push({path, body, key})
    if (calls.length === 1 || calls.length === 3) return Promise.reject(new TypeError('offline'))
    if (body) return Promise.resolve(reply('one'))
    return Promise.resolve(reply('one', 'REVIEW_REQUIRED', goodReport))
  }, () => 'key-' + ++keys)
  await runs.start(message, 'original input')
  assert.equal(runs.entries(scope)[0].phase, 'post-error')
  assert.equal(runs.start(message, 'different input'), undefined)
  await runs.retryPost(scope)
  assert.deepEqual(calls[0], calls[1])
  assert.equal(keys, 1)
  await runs.readRun(scope)
  assert.equal(runs.entries(scope)[0].phase, 'read-error')
  assert.equal(runs.retryPost(scope), undefined)
  await runs.readRun(scope)
  assert.deepEqual(calls[2], calls[3])
  assert.equal(calls[3].body, undefined)
  assert.equal(runs.entries(scope)[0].phase, 'finished')
})

test('wrong message or Run ID never replaces a bound Run or leaks to a different scope', async () => {
  const payload = reply('one')
  let reads = 0
  const runs = createOfficePMRuns((_, body) => {
    if (body) return Promise.resolve(payload)
    return Promise.resolve(reads++ ? reply('another', 'REVIEW_REQUIRED', goodReport)
      : {data: {...reply('one', 'REVIEW_REQUIRED', goodReport).data, message_id: other.message_id}})
  })
  await runs.start(message, 'analysis')
  await runs.readRun(scope)
  await runs.readRun(scope)
  assert.equal(runs.entries(scope)[0].phase, 'read-error')
  assert.equal(runs.entries(scope)[0].run.run_id, 'one')
  assert.equal(runs.entries(scope)[0].run.report, undefined)
  assert.deepEqual(runs.entries(officeRunScope(other)), [])
})