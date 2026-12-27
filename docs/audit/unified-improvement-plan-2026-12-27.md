# Unified improvement plan — 2026-12-27

**Status:** planning document only. No product code was changed by this
document; it consolidates two read-only audits of tree `478de6fb` on branch
`audit/desktop-import-trust-2026-12-27`:

1. `docs/audit/desktop-import-trust-2026-12-27.md` (`9b07e334`) — functional
   and trust gaps found in the 2026-12-26 manual test report and synthetic
   manuscript.
2. `docs/audit/performance-limits-2026-12-27.md` (`e10274cd`) — first-principles
   performance and architectural limits with measured baselines.

**Owner's framing.** Improve capability by 100x without adding resources and
without sacrificing any feature, correctness, stability or maintainability.
The performance audit's honest answer is that 100x is not a global target:
normal hot paths are already 0.6-4.4 ms, hosted paths are RTT-bound, and model
calls are provider-bound. The 100x goal is reachable in four specific measured
dimensions, and the unified plan below lands those first, then closes the
functional/trust gaps that prevent the system from being relied on.

---

## 1. Target contract and non-negotiables

- No new infrastructure, no new process tier, no added runtime dependency, no
  external service, no new credential surface.
- Keep every current feature, refusal, anchor, approval gate and witness.
  Every card carries its own witness and a measured before/after.
- Repository language stays English; UI stays Chinese; one long-lived branch
  `main`; no push or PR without the owner's decision.
- Claims are measured, not asserted. Every gain below names its baseline
  command/condition and its verification witness.
- Packaging stays on the owner's 2026-11-17 release-graph decision until the
  owner re-opens the freeze-trim policy.

---

## 2. Measured baselines (from the two audits)

| Dimension | Measured now | Physical / correctness floor |
| --- | ---: | --- |
| Local GET `/health`, `/sources`, `/projects/cards`, `/task` | 0.60 / 1.47 / 1.58 / 4.42 ms | about 0.3-1 ms (HTTP + SQLAlchemy + JSON) |
| Local GET `/task` behind a 1 s writer lock | 978.9 ms | 5.4 ms with the existing read-only engine |
| Hosted TTFB | 45-89 ms | network RTT |
| Frontend requests on workbench load / per prompt-chip click | 41 / 9 | about 12 / 0 |
| Repeat manuscript parse (100-5,000 paragraphs) | 12-94 ms | under 1 ms with a verified-hash LRU |
| Hosted login bundle | 597,547 B uncompressed | about 155 KB gzip; 0 B repeat with immutable cache |
| CLI `--help`, `task status`, `serve` to `/health` | 0.49 / 1.75 / 2.2-2.7 s | about 0.25 / 0.8 / 1.2-1.6 s via lazy imports |
| Frozen backend / unpacked app / installer | 222 / 588 / 233.9 MB | about 150 / - / 170-180 MB after freeze trim |
| CI suite (5,081 tests, 293 files, 8 shards) | 1,712.4 s Ubuntu / 3,236.8 s Windows | 1.5-2x by batching; 100x impossible without deleting tests |

---

## 3. Program: four waves, one acceptance gate per wave

Each wave is a batch of cards. Each card leads with its kind
(code / measurement / maintenance), carries witnesses, and does not push or
open a PR on its own. The main session batches roughly five cards per PR, one
CI run, one merge, then `python scripts/witness_ledger.py <before> <after>`.

### Wave 1 — the four measured 100x wins (P0 performance, no feature change)

**W1-C1 (backend): read-only read path and short write transactions.**
Use the existing `create_db_engine(..., readonly=True)` /
`application_context(..., readonly=True)` for GET routes; commit or roll back
before `request_model` calls `send()` so a model request never holds the global
write lock. Measured gain: 978.9 ms to 5.4 ms (181x) behind a writer, removal
of the 10 s `database is locked` 500, normal-case latency unchanged
(3.59 vs 3.53 ms) and parallel throughput similar (232.8 vs 217 rps).
Witnesses: extend `tests/test_api_concurrency.py` with a raw
`BEGIN IMMEDIATE` holder asserting GET `/task` under 100 ms; a slow provider
transport does not block GET `/task`; no write on a read path; no refusal
vocabulary regression. Rollback: any write on a read path or any refusal drift.

**W1-C2 (frontend): read on `readCycle`, not on render.**
Add a dependency list to `useWorkbench`'s read effect
(`web/src/app/useWorkbench.ts:230-250`), trigger `readAgain()` from the event
stream and explicit actions, and cache `/session` once
(`web/src/api/client.ts:221-226`). This preserves "a cached copy is a second
source of truth": the event stream and actions invalidate reads, not every
render. Measured gain: 41 to about 12 requests on load; 9 to 0 per render or
keystroke. Witness: Vitest fetch count, one batch per `readCycle`, zero per
unrelated state change; stale screen after a write is a rollback trigger.

**W1-C3 (backend): bounded LRU of verified `RevisionDocument`.**
Key by `(sha256, size)` after the existing hash check in
`_read_review_document` (`review.py:637-663`), so the "same door" rule stays
intact and a drifted file still refuses. Measured gain: 12-94 ms to under 1 ms
on repeat reads for 100-5,000 paragraphs. Witness: two reads parse once;
hash mismatch still refuses; LRU bound is tested; stale text after a file
change is a rollback trigger.

**W1-C4 (serving): compression and immutable asset caching.**
Enable gzip or brotli and `Cache-Control: public, max-age=31536000, immutable`
for hashed assets, `no-cache` for `index.html`, in hosted nginx and local
`StaticFiles` (`api/app.py:572-582`). Measured gain: 597 KB to about 155 KB
gzip first load, 0 bytes repeat. Witness: curl headers, hosted check, local
StaticFiles test; stale HTML or asset 404 is a rollback trigger.

### Wave 2 — import loop and project ownership (P0/P1 functional, from audit 1)

**W2-C1 (shell + backend): end-to-end import state machine.**
Carry `project_id` and source `sha256` through choose -> copy -> create
task/project/version -> ingest -> extract comments -> locate -> round; return
a state, error code and diagnostic id at every step; make retries idempotent
and survive restart. Expose authorised local create/ingest routes or have the
shell invoke the CLI; in hosted mode add an authorised upload route or disable
the local bridge with a clear continue path. The current `#373` hosted default
makes this urgent: `installImportIpc` copies into a local directory the hosted
service never reads, while a plain browser has no shell bridge at all.
Witnesses: fake-provider end-to-end md/docx choose -> project card -> review
round; hosted import never writes a local workspace; repeated click,
interruption and restart idempotence; 500 carries reason and diagnostic id.

**W2-C2 (frontend): new-project ownership and handoff.**
Create and display the new project name, workspace, target path and file list
before import; stop showing the old bound task title (`install drill`) on the
import screen; offer "continue on desktop / CLI" when no shell is present;
make empty-state copy match what the product can do. Witnesses: new project
name in the top bar; continue entry without a shell; visible target path.

**W2-C3 (backend + frontend): non-DOCX handling.**
Either read Markdown/PDF/PPTX/XLSX into the review desk or refuse explicitly
at project creation; never draw a blank middle column for a non-DOCX version.
Witness: explicit gap notice or successful read for the supplied synthetic
Markdown benchmark.

### Wave 3 — Agent, review recovery and scientific credibility (P1)

**W3-C1 (backend + frontend): asynchronous conversation job.**
Replace the synchronous `reply_to_conversation` call in
`routes.py:1394-1479` with queued/running/succeeded/failed/cancelled state,
elapsed time, error class, cancel and retry; wire a production transport in
both `service_app` and hosted wiring (currently both return
`reply_deferred=true`); record provider timeouts and transport errors as a
failed turn; keep the composer's input and state across refresh.
Witnesses: slow provider shows running/elapsed/cancel; timeout becomes a
retryable failed turn; refresh restores state.

**W3-C2 (frontend): review desk recovery and accessibility.**
Scroll to the default selection (or default to none); keep the current item
when a filter still shows it; de-duplicate the delivery preview refusal and
add a back-to-review action; add a React error boundary; allow collapsible or
resizable columns on narrow screens. Witnesses: `scrollTop` points at the
first opinion after mount; filter keeps current item; render error shows the
boundary.

**W3-C3 (backend + frontend): executable scientific guardrails.**
Land assertion rules on `guidance/checks`'s question-plus-criterion shape but
with a real executor: statistical threshold and test premises, sample size,
randomisation, blinding, confounding, effect-size arithmetic (12 vs 10 is 20%,
not 50%), causal and extrapolation limits, confidence intervals and
uncertainty, "unknown" when evidence is missing. Every finding links to its
source anchor and extraction confidence. Give the conversation agent the
manuscript context and an "I do not know" policy; export the audit record
(manifest, model, parameters, prompt digest, approval id). Witnesses: the
supplied synthetic benchmark is flagged and linked to its paragraph; recall
and false-positive records on negative/missing/contradictory samples;
`p > 0.05` is not called proof of no effect.

### Wave 4 — resource efficiency without feature loss (P2)

**W4-C1 (backend): lazy imports in CLI and API.**
Defer heavy provider, analysis and report imports behind the commands that
need them. Expected: `--help` 0.49 to about 0.25 s; `task status` 1.75 to
about 0.8 s; `serve` to `/health` 2.2-2.7 to about 1.2-1.6 s. Witness:
`-X importtime` budget test and CLI smoke across all commands.

**W4-C2 (packaging, owner decision required): trim unused freeze extras.**
About 65 MB of the 222 MB frozen backend comes from provider SDKs and dev
tools no product file imports (botocore 22 MB, grpc 12 MB, cryptography 9.5 MB,
hf_xet 8 MB, tokenizers 7.5 MB, tiktoken 2.4 MB, fastavro 0.9 MB, mypy 0.9 MB,
google 0.7 MB, boto3 0.7 MB); `Protocol` only selects OpenAI, Anthropic and
OpenAI-compatible. Only proceed if the owner re-opens the 2026-11-17
release-graph decision. Expected: backend 222 to about 150 MB; installer
233.9 to about 170-180 MB. Witness: freeze size check plus feature smoke
(DOCX, PDF, XLSX, figure, report, provider).

**W4-C3 (frontend): code splitting.**
Split the login surface from the workbench so login JS drops from 478 KB raw
to about 200 KB raw / about 65 KB gzip. Witness: bundle size test and
Playwright login load; any route failing to load is a rollback trigger.

**W4-C4 (CI): batch slow test preparations.**
Batch subprocesses and share fixtures in the ten heaviest test files
(about 37% of suite cost); move the outsider walk and real-uvicorn hosted
isolation off the every-PR path or batch their subprocesses; avoid duplicating
the same tests in the scheduled `evaluation` job (about 28.5 min runner time).
Expected 1.5-2x CI wall clock, not 100x. Witness: re-measure shards with
`python .github/remeasure_shards.py <run-id>` and carry the figures into
`.github/CI.md`, `.github/workflows/python.yml` and
`docs/plans/LC-P1-13-evaluation-ci.md`; `test_ci_shard_coverage.py` stays green
and no assertion is lost.

**W4-C5 (product decision, deferred): Electron.**
Electron is the largest single artifact (249.8 MB exe, 233.9 MB installer).
WebView2 or Tauri would cut shell size and memory but rewrites 3,245 lines of
shell and 24 shell test files and changes the cross-platform story. Treat as a
separate product decision, not part of this program.

---

## 4. Execution order and economics

1. Wave 1 first: four independent cards, all measured, none changes product
   semantics; lands the four honest 100x dimensions before any functional
   rewrite.
2. Wave 2 next: closes the import loop that blocks real use of the desktop
   client, plus project ownership and non-DOCX honesty.
3. Wave 3 next: makes Agent replies and review recovery dependable, and adds
   executable scientific guardrails against the synthetic benchmark.
4. Wave 4 last: startup, packaging and CI economics; W4-C2 and W4-C5 require
   explicit owner approval before work begins.

**Batching.** Five cards per PR, one CI run, one squash merge; witness ledger
after every merge; re-measure shard costs whenever `src/` or `tests/` changes
and sync the three cost documents. No force-push to `main`, no PR without the
owner's approval.

---

## 5. Verification protocol

- Every card states its before measurement, its after measurement and the
  witness that fails if the property regresses.
- Performance claims are measured on the same machine and condition, with the
  command recorded; hosted measurements use anonymous GET only.
- Functional cards end with a synthetic end-to-end run using
  `LabCairn-synthetic-test.md` (a fictional document, never real material).
- No GUI driving or real desktop window interaction during verification;
  use headless Edge / Playwright and HTTP.
- After each merge: `python scripts/witness_ledger.py <before> <after>` must
  report `LOST -- none` unless a deletion is explicitly accounted for.

---

## 6. Addendum — findings from the 2026-12-27 AI-driven manual rounds

Two additional manual rounds driven by a desktop agent (4 rounds / 90 commands
and 8 rounds / 250 commands, `trae-cn/deepseek-v4.1-flash-1214`) were carried
out on 2026-12-27. They do not replace the functional audit; they add
requirements to Wave 2 and one UI item to Wave 3. Findings:

- **P0 still blocks the import loop, at a different step.** The import page is
  a three-step strip: 1 copy into the workspace (shown in red as not started),
  2 parse comments (service), 3 locate opinions (service). The first step
  fails; the text is "the application refused this import: no workspace was
  found, the file could not be imported." The 2026-12-26 "500 no reason" text
  did not reappear on 2026-12-27, but import always stopped at step 1. This
  supports W2-C1: the desktop import depends on a backend workspace/service
  that is unavailable in the hosted default; a local copy lands where the
  hosted service never reads.
- **The refusal is not actionable.** "No workspace found" gives no workspace
  path, no explanation of how to initialise or rebuild it, and no diagnostic
  id. W2-C1 and W2-C2 must show the workspace path, the remedy and a
  copyable diagnostic id instead of only refusing.
- **The file picker's path typing is unstable.** The agent tried typing a
  path in the native picker across several rounds and succeeded only by
  browsing; the supported input methods must be stated in the import screen's
  help and witnessed.
- **The new-project entry works and the header changed.** The new-project
  entry can be triggered with Alt+N, and the top bar no longer shows the old
  `install drill` title on a fresh visit (it previously did); P0 status must
  be re-verified after the fixes. The home lists six projects in two pages of
  three in the agent's viewport — the hosted workspace has ten — so the list
  has pagination, and the page count must stay coherent with the workspace's
  project count.
- **An unrelated clickable region on the home caused a refusal.** A click at
  the wrong place opened a chat/message dialog and triggered the
  duplicate-send guardrail; the guardrail is correct, but clickable regions
  outside the main flow must be visually and hierarchically separated from
  the primary action (W3-C2).
- **Occluded controls give no feedback.** The import-file button was covered
  by another window; a click landed on the covering window. The desktop shell
  should not silently swallow a click on an occluded control; this is a
  low-priority shell item, not part of the web workbench.
- **Test asset naming.** The desktop file is `LabCairn-synthetic-test.md`
  (with the `n`); earlier notes wrote `LabCair-synthetic-test.md`, which is a
  typo. Re-tests use the correct name.

Still uncovered after both rounds: parsing and batch generation after import,
review desk three-column synchronization, state switching, the blank area,
and return/reopen persistence. The next manual round uses the corrected file
name and the Wave 2 fixes.
