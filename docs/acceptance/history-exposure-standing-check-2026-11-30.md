# The published history's exposure, as a standing check

**Status:** the witness and this record are in the tree.
**Date:** 2026-11-30.
**Branch:** `claude/competent-shannon-4b7813` (worktree `competent-shannon-4b7813`),
based on `da58d514` (the head of PR #226), rebased onto it. Nothing
pushed; no pull request; no CI run.
**Witness:** `tests/test_history_exposure.py`.
**What it measures:** the name-shape exposure of this repository's **published**
history — `HEAD`, every `refs/remotes/*` and every tag — with the tree's own
rule, loaded from `tests/test_chinese_run_classes.py`.

This record says what the check is, what it measures, what it costs, what it
does when the exposure is not zero, and what the mutations showed. **It prints
no name.** Every figure below is a count, a path or an object id; the
characters themselves stay in the history where they are.

## 1. The gap this closes

`tests/test_chinese_run_classes.py` watches the tree's *current* files: every
Han run in the working tree is classified, and a run that is exactly a surname
plus a title is refused. **That watch is blind to the history**, because a blob
that was withdrawn is still in the history. A name that sat in `main` for a
week and was then redacted is gone from the tree and still in the published
history — and the tree's own witnesses are green, because the tree no longer
holds it.

The tool that takes a name out of a history is `scripts/rewrite_history.py`.
It already measures a history's exposure with the tree's own rule. What it
did not have was a **standing check**: a witness that measures the real
history on the ordinary suite and fails when the measurement moves.

The tool's own witness (`tests/test_history_rewrite.py`) runs against a
**fixture**. It proves the tool works and says nothing about this
repository. **A check that only ever measures a fixture is a check that
cannot find a name in the real history, because the real history is the one
nobody looked at.**

## 2. What the brief asked, and what the measurement said

The brief asked for a check that "fails when the exposure is not zero", and
it expected the published history's exposure to be zero.

**It is not zero, and the measurement says so rather than the brief.** The
published history carries:

| | runs | blobs | distinct paths |
|---|---|---|---|
| **strict** — a run that is *exactly* the name shape | **13** | 9 | 2 |
| **wide** — a name-shaped window inside a longer run | **17** | 13 | 4 |

Measured over the published ref set at `da58d514` with the tree's own rule.
A blob is counted once per *revision* of a file, so the blob count is larger
than the path count: the strict exposure sits in **9 blobs** across **2
paths** — `docs/adr/ADR-0014-paper-revision-provenance.md` and
`tests/docx_corpus.py`. The wide exposure sits in **13 blobs** across **4
paths**: those two, plus
`docs/acceptance/second-corpus-absorption.md` and
`docs/plans/LC-P2-11-task-breakdown.md`.

**Why it is not zero** is in the tree's own history-rewrite records: the
rewrite has been built on local branches and **has not landed on the host**.
Measured on 2026-11-30:

| ref | commits | exposure (strict / wide) |
|---|---|---|
| `origin/main` (the host's published branch) | 1739 | 13 / 17 |
| `main` (the host's local branch) | 1896 | 13 / 17 |
| `HEAD` (the host's checkout) | 5671 | 13 / 17 |
| `claude/frosty-agnesi-9a394b` (rewritten) | 1872 | **0 / 0** |
| `claude/cool-stonebraker-d9225f` (rewritten) | 1871 | **0 / 0** |
| `claude/silly-dhawan-afc499` (rewritten) | 1885 | **0 / 0** |

**The distinction that matters: the tip's tree against the tip's history.**
The rewritten branches measure **0** over their whole history, so the
rewrite does remove the exposure. But the host's `main` still measures
**13 / 17** over its history, and its **tip tree still carries 3 strict runs
in 2 files and 4 wide runs in 3 files** — the host's published tip is
`6b8e09fd`, and the rewrite has not landed there. The name is not merely in
old revisions: it is in the tree the host is serving right now.

The local tips are clean in this worktree (`HEAD` = `28e047e0`, and the
tip tree measures **0 / 0**) because the rewrite landed *here*. The rewrite
landed on **local branches**, and the branch the host serves was not one of
them.

**A check that demanded zero would be red on arrival**, and a witness that is
red on arrival is a witness nobody reads. So the check is the tree's own
shape for this situation — the **budget pin**
(`tests/test_chinese_totals_pin.py`, `tests/test_no_reference_leakage.py`): the
measured exposure is pinned to the figure measured on a named commit,
**compared in both directions**.

## 3. What the check is

`tests/test_history_exposure.py` holds six arms over **one** measurement.

**One census, six arms.** The tree's own idiom is the same shape
(`tests/test_record_citations.py` reads the repository once, for every
document): the census reads every published object once, and the arms assert
against the one reading. Measuring six times would cost six times as much and
would not make the check any stronger.

| arm | what it holds |
|---|---|
| `test_the_published_history_carries_no_more_exposure_than_was_measured` | the census is complete, the checkout is not truncated, and the exposure **equals** the pinned figure — in **both** directions |
| `test_the_exposure_is_in_the_blobs_the_pin_names` | the **set** of blobs carrying the exposure, with each blob's path and each blob's two counts |
| `test_the_exposure_is_not_hidden_in_the_other_surfaces` | eight per-surface pins: commit messages, identity lines, tree objects and file paths, strict and wide |
| `test_the_measurement_covers_the_whole_history_and_not_only_its_tip` | the tip measures 0 and the history measures more, so the measurement cannot be reading the tip |
| `test_the_measurement_agrees_with_the_trees_own_tool` | this file's census of `HEAD` equals `measure_exposure(REPO_ROOT, "HEAD", rule)` — the tool's own figure |
| `test_the_witness_prints_no_name` | a fixture history holding a name is measured, and the messages this file would really print are searched for it |

**Why the pin is an equality and not a `<=`.** Growth means a name came back
into the published history. **Shrinkage means the rewrite landed — or that a
figure was carried forward instead of re-measured**, and the tree's rule is
that *a value that can change is re-measured, not carried forward*. The
assertion is therefore an equality in both directions, and when the rewrite
lands the pin is re-measured and re-pinned deliberately, by a commit that says
so. A `<=` would have let the growth pass; §6 shows the mutation.

**Why the rule is loaded and not copied.** The tree's rule module is imported
through the tool's `load_rule`, with a `pytest` stub installed if pytest is
not already imported. A copy would drift, and a drifted copy would report 0 on
a history that still holds the name.

**Why four surfaces.** A blob's bytes, a commit's message, a commit's author
and committer identity line, the tree objects and the file **paths** are
different places the same characters can sit. The rule is a shape and a shape
can hide. Each surface is pinned separately, so a surface the rule stopped
reaching is named rather than absorbed into the total.

**What it does when the exposure is not zero.** It fails, and the failure
message carries **counts and ids only**: the pinned figure, the measured
figure, and — for the blob-set arm — the ids that were added, removed or
changed. It never prints a run's characters. §6 shows the mutation that makes
the printed characters, and the arm that catches it.

**Read-only.** The file reads a repository and writes nothing: no branch is
created, no object is written, no working tree is touched. The rewrite is the
tool's job, and the tool is never asked to rewrite anything here.

## 4. What it costs

Measured on 2026-11-30, on this machine, at `da58d514`:

| step | cost |
|---|---|
| `load_rule` — reading the tree's own rule | **0.002 s** |
| the census over the published ref set (25516 objects, `cat-file --batch`) | **3.1 s – 11.2 s** (three runs: 11.22, 7.82, 3.07) |
| the tool's own `measure_exposure` over `HEAD`, for the cross-check | **5.4 s** |
| **the whole witness file** (six arms, one census) | **15.3 s – 21.9 s** (six runs: 15.25, 16.18, 17.89, 18.18, 19.61, 20.59) |

Per-arm breakdown from `--durations=0` (the final run; the setup and the
cross-check dominate, and both are dominated by the census):

| arm | seconds |
|---|---|
| the setup — the one census | 8.19 |
| the tool cross-check | 11.34 |
| the tip arm | 0.65 |
| the no-name arm | 0.34 |
| the other three arms | under 0.005 each |

**It is affordable for the ordinary suite, and the brief's framing of the
cost was wrong.** The brief said "the tool's own run is minutes" — that is
true of the *rewrite* (the tool's rule derivation over the whole history was
**159.7 s** on 2026-11-29), but the **measurement** is seconds. The check
costs ~18 s to guard a rewrite that costs minutes and would otherwise be paid
again on every leak that slipped past. **The measurement is cheap; the leak is
not.**

The cost table in `.github/ci-shards.json` carries this file at **0.0**
pending a runner's measurement, the same as the tool's witness was carried
when it was registered (`f3fd42f4`). The integrating session re-measures it.

## 5. A check that skips must not look green

**A truncated checkout must not look green.** A depth-1 clone cannot answer
the question, and its exposure is a *smaller* number — which is the direction
that looks like progress. So the census is held to a **floor** on the number
of commits it read, and a checkout that holds less goes **red** rather than
skipping.

The floor is on **commits** and not on objects, because a rewrite changes the
object count and does not change the commit count: the rewrite re-hashes every
commit and keeps all of them. Measured on 2026-11-30:

| checkout | commits | |
|---|---|---|
| the published ref set (the union over `HEAD`, the remote-tracking refs and the tags) | **5673** | |
| a rewritten lineage | 1872 | the floor sits below this, so it survives the rewrite landing |
| a depth-1 clone | **1** | |

`COMMIT_FLOOR = 1500`.

**Measured in a real depth-1 clone:** the file reports **3 failed, 3 passed**
and the run exits non-zero. The failure reads *"the census read 1 published
commits, below the measured floor of 1500."* This is the tree's own
instrument — `tests/test_record_citations.py` holds a floor on the commits it
read, for the same reason.

**And the tree's own stance on a recorded defect applies.** The tree does not
record a known-red as a skip: `tests/test_developer_launch.py` says that *"a
defect recorded as a skip would go on being skipped after it was fixed, which
is the opposite of what a record is for."* A skip here would be exactly that —
the skip category `undeclared` **fails** the §1.4.1b blocker in
`tests/evaluation/aggregate.py`, and a declared platform-conditional skip
would still be a green run that proved nothing. So the check is **red** in a
checkout that cannot answer, and it says why.

## 6. What the mutations showed

A witness that has not been mutation-checked is a claim. Three batteries were
run against a copy of the file; the real file was restored after each run.
The rule of a mutation: **a mutation must change what the witness
*measures*, not what it *asserts*** — removing an assertion from a tree that
currently satisfies the pin changes nothing, because the tree is in the pinned
state. That is the green report nobody questions.

**Battery 1 — the measurement (16 mutations): 8 red, 8 green.** The eight reds
are the mutations that changed what the witness **measures**: a census of the
tip only; a census of the tip's blobs only; the wide shape not measured; the
census reading only the first thousand objects; the rule emptied so it catches
nothing; the rule's surnames emptied; the tool cross-check comparing against
the wrong number; the failure message printing the run's characters.

The eight greens were mutations that removed an **assertion** from a tree in
the pinned state — the commit messages not measured, the identity lines not
measured, the paths not measured, the tree objects not measured, the pin
loosened to a ceiling, the commit floor removed, the blob-set pin removed and
the missing-object check removed. A tree that is *currently* in the pinned
state satisfies the pin whether or not the arm is there, so those greens say
nothing about the arms — which is why a second battery was needed.

**Battery 2 — the positive controls (17 mutations): 15 red, 2 green.** The
way to show an arm that measures 0 is live is to make it read a surface that
*does* carry something, and to see it notice. Each of the eight surfaces was
made to measure 13 (strict) and 17 (wide), and each went **red**. The pin
raised by one went **red** (equality catches growth); the pin lowered by one
went **red** (equality catches shrinkage); the census dropping the objects it
could not read went **red**; the census reading only one commit went **red**
with five failures (the floor fires); a blob filed under another path went
**red** (the set pin fires).

The two greens are **loosened checks**, not weak arms: the blob-set pin
loosened to a subset, and the tool cross-check loosened to a vacuous `>= 0`.
Both stay green because the tree is currently in the pinned state — which is
not evidence the arm is dead, it is evidence **the loosened check does not
catch the thing it was loosened against**. A third battery settled them.

**Battery 3 — the combinations (4 mutations).**

| mutation | result | what it shows |
|---|---|---|
| a blob swap, with the blob-set pin loosened to a subset | **green** | the loosened pin lets a swap through — the equality is what catches it |
| the census miscounts the strict exposure by one | **red** (4 failed) | the tool cross-check compares a real number, not a vacuous one |
| the wide pin raised by one | **red** | the wide pin catches growth |
| the commit floor raised above the measured commit count | **red** | the floor is a live number, not a formality |

**The mutation that shows the teeth.** The one that matters most is the
simplest: **raise the pinned figure by one** and the file goes red. Growth by
a single run in a single blob is caught. The reverse — lower the pinned figure
by one — is caught too, so a figure cannot be carried forward quietly.

## 7. The honest boundary

**The check measures the published refs of this checkout.** It reads `HEAD`,
every `refs/remotes/*` and every tag. A local branch that is not published is
the work of a session, not the published history, and it is not measured —
except `HEAD`, which is what a reader of this checkout is looking at.

**Two things a rewrite of this repository's history cannot reach, and both
are outside this check:**

* **The host's pull-request refs.** `git ls-remote origin 'refs/pull/*'`
  lists **223** refs on 2026-11-30. A `filter-repo` rewrite of `main` does
  not move them, and this checkout does not fetch them, so the check cannot
  see what they hold. The exposure they carry is **not measured here**.
* **The host's own published tip.** The check measures the refs *this*
  checkout has. `origin/main` here is `6b8e09fd`, and its tip tree still
  carries 3 strict runs in 2 files. When the rewrite lands and the refs are
  re-fetched, the pin will move — and the move is the point, not a failure to
  be worked around.

**What the pin is anchored to.** Every figure in this record was measured at
`da58d514cff2e91e20d38f0bdef2011092fa3fe3`. A claim about one commit does not
carry to another unless the bytes it depends on did not change.

**The anchor moved once, and the re-measurement is the point.** The figures were
first measured at `9fc17eda0a9e7dea7f3630f5113f1d05c0249ece` and were
re-measured at the head this branch was rebased onto. **The exposure did not
move with it**: 13 strict runs, 17 wide runs, and the same thirteen blob ids
with the same paths and the same counts. The object and commit counts moved
(25505 to 25516 objects, 5672 to 5673 commits), because the head carries
commits the base did not. A figure that did not move is a figure that did not
depend on what changed — which is what the anchor is for.

**What happens when the rewrite lands.** The check goes **red** on the
shrinkage, because the equality catches both directions. That red is the
signal to re-measure and re-pin, deliberately, by a commit that says so — the
tree's own rule for a value that can change.

## 8. What the integrating session has to do

1. **Register the file** in `tests/evaluation/manifest.py` under
   `(REPOSITORY_CLASS, "repository-gate")`, and in `.github/ci-shards.json`
   in **both** platforms' shard lists, with `0.0` in `costs` for both.
2. **Re-measure the shard costs** on a runner (`python
   .github/remeasure_shards.py <run-id>`), and commit the measured numbers.
3. **Re-pin the exposure** when the rewrite lands — measure at the new
   revision, and pin the new figure with a commit that says the rewrite
   landed and the pin was re-measured rather than carried forward.

**Not done here, and deliberately:** no push, no pull request, no CI run, and
no change to `scripts/rewrite_history.py`.
