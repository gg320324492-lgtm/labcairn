import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { FakeApi } from '../test/fakeApi'
import { packageRoot } from '../test/sourceFiles'
import { TEXT } from './strings'

/**
 * The home's own frame.
 *
 * **`#/` is the home workbench, and the home draws its own frame.** The
 * 2026-12-10 specification's §2 frame note is the target: the revision
 * frame's top bar and six-phase rail belong to a round, and a project
 * chooser is not in one. The home landed inside the revision frame on
 * 2026-12-13 and was moved to its own frame the next day; this file is the
 * witness of that move (ui-spec §4.5).
 *
 * **Each case says what would make it red**, and the pairs are what make
 * the file worth running: the home has no top bar, and the revision screens
 * still have one — a change that took the bar away from everyone would pass
 * the first case and fail the second.
 */

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

/** The home's heading, which is drawn only by the home body. */
function homeHeading(): HTMLElement {
  return screen.getByRole('heading', { name: TEXT.home.projectsTitle })
}

describe('the home frame', () => {
  it('opens on the home, and draws no top bar and no phase rail', async () => {
    // The empty hash is the first launch. Red when `#/` falls back to the
    // manuscript list, or when the home is drawn under the revision frame's
    // top bar: the record button and the phase rail are the bar's, and a
    // project chooser is not in a round.
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: TEXT.topBar.record })).toBeNull()
    expect(screen.queryByRole('navigation', { name: TEXT.rail.label })).toBeNull()
    // The home's own way in is still drawn: the frame changed, not the screen.
    expect(screen.getByRole('button', { name: TEXT.home.learning })).toBeInTheDocument()
  })

  it('opens the settings from its own sidebar, since it has no top bar', async () => {
    // Red when the settings are reachable only from the top bar's button:
    // the home draws none, and its settings would be unreachable there.
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })

    fireEvent.click(screen.getByRole('button', { name: TEXT.home.settings }))
    expect(await screen.findByRole('dialog', { name: TEXT.settings.title })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: TEXT.settings.close }))
    await waitFor(() => {
      expect(screen.queryByRole('dialog', { name: TEXT.settings.title })).toBeNull()
    })
  })

  it('keeps the revision frame for the screens a project is entered into', async () => {
    // Red when the bar is dropped for every screen rather than the home's:
    // the review desk is in a round, and its bar names the manuscript, the
    // six phases and the record.
    window.history.replaceState(null, '', '#/review')
    render(<App />)

    expect(await screen.findByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.topBar.record })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: TEXT.rail.label })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: TEXT.home.projectsTitle })).toBeNull()
  })

  it('moves the frame when a card is entered, and brings it back on the way home', async () => {
    // Red when the frame is decided once and held in state rather than read
    // from the address: entering a project would keep the home's frame over
    // the review desk, or the way back would keep the revision bar over the
    // home.
    render(<App />)
    await screen.findByRole('heading', { name: TEXT.home.projectsTitle })

    const heading = await screen.findByRole('heading', {
      name: 'A second paper the mentor marked up',
    })
    const card = heading.closest('article')
    if (card === null) throw new Error('no project card to enter')

    fireEvent.click(within(card).getByRole('button', { name: TEXT.home.enterProject }))
    expect(await screen.findByRole('region', { name: TEXT.review.label })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.topBar.record })).toBeInTheDocument()

    window.history.replaceState(null, '', '#/')
    await waitFor(() => {
      expect(homeHeading()).toBeInTheDocument()
    })
    expect(screen.queryByRole('button', { name: TEXT.topBar.record })).toBeNull()
  })

  it.each(['#/review', '#/apply', '#/import', '#/manuscripts'])(
    'offers a way home from %s in one step',
    async (hash) => {
      // Red when the revision frame has no way back to the home: a reader
      // who entered #/review from a project card was stuck there.
      window.history.replaceState(null, '', hash)
      render(<App />)

      const home = await screen.findByRole('button', { name: TEXT.topBar.home })
      fireEvent.click(home)

      await waitFor(() => expect(window.location.hash).toBe('#/'))
      expect(
        await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
      ).toBeInTheDocument()
    },
  )

  it('keeps the open workspace when the way home is taken', async () => {
    // Red when the home link drops the workspace the revision screen was
    // bound to: the home would reopen on the organization's first one.
    window.history.replaceState(null, '', '#/review?workspace=ws-1')
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: TEXT.topBar.home }))
    await waitFor(() => expect(window.location.hash).toBe('#/?workspace=ws-1'))
  })
})

describe('the home rail fills its frame', () => {
  it('is told the height of the area, so its foot sits at the foot of the window', () => {
    // The 2026-12-14 page walk found 设置 floating mid-column: the home laid
    // itself out with `height: 100%`, and the screen wrapper it hangs from
    // had no height, so the percentage resolved against the content. jsdom
    // computes no layout, so this reads the rule that was missing rather
    // than a box. Red when `.workbench__screen` stops declaring a height —
    // the revision screens are laid out in percentages too, and would end
    // where their content does for the same reason.
    const css = readFileSync(
      resolve(packageRoot, 'src', 'styles', 'views', 'workbench.css'),
      'utf8',
    ).replace(/\/\*[\s\S]*?\*\//g, '')
    const rule = /\.workbench__screen\s*\{([^}]*)\}/.exec(css)
    expect(rule).not.toBeNull()
    expect(rule?.[1]).toMatch(/height:\s*100%/)
    expect(rule?.[1]).toMatch(/min-height:\s*0/)
  })
})
