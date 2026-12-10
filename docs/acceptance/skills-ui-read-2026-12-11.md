# The Skills library's read surfaces, 2026-12-11

The read-surfaces card of Phase 5.4. It implements states 1, 2, 4, 5 and 9 of
the nine-state design in `web/src`, against the routes that landed with PR
#266. The branch is `claude/nervous-heyrovsky-0ba036`, cut from
`claude/sleepy-snyder-5d00fb` at `4553d80d`, which carried the previous
window's work in progress. The branch is pushed to origin on the owner's word
so the existing PR #267 reruns; no new pull request was opened, and no CI run
was started by hand.

## 1. The sources this card reads

- `docs/design/skills-library-2026-12-10.md` on `main`: what each surface
  shows, the labels' meaning, and the refusal behavior.
- `E:/labcairn-local/design-review-20261209/skills-library/index.html` and its
  eighteen screenshots in `.../shots/`: the drawing, measured for geometry,
  type and colour roles.
- The current `web/src`: `styles/tokens.css`, `styles/views/accounts.css`,
  `accounts/controls.tsx`, `accounts/AuthSheets.tsx`, `app/strings.ts` and the
  generated API types.

`docs/design/skills-ui-implementation-spec-2026-12-11.md` **was not on `main`
when this card ran.** It was read from its own worktree as a sibling
deliverable and is not a dependency: every visual decision below is traceable
to the design document or the prototype, and the copy keys follow the
specification's `skills.*` names where its tables name one. A reader checking
this card against that document should expect the differences this record
names in sections 3 and 5.

## 2. What was built, state by state

### State 1 - the home sidebar's styles list

`SkillsSidebar` draws the section's title and its add control, then one button
per skill. A row carries a document icon, the role pseudonym, and one trailing
fact: the papers it was distilled from and the tracked changes it counts. An
archived skill draws an amber *archived* tag in the fact's place, so a long
pseudonym is never cut to make room for a number. The open skill's row carries
`aria-current` and the active treatment; hovering keeps that treatment. The
list is a `nav` named by the section title. The active row is one interactive
element per skill, and the whole row is the target.

The add control opens the distil dialog through an optional `onDistil`
callback. When no callback is supplied the control is drawn disabled: a button
that does nothing is worse than one that says it cannot act yet. The home
shell and the distil-dialog card supply the callback; this card does not open
the dialog.

### State 2 - the Skill detail, active

`SkillSheet` draws the header (pseudonym, version chip, status chip, rounds-
selected chip, close button), the six counts, the three count families, the
provenance row, the prompt lines, the guard note and the footer.

- **Every label of every family is drawn, zeros included.** The service sends
  the whole closed vocabulary; the sheet draws what it was sent. A marker who
  never reordered a paragraph reads `0` on that bar, which is information.
- **Bars are scaled within their family.** The largest count in a family sets
  the longest fill; a family whose largest count is zero draws empty tracks.
- **The families name their units.** Edit kinds are per tracked change,
  phrasing moves are per paragraph touched, and decision patterns are per
  recorded decision (the first four are review verdicts, the last four are the
  chain's response states).
- **The prompt is verbatim.** It is what the model receives, so it is drawn in
  the service's own English and is not translated.
- **The provenance chips name the four counts they feed** (changes, comments,
  decisions, applied edits). A chain-row kind the interface does not know is
  drawn as the service sent it rather than dropped.
- **The footer carries archive, its note, and the round-use action.** The
  write actions are callbacks; this card does not write. When a callback is
  absent its control is disabled, and the round-use control carries the reason
  when no round is current.

The sheet is a labelled `dialog`, 720px wide, flush to the frame's right edge,
not modal. **It starts below the frame's 56px top bar**
(`--labcairn-topbar-height`) and never covers it: the placement is the token's,
so a shell that resizes the top bar moves the sheet with it. The shell itself
is out of scope for this card (section 7). Focus moves to the close button when
it opens; Escape closes it and focus returns to the opener.

### State 4 - no skills yet

A ready answer with no rows draws one two-line hint: a bold lead saying there
are none, and a plain line saying how the first one comes to exist. No sample
rows, no skeleton, no zero counts and no retry invitation are drawn. This is
the only "empty" state.

### State 5 - not signed in

The same section, with its title and add control, and one two-line hint: the
library belongs to an organization, and signing in shows its skills. It is not
the empty state: the library was not read, so the surface never says it has no
styles. No request to `GET /skills` is sent while signed out. An expired or
refused session is the frame's state; the sidebar adds no second sign-in
control and no inline refusal.

### State 9 - an archived skill

The state-2 sheet with four differences: an amber banner above the six counts
saying why the record is read-only; an archived status chip; a prompt box that
keeps its heading and holds the one sentence saying the agent no longer reads
the prompt; and a footer with one note and no archive or use control. The
record itself is kept: the header, the six counts, the families and the
provenance are drawn as in state 2. It cannot be selected for a round.

### The refusal and the failure

- `skill_not_found` replaces the sheet's body with the not-found notice. The
  service answers a skill of another organization the same way it answers an
  id nobody holds, and the notice says both possibilities without revealing
  which one it was. The header keeps the close button; no stats are drawn.
- A failed list read is **not** drawn by the sidebar. The library reports it
  through `onReadFailed`, and the frame that mounts the surface says it. The
  sidebar keeps its title and add control and draws no rows and no empty hint:
  an answer that never arrived and an organization with no styles are two
  different facts.

### The client

`web/src/skills/api.ts` has two reads on the generated types:
`listSkills()` calls `GET /skills` and `readSkill(id)` calls
`GET /skills/{skill_id}`. **The organization is never an argument.** The
service reads it from the signed-in session, so the client asks for the
library and the answer is that organization's; another organization's skill is
answered as one that is not there. Both are reads, so neither carries an
`Authorization` header.

## 3. Where the words live

Every sentence a reader is shown lives in `web/src/app/strings.ts`, under one
new `skills` group, and `web/src/skills/copy.ts` is the accessor: the typed
table, the closed vocabularies' label maps, the provenance map, and the
fallback that draws an unknown label as the service sent it. This follows the
tree's existing rule, stated in `accounts/copy.ts`: one table, so the
Chinese-primary rule and the Han accounting can see every sentence at once. A
separate table beside the components would have been a second place to edit.

The Chinese sentences are the prototype's own. The key names follow the
implementation specification where it names one (`skills.sidebar.title`,
`skills.detail.banner.archived`, and so on); keys for states it does not key
(the two loading lines and the round-use-unavailable note) are new here.

## 4. Files

New:

| file | what it holds |
|---|---|
| `web/src/skills/api.ts` | the two reads, on the generated types |
| `web/src/skills/copy.ts` | the accessor into `TEXT.skills`, the label maps and the fallback |
| `web/src/skills/SkillsLibrary.tsx` | the mountable surface: read cycle, selection, failure reporting, focus return |
| `web/src/skills/SkillsSidebar.tsx` | states 1, 4 and 5, plus the loading and failed-list handling |
| `web/src/skills/SkillSheet.tsx` | states 2 and 9, the loading and not-found bodies |
| `web/src/skills/SkillsLibrary.test.tsx` | the component tests |
| `web/src/styles/views/skills.css` | the surfaces' styles, both schemes by token |
| `docs/acceptance/skills-ui-read-2026-12-11.md` | this record |

Changed:

| file | what changed |
|---|---|
| `web/src/app/strings.ts` | the `skills` group |
| `web/src/api/paths.ts` | the two Skills paths |
| `web/src/api/paths.test.ts` | the route scan reads both route files, so the Skills paths count as declared |
| `web/src/index.css` | imports `styles/views/skills.css` |
| `web/src/test/fakeApi.ts` | the Skills fixtures, the detail map, `skill_not_found`, and `failSkillList` |
| `tests/test_chinese_totals_pin.py` | `web/src/app/strings.ts`: 6864 -> 7240 Han characters |
| `tests/cjk_run_classes.json` | 64 new runs in `strings.ts`, every one `product-vocabulary` |

No Python under `src/` changed. No backend file changed. No screen outside the
Skills surfaces was restyled.

## 5. What differs from the prototype, and why

- **The fact's wording is shorter than a literal gloss.** The row draws the
  short count form ("2 papers, 208 changes") rather than spelling the two
  nouns out, because the longer form ellipsized `advisor-2` in a 240px
  sidebar. The design's own rule is that the name is not cut to make room for
  the number.
- **The archived prompt keeps its heading.** The design says an archived skill
  shows no prompt lines, not that the section disappears; the prototype keeps
  the heading and puts one sentence in the box. This card follows the
  prototype, so the reader learns why the lines are gone.
- **The failed list is the frame's.** The design says the frame's notice
  carries a failed read. The sidebar draws no inline error and no
  empty-looking list; the mount point receives the message through
  `onReadFailed`.
- **The buttons are scoped to the sheet.** The accounts surfaces' `.button`
  rules are scoped to their own containers, so the sheet carries its own
  secondary and primary anatomy on the same tokens. Every action carries its
  prototype icon at 16px: close (`x`), archive (`archive`), round use (`pen`).
- **The sidebar's `+` is bare.** It is a 20px icon button with no border and
  no fill; hover adds the `--accounts-fill-2` background and lifts the icon
  from `--accounts-ink-3` to `--accounts-ink-2`, as the prototype draws it.
- **The `+` is disabled without a callback.** The design's add control opens
  the distil dialog, which is another card. Until a mount supplies `onDistil`,
  the control is drawn disabled rather than silently doing nothing.
- **Type sizes are the nearest tokens, and the delta is accepted.** The
  prototype's 12.5px and 13px labels are drawn at `--labcairn-text-sm`
  (12.8px), and its 17px and 18px headings at `--labcairn-text-lg` (16.8px).
  The design-system guard admits only declared type tokens, and the owner
  accepted the deltas of at most 1.3px on 2026-12-11 rather than adding a
  one-off token for each step.
- **The home shell is out of scope.** The screenshots show the mountable
  surface, not the home. The 56px band in the refined screenshots is a
  stand-in drawn at the real token height so the sheet's offset can be seen;
  the shell that draws the real top bar, the brand, Projects and Conversations
  is another card and waits for the home redesign decision (section 7).

## 6. What was measured

Run from `web/` unless a command says otherwise.

| command | exit | reading |
|---|---|---|
| `pnpm install --frozen-lockfile --prefer-offline` | 0 | dependencies from the lockfile |
| `pnpm typecheck` (`tsc -b --force`) | 0 | clean |
| `pnpm lint` (`eslint .`) | 0 | 0 errors, 12 pre-existing fast-refresh warnings |
| `pnpm format:check` (`prettier --check .`) | 0 | all files match |
| `pnpm test` (`vitest run`) | 0 in some runs, 1 in others | 60 files, 653 tests pass; a parallel run intermittently fails a pre-existing timing wait (see below) |
| `npx vitest run --no-file-parallelism` | 0 | 60 files, 653 tests passed |
| `uv run pytest tests/test_api.py -q` | 0 | 106 passed, 1 skipped (POSIX permission bits) |
| `uv run pytest tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py tests/test_no_reference_leakage.py -q` | 0 | 128 passed |

The component suite is nine tests: one for state 1, three for state 2 (the
counts and prompt, the round-use callback, and focus/Escape), one each for
states 4, 5 and 9, one for `skill_not_found`, and one for a failed list read.
Every one drives the real client and the real paths against the fake at the
network boundary.

**One test went red, and was re-measured rather than believed.** Several
parallel `pnpm test` runs failed `src/app/workbench.test.tsx` on its second
cycle read (`/input v-in-2/` was not drawn within the default wait). The file
is outside this card and does not touch the Skills surfaces; it passes alone,
the whole suite passes with `--no-file-parallelism` (653 tests), and other
parallel runs pass (one in 9.05 s). The flake is recorded rather than hidden:
the test is timing-sensitive under parallel load, and this card adds load to
the suite rather than causing the wait to be late.

The Han witnesses were re-pinned in this commit, not carried forward:
`strings.ts` moved from 6864 to 7240 Han characters, and its run-class
registry gained the 64 runs the new sentences added, every one
`product-vocabulary`.

**Screenshots.** Ten images of the implemented components, both schemes at
1192 x 742, taken with headless Edge against a temporary Vite harness that was
deleted before the commit. The harness draws a 56px stand-in band at
`--labcairn-topbar-height` so the sheet's offset and the sidebar's start can
be seen; it is a stand-in for the shell's top bar, not the shell.

`E:/labcairn-local/design-review-20261211/skills-ui/s1-light.png` through
`s9-dark.png` (states 1, 2, 4, 5 and 9, light and dark), re-shot after the
icon, add-button and sheet-offset refinements of 2026-12-11. The
external-path ledger was refreshed with
`python scripts/build_external_path_ledger.py --write`.

**Not run, and said plainly.** The whole Python suite was not run: no Python
under `src/` changed, and the two Python files this card touched are Han
registries. No CI check was started by hand, no new pull request was opened,
and the seventeen required contexts were not measured. The branch is pushed on
the owner's word so PR #267 reruns; that reuse of the open PR is the owner's
decision, not this card's.

## 7. What is left

- The home shell that mounts `SkillsLibrary` and places the styles group
  between Projects and Conversations is another card, **out of scope for this
  card by the owner's decision of 2026-12-11**, and it waits for the home
  redesign decision. This card supplies the mountable surface and the sheet's
  top-bar offset; it does not draw the brand, Projects, Conversations or the
  real top bar.
- The distil dialog (state 3), the upload picker (state 6), the composer chip
  and picker (state 7) and the review desk chip (state 8) are the other three
  cards. Their copy keys belong in the same `skills` group.
- The archive and round-use writes are callbacks here; the card that performs
  them owns the busy and refusal states.
