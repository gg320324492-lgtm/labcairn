/**
 * The Skills library's read surfaces, wired to the service.
 *
 * **What this component is.** A mountable surface: the sidebar's styles group
 * and, when a skill is opened, its detail sheet. It is not one of the
 * workbench's four screens, so it owns its read cycle rather than drawing from
 * the workbench's batch read. The home shell that places it is a separate
 * card; this is the piece that shell mounts.
 *
 * **The organization is the session's.** The list is `GET /skills` and each
 * detail is `GET /skills/{id}`; neither carries an organization, because the
 * service reads it from the signed-in session. An id this organization does
 * not hold — including another organization's skill — answers `skill_not_found`,
 * and the sheet says so rather than drawing an empty record.
 *
 * **A failed list is not an empty list.** Only a `ready` answer with no rows
 * is "nothing yet"; a read that did not answer is reported through
 * `onReadFailed`, and the frame that mounts this surface says it. The
 * sidebar adds no inline error and no empty-looking list, because two
 * notices for one failure is one too many.
 *
 * **The three writes are not this card's.** Archive, distil and use-for-round
 * are passed through as callbacks; a surface that mounts this one wires them.
 * When a callback is absent its control is drawn disabled rather than doing
 * nothing.
 *
 * **The signed-out view is derived, not written.** The effect reads the list
 * only when someone is signed in; the signed-out sidebar is the same held
 * state seen through the session, computed on the way out rather than stored
 * by a state change in an effect.
 */

import { useEffect, useRef, useState } from 'react'
import type { JSX } from 'react'

import { useAccountOptional } from '../accounts/AccountsRoot'
import { describeError } from '../api/client'
import { listSkills, readSkill } from './api'
import { SkillSheet } from './SkillSheet'
import type { SkillDetailState } from './SkillSheet'
import { SkillsSidebar } from './SkillsSidebar'
import type { SkillsListState } from './SkillsSidebar'

interface SkillsLibraryProps {
  /**
   * Whether a person is signed in. When omitted it is read from the account
   * context; outside `AccountsRoot` — a standalone mount or a test — pass it.
   */
  readonly signedIn?: boolean | undefined
  /** Tell the frame a list read failed; the frame's notice draws it. */
  readonly onReadFailed?: ((message: string) => void) | undefined
  readonly onDistil?: (() => void) | undefined
  readonly onArchive?: ((skillId: string) => void) | undefined
  readonly onUse?: ((skillId: string) => void) | undefined
}

/** The Skills library: the sidebar and the detail sheet, on the real reads. */
export function SkillsLibrary({
  signedIn,
  onReadFailed,
  onDistil,
  onArchive,
  onUse,
}: SkillsLibraryProps): JSX.Element {
  const account = useAccountOptional()
  const signedInNow = signedIn ?? (account !== null && !account.expired)

  const [fetched, setFetched] = useState<SkillsListState>({ kind: 'loading' })
  const [selected, setSelected] = useState<string | null>(null)
  const [detail, setDetail] = useState<SkillDetailState | null>(null)
  /** The element that opened the sheet, so focus can return to it. */
  const opener = useRef<HTMLElement | null>(null)
  /** Which detail read is current, so an old answer cannot replace a new one. */
  const detailRead = useRef(0)
  /** The latest failure handler, without making the read depend on it. */
  const readFailed = useRef(onReadFailed)
  useEffect(() => {
    readFailed.current = onReadFailed
  }, [onReadFailed])

  useEffect(() => {
    if (!signedInNow) {
      return undefined
    }
    let live = true
    listSkills()
      .then((skills) => {
        if (live) setFetched({ kind: 'ready', skills })
      })
      .catch((error: unknown) => {
        if (!live) return
        const message = describeError(error).message
        setFetched({ kind: 'failed', message })
        readFailed.current?.(message)
      })
    return () => {
      live = false
    }
  }, [signedInNow])

  function openSkill(skillId: string): void {
    opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const read = ++detailRead.current
    setSelected(skillId)
    setDetail({ kind: 'loading' })
    readSkill(skillId)
      .then((answer) => {
        // A slower answer for a row that is no longer open must not replace
        // the sheet the reader is looking at.
        if (read !== detailRead.current) return
        setDetail({ kind: 'ready', detail: answer })
      })
      .catch((error: unknown) => {
        if (read !== detailRead.current) return
        const described = describeError(error)
        setDetail({
          kind: 'failed',
          message: described.message,
          notFound: described.reason === 'skill_not_found',
        })
      })
  }

  function closeSkill(): void {
    detailRead.current += 1
    setSelected(null)
    setDetail(null)
    opener.current?.focus()
    opener.current = null
  }

  // Signed out is the same held state seen through the session: no rows, no
  // sheet, and no read. It is not a second state written by an effect.
  const list: SkillsListState = signedInNow ? fetched : { kind: 'signed-out' }
  const openSkillId = signedInNow ? selected : null
  const sheet = signedInNow ? detail : null

  return (
    <div className="skills-library">
      <SkillsSidebar
        state={list}
        selectedSkillId={openSkillId}
        onSelect={openSkill}
        onDistil={onDistil}
      />
      {sheet === null ? null : (
        <SkillSheet state={sheet} onClose={closeSkill} onArchive={onArchive} onUse={onUse} />
      )}
    </div>
  )
}
