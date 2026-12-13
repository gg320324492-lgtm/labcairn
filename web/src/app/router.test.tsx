import type { JSX } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import {
  LEARNING_HASHES,
  LEARNING_VIEWS,
  learningViewFromHash,
  navigate,
  navigateLearning,
  phaseScreen,
  SCREEN_HASHES,
  screenFromHash,
  useLearningView,
  useScreen,
} from './router'
import type { Screen } from './router'
import { WORKBENCH_PHASES } from '../views/stageFeedback'

/**
 * The router: which screen a hash names, and where a phase leads.
 *
 * **What is checked here is the mapping, not the drawing.** The frame's own
 * test draws the screens; this file watches the two things the frame cannot
 * afford to get wrong — that an address names exactly one screen, and that
 * a phase's button opens the screen its work is visible on.
 *
 * **And the multi-source workspace's addresses.** The five views are a
 * workspace of their own (ui-spec §7.6), so each has an address under
 * `#/learning`. What is checked is the same thing: that an address names
 * exactly one view, that every view's address is inside the workspace, and
 * that the fallback for an address the page does not know has not moved.
 */

/** The screen the hook reads, drawn as text. */
function ScreenProbe(): JSX.Element {
  const screen = useScreen()
  return <output data-testid="screen">{screen}</output>
}

/** The multi-source view the hook reads, drawn as text. */
function LearningProbe(): JSX.Element {
  const view = useLearningView()
  return <output data-testid="view">{view}</output>
}

afterEach(() => {
  // Take the hash off without a history entry, so one test's address is not
  // the next test's starting point.
  window.history.replaceState(null, '', '/')
})

describe('the address of a screen', () => {
  it('names that screen and no other', () => {
    for (const screen of Object.keys(SCREEN_HASHES) as Screen[]) {
      expect(screenFromHash(SCREEN_HASHES[screen])).toBe(screen)
    }
  })

  it('opens the home on a first launch', () => {
    // The page's first launch has no hash at all, and the home workbench is
    // what the application opens on (the 2026-12-10 specification, the
    // owner's first decision). Red when the fallback moves back to the
    // manuscript list: a reader who opens the product lands inside the
    // revision workspace they never entered.
    expect(screenFromHash('')).toBe('home')
    expect(screenFromHash('#/')).toBe('home')
  })

  it('falls back to the manuscript list for an address it does not know', () => {
    // An unknown hash is a stale bookmark or a screen that is not routed
    // yet, and it lands on the list, which is the screen a reader can act
    // from. Red when the unknown-hash fallback and the first-launch one are
    // made one branch again: a stale bookmark would then open the home.
    expect(screenFromHash('#/nonsense')).toBe('manuscripts')
    expect(screenFromHash('#/learning-nonsense')).toBe('manuscripts')
  })
})

describe('the address of a multi-source view', () => {
  it('names that view and no other', () => {
    // Red when two views answer to one address, or when an address names
    // the workspace but no view: the first makes the back button lie, the
    // second makes a bookmark open the wrong view.
    for (const view of LEARNING_VIEWS) {
      expect(learningViewFromHash(LEARNING_HASHES[view])).toBe(view)
    }
  })

  it('is an address the five views hold between them, one each', () => {
    // Red when a view is added to the workspace without an address, or two
    // views are given the same one.
    expect(new Set(Object.values(LEARNING_HASHES)).size).toBe(LEARNING_VIEWS.length)
    expect(Object.keys(LEARNING_HASHES).sort()).toEqual([...LEARNING_VIEWS].sort())
  })

  it('names the multi-source workspace to the screen', () => {
    // Red when `screenFromHash` matches only the bare `#/learning`: every
    // view's address would then fall out to the manuscript list, and a
    // bookmark to a view would open a different workspace.
    for (const view of LEARNING_VIEWS) {
      expect(screenFromHash(LEARNING_HASHES[view])).toBe('learning')
    }
    expect(screenFromHash(SCREEN_HASHES.learning)).toBe('learning')
  })

  it('opens the first view for an address inside the workspace that names none', () => {
    // Red when an unknown address under the workspace falls out to the
    // manuscript list, or when the first view stops being the first.
    expect(learningViewFromHash(SCREEN_HASHES.learning)).toBe(LEARNING_VIEWS[0])
    expect(learningViewFromHash('#/learning/')).toBe(LEARNING_VIEWS[0])
    expect(learningViewFromHash('#/learning/nonsense')).toBe(LEARNING_VIEWS[0])
    expect(screenFromHash('#/learning/')).toBe('learning')
    expect(screenFromHash('#/learning/nonsense')).toBe('learning')
  })

  it('does not move the fallback for an address outside the workspace', () => {
    // The fallback is the manuscript list, whatever the workspace's own
    // addresses are. Red when a prefix match swallows an unknown address.
    // The empty hash is the home and is not this fallback (see "the address
    // of a screen").
    expect(screenFromHash('#/nonsense')).toBe('manuscripts')
    expect(screenFromHash('#/learningx')).toBe('manuscripts')
    expect(screenFromHash('#/learn')).toBe('manuscripts')
  })
})

describe('the multi-source view the page is on', () => {
  it('is read from the hash, and read again when the hash changes', async () => {
    // Red when the view is held in state rather than read from the
    // address: a reload would then open the first view whatever the
    // bookmark said.
    render(<LearningProbe />)
    expect(screen.getByTestId('view')).toHaveTextContent('trajectory')

    navigateLearning('issues')
    await waitFor(() => {
      expect(screen.getByTestId('view')).toHaveTextContent('issues')
    })

    navigateLearning('proposals')
    await waitFor(() => {
      expect(screen.getByTestId('view')).toHaveTextContent('proposals')
    })
  })

  it('is written into the hash when the page navigates to a view', () => {
    // Red when choosing a view changes something other than the address.
    for (const view of LEARNING_VIEWS) {
      navigateLearning(view)
      expect(window.location.hash).toBe(LEARNING_HASHES[view])
    }
  })
})

describe('the screen a phase opens', () => {
  it('is the one its work is visible on', () => {
    expect(phaseScreen('locate')).toBe('review')
    expect(phaseScreen('suggest')).toBe('review')
    expect(phaseScreen('review')).toBe('review')
    expect(phaseScreen('apply')).toBe('apply')
    expect(phaseScreen('deliver')).toBe('apply')
  })

  it('is the import screen for 导入, since that screen exists', () => {
    // The design sends 导入 to the import screen (ui-spec §3.1); step 5 of
    // the order of work built it.
    expect(phaseScreen('import')).toBe('import')
    expect(SCREEN_HASHES.import).toBe('#/import')
  })

  it('is defined for every phase the rail draws', () => {
    for (const phase of WORKBENCH_PHASES) {
      expect(Object.keys(SCREEN_HASHES)).toContain(phaseScreen(phase))
    }
  })
})

describe('the screen the page is on', () => {
  it('is read from the hash, and read again when the hash changes', async () => {
    render(<ScreenProbe />)
    expect(screen.getByTestId('screen')).toHaveTextContent('home')

    navigate('review')
    await waitFor(() => {
      expect(screen.getByTestId('screen')).toHaveTextContent('review')
    })

    navigate('apply')
    await waitFor(() => {
      expect(screen.getByTestId('screen')).toHaveTextContent('apply')
    })
  })

  it('is written into the hash when the page navigates', () => {
    navigate('apply')

    expect(window.location.hash).toBe('#/apply')
  })
})
