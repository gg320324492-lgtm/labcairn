# LC-P3-05 — the Electron desktop shell as it stands: what it is made of, and how far it has got

**Line numbers.** This record names files, commits and measured values rather
than line numbers, so it does not go stale the way a `file:line` pointer does.
Where it cites a commit, the commit is the anchor; where it cites a file, the
file is the thing to open.

This is a **survey record**. It does not move a board row, it claims no
acceptance criterion, and it changes no status. It exists because the tree's
other records about the shell are each about one question — the drain, the
packaging, the drill — and there is no single place that says *what the
software is made of and where each part has got to*. Where another record
already answers a question, this one cites it and says the answer; it does not
restate it.

Anchors, printed live while this record was written (every value produced by
the command named under it; none carried from another record):

| what | value |
|---|---|
| the tree this record was written on | `f7e899af92679ca22a6c9da92ae14f15aa25fddf` ("Say which two witnesses are red on purpose, and the command that clears them"), `git rev-parse HEAD` — **re-measured on 2026-12-02 after the blank-workbench work landed; the figures below are that reading.** The commit is on the pull request's branch, and the squash merge that landed this work wrote it as one new commit, so the `ABSENCES` table in `tests/test_record_citations.py` names it with that reason |
| the branch | `docs/purge-request-remeasured` (`git branch --show-current`) — the working tree was clean (`git status --porcelain`, 0 lines) |
| the base this branch sits on | `origin/main` = `7a18a95a0d92eb2957762ca16d4614cf0a3df97f` |
| source files under `shell/src/` | **9** — 8 `.mjs` and 1 `.cjs` (`ls shell/src/*.mjs shell/src/*.cjs \| wc -l`) |
| Node witness files under `shell/test/` | **16** (`ls shell/test/*.test.mjs \| wc -l`) — **15 when this record was first written; `preload-mount.test.mjs` arrived with the blank-workbench work on 2026-12-02** |
| Node cases across those 16 files | **134 declared, 134 pass, 0 fail, 0 skipped** (`cd shell && node --test test/*.test.mjs`; the runner's own summary lines) — **122 when this record was first written, and the twelve that came with `preload-mount.test.mjs` are the difference** |
| tracked files under `shell/` | **60** (`git ls-files shell \| wc -l`), spread over `shell/scripts` (19), `shell/test` (16 + 1 fixture), `shell/src` (9), `shell/licenses` (6), `shell/nsis` (3), and `shell/` itself (7) |
| the shell's own version | `0.1.0` (`shell/package.json`, `"version"`) — aligned to the workbench's, and held in step by `tests/test_shell_version_alignment.py` |
| Electron / electron-builder | `45.2.3` / `26.18.0` (`shell/package.json`) |
| Node | v24.16.0 (`node --version`), matching `shell/package.json`'s `engines.node` |
| run type | **locally measured, from a working tree.** No CI run was started, no pull request was opened, nothing was pushed (`CLAUDE.md`) |

---

## 1. What the software is, in one paragraph

The desktop product is **two layers**, and the shell is the outer one. The
shell is an Electron main process that starts the project's own Python service
as a child process, waits until that service is genuinely ready, opens one
window, and loads the origin the service serves. **The shell has no user
interface of its own.** What appears in the window is `web/`'s React workbench,
served by the Python service from its built bundle. The shell's own renderer
code is one small CommonJS preload script whose job is a status strip and a
session-guard probe; everything else the user sees belongs to `web/`.

The integration shape is a decision, not an implementation detail:
[`ADR-0023-desktop-shell-integration-keeps-the-served-origin.md`](../adr/ADR-0023-desktop-shell-integration-keeps-the-served-origin.md)
records the owner's choice of Electron on 2026-11-10 and the shape it fixes —
the window loads the served origin, with no `file://` page, no custom scheme
and no `--origin` widening. The plan that implements it is
[`LC-P3-05-shell-implementation-plan.md`](../plans/LC-P3-05-shell-implementation-plan.md);
the dated records of what was built and measured are
[`LC-P3-05-shell-skeleton-2026-11-10.md`](LC-P3-05-shell-skeleton-2026-11-10.md)
(2026-11-10) and
[`LC-P3-05-input-update-supply-2026-11-14.md`](LC-P3-05-input-update-supply-2026-11-14.md)
(2026-11-14). The tree's own one-line description of the directory is in
[`../REPOSITORY-MAP.md`](../REPOSITORY-MAP.md) §2.

## 2. The nine source files, and what each one owns

Each row names the file, its responsibility, and the witness that fails when
that responsibility is broken. The witness column is not decoration: R5 of
[`../review-checklist-2026-11-14.md`](../review-checklist-2026-11-14.md) asks
"for every *never/always* sentence, where is the test that fails when the
sentence is false", and this table is that answer for the shell.

| file | what it owns | the witness that fails when it is broken |
|---|---|---|
| `shell/src/main.mjs` | The main process: the single-instance lock, the window's lifecycle, the four lifecycle arms (normal close, uncaught error, child death after readiness, startup refusal), and the status words it publishes to the preload. It decides nothing it could have delegated. | `shell/test/command-line.test.mjs` (the refusal line shape it prints), `shell/test/live-guard.test.mjs` (the IPC decisions it installs) |
| `shell/src/window.mjs` | The window factory. Builds the one `BrowserWindow` — 1200×800, `show: false` — and hands back the `webPreferences` object it was constructed with, so a witness can read the object rather than a constant in a config file. | `shell/test/window-security.test.mjs` (reads the object back) |
| `shell/src/window-security.mjs` | The security baseline and the navigation guards, as pure functions: `nodeIntegration: false`, `contextIsolation: true`, `sandbox: true`, `webviewTag: false`; and the allow-list that answers to the service origin (and the dev origin) and to nothing else. `file://` and custom schemes fail by construction — their `URL.origin` is `"null"`, which is in no allow-list. | `shell/test/window-security.test.mjs` (4 cases) |
| `shell/src/service-supervisor.mjs` | The service supervisor: starts `labcairn serve`, drains the child's stdout and stderr **by construction** (a reader is attached before the child can write), waits for readiness, and stops the child. A port answering is not a service that is ready — readiness needs the `ServiceStarting` line *and* a `GET /health` 200. A service that reports a port the shell did not ask for is a refusal, not a page to load. | `shell/test/drain-witness.test.mjs` (6 cases, the drained/undrained control pair) |
| `shell/src/live-guard.mjs` | The main process's half of the live session-guard probe: whether an IPC sender's **origin** may ask for the probe, and how the service's refusal is turned into a status word. | `shell/test/live-guard.test.mjs` (5 cases) |
| `shell/src/config.mjs` | Run-mode resolution, as a pure function over `(env, packaged, resourcesDir)`: whether this is a dev run, which CLI and workspace to use, where the packaged build's own bundle is, and which port to ask for. A packaged build refuses `LABCAIRN_SHELL_DEV_URL` outright. | `shell/test/config.test.mjs` (10 cases) |
| `shell/src/shell-env.mjs` | The packaged shell's own `resources/shell-env.json` — the second way a packaged run is told where its backend and workspace are, and the installation-relative forms of both. A value that is present but neither absolute nor installation-relative is a refusal either way. | `shell/test/shell-env.test.mjs` (19 cases) |
| `shell/src/command-line.mjs` | The command-line input policy: **the shell accepts no command-line input at all.** Every user-supplied argument is refused and reported, never interpreted, never loaded. | `shell/test/command-line.test.mjs` (6 cases) |
| `shell/src/preload.cjs` | The only renderer-side code the shell owns. A sandboxed preload is CommonJS with `require('electron')` and nothing else, so it cannot import the other modules — which is why the guard probe's request lives here and nowhere else. It exposes a small enumerated surface carrying no session token, no raw `ipcRenderer` and no general-purpose fetch proxy, and it injects the status strip outside the workbench's `#root`. | `shell/test/native-surface.test.mjs` (reads the exposed surface back), `shell/test/live-guard.test.mjs` (reads the probe request out of this file) |

**The token never crosses the shell.** The service's `ServiceStarting` line
names a `token_path`; the shell never opens that file, and the preload carries
no token either. The page reads it in the page's own module state. The witness
for this is `shell/test/live-guard.test.mjs`'s case *"the page itself makes
one fixed relative mutation and carries no token"*.

## 3. The division of labour with `web/`

The boundary is worth stating plainly, because "the Electron app" and "the
workbench" are not the same thing and the tree has separate records for each.

- **`web/` owns the interface.** The React workbench, its views, its API
  client, its own browser tests. `web/package.json` declares
  `@labcairn/web`.
- **The shell owns the frame.** Starting the service, deciding when it is
  ready, opening the window, refusing foreign navigation, refusing foreign
  IPC senders, and stopping the child on every exit path.
- **The service serves the interface.** In a packaged build the shell passes
  `--static-dir` to `labcairn serve`, pointing at the bundle the installer
  carries at `resources/web-dist` (`shell/src/service-supervisor.mjs` builds
  that argument; `shell/src/config.mjs` derives the bundle's path from the
  resources directory rather than guessing at the working directory).
- **The two trees are packaged together but measured separately.** The
  installer's web bundle and the frozen Python backend are recorded apart from
  the shell's own npm tree in
  [`../releases/v0.1.0-artifact.json`](../releases/v0.1.0-artifact.json).

So the window shows `web/`'s workbench, and the shell is the thing that makes
that workbench reachable from a double-clicked icon.

## 4. What the 134 cases actually cover

The 134 cases are not one kind of test. Read by kind, they say what the shell
is and is not protected against.

**Security and input (27 cases).** `window-security.test.mjs` (4) — the
baseline and the allow-list; `native-surface.test.mjs` (6) — no COM, ProgID or
UI-automation route to a DOCX host exists anywhere in the shell's surface, with
two controls proving the scan matches calls and not prose; `command-line.test.mjs`
(6) — no argument is ever loaded; `update-path.test.mjs` (6) — no updater, no
feed, no network check, and the installed identity is fixed so a reinstall
lands in the same `userData`; `live-guard.test.mjs` (5) — the IPC origin
rules.

**The blank body (12 cases).** `preload-mount.test.mjs` — the strip mounts
into the body and only once the parser has finished with the document, and
the rule holds on every path that wants the strip. **These arrived on
2026-12-02** with the work that measured why the AC-6 drill's window had an
empty body; the record of that is
`LC-P3-05-blank-workbench-cause-and-witness-2026-12-02.md`.

**Run modes and supply (29 cases).** `config.test.mjs` (10) and
`shell-env.test.mjs` (19) — the packaged/dev difference, the
environment-beats-file precedence, the absolute-path rule, and the
installation-relative forms.

**The drain (6 cases).** `drain-witness.test.mjs` runs the same child and the
same dose twice through the supervisor's real spawn path, and the undrained
arm must actually reproduce the stall. It needs a real Python interpreter and
spawns real processes; it needs no display and no Electron.

**Packaging (19 cases).** `packaging-config.test.mjs` — the product, the
output directory, the unsigned NSIS target, the files that ship, the
input guard that turns a missing bundle or a missing frozen backend into a
build failure, the NSIS include that carries the licence texts and
materializes `shell-env.json` at install time, and the uninstall macro that
deletes nothing outside the installation.

**Licence and notice (29 cases), and the installer's own bytes (9).**
`notice-licences.test.mjs` (7), `notice-scope.test.mjs` (8),
`shell-tree-terms.test.mjs` (7) and `web-tree-terms.test.mjs` (7) — the
tree's `NOTICE` against the lockfiles and the packages' own published terms.
Two of these need the npm registry and an installed tree.
`installer-binaries.test.mjs` (9) is the separate question of whether the
eight binaries the installer distributes are the ones `NOTICE` §2.5 records;
it needs the installer's own extracted bytes.

**The dependency surface (3 cases).** `dependency-surface.test.mjs` — the
runtime code names no host but loopback, and the installed dependency set is
exactly the approved one.

The eight groups above account for every case: 27 + 12 + 29 + 6 + 19 + 29 + 9 + 3
= **134**.

**A note on the floors.** `tests/test_shell_ci.py` holds a per-file floor for
each of these 16 files and a commit they were measured at. The floors sum to
**133**; the tree today declares **134**. The difference is
`drain-witness.test.mjs`, which declares 6 against a floor of 5. A floor is a
floor — adding a case is ordinary work and does not require the table to
change — but the number is stated here because R6 asks for the measured value
and not the inherited one. **The floors' anchor moved on 2026-12-02** to
`ad4222fb5d468274558eba88c1a1f57b59b68303`, the tree the new floor was
measured in, because `preload-mount.test.mjs` arrived with its twelve cases.

**What the cases do not cover.** Four arms of `installer-binaries.test.mjs`
report **NOT RUN** on this machine, with their reasons printed: the installer's
own listing was not available to compare against `NOTICE` §2.5's eight
binaries, the upstream NSIS licence tree was not available for five quoted
hashes, and no extract carried the licence texts. The reporting is
explicit — the file has its own case asserting that an arm which could not
look says NOT RUN rather than passing silently — but those four arms are
**not measured** here, and no number in §5 below depends on them.

**The check is not a required check.** The shell's CI job is
`shell-test (windows-latest)` and `shell-test (ubuntu-latest)`, in
`.github/workflows/shell.yml`. Both run on every pull request, and neither is
in GitHub's required set: the reading in
[`../ci/required-checks-reading.json`](../ci/required-checks-reading.json)
lists both under `unprotected_jobs`, and the seventeen required contexts do
not include them. The owner took that decision on 2026-11-11 and it is
recorded in [`.github/CI.md`](../../.github/CI.md) — "which of them become
required is the owner's decision". So a merge is not blocked by a red shell
case today. This is a fact about GitHub's configuration, not about the tests;
the tests themselves are real and the two platform legs run them.

## 5. Packaging and distribution

**The artifact.** `shell/electron-builder.yml` builds one target: a
**per-user NSIS installer** on Windows (`oneClick: false`,
`allowToChangeInstallationDirectory: true`, `perMachine: false`).
`appId` is `org.labcairn.shell`, `productName` is `LabCairn`. The build is
**unsigned** — deliberately, behind `W28` — so a SmartScreen prompt on first
launch is expected, and
[`../releases/v0.1.0.json`](../releases/v0.1.0.json) records that as a known
limit.

**The released artifact.** The version that shipped is `v0.1.0`, recorded in
[`../releases/v0.1.0.json`](../releases/v0.1.0.json) and measured in its
companion [`../releases/v0.1.0-artifact.json`](../releases/v0.1.0-artifact.json):
`LabCairn Setup 0.1.0.exe`, **354,236,364 bytes**, sha256
`dc29e794e40c06cfe3b41acf16696699bcf1c6d69de86941b0b15fd31e284a7c`, built at
commit `bc249433acf9d915cde1e36542d994d75b543dc9`, carrying a web bundle of
4 files and a frozen backend tree of 2,845 files. The tree's release records
and what they must contain are described in [`../releases/README.md`](../releases/README.md).

**What the installer carries.** The main process, the preload and the
manifest (`files:`); the built web bundle at `resources/web-dist` and the
frozen PyInstaller backend at `resources/backend/labcairn` (`extraResources:`);
and the two T09 supply templates, `shell-env.template.json` and
`labcairn-shell.cmd`. A `beforeBuild` hook
(`shell/scripts/require-package-inputs.mjs`) turns a missing bundle or a
missing frozen backend into a **build failure** rather than a silently
installer-with-no-frontend — which was a real hole once, measured on
2026-11-11.

**Licences and third-party notices.** `shell/licenses/` holds six files, and
`shell/nsis/includes.nsh` carries the texts into the installer's own
`$PLUGINSDIR` — beside the binaries they govern, because two of the eight
binaries the installer distributes are LGPL-2.1 and §1 of LGPL-2.1 requires
the licence to travel with the library. `shell/licenses/README.txt` records
where each text came from, with its sha256. The tree's own `NOTICE` is the
catalogue: §2.4 the shell npm tree (268 packages, no copyleft), §2.5 the
installer binaries (8, two LGPL-2.1), §2.6 the web tree. The `NOTICE` file
itself is the authority; this record does not restate it.

**Two supply ways, and the precedence between them.** A packaged run is told
where its backend and workspace are either by the environment
(`LABCAIRN_SHELL_CLI`, `LABCAIRN_SHELL_WORKSPACE`) or by the package's own
`resources/shell-env.json`. **The environment wins**, per variable, because
the file is the package's default and the environment is the operator's word.
The install is the act that turns the shipped template into the live file
(`nsis/materialize-shell-env.nsh`), so an installed shell starts rather than
refusing its first launch. The decision and its reasoning are in
[`LC-P3-05-input-update-supply-2026-11-14.md`](LC-P3-05-input-update-supply-2026-11-14.md).

**The upgrade path is a reinstall.** There is no updater: `update-path.test.mjs`
holds that no runtime source names `autoUpdater` or `electron-updater`, that
the packaging configuration declares no publish target, and that the
installer does not delete or reset `userData`. The identity
(`@labcairn/shell`, `appId: org.labcairn.shell`, `productName: LabCairn`) is
fixed so a reinstall lands in the same place.

**Where the drilled packages stand.** Two drills ran on the owner's own
machine, and they are the authority on the install behaviour:

- [`LC-P3-05-clean-windows-drill-2026-11-20.md`](LC-P3-05-clean-windows-drill-2026-11-20.md)
  (2026-11-20) — install, launch, same-version upgrade, uninstall, reinstall
  and cross-version upgrade, on a cleaned baseline, with the machine-wide state
  identical before and after and the machine put back byte for byte.
- [`LC-P3-05-v010-install-drill-2026-11-25.md`](LC-P3-05-v010-install-drill-2026-11-25.md)
  (2026-11-25) — the `v0.1.0` package, run unelevated.

## 6. Known and open

Stated as facts with their dispositions, not as a list of worries.

- **The blank-workbench body: the cause is known and the fix has landed; the
  confirmation in an installed package is still open.** The 2026-11-20 drill
  found a window whose status strip read `connected` and whose body was empty
  (§3.3 of that record, which said the cause was not established). The cause
  was established the next day and the fix landed at commit `3173955a` — the
  preload had been appending the status strip to `document.documentElement`
  during parsing, which replaces the html element's first child before the
  parser can place `head` and `body`, so Chromium discarded the rest of the
  document silently and `#root` never existed. The strip was rebuilt
  idempotently, so it kept reading `connected` and every check that read only
  the strip passed. The fix mounts the strip on `body` (with
  `documentElement` left as the `about:blank` fallback) and waits for
  `DOMContentLoaded` while the document is still loading.
  **What is measured:** the rehearsal `shell/scripts/rehearse-loop.mjs` now
  reads the page itself through CDP and asserts `hasBody`, `hasDoctype`,
  `hasRoot` and that `#root` has children — the defect was invisible to every
  check that read only the strip. **What is not:** the `v0.1.0` drill of
  2026-11-25 left its B9 row — *the workbench renders in the window* —
  **open and not attempted**, so no installed package has been confirmed
  rendering the workbench. The rehearsal is a dev-mode rehearsal, not the
  packaged drill. This is the one open item that a reader of §4's table might
  otherwise take for closed.
- **One check in the 2026-11-20 drill's own tooling has been outgrown.** The
  drill's check still asks for a package that ships the template alone, while
  the tree requires the installer to copy the template to the live name
  (`shell/test/packaging-config.test.mjs`). The tool is behind the tree, not
  the tree behind the tool; the drill's own record says so.
- **The `shell-test` legs are not required checks.** Measured by the reading
  in §4 and by the owner's 2026-11-11 decision; a red shell case does not
  block a merge today.
- **Four arms of `installer-binaries.test.mjs` are NOT RUN** without an
  installer's listing or extract. They report their reason rather than passing
  silently; see §4.
- **The window's body is confirmed to render only in the dev-mode rehearsal.**
  This is the same item as the first bullet, restated as its own limit because
  the two are different claims: the defect is fixed and witnessed in one
  arrangement, and unconfirmed in the other.
- **Signing is deferred**, behind `W28`, and the tree says so in the packaging
  configuration, in the release record's known limits, and in the plan.
- **The `NOTICE` §2.5 census is deliberately not settled.** Two
  investigations are deferred by the owner's decision of 2026-11-12: a
  per-binary licence census of the installer binaries watched by a test, and a
  per-component obligation review of the Electron runtime's Chromium payload.
  `NOTICE` §2.5.2 states both.
- **AC-2's Windows graceful-ask arm** is the measured gap the skeleton
  record's §10.4 keeps: twelve measured combinations of `child.kill` reached
  none of a Windows child's handlers, so the assertions cover what is measured
  (the child ends, the port releases, no pid survives) and the wording is
  unchanged. The **focus half** of the second-instance row is unmeasured too —
  `Browser.getWindowForTarget` answers *"wasn't found"* through this
  Electron's remote-debugging endpoint, so the witness asserts the lock's
  observable consequences instead and names the focus half rather than
  inferring it. What the supervisor does guarantee is that **a port the
  service did not report is never loaded**, and a foreign listener on the
  chosen port is a refusal rather than a takeover
  (`shell/test/drain-witness.test.mjs`'s occupancy arm).
- **Not measured here.** Nothing in this record was measured on a runner, on a
  clean machine, or on a packaged install. Every number in it came from the
  commands printed beside it, run on the tree named in the anchor table.

## 7. What this record does not claim

- It moves no board row and closes no acceptance criterion. The board row for
  `LC-P3-05` is where it was before this record.
- It claims no test result other than the run printed in the anchor table, and
  no CI result at all.
- It does not re-state the `NOTICE`, the plan, the ADR or the drills. Each of
  those is cited above where it is the authority; where this record gives a
  number, the number was measured here.
