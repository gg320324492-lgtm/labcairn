# LabCairn Four-Phase Roadmap

**Anchors:** 1 — every converted pointer below carries the words it cites.

**Version:** LCR-PLAN-1.1  
**Synchronized with:** `LC-P1-v1.1`, the Phase 1 work orders and gates in [`PHASE_1_WORKORDERS.md`](PHASE_1_WORKORDERS.md). Phase plan and work orders are revised together; they must never drift apart.
**Status:** Phase 1 closed at G5; Phase 2's exit gate is CLOSED, PASS WITH
NOTES and its administrative closeout is CLOSED. **Phase 3's exit gate (G4)
is CLOSED, PASS WITH NOTES** — the exit decision was signed 2026-11-22 at
commit `eb8605773102f9b7beee72922469fa1a72749d35`
([`LC-P3-08-exit-decision-2026-11-22.md`](acceptance/LC-P3-08-exit-decision-2026-11-22.md)),
on the trial record and the completed independent review; the carried named
gaps and limits travel with their closing conditions. The work orders
[`LC-P3-01` … `LC-P3-08`](plans/PHASE_3-work-orders.md) were issued on the
owner's decisions of 2026-11-08 and 2026-11-09; §§8–13 carry the later
ground-truth revision published 2026-11-10. The phases after Phase 3 remain
strategic targets.

## Owner priority correction — Phase 4 is the desktop application, not a test-cost programme (2026-12-05)

**Owner's statement.** Phase 4's central task is the Electron application itself and its complete UI. After reviewing the current screen, the owner judged the present interface too simple to count as the intended desktop software. The requirement is a native Windows exe with a complete operating UI, not a Web page shown in a browser and not a collection of records about tests.

**Current gap.** The tree contains an Electron shell and a large React workbench, but the shell is a single `BrowserWindow` loading the Web bundle. It has no native menu bar, native side navigation, native toolbar, native status surface, or window-level application chrome. The screen shown to the owner came from the Vite dev server, was in fixture fallback because the service answered 404, and therefore demonstrated neither the packaged application nor a live-data workflow. The Web views are real components and the three-column review desk exists, but the product still lacks the complete desktop UI language required by the owner, and the Phase 4 gates remain open because the evidence slots still require a real trial on an authorised, desensitised paper.

**Consequence for planning.** CI optimisation, test-fixture sharing, witness maintenance, and refusal-text cleanups remain valid supporting work, but they are no longer the main line. New work cards must prioritise:

1. the Electron application body — window chrome, native menu, navigation, lifecycle, and packaged build;
2. the complete UI — first screen with recent tasks and pending summary, three-column paper workbench, original/suggestion comparison, evidence and approval, stage feedback, and a delivery centre showing the four deliverables;
3. proof that the UI works on live service data and then in the packaged executable;
4. only after that, the trial gates and the multi-source learning line.

## Status pointer since 2026-12-05 (2026-12-22)

**The 2026-12-05 correction above is kept as written; this dated pointer
records what moved after it.** The desktop shell now carries a product menu
(the app menu, View and Window)
([`real-window-2026-12-14.md`](acceptance/real-window-2026-12-14.md)), and
the hosted service was deployed on the shared ECS
([`hosted-deployment-stage-0-to-6-2026-12-16.md`](acceptance/hosted-deployment-stage-0-to-6-2026-12-16.md)):
G5 closed with the extraction backend built and its wiring measured
([`hosted-deployment-g5-closed-2026-12-17.md`](acceptance/hosted-deployment-g5-closed-2026-12-17.md)),
the pilot workspace was adopted at G6
([`hosted-deployment-g6-adopted-2026-12-17.md`](acceptance/hosted-deployment-g6-adopted-2026-12-17.md)),
and G3's offsite backup leg remains blocked
([`hosted-deployment-g3-offsite-2026-12-17.md`](acceptance/hosted-deployment-g3-offsite-2026-12-17.md)).
The three-propositions verification plan
([`three-propositions-verification-plan-2026-12-17.md`](acceptance/three-propositions-verification-plan-2026-12-17.md))
issued the P1-P3 cards: the P1 protocol is frozen
([`p1-revision-trial-protocol-2026-12-18.md`](acceptance/p1-revision-trial-protocol-2026-12-18.md)),
the P3a and P3c instruments are recorded
([`tenant-probe-instrument-2026-12-21.md`](acceptance/tenant-probe-instrument-2026-12-21.md),
[`uptime-probe-instrument-2026-12-21.md`](acceptance/uptime-probe-instrument-2026-12-21.md)),
the P3b instruments are recorded
([`load-restart-drill-instruments-2026-12-22.md`](acceptance/load-restart-drill-instruments-2026-12-22.md)),
and P2's rule-reuse ablation mechanism is recorded
([`rule-reuse-ablation-mechanism-2026-12-21.md`](acceptance/rule-reuse-ablation-mechanism-2026-12-21.md)).
For the phase position and the latest changes, read
[`handoff/CURRENT.md`](handoff/CURRENT.md).

**Update, 2026-12-23 (through PR #356, `e2426184`).** The P2 rule-reuse
ablation ran and ended **void** — the W2 witness settled `no` against its
by-construction `yes`, so C1-C4 were not assessed and no claim is made
([`p2-rule-reuse-ablation-run-2026-12-23.md`](acceptance/p2-rule-reuse-ablation-run-2026-12-23.md)).
Walk defect **D1** (the hosted workbench's reads arrived without the session
cookie and fell back to sample data) was fixed in `web/src/api/client.ts`
with a witness
([`hosted-workbench-reads-carry-session-2026-12-22.md`](acceptance/hosted-workbench-reads-carry-session-2026-12-22.md)),
and the authenticated re-walk on release `7f214d2d` holds the D1 witness —
the desk renders the organization's own round with zero `401` responses after
sign-in — while recording two new observations, N1 (the event stream answers
`200` and delivers no events) and N2 (one `GET /sources` answered `500`)
([`ui-authenticated-rewalk-2026-12-23.md`](acceptance/ui-authenticated-rewalk-2026-12-23.md)).
Both trace to one mechanism — a hosted request held SQLite's write lock until
its response ended — and PR #356 ends the context's transaction before
yielding, witnessed in `tests/test_hosted_isolation.py`
([`sqlite-lock-event-stream-2026-12-23.md`](acceptance/sqlite-lock-event-stream-2026-12-23.md)).
The hosted service is deployed at `e2426184`; the journal reading that
record's §6 asks for is not measured here.

**Update, 2026-12-25 (through PR #363, `b8076ba9`).** The event stream was
re-checked on the live release — the followed stream delivered 21 frames
carrying 10,232 events over 12.0 s with 18 concurrent peer requests all
answering `200` — and the four edge cases left open were measured read-only
(two concurrent streams verified; a new event during an open stream not
verified without writes; client-side mid-frame recovery verified; a
non-default `limit` caught up contiguously), while the three UI edge items
closed with the packaged Electron shell and the end-to-end file import not
verified
([`event-stream-live-recheck-2026-12-23.md`](acceptance/event-stream-live-recheck-2026-12-23.md),
[`event-stream-edge-items-2026-12-24.md`](acceptance/event-stream-edge-items-2026-12-24.md),
[`ui-rewalk-edge-items-2026-12-24.md`](acceptance/ui-rewalk-edge-items-2026-12-24.md)).
The P1 blind-rating trial closed with **proposition 1 not accepted** — paired
sign tests came back 2-0 toward product but not significant at `MIN_PAIRS=10`,
so criterion 1 fails while criteria 2 and 3 hold
([`p1-blind-ratings-closeout-2026-12-24.md`](acceptance/p1-blind-ratings-closeout-2026-12-24.md)).
The P2 rule-reuse ablation settled on a v2 rerun with **proposition 2 not
accepted**: all 28 pairs tied on the primary dimension (C1 fails) and the
with-rule arm applied the rule to 13 of 14 out-of-condition cases (C4 fails)
([`p2-rule-reuse-ablation-rerun-2026-12-24.md`](acceptance/p2-rule-reuse-ablation-rerun-2026-12-24.md)).
The G3 offsite consultation left the offsite endpoint unsupplied and the
offsite leg blocked, while a dedicated 10 GiB partition on the same ECS
instance now holds the backups at `/srv/labcairn/backups` — partition
isolation, not an offsite copy
([`hosted-deployment-g3-offsite-consultation-2026-12-24.md`](acceptance/hosted-deployment-g3-offsite-consultation-2026-12-24.md),
[`hosted-backup-dedicated-partition-2026-12-24.md`](acceptance/hosted-backup-dedicated-partition-2026-12-24.md)).
The P3c uptime window was closed early at the owner's decision after **3294 of
10080 ticks (32.7%)**, with **3293/3294 successful ticks (99.970%)**, p50
26.231 ms and p95 40.339 ms and no seven-day figure claimed; the hosted
service was declared version **v0.2.0**, tagged at `1cd3daef`, and deployed at
`b8076ba9`
([`uptime-window-closeout-2026-12-24.md`](acceptance/uptime-window-closeout-2026-12-24.md),
[`v0.2.0.json`](releases/v0.2.0.json)).

**Update, 2026-12-29 (through PR #379, `bcdd9f60`).** PR #364 brought the
handoff and this roadmap through #363. PR #365 closed the five edge items left
open on 2026-12-24 with local measurements — the journal read over SSH, a new
event on an open stream, the packaged Electron shell, the native picker import
and the six deliverable bytes
([`edge-items-closeout-2026-12-25.md`](acceptance/edge-items-closeout-2026-12-25.md)).
PRs #366–#369 landed four pilot-feedback rounds — the way home, the review
desk's growing column, block rendering and numbered margin, panel restraint,
top-bar stacking, readable records, explicit review error states, remembered
rounds and the home scroller — with the witnesses and synthetic browser
measurements recorded in
[`trial-feedback-fixes-2026-12-25.md`](acceptance/trial-feedback-fixes-2026-12-25.md).
PR #371 removed the multi-source learning page and its dedicated surfaces
while keeping the shared foundation, and PRs #370 and #372 re-measured the
shard costs after the #369 and #371 merges. PR #373 fixed the round-5 desktop
client issues: display titles derived from the newest bound manuscript,
readable selects, direct loading of a configured hosted origin, workspace
store upgrade before serve, and explicit refusal messages. PR #374 recorded
the two 2026-12-27 read-only audits and the unified improvement plan
([`desktop-import-trust-2026-12-27.md`](audit/desktop-import-trust-2026-12-27.md),
[`performance-limits-2026-12-27.md`](audit/performance-limits-2026-12-27.md),
[`unified-improvement-plan-2026-12-27.md`](audit/unified-improvement-plan-2026-12-27.md)).
PR #375 landed the Wave 1 performance fixes — read-only GET/HEAD engines,
write transactions ended before external waits, read-cycle frontend fetches,
a bounded verified-document LRU, and static compression and cache headers
([`hosted-nginx-wave1-cache-2026-12-27.md`](plans/hosted-nginx-wave1-cache-2026-12-27.md))
— and PR #376 completed the Wave 2–4 cards: the import state machine and
project ownership, asynchronous conversation jobs, review recovery, executable
scientific assertions with an audit export, lazy imports and bundle splitting,
with the frozen-backend trim left as a proposal
([`w4-c2-freeze-trim-proposal-2026-12-28.md`](audit/w4-c2-freeze-trim-proposal-2026-12-28.md)).
PR #377 added the standing local preflight script `scripts/preflight.py`.
PR #378 gave each import its own task and stripped Markdown heading and list
markers from derived titles; PR #379 kept `HostedStores` out of the lifespan's
runtime cast and fixed the shutdown `NameError`. The hosted service is
deployed at `bcdd9f60`: the old release's shutdown reproduced the #379 error,
a controlled restart of the new release shut down cleanly, and a live API
re-check with the fictional synthetic Markdown file created its own task and
clean title, left the pilot task unchanged and returned identical ids on a
repeated import
([`hosted-deployment-bcdd9f60-import-recheck-2026-12-29.md`](acceptance/hosted-deployment-bcdd9f60-import-recheck-2026-12-29.md));
no authenticated browser walk, load, rollback or backup-restore drill was
performed.

**Update, 2026-12-30 (through PR #382, `dfff2f1a`).** PR #380 (`4d753e48`)
brought the handoff and this roadmap through #379 and recorded the hosted
deployment at `bcdd9f60` — the release was built from `git archive`, reused
the previous `.venv` and `web/dist`, the old release's shutdown reproduced the
#379 error while a controlled restart of the new release shut down cleanly,
and a live synthetic import re-check created its own task and clean title
([`hosted-deployment-bcdd9f60-import-recheck-2026-12-29.md`](acceptance/hosted-deployment-bcdd9f60-import-recheck-2026-12-29.md));
it also refreshed the external-path ledger for the two external temp paths
that record names. PR #381 (`f1e59c23`) added
`tests/test_external_path_references.py` to `scripts/preflight.py`'s
`PYTHON_WITNESSES` and named the external-path witnesses in its docstring,
after CI caught the new record paths missing from the ledger and local
preflight had omitted that witness file. PR #382 (`dfff2f1a`) recorded the
read-only authenticated browser re-walk on `bcdd9f60`
([`ui-authenticated-rewalk-bcdd9f60-2026-12-29.md`](acceptance/ui-authenticated-rewalk-bcdd9f60-2026-12-29.md)):
a fresh headless Edge session over CDP at `1440 x 900` signed in through the
page form, saw zero `401` responses after sign-in and no sample-data banner,
11 home cards, the clean 15-character synthetic card and task title
(SHA-256 `472a20a4...`) with the existing pilot task's display title
unchanged, a read-only import screen showing the succeeded job with 0 comments
and 0 opinions, the synthetic round's 4 paragraphs and empty-opinion state,
two-way three-column review synchronization on the pilot round, column and
screen state switching, no horizontal overflow or blank main panel, and
reload/reopen persistence. It did not verify browser upload or a new import,
batch generation/model suggestions/verdicts/apply/export, card-click task
binding or task switching, the packaged Electron shell or other viewports.

**Dated supersession pointer, 2026-12-30.** The sentence in the 2026-12-29
Update above — "no authenticated browser walk, load, rollback or
backup-restore drill was performed" — is kept as the 2026-12-29 deployment
record's dated limitation. The authenticated browser walk half was
subsequently performed read-only on `bcdd9f60` by PR #382
([`ui-authenticated-rewalk-bcdd9f60-2026-12-29.md`](acceptance/ui-authenticated-rewalk-bcdd9f60-2026-12-29.md)),
covering sign-in, home and clean synthetic titles, import-to-review handoff,
three-column synchronization, state switching, layout/blank-area checks and
reload/reopen persistence; browser upload or a new import, batch generation,
write actions, task switching, the packaged shell and load/rollback/
backup-restore drills remain unverified.

**Update, 2026-12-30 (through PR #392, `18e0a2f9`).** PR #384 (`7ae427b1`)
refreshed the home cards after a successful UI import through a read cycle on
`SkillsProvider` and `ImportView`'s `onChanged`, and PR #385 (`190959e1`) fitted
the review desk's three columns inside a 768px viewport with zero-based
`minmax` tracks, each with its witness (`web/src/app/importHomeRefresh.test.tsx`,
`web/src/app/reviewDeskStyles.test.ts`). PR #386 (`04de74ea`) recorded the local
write-path walk on `190959e1` — 32 steps and 145 checks, home refresh, 768px
layout, verdict persistence, preview, apply, six quality checks and four
byte-exact exports on synthetic material and a local loopback service
([`local-write-path-walk-2026-12-30.md`](acceptance/local-write-path-walk-2026-12-30.md)).
PRs #387 (`d6a94bb6`) and #389 (`a6ff7eab`) recorded the unannotated and
annotated trial-kit preparations: the annotated copy's read-only probes return
`opinion_count 5`, both signed registrations and re-measured counts hold, and
both records flag the model authorisation window that expired 2026-12-24 as
waiting for owner renewal and confirmation of the trial workspace's provider
configuration, credential and budget
([`LC-P4-PILOT-trial-kit-prep-2026-12-30.md`](acceptance/LC-P4-PILOT-trial-kit-prep-2026-12-30.md),
[`LC-P4-PILOT-trial-kit-annotated-2026-12-30.md`](acceptance/LC-P4-PILOT-trial-kit-annotated-2026-12-30.md)).
PR #388 (`ca816827`) recorded the hosted deployment of `04de74ea` with clean
controlled restarts, `bcdd9f60` kept for rollback and a read-only 768 x 1024
re-check showing no page horizontal overflow
([`hosted-deployment-04de74ea-2026-12-30.md`](acceptance/hosted-deployment-04de74ea-2026-12-30.md)).
PR #390 (`e10fc4f9`) completed the W4-C2 frozen-backend trim — frozen tree
226,801,997 B / 2,925 files to 156,408,805 B / 740 files, `labcairn.exe`
44,909,996 B to 29,718,484 B, unsigned installer 233,910,107 B historical
baseline to 194,146,634 B, `uv.lock` 173 to 85 packages, NOTICE and licence
checks re-measured, and the frozen smoke passing synthetic ingestion, figure,
report and provider refusal paths
([`w4-c2-frozen-backend-trim-2026-12-30.md`](acceptance/w4-c2-frozen-backend-trim-2026-12-30.md)) —
and PR #391 (`e6f17097`) added the size-registry witness
`tests/test_tree_carries_no_oversized_or_undeclared_binaries.py` to
`scripts/preflight.py`'s `PYTHON_WITNESSES` after CI caught the `uv.lock`
allowance drift that local preflight had missed. Two CI flaky witnesses —
#389's `web/src/app/workbench.test.tsx` pending-section replacement and #391's
`tests/test_purge_confirmation.py` unjoined handler record — were recorded and
PR #392 (`18e0a2f9`) merged the fixes for both without product changes. Current
`main` is `18e0a2f9`; tag `v0.2.0` remains at `1cd3daef`; the hosted service is
at `04de74ea`.

**Update, 2026-12-30 (through PR #394, `aa8e4490`).** PR #394 (`aa8e4490`)
recorded the owner's 2026-12-30 renewal of the P4 real-model authorisation on
the local Magpie gateway — `MiniMax-M3.1-Flash`, `openai_compatible`,
`http://127.0.0.1:3425/v1`, window 2026-12-30 to 2027-01-29 — in
[`LC-P4-PILOT-model-authorisation-renewal-2026-12-30.md`](acceptance/LC-P4-PILOT-model-authorisation-renewal-2026-12-30.md),
with the dated pointer on the old signed record, the annotated workspace
`providers.json`, the `doctor --json` exit-0 reading and the `doctor --probe`
reading (no request sent; capabilities unverified), and the refreshed
external-path ledger. The step 3 run `01a2c53d-73b6-77b3-b542-57cab9a8defd`
ran in `mode real`: 6 requests (5 real + 1 substitute), 18,422 tokens
estimated, 144.25408 s, 5 suggestions — 4 real `MiniMax-M3.1-Flash` answers
with approvals consumed, and 1 labelled `substitute-model` fallback for
`fb-7addc6364f24c17a` after `provider_output_truncated` at 6,558 measured
tokens against the 6,089 ceiling; zero skipped/unauthorised/refused,
`stopped_reason: None`. Human steps 4, 5 and 12 still wait on the owner, and
the fifth opinion's real suggestion waits on a fresh owner decision
(`max_output_tokens` / approval). Current `main` is `aa8e4490`; tag `v0.2.0`
remains at `1cd3daef`; the hosted service is at `04de74ea`.

**Update, 2026-12-30 (through PR #396, `dc457998`).** PR #395 (`22957a9a`)
brought the handoff and roadmap through PR #394. PR #396 (`dc457998`) recorded
the owner's 16384-token choice and the retry of `fb-7addc6364f24c17a`
([`LC-P4-PILOT-fifth-opinion-retry-2026-12-30.md`](acceptance/LC-P4-PILOT-fifth-opinion-retry-2026-12-30.md)):
the workspace `providers.json` raised `max_output_tokens` from 6089 to 16384
(sha `5029a45a` -> `87806b7b`), `doctor --json` exited 0 reading 16384 with
capabilities unverified, the fresh approval
`01a2c57f-c288-7d47-ae23-f34aa8b93b23` was consumed, and retry run
`01a2c57f-de13-7c79-9fa3-4e3490745cca` ran in `mode real` with
`max_requests 1`: one real request answered on its first attempt in 49.297 s
with 6,671 measured tokens, the four other opinions were
`unauthorised`/skipped without a request, with 0 failures/refusals and 1
suggestion recorded. The stored suggestion for `fb-7addc6364f24c17a` now has
author `model:MiniMax-M3.1-Flash`, replacing the substitute; all five
opinions now carry `model:MiniMax-M3.1-Flash`. Human steps 4, 5 and 12 wait
on the owner/advisor/participants; the capability probe remains unverified.
Current `main` is `dc457998`; tag `v0.2.0` remains at `1cd3daef`; the hosted
service is at `04de74ea`.

**Update, 2026-12-31 (through PR #403, `e2dc11e9`).** The independent test
sweep and fixes merged through PR #403 are recorded in
[`handoff/CURRENT.md`](handoff/CURRENT.md). The independent test window's
retest accepted and fixed 18 findings across Cards Q/R/S/T; retests passed
Q+R `8/8`, S `5/5` and T `5/5` on `ce52e600`/`bd25f82c`/`03da0c1d`. PR #398
(`51d28ad1`) landed Card Q: hosted `GET /session` requires the account session
(structured `401` `session_missing`/`session_invalid`), hosted `/health`
withholds `host`/`port`/`origins`/`task_id`, hosted public account-auth
mutations are exempt from the service token while origin/fetch-metadata guards
still run, local-first mode is unchanged, and the web account client handles
the gated `/session`. PR #399 (`2db70d52`) recorded the hosted deployment of
`51d28ad1` with the `/session` gate verified
([`hosted-deployment-51d28ad1-2026-12-30.md`](acceptance/hosted-deployment-51d28ad1-2026-12-30.md)).
PR #400 (`ce52e600`) landed Card R: DOCX title only from `word/document.xml`
(comments excluded), PDF title the first non-empty line of page 1, opinions in
manuscript reading order, unanchored assertions with no paragraph, empty
excerpt and confidence `0.0` and the UI unplaced label, unlocatable opinions
counted in `opinions_skipped` with honest wording, preview pending/rejected
counting stored decisions for the input version, and the response table
reporting unadopted suggestions with a reason instead of none proposed.
PR #401 (`bd25f82c`) landed Card S: wholly unreadable DOCX (`docx_unreadable`,
`docx_part_absent`, refused `word/document.xml`) classify `UNPARSEABLE`,
import fails at ingest with a structured failed job (CLI exit 3), task create
refuses `material_incomplete`, `sources inspect` reports unparseable with
disclosure, duplicate-name preview/result show the actual saved name, CLI
import without `--task` sets the workspace `current_task`, and home cards
derive pending/review/not_applied/applied/no_opinions/unreadable from
`latest_round_applied` and `source_unreadable` (legacy readable rows with
`docx_unreadable` included). PR #402 (`03da0c1d`) landed Card T:
`/review/round` returns `applied_output_version_id`,
`applied_dossier_artifact_id` and `applied_count`, `DeliveryCenterView`
restores applied state/deliverables/quality on reload with no re-apply entry
and refreshes the rail after apply, remembered sign-in keeps the typed full
identifier in memory and never submits the masked destination,
`POST /review/suggest` records the suggest stage and the rail excludes
unlocatable opinions and settles locate, `GET`/`HEAD` `/favicon.ico` returns
`204`, and short narrow windows (`<=60rem`/`<=44rem`, fallback `960x704`)
collapse the opinion list by default with a restore toggle. Known minor limit:
at `700px` with the list expanded the left list has a `2px` internal overflow
while page/desk stay `700/700`. PR #403 (`e2dc11e9`) recorded the hosted
deployment of `03da0c1d` (carrying Cards R/S/T):
`/srv/labcairn/current -> releases/03da0c1d`, rollback `51d28ad1` and
`04de74ea` kept, `/session` `401` unauthenticated, `/health` sanitized,
`/favicon.ico` `204`, and a signed-in read-only browser check at `1440x900`
with `0` uncaught exceptions and no writes
([`hosted-deployment-03da0c1d-2026-12-31.md`](acceptance/hosted-deployment-03da0c1d-2026-12-31.md)).
Current `main` is `e2dc11e9`; tag `v0.2.0` remains at `1cd3daef`; the hosted
live release is `03da0c1d`.

Owner note, 2026-12-31: the owner marked human runbook steps 4, 5 and 12
complete and will conduct the human trial in the owner's own way. The
repository carries no advisor or participant evidence for those steps and this
handoff does not claim them; the machine-side records above remain as written.

Owner note, 2026-12-31: G3 offsite backup is no longer a pending item or goal
by the owner's decision; it was not done (no offsite endpoint or credentials
were provided and no backup was performed), and this handoff does not claim
one.

**Update, 2026-12-31 (through PR #409, `570825e5`).** PR #404 (`837b7dc3`)
brought the handoff and this roadmap through PR #403. PR #405 (`e4f03b8a`)
recorded the owner notes: human runbook steps 4, 5 and 12 were marked
complete by the owner with no advisor or participant evidence claimed, and
G3 offsite backup is no longer a pending item or goal and was not done.
PR #406 (`0bef3a34`) recorded the 2026-12-31 hosted backup read-only
re-check
([`hosted-backup-recheck-2026-12-31.md`](acceptance/hosted-backup-recheck-2026-12-31.md)):
the backup timer is enabled and active, the latest run succeeded at
2026-12-31 00:02:42 CST, the 2026-12-29 rsync no-space failure was followed
by a successful rerun, the backup script hash is now `536f9f90...` with
`KEEP=3` snapshots rather than 30 days, three daily snapshots dated
2026-12-29/30/31 are 1.8G each, the restore drill reported `ok` with 0
foreign-key rows and 89 tables on all three databases, no offsite copy
exists, and the ECS storage readings are recorded. PR #407 (`53c16be8`)
fixed the import preview context race (Card Z): the project name is set
immediately to the file stem, an asynchronous context answer never
overwrites a user-typed name, and stale responses are ignored;
`ImportView.test.tsx` and `importHomeRefresh.test.tsx` await the context
request deterministically, a regression test was added, and repeated runs
passed 10/10 iterations. PR #408 (`b3461a3f`) recorded the owner-approved
local cleanup
([`local-cleanup-2026-12-31.md`](acceptance/local-cleanup-2026-12-31.md))
and updated the external-path ledger: 30 deleted paths were marked absent
with the announcement `removed in the owner-approved 2026-12-31 cleanup`
and notes were added to every naming block; freed 38.2 GB (caches 6.10 GiB,
old tmp entries 18.95 GB, old dist builds 12.75 GB), keeping the materials
library, pilot kits, secrets, backups, `free-1`, recent tmp and
`packaged-ui-20261226`. PR #409 (`570825e5`) recorded the owner-approved
ECS cleanup
([`hosted-cleanup-2026-12-31.md`](acceptance/hosted-cleanup-2026-12-31.md)):
19 old releases, `/tmp/materials.tar.gz`, `/root/.cache` and the journal
vacuum were removed, 12.44 GiB was freed, `/` moved from 31G/82% to
18G/48%, backups stayed unchanged at 5.5G/59%, and the service was active
with `/health` 200 after cleanup. The independent test window FREE-1's 18
findings are all fixed and retested; no further findings remain besides the
documented non-blocking 700px-expanded 2px left-list overflow. Current
`main` is `570825e5`; tag `v0.2.0` remains at `1cd3daef`; the hosted live
release is `03da0c1d`.

**Evidence boundary.** A browser-page screenshot or a passing vitest suite is evidence that Web components work; it is not evidence that the desktop application is usable. Future UI demonstrations must name the layer they show: Vite page, live service page, or packaged Electron executable. The owner's acceptance criterion is the packaged application with a complete UI operating on real, authorised, desensitised material.

**Language of the interface (owner's ruling, 2026-12-05).** The software's user interface is **Chinese-primary**: everything the user reads in the application — labels, navigation, buttons, status and error messages, panel titles, workspace display text — is Chinese, with English as an optional secondary layer added later. The repository side is unchanged: code, identifiers, docstrings, comments, commit messages, test names, record files and documents remain in English per `CLAUDE.md`. The two rulings govern different surfaces and do not conflict.

## Current position

**Delivery pointer (2026-11-06, re-read 2026-11-08). Phase 2 administrative
closeout: CLOSED and delivered.** PR #148 merged as
`001f571947d3eb0f30674329c51266986d1c11ec`; PR #149 merged as
`78838b34ff574633cbf02d73d0ca53d35bcd6295` with 18 checks passing, 0
failing and 1 declared skip. Both delivery branches were deleted locally
and on the remote. The repository-tidy delivery was merged as PR #150
at `cf49d6aa813d237afd3be248dc90da388a05b32e`; its witness ledger reported
`LOST -- none`. That delivery carried the local record commits and the
repository classification. `origin/main` has since moved past that commit:
the Phase 3 planning proposal was authorised as one PR and one runner run
and has been delivered; its merged identifier and runner tally stay
operator-side (the A1/A6 ruling of 2026-11-07), and no runner result is
claimed here. Local `main` carries the batched local documentation commits
ahead of `origin/main`, unpushed and un-pull-requested by the owner's
choice.

Batch 11's version graph, approved real-store write and three negative
witnesses are in the delivered tree; their scratch refs were deleted. The
owner expects no further paper-material batches. The root `LICENSE` grants
MIT for LabCairn original code with `Copyright (c) 2026 Tonghe Du`; the
current-state documents, release metadata and witnesses were updated in one
coordinated commit. The final open items are recorded in
[`LC-P2-28-phase2-open-items.md`](acceptance/LC-P2-28-phase2-open-items.md):
unaccepted model edges, the owner-held provider credential and the permanent
material gaps. The 2026-11-05 review record's `POSIX-only witnesses remain
NOT MEASURED` line is a dated snapshot: on 2026-11-06 the seven
`@requires_posix` path tests, the POSIX drive-form refusal and
`test_the_session_directory_can_still_be_entered` passed on WSL at the
local commit of that date. That operator-side measurement is outside the frozen Phase 2
gate record and does not change its verdict. At that date, Phase 3 had not
started, and the owner had authorised only the
[`PHASE_3-scoping-pack.md`](plans/PHASE_3-scoping-pack.md), not a work
order or implementation. The owner also chose to keep the local record
commits local, archive `ADR-0020` and `LC-P2-28` as historical Phase 2
design, open no candidate scope family next, and leave the real-provider
smoke NOT RUN and unconfigured. No provider request was spent. The
2026-11-05 end-of-day paragraph below is a historical snapshot.

**Phase:** Phase 1 closed at G5; Phase 2's exit gate is CLOSED, PASS WITH
NOTES, and its administrative closeout is CLOSED. The owner has accepted a
proposed Windows internal-trial exit gate for Phase 3 and authorised an
English planning proposal. The board record was opened by
[`LC-P3-00`](acceptance/LC-P3-00-board-opening-decisions.md), which authorised
no implementation; on 2026-11-08 the owner's decisions on the six open G1
points issued the board's first two work orders,
[`LC-P3-01` and `LC-P3-02`](plans/PHASE_3-work-orders.md), both **`IN PROGRESS`**.
**Phase 3's first two tickets have landed locally and no Phase 3 gate is closed**:
as read on 2026-11-12 the §4.9 human dual-host reopen checklist, the real
advisor sample and the runner-measured shard costs were open, and no delivery
is authorised. **Read 2026-11-17:** the §4.9 human dual-host reopen half and
the real advisor sample's reopen half have run (44/44 rows and 16/16 rows
filled); what is still open on them is the owner's re-run of the twelve rows
the artifact fixes touched, and then the gate's own verdict. The dated
rows below are historical records; see
[`handoff/CURRENT.md`](handoff/CURRENT.md) and
[`PHASE_3-planning-decisions-2026-11-06.md`](acceptance/PHASE_3-planning-decisions-2026-11-06.md)
for the authoritative pointers.

| | |
|---|---|
| Completed | **LC-P1-00** — upstream source study, three architecture ADRs, pinned reference index. `PASS WITH NOTES`, reviewed at `cee774d` and merged as PR #1 (`dfe261f`). Those are the **review subject and merge commit**, not the current tip. |
| Accepted and merged | **LC-P1-01 … LC-P1-14** — the engineering baseline (LC-P1-01), the trusted core (02–04, G1), the durable work and its recovery (05–07, G2), the evidence path (08 material and locators, 09 retrieval and the ledger, 10 bounded analysis and a deterministic figure), and the usable application (11 the report path, 12 the three surfaces behind the one application layer). **Every work order is `PASS WITH NOTES`**, each with its own acceptance review under [`acceptance/`](acceptance/), and every one of them was reviewed by the party that wrote the fixes — except **G3's three and G4's two**, which were also reviewed independently, at `d0341db` and at `6ebb102a99717358e798d24721dfb0e2f87911c2`. |
| Current direction (2026-11-20, replacing the 2026-11-19 pointer; the 2026-11-19 reading is kept in the row below this marker) | **Phase 3's board is open and no Phase 3 gate is closed.** **AC-6's clean-Windows drill ran on 2026-11-20**, on the owner's own machine on a cleaned baseline, with the trial package as the install subject: every automated check of the install, launch, same-version upgrade, uninstall, reinstall and cross-version upgrade arms passed except one check in the drill's own tooling that the tree has outgrown; the machine-wide state was identical before and after; the machine was put back byte for byte. Two findings are recorded — the 2026-11-14 baseline package cannot launch on a clean machine, and the workbench body rendered blank with the cause not established. The twelve-row re-run stands where the 2026-11-19 reading left it: three rows recorded, all three PASS. The record is [`LC-P3-05-clean-windows-drill-2026-11-20.md`](acceptance/LC-P3-05-clean-windows-drill-2026-11-20.md). |
| Current direction (2026-11-19, replacing the 2026-11-12 pointer; historical reading, superseded by the 2026-11-20 row above where they differ) | **Phase 3's board is open and no Phase 3 gate is closed.** The corpus's anchored text box has been repaired in three places at once — the `wp:anchor`'s five required attributes, the `mc:AlternateContent` inside a `w:r` instead of directly in a `w:p`, and the inline picture's own `a:xfrm` — so the artefacts Word 2019 refused to open now open, and the caption and the blue square are drawn. That repair is PR #213, merged as `dbe0253908ea8e4f9a12bd4ea1a6f723930d6e7d`, with nine mutation-checked witnesses, the ECMA-376 Part 4 schemas as the judge and the twenty-two artefacts Word opened as the control; the witness ledger over the merge reads **LOST -- none**, **ADDED -- 2**. **The twelve-row re-run of 2026-11-19 is under way on the repaired corpus: three rows recorded, all three PASS** (R01 WPS Office 12.1.0.29690, R02 and R04 Microsoft Office 2019 16.0.17932.21140); R03 waits on its second look and R05-R12 have not been run. Word 2019's refusal of the `08` family — the observation issue #192 asks for — is recorded; what remains for #192 is its AC1, the identification of the triggering construct, and two ablation probes are built for it. Issue #191 was closed on 2026-11-18 with its own closing condition unmet, and this repair completes it; issue #189 waits on the eight `05`/`07` rows. The 44-row ledger of 2026-11-17 is **not rewritten** — it is the record of that day's observation. The record is [`LC-P3-02-text-box-not-admitted-by-the-schema-2026-11-19.md`](acceptance/LC-P3-02-text-box-not-admitted-by-the-schema-2026-11-19.md). |
| Current direction (2026-11-12, replacing the 2026-11-11 pointer; historical reading, superseded by the 2026-11-19 row above where they differ) | **The Phase 3 board's work orders `LC-P3-01` … `LC-P3-08` are issued.** The accumulated batch was delivered in [PR #156](https://github.com/gg320324492-lgtm/labcairn/pull/156) and merged as `dff48d12aa60365e78e042223961c55e37e473d1` — 18 checks passing, `evaluation` skipping by design; the live pointers had stopped at the 2026-11-10 refresh (`bc5ee4e`); the record commits since are reflected here. The `certifi` upgrade `2026.7.22` → `2026.10.23` cleared the CRITICAL emSign intermediate-CA advisory, the only immediate one of the 25 advisories found. The G4 checklist revision 2 carries 31 classifiable rows whose signatures stay `PENDING` until the gate's implementation (the installed build and the trial) is complete, and NOTICE records the full 268-package shell dependency closure (13 runtime packages and 255 build-only packages, none of them copyleft), and since 2026-11-12 its §0.1 names **four surfaces a distribution carries**, of which the two named here are the ones that file had left out — the eight installer-distributed binaries (two LGPL-2.1) and the web tree's 266 lock keys (12 MPL-2.0, one CC-BY-4.0); the python dependency closure and the shell npm tree were the two it already measured. The 2026-11-10 ground-truth revision in [`PHASE_3-work-orders.md`](plans/PHASE_3-work-orders.md) supersedes the older "first two work orders" wording; the owner's eight G4 decisions and the Electron shell choice are published at the end of §§12–13. G1/G2/G3 implementation is merged locally, 07/08 stay blocked on 05's installed build. **COM and ProgID automation remains disallowed**; the 44-row WPS/Office reopen checklist is 4/44 completed, the 16-row real-sample reopen ledger is 16/16 `PENDING-HUMAN`, and the 16-row reopen SOP is ready for owner observation. Shard costs were re-measured from runner run `42733499009` at `5ba171cedec2efca5bd1e47da3429080ddc6726b`, and the later O6 dose repair is carried by the balance witness's slack rule until the next runner re-measure. The owner-picked sample's 42-arm machine loop is measured and recorded; what remains open is the §4.9 human dual-host reopen half, the G4 trial and the installed-build work. No Phase 3 gate is closed. |
| Earlier direction (2026-11-07 snapshot) | **Phase 2 is administratively CLOSED.** The [final open-item ledger](acceptance/LC-P2-28-phase2-open-items.md) names the permanent limits. The owner has accepted a proposed Phase 3 direction: a Windows research-group internal trial with one DOCX revision loop, substitute-first validation and one bounded real-model check. The [English planning proposal](plans/PHASE_3-execution-plan.md), [Q1–Q96 traceability draft](plans/PHASE_3-design-traceability.md) and [decision record](acceptance/PHASE_3-planning-decisions-2026-11-06.md) are **proposals**, not work orders. The [multisource research-learning supplement](plans/MULTISOURCE-research-learning-plan.md) states the owner's positions of 2026-11-07 on research-event learning, its first sample, project-only reviewed learning by default and advisor-reviewed group publication behind a separate sharing grant; the owner's dialogs of 2026-11-07 also confirmed the ticket numbering, the gate split, the reviewer form and the measured trial-machine matrix (this machine: Windows 11 Pro 26H2 build 26300; DOCX hosts WPS Office 12.1.0.29690 as the primary acceptance host and Microsoft Office 2010 14.0.7252.5000 as the compatibility reference). The [`LC-P3-00`](acceptance/LC-P3-00-board-opening-decisions.md) board-opening decision record landed with the traceability status upgrades among the local documentation commits of 2026-11-07; five of the seven source rows now read `CONFIRMED`, Q77 and Q82 stay unresolved at their triggers. No implementation ticket is dispatched and no delivery is authorised; the earlier [`PHASE_3-scoping-pack.md`](plans/PHASE_3-scoping-pack.md) remains a dated scoping record. |
| Historical direction (2026-11-05 snapshot) | **G5 is closed on two independent reviews, and it is the last of Phase 1.** **LC-P1-13** (the evaluation harness, the fault injection, the competitor baseline) and **LC-P1-14** (the public alpha handoff: the bilingual delivery documents, the release contents and the NOTICE, the review dossier, the licence audit). G5's exit test is *"outsider fresh install, 3 fixtures, fault injection, docs and real-provider smoke"*, and **four of the five are delivered and watched**: the outsider's path runs in a clean clone and is compared field by field, the three fixtures' answer keys are re-derived by code that is **not the product's**, the fault injection now goes **through the CLI and the service** and is killed at the process level, and the documents' commands are extracted and **run for real**. The fifth — the real-provider smoke — **has not run**: the harness reports it NOT RUN and exits 2, and **that is the owner's decision** (§1.4.2). **Two reviewers wrote none of the gate's fixes**; the first's verdict was **FAIL** on a property table that was entirely clean, and after every finding was fixed it **re-ran its own eleven mutations against the fixed code and passed**. **Twenty-four findings between them, all fixed**, and the gate found six more on its own. The [gate review](acceptance/G5-acceptance.md) records the method, both verdicts and what became of every finding. **What it handed over**: the surfaces never run the recovery pass, so a crash through the CLI leaves an operation `ATTEMPTING` for ever and the next run plans a second one — **the side effect is not duplicated**, so this is a repeated *operation* rather than a repeated *byte**, and it is asserted rather than left as a sentence. **That hand-over is closed after the gate** — see the carried-issues list below: the surfaces now run the pass, refuse the second plan, and leave the answering to `labcairn task reconcile`. **The gate is closed; Phase 2 administrative closeout is CLOSED** — the phase's pieces are merged as they land, **the mentor's own material is in the chain and the memory serves one rule of sixteen**, and **the phase's exit gate cannot be judged yet**: the frozen P1 baseline exists (`LC-P2-00`, at `db39f58`), but the blind evaluation's human ratings and the retrieval metric's human sample have not been produced. What is built and what is left is in [the phase's one work order](plans/PHASE_2-work-orders.md). |
| Previous direction | **G4 is closed on an independent review.** **LC-P1-11** (report assembly, export and artefact versioning) and **LC-P1-12** (the Typer CLI and the local FastAPI + React workbench), behind the one application layer they all call. G4's exit test is *"CLI and Web produce same versioned report"*, and it is **demonstrated**: the CLI's task document and the local service's are compared **field by field** (255 fields, none differing) and the report's **bytes by hash**, for each of the four forms, against the file the report operation wrote and the bytes the service serves. The gate's own commit is `6ebb102a99717358e798d24721dfb0e2f87911c2`: T00, the report's document model · ADR-0013, the export libraries · T05, the application layer · T02, the report artefact manifest · T01, the four renderers · T04, the content checks · T07, the local service · the layer's event read · the source id's type · T06, the Typer CLI · T03, the revisions and the staleness · T12, the document builder · T08, the React workbench · T13, the layer's report operation · T09, the end-to-end smoke path — and then the fixes the gate's own review and that demonstration found: the doctor's token file, the service's **session per request** (it shared one session across concurrent requests, and the workbench reads eight paths at once), **`labcairn serve`** (nothing started the local service at all), the **ingestion operation** (no surface could bind a material, so a report could carry only disclosures), the material walk's recorded path, the report's **material in its own chain** (a claims-only report could never be marked `STALE`), the Markdown's **whitespace**, and the refusals nobody watched · then the **two blockers and six notes** the three surfaces' review found — the demonstration's **exit code** was not load-bearing, a stage run that followed an approval **planned a second operation**, the CLI's prose form and its JSON form could disagree, the token was not compared in constant time, the event stream's session was asserted against the wrong session, three of the demonstration's comparisons could be narrowed, the binding's docstring stated a distinction the code could not express, and a module docstring denied an import the module made · and then the **five the fixing found**: a **time bomb in the gate's own exit demonstration** (it failed after 13:00 UTC, and no CI run had ever run after 13:00), a parked stage that raised a raw `IntegrityError`, a resumed run that could **attempt an effect nobody authorised**, a grant of a lapsed approval that reached the database as a raw `IntegrityError`, and a duplicated sentence in the demonstration's own output · and then the **four the last round found**: the rule that does the watching was not itself watched, one command-level refusal was watched by nothing, the pairing of a witness with the refusal it watches was itself unwatched, and the crash fix's catches were load-bearing and unwatched. LC-P1-11's and LC-P1-12's acceptance reviews are written, both **PASS WITH NOTES**, and **the gate's own independent review is what discharged the board's rule for both** — two reviewers who wrote none of the gate's fixes, one of whom **failed the gate five times on a clean property table** — its findings fixed and re-reviewed by itself each time — and the other of whom **came back BLOCKED five times and FAIL once**, the first on two blockers and six notes, one of the blockers sitting directly under the gate's own exit test, and the last, at `600daa8`, on **this round's four findings**. **Every finding is fixed**, and both reviewers re-ran their own mutations against the fixed code. **G3 is closed**, on the independent review at `d0341db` — verdict **PASS WITH NOTES**: a reviewer that wrote none of the gate's fixes broke each of the gate's fourteen fixes in turn and **no mutation survived** ([gate review](acceptance/G3-acceptance.md)). No decision stands between the two gates. |

**Open issues carried forward** (full table with owners in [`PHASE_1_WORKORDERS.md`](PHASE_1_WORKORDERS.md)):

- Copyright ownership **is resolved and the licence is granted**: the root `LICENSE` carries MIT, `Copyright (c) 2026 Tonghe Du`, confirmed by the owner on 2026-11-06.
- ~~**The surfaces never run the recovery pass.**~~ **CLOSED after the gate**: `run_stage` calls `labcairn.application.recovery.reconcile_abandoned` after the policy verdict and before any consent is spent, so a crash through a surface leaves its operation `UNCERTAIN` with the stage blocked, and the next `task run` is **refused** with `operation_uncertain` rather than planning a second one. What a surface may not do is answer the doubt itself — the predicted hash is not recoverable from the store — so `labcairn task reconcile <operation-id> --expected-sha256 <hash>` is the operator's half, and a `CONFLICT` stays blocked and writes nothing. **The half that remains**: a probe can say the effect landed, but the interrupted transaction (confirmation, completed stage, receipts) is performed by the run that follows, so one effect leaves two operation rows. Recorded in [ADR-0003 C2](adr/ADR-0003-event-and-permission-model.md) and watched by `tests/test_fault_injection_e2e.py::test_a_task_continues_from_what_was_recorded_after_a_crash`.
- **The protocol's real-model smoke has not run as a standing witness**, and cannot here: no credential is configured in this tree, and Phase 1's **default offline run** reads no environment variable (the provider layer reads one, where a workspace's `providers.json` names it). LC-P1-03's own clause *"real smoke on at least one provider"* **was** met once by hand — `6ace4a4`, 2026-10-16, on an owner-supplied credential — and that is the distinction the records kept collapsing: **the clause is met, the gate class is not discharged**. **None of the protocol's six Phase 1 blockers names a real provider**, and the sixth now says what a declared, recorded skip is — but the smoke itself is **still owed**, and it is the owner's to supply. **Updated 2026-10-28:** the class now has its witness file, `tests/test_real_provider_smoke.py`, and it **ran twice** on an owner-supplied credential (`MiniMax-M3.1-Flash` over an Anthropic-protocol endpoint; `tool_calls` and `usage_reporting` ok, both structured-output forms declined in the client). What is still owed is narrower than it was and it is still the owner's: a **CI secret**, so the class runs on a commit rather than on a machine.
- **PyMuPDF was avoided**: [ADR-0008](adr/ADR-0008-pdf-ingestion-library.md) chose pdfplumber and pdfminer.six, both MIT, over PyMuPDF, whose AGPL branch would have constrained a future MIT release.
- Reference isolation **is now enforced on `main`** since `2551366`: `tests/test_no_reference_leakage.py` and the `reference-exclusion` required status check. No collected count is stated here, because that number moves whenever a witness is added; the count a run measured belongs to the dated record of that run, and the status check is what says the file is enforced. It was prose until LC-P1-01 merged.
- The five upstream pin SHAs were **verified present on GitHub at LC-P1-00 review time**. The standing risk is upstream force-push or garbage collection, which no local practice prevents; re-verify with `git ls-remote <url>` before relying on a pin.
- **The fabricated-DOI half of LC-P1-09's clause is still unimplemented**, and the gap is structural: the ledger holds no external identifier for a source, so a report can only cite locators unless a later gate changes that.
- **G1's and G2's work orders still have no independent review.** The board's rule — a row is marked done only when an independent review at a named commit says so — is unsatisfied for them. **Corrected 2026-10-29, because the reason this line gave was wrong.** It said the reviews and the fixes *"were the same party in every case"*; the gates' own records say something narrower and less comfortable — *"A reviewer who did not implement any of this ran this document against the code. **This is internal cross-validation by two agents, not an external independent audit**, and is not evidence of one"* ([`G2-acceptance.md:98`](acceptance/G2-acceptance.md) — `internal cross-validation by two agents`), and [release notes §2.9](RELEASE-NOTES.md) calls it *"a reviewer who did not implement the work, but who was inside the project"*. So the reviewer was a different agent, and the rule is still unmet — because the reviewing party was inside the same project and session as the work, and because the owner ruled on 2026-10-28 that the two AI retro-review rounds since then are **procedural independence, not human** and do not discharge it. [`G1-G2-human-review-checklist.md`](acceptance/G1-G2-human-review-checklist.md) is what a named person works from: 33 clause rows with the node id and the mutation each one turns red, the commits both gates have taken since they closed, and the four places these two records are weakest. **Prepared 2026-10-29; not executed.** G3's three work orders have an independent review, at `d0341db`, and the decision of 2026-10-18 that let LC-P1-08 proceed to LC-P1-09 without one was superseded on 2026-10-20, when the owner decided that the gate closes **after** an independent review rather than instead of one.
- ~~**The exit demonstrations of G1 and G2 are run by nothing**~~ **RESOLVED**: `tests/test_earlier_exit_demos.py` runs each of them as a subprocess, **with the exit code as the assertion**, and its own witness checks that a broken guard turns that code red. It was dark for three gates and the reason was a skip that outlived the defect it waited for (the gate's review, S6/R3). LC-P1-10's and G4's demonstrations were already covered.
- ~~**matplotlib's bundled fonts bring a licence obligation** that the root licence line does not cover~~ **MEASURED**: [the font audit](acceptance/LC-P1-14-font-licence-audit.md) checked what actually reaches a user and found **no third-party font file in any artefact** — the DOCX has a `fontTable.xml` and no `word/fonts/` part, the PDF **references** the core Type 1 faces rather than embedding any (`/FontFile`, `/FontFile2`, `/FontFile3` all absent), and the figure is a raster, so its text is pixels. The release gate's font check now watches by extension **set**, not by file name (the second review's R15).

**What is not yet true of this project:** `main` now holds a research workspace's **spine** — versioned contracts, a permission boundary, a durable task store with crash recovery, material ingestion with locators, a lexical index and an evidence ledger, bounded statistics with a deterministic figure, and a reproducibility manifest — **and all three of its surfaces**: the report's document model with its four renderers, the report artefact manifest that lists what a report is made of, the one application layer that the CLI, the local API and the web UI all call, the Typer CLI, the local FastAPI service, and the React workbench. **A research task now runs end to end from the CLI** — the smoke path (T09) does it from a clean workspace, with no network call and no credential — and the three surfaces produce the **same** report, which is G4's exit test · **what that demonstration did not exercise** is the React application: the workbench is driven through the API it reads, so *"CLI and UI show identical Task state"* is discharged **through the API** rather than measured between the two, and the claim the report carries **was made by the demonstration, not by the product**.

| Phase | Focus | Exit gate |
|---|---|---|
| P1 — Foundation & MVP | Standalone local-first Agent, typed tools, task/resume, evidence anchors, bounded analysis with a deterministic scientific plot, a first-party research Skill, report delivery, CLI + local Web | Fresh external install and end-to-end evidence-backed task, with security/recovery/quality tests |
| P2 — Scientific Intelligence | Better retrieval, citation identity/support, advanced analysis sandbox, higher-fidelity scientific plots, editing, expanded research Skills, conditional reviewers/subagents, **and the mentor-guidance trajectory line** (learning a paper's revision history, not its final text) | Measured capability gain against a frozen P1 baseline, no scientific-claim inflation |
| P3 — Production & Ecosystem | Stronger isolation, packaging, plugin/MCP trust, Windows/macOS/Linux distribution, robustness, observability, docs, benchmark expansion | **Proposed owner decision (2026-11-06):** a Windows research-group internal trial with one DOCX revision loop and one bounded real-model check; multi-platform public release moves to a later work package. This row is a planning proposal, not an approved work order. |
| P4 — Continuous Improvement | User feedback, targeted refinements, provider/format coverage, incremental UX/performance improvements | Small reviewable releases with regression tests and clear changelogs |

Phase 2 items listed against scientific plots and research Skills are **upgrades** of Phase 1 capabilities, not their first delivery. Phase 1 **delivers** a deterministic plot (`LC-P1-10`) and a first-party `research-report` Skill (`LC-P1-07`) — both are on the status board as `PASS WITH NOTES`; Phase 2 raises their fidelity and breadth.

### Phase 2 has two lines, and the owner ruled on both (2026-10-29)

**Line A — the six foundational tickets** in
[`plans/PHASE_2-work-orders-draft.md`](plans/PHASE_2-work-orders-draft.md)
(`LC-P2-00` … `LC-P2-05`): freeze the P1 baseline, restart-durable consent,
the model-call path, the competitor baseline, citation identity, and
retrieval quality.

**Line B — the mentor-guidance trajectory**, in
[`plans/PHASE_2-mentor-trajectory-work-orders.md`](plans/PHASE_2-mentor-trajectory-work-orders.md)
(`LC-P2-06` … `LC-P2-14`): the system learns how a paper was *corrected* —
the draft, the advisor's tracked changes and comments, the student's
response, the review, the outcome — and proposes guidance on a new paper it
has never seen.

**Three owner rulings, 2026-10-29:**

1. **Line B is part of Phase 2**, as an additional line. PR #125's six
   tickets keep their numbers and their scope, and neither line waits for the
   other.
2. **The pilot is a controlled single machine** with an offline intake
   directory, one administrator and a few invited annotators — ADR-0015 D6's
   assumption. **Not** a shared server: the multi-user identity and
   row-level access work is a later ADR, and opening a LAN or public
   service before it exists is out of scope.
3. **The first implementation is LC-P2-08** (the paper project and the
   version graph), because LC-P2-06's grant table names the paper project
   it covers, and because a revision event that nothing can store is a
   reading and not a record.

**What the ruling does not say.** It does not say the guidance agent
works. LC-P2-14 exists to find out, and its acceptance explicitly allows
the answer to be *"no measurable gain"*.

**Where Line B stands (2026-11-01).** **LC-P2-08** (the version graph),
**LC-P2-06** (the data governance), **LC-P2-09** (the feedback chain),
**LC-P2-10** (the process annotation and the gold set), **LC-P2-11** (the
guidance memory), **LC-P2-12** (the three-role loop), **LC-P2-01** (the
model-call path) and **LC-P2-02** (restart-durable consent) are merged,
**and the phase's two work-order lists are now one ticket**
([`plans/PHASE_2-work-orders.md`](plans/PHASE_2-work-orders.md)), which
says what is built and what is left.

**What LC-P2-10 settled, and what the later tickets read:** a closed vocabulary the chain's
own words come from, an annotation guide, a synthetic corpus whose every
item carries **two independent readings and an arbiter's row**, and an
agreement reported **with its denominator and with the readings that were
made without the labels kept in the tree**. **And what it did not
deliver:** the labels were written by sessions rather than by people, and
the pilot corpus is still the owner's.

**And what the mentor's own material settled, on 2026-11-01.** Two
projects, eighty comments — **forty-six on the first paper, thirty-four on the
second** — **1819 recorded changes** (printed beside the two projects; no
record names which files that count covers — see the note below) and **the
owner's own judgements** on ten correspondences: **two hold, eight do not**, so
**the memory serves one rule of sixteen and reports fifteen**.

**One quantity, printed with two figures — read which record prints which.**
The other figure for the same quantity is **1528**. It is the value
[`acceptance/LC-P2-09-acceptance.md`](acceptance/LC-P2-09-acceptance.md) §9.1
prints for `revision_events` on 2026-11-01, and
[`handoff/CURRENT.md`](handoff/CURRENT.md) names it as **the first paper's**
count: 1528 recorded changes, of which **1439** are `edit_actions` and 89 are
the marks an operation at a point leaves behind. **1819 is the figure the
2026-11-02 re-measurement put in the sentence that lists the two pilot
projects** (`62caeb8` on this row, `d6cc4ee` on the ticket), replacing 1528 in
that same sentence; `1439` and `32` left with it, and `36 correspondences` and
`eighteen version edges` arrived in its place. **What the tree does not say is
the reconciliation** — no sentence states which corpus each figure covers or why
the count moved. The pair runs through the correspondences too: **22** put
forward are named as the first paper's, **36** are printed beside the two
projects, and again nothing states the scope. **Neither figure can be re-derived
from this checkout**: `git ls-files` reports no `.docx` file in the tree, the
pilot corpus is the owner's, and the counts live in the pilot database. So each
belongs to the record that prints it, with its date, and **a figure quoted here
without the record it came from is exactly the defect this row was carrying**. **The retrieval's
threshold did not move** — a rule is served on a source a judgement says
was answered — and **the chain's judgement is a fact**: a second judgement
on the same correspondence does not undo the first, and a wrong judgement is
corrected **on the rule**. The second paper's **eighteen version edges**
were built from the timestamps inside the material itself, on 2026-11-02.

> **Dated snapshot — true when written, superseded since.** The sentence
> above is the state as of 2026-11-02, and it is left as written. **A later
> read of the pilot store changed what those edges are**, and the change is
> recorded: [`acceptance/LC-P2-28-phase2-open-items.md`](acceptance/LC-P2-28-phase2-open-items.md)
> §1 read the store on 2026-11-06 and found **7 batch-10 edges and 28
> batch-11 edges, all `source='model'`, all with `accepted_by IS NULL`**; the
> owner's decision that day was to **leave all 35 unaccepted**, because the
> material does not establish the editorial rounds' order. The same record's
> §2 states the other half: **the second paper's three versions have no
> connecting edge**. So "eighteen version edges were built" and "the second
> paper contributes none of them" are both true, of different things — edges
> that were *built* against edges that were *accepted*. A reader who wants the
> current state should read `LC-P2-28`; a reader who wants the 2026-11-02
> state should read the sentence above.
**What was left at that date** is in the merged ticket: the blind
evaluation's real run (its machinery is built and mutation-verified
twice), retrieval quality beyond three papers (its machinery — the
citation-support sample's schema, loader, measurement and `--citation-sample`
wiring — is built and mutation-verified, 2026-11-04; the human pass over
produced reports is the part left), and the competitor
comparison.

**Where Line B stands (2026-11-02, later).** Everything the 2026-11-01
entry lists is merged, and more has landed since: **the reader reports
one tracked change once** (the drawing-text-box double-read, with the
shape in the corpus so the witnesses catch it by construction), **the
peer-review loop has its judgement half** (the settlement over a reply,
LC-P2-13), **the P1 baseline is frozen** (the exit gate's denominator,
measured on `db39f58`, six conditions verified comparable end to end),
**citation identity is built** (a record can carry a scholarly
identifier with its provenance, a claim may not rest on one nothing
resolved, and `not_attempted` is recorded rather than silently sent —
LC-P2-17), **the blind evaluation's mechanical preparation is built and
mutation-verified twice** (five arms as data, the by-paper leak check
that names every shape, the anonymous sheet that refuses an arm key,
the paired sign test whose not-significant verdict is first-class —
LC-P2-14's machinery), and **five acceptance
records carry an independent review** (every mutation re-applied by a
session that built none of them, every witness watched). **The first
unseen paper has since been assembled into those arms and the dry run
walked end to end on it** — 12 cases, 60 stub calls, zero provider calls,
the leak check run against the real chain and clean. **The owner approved
a real run on 2026-11-04, and a single-case calibration was run before
scaling**: three arms metered 52779 tokens against an estimated 10808,
so the estimate was wrong by 4.88x and scaling stopped by the owner's own
rule. The machine was then repaired — the shared-loop fault, approval
consumption before the wire, missing output policy and the arrangement
pair's runnable path — and one case was recalibrated: all five arms
answered at **27209 tokens** (8210 in, 18999 out), **48.45%** below the
old measurement but still **2.52x** the original estimate. The owner then approved the 12-case scaled run: all **84** calls
answered at **398555 tokens** (115337 in, 283218 out), 87.19% of the
457111-token hard ceiling, in 51.9 minutes. The five-arm B / arrangement
B-only item-id collision was found and repaired by adding a run scope
to the anonymous digest; the 84 paid-for answers were rebuilt into 84
distinct blind items without another provider call. **The machine side
is complete but the measurement is not**: no human rater sheets or
arbiter exist, so D vs C, E vs D and B+C vs B-only all remain `NOT RUN`
with no p-value or significance claim. A second unseen paper and the
human ratings remain owner-side work
([`LC-P2-14-unseen-material.md`](acceptance/LC-P2-14-unseen-material.md)).
**Of the merged ticket's six, four were built at that date and two were
left**: the blind evaluation's human scoring and second paper, and the
competitor comparison (brief written, preconditions met, budget and
final pick the owner's call). Retrieval quality beyond three papers waits
on a corpus read by a human, per LC-P2-14's own protocol.

**Where Line B stands (2026-11-05).** **Both unseen papers have been run
end to end, and the close-out that reads them is wired.** The second paper
(eight versions of one manuscript) dry-ran at **65 stub calls** and zero
provider calls; the owner approved the real run, which answered **91 of 91
calls** at **404802 metered tokens against a 577000 hard stop (70.16%)**,
zero truncations, after one calibration case measured **28850 tokens**
against paper 1's **27209** (**1.06x**, inside the declared **1.25x** stop
line) — commit `5ba89cb0e801baa3fb61d1eca534111989d06770`. The close-out
assembles the second paper's **91 volumes** into two anonymous sheets (**13
per arm A–E, 13 `B-only`, 13 `B+critique`**, 91 distinct ids) while the first
paper's **84 volumes** read exactly as before; its witness file grew from
**99 to 107** — commit `852327e0ed32a431d7d4e57b83fc32db18b59109`, on the
machinery of `d761364aa520740af4937e57590d12b4ebf03eda`. **The measurement is
not made**: no sheet is filled, no significance exists and no capability
claim follows.

**Batch 7 (review–response–revision) is in the tree as two negative
witnesses and a read-only route pilot.** The recon rule counts **432 / 66**
red runs; the pilot's own rule lands on **401 / 62**, and its store holds
**37 `replies` rows (29 + 8)**; no full ingestion was performed — measured at
`01ce84be58aebbfe23b8f18f3ca3a08c3041206e`, landed at
`6550fa8d73f57ec88bbbe87910d66c0903522d5b`. **The retrieval metric's
machinery is built but the metric is not measured**: a five-field sample
table whose loader refuses any sixth field, an empty sample that reports
`NOT MEASURED` and never a 0/0 rate, and a `--citation-sample` path — commit
`a10acb0cc90c87e2df5517b4818c6424497fe164`. **The competitor baseline has a
live run**: both sides ran under `MiniMax-M3.1-Flash` on a **USD 50.00**
budget, and the aligner reports **comparable — all six conditions met**; our
side scored **69/89** numeric exactness, **1/1** unsupported-claim detection
and **4/4** recovery, paper-qa **183/232** recall, **1/1** and **0/4**, on
different denominators and therefore with no task-1 pair — commit
`66e0ab964309b4781af03d8b199d525b058b956f`. **The anchor that covers no text
is stored as covering no text**: `position` is a third status, schema `0023`
(commit `b1f40cae796a458087e5a77bbcb1c64bb7b96bd1`), and the SOW (2)
correction run on the real store on 2026-11-04 leaves **59 fresh / 21
unanchored / 0 stale over 80 rows**, with no empty-text `resolved` row and no
`sha256("")` digest anywhere — commits
`b1f23e5687ecdf4362c22206743ce87cbf961388` and
`918c3e98fd57562def2379072d4ffe5060adb9c7`.

**Where Line B stands (2026-11-05, later the same day).** The close-out has
now run: both papers' sheets were filled by independent reader sessions, and
the owner decided on 2026-11-05 that an **independent agent session may stand
in for a human reader** (the records say the substitution, never that a human
read). Agreement **343/420** and **441/455**; 77 and 14 disputes settled by
third readers; **all 30 verdicts NOT SIGNIFICANT** — commit
`c656e9a63263e19829f1b45abbd0f8d6cbec7406`, decision
`83bfb24080a6db41e3623c7cae7d9b15b4469c05`. **The G1/G2 checklist ran**: 33
rows, **21 A / 12 B / 0 C / 0 D**, the twelve B rows naming witness problems;
the independence clause is named as *not* discharged by that review — commit
`b7dad3e07e01bd7f974ddc3ce0e565bf243a086b`. **The citation-support metric is
measured**: `evidence-locator-validity` **36/45** over a 45-row sample, with
the frozen P1 baseline predating the key so no pair prints yet — commit
`351843c4d47937eb03753a98d5483d659a0aebad`. **The rule layer's third rule has
a confirmed check**, bound to version 1, with the unconfirmed-bind refusal
demonstrated on the real rows (the store holds 25 confirmed rules, 25 checks,
25 bindings) — commit `d912b8667fb3015b8017eff94635282f6390e78b`. **Batch 8's
draft chain is a version graph** in the pilot store: 9 versions, 7
owner-accepted edges, 2,289 revision events, no rule distilled — commit
`3c1f731823442d973c129b9e729cd7bf48915b93`. **Batch 9's response letters
routed through `replies`**: 8 letters, 72 `Point` items (46 distinct), the
agriculture 20 pairs and MNB 24 pairs written to a fresh scratch store and
read back 44/44 with matching hashes; the mixed-source water-supply letter
was not touched, and the English revised manuscripts are absent from the
material — commit `bdadbadc90d745c20c6617785051850982354e30`.

**Where Line B stands (2026-11-05, end of day).** Phase 2's exit gate is
**CLOSED, PASS WITH NOTES**: the measured answer is *no capability gain*, 30
NOT SIGNIFICANT verdicts, with five notes attached — commit
`4b696595c625371c6a115abe960403a50862731c`. The locator baseline is frozen
over the filled 45-row sample (`evidence-locator-validity 36/45`, five offline
classes green, two independent readings agree 45/45) — commit
`b7aed930c3d225aa95bd10ad77467c5f2adaa0b3`. An independent agent session
re-ran G1/G2 (19 A / 14 B / 0 C / 0 D), the four B-row witness gaps were
closed, and CEJ full ingestion was written as design only (`ADR-0020` +
LC-P2-28) — commits `460c0f9b08b8a812ffea1f471ee317d1f1400b8c`,
`791bca0b97cf3f9be8ed5d05c5669089799fa45e`,
`a62a9573d79329678690cceffa2d102e0d4bd5c6`. **Batches 9 and 10 are in the
pilot store**: the water graph (3 versions / 1 unaccepted edge / 345
revisions / 5 comments), the eight-directory graph (8 versions / 7 unaccepted
edges / 17 OLE2 refusals / no fabricated events), four batch-9 negative
witnesses and three batch-10 negative witnesses. Batch 10's first two-gate
write stopped on a missing isolated `TEMP` directory, was rolled back
byte-for-byte, then succeeded — commits `ab6f13f19d2dc553756d07082a7fbd2ee85bd273`,
`d6554a85900d62a3a08f658f47c8fa41c017c681`,
`8e2ce16de209af5d90528491597f22dfc636007e`,
`f2333220936e9b710a87648bc79fca9199a307e9`,
`23e5f312dd1b6949b28c26ce931d477a2eb843cf`.
The final whole suite on this tree at `9aaa8b9` is **4,941 passed, 14
skipped, 0 failed** in 31 minutes (no `PYTHONPATH`, isolated temp and
basetemp outside the repository); at that 2026-11-05 snapshot `main` was
**37 commits ahead of `origin/main`**, unpushed by the owner's choice. The
licence, the CI provider credential and the next material batch were the
owner's. That paragraph is a dated historical snapshot: PR #148 has since
merged and the §Current position pointer above carries the delivery state.

## Phase 1 upstream research

**LC-P1-00** is a new lightweight prerequisite and continuing reference task: establish separate local clones of selected top Agent/scientific-Agent repositories, record precise SHAs and license context, and use ADRs/tests to justify architecture choices. Do not vendor/reference-clone entire repositories inside the public repo. See [`UPSTREAM_REFERENCES.md`](UPSTREAM_REFERENCES.md). P1 now contains **15 work orders (00–14)**, with G0 for reference setup before the original G1–G5 gates.

## Review protocol

1. Complete all work orders and exit gates for the current phase. Internal commits and PRs may be used during the phase.
2. Push a verifiable GitHub commit SHA or PR, plus actual test results and demonstration evidence.
3. Independent reviewer examines source, contracts, tests, security and demonstration; statuses: PASS / PASS WITH NOTES / BLOCKED / FAIL.
4. Fix blocking findings before phase close. Only then issue the *next phase's detailed* work orders based on implemented reality.

**Hard principle:** Phase 2/3 features do not excuse failure of Phase 1 boundaries; security and evaluation start in Phase 1 and mature thereafter.
