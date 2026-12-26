// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The native select list's colours, read rather than rendered.
 *
 * **The property.** A select's popup is drawn by the browser, not laid out
 * by the page, so it does not inherit the page's surface the way the closed
 * control does. On Windows the list keeps a white background while the
 * option text inherits the dark theme's light ink, and the choices become
 * unreadable. Every select's options therefore name the product's surface
 * and ink explicitly, and the control carries the page's scheme.
 *
 * **Why it reads the stylesheet rather than the screen.** A headless browser
 * cannot screenshot a native popup, and jsdom does not compute custom
 * properties. The declarations are the contract; the stylesheet is where
 * they are written down.
 */

const root = packageRoot

/** A stylesheet's text, with comments removed. */
function sheet(path: string): string {
  return readFileSync(resolve(root, 'src', 'styles', path), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')
}

/** One rule's declarations, keyed by property. */
interface Rule {
  readonly selector: string
  readonly declarations: Map<string, string>
}

/** Every rule of a stylesheet, as the parser sees it. */
function rules(text: string): Rule[] {
  const found: Rule[] = []
  const pattern = /([^{}]*)\{([^{}]*)\}/g
  let match = pattern.exec(text)
  while (match !== null) {
    const selector = (match[1] ?? '').trim()
    const declarations = new Map<string, string>()
    for (const pair of (match[2] ?? '').split(';')) {
      const colon = pair.indexOf(':')
      if (colon === -1) continue
      const property = pair.slice(0, colon).trim()
      const value = pair.slice(colon + 1).trim()
      if (property !== '') declarations.set(property, value)
    }
    found.push({ selector, declarations })
    match = pattern.exec(text)
  }
  return found
}

/** The declarations of the rule whose selector list names `selector`. */
function declarationsOf(text: string, selector: string): Map<string, string> | undefined {
  const all = rules(text)
  const exact = all.find((rule) => rule.selector === selector)
  if (exact !== undefined) return exact.declarations
  return all.find((rule) =>
    rule.selector
      .split(',')
      .map((part) => part.trim())
      .includes(selector),
  )?.declarations
}

/** The stylesheets the product ships, by their path under `styles/`. */
function stylesheets(): Record<string, string> {
  return {
    'base.css': sheet('base.css'),
    'components.css': sheet('components.css'),
    'views/frame.css': sheet('views/frame.css'),
    'views/workbench.css': sheet('views/workbench.css'),
  }
}

/** The select controls whose closed surface is named by a view or component. */
const CONTROLS: readonly (readonly [string, string])[] = [
  ['views/frame.css', '.popover__choice'],
  ['views/workbench.css', '.motion__choice'],
  ['components.css', '.figure-form select'],
]

/** What is wrong with a set of stylesheets, if anything. */
function problems(files: Record<string, string>): string[] {
  const found: string[] = []
  const base = files['base.css'] ?? ''
  const select = declarationsOf(base, 'select')
  if (select?.get('color-scheme') !== 'inherit') {
    found.push('select does not inherit the page color-scheme')
  }
  const option = declarationsOf(base, 'select option')
  if (option?.get('background') !== 'var(--labcairn-surface)') {
    found.push('select option does not name the surface token as its background')
  }
  if (option?.get('color') !== 'var(--labcairn-fg)') {
    found.push('select option does not name the foreground token as its ink')
  }
  for (const [file, selector] of CONTROLS) {
    const declarations = declarationsOf(files[file] ?? '', selector)
    if (declarations?.get('background') !== 'var(--labcairn-surface)') {
      found.push(`${selector} does not name the surface token as its background`)
    }
    if (declarations?.get('color') !== 'var(--labcairn-fg)') {
      found.push(`${selector} does not name the foreground token as its ink`)
    }
  }
  return found
}

describe('the native select list', () => {
  it('names the product surface and ink for every option, in both themes', () => {
    expect(problems(stylesheets())).toEqual([])
  })

  it('catches a popup that keeps the browser default white', () => {
    const files = stylesheets()
    const broken = {
      ...files,
      'base.css': (files['base.css'] ?? '').replace(
        /(select option\s*\{[^}]*?)background: var\(--labcairn-surface\);/,
        '$1background: transparent;',
      ),
    }
    expect(problems(broken)).toContain(
      'select option does not name the surface token as its background',
    )
  })

  it('catches a closed select that goes back to transparent ink', () => {
    const files = stylesheets()
    const broken = {
      ...files,
      'views/frame.css': (files['views/frame.css'] ?? '').replace(
        /(\.popover__choice\s*\{[^}]*?)color: var\(--labcairn-fg\);/,
        '$1color: inherit;',
      ),
    }
    expect(problems(broken)).toContain(
      '.popover__choice does not name the foreground token as its ink',
    )
  })
})
