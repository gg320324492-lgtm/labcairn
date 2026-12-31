/**
 * The Skills library's state, held once by the frame and read by every
 * surface that draws it.
 *
 * **One read, many surfaces.** The sidebar's styles group, the detail sheet,
 * the upload card, the composer's chip and the review desk's chip are five
 * drawings of one library, so the list is read once here and each of them
 * draws that one answer. A surface that read the list on its own could show a
 * different library from the one beside it.
 *
 * **The organization is the session's.** Nothing here names an organization:
 * the list is `GET /skills` and each detail is `GET /skills/{id}`, and the
 * service reads the organization from the signed-in session. While nobody is
 * signed in — no account context, or a session that has ended — the list is
 * not read at all and the sidebar says the library belongs to an
 * organization; a read the service refuses for want of a session is the same
 * answer, not an error.
 *
 * **A failed read is not an empty list.** Only a `ready` answer with no rows
 * is "nothing yet". A read that did not answer is reported through
 * `onReadFailed`, and the frame's own notice draws it; the sidebar adds no
 * inline error and no empty-looking list, because two notices for one failure
 * is one too many.
 *
 * **The three pickers write one selection.** Upload, composer and desk act on
 * the frame's current round — the newest round the service names — and each
 * of them writes through the service and then reads again: the round, the
 * list (a skill's round count moves) and the open detail. The page never
 * marks a selection before the service has answered.
 *
 * **What is held is an answer, and what is drawn is derived from it.** An
 * effect never writes state on its way through: it starts a read and sets
 * what the read answered. "Still reading", "nobody signed in" and "the
 * answer belongs to the skill that is open now" are computed when the
 * surfaces are drawn, from the answer the read left behind.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { JSX, ReactNode, RefObject } from 'react'

import { useAccountOptional } from '../accounts/AccountsRoot'
import { ApiRefusal, describeError } from '../api/client'
import type { SkillDetail, SkillSummary } from '../api/generated'
import type { RoundCurrentData } from '../views/rounds'
import {
  archiveSkill,
  clearRoundSkill,
  downloadSkill,
  resolveWorkspaceId,
  listProjectCards,
  listSkills,
  listSkillVersions,
  listWorkspaces,
  readWorkspaceProjectCards,
  readSkill,
  selectRoundSkill as writeRoundSkill,
  SESSION_REFUSALS,
} from './api'
import { SKILL_TEXT } from './copy'
import {
  DETAIL_LOADING,
  LIST_FAILED,
  LIST_LOADING,
  LIST_SIGNED_OUT,
  PAPERS_LOADING,
  SkillsContext,
} from './SkillsContext'
import type {
  PapersState,
  RoundSelection,
  RoundSkill,
  SkillDetailState,
  SkillsContextValue,
  SkillsListState,
  SkillVersionsState,
  WorkspacesState,
} from './SkillsContext'

/** What a list read left behind, before the session is taken into account. */
type ListRead =
  | { readonly kind: 'unread' }
  | { readonly kind: 'ready'; readonly skills: readonly SkillSummary[] }
  | { readonly kind: 'failed' }

/** What a detail read left behind: an answer, and the skill it is about. */
interface DetailRead {
  readonly skillId: string
  readonly state: SkillDetailState
}

/** What a version-history read left behind: an answer, and the skill it is about. */
interface VersionsRead {
  readonly skillId: string
  readonly state: SkillVersionsState
}

/** What the paper-project read left behind: its answer, and the workspace it read. */
interface PapersRead {
  readonly workspaceId: string | null
  readonly scoped: boolean
  readonly state: PapersState
}

/** The one loading version-history answer, stable across renders. */
const VERSIONS_LOADING: SkillVersionsState = { kind: 'loading' }

/**
 * What the Skills library needs from the frame's round: the round the
 * service names, and the way to ask for it again. The frame's own
 * `ReviewRound` is one of these.
 */
export interface SkillsRound {
  readonly current: RoundCurrentData | null
  readonly readAgain: () => void
}

interface SkillsProviderProps {
  /** The frame's round: what the pickers act on, and the way to read it again. */
  readonly round: SkillsRound
  /**
   * The workspace the home has open, or `null` for the first one the list
   * names.
   *
   * The cards the home draws are that workspace's, read through the scoped
   * route when the service serves it (design §4.2). The provider falls back
   * to the unscoped read, and then to grouping every workspace's cards,
   * when it does not — so a service without the route draws the page it
   * drew before the workspace group existed.
   */
  readonly workspaceId?: string | null
  /** Tell the frame a list read failed; the frame's notice draws it. */
  readonly onReadFailed?: ((message: string) => void) | undefined
  /** A Skills overlay is opening: the frame puts its own overlays away. */
  readonly onOverlayOpen?: (() => void) | undefined
  /** Where the frame finds the way to put the Skills overlays away. */
  readonly closeRef?: RefObject<(() => void) | null> | undefined
  /**
   * The workbench's read cycle. The papers and workspaces reads join it, so an
   * explicit action or event that asks the workbench to read again — an import
   * that just created a project, for instance — re-reads the cards too.
   */
  readonly cycle?: number
  readonly children: ReactNode
}

/** Whether a refusal says the request carried no usable session. */
function isSessionRefusal(error: unknown): boolean {
  return error instanceof ApiRefusal && SESSION_REFUSALS.has(error.reason)
}

export function SkillsProvider({
  round,
  workspaceId = null,
  onReadFailed,
  onOverlayOpen,
  closeRef,
  cycle = 0,
  children,
}: SkillsProviderProps): JSX.Element {
  const account = useAccountOptional()
  const signedIn = account !== null && !account.expired
  /** The signed-in member, as the author contract (`scope.ts`) reads it. */
  const me = account === null ? null : account.account.account_id

  const [listRead, setListRead] = useState<ListRead>({ kind: 'unread' })
  const [listCycle, setListCycle] = useState(0)
  /** The service refused the last read for want of a session. */
  const [sessionGone, setSessionGone] = useState(false)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [detailRead, setDetailRead] = useState<DetailRead | null>(null)
  const [detailCycle, setDetailCycle] = useState(0)
  const [versionsRead, setVersionsRead] = useState<VersionsRead | null>(null)
  const [versionsCycle, setVersionsCycle] = useState(0)
  const [papersRead, setPapersRead] = useState<PapersRead>({
    workspaceId: null,
    scoped: false,
    state: PAPERS_LOADING,
  })
  const [papersCycle, setPapersCycle] = useState(0)
  const [workspacesRead, setWorkspacesRead] = useState<WorkspacesState>({ kind: 'idle' })
  const [writing, setWriting] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const [roundSkillRead, setRoundSkillRead] = useState<RoundSkill | null>(null)

  /** The element that opened the sheet, so the focus can return to it. */
  const opener = useRef<HTMLElement | null>(null)
  /** Which detail read is current, so an older answer cannot replace a newer one. */
  const detailSequence = useRef(0)
  /** The same guard for the version history, which is its own read. */
  const versionsSequence = useRef(0)
  /** The latest handlers, without making a read depend on them. */
  const readFailed = useRef(onReadFailed)
  const overlayOpen = useRef(onOverlayOpen)
  const roundRef = useRef(round)
  useEffect(() => {
    readFailed.current = onReadFailed
    overlayOpen.current = onOverlayOpen
    roundRef.current = round
  })

  /** Whether the page may read the library at all. */
  const reading = signedIn && !sessionGone

  // The list. A re-read after a write keeps the rows the last answer carried,
  // so a selection does not make the sidebar blink.
  useEffect(() => {
    if (!signedIn) return undefined
    let live = true
    listSkills({ includeArchived: true })
      .then((skills) => {
        if (!live) return
        setSessionGone(false)
        setListRead({ kind: 'ready', skills })
      })
      .catch((error: unknown) => {
        if (!live) return
        if (isSessionRefusal(error)) {
          setSessionGone(true)
          return
        }
        setListRead({ kind: 'failed' })
        readFailed.current?.(describeError(error).message)
      })
    return () => {
      live = false
    }
  }, [signedIn, listCycle])

  // The open skill's detail.
  useEffect(() => {
    if (selectedId === null) return undefined
    let live = true
    const sequence = ++detailSequence.current
    readSkill(selectedId)
      .then((answer) => {
        if (live && sequence === detailSequence.current) {
          setDetailRead({ skillId: selectedId, state: { kind: 'ready', detail: answer } })
        }
      })
      .catch((error: unknown) => {
        if (!live || sequence !== detailSequence.current) return
        const described = describeError(error)
        const notFound = described.reason === 'skill_not_found'
        setDetailRead({
          skillId: selectedId,
          state: { kind: 'failed', message: described.message, notFound },
        })
        // A skill that is not there for this organization is also not in its
        // list any more, so the list is read again rather than left saying
        // otherwise.
        if (notFound) setListCycle((current) => current + 1)
      })
    return () => {
      live = false
    }
  }, [selectedId, detailCycle])

  // The open skill's version history. The route is served, so a refusal or
  // a failure is the read's own answer: the sheet shows the service's
  // message instead of drawing a one-entry history as the whole chain.
  useEffect(() => {
    if (selectedId === null) return undefined
    let live = true
    const sequence = ++versionsSequence.current
    listSkillVersions(selectedId)
      .then((answer) => {
        if (live && sequence === versionsSequence.current) {
          setVersionsRead({ skillId: selectedId, state: { kind: 'ready', versions: answer } })
        }
      })
      .catch((error: unknown) => {
        if (live && sequence === versionsSequence.current) {
          setVersionsRead({
            skillId: selectedId,
            state: { kind: 'failed', message: describeError(error).message },
          })
        }
      })
    return () => {
      live = false
    }
  }, [selectedId, versionsCycle])

  // The workspace the home opens: the one the reader chose, or the first
  // the list names. A list that was never served leaves it `null` and the
  // home reads every workspace's cards, which is the one-workspace page.
  const openWorkspace =
    workspacesRead.kind === 'ready'
      ? resolveWorkspaceId(workspacesRead.workspaces, workspaceId)
      : workspaceId

  // The paper projects the rail and the composer draw: the open workspace's
  // when the scoped route answers, and every workspace's when it does not.
  // The scoped read falls back itself, so one effect covers both.
  useEffect(() => {
    if (!signedIn) return undefined
    let live = true
    const readWorkspace = openWorkspace
    const read =
      readWorkspace === null
        ? listProjectCards().then((papers) => ({ papers, scoped: false }))
        : readWorkspaceProjectCards(readWorkspace)
    read
      .then((answer) => {
        if (live) {
          setPapersRead({
            workspaceId: readWorkspace,
            scoped: answer.scoped,
            state: { kind: 'ready', papers: answer.papers },
          })
        }
      })
      .catch((error: unknown) => {
        if (live) {
          setPapersRead({
            workspaceId: readWorkspace,
            scoped: false,
            state: { kind: 'failed', message: describeError(error).message },
          })
        }
      })
    return () => {
      live = false
    }
  }, [signedIn, papersCycle, openWorkspace, cycle])

  // The organization's workspaces, for the home's groups. The read is the
  // design's route and may not be served yet; a refusal leaves the state
  // `idle`, which the home reads as *group by the cards' own workspace_id*.
  // Re-read whenever the papers are re-read, so the two never disagree about
  // which workspaces exist.
  useEffect(() => {
    if (!signedIn) return undefined
    let live = true
    listWorkspaces()
      .then((workspaces) => {
        if (live && workspaces.length > 0) setWorkspacesRead({ kind: 'ready', workspaces })
      })
      .catch(() => {
        // The route is not served yet, or the answer was unreadable: the home
        // falls back to the cards. Not a notice, because the cards still draw.
        if (live) setWorkspacesRead({ kind: 'idle' })
      })
    return () => {
      live = false
    }
  }, [signedIn, papersCycle, cycle])

  const current = round.current
  const projectId = current?.projectId ?? null
  const versionId = current?.versionId ?? null
  const skillId = current?.skillId ?? null
  const roundSelection = useMemo<RoundSelection | null>(
    () => (projectId === null || versionId === null ? null : { projectId, versionId, skillId }),
    [projectId, versionId, skillId],
  )

  const list: SkillsListState = !reading
    ? LIST_SIGNED_OUT
    : listRead.kind === 'unread'
      ? LIST_LOADING
      : listRead.kind === 'failed'
        ? LIST_FAILED
        : listRead

  const detail: SkillDetailState | null =
    selectedId === null
      ? null
      : detailRead !== null && detailRead.skillId === selectedId
        ? detailRead.state
        : DETAIL_LOADING

  // The history belongs to the skill that is open now; an answer about the
  // previous one is not drawn while the next read is on its way.
  const versions: SkillVersionsState =
    selectedId !== null && versionsRead !== null && versionsRead.skillId === selectedId
      ? versionsRead.state
      : VERSIONS_LOADING

  const papersCurrent = signedIn && papersRead.workspaceId === openWorkspace
  const papers: PapersState = papersCurrent ? papersRead.state : PAPERS_LOADING
  const papersScoped = papersCurrent && papersRead.scoped && papers.kind === 'ready'

  // The round's skill by name. The list holds the newest version of each
  // name, so a round that selected an older version is named by a read of
  // that id; an id this organization does not hold names nothing, and the
  // chip that would have shown it is not drawn.
  const listed = useMemo(
    () =>
      list.kind === 'ready' && skillId !== null
        ? list.skills.find((skill) => skill.skill_id === skillId)
        : undefined,
    [list, skillId],
  )
  const roundSkill = useMemo<RoundSkill | null>(() => {
    if (!reading || skillId === null) return null
    if (listed !== undefined) {
      return { skillId: listed.skill_id, name: listed.display_name, version: listed.version }
    }
    return roundSkillRead !== null && roundSkillRead.skillId === skillId ? roundSkillRead : null
  }, [reading, skillId, listed, roundSkillRead])

  useEffect(() => {
    if (!reading || skillId === null || listed !== undefined) return undefined
    let live = true
    readSkill(skillId)
      .then((answer) => {
        if (live) {
          setRoundSkillRead({
            skillId: answer.skill_id,
            name: answer.display_name,
            version: answer.version,
          })
        }
      })
      .catch(() => {
        if (live) setRoundSkillRead(null)
      })
    return () => {
      live = false
    }
  }, [reading, skillId, listed])

  const openSkill = useCallback((skillId: string): void => {
    opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    overlayOpen.current?.()
    setSelectedId(skillId)
  }, [])

  const closeSkill = useCallback((): void => {
    setSelectedId(null)
    const node = opener.current
    opener.current = null
    node?.focus()
  }, [])

  // The frame's own overlays open one at a time, and the Skills detail sheet
  // is one of them: the frame is told how to put it away when it opens the
  // record sheet or the settings, and is told when the sheet opens.
  useEffect(() => {
    const ref = closeRef
    if (ref === undefined) return undefined
    ref.current = () => {
      setSelectedId(null)
    }
    return () => {
      ref.current = null
    }
  }, [closeRef])

  const readPapers = useCallback((): void => {
    setPapersCycle((current) => current + 1)
  }, [])

  const selectRoundSkill = useCallback(async (nextSkillId: string | null): Promise<void> => {
    const roundNow = roundRef.current.current
    if (roundNow === null) {
      throw new ApiRefusal({ reason: 'round_unavailable', message: SKILL_TEXT['picker.noRound'] })
    }
    setWriting(true)
    try {
      if (nextSkillId === null) {
        if (roundNow.skillId !== null) {
          await clearRoundSkill(roundNow.projectId, roundNow.versionId)
        }
      } else {
        await writeRoundSkill({
          project_id: roundNow.projectId,
          version_id: roundNow.versionId,
          skill_id: nextSkillId,
        })
      }
      roundRef.current.readAgain()
      setListCycle((current) => current + 1)
      setDetailCycle((current) => current + 1)
    } catch (error: unknown) {
      const reason = describeError(error).reason
      if (reason === 'skill_selection_not_found') {
        // The round held no selection of this organization to clear, which
        // is the state the reader asked for: the chip shows none.
        roundRef.current.readAgain()
        setListCycle((current) => current + 1)
        return
      }
      // A skill the service says is gone or archived leaves the pickers, so
      // the list is read again rather than left offering it.
      if (reason === 'skill_not_active' || reason === 'skill_not_found') {
        setListCycle((current) => current + 1)
      }
      throw error
    } finally {
      setWriting(false)
    }
  }, [])

  const archive = useCallback(async (skillId: string): Promise<void> => {
    setWriting(true)
    try {
      const answer = await archiveSkill(skillId)
      setDetailRead({ skillId, state: { kind: 'ready', detail: answer } })
      setListCycle((current) => current + 1)
      // The row this version's history names has a new status.
      setVersionsCycle((current) => current + 1)
    } finally {
      setWriting(false)
    }
  }, [])

  const download = useCallback(async (skill: SkillDetail): Promise<void> => {
    setDownloading(true)
    try {
      await downloadSkill(skill)
    } finally {
      setDownloading(false)
    }
  }, [])

  const value = useMemo<SkillsContextValue>(
    () => ({
      list,
      signedIn,
      me,
      selectedId,
      detail,
      openSkill,
      closeSkill,
      papers,
      papersScoped,
      workspaces: workspacesRead,
      versions,
      readPapers,
      round: roundSelection,
      roundSkill,
      writing,
      selectRoundSkill,
      archive,
      downloading,
      download,
    }),
    [
      list,
      signedIn,
      me,
      selectedId,
      detail,
      openSkill,
      closeSkill,
      papers,
      papersScoped,
      workspacesRead,
      versions,
      readPapers,
      roundSelection,
      roundSkill,
      writing,
      selectRoundSkill,
      archive,
      downloading,
      download,
    ],
  )

  return <SkillsContext.Provider value={value}>{children}</SkillsContext.Provider>
}
