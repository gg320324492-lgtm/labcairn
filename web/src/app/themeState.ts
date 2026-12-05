/**
 * The theme state: what the reader has chosen about the page's colour
 * scheme, and what the page is therefore showing.
 *
 * **What this is.** A display preference of this page, the same kind of
 * thing the motion preference is (`motionState.ts`): it names no task, no
 * account and no capability, and it asks the service for nothing. It is
 * held in the browser's storage for the reason the motion preference is —
 * it is not a secret, it grants nothing, and "dark" stays true of this
 * browser for as long as the browser holds it — and the session token
 * stays where it is, in a module variable and in no store at all.
 *
 * **Only a choice the reader actually made is written.** An empty storage
 * means "no choice made", which is read as "follow the system": a page that
 * stored "follow the system" at load would freeze the answer at the moment
 * of that visit, and a reader who later changed their system's setting
 * would be held to the old one.
 *
 * **What "the system" means, and the order the two answers are read in.**
 * The shell publishes the system theme on the document root as
 * `data-shell-theme` (`shell/src/preload.cjs`, on the `shell:theme`
 * channel), and the page has not read it until now (ui-spec §7.5). The
 * shell's answer is read first, because it is the desktop's own word for
 * what the system is showing; the `prefers-color-scheme` media query is the
 * fallback for a page running outside the shell, where nobody writes the
 * attribute. The two are combined by "the shell's answer if there is one,
 * the media query's otherwise", and the result is written as `data-theme`
 * on the document root, which is the one attribute the stylesheet answers.
 *
 * **The attribute is the page's own, and it is always written.** Unlike
 * `data-motion`, which is written with the effective state and which the
 * stylesheet also reaches through its own media query, `data-theme` is
 * what the stylesheet reads for both schemes: a reader who chose the light
 * scheme on a machine that prefers dark gets the light tokens, and the media
 * query does not get to answer over that choice.
 *
 * **The page follows the system while it is open.** A reader who changes
 * the system's scheme, or whose shell publishes a new answer, expects the
 * page to follow without being reopened; so the state is one store that
 * listens for both, and every component that draws the choice reads that
 * one store rather than keeping a copy.
 */

import { useSyncExternalStore } from 'react'

/** What a reader has chosen about the page's colour scheme. */
export type ThemeChoice = 'system' | 'light' | 'dark'

/** The colour scheme the page shows. */
export type Theme = 'light' | 'dark'

/** The media query the system's own preference is read through. */
export const DARK_SCHEME_QUERY = '(prefers-color-scheme: dark)'

/** The attribute the page's own answer is written to. */
export const THEME_ATTRIBUTE = 'data-theme'

/** The attribute the shell publishes the system theme on. */
export const SHELL_THEME_ATTRIBUTE = 'data-shell-theme'

/** Where a reader's own choice is remembered. */
export const THEME_STORAGE_KEY = 'labcairn.theme'

/** What the store holds at one moment. */
export interface ThemeSnapshot {
  /** The reader's choice, or `null` when they have made none. */
  readonly choice: ThemeChoice | null
  /** What the shell published, or `null` when no shell has. */
  readonly shell: Theme | null
  /** What the media query answers. */
  readonly system: Theme
  /** The scheme the page is showing, all three of the above combined. */
  readonly theme: Theme
  /** Whether a choice written from this page is remembered. */
  readonly remembered: boolean
}

/**
 * The browser's storage, when the browser has one and hands it over.
 *
 * A locked-down profile and a private window with storage disabled both
 * refuse; that is a browser the preference cannot be remembered in, not a
 * page that has failed.
 */
function browserStorage(): Storage | null {
  try {
    return typeof window === 'undefined' ? null : window.localStorage
  } catch {
    return null
  }
}

/**
 * The choice the reader has made, or `null` when they have made none.
 *
 * `null` and `'system'` behave the same way — the page follows the system
 * — but they are not the same fact, and the difference is worth keeping:
 * `null` is the absence of a choice.
 */
export function readThemeChoice(storage?: Storage | null): ThemeChoice | null {
  const store = storage === undefined ? browserStorage() : storage
  if (store === null) {
    return null
  }
  let raw: string | null
  try {
    raw = store.getItem(THEME_STORAGE_KEY)
  } catch {
    return null
  }
  return raw === 'light' || raw === 'dark' || raw === 'system' ? raw : null
}

/**
 * Remember the choice, and say whether the browser let the page.
 *
 * A browser that refuses is told so rather than left to discover it at the
 * next reload; the choice still takes effect for as long as the page is
 * open, because the store below holds it either way.
 */
export function writeThemeChoice(choice: ThemeChoice, storage?: Storage | null): boolean {
  const store = storage === undefined ? browserStorage() : storage
  if (store === null) {
    return false
  }
  try {
    store.setItem(THEME_STORAGE_KEY, choice)
    return true
  } catch {
    return false
  }
}

/**
 * The theme the shell published, or `null` when there is none.
 *
 * An attribute the shell did not write, or one holding a word that is
 * neither scheme, is no answer: the page falls back to the media query
 * rather than treating an unknown word as light.
 */
export function shellTheme(root?: Element | null): Theme | null {
  const element =
    root === undefined ? (typeof document === 'undefined' ? null : document.documentElement) : root
  const published = element?.getAttribute(SHELL_THEME_ATTRIBUTE)
  return published === 'dark' || published === 'light' ? published : null
}

/** The theme the media query answers, or `light` where there is no query. */
export function systemTheme(query?: MediaQueryList | null): Theme {
  const list =
    query === undefined
      ? typeof window === 'undefined' || typeof window.matchMedia !== 'function'
        ? null
        : window.matchMedia(DARK_SCHEME_QUERY)
      : query
  return list?.matches === true ? 'dark' : 'light'
}

/**
 * The scheme the page shows: the reader's own choice when they made one
 * that names a scheme, the shell's answer when they followed the system
 * and the shell has one, and the media query's answer otherwise.
 */
export function effectiveTheme(
  choice: ThemeChoice | null,
  shell: Theme | null,
  system: Theme,
): Theme {
  if (choice === 'light' || choice === 'dark') {
    return choice
  }
  return shell ?? system
}

/** Write the page's scheme where the stylesheet reads it. */
export function applyTheme(theme: Theme, root?: Element | null): void {
  const element =
    root === undefined ? (typeof document === 'undefined' ? null : document.documentElement) : root
  element?.setAttribute(THEME_ATTRIBUTE, theme)
}

let choice: ThemeChoice | null = null
let shell: Theme | null = null
let system: Theme = 'light'
let remembered = true
let started = false
let snapshot: ThemeSnapshot = { choice, shell, system, theme: 'light', remembered }
const listeners = new Set<() => void>()
let stopWatching: (() => void) | null = null

function publish(): void {
  snapshot = { choice, shell, system, theme: effectiveTheme(choice, shell, system), remembered }
  applyTheme(snapshot.theme)
  for (const listener of [...listeners]) {
    listener()
  }
}

/**
 * Read the three answers afresh and apply them.
 *
 * The page can be told something new without the page asking: the shell
 * writes its attribute when the system theme changes, and the media query
 * changes under the page's feet. Both are heard here.
 */
function refresh(): void {
  shell = shellTheme()
  system = systemTheme()
  publish()
}

/**
 * Start following the system, and apply what is stored. Safe to call more
 * than once: the listeners are added once and the second call is a no-op.
 */
export function startThemeSync(): void {
  if (started) {
    return
  }
  started = true
  choice = readThemeChoice()
  refresh()
  const list =
    typeof window !== 'undefined' && typeof window.matchMedia === 'function'
      ? window.matchMedia(DARK_SCHEME_QUERY)
      : null
  const onChange = (): void => {
    refresh()
  }
  list?.addEventListener('change', onChange)
  const root = typeof document === 'undefined' ? null : document.documentElement
  const observer = typeof MutationObserver === 'undefined' ? null : new MutationObserver(refresh)
  if (observer !== null && root !== null) {
    observer.observe(root, { attributes: true, attributeFilter: [SHELL_THEME_ATTRIBUTE] })
  }
  stopWatching = (): void => {
    list?.removeEventListener('change', onChange)
    observer?.disconnect()
    started = false
    stopWatching = null
  }
}

/**
 * Stop following the system, and forget what was read.
 *
 * The page keeps the scheme it is showing — the attribute stays where it
 * was written — and a page that starts again reads the stored choice and
 * the system's answer afresh rather than inheriting the old ones.
 */
export function stopThemeSync(): void {
  stopWatching?.()
  choice = null
  remembered = true
}

/** The state as it stands. Reading it starts the sync, so a first paint is never undecided. */
export function readThemeState(): ThemeSnapshot {
  startThemeSync()
  return snapshot
}

/** Hear about every change to the state. */
export function subscribeTheme(listener: () => void): () => void {
  startThemeSync()
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/**
 * Choose, remember, and apply — in that order, so a browser that refuses
 * to remember still shows what the reader asked for.
 */
export function setThemeChoice(next: ThemeChoice): void {
  startThemeSync()
  choice = next
  remembered = writeThemeChoice(next)
  publish()
}

/**
 * The theme state, for a component that draws the choice.
 *
 * `setChoice` is stable, so a control can hand it straight to an event.
 */
export function useThemeState(): {
  readonly state: ThemeSnapshot
  readonly setChoice: (next: ThemeChoice) => void
} {
  const state = useSyncExternalStore(subscribeTheme, readThemeState, readThemeState)
  return { state, setChoice: setThemeChoice }
}
