// @vitest-environment node
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { packageRoot } from '../test/sourceFiles'

/**
 * The narrow-window rules, read from the stylesheets.
 *
 * jsdom computes no layout, so the properties that keep the home, the review
 * desk, the top bar and the account screen inside 1440/960/768/700/390 are
 * checked where they are declared.
 */

const root = packageRoot

function sheet(name: string): string {
  return readFileSync(resolve(root, 'src', 'styles', name), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')
}

function closingBrace(source: string, openBrace: number): number {
  let depth = 0
  for (let index = openBrace; index < source.length; index += 1) {
    if (source[index] === '{') depth += 1
    else if (source[index] === '}') {
      depth -= 1
      if (depth === 0) return index
    }
  }
  throw new Error('unclosed CSS block')
}

function mediaBody(source: string, query: RegExp): string {
  let index = 0
  for (;;) {
    const at = source.indexOf('@media', index)
    if (at === -1) break
    const open = source.indexOf('{', at)
    if (open === -1) break
    const close = closingBrace(source, open)
    if (query.test(source.slice(at, open))) {
      return source.slice(open + 1, close)
    }
    index = close + 1
  }
  throw new Error(`no media query matching ${String(query)}`)
}

function rule(source: string, selector: string): string {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const match = new RegExp(`(?:^|\\n)\\s*${escaped}\\s*\\{([^}]*)\\}`).exec(source)
  if (match === null) throw new Error(`no rule for ${selector}`)
  return match[1] ?? ''
}

describe('the home rail and home narrow layout', () => {
  const home = sheet('views/home.css')

  it('scrolls the rail list independently and keeps its foot outside the scroller', () => {
    const rail = rule(home, '.home-rail')
    expect(rail).toMatch(/min-height:\s*0/)
    expect(rail).toMatch(/overflow:\s*hidden/)
    const scroll = rule(home, '.home-rail__scroll')
    expect(scroll).toMatch(/overflow-y:\s*auto/)
    expect(scroll).toMatch(/flex:\s*1/)
    expect(scroll).toMatch(/scrollbar-width:\s*thin/)
    expect(scroll).toMatch(/scrollbar-color:/)
    const foot = rule(home, '.home-rail__foot')
    expect(foot).toMatch(/flex:\s*none/)
    expect(foot).not.toMatch(/margin-top:\s*auto/)
  })

  it('uses one card column and a drawer on the narrow home', () => {
    const medium = mediaBody(home, /max-width\s*:\s*70rem/)
    expect(rule(medium, '.home-projects')).toMatch(/repeat\(2,\s*minmax\(0,\s*1fr\)\)/)
    const narrow = mediaBody(home, /max-width\s*:\s*45rem/)
    expect(rule(narrow, '.home')).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)/)
    expect(rule(narrow, '.home-projects')).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)/)
    expect(rule(narrow, '.home-projects__filter')).toMatch(/width:\s*100%/)
    const drawer = rule(narrow, '.home--drawer .home__side')
    expect(drawer).toMatch(/display:\s*none/)
    expect(drawer).toMatch(/position:\s*absolute/)
    expect(rule(narrow, '.home--drawer.home--rail-open .home__side')).toMatch(/display:\s*flex/)
    expect(rule(narrow, '.home-top__menu')).toMatch(/display:\s*inline-flex/)
    expect(rule(home, '.home-top__menu')).toMatch(/display:\s*none/)
  })

  it('wraps the composer controls inside the narrow home instead of overflowing', () => {
    const skills = sheet('views/skills.css')
    const narrow = mediaBody(skills, /max-width\s*:\s*45rem/)
    const row = rule(narrow, '.skills-composer__row')
    expect(row).toMatch(/flex-wrap:\s*wrap/)
    expect(row).toMatch(/justify-content:\s*flex-end/)
    expect(rule(narrow, '.skills-composer__style')).toMatch(/min-width:\s*0/)
    expect(rule(narrow, '.skills-composer__style .skills-chip')).toMatch(/max-width:\s*100%/)
    expect(rule(skills, '.skills-composer__row')).not.toMatch(/flex-wrap:\s*wrap/)
  })

  it('keeps the home account strip and scrim styled', () => {
    const top = rule(home, '.home-top')
    expect(top).toMatch(/justify-content:\s*space-between/)
    expect(top).toMatch(/height:\s*var\(--labcairn-topbar-height\)/)
    expect(rule(home, '.home__scrim')).toMatch(/display:\s*none/)
    expect(rule(home, '.home--rail-open .home__scrim')).toMatch(/display:\s*block/)
  })
})

describe('the review desk narrow layout', () => {
  const desk = sheet('views/review-desk.css')

  it('wraps the filters and keeps their labels whole', () => {
    expect(rule(desk, '.review-desk__list-head')).toMatch(/flex-wrap:\s*wrap/)
    expect(rule(desk, '.review-desk__filters')).toMatch(/flex-wrap:\s*wrap/)
    const filter = rule(desk, '.review-desk__filter')
    expect(filter).toMatch(/white-space:\s*nowrap/)
    expect(filter).toMatch(/flex:\s*none/)
  })

  it('folds the decision card into a right-hand drawer below 73.75rem', () => {
    const narrow = mediaBody(desk, /max-width\s*:\s*73\.75rem/)
    expect(rule(narrow, '.review-desk__split')).toMatch(
      /grid-template-columns:\s*minmax\(0,\s*1fr\)/,
    )
    expect(rule(narrow, '.review-desk__split > .review-desk__decision')).toMatch(/display:\s*none/)
    expect(rule(narrow, '.review-desk__focus-toggle,\n  .review-desk__reading-bar')).toMatch(
      /display:\s*none/,
    )
    expect(rule(desk, '.review-desk__drawer-layer')).toMatch(/position:\s*absolute/)
    expect(rule(desk, '.review-desk__drawer-layer')).toMatch(/inset:\s*0/)
    expect(rule(desk, '.review-desk__drawer-panel')).toMatch(/width:\s*min\(94%,\s*32\.5rem\)/)
    expect(rule(desk, '.review-desk__drawer-backdrop')).toMatch(/position:\s*absolute/)
  })

  it('keeps the timeline and assertion tray inside 53.75rem without fixed column tracks', () => {
    const narrow = mediaBody(desk, /max-width\s*:\s*53\.75rem/)
    expect(rule(narrow, '.review-desk')).toMatch(/padding:\s*var\(--labcairn-space-3\)/)
    expect(rule(narrow, '.review-desk__topline-summary')).toMatch(/display:\s*none/)
    expect(rule(narrow, '.review-desk__opinion')).toMatch(/min-width:\s*4\.25rem/)
    expect(rule(narrow, '.review-desk__assertion-link')).toMatch(/flex-wrap:\s*wrap/)
    expect(rule(narrow, '.review-desk__assertion-claim')).toMatch(/flex:\s*1 1 100%/)
    expect(rule(desk, '.review-desk__opinions')).toMatch(/overflow-x:\s*auto/)
    expect(rule(desk, '.review-desk__split')).toMatch(
      /grid-template-columns:\s*minmax\(0,\s*1fr\)\s+22\.25rem/,
    )
  })
})

describe('the top bar and switcher narrow rules', () => {
  const frame = sheet('views/frame.css')

  it('gives the switcher a fixed panel and a visible scrollbar', () => {
    const panel = rule(frame, '.switcher__panel')
    expect(panel).toMatch(/display:\s*flex/)
    expect(panel).toMatch(/max-height:/)
    expect(panel).toMatch(/width:\s*min\(22rem/)
    const list = rule(frame, '.switcher__list')
    expect(list).toMatch(/overflow-y:\s*auto/)
    expect(list).toMatch(/scrollbar-width:\s*thin/)
    expect(list).toMatch(/scrollbar-color:/)
    expect(list).not.toMatch(/position:\s*absolute/)
    expect(frame).toContain('.switcher__list::-webkit-scrollbar')
    expect(rule(frame, '.switcher__pinned')).toMatch(/flex:\s*none/)
    expect(rule(frame, '.switcher__command')).toMatch(/flex:\s*none/)
  })

  it('hides bar labels and the phase rail only on the narrowest windows', () => {
    const narrow = mediaBody(frame, /max-width\s*:\s*45rem/)
    expect(rule(narrow, '.top-bar__label')).toMatch(/display:\s*none/)
    expect(rule(narrow, '.top-bar')).toMatch(/padding:\s*0 var\(--labcairn-space-4\)/)
    expect(rule(narrow, '.switcher__panel')).toMatch(/width:\s*min\(20rem/)
    const smallest = mediaBody(frame, /max-width\s*:\s*30rem/)
    expect(rule(smallest, '.phase-rail')).toMatch(/display:\s*none/)
  })
})

describe('the account surfaces narrow rules', () => {
  const accounts = sheet('views/accounts.css')

  it('fits the sheets, facts, session actions and invite form inside 45rem', () => {
    const narrow = mediaBody(accounts, /max-width\s*:\s*45rem/)
    expect(rule(narrow, '.auth-sheet,\n  .auth-footnote')).toMatch(/width:\s*min\(400px,\s*100%\)/)
    expect(rule(narrow, '.account-screen .facts')).toMatch(
      /grid-template-columns:\s*minmax\(0,\s*1fr\)/,
    )
    expect(rule(narrow, '.invites__form')).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)/)
    expect(rule(accounts, '.account-screen .session-row__actions')).toMatch(/flex-wrap:\s*wrap/)
  })
})
