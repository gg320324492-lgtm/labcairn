# LC-P4-PILOT — the record's kind prescribes the suite a rule's pass must complete

**Ticket:** LC-P4-PILOT, follow-up to
`docs/acceptance/LC-P4-PILOT-verified-by-rule-unreachable-2026-11-28.md` (the
reachability gap) and to the proposal
`LC-P4-PILOT-verify-door-which-claims-deserve-a-rule-pass-2026-12-05.md`
(landed on `main` at `dd8398d8`, merged from the worktree branch
`claude/distracted-chatelet-c99f4d` and that branch then deleted).
That record left one question to the owner: *which checks must pass before a
record may become `verified_by_rule`*. **This record is the owner's answer,
the code that holds it, and the measurement that changed one of the
proposal's premises.**
**Date:** 2026-12-06.
**Tree:** `main` at `39f40369c0a6c7a8d2cd6ef0b849b1fcb7987335`, the tip the
window started from. The work described here is uncommitted; the measurements
below are local (Windows 11 Pro, Python 3.12.13, the project's own `.venv`).
**Status:** local evidence only. No push, no pull request, no CI run.
**The measuring window changed product code** — this is an implementation
record, not a read-only one.

## 1. The decision

The owner chose, in a dialog on 2026-12-06:

- **B — the kind decides the suite.** A record's `EvidenceKind` names the set
  of checks it is held to, and **every check in that suite must have a latest
  `pass`** before its status may move to `verified_by_rule`. One pass is no
  longer enough.
- **D — the kind gates the check.** A surface that names a check outside the
  record's kind suite is refused with `arguments_invalid` *before* the check
  runs, naming the checks the kind is held to. A check whose question the
  record cannot pose would only answer `indeterminate`, and that verdict in
  the log would look like a check that had asked something.
- **The `result` suite** was left to this window's judgement, with the
  instruction: *"look at what our structure is like, then choose the optimal
  route; if a missing link in our code or design makes the choice difficult,
  develop the missing piece."*

The mapping implemented is
`src/labcairn/evidence/states.py` — `KIND_CHECK_SUITES`:

    claim    -> {C1, C2}
    numeric  -> {C1, C3}
    result   -> {C1, C2}

## 2. The premise the proposal got wrong

The proposal priced "Option C" (pair each kind with the checks that can
answer it) on the claim that **C2 cannot pass on a numeric record**. That
premise was measured and is **false**.

C2 compares `record.extracted_span` against the source text at the record's
anchors. It does **not** read `record.text`. Every located record carries an
`extracted_span` — the schema requires it — so C2 can pass for a `numeric`
record exactly as it does for a `claim`. The pairing that is structurally
impossible is the opposite one: **C3 on a `claim` or `result`** returns
`indeterminate` before it reads anything, because
`src/labcairn/evidence/checks/c3.py:100` refuses every record whose kind is not
`numeric`.

**The measurement wins over the record.** The suite map above is therefore
not "the checks that can answer" (C2 can answer for all three kinds); it is
**the checks each kind is held to**, which is a decision, not a capability.
That distinction is the whole reason the mapping lives in `states.py` with a
docstring saying so, rather than being derived from the check implementations.

## 3. Why `result` is C1+C2, and the gap that choice names

`result` exists in the vocabulary, the record model and the report surfaces,
but **no path in the product writes a `result` evidence record today**.
`src/labcairn/application/evidence.py:168` fixes
`_CLAIMABLE = {CLAIM, NUMERIC}`, and the analysis path records a manifest
(LC-P1-10) rather than a result evidence record. The only shape a `result`
record can have is a located span with quoted text, so the only suite the
existing shape can satisfy is **C1+C2**.

The computed-result derivation check — the one that would compare a result
record against the manifest that produced it — **does not exist**. That is a
named gap, not a fabricated member of the suite:

- it would need a result-writing path first (nothing writes one);
- its question is "does this result follow from the manifest?", which is a
  different question from any of C1–C4;
- pairing `result` with a check that cannot be run would make every result
  record permanently unverifiable, which is the same defect as a check that
  answers `indeterminate` without asking.

The gap is recorded here so the next window that gives `result` a writer
knows the suite is provisional until a derivation check exists.

## 4. What changed

**The table, one place.** `KIND_CHECK_SUITES` in
`src/labcairn/evidence/states.py` is the single source. It sits beside
`UPGRADING_CHECKS` (`{C1, C2, C3}`) and the module docstring now describes
both: `UPGRADING_CHECKS` says which checks *may* move a record; the suite
table says which ones a record of a given kind is *held to*.

**The store's precondition.** `src/labcairn/evidence/store.py`
(`_require_precondition`, `VERIFIED_BY_RULE` branch) now collects the latest
upgrading verdicts, subtracts the passes from the kind's suite, and refuses
while anything is missing, naming the kind, the suite and the missing checks.
The registered-rule check stays: every passing entry must name a checker in
the catalog. A record whose suite is complete but whose passes come from an
unregistered id is still refused.

**The model's validator.** `src/labcairn/evidence/record.py`
(`_an_upgrade_requires_the_entry_that_earned_it`) applies the same rule when
an `EvidenceRecord` is constructed or read back in `verified_by_rule`, so a
row written outside the store is refused on the read.

**The application's kind guard.** `src/labcairn/application/evidence.py`
(`verify_claim`) refuses a check outside the record's suite with
`arguments_invalid`, naming the suite. The comparison is against
`KIND_CHECK_SUITES`, so the surfaces inherit the rule instead of restating
it.

**The order of `advance` is unchanged, and it matters.** The named checks run
and their verdicts are appended **before** the move is judged. A first call
that completes only part of a numeric suite (C1, say) therefore commits its
`pass` and is refused the move for the check still missing; the second call
(C3) completes the suite and moves the record. The surfaces are one check per
call (`--check` / `body.check`), so a numeric record is verified in two calls.
That is observable behaviour and the witnesses assert it.

## 5. What the suite rule does not close

The outside-writer measurement
(`tests/test_evidence_outside_writer.py`) stands, with one more INSERT. A
writer that never imports the model can land a `verified_by_rule` row plus a
log entry per suite check; the model reads it back, re-running confirms every
entry it forged, and the gate passes it with no findings. **The kind suite
raises the price of a forgery by one log row; it does not make the log
tamper-evident.** The test now says this explicitly, and it asserts that a
forgery whose quoted span is *not* on the page is still caught as a drift
finding — the gate's power is the same as before.

## 6. The witnesses

| Suite | Result |
| --- | --- |
| `tests/test_evidence_contracts.py` | 53 passed |
| `tests/test_evidence_store.py` | 28 passed |
| `tests/test_evidence_gate.py` | 22 passed |
| `tests/test_evidence_rule_verified_gate.py` | 7 passed |
| `tests/test_evidence_outside_writer.py` | 8 passed |
| `tests/test_evidence_verify_door.py` | 11 passed |
| `tests/test_identifier_records.py` | 35 passed |
| `tests/test_application_evidence.py` | 20 passed |
| `tests/test_claim_relocation.py` | 10 passed |
| `tests/test_claim_relocation_surfaces.py` + `tests/test_analysis_report_checks.py` | 44 passed |
| `tests/test_pilot_round_witness.py` | 9 passed |
| every suite naming `verified_by_rule` (27 files, one run) | 826 passed, 1 skipped |
| `tests/test_status_consistency.py` + `tests/test_ci_shard_coverage.py` + `tests/test_record_citations.py` | 876 passed |
| `ruff check` / `ruff format --check` / `mypy --strict` | clean |

Each number is the local run's, not a runner's. The fixtures that used to move
a record on a single check now carry the kind's whole suite:

- `_suite_log(...)` in `tests/test_evidence_contracts.py` builds a log of
  passes; `test_verified_by_rule_requires_the_whole_suite_of_the_records_kind`
  is the contract witness for a partial suite.
- `tests/test_identifier_records.py`'s `_claim_suite()` returns C1+C2, so the
  identifier rule is what refuses a move, not the suite rule.
- `tests/test_evidence_verify_door.py` runs C1 then C3 for numeric records and
  asserts the first call's refusal commits its verdict;
  `test_a_check_that_does_not_pass_is_refused_and_does_not_move` now uses a
  numeric claim whose value disagrees with the cell (C3 `fail`), because a C3
  on a quotation is refused by the kind guard before it runs.
- `tests/test_claim_relocation.py`'s `_verify_the_quotation_claim` runs C1 then
  C2, and `test_the_old_verdict_stops_counting_after_a_relocation` re-runs C1
  and reads the refusal: *"no passing entry for c2"*. That sentence is the
  measurement — the C2 pass earned against the old bytes is not the C2 verdict
  of the new ones, so the suite is still incomplete.
- `tests/test_pilot_round_witness.py`'s `_verify_the_claim_suite` does the same
  over the console script, and its P1 witness now asserts both `c1` and `c2`
  passes are in the log the report cites.
- `tests/test_analysis_report_build.py`'s `_record` helper carries C1+C3 for a
  verified numeric record, which cleared 21 setup errors and 1 failure in the
  first regression run.

**One citation moved and the anchor witness found it.**
`docs/plans/PHASE_2-capability-reuse-matrix.md` pointed at
`states.py:50` for `class VerificationStatus(StrEnum):`; the kind-suite
docstring added above that class moved it to line 52, and the witness named
the file, the old line, the quoted words and the line they are on now. The
pointers were corrected rather than the witness weakened.

## 7. What was not measured

- **No real model request was made.** The kind guard and the suite rule are
  exercised only through the project's own fakes.
- **`result` has no writer and no derivation check.** The suite it is assigned
  is the most the current record shape can satisfy; it is provisional.
- **The UI surface.** The Chinese-primary app's verify door was not exercised
  in this window. The wire contract (`{"check": "c1"}`) did not change, so the
  generated client did not need regenerating.
- **CI.** No run was started. The shard costs will need re-measuring on a
  runner once this work is pushed, because `src/` and `tests/` changed.
