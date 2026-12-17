# Accounts UI redone to the approved design, 2026-12-10

**Written:** 2026-12-10.
**Branch:** `claude/elated-galileo-789544` (worktree `elated-galileo-789544`),
from `main` at `789d4809`, which re-anchored the shard costs; the account
commits were rebased onto it as `940b8898`.
**Status:** local measurement only. Not pushed, no pull request, no merge, no
CI run.
**Design it follows:** `docs/design/accounts-ui-2026-12-10.md` and
`docs/acceptance/accounts-ui-design-2026-12-10.md`, both in this tree. They
were carried on branch `claude/youthful-visvesvaraya-71666e` when this record
was written and were archived into `main` on 2026-12-18.
Neither document is on this branch. The prototype is
`E:/labcairn-local/design-review-20261209/accounts/index.html`.
**Implementation it sits on:** branch `claude/competent-hertz-7ef9c7`, whose
single commit is not published; it is integrated here as `404f813e`.
**Screenshots:** `E:/labcairn-local/design-review-20261209/accounts-redo/shots/`.
**Comparison page:** `E:/labcairn-local/design-review-20261209/accounts-redo/index.html`.

---

## 1. Integration

The implementation commit was cherry-picked onto `main` at `6ecf5b4f`; the
branch it came from was left where it is. Seven files conflicted, each of them
a file the networking round had changed on `main`.

| file | how the conflict was resolved |
|---|---|
| `.github/workflows/python.yml` | main's narration kept; its shard figures were then re-measured against the regenerated partition |
| `tests/test_api.py` | both route sets kept: the conversations routes and the account routes |
| `tests/test_store_migrations.py` | both table sets kept |
| `web/src/api/generated.ts` | regenerated with `python -m labcairn.api.typescript web/src/api/generated.ts` |
| `web/src/App.test.tsx` | main's second test kept, with the account read awaited before the record button is pressed |
| `tests/cjk_run_classes.json` | main's registry kept at integration, then re-pinned after the redo (section 5) |
| `.github/ci-shards.json` | main's costs kept, the accounts test file registered, the partition regenerated |

**Migration number.** `main` already carried `0039_home_conversations`, so the
accounts migration is `migrations/versions/0040_accounts.py`, revision `0040`,
down revision `0039`. The implementation record's two mentions of `0039` were
corrected.

**Shard file.** `tests/test_accounts_api.py` is registered at 6.0 s on both
platforms, the figure the implementation branch carried; it is a local
estimate, and the first runner measurement replaces it. The partition was
regenerated with `.github/make_ci_shards.py`, which left the `together` group
split on Ubuntu: the rebalance compares the group's bare file names with the
partition's `tests/<name>` paths, so its rule that a grouped file never moves
on its own never matched. A one-off script outside the repository
(`.../accounts-redo/work/repair_shards.py`) hands the group over in path form
and runs the same rebalance; the partition it writes passes the balance,
together and protected-leg checks. The generator itself was not changed. The
workflow's narration now prints the regenerated sums: 332.0 s x 8 on Windows
and 199.2 s on Ubuntu.

**Red before this branch.**
`tests/test_ci_shard_coverage.py::test_the_costs_were_measured_on_an_ancestor_of_this_tree`
failed on `main` at `6ecf5b4f` and on this branch as first cut: the shard
file's `measured_at` named a revision that no branch contained, so it was not
an ancestor of `main`. PR #263 was squash-merged, and the anchor had been
measured on the branch. `main` was re-anchored to a runner measurement at
`9d6a0427`, this branch was rebased onto it, and the test passes here now.

---

## 2. What was redone

Kept from the implementation: the backend, the account client, the root's
state machine. Replaced: the copy, every surface, the styles, the monogram.

**The copy.** The prototype's `COPY` table was extracted by script, not
retyped: 152 keys, of which 151 are sentences. They are `TEXT.accounts` in
`web/src/app/strings.ts`, keyed as the design keys them;
`web/src/accounts/copy.ts` is the typed key and the placeholder filler. The
product's name is not in the table, because that table holds sentences and
every sentence carries Han. The first pass's `web/src/accounts/strings.ts` and
its test are gone.

**The surfaces.**

| file | what it draws |
|---|---|
| `web/src/accounts/controls.tsx` | the field, the password field with its reveal button and rules checklist, the account field, the code field, the notice, the submit button, the cooldown |
| `web/src/accounts/AuthSheets.tsx` | the sheet every form is drawn in, the step rail, sign-in, sign-up in both orders, recovery, the invite refusal |
| `web/src/accounts/AccountScreen.tsx` | the page head, the four tabs, the identity, organization, password and session panels |
| `web/src/accounts/Chip.tsx` | the chip, its menu, the sign-out confirmation, the expired chip |
| `web/src/accounts/Avatar.tsx` | the monogram rule the design states |
| `web/src/accounts/Icons.tsx` | the sixteen-pixel line drawings and the spinner |
| `web/src/accounts/SessionNotice.tsx` | the expiry warning and the expired banner |
| `web/src/accounts/AccountsRoot.tsx` | the gate, the boot read, the expiry listener, the routes, the page title |

**The styles.** The prototype's own rules were read by script and rewritten
onto tokens, so every length, size and colour is a value the prototype states.
The controls more than one accounts view draws are in
`web/src/styles/components.css`, scoped to the accounts roots because the frame
has a button and a panel under the same names; the surfaces are in
`web/src/styles/views/accounts.css`. Both are under the design-system scanner.

### 2.1 Tokens the design needed

| what | count | names |
|---|---|---|
| palette, light and dark | 27 colours and 3 shadows per scheme | `--accounts-canvas` ... `--accounts-shadow-sheet` |
| spacing steps | 9 | `--accounts-space-5` ... `--accounts-space-42` |
| radii | 5 | `--accounts-radius-control` ... `--accounts-radius-sheet` |
| type steps | 6 | `--labcairn-text-display`, `-ui`, `-fine`, `-code`, `-monogram-lg`, `-monogram-sm` |

The palette is named apart from the frame's own. The accounts design is drawn
in the redesign palette, which is warmer than the frame's and has not landed on
`main`; naming it apart lets the accounts surfaces be drawn as approved without
recolouring the frame the rest of the product is drawn in. When the redesign
palette lands as the frame's, this block is what it replaces.

---

## 3. Pages and states

Sixty-one states, each captured in both themes at 1191 x 742 CSS px, twice
the device pixels: 122 PNGs.

| surface | states |
|---|---|
| sign-in (11) | checking, first, returning, signed-out, validation, credentials refused, rate limited, unreachable, submitting, expired session, password reset done |
| sign-up (20) | account, account validation, account sending, verify, verify required, verify invalid, verify expired, verify attempts, verify resent, verify submitting, organization create, create required, create refused, join, join required, join resolved, join invalid, entering, invite first, join refused while signed in |
| recovery (6) | request, request sending, reset, reset invalid, reset unmet, reset submitting |
| account screen (16) | rest, name editing, name required, name saving, name saved, name refused, unreachable, organization, password rest, password validation, password unmet, password submitting, wrong current password, same password, password saved, session |
| top bar and session (8) | chip at rest, menu, signing out, expired gate, expired banner, revoked gate, expiry warning over the workbench, expiry warning on the account screen |

---

## 4. Fidelity against the prototype

**How the styles were produced.** `.../accounts-redo/work/port_css.py` and
`build_css.py` read the prototype's stylesheet, keep the rules the accounts
surfaces are made of, replace each colour with its token, each spacing with a
step, each size with a type step, scope the generic class names, and write the
two files. The adaptations `main` needs are made there and nowhere else: the
gate covers the viewport, the banners hang under the top bar, the account
screen is a page of its own, and three negative margins become the positive
gaps they leave.

**How the copy was produced.** `.../accounts-redo/work/extract_copy.py` reads
the prototype's `COPY` table and writes the fragment that was pasted into
`strings.ts`. `web/src/accounts/copy.test.ts` holds the table to the 151 keys
and to the sha256 of the prototype's own canonical table.

**How the tokens are held.** `web/src/accounts/designTokens.test.ts` holds the
palette, the steps and the two dark lists to the values read off the
prototype.

**How it was checked by eye.** The comparison page puts the first pass, the
redo and the prototype side by side for every state, in both themes.

### 4.1 What differs, and why

| # | prototype | redo | why |
|---|---|---|---|
| 1 | sign-up step two's button says "verify and create account" | it says "next" in the standard order, and the design's words in the invite order | the service creates the account and the organization in one request, so in the standard order the account exists only when the organization step is submitted; a refused code returns the reader to the code step with the refusal there |
| 2 | the invite order's first step says "join and enter" once the code resolves | it says "next" | two steps follow it |
| 3 | no display name is asked for at sign-up | the account's local part becomes the display name | the service requires a display name of 1 to 40 characters |
| 4 | the channel word comes from the service | it is read from the shape of the service's masked destination | the service's challenge carries the masked destination and no channel |
| 5 | the account screen sits in the home frame, beside its sidebar | it is a page of its own, 720px column centred | the home workbench is design-only and is not on `main` |
| 6 | the top-bar frames sit over a schematic review desk | they sit over the real workbench, with fixture data | the workbench is what the chip is drawn in on `main` |
| 7 | the refusal of an invite code met while signed in is drawn over the account screen's organization tab in the home frame | the same sheet, over the same tab, without the sidebar | as 5 |
| 8 | the gate carries the expired sentence and no footnote | the same | -- |
| 9 | sign-out asks first when the page holds an unsent draft | the menu's confirmation is implemented and tested, and no state on `main` reaches it | none of the work-area screens holds a text field a draft could sit in |
| 10 | the reason codes are the prototype's (`invalid_credentials`, `already_in_organization`, `invite_code_invalid`) | the service's own codes are shown (`credentials_invalid`, `already_member`, `invite_unknown`) | the interface quotes the refusal it was given |
| 11 | the organization tab shows "joined on" | it does not | the service does not answer it |

---

## 5. Tests

**Web** (`web/`): `eslint` reports no error (twelve fast-refresh warnings
remain); prettier `--check` clean; `tsc -b --force` clean; vitest 59 files,
644 tests passed; the production build and its third-party notices check
clean. The full suite was run six times during the work; five were green, and
one failed on the workbench test described below.

**Python**, on the rebased branch: the two evaluation witnesses
(`tests/test_evaluation_harness.py` and
`tests/test_next_batch_local_verification_covers_the_red_witness.py`) 86
passed; the Han accounting (`tests/test_chinese_run_classes.py`,
`tests/test_chinese_totals_pin.py`, `tests/test_no_reference_leakage.py`)
128 passed; the shard coverage (`tests/test_ci_shard_coverage.py`) 56
passed. Before the rebase the seven files the branch touches were run
together: 339 passed, 1 skipped, 1 failed, and the failure was the shard
anchor test of section 1.

**Records.** `tests/test_record_citations.py` reports the same sixteen
findings on `main` and on this branch, none of them in the two accounts
records.

**What the web tests added.** `copy.test.ts` holds the copy table to the
design's keys and to the prototype's digest; `designTokens.test.ts` holds the
tokens to the prototype's values; `AccountsRoot.test.tsx` drives the gate at
the network boundary, both sign-up orders, the remembered account after a
sign-out and the gate over an ended session; `Chip.test.tsx` covers the menu
and the sign-out confirmation. The design-system scanner and
`screenWords.test.ts` are unchanged and green.

**One test was hardened.** `web/src/app/workbench.test.tsx` asked for a
record panel's headings in the same tick it opened the tab; with the account
gate in front of the workbench it failed once in a full run and passed in
every other. It now waits for the headings the tab is home to before it
asserts. The assertion itself is unchanged.

**The Han accounting was re-pinned.** `tests/cjk_run_classes.json` was
re-derived from the tree with `scripts/cjk_ceilings.py --classify --json`:
119 files, with the accounts copy in `strings.ts` and five new or changed
files classified as `product-vocabulary`. The totals in
`tests/test_chinese_totals_pin.py` and the ceilings in
`tests/test_no_reference_leakage.py` were re-measured from it.

---

## 6. What the owner should judge

1. **The look.** The comparison page is the evidence: is the redo the design
   the owner approved, in both themes?
2. **The second palette.** The accounts surfaces use the redesign palette while
   the rest of the product uses the frame's. Is a named-apart palette the right
   way to hold that until the redesign lands, or should the frame move first?
3. **Sign-up's second step** says "next" rather than "verify and create
   account". The alternative is to reorder the standard order to account,
   organization, verification, where every label is true but the rail differs
   from the approved one.
4. **The display name at sign-up** is derived from the account, because the
   design asks for none and the service requires one.
5. **The account screen without the sidebar.** It is centred where the
   prototype has it beside the home sidebar.
6. **The sign-out confirmation** is implemented but unreachable on `main`
   until a surface holds a draft.

---

## 7. Follow-ups

- **The shard generator splits a `together` group.** `.github/make_ci_shards.py`
  compares bare names with paths in `rebalance_protected_legs`; it needs a fix
  and a witness of its own. This branch worked around it outside the
  repository.
- **`tests/test_accounts_api.py` is filed at a placeholder cost of 0.0 s** in
  the re-anchored table, to be replaced by what the pull request's run
  measures.
- **The rebase is done.** The branch was rebased onto the re-anchored `main`
  on 2026-12-10, and the shard anchor test passes here.
- **The record-citation test is red on `main`**, with sixteen findings in
  older records that cite revisions no branch contains. This branch adds
  none; the two accounts records cite no unpublished revision but this
  branch's own.
- **The design document and its record were not on this branch.** They were on
  `claude/youthful-visvesvaraya-71666e`; they were archived into `main` on
  2026-12-18 and that branch was deleted, so this note no longer describes the
  tree.
- **A leftover fixture server on port 8765** from the first pass was left
  running; the redo's harness uses 8766.
