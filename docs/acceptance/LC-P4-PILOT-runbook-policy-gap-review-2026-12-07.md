# LC-P4-PILOT — the runbook and the default workspace policy, a read-only review

**Ticket:** LC-P4-PILOT (pilot execution). **Kind:** document review, read-only —
no product code was changed, no run was made, no workspace was created.
**Date:** 2026-12-07.
**Tree:** `62955cf2` (this worktree's tip), Windows 11 Pro.
**What was reviewed:** the pilot's operating manual
([`../plans/LC-P4-PILOT-runbook.md`](../plans/LC-P4-PILOT-runbook.md)),
the policy a fresh workspace starts with
(`src/labcairn/cli/workspace.py::DEFAULT_POLICY_RULES`, written by
`labcairn init`), the deeper default
(`src/labcairn/security/policy.py::default_policy`), and the capability
registry (`src/labcairn/security/capabilities.py`).
**Ground truth for the refusals:** the G1-1 walk
([`LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md`](LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md))
§5, measured on 2026-12-07.

## 1. The finding in one sentence

The runbook's twelve steps assume a workspace whose policy already permits
the round; `labcairn init` writes a policy that does not, and nothing in the
runbook — not `doctor`, not step 1, not any step's "On failure" — tells the
participant that four capability rules must be added before a round can
close. **A participant following the runbook as written stops at the first
`source.read` refusal.**

## 2. The gap table

Each row is a refusal the G1-1 walk measured, the runbook step that hit it,
and the allow rule the default policy lacks. Rule patterns are
workspace-relative resource keys; the registry's `root_kinds` column is why
each rule is legitimate (section 3).

| # | Runbook step | Refusal measured | Rule the default lacks | Registry says |
|---|---|---|---|---|
| 1 | Step 1 — import the paper, its comments and its revision marks | recording the advisor's comments refused `source.read` | `ALLOW source.read` on the bound material's key | `source.read` exists, `root_kinds = {source}` — legitimate on the material |
| 2 | Step 8 — apply the approved modifications | apply refused `fs.write` | `ALLOW fs.write` on `output/**` (`revisions/**` below it) | `fs.write` exists, `root_kinds = {output}` |
| 3 | Step 8 — apply the approved modifications | apply then refused `artifact.write` | `ALLOW artifact.write` on `output/**` | `artifact.write` exists, `root_kinds = {output}` |
| 4 | Step 9 / 10 — deliverables and the delivery-centre export | export refused `fs.read` | `ALLOW fs.read` on `output/**` | `fs.read` exists, `root_kinds = {source, output}` |

**Why the existing `output` rules did not cover rows 2–4.** The default
policy's `fs.read`/`fs.list` allow is patterned `output`, and rule matching
is segment-wise (`policy.py::_match_from`): the pattern `output` matches
the key `output` and nothing below it. The apply writes under
`output/revisions/<loop>/…` and the export reads the marked and clean
drafts there, so both need a pattern that spans descendants. The
`fs.write` allow on `output` covers creating the output area, not writing
inside it. This is not a defect in the policy — it is the reason the gap
is invisible from the file: the file *looks* like it permits the output
area, and the round's addresses are below it.

## 3. Which refusals are "the workspace was not configured", not "the product forbids"

All four capabilities named above are registered in the closed registry
(`capabilities.py::CAPABILITIES`), each with `root_kinds` that admit the
root the rule would name: `source.read` on the source root, `fs.write`,
`artifact.write` and `fs.read` on the output root. The refusals were
default-deny with **no matching allow rule** — the registry's own shape
(`resolve_capability` returns the capability; the policy finds no rule;
§C5's "no matching rule returns DENY" decides). Nothing in the registry
structurally refuses these operations on these roots. **The product
permits the round; the workspace's policy had not been asked to.**

Two further measured facts sharpen this:

* `default_policy()` (the no-file reading) grants *nothing* at all; the
  file `init` writes (`DEFAULT_POLICY_RULES`) is the operator-facing
  narrowing of that posture — it grants `output`-rooted reads and writes
  of the area itself, `source.inventory`, `analysis.run` and
  `report.render`, and keeps the dotfile deny and the network ask. The
  four rows above are outside every one of those grants.
* One rule the walk added cannot have any effect: the registry registers
  no capability id `artifact.read` (`grep` over `src/` finds the id in no
  capability's registration), and `resolve_capability` returns `None` for
  an unregistered id, which `evaluate` turns into DENY unconditionally.
  An `artifact.read` allow rule is inert; the export's operative refusal
  was `fs.read`. The G1-1 record's rule list is therefore one rule more
  than the round needed — harmless, but the record's wording should say
  so, because a later reader copying that list would carry a dead rule.

## 4. Two options

### (a) Write the preparation into the runbook — documentation only

Add one subsection (after step 1's `init`, before the import's evidence
slot, or as a "Step 0" of its own) that states: a fresh workspace's
policy permits the CLI's own bookkeeping and nothing a round needs; the
round needs four allow rules, and here they are — `source.read` on the
material's key, `fs.write`, `artifact.write` and `fs.read` on
`output/**` — with the exact JSON block to place in the workspace's
policy file, and `doctor` as the verification (it already prints every
rule and the policy's digest).

* **Cost.** One document; no code, no witnesses to write beyond the
  runbook's own file, which already watches the twelve steps, the
  entry points and the failure paths.
* **What it preserves.** The posture `default_policy`'s docstring states —
  "granting access is an explicit, recorded act" — stays exactly as it
  is: the operator still writes the rules, deliberately, and the policy
  file (with its notes and digest) is the record of the act.
* **Risk.** The rules are hand-written JSON. A participant who edits the
  file wrong gets a policy that loads but grants the wrong thing, and
  nothing checks the block the runbook carries (the runbook witnesses
  check commands and routes, not pasted policy bytes). The block can
  drift from the policy the next pilot workspace is built from, so each
  new workspace repeats the edit — and each repeat is a fresh chance to
  widen a rule nobody reviewed.

### (b) A controlled profile — `labcairn init --profile pilot`

`init` gains a named, reviewed rule set: the same six rules the runbook
would paste, written once in the product, printed by `doctor`, and
recorded in the policy file the same way hand-written rules are.

* **Cost.** Product code: the rule set (a constant beside
  `DEFAULT_POLICY_RULES`), the `init` option, and — because a profile is
  a second place where permissions live — witnesses that hold it:
  1. the default is untouched: a workspace initialised without the
     option still loads `DEFAULT_POLICY_RULES` and still denies the four
     rows above (mutation: fold the profile's rules into the default,
     and this witness goes red);
  2. the profile grants exactly the enumerated capabilities on the
     enumerated roots — no catch-all, no capability outside the four,
     no root outside `source` for `source.read` and `output` for the
     rest (mutation: widen one pattern or add one capability, red);
  3. the written file carries the profile's rules and `doctor` prints
     them (mutation: write the default's rules under the profile's name,
     red).
* **What it preserves.** The default-deny posture is not weakened: the
  profile is an explicit opt-in at `init`, named on the command line,
  and its rules land in the same file, with the same notes and digest,
  as any hand-written grant. "Granting access is an explicit, recorded
  act" holds — the act is just performed by a reviewed constant instead
  of by a participant's typing.
* **Risk.** A profile is a reviewed set that can drift: a later edit
  that widens it is a widening nobody re-reviewed, unless witness 2 is
  written against the enumerated set (which is why it is listed). And a
  profile named `pilot` quietly becomes the default everyone reaches for,
  which is the one erosion the default-deny posture exists to prevent —
  the witnesses above are what keep that from being silent.

## 5. Recommendation

**(a), now; (b) as the follow-up if the pilot builds more than one
workspace.** The reason is the pilot's own state, not a preference for
documentation: the G1-1 walk found a second, independent blocker — no
public surface creates the round a human would work on
(`record_project`, `record_version`, `record_feedback` have no CLI
command and no API route) — so a human-run pilot does not stop at the
policy gap and get past it by editing a file; it stops earlier, at a
surface that does not exist. Spending product code on a profile while
the round-creation surface is missing spends the review budget on the
wrong half. Option (a) closes the gap the walk measured, keeps the
posture, and is reviewable as a document. When the round-creation
surface exists and the pilot's participants each build their own
workspace, (b) is the right shape — one reviewed rule set instead of N
hand edits — and its witnesses are the price of that.

**One correction travels with either option:** the G1-1 record's added
rule list carries an inert `artifact.read` rule (section 3). A reader
copying that list into a runbook or a profile should carry four rules,
not five.

## 6. Who decides what

* **The owner** decides between (a) and (b) — (b) is product code, and
  the repository's rule is that a change to `src/` is reviewed and merged
  before it lands; (a) is a document and can land with this review.
* **The owner** decides whether the inert-`artifact.read` correction is
  made to the G1-1 record's wording (a one-line edit to an acceptance
  record, no product change).
* **The pilot's advisor** decides, at trial time, whether the four
  rules are granted as written or narrowed — the runbook's step 1
  already makes the advisor the registration gate, and the same
  authority covers what the workspace is permitted to read.
* **Nobody** decides the default posture. `default_policy`'s
  "grants nothing" is the load-bearing half of the security argument
  (its docstring says so), and neither option touches it: (a) documents
  an explicit grant, (b) makes an explicit grant reviewable. What must
  not happen, under either option, is the profile's rules quietly
  becoming the default — that is the one decision this review can only
  warn about, which is why option (b) carries witness 1.

## 7. What this review did not do

Read-only: no product file was modified, no run was made, no workspace
was created, and the G1-1 walk's refusals are quoted from its record
rather than re-measured here. The capability-registry facts (section 3)
were read from the tree at `62955cf2`. The document witnesses named in
the task (no-Chinese, external-path ledger, runbook agreement) were run
against this tree after the record was written; their result is in the
session report.

## 8. Dated pointer — 2026-12-21: the defaults were widened

This record is kept as written; the paragraphs below say what has since
changed, because this review's own recommendation was that the rules
stay the operator's.

The default `init` policy now permits the round without Step 0. On
2026-12-21 the delivery branch carried: the output rules re-scoped so
`fs.read`, `fs.list` and `fs.write` cover the real output keys the round
writes (`revisions/<loop>/…`); an `artifact.write` rule scoped to the
output root; and a `source.read` rule whose reach the registry keeps to
source roots. A probe against `PermissionPolicy.from_rules(DEFAULT_POLICY_RULES)`
in the merged tree allows all four capabilities the round spends.

Two things this record says still hold. The deeper `default_policy()`
still grants nothing — the "grants nothing" docstring is untouched — and
what keeps `source.read` to source roots is the capability registry, not
the rule's scope. What changed is the stance on the CLI's own defaults:
where §4 recommended documentation-only and §6 said nobody decides the
default posture, the owner decided on 2026-12-21 that the default `init`
policy should carry the round's four rules, and the CLI witness that
asserted the default refused `source.read` was rewritten to assert it now
allows the read (`tests/test_cli.py::test_feedback_record_reads_the_comments_under_the_default_policy`).
A workspace `init` wrote before that date keeps its policy file and its
refusals; the runbook's Step 0 remains the way such a workspace is
prepared.
