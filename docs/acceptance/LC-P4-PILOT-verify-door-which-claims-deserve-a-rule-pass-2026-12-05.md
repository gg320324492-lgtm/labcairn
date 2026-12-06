# LC-P4-PILOT — which claims are worth a rule's pass: the open question, split into decidable options

**Ticket:** LC-P4-PILOT, follow-up to the record
`docs/acceptance/LC-P4-PILOT-verified-by-rule-unreachable-2026-11-28.md`.
That record closed the *reachability* gap (the verify door now exists) and
ended with an open question its §5 records as *"The owner decides"*: **which
claims deserve a rule's pass** — i.e. what, if anything, should decide that a
record is held to C1, or C2, or C3, before its status may move to
`verified_by_rule`.
**Date:** 2026-12-05.
**Tree:** this worktree, branch `claude/distracted-chatelet-c99f4d`, at
`c68e177c` (`main`'s tip as the window started).
**Status:** **a proposal, not a decision.** No product code changed; no
witness weakened; no model request made; no push, no pull request, no CI run.
Every statement below names the file and line it was read from, so each can be
re-measured rather than believed.

## 1. The question, precisely

"Which claims are worth a rule's pass" is not one question. Splitting it:

1. **Who picks the check?** Today: the operator, at the surface. Nothing in
   `src/` decides it.
2. **What must pass?** Today: *any one* of C1/C2/C3, not the whole suite.
3. **May a check run at all?** Today: any check may be named for any record;
   the check itself answers `indeterminate` when the record's kind gives it
   nothing to work on, and the move is refused.

The three are separable, and the options below differ on each.

## 2. Current behaviour, measured

**The surfaces name the check; the ledger judges it.** Both verify surfaces
call one application function:

- `src/labcairn/api/routes.py:581-604` — `POST /records/{evidence_id}/verify`,
  body `RecordVerificationBody.check`, calls
  `verify_claim(context, evidence_id, check=body.check)`.
- `src/labcairn/cli/commands.py:1744-1802` — `task claim-verify --check c1|c2|c3`,
  same call.

`src/labcairn/application/evidence.py:527` `verify_claim` runs the named check
against the ledger's own anchors, appends the verdict, then asks the store for
the move:

```python
verified = advance(
    connection, evidence_id, VerificationStatus.VERIFIED_BY_RULE,
    index=LabCairnIndex(connection), checks=(check,), checked_at=moment,
)
```

Each of the three layers states the same thing in its own docstring — the
application layer (`evidence.py:578-580`), the CLI (`commands.py:1767-1769`),
and the API route ("The route does not decide *which* claims deserve a rule's
pass — the caller names the check."). **The absence of a deciding rule is
documented, not an oversight.**

**The move's precondition is one pass, not a suite.**
`src/labcairn/evidence/store.py:955-971` (`_require_precondition`, target
`verified_by_rule`): the record's log must hold a latest upgrading verdict
(`UPGRADING_CHECKS` = `{C1, C2, C3}`, `store.py:139-141`) whose outcome is
`pass`, and that entry's `checker_id` must be registered
(`is_registered_rule`). Since `advance` appends the verdict *before* judging
the move (`evidence.py:617-621` commits the verdict even when the move is
refused), the check just run is the entry that satisfies it. **One check's
pass is sufficient** — a record may reach `verified_by_rule` on C1 alone.

**The kind constrains what a check can return, not what may be asked.**
- C3 (`src/labcairn/evidence/checks/c3.py:100`) returns `indeterminate`
  unless `record.kind is EvidenceKind.NUMERIC`.
- C2 (`src/labcairn/evidence/checks/c2.py:119-121`) returns `indeterminate`
  when the record carries no `extracted_span` — a quote to compare.
- C1 (`src/labcairn/evidence/checks/c1.py`) has no kind guard; it judges
  anchors and hashes for any record.

So for a `numeric` record, C2 is structurally `indeterminate` (no quote
field — `record.py:270-307` forbids a numeric record carrying text), and for
a `claim`/`result` record C3 is structurally `indeterminate` (no value).
**C1 is the only check that can upgrade every kind.**

**"Citable" is a status, not a guarantee about the claim's content.**
`CITABLE_STATUSES = {verified_by_rule, user_attested}`
(`src/labcairn/evidence/states.py:85-88`), and the gate
(`src/labcairn/evidence/gate.py`) treats a record in either as citable. The
gate re-runs the checks the log records and — importantly — **asks every
citable record about its source, log or no log** (`gate.py:403-419`), so a
C1-only `verified_by_rule` numeric record is still re-asked about its source
at report time. What it is *not* re-asked about is its number: nothing in the
gate re-runs C3 for a record whose log holds no C3 entry.

**The witnesses that hold today** (all read, none weakened):

- `tests/test_evidence_verify_door.py` — a pass moves the record
  (`:235`); a non-pass is refused and does not move (`:265`); C4 cannot
  verify (`:298`); a model proposal cannot be verified from `planned`
  (`:322`); another task's record is refused (`:365`); the gate cites a
  rule-verified record beside an attested one (`:390`); both surfaces move
  the record (`:441`, `:552`).
- `tests/test_evidence_rule_verified_gate.py` — the gate re-runs and compares
  (`:237`); a moved number is re-verified by C3 (`:282`); a log with no C1
  is still asked about its source (`:360`).
- `tests/test_evidence_contracts.py:248-252` — `UPGRADING_CHECKS` is exactly
  `{C1, C2, C3}` and C4 is absent.
- `tests/test_evidence_store.py:376,403,448` — a passing entry must exist;
  `planned` may not jump; a check's pass is what moves the record.

**What this means, stated as a measurement.** A numeric record can reach
`verified_by_rule` with its number never reconciled (C1 alone passes; C3 was
never run). A claim record reached by C2 alone has been verbatim-checked but
its anchors were never re-hashed *by that run* — they were, however, hashed at
extraction, and the gate re-runs C1 over every citable record regardless. So
the current definition of "worth a rule's pass" is: **any record whose
operator names a check that can pass for its kind** — with no requirement
that the suite be complete for the claim's kind, and no refusal at the
surface when the named check cannot run for that kind (the run happens, the
verdict is appended, the move is refused).

## 3. The options

### Option A — status quo: the operator's judgement stays the deciding rule

**Definition of "worth a rule's pass":** unchanged — the operator names one
check; one pass moves the record. **What changes:** nothing in `src/`; the
decision is written down as the product's answer, and §2 becomes the
contract.

- **Files touched:** none (this document only).
- **Witnesses:** all hold unchanged. The witnesses named in §2 are the
  property as it stands.
- **Cost:** zero code cost. The cost is the guarantee's shape: "citable"
  still does not mean "the claim's own kind of check has passed" — a numeric
  record may be cited with its number unreconciled, and the only backstop is
  the gate's source question, which says nothing about the number.
- **Risk:** the wording in three docstrings already promises the operator's
  judgement; leaving it is consistent. The risk is that a reader takes
  `verified_by_rule` to mean the claim was checked for what it claims, which
  C1 alone does not establish.

### Option B — the kind prescribes the suite: citable means the kind's checks passed

**Definition:** the record's `EvidenceKind` decides the suite —
`claim`: C1+C2; `numeric`: C1+C3; `result`: C1+C2 (the `result` pairing is
itself a sub-decision, see risks). A record moves to `verified_by_rule` only
when **every check in its kind's suite** has a latest `pass`.

- **Files touched:**
  - `src/labcairn/evidence/store.py` — `_require_precondition` (`:955-971`)
    reads the kind's suite instead of `UPGRADING_CHECKS` alone; a new
    closed mapping (e.g. `KIND_CHECK_SUITES`) beside `UPGRADING_CHECKS`
    (`:139`), with its own closed-vocabulary witness in
    `tests/test_evidence_contracts.py` next to the existing one (`:248-252`).
  - `src/labcairn/application/evidence.py` — `verify_claim` (`:527`) either
    runs the whole suite in one call — the plumbing exists,
    `advance(..., checks=(check,))` already takes a tuple — or refuses a
    partial suite with the reason named.
  - The surfaces (`cli/commands.py:1744`, `api/routes.py:581`) either drop
    `--check`/`body.check` or keep it as an override the store still judges.
  - Witnesses: `test_evidence_verify_door.py:235` (a pass moves the record)
    must be re-measured — under B it moves only on the suite; new witness:
    a numeric record verified by C1 alone is refused, naming C3; new witness:
    a claim record verified by C1 alone is refused, naming C2.
- **What it strengthens:** "citable" becomes a statement about the claim's
  own kind of evidence — a cited number has been reconciled, a cited
  quotation has been verbatim-checked *and* re-hashed by the verifying run.
- **What it weakens or costs:** every verify becomes N runs (or one run of N
  checks) instead of one; a record whose material moved and was relocated
  (`relocate_record`) must re-earn the whole suite, not one check; the
  operator loses the ability to verify a partial claim — which is exactly
  the judgement §5 leaves open. The `result` kind has no check of its own
  (C3 is numeric-only, C2 is quote-only), so its suite is a choice, not a
  derivation — that sub-decision needs its own owner answer.
- **Risk:** the strongest option and the largest change. A mistake in the
  suite mapping is a closed-vocabulary error the witnesses catch *only if*
  someone writes the witness for the mapping; the mapping itself is a new
  product decision (which pairs with which) that this document does not make.

### Option C — every record, all three checks, no kind partition

**Definition:** any record reaching `verified_by_rule` must hold latest
`pass` for C1, C2 and C3.

- **Measured outcome: not viable as stated.** For a `numeric` record C2 is
  structurally `indeterminate` (no quote — `record.py:270-307` forbids text
  on a numeric record), so **no numeric record could ever reach
  `verified_by_rule`**: the door would close for half the vocabulary, and
  `user_attested` would become the only citable state for numbers. Listed
  not as a recommendation but because it is the naive reading of "hold every
  claim to every rule", and its cost is measured here rather than discovered
  later. (A variant that relaxes C2 for numerics is B with a different suite
  table — same work, different table.)

### Option D — keep one-check passes, but refuse a check that cannot run for the kind

**Definition:** unchanged (one pass moves the record), but the surface (or
`verify_claim`) refuses when the named check is structurally `indeterminate`
for the record's kind — C3 on a `claim`/`result`, C2 on a `numeric` — naming
the kind and the check instead of appending an `indeterminate` verdict to
the log and refusing the move afterwards.

- **Files touched:** `src/labcairn/application/evidence.py` (one guard before
  the run) and, if the refusal is to be a first-class refusal rather than a
  message, `ApplicationRefusal` vocabulary; the surfaces pass through
  unchanged.
- **Witnesses:** a new one — asking C3 of a claim record is refused with the
  reason, and the log gains no entry. Today's behaviour (run, append
  `indeterminate`, refuse the move) is witnessed only indirectly
  (`test_evidence_verify_door.py:265` covers a non-pass, not this case
  specifically), so this option **adds** a witness rather than moving one.
- **Cost:** small — one guard, one witness. It does not answer §5's question
  (the suite is still one check); it removes the log noise and the
  run-that-could-not-have-judged.
- **Risk:** near zero. It is compatible with A or B as a refinement on top.

## 4. Comparison

| | who picks | what must pass | new witnesses | code surface |
|---|---|---|---|---|
| A (status quo) | operator | one check, any | none | none |
| B (kind suite) | the kind | the kind's suite | mapping + suite-completeness | store, application, surfaces |
| C (all three) | — | C1+C2+C3 | — | not viable (measured) |
| D (kind guard) | operator | one check, kind-compatible | one refusal | application |

B is the only option that changes what "citable" *means*; A and D leave that
meaning untouched; C is measured and rejected. B and D compose (B's suite
table subsumes D's guard). A is the floor every other option is measured
against.

## 5. What this window did not do

**No product code changed.** `src/` is untouched; the witnesses named in §2
all pass at the commit this was written at, unmodified. **No option was
chosen** — §3 states each option's definition, cost and risk; the choice is
the owner's, and it is recorded here as open. **A model request was not
made**, and no pilot material was read. The minute-count column is
deliberately absent: no timing was measured in this window, and a cost
quoted in minutes without a measurement would be the kind of number this
project's rules refuse to carry forward.

**Awaiting the owner's decision on:** (1) whether "citable" should mean the
claim's kind of check has passed (B) or stay one operator-named check (A);
(2) if B, the `result` kind's suite — C2-only, C1+C2, or something else;
(3) whether D's guard rides along either way.
