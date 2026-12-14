"""The two station-4 commands: ``skills compare`` and ``skills batch-check``.

**What is under test.** The CLI half of ``docs/plans/skill-curation-runbook-2026-12-14.md``
§12's O4 and O6: a real skill distilled through the API's own chain fixture is
put in a hosted organization's store, then two of this build's commands read
it — one compares the detail to a manifest, the other checks a batch record —
and the exit code is the gate.

**The workspace is the product's.** The store the command reads is the store a
hosted organization has, built by the API's own sign-up and distil flow and
moved into the deployment root with the product's own adoption operation; the
manifest and the record are this file's synthetic documents.

**Each test breaks one rule and reads the exit code and ``--json``**, so the
commands' behaviour is held by failures rather than by their docstrings.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from docx_fixtures import Revision
from fastapi.testclient import TestClient
from feedback_chain_fixtures import MOMENT, ChainEnv, a_comment, build_chain
from store_support import StoreEnv
from store_support import env as _shared_env
from test_cli_support import run_cli

from labcairn.accounts.mail import CapturingMailer
from labcairn.accounts.service import ACCOUNT_SESSION_HEADER
from labcairn.api import create_app
from labcairn.api.events import UnwiredEventSource
from labcairn.application.chain import record_response
from labcairn.application.review import record_review_decision
from labcairn.hosted.migration import adopt_workspace
from labcairn.papers.chain import edit_action_id_for
from labcairn.papers.edits import ActorClaim, record_edits_from_revisions
from labcairn.papers.revisions import record_revision_events

pytestmark = pytest.mark.integration

#: The shared fixture, bound under the name pytest resolves.
env = _shared_env

_OPERATOR_ADDRESS = "owner@example.com"

_PASSWORD = "a sentence of twelve"

#: The marker's and the student's names, as the file records them.
_ADVISOR = "Prof. Lin"
_STUDENT = "Wang"

_PARAGRAPHS = (
    "The method estimates the parameter roughly from a single observation.",
    "The result is quite robust across the runs we tried.",
    "We processed the samples rapidly before the analysis.",
)

_REVISIONS = (
    Revision(
        kind="del",
        text="roughly",
        author=_ADVISOR,
        date="2026-03-02T09:30:00Z",
        element_id="101",
        paragraph=0,
        anchor_text="roughly",
    ),
    Revision(
        kind="ins",
        text="in",
        author=_ADVISOR,
        date="2026-03-02T09:31:00Z",
        element_id="102",
        paragraph=0,
        after_text="parameter",
    ),
    Revision(
        kind="del",
        text="quite",
        author=_ADVISOR,
        date="2026-03-02T09:32:00Z",
        element_id="103",
        paragraph=1,
        anchor_text="quite",
    ),
    Revision(
        kind="ins",
        text="extremely",
        author=_ADVISOR,
        date="2026-03-02T09:33:00Z",
        element_id="104",
        paragraph=1,
        after_text="is",
    ),
    Revision(
        kind="del",
        text="rapidly",
        author=_ADVISOR,
        date="2026-03-02T09:34:00Z",
        element_id="105",
        paragraph=2,
        anchor_text="rapidly",
    ),
    Revision(
        kind="ins",
        text="quickly",
        author=_ADVISOR,
        date="2026-03-02T09:35:00Z",
        element_id="106",
        paragraph=2,
        after_text="samples",
    ),
    Revision(
        kind="ins",
        text="xylophone and a distinctive clause",
        author=_STUDENT,
        date="2026-03-03T10:15:00Z",
        element_id="107",
        paragraph=3,
        after_text="row:",
    ),
)

_ROSTER = {
    _ADVISOR: ActorClaim(actor_kind="advisor", actor_id="advisor-1"),
    _STUDENT: ActorClaim(actor_kind="student", actor_id="student-1"),
}

_GRANT_ID = "grant-skill-1"


def _counts(**values: int) -> list[dict[str, Any]]:
    return [{"label": label, "count": count} for label, count in values.items()]


def _manifest_document(**overrides: Any) -> dict[str, Any]:
    """A manifest for this file's chain, with any field replaced."""
    document: dict[str, Any] = {
        "format": "labcairn.skill-manifest/1",
        "display_name": "advisor-2",
        "version": 1,
        "status": "draft",
        "source_project_count": 1,
        "source_version_count": 2,
        "feedback_event_count": 2,
        "revision_event_count": 6,
        "decision_count": 2,
        "edit_action_count": 1,
        "unplaced_change_count": 0,
        "project_ids": ["proj-1"],
        "version_ids": ["ver-1", "ver-2"],
        "consent_record_id": "consent-2026-12-15-01",
        "mentor_role_label": "mentor-a",
        "edit_kinds": _counts(insert=3, delete=3, move=0),
        "phrasing_moves": _counts(add=0, cut=0, compress=1, expand=1, reword=1, reorder=0),
        "decision_patterns": _counts(
            verdict_accepted=0,
            verdict_partly_accepted=0,
            verdict_rejected=1,
            verdict_pending=0,
            response_addressed=1,
            response_partially_addressed=0,
            response_not_addressed=0,
            response_pending=0,
            undecided=0,
        ),
        "provenance": [
            {"source_kind": "decision", "source_count": 2},
            {"source_kind": "edit_action", "source_count": 1},
            {"source_kind": "feedback_event", "source_count": 2},
            {"source_kind": "revision_event", "source_count": 6},
        ],
    }
    document.update(overrides)
    return document


_RECORD = """\
# Skill batch batch-2026-12-15-01 — mentor-a, 2026-12-15

**Type:** a dated acceptance record for one curation batch.
**Status:** verified.

## 1. The batch
- consent_record_id: consent-2026-12-15-01
- consent_date: 2026-12-14
- mentor_role_label: mentor-a
- signed_form_digest: sha256:9f2c
- project_ids: proj-1
- version_ids: ver-1, ver-2
- copies: mat-1 / sha256:aa11
- roster: roster-v3; advisor 1, student 1

## 2. The manifests and the import
- import_script: import-2026-12-15 / 1
- expected_revision_event_count: 6
- expected_feedback_event_count: 2
- expected_decision_count: 2
- expected_edit_action_count: 1
- expected_unplaced_change_count: 0
- staged_skill_id: 01930000-0000-7000-8000-00000000aa01
- production_skill_id: 01930000-0000-7000-8000-00000000aa02

## 3. The distillation
- distilled_by: operator-a
- source_project_count: 1
- source_version_count: 2
- feedback_event_count: 2
- revision_event_count: 6
- decision_count: 2
- edit_action_count: 1
- unplaced_change_count: 0

## 4. The verification
- checklist: passed
- differing_fields: none
- comparison: equal
- verdict: verified
- second_reader: none

## 5. Publication and retirement
- published_date: 2026-12-15
- published_skill_id: 01930000-0000-7000-8000-00000000aa02
- retired_date: none
- retired_skill_id: none
- retirement_reason: none
- members_told: mentor-a / email / 2026-12-15
"""


# --------------------------------------------------------------------------- #
# the world the commands read
# --------------------------------------------------------------------------- #


class _Harness:
    def __init__(self, client: TestClient, mailer: CapturingMailer) -> None:
        self.client = client
        self.mailer = mailer
        self.service_token = str(client.get("/session").json()["token"])

    def post(self, path: str, body: dict[str, object], session: str | None = None) -> Any:
        headers = {"Authorization": f"Bearer {self.service_token}"}
        if session is not None:
            headers[ACCOUNT_SESSION_HEADER] = session
        return self.client.post(path, json=body, headers=headers)

    def sign_up(self, destination: str, organization_name: str) -> dict[str, Any]:
        challenge = self.post(
            "/accounts/verifications", {"destination": destination, "purpose": "signup"}
        )
        assert challenge.status_code == 201, challenge.text
        message = self.mailer.last_to(destination)
        assert message is not None and message.code is not None
        response = self.post(
            "/accounts/signup",
            {
                "challenge_id": challenge.json()["challenge_id"],
                "code": message.code,
                "display_name": "Operator",
                "password": _PASSWORD,
                "organization_name": organization_name,
            },
        )
        assert response.status_code == 201, response.text
        return dict(response.json())


@pytest.fixture
def hosted_skill(env: StoreEnv, tmp_path: Path) -> Iterator[dict[str, Any]]:
    """A distilled skill in a hosted organization's store, and its ids."""
    built: ChainEnv = build_chain(
        env.store(),
        tmp_path / "workspace",
        comments=(a_comment("201"),),
        second_comments=(a_comment("202"),),
        paragraphs=_PARAGRAPHS,
        revisions=_REVISIONS,
    )
    from labcairn.application import record_feedback

    first = record_feedback(
        built.context, project_id=built.project_id, version_id=built.version_id, now=MOMENT
    )
    second = record_feedback(
        built.context,
        project_id=built.project_id,
        version_id=built.second_version_id,
        now=MOMENT,
    )
    recorded = record_revision_events(
        built.context,
        project_id=built.project_id,
        version_id=built.second_version_id,
        now=MOMENT,
    )
    answering = next(record for record in recorded if record.author == _ADVISOR)
    record_edits_from_revisions(
        built.context,
        project_id=built.project_id,
        version_id=built.second_version_id,
        version_edge_id=built.edge_id,
        actors=_ROSTER,
        answers={answering.revision_event_id: second[0].feedback_id},
        now=MOMENT,
    )
    record_response(
        built.context,
        response_link_id="rl-1",
        feedback_id=second[0].feedback_id,
        edit_action_id=edit_action_id_for(answering.revision_event_id),
        state="addressed",
        decided_by="user",
        decided_at=MOMENT,
        evidence_refs=("manuscript-2.docx",),
        now=MOMENT,
    )
    record_review_decision(
        built.context,
        project_id=built.project_id,
        feedback_id=first[0].feedback_id,
        verdict="rejected",
        operator="the-owner",
        decided_at=MOMENT,
    )
    from labcairn.db.models import AccessGrantRow, PaperProjectRow

    session = built.context.store.session
    session.add(
        AccessGrantRow(
            grant_id=_GRANT_ID,
            subject_ref=built.project_id,
            permission="store_read",
            purpose="read",
            scope=built.project_id,
            destination=None,
            granted_by="the-owner",
            granted_at=MOMENT,
            expires_at=None,
            state="active",
            withdrawn_at=None,
            withdrawn_by=None,
            withdrawal_reason=None,
        )
    )
    project = session.get(PaperProjectRow, built.project_id)
    assert project is not None
    project.consent_ref = _GRANT_ID
    session.commit()

    mailer = CapturingMailer()
    app = create_app(
        built.context,
        event_source=UnwiredEventSource(),
        accounts_mailer=mailer,
        skill_operators=(_OPERATOR_ADDRESS,),
    )
    with TestClient(app) as wired:
        harness = _Harness(wired, mailer)
        signed = harness.sign_up(_OPERATOR_ADDRESS, "Cairn Lab")
        token = str(signed["token"])
        organization_id = str(signed["account"]["organization"]["organization_id"])
        # **The consent comes first.** The library refuses a distillation no
        # consent covers — the mentor's consent is recorded before the first
        # read of a chain — so this fixture records one through the operator's
        # own route, exactly as the runbook's station 2 does.
        consent = harness.post(
            "/skills/consents",
            {
                "consent_record_id": "consent-2026-12-15-01",
                "mentor_role_label": "advisor-2",
                "scope": "style_distillation",
                "date": "2026-12-15",
                "recorded_by": "curator-a",
                "project_ids": [built.project_id],
                "version_ids": [built.version_id, built.second_version_id],
                "signed_form_digest": "a" * 64,
                "storage_ref": "consent-forms/2026-12-15/mentor-a.pdf",
            },
            session=token,
        )
        assert consent.status_code == 201, consent.text
        created = harness.post(
            "/skills",
            {"display_name": "advisor-2", "project_ids": [built.project_id]},
            session=token,
        )
        assert created.status_code == 201, created.text
        skill = created.json()

    # Local-first mode keeps accounts and tenant rows in one file, so the
    # organization row is already there; the store is moved into a deployment
    # root with the product's own adoption, and the command then opens it the
    # way a hosted request does.
    hosted_root = tmp_path / "hosted"
    adopt_workspace(
        source_root=env.db_path.parent, hosted_root=hosted_root, organization_id=organization_id
    )

    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(_manifest_document()), encoding="utf-8")
    record = tmp_path / "record.md"
    record.write_text(_RECORD, encoding="utf-8")
    yield {
        "hosted_root": hosted_root,
        "organization_id": organization_id,
        "skill_id": str(skill["skill_id"]),
        "manifest": manifest,
        "record": record,
        "workspace": tmp_path / "workspace",
    }


def _required_options(*path: str) -> list[str]:
    """The long options a command requires, read from the command tree.

    **Why the tree and not the output.** ``run_cli`` pins ``COLUMNS`` so a
    rendered table lays out the same way twice, but a *refusal* goes through
    Rich's error panel, whose wrapping can put a line break inside an option
    name. A witness that searched the panel for the name would fail on some
    widths for a reason that has nothing to do with the property.
    """
    from typer.main import get_command

    from labcairn.cli.commands import app

    command: Any = get_command(app)
    for name in path:
        command = command.commands[name]
    return sorted(
        option
        for parameter in command.params
        if getattr(parameter, "required", False)
        for option in getattr(parameter, "opts", ())
    )


def _compare(hosted: dict[str, Any], *extra: str) -> Any:
    return run_cli(
        "--workspace",
        str(hosted["workspace"]),
        "skills",
        "compare",
        "--skill",
        hosted["skill_id"],
        "--manifest",
        str(hosted["manifest"]),
        "--organization",
        hosted["organization_id"],
        "--hosted-root",
        str(hosted["hosted_root"]),
        "--json",
        *extra,
    )


# --------------------------------------------------------------------------- #
# O4 through the command
# --------------------------------------------------------------------------- #


def test_the_compare_command_agrees_when_the_manifest_is_the_skill_s(
    hosted_skill: dict[str, Any],
) -> None:
    """The skill the product distilled, against the manifest its batch carries."""
    result = _compare(hosted_skill)

    assert result.returncode == 0, result.stderr
    payload = result.json()
    assert payload["agrees"] is True
    assert payload["report"]["differing_fields"] == []
    assert payload["skill_id"] == hosted_skill["skill_id"]


def test_the_compare_command_exits_refused_when_a_field_differs(
    hosted_skill: dict[str, Any],
) -> None:
    """A difference is the gate's own exit code, not a report to finish reading."""
    hosted_skill["manifest"].write_text(
        json.dumps(_manifest_document(revision_event_count=7)), encoding="utf-8"
    )

    result = _compare(hosted_skill)

    assert result.returncode == 3, result.stdout
    payload = result.json()
    assert payload["agrees"] is False
    (difference,) = payload["report"]["differing_fields"]
    assert difference["field"] == "revision_event_count"
    assert difference["manifest_value"] == "7"
    assert difference["detail_value"] == "6"


def test_the_compare_command_will_not_guess_the_organization(
    hosted_skill: dict[str, Any],
) -> None:
    """A hosted deploy keeps one store per organization; the command names it or stops.

    **The option is required, so the refusal is the argument parser's.** A
    command that defaulted the organization would be reading a library nobody
    asked for, and the parser will not let it start without one.
    """
    result = run_cli(
        "--workspace",
        str(hosted_skill["workspace"]),
        "skills",
        "compare",
        "--skill",
        hosted_skill["skill_id"],
        "--manifest",
        str(hosted_skill["manifest"]),
        "--hosted-root",
        str(hosted_skill["hosted_root"]),
        "--json",
    )

    assert result.returncode == 2, result.stdout
    # **The property is read from the command tree, not from the error panel.**
    # The CLI renders its refusals through Rich at a wrapped width, and a wrap
    # that falls inside a phrase truncates it — so the option's name is asked
    # of the parser that requires it rather than looked for in the panel.
    assert "--organization" in _required_options("skills", "compare")


def test_the_compare_command_renders_a_table_without_json(
    hosted_skill: dict[str, Any],
) -> None:
    """The rendered form names the fields and the word "agrees"."""
    hosted_skill["manifest"].write_text(
        json.dumps(_manifest_document(decision_count=4)), encoding="utf-8"
    )

    result = run_cli(
        "--workspace",
        str(hosted_skill["workspace"]),
        "skills",
        "compare",
        "--skill",
        hosted_skill["skill_id"],
        "--manifest",
        str(hosted_skill["manifest"]),
        "--organization",
        hosted_skill["organization_id"],
        "--hosted-root",
        str(hosted_skill["hosted_root"]),
    )

    assert result.returncode == 3
    assert "decision_count" in result.stdout
    assert "agrees" in result.stdout


# --------------------------------------------------------------------------- #
# O6 through the command
# --------------------------------------------------------------------------- #


def test_the_batch_check_command_passes_a_clean_record(
    hosted_skill: dict[str, Any],
) -> None:
    """The template's own shape, and its counts in agreement."""
    result = run_cli(
        "skills",
        "batch-check",
        "--record",
        str(hosted_skill["record"]),
        "--manifest",
        str(hosted_skill["manifest"]),
        "--json",
    )

    assert result.returncode == 0, result.stderr
    payload = result.json()
    assert payload["batch_id"] == "batch-2026-12-15-01"
    assert payload["findings"] == []


def test_the_batch_check_command_refuses_a_missing_consent_id(
    hosted_skill: dict[str, Any],
) -> None:
    """§5.1: a batch with no consent record does not reach station 3."""
    hosted_skill["record"].write_text(
        _RECORD.replace("- consent_record_id: consent-2026-12-15-01\n", ""), encoding="utf-8"
    )

    result = run_cli(
        "skills",
        "batch-check",
        "--record",
        str(hosted_skill["record"]),
        "--json",
    )

    assert result.returncode == 3, result.stdout
    payload = result.json()
    assert payload["reason"] == "skill_batch_record_refused"
    assert "consent_record_id" in payload["message"]


#: The same run-time-assembled shape ``test_skill_batch_record.py`` uses: the
#: words are separate literals so the repository carries no adjacent pair.
_SYNTHETIC_GIVEN = "Rowan"
_SYNTHETIC_FAMILY = "Whitlock"
_SYNTHETIC_NAME = f"{_SYNTHETIC_GIVEN} {_SYNTHETIC_FAMILY}"


def test_the_batch_check_command_refuses_a_name_without_repeating_it(
    hosted_skill: dict[str, Any],
) -> None:
    """The refusal names the rule and not the person: a refusal is printed."""
    hosted_skill["record"].write_text(
        _RECORD.replace(
            "- distilled_by: operator-a", f"- distilled_by: operator-a, {_SYNTHETIC_NAME}"
        ),
        encoding="utf-8",
    )

    result = run_cli(
        "skills",
        "batch-check",
        "--record",
        str(hosted_skill["record"]),
        "--json",
    )

    assert result.returncode == 3, result.stdout
    assert result.json()["reason"] == "skill_batch_record_refused"
    assert _SYNTHETIC_GIVEN not in result.stdout
    assert _SYNTHETIC_FAMILY not in result.stdout


# --------------------------------------------------------------------------- #
# O4 and O6 as one station
# --------------------------------------------------------------------------- #


def test_the_verify_command_reports_both_halves_and_gates_on_either(
    hosted_skill: dict[str, Any],
) -> None:
    """The comparison and the record in one answer, with one exit code."""
    clean = run_cli(
        "--workspace",
        str(hosted_skill["workspace"]),
        "skills",
        "verify",
        "--skill",
        hosted_skill["skill_id"],
        "--manifest",
        str(hosted_skill["manifest"]),
        "--record",
        str(hosted_skill["record"]),
        "--organization",
        hosted_skill["organization_id"],
        "--hosted-root",
        str(hosted_skill["hosted_root"]),
        "--json",
    )
    assert clean.returncode == 0, clean.stderr
    assert clean.json()["holds"] is True
    assert clean.json()["record"]["holds"] is True

    hosted_skill["record"].write_text(
        _RECORD.replace("- decision_count: 2\n", "- decision_count: 5\n"), encoding="utf-8"
    )
    broken = run_cli(
        "--workspace",
        str(hosted_skill["workspace"]),
        "skills",
        "verify",
        "--skill",
        hosted_skill["skill_id"],
        "--manifest",
        str(hosted_skill["manifest"]),
        "--record",
        str(hosted_skill["record"]),
        "--organization",
        hosted_skill["organization_id"],
        "--hosted-root",
        str(hosted_skill["hosted_root"]),
        "--json",
    )
    assert broken.returncode == 3, broken.stdout
    payload = broken.json()
    assert payload["holds"] is False
    assert payload["comparison"]["agrees"] is True
    assert payload["record"]["holds"] is False


def test_the_compare_command_refuses_a_manifest_that_is_not_there(
    hosted_skill: dict[str, Any],
) -> None:
    """The manifest is read by the product's reader, and a missing file is a refusal."""
    hosted_skill["manifest"].unlink()

    result = _compare(hosted_skill)

    assert result.returncode == 3
    assert result.json()["reason"] == "skill_manifest_invalid"
