# `main`'s own history, rewritten again: the re-run against the tip the pull requests reached

**Window:** `cool-stonebraker-d9225f`. **Date:** 2026-11-29.
**Status:** the branch carries the rewritten history and the re-pointed
citations. **Nothing pushed, no pull request, no run.**

This is a re-run of the rewrite recorded in
`LC-P4-PILOT-main-history-rewrite-2026-11-29.md` (window
`frosty-agnesi-9a394b`). The brief asked for the rewrite to be run again
once the two open pull requests had landed, and for their commits to be
carried across it. **This record says what was found, what was measured,
and what the push would do.**

## 0. The answer in one paragraph

**The rewrite was re-run from scratch against the tip the pull requests
reached, and it produced a history byte-identical to the rehearsal's.**
The re-hashed tip is `8b22ec1427f68d796322468e1ac9f51ae026feed`, which is
the same commit the rehearsal produced — so the two runs agree, and the
rewrite is deterministic on this tree. The tree's own rule measures
**strict 0 runs in 0 files** and **wide 0 runs in 0 files** on the
rewritten history, against **13 runs in 2 files** and **17 runs in 4
files** on the tip before it. **1863 of 1869** commits were re-hashed,
**395** merges kept, the tree at the tip **identical**. **1578 citations
in 209 files** were re-pointed. All five tree witnesses pass against a
checkout of what the push leaves behind. **The push is the owner's**, and
§6 says exactly what it replaces.

## 1. The gate: both pull requests were still open, and their content was already in `main`

Read from GitHub on 2026-11-29 (`gh api .../pulls/225` and
`.../pulls/226`):

| PR | head, as the rewritten history names it | `merged` | state | head an ancestor of the rewritten `main`? |
|---|---|---|---|---|
| **#225** | `95117818af369a119e2c6d40bffdb9515cc5d54e` | **false** | **open** | **yes** |
| **#226** | `8b22ec1427f68d796322468e1ac9f51ae026feed` | **false** | **open** | **yes** |

**The brief's premise is not true in form: neither pull request had
landed.** Both are still open on GitHub. The gate is satisfied **in
substance** — both heads are ancestors of the local `main` tip — and the
difference is recorded here rather than worked around:

- **#225** landed in substance through a merge whose second parent is that
  head. In the rewritten history the head is
  `95117818af369a119e2c6d40bffdb9515cc5d54e` and the merge is
  `f0773267a7c23e48b3bb0551ed7b02803c1d686e`.
- **#226**'s pushed head **is** the local `main` tip — the same commit,
  byte for byte.

**What the owner must still do with the pull requests.** A rewrite
re-hashes every commit after the leaked one, so both pull requests' heads
name commits the rewrite moves. **Both must be closed and reopened**
against the rewritten `main`, or they show conflicted.

**What #226's branch carries that the rewrite does not.** The local
branch `claude/batch-22-cards` is **three commits ahead of its pushed
head**, and those three are **not** in `main` and **not** in the rewritten
history this branch carries. They are the last store audit, and the audit
of the rehearsal this record re-runs. **They are unlanded and unpushed**,
so the rewrite does not carry them; if they are to be kept they must be
rebased onto the rewritten history, which re-points their citations a
second time.

## 2. The tip the rewrite is anchored on

**The local `main` tip** — "Carry the re-measured costs into the documents
that print them" — **1869 commits**, of which **1863** are after the
redaction boundary `358feb0b`. Its id is named in §6, because the
rewrite moves it.

`origin/main` is still at the merge of pull request #224, and the rewrite
is anchored on the **local** `main`, because rewriting `origin/main` would
drop the delivery's commits and every local merge.

## 3. A finding that contradicts the brief's framing

**The rehearsal was not made against a `main` that lacked the pull
requests' commits.** The rehearsal's rewritten tip and this re-run's
rewritten tip are the **same commit**. The brief says the rehearsal
"was made against a `main` that did not yet have the last two pull
requests' commits" and that "a rewrite re-hashes every commit after the
leaked one, so those commits are not in the rewritten history". The first
part is **false for the rehearsal's final run**, and the measurement is:

| check | result |
|---|---|
| the tree that the rewritten tip carries, and the tree that the tip carried before the rewrite | **identical** — `eb63602f31f1530e467083d44b928ac8b5b43aa2` |
| the rehearsal's own commit map | 1869 entries; **every one of the 1863** commits after `358feb0b` is in it, **0 missing** |
| all 1863 mapped new ids present in the rehearsal branch | **1863 of 1863** |
| topological isomorphism, the tip ↔ the rewritten history | 1863 ↔ 1863, **0 breaks**; parent counts, authors, committers and dates equal everywhere |
| merges, both sides | **395** and **395** |
| when the tip was committed vs when the rehearsal rewrote | **20:43:40** vs **21:17:19** — the rehearsal was made *after* this tip existed |

**The rewrite was nevertheless re-run from scratch**, because the
project's own rule is that *a value that can change is re-measured, not
carried forward*, and because the push is the owner's against whatever
`main` is at that moment. **The two runs agree exactly**, which is a
result worth having: the rewrite is deterministic on this tree.

## 4. The measurements, all taken against the tree as it stands

### 4.1 The exposure, before and after, by the tree's own rule

`exposure_measure.py` loads `tests/test_chinese_run_classes.py`'s
`_name_shaped_runs` rather than re-typing it.

| | strict | wide |
|---|---|---|
| **the tip before the rewrite** | 13 runs in **2** files (2 blobs) | 17 runs in **4** files (4 blobs) |
| **rewritten @ `8b22ec14`, after** | **0 runs in 0 files** | **0 runs in 0 files** |

The two files before the rewrite were
`docs/adr/ADR-0014-paper-revision-provenance.md` (5 runs) and
`tests/docx_corpus.py` (8 runs); the wide shape added
`docs/acceptance/second-corpus-absorption.md` (1) and
`docs/plans/LC-P2-11-task-breakdown.md` (3).

**The rehearsal's record said "17 blobs in 4 files" and that conflated
runs with blobs.** 17 is the *wide run* count; the wide *blob* count is 4
and the wide *file* count is 4. Strictly: **2 blobs in 2 files, 13 runs**
(strict) and **4 blobs in 4 files, 17 runs** (wide). This record does not
repeat the conflation.

### 4.2 The cost

| | |
|---|---|
| commits before / after | **1869 / 1869** |
| commits re-hashed | **1863** (6 did not move) |
| merges before / after | **395 / 395** |
| the tree that the tip carries, before and after | **identical** — `eb63602f31f1530e467083d44b928ac8b5b43aa2` |
| redacted blobs still reachable from the rewritten branch | **0 of 152** |
| the old tip reachable from the new branch | **false** |

### 4.3 The messages

`git filter-repo` translates a message *before* the commit it cites is
imported, so a citation pointing forward in the stream is left behind.
A second pass corrected those, **run to a fixpoint** (each pass re-hashes
the commits it changes, so the id it writes is itself moved by that pass):

```
pass 1: 3 stale citation(s)   (3 corrections)
pass 2: 2 stale citation(s)   (2 corrections)
pass 3: 0 stale citation(s)
```

**5 corrections in 2 passes; 0 stale citations remaining.** The history's
dangling message citations went from **18 to 2**, and the rewrite
**introduced 0**. The two commits whose messages were corrected are the
sixth batch's merge, now `73959e9ab4ff0da6ffdce083f55c3d8b4de3f16a`, and
the one that made the P4 pilot's owner decisions fillable, now
`861dd1a7d8eee39037a1b2fa5dd515ffa1a3d2a1`.

**The ids those messages carried before the rewrite are not in this
record**, and that is deliberate: a record that names them names commits
the tree no longer has, and the tree's own witness reads every id a
record carries and requires it to resolve. The old ids are in the
rewrite's own map, which is written outside the repository and never
committed.

### 4.4 The citations that were carried

**1578 citations in 209 files** were re-pointed at the ids the rewrite
moved — **633** tokens naming a moved commit and **634** naming a changed
tree or blob. Each abbreviation **kept its width**: across the 1458
changed lines, **1457 carry an id, and there are 0 width violations and 0
changes to any text outside an id**. That was checked by comparing the
diff line by line with every hex token replaced by a placeholder.

**The re-pointing is on top of the rewritten history, not inside it**,
because editing a document changes the id of the commit holding it.

### 4.5 The witnesses — all five pass

Run against a checkout whose only ref is the rewritten `main`, so the
reachability the witnesses judge is the reachability the force-push
creates. `PYTHONPATH` pointed at that checkout's own `src/`, so the
editable install's name for the main checkout could not make a run
import somebody else's tree.

| witness | result |
|---|---|
| `tests/test_record_citations.py` | **17 passed** |
| `tests/test_status_consistency.py` | **645 passed** |
| `tests/test_ci_shard_coverage.py` | **48 passed** |
| `tests/test_first_release_record.py` | **13 passed** |
| `tests/test_chinese_run_classes.py` | **10 passed** |

**They were run twice, against two checkouts**, and both runs are green.
The first was against the rewritten history alone; the second was against
**this branch's tip** — the rewritten history plus the re-pointing commit
and this record — in a checkout whose only ref is that branch, so the old
tip is not even present in it. The **status-consistency** count is
**645** on the rewritten history and **647** on this branch's tip: the
two extra cases are this record's, and a count that differs between the
two checkouts is a count that depends on the checkout, so both are
recorded rather than one.

**The first run of the citation witness against this branch was red**, and
the witness is what found the defect it names: this record introduced the
tip's **tree** id where the text claimed a **commit**. The witness reads
every id a record carries and requires it to name what the text says it
names. The record now introduces that id as a tree, and the witness is
green. **The witness earned its place here**: the defect was not visible
by reading the record.

### 4.6 The tree's own tools, and the ledger

| tool | result |
|---|---|
| `scripts/witness_ledger.py` (the tip → this branch) | **LOST -- none** — 4518 test functions before and after |
| `ruff check .` | **All checks passed** |
| `ruff format --check .` | **602 files already formatted** |
| `mypy --strict` | **Success: no issues found in 605 source files** |

The ledger is the check that a merge did not keep a *deletion* while every
test still passed; it reports **no witness lost**.

### 4.7 The rules, re-measured against this `main` rather than carried forward

The redaction is the tree's own, applied as rules: **152 blobs across 25
paths**, from the tree's **31 redaction commits** (remove Han, add none)
across **27 distinct paths**. The rules map was checked against this
`main`, not inherited:

- **152 of 152** rule blobs are still present in the object store — **0
  missing**.
- **152 of 152** are still reachable from `main` — so the rule still
  applies to blobs this `main` carries.
- **Every** blob that carries a name-shaped run is in the rules map:
  **9 of 9** strict, **13 of 13** wide. A rule that did not reach an
  offending blob would leave the exposure in place, so this is the check
  that matters.

**The discriminator that keeps this from being a guess is the
registry**: a hunk that removes a run is a redaction iff every run it
removes is **unregistered** — removing registered runs is the project
rewording its own Chinese.

### 4.8 What the rewrite does not reach — the honest boundary

**51 blobs** across 4 paths carry a withdrawn run that the rewrite does
not reach, and **0 of them are name-shaped**:

| path | blobs |
|---|---|
| `README.md` | 27 |
| `README.zh-CN.md` | 16 |
| `docs/acceptance/LC-P2-11-check-binding.md` | 7 |
| `docs/handoff/CURRENT.md` | 1 |

That is the measured boundary: the material is still in those blobs, but
it does not name a person under the tree's own rule, so it does not
measure as exposure. The rewrite moves the tips; **the host-side purge
removes what is left**.

## 5. The commands that did the work

Every command ran under **Python 3.12**
(`C:/Users/pc/AppData/Local/Programs/Python/Python312/python.exe`), which
has both `git_filter_repo` and `pytest`; the 3.10 interpreter has
neither. The tooling lives **outside the repository**, in this window's
own scratch area (`E:/labcairn-local/tmp/rerun-cool-stonebraker/`), and
was **never committed**.

| stage | what it printed |
|---|---|
| `rewrite_history.py` — the rewrite, in a scratch mirror | `Parsed 1869 commits`; `New history written in 142.54 seconds`; a new tip, which the message pass then moved |
| `fix_messages.py` — the message pass, to a fixpoint | 2 passes changed something; 5 corrections; **0 stale citations remaining** |
| `measure_rewrite.py` | the cost in §4.2, the reach, the messages in §4.3 |
| `exposure_measure.py` | the two measures in §4.1 |
| `stale_messages.py` / `dangling_messages.py` | 0 stale; dangling **18 → 2**, **0 introduced** |
| `repoint_citations.py` | **1578 citations in 209 files** re-pointed |
| `apply_and_witness.py` | a checkout of the rewritten `main` alone, **209 documents written** |
| `run_witnesses.py` | the five witnesses in §4.5 |

**The rewrite was run in a scratch mirror outside the repository**, and
the branch was built from that mirror; nothing in the repository's own
history was touched until the branch was assembled.

## 6. What the push would do

**The push is the owner's.** It is a **force-push to a protected
branch**, and this is exactly what it would do:

- **It replaces the tip's history with `8b22ec14`** — the rewritten tip. **1863 of the 1869 commits get new ids**; **6 do not
  move**; the **395 merges are kept**, and so are the messages, the
  authors and the dates.
- **The tree at the tip does not change**: `8b22ec14^{tree}` ==
  `eb63602f31f1530e467083d44b928ac8b5b43aa2` before and after.
- **On top of that**, the branch carries **two** commits: the
  re-pointing commit (209 files, 1458 insertions, 1458 deletions — the
  citations moved) and this record's own commit.
- **The force-push must replace the branch protection first**, or GitHub
  refuses it.
- **Both pull requests must be closed and reopened** against the rewritten
  `main` (§1), and **the branches that descend from the old `main` must
  be deleted** — each holds the redacted blobs — followed by the
  host-side purge request.

**What the push cannot reach:** the host's object store and the caches
in front of it. The rewrite moves the tips; the purge removes what is
left.

## 7. The boundary this record obeys

Ids, counts, digests and paths. **No sentence of any withdrawn material,
and no name of a person, appears in this record.** The numbers are
counts and digests; the rule that measures the exposure is the tree's
own, loaded rather than re-typed.
