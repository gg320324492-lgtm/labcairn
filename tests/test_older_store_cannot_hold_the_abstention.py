"""What a store at 0034 cannot hold, and which of the tree's claims depend on it.

**What this file watches.** The pilot's own workspace is at revision
``0034``; the tree is at ``0035``. The gap between them is **exactly one
event type** -- ``role_abstention_recorded`` -- and revision 0035 exists
for no other reason. So there is one claim a store at ``0034`` cannot hold,
and this file watches three things about it:

* **the store refuses it**, which is the schema working correctly rather
  than a defect, and which is worth watching because a store that accepted
  the type without the constraints that place it would hold an event it
  could not explain;
* **the product's own code path fails on it** -- the mentor loop does not
  merely fail to write, it leaves the caller with an exception and no
  result at all, and a reader with the older copy sees that failure rather
  than a run;
* **the tree's records say which store they were measured against.** A
  record that says *"the log holds a ``role_abstention_recorded``"* and
  does not say *whose* log is a claim a reader with the older store cannot
  check, because the older store holds no such event and the reader has no
  way to tell whether the record was measured on a copy or on the
  workspace itself.

**Why the third one needs watching.** The records that carry the
abstention claim were written against the round's arrangement -- a **copy**
of the pilot's workspace, migrated to ``0035`` before the round ran -- and
the pilot's own workspace never moved. That is the right arrangement and
the tree's own rules want it. But a reader who holds the older copy has no
way to know it: the claim and the workspace disagree, silently, and the
tree's rule that **a claim nobody reproduces is not a claim** is what this
file serves.

**What this file does not say.** It does not say the records are wrong.
Every one of them was measured, and each says what it measured. It says
**which store each claim was measured against**, so a reader with the
older copy knows what they can and cannot check.

**What it does not read.** It reads nothing under ``E:/trial-material/``,
and it reads nothing of the pilot's workspace: the store is **built here**,
at ``0034``, from the tree's own migrations.
"""

from __future__ import annotations

import re
import shutil
import sqlite3
from pathlib import Path
from typing import Final

import pytest
from alembic import command

from labcairn.db import migrations as db_migrations

#: **The class this file is in.** It watches the store's schema and the
#: event log's vocabulary -- SQLite migrations and transactional event
#: append -- so it is the integration class. The marker is what binds the
#: file to a class outside the manifest's table, so a partition that filed
#: it elsewhere would be caught by the harness's own check.
pytestmark = pytest.mark.integration

#: The revision the pilot's own workspace is at, and the revision that
#: carries the event type it cannot hold.
PREVIOUS_REVISION: Final = "0034"
REVISION: Final = "0035"

#: The one event type the gap is about.
ABSTENTION_TYPE: Final = "role_abstention_recorded"

#: **Where each of those claims was measured.** The record, the claim, and
#: the phrase that binds the claim to the store it was measured on.
#:
#: The third element is what makes this a witness rather than a
#: spot-check: **a record that carries the claim but not the binding
#: phrase is exactly the failure this file exists to catch** -- a reader
#: with the older store cannot tell which log the claim was about.
#:
#: The comment-less run was measured against a store the tests build, so
#: its binding phrase names the witness file. The round's claims were
#: measured against the round's own copy. The gap record's were measured
#: against a copy of the pilot's store.
VENUES: Final[tuple[tuple[Path, str, str], ...]] = (
    (
        Path("docs/acceptance/LC-P4-PILOT-comment-less-run-2026-11-27.md"),
        "the log holds a `role_abstention_recorded`",
        "**The witness file:** `tests/test_role_run_commentless.py`",
    ),
    (
        Path("docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md"),
        "The abstentions are `seq 173` and `seq 174`",
        "the round's copy",
    ),
    (
        Path("docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md"),
        "the `events` table's DDL carries `role_abstention_recorded`",
        "On a copy at `0034`:",
    ),
)

#: The DDL of the ``events`` table, as the store declares it.
EVENTS_DDL: Final = "SELECT sql FROM sqlite_master WHERE type='table' AND name='events'"

#: The three constraints that say the abstention is an **annotation** and
#: not an attempt: it must not name a run, must not name an operation, and
#: must not carry a transition.
ANNOTATION_CONSTRAINTS: Final[tuple[str, ...]] = (
    "ck_events_run_id_matches_event_type",
    "ck_events_transition_matches_event_type",
    "ck_events_operation_context_matches_event_type",
)

#: The sentence in the gap record that says how many types the store at
#: ``0034`` declared. **It is matched on the assertion, not on a phrase**,
#: because the record's correction section quotes the sentence it
#: corrected -- and a phrase would be ambiguous between the assertion and
#: the quotation of it. The pattern names the table, so only the assertion
#: matches.
OLDER_STORES_COUNT: Final = re.compile(
    r"the `events` table at `0034` declares the\s+closed vocabulary as the "
    r"(\d+) types it held then",
    re.DOTALL,
)


def _store_at(revision: str, path: Path) -> Path:
    """Build a store at *revision*, the way the product builds one."""
    config = db_migrations.alembic_config(path)
    config.set_main_option("sqlalchemy.url", f"sqlite:///{path}")
    command.upgrade(config, revision)
    assert db_migrations.current_revision(path) == revision
    return path


# --------------------------------------------------------------------------- #
# The 0034 template: built once per run, copied per test
# --------------------------------------------------------------------------- #

#: How many times this process has built each template, and how many copies of
#: the ``0034`` one have been handed out. The witnesses at the end of this file
#: read them: a fixture that went back to building per test makes the first
#: grow past one, and handing out the template itself leaves the second where
#: it was.
#:
#: Module-level rather than a fixture's scope, because a fixture imported into
#: several modules is several fixtures as far as pytest is concerned.
_0034_BUILDS = 0
_0034_COPIES = 0
_0035_BUILDS = 0

#: The templates built so far in this run, by their absolute path.
_TEMPLATES: dict[str, Path] = {}


def _template(
    tmp_path_factory: pytest.TempPathFactory,
    name: str,
    revision: str,
) -> Path:
    """The template *name*, a store at *revision*, built once per run.

    The base temp directory is the run's own, and pytest clears it on the
    way in, so a template found here was built by this run.
    """
    root = tmp_path_factory.getbasetemp() / name
    key = str(root)
    if key not in _TEMPLATES:
        root.mkdir(parents=True, exist_ok=True)
        _store_at(revision, root / f"store{revision.removeprefix('0')}.db")
        if revision == PREVIOUS_REVISION:
            global _0034_BUILDS
            _0034_BUILDS += 1
        else:
            global _0035_BUILDS
            _0035_BUILDS += 1
        _TEMPLATES[key] = root / f"store{revision.removeprefix('0')}.db"
    return _TEMPLATES[key]


def _copy_of(template: Path, target: Path) -> Path:
    """*target*, a copy of *template*.

    The copy is the point: each test gets its own store for the price of
    ``shutil.copy2``, and a write into one is invisible to the next. A hard
    link would be one file under two names, and the first test that wrote
    would be writing into the template the next test copies from.
    """
    global _0034_COPIES
    shutil.copy2(template, target)
    if db_migrations.current_revision(template) == PREVIOUS_REVISION:
        _0034_COPIES += 1
    return target


@pytest.fixture(scope="session")
def store_at_0034(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A store at ``0034`` built once per run, copied per test.

    **Why a template.** :func:`_store_at` builds from the tree's own
    migrations, and a build to ``0034`` costs about a second on this
    machine and rather more on a CI runner. Before the template existed
    this file paid it once per test -- nine times over, for stores that
    differ from one another in no byte the tests read. The copy is
    ``shutil.copy2``: a real copy, so a write into one test's store is
    invisible to the next.

    **Why the template is built to ``0034`` and not downgraded from
    ``0035``.** Measured on this tree on 2026-12-04: a store downgraded
    from ``0035`` to ``0034`` declares a *different* constraint set on
    ``feedback_events``, ``guidance_rules`` and ``source_anchors`` from a
    store built directly to ``0034`` -- the downgrade recreates those
    tables rather than restoring their earlier DDL. The ``events`` table
    happens to be identical on both paths, but a template is only the
    true ``0034`` if it was built there.
    """
    return _template(tmp_path_factory, "older-store-0034", PREVIOUS_REVISION)


@pytest.fixture(scope="session")
def store_at_0035(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A store at ``0035`` built once per run, copied per test.

    The negative control's own template: the two tests that need the
    tree's head store each built one before the template existed.
    """
    return _template(tmp_path_factory, "older-store-0035", REVISION)


def _the_ddl(db: Path) -> str:
    """The ``events`` table's DDL, as the store declares it."""
    connection = sqlite3.connect(db)
    try:
        row = connection.execute(EVENTS_DDL).fetchone()
    finally:
        connection.close()
    assert row is not None, "the store declares no events table"
    return str(row[0])


def _the_constraint(db: Path, name: str) -> str:
    """The CHECK constraint called *name*, as the store declares it."""
    ddl = _the_ddl(db)
    start = ddl.index(f"CONSTRAINT {name}")
    body = ddl.index("CHECK", start)
    depth = 0
    end = body
    for index in range(ddl.index("(", body), len(ddl)):
        if ddl[index] == "(":
            depth += 1
        elif ddl[index] == ")":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    return " ".join(ddl[body:end].split())


def _the_vocabulary(db: Path) -> frozenset[str]:
    """The event types the store's own closed vocabulary names."""
    return frozenset(
        re.findall(r"'([a-z_]+)'", _the_constraint(db, "ck_events_type_is_closed_vocabulary"))
    )


def _write_an_abstention(db: Path) -> None:
    """Write the event a comment-less mentor loop writes."""
    connection = sqlite3.connect(db)
    try:
        connection.execute(
            "INSERT INTO events (seq, event_id, task_id, run_id, stage_id,"
            " operation_id, type, from_state, to_state, schema_version,"
            " occurred_at, document, payload)"
            " VALUES (1, 'ev-1', 'task-1', NULL, NULL, NULL, ?,"
            " NULL, NULL, 1, '2026-11-29T00:00:00Z', 'doc',"
            ' \'{"project_id": "p", "roles": ["r"], "missing": {}}\')',
            (ABSTENTION_TYPE,),
        )
        connection.commit()
    finally:
        connection.close()


# --------------------------------------------------------------------------- #
# The store refuses the type, and the refusal is the vocabulary's
# --------------------------------------------------------------------------- #


def test_a_store_at_0034_cannot_hold_the_abstention(
    tmp_path: Path,
    store_at_0034: Path,
) -> None:
    """**The gap, in one assertion: the write is refused.**

    A store stamped at ``0034`` refuses an event of type
    ``role_abstention_recorded``, and the refusal names the closed
    vocabulary rather than anything about the row.

    **Red by:** the store accepting the write (the constraint was widened
    without the migration), or the refusal naming something else (a
    different constraint fired first, so the witness would be measuring
    the wrong refusal).
    """
    db = _copy_of(store_at_0034, tmp_path / "store0034.db")

    with pytest.raises(sqlite3.IntegrityError) as caught:
        _write_an_abstention(db)

    assert "ck_events_type_is_closed_vocabulary" in str(caught.value), (
        f"the refusal did not name the closed vocabulary: {caught.value}"
    )


def test_the_store_at_0035_holds_what_the_store_at_0034_refuses(
    tmp_path: Path,
    store_at_0034: Path,
    store_at_0035: Path,
) -> None:
    """**The negative control: the same write, one revision later.**

    The refusal above is only about the *vocabulary* if the same write
    succeeds one revision later. A witness that watched only the refusal
    would pass against a store that refused everything.

    **Red by:** the write failing at ``0035`` (the vocabulary was widened
    for something else), or the store at ``0034`` accepting it (the two
    stores are the same store and the gap is not where it is said to be).
    """
    refused = _copy_of(store_at_0034, tmp_path / "store0034.db")
    accepted = _copy_of(store_at_0035, tmp_path / "store0035.db")

    with pytest.raises(sqlite3.IntegrityError):
        _write_an_abstention(refused)

    _write_an_abstention(accepted)
    connection = sqlite3.connect(accepted)
    try:
        rows = connection.execute(
            "SELECT type FROM events WHERE type = ?", (ABSTENTION_TYPE,)
        ).fetchall()
    finally:
        connection.close()
    assert rows == [(ABSTENTION_TYPE,)], rows


def test_the_abstention_is_the_whole_of_the_gap(
    tmp_path: Path,
    store_at_0034: Path,
    store_at_0035: Path,
) -> None:
    """**The gap is one event type, and the records may say so.**

    The tree's records say the vocabulary has "34 types now". If the two
    revisions differed by more than the abstention, that sentence would be
    wrong in a way nobody would notice -- and a store that could not hold
    two types is a different gap from one that cannot hold one.

    **Red by:** the two stores differing by anything else (a table, an
    index, a second event type).
    """
    before = _copy_of(store_at_0034, tmp_path / "store0034.db")
    after = _copy_of(store_at_0035, tmp_path / "store0035.db")

    added = _the_vocabulary(after) - _the_vocabulary(before)
    removed = _the_vocabulary(before) - _the_vocabulary(after)
    assert added == {ABSTENTION_TYPE}, f"the gap adds {sorted(added)}"
    assert removed == set(), f"the gap removes {sorted(removed)}"


def test_the_abstention_is_an_annotation_and_not_an_attempt(
    tmp_path: Path,
    store_at_0035: Path,
) -> None:
    """**The event is an annotation, and the store says so.**

    It must not name a Run, must not name an Operation, and must not carry
    a transition -- so it appears in the three "must not" sets and in none
    of the three "must" sets. A store that held the type without those
    constraints would let an abstention be read as work that was attempted,
    which is the one thing it must never be read as.

    **Red by:** a constraint dropping the abstention (the event could then
    name a run), or the abstention moving into a "must" set (the event
    could then carry a transition).
    """
    db = _copy_of(store_at_0035, tmp_path / "store0035.db")

    for name in ANNOTATION_CONSTRAINTS:
        constraint = _the_constraint(db, name)
        assert ABSTENTION_TYPE in constraint, (
            f"{name} does not name the abstention, so the store does not "
            "say the event is an annotation"
        )


def test_the_older_store_declares_thirty_three_types_and_not_thirty_four(
    tmp_path: Path,
    store_at_0034: Path,
    store_at_0035: Path,
) -> None:
    """**The number a record may quote about the older store.**

    The tree's records say the vocabulary has "34 types **now**" -- which
    is right, and is about the tree. The **older** store declares 33,
    because the abstention is the thirty-fourth. A record that says the
    older store declared 34 has counted the tree's own vocabulary and
    attributed it to the store, and the sentence is then self-defeating: it
    says the type is not among the types that include it.

    **Red by:** the count changing at ``0034`` (the gap is more than one
    type, and the record's "34" would be right about the older store for
    the wrong reason), or the two counts becoming equal (the gap has
    closed, and the whole premise of this file is gone).
    """
    before = _copy_of(store_at_0034, tmp_path / "store0034.db")
    after = _copy_of(store_at_0035, tmp_path / "store0035.db")

    assert len(_the_vocabulary(before)) == 33, (
        f"the store at 0034 declares {len(_the_vocabulary(before))} types, not 33"
    )
    assert len(_the_vocabulary(after)) == 34, (
        f"the store at 0035 declares {len(_the_vocabulary(after))} types, not 34"
    )


# --------------------------------------------------------------------------- #
# The product's own path fails on it, and the failure is the whole answer
# --------------------------------------------------------------------------- #


def test_the_mentor_loop_leaves_a_reader_at_0034_with_no_result(
    tmp_path: Path,
    store_at_0034: Path,
) -> None:
    """**The product's own path, on a store at ``0034``, gives nothing.**

    This is not a bare ``INSERT``: it is the tree's own mentor loop, over
    a chain that holds no comment, against a store stamped at ``0034``.
    **The caller gets an exception and no result** -- not a result whose
    abstention went unrecorded. The roles' abstentions are computed before
    the write, so the *values* exist; but the exception propagates and the
    caller never receives them, so a person at ``0034`` sees a failed run
    and a log that says nothing about why.

    **Why this matters beyond the schema.** The record's claim that "the
    result carries an ``abstentions`` mapping" is true of the tree's head.
    It is not observable on the older store, and a record that said the
    result survives a failed write would be false as shipped.

    **Red by:** the loop returning a result on a store at ``0034`` (the
    write is not fatal, and the older store is not the obstacle it is
    said to be), or the loop raising something other than the constraint
    (the witness would be measuring a different failure).
    """
    # **A store at 0034, a copy of the run's template, and a chain over it.**
    # The template is built to 0034 directly rather than downgraded from
    # 0035: a downgrade recreates three tables with a different constraint
    # set (see the template fixture's docstring), so it would not be the
    # store this file is about.
    from feedback_chain_fixtures import MOMENT, build_chain
    from store_support import db_path_for

    from labcairn.application.roles_run import (
        ModelCallPlan,
        RoleRunRequest,
        request_role_run,
        run_role_run,
    )
    from labcairn.roles.spec import FORBIDDEN_ACTIONS, define_role_spec
    from labcairn.security.capabilities import CapabilityId

    db = _copy_of(store_at_0034, db_path_for(tmp_path))

    from labcairn.db.repository import TaskStore
    from labcairn.db.session import create_db_engine, create_session_factory

    engine = create_db_engine(db)
    factory = create_session_factory(engine)
    session = factory()
    try:
        store = TaskStore(session)
        workspace_root = tmp_path / "workspace"
        workspace_root.mkdir()
        chain = build_chain(store, workspace_root)
        for role_id in ("trajectory", "guidance", "critique"):
            define_role_spec(
                chain.context,
                role_id=role_id,
                role_version=1,
                objective="Align the advisor's comments with the edits actually made.",
                input_schema="Input",
                output_schema="Output",
                allowed_capabilities=(CapabilityId.MODEL_REQUEST,),
                forbidden_actions=FORBIDDEN_ACTIONS,
                allowed_data_purposes=("guidance_review",),
                provider_routing_policy="single-provider-per-call",
                cost_budget=None,
                token_budget=4000,
                timeout_seconds=120,
                retry_policy="no-retry",
                fallback_policy="abstain",
                abstain_conditions=("material_under_two_comments",),
                escalation_conditions=("a_conflict_between_two_rules",),
                prompt_template_version=f"{role_id}-v1",
                model_config_ref="configs/model.json",
                now=MOMENT,
            )

        ticket = request_role_run(
            chain.context,
            RoleRunRequest(
                roles=("trajectory", "guidance"),
                project_id=chain.project_id,
                issue_key="iss-nowhere",
                version_ids=(chain.version_id, chain.second_version_id),
            ),
            plan=ModelCallPlan(
                provider="fake",
                model="scripted",
                root_id="source:0",
                resource_key="manuscript.docx",
                material_ref="materials/manuscript.docx",
                purpose="guidance_review",
                destination="api.model-provider.example",
                subject_ref="proj-1",
            ),
            expires_at=MOMENT.replace(year=2027),
            now=MOMENT,
        )

        with pytest.raises(Exception) as caught:
            run_role_run(chain.context, ticket, grants=(), at=MOMENT)

        assert "ck_events_type_is_closed_vocabulary" in str(caught.value), (
            f"the loop failed for a reason other than the vocabulary: {caught.value}"
        )

        # **And the log says nothing about why.** The store is unchanged:
        # the transaction rolled back, and no abstention was written.
        connection = sqlite3.connect(db)
        try:
            rows = connection.execute(
                "SELECT type FROM events WHERE type = ?", (ABSTENTION_TYPE,)
            ).fetchall()
        finally:
            connection.close()
        assert rows == [], f"the older store holds {rows}"
    finally:
        session.close()
        engine.dispose()


# --------------------------------------------------------------------------- #
# The records say which store they were measured against
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("relative", "claim", "venue"),
    VENUES,
    ids=lambda value: value.name if isinstance(value, Path) else value[:40],
)
def test_a_record_saying_the_log_holds_the_abstention_says_which_log(
    relative: Path, claim: str, venue: str
) -> None:
    """**A record that cites the abstention says where it was measured.**

    Every record that makes the claim *"the log holds a
    ``role_abstention_recorded``"* has to say, in the same document, **which
    store it was measured against** -- the copy, or the store the tests
    build. A record that names neither leaves a reader with the older store
    holding a claim about a log that does not hold it, and no way to tell
    whether the claim was ever true of the workspace itself.

    **Red by:** the claim being edited out of the record (so the record no
    longer cites the abstention at all -- which means the witness is
    watching nothing), or the record's binding phrase being removed while
    the claim stays -- which is the failure this file exists to catch.
    """
    text = relative.read_text(encoding="utf-8")

    assert claim in text, (
        f"{relative} no longer says {claim!r}, so this witness is watching "
        "nothing -- either the claim moved or the record changed"
    )
    assert venue in text, (
        f"{relative} says {claim!r} but no longer says {venue!r}, so it no "
        "longer names the store it was measured against: a reader holding a "
        "store at 0034 cannot tell whether the claim was measured on a copy "
        "or on the workspace"
    )


def test_the_records_never_claim_the_pilots_own_workspace_holds_the_abstention() -> None:
    """**No record may say the pilot's own workspace holds the abstention.**

    The pilot's own workspace is at ``0034`` and stays there; it holds no
    ``role_abstention_recorded``, and it cannot hold one. A record that
    said it did would be false about the owner's data, and the falsity
    would be invisible to every other check -- the tree's own tests all
    run against stores they build.

    **Red by:** a record claiming the workspace's own log holds the
    abstention.
    """
    offending: list[str] = []
    for record in sorted(Path("docs").rglob("*.md")):
        text = record.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            if ABSTENTION_TYPE not in line:
                continue
            if re.search(
                r"pilot'?s? own (workspace|ledger|store)[^\n]{0,80}"
                r"(holds?|carries?|records?)",
                line,
                re.IGNORECASE,
            ):
                offending.append(f"{record}:{number}: {line.strip()}")
    assert not offending, (
        f"a record says the pilot's own workspace holds the abstention, and it cannot: {offending}"
    )


def test_the_record_does_not_quote_the_trees_own_vocabulary_as_the_older_stores() -> None:
    """**The older store's count is 33, and a record may not say 34 of it.**

    The tree's records quote the vocabulary's size in two places: "34 types
    **now**", which is about the tree and is right, and the number the
    older store held, which is 33. A record that attributes the tree's
    count to the older store is wrong in the one way a reader with that
    store would catch: they would count 33 and find 34 written down.

    **The witness reads the count out of the record's own assertion**,
    rather than looking for a phrase: the record's correction section
    quotes the sentence it corrected, so a phrase would be ambiguous
    between the assertion and the quotation of it. **The assertion is the
    one that names the table**, and only the assertion may be matched.

    **Red by:** the assertion's count changing (the record is wrong again),
    or the assertion going missing (the witness would watch nothing).
    """
    record = Path("docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md")
    text = record.read_text(encoding="utf-8")

    found = OLDER_STORES_COUNT.findall(text)
    assert len(found) == 1, (
        f"{record} carries {len(found)} sentences saying how many types the "
        f"store at 0034 declared, so this witness is watching nothing"
    )
    assert found[0] == "33", (
        f"{record} says the store at 0034 declared {found[0]} types; it declared 33"
    )


# --------------------------------------------------------------------------- #
# The witnesses for the template itself
# --------------------------------------------------------------------------- #


def test_the_0034_template_is_built_once_and_copied_per_test(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """**The template's two counters, read by a witness.**

    Asking for the ``0034`` template twice must not build it twice, and
    asking for a copy must not hand out the template itself. A fixture that
    went back to building per test makes the first counter grow past one;
    handing out the template makes the second disagree with what a test
    can see in its own store.

    **Red by:** the template being rebuilt per test (the first counter
    grows), or the template being handed out (a test's store is the
    template's file, so its writes would land in the next test's).
    """
    global _0034_BUILDS, _0034_COPIES
    builds_before, copies_before = _0034_BUILDS, _0034_COPIES

    # The helper is this module's own, so the counters it moves are the
    # ones the fixture moves.
    first = _template(tmp_path_factory, "witness-0034", PREVIOUS_REVISION)
    second = _template(tmp_path_factory, "witness-0034", PREVIOUS_REVISION)
    assert second == first
    assert _0034_BUILDS - builds_before == 1, "asking for the template a second time built it again"

    handed = _copy_of(first, tmp_path_factory.getbasetemp() / "handed.db")
    assert handed != first, "the helper handed out the template itself, not a copy"

    # **A write into the handed copy is invisible to the next one.** The
    # row written is one the older store does accept -- an annotation type,
    # whose constraints place no run, stage or operation on it -- so the
    # write succeeds and the next copy, made from the template, does not
    # carry it. The type is found by trying, not by naming: a vocabulary
    # fact this witness should not have to know.
    accepted_types = _the_types_the_store_accepts(handed)
    assert accepted_types, (
        "no vocabulary type the older store accepts -- the isolation "
        "witness has nothing it can write"
    )
    accepted_type = accepted_types[0]

    # The write itself, kept this time.
    connection = sqlite3.connect(handed)
    try:
        connection.execute(
            "INSERT INTO events (seq, event_id, task_id, run_id, stage_id,"
            " operation_id, type, from_state, to_state, schema_version,"
            " occurred_at, document, payload)"
            " VALUES (1, 'ev-1', 'task-1', NULL, NULL, NULL, ?,"
            " NULL, NULL, 1, '2026-11-29T00:00:00Z', 'doc',"
            ' \'{"project_id": "p"}\')',
            (accepted_type,),
        )
        connection.commit()
    finally:
        connection.close()

    next_copy = _copy_of(first, tmp_path_factory.getbasetemp() / "next.db")
    connection = sqlite3.connect(next_copy)
    try:
        rows = connection.execute(
            "SELECT type FROM events WHERE type = ?", (accepted_type,)
        ).fetchall()
    finally:
        connection.close()
    assert rows == [], f"the write into one copy was visible in the next: {rows}"

    assert _0034_COPIES - copies_before == 2, "the two copies were not both copies of the template"


def _the_types_the_store_accepts(db: Path) -> list[str]:
    """The vocabulary types *db* accepts with no run, stage or operation.

    The isolation witness needs a row the older store does accept, so it
    tries each vocabulary type in turn on one connection, and rolls every
    write back: the store is left as it was.
    """
    accepted: list[str] = []
    connection = sqlite3.connect(db)
    try:
        for event_type in sorted(_the_vocabulary(db)):
            try:
                connection.execute(
                    "INSERT INTO events (seq, event_id, task_id, run_id,"
                    " stage_id, operation_id, type, from_state, to_state,"
                    " schema_version, occurred_at, document, payload)"
                    " VALUES (1, 'ev-1', 'task-1', NULL, NULL, NULL, ?,"
                    " NULL, NULL, 1, '2026-11-29T00:00:00Z', 'doc',"
                    ' \'{"project_id": "p"}\')',
                    (event_type,),
                )
            except sqlite3.IntegrityError:
                connection.rollback()
                continue
            connection.rollback()
            accepted.append(event_type)
    finally:
        connection.close()
    return accepted


def test_the_0034_template_is_a_store_at_0034(
    tmp_path: Path,
    store_at_0034: Path,
) -> None:
    """**The template is the store this file is about.**

    The witnesses above read the template's counters; this one reads the
    template itself. A template built to the wrong revision, or built by a
    path that is not the tree's own migrations, would hand out a store
    whose vocabulary the file's claims do not match -- and every other
    witness in this file would still pass, because they all read copies.

    **Red by:** the template's revision not being ``0034``, its vocabulary
    not being the 33 types the older store declares, or its ``events`` DDL
    differing from a store built directly to ``0034``.
    """
    db = store_at_0034

    assert db_migrations.current_revision(db) == PREVIOUS_REVISION, (
        f"the template is at {db_migrations.current_revision(db)}, not {PREVIOUS_REVISION}"
    )
    assert len(_the_vocabulary(db)) == 33, (
        f"the template declares {len(_the_vocabulary(db))} types, not 33"
    )

    # **And its DDL is a directly-built store's DDL.** A downgrade from
    # ``0035`` would pass the two assertions above and still not be the
    # store: it recreates three tables with a different constraint set.
    # The events table is identical on both paths, so the comparison is
    # made against a store built here, directly, at ``0034``.
    built = _store_at(PREVIOUS_REVISION, tmp_path / "witness-built.db")

    def _ddl(path: Path) -> str:
        connection = sqlite3.connect(path)
        try:
            row = connection.execute(EVENTS_DDL).fetchone()
        finally:
            connection.close()
        assert row is not None, "the store declares no events table"
        return str(row[0])

    assert _ddl(db) == _ddl(built), (
        "the template's events DDL differs from a store built directly at 0034"
    )
