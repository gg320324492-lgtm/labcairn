# Architecture audit — LabCairn

> **Correction notice (2026-12-06).** §3.1's dead-code verdicts were rechecked
> read-only in `architecture-recheck-2026-12-06.md`, with the commands that
> reproduce each finding. One verdict was wrong (`consent.decide` *is* called
> by `application/stages.py:204`) and one row's evidence was misattributed
> (`binding.py:479` calls `papers.feedback.record_feedback`, not
> `application/chain.record_feedback`). This report is left as the reading it
> was taken at; the recheck record is the correction.

**Date:** 2026-12-05
**Type:** read-only audit. No code, test or document was changed to produce it;
the only file written is this one. No suite was run (the owner's instruction for
this pass); every number below was measured by reading the tree at this commit,
not by executing it.
**Tree measured:** worktree `objective-dubinsky-0349ec`, branch
`claude/objective-dubinsky-0349ec`, one commit `e702efda` above `main`'s merge
of batch 33 (`c68e177c`).

**Method.** File and line counts came from `find`/`wc`. The call graph came from
`grep` over `src/labcairn/`, plus two AST passes (Python 3.12, run with
`-I` from the shared notes folder, so nothing was written inside the repository):

- which public names of `src/labcairn/application/` are imported by
  `api/routes.py` and `cli/commands.py` (surface reachability);
- which `labcairn.*` modules are imported by a `tests/test_*.py` file
  (direct test reachability).

AST import matching is literal, so a name reached through a lazy import inside
a function is still caught (`ast.walk` descends into function bodies); a name
reached only through a re-export chain that renames it would not be. Where a
finding rests on absence, the grep that established the absence is named.

---

## 1. The three layers and the real call chain

```
 ┌──────────────────────────────────────────────────────────────────────┐
 │ SHELL  shell/src/  (Electron main process, ~1.8 kloc)                │
 │   main.mjs ── spawns ── service-supervisor.mjs                       │
 │      │        (owns drain: graceful signal, bounded wait, group kill)│
 │      └── spawns `labcairn serve` (the CLI's serve command)           │
 │           shell/src/main.mjs:190  win.loadURL(pageUrl)               │
 │           pageUrl = the origin the service reported                  │
 │           (service-supervisor.mjs:303 `http://127.0.0.1:${port}`)     │
 │           preload.cjs exposes exactly two IPC calls: status, guard    │
 │           (preload.cjs:268) — no product logic in the shell          │
 └──────────────────────────┬───────────────────────────────────────────┘
                            │ HTTP, loopback only
 ┌──────────────────────────▼───────────────────────────────────────────┐
 │ WEB     web/src/  (React + TS workbench, ~21 kloc incl. tests)       │
 │   App.tsx → app/Workbench.tsx                                        │
 │     batch read: app/useWorkbench.ts — 8 reads in one effect           │
 │       (task, plan, steps, sources, artifacts, tasks, health, …)       │
 │     writes: grant approval, request consent, render report,          │
 │       select task, run figure (Workbench.tsx docstring)              │
 │   panels that need parameters read for themselves:                   │
 │     views/usePanelRead.ts (Guidance, Issues, Proposals, Trajectory)   │
 │   one HTTP client: api/client.ts — relative paths only,              │
 │     token in an Authorization header, never in a URL                 │
 │   types: api/generated.ts — GENERATED from the API's OpenAPI         │
 │     doc (api/typescript.py); test_api.py compares it on every run     │
 └──────────────────────────┬───────────────────────────────────────────┘
                            │ 62 FastAPI routes, one origin
 ┌──────────────────────────▼───────────────────────────────────────────┐
 │ API      src/labcairn/api/  (5.1 kloc)                                │
 │   app.py  create_app — three guards in order:                        │
 │     1. bind address  (api/bind.py ensure_loopback refuses non-        │
 │        loopback before the service exists)                            │
 │     2. origin policy  (every cross-origin request refused)           │
 │     3. session token  (required on every mutating request)            │
 │   app.py:323 mounts the built web app at "/" — one origin total      │
 │   routes.py — every handler is three lines: parse, call one          │
 │     application operation, return its model. Refusals are not        │
 │     caught here; the app's exception handler renders                 │
 │     ApplicationRefusedError uniformly (routes.py module docstring)    │
 │   session.py, selection.py, guards.py, contracts.py (request bodies), │
 │     events.py (SSE), typescript.py (generated-types generator)        │
 └──────────────────────────┬───────────────────────────────────────────┘
                            │ 154 public names re-exported by
                            │ application/__init__.py; routes import 67,
                            │ cli imports 41 (measured, see §4)
 ┌──────────────────────────▼───────────────────────────────────────────┐
 │ APPLICATION  src/labcairn/application/  (38 files, 22.3 kloc — the    │
 │              largest package; the seam every surface goes through)    │
 │   context.py  ApplicationContext — workspace, task, policy, store    │
 │   refusal.py  ONE refusal type: ApplicationRefusedError(reason, msg)  │
 │   models.py   the response models the API serves verbatim            │
 │   ~40 feature modules: tasks, stages, evidence, approvals, consent,  │
 │     papers, chain, guidance, roles_run, trajectory, recovery, …       │
 └──────────────────────────┬───────────────────────────────────────────┘
                            │ db/repository.py is imported by 29 modules
 ┌──────────────────────────▼───────────────────────────────────────────┐
 │ DOMAIN + STORE  (14 packages, ~57 kloc)                              │
 │   db/  models.py 4.3 kloc (SQLAlchemy tables), repository.py 1.9 kloc│
 │        session.py, migrations.py, materials.py, ledger.py            │
 │   guidance/, papers/, evidence/, material/, analysis/, reports/,    │
 │   editing/, roles/, skills/, providers/, recovery/, sources/,        │
 │   diagnostics/, runtime/, security/, workspace/, core/               │
 │   SQLite + SQLAlchemy + Alembic (36 migrations/versions/*.py)        │
 └──────────────────────────────────────────────────────────────────────┘
```

The chain in one line each:

- **Shell → service.** `shell/src/main.mjs` spawns `labcairn serve` through
  `service-supervisor.mjs` (graceful drain, bounded wait, forced group kill),
  waits for `ServiceStarting` *and* a `GET /health` 200, then loads the
  reported origin. `serve` is a CLI command (`cli/commands.py:2782`) that
  calls `api.create_app` and mounts the web build (`cli/commands.py:2912`).
- **Web → API.** Every request goes through `web/src/api/client.ts`
  (relative URLs only; token in a header). The workbench holds no state of
  its own — `app/useWorkbench.ts` re-reads on every render; the docstring is
  explicit that this is what makes the refresh rule true rather than
  asserted.
- **API → application.** `api/routes.py` imports 67 public application
  names (measured). Handlers are three lines by rule, not by accident: a
  handler that read the store itself would be a caller the guard does not
  reach (routes.py module docstring).
- **Application → domain/store.** Feature modules call domain packages and
  `db/repository.py`; the store's unit of work wraps writes
  (`context.store.unit(...)` in routes.py:1817).

**Entry points a newcomer needs.** Routes: `src/labcairn/api/routes.py`
(62 `@router.` decorators, tags: service / task / source / evidence /
artifact / approval / stage / report / events / mentor). CLI: 25 typer
commands across 6 groups (`init`, `doctor`, `serve`, `task *`, `sources *`,
`artifacts list`, `guidance rule-confirm`, `roles run`, `suggest`).
Application operations: the table in
`src/labcairn/application/__init__.py` ("The operations", each mapped to the
capability it spends). Web views: 37 files under `web/src/views/`.

---

## 2. Packages: responsibility and size

Measured with `find … -name '*.py' | wc` per directory. Lines are Python
source; `web` counts `.ts/.tsx/.css`.

| Package | Files | Lines | Role | Weight |
|---|---|---|---|---|
| `application/` | 38 | 22,294 | The seam. Every surface reaches the store through it; one refusal type; the response models | **core** |
| `db/` | 8 | 7,205 | SQLAlchemy models, repository, session, migrations, materials, ledger | **core** |
| `papers/` | 14 | 8,303 | The paper chain: binding, edits, feedback, replies, responses, revisions, assessments, version graph | **core** (largest domain package) |
| `cli/` | 5 | 6,388 | Typer CLI; `commands.py` alone is 4,665 lines | core surface |
| `material/` | 15 | 6,071 | Material readers (PDF, docx, pptx, meeting text) and ingestion | core |
| `reports/` | 16 | 6,180 | Report rendering (templates, receipts, revisions) | core |
| `api/` | 10 | 5,093 | FastAPI service: routes, guards, session, SSE, contract generator | core surface |
| `analysis/` | 13 | 5,634 | Analysis catalog, operators, figures, report checks | core |
| `evidence/` | 15 | 5,541 | Evidence records, indices, identifiers, states, cite support | **core** (provenance backbone) |
| `providers/` | 15 | 5,663 | Model providers, budgets, ledgers, bounded runs, stop-loss | core (wire boundary) |
| `skill*` packages (`skills/`, `editing/`, `guidance/`, `roles/`, `recovery/`, `security/`, `sources/`, `workspace/`, `runtime/`, `diagnostics/`, `core/`) | 4–15 each | 1.2–3.8 kloc each | Feature domains; `security/` (3.3 kloc) is the capability/approval/permission spine | core |
| `web/src/views/` | 49 | 11,460 (+3.3 kloc app, 3.2 kloc api) | The workbench's panels | core surface |
| `shell/src/` | 9 | 1,774 | Electron main, supervisor, preload, guards | thin by design |
| `tests/` | 276 `test_*.py` (+22 support files, `evaluation/` harness) | 222,513 | Witnesses, one per claimed property | **the largest layer by far** |
| `scripts/`, `migrations/` | ~40 / 36 | — | Operational tooling; ordered schema migrations | support |

**Peripheral, in the honest sense:** `core/providers/` (protocol + fake
provider, 4 files) is a test double surface used by `application/model_*` and
the CLI; `diagnostics/` (2 files) packages the doctor report;
`web/src/fixtures/` is empty; `web/src/report/` (73 lines) is a thin
pass-through. None of these is dead — each is imported — but none is where
the product's decisions live.

**What the size numbers say.** The application layer is 3× the API and 6×
the CLI: the surfaces are thin *by design* (routes are three lines; the CLI
renders models rather than deciding), and all the behaviour sits in the
seam. The test tree is 10× the product tree — consistent with this
repository's rule that a claim without a witness is not held.

---

## 3. Known gaps

### 3.1 Capability implemented but no surface reaches it

Measured: 321 public definitions in `application/`; 67 reached by the API,
41 by the CLI. The names below were additionally checked with
`grep -rn "\b<name>(" src/ tests/ web/` — a name with **zero** call sites
outside its own module and `__init__.py` is unreachable from every surface
and from every other module; a name with internal callers is reachable only
in-process (a library API, not a product surface).

| Capability | Evidence | Verdict |
|---|---|---|
| Paper version graph writes: `record_project`, `record_version`, `record_edge`, `record_confirmation`, and reads `read_version`, `read_edge`, `list_versions`, `list_edges`, `list_rejections` | `application/papers.py` defines them (lines 367, 564, 645, …); grep for each finds callers **only** in `application/__init__.py` re-exports. `api/routes.py` imports none of them; `cli/commands.py` imports none | **No surface, no internal caller — dead as a product path.** The version graph *is* reachable through `/trajectory/graph` (`read_project_graph`, routes.py:1117), which reads the graph without the write/read-by-id operations. **Needs verification** whether `papers/` domain modules (which do their own graph work) make `application/papers.py` redundant |
| Chain feedback loop: `read_replies`, `settle_reply` | `application/chain.py`; zero callers outside `__init__` (grep). `record_feedback` *is* called — by `papers/binding.py:479`, a **domain** module | Writes reachable (through the domain inversion, §3.3); the reply-reading reads are not |
| Run bookkeeping: `ensure_run`, `ensure_stage`, `move_operation`, `complete_operation`, `record_refusal`, `plan_approval`, `block_stage`, … (13 names) | `application/records.py`; called only by sibling application modules (`approvals.py:189`, `stages.py:266,292,321`, `roles_run.py:601`) | Internal plumbing — correct as library API, but nothing outside the application layer can drive a run's state machine except through `run_stage` |
| Guidance check writes: `write_guidance_check`, `write_guidance_check_confirmation`, `write_guidance_check_withdrawal`, `write_guidance_rule_check`, `read_guidance_checks`, … (19 names) | `application/guidance.py`; called by **domain** `guidance/checks.py:168,208` and `guidance/rules.py` — the inverse direction (§3.3). The API exposes only rule confirm/publish/retract and `/guidance/usable` | Checks are settable only through the domain modules' own entry points; no HTTP route names a check |
| Events page read: `read_events`, `EventPage` | `application/events.py:104`; the `/events` route instead uses `StoreEventSource` hung on `app.state` (routes.py:273, app.py:314; CLI wires it at `commands.py:2923`). `read_events` is exercised only by `tests/test_application_layer.py` | The paged read exists for tests; the product surface is the SSE stream. Two spellings of "read the event log" — **needs verification** whether the page read is meant to be exposed |
| Identifier resolution: `record_identifier`, `request_outbound_resolution`, `confirm_identifier_resolution`, `list_task_identifiers` | `application/identifiers.py`; no route, no CLI command imports them | Outbound identifier resolution is reachable only in-process |
| Role-run internals: `run_role_run`, `the_role_run_run`, `the_role_run_question`, `RoleRunTicket`, … (19 names) | `application/roles_run.py`; the route `POST /roles/run` performs ask+spend in one round trip (routes.py:2305) and calls `request_role_run`/`run_role_run` **through the module**, not through `__init__` names | Reachable, but only as one compound operation — the individual steps have no surface of their own |
| Recovery: `reconcile_abandoned`, `describe_abandoned`, `WorkspaceResourceProbe` | `application/recovery.py`; called by `stages.py:232` and `revision_loop.py:860` internally; CLI's `task reconcile` reaches `resolve_abandoned` (`commands.py:2171,2193`) | Reachable through `task reconcile`; the probe class is internal |
| Quality checks: `check_opinion_coverage`, `check_suggestion_correspondence`, `check_edit_scope`, `check_evidence_complete`, … (8 names) | `application/quality_checks.py`; no surface imports them; reached only via `run_round_quality_checks` inside the review flow | Internal to the review round |
| Consent evaluation: `decide`, `evaluate_all`, `evaluate_each`, `Authorisation`, `Verdict` | `application/consent.py`; `evaluate` is called as `evaluate_consent` by `analysis.py:50`; `decide`/`evaluate_all` have no caller outside the module | The decision function `decide` is not wired — **needs verification** whether it predates `evaluate` |

### 3.2 Documented gaps (from the acceptance records)

- **Row 7 — one real model** is a standing *named gap*: the drills and trial
  ran on the substitute provider only; a real de-identified case with human
  review of the suggestion has never been run
  (`docs/acceptance/LC-P3-08-exit-decision-2026-11-22.md` Field 4; held open
  per §14 item 7).
- **Row 5** — the seven named attack classes were not individually injected
  (six refusal classes observed); **row 6** — cancel/retry/recovery
  unexercisable in a build with no apply/publish stage; both are *measured
  gaps*, not passes (same record).
- **Port re-selection on a foreign listener** is a named gap of the shell
  skeleton (`docs/acceptance/LC-P3-05-shell-skeleton-2026-11-10.md` §10):
  the shell guarantees it never loads a port the service did not report; it
  does not yet re-select an occupied port.
- **A killed write leaves its `.lc-write-*.tmp` behind on Windows** —
  platform behaviour, recorded as a known limit with the consequence that the
  leftover is inert (`docs/plans/LC-P3-07-known-limits-2026-11-14.md` item 1).
- **The stop-loss is per-run, not per-session** (same doc, item 3).

### 3.3 Coupling that cuts against the layering

- **Domain packages import the application layer — 27 files do it**, among
  them `guidance/checks.py`, `guidance/distil.py`, `guidance/retrieval.py`,
  `guidance/rules.py`, `papers/{assessments,binding,edits,feedback,replies,
  responses,revisions}.py`, `roles/{critique,guidance,models,orchestration,
  spec,trajectory}.py`, `diagnostics/package.py`. Example:
  `papers/binding.py:60-68` imports `application.grant_approval`,
  `application.consent`, `application.revision_loop`. The application layer
  is supposed to be the only thing the surfaces reach; here whole domain
  packages reach *up* into it. Consequence: the "one seam" property holds for
  HTTP and CLI callers, but the domain modules are a second, unwired caller
  class that bypasses the seam's guard order.
- **The API reaches past the seam for one domain function**: `publish_rule_to_group`
  is defined in `guidance/rules.py:364` (domain) and called directly by
  `routes.py:1817`, as is `usable_guidance` (`application/trajectory.py:768`,
  which is in-seam). The closure record for the wording-drift finding
  (`docs/acceptance/library-refusal-surface-inventory-2026-12-01.md`) states
  the division is now *by subject* rather than by duplication — the state
  machine lives in `application/guidance.py`, the write itself in domain —
  but the route's direct domain import is the one place the "handlers are
  three lines" rule has an exception.
- **`db/repository.py` (1,863 lines) is imported by 29 modules.** The store
  is the true coupling centre; every feature module talks to it directly.
  That is the intended shape (the store is the shared spine) but it means the
  repository is the one file where a schema change touches everything.

### 3.4 One-way or missing data flows

- **Web → service is read-then-write, never server → web push.** The event
  stream is the only server-initiated channel (`/events/stream`, SSE); the
  workbench's panels read on a cycle (`usePanelRead.ts`) rather than
  subscribing. There is no flow of service-side state *into* the web app
  other than responses and SSE frames.
- **The web app holds no persisted state of its own** (`useWorkbench.ts`
  docstring): the gate's verdict over the last report is the one exception,
  held beside the answer that produced it because it is not persisted. A
  reload recovers the database's state, not a copy.
- **The token never flows back out of the web client.** `GET /session`
  carries it; `client.ts` keeps it in a module-level holder and hands out
  only the token *file path* (client.ts module docstring). Nothing else in
  the web tree sees it.
- **No CLI surface for the event page** (see §3.1) — the CLI's `serve`
  mounts the same web app, so the desktop product's event history is the
  browser's SSE only.

---

## 4. Tests against code

**Scale.** 276 `test_*.py` files (~222 kloc), 22 support modules,
`tests/evaluation/` harness; 33 vitest files under `web/src/`; 16 Node
witnesses under `shell/test/`. CI: `python.yml` runs `lint` + a 6-shard
× 2-OS matrix (`python-quality`) + `evaluation`; `web.yml` runs
`web-quality` (typecheck, lint, format, vitest, build); `shell.yml` runs the
Node witnesses on both OSes.

**Mapping method and its limit.** The AST pass counts a test file for a
module only when it imports the module *by name*. A feature reached purely
through the CLI, the HTTP API, or the UI is not counted — for those, the
check is "does any test file exercise the surface that reaches it". Both
directions were checked by hand for the packages below.

| Area | Direct test imports | Surface-level coverage | Verdict |
|---|---|---|---|
| `application/` | 5 files import `labcairn.application` wholesale (`test_application_layer.py` alone imports dozens of operations) | Every route has a `test_api.py` counterpart; 276 files is dense | **Strong** — the seam is the most-watched layer |
| `cli/` | 17 files | `test_cli*.py` drive the installed console script | Strong |
| `api/` | 6 files (`test_api.py` is the big one) | Route-by-route, including the refusal-words and drift witnesses | Strong |
| `db/` | 4 files by name; but `store_support.py` + fixture families cover migrations and stores | Migration witnesses exist | Adequate |
| `papers/`, `reports/`, `skills/`, `sources/`, `providers/` | 0 files import the *package name* — but 127 test files import their modules transitively (`labcairn.papers.*`, `labcairn.reports.*`, …) | e.g. `test_paper_version_graph.py`, `test_analysis_report_*.py` (6 files), `test_skill_*.py` (5) | **Adequate, misleadingly named** — the earlier "0 test files" reading is an artefact of import-by-package-name |
| `core/` | 0 direct | `test_fake_provider_*.py` (5) cover `core/providers/`; `core/ids.py`/`schema.py` reached via everything | Thin but covered through the fake provider |
| `web/src/views/` | — | **10 of 37 views have no test file of their own**: ApprovalView, ArtefactsView, ArtifactPreview, EvidenceView, Panel, PlanView, ProjectsView, RevisionsView, SourcesView, StepsView. Several are covered indirectly (`workbench.test.tsx` composes them; `panelRefusal.test.tsx` watches the shared Panel frame) | **The real web gap** — the shared frame is watched, the panels that draw through it are not individually |
| `shell/src/` | — | 16 Node witnesses incl. drain, live-guard, window-security, dependency-surface | Strong for a thin shell |

**Product code with no test that names it:** `application/papers.py`'s
operations are called by nobody (see §3.1) — nothing to test from outside,
and the tests that do touch the paper graph (`test_paper_version_graph.py`)
exercise the *domain* `papers/` package, not the application wrapper. That
is the clearest "code with no coverage because no caller" case in the tree.

**Test files that correspond to no code:** none found — every `test_*.py`
maps to a product module through its imports or its surface (the
evaluation harness's `junit.py`, `arms.py` etc. are harness machinery, not
product tests, and are classified as such in `REPOSITORY-MAP.md` §3).

---

## 5. What a newcomer should do first

1. Read `src/labcairn/application/__init__.py` — the operations table and the
   one-refusal-shape rule are the contract every surface implements.
2. Read `docs/ARCHITECTURE.md` (stack choices) and
   `docs/REPOSITORY-MAP.md` (what each directory holds).
3. Trace one request end to end: `web/src/api/client.ts` →
   `api/routes.py` (pick `/task` or `/roles/run`) → the application
   operation → `db/repository.py`.
4. Read `docs/THREAT-MODEL.md` before touching `security/` or `api/` — the
   three guards' order is load-bearing.

**Open questions this audit could not settle without running anything:**
whether `application/papers.py` is dead code or a pre-surface library
(§3.1); whether `read_events` is meant to be exposed (§3.1); whether
`consent.decide` predates `evaluate` (§3.1). Each is marked **needs
verification** above.
