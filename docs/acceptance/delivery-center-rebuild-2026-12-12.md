# The delivery centre, rebuilt — acceptance record, 2026-12-12

> **Amended 2026-12-13 — the screenshot gap closes.** The record below said
> no screenshots of the rebuilt screen were produced. They were taken the
> next evening from the built app; the addendum at the end records what was
> captured, where the files are, and what they do not show.

**Worktree:** `E:\LabCairn\.claude\worktrees\frosty-bell-353601`, branch
`claude/frosty-bell-353601`. **Commit:** `88b42890` on top of `e759f056`.
Not pushed, no pull request, no CI run. Five files changed — `web/src/views/DeliveryCenterView.tsx`,
`web/src/views/DeliveryCenterView.test.tsx`, `web/src/views/rounds.test.tsx`,
`web/src/app/strings.ts`, `web/src/styles/views/delivery.css` — no backend,
no Python under `src/`, no CI file.

## What was rebuilt, per the design

`docs/design/ui-spec-2026-12-05.md` §4.4, drawn on the prototype
(`E:/labcairn-local/design-review-20261209/redesign/index.html`, section
`#/apply`). The old screen drew the pre-redesign layout; the rebuild draws:

- **The data-source strip at the very top, before any count.** A thin band
  with the database icon, whose bold lead is 「实时数据」 or 「样例数据」 and
  whose sentence after it names what was read and which round. The lead is
  its own `<strong>` text node — the design's own spelling, which is why the
  two witness tests in `rounds.test.tsx` now find the note by its `note`
  role and read the sentence whole. A refusal is its own tone and names
  itself in the sentence, so it keeps one voice.
- **The heading:** the eyebrow 「阶段 5–6 · 应用与交付」 above the title
  「应用并导出」, the count sentence under it with `role="status"`, and the
  action beside the sentence in the heading. While the apply runs, the
  progress bar and 取消 take its place.
- **Two columns:** the changes the round would write on the left, the four
  deliverables and the quality checks on the right. The changes' panel and
  the deliverables' panel each carry their own head; the whole page fits the
  744px work area at 1200 × 800.
- **Per-change cards:** the paragraph number, the decision badge (整条接受 /
  部分接受, pill-shaped) and the source badge in the head; the body marks
  additions with a green underline and deletions with a red strike, in the
  design's colours; a paragraph over 180 characters folds to eight lines,
  with 展开整段 / 收起整段 to unfold it.
- **Deliverable cards:** four, in the contract's kind order
  (`DELIVERABLE_KINDS`), each with its icon, name, use, a state badge —
  待生成 before the apply, 已导出 after an export — and the export button,
  which becomes 再次导出 once an export has landed.

## The zero-state decision

**A count of zero is not drawn.** Before the apply the deliverables' panel
says only 将写入 with the four rows at 待生成 and no buttons; after an apply
that produced nothing, the sentence says what was written and what is left,
and no change card is drawn. `TEXT.apply.noChanges` names the empty state,
and the panel draws it rather than a list with nothing in it.

## The commands, with exit statuses

Run in `E:\LabCairn\.claude\worktrees\frosty-bell-353601\web`, 2026-12-12:

| Command | Result |
|---|---|
| `pnpm typecheck` (`tsc -b --force`) | exit 0 |
| `pnpm lint` (`eslint .`) | exit 0 — 0 errors, 12 pre-existing `react-refresh` warnings |
| `pnpm format:check` (`prettier --check .`) | exit 0 |
| `pnpm test` (`vitest run`) | exit 0 — **63 files, 696 tests, all passed** |
| `pnpm build` (`tsc -b && vite build && node scripts/third-party-notices.ts --check dist`) | exit 0 — notices in order |

Baseline before the rebuild: the same suites passed at `e759f056` (verified
by stashing the WIP and re-running `rounds.test.tsx` — 6/6 — and
`designSystem.test.ts` — 11/11 — then restoring by stash SHA and dropping
the entry after a `git diff` confirmed the restore was byte-identical).

## What the rebuild broke, and what the fix was

The rebuild landed five failures, all found by the suites the task said to
run, all fixed in this commit:

1. **`designSystem.test.ts` — three unstyled classes.** The new markup
   produced `.delivery__quality-fact-detail` (a rule the shipped centre had
   and the rebuild dropped), `.apply-screen__panel--deliverables` and
   `.apply-screen__deliverable--pending` (both new). The first is restored
   as it was; the second carries `min-width: 0` for the right column; the
   third quiets the pending row's meta ink, because a row at 待生成 carries
   no button and no version for the reader to act on.
2. **`designSystem.test.ts` — three spacings and two font sizes off the
   scale.** `margin-top: 2px`, `padding: 0.05rem`, `gap: 2px`,
   `font-size: 1.875rem` and `font-size: 1.25rem` were literals. They are
   now `--labcairn-space-2`, `--labcairn-space-1`, `--labcairn-space-2`,
   `--labcairn-text-xl` and `--labcairn-text-title` respectively. The two
   sizes were the prototype's 30px and 20px mapped to the nearest steps the
   token layer declares; the title reads slightly smaller than the
   prototype's 30px, and the panel title is unchanged from the shipped
   centre's 1.25rem.
3. **`rounds.test.tsx` — two witness failures.** The new strip's bold lead
   is its own text node, so `findByText(/样例数据/)` matched the `<strong>`
   and read nothing but the two words. The tests now find the strip by its
   `note` role (`aria-label={TEXT.apply.label}`, unchanged from the design)
   and read `textContent` whole — the IDs were in the sentence the whole
   time; the query was what had drifted.

## What was verified, and what was not

**Verified:** the five gates above; the fixture-comparison screenshots of
the *prototype* (see below); the fixture ids the strip names
(`proj-lc-p4-cap` / `ver-baseline-04` in `deliveryFixture.ts`, matched by
`reviewFixture.ts`'s sample JSON).

**Not verified — the rebuilt screen's own screenshots.** The task asked for
screenshots of the rebuilt centre in both themes, taken outside the
repository. The harness attempts in this session did not produce them: the
browser preview tool could not be driven from this session (the calls
failed on input the tool could not parse), and the dev server that is
running in the background (`pnpm dev --port 5180`, task `b7vdqyfmo`) has
not been screenshotted. The shots at
`E:/labcairn-local/design-review-20261209/redesign/shots/` (`apply-light.png`,
`apply-dark.png`) are the **prototype's** screenshots, not the rebuild's —
they are cited here as the design's own record, not as evidence about this
commit. Whoever takes the rebuild's screenshots should drive a browser to
`http://localhost:5180/#/apply` at 1200 × 800 in both themes and put the
PNGs outside the repository, per `docs/acceptance/web-design-system-2026-12-02.md`
for where such shots live; until then this record's claim is the suite
result and the code, not a picture.

## Where things live

- Screenshots of the prototype: `E:/labcairn-local/design-review-20261209/redesign/shots/`
  and `.../shots-before/` (outside the repository; unchanged by this commit).
- The acceptance record: `docs/acceptance/delivery-center-rebuild-2026-12-12.md` (this file).
- The design: `docs/design/ui-spec-2026-12-05.md` §4.4 and §5.

## Addendum, 2026-12-13 — the rebuilt screen's screenshots

The section "What was verified, and what was not" ends with the rebuilt
screen's screenshots untaken. They were taken the next evening, outside the
repository, from the built app rather than the dev server:

- **What was captured.** Four screenshots: the rebuilt screen and the
  pre-rebuild screen, each in light and dark. The rebuilt side served the
  worktree's built `web/dist` (the rebuild commit); the pre-rebuild side
  served the main checkout's `web/dist` (built before #283). Both services
  read the same scratch workspace, `E:/labcairn-local/tmp/packaged-walk-20261212/ws`,
  signed in as the scratch account, and were driven to `#/apply`; the dark
  captures came first, and the light captures followed after writing
  `data-theme` on the document root.
- **Where they are.** Four JPEGs outside the repository:
  `E:/labcairn-local/tmp/delivery-compare/before-light.jpg` and
  `before-dark.jpg` (454 × 1049), `after-light.jpg` and `after-dark.jpg`
  (800 × 600). A comparison page rendering the four is published on this
  machine's artifact service at
  `http://127.0.0.1:3425/a/qtxpshys3m4emfwrjlqvd6chpy/` (private to this
  computer). The four images were inspected as images when the page was
  composed. This path was removed in the owner-approved 2026-12-31 cleanup.
- **What they show.** The scratch round had already been applied, so both
  builds draw the zero-change state in the left column; the rebuilt screen's
  two-column body, the data-source strip at the top, the deliverable cards
  and the eyebrow are visible against the pre-rebuild single-column screen.
- **What they do not show.** They are pane-sized JPEGs, not the 1200 × 800
  PNGs the section above suggested, and they were not taken through the dev
  server at `localhost:5180`. The two builds were captured at different pane
  widths (454 px and 800 px), so the pair compares structure and wording,
  not pixel geometry; and nothing here is a shot of the packaged app, whose
  own shots are recorded in `packaged-ui-2026-12-12.md`.
- **Status.** Measured, local evidence only: captured on 2026-12-12 evening
  (the files read 21:26) and recorded here on 2026-12-13. The capture itself
  had no push and no CI run; the local services and the dev servers were
  stopped afterwards.
