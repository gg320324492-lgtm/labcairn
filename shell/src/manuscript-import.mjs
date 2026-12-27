/**
 * The import bridge: the shell's half of the answer §7.4 asks for.
 *
 * **Why the shell, and not a route.** The service reads supplied material from
 * the workspace's source roots, and those roots are read-only to it
 * (`src/labcairn/workspace/readonly.py`); no route accepts bytes
 * (`src/labcairn/api/routes.py`). The file therefore has to be in the source
 * root before the service can read it, and the application's own process is
 * what puts it there. The design's first step — 拷入工作区 — is this module
 * (`docs/design/ui-spec-2026-12-05.md` §4.2 and §7.4).
 *
 * **What the bridge may do.** Copy files the user chose through the system
 * dialog into the workspace's first declared source root. It never moves or
 * deletes, never accepts a destination path from the page, and never touches a
 * directory outside that root. Five extensions only — Word, PowerPoint, Excel,
 * Markdown, PDF — because those are the five the import screen offers: a type
 * the service's reader does not know is a promise the next step would break.
 * A same-named file in the root is renamed, not overwritten: the root may hold
 * material the task was built on.
 *
 * **Why the decisions live in functions a test can call.** `main.mjs` cannot
 * be imported by a witness, so the rules here are pure over injected (`fs`,
 * `path`, dialog) dependencies — the arrangement `window-state.mjs` and
 * `window-options.mjs` already use. The dialog's `filters` are advisory (a
 * user can type any name), so the extension check below, not the filter, is
 * what holds. The target check is a `path.resolve` plus a containment
 * comparison rather than a string-prefix test, because `/materials` and
 * `/materials-elsewhere` share a prefix and the comparison must not.
 */

import fs from 'node:fs'
import path from 'node:path'

import { senderIsAllowed } from './live-guard.mjs'

/** The one channel the preload's `importManuscript()` invokes. */
export const IMPORT_MANUSCRIPT_CHANNEL = 'shell:import-manuscript'

/** The five types the import screen offers (§4.2), one extension each. */
export const ALLOWED_EXTENSIONS = Object.freeze(['.docx', '.pptx', '.xlsx', '.md', '.pdf'])

/**
 * The largest file the bridge copies.
 *
 * The service's own read ceiling is `MAX_SOURCE_READ_BYTES = 96_000_000`
 * (`src/labcairn/security/capabilities.py:209`, read 2026-12-06). A larger
 * file would land in the source root and then be refused by every reader, so
 * the bridge refuses it at the door. The witness reads the Python constant
 * back and asserts the two agree, so neither side can move alone.
 */
export const MAX_IMPORT_BYTES = 96_000_000

/** The workspace's configuration, relative to the workspace root. */
export const WORKSPACE_CONFIG_SEGMENTS = Object.freeze(['.labcairn', 'workspace.json'])

/** The outcome vocabulary the page receives. */
export const IMPORT_STATUSES = Object.freeze(['imported', 'partial', 'refused', 'canceled'])

/**
 * The union of reasons either half may return: the main process's decisions,
 * and the two refusals the preload itself makes before asking.
 */
export const IMPORT_REFUSAL_REASONS = Object.freeze([
  // The main process.
  'arguments',
  'origin',
  'workspace-unavailable',
  'workspace-config-unreadable',
  'source-root-missing',
  'source-root-outside-workspace',
  'dialog-failed',
  // The hosted client has no local workspace to copy into; the page uploads
  // through the service's own import route instead.
  'hosted-mode',
  // The preload.
  'invalid-response',
  'ipc-failed',
])

/** Per-file reasons; a batch is `partial` when some entries carry one. */
export const FILE_REFUSAL_REASONS = Object.freeze([
  'unsupported-extension',
  'source-missing',
  'not-a-file',
  'too-large',
  'outside-source-root',
  'name-exhausted',
  'copy-failed',
  // The preload's fallback for a per-file reason it does not know. The main
  // process never emits it; listing it here keeps both halves' vocabulary in
  // one comparable list.
  'unknown',
])

/**
 * Whether `child` resolves strictly inside `parent`.
 *
 * `path.relative` is used rather than a string prefix: it answers the
 * `/materials` vs `/materials-elsewhere` case correctly, and on Windows it
 * compares case-insensitively, which is how the filesystem answers. Equality
 * is not "inside": the source root must sit inside the workspace, and a target
 * must sit inside the source root — not be it.
 */
export function isInsideDirectory(parent, child, pathImpl = path) {
  const relative = pathImpl.relative(pathImpl.resolve(parent), pathImpl.resolve(child))
  if (relative === '' || relative === '..') return false
  if (pathImpl.isAbsolute(relative)) return false
  return !relative.startsWith(`..${pathImpl.sep}`)
}

/**
 * The source root the copy may write to.
 *
 * The workspace's configuration declares its source roots as workspace-relative
 * names (`labcairn init` writes `["materials"]`, `src/labcairn/cli/commands.py`).
 * The bridge reads the first one rather than guessing `materials`, because a
 * workspace that was told a different name is a workspace whose service reads a
 * different directory. The declared root is then required to resolve inside the
 * workspace — a configuration that names `..` must not turn the bridge into a
 * writer outside the workspace it was given.
 *
 * @returns {{ ok: true, root: string } | { ok: false, reason: string }}
 */
export function resolveSourceRoot({ workspace, fsImpl = fs, pathImpl = path }) {
  if (typeof workspace !== 'string' || workspace.length === 0) {
    return { ok: false, reason: 'workspace-unavailable' }
  }
  const configPath = pathImpl.join(workspace, ...WORKSPACE_CONFIG_SEGMENTS)
  let config
  try {
    config = JSON.parse(fsImpl.readFileSync(configPath, 'utf8'))
  } catch {
    return { ok: false, reason: 'workspace-config-unreadable' }
  }
  const declared = config !== null && typeof config === 'object' ? config.source_dirs : null
  if (!Array.isArray(declared) || declared.length === 0) {
    return { ok: false, reason: 'source-root-missing' }
  }
  const first = declared[0]
  if (typeof first !== 'string' || first.trim().length === 0) {
    return { ok: false, reason: 'source-root-missing' }
  }
  const root = pathImpl.resolve(workspace, first)
  if (!isInsideDirectory(workspace, root, pathImpl)) {
    return { ok: false, reason: 'source-root-outside-workspace', root }
  }
  let stat
  try {
    stat = fsImpl.statSync(root)
  } catch {
    return { ok: false, reason: 'source-root-missing', root }
  }
  if (!stat.isDirectory()) {
    return { ok: false, reason: 'source-root-missing', root }
  }
  return { ok: true, root }
}

/**
 * The target a selected file's name maps to, or a refusal when it escapes.
 *
 * `planImport` derives the name with `path.basename`, so the check below is
 * the last line of defence rather than the first: it is what holds if a later
 * change ever lets a caller supply the name directly. The traversal case is
 * `..` — relative or absolute — and it is refused before anything is written.
 */
export function resolveImportTarget({ sourceRoot, name, pathImpl = path }) {
  if (typeof name !== 'string' || name.length === 0) {
    return { ok: false, reason: 'outside-source-root' }
  }
  const targetPath = pathImpl.resolve(sourceRoot, name)
  if (!isInsideDirectory(sourceRoot, targetPath, pathImpl)) {
    return { ok: false, reason: 'outside-source-root' }
  }
  return { ok: true, targetPath }
}

/**
 * A non-colliding target: the path itself, or `name (1).ext`, `name (2).ext`…
 *
 * `exists` is injected so the caller can make the "already planned in this
 * batch" files count as existing too; two files named `draft.docx` chosen from
 * two folders must not both claim `draft.docx`. The index stops at 999 and the
 * caller refuses rather than looping forever.
 */
export function uniqueTarget({ targetPath, exists, pathImpl = path }) {
  if (!exists(targetPath)) return { targetPath, renamed: false }
  const extension = pathImpl.extname(targetPath)
  const stem = targetPath.slice(0, targetPath.length - extension.length)
  for (let index = 1; index <= 999; index += 1) {
    const candidate = `${stem} (${index})${extension}`
    if (!exists(candidate)) return { targetPath: candidate, renamed: true }
  }
  return null
}

/**
 * Classify every chosen file before anything is copied.
 *
 * @param {object} options
 * @param {string[]} options.filePaths paths the dialog returned
 * @param {string} options.sourceRoot the validated source root
 * @param {object} [options.fsImpl]
 * @param {object} [options.pathImpl]
 * @param {number} [options.maxBytes] test seam for the size boundary; the
 *   shipped handler never passes it
 * @returns {{ accepted: object[], refused: object[] }}
 */
export function planImport({
  filePaths,
  sourceRoot,
  fsImpl = fs,
  pathImpl = path,
  maxBytes = MAX_IMPORT_BYTES,
}) {
  const accepted = []
  const refused = []
  const taken = new Set()
  // Lower-cased comparisons because the target platform is Windows and its
  // filesystem is case-insensitive: on a case-sensitive host the cost is a
  // needless suffix, never an overwrite.
  const exists = (candidate) => taken.has(candidate.toLowerCase()) || fsImpl.existsSync(candidate)

  for (const sourcePath of filePaths) {
    if (typeof sourcePath !== 'string' || sourcePath.length === 0) {
      refused.push({ sourcePath: String(sourcePath), name: '', reason: 'source-missing' })
      continue
    }
    const name = pathImpl.basename(sourcePath)
    const extension = pathImpl.extname(name).toLowerCase()
    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      refused.push({ sourcePath, name, reason: 'unsupported-extension' })
      continue
    }
    let stat
    try {
      stat = fsImpl.statSync(sourcePath)
    } catch {
      refused.push({ sourcePath, name, reason: 'source-missing' })
      continue
    }
    if (!stat.isFile()) {
      refused.push({ sourcePath, name, reason: 'not-a-file' })
      continue
    }
    if (stat.size > maxBytes) {
      refused.push({ sourcePath, name, reason: 'too-large' })
      continue
    }
    const resolved = resolveImportTarget({ sourceRoot, name, pathImpl })
    if (!resolved.ok) {
      refused.push({ sourcePath, name, reason: resolved.reason })
      continue
    }
    const unique = uniqueTarget({ targetPath: resolved.targetPath, exists, pathImpl })
    if (unique === null) {
      refused.push({ sourcePath, name, reason: 'name-exhausted' })
      continue
    }
    taken.add(unique.targetPath.toLowerCase())
    accepted.push({
      sourcePath,
      name,
      targetPath: unique.targetPath,
      targetName: pathImpl.basename(unique.targetPath),
      renamed: unique.renamed,
    })
  }
  return { accepted, refused }
}

/** Copy the plan. A failed copy is one refused file, not an aborted batch. */
export function performImport({ plan, fsImpl = fs }) {
  const imported = []
  const refused = [...plan.refused]
  for (const item of plan.accepted) {
    try {
      fsImpl.copyFileSync(item.sourcePath, item.targetPath)
      imported.push({ name: item.name, targetName: item.targetName, renamed: item.renamed })
    } catch {
      refused.push({ sourcePath: item.sourcePath, name: item.name, reason: 'copy-failed' })
    }
  }
  return { imported, refused }
}

/**
 * The whole action, minus the dialog: resolve the root, plan, copy.
 *
 * The summary is the page's contract and carries names and codes only — no
 * absolute paths, no file contents, nothing the page did not ask to know.
 *
 * @returns {{ status: string, refusal?: string, imported: object[], refused: object[] }}
 */
export function importSelectedFiles({ filePaths, workspace, fsImpl = fs, pathImpl = path }) {
  if (!Array.isArray(filePaths) || filePaths.length === 0) {
    return { status: 'canceled', imported: [], refused: [] }
  }
  const sourceRoot = resolveSourceRoot({ workspace, fsImpl, pathImpl })
  if (!sourceRoot.ok) {
    return { status: 'refused', refusal: sourceRoot.reason, imported: [], refused: [] }
  }
  const plan = planImport({ filePaths, sourceRoot: sourceRoot.root, fsImpl, pathImpl })
  const { imported, refused } = performImport({ plan, fsImpl })
  const status = imported.length === 0 ? 'refused' : refused.length === 0 ? 'imported' : 'partial'
  return { status, imported, refused }
}

/**
 * The dialog's options. The filter is a convenience; the extension check in
 * `planImport` is the rule, because the filter can be bypassed by typing a
 * name. The labels are Chinese (the interface's language); extensions stay
 * as the filesystem spells them.
 */
export function importDialogOptions() {
  return {
    title: '导入文稿',
    buttonLabel: '导入',
    properties: ['openFile', 'multiSelections'],
    filters: [
      {
        name: '文稿（Word、PowerPoint、Excel、Markdown、PDF）',
        extensions: ALLOWED_EXTENSIONS.map((extension) => extension.slice(1)),
      },
    ],
  }
}

/**
 * The main process's half of the bridge.
 *
 * The decisions are here rather than in `main.mjs` so a witness can drive them
 * with a fake sender and a fake dialog — `main.mjs` cannot be imported by a
 * test, and a decision that only exists there is a decision whose removal no
 * witness can see. The origin check is the guard's own: a frame the shell did
 * not load must not be able to open a file dialog or write into the workspace.
 * The call takes no arguments, and one that carries any is refused before the
 * dialog opens.
 */
export function createImportIpcHandler({
  allowedOrigins,
  senderOf,
  chooseFiles,
  workspace,
  hosted = false,
  fsImpl = fs,
  pathImpl = path,
  log = () => {},
}) {
  return async function handleImport(event, ...args) {
    if (args.length !== 0) {
      log('refused import arguments')
      return { status: 'refused', refusal: 'arguments', imported: [], refused: [] }
    }
    const sender = senderOf(event)
    const origin = sender === null || sender === undefined ? null : sender.origin
    if (!senderIsAllowed(origin, allowedOrigins())) {
      log(`refused import origin ${String(origin)}`)
      return { status: 'refused', refusal: 'origin', imported: [], refused: [] }
    }
    if (typeof hosted === 'function' ? hosted() : hosted === true) {
      log('refused import in hosted mode')
      return { status: 'refused', refusal: 'hosted-mode', imported: [], refused: [] }
    }
    let choice
    try {
      choice = await chooseFiles()
    } catch (error) {
      log(`refused import dialog: ${String(error?.message ?? error)}`)
      return { status: 'refused', refusal: 'dialog-failed', imported: [], refused: [] }
    }
    if (choice === null || typeof choice !== 'object' || choice.canceled === true) {
      log('import canceled')
      return { status: 'canceled', imported: [], refused: [] }
    }
    const result = importSelectedFiles({
      filePaths: Array.isArray(choice.filePaths) ? choice.filePaths : [],
      workspace: typeof workspace === 'function' ? workspace() : workspace,
      fsImpl,
      pathImpl,
    })
    log(
      `import ${result.status} imported=${result.imported.length} ` +
        `refused=${result.refused.length}${result.refusal ? `: ${result.refusal}` : ''}`,
    )
    return result
  }
}