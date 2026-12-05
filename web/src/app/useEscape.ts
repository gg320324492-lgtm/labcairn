/**
 * Close on Escape.
 *
 * The three things that open over the work — the switcher's list, the
 * record sheet and the settings popover — are dismissed the same way, and
 * the key is heard on the document rather than on the overlay, so it works
 * wherever the reader's focus happens to be.
 */

import { useEffect } from 'react'

/**
 * Call `onEscape` when Escape is pressed while `open`.
 *
 * The listener is added when the overlay opens and taken away when it
 * closes, so a closed overlay holds no listener at all.
 */
export function useEscape(open: boolean, onEscape: () => void): void {
  useEffect(() => {
    if (!open) {
      return
    }
    const onKeyDown = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') {
        onEscape()
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open, onEscape])
}
