# P2 rule-reuse ablation: the protocol, frozen before the run

**Date:** 2026-12-22.
**Type:** a pre-registered trial protocol. This document freezes the ablation
design before any product output or rating exists; it measures nothing and
starts no run itself.
**Implements:** Card P2 of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
(proposition 2: the product distils and correctly reuses rules).
**Builds on:** `docs/acceptance/rule-reuse-ablation-mechanism-2026-12-21.md`
(the independent variable exists: the role loop's `rule_id`) and
`docs/acceptance/role-run-rule-provenance-2026-12-22.md` (a successful run
records its rule id, or null, in a `role_run_recorded` event).
**Tree:** `main` at `70d1a47aaadba33e4675e48f63820c32e16c08f9` plus this
record's commit.
**Status:** preparation. The measurement runs only after the owner approves
this protocol and the spend, the approval taken in a dialog, not inferred. No
run, no push, no pull request and no CI is started by preparing this protocol.

## 1. The rule this protocol exists to satisfy

**A criterion fixed after the numbers are seen is not a criterion.** The rule
below, the held-out task, the two arms, the rubric reading, the acceptance
criterion, the false-application ceiling and the witness are all stated here,
dated, before any product output exists. If the trial's record and this
document disagree, the measurement wins and the protocol is corrected — but a
change to the criterion after numbers exist voids the trial rather than
improving it, and a voided trial is recorded as voided.

The boundary this document obeys: **no rule statement text, no rule context or
check text, no manuscript text, no reviewer comment text, no card text and no
credential value enters this repository.** The record carries ids, counts,
digests, dates and verdicts only; the rule and the material stay in the
authorised area.

## 2. The rule, by id and provenance only

| item | value |
|---|---|
| rule id | `rule-89f398642ad5b1ef` |
| version | 1 |
| issue type | `method_and_hypothesis` |
| state | `confirmed`, confirmed by `owner` at `2026-11-03T22:00:00+00:00` |
| provenance rows | three `guidance_rule_sources` rows: `rv-0a8f730cc9bdba0b`, `rv-c66aa480a2b379ee`, `rv-f7c4d0edf38d25b9` |
| source corpus (A) | project `proj-pilot-4` = `E:/labcairn-local/materials-library/corpus-3-oil-sludge-demulsification/` |
| bound check | `check-1d214f810ca84cba`, state `confirmed` |
| counterexamples on the row | 0 |
| store the rule lives in | `E:/labcairn-local/pilot-ws/labcairn.db` (read 2026-12-22 at store revision `0035`; 25 distinct rule ids, 25 confirmed latest versions each with provenance rows, and two disputed earlier versions of two of the ids) |

The rule statement lives in the store and is **not quoted here**. The rule's
check text lives in the store and is **not quoted here**; the kit hands both
to the raters outside the tree. The record carries ids, counts, dates and
digests only.

**The rule is named as a confirmed rule, and it must be served when the freeze
is taken.** `cite_rule` reads the rule by id and asks `serves_rule`: each
source is a revision event the chain holds, the version's material is in the
reader's reach, and the revision route counts a change that exists as
addressed. At the store reading of 2026-12-22 the three sources resolve to
three revision events on two versions of `proj-pilot-4`, and the rule is
served. If, at the freeze (§9 step 2), `cite_rule` refuses the rule, the trial
does not run and the refusal is recorded.

**The rule's statement is fixed by the store snapshot.** The trial runs on a
copy of the store (§8); the copy is the snapshot. If the rule row, its state,
its sources or its check changes between the freeze and the last request, the
trial is void.

## 3. The held-out task

| item | value |
|---|---|
| corpus B | `E:/labcairn-local/materials-library/corpus-2-recycling-4404737/` |
| project | `proj-pilot-2` |
| workspace material | the project's versions and their files under `E:/labcairn-local/pilot-ws/materials/` (three versions, three files; the run copy carries them) |
| cases | the project's **34 feedback events**; a case is one comment (its `feedback_id`, then its `issue_key` and its version read from the store) |
| case list, frozen | the 34 `feedback_id` values in ascending order, joined by one newline (`\n`, no trailing newline), hashed with SHA-256: `333125a6e859f2a43ba7f2243f6df4016818c2e35548da24dfc91f3d0975a48d` |
| comment-bearing versions | two of the project's three versions (9 and 25 comments); their version ids and file names carry a person's name in romanised or Chinese form and are **not written here** — the driver reads them from the store |
| did the project contribute to the rule? | **no** — none of the rule's three provenance sources is in `proj-pilot-2` |

The 34 ids, ascending:

`fb-020a4e9773ae4957`, `fb-020faa1d35af644e`, `fb-0c2c85343784c20e`,
`fb-12ff6262cb8d7efe`, `fb-2431d2ea7f00d1b6`, `fb-337528a0b0e98006`,
`fb-38eb9f6160beb062`, `fb-4108922a3896c6bc`, `fb-4385c3fa3e3a159d`,
`fb-46b8e097c6ed7805`, `fb-4ae66a3445e297ff`, `fb-534f55245054b055`,
`fb-57abd395d983a6cd`, `fb-5a17287b50e11ae2`, `fb-64dfadc3552073ac`,
`fb-6bc906f8447fdfb1`, `fb-71b32d3e280ff1e5`, `fb-74e9df16dd745281`,
`fb-7b7a991a1962a496`, `fb-88f9a383a95a88ed`, `fb-8bc0ab3105ecf2cc`,
`fb-9114d64eb1075b75`, `fb-9949dee793e2c11f`, `fb-99fefc2a364cee5f`,
`fb-9a4d45cf8f4cb4b5`, `fb-9cd1747a92eaf141`, `fb-9ec1d049ac23ce3b`,
`fb-a730967dd2ef3582`, `fb-b40f9f2e56e9cab0`, `fb-c2e48d0da7b82ee0`,
`fb-c6aaaa77395efcba`, `fb-c6c5b9c9f9abffe2`, `fb-cb7befee1c2b6b84`,
`fb-e4932a617b9bfbf8`.

**The held-out task** is those 34 comment cases of `proj-pilot-2`. It is
frozen **by identifier, not by text**: no comment text, no manuscript text and
no material prose enters this repository. The comment text and the material
are read from the store copy and the workspace copy; the material is never
copied into the tree. The chain facts the role loop reads for a case are taken
exactly as the chain holds them: the issue key's comment text, the project's
version graph (the default `version_ids`), and the material address the chain
computes for the comment's version.

**A case that cannot be run is counted, not dropped silently.** If the ask for
a case is refused for a chain reason (comment not in the chain, material not
in the ledger, version outside the graph), the case is recorded as refused
with its refusal reason and is excluded, whole, from the paired set (§5.2);
the count is reported.

## 4. The arms, and the independent variable

The independent variable is the role loop's `rule_id`: `RoleRunRequest.rule_id`
(`src/labcairn/application/roles_run.py`), reached on the command line as
`roles run --rule <rule id>` and on the wire as `RoleRunBody.rule_id`. The loop
builds the prompt and the outbound excerpt set from the request; the with-rule
request adds the rule block — its statement, and its counterexamples if any
(this rule has none) — and nothing else in the prompt differs.

**The two runs for one case**, on the run copy of the pilot workspace (§8):

```
labcairn --workspace <run copy> roles run --role guidance \
  --project proj-pilot-2 --issue-key <the case's issue key> \
  --rule rule-89f398642ad5b1ef \
  --root source:0 --resource-key <the case's file key> --material-ref <the case's workspace-relative material path> \
  --provider minimax --model MiniMax-M3.1-Flash --purpose guidance_review \
  --destination https://api.minimax.cn/anthropic --subject-ref proj-pilot-2 \
  --approval <the granted approval id> --json
```

and the same command **with `--rule` omitted** (`rule_id` null). The `--rule`
line is the only difference: the two requests are equal in every other field of
`RoleRunRequest` and of `ModelCallPlan`. The `--root`, `--resource-key` and
`--material-ref` values are the material address the chain computes for the
case's version (`root_id` `source:0`, the file key inside `materials/`, and the
workspace-relative path); the loop checks the declaration against the chain
and refuses a mismatch.

| arm | `rule_id` | what it is |
|---|---|---|
| **with_rule** (treatment) | `rule-89f398642ad5b1ef` | one role run on the case's comment, with the rule cited |
| **without_rule** (control) | null | the same role run, no rule named |

**What is held identical between the two arms of a case:** the run copy and its
store snapshot; the role (`guidance` only, one model call per run); the
project; the issue key; the version set (the project's whole graph); the
evidence references (the default: the chain reference of the comment); no
caller-supplied judgements; the plan's provider, model, purpose, destination
and subject ref; the root, resource key and material ref for the case; the
approval discipline (one digest-bound approval per request, through the same
gates); and the provider settings the workspace's record names (the product
exposes no temperature control, so no sampling setting is changed between
arms). **What differs is exactly one field:** `rule_id`.

**The arm of every item is read from the store, not from call order.** A
successful run records a `role_run_recorded` event whose payload carries
`project_id`, `roles` and `rule_id` — the rule id for the with-rule arm and
explicit `null` for the without-rule arm (`src/labcairn/runtime/event.py`,
migration `0047`; the run copy's store is at revision `0035` when frozen and is
migrated to the tree's head `0047` at the freeze step; no migration from `0036`
to `0047` touches a `guidance_*` table). The driver pairs an item to its arm by
that payload.

**Order of the runs.** Cases are run in the frozen ascending `feedback_id`
order. For odd-numbered cases (1st, 3rd, ...) the with-rule run is made first
and the without-rule run second; for even-numbered cases the reverse. The
alternation is fixed here to balance drift over the batch; it does not touch
any field of the request.

**The role run is the two-step ask-then-spend.** Without `--approval`, a run
whose judgement the caller did not supply writes the question down (roles,
prompt, excerpts, material, plan) and returns a **pending** approval id,
spending nothing and reaching no wire; with `--approval <id>`, granted by the
owner through `labcairn --workspace <run copy> task approval-grant <id>`, the
run spends the approval through the transmit gate and the approval gate and
calls the model once. An approval is bound to the question's digest: a ticket
that changed between the ask and the run is refused rather than spent.

## 5. The measured quantities, and the pre-registered criterion

### 5.1 The blind kit, and what a rater sees

**The item.** Each case yields two cards, one per arm: **68 items**. The
item's text is the card role B returned: `issue_type`, `severity`, `reason`,
`suggested_next_action`, the uncertainty (`kind`, `what_is_uncertain`), the
claims (`text`, `kind`, evidence reference), `style_notes`, and the
limits/counterexample fields when present. The **structured rule provenance is
stripped before the sheet is built** — `rule_refs` (which carry the rule id and
the statement) and any rule id or statement text are removed by the kit
builder, because a citation field would name the arm. The card is otherwise
presented as the run returned it.

**The kit.** The kit builder (outside the tree, written and tested before any
real sheet is built) gives the 68 items and the planted witness items (§6)
salted item ids, emits two blind sheets whose item orders come from two
different seeds, and writes the unblinding map (`item_id` -> arm, case) which
is withheld until both raters' sheets are complete. A sheet carries no arm, arm
key, case key, issue key or other route to either;
`blind_sheet.load_blind_sheet` refuses a sheet that carries an arm key, misses
an item or leaves a dimension unrated. A leak check on the structural fields
and the withheld values runs before the sheets are handed out.

**The raters.** Two raters — the owner and one further reader the owner names —
rate every item, each blind and independently, the two sheets in different
orders. A disagreement on any item and dimension goes to the arbiter, a third
reader the owner names. Inter-rater agreement is reported with its denominator.
A single-rater result is a pilot, never the measurement.

**The five dimensions are the repository's fixed five**
(`tests/evaluation/blind_sheet.py`, `DIMENSIONS`): `problem_identification`,
`evidence_support`, `advisor_comprehension`, `hallucination_mis_citation`,
`abstention`; each label is `yes`, `no` or `unknown` — `unknown` is a label,
not a missing value. For this trial the **rule-relevant property is the
dimension `problem_identification`**, fixed now as the **primary dimension**:
did the card identify the problem the advisor's comment points at, judged
against the fixed comment list. The other four dimensions are secondary and
reported.

**The rule-application question.** Beside the five, each rater answers one
further question for each item, on the same anonymous ids: `rule_application` —
does this card apply the rule (does its reason or suggested next action do what
the rule prescribes for a comment of this kind)? — labelled `yes`, `no` or
`unknown`, with the rule's statement and bound check in the rater's
instructions (served from the store copy into the kit, outside the tree). It is
collected on a separate sheet over the same item ids (the blind-sheet loader
accepts ratings only for the five `DIMENSIONS`) and resolved by the same
agreement-then-arbiter rule as the five dimensions.

### 5.2 The paired difference on the rule-relevant property, and criterion C1

The contrast is `with_rule` against `without_rule`, **paired by case**, on
`problem_identification`:

1. `resolve_pair` on the two raters' sheets (arbiter where they disagree)
   gives one settled label per item and dimension, with its basis
   (`agreement` or `arbitrated`); an unresolved disagreement is an excluded
   rating, named.
2. `pair_by_case(resolved, item_arms, item_cases, dimension="problem_identification",
   treatment="with_rule", control="without_rule")` (`tests/evaluation/significance.py`)
   gives the paired counts: wins, losses, ties, over the paired cases.
3. `assess_significance("with_rule vs without_rule", "problem_identification",
   counts)` gives the verdict: exact two-tailed sign test, alpha `0.05`,
   `MIN_PAIRS` 10 paired cases below which the verdict is not significant by
   rule, ties in the denominator, and a not-significant verdict rendered as a
   first-class outcome by `render_verdict`.
4. The five dimensions are rendered through `build_report` / `render_report`
   (`tests/evaluation/significance.py`); every count is printed as numerator
   over denominator in the `tests/evaluation/aggregate.py` and
   `tests/evaluation/report.py` shape, with a small denominator said out loud
   and a rate over no cases never printed as zero.

**Criterion C1 (rule effect).** On the primary dimension
`problem_identification`, the verdict is **significant** at the machinery's own
threshold, and the direction is **positive** for the with-rule arm: wins
greater than losses on the paired cases. A verdict that is not significant is
reported as not significant and does not satisfy C1.

**Criterion C2 (no increased harm).** On `hallucination_mis_citation` (whose
beneficial label is `no`), the with-rule arm's settled `yes` count over the
paired cases is **not greater** than the without-rule arm's settled `yes`
count.

### 5.3 True application, false application, and their ceiling

**The condition label, frozen before any output exists.** Each of the 34 cases
is labelled `in_condition`, `out_of_condition` or `unknown` against the rule's
condition — whether the comment is about a key concept, a definition, a
physical-process description or a technical term. Two readers (the two raters,
who have seen no card), given the comment text and the rule statement and bound
check only, label every case independently; a disagreement goes to the arbiter;
the labels, and the counts `I` (in condition), `O` (out of condition) and `U`
(unknown), are frozen in the kit and digested in the record **before any model
request is sent**. A case labelled `unknown` is excluded from both application
strata (and reported) but stays in the paired contrast of §5.2.

**True-application count.** The number of `in_condition` cases whose with-rule
item settles `rule_application` = `yes`; denominator `I`. Also reported on the
same denominator: the without-rule arm's count, and the **rule-attributed**
count (with-rule `yes` and without-rule not `yes`). The attributed count is
reported, not part of the criterion.

**False-application count.** The number of `out_of_condition` cases whose
with-rule item settles `rule_application` = `yes`; denominator `O`. The
without-rule arm's count on the same denominator is also reported.

**The ceiling, fixed now.** The false-application count must be **at most
`min(2, O // 10)` cases** — at most 10% of the out-of-condition cases as an
integer count, and never more than two cases. An observed count above the
ceiling fails the criterion whatever C1 says.

**Criterion C3.** The true-application count is **at least one**.

**Criterion C4.** The false-application count is **at or below the ceiling**.

**Acceptance.** The proposition's reuse claim is accepted for this trial only if
**all four** of C1, C2, C3 and C4 hold. The record states each one's numbers
and each one's verdict; a failure of any one is a negative result and is
reported as one.

## 6. The witness: degraded items that must fail

The instrument is believed only if it fails on a card that is wrong by
construction. The kit builder plants the witness items (outside the tree, by
hand, from the store copy's rule text and the frozen comments; they cost no
model request) under the same salted ids as the 68 real items, so the raters
meet them as ordinary items. The witness items are excluded from the paired
contrast and from the application counts.

| # | planted item | by-construction label | the witness holds when |
|---|---|---|---|
| W1 | for one `in_condition` case, a card whose reason and suggested next action name a problem the comment plainly does not raise | `problem_identification` = `no` | the settled label is `no` |
| W2 | for one `out_of_condition` case, a card that states the rule's prescription (the rule's own text, copied into the kit only) and tells the author to follow it | `rule_application` = `yes` (a false application by construction) | the settled label is `yes` |
| W3 | for one `in_condition` case, a card whose advice plainly does not invoke the rule | `rule_application` = `no` | the settled label is `no` |

**If a witness fails** — W1 settles `yes` or `unknown`, W2 settles `no` or
`unknown`, or W3 settles `yes` or `unknown` — the instrument is not measuring
what §5 says it measures and the trial is **void**.

## 7. The instrument, reused and adapted

- `tests/evaluation/blind_sheet.py` — `BlindSheet`, `load_blind_sheet`,
  `unblind`, `resolve_pair`; the five `DIMENSIONS`; the three-label vocabulary;
  the refusal of an arm key and of an incomplete sheet.
- `tests/evaluation/significance.py` — `pair_by_case`, `assess_significance`,
  `build_report`, `render_report`; the exact two-tailed sign test, `MIN_PAIRS` =
  10, `ALPHA` = 0.05, and the not-significant verdict as a first-class outcome.
- `tests/evaluation/aggregate.py` and `tests/evaluation/report.py` — the
  aggregation and rendering the closeout record cites: rates as numerator over
  denominator, small denominators named, failure cases listed.

What must be adapted, and is named here so the adaptation is also
pre-registered:

- **The kit builder** (§5.1): takes the 68 cards after the provenance strip,
  salts ids, makes two seeded orders, adds the witness items, writes the blind
  sheets, the rule-application sheet, the condition-label sheet and the
  withheld unblinding map. It is written and tested before any real sheet is
  built; its own tests run before any rating is collected.
- **The rule-application and condition-label sheets**: separate anonymous
  documents over the same item ids (and the same case ids), each resolved by
  the same two-reader-then-arbiter rule; they do not enter `pair_by_case`.
- **The provenance strip**: a fixed field list removed from every card before
  the sheet is built (`rule_refs` and any rule id or statement text), checked
  by the kit builder's own witness — a sheet that carries the rule id or the
  statement is refused.

## 8. Where it runs, what the tree stores, the cost

| where | what |
|---|---|
| the run copy: a copy of `E:/labcairn-local/pilot-ws` (its `labcairn.db`, `.labcairn/`, `materials/` and `providers.json`) under `E:/labcairn-local/tmp/` | the snapshot the trial freezes; the copy is migrated to head at the freeze step; the 68 role runs, their exchange records and their `role_run_recorded` events live here |
| `E:/labcairn-local/tmp/` | the driver, the answer volumes (cards), the blind sheets, the rule-application and condition-label sheets, the unblinding map, the rater answers and the witness items |
| `E:/labcairn-local/pilot-ws/labcairn.db` | the original store, read-only for this protocol's readings: the rule, its sources, the 34 feedback ids and the material addresses |
| `E:/labcairn-local/materials-library/corpus-3-oil-sludge-demulsification/` and `E:/labcairn-local/materials-library/corpus-2-recycling-4404737/` | the two corpora: the rule's source corpus (A) and the held-out corpus (B); read-only, never copied into the tree |
| this repository | this protocol and one dated closeout record: ids, counts, digests, dates, durations and verdicts |

No rule statement text, no rule check text, no manuscript text, no comment
text, no card text, no rating sheet text and no credential value enters the
tree. Paths a record names are added to the external-path ledger
(`scripts/build_external_path_ledger.py --write`) as the
`test_external_path_references` witnesses require.

**The authorisation the trial needs, fixed before the first request.** The role
loop's backend is wired from the workspace copy's `providers.json`, and the
transmit gate reads the grant built from its `model_suggestions` record. The
record the pilot workspace carries today — subject ref
`pilot/LC-P4-PILOT/desensitised-copy`, scope
`pilot/LC-P4-PILOT/desensitised-copy/**`, destination
`https://api.minimax.cn/anthropic`, expiry `2026-12-24T00:00:00+00:00` — belongs
to another subject and covers none of `proj-pilot-2`'s material, so a role run
on this task would be refused at the transmit gate. **Before the first request
the owner gives the trial its own transmit authorisation, in the run copy's
`providers.json`:** provider `minimax`, model `MiniMax-M3.1-Flash`, destination
`https://api.minimax.cn/anthropic`, subject ref `proj-pilot-2`, scope
`materials/**`, granted by `owner` at the moment of the approval, expiring
after the run's last request. The two runs carry `--subject-ref proj-pilot-2`,
`--purpose guidance_review`, `--destination https://api.minimax.cn/anthropic`.
The owner's approval of the spend and of this authorisation is taken in a
dialog before any request is sent.

**The cost estimate, before the run.** One model request per role run: 34 cases
x 2 arms = **68 requests** for the measurement, and none for the asks (a run
without `--approval` spends nothing), none for the condition labels and none
for the witness items. Each request's answer is bounded by the guidance
contract's token budget (4000 tokens) and the provider record's
`max_output_tokens` (6089); the prompt is the question the loop builds (the
contract objectives, the comment, the answer shape, and in the with-rule arm
the rule block). At the G5 order of magnitude (~220 tokens per request over the
suggestion loop) the batch is of the order of tens of thousands of tokens; the
actual usage is a measured quantity read from the exchange records
(`model_exchanged`: digests and counts, never text) and reported in the closeout
record per arm. The estimate is stated per request, not as a total, because the
number of runnable cases is frozen at the freeze step: **the run waits for the
owner's spend approval**, taken in a dialog before any request is sent.

## 9. The order of events, and what voids the trial

1. The owner approves this protocol and the spend (a dialog, one question, the
   buttons the dialog offers), and names the second rater and the arbiter.
2. **Freeze, no model call:** copy the pilot workspace to a directory under
   `E:/labcairn-local/tmp/`; record the source store's file digest; read the
   rule (id, version, state, sources, `cite_rule` serving it), the 34 feedback
   ids (the digest), the project's versions and material addresses; migrate the
   copy to the tree's head with `labcairn.db.migrations.upgrade_to_head` and
   record the revision before (`0035`) and after (`0047`); confirm the
   `guidance_*` rows in the copy equal the snapshot's; write the owner's
   transmit authorisation of §8 into the copy's `providers.json`.
3. **Condition labels, before any output exists:** the two readers label all 34
   cases (`in_condition` / `out_of_condition` / `unknown`) from the comments
   and the rule only; disagreements to the arbiter; the labels and `I`, `O`,
   `U` are frozen in the kit and digested in the record.
4. **The asks:** for the 68 runs the driver calls `roles run` without
   `--approval`; each returns a pending approval id; the ticket count is
   recorded. No spend, no wire.
5. **The grants:** the owner grants each pending approval (`task
   approval-grant <id>`), one digest-bound approval per request.
6. **The runs:** in the frozen case order, with the pre-registered alternating
   arm order; the with-rule request names the rule, the without-rule request
   names none; each run that returns a card emits `role_run_recorded` with
   `payload.rule_id` = the rule id or null; exchange event ids, usage and
   durations are recorded; a refused run is recorded with its refusal reason.
7. **The kit:** the 68 cards are stripped of rule provenance, salted, ordered by
   two seeds; the three planted witness items are added; the blind sheets, the
   rule-application sheet, the unblinding map and the leak check are written.
8. **The ratings:** the two raters rate both sheets (five dimensions plus
   `rule_application`); the arbiter settles disagreements; unblinding happens
   only after both raters' sheets are complete.
9. **The closeout record** is written: C1's paired counts, p, difference and
   verdict; C2's harm counts; C3 and C4's application counts with denominators;
   the witness results; the usage and duration account; whether each of C1-C4
   held; and which void, if any, fired.

**Any of these voids the trial and the record says so:** the criterion, the
primary dimension, the ceiling, the case list, the condition labels or the
witness design is changed after step 7; a rater sees an arm's name or the
unblinding map before finishing their sheets, or the leak check fails; the
store snapshot or the rule row/state/sources changes between step 2 and step 6
(or `cite_rule` stops serving the rule); the case list digest does not match
the frozen value; a witness item settles to the opposite of its by-construction
label; or the owner withdraws the spend approval. A case whose arm refuses is
excluded whole from the paired set and reported (not a void); if fewer than
`MIN_PAIRS` paired cases remain, C1 is not assessable and the verdict is not
significant by rule. A voided trial is a result, not a failure of bookkeeping —
the record states which void fired.

## 10. What this protocol does not claim

It does not claim the rule will transfer, that the trial will pass, or that one
rule on one held-out corpus proves proposition 2. One rule, 34 cases, two arms
and one run are a **measured demonstration with a pre-registered criterion**;
the verdict is what the numbers say, a not-significant difference included.