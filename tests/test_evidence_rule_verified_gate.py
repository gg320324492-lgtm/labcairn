"""What the evidence gate does with a record a rule verified.

**Why this file exists.** The record
``docs/acceptance/LC-P4-PILOT-verified-by-rule-unreachable-2026-11-28.md``
measured that ``labcairn.evidence.store.advance`` -- the store's only writer of
``verified_by_rule`` -- had no caller in the product, so no surface could put a
record in that state and **half the evidence machinery described a state
nothing could reach**: the second half of ``CITABLE_STATUSES``, the gate's C2
and C3 re-verification, and the middle member of ``FINDING_STATUSES``. The
verify door has since been wired, so the state is reachable -- and **nothing
had measured what the gate does with it**.

This file is that measurement, and it is a witness rather than a report: each
test is a property the tree should hold, and each fails when the property
breaks.

**What the gate does.** It **re-verifies**; it does not take the logged verdict
as it stands. A ``verified_by_rule`` record's log holds the verdict that earned
it, and the gate **re-runs the check the log records** and compares. When the
re-run disagrees with the log, the disagreement is a finding in its own right
-- kind ``drift`` -- and the gate refuses. This is the tree's own rule
(``gate.py``: *"The gate re-runs the checks; it does not read their verdicts"*)
and this file pins it for the checks the verify door can produce.

**What is live and what is only described.** Every finding the record listed
as unreachable is measured here, and the answer is that each is now reachable
**and each does something**:

* the second half of ``CITABLE_STATUSES`` -- a rule-verified record is
  citable, and the gate judges it;
* the gate's **C2 and C3 re-verification** -- a record verified by C2 or by C3
  is re-verified by that same check, and a moved quotation or a moved number is
  a ``drift`` finding;
* the middle member of ``FINDING_STATUSES`` -- a report states a rule-verified
  record as a finding, and **in a report the product actually produced**.

**The properties that deserve a witness, and the ones that do not.** A gate
that *reads* a logged verdict instead of re-running the check is a different
gate, and a weaker one: it cannot see a source that moved since the verdict was
written. That is a property the tree should hold, and the C2 and C3 cases here
are its witnesses -- each one fails the moment the re-run is removed. What is
**merely described** -- that a rule-verified record is *reported* as a finding,
and *reachably* so -- is a statement about the report layer's own vocabulary,
which :mod:`labcairn.reports.model` already enforces by refusing a claim that
rests on a record outside ``FINDING_STATUSES``. The reachability half is
witnessed here end to end, through the CLI, because "the set contains a status
no product can produce" is a claim about the product and not about a set.

**Every case runs against a real migrated store with a real source, a real
page, a real cell and real anchors.** A stubbed ledger would make these
assertions statements about the stub.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import text as sql_text
from sqlalchemy.engine import Connection
from test_cli_support import run_cli
from test_cli_support import (
    workspace as _workspace_fixture,
)

from conftest import migrated_database_from
from labcairn.db.session import create_db_engine
from labcairn.evidence.gate import evaluate_records, evaluate_task
from labcairn.evidence.index import LabCairnIndex
from labcairn.evidence.record import EvidenceRecord
from labcairn.evidence.states import (
    KIND_CHECK_SUITES,
    CheckKind,
    EvidenceCreator,
    EvidenceKind,
    VerificationStatus,
)
from labcairn.evidence.store import advance, append_record, load_record
from labcairn.material.addressing import render_locator_key
from labcairn.sources.locators import CsvLocator, PdfLocator

pytestmark = pytest.mark.negative

workspace = _workspace_fixture

NOW = dt.datetime(2026, 10, 19, tzinfo=dt.UTC)
SHA = "a" * 64
OTHER_SHA = "b" * 64
SPAN = "Dijkstra's algorithm is not greedy."

Store = tuple[Connection, LabCairnIndex]


# --------------------------------------------------------------------------- #
# the rig: a source, a page, a cell, and anchors onto each
# --------------------------------------------------------------------------- #


@pytest.fixture()
def store(migrated_database_template: Path, tmp_path: Path) -> Iterator[Store]:
    """A source, a page, a cell, and the anchors onto them."""
    target = tmp_path / "gate.db"
    migrated_database_from(migrated_database_template, target)
    engine = create_db_engine(target)
    connection = engine.connect()

    page_key = render_locator_key(PdfLocator(page=2))
    cell_key = render_locator_key(CsvLocator(row=2, column="latency_ms"))
    with connection.begin():
        connection.execute(
            sql_text(
                "INSERT INTO sources (source_id, owner_id, kind, display_name, relative_path,"
                " content_sha256, size_bytes, readability, readability_disclosure, identifiers,"
                " ingested_at, schema_version)"
                " VALUES ('src-1','local-user','pdf','a.pdf','a.pdf',:sha,1,'readable',NULL,"
                "'[]',:now,1)"
            ),
            {"sha": SHA, "now": NOW},
        )
        for key, page, row_no, body in (
            (page_key, 2, None, SPAN),
            (cell_key, None, 2, "3.50"),
        ):
            connection.execute(
                sql_text(
                    "INSERT INTO source_texts (source_content_sha256, extraction_version,"
                    " locator_kind, locator_key, page, row_number, column_name, text,"
                    " text_sha256, created_at)"
                    " VALUES (:sha,'v1',:kind,:key,:page,:row,:col,:body,:tsha,:now)"
                ),
                {
                    "sha": SHA,
                    "kind": "pdf" if page is not None else "csv",
                    "key": key,
                    "page": page,
                    "row": row_no,
                    "col": None if page is not None else "latency_ms",
                    "body": body,
                    "tsha": hashlib.sha256(body.encode()).hexdigest(),
                    "now": NOW,
                },
            )
        for anchor_id, key in (
            ("a-page", page_key),
            ("a-cell", cell_key),
        ):
            connection.execute(
                sql_text(
                    "INSERT INTO source_anchors (anchor_id, source_id, kind, locator_key,"
                    " bound_source_sha256, excerpt_sha256, created_at)"
                    " VALUES (:aid,'src-1','quotation',:key,:sha,NULL,:now)"
                ),
                {"aid": anchor_id, "key": key, "sha": SHA, "now": NOW},
            )
    connection.commit()
    yield connection, LabCairnIndex(connection)
    engine.dispose()


def _claim(evidence_id: str, **overrides: object) -> EvidenceRecord:
    base: dict[str, object] = {
        "evidence_id": evidence_id,
        "task_id": "task-1",
        "kind": EvidenceKind.CLAIM,
        "text": "A claim about the greedy characterisation.",
        "anchor_ids": ("a-page",),
        "extracted_span": SPAN,
        "extracted_span_sha256": hashlib.sha256(SPAN.encode()).hexdigest(),
        "source_content_hash": SHA,
        "status": VerificationStatus.EXTRACTED,
        "created_by": EvidenceCreator.RULE,
        "created_by_id": "seed",
        "created_at": NOW,
    }
    base.update(overrides)
    return EvidenceRecord(**base)  # type: ignore[arg-type]


def _numeric(evidence_id: str, value: float, **overrides: object) -> EvidenceRecord:
    base: dict[str, object] = {
        "evidence_id": evidence_id,
        "task_id": "task-1",
        "kind": EvidenceKind.NUMERIC,
        "text": None,
        "value": value,
        "unit": "ms",
        "tolerance": 0.01,
        "anchor_ids": ("a-cell",),
        "extracted_span": str(value),
        "extracted_span_sha256": hashlib.sha256(str(value).encode()).hexdigest(),
        "source_content_hash": SHA,
        "status": VerificationStatus.EXTRACTED,
        "created_by": EvidenceCreator.RULE,
        "created_by_id": "seed",
        "created_at": NOW,
    }
    base.update(overrides)
    return EvidenceRecord(**base)  # type: ignore[arg-type]


def _verified_by(
    connection: Connection,
    index: LabCairnIndex,
    evidence_id: str,
    check: CheckKind,
) -> None:
    """Move a record to ``verified_by_rule`` by running its kind's suite.

    **The record's kind decides the suite**, so *check* is the one the test
    is about and the other member of the suite runs with it: a ``claim`` is
    held to C1+C2, a ``numeric`` record to C1+C3. The move is the store's own,
    through the same writer the verify door calls, so the record's log and its
    status are the product's own and not a hand-built row.
    """
    suite = KIND_CHECK_SUITES[load_record(connection, evidence_id).kind]  # type: ignore[union-attr]
    advance(
        connection,
        evidence_id,
        VerificationStatus.VERIFIED_BY_RULE,
        index=index,
        checks=tuple(sorted(suite | {check}, key=lambda member: member.value)),
        checked_at=NOW,
    )


def _logged(connection: Connection, evidence_id: str) -> tuple[tuple[str, str], ...]:
    record = load_record(connection, evidence_id)
    assert record is not None
    return tuple((entry.check.value, entry.outcome.value) for entry in record.verification_log)


# --------------------------------------------------------------------------- #
# the gate re-verifies; it does not read the verdict
# --------------------------------------------------------------------------- #


def test_a_rule_verified_record_is_re_verified_and_the_re_run_is_compared(
    store: Store,
) -> None:
    """The gate re-runs the check the log records, and compares.

    This is the tree's own rule stated as a witness. ``gate.py`` says it twice
    and means it both times: *"The gate re-runs the checks; it does not read
    their verdicts"*, and *"A re-run that disagrees with the log is itself a
    finding"*.

    The witness is the disagreement: the record's log says ``c2`` concluded
    ``pass``, the quotation in the source has since moved, and the gate
    **re-runs C2** and finds ``fail``. A gate that read the verdict would have
    passed the record, and this test is red the moment the re-run is removed.
    """
    connection, index = store
    append_record(connection, _claim("ev-1"))
    _verified_by(connection, index, "ev-1", CheckKind.C2)
    # The claim's suite is C1+C2, so both ran and both passed; C2 is the one
    # this test then moves the quotation under.
    assert _logged(connection, "ev-1") == (("c1", "pass"), ("c2", "pass"))
    assert evaluate_task(connection, task_id="task-1", index=index).passed

    # The quotation moves under the record. Nothing about the record changed:
    # its log still says the rule passed.
    connection.execute(
        sql_text(
            "UPDATE source_texts SET text = :body, text_sha256 = :tsha WHERE locator_key = :key"
        ),
        {
            "body": "Something else entirely.",
            "tsha": hashlib.sha256(b"Something else entirely.").hexdigest(),
            "key": render_locator_key(PdfLocator(page=2)),
        },
    )
    connection.commit()

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert [finding.kind for finding in result.findings] == ["drift"]
    reason = result.findings[0].reason
    assert "c2" in reason
    assert "'pass'" in reason and "'fail'" in reason
    assert "no longer holds" in reason
    assert result.citable == ()


def test_a_rule_verified_record_whose_number_moved_is_re_verified_by_c3(
    store: Store,
) -> None:
    """C3 is re-run too, which the gap record called dead code.

    The record
    ``docs/acceptance/LC-P4-PILOT-verified-by-rule-unreachable-2026-11-28.md``
    said the gate's C2 and C3 re-verification *"is dead code on any record the
    product wrote"*, because a product-written log held C4 entries at most.
    The verify door changed that: a log can now hold a C3 pass, and the gate
    re-runs it.

    Here the **number** moves rather than the source bytes, so this is C3's
    own question -- *does the cell still say what the record says?* -- and not
    C1's. The finding names ``c3``, which is how a reader knows which rule no
    longer holds.
    """
    connection, index = store
    append_record(connection, _numeric("ev-1", 3.50))
    _verified_by(connection, index, "ev-1", CheckKind.C3)
    # The numeric suite is C1+C3, so both ran and both passed.
    assert _logged(connection, "ev-1") == (("c1", "pass"), ("c3", "pass"))
    assert evaluate_task(connection, task_id="task-1", index=index).passed

    # The cell now says something else. The source's own hash has not moved,
    # so C1 still passes and only C3 can see this.
    connection.execute(
        sql_text(
            "UPDATE source_texts SET text = '9.00', text_sha256 = :tsha WHERE locator_key = :key"
        ),
        {
            "tsha": hashlib.sha256(b"9.00").hexdigest(),
            "key": render_locator_key(CsvLocator(row=2, column="latency_ms")),
        },
    )
    connection.commit()

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert [finding.kind for finding in result.findings] == ["drift"]
    assert "c3" in result.findings[0].reason
    assert "no longer holds" in result.findings[0].reason


def test_the_two_verdicts_that_disagree_are_reported_as_a_disagreement(
    store: Store,
) -> None:
    """What the gate reports when the log and the re-run disagree.

    **One fact, one finding.** The gate names the check, the verdict the log
    records and the verdict the re-run reaches, and says that the recorded
    verification no longer holds. It does not report the same drift twice: the
    record's log holds a C1 verdict that disagrees with today's, so
    ``_the_source_still_supports`` stays quiet -- *"one fact is one finding"* --
    and the set carries a single ``drift``.
    """
    connection, index = store
    append_record(connection, _claim("ev-1"))
    _verified_by(connection, index, "ev-1", CheckKind.C1)

    connection.execute(
        sql_text("UPDATE sources SET content_sha256 = :sha WHERE source_id = 'src-1'"),
        {"sha": OTHER_SHA},
    )
    connection.commit()

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.kind == "drift"
    assert finding.evidence_id == "ev-1"
    assert "c1" in finding.reason
    assert "no longer holds" in finding.reason
    # The report cites nothing when the gate refuses: the "cites nothing" half
    # of ADR-0004 A1.
    assert result.citable == ()


def test_a_rule_verified_record_is_asked_about_its_source_and_the_log_agrees(
    store: Store,
) -> None:
    """C1 runs for a citable record either way, and here the log and the re-run agree.

    **A rule-verified record now always holds a C1 verdict.** The kind's suite
    is what earned the status, and every suite in ``KIND_CHECK_SUITES``
    contains C1 — so the "the log records no C1 verdict" case cannot arise for
    a record the verify door moved. It still arises for an attested record,
    whose log holds C4 alone, and that is where
    ``test_an_attested_record_is_asked_about_its_source_with_no_c1_in_its_log``
    watches it.

    What this test pins is the rule-verified half: the source moves, C1's
    re-run disagrees with the recorded pass, and the finding is the
    disagreement — reported once, with the record's own verdict in it.
    """
    connection, index = store
    append_record(connection, _claim("ev-1"))
    _verified_by(connection, index, "ev-1", CheckKind.C2)
    assert _logged(connection, "ev-1") == (("c1", "pass"), ("c2", "pass"))

    connection.execute(
        sql_text("UPDATE sources SET content_sha256 = :sha WHERE source_id = 'src-1'"),
        {"sha": OTHER_SHA},
    )
    connection.commit()

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert [finding.kind for finding in result.findings] == ["drift"]
    reason = result.findings[0].reason
    assert "concluded 'pass', but re-running it now concludes 'fail'" in reason
    assert "no longer holds" in reason


def test_a_rule_verified_record_is_citable_and_the_gate_judges_it(store: Store) -> None:
    """The second half of ``CITABLE_STATUSES`` is live.

    Before the verify door, a report could cite only a person's word. Now a
    rule's pass is citable too, and the gate judges the record -- it is in
    ``considered``, and it is in ``citable``.
    """
    connection, index = store
    append_record(connection, _claim("ev-1"))
    _verified_by(connection, index, "ev-1", CheckKind.C1)

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert result.passed
    assert result.findings == ()
    assert result.considered == ("ev-1",)
    assert result.citable == ("ev-1",)


def test_the_subset_door_judges_a_rule_verified_record(store: Store) -> None:
    """The report's own door -- the one that judges what the document states.

    The report gathers the claims it states as established and hands the gate
    exactly those ids. A rule-verified record is one of them, so the gate sees
    it, and a record the report does not carry is not the report's refusal.
    """
    connection, index = store
    append_record(connection, _claim("ev-1"))
    append_record(connection, _numeric("ev-2", 3.50))
    _verified_by(connection, index, "ev-1", CheckKind.C1)

    judged = evaluate_records(connection, task_id="task-1", index=index, evidence_ids=("ev-1",))
    assert judged.passed
    assert judged.considered == ("ev-1",)
    assert judged.citable == ("ev-1",)

    # And the record the report does not carry is refused on its status --
    # which is the report's own text stating it, not a finding about it.
    excluded = evaluate_records(connection, task_id="task-1", index=index, evidence_ids=("ev-2",))
    assert not excluded.passed
    assert [finding.kind for finding in excluded.findings] == ["status"]


# --------------------------------------------------------------------------- #
# the report states it, and a report the product made says so
# --------------------------------------------------------------------------- #


@pytest.mark.e2e
def test_a_report_states_a_rule_verified_record_as_a_finding(workspace: Path) -> None:
    """The middle member of ``FINDING_STATUSES`` is live, in a real report.

    The gap record said the middle member of ``FINDING_STATUSES`` was
    unreachable, so *"a report can state findings in ``extracted`` and
    ``user_attested`` only"*. The verify door changed that, and this is the
    measurement: a workspace the CLI made, a claim the CLI recorded, a rule the
    CLI ran, and a report the CLI rendered -- which states the record as a
    finding, **with its status beside it**, and passes the gate.

    The report is a real artefact of the product, not a document built by
    hand, so "the state is reachable" is measured against the product rather
    than against a set.
    """
    workspace_root = workspace
    materials = workspace_root / "materials"
    materials.mkdir(parents=True, exist_ok=True)
    (materials / "one.csv").write_text("a,b\n1,2\n", encoding="utf-8")

    created = run_cli(
        "--workspace",
        str(workspace_root),
        "task",
        "create",
        "--title",
        "Read the literature",
        "--objective",
        "Establish what the corpus says.",
        "--criterion",
        "A cited answer.",
        "--json",
    )
    assert created.returncode == 0, created.stdout + created.stderr
    task_id = str(created.json()["task_id"])

    ingested = run_cli("--workspace", str(workspace_root), "sources", "ingest", "--json")
    assert ingested.returncode == 0, ingested.stdout + ingested.stderr
    source_id = str(ingested.json()["source_ids"][0])

    addresses = run_cli(
        "--workspace",
        str(workspace_root),
        "sources",
        "addresses",
        "--source",
        source_id,
        "--json",
    )
    assert addresses.returncode == 0, addresses.stdout + addresses.stderr
    matches = [item for item in addresses.json() if item["text"].strip() == "2"]
    assert len(matches) == 1, matches
    address = str(matches[0]["locator_key"])

    claimed = run_cli(
        "--workspace",
        str(workspace_root),
        "task",
        "claim",
        "--source",
        source_id,
        "--address",
        address,
        "--kind",
        "numeric",
        "--value",
        "2.0",
        "--unit",
        "dimensionless",
        "--tolerance",
        "0.01",
        "--json",
    )
    assert claimed.returncode == 0, claimed.stdout + claimed.stderr
    evidence_id = str(claimed.json()["record"]["evidence_id"])

    # A numeric record is held to C1+C3, so the suite is what earns the status:
    # one check's pass moves nothing, and the refusal names the other. C3 runs
    # first, because C1's pass would land before C3's and the record would then
    # already hold a C1 verdict — a second attempt with C1 would be asking for
    # a move the record has made.
    partial = run_cli(
        "--workspace",
        str(workspace_root),
        "task",
        "claim-verify",
        evidence_id,
        "--check",
        "c3",
        "--json",
    )
    assert partial.returncode != 0, "a numeric record verified by C3 alone must be refused"
    assert "c1" in partial.stdout

    # **The suite is completed by the second check, which moves the record.**
    # A refused move still commits the verdict it ran — the store appends
    # before it judges — so C3's pass is already in the log, and C1's pass is
    # the one that completes C1+C3. This is the shape a person working through
    # the door sees: the first attempt is refused with the missing check
    # named, and the second moves it.
    verified = run_cli(
        "--workspace",
        str(workspace_root),
        "task",
        "claim-verify",
        evidence_id,
        "--check",
        "c1",
        "--json",
    )
    assert verified.returncode == 0, verified.stdout + verified.stderr

    reported = run_cli("--workspace", str(workspace_root), "task", "report", "--json")
    assert reported.returncode == 0, reported.stdout + reported.stderr
    payload = reported.json()

    # The gate judged the record and passed it.
    assert payload["evidence_gate"]["passed"] is True
    assert payload["evidence_gate"]["considered"] == [evidence_id]
    assert payload["unjudged_records"] == []

    # The document states it as a finding, and the finding carries the status.
    document = json.loads(
        (workspace_root / "output" / task_id / "report" / "v1" / "report.json").read_text(
            encoding="utf-8"
        )
    )
    assert len(document["claims"]) == 1
    assert document["claims"][0]["record"]["status"] == "verified_by_rule"

    # And the rendered report says so in words a reader can see. The Markdown
    # writer escapes the underscore -- ``_`` is in its escape table -- so the
    # status appears as ``verified\_by\_rule``. The escaping is the writer's
    # own rule and is not what this test is about; what matters is that the
    # status reaches the page.
    rendered = (workspace_root / "output" / task_id / "report" / "v1" / "report.md").read_text(
        encoding="utf-8"
    )
    assert r"verified\_by\_rule" in rendered
