import type { JSX } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { navigate, phaseScreen, SCREEN_HASHES, screenFromHash, useScreen } from './router'
import type { Screen } from './router'
import { WORKBENCH_PHASES } from '../views/stageFeedback'

/**
 * The router: which screen a hash names, and where a phase leads.
 *
 * **What is checked here is the mapping, not the drawing.** The frame's own
 * test draws the screens; this file watches the two things the frame cannot
 * afford to get wrong — that an address names exactly one screen, and that
 * a phase's button opens the screen its work is visible on.
 */

/** The screen the hook reads, drawn as text. */
function ScreenProbe(): JSX.Element {
  const screen = useScreen()
  return <output data-testid="screen">{screen}</output>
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
