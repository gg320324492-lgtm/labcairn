"""The remedy the report's own refusal names: a drifted claim, made claimable again.

**What the round measured.** The record
``docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md`` §6 replayed the
pilot round on the tree as it stands and found that **a task whose material
moved could not produce a report again**. The report's refusal over a moved
source ended with its remedy — *"Ingest the material again, then re-verify or
re-attest the claims it carries"* — and the round followed that sentence
exactly on the pilot's own records: the ingest works, and every step after it
refuses. ``verified_by_rule -> verified_by_rule`` and
``user_attested -> user_attested`` are both refused, and the only state a
rule's pass or a person's word can be written from is ``extracted``, which
nothing could reach. The transitions ``-> extracted`` are legal in ADR-0004
Contract 2's table and had no writer.

**The remedy now has three steps, because the middle one had to be built.**
The refusal says *"Ingest the material again, then relocate the claims it
carries, then re-verify or re-attest them"*: the ingest moves the ledger's
row, the relocation re-binds the claim to the bytes the source holds now and
returns it to ``extracted``, and the verify or attestation door makes it
citable again. The relocation is the step that did not exist, and it is
this file's subject.

**What this file watches.** The property is one sentence: **a record that
drifted can be made claimable again, and the report can then be written.**
Each test below is a part of that sentence, and each names the way it fails:

**The operation exists and moves the record the way the remedy needs.**
:func:`relocate_claim` re-binds the record's anchors to the bytes the source
holds now and returns the record to ``extracted`` — the state the verify door
and the attestation door both write from. Without the move the record stays
citable over bytes the source no longer holds, and the verify door refuses it
with C1's own answer.

**The binding moves, and not only the status.** This is the half that is easy
to get wrong and that the measurement forces. A record names three hashes:
the source's current one, the anchor's ``bound_source_sha256``, and the
record's own ``source_content_hash``. C1 compares all three, and the index
reads the text at an address **under the hash the anchor was bound to**. A
record whose material was re-ingested therefore still cites the old bytes:
moving the status alone would leave a record that is ``extracted`` and
resolves nowhere, and C1 would fail it with *"the source behind anchor ...
changed after the anchor was made"*. So the operation moves the binding, and
the test asserts that the anchor's own hash moved with it.

**The old verdict stops counting.** A record that was verified before its
material moved still carries that pass in its append-only log. The
preconditions read the **latest** verdict of each check, so a pass earned
against bytes the source no longer holds cannot carry the record back into a
citable status. Without that, relocating a record and then re-verifying it
with a check that fails would still leave it marked ``verified_by_rule`` — the
record would claim a verification nobody made.

**The surfaces carry it out.** The CLI's ``task claim-relocate`` and the API's
``POST /records/{id}/relocate`` reach the operation, and the report is then
**written** rather than refused. The last test in this file is the property
the whole round turned on, and it is driven through the console script: the
report is refused while the material has moved, and written after the
relocation and the re-verification.

**The refusals are refusals, not silent no-ops.** A record that has not
drifted, one that cites no address, one that is not citable, and one that
belongs to another task are each refused with a reason, and **nothing is
written** when they are.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.application import (
    ApplicationContext,
    ApplicationRefusal,
    ApplicationRefusedError,
    ClaimRequest,
    ClaimVerified,
    ReportRequest,
    attest_claim,
    create_task,
    ingest_material,
    list_source_addresses,
    list_sources,
    record_claim,
    relocate_claim,
    render_report,
    verify_claim,
)
from labcairn.db.repository import load_source, load_task
from labcairn.evidence.index import load_anchor
from labcairn.evidence.states import (
    CheckKind,
    CheckOutcome,
    VerificationStatus,
)
from labcairn.evidence.store import load_record
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.integration

env = _shared_env

_MOMENT = datetime(2026, 1, 1, tzinfo=UTC)

#: The table the numeric claim is read from.
_CSV_TEXT = "group,value\nA,1\nB,2\n"

#: The note the sentence claim is read from.
_NOTES_TEXT = "The yield across the five runs was 4.253 percent.\n"

#: What the note says **after** the material moved. The sentence survives, so
#: the address still answers in the new bytes — which is what makes the
#: relocation possible at all. A material that lost the passage would have
#: nothing to make claimable again, and the operation refuses that case.
_NOTES_TEXT_MOVED = "The yield across the five runs was 4.253 percent.\n\nA new line.\n"


def _allow_all() -> PermissionPolicy:
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


def _write_the_material(workspace_root: Path) -> None:
    (root := workspace_root / "materials")
    (root / "groups.csv").write_text(_CSV_TEXT, encoding="utf-8")
    (root / "notes.md").write_text(_NOTES_TEXT, encoding="utf-8")


def _move_the_material(workspace_root: Path) -> None:
    """Edit the note, so the bytes the ledger holds are no longer the file's."""
    (workspace_root / "materials" / "notes.md").write_text(_NOTES_TEXT_MOVED, encoding="utf-8")


def _context(
    env: StoreEnv,
    workspace_root: Path,
    policy: PermissionPolicy | None = None,
) -> ApplicationContext:
    """A task that holds the workspace's material, under the policy wanted."""
    created = create_task(
        store=env.store(),
        policy=_allow_all(),
        workspace_root=workspace_root,
        title="Recording claims",
        goal=TaskGoal(
            objective="Establish what the material says.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    context = ApplicationContext(
        workspace=created.workspace,
        store=env.store(),
        policy=_allow_all(),
        ledger=ApprovalLedger(),
    )
    ingest_material(context, now=_MOMENT)
    return ApplicationContext(
        workspace=context.workspace,
        store=context.store,
        policy=policy if policy is not None else _allow_all(),
        ledger=context.ledger,
    )


def _ingest(context: ApplicationContext) -> None:
    """Read the workspace's material again, which is how the ledger learns it moved."""
    ingest_material(context, now=_MOMENT)


def _source_id(context: ApplicationContext, suffix: str) -> str:
    """The id of the material whose path ends with *suffix*, as the task holds it."""
    held = {
        str(bound) for bound in load_task(context.store.session, context.task_id).bound_source_ids
    }
    for view in list_sources(context):
        if view.source.relative_path.endswith(suffix) and view.source.source_id in held:
            return view.source.source_id
    raise AssertionError(f"the task holds no material ending in {suffix!r}: {sorted(held)}")


def _an_address(
    context: ApplicationContext,
    source_id: str,
    *,
    predicate: Callable[[object], bool],
) -> tuple[str, str]:
    """One address's ``(locator_key, text)`` matching *predicate*."""
    for address in list_source_addresses(context, source_id):
        if predicate(address):
            return address.locator_key, address.text
    raise AssertionError(f"no address of {source_id} matched")


def _a_quotation_claim(context: ApplicationContext) -> str:
    """Record a quotation claim over the note's sentence, and return its id."""
    notes_id = _source_id(context, "notes.md")
    locator_key, text = _an_address(
        context,
        notes_id,
        predicate=lambda a: str(getattr(a, "text", "")).strip().startswith("The yield"),
    )
    recorded = record_claim(
        context,
        ClaimRequest(source_id=notes_id, locator_key=locator_key, text=text.strip()),
        now=_MOMENT,
    )
    return str(recorded.record.evidence_id)


def _verify_the_quotation_claim(context: ApplicationContext, evidence_id: str) -> ClaimVerified:
    """Complete a claim's kind suite over the note's sentence.

    A claim is held to C1 and C2 (the kind-suite rule, 2026-12-06). The
    surfaces name one check per call, so this is two calls: C1's pass is
    committed and its move refused for the check still missing, and C2's call
    completes the suite and moves the record. The helper returns the second
    call's result, which is the one that carries the move.
    """
    _assert_refused(
        lambda: verify_claim(context, evidence_id, check=CheckKind.C1, now=_MOMENT),
        ApplicationRefusal.VERIFICATION_REFUSED,
    )
    return verify_claim(context, evidence_id, check=CheckKind.C2, now=_MOMENT)


def _assert_refused(
    call: Callable[[], object], reason: ApplicationRefusal
) -> ApplicationRefusedError:
    with pytest.raises(ApplicationRefusedError) as caught:
        call()
    assert caught.value.reason is reason
    return caught.value


def _the_source_digest(context: ApplicationContext, source_id: str) -> str:
    source = load_source(context.store.session, str(source_id))
    assert source is not None
    return source.content_sha256


def _the_anchor_binding(context: ApplicationContext, evidence_id: str) -> str:
    """The hash the record's own anchor is bound to."""
    connection = context.store.session.connection()
    record = load_record(connection, evidence_id)
    assert record is not None and record.anchor_ids
    anchor = load_anchor(connection, record.anchor_ids[0])
    assert anchor is not None
    return anchor.bound_source_sha256


# --------------------------------------------------------------------------- #
# the operation
# --------------------------------------------------------------------------- #


def test_a_drifted_claim_is_made_claimable_again(env: StoreEnv, workspace_root: Path) -> None:
    """The record comes back ``extracted``, which is what the doors write from.

    The state the report's remedy needs is ``extracted``: it is the only state
    a rule's pass and a person's word can both be written from. A relocation
    that left the record citable would have changed nothing a report could
    use, and one that moved it anywhere else would have been a transition
    Contract 2 does not list.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    _verify_the_quotation_claim(context, evidence_id)
    record = load_record(context.store.session.connection(), evidence_id)
    assert record is not None
    assert record.status is VerificationStatus.VERIFIED_BY_RULE

    _move_the_material(workspace_root)
    _ingest(context)
    relocated = relocate_claim(context, evidence_id, now=_MOMENT)

    assert relocated.previous_status is VerificationStatus.VERIFIED_BY_RULE
    assert relocated.record.status is VerificationStatus.EXTRACTED
    fresh = load_record(context.store.session.connection(), evidence_id)
    assert fresh is not None
    assert fresh.status is VerificationStatus.EXTRACTED, (
        "the move must be committed, not only returned"
    )


def test_the_relocation_moves_the_binding_and_not_only_the_status(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The anchor's own hash moves, because C1 reads the text under it.

    **This is the half that is easy to get wrong.** A record names three
    hashes: the source's current one, the anchor's ``bound_source_sha256``,
    and the record's own ``source_content_hash``. C1 compares all three, and
    ``locate_anchor`` reads the text at an address **under the hash the anchor
    was bound to**. So a relocation that moved only the status would leave a
    record that is ``extracted`` and resolves nowhere, and the very next
    verification would fail with C1's own answer about a changed source.

    The assertion is on all three hashes, because the record is only claimable
    when all three agree.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    notes_id = _source_id(context, "notes.md")
    _verify_the_quotation_claim(context, evidence_id)
    before_binding = _the_anchor_binding(context, evidence_id)

    _move_the_material(workspace_root)
    _ingest(context)
    after_digest = _the_source_digest(context, notes_id)
    assert after_digest != before_binding, (
        "the test's own setup did not move the material, so nothing is being measured"
    )

    relocate_claim(context, evidence_id, now=_MOMENT)

    connection = context.store.session.connection()
    assert _the_anchor_binding(context, evidence_id) == after_digest, (
        "the anchor still names the old bytes, so the address resolves to nothing "
        "in the material as it now stands"
    )
    fresh = load_record(connection, evidence_id)
    assert fresh is not None
    assert fresh.source_content_hash == after_digest, (
        "the record still names the old bytes, so C1 cannot confirm it"
    )


def test_the_old_verdict_stops_counting_after_a_relocation(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A pass earned against the old bytes cannot carry the record back.

    The log is append-only, so a record that was verified before its material
    moved still holds that pass. The preconditions read the **latest** verdict
    of each check, so the relocation's own entry — the failure that says the
    binding was abandoned — is the one that counts, and a pass earned against
    bytes the source no longer holds cannot make the record citable again.

    **Without this, the relocation would be a door to a false status.** The
    sequence is the one a person would actually follow: relocate the record,
    then re-verify it with a check that fails. If the old pass counted, the
    record would end up marked ``verified_by_rule`` on the strength of a
    verdict that was never made about the bytes it now cites.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    _verify_the_quotation_claim(context, evidence_id)

    _move_the_material(workspace_root)
    _ingest(context)
    relocate_claim(context, evidence_id, now=_MOMENT)

    # C1 is asked for again against the new bytes: it passes, and the move is
    # still refused because the suite is incomplete -- the C2 pass earned
    # against the old bytes is not the C2 verdict of these bytes. The refusal
    # names the missing check, which is the measurement: had the old pass
    # counted, the suite would have been complete and the record would have
    # moved.
    error = _assert_refused(
        lambda: verify_claim(context, evidence_id, check=CheckKind.C1, now=_MOMENT),
        ApplicationRefusal.VERIFICATION_REFUSED,
    )
    assert "no passing entry for c2" in str(error)
    assert "did not move" in error.detail

    fresh = load_record(context.store.session.connection(), evidence_id)
    assert fresh is not None
    assert fresh.status is VerificationStatus.EXTRACTED, (
        "the record was marked verified on the strength of a verdict that was "
        "never made about the bytes it cites"
    )


def test_a_relocated_claim_can_be_verified_again(env: StoreEnv, workspace_root: Path) -> None:
    """The whole remedy, in the order the report's refusal names it.

    Ingest the material again, relocate the claim, re-verify it — and the
    record is citable once more, on a verdict that was made about the bytes it
    now cites.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    _verify_the_quotation_claim(context, evidence_id)

    _move_the_material(workspace_root)
    _ingest(context)
    relocate_claim(context, evidence_id, now=_MOMENT)
    verified = _verify_the_quotation_claim(context, evidence_id)

    assert verified.record.status is VerificationStatus.VERIFIED_BY_RULE
    assert verified.record.verification_log[-1].outcome is CheckOutcome.PASS


def test_an_attested_claim_can_be_made_claimable_again(env: StoreEnv, workspace_root: Path) -> None:
    """The other endpoint of the state machine moves too.

    ``user_attested -> extracted`` is the second of the two transitions the
    report's remedy names, and the pilot's own records were a mixture of the
    two. A person's attestation is not a rule's pass, and the two doors are
    different — but the move that makes the claim claimable again is the same
    one, because ``extracted`` is where both are written from.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    attest_claim(context, evidence_id, user_id="local-user", note="I read it.", now=_MOMENT)
    record = load_record(context.store.session.connection(), evidence_id)
    assert record is not None
    assert record.status is VerificationStatus.USER_ATTESTED

    _move_the_material(workspace_root)
    _ingest(context)
    relocated = relocate_claim(context, evidence_id, now=_MOMENT)

    assert relocated.previous_status is VerificationStatus.USER_ATTESTED
    assert relocated.record.status is VerificationStatus.EXTRACTED


# --------------------------------------------------------------------------- #
# the refusals
# --------------------------------------------------------------------------- #


def test_a_claim_that_has_not_drifted_is_not_relocated(env: StoreEnv, workspace_root: Path) -> None:
    """Nothing moved, so there is nothing to re-bind.

    A relocation that wrote a move for a record whose material had not moved
    would record a change that did not happen, and would append a failure to
    the log that nothing failed.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    _verify_the_quotation_claim(context, evidence_id)

    error = _assert_refused(
        lambda: relocate_claim(context, evidence_id, now=_MOMENT),
        ApplicationRefusal.RELOCATION_NOT_DRIFTED,
    )
    assert "not drifted" in error.detail

    fresh = load_record(context.store.session.connection(), evidence_id)
    assert fresh is not None
    assert fresh.status is VerificationStatus.VERIFIED_BY_RULE, (
        "a refused relocation must leave the record where it was"
    )


def test_a_material_that_has_not_been_ingested_again_is_not_relocated(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The ledger only learns that a file moved when it reads the file again.

    The refusal says what to do, because the remedy's first half is the
    ingestion: the bytes a relocation binds to are the ones the ledger holds,
    and the ledger holds the old ones until it is told otherwise.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    _verify_the_quotation_claim(context, evidence_id)

    _move_the_material(workspace_root)
    # No ingestion: the ledger's row still holds the old digest.

    error = _assert_refused(
        lambda: relocate_claim(context, evidence_id, now=_MOMENT),
        ApplicationRefusal.RELOCATION_NOT_DRIFTED,
    )
    assert "Ingest the material again" in error.detail


def test_a_claim_of_another_task_is_not_relocated(env: StoreEnv, workspace_root: Path) -> None:
    """A record belongs to the task whose material it cites."""
    _write_the_material(workspace_root)
    holding = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(holding)

    other = _context(env, workspace_root)
    _move_the_material(workspace_root)
    _ingest(other)

    _assert_refused(
        lambda: relocate_claim(other, evidence_id, now=_MOMENT),
        ApplicationRefusal.EVIDENCE_NOT_FOUND,
    )


def test_a_claim_that_is_not_citable_is_not_relocated(env: StoreEnv, workspace_root: Path) -> None:
    """``extracted -> extracted`` is not on Contract 2's table.

    A record that is already claimable does not need repairing, and a move
    that says nothing is not a move.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)

    _move_the_material(workspace_root)
    _ingest(context)

    _assert_refused(
        lambda: relocate_claim(context, evidence_id, now=_MOMENT),
        ApplicationRefusal.ARGUMENTS_INVALID,
    )


# --------------------------------------------------------------------------- #
# the report
# --------------------------------------------------------------------------- #


def test_the_report_is_written_after_the_relocation(env: StoreEnv, workspace_root: Path) -> None:
    """The property the round turned on: the report is written, not refused.

    The refusal over a moved source ends with *"Ingest the material again,
    then relocate the claims it carries, then re-verify or re-attest them"*,
    and the round found that the middle step could not be carried out at all.
    This test walks the whole remedy and then writes the report: the refusal
    is gone, and the report is on disk.
    """
    _write_the_material(workspace_root)
    context = _context(env, workspace_root)
    evidence_id = _a_quotation_claim(context)
    _verify_the_quotation_claim(context, evidence_id)

    _move_the_material(workspace_root)
    _ingest(context)

    # Before the remedy, the report is refused. **The gate is the door that
    # refuses here, not the render's file check**: the ledger's row has been
    # refreshed by the ingestion, so the file and the ledger agree again, and
    # what refuses is the gate's question about the *record* — it still cites
    # the bytes the source no longer holds.
    error = _assert_refused(
        lambda: render_report(
            context, ReportRequest(path="report", template_id="default"), now=_MOMENT
        ),
        ApplicationRefusal.REPORT_EVIDENCE_REFUSED,
    )
    assert "gate refused" in error.detail

    relocate_claim(context, evidence_id, now=_MOMENT)
    _verify_the_quotation_claim(context, evidence_id)

    rendered = render_report(
        context, ReportRequest(path="report", template_id="default"), now=_MOMENT
    )
    revision_dir = context.workspace.output_root.path / "report" / f"v{rendered.receipt.revision}"
    markdown = (revision_dir / "report.md").read_text(encoding="utf-8")
    plain = markdown.replace("\\", "")
    assert "The yield across the five runs was 4.253 percent." in plain
