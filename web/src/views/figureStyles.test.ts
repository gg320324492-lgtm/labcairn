// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The figure action bar stays reachable while the form scrolls.
 *
 * **The defect this holds against.** At a 908px-tall viewport the figure form
 * is taller than the record sheet's scrolling body, so the consent and draw
 * buttons sat below the fold. The action bar is sticky at the bottom of that
 * scrolling body so a reader can repair the recipe or fill the form without
 * losing the buttons.
 */

const figure = readFileSync(resolve(packageRoot, 'src', 'styles', 'views', 'figure.css'), 'utf8')
const frame = readFileSync(resolve(packageRoot, 'src', 'styles', 'views', 'frame.css'), 'utf8')
const withoutComments = figure.replace(/\/\*[\s\S]*?\*\//g, '')

function rule(source: string, selector: string): string {
  const start = source.indexOf(selector)
  if (start === -1) throw new Error(`stylesheet has no ${selector} rule`)
  const open = source.indexOf('{', start)
  const close = source.indexOf('}', open)
  if (open === -1 || close === -1) throw new Error(`the ${selector} rule is not closed`)
  return source.slice(open + 1, close)
}

describe('the figure action bar style', () => {
  it('sticks the actions to the bottom of the scrolling sheet body', () => {
    const actions = rule(withoutComments, '.figure-actions')
    expect(actions).toMatch(/position:\s*sticky/)
    expect(actions).toMatch(/bottom:\s*0/)
    const body = rule(frame, '.sheet__body')
    expect(body).toMatch(/overflow-y:\s*auto/)
    expect(body).toMatch(/flex:\s*1/)
    expect(body).toMatch(/min-height:\s*0/)
  })

  it('keeps the recipe repair block scrollable inside the panel', () => {
    const template = rule(withoutComments, '.figure-recipe__template')
    expect(template).toMatch(/overflow:\s*auto/)
    expect(template).toMatch(/max-height:/)
  })
})
