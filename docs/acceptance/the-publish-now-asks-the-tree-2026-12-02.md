# The publish now asks the tree whether it agrees with itself

**Status:** the mechanism and its witness are in the tree. Nothing pushed; no
pull request; no CI run.
**Date:** 2026-12-02.
**Branch:** `docs/purge-request-remeasured` (the branch this session was
started on), plus the changes this record describes.
**What it adds:** `scripts/publish_witness_run.py` — the tree's own witnesses,
run against the tree that would be published — and the **sixth verdict** in
`scripts/verify_publish.py`.
**Witness:** `tests/test_verify_publish.py`.

This record says what the step is, why it is a subset and not the whole suite,
what it costs, what it says when it cannot measure, and what the mutations
showed. **It prints no name.** Every figure below is a count, a path or an
object id.

## 1. The gap this closes

The publish of 2026-12-01 turned the published `main` red in one go. The
incident record is
`docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md`,
and its table names three reds with three causes:

| check | what it said | the cause |
|---|---|---|
| `shell-test` (both platforms) | `shell/licenses/README.txt records NSIS7Z-LICENSE.txt as 476 bytes; the file is 466` | the rewrite normalised the licence files' CRLF to LF |
| `lint` | **68** `E501` — line too long | the `ABSENCES` table the publish added |
| **six shards** | an absence declared twice; an absence that is reachable; five witnesses gone | the reverted tool, the reverted test file, and the table |

**The exposure was zero on every surface and the citations all resolved.** The
publish verified those two things, and they were both true. **What it did not
verify was the tree's own witnesses** — and those were the ones that were red.

The tree was not missing a rule. Its rule is *a property that is stated and
not watched is not held*, and the tree's own witnesses are the watching. What
was missing was **running them against the thing that was about to be
published**.

The incident record's §5 names the two steps that would have caught it, and
both are now steps of the publish:

1. **The tree's own witnesses, run against the tree that would be published.**
   — this is the sixth verdict;
2. **The witness ledger, run across the rewrite.** `python
   scripts/witness_ledger.py <before> <after>` prints `LOST -- 5 test
   function(s)` on the published history. **It was run after the push; it
   should have been run before it.** — this is now a step of the same run.

## 2. What the step does

`scripts/publish_witness_run.py` takes the tree that would be published and
asks it whether it agrees with itself.

**The witnesses are the tree's own.** They are read from the candidate's tree
and run with that tree as the working directory, so a witness that resolves
its repository root from its own location measures the candidate. Nothing
about a witness is re-implemented here.

**The environment is the one the tree declares.** `uv sync --frozen` is run
against the candidate's own `pyproject.toml` and `uv.lock`, into a virtualenv
outside the repository. A hand-built environment would omit the dev group,
and the omissions are **silent**: the suite runs, and the missing things show
up as failures in the tree that are not the tree's.

**The lint is a step of its own**, because no pytest witness runs ruff — and
the `ABSENCES` table went red on it.

**The ledger runs when there is a `before` to compare with**, and the `before`
revision is **fetched into the candidate first**: the revision a rewrite
replaced is reachable from no ref of the rewritten tree, so the ledger would
otherwise read an empty `before` and report that nothing was lost. That is
the green report nobody questions — true of the object store it was given,
false of the rewrite.

## 3. The subset, and why it is a subset

The full suite is six shards per platform, about ten minutes a shard on a
runner. **That is far too expensive to pay before every publish**, and R6 of
`docs/plans/next-batch-working-agreement-2026-11-30.md` asks that the
batch's cost be paid once.

So the run is a **declared subset**, and the table is **read from the tree
being published** — `scripts/publish_witness_run.py`'s own
`WITNESS_SUBSET` — so a candidate that changes the table changes what is run.

| witness | what it would have caught |
|---|---|
| `tests/test_record_citations.py` | the `ABSENCES` table: an absence declared twice, and an absence that is still reachable from a branch |
| `tests/test_release_workflow.py` | the licence texts' bytes: the README's byte counts and digests against the files — **the CRLF-to-LF normalisation** |
| `tests/test_history_rewrite.py` | the rewrite tool's own arms: that they are not skipped, and the two byte-exactness arms the reverted pick took away |

**Three files cover the three defects, and the coverage is measured rather
than argued.** Run against the published tree that went red —
`f64811da` — the mechanism reports:

| | what the mechanism said |
|---|---|
| `tests/test_record_citations.py` | **red** — `test_no_absence_is_declared_twice` |
| `tests/test_release_workflow.py` | **red** — `test_the_licences_readme_records_the_bytes_and_hash_of_every_text` |
| the lint | **68 finding(s)** |
| the ledger, `14ae61d0` → `f64811da` | **5 witness function(s) lost** |

And the same mechanism against the tree that is published today
(`7a18a95a`) reports **0 red, a clean lint, and 0 lost**. So the subset
discriminates: it is not a mechanism that says "red" about everything.

**What the subset does not claim.** It is not the whole suite, and it does
not say the tree would pass the whole suite. It says the three defects that
shipped are caught, and that the tree's own witnesses are asked at all —
which is the step that was missing.

## 4. What it costs

Measured on this machine, on the published tree `f64811da`:

| step | cost |
|---|---|
| the clone of the candidate (already paid by the tool) | ~5 s |
| `uv sync --frozen` into the declared environment | ~6 s (warm cache) |
| the three witness files | ~14 s |
| the lint | ~2 s |
| the ledger across the rewrite | ~36 s |

**The whole sixth verdict is about a minute**, against the ten minutes a
shard costs on a runner. That is the difference between a step a publish can
always take and a step a publish will skip.

**The environment is the expensive part on a cold cache**, and it is the part
that has to be right: `uv sync` of this tree's whole closure took ~10 s
against a warm cache on this machine and minutes against a cold one.

## 5. What it says when it cannot measure

**A tree that could not be measured is not a green tree, and not a red one.**
If the declared environment cannot be built, the report says the run was not
made, and the verdict **fails** — because a publish that was not measured is a
publish that is not yet good. The detail tells a reader which of the two they
are looking at.

This matters because of the shape of the failure the step exists to catch. On
2026-12-01 the publish **verified two things and both were true**, and
reported nothing about the third. A step that reports "green" when it did not
run would reproduce exactly that.

## 6. Which of R1–R8 this holds

| rule | how this step holds it |
|---|---|
| **R7** — *a number about the tree is measured in an environment the tree declares* | the environment is built with `uv sync --frozen` from the **candidate's own** manifest and lockfile, into a virtualenv outside the repository. **The number is the tree's, measured in the tree's declared environment.** |
| **R8** — *a witness is tested by the tree it will live in, before it is committed* | the witnesses are run **in the tree they will live in** — the candidate — and the candidate's own copy of each file is what runs. A witness that would be red in the tree it would live in is red **before** the publish, not after it. |

**R1 is held by the step it is next to.** R1 asks that the merged tree be
read as one tree, and the sixth verdict is exactly that: the tree is read as
one tree, and the reading is the tree's own.

**R5 is held by the refusal.** A failure that only this machine can make —
a missing `uv`, an environment that will not build — is reported as a
refusal with its reason, not as a defect in the tree.

**R2, R3, R4 and R6 are not this step's business.** The citation judge
already holds R2, the anchor witnesses hold R3 and R4, and the shard costs
hold R6.

## 7. The mutations

**A witness that cannot be made red is not a witness of that property.** Each
of the eight arms has a mutation that turns it red, and the mutation is what
shows the arm is not a green report nobody questions.

Measured on 2026-12-02: **8 of 8 mutations turned their arm red.**

| the mutation | the arm that went red |
|---|---|
| the candidate's subset replaced by this tree's | `test_the_mechanism_runs_the_subset_the_candidate_declares` |
| a witness the tree does not hold skipped quietly | `test_a_witness_the_tree_does_not_hold_is_a_finding_not_a_shrug` |
| a red witness reported as green | `test_the_tool_runs_the_trees_own_witnesses_against_the_candidate` |
| a green witness reported as red | `test_the_tool_reports_a_green_tree_as_green` |
| a refused measurement reported as a red one | `test_a_tree_that_could_not_be_measured_is_neither_green_nor_red` |
| the environment built inside the tree it measures | `test_the_mechanism_leaves_nothing_in_the_tree_it_measures` |
| the verdict passes over red witnesses | `test_the_verdict_names_the_red_witnesses_and_the_lint` |
| the verdict passes when the run was not made | `test_a_run_that_was_not_made_fails_the_verdict` |

## 8. A bug this work found, and fixed

`build_checkout` could not build a checkout at all, and the reason was a
**stale remote-tracking ref**.

The working repository carried `refs/remotes/origin/publish/note` for a
branch the host has since deleted. The clone is made with `--no-local`, so it
gets its own object store and copies only what the clone's refs reach — and
that branch's tip is in the working repository but in no branch the clone
fetched. Writing the ref into the checkout then failed with *"cannot update
ref ... with nonexistent object"*, and **the whole measurement stopped**.

The fix is `_fetch_object`: before a ref is written, the object it names is
fetched into the checkout from the repository being measured. **The
checkout's refs are still the ones the tool was told to give it**, and the
object store is still its own — the fetch brings one object across and
nothing else.

Measured on 2026-12-02: the tool's four other verdicts could not be measured
at all before this fix, and the sixth verdict could not be reached.

## 9. What was not done

- **No CI run and no push.** The owner's decision.
- **The whole suite was not run against the candidate.** The point of the
  subset is that it is cheap; running the whole suite would be a CI run, and
  the incident record names the window in which a red tip can be pushed.
- **The shell witnesses are not in the subset.** They are Node files
  (`shell/test/*.test.mjs`), not pytest files, and the licence bytes they
  check are also checked by `tests/test_release_workflow.py`, which **is**
  in the subset — and which is what caught the CRLF-to-LF normalisation, as
  the table above shows. The Node witnesses would need `node --test` in the
  run, and the licence defect is already covered without them.
