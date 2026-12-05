# The UI as it stands: an inventory and a gap table

**Written:** 2026-12-05.
**For:** the UI design model that takes over the visual work, and the owner.
**Scope:** `web/src/` read-only. No file under `web/src/` was modified; no server was started.
**Measured at:** worktree `claude/sweet-carson-6491d7` (clean, at `e702efda`).
**Relationship to the design system record:** `docs/acceptance/web-design-system-2026-12-02.md` measured the *token and layer* health of the stylesheets. This report measures the *product surface*: what a person actually sees, against `docs/plans/PHASE_4-execution-plan.md` §6. The two records answer different questions and neither replaces the other.

---

## 1. What the product currently is, in one paragraph

The web app is **one long page of stacked panels**. `App.tsx` renders
`Workbench`; `Workbench.tsx:173-232` renders a header, a stage bar, one
actions row, and then **twenty views, one after another, in document
order**, inside a container with `max-width: 62rem` (`web/src/styles/views/workbench.css:8-12`).
There is no router, no navigation, no tabs, and no way to hide a panel a
reader is not interested in: every reader scrolls past every panel, and
the page's length is the sum of all of them. The only three-column
surface in the product is the review desk
(`web/src/views/ReviewDeskView.tsx`, grid at
`web/src/styles/views/review-desk.css:21-26`). The Electron shell opens
a fixed 1200×800 window (`shell/src/window.mjs:17-20`) around that page.

---

## 2. View inventory

`web/src/views/` holds 22 non-test `.tsx` view files (plus 15 test files and
the `.ts` clients/fixtures behind them). Each
row below says what the view is, whether `Workbench.tsx` mounts it, and
where its data comes from. "Service" means a real HTTP read against the
local API; "fixture" means sample data that stands in when the service
does not answer — the UI labels the fixture when it draws it.

| File | What it is | Mounted in Workbench | Data source |
| --- | --- | --- | --- |
| `Panel.tsx` | The frame every view draws in: title, pending text, error text, record list | (component) | — |
| `ProjectsView.tsx` | The workspace's tasks, and the switch that binds the service to one | yes (`:209`) | service (`GET /health`, `GET /tasks`) |
| `EventsView.tsx` | The task's event stream over SSE, with connection status | yes (`:215`) | service (event stream) |
| `ReviewDeskView.tsx` | The three-column review surface: opinions / manuscript / verdict | yes (`:216`) | service (`/review/*`), **fixture fallback** (`reviewFixture.ts`) |
| `DeliveryCenterView.tsx` | Preview-before-apply, the apply, and the four deliverables with downloads | yes (`:217`) | service (`/review/*`), **fixture fallback** (`deliveryFixture.ts`) |
| `PlanView.tsx` | The declared workflow and its step statuses | yes (`:218`) | service (`GET /plan`) |
| `StepsView.tsx` | The runtime stages that actually ran | yes (`:219`) | service (`GET /steps`) |
| `ApprovalView.tsx` | Pending approvals and the grant button | yes (`:220`) | service (`GET /task`), writes via `Workbench.onGrant` |
| `FigureView.tsx` | The figure's two-step consent and run | yes (`:221`) | service (approval + run) |
| `SourcesView.tsx` | The material a task is bound to, with anchors | yes (`:222`) | service (`GET /sources`) |
| `EvidenceView.tsx` | Evidence-stage progress plus the gate's verdict | yes (`:223`) | service (`/plan`, `/steps`) + held render answer |
| `ArtefactsView.tsx` | Every artefact with receipt, and its preview | yes (`:224`) | service (`GET /artefacts`) |
| `VersionSelect.tsx` | Which revision of a report this page shows | yes (`:225`) | service (`GET /artefacts` + content route) |
| `RevisionsView.tsx` | Artefacts grouped by path, one row per revision | yes (`:226`) | service (`GET /artefacts`) |
| `ReviewView.tsx` | The binding's per-item dossier manifest | yes (`:227`) | service (artefact content route) |
| `TrajectoryView.tsx` | The advisor's comments, edits, and accepted-edge version graph | yes (`:228`) | service (own reads via `usePanelRead`) |
| `MultiSourceSearchView.tsx` | One question asked of the trajectory, deck and meeting indexes | yes (`:229`) | service (three reads) |
| `GuidanceView.tsx` | Guidance rules with counterexamples, and the settle door | yes (`:230`) | service (own reads + writes) |
| `IssuesView.tsx` | The pilot's issue records and their state walk | yes (`:231`) | service (own reads + writes) |
| `ProposalsView.tsx` | Model proposals beside the person's records, and the settle | yes (`:232`) | service (own reads + writes) |
| `StageFeedbackBar.tsx` | The six phases as a bar, from the plan's own stages | yes (`:196`) | service (`/plan`, `/task`) |
| `ArtifactPreview.tsx` | An artefact's bytes as an `<img>` or a sandboxed iframe | (component, used by ArtefactsView/VersionSelect) | service content route |
| `reviewClient.ts` | The desk's reads/writes against `/review` | (module) | service, fixture fallback |
| `reviewFixture.ts` | The desk's sample opinions and manuscript | (module) | **fixture** (`fixtures/review-sample.json`, `manuscript-sample.json`) |
| `deliveryFixture.ts` | The centre's sample preview and deliverables export | (module) | **fixture** (inline wire shapes) |
| `rounds.ts` | Which round the workbench works on, read from the service | (module) | service (`GET /review/rounds`), fixture fallback |
| `stageFeedback.ts` | The phase mapping the bar reads | (module) | derived from service answers |
| `deliveryCenterClient.ts` | The centre's preview/apply/cancel/download calls | (module) | service |
| `suggestionExcerpt.ts` / `suggestion-scrub-shared.json` | The excerpt a suggestion run sends out | (module) | — |

`web/src/app/` adds: `Workbench.tsx` (the page), `useWorkbench.ts` (the
eight batched reads), `useEventStream.ts`, `usePanelRead.ts` (the
mentor panels' own reads), `versions.ts`, `motionState.ts`,
`MotionPreference.tsx` (the reduce-motion toggle), and the design-system
witness tests.

**Two views are unmounted or test-only.** No view file is dead code in
the tree — every non-test view is mounted — but nothing is *reachable by
navigation*: the set of visible panels is fixed at twenty, in source
order, for every task and every reader.

---

## 3. Gap table against Phase 4 §6

Legend: **implemented** — the requirement is met by shipped code;
**partial** — the substance exists but not in the shape §6 asks for;
**not implemented** — no shipped surface does it.

### §6.1 page structure

| Requirement | Verdict | Evidence |
| --- | --- | --- |
| First screen: recent task summary (name, current phase, pending-approval count, recent activity, errors) | **partial** | The header (`Workbench.tsx:175-194`) shows the bound task's title and objective; `ProjectsView` lists every task with a *Select* button, but no screen leads with "recent tasks + pending summary". Pending-approval count is drawn only inside the Approval panel; recent activity only inside Events; errors as banner paragraphs. There is no first screen that gathers them. |
| Enter a task → three-column layout | **partial** | Three columns exist **only** for the review desk (`review-desk.css:21-26`, `ReviewDeskView.tsx:856-922`). Every other view is a single-column panel in the stacked page. |
| Left column: manuscript structure, version select, opinion nav | **partial** | Opinion nav and manuscript are in the desk; **version select is a separate stacked panel** (`VersionSelect.tsx`), not in the left column. Manuscript *structure* (headings/sections) is not drawn — the manuscript is a flat paragraph list (`ReviewDeskView.tsx:862-878`). |
| Middle column: manuscript with the current opinion's paragraph highlighted | **implemented** | `ParagraphRow` marks the active paragraph (`ReviewDeskView.tsx:358-378`); one opinion highlighted at a time via `opinionAnchoredAt` (`reviewContract.ts:142-152`). |
| Right column: suggestion, evidence location, quick approval | **implemented** | The verdict column (`ReviewDeskView.tsx:884-935`) carries the advisor's comment, the paired rewrite, the evidence refs, the ground note, and the four verdict buttons. "Quick" approval is the only affordance — there is no fuller explanation below the buttons (§6.2 asks for one). |
| Scrolling the manuscript switches the current opinion | **implemented** | `onScroll` (`ReviewDeskView.tsx:632-660`) reads the paragraphs' boxes and names the anchored opinion; witnessed by tests. |
| Clicking an opinion scrolls the manuscript to it | **implemented** | `scrollToOpinion` (`ReviewDeskView.tsx:608-621`), with a programmatic-scroll guard so the reader's own scroll is not misread. |
| Only the current opinion is emphasised | **implemented** | The active paragraph and the active opinion row are the only marked ones; other opinions render without highlight. |

### §6.2 review interaction

| Requirement | Verdict | Evidence |
| --- | --- | --- |
| Advisor's original words and its location | **implemented** | `ReviewDeskView.tsx:888-893` draws `comment_text` with the author; `GroundNote` (`:455-471`) states the anchor paragraph or the unplaced reason. |
| Original passage beside the proposed rewrite | **implemented** | `SuggestionPair` (`:381-411`) draws the two sides of `.review-desk__pair` in parallel, never merged. |
| Suggestion's grounds and evidence entry | **implemented** | `EvidenceNote` (`:424-453`) draws `evidence_refs`; `GroundNote` draws the anchor. |
| Four handling ways: accept / partly accept / reject / needs evidence | **implemented** | `REVIEW_VERDICTS` (`reviewContract.ts:126-131`) and the four buttons (`ReviewDeskView.tsx:916-928`); "needs evidence" is the `pending` verdict plus the `needsEvidence` checkbox (`:920`). |
| Current processing state and next step | **partial** | The badge (`OpinionBadge`, `:335-361`) shows the recorded verdict or "open"/"unplaced"; no view states the *next step* for the round as a whole. |
| Right panel quick actions; full explanation below the opinion | **partial** | The right column is all quick actions. The full-explanation-below shape is not drawn — the opinion row carries only a summary line (`opinionSummary`). |
| Impact scope and output preview **before** applying | **implemented** | `DeliveryCenterView.tsx` measures the round (change count, paragraphs, digests) and holds the apply button down until the preview lands; the plan's §3.2 order is quoted in its header. |

### §6.3 dynamic feedback

| Requirement | Verdict | Evidence |
| --- | --- | --- |
| Phase changes import → locate → suggest → review → apply → deliver | **implemented** | `stageFeedback.ts:14-21` names the six phases; `StageFeedbackBar` draws them from the plan's own stages, with `aria-live` text and `data-stage` attributes (`StageFeedbackBar.tsx:21-27, 91`). |
| Apply-time feedback: additions, deletions, replacements, output version | **partial** | The delivery centre's apply outcome names the published version and carried count (`DeliveryCenterView.tsx:70-77`); per-change add/delete/replace rendering is not drawn — the preview summarises counts, not a change list. |
| Motion bound to state, never decorative | **implemented** (by witness) | `motionState.ts` + `MotionPreference` gate the motion; the reduced-motion pair is in `base.css:105`; the design-system test witnesses the classes. |
| Every important state said in text and structure, not colour alone | **implemented** | Phase names in text (`aria-live`), `data-stage` attributes; verdicts drawn as words plus badges, not colour alone. |
| A configurable reduce-motion entry | **implemented** | `MotionPreference.tsx` renders the toggle in the header (`Workbench.tsx:193`). |

### §6.4 UI acceptance

| Requirement | Verdict | Evidence |
| --- | --- | --- |
| Enter a revision task from the recent-task summary | **partial** | `ProjectsView` offers *Select* per task, but there is no recent-task summary surface to enter *from* — see §6.1 row 1. |
| Click opinion → locate paragraph; scroll → switch opinion | **implemented** | See §6.1 rows 6-7. |
| Current opinion shows original, rewrite, grounds and approval together | **implemented** | The verdict column carries all four (`ReviewDeskView.tsx:884-935`). |
| Phase feedback on import, analysis, model call, approval, apply, export | **partial** | The bar covers the six phases; **import has no UI at all** — no file is ever uploaded from the web surface (the CLI does the import); model-call feedback exists only as the suggestion run's failure panel. |
| Failure shows the reason, with retry or substitute-model switch | **implemented** | `ReviewDeskView.tsx:282-296` draws the failure with reason code and offers **Retry** and **Switch to substitute**; the substitute is the default mode (`:194-197`). |
| Preview before apply; version change visible after | **implemented** | Preview gate (`DeliveryCenterView.tsx:5-14`); the apply outcome names the published version; `RevisionsView` shows the new revision row. |
| Four deliverables in one delivery centre, with status, version binding, export | **implemented** | The centre draws the four kinds with digests, the binding's input/output versions and edge (`deliveryFixture.ts:27-44` names them; the live path reads the same wire), per-file download, and six quality checks (`DeliveryCenterView.tsx:153-200`). |

**The §6 substance is largely there.** What §6 does not describe, and what
the owner's "too simple" verdict is about, is the *shape the substance is
delivered in*: one scrolling page of twenty text panels, one column
wide, in a fixed window.

---

## 4. Visual asset inventory

**Colour.** Nine semantic tokens (`tokens.css:24-36`) — fg, bg, muted,
rule, panel, warn, ok, danger, info — plus dark scheme via
`prefers-color-scheme` (`tokens.css:138`). No palette beyond these: no
brand colour, no accent system, no per-surface hues. Every colour in
markup is a `var()` (witnessed by the design-system test).

**Type.** Six steps (0.72→1.7rem), three line-heights, three weights,
three trackings (`tokens.css:43-60`). One family: the system sans stack
(`base.css:17-23`) and one mono for hashes (`tokens.css:135`). No
display face, no licensed font (the font-licence audit is a separate
record), no type scale for the *page* — headings step through the same
six tokens as body text.

**Space.** Ten steps on a 2px grid (`tokens.css:81-90`), one measure
(`--labcairn-measure: 62rem`, `:124`), one narrow measure. No vertical
rhythm token beyond line-height; no grid system; no surface-level
spacing contract.

**Radius / border / shadow.** Three radii, one border, one focus ring
(`tokens.css:92-108`). No elevation system: panels are flat hairline
boxes. Nothing in the product casts a shadow except the focus ring.

**Icons.** **None.** No icon system exists: no icon font, no sprite, no
inline icon components. The only image element in the product is
`ArtifactPreview`'s `<img>` (`ArtifactPreview.tsx:79`) for real
artefacts. Every affordance is a text button — "Select", "Retry",
"Switch to substitute", "Render the report" — which is why the surface
reads as a form rather than an application.

**States.** Three states are centralised in `Panel.tsx:25-45`:
pending ("Reading…"), error ("The service did not answer this: …"), and
data. A fourth, "empty", is drawn per view as prose ("Nothing has been
produced yet." — `ArtefactsView.tsx:40`). There is **no skeleton, no
spinner, no progress bar** anywhere: loading is one line of text.
Errors are `role="status"` or `role="alert"` paragraphs; banners at
page level (`Workbench.tsx:183-192`). The state vocabulary is consistent
because it is one component — but it is *text-only*, and it is the
same grey box everywhere.

**Responsive.** Three `@media` rules in the whole product: the desk's
column collapse at 60rem (`review-desk.css:28-32`), dark scheme, and
reduced motion. **There is no responsive design**: the workbench is one
62rem column; below 60rem nothing else changes; the Electron window is
fixed at 1200×800, so the media query is currently unreachable in the
shipped shell.

**Motion.** CSS transitions on `.button` only (`components.css:31-33`),
the stage bar's segment motion, and `motionState`'s gated set. Reduced
motion is honoured and user-togglable.

---

## 5. Where it looks like a demo

1. **The page is a stack, not an app.** Twenty panels in document order
   (`Workbench.tsx:209-232`) with no navigation, no tabs, no collapse,
   no per-task workspace. A reader reaches the review desk by scrolling
   past Projects, Events, the stage bar and the actions row. This is the
   single largest "unfinished" signal on the screen, and it is a
   *structure* problem, not a visual one.
2. **Fixture data is one bad run away from the screen.** The desk draws
   `fixtures/review-sample.json` — a synthetic Little Ice Age sediment
   paper — whenever `/review` refuses or is absent, and the centre draws
   `deliveryFixture.ts` the same way (`reviewFixture.ts:5-11`,
   `DeliveryCenterView.tsx:23-27`). The UI *labels* the fallback
   (`DataSourceNote`, `ReviewDeskView.tsx:497-530`) — that part is
   honest and witnessed — but on a machine where the review routes are
   not yet served, **the entire product is the sample paper**, and the
   owner's machine is such a machine until P4-CAP lands.
3. **No import surface.** Nothing in `web/src` uploads a paper or an
   advisor's annotations; the import phase of the stage bar describes a
   step the UI cannot start. §6.4's "import … phase feedback" is
   therefore only the bar's segment, not an action.
4. **Text buttons only.** With no icons and no visual affordance system,
   every panel reads as a terminal listing: `record__flag` badges,
   `record__detail` lines, paragraph numbers. There is no affordance
   grammar distinguishing a navigation from a record from a control.
5. **The first screen is the weakest.** The header is a title, an
   objective sentence, and two possible error banners; then the stage
   bar; then a lone "Render the report" button (`Workbench.tsx:198-207`).
   Nothing on it says what the task *is*, what is *waiting*, or what to
   *do next* — the three things §6.1 asks the first screen to gather.
6. **Flat, monochrome, undifferentiated.** One panel style, one button
   style, one measure, nine colours — the same box repeats twenty times.
   The design system made the *scales* honest; it did not give the
   product a *look*, because its own record says so: "This is a system,
   not a redesign: the product looks the same"
   (`docs/acceptance/web-design-system-2026-12-02.md:14-16`).
7. **Fixed window, no responsive story.** 1200×800 (`shell/src/window.mjs:17-20`)
   around a 62rem column: the desktop is not even full-width of its own
   shell.

---

## 6. Inputs for the UI design model

### 6.1 Structure problems (decided before any visual work)

- **Navigation model.** Twenty panels on one page is not a decision
  anyone made; it is the absence of one. Choose: tabs, a left rail, a
  per-task workspace, or progressive disclosure. This changes
  `Workbench.tsx` and every view's frame — it is not CSS.
- **The first screen.** §6.1's summary (recent task, phase, pending
  count, recent activity, errors) has to be *gathered* from data the
  app already reads (`health`, `tasks`, `state.approvals`, the event
  stream) — no new backend is needed, only a surface.
- **Import in the UI.** §6's import phase is CLI-only today. Either the
  web gains an upload surface (a backend question) or the plan's §6 is
  amended. The design model should not design around a gap it cannot
  see.
- **Manuscript structure.** The middle column is a flat paragraph list.
  Section navigation (if the contract can carry it) is a structure
  change in `ReviewDeskView`, not a skin.
- **Version select belongs in the desk's left column** per §6.1; today
  it is a stacked panel.

### 6.2 Visual problems (the design model's own)

- **No icon system.** Every affordance is a word. An icon grammar
  (navigation / record / control / state) is the cheapest large win.
- **One look, twenty times.** Panel, button, badge, record, banner:
  five component contracts, one visual weight. Differentiation by
  surface (the desk is the *work* surface; the panels around it are
  *reference* surfaces) is available without new data.
- **No elevation, no accent, no colour system beyond nine semantic
  tokens.** The token layer is a sound base to design on; it is not a
  palette.
- **Loading and empty states are one line of grey text.** Skeletons,
  progress, and a real empty-state grammar (there *is* nothing vs. the
  service did not answer) are visual work over existing state
  vocabulary.
- **Typography.** Six steps, one family. A display face or a real
  heading scale is a design decision the token layer explicitly deferred.
- **Responsive.** Nothing exists below 60rem. If the shell stays fixed,
  the media query is dead code; if the shell resizes, there is no
  layout to resize to.

### 6.3 Data problems (must land before the visual work can show truth)

- **The `/review` routes are the product's heart and are not yet served
  on the owner's machine.** Until they are, the desk and the delivery
  centre draw the sample paper, and any visual design QA'd against the
  current screen is QA'd against a fixture. Sequence: backend routes
  (P4-CAP) → visual design against live data.
- **The fixture labels are load-bearing.** Whatever replaces them must
  keep saying which round it draws (`rounds.ts:17-23`,
  `DataSourceNote`). A design that turns the fallback note into a
  dismissible badge loses the honesty witness.
- **Per-change apply feedback** (§6.3 row 2) needs the preview wire to
  carry add/delete/replace per change; today it carries counts
  (`DeliveryCenterView.tsx:80-93`). A change-list UI cannot be designed
  against a count.

### 6.4 What is already good, and should not be redesigned away

- The three-column desk's *behaviour*: scroll-sync, click-to-locate,
  one-opinion emphasis, paired texts, four verdicts, preview-before-
  apply, retry-and-substitute on failure. All witnessed by tests; all
  §6-conformant. The design model inherits this behaviour and dresses it.
- The state honesty pattern: pending/error/empty drawn by one component,
  refusals drawn as the service's own words, fixture fallbacks labelled.
- The accessibility floor: `aria-live` phases, `aria-current` rows,
  `role="alert"` refusals, keyboard-reachable everything, reduced motion
  honoured and user-togglable. This floor is witnessed; a redesign must
  keep it, not re-derive it.
- The token layer: 52 tokens, zero unstyled classes, no raw colours.
  It is the soundest part of the current screen and the base to build on.

---

## 7. One summary sentence

The product has the §6 interaction *behaviour* in place and witnessed;
what it lacks is the *shape* — a navigable workspace instead of a stack,
an import surface instead of a CLI dependency, an affordance and state
grammar instead of text buttons — and the visual layer has a sound token
system to stand on but no look, no icons, no elevation, and no
responsive story; and until the `/review` routes are served, every
visual decision made against the current screen is made against the
sample paper.
