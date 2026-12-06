/**
 * The English layer's state: whether the reader has asked for English
 * beside the Chinese.
 *
 * **What this is, today.** The choice the page remembers, the attribute it
 * writes, and the hook that reads that attribute back. Step 8 of the order
 * of work (ui-spec §11) wrote the words: `PANELS_EN` in `strings.ts` is the
 * second layer, `PANELS` the Chinese a reader sees by default, and
 * `usePanelWords()` below is what a panel asks for the table it should
 * draw. The layer is for the reused panels the record sheet mounts; the
 * four screens do not have one, and the popover's line says so.
 *
 * **It is a display preference, and it is held the way the others are.**
 * Not a secret, grants nothing, names no task; it lives in the browser's
 * storage so a reader who turned it on does not have to turn it on again
 * after a reload, and only a choice the reader actually made is written.
 */

import { useLayoutEffect, useState, useSyncExternalStore } from 'react'

import { PANELS, PANELS_EN } from './strings'
import type { PanelWords } from './strings'

/** What a reader has chosen about the English layer. */
export type EnglishChoice = 'off' | 'on'

/** The attribute the page's answer is written to. */
export const ENGLISH_ATTRIBUTE = 'data-english'

/** Where a reader's own choice is remembered. */
export const ENGLISH_STORAGE_KEY = 'labcairn.english'

function browserStorage(): Storage | null {
  try {
    return typeof window === 'undefined' ? null : window.localStorage
  } catch {
    return null
  }
}

/** The choice the reader has made, or `null` when they have made none. */
export function readEnglishChoice(storage?: Storage | null): EnglishChoice | null {
  const store = storage === undefined ? browserStorage() : storage
  if (store === null) {
    return null
  }
  let raw: string | null
  try {
    raw = store.getItem(ENGLISH_STORAGE_KEY)
  } catch {
    return null
  }
  return raw === 'on' || raw === 'off' ? raw : null
}

/** Remember the choice, and say whether the browser let the page. */
export function writeEnglishChoice(choice: EnglishChoice, storage?: Storage | null): boolean {
  const store = storage === undefined ? browserStorage() : storage
  if (store === null) {
    return false
  }
  try {
    store.setItem(ENGLISH_STORAGE_KEY, choice)
    return true
  } catch {
    return false
  }
}

/**
 * Write the page's answer where step 8 will read it.
 *
 * An absent choice is written as `off`: the attribute always says which of
 * the two the page is in, so whatever reads it never has to ask whether
 * "no attribute" and "off" are the same thing.
 */
export function applyEnglishChoice(choice: EnglishChoice, root?: Element | null): void {
  const element =
    root === undefined ? (typeof document === 'undefined' ? null : document.documentElement) : root
  element?.setAttribute(ENGLISH_ATTRIBUTE, choice)
}

/**
 * The English layer's choice, for the control that draws it.
 *
 * The attribute is set before the browser paints, so the page's state is
 * the decided one from the first frame.
 */
export function useEnglishChoice(): {
  readonly choice: EnglishChoice
  readonly setChoice: (next: EnglishChoice) => void
  readonly remembered: boolean
} {
  const [choice, setStored] = useState<EnglishChoice | null>(() => readEnglishChoice())
  const [remembered, setRemembered] = useState<boolean>(true)
  const shown = choice ?? 'off'

  useLayoutEffect(() => {
    applyEnglishChoice(shown)
  }, [shown])

  const setChoice = (next: EnglishChoice): void => {
    setStored(next)
    setRemembered(writeEnglishChoice(next))
  }
  return { choice: shown, setChoice, remembered }
}

/** Whether the attribute says the layer is on, read from the document root. */
function layerIsOn(): boolean {
  if (typeof document === 'undefined') {
    return false
  }
  return document.documentElement.getAttribute(ENGLISH_ATTRIBUTE) === 'on'
}

/** Call back whenever the attribute changes. */
function watchLayer(onChange: () => void): () => void {
  if (typeof document === 'undefined' || typeof MutationObserver === 'undefined') {
    return () => {}
  }
  const observer = new MutationObserver(onChange)
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: [ENGLISH_ATTRIBUTE],
  })
  return () => {
    observer.disconnect()
  }
}

/**
 * Whether the English layer is on, as the document root says.
 *
 * **The attribute is the switch, and this reads it rather than the
 * popover's state.** The popover is the only control that writes it, but it
 * is not mounted while it is closed, so a panel that asked the popover
 * would lose the answer the moment the reader put the popover away. Reading
 * the attribute also makes a change take effect where it is seen: the
 * observer fires, every mounted panel re-reads, and no reload is needed.
 * An absent attribute reads as off, which is what the frame's own
 * `applyEnglishChoice` never leaves it without.
 */
export function useEnglishLayer(): boolean {
  return useSyncExternalStore(watchLayer, layerIsOn, () => false)
}

/**
 * The table a panel draws its words from: English when the layer is on,
 * Chinese otherwise.
 *
 * **Chinese is what shows by default**, and the panels' own tests turn the
 * layer on so that the English sentences they were written against are the
 * ones drawn. What is quoted from the service is drawn from the answer, not
 * from either table, and so reads the same in both modes.
 */
export function usePanelWords(): PanelWords {
  return useEnglishLayer() ? PANELS_EN : PANELS
}
