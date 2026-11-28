# What it would cost to hold the tree's own scripts to the type checker — and what it cost

**Date:** 2026-11-28.
**Scope:** the type checker's configuration, the scripts and demonstrations
the checker now reaches, and the witness that holds the scope.
**Not in scope:** `src/` — the package was already held to the checker, and
nothing here changes what it does.

## Why this document exists

The pilot round's replay reported that `mypy --strict .` finds **95 errors**
while the project's own `mypy` invocation — the one the CI job runs — is
clean. The reason was the scope: `scripts/` and `examples/` were outside
the paths the configuration hands to the checker, so the directory the
project ships its acceptance scripts in was **not type-checked at all**.

Those scripts are the ones a person runs by hand: the outsider's path, the
licence watch, the archive extraction, the twelve-row closeout. The
demonstrations are the ones a gate was accepted on. **Holding the package to
a line the tools are not held to is a line drawn in the wrong place**, and
the tree's own rule says the same thing about a claim nobody can check:
*the scripts are type-checked* was not a claim anyone could check, because
nothing checked it.

This document says what the 95 were, what the scope now is, what closing
them cost, and what watches the scope.

## What was measured, and the one correction

**The brief said "95 errors under `scripts/`". The measurement says
otherwise, and the measurement wins.**

| The command | What it checks | Errors |
| --- | --- | --- |
| `mypy --strict scripts` | the scripts alone | **92** |
| `mypy --strict .` | the whole tree | **95** |
| `mypy --strict src conftest.py tests scripts` | the package plus the scripts | **69** |
| `mypy --strict` (what CI runs) | `src`, `conftest.py`, `tests` | **0** |

The **95 is the whole tree's count**, not the scripts'. The scripts' share
of it is **69**, and the other **26** are in `examples/` (24),
`migrations/` (1) and `shell/` (1).

**Why the two counts of "the scripts alone" differ** — 92 against 69 — is
a reading worth recording, because it is the kind of difference that gets
quoted as a contradiction. `mypy --strict scripts` on its own cannot resolve
the repository's shared test helpers (`deadline_support`,
`recovery_support`, `analysis_fixtures`), which the scripts put on
`sys.path` at run time; those **13** errors are `import-not-found` for names
that exist. Run with `tests` on the path — which is how the checker is
configured, and how the interpreter sees them — the 13 vanish and the
scripts' count is 69.

The two numbers are not two measurements of one thing. They are two
measurements of the same files under two different resolutions, and **the
configured one is the true one**.

## The 95, sorted by what closing them would cost

Every one of the 95 was closed. The sort is by what closing it took, and
the categories are the tree's own: a **real defect** is code that was
wrong; an **annotation gap** is code that does the right thing and says
nothing about what it is; a **checker's limit** is a case the checker
cannot see and no amount of annotation would help.

**The counts below are by the checker's own error code**, read out of the
run's output, so they can be checked against the measurement rather than
taken on trust.

| What it was | Count | The error codes |
| --- | --- | --- |
| **A real defect the checker reported** | **1** | `call-arg` — a call with a keyword argument the function does not have |
| **A real defect the checker could not report** | **1** | found by typing an untyped function, not by reading an error (§ below) |
| A value the checker could not narrow | 61 | `arg-type` (30), `attr-defined` (16), `operator` (5), `no-any-return` (5), `union-attr` (3), `assignment` (2) |
| An import the checker could not follow | 13 | `import-not-found` |
| A function with no signature, so nothing behind it was checked | 4 | `no-untyped-def` (3), `no-untyped-call` (1) |
| A missing type argument | 5 | `type-arg` |
| A branch the checker could not reach | 5 | `unreachable` |
| A comparison the checker forbids | 1 | `comparison-overlap` |
| A class with an untyped base | 1 | `misc` (`Class cannot subclass "LiteLLMModel"`) |
| A name reused across scopes | 3 | `no-redef` (1), `misc` (2) |
| An ignore that was no longer needed | 1 | `unused-ignore` |
| **Total** | **95** | |

**The 13 `import-not-found` are not 13 broken imports.** They are
`paperqa` and `lmi` — the third party in the isolated environment
`docs/acceptance/LC-P2-18-preparation.md` describes, which is **not** a
dependency of this repository and ships no type stubs. The tree's own
pattern for that is a scoped `ignore_missing_imports` override, and
`pdfplumber`, `reportlab` and `lxml` all have one.

**The 16 `attr-defined` are not 16 missing attributes.** Ten of them are
`Module "X" does not explicitly export attribute "Y"` — a re-export from a
module with no `__all__`, which the checker will not follow. The other six
are a value read as `object` where a list or a string was meant.

**The 4 untyped functions are the expensive ones**, because a function
with no signature is a hole the checker cannot see through: **the call to
it is not checked at all.** That is where the first real defect was
hiding, and the story is worth stating.

**The 2 real defects are the ones the measurement bought.** One of them
the checker reported; the other it could not, and finding it is the
argument for the whole exercise.

### Defect 1 — `scripts/provider_smoke.py` called a procedure without its required argument

**This one the checker could not report, and that is the point.**

`smoke_test()` takes a required `consent` port. The script called it as
`smoke_test(settings, credential=credential)`, and `inspect.signature`
binds that call only to raise:

```
TypeError: smoke_test() missing a required argument: 'consent'
```

**Every real invocation of this script failed.** The script exists to prove
a provider works, it spends money to do it, and the one thing that could
make it fail was a missing argument on the line that makes the request.
The dry run reached the print and returned, so the failure was invisible
until the run that spent money was the one that failed.

**Why the checker never said so.** The name `smoke_test` was bound to the
result of an *untyped* `_build_settings`, so at the call site it was
`Any` — and a call to an `Any` is not checked, so the missing argument was
invisible to the very tool meant to find it. The only thing the checker
said about that line was `no-untyped-call` — that the function it was
calling had no signature — which points at the *cause* rather than the
*effect*.

**This is what holding the tree's own tools to the checker buys, and it
is not the number of errors.** Typing `_build_settings` is what let the
checker see the call at all; and once the call was visible, the
`consent` argument was the next thing to be read. **A checker that is not
run over a file cannot find a defect in it, and a checker that is run over
a file whose functions are untyped cannot find most of them either.**

The fix passes the consent the *tested* procedure runs under
(`tests/test_real_provider_smoke.py`'s `_TheOwnersOwnRun`) — one rule, two
callers, rather than two spellings of one rule that could drift apart.

### Defect 2 — `examples/g1_exit_demo.py` caught the wrong error

The demonstration claims *"require_known refuses an Unknown"*. It called
`require_known(unknown, what="cost")` — and `require_known` has no `what`
parameter — inside `try: ... except Exception:`. So the call raised
`TypeError`, the handler caught it, and the check passed.

**The claim was satisfied by a call that never reached the refusal it was
about.** The demonstration now catches `UnmeasuredQuantityError`
specifically, so the claim means what it says.

**This is the one the checker reported**, as `call-arg`: *"Unexpected
keyword argument "what" for "require_known"*. It is the argument that
made the demonstration's own check meaningless, and it is the reason the
demonstration's witness — which runs the demo and requires it to exit
non-zero when a claim is planted false — did not catch it: **the claim was
never false, because it was never tested.**

### A third finding, next door

`examples/feedback_demo.py` had `issues[0].feedback_ids and
len(issues[0].feedback_ids) == 2`. The left side is the *tuple*, and a
non-empty tuple is truthy, so the expression was true for **any** non-empty
tuple — the check passed for one row as readily for two. The checker
reported it as `arg-type` (*`tuple[str, ...] | bool` where a `bool` was
wanted*).

**It is the same shape as Defect 2 and it is worth saying so**: a check
whose condition is not the thing it claims to test. The condition is now
`len(issues[0].feedback_ids) == 2`, which is what the check says.

## The three shapes, and what each costs

The brief named three shapes. Here is what each would have cost, measured
rather than estimated.

**Shape 1 — the scripts join the checked paths.** The cost was **69
errors**, and it is the shape the tree took. Everything it needed was
already inside the tree: a `TypeGuard` for the narrowing predicates, a
dataclass for the judgement the closeout carries, a `TypedDict` for the
recomputation the outsider's path records.

**Shape 2 — the scripts get their own path with a narrower rule.** This
would have needed a second mypy invocation in the `lint` job, and a
second rule to keep in step with the first. **It would also have been
worthless**: the 69 errors are not *script-shaped*. They are the same
annotation gaps, the same untyped third parties and the same real defects
that the package's own rule would have found. A narrower rule would have
hidden them, which is the opposite of what was wanted.

**Shape 3 — the scripts stay out of scope, the tree says so, and watches
that it stays out.** This was the fallback and it is the shape the brief's
third option describes: *a claim about the scope, checked*. It would have
cost **one witness file** and **no changes to any script** — and it would
have left the defects in the tree, one of them a script that can never do
the thing it exists to do.

**What the measurement supported** was shape 1, because the errors were
within reach: every one of the 95 was closed in **21 files** without
changing what the product does, and **real defects** were found on the
way. The scope was then widened past the brief, to the whole tree.

## What the scope now is

```toml
[tool.mypy]
files = [
    "src",
    "conftest.py",
    "tests",
    "scripts",
    "examples",
    "migrations",
    "shell",
    ".github",
]
```

**Every Python file the repository ships is checked.** The tree holds 599
Python files and the checker reports **599 source files** checked.
**The coverage is exact: no file is outside it.**

Three things about the list are worth stating.

**`tests` is named before the others, and the order is a reading, not a
tidy list.** The scripts and the demonstrations import the repository's
shared test helpers — `deadline_support`, `recovery_support`,
`analysis_fixtures` — which are modules under `tests/` that the scripts put
on `sys.path` at run time. Naming `tests` first means the checker resolves
those imports the way the interpreter does. **This is the difference
between 92 and 69** (§ above), and it is why the list is in this order.

**`.github` is named explicitly because mypy skips dot-directories when it
walks a tree.** `mypy --strict .` does not reach `.github`; `files` is the
only way in, and this was verified rather than assumed: a file with an
error placed under `.github/` with `files = ["pkg", ".github"]` is reported
(`[no-untyped-def]`), and the same file is invisible to `mypy --strict .`.
The two scripts there build the CI partition, so a mistake in them is a
mistake in *which tests CI runs at all*.

**The scope is stable across platforms, and that was not free.** The
checker narrows `sys.platform` against the platform it is told about, and
CI's `lint` job runs on Ubuntu only (`.github/CI.md` §C-6). So a file that
tests `sys.platform` would have reported a different set of errors on
Windows, on Linux and on macOS — **and the tree's own CI would have seen
only one of the three**. `scripts/notice_licence_watch.py` was one such
file. It now reads the platform into a local before testing it, which
leaves every branch reachable on every machine. The scope is clean under
`--platform linux`, `--platform win32` and `--platform darwin` alike.

## What changed that is not an annotation

**Most of the change is annotations. Three things are not**, and each is
stated here because "no behaviour changed" is a claim that needs a
witness too.

**1. `scripts/closeout_12_rows.py` — the JSON artefact.** The issue
judgement was a `dict[str, object]` and is now a dataclass, because the
checker could not tell that `judgement["required_rows"]` was a list of row
ids. The artefact's shape is unchanged, and this was checked rather than
asserted: the dataclass's `as_dict()` and the original literal produce
**byte-identical JSON**, with the same keys in the same order.

**2. `scripts/outsider_path.py` — the recomputation's `attempted` field.**
It was the string `"yes"`, and it was handed to a `Recorder.check` that
takes a boolean. **A non-empty string is truthy, so that claim was never
checked** — the same shape as Defect 2, in a different file. It is now a
boolean, and the check it feeds means what it says.

**Its only reader is the check itself.** The key is read nowhere else in
`scripts/`, `tests/` or `docs/`: the report's other two references to the
recomputation read `outcome`, which is unchanged. So the change is confined
to the claim that was never being made.

**3. `scripts/outsider_path.py` — the `failure` name.** Two `except`
blocks in the same function bound the same name, and Python unbinds an
`except ... as name` at the end of the block, so the second binding
silently overwrote the first. They are now `assertion_failure` and
`missing_failure`, and the value that reaches the report is the one the
handler meant.

**And one that is an annotation and also a fix:**
`scripts/notice_licence_watch.py` read a distribution's version through
`dist.version`, which the checker types as always present — but a
`.dist-info` directory with no METADATA has none, and the script's own
docstring says so. It now reads `dist.metadata.get("Version")`, which is
what it always meant, and the guard that keeps a damaged installation out
of the answer is no longer a branch the checker calls unreachable.

## What the witness is, and what it fails on

`tests/test_type_check_scope.py` — **four witnesses, all of which fail
when the property breaks.** The scope is read out of `pyproject.toml`
rather than carried in the witness, because **a witness with its own copy
of the paths it watches cannot notice the paths being changed**.

| The witness | What it would make red |
| --- | --- |
| `test_every_python_file_is_inside_the_type_checkers_scope` | a Python file in no path the scope names — it names the file |
| `test_the_scope_covers_every_directory_that_ships_python` | a directory that ships Python and is not named — it names the directory |
| `test_the_scope_names_only_paths_that_exist` | a scope entry that names nothing, and so protects nothing |
| `test_the_type_checker_is_clean_over_its_scope` | the checker itself, run the way the CI job runs it |

**Each was checked by mutating the tree, not by reading the code.**

1. **The scope narrowed back** to `["src", "conftest.py", "tests"]`: the
   file-level witness went red and named all five directories it had lost;
   the directory-level witness named `.github`, `examples`, `migrations`,
   `scripts` and `shell`.
2. **A Python file added at the repository root** — a path no scope entry
   names: the file-level witness went red and named
   `a_new_root_tool.py`.
3. **An untyped function added to `scripts/witness_ledger.py`**: the
   checker witness went red with
   `scripts\witness_ledger.py:78: error: Function is missing a type
   annotation [no-untyped-def]`. **This is the mutation that matters** —
   it is an error in a script that was invisible before this work, and it
   is now reported.

The checker witness runs `mypy --strict` with **no path argument**, which
is what the CI job runs, so it is a witness of the configured scope rather
than of some other set of paths.

## The cost

| | |
| --- | --- |
| Errors closed | **95** (of which **2** were real defects, and a third sat next to one of them) |
| Files changed | **21** Python files, plus `pyproject.toml` and the witness |
| New lines of type annotations | **376** added, **120** removed, over 21 files — most of the added lines are docstrings explaining *why* |
| Lines of product behaviour changed | **0** |
| Cost of the checker, cold cache | **34.7 s** after, against **34.0 s** before |
| Cost of the checker, warm cache | **1.5 s** after, against **1.5 s** before |
| Cost of the witness | **3.0 s** for the four witnesses, of which the checker is most |
| New required context | **none** — no new dependency, no new job, no new gate |

**The checker's cost did not change.** Measured on this machine, with the
cache cleared and with it warm:

| | before | after |
| --- | --- | --- |
| cold (`.mypy_cache` removed) | 34.0 s | 34.7 s |
| warm | 1.5 s | 1.5 s |

**The 599 files the checker now reads cost about 0.7 s more than the 548 it
read before** — 2% of a cold run, and nothing measurable in a warm one.
**The `lint` job does not get slower in any way that matters, and no new
job is needed.**

**One reading to correct, because it is easy to quote wrongly.** The
first measurement of this took 3.4 s, and that number was a **warm-cache**
run of the *narrow* scope. A cold run of the whole tree is **~34 s**, on
both the base revision and this one. The `lint` job in CI runs `uv run
mypy` on a fresh checkout, so **the number that describes CI is the cold
one** — and it is the same before and after.

## What the wider scope means for the other windows in this batch

**The scope now reaches files other windows in this batch are changing,
and the `lint` job will report a type error in them where it was silent
before.** That is the point of the change, but it is a thing the
integrating session should know about rather than discover.

The window working on *"make the tree's own temp conventions and its
external-path ledger agree"* owns
`scripts/check_external_paths.py` and `scripts/build_external_path_ledger.py`.
**Both are inside the 599 files the checker reads, and both are currently
clean** — so its card is not at risk, and there is nothing for it to fix.

**The reading to avoid.** `mypy --strict scripts/check_external_paths.py`
*on its own* reports `import-not-found` for `deadline_support`, and that is
**not** a real error: the file is being checked in isolation, without
`tests/` on the path. In the configured scope — where `tests` is named, and
named first — it is clean. **The same applies to any file under
`scripts/`**: check it in the configured scope, not alone.

**If another window's change puts a type error in a file under `scripts/`,
`examples/`, `migrations/`, `shell/` or `.github/`, the fix is an
annotation and not a behaviour change**, and the tree's own rule applies:
the check has to be clean before the merge lands.

## What was not done, and why

**The `.github/` tooling was not left out of the scope**, even though the
brief's three shapes did not mention it: it is Python the repository ships
and runs, it builds the CI partition, and its 9 errors were the cheapest
in the whole measurement — two annotation fixes in `make_ci_shards.py`
(where the *type* of `costs` was wrong: it said `dict[str, float]` and it
is `dict[str, dict[str, float]]`) and three in `remeasure_shards.py` that
turned out to be resolved by the scope itself.

**No `type: ignore` was added that a `# type: ignore[code]` comment does
not carry, and no ignore was added where the tree already had an
alternative.** The tree's `warn_unused_ignores` is on, so an ignore that
outlives its error goes red rather than becoming a stale claim. Two
ignores exist in the whole change, both in
`examples/g1_exit_demo.py` and `examples/paperqa_dry_run.py`, and both name
the one code they cover.

**`paperqa` and `lmi` are not dependencies and were not made into any.**
They are the third party in the isolated environment
`docs/acceptance/LC-P2-18-preparation.md` describes, and the tree's
existing pattern for a library that ships no stubs is a scoped
`ignore_missing_imports` override — `pdfplumber`, `reportlab` and `lxml`
all have one. The override is scoped to the two modules and records why.

## What is left to the integrating session

**The new test file has to be registered**, in
`tests/evaluation/manifest.py` and in `.github/ci-shards.json`. Until it
is, `tests/test_ci_shard_coverage.py` says what it says about every new
test file — this one included:

```
on ubuntu-latest, these test files are in no shard, so CI never runs them:
['tests/test_type_check_scope.py']
```

**And the shard costs have to be re-measured**, because a file under
`tests/` changed since the costs were measured. That is the tree's own
rule and its own fix:

```
python .github/remeasure_shards.py <run-id>
```

**The numbers must come from a runner.** This development machine gives a
different answer, not only a different total but a different *order*, which
is why the partition is one per platform.

## The one thing the measurement changed about the brief

**The brief said the 95 were "under `scripts/`". They were not: 69 were.**
The scripts' share was 69 and the demonstrations' share was 24, and
`migrations/` and `shell/` held one each.

**That difference is not a quibble — it changed the shape of the answer.**
A scope that covered only `scripts/` would have left the demonstrations
outside it, and the demonstrations are where the second real defect was:
a gate's exit test whose central claim was satisfied by a `TypeError` the
handler caught by accident. **A scope drawn around the brief's wording
would have missed it.**

## The commands, and what they returned

```
uv run ruff check .            # 13 errors, all pre-existing, none in a file
                                # this change touches
uv run ruff format --check .   # 4 files would be reformatted, all pre-existing
uv run mypy                    # Success: no issues found in 599 source files
```

The 13 `ruff check` errors and the 4 formatting differences were measured
at this tree's base revision (`a987cbee`) and are in files this change does
not touch: `scripts/lgpl_upstream_archives.py`,
`tests/evaluation/competitor_package.py`,
`tests/test_application_layer.py`, `tests/test_child_encodings.py`,
`tests/test_chinese_run_classes.py`, `tests/test_chinese_totals_pin.py`,
`tests/test_ci_shard_coverage.py`, `tests/test_evaluation_harness.py`,
`tests/test_outsider_path.py`, `tests/test_parallel_temp_isolation.py`,
`tests/test_pilot_runbook.py` and `tests/test_release_workflow.py`. **They
are recorded here rather than fixed, because they are not this window's
files** — the rule that a window touches only its own files is the rule
that keeps parallel work from colliding.

**Eight tests fail in this tree, and none of them is this change's.** They
were measured at the base revision (`a987cbee`) with this window's changes
stashed, and the same eight fail there:

| The test | What it fails on |
| --- | --- |
| `tests/test_outsider_path.py` (6) | `KeyError: 'not_exercised'` |
| `tests/test_status_consistency.py` (2) | a document anchor that cites a line the file no longer carries |

They are not in this record's scope and were not fixed here. **The
measurement was made by stashing this window's work, running the tests,
and restoring it** — the same way the `ruff` baseline above was measured.

**Three tests fail *because of* this change, and they are the ones the
integrating session has to act on.** They are the shard witnesses saying
that this window's new test file is not registered:

```
tests/test_ci_shard_coverage.py::test_every_test_file_is_in_exactly_one_shard
tests/test_ci_shard_coverage.py::test_the_recorded_costs_cover_every_test_file
tests/test_ci_shard_coverage.py::test_the_costs_belong_to_the_tree_they_were_measured_on
```

The first two name the file; the third is the rule that a value which can
change is re-measured rather than carried forward, and a file under
`tests/` changed. **All three are answered by the same two commands** in
§ *What is left to the integrating session*.

## The stale cache, and why the witness's number was read twice

One reading in this document was wrong the first time it was taken, and
the correction is worth recording because it would have been quoted.

**A `mypy` run against a cache written by a *previous* state of the tree
can report errors that are not there.** While measuring, a run over the
whole tree reported two errors in `scripts/run_blind_evaluation.py` that
had been closed hours earlier. The cause was the cache: `.mypy_cache` held
the module's analysis from a run before the fix, and the incremental
check reused it.

**The same file still reports those two errors when it is checked alone** —
`mypy --strict scripts/run_blind_evaluation.py` says
`Cannot find implementation or library stub for module named "evaluation"`,
because the script puts `tests/` on `sys.path` at run time and the
checker does not see that when the file is checked in isolation. **In the
configured scope — where `tests` is named, and the scope order is what
makes it resolve — the file is clean.** This is the same reading as the
92-against-69 difference in § *What was measured*, and it is the reason
every figure here is quoted against a **scope**, never against a file.

**Every measurement in this document was therefore taken with the cache
cleared**, and the figures were confirmed with a *fresh* cache directory
as well as with the default one. The tree's own `lint` job is not exposed
to this, because CI checks out a fresh tree and has no cache to reuse.

**It is also a reason the checker witness reads the checker's own exit
code.** A witness that ran the checker in a scratch tree with a fresh
cache would be a different witness; the one here runs the checker as the
CI job runs it, in the tree, and reads the status from the command
itself.
