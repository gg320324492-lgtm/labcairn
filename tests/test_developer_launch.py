"""The clean-clone developer launch, on its own, and the gaps it found.

``tests/test_smoke_path.py`` runs the whole demonstration. This file checks
the launch it starts with, separately: that a checkout can be launched into a
working workspace, with no network and no credential, by the console script a
developer would type.

**The launch is the acceptance clause's first sentence** -- *"clean clone
developer launch with working smoke path"* -- and it is worth a file of its
own, because a launch that needs a credential or a network is a launch that
cannot be repeated on another machine.

**No test here is expected to fail.** The file used to carry strict xfails
for defects found in code this task does not own, and each said what the
defect was and where it was. A strict xfail is a record that turns the suite
red the day the defect is fixed -- which is what happened to every one of
them: the CLI that could not bind a material to a task, the doctor that
could not find the service's session token, and the service that held the
store's write lock between requests are all fixed, and each marker went with
its defect. A defect recorded as a skip would go on being skipped after it
was fixed, which is the opposite of what a record is for.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from cli_workspace_templates import (
    copy_workspace,
    plain_template,
)
from cli_workspace_templates import (
    inits as _template_inits,
)
from cli_workspace_templates import (
    plain_template_copies as _template_copies,
)
from cli_workspace_templates import (
    template_builds as _template_builds,
)
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from labcairn.api.app import create_app
from labcairn.api.bind import DEFAULT_BIND_HOST, DEFAULT_BIND_PORT, own_origin
from labcairn.cli.workspace import application_context, locate, read_config
from labcairn.core.ids import TaskId
from labcairn.db import create_db_engine
from labcairn.db.migrations import head_revision


#: The console script a developer types, as this interpreter would find it.
#: Beside the running interpreter rather than on ``PATH``: the test must
#: exercise the script the project installs, and ``PATH`` is the machine's
#: business.
def _console_script() -> Path:
    name = "labcairn.exe" if os.name == "nt" else "labcairn"
    return Path(sys.executable).parent / name


def run_cli(
    workspace: Path,
    *arguments: str,
    environment: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """The console script, and what it produced.

    ``PYTHONIOENCODING`` and ``COLUMNS`` are set because the child's output
    encoding and terminal width are otherwise the machine's business.
    """
    script = _console_script()
    if not script.is_file():
        pytest.fail(
            f"the console script is not installed at {script}. The CLI is launched "
            "through the script a developer types, so it has to be there; run "
            "`uv sync`."
        )
    child_environment = dict(os.environ)
    child_environment["PYTHONIOENCODING"] = "utf-8"
    child_environment["COLUMNS"] = "200"
    if environment is not None:
        child_environment.update(environment)
    return subprocess.run(
        [str(script), "--workspace", str(workspace), *arguments],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=child_environment,
        timeout=300,
    )


# --------------------------------------------------------------------------- #
# the launch
# --------------------------------------------------------------------------- #


def _init(workspace: Path) -> subprocess.CompletedProcess[str]:
    """``init`` at *workspace*, through this file's own launcher."""
    return run_cli(workspace, "init")


def _launched_fixture(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> Path:
    """A workspace the CLI itself made, copied from the run's template.

    **The CLI still makes it -- once per run rather than once per test.** The
    template is built by :func:`_init` and every test is handed a
    ``shutil.copytree`` of it, so the five tests that want a workspace to
    *exist* stop paying an ``init`` apiece. ``test_a_clean_workspace_launches``
    is about the command and keeps running it.
    """
    template = plain_template(tmp_path_factory, build=_init)
    return copy_workspace(template, tmp_path / "workspace")


#: The workspace fixture: the CLI runs ``init`` once for the run and each test
#: is handed a copy. See :func:`_launched_fixture`.
launched = pytest.fixture(_launched_fixture)


@pytest.fixture
def launched_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The template ``launched`` copies. Never handed to a test."""
    return plain_template(tmp_path_factory, build=_init)


@pytest.mark.integration
def test_the_console_script_is_where_a_developer_would_type_it() -> None:
    """The project installs a console script, and it is the one under test.

    A launch that had to be ``python -m labcairn.cli`` would be a different
    claim from one a developer types.
    """
    assert _console_script().is_file(), f"no console script at {_console_script()}; run `uv sync`"


@pytest.mark.integration
def test_a_clean_workspace_launches(launched: Path) -> None:
    """``labcairn init`` makes a workspace, a migrated database and a policy.

    The database is at the newest migration rather than merely present: a
    launch that made a database the current build cannot read is not a launch.
    """
    result = run_cli(launched, "init", "--json")
    assert result.returncode != 0, "init made a second workspace over the first"

    location = locate(launched)
    config = read_config(location)
    assert config.source_dirs == ("materials",), (
        f"the launch bound {config.source_dirs} rather than the source root"
    )
    assert location.database_path.is_file(), "the launch made no database"
    assert location.policy_path.is_file(), "the launch wrote no policy"
    assert location.materials_path.is_dir(), "the launch made no source root"

    doctor = run_cli(launched, "doctor", "--json")
    assert doctor.returncode == 0, doctor.stderr
    findings: dict[str, Any] = json.loads(doctor.stdout)
    assert findings["database"]["at_head"] is True, (
        f"the database is at {findings['database']['revision']}, not at {head_revision()}"
    )
    assert findings["workspace"]["initialised"] is True
    assert findings["providers"] == [], "the launch configured a model provider"


@pytest.mark.integration
def test_the_launch_needs_no_credential(launched: Path) -> None:
    """The launch works with every credential removed from the environment.

    The environment is *scrubbed* rather than merely empty: a key inherited
    from the developer's shell would otherwise make a launch that needs it
    look like one that does not.
    """
    scrubbed = {
        name: value
        for name, value in os.environ.items()
        if not name.endswith(("_API_KEY", "_TOKEN", "_SECRET"))
    }
    scrubbed = {name: value for name, value in scrubbed.items() if "KEY" not in name}

    for arguments in (("init",), ("doctor", "--json")):
        result = run_cli(
            launched.parent / "scrubbed",
            *arguments,
            environment={**scrubbed, "PATH": os.environ.get("PATH", "")},
        )
        assert result.returncode == 0, (
            f"the launch needed a credential: {arguments} -> {result.stderr[-400:]}"
        )


@pytest.mark.integration
def test_the_launch_makes_no_network_call(tmp_workspace: Path) -> None:
    """The launch works with every proxy pointed at a closed port.

    A library that honours the proxy variables cannot reach anything through
    them, so a launch that succeeded with the proxies pointing at a closed
    port made no outbound request through one. It is not a proof that no
    socket was opened -- nothing short of a sandbox proves that -- but it is
    the check the project's own "no network" claim can be made against.
    """
    closed = "http://127.0.0.1:9"
    environment = {
        "HTTP_PROXY": closed,
        "HTTPS_PROXY": closed,
        "ALL_PROXY": closed,
        "http_proxy": closed,
        "https_proxy": closed,
        "all_proxy": closed,
        "NO_PROXY": "",
        "no_proxy": "",
    }
    result = run_cli(tmp_workspace, "init", environment=environment)
    assert result.returncode == 0, f"the launch tried the network: {result.stderr[-400:]}"
    doctor = run_cli(tmp_workspace, "doctor", "--json", environment=environment)
    assert doctor.returncode == 0, f"the launch tried the network: {doctor.stderr[-400:]}"


# --------------------------------------------------------------------------- #
# the gaps the launch found
# --------------------------------------------------------------------------- #


@pytest.mark.integration
def test_the_cli_can_bind_a_material_to_a_task(launched: Path) -> None:
    """``labcairn task create --source-dir`` binds the material it names.

    The task holds the ids of the materials it ingested, so the layer's
    ``list_sources`` finds them: a task that holds no material can carry
    disclosures and never a claim.

    The workspace is the one the CLI itself made (``launched``), because a
    ``task create`` against a directory that is not a workspace is refused
    before it reads anything -- and the point of this test is what the
    command does with the material it was told about, not what it does with a
    directory that is not there.
    """
    materials = launched / "materials"
    materials.mkdir(parents=True, exist_ok=True)
    (materials / "one.csv").write_text("a,b\n1,2\n", encoding="utf-8")

    result = run_cli(
        launched,
        "task",
        "create",
        "--title",
        "Bound to real material",
        "--objective",
        "One.",
        "--criterion",
        "Done.",
        "--source-dir",
        "materials",
        "--json",
    )
    assert result.returncode == 0, result.stderr
    task: dict[str, Any] = json.loads(result.stdout)
    assert task["bound_source_ids"], (
        "the task holds no material, although the CLI was told where the material is"
    )


@pytest.mark.integration
def test_the_doctor_reports_the_api_session_token(launched: Path) -> None:
    """``labcairn doctor`` reports the session the running service minted.

    The service writes its token to ``<workspace>/.labcairn/session-token``;
    the doctor reads the file the service wrote. They are one file under one
    name, and this is what says so: the doctor looks for the session that
    exists, not for one it wishes existed.
    """
    location = locate(launched)
    config = read_config(location)
    with application_context(location, config, _a_task(launched)) as context:
        create_app(context)

    result = run_cli(launched, "doctor", "--json")
    assert result.returncode == 0, result.stderr
    findings: dict[str, Any] = json.loads(result.stdout)
    assert findings["api_session"]["present"] is True, (
        "the service is running and wrote its token, and doctor did not report it"
    )


@pytest.mark.integration
def test_the_service_does_not_hold_the_store_while_it_is_running(
    launched: Path,
) -> None:
    """A second process may open a transaction while the service is running.

    The CLI and the local API have to be usable against one workspace at the
    same time, because G4's exit test compares what they say.

    **The service has to have read the store first.** A service that has
    served nothing holds nothing, so the request below is what puts the
    store's session in the state this is about.

    **The probe opens one transaction and no more.** The engine's ``begin``
    event issues ``BEGIN IMMEDIATE`` when a transaction begins, so a probe
    that issues ``BEGIN IMMEDIATE`` itself opens *two* transactions and is
    refused with *"cannot start a transaction within a transaction"* whether
    or not the service is holding anything -- which is a test that fails for
    the wrong reason and proves nothing. :meth:`Connection.begin` asks the
    engine for a transaction, and the engine issues the one ``BEGIN
    IMMEDIATE`` that ADR-0003 C3 asks for.
    """
    location = locate(launched)
    config = read_config(location)
    with application_context(location, config, _a_task(launched)) as context:
        app = create_app(context)
        origin = own_origin(DEFAULT_BIND_HOST, DEFAULT_BIND_PORT)
        with TestClient(app) as client:
            served = client.get("/task", headers={"Origin": origin})
        assert served.status_code == 200, served.text

        engine = create_db_engine(location.database_path, busy_timeout_ms=250)
        try:
            with engine.connect() as other, other.begin():
                other.exec_driver_sql("SELECT 1")
        except OperationalError as error:
            pytest.fail(f"the service holds the store's write lock: {error}")
        finally:
            engine.dispose()


def _a_task(workspace: Path) -> TaskId:
    """A task in the workspace, made by the CLI."""
    result = run_cli(
        workspace,
        "task",
        "create",
        "--title",
        "A task",
        "--objective",
        "One.",
        "--criterion",
        "Done.",
        "--json",
    )
    assert result.returncode == 0, result.stderr
    task: dict[str, Any] = json.loads(result.stdout)
    return TaskId(task["task_id"])


# --------------------------------------------------------------------------- #
# the template, and the isolation the copy buys
# --------------------------------------------------------------------------- #

#: The file one test writes and the other looks for. A name no product file
#: uses, so finding it can only mean the first test's write reached the
#: second test's workspace.
_ISOLATION_MARKER = "written-by-the-isolation-witness.txt"


def test_one_tests_writes_are_invisible_to_the_next(
    launched: Path,
    launched_template: Path,
    tmp_path: Path,
) -> None:
    """Two workspaces from one template, and a write into one is not in the other.

    **This is the witness of the copy.** Two workspaces are taken from the
    template inside one test, so the witness does not depend on the order
    the rest of the file runs in: the first is written into, and the second
    — and the template — are asked for what was written.

    **Two writes, because there are two ways to copy.** A new file catches a
    fixture that hands out the template itself, or one directory to both
    workspaces. An *edit of a file the template already holds* catches a copy
    made of hard links, which a new file would not: the link is the same file
    under two names, so the edit is visible through both. The file edited
    here is the store, because the store is what a test's own CLI commands
    write to — a shared one would carry one test's task into the next.

    ``tmp_path`` is the first workspace; the second is a fresh directory
    beside it.
    """
    second = copy_workspace(launched_template, tmp_path / "second-workspace")
    store = locate(launched).database_path
    template_store = locate(launched_template).database_path
    second_store = locate(second).database_path
    template_bytes = template_store.read_bytes()
    second_bytes = second_store.read_bytes()

    (launched / _ISOLATION_MARKER).write_text("the first test was here", encoding="utf-8")
    store.write_bytes(store.read_bytes() + b"a byte the first workspace wrote")

    assert launched != second
    assert launched_template != launched
    assert not (second / _ISOLATION_MARKER).exists(), (
        "the first workspace's write reached the second's"
    )
    assert not (launched_template / _ISOLATION_MARKER).exists(), (
        "a workspace's write reached the template, so every later copy carries it"
    )
    assert template_store.read_bytes() == template_bytes, (
        "the first workspace's write reached the template's store"
    )
    assert second_store.read_bytes() == second_bytes, (
        "the first workspace's write reached the second's store"
    )


def test_the_template_is_built_once_and_handed_out_as_copies(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Asking for the template twice builds it once, and a workspace is a copy.

    **This is the witness of the saving, and it does not depend on the order
    the file runs in.** The counters are read around the calls this test
    makes itself: the first ``plain_template`` may build (an earlier test may
    already have), the second must not, and asking the fixture for a
    workspace must not either. So the numbers it compares are deltas, and a
    template an earlier test built does not make it pass or fail.

    **Three ways back to the old shape turn it red.** A fixture that runs
    ``init`` per test moves the init count when the workspace is asked for.
    One that builds the template per module moves it on the second call. One
    that hands out the template instead of a copy returns the template
    itself, and the copy count does not move.
    """
    inits_before, builds_before = _template_inits(), _template_builds()
    copies_before = _template_copies()
    first = plain_template(tmp_path_factory, build=_init)
    inits_after_first, builds_after_first = _template_inits(), _template_builds()
    second = plain_template(tmp_path_factory, build=_init)

    assert second == first
    assert inits_after_first - inits_before <= 1, (
        "asking for the template the first time ran init more than once"
    )
    assert builds_after_first - builds_before <= 1, (
        "asking for the template the first time built it more than once"
    )
    assert (inits_after_first, builds_after_first) == (_template_inits(), _template_builds()), (
        "asking for the template a second time built it again"
    )

    handed = request.getfixturevalue("launched")
    assert handed != first, "the fixture handed out the template itself, not a copy"
    assert _template_copies() > copies_before, (
        "asking for a workspace copied nothing: the fixture is building one per test again"
    )
    assert (_template_inits(), _template_builds()) == (inits_after_first, builds_after_first), (
        "asking for a workspace ran init: the fixture is building one per test again"
    )
