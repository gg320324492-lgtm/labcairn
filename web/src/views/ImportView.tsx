/**
 * 导入文稿 — bring a manuscript in.
 *
 * **The browser uploads the file to the service's import state machine.**
 * The page used to ask the desktop shell to copy a file into a local
 * directory, which the hosted service never read and a plain browser could
 * not do at all. The file now travels to `POST /imports` as base64, the
 * service copies it into the workspace's own source root and records the
 * task, project, version, comments and review round, and the page draws the
 * persisted job's steps.
 *
 * **What the screen shows before the upload.** The service's own answer to
 * `GET /imports/context` names the workspace path, the source root, the
 * target path and the project name. The reader sees all four, and the file
 * list, before pressing 开始导入.
 *
 * **What it says when there is no desktop shell.** The browser upload still
 * works; the screen also names the CLI command (`labcairn import <file>`) as
 * the continue path for a person who prefers the terminal.
 *
 * **The workbench layout.** The screen is the three-column workbench the
 * owner confirmed: a flow rail and workspace context at the left, a stage and
 * content column in the middle, and an action and summary inspector at the
 * right. The stage names the conclusion, the content holds the file, form,
 * location and evidence, and the inspector holds the one primary action, the
 * summary and the next step. A failed summary carries the Chinese sentence;
 * the raw service error is drawn only when the technical-details disclosure
 * is open, and Escape closes it and returns the focus to its trigger.
 */

import { useCallback, useEffect, useId, useRef, useState } from 'react'
import type { ChangeEvent, JSX, ReactNode } from 'react'

import { Icon } from '../accounts/Icons'
import type { IconName } from '../accounts/Icons'
import { ApiRefusal, api, describeError } from '../api/client'
import type { ImportContext, ImportJob, ImportList, ImportStep } from '../api/generated'
import { API_PATHS } from '../api/paths'
import { cx } from '../app/classNames'
import { TEXT } from '../app/strings'
import { useEscape } from '../app/useEscape'

/** One of the three overview steps' states. */
type OverviewState = 'waiting' | 'working' | 'done' | 'refused' | 'service' | 'canceled'

/** One of the four flow-rail steps' states. */
type FlowState = 'waiting' | 'current' | 'done' | 'failed'

/** One of the four flow-rail steps. */
interface FlowEntry {
  readonly name: string
  readonly state: FlowState
  readonly note: string
}

/** The surface tone the stage and chips are drawn in. */
type StageTone = 'neutral' | 'info' | 'ok' | 'danger'

/** The file badge family a chosen name belongs to. */
type FileKind = 'docx' | 'pptx' | 'xlsx' | 'md' | 'pdf' | 'generic'

/** The copy feedback one control carries after a press. */
interface CopyFeedback {
  readonly key: string
  readonly ok: boolean
}

/**
 * The three overview steps, read from the job's own step rows when there is
 * one. The overview used to say the copy was refused on every failure and
 * the service would finish the rest, which contradicted the eight recorded
 * steps beneath it; with a job in hand each overview step mirrors the steps
 * it stands for, and a failed ingest is a refused parse rather than a
 * finished copy.
 */
function overviewStates(
  job: ImportJob | null,
  phase: Phase,
): readonly [OverviewState, OverviewState, OverviewState] {
  if (job === null || job.steps.length === 0) {
    if (phase === 'done') return ['done', 'done', 'done']
    if (phase === 'uploading') return ['working', 'service', 'service']
    if (phase === 'failed') return ['refused', 'service', 'service']
    return ['waiting', 'service', 'service']
  }
  const states = new Map(job.steps.map((step) => [step.name, step.state ?? 'pending']))
  const stateOf = (names: readonly string[]): OverviewState => {
    const held = names.map((name) => states.get(name) ?? 'pending')
    if (held.some((state) => state === 'failed')) return 'refused'
    if (held.every((state) => state === 'succeeded')) return 'done'
    if (held.some((state) => state === 'running')) return 'working'
    return 'waiting'
  }
  return [stateOf(['copy']), stateOf(['ingest', 'extract']), stateOf(['locate'])]
}

/** The shell bridge, when the page is running inside the desktop app. */
interface LabCairnShell {
  readonly importManuscript?: () => Promise<unknown>
}

declare global {
  interface Window {
    labcairnShell?: LabCairnShell
  }
}

/** What the screen knows about the import so far. */
type Phase = 'idle' | 'preview' | 'uploading' | 'done' | 'failed'

/** Why a file chosen in the preview cannot be submitted. */
type ImportProblem = 'import_unsupported_file' | 'import_empty' | 'import_too_large'

/** The extensions and size ceiling the import accepts when no context answered yet. */
const DEFAULT_SUPPORTED_EXTENSIONS = ['.docx', '.pptx', '.xlsx', '.md', '.pdf'] as const
const DEFAULT_MAX_SOURCE_BYTES = 96_000_000

/** The file the reader chose, kept in memory for the retry. */
interface SelectedFile {
  readonly file: File
  readonly name: string
  readonly size: number
  readonly problem: ImportProblem | null
}

/** The extension of a chosen file name, lower-cased, or the empty string. */
function extensionOf(name: string): string {
  const dot = name.lastIndexOf('.')
  return dot > 0 ? name.slice(dot).toLowerCase() : ''
}

/** The file-badge family a name belongs to. */
function fileKindOf(name: string): FileKind {
  const extension = extensionOf(name)
  if (extension === '.docx' || extension === '.doc') return 'docx'
  if (extension === '.pptx' || extension === '.ppt') return 'pptx'
  if (extension === '.xlsx' || extension === '.xls') return 'xlsx'
  if (extension === '.md' || extension === '.markdown') return 'md'
  if (extension === '.pdf') return 'pdf'
  return 'generic'
}

/** The Chinese type word for a file name. */
function fileTypeWord(name: string): string {
  return TEXT.import.fileTypes[fileKindOf(name)]
}

/** The short extension badge a file name carries. */
function fileBadge(name: string): string {
  const extension = extensionOf(name)
  return extension === '' ? 'FILE' : extension.slice(1).toUpperCase()
}

/** The stage title for a validation problem. */
function problemTitle(problem: ImportProblem): string {
  return TEXT.import.problemTitles[problem]
}

/** The chip word for a validation problem. */
function problemChip(problem: ImportProblem): string {
  return TEXT.import.problemChips[problem]
}

/**
 * Whether the preview can accept this file before its bytes are uploaded.
 *
 * The service refuses an unsupported extension, an empty file and an
 * oversized file at the upload door; checking the same rules in the preview
 * lets the reader see a friendly reason and keeps the upload button disabled
 * instead of waiting for the request to be refused.
 */
function precheckFile(file: File, context: ImportContext | null): ImportProblem | null {
  const supported = (context?.supported_extensions ?? DEFAULT_SUPPORTED_EXTENSIONS).map(
    (extension) => extension.toLowerCase(),
  )
  const extension = extensionOf(file.name)
  if (extension === '' || !supported.includes(extension)) return 'import_unsupported_file'
  if (file.size === 0) return 'import_empty'
  const ceiling = context?.max_source_bytes ?? DEFAULT_MAX_SOURCE_BYTES
  if (file.size > ceiling) return 'import_too_large'
  return null
}

/** The interface's sentence for a service import refusal code, when one is known. */
function importProblemText(code: string | null | undefined): string | null {
  if (code === null || code === undefined) return null
  const known = TEXT.import.problems[code as keyof typeof TEXT.import.problems]
  return known ?? null
}

/** The sentence an upload failure shows: mapped for known import refusals, raw otherwise. */
function uploadFailureText(failure: unknown): string {
  if (failure instanceof ApiRefusal) {
    const mapped = importProblemText(failure.reason)
    if (mapped !== null) return mapped
  }
  return describeError(failure).message
}

/** The sentence a failed job shows: a known import code is mapped before the raw detail. */
function jobFailureText(job: ImportJob): string | null {
  const mapped = importProblemText(job.error_code)
  if (mapped !== null) return mapped
  return job.error_message ?? null
}

/** The bridge, when this page is running inside the application. */
function shellBridge(): LabCairnShell | null {
  const shell = window.labcairnShell
  return typeof shell?.importManuscript === 'function' ? shell : null
}

/** Encode bytes as base64 without spreading a huge array into one call. */
function toBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer)
  let binary = ''
  const chunk = 0x8000
  for (let index = 0; index < bytes.length; index += chunk) {
    binary += String.fromCharCode(...bytes.subarray(index, index + chunk))
  }
  return btoa(binary)
}

/** The SHA-256 digest of the chosen bytes, when Web Crypto is available. */
function sha256Hex(buffer: ArrayBuffer): Promise<string | null> {
  const subtle = globalThis.crypto?.subtle
  if (subtle === undefined) return Promise.resolve(null)
  return subtle.digest('SHA-256', buffer).then(
    (digest) => {
      let hex = ''
      for (const byte of new Uint8Array(digest)) {
        hex += byte.toString(16).padStart(2, '0')
      }
      return hex
    },
    () => null,
  )
}

/** The project name a chosen filename suggests before the context answers. */
function fileStem(name: string): string {
  return name.replace(/\.[^.]+$/, '')
}

/** The key the import result page remembers its job under. */
const IMPORT_RESULT_KEY = 'labcairn.import-result'

/** The persisted reference that keeps a result page on its own job across reloads. */
interface ImportResultReference {
  readonly importId: string
  readonly workspaceId: string | null
  readonly duplicate: boolean
}

/**
 * The result page's job reference, when the browser remembers one.
 *
 * **A reload is the same result page.** The listing names the newest job,
 * which is a later failure when a duplicate upload returned an earlier
 * success; the result reference keeps the page on the job whose result it
 * was drawing, including the duplicate flag the service answers only on the
 * duplicate request itself.
 */
function rememberedImportResult(): ImportResultReference | null {
  try {
    const raw = window.localStorage.getItem(IMPORT_RESULT_KEY)
    if (raw === null) return null
    const record = JSON.parse(raw) as Record<string, unknown>
    if (typeof record.importId !== 'string' || record.importId === '') return null
    return {
      importId: record.importId,
      workspaceId: typeof record.workspaceId === 'string' ? record.workspaceId : null,
      duplicate: record.duplicate === true,
    }
  } catch {
    return null
  }
}

/** Remember the result job this page is drawing, for its own reload. */
function rememberImportResult(job: ImportJob, workspaceId: string | null): void {
  try {
    const reference: ImportResultReference = {
      importId: job.import_id,
      workspaceId,
      duplicate: job.duplicate === true,
    }
    window.localStorage.setItem(IMPORT_RESULT_KEY, JSON.stringify(reference))
  } catch {
    // A browser without storage still draws the result for this mount.
  }
}

/** One import job's address, narrowed to the screen's workspace when one is open. */
function importJobPath(importId: string, workspaceId: string | null): string {
  const path = API_PATHS.importJob.replace('{import_id}', encodeURIComponent(importId))
  if (workspaceId === null || workspaceId === '') return path
  return `${path}?${new URLSearchParams({ workspace_id: workspaceId }).toString()}`
}

/** The Chinese word for one job state. */
function jobStateWord(state: ImportJob['state']): string {
  return TEXT.import.jobState[state] ?? TEXT.import.jobState.failed
}

/** The Chinese word for one step state. */
function stepStateWord(state: ImportStep['state']): string {
  return TEXT.import.stepState[state ?? 'pending'] ?? TEXT.import.stepState.pending
}

/** The Chinese name for one step. */
function stepName(name: string): string {
  return TEXT.import.jobSteps[name as keyof typeof TEXT.import.jobSteps] ?? name
}

/** The explicit gap a finished job carries, or null when there is none. */
function noticeOf(job: ImportJob): string | null {
  if (job.notice === null || job.notice === undefined) return null
  return (
    TEXT.import.notices[job.notice as keyof typeof TEXT.import.notices] ??
    TEXT.import.notices.unsupported_source
  )
}

/** The remedy for a workspace that is not ready. */
function remedyOf(context: ImportContext | null): string {
  if (context === null) return TEXT.import.remedyUnknown
  if (context.remedy === 'workspace_missing') return TEXT.import.remedies.workspace_missing
  if (context.remedy === 'workspace_not_initialised') {
    return TEXT.import.remedies.workspace_not_initialised
  }
  return TEXT.import.remedyUnknown
}

/** The diagnostic id an error carries, when it carries one. */
function diagnosticOf(error: unknown): string | null {
  if (error instanceof ApiRefusal && error.diagnosticId !== null) {
    return error.diagnosticId
  }
  return null
}

/** The flow-rail steps for the current screen state. */
function flowEntries(input: {
  readonly selected: SelectedFile | null
  readonly phase: Phase
  readonly job: ImportJob | null
  readonly busy: boolean
}): readonly FlowEntry[] {
  const { selected, phase, job, busy } = input
  const problem = selected?.problem ?? null
  const done = job?.state === 'succeeded' || phase === 'done'
  const failedStep =
    job?.state === 'failed' ? job.steps.find((step) => step.state === 'failed') : undefined
  const failedWord = failedStep === undefined ? null : stepName(failedStep.name)
  const started = selected !== null || phase === 'uploading' || phase === 'failed' || job !== null

  const step1: FlowState = started ? 'done' : 'current'
  let step2: FlowState = 'waiting'
  if (problem !== null) step2 = 'failed'
  else if (phase === 'uploading' || phase === 'failed' || job !== null || done) {
    step2 = 'done'
  } else if (selected !== null) step2 = 'current'

  let step3: FlowState = 'waiting'
  let step3Note: string = TEXT.import.flowStates.waiting
  if (done) {
    step3 = 'done'
    step3Note = TEXT.import.flowStates.done
  } else if (busy || phase === 'uploading') {
    step3 = 'current'
    step3Note = TEXT.import.meter.uploading
  } else if (job !== null && job.state === 'failed') {
    step3 = 'failed'
    step3Note =
      failedWord === null
        ? TEXT.import.flowStates.failed
        : TEXT.import.flowStates.failedAt(failedWord)
  } else if (job !== null && (job.state === 'queued' || job.state === 'running')) {
    step3 = 'current'
    step3Note = TEXT.import.flowStates.current
  } else if (phase === 'failed' && job === null) {
    step3 = 'failed'
    step3Note = TEXT.import.flowStates.failed
  }

  const step4: FlowState = done ? 'done' : 'waiting'
  const noteOf = (state: FlowState, custom?: string): string => {
    if (custom !== undefined) return custom
    if (state === 'done') return TEXT.import.flowStates.done
    if (state === 'current') return TEXT.import.flowStates.current
    if (state === 'failed') return TEXT.import.flowStates.failed
    return TEXT.import.flowStates.waiting
  }

  return [
    { name: TEXT.import.flow.choose, state: step1, note: noteOf(step1) },
    {
      name: TEXT.import.flow.confirm,
      state: step2,
      note: step2 === 'failed' ? TEXT.import.flowStates.invalid : noteOf(step2),
    },
    { name: TEXT.import.flow.process, state: step3, note: noteOf(step3, step3Note) },
    { name: TEXT.import.flow.done, state: step4, note: noteOf(step4) },
  ]
}

/** The chip tone that goes with the stage tone. */
function chipTone(tone: StageTone): 'neutral' | 'info' | 'ok' | 'danger' {
  return tone
}

/** A path drawn with its middle elided; the full path stays in the title and for a reader. */
function MidPath({ path }: { readonly path: string }): JSX.Element {
  const at = Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\'))
  if (path.length <= 30 || at <= 0 || at >= path.length - 1) {
    return (
      <span className="import__path" title={path}>
        {path}
      </span>
    )
  }
  return (
    <span className="import__midpath" title={path}>
      <span className="import__midpath-head" aria-hidden="true">
        {path.slice(0, at)}
      </span>
      <span className="import__midpath-ellipsis" aria-hidden="true">
        …
      </span>
      <span className="import__midpath-tail" aria-hidden="true">
        {path.slice(at)}
      </span>
      <span className="import__sr-only">{path}</span>
    </span>
  )
}

/** The decorative document canvas the file card draws. */
function DocPreview({
  kind,
  state,
}: {
  readonly kind: FileKind
  readonly state: 'ready' | 'broken' | 'written'
}): JSX.Element {
  return (
    <div
      className={cx(
        'import__docpreview',
        `import__docpreview--${kind}`,
        state === 'broken' && 'import__docpreview--broken',
        state === 'written' && 'import__docpreview--written',
      )}
      aria-hidden="true"
    >
      <div className="import__docpaper">
        <span className="import__docline import__docline--title" />
        <span className="import__docline import__docline--wide" />
        <span className="import__docline import__docline--mid" />
        <span className="import__docline import__docline--wide" />
        <span className="import__docline import__docline--sub" />
        <span className="import__docline import__docline--short" />
      </div>
      {state === 'broken' ? (
        <div className="import__docoverlay import__docoverlay--danger">
          <span className="import__docoverlay-icon">
            <Icon name="alert" />
          </span>
          <strong>{TEXT.import.previewOverlay.brokenTitle}</strong>
          <span>{TEXT.import.previewOverlay.brokenBody}</span>
        </div>
      ) : null}
      {state === 'written' ? (
        <div className="import__docoverlay import__docoverlay--ok">
          <span className="import__docoverlay-icon">
            <Icon name="check" />
          </span>
          <strong>{TEXT.import.previewOverlay.writtenTitle}</strong>
          <span>{TEXT.import.previewOverlay.writtenBody}</span>
        </div>
      ) : null}
    </div>
  )
}

/** One copy control and its live feedback. */
function CopyButton({
  copyKey,
  text,
  label,
  copiedLabel,
  failedLabel,
  ariaLabel,
  feedback,
  onCopy,
}: {
  readonly copyKey: string
  readonly text: string
  readonly label: string
  readonly copiedLabel: string
  readonly failedLabel: string
  readonly ariaLabel: string
  readonly feedback: CopyFeedback | null
  readonly onCopy: (key: string, text: string) => void
}): JSX.Element {
  const mine = feedback !== null && feedback.key === copyKey ? feedback : null
  return (
    <span className="import__copy-control">
      <button
        type="button"
        className="import__copy-btn"
        aria-label={ariaLabel}
        onClick={() => {
          onCopy(copyKey, text)
        }}
      >
        <Icon name="file" />
        <span>{mine?.ok === true ? copiedLabel : label}</span>
      </button>
      {mine !== null ? (
        <span
          className={cx('import__copy-feedback', !mine.ok && 'import__copy-feedback--error')}
          role="status"
        >
          {mine.ok ? copiedLabel : failedLabel}
        </span>
      ) : null}
    </span>
  )
}

/** One step of the three-step overview. */
function OverviewStep(props: {
  readonly index: number
  readonly name: string
  readonly does: string
  readonly state: string
  readonly stateWord: string
}): JSX.Element {
  return (
    <li className={cx('import__overview-step', `import__overview-step--${props.state}`)}>
      <p className="import__overview-head">
        <span className="import__overview-number" aria-hidden="true">
          {props.index}
        </span>
        <span className="import__overview-name">{props.name}</span>
        <span className="import__overview-state">{props.stateWord}</span>
      </p>
      <p className="import__overview-does">{props.does}</p>
    </li>
  )
}

export interface ImportViewProps {
  readonly children?: ReactNode
  /** Tell the frame the import created a project, so the reads that draw it can be asked again. */
  readonly onChanged?: () => void
  /** Open the round the import just created, when the frame can navigate. */
  readonly onOpenReview?: (
    projectId: string,
    versionId: string,
    createdAt: string,
    taskId?: string | null,
    workspaceId?: string | null,
  ) => void
  /** Tell the frame the project name the reader is about to import. */
  readonly onProjectName?: (name: string | null) => void
  /** Tell the frame the stage inside the import screen, for its breadcrumb. */
  readonly onStageChange?: (stage: string | null) => void
  /**
   * Bind the frame to the task the import result belongs to.
   *
   * **Every result that names a task selects it immediately**, including a
   * failed job and a duplicate upload: the health read, the phase rail, the
   * project cards and the task navigation all draw the task the result page
   * is about, without waiting for the reader to open the review desk.
   */
  readonly onTaskSelected?: (taskId: string, workspaceId: string | null) => void
  /**
   * The workspace the import screen was opened in, as the address names it.
   *
   * It travels to `GET /imports/context`, `GET /imports` and `POST /imports`
   * so the import is about that workspace end to end rather than silently
   * landing in the default one.
   */
  readonly workspaceId?: string | null
}

export function ImportView({
  children,
  onChanged,
  onOpenReview,
  onProjectName,
  onStageChange,
  onTaskSelected,
  workspaceId = null,
}: ImportViewProps): JSX.Element {
  const [phase, setPhase] = useState<Phase>('idle')
  const [context, setContext] = useState<ImportContext | null>(null)
  const [contextError, setContextError] = useState<string | null>(null)
  const [selected, setSelected] = useState<SelectedFile | null>(null)
  const [projectName, setProjectName] = useState('')
  const [job, setJob] = useState<ImportJob | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [diagnostic, setDiagnostic] = useState<string | null>(null)
  const [copyFeedback, setCopyFeedback] = useState<CopyFeedback | null>(null)
  const [stepsOpen, setStepsOpen] = useState(false)
  const [technicalOpen, setTechnicalOpen] = useState(false)
  const [locationOpen, setLocationOpen] = useState(false)
  const inputRef = useRef<HTMLInputElement | null>(null)
  const nameDirtyRef = useRef(false)
  const selectionRef = useRef(0)
  const onTaskSelectedRef = useRef(onTaskSelected)
  const techTriggerRef = useRef<HTMLButtonElement | null>(null)
  const titleId = useId()
  const previewId = useId()
  const projectInputId = useId()
  const projectHintId = useId()
  const problemReasonId = useId()
  const stepsBodyId = useId()
  const technicalBodyId = useId()
  const locationBodyId = useId()
  const bridge = shellBridge()
  const screenWorkspace = workspaceId === null || workspaceId === '' ? null : workspaceId

  useEffect(() => {
    onTaskSelectedRef.current = onTaskSelected
  }, [onTaskSelected])

  const closeTechnical = useCallback((): void => {
    setTechnicalOpen(false)
    techTriggerRef.current?.focus()
  }, [])
  useEscape(technicalOpen, closeTechnical)

  const readContext = useCallback(
    (filename?: string, contentSha256?: string | null): Promise<ImportContext> => {
      const query = new URLSearchParams()
      if (filename !== undefined) query.set('filename', filename)
      if (contentSha256 !== undefined && contentSha256 !== null) {
        query.set('content_sha256', contentSha256)
      }
      if (workspaceId !== null && workspaceId !== '') {
        query.set('workspace_id', workspaceId)
      }
      const suffix = query.toString()
      return api.get<ImportContext>(
        `${API_PATHS.importContext}${suffix === '' ? '' : `?${suffix}`}`,
      )
    },
    [workspaceId],
  )

  useEffect(() => {
    const requestId = selectionRef.current
    let live = true
    const importsPath =
      workspaceId === null || workspaceId === ''
        ? API_PATHS.imports
        : `${API_PATHS.imports}?${new URLSearchParams({ workspace_id: workspaceId }).toString()}`
    const restoreJob = async (): Promise<ImportJob | null> => {
      const saved = rememberedImportResult()
      if (saved === null || saved.workspaceId !== screenWorkspace) return null
      try {
        const held = await api.get<ImportJob>(importJobPath(saved.importId, workspaceId))
        return saved.duplicate ? { ...held, duplicate: true } : held
      } catch {
        return null
      }
    }
    const readResult = async (): Promise<ImportJob | null> => {
      const restored = await restoreJob()
      if (restored !== null) return restored
      const listed = await api
        .get<ImportList>(importsPath)
        .catch(() => ({ imports: [] as ImportJob[] }))
      return listed.imports[0] ?? null
    }
    void Promise.all([readContext(), readResult()]).then(
      ([answer, result]) => {
        if (!live || selectionRef.current !== requestId) return
        setContext(answer)
        setContextError(null)
        if (result !== null) {
          setJob(result)
          setPhase(result.state === 'succeeded' ? 'done' : 'failed')
          if (result.state === 'failed') {
            setDiagnostic(result.diagnostic_id ?? null)
            setError(jobFailureText(result))
          }
          if (result.task_id !== undefined && result.task_id !== null) {
            onTaskSelectedRef.current?.(result.task_id, result.workspace_id ?? workspaceId)
          }
        }
      },
      (failure: unknown) => {
        if (!live || selectionRef.current !== requestId) return
        setContextError(describeError(failure).message)
      },
    )
    return () => {
      live = false
    }
  }, [readContext, screenWorkspace, workspaceId])

  const chooseFile = useCallback(
    (event: ChangeEvent<HTMLInputElement>): void => {
      const file = event.target.files?.[0]
      if (file === undefined) return
      const requestId = selectionRef.current + 1
      selectionRef.current = requestId
      nameDirtyRef.current = false
      setSelected({
        file,
        name: file.name,
        size: file.size,
        problem: precheckFile(file, context),
      })
      setProjectName(fileStem(file.name))
      setContext(null)
      setContextError(null)
      setJob(null)
      setError(null)
      setDiagnostic(null)
      setCopyFeedback(null)
      setStepsOpen(false)
      setTechnicalOpen(false)
      setLocationOpen(false)
      setPhase('preview')
      void file
        .arrayBuffer()
        .then((buffer) => sha256Hex(buffer))
        .catch(() => null)
        .then((hash) => readContext(file.name, hash))
        .then(
          (answer) => {
            if (selectionRef.current !== requestId) return
            setContext(answer)
            setContextError(null)
            if (!nameDirtyRef.current) setProjectName(answer.project_name)
          },
          (failure: unknown) => {
            if (selectionRef.current !== requestId) return
            setContextError(describeError(failure).message)
            if (!nameDirtyRef.current) setProjectName(fileStem(file.name))
          },
        )
    },
    [context, readContext],
  )

  const upload = useCallback((): void => {
    if (selected === null || selected.problem !== null) return
    setPhase('uploading')
    setJob(null)
    setError(null)
    setDiagnostic(null)
    setCopyFeedback(null)
    setStepsOpen(false)
    setTechnicalOpen(false)
    void selected.file
      .arrayBuffer()
      .then((buffer) => {
        const body = {
          filename: selected.name,
          content_base64: toBase64(buffer),
          project_name: projectName.trim() === '' ? null : projectName.trim(),
          ...(workspaceId !== null && workspaceId !== '' ? { workspace_id: workspaceId } : {}),
        }
        return api.post<ImportJob>(API_PATHS.imports, body)
      })
      .then(
        (answer) => {
          rememberImportResult(answer, screenWorkspace)
          setJob(answer)
          setPhase(answer.state === 'succeeded' ? 'done' : 'failed')
          if (answer.state === 'failed') {
            setError(jobFailureText(answer))
            setDiagnostic(answer.diagnostic_id ?? null)
          }
          if (answer.task_id !== undefined && answer.task_id !== null) {
            onTaskSelectedRef.current?.(answer.task_id, answer.workspace_id ?? workspaceId)
          } else if (answer.state === 'succeeded') {
            onChanged?.()
          }
        },
        (failure: unknown) => {
          setPhase('failed')
          setError(uploadFailureText(failure))
          setDiagnostic(diagnosticOf(failure))
        },
      )
  }, [onChanged, projectName, screenWorkspace, selected, workspaceId])

  const resetForAnother = useCallback((): void => {
    selectionRef.current += 1
    nameDirtyRef.current = false
    setSelected(null)
    setProjectName('')
    setJob(null)
    setError(null)
    setDiagnostic(null)
    setCopyFeedback(null)
    setStepsOpen(false)
    setTechnicalOpen(false)
    setLocationOpen(false)
    setPhase('idle')
    inputRef.current?.click()
  }, [])

  const copyValue = useCallback((key: string, text: string): void => {
    const clipboard = navigator.clipboard
    if (clipboard === undefined || typeof clipboard.writeText !== 'function') {
      setCopyFeedback({ key, ok: false })
      return
    }
    try {
      void clipboard.writeText(text).then(
        () => {
          setCopyFeedback({ key, ok: true })
        },
        () => {
          setCopyFeedback({ key, ok: false })
        },
      )
    } catch {
      setCopyFeedback({ key, ok: false })
    }
  }, [])

  useEffect(() => {
    onProjectName?.(
      selected === null ? null : projectName.trim() === '' ? null : projectName.trim(),
    )
  }, [onProjectName, projectName, selected])

  const busy = phase === 'uploading'
  const ready = context?.workspace_ready === true
  const canStart = selected !== null && selected.problem === null && ready && !busy
  const problem = selected?.problem ?? null
  const [overviewCopy, overviewParse, overviewLocate] = overviewStates(job, phase)
  const flow = flowEntries({ selected, phase, job, busy })
  const doneFlowCount = flow.filter((step) => step.state === 'done').length
  const flowDone = job?.state === 'succeeded' || phase === 'done'
  const jobFailed = job !== null && job.state === 'failed'
  const jobRunning = job !== null && (job.state === 'queued' || job.state === 'running')
  const failedStep = jobFailed ? job.steps.find((step) => step.state === 'failed') : undefined
  const failedStepWord = failedStep === undefined ? null : stepName(failedStep.name)
  const failureMapped =
    job !== null && job.state === 'failed' && importProblemText(job.error_code) !== null
  const rawFailure = job !== null && job.state === 'failed' ? (job.error_message ?? null) : null

  const stageLabel = flowDone
    ? TEXT.import.stageLabels.done
    : busy || jobRunning || (phase === 'failed' && job !== null)
      ? TEXT.import.stageLabels.process
      : selected !== null
        ? TEXT.import.stageLabels.confirm
        : TEXT.import.stageLabels.choose

  useEffect(() => {
    onStageChange?.(stageLabel)
  }, [onStageChange, stageLabel])

  const tone: StageTone = flowDone
    ? 'ok'
    : problem !== null ||
        (phase === 'failed' && job !== null) ||
        (phase === 'failed' && job === null)
      ? 'danger'
      : 'info'
  const stageTitle = flowDone
    ? TEXT.import.stage.doneTitle
    : problem !== null
      ? problemTitle(problem)
      : busy
        ? TEXT.import.stage.uploadingTitle
        : jobFailed || (phase === 'failed' && job === null)
          ? TEXT.import.stage.failedTitle
          : selected !== null
            ? TEXT.import.stage.previewTitle
            : TEXT.import.title
  const stageChip = flowDone
    ? TEXT.import.chip.done
    : problem !== null
      ? TEXT.import.chip.invalid
      : busy || jobRunning
        ? TEXT.import.chip.uploading
        : jobFailed || (phase === 'failed' && job === null)
          ? TEXT.import.chip.failed
          : selected !== null
            ? TEXT.import.chip.preview
            : TEXT.import.chip.idle
  const stageLede = flowDone
    ? TEXT.import.stage.doneLede
    : problem !== null
      ? problem === 'import_unsupported_file'
        ? TEXT.import.stage.unsupportedLede(selected?.name ?? '')
        : TEXT.import.stage.invalidLede
      : busy || jobRunning
        ? TEXT.import.stage.uploadingLede
        : jobFailed || (phase === 'failed' && job === null)
          ? TEXT.import.stage.failedLede
          : selected !== null
            ? TEXT.import.stage.previewLede
            : TEXT.import.lead
  const stageNext = flowDone
    ? TEXT.import.next.done
    : problem !== null
      ? TEXT.import.next.invalid
      : busy || jobRunning
        ? TEXT.import.next.uploading
        : jobFailed || (phase === 'failed' && job === null)
          ? TEXT.import.next.failed
          : selected !== null
            ? TEXT.import.next.preview
            : TEXT.import.next.idle
  const stageIcon: IconName =
    tone === 'ok' ? 'check' : tone === 'danger' ? 'alert' : busy ? 'clock' : 'file'
  const meterStep = flowDone
    ? 4
    : problem !== null
      ? 2
      : busy || jobFailed || jobRunning || (phase === 'failed' && job === null)
        ? 3
        : selected !== null
          ? 2
          : 1
  const meterNote = flowDone
    ? TEXT.import.meter.done
    : problem !== null
      ? TEXT.import.meter.invalid
      : busy || jobRunning
        ? TEXT.import.meter.uploading
        : jobFailed
          ? failedStepWord === null
            ? TEXT.import.meter.failed
            : TEXT.import.meter.failedAt(failedStepWord)
          : phase === 'failed' && job === null
            ? TEXT.import.meter.failed
            : selected !== null
              ? TEXT.import.meter.preview
              : TEXT.import.meter.idle

  const workspaceName = workspaceId ?? context?.workspace_id ?? TEXT.workbenchRail.defaultWorkspace
  const sourceRoot = context?.source_root ?? TEXT.import.unknownPath
  const supportedCount = context?.supported_extensions.length ?? DEFAULT_SUPPORTED_EXTENSIONS.length
  const selectedKind = fileKindOf(selected?.name ?? job?.filename ?? '')
  const currentFileName = job?.filename ?? selected?.name ?? ''
  const currentSize = selected?.size ?? null
  const doneStepCount = job?.steps.filter((step) => step.state === 'succeeded').length ?? 0
  const failedCount = job?.steps.filter((step) => step.state === 'failed').length ?? 0
  const pendingCount = (job?.steps.length ?? 0) - doneStepCount - failedCount
  const rawSummary =
    job === null
      ? null
      : job.state === 'succeeded'
        ? TEXT.import.jobSucceeded(job.project_name)
        : job.state === 'failed'
          ? failureMapped
            ? `${TEXT.import.jobFailed}${jobFailureText(job) ?? ''}`
            : TEXT.import.jobFailedUnknown
          : TEXT.import.jobRunning
  const showJob = job !== null && !busy
  const showUploadError = error !== null && job === null && !busy
  const duplicatePreviewProject =
    context?.duplicate_project_name ?? context?.project_name ?? projectName
  const previewDuplicateHint =
    context?.duplicate === true
      ? TEXT.import.inspectorHints.previewDuplicate
      : TEXT.import.inspectorHints.preview
  const selectedForSummary = selected !== null && problem === null ? selected : null

  const focusInput = (): void => {
    inputRef.current?.click()
  }

  return (
    <section className="import" aria-labelledby={titleId}>
      <input
        ref={inputRef}
        className="import__file-input"
        id={`${titleId}-file`}
        type="file"
        accept={context?.supported_extensions.join(',') ?? '.docx,.pptx,.xlsx,.md,.pdf'}
        onChange={chooseFile}
        disabled={busy}
        aria-label={TEXT.import.choose}
      />

      <div className="import__layout">
        <aside className="import__rail" aria-label={TEXT.import.railLabel}>
          <section className="import__card import__flow-card">
            <div className="import__card-head">
              <span className="import__card-title">
                <Icon name="eye" />
                {TEXT.import.flowLabel}
              </span>
              <span className="import__count">
                {doneFlowCount} / {flow.length}
              </span>
            </div>
            <ol className="import__flow" aria-label={TEXT.import.flowLabel}>
              {flow.map((step, index) => (
                <li
                  key={step.name}
                  className={cx('import__flow-step', `import__flow-step--${step.state}`)}
                  aria-current={
                    step.state === 'current' || step.state === 'failed' ? 'step' : undefined
                  }
                >
                  <span className="import__flow-node" aria-hidden="true">
                    {step.state === 'done' ? (
                      <Icon name="check" />
                    ) : step.state === 'failed' ? (
                      <Icon name="x" />
                    ) : (
                      index + 1
                    )}
                  </span>
                  <div className="import__flow-text">
                    <strong>{step.name}</strong>
                    <span>{step.note}</span>
                  </div>
                </li>
              ))}
            </ol>
          </section>

          <section className="import__card import__rail-context">
            <div className="import__card-head">
              <span className="import__card-title">{TEXT.import.contextTitle}</span>
            </div>
            <div className="import__ctx-row">
              <span className="import__ctx-icon" aria-hidden="true">
                <Icon name="folder" />
              </span>
              <div className="import__ctx-copy">
                <strong>{workspaceName}</strong>
                <span>{TEXT.import.contextWorkspaceSub}</span>
              </div>
            </div>
            <div className="import__ctx-kv">
              <span className="import__ctx-label">{TEXT.import.contextMaterials}</span>
              <code className="import__ctx-value">{sourceRoot}</code>
            </div>
            <div className="import__ctx-kv">
              <span className="import__ctx-label">{TEXT.import.contextPolicy}</span>
              <span className="import__ctx-value import__ctx-value--ok">
                {TEXT.import.contextPolicyValue}
              </span>
            </div>
            <div className="import__ctx-kv">
              <span className="import__ctx-label">{TEXT.import.contextTypes}</span>
              <span className="import__ctx-value">
                {TEXT.import.contextTypesValue(supportedCount)}
              </span>
            </div>
            <div className="import__ctx-kv">
              <span className="import__ctx-label">{TEXT.import.contextFile}</span>
              <span className="import__ctx-value">
                {currentFileName === '' ? TEXT.import.contextNoFile : currentFileName}
              </span>
            </div>
            <div className="import__ctx-kv">
              <span className="import__ctx-label">{TEXT.import.contextProject}</span>
              <span className="import__ctx-value">
                {projectName.trim() === '' ? TEXT.import.contextNoProject : projectName.trim()}
              </span>
            </div>
          </section>
        </aside>

        <div className="import__center">
          <header className={cx('import__stage', `import__stage--${tone}`)}>
            <div className="import__stage-main">
              <span className="import__stage-glyph" aria-hidden="true">
                <Icon name={stageIcon} />
              </span>
              <div className="import__stage-copy">
                <div className="import__stage-eyebrow">
                  <span>{stageLabel}</span>
                  <span className="import__stage-dot" aria-hidden="true" />
                  <span>{TEXT.import.eyebrow}</span>
                </div>
                <div className="import__stage-title-row">
                  <h1 className="import__stage-title" id={titleId}>
                    {stageTitle}
                  </h1>
                  <span className={cx('import__chip', `import__chip--${chipTone(tone)}`)}>
                    {stageChip}
                  </span>
                </div>
                <p className="import__stage-lede">{stageLede}</p>
              </div>
              <div className="import__meter">
                <strong>{meterStep}</strong>
                <span>/ {flow.length}</span>
                <em>{meterNote}</em>
              </div>
            </div>
            <div className="import__stage-next">
              <span className="import__next-pill">
                <Icon name="send" />
                {TEXT.import.next.label}
              </span>
              <span>{stageNext}</span>
            </div>
          </header>

          <div className="import__content">
            {contextError !== null ? (
              <p className="import__notice import__notice--refusal" role="alert">
                {TEXT.import.contextFailed}
                {contextError}
              </p>
            ) : null}

            {context !== null && !context.workspace_ready ? (
              <div className="import__notice import__notice--refusal" role="alert">
                <span className="import__notice-icon" aria-hidden="true">
                  <Icon name="alert" />
                </span>
                <div className="import__notice-copy">
                  <p className="import__notice-line">{TEXT.import.notReady}</p>
                  <p className="import__notice-line">{remedyOf(context)}</p>
                  <p className="import__notice-text">
                    <span className="import__ctx-label">{TEXT.import.workspaceLabel}</span>{' '}
                    <span className="import__path">{context.workspace_path}</span>
                  </p>
                  {context.diagnostic_id !== null && context.diagnostic_id !== undefined ? (
                    <p className="import__notice-text">
                      <span>{TEXT.import.diagnosticLabel}</span>
                      <code className="import__diag-code">{context.diagnostic_id}</code>
                    </p>
                  ) : null}
                </div>
              </div>
            ) : null}

            {selected === null && job === null && !busy ? (
              <>
                <section className="import__card import__choose">
                  <div className="import__card-head">
                    <span className="import__card-title">
                      <Icon name="file" />
                      {TEXT.import.chooseTitle}
                    </span>
                    <span className="import__card-meta">{TEXT.import.eyebrow}</span>
                  </div>
                  <div className="import__dropzone">
                    <span className="import__dropzone-icon" aria-hidden="true">
                      <Icon name="file" />
                    </span>
                    <div className="import__dropzone-copy">
                      <p className="import__choose-hint">{TEXT.import.chooseHint}</p>
                      <p className="import__types">{TEXT.import.types}</p>
                    </div>
                    <label className="import__choose-button" htmlFor={`${titleId}-file`}>
                      <Icon name="plus" />
                      {busy ? TEXT.import.starting : TEXT.import.choose}
                    </label>
                  </div>
                </section>
                <section className="import__card">
                  <div className="import__card-head">
                    <span className="import__card-title">
                      <Icon name="archive" />
                      {TEXT.import.allowedTypesTitle}
                    </span>
                    <span className="import__card-meta">
                      {TEXT.import.allowedTypesMeta(supportedCount)}
                    </span>
                  </div>
                  <div className="import__type-grid">
                    {TEXT.import.typeTiles.map((tile) => (
                      <div className="import__type-tile" key={tile.name}>
                        <Icon name="file" />
                        <strong>{tile.name}</strong>
                        <span>{tile.hint}</span>
                      </div>
                    ))}
                  </div>
                </section>
              </>
            ) : null}

            {selected !== null && !showJob && !busy ? (
              <>
                {problem !== null ? (
                  <section className="import__card" aria-labelledby={previewId}>
                    <div className="import__card-head">
                      <h2 className="import__card-title" id={previewId}>
                        <Icon name="file" />
                        {TEXT.import.previewLabel}
                      </h2>
                      <span className="import__chip import__chip--danger">
                        {problemChip(problem)}
                      </span>
                    </div>
                    <div className="import__file-row import__file-row--error">
                      <span
                        className={cx(
                          'import__ftype',
                          `import__ftype--${fileKindOf(selected.name)}`,
                        )}
                        aria-hidden="true"
                      >
                        <Icon name="file" />
                        <span className="import__ftype-tag">{fileBadge(selected.name)}</span>
                      </span>
                      <div className="import__file-main">
                        <div className="import__file-name-row">
                          <strong className="import__file-name">{selected.name}</strong>
                          <span className="import__chip import__chip--danger">
                            {problemChip(problem)}
                          </span>
                        </div>
                        <div className="import__file-tags">
                          <span className="import__file-tag">{fileTypeWord(selected.name)}</span>
                          <span className="import__file-tag">
                            {TEXT.import.fileTags.notWritten}
                          </span>
                        </div>
                      </div>
                    </div>
                    <div
                      className="import__notice import__notice--refusal import__problem-reason"
                      id={problemReasonId}
                      role="alert"
                    >
                      <span className="import__notice-icon" aria-hidden="true">
                        <Icon name="alert" />
                      </span>
                      <div className="import__notice-copy">
                        <strong className="import__notice-title">{problemTitle(problem)}</strong>
                        <p className="import__notice-text">{TEXT.import.problems[problem]}</p>
                      </div>
                    </div>
                  </section>
                ) : (
                  <>
                    <section className="import__card" aria-labelledby={previewId}>
                      <div className="import__card-head">
                        <h2 className="import__card-title" id={previewId}>
                          <Icon name="file" />
                          {TEXT.import.previewLabel}
                        </h2>
                        <span className="import__chip import__chip--info">
                          {TEXT.import.chip.preview}
                        </span>
                      </div>
                      <div className="import__file-hero">
                        <DocPreview kind={selectedKind} state="ready" />
                        <div className="import__file-info">
                          <span
                            className={cx('import__ftype', `import__ftype--${selectedKind}`)}
                            aria-hidden="true"
                          >
                            <Icon name="file" />
                            <span className="import__ftype-tag">{fileBadge(selected.name)}</span>
                          </span>
                          <div className="import__file-main">
                            <strong className="import__file-name">{selected.name}</strong>
                            <div className="import__file-tags">
                              <span className="import__file-tag">
                                {fileTypeWord(selected.name)}
                              </span>
                              <span className="import__file-tag">
                                {TEXT.import.sizeBytes(selected.size)}
                              </span>
                              <span className="import__file-tag">
                                {TEXT.import.fileTags.readable}
                              </span>
                            </div>
                            <p className="import__file-meta">{TEXT.import.fileReady}</p>
                          </div>
                        </div>
                      </div>
                    </section>

                    <section className="import__card">
                      <div className="import__card-head">
                        <span className="import__card-title">
                          <Icon name="pen" />
                          {TEXT.import.settingsTitle}
                        </span>
                        <span className="import__card-meta">{TEXT.import.settingsMeta}</span>
                      </div>
                      <div className="import__field">
                        <label className="import__field-label" htmlFor={projectInputId}>
                          {TEXT.import.projectNameLabel}
                        </label>
                        <span className="import__field-control">
                          <span className="import__field-icon" aria-hidden="true">
                            <Icon name="folder" />
                          </span>
                          <input
                            id={projectInputId}
                            className="import__project-input"
                            type="text"
                            value={projectName}
                            aria-describedby={projectHintId}
                            onChange={(event) => {
                              nameDirtyRef.current = true
                              setProjectName(event.target.value)
                            }}
                            disabled={busy}
                          />
                          <span className="import__field-badge">{TEXT.import.editable}</span>
                        </span>
                        <span className="import__field-hint" id={projectHintId}>
                          {TEXT.import.projectHint}
                        </span>
                      </div>
                      {context?.duplicate === true ? (
                        <div className="import__notice import__notice--info" role="status">
                          <span className="import__notice-icon" aria-hidden="true">
                            <Icon name="info" />
                          </span>
                          <div className="import__notice-copy">
                            <strong className="import__notice-title">
                              {TEXT.import.duplicateTitle}
                            </strong>
                            <p className="import__notice-text">
                              {TEXT.import.duplicatePreview(duplicatePreviewProject)}
                            </p>
                            <div className="import__notice-tags">
                              <span className="import__tag">
                                {TEXT.import.duplicateTags.project}
                              </span>
                              <span className="import__tag">
                                {TEXT.import.duplicateTags.version}
                              </span>
                              <span className="import__tag import__tag--accent">
                                {TEXT.import.duplicateTags.noNew}
                              </span>
                            </div>
                          </div>
                        </div>
                      ) : null}
                    </section>

                    <section className="import__card">
                      <div className="import__card-head">
                        <span className="import__card-title">
                          <Icon name="folder" />
                          {TEXT.import.locationTitle}
                        </span>
                        <span className="import__card-meta">{TEXT.import.locationMeta}</span>
                      </div>
                      <div className="import__path-row">
                        <div className="import__path-label">{TEXT.import.targetLabel}</div>
                        <div className="import__path-value">
                          <MidPath path={context?.target_path ?? TEXT.import.unknownPath} />
                          {context?.target_path !== undefined ? (
                            <CopyButton
                              copyKey="target"
                              text={context.target_path}
                              label={TEXT.import.copyPath}
                              copiedLabel={TEXT.import.copiedPath}
                              failedLabel={TEXT.import.copyPathFailed}
                              ariaLabel={TEXT.import.copyTargetPath}
                              feedback={copyFeedback}
                              onCopy={copyValue}
                            />
                          ) : null}
                        </div>
                      </div>
                      {context !== null &&
                      context.target_name !== '' &&
                      context.target_name !== selected.name ? (
                        <div className="import__notice import__notice--ok" role="status">
                          <span className="import__notice-icon" aria-hidden="true">
                            <Icon name="info" />
                          </span>
                          <div className="import__notice-copy">
                            <p className="import__notice-text">
                              {TEXT.import.renamed(selected.name, context.target_name)}
                            </p>
                          </div>
                        </div>
                      ) : null}
                      <div className="import__disclosure">
                        <button
                          type="button"
                          className="import__disc-trigger"
                          aria-expanded={locationOpen}
                          aria-controls={locationBodyId}
                          onClick={() => {
                            setLocationOpen((current) => !current)
                          }}
                        >
                          <span className="import__disc-summary">
                            <span className="import__disc-title">
                              <Icon name="folder" />
                              {TEXT.import.saveLocation}
                            </span>
                            <span className="import__disc-meta">
                              {TEXT.import.saveLocationMeta}
                            </span>
                          </span>
                          <Icon name="chevron" />
                        </button>
                        <div
                          className="import__disc-body"
                          id={locationBodyId}
                          hidden={!locationOpen}
                        >
                          <div className="import__path-row">
                            <div className="import__path-label">{TEXT.import.workspaceLabel}</div>
                            <div className="import__path-value">
                              <MidPath path={context?.workspace_path ?? TEXT.import.unknownPath} />
                              {context?.workspace_path !== undefined ? (
                                <CopyButton
                                  copyKey="workspace"
                                  text={context.workspace_path}
                                  label={TEXT.import.copyPath}
                                  copiedLabel={TEXT.import.copiedPath}
                                  failedLabel={TEXT.import.copyPathFailed}
                                  ariaLabel={TEXT.import.copyWorkspacePath}
                                  feedback={copyFeedback}
                                  onCopy={copyValue}
                                />
                              ) : null}
                            </div>
                          </div>
                        </div>
                      </div>
                    </section>
                  </>
                )}

                {problem !== null ? (
                  <section className="import__card">
                    <div className="import__card-head">
                      <span className="import__card-title">
                        <Icon name="archive" />
                        {TEXT.import.allowedTypesTitle}
                      </span>
                      <span className="import__card-meta">
                        {TEXT.import.allowedTypesMeta(supportedCount)}
                      </span>
                    </div>
                    <div className="import__type-grid">
                      {TEXT.import.typeTiles.map((tile) => (
                        <div className="import__type-tile" key={tile.name}>
                          <Icon name="file" />
                          <strong>{tile.name}</strong>
                          <span>{tile.hint}</span>
                        </div>
                      ))}
                    </div>
                  </section>
                ) : null}
              </>
            ) : null}

            {busy ? (
              <section className="import__card">
                <div className="import__card-head">
                  <span className="import__card-title">
                    <Icon name="file" />
                    {TEXT.import.fileCardTitle}
                  </span>
                  <span className="import__chip import__chip--info">
                    {TEXT.import.chip.uploading}
                  </span>
                </div>
                <div className="import__file-hero">
                  <DocPreview kind={selectedKind} state="ready" />
                  <div className="import__file-info">
                    <span
                      className={cx('import__ftype', `import__ftype--${selectedKind}`)}
                      aria-hidden="true"
                    >
                      <Icon name="file" />
                      <span className="import__ftype-tag">{fileBadge(selected?.name ?? '')}</span>
                    </span>
                    <div className="import__file-main">
                      <strong className="import__file-name">{selected?.name ?? ''}</strong>
                      <div className="import__file-tags">
                        <span className="import__file-tag">
                          {fileTypeWord(selected?.name ?? '')}
                        </span>
                        {selected !== null ? (
                          <span className="import__file-tag">
                            {TEXT.import.sizeBytes(selected.size)}
                          </span>
                        ) : null}
                        <span className="import__file-tag">{TEXT.import.fileTags.uploading}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </section>
            ) : null}

            {showUploadError ? (
              <div className="import__notice import__notice--refusal" role="alert">
                <span className="import__notice-icon" aria-hidden="true">
                  <Icon name="alert" />
                </span>
                <div className="import__notice-copy">
                  <p className="import__notice-line">
                    {TEXT.import.uploadFailed}
                    {error}
                  </p>
                </div>
              </div>
            ) : null}

            {showJob && job !== null ? (
              <section className="import__job" aria-label={TEXT.import.jobTitle}>
                <section className="import__card">
                  <div className="import__card-head">
                    <span className="import__card-title">
                      <Icon name="file" />
                      {TEXT.import.fileCardTitle}
                    </span>
                    <span
                      className={cx(
                        'import__chip',
                        job.state === 'failed'
                          ? 'import__chip--danger'
                          : job.state === 'succeeded'
                            ? 'import__chip--ok'
                            : 'import__chip--info',
                      )}
                    >
                      {jobStateWord(job.state)}
                    </span>
                  </div>
                  <div className="import__file-hero">
                    <DocPreview
                      kind={selectedKind}
                      state={job.state === 'failed' ? 'broken' : 'written'}
                    />
                    <div className="import__file-info">
                      <span
                        className={cx('import__ftype', `import__ftype--${selectedKind}`)}
                        aria-hidden="true"
                      >
                        <Icon name="file" />
                        <span className="import__ftype-tag">{fileBadge(job.filename)}</span>
                      </span>
                      <div className="import__file-main">
                        <strong className="import__file-name">{job.filename}</strong>
                        <div className="import__file-tags">
                          <span className="import__file-tag">{fileTypeWord(job.filename)}</span>
                          {currentSize !== null ? (
                            <span className="import__file-tag">
                              {TEXT.import.sizeBytes(currentSize)}
                            </span>
                          ) : null}
                          <span className="import__file-tag">
                            {job.state === 'failed'
                              ? TEXT.import.fileTags.failed
                              : TEXT.import.fileTags.written}
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </section>

                <section className="import__card">
                  <div className="import__card-head">
                    <span className="import__card-title">
                      <Icon name="info" />
                      <span className="import__job-title">{TEXT.import.jobTitle}</span>
                    </span>
                    <span
                      className={cx(
                        'import__chip',
                        job.state === 'failed'
                          ? 'import__chip--danger'
                          : job.state === 'succeeded'
                            ? 'import__chip--ok'
                            : 'import__chip--info',
                      )}
                    >
                      {jobStateWord(job.state)}
                    </span>
                  </div>
                  <p
                    className={cx(
                      'import__job-summary',
                      job.state === 'failed' && 'import__job-summary--refusal',
                    )}
                    role={job.state === 'failed' ? 'alert' : 'status'}
                  >
                    {rawSummary}
                  </p>
                  {job.state === 'succeeded' ? (
                    <p className="import__job-meta">
                      {TEXT.import.jobProject(job.project_id, job.version_id)}
                      {' · '}
                      {TEXT.import.jobCounts(job.comment_count ?? 0, job.opinion_count ?? 0)}
                    </p>
                  ) : null}
                  {job.state === 'succeeded' ? (
                    <p className="import__job-meta">{TEXT.import.jobSaved(job.target_path)}</p>
                  ) : null}
                  {job.state === 'succeeded' && job.target_name !== job.filename ? (
                    <div className="import__notice import__notice--ok" role="status">
                      <span className="import__notice-icon" aria-hidden="true">
                        <Icon name="info" />
                      </span>
                      <div className="import__notice-copy">
                        <p className="import__notice-text">
                          {TEXT.import.renamed(job.filename, job.target_name)}
                        </p>
                      </div>
                    </div>
                  ) : null}
                  {noticeOf(job) !== null ? (
                    <div className="import__notice import__notice--info" role="status">
                      <span className="import__notice-icon" aria-hidden="true">
                        <Icon name="info" />
                      </span>
                      <div className="import__notice-copy">
                        <p className="import__notice-text">{noticeOf(job)}</p>
                      </div>
                    </div>
                  ) : null}
                  {job.duplicate === true ? (
                    <div className="import__notice import__notice--info" role="status">
                      <span className="import__notice-icon" aria-hidden="true">
                        <Icon name="info" />
                      </span>
                      <div className="import__notice-copy">
                        <strong className="import__notice-title">
                          {TEXT.import.duplicateTitle}
                        </strong>
                        <p className="import__notice-text">
                          {TEXT.import.duplicateJob(job.project_name)}
                        </p>
                      </div>
                    </div>
                  ) : null}
                  {job.state === 'succeeded' ? (
                    <div className="import__save">
                      <span className="import__save-label">{TEXT.import.saveLocation}</span>
                      <MidPath path={job.target_path} />
                      <CopyButton
                        copyKey="save"
                        text={job.target_path}
                        label={TEXT.import.copyPath}
                        copiedLabel={TEXT.import.copiedPath}
                        failedLabel={TEXT.import.copyPathFailed}
                        ariaLabel={TEXT.import.copySavePath}
                        feedback={copyFeedback}
                        onCopy={copyValue}
                      />
                    </div>
                  ) : null}
                </section>

                {job.state === 'succeeded' ? (
                  <section className="import__card">
                    <div className="import__card-head">
                      <span className="import__card-title">
                        <Icon name="archive" />
                        {TEXT.import.summaryTitle}
                      </span>
                      <span className="import__card-meta">
                        {TEXT.import.summary.readyForReview}
                      </span>
                    </div>
                    <div className="import__meta-grid">
                      <div className="import__meta-tile">
                        <span className="import__meta-label">{TEXT.import.summary.projectId}</span>
                        <div className="import__meta-value">
                          <code>{job.project_id}</code>
                          <CopyButton
                            copyKey="project"
                            text={job.project_id}
                            label={TEXT.import.copyId}
                            copiedLabel={TEXT.import.copiedId}
                            failedLabel={TEXT.import.copyIdFailed}
                            ariaLabel={TEXT.import.copyProjectId}
                            feedback={copyFeedback}
                            onCopy={copyValue}
                          />
                        </div>
                      </div>
                      <div className="import__meta-tile">
                        <span className="import__meta-label">{TEXT.import.summary.versionId}</span>
                        <div className="import__meta-value">
                          <code>{job.version_id}</code>
                          <CopyButton
                            copyKey="version"
                            text={job.version_id}
                            label={TEXT.import.copyId}
                            copiedLabel={TEXT.import.copiedId}
                            failedLabel={TEXT.import.copyIdFailed}
                            ariaLabel={TEXT.import.copyVersionId}
                            feedback={copyFeedback}
                            onCopy={copyValue}
                          />
                        </div>
                      </div>
                      <div className="import__meta-tile">
                        <span className="import__meta-label">{TEXT.import.summary.comments}</span>
                        <div className="import__meta-value import__meta-value--num">
                          <strong>{job.comment_count ?? 0}</strong>
                          <span>{TEXT.import.summary.commentsUnit}</span>
                        </div>
                      </div>
                      <div className="import__meta-tile">
                        <span className="import__meta-label">{TEXT.import.summary.opinions}</span>
                        <div className="import__meta-value import__meta-value--num">
                          <strong>{job.opinion_count ?? 0}</strong>
                          <span>{TEXT.import.summary.opinionsUnit}</span>
                        </div>
                      </div>
                    </div>
                  </section>
                ) : null}

                <section className="import__card import__evidence-card">
                  <div className="import__card-head">
                    <span className="import__card-title">
                      <Icon name="archive" />
                      {TEXT.import.evidenceTitle}
                    </span>
                    <span className="import__card-meta">
                      {technicalOpen
                        ? TEXT.import.evidenceMetaOpen
                        : TEXT.import.evidenceMetaClosed}
                    </span>
                  </div>
                  <div className="import__disclosure">
                    <button
                      type="button"
                      className="import__disc-trigger"
                      aria-expanded={stepsOpen}
                      aria-controls={stepsBodyId}
                      onClick={() => {
                        setStepsOpen((current) => !current)
                      }}
                    >
                      <span className="import__disc-summary">
                        {job.state === 'failed' ? (
                          <span className="import__steps-mini" aria-hidden="true">
                            {job.steps.map((step) => (
                              <span
                                key={step.name}
                                className={cx(
                                  'import__steps-mini-seg',
                                  step.state === 'succeeded' && 'import__steps-mini-seg--ok',
                                  step.state === 'failed' && 'import__steps-mini-seg--danger',
                                  (step.state === 'pending' ||
                                    step.state === undefined ||
                                    step.state === 'running') &&
                                    'import__steps-mini-seg--wait',
                                )}
                              />
                            ))}
                          </span>
                        ) : null}
                        <span className="import__disc-title">
                          <Icon name="check" />
                          {job.state === 'succeeded'
                            ? TEXT.import.stepsAllDone(job.steps.length)
                            : TEXT.import.stepsRecord}
                        </span>
                        <span className="import__disc-meta">
                          {job.state === 'succeeded'
                            ? TEXT.import.stepsRecord
                            : TEXT.import.stepsCounts(doneStepCount, failedCount, pendingCount)}
                        </span>
                      </span>
                      <Icon name="chevron" />
                    </button>
                    {stepsOpen ? (
                      <div className="import__disc-body" id={stepsBodyId}>
                        <ol className="import__job-steps" aria-label={TEXT.import.jobStepsLabel}>
                          {job.steps.map((step) => {
                            const duplicateFailure =
                              job.state === 'failed' &&
                              step.state === 'failed' &&
                              (step.detail === job.error_message ||
                                failureMapped ||
                                job.error_message !== null)
                            return (
                              <li
                                className={cx(
                                  'import__job-step',
                                  `import__job-step--${step.state ?? 'pending'}`,
                                )}
                                key={step.name}
                              >
                                <span className="import__job-step-icon" aria-hidden="true">
                                  {step.state === 'succeeded' ? (
                                    <Icon name="check" />
                                  ) : step.state === 'failed' ? (
                                    <Icon name="x" />
                                  ) : (
                                    <Icon name="clock" />
                                  )}
                                </span>
                                <span className="import__job-step-name">{stepName(step.name)}</span>
                                <span className="import__job-step-state">
                                  {stepStateWord(step.state)}
                                </span>
                                {step.detail !== null &&
                                step.detail !== undefined &&
                                !duplicateFailure ? (
                                  <span className="import__job-step-detail">{step.detail}</span>
                                ) : null}
                              </li>
                            )
                          })}
                        </ol>
                      </div>
                    ) : null}
                  </div>
                  {rawFailure !== null ? (
                    <div className="import__disclosure">
                      <button
                        ref={techTriggerRef}
                        type="button"
                        className="import__disc-trigger"
                        aria-expanded={technicalOpen}
                        aria-controls={technicalBodyId}
                        onClick={() => {
                          setTechnicalOpen((current) => !current)
                        }}
                      >
                        <span className="import__disc-summary">
                          <span className="import__disc-title">
                            <Icon name="eye" />
                            {TEXT.import.technicalDetails}
                          </span>
                          <span className="import__disc-meta">{TEXT.import.technicalMeta}</span>
                        </span>
                        <Icon name="chevron" />
                      </button>
                      {technicalOpen ? (
                        <div className="import__disc-body" id={technicalBodyId}>
                          <div className="import__tech-panel">
                            <div className="import__tech-head">
                              <span className="import__tech-label">
                                <Icon name="eye" />
                                {TEXT.import.technicalErrorLabel}
                              </span>
                              <CopyButton
                                copyKey="raw"
                                text={rawFailure}
                                label={TEXT.import.copyRawError}
                                copiedLabel={TEXT.import.copiedRawError}
                                failedLabel={TEXT.import.copyRawErrorFailed}
                                ariaLabel={TEXT.import.copyRawError}
                                feedback={copyFeedback}
                                onCopy={copyValue}
                              />
                            </div>
                            <code className="import__tech-raw">{rawFailure}</code>
                          </div>
                        </div>
                      ) : null}
                    </div>
                  ) : null}
                </section>
              </section>
            ) : null}

            <section className="import__card">
              <div className="import__card-head">
                <span className="import__card-title">
                  <Icon name="clock" />
                  {TEXT.import.overviewTitle}
                </span>
                <span className="import__card-meta">{TEXT.import.stepsLabel}</span>
              </div>
              <ol className="import__overview" aria-label={TEXT.import.stepsLabel}>
                <OverviewStep
                  index={1}
                  name={TEXT.import.steps.copy.name}
                  does={TEXT.import.steps.copy.does}
                  state={overviewCopy}
                  stateWord={TEXT.import.state[overviewCopy]}
                />
                <OverviewStep
                  index={2}
                  name={TEXT.import.steps.parse.name}
                  does={TEXT.import.steps.parse.does}
                  state={overviewParse}
                  stateWord={TEXT.import.state[overviewParse]}
                />
                <OverviewStep
                  index={3}
                  name={TEXT.import.steps.locate.name}
                  does={TEXT.import.steps.locate.does}
                  state={overviewLocate}
                  stateWord={TEXT.import.state[overviewLocate]}
                />
              </ol>
              <p className="import__note">{TEXT.import.serviceSteps}</p>
              <p className="import__methods">{TEXT.import.inputMethods}</p>
            </section>

            {bridge === null ? (
              <section className="import__continue" aria-label={TEXT.import.continueTitle}>
                <h2 className="import__continue-title">{TEXT.import.continueTitle}</h2>
                <p className="import__continue-text">{TEXT.import.continueText}</p>
                <p className="import__command">
                  <code>{context?.cli_command ?? 'labcairn import <file>'}</code>
                </p>
              </section>
            ) : null}

            {children}
          </div>
        </div>

        <aside className="import__inspector" aria-label={TEXT.import.inspectorLabel}>
          <section className="import__card import__actions-card">
            <div className="import__card-head">
              <span className="import__card-title">
                <Icon name="send" />
                {TEXT.import.actionsTitle}
              </span>
              <span className={cx('import__chip', `import__chip--${chipTone(tone)}`)}>
                {stageChip}
              </span>
            </div>
            <div className="import__actions">
              {selected === null && job === null && !busy ? (
                <button
                  type="button"
                  className="import__btn import__btn--primary import__btn--block"
                  onClick={focusInput}
                >
                  <Icon name="plus" />
                  {TEXT.import.choose}
                </button>
              ) : null}
              {selected !== null && problem === null && !showJob && !busy ? (
                <>
                  <button
                    type="button"
                    className="import__btn import__btn--primary import__btn--block"
                    disabled={!canStart}
                    onClick={upload}
                  >
                    <Icon name="download" />
                    {TEXT.import.start}
                  </button>
                  <button
                    type="button"
                    className="import__btn import__btn--secondary import__btn--block"
                    disabled={busy}
                    onClick={focusInput}
                  >
                    {TEXT.import.chooseAgain}
                  </button>
                </>
              ) : null}
              {problem !== null && !showJob && !busy ? (
                <>
                  <button
                    type="button"
                    className="import__btn import__btn--primary import__btn--block"
                    onClick={focusInput}
                  >
                    {TEXT.import.reselectFile}
                  </button>
                  <button
                    type="button"
                    className="import__btn import__btn--secondary import__btn--block"
                    disabled
                    aria-describedby={problemReasonId}
                  >
                    {TEXT.import.start}
                  </button>
                </>
              ) : null}
              {busy ? (
                <>
                  <button
                    type="button"
                    className="import__btn import__btn--primary import__btn--block"
                    disabled
                  >
                    {TEXT.import.starting}
                  </button>
                  <button
                    type="button"
                    className="import__btn import__btn--secondary import__btn--block"
                    disabled
                  >
                    {TEXT.import.chooseAgain}
                  </button>
                </>
              ) : null}
              {jobFailed ||
              (phase === 'failed' && job === null && selected !== null && problem === null) ? (
                <>
                  <button
                    type="button"
                    className="import__btn import__btn--primary import__btn--block"
                    disabled={!canStart}
                    onClick={upload}
                  >
                    <Icon name="clock" />
                    {TEXT.import.retry}
                  </button>
                  <button
                    type="button"
                    className="import__btn import__btn--secondary import__btn--block"
                    disabled={busy}
                    onClick={focusInput}
                  >
                    {TEXT.import.reselectFile}
                  </button>
                </>
              ) : null}
              {flowDone && job !== null ? (
                <>
                  {onOpenReview !== undefined ? (
                    <button
                      type="button"
                      className="import__btn import__btn--primary import__btn--block"
                      onClick={() => {
                        onOpenReview(
                          job.project_id,
                          job.version_id,
                          job.round_created_at ?? '',
                          job.task_id ?? null,
                          job.workspace_id ?? workspaceId,
                        )
                      }}
                    >
                      {TEXT.import.openReview}
                      <Icon name="send" />
                    </button>
                  ) : null}
                  <button
                    type="button"
                    className="import__btn import__btn--secondary import__btn--block"
                    onClick={resetForAnother}
                  >
                    {TEXT.import.importAnother}
                  </button>
                </>
              ) : null}
            </div>
            <p className="import__hint">
              {flowDone
                ? TEXT.import.inspectorHints.done
                : problem !== null
                  ? TEXT.import.inspectorHints.invalid
                  : busy
                    ? TEXT.import.inspectorHints.uploading
                    : jobFailed || (phase === 'failed' && job === null)
                      ? TEXT.import.inspectorHints.failed
                      : selected !== null
                        ? previewDuplicateHint
                        : TEXT.import.inspectorHints.idle}
            </p>
          </section>

          <section className="import__card">
            <div className="import__card-head">
              <span className="import__card-title">
                <Icon name="archive" />
                {TEXT.import.summaryTitle}
              </span>
            </div>
            {diagnostic !== null ? (
              <div className="import__diag-box">
                <code className="import__diag-code">{diagnostic}</code>
                <CopyButton
                  copyKey="diagnostic"
                  text={diagnostic}
                  label={TEXT.import.copyDiagnostic}
                  copiedLabel={TEXT.import.copiedDiagnostic}
                  failedLabel={TEXT.import.copyDiagnosticFailed}
                  ariaLabel={TEXT.import.copyDiagnostic}
                  feedback={copyFeedback}
                  onCopy={copyValue}
                />
              </div>
            ) : null}
            <dl className="import__kv-list">
              {selected === null && job === null && !busy ? (
                <>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.workspace}</dt>
                    <dd className="import__kv-value">{workspaceName}</dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.savePolicy}</dt>
                    <dd className="import__kv-value">{TEXT.import.summary.savePolicyValue}</dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.allowedTypes}</dt>
                    <dd className="import__kv-value">
                      {TEXT.import.summary.allowedTypesValue(supportedCount)}
                    </dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.file}</dt>
                    <dd className="import__kv-value">{TEXT.import.contextNoFile}</dd>
                  </div>
                </>
              ) : null}
              {problem !== null ? (
                <>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.fileType}</dt>
                    <dd className="import__kv-value import__kv-value--danger">
                      {fileTypeWord(selected?.name ?? '')}
                    </dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.support}</dt>
                    <dd className="import__kv-value import__kv-value--danger">
                      {TEXT.import.summary.supportUnsupported}
                    </dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.writeState}</dt>
                    <dd className="import__kv-value">{TEXT.import.summary.notWritten}</dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.allowedTypes}</dt>
                    <dd className="import__kv-value">
                      {TEXT.import.summary.allowedTypesValue(supportedCount)}
                    </dd>
                  </div>
                </>
              ) : null}
              {selectedForSummary !== null && !showJob && !busy ? (
                <>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.project}</dt>
                    <dd className="import__kv-value">
                      {projectName.trim() === '' ? TEXT.import.unknownPath : projectName.trim()}
                    </dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.duplicate}</dt>
                    <dd
                      className={cx(
                        'import__kv-value',
                        context?.duplicate === true && 'import__kv-value--ok',
                      )}
                    >
                      {context?.duplicate === true
                        ? TEXT.import.summary.duplicateExisting
                        : TEXT.import.summary.duplicateNew}
                    </dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.savePolicy}</dt>
                    <dd className="import__kv-value">{TEXT.import.summary.savePolicyValue}</dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.file}</dt>
                    <dd className="import__kv-value">
                      {TEXT.import.selectedFile(selectedForSummary.name, selectedForSummary.size)}
                    </dd>
                  </div>
                </>
              ) : null}
              {busy ? (
                <>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.file}</dt>
                    <dd className="import__kv-value">{selected?.name ?? ''}</dd>
                  </div>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.status}</dt>
                    <dd className="import__kv-value">{TEXT.import.summary.uploadingValue}</dd>
                  </div>
                </>
              ) : null}
              {showJob && job !== null ? (
                <>
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.file}</dt>
                    <dd className="import__kv-value">{job.filename}</dd>
                  </div>
                  {currentSize !== null ? (
                    <div className="import__kv">
                      <dt className="import__kv-label">{TEXT.import.summary.size}</dt>
                      <dd className="import__kv-value">{TEXT.import.sizeBytes(currentSize)}</dd>
                    </div>
                  ) : null}
                  <div className="import__kv">
                    <dt className="import__kv-label">{TEXT.import.summary.type}</dt>
                    <dd className="import__kv-value">{fileTypeWord(job.filename)}</dd>
                  </div>
                  {job.state === 'failed' ? (
                    <div className="import__kv">
                      <dt className="import__kv-label">{TEXT.import.summary.failedStep}</dt>
                      <dd className="import__kv-value import__kv-value--danger">
                        {failedStepWord ?? TEXT.import.flow.process}
                      </dd>
                    </div>
                  ) : null}
                  {job.state === 'succeeded' ? (
                    <>
                      <div className="import__kv">
                        <dt className="import__kv-label">{TEXT.import.summary.importSteps}</dt>
                        <dd className="import__kv-value import__kv-value--ok">
                          {TEXT.import.summary.stepsDone(doneStepCount, job.steps.length)}
                        </dd>
                      </div>
                      <div className="import__kv">
                        <dt className="import__kv-label">{TEXT.import.summary.counts}</dt>
                        <dd className="import__kv-value">
                          {TEXT.import.summary.countsValue(
                            job.comment_count ?? 0,
                            job.opinion_count ?? 0,
                          )}
                        </dd>
                      </div>
                    </>
                  ) : null}
                </>
              ) : null}
            </dl>
          </section>

          <section className="import__card">
            <div className="import__card-head">
              <span className="import__card-title">
                <Icon name="info" />
                {TEXT.import.nextTitle}
              </span>
            </div>
            <ul className="import__tips">
              {(flowDone
                ? TEXT.import.tips.done
                : problem !== null
                  ? TEXT.import.tips.invalid
                  : busy
                    ? TEXT.import.tips.uploading
                    : jobFailed || (phase === 'failed' && job === null)
                      ? TEXT.import.tips.failed
                      : selected !== null
                        ? TEXT.import.tips.preview
                        : TEXT.import.tips.idle
              ).map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          </section>
        </aside>
      </div>
    </section>
  )
}
