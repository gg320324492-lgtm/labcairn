/**
 * The account's monogram.
 *
 * The design's rule, in order: a display name with Han characters uses its
 * last two Han characters (one if there is only one); otherwise the first
 * letters of the first and last words, upper-cased, and one word gives its
 * first letter. If the display name yields nothing, the account is tried
 * with the same rule; if that yields nothing either, the avatar is the
 * pencil mark. There is no image of any kind and no upload: the shape is
 * generated, so a name change changes it in the same render as the name.
 *
 * It is drawn as text in a circle -- the second fill as ground, the second
 * line as edge, the second ink for the letters, never the accent -- and it
 * is hidden from assistive technology, because the name beside it is the
 * accessible name.
 */

import type { JSX } from 'react'

const HAN = /\p{Script=Han}/gu
const LETTER = /[A-Za-z0-9]/

/** The monogram one string yields, or the empty string. */
function pick(value: string): string {
  const text = value.trim()
  const han = [...text.matchAll(HAN)].map((match) => match[0])
  if (han.length > 0) return han.slice(-2).join('')
  const words = text.split(/\s+/).filter((word) => word !== '')
  if (words.length >= 2) {
    const first = [...(words[0] ?? '')][0] ?? ''
    const last = [...(words[words.length - 1] ?? '')][0] ?? ''
    return `${first}${last}`.toUpperCase()
  }
  const letter = LETTER.exec(text)
  return letter !== null ? letter[0].toUpperCase() : ''
}

/**
 * The monogram for a display name, falling back to the account, and empty
 * when neither yields anything.
 */
export function monogram(displayName: string, account = ''): string {
  return pick(displayName) || pick(account)
}

/** The sizes the design draws: 24px in the top bar, 40px in the menu, 64px on the account screen. */
export type AvatarSize = 'sm' | 'md' | 'lg'

interface AvatarProps {
  readonly displayName: string
  readonly account: string
  readonly size: AvatarSize
}

/** One monogram, at the size the surface draws it. */
export function Avatar({ displayName, account, size }: AvatarProps): JSX.Element {
  const text = monogram(displayName, account)
  return (
    <span
      className={
        size === 'lg'
          ? 'avatar avatar--lg'
          : size === 'md'
            ? 'avatar avatar--md'
            : 'avatar avatar--sm'
      }
      aria-hidden="true"
    >
      {text === '' ? <span className="mark" /> : text}
    </span>
  )
}
