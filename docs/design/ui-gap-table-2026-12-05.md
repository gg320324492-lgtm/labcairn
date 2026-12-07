# The desktop interface against the product as it stands — a gap table

**Written:** 2026-12-05. **Rewritten:** 2026-12-05, second version.
**Revised:** 2026-12-06, for the suggestion loop's two sources (ui-spec
§7.10, §7.11).
**Revised:** 2026-12-06, for the round's declared plan (ui-spec §7.2, closed by
`062468a8`).
**Revised:** 2026-12-07, for the closures the tree has since made: §7 now carries
the eleven rows ui-spec §7 numbers, and every verdict is brought to what the
tree says — 7.1, 7.3, 7.4, 7.5, 7.6 and 7.11 closed, 7.7 measured, 7.9
decided.
**For:** the session that implements the desktop UI, the shell session, and
the owner.
**Scope:** what the design in
[`ui-spec-2026-12-05.md`](ui-spec-2026-12-05.md) reuses, what it rebuilds, and
what it builds new — file by file, against the tree as it stands.
**Measured at:** worktree `labcairn-ui-corrections`, at `7afcafeb`.
**Companion documents:**
[`docs/audit/ui-inventory-2026-12-05.md`](../audit/ui-inventory-2026-12-05.md)
is the audit this table answers;
[`docs/audit/electron-readiness-2026-12-05.md`](../audit/electron-readiness-2026-12-05.md)
is the shell's side.

---

## 1. How to read the verdicts

| Verdict | Means |
|---|---|
| **Reuse** | The component's behaviour and contract are kept; it is mounted somewhere else, or drawn with the design's tokens. No logic is rewritten. |
| **Rebuild** | The behaviour is kept and the shape is replaced. The component's reads and writes are the same; its markup and its stylesheet are new. |
| **New** | Nothing in the tree does this. |
| **Not placed** | The component stays in the tree and is not part of the first release's navigation. It is not deleted. |

Three columns say what the change costs:

- **Logic** — does application code change?
- **Styles** — does a stylesheet change?
- **Service** — does the service need something it does not have?

---

## 2. The twenty-two views

`web/src/views/` holds 22 non-test `.tsx` files. `Workbench.tsx` mounts 20
of them in source order, one after another; the other two are drawn by views
that are mounted (`ArtifactPreview` by `ArtefactsView` and `VersionSelect`,
`Panel` by nearly all of them). The design places them like this.

| File | Verdict | Where it goes | Logic | Styles | Service |
|---|---|---|---|---|---|
| `Panel.tsx` | **Reuse** | The frame every section draws in. It keeps drawing pending, error and empty states. | — | tokens | — |
| `ProjectsView.tsx` | **Rebuild** | The manuscript list's rows. `GET /health`, `GET /tasks` and the bind stay. | — | new | — |
| `EventsView.tsx` | **Reuse** | 记录 → 事件. Same stream, same connection status. | — | tokens | — |
| `ReviewDeskView.tsx` | **Rebuild** | 处理意见. The three columns, scroll-sync, click-to-locate, the four verdicts and the retry are kept; the columns move into the frame, the evidence block moves under the comment, the decision is pinned, the opinion list loses its second set of verdict buttons, and the suggestion loop is rebuilt around the service's two sources: every suggestion labelled with its author, the external path split into ask and spend. | **yes** — the external path | new | §7.1, §7.8, §7.10, §7.11 |
| `DeliveryCenterView.tsx` | **Rebuild** | 应用并导出. The preview gate, the apply, the cancel and the four downloads are kept; the preview gains a per-change list. | — | new | — |
| `PlanView.tsx` | **Reuse** | 记录 → 计划, as the first half of one tab. | — | tokens | — |
| `StepsView.tsx` | **Reuse** | 记录 → 计划, as the second half. | — | tokens | — |
| `ApprovalView.tsx` | **Reuse** | 记录 → 审批. It is where an external run's asks are answered: the view already grants a pending approval, and the rebuilt desk waits for that answer before it runs (ui-spec §7.11). | — | tokens | — |
| `FigureView.tsx` | **Reuse** | 记录 → 审批, beside the approvals. | — | tokens | — |
| `SourcesView.tsx` | **Reuse** | 记录 → 产物, as the material section. | — | tokens | — |
| `EvidenceView.tsx` | **Reuse** | 记录 → 产物, as the gate's verdict. | — | tokens | — |
| `ArtefactsView.tsx` | **Reuse** | 记录 → 产物. | — | tokens | — |
| `ArtifactPreview.tsx` | **Reuse** | Inside 记录 → 产物, with the views that draw it. | — | tokens | — |
| `VersionSelect.tsx` | **Reuse** | 记录 → 产物. It selects which **revision of a report** the page shows, and says so on its own panel; it is not the manuscript's version picker. | — | tokens | — |
| `RevisionsView.tsx` | **Reuse** | 记录 → 产物, as the revision rows. | — | tokens | — |
| `ReviewView.tsx` | **Reuse** | 记录 → 产物, as the dossier manifest. | — | tokens | — |
| `TrajectoryView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `MultiSourceSearchView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `GuidanceView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `IssuesView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `ProposalsView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `StageFeedbackBar.tsx` | **Rebuild** | The phase rail in the top bar. Which answer each of the six phases is read from is kept; its bar is replaced. | — | new | §7.2 |

**Twenty-two views: 4 rebuilt, 13 reused in place, 5 not placed.** No view is
deleted, and no view's reads or writes are rewritten.

### 2.1 What "rebuilt" means, file by file

**`ReviewDeskView.tsx` — 处理意见.** What is kept, because it is witnessed and
§6-conformant: the scroll-sync rule (`reviewContract.ts`'s `paragraphInView`
and `opinionAnchoredAt`), click-to-locate, one opinion emphasised, the paired
texts, the four verdicts, the retry, the switch to the local stand-in, the
fixture-fallback note. What changes:

| Change | Why |
|---|---|
| The three columns fill the work area and scroll individually | Today they are a grid inside a 62rem page that scrolls as one. |
| The evidence block moves from the right column's own list to under the comment | The plan's §6.4 asks for the original, the rewrite, the grounds and the verdict to be visible together; the wire carries no grounds, so the block shows the citations and the anchor's state (ui-spec §7.8). |
| The decision is pinned to the bottom of the right column | 接受 and 拒绝 must be reachable without scrolling at the smallest window, and must not move between opinions. |
| The opinion list loses its second set of verdict buttons | Two identical sets of four buttons on one screen was the first version's second review finding; the owner asked for an interface that does not look complicated. ui-spec §7.9 records the departure from the plan's wording. |
| A decision can be taken back | The service allows a verdict to be revised: the row is written again under the same id (`record_review_decision`, "A verdict that stands is one row"). The interface offers 撤销 for six seconds and the U key. |
| A re-render keeps the three scroll positions and the focus | A redrawn column starts at the top; without this a reader scrolling the manuscript is thrown back to its first paragraph, and a keyboard user is dropped onto the document. |
| Every suggestion carries its author | The wire's `ReviewSuggestionData.author` is `model:<id>` or `substitute-model`, and a stand-in's text must not be readable as the model's answer (ui-spec §7.10). |
| The external path is split into ask and spend | The shipped desk asks and runs in one gesture, and the service refuses a run whose approvals are not granted (ui-spec §7.11). This is the one place the rebuild changes logic. |

**`DeliveryCenterView.tsx` — 应用并导出.** What is kept: the preview gate,
the apply, the cancel and the four downloads. What changes: the preview gains
a per-change list drawn from `ReviewPreview.edits`; the four deliverables
become rows with their format and output version; the download button answers
in place. **The cancel stays what it is in the shipped centre** — a request to
stop at the round's next checkpoint, not an abort — and the prototype's
"已取消。没有写入任何修改" is what a round that was cancelled before its
checkpoint reports, not what a click before the apply starts does.

**`ProjectsView.tsx` — the manuscript list.** `GET /health`, `GET /tasks` and
the bind stay. The rows become cards with the six-phase bar; the open
manuscript's card is the list's first element rather than a second panel.

**`StageFeedbackBar.tsx` — the phase rail.** `stageFeedback.ts` is kept whole:
the six phases, the answer each is read from (the round's plan, the task's
runtime stages, or the round's opinions), and the rule that a phase whose source
has not answered says so. The bar's markup is replaced by six
buttons in the top bar. The `aria-live` status it carries is kept — the rail
is where a phase change is announced.

---

## 3. What is new

Nothing in the tree does any of these.

**Read again 2026-12-07: most of this table has since been built.** It is
kept as the design's own starting point — what was new *when the design was
written* — because a reader comparing the design with the tree needs to see
what the design asked for before seeing what landed. Measured on the merged
tree, in the order the rows appear:

- **The router and the frame** — built (`web/src/app/router.ts`,
  `web/src/app/Workbench.tsx`).
- **你的文稿** — `web/src/views/ProjectsView.tsx` exists and is drawn by the
  manuscript list (`ManuscriptListView.tsx`); whether it gathers the two
  summary counts is §7.2's subject, not this row's.
- **导入文稿** — built (`web/src/views/ImportView.tsx`, and the shell's
  `shell/src/manuscript-import.mjs` copies the file into the source root).
- **The undo** — built, on the U key (`web/src/views/ReviewDeskView.tsx`)
  and in the interface (`TEXT` carries 撤销).
- **记录 as a sheet, 设置 as a popover** — both drawn by the workbench
  (`web/src/app/RecordSheet.tsx`, `web/src/app/SettingsPopover.tsx`, used by
  `Workbench.tsx`).
- **The Chinese interface** — the row's measurement ("0 of 99 files under
  `web/src` carry a Han character") is no longer true: **112 of 124** files
  under `web/src` carry one.
- **The English second layer** — built (`web/src/app/englishState.ts`,
  `data-english` on the document root).
- **The suggestion loop's source** — built: `TEXT` names 本机占位 and
  外部模型, and the desk draws the source on every suggestion (§7.10, §7.11).

The original rows are left as written; this list is the later reading, not
a replacement.

| New | What it is | Logic | Styles | Service |
|---|---|---|---|---|
| **The router and the frame** | Four screens behind a router; the top bar with the manuscript switcher and the phase rail around them. | new | new | — |
| **你的文稿** | The list, the open manuscript's card and the two summary counts. The audit's §6.1 row 1 is *partial* today: the task title is in the header, the pending count is inside the Approval panel, recent activity inside Events, errors as banner paragraphs, and no screen gathers them. | new | new | — |
| **导入文稿** | The whole import surface. The audit's §6.4 row 4 records that no file is ever handed to the service from the web surface. | new | new | **§7.4** |
| **The undo** | A decision taken back, in the interface and on the U key. The service allows the revision; nothing in the tree offers it. | new | new | — |
| **记录 as a sheet, 设置 as a popover** | Two overlays under the top bar. The tree has a `MotionPreference` component, reused inside 设置. | new | new | — |
| **The Chinese interface** | Every string a reader sees. Measured today: 0 of 99 files under `web/src` carry a Han character. | new | — | — |
| **The English second layer** | Off by default; stacked under the Chinese, never beside it. | new | new | — |
| **The suggestion loop's source** | The label on every suggestion, the panel that says what the stand-in wrote and offers the external model's run, and the expiry of an ask. Nothing in the tree names the source of a suggestion. | new | new | §7.10, §7.11 |

### 3.1 The shell's share

The audit found the shell had one of ten native capabilities. Since then it
has gained the application menu, the About dialog, the system theme,
window-state memory and window construction, each with a witness
([`docs/acceptance/electron-install-drill-2026-12-05.md`](../acceptance/electron-install-drill-2026-12-05.md),
§1). This design asks the shell for nothing further, and asks the page to do
two things with what the shell now publishes:

| In `web/src/` | What it is |
|---|---|
| Read `data-shell-theme` | The preload writes it on the document root. The page should treat it as the system's answer, so a page told the system is dark opens dark. |
| Keep the shell's menu to window commands | The shell's five menus are 文件 · 编辑 · 视图 · 窗口 · 帮助, every leaf an Electron role or the About dialog. The page adds no application commands to them: ui-spec §3.1 removes the page-level menu bar, and that is not a reason to grow the shell's. |

The window's minimum is 960 × 640 (`shell/src/window-state.mjs`), below the
1200 × 800 this design was measured at. The review screen was measured at
960 × 640 as well: the three columns are 236 / 348 / 336px, nothing overflows
horizontally, and the two decision buttons stay inside the window.

---

## 4. Stylesheets

`web/src/index.css` imports 11 stylesheets: three layers and eight views. The
design keeps the three layers and changes the view files as follows.

| File | Verdict | Note |
|---|---|---|
| `styles/tokens.css` | **Extend** | The 52 distinct tokens stay. Added: one accent with its on-accent colour, four status hues with their on-colours, a glass surface, a three-step elevation ladder, the motion scale with its reduced arm, a 15px body step, and the type steps raised to the 13px floor. |
| `styles/base.css` | **Extend** | The window and its frame; the reduced-motion arm gains the application's own choice alongside the system's. |
| `styles/components.css` | **Extend** | New shared components: the status chip, the progress bar, the segmented control, the phase rail, the popover, the sheet. A class here must be used by more than one view, or the design-system witness fails. |
| `styles/views/workbench.css` | **Rebuild** | The 62rem single column becomes the top bar and the work area. |
| `styles/views/review-desk.css` | **Rebuild** | The three columns fill the work area; the evidence block moves; the decision is pinned. |
| `styles/views/delivery.css` | **Rebuild** | The preview's change list; the deliverable rows. |
| `styles/views/stage-bar.css` | **Rebuild** | The bar becomes the phase rail in the top bar. |
| `styles/views/artefacts.css` | **Reuse** | Behind 记录's 产物 tab. |
| `styles/views/version-select.css` | **Reuse** | Behind 记录's 产物 tab. |
| `styles/views/revisions.css` | **Reuse** | Behind 记录's 产物 tab. |
| `styles/views/proposals.css` | **Reuse** | Not placed in the first release; unchanged. |

**What the design does not change:** no inline styles, no raw colours, only
declared tokens. `web/src/app/designSystem.test.ts` watches all three, and
also that every class the markup produces has a rule and every rule is drawn
by something. Two of its rules constrain this design's numbers: a spacing
property may only take a spacing token, zero or a percentage, and a font size
must be a type token. The prototype's 20px gap has no token today (the ten
spacing steps are 2, 4, 6, 8, 12, 16, 24, 32, 40 and 64px), so the
implementing session adds one rather than writes the length.

---

## 5. What the design costs, by layer

| Layer | Files touched | What changes |
|---|---|---|
| `web/src/app/` | `Workbench.tsx` rewritten; a router added | The page stops being a stack of twenty panels and becomes a frame with one screen at a time. It hands the desk the workspace's authorisation record, closing the second half of §7.11 on the owner's decision D-5, and it reads the shell's published theme before the first paint (ui-spec §7.5). |
| `web/src/views/` | 4 rebuilt, 13 moved, 5 untouched | No view's reads or writes are rewritten, except the desk's external-model path, which is split into ask and spend (§7.11). |
| `web/src/styles/` | 3 extended, 4 rebuilt, 4 reused | All within the token layer's rules. |
| `web/src/api/` | none | The clients stay as they are. |
| `shell/src/` | none | The shell has what the design needs; §3.1 lists what the page does with it. |
| `src/labcairn/` | none for steps 1–4 | See §7. |

---

## 6. What must not change

From `ui-inventory` §6.4, restated as things this work must leave alone:

1. The desk's witnessed behaviour — scroll-sync, click-to-locate, one opinion
   emphasised, paired texts, four verdicts, preview-before-apply, retry on
   failure and the switch to the local stand-in. The suggestion loop's two
   sources are the exception: ui-spec §7.10 and §7.11 record what is not
   witnessed there.
2. The fixture-fallback note on the desk and the centre. It is an honesty
   witness; a dismissible badge loses it. The two rebuilt views keep drawing
   `review-desk__fixture-note` and `delivery__fixture-note`.
3. The accessibility floor — `aria-live` phases, `aria-current` rows,
   `role="alert"` refusals, keyboard reach, reduced motion honoured and
   user-togglable.
4. The token layer's three rules.
5. The apply gate.

---

## 7. What the service would have to add

None of these blocks steps 1–4 of ui-spec §11. Each is named in ui-spec §7 with
what the design does in the meantime.

| # | Gap | Blocks | What would close it |
|---|---|---|---|
| 7.1 | ~~`GET /review/manuscript` returns a flat paragraph list, with no headings or sections~~ **Closed 2026-12-06** (`466b826f`): each paragraph now carries `heading_level`, read from the paragraph's own `w:pPr` and never guessed from the text; the desk draws the outline above the opinion list | Nothing: the outline is drawn | — |
| 7.2 | **Closed 2026-12-06** (`062468a8`). The service's plan is the round's four stages — import, suggest, apply, export — each with a writer, and the rail's six phases each read a source that exists | Nothing: the phase rail reads the round's own answers | — |
| 7.3 | ~~Scroll-sync follows a paragraph with no opinion~~ **Closed 2026-12-06:** `opinionParagraphInView` walks forward from the paragraph under the eye to the first one an opinion is anchored to, and answers `null` only when none from there to the end carries one | Nothing: the walk is in the desk | — |
| 7.4 | ~~No route accepts a file, and the source root is read-only to the service~~ **Closed 2026-12-06:** the shell copies chosen files into the source root through `window.labcairnShell.importManuscript()` (`shell/src/manuscript-import.mjs`, `76a8f8f8`). The service still accepts no bytes, and the design does not ask it to. | The import screen — closed | — |
| 7.5 | ~~The shell has a menu, window memory and theme sync; the page does not use them~~ **Closed 2026-12-06** (`e5a4e3ec`): the page reads `data-shell-theme` before the first paint, and nothing in `web/src` adds an application command to the shell's menus — its bridge to the shell carries no menu channel at all | Nothing: the theme is read, the menu is the shell's own window commands | — |
| 7.6 | ~~The multi-source views are not placed~~ **Closed 2026-12-06** (`2027653a`): the multi-source line is a separate workspace entered from the first screen, its five views each with an address under `#/learning` | Nothing: the workspace is its own screen | — |
| 7.7 | The review routes' live answers are not verified here | Nothing measured after 2026-12-06: on a fresh workspace the routes answer — `/review/rounds`, `/review/suggest/runs` and `/review/authorisation` return 200 with empty answers, and reads that name a project refuse with the service's own words (`docs/acceptance/review-routes-live-answers-2026-12-06.md`) | — |
| 7.8 | ~~`ReviewOpinion` carries no grounds for a suggestion~~ **Closed 2026-12-07** (`48180618`): the loop's prompt asks for a `GROUNDS:` line beside the replacement, the parsed reason is stored on the suggestion and drawn under it. An answer that ignores the instruction keeps its replacement with no grounds — the desk draws nothing rather than a reason LabCairn wrote | Nothing: the reason is asked for, stored and drawn | — |
| 7.9 | ~~Two places the design departs from the plan's wording~~ **Decided 2026-12-06:** the owner ruled the plan's §3.1 sentence a requirement, so the list rows carry one quiet inline control per row that records through the right column's `decide`; the left column's structure is the manuscript's headings where the wire carries them | Nothing — the owner decided | — |
| 7.10 | The `substitute` mode is a deterministic stand-in, not a model: it appends the comment to the passage. **Corrected 2026-12-07:** its template is in the interface's language, not English (`b955a9f6`). **Decided 2026-12-07: the stand-in stays as it is** — labelled on every suggestion, and revisited after the first trial (execution plan D-4) | The label every suggestion carries; the owner's decision whether readers may generate with the stand-in at all — **taken: they may, and the label is the control** | — |
| 7.11 | ~~The shipped desk's external-model run cannot succeed: it asks for approvals and runs without waiting for a grant, and the workbench hands the desk no authorisation record~~ **Closed 2026-12-06, on the owner's decision D-5:** the desk grants each approval between the ask and the run, and the workbench hands the desk the record it reads (`web/src/app/Workbench.tsx`) | Nothing: the external path completes | — |

---

## 8. What this table does not claim

- It does not say the desk and the centre work against live data. They read
  `/review/*` with a fixture fallback, and the design was made against the
  sample round.
- It does not say the multi-source line is unimportant. It says the first
  release's navigation does not place it — and since 2026-12-06 it is placed
  as its own workspace (ui-spec §7.6), entered from the first screen.
- It does not say the suggestion loop's external path was exercised against a
  live model. The probes measured the service's refusals; no external model
  was called.
- It does not measure the implementation. It is a plan of what changes, and the
  implementation is what will show whether it was right.

---

## 9. What the first version of this table got wrong

The first version, written earlier the same day, is superseded by this one.
Four of its statements were wrong, and are corrected here:

1. It said "Every one of the 22 non-test view files under `web/src/views/` is
   mounted in `Workbench.tsx`". Twenty are; `ArtifactPreview.tsx` and
   `Panel.tsx` are drawn by other views.
2. It listed 20 rows and then summed them as "2 rebuilt, 15 reused in place,
   5 not placed". The table listed three rebuilds.
3. It placed `VersionSelect.tsx` in the review desk's left column as "the
   version selector". The component selects which revision of a report the
   page shows, and says on its own panel that the service stores no such
   selection.
4. It said the stylesheet for `VersionSelect` and the one for artefacts were
   "moved into the desk's left column". Neither was; both are reused where
   their views are.

The revision of 2026-12-06 added the suggestion loop's two sources; none of
the four statements above changed.
