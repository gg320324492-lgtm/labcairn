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
 * The screens the page routes between: the home, and the four a revision
 * round runs on in the order it runs.
 */
export const SCREENS = ['home', 'import', 'manuscripts', 'review', 'apply'] as const

/** One of the screens the page draws. */
export type Screen = (typeof SCREENS)[number]

/** The address each screen answers to. */
export const SCREEN_HASHES: Readonly<Record<Screen, string>> = {
  home: '#/',
  import: '#/import',
  manuscripts: '#/manuscripts',
  review: '#/review',
  apply: '#/apply',
}

/** The key the open workspace is carried under in an address. */
export const WORKSPACE_PARAM = 'workspace'

/**
 * The part of an address before any query.
 *
 * **A workspace is a property of the screen, not a screen of its own.** The
 * home carries the workspace it has open in the address (`#/?workspace=…`,
 * design §4.1), and the import screen carries it across the handoff so the
 * reader comes back to the same one. The route is the part before the `?`,
 * so every lookup of a screen or a view reads the route alone.
 */
function routeOf(hash: string): string {
  const at = hash.indexOf('?')
  return at < 0 ? hash : hash.slice(0, at)
}

/**
 * The workspace an address names, or `null` when it names none.
 *
 * **The id is read from the address, and resolved against the list.** An
 * organization's workspaces are the service's answer, so this function only
 * parses; the screens fall back to the organization's default when the id
 * names no listed workspace, which is how a stale bookmark lands where a
 * stale screen hash already lands.
 */
export function workspaceFromHash(hash: string): string | null {
  const at = hash.indexOf('?')
  if (at < 0) return null
  const named = new URLSearchParams(hash.slice(at + 1)).get(WORKSPACE_PARAM)
  return named === null || named === '' ? null : named
}

/** The address of a screen, under a workspace when one is named. */
export function screenHash(screen: Screen, workspaceId?: string | null): string {
  if (workspaceId === undefined || workspaceId === null) {
    return SCREEN_HASHES[screen]
  }
  const query = new URLSearchParams({ [WORKSPACE_PARAM]: workspaceId })
  return `${SCREEN_HASHES[screen]}?${query.toString()}`
}

/**
 * The screen a hash names, or the home when it names none.
 *
 * **An empty hash is the first launch**, and it is the home: the page opens
 * on the home workbench. Anything else the page does not know is a stale
 * bookmark, and lands on the manuscript list as it always did.
 */
export function screenFromHash(hash: string): Screen {
  const route = routeOf(hash)
  const named = SCREENS.find((screen) => SCREEN_HASHES[screen] === route)
  if (named !== undefined) {
    return named
  }
  return route === '' ? 'home' : 'manuscripts'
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
export function navigate(screen: Screen, workspaceId?: string | null): void {
  window.location.hash = screenHash(screen, workspaceId)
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

/** What the hash says about the open workspace now. */
function workspaceSnapshot(): string | null {
  return workspaceFromHash(window.location.hash)
}

/** The workspace the page's hash names, read again on every change. */
export function useWorkspace(): string | null {
  return useSyncExternalStore(subscribe, workspaceSnapshot, workspaceSnapshot)
}
