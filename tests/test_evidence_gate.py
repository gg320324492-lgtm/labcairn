"""The final evidence gate.

The work order's acceptance is four sentences: a fabricated DOI or source, a
wrong locator, missing evidence and conflicting numbers must all fail. Each has
a test here, and each fails for a *different* reason -- which is the point.
A gate that caught all four for one reason would be catching a symptom.

The gate re-runs the checks rather than reading the log, and most of these
tests are about that. A stored verdict says what was true when it was made; a
report is made later, and ADR-0004 I4 says a record whose source has drifted is
invalidated rather than quietly kept. So the gate asks the source again.

Every case runs against a real migrated store with a real source, a real page
and real anchors. A stubbed ledger would make these assertions statements
about the stub.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import text as sql_text
from sqlalchemy.engine import Connection

from conftest import migrated_database_from
from labcairn.db.session import create_db_engine
from labcairn.evidence.checks.c3 import C3_CHECKER_ID
from labcairn.evidence.gate import evaluate_records, evaluate_task
from labcairn.evidence.index import LabCairnIndex
from labcairn.evidence.record import EvidenceRecord, VerificationRecord
from labcairn.evidence.states import (
    CheckKind,
    CheckOutcome,
    EvidenceCreator,
    EvidenceKind,
    NormalizationProfile,
    VerificationStatus,
)
from labcairn.evidence.store import advance, append_record, attest, load_record
from labcairn.material.addressing import render_locator_key
from labcairn.sources.locators import CsvLocator, PdfLocator

pytestmark = pytest.mark.negative

NOW = dt.datetime(2026, 10, 19, tzinfo=dt.UTC)
SHA = "a" * 64
OTHER_SHA = "b" * 64

Store = tuple[Connection, LabCairnIndex]


@pytest.fixture()
def store(migrated_database_template: Path, tmp_path: Path) -> Iterator[Store]:
    """A source, a page, two cells, and anchors onto each."""
    target = tmp_path / "gate.db"
    migrated_database_from(migrated_database_template, target)
    engine = create_db_engine(target)
    connection = engine.connect()

    page_key = render_locator_key(PdfLocator(page=2))
    cell_key = render_locator_key(CsvLocator(row=2, column="latency_ms"))
    cell2_key = render_locator_key(CsvLocator(row=3, column="latency_ms"))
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
            (page_key, 2, None, "Dijkstra's algorithm is not greedy."),
            (cell_key, None, 2, "3.50"),
            (cell2_key, None, 3, "3.50"),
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
            ("a-cell2", cell2_key),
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


def _claim(
    evidence_id: str,
    *,
    status: str = "extracted",
    anchors: tuple[str, ...] = ("a-page",),
    created_by: str = "rule",
    task_id: str = "task-1",
    span: str = "Dijkstra's algorithm is not greedy.",
) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=evidence_id,
        task_id=task_id,
        kind=EvidenceKind.CLAIM,
        text="A claim about the greedy characterisation.",
        anchor_ids=anchors,
        extracted_span=span,
        extracted_span_sha256=hashlib.sha256(span.encode()).hexdigest(),
        source_content_hash=SHA,
        status=VerificationStatus(status),
        created_by=EvidenceCreator(created_by),
        created_by_id="seed",
        created_at=NOW,
    )


def _numeric(evidence_id: str, value: float, *, task_id: str = "task-1") -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=evidence_id,
        task_id=task_id,
        kind=EvidenceKind.NUMERIC,
        text=None,
        value=value,
        unit="ms",
        tolerance=0.01,
        anchor_ids=("a-cell",),
        extracted_span=str(value),
        extracted_span_sha256=hashlib.sha256(str(value).encode()).hexdigest(),
        source_content_hash=SHA,
        status=VerificationStatus.EXTRACTED,
        created_by=EvidenceCreator.RULE,
        created_by_id="seed",
        created_at=NOW,
    )


def _verify(connection: Connection, index: LabCairnIndex, evidence_id: str) -> None:
    """Move a claim to ``verified_by_rule`` by running its kind's suite.

    A ``claim`` is held to C1+C2 (``KIND_CHECK_SUITES``), so both run; the
    gate then judges a record whose whole suite passed.
    """
    advance(
        connection,
        evidence_id,
        VerificationStatus.VERIFIED_BY_RULE,
        index=index,
        checks=(CheckKind.C1, CheckKind.C2),
        checked_at=NOW,
    )


# --------------------------------------------------------------------------- #
# the gate passes
# --------------------------------------------------------------------------- #


def test_a_task_with_one_verified_record_passes(store: Store) -> None:
    connection, index = store
    append_record(connection, _claim("ev-1"))
    _verify(connection, index, "ev-1")

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert result.passed
    assert result.findings == ()
    assert result.citable == ("ev-1",)


def test_a_persons_attestation_is_citable_too(store: Store) -> None:
    """``user_attested`` is a person's word, and a report may cite it.

    A gate that accepted only a rule's pass would make a human's attestation
    uncitable, which is the opposite of what it is for.
    """
    connection, index = store
    append_record(connection, _claim("ev-1", created_by="user"))
    attest(connection, "ev-1", user_id="dr-who", note="I read it.", checked_at=NOW)

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert result.passed
    assert result.citable == ("ev-1",)


def test_a_task_with_no_records_passes(store: Store) -> None:
    """Nothing to check is not a failure, but it is also nothing to cite."""
    connection, index = store
    result = evaluate_task(connection, task_id="task-empty", index=index)
    assert result.passed
    assert result.citable == ()


# --------------------------------------------------------------------------- #
# the four things the work order says must fail
# --------------------------------------------------------------------------- #


def test_a_record_that_was_never_verified_fails(store: Store) -> None:
    """Missing evidence: located, but nothing has confirmed it."""
    connection, index = store
    append_record(connection, _claim("ev-1", status="extracted"))

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert [f.kind for f in result.findings] == ["status"]
    assert result.citable == ()


def test_a_record_with_no_anchor_at_all_fails(store: Store) -> None:
    """A record that cites nothing has nothing behind it."""
    connection, index = store
    record = EvidenceRecord(
        evidence_id="ev-1",
        task_id="task-1",
        kind=EvidenceKind.CLAIM,
        text="A claim with no anchor at all.",
        anchor_ids=(),
        extracted_span=None,
        extracted_span_sha256=None,
        source_content_hash=None,
        status=VerificationStatus.PLANNED,
        created_by=EvidenceCreator.RULE,
        created_by_id="seed",
        created_at=NOW,
    )
    append_record(connection, record)

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert result.findings[0].kind == "status"


def test_a_model_proposal_is_refused_by_the_gate_and_the_reason_names_the_promotion(
    store: Store,
) -> None:
    """ADR-0016 C3: a model's own proposal is not citable, and the gate says why.

    **A model proposal with no rule and no human attestation is refused by
    the evidence gate, and the refusal names the missing promotion.** That
    is the contract ADR-0016 states, and the nearest witness for it
    covered a *planned* record made by a **rule** -- which says the gate
    refuses a state a report may not cite, and not that it refuses a
    model's proposal for the reason a model's proposal is refused.

    **The reason is the point.** A refusal that says only "not citable"
    sends the reader looking; this one names the two ways a claim becomes
    citable and says the record is neither, so the reader knows the two
    things that are missing rather than the one that is wrong.

    Counter-mutation: let a `model_proposal` record through the gate's
    status rule and this witness reddens.
    """
    connection, index = store
    record = EvidenceRecord(
        evidence_id="ev-model-1",
        task_id="task-1",
        kind=EvidenceKind.CLAIM,
        text="A claim a model proposed and nobody has confirmed.",
        anchor_ids=(),
        extracted_span=None,
        extracted_span_sha256=None,
        source_content_hash=None,
        status=VerificationStatus.PLANNED,
        created_by=EvidenceCreator.MODEL_PROPOSAL,
        created_by_id="model-run-1",
        created_at=NOW,
    )
    append_record(connection, record)

    result = evaluate_task(connection, task_id="task-1", index=index)

    assert not result.passed, (
        "a model proposal with no rule and no attestation is not citable, so "
        "the gate must refuse it"
    )
    assert [f.kind for f in result.findings] == ["status"], (
        f"the refusal must be the state one: {result.findings}"
    )
    reason = result.findings[0].reason
    assert "a rule has verified it or a person has attested to it" in reason, (
        "the refusal must name the promotion that is missing, so the reader "
        f"knows what is absent rather than only that something is wrong: {reason}"
    )
    assert "neither" in reason, f"the refusal must say the record is neither of the two: {reason}"
    assert result.citable == (), "a refused proposal is not citable, and the gate must not list it"


def test_a_fabricated_source_fails_the_gate(store: Store) -> None:
    """A12: a source the ledger has never heard of.

    The record claims a rule verified it, and the log says so -- but the anchor
    it names is not in the ledger, so re-running C1 says otherwise. The gate
    trusts the re-run: the log's "pass" is a claim about the past, and the
    source is what the report is about.
    """
    connection, index = store
    # The record cites an anchor id the ledger does not hold. Nothing has to be
    # inserted to make that true: ``evidence_anchors`` has no foreign key to
    # ``source_anchors`` on purpose -- ADR-0004 A12 is C1's job to catch, not
    # the schema's -- so a fabricated id is storable and checkable.
    record = EvidenceRecord(
        evidence_id="ev-1",
        task_id="task-1",
        kind=EvidenceKind.CLAIM,
        text="A claim citing a source nobody ever ingested.",
        anchor_ids=("invented-anchor",),
        extracted_span="Dijkstra's algorithm is not greedy.",
        extracted_span_sha256=hashlib.sha256(b"x").hexdigest(),
        source_content_hash=SHA,
        status=VerificationStatus.VERIFIED_BY_RULE,
        # The claim's whole suite (C1+C2) passed when the rule ran; what has
        # since become false is the source, and that is what the gate's re-run
        # of C1 must catch. A log missing C2 would be refused by the model
        # before the gate ever saw it.
        verification_log=(
            VerificationRecord(
                check=CheckKind.C1,
                checker_id="c1.source_exists",
                outcome=CheckOutcome.PASS,
                detail="it looked fine when the rule ran it",
                checked_at=NOW,
            ),
            VerificationRecord(
                check=CheckKind.C2,
                checker_id="c2.quotation_match",
                outcome=CheckOutcome.PASS,
                detail="the words were there when the rule ran it",
                normalization_profile=NormalizationProfile.EXACT,
                checked_at=NOW,
            ),
        ),
        created_by=EvidenceCreator.RULE,
        created_by_id="seed",
        created_at=NOW,
    )
    append_record(connection, record)

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert any(finding.kind == "drift" for finding in result.findings)
    assert result.citable == ()


def test_a_source_edited_after_verification_fails_the_gate(store: Store) -> None:
    """A2 and I4: the file moved under the record.

    The record was verified when the source said what it said. Then the source
    changed. Nothing about the record changed -- its log still says the rule
    passed -- and the gate is the only thing that notices, because it asks the
    source again.
    """
    connection, index = store
    append_record(connection, _claim("ev-1"))
    _verify(connection, index, "ev-1")
    assert evaluate_task(connection, task_id="task-1", index=index).passed

    connection.execute(
        sql_text("UPDATE sources SET content_sha256 = :sha WHERE source_id = 'src-1'"),
        {"sha": OTHER_SHA},
    )
    connection.commit()

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert [f.kind for f in result.findings] == ["drift"]
    assert "no longer holds" in result.findings[0].reason


def test_an_attested_record_is_asked_about_its_source_with_no_c1_in_its_log(
    store: Store,
) -> None:
    """The gap the re-run left open: ``attest`` logs C4 and no C1.

    C4's only verdict is ``not_checked``, so re-running it agrees with itself
    and the gate finds no drift however far the source has moved. That is why
    an attested record -- the one citable state a person can reach, and the
    state the measured probe used -- was reported as established over bytes
    nobody had checked. ADR-0004 I4 invalidates the record; the gate now runs
    C1 for every citable record, and the whole-task door refuses.

    The record's log is asserted to hold C4 alone, because the whole point is
    that the re-run has nothing else to ask.
    """
    connection, index = store
    append_record(connection, _claim("ev-attested", created_by="user"))
    attest(
        connection,
        "ev-attested",
        user_id="dr-who",
        note="I read the page and the claim is the page's.",
        checked_at=NOW,
    )
    attested = load_record(connection, "ev-attested")
    assert attested is not None
    assert [entry.check for entry in attested.verification_log] == [CheckKind.C4]
    assert evaluate_task(connection, task_id="task-1", index=index).passed

    connection.execute(
        sql_text("UPDATE sources SET content_sha256 = :sha WHERE source_id = 'src-1'"),
        {"sha": OTHER_SHA},
    )
    connection.commit()

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert [finding.kind for finding in result.findings] == ["drift"]
    assert "records no C1 verdict" in result.findings[0].reason
    assert "invalidates" in result.findings[0].reason


def test_the_subset_door_asks_an_attested_record_about_its_source_too(store: Store) -> None:
    """The report's door and the ledger's door agree about the same record.

    The whole-task door refuses this record; a subset door that skipped the
    source question would let the report through, and the two doors would then
    disagree about one fact. Both ask it, through the one ``_judge``.
    """
    connection, index = store
    append_record(connection, _claim("ev-attested", created_by="user"))
    attest(
        connection,
        "ev-attested",
        user_id="dr-who",
        note="I read the page and the claim is the page's.",
        checked_at=NOW,
    )
    connection.execute(
        sql_text("UPDATE sources SET content_sha256 = :sha WHERE source_id = 'src-1'"),
        {"sha": OTHER_SHA},
    )
    connection.commit()

    result = evaluate_records(
        connection,
        task_id="task-1",
        index=index,
        evidence_ids=("ev-attested",),
    )
    assert not result.passed
    assert [(finding.evidence_id, finding.kind) for finding in result.findings] == [
        ("ev-attested", "drift")
    ]


def test_a_non_citable_record_is_not_asked_about_its_source_twice(store: Store) -> None:
    """An extracted record's status is already the whole objection.

    The source question is asked about records a report can state as
    established. A record in any other state is refused by its status alone --
    and the report prints that status beside the claim rather than asserting
    the verification holds -- so a second finding about the same record would
    be one refusal wearing two names. This pins the scope so a later change
    cannot broaden it by accident.
    """
    connection, index = store
    append_record(connection, _claim("ev-extracted"))
    connection.execute(
        sql_text("UPDATE sources SET content_sha256 = :sha WHERE source_id = 'src-1'"),
        {"sha": OTHER_SHA},
    )
    connection.commit()

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert [finding.kind for finding in result.findings] == ["status"]


def test_conflicting_numbers_fail_the_gate_and_name_both_records(store: Store) -> None:
    """A5: two records about the same cell, and neither wins.

    The cell says 3.50. One record claims 3.5 and one claims 9.0, so C3 passes
    the first and fails the second.

    The conflict is **structured**, because how a report lays two contradicting
    numbers out is LC-P1-11's business. What this test pins is the property
    that makes that safe: the two sides are interchangeable, so the structure
    itself cannot express a winner.
    """
    connection, index = store
    append_record(connection, _numeric("ev-a", 3.5))
    append_record(connection, _numeric("ev-b", 9.0))
    advance(
        connection,
        "ev-a",
        VerificationStatus.VERIFIED_BY_RULE,
        index=index,
        checks=(CheckKind.C1, CheckKind.C3),
        checked_at=NOW,
    )
    advance(
        connection,
        "ev-b",
        VerificationStatus.UNSUPPORTED,
        index=index,
        checks=(CheckKind.C3,),
        checked_at=NOW,
    )

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    conflicts = [f for f in result.findings if f.kind == "conflict"]
    assert {f.evidence_id for f in conflicts} == {"ev-a", "ev-b"}

    by_record = {f.evidence_id: f for f in conflicts}
    first = by_record["ev-a"].detail
    second = by_record["ev-b"].detail
    assert first is not None and second is not None

    # The two sides are interchangeable. A structure with a "subject" and an
    # "object" would carry A5's winner in its type even if every sentence it
    # produced were scrupulously neutral -- and a renderer reaching for
    # ``detail.subject`` would be reaching for whichever side was found first.
    assert first.left == second.right
    assert first.right == second.left
    assert first.locator == second.locator

    # And the sides carry the facts a renderer needs to lay the numbers out.
    assert {first.left.evidence_id, first.right.evidence_id} == {"ev-a", "ev-b"}
    assert {first.left.value, first.right.value} == {3.5, 9.0}
    assert first.left.unit == first.right.unit == "ms"
    assert "row 2" in first.locator


def test_the_two_sides_carry_no_hint_of_which_record_is_the_subject(
    store: Store,
) -> None:
    """The side type has no field that could hold a preference.

    A renderer that wanted to pick a winner would have to reach for something
    the structure does not offer, and would have to say so in words -- where a
    reader can see it. That is the point of making the conflict data rather
    than a sentence.
    """
    from labcairn.evidence.gate import ConflictSide

    assert set(ConflictSide.__dataclass_fields__) == {"evidence_id", "value", "unit"}
    assert not any(
        name in ConflictSide.__dataclass_fields__
        for name in ("subject", "primary", "winner", "preferred", "claim")
    )


# --------------------------------------------------------------------------- #
# how the gate refuses
# --------------------------------------------------------------------------- #


def test_every_objection_is_reported_not_just_the_first(store: Store) -> None:
    """A gate that stops at the first failure hides the rest.

    The rest is usually the part that matters: one unverified record and one
    contradicted one are two different problems, and a reader told about only
    one of them will fix that one and find the other next time.
    """
    connection, index = store
    append_record(connection, _claim("ev-1", status="extracted"))
    append_record(connection, _numeric("ev-b", 9.0))
    advance(
        connection,
        "ev-b",
        VerificationStatus.UNSUPPORTED,
        index=index,
        checks=(CheckKind.C3,),
        checked_at=NOW,
    )

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert len(result.findings) >= 2
    assert {f.evidence_id for f in result.findings} == {"ev-1", "ev-b"}
    assert result.considered == ("ev-1", "ev-b")


def test_a_failed_gate_cites_nothing_at_all(store: Store) -> None:
    """A1's "cites nothing", in the form the gate can enforce.

    A partial list of citable ids would invite a caller to cite the ones that
    survived, which is the degradation the gate exists to prevent. The gate
    says no, and says no for all of them.
    """
    connection, index = store
    append_record(connection, _claim("ev-good"))
    _verify(connection, index, "ev-good")
    # A different quoted sentence, because two records in one task cannot share
    # a span hash -- the schema's own constraint, and a reminder that the
    # ledger's "same key" is not the same as the ledger's "same claim".
    append_record(connection, _claim("ev-bad", status="extracted", span="Another sentence."))

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert not result.passed
    assert result.citable == ()
    assert "ev-good" in result.considered


def test_every_finding_carries_a_reason_a_person_can_read(store: Store) -> None:
    """A finding nobody can read is a finding nobody acts on."""
    connection, index = store
    append_record(connection, _claim("ev-1", status="extracted"))

    result = evaluate_task(connection, task_id="task-1", index=index)
    for finding in result.findings:
        assert finding.reason.strip()
        assert len(finding.reason) > 20
        assert finding.evidence_id


def test_the_gate_only_looks_at_its_own_task(store: Store) -> None:
    """Another task's failure is not this report's failure."""
    connection, index = store
    append_record(connection, _claim("ev-other", status="extracted", task_id="task-2"))
    append_record(connection, _claim("ev-mine"))
    _verify(connection, index, "ev-mine")

    result = evaluate_task(connection, task_id="task-1", index=index)
    assert result.passed
    assert result.considered == ("ev-mine",)


def test_the_c3_checker_id_is_the_one_the_catalog_knows() -> None:
    """The gate's re-run and the ledger's log must name the same rule.

    If they did not, a re-run would look like a disagreement with the log every
    time -- and a gate that always finds drift is a gate nobody reads.
    """
    from labcairn.evidence.catalog import is_registered_rule

    assert is_registered_rule(C3_CHECKER_ID)


# --------------------------------------------------------------------------- #
# the subset door: the same questions, over the records a statement rests on
# --------------------------------------------------------------------------- #


def test_the_subset_door_judges_the_records_it_is_given_and_no_others(store: Store) -> None:
    """A statement is not refused for a record it does not quote.

    The whole-task door sees the extracted record and fails. The subset door
    sees only the verified one, and passes: that is the difference the
    narrower question exists for.
    """
    connection, index = store
    append_record(connection, _claim("ev-sound"))
    _verify(connection, index, "ev-sound")
    append_record(
        connection,
        _claim("ev-other", status="extracted", span="A second quotation, also located."),
    )

    whole = evaluate_task(connection, task_id="task-1", index=index)
    assert not whole.passed

    subset = evaluate_records(connection, task_id="task-1", index=index, evidence_ids=["ev-sound"])
    assert subset.passed
    assert subset.findings == ()
    assert subset.considered == ("ev-sound",)
    assert subset.citable == ("ev-sound",)


def test_the_subset_door_keeps_the_ledger_s_order_not_the_caller_s(store: Store) -> None:
    """Two callers naming the same set get the same sequence.

    ``considered`` is what a caller displays or records; an order that followed
    the caller's list would make two renderings of one ledger differ in a field
    that means "which records".
    """
    connection, index = store
    append_record(connection, _claim("ev-a"))
    # The second record quotes a substring of the page, so C2 passes for it
    # too: the claim's suite is C1+C2, and a span the page does not contain
    # would leave the record at ``extracted`` — which is the rule working, not
    # the ordering property this test is about.
    append_record(connection, _claim("ev-b", span="not greedy"))
    _verify(connection, index, "ev-a")
    _verify(connection, index, "ev-b")

    result = evaluate_records(
        connection, task_id="task-1", index=index, evidence_ids=["ev-b", "ev-a"]
    )
    assert result.considered == ("ev-a", "ev-b")


def test_the_subset_door_refuses_an_id_the_task_does_not_hold(store: Store) -> None:
    """A gate asked about a record the ledger cannot load has nothing to judge.

    Dropping the id would answer "passed" over a set that is not the one the
    caller asked about, which is the green report nobody questions.
    """
    connection, index = store
    append_record(connection, _claim("ev-1"))

    with pytest.raises(ValueError, match="ev-not-in-this-task"):
        evaluate_records(
            connection,
            task_id="task-1",
            index=index,
            evidence_ids=["ev-1", "ev-not-in-this-task"],
        )


def test_the_subset_door_still_names_the_record_a_conflict_is_with(store: Store) -> None:
    """A5 at the narrower door: one side judged, both sides named.

    The report may state only the verified record and disclose the unsupported
    one; the gate was asked about the verified record only. The finding is
    attached to the judged record, and its detail carries the other record, its
    number and the shared address -- because a detail naming one side would be
    a detail that picked the winner.
    """
    connection, index = store
    append_record(connection, _numeric("ev-a", 3.5))
    append_record(connection, _numeric("ev-b", 9.0))
    advance(
        connection,
        "ev-a",
        VerificationStatus.VERIFIED_BY_RULE,
        index=index,
        checks=(CheckKind.C1, CheckKind.C3),
        checked_at=NOW,
    )
    advance(
        connection,
        "ev-b",
        VerificationStatus.UNSUPPORTED,
        index=index,
        checks=(CheckKind.C3,),
        checked_at=NOW,
    )

    result = evaluate_records(connection, task_id="task-1", index=index, evidence_ids=["ev-a"])
    assert not result.passed
    assert result.considered == ("ev-a",)
    conflicts = [finding for finding in result.findings if finding.kind == "conflict"]
    assert len(conflicts) == 1
    assert conflicts[0].evidence_id == "ev-a"
    assert conflicts[0].detail is not None
    assert {conflicts[0].detail.left.evidence_id, conflicts[0].detail.right.evidence_id} == {
        "ev-a",
        "ev-b",
    }
    assert {conflicts[0].detail.left.value, conflicts[0].detail.right.value} == {3.5, 9.0}
