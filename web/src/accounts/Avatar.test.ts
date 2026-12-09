// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { monogram } from './Avatar'

/**
 * The monogram's rule, as the design states it: a name with Han characters
 * uses its last two Han characters; any other name uses the first letters of
 * its first and last words, and one word gives its first letter. A name that
 * yields nothing falls back to the account, and a name and an account that
 * both yield nothing give the pencil mark. The function is watched instead of
 * a rendered node because the rule is about the name, and a DOM test would
 * only restate it.
 */
describe('the monogram', () => {
  it('uses the last two Han characters', () => {
    expect(monogram('林可知')).toBe('可知')
    expect(monogram('林')).toBe('林')
    expect(monogram('Ada 林可知')).toBe('可知')
  })

  it('uses the first letters of the first and last words', () => {
    expect(monogram('Ada Lovelace')).toBe('AL')
    expect(monogram('grace brewster hopper')).toBe('GH')
  })

  it('uses the first letter of a single word, and a digit counts', () => {
    expect(monogram('Ada')).toBe('A')
    expect(monogram('13800138000')).toBe('1')
  })

  it('ignores leading and trailing space', () => {
    expect(monogram('  Ada Lovelace  ')).toBe('AL')
  })

  it('falls back to the account', () => {
    expect(monogram('   ', 'linxiao@example.com')).toBe('L')
    expect(monogram('   ', '13800138000')).toBe('1')
  })

  it('is empty when neither the name nor the account yields anything', () => {
    expect(monogram('   ')).toBe('')
    expect(monogram('   ', '   ')).toBe('')
  })
})
