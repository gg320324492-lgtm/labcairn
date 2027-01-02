/**
 * The frame: one top bar, one work area, the two overlays.
 *
 * **What state this holds.** Four things about the page, and none of them is
 * a decision about the task: the API's last answer, the outcome of the last
 * request the page made, whether a request is in flight, and **the gate's
 * verdict over the last report this page rendered**. What is on the screen
 * is the database's state, read again on every render — so a reload recovers
 * that state rather than a copy of it. The verdict is the exception, and the
 * exception is the service's own answer to the write that produced it:
 * **the gate's verdict is not persisted**, so no read can recover it, and the
 * only honest place for it is beside the answer it came in.
 *
 * **What it changes.** Three things, and each is a write the service asks the
 * session token for: granting a pending approval, rendering a report, and
 * moving the service's selection to another task. The figure's run is the
 * fourth, and it spends the consent the Figure panel asked for. The token
 * goes in a header the client builds — this component never holds it and
 * never shows it. Every button is disabled while its request is in flight,
 * because the plan's rule is that the operation that follows is applied
 * **once**: a double click that sent two grants would be two operations, and
 * one of them would be a grant nobody asked for.
 *
 * **One screen at a time, and one workspace at a time.** The work area
 * draws the screen the page's hash names, and the record sheet holds the
 * panels the task's record is read from. **The home
 * workbench is a workspace of its own** (ui-spec §4.5):
 * `#/` is the first launch's screen, and it draws its own sidebar and work
 * area without the revision frame's top bar, rail and record sheet, because
 * those belong to a round and a project chooser is not in one.
 *
 * **And the panels that read for themselves read with it.** The mentor's
 * panels hold their own answers, because their questions carry parameters
 * this batch does not. They take the **cycle** — a number that turns when
 * the workbench is asked to read again and when its answer changes — so a
 * record written elsewhere appears when the page refreshes, rather than the
 * panel holding a memory of the service the service has already moved past.
 */

import type { JSX } from 'react'
import { useCallback, useMemo, useRef, useState } from 'react'

import { api, describeError } from '../api/client'
import { Chip } from '../accounts/Chip'
import { Icon } from '../accounts/Icons'
import { useAccountOptional } from '../accounts/AccountsRoot'
import { ModelsProvider } from '../models/ModelsProvider'
import { suggestionAuthorisation } from './authorisation'
import type { ApprovalGranted, Health, ProjectCard, ReportRendered } from '../api/generated'
import {
  API_PATHS,
  approvalGrantPath,
  REPORT_RENDER_PATH,
  reportRenderBody,
  taskSelectBody,
} from '../api/paths'
import { DeliveryCenterView } from '../views/DeliveryCenterView'
import { ApprovalView } from '../views/ApprovalView'
import { ArtefactsView } from '../views/ArtefactsView'
import { EventsView } from '../views/EventsView'
import { EvidenceView } from '../views/EvidenceView'
import type { GateVerdict } from '../views/EvidenceView'
import { FigureView } from '../views/FigureView'
import { ImportView } from '../views/ImportView'
import { PlanView } from '../views/PlanView'
import { ReviewDeskView } from '../views/ReviewDeskView'
import { ReviewView } from '../views/ReviewView'
import { RevisionsView } from '../views/RevisionsView'
import { SourcesView } from '../views/SourcesView'
import { StepsView } from '../views/StepsView'
import { VersionSelect } from '../views/VersionSelect'
import type { WorkbenchPhase } from '../views/stageFeedback'
import { cx } from './classNames'
import { RecordSheet } from './RecordSheet'
import { navigate, phaseScreen, useScreen, useWorkspace } from './router'
import type { Screen } from './router'
import { SettingsPopover } from './SettingsPopover'
import { standingFact } from './opinionStanding'
import { TEXT } from './strings'
import { TopBar } from './TopBar'
import { WorkbenchCrumbs, WorkbenchRail } from './WorkbenchRail'
import type { WorkbenchRound } from '../views/rounds'
import { useReviewRound } from './useReviewRound'
import { useOverlayPresence } from './useExit'
import { useWorkbench } from './useWorkbench'
import { HomeProjects } from './HomeProjects'
import { HomeRail } from './HomeRail'
import { DeskStyleChip } from '../skills/DeskStyleChip'
import { listProjectCards } from '../skills/api'
import { HomeComposer } from '../skills/HomeComposer'
import { SkillSheet } from '../skills/SkillSheet'
import { SkillsProvider } from '../skills/SkillsProvider'
import { UploadStyleCard } from '../skills/UploadStyleCard'

/** What the last request did, and whether one is in flight. */
interface ActionState {
  /** Whether a grant is on its way to the service. */
  readonly granting: boolean
  /** Whether a report render is on its way to the service. */
  readonly rendering: boolean
  /** Whether a task selection is on its way to the service. */
  readonly selecting: boolean
  /** Why the last request was refused, when it was. */
  readonly refusal: string | null
}

const IDLE: ActionState = { granting: false, rendering: false, selecting: false, refusal: null }

/**
 * The project and version a reader entered, remembered across a refresh.
 *
 * **A reload of `#/review` used to forget the round the reader entered.**
 * The frame then asked `GET /review/rounds` for the newest round, and a
 * transient failure of that read fell back to the sample. Storing the
 * entered round means a refresh addresses the same round directly and never
 * reaches that fallback; a storage that refuses is still served by memory.
 */
const ENTERED_ROUND_KEY = 'labcairn.entered-round'

/** The remembered round, or `null` when none (or unreadable) is stored. */
function rememberedRound(): WorkbenchRound | null {
  try {
    const raw = window.localStorage.getItem(ENTERED_ROUND_KEY)
    if (raw === null) {
      return null
    }
    const parsed: unknown = JSON.parse(raw)
    if (typeof parsed !== 'object' || parsed === null) {
      return null
    }
    const record = parsed as Record<string, unknown>
    if (typeof record.projectId !== 'string' || typeof record.versionId !== 'string') {
      return null
    }
    return {
      projectId: record.projectId,
      versionId: record.versionId,
      createdAt: typeof record.createdAt === 'string' ? record.createdAt : '',
      taskId: typeof record.taskId === 'string' ? record.taskId : null,
    }
  } catch {
    return null
  }
}

/** Store the entered round, or clear it when given `null`. */
function rememberRound(round: WorkbenchRound | null): void {
  try {
    if (round === null) {
      window.localStorage.removeItem(ENTERED_ROUND_KEY)
    } else {
      window.localStorage.setItem(ENTERED_ROUND_KEY, JSON.stringify(round))
    }
  } catch {
    // A browser that refuses storage still has the in-memory round.
  }
}

export function Workbench(): JSX.Element {
  const { reads, readAgain, readCycle } = useWorkbench(api)
  const screen = useScreen()
  const home = screen === 'home'
  const boundTaskId = reads.health.data?.task_id ?? null
  /** The project the reader entered from its card; null is the newest round. */
  const [entered, setEntered] = useState<WorkbenchRound | null>(rememberedRound)
  const round = useReviewRound(screen === 'import' ? null : entered, {
    taskId: boundTaskId,
    newest: screen !== 'import',
  })
  /** The question in the composer, held here so the prompt chips can fill it. */
  const [question, setQuestion] = useState('')
  /** The project name the import screen is about to create, for the top bar. */
  const [draftProjectName, setDraftProjectName] = useState<string | null>(null)
  /** The import screen's current stage, for the frame's breadcrumb. */
  const [importStage, setImportStage] = useState<string | null>(null)
  const session = useAccountOptional()
  const [action, setAction] = useState<ActionState>(IDLE)
  const [verdict, setVerdict] = useState<GateVerdict>({ kind: 'none' })
  const [sheetOpen, setSheetOpen] = useState(false)
  const [settingsOpen, setSettingsOpen] = useState(false)
  /** Whether the narrow home's workspace rail is open as a drawer. */
  const [railOpen, setRailOpen] = useState(false)
  /** What a failed Skills list read said; the frame's notice draws it. */
  const [skillsNotice, setSkillsNotice] = useState<string | null>(null)
  /** The conversation the rail opened or the composer started, by id. */
  const [openedConversation, setOpenedConversation] = useState<string | null>(null)
  /**
   * The workspace the home has open; `null` is the first the list names.
   *
   * **It is the address's, not this page's.** The selected workspace is in
   * the hash (`#/?workspace=…`), so a reload, a bookmark and the import
   * handoff all keep it, and there is one source of truth for which
   * workspace the home is on. `selectWorkspace` moves the hash; the screens
   * fall back to the organization's default when the id names no listed
   * workspace.
   */
  const openWorkspace = useWorkspace()
  /** Moves whenever a conversation is opened or started, so the rail reads again. */
  const [conversationCycle, setConversationCycle] = useState(0)
  /** Where the Skills library leaves the way to put its own overlays away. */
  const closeSkills = useRef<(() => void) | null>(null)
  const recordButton = useRef<HTMLButtonElement | null>(null)
  // Two overlays, and each keeps itself mounted for its exit (`useExit.ts`).
  const sheetPresence = useOverlayPresence(sheetOpen, !settingsOpen)
  const settingsPresence = useOverlayPresence(settingsOpen, !sheetOpen)

  const closeSheet = useCallback((): void => {
    setSheetOpen(false)
    // The sheet took the focus when it opened; putting it away gives the
    // focus back to the button that opened it, so a keyboard reader is not
    // dropped at the top of the page.
    recordButton.current?.focus()
  }, [])

  const onToggleSheet = useCallback((): void => {
    // **One overlay at a time.** The sheet and the popover both hang
    // from the top bar's right edge, and opening one over the other
    // drew the popover on top of the sheet — two panels stacked, with
    // the sheet's tabs underneath unreachable. A reader who asks for
    // one is asking for the other to go.
    setSettingsOpen(false)
    closeSkills.current?.()
    setSheetOpen((current) => !current)
  }, [])

  const onOpenPhase = useCallback(
    (phase: WorkbenchPhase): void => {
      navigate(phaseScreen(phase), openWorkspace)
    },
    [openWorkspace],
  )

  /**
   * Go to a screen, carrying the open workspace across the import handoff.
   *
   * **The new-project button opens the import screen in the workspace the
   * reader chose.** The import screen is where material is brought in, and
   * a reader who leaves it should land back on the workspace they started
   * from.
   */
  const onOpenScreen = useCallback(
    (next: Screen): void => {
      navigate(next, openWorkspace)
    },
    [openWorkspace],
  )

  const onSelectWorkspace = useCallback((workspaceId: string): void => {
    setRailOpen(false)
    navigate('home', workspaceId)
  }, [])

  const onOpenApply = useCallback((): void => {
    navigate('apply')
  }, [])

  const onOpenReview = useCallback((): void => {
    navigate('review')
  }, [])

  const onOpenSettings = useCallback((): void => {
    // The frame opens one overlay at a time (see the top bar).
    setSheetOpen(false)
    closeSkills.current?.()
    setSettingsOpen((current) => !current)
  }, [])

  const onConversation = useCallback((conversationId: string): void => {
    setOpenedConversation(conversationId)
    setConversationCycle((current) => current + 1)
  }, [])

  const onGrant = useCallback(
    (approvalId: string) => {
      setAction({ ...IDLE, granting: true })
      void api.post<ApprovalGranted>(approvalGrantPath(approvalId)).then(
        () => {
          setAction(IDLE)
          // Read the task again rather than marking the approval granted
          // here: the service's record is the answer, and this page's guess
          // at it is not.
          readAgain()
        },
        (error: unknown) => {
          setAction({ ...IDLE, refusal: describeError(error).message })
        },
      )
    },
    [readAgain],
  )

  const onRenderReport = useCallback(() => {
    setAction({ ...IDLE, rendering: true })
    void api.post<ReportRendered>(REPORT_RENDER_PATH, reportRenderBody()).then(
      (rendered) => {
        setAction(IDLE)
        // The artefact list is the answer, not this page's memory of the
        // receipt the POST returned: the revision the service wrote is a
        // record, and the screen shows records.
        readAgain()
        // The gate's verdict is the one thing in that answer that no read can
        // recover: it is in this body and nowhere else — no row holds it, no
        // event carries it, and the report's own bytes do not print it. So
        // the page keeps the service's answer, verbatim, and draws it.
        setVerdict({
          kind: 'judged',
          gate: rendered.evidence_gate,
          unjudged: rendered.unjudged_records ?? [],
        })
      },
      (error: unknown) => {
        // A refused report writes nothing, so the only thing worth showing is
        // the service's own reason — including the common one, that this task
        // holds no record a report may carry. The refusal travels on the
        // verdict so the Evidence panel draws the reason and the message.
        setVerdict({ kind: 'refused', refusal: describeError(error) })
        setAction(IDLE)
      },
    )
  }, [readAgain])

  const onSelectTask = useCallback(
    (
      taskId: string,
      workspaceId: string | null = null,
      options: { readonly syncRound?: boolean; readonly onFailure?: () => void } = {},
    ) => {
      const { syncRound = true, onFailure } = options
      setAction({ ...IDLE, selecting: true })
      void api.post<Health>(API_PATHS.taskSelect, taskSelectBody(taskId, workspaceId)).then(
        () => {
          setAction(IDLE)
          // The verdict belongs to the task that was rendered, and another
          // task's gate would be a different gate: the page forgets it rather
          // than showing it beside the task that was not judged.
          setVerdict({ kind: 'none' })
          // **The project follows the task.** A switcher selection used to
          // move the top bar and the record panel while the review desk kept
          // the previous project's round. The selected task's own project card
          // names the round the frame should address; no card means no project
          // round, so the desk leaves a review/apply screen rather than
          // drawing another project's opinions under this task's title.
          if (syncRound) {
            void listProjectCards().then(
              (cards) => {
                const card = cards.find((entry) => entry.task_id === taskId)
                const latest = card?.latest_round ?? null
                const next =
                  card !== undefined && latest !== null
                    ? {
                        projectId: card.project_id,
                        versionId: latest.version_id,
                        createdAt: latest.created_at,
                        taskId,
                      }
                    : null
                setEntered(next)
                rememberRound(next)
                if (next === null && (screen === 'review' || screen === 'apply')) {
                  navigate('manuscripts')
                }
              },
              () => {
                setEntered(null)
                rememberRound(null)
                if (screen === 'review' || screen === 'apply') {
                  navigate('manuscripts')
                }
              },
            )
          }
          // Read everything again rather than marking the task selected here:
          // the service's answer is the binding, and the page's guess at it is
          // not. The event panel is keyed by the bound task, so this also
          // restarts its stream against the task now selected.
          readAgain()
        },
        (error: unknown) => {
          setAction({ ...IDLE, refusal: describeError(error).message })
          onFailure?.()
        },
      )
    },
    [readAgain, screen],
  )

  const task = reads.state.data?.task ?? null

  /**
   * Enter a project in the revision frame, bound to its workspace.
   *
   * **The binding is the workspace's current task (design §4.4).** A
   * workspace row names the task its revision work is about; opening a
   * project from workspace B selects B's task, so the frame's material
   * reads are B's and a round cannot be reviewed against A's output. A
   * workspace that names no task leaves the frame as it is — the design's
   * own answer for a workspace whose revision work has not started. The
   * selection is a service write, and the frame reads again from its
   * answer rather than marking the task itself. **The selection names the
   * card's workspace** so the service records the task on the same row it
   * was read from; a selection with no workspace open sends no
   * `workspace_id` and keeps the service's default rule.
   */
  const onEnterProject = useCallback(
    (card: ProjectCard, currentTask: string | null): void => {
      setRailOpen(false)
      const latest = card.latest_round
      if (latest === null) {
        // A project with no round has nothing to review yet: the import
        // screen is where a version of it is brought in — in the workspace
        // the project belongs to, carried in the address.
        navigate('import', card.workspace_id)
        return
      }
      // The frame addresses that project and version from here on, and the
      // overlays and the conversation that belonged to the last one go.
      closeSkills.current?.()
      setOpenedConversation(null)
      // **The project's own task is the binding.** A card that carries one
      // selects that task even when the workspace's row names another or no
      // task at all; a legacy card falls back to the workspace row's task.
      // When the selection fails the previous round is restored so the desk
      // cannot keep drawing this card's project under the old task's title.
      const projectTask = card.task_id ?? currentTask ?? boundTaskId
      const next = {
        projectId: card.project_id,
        versionId: latest.version_id,
        createdAt: latest.created_at,
        taskId: projectTask,
      }
      setEntered(next)
      rememberRound(next)
      const workspaceRowStale =
        card.task_id !== undefined && card.task_id !== null && card.task_id !== currentTask
      if (projectTask !== null && (projectTask !== boundTaskId || workspaceRowStale)) {
        onSelectTask(projectTask, card.workspace_id, {
          syncRound: false,
          onFailure: () => {
            setEntered(entered)
            rememberRound(entered)
          },
        })
      }
      navigate('review')
    },
    [boundTaskId, entered, onSelectTask],
  )
  // **A round from another task never drives this task's fact or rail.**
  // The hook already scopes its read; this guard keeps a transient old answer
  // from reaching the top bar while a task switch is settling.
  const roundTaskId = round.round?.taskId ?? null
  const roundMatchesTask =
    roundTaskId === null || boundTaskId === null || roundTaskId === boundTaskId
  // A failed read holds the fixture's placeholders and must not count them
  // as the project's opinions.
  const openFact =
    round.failed || !roundMatchesTask ? null : standingFact(round.opinions.opinions, round.actions)
  // The rail's own reading of the round: the same opinions and the same
  // verdicts the switcher's fact is counted from, held as one object so the
  // rail's two opinion phases and the fact cannot drift apart. `applied` is
  // the current round's own state, so the rail cannot draw an earlier
  // round's apply as this round's.
  const applied = roundMatchesTask ? (round.current?.applied ?? null) : null
  const standing = useMemo(
    () => ({
      opinions: round.failed || !roundMatchesTask ? [] : round.opinions.opinions,
      actions: roundMatchesTask ? round.actions : [],
      applied,
      taskId: roundTaskId,
    }),
    [round.failed, roundMatchesTask, roundTaskId, round.opinions.opinions, round.actions, applied],
  )

  // The home's body, drawn in its own frame: the sidebar and the work
  // area, and no top bar or phase rail (see the docstring). The revision
  // frame's screens are the ones under the top bar, and the frame below
  // draws none of them as the home.
  const renderHomeBody = (drawer: boolean): JSX.Element => (
    <div className={cx('home', drawer && 'home--drawer', drawer && railOpen && 'home--rail-open')}>
      <aside className="home__side" id={drawer ? 'home-rail' : undefined}>
        <HomeRail
          openedConversation={openedConversation}
          refresh={conversationCycle}
          workspaceId={openWorkspace}
          onSelectWorkspace={onSelectWorkspace}
          onEnterProject={onEnterProject}
          onOpenConversation={(conversationId) => {
            setRailOpen(false)
            setOpenedConversation(conversationId)
          }}
          onNewProject={() => {
            setRailOpen(false)
            onOpenScreen('import')
          }}
          onOpenSettings={onOpenSettings}
          showSettings={drawer}
        />
      </aside>
      {drawer && railOpen ? (
        <button
          type="button"
          className="home__scrim"
          aria-label={TEXT.home.closeRail}
          onClick={() => {
            setRailOpen(false)
          }}
        />
      ) : null}
      <div className="home__main">
        {/* The scroll container spans the whole work area so the scrollbar
            sits at the window's right edge; the column inside keeps the
            readable 1180px measure. */}
        <div className="home__column">
          <h1 className="home__greeting">{TEXT.home.greeting}</h1>
          <HomeComposer
            opened={openedConversation}
            onConversation={onConversation}
            question={{ text: question, onChange: setQuestion }}
          />
          <HomeProjects
            onPrompt={setQuestion}
            onEnter={onEnterProject}
            onImport={() => {
              onOpenScreen('import')
            }}
            openWorkspaceId={openWorkspace}
          />
        </div>
      </div>
    </div>
  )

  // **The home is a workspace of its own too** (ui-spec §4.5). `#/` is the
  // page's first launch, and the top bar, the six-phase rail and the record
  // sheet belong to a revision round: a project chooser is not in one, so
  // the home draws its sidebar and work area alone. Its settings open from
  // the sidebar's foot and are drawn here, beside the frame, so the overlay
  // is reachable without the top bar's button.
  if (home) {
    return (
      <SkillsProvider
        round={round}
        workspaceId={openWorkspace}
        cycle={readCycle}
        onReadFailed={(message) => {
          setSkillsNotice(message)
        }}
        onOverlayOpen={() => {
          setSettingsOpen(false)
        }}
        closeRef={closeSkills}
      >
        <ModelsProvider>
          <main className="workbench workbench--home">
            <header className="home-top">
              <div className="home-top__left">
                <button
                  type="button"
                  className="home-top__menu"
                  aria-label={railOpen ? TEXT.home.closeRail : TEXT.home.openRail}
                  aria-expanded={railOpen}
                  aria-controls="home-rail"
                  onClick={() => {
                    setRailOpen((current) => !current)
                  }}
                >
                  <Icon name="menu" />
                </button>
                <span className="home-top__mark" aria-hidden="true" />
                <span className="home-top__brand">LabCairn</span>
              </div>
              <div className="home-top__right">
                <Chip
                  onOpen={() => {
                    setSettingsOpen(false)
                    closeSkills.current?.()
                  }}
                  onOpenSettings={onOpenSettings}
                />
              </div>
            </header>
            <div className="workbench__area" inert={session?.expired === true}>
              <div className="workbench__screen" key={screen}>
                {renderHomeBody(true)}
              </div>
            </div>
            <SkillSheet />
            {settingsPresence.shown ? (
              <SettingsPopover
                onClose={() => {
                  setSettingsOpen(false)
                }}
                leaving={settingsPresence.leaving}
                externalModelAvailable={suggestionAuthorisation(reads.authorisation.data) !== null}
                anchor="bottom-left"
              />
            ) : null}
          </main>
        </ModelsProvider>
      </SkillsProvider>
    )
  }

  return (
    <SkillsProvider
      round={round}
      workspaceId={openWorkspace}
      cycle={readCycle}
      onReadFailed={(message) => {
        setSkillsNotice(message)
      }}
      onOverlayOpen={() => {
        setSheetOpen(false)
        setSettingsOpen(false)
      }}
      closeRef={closeSkills}
    >
      <ModelsProvider>
        <main className="workbench" data-screen={screen}>
          <TopBar
            tasks={reads.tasks}
            boundTaskId={boundTaskId}
            openTitle={
              screen === 'import' ? draftProjectName : (task?.display_title ?? task?.title ?? null)
            }
            openFact={screen === 'import' ? null : openFact}
            plan={reads.plan.data}
            state={reads.state.data}
            round={standing}
            selecting={action.selecting}
            onSelectTask={onSelectTask}
            onOpenPhase={onOpenPhase}
            onOpenScreen={onOpenScreen}
            showRail={screen !== 'manuscripts'}
            sheetOpen={sheetOpen}
            onToggleSheet={onToggleSheet}
            onOpenAccountMenu={() => {
              // The account menu is the third overlay the top bar opens, and the
              // frame opens one at a time.
              setSheetOpen(false)
              setSettingsOpen(false)
              closeSkills.current?.()
            }}
            recordButton={recordButton}
            onOpenSettings={onOpenSettings}
            deskStyle={screen === 'review' ? <DeskStyleChip /> : null}
          />

          {reads.health.error !== null ? (
            <p className="workbench__notice" role="status">
              {TEXT.frame.serviceUnanswered}
              {reads.health.error.message}
            </p>
          ) : null}
          {verdict.kind === 'refused' ? (
            <p className="workbench__notice workbench__notice--refusal" role="status">
              {TEXT.frame.serviceRefused}
              {TEXT.frame.refusalInEvidence}
            </p>
          ) : action.refusal !== null ? (
            <p className="workbench__notice workbench__notice--refusal" role="status">
              {TEXT.frame.serviceRefused}
              {action.refusal}
            </p>
          ) : null}
          {skillsNotice !== null ? (
            <p className="workbench__notice" role="status">
              {TEXT.frame.serviceUnanswered}
              {skillsNotice}
            </p>
          ) : null}

          <div className="workbench__body">
            <WorkbenchRail
              screen={screen}
              workspaceId={openWorkspace}
              sheetOpen={sheetOpen}
              onToggleSheet={onToggleSheet}
              onOpenSettings={onOpenSettings}
            />
            <div className="workbench__main">
              <WorkbenchCrumbs
                screen={screen}
                workspaceId={openWorkspace}
                importStage={importStage}
              />
              {/* The key is the screen's name: when the hash moves, React draws a
                  new element and the browser replays the motion layer's entry
                  (`styles/motion.css`). The motion is decoration — the screen
                  this element draws is decided by `screen` either way. */}
              <div
                className="workbench__area"
                data-screen={screen}
                inert={session?.expired === true}
              >
                <div className="workbench__screen" key={screen}>
                  {screen === 'review' ? (
                    <ReviewDeskView
                      round={round}
                      authorisation={suggestionAuthorisation(reads.authorisation.data)}
                      onOpenApply={onOpenApply}
                      onChanged={readAgain}
                    />
                  ) : screen === 'apply' ? (
                    <DeliveryCenterView
                      round={round}
                      onOpenReview={onOpenReview}
                      onChanged={readAgain}
                    />
                  ) : screen === 'import' ? (
                    <ImportView
                      workspaceId={openWorkspace}
                      onProjectName={setDraftProjectName}
                      onStageChange={setImportStage}
                      onChanged={readAgain}
                      onTaskSelected={(taskId, workspaceId) => {
                        if (
                          entered !== null &&
                          (entered.taskId === null || entered.taskId !== taskId)
                        ) {
                          setEntered(null)
                          rememberRound(null)
                        }
                        onSelectTask(taskId, workspaceId ?? openWorkspace, { syncRound: false })
                      }}
                      onOpenReview={(projectId, versionId, createdAt, taskId, workspaceId) => {
                        const next = {
                          projectId,
                          versionId,
                          createdAt,
                          taskId: taskId ?? boundTaskId,
                        }
                        setEntered(next)
                        rememberRound(next)
                        const selectedWorkspace = workspaceId ?? openWorkspace
                        if (taskId !== undefined && taskId !== null && taskId !== boundTaskId) {
                          onSelectTask(taskId, selectedWorkspace, { syncRound: false })
                        }
                        navigate('review', selectedWorkspace)
                      }}
                    >
                      <UploadStyleCard />
                    </ImportView>
                  ) : (
                    renderHomeBody(false)
                  )}
                </div>
              </div>
            </div>
          </div>

          <SkillSheet />

          {sheetPresence.shown ? (
            <RecordSheet
              onClose={closeSheet}
              leaving={sheetPresence.leaving}
              events={
                boundTaskId !== null ? (
                  <EventsView key={boundTaskId} onReadAgain={readAgain} />
                ) : null
              }
              plan={
                <>
                  <PlanView plan={reads.plan} />
                  <StepsView steps={reads.steps} />
                </>
              }
              artefacts={
                <>
                  <SourcesView sources={reads.sources} />
                  <EvidenceView plan={reads.plan} steps={reads.steps} verdict={verdict} />
                  <p className="workbench__actions">
                    <button
                      className="button"
                      type="button"
                      disabled={action.rendering}
                      onClick={onRenderReport}
                    >
                      {action.rendering ? TEXT.frame.renderingReport : TEXT.frame.renderReport}
                    </button>
                  </p>
                  <ArtefactsView artifacts={reads.artifacts} />
                  <VersionSelect artifacts={reads.artifacts} />
                  <RevisionsView artifacts={reads.artifacts} />
                  <ReviewView artifacts={reads.artifacts.data ?? []} cycle={readCycle} />
                </>
              }
              approvals={
                <>
                  <ApprovalView state={reads.state} onGrant={onGrant} granting={action.granting} />
                  <FigureView sources={reads.sources} onChanged={readAgain} />
                </>
              }
            >
              <footer className="workbench__footer">
                <p>{TEXT.frame.readAgain}</p>
              </footer>
            </RecordSheet>
          ) : null}

          {settingsPresence.shown ? (
            <SettingsPopover
              onClose={() => {
                setSettingsOpen(false)
              }}
              leaving={settingsPresence.leaving}
              externalModelAvailable={suggestionAuthorisation(reads.authorisation.data) !== null}
            />
          ) : null}
        </main>
      </ModelsProvider>
    </SkillsProvider>
  )
}
