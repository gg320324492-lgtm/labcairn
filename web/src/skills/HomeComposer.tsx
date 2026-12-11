/**
 * The home's composer, and the style chip the picker hangs from.
 *
 * **This is the chip's host, not the home's redesign.** The home's own
 * design is the owner's open question; what is here is the smallest real
 * composer the chip can sit in, drawn in the approved Skills prototype's
 * language: a question, the project it is about, the style chip, the model
 * chip, and a send.
 *
 * **Every part of it is the service's answer.** The model chip is
 * `GET /agent/configuration`; a send opens a conversation about the frame's
 * current project (`POST /conversations`) and records the reader's turn
 * (`POST /conversations/{id}/messages`). The transport to a model is not
 * built, so the turn's own answer says the reply is deferred, and the turn
 * carries the prompt the agent would read — which is where the chip's
 * selection becomes visible: the prompt names the style the round selected,
 * or says it carries none.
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
 */

import { useEffect, useRef, useState } from 'react'
import type { JSX } from 'react'

import { Icon } from '../accounts/Icons'
import { describeError } from '../api/client'
import type { AgentConfiguration } from '../api/generated'
import { readAgentConfiguration, sendConversationMessage, startConversation } from './api'
import { SKILL_TEXT, shortProjectName } from './copy'
import { useSkills } from './SkillsContext'
import type { PapersState } from './SkillsContext'
import { StylePicker } from './StylePicker'

/** One turn this page recorded: the reader's words and what the prompt carried. */
interface Turn {
  readonly key: string
  readonly text: string
  readonly skill: { readonly name: string; readonly version: number } | null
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

export function HomeComposer(): JSX.Element {
  const { signedIn, round, roundSkill, list, papers, writing } = useSkills()
  const [text, setText] = useState('')
  const [model, setModel] = useState<AgentConfiguration | null>(null)
  const [conversation, setConversation] = useState<{ projectId: string; id: string } | null>(null)
  const [recorded, setRecorded] = useState<{
    projectId: string
    turns: readonly Turn[]
  } | null>(null)
  const [refusalFor, setRefusalFor] = useState<{ projectId: string; message: string } | null>(null)
  const [openFor, setOpenFor] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  const chip = useRef<HTMLButtonElement | null>(null)
  const box = useRef<HTMLTextAreaElement | null>(null)
  const root = useRef<HTMLDivElement | null>(null)
  const projectId = round?.projectId ?? null

  // Whether a model is configured. A workspace without one cannot hold a
  // conversation, so the composer is off and says so on the chip.
  useEffect(() => {
    if (!signedIn) return undefined
    let live = true
    readAgentConfiguration()
      .then((answer) => {
        if (live) setModel(answer)
      })
      .catch(() => {
        if (live) setModel(null)
      })
    return () => {
      live = false
    }
  }, [signedIn])

  const open = projectId !== null && openFor === projectId

  // The popover has no close button: a press outside it puts it away, and
  // Escape puts it away and returns the focus to the chip.
  useEffect(() => {
    if (!open) return undefined
    const onPress = (event: MouseEvent): void => {
      const target = event.target
      if (root.current !== null && target instanceof Node && !root.current.contains(target)) {
        setOpenFor(null)
      }
    }
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') {
        setOpenFor(null)
        chip.current?.focus()
      }
    }
    document.addEventListener('mousedown', onPress)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onPress)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const configuration = signedIn ? model : null
  const configured = configuration?.configured === true
  const off = !configured || projectId === null
  const project = projectId === null ? null : projectName(papers, projectId)
  const shortProject = project === null ? (projectId ?? '') : shortProjectName(project)
  const turns = recorded !== null && recorded.projectId === projectId ? recorded.turns : []
  const refusal =
    refusalFor !== null && refusalFor.projectId === projectId ? refusalFor.message : null

  const closePopover = (): void => {
    setOpenFor(null)
    chip.current?.focus()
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
        const started = await startConversation({ project_id: projectId })
        id = started.conversation_id
        setConversation({ projectId, id })
      }
      const turn = await sendConversationMessage(id, { text: body })
      const prompt = turn.agent_prompt
      const recordedTurn: Turn = {
        key: turn.reader_message.message_id ?? `${turns.length}`,
        text: turn.reader_message.text ?? body,
        skill:
          prompt.skill_id === null || prompt.skill_display_name === null
            ? null
            : { name: prompt.skill_display_name, version: prompt.skill_version ?? 0 },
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
    <div className="home__composer">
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
          <span className={configured ? 'skills-chip skills-chip--soft' : 'skills-chip'}>
            {configured ? SKILL_TEXT['composer.model.ready'] : SKILL_TEXT['composer.model.absent']}
          </span>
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
          <p className="skills-turn__who">{SKILL_TEXT['composer.you']}</p>
          <p className="skills-turn__text">{turn.text}</p>
          <p className="skills-turn__note">
            {SKILL_TEXT['composer.deferred']}
            {turn.skill === null
              ? SKILL_TEXT['composer.withoutSkill']
              : SKILL_TEXT['composer.withSkill'](turn.skill.name, turn.skill.version)}
          </p>
        </div>
      ))}
    </div>
  )
}
