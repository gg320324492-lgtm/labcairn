# The Skills library's organization-shared scope, front end first

**Date:** 2026-12-14.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-14 with the command quoted beside it.
**Tree:** branch `claude/cranky-stonebraker-3a2e5e`, a worktree over
`aee1e745`. This record is committed with the work it describes.
**Status:** measured, local evidence only at the time of writing. No push, no
pull request and no CI run when this record was written; the delivery runs
that follow it are recorded in the pull request.

## 1. The decision this card implements

The owner decided on 2026-12-13 that **a Skill is shared within its
organization and with nobody else; members may select each other's styles,
and the public library is not chosen**
(`docs/acceptance/owner-decisions-2026-12-13.md`, the plan's §4 Q7 in
`docs/plans/PHASE_5-hosted-platform-and-skills.md`).

The reads already scope to the session's organization: the route layer takes
the organization from the signed-in account, and a skill of another
organization is answered as `skill_not_found`. What the page did not draw was
*whose* style a row is — every row read as an unattributed pseudonym. That is
what this card adds, on the front end only.

## 2. What was built

The work is in `web/src` only, plus the Han registries under `tests/`. There
is no backend change and no Python under `src/`.

| Surface | File | What it now says |
|---------|------|------------------|
| the sidebar's styles group | `skills/SkillsSidebar.tsx` | one line stating the sharing rule; a row distilled by a teammate carries their display name |
| the style picker (upload card and composer popover) | `skills/StylePicker.tsx` | rows grouped under *my distillations* and *shared in the organization*; a teammate's row names the teammate; one line says which scope is empty when only one is drawn |
| the skill detail sheet | `skills/SkillSheet.tsx` | a teammate's style names the author in the header and says in the body that it may be used for the round; the footer's use button is the same button |
| the author rule | `skills/scope.ts` | the contract (below) and the one rule that reads a row's scope |

The design tokens are the tree's own: the shared tag uses the
`--accounts-accent-*` family the version chip already uses, the scope note
uses `--accounts-ink-3`, and no new colour, size or radius is declared. The
tree's design-system guard (`designTokens.test.ts`) passes unchanged.

### The states

The sidebar's five states are unchanged — list, empty shelf, loading, failed,
signed out — and the picker keeps its *not now* row and its quoted refusals.
What the card adds is the scope of a row inside the list state, and the two
"only one scope" notes in the picker. The failure states are not re-drawn:
a failed read is still the frame's notice, and the picker still draws no card
when the library could not be read.

## 3. The contract the backend card must provide

The generated `SkillSummary` and `SkillDetail` (`web/src/api/generated.ts`,
generated from the application layer's response models) carry
`organization_id` but not the distillation's author. The store already holds
the column — `skills.distilled_by` (`src/labcairn/skill_library/models.py`),
written from the session's `account_id` by `POST /skills` — so this is an
additive response-model change, not a migration.

**The backend card adds to `SkillSummary` (and so to `SkillDetail`, which
extends it):**

| Field | Type | Meaning |
|-------|------|---------|
| `distilled_by` | `string` | the `account_id` of the member whose distillation produced this version |
| `distilled_by_display_name` | `string` | that member's display name, as `accounts.display_name` holds it |

Both are additive: a reader that ignores them draws the list it drew before.
They are named in `web/src/skills/scope.ts`, and the fixture that sends them
is `sharedSkillLibrary()` in `web/src/test/fakeApi.ts`. The display name is
sent beside the id because the page does not read the organization's member
list; a row must name its author without a second request.

Nothing else is needed for the owner's decision: visibility is the session's
organization, which the reads already scope to, and there is no "shared with
me" or "public" state to draw.

**Served since 2026-12-13.** The backend card added both fields to
`SkillSummary` in `src/labcairn/application/skill_library.py` — and so to
`SkillDetail`, which extends it — and regenerated `web/src/api/generated.ts`.
`distilled_by` is the row's own column; `distilled_by_display_name` is read
from the deployment's accounts store through the read-only
`ApplicationContext.accounts` session, because a hosted organization's store
is a different database from `accounts.db`. An id that names no account is
sent with an empty display name, which `scope.ts` still draws as the
member's own. The witnesses are
`test_the_list_the_detail_and_the_archive_name_the_rows_author` and
`test_the_layer_answers_an_empty_name_where_no_account_store_is_given` in
`tests/test_skill_library_api.py`, and
`test_the_author_name_crosses_from_the_accounts_store_into_a_skill_row` in
`tests/test_hosted_isolation.py`.

## 4. What was measured

| Command | Result |
|---------|--------|
| `pnpm --dir web test` | 67 files, 723 tests passed |
| `pnpm --dir web typecheck` | clean |
| `pnpm --dir web lint` | 0 errors, 12 warnings (the tree's pre-existing fast-refresh warnings) |
| `pnpm --dir web format:check` | clean |
| `pnpm --dir web build` | built; `third-party-notices: THIRD-PARTY-NOTICES is in order` |

### The witnesses, and their mutations

The new witnesses are in `web/src/skills/SkillsLibrary.test.tsx` (one
describe, *the organization-shared scope*) and `web/src/skills/scope.test.ts`.
Each was checked by a mutation that restores the old behaviour, and each went
red under it:

| Mutation | Witnesses that went red |
|----------|-------------------------|
| an unattributed row reads as the organization's (`scopeOf` returns `organization` when the fields are absent) | 4 scope unit tests, the sidebar's state-1 test, and the "no author is sent" test |
| the author comparison is ignored (`scopeOf` always returns `own`) | the scope unit test, the sidebar's teammate row, both picker tests |
| the sheet drops its shared line | the sheet's teammate test |
| the picker merges the two scopes into one | both picker tests |

The default fake sends **no** author fields, so every existing test — and
every surface today — reads each row as the member's own. That is the only
answer that cannot be wrong about whose style it is: a row the page cannot
attribute is not credited to a guessed name.

## 5. What was not verified

- **The service does not send the author fields yet.** Every measurement
  above is against the fixture. Whether the backend card's models match the
  contract in §3 is not measured here; that is the backend card's acceptance.
- **A second organization.** The page never sees one — the reads are scoped
  to the session — and this card does not exercise an answer from another
  organization beyond the existing `skill_not_found` path, which is
  unchanged.
- **No browser screenshot of the new surfaces** was taken in this card. The
  surfaces are drawn by the same components the earlier nine-state record
  covered, and the new elements are a tag, a note line, a heading and an
  attribution line; the stylesheet guard and the rendering tests hold them.
- **Consent before distillation** (the owner's other 2026-12-13 Skills
  decision) is not part of this card.

## 6. Where this lives

- the design: `docs/design/skills-library-2026-12-10.md` §2.1, §2.4, §10.4
- the contract: `web/src/skills/scope.ts`
- the fixture: `sharedSkillLibrary()` in `web/src/test/fakeApi.ts`
- the plan's open question: §4 Q7 in
  `docs/plans/PHASE_5-hosted-platform-and-skills.md`, answered 2026-12-13
