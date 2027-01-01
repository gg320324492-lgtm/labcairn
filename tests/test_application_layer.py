"""The application layer: the seam, the consent, and the one refusal.

Three properties are asserted here, and each of them is the property the layer
exists to have.

**It is the only way to the task state.** The first test walks the package and
fails if any module outside the layer and the store reaches past it. That test
is a *guard*, not a description: it is the thing that keeps the layer a seam
when the next module is written.

**Every operation goes through the capability model.** A policy that denies
the capability must stop the operation, and the work must not run. The tests
are written so that a denial is checked *after* the fact as well — the effect
is not run, and nothing is written — because an operation that refuses but
has already had its effect is worse than one that did not refuse at all.

**One refusal, one shape.** Every refusal is an
:class:`~labcairn.application.refusal.ApplicationRefusedError` with a
machine-readable reason, and every surface renders it the same way, without
knowing which operation produced it.

The rest is behavioural: what the operations return, what the plan and the
steps say, what happens when an approval is granted for one set of
arguments and spent on another, and what a page of the event log says about
where a client resumes from.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import inspect
import json
import re
import subprocess
import sys
import threading
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from deadline_support import bounded_run
from feedback_chain_fixtures import ChainEnv, a_comment, build_chain
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy import text as sql_text
from sqlalchemy.exc import IntegrityError
from store_support import StoreEnv, ensure_workspace, make_source_id
from store_support import env as _shared_env
from test_analysis_report_render import (
    _read_docx,
    _read_html,
    _read_markdown,
    _read_pdf,
    _read_pdf_unicode,
    _the_snapshot_a_form_states,
    needs_cjk_font,
)

from labcairn.analysis.manifest import (
    FileRef,
    RenderEnvironment,
    ReproducibilityManifest,
    build_figure_receipt,
    canonical_digest,
    write_manifest,
)
from labcairn.application import (
    ApplicationContext,
    ApplicationRefusal,
    ApplicationRefusedError,
    ApprovalRequest,
    ApprovalUse,
    EventPage,
    Result,
    StageOutcome,
    StageRequest,
    consume_approval,
    create_task,
    grant_approval,
    inspect_source,
    list_artifacts,
    list_sources,
    list_tasks,
    read_artifact,
    read_events,
    read_plan,
    read_steps,
    read_task_state,
    reconcile_abandoned,
    render_report,
    request_approval,
    resolve_abandoned,
    run_stage,
)
from labcairn.application import chain as chain_layer
from labcairn.application import guidance as guidance_layer
from labcairn.application import records as records_layer
from labcairn.application import reports as report_layer
from labcairn.application import roles as roles_layer
from labcairn.application.events import MAX_EVENT_LIMIT, MIN_EVENT_LIMIT
from labcairn.application.reports import ReportRequest
from labcairn.application.round_plan import ROUND_PLAN_ID, RoundStage, round_plan_digest
from labcairn.core.ids import ApprovalId, OperationId, RunId, SourceId, TaskId, new_id
from labcairn.db.materials import ExtractedTextRow, put_source, put_source_texts
from labcairn.db.models import (
    AgentRoleSpecRow,
    EditActionRow,
    GuidanceRuleCounterexampleRow,
    GuidanceRuleRow,
    GuidanceRuleSourceRow,
    PaperProjectRow,
    PaperVersionRow,
    ReplyRow,
    ResponseLinkRow,
)
from labcairn.db.repository import count_events, events_after, list_operations
from labcairn.evidence.record import EvidenceRecord
from labcairn.evidence.states import EvidenceCreator, EvidenceKind, VerificationStatus
from labcairn.evidence.store import append_record
from labcairn.material.addressing import render_locator_key
from labcairn.papers.feedback import FeedbackEvent, record_feedback, set_issue_key
from labcairn.reports.receipt import (
    ArtifactKind,
    ArtifactProducerKind,
    ArtifactReceipt,
    DerivationRef,
    DerivationTargetKind,
)
from labcairn.roles.models import FORBIDDEN_ACTIONS
from labcairn.runtime.event import Event, EventStreamRequest, EventType
from labcairn.runtime.lifecycle import Stage, StageStatus, TaskGoal
from labcairn.runtime.operation import ApprovalState, Operation, OperationState
from labcairn.security.approval import ApprovalLedger, content_hash
from labcairn.security.capabilities import CapabilityId
from labcairn.security.policy import Permission, PermissionPolicy, Rule
from labcairn.sources.locators import ComputationLocator, TextLocator
from labcairn.sources.source import Source, SourceKind, SourceReadability
from labcairn.workspace.roots import Workspace

pytestmark = pytest.mark.integration

# pytest resolves a fixture by the parameter name in a test's signature, so the
# shared `env` fixture must be bound under that name here.
env = _shared_env

_MOMENT = datetime(2026, 1, 1, tzinfo=UTC)
_HASH = "b" * 64


# --------------------------------------------------------------------------- #
# the policies
# --------------------------------------------------------------------------- #


def _allow_all() -> PermissionPolicy:
    """A policy that allows everything, so a test can vary one thing at a time."""
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


def _deny_all() -> PermissionPolicy:
    """A policy that denies everything."""
    return PermissionPolicy.from_rules([Rule(effect=Permission.DENY, pattern="**")])


def _ask_all() -> PermissionPolicy:
    """A policy that asks about everything, which is a question, not a denial."""
    return PermissionPolicy.from_rules([Rule(effect=Permission.ASK, pattern="**")])


# --------------------------------------------------------------------------- #
# the environment
# --------------------------------------------------------------------------- #


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    """A workspace with a source directory in it."""
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


def _source(source_id: str, relative_path: str) -> Source:
    """A valid source, for the ledger."""
    return Source(
        source_id=source_id,
        kind=SourceKind.CSV,
        display_name=f"Material {source_id}",
        relative_path=relative_path,
        content_sha256=_HASH,
        size_bytes=12,
        readability=SourceReadability.READABLE,
        ingested_at=_MOMENT,
    )


def _make_context(
    env: StoreEnv,
    workspace_root: Path,
    policy: PermissionPolicy,
    *,
    ledger: ApprovalLedger | None = None,
    bound_sources: tuple[SourceId, ...] = (),
    title: str = "Test task",
) -> ApplicationContext:
    """A context for a task that exists, under the policy the test wants.

    The task is made under an allowing policy whatever the test's policy is,
    because the test is about what happens *after* the task exists.
    """
    store = env.store()
    created = create_task(
        store=store,
        policy=_allow_all(),
        workspace_root=workspace_root,
        title=title,
        goal=TaskGoal(
            objective="Establish whether the observation holds.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        source_dirs=(workspace_root / "materials",),
        bound_source_ids=bound_sources,
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=policy,
        ledger=ledger if ledger is not None else ApprovalLedger(),
    )


def _stage_request(
    *,
    stage_name: str = "intake",
    capability: CapabilityId = CapabilityId.ANALYSIS_RUN,
    arguments: Mapping[str, Any] | None = None,
    root_id: str = "source:0",
    resource_key: str = "one.csv",
    run_id: RunId | None = None,
    approval_id: ApprovalId | None = None,
) -> StageRequest:
    """A stage run over a file in the source root."""
    return StageRequest(
        stage_name=stage_name,
        capability=capability,
        arguments=arguments
        if arguments is not None
        else {"operator_id": "mean", "recipe": "recipe.json", "parameters": {}},
        root_id=root_id,
        resource_key=resource_key,
        run_id=run_id,
        approval_id=approval_id,
    )


def _work(resource: object) -> StageOutcome:
    """A stage's work that succeeds and produces nothing."""
    del resource
    return StageOutcome(output_hashes=(_HASH,))


def _stage_named(context: ApplicationContext, name: str) -> Stage:
    """The stored stage with that name, read back out of the database.

    Read back rather than taken from the object the layer returned: a fix that
    corrected the object and left the row alone would look right from here.
    """
    matches = [stage for stage in read_task_state(context).stages if stage.name == name]
    assert len(matches) == 1, f"expected exactly one stage named {name!r}, found {matches}"
    return matches[0]


def _write_a_stage_row(
    env: StoreEnv,
    *,
    task_id: TaskId,
    run_id: RunId,
    status: str,
    reason: str | None,
) -> str:
    """Write a stage row the model would never build, and report the refusal.

    Returns the refusal's message, or fails if the database accepted the row.
    Written on the fixture's own session rather than a second one, because the
    store takes the write lock before it reads, and a second connection would
    wait for that lock rather than fail fast. Rolled back rather than
    committed, so a row the schema *does* accept does not stay in the store.
    """
    try:
        env.session.execute(
            sql_text(
                "INSERT INTO stages (stage_id, task_id, run_id, name, status, "
                "input_hashes, output_hashes, blocked_reason, schema_version) "
                "VALUES (:stage_id, :task_id, :run_id, 'illegal', :status, "
                "'[]', '[]', :reason, 1)"
            ),
            {
                "stage_id": str(new_id()),
                "task_id": str(task_id),
                "run_id": str(run_id),
                "status": status,
                "reason": reason,
            },
        )
    except IntegrityError as error:
        return str(error)
    finally:
        env.session.rollback()
    raise AssertionError(f"the database accepted a stage row with status {status!r}")


def _assert_refused(
    call: Callable[[], object], reason: ApplicationRefusal
) -> ApplicationRefusedError:
    """Run *call*, and insist it refused for *reason*."""
    with pytest.raises(ApplicationRefusedError) as caught:
        call()
    assert caught.value.reason is reason
    return caught.value


# --------------------------------------------------------------------------- #
# the guard: the layer is the only way to the store
# --------------------------------------------------------------------------- #


#: The modules that may reach the store's readers or its rows.
#:
#: The store package is the store. The application package is the layer. The
#: rest **predate** the layer: they are merged, accepted code that the layer
#: was added on top of and that this task may not rewrite. They are recorded
#: here rather than tolerated, so that the set is a decision somebody made
#: rather than a drift nobody noticed.
_ALLOWED_STORE_READERS = frozenset(
    {
        # The store itself.
        "labcairn.db",
        # The artifact ledger's storage. A store module like `materials`: the
        # ledger's facade reaches it through the ``ArtifactLedgerStore`` seam,
        # so a surface still goes through the ledger — and the skills layer's
        # write-time and read-time checks — rather than reaching the table.
        "labcairn.db.ledger",
        "labcairn.db.materials",
        "labcairn.db.models",
        "labcairn.db.repository",
        "labcairn.db.session",
        # The layer.
        "labcairn.application.approvals",
        "labcairn.application.artifacts",
        "labcairn.application.context",
        "labcairn.application.events",
        # The home workbench's application module: the paper-project and
        # round facts the home lists, and its own conversations. It reads
        # and writes only those rows; no material read passes through it.
        "labcairn.application.home",
        # The one title derivation the home's project cards and the task
        # switcher share: it reads the version, source and extracted-text
        # rows to name a manuscript by its own first paragraph. It writes
        # nothing, and it is the same read the home already made.
        "labcairn.application.titles",
        # The project-task resolver shared by the home's project cards and
        # the review/apply round: it resolves a project's own task id from
        # the project, version and task rows (and the layer's import jobs)
        # read-only. It writes nothing and reads no material.
        "labcairn.application.project_tasks",
        # The skills library's application module and its table definition:
        # the skill rows, the three style-count tables and the round's
        # selection. They read and write only those rows; distillation asks
        # the policy on every version before it reads the first one, and no
        # other operation here reads material.
        "labcairn.application.skill_library",
        # The multi-project home's workspaces: the read the home's groups
        # are drawn from and the CLI-first write that makes a workspace. It
        # reads and writes only the ``workspaces`` rows and the grouped
        # project count; no material read passes through it.
        "labcairn.application.workspaces",
        "labcairn.skill_library.models",
        # The mentor's consent (the curation runbook's O2). It reads and
        # writes only the consent rows and the skill rows a withdrawal
        # retires, and asks the project and version tables through their own
        # readers; no material read passes through it, and the distillation
        # it gates is the library module above.
        "labcairn.application.skill_consent",
        # The account system's own boundary: organizations, accounts,
        # memberships, invitations, verification codes and sessions. It
        # reads and writes only those rows, and its session rule is the
        # guard every account operation goes through; no material read
        # passes through it.
        "labcairn.accounts.models",
        "labcairn.accounts.service",
        # The mentor line's layer: the guidance memory's rules, the role
        # contracts, and the chain's own facts. They are the operations the
        # mentor line's modules call, so the memory, the contracts and the
        # chain are reached in one place and a guard applied there reaches
        # every caller -- which is what LC-P2-11 and LC-P2-12's own modules
        # no longer being in this list means.
        "labcairn.application.chain",
        "labcairn.application.guidance",
        "labcairn.application.roles",
        # A layer operation like the readers beside it: it answers through the
        # store's own readers and writes through ``db.materials``, and its
        # import of ``LOCAL_USER_ID`` is the actor of a surface operation.
        "labcairn.application.evidence",
        "labcairn.application.material_ingestion",
        # The version graph's writer. It answers through the store's own
        # readers and writes through the store's own writers, exactly as the
        # operations beside it do; LC-P2-09 T00 added it.
        "labcairn.application.papers",
        "labcairn.application.records",
        # LC-P3-03's revision loop: an operation in the application layer,
        # reading the store's own source/artifact readers and event writer to
        # bind the import receipt, the independent copy and the publication
        # receipt into one loop. Every effect of the loop goes through the
        # layer's consent and stage machinery; it is recorded here because a
        # module that reaches the store must be named.
        "labcairn.application.revision_loop",
        # The manuscript import state machine (Wave 2). It records each
        # import step and its outcome in the store's own rows, and reads the
        # workspace's source root through the store's readers; it is a layer
        # operation like the readers beside it, and no surface reaches the
        # store through it without the layer's context.
        "labcairn.application.imports",
        # Phase 4's review workbench (LC-P4-CAP). The workbench's reads and
        # writes: the opinions with their stored suggestions and decisions,
        # the manuscript paragraphs, and the apply step that hands the
        # stored, approved set to the binding. It asks the material
        # permission where the material is named (the same posture as
        # ``labcairn.papers.feedback`` beside it), and the apply step's
        # effects run through the binding's own consent, duplicate and
        # staleness guards. It is recorded here because a module that
        # reaches the store must be named.
        # The pilot's in-system issue record: its HTTP routes were removed
        # with the multi-source learning page, but the module remains for
        # the pilot runbook's closed vocabulary and still reaches the
        # store's models. It is recorded here because a module that reaches
        # the store must be named.
        "labcairn.application.issues",
        "labcairn.application.review",
        # The paper-project listing and the round reads. The review
        # workbench and the home read through it; it is recorded here
        # because a module that reaches the store must be named.
        "labcairn.application.trajectory",
        # Phase 4 (P4-CAP, real-model loop). The suggestion loop reads the
        # version's pending opinions and writes its own run row and the
        # suggestions it produced; a real run spends the approvals the
        # request names. It is recorded here because a module that reaches
        # the store must be named.
        "labcairn.application.model_suggestions",
        # ADR-0002's probe record. The store-backed implementation of the
        # provider layer's ``ProbeCache``: one row per
        # ``(endpoint, model, protocol)``, holding what a probe observed of
        # one endpoint. It reaches the store for its own table and for
        # nothing else -- no task state, no event, no approval -- so it is
        # recorded here because a module that reaches the store must be
        # named.
        "labcairn.application.probe_records",
        # Phase 4 (P4-CAP §7.4). The round's quality checks read the closed
        # manifest, the opinions, the stored suggestions and the drafts'
        # digests, and report per-check facts; they write nothing. It is
        # recorded here because a module that reaches the store must be
        # named.
        "labcairn.application.quality_checks",
        # The scholarly-identifier shelf (LC-P2-17). Its operations are layer
        # operations like the writers beside it: each evaluates the policy
        # about the task's own area before it touches the store, and the
        # identifier rows are the task's own data. It is recorded here
        # because a module that reaches the store must be named.
        "labcairn.application.identifiers",
        "labcairn.application.sources",
        "labcairn.application.stages",
        "labcairn.application.tasks",
        # The mentor-trajectory line's layer. ``labcairn.papers`` is the
        # application layer for the paper domain -- its own docstring says
        # so -- and the feedback chain's operations live there: they are the
        # chain's *operations*, not surfaces, and **every one of them
        # evaluates the policy before it touches the store**, which is the
        # property this guard exists to protect. They are recorded here
        # because a module that reaches the store must be named.
        "labcairn.papers.assessments",
        "labcairn.papers.binding",
        "labcairn.papers.chain",
        "labcairn.papers.edits",
        "labcairn.papers.feedback",
        # LC-P3-04's binding: the comment-to-revision loop. It is the paper
        # domain's operation rather than a surface, and like the chain's
        # operations beside it **it asks the policy about the material before
        # it reads a byte of it** -- the opinions are read through
        # ``record_feedback``, and the rows it mints from the approval
        # records go through the store's own writers with the grant check
        # asked explicitly. It is recorded here because a module that
        # reaches the store must be named.
        # The reply's writer: one row per exchange a response document
        # holds -- a reviewer's objection and the authors' answer. It is
        # the paper domain's operation rather than a surface, and like the
        # chain's operations beside it **it asks the policy about the
        # material before it reads a byte of it** -- which is the property
        # this guard exists to protect. It is recorded here because a
        # module that reaches the store must be named.
        "labcairn.papers.replies",
        "labcairn.papers.responses",
        # ADR-0014's document model, and the writer that closes the seam
        # between LC-P2-07's reader and the store: one row per tracked
        # change a manuscript records, with its text, its address, its
        # author and its date. It is the paper domain's operation rather
        # than a surface, and like the chain's operations beside it **it
        # asks the policy about the material before it reads a byte of
        # it** -- which is the property this guard exists to protect. It
        # is recorded here because a module that reaches the store must be
        # named.
        "labcairn.papers.revisions",
        # LC-P3-07's diagnostics packager (2026-11-14). It reads the store's
        # own readers (``list_operations``, ``events_after``, ``list_artifacts``)
        # to assemble the allowlisted facts, and it mints no row: an allowlist
        # field exists because the collector named it, so a field that could
        # hold arbitrary text is a field a future caller will fill from
        # ``str(exc)``. It is recorded here because a module that reaches the
        # store must be named.
        "labcairn.diagnostics.package",
        # Phase 5.2's physical store resolver and deployment context. They
        # construct sessions and select one organization's file; tenant reads
        # and writes still go through the application layer after resolution.
        "labcairn.hosted.service",
        "labcairn.hosted.stores",
        # The operator's curation batch (the runbook's O1). It resolves the
        # organization's store through ``hosted.stores`` and *calls* the
        # layer's writers — ``record_project``, ``record_version``,
        # ``record_edge``, ``record_revision_events``,
        # ``record_edits_from_revisions``, ``ingest_material`` — for every
        # row it writes. The store handle and the ledger handle it holds are
        # what those operations are handed; it reads one row of its own
        # (whether the organization holds a task) through the store's own
        # session, before any chain row exists.
        "labcairn.hosted.ingestion",
        # Predate the layer.
        "labcairn.analysis.service",
        "labcairn.recovery.approvals",
        "labcairn.recovery.executor",
        "labcairn.recovery.persistence",
        "labcairn.recovery.reconciliation",
        "labcairn.recovery.resume",
        "labcairn.recovery.stages",
    }
)


def _modules_touching_the_store(package_root: Path) -> set[str]:
    """The modules that import the store's readers or the store's rows.

    Parsed rather than grepped: a docstring that *names* ``labcairn.db.models``
    is not an import of it, and a guard that counted prose would be a guard
    that could be satisfied by a comment.
    """
    found: set[str] = set()
    for path in sorted((package_root / "src" / "labcairn").rglob("*.py")):
        relative = path.relative_to(package_root / "src").with_suffix("")
        parts = list(relative.parts)
        if parts[-1] == "__init__":
            parts.pop()
        module = ".".join(parts)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            imported: list[str] = []
            if isinstance(node, ast.Import):
                imported = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported = [node.module]
            if any(name in ("labcairn.db.repository", "labcairn.db.models") for name in imported):
                found.add(module)
    return found


def test_no_module_outside_the_layer_reaches_past_it(repo_root: Path) -> None:
    """The layer is the only way to the store, and the exceptions are recorded.

    A surface that imported the store's readers could read the task state
    without the capability model, and a guard applied to an operation would
    apply to seven of the eight callers. This test is what keeps that from
    happening by accident: a new module that reaches the store fails here,
    and the failure says what the recorded set is.
    """
    touching = _modules_touching_the_store(repo_root)
    unexpected = touching - _ALLOWED_STORE_READERS
    assert not unexpected, (
        "these modules reach the task store from outside the application layer: "
        f"{sorted(unexpected)}. The layer exists so that a guard applied to an "
        "operation applies to every caller; a module that reads the store directly "
        "is a caller the guard does not reach. Add it to "
        "_ALLOWED_STORE_READERS only if it predates the layer, and say why."
    )


def test_the_layer_itself_reads_and_writes_through_the_store(repo_root: Path) -> None:
    """The guard is not vacuous: the layer really does use the store.

    Without this, a layer that stopped touching the store would satisfy the
    guard above for the wrong reason.

    **And the mentor line's own layer is in the set.** The three modules
    that hold the guidance memory's rules, the role contracts and the
    chain's facts are named in the recorded set above, and **a recorded
    name that reached nothing would be a recorded name that says nothing**:
    a layer operation that stopped touching the store would leave the
    guard satisfied for the wrong reason, exactly as an emptied layer
    would.
    """
    touching = _modules_touching_the_store(repo_root)
    assert "labcairn.application.events" in touching
    assert "labcairn.application.records" in touching
    assert "labcairn.application.tasks" in touching
    assert "labcairn.application.chain" in touching
    assert "labcairn.application.guidance" in touching
    assert "labcairn.application.roles" in touching


def test_the_recipe_precheck_is_listed_as_a_pre_consent_operation(repo_root: Path) -> None:
    """The recipe precheck names no capability because it asks none.

    ``check_chart_recipe`` reads a recipe through path admission before the
    form asks a human for consent; it spends no approval and asks no policy
    capability. The table row says so, and the source confirms it.
    """
    import labcairn.application as application

    assert "check_chart_recipe" in application.__all__
    row = _table_row_for("check_chart_recipe")
    assert "pre-consent" in row
    assert not re.findall(r"`([a-z]+\.[a-z]+)`", row)
    asked = _consent_capabilities_of(
        repo_root / "src" / "labcairn" / "application" / "analysis.py",
        "check_chart_recipe",
    )
    assert asked == frozenset()


def test_the_capability_table_covers_every_operation_the_layer_exports() -> None:
    """The table is the layer's account of itself, and it does not lag.

    The layer's docstring carries a table of its operations and the
    permission each one answers to. **A table that lags is a table that
    says something false**: an operation that is exported but not listed is
    an operation whose permission a reader cannot look up, and the table is
    what a reader trusts about the layer's boundary. Four operations were
    missing from it when this witness was written, which is the size of the
    drift a reader would have had to notice alone.

    So the two are compared **both ways**. The first direction catches an
    operation nobody wrote down; the second catches a row left behind by an
    operation that was renamed away — and the second matters as much as the
    first, because a row that names an operation the package no longer has
    is a row that describes a boundary that is not there.
    """
    import labcairn.application as application

    exported = {
        name for name in application.__all__ if inspect.isfunction(getattr(application, name))
    }
    listed = set(
        re.findall(
            r"^``([a-z][a-z0-9_]*)``",
            application.__doc__ or "",
            re.MULTILINE,
        )
    )
    assert exported <= listed, (
        "these operations are exported but the capability table does not list "
        f"them: {sorted(exported - listed)}"
    )
    assert listed <= set(application.__all__), (
        "the capability table lists operations the package does not export: "
        f"{sorted(listed - set(application.__all__))}"
    )


#: The import orders the guard walks, each in a process of its own. Module
#: level so the coverage witness reads the very tuple the guard iterates.
_IMPORT_ORDERS: tuple[tuple[str, ...], ...] = (
    ("labcairn.roles.models", "labcairn.application"),
    ("labcairn.application", "labcairn.roles.models"),
    ("labcairn.roles.spec", "labcairn.guidance.distil"),
    ("labcairn.guidance.distil", "labcairn.roles.spec"),
    ("labcairn.roles.critique", "labcairn.roles.models"),
    ("labcairn.roles.guidance", "labcairn.guidance.retrieval"),
)

#: The orders the guard is *supposed* to walk, written out a second time and
#: deliberately not derived from :data:`_IMPORT_ORDERS`. A coverage witness
#: whose expectation is computed from the thing it checks moves the goalposts
#: with the code: swap one order in :data:`_IMPORT_ORDERS` for another and a
#: derived expectation swaps with it, so the guard stays green while a corner
#: of the graph goes unprobed. This literal is what that swap is measured
#: against, which is why it is spelled out rather than reused.
_EXPECTED_IMPORT_ORDERS: frozenset[str] = frozenset(
    {
        "labcairn.roles.models; labcairn.application",
        "labcairn.application; labcairn.roles.models",
        "labcairn.roles.spec; labcairn.guidance.distil",
        "labcairn.guidance.distil; labcairn.roles.spec",
        "labcairn.roles.critique; labcairn.roles.models",
        "labcairn.roles.guidance; labcairn.guidance.retrieval",
    }
)

#: The import orders actually probed, as ``"; ".join`` spelled them. Module
#: level because the probes run in a thread pool: the record is what lets a
#: witness show that every declared order was walked, not merely that the
#: probes that ran all happened to pass.
_PROBED_IMPORT_ORDERS: set[str] = set()
_PROBED_IMPORT_ORDERS_LOCK = threading.Lock()


def _import_order_label(order: tuple[str, ...]) -> str:
    """How an order is spelled in the probe record and in a child's ``-c``."""
    return "; ".join(order)


def _record_probed_import_order(label: str) -> None:
    """Note that *label* was probed, from any thread."""
    with _PROBED_IMPORT_ORDERS_LOCK:
        _PROBED_IMPORT_ORDERS.add(label)


def _probed_import_orders() -> frozenset[str]:
    """The import orders probed so far, as a snapshot safe to read mid-run."""
    with _PROBED_IMPORT_ORDERS_LOCK:
        return frozenset(_PROBED_IMPORT_ORDERS)


def _probe_import_order(
    repo_root: Path, order: tuple[str, ...]
) -> subprocess.CompletedProcess[str]:
    """Import *order* in a process of its own, record it, and hand back what it saw.

    The order is recorded before it runs, so that *starting* an order is what
    counts as probing it: an order whose probe hangs or fails is still an order
    that was probed, and the coverage witness reads the record without waiting
    on the subprocesses.
    """
    _record_probed_import_order(_import_order_label(order))
    program = "; ".join(f"import {name}" for name in order)
    return bounded_run(
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        # **Both halves of the pipe are stated, and they agree.** The child
        # is told to write UTF-8 and the parent decodes UTF-8. Pinning only
        # the parent's half would turn the failure around rather than fix
        # it: a child that writes the machine's code page (cp936 on this
        # machine) read as UTF-8 fails the same way.
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        env=python_child_environment(),
        cwd=repo_root,
    )


def _run_import_order_probes(
    repo_root: Path, orders: tuple[tuple[str, ...], ...]
) -> list[tuple[str, subprocess.CompletedProcess[str]]]:
    """Probe every *order* in parallel, each in a process of its own.

    **The orders are independent, so they run in parallel — and each is still a
    process of its own.** A cycle is a property of the graph, not of the order
    the probes happen to be started in: no order's probe imports another
    order's modules, so starting them together cannot hide a cycle that
    starting them apart would have found. What parallelism takes here is wall
    clock and nothing else; measured on 2026-12-04 it took the guard below from
    12.17s to about a third of that on this machine, and the guard it holds is
    the same guard.
    """
    with ThreadPoolExecutor(max_workers=len(orders)) as pool:
        finished = list(pool.map(lambda order: _probe_import_order(repo_root, order), orders))
    return [
        (_import_order_label(order), done) for order, done in zip(orders, finished, strict=True)
    ]


def test_the_layer_and_the_mentor_line_import_in_any_order(repo_root: Path) -> None:
    """The import graph has no cycle, and the order a process imports in does not decide it.

    **A cycle is invisible in the code and fatal in one order.** The
    mentor line's contract types live in :mod:`labcairn.roles.models`,
    that module reaches for the layer's refusal vocabulary at import time,
    and the layer's own operations read those contract types — so the three
    are a circle, and which side of it breaks depends on **which module a
    process happens to import first**. The suite happened to import the
    contract module first, and the whole suite died in collection; another
    order would have died in a different place, and an order that imported
    the layer first would have passed. **A test that passes in the order it
    happens to use is not a test of the graph.**

    So each order is imported in a process of its own, and the refusal is
    the one that names the cycle: *"cannot import name ... from partially
    initialized module"*.
    """
    results = _run_import_order_probes(repo_root, _IMPORT_ORDERS)
    failures = [(order, finished) for order, finished in results if finished.returncode != 0]
    assert not failures, (
        "these import orders failed, which means the import graph has cycles that "
        "these orders walk into:\n"
        + "\n".join(
            f"importing {order} failed:\n{finished.stderr.strip()}" for order, finished in failures
        )
    )

    # **And the guard walked every order it is supposed to, not merely some.**
    # The loop above passes when the probes that ran all succeeded and says
    # nothing about how many orders it walked: narrow ``_IMPORT_ORDERS`` to its
    # first entry, or drop one, and the failure assertion stays green while
    # whole corners of the graph go unprobed. The record the probes leave is
    # compared **as a set, not a count** — a count is satisfied by swapping one
    # order for another and leaving the total the same — and against
    # :data:`_EXPECTED_IMPORT_ORDERS`, the hand-written list, rather than a set
    # derived from ``_IMPORT_ORDERS``: a derived expectation would swap with the
    # code and hide exactly that swap.
    probed = _probed_import_orders()
    missing = _EXPECTED_IMPORT_ORDERS - probed
    assert not missing, (
        "the guard never probed import orders it is supposed to, so a cycle only "
        f"those orders would reach goes unseen: {sorted(missing)}"
    )


def _first_party_modules(repo_root: Path) -> list[str]:
    """Every module under `src/labcairn`, spelled as a process would import it."""
    root = repo_root / "src" / "labcairn"
    names: list[str] = []
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        parts = list(path.relative_to(root).parts)
        if parts[-1] == "__init__.py":
            parts = parts[:-1]
        else:
            parts[-1] = parts[-1][: -len(".py")]
        names.append(".".join(("labcairn", *parts)))
    return names


def test_every_first_party_module_can_be_imported_first(repo_root: Path) -> None:
    """**Any** module may be the first thing a process loads — every one is tried.

    The test above names the orders that once bit. **A remembered list of pairs
    is a witness to those pairs, not to the graph**, and it is how this project
    keeps re-finding the same class of bug: `labcairn.papers.revisions` could
    not be imported first at all — the writer's own `from labcairn.application
    import consent` ran the layer's aggregator, which imported
    :mod:`labcairn.application.chain`, which asked the half-initialised writer
    for ``read_paragraph_context``, a name its body had not reached yet — and
    **not one of the listed pairs starts with a module the writer imports**.
    The suite was green because it collects a file that loads the layer first,
    so by the time the writer appeared it was already in `sys.modules`. Order
    hid it; that is the whole failure mode the test above describes in words.

    **So the claim is enumerated, not sampled**: one fresh interpreter per
    module, in parallel, and each one must both import and **resolve inside
    this checkout** — a probe that quietly measures the main checkout's source
    would prove nothing about the tree under test, which is the trap a worktree
    walks into when its `PYTHONPATH` is not set.
    """
    import sys
    from concurrent.futures import ThreadPoolExecutor

    source_root = (repo_root / "src").resolve()
    modules = _first_party_modules(repo_root)
    assert len(modules) > 150, (
        f"only {len(modules)} modules were found to probe, which means the "
        f"enumeration is not covering the package and the witness is hollow"
    )

    def probe(name: str) -> str | None:
        # **`importlib`, not `import ... as _m`.** The shorthand binds whatever
        # attribute the parent package holds under that name, and
        # `labcairn.reports.render` holds a *function* called `resolve` that
        # shadows its own submodule — so `import ... as` yields a function with
        # no `__file__` and the probe reports a cycle that is not there.
        # `sys.modules` is the one place the module itself is found.
        program = (
            "import importlib, sys;"
            f"importlib.import_module({name!r});"
            f"print(getattr(sys.modules[{name!r}], '__file__', ''))"
        )
        finished = bounded_run(
            [sys.executable, "-c", program],
            capture_output=True,
            text=True,
            # **Both halves of the pipe are stated, and they agree.** The child
            # prints the module's own path, which on a checkout under a path
            # with Chinese characters holds characters the machine's code page
            # cannot spell — so the child's write side is pinned to UTF-8 and
            # the parent's decode is UTF-8. See `tests/child_encoding.py`.
            encoding=PYTHON_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            env=python_child_environment(),
            cwd=repo_root,
        )
        if finished.returncode != 0:
            tail = (finished.stderr.strip().splitlines() or ["no stderr reported"])[-1]
            return f"{name} cannot be imported first — {tail}"
        landed = finished.stdout.strip()
        if landed and not Path(landed).resolve().is_relative_to(source_root):
            return (
                f"{name} resolved to {landed}, outside {source_root}; this run is "
                "measuring another tree — put this checkout's src first on PYTHONPATH"
            )
        return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        problems = [problem for problem in pool.map(probe, modules) if problem]

    assert not problems, "these modules cannot be the first import of a process:\n" + "\n".join(
        problems
    )


# --------------------------------------------------------------------------- #
# the consent
# --------------------------------------------------------------------------- #


def test_creating_a_task_is_denied_by_a_deny_policy(env: StoreEnv, workspace_root: Path) -> None:
    """The one operation with no approval to bind is still gated.

    Creating a task has nothing to be approved against -- an approval is
    scoped to a task and the task does not exist yet -- so its consent is the
    policy's verdict and the policy's verdict alone.
    """
    _assert_refused(
        lambda: create_task(
            store=env.store(),
            policy=_deny_all(),
            workspace_root=workspace_root,
            title="Refused task",
            goal=TaskGoal(
                objective="Establish whether the observation holds.",
                success_criterion="A cited answer.",
            ),
            source_dirs=(workspace_root / "materials",),
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )


def test_the_callers_path_argument_cannot_change_what_the_policy_judged(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The arguments and the verdict cannot name different things.

    The capability's ``path`` is taken from the resource the operation
    addresses, not from the caller. A caller that could put a different path
    in the arguments would have the policy say yes about one file while the
    operation went on to name another, and the approval's digest would cover
    the wrong one.

    The two runs differ only in the path the caller supplied, and their
    digests are equal because the caller's path was not in the digest.
    """
    context = _make_context(env, workspace_root, _allow_all())
    honest = run_stage(context, _stage_request(), _work, now=_MOMENT)
    lying = run_stage(
        context,
        _stage_request(
            arguments={
                "path": "other.csv",
                "operator_id": "mean",
                "recipe": "recipe.json",
                "parameters": {},
            }
        ),
        _work,
        now=_MOMENT,
    )
    assert honest.operation.args_digest == lying.operation.args_digest


def test_reading_the_task_state_is_denied_by_a_deny_policy(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A policy that denies the capability stops the read."""
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(lambda: read_task_state(context), ApplicationRefusal.PERMISSION_DENIED)


def test_listing_the_tasks_is_denied_by_a_deny_policy(env: StoreEnv, workspace_root: Path) -> None:
    """Listing is a read of the task area, and it is gated like any other."""
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(lambda: list_tasks(context), ApplicationRefusal.PERMISSION_DENIED)


def test_listing_the_artifacts_is_denied_by_a_deny_policy(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The artefact list is gated like the others."""
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(lambda: list_artifacts(context), ApplicationRefusal.PERMISSION_DENIED)


def test_reading_the_plan_is_denied_by_a_deny_policy(env: StoreEnv, workspace_root: Path) -> None:
    """The plan is a read of the task's own record, and it is gated."""
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(lambda: read_plan(context), ApplicationRefusal.PERMISSION_DENIED)


def test_reading_the_steps_is_denied_by_a_deny_policy(env: StoreEnv, workspace_root: Path) -> None:
    """The steps are gated like the plan."""
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(lambda: read_steps(context), ApplicationRefusal.PERMISSION_DENIED)


def test_inspecting_a_source_is_denied_by_a_deny_policy(
    env: StoreEnv, workspace_root: Path
) -> None:
    """Reading supplied material is gated."""
    source_id = str(make_source_id("materials/one.csv"))
    put_source(env.session, _source(source_id, "materials/one.csv"))
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(
        lambda: inspect_source(context, source_id),
        ApplicationRefusal.PERMISSION_DENIED,
    )


def test_a_denied_policy_means_the_work_never_runs(env: StoreEnv, workspace_root: Path) -> None:
    """The consent comes before the effect, not after it.

    The work records that it ran; a refusal that arrived afterwards would
    leave the effect done and the caller told it was refused, which is the
    worst of the two answers.
    """
    context = _make_context(env, workspace_root, _deny_all())
    ran: list[object] = []

    def work(resource: object) -> StageOutcome:
        ran.append(resource)
        return StageOutcome()

    _assert_refused(
        lambda: run_stage(context, _stage_request(), work),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    assert ran == []


def test_a_denied_policy_records_the_denial_and_attempts_nothing(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A policy denial leaves a record of itself, and nothing else.

    The denial is written as an operation in state ``denied`` with the event
    that describes it, so the operator can see that a write was refused and
    why. What it does not leave is anything that could be mistaken for a
    partial success: no attempt was begun, no effect was confirmed, and the
    stage did not complete — the record says the effect never happened.

    **The refusal vocabulary is not a catch-all.** Every other refusal still
    writes nothing at all, and that is the witness in
    ``tests/test_operation_states.py``.
    """
    context = _make_context(env, workspace_root, _deny_all())
    before = count_events(env.session, context.task_id)
    _assert_refused(
        lambda: run_stage(context, _stage_request(), _work),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    written = events_after(env.session, context.task_id, after_seq=before)
    assert [event.type for event in written] == [
        EventType.RUN_STARTED,
        EventType.STAGE_ENTERED,
        EventType.OPERATION_DENIED,
    ]
    operations = list_operations(env.session, context.task_id)
    assert [operation.state for operation in operations] == [OperationState.DENIED]


def test_a_policy_that_asks_is_a_question_not_a_denial(env: StoreEnv, workspace_root: Path) -> None:
    """An ASK is refused as ``policy_asked``, which says the remedy is consent."""
    context = _make_context(env, workspace_root, _ask_all())
    _assert_refused(
        lambda: run_stage(context, _stage_request(), _work),
        ApplicationRefusal.POLICY_ASKED,
    )


def test_an_ask_is_answered_by_an_approval(env: StoreEnv, workspace_root: Path) -> None:
    """With an approval supplied, the ask is answered and the work runs."""
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(
            use=_use(),
            expires_at=_MOMENT.replace(hour=1),
        ),
    )
    granted = grant_approval(context, requested.approval.approval_id, now=_MOMENT)
    assert granted.approval.state is ApprovalState.GRANTED

    result = run_stage(
        context,
        _stage_request(approval_id=granted.approval.approval_id),
        _work,
        now=_MOMENT,
    )
    assert result.operation.state is OperationState.CONFIRMED
    assert result.approval is not None
    assert result.approval.state is ApprovalState.CONSUMED


def test_an_approval_for_other_arguments_is_refused(env: StoreEnv, workspace_root: Path) -> None:
    """The digest is recomputed at the moment of use.

    An approval is bound to the arguments it was granted for, so a stage run
    with different arguments is refused rather than authorised by a consent
    that was given for something else.
    """
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)

    _assert_refused(
        lambda: run_stage(
            context,
            _stage_request(
                approval_id=requested.approval.approval_id,
                arguments={"operator_id": "median", "recipe": "recipe.json", "parameters": {}},
            ),
            _work,
            now=_MOMENT,
        ),
        ApplicationRefusal.APPROVAL_REFUSED,
    )


def test_an_approval_is_spent_only_once(env: StoreEnv, workspace_root: Path) -> None:
    """One approval cannot authorise two effects."""
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)
    run_stage(
        context,
        _stage_request(approval_id=requested.approval.approval_id),
        _work,
        now=_MOMENT,
    )
    _assert_refused(
        lambda: run_stage(
            context,
            _stage_request(approval_id=requested.approval.approval_id),
            _work,
            now=_MOMENT,
        ),
        ApplicationRefusal.APPROVAL_REFUSED,
    )


def test_consuming_an_approval_spends_it(env: StoreEnv, workspace_root: Path) -> None:
    """The standalone consume is the same machinery the run path uses."""
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)
    consumed = consume_approval(
        context,
        requested.approval.approval_id,
        _use(),
        now=_MOMENT,
    )
    assert consumed.approval.state is ApprovalState.CONSUMED


def test_requesting_an_approval_for_a_denied_capability_is_refused(
    env: StoreEnv, workspace_root: Path
) -> None:
    """There is nothing to ask consent about when the policy says no."""
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(
        lambda: request_approval(
            context,
            ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )


# --------------------------------------------------------------------------- #
# the refusal
# --------------------------------------------------------------------------- #


def test_every_refusal_is_the_same_type_with_a_reason_and_a_payload(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A surface renders a refusal without knowing which operation produced it."""
    context = _make_context(env, workspace_root, _deny_all())
    refusal = _assert_refused(
        lambda: read_task_state(context),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    payload = refusal.to_payload()
    assert payload["reason"] == "permission_denied"
    assert "permission_denied" in payload["message"]
    assert refusal.detail


def test_the_refusal_reason_is_machine_readable(env: StoreEnv, workspace_root: Path) -> None:
    """The reason is an enum member, not a string somebody parses."""
    context = _make_context(env, workspace_root, _deny_all())
    refusal = _assert_refused(
        lambda: read_task_state(context),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    assert refusal.reason.value == "permission_denied"
    assert ApplicationRefusal("permission_denied") is ApplicationRefusal.PERMISSION_DENIED


# --------------------------------------------------------------------------- #
# the operations
# --------------------------------------------------------------------------- #


def test_the_task_state_carries_what_the_task_holds(env: StoreEnv, workspace_root: Path) -> None:
    """One read, one value: the task, its runs, its stages, its artefacts."""
    context = _make_context(env, workspace_root, _allow_all())
    state = read_task_state(context)
    assert state.task.task_id == context.task_id
    assert state.runs == ()
    assert state.stages == ()
    assert state.artifacts == ()
    assert state.last_event_seq >= 1


def test_the_task_state_is_serialisable_as_data(env: StoreEnv, workspace_root: Path) -> None:
    """The CLI's ``--json`` and the API's body are the same model."""
    context = _make_context(env, workspace_root, _allow_all())
    payload = read_task_state(context).model_dump_json()
    assert '"task_id"' in payload
    assert "Test task" in payload


def test_running_a_stage_records_the_run_the_stage_and_the_operation(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The stage run leaves the three records a reader needs."""
    context = _make_context(env, workspace_root, _allow_all())
    result = run_stage(context, _stage_request(), _work, now=_MOMENT)
    assert result.stage.name == "intake"
    assert result.stage.status is StageStatus.COMPLETED
    assert result.operation.state is OperationState.CONFIRMED

    state = read_task_state(context)
    assert len(state.runs) == 1
    assert len(state.stages) == 1
    assert state.stages[0].name == "intake"


def test_a_failing_stage_is_recorded_and_refused(env: StoreEnv, workspace_root: Path) -> None:
    """A failure is a refusal with a reason, and the failure is on the record."""
    context = _make_context(env, workspace_root, _allow_all())

    def work(resource: object) -> StageOutcome:
        del resource
        raise RuntimeError("the operator could not be resolved")

    _assert_refused(
        lambda: run_stage(context, _stage_request(), work, now=_MOMENT),
        ApplicationRefusal.STAGE_FAILED,
    )
    state = read_task_state(context)
    assert state.stages[0].status is StageStatus.FAILED


def test_asking_for_an_approval_parks_the_stage_with_the_reason(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A stage waiting for a human looks different from a stage that is running.

    The stage is ``BLOCKED`` and the reason is on the row, because a bare
    status cannot say *why* a stage stopped, and a reader who sees
    ``BLOCKED`` with no reason has nothing to act on.
    """
    context = _make_context(env, workspace_root, _ask_all())
    request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
        now=_MOMENT,
    )
    state = read_task_state(context)
    assert state.stages[0].status is StageStatus.BLOCKED
    assert state.stages[0].blocked_reason is not None
    assert "approval" in state.stages[0].blocked_reason
    assert state.approvals[0].state is ApprovalState.PENDING


def test_a_parked_stage_completes_when_the_approval_arrives(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The stage that was waiting for a human runs when the answer comes."""
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
        now=_MOMENT,
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)
    result = run_stage(
        context,
        _stage_request(approval_id=requested.approval.approval_id),
        _work,
        now=_MOMENT,
    )
    assert result.stage.status is StageStatus.COMPLETED
    assert result.operation.state is OperationState.CONFIRMED


def test_a_run_that_follows_an_approval_reuses_the_operation_it_was_bound_to(
    env: StoreEnv, workspace_root: Path
) -> None:
    """One piece of work, one operation, whatever the log says about it.

    The approval was asked for against an operation, and the stage that runs
    once the answer arrives is that operation and not a new one. A second row
    would put two operations in the audit log for one piece of work, and the
    log is what a reader takes the history from.

    The count is the property, and the identity is what makes it the *same*
    operation: a run that planned a fresh one would also leave a confirmed
    operation behind, so the stage would still complete and the operation
    would still be confirmed — of the wrong operation.
    """
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
        now=_MOMENT,
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)

    result = run_stage(
        context,
        _stage_request(approval_id=requested.approval.approval_id),
        _work,
        now=_MOMENT,
    )

    operations = list_operations(env.session, context.task_id)
    assert len(operations) == 1, (
        "the store holds "
        f"{len(operations)} operations for one piece of work: "
        f"{[str(operation.operation_id) for operation in operations]}"
    )
    assert operations[0].operation_id == requested.approval.operation_id, (
        "the operation the store holds is "
        f"{operations[0].operation_id}, but the approval named "
        f"{requested.approval.operation_id}"
    )
    assert result.operation.operation_id == requested.approval.operation_id, (
        "the run performed the work under "
        f"{result.operation.operation_id}, but the approval named "
        f"{requested.approval.operation_id}"
    )


def test_a_run_that_follows_an_approval_reuses_that_approvals_operation_and_not_another(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The operation the approval names, and not the one that happens to be first.

    A task can be waiting for an answer about more than one thing, and the
    store holds an operation for each of them. The stage that follows an
    approval must pick out the operation **that approval** was asked for: the
    operations are held in the order they were planned, and the one planned
    first is not the one this consent was given for.
    """
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    # Another question was put to the operator first, about another file, and
    # it is still unanswered — so its operation is the older of the two.
    request_approval(
        context,
        ApprovalRequest(use=_use("two.csv"), expires_at=_MOMENT.replace(hour=1)),
        now=_MOMENT,
    )
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1)),
        now=_MOMENT,
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)

    result = run_stage(
        context,
        _stage_request(approval_id=requested.approval.approval_id),
        _work,
        now=_MOMENT,
    )

    operations = list_operations(env.session, context.task_id)
    assert len(operations) == 2, (
        "the run planned a third operation for work that was already planned: "
        f"{[str(operation.operation_id) for operation in operations]}"
    )
    assert result.operation.operation_id == requested.approval.operation_id, (
        "the run performed the work under "
        f"{result.operation.operation_id}, which is not the operation the "
        f"approval named ({requested.approval.operation_id})"
    )


def test_a_parked_stage_that_completes_carries_no_reason(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A stage that has finished is waiting for nothing, so it says nothing.

    A stage parked for an approval carries the reason it is parked. When the
    approval arrives and the stage completes, that reason has nothing left to
    explain, and the schema pairs the two: a stage is ``blocked`` if and only
    if it carries a reason. So the reason goes when the wait ends.

    Left on the row it is a row the database refuses to write, and the refusal
    reaches the caller as a raw ``IntegrityError`` out of the middle of the
    transaction — not as a finished stage, and not as a refusal that names
    itself.
    """
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1), stage_name="intake"),
        now=_MOMENT,
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)

    # The stage has to be parked, or this test would pass without reaching the
    # transition it is about.
    parked = _stage_named(context, "intake")
    assert parked.status is StageStatus.BLOCKED
    assert parked.blocked_reason is not None

    try:
        result = run_stage(
            context,
            _stage_request(
                stage_name="intake",
                run_id=requested.operation.run_id,
                approval_id=requested.approval.approval_id,
            ),
            _work,
            now=_MOMENT,
        )
    except IntegrityError as error:
        pytest.fail(
            "finishing a parked stage raised a raw IntegrityError "
            f"({error}): the stage finished but still carried the reason it was "
            "parked with, and the database refuses a row that says both."
        )

    assert result.stage.status is StageStatus.COMPLETED
    assert result.stage.blocked_reason is None
    assert result.stage.output_hashes == (_HASH,)
    stored = _stage_named(context, "intake")
    assert stored.status is StageStatus.COMPLETED
    assert stored.blocked_reason is None
    assert stored.output_hashes == (_HASH,)


def test_a_parked_stage_that_fails_carries_no_reason(env: StoreEnv, workspace_root: Path) -> None:
    """The failure ends the wait as surely as the completion does.

    A stage that was parked and then failed has the same reason to carry none:
    it is not waiting for anything, so the reason it was parked with explains
    nothing about how it ended.
    """
    ledger = ApprovalLedger()
    context = _make_context(env, workspace_root, _ask_all(), ledger=ledger)
    requested = request_approval(
        context,
        ApprovalRequest(use=_use(), expires_at=_MOMENT.replace(hour=1), stage_name="intake"),
        now=_MOMENT,
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)

    parked = _stage_named(context, "intake")
    assert parked.status is StageStatus.BLOCKED
    assert parked.blocked_reason is not None

    def work(resource: object) -> StageOutcome:
        del resource
        raise RuntimeError("the operator could not be resolved")

    try:
        with pytest.raises(ApplicationRefusedError) as caught:
            run_stage(
                context,
                _stage_request(
                    stage_name="intake",
                    run_id=requested.operation.run_id,
                    approval_id=requested.approval.approval_id,
                ),
                work,
                now=_MOMENT,
            )
    except IntegrityError as error:
        pytest.fail(
            "failing a parked stage raised a raw IntegrityError "
            f"({error}): the stage failed but still carried the reason it was "
            "parked with, and the database refuses a row that says both."
        )
    assert caught.value.reason is ApplicationRefusal.STAGE_FAILED

    stored = _stage_named(context, "intake")
    assert stored.status is StageStatus.FAILED
    assert stored.blocked_reason is None
    assert stored.output_hashes == ()


def test_the_database_refuses_a_reason_on_a_stage_that_is_not_blocked(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The pairing is the schema's, and the schema holds both halves of it.

    The model refuses to build a stage that carries a reason while it is not
    blocked, so the only way to see the constraint is to write the row the
    model would never build. A constraint nothing can violate is a constraint
    nobody has checked — and this is the half the completion path used to
    break, by finishing a stage that still carried the reason it was parked
    with.

    The refusal is matched on the constraint's name, because a bare
    ``IntegrityError`` does not say which rule said no: a foreign key says no
    in exactly the same words.
    """
    context = _make_context(env, workspace_root, _allow_all())
    run_stage(context, _stage_request(), _work, now=_MOMENT)
    run = read_task_state(context).runs[0]

    refusal = _write_a_stage_row(
        env,
        task_id=context.task_id,
        run_id=run.run_id,
        status="completed",
        reason="still waiting for a human",
    )
    assert "ck_stages_reason_only_when_blocked" in refusal


def test_the_database_refuses_a_blocked_stage_with_no_reason(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The other half: a stage that is blocked has to say why.

    The model's own validator checks one direction of the pair — a reason
    implies a blocked stage — and the schema checks the other, because a
    reader who finds ``blocked`` with nothing to act on has been told the
    stage is waiting without being told what for.
    """
    context = _make_context(env, workspace_root, _allow_all())
    run_stage(context, _stage_request(), _work, now=_MOMENT)
    run = read_task_state(context).runs[0]

    refusal = _write_a_stage_row(
        env,
        task_id=context.task_id,
        run_id=run.run_id,
        status="blocked",
        reason=None,
    )
    assert "ck_stages_reason_only_when_blocked" in refusal


def test_the_plan_shows_the_declared_workflow_and_the_task_s_progress(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The plan is the declared workflow, with this task's place in it.

    **The name is the one this witness has always had, and what changed is which
    workflow is declared.** Until 2026-12-06 the plan answered from the report
    line's eight stages, seven of which nothing in the tree writes a row for, so
    it could only ever say that seven of eight were still waiting. The declared
    workflow is now the round this product runs, and it is four stages long.

    A stage that runs outside the declared round still does not move the plan:
    the intake stage below is the report line's own, and the steps show it.
    """
    context = _make_context(env, workspace_root, _allow_all())
    plan = read_plan(context)
    assert plan.skill_id == ROUND_PLAN_ID
    assert plan.skill_digest == round_plan_digest()
    assert [step.stage for step in plan.steps] == list(RoundStage)
    assert all(step.status is StageStatus.PENDING for step in plan.steps)

    run_stage(context, _stage_request(), _work, now=_MOMENT)
    after = read_plan(context)
    assert [step.stage for step in after.steps] == list(RoundStage)
    assert all(step.status is StageStatus.PENDING for step in after.steps)
    assert [step.stage.name for step in read_steps(context)] == ["intake"]


def test_each_completed_stage_runs_in_a_run_of_its_own(env: StoreEnv, workspace_root: Path) -> None:
    """An import and a later export are two runs, each finished in its own call.

    ``record_completed_stage`` opens a run for the effect it records and
    finishes it in the same transaction. A caller that expected the task's
    current run to be continued would find attempt two carrying the export;
    the round's effects are bounded, and each is an attempt of its own.
    """
    context = _make_context(env, workspace_root, _allow_all())
    first, imported = records_layer.record_completed_stage(
        context, stage_name="import", output_hashes=(), now=_MOMENT
    )
    second, exported = records_layer.record_completed_stage(
        context, stage_name="export", output_hashes=(), now=_MOMENT.replace(hour=1)
    )
    assert (first.attempt, second.attempt) == (1, 2)
    assert first.run_id != second.run_id
    assert (imported.run_id, exported.run_id) == (first.run_id, second.run_id)
    assert [run.status.value for run in read_task_state(context).runs] == [
        "finished",
        "finished",
    ]


def test_the_apply_step_is_read_from_both_of_the_rows_it_stands_for(
    env: StoreEnv, workspace_root: Path
) -> None:
    """Apply is two approval-gated effects, and the step says so.

    The copy has landed and the publication is waiting for its human: the step
    is waiting, and the reason is the publication row's own. A plan that read
    one row would call the apply done while its publication was still blocked,
    or waiting while its copy had landed.
    """
    context = _make_context(env, workspace_root, _allow_all())
    records_layer.record_completed_stage(
        context, stage_name="revision-copy", output_hashes=(), now=_MOMENT
    )
    request_approval(
        context,
        ApprovalRequest(
            use=_use(),
            expires_at=_MOMENT.replace(hour=1),
            stage_name="revision-publication",
        ),
        now=_MOMENT,
    )
    blocked = next(step for step in read_plan(context).steps if step.stage is RoundStage.APPLY)
    assert blocked.status is StageStatus.BLOCKED
    assert blocked.blocked_reason is not None

    records_layer.record_completed_stage(
        context, stage_name="revision-publication", output_hashes=(), now=_MOMENT
    )
    done = next(step for step in read_plan(context).steps if step.stage is RoundStage.APPLY)
    assert done.status is StageStatus.COMPLETED
    assert done.blocked_reason is None


def test_a_stage_the_round_declares_moves_the_plan_from_its_own_row(
    env: StoreEnv, workspace_root: Path
) -> None:
    """Each single-row stage is read from the row its writer writes."""
    context = _make_context(env, workspace_root, _allow_all())
    for row in ("import", "suggest", "export"):
        records_layer.record_completed_stage(context, stage_name=row, output_hashes=(), now=_MOMENT)
    plan = read_plan(context)
    assert [step.status for step in plan.steps] == [
        StageStatus.COMPLETED,
        StageStatus.COMPLETED,
        StageStatus.PENDING,
        StageStatus.COMPLETED,
    ]


def test_the_steps_show_what_the_runtime_actually_did(env: StoreEnv, workspace_root: Path) -> None:
    """The steps are the runtime's stages, with the run they belonged to."""
    context = _make_context(env, workspace_root, _allow_all())
    run_stage(context, _stage_request(), _work, now=_MOMENT)
    steps = read_steps(context)
    assert len(steps) == 1
    assert steps[0].stage.name == "intake"
    assert steps[0].attempt == 1


def test_the_sources_of_a_task_are_listed_in_the_binding_order(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The order is the task's own binding, not the ledger's."""
    first = make_source_id("materials/one.csv")
    second = make_source_id("materials/two.csv")
    put_source(env.session, _source(str(first), "materials/one.csv"))
    put_source(env.session, _source(str(second), "materials/two.csv"))
    # The ledger holds the source under the id the Task is bound by.
    context = _make_context(
        env,
        workspace_root,
        _allow_all(),
        bound_sources=(second, first),
    )
    listed = list_sources(context)
    assert [view.source.source_id for view in listed] == [str(second), str(first)]


def test_a_source_the_policy_denies_is_dropped_from_the_list(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A listing filters denied entries out, as ADR-0003 §C5 requires.

    Refusing the whole listing would disclose that something is there **and**
    deny work the operator wanted allowed, so the denied source is absent
    rather than the call refused.
    """
    bound = make_source_id("materials/one.csv")
    put_source(env.session, _source(str(bound), "materials/one.csv"))
    context = _make_context(
        env,
        workspace_root,
        _deny_all(),
        bound_sources=(bound,),
    )
    assert list_sources(context) == ()


def test_asking_for_a_denied_source_by_name_is_refused(env: StoreEnv, workspace_root: Path) -> None:
    """The other half of the rule: a direct request for one thing is refused."""
    source_id = str(make_source_id("materials/one.csv"))
    put_source(env.session, _source(source_id, "materials/one.csv"))
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(
        lambda: inspect_source(context, source_id),
        ApplicationRefusal.PERMISSION_DENIED,
    )


def test_a_source_the_ledger_does_not_hold_is_refused(env: StoreEnv, workspace_root: Path) -> None:
    """A broken binding is loud rather than a shorter list."""
    context = _make_context(
        env,
        workspace_root,
        _allow_all(),
        bound_sources=(make_source_id("materials/absent.csv"),),
    )
    _assert_refused(
        lambda: list_sources(context),
        ApplicationRefusal.SOURCE_NOT_FOUND,
    )


def test_reading_an_artefact_returns_its_record_and_its_bytes(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The layer is the way to the bytes too, so the policy judged them."""
    context = _make_context(env, workspace_root, _allow_all())
    relative = "output/" + str(context.task_id) + "/report.md"
    target = context.workspace.selected_root.joinpath(*relative.split("/"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"# the report\n")

    receipt = ArtifactReceipt(
        receipt_id="artifact-1",
        task_id=str(context.task_id),
        kind=ArtifactKind.REPORT,
        relative_path=relative,
        content_sha256=_HASH,
        size_bytes=len(b"# the report\n"),
        produced_by=ArtifactProducerKind.STAGE,
        producer_id="draft",
        created_at=_MOMENT,
    )
    with context.store.unit(context.task_id) as work:
        work.put_artifact(receipt)

    found = read_artifact(context, "artifact-1")
    assert found.content == b"# the report\n"
    assert found.receipt.receipt_id == "artifact-1"


def test_an_artefact_over_the_bound_is_refused(env: StoreEnv, workspace_root: Path) -> None:
    """The capability's own bound is checked before a byte is read.

    A limit checked afterwards is a report, not a bound, so the size is
    compared with the limit before the file is opened for reading.
    """
    context = _make_context(env, workspace_root, _allow_all())
    relative = "output/" + str(context.task_id) + "/report.md"
    target = context.workspace.selected_root.joinpath(*relative.split("/"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"# a report that is longer than four bytes\n")

    receipt = ArtifactReceipt(
        receipt_id="artifact-1",
        task_id=str(context.task_id),
        kind=ArtifactKind.REPORT,
        relative_path=relative,
        content_sha256=_HASH,
        size_bytes=48,
        produced_by=ArtifactProducerKind.STAGE,
        producer_id="draft",
        created_at=_MOMENT,
    )
    with context.store.unit(context.task_id) as work:
        work.put_artifact(receipt)

    _assert_refused(
        lambda: read_artifact(context, "artifact-1", max_bytes=4),
        ApplicationRefusal.LIMITS_EXCEEDED,
    )


def test_an_artefact_the_store_does_not_hold_is_refused(
    env: StoreEnv, workspace_root: Path
) -> None:
    """Reading one that is not there is a refusal, not an empty artefact."""
    context = _make_context(env, workspace_root, _allow_all())
    _assert_refused(
        lambda: read_artifact(context, "no-such-artefact"),
        ApplicationRefusal.ARTIFACT_NOT_FOUND,
    )


def test_the_artefacts_of_a_task_are_listed(env: StoreEnv, workspace_root: Path) -> None:
    """The artefact list is the store's list, in the store's order."""
    context = _make_context(env, workspace_root, _allow_all())
    relative = "output/" + str(context.task_id) + "/report.md"
    receipt = ArtifactReceipt(
        receipt_id="artifact-1",
        task_id=str(context.task_id),
        kind=ArtifactKind.REPORT,
        relative_path=relative,
        content_sha256=_HASH,
        size_bytes=1,
        produced_by=ArtifactProducerKind.STAGE,
        producer_id="draft",
        created_at=_MOMENT,
    )
    with context.store.unit(context.task_id) as work:
        work.put_artifact(receipt)

    listed = list_artifacts(context)
    assert [view.receipt.receipt_id for view in listed] == ["artifact-1"]


# --------------------------------------------------------------------------- #
# the report render
# --------------------------------------------------------------------------- #


#: The material the report is about, and the address it is read at.
_MATERIAL_TEXT = "The yield across the five runs was 4.253%.\n"
_MATERIAL_HASH = hashlib.sha256(_MATERIAL_TEXT.encode("utf-8")).hexdigest()

#: The number the ledger holds, and the unit it declares.
_LEDGER_VALUE = 4.253
_LEDGER_UNIT = "%"

#: The figure's bytes, on disk.
_FIGURE_BYTES = b"<svg xmlns='http://www.w3.org/2000/svg'><rect width='10' height='10'/></svg>"

#: The table's bytes, on disk.
_TABLE_BYTES = b"run,yield\n1,4.253\n"

#: The material after the researcher's correction, and what a run over it draws.
_REVISED_MATERIAL_TEXT = "The yield across the five runs was 30.0%.\n"
_REVISED_MATERIAL_HASH = hashlib.sha256(_REVISED_MATERIAL_TEXT.encode("utf-8")).hexdigest()
_REVISED_FIGURE_BYTES = b"<svg xmlns='http://www.w3.org/2000/svg'><text>30.0</text></svg>"
_REVISED_TABLE_BYTES = b"run,yield\n1,30.0\n"

#: The caption the recipe carries: the author's words about what is plotted.
#:
#: Without a full stop, because the Markdown writer escapes one and the test
#: below reads the caption out of the rendered form.
_CAPTION = "The mean of the yield column over the five runs"

#: The interpretation the recipe carries: what the figure means.
_INTERPRETATION = "The second run reads lower than the first"

#: The marker the renderers put on an interpretation.
_INTERPRETATION_MARKER = "[interpretation not machine-verified]"


def _recipe_text(interpretation: str | None, *, caption: str = _CAPTION) -> str:
    """The chart recipe, as it is written on disk.

    A recipe is a person-written document, so it is written here as the JSON a
    person would write rather than as a model dump. The one field that varies
    is the interpretation, because the whole of ADR-0004's A10 for a figure is
    that it is a separate field from the caption and that it is optional.
    """
    return json.dumps(
        {
            "data": {
                "operator": "labcairn.analysis.mean@1.0.0",
                "parameters": {},
                "selection": {
                    "source": "materials/one.txt",
                    "columns": ["group", "value"],
                    "rows": {"start": 1, "end": 5},
                    "missing": "exclude",
                },
            },
            "encoding": {
                "mark": "bar",
                "x": "group",
                "y": "value",
                "title": "Mean yield per run",
                "x_label": "run",
                "y_label": "mean yield",
                "caption": caption,
                "interpretation": interpretation,
            },
            "output": {"format": "svg", "dpi": 200},
        },
        indent=2,
        sort_keys=True,
    )


@dataclass(frozen=True)
class _ReportWorld:
    """A task with the material, the records and the artefacts a report is made of.

    Everything in it is real: the material is a file, the citation resolves at
    an address that holds text, the record is in the ledger, and the figure's
    chain runs file, result, manifest, figure. A stub would make every
    assertion below a statement about the stub.
    """

    context: ApplicationContext
    material_hash: str
    recipe_path: str
    figure_receipt_id: str
    manifest_receipt_id: str


def _seed_a_task_with_a_report(
    env: StoreEnv,
    workspace_root: Path,
    *,
    interpretation: str | None = _INTERPRETATION,
    resolve_citation: bool = True,
    record_anchors: tuple[str, ...] = ("anc-1",),
    omit_the_manifest_from_the_ledger: bool = False,
    title: str = "Test task",
    caption: str = _CAPTION,
    include_parts: bool = True,
) -> _ReportWorld:
    """Seed a task with everything a report is made of.

    The keyword arguments are the ways the world can be broken, and each one
    breaks it in a way the layer has to notice: a citation that resolves to
    nothing, a record that cannot be cited, a manifest the ledger does not
    hold, a recipe with no interpretation.
    """
    # The source id the ingestion path mints for this material's path, so the
    # id the test binds is one a real ingestion would have produced. The
    # ingestion path derives the id from the *path* and not from the bytes,
    # so this is the id for this material whatever the bytes are — and the
    # bytes are this test's own, because the source row and the text rows
    # below are written by hand: the test needs its own content hash, and it
    # needs to be able to leave the text rows out.
    source_id = make_source_id("materials/one.txt")
    context = _make_context(
        env,
        workspace_root,
        _allow_all(),
        bound_sources=(source_id,),
        title=title,
    )

    # The material: a file in the source root, and the source it was read as.
    # Written as bytes, because a text write would translate the line ending
    # and the file's hash would not be the hash the ledger records.
    material = workspace_root / "materials" / "one.txt"
    material.write_bytes(_MATERIAL_TEXT.encode("utf-8"))
    put_source(
        env.session,
        Source(
            source_id=source_id,
            kind=SourceKind.TEXT,
            display_name="one.txt",
            relative_path="materials/one.txt",
            content_sha256=_MATERIAL_HASH,
            size_bytes=len(_MATERIAL_TEXT.encode("utf-8")),
            readability=SourceReadability.READABLE,
            ingested_at=_MOMENT,
        ),
    )
    env.session.flush()

    connection = env.session.connection()
    locator = TextLocator(line=1)
    locator_key = render_locator_key(locator)
    if resolve_citation:
        body = _MATERIAL_TEXT.strip()
        put_source_texts(
            env.session,
            source_content_sha256=_MATERIAL_HASH,
            extraction_version="v1",
            rows=[
                ExtractedTextRow(
                    locator_kind=locator.locator_kind.value,
                    locator_key=locator_key,
                    text=body,
                    text_sha256=hashlib.sha256(body.encode("utf-8")).hexdigest(),
                    created_at=_MOMENT,
                    line_start=1,
                    line_end=1,
                )
            ],
        )
        env.session.flush()
    connection.execute(
        sql_text(
            "INSERT INTO source_anchors (anchor_id, source_id, kind, locator_key,"
            " bound_source_sha256, excerpt_sha256, created_at)"
            " VALUES ('anc-1',:sid,'quotation',:key,:bound,NULL,:now)"
        ),
        {"sid": source_id, "key": locator_key, "bound": _MATERIAL_HASH, "now": _MOMENT},
    )

    # The record the report states: a number, a unit, and where it was read.
    span = str(_LEDGER_VALUE)
    append_record(
        connection,
        EvidenceRecord(
            evidence_id="ev-1",
            task_id=str(context.task_id),
            kind=EvidenceKind.NUMERIC,
            text=None,
            value=_LEDGER_VALUE,
            unit=_LEDGER_UNIT,
            anchor_ids=record_anchors,
            extracted_span=span,
            extracted_span_sha256=hashlib.sha256(span.encode("utf-8")).hexdigest(),
            status=VerificationStatus.EXTRACTED,
            created_by=EvidenceCreator.RULE,
            created_by_id="seed",
            source_content_hash=_MATERIAL_HASH,
            created_at=_MOMENT,
        ),
    )

    if not include_parts:
        return _ReportWorld(
            context=context,
            material_hash=_MATERIAL_HASH,
            recipe_path="",
            figure_receipt_id="",
            manifest_receipt_id="",
        )

    # The recipe: the author's words about the figure.
    recipe_path = "recipes/chart.json"
    recipe_file = workspace_root / "recipes" / "chart.json"
    recipe_file.parent.mkdir(parents=True, exist_ok=True)
    recipe_text = _recipe_text(interpretation, caption=caption)
    recipe_file.write_bytes(recipe_text.encode("utf-8"))

    # The manifest: the figure's own derivation, and the file that holds it.
    output: dict[str, Any] = {"mean": _LEDGER_VALUE, "n_used": 5}
    manifest = ReproducibilityManifest(
        input_file=FileRef(relative_path="materials/one.txt", content_sha256=_MATERIAL_HASH),
        operator="labcairn.analysis.mean@1.0.0",
        locator=ComputationLocator(
            operator_id="labcairn.analysis.mean",
            operator_version="1.0.0",
            parameters={
                "selection": {
                    "source_id": source_id,
                    "content_sha256": _MATERIAL_HASH,
                    "columns": ["group", "value"],
                    "rows": {"kind": "range", "start": 1, "end": 5},
                    "missing": "exclude",
                }
            },
            input_hashes=(_MATERIAL_HASH,),
        ),
        recipe=FileRef(
            relative_path=recipe_path,
            content_sha256=hashlib.sha256(recipe_text.encode("utf-8")).hexdigest(),
        ),
        output=output,
        output_sha256=canonical_digest(output),
        environment=RenderEnvironment(
            matplotlib_version="3.11.2",
            svg_hashsalt="labcairn",
            font_families=("sans-serif",),
            platform="TestOS-1.0",
        ),
    )
    manifest_receipt = write_manifest(
        context.workspace,
        key="figures/manifest.json",
        manifest=manifest,
        receipt_id="manifest-1",
        created_at=_MOMENT,
    )

    # The figure: the bytes, and the receipt whose chain runs back to the
    # manifest and through it to the material.
    figure_relative = f"output/{context.task_id}/figures/fig-1.svg"
    figure_file = context.workspace.selected_root / figure_relative
    figure_file.parent.mkdir(parents=True, exist_ok=True)
    figure_file.write_bytes(_FIGURE_BYTES)
    figure_receipt = build_figure_receipt(
        manifest_receipt=manifest_receipt,
        relative_path=figure_relative,
        content_sha256=hashlib.sha256(_FIGURE_BYTES).hexdigest(),
        size_bytes=len(_FIGURE_BYTES),
        receipt_id="figure-1",
        created_at=_MOMENT,
    )

    # The table: the bytes, and the upstream that names the material.
    table_relative = f"output/{context.task_id}/tables/tab-1.csv"
    table_file = context.workspace.selected_root / table_relative
    table_file.parent.mkdir(parents=True, exist_ok=True)
    table_file.write_bytes(_TABLE_BYTES)
    table_receipt = ArtifactReceipt(
        receipt_id="table-1",
        task_id=str(context.task_id),
        kind=ArtifactKind.TABLE,
        relative_path=table_relative,
        content_sha256=hashlib.sha256(_TABLE_BYTES).hexdigest(),
        size_bytes=len(_TABLE_BYTES),
        produced_by=ArtifactProducerKind.ANALYSIS_OPERATOR,
        producer_id="labcairn.analysis.mean@1.0.0",
        derived_from=(
            DerivationRef(
                target_kind=DerivationTargetKind.MATERIAL_FILE,
                target_id="materials/one.txt",
                content_sha256=_MATERIAL_HASH,
            ),
        ),
        media_type="text/csv",
        created_at=_MOMENT,
    )

    with context.store.unit(context.task_id) as work:
        if not omit_the_manifest_from_the_ledger:
            work.put_artifact(manifest_receipt)
        work.put_artifact(figure_receipt)
        work.put_artifact(table_receipt)

    return _ReportWorld(
        context=context,
        material_hash=_MATERIAL_HASH,
        recipe_path=recipe_path,
        figure_receipt_id=figure_receipt.receipt_id,
        manifest_receipt_id=manifest_receipt.receipt_id,
    )


@pytest.fixture()
def report_world(env: StoreEnv, workspace_root: Path) -> _ReportWorld:
    """A task with the material, the records and the artefacts a report is made of."""
    return _seed_a_task_with_a_report(env, workspace_root)


def _report_dir(context: ApplicationContext) -> Path:
    """Where the revisions of this task's report live."""
    return context.workspace.output_root.path / "report"


def test_rendering_a_report_writes_a_revision_and_records_it(
    env: StoreEnv, report_world: _ReportWorld
) -> None:
    """The report is written as a revision, and the revision is in the ledger.

    A report that was rendered and not recorded does not exist, so this is
    one test and not two: the six files on disk and the six receipts in the
    ledger are the same fact.
    """
    context = report_world.context
    rendered = render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )

    revision = _report_dir(context) / "v1"
    for name in ("report.json", "report-manifest.json", "report.md", "report.html"):
        assert (revision / name).is_file(), f"{name} was not written"
    assert (revision / "report.docx").read_bytes()[:2] == b"PK"
    assert (revision / "report.pdf").read_bytes()[:4] == b"%PDF"

    recorded = {view.receipt.receipt_id for view in list_artifacts(context)}
    assert rendered.receipt.receipt_id in recorded
    assert len(recorded) == 9  # three seeded artefacts and the revision's six
    assert rendered.receipt.revision == 1
    assert rendered.resource_key == "report"

    kinds = [event.type for event in events_after(env.session, context.task_id)]
    assert EventType.ARTIFACT_RECORDED in kinds


@needs_cjk_font
def test_rendering_a_chinese_report_writes_a_pdf_with_an_embedded_cjk_font(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A report with Chinese title and caption renders all four forms."""
    world = _seed_a_task_with_a_report(
        env,
        workspace_root,
        title="中文报告标题",
        caption="中文图注",
    )
    context = world.context
    render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )

    revision = _report_dir(context) / "v1"
    document = json.loads((revision / "report.json").read_text(encoding="utf-8"))
    assert len(document["figures"]) == 1
    blob = (revision / "report.pdf").read_bytes()
    assert b"/FontFile" in blob
    text = _read_pdf_unicode(blob)
    assert "中文报告标题" in text
    assert "中文图注" in text


@needs_cjk_font
def test_rendering_a_figureless_chinese_report_writes_the_four_forms(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A valid report with no figure still writes all four forms."""
    world = _seed_a_task_with_a_report(
        env,
        workspace_root,
        title="中文无图报告",
        include_parts=False,
    )
    context = world.context
    render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )

    revision = _report_dir(context) / "v1"
    document = json.loads((revision / "report.json").read_text(encoding="utf-8"))
    assert document["figures"] == []
    assert document["tables"] == []
    for name in ("report.json", "report-manifest.json", "report.md", "report.html"):
        assert (revision / name).is_file(), f"{name} was not written"
    assert (revision / "report.docx").read_bytes()[:2] == b"PK"
    blob = (revision / "report.pdf").read_bytes()
    assert b"/FontFile" in blob
    text = _read_pdf_unicode(blob)
    assert "中文无图报告" in text
    assert "4.253" in text


def test_a_pdf_character_the_form_cannot_draw_is_a_content_refusal(
    monkeypatch: pytest.MonkeyPatch, env: StoreEnv, workspace_root: Path
) -> None:
    """A PDF text refusal reaches the surface as a structured content refusal."""
    monkeypatch.setenv("LABCAIRN_PDF_CJK_FONT", "C:/no-such-font-file.ttf")
    world = _seed_a_task_with_a_report(env, workspace_root, title="中文报告")
    context = world.context
    refusal = _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.REPORT_CONTENT_REFUSED,
    )
    assert "PDF form refused the report" in refusal.detail
    assert "中" in refusal.detail
    assert "U+4E2D" in refusal.detail
    assert "CJK-capable TrueType font" in refusal.detail
    assert not _report_dir(context).exists()


def test_rendering_a_report_is_denied_by_a_deny_policy(env: StoreEnv, workspace_root: Path) -> None:
    """The capability check runs before anything is read or written.

    A surface that reached this operation under a policy that denies
    ``report.render`` must be told that, and nothing may be written.
    """
    world = _seed_a_task_with_a_report(env, workspace_root)
    context = world.context
    context = ApplicationContext(
        workspace=context.workspace,
        store=context.store,
        policy=_deny_all(),
        ledger=context.ledger,
    )
    before = count_events(env.session, context.task_id)
    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    assert count_events(env.session, context.task_id) == before
    assert not _report_dir(context).exists()


def test_a_policy_that_asks_about_the_render_refuses_it(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A render the policy asked about needs consent, and cannot have it here.

    The request carries no approval, so a policy that asks has no way to be
    answered; refusing is the honest answer and writing anyway would be a
    report nobody agreed to.
    """
    world = _seed_a_task_with_a_report(env, workspace_root)
    context = world.context
    context = ApplicationContext(
        workspace=context.workspace,
        store=context.store,
        policy=_ask_all(),
        ledger=context.ledger,
    )
    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.POLICY_ASKED,
    )
    assert not _report_dir(context).exists()


def test_an_unknown_template_is_refused(report_world: _ReportWorld) -> None:
    """There is one template, and a name that is not it is refused.

    A parameter that is accepted and ignored is a parameter that lies: a
    caller that was told "slate" had been rendered would have no way to know
    it was not.
    """
    context = report_world.context
    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="slate"),
            now=_MOMENT,
        ),
        ApplicationRefusal.ARGUMENTS_INVALID,
    )
    assert not _report_dir(context).exists()


def test_a_path_that_is_not_the_report_is_refused(report_world: _ReportWorld) -> None:
    """The revisions are written under one key, so a report named otherwise has nowhere to go.

    The request's path is the base the revision paths hang from, and the
    revision machinery writes under ``report`` — so ``report.md`` names
    somewhere the report does not go.
    """
    context = report_world.context
    refusal = _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report.md", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.PATH_REFUSED,
    )
    assert "report" in refusal.detail
    assert not _report_dir(context).exists()
    assert not (context.workspace.output_root.path / "report.md").exists()


def test_a_path_that_escapes_the_output_area_is_refused(report_world: _ReportWorld) -> None:
    """A caller cannot use the path to write outside the task's own area.

    The path is admitted into the output area before anything else happens,
    and a path that walks out of it is refused there — it is not a path the
    policy can be asked about, because the policy has no way to judge it.
    """
    context = report_world.context
    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="../../materials/one.txt", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.PATH_REFUSED,
    )
    assert not _report_dir(context).exists()


def test_a_report_the_checks_refuse_is_not_written(env: StoreEnv, workspace_root: Path) -> None:
    """A citation that resolves to nothing is a report that is not written.

    The checks run against the ledger and the material, not against the
    document's own copy of either. This is the test that holds the checks in
    place: with them skipped, the report below would be written.
    """
    world = _seed_a_task_with_a_report(env, workspace_root, resolve_citation=False)
    context = world.context
    refusal = _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.REPORT_CONTENT_REFUSED,
    )
    assert "links" in refusal.detail
    assert not _report_dir(context).exists()


def test_a_refused_report_reaches_the_surface_as_a_content_refusal(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The reason that arrives is the report's, and not a stage's.

    The two fields a surface renders are the refusal's own payload — the
    API's error body and the CLI's JSON are the same two fields — so the
    reason that arrives is what this test reads. A report whose content was
    refused says so, and it does not say that a stage failed: no stage ran.
    """
    world = _seed_a_task_with_a_report(env, workspace_root, resolve_citation=False)
    context = world.context
    refusal = _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.REPORT_CONTENT_REFUSED,
    )
    payload = refusal.to_payload()
    assert set(payload) == {"reason", "message"}
    assert payload["reason"] == "report_content_refused"
    assert "links check refused the report" in payload["message"]


def test_a_report_the_checks_refuse_is_not_even_rendered(
    monkeypatch: pytest.MonkeyPatch, env: StoreEnv, workspace_root: Path
) -> None:
    """The refusal happens before the first byte of any form.

    The four forms are bytes, and the layer runs the checks over the document
    **before** it draws it. That is the layer's own reason for running them as
    well as handing them to the revision machinery: a report the checks
    refuse is not rendered at all, rather than rendered and then refused.
    """
    world = _seed_a_task_with_a_report(env, workspace_root, resolve_citation=False)
    context = world.context

    drawn: list[str] = []

    def _spy(name: str) -> Callable[[object], bytes]:
        def _draw(document: object) -> bytes:
            drawn.append(name)
            return b""

        return _draw

    for name in ("render_markdown", "render_html", "render_docx", "render_pdf"):
        monkeypatch.setattr(report_layer, name, _spy(name))

    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.REPORT_CONTENT_REFUSED,
    )
    assert drawn == []
    assert not _report_dir(context).exists()


def test_a_report_that_cannot_be_built_is_not_written(env: StoreEnv, workspace_root: Path) -> None:
    """A record that may be stated but cannot be cited is not reported around.

    The builder refuses rather than producing a document with a hole in it:
    dropping the record would leave a verified finding out of a report whose
    snapshot claims to be a view of the records.
    """
    world = _seed_a_task_with_a_report(env, workspace_root, record_anchors=("anc-9",))
    context = world.context
    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.REPORT_CONTENT_REFUSED,
    )
    assert not _report_dir(context).exists()


def test_a_figure_whose_manifest_the_ledger_does_not_hold_is_refused(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A figure whose derivation the ledger cannot name is not carried.

    The manifest artefact is found through the figure's own chain, so a
    ledger that has lost it leaves the figure with no derivation at all.
    """
    world = _seed_a_task_with_a_report(env, workspace_root, omit_the_manifest_from_the_ledger=True)
    context = world.context
    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.ARTIFACT_NOT_FOUND,
    )
    assert not _report_dir(context).exists()


def test_a_figure_whose_recipe_has_changed_is_refused(
    report_world: _ReportWorld, workspace_root: Path
) -> None:
    """A recipe that has changed under the manifest is not the figure's recipe.

    The caption would not be the caption the figure was drawn from, and a
    report that carried it would be reporting something nobody wrote.
    """
    context = report_world.context
    recipe = workspace_root / "recipes" / "chart.json"
    recipe.write_text(_recipe_text("A different reading of the figure."), encoding="utf-8")
    _assert_refused(
        lambda: render_report(
            context,
            ReportRequest(path="report", template_id="default"),
            now=_MOMENT,
        ),
        ApplicationRefusal.REPORT_CONTENT_REFUSED,
    )
    assert not _report_dir(context).exists()


def test_a_figure_with_no_interpretation_contributes_no_interpretation_block(
    env: StoreEnv, workspace_root: Path
) -> None:
    """An absent interpretation and an empty one are different facts.

    The recipe's field is optional, and a recipe with none carries no block
    at all: a marker on nothing would be a claim about a reading nobody made.
    """
    world = _seed_a_task_with_a_report(env, workspace_root, interpretation=None)
    context = world.context
    render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )
    markdown = (_report_dir(context) / "v1" / "report.md").read_text(encoding="utf-8")
    assert _INTERPRETATION_MARKER not in markdown
    assert _CAPTION in markdown


def test_the_four_forms_are_drawn_from_the_canonical_document(
    report_world: _ReportWorld,
) -> None:
    """The four forms and the canonical document say the same thing.

    The revision machinery takes the four forms as bytes, so it cannot tell
    whether they belong to the document beside them. This test holds that:
    the forms carry the document's own moment, the document's own caption and
    the document's own records, and a form drawn from any other document
    would not.

    **All four forms are compared, and each is read by the reader its own
    test reads it with.** A comparison that stopped at the Markdown and the
    HTML would leave the DOCX and the PDF unwatched, and the two lines that
    would have shown it — the snapshot and the records — are the two the
    comparison of the forms' words does not read either.

    The expectation is read out of the canonical document, so that a document
    that changed moves the expectation with it.
    """
    context = report_world.context
    render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )
    revision = _report_dir(context) / "v1"
    document = json.loads((revision / "report.json").read_text(encoding="utf-8"))
    # Each form is read by the reader its own test reads it with: the DOCX out
    # of its package, the PDF by a reader that did not write it, and the two
    # text forms by a parser.
    forms = {
        "markdown": _read_markdown((revision / "report.md").read_bytes()),
        "html": _read_html((revision / "report.html").read_bytes()),
        "docx": _read_docx((revision / "report.docx").read_bytes()),
        "pdf": _read_pdf((revision / "report.pdf").read_bytes()),
    }
    markdown = forms["markdown"]
    html = forms["html"]

    as_of = datetime.fromisoformat(document["snapshot"]["as_of"])
    records = frozenset(document["snapshot"]["record_ids"])
    for form, text in forms.items():
        moments, named = _the_snapshot_a_form_states(text)
        assert moments == {as_of}, (
            f"the {form} form is a view of {sorted(moments)}, and the document is a view of {as_of}"
        )
        assert named == records, (
            f"the {form} form names {sorted(named)}, and the document is a view of "
            f"{sorted(records)}"
        )

    assert document["snapshot"]["record_ids"] == ["ev-1"]
    assert _CAPTION in markdown
    assert _CAPTION in html
    assert "ev-1" in markdown
    assert _INTERPRETATION in markdown
    assert _INTERPRETATION_MARKER in markdown
    assert document["figures"][0]["caption"] == _CAPTION


def test_the_reports_chain_names_the_material(report_world: _ReportWorld) -> None:
    """The chain reaches outside the report's own files, to the material.

    A report whose chain names nothing but its own files could not be marked
    stale when the material moves: the staleness walk compares the hashes in
    the artefact's own ``derived_from``, and the report's own files never
    change when the material does.
    """
    context = report_world.context
    rendered = render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )
    named = {
        (link.target_kind.value, link.target_id): link.content_sha256
        for link in rendered.receipt.derived_from
    }
    assert ("material_file", "materials/one.txt") in named
    assert named[("material_file", "materials/one.txt")] == report_world.material_hash


def test_a_second_render_writes_a_second_revision_and_leaves_the_first_alone(
    report_world: _ReportWorld,
) -> None:
    """A second render is a new revision, and the first revision's bytes are untouched.

    A revision is immutable once written, so the second render cannot be the
    first render again: it is a new set of files beside the old ones.
    """
    context = report_world.context
    render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )
    first = _report_dir(context) / "v1"
    before = {path.name: path.read_bytes() for path in first.iterdir()}

    second = render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=datetime(2026, 2, 2, tzinfo=UTC),
    )
    assert second.receipt.revision == 2
    assert (_report_dir(context) / "v2" / "report.md").is_file()
    assert {path.name: path.read_bytes() for path in first.iterdir()} == before


def test_a_second_revision_is_recomputed_from_the_revised_material(
    env: StoreEnv, report_world: _ReportWorld
) -> None:
    """The second revision carries the run drawn over the bytes now in the ledger.

    The first render is followed by the researcher's edit, the re-ingest that
    moves the source row's hash, and a second run over the revised bytes. The
    second run's figure and table are recorded the way ``run_figure`` records
    them — a manifest, a figure whose chain runs through it, and a table whose
    upstream names the material — and then the report is rendered again.

    **The content is what is asserted, not the absence of a refusal.** The
    revised figure's bytes carry the revised number, the report names that
    figure and no other, and the report's chain names the material under the
    hash the ledger records now. The first revision's six files are compared
    byte for byte afterwards: a revision that rewrote v1 would not be a
    revision.
    """
    context = report_world.context
    render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )
    first = _report_dir(context) / "v1"
    before = {path.name: path.read_bytes() for path in first.iterdir()}

    # The researcher's edit, and the ledger learning about it. Re-ingest moves
    # the source row's hash; it does not refresh anything derived from it.
    revised_bytes = _REVISED_MATERIAL_TEXT.encode("utf-8")
    (context.workspace.selected_root / "materials" / "one.txt").write_bytes(revised_bytes)
    put_source(
        env.session,
        Source(
            source_id=make_source_id("materials/one.txt"),
            kind=SourceKind.TEXT,
            display_name="one.txt",
            relative_path="materials/one.txt",
            content_sha256=_REVISED_MATERIAL_HASH,
            size_bytes=len(revised_bytes),
            readability=SourceReadability.READABLE,
            ingested_at=_MOMENT + timedelta(minutes=1),
        ),
    )
    env.session.flush()

    # The second run's artefacts, shaped as the analysis service records them.
    revised_output: dict[str, Any] = {"mean": 30.0, "n_used": 5}
    manifest = ReproducibilityManifest(
        input_file=FileRef(
            relative_path="materials/one.txt",
            content_sha256=_REVISED_MATERIAL_HASH,
        ),
        operator="labcairn.analysis.mean@1.0.0",
        locator=ComputationLocator(
            operator_id="labcairn.analysis.mean",
            operator_version="1.0.0",
            parameters={
                "selection": {
                    "source_id": make_source_id("materials/one.txt"),
                    "content_sha256": _REVISED_MATERIAL_HASH,
                    "columns": ["group", "value"],
                    "rows": {"kind": "range", "start": 1, "end": 5},
                    "missing": "exclude",
                }
            },
            input_hashes=(_REVISED_MATERIAL_HASH,),
        ),
        recipe=FileRef(
            relative_path=report_world.recipe_path,
            content_sha256=hashlib.sha256(
                _recipe_text(_INTERPRETATION).encode("utf-8")
            ).hexdigest(),
        ),
        output=revised_output,
        output_sha256=canonical_digest(revised_output),
        environment=RenderEnvironment(
            matplotlib_version="3.11.2",
            svg_hashsalt="labcairn",
            font_families=("sans-serif",),
            platform="TestOS-1.0",
        ),
    )
    manifest_receipt = write_manifest(
        context.workspace,
        key="figures/manifest-2.json",
        manifest=manifest,
        receipt_id="manifest-2",
        created_at=_MOMENT + timedelta(minutes=1),
    )

    figure_relative = f"output/{context.task_id}/figures/fig-2.svg"
    figure_file = context.workspace.selected_root / figure_relative
    figure_file.parent.mkdir(parents=True, exist_ok=True)
    figure_file.write_bytes(_REVISED_FIGURE_BYTES)
    figure_receipt = build_figure_receipt(
        manifest_receipt=manifest_receipt,
        relative_path=figure_relative,
        content_sha256=hashlib.sha256(_REVISED_FIGURE_BYTES).hexdigest(),
        size_bytes=len(_REVISED_FIGURE_BYTES),
        receipt_id="figure-2",
        created_at=_MOMENT + timedelta(minutes=1),
    )

    table_relative = f"output/{context.task_id}/tables/tab-2.csv"
    table_file = context.workspace.selected_root / table_relative
    table_file.parent.mkdir(parents=True, exist_ok=True)
    table_file.write_bytes(_REVISED_TABLE_BYTES)
    table_receipt = ArtifactReceipt(
        receipt_id="table-2",
        task_id=str(context.task_id),
        kind=ArtifactKind.TABLE,
        relative_path=table_relative,
        content_sha256=hashlib.sha256(_REVISED_TABLE_BYTES).hexdigest(),
        size_bytes=len(_REVISED_TABLE_BYTES),
        produced_by=ArtifactProducerKind.ANALYSIS_OPERATOR,
        producer_id="labcairn.analysis.mean@1.0.0",
        derived_from=(
            DerivationRef(
                target_kind=DerivationTargetKind.MATERIAL_FILE,
                target_id="materials/one.txt",
                content_sha256=_REVISED_MATERIAL_HASH,
            ),
        ),
        media_type="text/csv",
        created_at=_MOMENT + timedelta(minutes=1),
    )

    with context.store.unit(context.task_id) as work:
        work.put_artifact(manifest_receipt)
        work.put_artifact(figure_receipt)
        work.put_artifact(table_receipt)

    second = render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT + timedelta(minutes=2),
    )

    second_dir = _report_dir(context) / "v2"
    document = json.loads((second_dir / "report.json").read_text(encoding="utf-8"))
    assert [figure["figure_id"] for figure in document["figures"]] == ["fig-figure-2"]
    assert [table["relative_path"] for table in document["tables"]] == [table_relative]
    assert (
        document["figures"][0]["content_sha256"]
        == hashlib.sha256(_REVISED_FIGURE_BYTES).hexdigest()
    )
    on_disk = (
        context.workspace.selected_root / document["figures"][0]["relative_path"]
    ).read_bytes()
    assert b"30.0" in on_disk, "the report names a figure the revised run did not draw"

    markdown = (second_dir / "report.md").read_text(encoding="utf-8")
    assert hashlib.sha256(_REVISED_FIGURE_BYTES).hexdigest() in markdown
    assert hashlib.sha256(_FIGURE_BYTES).hexdigest() not in markdown

    named = {
        (link.target_kind.value, link.target_id): link.content_sha256
        for link in second.receipt.derived_from
    }
    assert named[("material_file", "materials/one.txt")] == _REVISED_MATERIAL_HASH

    assert {path.name: path.read_bytes() for path in first.iterdir()} == before


# --------------------------------------------------------------------------- #
# the event log
# --------------------------------------------------------------------------- #


def _emit(context: ApplicationContext, *occurred_at: datetime) -> None:
    """Append task-level events to the log, stamped as the test says.

    The stamps are the test's own, so a read that ordered by the clock
    would disagree with a read that ordered by the seq, and the difference
    would be visible rather than theoretical.
    """
    with context.store.unit(context.task_id) as work:
        for moment in occurred_at:
            work.emit(EventType.TASK_REVISED, occurred_at=moment)


def test_reading_the_events_is_denied_by_a_deny_policy(env: StoreEnv, workspace_root: Path) -> None:
    """The event log is a read of the task's own record, and it is gated."""
    context = _make_context(env, workspace_root, _deny_all())
    _assert_refused(lambda: read_events(context), ApplicationRefusal.PERMISSION_DENIED)


def test_the_read_is_checked_against_the_tasks_own_area(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The capability and the resource are the task's own, not a nearby one.

    The read is of the task's own record, so it goes through the same check
    ``read_task_state`` goes through: ``fs.read`` on the task's area. A rule
    scoped to another capability must not authorise it, and a rule aimed at
    another key must not cover it — a read of the event log is a read of the
    area the log belongs to, and of nothing else.

    Each policy below allows one thing and nothing else, so the default-deny
    is what refuses everything the rule did not name.
    """
    only_read = PermissionPolicy.from_rules(
        [Rule(effect=Permission.ALLOW, pattern="**", capabilities=frozenset({"fs.read"}))]
    )
    context = _make_context(env, workspace_root, only_read)
    assert read_events(context).events

    only_list = PermissionPolicy.from_rules(
        [Rule(effect=Permission.ALLOW, pattern="**", capabilities=frozenset({"fs.list"}))]
    )
    context = _make_context(env, workspace_root, only_list)
    _assert_refused(lambda: read_events(context), ApplicationRefusal.PERMISSION_DENIED)

    the_area = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="output")])
    context = _make_context(env, workspace_root, the_area)
    assert read_events(context).events

    another_area = PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="materials")])
    context = _make_context(env, workspace_root, another_area)
    _assert_refused(lambda: read_events(context), ApplicationRefusal.PERMISSION_DENIED)


def test_reading_the_events_writes_nothing(env: StoreEnv, workspace_root: Path) -> None:
    """A read is a read: the log is the same size afterwards."""
    context = _make_context(env, workspace_root, _allow_all())
    before = count_events(env.session, context.task_id)
    read_events(context)
    assert count_events(env.session, context.task_id) == before


def test_the_page_carries_the_stores_events_by_value_and_by_type(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The port's contract is a layer model, and the events in it are the store's.

    Two properties in one test, because they are one decision: the layer
    returns a model of its own, and that model carries **the store's events**
    -- by value and by type -- rather than a re-spelling of them. An event is
    a fact about what happened, and a second shape for it would be a second
    thing to keep true.

    **By value and by type, and not by identity.** The store's readers read
    the log afresh on every call, so the events a caller holds and the ones
    the layer holds are never the same objects even when they are the same
    events. Identity is not a property the layer could satisfy, so it is not
    the property; what would be wrong is a layer that re-shaped the event
    into a model of its own, and that is what the type assertion rules out.
    """
    context = _make_context(env, workspace_root, _allow_all())
    page = read_events(context)
    assert isinstance(page, Result)
    assert isinstance(page, EventPage)
    assert all(isinstance(event, Event) for event in page.events)
    assert page.events == events_after(env.session, context.task_id)


def test_the_events_after_the_cursor_are_the_ones_the_client_has_not_seen(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The cursor is exclusive: the event the client stopped after is not sent again."""
    context = _make_context(env, workspace_root, _allow_all())
    _emit(context, _MOMENT, _MOMENT)
    everything = read_events(context)
    assert [event.seq for event in everything.events] == [1, 2, 3]

    after_the_first = read_events(context, after_seq=everything.events[0].seq)
    assert [event.seq for event in after_the_first.events] == [2, 3]


def test_the_events_come_back_in_seq_order_and_not_in_wall_clock_order(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The log's order is the seq, and the timestamp is not a sort key.

    Wall-clock is not monotonic: a resumed process can emit a timestamp
    earlier than one already recorded. A read that ordered by the clock
    would hand the client the same events in a different order each time,
    and a client that replays them would see the task's history change
    shape.
    """
    context = _make_context(env, workspace_root, _allow_all())
    _emit(context, _MOMENT + timedelta(seconds=10), _MOMENT)
    page = read_events(context)
    assert [event.seq for event in page.events] == [1, 2, 3]
    # The two emitted events are stamped in the opposite order to their seqs,
    # so a clock-ordered read would have returned them the other way round.
    assert [event.occurred_at for event in page.events[1:]] == [
        _MOMENT + timedelta(seconds=10),
        _MOMENT,
    ]


def test_the_limit_bounds_the_page(env: StoreEnv, workspace_root: Path) -> None:
    """A limit is a page length, and it changes what comes back."""
    context = _make_context(env, workspace_root, _allow_all())
    _emit(context, _MOMENT, _MOMENT, _MOMENT)
    assert [event.seq for event in read_events(context, limit=2).events] == [1, 2]
    assert len(read_events(context, limit=4).events) == 4
    assert len(read_events(context).events) == 4


def test_a_full_page_leaves_the_cursor_where_the_page_stopped(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A client that resumes from the page's cursor gets the next events, and only those."""
    context = _make_context(env, workspace_root, _allow_all())
    _emit(context, _MOMENT, _MOMENT)
    first = read_events(context, limit=2)
    assert first.next_after_seq == 2
    assert first.last_seq == 3
    assert not first.caught_up

    second = read_events(context, after_seq=first.next_after_seq)
    assert [event.seq for event in second.events] == [3]
    assert second.next_after_seq == 3
    assert second.caught_up


def test_an_empty_page_resumes_from_the_tasks_counter(env: StoreEnv, workspace_root: Path) -> None:
    """A cursor past the end does not skip the events that are yet to come.

    The cursor the page hands back is the task's own counter, not the one
    that was asked for: a cursor beyond the counter would skip every event
    between the two, and those are the events the client has not seen.
    """
    context = _make_context(env, workspace_root, _allow_all())
    page = read_events(context, after_seq=999)
    assert page.events == ()
    assert page.next_after_seq == page.last_seq


def test_a_page_length_that_is_not_a_page_is_refused(env: StoreEnv, workspace_root: Path) -> None:
    """A limit of none would never advance the cursor, and a limit of -1 is no limit.

    SQLite reads ``LIMIT -1`` as unbounded, so a limit that was passed on
    unchecked would hand the caller the whole log under a name that says
    otherwise.
    """
    context = _make_context(env, workspace_root, _allow_all())
    _assert_refused(
        lambda: read_events(context, limit=MIN_EVENT_LIMIT - 1),
        ApplicationRefusal.ARGUMENTS_INVALID,
    )
    _assert_refused(
        lambda: read_events(context, limit=-1),
        ApplicationRefusal.ARGUMENTS_INVALID,
    )
    _assert_refused(
        lambda: read_events(context, limit=MAX_EVENT_LIMIT + 1),
        ApplicationRefusal.ARGUMENTS_INVALID,
    )


def test_a_cursor_below_the_log_is_refused(env: StoreEnv, workspace_root: Path) -> None:
    """Every event's seq is one or more, so a cursor below zero names the whole log."""
    context = _make_context(env, workspace_root, _allow_all())
    _assert_refused(
        lambda: read_events(context, after_seq=-1),
        ApplicationRefusal.ARGUMENTS_INVALID,
    )


def test_the_page_bounds_are_the_runtime_requests_own(env: StoreEnv, workspace_root: Path) -> None:
    """The layer and the runtime's own event stream request cannot disagree.

    The layer's read is that request applied to the task the context is
    about, so a page that one of them serves and the other refuses is a
    request the API cannot build.
    """
    context = _make_context(env, workspace_root, _allow_all())
    request = EventStreamRequest(task_id=context.task_id, after_seq=0, limit=MAX_EVENT_LIMIT)
    assert request.limit == MAX_EVENT_LIMIT
    with pytest.raises(ValidationError):
        EventStreamRequest(task_id=context.task_id, after_seq=0, limit=MAX_EVENT_LIMIT + 1)
    with pytest.raises(ValidationError):
        EventStreamRequest(task_id=context.task_id, after_seq=0, limit=MIN_EVENT_LIMIT - 1)
    with pytest.raises(ValidationError):
        EventStreamRequest(task_id=context.task_id, after_seq=-1)

    assert read_events(context, limit=MAX_EVENT_LIMIT).events
    _assert_refused(
        lambda: read_events(context, limit=MAX_EVENT_LIMIT + 1),
        ApplicationRefusal.ARGUMENTS_INVALID,
    )


def test_reading_the_events_of_a_task_the_store_does_not_hold_is_refused(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A task that does not exist is not a task with no events.

    The store states that rule for every other task-scoped read it owns, and
    the layer keeps it: a client that cannot tell the two apart reports
    "no events" for a task id it mistyped.
    """
    missing = ApplicationContext(
        workspace=Workspace.bind(workspace_root, task_id=TaskId(new_id())),
        store=env.store(),
        policy=_allow_all(),
        ledger=ApprovalLedger(),
    )
    _assert_refused(lambda: read_events(missing), ApplicationRefusal.TASK_NOT_FOUND)


def test_the_page_is_serialisable_as_data(env: StoreEnv, workspace_root: Path) -> None:
    """The CLI's ``--json`` and the API's body are the same model."""
    context = _make_context(env, workspace_root, _allow_all())
    payload = read_events(context).model_dump_json()
    assert '"events"' in payload
    assert '"next_after_seq"' in payload
    assert '"last_seq"' in payload


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #


def _use(resource_key: str = "one.csv") -> ApprovalUse:
    """What an approval is spent on, matching the stage request."""
    return ApprovalUse(
        capability=CapabilityId.ANALYSIS_RUN,
        arguments={"operator_id": "mean", "recipe": "recipe.json", "parameters": {}},
        root_id="source:0",
        resource_key=resource_key,
    )


class _TheRunDiedBeforeTheAttemptError(Exception):
    """The run stopped between the intent and the attempt.

    The layer turns a failure of the **work** into a refusal and does not
    handle a failure of its own bookkeeping, so one of those leaves the store
    exactly as a killed process leaves it: the intent is committed, and the
    attempt never began.
    """


def _a_stage_request_in(run_id: RunId) -> StageRequest:
    """The stage request the crashed run left behind, in the run it was in."""
    return StageRequest(
        stage_name="intake",
        capability=CapabilityId.ANALYSIS_RUN,
        arguments={"operator_id": "mean", "recipe": "recipe.json", "parameters": {}},
        root_id="source:0",
        resource_key="one.csv",
        run_id=run_id,
    )


def _die_between_the_intent_and_the_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the next stage run die where a killed process dies.

    The intent is written ahead of the attempt, in its own transaction
    (ADR-0003 C2), so the death is staged between the two writes and the store
    is left holding an operation that was authorised and never attempted.
    """
    original = records_layer.move_operation
    died = False

    def _die(
        ctx: ApplicationContext,
        operation: Operation,
        *,
        event: EventType,
        to_state: OperationState,
        now: datetime,
    ) -> Operation:
        nonlocal died
        if to_state is OperationState.ATTEMPTING and not died:
            died = True
            raise _TheRunDiedBeforeTheAttemptError(
                "the run died between the intent and the attempt"
            )
        return original(ctx, operation, event=event, to_state=to_state, now=now)

    monkeypatch.setattr(records_layer, "move_operation", _die)


def _the_attempts(env: StoreEnv, task_id: TaskId) -> tuple[Event, ...]:
    """The ``operation_attempted`` events, in the ledger's order.

    The attempt is the fact under test, and the ledger records it before the
    work runs — so it says which operation was attempted even when the run
    that attempted it could not write its outcome.
    """
    return tuple(
        event
        for event in events_after(env.session, task_id, after_seq=0, limit=500)
        if event.type is EventType.OPERATION_ATTEMPTED
    )


def _the_operations(env: StoreEnv, task_id: TaskId) -> dict[Any, Operation]:
    """The task's operations, by id, so a test can say which one it means."""
    return {
        operation.operation_id: operation for operation in list_operations(env.session, task_id)
    }


def test_a_run_that_follows_a_crash_attempts_the_authorised_operation_and_not_the_awaiting_one(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The effect is carried by the operation that was authorised.

    **The case.** A run died between its intent and its attempt, so the store
    holds an operation that was ``AUTHORIZED`` and never attempted. A question
    was then put to a human about the same work — the same stage, the same
    capability, the same resource and the same arguments — and it has not been
    answered, so the store holds a second operation for that work in
    ``AWAITING_APPROVAL``. The run that follows must attempt the operation
    that was authorised.

    An operation that is still waiting for an approval is a question, not a
    consent: ADR-0003 C4 holds an approval valid only once it has been
    granted, and a run that adopted the waiting operation would perform the
    effect before anybody agreed to it. The answer, when it came, would also
    arrive for an operation that had already been attempted.

    Both states are reached the way the product reaches them: the death is
    staged where the layer's own ordering puts it, and the question is asked
    through the layer's own approval path.
    """
    context = _make_context(env, workspace_root, _allow_all())
    run_id = RunId(new_id())

    _die_between_the_intent_and_the_attempt(monkeypatch)
    with pytest.raises(_TheRunDiedBeforeTheAttemptError):
        run_stage(context, _a_stage_request_in(run_id), _work, now=_MOMENT)

    planned = _the_operations(env, context.task_id)
    assert len(planned) == 1, f"the death left {len(planned)} operations behind"
    authorised = next(iter(planned.values()))
    assert authorised.state is OperationState.AUTHORIZED

    # The question, asked about the same work in the same stage, and left
    # unanswered. The policy asks about it, which is what makes it a question
    # rather than a formality.
    asked = request_approval(
        replace(context, policy=_ask_all()),
        ApprovalRequest(
            use=_use(),
            expires_at=_MOMENT.replace(hour=1),
            run_id=run_id,
            stage_name="intake",
        ),
        now=_MOMENT,
    )
    waiting = asked.operation
    assert waiting.state is OperationState.AWAITING_APPROVAL
    assert waiting.operation_id != authorised.operation_id

    # The run that follows, under a policy that permits the capability — the
    # crash branch is only reachable when the policy allows the work. The
    # stage was parked by the question, and the store refuses to complete a
    # stage that still carries a blocked reason, so the run ends in the
    # store's refusal; the attempt it made was recorded before the work ran,
    # and that is the fact under test.
    with contextlib.suppress(IntegrityError):
        run_stage(context, _a_stage_request_in(run_id), _work, now=_MOMENT)

    attempts = _the_attempts(env, context.task_id)
    assert len(attempts) == 1, f"the ledger records {len(attempts)} attempts"
    assert attempts[0].operation_id == authorised.operation_id, (
        "the run attempted "
        f"{attempts[0].operation_id}, which is the operation that was still "
        f"waiting for an answer ({waiting.operation_id}); the authorised one "
        f"was {authorised.operation_id}"
    )
    after = _the_operations(env, context.task_id)
    assert after[waiting.operation_id].state is OperationState.AWAITING_APPROVAL


def test_a_run_that_follows_a_crash_attempts_the_newest_of_two_authorised_operations(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two authorised operations for one piece of work, and the newest runs.

    **The case.** A run died between its intent and its attempt, leaving an
    operation ``AUTHORIZED`` and never attempted. A question was then put to a
    human about the same work, granted, and the grant was spent — which
    authorises the operation the grant was bound to, so the store now holds
    **two** authorised operations for one piece of work.

    The choice between them is a fact and not a coin toss: the store holds
    operations in the order they were planned, and that order is the ledger's
    only one, so the most recent plan for the work is the one that runs. The
    older one is left where it was rather than adopted, and it stays visible
    in the ledger as an operation that was authorised and never attempted.

    This test pins the *rule* rather than the case: the code before the fix
    also took the newest match, but it took the newest match of a wider set.
    """
    context = _make_context(env, workspace_root, _allow_all())
    run_id = RunId(new_id())

    _die_between_the_intent_and_the_attempt(monkeypatch)
    with pytest.raises(_TheRunDiedBeforeTheAttemptError):
        run_stage(context, _a_stage_request_in(run_id), _work, now=_MOMENT)

    older = next(iter(_the_operations(env, context.task_id).values()))
    assert older.state is OperationState.AUTHORIZED

    asking = replace(context, policy=_ask_all())
    asked = request_approval(
        asking,
        ApprovalRequest(
            use=_use(),
            expires_at=_MOMENT.replace(hour=1),
            run_id=run_id,
            stage_name="intake",
        ),
        now=_MOMENT,
    )
    grant_approval(asking, asked.approval.approval_id, now=_MOMENT)
    consume_approval(asking, asked.approval.approval_id, _use(), now=_MOMENT)

    newer = asked.operation.operation_id
    authorised = _the_operations(env, context.task_id)
    assert authorised[newer].state is OperationState.AUTHORIZED
    assert authorised[older.operation_id].state is OperationState.AUTHORIZED
    assert newer != older.operation_id

    with contextlib.suppress(IntegrityError):
        run_stage(context, _a_stage_request_in(run_id), _work, now=_MOMENT)

    attempts = _the_attempts(env, context.task_id)
    assert len(attempts) == 1, f"the ledger records {len(attempts)} attempts"
    assert attempts[0].operation_id == newer, (
        "the run attempted "
        f"{attempts[0].operation_id}; the newest authorised operation was "
        f"{newer} and the older one was {older.operation_id}"
    )
    after = _the_operations(env, context.task_id)
    assert after[older.operation_id].state is OperationState.AUTHORIZED


def test_a_run_never_attempts_an_operation_that_is_still_waiting_for_an_answer(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A question nobody has answered is not something a run may perform.

    The store holds one operation for the work, and it is waiting for a human.
    ADR-0003 C2 says what that state means: nothing was performed, and the
    stage is resumed. The run does the work the policy permits — under an
    operation of its own — and the question stays a question, for the human
    it was put to.

    A run that adopted the waiting operation would perform the effect under a
    consent nobody gave, and would leave the pending approval bound to an
    operation that had already been attempted: the answer would arrive too
    late to matter, and the ledger would say the work happened under a
    question rather than under an answer.
    """
    context = _make_context(env, workspace_root, _allow_all())
    run_id = RunId(new_id())

    asked = request_approval(
        replace(context, policy=_ask_all()),
        ApprovalRequest(
            use=_use(),
            expires_at=_MOMENT.replace(hour=1),
            run_id=run_id,
            stage_name="intake",
        ),
        now=_MOMENT,
    )
    waiting = asked.operation
    assert waiting.state is OperationState.AWAITING_APPROVAL

    with contextlib.suppress(IntegrityError):
        run_stage(context, _a_stage_request_in(run_id), _work, now=_MOMENT)

    attempts = _the_attempts(env, context.task_id)
    assert len(attempts) == 1, f"the ledger records {len(attempts)} attempts"
    assert attempts[0].operation_id != waiting.operation_id, (
        "the run attempted the operation that was still waiting for an answer "
        f"({waiting.operation_id})"
    )
    after = _the_operations(env, context.task_id)
    assert after[waiting.operation_id].state is OperationState.AWAITING_APPROVAL


def test_a_run_that_follows_a_crash_reuses_the_operation_that_was_authorised(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The operation that was authorised and never attempted is the one that runs.

    **The intent is written ahead of the attempt**, so a run that dies between
    the two leaves an operation ``AUTHORIZED`` and nothing attempted. The run
    that follows must pick that operation up and attempt it, rather than plan
    a second operation for the same work: two operations for one piece of work
    would make the audit log say it happened twice.

    The death is staged where the product's own ordering puts it — between the
    intent and the attempt — so what the resumed run finds is a state the
    product can reach on its own, and not one this test wrote by hand.
    """
    context = _make_context(env, workspace_root, _allow_all())
    run_id = RunId(new_id())

    _die_between_the_intent_and_the_attempt(monkeypatch)
    with pytest.raises(_TheRunDiedBeforeTheAttemptError):
        run_stage(context, _a_stage_request_in(run_id), _work, now=_MOMENT)

    # What the death left behind: one operation, authorised, never attempted.
    planned = _the_operations(env, context.task_id)
    assert len(planned) == 1, f"the death left {len(planned)} operations behind"
    authorised = next(iter(planned.values()))
    assert authorised.state is OperationState.AUTHORIZED

    result = run_stage(context, _a_stage_request_in(run_id), _work, now=_MOMENT)

    operations = list_operations(env.session, context.task_id)
    assert len(operations) == 1, (
        "the store holds "
        f"{len(operations)} operations for one piece of work: "
        f"{[str(operation.operation_id) for operation in operations]}"
    )
    assert result.operation.operation_id == authorised.operation_id, (
        "the run performed the work under "
        f"{result.operation.operation_id}, but the operation that was authorised "
        f"and never attempted was {authorised.operation_id}"
    )
    assert result.operation.state is OperationState.CONFIRMED, (
        f"the operation the resumed run reused is {result.operation.state.value}, not confirmed"
    )


def test_a_stage_that_runs_twice_plans_two_operations(env: StoreEnv, workspace_root: Path) -> None:
    """The work ran twice, so the log says it ran twice.

    An operation that is already ``CONFIRMED`` is not one a later run may
    pick up: the stage does the work again, and an operation that carried
    both attempts would leave the audit log saying the work happened once when
    it happened twice. The second run plans its own operation, and the store
    holds one per attempt.
    """
    context = _make_context(env, workspace_root, _allow_all())
    run_id = RunId(new_id())
    first = run_stage(context, _stage_request(run_id=run_id), _work, now=_MOMENT)
    second = run_stage(context, _stage_request(run_id=run_id), _work, now=_MOMENT)

    operations = list_operations(env.session, context.task_id)
    assert len(operations) == 2, (
        f"the store holds {len(operations)} operations for two attempts: "
        f"{[str(operation.operation_id) for operation in operations]}"
    )
    assert second.operation.operation_id != first.operation.operation_id, (
        "the second run performed the work under the same operation as the "
        f"first ({first.operation.operation_id}), so the log says the work "
        "happened once when it happened twice"
    )


def test_the_four_forms_the_layer_writes_are_the_canonical_document(
    report_world: _ReportWorld,
) -> None:
    """The four forms the layer writes say what the canonical document says.

    The revision machinery takes the four forms as bytes, so it cannot tell
    whether those bytes belong to the document beside them. This test holds
    that: every form is read back and compared with the canonical document —
    the document the layer itself wrote as ``report.json`` — and a form drawn
    from any other document would not match it.

    **All four forms are compared, and each is read by the reader its own
    test reads it with.** The PDF is not byte-reproducible, so a claim about
    it is measured by reading it back and not by comparing bytes.

    The comparison is an **equality** rather than a containment, so a form
    that carries another document's caption, or another document's
    conclusion, is caught in the DOCX and the PDF as well as in the Markdown
    and the HTML — and a form that says more than the document does is
    caught too.

    The imports are inside the test, so that this file's change is one
    piece: the other branches at this gate are adding their own tests to
    this file, and a change here that is a single test keeps them
    mergeable.
    """
    from test_analysis_report_render import (
        _normalise,
        _read_docx,
        _read_html_body,
        _read_markdown,
        _read_pdf_body,
        _what_the_document_says,
    )

    from labcairn.reports.model import ReportDocument

    context = report_world.context
    render_report(
        context,
        ReportRequest(path="report", template_id="default"),
        now=_MOMENT,
    )
    revision = _report_dir(context) / "v1"
    document = ReportDocument.model_validate(
        json.loads((revision / "report.json").read_text(encoding="utf-8"))
    )
    expected = _what_the_document_says(document)

    forms = {
        "markdown": _read_markdown((revision / "report.md").read_bytes()),
        "html": _read_html_body((revision / "report.html").read_bytes()),
        "docx": _read_docx((revision / "report.docx").read_bytes()),
        "pdf": _read_pdf_body((revision / "report.pdf").read_bytes())[0],
    }
    for form, text in forms.items():
        assert _normalise(text) == expected, (
            f"the {form} form the layer wrote does not say what the canonical "
            f"document beside it says"
        )


class _TheRunDiedAfterTheAttemptError(Exception):
    """The staged death: the attempt is durable, the effect never ran here."""


def _die_after_the_attempt_is_durable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Leave an operation ``ATTEMPTING`` on disk, which is what a kill does.

    **The write happens, and then the run dies.** ``records.move_operation``
    commits in its own unit of work, so calling the original and raising after it
    returns leaves exactly the record a killed process leaves: the intent is on
    disk, the confirmation is not, and nothing in the row can say whether the
    effect happened.
    """
    original = records_layer.move_operation
    died = False

    def _die(
        ctx: ApplicationContext,
        operation: Operation,
        *,
        event: EventType,
        to_state: OperationState,
        now: datetime,
    ) -> Operation:
        nonlocal died
        moved = original(ctx, operation, event=event, to_state=to_state, now=now)
        if to_state is OperationState.ATTEMPTING and not died:
            died = True
            raise _TheRunDiedAfterTheAttemptError("the run died after the attempt was durable")
        return moved

    monkeypatch.setattr(records_layer, "move_operation", _die)


def _event_reasons(env: StoreEnv, task_id: TaskId) -> list[str]:
    """Every event type this task has, oldest first."""
    return [event.type.value for event in events_after(env.session, task_id)]


def _resource_of(context: ApplicationContext, request: StageRequest) -> Path:
    """The file a stage request addresses, as the probe will see it.

    Built from the operation's own ``resolved_key`` rather than from a path this
    test invented: the key the store holds is the key the probe is asked about,
    and the two disagreeing would be a test of the test.
    """
    root = context.workspace.selected_root
    key = context.resource_in(request.root_id, request.resource_key).resolved_key
    return root.joinpath(*key.split("/"))


def test_a_run_enters_uncertain_and_refuses_an_operation_a_crash_abandoned(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The recovery pass runs at the front of a stage run, and the run is refused.

    **What is watched is the plan, not the message.** The abandoned operation is
    moved into ``UNCERTAIN`` — the state recovery *enters*, never assumes — and
    the store still holds **one** operation for the work. A layer that replayed
    instead would have written a second one, which is the protocol's fourth
    blocker in the shape a surface takes.
    """
    context = _make_context(env, workspace_root, _allow_all())
    request = _stage_request(run_id=RunId(new_id()))

    _die_after_the_attempt_is_durable(monkeypatch)
    with pytest.raises(_TheRunDiedAfterTheAttemptError):
        run_stage(context, request, _work, now=_MOMENT)
    abandoned = next(iter(_the_operations(env, context.task_id).values()))
    assert abandoned.state is OperationState.ATTEMPTING

    with pytest.raises(ApplicationRefusedError) as raised:
        run_stage(context, request, _work, now=_MOMENT)
    assert raised.value.reason is ApplicationRefusal.OPERATION_UNCERTAIN
    assert str(abandoned.operation_id) in raised.value.detail, (
        "the refusal names the operation the operator has to answer"
    )
    assert "task reconcile" in raised.value.detail, "and says what answers it"

    operations = list_operations(env.session, context.task_id)
    assert len(operations) == 1, (
        f"the refused run planned a second operation for one piece of work: {operations}"
    )
    assert operations[0].state is OperationState.UNCERTAIN
    reasons = _event_reasons(env, context.task_id)
    assert reasons.count(EventType.OPERATION_UNCERTAIN.value) == 1
    assert EventType.OPERATION_RECONCILED.value not in reasons, (
        "the pass entered doubt; it did not answer it"
    )


def test_the_recovery_pass_leaves_a_task_with_nothing_abandoned_untouched(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The ordinary case is no case: nothing abandoned, nothing written.

    **Why this is here.** The pass runs on every stage run, so a pass that wrote
    an ``operation_uncertain`` event, or blocked a stage, when nothing was
    abandoned would put a crash in the record of every task that never had one.
    """
    context = _make_context(env, workspace_root, _allow_all())

    assert reconcile_abandoned(context) == ()
    result = run_stage(context, _stage_request(run_id=RunId(new_id())), _work, now=_MOMENT)
    assert result.operation.state is OperationState.CONFIRMED
    assert EventType.OPERATION_UNCERTAIN.value not in _event_reasons(env, context.task_id)


def test_a_reconciled_absent_effect_is_authorised_again_and_the_next_run_uses_it(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nothing at the path means the effect provably did not land, so it is replayed.

    **The same operation performs the replay**, not a new one: the work was never
    done, and two records of it would say it was done twice.
    """
    context = _make_context(env, workspace_root, _allow_all())
    request = _stage_request(run_id=RunId(new_id()))
    _die_after_the_attempt_is_durable(monkeypatch)
    with pytest.raises(_TheRunDiedAfterTheAttemptError):
        run_stage(context, request, _work, now=_MOMENT)
    with pytest.raises(ApplicationRefusedError):
        run_stage(context, request, _work, now=_MOMENT)

    abandoned = next(iter(_the_operations(env, context.task_id).values()))
    _resource_of(context, request).unlink(missing_ok=True)
    outcome = resolve_abandoned(context, abandoned.operation_id, expected_sha256=_HASH)

    assert outcome.resolution.value == "replay_safe"
    assert outcome.resulting_state is OperationState.AUTHORIZED
    assert outcome.replay_permitted

    result = run_stage(context, request, _work, now=_MOMENT)
    operations = list_operations(env.session, context.task_id)
    assert len(operations) == 1, (
        "the replay was performed by the operation the crash abandoned, so the log "
        f"says the work was planned once; found {operations}"
    )
    assert result.operation.operation_id == abandoned.operation_id
    assert result.operation.state is OperationState.CONFIRMED


def test_a_reconciled_landed_effect_is_confirmed_by_the_probe_and_not_by_the_run(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bytes matching what the operation predicted mean the effect landed.

    **The confirmation is the probe's, and it is recorded as such** — the event
    carries its payload, which is the distinction ADR-0004's evidence states
    exist for: what was concluded, and on what basis. And a landed effect is
    **not replay-permitted**: replaying it would be a second write.
    """
    context = _make_context(env, workspace_root, _allow_all())
    request = _stage_request(run_id=RunId(new_id()))
    _die_after_the_attempt_is_durable(monkeypatch)
    with pytest.raises(_TheRunDiedAfterTheAttemptError):
        run_stage(context, request, _work, now=_MOMENT)
    entered = reconcile_abandoned(context)
    assert [operation.operation_id for operation in entered] == [
        next(iter(_the_operations(env, context.task_id).values())).operation_id
    ], "the pass reports the operation it moved into doubt"
    abandoned = next(iter(_the_operations(env, context.task_id).values()))
    assert abandoned.state is OperationState.UNCERTAIN

    resource = _resource_of(context, request)
    resource.parent.mkdir(parents=True, exist_ok=True)
    resource.write_bytes(b"a,b\n1,2\n")

    outcome = resolve_abandoned(
        context, abandoned.operation_id, expected_sha256=content_hash(resource)
    )
    assert outcome.resolution.value == "confirmed"
    assert outcome.resulting_state is OperationState.CONFIRMED
    assert not outcome.replay_permitted
    assert EventType.OPERATION_RECONCILED.value in _event_reasons(env, context.task_id)


def test_a_reconciled_conflict_keeps_the_doubt_open_writes_nothing_and_refuses(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Other bytes at the path are a human's decision, not an automatic answer.

    **The refusal has to keep the doubt open.** A conflict resolved as
    ``replay_safe`` would let the next run write over a file this operation did
    not produce, which is the one thing the probe's contract exists to prevent.
    """
    context = _make_context(env, workspace_root, _allow_all())
    request = _stage_request(run_id=RunId(new_id()))
    _die_after_the_attempt_is_durable(monkeypatch)
    with pytest.raises(_TheRunDiedAfterTheAttemptError):
        run_stage(context, request, _work, now=_MOMENT)
    entered = reconcile_abandoned(context)
    assert [operation.operation_id for operation in entered] == [
        next(iter(_the_operations(env, context.task_id).values())).operation_id
    ], "the pass reports the operation it moved into doubt"
    abandoned = next(iter(_the_operations(env, context.task_id).values()))
    assert abandoned.state is OperationState.UNCERTAIN

    resource = _resource_of(context, request)
    resource.parent.mkdir(parents=True, exist_ok=True)
    resource.write_bytes(b"not what the operation predicted\n")
    before = resource.read_bytes()

    with pytest.raises(ApplicationRefusedError) as raised:
        resolve_abandoned(context, abandoned.operation_id, expected_sha256=_HASH)
    assert raised.value.reason is ApplicationRefusal.OPERATION_CONFLICT

    assert next(iter(_the_operations(env, context.task_id).values())).state is (
        OperationState.UNCERTAIN
    )
    assert resource.read_bytes() == before, "and nothing was written to the path it probed"

    with pytest.raises(ApplicationRefusedError) as again:
        run_stage(context, request, _work, now=_MOMENT)
    assert again.value.reason is ApplicationRefusal.OPERATION_UNCERTAIN


def test_reconcile_refuses_a_value_that_is_not_a_digest_and_a_settled_operation(
    env: StoreEnv, workspace_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Three refusals a caller must not be able to mistake for a resolution.

    A malformed hash is the caller's mistake rather than a fact about the
    filesystem; no such operation is a name that is not in the store; and an
    operation that is not ``UNCERTAIN`` is settled, so probing it would write a
    reconciliation the record cannot support.
    """
    context = _make_context(env, workspace_root, _allow_all())
    request = _stage_request(run_id=RunId(new_id()))

    with pytest.raises(ApplicationRefusedError) as short:
        resolve_abandoned(context, OperationId(new_id()), expected_sha256="deadbeef")
    assert short.value.reason is ApplicationRefusal.ARGUMENTS_INVALID

    with pytest.raises(ApplicationRefusedError) as absent:
        resolve_abandoned(context, OperationId(new_id()), expected_sha256=_HASH)
    assert absent.value.reason is ApplicationRefusal.OPERATION_NOT_FOUND

    _die_after_the_attempt_is_durable(monkeypatch)
    with pytest.raises(_TheRunDiedAfterTheAttemptError):
        run_stage(context, request, _work, now=_MOMENT)
    abandoned = next(iter(_the_operations(env, context.task_id).values()))
    reconcile_abandoned(context)
    assert abandoned.operation_id is not None

    outcome = resolve_abandoned(
        context,
        next(iter(_the_operations(env, context.task_id).values())).operation_id,
        expected_sha256=_HASH,
    )
    assert outcome.resulting_state is OperationState.AUTHORIZED
    with pytest.raises(ApplicationRefusedError) as settled:
        resolve_abandoned(context, abandoned.operation_id, expected_sha256=_HASH)
    assert settled.value.reason is ApplicationRefusal.OPERATION_NOT_UNCERTAIN, (
        "an authorised operation was never attempted, so there is no doubt to answer"
    )


# --------------------------------------------------------------------------- #
# the mentor line's layer operations
# --------------------------------------------------------------------------- #


#: The key the mentor line's chain material is filed under.
_MENTOR_KEY = "iss-gold-a-r1"

#: What the rule the tests below write says.
_RULE_STATEMENT = (
    "When the claim rests on a comparison, the advisor asks for the baseline to be named."
)


@dataclass(frozen=True)
class _MentorChain:
    """A chain with a keyed comment, the change that answered it, and the judgement."""

    context: ApplicationContext
    chain: ChainEnv
    comment: FeedbackEvent
    edit_action_id: str
    response_link_id: str


@pytest.fixture()
def mentor_chain(env: StoreEnv, tmp_path: Path) -> _MentorChain:
    """A chain with a comment under a key, a change answering it, and a judgement.

    **The comment comes from the reader** -- the chain's own operation
    records it, because that is what puts the advisor's words in the
    chain -- **and the judgement is written by hand**, because writing the
    judgement *is* the judgement.
    """
    workspace_root = tmp_path / "mentor-workspace"
    workspace_root.mkdir()
    chain = build_chain(env.store(), workspace_root, comments=(a_comment("201"),))
    events = record_feedback(
        chain.context,
        project_id=chain.project_id,
        version_id=chain.version_id,
        now=_MOMENT,
    )
    comment = set_issue_key(
        chain.context,
        feedback_id=events[0].feedback_id,
        issue_key=_MENTOR_KEY,
        now=_MOMENT,
    )
    session = chain.context.store.session
    edit_action_id = "edit-201"
    session.add(
        EditActionRow(
            edit_action_id=edit_action_id,
            feedback_id=comment.feedback_id,
            version_edge_id=chain.edge_id,
            actor_kind="student",
            grade="observed",
            created_at=_MOMENT,
        )
    )
    response_link_id = "resp-r1"
    session.add(
        ResponseLinkRow(
            response_link_id=response_link_id,
            feedback_id=comment.feedback_id,
            edit_action_id=edit_action_id,
            state="addressed",
            grade="human_verified",
            decided_by="user",
            decided_at=_MOMENT,
            evidence_refs=[f"check:{_MENTOR_KEY}"],
            created_at=_MOMENT,
        )
    )
    session.flush()
    return _MentorChain(
        context=chain.context,
        chain=chain,
        comment=comment,
        edit_action_id=edit_action_id,
        response_link_id=response_link_id,
    )


def _rule_draft(rule_id: str = "rule-1", version: int = 1) -> guidance_layer.RuleDraft:
    """A rule's fields, as the layer's write takes them."""
    return guidance_layer.RuleDraft(
        rule_id=rule_id,
        version=version,
        issue_type="method_and_hypothesis",
        statement=_RULE_STATEMENT,
        rule_context="A results section whose claim is comparative.",
        scope="Empirical papers in this group's field.",
        example="The comment of 2026-03-02 on the ablation paragraph.",
        proposed_by="distil-run-7",
        sources=(_MENTOR_KEY,),
        proposed_at=_MOMENT,
    )


def _spec_draft(role_id: str = "trajectory", role_version: int = 1) -> roles_layer.RoleSpecDraft:
    """A role's contract, as the layer's write takes it."""
    return roles_layer.RoleSpecDraft(
        role_id=role_id,
        role_version=role_version,
        objective="Align the advisor's comments with the edits actually made.",
        input_schema="TrajectoryInput",
        output_schema="TrajectoryCandidate",
        allowed_capabilities=(CapabilityId.SOURCE_READ,),
        forbidden_actions=FORBIDDEN_ACTIONS,
        allowed_data_purposes=("guidance_review",),
        provider_routing_policy="none",
        cost_budget=None,
        token_budget=1,
        timeout_seconds=60,
        retry_policy="no-retry",
        fallback_policy="abstain",
        abstain_conditions=("material_under_two_comments",),
        escalation_conditions=("a_fork_in_the_graph",),
        prompt_template_version="trajectory-v1",
        model_config_ref="configs/model.json",
        defined_at=_MOMENT,
    )


# -- the chain's facts ------------------------------------------------------ #


def test_the_layer_reads_the_chains_comments_for_the_keys_it_is_given(
    mentor_chain: _MentorChain,
) -> None:
    """The chain's comments are read by key, and a key with none gives none.

    **The key is the filter, and nothing else is.** A comment filed under
    another key is not the one that was asked for, and a key the chain
    holds nothing under is an empty answer rather than somebody else's
    comment.
    """
    found = chain_layer.read_comments(mentor_chain.context, issue_keys=[_MENTOR_KEY])
    assert [comment.feedback_id for comment in found] == [mentor_chain.comment.feedback_id]
    assert found[0].comment_text == mentor_chain.comment.comment_text
    assert found[0].version_id == mentor_chain.chain.version_id
    assert found[0].anchor_text == mentor_chain.comment.anchor_text
    assert chain_layer.read_comments(mentor_chain.context, issue_keys=["iss-nowhere"]) == ()


def test_the_layer_reads_the_changes_that_answer_the_comments_it_is_given(
    mentor_chain: _MentorChain,
) -> None:
    """A change is read by the comment it answers, and by nothing else.

    **Who made the change and how good it is come back with it**, because
    a reader that could not tell a student's change from a model's would
    be reading the actor out of nothing.
    """
    found = chain_layer.read_edits(
        mentor_chain.context, feedback_ids=[mentor_chain.comment.feedback_id]
    )
    assert [edit.edit_action_id for edit in found] == [mentor_chain.edit_action_id]
    assert found[0].feedback_id == mentor_chain.comment.feedback_id
    assert found[0].actor_kind == "student"
    assert found[0].grade == "observed"
    assert chain_layer.read_edits(mentor_chain.context, feedback_ids=["fb-nowhere"]) == ()


def test_the_layer_reads_the_judgements_states_and_nothing_else(
    mentor_chain: _MentorChain,
) -> None:
    """The state is the judgement, and the layer reports the states the chain holds.

    **Which states count as standing is the caller's rule**, so the layer
    reports the four states the schema closes and decides nothing among
    them.
    """
    states = chain_layer.read_response_states(
        mentor_chain.context, feedback_ids=[mentor_chain.comment.feedback_id]
    )
    assert states == ("addressed",)
    assert chain_layer.read_response_states(mentor_chain.context, feedback_ids=["fb-nowhere"]) == ()


def test_the_layer_reads_the_material_a_version_was_made_from(
    mentor_chain: _MentorChain,
) -> None:
    """The path is the workspace-relative spelling, and a version with none is absent.

    **The path is what the permission layer is asked about**, so it is the
    spelling
    :meth:`~labcairn.application.context.ApplicationContext.resource_for`
    resolves -- and a version whose material the ledger does not hold
    names no path at all.
    """
    paths = chain_layer.read_material_paths(
        mentor_chain.context, version_ids=[mentor_chain.chain.version_id]
    )
    assert list(paths) == [mentor_chain.chain.version_id]
    assert paths[mentor_chain.chain.version_id].endswith("manuscript.docx")
    assert chain_layer.read_material_paths(mentor_chain.context, version_ids=["ver-nowhere"]) == {}


def test_the_layer_reads_the_projects_graph_and_only_its_accepted_edges(
    mentor_chain: _MentorChain,
) -> None:
    """The versions the project holds, and the accepted edges between the ones named.

    **An edge between two versions the caller did not name says nothing
    about the order the caller asked for**, so it is not in the answer;
    and a version the project does not hold is absent rather than
    reported as a round nobody has.
    """
    graph = chain_layer.read_project_graph(
        mentor_chain.context,
        project_id=mentor_chain.chain.project_id,
        version_ids=("ver-1", "ver-2"),
    )
    assert graph.version_ids == frozenset({"ver-1", "ver-2"})
    assert [(edge.parent_version_id, edge.child_version_id) for edge in graph.edges] == [
        ("ver-1", "ver-2")
    ]
    alone = chain_layer.read_project_graph(
        mentor_chain.context,
        project_id=mentor_chain.chain.project_id,
        version_ids=("ver-1",),
    )
    assert alone.version_ids == frozenset({"ver-1"})
    assert alone.edges == ()


def test_the_layer_refuses_a_version_that_belongs_to_another_project(
    mentor_chain: _MentorChain,
) -> None:
    """A version the store holds under another project is not this chain's.

    **"The version does not exist" and "the version is another project's"
    are both outside this project**, and the guard refuses both for the
    same reason: a listing narrowed to that version would answer about a
    chain this one is not. The rows are written directly, the way the
    version graph's scaffolding writes them -- a second project is not
    something the product can be asked to write here -- and the version
    **is** in the store, so this witness cannot pass by the id being
    unknown.
    """
    session = mentor_chain.context.store.session
    ensure_workspace(session, "ws-1")
    session.add(
        PaperProjectRow(
            project_id="proj-other",
            workspace_id="ws-1",
            subject_pseudonym="subject-other",
            consent_ref=None,
            created_at=_MOMENT,
        )
    )
    session.add(
        PaperVersionRow(
            version_id="ver-other",
            project_id="proj-other",
            source_id=mentor_chain.chain.source_id,
            source_content_sha256=None,
            version_label_raw="manuscript.docx",
            stage_candidate="advisor_reviewed",
            status="resolved",
            created_at=_MOMENT,
        )
    )
    session.commit()

    with pytest.raises(ApplicationRefusedError) as caught:
        chain_layer.read_issue_keys(
            mentor_chain.context,
            project_id=mentor_chain.chain.project_id,
            version_ids=("ver-other",),
        )
    assert caught.value.reason is ApplicationRefusal.CHAIN_VERSION_NOT_FOUND

    # **And the project's own version is served**, so the refusal is about
    # the version that does not belong and not about the listing.
    assert chain_layer.read_issue_keys(
        mentor_chain.context,
        project_id=mentor_chain.chain.project_id,
        version_ids=(mentor_chain.chain.version_id,),
    ) == (_MENTOR_KEY,)


# -- the chain's write doors ------------------------------------------------- #

#: The six write doors, and the module of the domain function each one delegates
#: to. **Measured, not remembered**: the row for a door is compared against the
#: consent call that module's own source makes for it, by
#: :func:`_consent_capabilities_of`, so a row that names a permission the door
#: does not ask is caught rather than read.
_WRITE_DOORS: dict[str, str] = {
    "record_feedback": "feedback.py",
    "record_edit": "edits.py",
    "record_revision_events": "revisions.py",
    "record_response": "responses.py",
    "settle_reply": "replies.py",
    "record_assessment": "assessments.py",
}


def _consent_capabilities_of(module_path: Path, function_name: str) -> frozenset[str]:
    """The capabilities a domain door can ask, read out of its own source.

    **The door, and the private helpers it reaches inside its own module.** The
    settlement door is the reason the walk is not just the body: it asks nothing
    itself, and asks ``source.read`` only in the helper that checks the address
    a settlement resolves. A row that named a permission nothing on that path
    asks would be a row that says something false.
    """
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    bodies = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}

    asked: set[str] = set()
    seen: set[str] = set()
    pending = [function_name]
    while pending:
        name = pending.pop()
        if name in seen or name not in bodies:
            continue
        seen.add(name)
        for node in ast.walk(bodies[name]):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name) and func.id in bodies:
                pending.append(func.id)
            if not (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)):
                continue
            if func.value.id != "consent":
                continue
            for keyword in node.keywords:
                value = keyword.value
                if (
                    keyword.arg == "capability"
                    and isinstance(value, ast.Attribute)
                    and isinstance(value.value, ast.Name)
                    and value.value.id == "CapabilityId"
                ):
                    asked.add(str(getattr(CapabilityId, value.attr).value))
    return frozenset(asked)


def _table_row_for(operation: str) -> str:
    """The capability-table row written for one operation, or ``None``."""
    import labcairn.application as application

    match = re.search(rf"^``{operation}``\s+(.*)$", application.__doc__ or "", re.MULTILINE)
    assert match is not None, f"the capability table has no row for {operation!r}"
    return match.group(1)


def test_the_chain_write_doors_are_operations_of_the_layer() -> None:
    """The chain's six write doors are exported by the layer and called through it.

    **They were not.** Every read of the chain has been an operation of the
    layer since this module was written, and every write was reached by a caller
    importing ``labcairn.papers`` directly -- so a comment, an edit, a reply or
    an assessment entered the chain by whichever module the caller happened to
    think of, and the consent accounting that goes with each door was not the
    layer's to hold. **A chain the layer cannot write is a chain whose consent
    accounting depends on the caller**, and that is the drift this test closes.
    """
    import labcairn.application as application

    for operation in _WRITE_DOORS:
        assert operation in application.__all__, f"{operation} is not exported by the layer"
        door = getattr(application, operation)
        assert callable(door), f"{operation} is exported but is not callable"
        assert _table_row_for(operation), f"{operation} has no capability row"


def test_the_write_door_rows_name_the_capability_the_door_asks(repo_root: Path) -> None:
    """Every row is the permission the domain function's own `consent` call asks.

    **The table is the layer's account of itself, and a wrong capability is a
    false statement, not a typo.** The both-ways witness checks that a row
    exists for every export and that no row names a gone export; it cannot read
    the second column. So this witness reads the door: it takes the
    ``capability=CapabilityId.`` of every consent call in the door's source and
    in the helpers it reaches inside its own module, and compares that set with
    the capability the row names. **The two must be equal in both directions** —
    a row that names a permission the door never asks is refused, and so is a
    door that asks a permission the row does not name.
    """
    papers = repo_root / "src" / "labcairn" / "papers"
    for operation, module in _WRITE_DOORS.items():
        asked = _consent_capabilities_of(papers / module, operation)
        assert asked, f"{operation} asks no capability anywhere -- the row would name one"
        row = _table_row_for(operation)
        named = frozenset(re.findall(r"`([a-z]+\.[a-z]+)`", row))
        assert named == asked, (
            f"the row for {operation} names {sorted(named)}, but its domain function "
            f"asks {sorted(asked)} (in {module})"
        )


def test_the_settlement_door_asks_nothing_until_it_places_the_change(
    mentor_chain: _MentorChain,
) -> None:
    """The settlement row's condition is the door's behaviour, and both are measured.

    **A settlement that places nothing reads nothing.** ``anchor_status`` of
    ``unknown`` is the default, and a pending settlement with it writes a
    judgement row with no policy call on the path -- so the door is refused by a
    denying policy only when it resolves an address and reads the manuscript
    there. **The row says so, and this is the witness that it says so truly.**
    """
    denied = ApplicationContext(
        workspace=mentor_chain.context.workspace,
        store=mentor_chain.context.store,
        policy=_deny_all(),
        ledger=mentor_chain.context.ledger,
    )
    session = mentor_chain.context.store.session
    objection, answer = "The baseline is not named.", "Named in section 2."
    for reply_id, paragraph in (("rp-layer-a", 0), ("rp-layer-b", 1)):
        session.add(
            ReplyRow(
                reply_id=reply_id,
                project_id=mentor_chain.chain.project_id,
                version_id=mentor_chain.chain.version_id,
                objection_party="reviewer",
                objection_text=objection,
                objection_text_sha256=hashlib.sha256(objection.encode()).hexdigest(),
                objection_paragraph=paragraph,
                answer_party="author",
                answer_text=answer,
                answer_text_sha256=hashlib.sha256(answer.encode()).hexdigest(),
                answer_paragraph=paragraph + 1,
                pairing_grade="observed",
                created_at=_MOMENT,
            )
        )
    session.commit()

    settled = chain_layer.settle_reply(
        denied,
        settlement_id="set-unknown",
        reply_id="rp-layer-a",
        state="pending",
        now=_MOMENT,
    )
    assert settled.anchor_status == "unknown"

    _assert_refused(
        lambda: chain_layer.settle_reply(
            denied,
            settlement_id="set-resolved",
            reply_id="rp-layer-b",
            state="pending",
            change_version_id=mentor_chain.chain.second_version_id,
            change_paragraph=0,
            anchor_status="resolved",
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )


def test_the_layer_write_doors_refuse_what_the_doors_refuse(mentor_chain: _MentorChain) -> None:
    """One witness per wired door: the layer path refuses exactly what the domain path does.

    **The wiring is a seam, not an alias.** Each door was called by its own
    module and by the layer with the same argument that it refuses, and the two
    refusals are compared by name -- **not by exception type alone**, because a
    layer that wrapped every domain refusal in one generic name would pass that
    test and tell a surface nothing.

    The refusals chosen are the ones reachable with no manuscript read at all:
    a thing the store does not hold. The policy refusal is witnessed separately,
    by :func:`test_the_layer_write_doors_answer_to_the_policy_that_governs_them`.
    """
    from labcairn.papers.assessments import record_assessment as domain_record_assessment
    from labcairn.papers.edits import record_edit as domain_record_edit
    from labcairn.papers.replies import settle_reply as domain_settle_reply
    from labcairn.papers.responses import record_response as domain_record_response
    from labcairn.papers.revisions import record_revision_events as domain_record_revision_events

    context = mentor_chain.context
    cases: tuple[
        tuple[str, Callable[[], object], Callable[[], object], ApplicationRefusal], ...
    ] = (
        (
            "record_feedback",
            lambda: chain_layer.record_feedback(
                context, project_id="proj-ghost", version_id="ver-1", now=_MOMENT
            ),
            lambda: record_feedback(
                context, project_id="proj-ghost", version_id="ver-1", now=_MOMENT
            ),
            ApplicationRefusal.CHAIN_PROJECT_NOT_FOUND,
        ),
        (
            "record_edit",
            lambda: chain_layer.record_edit(
                context,
                edit_action_id="edit-ghost",
                version_edge_id="edge-ghost",
                actor_kind="human",
                now=_MOMENT,
            ),
            lambda: domain_record_edit(
                context,
                edit_action_id="edit-ghost",
                version_edge_id="edge-ghost",
                actor_kind="human",
                now=_MOMENT,
            ),
            ApplicationRefusal.CHAIN_VERSION_NOT_FOUND,
        ),
        (
            "record_revision_events",
            lambda: chain_layer.record_revision_events(
                context, project_id="proj-ghost", version_id="ver-1", now=_MOMENT
            ),
            lambda: domain_record_revision_events(
                context, project_id="proj-ghost", version_id="ver-1", now=_MOMENT
            ),
            ApplicationRefusal.CHAIN_PROJECT_NOT_FOUND,
        ),
        (
            "record_response",
            lambda: chain_layer.record_response(
                context,
                response_link_id="resp-ghost",
                feedback_id="fb-ghost",
                edit_action_id=mentor_chain.edit_action_id,
                state="addressed",
                decided_by="rule",
                decided_at=_MOMENT,
                evidence_refs=("ev-1",),
                now=_MOMENT,
            ),
            lambda: domain_record_response(
                context,
                response_link_id="resp-ghost",
                feedback_id="fb-ghost",
                edit_action_id=mentor_chain.edit_action_id,
                state="addressed",
                decided_by="rule",
                decided_at=_MOMENT,
                evidence_refs=("ev-1",),
                now=_MOMENT,
            ),
            ApplicationRefusal.CHAIN_FEEDBACK_NOT_FOUND,
        ),
        (
            "settle_reply",
            lambda: chain_layer.settle_reply(
                context,
                settlement_id="set-ghost",
                reply_id="rp-ghost",
                state="pending",
                now=_MOMENT,
            ),
            lambda: domain_settle_reply(
                context,
                settlement_id="set-ghost",
                reply_id="rp-ghost",
                state="pending",
                now=_MOMENT,
            ),
            ApplicationRefusal.CHAIN_REPLY_NOT_FOUND,
        ),
        (
            "record_assessment",
            lambda: chain_layer.record_assessment(
                context,
                assessment_id="as-ghost",
                project_id="proj-ghost",
                assessment="The baseline is named now.",
                outcome="established",
                basis="revised_manuscript",
                assessor_kind="advisor",
                evidence_refs=("ev-1",),
                now=_MOMENT,
            ),
            lambda: domain_record_assessment(
                context,
                assessment_id="as-ghost",
                project_id="proj-ghost",
                assessment="The baseline is named now.",
                outcome="established",
                basis="revised_manuscript",
                assessor_kind="advisor",
                evidence_refs=("ev-1",),
                now=_MOMENT,
            ),
            ApplicationRefusal.CHAIN_PROJECT_NOT_FOUND,
        ),
    )

    for name, layer_call, domain_call, reason in cases:
        layer_refused = _assert_refused(layer_call, reason)
        domain_refused = _assert_refused(domain_call, reason)
        assert layer_refused.reason is domain_refused.reason, name
        assert layer_refused.reason.value == domain_refused.reason.value, name


def test_the_assessment_door_refuses_its_two_judgement_refusals_through_the_layer(
    mentor_chain: _MentorChain,
) -> None:
    """The assessment door's own two refusals arrive through the layer, named.

    **The fourth ring's refusals are not existence refusals.** An assessment
    about an issue the chain does not hold, and an assessment with no evidence
    behind it, are the two ways the fourth ring says *no* to a judgement; both
    are reached only inside a real project with a real keyed comment, and both
    are called here through the layer rather than through the domain module.
    """
    context = mentor_chain.context

    _assert_refused(
        lambda: chain_layer.record_assessment(
            context,
            assessment_id="as-nowhere",
            project_id=mentor_chain.chain.project_id,
            assessment="The baseline is named now.",
            outcome="established",
            basis="revised_manuscript",
            assessor_kind="advisor",
            issue_key="iss-nowhere",
            evidence_refs=("ev-1",),
            now=_MOMENT,
        ),
        ApplicationRefusal.CHAIN_ASSESSMENT_ISSUE_NOT_FOUND,
    )
    _assert_refused(
        lambda: chain_layer.record_assessment(
            context,
            assessment_id="as-bare",
            project_id=mentor_chain.chain.project_id,
            assessment="The baseline is named now.",
            outcome="established",
            basis="revised_manuscript",
            assessor_kind="advisor",
            issue_key=_MENTOR_KEY,
            evidence_refs=(),
            now=_MOMENT,
        ),
        ApplicationRefusal.CHAIN_ASSESSMENT_NEEDS_EVIDENCE,
    )


def test_the_layer_write_doors_answer_to_the_policy_that_governs_them(
    mentor_chain: _MentorChain,
) -> None:
    """A policy that denies the material denies the write, through the layer.

    **This is the witness that the wiring does not skip the consent call.** Each
    door asks its permission on the manuscript the row is drawn from before it
    writes, and a context whose policy denies everything must be refused at that
    call -- reached through the layer, with the refusal named
    ``permission_denied`` rather than the thing-not-found name of the earlier
    checks. **A layer operation that wrote without asking would let all five
    through**, and this test would stay green for none of them.
    """
    denied = ApplicationContext(
        workspace=mentor_chain.context.workspace,
        store=mentor_chain.context.store,
        policy=_deny_all(),
        ledger=mentor_chain.context.ledger,
    )
    from labcairn.papers.assessments import record_assessment as domain_record_assessment
    from labcairn.papers.edits import record_edit as domain_record_edit
    from labcairn.papers.responses import record_response as domain_record_response
    from labcairn.papers.revisions import record_revision_events as domain_record_revision_events

    project_id = mentor_chain.chain.project_id
    comment_id = mentor_chain.comment.feedback_id

    _assert_refused(
        lambda: chain_layer.record_feedback(
            denied, project_id=project_id, version_id=mentor_chain.chain.version_id, now=_MOMENT
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    _assert_refused(
        lambda: chain_layer.record_edit(
            denied,
            edit_action_id="edit-denied",
            version_edge_id=mentor_chain.chain.edge_id,
            actor_kind="human",
            feedback_id=comment_id,
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    _assert_refused(
        lambda: chain_layer.record_revision_events(
            denied, project_id=project_id, version_id=mentor_chain.chain.version_id, now=_MOMENT
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    _assert_refused(
        lambda: chain_layer.record_response(
            denied,
            response_link_id="resp-denied",
            feedback_id=comment_id,
            edit_action_id=mentor_chain.edit_action_id,
            state="addressed",
            decided_by="rule",
            decided_at=_MOMENT,
            evidence_refs=("ev-1",),
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    _assert_refused(
        lambda: chain_layer.record_assessment(
            denied,
            assessment_id="as-denied",
            project_id=project_id,
            assessment="The baseline is named now.",
            outcome="established",
            basis="revised_manuscript",
            assessor_kind="advisor",
            issue_key=_MENTOR_KEY,
            evidence_refs=("ev-1",),
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    # And the domain path, on the same denial, for the same name: the layer holds
    # the seam, but it does not hold a different verdict.
    _assert_refused(
        lambda: domain_record_edit(
            denied,
            edit_action_id="edit-denied-domain",
            version_edge_id=mentor_chain.chain.edge_id,
            actor_kind="human",
            feedback_id=comment_id,
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    _assert_refused(
        lambda: domain_record_revision_events(
            denied, project_id=project_id, version_id=mentor_chain.chain.version_id, now=_MOMENT
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    _assert_refused(
        lambda: domain_record_response(
            denied,
            response_link_id="resp-denied-domain",
            feedback_id=comment_id,
            edit_action_id=mentor_chain.edit_action_id,
            state="addressed",
            decided_by="rule",
            decided_at=_MOMENT,
            evidence_refs=("ev-1",),
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )
    _assert_refused(
        lambda: domain_record_assessment(
            denied,
            assessment_id="as-denied-domain",
            project_id=project_id,
            assessment="The baseline is named now.",
            outcome="established",
            basis="revised_manuscript",
            assessor_kind="advisor",
            issue_key=_MENTOR_KEY,
            evidence_refs=("ev-1",),
            now=_MOMENT,
        ),
        ApplicationRefusal.PERMISSION_DENIED,
    )


def test_a_comment_written_through_the_layer_lands_in_the_chain(
    env: StoreEnv, tmp_path: Path
) -> None:
    """The layer path really writes, and the layer's own read finds the row.

    **A delegation that returned nothing would still refuse correctly.** So one
    write is run end to end through the layer: the comment the manuscript holds
    is recorded by ``chain_layer.record_feedback``, keyed by the domain's
    ``set_issue_key``, and read back by ``chain_layer.read_comments``.
    """
    workspace_root = tmp_path / "layer-write-workspace"
    workspace_root.mkdir()
    chain = build_chain(env.store(), workspace_root, comments=(a_comment("202"),))
    events = chain_layer.record_feedback(
        chain.context, project_id=chain.project_id, version_id=chain.version_id, now=_MOMENT
    )
    assert len(events) == 1, "the layer path recorded the manuscript's comment"

    keyed = set_issue_key(
        chain.context,
        feedback_id=events[0].feedback_id,
        issue_key="iss-layer-write",
        now=_MOMENT,
    )
    found = chain_layer.read_comments(chain.context, issue_keys=["iss-layer-write"])
    assert [comment.feedback_id for comment in found] == [keyed.feedback_id]
    assert found[0].comment_text == events[0].comment_text


# -- the guidance memory's rules --------------------------------------------- #


def test_the_layer_reads_a_rule_with_its_sources_and_its_cases(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The rule comes back whole, and a rule that is not there is refused.

    **The cases come back in the same read** -- a counterexample is part
    of the answer, and a reader that had to ask twice could be answered
    twice differently.
    """
    context = _make_context(env, workspace_root, _allow_all())
    guidance_layer.write_guidance_rule_version(context, _rule_draft())
    guidance_layer.write_guidance_counterexample(
        context,
        rule_id="rule-1",
        statement="The ablation paragraph of 2026-03-09 named its baseline.",
        recorded_by="reader-2",
        recorded_at=_MOMENT,
        issue_key=None,
    )
    found = guidance_layer.read_guidance_rule(context, rule_id="rule-1")
    assert found.version == 1
    assert found.state == "candidate"
    assert found.sources == (_MENTOR_KEY,)
    assert [case.recorded_by for case in found.counterexamples] == ["reader-2"]
    with pytest.raises(ApplicationRefusedError) as absent:
        guidance_layer.read_guidance_rule(context, rule_id="rule-nowhere")
    assert absent.value.reason is ApplicationRefusal.GUIDANCE_RULE_NOT_FOUND


def test_the_layer_reads_the_highest_version_of_every_rule(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The memory keeps its past, and the read serves each rule's newest words.

    **The old rows stay in the table and out of the answer**, so a rule
    that has been reworded comes back once, at its highest version.
    """
    context = _make_context(env, workspace_root, _allow_all())
    guidance_layer.write_guidance_rule_version(context, _rule_draft("rule-1", 1))
    guidance_layer.write_guidance_rule_version(context, _rule_draft("rule-1", 2))
    guidance_layer.write_guidance_rule_version(context, _rule_draft("rule-2", 1))
    found = guidance_layer.read_guidance_rules(context)
    assert sorted((rule.rule_id, rule.version) for rule in found) == [
        ("rule-1", 2),
        ("rule-2", 1),
    ]


def test_the_layer_writes_a_rule_version_with_its_source_bindings(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The row and its source bindings are written, and the rule lands as a candidate.

    **A rule whose sources were not bound would be a rule nobody can
    check**, so the bindings are part of the write and not a separate act
    that a caller could forget.
    """
    context = _make_context(env, workspace_root, _allow_all())
    written = guidance_layer.write_guidance_rule_version(context, _rule_draft())
    assert written.state == "candidate"
    assert written.sources == (_MENTOR_KEY,)
    session = context.store.session
    row = session.get(GuidanceRuleRow, ("rule-1", 1))
    assert row is not None
    assert row.statement == _RULE_STATEMENT
    assert row.context == "A results section whose claim is comparative."
    bindings = session.scalars(
        select(GuidanceRuleSourceRow.issue_key).where(GuidanceRuleSourceRow.rule_id == "rule-1")
    ).all()
    assert list(bindings) == [_MENTOR_KEY]


def test_the_layer_confirms_a_candidate_and_refuses_anything_else(
    env: StoreEnv, workspace_root: Path
) -> None:
    """Only a candidate can be confirmed, and the confirmation names who and when.

    **The closed state machine is the layer's to refuse** (ADR-0016 D8): a
    rule that has already been confirmed is not a proposal any more, and
    confirming it again would overwrite a decision rather than make one.
    """
    context = _make_context(env, workspace_root, _allow_all())
    guidance_layer.write_guidance_rule_version(context, _rule_draft())
    confirmed = guidance_layer.write_guidance_rule_confirmation(
        context, rule_id="rule-1", confirmed_by="the-advisor", confirmed_at=_MOMENT
    )
    assert confirmed.state == "confirmed"
    assert confirmed.confirmed_by == "the-advisor"
    assert confirmed.confirmed_at == _MOMENT
    with pytest.raises(ApplicationRefusedError) as twice:
        guidance_layer.write_guidance_rule_confirmation(
            context, rule_id="rule-1", confirmed_by="reader-3", confirmed_at=_MOMENT
        )
    assert twice.value.reason is ApplicationRefusal.GUIDANCE_TRANSITION_NOT_POSSIBLE


def test_the_layer_disputes_a_rule_and_refuses_a_withdrawn_one(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A dispute carries its reason and names who made it.

    **A withdrawn rule cannot be disputed**: a retraction says the rule
    stopped being true, and disputing it after the fact would put two
    answers on one row.
    """
    context = _make_context(env, workspace_root, _allow_all())
    guidance_layer.write_guidance_rule_version(context, _rule_draft())
    disputed = guidance_layer.write_guidance_rule_resolution(
        context,
        rule_id="rule-1",
        reason="The corpus case where it did not hold.",
        disputed_by="reader-2",
        now=_MOMENT,
    )
    assert disputed.state == "disputed"
    assert disputed.resolution_reason == "The corpus case where it did not hold."
    assert disputed.confirmed_by == "reader-2"
    guidance_layer.write_guidance_rule_withdrawal(
        context, rule_id="rule-1", reason="The source was re-judged."
    )
    with pytest.raises(ApplicationRefusedError) as late:
        guidance_layer.write_guidance_rule_resolution(
            context, rule_id="rule-1", reason="after the fact", disputed_by="r", now=_MOMENT
        )
    assert late.value.reason is ApplicationRefusal.GUIDANCE_TRANSITION_NOT_POSSIBLE


def test_the_layer_withdraws_a_rule_once_and_refuses_the_second(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A withdrawal carries its reason, and the reason is not overwritten.

    **The reason is what makes the retraction learnable**, so the second
    withdrawal is refused rather than replacing the first reason with a
    new one.
    """
    context = _make_context(env, workspace_root, _allow_all())
    guidance_layer.write_guidance_rule_version(context, _rule_draft())
    withdrawn = guidance_layer.write_guidance_rule_withdrawal(
        context, rule_id="rule-1", reason="The source response was re-judged."
    )
    assert withdrawn.state == "withdrawn"
    assert withdrawn.resolution_reason == "The source response was re-judged."
    with pytest.raises(ApplicationRefusedError) as twice:
        guidance_layer.write_guidance_rule_withdrawal(
            context, rule_id="rule-1", reason="a second reason"
        )
    assert twice.value.reason is ApplicationRefusal.GUIDANCE_TRANSITION_NOT_POSSIBLE
    kept = guidance_layer.read_guidance_rule(context, rule_id="rule-1")
    assert kept.resolution_reason == "The source response was re-judged."


def test_the_layer_records_a_counterexample_against_the_rules_version(
    env: StoreEnv, workspace_root: Path
) -> None:
    """The case is bound to the version it challenged, and it comes back with the rule.

    **A rule that is later reworded keeps the cases recorded against the
    wording they challenged**, so the case lands on the version that was
    current when it was recorded.
    """
    context = _make_context(env, workspace_root, _allow_all())
    guidance_layer.write_guidance_rule_version(context, _rule_draft("rule-1", 1))
    guidance_layer.write_guidance_rule_version(context, _rule_draft("rule-1", 2))
    guidance_layer.write_guidance_counterexample(
        context,
        rule_id="rule-1",
        statement="The case.",
        recorded_by="reader-2",
        recorded_at=_MOMENT,
        issue_key=_MENTOR_KEY,
    )
    session = context.store.session
    cases = session.scalars(
        select(GuidanceRuleCounterexampleRow).where(
            GuidanceRuleCounterexampleRow.rule_id == "rule-1"
        )
    ).all()
    assert [(case.version, case.issue_key) for case in cases] == [(2, _MENTOR_KEY)]


# -- the role contracts ----------------------------------------------------- #


def test_the_layer_writes_and_reads_a_role_contract(env: StoreEnv, workspace_root: Path) -> None:
    """The contract lands as a row and comes back as the contract.

    **The vocabularies are the code's**, so the read gives back the
    registered capability and the forbidden actions the architecture
    closes -- and a contract that is not there is refused by name.
    """
    context = _make_context(env, workspace_root, _allow_all())
    written = roles_layer.write_role_spec(context, _spec_draft())
    assert written.role_id == "trajectory"
    assert written.role_version == 1
    assert written.allowed_capabilities == (CapabilityId.SOURCE_READ,)
    assert written.forbidden_actions == FORBIDDEN_ACTIONS
    found = roles_layer.read_role_spec(context, role_id="trajectory")
    assert found == written
    with pytest.raises(ApplicationRefusedError) as absent:
        roles_layer.read_role_spec(context, role_id="nowhere")
    assert absent.value.reason is ApplicationRefusal.ROLE_SPEC_NOT_FOUND


def test_the_layer_refuses_a_second_contract_for_the_same_role_and_version(
    env: StoreEnv, workspace_root: Path
) -> None:
    """A new contract is a new version, not an overwrite of the old one.

    **The terms that were there keep the terms they had**: the second
    write is refused by name, and the row the first write left is
    unchanged.
    """
    context = _make_context(env, workspace_root, _allow_all())
    roles_layer.write_role_spec(context, _spec_draft())
    with pytest.raises(ApplicationRefusedError) as taken:
        roles_layer.write_role_spec(context, _spec_draft())
    assert taken.value.reason is ApplicationRefusal.ROLE_SPEC_ALREADY_DEFINED
    row = context.store.session.get(AgentRoleSpecRow, ("trajectory", 1))
    assert row is not None
    assert json.loads(row.allowed_capabilities) == [CapabilityId.SOURCE_READ.value]
    assert json.loads(row.forbidden_actions) == [action.value for action in FORBIDDEN_ACTIONS]
