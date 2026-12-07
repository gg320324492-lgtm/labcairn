# The rule memory, and the writing-skills template that has no record

**Kind:** measurement and record correction. **Date:** 2026-12-07.
**Tree:** `main` at `55782cac` plus this record's commit.
**What this is:** an inventory of the guidance-rule memory that four corpora
were distilled into, a correction to the count one earlier record carries, and
the provenance record the advisor's writing-skills template never had.

**The boundary this record obeys.** The material is the owner's unpublished
work and stays in the authorised area (`E:/labcairn-local/materials-library/`).
This record carries paths, digests, counts and ids — **no manuscript text and
no rule statement text**. A rule statement is paraphrased from the material,
so it is material: the rules are named here by id, kind and state only.

## 1. Where the material is, and what it became

`E:/labcairn-local/materials-library/` holds **230 document files** across four
corpora and one byte-identical duplicate. Its `README.md` maps each corpus to
the chain project it became:

| Corpus folder | Documents | Project | Versions | What it carries |
|---|---:|---|---:|---|
| `corpus-1-mn-bubbles/` | 20 | `proj-pilot-1` | 17 | the drinking-water paper: nine Chinese drafts, English versions, advisor comments and per-version revisions, two blind readings and the arbiter's resolutions |
| `corpus-2-recycling-4404737/` | 134 | `proj-pilot-2` | 3 | the MDPI submission: paper, reviewer responses, references, experimental plan, marked-up versions, data package, figures |
| `gxw-ozone-mnbs-2026-11/` | 46 | `proj-pilot-3` | 23 | 23 drafts, 208 tracked changes by one advisor, no comment anywhere |
| `corpus-3-oil-sludge-demulsification/` | 15 | `proj-pilot-4` | 12 | six drafts, five marked-up copies, 897 tracked changes, one English draft, three reply letters |
| `corpus-3-new/` | 15 | — | — | a byte-identical duplicate of the folder above (15/15 sha256), held once |

A second set of fingerprints — `material-batch-5`, `-6`, `-7` in
`E:/labcairn-local/batch-fingerprints.json` (10 / 8 / 20 files) — is the supply
record Phase 3's trial drew its sample from.

**The chain holds ten paper projects**, not four: `proj-pilot-1`..`4` plus
`proj-batch8-paper1`, `proj-batch9-water`, `proj-batch10-graph`,
`proj-batch11-p1`, `proj-batch11-p2` and `proj-pilot-002`, every one with the
subject pseudonym `the-owner` and a consent ref.

## 2. The rule memory, measured

Store: `E:/labcairn-local/pilot-ws/labcairn.db`.
Tables: `guidance_rules`, `guidance_rule_sources`, `guidance_rule_counterexamples`,
`guidance_checks`, `guidance_rule_checks`.

| | |
|---|---|
| distinct rules | **25** |
| state of each rule's latest version | **confirmed 25, candidate 0, disputed 0, withdrawn 0** |
| rules with a source row | **25 of 25** |
| source families | corpus-1 `iss-v0*` **8**; corpus-2 `iss-c2-*` **8**; revision-distilled `rv-*` **9** |
| confirmations by day (latest versions) | 2026-10-31 **8**; 2026-11-01 **8**; 2026-11-03 **8**; 2026-11-05 **1** |

**No rule's source row names the writing-skills template.** All 25 sources are
issue keys (`iss-*`) or revision keys (`rv-*`) minted from the corpora's own
comments and tracked changes. The template is an input to how the advisor's
hand was read, not a row in the chain.

**Older snapshots of the same memory** exist and agree, which is what makes the
drift below a drift and not a second store:

| Store | rule rows | confirmed |
|---|---:|---:|
| `pilot-ws/labcairn.db` (the live one) | 25 distinct | 25 |
| `rule-card/ws`, `batch8-graph/rehearsal.db`, `batch9-version/rehearsal.db` | 27 version rows | 25 |
| `archive/misc-202612/sow2-correction/*` (four snapshots) | 27 version rows | 24 |

## 3. The count that moved, and the rule that moved it

`LC-P2-11-pilot-4-distillation.md` §2 states:

> **What the rule memory holds now**: 24 confirmed rules across four projects
> (8 + 8 + 2 + 6) and one candidate …

That was true when it was written. The live store now holds **25 confirmed and
no candidate**. The difference is one rule, and it is exactly the candidate
that record names in its own table (row 5, `data_quality`, one case):

| | |
|---|---|
| rule id | `rule-fea4dea2b16b6759` |
| kind | `data_quality` |
| proposed | 2026-11-03T21:00:00Z, `proposed_by = operator_proposal` (the fourth pilot's sitting) |
| confirmed | **2026-11-05T08:49:37Z, `confirmed_by = owner`** |
| the only confirmation after 2026-11-04 | yes — measured over all 25 latest versions |

So the memory did what its state machine says it does: a candidate stood until
a person moved it, and the owner moved this one two days after the record was
written. **No record was updated, and no event was recorded anywhere in the
repository.** The older archive snapshots (24 confirmed) are that pre-move
state, kept as history.

**The correction.** The old record is not rewritten — it is a dated snapshot
and `docs/REPOSITORY-MAP.md` §4's rule is that a frozen verdict gets a dated
pointer, not an edit. It carries a dated note pointing here.

## 4. The writing-skills template, and why it has no record

Under `corpus-2-recycling-4404737/advisor-guidance/` the library holds the
group's own writing guidance next to the marked-up versions it explains:

| File | Bytes | sha256 |
|---|---:|---|
| `skills-template.json` | 21,173 | `93c34d9dcc15ad861976d7bb2561e27e56adffb8fa03c6186abdff5cdd54af34` |
| the group's minimal writing-skills template (`.docx`) | 43,297 | `75bb3c56cb7f675a8ee7762badb69392060cf474f32fc92a5a514e1fcfc98be0` |
| the group's general writing template (`.docx`) | 44,844 | `1751db84b351c776d13b4ab58dbf9da0b53ac7dd7cb5f9600f2f70f5a8a2f3a9` |

`skills-template.json` is the extraction: two templates of **136** and **140**
paragraphs, keyed `skills-template-minimal` and `writing-template-general`,
each naming its source `.docx`. The folder also holds five marked-up versions
by four different hands and a format specification — the same hands the
`advisor-hand-comparison.json` beside the library measures for edit shape.

**The repository names none of it.** A search for `skills-template`,
`skills template` over the tracked tree returns nothing; the only
near-mentions are one line in `docs/handoff/CURRENT.md` and the
`reading-input-corpus2.json` pointer in `second-corpus-absorption.md`. The
template's digest, its paragraph counts, its extraction and the rules it
informed are recorded nowhere.

**What can and cannot be claimed about its influence.** The rules were
distilled from comment and revision acts, and every one names such a source;
**none names the template**. So this record claims the template was present,
measured and extracted — not that any particular rule was derived from it.
That is the honest state, and it is the reason the template is recorded here
rather than in the rule table: a source row nothing can support would be an
invented provenance.

## 5. What was missing, stated as one sentence

**The material was ingested and learned from, and the rules were recorded —
but the record that ties a source document to the rules it informed did not
exist, and the count in the record was never re-measured after the memory
moved.** Two files carried rules; no file carried the template, and no file
said when the last rule was confirmed.

## 6. The measures that come out of it

They are written where the next session will read them rather than only here:

1. **`CLAUDE.md` — "Material and the rule memory".** Four rules: a count quoted
   from an external store names the store and the day it was measured and is
   re-measured before it is quoted again; every material batch enters with a
   pointer record; every distilled rule names its source; a template is
   recorded with its digest and what it informed, or marked untraced.
2. **`docs/plans/PHASE_4-execution-plan.md` §14.** The same measures as work
   items for Phase 4, so the plan carries them and not only the agent rules.
3. **This record** is the inventory the rules point at: store path, counts,
   per-rule ids, and the command to re-measure.

## 7. How to re-measure

Read-only, against the live store, and it prints no rule text:

```
sqlite3 -readonly E:/labcairn-local/pilot-ws/labcairn.db \
  "select state, count(*) from guidance_rules r
   where version = (select max(version) from guidance_rules x
                    where x.rule_id = r.rule_id)
   group by state;"
```

Per-family counts, source coverage and the confirmation dates in §2 came from
the same store on 2026-12-07 with the same read-only connection. The skills
template's digests in §4 were measured with `sha256sum` on the library copy.

**What this record does not do.** It does not verify that the 25 rules are
correct as standards — that is the advisor's reading, and the rule memory's own
state machine says a confirmed rule stands on a person's judgement. It does not
re-read the corpora, and it does not claim the template informed any rule.
