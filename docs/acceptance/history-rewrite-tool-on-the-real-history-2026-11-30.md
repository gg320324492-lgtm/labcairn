# The history rewrite, run on the real history

**Window:** this one. **Branch:** `claude/silly-dhawan-afc499`.
**Date:** 2026-11-30. **Nothing pushed, no pull request, no CI run.**

## 0. The answer in one paragraph

The tool was run against the real history for the first time, and it
**refused**, three times over. Each refusal was the tree's own check
catching a defect in the tool: the rewrite changed the tree at the tip; the
abbreviated citations were left stale; and the tree's own witnesses went red
against the result. All three are fixed here, each with a witness arm that
fails without its fix. With the fixes the tool completes against the real
history, and the branch it leaves is the rewritten history: the tree at the
tip **identical**, the exposure **zero** by the tree's own rule, the merges
**kept**, the citations **re-pointed**. **Three of the tree's five witnesses
are still red**, and §6 says which, and why, and who owns each. **The push
is the owner's**; §7 says what it would do.

**The ids this record names.** A forty-character id is judged by
`tests/test_record_citations.py` in **every** checkout, and the ids the
rewrite replaced name objects the rewritten tree does not hold. So the ids
that are gone are named by their first eight characters, and the ids that
remain are named in full.

## 1. What was run

The command the tree's own record names:

```
python scripts/rewrite_history.py --source . --ref claude/silly-dhawan-afc499 \
    --work <scratch> --out <report.json>
```

**The source.** The local `main` as it stood, plus the tool, plus the three
fixes of §3. The tip the run was against is now
`bd93f5efc562fc84c0067e1ea4dce8c9f3941f42` in the rewritten history; the
re-pointing commit the tool puts on top is
`985d58a745d515e852a5892dca61f31062362c3d`.

**The interpreter.** The tool drives `git filter-repo` as `python -m
git_filter_repo`, so the interpreter that runs the script has to have it
importable. The project's own virtualenv does not — the tree does not depend
on it, because the tool is not a product dependency — so the run used the
interpreter that has it. That is the tree's own rule: the tool refuses to
start without it, and says how to install it.

**The cost.** The rule derivation is the slow part: it walks every changed
path of every commit and reads the blobs. **Measured on this machine on
2026-11-30, a run takes about 25 minutes**, most of it in that derivation.

## 2. The first refusal: the rewrite changed the tree at the tip

**The tool refused, and said why:**

> REFUSED: the rewrite changed the tree at the tip (5aff172e -> 91d8fb07);
> a rewrite of the history must leave the tree alone, so the result is not
> reported as a success

Both ids are abbreviated, because the trees they name are gone from the
rewritten history and a forty-character id is judged in every checkout
(§0).

**The tree's check was right, and the tool was wrong.** Two causes, and
each is load-bearing on its own.

### 2.1 A rule that removes no material was a rule

A redaction commit that withdrew a name and also restructured the document
around it leaves a hunk that carries more than the withdrawal: the lines the
restructuring took with it, and the blank line between the two parts of a
table. The tool turned every line of that hunk into a rule — and the blank
line became a rule whose removed text is **the line break itself**. The
application replaces *every* occurrence of a rule's removed text, so that
rule took **every line break in the document with it**.

**Measured on `main` at 6fd6105b:** the tool rewrote **170** blobs, of which
**8** were collapsed onto a single line. One of the eight is the document at
the tip, and its **373 lines became one**.

### 2.2 A rule was applied to versions it does not describe

A rule derived from one commit's diff was applied to **every** blob of the
path. A blob that holds none of the withdrawn material is a version the rule
does not describe — a later revision of the same document, which the tree
kept — and rewriting it changed content the tree never withdrew. **That is
what moved the tree at the tip**, and it is why the tool refused.

## 3. The three fixes, and the arms that hold them

| the defect | the fix | the arm | the mutation that fails it |
|---|---|---|---|
| a rule that removes no material | the derivation declines to make a rule out of a removal that carries no material | `test_the_tool_leaves_a_later_revision_of_a_document_alone` | the document at the tip loses every line break: **8 became 0** |
| a rule applied to versions it does not describe | every rule carries the runs its hunk withdrew, and applies only to a blob holding one of them | the same arm | the tool **refuses** again |
| an abbreviated citation judged to name nothing | the answer from `git cat-file --batch-check` is read in the order the tokens were asked in and keyed by the token | `test_the_tool_re_points_an_abbreviated_citation` | the document still cites the commit the rewrite moved, by the abbreviation it had |

**The third defect was found by the tree's own witnesses, not by the tool.**
`git cat-file --batch-check` answers with the object's **full** id, so an
answer keyed by what the token resolved to holds no entry for the token the
document wrote. Every abbreviated citation was therefore counted unresolved
and left alone, and the document still named the commit the rewrite moved.
**Measured on `main` at 6fd6105b:** with the answer keyed by its full id the
tool re-pointed **454** citations and left **1632** unresolved, and
`tests/test_record_citations.py` went red on the status board's
abbreviations. With the answer keyed by the token the tool re-pointed
**1664** and left **496**.

**The witness is green at twelve arms** — the tool's ten, plus the two
above. **The tree's own ledger, run across the rewrite, reports `LOST --
none`**: every test function that existed before still exists, and the two
new arms are the only additions.

## 4. The measurements, side by side

The left column is the session's improvisation, measured on 2026-11-29
against `main` at d5ff1169 and recorded in
`LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md` on the branch
`claude/cool-stonebraker-d9225f`. The right column is the tool, measured
on 2026-11-30 against the tip this window's branch carried.

**Both columns were measured on a tip that is not the published one.** The
rewrite has since been published, and the later work was moved onto the
rewritten lineage after these figures were read. **A figure about one
commit does not carry to another** unless the bytes it depends on did not
change, and the tip changed. The record written on 2026-12-01 —
`LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md`, which replaced the
one the left column was measured into — states where these figures came
from, that **the line published was run 1, the delivery line**, and that
the left column **cannot be re-measured**: the branch that carried the
improvisation was deleted when its work landed, and a figure that cannot be
reproduced is a figure that cannot be checked.

| | the improvisation | the tool |
|---|---|---|
| **commits in → out** | 1869 → 1869 | **1883 → 1883** |
| **commits re-hashed** | 1863 | **1883** |
| **merges kept** | 395 → 395 | **395 → 395** |
| **the tree at the tip** | identical | **identical** — the same tree before and after (§7) |
| **exposure, strict** | 13 runs in 2 files → **0 in 0** | 13 runs in 2 files → **0 in 0** |
| **exposure, wide** | 17 runs in 4 files → **0 in 0** | 17 runs in 4 files → **0 in 0** |
| **redaction commits** | 31 | **31** |
| **paths the rules cover** | 25 | **25** |
| **blobs rewritten** | 152 | **165** |
| **citations re-pointed** | 1578 in 209 files | **1664** |
| **citations left unresolved** | — | **496** |
| **citations naming a blob or a tree** | 634 re-pointed | **35 counted, none re-pointed** |
| **citations naming nothing, measured from outside** | **102 of 732** | **121 of 764** |
| **the tree's five witnesses** | all five pass | **three red** — §6 |

**The exposure measures agree exactly**, and they are the tree's own rule
loaded from `tests/test_chinese_run_classes.py`, not a copy of it.

**The two rewrites are not the same history.** The tool's rewrite of
`main`'s 1869 commits and the improvisation's rewrite of the same 1869
commits have **1869 ids each and none in common**: the tool's rules are
coarser than the improvisation's per-blob map, so the trees differ, and the
commits differ with them. Both reach zero exposure, and both keep the
merges, and both leave the tree at the tip alone — but a reader who compares
the two branches must compare them by content, not by id.

## 5. What the tool does that the improvisation did not, and what it does not do

**The tool does what the improvisation could not.**

- **It derives the rules** from the tree's own redaction commits, so it
  carries no knowledge of what was withdrawn. The improvisation's map was a
  file outside the repository, in a shared notes folder.
- **It loads the tree's own name-shape rule** rather than re-typing it, so
  the number it prints is the tree's number and not a copy's.
- **It refuses.** A tree change at the tip, a dropped merge, a dropped
  commit, an unresolvable citation, a self-referential citation, a missing
  `git filter-repo` — each is a refusal with the reason and the numbers.
  The improvisation had no such check; **it is the tool's own tree check
  that found §2.**
- **It prints no name.** Its own output carries none, and the fixture's
  example is built from code points so the tree spends none of the budget it
  protects.
- **It is one command**, and it is in the tree.

**The tool does not do what the improvisation did.**

- **It does not write a record, and it does not create a branch.** It leaves
  a mirror and a report; the branch is made by hand, from the mirror.
- **It does not re-point a citation that names a blob or a tree.** It counts
  them — **35** — and leaves them, because a document that names a blob has
  to be *changed* rather than re-pointed, and that is a reader's decision.
  **The improvisation re-pointed 634 such citations.** This is the one
  place where the tool is behind the improvisation, and §6 says what it
  costs.
- **It does not re-point an id it cannot see.** Its citation shapes are the
  tree's own three — a code span, this repository's URL, a bare full id —
  and a **short** id in a source file's own string literal is none of the
  three. §6 says what that costs.

## 6. The three witnesses that are red, and who owns each

**All three are the rewrite's doing**: the same tree, before the rewrite,
passes them — **65 passed**.

| witness | what it says | who owns the fix |
|---|---|---|
| `test_record_citations.py` — **18 citations name something this repository does not have** | Four are a **tree** id and fourteen are **blob** ids. The tool counts blob and tree citations and deliberately leaves them (§5), and this witness judges every forty-character id in every checkout. **One of the fourteen is the purge request's own list of the name-bearing objects the purge must remove** — and those ids *must not* be re-pointed, because a re-point would point the request at the clean objects and leave the name-bearing ones in place. | The purge request's record must **declare its ids gone**, which is the mechanism this witness already offers. That file is another window's. |
| `test_ci_shard_coverage.py` — **the five-shard claim is not exempted** | The witness compares an id in `.github/CI.md` with a **seven-character literal in the witness's own source**. The re-pointing rewrites the document's id; the literal is invisible to the tool's citation shapes, so the two stop agreeing. | The witness's own file. The structural fix is for the witness to read the revision from the document rather than to carry it as a literal — a value that can change is re-measured, not carried forward. |
| `test_ci_shard_coverage.py` — **CLAUDE.md's six-shard sentence names no revision the six shards were measured in** | The same shape, on `CLAUDE.md` and the six-shard matrix. | The same file. |

**So the tool's re-pointing is complete for the citations the tree's own
citation rules judge, and incomplete for the two shapes they do not: a
blob or a tree, and a short literal in a source file.** The first is a
deliberate refusal; the second is a blind spot. Both are findings about the
tool, and neither is a change this window made.

## 7. The gate, and what the push would do

**The gate, read from GitHub on 2026-11-30.** `origin/main` is still
`a0b4bbe6` — the tip it was before the rewrite began — and the local `main`
is **143 commits** ahead of it. Two pull requests are open: **#225**
(head `claude/delivery-phase5`) and **#226** (head `claude/batch-22-cards`).
Both heads are ancestors of the local `main`, so the delivery is in the tree
in substance and not in form.

**What the push needs, which this record did not say.** The branch is
protected and it **requires status checks**, and GitHub applies that
requirement to a force-push as well: the seventeen checks must be present
**on the commit being pushed**. A rewritten tip has never run CI — the
workflow's push trigger runs on `main` only, and a `pull_request` run
reports against the merge commit, not the head — so the check-run and the
push each wait for the other. **The remedy is to drop the required checks
while the push happens and restore them after**; the tip that was pushed
was measured on a runner before the push, by the tree's own command
(`scripts/verify_publish.py`), and its five verdicts were PASS.

**What the push would be.** A **force-push of this branch to `main`**,
replacing the 1883 commits of the rewritten history with the 143-commit
advance the local `main` now carries. It is a force-push to a protected
branch, and **it is the owner's**.

**What it would replace, exactly.** The rewritten history holds **1883**
commits and **395** merges; the tip's `^{tree}` is
`9fb664dd7be29d462bc1463510972ca5d1307657` before the rewrite and the same
after it; the re-pointing commit `985d58a745d515e852a5892dca61f31062362c3d`
sits on top of it.

**What the push would break.** Any open pull request based on the history
this rewrote is invalidated: **#225 and #226 must be closed and reopened**
against the rewritten `main`, or they show conflicted. And any branch that
carries commits made against the *old* history has to be rebased onto the
rewritten one, which re-points its citations a second time.

**And the base is a value that changes.** The local `main` moved six commits
while this window was working — the tool itself was merged into it, and the
witnesses were registered. The run measured `main` as it stood at
**9ef5e55f**. **If `main` moves again, the run has to be made again**: the
project's own rule is that a value that can change is re-measured, not
carried forward.

## 8. What the integrating session has to do

1. **Take this branch's two files.** `scripts/rewrite_history.py` and
   `tests/test_history_rewrite.py` carry the three fixes of §3, and this
   window's branch carries the tool that the other window's branch
   contributed.
2. **Register the two new arms** if the shard file does not already carry
   `tests/test_history_rewrite.py`, and re-measure the shard costs — the
   witness file changed, and the project's own rule says a value that can
   change is re-measured.
3. **Give the tool's own record two lines.** `docs/acceptance/history-rewrite-tool-2026-11-29.md`
   says that each rule is applied to **every** history blob of that path
   (§2, step 1) — that is no longer true, and the sentence has to say the
   rule applies to the blobs that carry what it withdraws. It also records
   the derivation's counts, and **115 rules** is the number now, not 116.
4. **Decide the blob-and-tree citations** (§6). The tool refuses to re-point
   them; the tree's citation witness does not accept the refusal. The purge
   request's own ids must not be re-pointed, so the declaration is the way.
5. **Do not push.** The push is the owner's, and it is a force-push to a
   protected branch.
