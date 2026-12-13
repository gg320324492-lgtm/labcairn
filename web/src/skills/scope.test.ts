// @vitest-environment node
/**
 * The author contract's one rule: whose style a row is.
 *
 * **What these hold.** A row the service attributed to the signed-in member
 * is *own*; one attributed to somebody else is the organization's, named by
 * the author's display name; and a row the service did not attribute — the
 * answer the service sends today, before the fields are wired — is read as
 * *own*, because the page cannot credit a style to a name it was not given.
 * A member the page does not know (`me === null`) is the same case.
 *
 * The strings here are the fixture's, not the interface's: the tests assert
 * the scope object, and the surfaces assert the sentence they draw from it.
 */

import { describe, expect, it } from 'vitest'

import { carriesAuthor, scopeOf } from './scope'

const ME = 'acct_me'
const THEIRS = 'acct_theirs'

describe('whose style a row is', () => {
  it('reads a row with no author fields as the member’s own', () => {
    expect(carriesAuthor({})).toBe(false)
    expect(scopeOf({}, ME)).toEqual({ kind: 'own' })
  })

  it('reads a half-attributed row as the member’s own rather than guessing a name', () => {
    expect(carriesAuthor({ distilled_by: THEIRS })).toBe(false)
    expect(carriesAuthor({ distilled_by: '', distilled_by_display_name: 'X' })).toBe(false)
    expect(scopeOf({ distilled_by: THEIRS }, ME)).toEqual({ kind: 'own' })
  })

  it('reads the member’s own attribution as own, and a teammate’s as the organization’s', () => {
    const mine = { distilled_by: ME, distilled_by_display_name: 'Mine' }
    const theirs = { distilled_by: THEIRS, distilled_by_display_name: 'Theirs' }
    expect(scopeOf(mine, ME)).toEqual({ kind: 'own' })
    expect(scopeOf(theirs, ME)).toEqual({ kind: 'organization', displayName: 'Theirs' })
  })

  it('reads an attributed row as own when the page has no account to compare', () => {
    const theirs = { distilled_by: THEIRS, distilled_by_display_name: 'Theirs' }
    expect(scopeOf(theirs, null)).toEqual({ kind: 'own' })
  })
})
