import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { afterEach, describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'
import { THEME_ATTRIBUTE } from './themeState'

/**
 * The stylesheet that answers the page's theme, read rather than rendered.
 *
 * **The property.** The page writes `data-theme` on the document root, and
 * the stylesheet has to answer it in both directions: a reader who chose
 * the dark scheme gets the dark tokens even on a machine that prefers
 * light, and a reader who chose the light scheme gets the light tokens even
 * on a machine that prefers dark. A stylesheet that only answered the media
 * query would show the first reader light and the second dark — and would
 * look exactly like a working theme switch on a machine whose system
 * preference happened to agree with the choice.
 *
 * **Why it reads the stylesheet rather than the screen.** jsdom does not
 * compute custom properties, so a rendered page cannot tell the two apart.
 * The two rules are stated in one file because a media query cannot be
 * lifted out of, and the witness that they stay the same is here.
 */

const tokens: string = readFileSync(resolve(packageRoot, 'src', 'styles', 'tokens.css'), 'utf8')
  .replace(/\/\*[\s\S]*?\*\//g, '')
  .trim()

/** The declarations of every rule whose selector is exactly `selector`, in order. */
function blocks(selector: string): string[] {
  const pattern = new RegExp(`${escape(selector)}\\s*\\{([^{}]*)\\}`, 'g')
  return [...tokens.matchAll(pattern)].map((match) =>
    (match[1] ?? '')
      .split('\n')
      .map((line) => line.trim())
      .filter((line) => line !== '')
      .join('\n'),
  )
}

/** A selector, with the characters a regular expression reads as itself. */
function escape(selector: string): string {
  return selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/** The declarations of the first rule whose selector is exactly `selector`. */
function declarations(selector: string): string {
  const found = blocks(selector)
  expect(found.length, `no rule for ${selector}`).toBeGreaterThan(0)
  return found[0] ?? ''
}

/** The selector of the one rule inside the dark media query. */
function mediaSelector(): string {
  const match = /@media \(prefers-color-scheme: dark\) \{\s*([^{}]+)\{/.exec(tokens)
  return (match?.[1] ?? '').trim()
}

afterEach(() => {
  document.documentElement.removeAttribute(THEME_ATTRIBUTE)
})

describe('the dark scheme', () => {
  it('is stated for the page’s own attribute', () => {
    expect(declarations(":root[data-theme='dark']")).toContain('--labcairn-canvas: #111113;')
  })

  it('is the same list of values under the media query, for a page that has not answered', () => {
    expect(mediaSelector()).toBe(':root:not([data-theme])')
    expect(declarations(':root:not([data-theme])')).toBe(declarations(":root[data-theme='dark']"))
  })

  it('answers a reader who chose dark, whatever the machine prefers', () => {
    document.documentElement.setAttribute(THEME_ATTRIBUTE, 'dark')
    expect(document.documentElement.matches(":root[data-theme='dark']")).toBe(true)
  })

  it('leaves a reader who chose light alone, even on a machine that prefers dark', () => {
    document.documentElement.setAttribute(THEME_ATTRIBUTE, 'light')
    expect(document.documentElement.matches(':root:not([data-theme])')).toBe(false)
    expect(document.documentElement.matches(":root[data-theme='dark']")).toBe(false)
  })

  it('stands on the system’s preference until the page has answered', () => {
    expect(document.documentElement.matches(':root:not([data-theme])')).toBe(true)
    expect(document.documentElement.matches(":root[data-theme='dark']")).toBe(false)
  })

  it('tells the browser’s own widgets which scheme the page is showing', () => {
    expect(blocks(":root[data-theme='light']")).toEqual(['color-scheme: light;'])
    expect(blocks(":root[data-theme='dark']")).toContain('color-scheme: dark;')
  })
})
