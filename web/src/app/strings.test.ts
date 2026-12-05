// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { PHASE_NAMES, PHASE_STATES, TEXT } from './strings'
import { WORKBENCH_PHASES } from '../views/stageFeedback'

/**
 * The interface's words: Chinese, and the vocabulary the design names.
 *
 * **The first property is that a reader is not shown English.** The
 * interface is Chinese-primary (ui-spec §8), and the reused panels keep
 * their own English until the order of work reaches them — so the claim
 * this file holds is over the module that carries the new surfaces' words,
 * and it is held by reading every string the module can produce rather
 * than by trusting each call site.
 *
 * **The second is the vocabulary.** The six phases have three lists in the
 * plans and one in the code; the rail shows the code's six, in Chinese, in
 * the order a round runs (ui-spec §7.2).
 */

/** One string a reader sees, with the path that names it. */
interface Leaf {
  readonly path: string
  readonly text: string
}

/** A Han character, by Unicode script rather than by code-point range. */
const HAN = /\p{Script=Han}/u

/**
 * Every string the module carries: the literals, and what the functions
 * answer with for an argument a reader would supply.
 */
function leaves(value: unknown, path: string): Leaf[] {
  if (typeof value === 'string') {
    return [{ path, text: value }]
  }
  if (typeof value === 'function') {
    const sample = (value as (argument: number) => unknown)(2)
    return leaves(sample, `${path}()`)
  }
  if (typeof value === 'object' && value !== null) {
    return Object.entries(value).flatMap(([key, entry]) => leaves(entry, `${path}.${key}`))
  }
  return []
}

describe('the interface words', () => {
  it('are Chinese, every one of them', () => {
    const found = [...leaves(TEXT, 'TEXT'), ...leaves(PHASE_STATES, 'PHASE_STATES')]

    expect(found.length).toBeGreaterThan(0)
    const english = found.filter((leaf) => !HAN.test(leaf.text)).map((leaf) => leaf.path)
    expect(english, 'these strings a reader sees carry no Han character').toEqual([])
  })

  it('name the six phases in the order a round runs', () => {
    expect(WORKBENCH_PHASES.map((phase) => PHASE_NAMES[phase])).toEqual([
      '导入',
      '定位',
      '生成',
      '审阅',
      '应用',
      '交付',
    ])
  })

  it('say a phase stands in words, not by its colour', () => {
    expect(PHASE_STATES).toEqual({
      pending: '等待',
      active: '进行中',
      completed: '已完成',
      unknown: '未认定',
    })
  })
})
