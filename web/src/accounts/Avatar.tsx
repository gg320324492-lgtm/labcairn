/**
 * The account's monogram.
 *
 * The design's rule, in order: a display name with Han characters uses its
 * last two Han characters (one if there is only one); otherwise the first
 * letters of the first and last words, uppercased. There is no image of any
 * kind, and no upload: the shape is generated, so a name change changes it
 * in the same render as the name.
 */

import type { JSX } from 'react'

const HAN = /\p{Script=Han}/gu

/** The monogram for *displayName*, never empty. */
export function monogram(displayName: string): string {
  const name = displayName.trim()
  if (name === '') return '—'
  const han = [...name.matchAll(HAN)].map((match) => match[0])
  if (han.length > 0) return han.slice(-2).join('')
  const words = name.split(/\s+/).filter((word) => word !== '')
  if (words.length === 1) return [...(words[0] ?? '')].slice(0, 2).join('').toUpperCase()
  const first = [...(words[0] ?? '')][0] ?? ''
  const last = [...(words.at(-1) ?? '')][0] ?? ''
  return `${first}${last}`.toUpperCase()
}

interface AvatarProps {
  readonly displayName: string
  readonly size?: 'small' | 'large'
}

/** One monogram, at the chip's size or the account screen's. */
export function Avatar({ displayName, size = 'small' }: AvatarProps): JSX.Element {
  return (
    <span
      className={size === 'large' ? 'accounts-avatar accounts-avatar--large' : 'accounts-avatar'}
      aria-hidden="true"
    >
      {monogram(displayName)}
    </span>
  )
}
