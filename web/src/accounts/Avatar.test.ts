// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { monogram } from './Avatar'

/**
 * The monogram's rule, as the design states it: Han names use their last two
 * Han characters; other names use the first letters of the first and last
 * words. The function is watched instead of a rendered node because the rule
 * is about the name, and a DOM test would only restate it.
 */
describe('the monogram', () => {
  it('uses the last two Han characters', () => {
    expect(monogram('林可知')).toBe('可知')
    expect(monogram('林')).toBe('林')
  })

  it('uses the first letters of the first and last words', () => {
    expect(monogram('Ada Lovelace')).toBe('AL')
    expect(monogram('grace brewster hopper')).toBe('GH')
  })

  it('uses the first two letters of a single word', () => {
    expect(monogram('Ada')).toBe('AD')
  })

  it('ignores leading and trailing space', () => {
    expect(monogram('  Ada Lovelace  ')).toBe('AL')
  })

  it('falls back to a dash rather than drawing nothing', () => {
    expect(monogram('   ')).toBe('—')
  })
})
