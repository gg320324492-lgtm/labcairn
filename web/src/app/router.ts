/**
 * The screens, and the address each one answers to.
 *
 * **One screen at a time.** The frame draws the top bar and exactly one
 * screen: the manuscript list, the review desk or the apply screen. The
 * screen is named by the page's hash, so a reload, a bookmark and the
 * window's own back button all land on the screen the reader was on — and
 * a hash is an address that works from a file as well as from a server,
 * which is where the shell opens the built page.
 *
 * **No dependency, and no history of its own.** The product ships two
 * runtime packages, React and React DOM, and the router is the tree's own
 * twenty lines rather than a third. The store is the browser's: the hash is
 * read again on every change rather than copied into state, so there is one
 * source of truth about where the reader is.
 */

import { useSyncExternalStore } from 'react'

import type { WorkbenchPhase } from '../views/stageFeedback'

/** The screens the frame routes between, in the order a round runs. */
export const SCREENS = ['manuscripts', 'review', 'apply'] as const

/** One of the screens the frame draws. */
export type Screen = (typeof SCREENS)[number]

/** The address each screen answers to. */
export const SCREEN_HASHES: Readonly<Record<Screen, string>> = {
  manuscripts: '#/manuscripts',
  review: '#/review',
  apply: '#/apply',
}

/** The screen a hash names, or the first screen when it names none. */
export function screenFromHash(hash: string): Screen {
  return SCREENS.find((screen) => SCREEN_HASHES[screen] === hash) ?? 'manuscripts'
}

/**
 * The screen whose work a phase is visible on.
 *
 * **导入 opens the manuscript list until the import screen exists.** The
 * design's rail sends 导入 to the import screen (ui-spec §3.1); that screen
 * is a later step of the order of work (§11, step 5), and a button that
 * led nowhere would be a broken promise, so the phase opens the list — the
 * screen a manuscript is brought in from — until its own screen lands.
 */
export function phaseScreen(phase: WorkbenchPhase): Screen {
  switch (phase) {
    case 'import':
      return 'manuscripts'
    case 'locate':
    case 'suggest':
    case 'review':
      return 'review'
    case 'apply':
    case 'deliver':
      return 'apply'
  }
}

/** Go to a screen. The hash is the record; nothing else is kept. */
export function navigate(screen: Screen): void {
  window.location.hash = SCREEN_HASHES[screen]
}

/** Tell React when the hash changes. */
function subscribe(onChange: () => void): () => void {
  window.addEventListener('hashchange', onChange)
  return () => {
    window.removeEventListener('hashchange', onChange)
  }
}

/** What the hash says now. */
function snapshot(): Screen {
  return screenFromHash(window.location.hash)
}

/** The screen the page's hash names, read again on every change. */
export function useScreen(): Screen {
  return useSyncExternalStore(subscribe, snapshot, snapshot)
}
