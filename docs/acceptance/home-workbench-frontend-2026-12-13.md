# The home workbench's front end, and the palette it is drawn in

**Written:** 2026-12-13.
**For:** the owner, and the window that reviews the work.
**Card:** the front end of the home workbench, to the direction the owner
chose on 2026-12-13 (`docs/acceptance/owner-decisions-2026-12-13.md`).
**Design:** [`docs/design/home-workbench-2026-12-13.md`](../design/home-workbench-2026-12-13.md).
**Status:** implemented and measured locally on `claude/competent-bose-84c3fa`;
the CI result is recorded below once a run has answered.

This record states what was changed, what was measured, and what was not
verified. It repeats no request or response prose; the conversation's words
live in the workspace database, outside the checkout.

---

## 1. What changed

**The front end only.** No route, no Python, no schema, no migration.

| File | What changed |
|---|---|
| `web/src/styles/tokens.css` | The palette. Every `--labcairn-*` role and every `--accounts-*` role takes the ChatGPT direction's values (light and dark, the dark stated twice), and the legacy names take the values of the roles they stand for. Token names did not change, so no view's stylesheet was edited for the palette. |
| `web/src/accounts/designTokens.test.ts` | The `--accounts-*` table is the new values; its docstring says which direction the table is and where the measurements are. |
| `web/src/app/themeStyles.test.ts` | The dark scheme's canvas is `#101722`. |
| `web/src/app/strings.ts` | The greeting is the prototype's (你好。今天写哪一篇？), the three prompts are the prototype's, and three keys were added for the empty state. |
| `web/src/app/HomeProjects.tsx` | An empty workspace draws its own state — the file mark, the sentence, and 导入第一篇文稿 — with `onImport` as its way in. A filter that hid every card still draws the "nothing shown" sentence. |
| `web/src/app/HomeProjects.test.tsx` | Two witnesses for the empty state (see §3). |
| `web/src/app/Workbench.tsx` | The home's cards take `onImport`, which opens the import screen. |
| `web/src/styles/views/home.css` | The empty state's styles, on the spacing, type and radius scales. |
| `docs/design/home-workbench-2026-12-13.md` | The chosen direction, its palette and its measurements. |
| `docs/design/ui-spec-2026-12-05.md` | §5.2's colour roles are the new palette; the revision note and one moved code anchor (`tokens.css:341` → `:346`). |
| `tests/cjk_run_classes.json`, `tests/test_chinese_totals_pin.py`, `tests/test_no_reference_leakage.py` | The nine new Han runs in `strings.ts` are registered as `product-vocabulary`, and its total moves from 7718 to 7760. The two records this commit adds carry Chinese too — the labels they quote — and each is registered: the design record's twelve runs (one design quotation, the handoff's sentence about the status words; the rest product vocabulary) and the acceptance record's four. |

**What was left alone on purpose.** The home still draws inside the
revision frame's top bar. Moving it out is a routing change with its own
witnesses (the top bar's tests start at `#/`), and it is not this card.

## 2. The palette, measured

The contrast readings are the WCAG relative-luminance formula applied to
the token values, on every ground each text colour is drawn on (canvas,
surface, fill, fill-2) and on each status colour's wash. The four light
text colours the handoff gave below 4.5:1 were deepened along their own
hue; the design document's §3.2 names each one, its handoff value, its
value here, and its lowest reading. Every reading here is at least 4.5:1;
the lowest dark reading is 5.04:1.

**The measurement is a script, not a reading.** It was run on this machine
on 2026-12-13 over the values in the design document; it is not committed,
because it measures a table that `designTokens.test.ts` and
`themeStyles.test.ts` already hold.

## 3. What was measured

**The web suite.** `pnpm --dir web test`: **707 passed in 65 files** after
the fixes below (the first full run had one failure: `--skills-scrim`, which
is the Skills prototype's own pinned value and was restored).

**The checks.** `pnpm --dir web typecheck`, `lint` (0 errors; 12
`react-refresh` warnings that predate this change) and `format:check` all
pass. `pnpm --dir web build` completes and the third-party notice check is
in order.

**The Python witnesses touched by the Chinese.** `tests/test_chinese_totals_pin.py`
and `tests/test_chinese_run_classes.py`: 17 passed.
`tests/test_no_reference_leakage.py`, `tests/test_status_consistency.py` and
`tests/test_ci_shard_coverage.py`: 1013 passed after the two fixes named
below (the wheel-install test fails when `PYTHONPATH` is exported over the
worktree's `src/` — it then proves nothing — and passes without it).

**The first CI run, and what it caught.** The first run failed a set of
checks — the shard legs and the `reference-exclusion` and `release-contents`
jobs — and every one of them was the same cause: the two records this
commit adds carry Chinese that the three Han registries had not measured,
because they were first measured before the records were tracked. The
records' runs are now registered (one design quotation, fifteen product
vocabulary runs), the totals are pinned at 66 and 17, and the five Han and
status witnesses pass locally. That is a mistake the local run should have
caught and did not: the measurement was taken before the records were
added to the index.

**The two fixes the witnesses named.**
- `tests/test_status_consistency.py` reported the ui-spec's
  `Workbench.tsx:455` anchor, and its message named the new line: 461.
- `tests/test_status_consistency.py` also refused the design document's link
  to the acceptance record before that record existed; the record is this
  file.

**The rendered screens, read by eye.** The built workbench was served by
the real service from a copy of the pilot workspace, with the page's reads
answered from fixtures (the service has no account signed in on this
machine, and the home's reads need a session). Screenshots at 1191 × 742,
2× device pixels, both themes:

- `E:/labcairn-local/tmp/home-redesign/shots-before/home-light.png` and
  `E:/labcairn-local/tmp/home-redesign/shots-before/home-dark.png` — before:
  the old cool-grey canvas `#f4f4f2`, the old accent `#2f55d4`, the
  greeting 你好。;
- `E:/labcairn-local/tmp/home-redesign/shots-final/home-light.png` and
  `E:/labcairn-local/tmp/home-redesign/shots-final/home-dark.png` — after:
  the cool canvas, the indigo accent, the prototype's greeting and prompts;
- `E:/labcairn-local/tmp/home-redesign/shots-final/home-empty-light.png` and
  `E:/labcairn-local/tmp/home-redesign/shots-final/home-empty-dark.png` —
  the empty workspace's state.

The canvas and the card were read from the screenshot's pixels
(`#f4f6fa` ground, `#ffffff` card), not from the stylesheet.

## 4. What was not verified

- **The CI run.** No run had answered when this record was written; the
  pull request's checks are the authority and are reported with it.
- **The shard costs.** No file under `tests/` was added or renamed, but
  `tests/test_chinese_totals_pin.py` and `tests/cjk_run_classes.json` changed,
  so the shard-cost witness may want a re-measurement; it is run with the
  pull request.
- **A real conversation.** The composer's reply is deferred by the service
  (the 2026-12-10 backend record); nothing here changes that, and no real
  model was asked anything.
- **The packaged shell.** Only the built page was read; the Electron
  package was not rebuilt.
- **The home outside the revision frame.** Not done, as §1 says.
- **The screenshots' fixture data.** The screenshots' cards are fixture
  sentences, not a real workspace's; they show the layout and the palette,
  not the product's data.
