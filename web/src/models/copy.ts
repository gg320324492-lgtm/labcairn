/**
 * The model picker's way into the interface's one word table.
 *
 * **Why the words are not in this folder.** The tree keeps every sentence a
 * reader is shown in `app/strings.ts`, where the Chinese-primary rule and
 * the Han accounting can see all of them at once.
 */

/** Every sentence the model pickers say. */
export const MODEL_TEXT = {
  get label(): string {
    return TEXT.models.label
  },
  get title(): string {
    return TEXT.models.title
  },
  get chipLabel(): string {
    return TEXT.models.chipLabel
  },
  get loading(): string {
    return TEXT.models.loading
  },
  get failed(): string {
    return TEXT.models.failed
  },
  get none(): string {
    return TEXT.models.none
  },
  get unavailable(): string {
    return TEXT.models.unavailable
  },
}

import { TEXT } from '../app/strings'
