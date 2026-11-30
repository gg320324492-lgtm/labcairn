# Whole-batch review — the batch read at once, not one window at a time

**Ticket:** the batch of parallel windows the owner started on 2026-11-28 and
finished on 2026-11-30 — sixteen windows, one review, one pull request.

**Date:** 2026-11-30.
**Tree:** `820f569a` (`claude/infallible-leavitt-c9d173`, and
`origin/claude/batch-22-cards`).
**Status:** local evidence. **The tree was red**, and the redness was this
batch's own. **It has since been merged into `main`, and `main` has since
been repaired** — see *Where the batch stands now* at the end.
**The checklist** is `docs/review-checklist-2026-11-14.md` (R1–R7).

**This document is not numbered in the `batch-NN` series**, because
`docs/acceptance/batch-37-review-2026-11-30.md` is already taken by
another window's review of the same day. The batch's per-window reviews
run `batch-21` through `batch-36`; this one reads all of them at once.

## Why this review exists

The batch was reviewed window by window —
`docs/acceptance/batch-21-review-2026-11-28.md` through
`batch-36-review-2026-11-30.md` — and each review saw one window's files.
**A review that sees one window cannot see a merge.** The gap a batch-level
review can see is the one the per-window reviews structurally cannot: two
windows each doing something correct, and the **merge** of them leaving a
tree that neither window ever held.

This review therefore asks one question of the whole batch: **is every claim
the batch makes still true of the tree as it stands?**

The answer is: **most of them are, and one class is not.**

## The finding

**The batch's final merge took the tree's citations — and two of the tree's
own witnesses — and left them pointing into a history the merge dropped.**

The merge is `820f569a`, whose two parents are `731d2acb` (this branch) and
`2b83cbc0` (the delivery branch). The branch side carries the history
rewrite's re-pointing commit, `ce6cc382` (*Re-point the citations*, authored
by `LabCairn rewrite`). The delivery side does not.

**The rewrite re-points citations into the rewritten history.** It is a
correct thing for a tool to do: after `git filter-repo` re-hashes 1885
commits, every id the records cite names the *old* commit, and the tree's
own rule says a citation must name a revision the tree has. The tool's
`moved` map carries each old id to its new one, and the re-pointing commit
writes the new one.

**But the rewritten history was not what the merge kept.** The rewritten
lineage lives on `claude/silly-dhawan-afc499` (tip `2a23ee4d`), and the
merge `820f569a` did not carry it — it merged the *unrewritten* delivery
branch `2b83cbc0` instead. So the tree now carries **the re-pointing
commit's documents without the rewritten history they point at.**

### What that costs, measured

| what | measured |
| --- | --- |
| citations naming something the tree does not have | **1206**, over **555** distinct ids |
| of those, ids reachable **only** from the rewritten-and-dropped lineage | **550** |
| ids reachable from neither lineage | 5 |
| the same witness on the delivery side of the merge (`2b83cbc0`) | **6** citations |
| so the merge multiplied the dangling citations by | **201×** |
| witnesses red on the merged tree | **3** in `tests/test_ci_shard_coverage.py`, **2** in `tests/test_record_citations.py` |
| the same witnesses on the delivery side (`2b83cbc0`) | **green** (65 passed, 1 failed — the 6-citation one) |

**The tree was green before the merge and is red after it**, and the base
commit `6b8e09fd` — the tree the batch grew from — is green on the shard
witness (`47 passed`, 1 failed on a different check), and
`tests/test_record_citations.py` did not exist there yet, having been added
by this batch at `94bf9b67`.

### The same measurement over the whole of the records

The citation witness judges the three directories the records live in
(`docs/acceptance`, `docs/handoff`, `docs/plans`), reading only the
**citation shapes** the tree's own rule defines — a code span, this
repository's URL, a bare full id. Counting **every** id in those documents
that names a commit this tree does not have is a broader scan (any
7-to-40-hex token), and it is given here too because it is the same
question asked wider:

| tree | witness's own count | broad scan: distinct / total |
| --- | --- | --- |
| the base commit `6b8e09fd` | the witness did not exist yet | **9** / 33 |
| the delivery side of the merge `2b83cbc0` | **6** citations | — |
| **the merged tree `820f569a`** | **1206** citations, 555 distinct | **575** / **1286** |

So the merge did not merely move the tree's records; it moved **575
anchors** out of reach, of which **550** are reachable from the rewritten
lineage the merge dropped.

**This is R6's question, asked of the whole batch: a number enters a record
only after a fresh measurement, anchored to that measurement — and an
anchor is a pointer into the history.** The records' anchors now point into
a history the tree does not have, so the anchors no longer date anything.
`docs/handoff/CURRENT.md` carries **139** of them and
`docs/acceptance/G1-G2-human-review-checklist.md` carries **29**.

## The three failures in `tests/test_ci_shard_coverage.py`

All three are the same shape, and all three are the re-pointing's.

1. **`test_the_costs_were_measured_on_an_ancestor_of_this_tree`** — the
   shard file's `measured_at` names `f0187a5f`, a commit that is **not an
   ancestor of `HEAD`**. The witness's rule is exactly that: *"the anchor is
   a pointer into the history, and a merge can move the work it points at"*.
   The anchor was moved, by the merge, and the witness says so.
   The delivery side's `measured_at` names `eaf3ae58e95fb11df6eb6d35b5f48e03ddc2fa4d`,
   which **is** an ancestor of `HEAD`. The merge took the branch side's value.

2. **`test_the_job_count_reader_fails_for_a_record_left_behind_by_the_matrix`**
   — `.github/CI.md` named the five-shard matrix `6cdd89d`, and the
   witness's own source named it `6cdd89d` too. The rewrite gave that
   commit a new id — `ffdaf47` — and the re-pointing commit rewrote the
   **document** (`6cdd89d` → `ffdaf47`, visible in `ce6cc382`'s own diff
   of `.github/CI.md`) but **not the seven-character literal inside the
   witness's source file**, because a short id in a string literal is not
   one of the tool's three citation shapes. The witness's own record says
   this shape is the tool's blind spot — and the blind spot is now a red
   witness.

3. **`test_the_live_pointers_job_counts_are_watched_too`** — the same shape
   on `CLAUDE.md`: its six-shard sentence named `d8f5788`, and the rewrite
   gave that commit the new id `46d17b6`. The re-pointing commit rewrote
   the **document** (`d8f5788` → `46d17b6`, visible in `ce6cc382`'s own
   diff of `CLAUDE.md`) but the **exemption path** in the witness still
   expects the revision to be readable from the tree. `46d17b6` is a
   **rewritten** commit, reachable from `claude/silly-dhawan-afc499` and
   from no other ref; the pre-rewrite `d8f5788` **is** still in `HEAD`.
   So the record now names a revision no clone of this repository has, and
   the exemption that a dated claim earns by *producing its figure* can no
   longer be earned.

**All three were red on the merged tree and green on the delivery side.**

### The two failures in `tests/test_record_citations.py`

- `test_every_revision_the_records_cite_is_one_this_repository_has` —
  **1206** citations, where the delivery side had **6**.
- `test_the_scan_reads_the_records_it_claims_to` — the witness's own floor
  check: it found **2** distinct cited-and-reachable commits where the floor
  is **400**. The floor is what stops the scan from passing by reading
  nothing; a tree whose records cite a rewritten lineage that the tree does
  not have reads as nearly nothing.

## Is this already closed?

**Partly, and the part that is closed is closed in the wrong place.**

`docs/acceptance/history-rewrite-tool-on-the-real-history-2026-11-30.md`
§6 (*The three witnesses that are red, and who owns each*) already names
two of these three failures — the `CI.md` five-shard claim and the
`CLAUDE.md` six-shard sentence — and says of both: *"the same shape"*,
*"the witness's own file"*, *"the structural fix is for the witness to read
the revision from the document rather than to carry it as a literal — a
value that can change is re-measured, not carried forward."*

That diagnosis is **right**, and the tree's own rule agrees with it: a value
that can change is re-measured, not carried forward. But the fix it names
is **the wrong side of the failure**. The defect is not that the witness
carries a literal — it is that **the document now names a revision the
tree does not have.** Re-pointing the witness's literal to match the
document would make the witness agree with a document that is wrong, and the
witness would go green while the tree's citations stayed broken.

**That is the batch-level finding the per-window reviews could not see:**
one window re-pointed the documents; another window's witness carried the
old literal; each was correct alone; the merge made them disagree.

### What is *not* already closed

- **`measured_at` in `.github/ci-shards.json`** — named `f0187a5f`, not an
  ancestor of `HEAD`. The record's §6 does not name this one. It is the
  same mechanism: the field is an **anchor**, and R6 says a number enters a
  record only after a fresh measurement, **anchored to that measurement**.
  The anchor has to be a revision the tree has.
- **The 1206 dangling citations** — the record's §6 reports **18**, and
  calls them *"four tree ids and fourteen blob ids"* that the tool
  deliberately leaves. On the merged tree they are **1206**, and they are
  overwhelmingly **commit ids** — the re-pointing's own output, pointing
  into a history the merge dropped. The record's §6 reading was taken
  **before** the merge, on the rewritten branch where those ids were
  reachable. It is stale, and the batch's own rule says a record that no
  longer describes the tree is corrected, not carried forward.
- **The `_COMMIT_FLOOR` of 400** — the witness's floor is now unreachable
  in practice, because the tree's records cite a lineage the tree does not
  have. Re-measuring the floor down to 2 would silence the witness rather
  than fix the tree.

## The second finding: a later window's record breaks an earlier window's witness

**This one needs no merge to happen.** It is visible only when the batch is
read as a whole, because the two halves are in different windows.

- `tests/test_pilot_records_carry_no_names.py` landed at `80bc7e53`
  (2026-11-27). It watches every `docs/acceptance/LC-P4-PILOT-*.md` and
  every `docs/acceptance/batch-*-review-*.md` for the shapes a real name or
  affiliation leaves behind — an email address, a **phone number**, a grant
  number, an ORCID. Its phone pattern is
  `(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)`.
- `docs/acceptance/LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md`
  landed **later**, at `1e6152af`, and its `**Tree:**` line names the commit
  it sits on — a full forty-character commit id.

**That id contains eleven consecutive digits** that match the witness's
phone pattern, in the middle of the hexadecimal token. The witness is red:

```
FAILED tests/test_pilot_records_carry_no_names.py::
  test_the_pilot_records_carry_no_identifying_pattern[
    phone number--LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md]
```

**The two windows each did their own job correctly.** The earlier window
wrote the rule and the witness; the later window wrote a record whose
`**Tree:**` line carries a full commit id. A full commit id is exactly the
kind of thing a record is *supposed* to carry — R6 says an anchor is a
pointer into the history — and the two rules collide on a shape neither
window could see alone: **a 40-hex id is not a phone number, but a 40-hex
id can contain eleven digits that are.**

**Neither half is at fault.** The fix is not to drop the id from the
record — the id is what dates the record, and the tree's own rule says an
anchor must be there. The fix is to the **witness's pattern**: a phone
number is not eleven consecutive digits *inside* a longer hex token, and
the pattern ought to require the digits not to be part of a longer
identifier. Measured on this machine:

| input | today's pattern | a pattern that excludes hex neighbours |
| --- | --- | --- |
| a bare eleven-digit number | **caught** | **caught** |
| the same number with the country prefix | **caught** | **caught** |
| the same eleven digits inside a forty-character hex id | caught (**false positive**) | **not caught** |

That is a one-line change in the witness's own file, and it has a witness
of its own: the mutation is a **bare** eleven-digit number, which must
still be caught.

**This is the batch-level finding in its purest form.** The per-window
reviews each saw their own window's files and each passed. The defect is
in the *pair*.

**A note on the same witness and this review's own file.** The witness
also scans `batch-*-review-*.md` and `LC-P4-PILOT-*.md`, so it scans this
document's neighbours. Two of this review's own drafts tripped it — once
by naming the rewrite commit's author address, and once by **quoting the
eleven digits** the finding is about, which is the very thing the witness
forbids. **The witness was right both times**, and this document now
describes the digits without printing them: a witness that scans the
reviewer's own output is for exactly that.

## The whole suite, measured

The whole suite was run against this branch. **19 failed, 6832 passed, 39
skipped**, in 4820 s.

```
FAILED tests/test_ci_shard_coverage.py::test_the_costs_were_measured_on_an_ancestor_of_this_tree
FAILED tests/test_ci_shard_coverage.py::test_the_job_count_reader_fails_for_a_record_left_behind_by_the_matrix
FAILED tests/test_ci_shard_coverage.py::test_the_live_pointers_job_counts_are_watched_too
FAILED tests/test_first_release_record.py::test_the_commit_is_in_this_repositorys_history
FAILED tests/test_no_reference_leakage.py::test_wheel_installs_clean_and_imports
FAILED tests/test_outsider_path.py::test_the_outsiders_path_runs_and_every_claim_holds
FAILED tests/test_outsider_path.py::test_the_walk_ran_the_clones_own_code
FAILED tests/test_outsider_path.py::test_every_claim_the_deliverable_names_was_made
FAILED tests/test_outsider_path.py::test_the_walk_says_what_it_did_not_exercise
FAILED tests/test_pilot_records_carry_no_names.py::test_the_pilot_records_carry_no_identifying_pattern[phone number--LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md]
FAILED tests/test_readme_accuracy.py::test_readme_commands_run
FAILED tests/test_readme_accuracy.py::test_the_readme_documents_only_commands_that_exist
FAILED tests/test_record_citations.py::test_every_revision_the_records_cite_is_one_this_repository_has
FAILED tests/test_record_citations.py::test_the_scan_reads_the_records_it_claims_to
FAILED tests/test_release_workflow.py::test_the_licences_readme_records_the_bytes_and_hash_of_every_text
FAILED tests/test_status_consistency.py::test_the_release_notes_agree_with_the_repositorys_own_state
FAILED tests/test_status_consistency.py::test_the_release_state_check_fails_when_the_marker_is_removed_or_a_commit_is_invented
FAILED tests/test_status_consistency.py::test_every_declared_anchor_carries_the_line_and_the_words_it_cites
FAILED tests/test_status_consistency.py::test_the_anchor_check_fails_when_a_pointer_or_its_words_are_wrong
```

**These fall into five classes, and only the first is the merge's.**

### Class 1 — the merge's: the records name revisions the tree does not have

**9 failures.** The three in `test_ci_shard_coverage.py`, the two in
`test_record_citations.py`, and the four in
`test_status_consistency.py` / `test_first_release_record.py` /
`test_release_workflow.py` are all the same mechanism, read by different
witnesses:

```
line 7 states that something landed at 9097fd7, and that token is not a
commit on this repository's history — the sentence names a place a reader
cannot go.
```

The release notes, the first-release record, the licence readme and the
status consistency witnesses all read the records' anchors, and all of them
say the same thing: **the sentence names a place a reader cannot go.**

### Class 2 — the rewrite's blind spot: the witness's literal and the document's id

**2 failures**, and they are the **other half** of class 1 — the part the
documents are now right about and the witnesses are not:

```
the five-shard claim was not exempted by measuring `ffdaf47`, which gives
5 shard axes: ['.github\\CI.md:396 shard axis 5 measured at ffdaf47']
```

The witness's own source still names the **pre-rewrite** ids
(`6cdd89d` at line 3792, `d8f5788` at lines 3862 and 3951), while the
documents now name the **rewritten** ones (`ffdaf47`, `46d17b6`). **The
documents are right and the witness is behind** — and the tree's own record
already said the structural fix: *"for the witness to read the revision
from the document rather than to carry it as a literal — a value that can
change is re-measured, not carried forward."* Read in that order, this is
the correct fix; read the other way round (re-point the literal to match a
document that names a revision the tree lacks) it is the wrong one.

### Class 3 — an anchor drift inside the batch

**2 failures** — `test_status_consistency.py::test_every_declared_anchor_carries_the_line_and_the_words_it_cites`
and its own demonstration.

`docs/THREAT-MODEL.md:870` says `pyproject.toml:401` for the
`requires_provider` marker. **The marker is at line 417.**

This one is not the merge's, and it is a **different defect in the same
family**: `pyproject.toml` grew by 88 lines during the batch, and the
anchor was re-pointed once (to 401, at `42201e55`) and then the file grew
again. The trace:

| commit | marker at | `THREAT-MODEL.md` says |
| --- | --- | --- |
| `be1e5c1b` | 390 | 331 |
| `42201e55` | 401 | 331 |
| `1d6ff019` | 417 | **401** |
| `ce6cc382` | 417 | **401** |

**The anchor was carried forward across a change to the file it points
at.** R6's rule — *a value that can change is re-measured, not carried
forward* — is exactly this, and the witness that catches it
(`test_status_consistency.py`) is the tree's own.

**And this one is a batch-introduced failure with a clean measurement:**
`tests/test_status_consistency.py` and
`tests/test_first_release_record.py` are **568 passed** at the base commit
`6b8e09fd` and **6 failed** on this branch, run standalone.

### Class 4 — a witness too wide, catching a commit id as a phone number

**1 failure** — the phone-number false positive described above.

### Class 5 — five artifacts of the machine, not of the tree

- `test_no_reference_leakage.py::test_wheel_installs_clean_and_imports` — the
  editable install shadows the wheel; **passes with `PYTHONPATH` unset**
  (measured: exit 0).
- `test_readme_accuracy.py::test_readme_commands_run` — the witness runs
  `uv run labcairn --help`, and `uv` resolved the project to the **main
  checkout** (`E:\LabCairn\pyproject.toml`), which at that moment carried
  **a concurrent session's merge-conflict markers** (`<<<<<<< HEAD` at line
  23). The main checkout is clean now and the test passes standalone
  (measured: `tests/test_readme_accuracy.py` — 31 passed). **The failure is
  a neighbour's merge in flight, not a defect in this tree.**
- **the four `test_outsider_path.py` failures** — this witness clones the
  repository and runs the walk against the clone, and it exists precisely to
  catch a run that used the developer's tree instead. With
  `PYTHONPATH` set to this worktree's `src`, the clone's walk loads the
  developer's package, and the witness says so:
  `FAILED: the walk runs the clone's own code, not the developer's
  E:\LabCairn\.claude\worktrees\infallible-leavitt-c9d173\src\labcairn\__init__.py`.
  **With `PYTHONPATH` unset: 17 passed.** The witness was right, and it was
  catching the reviewer.
- `test_readme_accuracy.py::test_the_readme_documents_only_commands_that_exist`
  — a consequence of the same run: the README's commands are read against a
  project whose `pyproject.toml` was mid-merge.
- **the two `test_pilot_runbook.py` failures in the second run** — both died
  with exit code **`0xC000012D`** (`STATUS_DLL_NOT_FOUND`, a Windows loader
  failure) on a subprocess spawned from the **shared**
  `E:\LabCairn\.venv`, while `tests/test_readme_accuracy.py` was running
  `uv sync` and `uv run` in the same suite and rebuilding the environment
  underneath it. The test **passes 3 times out of 3** standalone
  (measured), and the whole file passes (41 passed).

**So the machine's own state accounted for 6 of the 19** in the first run
(and for the two that appeared in the second), and the tree accounted for
**13**: nine of class 1, two of class 2, one of class 3, one of class 4.

**And that is a finding about how the suite is run, not only about this
tree.** A single `PYTHONPATH` cannot serve this suite: two witnesses need
it set (the worktree's `src`, so the tree under test is the tree under
test) and two need it unset (the wheel witness, which installs into a clean
venv, and the outsider walk, which must load the *clone's* code). The
suite's own CI sets neither, and **CI is green on both** — so the two
`PYTHONPATH`-sensitive witnesses never see the conflict locally, and a
local whole-suite run that sets it will always be red on them. Add to that
the **shared venv** (`uv sync` rebuilding `E:\LabCairn\.venv` under a
running suite) and the **remote refs** (see the third finding), and the
suite has **three** environment couplings, none of which a runner shows.

## The third finding: two witnesses answer "what does this tree have?" differently

**A later whole-suite run produced a different verdict from the same tree,
and the reason is that the tree's two witnesses do not ask the same
question.**

The run reported **17 failed, 6834 passed** where the earlier run on the
same branch reported **19 failed, 6832 passed**. The two `test_record_citations.py`
failures **went green** and two `test_pilot_runbook.py` failures appeared.
Neither difference is the tree changing — the tree did not change between
the runs. The difference is **which refs exist**.

### The two rules, side by side

| witness | what counts as "this repository has it" |
| --- | --- |
| `tests/test_record_citations.py` | `HEAD` **plus every remote branch and every tag** — `git rev-list --objects HEAD $(for-each-ref refs/remotes refs/tags)` |
| `tests/test_ci_shard_coverage.py` | **`HEAD` alone** — `git merge-base --is-ancestor <rev> HEAD` |

**Measured on this tree, right now:**

```
reachable from HEAD alone      : 15136
reachable from HEAD+remotes    : 25472
difference (remotes only)      : 10336
```

**Ten thousand three hundred and thirty-six objects are reachable only
through a remote ref.** The rewritten lineage — the one `ce6cc382`
re-pointed the records at — is exactly such an object: on this branch it
is **not** an ancestor of `HEAD`; it is reachable only through
`origin/claude/batch-22-cards`.

So the two witnesses gave opposite verdicts about the same tree:

```
tests/test_record_citations.py          → green (the ids are on a remote ref)
tests/test_ci_shard_coverage.py         → red   (the ids are not on HEAD)
```

**And that is not a contradiction to be resolved by picking one.** Each
witness's rule is right for its own question, and the tree's own
documentation says so:

- The citation witness's docstring: *"**`HEAD`, the remote branches and the
  tags.** Local branches other than the one checked out are not included:
  a window's unpushed branch is not a place a clone can look."* — **It
  answers "what will a clone of this repository have?"**
- The shard witness's docstring: *"The commit the costs were measured at
  must be an ancestor of HEAD... **The anchor is a pointer into the
  history**, and a merge can move the work it points at."* — **It answers
  "is this anchor a revision of the tree as it stands?"**

**The gap between them is the finding.** A record's anchor that names a
revision a *clone* will have, but that is **not** in the tree as it
stands, is a claim the citation witness accepts and the shard witness
refuses — and **the tree can be green on one and red on the other for the
same bytes**. The witness ledger's rule is the one that applies: *a value
that can change is re-measured, not carried forward.* An anchor that means
different things to two of the tree's own witnesses is a value whose
meaning has changed.

**On `main` the two agree**, because the rewritten lineage was merged into
`main`'s own history (`405f6019`, `01796c96`): `46d17b6` **is** an
ancestor of `main`'s `HEAD`. The divergence exists only on a branch that
carries the re-pointed records without the history they point at — which
is, precisely, the shape this batch's merge had.

### The two `test_pilot_runbook.py` failures

**Not a tree defect — the machine.** Both failed with exit code
**`0xC000012D`** (`STATUS_DLL_NOT_FOUND`), a Windows loader failure, on a
subprocess spawned from the **shared** `E:\LabCairn\.venv`:

```
AssertionError: the collector refused:
assert 3221225773 == 0
```

`tests/test_readme_accuracy.py` runs `uv sync` and `uv run ...` during the
same suite, and `uv` rebuilds the environment it finds. The witness that
builds a clean venv for the wheel and the witness that must load the
*clone's* code are the two that a shared `PYTHONPATH` breaks; this third
one is broken by a **shared venv being rebuilt underneath it**. The test
**passes 3 times out of 3** standalone (measured), and the whole file
passes (41 passed).

**So the whole suite has three environment couplings, not one**: the
`PYTHONPATH`, the shared venv, and the **remote refs**. CI sets none of
them and is green, so none of the three is visible on a runner — and a
local whole-suite run will always be red on some of them.

## The other claims, tested

The batch makes many claims. These were checked against the tree as it
stands.

| claim | where it is made | still true? |
| --- | --- | --- |
| The report path's contract: a report over a source whose bytes moved is **refused**, not written and marked stale | batch-20's review | **yes** — `tests/test_report_evidence_gate.py`, `tests/test_dangling_source_read_faces.py`, `tests/test_attest_source_presence.py`: 13 passed |
| The demonstration carries the contract | batch-24's review | **yes** — `examples/g4_exit_demo.py` draws the refusal; `tests/test_readme_accuracy.py`: 31 passed |
| Every new test file is in a shard | `tests/test_ci_shard_coverage.py` | **yes** — all 32 added test files are in a shard; the four new files not in one (`tests/child_encoding.py`, `tests/cjk_run_classes.json`, `tests/deadline_support.py`, `tests/store_family_support.py`) are **helper modules, not test files**, and correctly carry no shard |
| Every Python file the repository ships is held to the type checker | batch-25's review | **yes** — `tests/test_type_check_scope.py` passes |
| No witness is lost by the merge | the ledger | **yes, with one rename** — `scripts/witness_ledger.py 6b8e09fd HEAD` reports **1 lost**, and it is a **rename**: `test_no_product_operation_runs_the_ledger_checks` → `test_only_the_layers_operation_runs_the_ledger_checks`, both in `tests/test_threat_model.py`. The new witness's own docstring says the claim was inverted when the verify door was wired, and the direction is now *"one module reaches the writer, and it is the layer's operation"*. The new witness reads the tree with `ast` and watches **both** the import and the call |
| The rewrite is a tool in the tree, with ten arms each mutation-checked | batch-35's review | **yes** — `scripts/rewrite_history.py`, `tests/test_history_rewrite.py`; `git-filter-repo` is now a declared test-time dependency (`pyproject.toml`), which is what the ten arms needed |
| R3: no arm of the batch's new witnesses is skipped | batch-35's review | **yes** — the only `skipif` among the batch's new witnesses is `tests/test_history_rewrite.py`'s `needs_filter_repo`, and `git-filter-repo` **is** available here: **15 passed**, no skips. The skip's own reason says *"git-filter-repo is a declared dev dependency; if this skip is reported, the environment did not get it"* |
| R5: the threat model's write enumeration matches the tree | batch-36's review | **yes** — `tests/test_threat_model.py`: 40 passed |
| R7: the batch's witnesses reach the code path they watch | batch-24's review | **yes, where checked** — `tests/test_type_check_scope.py`, `tests/test_surface_status_reach.py`, `tests/test_history_rewrite.py`, `tests/test_outsider_claim_count.py`: 33 passed |
| The tree's lint and format gates are clean | every review | **yes** — `ruff check .`: *All checks passed*; `ruff format --check .`: *607 files already formatted* |
| The tree is clean under `mypy --strict` | every review | **yes, on this machine** — 23 errors, every one of them a **missing third-party stub** (`pydantic_ai`, `openpyxl`), in files **the batch did not change** (10 of the 10 error files are unchanged by the batch; `tests/test_material_ingest.py` changed but its two errors are `openpyxl` stubs). The local `.venv` has neither `pydantic-ai-slim` nor `types-openpyxl` installed, so this is an environment gap, not a tree defect. **It cannot be judged here** — see below |

## What I could not judge, and why

- **`mypy --strict` clean.** The local `.venv` lacks `pydantic-ai-slim` and
  `types-openpyxl`, both of which `pyproject.toml` declares, so the checker
  cannot see `pydantic_ai.*` or `openpyxl` and reports 23 `import-not-found`
  / `import-untyped` / `unused-ignore` errors that are **all** missing-stub
  errors. Nine of the ten affected files are unchanged by this batch, so the
  errors are not the batch's — but **the claim "the tree is clean under
  `mypy --strict`" was not confirmed on this machine**, and a reviewer with
  the dependencies synced would have to confirm it.
- **The whole-suite run** — **it did finish, twice.** Run 1: **19 failed,
  6832 passed, 39 skipped**, 4820 s. Run 2, on the same tree after the
  integrating session's pushes: **17 failed, 6834 passed, 39 skipped**,
  4390 s. **The tree did not change between them**, and the difference is
  the third finding: the two citation failures went green because the
  rewritten lineage had become reachable through a **remote ref**, and two
  `test_pilot_runbook.py` failures appeared because the **shared venv** was
  rebuilt underneath the suite. Six of run 1's failures are this machine's
  state and thirteen are the tree's.
- **The shard costs.** `.github/ci-shards.json` carries `measured_at`
  `f0187a5f`, which is not an ancestor of `HEAD` — so the costs are anchored
  at a revision the tree does not have, and no re-measurement can be run
  until that is fixed. **The shard costs are owed to a runner** and cannot
  be re-anchored until the anchor is a revision the tree has. (On `main`
  at `ad8be7f3` the rewritten lineage has been merged and `f0187a5f` is
  reachable again, so the re-measurement can run.)
- **Whether the 550 dangling ids are *only* the merge's doing.** They are:
  of the **555** distinct ids the witness names, **550** are reachable from
  the rewritten lineage and from no other ref, and the other **5** are the
  delivery side's own, which the record already accounts for. The witness's
  scope (`docs/acceptance`, `docs/handoff`, `docs/plans`) is where they are
  cited. The wider scan's **575** distinct unreachable anchors include the
  same population plus twenty more that the witness's citation shapes do
  not read.

## Where each finding went

| finding | where it goes |
| --- | --- |
| **The merge left the documents pointing into a dropped history** — 1206 citations, 550 of them reachable only from the rewritten lineage | **closed on `main`** — the integrating session merged the rewritten lineage (`405f6019`, `01796c96`), which is the first of the three ways out named here, and the citations witness is green |
| **`measured_at` names a revision that is not an ancestor of `HEAD`** | **closed on `main`** — with the rewritten lineage merged, `f0187a5f` is reachable again |
| **The witness's literal and the document's id disagree** | **the witness's own file** — and the fix is *not* to re-point the literal to the rewritten id, which would break at the next rewrite. Read the revision from the document. **Still red on `main`** |
| **The two witnesses ask "what does this tree have?" differently** — `HEAD` + remotes + tags, against `HEAD` alone. 10336 objects are reachable only through a remote ref, so the tree can be green on one witness and red on the other for the same bytes | **the tree's own question** — it needs one answer, and the tree's rule (*a value that can change is re-measured*) says an anchor whose meaning differs between two of the tree's own witnesses has changed meaning. **On `main` the two agree**, because the rewritten lineage is in `main`'s own history |
| **`_COMMIT_FLOOR` of 400 is unreachable while the records cite a dropped lineage** | **closed on `main`** — the citations witness is green, so the floor holds again |
| **The record's §6 reading of 18 dangling citations** | **the record** — it was taken before the merge and describes the rewritten branch, not the merged tree |
| **An anchor carried forward across a change to the file it points at** (`THREAT-MODEL.md:870` says `pyproject.toml:401`; the marker is at 417) | **closed on `main`** |
| **A later window's record's `**Tree:**` id trips an earlier window's phone-number pattern** | **closed on `main`** (`5187fe53`) — the pattern now holds the quoted spans out |
| **The report path's refusal contract** | already closed — batch-20's review; confirmed again here |
| **The one lost witness** | already closed — it is a rename, and the new witness watches the property the new claim states |
| **The shard costs** | owed to a runner — `measured_at` now names a reachable revision, so `python .github/remeasure_shards.py <run-id>` can run |
| **`mypy --strict` clean** | unconfirmed here — the local `.venv` lacks two declared stub packages; the claim needs a machine with `uv sync` done |

## Commands run, and their real results

Read from the command's own exit status, never from a pipe.

| command | result |
| --- | --- |
| **the whole suite, run 1** (`pytest -q`) | **exit 1** — **19 failed**, 6832 passed, 39 skipped, 4820 s |
| **the whole suite, run 2** (`pytest -q`, same tree, after the integrating session's pushes) | **exit 1** — **17 failed**, 6834 passed, 39 skipped, 4390 s — the two citation failures went green and two `test_pilot_runbook.py` failures appeared; **the tree did not change between the runs** |
| `ruff check .` | **exit 0** — *All checks passed!* |
| `ruff format --check .` | **exit 0** — *607 files already formatted* |
| `mypy --strict` | **exit 1** — 23 errors, all missing-stub (`pydantic_ai`, `openpyxl`), in files the batch did not change; see above |
| `pytest tests/test_ci_shard_coverage.py` | **exit 1** — **3 failed**, 45 passed |
| `pytest tests/test_record_citations.py` | **exit 1** — **2 failed**, 15 passed |
| `pytest tests/test_ci_shard_coverage.py` **at the base commit** `6b8e09fd` | **exit 1** — 1 failed (*a different one*), 47 passed; the three failures above **pass at base** |
| `pytest tests/test_record_citations.py tests/test_ci_shard_coverage.py` **at the delivery side** `2b83cbc0` | **exit 1** — 1 failed (the 6-citation one), **64 passed**; the three shard failures **do not fire** |
| `pytest tests/test_status_consistency.py tests/test_first_release_record.py` **at the base commit** `6b8e09fd` | **exit 0** — **568 passed** |
| `pytest tests/test_status_consistency.py tests/test_first_release_record.py` **on this branch** | **exit 1** — 6 failed, 715 passed |
| `pytest tests/test_report_evidence_gate.py tests/test_dangling_source_read_faces.py tests/test_attest_source_presence.py` | **exit 0** — 13 passed |
| `pytest tests/test_readme_accuracy.py` | **exit 0** — 31 passed |
| `pytest tests/test_threat_model.py` | **exit 0** — 40 passed |
| `pytest tests/test_type_check_scope.py tests/test_surface_status_reach.py tests/test_history_rewrite.py tests/test_outsider_claim_count.py` | **exit 0** — 33 passed |
| `pytest tests/test_history_rewrite.py -rs` | **exit 0** — 15 passed, **no skips** |
| `pytest tests/test_pilot_records_carry_no_names.py` | **exit 1** — 1 failed (the phone-number false positive), 419 passed |
| `pytest tests/test_outsider_path.py` | **exit 1** — 4 failed, 13 passed |
| `pytest tests/test_outsider_path.py` **with `PYTHONPATH` unset** | **exit 0** — **17 passed** |
| `pytest tests/test_no_reference_leakage.py` | **exit 1** — 1 failed, 110 passed — **the failure is this review's own `PYTHONPATH`**, not a tree defect: the witness builds a clean venv and installs the wheel into it, and the editable install shadows the wheel. With `PYTHONPATH` unset: **exit 0 — 1 passed** |
| `python scripts/witness_ledger.py 6b8e09fd HEAD` | **exit 1** — 1 lost, reported as a rename; 262 added; 4289 → 4550 test functions |
| `pytest tests/test_ci_shard_coverage.py tests/test_record_citations.py` **on `main` at `ad8be7f3`** | **exit 1** — 2 failed (the two class-2 ones), 63 passed |
| `pytest tests/test_status_consistency.py tests/test_first_release_record.py tests/test_record_citations.py` **on `main` at `ad8be7f3`** | **exit 0** — **705 passed** |
| `pytest tests/test_pilot_records_carry_no_names.py` **on `main` at `ad8be7f3`** | **exit 0** — **434 passed** |

**One correction to the tree's own practice, recorded here so it is not
rediscovered:** `PYTHONPATH` must name **this checkout's** `src`, not the
main checkout's. `tests/test_application_layer.py` (line 742) watches
exactly this — *"put this checkout's src first on PYTHONPATH"* — and a run
with `PYTHONPATH=E:\LabCairn\src` inside this worktree fails that witness
with *"measuring another tree"*. The task's own instruction names the main
checkout's path, and following it makes a green tree look red.

**And the converse, for the one witness that wants no `PYTHONPATH` at
all:** `tests/test_no_reference_leakage.py::test_wheel_installs_clean_and_imports`
builds a clean venv and installs the wheel into it, and with `PYTHONPATH`
set the editable install shadows the wheel — the witness says so itself:
*"The editable install of the working tree shadowed the wheel, so this
assertion proved nothing."* It passes with `PYTHONPATH` unset. **A run of
the whole suite therefore needs two environments**, and a single
`PYTHONPATH` cannot serve both.

## Where the batch stands now

**This review was written against `820f569a`. The integrating session has
since merged it into `main` and repaired the tree.** The measurements
above are the ones that were true of the branch as this review found it;
this section says what is true of `main` now, so a reader does not chase a
defect that is already closed.

`main` has taken the **rewritten lineage** — `405f6019` (*Merge the
rewritten line, so the tip the records name is reachable again*) and
`01796c96` (*Merge the line that carries the re-pointed records, so the
revisions they cite are reachable*). **That is the first of the three ways
out this review named**, and it is the one that keeps the rewrite: the
records' ids now name revisions the tree has, so the re-pointing is
correct rather than undone.

Measured on `main` at `ad8be7f3`:

| witness | on `820f569a` (this branch) | on `main` at `ad8be7f3` |
| --- | --- | --- |
| `tests/test_record_citations.py` | 2 failed | **705 passed** (with `test_status_consistency.py` and `test_first_release_record.py`) |
| `tests/test_ci_shard_coverage.py` | 3 failed | **2 failed** |
| `tests/test_pilot_records_carry_no_names.py` | 1 failed | **passed** |
| `tests/test_status_consistency.py` | 4 failed | **passed** |

**So of the five classes, three are closed on `main`** — class 1 (the
records name revisions the tree does not have), class 3 (the anchor drift),
and class 4 (the phone-number false positive).

**Two failures remain on `main`, and they are class 2** — the witness's own
literals:

```
FAILED tests/test_ci_shard_coverage.py::test_the_job_count_reader_fails_for_a_record_left_behind_by_the_matrix
FAILED tests/test_ci_shard_coverage.py::test_the_live_pointers_job_counts_are_watched_too
```

**These are the ones this review says are the witness's own file**, and the
fix is the one the tree's own record already named: *read the revision from
the document rather than carrying it as a literal.* The documents are right
now — `CLAUDE.md` names `46d17b6`, which **is** reachable from `main` — and
the witness's source still names the pre-rewrite ids (`d8f5788` at lines
3862 and 3951, `6cdd89d` at line 3792).

**And the order matters.** Fixing the witness by re-pointing its literals
to the *rewritten* ids would work today and break at the next rewrite,
because the literal would again be a value carried forward across a change
to the thing it names. Reading the revision from the document is the fix
that survives.

## The finding, in one sentence

**Every window in this batch did its own job correctly, and the merge of
them produced a tree whose own records cite a history the tree does not
have — which is the one class of defect a per-window review cannot find,
and which the tree's own witnesses found and are still finding.**

**And the tree's own witnesses do not agree with each other about what
"this tree has" means** — one reads `HEAD` and the remote branches, the
other reads `HEAD` alone, and 10336 objects are reachable only through a
remote ref. That is the second class of defect a per-window review cannot
find, and it is why two whole-suite runs on the same tree disagreed.
