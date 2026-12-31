/**
 * The top bar: the open manuscript, the six phases, and the two overlays.
 *
 * **Three regions and nothing else.** The left names the open manuscript and
 * switches between them; the middle is the phase rail; the right opens the
 * record sheet and the settings popover. There is no menu bar, no side
 * navigation and no status bar: each command sits where the thing it acts
 * on is (ui-spec §2).
 *
 * **The switcher is a list of what the service holds.** Every manuscript in
 * the workspace's store is a row; the open one carries the one fact the
 * review round can answer about it — how many opinions are still waiting —
 * and no other row claims a fact the service has not been asked for. Choosing
 * a row asks the service to bind itself to that manuscript; the page does
 * not decide the selection.
 */

import { useEffect, useId, useRef, useState } from 'react'
import type { JSX, ReactNode, RefObject } from 'react'

import type { Task, TaskPlan, TaskState } from '../api/generated'
import type { ApiRead } from './useWorkbench'
import type { Screen } from './router'
import { TEXT } from './strings'
import { useThemeState } from './themeState'
import { useEscape } from './useEscape'
import { Chip } from '../accounts/Chip'
import { Icon } from '../accounts/Icons'
import { StageFeedbackBar } from '../views/StageFeedbackBar'
import type { RoundStanding, WorkbenchPhase } from '../views/stageFeedback'

/** The chevron that says the manuscript's name opens a list. */
function ChevronIcon(): JSX.Element {
  return (
    <svg
      className="icon"
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M5.5 7.5 10 12l4.5-4.5" />
    </svg>
  )
}

/** The house: the way back to the home workbench. */
function HomeIcon(): JSX.Element {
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
      <path d="M3.2 9.2 10 3.6l6.8 5.6" />
      <path d="M5 8.4v7.4h10V8.4" />
      <path d="M8.4 15.8v-4.2h3.2v4.2" />
    </svg>
  )
}

/** The clock the record is drawn with. */
function ClockIcon(): JSX.Element {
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
      <circle cx="10" cy="10" r="7" />
      <path d="M10 6v4l2.6 1.6" />
    </svg>
  )
}

/** The sun: the page is dark, and the button switches it to light. */
function SunIcon(): JSX.Element {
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
      <circle cx="10" cy="10" r="2.6" />
      <path d="M10 2.8v1.9M10 15.3v1.9M2.8 10h1.9M15.3 10h1.9M4.9 4.9l1.3 1.3M13.8 13.8l1.3 1.3M4.9 15.1l1.3-1.3M13.8 6.2l1.3-1.3" />
    </svg>
  )
}

/** The moon: the page is light, and the button switches it to dark. */
function MoonIcon(): JSX.Element {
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
      <path d="M16.8 12.4A6.9 6.9 0 0 1 7.6 3.2a6.9 6.9 0 1 0 9.2 9.2Z" />
    </svg>
  )
}

/** What the top bar is given. */
export interface TopBarProps {
  /** Every manuscript in this workspace's store. */
  readonly tasks: ApiRead<Task[]>
  /** The manuscript the service is bound to. */
  readonly boundTaskId: string | null
  /** The open manuscript's name, once the service has answered. */
  readonly openTitle: string | null
  /** The one fact the round can answer about the open manuscript. */
  readonly openFact: string | null
  /** The declared round, as the service answers it. */
  readonly plan: TaskPlan | null
  /** The task's runtime stages. */
  readonly state: TaskState | null
  /**
   * Whether the six-phase rail belongs on this screen.
   *
   * **The rail belongs to a round.** The manuscript list (`#/manuscripts`)
   * draws the home's project body under this bar, and a reader who asked
   * for the list has no round in front of them — a six-phase rail over a
   * project list reads as the workbench failing to let go of the round.
   */
  readonly showRail: boolean
  /** The round's opinions and the verdicts that stand for them. */
  readonly round: RoundStanding | null
  /** Whether a binding request is on its way to the service. */
  readonly selecting: boolean
  /** Ask the service to bind itself to another manuscript. */
  readonly onSelectTask: (taskId: string) => void
  /** Go to the screen a phase's work is visible on. */
  readonly onOpenPhase: (phase: WorkbenchPhase) => void
  /** Go to a screen. */
  readonly onOpenScreen: (screen: Screen) => void
  /** Whether the record sheet is open. */
  readonly sheetOpen: boolean
  /** Open or close the record sheet. */
  readonly onToggleSheet: () => void
  /** The record button, so a closing sheet can return focus to it. */
  readonly recordButton: RefObject<HTMLButtonElement | null>
  /** The account menu is opening: the frame closes its own overlays. */
  readonly onOpenAccountMenu: () => void
  /** Open the settings popover from the bar's own control. */
  readonly onOpenSettings: () => void
  /** The review desk's style chip, drawn first in the right region. */
  readonly deskStyle?: ReactNode | null
}

/** The short id and day a row carries so two same-named manuscripts can be told apart. */
function taskMeta(task: Task): string {
  const id = task.task_id === undefined ? '' : task.task_id.slice(0, 8)
  const stamp = task.updated_at ?? task.created_at ?? ''
  const day = stamp.slice(0, 10)
  return [id, day].filter((part) => part !== '').join(' · ')
}

/** The open manuscript's name, and the list it opens. */
function ManuscriptSwitcher({
  tasks,
  boundTaskId,
  openTitle,
  openFact,
  selecting,
  onSelectTask,
  onOpenScreen,
}: Pick<
  TopBarProps,
  'tasks' | 'boundTaskId' | 'openTitle' | 'openFact' | 'selecting' | 'onSelectTask' | 'onOpenScreen'
>): JSX.Element {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const root = useRef<HTMLDivElement | null>(null)
  const search = useRef<HTMLInputElement | null>(null)
  const listId = useId()

  const close = (): void => {
    setOpen(false)
  }
  useEscape(open, close)

  // A press anywhere outside the switcher closes the list. It is heard on the
  // document because the press that lands on another control has to close
  // this one before that control acts.
  useEffect(() => {
    if (!open) {
      return
    }
    const onPress = (event: MouseEvent): void => {
      const target = event.target
      if (root.current !== null && target instanceof Node && !root.current.contains(target)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', onPress)
    return () => {
      document.removeEventListener('mousedown', onPress)
    }
  }, [open])

  const listed = tasks.data ?? []
  const current =
    listed.find((task) => task.task_id !== undefined && task.task_id === boundTaskId) ?? null
  const needle = query.trim().toLowerCase()
  const others = listed
    .filter((task) => task !== current)
    .filter((task) => {
      if (needle === '') return true
      const name = (task.display_title ?? task.title).toLowerCase()
      return (
        name.includes(needle) ||
        taskMeta(task).toLowerCase().includes(needle) ||
        (task.task_id ?? '').toLowerCase().includes(needle)
      )
    })

  const choose = (taskId: string | undefined): void => {
    close()
    if (taskId !== undefined) {
      onSelectTask(taskId)
    }
  }

  return (
    <div className="switcher" ref={root}>
      <button
        type="button"
        className="switcher__button"
        aria-haspopup="true"
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => {
          if (open) {
            close()
            return
          }
          setQuery('')
          setOpen(true)
          window.requestAnimationFrame(() => search.current?.focus())
        }}
      >
        <span className="switcher__name">{openTitle ?? 'LabCairn'}</span>
        <ChevronIcon />
      </button>
      {open ? (
        <div className="switcher__panel">
          {tasks.error !== null ? (
            <p className="switcher__empty">
              {TEXT.frame.serviceUnanswered}
              {tasks.error.message}
            </p>
          ) : tasks.data === null ? (
            <p className="switcher__empty">{TEXT.topBar.loading}</p>
          ) : (
            <>
              {current !== null ? (
                <div className="switcher__pinned">
                  <span className="switcher__group-label">{TEXT.topBar.current}</span>
                  <button
                    type="button"
                    className="switcher__item"
                    aria-current="true"
                    disabled={selecting}
                    onClick={() => {
                      choose(current.task_id)
                    }}
                  >
                    <span className="switcher__item-name">
                      {current.display_title ?? current.title}
                    </span>
                    {openFact !== null ? (
                      <span className="switcher__item-fact">{openFact}</span>
                    ) : null}
                    <span className="switcher__item-meta" aria-hidden="true">
                      {taskMeta(current)}
                    </span>
                  </button>
                </div>
              ) : null}
              <input
                ref={search}
                className="switcher__search"
                type="search"
                value={query}
                placeholder={TEXT.topBar.searchPlaceholder}
                aria-label={TEXT.topBar.searchPlaceholder}
                onChange={(event) => {
                  setQuery(event.currentTarget.value)
                }}
              />
              <ul className="switcher__list" id={listId} aria-label={TEXT.topBar.switcher}>
                {others.length === 0 ? (
                  <li className="switcher__empty">
                    {needle === '' ? TEXT.topBar.noOther : TEXT.topBar.noMatches}
                  </li>
                ) : (
                  others.map((task) => {
                    const taskId = task.task_id
                    return (
                      <li key={taskId ?? task.display_title ?? task.title}>
                        <button
                          type="button"
                          className="switcher__item"
                          disabled={selecting}
                          onClick={() => {
                            choose(taskId)
                          }}
                        >
                          <span className="switcher__item-name">
                            {task.display_title ?? task.title}
                          </span>
                          <span className="switcher__item-meta" aria-hidden="true">
                            {taskMeta(task)}
                          </span>
                        </button>
                      </li>
                    )
                  })
                )}
              </ul>
            </>
          )}
          <div className="switcher__command">
            <button
              type="button"
              className="switcher__item"
              onClick={() => {
                close()
                onOpenScreen('manuscripts')
              }}
            >
              <span className="switcher__item-name">{TEXT.topBar.allManuscripts}</span>
            </button>
          </div>
        </div>
      ) : null}
    </div>
  )
}

/** The top bar, drawn. */
export function TopBar({
  tasks,
  boundTaskId,
  openTitle,
  openFact,
  plan,
  state,
  showRail,
  round,
  selecting,
  onSelectTask,
  onOpenPhase,
  onOpenScreen,
  sheetOpen,
  onToggleSheet,
  recordButton,
  onOpenAccountMenu,
  onOpenSettings,
  deskStyle,
}: TopBarProps): JSX.Element {
  const theme = useThemeState()
  return (
    <header className="top-bar">
      <div className="top-bar__left">
        <span className="top-bar__mark" aria-hidden="true" />
        <button
          type="button"
          className="top-bar__button top-bar__home"
          aria-label={TEXT.topBar.home}
          onClick={() => {
            onOpenScreen('home')
          }}
        >
          <HomeIcon />
          <span className="top-bar__label">{TEXT.topBar.home}</span>
        </button>
        <ManuscriptSwitcher
          tasks={tasks}
          boundTaskId={boundTaskId}
          openTitle={openTitle}
          openFact={openFact}
          selecting={selecting}
          onSelectTask={onSelectTask}
          onOpenScreen={onOpenScreen}
        />
      </div>
      {showRail ? (
        <StageFeedbackBar plan={plan} state={state} round={round} onOpenPhase={onOpenPhase} />
      ) : (
        <div className="top-bar__spacer" aria-hidden="true" />
      )}
      <div className="top-bar__right">
        {deskStyle}
        <Chip onOpen={onOpenAccountMenu} onOpenSettings={onOpenSettings} />
        <button
          type="button"
          className="top-bar__button"
          aria-label={TEXT.topBar.settings}
          onClick={onOpenSettings}
        >
          <Icon name="cog" />
          <span className="top-bar__label">{TEXT.topBar.settings}</span>
        </button>
        <button
          type="button"
          className="top-bar__button"
          ref={recordButton}
          aria-label={TEXT.topBar.record}
          aria-expanded={sheetOpen}
          onClick={onToggleSheet}
        >
          <ClockIcon />
          <span className="top-bar__label">{TEXT.topBar.record}</span>
        </button>
        <button
          type="button"
          className="top-bar__button top-bar__button--icon"
          aria-label={TEXT.settings.theme.label}
          onClick={() => {
            theme.setChoice(theme.state.theme === 'dark' ? 'light' : 'dark')
          }}
        >
          {theme.state.theme === 'dark' ? <SunIcon /> : <MoonIcon />}
        </button>
      </div>
    </header>
  )
}
