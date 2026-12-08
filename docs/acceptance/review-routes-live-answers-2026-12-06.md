# The review routes' live answers, measured against the built screens

**Date:** 2026-12-06. **Type:** dated window record closing §7.7 of
`docs/design/ui-spec-2026-12-05.md`, which said *"the desk and the centre
read `/review/*` with a fixture fallback… every visual decision made
against the current screen is made against the sample paper until those
routes answer."* This record measures what the routes answer on a fresh
workspace, and what each built screen drew when the service was the one
answering. It is read-and-record work: no product code was changed, and
every defect found is recorded, not fixed.

## 1. The arrangement

- **Workspace:** `E:/labcairn-local/review-routes-live-2026-12-06` — outside
  the repository, its own directory, never the pilot workspace. `labcairn
  init` made it (schema `0036`), and `labcairn task create` named one task
  (`01a24797-fb8f-75d1-95da-0dce30a0c5a1`) so `serve` had a current task
  to bind to. The workspace holds **no paper project and no review round**:
  nothing was ingested, so the service's answers are the fresh-workspace
  ones, which is exactly the condition §7.7 asks about.
- **Service:** `labcairn serve` on `127.0.0.1:8010` (port 8000 was already
  held by another process on this machine; the service was not pointed at
  it). The built workbench was served from the service's own origin
  (`--static-dir web/dist`), so the page and the API shared one origin and
  the service's origin check was what it says it is. The bundle was built
  from the tree at `228c5389`.
- **No model request was made.** The substitute mode is the only mode
  driven; nothing left the machine. No credential was read or printed.

## 2. What the routes answered, per route

Read with the service's own session scheme (the token from the
workspace's `.labcairn/session-token`, in the `Authorization` header of
the writes). Statuses and shapes only — field names and counts, never
material bytes. The GETs used placeholder ids (`p`/`v`/`d`) because no
project exists to name; the POSTs used the service's own body shapes.

| Route | Status | Shape |
|---|---|---|
| `GET /projects` | 200 | `count: 0` — no paper project |
| `GET /review/rounds` | 200 | `count: 0` — **no round named** |
| `GET /review/authorisation` | 200 | `authorised: false`, every field null |
| `GET /review/opinions` | 403 | refusal `chain_project_not_found` |
| `GET /review/manuscript` | 403 | refusal `chain_project_not_found` |
| `GET /review/suggest/runs` | 200 | `count: 0` |
| `GET /review/deliverables` | 403 | refusal `chain_project_not_found` |
| `POST /review/decision` | 403 | refusal `chain_project_not_found` |
| `POST /review/suggest` (substitute) | 403 | refusal `chain_project_not_found` |
| `POST /review/preview` | 403 | refusal `chain_project_not_found` |
| `POST /review/apply` | 403 | refusal `chain_project_not_found` |
| `POST /review/apply/cancel` | 403 | refusal `chain_project_not_found` |

The three 200s are the service answering *"the list is empty"*; the seven
403s are the service answering *"no such project"* in its own words. Both
are answers. The shapes are the routes' own (`src/labcairn/api/routes.py`
declares them at `src/labcairn/api/routes.py:1281` for rounds, `:1306` for
authorisation, `:1381` for opinions, `:1397` for manuscript, `:1680` for
deliverables).

## 3. What each screen drew

Screenshots: `E:/labcairn-local/review-routes-live-2026-12-06/shots/` —
`manuscripts.png`, `review.png`, `apply.png` (1440x900, the service's own
origin, hash addresses `#/manuscripts`, `#/review`, `#/apply`).

| Screen | Drew | Evidence on the screen |
|---|---|---|
| 你的文稿 (`#/manuscripts`) | **The fixture** — sample round `proj-lc-p4-cap / ver-baseline-04`, "5 条意见", "2 条意见待处理", the sample paragraph quoted under 导师意见 | **No fixture label on this screen** — see finding 1 |
| 处理意见 (`#/review`) | **The fixture**, labelled — the desk's note reads "Fixture data — the service's `/review` routes did not answer, so this desk is drawn from `src/fixtures/` for the sample round `proj-lc-p4-cap / ver-baseline-04`" (`web/src/views/ReviewDeskView.tsx:538`) | The label names the sample round, so the reader can tell |
| 应用并导出 (`#/apply`) | **The service's refusal, plus the fixture panels** — the preview's 403 is drawn as an alert in the service's own words ("chain_project_not_found — the store holds no paper project with the id 'proj-lc-p4-cap'"), and the four deliverables are drawn from the sample with the note explaining the split (`web/src/views/DeliveryCenterView.tsx:278`) | The refusal is named; the sample is named only for the panels the service did not answer |

The apply screen is the one screen that drew the service: its preview is a
write, the service refused, and the screen drew the refusal rather than
standing in for it. The desk and the list drew the fixture, because the
round read came back empty — see finding 2.

## 4. Gaps between the fixture and the live answer

- **The sample round's ids are `proj-lc-p4-cap / ver-baseline-04`**
  (`web/src/views/deliveryFixture.ts:28` and `:31`); a fresh workspace
  names **no round at all** — `GET /review/rounds` answers 200 with
  `count: 0`. The fixture's ids address nothing the store holds.
- **The fixture holds 5 opinions, 2 of them pending**; the live answer for
  any round's opinions is a 403 until a project exists. Every count the
  manuscript list shows ("5 条意见 · 最近改动", "还剩 2 条") is a fixture
  count.
- **The fixture manuscript is the sample paper's paragraphs**; the live
  manuscript read is a 403 for the same reason.
- **The fixture's deliverables are four sample files** (`ver-applied-05`
  as the output version, `web/src/views/deliveryFixture.ts:40`); the live
  deliverables read is a 403 until an apply round closes.
- **The authorisation read is live on all three screens** — it answered
  `authorised: false`, and the desk drew "外部模型暂不可用" from that
  answer rather than from a fixture. This is the one review read that
  reached the screens as the service's word.

## 5. Findings (recorded, not fixed)

1. **The manuscript list draws sample data with no fixture label.**
   §10.2 of the spec requires that *"a screen that draws sample data says
   so"* (`docs/design/ui-spec-2026-12-05.md:1110-1113`), and the shipped
   views draw the label in `review-desk__fixture-note` and
   `delivery__fixture-note`. The manuscript list draws the sample round's
   counts and quotes its material (`web/src/views/ManuscriptListView.tsx`
   holds zero occurrences of the word fixture), so its numbers are the
   sample's while saying nothing about it. On a fresh workspace this is
   the screen a reader meets first.
2. **An empty `/review/rounds` is treated as "the service did not
   answer."** `web/src/views/rounds.ts:77` returns the sample round when
   the list comes back empty — *"an empty answer is not an answer"* — so
   on a workspace with no round the desk and the list stand in for the
   sample silently (the desk labels itself; the list does not, see 1).
   The property is deliberate for a service that is down; the cost is
   that a *running* service with no round is indistinguishable from no
   service at all on these two screens.
3. **What could not be measured here.** A round the service *does* name
   — opinions, manuscript, preview, apply, deliverables answered with
   material — needs a paper project in the store, and building one means
   ingesting material, which is outside this card's read-and-record
   scope. So the non-empty answers' shapes are recorded from the routes'
   declarations, not from a live round; the empty and refusal shapes
   above are the measured ones.

## 6. The labels' language, corrected 2026-12-08

**The two shipped labels this record quotes were English, and the quotes are
left as they were drawn.** `packaged-ui-2026-12-08.md` §5a measured them on
an installed build and found them in breach of the owner's 2026-12-05
ruling (the interface is Chinese-primary): the desk's note read `Fixture
data — …` and the centre's read `… draws no measurement for it. … save
fixture bytes.` They now come from the string table
(`TEXT.review.dataSource`, `TEXT.apply.dataSource`) and are Chinese; the
anchors this record cites moved with that edit — `ReviewDeskView.tsx:538`
is now `:933` and `DeliveryCenterView.tsx:278` is now `:279`, both the
`DataSourceNote` function's first branch. The rest of this record is the
2026-12-06 reading and is not rewritten.

## 7. Anchors

`docs/design/ui-spec-2026-12-05.md:788` (§7.7's open question),
`:1110` (§10.2's label rule), `web/src/views/rounds.ts:77` (the empty
list's fallback), `web/src/views/ReviewDeskView.tsx:538` and
`web/src/views/DeliveryCenterView.tsx:278` (the two shipped labels),
`web/src/views/deliveryFixture.ts:28` (the sample round's project id).
