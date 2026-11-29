"""The final evidence gate.

What the work order's acceptance actually tests: a fabricated DOI or source, a
wrong locator, missing evidence and conflicting numbers must all fail. This
module is where they fail.

What the gate answers
---------------------
Two questions, and they are not the same one:

* **May this report go out?** A gate that answers only per-record, and leaves
  the caller to decide, is a gate weakened into a suggestion -- a caller under
  pressure will cite the records that passed. The gate refuses as a whole.
* **Which records raised the objection?** Still answered, because a report that
  is refused must be able to say *which* part of it failed, and a reader told
  only "the evidence gate failed" learns nothing.

The gate refuses rather than degrades, which is the work order's phrase. It
refuses by naming everything that is wrong, not the first thing it found.

**The gate re-runs the checks; it does not read their verdicts.**
-------------------------------------------------------------
A stored verdict is a statement about the moment it was made. ADR-0004 I4 says
a record whose source has drifted is *invalidated* -- not quietly kept, with a
stale "pass" still in its log. So the gate re-runs each check the log records
and compares. A re-run that **disagrees with the log** is itself a finding,
reported as such: the record's recorded verification no longer holds, which is
a different fact from "the check failed today", and a report needs to know
which it is.

This is not duplication of C1-C3. The checks run at transition time and their
verdicts are the durable audit trail; the gate asks a different question, which
is whether that trail is still true.

**Every citable record is asked about its source, log or no log.**
----------------------------------------------------------------
The re-run above asks the checks the log records, and an attested record's log
records C4 -- the check whose only verdict is ``not_checked``. Re-running C4
answers "nothing was checked" and compares equal to itself, so a record a
person attested could have its material move underneath it while the gate
found nothing to disagree with. ``user_attested`` is the one citable state a
person can reach, and it was exactly the state the re-run could not see drift
on. So the gate completes the question: every record it judges in a citable
state is asked about its **source**, not only about its log. C1 is run for
such a record whether or not the log holds a C1 verdict, and a verdict that is
not ``pass`` is a finding -- reported once, as ``drift``, because it is the
same fact the re-run names: the verification recorded against the record no
longer holds.

**The ledger is one account of the source; the file is the source.**
The gate's :class:`~labcairn.evidence.cite_support.SourceIndex` answers from
the ledger, whose ``content_sha256`` is deliberately never refreshed
(ADR-0004 I4), so it cannot notice a file edited on disk since ingestion. A
caller that has the workspace -- the report layer is the one today -- looks at
the file itself and refuses before it asks the gate. The two never disagree
about a source they both name: the report compares the file with the ledger,
the gate compares the record with the ledger, and the record's binding to the
file follows from the two.

**A conflict is surfaced, not resolved.**
-------------------------------------
ADR-0004 A5: two records whose C3 verdicts disagree beyond the declared
tolerance both become ``conflicted``, and *neither wins by recency*. The
conflict is displayed; it is not settled by taking the newer row. So the gate
names both records and prefers neither, and the records it loads are ordered by
creation time purely so that a caller rendering a list sees a stable order --
not a ranking, and :func:`~labcairn.evidence.store.load_task_records` says so
in its own docstring, because an ordering that looks like a preference is a
trap for whoever reads it next.

**The whole task, and the subset a caller asks about.**
--------------------------------------------------
:func:`evaluate_task` judges every record a task holds, and that is the
question a ledger asks: *is anything in this task unsound?* A caller that is
about to make a statement asks a narrower one: *are the records **this**
statement rests on sound?* :func:`evaluate_records` answers that one, over a
named subset, with the same questions and the same :class:`GateResult` --
because a caller that has to re-implement the status,
identifier, drift and conflict rules over its own subset is a caller that will
implement three of them.

The subset is the caller's responsibility, and the caller must be able to say
why it chose it. The report layer is the one caller today, and its reason is
in :mod:`labcairn.application.reports`: it presents some records as
established and prints every other record's status beside it, so the status
finding on a record whose status the report prints is a finding the report has
already answered in its own text. What the gate judges is the set a statement
makes its own; what it leaves out, the caller's record has to say out loud.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.engine import Connection

from labcairn.evidence.checks.c1 import check_source_exists
from labcairn.evidence.checks.c2 import quotation_match
from labcairn.evidence.checks.c3 import check_numeric_consistency
from labcairn.evidence.cite_support import SourceIndex, Verdict
from labcairn.evidence.identifiers import load_identifier
from labcairn.evidence.record import EvidenceRecord
from labcairn.evidence.states import (
    CITABLE_STATUSES as CITABLE_STATUSES,
)
from labcairn.evidence.states import CheckKind, CheckOutcome
from labcairn.evidence.store import detect_conflicts, load_record, load_task_records
from labcairn.sources.locators import describe_locator

__all__ = [
    "ConflictDetail",
    "ConflictSide",
    "Finding",
    "GateResult",
    "conflict_between",
    "evaluate_records",
    "evaluate_task",
]


@dataclass(frozen=True)
class ConflictSide:
    """One record's side of a disagreement.

    A side is a record's id, the number it claims, and the unit it claims it
    in. It carries no status -- not "the record's claim", not "the rival's" --
    because a side that knows it is the subject is a side that can be read as
    the one that matters.
    """

    evidence_id: str
    value: float | None
    unit: str | None


@dataclass(frozen=True)
class ConflictDetail:
    """Two records that disagree about the same number, as data.

    **Structured, not a sentence.** ADR-0004 A5 says the conflict is displayed
    and *neither wins by recency*; how a report lays two contradicting numbers
    out is a presentation question, and presentation belongs to LC-P1-11. So the
    gate hands the renderer the facts and lets it decide the shape.

    The structure is **symmetric on purpose**. ``left`` and ``right`` are the
    same kind of thing and neither is privileged -- a detail with a "subject"
    and an "object" would encode A5's winner in the type, and a renderer
    reaching for ``detail.subject`` would be reaching for the side that
    happened to be found first. Two sides that can be swapped without changing
    what the structure says is A5 expressed in a type rather than in a promise.
    """

    #: The address both records cite as their primary anchor -- the cell or
    #: page they are disagreeing about. It is the thing a reader would go and
    #: look at, so it is here rather than only in prose.
    locator: str
    left: ConflictSide
    right: ConflictSide


@dataclass(frozen=True)
class Finding:
    """One reason a record may not be cited.

    ``kind`` is a stable machine-readable tag, so a renderer can group or
    filter without parsing ``reason``. ``reason`` is the sentence a person
    reads, and it is not optional: a finding nobody can read is a finding
    nobody acts on.

    ``detail`` carries the structured payload for the kinds that have one, and
    is ``None`` for the kinds whose whole content is the sentence. A renderer
    switches on ``kind`` and uses ``detail`` when it is there; it does not
    parse ``reason`` to recover a number.
    """

    evidence_id: str
    kind: str
    reason: str
    detail: ConflictDetail | None = None


@dataclass(frozen=True)
class GateResult:
    """What the gate concluded, and what it objected to.

    ``passed`` is the gate's verdict on the whole set. ``findings`` is every
    objection, not the first one: a gate that reports the first failure and
    stops is a gate that hides the rest, and the rest is usually the part that
    matters. ``considered`` is every record the gate looked at, so a caller
    can say "three records, one of them failed" rather than only naming the
    failure.
    """

    passed: bool
    findings: tuple[Finding, ...]
    considered: tuple[str, ...] = ()

    @property
    def citable(self) -> tuple[str, ...]:
        """The ids that may be cited.

        Empty when the gate failed, because a report that may not go out may
        not cite anything either. This is the "cites nothing" half of ADR-0004
        A1, and it is why the property returns nothing rather than "the records
        that were fine": a partial list invites a caller to cite the ones that
        survived, which is the degradation the gate exists to prevent.
        """
        if not self.passed:
            return ()
        return self.considered


def evaluate_task(
    connection: Connection,
    *,
    task_id: str,
    index: SourceIndex,
) -> GateResult:
    """Every record a task holds, judged against the ledger and the source.

    The gate is the last thing that runs before a report says something, so it
    is the last place a fabricated source, an unlocated locator, an unverified
    claim or a contradicted number can be caught.
    """
    return _judge(connection, load_task_records(connection, task_id), index)


def evaluate_records(
    connection: Connection,
    *,
    task_id: str,
    index: SourceIndex,
    evidence_ids: Sequence[str],
) -> GateResult:
    """The records named, and only those, judged against the ledger and the source.

    **Why a subset, and what it does not mean.** A statement rests on some
    records and not others. Asking the gate about the whole task answers a
    question the statement does not depend on: a planned record, or one a
    person has superseded, would refuse a statement that never quoted it, and
    a superseded row is *kept by design* -- so that refusal could never be
    repaired. The caller that narrows the set owes two things in return: it
    must be able to say why these records are the ones its statement rests on,
    and its own record must name the records it left out.
    :func:`~labcairn.application.reports.render_report` is the caller today.

    The records are judged in the ledger's stable order, not the order the
    caller named them, so two callers naming the same set get the same
    :attr:`GateResult.considered` sequence.

    **A conflict still names both sides.** ``_conflicts`` is A5 in code: each
    finding is attached to a judged record, and its ``detail`` carries *both*
    records and both numbers -- the peer may be a record outside this subset,
    and the disagreement is still reported in full rather than as one side of
    it. So :attr:`GateResult.considered` names what was judged, and a conflict
    finding's detail names the record that disagreed even when that record was
    not among them.

    :raises ValueError: an id the ledger does not hold for this task. A caller
        that asks the gate to judge a record the ledger has never heard of is a
        caller whose two reads disagree, and a gate that silently dropped it
        would report "passed" over a set it did not judge.
    """
    by_id = {record.evidence_id: record for record in load_task_records(connection, task_id)}
    unknown = sorted(set(evidence_ids) - set(by_id))
    if unknown:
        raise ValueError(
            f"the task {task_id!r} holds no record with the id(s) {unknown}. The "
            "gate judges records the ledger holds; an id it cannot load is a "
            "disagreement between the caller's read and the ledger's, and "
            "judging the rest would report a verdict over a set that is not the "
            "one the caller asked about."
        )
    wanted = set(evidence_ids)
    judged = tuple(record for record in by_id.values() if record.evidence_id in wanted)
    return _judge(connection, judged, index)


def _judge(
    connection: Connection, records: tuple[EvidenceRecord, ...], index: SourceIndex
) -> GateResult:
    """The questions, over one set of records.

    Shared by the whole-task and the subset door so that the two cannot drift:
    a rule added here is a rule the report's door gets, and a rule the report
    cannot answer (identifier, drift, conflict) is a rule it refuses for.
    """
    findings: list[Finding] = []
    for record in records:
        findings.extend(_judge_status(record))
        findings.extend(_judge_identifiers(connection, record))
        findings.extend(_reverify(record, index))
        findings.extend(_the_source_still_supports(record, index))
    findings.extend(_conflicts(connection, records, index))
    return GateResult(
        passed=not findings,
        findings=tuple(findings),
        considered=tuple(record.evidence_id for record in records),
    )


def _judge_status(record: EvidenceRecord) -> list[Finding]:
    """A record in a state a report may not cite from."""
    if record.status in CITABLE_STATUSES:
        return []
    return [
        Finding(
            evidence_id=record.evidence_id,
            kind="status",
            reason=f"the record is {record.status.value!r}, which is not a state a "
            f"report may cite. A claim is citable once a rule has verified it or "
            f"a person has attested to it; this one is neither",
        )
    ]


def _judge_identifiers(connection: Connection, record: EvidenceRecord) -> list[Finding]:
    """A citeable record resting on an identifier nothing resolved.

    LC-P1-09's rule, at the report's last door. The store refuses such a
    record at write time, so a finding here means the write went around the
    store -- a SQL client, a future code path that forgot -- and the gate
    catches it anyway, which is what a last door is for.

    The reason names the identifier, its state and its provenance, because
    "an identifier is unresolved" without naming which one sends the reader
    hunting, and because a model-supplied identifier is the case the work
    order is about: **proposing is not checking**, and a reader seeing a DOI
    behind a verified claim deserves to be told that no resolution stands
    behind it either.
    """
    if not record.identifier_ids or record.status not in CITABLE_STATUSES:
        return []
    findings: list[Finding] = []
    for identifier_id in record.identifier_ids:
        identifier = load_identifier(connection, identifier_id)
        if identifier is None:
            findings.append(
                Finding(
                    evidence_id=record.evidence_id,
                    kind="unresolved_identifier",
                    reason=f"the record cites identifier {identifier_id!r}, which the "
                    f"ledger holds no row for: nobody recorded it, so nothing "
                    f"resolved it",
                )
            )
            continue
        if identifier.resolution_state.value == "resolved":
            continue
        findings.append(
            Finding(
                evidence_id=record.evidence_id,
                kind="unresolved_identifier",
                reason=f"the record rests on the {identifier.scheme.value} identifier "
                f"{identifier.value!r} (recorded as {identifier.identifier_id!r}, "
                f"supplied by {identifier.supplied_by.value}, "
                f"{identifier.resolution_state.value}): a model may propose an "
                f"identifier and a person may still be looking for it, but "
                f"proposing is not checking, and a claim a report cites may not "
                f"rest on an identifier nothing resolved",
            )
        )
    return findings


def _reverify(record: EvidenceRecord, index: SourceIndex) -> list[Finding]:
    """Re-run the checks the log records, and compare.

    A disagreement is a finding in its own right: the record's recorded
    verification no longer holds, which is not the same as the check failing
    today. The source may have been edited since, which is ADR-0004 I4's drift
    and A2's condition.
    """
    findings: list[Finding] = []
    logged = _logged_outcomes(record)
    for check, logged_outcome in sorted(logged.items(), key=lambda item: item[0].value):
        verdict = _run(check, record, index)
        if verdict.outcome is logged_outcome:
            continue
        findings.append(
            Finding(
                evidence_id=record.evidence_id,
                kind="drift",
                reason=f"the record's log says {check.value} concluded "
                f"{logged_outcome.value!r}, but re-running it now concludes "
                f"{verdict.outcome.value!r}. The verification recorded against this "
                f"record no longer holds, and the source it was taken from has "
                f"most likely changed",
            )
        )
    return findings


def _the_source_still_supports(record: EvidenceRecord, index: SourceIndex) -> list[Finding]:
    """Ask the source about a record the gate states as established.

    **Why the re-run is not enough.** :func:`_reverify` asks the checks the
    log records, and an attested record's log records C4 alone -- "nothing was
    checked; a person stands behind it". Re-running C4 answers ``not_checked``,
    which agrees with itself, so the record's source could move while the gate
    found nothing to compare. ADR-0004 I4 says such a record is *invalidated*,
    and this is where the gate acts on that: C1 is run for every citable
    record, whether or not the log holds a C1 verdict to re-run.

    **Reported once.** When the log holds a C1 verdict that disagrees with
    today's, :func:`_reverify` has already reported that disagreement and this
    function says nothing more; one fact is one finding. What is left here is
    the case the log cannot speak to -- no C1 recorded at all, or a recorded
    C1 that agrees with a present failure -- and that is reported as
    ``drift``, the same kind, because it is the same fact: the verification
    recorded against the record no longer holds.

    Only citable records are asked. Any other state is already a finding by
    :func:`_judge_status`, so asking about its source would refuse the same
    record twice and change nothing -- and a report prints such a record with
    its status rather than stating it as established.
    """
    if record.status not in CITABLE_STATUSES:
        return []
    verdict = check_source_exists(record, index=index)
    if verdict.outcome is CheckOutcome.PASS:
        return []
    logged = _logged_outcomes(record).get(CheckKind.C1)
    if logged is not None and logged is not verdict.outcome:
        return []
    if logged is None:
        lead = (
            "the record is stated as established and its log records no C1 "
            "verdict, so the gate asked the source itself"
        )
    else:
        lead = (
            "the record is stated as established, and the C1 verdict its log "
            f"records is {logged.value!r} -- the same one the gate reaches now"
        )
    return [
        Finding(
            evidence_id=record.evidence_id,
            kind="drift",
            reason=f"{lead}: C1 concludes {verdict.outcome.value!r} -- "
            f"{verdict.detail}. ADR-0004 I4 invalidates a record whose source no "
            f"longer matches, rather than refreshing it; a report may not state "
            f"it as established.",
        )
    ]


def _logged_outcomes(record: EvidenceRecord) -> dict[CheckKind, CheckOutcome]:
    """The verdict the log currently holds for each check.

    **C4 is not one of them.** C4 is a person's attestation -- its only
    outcome is ``not_checked`` -- and it is not a verdict about the material
    that a re-run could disagree with, so it is left out of the comparison.

    **An entry with no conclusion is not a verdict either.** ``not_checked``
    is the vocabulary's word for *this check has no answer*, and a relocation
    writes it for every check whose earlier verdict it abandons: the check
    has not run against the new bytes, so there is nothing there for a re-run
    to disagree with. The check is therefore left out -- **not** as "nothing
    was found" but as "there is nothing to compare". That is a different
    question from the ledger's, which asks whether a pass supports an upgrade
    now; the two readers agree on **which entry is current** (the most recent
    one for that check, as
    :func:`labcairn.evidence.store._latest_upgrading_verdicts` reads it) and
    differ only in what they ask of it.

    **The most recent entry of each check wins, whatever made it.** A
    relocation writes its own entry for each check whose earlier verdict it
    abandons, and that entry is the most recent one for that check -- so a
    record that was relocated and then re-verified compares its **new** verdict
    against a re-run of the check, and the abandoned verdict does not make the
    two disagree.
    """
    outcomes: dict[CheckKind, CheckOutcome] = {}
    for entry in record.verification_log:
        if entry.check is CheckKind.C4:
            continue
        if entry.outcome is CheckOutcome.NOT_CHECKED:
            # The most recent entry for this check says it has no conclusion,
            # so the check has no verdict to compare a re-run against.
            outcomes.pop(entry.check, None)
            continue
        outcomes[entry.check] = entry.outcome
    return outcomes


def _run(check: CheckKind, record: EvidenceRecord, index: SourceIndex) -> Verdict:
    if check is CheckKind.C1:
        return check_source_exists(record, index=index)
    if check is CheckKind.C2:
        return quotation_match(record, index=index).to_verdict()
    if check is CheckKind.C3:
        return check_numeric_consistency(record, index=index)
    return Verdict(
        check=check,
        outcome=CheckOutcome.NOT_CHECKED,
        checker_id="c4.not_implemented",
        detail="C4 is never checked in Phase 1.",
    )


def _conflicts(
    connection: Connection, records: tuple[EvidenceRecord, ...], index: SourceIndex
) -> list[Finding]:
    """Records that contradict each other, with neither preferred.

    Each conflict is reported from both sides, because A5's rule is that
    neither wins: a report that named only one of them would be naming a
    winner. And the two findings carry the *same* detail, so the reader sees
    one disagreement described twice rather than two disagreements. When the
    caller named only one side (see :func:`evaluate_records`), the one side's
    finding is reported and its detail still carries both records and both
    numbers -- the disagreement is stated in full; only the finding's subject
    is the record that was judged.
    """
    findings: list[Finding] = []
    for record in records:
        for other_id in detect_conflicts(connection, record):
            other = load_record(connection, other_id)
            if other is None:  # pragma: no cover - detect_conflicts found it
                continue
            detail = conflict_between(record, other, locator=_shared_locator(record, index))
            findings.append(
                Finding(
                    evidence_id=record.evidence_id,
                    kind="conflict",
                    reason=(
                        f"the record and {other_id!r} disagree about the number at "
                        f"{detail.locator}. The conflict is reported and neither "
                        f"record is preferred; the two claims are set out in the "
                        f"detail."
                    ),
                    detail=detail,
                )
            )
    return findings


def _shared_locator(record: EvidenceRecord, index: SourceIndex) -> str:
    """The address both records are disagreeing about, in words.

    The primary anchor, rendered by ``describe_locator`` -- which computes from
    the structured fields, so it cannot drift from them. A record with no
    anchor has no shared address to name, and says so rather than inventing
    one.
    """
    if not record.anchor_ids:
        return "an address neither record names"
    anchor = index.load_anchor(record.anchor_ids[0])
    if anchor is None:
        return record.anchor_ids[0]
    return describe_locator(anchor.locator)


def conflict_between(
    record: EvidenceRecord, other: EvidenceRecord, *, locator: str
) -> ConflictDetail:
    """Build the structured detail of a disagreement between two records.

    The two sides are built in the order the records were given, and the
    structure gives them no way to be told apart. That is deliberate: ADR-0004
    A5 says neither wins by recency, and a representation with a "subject" and
    an "object" would carry the winner in its type even if every sentence it
    produced were scrupulously neutral. A renderer that wants to lay the two
    numbers out side by side gets two equivalent sides, and a renderer that
    wanted to prefer one would have to say so in words -- where a reader would
    see it.
    """
    return ConflictDetail(
        locator=locator,
        left=ConflictSide(evidence_id=record.evidence_id, value=record.value, unit=record.unit),
        right=ConflictSide(evidence_id=other.evidence_id, value=other.value, unit=other.unit),
    )
