import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from '../App'
import { forgetSessionToken } from '../api/session'
import { englishLayerOn } from '../test/englishLayer'
import { FakeApi } from '../test/fakeApi'
import { LEARNING_HASHES, LEARNING_VIEWS } from './router'
import type { LearningView } from './router'
import { PANELS_EN, TEXT } from './strings'

/**
 * The multi-source workspace, tested against a fake of the local API at
 * the network boundary and through the page that draws it.
 *
 * **What is checked here is the placement.** The five views have their own
 * tests, and this file does not repeat them: what it watches is that the
 * workspace exists, that the first screen is where a reader goes into it,
 * that each of the five views is reachable inside it and draws, and that
 * the revision frame is what it was — no top bar, no phase rail and no
 * overlays are drawn while the workspace is open, and going back finds
 * them. Each case says what would make it red.
 *
 * **The fake answers `fetch`**, so the client, the paths, the session
 * scheme, the router and the views are all the real ones. The views read
 * the service for themselves, so what each one draws is the fake's own
 * answer — a view the workspace could not supply a read for would draw its
 * own refusal rather than a fixture.
 */

let fake: FakeApi

englishLayerOn()

beforeEach(() => {
  fake = new FakeApi()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
  // The address is the browser's; one test's view is not the next test's.
  window.history.replaceState(null, '', '/')
})

/** The way in, as the home's rail draws it. */
function theWayIn(): HTMLElement {
  return screen.getByRole('button', { name: TEXT.home.learning })
}

/** Go into the workspace the way a reader does: from the first screen. */
async function enterFromTheFirstScreen(): Promise<void> {
  fireEvent.click(await screen.findByRole('button', { name: TEXT.home.learning }))
}

/** The workspace's own way between its views. */
function theViewNavigation(): HTMLElement {
  return screen.getByRole('navigation', { name: PANELS_EN.workspace.viewsLabel })
}

/**
 * The heading of the panel each view draws first, in the English layer the
 * tests read. Typed by the router's own view names, so a view added to the
 * workspace without a heading here is a compile error rather than a case
 * that silently does not run.
 */
const VIEW_HEADING: Readonly<Record<LearningView, string>> = {
  trajectory: PANELS_EN.trajectory.trajectoryTitle,
  search: PANELS_EN.multiSource.title,
  guidance: PANELS_EN.guidance.title,
  issues: PANELS_EN.issues.recordTitle,
  proposals: PANELS_EN.proposals.title,
}

describe('the way into the multi-source workspace', () => {
  it('is on the first screen', async () => {
    // Red when the manuscript list draws no way in: the workspace would
    // exist at an address nobody on the first screen can reach.
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    expect(theWayIn()).toBeInTheDocument()
  })

  it('draws the workspace when it is chosen', async () => {
    // Red when the control changes something other than the address — a
    // panel stacked on the list, say — or when the address changes and the
    // workspace is not what the page draws for it.
    render(<App />)
    await enterFromTheFirstScreen()

    expect(
      await screen.findByRole('heading', { name: PANELS_EN.workspace.title }),
    ).toBeInTheDocument()
    expect(window.location.hash).toBe('#/learning')
    expect(screen.queryByRole('heading', { name: TEXT.home.projectsTitle })).toBeNull()
  })

  it('is the only way in the first screen offers besides its own', async () => {
    // The home's own controls still do what they did: the way in is one
    // more control, not a replacement for the screen's. Red when the home
    // stops drawing its own heading or its rail because of it.
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: TEXT.rail.label })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: TEXT.topBar.record })).toBeInTheDocument()
  })
})

describe('the multi-source workspace', () => {
  it('leaves the revision frame behind: no top bar, no phase rail, no overlays', async () => {
    // Red when the page draws the revision frame's chrome around the
    // workspace: the six phases are a revision round's, and a reader who is
    // not in a round is not shown them. The overlays are named too, because
    // a sheet left open from the revision workspace would be drawn over
    // this one.
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: TEXT.topBar.record }))
    expect(screen.getByRole('dialog', { name: TEXT.sheet.title })).toBeInTheDocument()

    await enterFromTheFirstScreen()
    await screen.findByRole('heading', { name: PANELS_EN.workspace.title })

    expect(screen.queryByRole('navigation', { name: TEXT.rail.label })).toBeNull()
    expect(screen.queryByRole('button', { name: TEXT.topBar.record })).toBeNull()
    expect(screen.queryByRole('button', { name: TEXT.topBar.settings })).toBeNull()
    expect(screen.queryByRole('dialog', { name: TEXT.sheet.title })).toBeNull()
  })

  it('offers a way between its five views, and marks the one on screen', async () => {
    // Red when a view the router knows is not offered, or when nothing
    // says which of them is drawn: the workspace would then be a set of
    // addresses rather than a place a reader can move in.
    render(<App />)
    await enterFromTheFirstScreen()
    await screen.findByRole('heading', { name: PANELS_EN.workspace.title })

    const navigation = theViewNavigation()
    for (const view of LEARNING_VIEWS) {
      expect(
        within(navigation).getByRole('button', { name: PANELS_EN.workspace.views[view] }),
      ).toBeInTheDocument()
    }
    expect(
      within(navigation).getByRole('button', { name: PANELS_EN.workspace.views.trajectory }),
    ).toHaveAttribute('aria-current', 'page')
  })

  it.each(LEARNING_VIEWS)('draws %s when its name is chosen', async (view) => {
    // One case per view. Red when a view is reachable in the router but
    // not drawn here — the address names it, the navigation offers it, and
    // the workspace draws nothing or another one.
    render(<App />)
    await enterFromTheFirstScreen()
    await screen.findByRole('heading', { name: PANELS_EN.workspace.title })

    fireEvent.click(
      within(theViewNavigation()).getByRole('button', { name: PANELS_EN.workspace.views[view] }),
    )

    expect(await screen.findByRole('heading', { name: VIEW_HEADING[view] })).toBeInTheDocument()
    expect(window.location.hash).toBe(LEARNING_HASHES[view])
    for (const other of LEARNING_VIEWS) {
      if (other === view) {
        continue
      }
      expect(screen.queryByRole('heading', { name: VIEW_HEADING[other] })).toBeNull()
    }
  })

  it('opens the view a bookmark names, without the first screen being visited', async () => {
    // Red when the view on screen is held in state rather than read from
    // the address: a reload or a bookmark would open the first view.
    window.location.hash = LEARNING_HASHES.issues
    render(<App />)

    expect(await screen.findByRole('heading', { name: VIEW_HEADING.issues })).toBeInTheDocument()
    expect(
      within(theViewNavigation()).getByRole('button', { name: PANELS_EN.workspace.views.issues }),
    ).toHaveAttribute('aria-current', 'page')
  })

  it('goes back to the revision workspace, which is as it was', async () => {
    // Red when the way back leaves the workspace mounted, or when the
    // revision frame is not drawn again on the manuscript list: the reader
    // would be in the workspace with no way out, or out of it with no
    // frame.
    render(<App />)
    await enterFromTheFirstScreen()
    await screen.findByRole('heading', { name: PANELS_EN.workspace.title })

    fireEvent.click(screen.getByRole('button', { name: PANELS_EN.workspace.leave }))

    expect(
      await screen.findByRole('heading', { name: TEXT.home.projectsTitle }),
    ).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByRole('navigation', { name: TEXT.rail.label })).toBeInTheDocument()
    })
    expect(screen.getByRole('button', { name: TEXT.topBar.record })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: PANELS_EN.workspace.title })).toBeNull()
    expect(window.location.hash).toBe('#/manuscripts')
  })

  it('shows the English second layer in its own words', async () => {
    // The workspace's frame draws from the same two tables its views do,
    // so the switch a reader made for the panels moves the frame's words
    // with them. Red when the frame's strings are a third table that no
    // switch reads.
    render(<App />)
    await enterFromTheFirstScreen()

    expect(
      await screen.findByRole('heading', { name: PANELS_EN.workspace.title }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: PANELS_EN.workspace.leave })).toBeInTheDocument()
  })
})
