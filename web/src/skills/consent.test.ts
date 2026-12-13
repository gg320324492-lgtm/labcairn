/**
 * The consent contract's own rules, as values in and answers out.
 *
 * **Why these are separate from the dialog's tests.** The dialog's tests
 * watch the gate through the page; these watch the rule the gate is made of,
 * so a rule that stops refusing a name, a day that is not a day, or a record
 * that covers only some of the papers fails here by its own name rather than
 * as one more assertion inside a rendered dialog.
 */

import { describe, expect, it } from 'vitest'

import {
  consentProblem,
  coversAll,
  isRecordDate,
  isRoleLabel,
  readConsentAnswer,
  readConsentRecord,
  skillConsent,
} from './consent'
import { consentFixture, namedConsentFixture, undatedConsentFixture } from './consentFixtures'

describe('a role label is a role, not a person', () => {
  it('accepts the role words, alone or with lowercase segments', () => {
    for (const label of ['advisor', 'mentor-lab', 'reviewer-c', 'coauthor-2-b']) {
      expect(isRoleLabel(label)).toBe(true)
    }
  })

  it('refuses a person’s name and an upper-case segment', () => {
    for (const label of ['Lin', 'mentor-Lin', 'lab_1', '', 'person-a']) {
      expect(isRoleLabel(label)).toBe(false)
    }
  })
})

describe('a day is written YYYY-MM-DD and exists', () => {
  it('accepts a real day, leap days included', () => {
    expect(isRecordDate('2026-12-13')).toBe(true)
    expect(isRecordDate('2028-02-29')).toBe(true)
  })

  it('refuses a day that does not exist and another shape', () => {
    for (const day of ['2026-02-31', '2026-13-01', '2026-00-10', '13/12/2026', '2026-12-3']) {
      expect(isRecordDate(day)).toBe(false)
    }
  })
})

describe('a draft names what is missing, in the order the form asks', () => {
  it('passes a complete draft', () => {
    expect(
      consentProblem({ roleLabel: 'mentor-lab', date: '2026-12-13', scope: 'style_distillation' }),
    ).toBeNull()
  })

  it('names the label first, then the day, then the scope', () => {
    expect(consentProblem({ roleLabel: 'Lin', date: '2026-12-13', scope: 'x' })).toBe('role')
    expect(consentProblem({ roleLabel: 'mentor-lab', date: 'yesterday', scope: 'x' })).toBe('date')
    expect(
      consentProblem({ roleLabel: 'mentor-lab', date: '2026-12-13', scope: 'some_other_scope' }),
    ).toBe('scope')
  })
})

describe('a record read off an answer', () => {
  it('reads the fixture', () => {
    expect(readConsentRecord(consentFixture())).toEqual(consentFixture())
  })

  it('answers none for a record that fails any of its own checks', () => {
    expect(readConsentRecord(namedConsentFixture())).toBeNull()
    expect(readConsentRecord(undatedConsentFixture())).toBeNull()
    expect(readConsentRecord({ ...consentFixture(), recorded_by: '' })).toBeNull()
    expect(readConsentRecord(null)).toBeNull()
    expect(readConsentRecord('a string')).toBeNull()
  })

  it('reads an answer of a record and the papers it covers', () => {
    const answer = { record: consentFixture(), project_ids: ['a', 'b'] }
    expect(readConsentAnswer(answer)).toEqual(answer)
    expect(readConsentAnswer({ record: namedConsentFixture(), project_ids: ['a'] })).toBeNull()
    expect(readConsentAnswer({ record: consentFixture(), project_ids: [1] })).toBeNull()
    expect(readConsentAnswer(null)).toBeNull()
  })

  it('reads the record a detail carries, and none when it carries none', () => {
    expect(skillConsent({ consent: consentFixture() })).toEqual(consentFixture())
    expect(skillConsent({})).toBeNull()
  })
})

describe('one record must cover every paper', () => {
  it('covers all of them, or none of them', () => {
    const record = consentFixture()
    expect(coversAll(record, ['a', 'b', 'c'], ['a', 'b'])).toBe(true)
    expect(coversAll(record, ['a'], ['a', 'b'])).toBe(false)
    expect(coversAll({ ...record, scope: 'something_else' }, ['a'], ['a'])).toBe(false)
  })
})
