# The five edge items left open on 2026-12-24, measured locally on 2026-12-25

**Date:** 2026-12-25.
**Type:** a dated acceptance record. It closes, with local measurements, the
five items that the two 2026-12-24 records left open:
[`ui-rewalk-edge-items-2026-12-24.md`](ui-rewalk-edge-items-2026-12-24.md)
(packaged Electron shell, file import, deliverable bytes) and
[`event-stream-edge-items-2026-12-24.md`](event-stream-edge-items-2026-12-24.md)
(server-side log at disconnect, a new event during an open stream).
**Tree:** worktree `E:/LabCairn/.claude/worktrees/unruffled-edison-ba3e8f`,
branch `claude/unruffled-edison-ba3e8f`, commit `704fadfc` (equal to local
`main` and `origin/main` at the start of the card).
**Method:** one read-only SSH query of the hosted unit's journal, one real
local `labcairn serve` in a synthetic workspace, one `electron-builder --win`
build written outside the repository, one automation run of the packaged
window and its native file dialog, and one in-process service probe that
drives a synthetic review decision through `POST /review/apply`. Every
measurement below was taken on 2026-12-25 (CST, UTC+8) from this worktree.
**Status:** local evidence only. No push, no pull request, no CI run, no
write to the hosted organization, no real model request or fee, and no
material from `E:/trial-material/`. No credential is printed, stored or
quoted here.

## 1. Result in one line

| item | result | surface |
|---|---|---|
| Server-side log at the mid-frame disconnect | **verified**: the journal is readable over SSH, and the 15:39-15:42 window has zero entries; the service logs no per-connection or disconnect line | hosted ECS, read-only |
| New event during an open stream | **verified**: 2 writes on a second connection produced 2 new frames on an already-open follow stream; 4 events, seq `1..4`, 0 gaps | local synthetic workspace |
| Packaged Electron shell | **verified**: `electron-builder --win` built the installer and `win-unpacked`; the packaged `LabCairn.exe` loaded its local service page | local, unsigned build |
| Native file picker end to end | **verified**: the packaged shell opened its native picker, the synthetic file landed in `materials/` and bound as a source | local, synthetic file |
| Deliverable raw bytes | **verified**: 6 of 6 artifacts returned bytes equal to the receipt hash, size and on-disk bytes, after one accepted verdict and one apply | local, synthetic DOCX sample |

## 2. Server-side log at the mid-frame disconnect

Read-only SSH to `root@60.205.93.8` on 2026-12-25 at `11:04:06 CST` and
`11:17:03 CST` (`journalctl -u labcairn.service ... --no-pager -o short-iso`).
The raw output is in `E:/labcairn-local/edge-items-20261225/journal-read.txt`.

The journal is readable and answers from this external session.

| window | command | lines | error-like lines |
|---|---|---:|---:|
| 2026-12-24 15:39:00 to 15:42:00 | `journalctl -u labcairn.service --since '2026-12-24 15:39:00' --until '2026-12-24 15:42:00'` | 0 (`-- No entries --`) | 0 |
| 2026-12-24 whole day | `--since '2026-12-24 00:00:00' --until '2026-12-25 00:00:00'` | | 0 |
| 2026-12-25 00:00 to 11:17 | `--since '2026-12-25 00:00:00'` | 26 | 0 |

The 2026-12-24 labcairn lines are two `request refused` lines at
`15:28:58` and `15:29:10`; the rest of that day is systemd stop/start lines
around `23:53-23:55`. The 2026-12-25 lines are the startup banner of the
service. A grep across the whole journal for
`error|exception|traceback|disconnect|broken pipe|reset by peer` returns 660
lines, all dated 2026-12-22 (40) and 2026-12-23 (620); the samples are
`ERROR: Exception in ASGI application` and
`sqlite3.OperationalError: database is locked` from those earlier releases.
Zero such lines fall on 2026-12-24 or 2026-12-25.

**What this says and does not say.** The journal is reachable from outside
the host, so "the journal was not readable" is no longer true. The server
does not write a line per connection close or per aborted stream: the
15:39-15:42 probe window opened and aborted streams and left no line at all,
and no error line exists on either day. The absence of an error line is
consistent with a normal client abort, but it is an absence of logging, not a
statement the server made.

## 3. A new event arriving while the stream is open

A local `labcairn serve` started through `tests/workbench_serve_support.py`
in a synthetic workspace at `E:/labcairn-local/edge-items-20261225/ws-sse`,
port `55891`. The workspace held one synthetic Markdown note with one
sentence, was ingested (`sources ingest --json`, source
`src-e5bd543f8a7ad01a`) and carried one claim. The script is
`E:/labcairn-local/edge-items-20261225/sse-live-arrival.py`; its summary is
`sse-live-arrival.json`.

The sequence was:

1. The workspace was bound to the first synthetic task; its first frame
   arrived on `GET /events/stream?after_seq=0&follow=true&poll_seconds=0.05&limit=5000`
   with 2 events (`task_created`, `task_revised`), seq `1..2`.
2. While the stream stayed open, two `POST /report` requests
   (`{"path": "report", "template_id": "default"}`) were sent on a second
   connection. Both answered `200`, writing report revisions `r1` and `r2`.
3. The open stream delivered a new frame for each write.

| measure | value |
|---|---:|
| frames before the writes | 1 |
| frames after the writes | 2 |
| frames total | 3 |
| events total | 4 |
| sequence numbers | `1, 2, 3, 4` |
| gaps / duplicates | 0 / 0 |
| event types in order | `task_created`, `task_revised`, `artifact_recorded`, `artifact_recorded` |
| new frame offsets after the stream opened | 1.484 s and 2.406 s |

No failure was recorded and the service was still alive when the probe
stopped it. The write path was an ordinary route on a second connection; the
stream had already delivered its backlog before the first write.

## 4. Packaged Electron shell

Built in this worktree on 2026-12-25; outputs went outside the repository.

1. `web/dist`: `pnpm build` in `web/` (after
   `pnpm install --frozen-lockfile --prefer-offline`), exit 0. `index.html`
   sha256 `1c1977df14e34b12cfad2390bad8dae84206ddc132701e80bc0a156cdb402c96`.
2. Frozen backend: `node shell/scripts/build-backend-freeze.mjs`, exit 0,
   198.5 s. Output `shell/build/backend-freeze/labcairn/` (2,862 files);
   `labcairn.exe` 44,952,611 B,
   sha256 `d3c4ddec9da9fb8b22c1d9c060f0739630ba8d320bc8c765638b07e4aabd59e0`.
3. Installer: `LABCAIRN_SHELL_DIST_DIR=E:/labcairn-local/edge-package-20261225 pnpm dist`
   in `shell/` (`electron-builder --win`), exit 0. Signing is skipped (no
   certificate configured); the package is unsigned by design.

| artifact | bytes | sha256 | written (CST) |
|---|---:|---|---|
| `E:/labcairn-local/edge-package-20261225/LabCairn Setup 0.1.0.exe` | 234,022,951 | `cb31c6405f4284bc2fcbf87bd208009b1a0fd38bcaab0bfa78d48aa598fe7ca2` | 11:11:08 |
| `LabCairn Setup 0.1.0.exe.blockmap` | 242,801 | `4894734e15338f852824f9e463004d7ec9c4fb1a62481e88ed2bfd8306af01dc` | 11:11:15 |
| `win-unpacked/LabCairn.exe` | 249,831,936 | `355c908ad885fd8399261fc667061380fb85ee55acc042d846492b8a9d87b219` | 11:10:25 |
| `win-unpacked/resources/backend/labcairn/labcairn.exe` | 44,952,611 | `d3c4ddec9da9fb8b22c1d9c060f0739630ba8d320bc8c765638b07e4aabd59e0` | 11:09:54 |
| `win-unpacked` total | 610,543,836 (2,954 files) | | |

The bundled backend exe is byte-identical to the freeze output (same sha256).
No old installer was used: the 2026-12-14 package under
`E:/labcairn-local/dist/` was not touched.

**Launch.** The installer itself was not run. The measured launch used
`win-unpacked`, which is the tree the installer packages. The build ships only
`resources/shell-env.template.json`; on 2026-12-25 at 11:11:45 the live
`resources/shell-env.json` was written beside it, the step the installer's
`materialize-shell-env.nsh` performs at install time:

```json
{
  "cliPath": "backend/labcairn/labcairn.exe",
  "workspace": "E:\\labcairn-local\\edge-items-20261225\\ws-shell"
}
```

`LABCAIRN_SHELL_WORKSPACE` was set to the same workspace and
`win-unpacked/LabCairn.exe` was started with `--remote-debugging-port=9445`
and a private `--user-data-dir`. A first launch against an empty workspace
(the synthetic workspace had been initialized but carried no task) refused
with `task_not_selected` in `E:/labcairn-local/shell-logs/service.log`; the
shell did not load a page. After `labcairn task create`, the second launch
loaded the local service. Read over CDP (`E:/labcairn-local/edge-items-20261225/cdp_eval.py`,
port 9445):

| reading | value |
|---|---|
| page target | `http://127.0.0.1:64833/` |
| title | the sign-in screen title titled with the product name (the service's own Chinese sign-in screen; the page text is not quoted in this record) |
| readyState | `complete` |
| `document.documentElement.dataset.shellTheme` | `dark` |
| `typeof window.labcairnShell.importManuscript` | `function` |
| service log line | origin `http://127.0.0.1:64833`, `static_dir` = `win-unpacked/resources/web-dist` |

So the packaged window started its frozen backend, bound a loopback port and
loaded the local service page. The sign-in flow inside the packaged shell was
not walked here; that path is the subject of the earlier packaged walks.

## 5. Native file picker end to end

Prerequisite: the packaged shell of section 4, still running on the synthetic
workspace `ws-shell`.

- Synthetic file: `E:/labcairn-local/edge-items-20261225/sample-manuscript.md`,
  78 B, sha256
  `b97f63fb77e34a141c949b13b49578672098d31f647ebe88828fe35b654aaa83`.
- Entry: the page's own preload call `window.labcairnShell.importManuscript()`
  evaluated over CDP, which is the single call the Import screen's button
  makes. The page was on the sign-in screen; the bridge checked the sender
  origin, not a session.
- Native dialog: the Electron modal `#32770` titled with the import screen's
  Chinese window title opened in the packaged process. Its real child
  controls were found with Win32: the file name `Edit` (control id 1148)
  received `WM_SETTEXT` with the synthetic path, then the confirm button
  (control id 1, the button whose label is the import action) received `BM_CLICK`
  (`E:/labcairn-local/edge-items-20261225/handle_dialog5.ps1`). Two earlier
  automation attempts did not land the file: UI Automation exposed the
  filename field and the button as `Pane` elements, and `SendKeys` was
  refused with access denied; neither produced an import. The Win32 message
  path did.
- Reply from the bridge:

```json
{"status": "imported", "imported": [{"name": "sample-manuscript.md",
 "targetName": "sample-manuscript.md", "renamed": false}], "refused": []}
```

- After the reply, `E:/labcairn-local/edge-items-20261225/ws-shell/materials/sample-manuscript.md`
  existed with 78 B and sha256
  `b97f63fb77e34a141c949b13b49578672098d31f647ebe88828fe35b654aaa83`, equal
  to the source file. `labcairn sources ingest --json` on the same workspace
  bound it as source `src-96435656ef533572` with the same sha256 and 78 B.

The import therefore ran end to end through the packaged shell, its native
picker and the workspace's declared source root, and the file became a
readable source.

## 6. Deliverable raw bytes after a review decision

An in-process `create_app` driven through `fastapi.testclient.TestClient`
(the pattern of `tests/test_review_api.py`), bound to the synthetic binding
fixture (the binding's own three-case DOCX sample; no provider call). The
script is `E:/labcairn-local/edge-items-20261225/artifact-bytes.py`, and its
output is `artifact-bytes.json`.

| step | result |
|---|---|
| `POST /review/suggestion` (substitute author) | 201 |
| `POST /review/decision` (`accepted`) | 200 |
| `POST /review/apply` | 200 |
| applied marked draft | sha256 `34ccdc2a90d7d3496e30e6266f81b51d79e2e6dd88a9b81d44ff11eeee5f7496` |
| applied clean draft | sha256 `ee70d50777d869f917538126846a529a6d2a24142df3feefa007b2c4931411da` |
| output version | `pv-01a2ab2c-1f5f-7f` |
| dossier artifact | `01a2ab2c-1f79-7269-ba10-187499fb2f42` |

`GET /artifacts` listed 6 receipts. For each, `GET /artifacts/{id}/content`
returned bytes whose sha256 and byte count equal the receipt's
`content_sha256` and `size_bytes` and the bytes of the file at the receipt's
`relative_path` under the synthetic workspace.

| receipt id | kind | content-type | bytes | sha256 | equals receipt | equals disk |
|---|---|---|---:|---|---|---|
| `01a2ab2c-1ea1-7cac-bd27-d26f8e11c8f8` | manifest | application/json | 404 | `497d2763683460945d705964027579d7f2e08c335e02fe501351ea5f343b2d0a` | yes | yes |
| `01a2ab2c-1ec4-70f1-bf26-3756116e5ee2` | other | application/octet-stream | 2,262 | `34ccdc2a90d7d3496e30e6266f81b51d79e2e6dd88a9b81d44ff11eeee5f7496` | yes | yes |
| `01a2ab2c-1ec4-70f2-bce7-d6350ae2d753` | manifest | application/json | 404 | `c1b26a6d58e84969549b81b99036222588f4b6c5a3cc57759a391ff874f1d2f9` | yes | yes |
| `01a2ab2c-1f13-7f7f-937c-27a50e9696b2` | other | application/octet-stream | 2,168 | `ee70d50777d869f917538126846a529a6d2a24142df3feefa007b2c4931411da` | yes | yes |
| `01a2ab2c-1f13-7f80-a38d-dee47453ea16` | manifest | application/json | 404 | `df3fda83f54e7dfab6915b67ceb3ac837e07e37fe380c10833ce3423fb79a8a9` | yes | yes |
| `01a2ab2c-1f79-7269-ba10-187499fb2f42` | manifest | application/json | 1,838 | `68f4533ab82db526532182ff32723d1d2bf83c61b72b47728505045a37a73d81` | yes | yes |

The marked and clean drafts' hashes equal the two `application/octet-stream`
receipts' hashes. Every content response carried
`Content-Security-Policy: sandbox`. 6 of 6 matched; the 2026-12-24 "0
testable objects" limit was about the hosted organization and the local
pilot store, neither of which carries a closed binding, not about this
synthetic path.

## 7. Raw outputs and probes

Everything raw lives outside the repository under
`E:/labcairn-local/edge-items-20261225/` and
`E:/labcairn-local/edge-package-20261225/`. The files used are:
`sse-live-arrival.py`, `sse-live-arrival.json`, `sse-run.log`,
`artifact-bytes.py`, `artifact-bytes.json`, `journal-read.txt`,
`cdp_eval.py`, `handle_dialog5.ps1`, `dialog5.out`, `cdp-import.out`,
`sample-manuscript.md`, and the synthetic workspaces `ws-sse`, `ws-artifact`
and `ws-shell`. None contains credentials, real material or event payload
prose beyond the synthetic sentence. The packaged build and installer are
under `E:/labcairn-local/edge-package-20261225/`.

The external-path ledger was refreshed with
`python scripts/build_external_path_ledger.py --write` for the paths this
record names.

## 8. Local witnesses

Run from this worktree on 2026-12-25 with the repository virtualenv and a
fresh `--basetemp` under `E:/labcairn-local/tmp/`:

```
python -m pytest tests/test_record_citations.py \
  tests/test_external_path_references.py tests/test_status_consistency.py \
  --basetemp=<fresh directory under E:/labcairn-local/tmp> -q
```

**1075 passed in 55.07 s**, exit 0, on the committed tree. Earlier runs
before the record was staged, before the external-path ledger was rebuilt,
and before a literal temp path was replaced with a placeholder each passed
1075 as well (59.64 s, 52.35 s), or failed only on the missing ledger entry
for that literal path. `python scripts/witness_ledger.py 704fadfc HEAD` was
run after the commit: before 5202 test functions, after 5202,
`LOST -- none`, exit 0.
