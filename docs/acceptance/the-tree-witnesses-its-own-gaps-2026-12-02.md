# The tree witnesses its own gaps — 2026-12-02

**Status:** the mechanism and its witnesses are in the tree. Nothing pushed; no
pull request; no CI run.
**Date:** 2026-12-02.
**What it adds:** `scripts/publish_gate_ledger.py` — a check that reads which
gates the tree's own record makes of a publish, and asks one action's record
which of them it ran.
**Witness:** `tests/test_scaffolding.py`, the four `test_the_gate_ledger_*`
arms.

## 1. The shape, measured

The incident record
`docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md`
ends section 5 with the sentence this record is about:

> **The tree is not short of rules. It is short of running them against the
> thing that is about to be published.**

The 2026-12-01 publish verified the exposure and the citations — both true —
and verified neither the tree's own witnesses nor a CI run. A second instance
of the same shape followed on 2026-12-02: `.github/remeasure_shards.py`
measured the tree it lived in (`REPO_ROOT = Path(__file__).resolve().parent.parent`)
instead of the tree it was named about, so a re-measurement run from a
worktree wrote a table naming the main tree's files with costs no runner had
produced for them. In both cases the rule existed, the measuring tool existed,
and nothing asked the action whether it had run them.

**The gap is not one missing rule; it is a missing question.** So this record
does not add a fifth remedy to the incident record's list. It adds the check
that asks the list.

## 2. What the check is, and what it is not

`scripts/publish_gate_ledger.py` takes two things:

* **the action's record** — what `scripts/verify_publish.py --json` already
  writes, so the action needs no new ceremony to be judged;
* **the tree it was about** — `--tree`, defaulting to the repository the
  script lives in, and **every demand and every verdict name read from that
  tree, never from here**.

It prints, gate by gate:

* the demands the tree's own incident record makes of a publish, **read out
  of `docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md`
  section 5** — a fifth remedy added there is a fifth demand here, with no
  edit to this file;
* which verdict in that tree's own `scripts/verify_publish.py` measures each
  demand — **read out of the tool** (`judge()`, `_judge_witnesses()`,
  `_judge_coverage()`), so a verdict added there is a gate here;
* whether the action's record carries that verdict's evidence, with the
  demand's anchor (`file:line`) so a reader can check the source.

**What it is not.** It is not a gate that every commit runs everything. An
action that publishes nothing — a documentation edit, a lint-only change —
produces no candidate, and the tool says `NOT A PUBLISH` and exits zero. **The
boundary is in the tool, not in the reader's discipline**: a check that turns
red on every commit that is not a publish is a check nobody reads, which is
the tree's own rule about a check that is always red.

## 3. Why this shape and not a hand-maintained list

A hand-maintained list of "gates a publish must pass" is the claim this
repository's rules say is not held: *a property that is stated and not watched
is not held*. So the demands are **read from the tree's own incident record**
and the verdict names are **read from the tree's own publish tool**. Two
edits make the check stale loudly rather than silently:

* a fifth remedy added to section 5 becomes a fifth demand with no edit here;
* a verdict renamed in `verify_publish.py` turns every demand resting on it
  into a `NOT RUN` with the reason, rather than a covered gate.

The one judgement that stays in the file is the small `MEASURES` table — which
demand rests on which verdict — because that is a mapping between two
documents, not a claim about the tree. Every entry is checked at runtime: the
verdict must exist in the named tree, or the demand is reported as having no
measuring verdict rather than being silently covered.

**"A pick that is checked for what it carries" rests on no publish-time
verdict, on purpose.** The R9 clobber witness watches that in CI; the publish
tool measures neither it nor the pick that carries it. The tool reports that
demand as stated-and-unwatched — which is the finding this record exists to
make, not a hole in the table.

## 4. The witnesses, and what the mutations showed

`tests/test_scaffolding.py` carries the four arms (the file is already sharded
on both platforms and registered in `tests/evaluation/manifest.py`, so the
witness needs no shard edit). Each arm fails when the property it holds is
broken; each was checked by mutation, not by reading:

| witness | what it holds | the mutation that kills it |
|---|---|---|
| `reads_the_demands_from_the_named_tree` | the demands are read from `--tree`, not from the tool's own tree | the tool ignoring `--tree` and measuring its own repository — **killed** |
| `reports_a_demand_nothing_measures` | a demand no verdict measures is reported as uncovered, not covered | a demand with no measuring verdict counted as run — **killed** |
| `says_when_the_action_ran_a_demand` | a ran gate is reported with its anchor, so a reader can check the source | the anchor dropped from the report — **killed**; the verdicts read as tuples instead of dicts — **killed** |
| `refuses_a_record_that_is_not_a_publish` | an action that publishes nothing is not judged as a failed publish | a record with no candidate judged as a publish — **killed** |

**The stub tree is the discriminator in the first arm.** It carries a fifth
remedy the real tree does not, so a tool that measures the tree it lives in
reports the stub's fifth demand as absent — red — while a tool that measures
the named tree reports it — green. That is the 2026-12-02 defect, made
observable.

## 5. Measurements taken

* **The tool against the real record** — `verify_publish.py --json` run against
  HEAD (`a7c51255`), the candidate built the way the publish builds it: **4
  demands read, 3 ran, 1 uncovered** ("A pick that is checked for what it
  carries"), exit 1. The anchors it printed were checked against the incident
  record: `172`, `178`, `184`, `193` — file-absolute, so a reader can open the
  line. **The uncovered one is the finding this record exists to make**: the
  R9 clobber demand is stated in section 5 and no publish-time verdict
  measures it.
* **The real record caught a bug the fixtures did not.** The first version of
  the tool read the record's verdicts as tuples; `--json` emits dicts
  (`{"name", "passed", "detail"}`), so over the real record every demand
  reported `NOT RUN` while the fixtures — built out of tuples — stayed green.
  The fixtures now carry the real shape, and the mutation that reintroduces
  the tuple-only reading is killed by
  `test_the_gate_ledger_says_when_the_action_ran_a_demand`. **A check that has
  only ever seen its own fixture is a check that has not been measured.**
* **The tool against a record carrying no verdict:** all four demands
  `NOT RUN`, exit 1 — the shape the 2026-12-01 publish would have been caught
  by, had anything asked.
* **The tool against a record with no candidate:** `NOT A PUBLISH`, exit 0 —
  the boundary, in the tool.

## 5b. The witnesses were lost once, and what that taught

On 2026-12-02 a parallel window ran `git reset --hard origin/main` in the
shared checkout while this work was still uncommitted; the four witnesses in
`tests/test_scaffolding.py` were carried only in the working tree and went with
it, while the untracked tool and record survived. **The check that asks
whether an action ran its gates had itself gone unwitnessed** — one more
instance of the shape it watches, this time inside the working process rather
than in a publish.

So this work is carried on its own branch (`feature/publish-gate-ledger`,
built off `origin/main`), committed before it is offered for merge, and the
record names that. **A change that lives only in a shared working tree is a
change another window's reset can take**, and the tree's own rule about a
property stated and not watched applies to the work of building the property
as much as to the property.

## 6. What this does not close

* **It does not run the gates.** It asks whether an action ran them; the
  running is `verify_publish.py`'s sixth and seventh verdicts, which another
  window carried. If those verdicts are removed, this tool reports every
  demand as resting on a verdict that no longer exists — loudly.
* **It is not wired into CI.** It speaks about an action's record, and no
  workflow produces one on every push; wiring it would turn every push into
  a judged publish, which is the always-red check the boundary exists to
  avoid. The owner decides when a publish measurement becomes a required
  step.
* **The `MEASURES` table is the one hand-maintained judgement.** It is small
  because it has to be, and it is checked at runtime, so it cannot silently
  cover a demand whose verdict went away.
