# The history rewrite, as a tool

**Status:** the tool and its witness are in the tree.
**Date:** 2026-11-29; the batch read re-measured and recorded on
**2026-11-30** (§3a, §4, §6).
**Branch:** `claude/goofy-cartwright-9d5f4d` (worktree `goofy-cartwright-9d5f4d`),
based on `main` at `ccbadeca`; the batch read on
`claude/elated-maxwell-fe7d90`. Nothing pushed; no pull request; no CI run.
**Tool:** `scripts/rewrite_history.py`. **Witness:**
`tests/test_history_rewrite.py`.

This record says what the tool does, what it refuses, what it costs, and
the order in which it may be run. It does not push anything, and it does
not rewrite any branch.

## 1. Why the tool exists

On 2026-11-29 a window took a name out of `main`'s published history. The
window's work was sound, and every number it reported was measured: 1863
commits re-hashed, 395 merges kept, the tree at the tip identical, 1578
citations in 209 files re-pointed, the exposure measured 0 by the tree's
own rule.

**The procedure itself was a session's improvisation.** Eleven scripts lived
outside the repository, in a shared notes folder: `rewrite_history.py`,
`redact_by_rules.py`, `fix_messages.py`, `repoint_citations.py`,
`apply_redactions.py`, `audit_rules.py`, `measure_rewrite.py`,
`build_branch.py`, `history_exposure.py`, `rewrite_cost.py`,
`rewrite_questions.py`. A reader of this tree could not run them, could
not read them, and could not check them. The next time a name has to leave
a history, the same improvisation would be repeated — and the second
improvisation is the one that misses something, because there is no record
of what the first one got right.

So the procedure is here: **one command that does the whole rewrite**, and
**one witness that runs it against a fixture history**.

## 2. What the tool does

In order, and the order is fixed:

1. **Derive the redaction rules from the tree's own history.** The tree
   withdrew material from a file in a *redaction commit*: one whose diff on
   that path removes a run and replaces it with something the tree
   sanctioned. Each such diff is turned into replacement rules, and each
   rule is applied to **every** history blob of that path. **Measured on
   `main` at `3fcaeaac`: 31 redaction commits across 25 paths, 116 rules,
   45 hunks the registry declined to call a withdrawal.** The rules are
   derived, not written by hand, so the tool carries no knowledge of what
   was withdrawn.

2. **Rewrite the history** with `git filter-repo`, replacing the dirty
   blobs with their redacted form. The merges are kept, the messages,
   authors and dates are preserved, and the tree at the tip is unchanged.

3. **Correct the commit messages** that name a commit the rewrite moved.
   The pass runs to a **fixpoint**, because a message pass is itself a
   rewrite and therefore moves the id it writes.

4. **Re-point the documents' citations** at the ids the rewrite moved. Each
   citation keeps its width, and the re-pointing is a **commit on top of**
   the rewritten history, because editing a document changes the id of the
   commit that holds it.

5. **Measure the result** with the tree's own rule and print what it
   measured.

**The rule is the tree's own.** The exposure is measured by
`tests/test_chinese_run_classes.py`'s own `_name_shaped_runs`, **loaded**
rather than re-typed, so the number the tool prints is the tree's number
and not a copy of it. A copy would drift, and a drifted copy would report
0 on a history that still carries the name.

**The measurement reproduces the window's numbers exactly.** Run against
`main` at `3fcaeaac` on 2026-11-29, the tool measured:

| shape | the window read | the tool measures |
|---|---|---|
| strict (a run that is exactly surname + title) | 13 runs in 2 files | **13 runs in 2 files** |
| wide (a name-shaped window inside a longer run) | 17 runs in 4 files | **17 runs in 4 files** |

**The fixture's measurement.** The witness's fixture is a history that
**held** a name, built at run time in `tests/test_history_rewrite.py`. The
tool measured it at **strict 1 run in 1 file → 0 runs in 0 files** and
**wide 1 run in 1 file → 0 runs in 0 files**, with the merges kept (1 → 1),
the tree at the tip identical, the commit count unchanged (7 → 7), the
citation re-pointed, the message corrected in **1 pass**, and the
re-pointing commit added on top.

## 3. What the tool refuses

A tool that renames things and cannot tell whether the rename was right is
a renaming script, and a renaming script is how a name ends up in a history
twice. So the tool refuses, and says why:

| it refuses | because | the witness |
|---|---|---|
| to run when the tree's name-shape rule cannot be loaded | the exposure cannot be measured with the tree's own rule, so the number would be a copy's number | `test_the_tool_refuses_when_the_trees_rule_cannot_be_loaded` |
| to run when the tree's run registry cannot be read | the registry is what tells a **withdrawal** from the project rewording its own voice | `test_the_tool_refuses_a_tree_without_the_registry` |
| to re-point a citation it cannot resolve | a token that names no commit of the old history may be a CI run id or a digest prefix, and rewriting it is a guess | `test_the_tool_refuses_a_citation_it_cannot_resolve` |
| to re-point a citation that names a **blob** or a **tree** | the rewrite replaced 152 blobs and every tree that carries one; a document that names a blob has to be *changed*, and that is a reader's decision | `test_the_tool_refuses_a_blob_citation` |
| to re-point a citation of the commit the re-pointing commit sits on top of | that commit's id moves when the re-pointing commit is made, so the citation would name a commit that no longer exists | — (the count is reported; the refusal is in `run_rewrite`) |
| to report a success that changed the tree at the tip | a rewrite of the history must leave the tree alone | — (the refusal is in `run_rewrite`) |
| to report a success that did not keep the merges | a rewrite that drops a merge is a different history | — (the refusal is in `run_rewrite`) |
| to report a success that dropped a commit | a dropped commit cannot be re-pointed to, so a document naming it would name nothing | — (the refusal is in `load_commit_map`) |
| to report a success whose message pass did not reach a fixpoint | the messages would keep naming ids that no longer exist | — (the bound is 10 passes) |
| to start without `git filter-repo` | the rewrite cannot be done without it, and a traceback from a missing module halfway through a rewrite names the symptom rather than the cause | `test_the_tool_refuses_without_git_filter_repo` |
| to print a name | a tool that printed the material it removed would put the name back into the tree's own records | `test_the_tool_prints_no_name` |

**Nothing the tool writes carries a name.** Counts, paths, digests and ids
only. The fixture's example name is built from **code points at run time**,
so the tree spends none of the budget it protects.

## 3a. The batch read: how the blobs are read, and what it cost

**What was measured first.** On 2026-11-30 the derivation was run against
this repository's own history — **1882 commits** — and the time was
measured, and the time was **in the reading**. The derivation walks the
history once (`git log --raw`, 0.07 s) and names **5585 blobs**; it then
read each one with **its own `git cat-file` process**, so one question
cost **5585 processes**. Measured on the base this tree now carries:
**190.2 s**.

**The same work, read in batches.** `git cat-file --batch` answers many
objects from one process. The same 5585 objects, read that way, took
**1.13 s** — and the answers were compared object by object against the
one-at-a-time read: **5585 same, 0 different**.

**What the tool does now.** The blobs are read in **chunks** of about
16 MiB, and the chunk size is bounded so that the raw output of one read
is bounded however large the history is. One read of all 5585 would hold
the history's content **twice** — once as the output git wrote and once
as the objects the caller keeps — so the chunking is what keeps the peak
where it was. On this history the read is **fourteen processes**: one that
measures the objects and **thirteen** that read them, against **5585**.

| shape | derivation | peak working set | rules |
|---|---|---|---|
| one process per blob (before) | **190.2 s** | 249.9 MiB | 115 |
| the chunked batch read (after) | **21.3 s** | 248.9 MiB | 115 |

The three runs of the batched shape: **21.3 s, 25.2 s, 19.8 s** — **8.9
times** faster than the one-process-per-blob shape measured on the same
base.

**The rules did not change, and that is checked by the numbers and not by
assertion.** The derived rules were fingerprinted — a hash over the path,
the removed text and the added text of every rule — once per shape:
**`d6263d6fc913a51a72af2c6b224c8817492d540f500cdcc23091b14df165c8af`**
both times. The counts did not change either: **115 rules, 31 redaction
commits, 25 paths, 45 hunks the registry declined to call a withdrawal**.

**And the two shapes agree object by object.** The same 5585 objects were
read both ways and compared: **5585 same, 0 different**.

**These are the numbers on the base this tree now carries.** The first
measurement of this change was on `main` at `9fc17eda`, where the tool
refused and the derived rules were **116** (§6a). The base has moved —
the fix that stopped the refusal is now in the tree — so the rules are
**115** and the fingerprint is a different one. **The claim does not
change with it**: the two *shapes of the read* derive the same rules,
and the claim is about the shapes.

**The answer is checked against the question.** A batch read that
**missed** an object would make the tool faster still, and would derive
its rules from a blob it never read — a tool that is fast because it reads
less. So the reader counts what it answered against what it was asked
for, and a shortfall is a **refusal**. `git cat-file --batch` answers an
object it does not have with `<name> missing` — two fields, no size, no
content — and a reader that counted fields and moved on would drop it
silently. **That is what the mutation removes**, and the witness goes red
without it (§6).

**The two new arms need no `git filter-repo`.** They drive the tool's
reader against the fixture's own blobs, so they run on a runner that
does not have it — where the seven rewrite arms are skipped. So a runner
without the tool still checks the property the batch read has to hold.

## 4. What it costs

Measured on 2026-11-29, on this machine, `main` at `3fcaeaac` (1876
commits, 395 merges, 1119 tracked files):

| step | cost |
|---|---|
| the rule derivation over the whole history | **159.7 s** |
| the exposure measurement | 4.1 s |
| the cost measurement (commits, merges, tree) | 0.1 s |
| **one whole run over the fixture** (7 commits, 1 merge) | **2.7 s** |

The derivation is the cost that scales: it walks the history once and reads
the blobs the redaction commits touch. A rewrite of `main` itself adds the
`git filter-repo` run and the message passes on top, and those are the
window's numbers — 1863 commits re-hashed.

**Re-measured on 2026-11-30**, on the base this tree now carries
(1882 commits), after the batch read (§3a): the derivation over the whole
history is **21.3 s** where it was **190.2 s** on the same base before the
change. The peak working set did not move: **248.9 MiB** against
**249.9 MiB**.

**The witness's cost is one run per arm.** The witness file runs the tool
**once per arm**, against a fixture of seven commits. Measured at
**26.5 s** for the whole file on this machine (ten arms), with the
per-arm breakdown:

| arm | seconds |
|---|---|
| the whole job, exposure zero | 4.09 |
| the message is corrected | 3.46 |
| a blob citation is left alone | 3.45 |
| the citation is re-pointed | 3.38 |
| an unresolvable citation is left alone | 3.36 |
| the tree's rule is measured with | 3.32 |
| no name is printed | 3.24 |
| the tree's registry must be read | 1.28 |
| the tree's rule must be loaded | 1.08 |
| the missing filter-repo is refused | 0.09 |

**The two arms added on 2026-11-30** cost **3.2 s** between them: the
batch read answered every object it was asked about, and the batch read
refused when it could not. Neither runs the whole tool — they drive the
tool's reader against the fixture — so they are cheaper than an arm that
rewrites a history.

**The fixture is a fixture.** The witness does not rewrite this
repository's own history: a witness that did would cost minutes a run and
would leave the tree dirty. The fixture keeps the test cheap and keeps the
tool honest, because the tool has to work on a history it has never seen.

## 5. The order in which it may be run

**The rewrite re-hashes every commit after the leaked one.** So:

1. **Any open pull request based on the history the rewrite touches is
   invalidated.** A pull request whose base is the rewritten `main` shows
   conflicted, and its head is a commit the rewrite moved. The owner must
   close and reopen it against the rewritten `main`, or rebase it.
2. **The push is the owner's.** This tool does not push, does not open a
   pull request, and does not start a CI run. It leaves a mirror and a
   report; what happens next is the owner's decision.
3. **The rewrite must be built on the tree that is to become `main`** —
   the local `main` tip, not `origin/main`, if the local tip carries
   commits the remote does not. Rewriting the remote would drop them.
4. **The scratch directory must be outside the repository.** The rewrite
   runs in a fresh mirror, and a scratch inside the checkout would make
   the rewrite depend on the tree it rewrites.

The command:

```
python scripts/rewrite_history.py --source <repo> --ref <ref> \
    --work <scratch-dir> [--tree <tree>] [--out <report.json>]
```

`--tree` is the tree the rules and the name-shape rule are read from; it
defaults to the repository the script lives in.

**The tool needs `git filter-repo`, and the tree does not depend on it.**
`git filter-repo` rewrites a repository, and this repository is a product,
so the tool is not a declared dependency — `pyproject.toml` does not list
it and the lockfile does not carry it. The tool checks for it and refuses
with the install line if it is absent, rather than failing halfway through
a rewrite with a traceback from a module that is not there.

**What that means for CI.** The CI runners do **not** have it: `uv sync
--frozen` installs the declared dependencies and nothing else. So on a
runner without it, the seven arms that drive a rewrite are **skipped** —
visibly, with the reason — and the three arms that do not need it (the two
tree refusals and the missing-tool refusal) still run. **Measured** by
simulating an interpreter without `git_filter_repo`: **2 passed, 7
skipped**.

**That is weaker than it should be, and this record says so rather than
leaving it implied.** An arm that only runs on a developer's machine is an
arm CI never checks. The two options are: add `git-filter-repo` to the
`dev` dependency group and re-lock, so the whole witness runs on the
runner; or accept the skip and let the refusals carry the load there. **The
first option is the right one**, and it is the integrating session's call
because it touches the lockfile.

## 6. What the witness holds, and what the mutations showed

`tests/test_history_rewrite.py` holds seventeen arms. Each was checked by a
mutation applied to the tool, and each mutation's result is recorded here
because **a witness that has not been mutation-checked is a claim**.

| arm | mutation | result |
|---|---|---|
| the whole job, exposure zero | the rules are not applied at all | **red** |
| the whole job, exposure zero | `--prune-empty always --prune-degenerate always` — commits dropped, the merge lost | **red** — and the tool *refused* rather than reported a success |
| the citation is re-pointed | the replacement is the old token | **red** |
| the message is corrected | the pass's fixes are emptied | **red** |
| an unresolvable citation is left alone | an unresolvable token is given the first moved id | **red** |
| a blob citation is left alone | the blob and tree case is skipped | **red** |
| a file nobody mentioned comes back byte for byte | the documents are read through a text pipe and every document is written back | **red** — the licence text the history held with 37 bytes came back with 34 |
| the re-point changes the id and nothing else | the same | **red** — the document's line breaks went with it |
| the tree's rule must be loaded | the rule module is not executed | **red** |
| the tree's registry must be read | the registry path is wrong | **red** |
| the missing filter-repo is refused | the check is skipped | **red** |
| no name is printed | the tool prints the name | **red** |
| the batch read answers every object | the reader's answer is keyed by what came back rather than by what was asked for | **red** — the answer no longer held the objects that were asked for |
| a missed object is refused | **the count of what was answered against what was asked is removed** | **red** — *"the batch read answered fewer objects than it was asked for and did not refuse; a tool that is fast because it reads less is not a tool that is fast"* |

**Two of these arms found a defect in the tool on 2026-11-30, and the
defect was in the bytes rather than in the names.** The delivery pull
request's shell checks were red: the tree keeps its licence texts byte for
byte as their upstream sources published them, and the rewrite had
normalised their line endings — so the upstream hashes the tree records
stopped matching the files, and the record said one thing while the file
said another.

The cause was two things. The re-point read every document through a
**text pipe**, and a text pipe applies universal newlines, so a document
the history held with CRLF arrived with LF; and it wrote **every**
document back, changed or not, so the normalised bytes went into the
history in a commit called `Re-point the citations`. **Measured on a
fixture:** the licence text the history held with 37 bytes came back with
34, and the commit that did it was named.

The fix is that the documents are read as **bytes** and decoded, so the
line breaks survive, and that only a document the re-point **changed** is
written back — a document with no citation to move is not part of that
commit. The commit stages the documents it re-points rather than the
worktree, because the worktree is a checkout and a checkout is not the
history.

**The last mutation is the one that gives the batch read its meaning.**
The batch read made the derivation **8.9 times faster** (190.2 s →
21.3 s), and a reader that *misses* an object would make it faster still:
`git cat-file --batch` answers an object it does not have with
`<name> missing` — two fields, no size, no content — and a reader that
counted fields and moved on would drop it and answer less while looking
successful. The mutation removes the count that compares what was
answered against what was asked, and the arm goes red with that sentence.

**Two of the nine mutations were wrong the first time, and the measurement
showed it.** The first attempt at the "no name is printed" arm mutated the
tool to print the name, and the arm **stayed green**. The reason was the
encoding: the tool wrote the name in the host's code page (cp936), the
parent decoded it as UTF-8, and the comparison found nothing — **because
it could not read the output**. That is the green report nobody questions.
The tool now reconfigures its own streams to UTF-8, the witness runs it
with `python_child_environment()`, and the arm bites.

The second was the message arm: it stayed green under the mutation because
the fixture's forward citation was in a **file** rather than in a
**commit message**, so the message pass had nothing to do and the arm was
measuring a fixture that never exercised the mechanism. The arm now asserts
that the pass **ran** (`message passes 1`) before it asserts what the pass
did.

**A third finding was a defect in the tool, not in the witness.** The
first run of the tool against the fixture reported a commit count of 6 → 5:
the redaction commit changed no file after the rewrite, and `git
filter-repo`'s default `--prune-empty auto` **pruned it**. A pruned commit
cannot be re-pointed to — a document naming it would name nothing — so the
tool now rewrites with `--prune-empty never` and **refuses** a map that
contains a deleted commit. The count is now 7 → 7.

**A fourth finding was a defect found by reading the code, on
2026-11-30.** The derivation's second loop unpacked the entry's own status
into `_status` and then tested **`status`** — a variable left over from
the *first* loop. On this history the leaked value is `A`, so no deleted
entry was skipped and **the rules were unchanged**: the derivation was run
both ways and the fingerprints were the same. The defect is fixed, and
the record says so because **a fix that changes nothing is still a fix**,
and the measurement that shows it changes nothing is what says that.

**And the fix this branch sits on top of changed the rules**, so the
fingerprint on the base this tree now carries is
`d6263d6fc913a51a72af2c6b224c8817492d540f500cdcc23091b14df165c8af`
rather than the one measured on `9fc17eda`. **That is the base's change,
not this one's** — and §3a measures the two read shapes against **the
same** base, which is the only comparison the claim rests on.

## 6a. What the whole tool does on this repository's own history

**On the base this section was first written against, the tool refused —
and the batch read was not the reason.** On 2026-11-30 the whole tool was
run over `main` at `9fc17eda` — 1882 commits — twice: once with the tool
as it was at `9fc17eda` and once with the batch read. **Both refused,
with the same sentence and the same two tree ids**:

```
REFUSED: the rewrite changed the tree at the tip
(b6a5e9905e4eef8f11fa479d3afcda1a58693098
 -> 84529b4b928d672b97926c1ee853ecd5e68c1a74)
```

| whole run over `main` at `9fc17eda` | wall clock |
|---|---|
| the tool as it was at `9fc17eda` | **632.8 s** |
| the tool with the batch read | **436.1 s**, and **471.2 s** on a second run |

**So the refusal was a property of the history, and the batch read only
made the tool reach it faster.** That was the finding at the time.

**The refusal has since been fixed, and this section has been
re-measured on the base that carries the fix.** The cause was measured
too: a rule derived from one commit's diff was applied to **every** blob
of its path, and a blob that holds none of the withdrawn material is a
version the rule does not describe — a later revision of the same
document, which the tree kept. On `9fc17eda` the rules changed **one**
file at the tip, `docs/plans/LC-P2-11-task-breakdown.md`
(**20842 → 20936 characters**): of the 18 rules on that path, **12** had
their removed text present in the tip's blob — as a **substring**, not a
whole line, and **not name-shaped** (strict 0, wide 0). The text had
been **put back after the redaction removed it**. **That was the
diagnosis, and it was the same one the fix reached.**

**The fix** — every rule carries the **runs** its hunk withdrew, and
applies only to a blob holding one of them — is in the tree, and it is
watched by `test_the_tool_leaves_a_later_revision_of_a_document_alone`.
**Measured on the rebased base: the rules change 0 files at the tip**,
and the derived rules are **115** rather than 116 — the rule that
removed no material is no longer made.

**And with that fix the whole tool now completes on this history.** Run
over `main` on the rebased base, the tool **exits 0** and reports:

| shape | before | after |
|---|---|---|
| the tip tree | `b6a5e990…` | **identical** (`b6a5e990…`) |
| commits | 1882 | **1882** |
| merges | 395 | **395** |
| rules | — | **115** |
| blobs rewritten | — | **165** |
| message passes | — | **3** |
| citations re-pointed | — | **1661** (496 unresolved, 35 blob/tree) |
| exposure, strict | 13 runs in 2 files | **0 runs in 0 files** |
| exposure, wide | 17 runs in 4 files | **0 runs in 0 files** |

**The wall clock for that whole run is 450.1 s** — of which the
derivation is 21.3 s. **That is the shape of the result the batch read
makes possible**: the reading was the largest single cost before it, and
now the largest costs are `git filter-repo`'s own work.

**What this means for the batch read.** Nothing: the batch read is
orthogonal to the rule's reach. What changed between the two bases is
**the rules themselves**, so the fingerprint changed with them:

| base | rules | fingerprint (sha256 over path + removed + added) |
|---|---|---|
| `9fc17eda` | 116 | `92b51842e336fb5a192b7c1f7b3f469742e40ce62a897982a38be7ebe52c9b17` |
| the rebased base | **115** | `d6263d6fc913a51a72af2c6b224c8817492d540f500cdcc23091b14df165c8af` |

**The claim the batch read makes is about the two shapes of the same
read, not about the rules.** Measured on the rebased base, both shapes
derive the **same** rules and the same fingerprint:

| shape | derivation | peak working set | rules | fingerprint |
|---|---|---|---|---|
| one process per blob | **190.2 s** | 249.9 MiB | 115 | `d6263d6f…` |
| the chunked batch read | **21.3 s** | 248.9 MiB | 115 | `d6263d6f…` |

**Where the whole run's time goes, measured.** Each phase of a run over
`main`, timed on this machine:

| phase | seconds |
|---|---|
| the cost measurement | 0.1 |
| the exposure measurement, before | 5.6 |
| **the derivation** | **22.0** |
| the rewrite (`git filter-repo` over 1882 commits) | 158.1 |
| the message passes (3 of them) | 232.3 |
| the exposure measurement, after | 6.2 |

**The derivation was 190.2 s before the batch read, so the read was the
larger half of what the tool did and is now the smallest.** What costs
the run is `git filter-repo`'s own work: **the rewrite** (158.1 s) and
**the message passes** (232.3 s) — and a message pass is not a scan, it
is **another full rewrite** over 1882 commits, three of them, each one
re-hashing what the last one wrote. **Those are the next thing this tool
would have to read in batches**, and nothing in this change touches them.

## 7. What the integrating session has to do

- **Register the witness** in `tests/evaluation/manifest.py` and in
  `.github/ci-shards.json`. The class is `REPOSITORY_CLASS` and the clause
  is `repository-gate`, the same as `tests/test_record_citations.py` and
  `tests/test_scaffolding.py`: this file watches the repository's own
  tools, not the product. **Until it is registered, two gates are red**:
  `test_every_test_file_is_in_exactly_one_shard` and
  `test_the_recorded_costs_cover_every_test_file`. Both name the file
  and say that CI never runs it.
- **Decide about `git-filter-repo`** — add it to the `dev` dependency group
  and re-lock, or accept that seven of the twelve arms are skipped on the
  runner. §5 says why the first option is the right one.
- **Re-measure the shard costs** if the shard file records them at a
  revision that this commit moved. The witness measured at **26.5 s** on
  this machine; the shard costs are the runner's numbers, and
  `python .github/remeasure_shards.py <run-id>` is what renews them.
- **Read §6a before running the tool on `main`.** On the base this tree
  carried when §6a was written, the tool **refused**; the fix that stopped
  the refusal is now in the tree, so the run **completes** — **450.1 s**,
  exit 0, the tip tree identical and the exposure zero. §6a says what the
  run measures, so nobody measures it twice.
- **The push is still the owner's.** The tool leaves a mirror and a
  report; §5 says what the owner has to decide.
- **Nothing else.** The tool changes no product behaviour: `src/` is not
  touched, and no branch is rewritten.

## 8. The honest boundary

- **The tool derives rules from a registry.** A tree that withdrew material
  without leaving a redaction commit — one whose diff removes a run and
  adds another run the registry does not hold — is a case the tool does not
  admit, and it is counted and reported rather than guessed at.
- **The tool does not judge a blob or a tree citation.** It counts them.
  A document that names one of those has to be changed by a reader.
- **The tool does not push.** §5 says what the owner has to decide, and
  §2 says what the tool measured. The gap between them is the owner's,
  and it is not a gap the tool closes on its own.
- **The rule's reach is now bounded, and the bound is the fix's own.**
  Every rule carries the **runs** its hunk withdrew, and it applies only to
  a blob holding one of them — so a rule derived from one revision of a
  document does not rewrite another revision of the same document. **That
  is what stopped the refusal §6a records**: on `9fc17eda` the rules
  changed one file at the tip, and on this base **they change none**.
- **A rule still cannot tell an undone rule from a restored one.** The
  bound is the *material* the rule withdrew, not the *revision* it came
  from: a blob that carries the withdrawn material again — because a later
  commit restored it — still matches. **On this history that does not
  happen**, and the tip's exposure is unchanged, but the tool has no way to
  say "this text came back, so the rule should not apply to this version".
  **Deciding that is a judgement about what the tree meant**, and the tool
  refuses rather than makes it.
