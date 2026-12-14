# Skill curation O1–O3: the hosted batch, the consent and the draft state

**Card.** The Skill curation runbook's first three open items
(`docs/plans/skill-curation-runbook-2026-12-14.md` §11, §12): O1 an operator
ingestion path for a hosted organization, O2 a consent record the service
holds and checks, and O3 a draft state so a Skill is not visible before it is
verified. The owner's decision of 2026-12-13
(`docs/acceptance/owner-decisions-2026-12-13.md`) keeps curation with the
operator and keeps the mentor's consent rule over it; this card makes both
facts the service's rather than the runbook's paragraphs.

**Synthetic material only.** Every witness here builds generated Word files
from `tests/docx_fixtures.py`. No real material, no mentor's name and no
signed form is read, stored or committed by this card, and the repository's
records carry role labels and ids only.

## 1. O1 — the operator's batch enters the organization's store

**The command.** `labcairn hosted ingest-batch --organization <id>
--manifest <path> [--hosted-root <path>] [--json]`
(`src/labcairn/cli/commands.py`). The hosted root defaults to
`LABCAIRN_HOSTED_ROOT`, the same configuration `hosted adopt` reads.

**The manifest** is an JSON object the operator writes outside the
repository. Its shape is `labcairn.hosted.ingestion._Manifest`; in words:

| key | what it carries |
|---|---|
| `batch_id` | the batch record's own id |
| `material_root` | an operator-owned directory outside the repository |
| `projects` | `project_id`, `workspace_id`, `subject_pseudonym`, optional `consent_ref` |
| `versions` | `version_id`, `project_id`, the copy's `file` relative to `material_root`, `version_label_raw`, `stage_candidate`, `status` |
| `edges` | `edge_id`, `project_id`, parent and child version ids, `source`, `confidence`, optional `accepted_by` / `accepted_at`, optional `answers` |
| `roster` | each name a file records → `actor_kind` and the operator's opaque `actor_id` |

**What it wraps, and what it does not write by hand.** Each named copy is
copied into the organization workspace's `materials/` directory;
`labcairn.application.material_ingestion.ingest_material` reads it through
the permission boundary and writes the ledger rows. The chain rows are the
product's own writers: `record_project`, `record_version`, `record_edge`,
`record_revision_events` and `record_edits_from_revisions` (through the
roster). The command owns the manifest's shape and the pre-flight, not a
second spelling of any writer.

**The roster is checked before the first row is written.** The copies are
read with the product's own reader (`labcairn.material.ooxml.read_document`);
a name the roster does not name, or a tracked change with no author, refuses
the whole batch and leaves the store without a project, version, edge or
chain row. The edits writer repeats the check as its own guard.

**Idempotence.** A second run over the same manifest finds the rows it wrote
and writes nothing; the report's counts are the chain's totals, not deltas.
A copy whose bytes changed under its path is refused
(`batch_material_changed`), because a version names the bytes it was
recorded with.

**Refusals, named.** `batch_manifest_unreadable`, `batch_manifest_invalid`,
`batch_material_root_missing`, `batch_material_outside_root`,
`batch_material_missing`, `batch_material_changed`,
`batch_roster_missing_author`, `batch_roster_missing_actor`,
`organization_not_provisioned`, `organization_has_no_task`. The command does
not create an organization's store; provisioning is `hosted adopt`'s act.

**The policy is the organization's own.** The batch asks with
`labcairn.hosted.policy.hosted_policy`, the same policy the hosted service
reads. The defaults deny `source.read`, so an organization whose operator
has not permitted reading its supplied material refuses the marked-up copies
here exactly as it refuses them on any other surface.

## 2. O2 — the consent the service holds and checks

**The table.** `skill_consents` (`src/labcairn/skill_library/models.py`,
migration `0044_skill_consent_and_draft.py`), keyed by
`(organization_id, consent_record_id)`. Its columns are the runbook's §5.3
fields: `mentor_role_label`, `scope`, `signed_on` (the record's `date`),
`recorded_by`, `project_ids`, `version_ids`, `signed_form_digest`,
`storage_ref`, `withdrawn_at`, `created_at`. There is no column a person's
name could be written into; the role labels are shaped by the same
vocabulary as a Skill's display name (`src/labcairn/skill_library/roles.py`).

**The routes.** `POST /skills/consents` records one; `POST
/skills/consents/{consent_record_id}/withdraw` stamps the withdrawal. Both
sit behind the distillation's own operator guard
(`LABCAIRN_SKILL_OPERATORS`), and both refuse a member with
`skill_creation_operator_only`.

**The refusal.** `POST /skills` calls
`labcairn.application.skill_consent.require_consent` after the versions are
resolved and authorized and **before the first chain row is read**. Coverage
is a subset over the resolved project and version sets, and the version list
is exact: a consent that names `ver-1` does not cover a batch that resolves
`ver-1` and `ver-2`. A batch no active consent covers is refused with
`skill_consent_required`, and the library holds no row.

**Withdrawal has an effect.** `withdrawn_at` is stamped once; every version
distilled under that consent that is not already archived is archived in the
same write, with the consent's `recorded_by` role label as the retiring
actor. A later distillation over those versions is refused until a new
consent is recorded. A version distilled before this card carried `NULL` in
`skills.consent_record_id` and is not retroactively bound to any consent.

## 3. O3 — a Skill is a draft until it is published

**The state.** `skills.status` now admits `draft`, `active`, `archived`.
`distil_skill` writes `draft`; the Skill's provenance is its evidence, but
publication is the curator's verification. Rows written before this card
stay `active`: the consent was not recorded then, and rewriting their status
would claim a verification that did not happen.

**What a draft does not do.** `GET /skills` lists published (`active`)
versions only — and the newest *published* version of a name, so a draft
distilled after an active version does not hide it. `PUT /review/round/skill`
refuses any non-active Skill with `skill_not_active`, so an unverified style
cannot reach an agent's prompt. `GET /skills/{id}` still answers a draft to
a caller holding its id, which is how the curator reads it to verify.

**Publication.** `POST /skills/{skill_id}/publish` moves a draft to active,
operator-only; the row records `published_by` (the account) and
`published_at` (the moment), so the verification's actor is part of the
record rather than only the request log. A second call on an active Skill is
idempotent and does not move the moment; an archived Skill is refused with
`skill_not_draft` rather than resurrected. Rows written `active` before this
card hold `NULL` in both columns, because no publisher can be invented for
them. Archiving now also retires a draft, so a withdrawn consent's draft
does not sit in a state that merely looks unpublished.

## 4. Measurements

Measured on 2026-12-15 in this worktree, with its own `uv sync` virtualenv,
`TEMP`/`TMP` at `E:/labcairn-local/tmp` and a `--basetemp` outside the
repository.

| command | result |
|---|---|
| `pytest tests/test_skill_library_api.py` | 55 passed |
| `pytest tests/test_skill_library_style.py tests/test_skill_contracts.py` | 56 passed |
| `pytest tests/test_hosted_ingestion.py` | 6 passed |
| `pytest tests/test_store_migrations.py` | 30 passed |
| `pytest tests/test_hosted_extraction.py tests/test_hosted_isolation.py tests/test_hosted_migration.py tests/test_hosted_stores.py` | 47 passed |
| `pytest tests/test_ci_shard_coverage.py` | 57 passed |
| `pytest tests/test_status_consistency.py tests/test_threat_model.py` | 978 passed |
| `pytest tests/test_api.py -k "mutating_surface or checked_in_typescript or contract_names"` | 3 passed |
| `ruff check`, `ruff format --check` | clean |
| `mypy --strict` | no issues in 698 source files |

**The documents that carry line anchors were re-pointed** where this card's
insertions moved them: `docs/RELEASE-NOTES.md`, `docs/THREAT-MODEL.md`,
`docs/plans/LC-P3-05-shell-implementation-plan.md`,
`docs/design/ui-spec-2026-12-05.md` and `web/README.md`. The threat model's
§1.2 gained the batch's copy sites (`src/labcairn/hosted/ingestion.py:261`,
`:295-296`) and its declared anchor count moved from 54 to 55.

**Mutual mutation checks.** Six mutations were applied, each witness read
red, and every source was restored byte-for-byte (SHA-256 compared):

| mutation | witness that went red |
|---|---|
| `require_consent` removed from the distillation | `test_a_distillation_without_a_consent_is_refused_and_writes_nothing` |
| `distil_skill` writes `active` | `test_a_distillation_lands_in_draft_and_is_published_by_the_curator` |
| `list_skills` drops the status filter | the draft witness and `test_a_draft_version_does_not_hide_the_published_one` |
| the roster pre-flight is removed | `test_a_name_the_roster_does_not_name_refuses_the_batch_before_anything_is_written` |
| withdrawal does not retire derived rows | `test_a_withdrawal_retires_the_versions_distilled_under_it` |
| the publish route is not operator-only | `test_the_consent_and_publish_routes_are_the_operators` |

**The TypeScript contract was regenerated**
(`python -m labcairn.api.typescript web/src/api/generated.ts`): the three new
routes and their two bodies appear in `web/src/api/generated.ts`. No UI
consumes them in this card.

**The shard file carries the new test file with an unmeasured cost.**
`tests/test_hosted_ingestion.py` is in Ubuntu shard 0 and Windows shard 4,
with cost `0.0` in both tables. The shard-coverage witness passes at this
commit because no changed test file is heavy enough to move the partition;
**the cost itself is a runner's measurement and is not yet taken**. After the
pull request's CI run, the recorded fix is
`python .github/remeasure_shards.py <run-id>`.

## 5. What was not verified

- **No real deployment ran the batch.** The witnesses build a hosted root,
  an organization store and a task in a temporary directory; no live service,
  sign-in, or `LABCAIRN_HOSTED_ROOT` was involved. The command's own
  `--json` form and its console rendering are exercised only through the
  underlying function, not through the installed console script.
- **No real material, form or person's name was involved**, and the roster's
  judgement ("whose hand was this?") remains the operator's; the service
  checks coverage and shape, not the signature.
- **The signed form's digest is not checked against bytes.** The record
  stores the digest the operator supplies; nothing in the service verifies
  that the form at `storage_ref` hashes to it, because the form lives
  outside the product's boundary.
- **A withdrawal retires the versions this service linked to the consent.**
  A Skill distilled before this card has no `consent_record_id`, and an
  operator who withdraws a consent later will not see those rows move.
- **The shard cost is unmeasured** (see §4), and no CI run has been started
  from this branch: the repository's rule is that a run is the owner's
  decision.

## 6. What remains — O4 to O6

- **O4 — a comparison the product can run.** The curator still compares a
  `SkillDetail` with a batch manifest by hand before publishing; the
  publish route records that the comparison was made, not that it agreed.
- **O5 — a version history in the interface.** Older versions are reachable
  by id, and a draft that follows an active version is deliberately hidden
  from the list; no interface lists versions.
- **O6 — a checker for the batch record.** The batch record's shape is still
  a template outside the repository. Nothing refuses a record that omits the
  consent id or carries a name; the service refuses the distillation such a
  record would have allowed, which is a narrower guarantee.
