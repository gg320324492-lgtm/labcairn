/**
 * AC-6: the shell's status strip must never race the page parser.
 *
 * **The property, stated exactly.** The strip is mounted into `document.body`,
 * and only once the document has a body. Appending it to
 * `document.documentElement` while the parser is running replaces the html
 * element's first child before the parser can place head and body; Chromium
 * discards the rest of the document, `#root` never exists, and the workbench
 * never mounts — while the strip, rebuilt idempotently, keeps reading
 * `connected`.
 *
 * **That is the blank body of the 2026-11-20 clean-Windows drill**, measured
 * and reproduced on 2026-12-02 against the pre-fix preload: `hasBody` false,
 * `hasDoctype` false, `hasRoot` false, `documentElement` a `DIV`, and the
 * strip reading `connected` and `401 session_required` — every reading the
 * drill's screenshot carried, and none of them a failure.
 *
 * **Why this file exists, and why it reads the source as text.** The only
 * witness that watched the page was `shell/scripts/rehearse-loop.mjs`, and
 * **CI runs no rehearsal** — `.github/workflows/shell.yml` runs
 * `node --test 'test/*.test.mjs'`, and no workflow names a rehearsal. So the
 * defect had a witness that nobody ran, which is the tree's own shape: *a
 * property that is stated and not watched is not held*. This file is in the
 * gate.
 *
 * **How it watches.** It executes the real `src/preload.cjs` against a
 * minimal DOM stub and records where the strip was mounted and when. The
 * preload is read as the file it is — not re-declared here — so a change to
 * the real mount discipline is what these cases see.
 *
 * **Why the preload is executed rather than parsed.** A sandboxed preload
 * cannot `require` a sibling module (measured on 2026-12-02: `module not
 * found`), so the preload must stay self-contained and a test cannot import a
 * helper out of it. The stub is therefore supplied from *outside* — the
 * preload's `require('electron')` and its `document` are the seams — and the
 * preload's own source is what runs.
 *
 * **What the stub is and is not.** It models the two facts the rule turns on:
 * whether a body exists yet, and whether the parser is still running. It is
 * not a DOM implementation, and nothing here claims Chromium's parsing
 * behaviour — the drill's behaviour was measured in Chromium
 * (`shell/scripts/rehearse-loop.mjs` reads the real page over CDP), and this
 * file watches the decision the preload makes.
 */

import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import vm from 'node:vm'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SRC = path.resolve(HERE, '..', 'src')
const PRELOAD_PATH = path.join(SRC, 'preload.cjs')
const PRELOAD_SOURCE = fs.readFileSync(PRELOAD_PATH, 'utf8')

/** A DOM node, as much of one as the strip's own code touches. */
function makeNode(tagName) {
  const node = {
    tagName,
    id: '',
    attributes: Object.create(null),
    children: [],
    parentNode: null,
    textContent: '',
    setAttribute(name, value) {
      this.attributes[name] = value
    },
    getAttribute(name) {
      return this.attributes[name] ?? null
    },
    append(...children) {
      for (const child of children) {
        child.parentNode = this
        this.children.push(child)
      }
    },
    querySelector(selector) {
      // The strip queries for its three named parts by attribute selector.
      const wanted = selector.replace(/[[\]]/g, '')
      for (const child of this.children) {
        if (child.attributes[wanted] !== undefined) return child
        const nested = child.querySelector(selector)
        if (nested !== null) return nested
      }
      return null
    },
  }
  Object.defineProperty(node, 'childElementCount', {
    get() {
      return this.children.length
    },
  })
  return node
}

/**
 * A document whose parsing state the case controls.
 *
 * `body` is null until the parser has built one — the state the
 * strip's rule turns on. `readyState` is `'loading'` while the parser is
 * running. `dispatch` fires the event the preload may be waiting for, which
 * is how a deferred mount is asked for.
 *
 * **The parser builds the body.** `dispatch('DOMContentLoaded')` is the end
 * of the document, so the body exists afterwards: a stub that never built one
 * would leave the preload waiting for a body that never comes, and the wait
 * would look like a hang rather than a refusal.
 */
function makeDocument({ bodyExists = false, readyState = 'loading', rootExists = true } = {}) {
  let documentElement = rootExists ? makeNode('HTML') : null
  let body = bodyExists ? makeNode('BODY') : null
  if (body !== null && documentElement !== null) documentElement.append(body)
  const listeners = Object.create(null)
  const document = {
    readyState,
    get documentElement() {
      return documentElement
    },
    get body() {
      return body
    },
    /**
     * The parser inserts `<html>`. At document start the root does not exist
     * (measured 2026-12-06); this is how the stub reaches the state the
     * preload's observer waits for.
     */
    buildRoot() {
      if (documentElement !== null) throw new Error('the stub already has a root')
      documentElement = makeNode('HTML')
      if (body !== null) documentElement.append(body)
      return documentElement
    },
    getElementById(id) {
      if (documentElement === null) return null
      const search = (node) => {
        if (node.id === id) return node
        for (const child of node.children) {
          const found = search(child)
          if (found !== null) return found
        }
        return null
      }
      return search(documentElement)
    },
    createElement(tagName) {
      return makeNode(tagName.toUpperCase())
    },
    addEventListener(name, handler) {
      listeners[name] = listeners[name] ?? []
      listeners[name].push(handler)
    },
    /** Fire an event, as the parser's end-of-document does. */
    dispatch(name) {
      if (name === 'DOMContentLoaded') {
        // The parser has finished: the body exists now, and the document is
        // no longer loading.
        if (body === null) {
          body = makeNode('BODY')
          documentElement.append(body)
        }
        document.readyState = 'interactive'
      }
      // A copy, not the live array: a handler that schedules another
      // listener for the same event must not extend the loop it runs in.
      for (const handler of [...(listeners[name] ?? [])]) handler()
    },
    /** The listeners registered, by event name. */
    listenersFor(name) {
      return listeners[name] ?? []
    },
  }
  return document
}

/**
 * Run the real preload against a stub document.
 *
 * The preload is CommonJS and calls `require('electron')`, so it is run in a
 * CommonJS context whose `require` answers for `electron` and whose `module`
 * is the preload's own. `fetch` is stubbed because the preload's guard probe
 * would otherwise reach the network; no case in this file exercises the
 * probe.
 *
 * @param {object} document the stub document
 * @returns {object} the preload's context: the emitted ipc listeners, the
 *   bridge's exposed surface, and a `send` that delivers an event to the
 *   preload as the main process would
 */
function runPreload(document, { importResult, themeReply, themeSyncThrows = false } = {}) {
  const ipcListeners = Object.create(null)
  const sent = []
  const invoked = []
  const synced = []
  const observers = []
  const context = {
    document,
    module: { exports: {} },
    console,
    fetch: () => Promise.reject(new Error('the guard probe is not exercised by this witness')),
    setTimeout,
    clearTimeout,
    MutationObserver: class {
      constructor(callback) {
        this.callback = callback
        this.disconnected = false
      }
      observe(target) {
        this.target = target
        observers.push(this)
      }
      disconnect() {
        this.disconnected = true
      }
    },
    require(specifier) {
      assert.equal(
        specifier,
        'electron',
        'the preload required something other than electron; a sandboxed preload ' +
          'cannot require a sibling module, so the preload must stay self-contained',
      )
      return {
        contextBridge: {
          exposeInMainWorld(name, surface) {
            context.__exposed = { name, surface }
          },
        },
        ipcRenderer: {
          on(channel, handler) {
            ipcListeners[channel] = ipcListeners[channel] ?? []
            ipcListeners[channel].push(handler)
          },
          send(channel, payload) {
            sent.push({ channel, payload })
          },
          sendSync(channel) {
            synced.push({ channel })
            if (themeSyncThrows) throw new Error('no handler registered')
            return themeReply
          },
          invoke(channel, ...args) {
            invoked.push({ channel, args })
            return Promise.resolve(importResult)
          },
        },
      }
    },
  }
  context.exports = context.module.exports
  context.globalThis = context
  vm.runInNewContext(PRELOAD_SOURCE, context, { filename: PRELOAD_PATH })
  return {
    /** Deliver an event to the preload, as the main process does. */
    emit(channel, payload) {
      for (const handler of ipcListeners[channel] ?? []) handler({ sender: {} }, payload)
    },
    exposed: () => context.__exposed,
    sent,
    invoked,
    synced,
    observers,
    listenersFor: (channel) => ipcListeners[channel] ?? [],
  }
}

/** The strip element, wherever it ended up, and the host it was mounted into. */
function stripIn(document) {
  const strip = document.getElementById('labcairn-shell-status')
  if (strip === null) return null
  return { strip, host: strip.parentNode }
}

// --------------------------------------------------------------------------
// The rule: the strip is mounted into the body, and only once there is one.
// --------------------------------------------------------------------------

test('the strip is not mounted into documentElement — the 2026-11-20 mechanism', () => {
  const document = makeDocument({ bodyExists: false, readyState: 'loading' })
  runPreload(document)
  // The pre-fix preload appended to `document.documentElement || document`
  // here, which is what destroyed the document. Nothing may be mounted into
  // the document element at any point.
  assert.equal(
    document.documentElement.children.length,
    0,
    'the strip was mounted into documentElement while the parser was running — this ' +
      'is the blank-workbench mechanism (measured on 2026-12-02: hasBody false, ' +
      'hasDoctype false, hasRoot false)',
  )
  assert.equal(
    stripIn(document),
    null,
    'the strip was mounted before the document had a body; the mount must wait',
  )
})

test('the strip is mounted into the body once the parser has built one', () => {
  const document = makeDocument({ bodyExists: false, readyState: 'loading' })
  runPreload(document)
  document.dispatch('DOMContentLoaded')
  const found = stripIn(document)
  assert.ok(found !== null, 'the strip was not mounted when the document became ready')
  assert.equal(
    found.host,
    document.body,
    'the strip was mounted somewhere other than the body',
  )
})

test('a page that already has a body mounts the strip at once', () => {
  // The about:blank diagnostic page: the startup refusal loads it, and it
  // must show the diagnostic rather than an empty workbench.
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  runPreload(document)
  const found = stripIn(document)
  assert.ok(found !== null, 'the strip was not mounted on a page that already had a body')
  assert.equal(found.host, document.body, 'the strip was mounted somewhere other than the body')
})

test('a status arriving while the parser is running does not mount the strip', () => {
  // The residual the 2026-11-21 fix left: its timing rule guarded the *first*
  // mount only, so an event-driven mount still appended to documentElement
  // while the parser was running.
  const document = makeDocument({ bodyExists: false, readyState: 'loading' })
  const preload = runPreload(document)
  preload.emit('shell:status', { status: 'connected', detail: 'service at http://127.0.0.1:1' })
  assert.equal(
    document.documentElement.children.length,
    0,
    'a status arriving mid-parse mounted the strip into documentElement — the ' +
      'blank-workbench mechanism, reachable by the event path',
  )
  assert.equal(stripIn(document), null, 'a status arriving mid-parse mounted the strip early')
})

test('a status arriving while the parser is running is shown once the document is ready', () => {
  const document = makeDocument({ bodyExists: false, readyState: 'loading' })
  const preload = runPreload(document)
  preload.emit('shell:status', { status: 'connected', detail: 'service at http://127.0.0.1:1' })
  document.dispatch('DOMContentLoaded')
  const found = stripIn(document)
  assert.ok(found !== null, 'the deferred mount did not happen after the document was ready')
  assert.equal(found.host, document.body, 'the deferred mount did not go into the body')
  const label = found.strip.querySelector('[data-shell-label]')
  assert.equal(
    label.textContent,
    '已连接',
    'the deferred mount did not carry the status that arrived before it',
  )
})

test('a guard verdict arriving while the parser is running does not mount the strip', () => {
  const document = makeDocument({ bodyExists: false, readyState: 'loading' })
  const preload = runPreload(document)
  preload.emit('shell:guard-verdict', { guard: '401 session_required' })
  assert.equal(
    document.documentElement.children.length,
    0,
    'a guard verdict arriving mid-parse mounted the strip into documentElement',
  )
  assert.equal(stripIn(document), null, 'a guard verdict arriving mid-parse mounted the strip early')
})

test('the strip reads the shell’s own verdicts in Chinese, and the service’s own words as it spells them', () => {
  // **The interface is Chinese-primary (owner ruling, 2026-12-05).** The
  // strip's labels were Chinese from the start; the verdict beside them was
  // not, and on the installed build of 2026-12-08 it read
  // `会话守卫：401 session_required` — a mixed sentence, half of it the
  // shell's own words. The shell's two verdicts are its own and are Chinese;
  // `401 session_required` is the service's status and reason, and ui-spec §8
  // says the service's own names are drawn as it spells them.
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)

  const guardText = () => {
    const strip = stripIn(document)
    assert.ok(strip !== null, 'the strip was not mounted')
    const guard = strip.strip.querySelector('[data-shell-guard]')
    assert.ok(guard !== null, 'the strip has no guard span')
    return guard
  }

  // The state stays machine-readable and unchanged.
  assert.equal(guardText().getAttribute('data-shell-guard'), 'not-run')
  assert.equal(guardText().textContent, '会话守卫：未运行')

  preload.emit('shell:guard-verdict', { guard: '401 session_required' })
  assert.equal(guardText().getAttribute('data-shell-guard'), '401 session_required')
  assert.equal(guardText().textContent, '会话守卫：401 session_required')

  preload.emit('shell:guard-denied', { reason: 'origin' })
  assert.equal(guardText().textContent, '会话守卫：已拒绝：origin')
})

// --------------------------------------------------------------------------
// The rule is in one place, so a new caller cannot forget it.
// --------------------------------------------------------------------------

test('every mount goes through the one rule, and no path appends to documentElement', () => {
  // The source-level half of the property: the preload's own text must not
  // carry a second way to mount the strip. A file that grows a direct
  // `documentElement.append` is a file that has re-introduced the defect.
  assert.ok(
    !/documentElement[^\n]*\.append\(/.test(PRELOAD_SOURCE),
    'the preload appends to documentElement; the strip is mounted into the body only',
  )
  assert.ok(
    !/document\.append\(/.test(PRELOAD_SOURCE),
    'the preload appends to the document; the strip is mounted into the body only',
  )
})

test('the mount host is the body and the fallback is gone', () => {
  // The `document.body || document.documentElement` fallback is the defect's
  // own mechanism: the second half of it is exactly the host the strip must
  // never reach. Its presence is the shape of the pre-fix source.
  assert.ok(
    !/document\.body\s*\|\|\s*document\.documentElement/.test(PRELOAD_SOURCE),
    'the preload still falls back to documentElement as a mount host',
  )
  assert.match(
    PRELOAD_SOURCE,
    /const host = document\.body/,
    'the preload no longer names the body as the strip\'s mount host',
  )
})

test('the strip mounts once the document is ready, on every path that wants it', () => {
  // The rule is stated once, in one function, and every caller goes through
  // it. A second timing rule in the entry point is what the 2026-11-21 fix
  // had, and what left the event path unguarded.
  const scheduleCalls = PRELOAD_SOURCE.match(/scheduleMount\(\)/g) ?? []
  assert.ok(
    scheduleCalls.length >= 1,
    'the preload no longer schedules a mount at all',
  )
  const entryPoint = PRELOAD_SOURCE.slice(PRELOAD_SOURCE.indexOf("typeof document !== 'undefined'"))
  assert.ok(
    !/DOMContentLoaded/.test(entryPoint),
    'the entry point spells out a timing rule of its own; the timing belongs to ' +
      'scheduleMount, so a second caller cannot re-introduce the defect',
  )
})

test('a document that is parsed and still has no body does not schedule for ever', () => {
  // A document with no body and a parser that is done has no body to mount
  // into. Asking again would wait for an event that has already fired, and
  // the schedule would repeat itself for ever.
  const document = makeDocument({ bodyExists: false, readyState: 'complete' })
  const preload = runPreload(document)
  preload.emit('shell:status', { status: 'connected', detail: 'service at http://127.0.0.1:1' })
  assert.equal(
    document.listenersFor('DOMContentLoaded').length,
    0,
    'a parsed document with no body scheduled a DOMContentLoaded listener that ' +
      'will never fire',
  )
})

test('the strip is mounted once, not once per event', () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  preload.emit('shell:status', { status: 'connected', detail: 'service at http://127.0.0.1:1' })
  preload.emit('shell:guard-verdict', { guard: '401 session_required' })
  const strips = document.body.children.filter((child) => child.id === 'labcairn-shell-status')
  assert.equal(strips.length, 1, 'the strip was mounted more than once')
})

test('the exposed surface is the three read-only getters and the one import action', () => {
  // The strip's mount is an implementation detail and nothing may reach the
  // renderer through it. The surface is enumerated, so a fifth name is a
  // decision someone has to make here, not a side effect of a refactor.
  // `dev` is a boolean about the build, added 2026-12-12 so the page can keep
  // developer detail behind the dev switch; it carries no address.
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  const exposed = preload.exposed()
  assert.ok(exposed !== undefined, 'the preload exposed no labcairnShell surface')
  assert.equal(exposed.name, 'labcairnShell')
  assert.deepEqual(Object.keys(exposed.surface).sort(), ['dev', 'guard', 'importManuscript', 'status'])
  assert.equal(typeof exposed.surface.dev(), 'boolean', 'dev is not a boolean')
})

// --------------------------------------------------------------------------
// The import action: one nullary function, one round trip, a rebuilt reply.
// --------------------------------------------------------------------------

test('the import action asks the main process once, with no arguments, and rebuilds the reply', async () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document, {
    importResult: {
      status: 'partial',
      imported: [
        { name: 'draft.docx', targetName: 'draft (1).docx', renamed: true, path: 'C:\\secret\\draft.docx' },
      ],
      refused: [{ name: 'notes.txt', reason: 'unsupported-extension', path: 'C:\\secret\\notes.txt' }],
      extra: 'not part of the contract',
    },
  })

  const result = await preload.exposed().surface.importManuscript()

  // The preload runs in its own realm, so its objects do not share the test's
  // prototypes; the round trip compares the contract's data, not the realm.
  assert.deepEqual(JSON.parse(JSON.stringify(result)), {
    status: 'partial',
    imported: [{ name: 'draft.docx', targetName: 'draft (1).docx', renamed: true }],
    refused: [{ name: 'notes.txt', reason: 'unsupported-extension' }],
  })
  assert.deepEqual(preload.invoked, [{ channel: 'shell:import-manuscript', args: [] }])
})

test('the import action refuses arguments without asking the main process', async () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)

  const result = await preload.exposed().surface.importManuscript('C:\\Windows\\notepad.exe')

  assert.deepEqual(JSON.parse(JSON.stringify(result)), {
    status: 'refused',
    refusal: 'arguments',
    imported: [],
    refused: [],
  })
  assert.deepEqual(preload.invoked, [], 'an argument was relayed to the main process')
})

test('a reply outside the closed vocabulary is refused as invalid-response', async () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document, { importResult: { status: 'done' } })

  const result = JSON.parse(JSON.stringify(await preload.exposed().surface.importManuscript()))

  assert.deepEqual(result, { status: 'refused', refusal: 'invalid-response', imported: [], refused: [] })
})

test('the system theme marks the root element, and an unknown theme is ignored', () => {
  // The shell publishes the theme on `shell:theme`; the preload marks the
  // root element so the workbench's stylesheet can answer. The shell does
  // not restyle the page, and a payload outside the two values is dropped
  // rather than written into an attribute.
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  preload.emit('shell:theme', { theme: 'dark' })
  assert.equal(document.documentElement.attributes['data-shell-theme'], 'dark')
  preload.emit('shell:theme', { theme: 'light' })
  assert.equal(document.documentElement.attributes['data-shell-theme'], 'light')
  preload.emit('shell:theme', { theme: 'sepia' })
  assert.equal(
    document.documentElement.attributes['data-shell-theme'],
    'light',
    'an unknown theme overwrote the root marker',
  )
  preload.emit('shell:theme', null)
  assert.equal(document.documentElement.attributes['data-shell-theme'], 'light')
})

test('the theme is asked for before the page parses, not only published to it', () => {
  // Measured on 2026-12-06: the main process's first `shell:theme` is sent
  // before the page exists, and its `did-finish-load` re-send lands after the
  // first stylesheet — the page opened light on a dark desktop for ~14 ms.
  // The preload therefore asks synchronously at document start.
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document, { themeReply: { theme: 'dark' } })
  assert.deepEqual(preload.synced, [{ channel: 'shell:theme:request' }])
  assert.equal(
    document.documentElement.attributes['data-shell-theme'],
    'dark',
    'the root was not marked from the synchronous answer, so first paint misses the theme',
  )
})

test('at document start the root is not there yet, and the theme lands when it is', () => {
  // The preload runs before the parser inserts `<html>` (measured 2026-12-06:
  // `documentElement` is null in the preload, `<html>` arrives one task
  // later). Writing once at preload time writes into nothing; the observer
  // waits for the root, and its callback runs before the page's first
  // stylesheet.
  const document = makeDocument({ bodyExists: false, readyState: 'loading', rootExists: false })
  const preload = runPreload(document, { themeReply: { theme: 'dark' } })
  assert.equal(document.documentElement, null, 'the stub must start without a root')
  assert.equal(preload.observers.length, 1, 'no observer was waiting for the root')

  document.buildRoot()
  preload.observers[0].callback()
  assert.equal(
    document.documentElement.attributes['data-shell-theme'],
    'dark',
    'the root appeared and the theme was not written to it',
  )
  assert.equal(preload.observers[0].disconnected, true, 'the observer outlived the root it was waiting for')
})

test('a refused synchronous request costs the first paint, not the live update', () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document, { themeSyncThrows: true })
  assert.equal(document.documentElement.attributes['data-shell-theme'], undefined)
  preload.emit('shell:theme', { theme: 'dark' })
  assert.equal(document.documentElement.attributes['data-shell-theme'], 'dark')
})


// --------------------------------------------------------------------------
// The product bar: what a delivered build prints (owner, 2026-12-12).
// --------------------------------------------------------------------------

/** The strip's three spans, by attribute. */
function partOf(found, name) {
  return found === null ? null : found.strip.querySelector(`[data-shell-${name}]`)
}

/**
 * The strip's inline `display` declaration, as the cascade sees it.
 *
 * The 2026-12-14 window walk measured a connected product whose strip
 * carried `hidden` and was drawn anyway: the inline `display:flex` the strip
 * lays itself out with outranks the user agent's `[hidden] { display: none }`
 * (`docs/acceptance/real-window-2026-12-14.md` §4). This reads the
 * declaration that won, so a witness can say whether the attribute is
 * telling the truth about the screen.
 */
function inlineDisplay(node) {
  const style = node.getAttribute('style') ?? ''
  const match = /(?:^|;)\s*display\s*:\s*([^;]+)/.exec(style)
  return match === null ? null : match[1].trim()
}

test('a product build prints no local address and no guard verdict', () => {
  // The owner's three problems: the strip over the top bar carried the
  // service's URL and a session-guard verdict. A product build carries
  // neither, whatever the main process sent as detail.
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  preload.emit('shell:status', {
    status: 'connected',
    detail: '本地服务：http://127.0.0.1:50604',
  })
  preload.emit('shell:guard-verdict', { guard: '401 session_required' })

  const found = stripIn(document)
  assert.ok(found !== null, 'the strip was not mounted')
  assert.equal(found.strip.getAttribute('data-shell-dev'), 'false')
  assert.equal(partOf(found, 'label').textContent, '已连接')
  assert.equal(
    partOf(found, 'detail').textContent,
    '',
    'a product build printed the service detail',
  )
  assert.equal(partOf(found, 'detail').hidden, true, 'the address span is shown in a product build')
  assert.equal(partOf(found, 'guard').hidden, true, 'the guard span is shown in a product build')
  // The state stays machine-readable even though the words are withheld.
  assert.equal(partOf(found, 'guard').getAttribute('data-shell-guard'), '401 session_required')
})

test('a connected product shows no strip at all', () => {
  // Once the service is up the workbench's own top bar says the state; a
  // second bar over the window is the scaffold that was asked to go.
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  const strip = () => stripIn(document).strip
  assert.equal(strip().hidden, false, 'the start-up strip is hidden before the bar is drawn')
  assert.equal(inlineDisplay(strip()), 'flex', 'the start-up strip is not laid out')
  preload.emit('shell:status', { status: 'connected', detail: '' })
  assert.equal(strip().hidden, true, 'a connected product still draws the strip')
  assert.equal(
    inlineDisplay(strip()),
    'none',
    'the connected product strip is hidden by its attribute but still laid out: an inline ' +
      'display outranks [hidden], and the 2026-12-14 window walk measured exactly that chip',
  )
})

test('the hidden strip and its inline display agree in every state', () => {
  // The attribute and the declaration have to move together. This is the
  // state sweep the defect of 2026-12-14 was missing: the old code wrote
  // `display:flex` on every render, so `hidden` could be true and the strip
  // still drawn. A mutation that makes the display unconditional turns this
  // red on the `connected` step (and on the dev case, where the strip must
  // stay visible).
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  const strip = () => stripIn(document).strip

  for (const status of ['disconnected', 'failed', 'starting']) {
    preload.emit('shell:status', { status, detail: '' })
    assert.equal(strip().hidden, false, `the ${status} strip is hidden`)
    assert.equal(inlineDisplay(strip()), 'flex', `the ${status} strip is not laid out`)
  }

  preload.emit('shell:status', { status: 'connected', detail: '' })
  assert.equal(strip().hidden, true, 'the connected product strip is not hidden')
  assert.equal(inlineDisplay(strip()), 'none', 'the connected product strip is still laid out')

  // The dev build keeps the strip up in the connected state: there the
  // address and the guard are the point (owner, 2026-12-12).
  const devDocument = makeDocument({ bodyExists: true, readyState: 'complete' })
  const devPreload = runPreload(devDocument)
  devPreload.emit('shell:guard-grant', { dev: true })
  devPreload.emit('shell:status', { status: 'connected', detail: 'service at http://127.0.0.1:1' })
  const devStrip = stripIn(devDocument).strip
  assert.equal(devStrip.hidden, false, 'the connected dev strip is hidden')
  assert.equal(inlineDisplay(devStrip), 'flex', 'the connected dev strip is not laid out')
})

test('a service that has stopped says so, in one quiet bar', () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  preload.emit('shell:status', { status: 'connected', detail: '' })
  assert.equal(stripIn(document).strip.hidden, true)

  preload.emit('shell:status', { status: 'disconnected', detail: 'child exited (code 1)' })
  const found = stripIn(document)
  assert.equal(found.strip.hidden, false, 'a stopped service is not told to the reader')
  assert.equal(partOf(found, 'label').textContent, '服务已停止')
  assert.equal(partOf(found, 'detail').textContent, '', 'the stop state printed the shell detail')
})

test('a failed start shows the service’s own reason in a product build', () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  const reason =
    'the service did not start: it refused (workspace_migration_failed): ' +
    'the workspace database could not be upgraded from revision 0042'
  preload.emit('shell:status', { status: 'failed', detail: reason })
  const found = stripIn(document)
  assert.equal(found.strip.hidden, false, 'a failed start hid the strip')
  assert.equal(partOf(found, 'label').textContent, '服务未能启动')
  assert.equal(partOf(found, 'detail').textContent, reason)
  assert.equal(partOf(found, 'detail').hidden, false, 'a failed product start hid the reason')
  assert.equal(partOf(found, 'guard').hidden, true, 'a product build showed the guard verdict')
})

test('a development build keeps the address and the guard, and says so', () => {
  const document = makeDocument({ bodyExists: true, readyState: 'complete' })
  const preload = runPreload(document)
  preload.emit('shell:status', {
    status: 'connected',
    detail: '本地服务：http://127.0.0.1:50604',
  })
  preload.emit('shell:guard-grant', { dev: true })
  preload.emit('shell:guard-verdict', { guard: '401 session_required' })

  const found = stripIn(document)
  assert.equal(found.strip.getAttribute('data-shell-dev'), 'true')
  assert.equal(found.strip.hidden, false, 'a dev build hid the strip it exists for')
  assert.equal(partOf(found, 'detail').textContent, '本地服务：http://127.0.0.1:50604')
  assert.equal(partOf(found, 'detail').hidden, false, 'a dev build hid the address')
  assert.equal(partOf(found, 'guard').hidden, false, 'a dev build hid the guard verdict')
  assert.equal(preload.exposed().surface.dev(), true, 'the bridge does not report the dev build')
})
