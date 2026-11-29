# LC-P4-PILOT — what the evidence gate does with a record a rule verified

**Ticket:** LC-P4-PILOT (the item the record
`docs/acceptance/LC-P4-PILOT-verified-by-rule-unreachable-2026-11-28.md`
left open: *"nothing has measured what the gate actually does with it"*).
**Date:** 2026-11-29.
**Tree:** `f41757287874e9c610418bcfebbc647b3945c828` (the commit this work
sits on), branch `claude/hopeful-vaughan-46c69f`, worktree
`.claude/worktrees/hopeful-vaughan-46c69f`. Windows 11 Pro (10.0.26300 x64,
AMD64), Python 3.12.13 (the project's own `.venv`).
**Status:** local evidence only. No push, no pull request, no CI run, no merge.
**This window changed nothing under `src/`.** It measured and recorded, and it
added one test file and one record.
**Material:** **none of the pilot's was read.** Every shape below is built in
a scratch workspace under the registered temp area (`E:/labcairn-local/tmp/`),
from a synthetic CSV of the tests' own whose cells read `1` and `2`. No
document text, digest of a document, or key of the pilot appears in this
record. No model request was made.

> **Amended 2026-11-29 — the frontend exception is closed.** Two rows of this
> record were answered afterwards by
> `docs/acceptance/LC-P4-PILOT-web-workbench-gate-verdict-2026-11-29.md`: the
> row that left the web workbench's read path unmeasured, and the bullet under
> *"What this record does not decide"* that left the frontend unmeasured. Both
> now say what was measured — **the workbench drops the gate's verdict** — and
> both name the record that measured it. **Nothing else in this record
> changed**, and no measurement in it moved.
>
> **Amended 2026-11-29 (second) — the workbench no longer drops it.** The
> measurement above was correct and the screen that followed from it was
> **false**: the Evidence panel said, in as many words, *"The service exposes
> no evidence records, so this is the stage's standing and nothing more"*, and
> `GET /records` serves them and the Proposals panel draws them on the same
> screen. So the workbench now **draws the gate's verdict** — the verdict, the
> records the gate judged and the records it did not — and the false sentence
> is gone. The witness that said the verdict was *not* on the screen was
> inverted, because it guarded a design and the design moved. **No
> measurement in this record moved**: what changed is the workbench's
> behaviour, and the record that measures it is the workbench window's own.

## The question this record answers

The gap record measured that `labcairn.evidence.store.advance` — the store's
only writer of `verified_by_rule` — had no caller in `src/`, so no surface
could put a record in that state. It then listed what that made dead:

> Half the evidence machinery describes a state the product cannot reach.

Three items, and this record measures each of them **now that the verify door
is wired**:

1. the **second half of `CITABLE_STATUSES`** (`evidence/states.py:87`);
2. the **gate's C2 and C3 re-verification** (`gate._reverify`);
3. the **middle member of `FINDING_STATUSES`** (`reports/model.py:155`).

The brief also asks what the gate does: **re-verify** or **take the logged
verdict as it stands**; what happens when the two disagree; and what the gate
reports then.

## The answer, in one paragraph

**The gate re-verifies.** It does not take the logged verdict as it stands.
A `verified_by_rule` record's log holds the verdict that earned it, and
`gate._reverify` **re-runs the check the log records** and compares the
outcome to the one in the log. When the re-run disagrees, the disagreement is
itself a finding — kind `drift`, `evidence_id` the record's — and the gate
refuses. **The gate re-runs C1, C2 and C3 alike**, which is the item the gap
record called dead code. The reason it could not be measured before is the
reason it can be measured now: a product-written log used to hold at most a C4
entry, and C4's only verdict is `not_checked`, so there was nothing to re-run.
The verify door puts a **C1, C2 or C3 pass** into a log the gate will read.

## What the gate does, case by case

Every case below was **measured**, not read off the source. The rig is a
migrated store, a real source, a real page, a real cell and real anchors; the
records are moved through the store's own `advance`, which is the writer the
verify door calls. The witness file is `tests/test_evidence_rule_verified_gate.py`.

### A rule-verified record passes the gate

| The record's log | The gate's verdict |
| --- | --- |
| `c1 → pass` | `passed=True`, `findings=()`, `considered=('ev-1',)`, `citable=('ev-1',)` |
| `c2 → pass` | the same |
| `c3 → pass` | the same |

The second half of `CITABLE_STATUSES` is **live**: a rule-verified record is
judged, and it is citable.

### The re-run disagrees with the log — the drift case

This is the property, and it is the tree's own: `gate.py` says it twice and
means it both times — *"The gate re-runs the checks; it does not read their
verdicts"*, and *"A re-run that disagrees with the log is itself a finding,
reported as such"*.

| What moved | The log says | The re-run concludes | The finding |
| --- | --- | --- | --- |
| the quoted text | `c2 → pass` | `c2 → fail` | one `drift`: *"the record's log says c2 concluded 'pass', but re-running it now concludes 'fail'. The verification recorded against this record no longer holds, and the source it was taken from has most likely changed"* |
| the cell's number | `c3 → pass` | `c3 → fail` | one `drift`, naming `c3` |
| the source's hash | `c1 → pass` | `c1 → fail` | one `drift`, naming `c1` |
| the anchor | `c1 → pass` | `c1 → fail` | one `drift`, naming `c1` |

**What the gate reports when the two disagree.** One finding, kind `drift`,
attached to the record, whose reason names **the check**, **the verdict the log
records** and **the verdict the re-run reaches**, and then says the fact
plainly: the verification recorded against this record no longer holds. The
gate refuses the whole set — `passed=False` — and `citable` is **empty**, which
is the "cites nothing" half of ADR-0004 A1: a report that may not go out may
not cite anything either.

**One fact, one finding.** The record's log holds a C1 verdict that disagrees
with today's, so the *other* rule — the one that asks every citable record
about its source — stays quiet about it, and the set carries a single
`drift`. That is `gate.py`'s own wording: *"one fact is one finding"*.

### The record's log holds no C1 verdict

A record verified by **C2 or C3** holds no C1 entry, so the re-run has nothing
to compare C1 against, and a gate that only re-ran what the log held would be
blind to a source that moved outright. The gate closes that: **every** citable
record is asked about its source, and for a record whose log records no C1
verdict the finding says so — *"the record is stated as established and its log
records no C1 verdict, so the gate asked the source itself: C1 concludes
'fail'"* — and names the anchor whose source moved.

This is the same rule that was already live for an `user_attested` record.
**What is new is that it is now live for a rule-verified one too.**

### The subset door

The report gathers the claims it states as established and hands the gate
exactly those ids. A rule-verified record is one of them, so the gate sees it,
and a record the report does not carry is refused on its **status** — which is
the report's own text stating it, not a finding about it.

## The report layer: is the state reachable in a real report?

**Yes — measured end to end, through the CLI.** A workspace the CLI made, a
claim the CLI recorded, a rule the CLI ran (`task claim-verify --check c1`),
and a report the CLI rendered. The report:

- **passed the gate**, over the rule-verified record: the JSON payload's
  `evidence_gate.passed` is `true` and `considered` holds the record's id;
- **states the record as a finding**: the document's single claim carries
  `status: "verified_by_rule"`;
- **prints the status on the page**: the rendered Markdown carries
  `verified\_by\_rule` beside the finding (the Markdown writer escapes the
  underscore — `_` is in its escape table — so the underscore appears
  backslashed; that is the writer's own rule and is not what is being measured
  here);
- and the record is **not** in `unjudged_records`: the gate judged it, rather
  than the report printing its status and leaving it unjudged.

So the middle member of `FINDING_STATUSES` is **not only reachable in a test
that builds the record by hand**. The report states it, and the product
produced the report.

## What is live, and what is still only described

The gap record's three items, resolved:

| The machinery | Live? | What it does now |
| --- | --- | --- |
| the second half of `CITABLE_STATUSES` | **live** | a rule-verified record is judged by the gate and is citable |
| the gate's C2 and C3 re-verification | **live** | a record verified by C2 or C3 is re-verified by that same check; a moved quotation or a moved number is a `drift` finding |
| the middle member of `FINDING_STATUSES` | **live** | a report states a rule-verified record as a finding, with its status, and the product produced that report |
| the store's `advance` preconditions for `VERIFIED_BY_RULE` | **live** | the passing-entry rule and the catalog rule are re-judged at transition time, and the verify door is the caller |
| `UPGRADING_CHECKS` | **live** | consulted by `advance` and by the model's status validator, both on a path the product now takes |
| the schema's `status` CHECK | **live** | the constraint's `verified_by_rule` member is now written by the product, so the constraint is doing work |
| the web workbench's fake API serving a `verified_by_rule` record | **closed** — see below | the frontend's `web/src/test/fakeApi.ts` serves the state; the workbench's own read path is the frontend's, and the record `docs/acceptance/LC-P4-PILOT-web-workbench-gate-verdict-2026-11-29.md` measured it: the record's status and its logged verdict reach the screen, and the gate's verdict over a *set* now reaches the screen too — the workbench **draws** it, the verdict and both of the gate's lists |
| the **forgery** the writer window found | **still open, and unchanged** | see below |

**One thing this record did not close, and says so plainly.** The record's
"writer outside the product" section found that a writer landing a located row
**and** a forged passing log entry whose `checker_id` is in the registered rule
catalog produces a record the model reads, the store never saw, and the
**report's evidence gate accepts with no finding at all** — because re-running
C1 confirms the forgery. Nothing here changes that, and nothing here makes it
worse: the gate's re-verification is only as strong as the checks it re-runs.
What this record adds is the other half of the finding — **a forged C1 pass
whose anchor resolves is not caught, but a forged C2 or C3 pass is**, because
re-running C2 or C3 compares the quotation or the number against the source
and finds them wanting. That asymmetry was not stated in the writer record and
is worth stating here.

## What deserves a witness, and what does not

**What deserves one.** The gate's re-verification of a rule-verified record
is a property the tree should hold: a gate that *reads* a logged verdict
instead of re-running the check is a different and weaker gate, because it
cannot see a source that moved since the verdict was written. The witnesses
are in `tests/test_evidence_rule_verified_gate.py`, and each was
**mutation-checked** — each goes red the moment the property it watches is
broken, and red **for that property** and not for lint or an import error.

| # | The mutation | The witness that must go red |
| --- | --- | --- |
| M1 | the gate reads the log instead of re-running the checks | `test_a_rule_verified_record_is_re_verified_and_the_re_run_is_compared` |
| M2 | the gate stops asking a citable record about its source | `test_a_rule_verified_record_whose_log_holds_no_c1_is_asked_about_its_source` |
| M3 | `verified_by_rule` leaves `CITABLE_STATUSES` | `test_a_rule_verified_record_is_citable_and_the_gate_judges_it` |
| M4 | `verified_by_rule` leaves `FINDING_STATUSES` | `test_a_report_states_a_rule_verified_record_as_a_finding` |
| M5 | the gate accepts any status | `test_the_subset_door_judges_a_rule_verified_record` |
| M6 | C3 is never re-run | `test_a_rule_verified_record_whose_number_moved_is_re_verified_by_c3` |

**What does not.** The statement that *"a rule-verified record is reported as a
finding"* is, in its own right, a statement about the report layer's
vocabulary — and :mod:`labcairn.reports.model` already enforces it by refusing
a claim that rests on a record outside `FINDING_STATUSES`
(`ReportClaim._the_record_may_be_stated_as_a_finding`). That refusal is a
mechanism, and mechanisms need witnesses of their own; this window did not add
one, and did not need to. The **reachability** half is a claim about the
product and not about a set, so it is witnessed here end to end through the
CLI.

## What was measured here

Every run below was launched with `PYTHONPATH` pointing at **this worktree's**
`src`, because the `.venv`'s editable install names the **main checkout** — a
bare `pytest` would import and migrate the main checkout's tree, and a
mutation applied here would come back green. The module path the tests load
was printed and checked:

```
gate   : E:\LabCairn\.claude\worktrees\hopeful-vaughan-46c69f\src\labcairn\evidence\gate.py
states : E:\LabCairn\.claude\worktrees\hopeful-vaughan-46c69f\src\labcairn\evidence\states.py
model  : E:\LabCairn\.claude\worktrees\hopeful-vaughan-46c69f\src\labcairn\reports\model.py
```

`TEMP`/`TMP` pointed at `E:\labcairn-local\tmp` (on the E drive and **outside**
`E:\LabCairn`), and every run had its **own** `--basetemp`, because two pytest
runs must not share one.

| Command | Result |
| --- | --- |
| `pytest tests/test_evidence_rule_verified_gate.py` | **7 passed**, 11.62s |
| `pytest tests/test_evidence_gate.py` | 22 passed, 1.15s |
| `pytest tests/test_evidence_verify_door.py` | 9 passed, 22.89s |
| `pytest tests/test_report_evidence_gate.py` | 6 passed, 63.79s |
| `pytest tests/test_surface_status_reach.py` | 4 passed, 1.31s |
| `pytest tests/test_evidence_outside_writer.py` | 8 passed, 0.83s |
| `pytest tests/test_cite_c1.py tests/test_cite_c2.py tests/test_cite_c3.py` | 73 passed, 9.65s |
| `ruff check tests/test_evidence_rule_verified_gate.py` | clean |
| `ruff format --check tests/test_evidence_rule_verified_gate.py` | clean |
| `mypy --strict src tests` | **clean**, 521 source files |

**The tree-wide `ruff check .` and `mypy --strict` are red, and the redness is
not this window's.** Measured by setting this window's two files aside and
running the same commands on the tree at `f4175728` exactly as it stands:

| Command | At `f4175728` without this window's files | With them |
| --- | --- | --- |
| `ruff check .` | **exit 1**, 13 errors | exit 1, the same 13 errors |
| `mypy --strict` (the project configuration, 600 files) | **exit 1**, 1 error | exit 1, the same 1 error |

The 13 ruff findings are in `scripts/lgpl_upstream_archives.py`,
`tests/evaluation/competitor_package.py` and ten test files; the one mypy
error is `scripts/check_external_paths.py:743` (*`Item "TextIO" of "TextIO |
Any" has no attribute "reconfigure"`*), which the commit `f4175728` — a
sibling window's — introduced. **Neither file is one this window owns**, and
the tree-wide commands are reported here with their real exit statuses rather
than with a clean bill that would be false.

**What this window's own files do** is clean, and the per-file commands above
are the ones that say so. `mypy --strict src tests` — the whole package and
the whole test tree, which is where this window's file lives — is clean in 521
source files.

**Three other reds in the tree's own witnesses, and they are not this
window's either.** Measured by setting this window's three files aside and
running the same commands on the tree at `f4175728` exactly as it stands:

| Command | At `f4175728` without this window's files | With them |
| --- | --- | --- |
| `pytest tests/test_status_consistency.py tests/test_scaffolding.py tests/test_no_reference_leakage.py` | **3 failed**, 734 passed | the **same 3 failed**, 736 passed |

The three are
`test_status_consistency.py::test_every_declared_anchor_carries_the_line_and_the_words_it_cites`,
`test_status_consistency.py::test_the_anchor_check_fails_when_a_pointer_or_its_words_are_wrong`
and `test_no_reference_leakage.py::test_wheel_installs_clean_and_imports`.
**None of the three is about this window's files**, and this window did not
change a product file, a witness file, or a document that any of the three
reads. The two status-consistency failures are about *anchored pointers in
other documents* — the pointer wording and the line it is cited for — and
those documents belong to other windows.

**The mutation check.** Six mutations, six reds, and the source restored
**byte-for-byte** after each (`git diff` empty afterwards). The script wrote
**bytes**, not text: a text-mode write rewrote the line endings and the
"restore" would not have been byte-for-byte, which is the kind of false
green this repository has been bitten by before.

**The baseline was green before every mutation** (`7 passed`), so each red
below is the mutation's doing and not the tree's.

## The witness ledger and the shard costs

This window adds **one test file**:
`tests/test_evidence_rule_verified_gate.py`. The integrating session
registers it in `tests/evaluation/manifest.py` and in
`.github/ci-shards.json`.

The file's class and clause, by this window's reading of the manifest's
vocabulary: **`("negative", "insufficient-evidence")`** — the file is in the
`negative` class (every test in it asserts that the gate *refuses*, which is
what the `negative` class means: *"a case that must be refused, or must find
nothing"*), and its clause is `insufficient-evidence`, the protocol's phrase
for a claim the evidence does not carry. The alternative reading —
`("negative", "outdated-checkpoint")` — was considered and rejected: that
clause is about a *checkpoint* that has gone out of date, and these tests are
about a *verification* that no longer holds.

**The shard costs will need re-measuring.** This window added a file under
`tests/`, so the shard-cost witness (`tests/test_ci_shard_coverage.py`) will
fail until `python .github/remeasure_shards.py <run-id>` has been run against
a runner's log. That is the integrating session's step, and it is the
project's own rule: a value that can change is re-measured, not carried
forward.

## What this record does not decide

- **The forgery the writer window found is untouched.** A writer outside the
  product that lands a located row and a forged passing log entry still
  produces a record the gate accepts with no finding, for a forged **C1** pass
  whose anchor resolves. The gate's re-verification cannot catch what the
  check itself would confirm. This record measures the gate; it does not
  close that door.
- **The frontend is measured now, and it draws the gate's verdict.** The
  web workbench's own read path was not exercised by this window; the record
  `docs/acceptance/LC-P4-PILOT-web-workbench-gate-verdict-2026-11-29.md`
  exercised it afterwards, and it **changed** afterwards too. The workbench
  used to drop the gate's verdict: the body of `POST /report` carried it and
  the workbench's handler bound nothing from the body, so it reached no
  screen. **The workbench now draws it** — the verdict, the records the gate
  judged, and the records it did not — and the panel's false sentence about
  the service exposing no evidence records is gone. What the workbench also
  carries is the ledger's own view of a record — its status and its
  verification log — and a refused report, whose service's own sentence
  reaches the refusal banner; a refused render carries **no verdict**, because
  a refused report judged nothing.
- **The gate's behaviour under a *second* disagreement is not measured.** A
  record whose log holds two checks and whose two re-runs both disagree
  produces two `drift` findings, one per check — the code says so and this
  window did not drive it.
- **Nothing under `src/` changed**, so no product behaviour differs before and
  after this commit. The only additions are one test file and two documents.
