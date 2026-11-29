# The history rewrite, as a tool

**Status:** the tool and its witness are in the tree.
**Date:** 2026-11-29.
**Branch:** `claude/goofy-cartwright-9d5f4d` (worktree `goofy-cartwright-9d5f4d`),
based on `main` at `d5ff1169`. Nothing pushed; no pull request; no CI run.
**Tool:** `scripts/rewrite_history.py`. **Witness:**
`tests/test_history_rewrite.py`. The witness is not registered in
`tests/evaluation/manifest.py` or `.github/ci-shards.json` — the
integrating session does that, and §7 says where it goes.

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
   `main` at `6fd6105b`: 31 redaction commits across 25 paths, 116 rules,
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
`main` at `6fd6105b` on 2026-11-29, the tool measured:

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

## 4. What it costs

Measured on 2026-11-29, on this machine, `main` at `6fd6105b` (1876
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

**The witness's cost is one run per arm.** The witness file runs the tool
**ten times**, one per arm, against a fixture of seven commits. Measured
at **26.5 s** for the whole file on this machine, with the per-arm
breakdown:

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

`tests/test_history_rewrite.py` holds ten arms. Each was checked by a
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
| the tree's rule must be loaded | the rule module is not executed | **red** |
| the tree's registry must be read | the registry path is wrong | **red** |
| the missing filter-repo is refused | the check is skipped | **red** |
| no name is printed | the tool prints the name | **red** |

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
  and re-lock, or accept that seven of the ten arms are skipped on the
  runner. §5 says why the first option is the right one.
- **Re-measure the shard costs** if the shard file records them at a
  revision that this commit moved. The witness measured at **26.5 s** on
  this machine; the shard costs are the runner's numbers, and
  `python .github/remeasure_shards.py <run-id>` is what renews them.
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
