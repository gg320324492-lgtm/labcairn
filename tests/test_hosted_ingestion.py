"""The operator's curation batch: one mentor's hand into an organization's store.

**What is under test.** The curation runbook's station 1 for a hosted
organization: a batch manifest names copies outside the repository, the copies
enter the organization workspace and its ledger through the product's import
path, and the chain rows are the product's own writers' — project, version,
edge, revision event and edit action.

**The material is synthetic.** The two manuscripts are the corpus's generated
Word files; no real material is ingested, and no person's name is written into
a chain row — the roster turns the file's names into actor kinds and opaque
actor ids.

**Red by design.** Each refusal witness breaks one rule (a roster that misses
a name, a copy outside the root, changed bytes) and reads the refusal, then
checks that nothing was written.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from docx_fixtures import Fixture, Revision, write_fixture
from sqlalchemy import select

from labcairn.application.approvals import register_access_grant
from labcairn.application.context import ApplicationContext
from labcairn.application.tasks import create_task
from labcairn.db.models import (
    EditActionRow,
    PaperProjectRow,
    PaperVersionRow,
    RevisionEventRow,
    VersionEdgeRow,
)
from labcairn.db.repository import StoredApprovalLedger
from labcairn.hosted.errors import BatchIngestionRefusedError
from labcairn.hosted.ingestion import ingest_curation_batch
from labcairn.hosted.stores import HostedStores, OrganizationIdentity
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.permissions import Grant
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.integration

_ORGANIZATION = "org_one"

#: The marker's name and the student's, as the file records them. **They are
#: lookup keys for the roster and are never written into a chain row.**
_ADVISOR = "Prof. Lin"
_STUDENT = "Wang"

_PARAGRAPHS = (
    "The method estimates the parameter roughly from a single observation.",
    "The result is quite robust across the runs we tried.",
    "We processed the samples rapidly before the analysis.",
)

#: Three changes by two people: the marker compresses and expands, the
#: student inserts. The roster below answers both names.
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
        text="precisely",
        author=_ADVISOR,
        date="2026-03-02T09:31:00Z",
        element_id="102",
        paragraph=0,
        after_text="estimates",
    ),
    Revision(
        kind="ins",
        text="of course, ",
        author=_STUDENT,
        date="2026-03-03T10:15:00Z",
        element_id="103",
        paragraph=2,
        after_text="We",
    ),
)

#: The operator's roster: a name in a file is a string somebody typed, and the
#: operator says whose change it is. The ids are the operator's own handles.
_ROSTER = {
    _ADVISOR: {"actor_kind": "advisor", "actor_id": "advisor-1"},
    _STUDENT: {"actor_kind": "student", "actor_id": "student-1"},
}


def _provision(root: Path) -> None:
    """A hosted root with one organization, its store and its task."""
    stores = HostedStores(root)
    store = stores.store(_ORGANIZATION)
    try:
        stores.ensure_organization(
            OrganizationIdentity(
                _ORGANIZATION,
                "One organization",
                datetime(2026, 12, 15, 9, 0, tzinfo=UTC),
            ),
            store,
        )
        policy = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])
        created = create_task(
            store=store,
            policy=policy,
            workspace_root=stores.workspace_root(_ORGANIZATION),
            title="Hold the first batch.",
            goal=TaskGoal(
                objective="Hold the operator's first batch.",
                success_criterion="The batch's chain is readable.",
            ),
        )
        # **The project names a grant, and the grant is in the store.** The
        # batch reads a marked-up manuscript, and the writers ask the same
        # permission question every other material read asks. The grant is
        # the operator's, recorded before the batch runs.
        # **The organization's policy is the operator's, and this one allows
        # the batch to read the copies it imported.** The defaults deny
        # ``source.read``; a real deployment opts in when it accepts an
        # operator batch, and the witness below exercises the default
        # refusal separately.
        policy_path = root / _ORGANIZATION / ".labcairn" / "policy.json"
        policy_path.parent.mkdir(parents=True, exist_ok=True)
        policy_path.write_text(
            json.dumps({"rules": [{"effect": "allow", "pattern": "**"}]}),
            encoding="utf-8",
        )
        register_access_grant(
            ApplicationContext(
                workspace=created.workspace,
                store=store,
                policy=policy,
                ledger=StoredApprovalLedger(store.session),
            ),
            Grant(
                grant_id="grant-batch",
                subject_ref="proj-batch",
                permission="store_read",
                purpose="read",
                scope="proj-batch",
                destination=None,
                granted_by="operator",
                granted_at=datetime(2026, 1, 1, 0, 0, tzinfo=UTC),
                expires_at=None,
                state="active",
                withdrawn_at=None,
                withdrawn_by=None,
                withdrawal_reason=None,
            ),
        )
    finally:
        store.session.close()
        stores.close()


def _material(tmp_path: Path, *, revisions: tuple[Revision, ...] = _REVISIONS) -> Path:
    """Two generated manuscripts: the original, and the marked-up second."""
    root = tmp_path / "material"
    built = tmp_path / "built"
    root.mkdir()
    built.mkdir()
    first = Fixture(name="batch-first", paragraphs=_PARAGRAPHS)
    second = Fixture(name="batch-second", paragraphs=_PARAGRAPHS, revisions=revisions)
    (root / "paper-v1.docx").write_bytes(write_fixture(first, built).read_bytes())
    (root / "paper-v2.docx").write_bytes(write_fixture(second, built).read_bytes())
    return root


def _manifest(
    tmp_path: Path,
    material_root: Path,
    *,
    roster: dict[str, Any] | None = None,
    files: tuple[str, str] = ("paper-v1.docx", "paper-v2.docx"),
    batch_id: str = "batch-2026-12-15-01",
) -> Path:
    payload = {
        "batch_id": batch_id,
        "material_root": str(material_root),
        "projects": [
            {
                "project_id": "proj-batch",
                "workspace_id": "ws-batch",
                "subject_pseudonym": "mentor-a",
                "consent_ref": "grant-batch",
            }
        ],
        "versions": [
            {
                "version_id": "ver-batch-1",
                "project_id": "proj-batch",
                "file": files[0],
                "version_label_raw": "v1",
            },
            {
                "version_id": "ver-batch-2",
                "project_id": "proj-batch",
                "file": files[1],
                "version_label_raw": "v2",
            },
        ],
        "edges": [
            {
                "edge_id": "edge-batch-1",
                "project_id": "proj-batch",
                "parent_version_id": "ver-batch-1",
                "child_version_id": "ver-batch-2",
                "source": "evidence",
                "confidence": 1.0,
            }
        ],
        "roster": roster if roster is not None else _ROSTER,
    }
    path = tmp_path / f"{batch_id}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _counts(root: Path) -> dict[str, int]:
    """The chain rows the organization's store holds."""
    stores = HostedStores(root)
    store = stores.store(_ORGANIZATION)
    try:
        session = store.session
        return {
            "projects": len(session.scalars(select(PaperProjectRow)).all()),
            "versions": len(session.scalars(select(PaperVersionRow)).all()),
            "edges": len(session.scalars(select(VersionEdgeRow)).all()),
            "revisions": len(session.scalars(select(RevisionEventRow)).all()),
            "edits": len(session.scalars(select(EditActionRow)).all()),
        }
    finally:
        store.session.close()
        stores.close()


def test_a_batch_enters_the_organization_chain_through_the_products_writers(
    tmp_path: Path,
) -> None:
    """The batch writes the chain the distillation reads, and says what it wrote.

    Two versions and one human edge; the marked-up version's three tracked
    changes become three revision events, and the marker's and the student's
    changes become edit actions attributed through the roster. A second run
    is the same rows: the writers are idempotent, and a batch that duplicated
    them would make a style's counts depend on how many times it ran.

    Red by: writing the chain rows by hand, skipping the edge, or letting the
    second run insert the same rows again.
    """
    root = tmp_path / "hosted"
    _provision(root)
    material = _material(tmp_path)

    report = ingest_curation_batch(
        hosted_root=root,
        organization_id=_ORGANIZATION,
        manifest_path=_manifest(tmp_path, material),
    )
    assert (report.projects_recorded, report.versions_recorded, report.edges_recorded) == (
        1,
        2,
        1,
    )
    assert report.revision_event_count == 3
    assert report.edit_action_count == 3
    assert len(report.source_ids) == 2

    assert _counts(root) == {
        "projects": 1,
        "versions": 2,
        "edges": 1,
        "revisions": 3,
        "edits": 3,
    }

    again = ingest_curation_batch(
        hosted_root=root,
        organization_id=_ORGANIZATION,
        manifest_path=_manifest(tmp_path, material),
    )
    assert (again.projects_recorded, again.versions_recorded, again.edges_recorded) == (
        0,
        0,
        0,
    )
    assert (again.projects_present, again.versions_present, again.edges_present) == (1, 2, 1)
    assert _counts(root) == {
        "projects": 1,
        "versions": 2,
        "edges": 1,
        "revisions": 3,
        "edits": 3,
    }


def test_the_chain_records_actors_and_never_the_names_the_file_carries(
    tmp_path: Path,
) -> None:
    """The roster's kinds and ids are what the chain holds; the names are not.

    Red by: writing the file's author string into ``actor_id``.
    """
    root = tmp_path / "hosted"
    _provision(root)
    material = _material(tmp_path)
    ingest_curation_batch(
        hosted_root=root,
        organization_id=_ORGANIZATION,
        manifest_path=_manifest(tmp_path, material),
    )

    stores = HostedStores(root)
    store = stores.store(_ORGANIZATION)
    try:
        actions = store.session.scalars(select(EditActionRow)).all()
        assert {(row.actor_kind, row.actor_id) for row in actions} == {
            ("advisor", "advisor-1"),
            ("student", "student-1"),
        }
        for row in actions:
            assert _ADVISOR not in str(row.actor_id)
            assert _STUDENT not in str(row.actor_id)
    finally:
        store.session.close()
        stores.close()


def test_a_name_the_roster_does_not_name_refuses_the_batch_before_anything_is_written(
    tmp_path: Path,
) -> None:
    """The chain guesses nothing, and the refusal leaves no half import.

    The student's name is left out of the roster. The pre-flight reads the
    copies with the product's reader and refuses; the organization's store
    still holds no project, version, edge or chain row.

    Red by: checking the roster only inside the edits writer, after the
    project and version rows have already committed.
    """
    root = tmp_path / "hosted"
    _provision(root)
    material = _material(tmp_path)
    roster = {_ADVISOR: {"actor_kind": "advisor", "actor_id": "advisor-1"}}

    with pytest.raises(BatchIngestionRefusedError) as refused:
        ingest_curation_batch(
            hosted_root=root,
            organization_id=_ORGANIZATION,
            manifest_path=_manifest(tmp_path, material, roster=roster),
        )
    assert refused.value.reason == "batch_roster_missing_actor"
    assert _STUDENT in refused.value.detail

    assert _counts(root) == {
        "projects": 0,
        "versions": 0,
        "edges": 0,
        "revisions": 0,
        "edits": 0,
    }


def test_a_copy_outside_the_material_root_is_refused(tmp_path: Path) -> None:
    """A manifest path that climbs out of the operator's root is not a copy.

    Red by: joining the manifest's path without checking where it resolves.
    """
    root = tmp_path / "hosted"
    _provision(root)
    material = _material(tmp_path)
    outside = tmp_path / "outside.docx"
    outside.write_bytes((material / "paper-v2.docx").read_bytes())

    with pytest.raises(BatchIngestionRefusedError) as refused:
        ingest_curation_batch(
            hosted_root=root,
            organization_id=_ORGANIZATION,
            manifest_path=_manifest(tmp_path, material, files=("paper-v1.docx", "../outside.docx")),
        )
    assert refused.value.reason == "batch_material_outside_root"
    assert _counts(root)["versions"] == 0


def test_a_copy_whose_bytes_moved_under_its_name_is_refused(tmp_path: Path) -> None:
    """A version names the bytes it was recorded with.

    The first run records ``paper-v2.docx``; the second run's material root
    holds different bytes at the same relative path. Replacing the copy
    would make the ledger and the file disagree, so the batch refuses.

    Red by: copying over the existing destination without comparing.
    """
    root = tmp_path / "hosted"
    _provision(root)
    material = _material(tmp_path)
    ingest_curation_batch(
        hosted_root=root,
        organization_id=_ORGANIZATION,
        manifest_path=_manifest(tmp_path, material),
    )

    changed = tmp_path / "material-changed"
    changed.mkdir()
    (changed / "paper-v1.docx").write_bytes((material / "paper-v1.docx").read_bytes())
    other = Fixture(name="batch-other", paragraphs=_PARAGRAPHS, revisions=())
    (changed / "paper-v2.docx").write_bytes(
        write_fixture(other, tmp_path / "built-changed").read_bytes()
    )

    with pytest.raises(BatchIngestionRefusedError) as refused:
        ingest_curation_batch(
            hosted_root=root,
            organization_id=_ORGANIZATION,
            manifest_path=_manifest(tmp_path, changed, batch_id="batch-2026-12-15-02"),
        )
    assert refused.value.reason == "batch_material_changed"


def test_an_unprovisioned_organization_is_refused_not_invented(tmp_path: Path) -> None:
    """A batch enters a store the deployment holds; it does not create one.

    Red by: letting ``HostedStores.store`` migrate a fresh file for any id
    the caller names.
    """
    root = tmp_path / "hosted"
    root.mkdir()
    material = _material(tmp_path)
    with pytest.raises(BatchIngestionRefusedError) as refused:
        ingest_curation_batch(
            hosted_root=root,
            organization_id="org_missing",
            manifest_path=_manifest(tmp_path, material),
        )
    assert refused.value.reason == "organization_not_provisioned"
    assert not (root / "org_missing.db").exists()
