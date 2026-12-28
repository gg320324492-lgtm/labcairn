/**
 * The import bridge: what it copies, and the five ways it refuses.
 *
 * **Why this file exists.** Design §7.4 is one sentence — the service has no
 * route that accepts bytes, so the application's own process must put the file
 * in the workspace's source root. That sentence is a write into the user's
 * workspace, which makes every rule around it a property rather than a
 * courtesy: five extensions, inside the source root, bounded size, no
 * overwrite, and a cancel that copies nothing. Each rule has a case below, and
 * a mutation that removes the rule reddens one.
 *
 * **What is not faked.** The copy cases use real files in real temporary
 * directories: a same-named file is a real file whose bytes are read back, and
 * a traversal is measured by asking the filesystem whether anything appeared
 * outside the workspace. The size boundary and the failing copy inject `fs`
 * only where a real 96 MB file or a real EACCES would make the witness slower
 * or machine-dependent than the property.
 *
 * **Where the boundaries are read, not copied.** The size ceiling is the
 * service's own `MAX_SOURCE_READ_BYTES`, and the test reads the Python
 * constant back. The preload's closed vocabularies are compared with the
 * module's exported lists, because a sandboxed preload cannot import the
 * module and a copy nobody watches is a copy that drifts.
 */

import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

import {
  ALLOWED_EXTENSIONS,
  FILE_REFUSAL_REASONS,
  IMPORT_REFUSAL_REASONS,
  IMPORT_STATUSES,
  MAX_IMPORT_BYTES,
  WORKSPACE_CONFIG_SEGMENTS,
  createImportIpcHandler,
  importDialogOptions,
  importSelectedFiles,
  isInsideDirectory,
  planImport,
  resolveImportTarget,
  resolveSourceRoot,
} from '../src/manuscript-import.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SHELL_SRC = path.join(HERE, '..', 'src')

/** A shard case sorts its own temp directories and removes them afterwards. */
function scratch(t, prefix) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), prefix))
  t.after(() => fs.rmSync(directory, { recursive: true, force: true }))
  return directory
}

/**
 * A workspace the way `labcairn init` leaves it: a config declaring its source
 * roots, and the first of them created.
 */
function makeWorkspace(t, { sourceDirs = ['materials'], createRoot = true } = {}) {
  const workspace = scratch(t, 'labcairn-import-ws-')
  fs.mkdirSync(path.join(workspace, WORKSPACE_CONFIG_SEGMENTS[0]), { recursive: true })
  fs.writeFileSync(
    path.join(workspace, ...WORKSPACE_CONFIG_SEGMENTS),
    JSON.stringify({ source_dirs: sourceDirs }),
  )
  if (createRoot && typeof sourceDirs[0] === 'string') {
    fs.mkdirSync(path.join(workspace, sourceDirs[0]), { recursive: true })
  }
  return workspace
}

/** A real file with real bytes, in a directory of its own. */
function makeFile(t, directory, name, content = `bytes of ${name}`) {
  fs.mkdirSync(directory, { recursive: true })
  const file = path.join(directory, name)
  fs.writeFileSync(file, content)
  return file
}

const SOURCE_ROOT = (workspace) => path.join(workspace, 'materials')

// --------------------------------------------------------------------------
// The copy it allows.
// --------------------------------------------------------------------------

test('the five offered extensions are copied into the declared source root, not moved', (t) => {
  const workspace = makeWorkspace(t)
  const incoming = scratch(t, 'labcairn-import-in-')
  const files = ALLOWED_EXTENSIONS.map((extension) =>
    makeFile(t, incoming, `draft${extension}`, `bytes of ${extension}`),
  )

  const result = importSelectedFiles({ filePaths: files, workspace })

  assert.equal(result.status, 'imported')
  assert.deepEqual(result.refused, [])
  assert.equal(result.imported.length, ALLOWED_EXTENSIONS.length)
  for (const extension of ALLOWED_EXTENSIONS) {
    assert.equal(
      fs.readFileSync(path.join(SOURCE_ROOT(workspace), `draft${extension}`), 'utf8'),
      `bytes of ${extension}`,
      `the copy of draft${extension} does not carry the source's bytes`,
    )
    assert.ok(
      fs.existsSync(path.join(incoming, `draft${extension}`)),
      `draft${extension} left the directory it was chosen from: the file was moved, not copied`,
    )
  }
})

test('the source root is read from the workspace config, not guessed as "materials"', (t) => {
  const workspace = makeWorkspace(t, { sourceDirs: ['papers'] })
  const file = makeFile(t, scratch(t, 'labcairn-import-in-'), 'draft.md')

  const resolved = resolveSourceRoot({ workspace })
  assert.deepEqual(resolved, { ok: true, root: path.join(workspace, 'papers') })

  const result = importSelectedFiles({ filePaths: [file], workspace })
  assert.equal(result.status, 'imported')
  assert.ok(fs.existsSync(path.join(workspace, 'papers', 'draft.md')))
  assert.ok(!fs.existsSync(path.join(workspace, 'materials')), 'a directory the config never named was created')
})

// --------------------------------------------------------------------------
// Refusal one: the extension.
// --------------------------------------------------------------------------

test('a type outside the five is refused by the rule, not merely by the dialog filter', (t) => {
  const workspace = makeWorkspace(t)
  const incoming = scratch(t, 'labcairn-import-in-')
  const accepted = makeFile(t, incoming, 'notes.md', 'a manuscript')
  const refused = [
    makeFile(t, incoming, 'notes.txt', 'plain text is a type the screen does not offer'),
    makeFile(t, incoming, 'paper.doc', 'the old Word format is not one of the five'),
    makeFile(t, incoming, 'deck.ppt', 'the old PowerPoint format is not one of the five'),
    makeFile(t, incoming, 'run.exe', 'not a manuscript at all'),
  ]

  const result = importSelectedFiles({ filePaths: [...refused, accepted], workspace })

  assert.equal(result.status, 'partial', 'one accepted file and four refusals is a partial import')
  assert.deepEqual(
    result.imported.map((entry) => entry.name),
    ['notes.md'],
  )
  assert.deepEqual(
    result.refused.map((entry) => entry.reason),
    ['unsupported-extension', 'unsupported-extension', 'unsupported-extension', 'unsupported-extension'],
  )
  for (const entry of refused) {
    assert.ok(
      !fs.existsSync(path.join(SOURCE_ROOT(workspace), path.basename(entry))),
      `${path.basename(entry)} was copied although its type is outside the five`,
    )
  }
})

test('the dialog filter and the rule name the same five extensions', () => {
  const options = importDialogOptions()
  assert.deepEqual(options.properties, ['openFile', 'multiSelections'])
  assert.equal(options.title, '导入文稿')
  assert.deepEqual(
    options.filters[0].extensions,
    ALLOWED_EXTENSIONS.map((extension) => extension.slice(1)),
    'the filter offers a different set from the one the rule accepts',
  )
})

// --------------------------------------------------------------------------
// Refusal two: the traversal.
// --------------------------------------------------------------------------

test('a target that resolves outside the source root is refused before any copy', () => {
  const sourceRoot = path.join(os.tmpdir(), 'labcairn-import-root-for-traversal')

  const relativeEscape = path.join('..', 'evil.docx')
  assert.deepEqual(resolveImportTarget({ sourceRoot, name: relativeEscape }), {
    ok: false,
    reason: 'outside-source-root',
  })

  const absoluteEscape = path.resolve(os.tmpdir(), 'evil.docx')
  assert.equal(resolveImportTarget({ sourceRoot, name: absoluteEscape }).ok, false)

  const plain = resolveImportTarget({ sourceRoot, name: 'draft.docx' })
  assert.deepEqual(plain, { ok: true, targetPath: path.resolve(sourceRoot, 'draft.docx') })
})

test('containment is component-wise: a shared string prefix is not inside', () => {
  const parent = path.join(os.tmpdir(), 'materials')
  assert.equal(isInsideDirectory(parent, path.join(parent, 'draft.docx')), true)
  assert.equal(isInsideDirectory(parent, path.join(os.tmpdir(), 'materials-elsewhere', 'draft.docx')), false)
  assert.equal(isInsideDirectory(parent, parent), false)
})

test('a workspace config whose source root escapes the workspace writes nothing outside it', (t) => {
  const outside = scratch(t, 'labcairn-import-outside-')
  const workspace = makeWorkspace(t, {
    sourceDirs: [path.join('..', path.basename(outside))],
    createRoot: false,
  })
  const file = makeFile(t, scratch(t, 'labcairn-import-in-'), 'draft.md')

  const result = importSelectedFiles({ filePaths: [file], workspace })

  assert.equal(result.status, 'refused')
  assert.equal(result.refusal, 'source-root-outside-workspace')
  assert.ok(
    !fs.existsSync(path.join(outside, 'draft.md')),
    'the bridge followed the config out of the workspace and wrote there',
  )
})

// --------------------------------------------------------------------------
// Refusal three: the size.
// --------------------------------------------------------------------------

test('a file above the ceiling is refused', (t) => {
  const workspace = makeWorkspace(t)
  const incoming = scratch(t, 'labcairn-import-in-')
  const small = makeFile(t, incoming, 'small.pdf', 'tiny')
  const large = makeFile(t, incoming, 'large.pdf', 'x'.repeat(64))

  const plan = planImport({
    filePaths: [large, small],
    sourceRoot: SOURCE_ROOT(workspace),
    maxBytes: 63,
  })

  assert.deepEqual(
    plan.refused.map((entry) => [entry.name, entry.reason]),
    [['large.pdf', 'too-large']],
  )
  assert.deepEqual(
    plan.accepted.map((entry) => entry.name),
    ['small.pdf'],
  )
})

test("the ceiling is the service's own read ceiling, not a second number", () => {
  const capabilities = fs.readFileSync(
    path.join(HERE, '..', '..', 'src', 'labcairn', 'security', 'capabilities.py'),
    'utf8',
  )
  const match = capabilities.match(/MAX_SOURCE_READ_BYTES[^=\n]*=\s*([0-9_]+)/)
  assert.ok(match, 'MAX_SOURCE_READ_BYTES is no longer readable in capabilities.py — the reading moved')
  assert.equal(
    MAX_IMPORT_BYTES,
    Number(match[1].replaceAll('_', '')),
    'the bridge accepts files the service cannot read, or refuses files it can',
  )
})

// --------------------------------------------------------------------------
// Refusal four: the name that already exists.
// --------------------------------------------------------------------------

test('a same-named file is renamed and the file already in the root is untouched', (t) => {
  const workspace = makeWorkspace(t)
  const root = SOURCE_ROOT(workspace)
  fs.writeFileSync(path.join(root, 'notes.md'), 'the material the task was built on')
  const incoming = makeFile(t, scratch(t, 'labcairn-import-in-'), 'notes.md', 'the new manuscript')

  const result = importSelectedFiles({ filePaths: [incoming], workspace })

  assert.equal(result.status, 'imported')
  assert.deepEqual(result.imported[0], { name: 'notes.md', targetName: 'notes (1).md', renamed: true })
  assert.equal(
    fs.readFileSync(path.join(root, 'notes.md'), 'utf8'),
    'the material the task was built on',
    'the import overwrote a file the workspace already held',
  )
  assert.equal(fs.readFileSync(path.join(root, 'notes (1).md'), 'utf8'), 'the new manuscript')
})

test('two chosen files with one name do not claim one target', (t) => {
  const workspace = makeWorkspace(t)
  const first = makeFile(t, scratch(t, 'labcairn-import-a-'), 'draft.docx', 'from folder A')
  const second = makeFile(t, scratch(t, 'labcairn-import-b-'), 'draft.docx', 'from folder B')

  const result = importSelectedFiles({ filePaths: [first, second], workspace })

  assert.equal(result.status, 'imported')
  assert.deepEqual(
    result.imported.map((entry) => [entry.name, entry.targetName, entry.renamed]),
    [
      ['draft.docx', 'draft.docx', false],
      ['draft.docx', 'draft (1).docx', true],
    ],
  )
  assert.equal(fs.readFileSync(path.join(SOURCE_ROOT(workspace), 'draft.docx'), 'utf8'), 'from folder A')
  assert.equal(fs.readFileSync(path.join(SOURCE_ROOT(workspace), 'draft (1).docx'), 'utf8'), 'from folder B')
})

// --------------------------------------------------------------------------
// Refusal five: the cancel.
// --------------------------------------------------------------------------

test('a canceled dialog imports nothing and does not touch the workspace', async () => {
  let chooserCalls = 0
  const handler = createImportIpcHandler({
    allowedOrigins: () => new Set(['http://127.0.0.1:5173']),
    senderOf: () => ({ origin: 'http://127.0.0.1:5173' }),
    chooseFiles: async () => {
      chooserCalls += 1
      return { canceled: true, filePaths: [] }
    },
    // If the cancel path fell through to the copy, this workspace would
    // answer `workspace-config-unreadable` instead of `canceled`.
    workspace: () => path.join(os.tmpdir(), 'labcairn-import-workspace-that-does-not-exist'),
  })

  const result = await handler({})

  assert.deepEqual(result, { status: 'canceled', imported: [], refused: [] })
  assert.equal(chooserCalls, 1)
})

test('a cancel wins even when the dialog also names files, and nothing is copied', async (t) => {
  // The lower layer also treats an empty selection as canceled, so this case
  // is what makes the handler's own cancel branch load-bearing: a dialog that
  // answers `canceled: true` beside a path must not import the path.
  const workspace = makeWorkspace(t)
  const chosen = makeFile(t, scratch(t, 'labcairn-import-in-'), 'draft.md', 'must not be copied')
  let chooserCalls = 0
  const handler = createImportIpcHandler({
    allowedOrigins: () => new Set(['http://127.0.0.1:5173']),
    senderOf: () => ({ origin: 'http://127.0.0.1:5173' }),
    chooseFiles: async () => {
      chooserCalls += 1
      return { canceled: true, filePaths: [chosen] }
    },
    workspace: () => workspace,
  })

  const result = await handler({})

  assert.deepEqual(result, { status: 'canceled', imported: [], refused: [] })
  assert.equal(chooserCalls, 1)
  assert.ok(
    !fs.existsSync(path.join(SOURCE_ROOT(workspace), 'draft.md')),
    'a canceled dialog with a stale path imported the file',
  )
})

// --------------------------------------------------------------------------
// The handler's own refusals: origin, arguments, a workspace it cannot read.
// --------------------------------------------------------------------------

test('a sender the shell did not load cannot open the dialog', async () => {
  let chooserCalls = 0
  const handler = createImportIpcHandler({
    allowedOrigins: () => new Set(['http://127.0.0.1:5173']),
    senderOf: () => ({ origin: 'http://evil.example' }),
    chooseFiles: async () => {
      chooserCalls += 1
      return { canceled: true, filePaths: [] }
    },
    workspace: () => '/no/such/workspace',
  })

  const result = await handler({})

  assert.deepEqual(result, { status: 'refused', refusal: 'origin', imported: [], refused: [] })
  assert.equal(chooserCalls, 0, 'a foreign frame opened a file dialog')
})

test('the action takes no arguments, and one that carries any is refused before the dialog', async () => {
  let chooserCalls = 0
  const handler = createImportIpcHandler({
    allowedOrigins: () => new Set(['http://127.0.0.1:5173']),
    senderOf: () => ({ origin: 'http://127.0.0.1:5173' }),
    chooseFiles: async () => {
      chooserCalls += 1
      return { canceled: true, filePaths: [] }
    },
    workspace: () => '/no/such/workspace',
  })

  const result = await handler({}, 'C:\\Windows\\notepad.exe')

  assert.deepEqual(result, { status: 'refused', refusal: 'arguments', imported: [], refused: [] })
  assert.equal(chooserCalls, 0, 'an argument was accepted as a file path')
})

test('a workspace with no readable config is a refusal that names the config', async (t) => {
  const workspace = scratch(t, 'labcairn-import-bare-')
  const handler = createImportIpcHandler({
    allowedOrigins: () => new Set(['http://127.0.0.1:5173']),
    senderOf: () => ({ origin: 'http://127.0.0.1:5173' }),
    chooseFiles: async () => ({ canceled: false, filePaths: ['unused.md'] }),
    workspace: () => workspace,
  })

  const result = await handler({})

  assert.deepEqual(result, { status: 'refused', refusal: 'workspace-config-unreadable', imported: [], refused: [] })
})

test('a declared source root that is missing is a refusal, not a directory the bridge invents', (t) => {
  const workspace = makeWorkspace(t, { createRoot: false })
  const file = makeFile(t, scratch(t, 'labcairn-import-in-'), 'draft.md')

  const result = importSelectedFiles({ filePaths: [file], workspace })

  assert.equal(result.status, 'refused')
  assert.equal(result.refusal, 'source-root-missing')
  assert.ok(!fs.existsSync(SOURCE_ROOT(workspace)), 'the bridge created a directory the config declared but did not have')
})

// --------------------------------------------------------------------------
// The rest of the per-file vocabulary.
// --------------------------------------------------------------------------

test('a directory named like a manuscript, a missing file and a failed copy are per-file refusals', (t) => {
  const workspace = makeWorkspace(t)
  const incoming = scratch(t, 'labcairn-import-in-')
  const directoryNamedLikeAFile = path.join(incoming, 'folder.pdf')
  fs.mkdirSync(directoryNamedLikeAFile)
  const missing = path.join(incoming, 'ghost.md')
  const real = makeFile(t, incoming, 'real.md', 'copied')

  const plan = planImport({
    filePaths: [directoryNamedLikeAFile, missing, real],
    sourceRoot: SOURCE_ROOT(workspace),
  })
  assert.deepEqual(
    plan.refused.map((entry) => entry.reason),
    ['not-a-file', 'source-missing'],
  )

  const failingFs = {
    readFileSync: fs.readFileSync,
    statSync: fs.statSync,
    existsSync: fs.existsSync,
    copyFileSync() {
      throw new Error('EACCES: permission denied')
    },
  }
  const result = importSelectedFiles({ filePaths: [real], workspace, fsImpl: failingFs })
  assert.equal(result.status, 'refused')
  assert.deepEqual(
    result.refused.map((entry) => entry.reason),
    ['copy-failed'],
  )
})

// --------------------------------------------------------------------------
// The two vocabularies the halves share, and one allowed end-to-end call.
// --------------------------------------------------------------------------

test("the preload's closed vocabularies are the module's, read back from both files", () => {
  const preload = fs.readFileSync(path.join(SHELL_SRC, 'preload.cjs'), 'utf8')
  const readSet = (name) => {
    const match = preload.match(new RegExp(`const ${name} = new Set\\(\\[([\\s\\S]*?)\\]\\)`))
    assert.ok(match, `${name} is no longer a Set literal in the preload — the scan shape changed`)
    return [...match[1].matchAll(/'([^']+)'/g)].map((match2) => match2[1]).sort()
  }
  assert.deepEqual(readSet('IMPORT_STATUSES'), [...IMPORT_STATUSES].sort())
  assert.deepEqual(readSet('IMPORT_REFUSAL_REASONS'), [...IMPORT_REFUSAL_REASONS].sort())
  assert.deepEqual(readSet('FILE_REFUSAL_REASONS'), [...FILE_REFUSAL_REASONS].sort())
})

test('a hosted client refuses the local bridge and opens no dialog', async (t) => {
  const workspace = makeWorkspace(t)
  const chosen = makeFile(t, scratch(t, 'labcairn-import-in-'), 'draft.md', 'must not be copied')
  let chooserCalls = 0
  const handler = createImportIpcHandler({
    allowedOrigins: () => new Set(['https://labcairn.example.com']),
    senderOf: () => ({ origin: 'https://labcairn.example.com' }),
    chooseFiles: async () => {
      chooserCalls += 1
      return { canceled: false, filePaths: [chosen] }
    },
    workspace: () => workspace,
    hosted: () => true,
  })

  const result = await handler({})

  assert.deepEqual(result, { status: 'refused', refusal: 'hosted-mode', imported: [], refused: [] })
  assert.equal(chooserCalls, 0, 'the hosted bridge opened a local file dialog')
  assert.ok(
    !fs.existsSync(path.join(SOURCE_ROOT(workspace), 'draft.md')),
    'the hosted bridge copied into a local workspace',
  )
})

test('an allowed sender gets the dialog, and the chosen file lands in the source root', async (t) => {
  const workspace = makeWorkspace(t)
  const chosen = makeFile(t, scratch(t, 'labcairn-import-in-'), 'draft.md', 'through the handler')
  let asked = null
  const handler = createImportIpcHandler({
    allowedOrigins: () => new Set(['http://127.0.0.1:5173']),
    senderOf: () => ({ origin: 'http://127.0.0.1:5173' }),
    chooseFiles: async () => {
      asked = true
      return { canceled: false, filePaths: [chosen] }
    },
    workspace: () => workspace,
    log: () => {},
  })

  const result = await handler({})

  assert.equal(asked, true)
  assert.equal(result.status, 'imported')
  assert.equal(fs.readFileSync(path.join(SOURCE_ROOT(workspace), 'draft.md'), 'utf8'), 'through the handler')
})