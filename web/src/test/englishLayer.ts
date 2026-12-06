import { afterEach, beforeEach } from 'vitest'

import { applyEnglishChoice } from '../app/englishState'

/**
 * Run a panel's own tests with the English layer on.
 *
 * **Why.** The panels' tests were written against the panels' English
 * sentences, and step 8 moved those sentences into `PANELS_EN` — the
 * optional second layer (ui-spec §3.3). Chinese is what a reader sees by
 * default, and `app/panelWords.test.tsx` is the witness of that: it draws
 * every panel in the default mode, turns the layer on without a reload, and
 * turns it back. This helper leaves the panels' tests as the witnesses of
 * behaviour they were, reading the layer the table calls English, so the
 * English table is held by the assertions that held the literals.
 *
 * **What it does.** Sets `data-english` to `on` before each test and back to
 * `off` after it, so one file's choice never leaks into the next. Call it
 * once at the top of a test file.
 */
export function englishLayerOn(): void {
  beforeEach(() => {
    applyEnglishChoice('on')
  })
  afterEach(() => {
    applyEnglishChoice('off')
  })
}
