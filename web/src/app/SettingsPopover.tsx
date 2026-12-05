/**
 * The settings popover: the page's own settings, opened from the top bar.
 *
 * **It hangs from the button that opens it.** The popover opens from the
 * corner it hangs from and closes on Escape, on its close button or by
 * pressing the settings button again; it is not modal, so the work
 * underneath stays usable.
 *
 * **What it holds today is the motion preference, unchanged.** The control
 * is the tree's own component, reused where the reader looks for settings
 * rather than rewritten; the settings this design adds — the theme, the
 * English layer — are a later step of the order of work (ui-spec §11,
 * step 7).
 */

import type { JSX } from 'react'

import { MotionPreference } from './MotionPreference'
import { TEXT } from './strings'
import { useEscape } from './useEscape'

/** What the popover is given. */
export interface SettingsPopoverProps {
  /** Put the popover away. */
  readonly onClose: () => void
}

/** The settings popover, drawn under the top bar. */
export function SettingsPopover({ onClose }: SettingsPopoverProps): JSX.Element {
  useEscape(true, onClose)
  return (
    <div className="popover" role="dialog" aria-label={TEXT.settings.title}>
      <div className="popover__head">
        <h2 className="popover__title">{TEXT.settings.title}</h2>
        <button type="button" className="button" autoFocus onClick={onClose}>
          {TEXT.settings.close}
        </button>
      </div>
      <MotionPreference />
    </div>
  )
}
