/**
 * Which side of its chip a popover opens on, kept inside the viewport.
 *
 * **The chip is near the right edge of the composer row.** A popover that
 * always opened towards the right ran past the viewport at 1440px, cutting
 * the picker's rows and foot note. The hook measures the anchor and the
 * popover after it mounts, prefers the side that fits, and flips to the
 * other side when the preferred one would cross the viewport edge. The
 * stylesheet keeps the popover within the viewport width and scrollable
 * when the window is too short for its content.
 */

import { useLayoutEffect, useRef } from 'react'
import type { RefObject } from 'react'

/** The side the popover's inline edge is aligned to. */
export type PopoverPlacement = 'start' | 'end'

/** The gap kept between the popover and the viewport edge, in pixels. */
const VIEWPORT_MARGIN = 12

/** A popover's ref; the hook writes the side it should open on now. */
export function usePopoverPlacement(
  open: boolean,
  preferred: PopoverPlacement = 'end',
): RefObject<HTMLDivElement | null> {
  const ref = useRef<HTMLDivElement | null>(null)

  useLayoutEffect(() => {
    if (!open) return undefined
    const place = (): void => {
      const node = ref.current
      if (node === null || typeof window === 'undefined') return
      const anchor = node.parentElement
      if (anchor === null) return
      const viewport = window.innerWidth
      if (!Number.isFinite(viewport) || viewport <= 0) return
      const anchorRect = anchor.getBoundingClientRect()
      const popoverRect = node.getBoundingClientRect()
      const width = popoverRect.width > 0 ? popoverRect.width : 400
      const startLeft = anchorRect.left
      const endLeft = anchorRect.right - width
      const fitsStart =
        startLeft >= VIEWPORT_MARGIN && startLeft + width <= viewport - VIEWPORT_MARGIN
      const fitsEnd = endLeft >= VIEWPORT_MARGIN && endLeft + width <= viewport - VIEWPORT_MARGIN
      let next: PopoverPlacement = preferred
      if (preferred === 'end') {
        if (!fitsEnd && fitsStart) next = 'start'
        else if (!fitsEnd && !fitsStart) next = endLeft >= startLeft ? 'end' : 'start'
      } else if (!fitsStart && fitsEnd) {
        next = 'end'
      } else if (!fitsStart && !fitsEnd) {
        next = endLeft >= startLeft ? 'end' : 'start'
      }
      node.setAttribute('data-placement', next)
    }
    place()
    window.addEventListener('resize', place)
    return () => {
      window.removeEventListener('resize', place)
    }
  }, [open, preferred])

  return ref
}
