"""The migration path: a fresh database builds, and a rerun is safe.

Two acceptance criteria live here. LC-P1-05 asks for "migration rerun and fresh
DB tests"; both directions are covered, plus the guard that makes them worth
anything — :func:`test_the_migrated_schema_matches_the_orm_models`, without
which a green "upgrade head" proves only that a file ran, not that the schema it
produced is the schema the application expects.

The self-containment test is deliberate. Alembic's autogenerate rendered the
custom ``UtcDateTime`` type into revision 0001 as an unimported reference to
``labcairn.db.models``, which would have made a frozen migration depend on
today's source. It is rewritten to ``sa.String()`` — the same DDL, since that is
the type's impl — and this test stops anyone putting the dependency back.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from alembic import command as alembic_command
from alembic.script import ScriptDirectory
from sqlalchemy import CheckConstraint, Table, UniqueConstraint, inspect, text
from store_support import (  # noqa: F401
    StoreEnv,
    db_path,
    db_path_for,
    frozen_clock,
    make_run,
    make_task,
    migrated_db,
)
from store_support import env as _shared_env

from conftest import migrated_database_from
from labcairn.db.base import Base
from labcairn.db.migrations import (
    ALEMBIC_INI,
    MIGRATIONS_DIR,
    alembic_config,
    current_revision,
    downgrade_to_base,
    head_revision,
    upgrade_to_head,
)
from labcairn.db.repository import TaskStore, count_events
from labcairn.db.session import create_db_engine
from labcairn.runtime.event import EventType

pytestmark = pytest.mark.integration

# pytest resolves a fixture by the parameter name in a test's signature, so the
# shared `env` fixture must be bound under that name here. Importing it directly
# and taking `env` as a parameter makes every signature below an F811
# redefinition; aliasing the import and rebinding it reads as a plain assignment.
env = _shared_env


# --------------------------------------------------------------------------- #
# The accounting that says which tests still migrate for real
# --------------------------------------------------------------------------- #

#: Every database this module handed out through the **copy** channel, keyed
#: by the target path a database was copied *to*. The gap stores below are
#: built by migrating to head and downgrading, which is a different
#: preparation from the migrated template -- so they get their own channel
#: rather than riding on ``databases_copied_from_template``, whose meaning is
#: "arrived by copying the session's migrated template".
_GAP_COPIED_STORES: dict[Path, None] = {}


def gap_stores_copied_from_template() -> set[Path]:
    """The target paths of every gap store handed out by
    :func:`gap_store_from_template` in this process.

    **Why this exists.** A copy of the gap template and a store rebuilt by
    migrating to head and downgrading are **byte-identical**, so no witness
    that looks at the store can tell the two apart. The registry is the
    accounting that can: a fixture re-pointed at a fresh build leaves the
    channel, and the witness below goes red. Same argument as the root
    conftest's ``databases_copied_from_template``, one channel per
    preparation.
    """
    return set(_GAP_COPIED_STORES)


@pytest.fixture(scope="session")
def gap_store_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A store at ``0034`` in WAL mode, built **once** for the whole session.

    **Why this exists.** Building one costs a full migration to head plus a
    downgrade plus 400 events written by hand -- measured in the seconds,
    and five of the gap tests below each paid it. The copy is **identical**
    to a fresh build of the same store: the store is a file, and copying a
    file is copying the store.

    **A test that is about the migration must still migrate.** This template
    is for tests that want a store *at 0034 with events in it*, not for
    tests that want to watch the store arrive there. The migration itself
    is still run for real by the twelve tests that are about it, and
    :data:`MIGRATIONS_RUN` is the witness that says so.
    """
    directory = tmp_path_factory.mktemp("gap-store-template")
    _gap_a_store_at_0034(directory)
    return directory / "wal-store.db"


@pytest.fixture()
def gap_store_from_template(gap_store_template: Path, tmp_path: Path) -> Path:
    """A gap store at ``0034``, copied from the session's template.

    Copies the template **file** into ``tmp_path``'s own directory, so the
    WAL sidecar family travels with it (the store is in WAL mode, and its
    sidecars are part of the store the next connection opens).
    """
    directory = tmp_path / "store"
    directory.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        source = Path(f"{gap_store_template}{suffix}")
        if source.exists():
            shutil.copy2(source, directory / f"wal-store.db{suffix}")
    _GAP_COPIED_STORES[directory / "wal-store.db"] = None
    return directory / "wal-store.db"


#: Every real ``upgrade_to_head`` this module has run, in order.
#:
#: **Why this exists.** Two tests in this file want a database *at head*
#: and nothing else, and they get it from the copy channel now. The
#: property that must not erode is the one the repository's rule states:
#: a test that is about the migration must still migrate. Twelve tests
#: here are about the migration, and a refactor that quietly turned any
#: of them into a copy would leave every schema assertion green -- a copy
#: of the migrated template and a fresh migration are byte-identical
#: schemas, so no schema witness can tell them apart. The count is the
#: accounting that can.
_MIGRATIONS_RUN: list[Path] = []


def _real_upgrade_to_head(db_path: str | Path) -> None:  # noqa: F811
    """``upgrade_to_head`` with the run recorded in :data:`_MIGRATIONS_RUN`.

    **The parameter keeps its name, and the lint rule is silenced on this
    line.** ``db_path`` is imported from ``store_support`` at the head of
    this file, so a parameter of that name is a redefinition ``ruff``
    reports. Renaming the parameter is not the fix: ``upgrade_to_head`` is
    rebound to this wrapper below, and ``mypy`` checks a callable assignment
    by parameter name as well as by type, so a renamed parameter fails the
    type gate instead. One line silenced, and the reason written here.
    """
    from labcairn.db.migrations import upgrade_to_head as _upgrade

    _upgrade(db_path)
    _MIGRATIONS_RUN.append(Path(db_path))


# Rebound at import time so every call below this line in this module goes
# through the recording wrapper. The imported name in the ``from ... import``
# list above is deliberately left alone: the wrapper is this module's, and
# rebinding the shared name would leak the accounting into other importers.
# **The redefinition is the design, so the lint rule that reports it is
# silenced here and only here.** A bare name that shadows an import is
# normally a mistake; this one is a wrapper the module's own tests call by
# the name they already used, and rewriting every call site to a second name
# would make the accounting harder to audit than the lint finding is to read.
upgrade_to_head = _real_upgrade_to_head  # noqa: F811

#: The eight tables LC-P1-05 names. Spelled out rather than derived from the
#: metadata: a test that derives its expectations from the code it is checking
#: cannot fail when the code drifts.
EXPECTED_TABLES = frozenset(
    {
        "tasks",
        "runs",
        "stages",
        "events",
        "operations",
        "approvals",
        "checkpoints",
        "artifacts",
        # ADR-0009 / LC-P1-08. `sources` persists the material a report
        # cites; `source_texts` holds extracted text keyed by content hash,
        # extraction version and locator. The store held outputs and nothing
        # held inputs until this revision.
        "sources",
        "source_texts",
        "source_problems",
        # LC-P1-09 / ADR-0004. The ledger is the first thing in this schema
        # that must answer a question about absence: C1-C3 need somewhere to
        # resolve an anchor and re-read a value.
        "evidence_records",
        "evidence_anchors",
        "verification_records",
        # LC-P1-09 T05a. `evidence_anchors` above records *which* anchors a
        # record cites; this is what an anchor *is*, and without it C1 cannot
        # turn the `anchor_ids` a record carries into a locator.
        "source_anchors",
        # The FTS5 index, and the only table in this schema deliberately
        # absent from ``Base.metadata``. It is listed here rather than derived
        # from the metadata precisely because it is not there -- a test that
        # read its expectations from the ORM could not notice its absence, and
        # an index that quietly did not get created reads as a database with
        # nothing to find.
        "evidence_fts",
        # LC-P2-08. The mentor-trajectory line's first tables: the
        # manuscript a body of material belongs to, the versions of it, and
        # the directed edges between those versions. The edges are separate
        # because the process **branches** -- a student sent two different
        # revised drafts -- and a column on the version could hold only one
        # parent.
        "paper_projects",
        "paper_versions",
        "version_edges",
        # LC-P2-09 T00. The record of a refusal. The other two outcomes
        # leave their own mark on the graph -- an acceptance is the edge
        # with an acceptor, a correction is a second edge -- and a rejection
        # left nothing, so a proposal that was looked at and turned down was
        # indistinguishable from a proposal nobody had looked at.
        "version_edge_rejections",
        # LC-P2-06. The consent machinery. `access_grants` holds only
        # grants -- there is no row shape that means "denied", because
        # ADR-0015 D2 says the permission is denied by *absence*. And
        # `derived_copies` records the grant a copy was made under, so a
        # withdrawal can reach the copies that depended on it.
        "access_grants",
        "derived_copies",
        # LC-P2-09. The feedback chain: a comment found in a manuscript, the
        # change made in answer to it, the judgement that the change
        # answered the comment, and a later assessment of the issue. Four
        # tables because a comment, an edit, a response and an assessment
        # have different owners and different failure modes -- and one
        # comment may be answered by three edits, so a single wide table
        # would have to answer "how many comments does this edit answer?"
        # with a list, and a list is a place where a link can be lost
        # without anything failing.
        "feedback_events",
        "edit_actions",
        "response_links",
        "followup_assessments",
        "guidance_rules",
        "guidance_rule_sources",
        "guidance_rule_counterexamples",
        # LC-P2-11's next piece. The checks that decide the rules -- the
        # questions a reader can run against a manuscript and answer yes or
        # no -- and the binding that says which check decides which rule.
        # The binding names the rule's *version*, because a rule is a
        # versioned row and a new statement is a new version, so the check
        # that decides one version's words is not the check that decides
        # the next one's.
        "guidance_checks",
        "guidance_rule_checks",
        "agent_role_specs",
        # ADR-0014 D8. The third of that ADR's four tables, and the first
        # one that ever had a writer: one row per tracked change a
        # Word document records, with its text, its address and its
        # author. The reader has produced this object since LC-P2-07 and
        # nothing stored it, so a marked-up manuscript was a file the
        # archive could cite but could not describe.
        "revision_events",
        # LC-P2-09. The reply: one party's answer to another's objection,
        # read out of a response document. **It is not the mentor's
        # exchange** -- a reviewer's objection and the authors' answer
        # are the paper's own review history -- and it holds no state, no
        # decider and no evidence, because a reply is a record of what was
        # said and not a verdict on anything.
        "replies",
        # LC-P2-13. The judgement over that record: did the authors'
        # answer settle the reviewer's point. **The verdict is a row of
        # its own, never a column on the reply** -- a record of what was
        # said must not be readable as a ruling -- and a settled
        # settlement names the claim terms the operation found in the
        # manuscript's accepted text and the place in the manuscript they
        # live at, or says unknown that the change could not be placed.
        "reply_settlements",
        # LC-P2-17. The scholarly identifiers: the shelf a record cites a
        # DOI or an arXiv id from, with who supplied it and whether anyone
        # resolved it, and the join that lets an evidence record carry
        # one. Resolution is a state, not a failure -- ``not_attempted``
        # is what a resolution request records in a build that cannot
        # consent an outbound lookup.
        "identifier_records",
        "evidence_identifiers",
        # LC-P1-06's G2 debt, paid after the fact. The artifact ledger has
        # re-hashed every read since LC-P1-07, but it kept the entries in the
        # process that made them; this table is where they live now. There is
        # no UNIQUE on `stage` -- a re-run appends a second row, and the
        # current view is the latest entry per stage.
        "artifact_ledger_entries",
        # Phase 4 (LC-P4-CAP). The model's proposal and the reviewer's
        # verdict, keyed by the opinion each answers. Two tables, never one:
        # ADR-0016's rule that a suggestion and its decision are separate
        # records is made durable here -- reading one must not read as the
        # other. The apply step reads the approved set from these rows.
        "review_suggestions",
        "review_decisions",
        # Phase 4 (P4-MS). The multi-source index's first slice: the paper's
        # revision trajectory, one row per indexed entry with the provenance
        # §8.2 requires, and the FTS5 index over the entries' digests. The
        # FTS table is the second deliberately-ORM-less table here, after
        # ``evidence_fts``, for the same reason it is listed by hand.
        "trajectory_index_rows",
        "trajectory_fts",
        # Phase 4 (P4-CAP, real-model loop). One row per loop run: the
        # budget's own account -- mode, model id, counts, the stop that
        # fired -- without which a ceiling would bound an unrecorded spend.
        "model_suggestion_runs",
        # Phase 4 (P4-MS), second source. A deck's objects -- titles, body
        # text, speaker notes, table rows and picture names -- one row per
        # indexed object with the provenance §8.3 requires, and the FTS5
        # index over the objects' text. Listed by hand for the same reason
        # the two FTS tables above are.
        "ppt_index_rows",
        "ppt_fts",
        # P4-MS third source (§8.4): the meeting-text index -- one row per
        # transcript entry or organised paragraph with the provenance §8.3
        # requires (record index, container timestamp when it has one,
        # fingerprint), and the FTS5 index over the records' text. Listed
        # by hand for the same reason the deck index's two tables are.
        "meeting_index_rows",
        "meeting_fts",
        # Phase 4 (P4-PILOT §9.4). The real trial's in-system issue record:
        # one row per problem, naming what it happened to (task, version,
        # opinion), where it happened (the operation step), what the user
        # saw, how long it took and how often it was retried, under the two
        # closed vocabularies -- severity (blocker/serious/minor/suggestion)
        # and type (function/interface/performance/model/documentation). The
        # unified feedback form records the subjective experience; this
        # table is the system-side record the form's line points at.
        "pilot_issues",
        # ADR-0002 §Contracts. The capability probe's record: one row per
        # ``(endpoint, model, protocol)``, carrying the outcome of each
        # capability, the one-liner that explains it, the capabilities a
        # request was issued for, and when the probe ran. Without it a probe
        # result was a thing a document could record and the product could
        # not -- ``doctor`` reported every capability as unverified however
        # many times the endpoint had actually been asked.
        "probe_records",
        # The home workbench's conversation pair (revision 0039). A
        # conversation is an address bound to a paper project; its turns are
        # separate rows, so the thread list carries ids and counts and no
        # prose. The prose lives in the workspace's store, never in a record
        # committed to the repository.
        "conversations",
        "conversation_messages",
        # Phase 5.3's registry choice (revision 0042): each conversation
        # registers every distinct model it used once, so a thread that
        # switched models can name them without one row per turn.
        "conversation_model_registrations",
        # Phase 5 (workstream 5.1). The account system: an organization, an
        # account, the membership that joins them, an invite and its
        # redemptions, a verification code and a session. Seven tables and
        # no column on an existing one: a task keeps its own owner string,
        # because folding accounts into task ownership is a later decision.
        "organizations",
        "accounts",
        "organization_members",
        "invite_codes",
        "invite_redemptions",
        "verification_codes",
        "account_sessions",
        # Phase 5 (workstream 5.4). The Skills library: a skill, the three
        # tables of style counts that are its summary, the provenance rows
        # that name the chain rows those counts came from, and the selection
        # a round holds. Six tables and no column on an existing one: a
        # round's selection is a row of its own, so a round's listing gained
        # a field rather than the version gaining a column.
        "skills",
        "skill_edit_kinds",
        "skill_phrasing_moves",
        "skill_decision_patterns",
        "skill_sources",
        "round_skill_selections",
        # The multi-project home (revision 0043). A workspace is a row and a
        # directory inside the organization's store; the project's
        # ``workspace_id`` became a key into it, with ``ON DELETE RESTRICT``.
        "workspaces",
        # The curation runbook's O2 (revision 0044): the mentor's consent,
        # which the distillation checks before it reads a chain.
        "skill_consents",
    }
)


def _tables(db: Path) -> set[str]:
    """The tables this project declares, excluding SQLite's own bookkeeping.

    ``PRAGMA table_list`` rather than ``sqlite_master``, because an FTS5
    virtual table registers **six** rows in ``sqlite_master`` -- the table
    itself plus five shadow tables (``_data``, ``_idx``, ``_content``,
    ``_docsize``, ``_config``). Listing them as expected tables would assert
    SQLite's internal layout, which is not this project's to promise and not
    guaranteed across versions.

    They are filtered by *kind*, not by name: ``table_list`` classifies each
    row as ``table``, ``virtual`` or ``shadow``, and only ``shadow`` is dropped.
    Filtering on a name prefix would be the tempting shortcut and would hide a
    real table that happened to share it.

    ``sqlite_`` names go for a different reason: ``table_list`` reports
    ``sqlite_schema`` and ``sqlite_temp_schema``, which the ``sqlite_master``
    query this replaced did not return at all. ``sqlite_`` is SQLite's reserved
    prefix, so excluding it by prefix is the rule rather than a guess.
    """
    with sqlite3.connect(str(db)) as connection:
        return {
            row[1]
            for row in connection.execute("PRAGMA table_list")
            if row[2] in ("table", "virtual") and not row[1].startswith("sqlite_")
        } - {"alembic_version"}


# --------------------------------------------------------------------------- #
# fresh database
# --------------------------------------------------------------------------- #


def test_a_fresh_database_builds_every_table(tmp_path: Path) -> None:
    """``upgrade head`` on a path that does not exist creates the whole schema."""
    target = tmp_path / "brand_new.db"
    assert not target.exists()

    assert current_revision(target) is None, "an absent file must report no revision"

    upgrade_to_head(target)

    assert target.exists()
    assert current_revision(target) == head_revision()
    assert _tables(target) == EXPECTED_TABLES


def test_a_fresh_database_is_usable_immediately(
    migrated_database_template: Path, tmp_path: Path
) -> None:
    """No separate "seed" step: the migrated database takes a write at once.

    This test is about the store's usability, not about the migration -- the
    database it wants is one *at head*, and it arrives by the copy channel
    (see :data:`MIGRATIONS_RUN` for the tests that are about the migration
    itself and still run it for real).
    """
    from labcairn.db.session import create_session_factory

    target = migrated_database_from(migrated_database_template, tmp_path / "usable.db")
    engine = create_db_engine(target)
    try:
        session = create_session_factory(engine)()
        task = make_task()
        store = TaskStore(session)
        store.create_task(task)
        assert count_events(session, task.task_id) == 1
    finally:
        session.close()
        engine.dispose()


# --------------------------------------------------------------------------- #
# rerun on an existing database
# --------------------------------------------------------------------------- #


def test_rerunning_the_migration_is_a_no_op(tmp_path: Path) -> None:
    """Second and third ``upgrade head`` change nothing and lose nothing.

    This is the rerun criterion. Alembic compares ``alembic_version`` against the
    revision tree and finds nothing to apply; the assertion that the *data*
    survives is what separates "idempotent" from "quietly rebuilt".
    """
    target = tmp_path / "rerun.db"
    upgrade_to_head(target)

    from labcairn.db.session import create_session_factory

    engine = create_db_engine(target)
    session = create_session_factory(engine)()
    store = TaskStore(session)
    task = make_task()
    store.create_task(task)
    session.close()
    engine.dispose()

    for attempt in (2, 3):
        upgrade_to_head(target)
        assert current_revision(target) == head_revision(), f"rerun {attempt} moved the revision"

    engine = create_db_engine(target)
    session = create_session_factory(engine)()
    try:
        assert count_events(session, task.task_id) == 1, "a rerun lost committed data"
        assert _tables(target) == EXPECTED_TABLES
    finally:
        session.close()
        engine.dispose()


def test_downgrade_then_upgrade_rebuilds_the_same_schema(tmp_path: Path) -> None:
    """The full cycle works, so a bad revision is recoverable rather than terminal."""
    target = tmp_path / "cycle.db"
    upgrade_to_head(target)
    assert _tables(target) == EXPECTED_TABLES

    downgrade_to_base(target)
    assert current_revision(target) is None
    assert _tables(target) == set()

    upgrade_to_head(target)
    assert _tables(target) == EXPECTED_TABLES
    assert current_revision(target) == head_revision()


def test_the_repository_refuses_to_operate_on_an_unmigrated_database(tmp_path: Path) -> None:
    """Writing to an unmigrated file fails loudly instead of creating a half schema.

    ``create_all`` would quietly build the current models in a file that has no
    revision recorded, leaving a database no later migration could reason about.
    The store never calls it, so the failure has to arrive as an error.
    """
    from labcairn.db.session import create_session_factory

    target = tmp_path / "unmigrated.db"
    engine = create_db_engine(target)
    session = create_session_factory(engine)()
    try:
        store = TaskStore(session)
        with pytest.raises(Exception, match="no such table"):
            store.create_task(make_task())
    finally:
        session.rollback()
        session.close()
        engine.dispose()


# --------------------------------------------------------------------------- #
# drift guards
# --------------------------------------------------------------------------- #


def test_the_migrated_schema_matches_the_orm_models(tmp_path: Path) -> None:
    """The migration and the models describe the same schema.

    Without this, editing ``models.py`` and forgetting the migration leaves the
    application querying columns that do not exist, and every migration test
    still passes because the migration ran perfectly.

    Comparing column *names* alone was not enough, and this test was widened
    because review found real drift it could not see: revision 0003 rendered
    two ``UtcDateTime`` columns as ``sa.Text`` where the models use
    ``sa.String``. SQLite treats both identically, so nothing failed, and the
    guard that exists precisely for "a migration reported success and changed
    something else" reported nothing. Types, nullability, unique constraints
    and CHECK constraint bodies are all compared now.
    """
    target = tmp_path / "drift.db"
    upgrade_to_head(target)
    engine = create_db_engine(target)
    try:
        inspector = inspect(engine)
        for name, table in Base.metadata.tables.items():
            assert inspector.has_table(name), f"migration is missing table {name}"

            migrated = {c["name"]: c for c in inspector.get_columns(name)}
            modelled = {c.name: c for c in table.columns}
            assert set(migrated) == set(modelled), (
                f"table {name}: migration has {sorted(set(migrated) - set(modelled))} extra "
                f"and {sorted(set(modelled) - set(migrated))} missing relative to the models"
            )

            for column_name, column in modelled.items():
                seen = migrated[column_name]
                assert bool(seen["nullable"]) == bool(column.nullable), (
                    f"{name}.{column_name}: migration nullable={seen['nullable']}, "
                    f"models nullable={column.nullable}"
                )
                # The impl, not the declared type: UtcDateTime renders as
                # String, which is what a frozen migration is required to use.
                wanted = column.type.compile(dialect=engine.dialect)
                assert seen["type"].compile(dialect=engine.dialect) == wanted, (
                    f"{name}.{column_name}: migration has {seen['type']!r}, "
                    f"models compile to {wanted!r}"
                )

            assert _unique_sets(inspector, name) == _unique_sets_from_models(table), (
                f"table {name}: unique constraints differ between migration and models"
            )
            assert _check_sets(inspector, name) == _check_sets_from_models(table), (
                f"table {name}: CHECK constraints differ between migration and models"
            )
    finally:
        engine.dispose()


def _unique_sets(inspector: Any, table: str) -> set[tuple[str, ...]]:
    return {
        tuple(sorted(c["column_names"] or ())) for c in inspector.get_unique_constraints(table)
    } | {tuple(sorted(c["column_names"])) for c in inspector.get_indexes(table) if c.get("unique")}


def _unique_sets_from_models(table: Table) -> set[tuple[str, ...]]:
    found = {
        tuple(sorted(c.name for c in constraint.columns))
        for constraint in table.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    return {key for key in found if key}


def _check_sets(inspector: Any, table: str) -> set[str]:
    """Normalised CHECK bodies: whitespace collapsed, so a reformat is not drift."""
    return {norm(c.get("sqltext")) for c in inspector.get_check_constraints(table)}


def _check_sets_from_models(table: Table) -> set[str]:
    # ``sqltext`` is a TextClause at schema level, not a str.
    return {
        norm(c.sqltext.text) if hasattr(c.sqltext, "text") else norm(c.sqltext)
        for c in table.constraints
        if isinstance(c, CheckConstraint)
    }


def norm(text: str | None) -> str:
    return " ".join((text or "").split())


def test_the_migration_does_not_import_labcairn() -> None:
    """Revision 0001 is a frozen historical record, not a view of current code."""
    sources = sorted(MIGRATIONS_DIR.glob("versions/*.py"))
    assert sources, "no migration files found"
    for path in sources:
        source = path.read_text(encoding="utf-8")
        assert "import labcairn" not in source, (
            f"{path.name} imports labcairn.db; a frozen migration must not depend on "
            "the live package, whose types may change after this revision was written"
        )
        # Matched with the call parentheses so the explanatory comment above the
        # revision identifiers — which names the type it replaced — does not
        # trip the check it exists to justify.
        assert "UtcDateTime()" not in source, (
            f"{path.name} uses UtcDateTime(); render the underlying sa.String() instead"
        )


def test_the_head_revision_is_the_one_the_tests_expect() -> None:
    """Anchored rather than assumed.

    A future revision legitimately changes the head; a test that hard-codes
    ``0001`` would then fail for the wrong reason. What is asserted is that the
    head is a single, named, non-empty revision — the value a deployment would
    report — and that revision 0001 is still an ancestor of it.
    """
    head = head_revision()
    assert head, "the head revision must be named"
    scripts = ScriptDirectory(str(MIGRATIONS_DIR))
    revisions = {r.revision for r in scripts.walk_revisions()}
    assert head in revisions, f"head {head} is not among {sorted(revisions)}"
    # 0001 stays an ancestor: the original schema must remain reachable, or a
    # database built under it could not be migrated forward.
    ancestors = {r.revision for r in scripts.iterate_revisions(head, "base")}
    assert "0001" in ancestors, f"0001 is no longer reachable from head {head}"
    assert ALEMBIC_INI.is_file()


def test_migration_files_are_discovered_by_alembic() -> None:
    """``env.py``'s script_location actually resolves to the versions directory."""
    scripts = ScriptDirectory(str(MIGRATIONS_DIR))
    assert scripts.get_current_head() == head_revision()
    # A count of one was true when there was a single revision; what matters is
    # that every file on disk is reachable from head, so a migration that was
    # written and never wired into the chain is caught.
    versions = MIGRATIONS_DIR / "versions"
    on_disk = {p.stem.split("_", 1)[0] for p in versions.glob("*.py")} - {"__init__"}
    reachable = {r.revision for r in scripts.walk_revisions()}
    assert on_disk == reachable, f"on disk {sorted(on_disk)} vs reachable {sorted(reachable)}"


def test_the_chain_has_exactly_one_head() -> None:
    """One head, no branching.

    **A second ``down_revision`` pointing at an existing revision forks the
    chain**, and alembic then refuses to say what "head" means. That failure
    is not a red test: it is a refused upgrade on a machine that deploys,
    which is the worst place to discover it.

    **The tip's parent is a real revision and is not the tip.** A revision
    that names a parent that does not exist, or names itself, is caught
    here rather than by the first deployment that tries to build it.

    The numbers are not hard-coded: a future revision legitimately changes
    the head, and this test is about the shape of the chain rather than
    about which revision is currently at the top of it.
    """
    scripts = ScriptDirectory(str(MIGRATIONS_DIR))
    heads = scripts.get_heads()
    assert len(heads) == 1, f"the chain has {len(heads)} heads: {sorted(heads)}"

    head = scripts.get_revision(heads[0])
    assert head.down_revision is not None, "the tip of the chain must have a parent"
    assert head.down_revision != head.revision, "a revision cannot be its own parent"
    reachable = {r.revision for r in scripts.walk_revisions()}
    assert head.down_revision in reachable, (
        f"the tip's parent {head.down_revision} is not among {sorted(reachable)}"
    )


def test_the_schema_records_its_owner_scope(env: StoreEnv) -> None:
    """``tasks.owner_id`` is NOT NULL: Phase 1's single-user scope is structural."""
    session = env.session
    columns = {c["name"]: c for c in inspect(session.get_bind()).get_columns("tasks")}
    assert columns["owner_id"]["nullable"] is False


def test_the_events_table_declares_deferred_foreign_keys(env: StoreEnv) -> None:
    """The deferral that lets events precede their state rows is in the schema.

    Asserted from ``sqlite_master`` rather than from the ORM, so it verifies the
    migration carried the property across rather than that the model asked for it.
    """
    session = env.session
    ddl: str = session.execute(
        text("SELECT sql FROM sqlite_master WHERE name = 'events' AND type = 'table'")
    ).scalar_one()
    assert ddl.count("DEFERRABLE INITIALLY DEFERRED") == 4
    assert "AUTOINCREMENT" in ddl


def test_an_annotation_event_commits_without_a_run(env: StoreEnv) -> None:
    """End-to-end through the store: an annotation needs no Run row at all."""
    from labcairn.runtime.event import EventTransition

    session = env.session
    store = env.store()
    task = make_task()
    store.create_task(task)
    run = make_run(task.task_id)
    with store.unit(task.task_id) as work:
        work.put_run(run)
        work.emit(
            EventType.RUN_STARTED,
            run_id=run.run_id,
            transition=EventTransition(from_state="pending", to_state="running"),
        )
    # artifact_recorded is an annotation: no run_id, no transition, no state row.
    with store.unit(task.task_id) as work:
        work.emit(EventType.ARTIFACT_RECORDED)

    runs: int = session.execute(text("SELECT COUNT(*) FROM runs")).scalar_one()
    assert runs == 1
    null_runs: int = session.execute(
        text("SELECT COUNT(*) FROM events WHERE type = 'artifact_recorded' AND run_id IS NULL")
    ).scalar_one()
    assert null_runs == 1


# --------------------------------------------------------------------------- #
# LC-P2-27  the anchor that covers no text: the placeholder the old shape
#           forced onto every unknown row is cleaned on the way through,
#           and a position row downgrades to what it was called before
# --------------------------------------------------------------------------- #


#: The columns of ``feedback_events``, in the order the legacy rows below
#: are spelled and read back. Spelled out rather than derived: a row the
#: migration moved is read with nothing between it and the file.
_LEGACY_COLUMNS = (
    "feedback_id",
    "project_id",
    "version_id",
    "comment_locator",
    "anchor_paragraph",
    "anchor_start",
    "anchor_end",
    "anchor_status",
    "anchor_reason",
    "anchor_text",
    "anchor_text_sha256",
    "comment_text",
    "comment_text_sha256",
    "author",
    "author_unknown_reason",
    "commented_at",
    "date_unknown_reason",
    "grade",
    "issue_key",
    "created_at",
)


def _legacy_feedback_row(feedback_id: str, *, status: str, reason: str | None) -> dict[str, object]:
    """One feedback row in the shape revision 0022 demands.

    A resolved row with real text, or the shape every unknown row was
    forced into: no anchored words, and the digest of the empty string
    standing as the integrity value of a text that is not there.
    """
    text_of = "" if status == "unknown" else "The"
    digest_of = hashlib.sha256(text_of.encode()).hexdigest()
    return {
        "feedback_id": feedback_id,
        "project_id": "proj-1",
        "version_id": "ver-1",
        "comment_locator": '{"locator_kind": "docx"}',
        "anchor_paragraph": 0,
        "anchor_start": 3 if status == "resolved" else None,
        "anchor_end": 6 if status == "resolved" else None,
        "anchor_status": status,
        "anchor_reason": reason,
        "anchor_text": text_of,
        "anchor_text_sha256": digest_of,
        "comment_text": "Define the parameter.",
        "comment_text_sha256": hashlib.sha256(b"Define the parameter.").hexdigest(),
        "author": "Prof. Lin",
        "author_unknown_reason": None,
        "commented_at": "2026-03-02T09:30:00+00:00",
        "date_unknown_reason": None,
        "grade": "observed",
        "issue_key": None,
        "created_at": "2026-03-02T09:30:00+00:00",
    }


def _sqlite_feedback_row(db: Path, feedback_id: str) -> tuple[object, ...] | None:
    """One row read straight back, in the order the columns are listed."""
    conn = sqlite3.connect(db)
    try:
        columns = ", ".join(_LEGACY_COLUMNS)
        row: tuple[object, ...] | None = conn.execute(
            f"SELECT {columns} FROM feedback_events WHERE feedback_id = ?", (feedback_id,)
        ).fetchone()
        return row
    finally:
        conn.close()


def _sqlite_write_row(db: Path, row: dict[str, object]) -> None:
    """One row written straight in, past the foreign keys.

    The row under test is the row the checks refuse or keep, not the
    foreign keys -- and the store the pilot has carries rows whose
    project and version the schema alone cannot vouch for.
    """
    conn = sqlite3.connect(db)
    try:
        conn.execute("PRAGMA foreign_keys=OFF")
        placeholders = ", ".join("?" for _ in _LEGACY_COLUMNS)
        columns = ", ".join(_LEGACY_COLUMNS)
        conn.execute(
            f"INSERT INTO feedback_events ({columns}) VALUES ({placeholders})",
            tuple(row.values()),
        )
        conn.commit()
    finally:
        conn.close()


def test_a_store_with_legacy_unknown_rows_upgrades_and_loses_nothing(tmp_path: Path) -> None:
    """The placeholder the old shape forced is cleaned; nothing else moves.

    A store recorded before the third anchor status carries unknown rows
    whose anchored text is the empty string and whose digest is the digest
    of the empty string -- values the old checks demanded, not facts the
    reader saw. The upgrade writes ``NULL`` over those two columns and
    **leaves every other column of every row exactly as it was**, resolved
    rows included. It is the data move that makes the new shape check
    installable, in the shape revision 0012's backfill took.

    **What breaks it:** a cleaning that touches more than the two columns,
    one that skips the rows -- the new check then fails to install on a
    store that carries the placeholder -- or one that rewrites the row's
    status, which is the store's data correction to decide, not a schema
    revision's.
    """
    path = db_path_for(tmp_path)
    alembic_command.upgrade(alembic_config(path), "0022")

    legacy_ids = (
        "fb-legacy-unknown",
        "fb-legacy-plain-unknown",
        "fb-legacy-resolved",
    )
    for feedback_id, status, reason in (
        (
            "fb-legacy-unknown",
            "unknown",
            "the comment's range is a position, not a passage of text",
        ),
        ("fb-legacy-plain-unknown", "unknown", "the comment carries no range markers"),
        ("fb-legacy-resolved", "resolved", None),
    ):
        _sqlite_write_row(path, _legacy_feedback_row(feedback_id, status=status, reason=reason))
    before = {fid: _sqlite_feedback_row(path, fid) for fid in legacy_ids}

    upgrade_to_head(path)

    text_ix = _LEGACY_COLUMNS.index("anchor_text")
    digest_ix = _LEGACY_COLUMNS.index("anchor_text_sha256")

    # The placeholder is gone, and only the placeholder.
    for fid in ("fb-legacy-unknown", "fb-legacy-plain-unknown"):
        after = _sqlite_feedback_row(path, fid)
        assert after is not None
        assert after[text_ix] is None and after[digest_ix] is None, (
            "the forced empty string and its digest are cleaned to NULL"
        )
        # Every other column of the row is exactly what went in.
        before_row = before[fid]
        assert before_row is not None
        expected = list(before_row)
        expected[text_ix] = None
        expected[digest_ix] = None
        assert list(after) == expected, (
            f"row {fid!r} moved no column but the two the cleaning names"
        )
    resolved = _sqlite_feedback_row(path, "fb-legacy-resolved")
    assert resolved is not None
    assert resolved[text_ix] == "The"
    assert resolved[digest_ix] == hashlib.sha256(b"The").hexdigest(), (
        "a resolved row's text and digest are untouched"
    )
    before_resolved = before["fb-legacy-resolved"]
    assert before_resolved is not None
    assert list(resolved) == list(before_resolved)


def test_a_position_row_downgrades_to_what_it_was_called_before(tmp_path: Path) -> None:
    """Downgrading calls a position what the two-word vocabulary called it.

    A ``position`` row cannot survive a downgrade to 0022 -- the two-word
    vocabulary has no word for it -- so the downgrade writes back the
    status and the reason the reader used before the third word existed,
    and the placeholder the old shape demands goes back onto the row with
    it. Upgrading again cleans it away. **The row's content survives the
    round trip; only its spelling changes.**
    """
    path = db_path_for(tmp_path)
    upgrade_to_head(path)

    position_row = _legacy_feedback_row("fb-position-roundtrip", status="resolved", reason=None)
    position_row.update(
        {
            "anchor_status": "position",
            "anchor_reason": None,
            "anchor_start": 9,
            "anchor_end": 9,
            "anchor_text": None,
            "anchor_text_sha256": None,
        }
    )
    _sqlite_write_row(path, position_row)

    alembic_command.downgrade(alembic_config(path), "0022")

    status_ix = _LEGACY_COLUMNS.index("anchor_status")
    reason_ix = _LEGACY_COLUMNS.index("anchor_reason")
    text_ix = _LEGACY_COLUMNS.index("anchor_text")
    digest_ix = _LEGACY_COLUMNS.index("anchor_text_sha256")
    downgraded = _sqlite_feedback_row(path, "fb-position-roundtrip")
    assert downgraded is not None
    assert downgraded[status_ix] == "unknown"
    assert downgraded[reason_ix] == "the comment's range is a position, not a passage of text", (
        "the reason the reader used before the third word existed is written back"
    )
    assert downgraded[text_ix] == "" and downgraded[digest_ix] == hashlib.sha256(b"").hexdigest(), (
        "the shape 0022 demands is restored"
    )

    alembic_command.upgrade(alembic_config(path), "head")
    upgraded = _sqlite_feedback_row(path, "fb-position-roundtrip")
    assert upgraded is not None
    assert upgraded[text_ix] is None and upgraded[digest_ix] is None, (
        "the upgrade cleans the placeholder it finds"
    )
    # The offset does not survive the downgrade, and the upgrade does not
    # re-derive it: a store at 0022 has nowhere to keep a placed
    # position's offset, and re-casting the row as a position again is
    # the data correction's work, not a schema revision's. The row comes
    # back as what the two-word vocabulary called it, cleaned.
    assert upgraded[status_ix] == "unknown"
    assert upgraded[_LEGACY_COLUMNS.index("anchor_start")] is None
    assert upgraded[_LEGACY_COLUMNS.index("anchor_end")] is None


# ---------------------------------------------------------------------------
# The event vocabulary a store that predates it must still be able to reach
# ---------------------------------------------------------------------------


def _insert_a_denied_event(path: Path, event_id: str) -> None:
    """Write one ``operation_denied`` event the way a raw writer would.

    The foreign keys are deferred and SQLite does not check them unless it is
    asked to, so the row only has to satisfy the table's CHECK constraints --
    which is exactly what the vocabulary is.
    """
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, "
            "operation_id, type, from_state, to_state, schema_version, "
            "occurred_at, document, payload) "
            "VALUES (1, ?, 'task-1', 'run-1', 'stage-1', 'op-1', "
            "'operation_denied', 'intent', 'denied', 1, '2026-11-25T00:00:00Z', "
            "'{}', '{}')",
            (event_id,),
        )
        connection.commit()
    finally:
        connection.close()


def test_a_store_built_before_the_new_event_type_reaches_it_after_the_upgrade(
    tmp_path: Path,
) -> None:
    """The vocabulary has to reach a store that was built before it carried it.

    Revision 0001 was amended to carry ``operation_denied``, on the ground
    that the product never migrates an existing workspace. That ground does
    not hold for every store: alembic's upgrade path exists, the repository
    witnesses it, and the 0.1.0 installer has been in users' hands since
    2026-11-24. A store built before the amendment keeps the constraints it
    was built with, because alembic does not run the first migration again.

    So revision 0032 rebuilds the table for those stores. This witnesses the
    rebuild by making the older shape the thing it starts from: the
    downgrade puts the pre-amendment vocabulary back, and the upgrade has to
    carry the type into it.

    Red by: the upgrade leaving the type out of the vocabulary, which the
    refusal below would then not raise.
    """
    path = tmp_path / "vocabulary.db"
    upgrade_to_head(path)

    alembic_command.downgrade(alembic_config(path), "0031")
    with pytest.raises(sqlite3.IntegrityError, match="ck_events_type_is_closed_vocabulary"):
        _insert_a_denied_event(path, "denied-before")

    alembic_command.upgrade(alembic_config(path), "head")
    _insert_a_denied_event(path, "denied-after")

    connection = sqlite3.connect(path)
    try:
        count = connection.execute(
            "SELECT count(*) FROM events WHERE type = 'operation_denied'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert count == 1, "the event the upgrade made possible was not written"


def _insert_an_event(path: Path, event_id: str, seq: int) -> None:
    """Write one event into a store, the way the store held them before.

    ``task_created`` is a task-level event: it carries no run, no stage and
    no transition, so it satisfies the vocabulary of any revision.
    """
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "INSERT INTO events (seq, event_id, task_id, type, schema_version, "
            "occurred_at, document, payload) "
            "VALUES (?, ?, 'task-1', 'task_created', 1, '2026-11-25T00:00:00Z', "
            "'{}', '{}')",
            (seq, event_id),
        )
        connection.commit()
    finally:
        connection.close()


def _event_rows(path: Path) -> list[tuple[int, int, str, str]]:
    connection = sqlite3.connect(path)
    try:
        return list(
            connection.execute("SELECT id, seq, event_id, type FROM events ORDER BY id").fetchall()
        )
    finally:
        connection.close()


def _event_indexes(path: Path) -> set[str]:
    connection = sqlite3.connect(path)
    try:
        return {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'events'"
            ).fetchall()
        }
    finally:
        connection.close()


def test_the_rebuild_carries_the_rows_and_the_indexes(tmp_path: Path) -> None:
    """Revision 0032 rebuilds the table, and a rebuild has to carry what was in it.

    **The witness the other witness cannot give.** The one above inserts its
    row *after* the upgrade, so a rebuild that lost every row would pass it.
    Revision 0032 is a destructive operation on a user's store -- the 0.1.0
    installer has been in users' hands since 2026-11-24 -- so what the
    rebuild carries is the property to hold, and it has to be measured on a
    store that held rows before the upgrade.

    The rows come back **with their ids**, because the ids are the table's
    own identity and a copy that renumbered them would break anything that
    holds one.

    Red by: the copy dropping a row, renumbering it, or the rebuild leaving
    an index behind.
    """
    path = tmp_path / "carry.db"
    alembic_command.upgrade(alembic_config(path), "0031")
    for index in range(1, 4):
        _insert_an_event(path, f"event-{index}", index)
    before = _event_rows(path)
    assert len(before) == 3, "the store did not take the rows before the upgrade"
    indexes_before = _event_indexes(path)

    alembic_command.upgrade(alembic_config(path), "head")

    assert _event_rows(path) == before, "the rebuild did not carry the rows as they were"
    indexes_after = _event_indexes(path)
    assert indexes_after == indexes_before, (
        "the rebuild changed the table's indexes: "
        f"{sorted(indexes_before)} became {sorted(indexes_after)}"
    )


# ---------------------------------------------------------------------------
# The refusal vocabulary a store at the previous head must still reach
# ---------------------------------------------------------------------------


def _insert_a_refusal_event(path: Path, event_id: str) -> None:
    """Write one ``refusal_recorded`` event the way a raw writer would.

    The row names no Run, no Stage, no Operation and no transition, because
    the vocabulary says a refusal is an annotation about the task rather
    than an attempt inside a run -- so the four CHECK constraints are all
    exercised by the same insert.
    """
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, "
            "operation_id, type, from_state, to_state, schema_version, "
            "occurred_at, document, payload) "
            "VALUES (1, ?, 'task-1', NULL, NULL, NULL, "
            "'refusal_recorded', NULL, NULL, 1, '2026-11-26T00:00:00Z', "
            "'{}', '{}')",
            (event_id,),
        )
        connection.commit()
    finally:
        connection.close()


def test_a_store_at_the_previous_head_reaches_the_refusal_event_after_the_upgrade(
    tmp_path: Path,
) -> None:
    """The refusal type has to reach a store that was built before it.

    A store created at 0032 keeps the four vocabulary constraints it was
    built with, because alembic does not run an earlier revision again. So
    revision 0033 rebuilds the events table for those stores, and this
    witnesses both halves of the shape: the downgrade puts the 0032
    vocabulary back, and the upgrade carries ``refusal_recorded`` into it.

    The inserted row is also the constraint witness. It carries no
    ``run_id``, no ``operation_id`` and no transition, so it proves the new
    type is in the three "must not" sets as well as in the closed list --
    a vocabulary that listed the type but left it in the run-scoped or
    transition sets would refuse the very event the product writes.

    Red by: the upgrade leaving the type out of the vocabulary (the insert
    after the upgrade would raise), or the downgrade leaving it in (the
    insert before the upgrade would not raise).
    """
    path = tmp_path / "refusal-vocabulary.db"
    upgrade_to_head(path)

    alembic_command.downgrade(alembic_config(path), "0032")
    with pytest.raises(sqlite3.IntegrityError, match="ck_events_type_is_closed_vocabulary"):
        _insert_a_refusal_event(path, "refused-before")

    alembic_command.upgrade(alembic_config(path), "head")
    _insert_a_refusal_event(path, "refused-after")

    connection = sqlite3.connect(path)
    try:
        count = connection.execute(
            "SELECT count(*) FROM events WHERE type = 'refusal_recorded'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert count == 1, "the refusal event did not land in the store after the upgrade"


def _insert_a_source_removed_event(path: Path, event_id: str) -> None:
    """Write one ``source_removed`` event the way a raw writer would.

    The row names no Run, no Stage, no Operation and no transition, because
    the vocabulary says a removal is an annotation about the task rather
    than an attempt inside a run -- so the four CHECK constraints are all
    exercised by the same insert.
    """
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, "
            "operation_id, type, from_state, to_state, schema_version, "
            "occurred_at, document, payload) "
            "VALUES (1, ?, 'task-1', NULL, NULL, NULL, "
            "'source_removed', NULL, NULL, 1, '2026-11-27T00:00:00Z', "
            "'{}', '{}')",
            (event_id,),
        )
        connection.commit()
    finally:
        connection.close()


def test_a_store_at_the_previous_head_reaches_the_source_removal_event_after_the_upgrade(
    tmp_path: Path,
) -> None:
    """The removal type has to reach a store that was built before it.

    A store created at 0033 keeps the four vocabulary constraints it was
    built with, because alembic does not run an earlier revision again. So
    revision 0034 rebuilds the events table for those stores, and this
    witnesses both halves of the shape: the downgrade puts the 0033
    vocabulary back, and the upgrade carries ``source_removed`` into it.

    The inserted row is also the constraint witness. It carries no
    ``run_id``, no ``operation_id`` and no transition, so it proves the new
    type is in the three "must not" sets as well as in the closed list --
    a vocabulary that listed the type but left it in the run-scoped or
    transition sets would refuse the very event the product writes.

    Red by: the upgrade leaving the type out of the vocabulary (the insert
    after the upgrade would raise), or the downgrade leaving it in (the
    insert before the upgrade would not raise).
    """
    path = tmp_path / "removal-vocabulary.db"
    upgrade_to_head(path)

    alembic_command.downgrade(alembic_config(path), "0033")
    with pytest.raises(sqlite3.IntegrityError, match="ck_events_type_is_closed_vocabulary"):
        _insert_a_source_removed_event(path, "removed-before")

    alembic_command.upgrade(alembic_config(path), "head")
    _insert_a_source_removed_event(path, "removed-after")

    connection = sqlite3.connect(path)
    try:
        count = connection.execute(
            "SELECT count(*) FROM events WHERE type = 'source_removed'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert count == 1, "the removal event did not land in the store after the upgrade"


# --------------------------------------------------------------------------- #
# The rebuild's temporary file, and what a failed migration leaves behind
# --------------------------------------------------------------------------- #

# **What this section watches.** Revision 0035 rebuilds the ``events``
# table: it creates a new table, copies every row across, drops the old one
# and renames. On a store that is in **WAL mode** and whose ``events`` table
# is above about 1.25 MiB, that rebuild spills a transient structure to a
# **temporary file**, and SQLite puts temporary files where the platform's
# ``GetTempPath`` says -- which on Windows is decided by the ``TEMP`` and
# ``TMP`` environment variables.
#
# So the migration has a **failure mode that depends on the environment it
# runs in**, and the witnesses above never met it: they use small stores,
# which never spill. The failure's own message is ``unable to open database
# file``, which names a *file* and not a *temporary directory* -- a poor
# guide for whoever meets it. And the failure is not clean: it happens
# **after** the migration has created its new table, so the store is left
# holding a table the revision will not be able to create again.
#
# **The store is still openable.** The rule is in
# ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: *a
# store's file family is one unit, and the next connection opens the family
# and recovers it* (R1). So the store this failure leaves is not a store
# that needs a hand -- it is a store the **next connection** opens, finds
# whole, and can write to. The witness below asks the next connection, and
# it does not perform the recovery itself: *"a test that kills a writer
# proves the recovery, it does not perform it"* (R4).
#
# The record ``docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md``
# measures all of this on the pilot's own workspace, and names the
# threshold. This section holds the mechanism.

#: The revision a store built at ``_GAP_PREVIOUS_REVISION`` migrates *to* --
#: read from the chain rather than written, because a future revision
#: legitimately moves the head (revision 0036 added the suggestion's evidence
#: column, and the stores this section builds now land there), and a constant
#: that hard-codes the landing revision fails for the wrong reason the day
#: after. What the section is *about* is still the 0034-to-0035 rebuild: the
#: gap it exercises is the one that revision closed.
_GAP_REVISION = head_revision()

#: The revision a store has to be at for the rebuild to be ahead of it.
_GAP_PREVIOUS_REVISION = "0034"

#: The size of one event's payload, in bytes. The pilot's own events carry
#: real documents; this size makes the table big enough to spill, and the
#: row count is then a function of the table size rather than the other way
#: round.
_GAP_PAYLOAD_BYTES = 8192

#: How many events the store this section builds holds. The threshold is
#: between 1.25 MiB and 1.66 MiB of ``events`` table; this is comfortably
#: above it and still a store a test can build in a second.
_GAP_EVENT_COUNT = 400

#: The environment a child gets when it must **not** find a writable
#: temporary directory: no ``TEMP`` and no ``TMP``. Every other variable the
#: child needs is carried over, so the difference between this environment
#: and the one below is exactly the two variables that decide where SQLite
#: puts its temporary files.
_GAP_ENVIRONMENT_WITHOUT_TEMP: dict[str, str] = {
    "PATH": os.environ.get("PATH", ""),
    "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
    "SYSTEMROOT": os.environ.get("SYSTEMROOT", "C:/Windows"),
    "PYTHONIOENCODING": "utf-8",
    "PYTHONUTF8": "1",
    # The unix name for the same thing. **A unix child still finds /tmp when
    # this is unset**, which is why the arms that watch for the failure say
    # on a unix host that it could not be produced there.
    "TMPDIR": "",
}

#: The deadline every child process carries, in seconds.
_GAP_DEADLINE_SECONDS = 300.0

#: The migration, run the way the tree's own code runs it, in a child
#: process so the environment is the variable under test.
_GAP_MIGRATE_IN_A_CHILD = """
import sys
from labcairn.db.migrations import upgrade_to_head, current_revision
upgrade_to_head(sys.argv[1])
print(current_revision(sys.argv[1]))
"""

#: **Whether a child process can be denied a writable temporary directory.**
#:
#: On Windows the temporary directory is named by ``TEMP`` and ``TMP``, and a
#: child that has neither finds none -- so the failure these arms watch for
#: can be produced. On a unix host the name is ``TMPDIR``, and when that is
#: not set either the interpreter falls back to ``/tmp``, which is writable:
#: **a unix child cannot be denied a writable temporary directory.** The
#: arms that watch for that failure therefore say so on a unix host rather
#: than pass by accident, and what they did not check is named in the
#: reason.
_NO_WRITABLE_TEMP_IS_REACHABLE: Final = sys.platform == "win32"

#: How many of the two environment arms skipped, because this host could not
#: produce the failure they watch for.
#:
#: **This is not derivable from the platform.** The arms ask the machine, and
#: a development machine and a CI runner answer differently: measured on
#: 2026-12-03, both arms run on a development Windows host and both skip on
#: the CI Windows runner, which reports *"this host offers a writable
#: temporary directory even with the three names cleared"*.
#:
#: The two arms together account for one real in-process migration, and only
#: when both run -- measured: 17 with them, 16 without, 17 again when one
#: alone skips. So the floor witness reads this record rather than
#: ``sys.platform``.
_ENVIRONMENT_ARMS_SKIPPED: list[int] = [0]

#: The reason the arms below carry on a host where the failure cannot be
#: produced. **It names what did not run**, because a skip that hides the
#: gap is the gap.
_NO_WRITABLE_TEMP_REASON: Final = (
    "a unix host always offers a writable temporary directory (/tmp), so a "
    "child cannot be denied one, and the failure this arm watches for cannot "
    "be produced here"
)


def _gap_child_environment(temp: Path | None) -> dict[str, str]:
    """The environment a child gets, with or without a writable temp."""
    if temp is None:
        return dict(_GAP_ENVIRONMENT_WITHOUT_TEMP)
    return {
        **dict(_GAP_ENVIRONMENT_WITHOUT_TEMP),
        "TEMP": temp.as_posix(),
        "TMP": temp.as_posix(),
    }


def _gap_run_the_migration(db: Path, temp: Path | None) -> subprocess.CompletedProcess[str]:
    """Run the tree's own migration in a child, and return what it did.

    **The deadline is here**, because this is a wait on a child and a wait
    with no deadline is a hang waiting for a cause.
    """
    return subprocess.run(
        [sys.executable, "-c", _GAP_MIGRATE_IN_A_CHILD, str(db)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=_GAP_DEADLINE_SECONDS,
        env=_gap_child_environment(temp),
    )


def _gap_stores_own_account(db: Path) -> dict[str, Any]:
    """What the store says about itself: the revision, the rows, the shape."""
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        tables = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        return {
            "revision": connection.execute("SELECT version_num FROM alembic_version").fetchone()[0],
            "events": connection.execute("SELECT count(*) FROM events").fetchone()[0],
            "has_events_new": "events_new" in tables,
            "events_new_rows": (
                connection.execute("SELECT count(*) FROM events_new").fetchone()[0]
                if "events_new" in tables
                else None
            ),
            "journal_mode": connection.execute("PRAGMA journal_mode").fetchone()[0],
            "integrity": connection.execute("PRAGMA integrity_check").fetchone()[0],
            "events_ddl": (
                connection.execute(
                    "SELECT sql FROM sqlite_master WHERE type='table' AND name='events'"
                ).fetchone()
                or ("",)
            )[0],
        }
    finally:
        connection.close()


def _gap_write_events(connection: sqlite3.Connection, count: int) -> None:
    """Write *count* events, the way the store holds them.

    ``refusal_recorded`` is an annotation: it carries no run, no stage and
    no transition, so it satisfies the vocabulary of any revision.
    """
    connection.execute(
        "INSERT INTO tasks (task_id, owner_id, title, objective, success_criterion, "
        "bound_source_ids, revision, last_event_seq, created_at, updated_at, schema_version) "
        "VALUES ('task-1', 'owner-1', 'A task', 'An objective', 'A criterion', "
        "'[]', 1, 0, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z', 1)"
    )
    payload = "x" * _GAP_PAYLOAD_BYTES
    connection.executemany(
        "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, operation_id, "
        "type, from_state, to_state, schema_version, occurred_at, document, payload) "
        "VALUES (?, ?, ?, NULL, NULL, NULL, ?, NULL, NULL, 1, ?, '{}', ?)",
        [
            (
                index,
                f"event-{index}",
                "task-1",
                "refusal_recorded",
                "2026-01-01T00:00:00Z",
                '{"pad":"' + payload + '"}',
            )
            for index in range(1, count + 1)
        ],
    )
    connection.commit()


def _gap_a_store_at_0034(directory: Path) -> Path:
    """A store at ``0034``, in WAL mode, holding enough events to spill.

    The store is built by migrating to head and **downgrading** to ``0034``,
    so the rows are added to a store that still has an upgrade ahead of it --
    a store that was already at head would have nothing to upgrade, and the
    migration would never run.
    """
    directory.mkdir(parents=True, exist_ok=True)
    db = directory / "wal-store.db"
    upgrade_to_head(db)
    alembic_command.downgrade(alembic_config(db), _GAP_PREVIOUS_REVISION)
    connection = sqlite3.connect(db)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        _gap_write_events(connection, _GAP_EVENT_COUNT)
    finally:
        connection.close()
    return db


@pytest.fixture()
def gap_store_at_0034(gap_store_from_template: Path) -> Path:
    """A WAL-mode store at ``0034`` whose ``events`` table is above the threshold.

    **It arrives by the copy channel, not by a migration.** Building the store
    is the expensive preparation (a full migration to head, a downgrade, and
    400 events written by hand), and five tests want a store in exactly this
    state -- none of them is about the store *arriving* there, so the session
    builds one template and each test copies it. The store's own assertions
    below are what the copy has to preserve; :func:`gap_stores_copied_from_template`
    is the witness that the channel was used.
    """
    account = _gap_stores_own_account(gap_store_from_template)
    assert account["revision"] == _GAP_PREVIOUS_REVISION, account["revision"]
    assert account["journal_mode"] == "wal", account["journal_mode"]
    assert account["events"] == _GAP_EVENT_COUNT, account["events"]
    assert account["integrity"] == "ok", account["integrity"]
    return gap_store_from_template


def _skip_when_the_failure_cannot_be_produced(result: subprocess.CompletedProcess[str]) -> None:
    """Skip when this host cannot deny a child a writable temporary directory.

    **The question is asked of the machine, not of the platform.** A host
    that offers a writable temporary directory somewhere else -- the
    interpreter's own fallback, a directory the platform names when nothing
    is set -- cannot produce the failure the arms below watch for. **A
    development machine and a CI runner answer this question differently**,
    which is why it is measured: the run itself is the measurement, and a
    run that succeeded says the failure cannot be produced here.

    So the arms skip on such a host instead of failing, and the skip names
    what did not run.

    **The skip is recorded, because the floor depends on it.** The two arms
    below together account for one real in-process migration, and they only
    account for it when both of them run. So the witness that holds the
    migration count reads this record rather than the platform: a runner
    that cannot produce the failure runs one migration fewer, and a floor
    that did not know that would be red on a correct tree.
    """
    if result.returncode == 0:
        _ENVIRONMENT_ARMS_SKIPPED[0] += 1
        pytest.skip(
            "this host offers a writable temporary directory even with the three "
            "names cleared, so a child cannot be denied one, and the failure this "
            "arm watches for cannot be produced here"
        )


@pytest.mark.skipif(
    not _NO_WRITABLE_TEMP_IS_REACHABLE,
    reason=_NO_WRITABLE_TEMP_REASON,
)
def test_the_migration_needs_a_writable_temporary_directory(tmp_path: Path) -> None:
    """**P1 -- the rebuild needs somewhere writable to put its temporary file.**

    The tree's own migration, on a store this test builds, **fails** when
    the child process can find no writable temporary directory, and
    **succeeds** when it can.

    **Why the property needs watching.** The tree's own migration witnesses
    use small stores, which never spill, so the failure cannot happen there
    -- and the failure's own message is ``unable to open database file``,
    which names a *file* and not a *temporary directory*. A reader who
    meets it on a large WAL-mode store has nothing to go on.

    **Why this is a witness of the store's rule.** The rule is in
    ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: the
    store's **journal mode is a property of the store, set once when the
    store is built** (R2). A rebuild of a WAL-mode store spills to a
    temporary file where the same rebuild in the default mode does not, so
    the mode is what makes the temporary path necessary -- and the store
    here is in WAL mode for exactly that reason, because the rule gives the
    store its mode when the store is built.

    **Why two stores.** The first attempt leaves a stray table behind, so
    the store that succeeds has to be a **different** store -- otherwise
    this test would be measuring the stray table rather than the temporary
    directory.

    **Red by:** the failure not happening (the store too small to spill, so
    the first run succeeds), or the success not happening (the migration not
    needing a temporary file, so the first run fails for some other reason).
    """
    writable = tmp_path / "writable-temp"
    writable.mkdir()

    failing = _gap_a_store_at_0034(tmp_path / "failing")
    without = _gap_run_the_migration(failing, None)
    _skip_when_the_failure_cannot_be_produced(without)
    assert without.returncode != 0, (
        "the migration succeeded with no writable temporary directory, so the "
        "rebuild did not need one -- and the failure this watches for cannot "
        "happen on a large store"
    )
    assert "unable to open database file" in without.stderr, without.stderr[-2000:]

    succeeding = _gap_a_store_at_0034(tmp_path / "succeeding")
    with_temp = _gap_run_the_migration(succeeding, writable)
    assert with_temp.returncode == 0, with_temp.stderr[-2000:]
    assert with_temp.stdout.strip() == _GAP_REVISION, with_temp.stdout


@pytest.mark.skipif(
    not _NO_WRITABLE_TEMP_IS_REACHABLE,
    reason=_NO_WRITABLE_TEMP_REASON,
)
def test_a_failed_migration_leaves_a_store_the_next_connection_opens(
    tmp_path: Path,
) -> None:
    """**P2 -- a failed migration leaves a store the next connection opens whole.**

    The revision's first statement creates the table it copies into. So a
    store that already holds one -- left behind by a failed attempt -- is a
    store the *revision* will not touch again, and a plain retry is refused
    with ``table events_new already exists``. **That refusal is about the
    revision's first statement, not about the store.** The store itself is
    sound: its integrity is ``ok`` and its events are intact.

    **What the rule asks instead.** The rule is in
    ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: *a
    store's file family is one unit, and the next connection opens the
    family and recovers it* (R1). So the question is put to the **next
    connection** -- the product's own engine -- and the answer it must give
    is: the store opens, every event it held is there, the schema is whole,
    and the connection can write.

    **Why the property needs watching.** A store the next connection cannot
    open is a store nobody can use, and nothing warns them: its integrity is
    ``ok``, so a check that only reads the integrity says the store is fine.
    A witness that only asked "does the store open?" would pass for a store
    that opened empty, so the row count is asserted against what the store
    held before the failure.

    **Red by:** the next connection failing to open the store, finding fewer
    events than the store held, or being unable to write to it.
    """
    store = _gap_a_store_at_0034(tmp_path / "store")

    failed = _gap_run_the_migration(store, None)
    _skip_when_the_failure_cannot_be_produced(failed)
    assert failed.returncode != 0, "the first attempt was supposed to fail"

    after_failure = _gap_stores_own_account(store)
    assert after_failure["has_events_new"], (
        "the failed attempt left no stray table, so the store is not in the state this watches"
    )
    assert after_failure["events_new_rows"] == 0, after_failure["events_new_rows"]
    assert after_failure["revision"] == _GAP_PREVIOUS_REVISION, after_failure["revision"]
    assert after_failure["integrity"] == "ok", (
        "the store is not corrupted by the failure, which is exactly why "
        "nothing warns the operator that it cannot be opened"
    )

    # **The next connection reads the store the failure left.** The
    # product's own engine, not a raw connection: the rule is about what the
    # product does when it opens a store.
    reader = create_db_engine(str(store), readonly=True)
    try:
        with reader.connect() as connection:
            rows: int = connection.execute(text("SELECT count(*) FROM events")).scalar_one()
    finally:
        reader.dispose()
    assert rows == _GAP_EVENT_COUNT, (
        f"the next connection found {rows} events, not the {_GAP_EVENT_COUNT} "
        "the store held before the failed migration"
    )

    # **And the revision will not enter the store again by itself.** The
    # owner's instructions (§5.5 of the rehearsal record) rest on this: the
    # retry is refused with *"table events_new already exists"*, which is a
    # second failure that looks like a different fault. **It is a fact about
    # the revision's first statement, not about the store** -- and the two
    # facts are asserted here together, because the operator needs both.
    retried = _gap_run_the_migration(store, None)
    assert retried.returncode != 0, "the plain retry succeeded, so it is the answer after all"
    assert "already exists" in retried.stderr, retried.stderr[-2000:]

    # **And the next connection can write to it.** A store the next
    # connection can only read is not recovered.
    writer = create_db_engine(str(store))
    try:
        with writer.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, "
                    "operation_id, type, from_state, to_state, schema_version, "
                    "occurred_at, document, payload) VALUES "
                    "(:seq, :event_id, :task_id, NULL, NULL, NULL, :type, NULL, NULL, "
                    "1, :occurred_at, '{}', '{}')"
                ),
                {
                    "seq": 9000,
                    "event_id": "event-written-by-the-next-connection",
                    "task_id": "task-1",
                    "type": "refusal_recorded",
                    "occurred_at": "2026-01-01T00:00:00Z",
                },
            )
    finally:
        writer.dispose()

    after_write = _gap_stores_own_account(store)
    assert after_write["events"] == _GAP_EVENT_COUNT + 1, (
        f"the next connection's write did not land: the store holds "
        f"{after_write['events']} events, not {_GAP_EVENT_COUNT + 1}"
    )
    assert after_write["integrity"] == "ok", "the store the next connection wrote to is not sound"


def test_the_migration_carries_every_event_across_and_adds_none(
    gap_store_at_0034: Path, tmp_path: Path
) -> None:
    """**P3 -- the rebuild changes no event. It changes the vocabulary.**

    A migration that adds an event type adds a vocabulary, not a row. The
    store's rows are the evidence -- the approvals and the operations rest
    on them -- so the row count and the rows themselves have to survive the
    rebuild untouched.

    **Red by:** the migration losing a row, adding one, or leaving the
    vocabulary without the new type.
    """
    before = _gap_stores_own_account(gap_store_at_0034)
    assert before["events"] == _GAP_EVENT_COUNT, before["events"]
    assert "role_abstention_recorded" not in before["events_ddl"], (
        "the store was built at 0034, so its vocabulary must not carry the abstention type yet"
    )

    writable = tmp_path / "writable-temp"
    writable.mkdir()
    migrated = _gap_run_the_migration(gap_store_at_0034, writable)
    assert migrated.returncode == 0, migrated.stderr[-2000:]

    after = _gap_stores_own_account(gap_store_at_0034)
    assert after["revision"] == _GAP_REVISION, after["revision"]
    assert after["events"] == before["events"], (
        f"the rebuild changed the row count: {before['events']} before, {after['events']} after"
    )
    assert not after["has_events_new"], after["has_events_new"]
    assert after["integrity"] == "ok", after["integrity"]
    assert "role_abstention_recorded" in after["events_ddl"], (
        "the rebuild did not carry the vocabulary the models now hold, so a "
        "store built before this revision would refuse the abstention"
    )


def _gap_the_rows_of(db: Path) -> list[tuple[Any, ...]]:
    """Every event's content, in the store's own order."""
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        return [
            tuple(row)
            for row in connection.execute(
                "SELECT id, seq, event_id, task_id, run_id, stage_id, operation_id, type, "
                "from_state, to_state, schema_version, occurred_at, document, payload "
                "FROM events ORDER BY id"
            )
        ]
    finally:
        connection.close()


def test_the_rows_survive_the_rebuild_unchanged(gap_store_at_0034: Path, tmp_path: Path) -> None:
    """**The rows themselves, not only their number.**

    A count says how many rows there are; it does not say they are the same
    rows. The rebuild copies them with a ``SELECT ... INSERT``, so this
    compares the content of every row before and after, ordered by the key
    the store orders them by.

    **Red by:** the rebuild altering a row's content, or reordering them.
    """
    before = _gap_the_rows_of(gap_store_at_0034)
    writable = tmp_path / "writable-temp"
    writable.mkdir()
    migrated = _gap_run_the_migration(gap_store_at_0034, writable)
    assert migrated.returncode == 0, migrated.stderr[-2000:]
    after = _gap_the_rows_of(gap_store_at_0034)
    assert after == before, "the rebuild changed a row's content"


def _gap_insert_an_abstention(db: Path, event_id: str) -> None:
    """Write one ``role_abstention_recorded`` event, the way the store holds them.

    The row names no Run, no Stage, no Operation and carries no transition --
    an abstention is an observation, and the constraints say so.
    """
    connection = sqlite3.connect(db)
    try:
        connection.execute(
            "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, operation_id, "
            "type, from_state, to_state, schema_version, occurred_at, document, payload) "
            "VALUES (?, ?, ?, NULL, NULL, NULL, ?, NULL, NULL, 1, ?, '{}', ?)",
            (
                _GAP_EVENT_COUNT + 1,
                event_id,
                "task-1",
                "role_abstention_recorded",
                "2026-01-01T00:00:00Z",
                json.dumps({"role_id": "trajectory", "role_version": 1}),
            ),
        )
        connection.commit()
    finally:
        connection.close()


def test_a_store_at_the_previous_revision_refuses_what_the_new_one_accepts(
    gap_store_at_0034: Path, tmp_path: Path
) -> None:
    """**The gap itself, on a store this test owns.**

    This is what the pilot's own workspace cannot do, reproduced on a store
    the test builds: a store at ``0034`` **refuses** the mentor loop's
    abstention, because its closed vocabulary does not carry the type. A
    store at ``0035`` accepts it.

    **Why the property needs watching.** The tree's witnesses cover the
    *product's* abstention path (``tests/test_role_run_commentless.py``),
    and the witnesses above cover the *vocabulary's* arrival. What neither
    covers is the **join**: that a store built before the vocabulary carried
    the abstention **refuses** it -- which is the whole reason revision 0035
    exists, and the reason the pilot's own store is behind.

    **Red by:** the store at ``0034`` accepting the abstention (so the
    migration was not needed), or the store at ``0035`` refusing it (so the
    migration did not do its work).
    """
    with pytest.raises(sqlite3.IntegrityError, match="ck_events_type_is_closed_vocabulary"):
        _gap_insert_an_abstention(gap_store_at_0034, "abstention-before")

    writable = tmp_path / "writable-temp"
    writable.mkdir()
    migrated = _gap_run_the_migration(gap_store_at_0034, writable)
    assert migrated.returncode == 0, migrated.stderr[-2000:]

    _gap_insert_an_abstention(gap_store_at_0034, "abstention-after")
    connection = sqlite3.connect(f"file:{gap_store_at_0034.as_posix()}?mode=ro", uri=True)
    try:
        count = connection.execute(
            "SELECT count(*) FROM events WHERE type = 'role_abstention_recorded'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert count == 1, "the abstention the upgrade made possible was not written"


def test_a_store_that_never_spilled_was_never_in_danger(tmp_path: Path) -> None:
    """**The threshold, from the other side: a small store is safe.**

    The failure needs the rebuild to spill. A store whose ``events`` table
    is small enough does not, and the migration succeeds with no writable
    temporary directory at all -- which is why the tree's own witnesses use
    small stores and never met this.

    **Why it is watched.** A reader of the failing case would otherwise
    conclude that the migration always needs a temporary directory, and
    would treat "the store was small" as the fix. It is not the fix: the
    size of the table the rebuild copies is what decides, and the operator's
    store is large.

    **Red by:** the small store failing too (so the property above would be
    about the environment rather than about the size), or the large store
    succeeding (so the property above would be about the size rather than
    about the environment).
    """
    small = tmp_path / "small-store.db"
    upgrade_to_head(small)
    alembic_command.downgrade(alembic_config(small), _GAP_PREVIOUS_REVISION)
    connection = sqlite3.connect(small)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        _gap_write_events(connection, 10)
    finally:
        connection.close()

    outcome = _gap_run_the_migration(small, None)
    assert outcome.returncode == 0, (
        "the migration failed on a store too small to spill, so the failure "
        "is not about the size of the table the rebuild copies"
    )
    assert current_revision(small) == _GAP_REVISION, current_revision(small)


# --------------------------------------------------------------------------- #
# Revision 0038: the two locator kinds P4-MS added reach the ledger
# --------------------------------------------------------------------------- #


def _insert_a_locator_row(
    path: Path, *, kind: str, key: str, columns: dict[str, Any], suffix: str
) -> None:
    """Write one ``source_texts`` row the way a raw writer would.

    The row's typed columns are the caller's; what this fills in is the key's
    two NOT NULL companions and a well-formed text hash. A row refused by a
    CHECK raises ``sqlite3.IntegrityError``, which is the property under
    test -- so the insert is left to raise rather than wrapped.
    """
    carried = (
        "source_content_sha256",
        "extraction_version",
        "locator_kind",
        "locator_key",
        "text",
        "text_sha256",
        "created_at",
        *columns,
    )
    names = ", ".join(carried)
    placeholders = ", ".join(f":{name}" for name in carried)
    values: dict[str, Any] = {
        "source_content_sha256": suffix * 64,
        "extraction_version": "v1",
        "locator_kind": kind,
        "locator_key": key,
        "text": "x",
        "text_sha256": "0" * 64,
        "created_at": "2026-12-08T00:00:00+00:00",
        **columns,
    }
    connection = sqlite3.connect(path)
    try:
        connection.execute(f"INSERT INTO source_texts ({names}) VALUES ({placeholders})", values)
        connection.commit()
    finally:
        connection.close()


def test_a_store_at_0037_refuses_a_deck_and_accepts_it_after_0038(tmp_path: Path) -> None:
    """**The ledger gap itself, on a store this test owns.**

    A store at ``0037`` has no ``pptx_*`` or ``meeting_*`` columns and a kind
    vocabulary that stops at ``docx``, so a deck's or a transcript's text
    cannot be stored in it at all -- which is why ``sources ingest`` reported
    both as failed and ``task create`` refused the workspace. A store at
    ``0038`` accepts both, and a row claiming two kinds at once is still
    refused, which is the property the widening could have lost.

    **Red by:** the store at ``0037`` accepting the row (so the migration was
    not needed), or the store at ``0038`` refusing it (so the migration did
    not do its work), or the widened checks letting a two-kind row through.
    """
    path = tmp_path / "ledger-0038.db"
    upgrade_to_head(path)
    alembic_command.downgrade(alembic_config(path), "0037")

    deck_key = "k=4:pptx|s=1:1|o=1:2|k2=4:body"
    meeting_key = "k=7:meeting|f=5:entry|i=1:3|t=12:00:00:09,000"
    with pytest.raises(sqlite3.OperationalError, match="no column named pptx_slide"):
        _insert_a_locator_row(
            path,
            kind="pptx",
            key=deck_key,
            columns={"pptx_slide": 1, "pptx_position": 2, "pptx_object_kind": "body"},
            suffix="a",
        )

    upgrade_to_head(path)
    _insert_a_locator_row(
        path,
        kind="pptx",
        key=deck_key,
        columns={"pptx_slide": 1, "pptx_position": 2, "pptx_object_kind": "body"},
        suffix="a",
    )
    _insert_a_locator_row(
        path,
        kind="meeting",
        key=meeting_key,
        columns={
            "meeting_record_format": "entry",
            "meeting_record_index": 3,
            "meeting_timestamp": "00:00:09,000",
        },
        suffix="b",
    )

    # The widening did not open a hole: a slide row carrying a PDF page is
    # still refused, and so is a meeting row whose entry has no time.
    with pytest.raises(sqlite3.IntegrityError, match="source_texts_pptx_shape"):
        _insert_a_locator_row(
            path,
            kind="pptx",
            key="k=4:pptx|s=1:2|o=1:1|k2=4:body",
            columns={"pptx_slide": 2, "pptx_position": 1, "pptx_object_kind": "body", "page": 4},
            suffix="c",
        )
    with pytest.raises(sqlite3.IntegrityError, match="source_texts_meeting_shape"):
        _insert_a_locator_row(
            path,
            kind="meeting",
            key="k=7:meeting|f=5:entry|i=1:4|t=12:00:00:11,000",
            columns={
                "meeting_record_format": "entry",
                "meeting_record_index": 4,
                "meeting_timestamp": None,
            },
            suffix="d",
        )

    connection = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        kinds = sorted(
            row[0] for row in connection.execute("SELECT locator_kind FROM source_texts")
        )
    finally:
        connection.close()
    assert kinds == ["meeting", "pptx"], "the upgrade made possible rows the store refused"


def test_a_store_at_0037_refuses_a_source_kind_the_source_table_never_carried(
    tmp_path: Path,
) -> None:
    """``sources.kind`` widens by the same two, and only by them.

    The source row is written before its text, so the vocabulary is what
    refuses a deck even before the locator columns matter. This is the wall
    the CLI reported second: ``ck_sources_rebuilt_source_kind_vocabulary``.
    """
    path = tmp_path / "sources-0038.db"
    upgrade_to_head(path)
    alembic_command.downgrade(alembic_config(path), "0037")

    def insert_source(connection: sqlite3.Connection, kind: str) -> None:
        connection.execute(
            "INSERT INTO sources (source_id, owner_id, kind, display_name, relative_path, "
            "content_sha256, size_bytes, readability, readability_disclosure, identifiers, "
            "ingested_at, schema_version) VALUES "
            "(?, 'local-user', ?, ?, ?, ?, 1, 'readable', NULL, '[]', "
            "'2026-12-08T00:00:00+00:00', 1)",
            (f"src-{kind}", kind, f"{kind}.bin", f"materials/{kind}.bin", "a" * 64),
        )

    connection = sqlite3.connect(path)
    try:
        with pytest.raises(sqlite3.IntegrityError, match="source_kind_vocabulary"):
            insert_source(connection, "meeting_text")
    finally:
        connection.close()

    upgrade_to_head(path)
    connection = sqlite3.connect(path)
    try:
        insert_source(connection, "meeting_text")
        insert_source(connection, "pptx")
        connection.commit()
        stored = sorted(row[0] for row in connection.execute("SELECT kind FROM sources"))
    finally:
        connection.close()
    assert stored == ["meeting_text", "pptx"]


# --------------------------------------------------------------------------- #
# The two channels, witnessed
# --------------------------------------------------------------------------- #


def test_a_store_at_0037_can_still_be_read_for_the_text_it_holds(tmp_path: Path) -> None:
    """**A store older than the tree is readable, and this is the CI's witness.**

    Revision 0038 added six mapped columns. An ORM SELECT names **every**
    mapped column, so reading ``source_texts`` out of a store that predates
    them failed with ``no such column: source_texts.pptx_slide`` -- on a
    workspace that had never held a deck. **Opening a workspace does not
    migrate it**, so a store at any older revision must stay readable for
    what it does hold, and that is what ``_columns_a_store_holds`` and
    ``load_only`` buy.

    **Why this witness exists in this file.** The failure was found on the
    pilot's own ``0037`` workspace, and the two witnesses that cover it live
    where that workspace does: ``tests/test_pilot_round_witness.py`` skips
    when the pilot is not on the machine, which is every CI runner. So
    without this test the fix would be unwitnessed on CI, and a future change
    that restored the plain ``select(SourceTextRow)`` would pass the gate
    while breaking every user with an older store.

    **Red by:** the read raising ``OperationalError`` (the original defect),
    or the row coming back without its text.

    The store is built here by migrating to head and downgrading to
    ``0037``, the same way the deck witness beside it builds one -- and the
    row is written by a raw connection, because the ORM writer is the very
    thing whose column list the read has to tolerate.
    """
    from labcairn.db.materials import current_texts
    from labcairn.db.session import create_session_factory

    path = tmp_path / "readable-0037.db"
    upgrade_to_head(path)
    alembic_command.downgrade(alembic_config(path), "0037")

    _insert_a_locator_row(
        path,
        kind="text",
        key="k=4:text|l=1:7",
        columns={"line_start": 7},
        suffix="e",
    )

    engine = create_db_engine(path)
    try:
        session = create_session_factory(engine)()
        try:
            rows = current_texts(session, source_content_sha256="e" * 64)
        finally:
            session.close()
    finally:
        engine.dispose()

    assert [row.locator_key for row in rows] == ["k=4:text|l=1:7"]
    assert rows[0].text == "x"
    # The columns the store does not have read as the mapped default, not as
    # an error -- which is what "readable for what it holds" means.
    assert rows[0].pptx_slide is None
    assert rows[0].meeting_record_index is None


def test_the_gap_stores_arrive_by_copy_not_by_migration(
    gap_store_at_0034: Path,
) -> None:
    """The gap fixture's store is one the template copied out, not a build.

    A copy of the gap template and a store rebuilt by migrating to head and
    downgrading are **byte-identical**, so no reading of the store can tell the
    two apart; what distinguishes them is the channel that delivered the
    store. :func:`gap_stores_copied_from_template` records every path this
    module handed out through that channel, and this witness says the
    fixture's own store is one of them. A fixture that stops copying and
    builds the store again empties the channel for its own path, and this
    test goes red.
    """
    assert gap_store_at_0034 in gap_stores_copied_from_template()


def test_the_tests_that_are_about_the_migration_still_migrate_for_real() -> None:
    """**The counter the copy channel cannot give.**

    Two tests in this file want a database *at head* and nothing else, and
    they get it from the copy channel now. The property that must not
    erode is the one the repository's rule states: a test that is about
    the migration must still migrate. Twelve tests here are about the
    migration -- the fresh build, the rerun, the downgrade cycle, the
    legacy-row cleaning, the position round trip, the vocabulary arrivals,
    the rebuild's carry, and the gap section's own stores -- and twelve of
    them call ``upgrade_to_head`` for real, through the recording wrapper
    :data:`_MIGRATIONS_RUN` counts.

    **Why a count and not a schema.** A copy of the migrated template and a
    fresh migration are byte-identical schemas, so no schema assertion in
    this file can tell them apart. The count is the accounting that can:
    point any one of them back at the copy channel and the count drops
    below the floor, and this test goes red.

    **The floor is measured, and two different skips cost two different
    numbers.** Twelve tests call ``upgrade_to_head`` for real -- sixteen
    calls among them, because the rerun test and the downgrade cycle each
    call it twice and the writable-temporary-directory test builds two
    stores. (The rebuild-carries test drives Alembic's own command instead,
    which is the same migration by another door and is counted in the twelve,
    not in the calls.) The session's gap template adds one more build: **17**
    with both environment arms running, **16** with both skipped.

    **Which of those it is cannot be read from ``sys.platform`` alone.** The
    arms ask the machine whether a child can be denied a writable temporary
    directory, and a development Windows host says yes while the CI Windows
    runner says no -- the first floor this file carried was keyed on the
    platform, and the runner went red over a correct tree on 2026-12-03.
    So the floor reads :data:`_ENVIRONMENT_ARMS_SKIPPED`, which the skip
    helper records when it skips inside a body.

    **A unix host is a third case, not the Windows one.** There the arms
    carry a ``skipif`` keyed on the platform, so their bodies never run at
    all: nothing in them happens, and three migrations go with them rather
    than one. Measured on the CI Ubuntu runner on 2026-12-03: **14**. That
    is why the platform skip and the in-test skip are told apart below --
    the platform skip leaves the record at zero, so reading the record alone
    would call a unix run wrong in the other direction.

    The floor is the count a mutation would have to beat, and it is derived
    rather than assumed because a skip that silently lowered it would be the
    green this witness exists to prevent -- which is exactly what a
    platform-keyed constant did.

    **Red by:** any test that is about the migration arriving at its
    database through the copy channel instead.
    """
    # **Two different skips, and they cost different numbers.** A unix host
    # never runs the arms at all -- the ``skipif`` on them is keyed on the
    # platform -- so nothing in their bodies happens and three migrations go
    # with them: 14. A Windows host runs the bodies and the skip helper may
    # then skip inside one, which costs one migration: 16. Both arms running
    # is 17. The two paths are told apart because the platform skip leaves
    # the record at zero while the in-test skip writes to it.
    floor = (
        14
        if not _NO_WRITABLE_TEMP_IS_REACHABLE
        else (16 if _ENVIRONMENT_ARMS_SKIPPED[0] >= 2 else 17)
    )
    assert len(_MIGRATIONS_RUN) >= floor, (
        f"only {len(_MIGRATIONS_RUN)} real migrations ran in this file, where "
        f"{floor} is the floor: a test that is about the migration has "
        "switched to the copy channel"
    )
