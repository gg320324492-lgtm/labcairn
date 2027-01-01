/**
 * The home's composer, and the style chip the picker hangs from.
 *
 * **This is the chip's host, not the home's redesign.** The home's own
 * design is the owner's open question; what is here is the smallest real
 * composer the chip can sit in, drawn in the approved Skills prototype's
 * language: a question, the project it is about, the style chip, the model
 * chip, and a send.
 *
 * **Every part of it is the service's answer.** The model chip is the
 * hosted registry's own list (`GET /models`), and it names the model the
 * reader chose; a send opens a conversation about the frame's current
 * project (`POST /conversations`) and records the reader's turn
 * (`POST /conversations/{id}/messages`), both carrying that choice as
 * `model_id`. **The answer comes back with the turn**: a permitted reply is
 * the agent's row the service recorded, and a refused one is
 * `reply_refusal`, which this page says in the reader's language.
 *
 * **The consent ask walks the service's own door.** A send first derives the
 * approval this turn's reply covers (`POST /conversations/{id}/approval-use`,
 * with no prompt: the service composes the one the send will send), asks
 * `POST /approvals` for it and takes the grant, then presents the id with the
 * turn. A workspace with no transmit grant is refused at the ask, and that
 * refusal is the turn's — the reader's question is kept and the page says
 * why no answer comes.
 *
 * **The chip acts on the frame's current round**, the newest round the
 * service names, and the popover says which project that is. The review
 * desk's chip shows the same selection, because there is one selection.
 *
 * **The send button is drawn as it is drawn with a question typed**, the way
 * the approved prototype draws it, and a press with an empty box puts the
 * caret in the box rather than doing nothing a reader cannot see.
 *
 * **A conversation belongs to one project**, so what this page holds — the
 * conversation it opened, the turns it recorded, the popover being open — is
 * read against the project the frame is on now: another project is another
 * conversation, and nothing recorded under the old one is shown under it.
 *
 * **The rail opens a conversation here.** A conversation the rail names is
 * read whole (`GET /conversations/{id}`) and its turns are drawn as they
 * were said — the reader's and the agent's, each under its own name. What
 * this page adds to a turn it recorded itself is the note a recorded turn
 * carries: the style the prompt carried, or the refusal that kept the
 * question unanswered. A turn read back says only what was said, because
 * the service's read does not carry either.
 */

import { useEffect, useRef, useState } from 'react'
import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import { ApiRefusal, describeError } from '../api/client'
import type { ConversationJob, ConversationMessage } from '../api/generated'
import { projectCardTitle } from '../app/projectCardTitle'
import { MODEL_TEXT } from '../models/copy'
import { ModelPicker } from '../models/ModelPicker'
import { useModels } from '../models/ModelsContext'
import {
  authorizeConversationReply,
  cancelConversationJob,
  listConversationJobs,
  readConversation,
  readConversationJob,
  retryConversationJob,
  sendConversationMessage,
  startConversation,
} from './api'
import { SKILL_TEXT, shortProjectName } from './copy'
import { useSkills } from './SkillsContext'
import type { PapersState } from './SkillsContext'
import { StylePicker } from './StylePicker'
import { usePopoverPlacement } from './usePopoverPlacement'

/**
 * How long a reply's consent stays answerable.
 *
 * The same window the suggestion desk's ask carries: a consent that outlives
 * the question is one nobody can be said to have given.
 */
const CONVERSATION_APPROVAL_WINDOW_MINUTES = 10

/** The service's `reply_refusal` vocabulary, in the reader's words. */
function refusalNote(reason: string): string {
  switch (reason) {
    case 'model_suggestion_no_provider':
      return SKILL_TEXT['composer.refusal.noProvider']
    case 'conversation_model_not_chosen':
      return SKILL_TEXT['composer.refusal.noModel']
    case 'conversation_model_unresolved':
      return SKILL_TEXT['composer.refusal.unresolvedModel']
    case 'approval_missing':
      return SKILL_TEXT['composer.refusal.approvalMissing']
    case 'consent_scope_not_covered':
    case 'consent_no_grant':
    case 'consent_destination_not_granted':
      return SKILL_TEXT['composer.refusal.noConsent']
    case 'model_answer_empty':
      return SKILL_TEXT['composer.refusal.empty']
    case 'conversation_provider_timeout':
      return SKILL_TEXT['composer.refusal.timeout']
    case 'conversation_transport_error':
      return SKILL_TEXT['composer.refusal.transport']
    case 'conversation_cancelled':
      return SKILL_TEXT['composer.refusal.cancelled']
    default:
      return SKILL_TEXT['composer.refusal.unknown'](reason)
  }
}

/**
 * Why a consent ask was refused, in the reader's words.
 *
 * The ask is the service's `POST /approvals`, and its refusal is the gate's
 * own — `consent_no_grant` when the workspace grants no transmit for this
 * purpose, and a policy denial before that. A refusal that names a reason is
 * drawn from the same vocabulary the reply's own refusals use; a failure
 * with no reason is the request's own words.
 */
function askRefusalNote(error: unknown): string {
  if (error instanceof ApiRefusal) return refusalNote(error.reason)
  return describeError(error).message
}

/** One turn this page shows: who said it, the words, and what this page can add. */
interface Turn {
  readonly key: string
  readonly who: 'reader' | 'agent'
  readonly text: string
  /** What this page can say about the turn; `null` for a turn read back. */
  readonly note: string | null
}

/** The reply job this page is watching, with the turn it answers. */
interface ActiveJob {
  readonly projectId: string
  readonly conversationId: string
  readonly job: ConversationJob
  readonly readerMessageId: string
  readonly skillName: string
  readonly skillVersion: number
}

/** The turns a conversation's read carries, as this page draws them. */
function turnsOf(messages: readonly ConversationMessage[]): Turn[] {
  return messages.map((message) => ({
    key: message.message_id,
    who: message.role === 'agent' ? 'agent' : 'reader',
    text: message.text ?? '',
    note: null,
  }))
}

/**
 * The project a conversation is about, by the name the home's cards give it.
 *
 * `null` means the page cannot name it yet — the cards have not been read, or
 * they no longer hold this project — and a chip is not drawn for a project
 * the page can only call by its identifier.
 */
function projectName(papers: PapersState, projectId: string): string | null {
  if (papers.kind === 'ready') {
    const card = papers.papers.find((paper) => paper.project_id === projectId)
    if (card !== undefined) return projectCardTitle(card)
  }
  return null
}

interface HomeComposerProps {
  /** The conversation the rail asked to open, by id; `null` when none was asked. */
  readonly opened?: string | null | undefined
  /** A conversation this page opened or started, so the rail can mark it and read again. */
  readonly onConversation?: ((conversationId: string) => void) | undefined
  /** The question, when the frame holds it so the prompt chips can fill it. */
  readonly question?:
    { readonly text: string; readonly onChange: (text: string) => void } | undefined
}

export function HomeComposer({
  opened = null,
  onConversation,
  question,
}: HomeComposerProps = {}): JSX.Element {
  const { signedIn, round, roundSkill, list, papers, writing } = useSkills()
  const { models, selected } = useModels()
  const [ownText, setOwnText] = useState('')
  const text = question?.text ?? ownText
  const setText = question?.onChange ?? setOwnText
  const [conversation, setConversation] = useState<{ projectId: string; id: string } | null>(null)
  const [recorded, setRecorded] = useState<{
    projectId: string
    turns: readonly Turn[]
  } | null>(null)
  const [refusalFor, setRefusalFor] = useState<{ projectId: string; message: string } | null>(null)
  const [openFor, setOpenFor] = useState<string | null>(null)
  const [modelOpenFor, setModelOpenFor] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  const [activeJob, setActiveJob] = useState<ActiveJob | null>(null)
  const [cancelling, setCancelling] = useState(false)
  const [retrying, setRetrying] = useState(false)
  const chip = useRef<HTMLButtonElement | null>(null)
  const modelChip = useRef<HTMLButtonElement | null>(null)
  const box = useRef<HTMLTextAreaElement | null>(null)
  const root = useRef<HTMLDivElement | null>(null)
  const modelRoot = useRef<HTMLDivElement | null>(null)
  /** The frame's listener, without making a read depend on who is listening. */
  const told = useRef(onConversation)
  const textRef = useRef(text)
  const projectId = round?.projectId ?? null

  useEffect(() => {
    told.current = onConversation
  })

  useEffect(() => {
    textRef.current = text
  })

  const styleNoteOf = (current: ActiveJob): string =>
    SKILL_TEXT['composer.withSkill'](current.skillName, current.skillVersion)

  const completeJob = (current: ActiveJob, job: ConversationJob): void => {
    const reply = job.agent_reply ?? null
    const styleNote = styleNoteOf(current)
    setRecorded((previous) => {
      if (previous === null || previous.projectId !== current.projectId) return previous
      const turns = [...previous.turns]
      if (reply !== null && !turns.some((turn) => turn.key === reply.message_id)) {
        turns.push({
          key: reply.message_id,
          who: 'agent',
          text: reply.text ?? '',
          note: styleNote,
        })
      }
      return { ...previous, turns }
    })
    if (textRef.current.trim() === (job.text ?? '').trim()) setText('')
    setActiveJob(null)
  }

  const failJob = (current: ActiveJob, job: ConversationJob): void => {
    const note =
      refusalNote(job.reply_refusal ?? job.error_reason ?? 'reply_deferred') + styleNoteOf(current)
    setRecorded((previous) => {
      if (previous === null || previous.projectId !== current.projectId) return previous
      return {
        ...previous,
        turns: previous.turns.map((turn) =>
          turn.key === current.readerMessageId ? { ...turn, note } : turn,
        ),
      }
    })
    setActiveJob({ ...current, job })
  }

  // A conversation the rail named that is not the one open: read its turns,
  // and from then on write to it. One that belongs to another project is not
  // this page's to open, and is left alone.
  const openedId = opened !== null && conversation?.id !== opened ? opened : null
  useEffect(() => {
    if (openedId === null || projectId === null) return undefined
    let live = true
    readConversation(openedId)
      .then((answer) => {
        if (!live || answer.project_id !== projectId) return
        setConversation({ projectId, id: answer.conversation_id })
        const turns = turnsOf(answer.messages)
        setRecorded({ projectId, turns })
        setRefusalFor(null)
        told.current?.(answer.conversation_id)
        const last = answer.messages[answer.messages.length - 1]
        if (last === undefined || last.role !== 'reader') return
        void listConversationJobs(answer.conversation_id)
          .then((list) => {
            if (!live) return
            const latest = list.jobs[0]
            if (latest === undefined || latest.reader_message_id !== last.message_id) return
            if (latest.state === 'succeeded') return
            const skillName = roundSkill?.name ?? ''
            const skillVersion = roundSkill?.version ?? 0
            if (latest.state === 'failed' || latest.state === 'cancelled') {
              const note =
                refusalNote(latest.reply_refusal ?? latest.error_reason ?? 'reply_deferred') +
                (roundSkill === null
                  ? SKILL_TEXT['composer.withoutSkill']
                  : SKILL_TEXT['composer.withSkill'](roundSkill.name, roundSkill.version))
              setRecorded({
                projectId,
                turns: turns.map((turn) =>
                  turn.key === last.message_id ? { ...turn, note } : turn,
                ),
              })
            }
            setActiveJob({
              projectId,
              conversationId: answer.conversation_id,
              job: latest,
              readerMessageId: last.message_id,
              skillName,
              skillVersion,
            })
          })
          .catch(() => {})
      })
      .catch((error: unknown) => {
        if (live) setRefusalFor({ projectId, message: describeError(error).message })
      })
    return () => {
      live = false
    }
  }, [openedId, projectId, roundSkill])

  useEffect(() => {
    if (activeJob === null) return undefined
    if (activeJob.job.state !== 'queued' && activeJob.job.state !== 'running') return undefined
    let live = true
    const timer = window.setTimeout(() => {
      void readConversationJob(activeJob.conversationId, activeJob.job.job_id)
        .then((job) => {
          if (!live) return
          if (job.state === 'succeeded') {
            completeJob(activeJob, job)
          } else if (job.state === 'failed' || job.state === 'cancelled') {
            failJob(activeJob, job)
          } else {
            setActiveJob((previous) =>
              previous !== null && previous.job.job_id === job.job_id
                ? { ...previous, job }
                : previous,
            )
          }
        })
        .catch((error: unknown) => {
          if (!live) return
          setRefusalFor({ projectId: activeJob.projectId, message: describeError(error).message })
          setActiveJob(null)
        })
    }, 250)
    return () => {
      live = false
      window.clearTimeout(timer)
    }
  }, [activeJob])

  useEffect(() => {
    if (activeJob === null || roundSkill === null) return
    if (activeJob.job.state !== 'failed' && activeJob.job.state !== 'cancelled') return
    let live = true
    const styleNote = SKILL_TEXT['composer.withSkill'](roundSkill.name, roundSkill.version)
    const note =
      refusalNote(activeJob.job.reply_refusal ?? activeJob.job.error_reason ?? 'reply_deferred') +
      styleNote
    const active = activeJob
    void Promise.resolve().then(() => {
      if (!live) return
      setRecorded((previous) => {
        if (previous === null || previous.projectId !== active.projectId) return previous
        return {
          ...previous,
          turns: previous.turns.map((turn) =>
            turn.key === active.readerMessageId ? { ...turn, note } : turn,
          ),
        }
      })
    })
    return () => {
      live = false
    }
  }, [activeJob, roundSkill])

  const open = projectId !== null && openFor === projectId
  const modelOpen = projectId !== null && modelOpenFor === projectId
  const stylePopover = usePopoverPlacement(open)
  const modelPopover = usePopoverPlacement(modelOpen)

  // A popover has no close button: a press outside it puts it away, and
  // Escape puts it away and returns the focus to the chip it hangs from.
  // Only one of the two is open at a time, because opening one closes the
  // other.
  useEffect(() => {
    if (!open && !modelOpen) return undefined
    const onPress = (event: MouseEvent): void => {
      const target = event.target
      if (!(target instanceof Node)) return
      if (open && root.current !== null && !root.current.contains(target)) {
        setOpenFor(null)
      }
      if (modelOpen && modelRoot.current !== null && !modelRoot.current.contains(target)) {
        setModelOpenFor(null)
      }
    }
    const onKey = (event: KeyboardEvent): void => {
      if (event.key !== 'Escape') return
      if (open) {
        setOpenFor(null)
        chip.current?.focus()
      }
      if (modelOpen) {
        setModelOpenFor(null)
        modelChip.current?.focus()
      }
    }
    document.addEventListener('mousedown', onPress)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onPress)
      document.removeEventListener('keydown', onKey)
    }
  }, [open, modelOpen])

  // The model the registry offers and the reader chose. A registry with no
  // available model cannot hold a conversation, so the composer is off; the
  // chip stays, so that its popover can say why.
  const chosen = signedIn ? selected : null
  const configured = chosen !== null
  const off = !configured || projectId === null
  const chipText = !signedIn
    ? SKILL_TEXT['composer.model.absent']
    : models.kind === 'failed'
      ? MODEL_TEXT.failed
      : models.kind === 'loading'
        ? SKILL_TEXT['composer.model.absent']
        : (chosen?.display_name ?? MODEL_TEXT.none)
  const project = projectId === null ? null : projectName(papers, projectId)
  const shortProject = project === null ? (projectId ?? '') : shortProjectName(project)
  const turns = recorded !== null && recorded.projectId === projectId ? recorded.turns : []
  const refusal =
    refusalFor !== null && refusalFor.projectId === projectId ? refusalFor.message : null
  const jobRunning =
    activeJob !== null &&
    activeJob.projectId === projectId &&
    (activeJob.job.state === 'queued' || activeJob.job.state === 'running')

  const closePopover = (): void => {
    setOpenFor(null)
    chip.current?.focus()
  }

  const closeModelPopover = (): void => {
    setModelOpenFor(null)
    modelChip.current?.focus()
  }

  const send = async (): Promise<void> => {
    const body = text.trim()
    if (body === '') {
      box.current?.focus()
      return
    }
    if (projectId === null) return
    setSending(true)
    setRefusalFor(null)
    // The conversation this probe is about: the one already open, or the one
    // the send opens before the consent ask — the derivation is addressed by
    // the thread's id, so the thread exists before the ask does.
    let about =
      conversation !== null && conversation.projectId === projectId ? conversation.id : null
    try {
      if (about === null) {
        // The question that opens a conversation is its title, so the rail
        // can name it without reading its turns.
        const started = await startConversation({
          project_id: projectId,
          title: body,
          model_id: chosen?.id ?? null,
        })
        about = started.conversation_id
        setConversation({ projectId, id: about })
        told.current?.(about)
      }
      // **The consent comes before the turn.** The approval is spent by the
      // reply the turn asks for, so it is minted, granted and presented with
      // the turn; a workspace that refuses the ask is refused here, and the
      // reader's question is not recorded against a reply nobody may send.
      let approvalId: string | null = null
      if (chosen !== null) {
        approvalId = await authorizeConversationReply(
          about,
          { model_id: chosen.id, text: body },
          new Date(Date.now() + CONVERSATION_APPROVAL_WINDOW_MINUTES * 60_000).toISOString(),
        )
      }
      const turn = await sendConversationMessage(about, {
        text: body,
        model_id: chosen?.id ?? null,
        approval_id: approvalId,
      })
      const prompt = turn.agent_prompt
      const carried =
        prompt.skill_id === null || prompt.skill_display_name === null
          ? null
          : { name: prompt.skill_display_name, version: prompt.skill_version ?? 0 }
      const styleNote =
        carried === null
          ? SKILL_TEXT['composer.withoutSkill']
          : SKILL_TEXT['composer.withSkill'](carried.name, carried.version)
      const readerTurn: Turn = {
        key: turn.reader_message.message_id ?? `${turns.length}`,
        who: 'reader',
        text: turn.reader_message.text ?? body,
        note: null,
      }
      const next: Turn[] = [...turns, readerTurn]
      const job = turn.job ?? null
      if (job !== null) {
        if (job.state === 'succeeded') {
          const reply = job.agent_reply ?? turn.agent_reply
          if (reply !== null) {
            next.push({
              key: reply.message_id ?? `${turns.length + 1}`,
              who: 'agent',
              text: reply.text ?? '',
              note: styleNote,
            })
          }
          setRecorded({ projectId, turns: next })
          setText('')
          setActiveJob(null)
        } else if (job.state === 'failed' || job.state === 'cancelled') {
          next[next.length - 1] = {
            ...readerTurn,
            note:
              refusalNote(job.reply_refusal ?? job.error_reason ?? 'reply_deferred') + styleNote,
          }
          setRecorded({ projectId, turns: next })
          setActiveJob({
            projectId,
            conversationId: about,
            job,
            readerMessageId: readerTurn.key,
            skillName: carried?.name ?? '',
            skillVersion: carried?.version ?? 0,
          })
        } else {
          setRecorded({ projectId, turns: next })
          setActiveJob({
            projectId,
            conversationId: about,
            job,
            readerMessageId: readerTurn.key,
            skillName: carried?.name ?? '',
            skillVersion: carried?.version ?? 0,
          })
        }
      } else if (turn.agent_reply !== null) {
        next.push({
          key: turn.agent_reply.message_id ?? `${turns.length + 1}`,
          who: 'agent',
          text: turn.agent_reply.text ?? '',
          note: styleNote,
        })
        setRecorded({ projectId, turns: next })
        setText('')
      } else {
        // **The refused turn says why, in the reader's words, and keeps the
        // question.** The service recorded it either way; this note is what
        // the reader is shown about the answer that did not come.
        next[next.length - 1] = {
          ...readerTurn,
          note: refusalNote(turn.reply_refusal ?? 'reply_deferred') + styleNote,
        }
        setRecorded({ projectId, turns: next })
      }
    } catch (error: unknown) {
      // The ask was refused, or the send failed: the refusal is drawn under
      // the composer and the question stays in the box for the next try.
      setRefusalFor({ projectId, message: askRefusalNote(error) })
    } finally {
      setSending(false)
    }
  }

  const cancelActiveJob = async (): Promise<void> => {
    if (activeJob === null || cancelling) return
    setCancelling(true)
    try {
      const job = await cancelConversationJob(activeJob.conversationId, activeJob.job.job_id)
      failJob(activeJob, job)
    } catch (error: unknown) {
      setRefusalFor({ projectId: activeJob.projectId, message: describeError(error).message })
    } finally {
      setCancelling(false)
    }
  }

  const retryActiveJob = async (): Promise<void> => {
    if (activeJob === null || retrying || chosen === null) return
    setRetrying(true)
    try {
      const approvalId = await authorizeConversationReply(
        activeJob.conversationId,
        { model_id: chosen.id, text: activeJob.job.text ?? '' },
        new Date(Date.now() + CONVERSATION_APPROVAL_WINDOW_MINUTES * 60_000).toISOString(),
      )
      const job = await retryConversationJob(activeJob.conversationId, activeJob.job.job_id, {
        approval_id: approvalId,
        model_id: chosen.id,
      })
      setRecorded((previous) => {
        if (previous === null || previous.projectId !== activeJob.projectId) return previous
        return {
          ...previous,
          turns: previous.turns.map((turn) =>
            turn.key === activeJob.readerMessageId ? { ...turn, note: null } : turn,
          ),
        }
      })
      if (job.state === 'succeeded') {
        completeJob(activeJob, job)
      } else if (job.state === 'failed' || job.state === 'cancelled') {
        failJob(activeJob, job)
      } else {
        setActiveJob({ ...activeJob, job })
      }
    } catch (error: unknown) {
      setRefusalFor({ projectId: activeJob.projectId, message: askRefusalNote(error) })
    } finally {
      setRetrying(false)
    }
  }

  return (
    <>
      <div className={off ? 'skills-composer skills-composer--off' : 'skills-composer'}>
        <textarea
          ref={box}
          className="skills-composer__input"
          placeholder={SKILL_TEXT['composer.placeholder']}
          value={text}
          disabled={off}
          onChange={(event) => {
            setText(event.target.value)
          }}
        />
        <div className="skills-composer__row">
          {project === null ? null : (
            <span className="skills-chip skills-chip--accent">{shortProject}</span>
          )}
          <span className="skills-composer__spacer" />
          <div className="skills-composer__style" ref={root}>
            <button
              type="button"
              ref={chip}
              className={roundSkill === null ? 'skills-chip' : 'skills-chip skills-chip--style'}
              aria-haspopup="true"
              aria-expanded={open}
              aria-label={SKILL_TEXT['composer.styleLabel']}
              disabled={writing || list.kind !== 'ready' || round === null}
              onClick={() => {
                setModelOpenFor(null)
                setOpenFor(open ? null : projectId)
              }}
            >
              <Icon name="pen" />
              {roundSkill === null
                ? SKILL_TEXT['composer.style']
                : SKILL_TEXT['composer.styleWith'](roundSkill.name)}
            </button>
            {open ? (
              <div ref={stylePopover} className="skills-popover" data-placement="end">
                <h3 className="skills-popover__title">{SKILL_TEXT['picker.title']}</h3>
                <StylePicker onChosen={closePopover} />
                <p className="skills-popover__foot">{SKILL_TEXT['picker.actsOn'](shortProject)}</p>
              </div>
            ) : null}
          </div>
          <div className="skills-composer__style" ref={modelRoot}>
            <button
              type="button"
              ref={modelChip}
              className={configured ? 'skills-chip skills-chip--soft' : 'skills-chip'}
              aria-haspopup="true"
              aria-expanded={modelOpen}
              aria-label={MODEL_TEXT.chipLabel}
              disabled={!signedIn || models.kind !== 'ready'}
              onClick={() => {
                setOpenFor(null)
                setModelOpenFor(modelOpen ? null : projectId)
              }}
            >
              {chipText}
            </button>
            {modelOpen ? (
              <div ref={modelPopover} className="skills-popover" data-placement="end">
                <h3 className="skills-popover__title">{MODEL_TEXT.title}</h3>
                <ModelPicker onChosen={closeModelPopover} />
              </div>
            ) : null}
          </div>
          <button
            type="button"
            className="skills-btn skills-btn--primary"
            disabled={off || sending || jobRunning}
            onClick={() => {
              void send()
            }}
          >
            <Icon name="send" />
            {sending ? SKILL_TEXT['composer.sending'] : SKILL_TEXT['composer.send']}
          </button>
        </div>
        <p className="skills-composer__note">
          <Icon name="shield" />
          {SKILL_TEXT['composer.note']}
        </p>
      </div>
      {refusal === null ? null : (
        <p className="skills-refusal" role="alert">
          {refusal}
        </p>
      )}
      {activeJob !== null && activeJob.projectId === projectId ? (
        <div className="skills-job" role="status">
          <p className="skills-job__text">
            {activeJob.job.state === 'failed'
              ? SKILL_TEXT['composer.job.failed']
              : activeJob.job.state === 'cancelled'
                ? SKILL_TEXT['composer.job.cancelled']
                : `${SKILL_TEXT['composer.job.running']} ${SKILL_TEXT['composer.job.elapsed'](
                    Math.max(0, Math.floor((activeJob.job.elapsed_ms ?? 0) / 1000)),
                  )}`}
          </p>
          <div className="skills-job__actions">
            {activeJob.job.state === 'queued' || activeJob.job.state === 'running' ? (
              <button
                type="button"
                className="skills-btn"
                disabled={cancelling}
                onClick={() => {
                  void cancelActiveJob()
                }}
              >
                {cancelling
                  ? SKILL_TEXT['composer.job.cancelling']
                  : SKILL_TEXT['composer.job.cancel']}
              </button>
            ) : null}
            {activeJob.job.state === 'failed' || activeJob.job.state === 'cancelled' ? (
              <button
                type="button"
                className="skills-btn"
                disabled={retrying || chosen === null}
                onClick={() => {
                  void retryActiveJob()
                }}
              >
                {retrying ? SKILL_TEXT['composer.job.retrying'] : SKILL_TEXT['composer.job.retry']}
              </button>
            ) : null}
          </div>
        </div>
      ) : null}
      {turns.map((turn) => (
        <div className="skills-turn" key={turn.key}>
          <p className="skills-turn__who">
            {turn.who === 'agent' ? SKILL_TEXT['composer.agent'] : SKILL_TEXT['composer.you']}
          </p>
          <p className="skills-turn__text">{turn.text}</p>
          {turn.note === null ? null : <p className="skills-turn__note">{turn.note}</p>}
        </div>
      ))}
    </>
  )
}
