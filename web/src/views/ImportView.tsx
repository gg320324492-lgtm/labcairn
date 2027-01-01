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
 */

import { useCallback, useEffect, useId, useRef, useState } from 'react'
import type { ChangeEvent, JSX, ReactNode } from 'react'

import { Icon } from '../accounts/Icons'
import { ApiRefusal, api, describeError } from '../api/client'
import type { ImportContext, ImportJob, ImportList, ImportStep } from '../api/generated'
import { API_PATHS } from '../api/paths'
import { cx } from '../app/classNames'
import { TEXT } from '../app/strings'

/** One of the three overview steps' states. */
type OverviewState = 'waiting' | 'working' | 'done' | 'refused' | 'service' | 'canceled'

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

/** One step of the three-step overview. */
function OverviewStep(props: {
  readonly index: number
  readonly name: string
  readonly does: string
  readonly state: string
  readonly stateWord: string
}): JSX.Element {
  return (
    <li className={cx('import__step', `import__step--${props.state}`)}>
      <p className="import__step-head">
        <span className="import__step-number" aria-hidden="true">
          {props.index}
        </span>
        <span className="import__step-name">{props.name}</span>
        <span className="import__step-state">{props.stateWord}</span>
      </p>
      <p className="import__step-does">{props.does}</p>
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
  const [copied, setCopied] = useState(false)
  const [copyFailed, setCopyFailed] = useState(false)
  const inputRef = useRef<HTMLInputElement | null>(null)
  const nameDirtyRef = useRef(false)
  const selectionRef = useRef(0)
  const onTaskSelectedRef = useRef(onTaskSelected)
  const titleId = useId()
  const previewId = useId()
  const bridge = shellBridge()
  const screenWorkspace = workspaceId === null || workspaceId === '' ? null : workspaceId

  useEffect(() => {
    onTaskSelectedRef.current = onTaskSelected
  }, [onTaskSelected])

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
      setCopied(false)
      setCopyFailed(false)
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
    setError(null)
    setDiagnostic(null)
    setCopied(false)
    setCopyFailed(false)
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

  const copyDiagnostic = useCallback((): void => {
    if (diagnostic === null) return
    const clipboard = navigator.clipboard
    if (clipboard === undefined || typeof clipboard.writeText !== 'function') {
      setCopied(false)
      setCopyFailed(true)
      return
    }
    try {
      void clipboard.writeText(diagnostic).then(
        () => {
          setCopied(true)
          setCopyFailed(false)
        },
        () => {
          setCopied(false)
          setCopyFailed(true)
        },
      )
    } catch {
      setCopied(false)
      setCopyFailed(true)
    }
  }, [diagnostic])

  useEffect(() => {
    onProjectName?.(
      selected === null ? null : projectName.trim() === '' ? null : projectName.trim(),
    )
  }, [onProjectName, projectName, selected])

  const ready = context?.workspace_ready === true
  const busy = phase === 'uploading'
  const canStart = selected !== null && selected.problem === null && ready && !busy
  const [overviewCopy, overviewParse, overviewLocate] = overviewStates(job, phase)
  const failureMapped =
    job !== null && job.state === 'failed' && importProblemText(job.error_code) !== null
  const rawFailure = job !== null && job.state === 'failed' ? (job.error_message ?? null) : null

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
        <label className="button import__choose-button" htmlFor={`${titleId}-file`}>
          <Icon name="file" />
          {busy ? TEXT.import.starting : TEXT.import.choose}
        </label>
        <p className="import__types">{TEXT.import.types}</p>
      </div>

      <p className="import__methods">{TEXT.import.inputMethods}</p>

      {contextError !== null ? (
        <p className="import__notice import__notice--refusal" role="alert">
          {TEXT.import.contextFailed}
          {contextError}
        </p>
      ) : null}

      {context !== null && !context.workspace_ready ? (
        <div className="import__notice import__notice--refusal" role="alert">
          <p className="import__notice-line">{TEXT.import.notReady}</p>
          <p className="import__notice-line">{remedyOf(context)}</p>
          <p className="import__fact">
            <span className="import__fact-label">{TEXT.import.workspaceLabel}</span>
            <span className="import__path">{context.workspace_path}</span>
          </p>
          {context.diagnostic_id !== null && context.diagnostic_id !== undefined ? (
            <p className="import__diagnostic">
              <span>{TEXT.import.diagnosticLabel}</span>
              <code className="import__diagnostic-code">{context.diagnostic_id}</code>
            </p>
          ) : null}
        </div>
      ) : null}

      {selected !== null ? (
        <section className="import__preview" aria-labelledby={previewId}>
          <h2 className="import__preview-title" id={previewId}>
            {TEXT.import.previewLabel}
          </h2>
          {selected.problem !== null ? (
            <p className="import__notice import__notice--refusal" role="alert">
              {TEXT.import.problems[selected.problem]}
            </p>
          ) : null}
          <label className="import__field">
            <span className="import__field-label">{TEXT.import.projectNameLabel}</span>
            <input
              className="import__project-input"
              type="text"
              value={projectName}
              onChange={(event) => {
                nameDirtyRef.current = true
                setProjectName(event.target.value)
              }}
              disabled={busy}
            />
          </label>
          <dl className="import__facts">
            <div className="import__fact">
              <dt className="import__fact-label">{TEXT.import.workspaceLabel}</dt>
              <dd className="import__path">{context?.workspace_path ?? TEXT.import.unknownPath}</dd>
            </div>
            <div className="import__fact">
              <dt className="import__fact-label">{TEXT.import.targetLabel}</dt>
              <dd className="import__path">{context?.target_path ?? TEXT.import.unknownPath}</dd>
            </div>
            <div className="import__fact">
              <dt className="import__fact-label">{TEXT.import.filesLabel}</dt>
              <dd>
                <ul className="import__selected-files">
                  <li className="import__selected-file">
                    {TEXT.import.selectedFile(selected.name, selected.size)}
                  </li>
                </ul>
              </dd>
            </div>
          </dl>
          {context !== null &&
          context.target_name !== '' &&
          context.target_name !== selected.name ? (
            <p className="import__notice import__notice--ok" role="status">
              {TEXT.import.renamed(selected.name, context.target_name)}
            </p>
          ) : null}
          {context?.duplicate === true ? (
            <p className="import__notice import__notice--ok" role="status">
              {TEXT.import.duplicatePreview(context.duplicate_project_name ?? context.project_name)}
            </p>
          ) : null}
          <div className="import__actions">
            <button
              className="button import__start-button"
              type="button"
              disabled={!canStart}
              onClick={upload}
            >
              {busy ? TEXT.import.starting : TEXT.import.start}
            </button>
            <button
              className="button import__retry-button"
              type="button"
              disabled={busy}
              onClick={() => inputRef.current?.click()}
            >
              {TEXT.import.chooseAgain}
            </button>
          </div>
        </section>
      ) : null}

      {job !== null ? (
        <section className="import__job" aria-label={TEXT.import.jobTitle}>
          <p className="import__job-head">
            <span className="import__job-title">{TEXT.import.jobTitle}</span>
            <span className={cx('import__job-state', `import__job-state--${job.state}`)}>
              {jobStateWord(job.state)}
            </span>
          </p>
          <p
            className={cx(
              'import__job-summary',
              job.state === 'failed' && 'import__result--refusal',
            )}
            role={job.state === 'failed' ? 'alert' : 'status'}
          >
            {job.state === 'succeeded'
              ? TEXT.import.jobSucceeded(job.project_name)
              : job.state === 'failed'
                ? `${TEXT.import.jobFailed}${jobFailureText(job) ?? ''}`
                : TEXT.import.jobRunning}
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
            <p className="import__notice import__notice--ok" role="status">
              {TEXT.import.renamed(job.filename, job.target_name)}
            </p>
          ) : null}
          {noticeOf(job) !== null ? (
            <p className="import__notice import__notice--ok" role="status">
              {noticeOf(job)}
            </p>
          ) : null}
          {job.duplicate === true ? (
            <p className="import__notice import__notice--ok" role="status">
              {TEXT.import.duplicateJob(job.project_name)}
            </p>
          ) : null}
          {failureMapped && rawFailure !== null ? (
            <details className="import__technical">
              <summary>{TEXT.import.technicalDetails}</summary>
              <p className="import__technical-line">
                <span className="import__technical-label">{TEXT.import.technicalErrorLabel}</span>
                <code className="import__technical-code">{rawFailure}</code>
              </p>
            </details>
          ) : null}
          {diagnostic !== null ? (
            <p className="import__diagnostic">
              <span>{TEXT.import.diagnosticLabel}</span>
              <code className="import__diagnostic-code">{diagnostic}</code>
              <button className="button import__copy-button" type="button" onClick={copyDiagnostic}>
                {copied ? TEXT.import.copiedDiagnostic : TEXT.import.copyDiagnostic}
              </button>
              {copyFailed ? (
                <span className="import__copy-feedback" role="status">
                  {TEXT.import.copyDiagnosticFailed}
                </span>
              ) : null}
            </p>
          ) : null}
          <ol className="import__job-steps" aria-label={TEXT.import.jobStepsLabel}>
            {job.steps.map((step) => {
              const duplicateFailure =
                job.state === 'failed' &&
                step.state === 'failed' &&
                (step.detail === job.error_message || failureMapped)
              return (
                <li
                  className={cx('import__job-step', `import__job-step--${step.state ?? 'pending'}`)}
                  key={step.name}
                >
                  <span className="import__job-step-name">{stepName(step.name)}</span>
                  <span className="import__job-step-state">{stepStateWord(step.state)}</span>
                  {step.detail !== null && step.detail !== undefined && !duplicateFailure ? (
                    <span className="import__job-step-detail">{step.detail}</span>
                  ) : null}
                </li>
              )
            })}
          </ol>
          {job.state === 'succeeded' && onOpenReview !== undefined ? (
            <button
              className="button import__start-button"
              type="button"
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
            </button>
          ) : null}
          {job.state === 'failed' && selected !== null ? (
            <button
              className="button import__retry-button"
              type="button"
              disabled={busy || !ready}
              onClick={upload}
            >
              {TEXT.import.retry}
            </button>
          ) : null}
        </section>
      ) : null}

      {error !== null && job === null ? (
        <div className="import__notice import__notice--refusal" role="alert">
          <p className="import__notice-line">
            {TEXT.import.uploadFailed}
            {error}
          </p>
          {diagnostic !== null ? (
            <p className="import__diagnostic">
              <span>{TEXT.import.diagnosticLabel}</span>
              <code className="import__diagnostic-code">{diagnostic}</code>
              <button className="button import__copy-button" type="button" onClick={copyDiagnostic}>
                {copied ? TEXT.import.copiedDiagnostic : TEXT.import.copyDiagnostic}
              </button>
              {copyFailed ? (
                <span className="import__copy-feedback" role="status">
                  {TEXT.import.copyDiagnosticFailed}
                </span>
              ) : null}
            </p>
          ) : null}
        </div>
      ) : null}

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

      <ol className="import__steps" aria-label={TEXT.import.stepsLabel}>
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
    </section>
  )
}
