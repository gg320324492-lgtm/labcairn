import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { MOTION_ATTRIBUTE } from './motionState'
import { EXIT_DURATION_MS, useOverlayPresence } from './useExit'

/**
 * The overlay's exit, and the reduced-motion collapse.
 *
 * **The property.** With motion on, an overlay that closes stays mounted
 * for the exit's duration and is marked as leaving; with motion reduced it
 * is gone on the same render. The second half is what a reader who asked
 * for less motion is promised — not a faster exit, no exit — and it is the
 * half the style layer cannot express on its own, because the delay lives
 * in JavaScript.
 */

beforeEach(() => {
  vi.useFakeTimers()
  document.documentElement.removeAttribute(MOTION_ATTRIBUTE)
})

afterEach(() => {
  vi.useRealTimers()
  document.documentElement.removeAttribute(MOTION_ATTRIBUTE)
})

describe('an overlay keeps itself mounted for its exit', () => {
  it('is shown, then leaving, then gone', () => {
    const { result, rerender } = renderHook(({ open }) => useOverlayPresence(open), {
      initialProps: { open: true },
    })
    expect(result.current).toEqual({ shown: true, leaving: false })

    rerender({ open: false })
    expect(result.current).toEqual({ shown: true, leaving: true })

    act(() => {
      vi.advanceTimersByTime(EXIT_DURATION_MS)
    })
    expect(result.current).toEqual({ shown: false, leaving: false })
  })

  it('draws nothing at all when it was never opened', () => {
    const { result } = renderHook(() => useOverlayPresence(false))
    expect(result.current).toEqual({ shown: false, leaving: false })
  })

  it('re-opening during the exit cancels the removal', () => {
    const { result, rerender } = renderHook(({ open }) => useOverlayPresence(open), {
      initialProps: { open: true },
    })
    rerender({ open: false })
    expect(result.current.leaving).toBe(true)

    rerender({ open: true })
    expect(result.current).toEqual({ shown: true, leaving: false })

    act(() => {
      vi.advanceTimersByTime(EXIT_DURATION_MS)
    })
    expect(result.current).toEqual({ shown: true, leaving: false })
  })

  it('removes the overlay on the same render when motion is reduced', () => {
    // The application's own reduced arm: the attribute the page writes.
    document.documentElement.setAttribute(MOTION_ATTRIBUTE, 'reduced')
    const { result, rerender } = renderHook(({ open }) => useOverlayPresence(open), {
      initialProps: { open: true },
    })
    rerender({ open: false })
    expect(result.current).toEqual({ shown: false, leaving: false })
  })
})
