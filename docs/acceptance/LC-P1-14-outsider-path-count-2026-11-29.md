# LC-P1-14 — The walk's claim count, measured
**The claim.** `docs/QUICKSTART.md` and
[`LC-P1-14-outsider-path.md`](LC-P1-14-outsider-path.md) both print a number:
how many claims the outsider's path makes. **Before this record, no test read
either number.** The records carried the figure and nothing held it to the
walk, so a claim added to the walk left both records stale and green.

**This document is the record of the measurement**, re-made on 2026-11-30 on
Windows 11 Pro 10.0.26300, at commit `da58d514`. Every number below came out
of a report a run wrote; none of them is carried forward from an earlier
record. The first measurement, made on 2026-11-29, is kept here beside it
because the count it measured is the count this one measured too, and that is
a fact worth having.

---

## 1. What the number is, and why it has a mode in it

**The number is the number of checks the walk's run recorded, and it is a
property of *(the mode, the commit)* — never of the walk alone.** The script
has two modes and they do not make the same number:

| The mode | What it runs | What it costs |
|---|---|---|
| **`reviewer`** | every command the README shows, as the README writes it, **including the whole suite and the five web-package commands** | **4580.5 s** — 4510.8 s of it the whole suite in the clone, run as one process |
| **`witness`** | the whole-suite command reduced to a collection, and **no web-package command at all** | **101.5 s** — a clone, an install, a collection and the walk |

**A check that compares the wrong mode is worse than no check**, so every
count below names its mode, and a count printed beside the wrong mode's name
fails the witness.

**Where it is printed.** Both counts are printed in the run's own report,
`<work-root>/outsider-path-report.json`, **one entry per check**, each with
its label, its outcome and its detail. The script also prints the total as
its last line, `N checks passed.`

---

## 2. The two counts, measured

| The run | The mode | The commit | The checks the run makes | The seconds |
|---|---|---|---|---|
| the reviewer run of 2026-11-30 | **`reviewer`** | `da58d514` | **118 checks** | 4580.5 |
| the witness run of 2026-11-30 | **`witness`** | `da58d514` | **108 checks** | 101.516 |
| the reviewer run of 2026-11-28 | **`reviewer`** | `6b4a8c6` | **118 checks** | 6619.25 |
| the witness run of 2026-11-29 | **`witness`** | `a0ec5b62` | **108 checks** | 119.141 |

**All of them were read out of the runs' own reports.** The 2026-11-30 rows
are the two runs of this measurement, both made at `da58d514`, and both
reports are on disk:

| The report | |
|---|---|
| the reviewer run's | `E:\labcairn-local\outsider-reviewer-2026-11-30\outsider-path-report.json` |
| the witness run's | `E:\labcairn-local\outsider-witness-2026-11-30\outsider-path-report.json` |

**The count is the same across the two commits, and the seconds are not.**
The walk body has the same **84** `recorder.check` call sites at `6b4a8c6`
and at `da58d514`, and the README is byte-identical across them, so the walk
makes the same number of claims at either. **The seconds moved** — 6619.25 s
to 4580.5 s for the reviewer mode, and 119.141 s to 101.516 s for the
witness mode — and **the 2026-11-30 reviewer run was made under load**
(other sessions were on the machine, and the CPU sat at 40-57%), so its
seconds are an upper bound taken under load rather than the machine's own
measurement. The 2026-11-28 run, which had the machine to itself, is the one
that was a quiet machine's reading.

---

## 3. What the count is made of — derived, not carried forward

**The count is four parts, and only one of them depends on the mode.** So it
is *derived* rather than written down:

```
total = 12 clone facts + 2 x (README commands that ran) + 1 held-check + walk body
```

| The part | The reviewer mode's share | The witness mode's share | Why |
|---|---|---|---|
| the clone facts | **12** | **12** | the clone was made; it is outside the repository; its tree is clean; it is at the same commit; it has no `.venv`, no `web/node_modules`, no `output`, no `.labcairn`; it has the README; the README's commands and the script's table agree in both directions |
| the sweep | **22** | **12** | two claims per README command that ran — *the README's `<command>` succeeded* and *the README's `<command>` left the lockfiles alone* |
| the held-check | **1** | **1** | the check the script makes about the walk it ran |
| the walk body | **83** | **83** | the walk's own claims — the task, the report, the figure, the revision, the restart, the two surfaces |

**So: 118 = 12 + 22 + 1 + 83, and 108 = 12 + 12 + 1 + 83.**

**The difference of ten is exactly the five web commands the witness mode
leaves alone, at two claims each** — the walk records each of them as not
run, with the reason.

**The walk body's 83 is the same in both modes, and the label lists match in
order between the two reports.** That is what makes the arithmetic a
measurement rather than a coincidence: the only part that moves is the one
the mode is supposed to move.

### The number the records used to print, and why it was wrong

**The acceptance record and `docs/QUICKSTART.md` used to print 83 as the
witness mode's count. It was the walk body's count, not either mode's total.**
83 is the number of the walk's *own* claims, and it is the same in both modes.
The witness mode's total — everything the run recorded — is **108**, and it
was 108 on 2026-11-28 as well: the walk body's label list is identical between
the 2026-11-28 reviewer run and the 2026-11-29 witness run, and so are the
twelve clone facts, so the only difference is the sweep, which is arithmetic.

---

## 4. What each count costs, and which one can be watched

| The mode | The run | The seconds | What it is |
|---|---|---|---|
| `reviewer` | 2026-11-30, this machine, at `da58d514` | **4580.5 s** | **over an hour** — the same, plus the whole suite and the five web commands |
| `witness` | 2026-11-30, this machine, at `da58d514` | **101.5 s** | **minutes** — a clone, an install, a collection and the walk |

**So the witness mode is the one that can be watched in the ordinary suite.**
`tests/test_outsider_path.py` already runs the walk in witness mode on every
CI run, so watching the count that run makes costs the suite **one run it
already pays** — no extra work at all.

**The reviewer mode's count cannot be re-measured by the ordinary suite at
all**: 4580.5 s is over three quarters of an hour, and the whole suite in the
clone is 4510.8 s of it. So the reviewer mode's count is watched two other
ways:

1. **against the reviewer's own report**, which is a file on this machine, and
2. **against the mode's own arithmetic** — the same four parts, with the
   sweep derived from the number of commands the README shows.

**The witness's count is watched against a real run, and the reviewer's count
against a derivation that the witness's own report yields.**

---

## 5. The historical counts, re-measured

**The record's earlier rows print 115 checks. They are correct, and they name
no mode — which is what the witness now requires.** Their mode is measured,
not guessed: **each of them was re-measured on 2026-11-29** by running the
walk at that revision, from that revision's own tree, with that revision's
own script.

| The revision | The mode the row belongs to | The checks the run makes | The seconds |
|---|---|---|---|
| `b2d0001` | **`witness`** | **115 checks** | 132.984 |
| `4b0d4926` | **`witness`** | **115 checks** | 141.984 |
| `cc1a4bdc` | **`witness`** | **115 checks** | 139.281 |

**Every one of them is a witness-mode count, and that is not a guess** — each
was re-run and each made 115. **And the reason is in the count itself**: at
those revisions the count was

```
12 clone facts + 22 sweep + 1 held-check + 80 walk body = 115
```

**The sweep was 22, not 12, because the web-package skip did not exist yet.**
The witness mode ran every command the README shows, including the five web
commands, so the two modes made the same number. **The modes began to differ
at `c64902e6`** — *"The web package's commands are the web workflow's job,
and the walk says so"* — and the difference of ten appeared with it.

**So the 115s are witness-mode counts, and the number alone never said so.**
The acceptance record's rows now name the mode they belong to; the numbers
are unchanged, because the measurement says they were right.

---

## 6. The trap this repository has, re-measured here

**The `.venv`'s editable install names the main checkout, not a worktree.**
And `PYTHONPATH` is worse: the walk builds its children's environment from
`dict(os.environ)`, so an inherited `PYTHONPATH` reaches the clone's own
interpreter, and the clone's walk then loads the *developer's* tree.

**That is not a hypothesis.** It was measured here: a run handed an inherited
`PYTHONPATH` failed with *"the walk runs the clone's own code, not the
developer's"* — the walk's own claim caught it, and the run stopped after 26
checks. **So the witness strips `PYTHONPATH` from the environment it hands
the walk**, and it says which tree the run loaded. A witness that measured the
wrong tree would have measured the wrong count and reported it as true.

---

## 7. What watches it

**`tests/test_outsider_claim_count.py`** runs the walk in the **witness
mode**, once for the whole module, and holds the records against the report
that run wrote:

- the count the records print for the **witness mode** is the count that run
  makes;
- the count the records print for the **reviewer mode** is what that mode's
  own arithmetic derives from the same report;
- the count decomposes into the four parts above, every part counted out of
  the report and none carried forward;
- every count claim in either record **names its mode**;
- both records say **where the count is printed** and **what it costs to
  run**;
- the run **loaded the clone's own tree, not the developer's**.

**The witness is anchored to the mode, so it fails when the count drifts.**
Adding a claim to the walk changes the walk body's count, the derivation
changes with it, and both records have to be corrected rather than the number
being carried forward.

**An archived count is watched too, and for free.** A count that names a
revision is a claim about that revision, so it is held against the
revision's own script rather than against today's run: the walk body is the
number of ``recorder.check`` call sites in that script, less the one it
makes about the walk itself; the command table says how many commands the
README shows; and the script's own source says whether the witness mode left
the web commands alone. **Re-running the walk at each of those revisions
costs about 135 s each** — minutes the ordinary suite should not pay for a
row nobody will read again — and **the derivation costs nothing**.

**The derivation was checked against six real runs before it was relied on:**

| The revision | The ``recorder.check`` call sites | The walk body the run made |
|---|---|---|
| `b2d0001` | 81 | 80 |
| `4b0d4926` | 81 | 80 |
| `cc1a4bdc` | 81 | 80 |
| `783a2ed1` | 81 | 80 |
| `6b4a8c6` | 84 | 83 |
| the tip of the tree | 84 | 83 |

**And the witness was mutation-checked in both directions.** Adding one
claim to the walk body makes the run make **109** where the records say
**108**, and the witness says so — *"the records cannot drift from what the
walk claims"*. Drifting a record's printed count makes the witness say so
too.
