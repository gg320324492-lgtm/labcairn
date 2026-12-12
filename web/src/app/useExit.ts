/**
 * Keeping an overlay mounted for its exit.
 *
 * **Why a hook and not a CSS-only answer.** An overlay in React is drawn by
 * a condition — `{open ? <Thing /> : null}` — and the moment `open` goes
 * false the node is gone: there is nothing left to animate out. The exit
 * motion the design asks for (an overlay goes back to the edge it came from)
 * therefore needs two facts the condition does not have: the overlay is
 * still mounted, and it is in its leaving state.
 *
 * **What the hook holds.** `shown` is what the markup should draw — true
 * while the request is open and for the exit's duration after it closes —
 * and `leaving` says the overlay is in that second state, so the markup can
 * put `data-leaving` on it. A reader whose motion is reduced does not wait
 * at all: the overlay unmounts on the same render the request closes,
 * because there is no motion to watch and a held node would be a delay with
 * nothing in it.
 *
 * **Why the transition happens during the render.** The request is a prop,
 * and a prop changing a state is the one case React asks to be handled
 * while rendering rather than in an effect ("adjusting state when a prop
 * changes"): the first paint after the close is already the leaving frame,
 * and a reader never sees the overlay blink through the open state.
 * Everything else — the timer that removes it — is external to React, and
 * that is what the effect is for.
 *
 * **Focus is untouched.** The sheet returns focus to the button that opened
 * it when it unmounts, and that is still when it unmounts; the hook changes
 * when that happens, not what happens. A reader who presses Escape still
 * gets their focus back, one exit later — or at once, when motion is
 * reduced.
 */

import { useEffect, useState } from 'react'

import { pageMotionReduced } from './motionState'

/** How long the exit takes, in milliseconds, with motion on. */
export const EXIT_DURATION_MS = 220

/** What the overlay is doing, in three states rather than two booleans. */
type Phase = 'hidden' | 'open' | 'leaving'

/** The overlay's place in the exit: shown, and whether the exit is playing. */
export interface OverlayPresence {
  /** Draw the overlay at all. */
  readonly shown: boolean
  /** The overlay is playing its exit and marks itself as leaving. */
  readonly leaving: boolean
}

/**
 * Follow a request to show an overlay, holding it mounted for the exit.
 *
 * @param open whether the overlay was asked for
 * @param animateExit whether the close gets an exit at all. The frame passes
 *   false when another overlay is opening in the same place: two panels
 *   stacked are the defect the frame's one-overlay rule exists to stop, and
 *   an exit playing underneath the newcomer would draw exactly that.
 * @returns what the markup draws
 */
export function useOverlayPresence(open: boolean, animateExit = true): OverlayPresence {
  const [phase, setPhase] = useState<Phase>(open ? 'open' : 'hidden')
  const [wasOpen, setWasOpen] = useState(open)

  // A prop changing a state is adjusted during the render, not in an
  // effect: the first paint after the close is already the leaving frame.
  if (open !== wasOpen) {
    setWasOpen(open)
    if (open) {
      setPhase('open')
    } else if (!animateExit || pageMotionReduced()) {
      setPhase('hidden')
    } else if (phase === 'open') {
      setPhase('leaving')
    }
  }

  useEffect(() => {
    if (phase !== 'leaving') {
      return
    }
    const timer = window.setTimeout(() => {
      setPhase('hidden')
    }, EXIT_DURATION_MS)
    return () => {
      window.clearTimeout(timer)
    }
  }, [phase])

  return { shown: phase !== 'hidden', leaving: phase === 'leaving' }
}
