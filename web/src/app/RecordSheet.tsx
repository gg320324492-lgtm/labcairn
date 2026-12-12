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
 *
 * **Four tabs, and why each panel sits where it does.** The design names
 * the four and the grouping (ui-spec §2, §3.3), and the grouping follows
 * what each panel reads:
 *
 * - **事件** — `EventsView`. It reads the service's event stream: what
 *   happened, in the service's own order. Nothing else here reads the
 *   stream, so nothing else belongs beside it.
 * - **计划** — `PlanView` and `StepsView`. The declared workflow and what
 *   actually ran are two answers to one question — where is this task — and
 *   each panel's own note points at the other.
 * - **产物** — `ArtefactsView`, `VersionSelect`, `RevisionsView` and
 *   `ReviewView` are four surfaces over one list of artefacts (the fourth
 *   reads the dossier manifest's bytes, which are an artefact's bytes).
 *   `SourcesView` and `EvidenceView` sit with them because they answer the
 *   same question from the other side: what does this rest on. The two
 *   readers this sheet mounts itself sit here as well: `RecordsView` reads
 *   the evidence ledger's entries, and `InterruptedView` reads what a crash
 *   left undone in one revision loop's publication — both are answers about
 *   what the task produced and what it rests on.
 * - **审批** — `ApprovalView` and `FigureView`. The one place a person
 *   answers a pending ask, and the panel whose two buttons ask that ask and
 *   then spend its answer: the question and the answer are one tab apart
 *   from nothing, because they are one conversation.
 *
 * **A tab that is not showing is hidden, not unmounted.** Every panel keeps
 * the life it had when the sheet was one scrolling body: it mounts when the
 * sheet opens and reads from then on, whichever tab the reader is looking
 * at. So the event stream keeps following while the reader is elsewhere —
 * the cursor advances rather than the panel quietly dropping what the
 * service sent — a panel's own answer stays the answer to the latest cycle,
 * and what a reader typed into a panel is still there when they come back.
 *
 * **The keyboard follows the tab pattern.** The tabs are a `tablist`; the
 * arrow keys move the selection and the focus together (and Home and End go
 * to the ends), the selected tab is the tablist's one tab stop, and the
 * panel that follows it in the page is the next stop — so Tab leaves the
 * tabs and lands in the panel. Escape is heard on the document and is not
 * this component's own.
 */

import { useId, useRef, useState } from 'react'
import type { JSX, KeyboardEvent, ReactNode } from 'react'

import { TEXT } from './strings'
import { useEscape } from './useEscape'
import { InterruptedView, RecordsView } from '../views/RecordsView'

/** Which tab a panel sits in. */
export type RecordTab = 'events' | 'plan' | 'artefacts' | 'approvals'

/** The four tabs, in the order the design names them (ui-spec §3.3). */
const TABS: readonly RecordTab[] = ['events', 'plan', 'artefacts', 'approvals']

/** What the sheet is given. */
export interface RecordSheetProps {
  /** Put the sheet away. */
  readonly onClose: () => void
  /** What happened: the service's event stream. */
  readonly events: ReactNode
  /** Where the task is: the declared workflow, and what actually ran. */
  readonly plan: ReactNode
  /** What the task has produced, and what it rests on. */
  readonly artefacts: ReactNode
  /** What is waiting on a person: the pending ask, and the panel that asks one. */
  readonly approvals: ReactNode
  /**
   * What is drawn under the tabs whichever one is open.
   *
   * This is for the page's own standing notices, which belong to no tab
   * because they are true of the whole page.
   */
  readonly children?: ReactNode
  /**
   * The sheet is playing its exit. The frame keeps it mounted for the
   * motion (`useExit.ts`) and the stylesheet draws the reverse motion; the
   * sheet itself does nothing differently, and the focus still returns to
   * the button that opened it when the frame unmounts it.
   */
  readonly leaving?: boolean
}

/** The record sheet, drawn over the work area. */
export function RecordSheet({
  onClose,
  events,
  plan,
  artefacts,
  approvals,
  children,
  leaving = false,
}: RecordSheetProps): JSX.Element {
  useEscape(true, onClose)
  const [open, setOpen] = useState<RecordTab>('events')
  const id = useId()
  const tabButtons = useRef<Record<RecordTab, HTMLButtonElement | null>>({
    events: null,
    plan: null,
    artefacts: null,
    approvals: null,
  })
  const panels: Record<RecordTab, ReactNode> = { events, plan, artefacts, approvals }

  /** Show a tab and put the focus on it: the selection follows the focus. */
  const show = (tab: RecordTab): void => {
    setOpen(tab)
    tabButtons.current[tab]?.focus()
  }

  /** The keys that move between tabs; anything else is left to the browser. */
  const tabFor = (key: string, at: number): RecordTab | null => {
    const last = TABS.length - 1
    if (key === 'ArrowRight') {
      return TABS[at === last ? 0 : at + 1] ?? null
    }
    if (key === 'ArrowLeft') {
      return TABS[at === 0 ? last : at - 1] ?? null
    }
    if (key === 'Home') {
      return TABS[0] ?? null
    }
    if (key === 'End') {
      return TABS[last] ?? null
    }
    return null
  }

  const onTabKeyDown = (event: KeyboardEvent<HTMLButtonElement>, tab: RecordTab): void => {
    const target = tabFor(event.key, TABS.indexOf(tab))
    if (target === null) {
      return
    }
    event.preventDefault()
    show(target)
  }

  return (
    <aside
      className="sheet"
      role="dialog"
      aria-label={TEXT.sheet.title}
      data-leaving={leaving || undefined}
    >
      <header className="sheet__head">
        <h2 className="sheet__title">{TEXT.sheet.title}</h2>
        <button type="button" className="button" autoFocus onClick={onClose}>
          {TEXT.sheet.close}
        </button>
      </header>
      <div className="sheet__tabs" role="tablist" aria-label={TEXT.sheet.tabsLabel}>
        {TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            role="tab"
            className="sheet__tab"
            id={`${id}-tab-${tab}`}
            aria-controls={`${id}-panel-${tab}`}
            aria-selected={open === tab}
            tabIndex={open === tab ? 0 : -1}
            ref={(node) => {
              tabButtons.current[tab] = node
            }}
            onClick={() => {
              setOpen(tab)
            }}
            onKeyDown={(event) => {
              onTabKeyDown(event, tab)
            }}
          >
            {TEXT.sheet.tabs[tab]}
          </button>
        ))}
      </div>
      <div className="sheet__body">
        {TABS.map((tab) => (
          <section
            key={tab}
            role="tabpanel"
            className="sheet__panel"
            id={`${id}-panel-${tab}`}
            aria-labelledby={`${id}-tab-${tab}`}
            tabIndex={0}
            hidden={open !== tab}
          >
            {panels[tab]}
            {tab === 'artefacts' ? (
              <>
                <RecordsView />
                <InterruptedView />
              </>
            ) : null}
          </section>
        ))}
        {children}
      </div>
    </aside>
  )
}
