/**
 * 导入文稿 — bring a manuscript in.
 *
 * **The one subject is the files and what happened to them; the one action is
 * 选择文件….** (ui-spec §4.2) The screen draws the design's three steps —
 * 拷入工作区 → 解析批注 → 定位意见 — as steps, because a file is not in the
 * workspace until the first of them has happened. They are drawn side by
 * side, under the phase's eyebrow, as the approved design draws them.
 *
 * **The copy is the shell's, and the page asks for it with one call.**
 * `window.labcairnShell.importManuscript()` takes no arguments: the system
 * dialog is the input, so the page never names a path. The reply is a closed
 * shape of names and codes (`shell/src/preload.cjs`), and the screen says in
 * words what the reply says — which file landed under which name, and why a
 * file did not land.
 *
 * **What this screen does not claim.** Only the first step is this page's to
 * report. 解析批注 and 定位意见 are the local service's, and nothing on this
 * screen reads their result, so they are drawn as what they do and where they
 * read from, never as done. The page says so.
 *
 * **When the bridge is not there** — a plain browser, or a test — the screen
 * says that in words and the button is disabled. A button that opened nothing
 * would be a promise the page cannot keep.
 */

import { useCallback, useId, useState } from 'react'
import type { JSX, ReactNode } from 'react'

import { Icon } from '../accounts/Icons'
import { cx } from '../app/classNames'
import { TEXT } from '../app/strings'

/** How an import ended. The vocabulary is the bridge's own, closed. */
export type ImportStatus = 'imported' | 'partial' | 'refused' | 'canceled'

/** Why one file was not copied. */
export type FileRefusalReason =
  | 'unsupported-extension'
  | 'source-missing'
  | 'not-a-file'
  | 'too-large'
  | 'outside-source-root'
  | 'name-exhausted'
  | 'copy-failed'
  | 'unknown'

/** Why the bridge refused the whole call. */
export type ImportRefusal =
  | 'arguments'
  | 'origin'
  | 'workspace-unavailable'
  | 'workspace-config-unreadable'
  | 'source-root-missing'
  | 'source-root-outside-workspace'
  | 'dialog-failed'
  | 'invalid-response'
  | 'ipc-failed'

/** A file that is in the source root now. */
export interface ImportedFile {
  /** The name the file was chosen under. */
  readonly name: string
  /** The name it has in the source root. */
  readonly targetName: string
  /** Whether a same-named file was already there. */
  readonly renamed: boolean
}

/** A file that was not copied, and the code that says why. */
export interface RefusedFile {
  readonly name: string
  readonly reason: FileRefusalReason
}

/** What the bridge answers with. */
export interface ImportSummary {
  readonly status: ImportStatus
  readonly imported: readonly ImportedFile[]
  readonly refused: readonly RefusedFile[]
  readonly refusal?: ImportRefusal
}

/** The one function the shell exposes to this page. */
interface LabCairnShell {
  readonly importManuscript: () => Promise<ImportSummary>
}

declare global {
  interface Window {
    labcairnShell?: LabCairnShell
  }
}

/** What the screen knows about the import so far. */
type ImportState =
  | { readonly kind: 'idle' }
  | { readonly kind: 'choosing' }
  | { readonly kind: 'answered'; readonly summary: ImportSummary }
  | { readonly kind: 'unanswered' }

/** How a step stands, as the word the step is drawn with. */
type StepState = 'waiting' | 'working' | 'done' | 'canceled' | 'refused' | 'service'

/**
 * The bridge, when this page is running inside the application.
 *
 * It is read on every render rather than once: the shell's preload runs
 * before the page's own script, so a bridge that exists is there by the first
 * render, and a page that is not inside the shell never gets one.
 */
function shellBridge(): LabCairnShell | null {
  const shell = window.labcairnShell
  return typeof shell?.importManuscript === 'function' ? shell : null
}

/** The sentence for a per-file refusal code. */
function fileReason(reason: string): string {
  return TEXT.import.fileReasons[reason as FileRefusalReason] ?? TEXT.import.unrecognised(reason)
}

/** The sentence for a refusal of the whole call. */
function bridgeReason(reason: string): string {
  return TEXT.import.bridgeRefusals[reason as ImportRefusal] ?? TEXT.import.unrecognised(reason)
}

/** How the first step stands, from what the bridge has answered so far. */
function copyState(state: ImportState): StepState {
  switch (state.kind) {
    case 'idle':
      return 'waiting'
    case 'choosing':
      return 'working'
    case 'unanswered':
      return 'refused'
    case 'answered': {
      if (state.summary.imported.length > 0) return 'done'
      if (state.summary.status === 'canceled') return 'canceled'
      return 'refused'
    }
  }
}

/** One step of the three, drawn as a step. */
function Step(props: {
  readonly index: number
  readonly name: string
  readonly does: string
  readonly where: string
  readonly state: StepState
  readonly children?: ReactNode
}): JSX.Element {
  return (
    <li className={cx('import__step', `import__step--${props.state}`)}>
      <p className="import__step-head">
        <span className="import__step-number" aria-hidden="true">
          {props.index}
        </span>
        <span className="import__step-name">{props.name}</span>
        <span className="import__step-state">{TEXT.import.state[props.state]}</span>
      </p>
      <p className="import__step-does">{props.does}</p>
      {props.where === '' ? null : <p className="import__step-where">{props.where}</p>}
      {props.children}
    </li>
  )
}

export function ImportView({ children }: { readonly children?: ReactNode }): JSX.Element {
  const [state, setState] = useState<ImportState>({ kind: 'idle' })
  const titleId = useId()
  const bridge = shellBridge()

  const choose = useCallback((): void => {
    if (bridge === null) return
    setState({ kind: 'choosing' })
    // The call is nullary by contract, so it is written with no argument
    // list: an argument here would be a path the page chose, and the bridge
    // refuses one (`arguments`).
    void bridge.importManuscript().then(
      (summary) => {
        setState({ kind: 'answered', summary })
      },
      () => {
        // The bridge answers a failed channel with the `ipc-failed` refusal;
        // a promise that rejects is the same thing said another way.
        setState({ kind: 'unanswered' })
      },
    )
  }, [bridge])

  const summary = state.kind === 'answered' ? state.summary : null
  const copied = summary?.imported ?? []
  const copy = copyState(state)

  // Where the files are, as the screen can honestly say it: the bridge
  // returns the name a file has in the source root, and the root itself is
  // the workspace's own, so the screen names it rather than a path it was
  // not given. Before anything is copied there is no place to name, and the
  // word beside the step already says it is waiting, so the sentence is
  // drawn only once a file has landed.
  const copyWhere = copied.length > 0 ? TEXT.import.whereCopied : ''
  const parseWhere =
    copied.length > 0
      ? TEXT.import.whereToRead(copied.map((file) => file.targetName).join('、'))
      : ''

  return (
    <section className="import" aria-labelledby={titleId}>
      <header className="import__head">
        <p className="import__eyebrow">{TEXT.import.eyebrow}</p>
        <h1 className="import__title" id={titleId}>
          {TEXT.import.title}
        </h1>
        <p className="import__lead">{TEXT.import.lead}</p>
      </header>

      <div className="import__choose">
        <button
          className="button import__choose-button"
          type="button"
          disabled={bridge === null || state.kind === 'choosing'}
          onClick={choose}
        >
          <Icon name="file" />
          {state.kind === 'choosing' ? TEXT.import.choosing : TEXT.import.choose}
        </button>
        <p className="import__types">{TEXT.import.types}</p>
      </div>

      {bridge === null ? (
        <p className="import__notice" role="status">
          {TEXT.import.bridgeAbsent}
        </p>
      ) : null}

      {children}

      <ol className="import__steps" aria-label={TEXT.import.stepsLabel}>
        <Step
          index={1}
          name={TEXT.import.steps.copy.name}
          does={TEXT.import.steps.copy.does}
          where={copyWhere}
          state={copy}
        >
          {summary !== null ? <ImportOutcome summary={summary} /> : null}
          {state.kind === 'unanswered' ? (
            <div className="import__outcome">
              <p className="import__result import__result--refusal" role="alert">
                {TEXT.import.bridgeRefused}
                {TEXT.import.bridgeRefusals['ipc-failed']}
              </p>
            </div>
          ) : null}
        </Step>
        <Step
          index={2}
          name={TEXT.import.steps.parse.name}
          does={TEXT.import.steps.parse.does}
          where={parseWhere}
          state="service"
        />
        <Step
          index={3}
          name={TEXT.import.steps.locate.name}
          does={TEXT.import.steps.locate.does}
          where={parseWhere}
          state="service"
        />
      </ol>

      <p className="import__note">{TEXT.import.serviceSteps}</p>
    </section>
  )
}

/** What the bridge answered: the files that landed, and the ones that did not. */
function ImportOutcome(props: { readonly summary: ImportSummary }): JSX.Element {
  const { summary } = props
  const copied = summary.imported
  const refused = summary.refused
  const refusal = summary.refusal
  const isRefusal = refusal !== undefined || (refused.length > 0 && copied.length === 0)

  // One sentence says what happened; the lists name the files.
  let sentence: string
  if (copied.length > 0) {
    sentence =
      refused.length > 0
        ? TEXT.import.copiedSome(copied.length, refused.length)
        : TEXT.import.copied(copied.length)
  } else if (refused.length > 0) {
    sentence = TEXT.import.copiedNone
  } else if (summary.status === 'canceled') {
    sentence = TEXT.import.canceled
  } else if (refusal !== undefined) {
    sentence = TEXT.import.bridgeRefused
  } else {
    sentence = TEXT.import.unrecognised(summary.status)
  }

  return (
    <div className="import__outcome">
      <p
        className={cx('import__result', isRefusal && 'import__result--refusal')}
        role={isRefusal ? 'alert' : 'status'}
      >
        {sentence}
        {refusal !== undefined ? bridgeReason(refusal) : null}
      </p>

      {copied.length > 0 ? (
        <ul className="import__files">
          {copied.map((file) => (
            <li
              className={cx('import__file', file.renamed && 'import__file--renamed')}
              key={`${file.name}→${file.targetName}`}
            >
              {file.renamed ? TEXT.import.renamed(file.name, file.targetName) : file.targetName}
            </li>
          ))}
        </ul>
      ) : null}

      {refused.length > 0 ? (
        <ul className="import__refusals">
          {refused.map((file, index) => (
            <li className="import__refusal" key={`${file.name}#${index}`}>
              <span className="import__refusal-name">{file.name}</span>
              <span className="import__refusal-reason">{fileReason(file.reason)}</span>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  )
}
