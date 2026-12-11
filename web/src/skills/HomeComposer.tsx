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
 * `model_id`. The transport to a model is not built, so the turn's own
 * answer says the reply is deferred, and the turn carries the prompt the
 * agent would read — which is where the chip's selection becomes visible:
 * the prompt names the style the round selected, or says it carries none.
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
 * carries: that the reply is deferred, and the style the prompt carried. A
 * turn read back says only what was said, because the service's read does
 * not carry the prompt that produced it.
 */

import { useEffect, useRef, useState } from 'react'
import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import { describeError } from '../api/client'
import type { ConversationMessage } from '../api/generated'
import { MODEL_TEXT } from '../models/copy'
import { ModelPicker } from '../models/ModelPicker'
import { useModels } from '../models/ModelsContext'
import { readConversation, sendConversationMessage, startConversation } from './api'
import { SKILL_TEXT, shortProjectName } from './copy'
import { useSkills } from './SkillsContext'
import type { PapersState } from './SkillsContext'
import { StylePicker } from './StylePicker'

/** One turn this page shows: who said it, the words, and what this page can add. */
interface Turn {
  readonly key: string
  readonly who: 'reader' | 'agent'
  readonly text: string
  /** What this page can say about the turn; `null` for a turn read back. */
  readonly note: string | null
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
    if (card !== undefined) return card.title ?? card.subject_pseudonym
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
  const chip = useRef<HTMLButtonElement | null>(null)
  const modelChip = useRef<HTMLButtonElement | null>(null)
  const box = useRef<HTMLTextAreaElement | null>(null)
  const root = useRef<HTMLDivElement | null>(null)
  const modelRoot = useRef<HTMLDivElement | null>(null)
  /** The frame's listener, without making a read depend on who is listening. */
  const told = useRef(onConversation)
  const projectId = round?.projectId ?? null

  useEffect(() => {
    told.current = onConversation
  })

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
        setRecorded({ projectId, turns: turnsOf(answer.messages) })
        setRefusalFor(null)
        told.current?.(answer.conversation_id)
      })
      .catch((error: unknown) => {
        if (live) setRefusalFor({ projectId, message: describeError(error).message })
      })
    return () => {
      live = false
    }
  }, [openedId, projectId])

  const open = projectId !== null && openFor === projectId
  const modelOpen = projectId !== null && modelOpenFor === projectId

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
    try {
      let id =
        conversation !== null && conversation.projectId === projectId ? conversation.id : null
      if (id === null) {
        // The question that opens a conversation is its title, so the rail
        // can name it without reading its turns.
        const started = await startConversation({
          project_id: projectId,
          title: body,
          model_id: chosen?.id ?? null,
        })
        id = started.conversation_id
        setConversation({ projectId, id })
        told.current?.(id)
      }
      const turn = await sendConversationMessage(id, { text: body, model_id: chosen?.id ?? null })
      const prompt = turn.agent_prompt
      const carried =
        prompt.skill_id === null || prompt.skill_display_name === null
          ? null
          : { name: prompt.skill_display_name, version: prompt.skill_version ?? 0 }
      const recordedTurn: Turn = {
        key: turn.reader_message.message_id ?? `${turns.length}`,
        who: 'reader',
        text: turn.reader_message.text ?? body,
        note:
          SKILL_TEXT['composer.deferred'] +
          (carried === null
            ? SKILL_TEXT['composer.withoutSkill']
            : SKILL_TEXT['composer.withSkill'](carried.name, carried.version)),
      }
      setRecorded({
        projectId,
        turns: [...turns, recordedTurn],
      })
      setText('')
    } catch (error: unknown) {
      setRefusalFor({ projectId, message: describeError(error).message })
    } finally {
      setSending(false)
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
              <div className="skills-popover">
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
              <div className="skills-popover skills-popover--end">
                <h3 className="skills-popover__title">{MODEL_TEXT.title}</h3>
                <ModelPicker onChosen={closeModelPopover} />
              </div>
            ) : null}
          </div>
          <button
            type="button"
            className="skills-btn skills-btn--primary"
            disabled={off || sending}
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
