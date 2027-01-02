/**
 * The delivery export page's icons and illustrations.
 *
 * **Drawn inline, with no remote asset.** The visual handoff's SVG set is
 * reproduced here so the page ships self-contained and both themes switch
 * without a request. The icons are 24 × 24, 1.65 px rounded strokes; the
 * illustrations share a 120 × 108 canvas and a five-stop palette per theme.
 */

import type { JSX, ReactNode } from 'react'

import type { ExportArtKind } from './deliveryExportModel'

/** The theme the illustration is drawn for. */
export type ExportArtTheme = 'dark' | 'light'

/** The line icons the export page draws. */
export type DeliveryExportIconName =
  | 'chevron'
  | 'left'
  | 'arrow'
  | 'check'
  | 'bang'
  | 'warning'
  | 'download'
  | 'stack'
  | 'shield'
  | 'lock'
  | 'retry'
  | 'close'
  | 'clock'

const GLYPHS: Readonly<Record<DeliveryExportIconName, ReactNode>> = {
  chevron: <path d="m6 9 6 6 6-6" />,
  left: <path d="M20 12H4m7-7-7 7 7 7" />,
  arrow: <path d="M4 12h16m-7-7 7 7-7 7" />,
  check: <path d="m5 12 4 4L19 6" />,
  bang: <path d="M12 5v9m0 4v.1" />,
  warning: (
    <>
      <path d="m10.4 4.8-8 14A1.5 1.5 0 0 0 3.7 21h16.6a1.5 1.5 0 0 0 1.3-2.2l-8-14a1.8 1.8 0 0 0-3.2 0Z" />
      <path d="M12 10v4m0 3v.1" />
    </>
  ),
  download: <path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4" />,
  stack: (
    <>
      <rect x="4" y="4" width="13" height="13" rx="2" />
      <path d="M8 20h12V8" />
    </>
  ),
  shield: (
    <>
      <path d="M12 3c2.2 2 5 2.8 8 3v6c0 4.3-3.4 7.6-8 9-4.6-1.4-8-4.7-8-9V6c3-.2 5.8-1 8-3Z" />
      <path d="m8.5 12 2.3 2.3 4.7-4.7" />
    </>
  ),
  lock: (
    <>
      <rect x="5" y="10" width="14" height="11" rx="2" />
      <path d="M8 10V6a4 4 0 0 1 8 0v4m-4 4v3" />
    </>
  ),
  retry: <path d="M20 10a8 8 0 1 0-1 7m1-13v6h-6" />,
  close: <path d="m6 6 12 12M18 6 6 18" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="8" />
      <path d="M12 7v5l3 2" />
    </>
  ),
}

/** One 24 × 24 line icon. */
export function DeliveryExportIcon({
  name,
}: {
  readonly name: DeliveryExportIconName
}): JSX.Element {
  return (
    <svg
      className="delivery-export__icon"
      viewBox="0 0 24 24"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.65"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {GLYPHS[name]}
    </svg>
  )
}

type ArtKind = ExportArtKind | 'success' | 'preserved'

const PALETTE: Readonly<Record<ArtKind, Readonly<Record<ExportArtTheme, readonly string[]>>>> = {
  marked: {
    dark: ['#c0d6ff', '#6c92fa', '#29458b', '#ffcc79', '#edf3ff'],
    light: ['#769cf2', '#3963c9', '#a4bdfc', '#d18622', '#fff'],
  },
  clean: {
    dark: ['#a7f2d7', '#4dcda7', '#215956', '#d8ffeb', '#e3fff4'],
    light: ['#71c9ab', '#168163', '#a7dccd', '#e8fff2', '#fff'],
  },
  response: {
    dark: ['#e1cdff', '#a17feb', '#503f81', '#f8e9ff', '#f5edff'],
    light: ['#b6a1ee', '#714db4', '#cdb8f3', '#fff', '#fff'],
  },
  report: {
    dark: ['#ffe0a5', '#dd9b52', '#744d2e', '#fff0c3', '#fff3d9'],
    light: ['#e7b679', '#a7601a', '#edd0a7', '#fff', '#fff'],
  },
  success: {
    dark: ['#aaf0d8', '#47d2a3', '#235d54', '#ecfff5', '#d4ffee'],
    light: ['#80ceb4', '#17856b', '#b4dfce', '#f3fff7', '#fff'],
  },
  preserved: {
    dark: ['#ffe4b4', '#df9e55', '#754f30', '#fff5d9', '#fff2d7'],
    light: ['#e6b078', '#a65d22', '#f0d5ad', '#fff9eb', '#fff'],
  },
}

/** The four-point sparkle the handoff scatters around each subject. */
function Sparkle({
  x,
  y,
  scale = 1,
  color,
}: {
  readonly x: number
  readonly y: number
  readonly scale?: number
  readonly color: string
}): JSX.Element {
  return (
    <path
      d="M0-5Q.9-.9 5 0Q.9.9 0 5Q-.9.9-5 0Q-.9-.9 0-5Z"
      fill={color}
      transform={`translate(${x} ${y}) scale(${scale})`}
    />
  )
}

function CheckMark({
  x,
  y,
  scale = 1,
  color,
}: {
  readonly x: number
  readonly y: number
  readonly scale?: number
  readonly color: string
}): JSX.Element {
  return (
    <path
      d="m-7 0 5 5 10-11"
      stroke={color}
      strokeWidth="2.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
      transform={`translate(${x} ${y}) scale(${scale})`}
    />
  )
}

function Badge({
  x,
  y,
  radius = 15,
  bright,
  shade,
  face,
  children,
}: {
  readonly x: number
  readonly y: number
  readonly radius?: number
  readonly bright: string
  readonly shade: string
  readonly face: string
  readonly children: ReactNode
}): JSX.Element {
  return (
    <>
      <circle cx={x} cy={y + 3} r={radius} fill={shade} />
      <circle cx={x} cy={y} r={radius} fill={face} stroke={bright} strokeWidth="1.2" />
      {children}
    </>
  )
}

/**
 * One illustration on the shared 120 × 108 canvas.
 *
 * `id` names the gradient definitions; the page uses one id per subject
 * (`hero`, `marked`, `clean`, `response`, `report`) so the ids stay unique
 * inside one document.
 */
export function DeliveryExportArt({
  kind,
  theme,
  id,
}: {
  readonly kind: ArtKind
  readonly theme: ExportArtTheme
  readonly id: string
}): JSX.Element {
  const palette = PALETTE[kind][theme]
  const bright = palette[0] ?? '#fff'
  const mid = palette[1] ?? '#fff'
  const shade = palette[2] ?? '#fff'
  const highlight = palette[3] ?? '#fff'
  const paper = palette[4] ?? '#fff'
  const faceId = `delivery-export-${id}-face`
  const paperId = `delivery-export-${id}-paper`
  const face = `url(#${faceId})`
  const glaze = `url(#${paperId})`

  const page = 'M5 0h32l14 14v45a5 5 0 0 1-5 5H5a5 5 0 0 1-5-5V5a5 5 0 0 1 5-5Z'

  let subject: ReactNode
  if (kind === 'response') {
    subject = (
      <>
        <path
          d="M54 43h37a10 10 0 0 1 10 10v14a10 10 0 0 1-10 10h-4l2 12-15-12H54a10 10 0 0 1-10-10V53a10 10 0 0 1 10-10Z"
          fill={shade}
          stroke={mid}
          strokeWidth="1.15"
        />
        <path
          d="M26 28h45a10 10 0 0 1 10 10v16a10 10 0 0 1-10 10H49L33 75l2-11h-9a10 10 0 0 1-10-10V38a10 10 0 0 1 10-10Z"
          fill={glaze}
          stroke={bright}
          strokeWidth="1.3"
        />
        <path
          d="M27 41h30m-30 11h38m-8 15h14m7-9h13"
          stroke={shade}
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="m80 75 6-5-6-5m6 5H72"
          stroke={highlight}
          strokeWidth="2"
          fill="none"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </>
    )
  } else if (kind === 'report') {
    subject = (
      <>
        <path
          d="M63 19c10 8 20 11 32 13v20c0 18-13 31-32 41-19-10-32-23-32-41V32c12-2 22-5 32-13Z"
          fill={shade}
          stroke={mid}
          strokeWidth="1.2"
        />
        <path
          d="M57 16c10 8 21 11 32 13v19c0 17-13 31-32 40-19-9-32-23-32-40V29c11-2 22-5 32-13Z"
          fill={face}
          stroke={bright}
          strokeWidth="1.6"
        />
        <path
          d="M57 24c8 5.5 17 9 25 10.5v13C82 62 71 73 57 80 43 73 32 62 32 47.5v-13c8-1.5 17-5 25-10.5Z"
          fill="none"
          stroke={highlight}
          strokeOpacity=".58"
        />
        <circle cx="57" cy="51" r="17" fill={shade} fillOpacity=".54" />
        <CheckMark x={57} y={51} scale={1.3} color={highlight} />
      </>
    )
  } else {
    subject = (
      <>
        <rect
          x="29"
          y="22"
          width="51"
          height="62"
          rx="6"
          transform="rotate(-19 54 54)"
          fill={shade}
          stroke={mid}
          strokeWidth="1"
          opacity=".74"
        />
        <g transform="translate(39 18) rotate(8 26 32)">
          <path d={page} fill={shade} transform="translate(4 5)" opacity=".85" />
          <path d={page} fill={glaze} stroke={bright} strokeWidth="1.1" />
          <path
            d="M37 0v10a4 4 0 0 0 4 4h10"
            fill={mid}
            fillOpacity=".82"
            stroke={bright}
            strokeWidth=".9"
          />
          <path
            d="M10 19h15m-15 8h31m-31 8h29m-29 8h24m-24 8h13"
            stroke={shade}
            strokeWidth="2.3"
            opacity=".78"
            strokeLinecap="round"
          />
          {kind === 'marked' ? (
            <>
              <rect x="7" y="31" width="36" height="8" rx="3" fill="#f5b953" opacity=".6" />
              <path d="M11 35h24" stroke="#88521f" strokeWidth="1.6" strokeLinecap="round" />
            </>
          ) : null}
        </g>
        {kind === 'marked' ? (
          <g transform="translate(84 61) rotate(35)">
            <path d="M-4-19a4 4 0 0 1 8 0v34l-4 8-4-8Z" fill={shade} transform="translate(2 2)" />
            <path
              d="M-4-19a4 4 0 0 1 8 0v34l-4 8-4-8Z"
              fill="#efb44d"
              stroke="#ffe4a4"
              strokeWidth="1.2"
            />
            <path d="M-4-15h8m-8 29h8" stroke="#9a571e" strokeWidth="1.4" />
            <path d="m-1.7 20 1.7 3 1.7-3" fill="#593725" />
          </g>
        ) : null}
        {kind === 'clean' ? (
          <Badge x={87} y={71} bright={bright} shade={shade} face={face}>
            <CheckMark x={87} y={71} color={highlight} />
          </Badge>
        ) : null}
        {kind === 'success' ? (
          <>
            <Badge x={78} y={65} bright={bright} shade={shade} face={face}>
              <CheckMark x={78} y={65} scale={1.04} color={highlight} />
            </Badge>
            <rect x="23" y="61" width="23" height="23" rx="6" fill={shade} stroke={bright} />
            <path
              d="M34.5 66v10m-4-4 4 4 4-4m-10 8h12"
              fill="none"
              stroke={highlight}
              strokeWidth="1.6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </>
        ) : null}
        {kind === 'preserved' ? (
          <>
            <path d="M77 63v-5a7 7 0 0 1 14 0v5" fill="none" stroke={bright} strokeWidth="3" />
            <rect
              x="73"
              y="61"
              width="23"
              height="20"
              rx="5"
              fill={face}
              stroke={bright}
              strokeWidth="1.2"
            />
            <path d="M84 69v5" stroke={highlight} strokeWidth="2" strokeLinecap="round" />
            <Badge x={31} y={72} radius={10} bright={bright} shade={shade} face={face}>
              <path
                d="M31 66v7m0 3v.1"
                stroke={highlight}
                strokeWidth="2.2"
                strokeLinecap="round"
              />
            </Badge>
          </>
        ) : null}
      </>
    )
  }

  return (
    <svg viewBox="0 0 120 108" aria-hidden="true">
      <defs>
        <linearGradient id={faceId} x1="0" y1="0" x2="1" y2="1" gradientUnits="objectBoundingBox">
          <stop stopColor={mid} />
          <stop offset="1" stopColor={shade} />
        </linearGradient>
        <linearGradient id={paperId} x1="0" y1="0" x2="1" y2="1" gradientUnits="objectBoundingBox">
          <stop stopColor={paper} />
          <stop offset="1" stopColor={bright} />
        </linearGradient>
      </defs>
      <ellipse cx="60" cy="92" rx="36" ry="7" fill={shade} opacity=".55" />
      <path
        d="M12 65c-1-20 26-38 49-45 25-7 49-5 52 9 3 15-14 37-45 47-26 8-51 4-56-11Z"
        fill="none"
        stroke={mid}
        strokeOpacity=".51"
        strokeDasharray="2 4"
      />
      <path
        d="M20 84h9m-4.5-4.5v9M97 17h7m-3.5-3.5v7"
        stroke={bright}
        strokeOpacity=".56"
        strokeLinecap="round"
      />
      <circle cx="16" cy="47" r="2" fill={mid} />
      <circle cx="107" cy="69" r="2.2" fill={mid} />
      <Sparkle x={24} y={29} scale={1.12} color={bright} />
      <Sparkle x={99} y={43} scale={0.88} color={bright} />
      <Sparkle x={97} y={84} scale={0.64} color={bright} />
      {subject}
    </svg>
  )
}
