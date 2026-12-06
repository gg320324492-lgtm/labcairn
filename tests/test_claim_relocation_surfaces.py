"""The remedy's second step, driven through the surfaces a person reaches.

**What this file watches.** The record
``docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md`` §6 measured that
the report's own refusal names a remedy — *"Ingest the material again, then
re-verify or re-attest the claims it carries"* — and that the second half of it
could not be carried out, because nothing under ``src/`` wrote ``extracted``
as a transition. ``tests/test_claim_relocation.py`` watches the operation
itself; this file watches the two surfaces that carry it, and it watches them
**the way a person reaches them**: the console script for the CLI, and an
HTTP request for the API.

**The remedy now has three steps.** The refusal says *"Ingest the material
again, then relocate the claims it carries, then re-verify or re-attest
them"*: the ingest moves the ledger's row, the relocation re-binds the claim
to the bytes the source holds now and returns it to ``extracted``, and the
verify door makes it citable again. The relocation is the step that did not
exist, and it is what this file drives through the two surfaces.

**The property is one sentence: a task whose material moved can produce a
report again.** Each test below is a part of it, and each names how it fails.

**The CLI carries the move.** ``task claim-relocate`` re-binds the claim to
the material's current bytes and returns the record to ``extracted``. The
command is driven as a **real process** — the console script, not a call into
the command's function — because the console script is what the product
installs, and a witness that called the function directly would be a witness
of a function rather than of a surface. The JSON body is the layer's own
result model, so the assertion is on the product's contract and not on the
command's wording.

**The API carries the same move.** ``POST /records/{id}/relocate`` answers
with the same model the CLI's ``--json`` prints, and the two surfaces' answer
is one answer: the record the route moves is the record the command moves.

**The report is written afterwards.** This is the property the whole round
turned on, and it is driven through the console script: the report is
**refused** while the material has moved, and **written** after the
relocation and the re-verification. A surface that could move the record but
not produce the report would have closed the door on the ledger without
opening one on the product.

**A refusal through a surface is a refusal, not a crash.** The command
exits with the CLI's refusal code and the JSON body carries the layer's
refusal reason, so an API caller and a person at a terminal read one
vocabulary for every refusal.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from cli_workspace_templates import (
    task_id as _rig_task_id,
)
from cli_workspace_templates import (
    workspace as _rig_workspace,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_cli_evidence_writer import _addresses, _ingest
from test_cli_support import run_cli

from labcairn.api import create_app
from labcairn.cli.commands import EXIT_REFUSED
from labcairn.db.repository import events_after
from labcairn.evidence.store import load_record
from labcairn.runtime.event import EventStreamPage, EventStreamRequest

#: The rig's own workspace fixtures, bound under the names this file's tests
#: ask for. They come from ``cli_workspace_templates``: the CLI runs ``init``
#: once for the run and each test is handed a copy. A fixture is found by the
#: name it is bound to in the module's namespace, not by the name it was
#: imported under.
task_id = _rig_task_id
workspace = _rig_workspace

#: This file drives the relocation through the console script and through the
#: API, so it says so: the marker is the file's own statement of its class,
#: and the harness reads it rather than the partition table.
pytestmark = pytest.mark.e2e

#: The instant the writes are dated with, as the application tests date theirs.
_MOMENT = datetime(2026, 1, 1, tzinfo=UTC)

#: The origin the service's own guard accepts.
_OWN_ORIGIN = "http://127.0.0.1:8000"

#: The material the claim is read from, and what it says.
_NOTES_TEXT = "The yield across the five runs was 4.253 percent.\n"

#: What the note says **after** the material moved. The sentence survives, so
#: the address still answers in the new bytes -- which is what makes the
#: relocation possible at all.
_NOTES_TEXT_MOVED = "The yield across the five runs was 4.253 percent.\n\nA new line.\n"


class _StoreEventSource:
    """The event source the service's host gives it.

    It reads the store's event log, which is what the port is for; the API
    package may not reach the store, so the host supplies this. It keeps no
    session: the caller hands it one per read. The verify door's own test file
    defines the same small adapter for the same reason -- it is the host's
    half of the port, not the service's.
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


def _write_the_material(workspace: Path) -> None:
    """Put the material the claim is read from into the workspace."""
    materials = workspace / "materials"
    materials.mkdir(parents=True, exist_ok=True)
    (materials / "notes.md").write_text(_NOTES_TEXT, encoding="utf-8")


def _move_the_material(workspace: Path) -> None:
    """Change the material's bytes, keeping the sentence the claim quotes."""
    (workspace / "materials" / "notes.md").write_text(_NOTES_TEXT_MOVED, encoding="utf-8")


def _ingest_through_the_console(workspace: Path) -> None:
    """Read the material again, which is how the ledger learns it moved."""
    ingested = run_cli("--workspace", str(workspace), "sources", "ingest", "--json")
    assert ingested.returncode == 0, ingested.stderr


def _claim_through_the_console(workspace: Path) -> str:
    """Record the claim through the console script, and return its id."""
    source_id = _ingest(workspace)
    address = next(
        item
        for item in _addresses(workspace, source_id)
        if item["text"].strip().startswith("The yield")
    )
    claimed = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "claim",
        "--source",
        source_id,
        "--address",
        address["locator_key"],
        "--text",
        address["text"].strip(),
        "--json",
    )
    assert claimed.returncode == 0, claimed.stderr
    return str(claimed.json()["record"]["evidence_id"])


def _verified_through_the_console(workspace: Path, evidence_id: str) -> None:
    """Make the claim citable by a rule, through the console script.

    A claim is held to C1 and C2 (the kind-suite rule, 2026-12-06), and the
    command names one check per call. The first call's verdict is committed
    and its move refused for the check still missing; the second completes
    the suite. Both are the command a person types.
    """
    partial = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "claim-verify",
        evidence_id,
        "--check",
        "c1",
        "--json",
    )
    assert partial.returncode == 3, partial.stderr
    verified = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "claim-verify",
        evidence_id,
        "--check",
        "c2",
        "--json",
    )
    assert verified.returncode == 0, verified.stderr
    assert verified.json()["record"]["status"] == "verified_by_rule"


def test_the_console_command_moves_the_claim_back_to_extracted(
    workspace: Path, task_id: str
) -> None:
    """``task claim-relocate`` re-binds the claim and returns it to ``extracted``.

    The status it leaves behind is the state the verify door and the
    attestation door both write from, so this is the step that makes the
    remedy's second half possible at all.

    **How it fails:** without the command the record would still be
    ``verified_by_rule`` over bytes the source no longer holds, and the
    assertion on ``status`` would read ``verified_by_rule`` instead of
    ``extracted``.
    """
    _write_the_material(workspace)
    evidence_id = _claim_through_the_console(workspace)
    _verified_through_the_console(workspace, evidence_id)

    _move_the_material(workspace)
    _ingest_through_the_console(workspace)

    relocated = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "claim-relocate",
        evidence_id,
        "--json",
    )

    assert relocated.returncode == 0, relocated.stderr
    body = relocated.json()
    assert body["previous_status"] == "verified_by_rule"
    assert body["record"]["status"] == "extracted"
    assert body["bound_source_sha256"], "the command did not say what the claim is bound to"


def test_the_console_command_refuses_a_claim_that_did_not_drift(
    workspace: Path, task_id: str
) -> None:
    """A refusal through the console is the CLI's refusal code and vocabulary.

    **How it fails:** a relocation that moved a record whose material had not
    moved would record a change that did not happen, and the assertion on the
    exit code would read ``0`` instead of the refusal code.
    """
    _write_the_material(workspace)
    evidence_id = _claim_through_the_console(workspace)
    _verified_through_the_console(workspace, evidence_id)

    refused = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "claim-relocate",
        evidence_id,
        "--json",
    )

    assert refused.returncode == EXIT_REFUSED
    assert refused.json()["reason"] == "relocation_not_drifted"


def test_the_report_is_written_after_the_relocation(workspace: Path, task_id: str) -> None:
    """The property the whole round turned on, driven through the console.

    Before the remedy the report is **refused**: the gate objects to a
    record that cites bytes the source no longer holds. After the relocation
    and the re-verification the report is **written**, and the material's own
    sentence is in it.

    **How it fails:** a surface that could move the record but not produce the
    report would leave the second assertion failing -- the render would be
    refused, or the sentence would not be there.
    """
    _write_the_material(workspace)
    evidence_id = _claim_through_the_console(workspace)
    _verified_through_the_console(workspace, evidence_id)

    _move_the_material(workspace)
    _ingest_through_the_console(workspace)

    refused = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "report",
        "--path",
        "report",
        "--json",
    )
    assert refused.returncode == EXIT_REFUSED, refused.stdout
    assert refused.json()["reason"] == "report_evidence_refused"

    relocated = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "claim-relocate",
        evidence_id,
        "--json",
    )
    assert relocated.returncode == 0, relocated.stderr
    _verified_through_the_console(workspace, evidence_id)

    rendered = run_cli(
        "--workspace",
        str(workspace),
        "task",
        "report",
        "--path",
        "report",
        "--json",
    )
    assert rendered.returncode == 0, rendered.stdout
    revision = rendered.json()["receipt"]["revision"]
    markdown = (workspace / "output" / task_id / "report" / f"v{revision}" / "report.md").read_text(
        encoding="utf-8"
    )
    plain = markdown.replace("\\", "")
    assert "The yield across the five runs was 4.253 percent." in plain


def test_the_api_route_moves_the_same_record_the_command_moves(
    workspace: Path, task_id: str
) -> None:
    """``POST /records/{id}/relocate`` answers with the layer's own model.

    The route and the command are two ways to one operation, so they must be
    one answer: the response body is the same model the CLI's ``--json``
    prints, and the record the route moves is the record the command moves.

    **How it fails:** a route that returned its own shape, or that moved a
    record of its own, would break the assertion on the status the layer
    holds afterwards.
    """
    from test_cli_support import _context as _cli_context

    _write_the_material(workspace)
    evidence_id = _claim_through_the_console(workspace)
    _verified_through_the_console(workspace, evidence_id)

    _move_the_material(workspace)
    _ingest_through_the_console(workspace)

    with _cli_context(workspace, task_id) as context:
        app = create_app(context, event_source=_StoreEventSource())
        with TestClient(app) as client:
            token = client.get("/session").json()["token"]
            headers = {"Origin": _OWN_ORIGIN, "Authorization": f"Bearer {token}"}

            moved = client.post(f"/records/{evidence_id}/relocate", headers=headers)

    assert moved.status_code == 200, moved.text
    body = moved.json()
    assert body["previous_status"] == "verified_by_rule"
    assert body["record"]["status"] == "extracted"
    assert body["record"]["evidence_id"] == evidence_id

    with _cli_context(workspace, task_id) as context:
        record = load_record(context.store.session.connection(), evidence_id)
    assert record is not None
    assert record.status.value == "extracted", (
        "the route's answer and the ledger's own row must be one answer"
    )
