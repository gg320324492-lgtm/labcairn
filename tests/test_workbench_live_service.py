"""The workbench's reads, driven against the live service.

**What the carried limitation said.** LC-P1-12's acceptance clause is *"CLI
and UI show identical Task state"*, and the Phase 1 closeout recorded that
the clause *"stays discharged through the API rather than measured"*: the
web tests stopped at a fake of `fetch`, and the API tests asserted the
service's own answers. Nothing drove the two surfaces against one running
service and compared them.

**What is measured here.** The service is built the way ``labcairn serve``
builds it — the same ``create_app``, the same context, the same selection
port — and it is driven through ``httpx``'s in-process ASGI transport, so no
socket is opened and no network is reached. The CLI is the console script a
developer types, run in a subprocess. The comparison is between the CLI's
``task status --json`` and the exact endpoint the workbench reads for its
state, ``GET /task``; the workbench's own rendering is ``reads.state.data``
verbatim, so identical bytes at that endpoint are what "identical Task
state" means for the two surfaces.

**The selection is measured as a write, not as a reply.** The service is
started bound to the second task, the UI's route selects the first, and then
the CLI — run *without* ``--task`` — must report the first. A route that
answered "selected" without persisting the workspace's pointer would pass a
test that only read the response; this one fails.

**The event stream is the same task's.** The page and the SSE frame are read
from the same service, and their cursor is compared with the task state's
``last_event_seq`` — the field the state carries precisely so that a client
can follow the stream without a gap.

**Why the costs in the shard file are apportioned.** No CI run is spent on a
new test file (the owner's rule), so its per-file seconds are apportioned
from the measured costs of the files it resembles; the shard file's
``measured_at`` is not moved, because no measurement happened at this
commit.

**The workspace is built once and copied per test.** ``labcairn init`` costs
about 3.2 seconds and ``task create`` about 2.1, and this file paid both
three times over — measured on this machine on 2026-12-04: 13.33 s of the
first test's 14.95 s was subprocesses (one ``init``, two ``task create``,
three ``task status``), and the in-process service itself — the very thing
this file exists to drive — cost under half a second. The three tests ask
different questions of one *kind* of service, and none of them is about
``init`` or ``task create``: so the workspace is a template built once per
run (one ``init``, two ``task create`` with material), and every test is
handed a real copy of it. A hard link would be one file under two names and
the first test's writes would reach the next, so the copy is ``copytree``,
and the two witnesses at the foot of this file watch both the single build
and the isolation the copy buys.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from labcairn.api import create_app
from labcairn.application import list_source_addresses
from labcairn.cli.workspace import (
    DEFAULT_POLICY_RULES,
    application_context,
    locate,
    read_config,
    task_selector,
)
from labcairn.core.ids import TaskId
from labcairn.db.repository import events_after
from labcairn.runtime.event import EventStreamPage, EventStreamRequest

pytestmark = pytest.mark.e2e

#: The origin the service answers to. The ASGI transport opens no socket, but
#: the guard still reads the header, so the request says where it is from.
OWN_ORIGIN = "http://127.0.0.1:8000"


def _console_script() -> Path:
    """The script a developer types, as this interpreter would find it."""
    name = "labcairn.exe" if os.name == "nt" else "labcairn"
    return Path(sys.executable).parent / name


@dataclass(frozen=True)
class _CliResult:
    """What the console script produced."""

    returncode: int
    stdout: str
    stderr: str

    def json(self) -> Any:
        """The stdout, parsed as the JSON the ``--json`` form prints."""
        return json.loads(self.stdout)


def _run_cli(*args: str) -> _CliResult:
    """Run the console script, with the encoding and width the CLI tests use."""
    script = _console_script()
    if not script.is_file():
        pytest.fail(f"the console script is not installed at {script}; run `uv sync`.")
    environment = dict(os.environ)
    environment["PYTHONIOENCODING"] = "utf-8"
    environment["COLUMNS"] = "200"
    completed = subprocess.run(
        [str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment,
        timeout=300,
    )
    return _CliResult(completed.returncode, completed.stdout, completed.stderr)


def _make_workspace(root: Path) -> None:
    """A workspace the CLI itself made."""
    result = _run_cli("--workspace", str(root), "init")
    assert result.returncode == 0, f"init failed: {result.stderr}"


def _create_task(root: Path, title: str) -> str:
    """A task the CLI itself made, and one whose id it printed."""
    result = _run_cli(
        "--workspace",
        str(root),
        "task",
        "create",
        "--title",
        title,
        "--objective",
        "Check what the records say.",
        "--criterion",
        "A cited answer, or an honest 'not established'.",
        "--json",
    )
    assert result.returncode == 0, f"task create failed: {result.stderr}"
    return str(result.json()["task_id"])


def _request(
    app: Any,
    method: str,
    path: str,
    *,
    token: str | None = None,
    body: dict[str, Any] | None = None,
) -> httpx.Response:
    """One request through the ASGI transport, with no socket and no network."""

    async def go() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        headers = {"Origin": OWN_ORIGIN}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        async with httpx.AsyncClient(transport=transport, base_url=OWN_ORIGIN) as client:
            if body is None:
                return await client.request(method, path, headers=headers)
            return await client.request(method, path, headers=headers, json=body)

    return asyncio.run(go())


class _StoreEventSource:
    """The event source the service's host gives it.

    It reads the store's event log, which is what the port is for; the API
    package may not reach the store, so the host supplies this. It keeps no
    session: the caller hands it one per read.
    """

    def page(self, session: Session, request: EventStreamRequest) -> EventStreamPage:
        """The events after the request's cursor, and the cursor to resume from."""
        events = events_after(
            session, request.task_id, after_seq=request.after_seq, limit=request.limit
        )
        return EventStreamPage(
            task_id=request.task_id,
            events=events,
            next_after_seq=events[-1].seq if events else request.after_seq,
            caught_up=len(events) < request.limit,
        )


def test_the_live_service_and_the_cli_report_the_same_task_state(
    live_workspace: _LiveWorkspace,
) -> None:
    """One store, two surfaces, and bytes that agree.

    The service starts bound to the second task — the workspace's current
    task, as ``task create`` left it. The workbench's selection route moves
    the binding to the first, and the CLI run without ``--task`` follows it.
    Every read is compared field for field, and the state read after the
    selection is compared again with a fresh CLI invocation, so a page that
    cached the first answer would fail.
    """
    root = live_workspace.root
    first = live_workspace.first
    second = live_workspace.second

    location = locate(root)
    config = read_config(location)
    assert config.current_task == second, (
        "the template's create did not leave the second task current"
    )

    with application_context(location, config, TaskId(uuid.UUID(second))) as context:
        app = create_app(
            context,
            event_source=_StoreEventSource(),
            select_task=task_selector(location, config),
        )

        # 1. The state the workbench draws and the state the CLI prints are
        #    the same document, before anything moves.
        service_state = _request(app, "GET", "/task")
        assert service_state.status_code == 200, service_state.text
        cli_state = _run_cli("--workspace", str(root), "task", "status", "--json")
        assert cli_state.returncode == 0, cli_state.stderr
        assert service_state.json() == json.loads(cli_state.stdout)
        assert service_state.json()["task"]["task_id"] == second

        # 2. The workbench's selection route moves the binding, and the
        #    response names the task it moved to.
        token = _request(app, "GET", "/session").json()["token"]
        selected = _request(app, "POST", "/task/select", token=token, body={"task_id": first})
        assert selected.status_code == 200, selected.text
        assert selected.json()["task_id"] == first
        assert _request(app, "GET", "/health").json()["task_id"] == first

        # 3. The CLI, run with no --task, follows the selection — so the
        #    switch was written where the other surface reads it.
        moved = _run_cli("--workspace", str(root), "task", "status", "--json")
        assert moved.returncode == 0, moved.stderr
        assert json.loads(moved.stdout) == _request(app, "GET", "/task").json()
        assert json.loads(moved.stdout)["task"]["task_id"] == first

        # 4. The task that is no longer current is still there, and an
        #    explicit --task still reaches it: a selection is a pointer, not
        #    a deletion.
        explicit = _run_cli("--workspace", str(root), "task", "status", "--task", second, "--json")
        assert explicit.returncode == 0, explicit.stderr
        assert json.loads(explicit.stdout)["task"]["task_id"] == second

        # 5. The event stream the workbench follows is the same task's, and
        #    its cursor agrees with the state's last_seq — the field that
        #    exists so a client can follow without a gap.
        state = _request(app, "GET", "/task").json()
        page = _request(app, "GET", "/events?after_seq=0").json()
        assert page["task_id"] == first
        assert page["next_after_seq"] == state["last_event_seq"]

        streamed = _request(app, "GET", "/events/stream?after_seq=0&follow=false")
        assert streamed.status_code == 200, streamed.text
        frame = streamed.text.strip().split("\n\n")[0]
        assert frame.startswith("data: ")
        assert json.loads(frame.removeprefix("data: "))["task_id"] == first


def _create_task_with_material(root: Path, title: str, csv_text: str) -> str:
    """A task the CLI made, bound to a source directory that holds one CSV.

    The report the version witnesses read is rendered from a claim, and a
    claim rests on material the task holds. This makes the workspace and the
    task the way the CLI a person would use makes them, so the service the
    witnesses drive is the service that workspace really produces.
    """
    (root / "materials").mkdir(parents=True, exist_ok=True)
    (root / "materials" / "one.csv").write_text(csv_text, encoding="utf-8")
    result = _run_cli(
        "--workspace",
        str(root),
        "task",
        "create",
        "--title",
        title,
        "--objective",
        "Establish whether the observation holds.",
        "--criterion",
        "A cited answer, or an honest 'not established'.",
        "--source-dir",
        "materials",
        "--json",
    )
    assert result.returncode == 0, f"task create failed: {result.stderr}"
    return str(result.json()["task_id"])


# --------------------------------------------------------------------------- #
# the workspace template: built once per run, copied per test
# --------------------------------------------------------------------------- #

#: The template's directory name, under the run's base temp directory.
_LIVE_TEMPLATE_NAME = "workbench-live-workspace-template"

#: How many times this module's template has been built, and how many copies
#: of one have been handed out. The witnesses at the foot of this file read
#: both: a fixture that went back to building per test makes the first grow
#: past one, and a copy that was not a real copy leaves the second where it
#: was while a test's write reaches the next test's workspace.
_LIVE_BUILDS = 0
_LIVE_COPIES = 0


class _LiveTemplate:
    """The template's own tree and the three tasks it holds.

    The tasks are named for the tests that want them: *report* carries the
    material the versioned-report witness renders from, and *first* and
    *second* are the two the selection witness moves between. The order the
    builder creates them in is the assertion the selection witness makes:
    ``task create`` moves the workspace's current task, so the last one made
    is the current one.
    """

    def __init__(self, root: Path, report: str, first: str, second: str) -> None:
        self.root = root
        self.report = report
        self.first = first
        self.second = second


class _LiveWorkspace:
    """One test's own workspace, and the template's tasks in it."""

    def __init__(self, root: Path, template: _LiveTemplate) -> None:
        self.root = root
        self.report = template.report
        self.first = template.first
        self.second = template.second


def _live_builds() -> int:
    """How many times this module's template has been built."""
    return _LIVE_BUILDS


def _live_copies() -> int:
    """How many copies of this module's template have been handed out."""
    return _LIVE_COPIES


def _build_live_template(root: Path) -> _LiveTemplate:
    """*root*, a workspace the CLI made, holding the three tasks.

    One ``init`` and three ``task create`` — paid once per run, not once per
    test. The report task is made first and carries the material, then the
    two the selection witness moves between, so the workspace's current task
    is the second one, exactly as the selection witness finds it.
    """
    global _LIVE_BUILDS
    _LIVE_BUILDS += 1
    _make_workspace(root)
    report = _create_task_with_material(root, "The versioned report", "a,b\n1,2\n")
    first = _create_task(root, "The first task")
    second = _create_task(root, "The second task")
    return _LiveTemplate(root, report, first, second)


def _copy_live_workspace(template: Path, target: Path) -> Path:
    """*target*, a real copy of *template*.

    The copy is the point: ``copytree`` writes every byte under the target,
    so a test that writes a claim, a policy or a selection changes only its
    own tree. A hard link would be one file under two names, and the first
    test's writes would reach the next.
    """
    global _LIVE_COPIES
    shutil.copytree(template, target)
    _LIVE_COPIES += 1
    return target


@pytest.fixture(scope="module")
def live_template(tmp_path_factory: pytest.TempPathFactory) -> _LiveTemplate:
    """The workspace the three tests share the *cost* of, not the writes.

    Built once for the module: one ``init`` and three ``task create``,
    where the tests used to pay one ``init`` each and their own creates.
    The service each test drives is **not** shared — every test builds its
    own ``create_app`` from its own workspace copy, so no test reads a
    service another test configured.
    """
    root = tmp_path_factory.getbasetemp() / _LIVE_TEMPLATE_NAME
    shutil.rmtree(root, ignore_errors=True)
    return _build_live_template(root)


@pytest.fixture
def live_workspace(live_template: _LiveTemplate, tmp_path: Path) -> _LiveWorkspace:
    """This test's own workspace, copied from the template."""
    root = _copy_live_workspace(live_template.root, tmp_path / "workspace")
    return _LiveWorkspace(root, live_template)


def test_the_report_has_two_revisions_and_both_are_served(
    live_workspace: _LiveWorkspace,
) -> None:
    """The versioned writes §8 promises, over the wire the workbench reads.

    **The path the versions come from is the product's own.** A claim is
    recorded (the layer's ``record_claim``, as ``labcairn task claim`` runs
    it), the report is rendered **twice** through the same ``POST /report``
    the workbench's Render button sends, and each render is a new revision —
    ``report/v1/...`` is never altered by the second. The witnesses read
    what the workbench reads: ``GET /artifacts`` for the list, and
    ``GET /artifacts/{id}/content`` for the bytes, on the same ``create_app``
    the ``serve`` command builds.

    **Four things are asserted, and each fails for its own breakage:**

    1. the two renders produced **two revisions** of the report, and the
       receipts say so — a service that overwrote v1 would leave one;
    2. each revision's document bytes are served, and each hash matches its
       receipt — a content route that served the wrong file would not;
    3. the two revisions' bytes **differ** — a "new revision" that wrote the
       same bytes under a new number would be a rename, not a version;
    4. the v1 document is **unchanged** after the second render — the
       immutability the revision machinery claims, read back through the
       service.

    **What this witness does not claim.** It does not claim a version
    *selection* exists on the service: there is no route that stores a
    current version, and the workbench's choice is a view (witnessed on the
    page side). It does not claim the default policy serves the bytes
    either — the workspace's policy here allows reading the task's own
    outputs, which is the operator's own configuration act, and the gap that
    leaves is recorded, not assumed away.
    """
    root = live_workspace.root
    task_id = live_workspace.report

    location = locate(root)
    # The workspace's current task is the template's last-created task — the
    # second one — and this test names its report task explicitly, so it does
    # not assert the pointer here: ``task create`` moving the current task is
    # witnessed by the selection test, on the same template.
    # The workspace's own policy decides whether the task's outputs may be
    # read, and the default one denies everything. The operator's own act of
    # allowing reads of the task's output area is what the content route
    # serves under, so this workspace carries that rule — written to the
    # policy file, where every rule the CLI and the service both read lives.
    from labcairn.cli.workspace import write_policy
    from labcairn.security.policy import Permission, Rule

    write_policy(
        location,
        (
            *DEFAULT_POLICY_RULES,
            Rule(
                effect=Permission.ALLOW,
                pattern="**",
                capabilities=frozenset({"fs.read", "fs.list"}),
                note="the version witnesses read the task's own outputs back",
            ),
        ),
    )
    config = read_config(location)
    assert config.current_task == live_workspace.second, (
        "the workspace's current task is not the one its last ``task create`` made"
    )

    # The report is rendered from a claim, so the claim is recorded first,
    # through the layer, the way the CLI records it.
    with application_context(location, config, TaskId(uuid.UUID(task_id))) as context:
        from labcairn.application import record_claim
        from labcairn.application.evidence import ClaimRequest
        from labcairn.evidence.states import EvidenceKind

        source_id: str = context.store.session.execute(
            text("SELECT source_id FROM sources ORDER BY source_id LIMIT 1")
        ).scalar_one()
        addresses = list_source_addresses(context, source_id)
        assert addresses, "the ingest left no address a claim could be recorded at"
        recorded = record_claim(
            context,
            ClaimRequest(
                source_id=source_id,
                locator_key=addresses[0].locator_key,
                kind=EvidenceKind.NUMERIC,
                value=1.0,
                unit="dimensionless",
            ),
        )
        assert recorded.record.status == "extracted"

    with application_context(location, config, TaskId(uuid.UUID(task_id))) as context:
        app = create_app(context, event_source=_StoreEventSource())

        token = _request(app, "GET", "/session").json()["token"]

        # 1. Two renders, through the route the workbench's button sends.
        #    The route's success is 200 (it is the layer's own answer, and
        #    the contract test fixes it there).
        first = _request(
            app, "POST", "/report", token=token, body={"path": "report", "template_id": "default"}
        )
        assert first.status_code == 200, first.text
        second = _request(
            app, "POST", "/report", token=token, body={"path": "report", "template_id": "default"}
        )
        assert second.status_code == 200, second.text

        # The receipts: two revisions of the report, each naming its own
        # document bytes.
        artifacts = _request(app, "GET", "/artifacts").json()
        documents = [
            view
            for view in artifacts
            if view["receipt"]["kind"] == "report"
            and view["receipt"]["relative_path"].endswith("report.json")
        ]
        revisions = sorted(view["receipt"]["revision"] for view in documents)
        assert revisions == [1, 2], (
            f"two renders did not leave two report revisions; the store holds {revisions}"
        )
        v1, v2 = (
            next(view for view in documents if view["receipt"]["revision"] == number)
            for number in (1, 2)
        )
        assert v1["receipt"]["relative_path"] != v2["receipt"]["relative_path"]
        assert v1["receipt"]["content_sha256"] != v2["receipt"]["content_sha256"], (
            "revision 2 carries revision 1's hash: the second render wrote the same bytes"
        )

        # 2. Each revision's bytes are served, and each matches its receipt.
        import hashlib

        served: dict[int, bytes] = {}
        for number, view in ((1, v1), (2, v2)):
            receipt_id = view["receipt"]["receipt_id"]
            response = _request(app, "GET", f"/artifacts/{receipt_id}/content", token=token)
            assert response.status_code == 200, (
                f"revision {number}'s document was not served: {response.text}"
            )
            assert (
                hashlib.sha256(response.content).hexdigest() == (view["receipt"]["content_sha256"])
            ), f"revision {number}'s bytes do not hash to its receipt"
            served[number] = response.content

        # 3. Two revisions are two documents, not one written twice.
        assert served[1] != served[2], (
            "the two revisions' document bytes are identical; the second render "
            "is not a new version"
        )

        # 4. The v1 receipt still names the same bytes after the second
        #    render: the first revision was not altered. This is read back
        #    from the service a second time, so a receipt that had been
        #    quietly repointed would fail here.
        again = _request(app, "GET", "/artifacts").json()
        v1_again = next(
            view for view in again if view["receipt"]["receipt_id"] == v1["receipt"]["receipt_id"]
        )
        assert v1_again["receipt"]["content_sha256"] == v1["receipt"]["content_sha256"]
        reread = _request(
            app, "GET", f"/artifacts/{v1['receipt']['receipt_id']}/content", token=token
        )
        assert reread.status_code == 200, reread.text
        assert reread.content == served[1], "revision 1's bytes changed after the second render"


def test_the_workbench_has_no_version_selection_route(
    live_workspace: _LiveWorkspace,
) -> None:
    """The honest boundary: no route stores a current version.

    The gap this batch closes is the workbench's **view** of the versions the
    service already writes; the service itself holds no "current version"
    pointer. This witness reads the service's own contract — the same
    OpenAPI document the TypeScript types are generated from — and asserts
    that no route claims to select one. If a version-selection route is ever
    added, this test fails and the workbench's panel, which says that
    choosing writes nothing, must be rewritten with it.
    """
    root = live_workspace.root
    task_id = live_workspace.second

    location = locate(root)
    config = read_config(location)
    with application_context(location, config, TaskId(uuid.UUID(task_id))) as context:
        app = create_app(context, event_source=_StoreEventSource())
        paths = set(app.openapi()["paths"])
        selectors = [
            path for path in paths if "version" in path.lower() and "select" in path.lower()
        ]
        assert not selectors, (
            f"the service now declares version-selection route(s) {selectors}: the "
            "workbench's version panel no longer tells the truth about choosing, and "
            "the witnesses must be rewritten with the route"
        )


# --------------------------------------------------------------------------- #
# the template's witnesses: built once, and the copy is a real copy
# --------------------------------------------------------------------------- #


def test_the_template_is_built_once_and_handed_out_as_copies(
    request: pytest.FixtureRequest,
    live_template: _LiveTemplate,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Asking for a workspace builds nothing, and hands out a copy.

    **This is the witness of the saving, and it does not depend on the order
    the file runs in.** The counters are read around the calls this test
    makes itself, and the workspace is asked for *inside* the test — so a
    fixture that went back to building a workspace per test moves the build
    count right here, whatever an earlier test built. A template an earlier
    test built neither makes it pass nor makes it fail: the numbers are
    deltas, and the module-scoped template this test holds may already have
    been built.
    """
    builds_before, copies_before = _live_builds(), _live_copies()
    handed = request.getfixturevalue("live_workspace")
    assert handed.root != live_template.root, (
        "the fixture handed out the template itself, not a copy"
    )
    assert _live_builds() == builds_before, (
        "asking for a workspace built one instead of copying the template"
    )
    assert _live_copies() == copies_before + 1, "asking for a workspace did not hand out a copy"

    second = _copy_live_workspace(live_template.root, tmp_path_factory.getbasetemp() / "second")
    assert second != live_template.root
    assert _live_builds() == builds_before, "asking for a second copy rebuilt the template"
    assert _live_copies() == copies_before + 2, "the second copy was not handed out as one"


def test_one_tests_writes_are_invisible_to_the_next(
    live_template: _LiveTemplate,
    live_workspace: _LiveWorkspace,
    tmp_path: Path,
) -> None:
    """A write into one workspace is not in the template or the next one.

    **This is the witness of the copy.** Two workspaces are taken from the
    template inside one test, so the witness does not depend on the order
    the rest of the file runs in: the first is written into, and the second
    — and the template — are asked for what was written.

    **Two writes, because there are two ways to copy.** A new file catches a
    fixture that hands out the template itself. An *edit of the store the
    template already holds* catches a copy made of hard links, which a new
    file would not: the link is the same file under two names, so the edit
    is visible through both. The store is the file edited, because the store
    is what a test's own CLI commands write to.
    """
    second = _copy_live_workspace(live_template.root, tmp_path / "second-workspace")
    template_store = locate(live_template.root).database_path
    first_store = locate(live_workspace.root).database_path
    second_store = locate(second).database_path
    template_bytes = template_store.read_bytes()
    second_bytes = second_store.read_bytes()

    (live_workspace.root / "written-by-the-isolation-witness.txt").write_text(
        "the first test was here", encoding="utf-8"
    )
    first_store.write_bytes(first_store.read_bytes() + b"a byte the first workspace wrote")

    assert live_workspace.root != second
    assert live_template.root != live_workspace.root
    assert not (second / "written-by-the-isolation-witness.txt").exists(), (
        "the first workspace's write reached the second's"
    )
    assert not (live_template.root / "written-by-the-isolation-witness.txt").exists(), (
        "a workspace's write reached the template, so every later copy carries it"
    )
    assert template_store.read_bytes() == template_bytes, (
        "the first workspace's write reached the template's store"
    )
    assert second_store.read_bytes() == second_bytes, (
        "the first workspace's write reached the second's store"
    )
