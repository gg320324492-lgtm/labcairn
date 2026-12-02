# The publish asks the host whether a CI run covered the candidate

**Status:** the mechanism and its witness are in the tree. Nothing pushed; no
pull request; no CI run started.
**Date:** 2026-12-02.
**What it adds:** the **seventh verdict** in `scripts/verify_publish.py` — *a
successful CI run on the host covers the candidate* — and the step that answers
it, in `scripts/publish_witness_run.py`.
**Witness:** `tests/test_verify_publish.py`.

This record says what the gap was, what the verdict asks, **how "never ran",
"red" and "cannot tell" are told apart**, what the host was actually measured
to answer, and what the mutations showed. **It prints no name.** Every figure
below is a count, a status code, a path or an object id.

## 1. The gap this closes

The gap is the tree's own. The incident record
`docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md` §5
names three remedies the publish of 2026-12-01 did not take, and the third is:

> **A CI run on the tip that would be pushed.** The tip had never been on the
> host, so no run had reported on it. **The push's own mechanics say why**: the
> branch protection requires seventeen status checks on the commit being pushed,
> a rewritten tip has never run CI, and the check-run and the push each wait for
> the other. The remedy is to drop the required checks for the push and restore
> them afterwards — which is what was done — and **the window between dropping
> them and restoring them is the window in which a red tip can be pushed**. The
> run has to happen before that window.

**The gap was open.** `scripts/verify_publish.py` answered six questions — the
exposure on three surfaces, the citations, the census, and the tree's own
witnesses — and **none of them asked the host**. A search for any tool in the
tree that reads the host's check runs
(`grep -rl "check-runs\|commits/.*status" scripts/ .github/`) returned nothing.
The tree had a rule for everything else it measures and no step for this.

**The rule was not missing either.** The tree's rule is *a property that is
stated and not watched is not held*, and §5 stated the property — *"a CI run on
the tip that would be pushed"* — without a watcher. **What was missing was the
watcher.**

## 2. What the verdict asks

**One question, asked of the host:** *has a successful CI run covering this
candidate commit reported to the host?*

- **The candidate commit** — the revision that would become `main`. It is
  asked about by its own SHA.
- **The host** — the repository's own `origin` remote, read by
  `host_slug()`. **A slug written into the script would be a second copy of
  the repository's identity, and a copy drifts.**
- **The required checks** — read from
  `docs/ci/required-checks-reading.json`, the tree's own reading of branch
  protection's required status checks. **Not a second copy.** The reading
  carries seventeen contexts and the revision it was read at; the mechanism
  reads it out of the **candidate's** own tree, so the tree that would be
  published is judged by the reading it itself carries.

**The verdict is one of seven**, and it is judged by
`_judge_coverage()` in `scripts/verify_publish.py`, alongside
`_judge_witnesses()`.

### The unprotected jobs are not judged

The reading also lists seven **unprotected** jobs, and they are **not** part of
the verdict. The reason is measured, not stylistic: the host reports
`evaluation` as `skipped` on a push (its `if:` is
`github.event_name == 'schedule'`), and `shell-test` on both platforms is not
required. **A verdict that demanded the unprotected jobs too would be red on a
perfectly good push** — and a verdict that is red for the wrong reason is a
verdict nobody trusts. The seventeen required contexts are exactly the set the
host's protection waits for, which is the set that decides whether the push can
land.

The same measurement says the **required** set is the right one rather than
"every check run that exists": a scheduled run reports neither `lint` nor the
twelve shards (their `if:` is `github.event_name != 'schedule'`), so a
"count them all" rule would be red on a scheduled commit for the same wrong
reason.

## 3. How "never ran", "red" and "cannot tell" are told apart

This is the part of the verdict the tree's own witnesses care about, and the
tree already draws the line in `_judge_witnesses()`: **a tree that could not be
measured is not a green tree and not a red one** — the verdict fails, and it
fails *about the measurement* rather than about the tree.

The host's answer has **four** shapes, not three, and they are four different
facts:

| state | what it is | the verdict |
|---|---|---|
| **green** | every required context the host reports succeeded | **passes** |
| **red** | the host has the commit and a required context did not succeed | fails, and **names them** |
| **never ran** | **no run has ever reported on this commit** | fails, and says the run has to happen before the push |
| **cannot tell** | **the host could not be asked** | fails, and the failure is the measurement |

### Why "never ran" is not "cannot tell"

**"Never ran" is a fact about the *commit*. "Cannot tell" is a fact about our
ability to *ask*.**

- **"Never ran"** is learned from the host's own answer, and the answer is
  specific: the host says it does not have that SHA (**422**), or it has the
  commit and has **no check run on it at all**. Both are the same fact about
  the commit — *no run has ever reported on it* — and a reader who is told
  "red" instead goes looking for **a broken build that was never started**.
- **"Cannot tell"** is what the tool knows when the request never reached an
  answer about the commit: no `gh` on the machine, no credentials, a refused
  connection, a timeout, or a status code that means neither "the commit is
  there" nor "the commit is not there". A reader who is told "never ran" here
  goes looking for **a commit that was never pushed when the fault was the
  network**.

This is the tree's own rule from the purge confirmation, where the status code
is the whole answer and no body is read: *404 is the only answer that means
gone*, and *anything else is not evidence of either*. **The same discipline,
applied to a status code that answers a different question.**

**The third case is measured, not imagined.** The first version of this
mechanism reported **"red"** for a commit the host had and had never run
anything on — because the host answers **200 with an empty list** for that
shape, and "no required context reported" was read as "the required contexts
failed". The live run on 2026-12-02 showed it: a `main` tip that **is** on the
host and has **no** run at all was reported as red. The arm
`test_a_commit_the_host_has_and_has_never_run_is_never_ran_not_red` makes that
shape, and its mutation reads an empty check-run list as "red" — the bug the
measurement found.

### "Red" is told from "never ran" by the evidence

A **red** commit is one the host has run something on, and the failing
contexts are **named**:

```
python-quality (ubuntu-latest, shard 1)
python-quality (ubuntu-latest, shard 4)
python-quality (ubuntu-latest, shard 5)
python-quality (windows-latest, shard 0)
python-quality (windows-latest, shard 2)
python-quality (windows-latest, shard 3)
```

**A required context that has not reported on the commit is not a pass.** It
is a context the host's protection is still waiting for, and the verdict calls
the commit red and names it as absent. **`skipped` is not a pass either** — the
host reports `skipped` for the contexts a scheduled run does not perform, and
counting it as a pass would call a commit green that the host itself would not
accept.

### What the status codes are, measured

Measured against the host with `gh api --include` on 2026-12-02, `gh` 2.97.0:

| the host's answer | status | `gh`'s exit | what it means here |
|---|---|---|---|
| the commit is there and something ran | 200 | 0 | the rows are read |
| **the host does not have the commit** | **422** | 1 | **never ran** |
| the host is there, the commit is not | 404 | 1 | cannot tell |
| the credentials are refused | 401 | 1 | cannot tell |
| there are no credentials at all | — | **4** | cannot tell |

**The status line is on stdout** — `HTTP/2.0 200 OK` is the first line — and
**the body is never read.** The `jq` program is part of the ask, so the fields
that reach the tool are the three that are the measurement: the context's name,
the run's status and its conclusion.

## 4. The host's answer, measured

Read from the host on 2026-12-02, against
`gg320324492-lgtm/labcairn`. **The published tip is red**, and the verdict says
so:

| commit | the host's status | state | checked | succeeded | red |
|---|---|---|---|---|---|
| `bd5573f2` — an earlier published `main` tip | 200 | **red** | 17 | 11 | **6** |
| `e5c7ab08` — the published `main` tip | 200 | **red** | 17 | 15 | **2** |
| a SHA the host has never seen | **422** | **never ran** | 0 | 0 | 0 |

**So the tree's own published tip is red on the host right now**, and the
seventh verdict reports it as red with the failing contexts named. That is the
verdict doing the job the incident record asks for, on the tree's own history.

At `e5c7ab08` the two failing contexts are:

```
python-quality (ubuntu-latest, shard 3)
python-quality (windows-latest, shard 3)
```

**The seven shards' legs and the two failures are not the same thing across
the two tips**, which is the point of naming the contexts rather than counting
them: `bd5573f2` failed on six legs and `e5c7ab08` on two, and the names say
which runners and which shards.

**The seventeen contexts are the host's own.** The live protection was re-read
on 2026-12-02 and lists **exactly seventeen** contexts, the same names the
tree's reading carries. The reading's anchor
`f11fc332278de65c5db8d4d7bb997d10b50e3c75` **is an ancestor of `main`**
(`git merge-base --is-ancestor`). The recorded reading is used, and it still
describes the host.

**The host accumulates check runs for a commit.** A commit built twice — a
push and a pull request, or a re-run — carries two reports of the same
context, and **the later one is the one the host's protection reads**. So the
**last** report of each name wins, in the order the host returned them; the
tool does not re-sort an order the host did not give.

## 5. The witnesses

`tests/test_verify_publish.py`, ten arms. **The host is a service the witness
makes up**: the tool runs `gh api` as a subprocess against it, so the witness
needs a real address, and one it can script — the shape
`tests/test_purge_confirmation.py` already uses for the same reason.

| the arm | the property it holds |
|---|---|
| `test_a_green_host_run_passes_the_verdict` | a green host run **passes** — a green report has to be green for a reason |
| `test_a_red_host_run_fails_the_verdict_and_names_the_contexts` | a red run **fails and names** the contexts that failed |
| `test_a_commit_the_host_does_not_have_is_never_ran_not_red` | a 422 is **never ran**, and never called red |
| `test_a_commit_the_host_has_and_has_never_run_is_never_ran_not_red` | an **empty** check-run list is **never ran** — the shape the live run found |
| `test_a_host_that_cannot_be_asked_is_cannot_tell_not_never_ran` | a 401 is **cannot tell**, and never called "never ran" |
| `test_a_required_check_that_has_not_reported_is_not_a_pass` | a required context that has not reported is **not a pass** |
| `test_a_skipped_required_check_is_not_a_pass` | a `skipped` required context is **not a pass** |
| `test_the_latest_report_of_a_context_is_the_one_that_counts` | the **later** report of a context is the one that counts |
| `test_the_required_checks_are_read_from_the_trees_own_reading` | the contexts judged are the **tree's own reading**, not a copy |
| `test_the_host_is_not_asked_when_the_caller_says_not_to` | the host is **not asked** when the caller declines the question |

**The arms run offline.** They ask a service on localhost, so they do not
reach the network, and the other six verdicts can be measured without one —
which is why `--no-host-coverage` exists and why the last arm holds it.

### The mutations

**Every arm was broken on purpose and watched to go red.** The tree's rule is
that a property that is stated and not watched is not held, and a witness that
does not fail when the property is broken is not a witness of it.

| the mutation | the arm that went red |
|---|---|
| a successful required context is treated as a failure | the green arm |
| the red contexts' names are dropped | the red arm |
| a 422 is not read as "the host does not have the commit" | the 422 arm |
| **an empty check-run list is read as "red"** | the empty-list arm |
| every non-200 answer is read as "never ran" | the 401 arm |
| a missing required context is treated as a pass | the absent-context arm |
| `skipped` is counted as `success` | the skipped arm |
| the first report of a context is taken instead of the last | the latest-report arm |
| the mechanism carries its own list of contexts | the reading arm |
| the host is asked although the caller declined | the declined arm |

**Ten mutations, ten red arms.** No arm was green under its own mutation.

## 6. What it costs, and what it does not do

- **The ask is bounded.** It goes through the tree's own
  `bounded_run` from `tests/deadline_support.py`, with a deadline, so a host
  that never answers ends the wait with a stated reason rather than a hang.
- **Nothing is pushed, no pull request is opened, no CI run is started.**
  Publishing is the owner's; this measures.
- **The other six verdicts are unaffected.** The witness run and the host ask
  are independent, and `--no-host-coverage` declines the second one.
- **The report prints no body.** The context names are the tree's own job
  names, already printed in `.github/CI.md`.

## 7. The local measurement

| what | the number |
|---|---|
| `tests/test_verify_publish.py` | **29 passed** (19 before, 10 added) |
| `ruff check` on the three files | clean |
| `ruff format --check` on the three files | clean |
| `mypy --strict` on the three files | clean |
| mutations | **10 of 10 took** |

**Two failures elsewhere in the tree, and neither is this change's.** Both
were measured with this change **and this record removed**, and both were
still red:

- `tests/test_ci_shard_coverage.py::test_the_costs_were_measured_on_an_ancestor_of_this_tree`
  — the shard file's `measured_at` anchor is not an ancestor of this tree's
  `HEAD`.
- `tests/test_record_citations.py::test_every_revision_the_records_cite_is_one_this_repository_has`
  — two records cite revisions this tree does not reach:
  `docs/plans/LC-P1-13-evaluation-ci.md` names a revision this tree does not
  reach, and a sibling session's untracked record
  `docs/acceptance/the-tree-witnesses-its-own-gaps-2026-12-02.md` names
  another. **Both are revisions that a sibling session's `git reset` moved off
  this tree's history.** Neither file is this change's, and this record's own
  citations were checked against the tree's own citation judge and pass.

**No CI run was started and no pull request was opened**, per the tree's own
rule that a session does not start a run and does not open a pull request.
