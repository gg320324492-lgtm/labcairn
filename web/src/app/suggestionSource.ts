/**
 * The suggestion source: which answerer the suggestion loop asks.
 *
 * **Why this is a store and not the desk's own state.** The choice belongs
 * to the frame, not to one screen: the desk offers it as two radio buttons
 * and the settings popover offers it as a setting, and the two have to be
 * one choice. A second copy of the state in the popover would be a second
 * answer to the same question — the reader could set one and see the other.
 * So the choice lives here, the desk reads and writes it where it read its
 * own `useState` before, and the popover reads and writes the same one.
 *
 * **What it is not.** It is not persisted, because it never was: the desk
 * has always started in the stand-in's mode, the mode that spends nothing
 * and sends nothing out of the machine, and a reader who wants the
 * external model asks for it each time the page opens. And it is not an
 * authorisation: choosing the external model here selects the mode, and the
 * run still asks for, and spends, an approval per opinion.
 */

import { useSyncExternalStore } from 'react'

/**
 * Which answerer the suggestion loop asks, in the service's own words:
 * `substitute` is the local stand-in and `real` is the authorised model.
 */
export type SuggestionSource = 'substitute' | 'real'

/** The mode the desk starts in, and the one a reader who chose nothing gets. */
export const DEFAULT_SUGGESTION_SOURCE: SuggestionSource = 'substitute'

let source: SuggestionSource = DEFAULT_SUGGESTION_SOURCE
const listeners = new Set<() => void>()

/** The choice as it stands. */
export function readSuggestionSource(): SuggestionSource {
  return source
}

/** Hear about every change to the choice. */
export function subscribeSuggestionSource(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** Choose the source. Setting what is already chosen changes nothing. */
export function setSuggestionSource(next: SuggestionSource): void {
  if (next === source) {
    return
  }
  source = next
  for (const listener of [...listeners]) {
    listener()
  }
}

/**
 * Put the choice back to the default.
 *
 * The choice is held for the life of the page, which in a test file spans
 * every test in it; a test that leaves the external model selected would
 * otherwise hand that choice to the next one.
 */
export function resetSuggestionSource(): void {
  setSuggestionSource(DEFAULT_SUGGESTION_SOURCE)
}

/**
 * The source that can actually be run: the chosen one, or the stand-in
 * where this workspace authorises no external model.
 *
 * **Why the rule is here and not in either caller.** The desk and the
 * settings popover both draw the choice, and a workspace that authorises
 * no model has one source either of them can offer. A choice made while an
 * authorised manuscript was open follows the reader to an unauthorised one;
 * this is what keeps that from putting the desk in a mode it cannot run.
 */
export function runnableSuggestionSource(
  source: SuggestionSource,
  externalModelAvailable: boolean,
): SuggestionSource {
  return source === 'real' && externalModelAvailable ? 'real' : 'substitute'
}

/**
 * The suggestion source, shaped like the `useState` pair the desk held.
 *
 * `setSource` is stable, so a control can hand it straight to an event.
 */
export function useSuggestionSource(): [SuggestionSource, (next: SuggestionSource) => void] {
  const current = useSyncExternalStore(
    subscribeSuggestionSource,
    readSuggestionSource,
    readSuggestionSource,
  )
  return [current, setSuggestionSource]
}
