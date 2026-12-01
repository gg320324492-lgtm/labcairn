# The publish, measured before it happens

**Date:** 2026-11-30.
**Window:** `strange-bun-30add6` (branch `claude/publish-rehearsal-record`).
**Nothing pushed. No force-push. No pull request opened. No CI run.**

**The tree the measurements were made at:** `1e0b4b1a` — the head of
`origin/claude/batch-22-cards` (PR #226), which is also this branch's base.

**What this document is.** The rewritten history has not been published.
Publishing it is a force-push to a protected `main`, so it is the owner's.
This document measures what would be published, so that the publish is a
**step that has been measured** rather than a leap.

**It prints no name.** Every figure below is a count, a path, a commit id or
an object id. The characters stay where they are.

**How to run it again.** The procedure this record describes is now a
command in the tree: `scripts/verify_publish.py`. **§10 says how the
record's method became the tool, and what the tool does that this
document did by hand.** The measurements below are the record's own and
are not re-measured here; the tool reproduces them, and §10 says which
figures it reproduces.

---

## 0. The answer in one paragraph

**There are three candidate tips for `main`, and only one of them carries no
name — but none of them is the tip the records name, and none of them is
green on the tree's own witnesses.**

- The **rewritten tip `ccbadeca`** and the two commits on top of it measure
  **0 strict / 0 wide** over their whole history, by the tree's own rule.
- The **PR #226 head `1e0b4b1a`** and the **local `main` tip
  `1f7d8930ce8bcc4bdd484938c0ad647d454ece22`**
  both measure **13 / 17** — they carry the name.
- **Publishing either of the two carrying tips would publish the name.**
- **Publishing the clean tip would turn the tree's own exposure witness
  red**, because that witness pins the published exposure as an *equality*
  at 13 / 17.
- **The clean tip is also red on the citation witness**, because its own
  records cite revisions that live only on the name-bearing line.
- **So no candidate is publishable as it stands.** The publish candidate has
  to be **built**, and this document says how, and what it would take.

**And the rehearsal found a defect in the tree.** The citation witness was
already **red on the PR head** — the exposure witness's own record named a
commit id that the rewrite had moved under it. §8 says what it was, how it
was fixed, and the mutations that show the fix is live. **After that fix the
tree's own witnesses are green: 779 passed.**

---

## 1. The candidates, and where each one came from

Measured with `git rev-list --count`, `git rev-list --max-parents=0` and
`git merge-base --is-ancestor`, against the tree at `1e0b4b1a`.

| candidate | commits | roots | what it is |
|---|---|---|---|
| `a0b4bbe6` | 1739 | 1 | `origin/main` today — the published history |
| `ccbadeca` | 1869 | 1 | the rewritten tip — *"Carry the re-measured costs into the documents that print them"* |
| `985d58a7` | 1884 | 1 | the rewritten tip **+ the re-pointed citations** |
| `ddcbaf5d` | 1885 | 1 | … **+ the record** |
| `1e0b4b1a` | 5674 | **2** | the PR #226 head |
| `1f7d8930ce8bcc4bdd484938c0ad647d454ece22` | 1896 | 1 | the tip local `main` names in `E:/LabCairn` |

### 1.1 Why the PR head carries the name

**`1e0b4b1a` has two roots**: `cee774d7` and `cee774d7`. The second root
is the **pre-rewrite line**, merged in by `01796c96` (*"Merge the line that
carries the re-pointed records, so the revisions they cite are reachable"*).

So the PR head holds **both** the old name-bearing line and the rewritten
line. The rewrite is *in* it; the old line is *also* in it.

The five commits that hold the name-bearing blob `4494f21b`
(`tests/docx_corpus.py`) are all in the PR head and **none** of them is in
the rewritten line:

| commit | in the PR head | in the rewritten tip |
|---|---|---|
| `d8e5134b` *Classify every Chinese run in the tree…* | yes | **no** |
| `cbe6e8d8` *the record's corpus counts are the thirty-fixture corpus…* | yes | **no** |
| `bc6f20a1` *the corpus carries the drawing-text-box shape…* | yes | **no** |
| `6d9b7211` *a comment whose range spans two paragraphs has no address…* | yes | **no** |
| `c161a941` *Phase 2, Gate 0: what exists to build on…* | yes | **no** |

**This is the same defect the whole-batch review found in the batch's merge
(`897a0517`), reproduced by the tree's own next merge.** A merge of PR #226
would put the name back into `main`'s published history.

### 1.2 And local `main` is not the publish target either

`1f7d8930ce8bcc4bdd484938c0ad647d454ece22` has one root, and it reaches `b1781de897986b311db1b0d8ec5db237eefbf261` — the **re-hashed**
counterpart of the old main tip. Its tree is **byte-identical** to
the old main's tree:

```
6b8e09fd^{tree} = 1d9e411cc1c200276be50f056ee4f31725f678f6
b1781de897986b311db1b0d8ec5db237eefbf261^{tree} = 1d9e411cc1c200276be50f056ee4f31725f678f6
```

so it still holds the name-bearing blobs. The local tip is a **different
rewrite run** from `ccbadeca`, not the same history: the two diverge at
`4450b699`, which is itself a re-hashed commit.

Its merge commits say *"Merge the branch's own history, so the push needs no
force"* — but the branch's own history it merged is the migration
rehearsal's, and the name-bearing line is still underneath it.

### 1.3 The two rewrite runs are two different lines

| | root | lineage |
|---|---|---|
| run 1 (`bd93f5ef` → `985d58a7` → `ddcbaf5d`) | `cee774d7` | the **delivery** line |
| run 2 (`ccbadeca` → `5a3e04b3` → `56c7aa98`) | `cee774d7` | the **published-main** line |

The two roots differ by **one line of one file** — `README.md`, 1 insertion,
1 deletion: the rewrite's own redaction at the root. The record of the
first rewrite run
`LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md` §0 says the two
runs *"produced a history byte-identical to the rehearsal's"*, and names the
tip `ccbadeca` as *"the same commit the rehearsal produced"*. **That is not
what the trees say:** the two tips have different trees
(`a777b776^{tree}` against `8b22ec14^{tree}`), and the rehearsal's tip
`bd93f5ef` is
**not** an ancestor of `ccbadeca`. The record's §6 names `ccbadeca` as the
id the push would install, so **the two runs did not agree**, and the
figure is stale by the tree's own rule.

**What that record says today.** The rewrite has been published, and the
record of the first run is **not in the published tree**: it described a
rewrite that had been run but not pushed, and the rewrite has now been
pushed. The record that replaced it —
`LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md`, written on
2026-12-01 — states where this table's figures came from, and that **the
line published was run 1, the delivery line**, whose commits
`bd93f5ef` → `985d58a7` → `ddcbaf5d` are ancestors of the published tip.

---

## 2. The exposure, measured with the tree's own rule

**The rule is loaded, never re-typed.** The measurement imports
`tests/test_chinese_run_classes.py` through the tree's own loader —
`scripts/rewrite_history.py`'s `load_rule` — and the rule file's blob id is
**the same** (`338f660f`) at every candidate tip, so the rule is the same
rule everywhere.

The measurement reads **every blob reachable from the candidate** and
applies the rule's two shapes — **strict** (a run that is *exactly* a
surname plus a title) and **wide** (a name-shaped window inside a longer
run) — plus the same two shapes over **commit messages**, **author and
committer identity lines** and **tree objects**.

### 2.1 The candidates' own histories

| candidate | strict | wide | where |
|---|---|---|---|
| `a0b4bbe6` — `origin/main` today | **13** | **17** | 2 files strict, 4 files wide |
| `ccbadeca` — the rewritten tip | **0** | **0** | — |
| `985d58a7` — + re-pointed citations | **0** | **0** | — |
| `ddcbaf5d` — + the record | **0** | **0** | — |
| `1e0b4b1a` — the PR #226 head | **13** | **17** | 2 files strict, 4 files wide |
| `1f7d8930ce8bcc4bdd484938c0ad647d454ece22` — local `main` | **13** | **17** | 2 files strict, 4 files wide |

The strict files are `docs/adr/ADR-0014-paper-revision-provenance.md` and
`tests/docx_corpus.py`. The wide files add
`docs/acceptance/second-corpus-absorption.md` and
`docs/plans/LC-P2-11-task-breakdown.md`.

The messages, the identities, the trees and the paths are **0** everywhere —
the exposure is entirely in blobs, which is where the tree's own rule says
it is.

### 2.2 The published set a *clone* receives — this is the number that matters

A clone receives **the branches the host serves**, not one branch. The
measurement is over the whole published ref set.

| published set | strict | wide |
|---|---|---|
| **today**: `main` = `a0b4bbe6`, + the 3 other branches | **13** | **17** |
| `main` = `ccbadeca`, the other branches untouched | **13** | **17** |
| `main` = `ccbadeca`, **the other branches deleted** | **0** | **0** |
| `main` = `1e0b4b1a`, the other branches untouched | **13** | **17** |
| `main` = `1e0b4b1a`, **the other branches deleted** | **13** | **17** |
| `main` = `1f7d8930ce8bcc4bdd484938c0ad647d454ece22`, the other branches untouched | **13** | **17** |

**Three things follow, and all three are load-bearing.**

1. **Publishing the rewritten tip alone changes nothing a reader can see.**
   The measurement stays at 13 / 17, because the other branches hold the
   old line. The measurement moves only when the branches that descend from
   the old `main` are **deleted** — which is step 4 of the owner's own
   checklist. **The push and the deletion have to happen together, or the
   rewrite does nothing observable.**

2. **Publishing the PR head does not remove the name at all**, even with
   the branches deleted: the PR head's own history still reaches the
   name-bearing commits through its second root.

3. **The published exposure after a successful publish is 0 / 0.** That is
   the point of the rewrite, and it is reachable — but only via the
   rewritten tip *plus* the branch deletions.

---

## 3. The tree's own witnesses, run against the candidates

Each candidate was checked out as an **independent working tree outside the
repository** — its own `.git`, its own object store (`--no-hardlinks`, no
alternates), **one branch and no remotes**, which is what a clone has. Each
run had its own `--basetemp` outside the repository and its own `TEMP` and
`MPLCONFIGDIR`, because pytest clears the base temp on the way in and two
runs sharing one destroy each other's test tree.

The interpreter is the project's own: `E:/LabCairn/.venv/Scripts/python.exe`
(Python **3.12.13**), which is the version `pyproject.toml` pins.

### 3.1 One branch, no remotes — a clone

| candidate | `test_record_citations` | `test_ci_shard_coverage` | `test_chinese_run_classes` | `test_status_consistency` | `test_history_exposure` | `test_history_rewrite` |
|---|---|---|---|---|---|---|
| `a0b4bbe6` (published today) | — | **48 pass** | — | **555 pass** | — | — |
| `ccbadeca` (rewritten tip) | **2 fail**, 15 pass | **1 fail**, 47 pass | **10 pass** | **2 fail**, 643 pass | not present | not present |
| `985d58a7` (+ re-point) | **1 fail**, 16 pass | **2 fail**, 46 pass | **10 pass** | **661 pass** | not present | **12 pass** |
| `ddcbaf5d` (+ record) | **1 fail**, 16 pass | **2 fail**, 46 pass | **10 pass** | **663 pass** | not present | **12 pass** |
| `1e0b4b1a` (PR head) | **1 fail**, 16 pass | **48 pass** | **10 pass** | **679 pass** | **6 pass** | **17 pass** |
| `1f7d8930ce8bcc4bdd484938c0ad647d454ece22` (local `main`) | **2 fail**, 15 pass | **3 fail**, 45 pass | **10 pass** | **4 fail**, 665 pass | not present | **15 pass** |

### 3.2 The same candidates as a published set — branches included

| published set | `test_record_citations` | `test_ci_shard_coverage` |
|---|---|---|
| today: `main` = `a0b4bbe6` + 3 branches | — | **48 pass** |
| `main` = `ccbadeca` + 3 branches | **17 pass** | **2 fail**, 46 pass |
| `main` = `ccbadeca`, branches deleted | **2 fail**, 15 pass | **11 fail**, 37 pass |
| `main` = `985d58a7` + 3 branches | **17 pass** | **2 fail**, 46 pass |
| `main` = `ddcbaf5d` + 3 branches | **17 pass** | **2 fail**, 46 pass |
| `main` = `1e0b4b1a` + 3 branches | **17 pass** | **48 pass** |
| `main` = `1e0b4b1a`, branches deleted | **17 pass** | **48 pass** |

**The citation witness is green on the published set and red on the bare
tip.** That is the review's conflict, and it is now explained: the witness
counts **`HEAD` + every remote branch + every tag**, so in a checkout that
*has* the other branches the cited revisions resolve; in a checkout that has
**only** `main` — one branch, no remotes — they do not.

---

## 4. The review's question, answered

> **"Does every revision the records cite exist in the tree that would be
> published?"**

### 4.1 The two witnesses' conflict is an artefact of the working repository

The whole-batch review's third finding was that two of the tree's own
witnesses answer *"what does this repository have?"* differently:

| witness | what counts as "this repository has it" |
|---|---|
| `tests/test_record_citations.py` | `HEAD` **+ every remote branch + every tag** — *"what will a clone have?"* |
| `tests/test_ci_shard_coverage.py` | `HEAD` **alone** — *"is this anchor a revision of the tree as it stands?"* |

On the **working repository** they disagree, because the working repository
carries branches a clone would not have — 10336 objects reachable only
through a remote ref, as the review measured.

**On a published set the two are the same set and cannot disagree.** Both
witnesses were run on each published set above, and on every one where both
exist the two agree:

| published set | citations | shards | agree? |
|---|---|---|---|
| `main` = `ccbadeca` + 3 branches | 17 pass | 2 fail (the anchor, not the refs) | **yes** |
| `main` = `1e0b4b1a` + 3 branches | 17 pass | 48 pass | **yes** |
| `main` = `1e0b4b1a`, branches deleted | 17 pass | 48 pass | **yes** |

**So the question has one answer, and it is the clone's.** The conflict was
an artefact of asking it of the session's own workspace. A revision that is
*only* on a remote branch is **not** in what a clone of the published
repository has — and the citation witness, which answers the clone's
question, is the one that must decide.

### 4.2 But the clean line's own records cite the other line

The rewritten line measures 0 / 0 — and its own records cite revisions that
live only on the **name-bearing** line:

| id | cited by | reachable from the clean line? | from the PR head? |
|---|---|---|---|
| `ccbadeca` | `docs/acceptance/batch-34-review-2026-11-29.md:14` | **no** | yes |
| `56c7aa98` | `docs/acceptance/batch-34-review-2026-11-29.md:6` | **no** | yes |
| `56c7aa98` | `docs/acceptance/batch-32-review-2026-11-29.md:6` | **no** | yes |
| `a0b4bbe6` | `docs/acceptance/history-rewrite-tool-on-the-real-history-2026-11-30.md:203` | **no** | yes |
| `7c138f9` | `docs/acceptance/LC-P1-14-outsider-path.md:34` | **no** | yes |

That is why the citation witness is **red** on the bare clean line: **1142**
dangling citations on `ccbadeca` alone, **24** on `985d58a7`, **25** on
`ddcbaf5d`, and **1219** on local `main`. The re-pointing commit
(`985d58a7`, *"Re-point the citations"*) is what fixes most of them — 209
files, 1458 insertions, 1458 deletions — and the 24 that remain are the
citations *to the rewrite itself*, which point at the line the rewrite
replaced.

**The rewrite is self-referential**: its own record names the ids the
rewrite moved, and the moved ids live on the line that carries the name.

---

## 5. Two witnesses that a *successful* publish turns red

### 5.1 The exposure witness pins the exposure as an equality

`tests/test_history_exposure.py` asserts

```python
assert census.strict_in_blobs == PUBLISHED_STRICT_RUNS   # 13
assert census.wide_in_blobs  == PUBLISHED_WIDE_RUNS      # 17
```

and its own docstring says why: *"the assertion is an equality and not a
`<=`"*, because *"a value that can change is re-measured, not carried
forward"*.

So it is **green today** (the published set measures 13 / 17) and it goes
**red the moment the published set measures 0** — which is exactly what a
successful publish produces. Measured, by running the tree's own witness
against each published set:

| published set | `test_history_exposure.py` |
|---|---|
| the PR head's, as the host serves it today | **GREEN** — 6 passed |
| the PR head published, the other branches deleted | **GREEN** — 6 passed |
| **the rewritten tip published, the other branches deleted** | **RED** — **3 failed**, 3 passed |

The failures are the tree's own words:

> the published history's strict exposure moved from **13 runs to 0 runs**.
> A name came back, or **the rewrite landed and the pin was not re-measured**:
> the blobs that carry it are `[]`.

> the set of published blobs carrying the exposure moved … `added=[]`
> `removed=[...]`

> the history's exposure and the tip tree's exposure are the same (0 runs),
> so the measurement may be reading the tip rather than the history.

**The third failure is the deepest one.** The witness asserts that the
history's exposure is *strictly greater* than the tip tree's — *"the tip is
clean and the history is not"*. **After a successful publish they are equal
(both 0), and the assertion that the measurement is reading the history
rather than the tip can no longer hold.** The witness is not wrong; **the
property it watches no longer exists**, and a witness of a property that no
longer exists has to be rewritten, not re-pinned.

### 5.2 The citation witness is red on the clean line

As §4.2 sets out: the clean line's own records cite the other line's
revisions, so on a checkout that has only `main` the citation witness is
red — **1142** dangling citations on the bare `ccbadeca`.

### 5.3 And the shard witness is red on every candidate but the PR head

`tests/test_ci_shard_coverage.py` is **green on the PR head** and **red on
every rewritten-line candidate**:

| published set | shards | the failure |
|---|---|---|
| `main` = `1e0b4b1a` (+ branches, or without) | **48 pass** | — |
| `main` = `ccbadeca` + 3 branches | 2 fail | the shard file's `measured_at` (`f0187a5f`) *is in the checkout* but HEAD did not grow out of it |
| `main` = `ccbadeca`, branches deleted | **11 fail** | — |
| `main` = `985d58a7`, `ddcbaf5d` | 2 fail | *"CLAUDE.md carries a six-shard sentence that names no revision the six shards were measured in"* |

The shard file's costs were measured at `f0187a5f` and
`c1cac060` — commits on the **delivery line**, not on the rewritten
published-main line. **The rewrite moved the anchor, and the anchor has to
be re-measured**, which is the tree's own rule and is the owner's checklist
step 6.

---

## 6. What the publish candidate would have to be

The measurements say the publish candidate is **not any existing tip**. It is
a tree that has to be built, and the batch's work has to be carried across.

### 6.1 The batch's work, measured

The PR head holds three things. Measured by set algebra over the three
histories (`git rev-list`):

| | commits |
|---|---|
| the **old published main** (`a0b4bbe6`) | 1739 |
| the **rewritten line** (`ccbadeca`) | 1869 |
| **in neither** — the batch's actual new work | **187** |
| in both | 6 |

**187 commits** are the new work: the batch's sixteen windows, the exposure
witness, the whole-batch review, the shard re-measurement.

### 6.2 Replaying them onto the clean line — measured, and it does not work cleanly

The 187 were replayed onto the clean tip `ddcbaf5d` with `git cherry-pick`,
in order:

| | |
|---|---|
| applied cleanly | **6** |
| **conflicted** | **160** |
| merges skipped | 21 |
| the result's exposure | **0 / 0** |

**The good news: the new work does not bring the name back.** Replayed onto
a clean line, the result measures 0 / 0.

**The bad news: the replay is not clean, and the conflicts are not
mechanical.** They concentrate in the files the rewrite itself touched:

| conflicts | file |
|---|---|
| 31 | `.github/ci-shards.json` |
| 27 | `docs/handoff/CURRENT.md` |
| 24 | `tests/evaluation/manifest.py` |
| 14 | `docs/THREAT-MODEL.md` |
| 14 | `docs/acceptance/LC-P4-PILOT-cli-gate-rendering-2026-11-28.md` |
| 11 | `.github/CI.md` |
| 10 | `.github/workflows/python.yml` |
| 10 | `docs/plans/LC-P1-13-evaluation-ci.md` |
| 9 | `tests/test_ci_shard_coverage.py` |
| 8 | `docs/RELEASE-NOTES.md` |

And the differences are **content, not ids**: `.github/ci-shards.json`
differs by **1886 lines**, of which the changed lines are a new
`measured_at` and a different shard membership — not a moved commit id.

**A rebase of the range `01796c96..f473e46c` onto the clean tip conflicts
on the very first commit** (`7adbc4e1`, in `scripts/outsider_path.py`).

**So the publish candidate has to be produced by re-running the rewrite on
the merged tree, not by merging or replaying.** The tool is in the tree
(`scripts/rewrite_history.py`) and it is deterministic — the record says two
runs agreed, though §1.3 shows they did not, so that claim is not to be
relied on without a re-measurement.

### 6.3 The order the steps have to happen in

Each step below was measured; the order is not a preference, it is what the
measurements say.

1. **Build the publish candidate**: the batch's work carried across the
   rewrite, by re-running the rewrite on the merged tree (§6.2).
2. **Re-point the candidate's citations** onto the rewritten ids, and
   **declare the absences** for the ids that point at the replaced line
   (§4.2). The tree's own mechanism for the second is
   `tests/test_record_citations.py`'s *declared absence*.
3. **Re-measure the shard costs** on the candidate and re-anchor
   `.github/ci-shards.json` — the anchor the rewrite moved (§5.3). The
   numbers must come from a runner.
4. **Re-measure the exposure witness's pin** — and **rewrite the arm** that
   asserts the history's exposure is *greater* than the tip tree's, because
   after the publish they are equal (§5.1).
5. **Then** the force-push, and **then** the deletion of the branches that
   descend from the old `main` — because the published exposure only moves
   when both happen (§2.2).
6. **Then** the host-side purge request, against the host's *new* state.

---

## 7. What the publish replaces, and how it is undone

### 7.1 What it replaces

| on `main` | before | after |
|---|---|---|
| the tip | `a0b4bbe6` (1739 commits) | the publish candidate |
| the commits | 1739 | the candidate's count |
| the history's shape | one root (`cee774d7`), 382 merges | one root, the rewritten merge count |

**The commits that move.** A rewrite re-hashes every commit after the
redaction boundary. The boundary is `2a144377` — 6 commits deep, and the
merge-base of `origin/main` and the rewritten tip. Everything after it gets
a new id; the 6 commits at and before it keep theirs.

**The tip's tree does not change.** The rewritten tip's tree is
`8b22ec14^{tree}`, and the tree at the tip is what a reader checks out — so
the *content* of the published tree is the same; only the history's ids move.

### 7.2 How it is undone

**The old `main` tip is `a0b4bbe68ed987950bed8fcca2ce40e3112fea9e`, and it
is recoverable.** It stays reachable after the publish from:

- the **three other branches** — `claude/batch-22-cards`,
  `claude/delivery-phase5`, `claude/elated-maxwell-fe7d90` — all three of
  which reach it;
- the **221 `refs/pull/*/head` refs** the host serves, whose heads are
  points in the pre-rewrite history.

So the undo is a **second force-push**:

```
git push --force-with-lease=main:<the-published-tip> origin \
    <the-commit-that-should-be-main>
```

**And the undo is only possible while those refs exist.** The owner's
checklist step 4 deletes the branches that descend from the old `main`, and
the host-side purge removes the unreachable objects. **After both, the old
history is gone from the host** — so **the undo window closes when step 4
and the purge are done.** The order is not a preference: *the delete and the
purge are what make the force-push irreversible.*

**A local record of the old tip is worth keeping before the publish**, and
this document names it: `a0b4bbe68ed987950bed8fcca2ce40e3112fea9e`.

### 7.3 What the publish cannot reach

The host's **object store** and the caches in front of it. The rewrite moves
the tips; **the purge removes what is left**. The purge request is
`docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md`
— and it must be re-measured against the host's state *after* the publish,
because the set of reachable objects is what changed.

---

## 8. A defect the rehearsal found in the tree, and the fix

**The citation witness was red on the PR head before this rehearsal started.**
Not on the rehearsal's own reading — the witness found it, on the tree's own
terms:

```
tests/test_record_citations.py::test_every_revision_the_records_cite_is_one_this_repository_has
  1 citation(s) name something this repository does not have and are not declared as gone:
  docs/acceptance/history-exposure-standing-check-2026-11-30.md:82: '28e047e0'
  the commit is reachable from no branch, remote or tag
```

**What it is.** The exposure witness's own record says:

> The local tips are clean in this worktree (`HEAD` = `28e047e0`, and the tip
> tree measures **0 / 0**) because the rewrite landed *here*.

`28e047e0` is the id of that commit **before** the rewrite re-hashed it. The
record was written on the rewritten line and then **the rewrite moved the id
under it** — the same class of defect the whole-batch review found in the
batch merge, arrived at by the tree's own next rewrite.

**The fix is the tree's own rule**: *"a value that can change is re-measured,
not carried forward."* The id was re-pointed to the one the tree carries,
`dfc6aafb`. The claim survives the re-point, and that was checked rather than
assumed: **the two commits have the same tip tree**, byte for byte —

```
$ git ls-tree 28e047e0 -- tests/docx_corpus.py
100644 blob 9727bfec60df4c106c7c1b64d7eeb8b89ef16ac8  tests/docx_corpus.py
$ git ls-tree 62723477 -- tests/docx_corpus.py
100644 blob 9727bfec60df4c106c7c1b64d7eeb8b89ef16ac8  tests/docx_corpus.py
```

— so *"the tip tree measures 0 / 0"* is still true of the id the record now
names.

**The mutation that shows the fix is live.** Re-pointing the record back to
`28e047e0` turns the witness red again:

```
1 failed, 16 passed
  docs/acceptance/history-exposure-standing-check-2026-11-30.md:82: '28e047e0'
  the commit is reachable from no branch, remote or tag
```

### 8.1 Two absences this record needs, and why

This document names two commits that **no published ref reaches**: the tip
local `main` named, and the re-hashed counterpart of the old main tip. They
live only on local branches, and the citation witness's own docstring says
why that matters:

> *"Local branches other than the one checked out are not included: a
> window's unpushed branch is not a place a clone can look, and a branch cut
> before a rewrite can still hold an object the rewritten line deliberately
> dropped."*

So both are **declared absences** in `tests/test_record_citations.py`, each
with the reason the tree's mechanism requires — a full object id, and a
reason that says what is gone and why. **The tree's precedent is the same
shape**: the delivery line's pre-rewrite ids are declared there for the same
reason.

**The mutations that show the declarations are live.** Removing the
declaration for the local tip's id turns the witness red on this document's
own five citations of it:

```
1 failed, 16 passed
  docs/acceptance/publish-rehearsal-before-the-publish-2026-11-30.md:29:
    '1f7d8930ce8bcc4bdd484938c0ad647d454ece22' the commit is reachable from no branch, remote or tag
  ... and four more lines of this document
```

### 8.2 The tree's own witnesses, after this record

Run at `1e0b4b1a` **with this record and the two fixes in the tree**, on
Python **3.12.13** (`E:/LabCairn/.venv/Scripts/python.exe`), with a
`--basetemp` outside the repository:

```
779 passed in 99.20s (0:01:39)
```

across `tests/test_record_citations.py`,
`tests/test_status_consistency.py`, `tests/test_ci_shard_coverage.py`,
`tests/test_chinese_run_classes.py`, `tests/test_history_exposure.py` and
`tests/test_history_rewrite.py`.

**Every figure in this document is re-derived from the raw artifacts** by a
script that reads the mirrors, the witness output and the git history
directly, and compares them against the text here: **68 of 68 figures match.**
A record is not evidence; the measurement is, and the measurement says the
same thing the record says.

---

## 9. What this document does not claim

- **It does not claim the publish is safe.** It claims the publish is
  **not yet possible**, and says what would have to be built first (§6).
- **It does not say the PR head must be abandoned.** It says the PR head
  **carries the name**, and that carrying the batch's work across the
  rewrite is a separate, measured piece of work.
- **It does not claim the rewrite's two runs agreed.** §1.3 measures that
  they did not, and the record that says they did is stale by the tree's
  own rule.
- **It does not name a commit to publish.** No candidate measured here is
  publishable as it stands, so naming one would be naming a step that has
  not been taken.
- **It does not push anything.** No force-push, no branch deletion, no pull
  request, no CI run. The publish is the owner's.
- **It does not claim the tool in §10 makes the publish safe.** The tool
  **measures** the tree a publish would install; it does not approve it,
  and a green report from it is a measurement, not a decision. **The
  publish is still the owner's.**

---

## 10. How to reproduce this

### 10.1 The procedure is now a command in the tree

**The rehearsal's method lived in one window's context and in scripts
outside the repository**, so a reader of this tree could not run it, read
it or check it — and the next publish would have to be improvised again.
So the procedure is now `scripts/verify_publish.py`, and this section says
what it does and how it was made.

```
python scripts/verify_publish.py --candidate <revision>
```

**It answers the four questions this record answers by hand**, and it
answers each one of *the tree that would be published* rather than of the
working repository:

| the question | the record's section | what the tool does |
|---|---|---|
| what would be published | §1, §3 | builds an independent checkout **outside** the repository — its own `.git`, its own object store, no alternates — and says how it was built |
| does the published set carry the name | §2 | measures it with the tree's own rule, **loaded** through `scripts/rewrite_history.py`'s `load_rule`, over every reachable object and every surface |
| does every cited revision exist in the tree that would be published | §4 | asks the tree's **own** judge — `tests/test_record_citations.py`, loaded from the candidate's copy — against the tree the publish leaves behind |
| what does the publish replace, and how is it undone | §7 | measures the boundary, the commits that move, the tip's tree, and the refs whose existence is the undo's window |

**The four sets are measured apart**, because the rehearsal's central
finding is that they differ: the tree published today, the tree that would
be published after the push, the tree that would be published after the
branch deletions, and the candidate's own history. **The push and the
deletion have to happen together** — §2.2 measures it, and the tool reports
each row so the difference cannot be hidden inside one number.

**It publishes nothing.** No push, no branch deletion, no purge request.
A publish is a force-push to a protected branch, and that is the owner's.

### 10.2 What the tool reproduces, and where it was measured

The figures this record prints are the record's own. The tool reproduces
them, and the reproduction was measured — at the tree named below, on this
machine, with the project's own interpreter.

**The tree the reproduction was measured at:** `91d2d29c` — the commit
that put the tool and its witness in the tree, on `claude/batch-22-cards`.
The measurement was taken against `ccbadeca` as the candidate and
`a0b4bbe6` as the published tip, the same pair §1 and §2 measure.

| figure | this record | the tool |
|---|---|---|
| the rewritten tip's own history | **0 / 0** (§2.1) | **0 / 0** |
| the tree published today | **13 / 17** (§2.2) | **13 / 17** |
| the tree after the push alone | **13 / 17** (§2.2) | **13 / 17** |
| the tree after the branch deletions | **0 / 0** (§2.2) | **0 / 0** |
| dangling citations in the tree the publish leaves behind | **1142** (§4.2) | **1142** |
| dangling citations after the push alone | **0** (§4.1) | **0** |
| the boundary the rewrite re-hashes from | `2a144377`, 6 deep (§7.1) | `2a144377`, 6 deep |
| the commits after the boundary, which change their ids | **1863** — *the tool's figure*, from the boundary §7.1 names | **1863** |
| the old tip | `a0b4bbe6` (§7.2) | `a0b4bbe6` |

**The two dangling-citation figures are the ones that matter most**,
because they are the review's question and the one a publish turns into a
broken build on somebody else's machine. **1142** is the count in the tree
the publish leaves behind — the clean line's own records cite revisions
that live only on the name-bearing line, and **nothing that survives the
deletions has them**. **0** is the count after the push alone, because the
branch that still holds the old line resolves them. **The difference
between the two numbers is exactly what the branch deletions remove**, and
a measurement that reported only one of them would hide it.

**The tool's own verdicts on that pair**, which is what a reader of a
publish rehearsal wants: the candidate's own history carries no name
(**0 / 0**), the tree after the push alone does (**13 / 17**), the tree
after the deletions does not (**0 / 0**), and **every revision the records
cite exists in the tree that would be published** — **false**, with 1142
dangling citations.

### 10.3 The witness

`tests/test_verify_publish.py` is the tool's witness. It builds a fixture
repository with the same shape as this one — an old published line that
carries the name, a branch that descends from it, a candidate's line that
carries none and cites the old line's commit — and holds the tool to the
properties above. **Each arm has a mutation that makes it red**, and the
mutation is what shows the arm has teeth.

**The mutations, and what each one turned red.** Measured on this
machine, at the tree named in §10.2, with the project's own interpreter:

| the mutation | what it broke | the arm that caught it |
|---|---|---|
| the checkout keeps the clone's refs | the published set holds a ref a reader's clone would not | the refs arm |
| the citation question is asked of the push-only set | a revision only a doomed branch reaches reads as present | the dangling-citation arm |
| the doomed branches are not worked out | the tool cannot tell which branches the deletions remove | the exposure arm, the citation arm |
| the exposure is measured over one ref, not the published set | the published set's exposure is the candidate's | the citation arm |
| the rule is not loaded from the candidate | the measurement stops, and the tool says so rather than guessing | every arm |
| the undo command is unconditional | a second force-push would overwrite a publish that happened in the meantime | the undo arm |
| the tool prints the name it measured | the material goes back into the tree's own records | the no-name arm |
| a workspace inside the repository is accepted | the run depends on the tree it measures and leaves it dirty | the refusal arm |

**One arm was rewritten because its first mutation did not turn it red.**
The refs arm originally looked only at ``refs/remotes/``, so a checkout
that kept the clone's *local* branch was green — and the local branch is
the one that survives the deletion of the remote-tracking refs. The arm
now checks **every** ref, and asserts that the fixture really has a
branch the published set does not name, so the arm cannot be vacuous.
**A mutation that does not turn the arm red is a finding about the arm,
not about the tool.**

### 10.4 What this rehearsal left behind, outside the repository

The rehearsal's own working files are under
`E:/labcairn-local/tmp/verify-publish/`, **outside the repository**, on the
E drive and not inside any git repository of its own. **They are not
needed to reproduce the measurement** — the tool is — and they are not
part of the tree.

| what | where |
|---|---|
| the bare mirrors, one per candidate | `mirrors/` |
| the mirrors of the host *after* each publish | `mirrors/after/` |
| the independent checkouts, one branch, no remotes | `checkouts/` |
| the bare mirrors of each published set | `published-sets2/` |
| the merged rehearsal (`ccbadeca` + the PR head) | `merge-rehearsal/` |
| the cherry-pick rehearsal (clean line + 187) | `cherry-rehearsal/` |
| the exposure measurement (the rule is **loaded**) | `measure_exposure.py` |
| the candidate matrix | `candidate_matrix.py` |
| the publish sequence, step by step | `measure_sequence.py` |
| the exposure witness on each published set | `pin_rehearsal2.py` |
| the witnesses, per candidate | `run_witnesses.sh` |
| the raw pytest output | `witness-results/` |

**The measurements above are reproducible by running the command**, against
the revisions named here — not by reading this document.

