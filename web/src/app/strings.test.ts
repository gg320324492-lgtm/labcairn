// @vitest-environment node
import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import { PANELS, PANELS_EN, PHASE_NAMES, PHASE_STATES, TEXT } from './strings'
import { WORKBENCH_PHASES } from '../views/stageFeedback'

/**
 * The interface's words: Chinese, and the vocabulary the design names.
 *
 * **The first property is that a reader is not shown English.** The
 * interface is Chinese-primary (ui-spec §8): the frame and the four
 * screens in `TEXT`, and the reused panels in `PANELS`, which step 8 of
 * the order of work brought into the table. The claim this file holds is
 * over the modules that carry the words, and it is held by reading every
 * string a module can produce rather than by trusting each call site.
 *
 * **The second is that the second layer is English.** `PANELS_EN` is the
 * layer a reader asks for with 英文对照, and it carries no Han: the two
 * tables are the same words in two languages, and neither is a mixture.
 *
 * **The third is the vocabulary.** The six phases have three lists in the
 * plans and one in the code; the rail shows the code's six, in Chinese, in
 * the order a round runs (ui-spec §7.2).
 *
 * **The fourth is what the interface does not say.** No string a reader can
 * see says where the service runs, where a session token is kept or what
 * leaves the machine; the words are listed below.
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
    // Every parameter gets the same sample, so a template that joins two
    // values is read with two values rather than with a hole in one of
    // them — which would read as an English word the table does not carry.
    const sample = (value as (...arguments_: number[]) => unknown)(
      ...Array.from({ length: value.length }, () => 2),
    )
    return leaves(sample, `${path}()`)
  }
  if (typeof value === 'object' && value !== null) {
    return Object.entries(value).flatMap(([key, entry]) => leaves(entry, `${path}.${key}`))
  }
  return []
}

/**
 * The ASCII words the Chinese table may carry beside its Han.
 *
 * **These are the service's own names for things, not English.** ui-spec §8
 * says identifiers, hashes, version ids and route names are shown as they
 * are, and a hash is labelled by its algorithm — so `sha256 <hash>` is the
 * label the Chinese panel draws too. A dash between two values is a dash.
 * Anything else with ASCII letters and no Han is a sentence in English, and
 * the test below calls it out by name.
 */
const SERVICE_WORDS = new Set(['sha256'])

/** Whether a string reads as English: ASCII words, and no Han among them. */
function readsAsEnglish(text: string): boolean {
  if (HAN.test(text)) {
    return false
  }
  return (text.match(/[A-Za-z][A-Za-z0-9]*/g) ?? []).some((word) => !SERVICE_WORDS.has(word))
}

/**
 * The words the interface no longer says.
 *
 * The owner decided on 2026-12-10 that the product will be reachable over a
 * network, so a sentence that says where the service runs, where a session
 * token is kept or what leaves the machine is a sentence the interface has
 * to take back. Each word here is one those sentences were made of, and
 * none is left in a string a reader can see. What is left is the name of
 * the stand-in source, 本机占位, which is a mode's name rather than a
 * description (`docs/acceptance/interface-locality-copy-2026-12-10.md`).
 */
const LOCALITY_WORDS = /本地|会话令牌|密钥|内存|不外发|远程|脱敏|\blocal\b/i

describe('the interface words', () => {
  it('are Chinese, every one of them', () => {
    const found = [...leaves(TEXT, 'TEXT'), ...leaves(PHASE_STATES, 'PHASE_STATES')]

    expect(found.length).toBeGreaterThan(0)
    const english = found.filter((leaf) => !HAN.test(leaf.text)).map((leaf) => leaf.path)
    expect(english, 'these strings a reader sees carry no Han character').toEqual([])
  })

  it('are Chinese in the panels’ table too, every one of them', () => {
    const found = leaves(PANELS, 'PANELS')

    expect(found.length).toBeGreaterThan(0)
    const english = found.filter((leaf) => readsAsEnglish(leaf.text)).map((leaf) => leaf.path)
    expect(english, 'these strings a reader sees carry no Han character').toEqual([])
  })

  it('carry no Han in the English second layer', () => {
    const found = leaves(PANELS_EN, 'PANELS_EN')

    expect(found.length).toBeGreaterThan(0)
    const chinese = found.filter((leaf) => HAN.test(leaf.text)).map((leaf) => leaf.path)
    expect(chinese, 'these strings the second layer shows carry a Han character').toEqual([])
  })

  it('say nothing about where the service runs or what leaves the machine', () => {
    const found = [
      ...leaves(TEXT, 'TEXT'),
      ...leaves(PANELS, 'PANELS'),
      ...leaves(PANELS_EN, 'PANELS_EN'),
    ]

    const said = found.filter((leaf) => LOCALITY_WORDS.test(leaf.text)).map((leaf) => leaf.path)
    expect(
      said,
      'these strings tell the reader where the service runs or what stays on the machine',
    ).toEqual([])
  })

  it('name the product in the page title without saying where it runs', () => {
    const page = readFileSync(new URL('../../index.html', import.meta.url), 'utf8')
    const title = page.match(/<title>([^<]*)<\/title>/)?.[1] ?? ''

    expect(title).toMatch(/^LabCairn/)
    expect(title).not.toMatch(/本地/)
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
