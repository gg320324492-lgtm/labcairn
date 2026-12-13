/**
 * The screens, and the address each one answers to.
 *
 * **One screen at a time.** The frame draws the top bar and exactly one
 * screen: the import screen, the manuscript list, the review desk or the
 * apply screen. The screen is named by the page's hash, so a reload, a
 * bookmark and the
 * window's own back button all land on the screen the reader was on — and
 * a hash is an address that works from a file as well as from a server,
 * which is where the shell opens the built page.
 *
 * **And one workspace at a time.** The four screens above are the revision
 * workspace. The multi-source learning line (ui-spec §7.6) is a workspace
 * of its own, entered from the manuscript list: its five views have their
 * own addresses under `#/learning`, so a reload, a bookmark and the back
 * button land on the view the reader was on there too. The revision frame's
 * top bar, phase rail and overlays are not drawn while it is open.
 *
 * **The home is a workspace of its own as well, and it is the first
 * launch's.** `#/` is the home workbench (ui-spec §4.5), and the revision
 * frame's top bar and six-phase rail belong to a round — a project chooser
 * is not in one — so the home draws its own sidebar and work area instead.
 * That is the 2026-12-10 specification's §2 frame note; the home landed
 * inside the revision frame on 2026-12-13 and was moved to its own frame on
 * 2026-12-14. A hash the page does not know is still a stale bookmark, and
 * it still lands on the manuscript list.
 *
 * **No dependency, and no history of its own.** The product ships two
 * runtime packages, React and React DOM, and the router is the tree's own
 * twenty lines rather than a third. The store is the browser's: the hash is
 * read again on every change rather than copied into state, so there is one
 * source of truth about where the reader is.
 */

import { useSyncExternalStore } from 'react'

import type { WorkbenchPhase } from '../views/stageFeedback'

/**
 * The screens the page routes between: the home, the four a revision round
 * runs on in the order it runs, and then the multi-source workspace.
 */
export const SCREENS = ['home', 'import', 'manuscripts', 'review', 'apply', 'learning'] as const

/** One of the screens the page draws. */
export type Screen = (typeof SCREENS)[number]

/** The address each screen answers to. */
export const SCREEN_HASHES: Readonly<Record<Screen, string>> = {
  home: '#/',
  import: '#/import',
  manuscripts: '#/manuscripts',
  review: '#/review',
  apply: '#/apply',
  learning: '#/learning',
}

/** The prefix every multi-source view's address begins with. */
const LEARNING_PREFIX = `${SCREEN_HASHES.learning}/`

/**
 * The views the multi-source workspace draws, in the order its navigation
 * lists them. The first one is what the workspace opens on.
 */
export const LEARNING_VIEWS = ['trajectory', 'search', 'guidance', 'issues', 'proposals'] as const

/** One of the views the multi-source workspace draws. */
export type LearningView = (typeof LEARNING_VIEWS)[number]

/** The address each multi-source view answers to. */
export const LEARNING_HASHES: Readonly<Record<LearningView, string>> = {
  trajectory: `${LEARNING_PREFIX}trajectory`,
  search: `${LEARNING_PREFIX}search`,
  guidance: `${LEARNING_PREFIX}guidance`,
  issues: `${LEARNING_PREFIX}issues`,
  proposals: `${LEARNING_PREFIX}proposals`,
}

/**
 * The screen a hash names, or the home when it names none.
 *
 * **A view's address names the workspace it is drawn in.** `#/learning` and
 * every address under it are the multi-source workspace. **An empty hash is
 * the first launch**, and it is the home: the page opens on the home
 * workbench. Anything else the page does not know is a stale bookmark, and
 * lands on the manuscript list as it always did.
 */
export function screenFromHash(hash: string): Screen {
  const named = SCREENS.find((screen) => SCREEN_HASHES[screen] === hash)
  if (named !== undefined) {
    return named
  }
  if (hash.startsWith(LEARNING_PREFIX)) {
    return 'learning'
  }
  return hash === '' ? 'home' : 'manuscripts'
}

/**
 * The multi-source view a hash names, or the first one when it names none.
 *
 * **An address inside the workspace that names no view is still inside the
 * workspace.** `#/learning` and `#/learning/nonsense` open the first view
 * rather than falling out to the manuscript list: a reader who asked for the
 * workspace gets the workspace.
 */
export function learningViewFromHash(hash: string): LearningView {
  return LEARNING_VIEWS.find((view) => LEARNING_HASHES[view] === hash) ?? 'trajectory'
}

/**
 * The screen whose work a phase is visible on.
 *
 * **导入 opens the import screen** (ui-spec §3.1), which step 5 of the order
 * of work (§11) has now built. Until it existed the phase opened the
 * manuscript list — the screen a manuscript is brought in from — because a
 * button that led nowhere would have been a broken promise.
 */
export function phaseScreen(phase: WorkbenchPhase): Screen {
  switch (phase) {
    case 'import':
      return 'import'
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

/** Go to a view of the multi-source workspace. The hash is the record. */
export function navigateLearning(view: LearningView): void {
  window.location.hash = LEARNING_HASHES[view]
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

/** What the hash says about the multi-source view now. */
function learningSnapshot(): LearningView {
  return learningViewFromHash(window.location.hash)
}

/** The multi-source view the page's hash names, read again on every change. */
export function useLearningView(): LearningView {
  return useSyncExternalStore(subscribe, learningSnapshot, learningSnapshot)
}
