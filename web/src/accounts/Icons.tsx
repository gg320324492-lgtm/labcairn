/**
 * The interface's inline drawings.
 *
 * Sixteen-pixel line drawings on a twenty-unit grid, drawn in the current
 * ink, with no fill and no image: the same shapes the approved prototypes
 * draw, so a notice's mark, a rule's tick, a skill's pen and the password
 * reveal are the same pictures in the product as in the designs. They are
 * hidden from assistive technology; the words beside them are what a reader
 * is told.
 */

import type { JSX } from 'react'

const SHAPES = {
  check: <path d="M4 10.5l3.6 3.6L16 5.6" />,
  x: <path d="M5.5 5.5l9 9M14.5 5.5l-9 9" />,
  clock: (
    <>
      <circle cx="10" cy="10" r="7" />
      <path d="M10 6v4.2l2.6 1.6" />
    </>
  ),
  info: (
    <>
      <circle cx="10" cy="10" r="7" />
      <path d="M10 9.2v4.6M10 6.4v.2" />
    </>
  ),
  eye: (
    <>
      <path d="M2.5 10s2.8-5 7.5-5 7.5 5 7.5 5-2.8 5-7.5 5-7.5-5-7.5-5z" />
      <circle cx="10" cy="10" r="2.2" />
    </>
  ),
  eyeOff: (
    <path d="M3 3l14 14M8.6 5.3A7.9 7.9 0 0110 5c4.7 0 7.5 5 7.5 5a13.4 13.4 0 01-2.3 2.9M6.3 6.4A13 13 0 002.5 10s2.8 5 7.5 5c1 0 1.9-.2 2.7-.5" />
  ),
  chevron: <path d="M6 8l4 4 4-4" />,
  menu: <path d="M4 6h12M4 10h12M4 14h12" />,
  user: (
    <>
      <circle cx="10" cy="7" r="3" />
      <path d="M4 16.5c.6-3 3-4.5 6-4.5s5.4 1.5 6 4.5" />
    </>
  ),
  exit: <path d="M12 4H5.5v12H12M9 10h7.5M14 7l2.5 3-2.5 3" />,
  back: <path d="M12 5l-5 5 5 5" />,
  plus: <path d="M10 4.5v11M4.5 10h11" />,
  pen: (
    <>
      <path d="M4 16l1-4 8.5-8.5 3 3L8 15z" />
      <path d="M11.5 5.5l3 3" />
    </>
  ),
  download: (
    <>
      <path d="M10 3.5v9M6.5 9l3.5 3.5L13.5 9" />
      <path d="M4 16.5h12" />
    </>
  ),
  archive: (
    <>
      <path d="M4 6h12v3H4z" />
      <path d="M5.5 9v6.5h9V9M8.5 12h3" />
    </>
  ),
  shield: <path d="M10 3.5 15.5 5.5v4.2c0 3-2.3 5.3-5.5 6.3-3.2-1-5.5-3.3-5.5-6.3V5.5z" />,
  send: <path d="M4 10h11M11 5.5l4.5 4.5-4.5 4.5" />,
  file: (
    <>
      <path d="M6 3h5.5L15 6.5V17H6z" />
      <path d="M11.5 3v3.5H15" />
    </>
  ),
  chat: <path d="M4 5h12v8.5H9l-3.5 3v-3H4z" />,
  folder: (
    <>
      <path d="M3.5 6.5h5l1.5 2h6.5v7H3.5z" />
      <path d="M3.5 6.5V4.8h4.2l1.3 1.7" />
    </>
  ),
  half: (
    <>
      <circle cx="10" cy="10" r="6.5" />
      <path d="M10 3.5a6.5 6.5 0 0 1 0 13z" fill="currentColor" stroke="none" />
    </>
  ),
  question: (
    <>
      <circle cx="10" cy="10" r="6.5" />
      <path d="M8.2 8.3a1.9 1.9 0 1 1 2.6 1.8c-.5.3-.8.6-.8 1.2" />
      <path d="M10 13.6v.1" />
    </>
  ),
  database: (
    <>
      <ellipse cx="10" cy="5.5" rx="5.5" ry="2.3" />
      <path d="M4.5 5.5v9c0 1.3 2.5 2.3 5.5 2.3s5.5-1 5.5-2.3v-9" />
      <path d="M4.5 10c0 1.3 2.5 2.3 5.5 2.3s5.5-1 5.5-2.3" />
    </>
  ),
  book: (
    <>
      <path d="M4 4.5h4.5A1.5 1.5 0 0 1 10 6v10a1.5 1.5 0 0 0-1.5-1.5H4z" />
      <path d="M16 4.5h-4.5A1.5 1.5 0 0 0 10 6v10a1.5 1.5 0 0 1 1.5-1.5H16z" />
    </>
  ),
  cog: (
    <>
      <circle cx="10" cy="10" r="2.6" />
      <path d="M10 2.8v1.9M10 15.3v1.9M2.8 10h1.9M15.3 10h1.9M4.9 4.9l1.3 1.3M13.8 13.8l1.3 1.3M4.9 15.1l1.3-1.3M13.8 6.2l1.3-1.3" />
    </>
  ),
  alert: (
    <>
      <path d="M10 3.2 17.2 16H2.8z" />
      <path d="M10 7.6v3.8" />
      <circle cx="10" cy="13.8" r=".5" fill="currentColor" stroke="none" />
    </>
  ),
  ring: <circle cx="10" cy="10" r="6.5" />,
  dot: <circle cx="10" cy="10" r="5" fill="currentColor" stroke="none" />,
} as const

/** The name of one drawing. */
export type IconName = keyof typeof SHAPES

/** One drawing, in the current ink. */
export function Icon({ name }: { readonly name: IconName }): JSX.Element {
  return (
    <svg
      className="icon"
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {SHAPES[name]}
    </svg>
  )
}

/**
 * The mark a control in flight carries beside the words that say what it is
 * doing. It turns; a reader who has asked for reduced motion sees it still.
 */
export function Spinner(): JSX.Element {
  return (
    <svg
      className="icon icon--spin"
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      aria-hidden="true"
    >
      <path d="M10 3.2a6.8 6.8 0 106.8 6.8" />
    </svg>
  )
}
