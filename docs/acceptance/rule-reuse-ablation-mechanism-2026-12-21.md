# Rule-reuse ablation: can a rule statement reach a model's prompt?

**Kind:** measurement and record. **Date:** 2026-12-21.
**Tree:** `main` at `6a98990edfd5b7decacbd10717bfd6ee63c19d5d` plus this record's
commit.
**What this is:** a read-only determination of whether Card P2 in
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md` — a
rule-reuse ablation in which the product runs twice on a held-out task under
identical settings except one confirmed rule's presence — has an independent
variable today, and which of the three cases in that card holds. It changes
no product code and adds no test.

**Boundary this record obeys.** No manuscript text and no rule `statement`,
`context`, `example` or `scope` text is quoted anywhere. The store is opened
read-only (`mode=ro`). Only counts, ids and line references appear.

## 1. Answer: case (c) holds

Of the three cases the card names:

- **(a) no path sends or displays a rule statement** — does not hold.
- **(b) a path displays one to a human but never to a model** — true of
  several human surfaces, but not the whole answer.
- **(c) a path puts a rule statement in a model's prompt** — **holds.** The
  role loop does this when a request names a rule id.

The three lines that decide it, in
`src/labcairn/application/roles_run.py`:

1. `the_role_run_question` builds the rule citation and the prompt from the
   request (`roles_run.py:508-509`):
   `rule_citation = _the_rule(context, request)` then
   `prompt = _the_prompt(request, contracts, chain, rule_citation)`.
2. `_the_prompt` writes the rule's statement and its counterexamples into the
   prompt (`roles_run.py:1201-1205`), and `_the_excerpts` adds the same text
   to the outbound excerpt set (`roles_run.py:1166-1167`).
3. `_run_role_run` passes `ticket.prompt` to the provider call
   (`invocation = asked(ticket.prompt)` at `roles_run.py:751`) inside
   `request_model(...)` (`roles_run.py:755-768`).

The rule id enters through `RoleRunRequest.rule_id`
(`roles_run.py:197`). `_the_rule` returns `None` when the request names no
rule (`roles_run.py:1150-1151`) and otherwise reads the rule through
`cite_rule(context, rule_id=request.rule_id)` (`roles_run.py:1152-1154`),
which returns the rule's statement at `roles/guidance.py:412` and its
counterexamples at `roles/guidance.py:413`.

**This path does not pass through `search_rules`.** That is why a reading
taken from `search_rules` callers (which are only
`src/labcairn/application/trajectory.py:962` and
`src/labcairn/roles/critique.py:200`) and from `desensitised_prompt` missed
it: the role loop reads a rule by id through `cite_rule`, not by search.

The path is tested. `tests/test_roles_run.py:583-587` asserts that the rule's
statement and counterexample are in `ticket.prompt` and in `ticket.excerpts`.

**The independent variable therefore exists.** The same role-run request made
twice — once with `rule_id` named and once without — differs in exactly the
presence of the rule block (statement plus counterexamples) in the prompt and
excerpts, with the rest of the request unchanged.

## 2. Every path traced

`SENT` means the statement text is in a model request body. `DISPLAYED`
means a human or a caller receives it outside a model prompt. `CITED` means
it appears in product output but is not sent in a prompt. `ABSENT` means the
surface does not read `guidance_rules` at all.

| Surface | Statement | Deciding lines |
|---|---|---|
| Role-loop model prompt (`labcairn roles run`, `POST /roles/run`, `POST /roles/run-questions`) | **SENT**, with counterexamples, when `rule_id` is named | `roles_run.py:197`, `508-509`, `750-751`, `755-768`, `1150-1154`, `1166-1167`, `1201-1205`; CLI `--rule` at `cli/commands.py:3864-3867`, passed as `rule_id=rule` at `cli/commands.py:3997`; API field `RoleRunBody.rule_id` at `api/contracts.py:881`, routes at `api/routes.py:3063` and `api/routes.py:3093`; `cite_rule` at `roles/guidance.py:374-418` (statement at `412`) |
| Role-loop ticket and approval surface (human) | **DISPLAYED**; the ticket wire carries the prompt and excerpts so a grantor reads what will leave | `roles_run.py:1683`, `1709-1710`; result card carries `rule_refs` at `roles_run.py:1445` and on the wire at `roles_run.py:1718-1721`, `1769` |
| Role C critique counter-evidence (`roles/critique.py`) | **CITED** in the verdict's `counter_evidence`, built after the model's judgement; not in any prompt | `roles/critique.py:46`, `195-200` (`search_rules(context, issue_type=card.issue_type)` at `200`) |
| Usable-rule listing (`application/trajectory.py`, `GET /guidance/usable`) | **DISPLAYED** to a caller or human; not sent | `application/trajectory.py:956-966` (`search_rules` at `962`, `summary=hit.rule.statement` in `UsableRule`); API `api/routes.py:2430-2453` |
| Guidance rule endpoints, CLI and Web (`GET /guidance/rules`, `GET /guidance/rules/{rule_id}`, `labcairn guidance show`) | **DISPLAYED**; not sent | `api/routes.py:1294`, `1308`; `cli/commands.py:2696` prints `rule.statement`; the Web client's generated `GuidanceRule` type carries `statement` at `web/src/api/generated.ts:513` |
| Suggestion loop (`application/model_suggestions.py`) | **ABSENT**; the prompt is the comment, the anchored passage and an optional style block | `desensitised_prompt` at `application/model_suggestions.py:221-259` (style block at `243-249`), sent as `ModelRequest(prompt=prompt)` at `525`; the style lines come from `read_round_skill` (`api/routes.py:2080-2087`, `application/skill_library.py`), which has no `guidance_rules` reference; `SuggestionRequestEntry` records no rule id |
| Distillation (`guidance/distil.py`) | **ABSENT**; the module writes candidates and builds no model request or prompt | `guidance/distil.py` has no `ModelRequest` or prompt construction |

Notes on the trace:

- `search_rules` has exactly two non-docstring call sites in `src/`:
  `application/trajectory.py:962` (usable-rule listing) and
  `roles/critique.py:200` (counter-evidence on the verdict). Neither builds a
  prompt.
- `cite_rule` is the other reader of the memory, and it is called only by
  `roles_run._the_rule` (`roles_run.py:1152-1154`).
- The skill library's style block and the guidance memory are separate
  sources: `application/skill_library.py` contains no `guidance_rules`
  reference.

## 3. What Card P2 needs next

Because case (c) holds, **a mechanism card does not have to precede the
measurement card**: Card P2 can run the ablation as stated, on the role loop.
What remains is the measurement work the plan already describes:

1. **Rule selection.** Pick one confirmed rule from corpus A that the memory
   serves in the task-B workspace. `cite_rule` refuses unless `serves_rule`
   (`roles/guidance.py:402`), and `serving_sources`
   (`guidance/retrieval.py:339-365`, `368-376`) requires each serving source's
   material to be found and reachable and, for a confirmed or disputed rule,
   to carry a judgement that the change answered. Note that `cite_rule`
   checks served status, not rule state; Card P2 must pin a `confirmed` rule
   by id itself, as the plan states.
2. **Task B material.** A project and comment from a corpus that did not
   contribute to the rule. A chain holding no comment abstains before
   reaching a model (`roles_run.py:724-725`), so task B must carry a comment.
3. **Provider backend.** `role_run_backend` (`cli/commands.py:4042`) wires
   the same `providers.json` authorisation and credentials as the suggestion
   loop; a run needing a model with no backend is refused
   (`roles_run.py:735-740`).
4. **The paired runs.** Two `labcairn roles run` calls with identical
   `--role`, `--project`, `--issue-key` and plan, differing only in
   `--rule <rule_id>` versus no `--rule` (or `rule_id` set versus null on
   the API). Note that "rule presence" adds both the statement and the rule's
   counterexamples to the prompt and excerpts (`roles_run.py:1166-1167`,
   `1201-1205`); if Card P2 wants statement-only presence, that is a separate
   design decision.
5. **Provenance in the record.** The run's result names the rule id in
   `rule_refs[].rule_id` (`roles_run.py:1445`; wire `1718-1721`, `1769`),
   and the approval's digest covers the request (including `rule_id`) and the
   prompt (`roles_run.py:1241-1250`). This reading found no success-path
   store row that stores the literal rule id; the refusal event records it
   (`roles_run.py:538-539`). If Card P2's requirement 4 ("read from the
   store") means a persisted row rather than the product's run response, that
   remains to be checked before the run.

Scope caveat for the plan: the ablation variable lives on the **role loop**
only. The suggestion loop (`application/model_suggestions.py`) and the
conversation path do not read the guidance memory.

## 4. Measured rule store

**Store:** `E:/labcairn-local/pilot-ws/labcairn.db`, opened with
`mode=ro`; measured **2026-12-21**.
**Instrument:** Python `sqlite3` with URI
`file:E:/labcairn-local/pilot-ws/labcairn.db?mode=ro`; `COUNT(*)`,
`COUNT(DISTINCT ...)` and `GROUP BY` queries only. No statement, context,
example or scope column was selected into this record.

| Table | Rows | Distinct `rule_id` | Notes |
|---|---:|---:|---|
| `guidance_rules` | 27 | 25 | max `version` 2; latest-version state: 25 `confirmed`; by row: v1 23 `confirmed` + 2 `disputed`, v2 2 `confirmed` |
| `guidance_rule_sources` | 67 | 25 | 0 orphan rule ids; 4 rows name a version other than their rule's latest; source rows per rule: 1 for 6 rules, 2 for 8, 3 for 8, 4 for 1, 6 for 1, 11 for 1 |
| `guidance_rule_checks` | 25 | 25 | 25 distinct `check_id`; one binding per rule; 0 rows name a non-latest version |

- The two multi-version ids are `rule-1006b8ca1120db13` and
  `rule-1fcc9d1a2573d7b0`; each has v1 `disputed` and v2 `confirmed`.
- 25 of 25 latest-version confirmed rules have at least one source row and
  at least one check binding.
- 0 rows have an empty `statement`.
- Issue types across the 27 rows: `method_and_hypothesis` 5,
  `language_and_format` 5, `figures` 4, `research_question_and_motivation` 3,
  `introduction_and_storyline` 3, `statistical_conclusion` 2, `data_quality`
  2, `sources` 1, `novelty_and_contribution` 1, `controls_and_ablation` 1.
- These are readings from one day on one store and are re-measured before
  being quoted again.

## 5. Correction to the plan's reading

The three-propositions plan's summary row (`three-propositions-verification-plan-2026-12-17.md:285`)
records the missing evidence as "No measured reuse on a different task; no
held-out task; no false-application count", and its P2 block records the
missing pieces as the ablation itself and the absence of a record naming the
rule id. **The summary row does not understate the gap.** What is missing is
the measurement — a held-out task, the paired with-rule/without-rule runs,
the blind comparison, and the true/false-application counts — not the
mechanism. The mechanism exists on the role loop, and the role-loop result
already names the rule id on the wire; if "from the store" is read as a
persisted row, that single point remains open as noted in §3.
