# Desktop import loop and trust audit — 2026-12-27

**Date:** 2026-12-27
**Type:** read-only audit. No code, test or existing document was changed to
produce it; the only file written is this one. No suite was run, no GUI was
driven, and no real material or credential was read. The two supplied test
materials were read as text only: a synthetic Markdown manuscript (two groups
of ten, non-random, morning/afternoon confounded, means 12.0 vs 10.0, SD 3.0,
two-sided p = 0.08 called significant, "50% higher", causal and universal
claims, no confidence interval, no references) and the 2026-12-26 manual test
report.
**Tree audited:** `478de6fb50742181e94b515147824fb5d0a83c9c` (`main`,
"Fix round 5 desktop client issues (#373)"), on branch
`audit/desktop-import-trust-2026-12-27`.

**Method.** Read the two materials, then read the tree at `478de6fb` with
`grep`/file reads and the recent commit diffs (#366–#373). Every finding
below names the file and line at this commit. Where a finding rests on
absence, the search that established the absence is named.

**Verdict.** The old-build 500 with no reason is fixed on `main` (store
migration before `serve`, plus a reasoned 500 body). The import-to-project
loop, the hosted import-bridge mismatch, the new-project ownership, the
unwired conversation reply, the review-desk default selection and filter
behaviour, and the missing scientific guardrails remain. Review recovery is
partly fixed.

---

## 1. P0 — the desktop import loop

### 1.1 The 500 with no reason — fixed on `main` (historical)

The 2026-12-26 report's exact message, "the service answered 500 and named no
reason", came from `web/src/skills/api.ts:181` before #373: a 500 with no JSON
body became `ApiFailure(500, "the service answered 500 and named no reason")`.
The recorded root cause is the workspace store: a build carrying newer
migrations than the store was stamped at opened the store and every read
failed with an unhandled exception, so FastAPI's default 500 carried no JSON
reason.

On `main`:

- `src/labcairn/cli/commands.py:358-395` (`_upgrade_workspace_store`) brings
  the store to head before `serve` opens it (`:2994`); an unupgradable store
  is refused as `workspace_migration_failed` with the path, both revisions
  and the fault.
- `src/labcairn/api/app.py:209-227` (`_internal_error_response`) and `:515`
  turn any remaining unhandled exception into
  `{"reason": "internal_error", "message": ...}`.
- `shell/src/service-supervisor.mjs` (`refusalFromOutput`) surfaces the
  service's own startup refusal in the shell strip.

Witnesses: `tests/test_api.py:386`, `tests/test_service_launch.py:429` and
`:455`, `shell/test/service-refusal.test.mjs`.

Remaining gap: a 500 produced outside the app middleware (a proxy or a dead
process) still has no reason; there is no diagnostic id, health check or
retry action in the UI.

### 1.2 "Copied 1 file" but no project and no round — not fixed (structural)

The current screen says "copied 1 file" (the Chinese copy at
`web/src/app/strings.ts:174`), not "imported". `web/src/views/ImportView.tsx:174-273` performs only the copy and
marks steps 2 and 3 (parse comments, locate opinions) as the service's, not
as done.
`shell/src/manuscript-import.mjs:292-303` copies the chosen files into the
local workspace's first source root; `shell/src/main.mjs:200-212` supplies
`state.workspace`.

No API route creates a task, project, version, ingestion or feedback row:
`src/labcairn/cli/commands.py:4923-4931` states that project/version/comment
setup is CLI work on purpose and the workbench only reads the round;
`src/labcairn/api/routes.py` has read routes for `/tasks`, `/projects/cards`,
`/review/rounds` and no create route; `create_task` lives only in the CLI
(`src/labcairn/application/tasks.py:92`). `POST /stages`
(`routes.py:916`) is not a pipeline: `service_stage_work`
(`cli/commands.py:3123-3166`) implements only the inventory effect, and the
phase rail only navigates (`web/src/app/router.ts:116-124`).

So the "locate" and "generate" phase buttons open the review screen, which
with no round draws
`RoundReadEmpty` (`web/src/views/ReviewDeskView.tsx:1660`,
`strings.ts:284-287`) — and that copy tells the reader to create a project
version in the import screen, which the import screen cannot do. The home
empty state's promise that importing a commented manuscript will produce the
first project (`strings.ts:703`) is the same unkept promise.

### 1.3 The hosted default and the import bridge — not fixed (new risk in #373)

`shell/shell-env.template.json:2` now defaults `serviceUrl` to
`https://labcairn.mnb-lab.cn`. `shell/src/config.mjs:145-159` resolves hosted
mode; `shell/src/main.mjs:292-301` loads the hosted origin directly and
starts no local child. But `installImportIpc` still copies into the local
`state.workspace` (`main.mjs:200-212`), while the hosted service reads its
own server-side workspace; there is no upload route anywhere in the tree
(no `UploadFile`/multipart route). In the desktop client the copy therefore
lands in a local directory the hosted service never reads. In a plain
browser `window.labcairnShell` is absent and the button is disabled
(`ImportView.tsx:112-114`, `:232-234`, `strings.ts:168`).

### 1.4 Markdown cannot enter the review desk — not fixed

`src/labcairn/application/review.py:637-663` (`_read_review_document`) calls
`src/labcairn/material/ooxml.py:1022` (`read_document`) unconditionally.
Non-DOCX bytes return a `RevisionDocument` with `problems` and empty
`paragraphs`/`blocks` (`ooxml.py:1040-1065`), so `read_review_manuscript`
(`review.py:685`) returns empty blocks and `read_review_opinions` (`:511`)
reads only the DOCX comment chain. A synthetic `.md` version would draw an
empty middle column with no "unsupported / could not extract" notice.

### Why the witnesses did not catch it

`shell/test/manuscript-import.test.mjs` tests local copying, extension,
size, containment and no-overwrite only; `web/src/views/ImportView.test.tsx`
tests the copy summary and refusals only; `web/src/app/HomeRail.test.tsx:159`
and `HomeProjects.test.tsx:639` encode "new project → import screen" as the
correct behaviour. There is no end-to-end witness from choosing a file to a
project card and a review round, no hosted-mode import witness, and no
Markdown review witness.

### Fix direction (P0)

Carry `project_id` and the source `sha256` through choose → copy → create
task/project/version → ingest → extract comments → locate → round; return a
state, error code and diagnostic id at every step; make retries idempotent
and survive a restart. In hosted mode either add an authorised upload route
or disable the local bridge and offer a "continue on desktop / CLI" path. In
local mode expose `task create`, `papers project-add`, `version-add` and
`sources ingest` as authorised API routes, or have the shell invoke the CLI.

---

## 2. P1 — new-project ownership and cross-surface handoff

- **The header still shows the old project title — not fixed.**
  `web/src/app/Workbench.tsx:399-401` sends the "new project" button to
  `onOpenScreen('import')`; the import screen is still inside the revision
  frame, whose `TopBar` takes `openTitle` from the bound task (`:486-489`).
  `src/labcairn/application/titles.py` derives a title only for a task bound
  to a manuscript version (`tasks.py:204-218`); a task with no bound version
  keeps its stored title, so "install drill" remains. No new project is
  created or named before the import screen.
- **No shell, no "continue on desktop" — not fixed.**
  `ImportView.tsx:112-114`, `:232-234` only draw `bridgeAbsent`
  (`strings.ts:168`); there is no deep link, copyable command or desktop
  handoff entry.
- **Destination and ownership are opaque — not fixed.** The bridge returns
  names and codes only; the page names only "the workspace's material
directory"
  (`strings.ts:172-173`) without the actual workspace/root, and in hosted
  mode that local path is not where the project lives.
- Witnesses: `HomeRail.test.tsx:159` and `HomeProjects.test.tsx:639` assert
  the jump to `#/import`; `ImportView.test.tsx` asserts the absent-bridge
  copy.

**Fix direction (P1):** create and show the new project name, workspace,
target path and file list before the import; stop showing the old task title
on the import screen; offer "continue on desktop" when no shell is present;
make the empty-state copy match what the product can do.

---

## 3. P1 — Agent reply and review recovery

- **Agent: no reply and no state — not fixed (structural).**
  `web/src/skills/HomeComposer.tsx:279-365` awaits
  `authorizeConversationReply` (`:312`) then `sendConversationMessage`
  (`:318`). The route (`routes.py:1394-1479`) records the reader's turn
  first, then calls `reply_to_conversation` synchronously in the same HTTP
  request (`conversation_reply.py:196-310`). There is no queue, running /
  completed / failed / cancelled state, elapsed time, cancel or retry.
  `request_model` (`model_request.py:184-260`) lets provider errors
  propagate; the route catches only `ApplicationRefusedError`
  (`routes.py:1478`), so a timeout or transport error becomes a 500 (with
  `internal_error` on `main`, with no reason before #373) after the reader's
  turn is already stored, with no failure record.
  More importantly, production wiring has no conversation transport: the
  local `service_app` branch does not pass `conversation_reply`
  (`cli/commands.py:3060-3085`), and the hosted
  `_conversation_reply_backend` returns `None` (`:3088-3105`). Both
  deployments therefore answer `reply_deferred=true` with
  `reply_refusal=model_suggestion_no_provider` (`routes.py:1440-1448`); only
  the test injects a backend (`tests/test_conversation_reply.py:257-261`).
  The composer adds the reader's turn to local state only after the response
  returns (`HomeComposer.tsx:318-350`), so a reload shows only the stored
  question.
- **First opinion selected by default, manuscript not scrolled — partly
  fixed.** `ReviewDeskView.tsx:1186-1188` defaults `active` to `visible[0]`
  with no mount scroll effect; only `select()` (`:1247-1254`) centres the
  block. #369 added the centring and the `programmaticScroll` guard
  (`:1179`, `:1293-1298`). The witness `ReviewDeskView.test.tsx:352` asserts
  the active row and the mark but not `scrollTop`; `:376` only clicks row 2.
- **Blank content area after the second click / refresh — partly fixed.**
  #367/#368 added `RoundReadFailure`/`RoundReadPending`/`RoundReadEmpty`
  (`RoundReadFailure.tsx`, `ReviewDeskView.tsx:1648-1660`), remembered the
  entered round (`Workbench.tsx:113-156`) and removed the sample fallback.
  What remains: no React error boundary anywhere in `web/src`, and an empty
  `manuscript.blocks` (non-DOCX, see 1.4) draws a blank middle column with
  no explanation.
- **Switching to the open-items filter jumps the current item to 1 — not
  fixed.**
  `showFilter` (`ReviewDeskView.tsx:1628-1634`) always calls `select(first)`;
  `ReviewDeskView.test.tsx:764-782` asserts the row count only.
- **Delivery preview refusal duplicated, no way back — partly fixed.** With
  no decisions, `preview_review_apply` refuses `arguments_invalid`
  (`review.py:1255-1262`); the guard is right and witnessed
  (`tests/test_review_api.py:763`, `:1052`). But `DeliveryCenterView.tsx`
  draws the same refusal twice (`:716-717` sentence and `:830-832` panel),
  and the refused panel has no `onOpenReview`; `backToReview` exists only in
  the measured panel with pending/rejected rows (`:886-889`).
- **Trajectory/issues manual ids and search boundaries — fixed by removal.**
  #371 removed GuidanceView, IssuesView, TrajectoryView, ProposalsView and
  MultiSourceSearchView. The remaining manual id input is the
  interrupted-publication receipt in `RecordsView.tsx:150-205` (P2).

**Fix direction (P1):** make the conversation reply an asynchronous job
(queued/running/succeeded/failed/cancelled, elapsed, error class, cancel,
retry) and wire it in production; record provider timeouts and transport
errors as a failed turn; show state and retry in the composer and keep the
input. For the desk: scroll to the default selection (or default to none);
keep the current item when a filter still shows it; de-duplicate the refusal
and add a back-to-review action; add an error boundary and an empty-manuscript
notice; allow collapsible or resizable columns on narrow screens.

---

## 4. Scientific logic and credibility

### 4.1 No statistical or methodological guardrail — not fixed

A search of `src/labcairn/guidance`, `application`, `roles`, `evidence` and
`papers` for confound, p-value, significance, sample size, causal, confidence
interval, randomisation, extrapolation, threshold, 0.05 and effect size finds
no check for any of them.

What remains after #371 removed the multi-source learning page:

- `src/labcairn/guidance/checks.py:1-64`: a check is a decidable question
  plus a pass criterion stored beside a rule; the module explicitly does not
  run a check or judge a manuscript.
- `src/labcairn/application/guidance.py`: the rule/check/counterexample
  store's read/write layer.
- `src/labcairn/application/issues.py`: the pilot issue tracker (severity,
  type, status), not scientific issues.
- `src/labcairn/application/model_suggestions.py:221-273`: the prompt asks
  only for `GROUNDS:` and `REPLACEMENT:` for one reviewer comment and its
  anchored passage; it does not review statistics.
- `src/labcairn/application/home.py:101-105`: the conversation standing
  instructions are "read and propose, never decide, cite what you read";
  `agent_prompt` (`:740-776`) carries the project id and an optional skill,
  not the manuscript text.
- `src/labcairn/roles/guidance.py` and `roles/critique.py`: the B/C contracts
  carry evidence refs, claim kinds, uncertainty, counter-evidence and
  abstention, but they are about an advisor's comment, their web surfaces
  were removed in #371, and `roles_run.py:1183-1260` asks about one comment.
- `src/labcairn/application/quality_checks.py:162-220`: the six round checks
  are process integrity (opinion coverage, suggestion correspondence, edit
  scope, evidence complete, response table consistency, report binding), not
  scientific validity.
- `src/labcairn/evidence/checks/c1.py`, `c2.py`, `c3.py` and
  `evidence/gate.py`: source existence and hash, verbatim quote, and number
  agreement with the anchored data; not study design.

The synthetic manuscript's confound, n = 10, p = 0.08 called significant,
12 vs 10 called "50% higher", causal and universal claims, and missing
confidence interval and references would not be flagged by any rule. The
`.md` has no DOCX comments, cannot enter the review desk (1.4), and the
conversation agent does not receive its text, so there is no path that can
review it today.

### 4.2 What the trust foundation already holds

- Source anchors: `ReviewOpinion` carries `anchor_status`, `anchor_reason`,
  `anchor_paragraph`, `anchor_start`, `anchor_end`, `anchor_text`,
  `comment_locator` and `location_state` (`review.py:178-212`).
- Original unchanged: `ooxml.py` never writes; `papers/feedback.py:273-315`
  hash-checks the material against the version; apply publishes new versions
  through `papers/binding.py`.
- Undecided items are not applied: `binding.py:947-966`
  (`_approved_suggestions`) takes only accepted/partly_accepted;
  `review.py:1185-1337` counts pending/rejected in the preview.
- External-send gates: `application/model_transmit.py` checks the transmit
  grant before consuming the approval; `conversation_reply.py:151-184`
  derives the approval digest from the exact prompt and reader text;
  `model_suggestions.py` asks one approval per opinion.
- Model trace: `ReviewSuggestionRow` carries author, grounds, evidence_refs
  and proposed_at; `ModelSuggestionRunRow` carries mode, model_id, request
  and token counts, stop reason and per-request outcomes;
  `ConversationMessageRow` carries model_id.

### 4.3 Gaps

A suggestion row has no model_id, parameters, prompt digest or approval id;
`DossierManifest` (`binding.py:355-380`) carries only the suggestion author
and paragraph, and the four exported deliverables do not include the
manifest itself, model parameters or approval ids. Conversation messages
store model_id only, not prompt digest, usage or parameters. Before an
external send the UI asks and grants the approval in one click
(`HomeComposer.tsx:312`; `ReviewDeskView.tsx` `askApprovals`) without a
pre-send view of destination, excerpts and scope.

**Fix direction (P1/P2):** add executable scientific assertion rules
(statistical threshold and test premises, sample size, randomisation,
blinding, confounding, effect-size arithmetic — 12 vs 10 is 20%, not 50% —
causal and extrapolation limits, confidence intervals and uncertainty,
"unknown" when evidence is missing), each linked to its source anchor and
extraction confidence. Land them on the `guidance/checks` question-plus-
criterion shape but with a real executor; give the conversation agent the
manuscript context and an "I do not know" policy; export the audit record
(manifest, model, parameters, prompt digest, approval id).

---

## 5. UI, interaction, motion and the delivery contract

- Three columns and two-way location: present
  (`ReviewDeskView.tsx:1215-1254`, `:1288-1328`). Narrow screens only share
  the three columns through `@media (max-width: 70rem)`
  (`web/src/styles/views/review-desk.css:26-29`); no resizable or collapsible
  columns.
- Motion and reduced motion: present (`web/src/app/motionState.ts`,
  `base.css:142`, `components.css:368`, `MotionPreference`).
- Keyboard and focus: J/K/U, Escape and focus return are present; no explicit
  previous/next buttons.
- Pre-apply diff and scope: present (`DeliveryCenterView` change cards,
  affected paragraphs, pending/rejected counts); no undo-apply button (the
  original is kept and a new version is published).
- Export equals preview: witnessed (`tests/test_review_api.py:940`); export
  audit is partial (4.3).
- Accessibility: `role="status"`, `role="alert"`, `aria-current` and
  `aria-pressed` are present; no error boundary.

---

## 6. Follow-up cards and witness points

- **Card A (P0, shell + backend):** import-loop state machine (choose → copy
  → create task/project/version → ingest → extract comments → locate →
  round), with `project_id` + `sha256` throughout, per-step state/error
  code/diagnostic id, idempotent retry and restart recovery; hosted upload or
  a disabled local bridge with a continue path; authorised local create and
  ingest routes. Witnesses: end-to-end (fake provider) md/docx choose →
  project card → review round; hosted import writes no local workspace;
  repeated click/interruption/restart idempotence; 500 carries reason and
  diagnostic id.
- **Card B (P1, frontend):** new-project ownership: create and show the new
  project name, workspace, target path and file list; no old task title on
  the import screen; "continue on desktop" without a shell; empty-state copy
  matches capability. Witnesses: new project name in the top bar; continue
  entry without a shell; visible target path.
- **Card C (P1, backend + frontend):** asynchronous Agent job
  (queued/running/succeeded/failed/cancelled, elapsed, error class, cancel,
  retry), wired in production `service_app`; provider timeout/transport
  error recorded as a failed turn; composer state, retry and input kept.
  Witnesses: slow provider shows running/elapsed/cancel; timeout becomes a
  retryable failed turn; refresh restores state.
- **Card D (P1, frontend):** review recovery: scroll to the default
  selection (or default to none); filter keeps the current item; refusal
  de-duplicated with a back-to-review action; error boundary and
  empty-manuscript notice; collapsible/resizable narrow-screen columns.
  Witnesses: `scrollTop` points at the first opinion after mount; filter
  keeps the current item; non-DOCX shows an explicit gap; a render error
  shows the boundary.
- **Card E (P1/P2, scientific guardrails):** executable scientific assertion
  rules (thresholds and test premises, sample size/randomisation/blinding/
  confounding, effect-size arithmetic, causal/extrapolation limits,
  confidence intervals/uncertainty, "unknown" without evidence), each linked
  to its source anchor and confidence; manuscript context and an "I do not
  know" policy for the conversation agent; audit in the export. Witnesses:
  the synthetic benchmark must be flagged and linked to its paragraph;
  recall and false-positive records on negative/missing/contradictory
  samples; p > 0.05 is not called proof of no effect.
- **Card F (P2, backend):** Markdown/PDF/PPTX/XLSX review reading (or an
  explicit DOCX-only refusal at project creation); complete the export
  audit; replace the manual receipt input in `RecordsView` with a selectable
  list.
