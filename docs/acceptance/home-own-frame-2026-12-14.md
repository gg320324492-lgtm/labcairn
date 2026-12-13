# The home workbench's own frame

**Written:** 2026-12-14.
**For:** the owner, and the window that reviews the work.
**Card:** give the home screen its own frame — `#/` draws the home without
the revision frame's top bar and six-phase rail, and the screens a project
is entered into keep the revision frame.
**Design:** [`docs/design/home-workbench-2026-12-13.md`](../design/home-workbench-2026-12-13.md)
§5 (the item, now closed) and [`docs/design/ui-spec-2026-12-05.md`](../design/ui-spec-2026-12-05.md)
§3 and §4.5 (the frame as it now is).
**Status:** implemented and measured locally on
`claude/elastic-franklin-9f7898`, and the pull request's checks passed
(26 pass, 0 fail, 1 skip; §3 records the first run and what it caught).

This record states what was changed, what was measured, and what was not
verified. The product's words are quoted where the record is about them;
everything else is in the repository's own language.

---

## 1. What changed

**The front end only.** No Python product code, no route on the service, no
schema, no migration.

| File | What changed |
|---|---|
| `web/src/app/router.ts` | `home` joins `SCREENS` and `SCREEN_HASHES` as `#/`. The empty hash — a first launch, before the page writes one — is the home; a hash the page does not know is still the manuscript list. The learning prefix check keeps its place between the two. |
| `web/src/app/Workbench.tsx` | The home is drawn in its own frame: a `SkillsProvider` + `ModelsProvider` + `main.workbench` holding the work area and the settings popover, and no `TopBar`, no phase rail and no record sheet. The revision frame keeps the screens a project is entered into; its last screen — `#/manuscripts` — draws the same home body under its top bar, which is where the top bar's manuscript switcher leads. The settings open from the sidebar's 设置 row, and the top-bar-only handlers move into a callback so the rail can reach them. |
| `web/src/styles/views/workbench.css` | `.workbench__screen` declares `height: 100%` and `min-height: 0`, so a screen laid out in percentages has a height to be a percentage of. Without it the home's rail ended where its content did and 设置 floated mid-column (the owner's reading of the page walk, 2026-12-14). |
| `web/src/styles/views/home.css` | The rail's column is `17rem` rather than `15rem`, and the home's grid names one row of `minmax(0, 1fr)`; the rail now fills the window's height and its foot sits at the bottom. |
| `web/src/app/router.test.tsx` | A first launch (`''` and `#/`) is the home; an unknown hash is still the manuscript list. The workspace's fallback case no longer counts the empty hash among its unknowns. |
| `web/src/app/homeFrame.test.tsx` | **New.** The witness of the pair: the home draws no top bar and no phase rail and its settings open from the sidebar; the review desk still draws the bar and the rail; entering a card moves the frame, and `#/` brings the home's frame back. One case reads `workbench.css` for the screen wrapper's height, because jsdom computes no layout and the defect it catches (a rail ending at its content) is a layout one. |
| `web/src/app/workbench.test.tsx`, `TopBar.test.tsx`, `reportVerdict.test.tsx`, `views/VersionSelect.test.tsx`, `App.test.tsx` | Their tests start on `#/manuscripts` in `beforeEach`, because they are about the revision frame and the page now opens on the home. One comment that said "a first launch lands on the manuscript list" now says where the tests start. |
| `web/src/app/MultiSourceWorkspace.test.tsx` | The way in is the home's rail; leaving the workspace lands on `#/manuscripts`, which draws the home body under the revision frame; the first-screen case asserts the bar is absent. |
| `docs/design/ui-spec-2026-12-05.md` | §3 states the two frames; §4.5 is new (首页 — the home workbench, in a frame of its own); §0 and §7.6 are aligned. Two moved code anchors (`Workbench.tsx:377` → `:465`, `:461` → `:516`). |
| `docs/design/home-workbench-2026-12-13.md` | §5's first item is closed, with the witnesses it landed with. |
| `docs/THREAT-MODEL.md` | One moved code anchor (`workbench.test.tsx:43` → `:47`). |
| `tests/cjk_run_classes.json`, `tests/test_chinese_totals_pin.py`, `tests/test_no_reference_leakage.py` | Re-pinned from the measurement: the ui-spec gains the labels §4.5 quotes (28 Han characters, all `product-vocabulary`; its total moves from 1134 to 1162). The new witness file carries no Chinese. |

**What was not changed on purpose.** `#/manuscripts` was not removed. The
top bar's manuscript switcher leads there, and it now draws the home body —
which is what it drew before the home existed, under the home's own name.

## 2. What was measured

**The web suite.** `pnpm --dir web test -- --run`: **713 passed in 66
files**. Before this card it was 707 in 65; the six are `homeFrame.test.tsx`
(5) and the new first-launch case in `router.test.tsx` (1).

**Typecheck, lint, format, build.** `pnpm --dir web typecheck` clean;
`pnpm --dir web lint` 0 errors (12 warnings, all the pre-existing
`react-refresh/only-export-components` ones); `pnpm --dir web format:check`
clean after `prettier --write` on the new file; `pnpm --dir web build`
succeeds and prints `THIRD-PARTY-NOTICES is in order`.

**The mutations the witnesses were checked against.** Each was applied to
the tree, the witness file run, and the change reverted:

| Mutation | Red |
|---|---|
| The home's early return disabled, so the home draws under the revision frame | `opens on the home, and draws no top bar and no phase rail`; `moves the frame when a card is entered…` |
| The home's frame drawn for every screen | `keeps the revision frame for the screens a project is entered into`; `moves the frame when a card is entered…` |
| The screen wrapper's `height: 100%` removed | `is told the height of the area, so its foot sits at the foot of the window` |
| The empty hash falling back to the manuscript list | `opens the home on a first launch`; `is read from the hash, and read again when the hash changes`; `opens on the home, and draws no top bar…` |

**The page, as built.** The production bundle was served by the service
(`--static-dir web/dist`) against a copy of the pilot workspace, and a
headless Edge read the drawn page with the account gate's reads answered
from fixtures. At `#/`: `bar: false`, `rail: false`, the heading
你好。今天写哪一篇？ and no 记录 button. At `#/review`: `bar: true`,
`rail: true`, the 记录 button present. **The rail's box, measured the same
way after the owner's reading:** the sidebar is 742 px tall in a 742 px
window and 272 px wide, and the 设置 row's bottom edge is at 726 px — at
the foot, with the rail's padding below it. The screenshots were taken
outside the repository, in a scratch folder that is not part of the tree
and is not cited here: nothing the product does depends on them.

**The Han accounting.** `tests/test_chinese_totals_pin.py` and
`tests/test_no_reference_leakage.py`: 118 passed after the re-pin. The
three registries agree with the measurement; no new run is `unclassified`.

**The code anchors.** `tests/test_status_consistency.py`: 904 passed after
the three moves above.

**The Python suite.** `pytest tests`: **8 failed, 7779 passed, 37
skipped** on this worktree's first run. Three were this card's and are
fixed: the classification registry and the two Han tables had not been
re-pinned for the two files that quote 设置 (`homeFrame.test.tsx`,
`home.css`), and the record named a scratch folder as a path.
`test_external_path_references.py` passed once the sentence stopped citing
it. The other two —
`test_record_citations.py::test_every_revision_the_records_cite_is_one_this_repository_has`
and `test_next_batch_merge_review.py::test_every_anchor_the_records_name_is_one_this_tree_has`
— **fail on `origin/main` on this machine as well**, in a detached worktree
of it: 38 citations name commits this git object store holds but no branch,
remote or tag reaches. They are the machine's, not this card's, and the
re-run of the six guards this card touches passes 1100 tests.

## 3. What was not verified

- ~~CI. No run had answered when this record was written.~~ **Answered:**
  the pull request's checks settled at 26 pass, 0 fail, 1 skip (`evaluation`,
  which the workflow skips on a pull request). The first run failed four
  legs — three shard legs and the classification witness — for one cause:
  this record's closing sections were rewritten after its Han runs and
  total were registered, so the registry held nine runs where the file had
  ten, and the total read 24 against the pinned 22. The registry and the
  total were re-pinned in the commit that made the edit, and the Han guards
  pass 128 locally. That is the same mistake the 2026-12-13 card made: the
  measurement is taken **after** the record's last edit, not before.
- **The packaged shell.** The Electron build was not rebuilt or walked. The
  page it loads is the same bundle the service serves, so the frame is the
  same, but the shell was not opened.
- **A real session's account.** The page walk answered the account gate
  from fixtures; the frame does not depend on the account, and no signed-in
  walk was made.
- **The keyboard and screen-reader path through the home's settings.** The
  witness clicks 设置 and closes the popover; it does not exercise focus
  return, which is `useExit`'s and is covered by its own tests for the
  top-bar case.
- **`#/manuscripts` on its own merits.** It draws the home body under the
  revision frame; whether the revision frame should have a screen of its
  own, rather than reusing the home's, is a design question this card did
  not reopen. The owner's answer was that the multi-source workspace is
  entered from the home's rail; the manuscript list's own content is where
  it was.
