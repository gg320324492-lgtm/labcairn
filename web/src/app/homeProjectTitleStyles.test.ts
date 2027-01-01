// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The home card title is never clipped at a wrap.
 *
 * **The defect this holds against.** A long PDF title wrapped over two lines
 * was cut by `-webkit-line-clamp: 2` and `overflow: hidden`, losing the
 * second half of the title. The card must let the title wrap over as many
 * lines as it needs and must not carry an ellipsis or clamp rule.
 */

const home = readFileSync(resolve(packageRoot, 'src', 'styles', 'views', 'home.css'), 'utf8')
const withoutComments = home.replace(/\/\*[\s\S]*?\*\//g, '')

function titleRule(): string {
  const start = withoutComments.indexOf('.home-project__title')
  if (start === -1) throw new Error('home.css has no .home-project__title rule')
  const open = withoutComments.indexOf('{', start)
  const close = withoutComments.indexOf('}', open)
  if (open === -1 || close === -1) throw new Error('the title rule is not closed')
  return withoutComments.slice(open + 1, close)
}

describe('the home card title style', () => {
  it('allows the title to wrap without a line clamp or ellipsis', () => {
    const rule = titleRule()
    expect(rule).not.toMatch(/-webkit-line-clamp/)
    expect(rule).not.toMatch(/-webkit-box-orient/)
    expect(rule).not.toMatch(/text-overflow\s*:\s*ellipsis/)
    expect(rule).not.toMatch(/overflow\s*:\s*hidden/)
    expect(rule).toMatch(/overflow-wrap\s*:\s*anywhere/)
  })

  it('styles the secondary content title beneath the project name', () => {
    expect(withoutComments).toMatch(/\.home-project__subtitle\s*\{/)
  })
})
