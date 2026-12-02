# LC-P3-05 — the blank workbench: the cause, measured; the residual, fixed; the witness, in the gate

**Line numbers.** The `file:line` pointers in this record name the lines as
they stood at the commit named below; the tree moves. Follow the sentence, not
the number.

**What this record is.** The AC-6 clean-Windows drill of 2026-11-20 ended
with a window whose chrome, menu bar and status strip were all present and
whose body was empty — neither the workbench nor the diagnostic page. The
drill's own record said the cause was not established, and the drill's
follow-up read of 2026-11-21 said it was, with a fix at `3173955a`.

This record **re-measures the cause rather than citing it**, finds a residual
the 2026-11-21 fix left, closes that residual, and puts the witness where CI
runs it. It answers a second question the drill asked and the tree never
answered: *why did the tree's own witnesses not catch this?*

Anchors, printed live while this record was written (every value produced by
the command named under it; none carried from another record):

| what | value |
|---|---|
| the tree this record describes | `90a16b52` ("Measure the startup-refusal page, the one the removed fallback served"), `git rev-parse HEAD` — the fix, the witness and the registration are in `ad4222fb` and `c9a8392f`. **All three are on the pull request's branch, and the squash merge that landed this work wrote it as one new commit** — so they are in no history `main` holds, and the `ABSENCES` table in `tests/test_record_citations.py` names them with that reason. The tree's own incident of 2026-11-17 (`LC-P3-02`) is the same shape |
| Electron | 45.2.3 (`shell/node_modules/electron/package.json`) |
| Node | v24.16.0 (`node --version`) |
| the service under test | this checkout's own `src/` (`PYTHONPATH`), through `.venv/Scripts/labcairn.exe` (Python 3.12.13) |
| the bundle under test | `web/dist` as it stands in the tree (`index-0HObHTe3.js`, `index-B1PfnKJL.css`) |
| where the measurements were written | `E:\labcairn-local\blank-body-measure\` |

---

## 1. The symptom, and what it is not

The drill's screenshot showed the window's chrome and menu bar, the status
strip reading **`LabCairn — connected   service at http://127.0.0.1:64688`**
and **`session guard: 401 session_required`**, and an empty body.

The `401 session_required` is **the designed state**, not a symptom: the
session guard refuses a mutation that carries no session token
(`shell/src/live-guard.mjs`). The blank body is the defect.

---

## 2. The cause, reproduced and measured

### 2.1 The pre-fix preload destroys the document

The cause was located on 2026-11-21 and is stated in that read as: the
preload appended the status strip to `document.documentElement` at
document-start, which replaces the html element's first child before the
parser can place head and body; Chromium discards the rest of the document
silently, so `#root` never exists and the workbench never mounts — while the
strip, rebuilt idempotently, keeps reading `connected`.

**This record re-measured it, rather than citing it.** The pre-fix preload
(`3173955a^:shell/src/preload.cjs`) was put back in place and the tree's own
closure rehearsal run — real Electron, real `labcairn serve`, the built
bundle, and the page read over CDP:

```
act 1 connected state: {"stripStatus":"connected",
  "stripLabel":"LabCairn — connected",
  "stripGuard":"401 session_required",
  "dom":{"hasBody":false,"hasDoctype":false,"hasRoot":false,"rootChildren":0}}
AssertionError: the parsed document has no body — the preload disturbed the parser
```

Every reading of the drill's screenshot, reproduced: the strip reads
`connected`, the guard reads `401 session_required`, and the document has no
body, no doctype and no `#root`. **The strip was the only thing that
survived, and every check in the drill read the strip** — which is why every
automated check passed while the window was empty.

The same preload, run against a document whose body the server holds open, was
read one more time to see the shape directly:

```
PROBE-MOUNT body=false de=null readyState=loading
AFTER-LOAD: {"hasBody":false,"hasDoctype":false,"hasRoot":false,
             "deTag":"DIV","docChildren":1,"strip":true}
```

`documentElement` is a `DIV` — the strip itself — and the document has one
child. The workbench's `<!doctype html>`, `<html>`, `<head>`, `<body>` and
`<div id="root">` are gone.

### 2.2 The 2026-11-21 fix, and the residual it left

`3173955a` is on `origin/main` (`git merge-base --is-ancestor 3173955a
origin/main` → true). It moved the strip's host to `document.body` and made
the **first** injection wait for `DOMContentLoaded` while the document was
still loading. With it in place, the same rehearsal reads:

```
"dom":{"hasBody":true,"hasDoctype":true,"hasRoot":true,"rootChildren":1}
```

**But the timing rule lived in the entry point, and only the entry point
honoured it.** Every other path that wanted the strip — a status event, a
guard verdict — went through `renderStrip` → `ensureStrip`, and `ensureStrip`
still mounted into `document.body || document.documentElement`. So an event
arriving while the parser was running still appended to `documentElement`:
**the defect's own mechanism, reachable by every path but the first one.**

Measured, with the real preload in place and a status delivered while the
parser was running:

```
PROBE-MOUNT body=false de=HTML readyState=loading
AFTER-LOAD: {... "stripParent":"HTML", "hasRoot":true}
```

The strip was mounted into `HTML` — not into `BODY` — while the parser was
running.

**How far the residual goes.** In the measurement above the document survived,
because `documentElement` already existed and held the `<html>` element.
The pre-fix preload's damage was worse because it mounted into a
`documentElement` that was *not yet* the `<html>` element. Both are the same
host; the difference is whether the parser had placed `<html>` yet.

### 2.3 The rule the fix now states

**The strip is mounted into `document.body`, and only once the document has a
body.**

Both halves are load-bearing, and each is measured:

- **Never `documentElement`.** Mounting into it while the parser is running
  replaces the html element's first child. The `documentElement` fallback was
  never needed: `about:blank` has a body too, measured on 2026-12-02
  (`document.body` present, `BODY`, and the strip mounted into it).
- **Never before there is a body.** `document.body` is null while the parser
  is running. A mount at that moment has nowhere to go that is not the
  parser's own tree.

---

## 3. The fix

`shell/src/preload.cjs`. The change is one rule in one place.

**Before** (`3173955a`), the discipline was split in two:

```js
// ensureStrip — every path that wanted the strip
;(document.body || document.documentElement).append(strip)

// the entry point — the first mount only
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => renderStrip(), { once: true })
} else {
  renderStrip()
}
```

**After**, the *where* is one function and the *when* is another, and every
path — the first mount, a status, a guard verdict — goes through both:

- `ensureStrip` names the host (`document.body`) and **refuses** when there is
  no body. The `documentElement` fallback is gone, because that fallback was
  the defect's own mechanism.
- `scheduleMount` owns the timing: while the parser is running, it waits for
  `DOMContentLoaded`; once the document is parsed, it mounts at once.
- `renderStrip` asks for the strip, and when `ensureStrip` refuses, it
  schedules the one deferred mount — so an event arriving mid-parse is
  *shown* once the document is ready, and is never mounted early.

**Why the rule is in one function.** The 2026-11-21 defect was that the
timing rule lived in the entry point, where only the entry point honoured it.
Now `ensureStrip` cannot mount without a body, whatever the caller asked for,
and no caller can mount without going through `ensureStrip`.

**What was not changed.** The preload's exposed surface (`status`, `guard`),
the channel names, the guard probe's request, and the strip's own markup and
styling are all untouched. The fix is about *where* and *when* the strip is
mounted.

### 3.1 Measured, after the fix

Real Electron, real service, the built bundle, the page read over CDP
(`shell/scripts/rehearse-loop.mjs`, both acts):

```
act 1 connected state: {... "dom":{"hasBody":true,"hasDoctype":true,
                                      "hasRoot":true,"rootChildren":1}}
act 1 result: connected -> disconnected in one window; no respawn; port released
act 2 connected state: {... "dom":{"hasBody":true,"hasDoctype":true,
                                      "hasRoot":true,"rootChildren":1}}
act 2 result: window closed -> shell exit 0 -> no service pid, port free
```

And the live-guard rehearsal (`shell/scripts/rehearse-live-guard.mjs`), which
serves no static bundle and so asserts the body only:

```
live guard window state: {... "dom":{"hasBody":true,"hasDoctype":false,
                                       "hasRoot":false,"rootChildren":0}}
live guard half-loop: 401 session_required measured, printed and displayed
```

`hasBody` true on a page that has no bundle; `hasRoot` false there is correct
— that rehearsal serves no `index.html`.

### 3.2 The startup-refusal page still shows its diagnostic

The `documentElement` fallback is gone, so the page that most depended on it
was measured: `about:blank`, which the shell loads on a startup refusal and
whose strip carries the diagnostic.

```
ABOUT-BLANK: {"rs":"complete","hasBody":true,"bodyTag":"BODY","deTag":"HTML",
  "strip":true,"stripParent":"BODY",
  "label":"LabCairn — refused: the service did not start",
  "detail":"the service did not start","bridge":"object"}
```

**`about:blank` has a body** (`BODY`), the strip is mounted into it, and the
diagnostic is shown. The fallback was never needed — which is why removing it
costs nothing and closes the mechanism.

---

## 4. The witness, in the gate

### 4.1 Why the tree's witnesses did not catch it

**This is the part the drill asked and the tree never answered.**

The fix of 2026-11-21 shipped a witness with it: `shell/scripts/rehearse-loop.mjs`
reads the page's own shape — `hasBody`, `hasDoctype`, `hasRoot`, and `#root`'s
child count — and asserts all four. That witness is a good one, and it is
the only one that reads the page.

**CI runs no rehearsal.** `.github/workflows/shell.yml` runs exactly one
command over the shell's witnesses:

```yaml
run: node --test 'test/*.test.mjs'
```

and no workflow names a rehearsal:

```
$ grep -rn "rehearse" .github/workflows/
(no match)
```

**And no `node --test` case watched the preload's DOM mount at all:**

```
$ grep -rn "documentElement\|DOMContentLoaded\|ensureStrip\|renderStrip" shell/test/
(no match)
```

So the situation was:

| | reads the strip | reads the page | runs in CI |
|---|---|---|---|
| the drill's checks | yes | no | — |
| `rehearse-loop.mjs` | yes | **yes** | **no** |
| every `shell/test/*.test.mjs` case | yes | **no** | yes |

**Every check that CI ran read the strip, and the strip survives the defect.**
That is the whole answer: the defect destroys the page and leaves the strip
intact, so a witness that reads the strip cannot see it — and the one witness
that reads the page was a manual script nobody ran.

This is the tree's own shape: *a property that is stated and not watched is
not held*. The blank-workbench property **was** stated — the 2026-11-21 fix
says so in its own commit message — and it was watched by a script the gate
does not execute.

It also explains the 2026-11-20 → 2026-11-21 interval: the defect existed
until the fix, and during that time no automated check could have caught it,
because the automated checks read the strip.

### 4.2 The witness this change adds

`shell/test/preload-mount.test.mjs` — **twelve cases, in the gate.**

It watches the property *the drill's symptom is*: the strip is mounted into
the body, and only once the document has a body.

**It executes the real preload.** The file is read as the file it is, and run
in a CommonJS context whose `require` answers for `electron` and whose
`document` is a stub that models the two facts the rule turns on: whether a
body exists yet, and whether the parser is still running. A change to the
real mount discipline is what the cases see.

**Why the preload is executed rather than parsed.** Measured on 2026-12-02: a
sandboxed preload **cannot** `require` a sibling module —

```
REQUIRE_FAILED: module not found: ./rule.cjs
```

— so the preload must stay self-contained, and a test cannot import a helper
out of it. The seams are therefore supplied from outside, and the preload's
own source is what runs. This is the same shape as
`shell/test/live-guard.test.mjs`, which reads the request out of
`src/preload.cjs` rather than re-declaring it.

**The cases, and what each one is for:**

| the case | the property |
|---|---|
| the strip is not mounted into `documentElement` | the 2026-11-20 mechanism is gone |
| the strip is mounted into the body once the parser has built one | the strip still appears — the fix is not a silent disappearance |
| a page that already has a body mounts the strip at once | the `about:blank` diagnostic still shows its diagnostic |
| a status arriving while the parser is running does not mount the strip | **the residual of §2.2** |
| a status arriving while the parser is running is shown once the document is ready | the residual is closed, not merely avoided — the reading is not lost |
| a guard verdict arriving while the parser is running does not mount the strip | the same, on the other event path |
| every mount goes through the one rule, and no path appends to `documentElement` | no second way to mount can grow back |
| the mount host is the body and the fallback is gone | the source no longer carries the fallback that *was* the defect |
| the strip mounts once the document is ready, on every path that wants it | the timing rule is in one function, not in the entry point |
| a document that is parsed and still has no body does not schedule for ever | the deferral terminates |
| the strip is mounted once, not once per event | the mount stays idempotent |
| the exposed surface is still the two read-only getters | the fix did not widen the preload's surface |

### 4.3 The witness fails for the property

A witness that cannot fail is not a witness. Both mutations were applied and
the cases re-run, **on this machine**:

| the preload under test | cases failing |
|---|---|
| `3173955a^` — the pre-fix preload, the 2026-11-20 defect | **10 of 12** |
| `3173955a` — the 2026-11-21 fix, with the residual of §2.2 | **6 of 12** |
| this change's preload | **0 of 12** |

The second row is the one that matters most: the 2026-11-21 fix passes every
first-mount case and fails **all six** of the cases that watch the event
paths — which is exactly the residual measured in §2.2. **A witness that the
existing tree would have passed is a witness that watched the property; this
one does not.**

The failures are for the property and not for an unrelated matter: the
assertion messages name the mechanism (`the strip was mounted into
documentElement while the parser was running — this is the blank-workbench
mechanism`), and the two cases that pass under both mutations are the two
that are about something else (the exposed surface, and the termination of a
schedule that never starts).

### 4.4 The witness is registered

`tests/test_shell_ci.py` records a **floor** — the number of cases each shell
witness file declared when the floors were measured — and refuses any
`shell/test/*.test.mjs` that carries no floor, because *a witness with no
floor is a witness whose deletion nothing notices*. `preload-mount.test.mjs`
is registered there with its **12** cases, measured on this machine with
`node --test --test-reporter=spec` and counted with the same counter the
record uses.

---

## 5. What this does not close

- **B9's formal closure still waits for the owner's re-run** of the drill's
  row on the target VM, per the SOP. This record is a development-machine
  measurement; the drill's row is the owner's.
- **The rehearsal is still not in the gate.** `rehearse-loop.mjs` remains a
  manual script: it needs a display, a real service and a real bundle, none
  of which the shell CI job has. This change does not put the *rehearsal* in
  the gate — it puts the *property* in the gate, in a form the gate can run.
  Whether the rehearsals themselves should become required checks is the
  owner's call.
- **The stub is not Chromium.** The witness models whether a body exists and
  whether the parser is running; it does not model Chromium's parsing. The
  Chromium behaviour was measured separately, in §2.1 and §2.2, with a real
  window.

---

## 6. The commands, so a reader can repeat them

```
# the cause, reproduced (the pre-fix preload put back, then the rehearsal)
git show 3173955a^:shell/src/preload.cjs > shell/src/preload.cjs
cd shell && node scripts/rehearse-loop.mjs        # hasBody false, hasRoot false
git checkout shell/src/preload.cjs

# the witness, and its mutations
cd shell && node --test 'test/preload-mount.test.mjs'

# the real-window measurements
cd shell && node scripts/rehearse-loop.mjs
cd shell && node scripts/rehearse-live-guard.mjs
```

---

## 7. What was run, and what it answered

Every figure in this record was produced on this machine. The commands:

| what | the command | the result |
|---|---|---|
| the shell's Node witnesses | `cd shell && node --test 'test/*.test.mjs'` | **134 passed, 0 failed** — 122 pre-existing plus this change's 12 |
| the witness against the two mutations | the witness file, re-run with each preload in place | **10 of 12** and **6 of 12** failing (§4.3) |
| the closure rehearsal, real window | `cd shell && node scripts/rehearse-loop.mjs` | both acts pass; `hasBody`/`hasDoctype`/`hasRoot` true, one root child |
| the live-guard rehearsal, real window | `cd shell && node scripts/rehearse-live-guard.mjs` | `hasBody` true; `401 session_required` measured, printed and displayed |
| the startup-refusal page | a real window loaded with `about:blank` | the strip mounts into `BODY` and reads `LabCairn — refused: the service did not start` |
| the shell's gate record | `pytest tests/test_shell_ci.py` | **19 passed** — the new witness is registered and the anchor check passes |
| the shard-cost witness | `pytest tests/test_ci_shard_coverage.py` | **48 passed** at HEAD |
| the witness ledger | `python scripts/witness_ledger.py 621fef5d f71b9087` | **LOST -- none** — no test function lost across this change |
| lint and types | `ruff check`, `ruff format --check`, `mypy --strict` | clean on `tests/test_shell_ci.py` |
| the whole Python suite | `pytest -q` | **7121 passed, 37 skipped** (1:28:34) |

**The 37 skips are environmental and pre-existing.** They are spread over
seven files, each for a reason about this machine rather than about this
change (counted from the run's own skip lines):

| file | skips | the reason |
|---|---|---|
| `tests/test_security_paths.py` | 12 | POSIX path semantics, and no 8.3 short names on this volume |
| `tests/test_workbench_real_browser.py` | 11 | no `playwright` module installed here |
| `tests/test_workspace_path_length.py` | 8 | no Windows path-length ceiling reachable here |
| `tests/test_release_workflow.py` | 3 | three directories the environment does not name (`LABCAIRN_LGPL_SOURCE_DIR`, `LABCAIRN_LGPL_EXTRACT_DIR`, `LABCAIRN_REPLACEABILITY_DIR`) |
| `tests/test_api.py` | 1 | POSIX permission bits |
| `tests/test_docx_edit_records.py` | 1 | Windows path semantics: no path-length ceiling reachable here |
| `tests/test_real_provider_smoke.py` | 1 | NOT RUN: it needs the owner's authorisation to spend money (`LABCAIRN_PROVIDER_SMOKE_KEY`) |

**None of them concerns this change, and none of them was skipped by this
change.**

**These are development-machine measurements.** The runner's own numbers are
what a CI run reports; nothing here has been pushed, and no CI run has been
started.

