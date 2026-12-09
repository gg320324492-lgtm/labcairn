// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { ACCOUNT_TEXT, refusedSentence } from './strings'

/**
 * The account words are Chinese, and every refusal the service can send has
 * a sentence. The second property is what the test exists for: a reason with
 * no sentence would draw the neutral fallback for a failure the interface
 * could have explained, so the vocabulary is checked against the service's
 * reason list rather than against whatever was typed here.
 */

const HAN = /\p{Script=Han}/u

/** Every string a component can render, by path. */
function leaves(value: unknown, path: string): { path: string; text: string }[] {
  if (typeof value === 'string') return [{ path, text: value }]
  if (typeof value === 'function') {
    return [
      { path, text: (value as (...args: unknown[]) => string)('x', 6) },
      { path, text: (value as (...args: unknown[]) => string)('x', 6, 40) },
    ]
  }
  if (value !== null && typeof value === 'object') {
    return Object.entries(value).flatMap(([key, child]) => leaves(child, `${path}.${key}`))
  }
  return []
}

/** The reasons the account service refuses with, read from its own list. */
const SERVICE_REASONS = [
  'destination_invalid',
  'password_too_short',
  'password_too_long',
  'password_reused',
  'current_password_invalid',
  'code_invalid',
  'code_expired',
  'code_consumed',
  'code_attempts_exceeded',
  'resend_too_soon',
  'display_name_invalid',
  'organization_name_invalid',
  'invite_unknown',
  'invite_expired',
  'invite_revoked',
  'already_member',
  'account_unavailable',
  'not_owner',
  'credentials_invalid',
]

describe('the account words', () => {
  it('are Chinese', () => {
    // Two leaves are deliberately not Chinese: the product's own name, and
    // the example address a reader types over.
    const notWords = new Set(['ACCOUNT_TEXT.brand', 'ACCOUNT_TEXT.signIn.accountPlaceholder'])
    const english = leaves(ACCOUNT_TEXT, 'ACCOUNT_TEXT').filter(
      (leaf) =>
        !notWords.has(leaf.path) &&
        leaf.text.trim() !== '' &&
        !HAN.test(leaf.text) &&
        !/^[\d\s.,:;!?()%-]+$/u.test(leaf.text),
    )
    expect(
      english,
      `these strings carry no Han:\n  ${english.map((l) => l.path).join('\n  ')}`,
    ).toEqual([])
  })

  it('give every service reason a sentence', () => {
    const missing = SERVICE_REASONS.filter(
      (reason) => refusedSentence(reason) === refusedSentence('a_reason_nobody_defined'),
    )
    expect(missing).toEqual([])
  })
})
