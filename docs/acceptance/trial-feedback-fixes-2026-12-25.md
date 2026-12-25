# The five pilot-trial feedback fixes (2026-12-25)

**Written:** 2026-12-25, from the owner's trial of the deployed v0.2.0 pilot
workspace. All five items were fixed in one change set. The witnesses are
listed with each item; the browser numbers were measured on a synthetic
workspace served by `labcairn serve --static-dir web/dist` at port 5188,
through Edge (Playwright channel `msedge`), at a 1440 x 900 viewport unless a
width is named.

## 1. A way home from every revision screen

`TopBar.tsx` draws a way-home button at the left of the bar, before the
manuscript switcher; it calls `onOpenScreen('home')`, which keeps the address's
`workspace` parameter. `strings.ts` carries the button's Chinese label.

- **Witnesses:** `web/src/app/homeFrame.test.tsx` ("offers a way home from
  `#/review`/`#/apply`/`#/import`/`#/manuscripts` in one step" and "keeps the
  open workspace when the way home is taken").
- **Browser:** clicking the button on `#/review` moved the hash to `#/` and
  drew the three project cards again.

## 2. The review desk's manuscript column grows with the window

`review-desk.css` changed the grid from three fixed tracks plus
`justify-content: center` to two fixed side columns and `minmax(0, 1fr)` for
the manuscript; the paragraph's measure cap moved from 640px to 760px and the
paragraph number's width from 2rem to 1.5rem so the number no longer touches
the text.

- **Witness:** the stylesheet's track and the browser measurement below; the
  existing review-desk tests pass.
- **Browser (manuscript column width):** 789px at 1440, 1269px at 1920, and
  358px at 900 (the narrow layout still fits: 238 + 358 + 272 plus gutters in
  900). With the old fixed track put back in the page at 1440 the column
  measured 540px, which is the defect.

## 3. A restraint pass on the type and panel structure

- Learning workspace: the content column is 1080px (was 880px), the five views
  are a tab strip with a hairline and an accent rule under the current view
  (was a row of pills), the introduction is body-sized with paragraph leading,
  and the form fields sit on a surface with a focus ring.
- Shared components: panels open with a title and a hairline, carry the card
  shadow, and keep a wider mono-line rhythm; empty states are dashed wells;
  record rows are body-sized with the first row's top padding removed.
- Home: the main column is capped at 1180px and centred; project cards get a
  hover lift and their facts row is separated by a hairline.
- Review desk: the three header bands share a 56px minimum height and the
  titles sit on a fill surface; the manuscript pane gained room around its
  text.
- **Witnesses:** `web/src/app/designSystem.test.ts` (spacing and type tokens,
  no raw colours or inline styles), `pnpm test` (750 tests), and the
  before/after screenshots `before-*.png` / `after-*.png` kept beside the
  measurement JSON under `E:/labcairn-local/tmp/wt-020d48-rig/`.
- **Browser (learning, after):** area `max-width: 1080px` measured at 1060px
  wide, introduction 14.4px, active view 14.4px weight 600 with an accent rule.

## 4. The account menu paints above the work area

Root cause measured in the browser: `.top-bar` carries `backdrop-filter:
blur(12px)`, which makes a stacking context, and it had no `z-index`. The
account menu's `z-index: 20` was therefore confined to the bar's auto-level
context and the work area's layers covered it. `frame.css` now sets
`position: relative; z-index: 30` on `.top-bar`; the auth gate, banners and
popovers keep their own levels.

- **Witnesses:** `web/src/app/TopBar.test.tsx` ("the top bar stacks above the
  work area") reads the stylesheet and requires a positioned bar above level
  10.
- **Browser:** on `#/review` the account menu's three hit points returned
  elements inside `.account-menu` (`hitInsideMenu: true`, top bar `z-index:
  30`). A fixed probe at the composer's layer (z-index 10) was put over the
  menu: with the shipped rule the menu still won the hit test; with the old
  `z-index: auto; position: static` injected back, the hit test returned the
  probe (`hitInsideMenu: false`).

## 5. Project titles come from the manuscript's own text

`labcairn.application.home._title_for_version` now prefers the first
non-empty extracted paragraph in reading order (`source_texts` via
`current_texts`, DOCX accepted view and numeric paragraph order first), then
falls back to the version label, then the ingested display name. The new
`title_source` value is `content_first_paragraph`. The read is an indexed
store read; `list_review_rounds` has already checked the policy per version,
so a card never names a round whose material the reader could not reach.
Paragraph titles are whitespace-collapsed and capped at 120 characters with an
ellipsis.

- **Witness:** `tests/test_home_api.py::test_project_cards_carry_title_round_and_counts`
  now asserts the card title is the fixture's first paragraph and its source
  is `content_first_paragraph`; the old expectation (`manuscript-2.docx`,
  `version_label`) is what the broken rule returned.
- **Browser:** on the synthetic workspace the three cards showed the three
  manuscripts' own opening paragraphs (the two longer ones ending in an
  ellipsis at the 120-character cap), not `ver-1.docx` or the other file
  names.
- **Note for the online pilot:** no migration is needed; titles are derived on
  each read. Cards with extracted text will change on the next page load.
