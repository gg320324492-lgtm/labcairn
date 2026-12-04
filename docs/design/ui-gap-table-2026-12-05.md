# The desktop interface against the product as it stands — a gap table

**Written:** 2026-12-05.
**For:** the session that implements the desktop UI, the shell session, and the owner.
**Scope:** what the design in
[`ui-spec-2026-12-05.md`](ui-spec-2026-12-05.md) reuses, what it rebuilds, and
what it builds new — file by file, against the tree as it stands.
**Measured at:** worktree `claude/infallible-cerf-2d6af7`, at `5329c506`.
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

Every one of the 22 non-test view files under `web/src/views/` is mounted in
`Workbench.tsx` today, in source order, one after another. The design places
them like this.

| File | Verdict | Where it goes | Logic | Styles | Service |
|---|---|---|---|---|---|
| `Panel.tsx` | **Reuse** | The frame every screen's section draws in. It keeps drawing pending, error and empty states. | — | tokens | — |
| `ProjectsView.tsx` | **Rebuild** | 首屏's task list, as cards. `GET /tasks` and the bind stay. | — | new | — |
| `EventsView.tsx` | **Reuse** | 记录 → 事件流. Same SSE stream, same connection status. | — | tokens | — |
| `ReviewDeskView.tsx` | **Rebuild** | 改稿工作台. The three columns, scroll-sync, click-to-locate, the four verdicts, the suggestion loop and its failure panel are all kept; the columns move into the frame, the grounds move under the paragraph, the left column gains structure and version. | — | new | §7.1 |
| `DeliveryCenterView.tsx` | **Rebuild** | 交付中心. The preview gate, the apply, the cancel and the four downloads are kept; the preview gains a per-change list. | — | new | — |
| `PlanView.tsx` | **Reuse** | 记录 → 计划与步骤, as the first half of one tab. | — | tokens | — |
| `StepsView.tsx` | **Reuse** | 记录 → 计划与步骤, as the second half. | — | tokens | — |
| `ApprovalView.tsx` | **Reuse** | 记录 → 审批. | — | tokens | — |
| `FigureView.tsx` | **Reuse** | 记录 → 审批, beside the approvals. | — | tokens | — |
| `SourcesView.tsx` | **Reuse** | 依据, as the material section. | — | tokens | — |
| `EvidenceView.tsx` | **Reuse** | 依据, as the gate's verdict. | — | tokens | — |
| `ArtefactsView.tsx` | **Reuse** | 记录 → 产物与版本. | — | tokens | — |
| `VersionSelect.tsx` | **Reuse** | 改稿工作台's left column, as the version selector. §6.1 of the plan puts it there. | — | tokens | — |
| `RevisionsView.tsx` | **Reuse** | 记录 → 产物与版本, as the revision rows. | — | tokens | — |
| `ReviewView.tsx` | **Reuse** | 记录 → 产物与版本, as the dossier manifest. | — | tokens | — |
| `TrajectoryView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `MultiSourceSearchView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `GuidanceView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `IssuesView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |
| `ProposalsView.tsx` | **Not placed** | Multi-source learning line. | — | — | — |

**Twenty-two views: 2 rebuilt, 15 reused in place, 5 not placed.** No view is
deleted, and no view's reads or writes are rewritten.

### 2.1 The two that are rebuilt, and what "rebuilt" means

**`ReviewDeskView.tsx` — the desk.** What is kept, because it is witnessed and
§6-conformant: the scroll-sync rule (`reviewContract.ts`'s `paragraphInView`
and `opinionAnchoredAt`), click-to-locate, one opinion emphasised, the paired
texts, the four verdicts, the suggestion loop with its retry and its substitute
switch, the fixture-fallback note. What changes:

| Change | Why |
|---|---|
| The three columns fill the work area and scroll individually | Today they are a grid inside a 62rem page that scrolls as one. |
| The grounds move from the right column to under the active paragraph | Measured at 1200 × 800: the right column's body is 627px and its three blocks come to 626px, so a fourth block could not be seen without scrolling. |
| The left column gains the manuscript's structure and the version selector | §6.1 asks for both in the left column. |
| A re-render keeps the three scroll positions | A redrawn column starts at the top; without this a reader scrolling the manuscript is thrown back to its first paragraph. |
| The verdict foot is pinned to the bottom of the right column | The four verdicts must be reachable without scrolling at the smallest window. |

**`DeliveryCenterView.tsx` — the centre.** What is kept: the preview gate that
holds the apply button until the preview has landed, the apply, the cancel, the
four downloads, the six quality checks. What changes: the preview draws one row
per change with its kind — 新增 / 删除 / 替换 — and the difference between the
old text and the new.

---

## 3. What is new

Nothing in the tree does any of these.

| New | What it is | Logic | Styles | Service |
|---|---|---|---|---|
| **The router and the frame** | Seven screens behind a router; the menu bar, the task header, the primary navigation and the status bar around them. | new | new | — |
| **首屏** | 继续处理, 待处理摘要 and 最近任务. The audit's §6.1 row 1 is *partial* today: the task title is in the header, the pending count is inside the Approval panel, recent activity inside Events, errors as banner paragraphs, and no screen gathers them. | new | new | — |
| **导入** | The whole import surface. The audit's §6.4 row 4 records that no file is ever handed to the service from the web surface. | new | new | **§7.4** |
| **The task header with the stage rail** | The six stages, their states as words, and 阶段详情. `StageFeedbackBar`'s mapping is reused; its bar is replaced. | new | new | — |
| **The stage-detail panel** | Each stage, the service stages behind it, and its state. | new | new | — |
| **设置** | Theme, motion, the vocabulary, the English second layer. `MotionPreference` is reused inside it. | new | new | — |
| **The Chinese interface** | Every string a reader sees. Measured today: 0 of 99 files under `web/src` carry a Han character. | new | — | — |
| **The English second layer** | Off by default; stacked under the Chinese, never beside it. | new | new | — |

### 3.1 The shell's share of the frame

Layer 1 of the frame is the shell's, and the shell has none of it today
(`electron-readiness` §2: no `Menu`, no `Tray`, no `nativeTheme`, no window
state memory).

| New, in `shell/` | What it is |
|---|---|
| The application menu | `Menu.setApplicationMenu` with the five menus of ui-spec §3.1 and their accelerators. |
| Window state memory | Size, position and maximised state survive a restart. Today every launch opens the same fixed 1200 × 800 window. |
| Theme sync | `nativeTheme` following the OS, so the page's default is the system's answer. |

---

## 4. Stylesheets

`web/src/index.css` imports 11 stylesheets: three layers and eight views. The
design keeps the three layers and changes the view files as follows.

| File | Verdict | Note |
|---|---|---|
| `styles/tokens.css` | **Extend** | 52 tokens stay. Added: one accent, five status hues, a chrome surface, a three-step elevation ladder, the motion scale with its reduced arm. The two smallest type steps rise to the 13px floor. |
| `styles/base.css` | **Extend** | The window and its frame; the reduced-motion arm gains the application's own choice alongside the system's. |
| `styles/components.css` | **Extend** | New shared components: the status chip, the progress meter, the segmented control, the toast. A class here must be used by more than one view, or the design-system witness fails. |
| `styles/views/workbench.css` | **Rebuild** | The 62rem single column becomes the four-layer frame. |
| `styles/views/review-desk.css` | **Rebuild** | The three columns fill the work area; the grounds move; the verdict foot is pinned. |
| `styles/views/delivery.css` | **Rebuild** | The preview's change list; the deliverable rows. |
| `styles/views/stage-bar.css` | **Rebuild** | The bar becomes the rail in the task header. |
| `styles/views/version-select.css` | **Reuse** | Moved into the desk's left column. |
| `styles/views/artefacts.css`, `proposals.css`, `revisions.css` | **Reuse** | Behind 记录's tabs. |

**What the design does not change:** no inline styles, no raw colours, only
declared tokens. `web/src/app/designSystem.test.ts` watches all three.

---

## 5. What the design costs, by layer

| Layer | Files touched | What changes |
|---|---|---|
| `web/src/app/` | `Workbench.tsx` rewritten; a router added | The page stops being a stack of twenty panels and becomes a frame with one screen at a time. |
| `web/src/views/` | 2 rebuilt, 15 moved, 5 untouched | No view's reads or writes are rewritten. |
| `web/src/styles/` | 3 extended, 4 rebuilt, 3 reused | All within the token layer's rules. |
| `web/src/api/` | none | The clients stay as they are. |
| `shell/src/` | 3 additions | Menu, window state, theme sync. |
| `src/labcairn/` | none for steps 1–4 | See §7. |

---

## 6. What must not change

From `ui-inventory` §6.4, restated as things this work must leave alone:

1. The desk's witnessed behaviour — scroll-sync, click-to-locate, one opinion
   emphasised, paired texts, four verdicts, preview-before-apply,
   retry-and-substitute on failure.
2. The fixture-fallback note on the desk and the centre. It is an honesty
   witness; a dismissible badge loses it.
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
| 7.1 | `GET /review/manuscript` returns a flat paragraph list, with no headings or sections | The left column's structure is a list of paragraphs with opinions rather than a document outline | The route returning a heading level per paragraph, or a separate structure read |
| 7.2 | Three different lists of "the six phases" exist, and 应用 has no service stage behind it | The stage rail's labels are the code's six, not the plan's | The owner naming one list; a service stage for 应用 if it is to be a phase |
| 7.3 | Scroll-sync follows a paragraph with no opinion | A reader scrolling back to the top keeps the last opinion | A rule that walks forward to the next paragraph carrying an opinion — a behaviour change, and it needs its own witness |
| 7.4 | No route accepts a file, and the source root is read-only to the service | The import screen | The shell copying chosen files into the source root through a bridge the page can call, or a service route that accepts the file and writes it through a capability that is not `SOURCE_READ` |

---

## 8. What this table does not claim

- It does not say the desk and the centre work against live data. They read
  `/review/*` with a fixture fallback, and the design was made against the
  sample round.
- It does not say the multi-source line is unimportant. It says the first
  release's navigation does not place it.
- It does not measure the implementation. It is a plan of what changes, and the
  implementation is what will show whether it was right.
