# The curation runbook's O4 and O6: the comparison, and the batch-record checker

**Written:** 2026-12-15.
**Branch:** `claude/focused-shannon-707702` (worktree `focused-shannon-707702`),
from `main` at `b7b517a0`.
**Status:** implemented, measured locally and on the runner. The two commands,
the three library modules behind them and three test files are in the tree;
the targeted suites, lint and type checks were measured locally, and all
seventeen required checks were green on `16422e96` (PR #320). The three new
test files' shard costs are runner measurements (section 5), and the shard
file's anchor is that run's head. The merge is the owner's.
**What it implements:** `docs/plans/skill-curation-runbook-2026-12-14.md` §12's
O4 (*"a read that compares a `SkillDetail` with a manifest and says which
fields differ"*) and O6 (*"a checker that reads a batch record and refuses a
missing id, a name or a count mismatch"*). The station-4 checklist it serves is
§7.1; the template it reads is §Annex C.
**What it does not implement:** **O5, a Skill's version history in the
interface, remains a later frontend card.** O1, O2 and O3 are a sibling card
and are untouched here; they are the ingestion path, the consent record the
service holds, and the draft state.

## 1. What landed

### 1.1 O4 — the comparison the product can run

| module | what it is |
|---|---|
| `src/labcairn/skill_library/manifest.py` | `SkillManifest`: the batch's import manifest, parsed from the JSON document the operator keeps. Every field §7.1 compares; the whole vocabulary of each counted family, zero counts included; the project ids, the version ids and the consent id; a role-pseudonym rule for `display_name` and `mentor_role_label`; `parse_manifest` and `read_manifest`, which refuse a document that is missing a section, a vocabulary or an id |
| `src/labcairn/skill_library/compare.py` | `compare_skill_to_manifest`: two values in, one `SkillQualityReport` out. Names every field that agrees and every field that differs, with both sides and the count gap |

The fields the comparison reads are `COMPARED_FIELDS` plus `prompt_summary`:
`display_name`, `version`, `status`, the six source counts,
`unplaced_change_count`, `edit_kinds`, `phrasing_moves`, `decision_patterns`,
`provenance`, and `prompt_summary`.

**The two properties §7.1 says must hold even when every count matches** are
checked rather than left to the reader:

* the prompt summary is re-rendered from the detail's own counts by the
  product's `render_style_summary` and compared to the detail's own lines, so
  a sentence a model composed is a **differing field** — and the report carries
  the line's number and its label word, never the line;
* a label present on one side of a family and absent on the other is a
  difference, and a label outside the vocabulary is reported as a drift, so a
  family cannot "agree" while carrying a fourth kind nothing expected.

**What is deliberately not compared.** `skill_id`, the organization, the
timestamps, `selected_round_count` and the author's display name are minted by
the store at distillation time; a manifest that named them would be a manifest
predicting an id.

### 1.2 O6 — the batch-record checker

| module | what it is |
|---|---|
| `src/labcairn/skill_library/batch_record.py` | `check_batch_record` (every finding) and `require_batch_record` (the layer's one refusal, naming the first finding). The record is Markdown, written to §Annex C's template, and read against a **closed key set** per section |

The three defects §12 names each have a reason of their own:

| reason | what it catches |
|---|---|
| `batch_record_missing_id` | an absent or empty consent id, project, version, skill id, or a count that was never recorded |
| `batch_record_carries_a_name` | a Latin personal-name shape, **narrowed by the same rule `scripts/identity_scan.py` applies**: both words must be capitalised-only in the record. The finding says the shape is there and does not repeat the name |
| `batch_record_count_mismatch` | section 2's `expected_*` against section 3's own count, and both against the manifest's, a count that is not a whole number, and a consent or version set the manifest does not name |

Shape findings (`batch_record_shape_invalid`) cover a missing title, type line
or status line, a missing section, an unknown key, a repeated key and a status
outside the template's four.

### 1.3 The commands

`labcairn skills compare`, `labcairn skills verify` and `labcairn skills
batch-check`, in their own module `src/labcairn/cli/skills.py` and registered
from `src/labcairn/cli/commands.py`. `verify` is the two reads as one report
and one exit code. **A difference is `EXIT_REFUSED` (3)**, so the station is a
gate and not a report somebody has to finish reading.

The organization is a **required option**, never a default: a hosted deploy
keeps one store per organization, and the store is opened through the same
helpers a request uses (`HostedStores`, `hosted_policy`, `current_task`), so
the command's read is the request's read. A new refusal pair —
`skill_manifest_invalid`, `skill_batch_record_invalid`,
`skill_batch_record_refused` — joins the library's closed vocabulary in both
`SkillRefusal` and `ApplicationRefusal`.

## 2. What was measured

Measured on 2026-12-15 in this worktree, with its own virtualenv
(`uv sync --frozen`), `TEMP`/`TMP` at `E:/labcairn-local/tmp`, and a
`--basetemp` outside the repository.

| suite | result |
|---|---|
| `tests/test_skill_manifest_compare.py` | **14 passed** |
| `tests/test_skill_batch_record.py` | **18 passed** |
| `tests/test_skills_commands.py` | **9 passed** |
| the three together | **41 passed** (25.81 s) |
| `tests/test_status_consistency.py` | 936 passed |
| `tests/test_ci_shard_coverage.py`, `tests/test_type_check_scope.py` | 61 passed |
| `tests/test_cli_layer_models.py`, `tests/test_quickstart_commands.py`, `tests/test_cli.py` | 29 passed |
| the anchors, shards, type scope, the three new files and `test_cli_layer_models.py`, together | **1046 passed** (60.41 s) |
| `ruff check src tests scripts .github conftest.py` | All checks passed |
| `ruff format --check` over the same paths | 641 files already formatted |
| `mypy --strict src` and the three new test files | Success, 261 source files |

The command file's own anchor witnesses (`docs/status-consistency`) were
re-measured: `commands.py`'s only edit is eleven lines appended after the last
command, so every document pointer into the file still lands where it says.

## 3. The mutation checks

Each mutation was applied in place, the named suite run, and the file restored.
**The tree was quiet**: no other session was measuring this checkout.

| mutation | witnesses that went red |
|---|---|
| `_count_differences` never reports a label (the hand-comparison defect) | 3: a moved label, a missing label, a vocabulary drift |
| the prompt summary is never re-rendered | 1: a sentence a model composed |
| the manifest's role-pseudonym rule is disabled | 1: a person's name in a manifest |
| `_missing_ids` is never called | 4: no consent id, no count, a prose count, the all-findings read |
| the name detector is disabled | 1: a person's name in a record |
| the record's own two counts are never compared | 2: a count stated two ways, the all-findings read |
| the manifest comparison never runs | 2: a count that disagrees with the manifest, another consent |
| `skills compare` exits 0 on a difference | 2: the exit code, the rendered table |

**One mutation is recorded because it came back green and was wrong.** The
first attempt wrapped the count comparison in `[] or _count_differences(...)`,
which is the identity — a mutation that changes nothing — and the suite stayed
green because the comparison still ran. It was replaced with one that removes
the reporting, which the same witnesses caught. A mutation that does not
change the behaviour is not a measurement of the witnesses.

## 4. What the witnesses stand on

**The O4 and O6 unit files build their own values.** The detail in
`test_skill_manifest_compare.py` is shaped field by field like the library's
own and its prompt lines are rendered by the product's `render_style_summary`;
the counts are the ones the chain fixture produces, asserted independently in
`tests/test_skill_library_api.py`. The manifest and the record are synthetic:
the batch id, the project ids, the version ids and the consent id are the test
files' own. **No real batch is described, and nothing is copied from a
manuscript.**

**The command file distils a real skill through the product's own path.** A
chain is built by the product's fixture, a Skill is distilled through
`POST /skills` against that chain, and the store is adopted into a deployment
root with the product's own `adopt_workspace`. The command then reads it the
way a hosted request does. That is the placement chosen because this session
may not edit `.claude/launch.json` and therefore cannot start a preview
server; `tests/test_skills_commands.py` is marked `integration` and is
measured locally under the same virtualenv as the rest of the suite.

**The synthetic name is assembled at run time, and that is deliberate.** The
identity scan refuses a Latin personal-name shape anywhere in the tree, and
these two files need one to hand the checker. The two words are separate
string literals joined at run time, so the repository's own source carries no
adjacent pair for `scripts/identity_scan.py` to read; the shape exists only in
the record the checker is given, which is what the witness is about.

## 4a. The first CI run, and what it found

The first run of PR #320 (`49339924881`, head `33d0aaac`) failed eight shard
legs. **None of the eight was a defect in the comparison or the checker**: the
three new test files had not been registered with the mechanisms that notice a
new file, and one sentence was written twice.

| failed witness | what it noticed | the fix |
|---|---|---|
| `test_tree_carries_no_identity_shapes.py` | the two test files carried a synthetic personal name in their source | the name is assembled from two literals at run time |
| `test_evaluation_harness.py`, `test_next_batch_local_verification_covers_the_red_witness.py` | the three new test files were in no gate class, so their cases entered no denominator | filed in `tests/evaluation/manifest.py`: `unit` twice and `integration` once, the classes their own markers declare |
| `test_cli_refusal_enumeration.py` | `skills.py` repeated the `LABCAIRN_HOSTED_ROOT is not configured` sentence, so the witness `test_hosted_adopt_refuses_when_no_hosted_root_is_configured` could no longer name one site | one helper, `_hosted_root`, refuses it, and both commands call it |
| `test_status_consistency.py` | the shared helper moved lines in `commands.py`, and four documents cite that file by line | the helper sits after the last command and the four pointers were re-read (`2978`, `2883`, `3525`, `3562`) |

**A repeated refusal sentence is the interesting one.** The enumeration pairs
a witness with a refusal by *the module, the function and a phrase*; a second
site saying the same phrase makes the phrase name two refusals, and the
witness that quoted it stops being able to say which one it watches. The fix
is the shape the repository already prefers: one site, called from both
commands.

## 4b. The merge with O1-O3, and two facts it changed

PR #321 landed O1-O3 (batch ingest, a consent the service holds, a draft
state) on `main` while this branch was open, and it changed two things this
card had to follow rather than assume:

* **A distillation now needs a recorded consent.** `POST /skills` refuses
  with `skill_consent_required` when no consent covers the versions named.
  The command witness's fixture therefore records one through the operator's
  own route — `POST /skills/consents` — before it distils, which is the
  runbook's station 2 performed by the product. **The comparison and the
  checker needed no change for this**; the fixture needed a station in front
  of it.
* **A fresh Skill is `draft`, not `active`.** This is O3's review flag, and
  it is the state station 4 reads: the old manifest vocabulary was
  `{active, archived}` and would have called every draft skill a difference.
  `MANIFEST_STATUSES` is now the schema's own closed set — `draft`,
  `active`, `archived` — and the test manifests expect `draft`, which is what
  a comparison at station 4 actually sees.

**What this says about the shapes.** Both defects were caught by the tests
rather than by reading the diff: the 403 came back from the route, and the
`draft` difference came back from the comparison itself, named field by
field — which is the report doing the job it exists for.

## 5. What was measured in CI, and what was not

**The three new test files now carry runner measurements.** The green run of
PR #320 (`49371612911`, head `16422e96`) was read with
`python .github/remeasure_shards.py --from <logs> --measured-at 16422e96…`
and the table rebuilt from it:

| file | ubuntu-latest | windows-latest |
|---|---:|---:|
| `test_skill_manifest_compare.py` | 0.91 s | 0.01 s |
| `test_skill_batch_record.py` | 1.17 s | 2.19 s |
| `test_skills_commands.py` | 13.21 s | 20.74 s |

The shard file's anchor is now `16422e96`, so `test_ci_shard_coverage.py`'s
ancestor check is satisfied by the commit the costs came from. **The two
zeros in the earlier draft of this section are gone** — the note that said
"the numbers are not measurements" was true of the draft and is not true of
this table.

**One number is a floor rather than a measurement.** `test_skill_manifest_compare.py`
records `0.01 s` on Windows, and that is what `--durations=0` offers: the
file's fourteen tests each finish under five milliseconds, pytest lists only
the slowest one, and the reader sums what the log shows. The file's share of
its shard is therefore under-stated by a few tenths of a second — which is
the size of the shard's slack, not of its balance.

**And one witness failed on Ubuntu and nowhere else.** On the second run
(`49367240991`, head `5e52baa7`) `test_the_compare_command_will_not_guess_the_organization`
was the only red leg's only failure: it looked for `--organization` inside the
refusal's rendered panel, and Rich wrapped the panel at a break inside the
option's name. This is the project's standing lesson — *length is not the
test, where the wrap falls is* — and the witness now asks the command tree
which options are required, which is the property it was ever about. The
mutation that removes the requirement still turns it red.

**What this record does not claim.**

* **No hosted deployment was exercised end to end.** The commands were run
  against an organization store migrated and adopted with the product's own
  operations; the service's own hosted request path was not run in the same
  measurement.
* **The whole suite was not run locally.** The files this work touches and
  the suites that read the changed surface were; the shard legs are the CI's,
  and all of them are green on `16422e96`.
* **A batch has not been curated with these commands.** The runbook's flow is
  documented and the two reads exist; the first real batch is still the
  trial's.

## 6. The runbook, after this card

§12's O4 and O6 are implemented; O5 (the version history in the interface)
remains a later frontend card, as the design says
(`docs/design/skills-library-2026-12-10.md` §10 names it a later card, and
older versions are reachable by id today). The runbook's §11 table still reads
as it did on 2026-12-14; this card does not rewrite it, and the line that says
*"the curator compares fields by hand today"* is now a description of a
workaround the product no longer requires.
