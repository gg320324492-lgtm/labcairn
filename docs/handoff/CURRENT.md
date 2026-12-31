# LabCairn — Current handoff


## 2026-12-31 (the handoff and roadmap through #409, the backup re-check, Card Z and the local and hosted cleanups are merged) — the handoff is current through #409

**Current `main` is `570825e5` (#409); tag `v0.2.0` points at `1cd3daef`; the hosted service is at `03da0c1d`.**

- **PR #404 (`837b7dc3`) brought the handoff and roadmap through #403.**
- **PR #405 (`e4f03b8a`) recorded the owner notes:** human runbook steps 4, 5 and 12 were marked complete by the owner with no advisor or participant evidence claimed; G3 offsite backup is no longer a pending item or goal and was not done.
- **PR #406 (`0bef3a34`) recorded the 2026-12-31 hosted backup read-only re-check** (`docs/acceptance/hosted-backup-recheck-2026-12-31.md`): the backup timer is enabled and active, the latest run succeeded at 2026-12-31 00:02:42 CST, the 2026-12-29 rsync no-space failure was followed by a successful rerun, the backup script hash is now `536f9f90...` with `KEEP=3` snapshots rather than 30 days, three daily snapshots dated 2026-12-29/30/31 are 1.8G each, the restore drill reported `ok` with 0 foreign-key rows and 89 tables on all three databases, no offsite copy exists, and the ECS storage readings are recorded.
- **PR #407 (`53c16be8`) fixed the import preview context race (Card Z):** the project name is set immediately to the file stem, an asynchronous context answer never overwrites a user-typed name, and stale responses are ignored; `ImportView.test.tsx` and `importHomeRefresh.test.tsx` await the context request deterministically, a regression test was added, and repeated runs passed 10/10 iterations.
- **PR #408 (`b3461a3f`) recorded the owner-approved local cleanup** (`docs/acceptance/local-cleanup-2026-12-31.md`) and updated the external-path ledger: 30 deleted paths were marked absent with the announcement `removed in the owner-approved 2026-12-31 cleanup` and notes were added to every naming block; freed 38.2 GB (caches 6.10 GiB, old tmp entries 18.95 GB, old dist builds 12.75 GB), keeping the materials library, pilot kits, secrets, backups, `free-1`, recent tmp and `packaged-ui-20261226`.
- **PR #409 (`570825e5`) recorded the owner-approved ECS cleanup** (`docs/acceptance/hosted-cleanup-2026-12-31.md`): 19 old releases, `/tmp/materials.tar.gz`, `/root/.cache` and the journal vacuum were removed, 12.44 GiB was freed, `/` moved from 31G/82% to 18G/48%, backups stayed unchanged at 5.5G/59%, and the service was active with `/health` 200 after cleanup.
- **The independent test window FREE-1's 18 findings are all fixed and retested;** no further findings remain besides the documented non-blocking 700px-expanded 2px left-list overflow.

## 2026-12-31 (the independent test sweep and fixes merged through #403) — the handoff is current through #403

**Current `main` is `e2dc11e9` (#403); tag `v0.2.0` points at `1cd3daef`; the hosted service is at `03da0c1d`.**

- **PR #398 (`51d28ad1`) landed Card Q.** Hosted `GET /session` requires the account session (structured `401` `session_missing`/`session_invalid`); hosted `/health` withholds `host`/`port`/`origins`/`task_id`; hosted public account-auth mutations are exempt from the service token while origin/fetch-metadata guards still run; local-first mode is unchanged; the web account client handles the gated `/session`.
- **PR #399 (`2db70d52`) recorded the hosted deployment of `51d28ad1`** (`docs/acceptance/hosted-deployment-51d28ad1-2026-12-30.md`) with the `/session` gate verified.
- **PR #400 (`ce52e600`) landed Card R.** DOCX title comes only from `word/document.xml` (comments excluded); PDF title is the first non-empty line of page 1; opinions are in manuscript reading order; unanchored assertions carry no paragraph, an empty excerpt and confidence `0.0` with the UI unplaced label; unlocatable opinions are counted in `opinions_skipped` with honest wording; preview pending/rejected counts stored decisions for the input version; the response table reports unadopted suggestions with a reason instead of none proposed.
- **PR #401 (`bd25f82c`) landed Card S.** Wholly unreadable DOCX (`docx_unreadable`, `docx_part_absent`, refused `word/document.xml`) classify `UNPARSEABLE`; import fails at ingest with a structured failed job (CLI exit 3); task create refuses `material_incomplete`; `sources inspect` reports unparseable with disclosure; duplicate-name preview/result show the actual saved name; CLI import without `--task` sets the workspace `current_task`; home cards derive pending/review/not_applied/applied/no_opinions/unreadable from `latest_round_applied` and `source_unreadable` (legacy readable rows with `docx_unreadable` included).
- **PR #402 (`03da0c1d`) landed Card T.** `/review/round` returns `applied_output_version_id`, `applied_dossier_artifact_id` and `applied_count`; `DeliveryCenterView` restores applied state/deliverables/quality on reload with no re-apply entry and refreshes the rail after apply; remembered sign-in keeps the typed full identifier in memory and never submits the masked destination; `POST /review/suggest` records the suggest stage and the rail excludes unlocatable opinions and settles locate; `GET`/`HEAD` `/favicon.ico` returns `204`; short narrow windows (`<=60rem`/`<=44rem`, fallback `960x704`) collapse the opinion list by default with a restore toggle. Known minor limit: at `700px` with the list expanded the left list has a `2px` internal overflow while page/desk stay `700/700`.
- **PR #403 (`e2dc11e9`) recorded the hosted deployment of `03da0c1d`** (`docs/acceptance/hosted-deployment-03da0c1d-2026-12-31.md`), carrying Cards R/S/T: `/srv/labcairn/current -> releases/03da0c1d`, rollback `51d28ad1` and `04de74ea` kept, `/session` `401` unauthenticated, `/health` sanitized, `/favicon.ico` `204`, and a signed-in read-only browser check at `1440x900` with `0` uncaught exceptions and no writes.
- **The independent test window's retest:** 18 findings were accepted and fixed across Q/R/S/T; retests passed Q+R `8/8`, S `5/5`, T `5/5` on `ce52e600`/`bd25f82c`/`03da0c1d`.
- Owner note, 2026-12-31: the owner marked human runbook steps 4, 5 and 12 complete and will conduct the human trial in the owner's own way. The repository carries no advisor or participant evidence for those steps and this handoff does not claim them; the machine-side records above remain as written.
- Owner note, 2026-12-31: G3 offsite backup is no longer a pending item or goal by the owner's decision; it was not done (no offsite endpoint or credentials were provided and no backup was performed), and this handoff does not claim one.

## 2026-12-30 (the fifth-opinion retry at 16384 tokens is merged through #396) — the handoff is current through #396

**Current `main` is `dc457998` (#396); tag `v0.2.0` points at `1cd3daef`; the hosted service is at `04de74ea`.**

- **PR #395 (`22957a9a`) brought the handoff and roadmap through #394.**
- **PR #396 (`dc457998`) recorded the owner's 16384-token choice and the retry of `fb-7addc6364f24c17a`** (record `docs/acceptance/LC-P4-PILOT-fifth-opinion-retry-2026-12-30.md`): the workspace `providers.json` raised `max_output_tokens` from 6089 to 16384 (sha `5029a45a` -> `87806b7b`), `doctor --json` exited 0 reading 16384 with capabilities unverified, the fresh approval `01a2c57f-c288-7d47-ae23-f34aa8b93b23` was consumed, and retry run `01a2c57f-de13-7c79-9fa3-4e3490745cca` ran in `mode real` with `max_requests 1`: one real request answered on its first attempt in 49.297 s with 6,671 measured tokens, the four other opinions were `unauthorised`/skipped without a request, with 0 failures/refusals and 1 suggestion recorded. The stored suggestion for `fb-7addc6364f24c17a` now has author `model:MiniMax-M3.1-Flash`, replacing the substitute; all five opinions now carry `model:MiniMax-M3.1-Flash`. Open limits: human steps 4, 5 and 12 wait on the owner/advisor/participants; the capability probe remains unverified.

## 2026-12-30 (the P4 real-model authorisation renewal and annotated-workspace step 3 are merged through #394) — the handoff is current through #394

**Current `main` is `aa8e4490` (#394); tag `v0.2.0` points at `1cd3daef`; the hosted service is at `04de74ea`.**

- **PR #394 (`aa8e4490`) renewed the P4 real-model authorisation and recorded runbook step 3 on the annotated trial workspace** (record `docs/acceptance/LC-P4-PILOT-model-authorisation-renewal-2026-12-30.md`): the owner's 2026-12-30 decision renews the authorisation for 2026-12-30 to 2027-01-29 on the local Magpie gateway (`MiniMax-M3.1-Flash`, `openai_compatible`, `http://127.0.0.1:3425/v1`), with the dated pointer on the old signed record, the annotated workspace `providers.json`, the `doctor --json` exit-0 reading and the `doctor --probe` reading (no request sent; capabilities unverified), and the refreshed external-path ledger. The step 3 run `01a2c53d-73b6-77b3-b542-57cab9a8defd` ran in `mode real`: 6 requests (5 real + 1 substitute), 18,422 tokens estimated, 144.25408 s, 5 suggestions recorded — 4 real `MiniMax-M3.1-Flash` answers with approvals consumed, and 1 labelled `substitute-model` fallback for `fb-7addc6364f24c17a` after `provider_output_truncated` at 6,558 measured tokens against the 6,089 ceiling; zero skipped/unauthorised/refused, `stopped_reason: None`. The record also carries the open limits: human steps 4, 5 and 12 still wait on the owner, and the fifth opinion's real suggestion waits on a fresh owner decision (`max_output_tokens` / approval).

## 2026-12-30 (the W4-C2 frozen-backend trim, the 768px and home-refresh fixes, the trial kit and its annotated copy, the 04de74ea hosted deployment, the size-registry preflight witness and the two flaky-witness fixes are merged through #392) — the handoff is current through #392

**Current `main` is `18e0a2f9` (#392); tag `v0.2.0` points at `1cd3daef`; the hosted service is at `04de74ea`.**

- **PR #384 (`7ae427b1`) refreshed the home cards after a successful UI import.** `SkillsProvider` takes an optional `cycle` prop included in its papers/workspaces read dependencies, `Workbench` passes `cycle={readCycle}` to both provider branches and `onChanged={readAgain}` to `ImportView`, and `ImportView` fires `onChanged` after a successful import POST. The witness `web/src/app/importHomeRefresh.test.tsx` starts from an empty home, performs a UI import, asserts the cards and workspaces are re-read after the 201 response, then returns to the home through the top bar and asserts the new card renders without a reload; it was verified red when `onChanged` was temporarily removed.
- **PR #385 (`190959e1`) fitted the review desk's three columns inside a 768px viewport.** The narrow `@media (max-width: 70rem)` rule in `web/src/styles/views/review-desk.css` uses `minmax(0, 1fr) minmax(0, 1.5fr) minmax(0, 1.25fr)` instead of fixed minimum tracks that overflowed 768px; the desktop rule is unchanged. The witness `web/src/app/reviewDeskStyles.test.ts` parses the narrow rule, resolves the token values and asserts the minimum track sum plus gaps and padding is at most 768px and 700px, with a control that substitutes the old minimums and exceeds 768px.
- **PR #386 (`04de74ea`) recorded the local write-path walk on `190959e1`** (record `docs/acceptance/local-write-path-walk-2026-12-30.md`): the final walk passes 32 steps and 145 checks with zero failures on a local loopback service and headless Edge at 1440 x 900 and 768 x 1024, covering the new project card after a UI import without reload, the 768px review desk with `scrollWidth == clientWidth == 768`, card-click task binding, the task switcher, verdict persistence, preview, apply, six quality checks, four byte-exact exports, narrow-column collapse and restore, and the desktop geometry. The walk used a synthetic DOCX, a synthetic local account and a fresh browser profile; no hosted store, real material, credential value, external network, provider model call or spend was used, and the record names no external path.
- **PRs #387 (`d6a94bb6`) and #389 (`a6ff7eab`) recorded two trial-kit preparations** (records `docs/acceptance/LC-P4-PILOT-trial-kit-prep-2026-12-30.md` and `docs/acceptance/LC-P4-PILOT-trial-kit-annotated-2026-12-30.md`): the unannotated `pilot-paper-002` workspace on `190959e1` passed the signed registration gate and re-measured counts but carries 0 Word comments and 0 opinions; the annotated `pilot-paper-002-annotated-20261208` workspace on `04de74ea` passed the signed registration gate and re-measured counts including 5 comments, and its read-only probes returned `opinion_count 5`. Both are local preparation evidence only with no real-model request, and both refreshed the external-path ledger for the external paths their records name. Both records flag the signed model authorisation window (2026-11-24 to 2026-12-24) as expired and wait for the owner to renew or re-sign it and confirm the trial workspace's `providers.json`, credential and budget before runbook step 3; the unannotated copy also waits on a decision about its zero-opinion shape, and the advisor's confirmation signature on the feedback form remains absent.
- **PR #388 (`ca816827`) recorded the hosted deployment of `04de74ea`** (record `docs/acceptance/hosted-deployment-04de74ea-2026-12-30.md`): `04de74ea` is the live release, the service is active, HTTPS `/health` answers 200, the startup log names `/srv/labcairn/releases/04de74ea/web/dist`, a controlled restart shut down and started without a traceback, the previous `bcdd9f60` release remains on disk for rollback, the deployed `web/dist` is byte-for-byte the local build, and a read-only browser re-check at 768 x 1024 showed no page horizontal overflow on the home or review desk.
- **PR #390 (`e10fc4f9`) completed the W4-C2 frozen-backend trim** (record `docs/acceptance/w4-c2-frozen-backend-trim-2026-12-30.md`): `pydantic-ai-slim[anthropic,openai]>=1,<2` replaced the full extra list; `uv.lock` fell from 173 to 85 packages (-88, 0 added; 69 closure rows, 68 per platform); the frozen tree fell from 226,801,997 B / 2,925 files to 156,408,805 B / 740 files (-31.0%), `labcairn.exe` from 44,909,996 B to 29,718,484 B (-33.8%), and the unsigned NSIS installer from the 233,910,107 B historical baseline to 194,146,634 B (-17.0%, above the proposal's rough 170-180 MB estimate); NOTICE and the release workflow's licence checks were re-measured against the trimmed closure; the frozen smoke passed synthetic DOCX/PDF/XLSX/CSV ingestion, a grouped SVG figure, a four-form report, provider configuration parsing and the no-approval refusal with no real credential and no external call; `tests/size_binary_registry.json` updated the `uv.lock` allowance from 305,436 to 165,997 bytes. The record carries the pre-existing CLI `analysis.run` approval-request gap and the missing-`base_url`/unknown-protocol raw `ValueError` tracebacks as limits, not fixes; `tiktoken` stays while `openai` is declared.
- **PR #391 (`e6f17097`) added the size-registry witness to the local preflight** (`scripts/preflight.py`): `tests/test_tree_carries_no_oversized_or_undeclared_binaries.py` joins `PYTHON_WITNESSES` and the docstring names the size and binary registry witness, after CI caught the `uv.lock` allowance drift on #390 that local preflight had missed; the preflight now carries both the external-path and size-registry witnesses.
- **PR #392 (`18e0a2f9`) fixed the two CI flaky witnesses.** PR #389's `web-quality` saw `web/src/app/workbench.test.tsx > the frame > draws the one screen the address names, and no other` fail at line 92 because `findByRole` returned the pending review section that was replaced when the round landed, detaching the node before `toBeInTheDocument`; it passed on rerun. PR #391's `python-quality (ubuntu-latest, shard 1)` saw `tests/test_purge_confirmation.py::test_the_body_is_never_read` fail with `KeyError: 'body_read'` because `ThreadingHTTPServer` daemon handler threads were not joined by `stop()` and `requests[-1]` misattributed concurrent completions; it passed on rerun. Card K's fixes, merged as PR #392 (`18e0a2f9`), re-query inside `waitFor` for the screen assertions, make the scripted host non-daemon and record `body_read` on its own request; no product source changed, full preflight passed and the mutation witnesses remain red under breakage.

## 2026-12-30 (the hosted deployment record, the preflight external-path witness and the authenticated browser re-walk are merged through #382) — the handoff is current through #382

**Current `main` is `dfff2f1a` (#382); tag `v0.2.0` points at `1cd3daef`; the hosted service remains at `bcdd9f60`.**

- **PR #380 (`4d753e48`) brought the handoff and roadmap through #379 and recorded the hosted deployment at `bcdd9f60`** (record `docs/acceptance/hosted-deployment-bcdd9f60-import-recheck-2026-12-29.md`): the release was built from `git archive bcdd9f60`, reused the previous release's `.venv` and `web/dist` with the virtualenv paths repointed, and switched `/srv/labcairn/current` to `releases/bcdd9f60` while keeping `releases/9935caa5` as the rollback target; the old release's shutdown reproduced the #379 `NameError`, a controlled restart of the new release shut down cleanly, and a live API re-check with the fictional synthetic Markdown file created its own task and clean title, left the pilot task's 197 bindings and display title unchanged, and returned identical ids on a repeated import. The PR refreshed `docs/ci/external-paths.json` for the two external temp paths named by that record and added the 2026-12-29 CURRENT/ROADMAP entries below.
- **PR #381 (`f1e59c23`) added the external-path witness to the local preflight** (`scripts/preflight.py`): CI on #380 failed the external-path witnesses because the new deployment record named two external temp paths the ledger did not yet hold. The ledger gained those entries and their sites, with the two new paths judged `historical`/`absent`/`by-choice` because the record reports them rather than offering them. Local preflight had missed the failure because `PYTHON_WITNESSES` omitted `tests/test_external_path_references.py`; that test is now in the tuple and the module docstring names external-path ledger coverage and presence witnesses.
- **PR #382 (`dfff2f1a`) recorded the read-only authenticated browser re-walk on hosted `bcdd9f60`** (record `docs/acceptance/ui-authenticated-rewalk-bcdd9f60-2026-12-29.md`, observations 2026-12-29 21:36–21:54 CST): a fresh headless Edge session over CDP at `1440 x 900` signed in through the page's own form, and the only non-GET request in the walk was the sign-in `POST /accounts/signin`. After sign-in there were zero `401` responses and no sample-data banner; the home drew 11 project cards; the synthetic card and task carried the clean 15-character title (SHA-256 `472a20a4...`) with `title_source`/`display_title_source` `content_first_paragraph` and no `#` prefix, while the existing pilot task's display title hash `adf5cea14e74...` and 197 bound sources were unchanged. The import screen, read-only, showed the succeeded job with all 8 steps succeeded, zero comments and zero opinions, and its open-review action entered the synthetic round (3 columns, 4 paragraphs, empty-opinion state, 4 disabled verdict controls). The pilot review desk drew 25 opinions, 95 paragraphs and 1 table in three columns 298/789/353 px wide; selecting an opinion and scrolling the manuscript synchronized the active row, paragraph mark, decision pane and scroll position in both directions. Column hide/restore and home/import/review/manuscripts/reopen screen switches held, no horizontal overflow or blank main panel was observed, and reload and reopen kept the pilot round through the page's browser-local remembered-round entry. The record names its limits: no browser upload or new import, no batch generation/model suggestions/verdicts/apply/export, no card-click task binding or task switching (hosted `/health.task_id` is empty, so a card click would send `POST /task/select`; the pilot round was addressed through that browser-local entry), no packaged Electron shell and no other viewports. Within that read-only scope it supersedes the 2026-12-29 deployment record's "no authenticated browser walk" limit; load, rollback and backup-restore drills remain unverified.

## 2026-12-29 (the pilot-feedback rounds, the Wave 1-4 improvement cards, per-import task ownership, and the hosted deployment at bcdd9f60) — the handoff is current through #379

**Current `main` is `bcdd9f60` (#379); tag `v0.2.0` points at `1cd3daef`.**

- **PR #364 (`704fadfc`) brought this handoff and `docs/ROADMAP.md` through #363 and the `b8076ba9` deployment**, adding the 2026-12-25 entry below.
- **PR #365 (`28fa02b7`) closed the five edge items left open on 2026-12-24 with local measurements** (record `docs/acceptance/edge-items-closeout-2026-12-25.md`): the journal was readable over read-only SSH and logged no per-connection line, a new event arrived on an already-open stream as its own frame, the packaged Electron shell built and loaded its local service page, the native picker bound a synthetic file, and the six deliverable artifacts matched their receipt hashes and bytes. The record states its limits: the installer was not run, the packaged sign-in flow was not walked, and the measurements are local and synthetic.
- **PRs #366–#369 (`3625a7e3`, `fcb187e4`, `4b41aae1`, `f1fe749e`) landed four rounds of pilot-trial feedback** (record `docs/acceptance/trial-feedback-fixes-2026-12-25.md`): a way home from the revision screens, a review desk whose manuscript column grows with the window at a 760px measure, restraint on panel and type structure, the top bar above the work area's layers, project and task titles derived from the manuscript's first paragraph with fallbacks, explicit error-and-retry states for failed review reads, remembered round selection across refresh, human-readable records with raw fields under details, continuous block numbering with table and caption rendering, and the home scroller at the window edge. The first round's record names the witnesses and the synthetic browser measurements.
- **PRs #370 (`1eb59378`) and #372 (`b3a40fbb`) re-measured shard costs** after the #369 and #371 merges, and **PR #371 (`ef31f925`) removed the multi-source learning page and its dedicated surfaces** — five front-end views, their routes, contracts and application functions — while keeping the home workbench, review desk, role loop, evidence ledger, CLI guidance and the migration chain.
- **PR #373 (`478de6fb`) fixed the round-5 desktop client issues**: task display titles derive from the newest bound manuscript version and appear in the switcher, top bar and project list; native selects are readable in both themes; the desktop shell can load a configured hosted origin and the shipped template defaults to the hosted deployment; the workspace store upgrades before serve opens it, unupgradable stores refuse with a readable reason, unhandled failures answer `500` with a reason, and the shell and web UI surface that refusal.
- **PR #374 (`b372766c`) recorded two read-only audits and the unified improvement plan** (`docs/audit/desktop-import-trust-2026-12-27.md`, `docs/audit/performance-limits-2026-12-27.md`, `docs/audit/unified-improvement-plan-2026-12-27.md`) and added `.gitleaks.toml`; the plan's Wave 1–4 cards followed. **PR #375 (`5105eaf2`) landed the Wave 1 P0 performance fixes**: GET/HEAD reads use the read-only engine and write transactions end before external waits, workbench reads run per read cycle and refresh on explicit actions and new events, a bounded LRU caches hash-verified parsed documents and rendered manuscripts, and static assets are gzip-compressed with immutable asset caching and no-cache HTML, with the hosted nginx policy recorded in `docs/plans/hosted-nginx-wave1-cache-2026-12-27.md`.
- **PR #376 (`8e5b3bf1`) completed the Wave 2–4 import, agent, science and performance cards**: the per-import state machine and project ownership path, asynchronous conversation jobs with cancel and retry, review recovery and an error boundary, executable scientific assertions linked to source anchors with an audit export, lazy CLI/API imports, and bundle splitting; the frozen-backend trim remained a proposal (`docs/audit/w4-c2-freeze-trim-proposal-2026-12-28.md`), and `ApplicationContext` stayed out of the app's runtime imports. **PR #377 (`fa957966`) added the standing local preflight script** `scripts/preflight.py` and recorded its use in `CLAUDE.md`.
- **PR #378 (`9935caa5`) gave each import its own task and stripped Markdown title markers**: an import now creates or resumes its own task rather than binding new sources to the caller's selected task, accepts an explicit `task_id`, and derives clean project and task titles by removing heading and list markers, with witnesses for ownership isolation, retry idempotence and clean titles. **PR #379 (`bcdd9f60`) kept `HostedStores` out of the lifespan's runtime cast**, fixing the shutdown `NameError` in `src/labcairn/api/app.py` with a witness in `tests/test_api.py`.
- **The hosted service was deployed at `bcdd9f60` and the #378 import path was re-checked live** (record `docs/acceptance/hosted-deployment-bcdd9f60-import-recheck-2026-12-29.md`, observations 19:20–19:27 CST). Before the switch `/srv/labcairn/current` pointed at `releases/9935caa5`, the service was `active` and HTTPS `/health` answered `200`. The new release was built from `git archive bcdd9f60` (SHA-256 `f9bac9a56911f8d6c87952a83fb1addbf1261a2b98d7feb0bb277ebfe934db91`), reusing `9935caa5`'s `.venv` and `web/dist` with the virtualenv paths repointed, and `/srv/labcairn/current` was switched to `releases/bcdd9f60` while `9935caa5` remains as the rollback target; `/srv/labcairn/hosted` and `/srv/labcairn/secrets` were not edited. After the switch the service was `active`, loopback and HTTPS `/health` answered `200`, and the startup log named `releases/bcdd9f60/web/dist`. The old release's shutdown on `9935caa5` reproduced the #379 `NameError` at 19:20:48 CST, while a controlled restart of `bcdd9f60` at 19:21:03 CST shut down cleanly and the journal after that point carried no traceback, `NameError`, `ERROR` or `CRITICAL` line. A live API re-check with the fictional synthetic Markdown file created its own task and project with the clean title, left the existing pilot task's 197 bindings and display title unchanged, and a repeated import returned the same `import_id`, `project_id`, `version_id`, `task_id` and `source_id` with no new counts. The record states what was not verified: no authenticated browser walk on `bcdd9f60`, no load, concurrency, rollback or backup-restore drill, and no real material, model call or spend. The synthetic project, task, source and version remain in the hosted store; no existing data was edited or deleted.

## 2026-12-25 (the P3c partial record points at the early closeout, the history-exposure census reads annotated tag objects, and the hosted service is deployed at b8076ba9) — the handoff is current through #363 and v0.2.0

**Current `main` is `b8076ba9` (#363); tag `v0.2.0` points at `1cd3daef`.**

- **P3c was closed early and version v0.2.0 was released** (PR #362 ->
  `c111a716`; the 2026-12-24 entry below carries the full reading): the owner
  stopped the seven-day probe at `2026-12-24T08:26:35Z` after **3294 of 10080
  ticks (32.7%)**, with **3293/3294 successful ticks (99.970%)**, p50
  **26.231 ms** and p95 **40.339 ms**; no seven-day availability is claimed.
  The closeout record is `docs/acceptance/uptime-window-closeout-2026-12-24.md`
  and the release record is `docs/releases/v0.2.0.json` (measured at
  `1cd3daef`, with an explicit `null` installer digest and its reason).
- **PR #363 (`b8076ba9`) added two follow-ups.** The P3c partial observation
  record `docs/acceptance/uptime-window-2026-12-29.md` gained a dated pointer
  to the early closeout, so a reader does not look for a 2026-12-29 closing
  that will not happen. `tests/test_history_exposure.py` now records
  annotated tag objects in the history-exposure census: the annotated tag
  `v0.2.0` put a tag object into the published refs, `rev-list` named it, and
  the census's kind list (blob, commit and tree only) had no place for it, so
  the derivation check failed; tag objects now carry their message and
  `tagger` line on the message and identity surfaces.
- **The hosted service is deployed at `b8076ba9`.** On the ECS instance
  `/srv/labcairn/current` points to `releases/b8076ba9`, and `GET /health`
  answered `200`.

## 2026-12-24 (P3c was closed early by the owner's decision, the hosted service was declared version v0.2.0, and tag v0.2.0 was cut at 1cd3daef) — the handoff is current through #361 and v0.2.0

**Current `main` is `1cd3daef` (#361); tag `v0.2.0` points at `1cd3daef`.**

- **P3c's uptime window was closed early** (2026-12-24, record
  `docs/acceptance/uptime-window-closeout-2026-12-24.md`; predecessor
  `docs/acceptance/uptime-window-2026-12-29.md`): the owner chose to stop the
  seven-day probe at `2026-12-24T08:26:35Z` so the hosted service could be
  declared a formal version for personal use. The unit stopped cleanly
  (`Result=success`, `ExecMainStatus=0`) after **3294 of 10080 scheduled ticks
  (32.7%)**; it never wrote a summary on exit, so the summary was computed
  from the complete JSONL log with the probe's own `summarize` function and
  written to `/srv/labcairn/uptime/uptime-2026-12-22.summary.json`.
  **Log-derived readings over the observed span:** 3293/3294 successful ticks
  (**99.970%**), p50 **26.231 ms**, p95 **40.339 ms**, one failed tick (a 502
  at `2026-12-22T04:53:26Z` inside the P3b restart drill's 66.28 s outage).
  No seven-day availability is claimed; the 6786 unobserved ticks are not
  extrapolated. `docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
  gained a 2026-12-24 dated pointer recording the outcomes of all three
  propositions (1 and 2 not accepted; 3 measured with early window closeout).
- **Version v0.2.0 was released** (owner decision via dialog on 2026-12-24):
  `docs/releases/v0.2.0.json` carries the seven elements measured at `1cd3daef`
  with an explicit `null` installer digest and its reason (no installer built
  for this release; the hosted service is the artifact). `docs/RELEASE-NOTES.md`
  and `CHANGELOG.md` mark the release status while preserving the earlier
  dated text under supersession markers. The known limits are stated in the
  record: P1 and P2 not accepted, same-host-only backup, packaged Electron
  shell and end-to-end native import not verified, and P4-G4's real-trial gate
  still open.
- **Four squashed-away commit ids were declared absent**
  (`tests/test_record_citations.py`): `2f549331`, `5ca0c861`, `86694c37` and
  `9d515cd0` were named in acceptance records and handoff entries but became
  unreachable after squash merges and branch deletion. They remain in the
  object store; the declaration records why a reader of the published tree
  cannot resolve them, matching the December squash-batch precedents.

## 2026-12-24 (N1 was re-checked on the live release and the P1 blind trial closed negative, the P3c uptime window was read mid-window, the P2 v2 rerun settled negative, the G3 offsite endpoint is still missing, and the dedicated backup partition was measured on the ECS) — the handoff is current through #360

**Current `main` is `57c83a19` (#360).**

- **The event stream was re-checked on the deployed release: N1's witness holds**
  (2026-12-24 00:16–00:38 CST, PR #357 -> `02d759d5`; record
  `docs/acceptance/event-stream-live-recheck-2026-12-23.md`): signed in against
  `https://labcairn.mnb-lab.cn` on release `e2426184`, the followed stream
  `GET /events/stream?after_seq=0&follow=true` answered `200 text/event-stream`
  and delivered **21 frames carrying 10,232 events** over a **12.0 s** window
  (4,241,290 bytes; first frame at 624 ms; cursor `500, 1000, … 10232`), 18
  concurrent read-only peer requests all answered `200`, and the journal
  carried zero `database is locked` lines since the restart. The events tab
  read the live branch at `#10232`. The record lists what it did **not**
  verify: a stream that receives a fresh event while open, two simultaneous
  readers, a mid-frame disconnect, and a limit above the default.
- **The P1 blind-rating trial closed: proposition 1 is not accepted**
  (PR #357 -> `02d759d5`; records
  `docs/acceptance/p1-blind-ratings-2026-12-24.md` and
  `docs/acceptance/p1-blind-ratings-closeout-2026-12-24.md`): the three rater
  cards returned all five sheets of kit `p1-kit-2026-12-22` on 2026-12-24, all
  validated (digest changed, no arm key, every rating present, domain check),
  and the degraded-arm witness held. Paired sign tests on the four ordinal
  dimensions came back **2-0 toward product** but are not significant at
  `MIN_PAIRS=10`, so criterion 1 fails; criteria 2 (coverage floor, zero new
  defects) and 3 hold. This is a negative result reported with its numbers,
  not a voided trial.
- **The shard costs were re-anchored to PR #356's squash commit**
  (PR #357 -> `02d759d5`): the per-file costs measured on the PR branch head
  are unchanged, but the anchor has to be a commit `main` grew out of, so the
  documented anchors now name `e2426184`; `.github/CI.md` and
  `.github/ci-shards.json` were updated.
- **The P3c uptime window was read mid-window; the window is still open**
  (PR #358 -> `e6e76f3e`; record `docs/acceptance/uptime-window-2026-12-29.md`):
  the window opened `2026-12-22T01:33:26Z` and ends `2026-12-29T01:33:26Z`
  (10,080 ticks at 60 s). At the read of `2026-12-23T17:14:26Z`, **2,382 of
  10,080 ticks** had been attempted and **2,381 succeeded** (99.958% of the
  observed span, not of the window); the single failed tick was a `502` at
  `2026-12-22T04:53:26Z` inside the P3b restart drill's 66.28 s outage.
  Deployments `70d1a47a -> 7f214d2d -> e2426184` each restarted
  `labcairn.service` with no failed tick recorded at either. **This is not the
  closing record** — the closing record is due after `2026-12-29T01:33:26Z`
  from the summary file and the complete log.
- **The P2 rule-reuse ablation v2 rerun settled negative**
  (2026-12-24, PR #359 -> `a29fcc38`; records
  `docs/acceptance/p2-rule-reuse-ablation-protocol-v2-2026-12-24.md` and
  `docs/acceptance/p2-rule-reuse-ablation-rerun-2026-12-24.md`): the existing
  56 cards were re-scored under the v2 protocol and all three witnesses hold
  (W2 settled `rule_application` = `yes`, matching its by-construction label),
  so the trial is **settled, not void**. **C1 and C4 fail, C2 and C3 hold**:
  all 28 pairs tied on the primary dimension, so C1 is not significant, and
  the with-rule arm applied the rule to **13 of 14** out-of-condition paired
  cases against a ceiling of 1. The proposition's reuse claim is not accepted
  for this trial.
- **The G3 offsite consultation was held; the endpoint is still not supplied**
  (PR #359 -> `a29fcc38`; record
  `docs/acceptance/hosted-deployment-g3-offsite-consultation-2026-12-24.md`):
  the owner supplied the tool (`rsync` over SSH) and dated full-drill
  production authorization for ECS `MNBS`, but the target endpoint, encryption
  specifics and retention values were not supplied. With no endpoint there is
  no target to configure, so the offsite leg of G3 remains blocked awaiting
  owner-supplied inputs; nothing was installed and no SSH session was opened.
- **A dedicated backup partition was created on the same ECS instance**
  (PR #360 -> `57c83a19`; record
  `docs/acceptance/hosted-backup-dedicated-partition-2026-12-24.md`): the
  disk's 10.0 GiB unallocated tail (`/dev/vda`) was made `/dev/vda4`, formatted
  ext4 (label `labcairn-backups`) and mounted at `/srv/labcairn/backups`;
  `labcairn.service`, `labcairn-backup.timer` and the uptime unit stayed
  active. The 13 GB of nine daily backups did not fit, so the six oldest
  (`2026-12-16` through `2026-12-21`) were removed and the three most recent
  plus all one-off backups were kept; `/` holds 21G used of 40G (55%) and the
  new mount 2.0G used of 9.8G (21%). **This is partition isolation on the same
  host and the same disk, not an offsite copy**; effective retention is
  capacity-bound at about five days rather than the script's 30-day rule, and
  the offsite leg of G3 remains blocked.

## 2026-12-23 (the P2 ablation run ended void, D1 was fixed and witnessed, the authenticated re-walk found N1/N2 and the SQLite lock-contention fix landed, and the shard costs were re-measured on PR #356's tree) — the handoff is current through #356

- **The P2 rule-reuse ablation ran and ended void**
  (2026-12-22 run and ratings, closeout 2026-12-23, PR #355 -> `7f214d2d`;
  record `docs/acceptance/p2-rule-reuse-ablation-run-2026-12-23.md`): the frozen
  protocol's run went through every pre-registered stage and voided at the
  witness check of section 6 — both raters labelled the planted W2 witness
  item `rule_application` = `no` where its by-construction label is `yes`, and
  under section 6 a witness settling opposite its label voids the trial. C1-C4
  were not assessed and no claim is made. The record states what was frozen
  (source store digest `1dc74a7e…`, revision `0035` -> `0047`), the two
  owner-approved deviations, the 68 role runs, the blind kit and the ratings.
- **The role loop's prompt now asks for a single JSON object, with a witness**
  (PR #355 -> `7f214d2d`): the guidance prompt listed the fields to answer with
  but never asked for JSON while the CLI decodes only a JSON object, so a live
  run through the Magpie gateway answered in Markdown/YAML and was refused
  `model_answer_empty`. The prompt now asks for one JSON object and states the
  guidance value rules; `tests/test_roles_run.py` carries the witness that fails
  under the old prompt (the amendment `9d515cd0` had changed the prompt with no
  test of its own).
- **D1 was fixed and witnessed: the hosted workbench sends the same-origin
  cookie** (PR #355 -> `7f214d2d`; record
  `docs/acceptance/hosted-workbench-reads-carry-session-2026-12-22.md`): the
  workbench client sent `credentials: 'omit'`, so revision-frame reads arrived
  without the `HttpOnly` session cookie and fell back to sample fixture data
  (the defect D1 of the 2026-12-22 walk). `web/src/api/client.ts` now sends
  same-origin credentials as the account client does, and
  `web/src/api/client.test.ts` carries a hosted-authentication witness that
  fails under the old setting.
- **The authenticated UI re-walk holds the D1 witness and records N1 and N2**
  (2026-12-23, PR #356 -> `e2426184`; record
  `docs/acceptance/ui-authenticated-rewalk-2026-12-23.md`, read against
  release `7f214d2d` on `labcairn.mnb-lab.cn`): signed in as the
  organization's owner and entering the `yangci` project, the revision frame
  rendered the organization's own round `proj-pilot-2 / ver-pilot2-yangci`
  (25 opinions, 130 manuscript paragraphs) with **zero `401` responses after
  sign-in**, no sample-data banner, and the desk's live-data note naming that
  round; every read of the §6 list answered `200` (`/tasks` 2, `/sources` 196
  bound sources, `/review/rounds` 106, the round's opinions 25 all pending,
  the manuscript 130 paragraphs with its `sha256`). The re-walk found two new
  observations: **N1** the events panel's stream answers `200
  text/event-stream` and delivers no events (the journal records
  `database is locked` at `routes.py:1166` in `frames`, 23 times on 12-23 and
  twice on 12-22, although `GET /events` answers the events), and **N2** one
  `GET /sources` answered `500` once (`database is locked` at
  `request_context.py:95` in `context` / `ensure_organization`).
- **The SQLite lock-contention fix landed: a hosted request ends its read
  transaction before its response** (PR #356 -> `e2426184`; record
  `docs/acceptance/sqlite-lock-event-stream-2026-12-23.md`): a hosted
  request's context opened the organization store, called
  `ensure_organization` and `current_task`, and yielded with that transaction
  still live; every transaction on the hosted engine begins `BEGIN IMMEDIATE`
  (ADR-0003 C3), so the request held SQLite's write lock until its response
  ended — for `GET /events/stream` the response ends at the client
  disconnect, so the stream's own poller waited on its own request's lock,
  hit the 10 s busy timeout, and left the `200` it had already sent followed
  by no frame; a concurrent `GET /sources` failed the same way. `src/labcairn/api/request_context.py`
  now ends the context's transaction before yielding; the two new tests in
  `tests/test_hosted_isolation.py` (202 lines, with the real-socket setup)
  witness it — one asserts the open stream's request context leaves no
  `BEGIN IMMEDIATE` on the store. **Nothing here was verified against the live
  service after the fix** — §6 of the record leaves that to a re-measurement
  after deployment.
- **The shard costs were re-measured after PR #356**
  (2026-12-23, PR #356 -> `e2426184`): `python .github/remeasure_shards.py
  51329094398` read per-file seconds from the python workflow of PR #356's
  branch head (run 51329094398, whose tree the squash merge reproduces) and
  wrote the costs with `measured_at = 876178f5416b844fd95cf36e7a4c41758d12bbd7`.
  Over the five offline classes the totals read 1790.1 s (about 29.8 min) on
  ubuntu-latest and 3869.0 s (about 64.5 min) on windows-latest; the movement
  against the previous round is +0.2% Ubuntu and -9.1% Windows, below the
  drift check's threshold, and the tree accounts for about 0% of either. The
  current pull-request wall clock is set by the slowest shard: about 483.7 s
  on Windows (8.1 min) and 223.8 s on Ubuntu, over eight shards per platform.
  The same figures are carried into `.github/CI.md`, the workflow's narration
  and evaluation comment, and the cost lines of the instrument records
  (`load-restart-drill-instruments-2026-12-22.md`,
  `tenant-probe-instrument-2026-12-21.md`, `uptime-probe-instrument-2026-12-21.md`).
- **What the 2026-12-22 batch carried, for the record's completeness**
  (PR #354 -> `e11d61a2`, landed before this entry's window): the P1 blind
  rating kits and degraded-arm witness sheet were built outside the tree from
  the 2026-12-22 apply round (`p1-revision-trial-kits-2026-12-22.md`, no rating
  collected); the P2 ablation protocol was frozen before any run
  (`p2-rule-reuse-ablation-protocol-2026-12-22.md`); the P3a live
  cross-tenant probe ran against release `70d1a47a` — of 16 planned probes 14
  were exercised and all 14 were refused as designed, 0 crossed, 0
  unexpected, 2 not exercised (`tenant-probe-live-run-2026-12-22.md`); the P3b
  load and restart drill ran once — a 300-second two-organization read-only
  window with one `systemctl restart` mid-window, success rate 0.7636,
  p50/p95 67.253 ms / 253.833 ms over 3,098 samples, and one observation
  below the design expectation: the restart produced 66.28 s of unavailability
  because the restarted service refused to bind the port nine times
  (`Address already in use`), which the port TIME_WAIT fix in
  `src/labcairn/cli/commands.py` and its `tests/test_service_launch.py`
  witness answer (`load-restart-drill-2026-12-22.md`); the P3c uptime
  observation window opened on 2026-12-22 (`uptime-window-start-2026-12-22.md`,
  7 days, no availability figure claimed yet); the first authenticated UI
  walk found defect D1 (`ui-authenticated-walk-2026-12-22.md`); and the G6
  record gained its dated pointer — the organization's workspace holds all
  197 `materials/` files (1,701,826,478 bytes), and every `sources` row's
  recorded size and sha256 equals the file's
  (`hosted-deployment-g6-adopted-2026-12-17.md`).
- **Deployment.** The hosted service was deployed at `e2426184` after
  `7f214d2d`. This card did not read the server, so the journal reading the
  SQLite-lock record's §6 asks for (`journalctl -u labcairn --since <deploy
  time> | grep -c "database is locked"` should be `0`) is **not measured
  here**; the actual readings live on the ECS and belong to the record that
  carries them.


## 2026-12-22 (the P3b load-drill and store-integrity instruments landed, the shard costs were re-measured on PR #352's tree, and the P1 apply round re-ran on the hosted service) — the handoff is current through #353

- **The P3b load and restart drill instruments are in the tree**
  (2026-12-22, PR #352 -> `f3792e65`): `scripts/probes/load_drill.py` is a
  read-only concurrent GET driver over `/health` and both organizations'
  own `/accounts/me`, `/projects` and `/review/rounds` sessions; it appends
  per-request JSONL records, writes a summary with success rate, error
  breakdown, p50/p95 latency and contiguous failure intervals, and exits
  non-zero when every request failed. `scripts/probes/store_integrity.py`
  snapshots `PRAGMA integrity_check` and per-table row counts read-only
  (single file or hosted root) and compares two snapshots, reporting changed
  table counts and a non-ok integrity result with a non-zero exit. Their
  witnesses in `tests/test_load_drill.py` and `tests/test_store_integrity.py`
  are mutation-checked, and both files are registered in the CI shards and
  the evaluation manifest. `docs/acceptance/load-restart-drill-instruments-2026-12-22.md`
  records the instruments without stating any drill result: neither has been
  run against the deployed service, and no service restart, backup restore
  or load window was performed for the card. The same PR carried the handoff
  through PR #351.
- **The shard costs were re-measured after PR #352** (2026-12-22, PR #353
  -> `70d1a47a`): `python .github/remeasure_shards.py 50864705383
  --measured-at f3792e65` read per-file seconds from the python workflow of
  PR #352's branch head (whose tree the squash merge reproduces), wrote the
  costs and rebuilt both partitions in `.github/ci-shards.json`. The two new
  witness files are measured now: `test_load_drill.py` 2.64 s on Ubuntu and
  8.0 s on Windows, `test_store_integrity.py` 0.43 s and 1.28 s. The table in
  `docs/plans/LC-P1-13-evaluation-ci.md` reads 1785.8 s (about 29.8 min) on
  ubuntu-latest and 4257.0 s (about 71.0 min) on windows-latest; the movement
  against the previous round is +2.2% Ubuntu and +4.1% Windows, below the
  drift check's threshold, and the tree accounts for about 0% of either.
  The same figures are carried into `.github/CI.md`, the workflow's narration
  and evaluation comment, and the cost lines of the three instrument records
  (`load-restart-drill-instruments-2026-12-22.md`,
  `tenant-probe-instrument-2026-12-21.md`, `uptime-probe-instrument-2026-12-21.md`).
- **The P1 revision trial's apply round re-ran on the hosted service**
  (2026-12-22, against release `70d1a47a`; the kit-preparation record is
  `docs/acceptance/p1-revision-trial-kits-2026-12-22.md` §1): the round closed
  at output version `pv-01a29b52-b725-7e` from `ver-batch11-p1-d03`, and its
  binding dossier artifact `01a29b52-b740-7adc-924c-5f39e8c9ebb4` (file sha256
  `bdf3c9ec2a5dd82dc9c71f802b1f6847a9ae3d651831edfd42d05f6a54ba8b7a`)
  records: `fb-35231271fa4a4bfa` accepted and applied (response state
  `addressed`, edit action `ea-2a11578df66741c9`, suggestion on paragraph 16);
  `fb-01002413bb1ea678` accepted and handed over with reason
  `paragraph_holds_no_plain_run` (paragraph 121); `fb-f7d83a7b4622a89d`
  unresolved with `uncertain_location` (anchor status `position`, paragraph
  115). The manifest's `opinion_coverage` check reports `passed` false with
  one fact — `fb-abef8e73af5145bf`, one of the four frozen opinions, carries
  no suggestion, no reviewer decision and no unresolved task — so the round's
  quality report does not pass (its `passed` property requires every check).


## 2026-12-22 (the hosted deployment walked through G6, the accounts design archived, the default policy's capabilities joined to the P1-P3 instruments, and the shard costs re-measured) — the handoff is current through #351

- **The same-host backup is accepted and the offsite copy is blocked at G3**
  (2026-12-17, PR #340 -> `c6937df0`): the owner clarified that the backup
  destination for the initial small trial is the same lightweight/ECS server
  — primary hosted root `/srv/labcairn/hosted` and daily local backups under
  `/srv/labcairn/backups/daily/<date>`, pruned after 30 days — and asked
  that its risk be recorded. `docs/acceptance/hosted-same-host-backup-decision-2026-12-17.md`
  states that this is same-host redundancy, not an offsite copy, and that
  G3's offsite leg remains deferred.
  `docs/acceptance/hosted-deployment-g3-offsite-2026-12-17.md` records the
  offsite half blocked: no target type, endpoint, bucket or path, credential
  path, encryption or retention policy, tool choice or dated production
  authorization was supplied; nothing was installed, no server was contacted
  and no input was inferred. The drill record and the stage 0-6 record gain
  dated pointers. No secret value appears in either record.
- **The hosted extraction seam read `capabilities` as a method** (2026-12-17,
  PR #341 -> `7a254a3e`): `_ExtractionTransport.capabilities()` in
  `src/labcairn/hosted/extraction.py` called the adapter's `capabilities` as
  a method, while `PydanticAiModelProvider` answers it as a property, so
  every real hosted claim extraction would have failed with `TypeError`;
  `tests/extraction_fixtures.py` answered it as a method too and hid the
  mismatch. The seam is a property now, the fixture matches the adapter, and
  a witness in `tests/test_hosted_extraction.py` goes red when the call
  shape is restored (mutation measured). The fix was deployed as release
  `7a254a3e`, where `extraction_backend_for` built and its capabilities read
  all four `ok`. Record:
  `docs/acceptance/hosted-extraction-capabilities-fix-2026-12-17.md`.
- **The pilot workspace was adopted into its hosted organization, and the
  walk found no source root in a hosted workspace** (2026-12-17, PR #342 ->
  `c7b3f883`): `docs/acceptance/hosted-deployment-g6-adopted-2026-12-17.md`
  records the adoption of `E:/labcairn-local/pilot-ws` (93 MB, revision
  `0035`) into `org_33b81fc37be7034a0d3478b3`, migrated by the adopt step to
  revision `0046` (2 tasks, 197 sources, 76,577 source_texts, 10
  paper_projects). With the data in place `list_sources` answered zero
  because `HostedStores.workspace` bound the workspace with no `source_dirs`
  and the organization's `materials/` directory fell inside the output root;
  `src/labcairn/hosted/stores.py` now binds that directory as a source root
  (created on demand), with a witness and a measured mutation. What remains
  unverified: the 197 material files themselves were not carried to the
  server — only the store was. **Update, 2026-12-22 — measured: they are on
  the server.** All 197 `materials/` files are present in the organization's
  workspace (1,701,826,478 bytes, copied 2026-12-17 15:49 +0800) and every
  `sources` row's `size_bytes` and `content_sha256` equals the file's; the G6
  record carries the same dated pointer. `docs/acceptance/hosted-deployment-g5-closed-2026-12-17.md`
  closes G5's configuration leg: DeepSeek official pay-as-you-go,
  `deepseek-chat`, key at `/srv/labcairn/secrets/deepseek.key` (mode `0640`),
  registry `/srv/labcairn/hosted/models.json`, and organization
  authorisation records for `model_suggestions` and `claim_extraction`; one
  minimal live request answered in 734 ms (11 prompt, 1 completion, 12 total
  tokens). No credential value appears in the record.
- **A hosted organization's policy was one file shared by every tenant**
  (2026-12-17, PR #343 -> `ed346264`):
  `src/labcairn/hosted/policy.py` resolved the policy as
  `workspace_root.parent.parent / ".labcairn" / "policy.json"`, one file for
  every organization, while its docstring says the policy lives inside the
  organization's directory. It is `workspace_root.parent / ".labcairn" /
  "policy.json"` now; `test_each_organization_has_its_own_policy_file` in
  `tests/test_hosted_isolation.py` goes red when the old path is restored
  (measured). Record:
  `docs/acceptance/hosted-policy-per-organization-2026-12-17.md`.
- **The provider's usage report reaches the suggestion loop, and the G5
  end-to-end run is recorded** (2026-12-17, PR #344 -> `16e00fd7`): the
  transport the CLI and the API route hand to the loop never implemented
  `UsageReportingTransport.last_usage`, so every real run recorded
  `token_origin: estimated` even though the probe said `usage_reporting:
  ok`. `PydanticAiModelProvider.last_usage()` now presents the capture's
  reading and `_ProviderTransport` hands it on, with three witnesses in
  `tests/test_provider_ceiling.py`. `docs/acceptance/hosted-deployment-g5-closed-2026-12-17.md`
  §7 records the real-model run and two findings: a driver-only
  `task_scope_mismatch` (a `TaskId` `NewType` passed as a plain string; fixed
  with `parse_task_id`) and the estimated-token defect above (fixed in the
  same change). The same PR adds
  `docs/acceptance/three-propositions-verification-plan-2026-12-17.md`: a
  plan only, turning three propositions into measurable checks and stating
  that a dated record with a pre-fixed criterion and a witness is what counts
  as verified.
- **Two revisions the squash rewrote away are declared absent** (2026-12-17,
  PR #345 -> `79e5219a`): the two revisions PR #344's squash made
  unreachable are declared in `tests/test_record_citations.py` so citations
  to them are read as historical rather than as fabricated.
- **The G5 re-run carries a measured token account** (2026-12-18, PR #346 ->
  `a58af229`): release `16e00fd7` was installed and the same in-process
  driver ran against the live store; §8 of
  `docs/acceptance/hosted-deployment-g5-closed-2026-12-17.md` records
  `token_origin: measured`, 433 tokens measured (and estimated 433),
  2 requests, 2 suggestions recorded, 4 opinions with 2 approvals minted,
  1 opinion skipped, `request_budget` stop, 3.8 s. Defect §7.2 is closed on
  the deployed service. The run is still in-process against the store, not
  an HTTP request through the signed-in UI, which §6 lists as open.
- **The accounts interface design is archived into `main`** (2026-12-18,
  PR #347 -> `9e959774`): the accounts screen is implemented and live, and
  its two design documents — `docs/design/accounts-ui-2026-12-10.md` and
  `docs/acceptance/accounts-ui-design-2026-12-10.md` — lived only on
  `claude/youthful-visvesvaraya-71666e` while two records on `main` cite
  them. The documents are taken into `main` as they stood, with three edits
  that keep them honest once the branch is dropped: the branch line names
  the archive date and reason, the revisions they cited are described rather
  than cited because no branch holds them, and two links to documents on
  another unpublished branch become plain names. The branch was deleted
  after the archive.
- **Fifteen revisions the branch cleanup left unreachable are declared**
  (2026-12-18, PR #348 -> `077e9a3f`): after the owner's 2026-12-18 decision
  to keep one long-lived branch, every local and remote branch was deleted
  once a full bundle of them was written outside the repository at
  `E:/labcairn-local/backups/all-branches-2026-12-18.bundle` (verified with
  `git bundle verify`). Fifteen revisions that records cite were reachable
  only from the deleted branches, and `tests/test_record_citations.py`
  declares them absent under a reason that names the decision, the date and
  the bundle; the external-path ledger gains the bundle path.
- **The default policy's output rules cover the output area's real keys**
  (2026-12-18, PR #349 -> `6a98990e`): the two output rules carried
  `pattern="output"`, but a resource key is relative to its root and the
  task output root is `output/<task-id>` on disk, so the apply round's key
  `revisions/<loop>/copy.bin` never matched and every write on a
  default-policy workspace was refused `default_deny`. Found on the hosted
  deployment when the P1 trial's apply round was refused; the local suite ran
  its fixtures under `allow_all`. The rules in `src/labcairn/cli/workspace.py`
  now carry `pattern="**"` scoped `root_ids={"workspace", "output"}`, kept to
  the right effect by the capability registry; two witnesses in
  `tests/test_security_policy.py` go red under their own mutations. Three
  pointer anchors the fix moved are re-anchored.
- **The P1 revision-quality trial protocol is frozen** (2026-12-18, PR #350
  -> `0c586e27`): `docs/acceptance/p1-revision-trial-protocol-2026-12-18.md`
  freezes, before any product output exists, the trial paper by identifier
  (`proj-batch11-p1` / `ver-batch11-p1-d03`), two arms, a five-dimension
  rubric with comment coverage as the pre-registered primary dimension, a
  three-part acceptance criterion (paired sign test favours the product arm,
  coverage at or above the baseline's, zero new defects), a degraded-arm
  witness, a per-opinion cost estimate that waits for the owner's spend
  approval, the order of events and four ways a trial is voided. The
  measurement runs only after the owner approves the protocol in a dialog.
- **The page-break seam defect is fixed and re-measured** (2026-12-18,
  PR #350 -> `0c586e27`): `docs/acceptance/p1-revision-trial-page-break-defect-2026-12-18.md`
  records the P1 trial's product arm on `materials/batch11-F033.docx`
  (package 4,443,105 bytes, `word/document.xml` 1,353,045 bytes). Word's
  `w:lastRenderedPageBreak` marker made `run_is_plain` reject the run
  carrying it, leaving paragraph 16 at 503 characters against the accepted
  view's 508. `src/labcairn/editing/drafts.py` now admits the marker and
  carries it through the rewrite; `element_spans` in
  `src/labcairn/editing/survey.py` computes a self-closing element's end from
  its own start tag so trailing `w:tab` and `w:br` children stay visible.
  Witnesses are in `tests/test_docx_edit_fidelity.py`; re-measured against
  the same pilot copy, paragraph 16 goes from 503 to 508 characters, the
  paragraphs whose seam text differs from the view fall from 19 to 4, and
  accepted runs rise from 3,920 to 3,935.
- **The default policy gains `artifact.write` and `source.read`** (PR #350 ->
  `0c586e27`): a revision is published under `artifact.write`, which
  `DEFAULT_POLICY_RULES` had no rule for, and `open_loop` spends
  `source.read`, which it also lacked; each now has a rule (publication
  scoped to the output root; `source.read` left unscoped and kept to source
  roots by the capability registry, which declares its `root_kinds`). Both
  have witnesses and measured mutations in `tests/test_security_policy.py`;
  the runbook gains the revision-round operator rules and the CLI witness is
  rewritten as the positive property.
- **Card P3c's uptime probe instrument and Card P3a's tenant probes are
  built, and Card P2's rule-reach question is answered** (PR #350 ->
  `0c586e27`, records dated 2026-12-21):
  `docs/acceptance/uptime-probe-instrument-2026-12-21.md` —
  `scripts/probes/uptime_probe.py` samples `GET /health` into JSONL and
  prints availability, p50/p95 latency and failure intervals; an all-failed
  run exits non-zero; no window has been run and no availability figure is
  stated. `docs/acceptance/tenant-probe-instrument-2026-12-21.md` —
  `scripts/probes/tenant_probe.py` and `scripts/probes/provision_tenant.py`
  carry the cross-tenant probes and second-org provisioning; the in-process
  witness refuses all 14 exercised probes as designed, a mutation reports 12
  crossings and exits non-zero; nothing has run against the live deployment
  and no crossing count is stated.
  `docs/acceptance/rule-reuse-ablation-mechanism-2026-12-21.md` — Card P2
  holds case (c): the role loop does send a rule's statement to a model's
  prompt when a request names a rule id, while the suggestion loop does not;
  the store was read read-only at 25 distinct rule ids (27 rows, 67 source
  rows covering all 25). The three-propositions plan gains dated pointers
  naming which of its 2026-12-17 claims measurement has overtaken.
- **A successful role run records the rule id it used** (2026-12-22, PR #350
  -> `0c586e27`): `docs/acceptance/role-run-rule-provenance-2026-12-22.md`
  records the gap — a rule statement reached the prompt but a successful run
  left no rule identity in the store — and the fix: a new
  `role_run_recorded` event carries `rule_id` (never the statement), the
  event vocabulary grows from 34 to 35, and revision `0047` rebuilds the
  `events` CHECK constraints. Witnesses and mutations are tabulated in the
  record; the two tests that pinned the old event count are re-measured.
- **The shard costs are re-measured after #350's merge** (2026-12-22, PR #351
  -> `383be6d1`): `python .github/remeasure_shards.py` was run against run
  50851140333, read the per-file seconds from the run that tested #350's
  branch head and rebuilt both platforms' partitions, measured at `0c586e27`.
  The three placeholder costs are measured now: `test_uptime_probe.py` at
  2.72 s / 5.37 s and `test_tenant_probe.py` at 7.96 s / 94.77 s (Ubuntu /
  Windows). The totals moved against the previous round, and the movement is
  not the tree's alone (median ratio 1.109 over 158 common files on Ubuntu,
  0.944 over 200 on Windows), which the plan carries beside the table. The
  figures are carried into `.github/CI.md` (1747.7 s, about 29.1 minutes),
  the workflow's narration and evaluation comment, the evaluation plan's cost
  table and wall clock, and the two acceptance records' placeholder-cost
  lines.

## 2026-12-16 (the staged plan, the live history read, the signing answer and the workspace carry) — the handoff is current through #338

The retired-download policy decision (PR #336 -> `00c416b9`) is a dated
pointer under the 2026-12-14 download entry below; it is not repeated here.

- **The hosted deployment plan is staged and not executed** (plan dated
  2026-12-15, PR #332 -> `667fd1ea`): the 2026-12-13 checklist is converted
  into `docs/plans/hosted-deployment-execution-plan-2026-12-15.md` (1,022
  lines, stages 0-13 from the safety and access check to rollback). Every
  stage names the owner gate that blocks it and the values the owner still
  supplies; as of 2026-12-15 none of the sixteen items listed in §19 has
  been supplied and the deployment is blocked at G0. One correction the
  code makes to the checklist is stated: `LABCAIRN_TLS_MODE` accepts only
  `proxy`, while the certificate source remains the reverse proxy's
  decision; the checklist gains a pointer to the plan. No server was
  contacted, no SSH session was opened, no secret was recorded. The pull
  request settled 26 successful checks and 1 skipped (read with `gh pr
  view` on 2026-12-16). What remains unverified: every stage is unexecuted,
  and the facts are a reading of the code as of 2026-12-15. The plan is
  `docs/plans/hosted-deployment-execution-plan-2026-12-15.md`.
- **The Skill version history reads the live route** (2026-12-16, PR #333
  -> `f327de2d`): the frontend's one-entry fallback in `VersionHistory`
  (`web/src/skills/SkillSheet.tsx`) is removed; the section draws only what
  `GET /skills/{skill_id}/versions` answers — the heading alone while
  loading and the service's own refusal on failure — and
  `detail.history.currentOnly` is removed from `web/src/app/strings.ts`.
  The `SkillVersionListed` alias is gone and the generated
  `SkillVersionEntry` is used directly; the fake answers `403
  skill_not_found` for an unknown id, and the state union is
  `loading | failed | ready`. Measured locally 2026-12-16: `pnpm --dir web
  test` 68 files, 739 passed; typecheck, lint (0 errors, the 12 pre-existing
  warnings), format and build exit 0; `test_chinese_totals_pin.py`,
  `test_chinese_run_classes.py` and `test_no_reference_leakage.py` 128
  passed, `test_status_consistency.py` 954 passed,
  `test_ci_shard_coverage.py` and `test_shard_cost_drift.py` 60 passed (no
  shard re-measurement needed); the `strings.ts` Han total moved 7885 ->
  7877, the longest run stays 22, one `product-vocabulary` run is removed
  and the total is re-pinned; the ui-spec anchor `fakeApi.ts:2808` ->
  `:2807`; four mutation checks redden their named witnesses. The pull
  request settled 26 successful checks and 1 skipped (read with `gh pr
  view` on 2026-12-16). What remains unverified: no packaged or browser
  window and no running FastAPI service were driven, and the fake is not
  the live service. The record is
  `docs/acceptance/skills-version-history-live-2026-12-16.md`.
- **Installer signing: no certificate was supplied and the four open items
  are restated as blocked** (2026-12-16, PR #334 -> `9ccc2d56`):
  record-only card for the four items `packaged-ui-2026-12-12.md` §6 and
  `real-window-2026-12-14.md` §7 leave unverified — code signing,
  SmartScreen, an elevated per-machine install and a fresh-machine install
  — each restated as blocked with what unblocks it: the certificate path
  and the password/secret path for signing; a signed installer downloaded
  over a browser with reputation read after first run for SmartScreen; the
  owner's explicit authorization for an elevated install, separable from
  signing if the unsigned installer is measured anyway; a second Windows
  machine or clean VM for the fresh-machine install. The certificate was
  not supplied: the card handoff, the Desktop, the project's standing
  secrets directory, the repository records and the side-session notes
  were searched, none carried a certificate or a path to one, and asked
  directly the owner answered that none is available. No certificate
  material or secret was read, printed or copied. The unsigned state was
  re-read from the 2026-11-25 drill (`NotSigned`, build chain unchanged),
  and no Mark-of-the-Web on locally built installers means no SmartScreen
  prompt has been observed on a downloaded installer. The external-path
  ledger is refreshed to this date with no new path. The pull request
  settled 26 successful checks and 1 skipped (read with `gh pr view` on
  2026-12-16). What remains unverified: all four items — nothing was
  signed, installed or measured against a certificate. The record is
  `docs/acceptance/installer-signing-2026-12-16.md`.
- **The handoff PR that recorded #328 and #329** (2026-12-16, PR #335 ->
  `8384398f`): added the Skill version-history block below (#328 ->
  `fde9dc29`) and the handoff PR that carried the previous block (#329 ->
  `3a05ae73`), 46 insertions and 1 deletion in `docs/handoff/CURRENT.md`,
  with dated pointers. It also made the address witness wait for the
  scoped cards request before asserting it was recorded
  (`web/src/app/workspaceAddress.test.tsx`; the leg had gone red on PR
  #335 for that timing window, the property unchanged; 4 web tests passed,
  typecheck, lint and format clean). The pull request settled 26
  successful checks and 1 skipped (read with `gh pr view` on 2026-12-16).
- **The handoff PR that recorded #330** (2026-12-16, PR #337 ->
  `c94354dc`): added the open-workspace-as-address block below (#330 ->
  merge `7380c5b4`, work commit `554c747b`), 38 insertions and 1 deletion
  in `docs/handoff/CURRENT.md`, and a dated pointer on the 2026-12-15
  workspace-binding bullet's two unanswered sentences without rewriting
  them. The pull request settled 26 successful checks and 1 skipped (read
  with `gh pr view` on 2026-12-16).
- **Task selection from a project card carries the workspace it was read
  from** (2026-12-16, PR #338 -> `e985a8d7`): entering a project from a
  workspace names `card.workspace_id` in `POST /task/select` so the service
  records the task on the row it was read from; a selection with no
  workspace keeps the task-only body `{ task_id }` (`taskSelectBody` in
  `web/src/api/paths.ts`), and the revision frame binding, scoped reads and
  hash/query workspace parameter are unchanged. The fake resolves a named
  workspace and refuses an unknown id `403 workspace_not_found` with no
  binding moved and no row written. Frontend only — no backend code and no
  generated contract changed. Measured locally 2026-12-16: `pnpm --dir web
  test` 68 files, 742 passed; typecheck, lint (0 errors, the 12 standing
  `react-refresh` warnings), format and build exit 0; `pytest` over
  `test_status_consistency.py`, the Chinese pin files and
  `test_no_reference_leakage.py` 1092 passed; no Han accounting pin moved;
  four ui-spec anchors repaired in §7.9 (`Workbench.tsx:515` -> `:518` and
  `:565` -> `:568`, `fakeApi.ts:2807` -> `:2836`, `paths.ts:602` ->
  `:615`); four mutation checks redden their named witnesses. The pull
  request settled 26 successful checks and 1 skipped (read with `gh pr
  view` on 2026-12-16). What remains unverified: the witnesses run against
  the fake at the network boundary — no browser, packaged window or live
  service was driven — per-workspace binding by path or header and the
  import screen's own binding are later design steps, and the full Python
  suite was not run. The record is
  `docs/acceptance/workspace-selection-carries-workspace-2026-12-16.md`.

## 2026-12-16 (the Skill version-history backend and the handoff PR) — the gap the block below named in passing is closed, and O5's dated sentence gains its pointer

- **A Skill's version history is served** (2026-12-15, PR #328 ->
  `fde9dc29`): `GET /skills/{skill_id}/versions` answers the whole chain of
  a name under the session's organization, newest first, with the version
  id, the version number, the status, the operator's note (`summary`), the
  creation and archive times and the distiller's membership role
  (`owner`/`member`, or `null` without one) — **never the account's display
  name**. Another organization's id answers `skill_not_found` (403) exactly
  as the detail does. `skills.summary` is nullable, bounded at 500
  characters and one line (migration `0045`, `ck_skills_summary_bounded`);
  existing rows stay `NULL`. The route moves into `API_PATHS` and the
  client type becomes an alias of the generated `SkillVersionEntry`.
  Measured locally 2026-12-15: `test_skill_library_api.py` and
  `test_store_migrations.py` 88 passed; the surrounding run 152 passed and
  1 skipped (the POSIX-permission-bits test); the Han and no-reference pins
  118 passed (no Chinese was added); `test_status_consistency.py` and
  `test_hosted_extraction.py` 959 passed; `test_ci_shard_coverage.py` and
  `test_shard_cost_drift.py` 60 passed (no shard re-measurement needed);
  ruff check, ruff format --check and `mypy --strict` clean (710 files);
  web typecheck / lint / format clean and 47 tests passed over
  `paths.test.ts` and `SkillsLibrary.test.tsx`; five mutation checks
  redden their named witnesses. The first delivery run (`49515227880`) was
  22 passed, 4 failed, 1 skipped — five moved ui-spec anchors and a
  neighbouring hosted-extraction approval pinned a day after its fixed
  `_MOMENT`, both fixed — and the second settled 26 successful checks and
  1 skipped (read with `gh pr checks` on 2026-12-16). Witness ledger
  `2c74b347` -> `fde9dc29`: 5,147 -> 5,150 test functions, 3 added,
  LOST none. What remains unverified: no browser was driven, and the
  frontend's fallback line in `SkillsProvider.tsx` is still there —
  removing it is the frontend card's change. (2026-12-16: removed by PR
  #333 -> `f327de2d`, which reads the live route.) The record is
  `docs/acceptance/skills-version-history-backend-2026-12-15.md`.
- **The handoff PR that carried the block below** (2026-12-15, PR #329 ->
  `3a05ae73`): brought the handoff current through #327 (the block below,
  90 insertions and 2 deletions, all in `docs/handoff/CURRENT.md`), added
  the dated pointers, and named #328 as landed while the block was in
  review; the branch's hosted-extraction fix was already on `main` through
  #328, so the squash carries only the handoff file. The pull request
  settled 26 successful checks and 1 skipped (read with `gh pr checks` on
  2026-12-16).

## 2026-12-16 (the open workspace as an address) — the workspace the reader chose survives a reload, a bookmark and the import handoff

- **The open workspace is the address, and the import screen inherits it**
  (2026-12-15, PR #330 -> merge `7380c5b4`, work commit `554c747b`,
  branch merge `dee2ff36`): the home's address is `#/` or
  `#/?workspace=<id>` and any screen takes the same query
  (`#/import?workspace=<id>`). `screenFromHash` and
  `learningViewFromHash` read the route before the `?`, `navigate(screen,
  workspaceId?)` writes the suffix, `useWorkspace()` reads it on every hash
  change, and the frame holds no copy of the selection. The new-project
  button carries the open workspace into `#/import` except for the
  multi-source learning workspace; a project with no round names the card's
  own `workspace_id`, and the rail's project link carries the same `href`.
  A stale id resolves against the answered list to the first listed
  workspace (`resolveWorkspaceId` in `web/src/skills/api.ts`, used by
  `HomeRail`, `HomeProjects` and `SkillsProvider`). Frontend only; no
  backend route changed. Measured locally 2026-12-15: `pnpm --dir web test`
  68 files, 739 tests passed; typecheck, lint (the standing
  `react-refresh` warnings), format and build clean;
  `test_no_reference_leakage.py`, `test_chinese_run_classes.py` and
  `test_chinese_totals_pin.py` 128 passed; `test_status_consistency.py` 950
  passed; four mutation checks redden
  `web/src/app/workspaceAddress.test.tsx`; two ui-spec anchors moved with
  `Workbench.tsx` (`:490` -> `:515`, `:540` -> `:565`) in
  `docs/design/ui-spec-2026-12-05.md` §7.9; the Han registries were
  re-pinned. The pull request settled 26 successful checks and 1 skipped
  (read with `gh pr checks` on 2026-12-16). What remains unverified: the
  shell's `importManuscript()` takes no workspace destination and copies
  into the configured source root, the workbench still posts only the task
  to `POST /task/select`, and deletion and sharing are untouched (design
  D3, D4). The record is
  `docs/acceptance/workspace-address-and-import-handoff-2026-12-15.md`.


## 2026-12-15 (the Skill history, the scoped reads, the home's binding, and the stale pointers) — four cards land, and the sentences they answered gain a dated note

- **The gap this block closes** (2026-12-15): the block below brought the
  handoff current **through #321**. Four pull requests landed after it with
  no entry of their own — #324, #325, #326 and #327 — and each is recorded
  here with the checks it settled and what it did not verify. The sentences
  below that these cards answered keep their wording and gain a dated
  pointer; nothing earlier is rewritten. **PR #328 (a Skill's version
  history backend) landed as `fde9dc29` while this block was in review**,
  after the entries below were written; where it answers a sentence here,
  that sentence gains a dated pointer rather than being rewritten.
- **A Skill's version history is drawn in the detail sheet** (2026-12-15,
  PR #324 -> `2f7af226`): the sheet reads the declared
  `GET /skills/{skill_id}/versions` contract and draws every version newest
  first — the version chip, the status chip, the creation date as
  `YYYY-MM-DD`, the curator's note verbatim, and the actor's membership role
  label; **no person's name is drawn**. Until the route is served the section
  draws the current version from the detail it already holds and says so,
  rather than drawing one row as the whole chain. Frontend only; no backend
  route is added and the route is declared locally rather than in
  `API_PATHS`. Measured locally 2026-12-15: `pnpm --dir web test` 729
  passed over 67 files, typecheck / lint / format / build clean,
  `tests/test_status_consistency.py` 944 passed, `test_ci_shard_coverage.py`
  57 passed (no re-measurement needed), and the Han pins re-measured
  (`strings.ts` 7863 -> 7885; `fakeApi.ts` longest run 2 -> 7, total 6 ->
  13). Three mutation checks redden their named witnesses and were reverted.
  The pull request settled 26 successful checks and 1 skipped (read with
  `gh pr checks` on 2026-12-15). What remains unverified at the merge:
  **the versions route is not served**, so the fallback is what a reader
  sees today (2026-12-15: served by PR #328 -> `fde9dc29`, which also
  moves the route into `API_PATHS`); no packaged or browser window was
  opened, and no real service request exercised the section. The record is
  `docs/acceptance/skills-version-history-frontend-2026-12-15.md`.
- **The workspace-scoped project and conversation reads are served**
  (2026-12-15, PR #325 -> merge `fc629b92`, branch head `87eb26b2`):
  `GET /workspaces/{workspace_id}/projects/cards`, `/projects` and
  `/conversations` resolve the workspace from the store first — never from a
  path — and refuse an id no row carries as `workspace_not_found`; a
  workspace the store holds and that holds nothing answers `[]`. The card
  and listing shapes are the store-wide routes' own, because the scoped
  reads are those readers with a workspace filter, not a second
  implementation. The wrappers live in `application/workspace_reads.py` so
  the dependency points one way and no paper or guidance import cycle is
  created. The store-wide reads are unchanged and no create, move or
  transfer route was added: D1 and D4 stand. Measured locally 2026-12-15:
  `test_workspaces.py` 10 passed (2 added), the combined four-file run 119
  passed, `test_api.py` 106 passed and 1 skipped, ruff and mypy clean; four
  mutation checks are recorded. The pull request settled 26 successful
  checks and 1 skipped. What remains unverified: no live request drew the
  reads, and the frontend had not moved onto them at the merge (the sibling
  card did, below). The record is
  `docs/acceptance/workspace-scoped-reads-2026-12-15.md`.
- **The home is bound to its workspaces** (2026-12-15, PR #326 ->
  `2c74b347`): the rail draws one row per workspace with its project count
  and marks the open one `aria-current`; the project rows became links whose
  press takes the frame's own `onEnterProject`; the revision frame binds the
  workspace's `current_task_id` by posting `POST /task/select` before it
  reads again; and the provider reads the scoped cards with the store-wide
  read as the fallback. A service that answers no workspace list draws no
  group, and the rail is the rail it was. Frontend only — no backend code
  changed. Measured locally 2026-12-15: `pnpm --dir web test` 735 passed
  over 67 files (six new witnesses, each mutation-checked), typecheck /
  lint / format / build clean, the Han-accounting and no-reference pins
  passed, and the status-consistency anchors were re-pointed (three moves:
  `Workbench.tsx` 464 -> 490 and 514 -> 540, `fakeApi.ts` 2749 -> 2809)
  with `test_status_consistency.py` green. The pull request settled 26
  successful checks and 1 skipped. What remains unverified: no route
  serializes a workspace's `current_task_id` yet, the open workspace is
  frame state rather than an address, and the new-project entry does not
  carry the open workspace into the import screen. **Answered 2026-12-16:**
  PR #330 (`7380c5b4`) puts the open workspace in the address and carries
  it into the import screen (the 2026-12-16 block above), and PR #331
  serves `current_task_id` (the bullet below). The record is
  `docs/acceptance/workspace-binding-frontend-2026-12-15.md`.
- **Five stale sections gained dated pointers** (2026-12-15, PR #327 ->
  `e35cf8c7`): PHASE_5 §5, the home workbench §5, hosted alignment §5, the
  real-window §7 and the skill-curation runbook §11–§12 each kept their
  original wording and gained a dated amendment naming the card that
  answered it (#308 `51abb4cc`, #312 `89c5a6c9`, #315 `27b5eba9`, #319
  `68a9eea9`, #316 `8ac171c9`, #320 `6c1eda24`, #324 `2f7af226`, #325
  `87eb26b2`, #297 `b994bacb`). No measurement is rewritten and no test is
  changed; the pull request settled 26 successful checks and 1 skipped.
- Witness ledger `6c1eda24` -> `2c74b347`: 5,145 -> 5,147 test functions,
  2 added, **LOST none** (both additions in `tests/test_workspaces.py`).
- **The workspace names its current task** (2026-12-15, PR #331): revision
  0046 adds `workspaces.current_task_id` (nullable, no backfill), and
  `GET /workspaces` serves it per row, so the revision frame's binding no
  longer depends on a fixture-only shape (design §4.4). `POST /task/select`
  records the selection on a row after the selection succeeded; the body may
  name the workspace (`workspace_id`, optional, resolved against this store
  before anything moves — an unknown id is refused `workspace_not_found`
  with the binding and every row untouched), and a body that names none
  records the service's own workspace unless a row already names the task.
  No route selects a workspace; `docs/THREAT-MODEL.md` §6.3 carries the
  dated sentence. Measured locally 2026-12-15: `test_workspaces.py` 15
  passed, the six-file related run 314 passed and 1 skipped, ruff / format /
  `mypy --strict` clean, `test_ci_shard_coverage.py` 57 passed; five
  mutation checks redden their named witnesses and were reverted. What
  remains unverified: no live browser or window request, the workbench still
  posts only the task (sending the open workspace is the next frontend
  step), and full per-workspace binding through a path or header is still
  the design's later step. The record is
  `docs/acceptance/workspace-current-task-backend-2026-12-15.md`.


## 2026-12-15 (the seam, the workspaces and the curation runbook) — the extraction has a configuration point, the home's workspace read is served, and five of the runbook's six items are built

- **The gap this block closes** (2026-12-15): PR #317 (`ff859200`) brought
  the handoff current **through #314** and named #315 as the next card;
  #316's merge (`8ac171c9`) already sat in that tree and was missed, and
  #318–#321 landed after it with no entry of their own. Everything through
  #321 is recorded below; nothing earlier is rewritten, and a sentence this
  work answered keeps its wording and gains a dated pointer.
- **Hosted claim extraction is wired to a configured provider seam**
  (2026-12-14, PR #316 -> merge `8ac171c9`, branch head `c34c0d6d`): the
  interface is one callable in `src/labcairn/hosted/extraction.py`
  (`extraction_backend_for` returns a backend or `None`;
  `build_extraction_transport` builds the gated adapter) and the
  configuration is a `claim_extraction` block in the workspace's
  `providers.json` naming the provider, the destination, the `subject_ref`
  project, `granted_by` / `granted_at` and optionally scope, expiry and a
  grant id. The record is turned into the `external_transmit` / `transmit`
  grant by `labcairn.application.approvals`; a credential is an environment
  variable's **name** or a file outside the checkout, never a value in the
  repository; an unconfigured deployment still refuses
  `claim_extraction_no_provider`, and an unprobed provider refuses
  `model_schema_unprobed`. The witnesses use a fixture transport for tests
  only — no socket and no key spent. Measured 2026-12-14: 9 passed
  (`test_hosted_extraction.py`), 28 (`test_provider_redaction.py`), 114
  passed and 1 skipped (`test_api.py`, `test_api_refusal_words.py`), 128
  over the eight service, CLI and hosted files, 141
  (`test_ci_shard_coverage.py`, `test_evaluation_harness.py`),
  `ruff check` / `ruff format --check` clean, `mypy --strict` no issues in
  693 source files; the mutation that returns `None` again, reads the
  wrong record, drops `structured` or drops the capabilities is red at its
  named witness and every source was restored byte-for-byte. What remains
  unverified: **no real provider request was made and no hosted deployment
  was started**, and the new test file's shard cost was a `0.0` placeholder
  at the merge — PR #318 replaced it the same day. The record is
  `docs/acceptance/hosted-claim-extraction-seam-2026-12-14.md`.
- **The shard costs were re-measured after the seam's merge** (2026-12-14,
  PR #318 -> `4110be01`, merged by `b7b517a0`):
  `python .github/remeasure_shards.py 49308730062` read the per-file
  seconds out of the CI run that tested PR #316's branch head, wrote
  `tests/test_hosted_extraction.py` as 1.44 s on Ubuntu and 0.92 s on
  Windows in place of the placeholder, rebuilt both partitions, and carried
  the totals into `.github/CI.md` (1605.2 s, about 26.8 minutes) and the
  plan's table (`docs/plans/LC-P1-13-evaluation-ci.md`, 1605.2 s and
  3174.3 s). That anchor was itself replaced by the later runs; at
  `6c1eda24` the shard file's `measured_at` reads `a5a91421`, and main's
  push run `49381403079` at `6c1eda24` is green.
- **The workspace row, the project binding and `GET /workspaces` are
  served** (2026-12-15, PR #319 -> `68a9eea9`): migration
  `0043_workspaces.py` creates a `workspaces` table (caller-minted
  `workspace_id`, informational `organization_id` and `owner_account_id`,
  `title`, `root_dir`, `created_at`), backfills one row per distinct label
  a store already holds — the oldest keeping the legacy `workspace`
  directory, every other recording `workspaces/<id>` — and adds
  `paper_projects.workspace_id` with `ON DELETE RESTRICT`. `GET
  /workspaces` serves this store's workspaces oldest first with
  `project_count`; `labcairn workspaces create --workspace-id --title` is
  the only write and there is deliberately no create route (D1). Measured
  2026-12-15: 294 passed over the fourteen affected suites plus 8
  witnesses in `tests/test_workspaces.py`, 106 passed and 1 skipped in
  `test_api.py`, 57 in `test_ci_shard_coverage.py`, `ruff check` /
  `ruff format --check` clean, `mypy --strict src` no issues in 255 files;
  three mutations (disabled backfill, `CASCADE` in place of `RESTRICT`,
  disabled id-shape check) each turned the named witness red. What remains
  unverified, as the record leaves it: the per-workspace scoped reads
  (design §4.2) are not served, the current-task selection is not moved,
  `workspaces create` is local-first only, deletion is not a route, and
  the rail, sidebar and revision-frame frontend work is a later card.
  (2026-12-15: the scoped reads were served by PR #325 -> merge
  `fc629b92`, branch head `87eb26b2`, and the rail, sidebar and
  revision-frame frontend work landed as PR #326 -> `2c74b347`; see the
  block above.) The
  record's "CI has not run" line was answered by the merge: PR #319's
  checks settled at 26 successful and 1 skipped. The record is
  `docs/acceptance/multi-project-home-workspace-backend-2026-12-15.md`.
- **The curation runbook's O1, O2 and O3 are built** (2026-12-15, PR #321
  -> `a5a91421`): `labcairn hosted ingest-batch --organization --manifest
  [--hosted-root] [--json]` copies an operator's manifest-described
  material into the organization's workspace and writes
  project/version/edge/revision/edit rows through the product's own
  writers, with the roster pre-flight refusing before any row is written,
  idempotence on a re-run and a refusal when a copy's bytes changed
  (`batch_material_changed`); migration `0044_skill_consent_and_draft.py`
  adds `skill_consents`, `POST /skills/consents` and its withdraw route
  are the operator's, and `distil_skill` refuses without a consent;
  a Skill now lands in `draft`, the list shows the newest **published**
  version per name, selection refuses a non-active version, publish
  records `published_by` / `published_at`, and archiving retires drafts.
  Measured 2026-12-15: 55 passed (`test_skill_library_api.py`), 56
  (`test_skill_library_style.py`, `test_skill_contracts.py`), 6
  (`test_hosted_ingestion.py`), 30 (`test_store_migrations.py`), 47 over
  the four hosted files, 57 (`test_ci_shard_coverage.py`), 978
  (`test_status_consistency.py`, `test_threat_model.py`), 3
  (`test_api.py -k "mutating_surface or checked_in_typescript or
  contract_names"`), `ruff check` / `ruff format --check` clean,
  `mypy --strict` no issues in 698 source files; six mutations each
  turned the named witness red. The TypeScript contract was regenerated
  and no UI consumes the three routes yet. What remains unverified: no
  real deployment ran the batch, no real material, form or person's name
  was involved, and the command's console rendering is exercised through
  the underlying function rather than the installed script. The shard
  cost was a `0.0` placeholder at the merge; the shard file at
  `6c1eda24` carries `test_hosted_ingestion.py` at 2.5 s Ubuntu and
  30.4 s Windows. The record is
  `docs/acceptance/skill-curation-o1-o3-2026-12-15.md`.
- **The curation runbook's O4 and O6 are built** (2026-12-15, PR #320 ->
  `6c1eda24`): `skill_library/manifest.py` reads and refuses the batch's
  import manifest, `skill_library/compare.py` names every field that
  differs between a `SkillDetail` and it (the prompt summary is
  re-rendered from the detail's own lines, so a model-composed sentence is
  a difference and the report carries the line number and label, never
  the line), and `skill_library/batch_record.py` checks a §Annex C record
  against a closed key set with the three reasons §12 named
  (`batch_record_missing_id`, `batch_record_carries_a_name`,
  `batch_record_count_mismatch`). `labcairn skills compare|verify|batch-check`
  reach them from the console script, and a difference exits `EXIT_REFUSED`.
  Measured: 14 witnesses in `test_skill_manifest_compare.py`, 18 in
  `test_skill_batch_record.py`, 9 in `test_skills_commands.py`; all
  seventeen required checks — the set read on 2026-11-18 at
  `f11fc332278de65c5db8d4d7bb997d10b50e3c75` — were green on `16422e96`,
  and the first run
  (`49339924881`, head `33d0aaac`) failed eight shard legs for
  registration reasons rather than defects — the new files were missing
  from the evaluation manifest and carried a synthetic name shape, one
  refusal sentence was written twice, and one Rich wrap split
  `--organization` on Ubuntu — all four fixed. **One number is a floor,
  not a measurement**: `test_skill_manifest_compare.py` records 0.01 s on
  Windows because every case finishes under five milliseconds. O5, a
  Skill's version history in the interface, remains a later frontend
  card. (2026-12-15: the frontend landed as PR
  #324 -> `2f7af226`.) The record is
  `docs/acceptance/skill-curation-compare-and-record-checker-2026-12-15.md`.
- Witness ledger `ff859200` -> `6c1eda24`: 5,075 -> 5,145 test functions,
  70 added, **LOST none**. Every one of the five pull requests settled at
  26 successful checks and 1 skipped (read with `gh pr checks` on
  2026-12-15).


## 2026-12-14 (the Skills route, the home reply and the real window) — the download is served, the reply is answered, the drafts open in Word, and the shards were re-anchored twice

- **The Skill download route is served** (2026-12-14, PR #297 -> `b994bacb`):
  `GET /skills/{skill_id}/download` answers one JSON document — `format`
  `labcairn.skill/1`, `exported_at` in UTC and `skill`, which is
  `read_skill`'s own return value, so the file and the detail route cannot
  drift apart — as an attachment named `<display_name>-v<version>.skill.json`.
  The organization is the session's, so another organization's id is
  `skill_not_found` and an unusable session is `session_missing` /
  `session_invalid`. Measured: 172 passed, 1 skipped (POSIX permission bits)
  over `test_skill_library_api.py`, `test_hosted_isolation.py` and
  `test_api.py`, and three mutations were run and reverted; the
  download-only organization-blind mutation is the one the hosted witness
  catches. The same pull request re-measured the shard costs `main` was
  already red on. What remains unverified: no browser check, and whether a
  member should be able to download a retired skill is a product question
  the record leaves open. **Answered 2026-12-16:** the owner chose
  active-only download — only an `active` Skill is downloadable, and the
  route refuses an archived or draft one while the archived detail stays
  readable; see
  `docs/acceptance/skills-retired-download-policy-2026-12-16.md`. The
  record is
  `docs/acceptance/skills-library-download-backend-2026-12-14.md`.
  (2026-12-16: the policy is PR #336 -> `00c416b9`, a record only — no
  product code, test or design document changed, and the witness
  `test_a_download_of_an_archived_skill_is_still_served` still pins the old
  behaviour until the implementation card lands.)
- **The Phase 5 §5.4 Skill acceptance is read against the pilot data, and
  the answer is no** (2026-12-14, PR #299 -> `6d616ad2`): the pilot store
  `E:/labcairn-local/pilot-ws/labcairn.db` is at revision `0035`, and the
  Skills tables arrive at `0041`, so `skills`, `skill_sources`,
  `round_skill_selections` and the accounts tables are all absent — a read
  path handed that store fails with `no such table`, not "no skills". The
  advisor hand does exist (1,916 `edit_actions`: advisor 1,916 / student
  903 / model 40) but only in the four raw corpus projects (695 / 380 / 9 /
  832); the de-identified pilot paper has **0** and no revision edges, so
  there is nothing to distil a style from. No round has selected a Skill.
  **The reading found an open gap and did not fix it**: `POST /skills` was
  guarded only by a signed-in account, so the service still admitted
  creation while the app had closed it — closed the same day by PR #309
  (the entry below). Nothing was ingested, no store was written and nothing
  under `E:/trial-material` was read. The record is
  `docs/acceptance/skill-acceptance-5-4-2026-12-14.md`.
- **The real window, the rehearsals and the packaged applied state are
  measured** (2026-12-14, PR #300 -> `3ae0bb7f`): Electron 45.2.3 launched
  from the tree, and the dev menu is three top-level menus (app, View,
  Window) while the product-shaped menu drops Force Reload and Developer
  Tools; the five shell rehearsals were brought up to the moved design and
  all exit 0 with `pnpm test` at 205 passed. The installer was built from
  the tree — `LabCairn Setup 0.1.0.exe`, 233,910,107 B, sha256
  `e2b0344f...`, with a frozen backend of 44,848,378 B and 2,949 files in
  `win-unpacked` — and installed over the 2026-12-11 install in 26.3 s,
  leaving 2,951 files with `resources/web-dist` byte-identical to the
  tree's `web/dist`. The packaged app was launched and one apply round
  carried from a fresh, unapplied round to a light-theme applied state with
  one change written. **The walk found a real defect — the connected
  strip is drawn anyway** — and did not fix it; PR #305 (below) does. What
  remains unverified: code signing and SmartScreen, an elevated install,
  the exports opened in Word, a second monitor and display scaling, and the
  cause of the sample-round banner. The record is
  `docs/acceptance/real-window-2026-12-14.md`; its §9 is #305's fix note
  and its §10 is #306's path reconciliation. **Answered 2026-12-14:** the
  exports were opened in Word by PR #313 -> `08b4fd93` (the entry below);
  the installer is still unsigned, so SmartScreen is still unmeasured.
- **The shard anchor is re-pinned twice, and both were the same defect**
  (2026-12-14, PR #302 -> `62c16a56`; PR #303 -> `2f3c0a47`): a squash merge
  replaces the branch commit whose tree the costs were measured at, so
  `main` carried an anchor no checkout of `main` contains and the anchor
  witness reddened every pull request. #302 moved #297's anchor to
  `b994bacb` after `git diff --stat 616dc87b b994bacb -- src/ tests/` came
  back empty; #303 moved the four places carrying #300's anchor to
  `3ae0bb7f`. **The costs did not change, because the trees they describe
  did not** — the measurement is the same one, named at the commit main
  kept.
- **The download path moves into the route table** (2026-12-14, PR #304 ->
  `5a23ae33`): `API_PATHS.skillDownload` and `skillDownloadPath` live in
  `web/src/api/paths.ts` beside the detail and archive entries;
  `download.ts` keeps the file's name and the saving, and the fake answers
  with the generated `SkillDownload` type. The ui-spec's
  `REVIEW_SUGGESTION_WINDOW_MINUTES` anchor was repaired to the line the new
  entries moved it to. Measured: web 722 passed in 67 files, typecheck,
  lint, format and build clean, and 1,036 Python witnesses over the three
  guards the card touches. The witness is `paths.test.ts`: a path the
  service does not declare fails it, and the mutation
  `/skills/{skill_id}/downloads` was run and reverted. What remains
  unverified: no browser run, and the generated `format` is `string` rather
  than the literal. The record is
  `docs/acceptance/skills-library-download-frontend-2026-12-14.md`.
- **The connected product's status strip is hidden on screen** (2026-12-14,
  PR #305 -> `d23ee1a6`): `renderStrip()` set `strip.hidden` but then wrote
  `display:flex` into the inline style, and the inline declaration outranked
  the user agent's `[hidden] { display: none }`. The inline display now
  carries the hidden verdict, and the shell witness reads the declaration as
  well as the attribute. Measured: shell 206 passed in 39.3 s with the fix;
  the mutation that restores the unconditional `display:flex` leaves 23
  passed and 2 failed, and the two red cases are exactly the witnesses that
  read the declaration. The packaged-shaped rehearsal and `rehearse-loop`'s
  connected act now assert computed `display === 'none'`; all five
  rehearsals exit 0. What remains unverified: the installer was not
  rebuilt, so the packaged build #300 measured carries the old strip. The
  fix note is §9 of `docs/acceptance/real-window-2026-12-14.md`.
- **The real-window record's screenshot paths are reconciled with the
  disk** (2026-12-14, PR #306 -> `bde02471`): the three paths the record
  named sat directly under
  `E:/labcairn-local/acceptance-shots-20261214`, which the walk never wrote
  to; the images are in its `applied-round/` subdirectory, and a
  `rejected-round/` set holds an earlier take the record does not describe.
  The images were re-read as pictures before the paths were changed — the
  applied screen carries output version `pv-01a2727d-a524-71`, as the record
  says — and the ledger was rebuilt with
  `scripts/build_external_path_ledger.py --write`. Measured:
  `test_external_path_references.py` 10 passed, and 1,088 passed over shard
  coverage, status consistency and reference leakage; the disk half skips on
  a runner. **No claim about what was measured changed: the filenames were
  wrong, the measurement was not.** The record's §10 says what was
  reconciled and why.
- **The multi-project home and the project-owned workspace binding are
  designed, and nothing is implemented** (2026-12-14, PR #307 -> `79c62d0f`):
  the organization stays the tenancy key and a workspace becomes a boundary
  inside it (a row plus a directory); a project's free-string `workspace_id`
  becomes a foreign key to it, and the workspace id is resolved from the
  store rather than taken from a request. The migration is additive and
  reversible — every current deployment is the one-workspace case — and the
  document ends on six owner decisions (D1 creation, D2 organizational or
  personal, D3 transfer, D4 project move, D5 residency, D6 filter or group),
  each with a recommendation. Documentation only — no product code and no
  test change; the plan's §5.2 deferral gains a pointer to it. The record is
  `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`.
- **Skill creation is the operator's on the service too** (2026-12-14,
  PR #309 -> `36bf9abd`): the deployment's `LABCAIRN_SKILL_OPERATORS` list is
  read at start-up, an unconfigured service lists none so creation is
  closed, and a malformed entry is refused at startup with
  `skill_operator_not_an_address` rather than silently leaving no operator.
  `POST /skills` now answers every account that is not on the list with
  `403 skill_creation_operator_only`; list, detail, download and archive are
  unchanged, and the organization's `owner` role is not the capability.
  Measured: `tests/test_skill_library_api.py` 48 passed in 18.05 s on the
  worktree's own `uv sync` virtualenv, and three mutations were run and
  reverted — restoring `signed_in` reddens the three account witnesses,
  `^.*$` reddens the address witness, and defaulting an empty list to a
  known address reddens the unconfigured-first-account witness. The witness
  ledger over the range `7414a63f` -> `51abb4cc` reports one renamed
  witness and none lost: `test_a_member_may_distil_and_archive_and_the_row_names_the_actor`
  became
  `test_a_member_is_refused_creation_and_may_select_download_and_archive`
  (same file), which now holds the archive-actor property under the
  operator rule. What remains unverified: no in-product grant or role (the
  operator is an environment entry), and the hosted deployment was not
  started — the guard is measured through `create_app` and `service_app`.
  The record is
  `docs/acceptance/skill-creation-operator-guard-2026-12-14.md`.
- **A home conversation's turn is answered, behind the same gates the desk
  walks** (2026-12-14, PR #308 -> `51abb4cc`): the reader's turn is recorded
  first and stays recorded; the model is the body's `model_id`, else the
  conversation's last registration, else the id the thread was opened under,
  and an id this service cannot resolve refuses rather than substitutes; the
  reply spends one single-use `model.request` approval after the budget
  preflight and the `external_transmit` grant, and the answer is recorded as
  the thread's next `seq` with rôle `agent`, which the existing read serves.
  Every refusal is HTTP 200 with `reply_deferred: true` and a `reply_refusal`
  naming the reason — `model_suggestion_no_provider`,
  `conversation_model_not_chosen`, `conversation_model_unresolved`,
  `approval_missing`, the three `consent_*` reasons and `model_answer_empty`.
  Measured: the nine witnesses in `tests/test_conversation_reply.py` green,
  and five mutations each reddening between one and four of them; the
  two-model witness was added because the registry-resolves-first-entry
  mutation had reddened none. The merge with #309 kept both features and the
  shard costs were re-measured from its own run (200.9 s Ubuntu / 422.0 s
  Windows per shard), which the coverage witnesses had reddened first
  because the new test file had no runner-measured cost. What remains
  unverified: no real model request (the service wires no transport, so the
  main line refuses `model_suggestion_no_provider`), the exchange record's
  usage fields are `Unknown` because the seam reports none, and deciding
  which tenant may spend is a host's and recorded as the follow-up. The
  record is `docs/acceptance/home-conversation-reply-backend-2026-12-14.md`.
- **The refusal arm of the connected-strip fix reads computed display too**
  (2026-12-14, PR #310 -> `cf8459b9`): `rehearse-lifecycle.mjs`'s refusal
  arm already asserted the machine-readable `hidden`; it now also asserts
  the computed `display` is not `none`, so an inline declaration cannot
  defeat the diagnostic page the way one defeated the connected chip. That
  makes four rehearsals reading the strip; the other three are #305's.
  Measured: `shell` `pnpm test` 205 passed in 40.7 s, and the dev, live-guard
  and packaged-shaped rehearsals each exit 0 with the expected
  `hidden`/`display` pair; the mutation that restores the unconditional
  inline `display:flex` reddened the unit witness. The connected window was
  captured over CDP and read back as a picture — no chip at the bottom left —
  and that screenshot is named in the external-path ledger. What remains
  unverified: no CI run was started by this card, and it does not re-run the
  packaged installer or the Python suite. The record is
  `docs/acceptance/connected-strip-verification-supplement-2026-12-14.md`.
- **The home composer asks for the reply's consent and draws the answer**
  (2026-12-14, PR #312 -> `89c5a6c9`): the composer stops promising a later
  reply; a send derives the approval (`POST /conversations/{id}/approval-use`,
  whose `prompt` became optional and is filled from `agent_prompt`), asks
  `POST /approvals`, takes the grant and presents the id with the turn; a
  permitted reply is drawn as the agent's turn under the agent's name and a
  refused one keeps the reader's row and says why in the interface's own
  language, one sentence per documented reason. **A workspace with no
  transmit grant is refused at the ask, and no turn is recorded** — an ask
  the grant refuses is not an attempt. Measured: the derivation witness
  `test_a_body_with_no_prompt_is_derived_from_the_conversation_itself` and
  the page's mutation checks; the first run was red on two causes the record
  names as its own mistakes — Han copied into the record's refusal table,
  which the reference-exclusion gate refuses, and a `stage_name:
  'conversation'` the revision plan does not carry — and `f73114a9` fixed
  both; the second run was green and the third was green over the merged
  `origin/main`. The shard costs were re-measured from the merge commit's own
  run and every shard balances at 204.2 s / 423.8 s (this entry's merge
  follows in the next one). The witness ledger `51abb4cc..89c5a6c9`: none
  lost, one added. What remains unverified: no real model request — the
  shipping service wires no transport, so a turn on the main line draws the
  `model_suggestion_no_provider` refusal. The record is
  `docs/acceptance/home-conversation-reply-frontend-2026-12-14.md`.
- **The shard table is re-anchored to the reply card's merge** (2026-12-14,
  PR #314 -> `88e6cd2f`): #312 changed `tests/test_conversation_reply.py`
  and the Han pins, so the costs no longer described `main`. They are re-read
  from the merge commit's own run (49262747564, at `89c5a6c9`) and every
  shard balances at 204.2 s on Ubuntu and 423.8 s on Windows, ratio 1.000;
  the three documents that print the evaluation job's cost carry the new
  anchor and figures (`.github/CI.md`'s offline total 1633.1 s, the floor
  sentence's `test_outsider_claim_count.py` at 89.38 s, the evaluation
  plan's eight-shard wall clock). This is the same defect the two re-anchors
  earlier today were, and it is the one a squash merge creates. Nothing
  remains unverified: the numbers are a runner's, named at the commit `main`
  keeps.
- **The walk's exported drafts open in Word without a repair** (2026-12-14,
  PR #313 -> `08b4fd93`): both `.docx` files the packaged app exported open in
  Word 16.0 build 16.0.17932 on Windows 11, and Word leaves both unmodified —
  `Saved = true` straight after the open, the observable that separates
  "opened it" from "repaired it". The marked draft carries 9 revisions (5
  insertions / 4 deletions) and 1 comment, the clean draft 7 (4 / 3) and 1
  comment; both are one page and 43 words. The two text deliverables were
  read as text: the response table carries one accepted opinion whose anchor
  resolved, and the quality report says 1 of 1 approved edits was written
  through the seam and no opinion is unresolved. The bytes are the last
  take's, identified by size and SHA-256 against the walk's own log, and the
  drafts hash the same in both takes. What remains unverified: the installer
  is still unsigned, so SmartScreen is unmeasured; only this Word build was
  tried, not macOS or an older Word; the screen capture caught another
  window, so the evidence is Word's object model and its markup PDF export
  rather than a photograph; and the earlier take's response table and
  quality report were never written to disk. The record is
  `docs/acceptance/word-open-2026-12-14.md`.
- **The home's project cards are grouped under a per-workspace heading**
  (2026-12-14, PR #315 -> `27b5eba9`): `HomeProjects` groups its filtered
  cards by each card's own `workspace_id` and draws a heading per group; the
  title comes from the design's `GET /workspaces` read (held in the Skills
  context as `WorkspacesState`) and falls back to the id when the route is
  not served, so today's one-workspace service draws one correctly named
  group and a future titled group per workspace needs no frontend change. A
  listed workspace with no project still draws its heading and its own empty
  line, and no creation control is added (D1). Measured: three new witnesses
  hold the grouping (list title, id fallback, empty listed workspace), each
  mutation-checked; the Han totals/ceiling/class pins were re-measured for
  the two new interface strings and the two moved ui-spec anchors
  re-pointed. What remains unverified: the backend's `GET /workspaces` is
  not served yet, so every group is titled by the id fallback on the main
  line. **Answered 2026-12-15:** PR #319 -> `68a9eea9` serves it, so the
  group's title is read rather than fallen back to. The record is
  `docs/acceptance/multi-project-home-frontend-2026-12-14.md`, and it names
  the `GET /workspaces` contract the next card must serve.


## 2026-12-08 (the seam writes across runs, and the interface ships in an installer) — the gap was real and was closed the same day

- **The edit seam now names a sequence of plain runs, not one run** (`bad6657d`).
  A sentence a host split into a bold lead, a plain middle and an italic tail
  is located as one passage; the boundary still refuses where it must, and
  `test_a_passage_whose_boundary_cuts_a_run_is_still_refused` holds that.
- **The `w:del`/`w:moveFrom` guard is not dead code, and it now has a
  witness** (`268e3c80`). A deletion wrapping an insertion carries `w:t`, so
  the `w:t`-only rule does not exclude it; the run appears in neither view,
  and deleting the ancestor check let the seam plan an edit into it. The new
  witness is the only one that fails under that mutation.
- **G1-1's five findings are all fixed, and the gate is still PENDING.** The
  record carries a dated table naming the commit for each
  (`docs/acceptance/LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md` §6);
  the verdict paragraph is left as the walk measured it. **Answered
  2026-12-13:** the P4-G1 gate is passed (PR #289 -> `3dd5273d`).
- **G1-1 was re-walked on the repaired tree and now reaches the delivery
  centre** (`docs/acceptance/LC-P4-PILOT-G1-1-rewalk-2026-12-08.md`): export
  200 with four digest-checked deliverables, all six quality checks passed,
  2 of 4 accepted edits applied with 2 handed over, and the round opened by
  the public `papers` commands. G1-1's system-capability condition is met;
  the gate stays PENDING for G1-2..G1-4 and for the packaged-build walk.
  **Answered 2026-12-13:** the P4-G1 gate is **passed** by the owner's
  decision (PR #289 -> `3dd5273d`), with G1-4's student-participant
  condition recorded as not met literally.
- **G2-3's real request was sent, and four things it measured are recorded**
  (`docs/acceptance/LC-P4-PILOT-G2-3-real-run-2026-12-08.md`, machine record
  `docs/acceptance/LC-P4-PILOT-G2-3-account-2026-12-08.json`). Run
  `01a254cd-96f4-7698-8078-55e6e9293940`: mode `real`, model asked
  `MiniMax-M3.1-Flash`, **one real request, 50.172 s**, refused
  `provider_output_truncated` (no `max_output_tokens` configured, so the
  provider's default cut the answer), the substitute answering that opinion,
  `request_budget` stopping the run, **1 approval consumed and 4 unspent**.
  The capability half is PASS through `GET /review/suggest/runs/{run_id}`;
  the slot stays PENDING because the one recorded suggestion is the
  substitute's. **Four findings, none of them fixed here:** a truncated
  answer's usage is never read (`adapter.py:555` refuses before
  `report()` at 566), so the paid request has no measured cost;
  `POST /review/suggest` passes the project id where the grant names the
  material pointer and so refuses every opinion `consent_no_grant`
  (run `01a254c9…`, 0 requests); the bytes sent were the annotated
  derivative `73f9311b…`, not the registered copy `04cc31be…`; and in a
  real run that fell back, `approvals_spent` counts the substitute's entry
  too, so the route reads 2 where the ledger holds 1 consumed.
- **A truncated answer's spend is recorded, not discarded** (2026-12-09,
  closing G2-3 record §4). The adapter raised
  `ProviderOutputTruncatedError` *before* it read
  `usage_capture.report()`, so the one authorised request of 2026-12-08 was
  paid for and its `tokens_measured` was 0 — the only figure the run held
  was LabCairn's own 160-token estimate. The usage read now comes before
  the finish-reason check; the adapter records it in the run ledger and
  carries it on the refusal, and the suggestion loop's failure path records
  it on the failed entry, so the entry says what the provider reported.
  Two witnesses, one per half —
  `test_a_truncated_answers_spend_is_recorded_before_the_refusal` (adapter
  and ledger) and
  `test_a_truncated_answers_spend_is_measured_on_its_failed_entry` (the run
  entry) — and each is mutation-checked separately: moving the read back
  below the refusal reddens the first, passing `None` on the failure path
  reddens the second. **Not claimed:** no new real request has been made
  under the fix.
- **The route's subject is the record's, not the project id** (2026-12-09,
  closing G2-3 record §7). `POST /review/suggest` passed
  `subject_ref=body.project_id` while `may_use` matches the grant subject
  exactly, so a signed record naming a material pointer never matched a
  project id and every opinion was refused `consent_no_grant` before
  spending — 0 requests, 3 refused, 5 approvals unspent in run
  `01a254c9…`. `ModelSuggestionBackend` now carries `subject_ref` from the
  record and the route passes it; a substitute run passes `""` and the loop
  narrows it to the project id, which is right because nothing leaves the
  machine. The witness
  (`test_the_route_spends_an_approval_whose_subject_is_not_the_project_id`)
  builds a project id that differs from the grant subject, spends one
  granted approval per opinion through the route, and requires
  `requests_made >= 1` with no `consent_no_grant`; mutation-checked against
  the old `body.project_id`. **Not claimed:** no real request went through
  the fixed route.
- **The two G2-3 fixes and the CI watcher are merged** (2026-12-09, PR #255
  squashed as `63c9f3b0`; merged head `90a48185` at 26 pass, 1 skipping, 0
  fail; `route-subject-from-record` deleted). The watcher is
  `scripts/watch_ci.py`: it polls `gh pr checks`, prints the tally when it
  moves, and exits when nothing is pending — because the app's CI monitor
  wakes a session only on failure, conflict or a new comment, and a green
  run is silent (PR #255 itself sat three hours over a run that finished in
  7m42s). Its first run on the runner reddened five shards on one line —
  the `gh` read had no deadline, no encoding and no error policy — fixed in
  `90a48185`; the local gate had been green because the tree witnesses
  enumerate tracked files and the script was still untracked when they ran.
  `CLAUDE.md` states the rule: a session that has pushed starts the watcher
  and does not end its turn to wait. The witness ledger from `ab221390` to
  `63c9f3b0` reports six added and none lost.
- **The G2-3 material, the ceiling and the approvals count are each
  measured, and a real suggestion exists** (2026-12-09). The
  desensitisation checklist was re-run against the annotated derivative:
  **11 pass, 3 fail, 7 undecided** — A-7 (the file name is not the
  registered material's), B-1 (the copy carries 5 comments where the
  original carries 0) and D-4 (the digest is not the registered one) — so
  the authorisation still covers the pointer until a new registration is
  signed. **The derivative was then registered and signed** (2026-12-09):
  the run's bytes now sit in the authorised root as
  `pilot-paper-002-annotated-20261208.docx` (sha256 `73f9311b…`), the
  record is `docs/pilot/registrations/pilot-paper-002-annotated-20261208.json`,
  and the owner's signature records nineteen items `pass` with **B-1
  `fail`** — so the registration names the bytes, and the import gate is
  not cleared by an all-pass result
  (`docs/acceptance/LC-P4-PILOT-g2-3-material-checklist-2026-12-09.md`).
  Three paid real requests measured the ceiling: **6,089 cuts the answer**
  (6,558 measured tokens on the failed entry), **16,384 answers in 87.5 s**
  and the loop records a real suggestion (run `01a2596b…`); the workspace
  now carries `max_output_tokens: 16384` and `timeout_s: 300`
  (`docs/acceptance/LC-P4-PILOT-output-ceiling-measured-2026-12-09.md`).
  `approvals_spent` no longer counts the fallback's substitute entry, so a
  fallback run's account agrees with the ledger (§8), held by
  `test_a_real_runs_substitute_entry_does_not_read_as_an_approval_spent`.
  An independent agent session then walked G1-2..G1-4 and G2-3's trial
  half at the owner's direction
  (`docs/acceptance/LC-P4-PILOT-g1-agent-trial-2026-12-09.md`): G1-2's
  three columns and opinion location held on real data; **two interface
  gaps were measured** — the phase rail does not describe the current
  round (G1-3, it said apply/deliver completed beside a pending suggest),
  and the apply screen sends the **sample fixture's** material address, so
  a real round cannot be previewed, applied or exported from the interface
  (G1-4; the path completes through the product's own routes, four
  deliverables measured). The real suggestion was read back through the
  product and judged by the agent participant, with its two limits named
  (empty `evidence_refs`; the rewrite is 56 characters longer). The record
  is explicit that an agent's walk is not a person's usability judgement;
  **the owner signed the walk as the trial evidence on 2026-12-09**
  (section 8 of the record), with the two interface gaps signed as open
  findings rather than passed steps. **The batch merged as `5c8f5f8c`**
  (PR #256: 26 pass, 1 skipping, 0 fail); the witness ledger from
  `63c9f3b0` reports one added and none lost.
- **G1-3 and G1-4 are fixed and merged** (2026-12-09, PR #257 ->
  `3e2497e7`): the phase rail reads the round's own opinion rows and its
  applied fact instead of the workspace-wide plan steps, and the
  preview/apply/export bodies carry the round's own material address via a
  new `GET /review/round`; the interface walk on a workspace copy completed
  preview, apply and export with four deliverables, and the witnesses are
  mutation-checked (walk and boundaries in
  `docs/acceptance/LC-P4-PILOT-g1-3-g1-4-2026-12-09.md`). The round also
  moved 23 anchors across 18 documents and two external-path ledger
  entries, repaired from the witnesses' own readings. Witness ledger
  `5c8f5f8c` -> `3e2497e7`: one added, none lost.
- **B-1 is resolved for the annotated derivative, and the owner's
  re-signature is landed** (2026-12-09, PR #258 -> `a82778b9`): the
  checklist carries an explicitly marked annotated-derivative provision,
  `pilot_desensitisation_check.py` reads it with `--derivative-of`, and
  the derivative's signed result now records B-1 `pass` under it — five
  comments, the non-comment layer identical to the registered copy, every
  author a role label, five of five anchored, no risk-shaped body
  strings; the registered copy keeps the original 0=0 rule. Six new
  witnesses with five mutation checks (witness ledger `3e2497e7` ->
  `a82778b9`: seven added, none lost). The round also moved one checklist
  anchor and one ledger entry, repaired from the witnesses' readings.
- **The gate skeleton carries the owner's signature as a dated note**
  (2026-12-09): the owner accepted the agent walk as the trial evidence for
  G1-2..G1-4, the participant recorded as an agent session and G1-4's
  student-participant condition stated as not met literally. The verdict
  lines and the slots' cells stay PENDING — the skeleton writes no result,
  and its guards hold that open. G2-3's record carries the matching
  pointer. **Landed as `826337da`** (PR #259, with the packaged
  rebuild and the apply note fix); the witness ledger from
  `a82778b9` reports none lost.
- **The packaged export was re-tested, and PR #260 landed it** (2026-12-09,
  `31a9560e`): the installed package was taken through apply and the four
  export controls; the two drafts' bytes are identical to the G1-4
  record's digests, the response table and quality report carry the same
  sizes with new digests because the walk re-applied the round, and both
  drafts' download names are `published.bin` (measured, not fixed).
  Witness ledger `826337da` -> `31a9560e`: none lost.
- **The delivery centre's exports are named by kind, and PR #261 landed it**
  (2026-12-09, `5c9b0e23`): `marked.bin`, `clean.bin`,
  `response_table.md`, `quality_report.md`, with a mutation-checked
  witness and the record's walk workspace in the ledger. Witness ledger
  `31a9560e` -> `5c9b0e23`: none lost.
- **The installer was rebuilt with the export names, and #262 landed it**
  (2026-12-09, `8c1d590a`): `packaged-ui-20261209c` installed, the four
  exports re-read as `marked.bin` / `clean.bin` / `response_table.md` /
  `quality_report.md`; the 2026-12-09b installation was replaced in place
  and its ledger entry reads absent. Witness ledger `5c9b0e23` ->
  `8c1d590a`: none lost.
- **The product surface is polished** (2026-12-12, PR #284 -> `c52be9d2`):
  motion, the top bar and the header's address. The motion scale is the
  tokens' own — three durations (120 / 220 / 280 ms), three easings, a 0.97
  press and an 8 px rise — applied by the new `web/src/styles/motion.css`,
  with `useExit` keeping an exiting overlay mounted for 220 ms under
  `data-leaving`, `motionState` applying the preference before the first
  frame, and the reduced arm folding to one frame. The top bar is the
  product's: the five default menus are replaced by the product menu (about
  and quit, a view menu, a window menu; Force Reload and Developer Tools
  exist only in dev builds), and the status strip names states only and
  hides itself when connected — the bridge exposes `dev()` and no URL.
  Measured on the merged tree: 705 web tests, 205 shell tests and 698
  Python tree witnesses, with typecheck, lint, format and build clean; the
  record is `docs/acceptance/product-polish-2026-12-12.md`, and its
  not-verified section names the real window's menu bar, a packaged build,
  both-theme screenshots, the rehearsals (the connected strip's visibility
  would need a look) and the prototype's easing numbers (it declares no
  transitions). **Answered 2026-12-14:** PR #300 -> `3ae0bb7f` measured the
  real window's menu and the packaged build, and PR #305 -> `d23ee1a6` hides
  the connected strip on screen; the both-theme screenshots are #286's and
  #287's addenda.
- **The delivery centre is rebuilt to the redesign draft** (2026-12-12, PR
  #283 -> `dff7c152`): the apply screen now draws the draft — the
  data-source strip at the top, the phase-5/6 eyebrow above the title, a
  two-column body (the changes on the left, the deliverables and quality
  checks on the right), per-change cards with the decision and source
  badges, and deliverable cards with icons, a use and a state badge; a
  count of zero is drawn as the empty state rather than a list with nothing
  in it. The five suite failures the rebuild caused — three unstyled
  classes, three spacings and two font sizes off the scale, and the strip
  tests reading the wrong node — are fixed in the same commit. The record
  is `docs/acceptance/delivery-center-rebuild-2026-12-12.md`: 696 web tests
  and the build chain green, and no screenshots of the rebuilt screen (that
  session's preview harness would not drive), so its evidence is the suite
  and the DOM, not images.
- **The installer was walked through upgrade, uninstall, a graceful quit
  and a reinstall** (2026-12-12, PR #282 -> `399c7bd7`): `LabCairn Setup
  0.1.0.exe`, 233,906,519 B, sha256 `f5847a0a...b319dbd`. An in-place
  upgrade of the 2026-12-11 install (69 s, 2,964 -> 2,951 files), a silent
  uninstall (57 s; the install directory, both shortcuts and the per-user
  uninstall key removed, `%APPDATA%\@labcairn`'s 40 MB kept), a reinstall
  over the same bytes, and a graceful quit through the page's own close
  path (zero processes one second later, the store's integrity check ok).
  The applied state in the light theme is captured. Not verified (record
  section 7): the applied round wrote zero changes, the screenshots were
  not read back as images, the installer is unsigned so SmartScreen was not
  exercised, one machine, one user and one Windows build were walked, and
  no elevated per-machine install was tried. The record is
  `docs/acceptance/packaged-ui-2026-12-12.md`.
- **The registry's third request was answered through the Magpie gateway**
  (2026-12-12, PR #281 -> `e759f056`): after the MiniMax provider refused
  twice with `provider_quota`, the owner authorised a model from the local
  Magpie gateway. The gateway was registered as `magpie-gateway`
  (`mythos-magpie-9615671794`); its first send was refused
  `consent_destination_not_granted` with 0 requests because the service
  held a stale grant, and the approval stayed unspent; after the service
  was restarted the same approval was spent once — one request, 65.359 s,
  294 estimated tokens and 0 measured, one suggestion recorded (462
  characters, sha256 `2e8da308...ae6de0`), stop reason `request_budget`.
  What remains unverified: the MiniMax provider itself, measured provider
  usage (none was reported) and a production gateway — the walk used the
  local proxy. The record is
  `docs/acceptance/model-registry-real-service-2026-12-12.md`, section 10.
- **The registry's second request was refused, and the refusal is
  recorded** (2026-12-12, PR #280 -> `3717e2f8`): the second attempt
  minted its own approval and sent exactly one real request through the
  registry-driven route (registry id `minimax-m3.1-flash`, provider model
  `MiniMax-M3.1-Flash`); the provider refused `provider_quota` (request
  0.359 s, run 0.533708 s, 160 estimated tokens and 0 measured, no
  suggestion recorded, stop reason `consecutive_failures`). The approval is
  spent and there was no retry; the record's section 9 carries the table.
- **The operator-side Skill curation runbook is written**
  (2026-12-14, PR #296 -> `e8b721ab`): the five stations the owner asked for
  — collect the marked-up papers and the roster, record the mentor's consent,
  distil, verify, publish — written against the product as it stands, with
  every station saying which tool exists today and which is still to build:
  an operator ingestion path (O1), a consent table and route (O2), a draft
  state (O3), a machine comparison of two details (O4), a version history
  (O5) and a checker for the batch record (O6). The service has no draft
  state, so the runbook's staging pass is what keeps the owner's
  verify-before-publish order. Documentation only — no product code and no
  test change; the external-path ledger gains the two
  `E:/labcairn-local` sites the runbook names. **Answered 2026-12-15:**
  O1, O2 and O3 landed in PR #321 -> `a5a91421`; O4 and O6 in PR #320 ->
  `6c1eda24`; O5 remains open. (2026-12-15: O5's frontend landed as PR
  #324 -> `2f7af226` and its backend was served by PR #328 ->
  `fde9dc29`; 2026-12-16: the live read and the fallback's removal
  followed as PR #333 -> `f327de2d`.) The record is
  `docs/plans/skill-curation-runbook-2026-12-14.md`. **The same pull request
  repaired the anchor #295's squash merge broke**: `.github/ci-shards.json`
  had been anchored at PR #295's branch head, a revision the squash merge did
  not keep, and seven shards went red on every pull request; the anchor now
  names `2bf9335f`, whose `src/` and `tests/` trees are byte-identical to the
  branch head's — the four differing files are the ones that record the
  measurement. `tests/test_record_citations.py` still fails locally on
  citations this object store cannot reach; the new file is not among its
  findings.
- **The Skills author fields are served on the list and the detail**
  (2026-12-14, PR #295 -> `2bf9335f`): `SkillSummary` — and so
  `SkillDetail` — carry `distilled_by` (the row's own column) and
  `distilled_by_display_name`, read from the deployment's accounts store
  through a read-only `ApplicationContext.accounts` session, because a
  hosted organization's store is a different database from `accounts.db`;
  local-first mode reuses its own session instead. An id that names no
  account is sent with an empty display name, which `scope.ts` still draws
  as the member's own. Witnesses: the list, the detail and the archive name
  the author; a context without an accounts store answers an empty name; a
  hosted tenant row crosses the two files and arrives with its author's
  display name (the ledger `4e476cc4` -> `2bf9335f`: 3 added, none lost). The
  shard costs were re-measured from run 49134210727, where
  `tests/test_hosted_isolation.py` had outgrown the partition's slack; the
  totals moved -13.7% and the commit says that is the runner's shape, not the
  tree's. `web/src/api/generated.ts` was regenerated, and the Han registry
  was re-pinned. The record's "served since 2026-12-13" note is
  `docs/acceptance/skills-organization-shared-frontend-2026-12-14.md` §3. The
  pull request's checks settled at 26 pass, 1 skip.
- **The app's distillation surface is gone, and the skill download is in**
  (2026-12-13, PR #294 -> `4e476cc4`): the owner's same-day amendment that
  user-facing distillation is closed for the initial trial removes the distil
  dialog, the sidebar's `+`, the provider's dialog state and `distilSkill`,
  its 16 `distil.*` keys and the stylesheet rules; the library's surfaces
  now offer no way to create a style. The detail sheet's footer gains
  **Download** on an active skill, built against a documented contract
  (`web/src/skills/download.ts`) that names the route, the
  `labcairn.skill/1` format and the service's own filename. Every
  selection path (`PUT /review/round/skill` from the sidebar, the sheet, the
  upload card, the composer and the review desk) is untouched. Measured:
  web 722 passed in 67 files, typecheck, lint, format and build clean; the
  Han total moved `strings.ts` 7856 -> 7704 and the run registry was
  re-pinned; the ui-spec's three moved anchors were repaired from the
  witness's reading. What remains unverified: no browser screenshot, and the
  **service has no download route** — the contract is a design the page is
  tested against, and a backend card owns it. **Answered 2026-12-14:**
  PR #297 -> `b994bacb` serves `GET /skills/{skill_id}/download`, and PR
  #304 -> `5a23ae33` moves the path into `web/src/api/paths.ts`. The record
  is `docs/acceptance/skills-library-download-2026-12-13.md`. **PR #293,
  the consent-gate frontend that would have preceded this, was withdrawn
  unmerged and nothing builds on it.**
- **The Skills library draws the organization-shared scope** (2026-12-14,
  PR #292 -> `0dec389b`): the front end only. `web/src/skills/scope.ts` names
  the author contract the backend card must fill and the one rule that reads
  a row's scope; the sidebar states the sharing rule once and names a
  teammate on a row that carries their author; the picker groups its rows
  under *my distillations* and *shared in the organization* and says which
  scope is empty when only one is drawn; the detail sheet names a
  teammate's style and says it may be used. A row the service did not
  attribute reads as the member's own, never a guessed name — which is the
  answer that held until #295 served the fields. Measured: web 723 passed in
  67 files, typecheck, lint (0 errors), format and build clean; the Han
  accounting re-pinned (`strings.ts` +96, `fakeApi.ts` +4) and the ui-spec's
  `fakeApi.ts:2483 -> 2547` anchor repaired; four mutation checks went red
  each on its named witness. What remains unverified at the record: the
  service sent no author (closed by #295), a second organization, and a
  browser screenshot. The record is
  `docs/acceptance/skills-organization-shared-frontend-2026-12-14.md`.
- **The home workbench draws its own frame** (2026-12-13, PR #291 ->
  `aee1e745`): `#/` joins `SCREENS` and `SCREEN_HASHES`, is the empty hash
  as well, and the page opens on it; `Workbench.tsx` draws the home without
  the revision frame's top bar, six-phase rail or record sheet, with the
  settings opening from the sidebar's foot. The screens a project is entered
  into keep the revision frame, and `#/manuscripts` draws the same home body
  under it. The owner's page walk found the settings row floating mid-column — the
  screen wrapper had no height, so the home's `height: 100%` resolved
  against its content — and `.workbench__screen` declares `height: 100%` /
  `min-height: 0` now, with a witness that reads the rule. Measured: web 713
  passed in 66 files, typecheck, lint (0 errors), format and build clean;
  the page, built and served, shows `#/` without `.top-bar` or a phase rail
  and `#/review` with both, the rail 742 px in a 742 px window and 272 px
  wide, the settings row's bottom edge at 726 px; three mutation checks went red. The
  pull request's checks settled at 26 pass, 0 fail, 1 skip; the first run
  failed four legs for one cause — the record's closing sections were
  rewritten after its Han runs and total were registered — and the registry
  and total were re-pinned in the commit that made the edit. What remains
  unverified: the packaged shell, a real signed-in session, the keyboard
  path through the home's settings, and `#/manuscripts` on its own merits.
  The record is `docs/acceptance/home-own-frame-2026-12-14.md`.
- **The home workbench lands in the ChatGPT direction's palette**
  (2026-12-13, PR #290 -> `0bb1253e`): the front end of the direction the
  owner chose the same day. Every `--labcairn-*` and `--accounts-*` role
  takes the direction's values in both themes and the token names did not
  change, so no view's stylesheet was edited for it; the four light text
  colours the handoff gave below 4.5:1 were deepened along their own hue and
  the lowest dark reading is 5.04:1; the greeting and the three prompts are
  the prototype's; the empty workspace draws its own state with the import
  action as its one way in. The design record is
  `docs/design/home-workbench-2026-12-13.md`. Measured: web 707 passed in 65
  files, typecheck, lint (12 pre-existing `react-refresh` warnings), format
  and build clean, and the six Python guards 1088 passed; the nine new Han
  runs in `strings.ts` were registered as `product-vocabulary` and the total
  pinned at 7760. The screens were read by eye from six screenshots outside
  the repository at 1191 x 742, both themes. The first CI run failed the
  shard legs and two jobs for one cause — the two records the commit added
  carried Chinese the registries had not measured, because the measurement
  was taken before they were added to the index — which the record names as
  a mistake the local run should have caught. What remains unverified: a
  real conversation's composer reply, which the service defers. **Answered
  2026-12-14:** PR #308 -> `51abb4cc` answers the turn and PR #312 ->
  `89c5a6c9` draws it under the composer; what stays unverified is a real
  model request, because the shipping service wires no transport.
- **The owner's answers of 2026-12-13 are recorded, and the pilot gate is
  closed as passed** (2026-12-13, PR #289 -> `3dd5273d`): the answers were
  given in the session's decision dialogs and cover the pilot verdict, the
  home design and the hosted policy, and the plan's §4 questions 5–9 are
  answered in place (`docs/plans/PHASE_5-hosted-platform-and-skills.md`).
  **The P4-G1 gate is passed**, with the 2026-12-09 signed agent walk as the
  trial evidence for G1-2..G1-4 and **G1-4's student-participant condition
  recorded as not met literally** — the participant was an agent session, as
  the trial record says; the verdict is a dated note in
  `P4-G1-G4-record-skeleton.md` and the skeleton's slots keep their measured
  cells. The other answers: Q5 the per-organization SQLite store under
  `LABCAIRN_HOSTED_ROOT` stands, with daily backups and 30-day retention; Q6
  invite codes expire in 7 days, grant the member role on join and are
  revocable; Q7 a Skill is shared within its organization and not public,
  and members may select each other's styles; Q8 the mentor's consent is
  required and recorded before the style is distilled; Q9 the first models
  are service-configured, the official API keys replace them later and the
  Magpie gateway is dropped at that point, and deployment and branch
  protection both proceed with the owner supplying the domain and SMTP
  parameters and adding the four shard legs to GitHub's protection. The
  home workbench takes the ChatGPT direction over the blue-pencil one. The
  Skills answer was **amended the same day**: user-facing distillation is
  closed for the initial trial, which #294 implements. The record is
  `docs/acceptance/owner-decisions-2026-12-13.md`, and it states that it
  implements none of the answers.
- **The top bar's last button is the light/dark switch** (2026-12-13, PR
  #288 -> `351668b7`): the owner reported that the bar's last button and the
  home rail's settings row both opened settings and that the button read as a
  theme toggle. The cause was an icon/behaviour mismatch — the button was
  the settings entry, drawn with a cog whose shape reads as a sun — and the
  owner's decision makes it the theme switch: sun while the page is dark,
  moon while it is light, writing the same stored preference the popover's
  theme row writes. Settings stay on the home rail's bottom-left row only,
  and the workbench screens draw no rail, so the popover is not reachable
  from them; the record states that narrowing so it is not silent. The
  ui-spec says the same (§3.1, the migration table, the sketch's theme glyph) and the
  three moved anchors were repaired from the witness's own reading.
  Measured: web 705 passed in 65 files, typecheck, lint, format and build
  clean; the Han accounting gained the record's ten runs and 1012 Python
  witnesses passed in the four guards. What remains unverified: no packaged
  build, no real window and no screenshot of the toggle. The record is
  `docs/acceptance/top-bar-theme-toggle-2026-12-13.md`.
- **The product polish record's web surfaces are photographed** (2026-12-13,
  PR #287 -> `872d9c70`): the record said screenshots in both themes were
  not taken; the addendum photographs the home/workbench in dark and light
  and the settings overlay in light, from the merged `main` build at
  `6110a9b5`, served over the scratch workspace at a 1200 x 800 viewport,
  as three 640 x 426 JPEGs outside the repository. What a browser render
  cannot show stays unverified: the native menu bar, the preload status
  strip, and motion, which is animation state. Nothing here is a shot of the
  packaged app. Section 7 corrects section 6's ledger note, and
  `docs/ci/external-paths.json` gains the three paths the addendum names.
- **The delivery centre's rebuilt screen is photographed** (2026-12-13, PR
  #286 -> `6110a9b5`): the rebuild record said no screenshots were produced;
  the addendum captures the rebuilt and pre-rebuild screens, each in light
  and dark, from the two builds' own `web/dist` over one scratch workspace,
  and publishes a comparison page on this machine's artifact service. They
  are pane-sized JPEGs at two widths (454 px and 800 px), not the 1200 x 800
  PNGs the record suggested, so the pair compares structure and wording and
  not pixel geometry; they were not taken through the dev server, and
  nothing here is a shot of the packaged app. The external-path ledger gains
  the directory and file the addendum names.
- **The shard costs were re-measured after #278** (2026-12-12, PR #279 ->
  `dc33fcd9`): the measurement is run 48954377971, the push run on main
  after the merge; the anchor is `286d2c4a`, the four hosted test files
  carry runner costs, and the partition was rebuilt — five-class totals
  1649.7 s on Ubuntu and 3458.7 s on Windows, wall clocks 432.4 s and
  206.2 s — with `security_listing_canonical` moved to a protected leg on
  each platform, the together group reunited and the ratios at 1.001 on
  Windows and 1.003 on Ubuntu. `make_ci_shards --check` passes for all 288
  files and the shard witnesses read 56 passed.
- **The hosted mode has physical organization stores** (2026-12-12, PR #278
  -> `286d2c4a`): a hosted root holds one SQLite store per organization,
  created and migrated on first use; every tenant route resolves its store
  from the signed-in account's organization, never from a parameter, and two
  organizations cannot read each other's projects or conversations
  (witnesses, mutation-checked). `labcairn hosted adopt` copies a local
  workspace into the hosted root with count and digest checks, conflict
  refusals and a safe re-run. Networking is environment-driven
  (`LABCAIRN_HOSTED_ROOT` / `LABCAIRN_DOMAIN` / `LABCAIRN_TLS_MODE` /
  `LABCAIRN_ALLOWED_ORIGINS`) with startup validation; hosted cookies are
  `Secure` / `HttpOnly` / `SameSite=Strict`; the local single-workspace mode
  is unchanged. Deferred: the richer multi-project home, hosted claim
  extraction (`claim_extraction_no_provider`) and the real deployment.
  **Answered 2026-12-14:** the multi-project home is designed (PR #307 ->
  `79c62d0f`) and its frontend half has landed — the cards grouped under a
  per-workspace heading (PR #315 -> `27b5eba9`) — while the `GET /workspaces`
  route it reads is still unserved. **Answered 2026-12-15:** the seam is
  built with its configuration point (PR #316 -> `8ac171c9`) and
  `GET /workspaces` is served (PR #319 -> `68a9eea9`).
  Witness ledger `46227028` -> `286d2c4a`: 35 added, none lost. The shard
  costs are re-measured from the main run after this merge.
- **The model registry was walked on a live service** (2026-12-12, PR #277
  -> `46227028`): `GET /models` served the five agreed fields with no base URL
  or key; the picker read it by display name with availability; two turns on
  one model left one conversation registration, a switch added one row and
  moved the current pointer, and an unknown or unavailable id was refused
  (`registry_model_*`) without writing; one real request under the owner's
  authorisation returned `provider_quota` — no reply, not retried (0.743 s,
  160 estimated tokens). **A successful model answer is still unverified.**
  Witness ledger `f58a14db` -> `46227028`: none lost. **Answered 2026-12-12:**
  the next day's Magpie-gateway walk (PR #281 -> `e759f056`, the entry
  below) spent one approval on one request and recorded a suggestion; what
  stays unverified there is the MiniMax provider itself, measured provider
  usage and a production gateway.
- **The model registry is served, and `model_id` is honoured** (2026-12-11,
  PR #275 -> `5b63de95`): `models.json` beside `providers.json` (keys in the
  credential files outside the repository), `GET /models` with the five agreed
  fields and no base URL or key, the three routes resolving `model_id` with
  `registry_model_not_registered` / `registry_model_unavailable`, the
  suggestion transport built per resolved model, and the owner's decision
  that a conversation registers each model once (migration 0042,
  `conversation_model_registrations`). The first CI runs' fixes: the README's
  mypy import (`TaskGoal` from `runtime.lifecycle`), the threat model's mkdir
  line range, the `MODEL_` namespace collision (renamed with the `REGISTRY_`
  prefix), and the shard costs re-measured from the branch run with the
  `together` group repaired. Witness ledger `6824e633` -> `5b63de95`: 23
  added, none lost. The shard costs are re-measured again from the main run
  after this merge.
- **A model is chosen by display name** (2026-12-11, PR #274 -> `6824e633`):
  the frontend half of Phase 5.3 — the home composer's model chip and the
  settings' model row list the registry's models by display name with
  availability states, and no field anywhere accepts a URL or a key; the
  three request bodies carry `model_id`. The contract is
  `web/src/models/contract.ts` and the fixtures answer it; the service's
  `/models` route is the backend card's job. **Answered 2026-12-11:** PR
  #275 -> `5b63de95` (the entry above) serves it. The Han totals were re-pinned
  (`strings.ts` 7669 -> 7700), and the first CI run's nine drifted ui-spec
  anchors were re-anchored in `e4ea89ee`. Witness ledger `555e2f70` ->
  `6824e633`: none lost. The shard costs are re-measured from the main run
  after this merge.
- **The CLI's task id is parsed where the context is bound** (2026-12-11,
  PR #272 -> `77fec79d`): `parse_task_id` (a UUIDv7) in `core/ids.py`, and
  `bind_workspace` parses the configuration's string before binding, so a
  stored approval can be spent through a CLI-built context instead of
  refusing every one with `task_scope_mismatch`. The new refusal site joins
  the CLI's ledger (20 sites) with its own witness, mutation-checked. The
  first CI run's refusal-enumeration drift was repaired in `b06c394b` by
  quoting the exclusive phrase ` could not be bound: ` in the old witness.
  Witness ledger `6bc6820d` -> `77fec79d`: 2 added, none lost.
- **The desk's suggestion carries the selected Skill's style** (2026-12-11,
  PR #271 -> `6bc6820d`): the suggestion prompt and the approval digest carry
  the round-selected Skill's count lines, resolved from the signed-in
  organization through `read_round_skill`; three new witnesses. One real
  request under the owner's authorisation: run
  `run-skill-style-verification-4`, `MiniMax-M3.1-Flash`, answered on the
  first attempt in 49.531 s, 322 estimated tokens (the provider reported no
  usage), one suggestion stored. The record names a defect found en route:
  the CLI-built context carries its task id as a string while approvals
  store UUIDs, so stored approvals refuse with `task_scope_mismatch`; a fix
  card is open. Witness ledger `729724ba` -> `6bc6820d`: 3 added, none
  lost. The shard costs are re-measured from the main run after this merge.
- **The Skills library was walked on the real service, and the rebuilt
  installer was walked** (2026-12-11, PR #269 -> `18a96661`): 13 real HTTP
  exchanges through the running app against a scratch workspace (schema
  0041; the live pilot store untouched), the anonymous read refused with
  401, eight screenshots; the installer rebuilt (233,970,828 B, sha256
  `6070ea67…`) and installed at `packaged-ui-20261211`, walked in light and
  dark with four deliverables and six quality checks. The screenshots stay
  outside the tree (`E:/labcairn-local/acceptance-shots-20261211/`), as the
  binary witness requires. Witness ledger `309bdba6` -> `18a96661`: none
  lost. The shard costs stand at `309bdba6` — no test file changed.
- **The Skills library's interface landed in the home** (2026-12-11, PR #268
  -> `309bdba6`): the nine states in the current shell (light and dark), the
  home rail with the prototype's content, the home's project cards, the
  import screen and the review desk aligned with the design, and the review
  desk reading the round's own data with the outline folded
  (`ManuscriptListView` removed). The Han totals were re-pinned
  (`strings.ts` 6864 -> 7669; runs 1196 -> 1360), and the first CI run's ten
  dangling status anchors were re-anchored in `b176e152`. Witness ledger
  `6b34f839` -> `309bdba6`: none lost; the new witnesses are web tests.
  The shard costs are re-measured from the main run after this merge.
- **The Skills library's backend landed, and the web contract is wired**
  (2026-12-10, PR #266 -> `6b34f839`): migration 0041's six tables, the
  closed-vocabulary distillation, six routes, the round reads' `skill_id`
  and the conversation send's `agent_prompt`; the regenerated
  `generated.ts` and its fixtures; the owner's four decisions of the day
  implemented. The first CI run found nine red legs (gate-class
  registrations, the capability table, the store-reader allowlist, a
  first-import cycle, a zero-default, the external-path ledger,
  twenty-three status anchors and the five-class totals); all repaired in
  `48da91e9` and recorded in the backend record's section 7. Witness
  ledger `b377b442` -> `6b34f839`: 42 added, none lost. The shard costs
  are re-measured from the main run after this merge.
- **The Skills library's interface is designed, and the backend is a plan**
  (2026-12-10, PR #265 -> `b377b442`): the specification with nine
  interface states in the home design's language, the service contract,
  and section 10's backend plan (`docs/design/skills-library-2026-12-10.md`),
  the round's record (`docs/acceptance/skills-library-2026-12-10.md`), and
  the prototype's four paths registered in the external-path ledger. The
  backend drafts were taken out of the tree under the frontend-first rule
  and kept outside it. No code, migration or `web/src` change. Witness
  ledger `ea97515b` -> `b377b442`: none lost.
- **The account system landed** (2026-12-10, PR #264 -> `ea97515b`):
  organizations, self-serve sign-up that creates account + organization,
  invite codes, email verification codes over SMTP, scrypt passwords, the
  2-hour/30-day sessions, the redrawn Chinese account UI and migration
  0040. The shard costs were re-measured on the merge run and the three
  cost documents carried. Witness ledger `9d6a0427` -> `ea97515b`:
  twenty added, none lost.
- **The networking round landed** (2026-12-10, PR #263 -> `9d6a0427`):
  the home workbench's backend reads and conversations (migration 0039),
  the locality copy removed from the interface, the connection-configuration
  spec, and the shard costs re-measured at `41c5dc8d` with the three cost
  documents carried to the new table. Witness ledger `8c1d590a` ->
  `9d6a0427`: twelve added, none lost.
- **The output ceiling is set, and `doctor` prints it or says none is**
  (2026-12-08, after the G2-3 record). Both pilot workspaces'
  `providers.json` name `"max_output_tokens": 6089` — the figure
  `LC-P4-PILOT-providers-config.md` §6 gives, read back as `6089` through
  `load_providers_config`, so the adapter sends `max_tokens` instead of
  letting the provider's default decide. The product gap is closed too:
  `doctor` printed nothing about the ceiling, so a workspace with none was
  indistinguishable from a report that does not carry ceilings. It now
  prints `output ceiling: 6089 tokens` or `output ceiling: none set, the
  provider's default decides`, watched by two witnesses in
  `tests/test_cli_init_doctor.py` (JSON and prose), both mutation-checked.
  **Not claimed:** no request has gone out under the new ceiling, so
  whether 6,089 is enough for this endpoint is still the precedent's
  reading.
- **The two shard defects are fixed in the tree, and the table is the
  runner's** (`docs/acceptance/ci-shard-anchor-and-balance-2026-12-08.md`).
  `.github/ci-shards.json` anchors at `184c9f63…` (run `48012979254`, the
  eight-leg run on `main`), so `test_the_costs_were_measured_on_an_ancestor_of_this_tree`
  passes. Re-measuring turned `test_the_shards_are_balanced` red on four
  ubuntu files in unprotected legs on both platforms, which the coverage
  rule must refuse to move and the witness asked to move anyway;
  `make_ci_shards.py` gained a `_swap` pass that exchanges two single files
  between the slowest and shortest leg without changing either file's
  protection status, and eight ubuntu legs now sit at 204.79 s with zero
  violations. The pass has its own witness
  (`test_the_swap_pass_closes_a_balance_the_coverage_rule_would_refuse`,
  mutation-checked). The three documents that print the costs
  (`.github/CI.md`, `.github/workflows/python.yml`,
  `docs/plans/LC-P1-13-evaluation-ci.md`) carry the new anchor and totals —
  offline five-class total 1638.2 s on ubuntu. **Committed as `88162158` and
  pushed to `g2-3-record-and-shard-swap`**, not to `main` (branch protection
  refused the direct push and asked for the 17 checks); no pull request is
  open, so no run has started. The shard table is a runner measurement that
  the next run on a changed tree re-measures.
- **The UI is complete by its own plan.** ui-spec §11's nine steps are all
  in `web/src` — router, top bar, the two overlays, the four screens, the
  outline, the U-key undo, the per-change preview, the multi-source
  workspace — and `web/src` measures 143 files, 32 with Han, 6,487 Han
  characters. **This paragraph read "and absent from every installer"
  until the bullet below landed; the measurement it rested on is kept
  there rather than deleted.** The reading was: the newest installer at
  that moment, `native-surface-20261205`, carried a `resources/web-dist`
  with 0 Han characters and none of `top-bar`, `settings` or
  `#/manuscripts`, and the checkout's own `web/dist` was from 2026-12-06
  15:29 — before the outline, the multi-source workspace and the
  suggestion grounds landed.
- **The interface now has an installer**
  (`docs/acceptance/packaged-ui-2026-12-08.md`). The package at
  `E:\labcairn-local\dist\packaged-ui-20261208\LabCairn Setup 0.1.0.exe`
  (sha256 `39156c7d…`, 354,578,387 B, built from the clean tree at
  `012cae0b`) carries a `resources/web-dist` byte-identical to the tree's
  `web/dist`: **5,925 Han characters**, `top-bar` 7, `settings` 32,
  `#/manuscripts` 1, `outline` 10. Installed and launched, its window
  rendered the import, manuscript and review screens against a live service
  at `http://127.0.0.1:55873`. Signed off only as far as that record goes:
  no screenshot, no graceful quit, no uninstall, and two routes not opened. This path was removed in the owner-approved 2026-12-31 cleanup.
- **The two gaps this entry opened with were closed before it was
  committed.** G1-1 was re-walked on the repaired tree, and the phase
  vocabulary question was measured and corrected: ui-spec §7.2 carries a
  dated note that the service writes `import`/`suggest`/`apply`/`export`,
  that `propose`/`validate`/`deliver` still have no writer, and that no
  phase on the rail reads any of the three — the rail reads `suggest`,
  `export`, the round's opinions and the round's decisions, so all six
  phases can complete. **What is left is not code**: G1-2..G1-4 need a
  human trial, G2-3 needs one authorised real-model run, and the packaged
  build's unverified items (no screenshot, no graceful quit, no uninstall,
  two routes unopened) are listed in `packaged-ui-2026-12-08.md` §6.
- **The packaged build's four unverified items were then measured, and the
  measuring found a real interface defect.** §5a of the same record carries
  it: the delivery centre and the review desk drew their data-source notes
  in **English** (`Live data — …`, `Fixture data — …`, `… draws no
  measurement for it`), the status strip read `service at http://…`, and
  the window title was `local research workbench` — against the owner's
  2026-12-05 ruling that the interface is Chinese-primary. The tree was
  green because `strings.test.ts` reads `TEXT`, and those sentences were
  written into the screens' JSX. **They now come from the table**
  (`TEXT.apply.dataSource`, `TEXT.review.dataSource`), and
  `web/src/app/screenWords.test.ts` parses every shipped `.ts`/`.tsx` with
  the TypeScript compiler and reddens on four ASCII words with no Han in a
  JSX text node or a spoken attribute; restoring the old note reddens it
  and nothing else. The rebuilt installer is 354,578,951 B, sha256
  `4dd0ccd0…`, 6,149 Han in the bundle. The four steps are measured too: a
  screenshot (179,979 B, 2099×1322), a graceful quit that stops the child
  service on the shipped launch path, an install-over-install (3,065 files
  before and after), and an uninstall that keeps the per-user workspace and
  its digest. **What this does not do is judge the design**: G1-2 stays
  PENDING.
- **G3-1 closed, and closing it turned up a real gap in the ledger.** The
  record said the library holds no meeting text, so the slot was two of
  three. The owner pointed at the meeting records another project on this
  machine already keeps; one export was desensitised outside the checkout
  (`E:/labcairn-local/materials-library/meetings/prepare-274.py`: three
  speaker labels, eight name-shaped strings replaced, two containers at
  7,851 and 6,408 B with 1,523 Han each and no real name in either), then
  ingested through `POST /meeting/ingest` into a scratch copy of the
  re-walk store — **201 twice, 44 records each**, 44 paragraphs from the
  Markdown and 44 timestamped entries from the SRT, and searches returned
  hits carrying `record_index` and `timestamp_label 00:00:43,110`. Eight
  queries for the eight real names returned zero hits. **The ledger gap the
  exercise found**: `sources ingest` cannot hold either P4-MS kind —
  `to_text_row` (`src/labcairn/material/ingest.py:316`) has no branch for
  `PptxLocator` or `MeetingTextLocator`, and behind it the schema never
  widened (`sources.kind` still stops at `docx`, `source_texts.locator_kind`
  at `docx`; the last widening was `0009_docx_locator.py`). The two commands
  disagree about the same file: `task create` exits **3**
  (`material_incomplete`), `sources ingest` exits **0** with `failed 1` in
  its report. Both are in
  `docs/acceptance/P4-G3-multisource-exercises-2026-12-08.md` §2.3–§2.5, and
  the skeleton's G3-1 verdict now reads exercised for all three kinds.
- **The gap was then repaired, and the repair uncovered two more walls.**
  The owner's word was to fix it now. `0038_multisource_locators_in_the_ledger.py`
  adds six typed columns, widens both vocabularies and the five exhaustive
  shape checks, and `to_text_row` gained the two branches. Two things the
  migration alone did not fix: the meeting adapter sniffed the container
  from its **first line only**, so the real SRT (whose first line is `1`)
  came back as 44 paragraphs with every timestamp dropped; and 0038 widened
  `source_anchors`' key vocabulary to the two new kinds while
  `locator_from_key` stayed at five, so **the schema accepted an anchor the
  loader refused** — a row that writes and can never be read back. Both are
  fixed with witnesses and mutation checks (§2.4a, §2.4b). One regression
  the repair caused and then fixed: an ORM `session.add` names every mapped
  column, so the feedback chain's legacy-0022 witnesses failed with
  `no such column: pptx_slide`; `put_source_texts` now issues a core
  `insert` naming only the columns the row carries, and reverting it
  reddens exactly those five witnesses.
- **The full local suite found one red, and it was real**: prettier had five
  files to reformat (the new `screenWords.test.ts` and four view tests),
  which `test_readme_accuracy.py` caught by running `pnpm format:check`.
  Reformatted; the file then passes alone and the web suite is 607 green.
- **Then the suite found three more, and one of them was an assertion that
  was never holdable.** (a) The **read** path had the write path's defect:
  `texts_for` / `current_texts` / `text_at` selected every mapped column, so
  `sources addresses` died with `no such column: source_texts.pptx_slide` on
  the pilot's `0037` store. `_columns_a_store_holds` + `load_only` narrow the
  SELECT to what the store has; `tests/test_pilot_round_witness.py` went from
  6 failed to 9 passed. (b) `mypy --strict` covers **647 files** (tests and
  migrations included) — my earlier `mypy --strict src` was the wrong scope,
  and the full one found three errors, all now fixed. (c) The migration
  rehearsal's **byte-for-byte DDL assertion** failed at `0038` because
  SQLite emits constraint clauses in SQLAlchemy's iteration order, which
  moves with `PYTHONHASHSEED`: **two builds of `0034` in one process already
  differ in five tables' DDL text**. The assertion was only ever passing
  because `0035` rebuilds nothing but `events`. It now compares columns in
  order, the constraint **set**, and indexes — two mutations hold it (a
  downgrade that leaves `meeting_timestamp`, one that narrows the columns
  but not the vocabulary). The record is
  `docs/acceptance/P4-G3-multisource-exercises-2026-12-08.md` §2.4c.


## 2026-12-07 (the rule memory, and the template nobody recorded) — the corpora were real, the record was not

- **The material library is intact**: `E:/labcairn-local/materials-library/`,
  230 documents, four corpora and one byte-identical duplicate, mapped to
  `proj-pilot-1`..`4`. The chain holds ten paper projects.
- **The rule memory is intact too**: `E:/labcairn-local/pilot-ws/labcairn.db`
  holds **25 rules, every one confirmed**, each with a source row. The
  inventory is
  `docs/acceptance/rule-memory-and-skills-provenance-2026-12-07.md`.
- **One record was stale, and one document had no record at all.**
  `LC-P2-11-pilot-4-distillation.md` said 24 confirmed + 1 candidate; the
  owner confirmed that candidate on 2026-11-05 and no file noticed. The
  group's writing-skills template — digest, extraction and all — was named
  nowhere in the tree.
- **The measures are now written where the next session reads them**:
  `CLAUDE.md` has "Material and the rule memory", and the Phase 4 plan carries
  them as §14. A count from an external store names the store and the day it
  was measured, and is re-measured before it is quoted again.
- **The edit_scope coordinate fix landed** (`f0272aa0`): both suggestion
  sources, the served anchor and the deliverable's Location cell convert the
  reader's 0-based index to the seam's 1-based ordinal, each with a witness
  anchored past paragraph 0 and a mutation result in
  `docs/acceptance/edit-scope-anchor-coordinates-2026-12-07.md` §8.


## 2026-11-28 (three more cards, and the round on real material) — deadlines, encodings, and a remedy nobody can carry out

- **Three windows' work is merged**, and the review of it is
  `docs/acceptance/batch-24-review-2026-11-28.md`.
- **99 waits had no deadline**, across 47 files: 97 were given one through a
  shared helper, two are read-only and watched, and sixteen witnesses fail by
  hanging when the deadline is taken away ✓.
- **30 text pipes decoded a child's output with the host's code page** — the
  class that cost two whole-suite runs — and now every one says which
  encoding it decodes ✓. The two sweeps' witnesses caught **each other**:
  the encoding witness held the deadline sweep's own new file to the same
  rule ✓.
- **The pilot round, replayed on the tree as it stands**, behaved as designed
  on real material ✓ — the verify door ✓, the command line's drawing of the
  gate's verdict ✓, the report's refusal over a moved source ✓, both
  demonstrations ✓.
- **And it found a gap: the refusal names a remedy no surface can carry
  out.** Ingesting the material again works ✓; re-verifying or re-attesting
  does not ✓, because those transitions are illegal and nothing writes
  `extracted` as a transition ✓. So **a task whose material moved cannot
  produce a report again** ✓. The round's record asks the question rather
  than answering it ✓.
- **Three more cards are up**: give the surfaces a way to carry that remedy
  out ✓; make the project's own temp conventions and its external-path
  ledger agree ✓ (following `CLAUDE.md` exactly turns a witness red today);
  and say what it would cost to hold the tree's own scripts to the type
  checker it holds everything else to ✓.


## 2026-11-28 (two more cards, and the next three) — the refusals held, and the pipeline cannot carry the rules

- **Two windows' work is merged** (`9ef0fbe`, `810aae7`), and the review of
  it is `docs/acceptance/batch-23-review-2026-11-28.md`.
- **A writer outside the product was driven against the three refusals** —
  the model's, the store boundary's and the schema's. **All three held**, and
  they **do not add up to a closed door** ✓, which is what the record says
  now ✓.
- **The analysis pipeline cannot carry the ledger's rules as they stand** — a
  computed number cannot be anchored, so C1, C2 and C3 have nothing to read
  ✓. Option B's two sub-shapes are priced ✓, and **the option is still the
  owner's** ✓.
- **The verify door had falsified the threat model's own claim**: the model
  said no product module reaches for the ledger's verification write, and the
  layer's verify operation now does ✓. The claim is **inverted rather than
  deleted** ✓, and the document, its C14 row and the confirmation
  operation's own docstring say what is true ✓.
- **A window measured the wrong tree and said so.** The `.venv`'s editable
  install names the **main checkout**, so a bare `pytest` run imported the
  main tree: its first mutation check **mutated its worktree and came back
  green** ✓ — the repository's own trap in a different guise ✓. Every run now
  sets `PYTHONPATH` to the worktree's `src`, and its mutation script refuses
  to mutate anything outside it ✓.
- **Three more cards are up**: every child's output **says which encoding it
  is** (the class that cost two whole-suite runs), the **pilot round replayed
  on this tree**, and **the verify door priced for removal** — the price the
  options table is missing ✓.


## 2026-11-28 (the batch of three cards) — a verify door, a deadline, and a reviewer mode that can finish

- **Three windows' work is merged into the local `main`** (`fe52450`,
  `2e591c5`, `ab8f82d`, `edd5197`, `7c138f9`), and the review of it is
  `docs/acceptance/batch-22-review-2026-11-28.md`.
- **The verify door.** `verify_claim` in the application layer calls the
  store's only writer with the check the caller names; `task claim-verify
  --check c1|c2|c3` and `POST /records/{id}/verify` are its surfaces. A
  pass moves the record to `verified_by_rule` and the verdict is in its
  log; a check that does not pass is committed to the log and refused with
  what the rule found, **and the status does not move**. The static witness
  that watched the gap is **inverted** into four arms that watch the door's
  presence instead ✓ — and twelve mutations turn the new witnesses red,
  twelve times ✓.
- **The drill tests' wait has a deadline** — 120 seconds, and the injector
  fires on the write it names. The two drill files went from **603.91 s** and
  **1204.83 s** to **29.03 s** and **24.41 s** ✓.
- **The reviewer mode can finish.** The whole-suite command's timeout rests
  on the runner's own measurement now (**10119.7 s** on Windows, 42% of
  margin), and the clone tree's interpreter is pinned to UTF-8 mode, which
  removed a second ceiling the first measurement found ✓. Its records follow
  the run in flight ✓.
- **The shard costs are owed to a runner, and that is the design.** The
  drill fix moved two heavy files, so the shard-cost witness is red until a
  runner re-measures ✓. **A prediction the re-measurement settles**: the
  heaviest ubuntu file is the drill file the fix touches (1209.0 s in a shard
  whose other five carry 596–605 s), so the partition's imbalance factor
  **2.028** should go with it.
- **What is still the owner's:** the merge of #225 — **its CI is green** —
  the host-side purge request, and the second decision the verify door
  makes possible: which claims deserve a rule's pass.


## 2026-11-28 (later still) - the batch is audited, and three cards are up

- **The batch is audited against the checklist** (`docs/acceptance/batch-21-review-2026-11-28.md`),
  and the two gaps the earlier review named are **closed**: the acceptance
  records' cited hashes now have a witness, and the command line draws the
  gate's verdict. The witness ledger across the delivery's whole range
  reports **no lost witness** — 4289 test functions before, 4410 after.
- **Three cards are up**, each with its own files and no overlap between
  them: **a deadline for the drill tests' wait helper** (the flake that has
  cost two windows a whole-suite run), **a reviewer mode that can finish**
  (the clone's serial suite costs 10120 s against the walk's own 5400 s
  timeout, so the deliverable's full form cannot run at all), and **a verify
  surface** — option A of the unreachable-status record, which the owner
  chooses by starting it.
- **The `main`-history rewrite is deliberately not a card yet.** The owner
  split it off as a batch of its own, and it re-points citations in many
  files — which would collide with the card above that edits the same
  records. It goes up after this delivery lands.


## 2026-11-28 (later still) - three cards answered, and the records' citations got a witness

- **Three cards the owner started. Two answered, and both are merged into the
  local `main`; the third was killed by the provider's daily limit, and its
  work was picked up here.**
- **The status the product cannot reach, measured.** `store.advance` is the
  only writer of `verified_by_rule`, and **nothing in `src/` calls it** — the
  six surfaces produce `planned`, `extracted` and `user_attested`, and the
  reachable state machine is **three states wide** (`conflicted`,
  `unsupported` and every fallback belong to `advance` too). The record
  carries the three options with their costs and **does not choose for the
  owner**; the witness (`tests/test_surface_status_reach.py`) reads `src/`
  with an AST, so the gap is watched rather than described.
- **The gate's verdict where a reader can see it.** `labcairn task report`
  now prints the records the evidence gate judged **and the ones it did not
  judge at all**, so the command line says what the refusal was about.
  Seven witnesses and an acceptance record.
- **A witness for the citations the records make.** The delivery-line
  rewrite re-pointed seventy-two citations in eighteen files with a script of
  its own, and **nothing in the tree could tell a right commit from a wrong
  one** — both are ancestors of a branch. `tests/test_record_citations.py`
  is that witness, and it **found what the rewrite missed**: the record the
  status-reach batch wrote cites the commit that batch started from under the
  name the rewrite gave it, and no document said so. The citation is
  re-pointed, and the record says the hash moved. **Its own acceptance
  record** (`docs/acceptance/record-citations-witness-2026-11-28.md`) says
  what it reads, which token shapes it judges, and the eight declared
  absences with the reason each one is gone.
- **The provider's daily limit took the third card.** That session's own
  transcript says it had run 113 turns when it was rejected with HTTP 429
  (`daily_usage_exceeded`, resets 2026-11-28 00:00 UTC). It left one file
  uncommitted; the work here finished it, and the rule it needed — that a
  **quoted** hash is quoted material and not a claim — has an arm of its own,
  so it cannot become a tolerance.
- **A whole-suite run wants the machine to itself, and the integrating
  session's first attempt produced no result.** The delivery's
  reviewer-mode walk runs the whole suite in its clone; it was started at
  05:03 with four pytest runs measured beside it, and the walk produced **no
  result**: killed at fifty minutes, an empty log, no report. **The cause is
  measured, and it is not the concurrency**: the command-line window re-ran
  the hang alone and at the base revision and found a **pre-existing flake**
  in `tests/test_drill_rewrite_interrupted.py`, whose `_wait_for` helper
  reads the child's stdout with `readline()` and no timeout — so a child
  that dies before printing its marker leaves the parent blocked on a read
  that never returns, and the pytest process at **zero CPU**. That is
  exactly the reading the kill was based on, and it reproduces with nothing
  else on the machine.
- **And the second attempt's end is measured, and it is a ceiling rather
  than a stall.** The clone's whole suite **exceeded the timeout the walk
  gives that command** (5400 s): the runner's own shard costs put the
  whole suite at **10120 s** on Windows when it runs as one process, while
  the six shards run in parallel on six runners (the slowest is 1687 s).
  **A reviewer-mode run cannot finish on Windows at this tree**, whatever
  the machine is doing, and the walk's report is not written. The counts
  in `docs/QUICKSTART.md` are written from the **witness mode** instead —
  83 checks, measured, and the mode the tree's test runs on every CI run.


## 2026-11-28 (later) - the delivery is on the remote, and the tree's own walks caught the contract change

- **The delivery is pushed, and pull request #225 carries it.** The rewritten
  delivery line is `origin/claude/delivery-phase5`; local `main` holds the
  same commits and `origin/main` does not, because the owner's merge is what
  moves it.
- **The runner found what the local review did not.** The batch changed the
  report path's contract — a report over a source whose bytes have moved is
  **refused** before it is written, rather than written and marked stale —
  and the tree's own two walks still asserted the old contract, so both
  **raised on the refusal** and took **19 witnesses** with them: 16 in
  `tests/test_smoke_path.py`, 3 in `tests/test_outsider_path.py`. The runner
  said the same thing: on #225, `python-quality (ubuntu-latest, shard 2)`,
  `python-quality (windows-latest, shard 3)` and
  `python-quality (windows-latest, shard 5)` were red, and every failure in
  those three shards was one of the two walks.
- **Both walks now show the refusal**: the reason, the source, the bytes the
  ledger holds and the bytes the file has, and **nothing written** — no
  revision on disk and no new row, with the first revision's bytes unchanged.
  The refusal's comparison gets a control of its own in each walk (the bytes
  the file held before it was moved are hashed and compared with the
  ledger's), and a witness reads each walk's output for the refusal's line
  and for the two hashes it names — so a refusal a walk swallowed would
  leave the run green over a report that was written anyway.
- **Two witnesses were red for a reason of their own.** The whole-suite local
  run had `tests/test_fault_injection_e2e.py` failing twice with
  `sqlite3.OperationalError: disk I/O error` on `PRAGMA
  journal_mode=WAL` — the crash-recovery case the session module names in
  its own comment. **Run alone the file passes (8 passed)**, and the runner
  never saw it: this machine's long-run behaviour, not a regression.
- **The owner's own plan carries the correction.** LC-P1-11's clause *"Re-
  rendering after material change invalidates stale output"* is unchanged and
  is still discharged by the walk that marks the old revision stale; what the
  plan's discharge description did not say is that the re-render itself is now
  **refused**, with a reason, while the ledger holds the old bytes. That is
  written down in `docs/plans/LC-P1-11-12-task-breakdown.md` §2.4.
- **What is still the owner's:** the merge of #225, the host-side purge
  request (the text is in the history-exposure record), and `main`'s own
  history, which still holds 17 name-shaped blobs in 4 files' histories and
  is the batch the owner split out.


## 2026-11-28 - the evidence gate walks the report's path, and the door's question stops short of an attestation

- **The gate runs before a report says anything.** `render_report` builds the
  document, then runs `labcairn.evidence.gate` over the records the document
  states as established, then runs the content checks, and only then renders
  the forms and writes the revision. A finding refuses the report with a new
  reason, `report_evidence_refused`, names every objection and the record it
  concerns, and **leaves nothing written**. Both surfaces inherit one
  answer: `labcairn task report` and `POST /report` reach the same operation,
  so neither surface file had to change.
- **The gap was measured, not assumed.** At `77093e495bb583275dd1b012c6fe097ce62070b3`, `git grep -n
  evaluate_task` over `src/` returned two lines, both in the gate's own file
  — **nothing in `src/` called it**, while the gate's docstring said it was
  *"the last thing that runs before a report says something"*.
- **The scope was chosen by measurement.** Three scopes were measured on a
  real migrated store: the whole task (it refuses for a planned or superseded
  record the report never quotes — a refusal the caller cannot act on, since a
  superseded row is kept by design), every record the report carries (it
  refuses for a record the report prints *with its status* — the report's own
  text, answered by the report), and the records the document states as
  established. The third is the one the window took, and the record says what
  the choice costs.
- **The gate's verdict is in the result.** `ReportRendered` carries
  `evidence_gate` and `unjudged_records`, and the two lists partition the
  document's snapshot. The checked-in TypeScript contract was regenerated,
  and the parity test is what caught the omission.
- **And the door's question stops short of the one citable status the
  surfaces can produce.** Measured on 2026-11-28: a `user_attested` record
  whose source file changed bytes is **reported successfully** — the command
  exits 0, the report is written, and the receipt says `current`. The chain,
  each link measured: an attestation logs **C4 only**, so the gate's drift
  question has no subject on it; the report's content checks **deliberately
  do not compare** `source_content_hash`; the receipt's staleness walk
  compares the **ledger's stored** hash and not the file; and `advance` has
  **no caller in `src/`**, so `verified_by_rule` is unreachable from any
  surface today. The record was corrected in place, and the fix — *the gate
  should ask the source directly for a citable record* — is the next card.
- **Bookkeeping.** `tests/test_report_evidence_gate.py` is filed in the
  manifest and in a shard on both platforms at a cost of `0.0` — the number
  is owed and comes from a runner. The witness ledger reads **4345 → 4353**
  with **nothing lost**. A stale count in the evaluation harness's header
  ("33 files declare unit, integration or e2e"; measured **179**) was removed
  rather than re-anchored, with the reason written down. The four window
  branches whose work has landed were deleted; one could not be —
  `claude/stoic-lighterman-987a04`, whose commit is on `main`, and whose ref
  file the filesystem will list but not open, so git can enumerate it and
  cannot delete it. It is harmless to the tree, the suites and the merge, and
  it is the kind of branch a fresh clone or a `git gc` settles.
- **The push is made, and the pull request is open.** The delivery went to
  the remote as `claude/delivery-phase5`, and pull request #225 carries it —
  one pull request and one run for the whole delivery, because a run is a
  fixed cost (the seventeen required checks — the required set read from
  GitHub on 2026-11-18 at
  `f11fc332278de65c5db8d4d7bb997d10b50e3c75` — with the Windows leg the
  slowest) and a run per batch is a run per batch. The owner's merge is what
  moves `origin/main`; the session does not merge.
- **What the tree's Chinese turned out to be.** Every Han run in the tracked
  tree is now registered by digest, length and class — **53 files, 1,956
  runs**, eight classes, and the registry holds **no Han character** of its
  own. The classes that were not allowed — corpus labels, corpus
  quotations, person names — are **gone from the tree**: the trial record's
  corpus file names, the exit decision's fingerprint label, the readerB
  review's annotated-file label, ADR-0014's author label, the LC-P2-11
  surname-and-title and the synthetic corpus's name-shaped author are
  redacted or replaced, and each record says why. The design quotations
  stayed, classified, with the reasoning that they are the tree's own
  specification. **Both quantity pins were re-measured at that tree**, not
  carried forward (56 → 53 files, 13,139 → 13,074 characters, 1,971 → 1,956
  runs).
- **The report's door now asks the source.** The gate runs C1 for **every**
  citable record, whether or not its log holds a C1 to re-run, and the
  report compares the **file** with the ledger's account before it writes
  anything. **The review's own probe, unchanged, now refuses**: the report
  over an attested claim whose source moved exits **3** and writes nothing,
  where it exited 0 and wrote a receipt that said `current`.
- **What the published history still carries, measured on 2026-11-28.** The
  tree's tip is clean; the history is not. Over `origin/main` and the
  delivery head, with the tree's own definition of a name-shaped run (one
  surname and one title): **17 blobs in 4 files**, plus the corpus labels in
  three more files' histories, and every one of them an **ancestor of
  `origin/main`**. The earliest affected commit has **1,306 commits** after
  it in `main`.
- **The owner's call: split in two.** The delivery line is rewritten now —
  the leaked commit's name leaves the branch that becomes `main` — and
  **`main`'s history is a batch of its own**, with its own run and its own
  anchors to move. The card for it goes up after this delivery lands, so it
  cannot collide with the rewrite now in flight.
- **Two gaps the review named.** The acceptance records' cited hashes are
  checked by **no test** (only the status board's are), and the CLI's
  rendered table does not show the gate's verdict the way the API's contract
  does. **Both are closed now** — the first by `tests/test_record_citations.py`
  and the second by the command line's own drawing of the gate's verdict and
  the records it did not judge — and the review that named them says where
  each went.


## 2026-11-27 - pull request #224 is merged, four windows answered, and a name got out

- **Pull request #224 is merged** (merge commit `a0b4bbe`), and the delivery
  branch is gone from both the remote and the local checkout. The work it
  carried is on `main`; the round's records, the two bookkeeping closures,
  the re-measured shard costs and the floor witness are all in it.
- **Four more windows have been merged into the local `main`.**
  - **The CLI has a model request of its own.** `labcairn suggest` asks one
    question about one source and sends exactly one request, and **the
    consent gate runs before the approval is spent** — a refusal costs
    nothing, which is the property its thirteen witnesses hold. The owner
    decided this shape after the round found that `roles run` refuses on a
    document with no comments, so no command could reach a model at all on
    the pilot's copy. **No real request was made**: the witnesses use the
    project's own fakes.
  - **The report's content checks, read and written down.** The gate runs
    on the **model** and not on an exported file — checking a rendered file
    would be a second copy of the content — so **there is no route that
    checks an export that already exists**. Both versions of the pilot's
    report pass all five checks, and seven mutation probes each broke one
    check and were each refused by that check.
  - **A removal says in the log which source it took back**: a
    `source_removed` event carrying the source's id, its path, its digest
    and the tasks that let it go, written in the same transaction as the
    deletion; migration `0034`; the checked-in TypeScript contract
    regenerated.
  - **The round replayed on the pilot workspace, on the tree that closes
    its gaps.** The refusal is now in the event log (`seq 74`,
    `refusal_recorded`), and the consent-gated run closes its stage and
    its run (`seq 120`–`131`, ending in `run_finished`). **The workspace
    changed** — the store moved from revision 0032 to 0034 and the event
    log from 10,305 to 10,401 — and the record says so, because a window
    that changes state outside the repository must say what it changed.
- **A person's name reached a record in the tree, and that is the batch's
  one failure.** The replay's record named the workspace's own issue key,
  version id and file name for the second corpus, and all three carried a
  name in Chinese. **The workspace is allowed to hold them; the tree is
  not** — a label that carries a name is material too. The identifiers are
  redacted in place and the record says why. **Two witnesses now cover
  the two directions.** `tests/test_no_reference_leakage.py` holds the
  tree's Chinese budget — a file carrying Chinese that was never measured
  fails the build, and **the leak was exactly that**, so it would have
  been caught before it merged. What was unwatched was the other
  direction, a name written into a record that was already there, and
  `tests/test_pilot_records_carry_no_names.py` now holds every pilot
  record to no Chinese, no fullwidth comma and no identifying pattern.
- **Two more windows have answered, and one of them found something.**
  - **What a removal releases when two tasks hold the material** is now
    held still: the removal releases **both** bindings, and `--task` does
    not narrow that. The record had said the CLI's `--task` option does
    not narrow the release and that one run could not tell two behaviours
    apart; **two holders tell them apart**, and the answer is the wider
    one.
  - **A dangling source id, read back through the product's faces, splits
    into three answers.** The source faces refuse it and name it (`403`,
    exit 3); the report face refuses it and names it
    (`report_content_refused`); **and the record face reads as sound while
    the row it names is gone** — `GET /records` answers **200** with the
    record intact, and `task claim-attest` advances it into the **citable**
    set with exit 0 **without asking of the anchor's source row a second
    time**. The record's observed hash is `None` because there is no row
    to read it from, and no wired face runs the C1-C3 comparison. **That
    is a product gap, measured and witnessed, not fixed** — the witness
    would go red if a face learned to check the source row again.
- **The threat model followed the command.** The `suggest` command moved
  `init`'s three `mkdir` calls down 29 lines, and §1.2's write range
  moved with them (444-448 is now 473-477).
- **Pull request #225 is open** and carries this batch; one run, one
  pull request. The costs were re-measured from the runner and the
  documents that print them were carried with the table. **The two newest
  witnesses carried `0.0` until the run that carried this batch supplied
  their numbers; they are now measured** (`test_source_removal_scope.py`
  at 1.33 s on Ubuntu and 16.80 s on Windows, and
  `test_dangling_source_read_faces.py` at 0.88 s and 8.42 s), the costs
  were re-measured again from that run's log, and the anchor moved to
  `84c7fa4d56968090a0fefb17bd500f56433f320d`.
- **What this batch did not answer.** Whether the same kind of leak exists
  in the earlier records that carry Chinese for other reasons, and
  whether the git history holds one. The suggestion loop still cannot run
  on a copy without comments.
- **The gap the batch measured is now closed.** A record could reach
  `user_attested` — a state a report may cite — while the source its
  anchor named was gone, because `attest` checked that the record's
  *identifiers* resolved and never asked the *source* a second time
  (ADR-0004 I4). The rule now lives at the layer that owns it:
  `store.attest` runs **C1** — `check_source_exists`, reached through the
  same `_run_check` that `advance` uses, not a second implementation — and
  refuses with the source's id named when the row is gone or its bytes
  have moved under it. `attest_claim` maps that onto a new refusal code,
  `CITATION_SOURCE_UNOBSERVABLE`, so the CLI and the API inherit one
  answer through the existing rendering. The origin witness was **flipped**
  to assert the refusal and keeps the reading as the control that the
  record is only `extracted` and not citable; a new file adds the
  positive control, the missing-source and drift refusals, and the
  application mapping. The mutation that restores the pre-fix early
  return turns the four refusal witnesses red and leaves both controls
  green — checked again independently here.
- **Correction, 2026-11-27: the git history does hold one, and it left
  this machine.** The sentence above used to read *"the leak never left
  this machine, but no witness looks there"*. **That was wrong**, and the
  measurement is what says so: two commits carry a name in a document, and
  the repository is public. `0160ed5` (2026-11-01) added
  `docs/acceptance/second-corpus-absorption.md` with three Han runs in it
  and is an ancestor of `origin/main`; `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` (2026-11-27) added
  `docs/acceptance/LC-P4-PILOT-replay-2026-11-26.md` with five Han runs
  and is an ancestor of `origin/claude/delivery-phase5` and of
  `refs/pull/225/head`. Fetching either file at its commit over plain
  HTTPS, with no credential, answers **200** with the runs in the body.
  The redactions (`4867b4d`, `6635c274ab30e05cdd25aefa83c1214f1e3f6508`) cleaned the **tree tips**; the
  blobs stayed in history, and history is what the remote serves.
  **A name is material, so this is a disclosure, not a stale tree.** What
  to do about it — rewriting published history is outward-facing and hard
  to undo, and the objects and any cached copies may persist — is the
  owner's decision, and a window has measured the options and their costs
  against it. **The tree's own budget could not have caught this**: it
  measures the **longest** Han run per file, so a short name added to a
  file that already carries a longer run leaves the measurement unchanged
  and the witness green. A probe outside the repository confirmed it.
  **What merging #225 would add, stated plainly:** the name is already
  anonymously fetchable today, because `origin/claude/delivery-phase5` and
  `refs/pull/225/head` both carry `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` and the remote serves any
  commit's blobs by sha. Merging would not disclose anything new, and it
  would make the name **permanent in the default branch's history**, so
  every later clone carries it. `origin/main` does not hold `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41`
  today. The owner's decision on the remedy should take that into
  account; the merge decision and the remedy decision are separable, and
  this review takes neither.
- **The tree's blind spot is closed.** The budget measures the **longest**
  Han run per file, so a short name added to a file that already carries a
  longer run left the measurement unchanged and the witness green. A
  companion measure now pins the **whole** Han load of every tracked file,
  so a name of any length moves a number the pin holds. **The two rules
  are deliberately not merged**: the budget stays a budget — it is not
  quietly a ban, and it is not quietly widened — and the new pin measures
  a different quantity (the whole load) over a different scope (every
  tracked file, not the pilot's two globs). Verified here by hand: a
  four-character name appended to a file whose longest run was 7 left the
  longest run at **7** and moved the total from **34** to **38**.
- **A document with no comments can take part in the role chain.** The
  branch is taken on **the chain's state, not the request's shape**: the
  chain counts the comments the project holds, zero is a shape like any
  other, and a chain that holds comments but not under the key the
  request named is **still refused exactly as it was** — same reason, same
  place, same witnesses. Each role abstains through **its own primitive**
  (role A has no advisor's words to carry, so it carries no advisor's
  quote), the abstention is recorded in a new `role_abstention_recorded`
  event (migration `0035`), and the run and stage beside it are closed in
  the same transaction as the annotation. **Nothing is spent**: no wire, no
  approval, and no refusal for want of a provider.
- **Three new test files carry `0.0` until a runner measures them**:
  `test_attest_source_presence.py`, `test_chinese_totals_pin.py` and
  `test_role_run_commentless.py`. They are filed in the manifest and in a
  shard, so CI will run them — the number is what is owed.


## 2026-11-26 (night) - the two bookkeeping gaps are closed, the shard costs are measured again, and the pull request is ready

- **The pilot's copy went through one whole round on the product's own
  surfaces.** Inventory → an anchored claim → the consent gate → one real
  model request → attestation → two report revisions → twelve exported
  files, every id, digest, count and timing measured. **The two halves
  that could not run are recorded as facts**: the advisor loop (the copy
  carries no comments, so `roles run` refuses it) and the CLI (it has no
  route to a model request at all on a document without comments — the
  request went through the Python surface, and the record says so rather
  than implying a command sent it).
- **The pilot's stale source row was taken back by the product's own
  command**, and the counts before and after were read back from a copy of
  the database taken immediately before the command rather than remembered.
- **The two places the product's own bookkeeping stopped are closed.** A
  refusal on a task path now writes a `refusal_recorded` event carrying
  the reason, the message and the ask — task-level, naming no run, stage,
  operation or transition, so a refusal cannot be read as an attempt. And
  when the approval a stage was parked on has been consumed and its
  request answered, the operation is confirmed, the stage completed and
  the run finished, in one transaction, in that order: **the stage no
  longer reads `blocked` and the run no longer reads `running` after the
  call returned.** Migration `0033` sits on the single head with a witness
  for each direction, and the checked-in TypeScript contract was
  regenerated for the new enum member.
- **The shard costs were measured again, twice, from the runner** — the
  seventh and eighth rounds — because a development machine gives a
  different answer and not only a different total but a different *order*.
  **That re-measurement caught a sentence that had been wrong for eleven
  days**: the workflow's shard narration says which file the wait is set
  by, the floor moved on 2026-11-15, and the sentence went on naming the
  old file with the old cost and the old ratio. Nothing was red, because
  the witness that checked the printed figures read the cost of
  `test_cli.py` — the floor of an earlier tree — and the floor sentence
  names a different file, so the two never met. **A new witness reads
  that sentence against the table** (the file it names must be the
  heaviest the table records, the figure must be that file's measured
  cost, the Windows figures beside it must be the partition the table
  produces), and both mutations were checked to turn it red.
- **Pull request #224 is ready.** Nine rounds, each answered; round nine
  is green on every check, and the pull request is clean and mergeable.
  **It waits for the owner** — the project's rule is that the pull request
  is the owner's to merge.
- **Still open.** The pilot's suggestion loop has not run and cannot on a
  copy without comments. The CLI still has no model request of its own,
  which the owner has decided to change. The two gaps the round found that
  this batch did not close — the read that wrote an event, and the orphan
  source row — are recorded, not fixed. The pilot workspace has not been
  replayed against the new tree.


## 2026-11-26 (later) - one whole round on the pilot copy, the stale row taken back, and a fallback estimate that can no longer read as a measurement

- **The pilot's copy went through one whole round on the product's own
  surfaces.** Inventory → an anchored claim → the consent gate → one real
  model request → attestation → two report revisions → twelve exported
  files (six per revision). Every id, digest, count and timing in
  [`LC-P4-PILOT-first-round-2026-11-26.md`](../acceptance/LC-P4-PILOT-first-round-2026-11-26.md)
  was measured on the workspace, and the record says where each step
  stopped. **The advisor's half of the round could not run, and the record
  says that too**: the copy carries no comments, so `roles run` refuses it,
  and the CLI has no route to a model request at all. That is a fact about
  the product as it stands, not a defect of the round.
- **The pilot's stale source row was taken back by the product's own
  command.** `sources remove` was run on the workspace, and the row naming
  a path that is no longer on the disk is gone; the text stayed, the
  version followed the bytes, and both refusals refused and changed
  nothing. The counts before and after were read back from a copy of the
  database taken immediately before the command, not remembered. Two gaps
  are recorded plainly: **the removal writes no event of its own, and the
  anchor path is untested.**
- **A fallback estimate can no longer read as a measurement.** The provider
  run ledger already refused to decide on an unmeasurable total, and the
  budget already halted on it; the hole was one layer in, where a zero
  fallback over an unreported side made the spend read `MEASURED`. It now
  raises instead. The loop's estimate-only budget and the wire's lost
  provenance are still open and belong to other work.
- **The fifth CI round's two failures were one failure, and the tree had
  already answered it.** Both platforms' shard 3 failed on the same
  witness: the handoff named the evidence directory and the ledger did
  not answer for it. The ledger has been rebuilt — the directory and the
  database copy the removal record names are both on disk, both are
  expected to be present, and the ledger's reading is now dated
  2026-11-26.


## 2026-11-22 - Phase 3 closes: the trial ran, the review passed, the strip defect is fixed, and the exit decision is signed

- **The LC-P3-08 trial ran on 2026-11-21/22** on the owner's machine, the
  owner as participant and advisor, on the real material-batch-5 sample
  (the advisor-annotated working sample, sha256 `a7a38132…`, named by
  filename in the trial record).
  T0's four install arms passed on the 0.0.2 package; T3's loop ran end to
  end through the consent gate; T6's dual-host reopen found the trial's one
  product defect — the regex strip produced two malformed `document.xml`
  sites Word 2019 refuses (WPS masks them); T7 collected six observed
  refusal classes.
- **The independent review (T9) completed** — Reader A under the LabCairn
  designation, Reader B an independent agent session that recomputed every
  value from disk: **0 blocker, 1 routed defect, measured gaps honestly
  recorded, no disagreement**. Reader B's supply-gap contradiction was
  adjudicated on the install tree (`shell-env.json` exists for 0.0.2+).
- **The routed defect is fixed, not carried**: `src/labcairn/editing/strip.py`
  strips by tree walking (commit `937eaf3`, seven witness tests in
  `tests/test_editing_strip.py`); the fixed strip's output on the trial's
  own sample is well-formed and reopens on WPS and Word 2019 without a
  repair prompt; the 0.0.3 installer (sha256 `681607c7…`, 354,088,228 B,
  from `937eaf3`) carries it and passed the install/launch/uninstall smoke.
- **The exit decision (T10) is signed: PASS WITH NOTES**, at commit
  `eb86057` ([`LC-P3-08-exit-decision-2026-11-22.md`](../acceptance/LC-P3-08-exit-decision-2026-11-22.md)).
  The owner widened the pre-authorization's narrow condition at signing, on
  the evidence, to admit the honestly recorded measured gaps as carried
  obligations; the row-7 named gap stays held open while LC-P3-06 is
  BLOCKED. **Phase 3's exit gate is closed.**
- **All of it reached `main` through PR #219** — 23/23 checks green on the
  third run (the first two caught the strip test's missing evaluation
  filing, the unrefreshed external-path ledger and the moved
  `requires_provider` anchor; each was fixed and re-run). The delivery
  branch was deleted after the merge; the witness ledger reads **LOST --
  none, ADDED -- 7**.


## 2026-11-21 - the twelve rows pass, three issues close, and the blank-workbench defect is fixed

- **The twelve-row re-run is complete: 12 of 12 rows, all PASS**, on the
  corpus the PR #213 repair produced. The eight 05/07 rows were observed
  2026-11-21 on WPS Office 12.1.0.29690 and Microsoft Office 2019
  16.0.17932.21140; the four 08 rows were observed 2026-11-19. Every
  artefact re-hashed unchanged, `validate_12_rows.py` passes, and
  `scripts/closeout_12_rows.py` at `672e109` judges #189, #191 and #192
  `CLOSED-READY` (record
  [`LC-P3-02-twelve-row-rerun-2026-11-21.md`](../acceptance/LC-P3-02-twelve-row-rerun-2026-11-21.md)).
- **Three issues are closed, and no issue is open on GitHub.** #215 is
  closed: the AC1 identification criterion is fixed by the ablation
  probes — the refusal trigger is the conjunction of the segment-level
  `mc:AlternateContent` and the `wp:anchor` missing its five required
  attributes, either alone opens fine (evidence
  `E:/labcairn-local/ablation-probe-20261119/IDENTIFICATION-REPORT.md`).
  #190 is closed on the support-matrix route: the `wontfix` stands and the
  WPS row keeps its `PRESENCE-LOSS` as the host-version-bound observation.
  The T9 review and T10 exit decision remain the owner's to run.
- **The blank-workbench defect of the 2026-11-20 drill is fixed.** The
  cause: the shell's preload appended the status strip to
  `document.documentElement` at document-start, which displaced the page
  parser and made Chromium discard the rest of the document, so `#root`
  never existed and the workbench never mounted. The fix is commit
  `3173955`: the strip mounts on `body` (the `documentElement` stays only
  as the `about:blank` fallback) and the first injection waits for
  `DOMContentLoaded`; the rehearsals now assert the page itself
  (`hasBody`/`hasDoctype`/`hasRoot` and `#root`'s child count), and a
  clean one-shot run on this machine renders the workbench. **Formal
  closure of B9 still waits for the owner's re-run of the row on the
  target VM, per the SOP.**
- **`main` is six commits ahead of `origin/main`, unpushed** — the
  closeout work lands locally first, and the push remains the owner's
  call.

## 2026-11-20 - AC-6's clean-Windows drill, on this machine

- **The drill ran on the owner's own machine, on a cleaned baseline.** The
  four readings the drill's card S01 asks are all asked **per user**, so a
  cleaned per-user profile is a clean baseline by construction: the
  install directory and the userData tree were copied out first
  (2,989 files / 582.7 MB and 124 files / 17.3 MB), the product's own
  uninstaller was run, and the four readings read clean. **The machine was
  put back byte for byte afterwards** — 0 missing, 0 differing in size, 0
  differing in content, 0 extra on both trees.
- **The trial package installs, launches, upgrades, uninstalls and
  reinstalls correctly on a clean machine.** Every automated check of
  those arms passed except **one check in the drill's own tooling that the
  tree has outgrown**: the tree requires the installer to copy the
  template to the live name (`shell/test/packaging-config.test.mjs`), while
  the drill still asks for a package that ships the template alone.
- **Two findings.** The **2026-11-14 baseline package cannot launch on a
  clean machine** — its shipped template names the install-tree workspace,
  so the service refuses with `workspace_not_initialised`; the delivered
  package ships the corrected template and launches. And the **workbench
  body rendered blank** in the two screenshots: the chrome and the status
  strip render, the guard shows its designed `401 session_required`, the
  bundle and both its assets answer 200 — and **the cause was not
  established**.
- **The machine-wide state was identical before and after** (483 lines
  each, no difference), so "the installer stayed inside the per-user paths"
  is argued by difference rather than by the account's privileges — the
  account is an administrator.
- The record is
  [`LC-P3-05-clean-windows-drill-2026-11-20.md`](../acceptance/LC-P3-05-clean-windows-drill-2026-11-20.md);
  the evidence lives outside the repository.

## 2026-11-19 - the corpus's text box was not a shape Word admits

- **The corpus wrote a text box the WordprocessingML content model does
  not admit, in two ways at once.** The `mc:AlternateContent` sat
  directly in a `w:p`, where the run-level `w:drawing` and `w:pict` it
  carries are not allowed — a consumer resolves the markup-compatibility
  branches *before* the content model applies, and the resolved
  `w:drawing` then stood at paragraph level. And the `wp:anchor` carried
  **none** of the five attributes `CT_Anchor` marks `use="required"`:
  `relativeHeight`, `behindDoc`, `locked`, `layoutInCell`, `allowOverlap`.
- **What the owner saw on 2026-11-19.** WPS Office 12.1.0.29690 opened the
  file and drew the body text and the picture but **not the caption**;
  Microsoft Word 2019 16.0.17932.21140 **refused the file outright**.
- **The measurement that names the cause.** The ECMA-376 Part 4
  transitional schemas were fetched and all 24 of the rerun's artifacts
  were validated against `wml.xsd`. **The control is the twenty-two
  artifacts Word opened**: they carry neither violation. The two Word
  refused — the `08` family's pair — carry both, and are the only two
  with an anchored drawing at all.
- **The first diagnosis was refuted, and the refutation is recorded.** The
  earlier reading held that the anchor's missing children were the cause.
  A probe that restored those children and changed nothing else was
  **refused by Word with the same dialog**; it had left the attributes
  missing and the placement wrong. The children were not the whole of it.
- **Why PR #195 did not close it, and what now does.** That repair added
  `wp:docPr`, `wps:spPr` and a readable extent, and its witness checked
  those three; nothing in `src/`, `tests/` or `docs/` named the position
  children, the wrap, the attributes or the placement. The generator now
  writes the shape Word writes, the witnesses read the schema's rules
  rather than a remembered list, and **six mutations of the generator
  each turn the suite red** — the last two being the attributes and the
  placement.
- **What the rerun now owes.** The rerun was re-based onto the repaired
  corpus: the `08` family's two artifacts were regenerated, the superseded
  ones were kept in a dated folder rather than deleted, the ledger's hash
  columns were re-baselined, and the affected rows' observation cells were
  **cleared, not re-filled**. The eighteen artifacts of the families the
  rerun does not measure are byte-identical. **The picture repair then
  changed the `05` and `07` families' bytes as well**, so all twelve rows
  are open, and each is run once, on the final bytes.
- **The rerun's own progress, measured on 2026-11-19.** Three rows are
  recorded and **all three are PASS**: R01 (WPS, the `08` clean artifact),
  R02 (Word 2019, the same artifact) and R04 (Word 2019, the marked one).
  R03's first look is recorded — every token answered — and it waits on
  its second look. R05–R12 have not been run.
- **The version strings must be read today, not copied.** The pack's guide
  says so in so many words — *"Do not copy last round's numbers — read the
  About box today"* — and the four recorded rows carry **last round's**
  readings. And `host_version_measured_at` is **one value for the whole
  run**, not one per row: the 44-row ledger's twenty-two pairs all carry
  the same timestamp, and the 44-row validator compares it between a pair's
  two rows. The owner reads both hosts' About boxes and gives the two
  strings and the moment.
- **#192's observation half is met; its AC1 is not.** The issue's own
  closing comment asks for *"a Word 2019 open that no longer shows the
  severe-error dialog"*, and R02 and R04 are exactly that, on the
  repaired bytes, with the digest unchanged. The rest of #192 is the
  owner's **AC1** decision — which construct Word refused — and the
  closure map says how to settle it: *"rebuild the artifact with one
  repair held back, open it in Word 2019, and say which construct Word
  refused."* **Two probes are built for it**, in
  `E:/labcairn-local/ablation-probe-20261119/`: each the repaired
  artifact with exactly one violation put back, each validated against the
  schemas so that it carries that one violation and nothing else.
- **#191 was closed with its own closing condition unmet**, on 2026-11-18,
  on the strength of PR #195 — and PR #195's fix was incomplete, so the
  caption stayed invisible in WPS until this repair. **#189** waits on the
  eight `05`/`07` rows, and the picture repair is what makes them
  answerable: before it, Word reserved the frame and drew no image.
- **The local suite on this tree: 5,375 passed, 28 skipped, 0 failed.**
  It was measured in two parts, because the machine lost its route to PyPI
  part way through the first run: **5,361 passed** in the interrupted run,
  and the **fourteen** tests that could not run without it -- eight in
  `tests/test_no_reference_leakage.py` (`uv build` could not fetch
  `hatchling`) and six in `tests/test_outsider_path.py` (the clone's
  `uv sync` could not fetch `hatchling`), both failing with
  `client error (Connect)` and `tls handshake eof` against
  `https://pypi.org/simple/hatchling/` -- were **re-run when the route
  came back, and both files passed in full: 127 passed.**
  **That the interruption was the network's and not this branch's is
  measured, not assumed**: putting `main`'s `src/` and `tests/` back in
  place and running the same two files gave the same 6 failed and 8
  errors, and an earlier run of this tree, before the route dropped,
  passed **all 5,375** on its own.
- **The closeout was dry-run end to end, and it found a crash.** The
  merge tool's `collect_reviews` reads an `open_result` that no local
  binds, so a row whose verdict is `REFUSAL-RECORDED` killed it with a
  `NameError`. This round's table has none, so the crash was latent; the
  merge kit's own self-test table has one, and running the write path
  against it brought the crash out. **Fixed**, and both write paths — the
  merge tool's and the repository's `closeout_12_rows.py`'s — now run and
  write their artefacts, with the 44-row ledger left untouched.
- **The evidence scaffolds exist, and both are honest.** The merge tool
  accepts an entry whose claim is any non-empty string and then
  overwrites its `state` with `OK`; the repository's tool counts a
  condition as declared the moment an entry with that condition exists.
  **Either way a placeholder would settle it**, so the scaffold's claims
  are empty and the scaffold's `declarations` list is empty, and both
  tools report all eight owner conditions as outstanding.
- **What the host did with the repaired file, measured on 2026-11-19.**
  **Word 2019 16.0.17932.21140 now opens it** — the severe-open-error dialog
  is gone — **and it draws the caption inside the box**, with the paragraph
  beside the figure pushed to the right of it by the box's 10 cm width. The
  word count reads **34**: the five sentences with the caption, so the text
  box's words are counted. **D-4's cause is established and the refusal is
  fixed.**
- **The picture was empty of everything but its frame, and that is fixed
  too.** The corpus wrote `<pic:spPr/>` — no `a:xfrm`, no `a:prstGeom` —
  an empty `<pic:cNvPicPr/>`, and a `pic:cNvPr` at the id `0`, so Word
  reserved the frame and drew no picture. The media part itself was sound
  (70 bytes, IHDR 1×1 colour type 6, all three chunk CRCs correct, the
  IDAT inflating to the pixel (46,116,181,255)). Two probes settled it:
  **both** the probe whose picture markup was made the way Word writes it
  and the same probe with a 16x16 pixel **drew the blue square**, so the
  markup was the whole of it and the one-pixel image was never the
  problem. `image()` now writes the `a:xfrm`, the `a:prstGeom`, the
  `a:picLocks` and a real id, and a third witness holds that shape.
- **What is still open.** The three corpus tables without a `w:tblGrid`
  are recorded and not fixed: Word tolerates them, and fixing them would
  re-base four more rows for a defect that blocks nothing. **The owner
  ruled on 2026-11-19: leave it, and close the twelve rows first.**
- **The record** is
  [`docs/acceptance/LC-P3-02-text-box-not-admitted-by-the-schema-2026-11-19.md`](../acceptance/LC-P3-02-text-box-not-admitted-by-the-schema-2026-11-19.md);
  the schemas and the scripts that took its readings live outside the
  repository, in `E:/labcairn-local/ooxml-schemas/` and
  `E:/labcairn-local/anchor-defect-20261119/`.
## 2026-11-18 - the two `shard 5` legs are required, and the protection reading is re-taken

- **Branch protection waits for seventeen contexts now.** The owner added
  `python-quality (ubuntu-latest, shard 5)` and `python-quality (windows-latest,
  shard 5)` to GitHub's required status checks on 2026-11-18. None of the
  fifteen of 2026-11-11 was lost, `strict` is still `true`, `enforce_admins` is
  still on, and the seven jobs the tree reports that the gate does not wait for
  are the same seven as before — `evaluation`, `real-model smoke`,
  `release-contents`, both `release-dependency-licences (…)` legs and both
  `shell-test (…)` legs, which stay outside the gate by the owner's decision
  of 2026-11-11. The reading was taken again afterwards, at
  `f11fc332278de65c5db8d4d7bb997d10b50e3c75`, and
  [`docs/ci/required-checks-reading.json`](../ci/required-checks-reading.json)
  carries it: `pending_protection_additions` is **empty**, and the two legs are
  no longer in the `unprotected-jobs` list.
- **The record of it** is
  [`docs/ci/protection-reading-2026-11-18.md`](../ci/protection-reading-2026-11-18.md):
  the reading, the two ways the write goes wrong — the total endpoint answers
  404, and the sub-resource answers 200 and changes nothing — and how the next
  reader knows the setting has drifted again. **What the reading still cannot
  decide** it still says: CI holds no GitHub credentials, so a context added or
  removed on GitHub is invisible to the suite until somebody re-reads it with
  credentials and rewrites the file.


## 2026-11-18 - the second reader's memory boundary is stated as what the harness actually delivers

- **The "no project memory" wording was measured unsatisfiable and is
  superseded.** The Phase 3 review rules described the agent second reader
  as an independent agent session "with no project memory"
  ([`LC-P3-08-reviewer-form-design.md`](../plans/LC-P3-08-reviewer-form-design.md)
  §0, the fillable form's F-09, execution plan §4, `LC-P3-00` §3, work
  orders §13 decision 7). In this harness every in-repository agent session
  is injected at start with the repository's `CLAUDE.md` and the
  assistant's auto-memory index, and the session-start instructions direct
  it to read its siblings' hand-over notes first. The independent
  second-reader session of 2026-11-18 measured all three exposures in its
  own context and declined to sign the template sentence
  (`E:/labcairn-local/g4-t9-review-prep-20261118/reader-b/READER-B-PREP-NOTES-2026-11-18.md`
  §2); the owner ruled the same day that the wording must say what the
  harness actually delivers. The protected property is unchanged — the
  reader enters with zero finding ids, zero verdicts, zero expected
  answers, zero recorded expected SHAs and zero prior readers'
  classifications — and is now carried by the form's F-09/B-02
  memory-and-entry boundary: disclose what the session start injected or
  directed it to read, name what was deliberately not read, and re-derive
  every pre-exposed thread from the record and the on-disk evidence. The
  disclosure sentence, the F-08/B-03 byte-equality, the no-simulation rule
  for real advisor and student rows and the third-reader arbiter rule are
  unchanged. Owner decision 7's own text in the work orders keeps its
  original words with a dated rider.


## 2026-11-18 - the trial-day record templates are the prefilled set, and the 16-row reopen's cross-references say so

- **Which templates the trial day fills is now stated in the repository, not
  only in the execution packs.** The twelve record templates are filled from
  the **prefilled** set at
  `E:/labcairn-local/g4-templates-prefilled-20261117/templates/`, in which
  every fixed value is already written with an `[Snn]` source tag. The empty
  source templates at
  `E:/labcairn-local/p308-trial-run/RECORD-TEMPLATES/` are the set those
  copies were made from; they are kept as history and are **not** filled. A
  prefilled value is a **reference value**, not the day's value: the installer
  SHA-256, the sample SHA-256 and both host versions are re-measured on the
  trial machine, and the day's own printed measurement is what the record
  carries. Stated in the trial protocol's §3 and in the work orders' §13
  §6.6.
- **The 16-row human dual-host reopen half ran on 2026-11-16/17**, so the
  cross-references that still read as if it were open now carry a dated
  rider. The real-sample ledger is 16/16 `PASS` with unchanged hashes
  (sha256 `2d8b133b…`, 27,107 B; eight WPS Office primary rows and eight
  Microsoft Office 2019 reference rows), recorded in
  [`LC-P3-02-real-sample-2026-11-10.md`](../acceptance/LC-P3-02-real-sample-2026-11-10.md);
  the record's own sentences are kept as its 2026-11-10 reading. The
  [`LC-P3-08-evidence-mapping-design.md`](../plans/LC-P3-08-evidence-mapping-design.md)
  row that said the half "stays `NOT RUN`" now says which date it was
  read on and that the half has since run. No gate row moves and no PASS is
  claimed for `LC-P3-02`.


## 2026-11-18 - the shard-anchor incident of 2026-11-17 is on the record

- A squash merge rewrote the revision the shard costs were anchored to, so
  the cost witness could not find that revision and `main` and the open pull
  requests went red until the costs were re-measured on the merged tree and
  re-anchored. Repaired by PR #197, guarded by PR #199.
- The record is
  [`LC-P3-02-shard-anchor-incident-2026-11-17.md`](../acceptance/LC-P3-02-shard-anchor-incident-2026-11-17.md):
  the timeline, the root cause (the re-measure tool's default anchors the
  costs at a pull request's branch head, and the squash merge rewrote it),
  the two failing runs — `44092424276` on `main` and `44095579632` on PR
  #194 — with the same message, the measured tree equality between
  `b2e3661…` and `e16d82d…` (`340083a0f42602caae52427712a63f40587d6c86`),
  and the two-clone reproduction, including the checkout where the old
  witness passes and only PR #199's ancestor witness fails.
- The tool convention that came out of it: re-measure with `--measured-at`
  naming a commit already in `main`'s history, rather than the run's head.


## 2026-11-17 - the fifth-version 44-row dual-host checklist is complete (44/44 rows)

- The external fillable ledger `reopen-rows-filled-2026-11-10.csv` is now
  44/44 completed and format-validated; the validator reports
  `VALIDATOR RESULT: PASS`, 44/44 rows, 27/27 columns, 22/22 ordered WPS/Word
  pairs, 4/4 grandfathered rows preserved, and no issue.
- The measured outcome is **31 PASS, 11 PRESENCE-LOSS, 2 REFUSAL-RECORDED**,
  not 44 PASS. WPS Office 12.1.0.29690 contributed 15 PASS and 7
  PRESENCE-LOSS; Word 2019 16.0.17932.21140 contributed 14 PASS, 4
  PRESENCE-LOSS and 2 REFUSAL-RECORDED; the two historical Word 2010 rows
  remain PASS by the owner's grandfathering ruling. All 44 files re-hashed
  unchanged, and `hash_changed = no` in every row.
- The named findings are recorded in
  [`LC-P3-02-fifth-version-44-rows-2026-11-17.md`](../acceptance/LC-P3-02-fifth-version-44-rows-2026-11-17.md):
  the eight image/media row pairs with a blank 1×1 PNG, one WPS marked
  hyperlink-in-revision loss, two `08-refusals-elsewhere` refusals on Word,
  and the content-control/field/text-box observations. The ledger SHA-256 is
  `b24f22e5a163bfb9d6663a8f049b0f9d11adda84bc33ef01166868e10a2354aa`
  (47,156 bytes, 44 data rows). No WPS result was copied into a Word row.
- **What is still owed, and where it is.** Thirteen of the 44 rows are not
  `PASS`, and the fixes for twelve of them have landed: PR #193 replaced the
  corpus's own corrupt media PNG (the eight `05-image-and-relationship` and
  `07-everything-at-once` rows), PR #195 repaired the text-box anchor and
  gave the `08` sample its declared image (the four `08-refusals-elsewhere`
  rows), and the thirteenth — the `06b` hyperlink row on WPS — is the WPS
  rendering limitation of issue #190, which PR #198 labelled `wontfix` and
  characterised as not a defect in the documents the matrix covers; it is not
  among the twelve rows. Issues #189, #191 and #192 are still open. The
  owner still has to re-run those **twelve rows** on WPS Office 12.1.0.29690
  and Word 2019 16.0.17932.21140; the execution pack — twelve cards, the
  twelve-row ledger template and the W0 slot in the W1–W6 day — is outside
  the repository, under `E:/labcairn-local/rerun12-exec-20261117/` — a path that
  no longer exists: that pack was **renamed, not deleted**, on 2026-11-18 to
  `E:/labcairn-local/_OBSOLETE-transparent-png__rerun12-exec-20261117/`. Until
  that re-run lands, the G1 gate is open and the `LC-P3-01` and `LC-P3-02`
  board rows stay `IN PROGRESS`.
  **Read 2026-11-18:** the pack named above is **superseded for the rerun's
  artifacts** by `E:/labcairn-local/rerun12-opaque-20261118/`, whose media
  pixel is opaque (`RGBA(46, 116, 181, 255)`). The 2026-11-17 pack's artifacts
  carry a **fully transparent** pixel (`RGBA(0, 0, 0, 0)`), so the `images`
  token of the `05`, `07` and `08` families could never be `yes` there — and
  **that pack's own cards name its own artifacts' hashes**, so opening it
  raises no error and the wrong reading is silent (re-measured 2026-11-18: its
  `08-refusals-elsewhere-in-the-document-surgical-clean.docx` hashes to
  `cc50411c…`, exactly what its `R01` card names, while the opaque pack's
  same artifact hashes to `cbf08be1…`). That pack was **renamed, not
  deleted**, on 2026-11-18: it is now
  `E:/labcairn-local/_OBSOLETE-transparent-png__rerun12-exec-20261117/`, and
  the path above is history. **The rerun runs from the opaque pack**; the
  2026-11-17 pack is kept for its order, its timing and its pause/resume
  rules. **PR #201 is on `main` as `b7e8dab`** (merged 2026-11-18 01:55) and
  its tree is identical to the pack's source tree `4f311bc…`, so the pack's
  artifacts are reproducible from `main` now — but the pack's own record says
  the regeneration at the merged commit **was not run**, so whoever merges
  runs `scripts/regenerate.py` at the merged commit and compares the hashes
  before the twelve rows are executed. The rerun is also **no longer a window
  of a W1–W6 day**: the owner split the trial-day work into three dates on
  2026-11-18 — the twelve rows alone on 2026-11-19, AC-6 + G4 T0–T8 on
  2026-11-20, T9 + T10 on 2026-11-23 — with the six prerequisites in front of
  all three. The plan is
  `E:/labcairn-local/one-page-trial-day-20261118/ONE-PAGE-DAY-PLAN.md`, and
  its hand-over cards are in the same folder's `HANDOVER-CHECKPOINTS.md`.

## 2026-11-17 - the logfire decision lands as PR #186; the dual-host reopen ledger is 16/16 PASS

- **The `logfire` decision is decided and landed.** The owner decided on
  2026-11-17 that the shipped build drops the `logfire` extra from the
  dependency graph; [PR #186](https://github.com/gg320324492-lgtm/labcairn/pull/186)
  implemented it (the dependency is now `pydantic-ai-slim` with no
  `logfire` extra, `uv.lock` updated, NOTICE re-measured, release
  witnesses added, CI green) and merged into `main` as `d6d125b` on
  2026-11-16 (UTC). LC-P3-05's supply record §6 now carries the decided
  state alongside its superseded 2026-11-14 "Open, named" paragraph.

## 2026-11-17 - the real-sample dual-host reopen half is complete (16/16 PASS)

- The eight WPS `-primary` rows were measured on 2026-11-16 and the eight
  Word 2019 `-reference` rows on 2026-11-16/17. The reference host was
  re-measured as Office Home & Student 2019, WINWORD `16.0.17932.21140`
  (`HomeStudent2019Retail`), and PR #184 recorded that correction on
  `main` = `fcf22ef63128c8b1268033be2fee11733108f2a1`. **[Corrected
  2026-11-17]** An earlier version of this entry said "all 23 checks green",
  a number no measured reading produced. Re-measured from the GitHub
  check-runs API for that commit (`gh api
  repos/gg320324492-lgtm/labcairn/commits/31972d9…/check-runs`): 19
  successful check-runs (12 `python-quality` shard legs, `lint`, `lint`
  duplicate, `web-quality`, `reference-exclusion`, `secret-scan`,
  `lockfile-consistency`, `shell-test` ×2, `real-model smoke`), plus
  `evaluation` skipped by design (schedule-only) and duplicate-name
  skipped/failure rows; the required-check protection set is **15** contexts.
  Its branch was deleted and `witness_ledger.py` reported `LOST -- none`.
- A person opened each of the 16 artifacts twice on its assigned host,
  closed without saving, screenshot both passes, and judged the eight
  structure tokens in each pass. All 16 rows are `PASS` in the external
  `reopen-rows.csv` with operator `LabCarin`; all 13 human cells are filled;
  every `sha256_after` equals `sha256_before` with byte size unchanged, so
  `hash_changed = no` in every row.
- The validated ledger's SHA-256 is
  `2d8b133b5c077e0808d8d2c9235df1ea75557d397741ebd2264aa287aa5c7e19`
  (27,107 bytes, 16 data rows). Thirty-two first-open/reopen screenshots
  and three auxiliary review screenshots live outside the tree under
  `E:/labcairn-local/phase3-g1-evidence/LC-P3-02-real-half-2026-11-10/`.
  [`LC-P3-02-real-sample-2026-11-10.md`](../acceptance/LC-P3-02-real-sample-2026-11-10.md)
  no longer carries the human half as `NOT RUN`; the WPS and Word halves
  were decided separately and neither was extrapolated into the other.

## 2026-11-16 - PRs #179 and #180 land; the reviewer is named; the trial dry run reports F-1..F-7; F-1 is fixed and verified end to end

- **[PR #179](https://github.com/gg320324492-lgtm/labcairn/pull/179)
  merged** as `8131eeb`: the named reviewer's designation is recorded in
  the two standing records. The owner designated `LabCairn` (originally designated by name; superseded **Read 2026-11-21 (owner's ruling): the reviewer designation is now `LabCairn`** — the project's own name replaces the personal designation everywhere the trial records name a reviewer.) as the
  real named reviewer on **2026-11-16**, replacing the test name
  (`Trial-Reviewer`) that the 2026-11-15 G4 decisions had carried pending
  a real name. The changelog and this handoff were updated in the same
  commit (`6841e46`).
- **[PR #180](https://github.com/gg320324492-lgtm/labcairn/pull/180)
  merged** as `c02f0ff`: the trial dry run's F-1 fix. `open_loop` now
  derives its source id through `_stable_source_id(root_id, resolved_key)`
  — the same derivation the CLI's ingestion walk uses
  (`src/labcairn/application/revision_loop.py`) — instead of the
  workspace-relative path, so one file ingested by `task create` and then
  looped keeps **one** source identity instead of arriving as two ids for
  one `sources.relative_path` (the UNIQUE violation that poisoned the dry
  run's session).
- **The F-1 witness is in place**: `tests/test_loop_source_id_alignment.py`
  (3 tests) is registered in the evaluation manifest and the shard
  partition. The five-class cost totals were re-measured and updated to
  **2138.7 s (Ubuntu) / 5846.4 s (Windows)** in `.github/CI.md`,
  `.github/workflows/python.yml` and
  `docs/plans/LC-P1-13-evaluation-ci.md`. The same PR carries the two
  LC-P3-08 acceptance-record designation notes
  (`docs/acceptance/LC-P3-08-reviewer-form-2026-11-14.md`,
  `docs/acceptance/LC-P3-08-trial-protocol-2026-11-14.md`) naming the reviewer
  (2026-11-16).
- **The G4 trial dry run (T1–T8, substitute material) reported**, all
  outside the tree under `E:\labcairn-local\p308-trial-run\dry-run-2026-11-16\`
  (`DRY-RUN-REPORT.md`, six trial-filled working records marked
  SUBSTITUTE / DRY-RUN). T9 (independent review) and T10 (exit decision)
  are human acts and were not performed. Seven findings, with
  dispositions:
  - **F-1 (product)** — `open_loop` vs the CLI walk derived two source
    ids for one file; **fixed in PR #180** and verified end to end
    (below).
  - **F-2 (environment, known)** — the frozen exe needs
    `PYDANTIC_DISABLE_PLUGINS=1` at import (frozen-smoke C-1); the shell
    always sets it, and any trial-day step calling the backend directly
    must too. The dry run used the unfrozen console script, so its
    timings are optimistic for trial day.
  - **F-3 / F-5 / F-7 (semantics, operational expectation, template vs
    CLI output)** — clarified in the trial documents
    (`FINDINGS-RESOLUTION-2026-11-16.md`, inside `p308-trial-run`);
    `proposal-confirm` is for model proposals, a person's own claim is
    attested with `claim-attest`, and the build refuses the wrong route
    by name.
  - **F-4 (gap to close or scope)** — a marked-draft / clean-draft /
    point-by-point response table is not reachable as a distinct artifact
    through this build's CLI; the trial day fills those rows from the
    loop's receipts with an explicit note, or the scope is widened.
    Scoping is open.
  - **F-6 (by design)** — the UNCERTAIN stop-the-line: while any
    operation is UNCERTAIN, every later stage of the task is refused
    (`operation_uncertain`), not just publication; recovery is a manual
    reconcile step by design.
- **F-1 was verified end to end on merged `main`**: real order (CLI
  `task create` ingest → `open_loop` on the same file) and reverse order
  both reuse one source id (`src-ea41de7943f94745`), no
  `IntegrityError`, no `PendingRollbackError`; editing the file moves the
  content hash but not the identity. The old path-derived behaviour was
  reproduced as a control (UNIQUE violation, then `PendingRollbackError`).
  Mutation check: reverting the fix line turns two of the three alignment
  tests red; the third (edit-does-not-move-identity) survives by design.
  Full report:
  `E:\labcairn-local\p308-trial-run\dry-run-2026-11-16\verify-f1-2026-11-16\VERIFY-RESULT.md`.
  The dry run's separate `loop-materials/` root dodge is no longer needed
  on trial day.
- **The two human-gate packs were reconciled and prepared**: the T9
  review pack (`T9-REVIEW-PACK-2026-11-16.md`) and the T10 signing pack
  (`T10-SIGNING-PACK-2026-11-16.md`) were checked against each other and
  the upstream protocol (`T9-T10-RECONCILE-2026-11-16.md`, 21 criteria) —
  **0 direct conflicts**; T9 adds three reviewer reminders T10 already
  carried, T10 is unchanged. The eve-of-trial checklist
  (`EVE-CHECKLIST-2026-11-16.md`) is ready.
- **The `E:\labcairn-local` inventory was taken**:
  (`inventory-2026-11-16.md`) — **~21 GB** occupied, read-only audit,
  every directory classed TRIAL / KEEP / CANDIDATE; nothing deleted. The
  trial installer's provenance chain was re-verified (sha256 `c1b1d79f…`,
  234,553,498 B, built from `2165a22`).
  **[Superseded 2026-11-16]** that `c1b1d79f…` package is no longer the
  trial installer: the trial package is the 2026-11-16 rebuild
  `79b7f0bd21b741243dfd59f86419ccacabd279a0c943b0ac55213c1654764ed3`
  (234,466,054 B, built from `main` `c02f0ff`), which carries the F-1 fix
  and is preserved in
  `E:\labcairn-local\p308-trial-run\installer\` (the superseded package in
  `installer\previous-3523bc4\`); see
  `E:\labcairn-local\p308-trial-run\installer\REBUILD-2026-11-16.md` and
  `installer\BUILD-SOURCE.txt`.
- **The stale G4 stash was dropped with the owner's approval**: the last
  stash entry (`41ee21e…`, `g4-records-draft-not-for-batch`, 2026-10-22)
  was inventoried (`E:\labcairn-local\stash-inventory-2026-11-16.md`),
  classified *superseded by main*, and dropped on 2026-11-16; the stash
  stack is now empty. Its untracked G4 acceptance drafts are superseded
  by the records that landed on `main`.
- **The closeout evidence pack was assembled and cross-checked**:
  `E:\labcairn-local\CLOSEOUT-EVIDENCE-PACK-2026-11-16.md` and
  `reports-crosscheck-2026-11-16.md` tie the out-of-repo reports to their
  claims; the reports crosscheck found no unbacked claims.
- **The watcher guard suite was verified locally — GREEN, report
  pending in the tree**: the six-shard windows-latest partition (193
  files, 5,358 tests) ran to completion on the tree of `c02f0ff`
  (byte-identical to `76fa598`). Final observation: 5,357 passed, 28
  declared environment skips, and 1 transient (a render retry-budget
  `WinError 5` under concurrent shards) that passed an isolated same-day
  re-run — 0 real failures. Report:
  `E:\labcairn-local\watcher-suite-verify-2026-11-16.md`; the evidence
  pack's §1.1 was rewritten from pending to final. The record in the
  tree stays marked pending until this report is referenced from a
  landed commit.

## 2026-11-15 (evening) - PRs #174 and #175 land; the trial's second batch reports and the third batch is dispatched

- **[PR #174](https://github.com/gg320324492-lgtm/labcairn/pull/174)
  merged** as `d17fe8f`: the M6 rewrite kill-window drill
  (`tests/test_drill_rewrite_interrupted.py`) closes the final audit's
  F-A1 gap — a kill inside a **rewrite** of `TaskOutputArea.write` (the
  destination already holds the previous publication) now has the witness
  the first-publish drills established: the destination ends old or new,
  never half-written, and a leftover temp is a whole staged payload under
  the write-temp marker, never the destination. Announce-then-kill
  injection with a hard kill (`taskkill /F` on Windows, `SIGKILL`
  elsewhere). The drill is registered in the evaluation manifest and the
  shard partition carries its measured costs.
- **[PR #175](https://github.com/gg320324492-lgtm/labcairn/pull/175)
  merged** as `ed69138`: F-A5 — the version-grouping comment in
  `web/src/app/versions.ts` reworded in plain terms.
- **The trial's second batch (four windows) reported**, all outside the
  tree under `E:\labcairn-local\p308-trial-run\`:
  - **Frozen smoke: PASS.** The then-trial installer (`LabCairn Setup
    0.0.1.exe`, 234,553,498 B, sha256 `c1b1d79f…`, built from `2165a22`)
    installs cleanly; the freeze carries `labcairn/material`; a `.txt`
    through init + task create mints version
    `22a5734f5cc0ddebd30627459fa301e2` on all four `source_texts` rows,
    frozen == unfrozen; the `.bin` control stays unparseable. C-1 caveat:
    a bare exe invocation needs `PYDANTIC_DISABLE_PLUGINS=1` (logfire's
    pydantic plugin dies at import otherwise); the shell supervisor
    always sets it.
  - **T0 rehearsal: all four arms PASS** on the dev machine with the same
    installer — install (one expected legacy assert), first launch with
    no manual supply (14/14), uninstall (4/4), reinstall (5/5, tree
    identical to the first install), launch-after-reinstall (14/14, the
    D17 runtime half). ENV-ARTIFACT count 0 in the arms.
  - **Templates audit: 10 of 11 PASS.** F1 (medium): protocol §3 row 7's
    `trial-real-model-gap-record` has no template of that name (its
    content sits inside `trial-quality-record.md` §Row 7). F2
    (low–medium): the precondition sheet and the distribution record
    prefill the drilled 0.0.0 installer name; the trial runs 0.0.1.
    O1 (optional): print the full sample digest in the supply receipt.
  - **Owner list refreshed** to the 2026-11-15 version
    (`OWNER-HUMAN-TASKS-2026-11-15.md`, 10 open items — 8 owner-solo,
    2 needing a second person), superseding the 2026-11-14 list.
- **The third batch (three windows) reported; both template findings are
  closed.** `fix-f1-template` created the missing row-7 template
  (`trial-real-model-gap-record.md`) and replaced both installer-name
  pre-fills with the hash-at-T0 placeholder, so F1 and F2 are fixed
  same-day (the templates audit's update note). `owner-list-refresh` kept
  the owner list at the 2026-11-15 version (its own reading: 9 open items —
  the push item closed with PRs #174/#175). `closeout-records`
  wrote this entry; it landed as **[PR #177](https://github.com/gg320324492-lgtm/labcairn/pull/177)**
  (`ba83ceb`) after **PR #176 was closed unmerged** — the record commit
  `08f5b59` is the same in both.
- **Two follow-up windows reported, outside the tree.** The closeout pack
  (`E:\labcairn-local\p3-closeout-pack\`, four pages) was refreshed to its
  final state: F-A1 and F-A5 closed, F1/F2 fixed, the G4 trial materials
  complete. The version-reference sweep
  (`E:\labcairn-local\version-sweep-2026-11-15.md`) found **no misleading
  reference to rewrite** across `p308-trial-run` and `p307-nsis-arms`; it
  annotated two files with a NOTE and left nine historical rows as written.
  Its one standing hazard: the 0.0.0 drill build and the 0.0.1 trial build
  **share a file name**, so the package is identified by SHA-256, never by
  name — which is what T0 step 0.2 enforces.

## 2026-11-15 (later) - PRs #169 and #170 merged; PR #171 lands the O3 supply decision and the closeout review's record repairs

- **[PR #169](https://github.com/gg320324492-lgtm/labcairn/pull/169)
  merged** as `da0682a` (the PR #168 merge recorded in the handoff and the
  changelog; its CI green, the branch deleted both sides, ledger LOST
  none).
- **[PR #170](https://github.com/gg320324492-lgtm/labcairn/pull/170)
  merged** as `1f9076a`: **D-07-01 is fixed.** `_module_source` reads the
  adapter sources from the freeze's data directory when `sys.frozen` is
  set, and the freeze carries `labcairn/material` as data (the honest
  refusal stays for a freeze without them). Eleven new witnesses
  (`tests/test_material_version.py`, shard 5 both platforms), the reuse
  matrix's `version.py` pointer re-anchored to line 121. Costs
  re-measured from run 43682754663 at `27f62b9` (Windows 972.9 s × 6,
  balance 1.000; Ubuntu shard 0 a single-file floor at 604.0 s against
  306.7 s — the balance property is "no file can be moved to shorten the
  wait"). The first CI pass failed on three strict-typing annotations and
  the stale matrix anchor, fixed by `27f62b9`'s successor `d9d380c…
  (commit `86cf57a` carried the costs; the annotations landed on the
  branch).
- **The owner's O3 decision landed (choices C + B, made 2026-11-15)**:
  **[PR #171](https://github.com/gg320324492-lgtm/labcairn/pull/171)
  merged** as `4ef4748`. The NSIS installer materializes
  `resources/shell-env.json` at install time from the template (the build
  still ships only the template); the workspace moves out of the install
  tree to `%APPDATA%\@labcairn\workspace` (a new profile-relative form;
  the uninstaller no longer deletes it — D17's data-loss finding closed
  at the source). One CI failure on the way: the `%APPDATA%` expansion
  hardcoded `path.win32` and a POSIX runner's APPDATA came out in the
  wrong shape; the expansion now matches the APPDATA value's own form
  (`febc261`). Shell 122/122, `test_shell_ci` 19, coverage/consistency
  520 — all green on the merged tree; ledger LOST none; the delivery
  branch is deleted both sides.
- **The same PR carries the closeout review's F-1/F-2 record repairs**
  (placeholder-0.0 narrations superseded with the re-measurement runs;
  balance narrations state the floor shape the witness accepts) **and
  the thirteen-jobs witness now reads an unmerged working branch**
  (`72fb731`: a review branch cut from a paired head carries the pairing
  without being merged; a pairing invented before the dated move stays
  red).
- **The owner's G4 decisions are made (2026-11-15)**: the trial protocol
  is approved; the owner plays both participant and advisor; the named
  reviewer was a test name (`Trial-Reviewer`) until the owner designated
  `LabCairn` (originally designated by name; superseded **Read 2026-11-21 (owner's ruling): the reviewer designation is now `LabCairn`** — the project's own name replaces the personal designation everywhere the trial records name a reviewer.) as the real reviewer (2026-11-16); the exit decision is
  pre-authorized as PASS WITH NOTES if the eight rows pass with the
  row-7 named gap. The trial itself (installed build, real sample, both
  hosts) awaits the owner's machine and scheduling; the NSIS
  upgrade/uninstall arms' SOP is at
  `E:/labcairn-local/p307-nsis-arms/` for the clean-Windows run.
- `origin/main` and local `main` stand together at `4ef4748`; nothing is
  unpushed.


## 2026-11-15 - PR #168 merged; the G4 twin windows, the review repairs, the test_cli split and the six-shard repartition are on `main`

- **[PR #168](https://github.com/gg320324492-lgtm/labcairn/pull/168) merged**
  at 2026-11-15T04:10:59Z as
  `6c1bc75dcbe8adb7d8b9ace233abe52300da152d`. The delivery branch
  `delivery/g4-twin-windows-and-review-repairs-2026-11-14` is deleted locally
  and on the remote. The final run (43653627211) was green: all 22 checks
  passed, 0 failures.
- **What the 22 commits carried:** the LC-P3-07 drill window (diagnostics
  package, five drill classes, the installed-build drill, defect D-07-01);
  the LC-P3-08 substitute-first trio (trial protocol, evidence-mapping dry
  run, reviewer form); the G2/G3 review repairs F-A/F-C/F-D; the
  `tests/test_cli.py` split (3,396 lines -> a 697-line body plus
  `test_cli_support.py` and eight section files, 89 test functions moved);
  the six-shard repartition with runner-measured costs (anchor `7790255`;
  Windows balances at 1.000 — 903.5 s × 6 — while Ubuntu's shard 0 is a
  single-file floor at 604.0 s, `test_drill_interrupted_writes.py`, against
  306.7 s for shards 1–5, max/min 1.969: the balance property is "no file
  can be moved to shorten the wait", not equal shards); and the CI
  repair batch for the six failure classes the split batch surfaced.
- **The witness ledger across the merge (`b9d9663` -> `6c1bc75`) reports
  LOST 89 / ADDED 123, and all 89 LOST names re-appear among the ADDED** —
  the split's pure moves, zero witnesses truly lost. The 34 remaining ADDED
  are the batch's new witnesses.
- `origin/main` and local `main` stand together at the merge commit; nothing
  is unpushed. The owner's human-task list
  (`E:/labcairn-local/OWNER-HUMAN-TASKS-2026-11-14.md`, 9 items) is the
  remaining Phase 3 work.


## 2026-11-14 (afternoon) - the G4 twin windows and the G2/G3 review window

- **The LC-P3-08 substitute-first trio is merged to `main`** (merge `2932811`;
  witness ledger LOST none, 3660 = 3660): the trial protocol (a section-7
  registry of 7 PENDING-OWNER inputs), the evidence-mapping dry run (9 rows,
  all decidable) and the reviewer form (the disclosure sentence byte-equal in
  all three places). Branch `claude/silly-margulis-65e484` deleted, worktree
  gone.
- **The G2/G3 independent review window finished** (read-only): R1-R6 all
  pass; 34 + 116 + 129 + 45 witnesses re-run and 6 counter-mutations
  re-checked. Report: `E:/labcairn-local/review-g2g3-2026-11-14/REPORT.md`
  (carrying the disclosure sentence). Findings: F-A (the revision loop's
  `source_drifted` guard had no witness), F-B (the pipe-error arm stays open,
  disclosed), F-C (the LC-P3-06 shard-cost anchor was paired with the wrong
  commit), F-D (the LC-P3-04 merge-time ledger read LOST 1 / ADDED 52 and was
  never recorded), F-E (snapshot numbers, no action needed).
- **F-A/F-C/F-D are fixed**: two new witnesses join
  `tests/test_revision_loop_refusals.py` (the G2 four files 36 green; three
  mutations all red); three records amended; the changelog and the board's
  LC-P3-07/08 rows updated.
- **The LC-P3-07 drill window is merged** (merge `0ecfad3`, ledger LOST
  none, 3662 -> 3694 = +32): the diagnostics package (allowlist, verified
  before minting), the five drill classes (32 witnesses green on the
  merged tree), the installed-build drill (defect D-07-01 filed to
  LC-P3-05: the frozen build refuses every `.txt` material), the operator
  manual and the known-limits record. The six new test files sit in shard
  0; their placeholder 0.0 costs were superseded by the batch's runner
  re-measurement (run `43650932786` at `7790255`, carried by `7a74b0a`,
  re-anchored at `27f62b9`).
- **The owner's human-task list is updated**:
  `E:/labcairn-local/OWNER-HUMAN-TASKS-2026-11-14.md` (9 items).
- Local `main` is ahead of `origin/main` by several commits, batching as
  usual; the push and the delivery PR await the owner's authorization.


**Date:** 2026-11-14 · **Six parallel windows have landed on top of the four
delivery PRs; the delivery PR [PR
#165](https://github.com/gg320324492-lgtm/labcairn/pull/165) is open and its
CI was in flight at writing time; no Phase 3 gate is closed.** Local `main`
stands at `85ba5d9c7d2606d33c954107186bfc47cc1cddd2`, ten commits ahead of
`origin/main` (`3cbcbc306c83204d8dc947e046c7ec6e1abd62d4`, the PR #164 merge)
— the ten are unpushed and travel inside #165's branch
`delivery/six-windows-2026-11-14`. What the six windows carried: **the
version-panel real-browser witness** (`f1759b0`, then `2b9a271`) merged the
assertion written in the version-select record's §5 into
`tests/test_workbench_real_browser.py` (11 cases, measured 81.82 s against a
real Edge tab; the panel shows the newest revision by default, and previews
are located by their subtitle because the service sends
`text/html; charset=utf-8` where the panel's media-type gate asks for exactly
`text/html`, so every preview lands on the link branch — a panel gap recorded
for the owner, not patched in the test batch); **the live-record sweep**
(`4efd5f6`) aligned the five documents still speaking of the pre-merge state
— the work orders' §17 version-switching and environment-supply rows, the
LC-P3-05 board row, this handoff, `docs/README.md`'s current-phase row, and
the repository map's 870-file reading at `3cbcbc3`; **the review fixes**
(`9acee27`) gave the 2026-11-14 independent review's defences their witnesses
— the required-check count is now held against the marked block in both
directions (`tests/test_ci_shard_coverage.py:4030` — every stated count must
equal the block's line count, and the block's lines must equal the names the
workflows' own shape derives), the job-name uniqueness witnesses were
re-verified against the literal `(matrix.os)` shape, and
`workbench_serve_support.channel_skip_reason` gained three direct witnesses in
`tests/test_workbench_serve_helper.py:441`; **the T09/O3 landing** (`ecff438`,
`1a79c4b`) records the owner's two decisions and builds the frozen backend
(see below). The witness ledger across the ten commits reports `LOST -- none`
(3660 test functions before and after); the reviewed gates stay closed and no
gate row has moved.

**The owner decided the two open questions on 2026-11-14.** **T09's supply is
mixed**: the package's `resources/shell-env.json` carries `workspace` in its
installation-relative form and the launcher carries `cliPath` until the
packaged backend exists — the shipped template is now exactly
`{"workspace": "LabCairn-workspace"}` (`shell/shell-env.template.json`), with
`cliPath` absent rather than `null`, because the parser refuses unknown fields
and an absent name is the honest "nothing names this yet". **O3's backend is a
frozen service**: `labcairn.cli:main` frozen with PyInstaller into a onedir
`labcairn.exe` carried in `extraResources` (`shell/scripts/build-backend-
freeze.mjs`), chosen over the bundled interpreter because every existing
argument shape keeps working, and over the sidecar because the sidecar is
today's failing state — the installer carries no Python. Both are measured:
the onedir bundle is 226,263,914 B (~216 MB), the supply drill grew to 8
scenarios including a live frozen-service leg (connected → loaded → granted
through the frozen exe), and the full shell Node suite is 107/107. The record
is `docs/acceptance/LC-P3-05-input-update-supply-2026-11-14.md` §3.1–§3.2; the
decision brief lives outside the repository. What the landing also recorded as
found: inside a frozen exe the migrations tree must sit beside the exe (the
freeze tool copies it; the refusal text names `LC_MIGRATIONS_DIR`, which no
product code reads — a backend-side gap, named in the record).

**The same day's independent witness review** (a third reader, not this
batch's author; full report outside the repository at
`E:\labcairn-local\phase3-g1-evidence\witness-review-2026-11-14.md`) measured
the batch's four new witnesses as holding — every targeted mutation reddened
for its property and restored green — and found five gaps, of which the six
windows closed what was theirs: the duplicated §6.1 passage the browser
record left in `docs/THREAT-MODEL.md` is removed (`79f5c61`, merged in #162's
chain); the required-check counts, job names and channel skip got their
witnesses (`9acee27`); and the installer's licence texts are watched from
three sides (`5706eb9` — `shell/licenses/`, `shell/nsis/licenses.nsh` and the
README's byte-and-sha256 records must now agree, with a control proving the
README witness reddens). Still open from that review, by the owner's call:
the replaceability witnesses' conjunction assertions each die alone without
reddening (accepted as-is, to be noted in their docstrings), the three LGPL
truth arms still skip on every runner for want of the archive directories
(#162's cache-and-fetch steps are the fix in flight), and the low-priority
browser-witness redundancy notes. **Next, in order:** when #165's checks are
green, merge it (one delivery PR, the owner's batching rule) and delete the
branch; if the shard-cost witness reddens, re-measure with
`python .github/remeasure_shards.py <run-id>` from the delivery run's log
(the six windows added and grew test files, so a re-measure is expected
rather than exceptional — it is already the shard-remeasure window's brief);
then the owner's human tasks continue from `E:\labcairn-local\HUMAN-TASKS.md`
(the 16-row dual-host reopen ledger's screenshots, the citation sample's 45
judgements, the 44-row fifth-version checklist, the blind ratings and their
arbiter, G1/G2's independent human review, the MiniMax bill check). The
installer carrying the frozen output — wiring `extraResources` to the freeze
tool's bundle — is the next independent piece of work; today's landing stops
at the measured freeze and its drill.

**Date:** 2026-11-14 · **Phase 3's four delivery PRs (#161–#164) are merged
into local `main`; no Phase 3 gate is closed.** Local `main` stands at
`3cbcbc306c83204d8dc947e046c7ec6e1abd62d4` (merge [PR
#164](https://github.com/gg320324492-lgtm/labcairn/pull/164)), with
`origin/main` at the same commit — nothing is unpushed. What the four merges
carried: **#161** (`4e789b2`) converted the live documents' pointers to
wording anchors and extended the job-count witness; **#162** (`02bd0f7`)
brought the browser driver and the LGPL truth-arm archives into
`python.yml`'s shard jobs, closed §17's version-selection gap at the wire and
in jsdom ([`../acceptance/LC-P3-01-version-select-2026-11-14.md`](../acceptance/LC-P3-01-version-select-2026-11-14.md);
the real-browser half of that assertion is written in the record's §5, not
yet merged into `tests/test_workbench_real_browser.py`), and corrected the
records a 2026-11-14 sweep measured as misleading; **#163** (`c6ae582`) closed
T08's input policy, T06's update path and T09's two supply ways
([`../acceptance/LC-P3-05-input-update-supply-2026-11-14.md`](../acceptance/LC-P3-05-input-update-supply-2026-11-14.md))
and gave the installer's licence census its three-sided witness; **#164**
(`3cbcbc3`) recorded the real-browser witnesses' measured standing and fixed
the Windows leg's path. Open owner work is unchanged in kind: O3's backend
arrangement stays unmeasured, AC-6's clean-Windows drill and the human
dual-host reopen rows stay the owner's, `LC-P3-07`/`LC-P3-08` stay blocked on
`LC-P3-05`'s installed build, and no gate row has moved. No push started a CI
run for these merges; the next runner pass is the owner's.

**Date:** 2026-11-12 · **Phase 3 implementation is delivered; no
Phase 3 gate is closed.** The accumulated batch was delivered in
[PR #156](https://github.com/gg320324492-lgtm/labcairn/pull/156) and merged
as `dff48d12aa60365e78e042223961c55e37e473d1` — 18 checks passing,
`evaluation` skipping by design; a live ahead count is re-measured at
delivery; the live pointers had stopped at the 2026-11-10 refresh
(`bc5ee4e`); the record commits since are reflected by this entry. The
G1, G2,
G3 and shell follow-up batches are merged into local `main`; `LC-P3-07` and
`LC-P3-08` have issued work orders but stay blocked on `LC-P3-05`'s installed
build. `certifi` was upgraded `2026.7.22` → `2026.10.23`, clearing the
CRITICAL emSign intermediate-CA advisory — the only immediate one of the 25
advisories found. The G4 checklist revision 2 carries 31 classifiable rows
whose signatures stay `PENDING` until the gate's implementation (the
installed build and the trial) is complete. NOTICE records the full
268-package shell dependency closure (13 runtime and 255 build-only
packages, none of them copyleft), witnessed by
`shell/test/notice-licences.test.mjs`. On 2026-11-12 the owner widened its
scope to the two surfaces it had left out: `NOTICE` §2.5 records the eight
binaries the NSIS installer distributes (two LGPL-2.1; every entry names a
licence and a source after the upstream-provenance work of 2026-11-12 — the
"two with no findable terms" this sentence first printed named entries that
work resolved) and §2.6 records the web tree's 266 lock keys (12 MPL-2.0, one
CC-BY-4.0); §0.1 names the four surfaces a distribution carries, and
`shell/test/notice-scope.test.mjs` watches the scope against them. The
LGPL-2.1 plug-in is kept and its obligations are to be discharged, not
removed; the installer's per-binary licence census and the Chromium
component review stay deferred. The owner's eight G4 decisions, the Electron shell choice,
and three later decisions on the in-flight batch are recorded in
[`../plans/PHASE_3-work-orders.md`](../plans/PHASE_3-work-orders.md)
§§12–13. The changelog split on 2026-11-11 moved every dated section into
[`../changelog/phase-3.md`](../changelog/phase-3.md) and its two phase
archives; [`../../CHANGELOG.md`](../../CHANGELOG.md) keeps the container,
the archives index and the dated entry that records the split. Shard costs were
re-measured from runner run `42733499009` at
`5ba171cedec2efca5bd1e47da3429080ddc6726b`; the later O6 dose repair is
carried by the balance witness's slack rule until the next runner re-measure.
The shell batch's 17 independent-critique findings stay named gaps for G4, the
44-row dual-host checklist is 4/44 completed; the owner's later dialog
narrows its personal verification to WPS, while Word 2010 rows stay
`PENDING-HUMAN` — the host is installed (`C:\Program Files
(x86)\office2010\Office14\WINWORD.EXE`, file version 14.0.7252.5000, the
version the ledger names, verified 2026-11-13), so its rows are open for the
owner to observe with the same screenshot mode rather than waiting for an
installation. The owner-picked sample's 42-arm machine loop landed on
2026-11-10 (42/42, 14 produced, 28 refused, 8 artifacts); its human
dual-host reopen half was completed on 2026-11-16/17, with the 16-row reopen
ledger 16/16 `PASS` (operator `LabCarin`, unchanged hashes, WPS primary and
Word 2019 reference judged separately). This historical entry predates that
measurement; no gate row has moved.

**Date:** 2026-11-09 · **Phase 3's G1 batch has landed
locally; no gate is closed.** `LC-P3-01`'s real-browser baseline, the write seam's
path-length repair, and `LC-P3-02`'s DOCX editing seam are merged into local `main`
in separate merge commits, each with its evidence in the same commit. `LC-P3-02`'s
record is [`../acceptance/LC-P3-02-substitute-run-2026-11-08.md`](../acceptance/LC-P3-02-substitute-run-2026-11-08.md)
with [`LC-P3-02-support-matrix.md`](../acceptance/LC-P3-02-support-matrix.md) and
[`../adr/ADR-0021-manuscript-editing-rewrite.md`](../adr/ADR-0021-manuscript-editing-rewrite.md);
both G1 rows read `IN PROGRESS`. What is **not** closed in that dated entry:
the §4.9 human dual-host reopen checklist (`NOT RUN` in both acceptance
records), the real advisor sample (§5.9, held open as a named gap at that
time), and the ADR's final adoption (it stays `proposed`, adoption
provisional). Shard costs were subsequently re-measured from runner run
`42733499009`, so the balance witnesses are no longer expected red. The
fifth independent review's PASS and the merge are this batch's gate; nothing
here is a `PASS`, a `PASS WITH NOTES`, a push, a pull request or a CI run, and
none is authorised by this document. See the 2026-11-12 entry above for the
current state.

**Date:** 2026-11-08 · **Phase 3's G1 work orders are issued, and nothing is
built.** [`LC-P3-01` (real-browser baseline) and `LC-P3-02` (dual-host DOCX
fidelity)](../plans/PHASE_3-work-orders.md) are the board's first work orders,
issued on the owner's answers to the six open G1 decision points: **Playwright**,
using the system-browser channel where one exists; **no COM or ProgID automation
of WPS or Word**, so the dual-host reopen checks are human checklist steps with
recorded evidence; the **real advisor sample after** the synthetic and
substitute-first work, held as a named gap until it is supplied; `LC-P3-01`
carrying the real-browser baseline and the dual-host reopen checks and
`LC-P3-02` the DOCX revision loop and the real-sample half; the provider's seven
fields decided **after G1**, so `LC-P3-06` stays `BLOCKED`; the write-seam
path-length (MAX_PATH) repair **riding this batch**; and Q77 and Q82 staying at
their triggers. Both board rows read `NOT STARTED`: no window is open on either
ticket, no witness has run, no real browser and no desktop host was started, and
no Phase 3 gate is closed. No push, pull request or CI run is authorised. The
dated 2026-11-06, 2026-11-07 and 2026-11-08 sentences below describe those dates —
including the one that says no ticket is dispatched, which was true at them.

**Date:** 2026-11-06, re-read 2026-11-08 · **Phase 2 administrative closeout: CLOSED and delivered.**
PR #148 merged as `001f571947d3eb0f30674329c51266986d1c11ec`; PR #149 merged
as `78838b34ff574633cbf02d73d0ca53d35bcd6295` with 18 checks passing, 0
failing and 1 declared skip. Both delivery branches were deleted locally and
on the remote. The repository-tidy delivery was merged as PR #150 at
`cf49d6aa813d237afd3be248dc90da388a05b32e`; its witness ledger reported
`LOST -- none`. `origin/main` has since moved past that commit: the Phase 3
planning proposal was authorised as one PR and one runner run and has been
delivered. Its merged identifier and runner tally stay operator-side (the
A1/A6 ruling of 2026-11-07), and no runner result is claimed here. Local
`main` now carries the batched local documentation commits ahead of
`origin/main`, unpushed and un-pull-requested by the owner's choice; the
owner chose to hold post-merge pointer updates locally.

Batch 11's two-paper version graph, approved real-store write and three
negative witnesses are in the delivered tree; their scratch refs were deleted.
The owner expects no further paper-material batches. The owner confirmed the
holder and authority to grant MIT, so the root `LICENSE` carries
`Copyright (c) 2026 Tonghe Du`; `pyproject.toml`, READMEs, `NOTICE`, release
metadata and their witnesses agree. The final open items are recorded in
[`LC-P2-28-phase2-open-items.md`](../acceptance/LC-P2-28-phase2-open-items.md):
35 model-proposal edges remain unaccepted, the real-provider smoke is NOT RUN
and its credential is the owner's, and the material gaps that further batches
were meant to close are permanent. The 2026-11-05 review record's
`POSIX-only witnesses remain NOT MEASURED` line is a dated snapshot: on
2026-11-06 the seven `@requires_posix` path tests, the POSIX drive-form
refusal and `test_the_session_directory_can_still_be_entered` passed on WSL
at the local commit of that date. That operator-side measurement is outside the frozen
Phase 2 gate record and does not change its verdict. Phase 3
implementation has not started. The earlier
[`PHASE_3-scoping-pack.md`](../plans/PHASE_3-scoping-pack.md) remains a dated
scoping record. On 2026-11-06 the owner later accepted a proposed
Windows internal-trial exit gate and asked for an English planning proposal
that repairs gaps against the actual tree; see the
[decision record](../acceptance/PHASE_3-planning-decisions-2026-11-06.md),
[execution proposal](../plans/PHASE_3-execution-plan.md) and
[Q1–Q96 traceability draft](../plans/PHASE_3-design-traceability.md). These
are proposals, not a board or dispatched work orders. Source questions
Q76, Q77, Q81, Q82, Q86, Q87 and Q96 stay unresolved, and Phase 2's 35
unaccepted model edges, `real_model_smoke = NOT RUN` and archived
ADR-0020 / LC-P2-28 are unchanged. A later same-day decision authorised one
planning-delivery PR and one runner run; it does not open Phase 3
implementation. On 2026-11-07 the owner answered the board-opening decision
dialogs and supplied the [multisource research-learning
supplement](../plans/MULTISOURCE-research-learning-plan.md): the numbering,
gate split and reviewer form are confirmed; the trial-machine support matrix
is frozen at the values measured live on this machine (Windows 11 Pro 26H2,
build 26300; DOCX hosts: WPS Office 12.1.0.29690 as the primary acceptance
host and Microsoft Office 2010, file version 14.0.7252.5000, as the
compatibility reference); the seven source gaps were ruled through the
owner's dialogs (Q76/Q81/Q86 recommendations adopted, Q86/Q87 fresh owner
segments received, the project-workspace row closed by reverse-inference
from the preserved options; Q77's per-layer rules and Q82's original stay
open at their triggers). The
[`LC-P3-00`](../acceptance/LC-P3-00-board-opening-decisions.md)
board-opening decision record landed with the traceability status upgrades
among the local documentation commits of 2026-11-07; five rows now read
`CONFIRMED`. No implementation ticket is dispatched, and push, PR and CI
still wait for the owner's word.

**Date:** 2026-11-05 · **Phase 2's exit gate is CLOSED, PASS WITH NOTES;
the two unseen papers' close-out, the G1/G2 checklist, the locator baseline,
and batches 8–10 are in the tree. What remained at that time was the owner's:
the licence, the CI provider credential, the next material batch, and the
deferred delivery PR.** Those four were open at that time only; the 2026-11-05 entries below are the historical
state immediately before PR #148; the 2026-11-06 paragraph above is the
current pointer.

**What landed on 2026-11-05, with its record:**

- **The unseen papers' blind evaluation closed out.** Both papers' sheets
  were rated by independent reader sessions (no project memory, no account of
  the work), checked and arbitrated; the owner decided on 2026-11-05 that an
  **independent agent session may stand in for a human reader**, and the
  records say the substitution plainly. Agreement: paper 1 **343/420**, paper
  2 **441/455**; 77 and 14 disputes settled by third readers; **all 30
  verdicts NOT SIGNIFICANT** (the closest: D vs C on advisor comprehension,
  paper 1, 5 wins, p=0.0625). Records:
  [LC-P2-14 rating close-out](../acceptance/LC-P2-14-rating-closeout.md) §9,
  [unseen paper 2](../acceptance/LC-P2-14-unseen-material.md), commit
  `c656e9a`; the model-reader decision is `83bfb24`.
- **The G1/G2 checklist ran.** All 33 rows were measured and confirmed by
  the owner: **21 A, 12 B, 0 C, 0 D**; the twelve B rows name witness
  problems (wrong file cited, platform premise, partial coverage). Record
  [G1-G2 owner review](../acceptance/G1-G2-owner-review.md), commit
  `b7dad3e`. The independence clause is **not** discharged by that review —
  the owner dispatched the work; an independent session is re-running it now.
- **The citation-support metric is measured.** The first filled sample (45
  rows: 36 supported, 9 unsupported) ran through the harness:
  **`evidence-locator-validity 36/45`**. Record
  [LC-P2-26](../acceptance/LC-P2-26-retrieval-metric-machinery.md) §4, commit
  `351843c`. The frozen P1 baseline predates the key, so no baseline pair
  prints yet.
- **The rule layer's third rule has a check.** The one remaining candidate
  was confirmed; its check was drafted by a model, confirmed by the owner as
  the second reader, and bound to version 1 — with the negative that a
  candidate check cannot be bound demonstrated on the real rows. The store
  now holds **27 rule rows (25 confirmed, 2 disputed v1), 25 checks, 25
  bindings**. Record
  [LC-P2-11 check binding](../acceptance/LC-P2-11-check-binding.md) §8,
  commit `d912b86`.
- **Batch 8's draft chain became a version graph.** Nine supplied files of
  one paper (eight unique texts, a seven-step chain) were assembled into the
  real pilot store: **9 versions, 7 owner-accepted edges, 2,289 revision
  events**; no rule was distilled (the one rich channel is a translation
  pass and the owner ruled it is not a distillation source). Record
  [LC-P2-08 batch 8](../acceptance/LC-P2-08-batch8-version-graph.md), commit
  `3c1f731`.

- **Batch 9's response letters routed through `replies`.** The three-paper
  batch was reconnoitred first: 8 English response letters, 72 `Point`
  items (46 after de-duplication); the agriculture letters carry **20
  clean pairs** and the MNB letters **24**; the water-supply letter is a
  mixed-source re-issue (its first two points are verbatim MNB) and was
  not touched; **the English revised manuscripts the letters describe are
  not in the material**. The 44 pairs were written to a fresh scratch
  store through `record_replies` and read back **44/44 with matching text
  hashes**, parties `reviewer → author`, all `observed`. Record
  [LC-P2-14 batch 9 pilot](../acceptance/LC-P2-14-batch9-pilot.md), commit
  `bdadbadc90d745c20c6617785051850982354e30`.

**Where `main` stands.** Ahead of `origin/main` by **37 commits**, all
measured locally; the owner chose on 2026-11-05 to send delivery after the
final whole-suite result. That result, on the final merged tree at
`9aaa8b9`, is **4,941 passed, 14 skipped, 0 failed, 1,161 warnings in
1,860.32 s (31 m)** — Windows 11, Python 3.12.13, no `PYTHONPATH`, with the
suite's own `TEMP`/`TMP`/`TMPDIR`/`MPLCONFIGDIR` and `--basetemp` outside the
repository. The earlier 4,898/5 run was on a different tree, and its five
reds were clone/wheel subprocess tests that pass (18/18) when the parent's
`PYTHONPATH` is removed; the final run has no such contamination.

**Three decisions landed later on 2026-11-05.** The locator baseline is
frozen over the 45-row citation sample at `e63c9f4`
(`evidence-locator-validity 36/45`; five offline classes green, an
independent reader agrees 45/45) —
[`LC-P2-26-baseline.json`](../acceptance/LC-P2-26-baseline.json), commit
`b7aed93`. An independent agent session re-ran the G1/G2 checklist at
`3c1f731` (19 A / 14 B / 0 C / 0 D), which satisfies the board's
independence clause under the owner's reader decision; its clean whole
suite was stopped when found concurrent with the baseline harness, so no
whole-suite count is claimed — commit `460c0f9`. **The Phase 2 exit gate
is CLOSED, PASS WITH NOTES**: no measured capability gain (30 verdicts NOT
SIGNIFICANT, smallest p 0.0625), with five notes travelling with the
verdict — [`LC-P2-14-phase2-exit-gate.md`](../acceptance/LC-P2-14-phase2-exit-gate.md),
commit `4b69659`. **CEJ full ingestion is designed, not implemented**:
[`ADR-0020`](../adr/ADR-0020-opinion-and-flag-sources.md) and
[`LC-P2-28`](../plans/LC-P2-28-review-ingestion-task-breakdown.md)
separate quoted opinions, flagged text, version pairs and mixed-source
refusal; commit `a62a957`.

**Batches 9 and 10.** Batch 9's water 3→5 version graph was rehearsed on a
copy (3 versions, 1 unaccepted model edge, 345 revisions, 5 comments, 11
mutations all red) and then written to the **real pilot store** on the
owner's approval: the store moved from `c0256fd3…` to `1d089878…`, with a
rollback point — commits `02aa775`, `ab6f13f`. Four negative witnesses
(answer range, red-font semantics, identical bytes, mixed-source letter)
were added and mutation-checked — `c363149`, merged at `d6554a8`. Batch 10
(a supplied archive, 184 files, an eight-directory draft chain with 17
OLE2 `.doc` files) has
three negative witnesses (OLE2 unparseable, marker words mint no events, a
mixed folder inventories candidates without picking one) and an eight-row
version graph: **8 versions, 7 unaccepted model edges, 0 fabricated revision
or feedback events** in the real pilot store. Its first two-gate write stopped
on a missing isolated TEMP directory, was rolled back to the exact pre-run
bytes, then succeeded; the store moved to `fe1905fd6f38c13f03…` — commits
`8e2ce16`, `f233322`, `23e5f31`. At that 2026-11-05 point the licence, the CI provider credential
and a next material batch remained the owner's. The licence is now granted;
the credential remains the owner's and no further material is expected.

---

**Date:** 2026-11-04 · **every machine-buildable piece of Phase 2 is in the
tree; what remains waits on the owner.**

**Four deliveries landed on 2026-11-04.** The README guard's qualifier
whitewash is closed — the exemption is clause-scoped, quantified before the
change, and witnessed three ways
([LC-P2-25](../acceptance/LC-P2-25-guard-of-the-guards.md)). The 16
resolved-with-empty-text rows are adjudicated: 3 were a reader defect and are
fixed, 13 are true zero-width position anchors recorded as unknown with the
position reason — and the distillation carries a position bucket of its own, so
it no longer calls a placed position unplaced. The retrieval metric's machinery
is built: a five-field sample table whose loader refuses any sixth field, an
empty sample that measures `NOT MEASURED` and never a 0/0 rate, a filled table
handed in with `--citation-sample`
([LC-P2-26](../acceptance/LC-P2-26-retrieval-metric-machinery.md)). The
competitor baseline's machinery is built: one packaged task corpus both sides
consume byte-identically, a paper-qa runner whose live mode refuses without the
owner's approval file, an aligner that refuses a missing case or a mismatched
pin, and the runbook the owner executes on approval
([LC-P2-18 machinery](../acceptance/LC-P2-18-machinery.md)). The shard costs
are re-measured at `a10acb0`. **And the SOW (2) data correction was executed on
the real pilot store on 2026-11-04, on the owner's approval**: rehearsed green on
a copy in both terminal variants first, then backup → the three
deletion-collapse rows re-anchored to their real text → the chain to `0023` →
the thirteen zero-width rows recast as `position` with their paragraph and
offsets (variant B, the owner's choice). The store now measures 59 resolved / 8
unknown / 13 position, with **no empty-text `resolved` row and no
`sha256("")` digest anywhere left**, and the funnel re-measures at 12 anchored
failures and six judgeable rules ([LC-P2-11 fourth ring](../acceptance/LC-P2-11-fourth-ring.md) §1).
The rollback point is the pre-correction file backup; the correction script
refuses the real store without the owner's approval phrase. The correction made
one more rule judgeable (`rule-125072…`), and on the owner's approval its
assessment was recorded through the same door — the ring now holds **six
assessments, all `not_established`**. **The two rows that correction left
outside its scope — the same collapsed-`w:del` walk's output at a milder
severity, real text truncated at its start — were re-recorded on the real
store on 2026-11-04, also on the owner's approval**
([LC-P2-27](../acceptance/LC-P2-27-position-anchors.md) §7): the reader was
not touched (its own span for those rows equals the hand-counted file truth),
the two rows moved and nothing else did, and the store now reads **59 fresh /
21 unanchored / 0 stale over 80 rows** — no stale row left in the pilot. The
funnel does not move: those two rows always carried non-empty text, so they
were readable anchors under its test even while stale, and its `12 of 32`
and six judgeable rules were re-measured line-for-line the same after the
run.

**What remains is the owner's, and each piece is listed where it is
recorded**: the blind evaluation's 84-call scaled run is complete at
398555 tokens (87.19% of the 457111-token ceiling); its blind packet
has 84 distinct anonymous items, but two independent human raters, the
arbiter and a second unseen paper are still needed before any
significance verdict (§3 row 2; acceptance record §9). Also outstanding:
the retrieval sample's human pass over three papers' reports (§3 row 5),
the G1/G2 human review, and two material gaps — the second paper's
version edges and the author-draft-versus-mentor-copy edge type. **The
competitor run's budget approval and runbook execution (§3 row 6) happened on
2026-11-04** — below, and in
[LC-P2-18 live run](../acceptance/LC-P2-18-live-run.md).

**Date:** 2026-11-04 · **the competitor baseline's live run happened: both
sides ran for real on one task package, the six conditions hold, and the
spend was a small fraction of its ceiling.**

The pinned paper-qa at the re-pinned `57e89f7223b0960d5ee5ea048c69e3c47e088572`
(full clone, the pin an ancestor of the remote tip `c692d0d`, verified 2026-11-04)
and our side, driven through the LC-P2-01 model-call path under both consent
gates with one single-use approval per call, ran the same twelve document-QA
cases over the package whose manifest is `eda2a4f9b4174dfc…`; recovery ran as
our side's real crash matrix (4/4 held, no model called) and as the competitor's
declared absent surface. **The alignment is comparable — all six conditions met**
— and the comparison document's pairs carry no winner's language:
`recovery-correctness 4/4 against 0/4`, `unsupported-claim-detection 1/1 against
1/1`; task 1 prints no pair, because our side's 69/89 cell exactness and the
competitor's 183/232 statistic recall are different denominators on purpose.
**The owner corrected the model mid-run** to `MiniMax-M3.1-Flash` (the live run
was stopped, the approval file updated, and both sides re-run on the declared
model); the operator's new key file's first key probed `ok` through the
providers layer's own probe and the third line's key was not probed, as the
instruction ordered. Three machinery defects the dry pipeline could not reach
were fixed with witnesses — the side documents named no fixtures, the live seam
read a question key nothing produces, and an empty cells list was refused where
the empty fixture's own key declares none (now scored 0/0, the recall rule's
reading of the same key; mutation-checked). The spend was a small fraction of
the USD 50.00 ceiling; the token counts and the uncounted lines are in the
record. The run's raw artifacts live outside the repository at
`E:/labcairn-local/lc-p2-18-run/2026-11-04/`.
Record: [LC-P2-18 live run](../acceptance/LC-P2-18-live-run.md).

**2026-11-03 · the chain's fourth ring has been opened, and it says the
advice mostly did not land.**

**Five assessments are in `followup_assessments`, all five
`not_established`.** They were written through `record_assessment` — the door
whose `issue_key` hole closed the same day — with `basis=revised_manuscript`,
`assessor_kind=model` and evidence refs that each name a version and a paragraph
address. Three are graded `observed`, because the next draft carries the commented
paragraph **byte for byte**, so the omission the advisor named is seen rather than
concluded; two are `inferred`, because the passage moved and the reading rests on a
nearest match at similarity 0.177 and 0.125. **The similarity numbers locate the
paragraph; they are not the verdict.** Record:
[LC-P2-11 fourth ring](../acceptance/LC-P2-11-fourth-ring.md).

**The finding is the funnel, not the five.** As measured then over the `0019`
store: of the 32 comment keys the confirmed rules were bound to, **14 carried no
anchored words** and **9 sat on the newest draft of their project**, so **five of
the sixteen comment-derived rules could be judged
and eleven could not** — each named in the record with the test that failed it.
**And none of the eight revision-derived rules can be read this way at all:** all
thirty of their cases have an empty rejected view, because the mentor wrote his
instruction **as a new paragraph**, so there is no earlier wording to compare
against and no corresponding place in a later draft. The distillation chose the
longest inserted text, and that chose his notes.

**Two questions this leaves open, and neither is mine to settle.** *One:* in this
material a "later version" is often the advisor's marked-up copy rather than the
author's next draft — pilot-1's `v03 → v03-copy` step is a month later by the
documents' own clock and carries up to **38** tracked insertions by him at one
paragraph, so reading it as the advice borne out would credit the advice with its
own restatement. Whether the chain's edges should be typed, or such an edge
shouldn't exist, is the owner's call. *Two:* as measured then, **24 of the store's
80 comment rows stored `sha256("")`** as their anchor digest — **16 of them under
`anchor_status='resolved'`** (seven of those 16 were bound to confirmed rules) —
so `anchor_state` could report `fresh` over an anchor that held nothing.
**That debt is closed**: the reader fix, the `position` status and the SOW (2)
correction landed, and the store as corrected holds **no such row** — zero
empty-text `resolved` rows and zero `sha256("")` digests, measured 2026-11-04.

**What the five rows do not change:** the retrieval still serves **9** rules and
reports **15** unserved, re-measured after the write. An assessment is a judgement
about a case, not a judgement that a comment was answered.

**Date:** 2026-11-03 · **the evaluation harness now runs in CI on a weekly
schedule, over the five classes it can run offline.**

`python.yml` gained a `schedule` trigger and an `evaluation` job. On the
schedule event `lint` and the sixteen shard jobs are skipped, so the run
spends one job; the job runs `python -m tests.evaluation --classes
unit,integration,negative,e2e,repository`, prints the report to the log and
uploads it as an artifact. It is **not** a required check, and it cannot be
one: GitHub fires a schedule only from the default branch, so branch
protection never sees it. The fifth protocol class is `NOT SELECTED` and is
discharged by `provider-smoke.yml` under the owner's 2026-10-28 ruling. The
choice between a weekly schedule, a per-merge push and a pull-request job
that could be required is still the owner's, as is the runner cost.

> **Dated snapshot — true when written, superseded since.** The sentence above
> was written 2026-11-03, when `python.yml` had no `lint` job of its own and
> a push started the shard legs alone. Since 2026-11-02
> (`7afe1763974b54c220e61ab051db23a058c34bc2`) a push also carried `lint`,
> and since 2026-11-15 (the `test_cli.py` split, which rebalanced the
> partition to `shard: [0, 1, 2, 3, 4, 5]`, at
> `f9ab26cf2556336a29d71235933ed547270aa2fd`) a push starts the thirteen
> python jobs — the twelve shard legs and `lint` — and since 2026-12-07, when
> the owner took the matrix to `[0, 1, 2, 3, 4, 5, 6, 7]`, seventeen — the
> sixteen shard legs and `lint`. The count lives in
> `.github/CI.md`; re-read it with
> `gh api repos/gg320324492-lgtm/labcairn/branches/main/protection --jq '.required_status_checks.contexts | length'`.

Measured locally on 2026-11-03: the default all-class run exits 2 (the fifth
class is `NOT RUN`) in 2456.8 s; `--classes unit` passes 1789/1789 and still
exits 1 because the blockers become `NOT_EVALUATED`, which is why the job
selects all five offline classes. Five mutations of the new witness were
caught. Record: [LC-P1-13 evaluation in CI](../plans/LC-P1-13-evaluation-ci.md).

**Date:** 2026-11-02 · **the artifact ledger and the outbound-consent
bridge are durable, the blind evaluation's preparation is
mutation-verified twice, and five acceptance records carry an
independent review.**

**The artifact ledger is durable, closing a G2 debt.**
`ArtifactLedger` was a list in the process that made it: the read-time digest
check was real, but a restart lost the record. It now writes through
`SqliteArtifactLedgerStore` into `artifact_ledger_entries` (migration 0022), and
a new instance on the same database reads the stored canonical payload back and
re-hashes it. `ArtifactLedger()` stays in memory and `Orchestrator` gained an
optional `ledger=` parameter, so no existing caller changed behaviour. Seven
witnesses — new instance, engine restart, tampered payload, re-run history,
canonical payload, foreign digest algorithm, ledger isolation — and six
mutations, each caught by its own test; four further mutations were applied
independently by the coordinator, all caught. **The shard cost for the new test
file is not measured: it belongs to a runner**, and
`test_the_recorded_costs_cover_every_test_file` is red for that reason alone.
Record: [LC-P1-06 artifact ledger](../acceptance/LC-P1-06-artifact-ledger.md).

**ADR-0006's outbound-consent bridge closes a Phase 1 debt.** The
provider layer could send without the permission layer's decision;
`PydanticAiModelProvider` now **cannot be constructed without an
`OutboundConsent` port**, and `send` refuses before the transport when
the decision is missing, pending, expired or already spent. The
decision crosses as a **value**, not an import — the vocabularies stay
disjoint. 8 witnesses; 5 self-reported mutations and 4 independent
ones, all caught. [LC-P1-03 outbound bridge](../acceptance/LC-P1-03-outbound-bridge.md).

---

**Date:** 2026-11-02 · **the blind evaluation's preparation is built and
mutation-verified twice, and five acceptance records carry an
independent review.**

**CI: lint is one job of its own, and the Ubuntu slow file is diagnosed.**
The three static checks (`ruff check .`, `ruff format --check .`,
`mypy --strict`) moved out of the ten shard jobs into one `lint` job on
Ubuntu (the matrix as it stood at `main` = `75748d9a6778fa7122274f91df95470eb010c38c`); `python-quality` jobs
now run pytest only. The witness in
`tests/test_ci_shard_coverage.py` checks the new job's name, its absence of
a matrix, that all three commands live there, that no shard job repeats
them, and that no two jobs share a check name. What this entry said on
2026-11-02 — that the new name reports without blocking until the owner lists
it — has been overtaken: **`lint` is a required check**, one of the **seventeen
required contexts** read from GitHub on 2026-11-18 at
`f11fc332278de65c5db8d4d7bb997d10b50e3c75` with `gh api
repos/gg320324492-lgtm/labcairn/branches/main/protection --jq
'.required_status_checks.contexts | length'`, which prints **17** for the
current six-shard matrix (it printed **15** at the 2026-11-11 reading, when
the matrix was five shards; the list in `.github/CI.md` carries both
readings), and the
same call's list names `lint` among them. **When the owner added it is not
recorded anywhere in this repository** — only that the 2026-11-02 sentence was
true when written and is not true now — and that gap is the finding: a setting
outside the repository changed, a current pointer kept asserting the old state,
and nothing read GitHub. `.github/CI.md` now carries the list with its command
and the revision it was read at
(`f11fc332278de65c5db8d4d7bb997d10b50e3c75`), and
`tests/test_ci_shard_coverage.py` requires every required-check claim in this
file to name that revision in its own paragraph. **The wall-clock expectation
is unchanged** — the
wait is the slowest shard, and lint finishes before it; the split removes
ten duplicate runs, not minutes. None of it is measured on a runner yet.
`tests/test_cli.py` is Ubuntu shard 0's only file (325.8s against four
264.7s shards at `89715e4`); it is slow because 95 end-to-end tests start
real console-script processes, in the fixture setup as well, and it is not
the wall-clock bottleneck — Windows shards cost 844s each. The diagnosis
and the options, with their risks, are in `.github/CI.md`; the test file
was not changed.

**LC-P2-14's mechanical preparation is built.** Four pieces
(`tests/evaluation/arms.py`, `split_check.py`, `blind_sheet.py`,
`significance.py`): the protocol's five arms as data a configuration is
measured against (`assess_configuration` refuses a wrong model, a
missing budget, a broken additive chain, an arm that sees what its
predecessor sees); a by-paper leak check over the whole corpus (a paper
on both sides, an entry with no side, an entry on the wrong side, a
rule built on an evaluated paper, a side the checker does not know —
each named); an anonymous blind sheet that refuses a document carrying
an arm key rather than cleaning it; and a paired sign test whose
not-significant verdict is a **first-class outcome** — small
denominator (below `MIN_PAIRS=10`) is not significant by rule with no
p-value computed, all-ties says "no evidence either way", p at or above
alpha renders with its numbers, and every significant row carries its
denominator. 64 witnesses; **47 self-reported mutations, all caught
after two survivors demanded dedicated witnesses; 4 more mutations
independently applied by the coordinator, all caught.**

**Five acceptance records carry an independent review**
(`docs/acceptance/LC-P2-{02,07,09,10,16}-review.md`): every mutation in
the reviewed records re-applied by a session that built none of them,
every witness watched. LC-P2-02/07/09 hold; LC-P2-10/16 hold with
notes (one witness's attribution was stated wrongly though its
property holds; one mutation needs a qualifier that its evidence
arrives through the store's refusal). The reviews are records of the
checking, not of new work.

---

**Date:** 2026-11-02 · **the reader reports one change once, the
peer-review loop has its judgement half, and the P1 baseline is frozen.**

**The reader's double-read is fixed, and the corpus carries the shape.**
A paragraph whose run carries a drawing — Word's `mc:AlternateContent`,
a `Choice` and a `Fallback` each wrapping a text box — had its inner
revisions reported a second time by the outer paragraph's walk: 243
events where the file holds 239 addresses. The walk now reports a
revision only from the nearest containing paragraph, and the corpus
carries the shape as fixture 30, so the corpus-wide witnesses catch the
defect by construction. **Verified on the real file both ways**: 243
before, 239 after, 239 real addresses; the pilot's chain was checked
unpolluted (the writer's idempotent insert had absorbed the duplicates).

**The peer-review loop has its judgement half.** The reply (a record of
what was said) had no judgement over it; `reply_settlements` (migration
0020) and `settle_reply` add one. A response whose claimed experiment
the manuscript does not contain is refused or held **by name**; an
unjudged reply stays unsettled; the change is placed or the settlement
says it could not be; and a disagreement between the chain's judgement
and a settlement is shown as **two sides**, not resolved by recency. **A
model may put a settlement forward and may not decide one.**

**And the P1 baseline is frozen.** The phase's exit gate had no
denominator; it has one now — `docs/acceptance/LC-P2-00-baseline.json`,
measured on `db39f58` offline, five gate classes, four measured metrics,
the real-provider smoke honestly NOT RUN, and `model: ""` rather than an
invented name. **A run on this tree compares on all six conditions**, a
doctored run and a doctored baseline are each refused, and the record
says what the numbers do not establish.

---

**Date:** 2026-11-01 · **the chain's two middle rings are filled on the
owner's own workspace, and the memory serves one rule where it served
none.**

**The two middle rings were empty.** The chain held 80 comments, 18
confirmed rules and 32 of their sources, and **no change and no
judgement at all** — so the retrieval, which serves a rule only on
sources a judgement says were answered, served **nothing** and reported
all sixteen rules as withdrawn.

**They are not empty now.** The first paper's files record **1528
changes**, the chain holds **1439** of them — the other 89 are the marks
an operation at a point leaves behind, and **the chain records changes
and not marks** — and **22 correspondences** were put forward: a comment
and the change in its own paragraph, which is the finest address the
material gives.

**And the owner judged the ten that a rule was waiting on: two hold,
eight do not.** So the memory serves **one** rule — the one about how
the chapters follow the research question — and it reports the other
fifteen with their reasons. **One out of sixteen is the honest
number**: of the mentor's forty-six comments on the first paper, the
ones a later version really answered are few, and **a memory that
served all sixteen would be serving rules the chain cannot show to have
been applied** — which is the difference between absorbing the mentor's
judgement and arranging it.

**The second paper contributes none of them, and the chain says why.**
Its three versions have **no version edge** — the material does not say
which came first, so the chain does not order them — and **a change
travels an edge**. Its fourteen rule sources have no candidate either.
**Its eight rules stay unserved, and the memory says so.**

**And the owner ruled on what a wrong judgement becomes.** A judgement
on the chain is a fact and is never rewritten: **a second judgement on
the same correspondence does not undo the first**, and a judgement that
turns out to be wrong is corrected **on the rule** — withdrawn,
disputed or superseded — and not on the chain. The retrieval's own
docstring had said a re-judgement brings the rule back, and **no writer
does that**; the sentence had no carrying and is gone.

**And the ruling exposed a lie in the chain's own listing.** The
proposal that led to a judgement stays on the chain after somebody has
judged it, and the listing read the states in the order they arrived, so
**eight judged comments were reported as "a judgement is
outstanding"**. **A judgement now outranks a proposal**, and the
comment stays on the listing either way.

---

**And the phase's whole status is in one ticket.**
[`docs/plans/PHASE_2-work-orders.md`](../plans/PHASE_2-work-orders.md) —
**eight pieces merged**, **six left**, and **the exit gate's denominator
does not exist yet**: the harness can read a frozen P1 baseline and no
such document is in the tree.

---
**Date:** 2026-11-01 · **Branch:** `main` — **the guidance line is merged,
and the second body of material is read and in the chain.**

**PR #135 is merged.** The three workbench views, the loop on demand,
`revision_events`, the record of the three bodies of material, and **the
two defects the second corpus forced** — a comment whose range spans
paragraphs no longer stores an end offset borrowed from another
paragraph, and a rule's scope never quotes the empty string as the
advisor's words. The merge commit is on `main`.

**And two more pieces the owner asked for are on `main` too.** **The
chain's issue keys have an outlet** — `read_issue_keys` is the layer's
own read, it answers with the chain's own keys and nothing else, it
refuses a project the chain does not hold and a version that does not
belong to it, and the order is sorted because the chain's rows carry no
time and no sequence. **And a card has an address of its own**: made of
the issue key, the feedback id and the version id, minted by the
product from the chain, with no parameter through which a caller could
supply one — and the review checks it, so a card whose address names a
comment the chain does not hold is refused by name.

**The second corpus is in the product, as a second project.** It is a
**different paper** — a composting study, not the drinking-water one —
so it is `proj-pilot-2` with its own grant, and the first project's
seventeen versions and forty-six comments are untouched. **Three versions,
thirty-four comments.**

**Three advisors marked it at three different levels**: one wrote beside
the text word by word (25 comments, 349 revisions); one **rewrote
silently** (58 revisions, **no comment at all**); one **criticised the
paper as a whole** (9 comments, **four of them attached to no
passage**). **So a card about a word and a card about the whole paper
are not the same card**, and a product that says it holds a "feedback
chain" has to hold every form of it.

**The reading was done by three independent sessions** — two blind
readers and an arbiter, none seeing another's work: **28 of 34 agreed,
0.8235**, against the first corpus's 0.9167. **Every disagreement is in
one advisor's file**, and the two readers independently named the same
three places where the guide does not settle the question — **the lower
number is a fact about the guide, not about the readings**. The arbiter
followed one reader on each of the six, gave no third label, returned
no `unknown`, and **named five places the guide does not settle** for
the owner rather than patching them.

**The distillation ran** — one request, four thousand tokens, under the
owner's own approval — and **eight candidate rules came back**, each
with a **truthful scope**: five name the text the comment was written
against, one names a case whose anchor resolved to an empty text, and
three name the cases the reader could not place, with the chain's
reason. **Not one quotes the empty string as the advisor's words**,
which is what six of the pilot's eight confirmed rules do. **They are
candidates**: the proposer is `model_proposal`, so the owner's word is
the only word that can move them.

**And the rules cross-confirm across advisors.** Corpus-1's eight
confirmed rules cover seven issue types, and **corpus-2's comments
corroborate seven of the eight rules** — a different advisor, a
different paper, a different field. The one that is not corroborated
is the rule about reporting a mean without the distribution, and the
second corpus simply never raises it: **absence is not refutation**.

**The first chain held the same false address** — three rows, and
**three confirmed rules cite them as their cases**. The anchor's text
hash is the same before and after the fix, so re-recording would have
kept the old row; those three rows were rewritten with what the fixed
reader reports, and **the eight rules with their eighteen sources are
exactly what they were**.

**The record is `docs/acceptance/second-corpus-absorption.md`**, and it
carries the counts, the two fixes, the guide's five unsettled places,
and the numbers **re-measured against the store rather than carried
forward**.

**The two pieces the owner asked for on top of that are on `main`
too**, merged as PR #136. **The chain's issue keys have an outlet** —
`read_issue_keys` is the layer's own read, it answers with the chain's
own keys and nothing else, it refuses a project the chain does not hold
and a version that does not belong to it, and the order is sorted
because the chain's rows carry no time and no sequence. **And a card
has an address of its own**: made of the issue key, the feedback id and
the version id, minted by the product from the chain, with no parameter
through which a caller could supply one — and the review checks it, so
a card whose address names a comment the chain does not hold is refused
by name.

**Three of the mutations were re-applied independently** and each
reddened exactly the witness that holds the property. **The suite, run
on the tree and compared with the base commit's**: every failure is
one the base has too, and **4410 pass against the base's 4324**. The
**witness ledger over both merges**: **LOST -- none**, 2864 → 2926
test functions.

**And every delivery branch is gone** — locally and on the remote —
because a branch that outlives its work is a second place to look for
the same code. `main` is the only branch left.

**Two more bindings the material pointed at, merged as PR #139.**
**The rules name the checks that decide them** — a check is a decidable
question and its pass criterion, two fields and both required; it lives
beside the rules it decides and **not in the chain**, because a checklist
written down in advance is not the mentor's material; the binding names
the rule's *version*, because a rewording is not a carry-over; and
**what a model proposes, a person confirms**, so a rule may name only a
confirmed check. **And the reply holds the objection and the answer** —
the fourth shape of feedback the chain could not hold, one row with
both halves so the schema can insist on both, **and no address into the
manuscript, because the material has none**.

**Date:** 2026-10-31 · **Branch:** `claude/p2-lc-p2-10-plans` — **the first
real request went through, and the pilot's readers are three independent
sessions.**

**The first real model request is done.** A request with a schema, against
the owner's own MiniMax endpoint, under an approval a person granted,
with the ceiling the owner set: **one request, four thousand tokens, and
no money ceiling** (MiniMax had no published price table then, and a money
ceiling nobody can measure fails closed — it would have refused the
request). **[Priced 2026-11-16:]** MiniMax has since published the
`MiniMax-M3.1-Flash` price table (CNY 1 / 1M input, CNY 4 / 1M output,
CNY 0.1 / 1M cached input; minimax.cn; USD $0.15 / $0.60 / $0.015 on
minimax.io), and the owner's account runs on a prepaid token plan, so a
measurable money ceiling now exists for future runs. The
transmit gate refused twice before it permitted anything, and each
refusal named its remedy: the grant's scope did not reach the material,
and then the approval's task scope did not match. **The answer was
decoded against the schema it was asked for, the approval was consumed
exactly once, and the exchange landed with digests and counts and the
credential by its fingerprint** — the token counts are *known* for the
first time against a real provider, which is the fourth probe defect
fixed. Three earlier approvals were granted and never spent, because
every refusal happened before the spend. **The request deliberately
carried no manuscript**: the owner chose a material-free first request,
and the model answered honestly — *"No manuscript or revision materials
were provided for evaluation."* The pilot's task book is
`docs/plans/PHASE_2-pilot-task-breakdown.md`.

**The material is in a library of its own, outside the repository.**
`E:\labcairn-local\materials-library` holds the owner's paper: the
versions under descriptive names (`v03-chinese-draft.docx`,
`v05b-variant-1-chinese-draft.docx`, `en-translation-copy-v09.pdf`), the
advisor's comments and the tracked revisions **extracted per version**
with the product's own OOXML reader, the annotation guide beside them,
the untouched archive, and a manifest recording every file's original
name, size and SHA-256. **Nothing of the paper is in the repository** — a sentence
this file had no right to print as a plain fact: on 2026-11-03 an audit found it
standing in this very paragraph while the file itself quoted two of the advisor's
comments and named the group's own writing template in its words, and two acceptance
records carried a distilled rule statement of 76 characters and the manuscript
paragraph a tracked change was made in. The quotations are gone, replaced by their
lengths and digests; **the claim is now watched** by a per-file pin and a policy cap
in `tests/test_no_reference_leakage.py`, and what that machinery cannot see is stated
in [LC-P2-11: the material's words out of the records](../acceptance/LC-P2-11-material-words-out-of-the-records.md).
**The two stale Office lock files were kept rather than deleted.** The
advisor's comments are where the pilot's work is: version 8's are
pasted references, and versions 3, 4, 4(2) and 5(1) carry the real
critique -- one asks for a quantity to be shown with its data, the other to move a
passage into the discussion (**the words are not carried here**: removed 4 fragments: 6 characters sha256 `c76d441c2913`, 8 characters sha256 `9a9fa445787f`, 15 characters sha256 `7204c3f5aee6`, 2 characters sha256 `2908f90181d4`; the store
keeps each under its own `feedback_id`) -- alongside a few whose reading is genuinely arguable, which is
where a blind-reading number has meaning.

**The pilot's readers are three independent sessions** — two blind
readers and a third, the arbiter — each in its own directory, blind to
each other's work, and each working the corpus by a different route: one
by the taxonomy, one by the requirement first and the label second. **This
is the arrangement the annotation guide already used for the gold set**,
and §1.0 of that guide says what the number is and is not: it measures
**how far two independent readings of the same material converge**, and
**not how far two people would agree**. The pilot's record will say the
same, where it reports the number.

**The branch's own reds are three, and two are repaired.** `mypy
--strict` over `src` and `tests` was red on ten counts, all in LC-P2-11's
and LC-P2-12's own test files; the checked-in TypeScript contract had not
been regenerated since LC-P2-01 added the `model_exchanged` event; and
twelve new test files were in **no gate class**, so the evaluation
harness reported their cases as entering no denominator. The first is
fixed, the second is regenerated, and the third is filed — each file under
the class its own marker declares and the protocol clause its cases
actually demonstrate. **All three were failing the CI that had already
run**: the first run stopped at `mypy --strict` with its pytest step
skipped, so nobody had seen the other two.

**The workbench's plan is written, and it is a plan.** The owner's
decision of 2026-10-31 was to fill the web interface in before any
desktop shell is considered — and the reason is measured, not asserted:
**Phase 2 has not moved the interface at all.** `web/package.json` still
says *"Phase 1 baseline skeleton, no product features yet"*, and the only
change under `web/` in the Phase 2 range is a regenerated TypeScript
contract. The plan is `docs/plans/LC-P2-16-task-breakdown.md`: the
contract's outlets first, the views second, the rules' confirmation door
and the loop's caller after them — and **the desktop shell stays in
Phase 3's packaging row**, with the licence question that a distribution
raises.

**The confirmation door is there.** A person can now stand behind a
claim (`labcairn task claim-attest`) and can settle a model's proposal
(`labcairn task proposal-confirm`) — which was the fifth gap the pilot's
own first proposal found: the machinery that moves a record's status was
tested twenty-seven times and **nothing in `src/` called it**. Building the
door turned up a **contradiction inside ADR-0016**: D2's promotion diagram
said a model proposal becomes `user_attested` when a person attests it,
and D2's own rule, and the record model's constructor, forbid exactly
that. The correction is the store's own answer, which had been in
`evidence/store.py`'s docstring all along — *a person writes their own
record, and the rule's is kept and marked*. The record is
`docs/acceptance/pilot-confirmation-door.md`, with six application-layer
witnesses, two CLI witnesses and seven mutations.

**The door's first version was caught by the threat model, and the
branch had a latent defect the CI's shard order hid.** C14 says *"no
product operation runs the ledger's checks"*; the door's first version
wrote the person's verdict onto the proposal's log, which meant calling
the ledger's verification write from a product module. **The store's own
design was the answer** — *a person writes their own record, and the
rule's is kept and marked* — so the door takes it and the threat model
and its witness are untouched. And the full suite on one machine found
that **the exchange event's payload schema was registered only where the
writer was imported**, so a process that only read events had no schema
for it and a stored exchange's payload was accepted unchecked — the
defect `runtime/event.py` names and the CI's separate shards never
exposed. The registration now sits in the runtime package's own import,
and the witness asks about it in a fresh interpreter.

**And the pilot's own proposal has been settled.** The owner confirmed
it on 2026-10-31 through the new command: the model's answer keeps its
identity (`model_proposal`, `planned`) and gains a C4 entry naming the
person and the verdict; the person's own record stands at the same address
as `user_attested`, and the proposal is superseded by it and **kept**. What
a report cites is the person's word, and the model's answer is beside it,
marked, and attributable to the model that said it.

**The store boundary is fixed, and the witness is green.** Seven domain
modules — `labcairn.guidance.{rules,retrieval,distil}` and
`labcairn.roles.{spec,guidance,critique,trajectory}` — read the store
directly, outside the application layer, and the repository's own witness
said so. **The application layer owns those reads and writes now**:
`src/labcairn/application/guidance.py` for the memory's rules,
`src/labcairn/application/roles.py` for the role contracts, and
`src/labcairn/application/chain.py` for the chain's own facts. **The rules
about words and people did not move**: the closed vocabulary, the second
reader and the reason a dispute must carry are still where they were, and
the *transitions* are the layer's, because a row may not hold a state the
memory forbids. Fourteen new operations are witnessed one each in
`tests/test_application_layer.py`, and the companion witness now proves
that the three new layer modules really do reach the store, so the
recorded set cannot become a set that says nothing.

**What is still red, and what it needs.** One witness in the CI is still
red, and it is not a repair: the shard costs were measured before this
branch's changes, so the shard-coverage witness asks for a measurement of
the tree as it is now. **That is what the push buys** — the runner's own
log, re-measured against the tree that carries this work.

**The layer now exports what it holds, and the table that says so cannot
drift.** The fourteen operations the store-boundary work added are
exported from `labcairn.application` — the chain's five reads, the guidance
memory's seven, the role contracts' two — and the layer's capability table
lists every operation the package exports, **both ways**: an operation
that is exported but not listed is an operation whose permission a reader
cannot look up, and a row that names an operation the package no longer
has is a row describing a boundary that is not there. **Four operations
were missing from that table when the check was written**, which is the
size of the drift a reader would have had to notice alone, and the table
also gained a second table for the mentor line's own rows: those name no
path, so the permission that governs them is the material's, and it is
asked where the material is named.

**Exporting them turned up a cycle that the export had hidden.** The
contract types live in `labcairn.roles.models`, that module reaches for the
layer's refusal vocabulary at import time, and the layer's own operations
read those contract types — so the three are a circle, and **which side of
it breaks depends on which module a process imports first**. The suite
imported the contract module first and died in collection; an order that
imported the layer first would have passed. The layer now imports the
contract types where they are used rather than at the top of its module,
and a witness imports six orders in six processes of their own — **a test
that passes in the order it happens to use is not a test of the graph.**

**The chain's reads do not check the project's grant, and did not before
this branch either.** `papers/chain.py` never asked it, and the layer's
reads over it ask it no more than the module they replaced did; what
survived the move is the retrieval's own per-source check, which drops the
sources a reader may not reach (ADR-0003 C5). **So the merge preserved the
behaviour, and the gap is an old one rather than a regression** — it is
named here, and it is LC-P2-09's to close, because a project's grant is
what says who may read its material at all.

**A claim this file makes in several places was not accurate as written,
and the tree's half of it had no witness.** *"The tree carries no model
id, endpoint, price or capability claim — a fresh checkout cannot spend
money by accident"* was written here and in the LC-P2-01 record, and
**the second half of that sentence was true while the first was not**:
the tree does hold two public endpoints — `api.openai.com` and
`api.anthropic.com`, ADR-0019 §D2's *protocol defaults* — and model ids
in prose and in usage examples. **What the tree does not hold is a
route**: no configuration file, no price, no capability claim, and no
*authorised* supplier's model id or endpoint. The line between the two is
**whether the product reads it as configuration** — a docstring's string
is prose, a settings file's string is a route.

**And the tree's half had no witness at all**, while the product's half
did: the fake provider opens no socket, needs no key and needs no
environment; a provider with no probe record is refused before a request
is made; `httpx` is read out of `pyproject.toml` rather than out of the
installed environment. Six witnesses now read the checkout: that the
tree ships no configuration whatever, that the settings format's key set
is closed and carries no price or capability claim, that no module under
`src/` calls the ledger's price recorder, that the provider layer names
no endpoint beyond those two defaults, that a model can only enter the
product from the operator, and that the tracked `.env.example` carries
no value. **The claim is now narrower and true, and it is watched.**

**LC-P2-16's first subtask is landed: the contract carries the three
outlets.** The workbench cannot draw what the API does not carry, so the
routes come first — `/trajectory` (the advisor's comments, the edits that
answer them, and the state of each judgement, **tied to the comment it is
about**, because a reader that had to guess which state belonged to which
comment would be guessing), `/trajectory/graph` (the project's versions
and **only its accepted edges** — an edge nobody accepted is a proposal,
and a proposal may not decide an order), `/guidance/rules` and
`/guidance/rules/{rule_id}` (each rule with its state, its scope, its
source bindings and **its counterexamples**), and `/records` (the task's
own evidence records, each carrying whose words it is — a model's proposal
and a person's attestation side by side, which is the whole point of the
proposals panel). Every handler calls one application-layer operation and
returns the layer's own objects, so no shape is spelled a second time.

**Reading the records needed a way in that the layer owns, and it was
authorized rather than taken.** The evidence ledger had write operations
and no read: the only way to read a task's records was the store's own
`load_task_records`, which `application/reports.py` uses internally, and a
route that reached past the layer would be a route the capability model
does not reach. So `list_task_records` was added to
`application/evidence.py` — asking the policy about **the task's own
area**, the same resource and the same question `read_task_state` asks,
because a record belongs to the task and names no path of its own. **The
mentor line's own rows are not asked that**: they name no path either,
and the permission that governs them is the material's, asked where the
material is named (ADR-0003 C5).

**Two of the eleven mutations were re-applied here, and both were
caught.** The capability check taken off `list_task_records` turned the
route from a refusal into a 200, and a task-area check put on the mentor
route turned it from a 200 into a 403 — **so the two witnesses that say
what the routes do and do not ask are the ones that go red when the
answer changes.** And the shard costs are measured again from the
runner's own log: **Ubuntu's balance factor was 1.603, was 1.224 after the
first measurement, and is 1.535 now** — the rule door's eleven console
witnesses made `tests/test_cli.py` the heavier file it already was — while
Windows stays at 1.000, and the witness that had been red for the whole
branch is green — and the factor moved again when the costs were measured
once the batch's own new test file was in it.

**And Ubuntu's slack is eighty-seven seconds.** That is the margin the
partition has left before a changed file could unbalance it, and
`tests/test_cli.py` costs 300 seconds of a 1,268-second suite: **the next
piece of work that touches that file owes another runner measurement.** The
number moved because the costs were measured again on a runner once the
batch's own new test file was in it — the balance factor went from 1.603
through 1.535 to **1.240** as the distribution evened out. **A partition
with that much slack still wants a different number of shards or a cheaper
`test_cli.py`, and both are the owner's call** — the same call the branch
made in October, with a different number on it.

**And one kind of citation in the threat model has no witness.** The write
enumeration reads the tree and asks the document whether it describes
every write, so a write's citation cannot drift far without something
noticing. **A citation that names something other than a write is not
watched that way**: the local socket probe's citation pointed at a figure
command's docstring for months, and the only witness that read it checked
that the line was inside the file. **A document that cites a place is
making a claim about that place**, and the claim wants a witness of its
own — the identifier the sentence names has to appear at the line the
citation names. That witness does not exist yet; it is the next piece of
work, and it is the kind of gap this branch keeps finding: a check that
runs, reporting a green answer, about something narrower than the claim.

**The new route found a hole in the pinned clock, and the hole was in the
test's own metaclass.** `/guidance/rules` serves the guidance memory's
rules, and a rule carries the moment it was proposed and the moment it was
confirmed — so FastAPI builds a schema for a `datetime` when the service
starts. The demonstration that pins every clock in the product's process
replaces the `datetime` every module names with `Pinned`, a `datetime`
subclass whose metaclass knew how to answer `isinstance` and nothing
else — so the schema could not be built, **the service could not start,
and the demonstration that was supposed to watch it failed instead.** The
fix is in the metaclass: the pinned clock answers with the real
`datetime`'s schema, because it *is* a datetime. **Nothing in the product
changed**, and the witness that caught it was the one that runs the
demonstration at two hours eighteen apart — which is exactly what it is
for.

**Two things the route's author measured, and both are worth keeping.**
**FastAPI 0.151's `app.routes` holds `_IncludedRouter` objects, which have
no `.path`** — so *"the route is on the service"* cannot be asserted with
`route.path`, and the service's own OpenAPI path table is where it is.
And **pydantic v2 refuses any subclass of `datetime`** unless that class
implements `__get_pydantic_core_schema__` — so **replacing the clock with
a `datetime` subclass is a legitimate state of the product**, and a model
that carries a timestamp has to be able to live in it. That is why the fix
is in the metaclass and not in the model. **The scope of the fix is the
narrower one, and the route's author measured it rather than assumed it:**
the model that broke is the guidance memory's own dataclass, whose
`datetime` is a bare annotation the pinning replaces. A pydantic model that
names `AwareDatetime` never had the problem — that alias's `datetime` lives
in pydantic's module and the pinning never reaches it — and
`EvidenceRecord` is written that way. **So the dividing line is the one the
modules already draw: a domain model does not import pydantic**, and a
model that cannot name pydantic's types has to be able to live in a world
where `datetime` is a subclass.

**The owner's third body of material carries a feedback shape the
ledger does not hold.** The first corpus's feedback was *comments* -- the
advisor's words beside the text. The second carried the advisor's
*marked-up versions*. The third carries a third shape: **the reviewer's
edits are written into the text** -- 897 tracked insertions and deletions by
one reviewer across five copies, with no sentence of explanation anywhere
-- **and the author's answers are in their own files**, paired comment by
comment, seven pairs, each naming the lines it is about.

**So there are three shapes of feedback and the chain's model holds one.**
The chain's `feedback_events` hold words written beside the text; the
author's own edits are `edit_action`s. **A reviewer's edit in the text is
neither**: it is somebody else's hand, it carries no reason, and its
meaning is the change itself. Rules can be distilled from it -- *what the
reviewer changed, and where* is the standard -- but **nothing in the
ledger holds it yet**. And the paired answers hold something the ledger
holds not at all: **a decision and its reasoning together**, which is the
only place in the material where the author's own judgement is on the
record. The corpus is outside the repository, in the library, with the
reviewer's edits extracted per paragraph and the seven pairs extracted
beside them.

**And the second corpus carries the thing this project is for: the
group's own writing-skills specification.** Two documents sit in its
`advisor-guidance/` folder, and one of them is the group's own writing-skills
template -- and it says so in its own words, calling itself the default writing
rules and giving a default execution flow (**those lines are not carried here**:
removed 7 fragments: 6 characters sha256 `716ee4f190f0`, 2 characters sha256 `62b95daecb7f`, 4 characters sha256 `9b56439d2376`, 6 characters sha256 `8d7974b785da`, 2 characters sha256 `844b8cc8dff7`, 6 characters sha256 `f415fc001ba3`, 3 characters sha256 `ac92f3ba67fc`; the library holds the file). **The project set out to turn an advisor into
skills, and the group had already written a skill down.** Its shape is a
complete one: how to use it; three core principles (state the whole before
the parts, data before mechanism, results apart from discussion); a
one-page table of **what to do and what not to write**; **trigger
situations, a default output style and a five-step procedure**; six
sentence skeletons to fill in; **how little each section may get away
with, and the common mistake in each**; the figure and layout rules; a
**taboo list** (no "obviously", "significantly", "better" without a
number); and **a one-page check list to run before submitting**. The
material stays outside this repository; its paragraphs are extracted into
the library beside it.

**And the two kinds of rule agree with each other in more than one
place.** The eight rules distilled today from the advisor's own comments
and this written specification come from different directions -- one is a
norm written down in advance, the other is a judgement recovered from
where the advisor's hand went -- yet they meet: *results and discussion
apart* (the specification's third principle) against **the rule that the
explanatory belongs in the discussion**; *data first* and *write how much,
by how much* against **the rule that a mean alone is not a distribution**;
*comparisons must land on a relative quantity* against **the rule that
compares by relative efficiency, fall and recovery time**; *figures must
correspond to the text* against **the rule that a figure answers to the
experiment and to the whole**; and the taboo list's "no significant
without a number" against **the rule that a claim of necessity is made of
quantified data**. **Two independent sources meeting in five places is
the strongest thing this round produced.**

**The three advisors answer in three different ways, and the chain has to
hold all of them.** The second corpus's marked-up copies are not three
copies of one habit. One advisor changed the text in 349 places **and** wrote
25 comments; one changed the text in 58 places and wrote **no** comment at
all; one wrote 9 comments and changed **nothing**. **And the one who only
changed the text is the reviewer of the third corpus** -- the same
person, the same habit, in two batches of material. So the habit is
reproducible, and it is one of three.

**This is an answer to what the roles are.** It is not that three roles
stand for three advisors, and it is not that a role is one person's
style. **It is that feedback arrives in more than one form, and a product
that says it holds a "feedback chain" has to hold every form of it** --
the margin, the text itself, and the two together, where a comment and
the change it prompted may or may not correspond. **A model built for one
advisor's habit would be a model of that habit**, not of the chain.

**The material's own shape says something the product has to say out
loud.** The reviewer changed 897 pieces of text across five copies and wrote
**no sentence of explanation anywhere** -- the corpus holds **no comment in
any of its fifteen files**, so the chain's first link is empty for it. **That
is 897 demonstrations and no statements.** ADR-0016 D9 is the project's own
standing warning: *the system's agreement with the advisor's wording is a
risk metric, not a quality metric.* A system that distils rules from
silent edits learns "this advisor's prose looks like this" and then offers
it as guidance. **So the most valuable thing in this corpus may be the
opposite of what a design for it wants**: the mentor says nothing, and the
product's job is to say so.

**And the chain is not where this belongs.** ADR-0017's chain is the
mentor's exchange -- comment, change, judgement, assessment -- and its own
tables say what they hold: `feedback_events` is *a comment that is there*,
addressed into `word/comments.xml`; `edit_actions` names *the parent/child
pair it moved and who moved it* and **holds no text and no address**; and
`response_links` is *a judgement*, and names the edit it judges. **A
reviewer's edit is none of the three**: it is somebody else's hand in the
text, with no reason attached. The author's answer is a document, not a
judgement. **The tree already designed where it goes** -- ADR-0014 D8
declares four tables for the revision provenance and **two were built**;
`revision_events` and `document_spans` were designed and never written,
and the reader has produced the object since LC-P2-07 with nothing
consuming it. **897 events would also be the project's largest revision
benchmark yet** -- and the old metric could not see the difference that
matters, because 300 events in fourteen paragraphs and 300 events in three
hundred paragraphs are both "recall 1.0" to it.

**And the chain has no timestamps, which two independent readings found
the same way.** The chain's rows carry no time and no sequence, so *"read
them, in the order the paper was corrected"* **cannot be met from the
contract** -- a panel can only draw the order the service answered in, and
the only order that exists is the accepted edges'. But **the revisions
themselves are dated** -- the reviewer's 897 carry 2025-08-08, 2025-09-04
and the rest -- so **the order of the edits can be read and the order of
the comments cannot.** Those two sentences together are the whole of what
this corpus can say about time, and a product that says more than that is
guessing.

**And the loop's material is now the chain's, which has two
consequences the operator has to be told.** The loop **computes** the
material -- the comment's version, then the version's source, then the
source's workspace-relative path -- and **checks the caller's declaration
against it**, a difference refused by name (which of the three differs)
rather than silently replaced. **And the path the loop sends is the
workspace-relative one**, because that is the address it can prove: the
subject-scoped path the consent demonstration uses is not derivable from
the chain, and a loop that computed it would be inventing it. **So for
chain-originated material an operator's grant scope has to cover the
workspace path**, and an operator who has not updated their grant is
refused -- fail closed, but they must be told.

**One residue, and it is the owner's call.** The `subject_ref` is still
the caller's declaration. The grant checks it exactly against the
operator's grant, so a request can only use a grant made for the subject
it declares -- **but the loop does not check that the declared subject is
the chain's project.** Under the project-shaped scope convention that
residue is closed by construction, and it opens only if an operator
writes a scope broad over the workspace. **Closing it is one more check**
-- the declared subject against the chain's project id or pseudonym --
and it was left out because it changes what an operator may declare.

**And one of the measurements that came out of the material is a
warning about the measurements themselves.** A tracked change with **no text
in it** is not a change: Word's `w:ins` element can carry nothing at all,
which is what a cursor-level edit leaves behind, and it asserts nothing
about anyone's judgement. **And a change whose text is a single space is
not the same thing** -- that is an edit that wrote a space, and the
reviewer whose own review of the authors' revision was *"leave a space
before the reference number"* is making exactly that edit. The counts
therefore differ by what they count: **one advisor's 58 revisions carry
text in 32 of them, another advisor's 349 carry it in 56, and the rest are
spaces or empty marks.** So **"how many revisions" does not describe an
advisor** -- the same hand is a cursor on one paper and a sentence on
another -- **and a count that includes the empty marks is a number about
the file, not about the person.**

**And the two hands differ by an order of magnitude in the grain of a
single edit**: the median edit that carries text is two characters in one
advisor's marked-up copy and ten in another's, and on one paper that
advisor reaches for numbers a quarter of the time while on another he
reaches for prose and Latin abbreviations. **The standard follows the
manuscript as well as the advisor**, which is the strongest argument yet
for the group's template being a *general* version rather than the whole
of it: **a rule distilled from one paper has to say which paper it came
from**, and that is what the rule store's source binding is for.

**And the loop asks the model once for the whole run, which has a
consequence worth naming.** One answer carries all three roles'
judgements, so **role C reviews a card it has not seen** -- the document
that held the model's judgement did not hold the card. The alternative,
one call per role with each its own consent, needs the card to exist
before its consent can be asked for, and the order does not allow that;
the one-call form keeps the consent airtight. **So the choice is between a
card the critic has not read and a consent that cannot be asked for, and
the second is the worse one.** The consequence is written down rather than
glossed: **a card reviewed by a role that did not read it is not the
same claim as one reviewed after reading it**, and a report that cites
such a card should say so.

**And the contract carries no version's date either, so even the
edits' order cannot be drawn.** The revisions in this corpus *are* dated,
so the order the reviewer worked in is there to be read -- but the panel
draws no order for them, because the graph route carries a version's id
and nothing else. **A version that could say when it was written would
make the one order the material does have visible**; that is a route
change, and it is the owner's call.

**Two mistakes in the first extraction of this corpus, both corrected.**
The revisions were written with five fields and **without the addresses**,
and ADR-0014 D5 says a change is anchored by *part, element path, range and
hash* -- so that file could never have been the source of record, and the
re-extraction reads them from the reader instead. And the comment-answer
pairs were written **without saying who extracted them**, which would have
recorded one machine's reading as a machine-readable fact; the file now
names the extraction, the day, the method, and **that there was no second
reader and no arbiter** -- which is exactly what a first corpus's blind
readings do say, and why an id that does not say what it is gets read as a
person.

**And the reviewer here is the same person the second corpus carries** --
so his standards can be compared across two papers, which is what "the
rules get more precise" has to be measured against.

**The guidance memory holds its first eight confirmed rules, and every
one of them was learned from the advisor's own comments.** The pilot's
chain now holds 46 comments across 17 drafts -- the same 46 the blind
readings read -- and one real distillation run (one request, four
thousand tokens, under the owner's own approval) proposed eight candidate
rules from eighteen of those cases. The owner confirmed all eight
through the confirmation door, as the second reader the second-reader
rule demands -- the proposer was `model_proposal`, a name no person
signs, so the owner's word is the only word that could move them. The
rules live in the workspace's memory, outside this public repository;
what lands here is the fact and the counts.

**The distillation cost three model calls, not the one the owner
authorised, and the reason is recorded rather than buried.** The first
answer was lost to a bug in the operator script's own record
construction, and the second to a parsing line that read the answer
object's wrong attribute -- in both cases the wire had already carried
the request, so the money was spent and nothing came back. The exchange
event carries only the exchange's metadata, not the answer's text, so a
lost answer is lost for good. The third run wrote the answer to disk
before anything parsed it, and that is the rule now: **the answer lands
before anything reads it.**

**The rules' confirmation door is on the console and on the wire.** Aperson confirms or disputes a rule — `labcairn guidance rule-confirm
<rule_id> --verdict confirmed|disputed --user <who> [--reason <why>]`, and
`POST /guidance/rules/{rule_id}/confirm` — and **the second-reader rule
stays where the memory keeps it**: neither surface restates it, and a
mutation that made the console or the route bypass
`guidance.rules.confirm_rule` turned that surface's own witness red while
the other stayed green. The verdict vocabulary is in the request body's
**type**, so the regenerated TypeScript carries it and the workbench does
not hard-code it.

**And the door found a transaction hole in the layer.** The memory's writes
are flushed and left for the caller's unit of work to commit — **unlike the
papers layer's, which commits itself**, so the two styles coexist and a
caller that guesses wrong loses its write. The route was the first caller
to arrive without a unit, and **the rule it had just confirmed was back to
`candidate` the moment the request ended**: inside the request the answer
said `confirmed`, and the next request read `candidate`. The route holds
the unit now, and the two witnesses that watch the door read the rule back
**through another request**, because each request forks its own session.
The layer says so in its own docstring now, and which style a layer uses is
still not uniform — a thing to settle, and not this round's to settle.

**And the two surfaces refuse the same bad verdict in different shapes.**
The route's body check answers 422 in the schema's own vocabulary, the
route's own two refusals answer `arguments_invalid` at 403, and the
console answers `invalid_arguments`. **So one door has three refusal
shapes on it**, and a workbench has to know that before it draws the
panel. Whether they become one shape is the owner's call.

**The ORM writes a row in mapper order, not in dependency order.** The
chain's `EditActionRow` sorts before `FeedbackEventRow` — by the mapper
class names, not by the foreign keys — so a batch write that inserts both
has the edit's foreign key checked before the comment it points at
exists, and the batch is refused. **The product's own write path does not
hit it**, because it writes the rows one at a time; a test that writes
rows in one batch does. It is named here because the failure it produces
reads like a product defect and is not one.

**The pilot's business request went through too, with the paper in it.**
The second request carried **the advisor's comment, the passage it is
anchored to, and the paragraph it sits in** — 507 characters, named in the
approval's arguments and so bound by its digest, which the owner
authorised exactly that far. The material gate permitted it, the exchange
landed with the prompt's digest and the counts, the answer was decoded
against the schema it was asked for, the approval was consumed exactly
once, and **the answer entered the ledger as a `model_proposal` on
`planned`, bound to the address of the advisor's comment it speaks for.**
What the model said, and how it compares with the readings, is the
owner's paper's business and stays in the library — the repository is
public.

**Date:** 2026-10-31 · **Branch:** `claude/p2-lc-p2-10-plans` — **the first
live probe ran, and it found four defects in the provider layer.** The
pilot's probe against the operator's own OpenAI-compatible endpoint (the
model the operator named, the credential in a file outside the repository)
reported **all four capabilities unsupported** — while the endpoint answered
every question correctly and returned a complete usage block. Four defects,
all of one shape: **the probe spoke a wire form that no real endpoint
speaks.** A tool call's `arguments` arrive as a JSON *string*, and the
probe compared them to the schema undecoded. The prompted-output template
was the schema JSON itself, which pydantic-ai renders with `str.format` —
every brace of the schema read as a format field, and the request died with
`KeyError` before it was sent. Each probe ran in its own event loop while
the httpx client's transport pooled connections across them, so the second
request inherited a keep-alive connection from a closed loop and died with
`RuntimeError: Event loop is closed`. And the usage sniffer kept the
provider's block verbatim while LC-P1-01's parser reads LabCairn's
`input_tokens`/`output_tokens` — an OpenAI-compatible body says
`prompt_tokens`/`completion_tokens`, so every counter came back
`Unknown(PROVIDER_OMITTED)`. All four are fixed and witnessed, and the
live probe now reports **four of four ok**: the same endpoint, the same
model, the same credential, the only difference the tree. The acceptance
record is `docs/acceptance/LC-P1-03-probe-wire-fixes.md`; the witnesses are
five tests in `tests/test_provider_capabilities.py` and two in
`tests/test_provider_redaction.py`, and each of the four defects was
mutation-checked. **The blind spot was the test equipment as much as the
code**: the fake endpoint's fixtures all spoke LabCairn's vocabulary, so a
probe that assumed that vocabulary could not be caught by them. The fake
can now script a tool call's arguments as a JSON string, and the usage
fixtures speak the OpenAI names.

**Three independent read-only reviews came back** (LC-P2-11, LC-P2-12,
LC-P2-01), each in its own worktree with its own virtualenv, each tree
clean at the end: **every claim HOLDS**, every named witness re-checked by
a mutation re-applied to the tree, and every record's mutation count
reproduced. Their three weakest points are named in the acceptance
records. Two of the reviews found things that are not about the code:
`docs/plans/PHASE_2-review-points.md` carried **no LC-P2-11 section at
all** — the task breakdown's §7.6 obligation, unfulfilled until a reviewer
looked for it — and its LC-P2-01 row paired an import-surface witness with
an order witness, while the two that redden together are the two *order*
witnesses. Both are fixed in that file now, and the LC-P2-11 section
names ten claims with the mutations that break them.

**The branch's own reds were repaired.** `mypy --strict` over `src` and
`tests` was red on ten counts, all in LC-P2-11's and LC-P2-12's own test
files, and the checked-in TypeScript contract had not been regenerated
since LC-P2-01 added the `model_exchanged` event — one line, now
regenerated. **Both were failing the CI that had already run**: the first
run stopped at `mypy --strict` with the pytest step skipped, so nobody had
seen the second. The shard costs are re-measured from the last green
runner's log (`remeasure_shards.py 41110813867`): twelve new test files
had no measured cost, and the partition is rebuilt from the runner's
numbers rather than guessed.

**What is not done, on purpose.** One witness is still red —
`test_the_costs_belong_to_the_tree_they_were_measured_on` — because
`tests/test_store_events.py` changed on this branch and its cost exceeds
the partition's slack. Its fix is a runner measurement of the current
tree, and a runner measurement of the current tree is a push, and **a push
is the owner's call**. Everything else on this branch is green locally:
the whole suite, `mypy --strict` over 357 files, `ruff check`, and
`ruff format --check`.

**Decisions waiting for the owner** (each is a message, not a blocker):
(a) **the push** — which is also what the one red witness needs, and which
starts ten CI jobs; (b) the pilot's **annotators and arbiter** (two
readers and a third, none of them the same person); (c) the **grant's
scope and ceiling** for the first real request, which the probe has now
made possible and which is still a human's to set.

> **Dated snapshot — true when written, superseded since.** The ten jobs this
> entry counts were the whole of a push on 2026-10-31: `python.yml` had no
> `lint` job of its own then, so a push started the shard legs and nothing
> else. Since 2026-11-02 (`7afe1763974b54c220e61ab051db23a058c34bc2`, the
> commit that split `lint` out of the shard jobs) a push also carried `lint`,
> and since 2026-11-15 (the `test_cli.py` split, which rebalanced the
> partition to `shard: [0, 1, 2, 3, 4, 5]`, at
> `f9ab26cf2556336a29d71235933ed547270aa2fd`) the thirteen python jobs — the
> twelve shard legs and `lint` — are what a push starts; since 2026-12-07,
> when the owner took the matrix to `[0, 1, 2, 3, 4, 5, 6, 7]`, it is the
> seventeen python jobs — the sixteen shard legs and `lint`. `.github/CI.md` is
> where that count is written down. The ten is left as written because it is
> what the tree was then.

**Date:** 2026-10-31 · **Branch:** `claude/p2-lc-p2-10-plans` — **LC-P2-01,
the model-call path, is landed: T00–T07.** `src/labcairn/application/
model_request.py` is one operation, `request_model`, that turns "a model
may be asked" into an actual ask: the budget's preflight runs first
(because a refusal that cannot be measured should not cost the person
their approval), a schema request the provider's probe does not license
is refused at the same price — nothing — with never-probed and
probed-and-failed naming themselves as two refusals, the material gate
runs next and only a permitted request consumes the approval, and the
exchange lands in the event log as a `model_exchanged` annotation in the
provider layer's own wire form — digests and counts, the credential by
its fingerprint, no field a plaintext key could occupy. What came back
is judged, not accepted: an empty result is not a result, an undecodable
answer is a refusal naming what was expected, and the refusal does not
unstate the call. `record_model_proposal` in `application/evidence.py`
brings a model's answer into the ledger as a `model_proposal` on
`planned`, bound to the locator the write was given — the constructor,
not the path, holds the line to `planned`, and nothing writes the
creator field around it. `application/model_refusals.py` and the
`MODEL_REFUSALS` table name the path's four refusals in the layer's
vocabulary, closed against each other in both directions, with the path
raising through `model_refused`. `httpx` is a declared dependency at
`>=0.27,<1` (ADR-0019), and the tree carries no **route** to a supplier —
no configuration file, no price, no capability claim, and no authorised
supplier's model id or endpoint — so a fresh checkout cannot spend money by
accident. The witnesses are `tests/test_model_request_path.py`
(fifteen), `tests/test_model_request_demo.py` (two), and
`examples/model_request_demo.py`, which runs four scenes — consented,
budgeted, recorded, refused — against a real ingested material and the
scripted fake, **and nothing sent**. The acceptance record is
`docs/acceptance/LC-P2-01-acceptance.md`; the eleven review points are
in `docs/plans/PHASE_2-review-points.md`.

**Before this, LC-P2-12, the three-role guidance loop, landed:**
`src/labcairn/roles/`
carries `spec.py` (a role's contract as a **versioned row** — capabilities,
the five forbidden actions, purposes, budgets, abstain and escalation
conditions — with `require_allowed`/`refuse_forbidden` enforcing it and
`RoleOutput` stamping the version on every output),
`trajectory.py` (role A's candidates: no `comment_locator` field — the
shape itself refuses — advisor quotes verified verbatim on the chain,
versions ordered by walking accepted edges, forks and invented rounds
refused), `guidance.py` (role B's card: evidence required, claims bound
to the evidence they cite, facts and style separate, a rule cited **with
its counter-examples**, and the structured abstention that names what was
missing), `critique.py` (role C: every verdict `inferred`, no store row
written, and the counter-evidence **retrieved by C itself** through the
memory), `orchestration.py` (the routing tables as data — four ways in
for the critique and no fifth, a cost ceiling that fails closed, a retry
that is the same plan, and the append-only ledger of human decisions),
`refusals.py`, the `agent_role_specs` row and migration 0016. The
witnesses are `tests/test_agent_role_specs.py` (eight, including eleven
raw-`INSERT` schema refusals), `tests/test_role_trajectory.py` (three),
`tests/test_role_guidance.py` (five), `tests/test_role_critique.py`
(two), `tests/test_role_orchestration.py` (four),
`tests/test_guidance_loop_demo.py` (two), and
`examples/guidance_loop_demo.py`, which runs six scenes against a real
ingested material and a planted chain — **one priced call through
`FakeProvider`, and nothing sent**. The acceptance record is
`docs/acceptance/LC-P2-12-acceptance.md`; the thirteen review points are
in `docs/plans/PHASE_2-review-points.md`.

**The demonstration caught a mistake in its own planting.** The first
draft planted the chain by inserting `SourceRow`s for materials that did
not exist on disk, and scene four's counter-evidence came back empty:
the memory's retrieval resolves every source's reach at query time, and
a row whose file is not there refuses the reader. The demonstration now
ingests real text files through the product's own intake — the same
lesson the retrieval's witnesses taught, met again from the other side.

**What is not done, on purpose.** The shard costs are re-measured from a
runner's log (see the entry above), and one witness of that file is still
red for the reason given there. And no whole-suite run has been made on
the final tree since the machine's restart; the figures in the acceptance
records are local until then.

**Where the branch stands.** `main` is at `ed4e77b`; this branch carries
LC-P2-10, LC-P2-11, LC-P2-12 and LC-P2-01 and is pushed, with no pull
request opened beyond #133, which the owner has yet to merge.
**Decisions waiting for the owner** (each is a message, not a blocker):
(a) the push, and the merge of PR #133 — the four work orders ride one
branch; (b) the shard re-measurement against the next run's logs; (c)
the whole-suite re-run on the final tree, after the restart; (d) LC-P2-10's
three pilot decisions (the annotators, the papers, the corpus widening);
(e) the review of what LC-P2-11, LC-P2-12 and LC-P2-01 landed.

**Before this, LC-P2-11 — the mentor guidance memory — landed:**
`src/labcairn/guidance/`
carries `rules.py` (the closed state machine `candidate → confirmed \|
disputed \| withdrawn`; only a person moves a rule out of candidate, and
**the confirmer cannot be the proposer** — `model_proposal` included),
`distil.py` (the model's candidate, whose scope is assembled from the
cases' anchored text and whose example is the advisor's own words — it has
**no scope parameter to invent one through**), `retrieval.py` (every
source resolved against the chain **at the moment of the query** — found
in the chain, reachable through the consent layer, answered by a
judgement — and `invalidated_rules()` reporting, not silently dropping,
every rule a dead source takes down), `refusals.py`, the `GuidanceRule*`
rows and migration 0015. The witnesses are `tests/test_guidance_rules.py`
(twelve), `tests/test_guidance_retrieval.py` (fifteen),
`tests/test_guidance_distillation.py` (three),
`tests/test_guidance_memory_demo.py` (two), the migration suite's
raw-`INSERT` refusals, and `examples/guidance_memory_demo.py`, which runs
six scenes against a real chain. The acceptance record is
`docs/acceptance/LC-P2-11-acceptance.md`.

**The demonstration caught a mistake in the retrieval.** The first draft
required every served rule's sources to carry an answered judgement, and
the distillation's witnesses exposed it: a proposal's cases have usually
not been judged at all, so the requirement hid from the reviewer the very
thing they were to judge. The conditions split — a candidate stands on
sources found and in reach; a confirmed or disputed rule also requires the
judgement — and the split is written into `search_rules`'s docstring and
the acceptance record's §1.

**What is not done, on purpose.** Four new test files have no
runner-measured cost, so `test_ci_shard_coverage` is red **on purpose**
until `python .github/remeasure_shards.py <run-id>` runs against the next
run's logs. And no one-shot whole-suite run was made on the final tree:
the machine is still un-restarted, so the standing decision holds and the
evidence is local-incremental, anchored at `74f021e` plus the acceptance
record's own commit.

**`main` is `ed4e77b`** (PR #132, LC-P2-02) and **this branch is
thirty-four commits ahead of it** — twenty-eight of LC-P2-10 and six of
LC-P2-11 (`6bccfce` through `238c3a9`, plus this record's own commit).
**Nothing of the round was pushed and no new pull request was opened**;
PR #133 carries LC-P2-10 and stays as it is, and the LC-P2-11 work rides
the same branch on the owner's call.

**The decisions waiting for the owner** (none was taken, and none of the
work below them blocks): the push of the round; the shard re-measurement
for the four new test files; when PR #133 merges; the re-measurement of
the suite after the machine's restart; LC-P2-10's three pilot decisions —
the annotators, the manuscripts, the widened corpus; and the review of
what LC-P2-11 landed.

---

**Date:** 2026-10-31 · **Branch:** `claude/p2-lc-p2-10-plans` — LC-P2-10's
T00–T06: the label set, the annotation guide, the synthetic corpus and its
manifest, the agreement, the manifest's refusals, the acceptance record and
the shard costs, **and the annotations themselves**. **`main` is
`ed4e77b`** — the merge of PR #132, LC-P2-02 — **and this branch is
twenty-three commits ahead of it, every one of them LC-P2-10's.**
**Nothing of this round was pushed and no new pull request was opened**,
because a CI run is spent on a whole body of work rather than on each piece
of it, and that is the owner's call. PR #133 carries the work and is green.

**The full suite has not been measured as one run on the final tree, and
the reason is the machine, not the tree.** Two overnight attempts ended in
the same fingerprint — `0xC0000142`, Windows refusing to start a new
process, while this machine's nonpaged pool stands at 6.72 GB with 453
processes (a known driver leak; only a restart clears it). The judgement,
its five pieces of evidence and the chain that stands instead are in
`docs/acceptance/LC-P2-10-acceptance.md` §5; after a restart, one command
re-measures it: the project's temp rules, then `pytest` with a basetemp
outside the repository. **The owner chose this on 2026-10-31: after a
restart, the suite is re-measured on the final tree and its figures go
into §5, replacing the chain that stands there now.**

**What landed.** `src/labcairn/papers/labels.py` (the closed vocabulary),
`src/labcairn/papers/gold_manifest.py` (the manifest's one contract, with
**two verdicts** — well formed, and finished), `docs/papers/annotation-guide.md`
(every label with a worked example and a boundary case),
`docs/papers/gold-set-manifest.json` and `tests/fixtures/papers-gold/`
(**four manuscripts, two projects, two partitions, ten comments**),
`tests/test_gold_set_labels.py`, `tests/test_gold_set_agreement.py`,
`tests/test_gold_set_manifest.py` and `tests/test_gold_set_corpus.py` —
**forty-eight witnesses** — every one of them re-checked by a mutation that
had to turn that witness red — and
[`acceptance/LC-P2-10-acceptance.md`](../acceptance/LC-P2-10-acceptance.md).

**Five things the round found, and they are worth more than the code.**

- **The breakdown's premise about the issue kinds was wrong, and wrong
  invisibly.** It read *"the issue kinds are LC-P2-09's"* — and LC-P2-09 has
  no issue kinds: it has `issue_key`, a free-text key a person gives, which
  the chain refuses to infer because the same wording is not the same issue.
  **A key somebody types is not a vocabulary somebody can choose from.** The
  real source is in the tree — the upstream study's own quotation of the
  design's twelve — and the label set is now **tied to that document**: the
  witness reads the set out of it, so a change to the vocabulary that nobody
  recorded fails the test rather than passing it.
- **The agreement's denominator cannot be told from the manifest's item
  count by its number.** The manifest requires two readings per item, so over
  any manifest the function accepts, the two counts are equal. The witness
  pins the number, the words that name what it counted, and the refusal to
  compute over a manifest with one reading — and the record says plainly
  that the fourth thing it cannot pin is the fourth.
- **The Ubuntu shard partition is outside the balance limit, and that is
  structural.** `tests/test_cli.py` costs 278 seconds of a 959-second suite,
  so the best factor five shards can reach is `278 / (681 / 4) = 1.634`, and
  the partition is already at that floor. The cost check's slack came out
  negative, so it reported **every** changed file as one that could unbalance
  the partition — a quarter-second test file, named as the reason a partition
  is lopsided. The check now asks whether the changed file is the bottleneck,
  and two witnesses hold that reading down. **A partition inside the limit
  needs a different number of shards or a cheaper `test_cli.py`, and both are
  the owner's call.**
- **A key that names its issue hands the reader the answer, and one did.**
  The manifest's `issue_key` was a value that says the issue kind before
  anyone reads the manuscript. **All three annotation sessions read the
  manifest**, and the transcripts were searched for the moment that wording
  entered each one: it was in A's and B's context **before either wrote its
  labels**, and in the arbiter's only afterwards. B's own notes say it used
  the key. **So four of the sixty labels were made with the answer in
  reach**, and the record says so rather than reporting 60/60 as if every
  label had been read blind. The key is now opaque, the guide has a section
  on which fields not to read before labelling, and **a blind-read audit —
  a fourth session given only the manuscripts and the guide — is the
  measurement that turns "the hint did not change the labels" into a
  number.** It agreed with both readings on **all twenty issue kinds**,
  **and it found the leak was still open in the guide's §1.0.1** — the one
  section every annotator reads first. **That text no longer quotes the
  retired name**, and the retired name is now written down only in the
  acceptance record, where it is evidence rather than a hint.
  **The pair was then read again by a session that had never seen that
  name**, and it gave both items the same label the manifest's three
  readers gave — **so all twenty issue-kind labels now have a measured
  independent agreement.** **And those readings are in the tree**
  (`docs/papers/gold-set-blind-readings.json`) with two witnesses over
  them: one that every label they carry is the label the manifest's own
  readers gave, and one that the record carries no `issue_key` and names
  none of the manifest's readers — **a record of somebody's blindness
  that names what they were blind to is not a record of blindness.**
- **The manifest refused two readings by one annotator, and said nothing
  about the arbiter.** So a manifest whose arbiter *was* one of its own
  annotators was accepted — **and an arbiter who is one of the two has
  read the item twice rather than arbitrated it**, and the agreement
  number over that item would be a statement about one reader. The
  contract now refuses it by name, and two witnesses watch it: one for
  the rule and one for the tree's own manifest, so neither can cover for
  the other.

**What this round does not do:** **T06's readings were made by Claude
sessions, not by people** — the manifest's ids say so (`agent-annotator-a`,
`agent-annotator-b`, `agent-arbiter-1`), because an id that does not say
what it is will be read as a person. **Two of the six agreement views are
degenerate**: the corpus holds no assessment record, so `assessment_outcome`
is `unknown` on all twenty readings and its two views are 10/10 by default
rather than by judgement. **The external readings cover the issue-kind
axis only**, so the other two axes are backed by the two annotators and
the arbiter and by nothing else. The four new test files' shard costs are
**apportioned rather than measured on a runner**, and the first CI run after
this lands will give better numbers.

**Date:** 2026-10-30 · **`main`:** `62ea17b` — the merge of PR #130, which is
LC-P2-09 · **Previous `main`:** `3365dda` (PR #129, LC-P2-06's review and its
seven findings).

**LC-P2-09 is merged and measured, and not independently reviewed.**
The feedback chain's four tables (`0013_feedback_chain.py`), the version
graph's missing writer (`0012_version_edge_rejections.py`), the reader
carrying the text a comment covers, and the four annotation events are in
`main`; the acceptance record is
[`acceptance/LC-P2-09-acceptance.md`](../acceptance/LC-P2-09-acceptance.md),
and the review points are in
[`plans/PHASE_2-review-points.md`](../plans/PHASE_2-review-points.md).

**Two things about this round are worth knowing before reading it.**

- **The chain's events existed and nothing emitted them** — `T05` landed the
  payload models and the four `emit_*` functions, and no operation called
  one. The four `record_*` operations now write the row and the event in
  one unit of work, and `examples/feedback_demo.py` reads the stream back.
- **Two branches claimed migration `0012`.** The version graph's rejection
  table kept the number; the chain's four tables became `0013`.

**What this round does not do:** the mutation pass covers six of eighteen
review-point properties; the review is not independent; the chain is not
rendered (ADR-0017's first re-evaluation trigger); and the product still has
no writer for grants. Those are stated in the acceptance record, §6.

**Date:** 2026-10-29 · **Previous `main`:** `97fe31b` — the merge of PR #124, and
the last of the Phase 1 closeout merges. **What landed since `ca6b349`:** PR #119
(a claim recorded by the product's own operation, the reconciled event readable by
a process that never imported the writer, and **the paid probe made runnable** —
the smoke test that hard-coded a protocol and passed `environ={}` could never
have run on any machine; it now reads four variables, ran three times against a
real endpoint, and `.github/workflows/provider-smoke.yml` holds the gate class
the required checks will never carry), PR #120 (the approval-store wiring scoped
to Phase 2, with its schema cost named), PR #121 (the owner's closeout rulings
recorded), PR #122 (**§1.4.1b is now the harness's behaviour**: a skip whose
reason names a fact of the machine no longer fails a blocker, any other skip
does, and accepted ones are named in the row — plus the two defects that
surfaced while reading the tree to check it: class-based cases were keyed to
files that do not exist, costing a metric 48 of its 82 witness cases, and three
files in the CI shard list collect no test at all), PR #123 (the board naming the
commit that review was made at), and PR #124 (the **G1/G2 human-review
checklist**, prepared and not executed, with a witness that resolves every node
id it cites). **Every Phase 1 owner question the records put to the owner now has
a ruling written against it** — §1.4.2 on 2026-10-28, and §1.4.1b, §1.4.1 and
§1.4.3 on 2026-10-29, all four in the board's ruling block. **What those rulings
do not close** is the fact behind §1.4.1: who holds the copyright is outside this
repository, and "no licence declared" leaves the ownership exactly as open as it
was — the ruling closes the question *what do we claim*, not the question *what do
we own*. The human pair of eyes G1 and G2 still owe the board likewise has a
checklist and no reviewer.
The first Phase 2 work-order list is drafted at
[`plans/PHASE_2-work-orders-draft.md`](../plans/PHASE_2-work-orders-draft.md).

**Date:** 2026-10-27 · **Previous `main`:** `ca6b349bfcccc5e5c3f4d8ca641f8fbfc0dbbd67` — the merge of
PR #118 (`delivery/g5`), which carries **G5's own findings fixed and each fix
watched** (S1–S6) and the two reviewers' re-verifications. G5's review subject
was `1255ddf` (PR #116, the gate's delivery) and `47e48e1` (PR #117, the first
review's findings); the gate's record is
[`acceptance/G5-acceptance.md`](../acceptance/G5-acceptance.md).

**Phase 1's board is complete on its own terms:** every work order
LC-P1-00 … LC-P1-14 is `PASS` or `PASS WITH NOTES`, and all six gates say
closed. **What Phase 1 does not deliver is stated in
[`RELEASE-NOTES.md`](../RELEASE-NOTES.md) §2**, and the two biggest items there
are that no task path calls a model, and that the report and the figure have no
surface entry point.

**Date:** 2026-10-25 · **Previous `main`:** `c62ccc25e9236ff1480e4be0ff11884be1d3f418` — the merge that carries
G4's follow-ups: the tests copy a migrated database instead of migrating one
each time, the DOCX's font claim is watched, the earlier gates' exit
demonstrations are run by a test, the font licence audit is measured, and the
CI runs in six shards per platform (34.5 minutes → 7.3).

**Date:** 2026-10-23 · **Earlier `main`:** `7f3363de6089603883b9c98af1765882ecc531b8` — the merge that closes G4. The gate's own review was at `6ebb102a99717358e798d24721dfb0e2f87911c2`, the commit the review measured, which is the merge's second parent. The merges since the previous refresh are #87 (every subprocess in the packaging test now has a ceiling), #88 (the doctor finds the session token, and the service lets go of the store), #89 (**`labcairn serve`**, the command that starts the local API service), #90 (the escape table holds eighteen characters), #91 (the service gives every request a session of its own), #92 (the report's material, the Markdown's whitespace, and the refusals nobody watched), #93 (the ingestion operation: the layer can read the material, and the CLI can bind it), #94 (the walk records where the material is, not the key it was handed), #95 (the material's one source, and the numbers in all four forms), #96 (the four forms are compared with the document they are drawn from), #101 (the demonstration's approval outlives the grant, at any hour — the gate's exit test had a time bomb in it, and no CI run had ever run after 13:00 UTC), #106 (the batch: **the two blockers and the six notes** the three surfaces' independent review found — among them the demonstration's **exit code** was not load-bearing, and a stage run that followed an approval **planned a second operation** — plus the **five defects the fixing found**, one of them an **authorisation bypass**, one of them a **time bomb in the gate's own exit demonstration**, and one of them a duplicated sentence in that demonstration's own output) and #108 (the working rules, written down where a session will read them).

**This file rots on every merge and no test can catch it.** `tests/test_status_consistency.py` checks that the gate table agrees with the plan, that every status is from the declared vocabulary, that a row claiming progress cites evidence, and that relative links resolve — but "how far along is the work" is a semantic judgement, not a parseable fact. This file was **six merges stale** when it was last checked: it named PR #24 as current and claimed no material parsing existed, which stopped being true at #25. It was then stale again at #32, and the claim it made — "Nothing is implemented" for LC-P1-09 — stopped being true at #33. **Thirteen merges passed with no refresh; this is the first refresh in thirteen merges** — the file named `8eeccee` (PR #68) as current, and the claim it made — "**No research capability yet.** There is no CLI, no server, no web UI" — stopped being true at #73 (the local FastAPI service), #76 (the Typer CLI) and #80 (the React workbench). Refresh it in the PR that reports the change, and check `git log origin/main` rather than trusting it.

## Gates

| Gate | Status |
|---|---|
| G0 | **closed** — LC-P1-00 PASS WITH NOTES, subject `cee774d` |
| G1 | **closed** — LC-P1-01, LC-P1-02, LC-P1-03 and LC-P1-04 all PASS WITH NOTES (the board and `docs/acceptance/G1-evidence.md:9` agree; LC-P1-02/04 were corrected from a bare `PASS` on 2026-10-28 to match their own evidence) |
| **G2** | **closed** — LC-P1-05/06/07 all PASS WITH NOTES. [Acceptance](../acceptance/G2-acceptance.md) · [narrative record](../acceptance/G2-evidence.md) |
| **G3** | **closed** — LC-P1-08, LC-P1-09 and LC-P1-10 all PASS WITH NOTES, and the gate closed on an **independent review** at `d0341db` (verdict PASS WITH NOTES; every one of the gate's fourteen fixes broken, no mutation survived). [Acceptance](../acceptance/G3-acceptance.md) |
| **G5** | **closed** — LC-P1-13 and LC-P1-14 both `PASS WITH NOTES`, and the gate closed on **two independent reviews** that wrote **none** of its fixes: the product-and-measurement scope's first verdict was **FAIL** on a clean property table, and after its findings were fixed **it re-ran its own eleven mutations against the fixed code and passed**; the documents-and-release scope's verdict is **PASS WITH NOTES**, with every one of its fourteen re-run by the reviewer that wrote them. **Twenty-four findings between them, all fixed.** The gate also found six of its own, and its own end-to-end test found one more — the surfaces never run the recovery pass — which is **handed over rather than fixed**. **Closed since the gate**, in the section below. [G5 acceptance](../acceptance/G5-acceptance.md) · [the first review](../acceptance/g5-review-product.md) · [the second](../acceptance/g5-review-records.md) |
| **G4** | **closed** — LC-P1-11 and LC-P1-12 both `PASS WITH NOTES`, and the gate closed on an **independent review** at `6ebb102a99717358e798d24721dfb0e2f87911c2` (verdict **PASS WITH NOTES**; two reviewers who wrote none of the gate's fixes, one per scope — the report path's review **failed the gate five times** on a clean property table, and the three surfaces' review came back **BLOCKED five times and FAIL once**, the first on two blockers and six notes, one of the blockers sitting directly under the gate's own exit test, and the last, at `600daa8`, on **this round's four findings** — the shared rule's own witness, one command-level refusal, the pairing by value, and the crash fix's two catches — **were fixed, and the review re-verified its own findings against the fixed code and passed**. [G4 acceptance](../acceptance/G4-acceptance.md) · [LC-P1-11 acceptance](../acceptance/LC-P1-11-acceptance.md) · [LC-P1-12 acceptance](../acceptance/LC-P1-12-acceptance.md) |
| **Phase 3 G4** | **closed, PASS WITH NOTES** — the exit decision was signed 2026-11-22 at commit `eb8605773102f9b7beee72922469fa1a72749d35` ([`LC-P3-08-exit-decision-2026-11-22.md`](../acceptance/LC-P3-08-exit-decision-2026-11-22.md)), on the trial record (T8) and the completed independent review (T9: Reader A under the LabCairn designation, Reader B an independent agent session that recomputed every value from disk; the disclosure sentence byte-verified; no disagreement). The review's routed defect — the trial's regex strip produced malformed OOXML Word 2019 refused — was **fixed the same day** at `937eaf3` (`src/labcairn/editing/strip.py`, tree-walking strip; seven witness tests; the fixed output reopens on both hosts without a repair prompt; carried in the 0.0.3 installer, sha256 `681607c7…`, smoked). No blocker stands; the remaining measured gaps and the row-7 named gap (LC-P3-06 BLOCKED) travel forward as recorded obligations, each with its closing condition. The owner widened the pre-authorization's narrow condition at signing, on the evidence. |

## What exists now

The engineering floor from G2: versioned contracts, provider adapters with fail-closed budgets, workspace permissions, a SQLite task store with transactional events, crash recovery that enters UNCERTAIN rather than guessing, and the `research-report` Skill contract.

And, from LC-P1-08: **material ingestion works end to end.** Text, Markdown, CSV, XLSX and PDF adapters produce text units with locators — page, line, row+header, sheet+cell — which a workspace walk reads through `SourceMaterial` and stores as `sources` rows plus content-addressed `source_texts`, with hashed bytes and workspace-relative paths. Unreadable material is separated from empty material and from readable material, and neither unreadable state is citable.

And, from LC-P1-09: **the ledger has a store, an index, four working checks and a gate.**

- Revision 0005 creates `evidence_records`, `evidence_anchors`, `verification_records` and the `evidence_fts` FTS5 table; 0006 rebuilds that table on a **trigram** tokenizer, and 0007 adds `source_anchors`, the anchor registry.
- Normalisation is an index-side copy with a declared profile and an `alters_letters` flag, so a comparison can report how lossy it was (T02).
- Retrieval works over the real papers: fifteen ground-truth queries, eleven that must find the right pages and four that must find nothing, validated against the PDFs before any index existed (T03).
- The index is built from the store and reports what it excluded (T04).
- **All four cite-support checks answer.** `check_source_exists` resolves every cited anchor and
  compares three separate hashes (T05). `check_quotation_support` walks a ladder of four
  normalisation profiles and refuses to promote a lossy match to `pass` (T06).
  `check_numeric_consistency` re-reads the anchored cell and compares parsed values under a
  declared tolerance (T07). C4 returns `not_checked` and always will.
- **The ledger persists records through a state machine** (T08). `advance` and
  `attest` are the only ways a status changes, and each refusal names the
  Contract 2 rule it refused. A `verified_by_rule` record's passing entry must
  name a checker id in the rule catalog -- the one rule the model cannot
  enforce, because it accepts any id, and a human attestation is logged by a
  human's id.
- **The evidence gate refuses** (T09). It re-runs the checks rather than reading
  their verdicts -- a record whose source has drifted is invalidated, not kept
  with a stale "pass" -- and it refuses as a whole: `citable` is empty when any
  record fails, because a partial list would invite a caller to cite the ones
  that survived. A conflict is handed over as data with two interchangeable
  sides, so the structure itself cannot express a winner.

Both exit demonstrations run green:

```bash
uv run python examples/g2_exit_demo.py      # persist, crash, restart, resume — 14 checks
uv run python examples/g2_uncertain_demo.py # the uncertain path end to end — 18 checks
```

And, from LC-P1-10: **bounded analysis and a deterministic figure.** Seven descriptive operators and a catalogue built from their **own id constants**, so **one id has one spelling**; a grouped aggregate that returns a **table** rather than a number, because there is no "the grouped mean" of three groups, and whose statistic is **composed** from a registered operator rather than reimplemented; a figure's editable source as a JSON recipe of exactly **three** parts — data, encoding, output — with **no script beside it and no way to run one**, which is what makes *"no general-purpose model-authored code execution"* satisfiable rather than aspirational; a **deterministic** renderer, whose controls were **measured** rather than asserted (the SVG's creation date and its salt each shown to matter, PNG shown to need **neither**); and the **reproducibility manifest**, with its six fields and **one hash lineage** — the manifest's input hash, the selection's `content_sha256`, the source's `content_sha256` and the file's bytes are the same value.

And, from LC-P1-11: **the report path.** One `ReportDocument` — the model — with **four renderers** over it (Markdown, HTML, DOCX and PDF), the report artefact manifest, the revisions and the staleness that finds them, **five content checks**, the document builder that assembles what a task actually has (a record that may be stated becomes a claim and one that may not becomes a disclosure), and the application layer's `render_report`, which gathers, builds, checks, renders the four forms **from that document**, writes the revision with the chain as a flat ancestor closure, and records the receipts and the event. Its [acceptance review](../acceptance/LC-P1-11-acceptance.md) is written — verdict **PASS WITH NOTES**, **136 mutations** run against the merged branches, each caught by a **named** test — and **its reviewer's independence is not discharged**: the reviewer specified the work, dispatched the implementation, wrote the fixes and reviewed them.

And, from LC-P1-12: **three surfaces behind one application layer.** The layer the CLI, the local API and the web UI all call (`d0341db`), its event read with the cursor that resumes it (`714c7c0`), the **Typer CLI** — `init`, `doctor`, `task create/run/status/resume`, `sources inspect`, `artifacts list` (`528e78b`) — the **local FastAPI service** on 127.0.0.1 with its **three guards** (the bind address, the origin, and the session token) and its typed contract (`f0d6751`), and the **React workbench** (`5db1620`).

## What does not exist yet

**The report and the figure both gained surfaces since the gate.**
`labcairn task report`, `POST /report` and the workbench's **Render the report**
button all call the layer's own `render_report`; the surfaces answer with its own
`ReportRendered`, and a fresh workspace permits
`report.render` (the registry binds it to output roots). The figure followed it:
`labcairn task figure` and `POST /analysis` call `run_figure` through the same
layer, with `task approval-request` / `task approval-grant` beside them, because
ADR-0012 constraint 7 moved the recipe inside `analysis.run`'s consented
arguments. **The surfaces can give a task a claim to carry now.**
`labcairn task claim` and `POST /claims` call the layer's `record_claim`, and
`labcairn sources addresses` and `GET /sources/{source_id}/addresses` list the
addresses a claim can rest on. A bare task is still refused with
`report_content_refused` and leaves the output area empty — that is the correct
answer, not the gap. **What remains is that the claim's words are the
caller's**: no operation extracts a claim from the material, accepts a model's
proposal, or runs C1, C2 or C3, so the records the product writes stay
`extracted`. **The workbench draws a figure in the same two steps**: its Figure
panel builds the selection from the source the service reports, asks
`POST /approvals`, leaves the question in the Approval panel, and draws with
`POST /analysis` once the answer is granted; a run whose consent is missing is
refused with the service's own reason. `docs/RELEASE-NOTES.md` §2.2 carries
that limit.

**The shard costs are re-measured on the runner, and CI is green.** The three
files this branch added (`test_application_evidence.py`,
`test_event_payload_vocabulary.py`, `test_real_provider_smoke.py`) once had no
measured cost and `tests/test_cli.py` had changed past the partition's slack
since the old `9e965f1`, so `tests/test_ci_shard_coverage.py` was red on its two
cost checks. That was never fixed by inventing numbers — it was fixed by
`python .github/remeasure_shards.py <run-id>` reading each file's seconds out of
the completed `pull_request` run at `49361f4`, writing `measured_at` and the
costs, and rebuilding the partition (ubuntu balance 1.389, windows 1.000).
**Head `9716ff2`: all 17 PR checks pass** — 10 python-quality shards on both
platforms, secret-scan, reference-exclusion, lockfiles, release and web. The
point the earlier paragraph made still holds as method: the membership is a
thing the tree can fix, the numbers are a thing only a runner can produce.

**There is still no model call that leaves the machine.** All four cite-support checks now have bodies, and `IMPLEMENTED_CHECKS` is every one of them — the set no longer distinguishes "implemented" from "not", and what still separates them is that C4 can never return a pass.

**G4's exit test is now demonstrated — and it was not, until this gate's own review made it so.** The end-to-end smoke path (T09) runs from a clean workspace and a temporary database, with no network and no credential, and compares the CLI's `task status --json` against the local API's `GET /task` **field by field** — two hundred and fifty-five fields, none differing — and the report's **bytes by hash**, for each of the four forms, against the file the report operation wrote and the bytes the service serves.

**Three limits were known and recorded — all three are closed as of 2026-11-02 (`3b858d6`), and this paragraph said they were standing until it was corrected on 2026-11-03.** (1) The workbench **does** read the event stream: `web/src/api/events.ts` reads the SSE body with the client's own `fetch`, resumes from each page's `next_after_seq`, and says whether the reading is going — `web/src/views/EventsView.test.tsx` holds five of those clauses, including "draws no event twice" and "says it is disconnected rather than showing a stopped clock". (2) The API **does** have the selecting operation: `POST /task/select` (`src/labcairn/api/routes.py:369`), validated through the layer before anything is written and needing the session token like every change. (3) One service **is** driven with the workbench's real client and the console script in a subprocess: `tests/test_workbench_live_service.py` compares `GET /task` against `task status --json` before and after a selection.

**What the closure does not claim.** No browser is started — the page is driven through httpx's in-process ASGI transport, so *"the React application was not run in a browser"* stays a limit of the outsider path, and the stream's own test lives on the client side of that boundary. The service's read requests still use its long-lived write context; that half is not claimed here either. [Release notes §2.5 and §2.6](../RELEASE-NOTES.md), [threat model §6.2 and C14](../THREAT-MODEL.md).

**A read took SQLite's write lock — closed 2026-11-02.** `db/session.py` opened every transaction with `BEGIN IMMEDIATE`, which is right for a write and is ADR-0003 C3's clause; a read is a transaction too, so a read took the write lock for as long as it was open. The per-request session bounded that window to one request, where before it was the life of the process, and the code's own comment — *"Readers do not block the writer"* — is true of WAL and **was not of the application's own reads**. **The deferred read connection this paragraph named is now the fix:** `create_db_engine(readonly=True)` opens a plain `BEGIN` and sets `PRAGMA query_only=ON`, `application_context(readonly=True)` builds it, and the four read-only CLI commands — `task status`, `sources inspect`, `sources addresses`, `artifacts list` — use it. The write engine is unchanged and still takes the write lock before its first read (C3). Measured behind a held writer: the read went from failing after 0.40025 s with `database is locked` to completing in 0.00015 s. [LC-P1-06 read-lock record](../acceptance/LC-P1-06-sqlite-read-lock.md). The service's own read requests still use its long-lived write context; that half is not claimed here.

**The report's reproducible form is Markdown and HTML.** A DOCX is a ZIP whose entries carry timestamps and a PDF carries a creation date, so neither is byte-reproducible by default; the report says so on its own face.

Retrieval now answers the two-negative question (T10): a search that breaks is a `PROVIDER_FAILURE` and never a `no_hit`, and the boundary refuses to hand a caller an empty context. What is still unbuilt around it is the model call the evidence would feed. And the gate is reachable from a ledger rather than from a report: nothing renders a `GateResult` yet, so "a report cites nothing when the gate refuses" is enforced at the gate and asserted at the record model, not observed in a rendered document. That demonstration is still to be made. The ledger's conflict rule covers numeric records about the same cell; the claim-side conflict ADR-0004 A5 also describes is not implemented, because the schema's own uniqueness constraint makes two claim records unable to collide.

## What G5 closed, and what it handed over

**G5 is closed** — LC-P1-13 (evaluation, fault injection, the competitor baseline) and LC-P1-14 (the public alpha handoff: the delivery documents, the release contents, the review dossier, the licence audit), the last two of Phase 1. Its exit test is *"outsider fresh install, 3 fixtures, fault injection, docs and real-provider smoke"*, and **four of the five are delivered and watched**; the fifth, the real-provider smoke, **has never run as a standing witness** and cannot here: no credential is configured in this tree, and Phase 1's **default offline run** reads no environment variable (the provider layer reads one, but only where a workspace's `providers.json` names it). **That is the owner's decision**, and the gate did not make it. **The clause and the class are different things**: LC-P1-03's *"real smoke on at least one provider"* was met once, by hand, at `6ace4a4` on an owner-supplied credential; the protocol's real-model smoke **class** is still NOT RUN and the harness exits 2 because of it. **Two things it handed over are limits rather than defects**: the surfaces never run the recovery pass, so a crash through the CLI leaves an operation `ATTEMPTING` for ever and the next run plans a second one — **the side effect is not duplicated**, so this is a repeated *operation* rather than a repeated *byte*; and the protocol's real-model smoke is still owed. **Owed in a narrower sense since
2026-10-28:** the class has its witness file, it has run against a real endpoint
twice, and the harness will now run it when a reader names it — what is owed is a
**CI secret**, not an implementation.

**The first of those is closed since the gate, and the second still is not.** `run_stage` now calls `labcairn.application.recovery.reconcile_abandoned` after the policy verdict and before any consent is spent: an operation a crash left `ATTEMPTING` becomes `UNCERTAIN`, its stage is blocked with the recovery layer's own reason, and the next `task run` or `POST /stages` is **refused** with `operation_uncertain` instead of planning a twin. **A surface may not answer the doubt itself** — the hash a probe compares against lived inside `args_digest`, a hash of a hash, and no stored row can give it back — so the operator does, with `labcairn task reconcile <operation-id> --expected-sha256 <hash>`; for the inventory stage that number is the one `labcairn sources inspect` prints, and a `CONFLICT` leaves the operation `UNCERTAIN`, the stage blocked, and the probed path untouched. **What remains is the other half**: the transaction the crash interrupted (confirmation, completed stage, receipts) is performed by the run that follows, so one landed effect leaves two operation rows. That is written in [ADR-0003 C2](../adr/ADR-0003-event-and-permission-model.md) and asserted by `tests/test_fault_injection_e2e.py`.

**G4 is closed** — LC-P1-11 (report assembly, export and artefact
versioning) and LC-P1-12 (the Typer CLI and the local FastAPI + React
workbench) — on the independent review at `6ebb102a99717358e798d24721dfb0e2f87911c2`, verdict
**PASS WITH NOTES.**
The [gate review](../acceptance/G4-acceptance.md) records
the method, the two mutation tables, the sixty-six findings, and the
limits that are limits. LC-P1-11's and LC-P1-12's own acceptance reviews
are [written up](../acceptance/LC-P1-11-acceptance.md) and
[written up](../acceptance/LC-P1-12-acceptance.md), both **PASS WITH NOTES**.
**The report path's review failed the gate five times**, and the reason is
the same each time: **a property table can be entirely clean and the review
still fail.** The first was on two open defects and five unwatched refusals;
the second on one unwatched refusal the first fix had introduced; the third on
fourteen surviving mutations out of a hundred and sixteen; the fourth —
after the fix that generalised the comparison of the four forms — on **eight**,
in a class the fix's mechanism could not reach: **what a form says about
itself outside its own text** (the DOCX's title property, the PDF's title and
author, and the list-item shape of the Markdown and the DOCX); and the fifth,
at `bfb13d1`, on **four** — which the fix under review had closed down to, and
which **found a real defect of its own**: the list-item witness comparing a
count rather than a marker.

**The three surfaces' review came back BLOCKED**, on two blockers and six
notes, one of the blockers sitting directly under the gate's own exit test —
**and its re-verification came back BLOCKED again**, on two mutations that
survive: **the witnesses for one of the blockers had been deleted by this
gate's own composition**, and the demonstration's own comparison of the two
surfaces is unwatched. **Every finding is fixed**, and both reviewers re-ran
their own mutations against the fixed code.

**G5 is the public alpha, and it is closed.** LC-P1-13 (evaluation, fault
injection and a competitor baseline) and LC-P1-14 (the handoff dossier, the
licence audit, and the two READMEs), delivered at `1255ddf` (PR #116) and
`47e48e1` (PR #117), closed at `ca6b349` (PR #118) on **two independent reviews**
that wrote none of its fixes — the first's verdict moved **FAIL → PASS** after its
findings were fixed, the second is **PASS WITH NOTES**. Its ten subtasks (T00–T03,
T05–T09) are merged; **T04 is the owner's** — the real-provider smoke needs a
credential and an authorisation. **Its half moved on 2026-10-28:** the class now
has the witness file `manifest.REAL_MODEL_SMOKE_FILE` had named since T04 without
ever having one — `tests/test_real_provider_smoke.py` — and it **ran twice** on a
credential the owner supplied for the purpose (`MiniMax-M3.1-Flash`, protocol
`anthropic`, endpoint `https://api.minimax.cn/anthropic`: `tool_calls` and
`usage_reporting` ok, both structured-output forms declined inside pydantic-ai
before a request was sent, which is §2.14's claim re-measured). **What is still the owner's is narrower now, and it is a ruling rather than a
setup:** the credential is configured on the repository and
`.github/workflows/provider-smoke.yml` spends it — on a schedule and on demand,
and **deliberately not as a required status check**, because a check that can
only pass where a secret exists is one branch protection would wait on forever.
**The workflow has run on GitHub**: dispatch 40663728369 at `a0172cb`, 2026-10-28
09:22 UTC, green, printing the same endpoint fingerprint the two local runs did.
Getting the file to parse at all was its own finding — `${{ runner.temp }}` is not
in the job-level `env` context, and GitHub answers such a file with `HTTP 422` at
dispatch, which looks from inside the repository exactly like a workflow nobody
ever dispatched. So the default harness run still reports the class NOT RUN and
exits 2, and the question left was whether a scheduled, non-required witness is
what §1.4.2 meant. **Ruled 2026-10-28: yes.** The owner accepts
`provider-smoke.yml` (scheduled + dispatched, non-required) as this gate class's
discharge, because a required check that can only pass where a secret exists is a
check branch protection would wait on forever. The default harness's NOT RUN
stays on the record as what the offline path actually reports — a fact, not a
claim of a passing run.
The [gate review](../acceptance/G5-acceptance.md)
carries the method and every finding.

**§1.4.1b is ruled too, and the harness has the answer rather than a note
beside it** (2026-10-29). A skip whose reason names **a fact of the machine** —
an OS, a filesystem, a volume with no 8.3 short names — does not fail a blocker,
because the CI matrix runs both platforms and no single runner carries the pair;
**any other skip fails it**, by name and with the reason recorded, for a
blocker's own witness cases and for the sixth blocker's required CI tests alike.
The accepted ones are **named in the row** — a witness case by its node id and
pytest's own reason, a required CI test by its file under the category it fell
in. The owner was asked whether the ruling covers witness cases and not
only the sixth blocker's required tests, and chose **all blockers** — which is
what the second blocker's FAILED row needed.

**The G1/G2 human review is prepared, not done.**
[`acceptance/G1-G2-human-review-checklist.md`](../acceptance/G1-G2-human-review-checklist.md)
is the document a named human works from: every clause of both gates with the
node id that holds it, the mutation that must go red for each one, the three exit
demonstrations with their check counts re-counted from the source (36 / 14 / 18),
the commits each gate has taken since it closed, and the four places where these
two records are weakest — most of all that **four of G1's thirteen clause rows
and all six of LC-P1-07's were recorded by behaviour rather than by node id**, which is why
the checklist re-derives them, and why a witness now resolves each cited id
against the class the citation names — three of the first hand-derived ids were
wrong in ways reading cannot detect. The ruling that the retro-reviews are *procedural independence,
not human* stands until that review is executed and written back.

**The licence audit's factual half is done**
(`acceptance/LC-P1-14-font-licence-audit.md`): no third-party font file
reaches any artefact, so the GPL font reportlab bundles does not attach to
what a user receives. **What is left is the owner's** — the copyright and
the root licence; this was **closed on 2026-11-06** when the owner confirmed
the holder and the MIT grant was written to `LICENSE`.

**And the piece of work G5 found by accident is landed.** G1's exit
demonstration had been broken since G1 closed, because nothing ran it, and the
reason was a defect in the product's path layer: on Windows a write to a new
file under an 8.3 short-spelled directory was refused. **It is fixed** —
`src/labcairn/security/paths.py` counts a short name as one part, with
`test_a_new_file_under_a_short_spelled_root_is_not_refused` and
`test_a_path_outside_a_short_spelled_root_is_still_refused` as its witnesses —
**and the skip that had been waiting for it is gone**, so G1's demonstration is
watched on every platform (`tests/test_earlier_exit_demos.py`). **That skip was
itself the finding**: it outlived the defect, and the harness counts a skipped
witness as a failed blocker, so the protocol's first blocker was held down by a
reason that had already been fixed (the gate's own review records it as S6/R3,
found independently by both parties). **§1.4.1b's ruling keeps that case
failing**: the categories turn on what the skip's own reason says, and a reason
that names an open product defect names no fact of the machine —
`test_a_witness_skip_outside_the_accepted_categories_still_fails` is the witness
that such a skip still holds its blocker down. The two are classified apart on
purpose: a defect-skip is one the suite must not settle for.

## How G4 went

LC-P1-08 (material parsing and locators) → LC-P1-09 (FTS5 retrieval and the evidence ledger) → LC-P1-10 (bounded statistics and deterministic plots).

**LC-P1-08 was accepted with notes by owner decision, not by independent review.** Its acceptance review is [written up](../acceptance/LC-P1-08-acceptance.md) and records eight defects found and fixed — most seriously, a two-column PDF storing sentences the author never wrote and marking them citable. The review and the fixes were the same party, so the board's rule was not discharged; the owner decided on 2026-10-18 to proceed without it, and the board records that as a decision rather than as a review. **It is discharged now**, by the independent review at `d0341db` — the [gate review](../acceptance/G3-acceptance.md) records the method and the mutation table, and the three findings it added, all fixed in `b6f23db` (PR #70).

**LC-P1-09 is implemented and reviewed — PASS WITH NOTES.** All ten subtasks are merged, the acceptance review is [written up](../acceptance/LC-P1-09-acceptance.md), and it found three defects, all of the family LC-P1-08's review found eight of: a claim made in a docstring that the code did not enforce, and a column nothing ever wrote. Two are fixed; the third is a **clause of the acceptance that is not discharged** — the *fabricated DOI* half has no implementation, and the gap is structural rather than an oversight. The review and the fixes were the same party, so the board's independent-review rule was **not discharged**; the same caveat as LC-P1-08. **Both are discharged now**, by the same independent review at `d0341db`.

One thing worth knowing before reading the code: **`SourceIndex`'s members were never specified by ADR-0004.** The ADR requires C1 to "fail if an anchor id is unknown", but the Protocol it names takes no id — `locate` wants a whole anchor and `content_hash` a source id, and a record carries only `anchor_ids` as bare strings. Revision 0007 and `load_anchor` close that seam. It is recorded as an execution note at the head of ADR-0004, because it is the requirement's missing implementation rather than a change to the contract.

**G3 is closed, on an independent review at `d0341db`** — the board's rule that a row is marked done only when an **independent** review at a named commit says so is satisfied for all three of the gate's work orders. A reviewer that wrote none of the fixes worked through all fourteen fixes by breaking each one, implementation only and never the test, and **no mutation survived**; the verdict is **PASS WITH NOTES**. The [gate review](../acceptance/G3-acceptance.md) records the mutation table, the three things the gate asked an independent reviewer to look at — LC-P1-08's two-column threshold, LC-P1-10's manifest not naming a version for the renderer, and the fact that **G1's and G2's exit demonstrations are run by nothing** — and the three findings the review added. All three findings are fixed in `b6f23db` (PR #70).

**LC-P1-10 is [reviewed and accepted](../acceptance/LC-P1-10-acceptance.md) — PASS WITH NOTES.** [Task breakdown](../plans/LC-P1-10-task-breakdown.md): eleven subtasks (T00–T10) with a file-ownership map, and the work order's five acceptance clauses plus the ADR-0004 conditions it touches each mapped to the subtask and test that carries them.

**T00 — the dependency decision — is [ADR-0012](../adr/ADR-0012-chart-rendering-library.md).** `matplotlib>=3.9,<4`, locked at 3.11.2, seven new packages and 78.7 MB of installed bytes. Two things in it are worth knowing before the renderer is written:

- **The licence was read from the distribution's own `LICENSE` file, and it brings a second obligation.** matplotlib's own licence is PSF-style and permissive — but the wheel **bundles forty TrueType fonts under two further licences** (DejaVu: Bitstream Vera; STIX: SIL OFL 1.1), so the G5 licence audit must cover the bundled fonts and not the root licence line alone. That is exactly the failure ADR-0004 records for paper-qa.
- **The determinism controls were measured, and the one you would guess is not the one that works.** Fixing `svg.hashsalt` **alone is not enough**: matplotlib writes a creation date into the SVG metadata, and two renders a second apart get different ones. The two controls govern different things — the **date** governs stability *within* a process, the **salt** governs it *across* processes, because left unset matplotlib generates a fresh random salt per interpreter. PNG needs neither. `tests/test_analysis_dependency.py` fails if either control is removed, and its cross-process assertion is the only one that can observe the salt at all.

**T02 and T03 — the operator contract and the selection.** T02 fixes the id grammar (`labcairn.analysis.<name>`) and the one reference spelling (`…@1.0.0`) a manifest quotes; the catalogue of shipped operators lands with the operators themselves, because it has to be built from their own id constants, exactly as `evidence/catalog.py` is built from the checks' constants. T03 is the selection — which columns, which rows, and a **declared** missing-value policy — and it **moved the quantity reader to `labcairn/sources/quantity.py`**, so the ledger and the analysis layer cannot answer "is this a number" two different ways. C3's existing tests pass **unmodified**, which is the proof the move changed no behaviour.

**T01 — the fixture corpus — is the first thing in the repository that is a CSV or a spreadsheet at all.** Eight committed CSVs under `tests/fixtures/analysis/`, each with a hand-written `<fixture>.expected.json` beside it, and a test that recomputes those values with Python's `statistics` — an implementation that is **not** LabCairn's, so an expectation cannot share a bug with the code the operators will be written against. The corpus is also where the format asymmetry was pinned in data rather than in prose: `holes.csv` and `holes.xlsx` are the same table with one value cell emptied, and the CSV **keeps** the cell (empty) while the spreadsheet has **no cell at all** — so a spreadsheet's rectangular extent is not recoverable from the ledger. A second difference is in the same pair: a spreadsheet's header row *is* a set of addressable cells (A1, B1) and a CSV's is not.

**T04 — the descriptive operators and the catalogue that holds them.** Seven operators (`count`, `sum`, `min`, `max`, `mean`, `median`, `stdev`) and the catalogue built from their **own id constants**, for the same reason `evidence/catalog.py` is: **one id has one spelling**, and the manifest quotes an operator by name, so two spellings of one operator would be two manifests that do not compare equal. A catalogue cannot precede its implementations, so it landed *with* the operators rather than before them — LC-P1-09's precedent, where the evidence catalogue was created in T08, after the checks it registers existed. The unit rule is C3's, inherited: compared as written, never converted, and the known false negative (`kilograms` and `kg` are one unit spelled two ways, and a selection holding both is refused, naming both tokens) is stated rather than hidden.

**T05 — the grouped aggregate.** One vetted statistic per group, over a selection, returning a **table** rather than a number: there is no "the grouped mean" of three groups, and a number would have thrown away the very thing that makes it grouped. The statistic is **composed** from a registered operator rather than reimplemented, so the grouped mean and the scalar mean cannot drift apart — there is exactly one implementation of "mean" in this codebase — and an aggregate that names no registered operator is a **refusal**, not a guess. The aggregate's unit is checked **per group** and not across the selection. A group with no quantity has **no statistic** (never zero), and its reason names **that group** rather than the selection, because in a table of groups "the selection" is the wrong thing to blame. The group key is the cell's text **as written**, so the empty key is a group while a cell that was never recorded is not — for a spreadsheet those are the same observation, and inventing a key would be inventing a group.

**T06 — the chart recipe.** A figure's editable source is a JSON document of exactly **three** parts (data, encoding, output), with **no script beside it and no way to run one**. That is what makes the work order's *"Explicitly no general-purpose model-authored code execution"* **satisfiable rather than aspirational**: a recipe names an operator from the catalogue, a selection, an encoding and an output, and the renderer draws it. The figure's numbers are therefore a **vetted operator's output** and not a second reading of the file, and the parameters are checked by **the operator's own argument model**, so the question "which parameters does this operator accept?" has exactly one answer and it is the operator's. The **caption and the interpretation are separate fields**: ADR-0004 A10 holds that an interpretation is never machine-verified, so the marker that says so belongs to the **renderer** and cannot be left out by forgetting.

**The acceptance review's verdict is PASS WITH NOTES**, and its three findings were closed before the verdict rather than after it: a unit check that passed **vacuously** (the function that reads a column header's declared unit had no caller in the production code, so a table that keeps its units in the header found nothing to check); four properties no test observed; and a caption drawn **across the axis tick labels**, found by the exit demonstration. Two limits are recorded rather than closed — the manifest names **no version for the renderer**, and the aggregate's numbers are not re-checked by C1, C2 or C3 — and the review was **not independent**, which was the same open item LC-P1-09's review carried. Both are discharged now: the independent review at `d0341db` found the manifest limit to be a deliberate, stated one rather than a defect, and closed every one of the gate's fourteen fixes under mutation.

**T10 — the exit demonstration.** `examples/analysis_demo.py`, in the shape of `examples/g2_exit_demo.py`: a controlled CSV is ingested, a grouped aggregate runs and prints the value **and the cells it came from** (each with its locator), a figure is drawn from the recipe, the manifest prints its six fields and both hashes, the figure is rendered twice and the bytes compared, and then the **input file is changed**. The last step uses the repository's own machinery rather than a comparison the demo wrote: the material's checkpoint no longer verifies, `invalidate_on_source_change` marks the figure and the manifest `STALE` with the reason, a run over the new bytes is refused, and the figure on disk is unchanged. The **recipe is committed** and the run's arguments are read out of it, so the recipe and the run cannot disagree. And unlike the earlier exit demonstrations, this one is run by a test — `g1_exit_demo.py` and `g2_exit_demo.py` are run by nothing, and a demonstration nobody runs is one that quietly stops working.

**T07 — the deterministic renderer.** A figure is drawn from the **recipe** and from **the operator's result object**, so the numbers plotted are the operator's numbers, and the renderer neither re-reads the file nor re-implements the aggregate. The chart operator that does the drawing is a **catalogue entry** (`labcairn.analysis.chart@1.0.0`), so *"a vetted chart operator renders"* is code rather than convention, and the renderer dispatches through the catalogue to it. `render()` returning `None` means exactly one thing — *this result does not produce a figure* — and everything else is a **refusal** that names the fault. The determinism controls were **demonstrated rather than asserted**: the SVG's creation date and its salt each shown to matter, **PNG shown to need neither**, and a hostile ambient `matplotlibrc` shown unable to change the bytes; the `rcParams` come from a **declared, hashed** defaults file, and the renderer's declared drawing parameters (the figure's size, the histogram's bin count, the settings' digest) are published as constants the manifest's environment does **not** carry — recorded in the breakdown's §5 as something this work order does not deliver.

**T08 — the reproducibility manifest.** A computed number is a statement about a **derivation**, and what makes it checkable is not a check but the document: the input file's hash, the selection, the operator and its version, the parameters, the recipe and the output's hash — the **six fields** the work order names. The manifest is the document; the receipt is the record that points at it, and the `artifacts` table already mirrors the receipt field for field, so there is **no new table and no migration**. And **one hash lineage**: the manifest's input hash, the selection's `content_sha256`, the source's `content_sha256` and the file's actual bytes are the same value, and the builder refuses to produce a manifest in which they are not — the definition of that value already had two implementations in this repository, and the manifest reuses one of them rather than adding a third.

**T09 — the run path.** From a granted `analysis.run` to a recorded artefact: admit the path into the named source root, build the selection, resolve the source (the ledger's row, the file's bytes, the source's readability), evaluate the operator, `prepare()` the environment, write the manifest, render, and record the receipts. **The consent is the existing machinery and is not optional** — the digest is *recomputed* at the moment of use over the capability's canonical arguments, so an approval to analyse one selection does not authorise another, and the approval's source binding is re-hashed, so a file that has drifted since is a refusal rather than a run over different bytes. Every refusal is one type with a machine-readable reason and a message that names what is wrong, and the refusals the machinery underneath raises are translated rather than swallowed, with the original kept as the cause. A refusal **before** the consent point does not spend the approval — re-asking a human is cheap — and the operator's refusal does, because the operator's evaluation *is* the operation the capability names. The bounds are the enforceable ones: a row limit and a cell-count limit, both checked **before** a cell is read, because a limit checked afterwards is a report and not a bound. The one that cannot be enforced — a wall-clock timeout on an in-process numeric loop — is named in `UNENFORCED_LIMITS` rather than shipped, because a timeout that does not fire is worse than no timeout at all.

Three facts about the rest of it are worth having before the code is written, because each one removes work rather than adding it:

- **No schema migration is needed.** `ArtifactReceipt` already reserves `ArtifactKind.FIGURE` (*"LC-P1-10's concern"*), `ArtifactKind.MANIFEST` and `ArtifactProducerKind.ANALYSIS_OPERATOR`, the `artifacts` table already mirrors the receipt, and `ComputationLocator` was written for this work order — its docstring names ADR-0004's re-evaluation trigger 3 as the reason it exists.
- **The repository contains no CSV and no XLSX file at all.** `tests/fixtures/` holds `papers/` and `retrieval/`, and a repository-wide search for `*.csv` and `*.xlsx` returns nothing. So the "controlled fixtures" the acceptance clause names are a **deliverable of LC-P1-10**, not an input to it — the same gap LC-P1-09's review recorded when it noted that every C3 case was a row written by a test.
- **An aggregate cannot be an evidence record, and the schema already says so.** `evidence_records.anchor_ids` name rows in `source_anchors`, whose `locator_key` is CHECK-constrained to the four extractable kinds, and `render_locator_key` raises for `LocatorKind.COMPUTATION` because a derived number has no address in `source_texts`. The owner chose to keep it that way on 2026-10-19: an aggregate is an **artifact** with a manifest, and the ledger keeps doing what it is good at — statements about located cells. The cost is stated in the breakdown rather than glossed: **a figure's numbers are traceable to the input file but are not re-checked by C1, C2 or C3.**
- **The two spreadsheet formats disagree about what an empty cell is, and it was measured rather than assumed.** A **CSV** emits a `source_texts` row for an empty cell, so empty cells can be counted; an **XLSX** emits no row for one, so a spreadsheet's **blank cells are not recoverable from the ledger** — a cell that holds nothing and a cell that was never there are the same observation. The consequence is narrower than "the missing count is unknown": the count of *addresses with no recorded value* is known in both formats; what is not knowable for a spreadsheet is **how many of them were blanks the author left**, and a range that overshoots the table cannot be told apart from a range full of blanks. A count of zero is never used to mean "unknown" — ADR-0004 A8, applied to statistics.


**Its PDF library question is settled.** [ADR-0008](../adr/ADR-0008-pdf-ingestion-library.md) puts it on pdfplumber + pdfminer.six, both MIT, rather than PyMuPDF, whose AGPL branch would have constrained LabCairn's own MIT release. Nothing needed undoing.

**The two-column PDF question is also settled, as a refusal.** Reading order is not reconstructed. A page that reads as two columns is refused and disclosed rather than extracted, because splicing two columns stores sentences the author never wrote — that defect was real, reproduced, and is the reason the refusal exists. Rotated text is still not detected, and there is no two-column paper in the repository to test detection against. The refusal has a **band below it** — a two-column page whose rival column holds under 30% of the page's line starts is not refused — and that band is stated in ADR-0008 and in the adapter's own docstring rather than left to be discovered from a wrong citation.

**G4's plan is written, and the gate closed on it.** [LC-P1-11 and LC-P1-12's task breakdown](../plans/LC-P1-11-12-task-breakdown.md): the report's document model with four renderers over it, the report artefact manifest, the revisions and the staleness, the content checks, and then the three surfaces — the Typer CLI, the local FastAPI service and the React workbench — behind one application layer they all call. **The five decisions in §1.4 were taken by the owner on 2026-10-20**: a report cites **locators only** (the source model has a place for identifiers that ingestion never fills and that nothing resolves); the CLI and the API serve the **same bytes**, so the gate's exit test is a hash comparison; the report's **reproducible form is Markdown and HTML** (a DOCX is a ZIP and a PDF carries a creation date, so by default neither is); the local API **refuses a foreign origin** and requires a token minted at start-up; and a receipt's chain is a **flat ancestor closure**, because the staleness walk that already exists is one hop, so the material's hash has to be directly in the report's chain. **The spine of G4 is in `main`, and so are the three surfaces' code**: the report's document model (`af3da3b`), the report artefact manifest (`5633171`), the four renderers (`d69ec35`), the content checks (`cd21b1b`), the revisions (`58013d9`), the document builder (`7f02032`) and the layer's report operation (`fc81b0a`) are merged, and so are the one application layer the three surfaces call (`d0341db`, which brought the store's nine missing list and read queries with it), the Typer CLI (`528e78b`), the local FastAPI service (`f0d6751`), the layer's event read (`714c7c0`), the source id's type (`67adfdc`) and the React workbench (`5db1620`). The end-to-end smoke path (T09) is merged, and **G4's exit test is demonstrated**: the CLI's task document and the local API's, field by field, and the report's bytes by hash. G3 is closed, on the independent review at `d0341db`, and G4 is closed, on the independent review at `6ebb102a99717358e798d24721dfb0e2f87911c2` — verdict **PASS WITH NOTES**.

## Carried limitations, none blocking

- **LC-P1-08:** rotated PDF text is **not detected**. A rotated page would
  extract in the wrong order and nothing would record it. ADR-0008 constraint 7
  is unmet, and this is the honest reason the two-column work stopped at
  refusal rather than proceeding to reconstruction.
  Re-checked on 2026-11-25: still true — `src/labcairn/material/pdf.py`
  contains no rotation handling (no `rotation`, `/Rotate`, or `upright`
  reference), and no test exercises a rotated fixture. The limitation stands.
- **LC-P1-08:** the two-column detector is bracketed against single-column
  fixtures, not calibrated against two-column ones — there is no two-column
  paper in the repository to calibrate against, and the two-column CC-licensed
  material that would calibrate the other direction could not be obtained
  (ADR-0008 records the search). The independent review of G3 found the
  **coverage band** below the threshold unstated: a two-column page whose rival
  column holds under 30% of the page's line starts is stored `readable` and
  citable, with its columns spliced. The threshold is 30% — the lowest share
  that refuses nothing in the real corpus, whose own single-column pages
  cluster at 20–26% — and the band **cannot be closed with this signal**,
  because those real single-column pages sit in the same place. The residual
  is stated in ADR-0008 and in the adapter's docstring and pinned by a test of
  its own.
  Re-checked on 2026-11-25: still true as recorded. The threshold lives in
  `src/labcairn/material/pdf.py` (`_two_column_evidence`, 30% rival share,
  80pt cluster separation), the band statement is in the module docstring,
  and `tests/test_material_pdf.py` pins the disclosures. No two-column
  CC-licensed fixture has entered the repository since, so the band remains
  bracketed, not calibrated.
- **LC-P1-08, discharged by LC-P1-09 and by LC-P1-11:** anchors were validated only in their
  **positive** direction — no code consumed a locator and returned content, so
  nothing showed that a wrong locator misses. `locate_anchor` now does exactly
  that, and C1's tests assert both halves: a locator naming page 99 of a
  three-page paper fails, and the failure names that address and no other.
  The end-to-end version came with LC-P1-11: the report's link check resolves
  every citation against the material and acts on the answer, so an address
  that does not resolve is **refused** and the report cites **nothing** in its
  place — not the nearest page and not the last page.
  Re-checked on 2026-11-25: the negative direction is still witnessed —
  `tests/test_evidence_index.py` (`test_an_address_that_does_not_exist_is_unresolvable_not_resolved`,
  `test_material_that_cannot_be_addressed_is_unaddressable`) and
  `tests/test_analysis_report_checks.py:920`
  (`test_a_citation_to_an_address_that_does_not_resolve_is_refused`,
  asserting `check == "links"`).
- **LC-P1-08:** `UNPARSEABLE` is a mixed bucket — a container that would not
  open, and a page deliberately not read. Both are honestly "not citable, here
  is why", but only the disclosure separates them.
  Re-checked on 2026-11-25 and narrowed: the vocabulary now separates the
  cases. Ingest splits a scan (`pdf_no_text_layer` → `UNREADABLE_NO_OCR`,
  `src/labcairn/material/ingest.py:78`) from an unopenable container
  (`_UNOPENABLE`, `ingest.py:58`); `SourceReadability` makes
  `UNPARSEABLE` and `UNREADABLE_NO_OCR` distinct members with a
  paired-disclosure invariant (`src/labcairn/sources/source.py:248`); and the
  split is witnessed on the stored readability rather than a problem code
  (`tests/test_material_pdf.py:133`, `:151`). What remains true of the
  original point: the separation lives in the enum member and the disclosure
  text, not in a machine-readable reason code on the row, and a two-column
  refusal still shares `UNPARSEABLE` with the broken container.
- **G1:** ~~`ApprovalLedger.consume()` does not resolve the capability against the registry. Only `policy.evaluate()` turns an unknown id into DENY, and nothing enforces that a caller evaluates first.~~ **Closed**: `consume()` now asks the registry and refuses with `capability_unregistered` (`src/labcairn/security/approval.py:215-222`); `tests/test_security_approval.py` and `tests/test_recovery_approvals.py` are the witnesses.
- **G1:** ~~path-guard tests ran on Windows only. POSIX ADS and case semantics are unverified.~~ **Closed 2026-11-02**: `tests/test_security_paths.py` grew a `@requires_posix` branch (`c23beca`) — case-sensitive names, `:` as an ordinary character, trailing-dot/spaces non-aliasing, backslash not a namespace separator, `..` applied after a link is followed — each asserted as a witness in its own right, and the ADS probe (`test_security_paths.py:385`) skips honestly where a filesystem has no streams. The branch runs on the Ubuntu shards.
- **G1:** ~~ADR-0006's outbound-consent bridge is not built. Both modules exist.~~ **Closed 2026-11-02** (ADR-0006 records it): the bridge landed as LC-P1-03/04's cross-cutting debt payoff — `src/labcairn/application/outbound.py` resolves `OUTBOUND_MODEL_REQUEST` through `consent` and the approval ledger, the disjointness witness moved into `tests/test_outbound_consent_bridge.py`, and the acceptance record is `docs/acceptance/LC-P1-03-outbound-bridge.md`.
- **G1:** ~~structured-output capability is unmeasured — both probes fail in pydantic-ai's client layer before a request is sent.~~ **Updated 2026-11-25**: the capability is now measured against one endpoint/model/protocol, on record in `docs/acceptance/LC-P4-PILOT-capability-probe-2026-11-25.md`: `structured_output_prompted` moved to **ok** (a schema-validating JSON object comes back), while `structured_output_native` is still unsupported — pydantic-ai's profile still refuses it before a request is sent, so the prompted channel is the one a caller may budget against. The measurement binds to the endpoint fingerprint; a different endpoint invalidates it.
- **G2:** ~~`ArtifactLedger` is in memory. LC-P1-07's ledger does not survive a restart; the store does.~~ **Closed 2026-11-02**: `SqliteArtifactLedgerStore` writes the ledger to `artifact_ledger_entries` (migration 0022) and a new instance on the same database reads it back; the [acceptance record](../acceptance/LC-P1-06-artifact-ledger.md) lists the witnesses and the one measurement still owed to a runner (the shard cost).
- **Cross-gate:** ~~the Gitleaks allowlist guard is textual and has a multi-line/nested TOML weakness.~~ **Closed 2026-11-02**: `7b6b0d8` made the guard a parser (`tests/test_no_reference_leakage.py::_gitleaks_allowlist_offenders` walks all four allowlist shapes — top-level `[[allowlists]]`/`[allowlist]`, `[rules.allowlist]`, `[[rules.allowlists]]`, inline tables — across multi-line arrays), with `test_gitleaks_guard_sees_every_allowlist_shape` parametrising the shapes the old line-matcher passed and a fallback line rule still catching unenumerated shapes.
- **Cross-gate:** ~~the README capability-claim detector has known holes. It is a floor, not a truth-checker.~~ **Closed 2026-11-02**: `7b6b0d8` also taught the detector the recorded hole forms — passive voice, "is capable of", "handles", "can", "has a built-in", "comes with", and the Chinese modals listed in `_RECORDED_HOLE_CLAIMS` (`tests/test_readme_accuracy.py`) — each pinned by `test_claim_detector_catches_forms_recorded_as_open_holes` (`tests/test_readme_accuracy.py:921`, the demonstration recorded in `docs/acceptance/LC-P2-25-guard-of-the-guards.md`), and the qualifier-laundering shapes are pinned by the clause-scope rule's own tests.
- **Cross-gate:** ~~copyright ownership is unresolved and there is no `LICENSE` file~~. **Closed 2026-11-06**: the owner confirmed the holder and authority to grant MIT; `LICENSE` carries `Copyright (c) 2026 Tonghe Du`, and the placeholder is deleted.

## Merge authority

The implementing agent merges its own PRs after both the parent and a non-implementing reviewer have signed off and all required CI checks pass. Merge authorisation comes from the project plan, not from an external auditor.

## Escalate to the project lead

Expanding data access scope, write permission to original material, unapproved outbound transmission, any model-generated code execution, and major architecture change. The PyMuPDF licence obligation is now **resolved** (ADR-0008) and no longer needs escalating; **copyright ownership was resolved on 2026-11-06** and no longer needs escalating.

## 2026-11-24 - P4-PILOT execution runbook and P4-G1..G4 exit skeleton drafted

- **[LC-P4-PILOT-runbook.md](../plans/LC-P4-PILOT-runbook.md)** turns plan
  §9.2's twelve trial steps into executable operations — each step with its
  CLI command or service route (verified against this tree), the evidence it
  records, and its failure path. It fixes the pilot's shape from plan §9.1
  (one project, 3–5 participants, one advisor + 2–4 students), the
  no-material boundary (raw files only under `E:/trial-material/` and
  `E:/labcairn-local/`; the repository carries ids/digests/counts/paths), the
  authorisation gate (no real-model request before the authorisation record
  is filled and signed), and the closed issue vocabularies as
  `src/labcairn/application/issues.py` spells them (severity
  `blocker|serious|minor|suggestion`, type
  `function|interface|performance|model|documentation`), with the feedback
  form's submitter-facing words mapped onto them at triage.
- **[P4-G1-G4-record-skeleton.md](../acceptance/P4-G1-G4-record-skeleton.md)**
  fixes, before the trial runs, what evidence each Phase 4 exit gate reads:
  plan §11's conditions verbatim, an evidence slot per condition (with its
  producing runbook step and whether the condition is already covered by
  system capability — the apply/publish binding, the real-model
  authorisation gate, recovery, the rule-publication boundary — or only
  decidable by the real trial), every verdict and slot `PENDING`, and plan
  §12's three pre-opening decisions recorded as `TBD` with their owners.
  No verdict is written in advance.
- Both records are skeletons: every evidence slot and gate verdict is
  `PENDING`, and the three §12 decisions are `TBD`. The pilot's real trial
  fills them; nothing here claims a gate result. Witnessed by
  `tests/test_pilot_runbook.py`.

## 2026-11-25 - the seven Phase 4 batches land as PR #223, and the v0.1.0 record is re-anchored

- **The seven batches are on `main`.** Phase 4 arrived as seven parallel
  batches — the workbench UI, the CAP line (the application and release
  loop, the real-model service, cancel/retry/recovery, the quality and
  evidence round checks), the MS line (the paper revision trajectory, PPT
  decks, meeting text), the rule-sharing door, the pilot's issue record and
  the pilot-preparation papers — and pull request #223 merged them into
  `main` as `9d66c81` (2026-11-24T16:37:38Z). The seventeen required checks
  were green on that merge (the required set read from GitHub on 2026-11-18
  at `f11fc332278de65c5db8d4d7bb997d10b50e3c75`).
- **Plan §12's three decisions are filled, and the authorisation is
  signed.** The three items the plan left open before the work orders could
  be cut — how a distilled multi-source rule is case-validated, the
  retention, withdrawal and sharing boundary for audio, PPT and paper
  material, and the target date for Phase 4's first runnable version and the
  first trial — were decided by the owner on 2026-11-24 and recorded as D-1,
  D-2 and D-3 in
  [`LC-P4-PILOT-owner-decisions.md`](../plans/LC-P4-PILOT-owner-decisions.md).
  The real-model authorisation record they gate was signed the same day
  (`owner / 2026-11-24`, §9 of
  [`LC-P4-PILOT-model-authorisation-draft.md`](../plans/LC-P4-PILOT-model-authorisation-draft.md)),
  so its status is `AUTHORISED` and a real request runs only inside the
  provider, material, budget, timeout and stop boundaries that record
  states; the desensitisation checklist and the feedback-form template stay
  `DRAFT`.
- **The v0.1.0 release record is re-anchored.**
  [`docs/releases/v0.1.0.json`](../releases/v0.1.0.json) now names
  `9d66c81` on `main` where it named the seventh batch's branch head, and
  its API column carries the count measured at that commit — 58 route
  decorators in `src/labcairn/api/routes.py`, the same number the app's
  OpenAPI document carries as operations over 57 paths — where the record
  had said 60. The record's other stale claims were corrected against the
  tree: the authorisation record is signed rather than a draft, and the
  rollback names `26fa844` as the commit `main` carried before the batch
  merge.
- **The release notes describe this tree.**
  [`docs/RELEASE-NOTES.md`](../RELEASE-NOTES.md) names the commit it
  describes, and carries a v0.1.0 section that cites the Phase 4 baseline's
  identities as
  [`LC-P4-G0-baseline-freeze.md`](../plans/LC-P4-G0-baseline-freeze.md) §3
  records them — the code baseline, the 0.0.3 installer lineage and the
  reference hosts.

## 2026-11-25 - the review of PR #223 finds six live gaps, and nine windows close them

- **The review ran against the standing checklist.** The seven Phase 4
  batches were reviewed against
  [`docs/review-checklist-2026-11-14.md`](../review-checklist-2026-11-14.md)
  (R1–R6, the list the 2026-11-14 rounds produced). Six gaps were found, and
  all six were real — the checklist's own rule that a review is the gate was
  not decoration.
- **Three were guards with no witness.** The CLI's role-run wiring had **no**
  witness at all, and the one arm that could supply the probed capabilities
  sat behind a `hasattr` guard on an attribute the only test double did not
  carry — so that arm never executed on CI. A misspelled attribute name
  would have made every real role run refuse with `model_schema_unprobed`
  while the tree stayed green. Three runtime `NameError`s were waiting in
  that unreachable branch (`RoleRunBackend` and `ModelRequest` imported only
  under `TYPE_CHECKING`, and `typing.cast` evaluates its first argument at
  runtime): the tree was green because the branch could not run, not because
  it was correct. The suggestion loop's `REVIEW_MODEL_TIMEOUT` refusal was
  **declared and never raised** by anything in `src/`, and its only witness
  raised it by hand. The pilot-issue category guard was unreachable through
  the public surface, because the request layer rejected the same input with
  a 422 first.
- **Two were records that were not measurements.** The release record's API
  column claimed "60 endpoints"; the tree has 58, and the number had been
  hand-edited from 55 when the anchor was moved. The shard table's costs
  were measured before the Phase 4 batches and carried **61 of 216 test files
  at 0.0 seconds** — a cost of zero is not a measurement, and the balance
  check adds it to its shard's load. Re-measuring from PR #223's own CI run
  exposed a defect in the tool: pytest prints two shapes of summary line,
  and the parser anchored on the word "warnings", so a shard that raised
  none was not read — and the remainder it would have carried is what the
  fast files share, so 44 of them were left at zero. The parser now reads
  the seconds from the line's trailing banner, every file carries a measured
  cost, and the three documents that print the figures carry the new anchor.
- **One was external wording pasted into the tree.** Six tracked files
  quoted the Chinese execution plan verbatim, which the checklist's R4
  forbids in absolute terms — and the same diff re-pinned the CJK ceiling
  registry so the new Chinese would pass, two of the pins arriving in a
  later commit than the text they authorised. Every quotation now carries an
  English paraphrase with the section it lives in and the date it was read.
  The checklist gained a seventh item for the class the review found: **a
  witness that constructs the thing it watches cannot notice its absence**.
- **What the windows delivered.** Nine parallel windows: the release record
  and the notes, the pilot papers' signatures, the workbench's own entry
  point for reducing motion, a real Windows installer built and measured
  from the merged tree (354,229,356 B, sha256 `32bca391…`, unsigned, with
  the frozen backend and the copy the installer carries measuring the same
  tree digest), the role-run wiring's witness, the timeout's real
  classification, the issue vocabulary's witness at the layer, the plan's
  wording carried as paraphrase, and one owner for a judgement's field
  vocabulary with the CLI's unknown-field refusal implemented against it.
- **What is still open, and who owns it.** The installer's own file name and
  product version line still read **0.0.3**, because the shell's package
  manifest was not bumped for this release; the bytes carry this tree's
  product code and the name does not yet say so, and that version line is
  the owner's call. The shard table's newest test file
  (`tests/test_cli_unknown_field_refusal.py`) carries a 0.0 cost until a
  runner measures it, so **the costs must be re-measured from the batch's
  own CI run before the batch ships**. The four Phase 4 exit gates are still
  open: their evidence slots are filled by the real trial, and the
  desensitisation checklist and the feedback-form template are still
  unsigned, so what they gate stays shut.
- **The workbench is bound to a fixture round, and the service cannot yet
  tell it which round that is.** The review desk reads its project and
  version from the fixture (`web/src/views/ReviewDeskView.tsx:62-63`) and
  the delivery centre from its own (`web/src/views/deliveryRound.ts:14-17`),
  and the service has **no route that names the workspace's current paper
  round**: `list_paper_projects` exists in the application layer
  (`src/labcairn/application/trajectory.py:287`) and no route exposes it.
  Plan §6.4's first, second, third, sixth and seventh conditions are
  therefore implemented against a sample round and do not yet hold on the
  pilot paper. **This is the next piece of work after this batch**: a route
  that lists the workspace's rounds, and the workbench reading it rather
  than the fixture. The `deliveryRound.ts` comment says the single place to
  change is "one place" -- there is one, and it holds a fixture today.
- **Two further gaps the same review found, neither a regression.** The
  suggestion's *evidence* has no field to live in: `ReviewSuggestionData`
  and `ReviewOpinion` (`src/labcairn/application/review.py:106-163`) carry
  no citation, and plan §6.2's "the advice and the evidence it rests on"
  has nowhere to be shown. And the runbook's step 3 needs `approval_ids`
  with no step that produces them -- `POST /approvals/{approval_id}/grant`
  and the CLI's `task approval-request` / `task approval-grant` exist, but
  the runbook never names them.
- **One real request went out under the signed authorisation, and it
  found the pilot workspace's configuration is wrong.**
  [`LC-P4-PILOT-real-request-2026-11-25.md`](../acceptance/LC-P4-PILOT-real-request-2026-11-25.md)
  records it: model `MiniMax-M3.1-Flash`, protocol `anthropic`, the
  endpoint the signed record names (its fingerprint is the same one
  LC-P3-06 measured), one request, 23,251 ms wall clock, 2,603 tokens,
  priced `Unknown(UNPRICED)` as the precedent carried. **The material
  sent was synthetic, on purpose**: the desensitisation checklist is
  unsigned, so the owner's own material was not sent, and the record says
  so. The machine format the authorisation is expressed in is now written
  down in [`LC-P4-PILOT-providers-config.md`](../acceptance/LC-P4-PILOT-providers-config.md),
  with a complete example.
  **Two things the owner must fix, both recorded there.** The pilot
  workspace's own `providers.json` names the `openai_compatible` route at
  `https://api.minimax.cn/v1` with a 120-second timeout, where the signed
  record names the `anthropic` protocol at `https://api.minimax.cn/anthropic`
  with 60 seconds -- and it carries **no `model_suggestions` grant at
  all**, where the signed record names eight values and the authorisation
  gate refuses the whole thing unless every one of them is filled. So the
  suggestion loop against that workspace is not merely misrouted, it is
  unauthorised. **Corrected 2026-11-25, by measurement:** the credential
  that workspace names is *not* the problem -- the providers layer's
  fingerprint shows the older `minimax-key.txt` and the current
  `minimax-m31-flash-active.txt` hold the **same key**, so what LC-P2-18
  called *retired* is a file name rather than a secret, and the run used
  that key successfully. What has to change is the route, the protocol,
  the timeout and the eight grant fields; no key has to be re-issued.
  Separately, the provider reported **2,510 output tokens for a
  372-character answer**, so a token ceiling written from "answers of a
  few hundred characters" would be written from the wrong number; the run
  did not measure where those tokens went.
- **The suggestion run's own record cannot be read back.** Gate G2-3 asks
  for the suggest run's record -- mode, model id, request count, tokens,
  durations, stop reason, approvals spent per opinion -- and the run
  writes it: the row is `model_suggestion_runs` (`src/labcairn/db/models.py:3892`,
  migration 0027) and the application layer's own shape for it is
  `ModelSuggestionRunData` (`src/labcairn/application/model_suggestions.py:438`).
  **No route serves it and no application function reads it back**, so the
  evidence G2-3 asks for cannot be collected after a real run, and the
  gate's collector has to record the slot as `UNKNOWN` with that reason.
  This is the same shape as the missing paper-round route above: the
  product writes the fact and the service cannot say it back.
- **The v0.1.0 installer was drilled on this machine.**
  [`LC-P3-05-v010-install-drill-2026-11-25.md`](../acceptance/LC-P3-05-v010-install-drill-2026-11-25.md)
  records the run: seventeen evidence runs, three installers (the v0.1.0
  build and two earlier lineages), a machine-wide listing before and
  after with **no difference** between them, and the userData tree
  restored **byte for byte** (141 files, none missing, none extra, none
  different). The record does not close a gate: the tick-sheet's
  HUMAN-CHECK rows that need a person are listed in its §7, and one of
  them -- **B9, whether the workbench renders in the window rather than
  the diagnostic page, with a screenshot** -- is still `[OPEN]` and was
  not attempted. The Phase 3 drill's §3.3 finding therefore stands
  unresolved, and this drill neither confirms nor contradicts it. The
  drill ran **without elevation**, unlike the 2026-11-20 one, and its
  backup script's HKCU-export path was never exercised, so the record
  does not claim that path works.
- **The same shape, a third time: `labcairn serve` does not answer
  `GET /events`.** The application layer has the abstraction
  (`create_app` takes an `event_source=`, `src/labcairn/api/app.py:250`)
  and the host does not supply one: `src/labcairn/cli/commands.py`'s
  `serve` never passes it, so `create_app` falls back to
  `UnwiredEventSource` (`src/labcairn/api/app.py:314`), which refuses in
  the layer's own vocabulary — `not_implemented`, HTTP 403. The
  collector's record carries that answer as it came
  (`docs/acceptance/P4-G1-G4-system-capability-record.json`, `GET /events`
  → `refused`, 403, `not_implemented`). **The stage timeline the runbook
  asks for cannot be read on the service the runbook starts**: step 4
  (`docs/plans/LC-P4-PILOT-runbook.md:242`) and the measures section
  (`:472`) both name `GET /events`, and `web/src/api/events.ts` reads
  that route. Only the tests pass an event source.
  **This one is worth stating as its own class, because two witnesses
  straddle it and neither catches it.** The runbook witness checks that
  every route the runbook names is *declared*; `GET /events` **is**
  declared, so that witness is green. The collector's witness checks
  that the routes it calls are answered — and it is answered, with a
  refusal. **A route that is declared is not a route the service
  answers**: a host that does not wire a piece answers 403 for it, and
  both witnesses look the other way.
- **The anthropic endpoint's capabilities were measured, and the product
  now keeps the measurement.**
  [`LC-P4-PILOT-capability-probe-2026-11-25.md`](../acceptance/LC-P4-PILOT-capability-probe-2026-11-25.md)
  records it: `tool_calls` ok, `usage_reporting` ok,
  `structured_output_prompted` **ok**, `structured_output_native`
  unsupported, against the endpoint whose fingerprint is the same one the
  LC-P3-06 and LC-P2-18 runs measured. **One capability moved** --
  `structured_output_prompted` was carried as unsupported since
  2026-10-28 (the probe raised a `KeyError` that day) and answers `ok`
  now.
  **Corrected 2026-11-25, after the tenth batch.** The record first said
  the product persists no probe record, and that was true when it was
  written: the only implementation of `ProbeCache` was `InMemoryProbeCache`
  and `doctor --probe` probed live without writing anything down. **It
  does now.** ADR-0002's promise is made real -- a probe record in the
  application-owned SQLite store (migration `0031_probe_records.py`,
  `src/labcairn/application/probe_records.py`), keyed on
  `(endpoint_fingerprint, model, protocol)` and invalidated by a change to
  any of the three -- and **verified on this machine on this endpoint**:
  `doctor --probe` stores what it observed, plain `doctor` then reports
  `probed, read back from the record of <timestamp>`, the capability gate
  reads the stored record through the same cache the suggestion and role
  loops use, and a provider declared `probed: false` reports every
  capability `unverified` without reading the record or spending money
  even with `--probe`.
  **What is still open:** ADR-0006's *"a capability probe is not
  consent... a probe therefore requires consent too"* is **not** closed
  by this batch -- the probe still issues its request without asking
  anyone. The tenth batch made the measurement durable; it did not make
  it consented, and the two are separate questions.
- **The pilot workspace's configuration now matches the signed
  authorisation.** `E:/labcairn-local/pilot-ws/providers.json` was
  replaced with the configuration in
  [`LC-P4-PILOT-providers-config.md`](../acceptance/LC-P4-PILOT-providers-config.md)
  §6 -- the same bytes the one real request went through -- and the
  authorisation gate now accepts it: the eight `model_suggestions` fields
  are filled, where before the workspace carried no grant at all and the
  gate refused the whole thing. `doctor` on that workspace reports
  `anthropic / MiniMax-M3.1-Flash (declared, not probed)`. **The
  backup of the previous file sits beside it**
  (`providers.json.backup-20260725`), outside the repository. What is
  still missing is the material: `subject_ref` and `scope` point at
  `pilot/LC-P4-PILOT/desensitised-copy`, and no registered excerpt
  exists because the desensitisation checklist is unsigned.
- **Six ADRs promise things the code does not do, and only one of the
  six is recorded anywhere as outstanding.** A sweep of all 22 ADRs
  (0002–0023) against the tree found these. The sweep's false positives
  were checked individually: fifteen "missing" test paths turned out to be
  upstream repositories' paths (`tests/sdk/...` is openhands-sdk,
  `tests/test_paperqa.py` is PaperQA2), and ADR-0003/0004/0005/0007/
  0010/0011/0012/0013/0014/0015/0017/0019/0023 are fully implemented.
  **What is not:**
  - **`FailureKind` is missing four members** ADR-0002 names
    (`docs/adr/ADR-0002-model-and-tool-execution-boundary.md:332-356`):
    `MODEL_ARGUMENT_INVALID`, `MODEL_OUTPUT_MALFORMED`, `POLICY_DENIED`,
    `OUT_OF_SCOPE`. `src/labcairn/providers/errors.py` has none of them.
    **This one is a design difference rather than an oversight, and the
    fix is not to add them.** That module's own docstring gives two
    reasons: the members *"cannot produce are deliberately absent rather
    than stubbed"* — *"an enum member nothing can raise is a member that
    will eventually be raised by accident"* — and each belongs to a layer
    that has not been built (the tool loop, LC-P1-04's policy layer, the
    stage allowlist). `POLICY_DENIED` in particular would break the
    disjoint-namespaces rule ADR-0015 and ADR-0006 hold: the permission
    layer has its own vocabulary (`ConsentRefusal` in
    `src/labcairn/security/permissions.py`, `ApprovalRefusal` in
    `src/labcairn/runtime/operation.py`), and a provider-layer enum
    carrying "policy denied" would put the two in one place. **What the
    ADR describes is the whole classification; what the code implements is
    the part it can raise.** Either the ADR should say so, or the
    separation should be documented in it.
  - **Eleven acceptance test names ADR-0002 calls *"binding"* are absent**
    (`:393`, `:395-431`). The section names 23; ten are present. Two of
    the absent ones are **upstream's** — `test_usage_unknown_provider`
    and `test_conversation_error_classifies_sensitive_detail_without_
    serializing_it` — and the ADR itself annotates them with upstream
    paths and line numbers, so they are not LabCairn's to have.
    **Of the eleven, four are naming drift** — the behaviour is witnessed
    under another name, and the witness's own docstring says which
    clause it carries:
    `test_usage_reporting_capability_unverified_blocks_token_ceiling`
    (witnessed as `test_..._before_the_request`),
    `test_budget_exhausted_is_terminal_and_non_retryable` (witnessed by
    a docstring that opens *"ADR-0002: `BUDGET_EXHAUSTED` is terminal,
    non-retryable, `user_action="settings"`"*),
    `test_third_party_error_detail_never_persisted` (witnessed by a
    docstring that says there is no `detail` field to omit, which is the
    stronger claim), and
    `test_operation_and_state_transition_commit_atomically` (witnessed by
    a docstring that says *"This is the exact scenario ADR-0003 C3 is
    written about"*).
    **Seven are real gaps**, and two of them have no behaviour to witness
    at all: `test_event_records_are_frozen_and_forbid_extra_fields` (the
    behaviour exists — `src/labcairn/runtime/event.py` says
    `extra="forbid"` — but nothing witnesses it) and
    `test_no_pydantic_ai_type_in_persisted_schema` (**the guard itself
    does not exist** — nothing walks the persisted schema for pydantic-ai
    types). The other five are the two failure-classification tests
    above, `test_denied_operation_is_not_retried_under_injection_pressure`,
    `test_llm_message_projection_is_derived_and_discardable` and
    `test_fake_provider_e2e_full_task_without_network`.
  - **There is no price table.** ADR-0002:389 promises one, *"Priced
    from a LabCairn-owned price table; entries are user-extendable."*
    There is none, so **every run's cost is `Unknown(UNPRICED)` and a
    `max_cost_usd` ceiling fails closed from the start** — that ceiling
    can never be met. The records say so as current state; none of them
    calls it a debt. **The owner has already decided how the pilot
    handles it**, though: the authorisation record's §8 says the cost is
    *"Priced when the provider's pricing allows"* and that the pilot
    *"records price basis and date, or the same unknown, honestly"*. So
    for this pilot the honest unknown is the chosen answer and the
    missing table is not a blocker; what the ADR promised and the
    authorisation chose differently is a **difference in design**, not an
    oversight — and the ceiling's being unreachable is the fact worth
    carrying.
  - **`doctor --assume-capability` writes no Event.** ADR-0002:388 says
    the override *"is logged as an `Event` so it is auditable."* The
    doctor path only reads: no store, no session, no event write.
  - **`OperationFailure` does not match the ADR's shape** — the module is
    `src/labcairn/runtime/operation.py` (singular), the class is
    `ProviderFailure`, and the record has **no `operation_id`**, so a
    failure cannot point back to the operation that produced it.
  - **A capability probe requires no consent** (ADR-0006:81-83: *"A
    capability probe is not consent... A probe therefore requires consent
    too"*). `src/labcairn/providers/probe.py` mentions consent nowhere and
    `PydanticAiProbe._send` issues the request itself, bypassing
    `provider.send()`'s gate. **This one is recorded as not done**
    (ADR-0006:127-131), so it is public rather than hidden. **The tenth
    batch made the measurement durable without making it consented** --
    a probe record now exists in the store and the gate reads it -- and
    that makes the consent question sharper rather than answered: a stored
    record says an endpoint was asked once, with no one having approved
    the asking.
  - **The seven real gaps differ in what closing them costs**, which is
    worth knowing before any of them is scheduled. Two are a missing
    witness over behaviour that already exists: the event record's
    frozen-and-forbid-extra-fields properties (`src/labcairn/runtime/
    event.py` says `extra="forbid"`; nothing watches it), and the guard
    against a pydantic-ai type in the persisted schema (the guard itself
    would be a short walk over the model columns). Two need behaviour
    built: the message projection is derived and discardable, and a fake
    provider running a whole task without network (the fake provider's
    *isolation* is already witnessed six ways — no network library, no
    socket, no outbound request, no real model layer, no key, no
    environment — but no test runs a whole task through it). Two depend on
    the failure-classification question above and inherit its design
    tension, and one (`test_denied_operation_is_not_retried_under_
    injection_pressure`) needs the denial path end to end.
  - **Two ADRs under-report what is delivered.** ADR-0016 and ADR-0018
    mark their contract tables *"to be written"*, while the contracts
    exist (`src/labcairn/roles/refusals.py`,
    `src/labcairn/evidence/gate.py`, `src/labcairn/application/guidance.py`,
    `src/labcairn/roles/guidance.py`). The drift is in the direction that
    costs the next reader work.
- **A refusal enumeration lost a pairing when a window imported the CLI
  into a test file.** The enumeration's witnesses are the test *modules*
  that import the CLI or name one of its refusal reasons
  (`tests/test_cli_refusal_enumeration.py::_witness_modules`), so one
  import anywhere in a file makes every test in it a candidate. A window's
  new test in `tests/test_api.py` imported the CLI, and that file already
  held a test watching the same refusal, so two candidates chased one
  refusal and neither was named. **The rule is at file granularity where
  it should be at test granularity**, and the next window that imports the
  CLI into a test file can lose a pairing the same way. The record now
  says which witness is the witness — but the granularity is worth fixing
  properly.
- **A witness was written that had never been run.** The probe record's
  own witness (`tests/test_provider_bounded_rehearsal.py::
  test_the_run_gates_on_the_record_the_store_keeps`) asserted one request
  where the case's own shape is two — the prompt and one per excerpt — so
  it was red from the day it was written. It sat in the tree through two
  merges because **the full suite had not been run on the tree that
  carried it**. It now counts from the case's shape rather than a
  literal. The lesson is the project's own: a witness nobody ran is a
  claim, not a witness.
- **The eleventh batch closed four standing gaps and made the probe
  answerable.**
  - **The workbench addresses the workspace's own round.**
    `GET /review/rounds` names the rounds the workspace holds, and the
    review desk and the delivery centre read it instead of a fixture
    (`web/src/views/rounds.ts`); the fixture is now the fallback that
    declares itself.
  - **The suggest run's account is readable back.**
    `GET /review/suggest/runs/{run_id}` returns the run's own record, so
    gate G2-3's evidence — mode, model id, request count, tokens,
    durations, stop reason — can be collected after a real run.
  - **The service answers the event stream.**
    `serve` supplies the store's event source, so the stage timeline
    runbook step 4 asks for is readable on the service the runbook
    starts; before this the route was declared and refused with 403.
  - **A probe needs consent.** `PydanticAiProbe` is handed an
    `OutboundConsent` and asks before every request, so a probe without a
    consent decision never reaches the network. The approval a probe is
    spent on binds to the probe's own prompt and a synthetic resource
    under the task's area; because the ledger is single-use, one probe
    (three requests) takes three approvals, and `doctor --probe` now says
    which one is missing and which command to run.
  - **The material registration is possible.** Part D of the
    desensitisation checklist now has a shape a copy can be registered
    against — a structured record under `docs/pilot/registrations/`, a tool
    that measures the digests itself, and a check that refuses a record
    whose digest does not match its copy. **The owner's signature on D-6
    is still the one thing this batch deliberately did not do**, and the
    authorisation's `subject_ref` and `scope` point at a copy that is not
    registered until that signature exists.
- **The shard costs no longer describe this tree, and the batch's CI run
  must re-measure them.** The table's anchor is `1945f0f` (the tree the
  seventh batch merged), and **55 files under `src/` and `tests/` have
  changed since** — the eleventh batch alone added 43 test files, three of
  which carry a 0.0 cost because no runner has measured them. The
  re-measurement is the project's own command against the batch's own run
  (`python .github/remeasure_shards.py <run-id> --measured-at <commit>`),
  and the numbers must come from a runner: **a development machine gives a
  different answer, not only a different total but a different order**,
  which is why the partition is one per platform. The three documents that
  print the figures — `.github/CI.md`, `.github/workflows/python.yml` and
  `docs/plans/LC-P1-13-evaluation-ci.md` — carry the anchor and the totals
  and have to be carried with the re-measurement.
- **Three contracts from ADR-0016 are still owed, and the tables now say
  so.** Both ADR-0016 and ADR-0018 marked twenty-six contracts "to be
  written"; twenty-five were built years ago with witnesses, and the
  tables now say where each one is and which test holds it. What is left
  is three things, each named in its row:
  - **C3** — the evidence gate refuses a model proposal with no rule and
    no attestation, and its reason names the missing promotion
    (`src/labcairn/evidence/gate.py:194`). **This one is now witnessed**
    (`tests/test_evidence_gate.py::test_a_model_proposal_is_refused_by_the_
    gate_and_the_reason_names_the_promotion`): the nearest witness before
    it covered a `planned` record made by a *rule*, not by a model.
  - **C5** — a field the model cannot fill is `UNKNOWN` and no other
    field is affected. **The owner settled this on 2026-11-25: the
    contract is retired in favour of C4**, which is what the tree does —
    there is no per-field degradation, because the decoding layer
    (`src/labcairn/application/model_request.py:155`) validates the whole
    schema and refuses the whole answer. The row now records that the
    per-field degradation was considered and not adopted: a field that
    cannot be filled is a reason to refuse the answer, not a hole to be
    written around.
  - **C10's citation path** — the defence against citing a rule whose
    source is withdrawn is in *retrieval* (`search_rules` does not serve
    a dead rule's), and the witness
    (`tests/test_guidance_retrieval.py:213`) holds that. The citation
    path (`src/labcairn/roles/guidance.py:303`) reads a rule by id
    without asking whether its source still lives, so a caller naming a
    dead rule directly would still cite it, and that path has no witness.

## 2026-11-25 - the pilot's copy is registered, and the checklist is measured

- **The copy is registered.** `docs/pilot/registrations/pilot-paper-001.json`
  holds the registered copy's digest, the original it was derived from, the
  metadata counts, the authorisation read out of the record that carries the
  grant, and the storage path in the authorised environment. It holds no byte
  of the material, no sentence of the manuscript and no comment body. The
  checklist's part D is empty: the owner's signature is what fills it. The
  record's `registered_by` says who ran the registration (`claude-code`), and
  the owner is where the owner belongs — in `authorisation.granted_by`, read
  out of the authorisation record, and in the signature that is still missing.
- **Half the checklist is now a tool, and the tool says what it cannot
  decide.** `scripts/pilot_desensitisation_check.py` reads the copy and the
  original, computes the readings the checklist asks for, and reports every
  item with a verdict. An item whose evidence a machine cannot read stays
  `undecided` and is marked as needing a person — a byline, an affiliation
  sentence, a numbering's continuity. Nothing turns an unread reading into a
  pass, and `--require-signed` fails while D-6 is unsigned, so the gate the
  checklist describes is a gate that is shut rather than a sentence that is
  written.
- **The measurement says four items fail: A-1, A-6, B-2 and C-2.** The
  copy's visible text is the original's character for character (22,442
  characters, 155 paragraphs, no paragraph differing in position). The
  original carries 96 insertions and 17 deletions; the copy carries none of
  either, and all 85 of the format changes. The `Author` and
  `Last Modified By` properties are non-empty and are the original's, the
  four custom properties are the original's, and the two revision author
  fields are still names rather than role labels. **So the desensitisation
  that was done accepted the revision trail and removed nothing else.**
- **The owner chose to redo it, and the redone copy fails nothing.**
  `scripts/pilot_redaction.py` redacts from the **original**, so the trail
  stays and the identity goes: the built-in properties are blanked, every
  custom property's value is blanked (that is where a WPS user id and a
  Grammarly document id live), all 198 revision marks' author fields and
  Word's two-person list carry role labels, and the paths inside two of the
  seven pictures' own metadata are blanked in place at the same length.
  The redone copy is registered as `pilot-paper-002` (sha256
  `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d`),
  and the measurements on it are **14 pass, 7 undecided, 0 fail**: the
  revision counts match the original's exactly, both author fields are
  role labels, and **every one of the seven pictures decodes to the same
  pixels as the original's** — the two whose metadata changed differ in
  bytes and not in a pixel. The seven undecided are the ones whose
  evidence is a person's reading, including D-6, the signature. The
  readings are in
  `docs/acceptance/LC-P4-PILOT-desensitisation-measurement-2026-11-25.md`.
- **Two things went wrong on the way and are worth the record.** The first
  redaction blanked a picture's pixels: a picture's data holds two
  backslashes by chance often enough that a loose "looks like a path" test
  damaged two of the seven pictures, and those copies would not decode.
  The test is now narrow — a path names a folder or runs through several
  segments — and the path is only looked for inside the ranges the
  picture's own directory points at. The second: the paths in this paper's
  pictures are not in an ASCII-typed TIFF label but in a BYTE-typed one.
  Both failures are witnessed now (`tests/test_pilot_redaction.py`): a
  picture's bytes that merely look like a path are left alone, and the
  path inside a label is blanked.
- **The tool's witnesses were checked to bite.** Fourteen tests in
  `tests/test_pilot_desensitisation_check.py` and nine in
  `tests/test_pilot_redaction.py`, eleven mutations between them: the
  item's verdict was broken (the property verdict, the revision equality,
  the role-label test, the comment count, the digest match, the property
  blanking, the image-metadata blanking, the unmapped-author refusal) and
  the witness that watches each one went red, and the files' own tests were
  green again when the scripts were restored.
- **What is the owner's, and what the owner settled.** The owner confirmed
  the role labels on 2026-11-25 — the two people who marked the document
  were replaced with `advisor` and `student-1` from the number of marks
  each left (111 and 2) — and signed item D-6 the same day: every item
  A-1…A-7, B-1…B-4, C-1…C-4 and D-1…D-5 is recorded as `pass`, the
  signature names `owner`, and the result is bound to the copy's digest.
  The tool's `--require-signed` mode passes on it, and the import step
  (plan §9.2 step 2) may now run against that copy. The part-E
  acceptance checks remain the pilot ticket's own.

## 2026-11-25 - the twelfth batch lands in `main`, and the review finds a migration that did not reach the stores that already existed

- **The four windows are merged locally, nothing pushed.** The citation
  path's liveness check (`cite_rule`), the refusal enumeration's per-test
  granularity, Phase 4's gates in the release notes and the review
  dossier, and the denied write's trace are all on `main` now. No branch
  was pushed and no pull request was opened; the owner keeps that call.
- **The review found a gap the windows' own witnesses could not see.** The
  denied write's event type was added to the **closed vocabulary of event
  types**, and that vocabulary lives in the *first* migration, as four
  CHECK constraints on the `events` table — so the change was made to
  revision 0001 itself, on the ground its own comment gives: *the product
  never migrates an existing workspace, so there is no deployed schema this
  changes underneath.*
- **That ground does not hold for every store there is.** Alembic's upgrade
  path exists, the repository witnesses it, and the 0.1.0 installer has
  been in users' hands since 2026-11-24. **Measured on 2026-11-25:** a store
  built with the pre-amendment first migration and then upgraded to head
  still **refused** `operation_denied`, because alembic does not run the
  first migration again; a store built from scratch accepted it. The gap
  was invisible to every witness in the batch, because they all build
  their stores from scratch.
- **Revision 0032 closes it.** It rebuilds the `events` table with the
  vocabulary the models already carry — the four sets are written out in
  the revision because a frozen migration may not import the live package,
  the same reason 0001 carries its own copies — and the downgrade puts the
  pre-amendment vocabulary back. The revision has a witness of its own
  (`tests/test_store_migrations.py::test_a_store_built_before_the_new_event_
  type_reaches_it_after_the_upgrade`): it starts from the older shape, by
  downgrading, and holds that a raw write of the new event type is refused
  there and accepted after the upgrade. Mutating the upgrade so that it
  rebuilds with the older vocabulary turns that witness red.
- **What the merge means for the other three windows.** Their witnesses
  are green on `main` (231 passed over the files they touched), and the
  shard table carries the new test file — `tests/test_operation_states.py`
  — with a cost of `0.0`, which is not a measurement and waits for the
  runner.

## 2026-11-25 - the merged tree's own gates, which read the tree, were three of the things the merge broke

- **A witness that reads the tree breaks when the tree moves.** The
  merge landed four windows, three new test files and two new tools, and
  three of the repository's own gates did not follow:
  - the **evaluation harness's partition** did not know the three new test
    files, so the partition was not complete and two of its checks could
    not say what they meant. The three are filed now — the two pilot tools
    under the repository gates, the operation-state witness under the
    state transitions — and the operation-state file declares the class it
    belongs to, because a protocol-class file that declares nothing is a
    file nothing outside the partition table has to place.
  - **three anchored pointers drifted**: the checklist document grew by a
    paragraph, and two modules the batch edited moved their lines. The
    pointers carry a line and the words on it, and the words are what say
    where the line is now.
  - the **tree carries no more Chinese than was measured**, and the two new
    scripts broke that by naming the Chinese words their patterns match.
    The words are written as escapes now: the patterns still match them —
    checked — and the files carry no characters of their own.
- **What this says about the batch.** Every witness the batch brought
  passed, and none of them would have said any of this: a witness that
  reads the tree is only as current as the tree it reads. The three gates
  that caught it are themselves witnesses that read the tree, which is the
  shape the project already relies on — and the reason the merge was
  reviewed on the merged tree rather than on the branches, where each
  window's own tree was intact.

## 2026-11-25 - the ADR's two rows and two diagrams now say what the tree does

- **The denial window's ADR note was checked against the tree, not taken.**
  It said the affected row is ADR-0002's
  `test_policy_denial_is_not_classified_as_provider_or_model_error`, and
  that the row should move from *"Not carried"* to *"Carried"*. **The row
  stays where it is, and the reason is the tree's:** the row promises three
  things — a `FailureKind.POLICY_DENIED` in the provider layer, `retryable
  = False` with no retry prompt, and the operation recorded as
  `OperationOutcome.DENIED` — and the tree now does the middle one and the
  last one *in the state's spelling*: the denial leaves an operation row in
  state `denied` with the reason the permission layer produced, and the
  event that describes it, in one transaction, before the refusal is
  raised. The provider layer's `FailureKind` still has no `POLICY_DENIED`,
  and putting it there would carry the permission layer's vocabulary
  inside the provider's, which ADR-0006's and ADR-0015's disjoint-namespaces
  rule forbids; and there is no `OperationOutcome` type at all. So the row's
  two columns are corrected to say that, and the accounting's counts do not
  move. The witness that watches the accounting
  (`tests/test_event_payload_vocabulary.py::test_the_binding_names_are_carried_
  or_declared_outstanding`) is what says a row declaring a name outstanding
  that has since acquired a witness is a failure — and the tree has no
  witness under that name, so the row is honest where it stands.
- **ADR-0003's vocabulary and diagram carry the new type.** C1's closed
  vocabulary lists `operation_denied` now, and C2's operation state machine
  has the edge the tree has: a policy denial is asked for from `PLANNED`,
  before the operation is authorised, so it lands in `DENIED` — a terminal
  state — without ever reaching `AUTHORIZED`. The diagram kept every
  branch it had; the first redraw dropped the `(approval_denied)` branch and
  was redone.
- **The line numbers the ADR cites were stale.** The batch edited the
  modules ADR-0002 names, so six of its pointers moved; they name the lines
  as they are now.

## 2026-11-25 - the batch is reviewed, and the review found fourteen findings

- **The review ran against R1–R7** ([`docs/review-checklist-2026-11-14.md`](../review-checklist-2026-11-14.md))
  and its record is
  [`docs/acceptance/batch-12-review-2026-11-25.md`](../acceptance/batch-12-review-2026-11-25.md).
  It names **fourteen findings**, all closed, each with a witness and a
  mutation that turns it red.
- **The two that mattered most were both about the same thing: a second
  place to look.**
  - The citation path's check was **narrower than ADR-0016 C10**: it
    detected one way a rule dies, while the retrieval layer's answer
    covers three, and the role run puts a citation's statement into the
    excerpts that leave the machine. The retrieval layer now answers "does
    the memory serve this rule?" in one place, the citation path asks it,
    and the second, weaker definition is **deleted**.
  - The enumeration's candidate rule — the mechanism that reads the tests
    to decide who may witness which refusal — **had no witness of its own**.
    A mechanism with no witness can be neutered while the tree stays green,
    and the witness now names a real test whose file reaches the CLI and
    which does not.
- **Two findings came from the merge itself, and both were invisible from
  the branches.** Revision 0001 was amended to carry the new event type, so
  only a store built *afterwards* would accept it: measured, a store built
  with the pre-amendment first migration and then upgraded to head still
  refused `operation_denied`. Revision 0032 closes that. And the merge
  broke three of the tree's own gates — the evaluation harness's partition,
  three anchored pointers, and the tree's measured Chinese — which the
  branches could not see, because each branch's tree was intact.
- **One finding was hiding in plain sight.** The two role-run fixtures
  confirmed a rule but never judged the change that rule cites, so the
  memory reported the rule as invalidated and the run was citing a rule
  the memory does not serve. The repair in the citation path made fifteen
  tests red — which is how the thing showed.
- **What the review did not cover, it says.** Three of the batch's slices
  did not get a full R1–R7 pass, and the whole-suite run on the merged tree
  was not completed. A slice read in part has not been reviewed, and the
  record says so rather than dressing it up.

## 2026-11-25 - a second reader finds the gate can be neutered, and that a denial's trace is three transactions

- **The first review found fourteen; a reader with no stake in the design
  found more.** Its record is in
  [`docs/acceptance/batch-12-review-2026-11-25.md`](../acceptance/batch-12-review-2026-11-25.md),
  in the table under *"The second reader's findings"*. Two of them are
  substantive:
  - **the enumeration's gate can be neutered.** `_pieces` resolves a
    refusal's message when it is a literal, an f-string or a call to a
    function of the same module — and **not a name**, while `_value_text`
    does follow bindings. Hoisting a message to a module constant takes the
    refusal out of the watch set, and **deleting its witness as well leaves
    the gate green**; the control — message inline, witness deleted — is
    red. A rule that reads the tests has a blind spot of the shape of its
    own parser.
  - **a denial's trace is three transactions, not one.** `_record_denial`
    calls `ensure_run`, then `ensure_stage`, then `deny_operation`, each in
    its own unit of work; measured with the event write failing, the store
    keeps a `running` run and an `entered` stage and no operation — a trace
    that could be mistaken for a partial success, which the records module's
    own comment says a refusal must not leave.
- **The owner settled two things.** A policy denial is recorded **on the
  path that writes** — so ADR-0002's wording is what changes, not the code,
  because a request for approval that the policy refuses never got as far
  as a write. And the measurement record's mention of the advisor's folder
  stays: it is a descriptive label, not material.
- **The checklist itself has gaps the review exposed.** Six, recorded in the
  same file: none of R1–R7 asks what a gate *decides to look at*, none
  covers an admission rule that is too wide, none asks whether a schema
  rebuild preserves the data, and none asks whether the transaction
  boundary a record claims matches the transactions the code opens.
- **Both substantive findings of the second round are closed.** The
  enumeration's gate now reads a message through one scope — the literal,
  the f-string, the module's own function **and the name it is bound to** —
  so hoisting a message to a module constant no longer takes its refusal
  out of the watch set, and a candidacy rule that admitted a test for
  *saying* a refusal reason is gone, because unrelated code can satisfy
  that proxy (`0915bf5`). And a policy denial's **whole trace is now one
  transaction**: the run, the stage, the operation and the three events are
  written inside one unit of work, so a denial whose event cannot be
  written leaves nothing at all rather than a running run and an entered
  stage — the fault is injected the way `tests/test_store_atomicity.py`
  injects it, so the product gains no switch (`c8fc1e4`). Six mutations
  were tried against those repairs; each turned the witness that watches it
  red.

## 2026-11-26 - the pilot's first real request, and three windows that answer what it found

- **The pilot's copy is imported and the first real request went through.**
  The signed copy came into the pilot workspace through the product's own
  command, its digest matched the registered one, and the counts were
  re-measured on the imported file. Three permitted requests went through
  the consent gate, each with its own approval, each consumed; one was
  refused for being outside the grant's scope — and **the refusal cost
  nothing**, because the transmit check runs before the approval is spent.
  The records carry digests, counts and shapes; no byte of the manuscript
  is in them.
- **Three windows answered what that request found.**
  - **The provider's configuration has an output ceiling**, and the usage
    reading is made right. The pilot's `Known(1)` was not a provider's
    misreport but the Anthropic protocol's shape: the input arrives in
    three fields, and `input_tokens` is only the part counted outright —
    the cache portions arrive elsewhere, so a cached prompt reads as one
    token. The same prompt measured 378 + 128 cache tokens on one call and
    122 + 384 on another; **both were 506 tokens**, differently shared. The
    capture now reads the whole input, and a reading that is not a
    measurement is `Unknown` rather than a number.

    *Those two readings are anchored where a reader can check them*: they
    were taken on the pilot workspace's copy of the signed material
    (sha256 `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d`,
    registered as `pilot-paper-002`), during the requests recorded in
    [`docs/acceptance/LC-P4-PILOT-real-request-2026-11-25.md`](../acceptance/LC-P4-PILOT-real-request-2026-11-25.md)
    §8; the raw evidence is outside this repository, under
    `E:/labcairn-local/phase4-pilot-evidence/`, which the external-path
    ledger answers for.
  - **The loop counts what the provider reported.** The estimate is a
    fallback for the sides the provider did not report, and everywhere it is
    read the run record, the request entries and the wire say which is
    which. A character count under-read the tokens by 1.25× to 6.75× and
    the ratio is not constant, so it was never a safe ceiling.
  - **The import is idempotent and a source can be taken back.** A source's
    identity is **where the material is**, not what it holds, so a material
    moved and ingested again is a second source rather than a moved one —
    and the row the old path left behind is what the new command removes.
    The row goes and the evidence stays (the extracted text is keyed by
    content hash), a manuscript's version follows the bytes, and a source
    the ledger does not hold is refused rather than pretended away.
- **The CI runs found what the local machine could not**, three rounds
  running:
  - the **external-path ledger** did not answer for the paths the pilot's
    new records name;
  - a witness asserted that a root spelled with the other platform's
    separator is the same root — true on Windows, false on POSIX, where a
    backslash is an ordinary character in a name. It is now marked as the
    Windows half it is, and the platform-neutral half (a trailing
    separator) is witnessed on its own;
  - two new test files were in **neither the shard table nor the
    evaluation partition**, which is the state of a test nobody runs;
  - and a **deck's fingerprint moved with the clock**: a zip entry carries
    the moment it was written, so two decks built from the same parts a
    second apart are different bytes — and the property that file witnesses
    (re-ingesting the same deck is the same rows) had therefore never been
    witnessed at all. The deck's parts now carry a fixed timestamp.
