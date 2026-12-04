# The Evidence panel's false sentence: re-verified — closed by 393421af, no change

**Date:** 2026-12-05.
**Scope:** the finding `docs/acceptance/batch-27-review-2026-11-29.md` reported, not
fixed: *"The workbench's Evidence panel says something false — the next batch's
card takes it."* That card is this one. It asks whether the defect still exists
on the current tree, and answers by measuring the screen, not by reading the
record that measured it before.
**Type:** dated acceptance record for a re-verification. Every number below is a
local measurement labelled as such, anchored to the commit it was measured at.

## Final status sentence

**The finding was already closed, and the closure is real: the Evidence panel
draws the gate's verdict out of the body of the report render the service
answered, and no longer claims the service exposes no evidence records. The
commit that closed it is `393421af` (2026-11-29, *"Draw the gate's verdict on the
workbench's screen, and stop it claiming what is false"*), and it sits on this
tree. No product code was changed in this re-verification, and the witness that
guards the property is mutation-checked here for the first time in this tree:
with the panel's verdict branch neutered, three of its nine tests go red.**

## What was checked before measuring

`git log -1 -- web/src/views/EvidenceView.tsx` names `393421af` as the last
commit touching the panel, and `git merge-base --is-ancestor 393421af HEAD`
answers yes — the closure is on this tree and nothing has touched the panel
since. The three files the closure moved (the panel, the page that holds the
verdict, the witness) are byte-identical to that commit. So nothing below is
re-derived from a stale reading of an older screen.

## What the screen does now (measured)

The panel's verdict comes from the one place that carries it: the body of
`POST /report`'s answer, held by the page that asked (`web/src/app/Workbench.tsx`
lines 124–141). Three states, and none is invented:

- a render the service accepted draws the verdict, the records it judged, and
  the records the render named and the gate did not;
- a render the service refused draws the service's own refusal sentence and
  **no** verdict beside it;
- no render yet draws "there is no gate verdict to show".

The false sentence — *"The service exposes no evidence records, so this is the
stage's standing and nothing more"* — is gone from the panel and from the whole
page: `grep -r "exposes no evidence records" web/src` now matches only the
witness's two assertions that it is **absent**.

## The witness, and its mutation check (LOCAL Windows 11)

`web/src/app/reportVerdict.test.tsx` (9 tests) is the witness. It drives the
workbench through the project's own fake (`web/src/test/fakeApi.ts`) — no real
model request, no real service. Its central test asserts the answer carries a
verdict *before* it asserts the screen shows one:

```
expect(fake.lastReportRendered?.evidence_gate.passed).toBe(true)
expect(fake.lastReportRendered?.evidence_gate.considered).toEqual([JUDGED_ID])
expect(fake.lastReportRendered?.unjudged_records).toEqual([UNJUDGED_ID])
```

and then that the Evidence panel draws all three of them. A screen showing a
default where the service said otherwise cannot pass that pairing.

**Mutation:** the panel's `verdict.kind === 'judged'` branch was replaced with
`false` — the panel drops the service's verdict and falls through to the
"no verdict to show" default. Result: **3 failed | 6 passed (9)**, the failures
being exactly the tests that look for the verdict and the judged record on the
screen (`src/app/reportVerdict.test.tsx:250` and its two neighbours). The
mutation was reverted with `git checkout` and the tree is clean.

## Numbers (LOCAL)

- witness alone, unmutated: **9 passed (9)**, 5.59 s.
- witness under the mutation: **3 failed | 6 passed (9)**, 4.47 s.
- full web suite on this tree: **33 files, 309 tests, all green**, 9.16 s
  (`pnpm test` from `web/`, vitest 5.0.4, Node v24.16.0).

## Tool results on this tree

Measured on this tree at `9be8cf97c8dbe98d393f9a031dc9470eb3beec51`, after the
only change this re-verification made (the record file itself):

- `ruff check .` — **All checks passed!**
- `ruff format --check .` — **639 files already formatted**
- `mypy --strict` — **Success: no issues found in 642 source files**

No Python product code was touched, so no shard cost was re-measured: nothing
under `src/` or `tests/` changed, which is the condition
`tests/test_ci_shard_coverage.py` watches for.

## What was not done

No backend verdict computation was touched, no assertion was loosened, and no
pull request, push or CI run was started. The finding's row in the batch-27
table can now read *closed* with this record as its evidence.
