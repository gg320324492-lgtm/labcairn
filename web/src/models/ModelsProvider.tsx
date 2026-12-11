/**
 * Reads the model registry once, and holds the choice every picker shares.
 *
 * **One read for the frame.** The composer's chip and the settings popover
 * both list the registry's models, and the review desk's suggestion run
 * sends the chosen one. Reading the list in each of them would ask the
 * service the same question three times and could leave two surfaces
 * showing two answers; so the read happens here, once, and what a surface
 * draws is this answer.
 *
 * **What is held is an answer, and what is drawn is derived from it.** The
 * effect starts a read and sets what the read answered. The selected model
 * is computed when a surface is drawn, from that answer and from the
 * reader's own choice, and no effect writes the choice on its way through.
 */

import { useEffect, useMemo, useState } from 'react'
import type { JSX, ReactNode } from 'react'

import { MODELS_FAILED, MODELS_LOADING, readRegistryModels } from './contract'
import type { ModelsState } from './contract'
import { ModelsContext } from './ModelsContext'
import type { ModelsContextValue } from './ModelsContext'
import { selectedModel, useModelSelection } from './selection'

export function ModelsProvider({ children }: { readonly children: ReactNode }): JSX.Element {
  const [models, setModels] = useState<ModelsState>(MODELS_LOADING)
  const [chosenId, choose] = useModelSelection()

  useEffect(() => {
    let live = true
    readRegistryModels().then(
      (answer) => {
        if (live) setModels({ kind: 'ready', models: answer })
      },
      () => {
        if (live) setModels(MODELS_FAILED)
      },
    )
    return () => {
      live = false
    }
  }, [])

  const selected = useMemo(() => selectedModel(models, chosenId), [models, chosenId])
  const value = useMemo<ModelsContextValue>(
    () => ({ models, selected, choose }),
    [models, selected, choose],
  )

  return <ModelsContext.Provider value={value}>{children}</ModelsContext.Provider>
}
