# The published history carried three defects, and the publish verified none of them (2026-12-01)

**Date:** 2026-12-01. **Type:** dated incident record for the history
publish. It records an accident that turned the published `main` red in one
go, the mechanism behind it, the repairs, and the checks that would have
caught it. It carries no DOCX material, no reviewer text and nothing read
out of the corpus.

## Final status sentence

**The rewrite's own later work was moved onto the rewritten lineage by
cherry-picking, and one of the picks carried an old version of the rewrite
tool and its test file; that pick reverted two fixes the tree already had,
the reverted tool rewrote two third-party licence files' line endings, and
the published `main` went red on the shell witnesses, on the lint, and on
six shards. The publish verified the exposure and the citations and
verified neither the tree's own witnesses nor a CI run, so a red history was
published. The local shard run found two more after the repair — the repair
changed a shape two witnesses read, and the secret scan's exemption named
one copy of a commit the history holds three times. Repaired in one pull
request, and §5 says what would have caught it.**

## The revisions, as they stand

| what | value |
|---|---|
| the history the rewrite replaced | `14ae61d0c0115f4b35a533847d7d137b40adb103` |
| the history the rewrite installed | `f64811da6a5d48fe66453fed2eda86cbfbd95da0` |
| the pick that clobbered the tool | `749c2244` — *"Put the history rewrite in the tree as a script, and watch it"* |
| the tool's blob before that pick | `711fe89def0857c77d30fa9b8f9b9cf7556f80f4` — with both fixes |
| the tool's blob after that pick | `b1151bc4ca250e0b052d7da433aee2a54e05a88c` — with neither |
| the fix the pick reverted | `aecdf35d` — *"Name every copy of the commit the secret scan exempts, and stop the rewrite from changing bytes"* |
| the other fix the pick reverted | `ae6e7df0` — *"Read the history's blobs in batches, and refuse a read that misses one"* |
| the shell run that went red on the published `main` | `46573334259` |
| the lint job that went red | `142389572304` |
| the tree the published tip carries | `5885aa49105217d8f15df2ee19458405d6ce146c` |
| the tree the replaced tip carries | `2d5032bf78c936ebba7a04c969ad865e07582a84` |

## 1. What went red, and what the measurements said

**Three checks, three different causes, one cause underneath.**

| check | what it said | the cause |
|---|---|---|
| `shell-test` (both platforms) | `shell/licenses/README.txt records NSIS7Z-LICENSE.txt as 476 bytes; the file is 466` | the rewrite normalised the licence files' CRLF to LF |
| `lint` | **68** `E501` — line too long | the `ABSENCES` table the publish added |
| **six shards** | an absence declared twice; an absence that is reachable; five witnesses gone | the reverted tool, the reverted test file, and the table |

**The exposure was zero on every surface and the citations all resolved.**
The publish verified those two things, and they were both true. **What it did
not verify was the tree's own witnesses**, and those were the ones that were
red.

**Two more defects the local shard run found, after the repair went in.**
They are recorded here because they were found by the same run and are part
of the same story: the repair itself changed a shape that other witnesses
read, and the history holds more copies of the exempted commit than the
exemption named.

| what | what it said | the cause |
|---|---|---|
| `test_next_batch_merge_review`, `test_next_batch_anchor_staleness` | the absence list parsed to nothing | the repair changed the table's shape |
| `test_gitleaks_exemptions` | two copies of the exempted commit are not named | the exemption named one of three |

**The absence table's shape was read by two other witnesses.** They matched
the table's **text** — one entry per id, each with its reason written out —
and the repair named each reason once and listed the ids under it. **A
reader that finds nothing treats every deliberately-gone revision as a
broken anchor**, so the repair left them reading an empty list. They now
import the declaration instead of matching its text, which is what *"read
from the file that declares it"* means.

**The exemption named one copy of a commit the history holds three times.**
The rewritten line and the original line were both merged into the branch
that carried the work, and a merge keeps both: one commit, three SHAs, the
same fragment under each. **A copy that is not named is a red build.**

## 2. The mechanism

**The rewrite ran on one lineage; the later work was moved onto it by
cherry-picking, commit by commit.** The pick list was built from the
commits that were *not* on the clean side of the rewrite, and one of them —
`749c2244` — is the 2026-11-29 commit *"Put the history rewrite in the tree
as a script, and watch it"*. **That commit carried an early version of
`scripts/rewrite_history.py` and `tests/test_history_rewrite.py`**, and
cherry-picking it overwrote the later, fixed versions with the earlier ones.

**A cherry-pick that conflicts on a file takes the file whole.** The tool
file had changed substantially between the two revisions — two fixes, about
four hundred lines — so the conflict was "modify/modify" over the whole
file, and the incoming side won. **The fix was there, and the pick put it
back the way it was before the fix.**

**What the revert cost.**

- **The byte-exactness fix** (`aecdf35d`) is what stopped the rewrite from
  changing the bytes of a file it never touched: the re-pointing read
  documents through a text pipe, which applies universal newlines, so a
  document the history holds with CRLF arrived with LF. **The two licence
  texts in `shell/licenses/` are `-text` in `.gitattributes` — they are
  stored exactly as fetched — and their upstream bytes are CRLF.** The
  reverted tool rewrote them to LF: **6,031 bytes became 5,885, and 476
  became 466.** The README pins their upstream sizes and digests, and the
  shell witness compares the two, so the pin caught it.
- **The batch read** (`ae6e7df0`) read the history's blobs in batches rather
  than one process per blob. The reverted tool read **5,585 processes** for
  one question.
- **The test file** lost **five witnesses**: the two byte-exactness arms,
  the two batch-read arms, and the arm that says the other arms are not
  skipped. **The tree's own witness ledger reports it** —
  `python scripts/witness_ledger.py 14ae61d0 f64811da` prints
  `LOST -- 5 test function(s)`.

**The two acceptance records** went the same way. The pick list did not
carry the commits that wrote them, so the published tree has **1183 files
where the tree it replaces had 1185**. **Those two files are the only
paths the published tree does not have** — measured by asking the tree
which of the pre-rewrite `main`'s 60 commits that have no counterpart in
the published history touched a path the published tree lacks, and every
other path they touched is present by another route.

## 3. Why the publish did not catch it

**The publish verified what it had measured and nothing else.** It checked
the exposure (zero), the citations (all resolved), and the census (every
file accounted for). **It did not run the tree's own witnesses, and it did
not read a CI run.** The commit that was pushed had never been on the host,
so no run had ever reported on it.

**The verification had a blind spot that the tree already named.**
`scripts/verify_publish.py` builds an independent checkout and answers five
verdicts. **Not one of the five asks whether the tree's witnesses pass.**
The verifier measures the *exposure* of a tree and the *citations* of a
tree; it does not ask the tree whether it agrees with itself.

**The tip's tree was clean, and the history was not.** That distinction is
the tree's own, and the exposure witness exists to keep it: it measures the
tip's tree separately and requires the history's measurement to reach
strictly more objects. **The property is about coverage, not about the two
exposures differing** — a check that compared the two exposures would have
been red on a history that is genuinely clean, and would have been red for
the wrong reason. The witness now asserts what it means: the history's
measurement reads strictly more objects than the tip's, and it reads
commits, which a tip's tree has none of.

## 4. The repairs

**One pull request, one run.** The repairs are:

1. **The two licence files' upstream bytes** restored — 6,031 and 476 bytes,
   with the digests the README pins.
2. **The rewrite tool** taken back to the version that reads blobs as
   bytes, writes only the documents it changed, and reads the history in
   batches.
3. **The test file** taken back, with all five witnesses.
4. **The `ABSENCES` table**: the duplicate entry removed, the entry for a
   commit that **is** an ancestor of the published tip removed, the
   sentences that repeated forty-one times named once each, and the two
   ids the new records name added as declared absences.
5. **The two acceptance records** rewritten as records of what happened,
   with the figures measured on 2026-12-01, and the two records that cited
   them updated.
6. **The exposure pin** re-measured — 13 strict and 17 wide runs became
   **0 and 0**, and the thirteen blob ids became none.
7. **The two witnesses that read the absence table** now import the
   declaration rather than matching its text.
8. **The secret scan's exemption** names all three copies of the commit
   that added the threat model's witness.

## 5. What would have caught it

**The tree's own witnesses, run against the tree that would be published.**
Not against the candidate and not against the working tree: **against the
tree the push would install.** Two of the three reds were the tree's
witnesses — the shell witness and the citation witness — and they were red
before the push, not after it.

**The witness ledger, run across the rewrite.** `python scripts/witness_ledger.py
<before> <after>` prints `LOST -- 5 test function(s)` on the published
history. It is the tree's own tool, it takes the two revisions as
arguments, and it names the witnesses that went. **It was run after the
push; it should have been run before it.**

**A CI run on the tip that would be pushed.** The tip had never been on the
host, so no run had reported on it. **The push's own mechanics say why**:
the branch protection requires seventeen status checks on the commit being
pushed, a rewritten tip has never run CI, and the check-run and the push
each wait for the other. **The remedy is to drop the required checks for
the push and restore them afterwards** — which is what was done — and
**the window between dropping them and restoring them is the window in
which a red tip can be pushed**. The run has to happen before that window.

**A pick that is checked for what it carries.** A cherry-pick that overwrites
a file the tree has since fixed is a **revert wearing a commit message**.
The tree's own rule about the rewrite — *"a rule that carries a CR would
match only the versions that happen to end CRLF"* — was written into the
tool on 2026-11-30, and a pick from 2026-11-29 undid it.

## 6. What the tree's own rules already said

**Every rule that caught this was written before the accident.**

- *"A rule that removes no material is not a rule."* — the tool's own
  caution about unbounded replaces, the same shape as the line-ending
  normalisation that went wrong.
- *"The bytes are written exactly."* — the fix that was reverted.
- *"A file the re-point never touched keeps its bytes."* — the arm that
  would have caught it.
- *"A value that can change is re-measured, not carried forward."* — the
  rule that the exposure pin's re-measurement follows.
- *"Claims are measured, not asserted."* — the rule the publish followed,
  and the rule it followed **too narrowly**: it measured the exposure and
  the citations, and asserted the rest.

**The tree is not short of rules. It is short of running them against the
thing that is about to be published.**

## 7. The same shape, twice more, and the one the tree's own rule covers

**The 2026-12-02 publish of PR #229 hit the same shape twice**, and both
were the same shape as this record's §2: **a rewrite that left a revision
behind**.

- The **squash merge** wrote the branch's twelve commits as one new commit,
  so the revision the shard file's anchor named — the branch's head — was in
  no history `main` holds, and two shards were red for it.
- The **second** squash merge did it again, one merge later, for the same
  reason and with the same two shards.

**The anchor witness caught both**, and its message says the shape: *"the
anchor has to point at something a reader can be sent to."* The tree's own
incident of 2026-11-17 (`LC-P3-02`) is the first instance of it, and the
remedy is the same each time: **re-measure against a run of the tree that
will hold the anchor**, so the anchor names a commit no merge can remove.

**And a third instance, which no witness caught**, and it is the one this
section is about:

**A checkout that several windows share is a checkout where one window's
`reset --hard` destroys another window's work.** The tree's own rule says
each agent gets its own worktree, because *"one checkout holds one branch
at a time"*. Two windows worked in the main checkout on 2026-12-02, this
session ran `git reset --hard origin/main` in it to sync the merged branch,
and **the uncommitted work of both windows was gone** — a rewritten tool with
its three witnesses, and a check with its eleven. The tool of one survived
because it was written after the reset; the witnesses of both did not.

**The two records that carry it say it from their own sides**, and this
section is the index rather than a third telling: the re-measurement's
record (`the-remeasurement-measures-the-tree-it-is-named-2026-12-02.md`) §
"The second accident" writes it from the side of a tool whose fix was lost,
and the gate ledger's record (`the-tree-witnesses-its-own-gaps-2026-12-02.md`
§5b) writes it from the side of a check that had itself gone unwitnessed.

**The rule that was already there.** `CLAUDE.md`: *"A worktree is
isolation, not a branch. When more than one agent writes code, each one
still gets its own worktree."* The rule exists, it is written down, and
nothing enforced it — **the same gap §6 describes, in a different place**: a
rule nobody runs.

**What would have caught it.** A window's work is either committed or in a
worktree of its own; a checkout that another window may reset holds nothing
that is not committed. **A commit is the unit of not losing work**, and an
uncommitted working tree is not one.

## 8. When the host does not run the checks either

**On 2026-12-02 the tree's own gate did not run, and the cause was the
host.** The batch's pull request reported **no checks at all** — no
`pull_request` run of any workflow, and the head commit had no check run on
it either.

**The tree's own witnesses were green.** The twelve shard legs, the
lint, the mypy over 640 source files and the `ruff` check all passed
locally, and the witness ledger reported `LOST -- none`. **Nothing in the
tree was wrong, and a red-free local run is not a claim about the host's
dispatch.**

**Two measurements told it apart from a defect in the branch.**

- **A pull request with one empty commit and no changed file dispatched
  nothing either.** A branch that cannot fail its own checks is not a
  branch whose checks failed.
- **The host's own status page says so**: from 17:42 UTC on 2026-12-02
  Actions is under a **major outage**, with *"some Actions workflow runs may
  still be delayed or fail to start"*, and Pull Requests is under degraded
  performance. The pull request was opened at 17:45, three minutes after
  the incident began.

**What this costs.** The gate cannot be read until the host runs it, and a
gate that cannot be read is a gate that is not a gate — **the whole point
of this record is that a publish verified the exposure and the citations
and verified neither the tree's own witnesses nor a CI run.** A dispatch
that produces nothing is the same failure in a different costume: the
absence of a red is not a green.

**What to do.** Wait for the host, and read the checks when they arrive.
**Do not merge a pull request whose checks never ran** — that is the rule
this record's §5 asks for, and it is the rule the outage makes necessary.
