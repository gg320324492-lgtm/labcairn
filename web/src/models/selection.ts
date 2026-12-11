/**
 * The chosen model: one choice for the whole frame.
 *
 * **Why this is a store and not one screen's state.** The composer's chip
 * and the settings popover both offer the choice, and the review desk's
 * suggestion run sends it. A second copy of the state in the popover would
 * be a second answer to the same question — the reader could set one and
 * see the other. So the choice lives here, the way the suggestion source
 * does, and every surface reads and writes the same one.
 *
 * **What is stored is the reader's own choice, and what is drawn is derived
 * from it.** The store holds the id the reader picked, or `null` when they
 * picked none. Which model that is right now is worked out from the
 * registry's answer: a choice the registry no longer offers as available
 * falls back to the first available model, and a registry with none
 * available selects none. So a model that goes away takes the selection
 * with it, rather than leaving a request naming something the service
 * cannot run.
 *
 * **It is not persisted.** The page starts with the registry's first
 * available model, the way the suggestion source starts in the stand-in's
 * mode, and a reader who wants another model asks for it each time.
 */

import { useSyncExternalStore } from 'react'

import type { ModelsState, RegistryModel } from './contract'

let selectedId: string | null = null
const listeners = new Set<() => void>()

/** The choice as it stands. */
export function readModelSelection(): string | null {
  return selectedId
}

/** Hear about every change to the choice. */
export function subscribeModelSelection(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** Choose a model by the id the registry gave it. */
export function setModelSelection(modelId: string | null): void {
  if (modelId === selectedId) {
    return
  }
  selectedId = modelId
  for (const listener of [...listeners]) {
    listener()
  }
}

/**
 * Put the choice back to "none chosen".
 *
 * The choice is held for the life of the page, which in a test file spans
 * every test in it; a test that leaves a model chosen would otherwise hand
 * that choice to the next one.
 */
export function resetModelSelection(): void {
  setModelSelection(null)
}

/** The choice, shaped like the `useState` pair a control would hold. */
export function useModelSelection(): [string | null, (next: string | null) => void] {
  const current = useSyncExternalStore(
    subscribeModelSelection,
    readModelSelection,
    readModelSelection,
  )
  return [current, setModelSelection]
}

/**
 * The model the requests carry.
 *
 * The chosen model when the registry still offers it as available, else the
 * first available model, else none. A registry that has not answered
 * selects none.
 */
export function selectedModel(models: ModelsState, chosenId: string | null): RegistryModel | null {
  if (models.kind !== 'ready') return null
  const available = models.models.filter((model) => model.available)
  return available.find((model) => model.id === chosenId) ?? available[0] ?? null
}
