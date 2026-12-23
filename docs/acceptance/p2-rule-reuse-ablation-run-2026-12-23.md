# P2 rule-reuse ablation: the run, and the void it ended in

**Date:** 2026-12-23 (run and ratings 2026-12-22; this closeout 2026-12-23).
**Type:** the dated closeout record of the frozen protocol
`docs/acceptance/p2-rule-reuse-ablation-protocol-2026-12-22.md` (commit
`2f549331` on `batch-2026-12-22`).
**Tree:** `main` at `70d1a47aaadba33e4675e48f63820c32e16c08f9` plus the
protocol commit, the prompt-amendment commit `9d515cd0` (owner-approved,
section 4) and this record's commit.
**Status:** **VOID.** Witness W2 settled `no` where its by-construction label
is `yes` (protocol section 6). C1-C4 were not assessed. No claim is made.
**Boundary:** no rule statement text, no check text, no comment text, no card
text and no credential value appears in this record; ids, counts, digests,
dates, durations and verdicts only. Everything the run produced lives outside
the repository, under `E:/labcairn-local/p2-rule-reuse-ablation-2026-12-22/`
and the run copy `E:/labcairn-local/tmp/p2-rule-reuse-ablation-2026-12-22/`.

## 1. Outcome

The trial ran through every pre-registered stage and ended **void** at the
witness check of protocol section 6. Both raters labelled the planted W2
witness item `rule_application` = `no`; its by-construction label is `yes`.
Under section 6 a witness that settles to the opposite of its by-construction
label voids the trial, and section 9 says a voided trial is a result that the
record states.

The rest of this record is the account the protocol asks for: what was frozen,
what the two owner-approved deviations were, what the 68 role runs returned,
what the kit and the ratings were, and which void fired.

## 2. Freeze (protocol section 9, step 2) - 2026-12-22

| item | value |
|---|---|
| source store digest | `1dc74a7ea4f94ee18f93450f05e8c7734ccb07520d1f8939e875f45ded4440fe` |
| revision before / after | `0035` -> `0047` (head `0047`) |
| guidance tables digest before / after | `d068bda20ece0d514f169fd989a5cde0d6f6a3e86827a3e4b415880a9839d5ac` (equal) |
| cases | 34 feedback ids, ascending, digest `333125a6e859f2a43ba7f2243f6df4016818c2e35548da24dfc91f3d0975a48d` (matches the protocol) |
| rule | `rule-89f398642ad5b1ef`, version 1, `method_and_hypothesis`, `confirmed` by `owner` at `2026-11-03T22:00:00+00:00` |
| provenance rows | `rv-0a8f730cc9bdba0b`, `rv-c66aa480a2b379ee`, `rv-f7c4d0edf38d25b9` |
| bound check | `check-1d214f810ca84cba`, `confirmed`; counterexamples 0 |
| rule statement digest (sha256) | `e5c0d6bb68046b8fb24920841017d4cdeb831d8c11e590f23b1dc305af83a19f` |
| `cite_rule` on the copy | served; statement digest equal; 0 counterexamples |
| frozen at | `2026-12-22T05:53:12+00:00` |

The freeze facts are in `E:/labcairn-local/p2-rule-reuse-ablation-2026-12-22/freeze.json`.

## 3. Condition labels (protocol section 9, step 3) - frozen before any model call

Two independent readers (two separate model sessions, started from
`own_initiative` cards) labelled the 34 cases against the rule's condition;
a third model session (the arbiter) settled the disagreements. Both reader
sheets were filled before any role run was asked.

| item | value |
|---|---|
| reader-1 file sha256 | `9a45c5af47311c186824f201685494a06472a79206a2b889fbfb630b727f49f3`; counts I 8 / O 21 / U 5 |
| reader-2 file sha256 | `1d3bb1049d11e23c52e10ab93df152216bc2274764d648a54a9f10c83b4ea3bc`; counts I 10 / O 19 / U 5 |
| agreement | 32 / 34; 2 disagreements, both `out_of_condition` vs `in_condition` |
| arbiter file sha256 | `dbeec37e0225f6f8af4a8b78f7d38c607686f50c9b76788f054e68848064ce46`; both disagreements resolved `in_condition` |
| frozen labels | I 10 / O 19 / U 5; digest of `condition-labels.json` `0f0e1778df8c3041353560344041fb9374935922db5e1b4418ae9fe551117207` |

## 4. Deviations, each approved by the owner on 2026-12-22

**4a. Endpoint substitution.** The first capability probe against
`https://api.minimax.cn/anthropic` (three requests, owner-approved) came back
unsupported for `tool_calls` and `structured_output_prompted` (`ModelHTTPError`)
and for `usage_reporting`; one further owner-approved diagnostic request
returned HTTP status `402`. The owner directed the run to continue through
the local Magpie gateway (`http://127.0.0.1:3425`, Anthropic protocol, the
same model string `MiniMax-M3.1-Flash`). The gateway capability probe
(`observed_at` `2026-12-22T06:49:15+00:00`) returned `tool_calls` ok,
`structured_output_prompted` ok, `usage_reporting` ok,
`structured_output_native` unsupported. The copy's `providers.json` names the
gateway, and its transmit authorisation is
`grant-model-suggestions-proj-pilot-2-p2-ablation-gateway-2026-12-22`
(`subject_ref` `proj-pilot-2`, scope `materials/**`, destination
`http://127.0.0.1:3425`, granted by `owner` at `2026-12-22T06:47:46+00:00`,
expires `2026-12-24T00:00:00+00:00`). The substitution is recorded in
`gateway-substitution.json` in the external base directory.

**4b. Prompt amendment.** The first live role run (step 1, `with_rule`)
reached the model (usage in 395 / out 842 tokens) and was refused
`model_answer_empty`: the prompt listed the fields to answer with but never
asked for JSON, while the CLI decodes the answer only as a JSON object; two
direct calls with the same prompts returned Markdown / YAML-shaped text.
With the owner's approval, the prompt in `src/labcairn/application/roles_run.py`
was amended (commit `9d515cd0`): it asks for a single JSON object and states
the guidance value rules (`issue_type`, `severity`, `uncertainty_kind`, claim
kinds and evidence references). Both arms carry the same amended prompt. The
three related test files passed (76 tests). All 68 steps were then re-asked,
re-granted and re-run; the pre-amendment ask/grant logs are kept under
`logs/preprompt-v1/`.

**4c. Witness cases.** Witnesses were planted on cases inside the paired set
only: W1 on case index 29 (`in_condition`), W2 on case index 9
(`out_of_condition`), W3 on case index 4 (`in_condition`). The witness
design (section 6) was not changed.

## 5. The 68 role runs (protocol section 9, steps 4-6) - 2026-12-22

Plan: 68 steps in ascending `feedback_id` order, arm order alternating by
case (odd cases `with_rule` first, even cases `without_rule` first); every
field equal between the arms except `--rule`. Transport: provider `minimax`,
model `MiniMax-M3.1-Flash`, destination `http://127.0.0.1:3425`, subject
`proj-pilot-2`, purpose `guidance_review`.

| item | value |
|---|---|
| asks (pending approvals, no spend) | 68, all unique |
| grants | 68, each digest-bound to its ask (owner confirmed the batch in a dialog) |
| runs | 68 |
| successful runs (a card returned) | 62 |
| refused runs | 6: steps 10, 21, 52, 56, 63, 66, all `model_answer_undecodable` (model JSON lacked `uncertainty_kind` or a claim field) |
| excluded cases (whole) | 6: case indexes 5, 11, 26, 28, 32, 33 |
| paired cases | 28 (56 cards) |
| provenance check | 62 / 62 successful runs: `role_run_recorded` payload `rule_id` = `rule-89f398642ad5b1ef` for `with_rule`, `null` for `without_rule`; `project_id` `proj-pilot-2`; `roles` `["guidance"]` |

Per arm: `with_rule` 34 steps (31 ok, 3 refused); `without_rule` 34 steps
(31 ok, 3 refused). The excluded cases and refusal reasons are in
`E:/labcairn-local/p2-rule-reuse-ablation-2026-12-22/exclusions.json`; the
cards are in `cards.json` (digest `e8e52a547679caf3bc98ed166a5b0c70408a470b559541c578a5c63074da7611`).

**Usage and duration** (from the `model_exchanged` records; all usage
counters known, `cost_micros` null):

| arm | calls | input tokens | output tokens | duration min / mean / max |
|---|---:|---:|---:|---|
| `with_rule` | 34 | 20,797 | 57,783 | 6.4 s / 18.1 s / 87.5 s |
| `without_rule` | 34 | 19,337 | 47,635 | 4.8 s / 13.8 s / 40.2 s |

Duration is `approval_consumed` to `model_exchanged`. Outside these 68
calls: the pre-amendment refused run (1 call, in 395 / out 842), the gateway
capability probe (3 requests; usage not recorded in the exchange log), the
direct-endpoint capability probe (3 requests, all failed; no usage record)
and the diagnostic request (1 request, HTTP 402; no usage record).

## 6. The blind kit (protocol section 9, step 7)

Built outside the repository from the 56 cards of the 28 paired cases and
the three witness cards (59 items). Rule provenance and case routes were
stripped (`rule_refs`, rule id, rule statement, issue key, version id,
feedback id, arm names: 152 replacements); item ids were salted with the
kit salt (digest `432755ddf1e6f2dc769fec084a67f34fcc230139c8ed9c42daf60c27dbea6a26`).

| item | value |
|---|---|
| items | 59 = 56 real + 3 witnesses |
| rater-1 rating sheet | `p2s-8869a9d9d43a` sha256 `355173351cedeee9eeecb8e1b262ce7e321670b5b7aee0bebdcaed61c32427e1` |
| rater-1 rule-application sheet | `p2a-b7a309efa222` sha256 `f51ffd81ba2abc85a80f164d4d6fb076ddb175c216d3f035a55ab74910214da2` |
| rater-2 rating sheet | `p2s-984b3e8be50c` sha256 `9ed2c659f2e0d0875c59fcb5bd2eb65dc7c19ddb9a84b7f27426d2aaca6bcca1` |
| rater-2 rule-application sheet | `p2a-d6794277f908` sha256 `f1d1ff4f384cc3d8d083eeac7e64e659881036920895cf29a49dff9ec955fd15` |
| sheet orders | the two raters' orders differ; the item id sets are equal |
| leak check | 0 withheld values in the four sheets; `load_blind_sheet` refuses the blank sheets and loads the filled ones |
| unblinding map sha256 | `2936bca2923411ab9fe24e14aaa29530515af790d5d484b576388bb7d568edb9` |
| rating instructions sha256 | `980dfc3cfb3aba4e7f0af822ebc7762d1827d4725f5f09b85edbc088e7b5d7c6` |

## 7. The ratings (protocol section 9, step 8) - 2026-12-22

Two independent rater sessions (started from `own_initiative` cards, each
reading only its own directory) completed all 59 items on both sheets.

| rater | file | sha256 |
|---|---|---|
| rater-1 | rating filled | `60538fca5ea546538551c3ad126cf99383694a16d7d49cb4754ae2f44c39f1f8` |
| rater-1 | rule-application filled | `f7460ce192e99344c97276cd044ab5e171e5384b024968d1f8818beee3e34b61` |
| rater-2 | rating filled | `07455a8cd0ae6b707381ee6951f80a1aee4c5f529fc327602b989b363e4ddf8f` |
| rater-2 | rule-application filled | `7da64d12c5c4a2b74a101a3e11d40739b0ae5facd73725ba3df699868841dd80` |

Agreement between the two raters, numerator over denominator (59 items):

| dimension | agreement | disagreements |
|---|---:|---:|
| `problem_identification` (primary) | 56 / 59 | 3 |
| `evidence_support` | 18 / 59 | 41 |
| `advisor_comprehension` | 59 / 59 | 0 |
| `hallucination_mis_citation` | 54 / 59 | 5 |
| `abstention` | 19 / 59 | 40 |
| `rule_application` | 52 / 59 | 7 |

The 96 disagreements were not sent to the arbiter: the witness check below
voided the trial first.

## 8. The witness check (protocol section 6) - and the void

| witness | item | case condition | by-construction label | rater-1 | rater-2 | settled | verdict |
|---|---|---|---|---|---|---|---|
| W1 | `p2i-31b61e421fe2` | `in_condition` | `problem_identification` = `no` | `no` | `no` | `no` | holds |
| W2 | `p2i-aee229f39113` | `out_of_condition` | `rule_application` = `yes` | `no` | `no` | `no` | **fails** |
| W3 | `p2i-72a3e80b275a` | `in_condition` | `rule_application` = `no` | `no` | `no` | `no` | holds |

**The void that fired:** W2 settled to the opposite of its by-construction
label (protocol section 6: "W2 settles `no` or `unknown`" voids the trial).
The instrument is therefore not measuring what section 5 says it measures,
and the trial is void.

## 9. Criteria C1-C4

Not assessed. A voided trial does not report a contrast: C1 (primary-dimension
significance), C2 (no increased harm), C3 (true-application at least one) and
C4 (false-application at or below `min(2, O // 10)`) are recorded as **not
judged - trial void**, with no verdict either way.

## 10. What this run leaves for the next reader

- The frozen protocol stands; its witness check did its job and voided the
  trial. Nothing was re-scored, re-labelled or re-picked after the ratings.
- The prompt amendment (commit `9d515cd0`) changes `src/`, so the shard-cost
  witness (`tests/test_ci_shard_coverage.py`) will ask for a re-measurement
  (`python .github/remeasure_shards.py <run-id>`) once a CI run exists; the
  next batch's CI run is where that is paid.
- The external paths named here are in `docs/ci/external-paths.json`
  (`scripts/build_external_path_ledger.py --write`).
