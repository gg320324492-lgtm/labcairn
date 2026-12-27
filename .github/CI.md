# The CI, and what each job is for

This record belongs to `.github/workflows/python.yml`,
`.github/workflows/shell.yml` and `.github/ci-shards.json`. It says what runs,
why the jobs are arranged this way, and — where a number is a runner
measurement — which run it came from.

## The shape of a run

Four kinds of job:

| job | workflow | runner | what it runs |
| --- | --- | --- | --- |
| `lint` | `python.yml` | `ubuntu-latest`, one runner, no matrix | `ruff check .`, `ruff format --check .`, `mypy --strict` |

**What `mypy --strict` covers.** It is run with **no path argument**, so the
`[tool.mypy] files` list in `pyproject.toml` decides — and that list names
**every Python file the repository ships**: `src`, `conftest.py`, `tests`,
`scripts`, `examples`, `migrations`, `shell` and `.github`. The scope was
widened from the package alone on 2026-11-28, when `mypy --strict .` over
the whole tree found **95 errors** in the four directories the list had
left out; all of them are closed, and the two real defects that were among
them are described in
`docs/acceptance/type-check-scope-2026-11-28.md`. **The scope is watched**
by `tests/test_type_check_scope.py`, which fails if a Python file is in no
path the list names — so a script added outside the scope is a file the
type checker never sees, and every other check would stay green while it
went.
| `python-quality (${{ matrix.os }}, shard N)` | `python.yml` | 2 platforms × 8 shards = 16 jobs | `pytest` on that shard's files only |
| `evaluation` | `python.yml` | `ubuntu-latest`, one runner, no matrix, **schedule event only** | `python -m tests.evaluation --classes unit,integration,negative,e2e,repository` |
| `shell-test (${{ matrix.os }})` | `shell.yml` | 2 platforms = 2 jobs | `node --test 'test/*.test.mjs'` in `shell/` |

The shard partition and its measured per-file costs live in
`.github/ci-shards.json`; `tests/test_ci_shard_coverage.py` watches that
every test file is in exactly one shard on every platform and that the shard
count matches the workflow's matrix. **That file also watches the names branch
protection identifies — across every workflow file, and on the names GitHub
actually renders**, one per matrix leg, not on the name templates as written.
The distinction is what `release-dependency-licences (matrix.os)` needed (see
2026-11-11 below): as a template it looked distinct from everything.

## 2026-12-03 — every job has a timeout, and each value names its measurement

**What changed.** Every job in `.github/workflows/` now declares
`timeout-minutes`. Before this, only `provider-smoke.yml`'s
`real-model-smoke` did (15 minutes); the other ten jobs relied on GitHub's
default, which is **six hours**. A hung step — a `pytest` waiting on a
socket, a `pnpm install` waiting on a registry, the evaluation harness waiting
on a subprocess that will never return — holds its runner for all six, and
on a busy day that is the runner a pull request is waiting for. The run is
red either way; what the value changes is when the runner comes back.

**The values, and the run each is a multiple of.** The "longest measured" is
the longest job wall-clock time found by `gh run view <id> --json jobs` over
the last 40 runs of each workflow, read on 2026-12-03. Wall-clock is the job's
`startedAt`→`completedAt`, which is what `timeout-minutes` bounds — not the
pytest step alone.

| job | longest measured | run | timeout | multiple |
| --- | ---: | --- | ---: | ---: |
| `lint` | 72 s | 46938657486 (2026-12-02) | 15 min | 12.5× |
| `python-quality` (any leg) | 2498 s / 41.6 min | 46644666934 (2026-12-01) | 90 min | 2.2× |
| `evaluation` | 4275 s / 71.3 min | 46432383717 (2026-11-30) | 120 min | 1.7× |
| `lockfile-consistency` | 45 s | 46953250103 (2026-12-02) | 15 min | 20× |
| `reference-exclusion` | 41 s | 46450694716 (2026-11-30) | 15 min | 22× |
| `release-contents` | 193 s / 3.2 min | 46946761597 (2026-12-02) | 30 min | 9.3× |
| `release-dependency-licences` | 44 s | 46462977962 (2026-11-30) | 15 min | 20× |
| `secret-scan` | 15 s | 46639589785 (2026-12-01) | 15 min | 60× |
| `shell-test` (windows leg) | 125 s | 46946761917 (2026-12-02) | 20 min | 9.6× |
| `web-quality` | 112 s | 46501047344 (2026-11-30) | 20 min | 10.7× |
| `real-model-smoke` | 35 s | 45623205952 (2026-11-25) | 15 min (pre-existing) | 25.7× |

**`python-quality` is set from the worst shard, not from today.** The job
must cover a 31-minute shard (run 46651740326, 2026-12-01) and a 42-minute
shard (run 46644666934, 2026-12-01) alike; today's quieter reading of
14 minutes (run 46878203070, 2026-12-02) is not the figure to set from. The
multiple is 2.2× rather than 1.5× on purpose: the Windows runner is the leg
that moves, and a timeout a slow-but-honest run could trip would turn a green
suite red for the reason the shards exist to avoid.

**The sub-minute jobs take a flat 15–30 minutes, not a multiple.** A 1.5×
margin on a 45-second job is 68 seconds, and one cold cache or one slow
registry fetch would trip it. Those values are not budgets for the work — they
are bounds on a hang, and a quarter of an hour is already a two-order-of-
magnitude reduction from six hours.

**What watches it.** `tests/test_ci_shard_coverage.py`'s
`test_every_job_declares_a_positive_timeout` reads every workflow and fails
if a job declares no `timeout-minutes`, or declares one that is not a positive
whole number. A job that genuinely cannot be bounded is named in
`_TIMEOUT_EXEMPTIONS` with its reason — the table is empty today, and a job
that omits the key is reported rather than silently allowed. The witness's own
demonstration (`test_the_timeout_witness_fails_on_a_job_that_omits_the_key`)
proves it catches the missing-key shape, a zero, and a string, and leaves a
valid value alone.

## 2026-11-11 — the required-check set, measured

Branch protection lives outside the repository, so the repository can only keep a
**dated reading** of it — and a dated reading is what lets a later one be compared
with it. The first reading was measured 2026-11-11 at
`1e183b16437cf17a7638456b8d2350198eced7b5`, when the matrix had five shards and
every shard leg was among the names:

```
gh api repos/gg320324492-lgtm/labcairn/branches/main/protection \
  --jq '.required_status_checks.contexts | length'   # -> 17
```

The 17 contexts, printed one per line: the names that call returned. It returned
fifteen on 2026-11-11 at `1e183b16437cf17a7638456b8d2350198eced7b5`; it was
read again on 2026-11-18 at `ce45779c9399575e25ca81a4318f37d7d4b565f5` with the
same fifteen names, the matrix having grown to six shards in the meantime; and
read once more on 2026-11-18 at
`f11fc332278de65c5db8d4d7bb997d10b50e3c75` with **seventeen** — the fifteen
above and the two `shard 5` legs the matrix grew on 2026-11-15, which the owner
added to GitHub's protection that day. The newest reading is a file a program can
read — `docs/ci/required-checks-reading.json` — and it is the file
`tests/test_ci_shard_coverage.py` checks against this block (see 2026-11-18
below).

<!-- required-status-checks:begin — measured 2026-11-18 at f11fc332278de65c5db8d4d7bb997d10b50e3c75; the 2026-11-11 reading at 1e183b16437cf17a7638456b8d2350198eced7b5 returned fifteen -->
- `web-quality`
- `reference-exclusion`
- `secret-scan`
- `lockfile-consistency`
- `python-quality (ubuntu-latest, shard 0)`
- `python-quality (ubuntu-latest, shard 1)`
- `python-quality (ubuntu-latest, shard 2)`
- `python-quality (ubuntu-latest, shard 3)`
- `python-quality (ubuntu-latest, shard 4)`
- `python-quality (ubuntu-latest, shard 5)`
- `python-quality (windows-latest, shard 0)`
- `python-quality (windows-latest, shard 1)`
- `python-quality (windows-latest, shard 2)`
- `python-quality (windows-latest, shard 3)`
- `python-quality (windows-latest, shard 4)`
- `python-quality (windows-latest, shard 5)`
- `lint`
<!-- required-status-checks:end -->

<!-- unprotected-jobs:begin — read 2026-11-18 at f11fc332278de65c5db8d4d7bb997d10b50e3c75 -->
- `evaluation`
- `real-model smoke`
- `release-contents`
- `release-dependency-licences (ubuntu-latest)`
- `release-dependency-licences (windows-latest)`
- `shell-test (ubuntu-latest)`
- `shell-test (windows-latest)`
- `python-quality (ubuntu-latest, shard 6)`
- `python-quality (ubuntu-latest, shard 7)`
- `python-quality (windows-latest, shard 6)`
- `python-quality (windows-latest, shard 7)`
<!-- unprotected-jobs:end -->

**`lint` is in that list.** The 2026-11-02 record that introduced the job said it
"reports without blocking" until the owner added it; the owner has since added it,
and the sentences in `CLAUDE.md` and `docs/handoff/CURRENT.md` that said otherwise
are corrected to this measurement. **When it was added is not recorded anywhere in
this repository** — only that the 2026-11-02 sentence was true when written and is
not true now. **What the workflows cannot do is make it so**: no file here can add
or remove a required check.

**The rest of the setting — same call, same date, exit 0:**

```
gh api repos/gg320324492-lgtm/labcairn/branches/main/protection \
  --jq '{reviews: .required_pull_request_reviews,
         strict: .required_status_checks.strict,
         admins: .enforce_admins}'
# -> {"admins":{"enabled":true,…},"reviews":null,"strict":true}
```

- **`reviews: null`** — GitHub requires no review of a pull request into `main`.
  The review this project treats as the gate is the one the repository arranges,
  not one the setting enforces. **The owner decided on 2026-11-11 that no
  required review is added**, so this stays `null`; nothing here changes it.
- **`strict: true`** — the required checks must be re-passed on the branch's tip
  before a merge, so a merge cannot carry a green set measured on an older commit.
- **`admins: {"enabled": true}`** (`enforce_admins`) — the seventeen checks bind
  administrators as well.

**Seven names the tree offers are not in the list:** `evaluation` and
`real-model smoke` (schedule-only, so branch protection cannot see them at
all), `release-contents` and both `release-dependency-licences (…)` legs
(tag-triggered; they run on pull requests but are not required), and both
`shell-test (…)` legs. They are listed
in the `unprotected-jobs` block above, so the gap is a list and not a silence.
`tests/test_ci_shard_coverage.py` watches the direction that can actually break
a merge — **every name in the list must be a name some job in
`.github/workflows/` reports**, because a required check naming a name no job
reports is a check GitHub waits for forever. It does not watch the seven, and it
must not: which of them become required is the owner's decision, recorded below.

**The two `shard 5` legs are a gap, not a decision.** The six-shard matrix
arrived on 2026-11-15; the protection was last read on 2026-11-11, when the
matrix had five shards and every shard leg was required. The owner has not
added the two new legs, so **a pull request can merge with `shard 5` red** —
the tests in those two shards are real tests, and the merge does not wait for
them. Adding them is the owner's call on GitHub; this repository's part is to
say so, which is what the `unprotected-jobs` block and the reading record do.

> **Dated snapshot — true when written, superseded since.** The paragraph above
> is the state as of 2026-11-11, the date of this section, and it is left as
> written. On 2026-11-18 the owner added both `shard 5` legs to GitHub's
> required status checks, and the reading taken that day at
> `f11fc332278de65c5db8d4d7bb997d10b50e3c75` returns seventeen contexts — the
> fifteen of 2026-11-11 and those two legs, `strict` still true and none of the
> fifteen lost (`gh api
> repos/gg320324492-lgtm/labcairn/branches/main/protection --jq
> '.required_status_checks.contexts | length'` → 17 at that reading). The two
> legs are therefore no longer named in the `unprotected-jobs` block, and the
> reading record's `pending_protection_additions` is empty.

**The owner's decision, taken 2026-11-11.** `shell-test
(windows-latest)` and `shell-test (ubuntu-latest)` run on every pull request
and **are not required**, and the owner decided on 2026-11-11 that they stay
that way. Making them required is the owner's call and this repository only
offers the two names; the decision was to keep the measured set as it stands.
The same day the owner decided that **no required review is added**: the
review this project treats as the gate stays the one the repository arranges
(two layers, an implementer and a reader that did not write the code), not one
GitHub enforces.

## 2026-11-18 — the reading becomes a record a program can check

**What drifted, and why nothing caught it.** The required-check set was a
hand-written list in this file and a count in three pointers, and the two came
apart. On 2026-11-15 the matrix went to six shards and the list here was
reshaped to the workflow's shape — seventeen contexts — while the protection on
GitHub stayed at the fifteen the 2026-11-11 call returned. **The list stopped
being a reading and became the shape of the workflows wearing a reading's
name.** No witness could tell, because every name in it was a name some job
reports: the shape check and the reading check said the same thing, and the
shape was the thing that had changed.

**What is recorded now.** `docs/ci/required-checks-reading.json` holds the
reading in a form a program can read: the instant it was taken, the revision
it was taken at, the names it returned, the names every workflow in the tree
reports, and the names that are reported and not required. Read on 2026-11-18
at `ec3870ecec86d2c6dead0936d2ab80b68e316c1e`, it returned the same fifteen
contexts, and it named the two `shard 5` legs as reported and not required.

**What the witness checks, and what it cannot.** `tests/test_ci_shard_coverage.py`
checks that the file agrees with itself and with the tree: every required
context is a name a workflow reports, the two lists together are exactly the
names the tree reports, the revision is a commit this checkout still has, the
shard count is the workflow matrix's, and the file and this block name the same
set. **It cannot check GitHub's actual protection** — CI holds no credentials,
so a context added or removed on GitHub is invisible until somebody re-reads it
with credentials and rewrites the file. That gap is stated here rather than
closed, because closing it is the owner's setting to change and this
repository can only read it.

**One mismatch this change did not repair, recorded rather than hidden.**
`docs/REPOSITORY-MAP.md` still reads "seventeen required contexts at that
reading", and that sentence puts two quantities in one: the reading was
**fifteen** and seventeen is the **shape**. The file is outside the scope of
this change, so the sentence is still there; the witness reads it as the shape
statement it ends with and watches that number against the matrix, and the
reading's own number against this block. **The file's sentence should be
corrected to fifteen**, and that correction is not this change's to make.

> **Dated snapshot — true when written, superseded since.** The paragraph above
> is the state as of 2026-11-18, and it is left as written: at that reading the
> required-check set was fifteen and the workflows' shape seventeen, and the two
> numbers in one sentence were the mismatch this paragraph recorded. On
> 2026-11-18 the owner added the two `shard 5` legs, so the reading and the
> shape are now the same seventeen, and `docs/REPOSITORY-MAP.md`'s sentence was
> corrected to name seventeen — the reading — rather than the shape. The
> reading is `docs/ci/required-checks-reading.json`, taken at
> `f11fc332278de65c5db8d4d7bb997d10b50e3c75` (`gh api
> repos/gg320324492-lgtm/labcairn/branches/main/protection --jq
> '.required_status_checks.contexts | length'` → 17 at that reading).

## 2026-11-18 — every test file is in a leg a merge waits for

**What was wrong.** The reading above names fifteen contexts, and two of the
twelve shard legs — `python-quality (ubuntu-latest, shard 5)` and
`python-quality (windows-latest, shard 5)` — are not among them. A test file
that sits **only** in one of those legs is a test file **no required check
runs**: the same hole as a file in no shard at all, wearing a different hat.
On the partition built from the costs measured at
`ceec5b2251b26290ba44bab02ba2f52ac35a7144`, **nine** test files sat only in
the two unprotected legs.

> **Dated snapshot — true when written, superseded since.** The paragraph above
> is the state as of 2026-11-18, and it is left as written: the reading then
> named fifteen contexts, and the two `shard 5` legs were among the names the
> tree reported and the protection did not wait for. The owner added both legs
> on 2026-11-18, and the reading taken that day at
> `f11fc332278de65c5db8d4d7bb997d10b50e3c75` names seventeen contexts — all
> twelve shard legs among them. The constraint `.github/make_ci_shards.py`
> enforces therefore has nothing left to repair: every leg the matrix expands
> to is a leg the reading names, so the partition is the plain balance again.

**What the partition does now.** `.github/make_ci_shards.py` reads the same
dated reading, and keeps every test file in at least one leg the reading
names: a file is taken out of an unprotected leg and put into a protected one,
and a file of nearly the same measured cost takes its place, so the balance the
measurement implies survives the move — on 2026-11-18 the nine moves changed
each leg's measured load by less than a tenth of a second.

**What watches it.** `python .github/make_ci_shards.py --check` asks the
question the other way round — which files are in no leg the reading names —
and **the `lint` job runs it on every pull request**, so the property is
checked on every change instead of being a fact that was true once.

**What it does not do.** It does not change the protection setting, which is
the owner's: the reading of 2026-11-18 at
`ce45779c9399575e25ca81a4318f37d7d4b565f5` still does not find the two
`shard 5` legs among the fifteen. When the owner adds them, the reading
changes, the constraint has nothing left to repair, and the partition returns
to being the plain balance.

> **Dated snapshot — true when written, superseded since.** The paragraph above
> is the state as of 2026-11-18, and it is left as written: the reading of that
> day at `ce45779c9399575e25ca81a4318f37d7d4b565f5` did not find the two
> `shard 5` legs among the fifteen. The owner added them on 2026-11-18, so the
> reading taken that day at
> `f11fc332278de65c5db8d4d7bb997d10b50e3c75` returns seventeen contexts,
> `strict` still true and none of the fifteen lost (`gh api
> repos/gg320324492-lgtm/labcairn/branches/main/protection --jq
> '.required_status_checks.contexts | length'` → 17 at that reading). The
> partition is the plain balance again, and `pending_protection_additions` in
> the reading record is empty.

## 2026-11-18 — the two `shard 5` legs are required, and the reading is re-taken

**What happened.** The owner added `python-quality (ubuntu-latest, shard 5)`
and `python-quality (windows-latest, shard 5)` to GitHub's required status
checks on 2026-11-18. The protection requires **seventeen** contexts now: the
fifteen of 2026-11-11 and those two legs, `strict` still `true`,
`enforce_admins` still on, every one of the seventeen bound to app `15368`,
and none of the fifteen lost. The reading was taken again afterwards, at
`f11fc332278de65c5db8d4d7bb997d10b50e3c75`, and that is the reading
`docs/ci/required-checks-reading.json` now carries:
`pending_protection_additions` is empty, and the two legs are no longer named
in the `unprotected-jobs` block above.

**Two ways the write goes wrong, and both of them look like success.** The
endpoint that reads the protection is not the endpoint that writes it.

1. `PATCH /repos/{owner}/{repo}/branches/{branch}/protection` — the total
   endpoint — answers **404 Not Found**, while a `GET` on the same path
   answers normally. A write has to go to the sub-resource
   `PATCH /repos/{owner}/{repo}/branches/{branch}/protection/required_status_checks`.
2. That sub-resource wants the **inner** body, `{"strict": true, "contexts":
   [...]}`. The outer wrapper, `{"required_status_checks": {...}}`, is
   answered with **200** and changes nothing at all.

So a write that reports success has to be followed by a **re-read**: the count
of the returned contexts, and the difference between the old set and the new
one, are the only evidence that it landed. The before and after states of that
change were kept in the owner's local workspace under `E:/labcairn-local/`,
outside this repository.

**How to know it has drifted again.** Two mechanisms, and neither substitutes
for the other.

* `docs/ci/required-checks-reading.json` is the reading: the instant it was
  taken, the revision it was taken at, the names it returned, and the names
  that are reported and not required. It is rewritten when somebody re-reads
  the protection with credentials.
* `tests/test_ci_shard_coverage.py` watches the tree against that file: every
  required context is a name a workflow reports, the required list and the
  unprotected list together are exactly the names the tree reports, every leg
  the matrix expands to is either required or named in
  `pending_protection_additions`, and the counts the pointers state are the
  count of the block above. **A leg that is neither required nor pending fails
  the suite** — that is how the 2026-11-15 drift was caught, and it is what
  catches the next one.

**What neither mechanism can do.** CI holds no GitHub credentials, so a
context added to or removed from the protection on GitHub is invisible to the
suite until somebody re-reads it and rewrites the reading. That is why the
reading carries the command that re-reads it, and why this record names the
moment it was last taken.

## 2026-11-11 — the shell's Node witnesses get a job, and two name defects close

**What changed.** Three things, one change-set.

1. **`shell.yml` runs the shell's tests.** One job, `shell-test (${{ matrix.os }})`,
   on `windows-latest` and `ubuntu-latest`, `fail-fast: false`, on `push` to `main`
   and unfiltered `pull_request`. It installs **no** pnpm package and downloads **no**
   Electron binary: the twelve files under `shell/test/` import only `node:*` built-ins
   plus paths into `shell/` or `.github/`, and the two lockfile-facing witnesses read
   `pnpm-lock.yaml` and `NOTICE` as text rather than resolving an installed package.
   What the job does install is the
   Python CLI (`uv sync --frozen`), because `drain-witness.test.mjs` — the one
   integration file — spawns the `labcairn` console script, and
   `shell/scripts/lib/shell-paths.mjs` derives it from the checkout's own `.venv`.
   `LABCAIRN_SHELL_TEST_TMP: ${{ runner.temp }}/shell-test-tmp` is load-bearing: the
   file's scratch default is `E:\labcairn-local\shell-test-tmp`, and a GitHub runner has
   no E: volume. Read 2026-11-21: that default directory was removed from this
   machine by the 2026-11-21 cleanup batch — the default still stands in the file;
   the directory itself is gone.

2. **`release-dependency-licences` is renamed to `release-dependency-licences (${{ matrix.os }})`.**
   The name held the literal text `matrix.os` inside parentheses, not an expression, so
   the job's two platform legs reported **one** check name — the shape the job's own
   comment at `release.yml:398-400` forbids. A required check of that name was satisfied
   by whichever platform reported first.
3. **The job-name witness now reads every workflow, and renders names.** It read
   `python.yml` alone and compared name *templates*, which is why (2) survived every
   earlier check. It enumerates `.github/workflows/*.y*ml` and compares the names GitHub
   renders, one per matrix leg. The rendering lives in `tests/workflow_job_names.py`,
   shared with `tests/test_shell_ci.py`.

**Why the job is needed at all.** `pyproject.toml`'s `norecursedirs` names `shell` —
"Electron tree; its Node witnesses are not pytest files" — so no shard, no gate class and
no witness-ledger entry sees the Node cases. Before this change, deleting
`shell/test/window-security.test.mjs` left every pytest test green.

**The witness.** `tests/test_shell_ci.py`: **17 test functions**, counted
2026-11-11 with `grep -c "^def test_" tests/test_shell_ci.py`. The 14 this entry
carried was the count at `1e183b16437cf17a7638456b8d2350198eced7b5`; the CI
declaration fixes below add three — a name with no matrix, the
`include`/`exclude` refusal, and the tree-side half of that scope. Its cases: every
`shell/test/*.test.mjs` is a file the CI command actually runs; the step carries
`working-directory: shell`, the runner temp env and `uv sync --frozen` — and must
**not** run `pnpm install`; the name carries `matrix.os`; both legs exist with
`fail-fast: false`; the name is unique across every workflow; each recorded file
still declares at least its Node cases, anchored at the revision the floors name
(5/3/5/9/5/6/7/8/14/7/7/4 = 80 across twelve files); and no shell test file exists without a
recorded floor. Several witnesses feed the file's own readers synthetic trees — a
command naming three of twelve files, a glob that does not cross a directory, a matrix
axis the matrix does not declare, and the literal `(matrix.os)` shape — so "the check
exists" is not offered as "the check can fail".

**Mutation checks run, all four reddened and then restored:** reverting the release name
reddened the shard witness; deleting `window-security.test.mjs` from a copy reddened the
floors; a matrix expression naming an undeclared axis is refused rather than compared; and
the coverage reader reports a three-of-twelve command as running three. Deleting a shell file
leaves the coverage check green **by design** — the glob still covers what remains — which
is why the floors and the recorded-floor check exist.

**Not yet runner-measured, intentionally exempt.** The job's duration is unrecorded, as
`lint`'s once was; the first runner run is the measurement. A development-machine run of
the same command shape measured 80/80 on Node v24.16.0. Neither is a recorded cost; the
`0.0` shard-cost placeholders for `test_shell_ci.py` are carried under the balance
witness's slack rule until the first runner run re-measures them. No CI run is owed for
this batch.

**The owner's step, taken 2026-11-11.** `shell-test (windows-latest)` and
`shell-test (ubuntu-latest)` do **not** join branch protection — the owner
decided on 2026-11-11 to keep the measured set as it stands, and the same day
decided that no required review is added. A workflow file cannot make a check
required. `tests/test_no_reference_leakage.py::test_no_workflow_filters_pull_request_at_all` is what
keeps `shell.yml`'s `pull_request` trigger unfiltered if it becomes required.

## 2026-11-03 — the evaluation harness on a schedule

**What changed.** `python.yml` gained a `schedule` trigger and an
`evaluation` job. On the schedule event `lint` and `python-quality` are
skipped, so the run spends one job, not the **seventeen** a pull-request event
spends. **Seventeen, counted from the workflow:** three job templates,
`python-quality`'s matrix expanding to 2 platforms × 8 shards = 16, and `lint`
as the seventeenth; `evaluation` is gated to the schedule and is not among them.
**The workflow names eighteen jobs in total** — the seventeen above plus
`evaluation` — which is what `tests/test_ci_shard_coverage.py`'s
name-uniqueness check sees (`workflow_job_names.rendered_job_names` returns
eighteen for this file), and **seventeen** is what a single pull-request run
spends. What this sentence printed before 2026-11-15 was **eleven** —
`2 platforms × 5 shards = 10` plus `lint` — and it became **thirteen** on
2026-11-15, when the `test_cli.py` split made a six-shard partition balance
and the matrix became `[0, 1, 2, 3, 4, 5]`; it became **seventeen** on
2026-12-07, when the owner's speed decision took the matrix to eight shards
(`[0, 1, 2, 3, 4, 5, 6, 7]`). As history:
the six-shard matrix `46d17b6` (2026-10-24) tried reported **12** shard jobs
with no `lint` job (`lint` was split out on 2026-11-02), and with five
shards and
`lint` the count was **11** at `ffdaf47` (2026-11-03, the commit that wrote
this section) and stayed **11** until the split.
`python.yml`'s `lint` comment and `docs/plans/LC-P1-13-evaluation-ci.md` §5
carry the same sentence and are corrected with it.

**Why not on pull requests.** The harness runs the same test files the
sixteen shard jobs already run. Its cost on an Ubuntu runner over the five
offline classes is 1738.5 s (about 29.0 minutes) — the
runner-measured per-file costs in `.github/ci-shards.json`, anchored at
`478de6fb50742181e94b515147824fb5d0a83c9c`. On a pull request it would add
about twenty-nine minutes to the wall clock and become the new bottleneck.
A schedule produces the report without touching that clock.

**Why exactly five classes.** A Phase 1 blocker is held only when every one
of its witnesses was collected and passed, and the witnesses span all five
offline classes. `--classes unit` passed 1789/1789 and still exited 1,
because five of the six blockers became `NOT_EVALUATED`. That was measured
on 2026-11-03, and it is why the job does not shorten the list. The fifth
protocol class, `real_model_smoke`, is `NOT SELECTED` in the report; the
owner's 2026-10-28 ruling gives it `provider-smoke.yml`.

**Not a required check, and not `continue-on-error`.** The job is not in
branch protection, and a schedule-only job cannot satisfy a pull-request
required check. If the harness exits 1 the job is red and the report is in
the log; hiding that would be the "green row that measured nothing" shape in
reverse.

**The witness.** `tests/test_ci_shard_coverage.py` gains
`test_the_evaluation_job_runs_the_offline_classes_on_a_schedule`. It
computes the class list from `tests.evaluation.manifest.OFFLINE_CLASSES`,
asserts the fifth class is not named, watches the trigger and the two
guards, and checks the artifact path is the runner's temp. Five mutations
were applied and all five were caught (job renamed; `real_model_smoke`
added; schedule removed; lint guard removed; artifact path moved over the
checkout).

**Not measured on a runner.** No run was pushed. GitHub fires a schedule
only from the default branch, so the job first runs after this workflow
reaches `main`; that run is the measurement. The local harness runs are in
`docs/plans/LC-P1-13-evaluation-ci.md` §2.

## 2026-11-02 — lint split out of the shard jobs

**What changed.** The three static checks moved out of the ten `python-quality`
jobs and into one `lint` job. The shard jobs now run `pytest` only.

**Why.** The same three commands ran in every shard job, so one lint error
turned all ten checks red, and the work was paid for ten times. A separate
`lint` job is one check to read, one place to fix, and one run of each
command.

**The witness.** `tests/test_ci_shard_coverage.py` now also asserts that
`lint` exists, is named exactly `lint`, has no matrix, runs all three
commands, that no shard job runs any of them, and that no two jobs share a
check name. It cannot assert that GitHub *requires* `lint` — that is not in
the repository.

**Wall-clock expectation, and what is not verified.** The split does not
shorten the wait. The shard jobs' wall clock is set by the slowest shard, and
`lint` finishes well before them (its work is seconds-to-a-minute against a
shard's minutes). What it removes is ten duplicate lint runs and nine red
checks to read. **The numbers are not measured on a runner yet**: this change
has only been checked locally (YAML parse, the witness, and the three
commands run from this checkout). The first pull request after it lands is
the measurement.

**Branch protection is the owner's step.** `lint` is a check the workflow
reports; it is **not a required status check**. Only the owner can add it in
GitHub's branch-protection settings. Until that is done, a failing `lint` is
visible but does not block a merge. No file in this repository can make it
required.

> **Dated snapshot — true when written, superseded since.** The two sentences
> above are the state as of 2026-11-02, the date of this section, and they are
> left as written. `lint` **is** a required status check now: it is one of the
> fifteen required contexts read from GitHub on 2026-11-11 at
> `1e183b16437cf17a7638456b8d2350198eced7b5` and listed in "The required-check
> set, measured" above, and re-read live on 2026-11-12 at
> `eea69e8755e031baef099818400c857133be8686` (`gh api
> repos/gg320324492-lgtm/labcairn/branches/main/protection --jq
> '.required_status_checks.contexts | length'` → 15 at that reading, `lint`
> among them; the matrix was six shards from 2026-11-15 and is eight since
> 2026-12-07, and the same call's shape now gives 21). When
> the owner added it is not recorded anywhere in this repository.

**C-6, stated plainly.** C-6 says *"Python lint/type/test CI on Ubuntu and
Windows"*. Lint and type checking now run on Ubuntu only. The test suite
still runs on both platforms, and the CLI is still exercised as a real
subprocess on Windows. What is lost is `mypy`'s judgement of Windows-only
branches on a Windows interpreter. If C-6 is to be kept literally, `lint`
needs a two-platform matrix instead of one runner; that is an owner's
decision, and it trades the duplicate-work saving for the second platform.

## The Ubuntu slow file: `tests/test_cli.py`

**Measured 2026-11-02.** The figures below are that measurement; re-measure
them from a runner log before treating them as current.

**What it is.** On Ubuntu, shard 0 is one file: `tests/test_cli.py`. The
partition is not broken — the other four shards are balanced at 264.7s each
against the file's 325.8s (the costs `ci-shards.json` recorded at `7afe176`,
the commit that wrote this section, whose own `measured_at` is `89715e4`),
**a balance factor of 1.2308** inside the 1.6 limit. The file is simply the
floor: no arrangement of the remaining files makes the shard that holds it any
shorter.

**The anchor is the cost table's, not a partition's, and the two readings
differ.** `89715e4` is the revision those *costs* were measured at. The
partition printed above belongs to `7afe176`. A reader who opens the shard file
**at `89715e4` itself** finds a different table and a different partition —
Ubuntu 422.8s against 248.6s, `max / min` **1.7010**, a negative slack — because
that tree had not been re-partitioned yet. Re-measure both from the table named
in the row you are reading, not from the anchor's own tree.

**And `measured_at` names a tree, not a table — so a second anchor is needed.**
`measured_at` says which tree the per-file costs were timed on, and this
repository measured the *same* tree twice. Five revisions of
`.github/ci-shards.json` declare `measured_at = cf081e404be9…`: `c954c86`,
`70f677f`, `8ec147b`, `a203d30` and `1cd8809`. The first four record Ubuntu
`[325.81, 264.73, 264.72, 264.72, 264.73]`; `1cd8809` records
`[325.81, 264.70, 264.69, 264.69, 264.70]`. The tables differ by hundredths of a
second per file, so the ratio differs in the fourth decimal: **1.2308** from the
first group, **1.2309** from `1cd8809`. Both are correct arithmetic on a real
table, and "re-measure it from the costs measured at `89715e4`" reproduces
**either one** — so the instruction cannot be checked, because nothing says which
table it expects.

**So this row carries both anchors, and the rule is stated rather than implied.**
The figure above is `max / min` on the table **as carried by `7afe176`** — which
is the table `c954c86` wrote (their `ci-shards.json` blobs are byte-identical);
`7afe176` itself is not a revision of that file, it only carries it. Its
`measured_at` is `89715e4`. A `measured_at` anchor identifies the tree the timings
came from; the revision you **open the file at** identifies the table. A record
quoting a derived figure needs the second anchor too, or a later reader reproduces
a number and cannot tell whether it matches. Where a record quotes `measured_at`
without naming the file's own revision, treat the last decimal as unanchored.


**What this paragraph printed before 2026-11-12, and why that was wrong.** It
printed **1.176**. That figure is not what this project's balance check
computes. `tests/test_ci_shard_coverage.py` measures the partition against the
1.6 limit through `min(loads) × 1.6 − max(loads)` — the slack a new file may
add — which is the same ratio `.github/make_ci_shards.py` prints as
`max(loads) / min(loads)`, and on the recorded costs above (325.81 against
264.72) that ratio is **1.2308**. The 1.176 is the floor against the **mean**
(325.81 / 276.92 = 1.1765): derivable from the same five costs, but through a
formula nothing in the repository computes or watches. One quantity, two
denominators, and the record named the one no witness reads.

**The same quantity today, re-measured rather than carried.** At the costs
`ci-shards.json` records at
`b9d96638b100ecd37eecd3f3326a29287cf4e7d5`, Ubuntu's shards are 476.0s against
476.0s — `max / min` **1.0000**, floor against mean 1.0000 — and Windows is
960.4s against 960.4s, **1.0000**. `tests/test_cli.py` is the Ubuntu floor there
as well, and the 1.6 limit is unchanged.

**Why it is slow.** It is an end-to-end subprocess file, on purpose: every
test starts a real console-script process and reads its exit code and two
streams (the module docstring says why — an in-process `CliRunner` would not
exercise option parsing, exit codes, or the bytes that reach a terminal). The
file collects 95 tests and calls `run_cli()` at 105 sites; the `workspace`
and `task_id` fixtures each start another process (`init` and `task create`)
per test that uses them. There are no sleeps in the file; `timeout=300` is
an upper bound, not a wait.

**Measured locally, to see the shape, not to predict the runner.** On this
Windows development machine, `python -m pytest tests/test_cli.py
--durations=0` is 95 passed in 655.4s. The duration report splits it:
**setup 352.5s (53.9%) across the 79 tests that use a fixture**, and call
302.0s (46.1%) across 90 tests; the mean setup is 4.46s per test. The most
expensive single test is 16.2s. A bare `labcairn --help` costs 0.58–0.82s
here (five runs), almost all interpreter start and imports, so the fixture's
`init` and `task create` processes cost more than a bare start — they also
create the workspace and write the store. **More than half the file's time
is rebuilding the same workspace and task per test**, which is the shape the
fixture-sharing option below addresses. The absolute number is a dev-machine
number and is not comparable to the runner's; only the split is the finding.

**It is not the wall-clock bottleneck.** The same commit measures
`tests/test_cli.py` at 690.0s on Windows, and each Windows shard costs 844s
against Ubuntu's 325.8s. Windows sets the wait. Splitting or speeding up the
Ubuntu file improves the Ubuntu balance and does not shorten the run.

**Directions, with risks — for the owner to choose.**

1. **Split the file by command group** into several `test_cli_*.py` files.
   Low risk: the tests and what they exercise do not change, and the shard
   list can spread the pieces. It needs `python .github/make_ci_shards.py`
   (with runner-measured costs from the next run, per the project's rule)
   and gives an Ubuntu-only gain; the Windows wall clock stays.
2. **Share one CLI-made workspace and copy it per test** instead of running
   `init` and `task create` for every test. Saves roughly two process
   starts per test, but changes what the fixture proves: today the workspace
   is made by the CLI in that test. It needs a witness that a copied
   workspace is byte-for-byte usable by every test, and a check that no test
   mutates shared state.
3. **Make the CLI's imports cheaper** (lazy-load the heavy subcommands).
   Changes product code, not tests; the file already has a test that
   `labcairn --help` is cheap, so the change would have to keep it cheap.
4. **Run the CLI in-process.** Not an option: it changes the property the
   file exists to test (a real process's exit code and streams). Listed here
   only so it is not proposed again.

**What was not done.** No change was made to `tests/test_cli.py` in this
piece. Every direction above either changes a measured property or needs a
runner measurement first, and the owner decides.

## 2026-11-13 — the shard jobs gain the browser driver and the LGPL upstream archives

**What changed.** `python.yml`'s shard jobs each gained three steps; no job was
added, no workflow was added. The change-set covers two coverage gaps that the
2026-11-13 review closed (`docs/plans/PHASE_3-work-orders.md` §17's two rows).

1. **The real-browser driver is installed, pinned, and downloads no browser.**
   `uv pip install --python <venv python> "playwright==1.65.1"` (the Linux and
   Windows steps differ only in the venv path). The driver stays **out of
   `pyproject.toml`** — the decision recorded in
   [`LC-P3-01-browser-rerun-2026-11-13.md`](../acceptance/LC-P3-01-browser-rerun-2026-11-13.md)
   §1: an environment capability a run installs and records, not a product
   dependency — so `uv sync --frozen` alone leaves the browser file skipping.
   **There is no `playwright install` step anywhere in the workflow**: the file
   drives the pinned system channel `msedge` (`tests/workbench_serve_support.py`'s
   `BROWSER_CHANNEL`), which resolves to the browser the runner image carries, so
   nothing is downloaded. The Windows legs carry Edge and run all ten of
   `tests/test_workbench_real_browser.py`'s cases; the Ubuntu legs carry none, and
   the file skips there **with the driver's own reason** — the launch fails before
   any process is spawned with `Chromium distribution 'msedge' is not found at …`,
   and `tests/test_workbench_real_browser.py`'s fixture turns exactly that
   failure into a named skip (`workbench_serve_support.channel_skip_reason`).
   The skip is not a discharged row: the Windows legs' pass is the coverage.

2. **The LGPL truth arms' directories are fetched, verified and cached.**
   `scripts/lgpl_upstream_archives.py` downloads the archives NOTICE §2.5.1's
   delivery entries name, verifies each sha256 against the hash recorded there
   (the StdUtils tar is taken out of its release zip and verified against the
   tar's own hash), and unpacks the trees `--audit-extracts` re-counts. The
   `actions/cache@v4` step caches them under `runner_temp/lgpl-upstream-archives`
   — the runner's temp, outside the checkout — with a key built from the recorded
   hashes, so an upstream repackaging invalidates the cache by construction.
   The pytest step then runs with `LABCAIRN_LGPL_SOURCE_DIR` and
   `LABCAIRN_LGPL_EXTRACT_DIR` set, so the delivery arm
   (`test_the_delivery_record_is_measured_against_the_upstream_bytes_where_they_are`)
   and the closure-audit arm
   (`test_the_closure_audit_reads_its_expected_values_out_of_the_record`'s
   real-archive arm) run on every shard leg instead of skipping.

3. **The replaceability arm is machine-only, and says so.**
   `LABCAIRN_REPLACEABILITY_DIR` holds the four modified plug-ins and the
   observation files the replaceability arm hashes, and
   `LABCAIRN_REPLACEABILITY_INSTALLERS` holds the installer build products its
   table hashes. Those are third-party binary derivatives built and run on the
   development machine; committing them to this public repository would be a
   licence question as well as a provenance question, so no workflow provides
   either directory. That arm's CI skips are the honest statement that the
   comparison did not run here, and its controls (the synthetic mismatch arms)
   still run everywhere. NOTICE §5.4's step 5a documents the fetch step the
   workflow runs, and `docs/plans/PHASE_3-work-orders.md` §17's row records the
   same split.

**What did not change.** The job names, the matrix, the triggers (still unfiltered
on `pull_request`, per C-1), the shard partition, the evaluation job and every
other step are untouched. The two new steps sit between `uv sync --frozen` and the
shard's echo step; the pytest step's `env:` gained the two directory declarations
the workflow's own variable witness requires
(`tests/test_release_workflow.py::test_no_workflow_step_reads_a_variable_nothing_declared`).

## 2026-12-28 — W4-C4: scheduled-only witnesses and a shared hosted harness

**What changed.** The outsider walk (`tests/test_outsider_claim_count.py`,
`tests/test_outsider_path.py`) and the two real-uvicorn hosted-isolation tests
in `tests/test_hosted_isolation.py` are marked `scheduled`. The pull-request
shard command runs `pytest $files --durations=0 -m "not scheduled"`, so those
witnesses are off the every-PR path; the scheduled `evaluation` job still runs
the full offline classes and therefore still runs them. The hosted-isolation
module now builds one hosted harness for the module instead of one per test;
its 28 tests measured 134.45 s before and 34.27 s after on this development
machine (not a runner measurement).

**What is not yet measured.** The shard costs for the three test files added
by the Wave 2-4 cards (`test_imports.py`, `test_scientific_assertions.py`,
`test_lazy_imports.py`) are local estimates in `.github/ci-shards.json` until
the next runner re-measurement. The scheduled-only filter's runner wall-clock
effect is likewise pending that run; the local hosted-isolation measurement is
recorded here as a development-machine reading, not a runner cost. Because
`tests/test_hosted_isolation.py` changed and its recorded Windows cost
(280.64 s) is above the partition slack (245 s),
`test_the_costs_belong_to_the_tree_they_were_measured_on` is red until the
next runner re-measurement; the local 34.27 s reading is not substituted for
a runner cost.

