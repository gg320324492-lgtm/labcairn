/**
 * The Skills library's state, held once by the frame and read by every
 * surface that draws it.
 *
 * **One read, many surfaces.** The sidebar's styles group, the detail sheet,
 * the distil dialog, the upload card, the composer's chip and the review
 * desk's chip are six drawings of one library, so the list is read once here
 * and each of them draws that one answer. A surface that read the list on its
 * own could show a different library from the one beside it.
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
import type { SkillSummary } from '../api/generated'
import type { RoundCurrentData } from '../views/rounds'
import {
  archiveSkill,
  clearRoundSkill,
  distilSkill,
  listProjectCards,
  listSkills,
  readConsent,
  readSkill,
  recordConsent as recordConsentRequest,
  selectRoundSkill as writeRoundSkill,
  SESSION_REFUSALS,
} from './api'
import type { ConsentBody, DistilWithConsentBody } from './api'
import { SKILL_TEXT } from './copy'
import {
  CONSENT_LOADING,
  CONSENT_NONE,
  DETAIL_LOADING,
  LIST_FAILED,
  LIST_LOADING,
  LIST_SIGNED_OUT,
  PAPERS_LOADING,
  SkillsContext,
} from './SkillsContext'
import type {
  ConsentRead,
  ConsentState,
  PapersState,
  RoundSelection,
  RoundSkill,
  SkillDetailState,
  SkillsContextValue,
  SkillsListState,
} from './SkillsContext'

/** What a list read left behind, before the session is taken into account. */
type ListRead =
  | { readonly kind: 'unread' }
  | { readonly kind: 'ready'; readonly skills: readonly SkillSummary[] }
  | { readonly kind: 'failed' }

/** The consent read's state before anything has been asked. */
const CONSENT_READ_NONE: ConsentRead = { kind: 'none', key: '' }

/** The papers no opening of the dialog has taken out. */
const EMPTY_PAPERS: ReadonlySet<string> = new Set()

/** What a detail read left behind: an answer, and the skill it is about. */
interface DetailRead {
  readonly skillId: string
  readonly state: SkillDetailState
}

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
  /** Tell the frame a list read failed; the frame's notice draws it. */
  readonly onReadFailed?: ((message: string) => void) | undefined
  /** A Skills overlay is opening: the frame puts its own overlays away. */
  readonly onOverlayOpen?: (() => void) | undefined
  /** Where the frame finds the way to put the Skills overlays away. */
  readonly closeRef?: RefObject<(() => void) | null> | undefined
  readonly children: ReactNode
}

/** Whether a refusal says the request carried no usable session. */
function isSessionRefusal(error: unknown): boolean {
  return error instanceof ApiRefusal && SESSION_REFUSALS.has(error.reason)
}

export function SkillsProvider({
  round,
  onReadFailed,
  onOverlayOpen,
  closeRef,
  children,
}: SkillsProviderProps): JSX.Element {
  const account = useAccountOptional()
  const signedIn = account !== null && !account.expired

  const [listRead, setListRead] = useState<ListRead>({ kind: 'unread' })
  const [listCycle, setListCycle] = useState(0)
  /** The service refused the last read for want of a session. */
  const [sessionGone, setSessionGone] = useState(false)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [detailRead, setDetailRead] = useState<DetailRead | null>(null)
  const [detailCycle, setDetailCycle] = useState(0)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [dialogGeneration, setDialogGeneration] = useState(0)
  const [papersRead, setPapersRead] = useState<PapersState>(PAPERS_LOADING)
  const [papersCycle, setPapersCycle] = useState(0)
  /** The papers the reader took out of the distillation, and which opening it was. */
  const [removedRead, setRemovedRead] = useState<{
    readonly generation: number
    readonly ids: ReadonlySet<string>
  }>({ generation: 0, ids: EMPTY_PAPERS })
  const [consentRead, setConsentRead] = useState<ConsentRead>(CONSENT_READ_NONE)
  const [consentCycle, setConsentCycle] = useState(0)
  const [writing, setWriting] = useState(false)
  const [roundSkillRead, setRoundSkillRead] = useState<RoundSkill | null>(null)

  /** The element that opened the sheet, so the focus can return to it. */
  const opener = useRef<HTMLElement | null>(null)
  /** Which detail read is current, so an older answer cannot replace a newer one. */
  const detailSequence = useRef(0)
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
    listSkills()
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

  // The papers a distillation may read.
  useEffect(() => {
    if (!signedIn) return undefined
    let live = true
    listProjectCards()
      .then((papers) => {
        if (live) setPapersRead({ kind: 'ready', papers })
      })
      .catch((error: unknown) => {
        if (live) setPapersRead({ kind: 'failed', message: describeError(error).message })
      })
    return () => {
      live = false
    }
  }, [signedIn, papersCycle])

  // Every opening of the dialog starts afresh: what was unchecked under an
  // earlier one is not a choice about this one.
  const removed = removedRead.generation === dialogGeneration ? removedRead.ids : EMPTY_PAPERS

  const togglePaper = useCallback(
    (projectId: string): void => {
      setRemovedRead((current) => {
        const ids = new Set(current.generation === dialogGeneration ? current.ids : EMPTY_PAPERS)
        if (ids.has(projectId)) ids.delete(projectId)
        else ids.add(projectId)
        return { generation: dialogGeneration, ids }
      })
    },
    [dialogGeneration],
  )

  // The papers the reader kept: every eligible one unless they unchecked it.
  const chosenIds = useMemo(() => {
    if (papersRead.kind !== 'ready') return []
    return papersRead.papers
      .filter((card) => card.latest_round !== null && !removed.has(card.project_id))
      .map((card) => card.project_id)
  }, [papersRead, removed])
  const chosenKey = chosenIds.join(',')

  // The mentor's consent for the papers this distillation would read. It is
  // read for the checked set, not for the dialog: a paper taken out of the
  // distillation is a paper no consent has to cover, and a paper put back is
  // one that does. What the read leaves behind is keyed by that set, so an
  // answer about a different set is never drawn as this one's.
  useEffect(() => {
    if (!dialogOpen || !signedIn || papersRead.kind !== 'ready' || chosenIds.length === 0) {
      return undefined
    }
    let live = true
    readConsent(chosenIds)
      .then((answer) => {
        if (!live) return
        setConsentRead(
          answer === null
            ? { kind: 'none', key: chosenKey }
            : {
                kind: 'ready',
                key: chosenKey,
                record: answer.record,
                coveredProjectIds: answer.project_ids,
              },
        )
      })
      .catch((error: unknown) => {
        if (live) {
          setConsentRead({ kind: 'failed', key: chosenKey, message: describeError(error).message })
        }
      })
    return () => {
      live = false
    }
    // `chosenKey` is the checked set itself: the effect reads the set, and
    // the key is how a re-render with the same set is told from a new one.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dialogOpen, signedIn, papersRead.kind, chosenKey, consentCycle])

  // What the dialog draws: "no record" only when there is nothing to cover
  // or the answer for this exact set says so; an answer about another set is
  // still being read.
  const consent: ConsentState = useMemo(
    () =>
      !dialogOpen || papersRead.kind !== 'ready' || chosenIds.length === 0
        ? CONSENT_NONE
        : consentRead.key !== chosenKey
          ? CONSENT_LOADING
          : consentRead.kind === 'ready'
            ? {
                kind: 'ready',
                record: consentRead.record,
                coveredProjectIds: consentRead.coveredProjectIds,
              }
            : consentRead.kind === 'failed'
              ? { kind: 'failed', message: consentRead.message }
              : CONSENT_NONE,
    [dialogOpen, papersRead.kind, chosenKey, chosenIds.length, consentRead],
  )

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

  const papers: PapersState = signedIn ? papersRead : PAPERS_LOADING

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

  const openDialog = useCallback((): void => {
    overlayOpen.current?.()
    setDialogGeneration((current) => current + 1)
    setDialogOpen(true)
  }, [])

  const closeDialog = useCallback((): void => {
    setDialogOpen(false)
  }, [])

  // The frame's own overlays open one at a time, and a Skills overlay is one
  // of them: the frame is told how to put the Skills ones away when it opens
  // the record sheet or the settings, and is told when one of them opens.
  useEffect(() => {
    const ref = closeRef
    if (ref === undefined) return undefined
    ref.current = () => {
      setSelectedId(null)
      setDialogOpen(false)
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
    } finally {
      setWriting(false)
    }
  }, [])

  const recordConsent = useCallback(async (body: ConsentBody): Promise<void> => {
    setWriting(true)
    try {
      await recordConsentRequest(body)
      setConsentCycle((current) => current + 1)
    } finally {
      setWriting(false)
    }
  }, [])

  const distil = useCallback(async (body: DistilWithConsentBody): Promise<void> => {
    setWriting(true)
    try {
      const answer = await distilSkill(body)
      setDialogOpen(false)
      setListCycle((current) => current + 1)
      overlayOpen.current?.()
      setSelectedId(answer.skill_id)
    } finally {
      setWriting(false)
    }
  }, [])

  const value = useMemo<SkillsContextValue>(
    () => ({
      list,
      signedIn,
      selectedId,
      detail,
      openSkill,
      closeSkill,
      dialogOpen,
      dialogGeneration,
      openDialog,
      closeDialog,
      papers,
      readPapers,
      removedPapers: removed,
      togglePaper,
      consent,
      recordConsent,
      round: roundSelection,
      roundSkill,
      writing,
      selectRoundSkill,
      archive,
      distil,
    }),
    [
      list,
      signedIn,
      selectedId,
      detail,
      openSkill,
      closeSkill,
      dialogOpen,
      dialogGeneration,
      openDialog,
      closeDialog,
      papers,
      readPapers,
      removed,
      togglePaper,
      consent,
      recordConsent,
      roundSelection,
      roundSkill,
      writing,
      selectRoundSkill,
      archive,
      distil,
    ],
  )

  return <SkillsContext.Provider value={value}>{children}</SkillsContext.Provider>
}
