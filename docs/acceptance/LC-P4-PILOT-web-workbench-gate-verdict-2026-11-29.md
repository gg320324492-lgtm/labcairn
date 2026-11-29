# LC-P4-PILOT — what the web workbench does with the evidence gate's verdict

**Ticket:** LC-P4-PILOT (the item the record
`docs/acceptance/LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md`
left open: *"The frontend is not measured"*).
**Date:** 2026-11-29.
**Tree:** `07394d26ab818792589cfb9e259de5e60251cea6` (the commit this work
sits on), branch `claude/ecstatic-shirley-ebf1f9`, worktree
`.claude/worktrees/ecstatic-shirley-ebf1f9`. Windows 11 Pro (10.0.26300 x64,
AMD64), Node v24.16.0, pnpm 9.15.9 (the web package's own pins).
**Status:** local evidence only. No push, no pull request, no CI run, no merge.
**This window changed no product behaviour.** It measured the web workbench's
read path, extended the web package's double so that the double can carry the
gate's verdict at all, and added one test file and one record.

> **Amended 2026-11-29 — the workbench now draws the verdict, and the false
> sentence is gone.** Everything below is the **measurement** and it still
> stands: the workbench dropped the gate's verdict. But the screen that
> followed from that measurement said something **false** — the Evidence
> panel claimed the service exposed no evidence records — and *"do not ship a
> screen that says something false"* outranks the design the measurement
> described. So the workbench now **draws** the gate's verdict, and the panel
> says only what is true. The witness that said the verdict was *not* on the
> screen was **inverted**, because it guarded a design and the design moved.
> The section *"The amendment — the verdict on the screen"* below records what
> changed, what it said, what it says now, and the measurement behind it.

## The question this record answers

The gate window measured what the evidence gate does with a record a rule
verified, and closed every item the unreachable-status record had listed as
dead — **with one exception**: *"The frontend is not measured. The web
workbench's own read path was not exercised."*

The gate judges a **set** of records and says so: it passes or it does not,
and it names the records it judged and the records it did not. The command
line draws that statement and the API returns it. This record asks the third
surface the same question — **what does the web workbench do with the
verdict?** — and it answers it by driving the workbench, not by reading it.

## The answer, in one paragraph

**The workbench drops it.** The gate's verdict travels in exactly one
response the workbench can receive — the body of `POST /report`, whose
contract type is `ReportRendered = {receipt, resource_key, evidence_gate,
unjudged_records?}` — and the workbench's handler for that response **binds
nothing from the body**. The body reaches the client and is discarded: the
verdict never becomes React state, no component receives it, and no screen
shows it. What the workbench *does* carry about evidence is the **ledger's**
view of a record — its `status` and the entries of its own verification log —
which reaches the screen in the Proposals panel. And a report the gate
**refused** does reach the screen, as the service's own sentence: the refusal
banner carries the gate's message, which names every objection and the record
each one is about.

**So the three surfaces do three different things with the same statement.**
The CLI draws it. The API returns it. The workbench drops it — and says
nothing about having dropped it.

## What the workbench's read path is, measured

**Eight reads** (`web/src/app/useWorkbench.ts:67-84`): health, session, tasks,
the task's state, the plan, the steps, the sources and the artefacts. The
task's state is `TaskState = {task, runs, stages, artifacts, approvals,
last_event_seq}` — **no evidence field and no gate field**, so nothing the
gate said can be in it.

**One write that carries the verdict.** `POST /report` answers with
`ReportRendered`, and `evidence_gate` is on it (`web/src/api/generated.ts:685`).
The workbench asks for the report (`web/src/app/Workbench.tsx:107-124`):

```ts
void api.post<ReportRendered>(REPORT_RENDER_PATH, reportRenderBody()).then(
  () => {
    setAction(IDLE)
    // The artefact list is the answer, not this page's memory of the
    // receipt the POST returned: the revision the service wrote is a
    // record, and the screen shows records.
    readAgain()
  },
  (error: unknown) => {
    // A refused report writes nothing, so the only thing worth showing is
    // the service's own reason — including the common one, that this task
    // holds no record a report may carry.
    setAction({ ...IDLE, refusal: describeError(error).message })
  },
)
```

**The success handler binds nothing.** The `ReportRendered` type parameter
types the promise and nothing else, and the handler **takes no argument at
all** — so the payload is not read, not stored and not passed on. The verdict
is **dropped**: it is received, and it is discarded before any state exists
to hold it. This is the third of the three answers the brief offers — *reaches
the screen* / *dropped* / *present but never rendered* — and the answer is
**dropped**.

**What the workbench shows instead.** The report is an artefact. The
Artefacts panel draws its receipt and its preview, and the preview is the
report's own face — each claim with the status the report prints beside it.
That is the **report's** statement about a record, not the **gate's**
statement about a set of records, and the two are different statements.

## The three surfaces, side by side

| | the command line | the API | the web workbench |
| --- | --- | --- | --- |
| **an accepted report** | `labcairn task report` prints the receipt line and then the gate's panel: `evidence gate — passed, over N record(s)`, `judged — <ids>`, `unjudged — <ids>`, `findings — N` (`src/labcairn/cli/commands.py:1481`, `src/labcairn/cli/render.py:276-312`) | `POST /report` → `200` with `{receipt, resource_key, evidence_gate, unjudged_records}` (`src/labcairn/api/routes.py:842`, `src/labcairn/application/reports.py:455-459`) | the body is **received and dropped**; the screen shows the artefact, its receipt and its preview (`web/src/app/Workbench.tsx:107-124`) |
| **a refused report** | the refusal path: the reason and the gate's own sentence | `403` with `{reason: 'report_evidence_refused', message}` (`src/labcairn/api/app.py:186-195`, `LAYER_REFUSAL_STATUS = 403`) | the refusal banner shows the service's message — **the gate's sentence**, objection by objection (`web/src/app/Workbench.tsx:117-122`, drawn at `164-168`) |
| **one record's own status and log** | the report prints the status beside the claim | the record carries `status` and `verification_log` (`GET /records`) | the Proposals panel draws `status verified_by_rule` and the log's `c2` / `pass` (`web/src/views/ProposalsView.tsx:116-155`) |

**The asymmetry is the finding.** The gate's statement over a *set* reaches
two of the three surfaces and not the third. On the third it is not drawn
wrongly or drawn stale — it is **not drawn**, and the screen does not say so.

## What the tree now watches

Four witnesses, in `web/src/app/reportVerdict.test.tsx`. Each one was
**measured to fail** when the property it watches is broken; the mutation
table is below.

| The witness | The property it holds |
| --- | --- |
| *puts a rule-verified record on the screen with its status and its logged verdict* | the **ledger's** view of a record reaches the screen: the status `verified_by_rule` and the log's `c2` / `pass` |
| *puts none of the verdict on the screen, though the service answered with one* | the **gate's** view of a set does not reach the screen — and the service really answered with one, so the absence is a fact and not the fake's silence |
| *puts the gate's own sentence on the screen, and claims no report* | a refused report reaches the screen as the service's own reason, and no report is claimed |
| *answers a report render with every field the checked-in contract names* | the double answers in the contract's shape, read out of the **checked-in** `web/src/api/generated.ts` |

**The second witness is a design guard, and it is watched as one.** It fails
if the workbench ever begins to draw the verdict — which is the tree's way of
saying that the design moved and this record must move with it.

**The fourth witness reads the contract rather than a list beside it.** The
field names come out of the checked-in TypeScript, which `tests/test_api.py`
holds against the service's OpenAPI document. A list of the fields would be a
second spelling of the contract and would go quiet when the contract moved,
which is the one thing the check exists to catch.

### The mutations, and what each one reddened

The baseline was green before every mutation (4 passed), each mutation was
reverted byte-for-byte afterwards, and the reds below are the mutation's
doing and not the tree's.

| The mutation | The witness that went red |
| --- | --- |
| the workbench swallows the report render's error (`Workbench.tsx`: the error path stops setting the refusal) | *puts the gate's own sentence on the screen, and claims no report* |
| the workbench renders the verdict (the success handler binds the body and shows it) | *puts none of the verdict on the screen, though the service answered with one* |
| the double's served body drops `evidence_gate` | *puts none of the verdict…* (the service no longer answered with one) **and** *answers a report render with every field the checked-in contract names* |
| the Proposals panel withholds the record's status | *puts a rule-verified record on the screen with its status and its logged verdict* |
| the Proposals panel withholds the record's verification log | the same |
| the double's served body carries a field the contract does not name (the top-level `schema_version` the old double carried) | *answers a report render with every field the checked-in contract names* |
| the checked-in contract gains a required field on `ReportRendered` | the same, with the field's name in the message |

### The double now speaks the contract's shape

`web/src/test/fakeApi.ts` served a report render whose body was **not** the
contract's shape: it carried no `evidence_gate` at all, and it carried a
top-level `schema_version` that `ReportRendered` does not have. The body is
now typed as `ReportRendered`, and typing it **found two further errors the
untyped literal had been hiding**:

* the receipt's `produced_by` was `'report_template'`, and the contract's
  `ArtifactProducerKind` is `'stage' | 'analysis_operator' | 'user' | 'model'`
  — the double was serving a value the contract does not have;
* the receipt's `task_id` came from `Task.task_id`, which the contract makes
  **optional**, and `ArtifactReceipt.task_id` is **required**.

Both are fixed. **The compiler is the second witness on the same property**:
`pnpm typecheck` fails if the double's body stops matching the contract, and
it did fail on the mutation that added a field to the contract.

## What this window found and did not close

**One thing in the tree is now contradicted, and it is not this window's to
close.** The Evidence panel tells the reader, on the screen and in its own
docstring:

> *"The service exposes no evidence records, so this is the stage's standing
> and nothing more."*

**That is false.** The service exposes the task's evidence records at
`GET /records` (`src/labcairn/api/routes.py:636`), the workbench asks for them
(`web/src/api/paths.ts:48`), and the **Proposals panel draws them on the same
screen** — the status, the log, the ids. The Evidence panel is right about
*itself* (it draws the stage's standing, not the records) and wrong about the
service. The claim is stated in the tree, **no witness holds it**, and this
window's own witness is the thing that contradicts it.

This window does not change it: the sentence is on the screen, and what a
panel should say about where the records are shown is a decision about the
workbench rather than a measurement of it. **It is named here so that it is
not lost**, and it is the one follow-up this record leaves.

> **Closed the same day, by the amendment below.** The follow-up was taken up:
> the panel now draws the gate's verdict and the false sentence is gone, with
> a witness that holds it. The line the sentence was on has moved with the
> edit, so this pointer names the claim and not a line — the words are quoted
> above, and the file they were in is `web/src/views/EvidenceView.tsx`.

## The exception, closed

The gate record's exception read:

> **The frontend is not measured.** The web workbench's own read path was not
> exercised; only the tree's own types (`web/src/api/generated.ts`) and the
> fake API were read.

and, in its table of what the measurement had left dead:

> | the web workbench's fake API serving a `verified_by_rule` record |
> **still only a test double** |

**Both are closed.** The workbench's read path is now exercised, by
`web/src/app/reportVerdict.test.tsx`, and the double's `verified_by_rule`
record is now **watched on the screen** rather than only served: the witness
asserts that the record's status and its logged `c2` / `pass` are drawn, and
it reddens when the panel stops drawing them. The double's report render
carries the gate's verdict as well, in the contract's shape, and the verdict's
route to the screen is watched from both ends — the service really answered
with one, and the screen shows none of it.

## What this window changed

| The file | The change |
| --- | --- |
| `web/src/test/fakeApi.ts` | the double answers a report render in the contract's shape, with `evidence_gate` and `unjudged_records`; it can serve a named refusal (`reportRefusal`), it holds the body it last answered with (`lastReportRendered`, `lastReportRefusal`), and its gate's verdict and unjudged ids are settable |
| `web/src/app/reportVerdict.test.tsx` | **new** — the four witnesses above |

**No file under `src/` was touched.** The API's shape was read, not changed.

## The commands, and what they answered

| The command | The answer |
| --- | --- |
| `pnpm install --frozen-lockfile` | exit 0 |
| `pnpm test` | **28 files, 268 tests, 0 failed** |
| `pnpm typecheck` | exit 0 (`tsc -b --force`) |
| `pnpm lint` | exit 0 (`eslint .`) |
| `pnpm format:check` | exit 0 after one `pnpm format` on the new file |
| `pytest tests/test_status_consistency.py` | **2 failed, 623 passed** — see below |
| `ruff check .` | **exit 1, 13 errors** — see below |
| `ruff format --check .` | **exit 1, 4 files** — see below |
| `mypy --strict` | **exit 1, 4 errors in 2 files** — see below |

### The failures that are not this window's

**They are on the tree this window sits on, and they were measured there.**
The base commit `07394d26` was exported with `git archive` to a scratch
directory outside the repository and the four commands were run there
unchanged. `ruff check .` reported **the same 13 errors in the same 13
files**, `ruff format --check .` reported **the same 4 files**, and `mypy`
reported **the same 4 errors in the same 2 files**
(`scripts/check_external_paths.py:743` and `tests/test_claim_relocation.py`
— the first is a Windows-only reading of `TextIO.reconfigure`, and the CI
runs `mypy` on Ubuntu only). The findings are byte-identical to this tree's.
**This window changed no Python file**, so it moved none of them:
`scripts/lgpl_upstream_archives.py`,
`tests/evaluation/competitor_package.py`, `tests/test_application_layer.py`,
`tests/test_child_encodings.py`, `tests/test_chinese_totals_pin.py`,
`tests/test_evaluation_harness.py`, `tests/test_release_workflow.py`,
`tests/test_chinese_run_classes.py`, `tests/test_ci_shard_coverage.py`,
`tests/test_outsider_path.py`, `tests/test_parallel_temp_isolation.py`,
`tests/test_pilot_runbook.py`, `scripts/check_external_paths.py` and
`tests/test_claim_relocation.py` — none of them is a file this window
touched.

**The two `test_status_consistency.py` failures are the two the gate record
already recorded**: *"the two status-consistency failures are about anchored
pointers in other documents — the pointer wording and the line it is cited
for — and those documents belong to other windows."* Every one of them names
a pointer into `src/labcairn/api/routes.py`,
`src/labcairn/cli/commands.py`, `tests/test_api.py` or `pyproject.toml` —
**files this window did not touch** — and **none of the failures names a
file this window changed**. A pointer fails because the cited file's line
moved, and none of the cited files moved.

**So the batch's `lint` job is red on the base commit, before this window's
work, and it will stay red until a window that owns those files fixes them.**
That is the integrating session's to route, and this record names it rather
than leaving it to be discovered at the merge.

**One of them is not a style matter.**
`scripts/lgpl_upstream_archives.py:189` reads:

```python
        [seven_zip, "x", "-y", "-sccUTF-8", f"-o{destination}", str(archive)],        capture_output=True,
```

**Two arguments of one call have been collapsed onto one line.** The code
still parses and still runs — a call's arguments may share a line — so nothing
in the suite goes red over it, and only the line length does. It reads as a
mechanical edit that lost its line break, and it is named here for the same
reason: a defect that no test can see is exactly the kind that reaches the
merge.

## The witness ledger and the shard costs

This window adds **one test file**:
`web/src/app/reportVerdict.test.tsx`.

**It is not registered in `tests/evaluation/manifest.py`, and it does not
need to be.** The manifest's partition is over the Python suite under
`tests/`, and the web package's suite is run by its own workflow
(`.github/workflows/web.yml`, the `web-quality` job), which is one of the
seventeen required contexts. **By the manifest's own vocabulary the file
belongs to `("e2e", "web-task")`** — the `e2e` class (the file drives the
whole workbench against the network boundary) and the `web-task` clause
("local Web task"), the same class and clause the manifest gives the three
existing workbench files.

**The shard costs do not need re-measuring.** This window added no file
under `tests/`, so `tests/test_ci_shard_coverage.py` is not moved by it.

---

# The amendment — the verdict on the screen

**Date:** 2026-11-29 (later the same day).
**Tree:** this window's tree, branch `claude/bold-bouman-5c9e46`, worktree
`.claude/worktrees/bold-bouman-5c9e46`. Windows 11 Pro (10.0.26300 x64,
AMD64), Node v24.16.0, pnpm 9.15.9 (the web package's own pins), Python
3.12.13 (the project's own `.venv`).
**Status:** local evidence only. No push, no pull request, no CI run, no merge.
**This window changed the workbench's behaviour.** It draws the gate's verdict
now, and it stopped claiming what the tree had measured to be false.

## Which way the screen went, and why

**The screen draws the verdict.** The measurement above was correct — the
workbench dropped the gate's verdict — and the brief allows either direction
from that finding. Two things settled it.

**First, the sentence on the screen was false, and the tree has to measure
whether a sentence is true.** The Evidence panel said:

> The status of the task&rsquo;s evidence work. The service exposes no evidence
> records, so this is the stage&rsquo;s standing and nothing more.

**That sentence was false.** `GET /records` serves the ledger's records
(`src/labcairn/api/routes.py:636`), the workbench's own path list names it
(`web/src/api/paths.ts:49`), and **the Proposals panel draws those records on
the same screen** (`web/src/views/ProposalsView.tsx:221`). The panel that
claimed the service exposed no evidence records was standing beside a panel
that showed them. *"Do not ship a screen that says something false"* is the
whole of the task, so the sentence had to go — and a sentence cannot simply be
deleted and replaced with nothing, because the panel has to say something
true.

**Second, "the service exposes the verdict" would not have been a place to
look.** The alternative direction — make the sentence true by pointing the
reader at the verdict — was measured and does not stand: **the verdict is not
re-readable.** `grep -rn "GateResult" src/` names it in
`src/labcairn/application/reports.py` and `src/labcairn/evidence/gate.py` and
nowhere else; no GET route returns a gate; no row in `src/labcairn/db/` holds
one; no event carries one; and the report's own bytes do not print it
(`src/labcairn/reports/` names no gate). **The verdict exists in exactly one
place — the body of `POST /report`** — so a sentence saying "the service
exposes the verdict" would send the reader to look for something that is not
there, and the CLI/workbench asymmetry the measurement called *"the finding"*
would survive. The only honest place for that answer is **beside the write
that produced it**.

**And the workbench's own shape already had it.** The Figure panel holds the
answer to its own write (`drawn: FigureRun | null` in its `ActionState`, drawn
at `web/src/views/FigureView.tsx:364-373`), and the rule that licenses it is
the tree's own: *a value that can change is re-measured rather than carried
forward* — and this value **cannot** be re-measured, so it is carried from the
one answer that carried it, verbatim.

## What the panel said, and what it says now

| | The words |
| --- | --- |
| **the sentence it said** | *"The status of the task&rsquo;s evidence work. The service exposes no evidence records, so this is the stage&rsquo;s standing and nothing more."* |
| **the sentence it says now** | *"The status of the task&rsquo;s evidence work: how far the declared workflow has got through its evidence stage, and what the runtime stages named evidence recorded."* |
| **the docstring it carried** | *"They do not carry the evidence records themselves — the contract has no evidence route — so this view does not draw any."* |
| **the docstring it carries now** | *"they answer about the ledger's records — `GET /records` serves them, and the Proposals panel draws them"* — and the panel draws the **task's** evidence work and the **gate's verdict**, saying which is which. |

**The old sentence is a claim about the whole contract, and it was wrong about
the whole contract.** The contract has an evidence route. What the Evidence
panel does not draw is *the ledger's records* — the Proposals panel draws
those — and the new sentence says what the panel does draw instead of saying
what the service does not have.

## What the panel draws now

**The gate's verdict, over the records it judged and the records it did
not** — the same statement the command line draws (`src/labcairn/cli/render.py:276-312`),
in the same shape: the verdict, `judged`, `unjudged`, `findings`, and each
finding with the record it is about and the gate's own reason.

**Three states, and none of them is invented.** The page knows a verdict only
when the service sent it, so the panel says three things and no more:

| The state | What the panel says |
| --- | --- |
| the render was **accepted** | the verdict, and both of the gate's lists |
| the render was **refused** | *"The last report render was refused, so the service&rsquo;s own sentence is the reason and no verdict was sent."* — a refused report judged nothing |
| **no render yet** | *"No report has been rendered from this page yet, so there is no gate verdict to show."* |

**And the verdict is forgotten when another task is selected.** The verdict
belongs to the task that was rendered, and another task's gate is a different
gate; a verdict left on the screen beside a task it did not judge would be a
false screen of exactly the kind this task exists to remove.

**What the panel still does not draw.** A record's own words. What travels is
the id, so a reader can look the record up in the ledger — the same rule the
command line follows.

## The witnesses, and the mutations that checked them

**The second witness was inverted, and it is the tree's own way of saying the
design moved.** It read *"puts none of the verdict on the screen, though the
service answered with one"* and it guarded the design this record measured.
It now reads *"puts the gate's verdict on the screen, over the records it
judged and the ones it did not"*, and it still says that the service really
answered with a verdict — the double has to be able to lie, or the witness
says nothing.

**Four witnesses were added**, and every one of them was **mutation-checked**:
each was broken on purpose, the break was reverted byte-for-byte, and the
break reddened **exactly the witness that owns the property** and nothing
else.

| The mutation | The witness that went red |
| --- | --- |
| the workbench stops holding the verdict (`Workbench.tsx`: the success path sets `kind: 'none'`) | *puts the gate's verdict on the screen…*, *draws a verdict the service did not pass…*, *forgets the verdict when another task is selected* |
| the panel stops drawing the verdict (`EvidenceView.tsx`: the judged branch draws nothing) | the same three |
| the panel draws only the judged list (the `unjudged` row says `(none)`) | *puts the gate's verdict on the screen…* — and only that one, because the two lists are one statement and this is the witness that owns it |
| the verdict survives a task switch (the selection path does not clear it) | *forgets the verdict when another task is selected* |
| the panel's false sentence returns | *says nothing the tree has measured to be false* |
| the refused state says the wrong thing | *shows no verdict beside the refusal…* |
| the not-yet-rendered state says the wrong thing | *shows no verdict before a report has been rendered* |

**The witnesses that did not move stayed green** through every one of those
breaks: the ledger's view of a record, the gate's own refusal sentence, and
the double's contract shape.

**No test file was added.** `web/src/app/reportVerdict.test.tsx` was extended
in place, so the shard costs do not move and the shard list does not change.
**No file under `tests/` was touched**, so `tests/test_ci_shard_coverage.py`
is not moved by this window, and `tests/evaluation/manifest.py` is not moved
either — the manifest's partition is over the Python suite, and the web
package's suite is run by its own workflow.

## The files this amendment changed

| The file | The change |
| --- | --- |
| `web/src/views/EvidenceView.tsx` | the panel takes the gate's verdict and draws it; the false sentence and the false docstring are gone; the three states are said in as many words |
| `web/src/app/Workbench.tsx` | the report render's answer is held — the gate's verdict and the records it did not judge — and given to the Evidence panel; the page forgets it when another task is selected |
| `web/src/app/reportVerdict.test.tsx` | the second witness inverted; four witnesses added; the file's own header rewritten to say what the design now is |
| `web/src/index.css` | one class, `.record__flag--passed`, for a flag that says a gate passed — muted, because a verdict is a fact and not a celebration |

**No file under `src/` was touched.** The API's shape was not changed, and
the checked-in contract `web/src/api/generated.ts` was not touched either — so
the tree's witness that holds the contract against the service's OpenAPI
document is not moved by this window (`tests/test_api.py`, run and green).

## The commands, and what they answered

| The command | The answer |
| --- | --- |
| `pnpm install --frozen-lockfile` | exit 0 |
| `pnpm test` | **28 files, 273 tests, 0 failed** |
| `pnpm typecheck` | exit 0 (`tsc -b --force`) |
| `pnpm lint` | exit 0 (`eslint .`) |
| `pnpm format:check` | exit 0 after one `prettier --write` on the two changed files |
| `ruff check .` | **exit 0, "All checks passed!"** |
| `ruff format --check .` | **exit 0, "600 files already formatted"** |
| `mypy --strict` | **exit 1, 2 errors in 2 files** — see below |
| `pytest tests/test_api.py` | **103 passed, 1 skipped** — the checked-in contract witness is green |

**The two `mypy` errors are on this tree's base commit, and they are not this
window's.** They were measured at the base by stashing this window's changes
and running the command again: the same two errors in the same two files
(`scripts/check_external_paths.py:743` and `tests/test_claim_relocation.py:211`),
byte-identical. **This window changed no Python file**, so it moved none of
them — and the record above already noted that the first is a Windows-only
reading of `TextIO.reconfigure`, and the CI runs `mypy` on Ubuntu only.

**The `ruff` readings differ from the earlier record's, and the difference is
the tree's, not this window's.** The earlier measurement found `ruff check .`
red with 13 errors and `ruff format --check .` red with 4 files; **on this
tree both are clean**, measured with the same command and the same
interpreter. **The measurement wins over the record**: those findings were
fixed on this tree after that record was written, and the record's own rule —
*"a record is not evidence"* — says the older reading is stale here. Nothing
in this window's diff touches a Python file, so it moved neither reading.

## What this window does not decide

- **The verdict is still not re-readable.** It is in the body of `POST /report`
  and nowhere else, so a reload shows the task and the artefacts but not the
  verdict: the panel says *"No report has been rendered from this page yet"*.
  **That is honest, and it is a limit**, and closing it would mean a route
  that serves the gate's last verdict — a change under `src/`, which this
  window did not make and the API's shape is not what was being changed.
- **The forgery the writer window found is untouched**, and so is everything
  else the gate record left open.
- **The report's own bytes still print no verdict.** The panel draws the
  verdict beside the report, not inside it, and the report's text is the
  report's own voice.
