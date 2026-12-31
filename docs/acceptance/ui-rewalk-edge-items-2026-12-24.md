# The edge items left open by the 2026-12-23 authenticated re-walk

**Date:** 2026-12-24.
**Type:** a dated acceptance record. It covers, read-only, the three edge items
of [`ui-authenticated-rewalk-2026-12-23.md`](ui-authenticated-rewalk-2026-12-23.md)
§6 that the hosted walk left open: the packaged Electron shell, the file
import path, and the authenticity of deliverable bytes.
**Site:** `https://labcairn.mnb-lab.cn`, release `e2426184`, ECS `MNBS`.
**Organization:** `org_33b81fc37be7034a0d3478b3`.
**Tree:** worktree `E:/labcairn-local/wt-edge-verification-20261224` — **that
directory is not on disk as of 2026-12-24; the worktree was removed when its
work landed** — branch `scratch/edge-verification-20261224`, commit
`57c83a19` (equal to local `main` and `origin/main` at the start of the
card).
**Method:** read-only inspection of the tree, one shell-test run, one
authenticated read-only HTTP probe of the hosted origin, and one read-only
SQLite query of the local pilot store. Credentials were read from
`E:/labcairn-local/secrets/labcairn-p3a-account-a.txt` and are not printed,
stored or quoted here. Raw probe output lives outside the repository under
`E:/labcairn-local/tmp/edge-probe-20261224.py`.
**Status:** local evidence only. No push, no pull request, no CI run, no
packaged build, no file upload, no review apply and no external model request.

## 1. Result in one line

- **Packaged Electron shell: not verified.** The worktree carries no
  electron-builder output under `shell/`. A packaged installer exists outside
  the repository from 2026-12-14, before the current hosted release
  `e2426184`, and was not exercised.
- **File import: bridge logic verified at module level; the end-to-end UI
  import is not verified.** The shell's import module passed its 20 witnesses
  when driven with synthetic files in real temporary directories. Opening the
  native file dialog through a packaged shell was not done.
- **Deliverable bytes: 0 testable objects.** The hosted organization holds
  0 artifacts, and the local pilot store holds 0 review decisions, so no
  closed binding exists whose deliverables could be compared with a receipt.

## 2. Packaged Electron shell

Measured in the worktree at `57c83a19`, on 2026-12-24 at
`2026-12-24T07:29:53Z` (`2026-12-24T15:29:53` UTC+8):

| check | command | result |
|---|---|---|
| builder output under `shell/` | `find shell/build -maxdepth 3` | directory absent |
| alternate output directories | `ls shell/dist`, `ls shell/out` | absent |
| ignore-listed shell state | `git status --short --ignored shell` | empty |
| Electron packages inside the worktree | `ls shell/node_modules/electron/dist/electron.exe` | absent (no `node_modules`) |

The main checkout holds the Electron development dependency at
`E:/LabCairn/shell/node_modules/electron/dist/electron.exe` (249,831,936 B,
2026-11-21 15:06). The `shell/package.json` start script is `electron .`, so
that binary is the development runtime, not a packaged shell; it is not
counted as evidence here. The package declares `electron-builder --win` as
its `dist` script; that build was not run by this read-only card.

The hosted revision was read on 2026-12-24 at `2026-12-24T07:33:41Z`
(`2026-12-24T15:33:41` UTC+8). `GET /health` answered `200` with
`status`, `host`, `port`, `origins` and `task_id`, and carries no revision
field. The hosted web `index.html` answered `200` with `Last-Modified:
Wed, 23 Dec 2026 14:21:23 GMT` (`2026-12-23T22:21:23` UTC+8), and the
release `e2426184` landed in the tree at `2026-12-23 21:04:58 +0800`, so
the web index served after that commit is the 2026-12-23 evening release
and not the earlier `7f214d2d`.

Outside the repository, `E:/labcairn-local/dist/packaged-ui-20261214/` holds
`LabCairn Setup 0.1.0.exe` (233,910,107 B, built 2026-12-14 10:26) and its
unpacked directory. That artifact (2026-12-14) is older than the hosted
release `e2426184` (2026-12-23) and was not launched; it is not offered as
a verification of the current revision. Earlier packaged directories under
`E:/labcairn-local/dist/` are older still.
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

**Result:** the packaged Electron shell is **not verified**. The constraint
is read-only scope: building one writes build products under `shell/`, and
launching an installer changes machine state.

## 3. File import

**The web entry asks the shell, and the shell does the copy.** In
`web/src/views/ImportView.tsx`, the single action calls
`window.labcairnShell.importManuscript()` (lines 86 and 180) and takes no
arguments; when the bridge is absent the page draws the no-bridge message
and disables the button (lines 114 and following). The module
`shell/src/manuscript-import.mjs` states why: the service reads supplied
material from read-only source roots, and no HTTP route accepts bytes
(lines 6-10). The bridge accepts five extensions, copies into the first
declared source root, renames a same-named file instead of overwriting it,
and refuses paths outside the source root.

**The module-level witness was run** from the worktree on 2026-12-24 at
`2026-12-24T07:29:53Z`:

```
node --test shell/test/manuscript-import.test.mjs
```

Result: **20 tests, 20 pass, 0 fail**, duration 547.0116 ms, Node
v24.16.0. The cases use real files in real temporary directories with
synthetic content: an allowed sender's chosen file lands in the source
root, a same-named file is renamed, a traversal is refused before any copy,
a file above the service's read ceiling is refused, and a cancel copies
nothing.

**What is not verified.** The end-to-end path through a packaged shell --
open `#/import`, invoke the native file dialog, choose a synthetic file,
and read the copied result -- was not exercised. It needs a packaged shell
or a driven desktop process with a native dialog; no packaged shell exists
for this revision, the browser path has no bridge and disables the action,
and the hosted organization was not written to. No real material was used.

## 4. Deliverable bytes

Two read-only routes exist for original bytes:

- `GET /artifacts/{artifact_id}/content` (`src/labcairn/api/routes.py:851`),
  which serves an artifact's bytes exactly as they are on disk, with the
  receipt's own content type.
- `GET /review/deliverables` (`src/labcairn/api/routes.py:2303`), which
  takes `project_id` and `dossier_artifact_id` of a closed binding and
  returns the four deliverables base64-encoded, each with its sha256 over
  the decoded bytes. The delivery centre in `web/src/views/DeliveryCenterView.tsx`
  reads that route.

**Hosted probe, read-only.** On 2026-12-24 at `2026-12-24T07:29:53Z`
(`2026-12-24T15:29:53` UTC+8), signed in through `POST /accounts/signin`
with the service token from `GET /session` and the account token in
`X-Labcairn-Session`:

| request | status | reading |
|---|---|---|
| `GET /accounts/me` | 200 | signed in as the account holder |
| `GET /artifacts` | 200 | body `[]`, **0 artifacts** |
| `GET /sources` | 200 | **196 sources** (unchanged from the 2026-12-23 walk) |

With 0 artifacts there is no dossier artifact and no closed binding, so the
deliverables route has **0 testable objects**; no byte comparison against
a receipt was possible and none is claimed.

**Local store corroboration, read-only.** A read-only SQLite query of
`E:/labcairn-local/pilot-ws/labcairn.db` on the same date and time returned:
`artifacts` 12 rows (2 `manifest`, 10 `report`), `review_decisions` 0 rows
and `review_suggestions` 0 rows. There is no review decision and no closed
binding, so this store also holds **0 deliverables**. This is a separate
store from the hosted organization and is reported only as a second count.

## 5. What was not done

No upload, no apply, no verdict, no source change, no deliverable write, no
packaged build, no installer launch, no model request, no push, no pull
request and no CI run. No material, credential or raw probe output was
placed in the repository.

## 6. Hand-off

The three edge items stand as: packaged shell not verified (no builder
output for this revision); file import verified at the module level and
not verified end-to-end; deliverable bytes 0 testable objects because the
hosted organization holds 0 artifacts and the local pilot store holds 0
review decisions. The worktree change is this record and the external-path
ledger refresh; the main session may merge it.
