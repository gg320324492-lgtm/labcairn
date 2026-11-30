# The web workbench's refusal surfaces, watched

**Status:** CLOSED — the witnesses are in the tree; the findings they turned up
are recorded below, none of them acted on.
**Date:** 2026-12-01.
**Branch:** `claude/recursing-hertz-0b04ae` (worktree `recursing-hertz-0b04ae`),
based on `main` at `1f7d8930`. Nothing pushed; no pull request; no CI run started.
**Witnesses:** two new files — `web/src/views/FigureView.test.tsx` and
`web/src/views/panelRefusal.test.tsx` — and strengthened assertions in
`web/src/views/MultiSourceSearchView.test.tsx`,
`web/src/views/DeliveryCenterView.test.tsx`,
`web/src/views/ProposalsView.test.tsx` and
`web/src/app/workbench.test.tsx`.

This record says how the inventory was taken, what it found, what it added, and
what it may have missed.

## 1. The gap it closes

On 2026-11-30 a window inventoried the CLI (25 commands, watched by
construction) and the API (62 endpoints, 17 direct-raise sites, eight
refusals whose words nothing compared). The web workbench — the third
surface, checked by the `web-quality` job — had never been inventoried. Its
suite was green (28 files, 273 tests on this tree before the change), and
green was mistaken for watched.

## 2. How the inventory was taken

**The surfaces are enumerated from the code, and the count is reproducible.**
The workbench's outward surface is `web/src/api/paths.ts` — one list of the
service's paths the workbench asks for, keyed by what they are for — plus the
components in `web/src/views/`. The list was read out of the file, not
remembered: 40+ path entries, and every view's actions were traced to a path
through its client call. The same file is what `web/src/api/paths.test.ts`
compares against the service's route table (a drift check that fails if the
two drift), so the *routes* side of the inventory is machine-watched
already; what was missing was the *refusal* side. **The path count is a
reading at this commit: 36 entries in `paths.ts`.**

**The refusal vocabulary is one place.** `web/src/api/client.ts` carries it:
`ApiRefusal` (the service's `reason` and `message`), `ApiFailure` (a status
and the verbatim payload, so a 422's schema lines can be shown),
`ApiPathRefused` (raised before anything is sent when a path names a host),
and `describeError`, which flattens any of them into the two fields the
workbench shows. Every view renders through that vocabulary or through the
shared frame `Panel.tsx` renders it in.

**A cross-check was run: the fake's switches against the tests that use
them.** `web/src/test/fakeApi.ts` carries one switch per refusal the fake can
answer, and every switch was grepped for its use in a test. Two switches
(`refuseReview`, `refuseQualityWith`) turned out to be dead — the delivery
centre's own test drives its refusals through its own fetch stub instead,
which is why the surface is covered and the switch is not. One refusal turned
out to be unreachable from the UI (see §5).

## 3. What was already watched

The workbench was in better shape than the API layer was before its
inventory. The panels that matter most already compared the service's own
words: the report gate's refusal (`reportVerdict.test.tsx`), the grants
(`workbench.test.tsx`), the figure run (`workbench.test.tsx`), the guidance
rules' confirm/publish/retract and the schema answer (`GuidanceView.test.tsx`),
the issue record and the walk (`IssuesView.test.tsx`), the ingests'
refusal-vs-count apartness (`MultiSourceSearchView.test.tsx`), the quality
report's refusal (`DeliveryCenterView.test.tsx`), the suggestion loop's
no-provider refusal (`ReviewDeskView.suggest.test.tsx`), the stream's
disconnect (`EventsView.test.tsx`), and the paths' drift against the
service's route table (`paths.test.ts`).

## 4. What was missing, ranked by risk

1. **The shared frame, and the banner.** Sixteen views draw through
   `Panel.tsx`, and the read-only ones among them render their read failure
   through one shared sentence — no test asserted it; the workbench's banner
   renders the health read's failure, and no test asserted that either. A
   change to those sentences, or a panel that swallowed the error and drew an
   empty state, would have landed green. (An empty state beside a failure
   says "nothing to show" where the truth is "the service did not answer".)
2. **The figure panel had no test file at all.** Its refusals are of two
   kinds — the form's own (parameters that cannot be read) and the
   service's (a run the consent does not cover) — and neither was watched.
3. **The ingests' refusals were watched only as "a refusal appeared."** The
   test asserted the panel's prefix and that no success was drawn; nothing
   compared the service's sentence, so a panel that said "refused" and
   swallowed the reason would pass.
4. **The delivery centre's apply refusal was watched only as "a refusal
   appeared."** Same shape as (3).
5. **The proposals panel's service refusal was unreachable in the tests.**
   The panel's own checks cover the dispute-needing-its-note case; the
   service-side refusals (already settled, note on a confirmation) had no
   path a test could drive.

## 5. What was added

One witness per missing surface, each quoting the words it watches:

| witness | what it watches |
| --- | --- |
| `panelRefusal.test.tsx` (new) | the shared frame draws the service's message verbatim beside a failure, and draws no data beside it |
| `FigureView.test.tsx` (new) | the form's own refusal (parameters are not JSON, sends nothing) and the run refusal as the service wrote it (approval_missing, nothing drawn) |
| `MultiSourceSearchView.test.tsx` | the ingests' refusals now compared as the service wrote them (the deck's container, the policy's denial) |
| `DeliveryCenterView.test.tsx` | the apply refusal now compared as the service wrote it; the preview's refusal falls back to the fixture and says so, never claiming live data |
| `ProposalsView.test.tsx` | the race the service guards: a proposal settled between the draw and the click, answered `proposal_already_settled`, shown rather than a person's record nobody wrote |
| `workbench.test.tsx` | the health read's failure drawn in the service's words, with the rest of the page still drawn |

**A test premise was corrected while writing.** The first version of the
proposals witness drove the service's `proposal_note_unexpected` refusal —
but the panel sends an empty note on every confirmation, so that refusal is
unreachable from the UI. The witness drives the reachable race instead
(§4.5). What the unreachable refusal means is recorded in §7.

## 5b. Registration

The web suite is registered differently from the Python suite, and the
difference is where the files live:

- **The vitest config discovers the files.** `web/vitest.config.ts` includes
  `src/**/*.{test,spec}.{ts,tsx}` — the two new files are picked up by the
  include glob, and the `web-quality` job runs `pnpm run test` with no file
  list to edit. There is no shard list and no manifest entry for a web test
  file: `tests/evaluation/manifest.py` files only `tests/test_*.py`, and
  `tests/test_ci_shard_coverage.py` globs the same directory — the Python
  partition's own witness would fail if a web file were filed there.
- **The measured counts on this tree:** 30 files, 280 tests, before the
  change 28 files, 273 tests. `pnpm run typecheck`, `pnpm run lint` and
  `pnpm run format:check` pass on the same tree (the format check needed one
  `--write` on a line this change made too long).
- **The costs are not measured.** A web test file's cost is not in
  `.github/ci-shards.json` — that file partitions the Python suite, and the
  web suite is one job on one runner. Nothing here claims a cost.

## 6. The mutation checks

Each witness was mutation-checked: the product sentence it watches was
changed to a generic one, the suite run, and the tree restored. Each went red
for the property, not for an unrelated matter:

- `Panel.tsx`'s sentence → `panelRefusal.test.tsx` red (1 test).
- `FigureView.tsx`'s refusal sentence → `FigureView.test.tsx` red (2 tests).
- `MultiSourceSearchView.tsx`'s ingest refusals → the ingest witnesses red
  (2 tests).
- `DeliveryCenterView.tsx`'s apply refusal → the apply and preview witnesses
  red (2 tests).
- `Workbench.tsx`'s banner → the banner witness red (1 test).
- `ProposalsView.tsx`'s outcome → the race witness red (1 test).

## 7. Findings recorded, not changed

This card was "see whether the refusals are watched", not "change how they
refuse". Three findings, left as they are:

1. **The preview's refusal is swallowed by the fallback.**
   `deliveryCenterClient.ts`'s `readPreview` catches and returns the fixture,
   so the service's sentence never reaches the screen; the centre shows the
   "Fixture data" note instead. The quality panel beside it *does* draw the
   refusal's reason and message — the same centre, two treatments of the
   same layer's failure. Whether the preview should say what the service said
   is a product decision; this record only notes the difference.
2. **The apply refusal's banner drops the reason code.** The banner draws
   the message only; the quality panel draws `reason — message`. A reader
   who branches on the code cannot, from the apply banner. Same shape as (1):
   recorded, not changed.
3. **Two fake switches are dead code.** `refuseReview` and
   `refuseQualityWith` in `fakeApi.ts` are never set by a test — the
   delivery centre's own stub covers the surface. Harmless, but a reader
   counting the fake's refusals would count two that answer nothing.

## 8. What this inventory may have missed

- **The built bundle.** The witnesses run against the source through jsdom.
  `tests/test_workbench_real_browser.py` is the browser channel and skips
  where Playwright is absent; what the built bytes do with a refusal is not
  covered by anything that runs on every push.
- **The event stream's mid-stream refusal.** The stream's *handshake* refusal
  is watched (`EventsView.test.tsx`); a frame the service sends mid-stream
  that the parser skips is deliberately not thrown (one malformed frame is
  not a reason to stop), and no test asserts which frames are skipped — the
  parser's tolerance is the property, and it is asserted only by its
  docstring.
- **Views that render nothing on failure.** `ArtifactPreview` renders a
  browser-native failure (an iframe that does not load) with no JS surface;
  what a reader sees then is the browser's, and no witness can reach it from
  jsdom.
- **The count of surfaces is a reading, not a constant.** The paths are
  counted from `paths.ts` on this tree at this commit; a view added without
  a path, or a path added without a view, moves the count, and nothing but a
  human re-reading this record notices.
