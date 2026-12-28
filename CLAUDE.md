# Working in this repository

## Language

**Reason and think in Chinese.** The reasoning that appears in the conversation
is written in Chinese.

**The repository stays in English.** Code, identifiers, docstrings, comments,
commit messages, test names, record files and every document committed here
are in English. The two are different surfaces and they do not mix: Chinese
for the thinking, English for everything that lands in the tree.

## Branches and checkouts

**One long-lived branch: `main`.** The repository keeps no standing branch
per gate, per piece or per agent. A branch exists only while the work it
carries is unpublished, and it is deleted — locally and on the remote — as
soon as that work has landed. **The owner decided this on 2026-10-27**, after
the gate's parallel work had left twenty-four local and seven remote branches
whose contents had every one of them already landed: **a branch that outlives
its work is a second place to look for the same code, and a promise nothing
keeps.**

**A worktree is isolation, not a branch.** When more than one agent writes
code, each one still gets its own worktree (`isolation: "worktree"` on the
agent call), because **one checkout holds one branch at a time** and two
agents switching branches in one checkout land each other's commits on the
wrong branch. What changes is the branch's lifetime: the worktree's branch is
a scratch ref, its files are reviewed and merged, and then the ref goes.

**A push is not a local action.** Ask before pushing to a shared branch, and
never force-push to `main`.

## How parallel work is landed: no branch per piece, one pull request at the end

**The owner decided this on 2026-10-25.** The arrangement:

1. **Parallel windows each modify their own files, and those files do not
   overlap.** The plan's file-ownership map is the contract; a window that
   needs another's file says so rather than reaching for it.
2. **They do not open pull requests, and they do not push to start a run.**
3. **The work is reviewed and merged into `main` locally**, and the review
   is the gate: the claims are measured, the witnesses are mutation-checked,
   and the pieces that turned out to be one piece are one piece. The review
   window works through the standing checklist at
   `docs/review-checklist-2026-11-14.md` (R1–R6) in addition to the
   gate's own criteria.
4. **Then one pull request and one run**, for everything — and every branch
   the work was carried on, the delivery branch included, is deleted once the
   merge lands.

**Why.** A pull request per piece means a run per piece, and a run is the
most expensive thing this project does — it is the gate, and it should be
spent on the whole of a body of work rather than on each piece of it.

**What it does not change.** `main` is a protected branch, so a pull
request is how anything reaches it, and the **seventeen required checks**
(reading taken from GitHub on 2026-11-11 at
`1e183b16437cf17a7638456b8d2350198eced7b5`, re-read on 2026-11-18 at
`ec3870ecec86d2c6dead0936d2ab80b68e316c1e` with the same fifteen names, and
read again on 2026-11-18 at
`f11fc332278de65c5db8d4d7bb997d10b50e3c75` with seventeen — the owner added
the two `shard 5` legs that day) have to pass
on it. The count is a **reading, not a constant**:

```
gh api repos/gg320324492-lgtm/labcairn/branches/main/protection \
  --jq '.required_status_checks.contexts | length'    # 17
```

The reading itself is a file — `docs/ci/required-checks-reading.json` — and
the seventeen contexts are listed one per line in `.github/CI.md`, at the same
revision. Branch protection lives on GitHub, so no file here sets it;
`tests/test_ci_shard_coverage.py` is what notices when this document's
reading names a check no job reports, or states a count without the revision
it was read at. **The reduction is in the number of pull requests and runs,
not in whether they happen.**

## Running the suite

**`--basetemp` goes outside the repository.** The default base temp directory
fails on this machine with `WinError 5`, and a base temp directory *inside*
the repository makes two tests fail for a reason that has nothing to do with
the property under test.

**The CLI renders its refusals through Rich, which wraps at `COLUMNS=200`.** A
wrap that falls *inside* a phrase truncates it, so an assertion about that
phrase fails for a reason that has nothing to do with the property under
test.

**Length is not the test — where the wrap falls is.** Measured on
2026-10-23: a thirteen-character `--basetemp` landed in the wrong place and
failed, while a forty-five-character one was safe. "Use a short path" is the
wrong rule; the right one is that **a run showing this failure is re-measured
with another path before it is believed**, and the path is recorded alongside
the number.

**Two pytest runs must not share one `--basetemp`** — pytest clears it on the
way in, and two runs sharing one destroy each other's test tree.

**The temp directory must be outside the repository, not merely off the C
drive.** Two tests enforce this and they are right: a workspace inside the
checkout makes the run depend on the tree it runs in and leaves the checkout
dirty. The demonstration's own workspace is asserted to be outside the
repository, and the repository-root guard expects a directory that is not in
a repository at all. So `TEMP` and `TMP` point at `E:\labcairn-local\tmp` —
on the E drive, and **outside** `E:\LabCairn`. The project's own files live
under `E:\LabCairn\.local\` (which carries its own `.gitignore`), but the
runtime temp does not, and moving it inside the repository broke two tests
on 2026-10-24.

**A copied virtualenv is not a virtualenv of its own.** This project's tests
drive the CLI through the installed console script, and that script is a
compiled launcher with an interpreter's path burned into it. A virtualenv
copied with **hard links** shares that launcher — and shares the `.pth` that
names its editable install's source tree — so **every copy runs the same
code**, and a measurement of one tree is a measurement of another. Two
measurements were lost to this on 2026-10-23, and neither announced itself:
the tree was green, and the number was wrong.

So a copy gets **its own** launcher and **its own** `.pth`, and the launcher
is repointed by an **equal-length** replacement — a longer path does not fit
in place and the launcher simply stops working.

**The check that settles it:** apply a mutation that only the console script
can reach, and see whether the witness fails. If it stays green, the copy is
running somebody else's code.

**Parallel runs each need their own `TEMP`.** `MPLCONFIGDIR` is pinned under
the temp directory, so two runs sharing one temp directory fight over it.
Whole-suite runs go one at a time.

## Status is read from the command, not from a pipe

**`cmd | tail` returns tail's exit code.** A pipeline hides the status of the
command that mattered, and it has been read as "green" when the command under
it failed. Run the command, then read its status separately.

## Run preflight before pushing

**Push only after `python scripts/preflight.py` passes.** CI requires the new
commit's checks to pass; checks that passed on an earlier commit do not carry
over, and filtering a required workflow is forbidden by C-1. So the cheap
local findings — ruff, `ruff format`, `mypy --strict`, documentation anchors
(`test_status_consistency.py`), threat-model write enumeration
(`test_threat_model.py`), lazy-import budgets (`test_lazy_imports.py`), Han
registries, shard coverage and `web/` lint/format/typecheck/test/build — are
caught here rather than on a runner minutes later.

**Conflict resolution never drops a side by default.** A merge conflict in
`.github/ci-shards.json` or the three cost documents is resolved by keeping
both sides' entries and unioning shard file lists, then re-measuring shard
costs from the runner's `--durations=0` logs once CI runs; `git checkout
--ours` / `--theirs` on those files discards the other branch's filters and
test entries silently. Code conflicts in shared modules must satisfy both
branches' witnesses together — run the preflight pack after resolving and
before committing the merge.

## CI is not started unless it is necessary, and no pull request is opened

**The owner decided this on 2026-10-24**, and it is recorded in
`docs/plans/LC-P1-11-12-task-breakdown.md` §1.5.

- **Do not push to start a run.** The suite is eight shards per platform and
  `lint` is one job of its own, so the python jobs are the seventeen that a
  push event starts — the sixteen shard legs and `lint`; that is the owner's
  call, not the session's.
- **Do not open a pull request.** Not for a finished piece of work, not for
  a document, not for a commit that is "ready to be reviewed". The work
  lands in the tree, the record says what it is, and the pull request waits
  for the owner.
- **Measure locally and say so.** The local run is the evidence until a
  runner says otherwise, and the report says which it was.

**What this does not change.** C-1 still holds — a required `pull_request`
workflow runs unfiltered, and `tests/test_no_reference_leakage.py` watches
that. This is about **when a session starts a run**, not about what the gate
checks.

## Watching a run: a green run is not an event

**The owner's rule, 2026-12-09, after the third time a session sat idle for
hours over a run that had finished in minutes.** The CI monitor wakes a
session only on **failure, merge conflict or a new review comment**. A run
that **passes** produces no notification at all, so "wait for the CI" under
that monitor alone is waiting for a message that is never sent: PR #255 sat
three hours over a run that finished green in **7m42s**.

**So a session that has pushed starts the watcher, and does not end its turn
to wait.** `scripts/watch_ci.py` polls the checks, prints the tally when it
moves, and **exits when nothing is pending** — the exit is the wake, and it
fires green and red alike:

```
python scripts/watch_ci.py <pr> --repo <owner/repo>
```

Run it as a **background command** (one completion notification, the final
line in its output), or under `Monitor` (each printed line becomes a
notification, so a person sees progress). The watcher says the tally and
the exit code says the outcome: **0** settled with nothing failing, **1**
settled with a failure or cancellation, **2** the checks could not be read.
**Do not report "waiting for CI" as a state the session will return from by
itself** — nothing will call it back.

## The CI runs in shards, and the shard list is a hand-edited file

**Changing a test file means re-measuring the shard costs.** The shard file
records the commit its costs were measured at, and a witness checks that
nothing the costs are about has changed since — so a change under `src/` or
`tests/` makes the witness fail with *"the shard costs were measured at ... and
these files have changed since"*. That is not an obstacle; it is the project's
own rule (*a value that can change is re-measured, not carried forward*) and
the fix is one command:

```
python .github/remeasure_shards.py <run-id>
```

It reads the per-file seconds out of a CI run's log — where pytest's
`--durations=0` puts them — writes the costs and the commit they were
measured at, and rebuilds the partition. **The numbers must come from a
runner**: a development machine gives a different answer, not only a different
total but a different *order*, which is why the partition is one per platform.

**The suite is split into eight shards per platform, and each shard runs in its
own job on its own runner.** The shard count is measured, not guessed: five
was the count that balanced the original suite (the Windows job spent 34.5
minutes and the Ubuntu job 17.5, and every other required check together came
to under two minutes), six became the count when the 2026-11-15 split of
`tests/test_cli.py` — one file no partition could balance around — turned the
six-shard arrangement from a cost into a saving, and eight became the count on
2026-12-07 on the owner's decision to buy wall-clock speed with more legs
(the eight-shard run's own measurement, at `2ec3e01c`, takes each Windows
shard to 304.0 s and each Ubuntu shard to 182.7 s, from 459.8 s and 226.9 s
on the six-shard table). One runner doing everything is the worst possible
arrangement for a suite whose cost is spread unevenly.

**Lint and type checking are one job of their own; the shard jobs run pytest
only.** The `lint` job runs `ruff check .`, `ruff format --check .` and
`mypy --strict` on Ubuntu with no matrix. The same three commands used to
run in every shard job (2026-11-02, when the shard matrix was the five-way
one: `7afe1763974b54c220e61ab051db23a058c34bc2`): one lint error turned
every shard red, and the work was paid for once per shard. **`lint` is a
required check**: it is one of the
seventeen required contexts read from GitHub on 2026-11-18 at
`f11fc332278de65c5db8d4d7bb997d10b50e3c75` and recorded in
`.github/CI.md` and in the reading file
`docs/ci/required-checks-reading.json`. Before that reading this document
recorded the job as optional until the owner added it, and the owner had. **No workflow file can
make a check required** — that is the owner's setting on GitHub, and a
re-measurement of the protection is what renews the sentence. Whether
`shell-test (windows-latest)` and `shell-test (ubuntu-latest)` join the list
is the owner's decision, and this repository only offers the two names. The
wall clock does not change: lint finishes before the shards, and the wait is
still the slowest shard (Windows). What the split removes is ten duplicate
runs, not minutes.

**And the count is measured as well.** Six shards were tried on 2026-10-25
(the six-shard matrix `46d17b62f24872c7b012769ac7040a0187f9c3bb`), and the
best arrangement their costs allow was a balance factor of 1.603; on that
tree five was better, and a sixth shard only added a job without shortening
the wall clock. **That reading is 2026-10-25's, and it was overtaken**: the
`test_cli.py` split of 2026-11-15 moved the floor and the matrix became six.
**The workflow's matrix is the authority** — `shard: [0, 1, 2, 3, 4, 5, 6,
7]` — and `tests/test_ci_shard_coverage.py` checks the partition against it.
**The count is not decided by another trial.** It is priced —
`docs/ci/shard-count-study-2026-12-03.md` gives the wall clock and the
required-check cost of six, seven, eight, ten and twelve — and changing it
is the owner's decision, because every added shard is two more checks a
merge waits for. **The owner took the eight-shard tier on 2026-12-07**, under
the rule "take whatever makes it faster"; the four new legs are recorded in
`docs/ci/required-checks-reading.json`'s `pending_protection_additions` until
the owner adds them to GitHub's protection, and until then a merge does not
wait for them.

**Adding a test file means adding it to the shard list**, and
`tests/test_ci_shard_coverage.py` is what says so: it fails if a test file
is in no shard, in two shards, if a shard names a file that does not exist,
if the shard count disagrees with the workflow's matrix, if a cost is
missing, or if the shards have drifted out of balance. **A file in no shard
is a test CI never runs**, and every other check would stay green while it
went. The fix is `python .github/make_ci_shards.py`, which refuses to guess
a cost it has not measured.

**The costs are measured on the runner, and the two platforms get their own
partition.** One file took 383 seconds on Windows and 45 on Ubuntu; another
took 153 on Ubuntu and 288 on Windows — not the same total, a different
*order*. A partition balanced for one platform is lopsided on the other. The
per-file seconds come out of the CI log, which is why the pytest step runs
with `--durations=0`.

**Do not add `-n` to the CI pytest step.** The workers were measured and
they lost: eight workers made the whole-suite Ubuntu job 2.15 times faster
and the Windows job *slower* than one, and inside a shard they lost again —
the Windows shard that took 741s with one worker took 961s with four. The
parallelism that is left is the parallelism between the jobs.

**A job's name is the gate, so it must say which job it is.** GitHub
identifies a check by its name, so several jobs sharing a name are *one*
check as far as branch protection is concerned, and a required check naming
one of them is satisfied by whichever reports first. The shard jobs' names
carry the platform and the shard, the lint job's name is plain `lint`, and a
test watches that every job's name is distinct.

## Making the CI faster: pay each expensive preparation once

**This replaced the older trial-and-measure-the-whole-suite approach on
2026-12-03.** The rule is one sentence: **an expensive preparation is paid
once per process and copied per test, and the copy is watched.** A trial that
runs the suite twice and compares totals answers the wrong question — it says
a number moved, not which preparation stopped being repeated — and it costs
two whole runs to find out.

**What the rule looks like when it is applied.** `labcairn init` costs about
2.4 seconds and a workspace is a directory tree, so the CLI tests build one
per run and `shutil.copytree` it per test. `upgrade_to_head` costs about a
second, so the database tests copy a session-wide migrated template —
`conftest.py`'s `migrated_database_template` and `migrated_database_from` are
that pair, and `tests/cli_workspace_templates.py` is the CLI's. A walk that
clones, installs and collects (`scripts/outsider_path.py`) is started once per
process and its report is handed to every file that reads it.

**The copy is a real copy, and the witnesses say so.** A hard link is one
file under two names, so the first test that writes is writing into the next
test's fixture; handing out the template itself is the same defect with fewer
steps. So the copy is `shutil.copytree` / `shutil.copy2`, and each template
carries two witnesses: one that a write into a workspace is invisible to the
next, and one that the template was built once. Both must go red under the
mutation that restores the old shape — `copy_function=os.link`, or
`init`/`upgrade_to_head` per test — or they are not holding the property.

**A test that is about the preparation must still do it.** `init` has its own
tests, `tests/test_store_migrations.py` is about the migration, and both keep
running the real thing. The template is for tests that want the *result*.

**Two files that share one expensive run must share one shard**, or the
saving is not paid — `.github/ci-shards.json` carries a `together` list for
exactly this, and `tests/test_ci_shard_coverage.py` fails if a group is split.

**What the rule does not buy.** Shaving total work does not move the wall
clock when the shards are balanced and the savings land in different ones;
six shards at 802 s each stay at 802 s. The wall clock moves with the shard
count, which is priced in `docs/ci/shard-count-study-2026-12-03.md` and is
the owner's decision. **Do not report a total-work saving as a wall-clock
saving** — they are different quantities and the difference is the whole
point.

## Claims are measured, not asserted

**A property that is stated and not watched is not held.** Every claim about
the product's behaviour needs a witness: a test that fails when the property
is broken. That includes the mechanisms that do the watching — a rule that
reads the tests is a mechanism, and it needs a test of its own, or it can be
neutered and the whole tree stays green.

**The witness must fail for the property.** A test that fails because of the
project's own lint, or because of an unrelated encoding or line-length
matter, is not a witness of that property. When a test goes red, ask what
made it red before believing that it caught something.

**A value that can change is re-measured, not carried forward.** Numbers in a
record are anchored to the commit they were measured at, and a claim about
one commit does not carry to another unless the bytes it depends on did not
change.

**A record is not evidence.** The record says what was decided; the
measurement says what is true. Where they differ, the measurement wins and
the record is corrected.

## Material and the rule memory

**The material library and the rule memory are real, and both live outside the
repository.** The corpora are in `E:/labcairn-local/materials-library/`, and
the rules distilled from them are in the store at
`E:/labcairn-local/pilot-ws/labcairn.db` (`guidance_rules`). Neither is in the
tree, and neither ever will be: the library is unpublished work and the
repository is public.

**A count read from an external store names the store and the day it was
measured, and is re-measured before it is quoted again.** A rule count, a
corpus file count and a shard cost are the same kind of value: they change
without the repository changing, so a record that quotes one without those two
facts is quoting a memory. The inventory is
`docs/acceptance/rule-memory-and-skills-provenance-2026-12-07.md`, and it
carries the re-measurement command.

**Every material batch enters with a pointer record in the commit that
ingests it** — library folder, project id, file count, manifest digest — and
the library's own `README.md` is the index. **Every distilled rule names its
source**: the product writes a `guidance_rule_sources` row, and a rule whose
provenance is only a conversation is not a rule the project can defend. **A
template or standards document is recorded with its digest, its extracted
form and what it informed, or marked untraced** — never given a source row
nothing supports.

**A confirmation after a record is written is an event, not a silent change.**
The record gets a dated pointer, and the pointer says which rule moved and
when. This is `LC-P2-11-pilot-4-distillation.md`'s case: it said 24 confirmed
and one candidate, the owner confirmed the candidate two days later, and no
file noticed.

## After a merge

**Run the witness ledger.** A merge that resolves conflicts can keep a
*deletion* as well as a change, and a witness can disappear silently while
every test still passes:

```
python scripts/witness_ledger.py <before> <after>
```

**The tool is in the repository, and it has a witness of its own.** The
path this section used to name pointed outside the checkout, so a clone
had no ledger to run; the tool now reads the two revisions with git and
defaults to the repository it lives in. **A tool that finds witnesses by
matching their names in the source is a tool that can stop finding them**,
and then it reports *"LOST -- none"* over a tree that lost one — which is
the green report nobody questions. `tests/test_scaffolding.py` runs it
against a tree that really did lose a witness.

**A rename is reported as a rename, and the exit code does not soften.**
A witness whose property changed is often renamed — the batch that closed
the dangling-source gap renamed the one that asserted an attestation
succeeded over a source the ledger no longer held into the one that
asserts the refusal. **The ledger prints that pairing, with both names and
the file they share**, so a reader sees what the tool noticed and judges
it; the tool does not decide a rename happened. The exit code stays
conservative — a name that stopped existing is still a name that stopped
existing — so the tool never goes quiet because a plausible pairing
happened to exist. A report that cries loss over a rename teaches a reader
to skim past the one that matters.
