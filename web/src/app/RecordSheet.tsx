/**
 * The record sheet: the task's record, opened beside the work.
 *
 * **Beside the work, under the top bar.** The sheet slides in from the right
 * and stops at the top bar's lower edge, so the six phases stay readable
 * while the record is open — a reader who came to check what happened to a
 * task can still see where it stands (ui-spec §3.3).
 *
 * **It is a sheet and not a page.** It holds the reused panels, whose own
 * reads and writes are untouched; what is new here is where they are
 * mounted. The sheet is not modal: the screen underneath stays usable, and
 * Escape or the close button puts it away.
 */

import type { JSX, ReactNode } from 'react'

import { TEXT } from './strings'
import { useEscape } from './useEscape'

/** What the sheet is given. */
export interface RecordSheetProps {
  /** Put the sheet away. */
  readonly onClose: () => void
  /** The record itself. */
  readonly children: ReactNode
}

/** The record sheet, drawn over the work area. */
export function RecordSheet({ onClose, children }: RecordSheetProps): JSX.Element {
  useEscape(true, onClose)
  return (
    <aside className="sheet" role="dialog" aria-label={TEXT.sheet.title}>
      <header className="sheet__head">
        <h2 className="sheet__title">{TEXT.sheet.title}</h2>
        <button type="button" className="button" autoFocus onClick={onClose}>
          {TEXT.sheet.close}
        </button>
      </header>
      <div className="sheet__body">{children}</div>
    </aside>
  )
}
