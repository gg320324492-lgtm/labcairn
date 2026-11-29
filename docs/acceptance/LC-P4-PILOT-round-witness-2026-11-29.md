# LC-P4-PILOT — the round's chain, watched

**Ticket:** LC-P4-PILOT (the pilot round's properties, given a witness)
**Date:** 2026-11-29
**Tree:** `10f65fea`, branch `claude/nifty-stonebraker-0cf884`, based on
`main` @ `10f65fea`. Windows 11 Pro (10.0.26300 x64, AMD64), Python
3.12.13 (the main checkout's `.venv`, run with `PYTHONPATH` pointed at this
worktree's own `src/`).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge.
**Origin record:**
[`LC-P4-PILOT-round-replay-2026-11-28.md`](LC-P4-PILOT-round-replay-2026-11-28.md).
**The witness:** `tests/test_pilot_round_witness.py`.

**What was measured.** The round is the project's own real-world
acceptance, and it found something the tree had no way to notice — the
refusal names a remedy no surface could carry out. **That finding was found
by a person running a script.** The round is not a test, so the properties it
measured had no witness at all, and the tree's rule is that a property
without a witness is not held.

This record says which of the round's properties are worth watching, which
are only interesting once, and what the witness holds — each of them
mutation-checked, so the claim is a measurement rather than an assertion.

**Material.** **None was read by this window.** The material under the
trial-material root is read by the **product** — it hashes it, extracts it
and answers questions about it — and the witness never opens it. The
development-machine half copies the pilot workspace's **own copy** of the
material, and the copy is made with a byte copy, so nothing here decodes a
byte of the manuscript. Every number below is an id, a digest, a count, a
state, a length or an exit code.

---

## 1. Which of the round's properties are worth watching

The round measured more than four things. The question is which of them the
tree's **own claims** rest on — because a property worth watching is one
somebody's claim depends on.

| the round's property | worth watching? | why |
|---|---|---|
| a rule's pass reaches the report's own text | **yes** | the report's value is that it states what was established; a rule's pass that never reaches the report leaves the report's citable state unreachable in practice |
| the gate's verdict is drawn where a reader can see it | **yes** | the report's own receipt claims to carry the gate's extent; a verdict only in the JSON is a claim about a surface most readers do not use |
| a rule-verified record moves only because the rule passed | **yes** | `verified_by_rule` *is* the claim that a rule passed; the status and the verdict are two accounts of one fact and they must not diverge |
| a report over a source that moved is refused, and nothing is written | **yes** | the receipt's `current` is a statement about the bytes on disk; a report written over bytes that are gone states a falsehood |
| the refusal names a remedy no surface can carry out | **no** | that is a **finding about the product's design**, not a property of it. It is the round's most valuable output and it is a question for the owner, not a witness |
| the material's own addresses, counts and digests | **no** — except as a reading | the pilot's material is desensitised and its text is the pilot's; a count is worth *reading back* once to say the copy is the round's copy, and nothing more |
| the advisor loop and the abstention path | **no** | they need a real model request, which costs the owner money and leaves the machine; the round's own rule is that the project's fakes serve |
| the consent gate being driven | **no** | the copy reaches its abstention before the wire; there is nothing to drive |
| the source-removal and other prior rounds | **no** | each has its own record and its own witness |

**The four that are worth watching are the four the tree's claims rest on**,
and the witness holds each of them.

## 2. What the witness holds, and how each one was shown to fail

The witness is `tests/test_pilot_round_witness.py`. Each property was
**mutation-checked**: one mutation is applied to the product, the witness is
run against the mutated tree, and the run has to go **red**. A witness that
stays green under a broken property is not a witness.

| # | the property | the test | the mutation | the run |
|---|---|---|---|---|
| **P1** | a rule's pass reaches the report's own text | `test_a_rules_pass_reaches_the_report_s_own_text` | `src/labcairn/evidence/gate.py` — the gate judges no record at all (`judged = ()`) | **red**: `AssertionError: {'considered': [], 'findings': [], 'passed': True}` |
| **P2** | the gate's verdict is drawn where a reader can see it | `test_the_gate_s_verdict_is_on_the_human_rendering` | `src/labcairn/cli/render.py` — the verdict row is not drawn | **red**: the terminal showed no verdict and the record's id was absent |
| **P3** | a rule-verified record moves only because the rule passed | `test_a_rules_pass_is_the_residue_of_a_verdict` | `src/labcairn/evidence/store.py` — the precondition that requires a passing entry is skipped | **red**: `verified_by_rule requires a verification_log entry with check in {c1, c2, c3} and outcome 'pass'` |
| **P4** | a report over a source that moved is refused, and nothing is written | `test_a_report_over_a_moved_source_is_refused_and_writes_nothing` | `src/labcairn/application/reports.py` — the moved-source comparison is skipped | **red**: the report was written instead of refused |

**How the mutations were applied.** One at a time, to this worktree's own
`src/`, with the tree restored byte-exactly afterwards (`git status` clean
after every run). The script that does it lives **outside the repository**,
in the shared notes folder for this batch of windows, because this window
owns a test file and a record and nothing else.

**The trap that was watched for.** The `.venv`'s editable install names the
**main checkout**, so a bare `pytest` run imports and migrates the main
checkout's tree — and a mutation applied to the worktree then comes back
green. Every run set `PYTHONPATH` to this worktree's `src/`, and the
mutation script prints the module path the tests load
(`E:\LabCairn\.claude\worktrees\nifty-stonebraker-0cf884\src\labcairn\__init__.py`)
before it applies anything.

### The gap this fills, stated precisely

The tree had the halves and not the join, and the measurement says where:

| | reaches `verified_by_rule` | writes a report | **writes a report over a rule-verified record** |
|---|---|---|---|
| `tests/test_evidence_verify_door.py` | **yes** | no | **no** |
| `tests/test_report_evidence_gate.py` | no (attested) | **yes** | **no** |
| `tests/test_cli_report_gate_rendering.py` | no (attested) | **yes** | **no** |
| `tests/test_pilot_round_witness.py` | **yes** | **yes** | **yes** |

**Every moved-source refusal in the tree was over a record a *person*
attested.** None was over a record a *rule* verified — and the two are
different, because the gate re-runs a rule's checks against the ledger
while an attestation's log records only C4. So the two doors answer
differently, and the tree held the *attested* one still and not the
*verified* one.

## 3. How the witness copies the workspace, and what it reads

**The pilot's own workspace is never pointed at.** The rule is that no test
may touch it, and the witness copies it the way the round did.

| | the pilot half | the CI half |
|---|---|---|
| the material | the pilot workspace's own copy, moved as **bytes** | a **synthetic DOCX** the test writes for itself |
| the store | copied through SQLite's own **backup API**, so the copy is consistent even while the pilot's WAL is live | the store the CLI made |
| the workspace | the pilot's own `.labcairn` configuration | the CLI's own `init` |
| where it runs | **a development machine** — skipped where the pilot workspace is not on the disk | **everywhere** |

**Why the split.** The tree's own precedent says it: *"a runner cannot be
the witness for a question about a machine, and saying otherwise would be a
witness that never ran"* (`tests/test_external_path_references.py`). The
pilot workspace is **not on a CI runner** — no workflow copies it — so the
pilot half is **skipped, not passed**, there. The CI half is where the
properties are held, and it is a real half rather than a placeholder: the
same four properties, over a **DOCX**, which is the round's material kind.

**What the CI half's material is.** A DOCX written by
`tests/docx_fixtures.py`, with two paragraphs. It says nothing of the
manuscript, and the claim the witness records is a statement **about** the
material written in English by the test. The record's *span* is copied out
of the address by the product, so the material's text enters the ledger
through the product's own reading of it and never through the test.

**What the pilot half reads.** Counts. The pilot's material yielded **268**
addresses and the longest held **651** characters on the round's own copy,
and the witness reads both back out of **its** copy — the copy is the
round's copy, so a difference is a difference in the tree. The witness's
own assertions are ids, digests, counts, states and exit codes; no
extracted text is asserted on and none is reproduced.

**The pilot's own workspace was not moved.** The witness asserts it: the
pilot's ledger's own event count and revision are read before and after the
chain, and the two readings have to be the same. Measured after this
window's run: revision `0034`, `10,401` events — the state the round left
it in.

## 4. What it costs

**Measured on this machine**, the whole file:

```
9 passed in 66.47s (0:01:06)     # --durations=0, one run
9 passed in 73.67s (0:01:13)     # after the typing fix
```

Per test, from the same run:

| test | seconds |
|---|---|
| `test_a_rules_pass_is_the_residue_of_a_verdict` | 7.17 |
| `test_the_gate_s_verdict_is_on_the_human_rendering` | 6.72 |
| `test_a_report_over_a_moved_source_is_refused_and_writes_nothing` | 6.54 |
| `test_the_round_s_chain_runs_over_the_pilot_s_own_copy` | 5.77 |
| `test_the_pilot_s_own_workspace_is_untouched_by_the_witness` | 5.71 |
| `test_a_rules_pass_reaches_the_report_s_own_text` | 5.37 |
| `test_the_ci_half_ingests_only_the_witness_s_own_material` | 3.94 |
| `test_the_pilot_s_own_material_yields_the_round_s_addresses` | 1.37 |
| `test_the_witness_reads_no_material_and_names_no_external_path` | 0.01 |

**That is an ordinary test's cost.** The tree's shard ledger
(`.github/ci-shards.json`, measured at `b56f9994c1429fafcd37072c0ed8599c8aba474d`)
puts the closest siblings at **87 s** (`test_report_evidence_gate.py`) and
**101 s** (`test_cli_report_gate_rendering.py`) on Windows, against a median
of **9.15 s** over 247 files. The witness sits among the siblings it
belongs with, and it is nowhere near the shard's heaviest files (the
largest is 1219.6 s).

**The two halves, measured separately.**

| half | tests | seconds | where it runs |
|---|---|---|---|
| the CI half | 6 | **61.11 s** | everywhere |
| the pilot half | 3 | **13.70 s** | a development machine |

The CI half is the one that runs on a runner, and it is the larger of the
two — which is the right way round: **the half a runner can witness is the
half that carries the properties**, and the pilot half is the one that says
they hold over the real thing.

**Why it is cheap where the round was not.** The round runs the whole suite
in a clone and takes hours. The witness runs the product's commands over a
copy and checks the **outcomes** — the report written and cited, the gate's
verdict rendered, a rule-verified record moving, a moved source refused with
nothing written. That is a different thing from a measurement.

**The copy's own cost, measured.** The pilot workspace is **2.2 GB**, so it
is not copied whole: the configuration, the store (92 MB) and the one
material the claim sits in (8.4 MB) are. Through SQLite's backup API the
store copy takes **0.166 s** (measured; 0.192 s on an
earlier run of the same copy).

## 5. What it cannot watch

Stated rather than glossed, because a witness that reads as more than it is
is worse than none.

* **It cannot watch the pilot's material.** The CI half runs over a
  synthetic document of the test's own. What the pilot half adds is that the
  same chain runs over the **real** thing — 268 paragraph addresses, a
  document with tracked changes — and that it is **skipped, not passed** on a
  runner. **A property the CI half holds is held over the witness's own
  material**, and only on a development machine is it held over the pilot's.
* **It cannot watch a real model request.** The round's own rule is that a
  real request costs the owner money and leaves the machine, so the
  project's fakes serve. The advisor loop and the abstention path are
  therefore **not watched** by this file — they are the round's, and the
  round's record reports them.
* **It cannot watch the consent gate.** The copy reaches its abstention
  before the wire; there is nothing to drive.
* **It cannot watch the finding the round made.** The refusal that names a
  remedy no surface can carry out is a **design question for the owner**, not
  a property. This file does not assert that the remedy works, and it does
  not assert that it does not: the tree's own state machine
  (`src/labcairn/evidence/store.py`, `ALLOWED_TRANSITIONS`) says
  `user_attested -> verified_by_rule` is not a legal transition, and the
  round measured that both of the refusal's own remedies hit it. **Whether
  that is a defect is the owner's to decide, and this window changed nothing
  under `src/`.**
* **It cannot watch the pilot's own ledger.** The pilot half asserts the
  pilot's ledger did **not** move; it does not assert anything about what is
  in it. The round's counts — `10,401` events, `0034` revision, the 24
  artefacts — are the round's record's, not this file's.
* **It cannot watch the report's own content.** The witness asserts the
  report was written, that it cited the record, and that the gate judged it.
  It does not assert what the report **says** — the document's body is the
  product's content, and a witness that read the manuscript's sentences
  would be the thing the round's boundary forbids.
* **It cannot watch the two refusals the round recorded at the door** —
  `--check c4`, `--check c9`, a non-UUIDv7 id, and the two illegal
  transitions. `tests/test_evidence_verify_door.py` holds those, and this
  file does not repeat them.

## 6. The tree's own rules this file obeys

* **Every child's output says which encoding it decodes.** The console
  script is run through the tree's own rig (`tests/test_cli_support.py`),
  which sets `PYTHONIOENCODING=utf-8` and reads with `encoding="utf-8"` —
  and the CLI writes UTF-8 by construction
  (`src/labcairn/cli/__init__.py` forces it on its own streams).
* **Every wait has a deadline.** The rig's `run_cli` bounds the child at
  300 s (`tests/deadline_support.py`'s `COMMAND_TIMEOUT_SECONDS`).
* **The temp directory is outside the repository.** The runs used
  `--basetemp=E:\labcairn-local\tmp\...` and `TEMP`/`TMP` pointing at
  `E:\labcairn-local\tmp`, on the E drive and outside `E:\LabCairn`.
* **The status is read from the command, not from a pipe.** Every result
  above is a process's own exit status.
* **The witness names no external path the ledger does not answer for.**
  `E:/labcairn-local/pilot-ws` has an entry of its own in
  `docs/ci/external-paths.json`, and the witness asks the ledger's own tool
  (`scripts/check_external_paths.py`) to say so — one answer to "is this
  name accounted for" rather than two.
* **The claim's own boundary.** Ids, digests, counts, lengths, states and
  exit codes. No sentence of the manuscript, no extracted text, no picture,
  no key.

## 7. What the integrating session has to register

This window owns a test file and a record and nothing else, so the two
registrations are the integrating session's:

| where | what | why |
|---|---|---|
| `tests/evaluation/manifest.py`, `FILE_ASSIGNMENTS` | `"test_pilot_round_witness.py": ("e2e", "cli-task")` | the file declares `pytest.mark.e2e`, and the manifest's own rule is that **a declared marker decides the class** (`tests/test_evaluation_harness.py`, `MARKER_CLASSES`). `cli-task` is the clause every sibling of this file carries — `test_report_evidence_gate.py`, `test_cli_report_gate_rendering.py`, `test_evidence_verify_door.py` |
| `.github/ci-shards.json` | the file in **one** shard per platform, and a measured cost in `costs` | `tests/test_ci_shard_coverage.py` fails if a test file is in no shard or in two, or has no measured cost, and the costs are measured **on the runner** by `.github/remeasure_shards.py` |

**What the tree says about the cost.** The shard ledger was measured at
`b56f9994c1429fafcd37072c0ed8599c8aba474d`; the tree's own rule is that
**a value that can change is re-measured, not carried forward**, and a
development machine gives a different answer — not only a different total
but a different *order*. So this window's **66.47 s** is a local reading,
stated as such, and the number that goes in the ledger is the runner's.

**Measured here, for the runner to compare against** (Windows, this
machine): the whole file **66.47 s**, of which the **CI half is 61.11 s**
(six tests) and the **pilot half is 13.70 s** (three tests). On Ubuntu the
same file should be markedly cheaper — the tree's own ledger has the
closest siblings at **60.09 s** and **71.92 s** against **86.98 s** and
**100.59 s** on Windows, a ratio of about **0.66**.

## 8. Where each number came from

| number | value | how it was produced | measured against |
|---|---|---|---|
| tree | `10f65fea` | `git rev-parse HEAD` | this worktree |
| addresses | 268 | `sources addresses --source src-0ac499ea4d3a7d82 --json` on the copy | the copy of the pilot workspace |
| longest address | 651 | the same payload, measured | the same copy |
| the copy | 0.166 s | `sqlite3.Connection.backup` of the 92 MB store | the pilot workspace, read-only |
| the whole witness | 66.47 s | `pytest --durations=0` | this worktree |
| the four mutations | 4 of 4 detected | one mutation at a time, the tree restored byte-exactly after each | this worktree's own `src/` |
| the pilot's ledger | `0034`, 10,401 events | read-only `SELECT` before and after the chain | the pilot workspace |
