# The rewrite's witness runs, and the skip that hid it is watched

**Status:** the dependency is declared, the arms run, and the skip is watched.
**Date:** 2026-11-30.
**Branch:** `claude/dreamy-volhard-b138db` (worktree `dreamy-volhard-b138db`),
based on `main` at `85f7af11`. Nothing pushed; no pull request; no CI run.
**Witness:** `tests/test_history_rewrite.py`. **Declaration:**
`pyproject.toml`'s `dev` group, and `uv.lock`.

The tool is `scripts/rewrite_history.py`, and its own record is
`docs/acceptance/history-rewrite-tool-2026-11-29.md`. **This record does
not repeat that one.** It says what was measured about the witness's
*skip*, what was done about it, and what the tree now watches.

## 1. What was measured, before anything was changed

The witness has **ten arms**. On this tree, with the declared dependencies
and nothing else:

```
$ pytest tests/test_history_rewrite.py -q -rs
ssssss..s.                                                       [100%]
3 passed, 7 skipped in 3.82s
```

Seven skipped, each with the reason:

> git filter-repo is not installed, and the rewrite arms need it

**Why they skipped.** `git filter-repo` was not a dependency of this
project. `pyproject.toml` did not list it and `uv.lock` did not carry it,
and `uv sync --frozen` installs the declared dependencies and nothing
else. **The runners had no more of it than this machine did**, so the
seven arms skipped in CI exactly as they skipped here — not on a
developer's machine only, which is the case the tree's own rule calls
"an arm CI never checks".

**Which seven, and what they were not checking.** The seven are the arms
that drive a rewrite: the whole job and its exposure measurement, the
re-pointing of a citation, the correction of a commit message that names
a moved commit, the exposure measured by the tree's own rule, the refusal
of a citation that names nothing, the refusal of a blob citation, and the
check that the rewritten history holds no name. **The three that ran**
are the refusals that need no dependency: a tree whose name-shape rule
cannot be loaded, a tree whose registry cannot be read, and the tool's
own refusal when the dependency is missing.

**So the arms that skipped are the load-bearing ones.** They are the arms
that check the properties the job is judged by — that the history was
rewritten, that the tree at the tip is identical, that the merges were
kept, that the citations were re-pointed at the same width, that the
message was corrected, and that the rewritten history holds no name. The
three that ran check that the tool *refuses*; they do not check that it
*does* the thing.

**And the tree's rule says what a skipped witness is.**
`tests/evaluation/aggregate.py` says it in a line: *"A skipped witness is
a failed witness."* The harness classifies a required test's skip by the
reason it gives: a platform fact is accepted and recorded, a reason
naming no standing category **fails the blocker**. **A missing
dependency is neither** — it is not a fact about the machine, it is the
tree's environment failing to have what it declared. The reason the
witness gave named no standing category, so this tree's own mechanism
would have called it a failure. It did not, because the harness watches
the *mechanism* and this file's skip was inside a file the harness reads
as one required test: the harness saw a file that ran three arms, and
three arms that ran is not a skip.

**That is the hole this work closes.**

## 2. What it would take for the arms to run

Three ways, and the tree's own rule picks between them:

1. **A declared dependency.** `git-filter-repo` in the `dev` group, so
   `uv sync` installs it on a developer machine and on a runner alike.
2. **A fixture that does not need the tool.** The tool *is* a wrapper
   around `git filter-repo` — it derives rules, hands filter-repo a blob
   callback, and reads filter-repo's commit map. Rewriting a history
   without it means rewriting the rewrite, and the arms would then check
   a different tool from the one the tree ships.
3. **A skip that says plainly what was not checked.** An honest gap, named
   in the report.

**Measured: option 1 makes them run.** The dependency was added and the
witness was run against it:

```
$ pytest tests/test_history_rewrite.py -q -rs
...........                                                      [100%]
11 passed in 40.59s
```

**Ten arms run, none skipped.** The seven that were skipped pass against
the real tool on the real fixture — the tool's own behaviour was never
wrong; the arms simply never got to ask.

## 3. What was changed

### 3.1 The dependency is declared and locked

`pyproject.toml`'s `dev` group gains `git-filter-repo>=2.47,<3`, and
`uv.lock` carries `git-filter-repo 2.47.0`.

**It is a test-time dependency, not a runtime one.** The tool is a
maintenance script; the product's closure is what `NOTICE` §2.2 records,
and that closure is unchanged — **measured**: `uv export --frozen --no-dev`
over the old lock and over the new one produce **byte-identical**
requirement lines (1352 lines each, `diff` empty). The licence watch
(`scripts/notice_licence_watch.py`) reads that same `--no-dev` export, so
its figures do not move.

**The dev closure moves by exactly one package.** `uv export --frozen`
over the old lock and over the new one differ by `git-filter-repo==2.47.0`
and its two hashes, and by nothing else.

**The lock also dropped 142 lines of packages that were already
orphans, and that is not this change's doing.** `uv lock --refresh` on
the **pristine** tree, with no dependency added, removes the same
packages: `executing`, `wrapt`, and the eight `opentelemetry-*` packages.
Nothing in the lock depends on them — **measured**: a reverse-dependency
walk over the original lock finds **no** package that requires
`executing`, `opentelemetry-exporter-otlp-proto-http` or
`opentelemetry-instrumentation-httpx`, and the project's own root
dependencies do not include them either. They were carried by a lock
that had not been re-resolved since a dependency changed. The re-lock
that adds `git-filter-repo` is what notices them.

**`uv lock` is idempotent**: a second run over the same tree changes
nothing, so the lock a runner installs is the lock the tree holds.

### 3.2 The skip is honest

The skip reason is now a statement about **what was not checked**, not
about a missing tool:

> git-filter-repo is not installed, so the rewrite arms did not run: the
> history was not rewritten, the citation was not re-pointed, the commit
> message was not corrected, the exposure was not measured and the
> rewritten history was not checked for the name. Only the refusal arms
> ran. git-filter-repo is a declared dev dependency; if this skip is
> reported, the environment did not get it.

**Why that matters even though the skip is now unreachable.** The reason
is read by whoever reads the report, and by the tree's own harness. A
reason that names only the missing tool reads as a green report with a
footnote; a reason that names the five properties that were not checked
reads as an honest gap. The last sentence is the one that makes it a
*defect* rather than a *condition*: the dependency is declared, so a skip
means the environment did not get what the tree asked for.

### 3.3 The skip is watched — the new arm

The witness gains **one arm**, `test_the_rewrite_arms_are_not_skipped`.
It is the arm that makes the skip *watched* rather than merely
*stated*, and it has five parts:

1. **The arms are the ones the file names.** The list of rewrite arms is
   checked against the module's own functions — read off the functions,
   **not off the list**, so an arm renamed or added cannot drift away
   from the list that says which arms matter. The refusal arms are
   checked to carry **no** marker at all: they need no dependency, so a
   skip on one of them is a broken marker.
2. **The rewrite arms are not skipped.** The mark on each arm carries
   its condition as a plain bool, and the arm reads it. If the
   dependency is absent, the arms carry `skipif(True)` and this fails,
   **naming each arm**.
3. **The dependency is declared**, in `pyproject.toml`'s `dev` group.
4. **The dependency is locked**, in `uv.lock`. A declaration no lock
   carries is a claim nothing installs.
5. **The CI installs the dev group.** Read off
   `.github/workflows/python.yml`'s install step, not assumed: a
   workflow that changed to `uv sync --no-dev` would leave every runner
   without the dependency while the declaration and the lock both still
   named it.

**The skip reason is checked too**, whether or not the skip is active,
because a reason that says only "a tool was missing" is the green report
with a footnote.

## 4. The watcher's mutation

**A witness that has not been mutation-checked is a claim.** The
mutation here is the state the tree was in before this change: the
dependency absent.

**Measured**, by running the witness under an interpreter that cannot
import `git_filter_repo`:

```
$ pytest tests/test_history_rewrite.py -q -rs
E  AssertionError: the rewrite arms did not run:
E    test_the_tool_corrects_a_message_that_names_a_moved_commit
E    test_the_tool_measures_the_exposure_with_the_trees_own_rule
E    test_the_tool_prints_no_name
E    test_the_tool_re_points_the_citation_at_the_new_id
E    test_the_tool_refuses_a_blob_citation
E    test_the_tool_refuses_a_citation_it_cannot_resolve
E    test_the_tool_rewrites_the_fixture_and_measures_zero
...
1 failed, 3 passed, 7 skipped
```

**The run is red, not green.** Before this change the same environment
produced `3 passed, 7 skipped` and **exit status 0**. It now produces
**exit status 1**, and the failure names every arm that did not run and
says what to do about it.

**That is the whole point of the work.** A tree whose environment lost a
declared dependency used to look green while checking nothing about the
rewrite; it now looks red and says which arms it did not run.

## 5. The arms before and after

| | before | after |
|---|---|---|
| arms that run | **3** | **11** |
| arms that skip | **7** | **0** |
| what the skip said | "git filter-repo is not installed, and the rewrite arms need it" | — |
| exit status without the dependency | **0** (green) | **1** (red, naming the arms) |

**The eleven** are the ten the witness already had, plus the watcher.
**The three that ran before still run.** Nothing was removed.

## 6. What the fixture is, and why the arms are worth running on it

**The arms are worth running on the fixture because the fixture is a
history, not a mock.** It is built at run time by `_build_fixture`, and
it holds the things that make a rewrite a rewrite:

- a **merge**, so a rewrite that drops one is a rewrite of a different
  history. The arm counts the merges in the rewritten mirror and compares
  them with the fixture's.
- a **forward-pointing citation in a commit message** — a message naming
  a commit that is merged *later*, so filter-repo's own hash translation
  cannot resolve it. This is the case the tool's message pass exists for,
  and the arm asserts the pass **ran** ("message passes 1", "message
  citations 1") rather than measuring a fixture that never exercised the
  mechanism.
- a **redaction commit**, so the rules are derived from the history
  rather than written into the tool.
- **the tree's own rule**, loaded rather than re-typed, so the exposure
  the tool prints is the tree's number and not a copy of it.

**And the arms guard against a fixture that passes by construction.**
The arm that measures the exposure first asks the tree's rule whether
the fixture's name is of the shape the rule catches, and fails if it is
not — so a fixture that did not exercise the rule could not be mistaken
for one that did.

**The three defects the tree found in the tool are all in the arms that
were skipped**, which is what makes the skip worth closing rather than
documenting:

| defect | the arm that catches it |
|---|---|
| a rule with no material behind it collapsed documents | the whole job, exposure zero |
| a rule applied to a revision it does not describe | the whole job, exposure zero |
| an answer keyed by the full id left every abbreviated citation stale | the re-pointing arm |

**None of the three was being checked on any runner.** They were
checked only where a developer happened to have the tool.

## 7. The commands, and what they returned

Every run used `PYTHONPATH=E:/LabCairn/src`, `TEMP`/`TMP` at
`E:/labcairn-local/tmp`, and a `--basetemp` outside the repository. Each
run's exit status was read from the command itself.

| command | result |
|---|---|
| `pytest tests/test_history_rewrite.py -q -rs` (before) | `3 passed, 7 skipped in 3.82s` — exit 0 |
| `pytest tests/test_history_rewrite.py -q -rs` (after) | `11 passed in 40.59s` — exit 0 |
| `pytest tests/test_history_rewrite.py -q -rs` (dependency hidden) | `1 failed, 3 passed, 7 skipped` — **exit 1** |
| `pytest tests/test_ci_shard_coverage.py -q` | `48 passed in 13.71s` — exit 0 |
| `pytest tests/test_readme_accuracy.py -q` | `31 passed in 43.34s` — exit 0 |
| `ruff check .` | `All checks passed!` — exit 0 |
| `ruff format --check .` | `607 files already formatted` — exit 0 |
| `mypy` (strict) | `Success: no issues found in 610 source files` — exit 0 |
| `uv export --frozen --no-dev` (old lock vs new) | byte-identical, 1352 lines each |
| `uv export --frozen` (old lock vs new) | differs by `git-filter-repo==2.47.0` and two hashes |

**The witness's cost on this machine**: 40.6 s and 34.8 s over two runs
(43 s and 36 s wall). The shard file records this file's cost as
`0.0` — measured while the arms skipped. **That number is now wrong**,
and the shard witness did not catch it, because the rule it applies is
about *changed files* rather than about costs that were never measured
for the running configuration. **The runner's numbers are what the shard
file holds**, and this file's cost on a runner with the dependency is
roughly **35 to 45 seconds**, not zero. The integrating session's
re-measurement must replace the `0.0` with the runner's figure; a
partition that believes this file is free is a partition that is wrong by
that much.

## 8. What this contradicts

**The brief said "nine of its ten arms are skipped". The measurement says
seven of ten.** The witness has **ten** arms; **seven** carry the
rewrite marker and **three** do not — the two tree refusals and the
missing-tool refusal, which need no dependency. Measured both ways: the
pristine witness in an environment without the dependency gives
`3 passed, 7 skipped`.

**The earlier record says "2 passed, 7 skipped"**, which adds to nine
and not to ten, and its own §5 names three arms that still run. The
measurement wins: it is **3 passed, 7 skipped**. The earlier record is
left as it is — it is the tool's record, owned by the window that wrote
the tool — and this record carries the number that was measured.

**The brief's framing that the skip is a property of the tool's design
("`git-filter-repo` is not a dependency of this project") was the
situation, not a constraint.** The tool's record said the same and named
the same two options, and said the first one — declare it — "is the
right one", leaving the call to the integrating session because it
touches the lockfile. **That is the call this record carries out.** The
reasoning behind the old position still holds for the *runtime* closure
— `git filter-repo` rewrites a repository, and this repository is a
product, so it does not belong in the product's dependencies — which is
why it went into the `dev` group and not into `project.dependencies`.

**Three pre-existing failures were found and are not this change's doing.**
Each was measured on the **pristine** tree, with this change stashed, and
fails identically before and after. They are reported here because a
reader of this record will otherwise attribute them to the dependency.

| witness | why it fails | pristine? |
|---|---|---|
| `tests/test_no_reference_leakage.py::test_wheel_installs_clean_and_imports` | `PYTHONPATH` names the main checkout's `src`, so the editable install shadows the wheel the test installs. The test's own message says so: *"The editable install of the working tree shadowed the wheel, so this assertion proved nothing."* | **yes** |
| `tests/test_scaffolding.py::test_core_resolves_inside_the_source_tree` | the same shadowing: `labcairn.core` resolves to `E:/LabCairn/src/labcairn/core/__init__.py`, outside this worktree's `src`. | **yes** |
| `tests/test_record_citations.py::test_every_revision_the_records_cite_is_one_this_repository_has` | six citations in **other** windows' records (`batch-32-review`, `batch-34-review`, `LC-P1-14-outsider-path` and its count) name commits no branch, remote or tag holds. **This record contributes none of them** — the six are identical with the record present and absent. | **yes** |

**The first two are the rule the brief carries** — `PYTHONPATH` must be
set for every pytest run because the `.venv`'s editable install names the
main checkout — and these two witnesses are exactly the ones that
notice the shadowing. **They are measurements of this working
arrangement, not defects in the tree**, and this record does not attempt
to fix them: the brief forbids touching `src/`, and the arrangement is
the integrating session's.

## 9. What was not done, and why

- **The tool's own script was not touched.** `scripts/rewrite_history.py`
  is another window's file. This change is entirely about whether the
  witness runs.
- **The old record was not edited.** `docs/acceptance/history-rewrite-tool-2026-11-29.md`
  is the tool's record, and the tool's window owns it. This record is a
  new one, and the old record's §5 is corrected here rather than there.
- **No shard costs were invented.** The runner's numbers are what the
  shard file holds, and this record says what has to be replaced.
- **Nothing was pushed and no pull request was opened.** The integrating
  session does that.
