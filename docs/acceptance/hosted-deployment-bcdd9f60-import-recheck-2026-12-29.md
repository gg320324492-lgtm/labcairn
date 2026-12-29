# Hosted deployment of `bcdd9f60` and live #378 import re-check

**Date:** 2026-12-29 (observations 19:20–19:27 CST).
**Type:** a dated acceptance record. It records the deployment of
`origin/main` `bcdd9f60` (#379, including #378) to the hosted ECS `MNBS`
(`https://labcairn.mnb-lab.cn`) and a live re-check of the #378 import-task
ownership and title fixes against the deployed release.
**Base:** `origin/main` `bcdd9f60` (`Keep HostedStores out of the lifespan's
runtime cast (#379)`), on branch `docs/hosted-bcdd9f60-handoff-379`.
**Status:** deployed and verified with a fictional synthetic Markdown file;
no real material, credential value, session token or cookie is recorded here.

## 1. Result in one line

**`bcdd9f60` is the live release and the #378 live re-check passes.** The
service is `active`, `GET /health` answers `200` on loopback and through HTTPS,
and importing the synthetic `LabCairn-synthetic-test.md` created its own task
without changing the existing pilot task's `bound_source_ids` or
`display_title`; the new project card and task carry the clean synthetic title
without the `# ` prefix, and a repeated import returned the same
`import_id`/`project_id`/`version_id`/`task_id`.

## 2. Read-only pre-check before deployment

The ECS was reached over SSH with the operator's existing key
(`BatchMode=yes`); no credential file was opened for this step.

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/9935caa5` |
| `systemctl is-active labcairn.service` | `active` |
| `GET https://labcairn.mnb-lab.cn/health` | HTTP `200`, `{"status":"ok",...}` |

The live release was `9935caa5` (#378), not `bcdd9f60`, so a new release was
prepared beside it rather than reusing the current directory.

## 3. Deployment of `bcdd9f60`

`git diff --stat 9935caa5 bcdd9f60` showed only
`src/labcairn/api/app.py` and `tests/test_api.py` changed; `pyproject.toml`,
`uv.lock` and the `web/` sources were unchanged. The release was therefore
built with the documented release-reuse pattern:

- `git archive --format=tar.gz -o ... bcdd9f60` was uploaded to
  `/tmp/labcairn-bcdd9f60.tar.gz`; the local and remote SHA-256 both read
  `f9bac9a56911f8d6c87952a83fb1addbf1261a2b98d7feb0bb277ebfe934db91`.
- The archive was extracted as `labcairn` into the new directory
  `/srv/labcairn/releases/bcdd9f60`.
- `.venv` and `web/dist` were copied from `/srv/labcairn/releases/9935caa5`;
  the release path inside the copied `.venv` text files was repointed from
  `9935caa5` to `bcdd9f60`. The new interpreter reported
  `/srv/labcairn/releases/bcdd9f60/src/labcairn/__init__.py` and the console
  script shebang pointed at the new release's `.venv/bin/python3`.
- The new release carries the #379 change
  (`hosted = cast("HostedStores | None", ...)` in `api/app.py:531`).
- `/srv/labcairn/current` was repointed atomically to
  `/srv/labcairn/releases/bcdd9f60`; the previous release `9935caa5` remains on
  disk as the rollback target. No file under `/srv/labcairn/hosted` or
  `/srv/labcairn/secrets` was edited.

### 3.1 Service readings after the switch

| Reading | Result |
|---|---|
| `readlink -f /srv/labcairn/current` | `/srv/labcairn/releases/bcdd9f60` |
| `systemctl is-active labcairn.service` | `active` |
| `GET http://127.0.0.1:8100/health` | HTTP `200`, `status: ok` |
| `GET https://labcairn.mnb-lab.cn/health` | HTTP `200`, `status: ok` |
| startup log `workbench` | `/srv/labcairn/releases/bcdd9f60/web/dist` |

The restart that switched from `9935caa5` to `bcdd9f60` logged the old
release's shutdown failure at 19:20:48 CST: the old process on `9935caa5`
raised `NameError: name 'HostedStores' is not defined` at its own
`api/app.py:531` during shutdown. The new `bcdd9f60` process started at
19:20:51 CST. A second controlled restart at 19:21:03 CST shut the `bcdd9f60`
process down without a traceback or `NameError` and started the replacement
at 19:21:05 CST; the journal since 19:21:03 CST contains no `Traceback`,
`NameError`, `Exception`, `ERROR` or `CRITICAL` lines. The fixed shutdown path
is therefore witnessed on the deployed release.

## 4. Live re-check of #378 on `bcdd9f60`

Authentication used the existing owner account credential file outside the
repository (`E:/labcairn-local/secrets/labcairn-p3a-account-a.txt`), read by a
script that did not print or persist the password, session token or cookie.
Every request went to `https://labcairn.mnb-lab.cn` with the service token
from `GET /session` and the account session header.

The synthetic manuscript `LabCairn-synthetic-test.md` is fictional; its bytes
have SHA-256
`9fd23ba0325425b824e5c24bc19e68bcfb2ebbcf88bf3b9b8265a8c4383686b8` and its
first paragraph is an ATX heading whose text, after removing `# `, is the
15-character synthetic title (UTF-8 SHA-256
`472a20a46fd51f24314c7d0a24cf356f2d12ca4d069d1243a0bca1c4a3feada6`). No real
material was read or uploaded.

Baseline before the first import: 2 tasks, 10 project cards, 0 imports. The
existing pilot task `01a212be-ddd1-7c9a-aaad-c1db083b8bc1` held 197
`bound_source_ids` and its `display_title` had SHA-256 prefix `adf5cea14e74`.

| Check | Reading |
|---|---|
| First `POST /imports` | HTTP `201`, `state: succeeded` |
| Returned task id | `01a2c18c-c31f-75fe-adf0-4da7f1ecf121` (not the pilot task) |
| Returned ids | `import_id imp-b8e8cf3dfa4f2620`, `project_id proj-b8e8cf3dfa4f2620`, `version_id ver-b8e8cf3dfa4f2620`, `source_id src-7e6f7d1ffa2f6a7c` |
| Pilot task `bound_source_ids` | 197 before, 197 after; the synthetic source id is absent |
| Pilot task `display_title` | SHA-256 prefix `adf5cea14e74` before and after |
| Other existing tasks and project cards | unchanged titles/title sources and bindings |
| New task `display_title` | clean synthetic title, `display_title_source: content_first_paragraph` |
| New project card `title` | clean synthetic title, `title_source: content_first_paragraph`, no `# ` prefix |
| New task `bound_source_ids` | 198 entries (the workspace's existing 197 sources plus the synthetic source; no existing task was changed) |
| Counts after first import | 3 tasks, 11 project cards, 1 import |
| Second `POST /imports` with the same bytes | HTTP `201`, `state: succeeded` |
| Second response ids | identical `import_id`, `project_id`, `version_id`, `task_id` and `source_id` |
| Counts after second import | still 3 tasks, 11 project cards, 1 import |

The synthetic import remains in the hosted store as one fictional
project/task/source/version; no existing task, project, source or version was
edited, and no deletion was attempted.

## 5. What is not verified

- No authenticated browser UI walk was performed on `bcdd9f60`; the live
  re-check used the HTTP API.
- No load, concurrency or restart drill was run against the deployed release;
  the controlled second restart was a single clean shutdown/startup reading.
- No rollback was exercised; `releases/9935caa5` remains on disk as the
  rollback target.
- No backup restore was run as part of this card.
- No real material, provider model call, suggestion, approval or spend was
  exercised.

## 6. Raw output

The JSON report produced by the verification script lives outside the
repository at `E:/labcairn-local/tmp/live-import-recheck-20261229.json`; it
carries ids, counts, the synthetic title and hashes only, with no token,
cookie, password or real material text. The probe script is
`E:/labcairn-local/tmp/live_verify_import_bcdd9f60.py`.
