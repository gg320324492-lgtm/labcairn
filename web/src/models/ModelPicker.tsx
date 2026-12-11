/**
 * The model picker: one radio row per model the registry holds.
 *
 * **The list is the registry's own.** Every model the registry returns is
 * drawn, in the order it returned them, by the display name it gave — and
 * nothing else about a model is drawn. There is no field here that takes a
 * URL or a key: the rows are radios, and a radio takes a choice.
 *
 * **A model that is not available is drawn and cannot be chosen.** The row
 * says so rather than being left out, because a model the registry holds
 * and does not offer is a fact the reader can see; a list that quietly
 * dropped it would look like a registry with fewer models.
 *
 * **No available model is a state, not an empty list.** The rows are drawn
 * disabled and the hint says there is none to choose, so a reader is never
 * left looking at a blank popover.
 */

import { useId } from 'react'
import type { JSX } from 'react'

import { cx } from '../app/classNames'
import { MODEL_TEXT } from './copy'
import { useModels } from './ModelsContext'

interface ModelPickerProps {
  /** A model was chosen; the host puts its popover away. */
  readonly onChosen?: (() => void) | undefined
}

export function ModelPicker({ onChosen }: ModelPickerProps): JSX.Element {
  const { models, selected, choose } = useModels()
  const group = useId()

  if (models.kind === 'loading') {
    return <p className="skills-hint">{MODEL_TEXT.loading}</p>
  }
  if (models.kind === 'failed') {
    return <p className="skills-hint">{MODEL_TEXT.failed}</p>
  }

  const anyAvailable = models.models.some((model) => model.available)

  return (
    <div className="skills-picker" role="radiogroup" aria-label={MODEL_TEXT.title}>
      {anyAvailable ? null : <p className="skills-hint">{MODEL_TEXT.none}</p>}
      {models.models.map((model) => {
        const on = model.id === selected?.id
        return (
          <label
            key={model.id}
            className={cx(
              'skills-pick',
              on && 'skills-pick--on',
              !model.available && 'skills-pick--off',
            )}
          >
            <input
              type="radio"
              className="skills-pick__control skills-pick__control--radio"
              name={group}
              checked={on}
              disabled={!model.available}
              onChange={() => {
                // A model that is not available is not a choice, whatever
                // the event says: the control is disabled, and the handler
                // holds the same rule for an event that arrives anyway.
                if (!model.available) return
                choose(model.id)
                onChosen?.()
              }}
            />
            <span className="skills-pick__title">{model.display_name}</span>
            {model.available ? null : (
              <span className="skills-pick__fact">{MODEL_TEXT.unavailable}</span>
            )}
            {model.note === null ? null : <span className="skills-pick__fact">{model.note}</span>}
          </label>
        )
      })}
    </div>
  )
}
