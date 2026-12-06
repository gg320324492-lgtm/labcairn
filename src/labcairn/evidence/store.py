"""The ledger's persistence, and the state machine that governs it.

ADR-0004 Contract 2 is a table of transitions with preconditions, and this
module is where the table becomes refusals. The instruction the breakdown gives
is the shape of the work: *"where a transition is illegal, refuse it — in the
schema where possible, in a validator otherwise, and in both cases with a
message naming the rule."*

Three things are enforced here, and the division between them is deliberate.

**In the schema** are the facts a CHECK can see: that a record past ``planned``
carries an anchor, a span, its hash and a source hash; that a C2 log entry has
a profile and a non-C2 one does not; that a C4 entry is never a pass. Those
constraints were built in revision 0005 and are not repeated here.

**In the model** are the facts a validator can see: that a status past
``planned`` has located evidence, that ``verified_by_rule`` needs a passing
entry from C1-C3, that ``user_attested`` needs a user creator, that a record
cannot be both endpoints. ``EvidenceRecord`` already refuses all of those.

**Here**, at the store boundary, are the two facts neither of the above can
reach. The first is the **rule catalog**: a ``verified_by_rule`` record needs a
passing entry whose ``checker_id`` names a rule this build implements, and the
model's validator accepts any non-empty ``checker_id`` because a *human*
attestation is logged by a human's id. The second is **which transitions exist
at all** — Contract 2's table is a list of pairs, and a pair not on it has to
be refused by something.

Why the store re-checks what the model already checks
------------------------------------------------------
A :class:`~labcairn.evidence.record.EvidenceRecord` is a Pydantic model, and
the model is what most callers will build. But the store is a *boundary*: a row
can be written by a SQL client, a migration, or a future contributor who never
imports the model. Re-checking at the boundary costs a few lines and is the
difference between a rule that holds and a rule that holds for the callers who
remembered it.

What this module does not decide
--------------------------------
**The shape of a conflict.** ADR-0004 says two records "of the same kind on the
same claim/numeric key" conflict, and never says what a key is. The schema
rules out one reading — ``uq_evidence_task_span`` is ``UNIQUE(task_id,
extracted_span_sha256)``, so two records cannot share a span hash within a
task — which leaves the anchor. :func:`detect_conflicts` uses the **primary**
anchor, position 0, because the schema's own comment says position 0 is the
primary address and a report that cites the wrong anchor first is citing
something real in the wrong role. Records that merely mention a common
background page are not in conflict.

**Whether a conflicted or unsupported record can come back.** Contract 2 lists
``any → conflicted`` and ``any → unsupported`` as catch-alls, and lists
``→ extracted`` only for ``planned`` and — by I1 — for the two endpoints. A
transition not on the table is refused here, so ``conflicted → extracted`` and
``unsupported → extracted`` are refused too. A record that has to be re-located
is expressed the way the schema provides for: a new record, with the old one
kept and ``superseded_by`` set.
"""

from __future__ import annotations

import datetime as dt
import json
from typing import Final

from sqlalchemy import text as sql_text
from sqlalchemy.engine import Connection

from labcairn.evidence.catalog import checker_id_for, is_registered_rule
from labcairn.evidence.checks.c2 import quotation_match
from labcairn.evidence.cite_support import LocationResolution, SourceIndex, Verdict
from labcairn.evidence.identifiers import ResolutionState, load_identifier
from labcairn.evidence.record import EvidenceRecord, VerificationRecord
from labcairn.evidence.states import (
    CITABLE_STATUSES,
    KIND_CHECK_SUITES,
    CheckKind,
    CheckOutcome,
    NormalizationProfile,
    VerificationStatus,
)

__all__ = [
    "DanglingSourceError",
    "LedgerError",
    "UnknownRecordError",
    "advance",
    "append_record",
    "append_verification",
    "attest",
    "detect_conflicts",
    "load_record",
    "load_task_records",
    "rebind_anchor",
    "record_for_span",
    "relocate_record",
    "supersede_record",
]

#: ADR-0004 Contract 2's transition table, as data. A pair that is not here has
#: no transition, and :func:`advance` refuses it.
#:
#: I1 is why ``verified_by_rule`` and ``user_attested`` can each go back to
#: ``extracted``: a change of mind goes through the located state rather than
#: across the two endpoints.
ALLOWED_TRANSITIONS: Final[dict[VerificationStatus, frozenset[VerificationStatus]]] = {
    VerificationStatus.PLANNED: frozenset(
        {
            VerificationStatus.EXTRACTED,
            VerificationStatus.CONFLICTED,
            VerificationStatus.UNSUPPORTED,
        }
    ),
    VerificationStatus.EXTRACTED: frozenset(
        {
            VerificationStatus.VERIFIED_BY_RULE,
            VerificationStatus.USER_ATTESTED,
            VerificationStatus.CONFLICTED,
            VerificationStatus.UNSUPPORTED,
        }
    ),
    VerificationStatus.VERIFIED_BY_RULE: frozenset(
        {
            VerificationStatus.EXTRACTED,
            VerificationStatus.CONFLICTED,
            VerificationStatus.UNSUPPORTED,
        }
    ),
    VerificationStatus.USER_ATTESTED: frozenset(
        {
            VerificationStatus.EXTRACTED,
            VerificationStatus.CONFLICTED,
            VerificationStatus.UNSUPPORTED,
        }
    ),
    VerificationStatus.CONFLICTED: frozenset({VerificationStatus.UNSUPPORTED}),
    VerificationStatus.UNSUPPORTED: frozenset(),
}

#: The checks whose ``pass`` may move a record to ``verified_by_rule``.
UPGRADING_CHECKS: Final[frozenset[CheckKind]] = frozenset(
    {CheckKind.C1, CheckKind.C2, CheckKind.C3}
)


class LedgerError(RuntimeError):
    """A refusal by the ledger, with the rule named in the message."""


class UnknownRecordError(LedgerError):
    """No record with that id."""


class DanglingSourceError(LedgerError):
    """A record may not be certified citable while its source is gone or moved.

    ADR-0004 I4: a record whose ``source_content_hash`` no longer matches the
    source is invalidated, not refreshed. A source row the ledger no longer holds
    is the strongest case of that -- the hash cannot be observed at all -- and a
    record resting on such an anchor may not reach a citable status. The message
    names the source so a reader is not left hunting for the row.
    """


def append_record(connection: Connection, record: EvidenceRecord) -> None:
    """Persist a record, its anchors, and its verification log.

    The record is written whole, or not at all. A ledger that holds half a
    record -- a row with its anchors but no log -- is worse than one that
    holds nothing, because the half is a record whose status claims more than
    its log supports, which is exactly what I3 forbids and exactly what a
    reader cannot see from the row alone.
    """
    _require_catalog_backed(record)
    _require_supported_identifiers(connection, record, record.status)
    connection.execute(
        sql_text(
            "INSERT INTO evidence_records (evidence_id, schema_version, task_id, kind, text,"
            " value, unit, tolerance, anchor_key, extracted_span, extracted_span_sha256,"
            " source_content_hash, status, created_by, created_by_id, created_at, superseded_by)"
            " VALUES (:eid,:ver,:tid,:kind,:text,:value,:unit,:tol,:akey,:span,:ssha,:shash,"
            ":status,:by,:byid,:now,:sup)"
        ),
        {
            "eid": record.evidence_id,
            "ver": record.schema_version,
            "tid": record.task_id,
            "kind": record.kind.value,
            "text": record.text,
            "value": record.value,
            "unit": record.unit,
            "tol": record.tolerance,
            "akey": render_anchor_key(record.anchor_ids),
            "span": record.extracted_span,
            "ssha": record.extracted_span_sha256,
            "shash": record.source_content_hash,
            "status": record.status.value,
            "by": record.created_by.value,
            "byid": record.created_by_id,
            "now": record.created_at,
            "sup": record.superseded_by,
        },
    )
    for position, anchor_id in enumerate(record.anchor_ids):
        connection.execute(
            sql_text(
                "INSERT INTO evidence_anchors (evidence_id, position, anchor_id)"
                " VALUES (:eid,:pos,:aid)"
            ),
            {"eid": record.evidence_id, "pos": position, "aid": anchor_id},
        )
    for position, identifier_id in enumerate(record.identifier_ids):
        connection.execute(
            sql_text(
                "INSERT INTO evidence_identifiers (evidence_id, position, identifier_id)"
                " VALUES (:eid,:pos,:iid)"
            ),
            {"eid": record.evidence_id, "pos": position, "iid": identifier_id},
        )
    for entry in record.verification_log:
        _insert_verification(connection, record.evidence_id, entry)


def render_anchor_key(anchor_ids: tuple[str, ...]) -> str:
    """The canonical rendering of a record's anchors.

    The column exists because a CHECK cannot read a join table, and revision
    0005 fixes the empty rendering as ``"[]"``. This is the one place the
    rendering is produced, so the column and the join table cannot disagree.
    """
    return json.dumps(list(anchor_ids))


def _require_supported_identifiers(
    connection: Connection, record: EvidenceRecord, target: VerificationStatus
) -> None:
    """The identifier half of the evidence model's contract, at write time.

    Two rules, and they are not the same rule:

    * **An identifier must exist and belong to the task.** A record citing an
      identifier the ledger has never heard of is the identifier-shaped version
      of the fabricated source C1 catches, and a record citing another task's
      identifier is a claim resting on material its task does not hold. Both
      are refused wherever the record is written or moved.
    * **A citeable record may not rest on an identifier nothing resolved.**
      LC-P1-09's rule, built here: a record whose status says a rule passed or
      a person attested is exactly the record a report will quote, and its
      support naming a DOI nobody has resolved is claim inflation wearing a
      locator. The refusal names the identifier and its state, because a
      refusal that says only "an identifier is unresolved" sends the reader
      hunting through every row for the one that is.

    A record in any other state may cite any state of identifier: a
    ``planned`` proposal carrying a model's DOI is data, and refusing it would
    refuse the provenance the work order exists to record.
    """
    if not record.identifier_ids:
        return
    identifiers = []
    for identifier_id in record.identifier_ids:
        identifier = load_identifier(connection, identifier_id)
        if identifier is None:
            raise LedgerError(
                f"the record cites identifier {identifier_id!r}, which the ledger"
                f" holds no row for. An identifier nobody recorded is neither"
                f" resolved nor unresolved; it does not exist"
            )
        if identifier.task_id != record.task_id:
            raise LedgerError(
                f"the record cites identifier {identifier_id!r}, which belongs to"
                f" task {identifier.task_id!r}, not to the record's task"
                f" {record.task_id!r}. A claim rests on what its task holds"
            )
        identifiers.append(identifier)
    if target in CITABLE_STATUSES:
        unresolved = [
            f"{identifier.identifier_id!r} ({identifier.resolution_state.value})"
            for identifier in identifiers
            if identifier.resolution_state is not ResolutionState.RESOLVED
        ]
        if unresolved:
            raise LedgerError(
                f"a record with status {target.value!r} may not rest on an"
                f" identifier nothing resolved, and this one cites:"
                f" {', '.join(unresolved)}. LC-P1-09's rule, built: a citation"
                f" check is a resolution or a located anchor, never a bare"
                f" identifier -- confirm each one, or cite records that do not"
                f" lean on it"
            )


def load_record(connection: Connection, evidence_id: str) -> EvidenceRecord | None:
    """Read a record back, or ``None`` if there is no such id.

    The round trip is exact: what :func:`append_record` wrote is what
    :class:`~labcairn.evidence.record.EvidenceRecord` says. A store that could
    not read its own writes back would make every check above it untestable.
    """
    row = connection.execute(
        sql_text(
            "SELECT evidence_id, schema_version, task_id, kind, text, value, unit, tolerance,"
            " extracted_span, extracted_span_sha256, source_content_hash, status, created_by,"
            " created_by_id, created_at, superseded_by"
            "  FROM evidence_records WHERE evidence_id = :eid"
        ),
        {"eid": evidence_id},
    ).fetchone()
    if row is None:
        return None

    anchor_ids: list[str] = list(
        connection.execute(
            sql_text(
                "SELECT anchor_id FROM evidence_anchors WHERE evidence_id = :eid ORDER BY position"
            ),
            {"eid": evidence_id},
        ).scalars()
    )
    anchors = tuple(str(anchor_id) for anchor_id in anchor_ids)
    identifier_ids: list[str] = list(
        connection.execute(
            sql_text(
                "SELECT identifier_id FROM evidence_identifiers"
                " WHERE evidence_id = :eid ORDER BY position"
            ),
            {"eid": evidence_id},
        ).scalars()
    )
    identifiers = tuple(str(identifier_id) for identifier_id in identifier_ids)
    log = tuple(_read_verification(connection, evidence_id))

    return EvidenceRecord.model_validate(
        {
            "evidence_id": row[0],
            "schema_version": row[1],
            "task_id": row[2],
            "kind": row[3],
            "text": row[4],
            "value": row[5],
            "unit": row[6],
            "tolerance": row[7],
            "anchor_ids": anchors,
            "identifier_ids": identifiers,
            "extracted_span": row[8],
            "extracted_span_sha256": row[9],
            "source_content_hash": row[10],
            "status": row[11],
            "verification_log": list(log),
            "created_by": row[12],
            "created_by_id": row[13],
            "created_at": row[14],
            "superseded_by": row[15],
        }
    )


def supersede_record(
    connection: Connection, evidence_id: str, replacement: EvidenceRecord
) -> EvidenceRecord:
    """Replace a record with a newer one, and say so on the old one.

    ADR-0004 I1 says the two endpoints of the state machine are exclusive and
    that "a change of mind goes back through ``extracted``". For a record a
    *rule* wrote that is not enough: the only route to ``user_attested`` needs
    ``created_by == "user"`` (Contract 2, and the record model agrees), so a
    rule-written record whose quotation came out ambiguous has nowhere to go --
    it cannot be verified, because no check passed, and it cannot be attested,
    because it is not a person's record. Superseding is the exit the schema
    provides: a person writes their own record, and the rule's is kept and
    marked.

    The old row is **kept**, not deleted. Its log and its history are the
    evidence of what was claimed and when, and a record that was wrong is worth
    more in the ledger than outside it.

    The replacement must be in the same task. A record cannot be superseded by
    one about a different piece of work, because then "superseded" would mean
    nothing a reader could check.
    """
    original = load_record(connection, evidence_id)
    if original is None:
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    if original.superseded_by is not None:
        raise LedgerError(
            f"the record {evidence_id!r} is already superseded by "
            f"{original.superseded_by!r}. A record is superseded once; replacing "
            f"the replacement would rewrite the history rather than extend it"
        )
    if replacement.task_id != original.task_id:
        raise LedgerError(
            f"the replacement record is in task {replacement.task_id!r} and the "
            f"record it replaces is in task {original.task_id!r}. A record cannot "
            f"be superseded by one about a different piece of work"
        )
    if replacement.evidence_id == evidence_id:
        raise LedgerError(
            "a record cannot supersede itself. The replacement is a different "
            "record, and the old one is kept and marked"
        )

    append_record(connection, replacement)
    connection.execute(
        sql_text("UPDATE evidence_records SET superseded_by = :new WHERE evidence_id = :old"),
        {"new": replacement.evidence_id, "old": evidence_id},
    )
    updated = load_record(connection, evidence_id)
    if updated is None:  # pragma: no cover - the row was read a moment ago
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    return updated


def record_for_span(connection: Connection, task_id: str, extracted_span_sha256: str) -> str | None:
    """The id of the task's record whose extracted span hashes to *value*.

    ``uq_evidence_task_span`` is ``UNIQUE(task_id, extracted_span_sha256)``, so
    at most one record can answer. A writer asks this **before** it inserts,
    so a repeated claim is refused with a reason and the existing record's id
    rather than with a constraint error from the middle of a transaction —
    and the unique index is still what makes the answer true under two
    concurrent writers.
    """
    return connection.execute(
        sql_text(
            "SELECT evidence_id FROM evidence_records"
            " WHERE task_id = :tid AND extracted_span_sha256 = :sha"
        ),
        {"tid": task_id, "sha": extracted_span_sha256},
    ).scalar()


def load_task_records(connection: Connection, task_id: str) -> tuple[EvidenceRecord, ...]:
    """Every record belonging to a task, in a stable order.

    Ordered by creation time and then by id, so a caller that renders a list of
    them sees the same order every time. The order is *not* a ranking: ADR-0004
    A5 says a conflict is not resolved by taking the newer row, and an ordering
    that looks like a preference is a trap for whoever reads it next.
    """
    ids: list[str] = list(
        connection.execute(
            sql_text(
                "SELECT evidence_id FROM evidence_records WHERE task_id = :tid"
                " ORDER BY created_at, evidence_id"
            ),
            {"tid": task_id},
        ).scalars()
    )
    records: list[EvidenceRecord] = []
    for evidence_id in ids:
        record = load_record(connection, str(evidence_id))
        if record is not None:
            records.append(record)
    return tuple(records)


def append_verification(
    connection: Connection, evidence_id: str, entry: VerificationRecord
) -> VerificationRecord:
    """Append one log entry, with the sequence number the ledger assigns.

    The sequence is dense from 1 and the ledger allocates it, not the caller: a
    caller-chosen ``seq`` would let two writers claim the same position, and
    ``uq_verification_records_seq`` would refuse the second as a constraint
    error rather than as a duplicate append.
    """
    return _insert_verification(connection, evidence_id, entry, allocate_seq=True)


def advance(
    connection: Connection,
    evidence_id: str,
    to_status: VerificationStatus,
    *,
    index: SourceIndex,
    checks: tuple[CheckKind, ...] = (),
    checked_at: dt.datetime,
) -> EvidenceRecord:
    """Move a record to *to_status*, enforcing ADR-0004 Contract 2.

    The named *checks* are run and their verdicts appended to the log before the
    preconditions are judged. That order matters: a transition to
    ``verified_by_rule`` needs a ``pass`` entry, and the entry is produced by
    running the check, not by asserting one.

    Nothing is written unless the whole move is legal. The checks' verdicts are
    appended first because they are evidence and stay true whether or not the
    transition itself turns out to be refused; the *status* is written last.
    """
    record = load_record(connection, evidence_id)
    if record is None:
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    _require_transition(record.status, to_status)

    for check in checks:
        verdict, profile = _run_check(check, record, index)
        append_verification(
            connection,
            evidence_id,
            VerificationRecord(
                check=verdict.check,
                checker_id=verdict.checker_id,
                outcome=verdict.outcome,
                detail=verdict.detail,
                checked_at=checked_at,
                normalization_profile=profile,
            ),
        )

    updated = load_record(connection, evidence_id)
    if updated is None:  # pragma: no cover - the row was read a moment ago
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    _require_precondition(connection, updated, to_status, index=index)
    # The move is the moment a record's status starts claiming more, so it is
    # the moment the identifier rule bites: a record may carry unresolved
    # identifiers while it is planned or extracted, but it may not carry them
    # into a state a report cites from.
    _require_supported_identifiers(connection, updated, to_status)

    connection.execute(
        sql_text("UPDATE evidence_records SET status = :status WHERE evidence_id = :eid"),
        {"status": to_status.value, "eid": evidence_id},
    )
    final = load_record(connection, evidence_id)
    if final is None:  # pragma: no cover
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    return final


def _require_source_still_supports(connection: Connection, record: EvidenceRecord) -> None:
    """C1 again, at the door to a citable status (ADR-0004 I4).

    ``advance`` runs C1 before ``verified_by_rule``; the attestation path does
    not, so a record whose anchor names a source the ledger has since dropped --
    or whose bytes have moved under it -- could be advanced into
    ``user_attested``, a state a report may cite, with nothing asking of the
    source a second time. This is the same check, run at the same door: the
    source behind every anchor must still be present and unchanged. The verdict
    is C1's own -- not a second implementation of it -- and the refusal names the
    source, so a reader is not left hunting for the row.
    """
    from labcairn.evidence.index import LabCairnIndex

    index = LabCairnIndex(connection)
    verdict, _profile = _run_check(CheckKind.C1, record, index)
    if verdict.outcome is CheckOutcome.PASS:
        return
    source_ids = sorted(
        {
            anchor.source_id
            for anchor_id in record.anchor_ids
            if (anchor := index.load_anchor(anchor_id)) is not None
        }
    )
    named = ", ".join(repr(source_id) for source_id in source_ids)
    where = f": could not confirm source {named}" if named else ""
    raise DanglingSourceError(
        f"Contract 2: {record.status.value} -> user_attested requires the source "
        f"behind every anchor to be present and unchanged (C1), and it is not"
        f"{where}. {verdict.detail}"
    )


def attest(
    connection: Connection,
    evidence_id: str,
    *,
    user_id: str,
    note: str,
    checked_at: dt.datetime,
) -> EvidenceRecord:
    """Move a record to ``user_attested`` on a person's word.

    The attestation is logged as a **C4** entry. C4 is the check whose only
    verdict is ``not_checked`` -- ADR-0004 I2 makes it the permanent terminal
    for interpretation -- so a C4 entry is exactly the statement "no machine
    checked this, and a person is standing behind it". The ``checker_id`` is
    the person's id, which is what keeps an attestation distinguishable from a
    rule's pass: only the latter names an id in the rule catalog.
    """
    record = load_record(connection, evidence_id)
    if record is None:
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    _require_transition(record.status, VerificationStatus.USER_ATTESTED)
    if not user_id.strip():
        raise LedgerError(
            "Contract 2: extracted -> user_attested requires a non-empty user "
            "identity. An attestation nobody signs is not an attestation."
        )
    if record.created_by.value != "user":
        raise LedgerError(
            f"Contract 2: extracted -> user_attested requires created_by='user', "
            f"and this record's creator is {record.created_by.value!r}. The record "
            f"model requires the same, and a record a rule wrote cannot become a "
            f"person's attestation without being rewritten -- which would erase "
            f"who actually wrote it."
        )

    append_verification(
        connection,
        evidence_id,
        VerificationRecord(
            check=CheckKind.C4,
            checker_id=user_id,
            outcome=CheckOutcome.NOT_CHECKED,
            detail=f"attested by {user_id!r}: {note}",
            checked_at=checked_at,
        ),
    )
    updated = load_record(connection, evidence_id)
    if updated is None:  # pragma: no cover
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    # An attestation is a person standing behind a record; it is not the
    # person resolving an identifier on the record's behalf. The same rule the
    # rule-driven move enforces applies here: what a report may cite may not
    # rest on an identifier nothing resolved.
    _require_supported_identifiers(connection, updated, VerificationStatus.USER_ATTESTED)
    # ...and what a report may cite may not rest on a source the ledger no
    # longer holds, or whose bytes have moved under it. The attestation is the
    # door to a citable status, so C1 -- the check ``advance`` runs -- is run
    # again here before the move (ADR-0004 I4).
    _require_source_still_supports(connection, updated)
    connection.execute(
        sql_text("UPDATE evidence_records SET status = :status WHERE evidence_id = :eid"),
        {"status": VerificationStatus.USER_ATTESTED.value, "eid": evidence_id},
    )
    final = load_record(connection, evidence_id)
    if final is None:  # pragma: no cover
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    return final


def rebind_anchor(
    connection: Connection,
    anchor_id: str,
    *,
    bound_source_sha256: str,
    excerpt_sha256: str | None,
    bound_at: dt.datetime,
) -> None:
    """Bind the anchor *anchor_id* to new bytes, keeping its id and its address.

    A record whose material moved is not re-anchored by writing a second anchor
    row: the record cites *this* anchor id, and a row it does not cite would
    leave every reader looking at the drifted one. The binding is the part of
    the anchor that says *which bytes* the address was made against, so the
    binding is what moves. The id is the address's identity in the ledger and
    the locator is the address itself -- neither is changed by a re-ingest, and
    neither is changed here.

    **The log is not touched here.** A re-binding is not a verification: the
    checks that judge the new bytes are run afterwards, by the doors that write
    the citable statuses, and their verdicts -- whatever they are -- are the
    audit rows that matter. :func:`relocate_record` is what says, in the
    record's own log, that the old binding was abandoned.
    """
    updated = connection.execute(
        sql_text(
            "UPDATE source_anchors SET bound_source_sha256 = :sha, excerpt_sha256 = :excerpt,"
            " created_at = :at WHERE anchor_id = :aid"
        ),
        {
            "sha": bound_source_sha256,
            "excerpt": excerpt_sha256,
            "at": bound_at,
            "aid": anchor_id,
        },
    )
    if updated.rowcount == 0:
        raise UnknownRecordError(f"no anchor with id {anchor_id!r}")


def relocate_record(
    connection: Connection,
    evidence_id: str,
    *,
    bound_source_sha256: str,
    excerpt_sha256: str | None,
    relocated_at: dt.datetime,
) -> EvidenceRecord:
    """Move a record back to ``extracted``, bound to the bytes as they stand.

    ADR-0004 I1 says a change of mind goes back through ``extracted``, and
    Contract 2's table lists ``verified_by_rule -> extracted`` and
    ``user_attested -> extracted`` for exactly that. **Those two transitions
    are the ones the report's own remedy names and no surface could perform**
    (``docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md`` §6), and
    this function is the store's writer for them.

    **Why the record has to be re-bound, and not merely moved.** A record
    names three hashes: the source's current one, the anchor's
    ``bound_source_sha256``, and the record's own ``source_content_hash``. C1
    compares all three, and ``locate_anchor`` reads the text at an address
    **under the hash the anchor was bound to**. So a record whose material was
    re-ingested still cites the old bytes: moving its status alone would
    leave a record that is ``extracted`` and still resolves nowhere, and the
    verify door would refuse it with C1's own answer. The binding is what
    moves here, and the status follows it.

    **This is not a silent refresh.** I4 invalidates a record whose source
    hash stops matching; it does not say the record may be pointed at new
    bytes without saying so. So the move is explicit, it happens only on a
    record the caller names, and **the old verdicts stay in the log** -- they
    are the history of what was true of the old bytes, and the gate compares
    the new run against them. A gate that could not see them would have
    nothing to say about whether the claim still holds.

    **The old verdicts stop counting, and the log says so.** The preconditions
    read the **latest** verdict of each check, not any of them, so a pass
    earned against the old bytes cannot carry a record into a citable status
    again. For that to be true the log has to say which verdict is the latest,
    and it does: the move appends an entry for each check whose earlier
    verdict it abandons.

    **That entry says ``not_checked``, and the reason is that it is the
    truth.** The check did not run against the new bytes, so it has no
    conclusion about them; ``not_checked`` is the vocabulary's own word for
    exactly that, and a failure would be a lie -- it would say the check ran
    and rejected the material, which nobody knows. The lie would also be
    expensive twice over: a ``fail`` on C3 would make the record *conflict*
    with a sibling whose C3 passed (the store's conflict rule reads the
    latest C3 verdict, and two records cannot both be right about a cell that
    one of them never looked at), and a ``fail`` in any upgrading check would
    open the door to ``extracted -> unsupported``, which is the state that
    says the material does not support the claim. After a relocation the
    material has not been judged at all, and the log says so.

    **The record's own span is not re-read.** The text the record quotes is
    the text it claims; a re-binding says the address is worth looking at
    again, and what is actually there is the reader's question to answer
    (C2's). This function moves the binding and the status, and nothing else.

    :raises UnknownRecordError: no record with that id.
    :raises LedgerError: the transition is not on Contract 2's table, or the
        record names no anchor to re-bind.
    """
    record = load_record(connection, evidence_id)
    if record is None:
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    _require_transition(record.status, VerificationStatus.EXTRACTED)
    if not record.anchor_ids:
        raise LedgerError(
            f"the record {evidence_id!r} names no anchor, so there is nothing to "
            "re-bind. A record that cites nothing is not extracted, and ADR-0004 "
            "Contract 2 requires at least one anchor resolving under C1."
        )
    if record.superseded_by is not None:
        raise LedgerError(
            f"the record {evidence_id!r} was superseded by {record.superseded_by!r}. "
            "A superseded record is kept as history and is not re-bound: the "
            "record that replaced it is the one that carries the claim forward."
        )
    for anchor_id in record.anchor_ids:
        rebind_anchor(
            connection,
            anchor_id,
            bound_source_sha256=bound_source_sha256,
            excerpt_sha256=excerpt_sha256,
            bound_at=relocated_at,
        )
    append_verification(
        connection,
        evidence_id,
        VerificationRecord(
            check=CheckKind.C1,
            checker_id=checker_id_for(CheckKind.C1),
            outcome=CheckOutcome.NOT_CHECKED,
            detail=(
                f"the record was re-bound to the source's current bytes "
                f"({bound_source_sha256}) and returned to 'extracted'. The verdict "
                "it held before this move was earned against the bytes the source "
                "no longer holds, and C1 has not run against the new bytes yet"
            ),
            checked_at=relocated_at,
        ),
    )
    # Every other upgrading check the record has a verdict for is abandoned
    # the same way. A C2 pass earned against the old bytes says nothing about
    # the new ones, and a precondition that read the whole log would let it
    # carry the record back into a citable status -- a record marked
    # ``verified_by_rule`` on the strength of a verdict nobody made about the
    # bytes it cites. **C4 is not among them**: it is a person's attestation,
    # its only outcome is ``not_checked``, and what it asserted was the
    # person's word rather than a rule's verdict. The status is what carries
    # that, and the status has just moved away from ``user_attested``.
    for check in sorted(
        (
            entry.check
            for entry in record.verification_log
            if entry.check in UPGRADING_CHECKS and entry.check is not CheckKind.C1
        ),
        key=lambda member: member.value,
    ):
        append_verification(
            connection,
            evidence_id,
            VerificationRecord(
                check=check,
                checker_id=checker_id_for(check),
                outcome=CheckOutcome.NOT_CHECKED,
                detail=(
                    f"the record was re-bound to the source's current bytes "
                    f"({bound_source_sha256}) and returned to 'extracted'. This "
                    f"check's earlier verdict was earned against the bytes the "
                    "source no longer holds, and this check has not run against "
                    "the new bytes yet"
                ),
                checked_at=relocated_at,
                # A C2 entry has to declare how lenient its comparison was.
                # This one is not a comparison at all -- it is the record of a
                # verdict being abandoned -- so it declares the strictest
                # profile there is, and the detail says what the entry is.
                normalization_profile=(
                    NormalizationProfile.EXACT if check is CheckKind.C2 else None
                ),
            ),
        )
    connection.execute(
        sql_text(
            "UPDATE evidence_records SET status = :status, source_content_hash = :sha"
            " WHERE evidence_id = :eid"
        ),
        {
            "status": VerificationStatus.EXTRACTED.value,
            "sha": bound_source_sha256,
            "eid": evidence_id,
        },
    )
    final = load_record(connection, evidence_id)
    if final is None:  # pragma: no cover
        raise UnknownRecordError(f"no record with id {evidence_id!r}")
    return final


def detect_conflicts(connection: Connection, record: EvidenceRecord) -> tuple[str, ...]:
    """The other records that conflict with *record*, by ADR-0004 A5's rule.

    Same task, same kind, same **primary** anchor, and C3 verdicts that
    disagree. The primary anchor is position 0: the schema's own comment says it
    is the primary address, so two records that merely mention a common
    background page are not making claims about the same thing.

    "Disagree" means one verdict of ``pass`` and another of ``fail``. Two records
    about the same cell cannot both pass C3, and one of them failing is exactly
    the disagreement A5 exists to surface rather than resolve. An
    ``indeterminate`` against a ``fail`` is *not* a disagreement about the cell:
    it says one record had some other anchor it could not read, which is a
    different fact.
    """
    if not record.anchor_ids or record.kind.value != "numeric":
        return ()
    primary = record.anchor_ids[0]
    rows = connection.execute(
        sql_text(
            "SELECT r.evidence_id, r.kind FROM evidence_records AS r"
            "  JOIN evidence_anchors AS a ON a.evidence_id = r.evidence_id"
            " WHERE r.task_id = :tid AND r.kind = :kind AND a.anchor_id = :aid"
            "   AND a.position = 0 AND r.evidence_id <> :eid"
        ),
        {
            "tid": record.task_id,
            "kind": record.kind.value,
            "aid": primary,
            "eid": record.evidence_id,
        },
    ).fetchall()
    if not rows:
        return ()

    mine = _latest_c3_outcome(connection, record.evidence_id)
    if mine is None:
        return ()
    conflicting: list[str] = []
    for other_id, _kind in rows:
        theirs = _latest_c3_outcome(connection, str(other_id))
        if theirs is None or theirs == mine:
            continue
        # A disagreement means one record's number fits the cell and the other's
        # does not. ``indeterminate`` against ``fail`` is not that: it says one
        # record had some *other* anchor it could not read, which is a
        # different fact and not a conflict over the cell.
        if {mine, theirs} != {CheckOutcome.PASS, CheckOutcome.FAIL}:
            continue
        conflicting.append(str(other_id))
    return tuple(conflicting)


# --------------------------------------------------------------------------- #
# the rules
# --------------------------------------------------------------------------- #


def _latest_upgrading_verdicts(record: EvidenceRecord) -> tuple[VerificationRecord, ...]:
    """The **most recent** verdict of each upgrading check, and only those.

    A record's log is append-only, so it holds every verdict the record ever
    earned -- including the ones earned against bytes the source no longer
    holds. Which of them counts is the question, and the answer is the
    **latest**: a check that passed yesterday and failed today has not passed,
    and a precondition that read the whole log would read a pass that has been
    contradicted since.

    This matters because of :func:`relocate_record`. It re-binds a record to
    new bytes and leaves the old verdicts in place -- they are the history of
    what was true of the old bytes -- and it writes its own entry for each
    check whose verdict it abandons. That entry is the most recent one for
    that check, so the pass earned against the old bytes stops counting.
    Reading "any pass" would let the verify door mark a record verified on a
    check that has since failed, which is the defect the relocation was built
    to end.

    **The gate reads the same way** (see
    :func:`labcairn.evidence.gate._logged_outcomes`), so the two cannot
    disagree about which entry is the record's current verdict: a record that
    was relocated and then re-verified is judged on its new verdict, and the
    abandoned one does not make the two disagree.

    One entry per check: the most recent verdict of C1, of C2 and of C3, each
    kept only when it is a pass. A check with no entry at all is not a pass.
    """
    latest: dict[CheckKind, VerificationRecord] = {}
    for entry in record.verification_log:
        if entry.check not in UPGRADING_CHECKS:
            continue
        latest[entry.check] = entry
    return tuple(entry for entry in latest.values() if entry.outcome is CheckOutcome.PASS)


def _require_transition(current: VerificationStatus, target: VerificationStatus) -> None:
    allowed = ALLOWED_TRANSITIONS[current]
    if target not in allowed:
        raise LedgerError(
            f"ADR-0004 Contract 2 does not allow {current.value!r} -> "
            f"{target.value!r}. Allowed from {current.value!r}: "
            f"{sorted(s.value for s in allowed) or 'nothing'}."
        )


def _require_precondition(
    connection: Connection,
    record: EvidenceRecord,
    target: VerificationStatus,
    *,
    index: SourceIndex,
) -> None:
    """Judge the target's preconditions against the record and its log."""
    if target is VerificationStatus.EXTRACTED:
        located = _resolving_anchors(record, index)
        if located == 0:
            raise LedgerError(
                "Contract 2: planned -> extracted requires at least one anchor_id "
                "resolving under C1, and none of this record's anchors resolves. "
                "A record that is located nowhere is not extracted."
            )
        return

    if target is VerificationStatus.VERIFIED_BY_RULE:
        suite = KIND_CHECK_SUITES[record.kind]
        passing = _latest_upgrading_verdicts(record)
        passed = {entry.check for entry in passing}
        missing = suite - passed
        if missing:
            # **The kind's whole suite, not any one check.** A ``claim`` that
            # passed C1 has been located, not quoted; a ``numeric`` record
            # that passed C3 has its number reconciled, not its anchors
            # re-hashed. The owner chose on 2026-12-06 that ``verified_by_rule``
            # means the record's own kind of check has passed, so the refusal
            # names what is missing rather than accepting the half that ran.
            raise LedgerError(
                f"Contract 2: extracted -> verified_by_rule requires a latest "
                f"'pass' for every check the record's kind is held to "
                f"({record.kind.value}: "
                f"{', '.join(sorted(check.value for check in suite))}). This "
                f"record's log has no passing entry for "
                f"{', '.join(sorted(check.value for check in missing))}."
            )
        for entry in passing:
            if not is_registered_rule(entry.checker_id):
                raise LedgerError(
                    f"Contract 2: extracted -> verified_by_rule requires the "
                    f"passing entry to come from a checker_id in the registered rule "
                    f"catalog, and {entry.checker_id!r} is not one. A rule id this "
                    f"build does not implement cannot have verified anything."
                )
        return

    if target is VerificationStatus.UNSUPPORTED:
        if not record.anchor_ids:
            return
        failing = [
            entry
            for entry in record.verification_log
            if entry.check in UPGRADING_CHECKS and entry.outcome is CheckOutcome.FAIL
        ]
        if not failing:
            raise LedgerError(
                "Contract 2: extracted -> unsupported requires a C1, C2 or C3 "
                "failure, or a record with no anchor at all. This record cites "
                "anchors and its log has no failing entry."
            )
        return

    if target is VerificationStatus.CONFLICTED:
        if not detect_conflicts(connection, record):
            raise LedgerError(
                "Contract 2: -> conflicted requires at least two records of the "
                "same kind on the same claim/numeric key whose C3 verdicts "
                "disagree. This record has no such sibling."
            )
        return

    if target is VerificationStatus.USER_ATTESTED:  # pragma: no cover
        raise LedgerError(
            "user_attested is reached through attest(), which logs the "
            "attestation as part of the move."
        )


def _resolving_anchors(record: EvidenceRecord, index: SourceIndex) -> int:
    """How many of the record's anchors resolve to addressable material.

    Counted per anchor rather than asked of C1, because Contract 2 asks for
    *at least one* resolving anchor and C1's verdict is about all of them. A
    record citing three anchors where one has drifted is still partly located,
    and refusing to extract it would lose that.
    """
    resolved = 0
    for anchor_id in record.anchor_ids:
        anchor = index.load_anchor(anchor_id)
        if anchor is None:
            continue
        located = index.locate(anchor)
        if located is None:
            continue
        if located.resolution is LocationResolution.RESOLVED:
            resolved += 1
    return resolved


def _require_catalog_backed(record: EvidenceRecord) -> None:
    """A ``verified_by_rule`` record must be backed by a registered rule.

    The model's validator requires a passing C1-C3 entry but accepts any
    ``checker_id``, because a human attestation is logged by a human's id. The
    catalog check is the extra half, and it belongs at the store boundary: the
    model cannot know which ids this build implements.
    """
    if record.status is not VerificationStatus.VERIFIED_BY_RULE:
        return
    for entry in record.verification_log:
        if (
            entry.check in UPGRADING_CHECKS
            and entry.outcome is CheckOutcome.PASS
            and not is_registered_rule(entry.checker_id)
        ):
            raise LedgerError(
                f"Contract 2: a verified_by_rule record needs a passing entry "
                f"from a checker_id in the registered rule catalog, and "
                f"{entry.checker_id!r} is not one."
            )


def _run_check(
    check: CheckKind, record: EvidenceRecord, index: SourceIndex
) -> tuple[Verdict, NormalizationProfile | None]:
    """Run one check and return its verdict with the profile it used, if any."""
    if check is CheckKind.C1:
        from labcairn.evidence.checks.c1 import check_source_exists

        return check_source_exists(record, index=index), None
    if check is CheckKind.C2:
        match = quotation_match(record, index=index)
        return match.to_verdict(), match.profile
    if check is CheckKind.C3:
        from labcairn.evidence.checks.c3 import check_numeric_consistency

        return check_numeric_consistency(record, index=index), None
    raise LedgerError(f"{check.value} is not a check this store can run.")


# --------------------------------------------------------------------------- #
# the log
# --------------------------------------------------------------------------- #


def _insert_verification(
    connection: Connection,
    evidence_id: str,
    entry: VerificationRecord,
    *,
    allocate_seq: bool = False,
) -> VerificationRecord:
    if allocate_seq:
        next_seq = int(
            connection.execute(
                sql_text(
                    "SELECT COALESCE(MAX(seq), 0) + 1 FROM verification_records"
                    " WHERE evidence_id = :eid"
                ),
                {"eid": evidence_id},
            ).scalar_one()
        )
    else:
        next_seq = _next_seq(connection, evidence_id)
    connection.execute(
        sql_text(
            "INSERT INTO verification_records (evidence_id, seq, schema_version, check_kind,"
            " checker_id, outcome, detail, checked_at, normalization_profile)"
            " VALUES (:eid,:seq,:ver,:kind,:cid,:outcome,:detail,:at,:profile)"
        ),
        {
            "eid": evidence_id,
            "seq": next_seq,
            "ver": entry.schema_version,
            "kind": entry.check.value,
            "cid": entry.checker_id,
            "outcome": entry.outcome.value,
            "detail": entry.detail,
            "at": entry.checked_at,
            "profile": (
                entry.normalization_profile.value
                if entry.normalization_profile is not None
                else None
            ),
        },
    )
    return entry


def _next_seq(connection: Connection, evidence_id: str) -> int:
    return int(
        connection.execute(
            sql_text(
                "SELECT COALESCE(MAX(seq), 0) + 1 FROM verification_records"
                " WHERE evidence_id = :eid"
            ),
            {"eid": evidence_id},
        ).scalar_one()
    )


def _read_verification(connection: Connection, evidence_id: str) -> list[VerificationRecord]:
    rows = connection.execute(
        sql_text(
            "SELECT check_kind, checker_id, outcome, detail, checked_at, normalization_profile"
            "  FROM verification_records WHERE evidence_id = :eid ORDER BY seq"
        ),
        {"eid": evidence_id},
    ).fetchall()
    entries: list[VerificationRecord] = []
    for kind, checker_id, outcome, detail, checked_at, profile in rows:
        entries.append(
            VerificationRecord.model_validate(
                {
                    "check": kind,
                    "checker_id": checker_id,
                    "outcome": outcome,
                    "detail": detail,
                    "checked_at": checked_at,
                    "normalization_profile": profile,
                }
            )
        )
    return entries


def _latest_c3_outcome(connection: Connection, evidence_id: str) -> CheckOutcome | None:
    """The most recent C3 verdict for a record, or ``None`` if it has none."""
    outcome = connection.execute(
        sql_text(
            "SELECT outcome FROM verification_records"
            " WHERE evidence_id = :eid AND check_kind = 'c3' ORDER BY seq DESC LIMIT 1"
        ),
        {"eid": evidence_id},
    ).scalar()
    if outcome is None:
        return None
    return CheckOutcome(outcome)
