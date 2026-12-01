# `main`'s own history, rewritten again: where the comparison tables' figures come from

**Window:** this one. **Date:** 2026-12-01.
**Status:** the rewritten history is on the host's `main`.

**The record this one replaces.** The tree carried a record of this event
written on 2026-11-29 (`LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md`
in the pre-rewrite history). It is **not in the published tree**, and
§4 says why. That record was the **left column** of the comparison table in
`history-rewrite-tool-on-the-real-history-2026-11-30.md` §4 — the
improvisation, measured on 2026-11-29 by hand, against `main` at
`d5ff1169ce6eee752e6b390d08da7c1a4c19f970`.

**This record says where the figures in those tables came from, and what
can still be checked.** It is the companion to
`LC-P4-PILOT-main-history-rewrite-2026-11-29.md`, which says what the
publish did.

## 0. The answer in one paragraph

**The right column of the comparison table is the tool's own run, and it is
in the published history** — the run whose commits are
`bd93f5efc562fc84c0067e1ea4dce8c9f3941f42` →
`985d58a745d515e852a5892dca61f31062362c3d` →
`ddcbaf5d`, all three ancestors of the published tip. **The left column
cannot be re-measured**, and that is a fact about the left column rather
than about the tables: the branch that carried the improvisation,
`claude/cool-stonebraker-d9225f`, was deleted when its work landed, and a
figure that cannot be reproduced is a figure that cannot be checked. **The
two runs did not agree**, and the tree said so before the push:
`publish-rehearsal-before-the-publish-2026-11-30.md` §1.3 measured the two
tips' trees and found them different, and the rehearsal's tip is not an
ancestor of the other. **The published history's own figures were measured
again on 2026-12-01**, after the push, and they are in the companion
record.

## 1. The two columns, and what each one is

| | the improvisation | the tool |
|---|---|---|
| **measured on** | 2026-11-29 | 2026-11-30 |
| **against** | `main` at `d5ff1169` | the tip the tool's branch carried |
| **recorded in** | `LC-P4-PILOT-main-history-rewrite-rerun-2026-11-29.md`, on the branch `claude/cool-stonebraker-d9225f` | `history-rewrite-tool-on-the-real-history-2026-11-30.md` |
| **that branch today** | **deleted** — its work landed | **in the published history** |

**The left column's branch is gone.** `git rev-parse
claude/cool-stonebraker-d9225f` names nothing in this tree, and the
figures it carried were read off a run that cannot be repeated. **The
anchor commit survives** — `d5ff1169ce6eee752e6b390d08da7c1a4c19f970`
is an object this tree still holds — but a commit is not a measurement: it
does not say how many commits the run re-hashed, because that number
belongs to the run, not to the commit.

**The right column's run is in the published history.** All three of its
commits are ancestors of the published tip, so a reader of the published
tree can walk the run and check the figures the table prints.

## 2. What the rehearsal found, and what it was right to conclude

**The rehearsal's finding was that the two runs did not agree.** It
measured the two tips' trees and found them different
(`a777b776^{tree}` against `8b22ec14^{tree}`), and it found the
rehearsal's tip `bd93f5ef` **not** an ancestor of `ccbadeca`. The old
record's §0 claimed the runs produced *"a history byte-identical to the
rehearsal's"* and named `ccbadeca` as *"the same commit the rehearsal
produced"*. **The trees say otherwise**, and the rehearsal's own rule —
the measurement wins over the record — settles it.

**Two roots, one line of one file.** The two roots differ by one line of
`README.md`: the rewrite's own redaction at the root. That is why the
history the rewrite produced has one root and the history it replaces had
two.

**Which line was published.** The published history's lineage is the one
the rehearsal called **run 1** — the delivery line — not run 2. The
published tip
`f64811da6a5d48fe66453fed2eda86cbfbd95da0` carries run 1's commits
`bd93f5ef` → `985d58a7` → `ddcbaf5d` as ancestors.

## 3. The figures, measured again on 2026-12-01

**Every figure below was read from the repository on 2026-12-01**, after
the push, and none of them is carried forward from an earlier reading.

| | measured on 2026-12-01 |
|---|---|
| **commits on the published `main`** | **1965** |
| **merges kept** | **397** |
| **roots** | **1** |
| **files at the tip** | **1183** |
| **objects in the published history** | **15710** |
| **commits the exposure measurement read** | **1965** |
| **strict exposure, every surface** | **0** |
| **wide exposure, every surface** | **0** |

**The tool's own figures against the published tree.** The table in
`history-rewrite-tool-on-the-real-history-2026-11-30.md` §4 was measured
on 2026-11-30 against a different tip — the tip that window's branch
carried, before the later work was moved onto the rewritten lineage. **A
figure about one commit does not carry to another** unless the bytes it
depends on did not change, and the tip changed: the later work was moved
onto the rewritten lineage after that measurement. **The figures in the
table are therefore the figures of that measurement, and the published
tree's own figures are the ones above.**

**What did not change.** The exposure went to zero in both runs and is
zero in the published history; the merges were kept in both runs and are
kept in the published history. **What changed is the tip the numbers were
read at**, and that is what the anchor says.

## 4. Why the old record is not in the published tree

**Two reasons, and they are different.**

**The content is superseded.** The old record describes a rewrite that had
been run but not published: *"Nothing pushed, no pull request, no run."*
The rewrite **has** now been published, so that sentence is false about
the tree it is in. A record whose central claim is false is not a record.

**The file was not carried across.** The later work was moved onto the
rewritten lineage commit by commit, and the commits that carried these two
records were not among them. The tree's own measurement of the loss is
precise: **of the 60 commits of the pre-rewrite `main` that have no
counterpart in the published history, these two files are the only paths
the published tree does not have.** Everything else those commits touched
is in the published tree by another path.

**What replaced them.** This record and its companion. The companion
(`LC-P4-PILOT-main-history-rewrite-2026-11-29.md`) states what the publish
did; this one states where the comparison tables' figures came from and
what can still be checked.

**The old records' ids.** The revisions they named are objects the
published history does not hold, so the `ABSENCES` table in
`tests/test_record_citations.py` names them with the reason each is gone.

## 5. The ids this record names

A forty-character id is judged by `tests/test_record_citations.py` in
**every** checkout. The ids below are named in full, and every one of them
is an object this tree holds and the published history reaches — except
the ones the tree declares absent, which the `ABSENCES` table names with
the reason each is gone.
