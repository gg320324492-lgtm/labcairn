# The next batch's working agreement

**Written:** 2026-11-30.
**For:** the next batch of parallel windows — the executors who will each take
one window, and the reviewer who will read the result.
**Derived from:** the batch of 2026-11-28 → 2026-11-30 (sixteen parallel
windows, one merge, one pull request), read at once rather than window by
window. That reading is `docs/acceptance/whole-batch-review-2026-11-30.md`
(commit `955af3f1`).
**Checklist it sits beside:** `docs/review-checklist-2026-11-14.md` (R1–R8).

**What this document is.** A set of rules the next batch works by, each with
the failure it prevents, the instance of it in the batch that is being
prevented, and the question a reviewer asks when a window's work looks like
it followed the rule. **Every rule here has a witness** — a test that goes
red when the rule is broken — and the witness is named beside it. A rule
without a witness is a suggestion, and this document says which is which.

**What this document is not.** It is not a design document and it does not
change the product. It is about how a batch of windows works together, and
about the ways a batch's work can be *correct window by window and wrong
once merged*.

---

## The three failures this batch is written from

### 1. The defect was in the merge, and no window held it

**Measured.** The batch's final merge `897a0517` has two parents:
`c4b05f3e` (the branch side, carrying the history rewrite's re-pointing
commit `f912fe50`) and `ec9308ee` (the delivery side, which does not). The
merge carried the **re-pointed records** and dropped the **rewritten
lineage** they point at. So the tree held documents whose citations named a
history it did not have.

| | merged tree `897a0517` | delivery side `ec9308ee` | base `a0b4bbe6` |
|---|---|---|---|
| citations naming a thing the tree lacks | **1206** (555 distinct) | **6** | the witness did not exist yet |
| distinct unreachable anchors in the records | **575** (1286 citations) | — | **9** (33) |
| `tests/test_ci_shard_coverage.py` | **3 failed**, 45 passed | green | 1 failed (a different check), 47 passed |
| `tests/test_record_citations.py` | **2 failed**, 15 passed | 1 failed (the 6), 64 passed together | did not exist |

**The tree was green before the merge and red after it.** Each of the sixteen
window reviews passed, because a review that sees one window cannot see a
merge. **The gap is structural, not a matter of care.**

### 2. A witness was too wide, and caught a commit id as a phone number

`tests/test_pilot_records_carry_no_names.py` searches the pilot's records for
identifier shapes. Its phone-number pattern is
`(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)`. **A git object id is forty
hexadecimal characters, and it carries eleven digits in a row by chance** —
which is the shape of a phone number. The lookarounds do not save it: they
guard against *digits*, and the characters flanking the run inside a hex id
are *letters*.

The failure was real and measured: **one failure** in the whole-suite run
(`19 failed, 6832 passed, 39 skipped`, 4820 s), in the class the review calls
*"a witness too wide, catching a commit id as a phone number"*.

**The rule it settled:** **a code span is quoted material.** A digest in a
code span is quoted, not asserted, so the text inside the span is not the
record's own prose. **The prose outside the span is still searched**, so a
number the record actually states is still a finding.

### 3. Two witnesses answered "what does this repository have?" differently

**Measured.** Two whole-suite runs of the *same tree* disagreed: **19 failed,
6832 passed** on one run, **17 failed, 6834 passed** on the next. **The tree
did not change between them.** The two `test_record_citations.py` failures
went green because the rewritten lineage had become reachable **through a
remote ref**, and two `test_pilot_runbook.py` failures appeared because the
**shared venv** was rebuilt underneath the suite.

The cause is that the two witnesses ask different questions:

| witness | question |
|---|---|
| `tests/test_record_citations.py` | is it reachable from `HEAD` **+ every remote branch + every tag**? |
| `tests/test_ci_shard_coverage.py` | is it an **ancestor of `HEAD`**? |

**Measured on that tree:** 15136 objects reachable from `HEAD` alone, 25472
from `HEAD` + remotes — **10336 objects reachable only through a remote ref.**
A revision in that gap is **accepted by one witness and rejected by the
other**: the same bytes are green to one and red to the other.

**Two rules that are each right for their own question are not the same
rule.** The seam between them is where a red build hid.

### And two smaller things, which are also true

- **A witness that carries a revision as a literal falls behind the tree** the
  moment the thing it points at moves. The tree's own rule already says the
  fix — *a value that can change is re-measured, not carried forward* — and
  the structural form of that fix is: **read the revision from the document**,
  not from the witness's source.
- **A failure only a runner can make is a question about the machine**, not
  about the platform. A subprocess that cannot find a writable temporary
  directory is a fact about that runner's filesystem, not about Windows or
  about Linux.

---

## The rules

Each rule below says: **what it is**, **which failure it prevents**, **where
in this batch that failure happened**, **what a reviewer asks** when a
window's work looks like it followed the rule, and **which witness holds it**.

A **rule** is something the tree can hold you to: a witness can go red when
it is broken. A **suggestion** is good practice that no test can enforce, and
this document says which is which rather than implying every line is
enforceable.

---

### R1 — The merge is the unit of review, and it is re-read as a whole

**What it is.** After a batch merges, the **merged tree** is read as one
tree: every claim the batch's records make is checked against the tree as it
stands. A per-window review cannot do this, and a green set of per-window
reviews is not evidence about the merged tree.

**Which failure it prevents.** The 1206 dangling citations of failure 1 —
every one of which was invisible to all sixteen window reviews.

**Where it happened.** The 2026-11-28 → 11-30 batch. Sixteen window reviews
(`docs/acceptance/batch-21-review-2026-11-28.md` through
`batch-36-review-2026-11-30.md`), all passed. The merged tree was red.

**What the reviewer asks.** *"I have read each window's work. I have not read
the merge. Is there a claim in these records that is true of each window's
tree and false of the tree they became?"* — and then: **read the merged
tree**, do not reason about it from the windows.

**The witness.** `tests/test_next_batch_merge_review.py` — the merged tree's
records are scanned for anchors the merged tree does not have, which is the
mechanism that produced the 1206.

**Rule, not suggestion.** A witness can hold it.

---

### R2 — Every anchor a record names must be a revision the tree has, and there is one question

**What it is.** Two halves.

**The first half: the anchor must exist.** A record that names a revision
names **a place a reader can go**. A revision that is in no ref of the
repository is not a place a reader can go, and a sentence that names it
sends the reader nowhere.

**The second half: there is one question.** "Does this repository have
revision X?" must have **one answer in this tree**. A witness may not
answer it for its own purpose with a rule another witness does not use.

**Which failure it prevents.** Failure 3 — the seam. And the part of failure 1
that the records' own anchors contribute to.

**Where it happened.** The batch's merged tree named **555 distinct ids** the
tree did not have, over **575** unreachable anchors; the two witnesses
disagreed about 10336 objects.

**What the reviewer asks.** *"Which question is this witness asking — the
clone's, or this branch's?"* And: *"when this record names a revision, does
that revision resolve in the tree the record is in?"*

**The witness.** `tests/test_next_batch_merge_review.py`.

**Rule, not suggestion.** A witness can hold it.

#### A note on which question, because it is the crux

The two questions in the tree today are **both right, and they are different
questions**:

| question | command | who asks it |
|---|---|---|
| **the clone's** — *can a clone of this repository reach it?* | `git cat-file -e` for existence, `git rev-list --objects HEAD` + every `refs/remotes/*` + every tag for reachability | a record's citation: a reader clones the repository and follows the link |
| **this branch's** — *did this tree grow out of it?* | `git merge-base --is-ancestor <rev> HEAD` | the shard costs: the costs describe *this* tree, and a revision this tree did not grow out of is not a tree the costs are about |

**The rule is that each witness must say which one it is asking**, and that a
witness asking one must not be read as a witness about the other. The
merge-review witness asks the **clone's** question, because a record's
citation is a promise to a reader who clones.

---

### R3 — A witness does not carry a revision as a literal; it reads it from the document

**What it is.** When a witness needs a revision, it **reads it from the
document that records it** — the shard file's `measured_at`, the reading
file's `read_at_revision` — rather than carrying it in its own source. The
tree already states the rule this serves: *a value that can change is
re-measured, not carried forward.* Carrying it as a literal is the same
mistake with the same consequence: the literal does not move when the
document does.

**Which failure it prevents.** The witness that falls behind the tree the
moment the revision it names moves — the class the batch review calls *"the
rewrite's blind spot"*. In the batch, `tests/test_ci_shard_coverage.py` still
carried the **pre-rewrite** ids while the documents named the **rewritten**
ones. **The documents were right and the witness was behind.**

**Where it happened.** The batch's merged tree, class 2 of the suite
measurement: **2 failures** from the witness's literal and the document's id
disagreeing.

**What the reviewer asks.** *"If the document's anchor moved yesterday, what
does this witness do?"* If the answer is "nothing, because the id is in the
witness's source", the witness is behind.

**The witness.** `tests/test_next_batch_anchor_staleness.py` — it watches that
the anchors the tree's own witnesses use are **read from their documents**, and
that an anchor a witness carries as a literal is flagged.

**Rule, not suggestion.** A witness can hold it.

---

### R4 — A code span is quoted material; the prose outside it is still searched

**What it is.** A **code span** — the text between two backticks — is
**quoted**, not asserted. A witness that scans records for identifier shapes
does not search inside a code span. **The prose around the span is searched
in full**, so a number the record actually states is still a finding.

**Which failure it prevents.** Failure 2 — the commit id read as a phone
number.

**Where it happened.** The batch: `tests/test_pilot_records_carry_no_names.py`
was red about a number **nobody wrote**, because a forty-hex digest carried
eleven digits in a row.

**What the reviewer asks.** *"If a record stated a phone number in prose, would
this witness still catch it?"* — and the converse: *"if a record cited the
commit it sits on, would this witness go red about it?"* A witness that
answers "no" to the first is too wide. A witness that answers "no" to the
second is too narrow, and has thrown away the property it was written for.

**The witness.** `tests/test_next_batch_quoted_material.py` — it checks both
directions, and it checks that the rule is applied **everywhere** the
identifier-shape scan runs, not in one file.

**Rule, not suggestion.** A witness can hold it.

**The state of this rule today, measured.** The rule landed in **one of the
three places** that run the phone-number pattern:
`tests/test_pilot_records_carry_no_names.py` had `CODE_SPAN` and applied it;
`tests/test_pilot_decisions.py` and `tests/test_pilot_runbook.py` had **zero
occurrences** of it. The rule was right and it was **incompletely applied**,
which is exactly the shape of failure 1 at a smaller scale.

**This window repaired the other two.** Both siblings now carry the same
`CODE_SPAN` constant and remove the spans before they scan, in the same shape
the first file already used, and the prose around a span is still searched.
`tests/test_next_batch_quoted_material.py` holds all three in place, so the
rule cannot be applied in one place and forgotten in the others again.

**The repair is measured, not asserted.** Before it, the new witness was
**red on the two sites**; after it, all three pilot witnesses pass
(**544 passed**) and the new witness is green. The repair was also
mutation-checked: removing the span removal from
`tests/test_pilot_records_carry_no_names.py` turns the new witness red again
with the site's name in the message.

---

### R5 — A failure only a runner can make is a question about the machine

**What it is.** When a failure appears on one machine and not on another, and
the machine is not the one the batch is shipping to, **the question to ask is
about the machine** — its filesystem, its environment, its state — and not
about the platform and not about the tree. **And the same run has to be
reproduced before it is believed**: a run showing a failure is re-measured
with a different arrangement before the number is taken as true.

**Which failure it prevents.** The batch's class 5, **five artifacts of the
machine, not of the tree**: the wheel witness shadowed by an editable
install; the readme witness resolving `uv` to the **main checkout**, which at
that moment carried **a concurrent session's merge-conflict markers**; and the
four outsider-walk failures, which were the witness **correctly catching the
reviewer** — the walk loaded the developer's package because `PYTHONPATH`
pointed at the worktree.

**Where it happened.** The batch, whole-suite run 1.

**What the reviewer asks.** *"Which machine made this failure, and what was
that machine's state at the time?"* And: *"has this run been reproduced on a
machine whose state I know?"*

**The witness.** `tests/test_next_batch_runner_only_failures.py` — it watches
the tree's own **machine-coupling witnesses** and says which environment each
one needs, so a failure in them is read as the machine's state rather than as
the tree's.

**Suggestion, not a rule.** The tree cannot hold a window to this one: the
failure is by definition not reproducible on the machine doing the review.
What the tree *can* do is make the coupling **legible**, and that is what the
witness is for. **It is a suggestion with a witness attached**, and this
document says so rather than pretending otherwise.

---

### R6 — The batch's cost is paid once

**What it is.** One review of the merged tree, at the end of the batch, and
**one** pull request and **one** run for the whole batch. Not a review per
window and not a pull request per window. A per-window review still happens —
each window's own work is still read — but the **merged** reading happens
once, at the end, because that is the only reading that can see a merge.

**Which failure it prevents.** The cost itself: a run is the most expensive
thing this project does, and a run per piece spends it on pieces rather than
on the body of work.

**Where it happened.** The batch of 2026-11-28 → 11-30 already worked this
way — sixteen windows, one merge, one pull request — and the whole-batch
review was what made the arrangement pay.

**What the reviewer asks.** *"Is this reading of the merged tree, or a reading
of a window?"*

**No witness.** This is a way of working, and no test can enforce how many
reviews a batch has. It is listed here because R1 depends on it: **the
merged reading has to happen**, and this is what makes it happen.

**Suggestion, not a rule.**

---

### R7 — A number about the tree is measured in an environment the tree declares

**What it is.** A whole-suite count is a measurement **of an environment
measuring a tree**, and the environment has to be the one the tree declares
before the count means anything. Three things have to be true at once:

1. **the interpreter's own environment** — the shared venv at
   `E:\LabCairn\.venv` carries a `.pth` pointing at the **main checkout's**
   `src`, so in a worktree it resolves `labcairn` to the wrong tree, and
   `tests/test_scaffolding.py::test_core_resolves_inside_the_source_tree`
   fails in **every** worktree for that reason and no other;
2. **the dependency closure** — the NOTICE census closes against **the
   installed closure** (159 rows), and `git filter-repo` is a **declared dev
   dependency** whose absence makes the ten rewrite arms *skip*, so the
   witness that watches the skip goes red;
3. **the type markers** — `mypy --strict` reads `py.typed`, and a package
   installed **without** its marker is invisible to the checker, so the tree
   reads as untyped when it is not.

**The correct way to build it.** `uv sync` from the lockfile, into the
worktree's own environment:

```
uv venv --python 3.12 E:/labcairn-local/tmp/venv-wt
cd <worktree>
UV_PROJECT_ENVIRONMENT=E:/labcairn-local/tmp/venv-wt uv sync --all-extras --group dev
```

**Not `uv pip install`.** A hand-built environment omits the dev group and
the rest of the lockfile, and the omissions are **silent**: the suite runs,
and the missing things show up as *failures in the tree* that are not the
tree's.

**And not `PYTHONPATH`.** Setting `PYTHONPATH=<worktree>/src` makes the
editable install **shadow the clean venv** the wheel witness builds, and
**22 tests go red together** — in `tests/test_outsider_path.py`,
`tests/test_no_reference_leakage.py` and `tests/test_evaluation_harness.py`.
**CI does not set `PYTHONPATH`**, so a run that sets it measures something
the runner never does.

**Which failure it prevents.** The batch's class 5, and a specific instance
of it. **Measured 2026-11-30**, on a tree whose content was identical to
`main`'s: a whole-suite run reported **4 failed, 6928 passed, 50 skipped**,
and **all four were the environment**:

| the failure | what it actually was |
|---|---|
| `test_history_rewrite.py::test_the_rewrite_arms_are_not_skipped` | `git-filter-repo` is a **declared dev dependency** and was not installed, so the ten rewrite arms **skipped** and the watcher of the skip failed |
| `test_release_workflow.py::test_notice_licence_census_closes_against_the_installed_closure` | the census closes against the **installed closure** — 159 rows, and the environment answered 82 |
| `test_release_workflow.py::test_notice_bundled_licence_files_state_the_clauses_named_for_them` | the same, for the bundled-licence claims |
| `test_type_check_scope.py::test_the_type_checker_is_clean_over_its_scope` | **42 packages were installed without their `py.typed` marker**, so `mypy --strict` reported *"module is installed, but missing library stubs or py.typed marker"* |

**All four reproduce on a tree the change does not touch** — measured on
`e0edfbff` and on `bb5687db` — which is what shows they are the machine's
questions and not the tree's.

**The sharper half, and the one to remember.** The type-check failure was
**repaired by hand** first: the missing markers were copied out of the uv
cache. That made the witness **green** — and it **broke the suite**,
because copying created **26 directories holding nothing but a `py.typed`**,
and those directories **shadowed** the real packages. `logfire` most
visibly: `ImportError: cannot import name 'Logfire' from 'logfire'`, and
**seven test modules died at collection** — `Interrupted: 7 errors during
collection`.

**A repair that makes a failure go away without explaining it is not a
repair.** The rebuild — delete the environment, let `uv sync` make it
again — put **118** `py.typed` markers in place, **exactly the count the
shared venv carries**, and it says why.

**Where it happened.** This batch's own whole-suite runs, on 2026-11-30.

**What the reviewer asks.** *"Which environment produced this number, and
does it satisfy the tree's own declared dependencies?"* And, of any repair:
*"why is this failure gone?"* — a witness that goes green for a reason
nobody can name has been turned off, and the tree's own rule says so: *the
witness must fail for the property.*

**The witness.** `tests/test_next_batch_measurement_environment.py` — it
holds the **environment's own declarations** to the environment: that every
installed distribution's `RECORD` entries exist on disk (which is what
`py.typed` is), and that the environment the tree declares is the one the
tree's own witnesses assume.

**Rule, not suggestion.** Unlike R5, this one **is** reproducible on the
reviewing machine, because the tree's declarations — `uv.lock`,
`pyproject.toml`, the installed `RECORD` files — are all in the tree. A
window that measures in an environment the tree does not declare can be
**held to it**.

---

### R8 — A witness is tested by the tree it will live in, before it is committed

**What it is.** A window's local verification is a measurement of a tree,
and the witness it is about has to be **in that tree** for the measurement to
cover it. So the question a window asks before reporting green is not *"did
the suite pass?"* but *"would the suite have gone red on **this** witness, in
the tree **as committed**?"* A verification that runs before the witness is
committed measured a tree that does not hold the witness — and a green run
over a tree like that is not evidence about the witness.

**Which failure it prevents.** The three 2026-12-01 windows, whose local
verifications were green and whose witness each missed it:

1. **The identity-shape scanner reads Git's index** (`scripts/identity_scan.py`
   reads `git ls-files`), so before its window committed, the scanner, its
   registry, its witness and the record of the hits were *not in the index* —
   the scanner could not see them, and every mutation check and suite
   comparison the window ran measured a tree that did not yet hold the
   witness. After the commit the scanner saw its own registry and its own
   record, and judged them leakers.
2. **A new test and a subprocess call in the scanner had no deadline** —
   caught by the tree's own `tests/test_deadlines.py`, after the window's
   local run.
3. **One witness was registered twice in `tests/evaluation/manifest.py`** —
   caught by `ruff`, after the window's local run.

**One shape, three instances:** the verification ran, and it did not cover
*the witness that will go red*. Each of the three passed its own local run
because the witness was not yet in the tree that run measured.

**Where it happened.** The 2026-12-01 batch — three windows, three separate
deliveries, each correct, each green locally, each missing its own witness.

**What the reviewer asks.** About a new witness: *"is it **in the index** yet
— did you run the verification **after** committing it? Does it have a
**deadline** on every wait? Is it registered in the manifest **exactly
once**?"* — and, about any green local run: *"which tree did that run
measure, and does it hold the witness?"*

**The witness.** `tests/test_next_batch_local_verification_covers_the_red_witness.py`
— two halves, both tree-state properties the tree can hold a window to:
that every witness in the tree is registered in the manifest **exactly
once** (read from the parse, because a dict that names a key twice
evaluates quietly and the evaluated table is the thing that hides the
failure), and that every subprocess wait in the watched directories carries
a deadline. Both halves are mutation-checked: the duplicate registration
and the unbounded wait each turn the witness red.

**What this rule cannot do.** Two things, stated plainly. It cannot make a
window run verification at all — a window that never runs it is invisible
to every test in the tree, and no test can see a window that did nothing.
And it cannot judge that the verification which ran was aimed at the right
tree: the *index* question — "is the witness in the index yet?" — is a
reviewer's question, because no test can see a tree that has not been
committed. The witness holds the two halves that *are* tree-state; the
rest is the reviewer's.

**Rule, not suggestion.** The two halves are tree-state properties, so a
witness can hold them — and the three 2026-12-01 instances are each of them
caught by one of the two halves.

---

### R9 — A wholesale overwrite of a file is checked against what it undid

**What it is.** An operation that takes a file **whole** — a cherry-pick, a
squash, a rebase, a bulk move — can put a file back to a blob that file's own
lineage had already superseded. When it does, the operation must be checked
against what it undid: **the blob it overwrites must be named, and the fix
the tree already had must be the one it came back from.** A commit that
reverts a fix on purpose says so in its subject; the danger is the one that
does not, because its own tools report success.

**Which failure it prevents.** The 2026-12-01 publish. The pick that put the
rewrite tool in the tree (`749c2244`) carried the tool's and its test file's
**earlier drafts**, and reverted both fixes the tree already had — reading
blobs as bytes, and reading the history in batches. The reverted tool then
rewrote two third-party licence files' line endings, and the published `main`
went red on the shell witnesses, on lint and on six shards. The publish
verified the exposure and the citations — both true — and verified neither
the tree's own witnesses nor a CI run.

**Where it happened.** The 2026-12-01 history publish, and the record is
`docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md`.
Nothing in R1–R8 saw it: the pick was one commit, its files were correct
window by window, and the merge was not the unit that broke — the *operation*
was. §6 of that record says the tree's last sentence: it does not lack rules;
it lacks a run of the rules against what is about to be published.

**What the reviewer asks.** *"Which operation overwrote this file whole, and
which fix did it put back?"* — and, of any cherry-pick, squash or rebase that
touches more than one machinery file: *"did the blob each file came back from
have the fixes the tree already had?"* A pick that carries an old draft of a
tool and its test together is the incident's exact shape.

**The witness.** `tests/test_next_batch_wholesale_overwrite.py` — one
`git log --raw` walk over HEAD's first-parent line, keeping each path's
ordered blob list; a commit clobbers a path when it gives that path a blob
the path's own history already carried and then moved away from. Every
clobber inside the machinery scope (scripts, tests, src, the CI's own files,
shell) must be in the declared set, and every declaration must be one the
walk actually finds. Four arms: A proves the detector sees the incident's own
shape in a throwaway repository; B that every machinery clobber is declared;
C that no declaration is invented; D that the scope is load-bearing — drop
`scripts/` and the incident's own clobber leaves the watched set, red.

**Why the scope is machinery and not the whole tree.** A record whose prose
came back to an older draft is a document problem; a tool that came back to
an older draft is the incident. Declaring the records' prose would put every
re-pointing pass in the set and let the declarations rot.

**Rule, not suggestion.** The walk is a measurement of the tree's own
history, so a window can be held to it — and the incident's own pick is in
the declared set with the reason it undid two fixes.

---

## What a window does, in order

1. **Take one file-ownership slice.** The plan's file-ownership map is the
   contract. A window that needs another's file **says so** rather than
   reaching for it.
2. **Write the record and the witness together.** A claim without a witness
   is not a claim the tree holds. A witness that has no record to point at is
   a mechanism that can be neutered.
3. **Register the new test file twice**, or CI will not run it and the
   evaluation harness will not count it:
   - `.github/ci-shards.json` — add the path to one shard **per platform**,
     and add a cost entry for **both** platforms. **Cost 0.0** until a runner
     measures it; `tests/test_ci_shard_coverage.py` refuses to guess a cost
     it has not measured, and re-measuring is
     `python .github/remeasure_shards.py <run-id>`.
   - `tests/evaluation/manifest.py` — add the file name to
     `FILE_ASSIGNMENTS` with the class and clause it belongs to. The
     repository's own gates are filed as
     `(REPOSITORY_CLASS, "repository-gate")`.
4. **Check the anchors the window's records name.** Every revision a new
   record cites must resolve in the tree the record lands in. The check is
   `tests/test_next_batch_merge_review.py`, and it asks the **clone's**
   question: *can a clone of this repository reach it?*
5. **Commit first, then run the suite** — R8. The verification is a
   measurement of a tree, and the witness has to be **in that tree** for the
   measurement to cover it. A run before the commit measured a tree that did
   not hold the witness, and its green is not evidence about the witness. The
   three 2026-12-01 windows each ran green over a tree that did not yet hold
   their witness; the commit is the step that puts the witness in.
6. **Run the suite**, and **read the status from the command** — `cmd | tail`
   returns tail's exit code, and a pipeline hides the status of the command
   that mattered.
7. **Do not push, and do not open a pull request.** The merge is the
   integrator's work. Measure locally and say so: the local run is the
   evidence until a runner says otherwise.

**One thing a window cannot do for itself.** A window's own work can be
right — every window's work was, in the batch that produced this document —
and the **merge** can still be wrong. So a window that has checked its own
anchors has done everything a window can do, and **the merged tree is read
by somebody else**. That is R1, and it is why the merge review is a separate
step and not a thing the window does at the end of its own work.

## The merge, when it happens

1. **Read the merged tree as a whole.** R1. This is the reading the
   per-window reviews structurally cannot do.
2. **Run the merge review.** `tests/test_next_batch_merge_review.py` is the
   mechanical part of that reading.
3. **If a record's anchor does not resolve, the record is wrong** — not the
   tree. The repair is to name a revision the tree has, or to say plainly
   that the revision is gone and why.
4. **One pull request, one run, for the whole batch.**

---

## The witnesses, and what each one is for

| file | holds | how it goes red |
|---|---|---|
| `tests/test_next_batch_merge_review.py` | R1, R2 | the merged tree's records name a revision the tree does not have |
| `tests/test_next_batch_anchor_staleness.py` | R3 | a witness carries an anchor as a literal instead of reading it from its document |
| `tests/test_next_batch_quoted_material.py` | R4 | an identifier-shape scan searches a code span, or stops searching the prose around one |
| `tests/test_next_batch_runner_only_failures.py` | R5 (suggestion) | a machine-coupling witness's environment requirement is no longer legible |
| `tests/test_next_batch_measurement_environment.py` | R7 | an installed distribution lists a file it did not install, a declared dev dependency is missing or unlocked, the workflow drops the dev group, or the environment resolves another tree |
| `tests/test_next_batch_local_verification_covers_the_red_witness.py` | R8 | a witness is registered twice in the manifest, or a subprocess wait in the watched tree carries no deadline |
| `tests/test_next_batch_wholesale_overwrite.py` | R9 | a machinery file is overwritten whole by a blob its own line had already superseded and no declaration says so; or a declaration names a clobber the walk does not find; or the machinery scope is shrunk so the incident's own clobber leaves the watched set |

**Each of these is a mutation-checked witness**: the property it watches is
broken on purpose, the test is confirmed red, and the change is undone. A
witness that cannot be made red is not a witness of that property.

**Measured on 2026-11-30 at `bb5687db`: 4 of 4 mutations turned their
witness red.** The four mutations, and what each one broke:

| rule | the mutation | the witness that went red |
|---|---|---|
| R1, R2 | a record's anchor replaced with a revision the tree does not have | `test_every_anchor_the_records_name_is_one_this_tree_has` |
| R3 | a witness's `MEASURED_AT` changed to the tree's **live** shard anchor | `test_no_witness_carries_a_live_anchor_as_a_literal` |
| R4 | the span removal removed from an identifier scan | `test_every_identifier_scan_treats_a_code_span_as_quoted` |
| R5 | a coupled witness swapped for one that does not name its variable | `test_every_coupled_witness_says_what_it_needs` |

**R7's four mutations, measured on 2026-11-30, and each of them broke the
environment rather than the witness's own source** — which is the point of
this rule: the property is about the environment, so the mutation is
against the environment.

| rule | the mutation | the witness that went red |
|---|---|---|
| R7 | `rich/py.typed` **removed from the installed environment** | `test_every_file_an_installed_distribution_lists_is_on_disk` — *"rich 15.0.0 lists rich/py.typed, and it is not on disk"* |
| R7 | the workflow's `uv sync --frozen` changed to **`--no-dev`** | `test_the_workflow_installs_the_dev_group` |
| R7 | `git-filter-repo` **renamed out of `uv.lock`** | `test_the_lockfile_carries_the_dev_dependencies_the_tree_declares` |
| R7 | the witness run in the **shared venv**, whose `.pth` points at the main checkout | `test_the_environment_is_not_the_main_checkout` — *"labcairn resolved to `E:\LabCairn\src\labcairn\__init__.py`, which is outside this checkout's"* |

**R8's two mutations, measured on 2026-12-01, and each of them broke the
tree rather than the witness's own source** — which is the point of this
rule: the property is about the tree, so the mutation is against the tree.

| rule | the mutation | the witness that went red |
|---|---|---|
| R8 | a witness's registration **duplicated** in `FILE_ASSIGNMENTS` | `test_every_witness_is_registered_exactly_once` — the parse keeps both keys, so the duplicate is visible where the evaluated table hides it |
| R8 | an **unbounded** `subprocess.run` added to the watched tree | `test_every_witness_wait_is_bounded` — the same shape the 2026-12-01 window's new test had |

**R9's four mutations, measured on 2026-12-02 against HEAD, and each of them
broke the tree's history rather than the witness's own source** — which is the
point of this rule: the property is about the operation that overwrites, so
the mutation is against what that operation leaves behind.

| rule | the mutation | the witness that went red |
|---|---|---|
| R9 | the incident's own declaration **removed** from `DECLARED_OVERWRITES` | `test_every_overwrite_the_tree_made_is_declared` — *"749c22441b3a scripts/rewrite_history.py gives b1151bc4ca25 where the line carried 711fe89def08"* |
| R9 | one declaration's blob **changed** to a blob the walk does not find | `test_every_declaration_matches_the_clobber_it_declares` |
| R9 | `scripts/` **dropped** from the machinery scope | `test_the_scope_is_the_machinery_and_not_the_whole_tree` — and arm B with it, because the incident's own clobber then leaves the watched set |
| R9 | the walk's clobber condition **disabled** (`if False:`) | all four arms, including `test_the_walk_sees_the_incidents_own_shape` — a detector that reports nothing is not a detector |

**A note on how the first mutation was tried and rejected.** The first
attempt mutated the **witness's own source** — making the on-disk check
always report nothing — and the witness **stayed green**. That is not a
witness failing to be mutation-checked; it is the mutation being wrong. A
rule about the environment has to be broken **in the environment**, or the
test is not testing the rule. The tree's own rule says it: *the witness
must fail for the property.*

Each mutation was applied, the witness was run, the file was restored, and
the tree's own content was confirmed unchanged afterwards.

**Registering a new test file** is not optional and is not free. Two tests
enforce it:

- `tests/test_ci_shard_coverage.py::test_every_test_file_is_in_exactly_one_shard`
  — *"a file in no shard is a test CI never runs, and every other check would
  stay green while it went."*
- `tests/test_evaluation_harness.py` — every `tests/test_*.py` appears in
  `FILE_ASSIGNMENTS` exactly once. A file that is not filed enters no
  denominator.

---

## Proposals for `CLAUDE.md`, for the owner to decide

**These are proposals.** The owner decides what goes into `CLAUDE.md`; this
section exists so that the decision is easy, not so that it is pre-made.

The seven candidate sentences, in the order they would read:

1. **"A batch is reviewed as a merged tree, not window by window."** — R1.
   The per-window reviews still happen; the merged reading is the one that
   can see a merge, and it is the one that was missing.
2. **"Every revision a record names resolves in the tree the record is in,
   and one question answers 'does this repository have it'."** — R2.
3. **"A witness reads a revision from the document that records it rather
   than carrying it as a literal."** — R3. This one restates, for
   witnesses, the rule `CLAUDE.md` already states for records: *a value that
   can change is re-measured, not carried forward.*
4. **"A code span is quoted material; the prose around it is still searched."**
   — R4.
5. **"A whole-suite count is measured in an environment the tree declares:
   the lockfile's closure, the dev group, and the tree the interpreter
   resolves."** — R7.
6. **"A witness is tested by the tree it will live in, before it is
   committed: run the verification after committing, and the witness is
   registered once with a deadline on every wait."** — R8. This one
   restates, for a window's local verification, the rule `CLAUDE.md`
   already states for measurements: *a value that can change is
   re-measured, not carried forward* — and it adds the half `CLAUDE.md`
   cannot hold, because no test can see a tree that has not been
   committed.
7. **"An operation that takes a file whole — a cherry-pick, a squash, a
   rebase, a bulk move — is checked against what it undid: the blob it
   overwrites must be named, and the fix the tree already had must be the one
   it came back from."** — R9. This one is new on 2026-12-02, and it is the
   sentence the 2026-12-01 incident argues for: R8 says a witness is tested by
   the tree it will live in, and nothing in R1–R8 says that an operation
   which overwrites a file whole must be checked. The tree's own record ends
   with the sentence this one is made of: the tree does not lack rules; it
   lacks a run of the rules against what is about to be published.

**What is deliberately not proposed.** R5 and R6 stay out of `CLAUDE.md` as
rules. R5 is advice the tree cannot enforce and R6 is a way of working that
belongs to the owner and the integrator. `CLAUDE.md` should hold what the
tree can hold a window to.

**R7's proposal is a proposal like the others.** The sentence above is
**proposed, not placed**: whether it goes into `CLAUDE.md` is the owner's
position, and this window's job is to have written it well enough that
putting it in is easy. `CLAUDE.md` was not modified.

**The recipe, in case it is wanted.** R7 carries the commands that build
the environment the tree declares, because a rule that says "measure it
right" without saying how is advice:

```
uv venv --python 3.12 E:/labcairn-local/tmp/venv-wt
cd <worktree>
UV_PROJECT_ENVIRONMENT=E:/labcairn-local/tmp/venv-wt uv sync --all-extras --group dev
```

---

## The measurements this document rests on

Every claim above is a claim about a measurement. These are the measurements,
and where they were taken.

| claim | measured |
|---|---|
| 1206 dangling citations over 555 distinct ids, on the merged tree `897a0517`; 6 on the delivery side `ec9308ee`; 9 distinct unreachable anchors at the base `a0b4bbe6` | the batch review's own measurement, `docs/acceptance/whole-batch-review-2026-11-30.md` |
| the whole suite on the batch's tree: **19 failed, 6832 passed, 39 skipped**, 4820 s; and on the same tree a later run: **17 failed, 6834 passed**, 4390 s | the same document, two runs |
| 15136 objects reachable from `HEAD` alone, 25472 from `HEAD` + remotes, **10336 only through a remote ref** | the same document, on the batch's tree |
| on the tree this document was written on (`bb5687db`, with this document in it): **679** cited commit tokens, of which **165** are full-width; the seam between the two questions is **0**; **3** are neither ancestors of HEAD nor clone-reachable, and all **3** are **short** tokens whose full ids the tree **declares gone** — so the tree's own citation witness is **green** | this session's measurement, `E:\LabCairn\.claude\worktrees\jovial-lumiere-1af10e` at `bb5687db`. **The 679 counts distinct commit tokens the tree's scanner sees**; the tree's documents cite **191** distinct full-width ids in total, of which **165** are commits, **17** are blobs, **5** are trees and **4** are not objects in this tree at all |
| on the tree **before** the sibling branch's repair (`0da594c9`): the same measurement, and the tree's own citation witness was **red** on a revision the rewrite had re-hashed out from under the record | this session's measurement, on `0da594c9`; the repair is `claude/verify-publish-tool` |
| on `main` at `1f7d8930`: **0 of 177** distinct full-width citation tokens are ancestors of HEAD, **165** are reachable from `HEAD` + the remote refs, and **148** are reachable **only** through a remote ref | this session's measurement, on `main` at `1f7d8930`, using the tree's own scanner (`_contexts` and `_line_citations`) over the watched document directories |
| 26 of the 34 distinct 40-hex literals in `tests/` are not ancestors of HEAD — but 14 are **blobs**, 1 a **tree**, 2 are **not objects at all**, and 9 are **commits that are declared absences** (`ABSENCES`, 11 entries, all unreachable, all with a stated reason) | this session's measurement, on `bb5687db`; this is why a rule of the shape *"no hex literal in `tests/` may name a commit the tree lacks"* is red on arrival |
| the code-span rule was applied in **1 of the 3** files that run the phone-number pattern, and **is now applied in all 3** | this session's measurement, before the repair: `test_pilot_records_carry_no_names.py` had `CODE_SPAN` (line 87, applied at line 166); `test_pilot_decisions.py` and `test_pilot_runbook.py` had **zero** occurrences. The repair added the constant and the removal to both, and `tests/test_next_batch_quoted_material.py` now holds all three in place |
| the shard anchor on the tree this document was written on is `92d25692…`, which **is** an ancestor of its own HEAD; on `main` at `1f7d8930` the anchor is `f0187a5f…`, which is **not** | this session's measurement |
| on a tree whose content was identical to `main`'s, a whole-suite run reported **4 failed, 6928 passed, 50 skipped** — and **all four were the environment**: `git-filter-repo` absent so the ten rewrite arms **skipped**; the NOTICE census closing against **82 of 159** installed packages; and **42 packages installed without their `py.typed` marker**, so `mypy --strict` reported *"module is installed, but missing library stubs or py.typed marker"*. **All four reproduce on a tree the change does not touch** (`e0edfbff` and `bb5687db`) | this session's measurement, on 2026-11-30. After `uv sync --all-extras --group dev` into a worktree-local environment, the same tree carries **118** `py.typed` markers — **exactly the count the shared venv carries** |
| the hand-repair of those markers **broke the suite**: copying them out of the uv cache created **26 directories holding nothing but a `py.typed`**, which **shadowed** the real packages — `ImportError: cannot import name 'Logfire' from 'logfire'` — and **seven test modules died at collection** (`Interrupted: 7 errors during collection`) | this session's measurement, on 2026-11-30. Deleting the environment and letting `uv sync` rebuild it is what fixed it |
| on the tree that carries R9's own witness (`84e7a521`, a commit on the pull request's branch — the squash merge that landed this work wrote it as one new commit, so the `ABSENCES` table in `tests/test_record_citations.py` names it with that reason), the first-parent line carries **18 machinery clobbers over 7 commits** — the incident's own pick `749c2244` among them, giving `scripts/rewrite_history.py` a blob its own line had already superseded, and the same for its test file; the other six are the repairs and the re-pointing passes, each declared with what it undid. **The blob ids are in the witness's own table**, where they are the thing being declared | this session's measurement on 2026-12-02, one `git log --raw` pass; the witness re-measures it on every run |

**Where the tree stands when this document was written.** The tree this was
written on is the batch's **repaired integration line** (`1e0b4b1a`), not
`main`. `main` at `1f7d8930` holds the merged tree `897a0517`'s content and
is **red** — `tests/test_ci_shard_coverage.py` fails three of its checks on
`main`, and its shard anchor names a revision `main` does not have. The
repair (`405f6019`, `01796c96`, `955af3f1`) is on the batch branch.

**One instance of the rule this document is about was live on this tree, and
it is named here rather than left for a reader to find.** The record
`docs/acceptance/publish-rehearsal-before-the-publish-2026-11-30.md` cited a
revision the rewrite re-hashed out from under it — the id of the exposure
witness's record's own commit **before** the rewrite moved it. Two commits
carry the subject *"Watch the published history's exposure"*, with the same
parent and the same author date; the record was written on the rewritten
line, and the rewrite then moved the id.

**The tree's own citation witness was red on it**, and it was red **before**
this document was written: `tests/test_record_citations.py` reported the same
anchor twice in that record. The sibling branch `claude/verify-publish-tool`
already declares the revision gone, with the reason — *"the rewrite moved it,
so this id is in no branch's history"* — which is the tree's own rule for
this case: **a record that names a revision the tree lacks says so in one
place, with a reason.** On the tree this document was written on
(`bb5687db`) that declaration has landed, the tree's own witness is green
again, and the measurement above records the state before it.

**This was R1 and R2's own failure, in a record written by a window whose work
was correct**, and it was the *same* defect the batch's merge produced,
arrived at by the tree's own next rewrite. `tests/test_next_batch_merge_review.py`
**reports such a thing rather than passing over it** — which is why this
document can point at an instance instead of describing one it remembers.
