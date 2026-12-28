"""The lazy-import budget: what a command must not load to answer.

The CLI and the service defer the application layer, the store and the web
stack behind the commands that need them. A wall-clock assertion would be a
test of the machine, so the witness reads ``-X importtime`` instead: the
modules a command imported and the time their own imports took. The budgets
are deliberately loose; the forbidden-module lists are the property.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from typer import Typer
from typer.testing import CliRunner

pytestmark = pytest.mark.e2e

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
_IMPORT_LINE = re.compile(r"^import time:\s+(\d+)\s+\|\s+(\d+)\s+\|\s+(.*)$")


def _environment() -> dict[str, str]:
    environment = dict(os.environ)
    source = str(REPOSITORY_ROOT / "src")
    existing = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = source if not existing else source + os.pathsep + existing
    environment["PYTHONIOENCODING"] = "utf-8"
    environment["COLUMNS"] = "200"
    return environment


def _importtime(script: str) -> tuple[set[str], float, subprocess.CompletedProcess[str]]:
    completed = subprocess.run(
        [sys.executable, "-X", "importtime", "-c", script],
        cwd=str(REPOSITORY_ROOT),
        env=_environment(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    modules: set[str] = set()
    self_microseconds = 0
    for line in completed.stderr.splitlines():
        match = _IMPORT_LINE.match(line)
        if match is None:
            continue
        self_microseconds += int(match.group(1))
        modules.add(match.group(3).strip())
    return modules, self_microseconds / 1_000_000, completed


def _cli_script(*arguments: str) -> str:
    return (
        "import sys; from labcairn.cli import main; "
        f"sys.argv = ['labcairn', *{list(arguments)!r}]; main()"
    )


def _forbidden(modules: set[str], prefixes: tuple[str, ...]) -> list[str]:
    return sorted(
        module
        for module in modules
        if any(module == prefix or module.startswith(prefix + ".") for prefix in prefixes)
    )


def test_cli_help_does_not_import_the_application_or_service_stack() -> None:
    modules, seconds, completed = _importtime(_cli_script("--help"))
    assert completed.returncode == 0, completed.stderr
    assert "Usage" in completed.stdout or "usage" in completed.stdout
    assert (
        _forbidden(
            modules,
            (
                "labcairn.application",
                "labcairn.db",
                "labcairn.api.app",
                "labcairn.api.routes",
                "labcairn.api.accounts_routes",
                "labcairn.skill_library",
                "labcairn.cli.models",
                "sqlalchemy",
                "fastapi",
                "alembic",
            ),
        )
        == []
    )
    assert seconds < 1.5, f"--help imported {seconds:.3f}s of modules"


def test_task_status_json_does_not_import_the_web_or_cli_model_stack(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    runner = CliRunner()
    from labcairn.cli.commands import app

    initialised = runner.invoke(app, ["--workspace", str(workspace), "init", "--json"])
    assert initialised.exit_code == 0, initialised.output
    created = runner.invoke(
        app,
        [
            "--workspace",
            str(workspace),
            "task",
            "create",
            "--title",
            "Lazy import budget",
            "--objective",
            "Measure what task status imports",
            "--criterion",
            "The status answers without the web stack",
            "--json",
        ],
    )
    assert created.exit_code == 0, created.output

    modules, seconds, completed = _importtime(
        _cli_script("--workspace", str(workspace), "task", "status", "--json")
    )
    assert completed.returncode == 0, completed.stderr
    assert '"task_id"' in completed.stdout
    assert (
        _forbidden(
            modules,
            (
                "labcairn.api.app",
                "labcairn.api.routes",
                "labcairn.api.accounts_routes",
                "labcairn.cli.models",
                "labcairn.skill_library.models",
                "fastapi",
                "alembic",
                "uvicorn",
            ),
        )
        == []
    )
    assert "labcairn.db.repository" in modules
    assert seconds < 4.0, f"task status imported {seconds:.3f}s of modules"


def test_importing_the_application_package_does_not_load_the_store_or_web_stack() -> None:
    modules, seconds, completed = _importtime("import labcairn.application")
    assert completed.returncode == 0, completed.stderr
    assert (
        _forbidden(
            modules,
            (
                "labcairn.db",
                "labcairn.api",
                "labcairn.skill_library",
                "sqlalchemy",
                "fastapi",
                "alembic",
            ),
        )
        == []
    )
    assert seconds < 1.0, f"import labcairn.application took {seconds:.3f}s"


def test_importing_the_api_app_does_not_load_routes_or_the_store() -> None:
    modules, _seconds, completed = _importtime("import labcairn.api.app")
    assert completed.returncode == 0, completed.stderr
    assert (
        _forbidden(
            modules,
            (
                "labcairn.api.routes",
                "labcairn.api.accounts_routes",
                "labcairn.api.skill_routes",
                "labcairn.application.context",
                "labcairn.db",
                "labcairn.skill_library.models",
                "sqlalchemy",
                "alembic",
            ),
        )
        == []
    )


def test_every_cli_command_renders_help() -> None:
    from labcairn.cli.commands import app

    runner = CliRunner()
    paths: list[list[str]] = []

    def walk(typer_app: Typer, prefix: list[str]) -> None:
        for command in typer_app.registered_commands:
            name = command.name or (
                command.callback.__name__.replace("_", "-") if command.callback else None
            )
            assert name is not None
            paths.append([*prefix, name])
        for group in typer_app.registered_groups:
            assert group.name is not None
            assert group.typer_instance is not None
            walk(group.typer_instance, [*prefix, group.name])

    walk(app, [])
    assert len(paths) >= 30
    for path in paths:
        result = runner.invoke(app, [*path, "--help"])
        assert result.exit_code == 0, f"{' '.join(path)} --help failed: {result.output}"
        assert path[-1] in result.output


@pytest.mark.parametrize("command", ["init", "doctor", "task", "sources", "artifacts"])
def test_the_workspace_commands_smoke(command: str) -> None:
    from labcairn.cli.commands import app

    result = CliRunner().invoke(app, [command, "--help"])
    assert result.exit_code == 0, result.output
