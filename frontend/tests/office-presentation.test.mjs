import test from 'node:test'
import assert from 'node:assert/strict'
import { formatOfficeRequirements, formatOfficeTime, OfficeRequestError, officeErrorMessage } from '../src/features/redesign/officePresentation.ts'

test('Office timestamps cross the UTC day boundary in Seoul', () => {
  const before = formatOfficeTime('2026-12-09T14:59:00Z')
  const after = formatOfficeTime('2026-12-09T15:00:00+00:00')
  assert.match(before, /09.*23:59.*KST/)
  assert.match(after, /10.*00:00.*KST/)
  assert.equal(after, formatOfficeTime(Date.UTC(2026, 11, 9, 15)))
  for (const invalid of [undefined, null, '', 'badZ', '2026-12-09T15:00:00', NaN]) {
    assert.equal(formatOfficeTime(invalid), '시각 확인 불가')
  }
})

test('Office presents credential, session, access, connection and save failures distinctly', () => {
  const error = (status) => new OfficeRequestError(status)
  assert.match(officeErrorMessage(error(401), 'login'), /비밀번호/)
  assert.match(officeErrorMessage(error(401), 'read'), /세션/)
  assert.match(officeErrorMessage(error(403), 'read'), /권한/)
  assert.match(officeErrorMessage(error(404), 'read'), /찾을 수 없/)
  assert.match(officeErrorMessage(error(422), 'save'), /저장되지 않았/)
  assert.match(officeErrorMessage(error(null), 'read'), /연결/)
  assert.match(officeErrorMessage(error(500), 'save'), /확인하지 못/)
})

test('Office conditions keep the local date and distinguish zero, null and unavailable', () => {
  assert.deepEqual(formatOfficeRequirements({ shoot_date: '2026-12-10', budget_krw: 5000000 }),
    { shootDate: '2026-12-10', budget: '5,000,000원' })
  assert.equal(formatOfficeRequirements({ shoot_date: null, budget_krw: 0 }).budget, '0원')
  assert.deepEqual(formatOfficeRequirements({ shoot_date: null, budget_krw: null }),
    { shootDate: '미입력', budget: '미입력' })
  assert.equal(formatOfficeRequirements().budget, '확인 불가')
})
