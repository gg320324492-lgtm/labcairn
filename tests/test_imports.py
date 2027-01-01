"""The import state machine, witnessed end to end against real bytes.

**One upload, eight recorded steps.** The witnesses here drive the service's
own routes with a real Markdown manuscript and a real commented DOCX, and
read the persisted job back after a restart. They cover the claims the import
card makes: the same bytes are the same import, a failure records the step
and a diagnostic id, a retry resumes rather than starting over, a hosted
organization's import lands only in that organization's workspace, and a
non-DOCX manuscript is read or explicitly disclosed rather than drawn as a
blank column.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import zipfile
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from feedback_chain_fixtures import PARAGRAPH, build_chain
from hosted_support import HostedHarness
from hosted_support import hosted as _hosted
from sqlalchemy import func, select
from store_support import StoreEnv, ensure_workspace
from store_support import env as _shared_env

from labcairn.api.app import create_app
from labcairn.application import list_tasks, read_task_state
from labcairn.application.context import ApplicationContext
from labcairn.application.imports import IMPORT_STEPS
from labcairn.application.tasks import create_task
from labcairn.application.titles import TITLE_FROM_CONTENT
from labcairn.db.models import PaperVersionRow, TaskRow, WorkspaceRow
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.capabilities import CapabilityId
from labcairn.security.policy import Permission, PermissionPolicy, Rule
from labcairn.workspace.roots import Workspace

pytestmark = pytest.mark.integration

env = _shared_env
hosted = _hosted


def _allow_all() -> PermissionPolicy:
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


def _deny_source_inventory() -> PermissionPolicy:
    return PermissionPolicy.from_rules(
        [
            Rule(
                effect=Permission.DENY,
                pattern="**",
                capabilities=frozenset({CapabilityId.SOURCE_INVENTORY.value}),
            ),
            Rule(effect=Permission.ALLOW, pattern="**"),
        ]
    )


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


def _make_context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    store = env.store()
    created = create_task(
        store=store,
        policy=_allow_all(),
        workspace_root=workspace_root,
        title="Import test task",
        goal=TaskGoal(
            objective="Import a manuscript and list its review round.",
            success_criterion="The import job succeeds and the round is listed.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=_allow_all(),
        ledger=ApprovalLedger(),
    )


@pytest.fixture
def context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    return _make_context(env, workspace_root)


def _auth(client: TestClient) -> dict[str, str]:
    token = client.get("/session").json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _selecting() -> Any:
    """A selector that validates the task and binds the request's context to it."""

    def select(
        base: ApplicationContext,
        request_context: ApplicationContext,
        task_id: Any,
    ) -> ApplicationContext:
        workspace = replace(request_context.workspace, task_id=task_id)
        read_task_state(replace(request_context, workspace=workspace))
        return replace(base, workspace=workspace)

    return select


def _payload(filename: str, content: bytes, **extra: Any) -> dict[str, Any]:
    return {
        "filename": filename,
        "content_base64": base64.b64encode(content).decode("ascii"),
        **extra,
    }


def _docx_with_comment() -> bytes:
    """A minimal DOCX with one paragraph and one comment."""
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body><w:p><w:r><w:t>First paragraph of the manuscript.</w:t></w:r></w:p>"
        "</w:body></w:document>"
    )
    comments = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:comment w:id="1" w:author="Reviewer" w:date="2026-01-01T00:00:00Z">'
        "<w:p><w:r><w:t>Please name the baseline.</w:t></w:r></w:p></w:comment></w:comments>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", document)
        archive.writestr("word/comments.xml", comments)
    return buffer.getvalue()


def _docx_without_document_part() -> bytes:
    """A zip that is not a Word document: it has no ``word/document.xml``."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("hello.txt", "hello")
    return buffer.getvalue()


_BAD_DOCX_CASES = (
    pytest.param(b"this is not a zip file at all", "not a Word document", id="not-a-zip"),
    pytest.param(_docx_without_document_part(), "word/document.xml", id="missing-document-part"),
)


def test_import_markdown_runs_every_step_and_lists_the_round(
    env: StoreEnv, workspace_root: Path
) -> None:
    context = _make_context(env, workspace_root)
    content = b"# Synthetic benchmark\n\nParagraph one.\n"
    with TestClient(create_app(context)) as client:
        headers = _auth(client)
        preview = client.get("/imports/context", params={"filename": "benchmark.md"})
        assert preview.status_code == 200, preview.text
        body = preview.json()
        assert body["workspace_path"] == str(context.workspace.selected_root)
        assert body["source_root"] == str(workspace_root.resolve() / "materials")
        assert body["target_path"].endswith("benchmark.md")
        assert body["workspace_ready"] is True
        assert body["project_name"] == "benchmark"
        assert ".md" in body["supported_extensions"]
        assert body["max_source_bytes"] > 0
        assert "browser" in body["input_methods"]

        response = client.post("/imports", json=_payload("benchmark.md", content), headers=headers)
        assert response.status_code == 201, response.text
        job = response.json()
        assert job["state"] == "succeeded"
        assert [step["name"] for step in job["steps"]] == list(IMPORT_STEPS)
        assert all(step["state"] == "succeeded" for step in job["steps"])
        assert job["notice"] == "non_docx_no_comments"
        assert job["source_sha256"] == hashlib.sha256(content).hexdigest()
        assert job["comment_count"] == 0
        assert job["round_created_at"] is not None
        assert (workspace_root / "materials" / "benchmark.md").read_bytes() == content

        listed = client.get("/imports").json()["imports"]
        assert [item["import_id"] for item in listed] == [job["import_id"]]
        read = client.get(f"/imports/{job['import_id']}").json()
        assert read["project_id"] == job["project_id"]
        assert read["version_id"] == job["version_id"]


def test_import_records_the_import_stage_and_plan_for_its_task(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The import's task reports the completed import step the rail reads.

    The web import and the CLI import run the same chain; a successful job
    writes the plan's `import` stage row once, so the result page, the
    review desk's phase rail and `GET /plan` all agree that the import is
    complete. A duplicate request returns the same task and does not add a
    second row.
    """
    context = _make_context(env, workspace_root)
    content = b"# Plan consistency\n\nImported once.\n"
    payload = _payload("plan.md", content)
    with TestClient(create_app(context, select_task=_selecting())) as client:
        headers = _auth(client)
        first = client.post("/imports", json=payload, headers=headers)
        assert first.status_code == 201, first.text
        job = first.json()
        assert job["state"] == "succeeded", job
        assert job["task_id"] != str(context.task_id)

        selected = client.post("/task/select", json={"task_id": job["task_id"]}, headers=headers)
        assert selected.status_code == 200, selected.text
        assert selected.json()["task_id"] == job["task_id"]
        assert client.get("/health").json()["task_id"] == job["task_id"]

        plan = client.get("/plan").json()
        assert {step["stage"]: step["status"] for step in plan["steps"]} == {
            "import": "completed",
            "suggest": "pending",
            "apply": "pending",
            "export": "pending",
        }
        state = client.get("/task").json()
        import_rows = [stage for stage in state["stages"] if stage["name"] == "import"]
        assert len(import_rows) == 1
        assert import_rows[0]["status"] == "completed"
        steps = client.get("/steps").json()
        assert [(item["stage"]["name"], item["stage"]["status"]) for item in steps] == [
            ("import", "completed")
        ]

        repeated = client.post("/imports", json=payload, headers=headers)
        assert repeated.status_code == 201, repeated.text
        duplicate = repeated.json()
        assert duplicate["duplicate"] is True
        assert duplicate["task_id"] == job["task_id"]
        selected_again = client.post(
            "/task/select", json={"task_id": duplicate["task_id"]}, headers=headers
        )
        assert selected_again.status_code == 200, selected_again.text
        assert client.get("/health").json()["task_id"] == job["task_id"]
        assert {step["stage"]: step["status"] for step in client.get("/plan").json()["steps"]} == {
            "import": "completed",
            "suggest": "pending",
            "apply": "pending",
            "export": "pending",
        }
        import_rows = [
            stage for stage in client.get("/task").json()["stages"] if stage["name"] == "import"
        ]
        assert len(import_rows) == 1


def test_failed_import_task_is_selectable_and_reports_pending_plan(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A failed import still names its task, and selecting it answers its plan.

    The result page binds the service to the task the failed job created; the
    plan reports the import as pending because the manuscript was not
    imported, and the task's runtime record holds no completed import row.
    """
    context = _make_context(env, workspace_root)
    with TestClient(create_app(context, select_task=_selecting())) as client:
        headers = _auth(client)
        response = client.post(
            "/imports",
            json=_payload("broken.docx", _docx_without_document_part()),
            headers=headers,
        )
        assert response.status_code == 201, response.text
        job = response.json()
        assert job["state"] == "failed"
        assert job["error_code"] == "import_ingest_failed"
        assert job["task_id"] is not None
        assert job["task_id"] != str(context.task_id)

        selected = client.post("/task/select", json={"task_id": job["task_id"]}, headers=headers)
        assert selected.status_code == 200, selected.text
        assert client.get("/health").json()["task_id"] == job["task_id"]
        assert {step["stage"]: step["status"] for step in client.get("/plan").json()["steps"]} == {
            "import": "pending",
            "suggest": "pending",
            "apply": "pending",
            "export": "pending",
        }
        assert [
            stage for stage in client.get("/task").json()["stages"] if stage["name"] == "import"
        ] == []


def test_import_creates_its_own_task_and_leaves_the_selected_task_alone(
    env: StoreEnv, tmp_path: Path
) -> None:
    chain = build_chain(env.store(), tmp_path / "workspace")
    existing_task_id = str(chain.context.task_id)
    before = read_task_state(chain.context)
    assert before.task.display_title == PARAGRAPH
    chain.context.store.session.commit()
    content = b"# Synthetic manuscript: indoor plants and attention\n\nOpening paragraph.\n"
    with TestClient(create_app(chain.context)) as client:
        response = client.post(
            "/imports", json=_payload("synthetic.md", content), headers=_auth(client)
        )
        assert response.status_code == 201, response.text
        job = response.json()
        assert job["state"] == "succeeded", job
        assert job["task_id"] is not None
        assert job["task_id"] != existing_task_id
        assert job["source_id"] is not None

        cards = client.get("/projects/cards").json()
        card = next(item for item in cards if item["project_id"] == job["project_id"])
        assert card["title"] == "Synthetic manuscript: indoor plants and attention"
        assert card["title_source"] == TITLE_FROM_CONTENT

    chain.context.store.session.expire_all()
    after = read_task_state(chain.context)
    assert after.task.bound_source_ids == before.task.bound_source_ids
    assert job["source_id"] not in {str(source_id) for source_id in after.task.bound_source_ids}
    assert after.task.display_title == before.task.display_title == PARAGRAPH

    tasks = {str(task.task_id): task for task in list_tasks(chain.context)}
    imported = tasks[job["task_id"]]
    assert job["source_id"] in {str(source_id) for source_id in imported.bound_source_ids}
    assert imported.display_title == "Synthetic manuscript: indoor plants and attention"
    assert imported.display_title_source == TITLE_FROM_CONTENT


def test_import_targets_an_explicit_task_only_when_named(
    env: StoreEnv, workspace_root: Path
) -> None:
    context = _make_context(env, workspace_root)
    content = b"# Explicit target\n\nBound where asked.\n"
    with TestClient(create_app(context)) as client:
        response = client.post(
            "/imports",
            json=_payload("explicit.md", content, task_id=str(context.task_id)),
            headers=_auth(client),
        )
        assert response.status_code == 201, response.text
        job = response.json()
        assert job["state"] == "succeeded", job
        assert job["task_id"] == str(context.task_id)

    context.store.session.expire_all()
    state = read_task_state(context)
    assert job["source_id"] in {str(source_id) for source_id in state.task.bound_source_ids}
    assert state.task.display_title == "Explicit target"


def test_import_docx_extracts_and_locates_its_comments(env: StoreEnv, workspace_root: Path) -> None:
    context = _make_context(env, workspace_root)
    content = _docx_with_comment()
    with TestClient(create_app(context)) as client:
        response = client.post(
            "/imports", json=_payload("commented.docx", content), headers=_auth(client)
        )
        assert response.status_code == 201, response.text
        job = response.json()
        assert job["state"] == "succeeded", job
        assert job["source_kind"] == "docx"
        assert job["comment_count"] == 1
        assert job["opinion_count"] == 1
        assert job["notice"] in {None, "no_comments"}
        assert job["round_created_at"] is not None


@pytest.mark.parametrize(("content", "problem"), _BAD_DOCX_CASES)
def test_import_refuses_a_wholly_unreadable_docx(
    env: StoreEnv, workspace_root: Path, content: bytes, problem: str
) -> None:
    context = _make_context(env, workspace_root)
    with TestClient(create_app(context)) as client:
        response = client.post(
            "/imports",
            json=_payload("not_a_docx_v2.docx", content),
            headers=_auth(client),
        )
        assert response.status_code == 201, response.text
        job = response.json()
        assert job["state"] == "failed"
        assert job["error_code"] == "import_ingest_failed"
        assert job["diagnostic_id"].startswith("diag-")
        assert problem in job["error_message"]
        assert job["comment_count"] == 0
        assert job["opinion_count"] == 0
        assert job["round_created_at"] is None
        assert job["notice"] is None
        steps = {step["name"]: step for step in job["steps"]}
        assert steps["copy"]["state"] == "succeeded"
        assert steps["task"]["state"] == "succeeded"
        assert steps["project"]["state"] == "succeeded"
        assert steps["ingest"]["state"] == "failed"
        assert steps["ingest"]["error_code"] == "import_ingest_failed"
        assert steps["ingest"]["diagnostic_id"] == job["diagnostic_id"]
        assert steps["version"]["state"] == "pending"
        assert client.get("/review/rounds", headers=_auth(client)).json() == []


def test_same_named_import_preview_and_job_name_the_saved_file(
    env: StoreEnv, workspace_root: Path
) -> None:
    context = _make_context(env, workspace_root)
    materials = workspace_root / "materials"
    original = b"existing bytes"
    (materials / "benchmark.md").write_bytes(original)
    content = b"# New\n\nDifferent bytes.\n"
    with TestClient(create_app(context)) as client:
        preview = client.get("/imports/context", params={"filename": "benchmark.md"})
        assert preview.status_code == 200, preview.text
        assert preview.json()["target_name"] == "benchmark (2).md"
        assert preview.json()["target_path"].endswith("benchmark (2).md")

        same = client.get(
            "/imports/context",
            params={
                "filename": "benchmark.md",
                "content_sha256": hashlib.sha256(original).hexdigest(),
            },
        )
        assert same.json()["target_name"] == "benchmark.md"

        response = client.post(
            "/imports",
            json=_payload("benchmark.md", content),
            headers=_auth(client),
        )
        assert response.status_code == 201, response.text
        job = response.json()
        assert job["state"] == "succeeded", job
        assert job["filename"] == "benchmark.md"
        assert job["target_name"] == "benchmark (2).md"
        assert job["target_path"].endswith("benchmark (2).md")
    assert (materials / "benchmark.md").read_bytes() == original
    assert (materials / "benchmark (2).md").read_bytes() == content


def test_imported_markdown_is_read_into_the_review_desk_with_a_gap_notice(
    env: StoreEnv, workspace_root: Path
) -> None:
    context = _make_context(env, workspace_root)
    content = b"# Title\n\nFirst paragraph.\n\n## Section\n\nSecond paragraph.\n"
    with TestClient(create_app(context)) as client:
        job = client.post(
            "/imports", json=_payload("benchmark.md", content), headers=_auth(client)
        ).json()
        assert job["state"] == "succeeded", job
        response = client.get(
            "/review/manuscript",
            params={"project_id": job["project_id"], "version_id": job["version_id"]},
        )
        assert response.status_code == 200, response.text
        manuscript = response.json()
        assert manuscript["source_kind"] == "markdown"
        assert manuscript["notice"] == "non_docx_no_comments"
        paragraphs = [
            block["paragraph"]
            for block in manuscript["blocks"]
            if block["block_kind"] == "paragraph"
        ]
        texts = [paragraph["text"] for paragraph in paragraphs]
        assert "First paragraph." in texts
        assert "Second paragraph." in texts
        assert [p["heading_level"] for p in paragraphs if p["heading_level"]] == [1, 2]


def test_imported_docx_is_read_into_the_review_desk(env: StoreEnv, workspace_root: Path) -> None:
    context = _make_context(env, workspace_root)
    with TestClient(create_app(context)) as client:
        job = client.post(
            "/imports",
            json=_payload("commented.docx", _docx_with_comment()),
            headers=_auth(client),
        ).json()
        assert job["state"] == "succeeded", job
        response = client.get(
            "/review/manuscript",
            params={"project_id": job["project_id"], "version_id": job["version_id"]},
        )
        assert response.status_code == 200, response.text
        manuscript = response.json()
        assert manuscript["source_kind"] == "docx"
        assert manuscript["notice"] is None
        texts = [
            block["paragraph"]["text"]
            for block in manuscript["blocks"]
            if block["block_kind"] == "paragraph"
        ]
        assert "First paragraph of the manuscript." in texts


def test_import_is_idempotent_across_repeated_requests_and_restart(
    env: StoreEnv, workspace_root: Path
) -> None:
    context = _make_context(env, workspace_root)
    content = b"# Repeat\n\nSame bytes.\n"
    payload = _payload("repeat.md", content)
    with TestClient(create_app(context)) as client:
        headers = _auth(client)
        first = client.post("/imports", json=payload, headers=headers).json()
        assert first["state"] == "succeeded"
        assert first["task_id"] != str(context.task_id)
        env.session.expire_all()
        task_count = env.session.scalar(select(func.count()).select_from(TaskRow))
        version_count = env.session.scalar(select(func.count()).select_from(PaperVersionRow))
        env.session.commit()
        second = client.post("/imports", json=payload, headers=headers).json()
        assert second["import_id"] == first["import_id"]
        assert second["project_id"] == first["project_id"]
        assert second["version_id"] == first["version_id"]
        assert second["task_id"] == first["task_id"]
        assert second["steps"] == first["steps"]
        env.session.expire_all()
        assert env.session.scalar(select(func.count()).select_from(TaskRow)) == task_count
        assert (
            env.session.scalar(select(func.count()).select_from(PaperVersionRow)) == version_count
        )
        env.session.commit()

    context.store.session.commit()
    with TestClient(create_app(context)) as client:
        read = client.get(f"/imports/{first['import_id']}")
        assert read.status_code == 200, read.text
        assert read.json()["state"] == "succeeded"
        again = client.post("/imports", json=payload, headers=_auth(client)).json()
        assert again["import_id"] == first["import_id"]
        assert again["task_id"] == first["task_id"]
        assert again["state"] == "succeeded"
    env.session.expire_all()
    assert env.session.scalar(select(func.count()).select_from(TaskRow)) == task_count
    assert env.session.scalar(select(func.count()).select_from(PaperVersionRow)) == version_count
    env.session.commit()


def test_repeated_import_is_idempotent_when_a_workspace_names_the_selected_task(
    env: StoreEnv, workspace_root: Path
) -> None:
    context = _make_context(env, workspace_root)
    row = ensure_workspace(
        env.session, "selected-workspace", root_dir="workspaces/selected-workspace"
    )
    assert row is not None
    row.current_task_id = str(context.task_id)
    env.session.commit()
    content = b"# Named workspace\n\nSame bytes.\n"
    payload = _payload("named.md", content)
    with TestClient(create_app(context)) as client:
        headers = _auth(client)
        first = client.post("/imports", json=payload, headers=headers).json()
        second = client.post("/imports", json=payload, headers=headers).json()
        assert first["state"] == "succeeded"
        assert second["import_id"] == first["import_id"]
        assert second["task_id"] == first["task_id"]
        assert first["task_id"] != str(context.task_id)
    env.session.expire_all()
    assert env.session.scalar(select(func.count()).select_from(TaskRow)) == 2
    assert env.session.scalar(select(func.count()).select_from(PaperVersionRow)) == 1
    env.session.commit()
    state = read_task_state(context)
    assert state.task.bound_source_ids == ()
    assert state.task.display_title is None


def test_import_resumes_from_the_failed_step(env: StoreEnv, workspace_root: Path) -> None:
    context = _make_context(env, workspace_root)
    content = b"# Resume\n\nRetry after a refusal.\n"
    payload = _payload("resume.md", content)
    denied = replace(context, policy=_deny_source_inventory())
    with TestClient(create_app(denied)) as client:
        failed = client.post("/imports", json=payload, headers=_auth(client)).json()
        assert failed["state"] == "failed"
        assert failed["error_code"] == "import_ingest_failed"
        assert failed["diagnostic_id"].startswith("diag-")
        assert failed["task_id"] is not None
        assert failed["task_id"] != str(context.task_id)
        steps = {step["name"]: step for step in failed["steps"]}
        assert steps["copy"]["state"] == "succeeded"
        assert steps["task"]["state"] == "succeeded"
        assert steps["project"]["state"] == "succeeded"
        assert steps["ingest"]["state"] == "failed"
        assert steps["ingest"]["error_code"] == "import_ingest_failed"
        assert steps["ingest"]["diagnostic_id"] == failed["diagnostic_id"]
        assert steps["version"]["state"] == "pending"

    context.store.session.commit()
    allowed = replace(context, policy=_allow_all())
    with TestClient(create_app(allowed)) as client:
        resumed = client.post("/imports", json=payload, headers=_auth(client)).json()
        assert resumed["state"] == "succeeded", resumed
        assert resumed["import_id"] == failed["import_id"]
        assert resumed["task_id"] == failed["task_id"]
        steps = {step["name"]: step for step in resumed["steps"]}
        assert steps["copy"]["state"] == "succeeded"
        assert steps["copy"]["detail"] == "copied 33 bytes"
        assert steps["task"]["state"] == "succeeded"
        assert steps["task"]["detail"] == "created task"
        assert steps["project"]["state"] == "succeeded"
        assert steps["ingest"]["state"] == "succeeded"
        assert resumed["diagnostic_id"] is None
    env.session.expire_all()
    assert env.session.scalar(select(func.count()).select_from(TaskRow)) == 2
    assert env.session.scalar(select(func.count()).select_from(PaperVersionRow)) == 1
    env.session.commit()


def test_a_500_carries_a_reason_and_a_diagnostic_id(context: ApplicationContext) -> None:
    app = create_app(context)

    @app.get("/_test_boom")
    def _boom() -> None:
        raise RuntimeError("the store could not be read")

    with TestClient(app) as wired:
        response = wired.get("/_test_boom")
    assert response.status_code == 500
    payload = response.json()
    assert payload["reason"] == "internal_error"
    assert payload["diagnostic_id"].startswith("diag-")
    assert response.headers["X-LabCairn-Diagnostic-Id"] == payload["diagnostic_id"]


def test_import_refuses_unsupported_empty_and_malformed_uploads(
    env: StoreEnv, workspace_root: Path
) -> None:
    context = _make_context(env, workspace_root)
    with TestClient(create_app(context)) as client:
        headers = _auth(client)
        bad_extension = client.post(
            "/imports", json=_payload("notes.txt", b"hello"), headers=headers
        )
        assert bad_extension.status_code == 403
        assert bad_extension.json()["reason"] == "import_unsupported_file"
        csv = client.post(
            "/imports", json=_payload("data.csv", b"sample_id,value\n1,2\n"), headers=headers
        )
        assert csv.status_code == 403
        assert csv.json()["reason"] == "import_unsupported_file"
        empty = client.post("/imports", json=_payload("notes.md", b""), headers=headers)
        assert empty.status_code == 403
        assert empty.json()["reason"] == "import_empty"
        empty_docx = client.post("/imports", json=_payload("empty.docx", b""), headers=headers)
        assert empty_docx.status_code == 403
        assert empty_docx.json()["reason"] == "import_empty"
        malformed = client.post(
            "/imports",
            json={"filename": "notes.md", "content_base64": "not base64!"},
            headers=headers,
        )
        assert malformed.status_code == 403
        assert malformed.json()["reason"] == "import_content_invalid"


def test_import_context_names_a_missing_workspace_and_remedy(
    env: StoreEnv, workspace_root: Path, tmp_path: Path
) -> None:
    from labcairn.application.imports import import_context

    context = _make_context(env, workspace_root)
    missing = tmp_path / "missing-workspace"
    broken = replace(
        context,
        workspace=Workspace(selected_root=missing, task_id=context.task_id, roots=()),
    )
    preview = import_context(broken, filename="paper.md")
    assert preview.workspace_ready is False
    assert preview.remedy == "workspace_missing"
    assert preview.workspace_path == str(missing)
    context.store.session.rollback()

    empty = tmp_path / "empty-workspace"
    empty.mkdir()
    uninitialised = replace(
        context,
        workspace=Workspace(selected_root=empty, task_id=context.task_id, roots=()),
    )
    with TestClient(create_app(uninitialised)) as client:
        response = client.get("/imports/context", params={"filename": "paper.md"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["workspace_ready"] is False
    assert body["remedy"] == "workspace_not_initialised"
    assert body["workspace_path"] == str(empty)


def test_cli_import_runs_the_same_chain(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from labcairn.cli import app

    runner = CliRunner()
    root = tmp_path / "workspace"
    initialised = runner.invoke(app, ["--workspace", str(root), "init"])
    assert initialised.exit_code == 0, initialised.output
    created = runner.invoke(
        app,
        [
            "--workspace",
            str(root),
            "task",
            "create",
            "--title",
            "Import task",
            "--objective",
            "Import a manuscript.",
            "--criterion",
            "The round is listed.",
            "--json",
        ],
    )
    assert created.exit_code == 0, created.output
    source = tmp_path / "benchmark.md"
    source.write_text("# CLI\n\nParagraph.\n", encoding="utf-8")
    imported = runner.invoke(
        app,
        ["--workspace", str(root), "import", str(source), "--json"],
    )
    assert imported.exit_code == 0, imported.output
    job = json.loads(imported.stdout)
    assert job["state"] == "succeeded"
    assert job["notice"] == "non_docx_no_comments"
    assert (root / "materials" / "benchmark.md").is_file()


def test_cli_import_selects_the_task_it_created(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from labcairn.cli import app
    from labcairn.cli.workspace import locate, read_config

    runner = CliRunner()
    root = tmp_path / "workspace"
    assert runner.invoke(app, ["--workspace", str(root), "init"]).exit_code == 0
    created = runner.invoke(
        app,
        [
            "--workspace",
            str(root),
            "task",
            "create",
            "--title",
            "Old task",
            "--objective",
            "Import a manuscript.",
            "--criterion",
            "The round is listed.",
            "--json",
        ],
    )
    assert created.exit_code == 0, created.output
    old_task_id = json.loads(created.stdout)["task_id"]
    source = tmp_path / "benchmark.md"
    source.write_text("# CLI\n\nParagraph.\n", encoding="utf-8")
    imported = runner.invoke(
        app,
        ["--workspace", str(root), "import", str(source), "--json"],
    )
    assert imported.exit_code == 0, imported.output
    job = json.loads(imported.stdout)
    assert job["task_id"] != old_task_id
    assert read_config(locate(root)).current_task == job["task_id"]
    status = runner.invoke(
        app,
        ["--workspace", str(root), "task", "status", "--json"],
    )
    assert status.exit_code == 0, status.output
    assert json.loads(status.stdout)["task"]["task_id"] == job["task_id"]


def test_cli_import_creates_its_task_in_a_fresh_workspace(tmp_path: Path) -> None:
    """A fresh workspace has no current task, and import still makes its own.

    The import command used to ask the selector for a task before the import
    created one, so a workspace that had just been initialised refused with
    ``task_not_selected``. The pending binding lets the import run without a
    placeholder task id, and the task it creates becomes the current task.
    """
    from typer.testing import CliRunner

    from labcairn.cli import app
    from labcairn.cli.workspace import locate, read_config

    runner = CliRunner()
    root = tmp_path / "workspace"
    initialised = runner.invoke(app, ["--workspace", str(root), "init"])
    assert initialised.exit_code == 0, initialised.output
    assert read_config(locate(root)).current_task is None

    source = tmp_path / "fresh.md"
    source.write_text("# Fresh\n\nParagraph.\n", encoding="utf-8")
    imported = runner.invoke(app, ["--workspace", str(root), "import", str(source), "--json"])
    assert imported.exit_code == 0, imported.output
    job = json.loads(imported.stdout)
    assert job["state"] == "succeeded"
    assert job["task_id"] is not None
    assert read_config(locate(root)).current_task == job["task_id"]
    assert (root / "materials" / "fresh.md").is_file()

    status = runner.invoke(app, ["--workspace", str(root), "task", "status", "--json"])
    assert status.exit_code == 0, status.output
    assert json.loads(status.stdout)["task"]["task_id"] == job["task_id"]

    output_tasks = sorted(path.name for path in (root / "output").iterdir() if path.is_dir())
    assert output_tasks == [job["task_id"]], (
        "the pending binding must not leave a placeholder output directory behind"
    )


def test_cli_import_with_task_targets_that_task(tmp_path: Path) -> None:
    """An explicit ``--task`` still imports into the task the caller named."""
    from typer.testing import CliRunner

    from labcairn.cli import app

    runner = CliRunner()
    root = tmp_path / "workspace"
    assert runner.invoke(app, ["--workspace", str(root), "init"]).exit_code == 0
    created = runner.invoke(
        app,
        [
            "--workspace",
            str(root),
            "task",
            "create",
            "--title",
            "Named task",
            "--objective",
            "Import into a named task.",
            "--criterion",
            "The round is listed.",
            "--json",
        ],
    )
    assert created.exit_code == 0, created.output
    task_id = json.loads(created.stdout)["task_id"]
    source = tmp_path / "named.md"
    source.write_text("# Named\n\nParagraph.\n", encoding="utf-8")
    imported = runner.invoke(
        app,
        ["--workspace", str(root), "import", str(source), "--task", task_id, "--json"],
    )
    assert imported.exit_code == 0, imported.output
    job = json.loads(imported.stdout)
    assert job["state"] == "succeeded"
    assert job["task_id"] == task_id


@pytest.mark.parametrize(("content", "problem"), _BAD_DOCX_CASES)
def test_cli_import_refuses_a_wholly_unreadable_docx(
    tmp_path: Path, content: bytes, problem: str
) -> None:
    from typer.testing import CliRunner

    from labcairn.cli import app
    from labcairn.cli.commands import EXIT_REFUSED

    runner = CliRunner()
    root = tmp_path / "workspace"
    assert runner.invoke(app, ["--workspace", str(root), "init"]).exit_code == 0
    created = runner.invoke(
        app,
        [
            "--workspace",
            str(root),
            "task",
            "create",
            "--title",
            "Import task",
            "--objective",
            "Import a manuscript.",
            "--criterion",
            "The round is listed.",
            "--json",
        ],
    )
    assert created.exit_code == 0, created.output
    source = tmp_path / "not_a_docx_v2.docx"
    source.write_bytes(content)
    imported = runner.invoke(
        app,
        ["--workspace", str(root), "import", str(source), "--json"],
    )
    assert imported.exit_code == EXIT_REFUSED, imported.output
    refusal = json.loads(imported.stdout)
    assert refusal["reason"] == "import_ingest_failed"
    assert problem in refusal["message"]
    jobs = list((root / ".labcairn" / "imports").glob("imp-*.json"))
    assert len(jobs) == 1
    job = json.loads(jobs[0].read_text(encoding="utf-8"))
    assert job["state"] == "failed"
    assert job["target_name"] == "not_a_docx_v2.docx"


def test_import_honors_the_workspace_it_names_and_binds_the_project_task(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The workspace named by the import is the workspace the import is about.

    The preview, the job, the project card and the workspace row all name the
    requested workspace; the row's current task follows each imported project,
    and the card carries the project's own task so opening it cannot select
    another project's task.
    """
    context = _make_context(env, workspace_root)
    audit = ensure_workspace(env.session, "audit-second", root_dir="workspaces/audit-second")
    assert audit is not None
    env.session.commit()
    first_bytes = b"# First audit paper\n\nFirst paragraph.\n"
    second_bytes = b"# Second audit paper\n\nSecond paragraph.\n"
    with TestClient(create_app(context)) as client:
        headers = _auth(client)
        preview = client.get(
            "/imports/context",
            params={"filename": "first.md", "workspace_id": "audit-second"},
        )
        assert preview.status_code == 200, preview.text
        assert preview.json()["workspace_id"] == "audit-second"
        assert preview.json()["workspace_ready"] is True
        assert preview.json()["target_path"].endswith("first.md")

        first = client.post(
            "/imports",
            json=_payload("first.md", first_bytes, workspace_id="audit-second"),
            headers=headers,
        )
        assert first.status_code == 201, first.text
        job = first.json()
        assert job["state"] == "succeeded", job
        assert job["workspace_id"] == "audit-second"

        cards = client.get("/projects/cards").json()
        by_id = {card["project_id"]: card for card in cards}
        assert by_id[job["project_id"]]["workspace_id"] == "audit-second"
        assert by_id[job["project_id"]]["task_id"] == job["task_id"]

        listed = client.get("/imports", params={"workspace_id": "audit-second"}).json()
        assert [item["import_id"] for item in listed["imports"]] == [job["import_id"]]
        default_listed = client.get("/imports", params={"workspace_id": "default"}).json()
        assert job["import_id"] not in {item["import_id"] for item in default_listed["imports"]}

        missing_context = client.get(
            "/imports/context", params={"filename": "x.md", "workspace_id": "no-such"}
        )
        assert missing_context.status_code == 403
        assert missing_context.json()["reason"] == "workspace_not_found"
        missing_import = client.post(
            "/imports",
            json=_payload("x.md", b"# X\n\nY.\n", workspace_id="no-such"),
            headers=headers,
        )
        assert missing_import.status_code == 403
        assert missing_import.json()["reason"] == "workspace_not_found"

        second = client.post(
            "/imports",
            json=_payload("second.md", second_bytes, workspace_id="audit-second"),
            headers=headers,
        )
        assert second.status_code == 201, second.text
        second_job = second.json()
        assert second_job["state"] == "succeeded", second_job
        assert second_job["workspace_id"] == "audit-second"
        cards = client.get("/projects/cards").json()
        by_id = {card["project_id"]: card for card in cards}
        assert by_id[job["project_id"]]["task_id"] == job["task_id"]
        assert by_id[second_job["project_id"]]["task_id"] == second_job["task_id"]
        assert by_id[job["project_id"]]["task_id"] != by_id[second_job["project_id"]]["task_id"]

    env.session.expire_all()
    rows = {row.workspace_id: row for row in env.session.scalars(select(WorkspaceRow)).all()}
    assert rows["audit-second"].current_task_id == second_job["task_id"]
    assert rows["default"].current_task_id is None
    env.session.commit()


def test_a_repeated_same_bytes_import_names_the_existing_project(
    env: StoreEnv, workspace_root: Path
) -> None:
    """Same bytes are one import, and the response says so plainly.

    The repeated request keeps the same import, project, version and task
    ids and does not create a second project or version. The job says it
    matched the existing project, and the preview names that project before
    the upload.
    """
    context = _make_context(env, workspace_root)
    content = b"# Duplicate check\n\nSame bytes.\n"
    digest = hashlib.sha256(content).hexdigest()
    with TestClient(create_app(context)) as client:
        headers = _auth(client)
        first = client.post(
            "/imports",
            json=_payload("original.md", content, project_name="Original project"),
            headers=headers,
        )
        assert first.status_code == 201, first.text
        original = first.json()
        assert original["state"] == "succeeded", original
        assert original["duplicate"] is False

        preview = client.get(
            "/imports/context",
            params={
                "filename": "renamed.md",
                "content_sha256": digest,
                "workspace_id": "default",
            },
        )
        assert preview.status_code == 200, preview.text
        assert preview.json()["duplicate"] is True
        assert preview.json()["duplicate_project_name"] == "Original project"
        assert preview.json()["project_name"] == "Original project"

        second = client.post(
            "/imports",
            json=_payload("renamed.md", content, project_name="Another name"),
            headers=headers,
        )
        assert second.status_code == 201, second.text
        repeated = second.json()
        assert repeated["duplicate"] is True
        assert repeated["state"] == "succeeded"
        assert repeated["import_id"] == original["import_id"]
        assert repeated["project_id"] == original["project_id"]
        assert repeated["version_id"] == original["version_id"]
        assert repeated["task_id"] == original["task_id"]
        assert repeated["project_name"] == "Original project"
        cards = [
            card
            for card in client.get("/projects/cards").json()
            if card["project_id"] == original["project_id"]
        ]
        assert len(cards) == 1
        assert cards[0]["subject_pseudonym"] == "Original project"
        assert cards[0]["display_name"] == "Original project"
        assert cards[0]["title"] == "Duplicate check"
        assert cards[0]["title_source"] == TITLE_FROM_CONTENT

    env.session.expire_all()
    assert env.session.scalar(select(func.count()).select_from(TaskRow)) == 2
    assert env.session.scalar(select(func.count()).select_from(PaperVersionRow)) == 1
    env.session.commit()


def test_imported_project_name_is_the_card_display_name_for_spreadsheet_and_pdf(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The reader's project name is the card's main title for every file type.

    A spreadsheet's content title is its first cell (``sample_id``) and a
    PDF's content title is its opening title block; both stay secondary to
    the project name the reader entered, which the card carries as
    ``display_name``. The real PDF fixture also proves a wrapped PDF title is
    complete rather than its first line alone.
    """
    import openpyxl

    context = _make_context(env, workspace_root)
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["sample_id", "value"])
    sheet.append(["s-1", 4.2])
    buffer = io.BytesIO()
    workbook.save(buffer)
    pdf = Path(__file__).resolve().parent / "fixtures" / "papers" / "arx-2610.09396.pdf"

    with TestClient(create_app(context)) as client:
        headers = _auth(client)
        for filename, content, project_name, content_title in (
            ("measurements.xlsx", buffer.getvalue(), "Benchmark measurements", "sample_id"),
            (
                "arx-2610.09396.pdf",
                pdf.read_bytes(),
                "ARCS review",
                "ARCS: Towards Precise Text-to-SQL via Structured Disambiguation",
            ),
        ):
            response = client.post(
                "/imports",
                json=_payload(filename, content, project_name=project_name),
                headers=headers,
            )
            assert response.status_code == 201, response.text
            job = response.json()
            assert job["state"] == "succeeded", job
            card = next(
                entry
                for entry in client.get("/projects/cards").json()
                if entry["project_id"] == job["project_id"]
            )
            assert card["display_name"] == project_name
            assert card["title"] == content_title
            assert card["title_source"] == TITLE_FROM_CONTENT


def test_hosted_import_writes_only_the_organizations_workspace(
    hosted: HostedHarness,
) -> None:
    content = b"# Hosted\n\nTenant bytes.\n"
    response = hosted.post(
        "/imports",
        _payload("hosted.md", content),
        hosted.first.session,
    )
    assert response.status_code == 201, response.text
    job = response.json()
    assert job["state"] == "succeeded", job
    first_root = hosted.stores.workspace_root(hosted.first.organization_id)
    second_root = hosted.stores.workspace_root(hosted.second.organization_id)
    assert (first_root / "materials" / "hosted.md").read_bytes() == content
    assert not (second_root / "materials" / "hosted.md").exists()
    assert (first_root / ".labcairn" / "imports" / f"{job['import_id']}.json").is_file()
    assert not (second_root / ".labcairn" / "imports").exists()
    other = hosted.get(f"/imports/{job['import_id']}", hosted.second.session)
    assert other.status_code == 403
    assert other.json()["reason"] == "import_not_found"
