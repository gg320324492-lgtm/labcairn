# The re-measurement measures the tree it is named — 2026-12-02

**What was asked.** `.github/remeasure_shards.py` derived every path it uses
from `Path(__file__)`: `REPO_ROOT = Path(__file__).resolve().parent.parent`,
and `SHARD_FILE` and `TESTS` below it. A tool run from a checkout therefore
always measured the tree it *lived in*, never the tree the measurement was
*about* — and when the two differ, the table it writes names the wrong tree's
files.

**What was measured.** The tree's own R7
(`docs/plans/next-batch-working-agreement-2026-11-30.md`, line 333): *"A
number about the tree is measured in an environment the tree declares."* The
tool violated the second half of that sentence silently: it measured in the
environment the *tool* declared, which is the tree the tool happens to be
copied into. Every witness stayed green while it did, because each of them
says only that every file in the table has a cost — none says that every
file in the table is in the tree the costs are about.

## The incident

On 2026-12-02 the tool was run from an independent worktree
(`E:\labcairn-local\tmp\wt-fix` — **that directory is not on disk as of
2026-12-03; the worktree was removed when its work landed**) while the
measurement was about the main
tree. Because `REPO_ROOT` came from `__file__`, the file list came out of the
worktree, and the table that was written named the **main** tree's files:
files the worktree did not hold, with costs no runner had produced for them.
The damage was quiet and structural — a file in the table that no CI runner
had ever tested, sitting in a table that the balance witness reads as
authoritative. This is the same class of accident as the one
`docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md`
records: a tool measured a tree other than the one it was asked about, and
the tree's own checks could not see it.

## What changed

| Surface | Change |
|---|---|
| `.github/remeasure_shards.py` | `REPO_ROOT`, `SHARD_FILE`, `TESTS` are no longer module constants; `resolve_paths(tree)` derives all three from the named tree; a new `--tree` argument names it; the default (no argument) keeps the tool's own tree |
| `tests/test_ci_shard_coverage.py` | three witnesses: the named-tree measurement, the default's survival, and the refusal of a tree that cannot carry one |
| this record | the measurement, the defect's shape, and what each witness holds |

**Why the argument is `--tree` and not another spelling of `--repo`.**
`--repo` already answers a different question — *which repository on GitHub*
the logs are fetched from (`gg320324492-lgtm/labcairn`). The new argument
answers *which tree on disk* the costs are about. Reusing `--repo` for both
would make one flag mean two things, and a flag that means two things is a
flag that means neither. `--tree` also matches the working agreement's own
vocabulary: R7 speaks of the tree the number is about.

**What follows the named tree.** Not only the test file list: the shard file
is read from and written to the named tree, the fast files' weights are read
from its `tests/`, the drift check's `git -C` runs in it, and the partition
rebuild is invoked from it. A `--tree` that moved only the file list would
have left the write landing in the tool's own tree — the same defect one
layer down.

**The default is kept.** With no argument the tool measures the tree it is
run from, byte for byte the behaviour it had before, because the argument
exists for the case where the two trees differ, not for the case where they
are one.

## What each witness holds

* `test_a_remeasurement_named_another_tree_measures_that_tree_only` — the
  defect's shape, held. The tool is copied into tree A (alpha, beta, gamma,
  delta); tree B, named through `--tree`, holds alpha, beta and two files A
  does not have. The log names alpha and beta only. The witness demands
  that B's table carries exactly B's files, that the file the log never
  named shares the residual rather than sitting at zero, that A's files
  never reach B's table, and that A's own table did not move. Under the
  mutation that restores the defect (always the tool's own tree), this
  witness goes red.
* `test_a_remeasurement_with_no_tree_keeps_measuring_its_own` — the default.
  No `--tree`, and the tool measures its own tree's four files. This is the
  witness that would catch a fix that changed the default's behaviour.
* `test_a_remeasurement_refuses_a_tree_that_is_not_one` — a `--tree` naming a
  directory without `tests/` is refused with the path in the message, and
  nothing is written. A tree with no file list would otherwise write a table
  of nothing — the same zeros the "still running" refusal exists for.

**The mutation check.** The defect was re-applied as a mutation (the tool
ignoring its `--tree` and always using its own tree) and the witnesses were
re-run: the named-tree witness and the refusal witness went red; the default
witness stayed green, which is the correct reading — the mutation restores
the old behaviour for named trees and leaves the default alone. The tool was
restored and all three went green again.

## The second accident, and where it is recorded

**What happened.** The fix was finished and verified in the main checkout's
working tree, uncommitted. Another session, syncing `main` with a
`git reset --hard origin/main`, ran that reset **in the same checkout**, and
the uncommitted changes — the tool, the witnesses — were gone. The record's
first draft survived only because it was untracked; the tracked edits did
not.

**The general lesson lives in the incident record, not here.** The
accident is one of a family the tree already records: a window's routine
command destroying another window's work. `docs/acceptance/`
`the-published-history-carried-three-defects-2026-12-01.md` §7 carries it
with the rule's full statement, so it is not restated twice here — two
records each carrying the same rule is two places a future edit can drift
apart.

**What the redo changed, which is this record's own fact.** The work was
redone in a worktree of its own (`E:\labcairn-local\tmp\wt-named-tree` —
**that directory is not on disk as of 2026-12-03; the worktree was removed
when its work landed** — branch `feature/remeasure-named-tree`, cut from
`origin/main` at `e5c7ab08`),
and committed there — branch `feature/remeasure-named-tree`, commit
`99291c51` after the merge's rebase. Every number in this record was
re-measured on that tree, not carried forward from the lost one.

## Final status sentence

**The re-measurement tool can now be told which tree a measurement is about,
every path it uses follows that tree, and the default behaviour is unchanged;
the witness that holds the defect's shape fails under the mutation that
restores it. The costs still come from a runner's log — nothing in this change
touches where the numbers come from, only which tree's files they are
attributed to.**
