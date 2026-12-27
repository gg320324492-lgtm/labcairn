# Performance, resource efficiency and architectural limits audit — 2026-12-27

**Date:** 2026-12-27
**Type:** read-only audit. No product code, test or existing document was
changed; the only file written is this one. No CI run, no push, no pull
request, no desktop window or GUI was driven, and no real material or
credential was read. The hosted deployment was read with anonymous GET
requests only. Synthetic documents were generated in a temporary workspace
outside the checkout.
**Tree audited:** `9b07e334` on `audit/desktop-import-trust-2026-12-27`
(based on `478de6fb`). The functional and trust audit is
`docs/audit/desktop-import-trust-2026-12-27.md`; this report does not repeat
its findings.
**Environment:** Windows x86_64; Python 3.12.13 in the project virtualenv
(507.1 MB); Node 24.16.0; pnpm 9.15.9; `web/node_modules` 784.3 MB;
`shell/node_modules` 1,037.1 MB; Electron 45.2.3 distribution 357 MB. Local
measurements used a temporary workspace with one task and no material; hosted
measurements used `https://labcairn.mnb-lab.cn` anonymously from the same
machine. Timings are wall-clock on this machine and are not runner
measurements unless stated.

**Verdict.** "100x" is not a credible general target. The hot paths are
already milliseconds (local GET 1.5-4.4 ms; `/health` 0.6 ms) or dominated by
network and provider latency (hosted TTFB 45-89 ms; model calls are external);
100x would require sub-millisecond HTTP + SQLAlchemy + JSON or faster-than-RTT
networking. The floors are about 0.3-1 ms per local request, the RTT for
hosted, and provider latency for model calls.

100x is reachable in four measured dimensions: read latency behind a long
SQLite writer (978.9 ms to 5.4 ms, 181x, using the existing read-only engine);
redundant frontend requests per render (9 to 0; 41 load requests to about 12);
repeat manuscript reads (12-94 ms parse to under 1 ms with a verified-hash
cache); and hosted first-load bytes (597 KB to about 155 KB gzip, 3.8x; 0
bytes on repeat with immutable caching).

The largest architectural limit is the transaction policy: every local request
forks a session on the write engine with `BEGIN IMMEDIATE`, reads included
(`src/labcairn/db/session.py:198-204`,
`src/labcairn/api/request_context.py:129-140`), and a real-model suggestion
run keeps that transaction open across every model call, committing only at
the end (`src/labcairn/application/model_suggestions.py:1307-1659`;
`src/labcairn/application/model_request.py:251`). A slow model call holds the
global write lock; other requests wait up to the 10 s busy timeout and then
fail with 500 `database is locked`. The second limit is the frontend:
`useWorkbench` has an effect with no dependency list
(`web/src/app/useWorkbench.ts:230-250`), so every render fires nine requests
(measured 41 on load, 9 per prompt-chip click; the composer's `onChange`
calls the same setter, `web/src/app/Workbench.tsx:414`).

Resource efficiency is dominated by the packaged artifacts: frozen backend
222 MB, unpacked app 588 MB, installer 233.9 MB. About 65 MB of the freeze is
provider extras and dev tools no product file imports (botocore 22 MB, grpc
12 MB, cryptography 9.5 MB, hf_xet 8 MB, tokenizers 7.5 MB, tiktoken 2.4 MB,
fastavro 0.9 MB, mypy 0.9 MB, google 0.7 MB, boto3 0.7 MB); `Protocol` has
only OpenAI, Anthropic and OpenAI-compatible
(`src/labcairn/providers/credentials.py:58-70`). The owner's 2026-11-17
release-graph decision keeps the pydantic-ai extras, so trimming the freeze is
a policy decision.

The test suite is 5,081 tests in 293 shard files: 1,712.4 s Ubuntu / 3,236.8 s
Windows, eight shards at 214.1 s / 404.6 s. A 100x target (17 s / 32 s) is
impossible without deleting tests; 1.5-3x is realistic by batching
subprocesses, sharing fixtures and moving a few integration walks off the
every-PR path.

---

## 1. What was measured

### 1.1 Local service and CLI

| Measurement | Result |
| --- | ---: |
| `labcairn --help` (venv, 3 runs) | 0.464-0.507 s |
| `labcairn --help` (frozen) | 0.779 s |
| `labcairn doctor --json` | 1.885-2.078 s |
| `labcairn task status --json` | 1.729-1.836 s |
| `labcairn init` on a fresh workspace | 3.834 s; DB 1,085,440 B; revision 0047 (47 migration files) |
| `labcairn serve` to first `/health` 200 | 2.199-2.737 s (venv); 2.199 s (frozen) |
| `import labcairn.api.app` | 1.72-2.08 s |
| `import labcairn.cli` | 0.365 s |
| migration check on a store at head | `current_revision` 21.7 ms; `head_revision` 39.0 ms; `upgrade_to_head` no-op 53.5 ms |
| backend RSS | venv 118.4 MB + 5.2 MB launcher; frozen 128.7 MB |

GET medians (30 requests, keep-alive, local, one task, empty material):

| Path | Median ms | p95 ms | Bytes |
| --- | ---: | ---: | ---: |
| `/health` | 0.60 | 1.02 | 179 |
| `/task` | 4.42 | 6.45 | 437 |
| `/sources` | 1.47 | 1.88 | 2 |
| `/projects/cards` | 1.58 | 2.04 | 2 |
| `/` | 2.07 | 2.81 | 595 |
| `/assets/index-CTGfVXIs.js` | 3.16 | 3.92 | 478,078 |
| `/assets/index-D8mYyquG.css` | 1.94 | 2.67 | 117,443 |
| `/openapi.json` | 3.18 | 5.82 | 269,898 (first call 441 ms) |

No response carried `Content-Encoding` or `Cache-Control`; StaticFiles
returned an ETag.

### 1.2 SQLite concurrency

| Measurement | Result |
| --- | ---: |
| baseline GET `/task` (50 requests) | median 3.53 ms; p95 4.46 ms |
| GET `/task` while a raw connection holds `BEGIN IMMEDIATE` for 1.0 s | 978.9 ms (200) |
| 8 threads x 25 GET `/task` | 0.92 s wall; 217 rps; median 8.08 ms; p95 75.58 ms; max 786.25 ms |
| serial 200 GET `/task` | 0.89 s; 225 rps |
| 8 threads x 10 POST `/task/select` | 1.28 s; 62.7 rps; median 25.6 ms; p95 302.4 ms; max 1,108.54 ms; 0 errors |
| read-only prototype: GET `/task` | median 3.59 ms; p95 4.84 ms |
| read-only prototype: 8 threads x 25 GET `/task` | 0.86 s; 232.8 rps; p95 49.44 ms; max 63.6 ms |
| read-only prototype: GET `/task` while writer holds lock | 5.4 ms (200) |
| raw 8 x 50 parallel reads: write vs read-only engine | 2,498 vs 5,239 rps |
| raw read while writer holds lock: write vs read-only engine | 989.0 vs 0.68 ms |

The read-only prototype used the existing
`create_db_engine(..., readonly=True)` and
`application_context(..., readonly=True)`; no product code was changed. It
ran as a separate server process on the same temporary workspace. Normal-case
GET latency and throughput are not SQLite-bound (3.5 ms request against
0.07 ms of SQL); the write engine's cost is the stall behind a long writer and
the 10 s busy-timeout failure. The read-only engine removes the stall (181x)
without changing normal-case latency (3.59 vs 3.53 ms) or throughput much
(233 vs 217 rps).

### 1.3 Frontend

- Anonymous login page: 6 requests, 597,547 B transferred (478,078 B JS +
  117,443 B CSS, uncompressed), FCP 204 ms local / 184 ms hosted.
- Signed-in workbench load: 41 requests. The nine-endpoint batch (`/health`,
  `/session`, `/tasks`, `/task`, `/plan`, `/steps`, `/sources`,
  `/artifacts`, `/review/authorisation`) fires three times (27 requests),
  plus `/accounts/policy`, `/accounts/me`, `/conversations`, `/models`,
  `/skills`, `/projects/cards`, `/workspaces`, `/review/rounds`,
  `/workspaces/default/conversations`, `/workspaces/default/projects/cards`,
  `/favicon.ico`, `/`, JS and CSS. FCP 224 ms, 89 DOM nodes, 2.7 MB heap.
- Five prompt-chip clicks: 45 requests, exactly 9 per click. The textarea was
  disabled because no model is configured; the composer's `onChange` calls the
  same `setQuestion` setter (`web/src/app/Workbench.tsx:414`,
  `web/src/skills/HomeComposer.tsx:372-380`), so the same 9 requests per
  keystroke follow when a model is configured.
- Hosted static: JS 478,078 B uncompressed, TTFB 53-82 ms, total 111-156 ms;
  CSS 117,443 B, total 79-131 ms; `/openapi.json` 269,898 B, total 98-133 ms;
  a conditional GET returns 304 in 81 ms. No `Content-Encoding`, no
  `Cache-Control`; nginx 1.18.0.
- Bundle: one JS chunk 478,078 B (gzip 138,457 B, brotli 117,033 B), one CSS
  117,443 B (gzip 15,486 B, brotli 13,164 B), one dynamic `reviewFixture`
  chunk 8,561 B. The only dynamic import is `./reviewFixture`
  (`web/src/views/reviewClient.ts:63,87`); 20 view components are in the main
  chunk, so the login screen downloads the whole workbench bundle.

### 1.4 Document parsing

Synthetic DOCX generated with python-docx in a temporary workspace (no real
material):

| Paragraphs | Bytes | `read_document` ms (3 runs) |
| ---: | ---: | ---: |
| 100 | 37,041 | 12.0-20.4 |
| 1,000 | 40,069 | 18.4-26.8 |
| 5,000 | 52,828 | 54.2-94.3 |

SHA-256 of the same bytes took 0.04-0.10 ms.
`read_review_manuscript` and `read_manuscript_paragraphs` call
`_read_review_document`, which reads the bytes, hash-checks and calls
`read_document` on every request
(`src/labcairn/application/review.py:637-663,666-709`;
`src/labcairn/material/ooxml.py:1022-1090`). There is no cache. The synthetic
document has no tracked changes or comments, so annotated manuscripts will be
slower.

### 1.5 Packaging

- Frozen backend: 222 MB; `labcairn.exe` 44,909,996 B; `_internal` 179 MB.
  Largest entries: botocore 22 MB, numpy.libs 21 MB, matplotlib 15 MB, PIL
  13 MB, grpc 12 MB, cryptography 9.5 MB, hf_xet 8 MB, pdfminer 7.9 MB,
  tokenizers (7.5 MB), pypdfium2_raw (7.1 MB), lxml (6.7 MB), numpy (6.1 MB),
  pydantic_core (5.3 MB), tiktoken (2.4 MB), sqlite3.dll (1.6 MB), libssl (1.6 MB),
  docx 1.0 MB, fastavro 0.9 MB, mypy 0.9 MB, google 0.7 MB, boto3 0.7 MB.
- Latest build artifact on this machine (2026-12-14, not rebuilt at
  `9b07e334`): installer 233,910,107 B; unpacked 588 MB; `LabCairn.exe`
  249,831,936 B; `resources/backend` 222 MB; `resources/web-dist` 757 KB;
  `app.asar` 1.9 MB; `app.asar.unpacked` 7.2 MB.
- None of the heavy third-party libraries in the freeze table is imported by
  `import labcairn.api.app` or `import labcairn.cli`: a grep of
  `-X importtime` for botocore, grpc, tokenizers, hf_xet, tiktoken,
  cryptography, mypy, fastavro, matplotlib, PIL, pdfminer, pypdfium2, lxml,
  numpy, reportlab, openpyxl and docx found no third-party import. The freeze
  carries them because PyInstaller follows the installed graph.

### 1.6 Tests and CI

- 293 files in `.github/ci-shards.json` (measured_at
  `478de6fb50742181e94b515147824fb5d0a83c9c`); 5,081 `def test_` in 345
  Python files under `tests/`.
- Totals: Ubuntu 1,712.4 s; Windows 3,236.8 s. Eight shards balanced at
  214.1 s Ubuntu / 404.6 s Windows each.
- Top 10 files: 607.3 s Ubuntu (35.5%) and 1,254.8 s Windows (38.8%). Windows
  top: `test_hosted_isolation.py` 280.6, `test_workspaces.py` 151.9,
  `test_outsider_claim_count.py` 145.9, `test_smoke_path.py` 125.3,
  `test_cli.py` 124.3, `test_store_migrations.py` 113.3, then 94.9, 77.6,
  70.9 and 69.9.
- Per-file pytest process overhead: `tests/test_capability_namespaces.py`
  (3 tests) took 2.32 s wall for 0.11 s of test time; collection of
  `tests/test_id_aliases_are_nominal.py` took 2.34 s wall.
- 56 test files use subprocess, 14 use sleep; 25 mention mypy, 27 TestClient,
  9 CliRunner.
- `test_hosted_isolation.py` (20 tests) uses a real hosted harness with two
  real store files; two tests serve the app over a real loopback uvicorn
  socket (`tests/test_hosted_isolation.py:373-397,448-527`).
  `test_outsider_claim_count.py` (11 tests) reads the shared outsider walk;
  its docstring records 119.1 s for witness mode and 6,619.3 s for reviewer
  mode.
- CI wall-clock readings in `.github/CI.md`: longest `python-quality` job
  2,498 s (41.6 min, run 46644666934, 2026-12-01), a 31-minute shard, and a
  quieter 14-minute reading (run 46878203070, 2026-12-02); timeout 90 min. The
  2026-12-03 shard study measured 6-shard wall 840 s (14.0 min) Windows / 391 s
  (6.5 min) Ubuntu, prefix before pytest 38 s / 13 s, and estimated 8 shards at
  580 s (9.7 min) / 271 s (4.5 min). `CLAUDE.md` still quotes the 8-shard
  measurement at `2ec3e01c` (304.0 s Windows / 182.7 s Ubuntu per shard); the
  current table at `478de6fb` is 404.6 / 214.1. The cost table is a model;
  runner variance is large.

---

## 2. Where 100x is physically or correctness-bound

| Dimension | Baseline | 100x target | Floor | Realistic max | 100x? |
| --- | ---: | ---: | --- | ---: | --- |
| Local GET `/task` | 3.5 ms | 35 us | 0.3-1 ms (HTTP + SQLAlchemy + pydantic + JSON) | 2-5x | no |
| Hosted first-load bytes | 597 KB | 6 KB | about 130-155 KB gzip/brotli | 3.8-4.6x | no |
| CLI `task status` | 1.73-1.84 s | 17-18 ms | interpreter + imports about 0.3-0.6 s | 2-4x | no |
| Server startup | 2.2-2.7 s | 22-27 ms | Python + FastAPI + SQLAlchemy + Alembic + uvicorn about 0.8-1.2 s | 1.5-2.5x | no |
| Installer | 233.9 MB | 2.3 MB | Electron exe alone 249.8 MB unpacked; backend 222 MB | 1.3-2x | no |
| JS bundle | 478 KB | 4.8 KB | React + ReactDOM about 190 KB raw | 2-4x | no |
| Test suite total | 1,712 s Ubuntu / 3,237 s Windows | 17 s / 32 s | 5,081 tests with real SQLite/HTTP/CLI; even 50 ms/test = 254 s | 1.5-3x | no |
| CI wall clock | 214 s Ubuntu / 405 s Windows per shard + 13/38 s prefix | 2-4 s | checkout + setup alone 13-38 s | 1.5-2x | no |
| Manuscript parse (first read) | 12-94 ms for 100-5,000 paragraphs | 0.12-0.94 ms | linear full parse | about 1x | no |
| Repeat manuscript read | 12-94 ms | 0.12-0.94 ms | under 1 ms with verified-hash cache | 12-94x+ | yes (cache) |
| Read behind a long writer | 978.9 ms | 9.8 ms | about 4-6 ms (read-only snapshot) | 181x measured | yes |
| Redundant requests per render | 9 | 0.09 | 0 | 9 to 0 | yes |

---

## 3. Where 100x is reachable

### 3.1 Read latency behind a long writer: 978.9 ms to 5.4 ms (181x)

Measured with the existing `create_db_engine(..., readonly=True)` and
`application_context(..., readonly=True)`; no product code changed. The
read-only engine uses a deferred `BEGIN` and `PRAGMA query_only=ON`
(`src/labcairn/db/session.py:133-138,185-204`), and the CLI already uses it
in five read-only commands (`src/labcairn/cli/commands.py:1124,1430,2350,2383,2561`;
`src/labcairn/cli/workspace.py:752-785`). The API does not: local
`_forked` forks from the write engine
(`src/labcairn/api/request_context.py:129-140`), and hosted only rolls back
before yielding (`request_context.py:116-127`). Normal-case latency is
unchanged (3.59 vs 3.53 ms) and parallel throughput is similar (232.8 vs
217 rps); the win is the 181x stall removal and the elimination of the 10 s
busy-timeout 500.

### 3.2 Frontend redundant requests: 9 to 0 per render

Measured 41 requests on load and 9 per prompt-chip click. The effect has no
dependency list by design ("a cached copy is a second source of truth",
`web/src/app/useWorkbench.ts:247-250`). The design intent can be kept by
depending on `readCycle` and triggering `readAgain()` from the event stream
and explicit actions, rather than reading on every render. Also cache the
`/session` path once (`web/src/api/client.ts:221-226`). Expected: 41 to
about 12 requests on load; 9 to 0 per render or keystroke. On hosted, 9
requests per keystroke at 45-89 ms TTFB would be 0.4-0.8 s of network work per
keystroke.

### 3.3 Repeat manuscript reads: 12-94 ms to under 1 ms

Cache the parsed `RevisionDocument` by verified `(sha256, size)`; the
version already carries `source_content_sha256`, and
`_read_review_document` hash-checks before parsing. A bounded LRU keyed by
the verified hash preserves the "same door" rule: a drifted file still
refuses, and a hit is only possible after the hash matches. First parse
unchanged; repeat reads 12-94x faster for 100-5,000 paragraphs.

### 3.4 Hosted bytes and caching: 597 KB to about 155 KB gzip, 0 bytes on repeat

Hosted nginx serves the 478,078 B JS and 117,443 B CSS uncompressed, with no
`Cache-Control`; a conditional GET returns 304 in 81 ms. Enabling gzip or
brotli and `Cache-Control: public, max-age=31536000, immutable` for hashed
assets (and `no-cache` for `index.html`) cuts first load 3.8-4.6x and repeat
load to 0 bytes. Local `StaticFiles`
(`src/labcairn/api/app.py:572-582`) also has no compression or cache headers;
loopback makes compression less urgent, but the same headers are harmless.

---

## 4. Architectural limits and root causes

### 4.1 Transaction policy: the write lock is held across long work

- Every local request forks a session on the write engine; every transaction
  opens `BEGIN IMMEDIATE`, reads included (`session.py:198-204`;
  `request_context.py:129-140`). Hosted rolls back before yielding
  (`request_context.py:116-127`); local does not.
- `SuggestionLoop.run()` reads events and paragraphs, then calls the model
  per opinion; the only commit is in `_finish()`
  (`model_suggestions.py:1307-1659`). `request_model` calls `send()`
  before any commit (`model_request.py:251`); `transmit_request` and
  `consume_approval` do not commit (`model_transmit.py:140-192`,
  `application/approvals.py:291-345`). A real-model run holds the write lock
  across every model call and retry/backoff sleep. Other requests wait up to
  `DEFAULT_BUSY_TIMEOUT_MS = 10_000` (`session.py:116`) and return 500
  `database is locked`.
- `GET /events/stream` already uses its own session and rolls back between
  polls (`routes.py:1062-1145`); the pattern is not applied to ordinary GETs
  or model calls.
- Fix: read-only engine for GET routes (or deferred read transaction), and
  commit or roll back before `send()` in `request_model` and before each model
  call; record the exchange in a short transaction after the call.

### 4.2 Render-driven reads

- `useWorkbench` effect with no dependency list
  (`useWorkbench.ts:230-250`); `readEverything` fires nine requests
  (`useWorkbench.ts:187-201`); `sessionPath()` fetches `/session` each
  time (`client.ts:221-226`). `useReviewRound` has dependencies
  (`useReviewRound.ts:167-247`), so it does not share the bug.
- The "no cached copy" rule is about not holding a second source of truth, not
  about reading on every render; reading on `readCycle` plus SSE invalidation
  keeps the rule.

### 4.3 Re-parsing the manuscript on every read

- `read_review_manuscript` and `read_manuscript_paragraphs` call
  `_read_review_document`, which reads the bytes, hash-checks and calls
  `read_document` (`review.py:637-663,666-709`; `ooxml.py:1022-1090`).
  Measured 12-94 ms for synthetic 100-5,000 paragraphs; no cache. The
  `/review/manuscript` route (`routes.py:1730-1741`) is called on round load
  and on `readCycle` changes.

### 4.4 Static serving, compression and caching

- `_mount_workbench` mounts `StaticFiles(directory=static_dir, html=True)`
  at `/` (`app.py:572-582`); no `GZipMiddleware`, no cache headers. Hosted
  nginx has no gzip or brotli and no `Cache-Control`; `index.html` 595 B,
  JS 478 KB, CSS 117 KB. The login screen loads the whole workbench bundle
  because the only dynamic import is `reviewFixture`
  (`web/src/views/reviewClient.ts:63,87`); 20 view components are in one
  chunk. Compression and immutable caching are the cheaper first step.

### 4.5 Startup and imports

- `import labcairn.api.app` 1.72-2.08 s; `import labcairn.cli` 0.365 s.
  Cumulative import times (overlapping): `accounts_routes` 522 ms,
  `fastapi` 495 ms, `request_context` 491 ms, `accounts.mail` 405 ms,
  `accounts.service` 399 ms, `application.context` 276 ms, `sqlalchemy`
  179 ms, `db.models` 137 ms, `db.migrations` 131 ms, `alembic` 126 ms;
  `api.routes` 80 ms, `contracts` 69 ms, `model_suggestions` 52 ms,
  `editing.drafts` 23 ms, `conversation_reply` 17.6 ms, `roles.guidance`
  14.4 ms, `editing.survey` 13.6 ms.
- CLI `--help` 0.49 s, `task status` 1.73-1.84 s, `doctor` 1.89-2.08 s;
  server 2.2-2.7 s; frozen `--help` 0.78 s, server 2.2 s. The migration check
  is cheap (current 21.7 ms, head 39.0 ms, no-op upgrade 53.5 ms); the cost is
  imports. Lazy imports in the CLI and API hot paths are the lever; 100x is
  impossible because the interpreter and core frameworks are the floor.

### 4.6 Packaging and the freeze

- 222 MB freeze; 588 MB unpacked; 233.9 MB installer; Electron exe 249.8 MB.
  The freeze carries about 65 MB of provider extras and dev tools not imported
  by product code, plus about 55 MB of analysis stack (numpy 27, matplotlib 15,
  PIL 13) and about 15 MB of PDF stack (pdfminer 7.9, pypdfium2_raw 7.1).
  `mypy` (0.9 MB) is a dev tool. The owner's release-graph decision keeps the
  pydantic-ai extras; `Protocol` has only OpenAI, Anthropic and
  OpenAI-compatible (`credentials.py:58-70`). Trimming the freeze (not the
  lockfile) is a policy decision with a witness; it cannot reach 100x because
  Electron and the Python runtime are the floor.

### 4.7 Tests and CI

- 5,081 tests, 293 shard files, 1,712.4 s Ubuntu / 3,236.8 s Windows; top 10
  files 35.5% / 38.8%; 56 files use subprocess, 14 use sleep; per-file pytest
  process overhead about 2.2 s. `test_hosted_isolation.py` uses a real hosted
  harness and two real uvicorn sockets; `test_outsider_claim_count.py` reads a
  shared outsider walk (119.1 s witness mode, 6,619.3 s reviewer mode);
  `test_cli.py` and `test_store_migrations.py` spawn subprocesses and
  migrations. The workflow deliberately has no `-n` because xdist lost on
  Windows (`.github/workflows/python.yml:438-462`). The `evaluation` job
  runs the same offline classes on a schedule (1,712.3 s, 28.5 min) and is not
  a PR gate (`.github/CI.md:480-484`).
- 100x is impossible; 1.5-3x is realistic by batching subprocess tests,
  invoking the CLI in-process where the witness allows, replacing sleeps with
  fake clocks, splitting the slowest files, and moving the outsider walk and
  hosted isolation to a scheduled or fewer-shard path. Those two files are
  integration evidence, not unit coverage, and 13% of the Windows total.

---

## 5. Is this work necessary?

- SQLite is right for a local-first single-user app; the problem is the
  transaction policy, not SQLite.
- Electron is the largest single artifact (249.8 MB exe, 233.9 MB installer).
  WebView2 or Tauri would cut shell size and memory, but rewrites 3,245 lines
  of shell and 24 shell test files and changes the cross-platform story; a
  product decision, not a quick win.
- The pydantic-ai extras are the largest avoidable freeze cost (about 65 MB)
  for providers the product cannot select. The owner's 2026-11-17 decision
  kept them; re-open it, or exclude unused provider SDKs from the freeze while
  keeping the lockfile.
- The test suite is 2x the product code and 5,081 tests; ten files are about
  37% of it. Moving the outsider walk and
  real-uvicorn hosted isolation off the every-PR path, or batching their
  subprocesses, buys more than adding shards. The scheduled `evaluation` job
  duplicates the same tests; running only the blocker witnesses or reusing
  shard results would cut 28.5 min of scheduled runner time.

---

## 6. Layered plan, witnesses and rollback

| Layer | Change | Expected gain | Witness / verification | Rollback trigger |
| --- | --- | --- | --- | --- |
| L1 | Read-only engine for GET; commit before model calls | 978.9 to 5.4 ms under a writer (181x); no 10 s busy-timeout 500 | Extend `tests/test_api_concurrency.py`: hold `BEGIN IMMEDIATE` on a raw connection, assert GET `/task` under 100 ms; a slow transport does not block GET `/task` | Any write on a read path; any refusal change |
| L1 | `useWorkbench` deps; cache session path | 41 to about 12 load requests; 9 to 0 per render | Vitest fetch count: one batch per `readCycle`, zero per unrelated state change | Any stale screen after a write |
| L1 | gzip/brotli and immutable cache headers | 597 to about 155 KB first load; 0 bytes repeat | Curl headers; hosted check; local StaticFiles test | Any HTML cached stale; any asset 404 |
| L1 | Manuscript cache by verified hash | 12-94 ms to under 1 ms repeat | Two reads parse once; hash mismatch still refuses; LRU bound | Stale text after a file change |
| L1 | Lazy imports in CLI and API | `--help` 0.49 to about 0.25 s; `task status` 1.75 to about 0.8 s; server 2.2-2.7 to about 1.2-1.6 s | `-X importtime` budget test; CLI smoke | Any command missing an import |
| L2 | Freeze trim; lazy analysis and PDF stacks | Backend 222 to about 150 MB; installer 234 to about 170-180 MB | Freeze size check; feature smoke (DOCX, PDF, XLSX, figure, report, provider); release-graph witness updated | Any feature broken; any release-graph test red |
| L2 | Web code splitting | Login JS 478 to about 200 KB raw / about 65 KB gzip | Bundle size test; Playwright login load | Any route failing to load |
| L2 | Test suite batching and scheduling | 1.5-3x on slow files; CI wall 1.5-2x | Remeasure shards (`python .github/remeasure_shards.py <run-id>`), `test_ci_shard_coverage.py` | Any lost assertion; any shard imbalance |
| L3 | Electron replacement or trim | Installer 234 to about 100-130 MB (with backend trim) | Shell tests; packaged drill | Any shell regression |

Verification commands (repo-relative):

- `python -X importtime -c "import labcairn.api.app"`
- `python -m pytest tests/test_api_concurrency.py -q`
- `curl -s -o /dev/null -w '%{http_code} %{time_starttransfer} %{time_total} %{size_download}\n' http://127.0.0.1:8000/task`
- `curl -s -D - -o /dev/null https://labcairn.mnb-lab.cn/assets/index-CTGfVXIs.js`

Rollback criteria: any change that weakens a refusal, a transaction boundary,
a hash check or a witness; any cache that can serve bytes without a verified
hash; any packaging trim that breaks a feature or a release-graph test; any
measured gain below 20% or p95 regression above 10%; any new flakiness.

---

## 7. Bottom line

100x is not a credible single target. The honest target is to remove the two
order-of-magnitude cliffs (write-lock stall 978.9 to 5.4 ms; redundant requests
9 to 0 per render; repeat parse 12-94 to under 1 ms; hosted bytes 597 to about
155 KB) and take the 1.5-3x wins on startup, tests, CI and package size.
