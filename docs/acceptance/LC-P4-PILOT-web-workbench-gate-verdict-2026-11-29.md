# LC-P4-PILOT — what the web workbench does with the evidence gate's verdict

**Ticket:** LC-P4-PILOT (the item the record
`docs/acceptance/LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md`
left open: *"The frontend is not measured"*).
**Date:** 2026-11-29.
**Tree:** `5197a7376ad7705c9322411efc79db374aec6001` (the commit this work
sits on), branch `claude/ecstatic-shirley-ebf1f9`, worktree
`.claude/worktrees/ecstatic-shirley-ebf1f9`. Windows 11 Pro (10.0.26300 x64,
AMD64), Node v24.16.0, pnpm 9.15.9 (the web package's own pins).
**Status:** local evidence only. No push, no pull request, no CI run, no merge.
**This window changed no product behaviour.** It measured the web workbench's
read path, extended the web package's double so that the double can carry the
gate's verdict at all, and added one test file and one record.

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
> — `web/src/views/EvidenceView.tsx:45`, and the same claim at `:6-7`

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
The base commit `5197a737` was exported with `git archive` to a scratch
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
