"""The hosted adoption command through the installed console script."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cli_workspace_templates import task_id as _task_id_fixture
from cli_workspace_templates import workspace as _workspace_fixture
from test_cli_support import run_cli

from labcairn.cli.commands import EXIT_REFUSED

pytestmark = pytest.mark.e2e

workspace = _workspace_fixture
task_id = _task_id_fixture


def test_hosted_adopt_copies_refuses_and_re_runs(
    workspace: Path, task_id: str, tmp_path: Path
) -> None:
    assert task_id
    hosted_root = tmp_path / "hosted"
    command = (
        "--workspace",
        str(workspace),
        "hosted",
        "adopt",
        "--organization",
        "org_one",
        "--hosted-root",
        str(hosted_root),
        "--json",
    )
    first = run_cli(*command)
    assert first.returncode == 0, first.stderr
    report = json.loads(first.stdout)
    assert report["adopted"] is True
    assert report["organization_id"] == "org_one"
    assert Path(report["destination"]).is_file()
    assert any(table["name"] == "tasks" for table in report["tables"])

    again = run_cli(*command)
    assert again.returncode == 0, again.stderr
    assert json.loads(again.stdout)["adopted"] is False

    # A different local database must never overwrite the adopted one.
    from sqlalchemy import select, update

    from labcairn.db.models import TaskRow
    from labcairn.db.session import create_db_engine, create_session_factory

    database = workspace / "labcairn.db"
    engine = create_db_engine(database)
    session = create_session_factory(engine)()
    session.execute(update(TaskRow).values(title="changed after adoption").where(TaskRow.id > 0))
    assert session.scalar(select(TaskRow.title)) == "changed after adoption"
    session.commit()
    session.close()
    engine.dispose()

    conflict = run_cli(*command)
    assert conflict.returncode == EXIT_REFUSED, conflict.stderr
    assert json.loads(conflict.stdout)["reason"] == "hosted_store_conflict"


def test_hosted_adopt_refuses_an_uninitialised_workspace(tmp_path: Path) -> None:
    result = run_cli(
        "--workspace",
        str(tmp_path / "missing"),
        "hosted",
        "adopt",
        "--organization",
        "org_one",
        "--hosted-root",
        str(tmp_path / "hosted"),
        "--json",
    )
    assert result.returncode == EXIT_REFUSED, result.stderr
    payload = json.loads(result.stdout)
    assert payload["reason"] == "workspace_not_initialised"
    assert "is not an initialised LabCairn workspace" in payload["message"]


def test_hosted_adopt_refuses_when_no_hosted_root_is_configured(
    workspace: Path, task_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without --hosted-root and without the environment, the command refuses.

    The refusal names the variable so an operator knows what to set; the
    witness quotes it, which is what the CLI's refusal enumeration needs.
    """
    assert task_id
    monkeypatch.delenv("LABCAIRN_HOSTED_ROOT", raising=False)
    result = run_cli(
        "--workspace",
        str(workspace),
        "hosted",
        "adopt",
        "--organization",
        "org_one",
        "--json",
    )
    assert result.returncode == EXIT_REFUSED, result.stderr
    payload = json.loads(result.stdout)
    assert payload["reason"] == "hosted_root_required"
    assert "LABCAIRN_HOSTED_ROOT is not configured" in payload["message"]
