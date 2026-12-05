/**
 * The English layer's state: whether the reader has asked for English
 * beside the Chinese.
 *
 * **What this is, today.** A choice the page remembers and an attribute it
 * writes, and nothing else: the words the second layer would show are not
 * written yet. The order of work reaches them at step 8 (ui-spec §11), and
 * until then the popover says so in its own line rather than letting a
 * switch imply a layer the screens do not carry. What is kept here is the
 * state step 8 reads: the stored choice, and `data-english` on the
 * document root, which is where a stylesheet or a component will look.
 *
 * **It is a display preference, and it is held the way the others are.**
 * Not a secret, grants nothing, names no task; it lives in the browser's
 * storage so a reader who turned it on does not have to turn it on again
 * after a reload, and only a choice the reader actually made is written.
 */

import { useLayoutEffect, useState } from 'react'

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
