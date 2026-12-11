/**
 * What every model picker reads, and the hook that reads it.
 *
 * **This file holds no component.** The provider that fills the context is
 * `ModelsProvider.tsx`; what is here is the shape the surfaces share and
 * the one hook, so that a surface imports the hook without importing the
 * provider.
 *
 * **A surface drawn outside the provider reads as "still reading".** The
 * review desk is drawn on its own in tests and the settings popover is
 * drawn on its own in its own, and neither may fail for want of a
 * provider: the default is the state before any answer, which selects no
 * model.
 */

import { createContext, useContext } from 'react'

import { MODELS_LOADING } from './contract'
import type { ModelsState, RegistryModel } from './contract'

/** What the pickers read. */
export interface ModelsContextValue {
  /** What the registry read answered. */
  readonly models: ModelsState
  /** The model the requests carry, or `null` when there is none to carry. */
  readonly selected: RegistryModel | null
  /** Choose a model by the id the registry gave it. */
  readonly choose: (modelId: string) => void
}

export const ModelsContext = createContext<ModelsContextValue>({
  models: MODELS_LOADING,
  selected: null,
  choose: () => undefined,
})

/** The registry's answer and the chosen model, as the pickers read them. */
export function useModels(): ModelsContextValue {
  return useContext(ModelsContext)
}
