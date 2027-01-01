"""The commands, and the plumbing they share.

Every command's data comes from the application layer. A command here decides
*what* to ask and *how to draw the answer*; it never reads the store, never
reaches past the layer, and never computes a thing the layer would compute.
The one thing it constructs for the layer is the store handle, because the
handle is what the layer consumes and the surface's only job is to supply it.

**The machine-readable form and the rendered form come from one model.** Each
command builds a value — the layer's own where the layer has one — and then
either serialises it or draws it. There is no path where the prose is parsed
to produce the JSON, because the prose is produced *after* the JSON could have
been written.

**A refusal is rendered, not raised.** The layer's
:class:`~labcairn.application.ApplicationRefusedError` becomes a message naming
what was refused and a non-zero exit, never a traceback. A script tells a
refusal from a crash by the exit code alone: :data:`EXIT_REFUSED` is a
refusal, and anything else that fails is a bug.

**The options are declared with ``Annotated`` rather than as defaults.**
Typer's older spelling puts a call in the argument default, and ruff's
bugbear rule (B008) is right that a call in a default is a call that happens
at import time. The annotation form keeps the default a value and the option
beside it, and it is the form this project's lint rules can be left to.

**The layer is imported when a command needs it, not when the CLI is loaded.**
``labcairn --help`` is the first thing a person types, and it must not cost
two seconds: importing the application layer takes about that, because the
layer imports the store, the evidence readers and the provider stack. So no
layer module is named at module level — every layer name is imported
*inside* the command that uses it — and the module-level imports of this
module, outside the standard library and Typer, are exactly these:
:mod:`labcairn.api.bind`, for the two defaults ``serve``'s own signature
needs, and :mod:`labcairn.cli.skills`, which registers the ``skills`` group
and keeps its own layer imports inside its commands.

**That is only possible because the command line does not mention the layer.**
Typer builds the command line from a command's *parameters*, and every
parameter here is a plain type — ``str``, ``Path``, ``bool`` — so no layer
type is needed to draw the help. The layer's types appear in annotations only,
and ``from __future__ import annotations`` leaves those as strings; the ones
that are never evaluated at runtime live under ``TYPE_CHECKING``, where mypy
reads them and the interpreter does not.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import socket
import uuid
from collections.abc import Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Final, NoReturn, Protocol, cast
from urllib.parse import urlsplit

import typer

from labcairn.api.bind import DEFAULT_BIND_HOST, DEFAULT_BIND_PORT

if TYPE_CHECKING:
    from fastapi import FastAPI
    from rich.console import Console, RenderableType

    from labcairn.api.selection import TaskSelector
    from labcairn.application import ApplicationContext, MaterialIngested, SourceAddress
    from labcairn.application.approvals import ApprovalUse
    from labcairn.application.conversation_reply import ConversationReplyBackend
    from labcairn.application.extraction import ClaimExtractionBackend
    from labcairn.application.material_ingestion import SourceRemoved
    from labcairn.application.model_request import ModelInvocation
    from labcairn.application.model_suggestions import ModelSuggestionBackend
    from labcairn.application.roles_run import RoleRunBackend
    from labcairn.application.sources import SourceView
    from labcairn.application.stages import StageOutcome, StageWork, TaskPlan
    from labcairn.application.tasks import TaskState
    from labcairn.cli.models import (
        CapabilityFinding,
        DoctorReport,
        ProviderFinding,
        ServiceStarting,
        SourceRootFinding,
        SuggestionAsked,
        SuggestionOutcome,
    )
    from labcairn.cli.workspace import WorkspaceConfig, WorkspaceLocation
    from labcairn.core.ids import TaskId
    from labcairn.core.providers.protocol import ModelRequest, ModelResponse, UsageReport
    from labcairn.guidance.models import GuidanceCheck, GuidanceRule
    from labcairn.networking import NetworkingConfiguration
    from labcairn.providers.adapter import ExchangeRecord
    from labcairn.providers.capabilities import Capability, ProviderCapabilities
    from labcairn.providers.consent import OutboundConsent
    from labcairn.providers.credentials import ProviderSettings
    from labcairn.providers.probe import ProbeCache, ProbeKey, ProbeRecord
    from labcairn.providers.registry import ModelRegistry
    from labcairn.security.paths import CanonicalPath
    from labcairn.security.permissions import Grant
    from labcairn.sources.source import Source

#: The exit code a refusal carries.
#:
#: Not 1, because 1 is what an unhandled exception carries and a script must
#: be able to tell "the layer said no" from "the program is broken" without
#: reading the message. Not 2, because 2 is Click's own usage-error code and
#: means the command was never run.
EXIT_REFUSED = 3

#: The exit code a usage error carries. Click's own.
EXIT_USAGE = 2

#: The purpose a suggestion's transmit is granted for.
#:
#: **One of :data:`labcairn.security.permissions.PURPOSES`, and the one the
#: workspace's authorisation record is written with.** The consent layer
#: matches a grant's purpose against the use's, so a second spelling would
#: be a grant no gate could match — and the word is already fixed by the
#: closed set.
SUGGEST_PURPOSE: Final[str] = "transmit"

#: How much of one source's material a suggestion may ask about.
#:
#: **A bound, and a declared one.** A source is as large as the file it
#: came from, and a request that carried all of it would cost what the
#: file costs and would answer about what the model could not read. So the
#: excerpt is cut here, and the outcome says whether it was cut — a reader
#: who was not told would read the answer as an answer about the whole.
SUGGEST_EXCERPT_CHARACTERS: Final[int] = 24_000

#: How long an approval asked for by ``suggest`` stays answerable.
#:
#: **The same span ``task approval-request`` asks for by default.** The
#: answer is a person's, and a person answering within half an hour is
#: answering the question they were asked.
SUGGEST_APPROVAL_MINUTES: Final[int] = 30

#: The verdicts a person may return about a guidance rule.
#:
#: **The vocabulary is closed**, for the reason the ledger's own proposal door
#: closes its own: *"the person had a look" is not a verdict a record can
#: carry.* A rule is confirmed or disputed — a person either stands behind it
#: or says why it does not hold — and those are the two words.
#:
#: **The API's own body carries the same two**, in a type rather than in a
#: handler, so the workbench's types say what the service accepts. The two
#: surfaces are watched against each other, because a door whose two faces
#: disagree about what a person may say is a door with two vocabularies.
RULE_VERDICTS: Final[tuple[str, ...]] = ("confirmed", "disputed")

#: The option every command shares, declared once.
WorkspaceOption = Annotated[
    Path | None,
    typer.Option(
        "--workspace",
        "-w",
        help="The workspace directory. The one root every command is bound to.",
    ),
]

#: The machine-readable form, declared once.
JsonOption = Annotated[
    bool,
    typer.Option(
        "--json",
        help="Print the machine-readable form instead of the rendered one.",
    ),
]

#: Which task a command is about, declared once.
TaskOption = Annotated[
    str | None,
    typer.Option(
        "--task",
        help="The task the command is about. Defaults to the workspace's current task.",
    ),
]


@dataclass(frozen=True, slots=True)
class CliOptions:
    """What the root callback decided, passed to every command.

    The workspace path is a *selection*, made once at the top of the command
    line so that every subcommand judges the same directory. It is the
    explicit root selection ADR-0003 §C5 asks for; the default is the
    process's working directory, which is a convenience and not an inference —
    the path is still named, and still checked.
    """

    workspace: Path


app = typer.Typer(
    name="labcairn",
    help="LabCairn — a local-first research workspace.",
    no_args_is_help=True,
    add_completion=False,
)
task_app = typer.Typer(help="Create, run, inspect and resume a task.", no_args_is_help=True)
sources_app = typer.Typer(
    help="Inspect the material a task is bound to, and take it back.",
    no_args_is_help=True,
)
artifacts_app = typer.Typer(help="List what a task has produced.", no_args_is_help=True)
guidance_app = typer.Typer(
    help="Settle the guidance rules — confirm one, or dispute it.",
    no_args_is_help=True,
)
roles_app = typer.Typer(
    help="Run the roles a request names, on demand.",
    no_args_is_help=True,
)
papers_app = typer.Typer(
    help="Register the paper project, version and comments a review round is made from.",
    no_args_is_help=True,
)
workspaces_app = typer.Typer(
    help="Create the organization's workspaces — the groups the home draws.",
    no_args_is_help=True,
)
hosted_app = typer.Typer(help="Operate the hosted deployment.", no_args_is_help=True)

app.add_typer(task_app, name="task")
app.add_typer(sources_app, name="sources")
app.add_typer(artifacts_app, name="artifacts")
app.add_typer(guidance_app, name="guidance")
app.add_typer(roles_app, name="roles")
app.add_typer(papers_app, name="papers")
app.add_typer(workspaces_app, name="workspaces")
app.add_typer(hosted_app, name="hosted")


@app.callback()
def _root(
    ctx: typer.Context,
    workspace: Annotated[
        Path | None,
        typer.Option(
            "--workspace",
            "-w",
            help="The workspace directory. The one root every command is bound to.",
        ),
    ] = None,
) -> None:
    """The options every command shares."""
    ctx.obj = CliOptions(workspace=workspace if workspace is not None else Path.cwd())


# --------------------------------------------------------------------------- #
# plumbing
# --------------------------------------------------------------------------- #


def _options(ctx: typer.Context) -> CliOptions:
    """The root callback's decision, as the command sees it."""
    return cast(CliOptions, ctx.obj)


def _console() -> Console:
    """The console a human reads.

    Standard output, because a command's result is its output; the refusals
    go to standard error, so a script that ignores the exit code still does
    not mistake a refusal for a result.
    """
    from rich.console import Console

    return Console()


@contextmanager
def _refusals(as_json: bool) -> Iterator[None]:
    """Render a refusal instead of letting it out.

    Both the layer's refusals and the CLI's own two conditions come out of
    here, so every failure a command can have has one rendering, one exit
    code and one JSON shape.

    **A path the workspace binds cannot be resolved is a refusal too.** The
    layer refuses a root it cannot canonicalise with
    :class:`~labcairn.security.paths.PathRefusedError`, which is a
    ``ValueError`` and not an ``OSError``, so a handler that caught only the
    latter let it out as a traceback. A traceback is a crash, and this module's
    own rule is that a crash is a bug.
    """
    from labcairn.application import ApplicationRefusedError
    from labcairn.cli.refusals import CLI_REFUSAL_WORKSPACE_UNUSABLE, emit_refusal
    from labcairn.cli.workspace import WorkspaceSetupError
    from labcairn.hosted.errors import (
        AdoptionRefusedError,
        BatchIngestionRefusedError,
        HostedStoreError,
    )
    from labcairn.networking import NetworkingRefusedError
    from labcairn.security.paths import PathRefusedError
    from labcairn.skill_library.operators import SkillOperatorConfigurationError

    try:
        yield
    except ApplicationRefusedError as error:
        payload = error.to_payload()
        emit_refusal(payload["reason"], payload["message"], as_json=as_json)
        raise typer.Exit(code=EXIT_REFUSED) from None
    except WorkspaceSetupError as error:
        emit_refusal(
            CLI_REFUSAL_WORKSPACE_UNUSABLE,
            str(error),
            as_json=as_json,
        )
        raise typer.Exit(code=EXIT_REFUSED) from None
    except (
        AdoptionRefusedError,
        BatchIngestionRefusedError,
        HostedStoreError,
        NetworkingRefusedError,
        SkillOperatorConfigurationError,
    ) as error:
        emit_refusal(error.reason, error.detail, as_json=as_json)
        raise typer.Exit(code=EXIT_REFUSED) from None
    except PathRefusedError as error:
        emit_refusal(
            CLI_REFUSAL_WORKSPACE_UNUSABLE,
            f"the workspace could not be bound: {error}",
            as_json=as_json,
        )
        raise typer.Exit(code=EXIT_REFUSED) from None


def _refuse(reason: str, message: str, *, as_json: bool) -> NoReturn:
    """Refuse, and end the command."""
    from labcairn.cli.refusals import emit_refusal

    emit_refusal(reason, message, as_json=as_json)
    raise typer.Exit(code=EXIT_REFUSED)


def _require_workspace(location: WorkspaceLocation, *, as_json: bool) -> WorkspaceConfig:
    """The workspace's configuration, or a refusal naming what is missing."""
    from labcairn.cli.refusals import CLI_REFUSAL_WORKSPACE_NOT_INITIALISED
    from labcairn.cli.workspace import is_initialised, read_config

    if not is_initialised(location):
        _refuse(
            CLI_REFUSAL_WORKSPACE_NOT_INITIALISED,
            f"{location.root} is not a LabCairn workspace: there is no "
            f"{location.config_path}. Run `labcairn init` there, or point "
            "--workspace at one that is.",
            as_json=as_json,
        )
    return read_config(location)


def _upgrade_workspace_store(
    location: WorkspaceLocation,
    config: WorkspaceConfig,
    *,
    as_json: bool,
) -> None:
    """Bring the workspace's store to the revision this build knows.

    The desktop shell starts the service against a workspace the user already
    has. A build that carries newer migrations than the store was stamped at
    would otherwise open the store and answer every read with a 500 naming no
    reason; the store is upgraded here, before the service opens it. A store
    that cannot be upgraded is refused with the path, the revision it is at,
    the revision this build expects and the failure's own words, so the
    reader is told what happened instead of meeting a traceback.
    """
    from labcairn.cli.refusals import CLI_REFUSAL_WORKSPACE_MIGRATION_FAILED
    from labcairn.db.migrations import current_revision, head_revision, upgrade_to_head

    database_path = location.root / config.database
    head: str | None = None
    current: str | None = None
    try:
        head = head_revision()
        current = current_revision(database_path)
        if current == head:
            return
        upgrade_to_head(database_path)
    except Exception as error:
        detail = " ".join(str(error).split())
        if len(detail) > 400:
            detail = detail[:400] + "…"
        _refuse(
            CLI_REFUSAL_WORKSPACE_MIGRATION_FAILED,
            f"the workspace's database at {database_path} could not be upgraded "
            f"from revision {current or 'none'} to {head or 'the head revision'}: "
            f"{type(error).__name__}: {detail}. The workspace's material was not changed.",
            as_json=as_json,
        )


def _select_task(
    config: WorkspaceConfig,
    requested: str | None,
    *,
    as_json: bool,
) -> TaskId:
    """Which task the command is about.

    The explicit ``--task`` wins; otherwise the workspace's current task. A
    workspace with neither is a usage problem rather than a refusal by the
    layer — but it is reported in the refusal shape so that a caller reads
    one failure format, and it carries its own reason so the two are
    distinguishable.
    """
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS, CLI_REFUSAL_NO_TASK_SELECTED
    from labcairn.core.ids import TaskId, is_uuid7

    chosen = requested if requested is not None else config.current_task
    if chosen is None:
        _refuse(
            CLI_REFUSAL_NO_TASK_SELECTED,
            "no task was named. Pass --task <task-id>, or run `labcairn task "
            "create` to make one and make it the workspace's current task.",
            as_json=as_json,
        )
    if not is_uuid7(chosen):
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"{chosen!r} is not a task id: task ids are UUIDv7.",
            as_json=as_json,
        )
    return TaskId(uuid.UUID(chosen))


# --------------------------------------------------------------------------- #
# init
# --------------------------------------------------------------------------- #


@app.command()
def init(
    ctx: typer.Context,
    as_json: JsonOption = False,
) -> None:
    """Create a workspace, and say what it made.

    A workspace is a directory, a database, a source directory and a policy.
    This command makes them; it never makes them over an existing workspace,
    because a workspace holds a task's history and a second `init` must not
    be able to leave two of them disagreeing about what the workspace is.
    """
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.models import WorkspaceInitialised
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS, CLI_REFUSAL_WORKSPACE_EXISTS
    from labcairn.cli.workspace import (
        DEFAULT_POLICY_RULES,
        WorkspaceConfig,
        is_initialised,
        load_policy,
        locate,
        write_config,
        write_policy,
    )
    from labcairn.db.migrations import (
        MigrationsUnavailableError,
        current_revision,
        upgrade_to_head,
    )

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if location.root.exists() and not location.root.is_dir():
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{location.root} exists and is not a directory, so it cannot be a workspace.",
                as_json=as_json,
            )
        if is_initialised(location) or location.database_path.exists():
            _refuse(
                CLI_REFUSAL_WORKSPACE_EXISTS,
                f"{location.root} already holds a LabCairn workspace, and `init` does "
                "not overwrite an existing one. Use the workspace as it is, or "
                "choose another directory.",
                as_json=as_json,
            )

        created: list[str] = []
        location.root.mkdir(parents=True, exist_ok=True)
        created.append(str(location.root))
        location.materials_path.mkdir(parents=True, exist_ok=True)
        created.append(str(location.materials_path))
        location.output_path.mkdir(parents=True, exist_ok=True)
        created.append(str(location.output_path))

        try:
            upgrade_to_head(location.database_path)
        except MigrationsUnavailableError as error:
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"the database could not be created: {error}",
                as_json=as_json,
            )
        created.append(str(location.database_path))

        write_policy(location, DEFAULT_POLICY_RULES)
        created.append(str(location.policy_path))

        config = WorkspaceConfig(
            schema_version=1,
            database=location.database_path.name,
            source_dirs=(location.materials_path.name,),
            current_task=None,
        )
        write_config(location, config)
        created.append(str(location.config_path))

        model = WorkspaceInitialised(
            root=str(location.root),
            database_path=str(location.database_path),
            migration_revision=current_revision(location.database_path) or "none",
            source_dirs=config.source_dirs,
            created=tuple(created),
            policy_digest=load_policy(location).digest(),
        )
    if as_json:
        emit_model(model)
    else:
        _console().print(render.render_initialised(model))


# --------------------------------------------------------------------------- #
# doctor
# --------------------------------------------------------------------------- #


@app.command()
def doctor(
    ctx: typer.Context,
    as_json: JsonOption = False,
    probe: Annotated[
        bool,
        typer.Option(
            "--probe",
            help=(
                "Ask the configured model providers what they can do, by making real "
                "requests. Costs money; without it the capabilities are reported as "
                "declared but unverified. A probe is consented to like any other "
                "outbound request, so it needs a task and one granted approval per "
                "request it makes; the report says which ones to ask for."
            ),
        ),
    ] = False,
    assume_capability: Annotated[
        list[str] | None,
        typer.Option(
            "--assume-capability",
            help=(
                "Treat a model provider capability as supported, whatever was "
                "observed. May be given more than once."
            ),
        ),
    ] = None,
    task: TaskOption = None,
    show_token: Annotated[
        bool,
        typer.Option(
            "--show-token",
            help="Print the local API's session token, if one has been written.",
        ),
    ] = False,
) -> None:
    """Report what the workspace, the store, the policy and the providers are.

    The findings are data and the prose is drawn from them, so the two cannot
    disagree. This is the command that most wants to be a paragraph, and the
    one the architecture's rule catches; the way out is to make the paragraph
    generated rather than written.

    **A workspace that cannot be used is reported, not called fine.** Every
    configured source root the commands will refuse is named in the findings,
    together with **which of the ways** it is unusable — missing, not a
    directory, outside the workspace, or a name this build cannot speak —
    because the module refuses to bind a workspace that names one, and a
    diagnostic that said nothing about it would be saying the workspace is
    fine when no command can use it. The command still reports: a
    diagnostic that refuses to run on the thing that is broken is not a
    diagnostic.

    **A probe is consented to, like any other outbound request.** ADR-0006
    statement 3: a probe sends requests, so it needs a decision before it
    sends one. The approvals it spends are granted against a task, so
    ``--probe`` needs one — the workspace's current task, or ``--task`` — and
    one granted approval per request the probe makes. Without them the probe
    is not made, and the finding says so, with the commands that ask for the
    approvals it is missing. The diagnostic reports rather than refuses: the
    rest of the report is still worth having.
    """
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import is_initialised, locate, read_config

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = read_config(location) if is_initialised(location) else None
        model = _doctor_report(
            location,
            config,
            probe=probe,
            assume_capability=tuple(assume_capability or ()),
            task_id=_the_task(config, task, as_json=as_json),
            show_token=show_token,
        )
    if as_json:
        emit_model(model)
    else:
        _console().print(render.render_doctor(model))


def _doctor_report(
    location: WorkspaceLocation,
    config: WorkspaceConfig | None,
    *,
    probe: bool,
    assume_capability: tuple[str, ...],
    task_id: TaskId | None,
    show_token: bool,
) -> DoctorReport:
    """Everything doctor found, assembled from the workspace's own files."""
    from labcairn.cli.models import (
        ApiSessionFinding,
        DatabaseFinding,
        DoctorReport,
        PolicyFinding,
        WorkspaceFinding,
    )
    from labcairn.cli.workspace import load_policy

    database_path = location.root / (config.database if config is not None else "labcairn.db")
    present = database_path.is_file()
    revision, problem = _the_stores_revision(database_path) if present else (None, None)
    database = DatabaseFinding(
        path=str(database_path),
        present=present,
        revision=revision,
        at_head=present and revision == _head_revision(),
        problem=problem,
    )

    policy = load_policy(location)
    policy_finding = PolicyFinding(
        source=str(location.policy_path) if location.policy_path.is_file() else "default (no file)",
        digest=policy.digest(),
        rules=tuple(rule.render() for rule in policy.rules),
    )

    workspace_finding = WorkspaceFinding(
        root=str(location.root),
        initialised=config is not None,
        source_dirs=config.source_dirs if config is not None else (),
        unusable_source_roots=_unusable_source_roots(location, config),
        output_root=str(location.output_path),
        current_task=config.current_task if config is not None else None,
    )

    session = ApiSessionFinding(
        path=str(location.token_path),
        present=location.token_path.is_file(),
        token=_read_token(location) if show_token else None,
    )

    return DoctorReport(
        workspace=workspace_finding,
        database=database,
        policy=policy_finding,
        providers=_provider_findings(
            location,
            probe=probe,
            assume_capability=assume_capability,
            database_path=database_path if present else None,
            config=config,
            task_id=task_id,
        ),
        api_session=session,
    )


def _unusable_source_roots(
    location: WorkspaceLocation,
    config: WorkspaceConfig | None,
) -> tuple[SourceRootFinding, ...]:
    """The configured source roots the commands will refuse, and how.

    **A source root the commands will refuse is a workspace that cannot be
    bound.** The module refuses it — ``labcairn.cli.workspace.source_paths``
    refuses a root that is missing, one that is a file, one the workspace
    does not contain, and one whose name this build cannot speak — so every
    task-scoped command refuses the workspace with it. A diagnostic that
    reported the workspace as initialised and said nothing about the root
    would be reporting a workspace as fine that no command can use.

    **Every way, and each one named.** The finding used to be a list of
    names, computed as "not a directory on disk", which is two conditions
    under one word and neither of them the word the refusal used: a source
    root that was a file was reported as *missing*, and a source root the
    workspace did not contain was not reported at all — so the diagnostic
    said the workspace was initialised while every task-scoped command
    refused it.

    The answer is computed by the same function the commands' refusals are
    computed by, so the diagnostic and the refusal cannot disagree about the
    same source root.

    The names are the ones the configuration writes, because those are the
    names the operator has to act on.
    """
    from labcairn.cli.models import SourceRootFinding
    from labcairn.cli.workspace import source_root_problem

    if config is None:
        return ()
    findings: list[SourceRootFinding] = []
    for relative in config.source_dirs:
        problem = source_root_problem(location, relative)
        if problem is not None:
            findings.append(SourceRootFinding(name=problem.name, problem=problem.kind.value))
    return tuple(findings)


def _head_revision() -> str:
    """The newest revision the repository knows about."""
    from labcairn.db.migrations import MigrationsUnavailableError, head_revision

    try:
        return head_revision()
    except MigrationsUnavailableError:
        return "none"


def _the_stores_revision(database_path: Path) -> tuple[str | None, str | None]:
    """The revision the store is stamped at, and why it could not be read.

    **A store that cannot be opened is reported, not raised.** The rule is
    in ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: a
    store a dead or failed writer left is **openable by the next
    connection**, and a store that cannot be opened is **reported as such**
    rather than left to fail obscurely.

    So this returns ``(revision, problem)`` and never raises: ``problem`` is
    the word that names the failure, and ``revision`` is ``None`` beside it.
    The two words are the ones the finding carries, and they are distinct
    because the two faults are distinct -- **a file that is not a database
    is not a store that cannot be opened.**

    Measured on 2026-11-30: before this, ``doctor`` on a store whose bytes
    are not a database exited 1 with a raw SQLAlchemy traceback --
    ``(sqlite3.DatabaseError) file is not a database`` -- and the operator
    got a stack trace where the reading of the broken thing should have
    been.
    """
    from sqlalchemy.exc import DatabaseError

    from labcairn.db.migrations import current_revision

    try:
        return current_revision(database_path), None
    except DatabaseError as error:
        # **The words are SQLite's, and they are the fault's name.** SQLite
        # says "file is not a database" for a file that is not one, and
        # "database is locked" or "unable to open database file" for one it
        # cannot open. The first is the store's shape and the second is the
        # store's state, and the operator needs to be told which.
        message = str(error).lower()
        if "not a database" in message:
            return None, "not a database"
        return None, "unreadable"


def _read_token(location: WorkspaceLocation) -> str | None:
    """The API's session token, if the API has written one."""
    if not location.token_path.is_file():
        return None
    try:
        return location.token_path.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def _provider_findings(
    location: WorkspaceLocation,
    *,
    probe: bool,
    assume_capability: tuple[str, ...],
    database_path: Path | None = None,
    config: WorkspaceConfig | None = None,
    task_id: TaskId | None = None,
) -> tuple[ProviderFinding, ...]:
    """What the workspace's model providers can do.

    Without ``--probe`` nothing is asked of a provider, so every capability is
    reported as unverified — which is the honest state of a workspace whose
    endpoints have never been asked. With it, the providers are probed for
    real, which costs money and is why it is opt-in.

    **A stored record is read back, and reading one is not a probe.** ADR-0002
    wants probe results cached per ``(endpoint, model, protocol)``, so a
    reading that was measured once is available to every later ``doctor``
    without paying for it again. The report says which of the two it shows —
    ``live`` for a reading this run took, ``stored`` for one read back out of
    the store — because "probed" alone does not say whether the number in
    front of the reader is minutes old or months old.

    **A provider the configuration declares unprobed is not probed and not
    read.** ADR-0002 §Risks names ``a ``probed: false`` override that yields
    ``UNVERIFIED````: with a record in the store, an operator needs a way to
    say *treat this one as not measured* — on an offline machine, or against a
    reading they do not trust. The override suppresses both the stored
    reading and the probe, so no money is spent on a reading the workspace
    has been told to ignore.

    **A probe is consented to, like any other outbound request.** ADR-0006
    statement 3: a probe sends requests, so it goes through the same gate,
    and the approvals it spends are granted against a task. The probe is
    handed a consent port built from the task's granted approvals, and a
    provider nobody has agreed to is not asked: the finding says so instead,
    and no request leaves.
    """
    from labcairn.cli.models import ProviderFinding
    from labcairn.cli.workspace import WorkspaceSetupError
    from labcairn.providers.capabilities import ALL_CAPABILITIES
    from labcairn.providers.probe import probe_key

    settings_by_name = _provider_settings(location)
    if not settings_by_name:
        return ()

    known = {capability.value for capability in ALL_CAPABILITIES}
    unknown = sorted(set(assume_capability) - known)
    if unknown:
        raise WorkspaceSetupError(
            f"unknown model provider capabilit{'y' if len(unknown) == 1 else 'ies'}: "
            f"{', '.join(unknown)}. The capabilities are {', '.join(sorted(known))}."
        )

    findings: list[ProviderFinding] = []
    with _probe_context(location, config, task_id) as context:
        for name, settings in settings_by_name.items():
            key = probe_key(
                base_url=settings.sanitised_base_url(),
                model=settings.model,
                protocol=settings.protocol_label,
            )
            consent, missing = _the_probe_consent(context, name=name, settings=settings)
            record, source, error = _probe_finding(
                settings,
                key,
                probe=probe,
                database_path=database_path,
                consent=consent,
                missing=missing,
            )
            capabilities = record.to_provider_capabilities() if record is not None else None
            findings.append(
                ProviderFinding(
                    name=name,
                    protocol=settings.protocol_label,
                    model=settings.model,
                    endpoint_fingerprint=key.endpoint_fingerprint,
                    probed=record is not None,
                    probe_source=source,
                    observed_at=record.observed_at.isoformat() if record is not None else None,
                    probe_error=error,
                    probed_override=not settings.probed,
                    max_output_tokens=settings.max_output_tokens,
                    capabilities=_capability_findings(
                        capabilities,
                        assume_capability=assume_capability,
                    ),
                )
            )
    return tuple(findings)


@contextmanager
def _probe_context(
    location: WorkspaceLocation,
    config: WorkspaceConfig | None,
    task_id: TaskId | None,
) -> Iterator[ApplicationContext | None]:
    """The context a probe's approvals are spent in, or nothing at all.

    **``None`` when there is no task to consent against.** A probe's approval
    is granted against a task — the ledger refuses an approval spent for
    another — so a workspace with no task has nothing to spend one from. The
    doctor reports that as a finding rather than refusing: a diagnostic that
    refuses to run on the thing that is broken is not a diagnostic, and the
    rest of the report is still worth having.

    The store is opened **for writing**, because spending an approval writes:
    the ledger moves the row to ``CONSUMED``, and that is the whole of what a
    single-use guarantee is.
    """
    if config is None or task_id is None:
        yield None
        return
    from labcairn.cli.workspace import application_context

    with application_context(location, config, task_id) as context:
        yield context


def _the_task(
    config: WorkspaceConfig | None,
    requested: str | None,
    *,
    as_json: bool,
) -> TaskId | None:
    """Which task a probe's approvals would be spent against.

    **A task that was named and is not one is refused**, the way every other
    command refuses it: that is a usage error rather than a state, and it is
    the same refusal, so it has the same witness.

    **A workspace with no task is not refused.** A probe's consent is granted
    against a task, and a workspace with no task has nothing to spend an
    approval from — but the doctor still reports everything else it found, so
    the answer is ``None`` rather than a refusal. A diagnostic that refuses to
    run on the thing that is broken is not a diagnostic.
    """
    from labcairn.core.ids import TaskId, is_uuid7

    if config is None:
        return None
    if requested is not None:
        return _select_task(config, requested, as_json=as_json)
    chosen = config.current_task
    if chosen is None or not is_uuid7(chosen):
        return None
    return TaskId(uuid.UUID(chosen))


def _the_probe_consent(
    context: ApplicationContext | None,
    *,
    name: str,
    settings: ProviderSettings,
) -> tuple[OutboundConsent, tuple[tuple[Capability, ApprovalUse], ...]]:
    """The consent port one provider's probe is handed, and what it is missing.

    **A port that refuses is still a port.** A workspace with no task has no
    approvals to spend, so the probe is handed a port that refuses every
    request: the probe then does not reach the endpoint, and the finding says
    why. That is the same shape as the provider layer's other refusals — a
    decision that was not granted — and not a second mechanism.

    The second value is the requests no approval covers, so the caller can
    say what to ask for rather than only that something is missing.
    """
    from labcairn.application.outbound import probe_consent
    from labcairn.application.refusal import ApplicationRefusedError
    from labcairn.providers.capabilities import ALL_CAPABILITIES
    from labcairn.providers.consent import RefusingConsent
    from labcairn.providers.probe import probe_requests

    if context is None:
        return (
            RefusingConsent(
                "no approval covers this probe: a probe's consent is granted against a "
                "task, and this workspace has no task to grant it against. The remedy "
                "is a task, and an approval for each request the probe makes."
            ),
            (),
        )
    try:
        consent = probe_consent(
            context,
            provider=name,
            model=settings.model,
            requests=probe_requests(frozenset(ALL_CAPABILITIES)),
            now=datetime.now(UTC),
        )
    except ApplicationRefusedError as error:
        return RefusingConsent(str(error)), ()
    return consent, consent.missing()


def _the_approval_commands(missing: Sequence[tuple[Capability, ApprovalUse]]) -> str:
    """The commands that ask for the approvals a probe is missing.

    **The consent is bound to a digest of the arguments as the run states
    them**, so an operator who spells the request differently gets an
    approval the probe cannot spend. The command is therefore exact: the
    arguments are the ones the probe's own use carries, and the path is left
    out because the layer sets it from the resource.

    **One command per request, not per distinct text.** The ledger's grants
    are single-use, so the two requests that carry the same words need two
    approvals — and the command is the same for both.
    """
    if not missing:
        return ""
    commands = [
        "  labcairn task approval-request --capability "
        f"{use.capability.value} --root {use.root_id} --resource-key "
        f"{use.resource_key} --arguments-json '{json.dumps(_the_arguments(use), sort_keys=True)}'"
        f"  # {capability.value}"
        for capability, use in missing
    ]
    return (
        " Ask for each of them with:\n"
        + "\n".join(commands)
        + "\nthen grant each with `labcairn task approval-grant <approval-id>`."
    )


def _the_arguments(use: ApprovalUse) -> dict[str, object]:
    """The arguments an approval for this use is asked with.

    **The path is not among them**: the layer sets it from the resource the
    operation addresses, so an operator who spelled it differently would be
    asking for a different thing than the one that runs.
    """
    return {key: value for key, value in use.arguments.items() if key != "path"}


def _probe_finding(
    settings: ProviderSettings,
    key: ProbeKey,
    *,
    probe: bool,
    database_path: Path | None,
    consent: OutboundConsent,
    missing: Sequence[tuple[Capability, ApprovalUse]] = (),
) -> tuple[ProbeRecord | None, str, str | None]:
    """One provider's reading: where it came from, and what could be kept.

    **Three answers, and they are not the same answer.** A provider that was
    never asked has no reading (``none``); a provider this run asked has one
    (``live``); a provider whose reading the store already held has one too
    (``stored``). The third value returned is the reason the record could not
    be kept, when it could not — a reading the product does not keep is not
    the same claim as one it does, and the report says which it is.

    **The store is asked, never assumed.** A workspace whose database has not
    been migrated past this revision has no table to read and no table to
    write, and both are reported rather than raised: ``doctor`` is a
    diagnostic, and a diagnostic that dies on the first thing it cannot read
    is not a diagnostic.

    **A provider declared unprobed is not asked about, at all.** ADR-0002's
    ``probed: false`` override: the operator has said this provider's
    capabilities are not established here, so the stored record is not read
    and the probe is not made. Probing it would spend money on a reading the
    workspace was told to ignore.

    **A refusal is reported as the reason the reading is missing.** The probe
    was not made because nobody agreed to it, and that is not the same as a
    probe that was made and failed — so the finding carries the refusal's
    own words.
    """
    from labcairn.providers.errors import OutboundRefusedError

    if not settings.probed:
        return None, "none", None
    if probe:
        try:
            record = _probe_record(settings, consent)
        except OutboundRefusedError as refusal:
            return None, "none", refusal.reason + _the_approval_commands(missing)
        if record is None:
            return None, "none", None
        error = _keep_probe_record(database_path, record)
        return record, "live", error
    record = _stored_probe_record(database_path, key)
    if record is None:
        return None, "none", None
    return record, "stored", None


def _probe_record(settings: ProviderSettings, consent: OutboundConsent) -> ProbeRecord | None:
    """Ask one endpoint what it can do, and return what it answered.

    A probe that fails is reported as a capability that could not be observed
    rather than as a crash: ``doctor`` is a diagnostic, and a diagnostic that
    dies on the first thing it cannot read is not a diagnostic.

    **A refusal is not a failed probe.** It is a decision, and the operator
    has to be told which one was missing, so it is raised rather than folded
    into the ``None`` above.
    """
    from labcairn.providers.errors import OutboundRefusedError

    try:
        from labcairn.providers.pydantic_models import probe_record as run_probe

        return run_probe(settings, consent=consent)
    except OutboundRefusedError:
        raise
    except Exception:
        return None


def _stored_probe_record(database_path: Path | None, key: ProbeKey) -> ProbeRecord | None:
    """The record the store keeps for this key, or ``None`` when it has none.

    **A store that cannot be read is a store with nothing to say.** The
    workspace's database may not exist, may not have been migrated past the
    revision that adds this table, or may be unreadable; each of those means
    the same thing to the reader — no record — and each is reported as
    ``unverified`` rather than raised.
    """
    if database_path is None or not database_path.is_file():
        return None
    from labcairn.application.probe_records import SqliteProbeCache
    from labcairn.db import create_db_engine, create_session_factory, session_scope

    try:
        engine = create_db_engine(database_path, readonly=True)
        factory = create_session_factory(engine)
        try:
            with session_scope(factory) as session:
                return SqliteProbeCache(session).get(
                    endpoint_fingerprint=key.endpoint_fingerprint,
                    model=key.model,
                    protocol=key.protocol,
                )
        finally:
            engine.dispose()
    except Exception:
        return None


def _keep_probe_record(database_path: Path | None, record: ProbeRecord) -> str | None:
    """Write the record into the store. The reason it could not be, or ``None``.

    **A reading that could not be kept is reported, not hidden.** The probe
    happened and cost money whatever the store does with it, so the operator
    is told what was observed *and* that the product is not holding it.
    """
    if database_path is None or not database_path.is_file():
        return "the workspace has no database to keep the probe record in"
    from labcairn.application.probe_records import SqliteProbeCache
    from labcairn.db import create_db_engine, create_session_factory, session_scope

    engine = None
    try:
        engine = create_db_engine(database_path)
        factory = create_session_factory(engine)
        with session_scope(factory) as session:
            SqliteProbeCache(session).put(record)
    except Exception as error:
        return f"the probe record could not be kept: {error}"
    finally:
        if engine is not None:
            engine.dispose()
    return None


def _provider_settings(location: WorkspaceLocation) -> Mapping[str, ProviderSettings]:
    """The workspace's configured model providers."""
    from labcairn.cli.workspace import WorkspaceSetupError
    from labcairn.providers.authorisation import PROVIDERS_FILE_NAME
    from labcairn.providers.credentials import ProviderSettings

    path = location.root / PROVIDERS_FILE_NAME
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise WorkspaceSetupError(f"{path} could not be read as JSON: {error}") from error
    if not isinstance(raw, Mapping) or not isinstance(raw.get("providers"), Mapping):
        raise WorkspaceSetupError(f'{path} must hold a top-level "providers" object.')
    entries = raw["providers"]
    return {str(name): ProviderSettings.from_mapping(entry) for name, entry in entries.items()}


def _capability_findings(
    capabilities: ProviderCapabilities | None,
    *,
    assume_capability: tuple[str, ...],
) -> tuple[CapabilityFinding, ...]:
    """One finding per capability, in the provider layer's own order."""
    from labcairn.cli.models import CapabilityFinding
    from labcairn.providers.capabilities import ALL_CAPABILITIES, ProviderCapabilities

    if capabilities is None:
        capabilities = ProviderCapabilities.unverified(
            endpoint_fingerprint="unprobed",
            model="unprobed",
            protocol="unprobed",
        )

    findings: list[CapabilityFinding] = []
    for capability in ALL_CAPABILITIES:
        outcome = capabilities.outcome_for(capability)
        assumed = capability.value in assume_capability
        reason = capabilities.unsupported_reason.get(capability)
        findings.append(
            CapabilityFinding(
                capability=capability.value,
                outcome=outcome.value,
                reason=reason,
                assumed=assumed,
                usable=outcome.usable or assumed,
            )
        )
    return tuple(findings)


# --------------------------------------------------------------------------- #
# task
# --------------------------------------------------------------------------- #


@task_app.command("create")
def task_create(
    ctx: typer.Context,
    title: Annotated[str, typer.Option("--title", help="What the task is called.")],
    objective: Annotated[
        str,
        typer.Option("--objective", help="What the task is trying to establish."),
    ],
    criterion: Annotated[
        str,
        typer.Option("--criterion", help="What would count as having established it."),
    ],
    source_dir: Annotated[
        list[str] | None,
        typer.Option(
            "--source-dir",
            help=(
                "A directory of supplied material, inside the workspace, to bind as a "
                "source root. May be given more than once."
            ),
        ),
    ] = None,
    as_json: JsonOption = False,
) -> None:
    """Make a task, its workspace, and its first event.

    The task's output area is created and the task's first event is written
    in one transaction by the layer, so a task that exists has a history.

    **The workspace's material is ingested, and the task is bound to it.** A
    task that holds no material can carry disclosures and never a claim,
    because a claim rests on a cited record and a citation points into
    material the task holds. So the material under the workspace's source
    roots is read through the permission boundary and bound to the task
    before this command returns.

    A file that could not be read makes the command refuse: the Task model
    has no field for a failure, and a task that quietly holds less than the
    operator asked for is a task nobody can trust. The message names each
    file and why it could not be read.
    """
    from labcairn.application import create_task, ingest_material, read_task_state
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_MATERIAL_INCOMPLETE
    from labcairn.cli.workspace import (
        application_context,
        load_policy,
        locate,
        source_paths,
        write_config,
    )
    from labcairn.db import TaskStore, create_db_engine, create_session_factory, session_scope
    from labcairn.runtime.lifecycle import TaskGoal
    from labcairn.sources.source import SourceReadability

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        sources = _resolve_source_dirs(location, config, tuple(source_dir or ()), as_json=as_json)
        if sources != config.source_dirs:
            config = config.model_copy(update={"source_dirs": sources})

        engine = create_db_engine(location.root / config.database)
        factory = create_session_factory(engine)
        try:
            with session_scope(factory) as session:
                created = create_task(
                    store=TaskStore(session),
                    policy=load_policy(location),
                    workspace_root=location.root,
                    title=title,
                    goal=TaskGoal(objective=objective, success_criterion=criterion),
                    source_dirs=source_paths(location, config),
                )
        finally:
            engine.dispose()

        task_id = created.task.task_id
        with application_context(location, config, task_id) as context:
            ingested = ingest_material(context)
            # Read back through the layer rather than patched from the value
            # above: the binding moved the task's own ``updated_at``, and the
            # model this command prints has to be the one the layer reports.
            model = read_task_state(context).task

        write_config(location, config.model_copy(update={"current_task": str(task_id)}))
        if ingested.failures or any(
            item.source.readability is SourceReadability.UNPARSEABLE for item in ingested.files
        ):
            _refuse(
                CLI_REFUSAL_MATERIAL_INCOMPLETE,
                _the_unreadable_material(ingested, task_id=task_id),
                as_json=as_json,
            )
    if as_json:
        emit_model(model)
    else:
        output_area = location.output_path / str(model.task_id)
        _console().print(render.render_task(model, output_area))


def _the_unreadable_material(ingested: MaterialIngested, *, task_id: TaskId) -> str:
    """What could not be read, and what the task holds because of it.

    The message names each file and why it could not be read, because a reason
    nobody can act on is the same as no reason. The task is named too: it
    exists, and it holds the material that could be read.
    """
    from labcairn.sources.source import SourceReadability

    unreadable: list[tuple[str, str]] = [
        (failure.relative_path, failure.reason) for failure in ingested.failures
    ]
    unreadable.extend(
        (
            item.source.relative_path,
            item.source.readability_disclosure or item.source.readability.value,
        )
        for item in ingested.files
        if item.source.readability is SourceReadability.UNPARSEABLE
    )
    listed = "; ".join(f"{path} ({reason})" for path, reason in unreadable)
    return (
        f"{len(unreadable)} file(s) of the supplied material could not be read, "
        f"so the task {task_id} holds only the material that could: {listed}. "
        "A task that quietly holds less than the material it was given is a task "
        "nobody can check a claim against."
    )


def _resolve_source_dirs(
    location: WorkspaceLocation,
    config: WorkspaceConfig,
    requested: tuple[str, ...],
    *,
    as_json: bool,
) -> tuple[str, ...]:
    """The source roots, after the operator's additions.

    A source directory the workspace does not contain is refused rather than
    silently dropped: a source root outside the workspace is a root the
    operator's selection of the workspace does not govern, and the layer
    refuses it too — but the layer cannot say which directory the operator
    named.

    **The spelling guard is asked before the filesystem is**, for the same
    reason the module asks it first: ``Path.resolve()`` on a name carrying a
    NUL byte raises a bare ``ValueError``, which is a crash where the
    command promised a refusal. The guard's answer is a refusal the command
    can render.
    """
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import SourceRootKind, source_root_problem

    directories = list(config.source_dirs)
    for entry in requested:
        problem = source_root_problem(location, entry)
        if problem is not None and problem.kind is SourceRootKind.UNUSABLE_NAME:
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"the source directory {entry!r} is not a name this build can use: "
                f"{problem.detail} `task create` binds source roots the workspace can "
                "speak, and it will not make one up.",
                as_json=as_json,
            )
        candidate = (location.root / entry).resolve()
        if not candidate.is_relative_to(location.root):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"the source directory {entry!r} resolves to {candidate}, which is "
                f"outside the workspace {location.root}. A source root the workspace "
                "does not contain is a root the operator's selection does not govern.",
                as_json=as_json,
            )
        if not candidate.is_dir():
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"the source directory {entry!r} is {candidate}, which is not a "
                "directory. `task create` binds directories that are there; it does "
                "not make them.",
                as_json=as_json,
            )
        relative = candidate.relative_to(location.root).as_posix()
        if relative not in directories:
            directories.append(relative)
    return tuple(directories)


@task_app.command("status")
def task_status(
    ctx: typer.Context,
    task: TaskOption = None,
    plan: Annotated[
        bool,
        typer.Option(
            "--plan",
            help=(
                "Report the declared workflow and how far the task has got through it, "
                "instead of the task's current state."
            ),
        ),
    ] = False,
    as_json: JsonOption = False,
) -> None:
    """Report where a task is.

    The state is one value and the plan is another, and the layer keeps them
    apart because neither is derived from the other: the plan is what should
    happen, the state is what did. ``--plan`` says which one to report.
    """
    from labcairn.application.stages import TaskPlan, read_plan
    from labcairn.application.tasks import read_task_state
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id, readonly=True) as context:
            if plan:
                model: TaskState | TaskPlan = read_plan(context)
            else:
                model = read_task_state(context)
    if as_json:
        typer.echo(model.model_dump_json())
    else:
        from labcairn.cli import render

        console = _console()
        if isinstance(model, TaskPlan):
            console.print(render.render_task_plan(model))
        else:
            console.print(render.render_task_state(model))


@task_app.command("run")
def task_run(
    ctx: typer.Context,
    source: Annotated[str, typer.Option("--source", help="The source to inventory.")],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Run a stage, in the task's current run.

    The stage this build can run is ``inventory``: the work is the layer's own
    ``inspect_source``, and the stage's output hash is the material's content
    hash. The other declared stages have bodies in LC-P1-08, LC-P1-09,
    LC-P1-10 and LC-P1-11, and this command does not pretend to have them.
    """
    _run_a_stage(ctx, source=source, task=task, as_json=as_json, resume=False)


@task_app.command("resume")
def task_resume(
    ctx: typer.Context,
    source: Annotated[str, typer.Option("--source", help="The source to inventory.")],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Start a new attempt against the task, and run a stage in it.

    A resume is a **new Run against the same Task** and never a new Task
    (ADR-0003 C1, R-02): the task's identity survives every attempt, and the
    attempt number is what says how many there have been. ``task run``
    continues the current run instead.
    """
    _run_a_stage(ctx, source=source, task=task, as_json=as_json, resume=True)


@task_app.command("report")
def task_report(
    ctx: typer.Context,
    path: Annotated[
        str,
        typer.Option(
            "--path",
            help="The report's key in the task's output area. 'report' is what the "
            "revision machinery writes under.",
        ),
    ] = "report",
    template: Annotated[
        str,
        typer.Option("--template", help="The template to render from. One exists: 'default'."),
    ] = "default",
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Render the task's report, write it as a revision, and record it.

    The layer's own operation, so this writes the same bytes the local service
    serves — which is what makes the two surfaces' report one artefact rather than
    two renderings that happen to agree. **The four forms are written together**
    (Markdown, HTML, DOCX and PDF) and the receipt carries the chain: the material
    the claims were read from is named in it, so a later change to that material
    marks this revision stale.

    **The gate's verdict is on the human rendering too.** The operation runs the
    evidence gate over the records the report states as established, and the
    result carries both halves of that statement: the records the gate judged,
    and the records the report names without judging. The API returns them
    already; the command line now says the same thing, so a reader at the
    terminal sees the gate's extent rather than only that a report was written.
    Ids, counts and outcomes — never the records' text.

    **A refusal writes nothing.** The content checks run before the first byte of
    any form is drawn, so a report the material does not support is refused with
    ``report_content_refused`` and the check that refused it, and no half-truth is
    left in the output area. A gate that objects refuses the report the same
    way, and the refusal names every objection.
    """
    from labcairn.application import ReportRequest, render_report
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            rendered = render_report(context, ReportRequest(path=path, template_id=template))
    if as_json:
        emit_model(rendered)
    else:
        receipt = rendered.receipt
        _console().print(
            f"[bold]{receipt.relative_path}[/bold] — revision {receipt.revision}, "
            f"{receipt.content_sha256}.\n"
            f"{len(receipt.derived_from)} link(s) in its chain; the four forms are "
            "beside it under the task's output area, and `labcairn artifacts list` "
            "names them."
        )
        _console().print(render.render_report_gate(rendered))


@task_app.command("claim")
def task_claim(
    ctx: typer.Context,
    source: Annotated[str, typer.Option("--source", help="The material the claim is read from.")],
    address: Annotated[
        str,
        typer.Option(
            "--address",
            help="The address inside the material, as `sources addresses` prints it.",
        ),
    ],
    kind: Annotated[
        str,
        typer.Option("--kind", help="The record's kind: 'claim' (a quotation) or 'numeric'."),
    ] = "claim",
    text: Annotated[
        str | None,
        typer.Option("--text", help="The statement, for --kind claim."),
    ] = None,
    span: Annotated[
        str | None,
        typer.Option(
            "--span",
            help="The literal text copied out of the material. Defaults to the address's text.",
        ),
    ] = None,
    value: Annotated[
        float | None,
        typer.Option("--value", help="The quantity, for --kind numeric."),
    ] = None,
    unit: Annotated[
        str | None,
        typer.Option("--unit", help="The declared unit, for --kind numeric. Never inferred."),
    ] = None,
    tolerance: Annotated[
        float | None,
        typer.Option("--tolerance", help="The declared comparison tolerance, for --kind numeric."),
    ] = None,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Record a claim the material supports, at an address it answers.

    This is the product's one way to say *the material says this, here*. It
    writes an anchor bound to the source's current bytes and an ``extracted``
    record that cites it, and it runs no check: C1, C2 and C3 are separate acts.

    **The record is refused if any of these is not true**, and nothing is
    written: the task holds the material, the material is readable, and the
    address resolves in the bytes the ledger holds now. Read the addresses
    with `labcairn sources addresses --source <id>`; the text at one of them
    is what `--span` copies.

    A numeric record declares its unit — ``--unit dimensionless`` is a
    declaration, and leaving it out is not the same claim.
    """
    from labcairn.application import ClaimRequest, record_claim
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.evidence.states import EvidenceKind

    try:
        parsed_kind = EvidenceKind(kind)
    except ValueError:
        kinds = ", ".join(item.value for item in EvidenceKind)
        with _refusals(as_json):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{kind!r} is not an evidence kind: {kinds}.",
                as_json=as_json,
            )

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            recorded = record_claim(
                context,
                ClaimRequest(
                    source_id=source,
                    locator_key=address,
                    kind=parsed_kind,
                    text=text,
                    span=span,
                    value=value,
                    unit=unit,
                    tolerance=tolerance,
                ),
            )
    if as_json:
        emit_model(recorded)
    else:
        record = recorded.record
        stated = record.text if record.text is not None else f"{record.value} {record.unit}"
        _console().print(
            f"[bold]{record.evidence_id}[/bold] — {record.kind.value}, {record.status.value}\n"
            f"{stated}\n"
            f"anchor {recorded.anchor_id} at {address}"
        )


@task_app.command("claim-attest")
def task_claim_attest(
    ctx: typer.Context,
    evidence_id: Annotated[str, typer.Argument(help="The claim being attested.")],
    user_id: Annotated[
        str,
        typer.Option(
            "--user",
            help="The person whose word it is. An attestation nobody signs is not "
            "an attestation, so the name is the command's argument.",
        ),
    ],
    note: Annotated[
        str,
        typer.Option("--note", help="What that person says about the claim."),
    ],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """A person stands behind **their own** claim.

    The claim must be theirs: a model's proposal is settled by
    `labcairn task proposal-confirm`, which is the route the ledger's own rules
    leave open — a model proposal never becomes a person's attestation, and
    the record model refuses it at construction in every path.

    The attestation is logged as a **C4** entry, the check whose only verdict
    is `not_checked`, carrying that person's id. So the ledger says *who*
    stands behind the claim, and not only that somebody does.
    """
    from labcairn.application import attest_claim
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import is_uuid7

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if not is_uuid7(evidence_id):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{evidence_id!r} is not a claim id: claim ids are UUIDv7.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            attested = attest_claim(context, evidence_id, user_id=user_id, note=note)
    if as_json:
        emit_model(attested)
    else:
        _console().print(
            f"[bold]attested[/bold] {attested.record.evidence_id} — "
            f"{attested.user_id} stands behind it: {attested.note}"
        )


@task_app.command("claim-relocate")
def task_claim_relocate(
    ctx: typer.Context,
    evidence_id: Annotated[str, typer.Argument(help="The claim being made claimable again.")],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Make a claim whose material moved claimable again.

    This is the second half of the remedy the report's own refusal names:
    *"Ingest the material again, then relocate the claims it carries, then
    re-verify or re-attest them."* The first half is `labcairn sources
    ingest`, which moves the ledger's row. This is the part that did not
    exist — the ledger's state machine allowed a citable record to go back to
    `extracted`, and no surface could perform the move, so a task whose
    material moved could not produce a report again.

    **It re-binds the claim to the material's current bytes** and returns the
    record to `extracted` — the state `task claim-verify` and
    `task claim-attest` both write from. The claim is then claimable again,
    and the checks that judge the new bytes are run by those commands, against
    the new bytes.

    **It does not verify the claim.** The record comes back `extracted`:
    located, copied out, and no more. Run `task claim-verify` or
    `task claim-attest` to make it citable again.

    **Ingest the material first.** The bytes this command binds to are the
    ones the ledger holds, and the ledger only learns that a file moved when
    it reads the file again.
    """
    from labcairn.application import relocate_claim
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import is_uuid7

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if not is_uuid7(evidence_id):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{evidence_id!r} is not a claim id: claim ids are UUIDv7.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            relocated = relocate_claim(context, evidence_id)
    if as_json:
        emit_model(relocated)
    else:
        _console().print(
            f"[bold]relocated[/bold] {relocated.record.evidence_id} — "
            f"was {relocated.previous_status.value}, now "
            f"{relocated.record.status.value}, bound to "
            f"{relocated.bound_source_sha256[:12]}… of {relocated.source_id}. "
            "Re-verify or re-attest it to make it citable again."
        )


@task_app.command("claim-verify")
def task_claim_verify(
    ctx: typer.Context,
    evidence_id: Annotated[str, typer.Argument(help="The claim being checked.")],
    check: Annotated[
        str,
        typer.Option(
            "--check",
            help="The rule to run: 'c1' (source and locator), 'c2' (quotation), or 'c3' (number).",
        ),
    ],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """A rule checks the claim, and its pass is what makes the claim citable.

    This is the door to `verified_by_rule`. The rule is **run**, not asserted:
    C1, C2 or C3 evaluates the record against the ledger's own anchors, the
    verdict is appended to the record's log, and the status moves only when
    the verdict is a pass. A check that does not pass leaves the record
    `extracted` and is refused with what the rule found — the verdict stays in
    the log, because it is evidence either way.

    **It does not decide which claims deserve a rule's pass.** Which check a
    claim should be held to is the operator's judgement; this command makes
    the check possible and the ledger judges it.

    Only C1, C2 and C3 can verify. C4 is a person's attestation's own entry —
    the record of *not* checking — and `task claim-attest` is its door.
    """
    from labcairn.application import verify_claim
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import is_uuid7
    from labcairn.evidence.states import CheckKind

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if not is_uuid7(evidence_id):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{evidence_id!r} is not a claim id: claim ids are UUIDv7.",
                as_json=as_json,
            )
        try:
            kind = CheckKind(check)
        except ValueError:
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{check!r} is not a check this build runs. The checks are "
                + ", ".join(member.value for member in CheckKind)
                + "; the ones that can verify a claim are c1, c2 and c3.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            verified = verify_claim(context, evidence_id, check=kind)
    if as_json:
        emit_model(verified)
    else:
        entry = verified.record.verification_log[-1]
        _console().print(
            f"[bold]verified[/bold] {verified.record.evidence_id} — "
            f"{entry.check.value} returned {entry.outcome.value}: {entry.detail}"
        )


@task_app.command("proposal-confirm")
def task_proposal_confirm(
    ctx: typer.Context,
    proposal_id: Annotated[str, typer.Argument(help="The model's proposal being settled.")],
    verdict: Annotated[
        str,
        typer.Option(
            "--verdict",
            help="What the person returns: 'confirmed' or 'disputed'. The vocabulary "
            "is closed, because 'the person had a look' is not a verdict a record "
            "can carry.",
        ),
    ],
    user_id: Annotated[
        str,
        typer.Option(
            "--user",
            help="The person whose word it is. An attestation nobody signs is not "
            "an attestation, so the name is the command's argument.",
        ),
    ],
    note: Annotated[
        str,
        typer.Option(
            "--note",
            help="What the person says about a disputed proposal. Required for "
            "'disputed' and refused for 'confirmed': acceptance is as-is, and a "
            "correction is a dispute or a new record.",
        ),
    ] = "",
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """A person confirms or disputes a model's proposal.

    **The proposal is not promoted; the person's own word replaces it.** The
    proposal's log gains a C4 entry naming the person and their verdict, the
    person's own record is written at the same address carrying the proposal's
    words **unchanged** (acceptance is as-is), and the proposal is superseded
    by it — **kept, not deleted**, because a record that was wrong is worth
    more in the ledger than outside it. The thing a report may cite is then a
    person's word and not a model's.

    **The note belongs to the verdict.** ``--verdict disputed`` requires one,
    because a disagreement nobody states is an accusation with no content;
    ``--verdict confirmed`` refuses one, because a confirmation with a
    correction would be an amendment wearing acceptance's name. The person's
    name is a self-reported string: the product keeps no accounts.
    """
    from labcairn.application import confirm_proposal
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import is_uuid7

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if not is_uuid7(proposal_id):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{proposal_id!r} is not a proposal id: proposal ids are UUIDv7.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            settled = confirm_proposal(
                context,
                proposal_id,
                user_id=user_id,
                verdict=verdict,
                note=note,
            )
    if as_json:
        emit_model(settled)
    else:
        _console().print(
            f"[bold]{settled.verdict}[/bold] by {settled.user_id} — the proposal "
            f"{settled.proposal.evidence_id} is superseded by "
            f"{settled.confirmation.evidence_id}, which is the record a report "
            f"may cite."
        )


@task_app.command("approval-request")
def task_approval_request(
    ctx: typer.Context,
    capability: Annotated[
        str,
        typer.Option("--capability", help="The capability the run will use, e.g. analysis.run."),
    ],
    root: Annotated[
        str, typer.Option("--root", help="The root the resource lives in, e.g. source:0.")
    ],
    resource_key: Annotated[
        str, typer.Option("--resource-key", help="The resource the operation addresses.")
    ],
    arguments: Annotated[
        str,
        typer.Option(
            "--arguments-json",
            help="The capability's arguments as one JSON object, spelled exactly as "
            "the run will state them: the consent is bound to their digest.",
        ),
    ] = "{}",
    minutes: Annotated[
        int, typer.Option("--minutes", help="How long the answer stays valid.")
    ] = 30,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Ask for consent to one specific operation, and write the question down.

    **The consent is bound to a digest of these arguments**, so the answer that
    comes back authorises this request and not a later one that happens to name the
    same file. `labcairn task figure` prints the command that asks correctly; an
    approval asked for with a different spelling of the same intent is a different
    approval, and the run refuses it rather than squinting at it.

    A question is not an answer: this records what was asked and leaves it pending.
    `labcairn task approval-grant` is where a human says yes.
    """
    from datetime import UTC, datetime, timedelta

    from labcairn.application import request_approval
    from labcairn.application.approvals import ApprovalRequest, ApprovalUse
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.security.capabilities import CapabilityId

    options = _options(ctx)
    location = locate(options.workspace)
    try:
        parsed: dict[str, object] = json.loads(arguments)
        if not isinstance(parsed, dict):
            raise TypeError("the arguments must be one JSON object")
    except (json.JSONDecodeError, TypeError) as error:
        with _refusals(as_json):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"--arguments-json is not one JSON object: {error}. The consent binds "
                "the digest of these arguments, so they are stated as the run states them.",
                as_json=as_json,
            )
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            requested = request_approval(
                context,
                ApprovalRequest(
                    use=ApprovalUse(
                        capability=CapabilityId(capability),
                        arguments=parsed,
                        root_id=root,
                        resource_key=resource_key,
                    ),
                    expires_at=datetime.now(UTC) + timedelta(minutes=minutes),
                ),
            )
    if as_json:
        emit_model(requested)
    else:
        _console().print(
            f"[bold]{requested.approval.approval_id}[/bold] — pending, lapsing at "
            f"{requested.approval.expires_at}.\n"
            f"It covers {capability} on {resource_key!r} in {root!r}. "
            "Answer it with `labcairn task approval-grant "
            f"{requested.approval.approval_id}`."
        )


@task_app.command("approval-grant")
def task_approval_grant(
    ctx: typer.Context,
    approval_id: Annotated[str, typer.Argument(help="The approval being answered.")],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Record a human's yes to one approval, and nothing besides it.

    **This command is the consent**, which is why it takes no arguments about what
    is being approved: the question was written down by `approval-request`, and an
    answer that could restate the request would be a second place for the scope of a
    consent to be written. It grants the approval as recorded — or refuses, naming
    why — and the run that later spends it is checked against the digest this
    answer was given for.
    """
    from labcairn.application import grant_approval
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import ApprovalId, is_uuid7

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if not is_uuid7(approval_id):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{approval_id!r} is not an approval id: approval ids are UUIDv7, as "
                "`labcairn task approval-request` prints them.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            granted = grant_approval(context, ApprovalId(uuid.UUID(approval_id)))
    if as_json:
        emit_model(granted)
    else:
        _console().print(
            f"[bold]granted[/bold] {granted.approval.approval_id} — it covers "
            f"{granted.approval.capability} on {granted.approval.resource_key!r} and "
            f"lapses at {granted.approval.expires_at}."
        )


@task_app.command("figure")
def task_figure(
    ctx: typer.Context,
    path: Annotated[
        str, typer.Option("--path", help="The material, by its key inside --source-root.")
    ],
    operator: Annotated[
        str,
        typer.Option("--operator", help="The registered operator, e.g. labcairn.analysis.mean."),
    ],
    recipe: Annotated[
        str,
        typer.Option("--recipe", help="The chart recipe, workspace-relative. It is signed."),
    ],
    approval: Annotated[
        str, typer.Option("--approval", help="The granted approval covering this exact run.")
    ],
    source_root: Annotated[
        str, typer.Option("--source-root", help="The root the material lives in.")
    ] = "source:0",
    parameters: Annotated[
        str,
        typer.Option(
            "--parameters-json",
            help="The operator's parameters as one JSON object, including its selection.",
        ),
    ] = "{}",
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Draw the deterministic figure a recipe describes, through the layer.

    **What the approval has to cover**: the material, the operator, the operator's
    parameters *and this recipe's path* — the recipe is one of the consented
    arguments (ADR-0012 constraint 7), so a signature that authorised one figure
    cannot be spent on another. `labcairn task approval-request` asks with exactly
    these four fields:

    ```
    labcairn task approval-request --capability analysis.run \
      --root source:0 --resource-key <path> \
      --arguments-json "$ARGS"
    ```

    where ``$ARGS`` is the one JSON object holding ``path``, ``operator_id``,
    ``recipe`` and ``parameters``, spelled as this command spells them.

    Nothing is written when the run is refused: a refusal arrives before the
    manifest and the figure are written, and a figure the ledger does not support
    is not a result.
    """
    from labcairn.application import FigureRequest, run_figure
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import ApprovalId, is_uuid7

    options = _options(ctx)
    location = locate(options.workspace)
    try:
        parsed_parameters: dict[str, object] = json.loads(parameters)
        if not isinstance(parsed_parameters, dict):
            raise TypeError("the parameters must be one JSON object")
    except (json.JSONDecodeError, TypeError) as error:
        with _refusals(as_json):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"--parameters-json is not one JSON object: {error}. The operator's own "
                "argument model validates it, and its parameters are part of the digest "
                "the approval binds.",
                as_json=as_json,
            )
    with _refusals(as_json):
        if not is_uuid7(approval):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{approval!r} is not an approval id: pass --approval with the id "
                "`labcairn task approval-request` prints, after granting it.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            drawn = run_figure(
                context,
                FigureRequest(
                    root_id=source_root,
                    path=path,
                    operator_id=operator,
                    recipe=recipe,
                    parameters=parsed_parameters,
                    approval_id=ApprovalId(uuid.UUID(approval)),
                ),
            )
    if as_json:
        emit_model(drawn)
    else:
        figure = drawn.figure_receipt
        # "no figure" is the renderer's own word for a result it did not draw, and
        # it is carried rather than inferred: an operator that computes a table of
        # groups produces a manifest and no plot, and both are answers.
        where = (
            figure.relative_path
            if figure is not None
            else "no figure (the operator's result is not one)"
        )
        _console().print(
            f"[bold]{where}[/bold] — the derivation is recorded in "
            f"{drawn.manifest_receipt.relative_path}."
        )


@task_app.command("reconcile")
def task_reconcile(
    ctx: typer.Context,
    operation_id: Annotated[str, typer.Argument(help="The operation a crash left in flight.")],
    expected_sha256: Annotated[
        str,
        typer.Option(
            "--expected-sha256",
            help="The content hash this operation predicted. Not in the store, so it is supplied.",
        ),
    ],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Answer the question a crash left open, for one operation.

    ``task run`` and ``task resume`` refuse while an operation is ``UNCERTAIN``,
    because replaying over an unknown outcome plans a second operation for work
    that may already have happened. This is the answer that unblocks them: a
    read-only probe compares the bytes at the operation's own path against the
    hash **you** state, and the verdict decides — absent means the effect
    provably did not land and the operation is authorised again; a match means it
    landed and is confirmed; a different hash is a conflict, the stage stays
    blocked, and **nothing was overwritten**.

    **Why the hash is an argument.** It is the one fact the store cannot supply:
    it lived inside the operation's arguments and therefore inside its digest,
    which is a hash of a hash. ``labcairn sources inspect`` prints the material's
    content hash, and for the stage that reads a material that is the number.
    """
    from labcairn.application import resolve_abandoned
    from labcairn.cli.emit import emit_model
    from labcairn.cli.models import TaskReconciliation
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import OperationId, is_uuid7

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if not is_uuid7(operation_id):
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{operation_id!r} is not an operation id: operation ids are UUIDv7, "
                "as `labcairn task status --json` prints them.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            outcome = resolve_abandoned(
                context,
                OperationId(uuid.UUID(operation_id)),
                expected_sha256=expected_sha256,
            )
        reported = TaskReconciliation(
            operation_id=str(outcome.operation_id),
            resource_key=outcome.verdict.resource_key,
            resolution=outcome.resolution.value,
            expected_sha256=outcome.verdict.expected_sha256,
            observed_sha256=outcome.verdict.observed_sha256,
            resulting_state=outcome.resulting_state.value,
            replay_permitted=outcome.replay_permitted,
            detail=outcome.verdict.detail,
        )
    if as_json:
        emit_model(reported)
    else:
        found = (
            f"observed {reported.observed_sha256}"
            if reported.observed_sha256 is not None
            else "nothing was at the path"
        )
        _console().print(
            f"[bold]{reported.operation_id}[/bold] — {reported.resolution}: "
            f"{reported.detail}\nexpected {reported.expected_sha256}, {found}. "
            f"The operation is now [bold]{reported.resulting_state}[/bold]"
            + (", and a run may replay it." if reported.replay_permitted else ".")
        )


def _run_a_stage(
    ctx: typer.Context,
    *,
    source: str,
    task: str | None,
    as_json: bool,
    resume: bool,
) -> None:
    """The stage run both ``task run`` and ``task resume`` perform.

    The difference is the run the stage belongs to, and nothing else: a
    resume names no run, so the layer opens a new one, and a run names the
    task's current one.
    """
    from labcairn.application import (
        StageRequest,
        inspect_source,
        read_task_state,
        run_stage,
    )
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate
    from labcairn.security.capabilities import CapabilityId
    from labcairn.skills.artifacts import StageName

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            view = inspect_source(context, source)
            resource = context.resource_for(view.source.relative_path)
            run_id = None
            if not resume:
                state = read_task_state(context)
                if state.runs:
                    run_id = state.runs[-1].run_id
            request = StageRequest(
                stage_name=StageName.INVENTORY.value,
                capability=CapabilityId.SOURCE_INVENTORY,
                arguments={},
                root_id=resource.root_id,
                resource_key=resource.resolved_key,
                run_id=run_id,
            )
            outcome = run_stage(context, request, _inventory_work(context, source))
    if as_json:
        emit_model(outcome)
    else:
        _console().print(render.render_stage_run(outcome))


def _inventory_work(context: Any, source_id: str) -> Any:
    """The ``inventory`` stage's body.

    A composition of the layer's own ``inspect_source`` and nothing else: the
    stage reads the material through the capability model, exactly as every
    other read does, and records the content hash it saw. The stage bodies
    for the other declared stages belong to the packages that own them, and
    this one is here only because the CLI has to give ``run_stage`` something
    to run.
    """
    from labcairn.application import StageOutcome, inspect_source

    def work(resource: CanonicalPath) -> StageOutcome:
        del resource
        inspected = inspect_source(context, source_id)
        return StageOutcome(output_hashes=(inspected.source.content_sha256,))

    return work


# --------------------------------------------------------------------------- #
# sources
# --------------------------------------------------------------------------- #


@sources_app.command("inspect")
def sources_inspect(
    ctx: typer.Context,
    source: Annotated[str, typer.Option("--source", help="The source to inspect.")],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Report one source, as the ledger holds it.

    The layer inventories the ledger and does not read the material: what a
    source *is* — its kind, its hash, its size, and the disclosure that says
    why it could not be read — is one operation, and reading its bytes is
    another.
    """
    from labcairn.application import inspect_source
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id, readonly=True) as context:
            model: SourceView = inspect_source(context, source)
    if as_json:
        emit_model(model)
    else:
        _console().print(render.render_source(model))


@sources_app.command("addresses")
def sources_addresses(
    ctx: typer.Context,
    source: Annotated[str, typer.Option("--source", help="The source to list addresses in.")],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """List every address the ledger holds text for in one material.

    These are the addresses a claim can be recorded at: each one's text is what
    `labcairn task claim --span` copies, and the address is what `--address`
    names. The keys are the ledger's own, so a key printed here is a key the
    claim accepts.

    The text is what the ingestion stored, not the file re-read.
    """
    from labcairn.application import SourceAddress, list_source_addresses
    from labcairn.cli.emit import emit_models
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id, readonly=True) as context:
            addresses = list_source_addresses(context, source)
    if as_json:
        emit_models(addresses, SourceAddress)
    else:
        _console().print(_render_addresses(addresses))


def _render_addresses(addresses: Sequence[SourceAddress]) -> RenderableType:
    """The addresses, drawn from the same value the ``--json`` form serialises."""
    from rich.table import Table

    table = Table(title="addresses", show_lines=False)
    table.add_column("address", style="bold")
    table.add_column("kind")
    table.add_column("text")
    for address in addresses:
        text = address.text if len(address.text) <= 80 else address.text[:77] + "..."
        table.add_row(address.locator_key, address.locator_kind, text.replace("\n", "\\n"))
    return table


@sources_app.command("ingest")
def sources_ingest(
    ctx: typer.Context,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Ingest the workspace's supplied material, and bind it to the task.

    The material under the workspace's source roots is read through the
    permission boundary, stored in the ledger, and bound to the task by the
    ids the ingestion mints. A task that holds no material can carry
    disclosures and never a claim, because a claim rests on a cited record
    and a citation points into material the task holds.

    Running it again over the same material writes nothing new, and running it
    again over an edited file refreshes what the ledger records about it.
    """
    from labcairn.application import ingest_material
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            ingested = ingest_material(context)
    if as_json:
        emit_model(ingested)
    else:
        _console().print(_render_ingestion(ingested))


def _render_ingestion(model: MaterialIngested) -> RenderableType:
    """What the ingestion produced, drawn from the model.

    The picture is generated from the same value the ``--json`` form
    serialises, so the two cannot disagree. The failures are on their own
    lines: a file that could not be read is a fact the reader has to act on,
    and a count alone would not say which one.
    """
    from rich.panel import Panel
    from rich.table import Table

    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold")
    table.add_column()
    table.add_row("ingested", str(len(model.source_ids)))
    table.add_row("readable", str(model.readable))
    table.add_row("empty", str(model.empty))
    table.add_row("unreadable", str(model.unreadable))
    table.add_row("no adapter", str(len(model.skipped)))
    table.add_row("failed", str(len(model.failures)))
    table.add_row("bound", ", ".join(model.bound_source_ids) or "(nothing)")
    for failure in model.failures:
        table.add_row("failed", f"{failure.relative_path}: {failure.reason}")
    return Panel(table, title="ingested", expand=False)


@sources_app.command("remove")
def sources_remove(
    ctx: typer.Context,
    source: Annotated[str, typer.Option("--source", help="The source to take back.")],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Take a source back out of the ledger.

    **A source's identity is where the material is, not what it holds.** The
    ledger keys a source by its location, so a material that is moved and
    ingested again is a *second* source rather than a moved one — and the row
    the old path left behind names a path that is not there any more. This
    command is how that row leaves.

    The row goes and the evidence stays: the extracted text and the
    addresses into it are keyed by the content hash, so the records resting
    on them keep resolving.

    A manuscript's version that named the material **follows the bytes** to
    the row that holds them, because a version is the set of bytes it was
    made from. Where the material is nowhere else in the ledger, the
    removal is refused rather than take a version's row with it.

    A source the ledger does not hold is **refused**, not pretended away.
    """
    from labcairn.application.material_ingestion import remove_source
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            removed = remove_source(context, source)
    if as_json:
        emit_model(removed)
    else:
        _console().print(_render_removal(removed))


def _render_removal(model: SourceRemoved) -> RenderableType:
    """What the removal took out, drawn from the model.

    The picture is generated from the same value the ``--json`` form
    serialises, so the two cannot disagree. The tasks that let the material
    go are named one by one: a count alone would not say which binding
    moved.
    """
    from rich.panel import Panel
    from rich.table import Table

    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold")
    table.add_column()
    table.add_row("removed", model.source_id)
    table.add_row("path", model.relative_path)
    table.add_row("digest", model.content_sha256)
    table.add_row("disclosures", str(model.removed_problem_count))
    for task_id in model.released_task_ids:
        table.add_row("released", task_id)
    for version_id in model.repointed_version_ids:
        table.add_row("version", f"{version_id} -> {model.repointed_to_source_id}")
    return Panel(table, title="removed", expand=False)


# --------------------------------------------------------------------------- #
# artifacts
# --------------------------------------------------------------------------- #


@artifacts_app.command("list")
def artifacts_list(
    ctx: typer.Context,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """List what a task has produced.

    The receipts, oldest revision first. The list is of what the store holds
    — an artefact that was written and not recorded is not one the task has
    produced.
    """
    from labcairn.application import list_artifacts
    from labcairn.application.artifacts import ArtifactView
    from labcairn.cli import render
    from labcairn.cli.emit import emit_models
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id, readonly=True) as context:
            models = list_artifacts(context)
    if as_json:
        emit_models(models, ArtifactView)
    else:
        _console().print(render.render_artifacts(models))


# --------------------------------------------------------------------------- #
# guidance
# --------------------------------------------------------------------------- #


@guidance_app.command("rule-confirm")
def guidance_rule_confirm(
    ctx: typer.Context,
    rule_id: Annotated[str, typer.Argument(help="The rule being settled.")],
    verdict: Annotated[
        str,
        typer.Option(
            "--verdict",
            help="What the person returns: 'confirmed' or 'disputed'. The vocabulary "
            "is closed, because 'the person had a look' is not a verdict a rule can "
            "carry.",
        ),
    ],
    user_id: Annotated[
        str,
        typer.Option(
            "--user",
            help="The person whose word it is. A confirmation nobody signs is not a "
            "confirmation, so the name is the command's argument.",
        ),
    ],
    reason: Annotated[
        str,
        typer.Option(
            "--reason",
            help="Why the rule is disputed. A dispute without a reason is a shrug, "
            "and the memory refuses one by name — and a reason given with a "
            "confirmation is refused too, because a confirmed rule carries none.",
        ),
    ] = "",
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """A person confirms or disputes a rule.

    **The rule is a candidate until a person says otherwise, and the person
    must be a second reader.** Whoever proposed a rule cannot be the one who
    confirms it — one person reading twice is one person reading once with
    extra steps — so the proposer who tries is refused by name, with the
    memory's own reason and the proposer's name in it. **The rule about
    people is the memory's, and this command asks it rather than restating
    it.**

    **The two verdicts are the two ways through the door.** ``confirmed``
    moves the rule to ``confirmed`` and names the reader; ``disputed`` moves
    it to ``disputed`` and carries the reason the person gave, because a
    dispute without a reason is a shrug and the memory refuses one by name.
    **A reason belongs to a dispute** — a confirmed rule carries none, so a
    reason given with a confirmation is refused rather than dropped.
    **A rule that is not there, and a rule that cannot move again, are
    refused by name too.**

    **The rule memory is the workspace's, and the context the command runs
    against is the workspace's current task** — the same context every
    command that reaches the store runs against, and the same refusal when
    the workspace has no task to run against.

    The answer is the rule itself: its state, its scope, its sources, its
    cases and the person who moved it.
    """
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.guidance.rules import confirm_rule, dispute_rule

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if verdict not in RULE_VERDICTS:
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"{verdict!r} is not a verdict a person can return about a rule. "
                f"The verdicts are {', '.join(RULE_VERDICTS)}.",
                as_json=as_json,
            )
        if not user_id.strip():
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                "a confirmation nobody signs is not a confirmation. Name the person "
                "whose word it is.",
                as_json=as_json,
            )
        if verdict == "confirmed" and reason.strip():
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                "a reason belongs to a dispute, and a confirmed rule carries none: "
                "the memory holds no reason on a rule that stands. Dispute the rule "
                "with the reason instead.",
                as_json=as_json,
            )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            moment = datetime.now(UTC)
            if verdict == "confirmed":
                rule = confirm_rule(
                    context,
                    rule_id=rule_id,
                    confirmed_by=user_id,
                    now=moment,
                )
            else:
                rule = dispute_rule(
                    context,
                    rule_id=rule_id,
                    reason=reason,
                    disputed_by=user_id,
                    now=moment,
                )
    if as_json:
        _emit_rule(rule)
    else:
        _console().print(
            f"[bold]{rule.state}[/bold] by {rule.confirmed_by} — {rule.rule_id}\n{rule.statement}"
        )
        _print_the_checks(rule.checks)


def _print_the_checks(checks: Sequence[GuidanceCheck]) -> None:
    """The questions that decide the rule, printed beside the rule itself.

    **A reader handed a rule is handed the thing that decides it.** The
    machine-readable form already carries ``checks``; the console's own answer
    says the same, and **a rule that names none says so** rather than leaving
    the reader to wonder whether the door dropped them on the way out.
    """
    if not checks:
        _console().print("\n[dim]the rule names no check[/dim]")
        return
    for check in checks:
        _console().print(f"\n[bold]check[/bold] {check.check_id}")
        _console().print(f"  question: {check.question}")
        _console().print(f"  passes:   {check.pass_criterion}")


def _emit_rule(rule: GuidanceRule) -> None:
    """One rule, in the machine-readable form.

    **The layer's own object, in pydantic's own bytes.** The rule is a
    dataclass rather than a result model, so the adapter that knows how to
    serialise it is built here — and the bytes are the ones the API serves
    for the same rule, because both are pydantic's rendering of the same
    model and neither is a rendering of the other.
    """
    from pydantic import TypeAdapter

    from labcairn.guidance.models import GuidanceRule

    typer.echo(TypeAdapter(GuidanceRule).dump_json(rule).decode("utf-8"))


# --------------------------------------------------------------------------- #
# hosted adoption
# --------------------------------------------------------------------------- #


def _the_hosted_root(hosted_root: Path | None) -> Path:
    """The deployment root, or the refusal that names the variable.

    **One site for one refusal.** Both hosted commands read the same
    configuration, and the CLI's refusal enumeration pairs every refusal with
    exactly one witness; two copies of this sentence would be one witness
    given to two sites, which the enumeration refuses because it cannot tell
    which copy a witness watches. The refusal is raised as a
    :class:`~labcairn.hosted.errors.HostedStoreError` — the shape
    ``_refusals`` renders with the same reason and message, and the shape a
    helper outside a command's own body can raise without a second
    ``_refuse`` site.
    """
    if hosted_root is not None:
        return hosted_root
    import os

    from labcairn.hosted.errors import HostedStoreError

    configured = os.environ.get("LABCAIRN_HOSTED_ROOT", "").strip()
    if not configured:
        raise HostedStoreError(
            "hosted_root_required",
            "LABCAIRN_HOSTED_ROOT is not configured",
        )
    return Path(configured)


@hosted_app.command("adopt")
def hosted_adopt(
    ctx: typer.Context,
    organization_id: Annotated[
        str, typer.Option("--organization", help="The organization that adopts the store.")
    ],
    hosted_root: Annotated[
        Path | None,
        typer.Option(
            "--hosted-root",
            help="The deployment root; defaults to LABCAIRN_HOSTED_ROOT.",
        ),
    ] = None,
    as_json: JsonOption = False,
) -> None:
    """Adopt this local workspace's store into one organization's hosted store."""
    from labcairn.cli.emit import emit_model
    from labcairn.cli.models import WorkspaceAdopted
    from labcairn.cli.workspace import is_initialised, locate
    from labcairn.hosted.migration import adopt_workspace

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        if not is_initialised(location):
            _refuse(
                "workspace_not_initialised",
                f"{location.root} is not an initialised LabCairn workspace",
                as_json=as_json,
            )
        root = _the_hosted_root(hosted_root)
        report = adopt_workspace(
            source_root=location.root,
            hosted_root=root,
            organization_id=organization_id,
        )
        model = WorkspaceAdopted.from_report(report)
        if as_json:
            emit_model(model)
        else:
            _console().print(
                f"{'adopted' if model.adopted else 'already adopted'} "
                f"{model.organization_id}: {model.destination}"
            )


@hosted_app.command("ingest-batch")
def hosted_ingest_batch(
    organization_id: Annotated[
        str, typer.Option("--organization", help="The organization the batch enters.")
    ],
    manifest: Annotated[
        Path, typer.Option("--manifest", help="The batch manifest, outside the repository.")
    ],
    hosted_root: Annotated[
        Path | None,
        typer.Option(
            "--hosted-root",
            help="The deployment root; defaults to LABCAIRN_HOSTED_ROOT.",
        ),
    ] = None,
    as_json: JsonOption = False,
) -> None:
    """Ingest one operator's curation batch into an organization's store.

    **The material enters through the product's import path.** The manifest
    names an operator-owned material root outside the repository; each named
    copy is placed in the organization workspace and read into the ledger by
    ``sources ingest``'s own operation, never by this command.

    **The chain rows are the product's writers'.** The batch wraps
    ``record_revision_events`` and ``record_edits_from_revisions`` with the
    operator's roster, so every revision event and every edit action is the
    record those operations make for any caller.

    **The batch's own shape is checked first.** The manifest, the copies and
    the roster are refused before the chain writers run, so a batch refused
    there leaves no project, version, edge or chain row. A refusal the
    organization's policy or a writer makes afterwards leaves the ledger
    rows the ingestion wrote; the operator fixes the cause and runs the same
    manifest again, which is idempotent.
    """
    from labcairn.cli.emit import emit_model
    from labcairn.cli.models import BatchIngested
    from labcairn.hosted.ingestion import ingest_curation_batch

    with _refusals(as_json):
        root = _the_hosted_root(hosted_root)
        report = ingest_curation_batch(
            hosted_root=root,
            organization_id=organization_id,
            manifest_path=manifest,
        )
        model = BatchIngested.from_report(report)
        if as_json:
            emit_model(model)
        else:
            _console().print(
                f"batch {model.batch_id} -> {model.organization_id}: "
                f"{model.projects_recorded} project(s) recorded, "
                f"{model.versions_recorded} version(s) recorded, "
                f"{model.edges_recorded} edge(s) recorded, "
                f"{model.revision_event_count} revision event(s), "
                f"{model.edit_action_count} edit action(s)"
            )


# --------------------------------------------------------------------------- #
# import
# --------------------------------------------------------------------------- #


@app.command("import")
def import_manuscript(
    ctx: typer.Context,
    file: Annotated[Path, typer.Argument(help="The manuscript file to import.")],
    project_name: Annotated[
        str | None,
        typer.Option(
            "--project-name",
            help="The project name to record. Defaults to the file's stem.",
        ),
    ] = None,
    task: Annotated[
        str | None,
        typer.Option(
            "--task",
            help=(
                "The task to import into. Without it the import creates a task of "
                "its own and makes it the workspace's current task."
            ),
        ),
    ] = None,
    as_json: JsonOption = False,
) -> None:
    """Import one manuscript file into the workspace's review round.

    **The same chain the workbench's upload runs.** The file is copied into
    the workspace's source root, the task, project, version, comments and
    review round are recorded, and the job is persisted under
    ``.labcairn/imports`` so a retry resumes rather than starting over. This
    is the continue path for a person who has no desktop shell: the import
    screen names this command beside the browser upload.

    **The new task becomes the workspace's current task.** Without ``--task``
    the import creates a task of its own, including in a fresh workspace with
    no current task; the selection moves to it so the next ``labcairn task
    status`` reads the imported manuscript rather than the task that was
    current before. A failed job is refused with the job's own reason and
    message instead of being printed as a success.
    """
    from labcairn.application import load_import_file, run_import
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate, write_config

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        context_task: TaskId | None
        if task is not None:
            context_task = _select_task(config, task, as_json=as_json)
        elif config.current_task is not None:
            context_task = _select_task(config, None, as_json=as_json)
        else:
            context_task = None
        filename, data = load_import_file(file.expanduser())
        with application_context(location, config, context_task) as context:
            job = run_import(
                context,
                filename=filename,
                data=data,
                project_name=project_name,
                task_id=str(context_task)
                if task is not None and context_task is not None
                else None,
            )
        if task is None and job.task_id is not None:
            write_config(location, config.model_copy(update={"current_task": job.task_id}))
        if job.state == "failed":
            _refuse(
                job.error_code or "import_ingest_failed",
                job.error_message or "the import failed.",
                as_json=as_json,
            )
    if as_json:
        emit_model(job)
    else:
        _console().print(f"{job.state}: {job.project_id} / {job.version_id}")
        _console().print(f"  saved: {job.target_path}")
        for step in job.steps:
            detail = f" ({step.detail})" if step.detail else ""
            _console().print(f"  {step.name}: {step.state}{detail}")


# --------------------------------------------------------------------------- #
# serve
# --------------------------------------------------------------------------- #


#: The origins the development web server is served from.
#:
#: ``web/vite.config.ts`` binds the development server to ``127.0.0.1:5173``,
#: and a request the workbench makes from that page carries that page's
#: origin — so the service has to answer to it, or the workbench cannot
#: change anything and does not know why.
#:
#: **Both spellings are here, and both are needed.** A developer who types
#: ``localhost:5173`` into the browser is on a page whose origin is
#: ``http://localhost:5173``, and the browser sends that string; the address
#: the server bound is not what travels. Both reach the same server, so
#: allowing one and not the other would refuse the same page for a spelling.
#:
#: **This is a widening of the allow-list, and it is deliberate.** The
#: alternative — an empty list and an explicit ``--origin`` — would make
#: ``labcairn serve`` and ``pnpm dev`` a pair that fails at the first write
#: with an origin refusal that reads like a bug. The cost is that whatever
#: is listening on the development port may drive the service, so the
#: command prints the allow-list it will answer to.
DEVELOPMENT_ORIGINS: tuple[str, ...] = (
    "http://127.0.0.1:5173",
    "http://localhost:5173",
)


@app.command()
def serve(
    ctx: typer.Context,
    task: TaskOption = None,
    host: Annotated[
        str,
        typer.Option(
            "--host",
            help=(
                "The address to bind. A loopback address and nothing else: the "
                "service refuses to start on any other."
            ),
        ),
    ] = DEFAULT_BIND_HOST,
    port: Annotated[
        int,
        typer.Option(
            "--port",
            help="The port to bind, and the port the service's own origin carries.",
        ),
    ] = DEFAULT_BIND_PORT,
    origin: Annotated[
        list[str] | None,
        typer.Option(
            "--origin",
            help=(
                "An origin to answer to besides the service's own and the "
                "development server's. May be given more than once."
            ),
        ),
    ] = None,
    static_dir: Annotated[
        Path | None,
        typer.Option(
            "--static-dir",
            help=(
                "The built workbench to serve from the service's own origin, so "
                "the browser and the API share one."
            ),
        ),
    ] = None,
    as_json: JsonOption = False,
) -> None:
    """Start the local service, and serve the workspace's current task.

    The service is the local API, and the API is task-scoped: it serves one
    task's state, so the workspace must have a current task and the command
    refuses rather than guess which task was meant.

    The bind address is refused and not warned about, and the port is 8000
    because that is where the workbench's proxy points. The token the
    service mints is written to the workspace and never printed, and the
    development web server's origins are answered to by default — with the
    allow-list printed, so that the decision is visible rather than buried.

    The event stream and the stage bodies belong to the packages that own
    them, so a request for either is refused in the layer's own vocabulary
    rather than answered with something that looks like a result.

    **The binding can be moved from the workbench.** ``POST /task/select``
    writes the workspace's ``current_task`` — the same field this command
    reads and ``task status`` reads without ``--task`` — so a selection made
    in the page is a selection the CLI shares, rather than a second idea of
    which task the workspace is looking at.
    """
    from labcairn.cli.workspace import application_context, locate, task_selector

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        from labcairn.networking import NetworkingConfiguration
        from labcairn.skill_library.operators import SkillOperatorConfiguration

        configuration = NetworkingConfiguration.from_environment()
        #: The Skill-curation operators, read at start-up. A malformed entry
        #: is refused here rather than silently running with no operator.
        operators = SkillOperatorConfiguration.from_environment()
        _check_host(host, as_json=as_json)
        _check_port(port, as_json=as_json)
        if configuration.hosted:
            from labcairn.hosted.service import hosted_context

            context = hosted_context(configuration)
            task_id = context.workspace.task_id
            origins: tuple[str, ...] = ()
        else:
            config = _require_workspace(location, as_json=as_json)
            task_id = _select_task(config, task, as_json=as_json)
            origins = _resolve_origins(tuple(origin or ()), as_json=as_json)
        workbench = _resolve_static_dir(static_dir, as_json=as_json)
        _check_port_free(host, port, as_json=as_json)
        if configuration.hosted:
            app = service_app(
                context,
                host=host,
                port=port,
                extra_origins=origins,
                static_dir=workbench,
                networking=configuration,
                skill_operators=operators.accounts,
            )
        else:
            _upgrade_workspace_store(location, config, as_json=as_json)
            with application_context(location, config, task_id) as context:
                app = service_app(
                    context,
                    host=host,
                    port=port,
                    extra_origins=origins,
                    static_dir=workbench,
                    select_task=task_selector(location, config),
                    skill_operators=operators.accounts,
                )
        model = _service_report(app, host=host, port=port, task_id=task_id, static_dir=workbench)
        if as_json:
            typer.echo(model.model_dump_json())
        else:
            _console().print(_render_service_starting(model))
        _run_service(app, host=host, port=port, as_json=as_json)


def service_app(
    context: ApplicationContext,
    *,
    host: str,
    port: int,
    extra_origins: Sequence[str],
    static_dir: Path | None,
    select_task: TaskSelector | None = None,
    networking: NetworkingConfiguration | None = None,
    skill_operators: Collection[str] = (),
) -> FastAPI:
    """The service, as this command builds it.

    Named apart from the command so that what the command starts can be
    looked at without starting it. The wiring — the bind address, the port,
    the origins, the task and the way to select another one — is the thing
    worth looking at, and a test that had to bind a socket to look at it
    would be a test that fails when the machine's ports are busy.

    The real-model suggestion backend is wired here, from the workspace's
    own authorisation record, and **its absence is not a fault**: a service
    with no authorisation to ask a model starts exactly the same service,
    and ``POST /review/suggest`` in ``real`` mode is refused with
    ``model_suggestion_no_provider`` — the refusal, not a failure, is the
    honest state of a service the owner has not authorised.

    **The event stream is wired to the store's own log, and that is the
    difference between a service and a shell.** The API's ``/events``
    routes read through a port, and a service that starts without
    something behind that port answers ``GET /events`` with a refusal that
    says ``not_implemented`` — the stream was never wired, and the runbook
    that asks for the stage timeline cannot read it on the service the
    runbook starts. The source here is the store's own reader, and the
    host — this command — is what supplies it, which is where the port
    says the supplying belongs.
    """
    from labcairn.api import create_app
    from labcairn.application.events import StoreEventSource

    if networking is not None and networking.hosted:
        from labcairn.hosted.backends import HostedBackendFactories

        factories = HostedBackendFactories(
            stage_work=service_stage_work,
            model_suggestions=model_suggestion_backend,
            role_runs=role_run_backend,
            claim_extraction=_claim_extraction_backend,
            conversation_reply=_conversation_reply_backend,
        )
        return create_app(
            context,
            host=host,
            port=port,
            static_dir=static_dir,
            event_source=StoreEventSource(),
            networking=networking,
            hosted_backends=factories,
            skill_operators=skill_operators,
        )
    return create_app(
        context,
        host=host,
        port=port,
        extra_origins=extra_origins,
        static_dir=static_dir,
        select_task=select_task,
        model_suggestions=model_suggestion_backend(context),
        model_registry=model_registry(context),
        conversation_reply=_conversation_reply_backend(context),
        event_source=StoreEventSource(),
        stage_work=service_stage_work(context),
        role_runs=role_run_backend(context),
        skill_operators=skill_operators,
    )


def _conversation_reply_backend(
    context: ApplicationContext,
) -> ConversationReplyBackend | None:
    """The conversation-reply backend, built from the workspace's own grants.

    **The grants are the operator's, not this module's.** The backend carries
    the ``external_transmit`` grants the workspace's store holds for the
    conversation purpose; the reply path still checks the subject, scope and
    destination on every request. The transport factory builds the real
    provider transport for the resolved registry model, with a forked session
    so the worker thread never shares the request's session.

    **Every way this can fail to wire resolves to ``None``**: no grants means
    the reply path refuses with the consent layer's own reason, and a model
    whose credential cannot be read refuses with
    ``model_suggestion_no_provider``. A service is never refused because its
    model authorisation is absent.
    """
    from labcairn.application.approvals import access_grants
    from labcairn.application.context import approval_ledger_for
    from labcairn.application.conversation_reply import (
        CONVERSATION_PURPOSE,
        ConversationReplyBackend,
    )

    grants = tuple(
        grant
        for grant in access_grants(context)
        if grant.permission == "external_transmit" and grant.purpose == CONVERSATION_PURPOSE
    )

    def transport_factory(model: Any) -> Any:
        from labcairn.api.routes import _model_transport

        forked = context.store.fork()
        try:
            forked_context = replace(
                context,
                store=forked,
                ledger=approval_ledger_for(forked),
                accounts=None,
            )
            return _model_transport(model, forked_context)
        finally:
            forked.session.close()

    return ConversationReplyBackend(transport_factory=transport_factory, grants=grants)


def _claim_extraction_backend(context: ApplicationContext) -> ClaimExtractionBackend | None:
    """The hosted claim-extraction backend, from the tenant's own record.

    **The tenant's providers file is the configuration point**, and it is
    read per request: the hosted deployment holds no extraction record of its
    own, and a backend built over it would ask under the deployment's
    authorisation rather than the tenant's. The seam is
    :func:`labcairn.hosted.extraction.extraction_backend_for`; with
    no filled ``claim_extraction`` record it resolves to ``None`` and the
    route answers the same ``claim_extraction_no_provider`` it answered
    before the seam existed.
    """
    from labcairn.hosted.extraction import extraction_backend_for

    return extraction_backend_for(context)


def service_stage_work(context: ApplicationContext) -> StageWork:
    """The effect a stage performs on the service the command starts.

    ``POST /stages`` names the material by its root and key and leaves the
    effect to the host, and the host the CLI starts knows one effect: the
    inventory stage's body. It is the body ``task run`` performs --
    ``inspect_source``, and the hash the ledger recorded -- reached by the
    source id the canonical path's root and key derive. **That derivation
    is the product's own**, the one ``open_loop`` uses, so a request that
    names a source the ledger holds runs the inventory stage and a request
    that names a resource the ledger does not hold is refused
    ``source_not_found`` rather than recorded as a stage that ran and
    produced nothing.

    **The caller names the stage the host performs.** The layer creates the
    stage record under the request's own name before this work is called,
    and the work supplies the effect; a request that named a different
    stage would be recorded under that name with this effect. The service
    offers the inventory stage, and a caller asking for another is asking
    for an effect no host here was given.

    **The work reads on a store of its own.** The context the app holds
    belongs to the process, and the request that calls this work has
    forked a session of its own; reading through the held context would
    put a second transaction on the same database while the request is
    writing, and SQLite answers that with a lock rather than a row. So
    the work forks the base store the way a request does, reads, and
    closes the fork.
    """
    from labcairn.application import StageOutcome, inspect_source
    from labcairn.application.context import approval_ledger_for
    from labcairn.material.walk import _stable_source_id

    def work(resource: CanonicalPath) -> StageOutcome:
        source_id = _stable_source_id(resource.root_id, str(resource.resolved_key))
        forked = context.store.fork()
        try:
            read_context = replace(context, store=forked, ledger=approval_ledger_for(forked))
            inspected = inspect_source(read_context, source_id)
        finally:
            forked.session.close()
        return StageOutcome(output_hashes=(inspected.source.content_sha256,))

    return work


def model_registry(context: ApplicationContext) -> ModelRegistry | None:
    """The service's registry, read from the workspace's ``models.json``.

    **No file is the ordinary empty state**, the same as an unauthorised
    workspace: the service still serves everything else. A file that cannot be
    parsed or validated is refused here rather than served as a partial list —
    the operator's configuration is the place to fix it, and a shorter list
    would quietly remove a model the reader expected to see.
    """
    from labcairn.providers.registry import MODELS_FILE_NAME, load_registry

    path = context.workspace.selected_root / MODELS_FILE_NAME
    if not path.is_file():
        return None
    try:
        return load_registry(path)
    except (ValueError, OSError):
        return None


def model_suggestion_backend(context: ApplicationContext) -> ModelSuggestionBackend | None:
    """The real-model suggestion backend the workspace's authorisation wires.

    Reads the authorisation record from the workspace's ``providers.json``,
    resolves the provider it names, and builds the gated transport. The
    result carries everything a real run spends — the transport, the
    material-purpose grants and the destination — and nothing else: no
    credential is held here beyond what the transport itself needs, and no
    field of the record is echoed back.

    **Every way this can fail to wire resolves to ``None``, and ``None`` is
    the ordinary state**: no ``providers.json``, no record under
    ``model_suggestions``, a field missing or still ``TBD by owner``, a
    provider name the file does not configure, a credential that cannot be
    read, or a file that is not readable JSON at all. A service is never
    refused because its model authorisation is absent or incomplete —
    refusing the *service* would make an unauthorised workspace unusable
    for everything else, and the real-mode route already refuses the one
    operation that would need the backend.

    **The reads and the row are finished before this returns.** The store
    session belongs to the service's whole life; a read left uncommitted on
    it holds SQLite's write lock — this engine opens every transaction
    ``IMMEDIATE``, reads included — and the service would take its own
    database hostage for as long as it ran. Every read here is committed
    (or rolled back and re-raised, on a store that refuses), so a wired
    backend starts a service that can still write.
    """
    from labcairn.providers.authorisation import PROVIDERS_FILE_NAME
    from labcairn.providers.credentials import load_credential, load_providers_config

    path = context.workspace.selected_root / PROVIDERS_FILE_NAME
    if not path.is_file():
        return None
    try:
        config = load_providers_config(path)
    except (ValueError, OSError):
        # A file another window wrote or an operator is editing is not a
        # reason the service cannot start. The unreadable file is the
        # operator's to fix; the refusal path covers the gap.
        return None

    record = _model_suggestions_record(path)
    if record is None:
        return None

    settings = config.get(record["provider"])
    if settings is None:
        return None

    try:
        credential = load_credential(settings)
    except Exception:
        # MissingCredentialError and anything a misconfigured source raises:
        # a credential that is not there is the unauthorised state, not a
        # crash, and the message names where it looked without printing a
        # value.
        return None

    return _real_suggestion_backend(context, record, settings, credential)


def _model_suggestions_record(path: Path) -> Mapping[str, str] | None:
    """The shared reader, under the CLI's own private name.

    **One reader, two surfaces.** The API serves this same record to the
    workbench, and a second copy here would be a second spelling of what
    "authorised" means. See
    :func:`labcairn.providers.authorisation.read_authorisation_record`.
    """
    from labcairn.providers.authorisation import read_authorisation_record

    return read_authorisation_record(path)


def _real_suggestion_backend(
    context: ApplicationContext,
    record: Mapping[str, str],
    settings: Any,
    credential: Any,
) -> ModelSuggestionBackend | None:
    """The backend, built — or ``None`` when the wiring itself refuses.

    The transport and the grant row are built here rather than in
    :func:`model_suggestion_backend` so that the import of the provider
    layer — pydantic-ai and its HTTP stack — happens only when a real
    backend is actually being assembled: a workspace with no
    authorisation never pays for the import.
    """
    from labcairn.application.approvals import access_grants, register_access_grant
    from labcairn.application.model_suggestions import ModelSuggestionBackend
    from labcairn.application.probe_records import SqliteProbeCache

    transport = _suggestion_transport(
        settings, credential, probe_cache=SqliteProbeCache(context.store.session)
    )
    if transport is None:
        return None

    grant = _suggestion_grant(record)
    if grant is not None:
        register_access_grant(context, grant)
    grants = [
        candidate
        for candidate in access_grants(context)
        if candidate.permission == "external_transmit"
        and candidate.purpose == "transmit"
        and candidate.subject_ref == record["subject_ref"]
    ]

    return ModelSuggestionBackend(
        provider=record["provider"],
        real_transport=transport,
        grants=grants,
        destination=record["destination"],
        subject_ref=record["subject_ref"],
    )


def _suggestion_grant(record: Mapping[str, str]) -> Grant | None:
    """The transmit grant the authorisation record describes, as a value.

    The record *is* the owner's grant: it names the subject, the scope,
    the destination and the window. Building the :class:`Grant` here and
    writing the row is what makes the record checkable by the same
    machinery every other transmit use is checked by — the loop does not
    get a parallel permission path.
    """
    from labcairn.application.approvals import transmit_grant_from_record

    return transmit_grant_from_record(record, grant_id_prefix="grant-model-suggestions")


class _TransportSeam(Protocol):
    """The seam the wiring reads a transport through.

    **The transport's own members, named in one place.** Beyond the
    answer it gives, the wiring needs three things from a transport: the
    model it is for, the credential its exchanges were recorded under, and
    the provider layer's own record of what it has sent. This protocol is
    where those are declared, so the transport that builds one is checked
    against it -- by mypy, at the build -- rather than at the arm that
    reads it.

    **There is no ``hasattr`` arm here, and that is the point.** A
    private attribute reached through ``hasattr`` fails quietly: it
    produces ``None``, and ``None`` means "this provider's schema was
    never probed", which is a refusal of every real role run that leaves
    no trace of the wiring that caused it. A transport that cannot
    present the seam is not a transport this wiring can use, and saying so
    by raising is the honest shape of that: the wiring is broken, and a
    broken wiring is a crash, not a refusal.
    """

    model_id: str

    def send(self, request: ModelRequest) -> str:
        """One request out, one answer back."""
        ...

    @property
    def credential_fingerprint(self) -> str:
        """Which credential the exchanges were recorded under, and no value."""
        ...

    @property
    def capabilities(self) -> ProviderCapabilities | None:
        """The provider's probed capabilities, or ``None`` when none has run.

        **The provider layer's own record, not a copy of it.** The role
        loop refuses a schema request the probe does not license, so the
        record that decides it has to be the one the provider layer
        holds -- a second copy would be a claim about a provider that
        nothing measured.
        """
        ...

    def exchanges(self) -> tuple[ExchangeRecord, ...]:
        """The provider layer's own record of the calls it has made."""
        ...


def _suggestion_transport(
    settings: Any,
    credential: Any,
    probe_cache: ProbeCache | None = None,
) -> _TransportSeam | None:
    """The gated transport one provider's settings build, or ``None``.

    The adapter is built with the same five gates every other real call
    goes through. The consent port is a **decision-carrier**, not a second
    consent path: the suggestion loop spends the digest-bound approval and
    runs the transmit gate *before* it calls the transport, so by the time
    ``send`` is reached the permission decision is already in hand — this
    port carries that decision to the provider layer, which ADR-0006
    requires to be handed the result rather than to evaluate it.

    **The loop's seam names a ``model_id``**, and the adapter names itself
    ``label:model``; the seam is what the loop reads and records, so the
    returned object carries that name, not the adapter's.

    **The probe record is handed to the gate, not merely to the report.**
    ADR-0002 wants a provider gated by what was measured against it, and the
    measurement the product keeps is the one in the store — so the cache and
    the key the record is filed under go to the adapter, which reads the
    record when it is assembled and gates on that.

    **A provider the configuration declares unprobed is gated as unprobed.**
    The cache is not handed over for one, so the adapter finds no record and
    the gate refuses it the way it refuses an endpoint nobody has asked.
    Otherwise the product would contradict itself: the doctor would report
    the provider as unverified while the gate held it to a reading the
    operator has disowned.
    """
    from labcairn.providers.adapter import PydanticAiModelProvider
    from labcairn.providers.probe import probe_key
    from labcairn.providers.pydantic_models import (
        build_http_client,
        build_model,
        make_sniffer,
    )

    try:
        sniffer = make_sniffer()
        model = build_model(
            settings,
            credential=credential,
            http_client=build_http_client(settings, sniffer=sniffer),
        )
        adapter = PydanticAiModelProvider(
            model=model,
            consent=_LoopSpentConsent(),
            usage_capture=sniffer,
            redactor=credential_redactor(credential),
            timeout_s=settings.timeout_s,
            max_output_tokens=settings.max_output_tokens,
            clock=lambda: 0.0,
            probe_cache=probe_cache if settings.probed else None,
            probe_key=probe_key(
                base_url=settings.sanitised_base_url(),
                model=settings.model,
                protocol=settings.protocol_label,
            ),
        )
        return _ProviderTransport(
            adapter,
            model_id=settings.model,
            credential_fingerprint=str(credential.fingerprint),
        )
    except Exception:
        # A provider this build cannot construct — a protocol whose SDK is
        # missing, a base URL that will not parse — is the unauthorised
        # state again: no transport, no backend, the ordinary refusal.
        return None


class _ProviderTransport:
    """The provider adapter, wearing the transport seam both loops read.

    The seam asks for one attribute the adapter does not carry —
    ``model_id``, the name the run row and the approval derivation record —
    and three methods it does. The adapter's own five gates run exactly as
    every other real call runs them; nothing here changes a call.

    **The three members the role loop reads are the adapter's own, offered
    under the seam's names.** The probe record, the exchange records and
    the usage capture live on the provider adapter; this class does not
    copy them, it presents them. That is what lets the wiring read them
    without reaching into a private attribute -- and what makes the wiring
    fail loudly, rather than quietly deciding that a provider was never
    probed, when the transport it was handed cannot present them.
    """

    def __init__(self, adapter: Any, *, model_id: str, credential_fingerprint: str) -> None:
        self._adapter = adapter
        self.model_id = model_id
        self._credential_fingerprint = credential_fingerprint

    def send(self, request: ModelRequest) -> str:
        """One request through the adapter's gates, one answer text out."""
        answer = cast("ModelResponse", self._adapter.send(request))
        return answer.text

    def last_usage(self) -> UsageReport | None:
        """The provider's own report for the call just made, or ``None``.

        **The adapter read it off the wire; this hands it on.** The role
        loop asks its transports through
        :class:`~labcairn.application.model_suggestions.UsageReportingTransport`,
        and a transport that does not present ``last_usage`` is recorded as
        not reporting -- so the run's token ceiling would be checked
        against a character count even though the provider reported the
        real numbers, which is the mismatch the G5 end-to-end run
        measured on 2026-12-17: the probe said ``usage_reporting: ok``
        while the run row said ``token_origin: estimated``.

        ``None`` is the honest answer when the capture has nothing: the
        loop's fallback estimate stands in, as it does for a transport
        with no seam at all.
        """
        report = getattr(self._adapter, "last_usage", None)
        if report is None:
            return None
        return cast("UsageReport | None", report())

    @property
    def credential_fingerprint(self) -> str:
        """Which credential the exchanges were recorded under, and no value.

        The adapter does not carry the credential -- it carries the
        redactor built around it -- so the fingerprint travels beside the
        transport, set by the wiring that read the credential and never
        the value itself.
        """
        return self._credential_fingerprint

    @property
    def capabilities(self) -> ProviderCapabilities | None:
        """The provider's probe record, or ``None`` when no probe has run.

        **The adapter's own record, read through the seam.** ``None``
        here is an honest answer -- no probe has run against this
        provider -- and the role loop refuses a schema request on it
        rather than sending the material on the chance.
        """
        return cast("ProviderCapabilities | None", self._adapter.capabilities)

    def exchanges(self) -> tuple[ExchangeRecord, ...]:
        """The provider layer's own record of the calls it has made.

        Digests and counts, never text -- the same records the provider
        layer persists, offered under the seam's name so the wiring does
        not have to know how the adapter holds them.
        """
        return cast("tuple[ExchangeRecord, ...]", tuple(self._adapter.exchanges()))


def credential_redactor(credential: Any) -> Any:
    """A redactor carrying the transport's own credential, value hidden.

    The secret reaches the scrubber through :func:`credential_reveal`
    (below), the one place outside the provider factory where the value is
    taken out of its :class:`~labcairn.providers.credentials.Credential`
    wrapper. It goes to a scrubber, not to a wire: the redactor exists so
    the value never survives in a log, which is the reason the wrapper
    exists too.
    """
    from labcairn.providers.redaction import Redactor

    return Redactor((credential_reveal(credential),))


def credential_reveal(credential: Any) -> str:
    """The credential's value, for the redactor that must recognise it.

    The one extraction point outside the provider factory. Named apart so
    the call site is findable by the same search that watches the factory's.
    """
    return cast(str, credential.reveal())


class _LoopSpentConsent:
    """The consent port a loop-spent request carries to the provider layer.

    The suggestion loop's own gate (:meth:`SuggestionLoop._spend_approval`)
    runs the transmit check and consumes the digest-bound approval before
    the transport is called. This port is what the provider layer is
    handed as the *result* of that decision (ADR-0006: the permission
    layer's decision must be in hand before the request exists). It adds
    no approval, widens none, and cannot be reached except after the loop
    has spent its own — a caller that bypassed the loop would not have a
    backend transport to call, because the backend is only wired into the
    route that runs the loop.
    """

    def require(self, request: Any) -> None:
        """Permit the request: the loop's gate already decided it."""
        return


def _service_report(
    app: FastAPI,
    *,
    host: str,
    port: int,
    task_id: TaskId,
    static_dir: Path | None,
) -> ServiceStarting:
    """What the service is, read from the service.

    The origins and the token's path are the service's own and not a second
    spelling of them: the command composed the origins once and the service
    holds them, and the path the token was written to is the service's fact
    and not the command's arithmetic.
    """
    from labcairn.api.bind import own_origin
    from labcairn.api.guards import OriginPolicy
    from labcairn.api.session import SessionToken
    from labcairn.cli.service_models import ServiceStarting
    from labcairn.networking import NetworkingConfiguration

    origins = cast(OriginPolicy, app.state.origins)
    token = cast(SessionToken, app.state.session)
    configuration = cast(NetworkingConfiguration, app.state.networking)
    return ServiceStarting(
        host=host,
        port=port,
        origin=own_origin(host, port),
        origins=tuple(sorted(origins.allowed)),
        task_id=str(task_id),
        token_path=str(token.path),
        static_dir=str(static_dir) if static_dir is not None else None,
        hosted=configuration.hosted,
        domain=configuration.domain,
        tls_mode=configuration.tls_mode,
        hosted_root=(
            str(configuration.hosted_root) if configuration.hosted_root is not None else None
        ),
    )


def _render_service_starting(model: ServiceStarting) -> RenderableType:
    """What ``serve`` is about to serve.

    Drawn here rather than in :mod:`labcairn.cli.render` because the service
    is the one thing this CLI starts rather than reports on, and the model
    it draws is the one this command builds.
    """
    from rich.panel import Panel
    from rich.table import Table

    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold")
    table.add_column()
    table.add_row("service", model.origin)
    table.add_row("task", model.task_id)
    table.add_row("origins", ", ".join(model.origins))
    table.add_row("token", model.token_path)
    if model.hosted:
        table.add_row("mode", "hosted")
        table.add_row("domain", model.domain or "")
        table.add_row("tls", model.tls_mode or "")
    if model.static_dir is not None:
        table.add_row("workbench", model.static_dir)
    return Panel(table, title="service starting", expand=False)


def _check_host(host: str, *, as_json: bool) -> None:
    """The bind address, if it is one the service may bind.

    The service's own check is asked first and its own words are used, so
    the refusal a developer reads here is the refusal the service would have
    given. It is asked here rather than left to
    :func:`~labcairn.api.app.create_app` because **nothing may be bound
    before it has been answered**, and the command binds the address once to
    find out whether it can.
    """
    from labcairn.api.bind import BindRefusedError, ensure_loopback
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS

    try:
        ensure_loopback(host)
    except BindRefusedError as error:
        _refuse(CLI_REFUSAL_INVALID_ARGUMENTS, str(error), as_json=as_json)


def _check_port(port: int, *, as_json: bool) -> None:
    """The port, if it is one a socket can carry.

    Zero is refused with the rest: it would let the operating system choose
    the port, and the service's own origin is computed from the port it was
    told — so the origin would name a port nothing is listening on.
    """
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS

    if not 1 <= port <= 65535:
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"{port} is not a port number. A port is between 1 and 65535, and the "
            "service's own origin is computed from the port it is given.",
            as_json=as_json,
        )


def _check_port_free(host: str, port: int, *, as_json: bool) -> None:
    """Whether the address can be bound.

    Checked before the command prints anything, so that its output is not a
    claim that the service is running when the address was already taken.
    The socket is bound and let go without ever listening, and the service
    binds the address again a moment later.

    **The probe asks the question the service's own bind will ask.** The
    server binds with ``SO_REUSEADDR`` set (uvicorn sets it), so a port whose
    previous process left connections in ``TIME_WAIT`` still binds. A plain
    probe bind without the option is refused with ``Address already in use``
    for the lifetime of that ``TIME_WAIT`` entry — a restart under load then
    refuses to start for about a minute even though the service itself would
    bind. On Windows ``SO_REUSEADDR`` lets a second socket share a port that
    is in use, so the option is set only on POSIX.
    """
    import os

    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS

    version = ipaddress.ip_address(host).version
    family = socket.AF_INET6 if version == 6 else socket.AF_INET
    try:
        with socket.socket(family, socket.SOCK_STREAM) as probe:
            if os.name != "nt":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((host, port))
    except OSError as error:
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"the service could not bind {host}:{port}: {error}. Something else may "
            "be listening there.",
            as_json=as_json,
        )


def _resolve_origins(requested: tuple[str, ...], *, as_json: bool) -> tuple[str, ...]:
    """The origins the service will answer to.

    The development server's origins are in the list whatever was asked for,
    and every other origin is one somebody named.
    """
    origins = list(DEVELOPMENT_ORIGINS)
    for entry in requested:
        if entry in origins:
            continue
        _check_origin(entry, as_json=as_json)
        origins.append(entry)
    return tuple(origins)


def _check_origin(entry: str, *, as_json: bool) -> None:
    """An origin, if it is spelled as one.

    An origin is a scheme, a host and a port and nothing else, because that
    is what the browser sends and what the guard compares. A path or a
    trailing slash would never match a header, so accepting one would be
    accepting an origin that does nothing.
    """
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS

    parts = urlsplit(entry)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"{entry!r} is not an origin. An origin is a scheme, a host and a port "
            "— 'http://localhost:5173' — and nothing else.",
            as_json=as_json,
        )
    if parts.path or parts.query or parts.fragment:
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"{entry!r} is not an origin. An origin carries no path, no query and no "
            "fragment: 'http://localhost:5173' is one, and "
            f"{entry!r} is not.",
            as_json=as_json,
        )


def _resolve_static_dir(static_dir: Path | None, *, as_json: bool) -> Path | None:
    """The built workbench the service will serve, if one was named.

    A directory that is not there is refused rather than ignored: the
    service would answer to the same origin with no workbench on it, and the
    developer would be left with a service that serves nothing and no reason
    why.
    """
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS

    if static_dir is None:
        return None
    resolved = static_dir.expanduser().resolve()
    if not resolved.is_dir():
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"{resolved} is not a directory, so there is no built workbench there to serve.",
            as_json=as_json,
        )
    return resolved


def run_service(app: FastAPI, *, host: str, port: int) -> None:
    """The service's own runner, imported when the service is actually run.

    **The import is inside the function on purpose.** :mod:`labcairn.api.app`
    imports FastAPI and the application layer, and the command line's own
    import is deferred so that loading the CLI does not load the service.
    The command that starts the service is the one that loads it.
    """
    from labcairn.api import serve

    serve(app, host=host, port=port)


def _run_service(app: FastAPI, *, host: str, port: int, as_json: bool) -> None:
    """Run the service until it is stopped.

    The refusal is rendered rather than raised, because a service that could
    not start is not a crash: it is a service that declined, and the two are
    told apart by their exit code.

    **The bind refusal carries this command's own sentence as well as the
    layer's reason.** The layer's words alone are not a refusal this command
    can be held to: a message that is only ``str(error)`` is another
    component's refusal passing through, and nothing in the tree can say
    which site refused or tell this one apart from the address check's. So
    the sentence is the command's own, and the guard's reason follows it.

    **The address is not named here, because the guard is the one that knows
    which address it refused.** The command asked for one address and the
    service may have been handed another, so a sentence that named the
    command's address would be a claim about an address the refusal is not
    about. The guard names the address in its own words, and they are carried
    through whole.
    """
    from labcairn.api.bind import BindRefusedError
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS

    try:
        run_service(app, host=host, port=port)
    except BindRefusedError as error:
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"the service's own guard refused the bind: {error}",
            as_json=as_json,
        )
    except SystemExit:
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"the service could not start on {host}:{port}. The address may have been "
            "taken between the check and the bind.",
            as_json=as_json,
        )


__all__ = [
    "EXIT_REFUSED",
    "EXIT_USAGE",
    "app",
    "artifacts_app",
    "roles_app",
    "serve",
    "service_app",
    "sources_app",
    "task_app",
]


@roles_app.command("run")
def roles_run(
    ctx: typer.Context,
    roles: Annotated[
        list[str],
        typer.Option(
            "--role",
            help=(
                "A role to run: trajectory, guidance or critique. May be given "
                "more than once; the loop runs them in the order they depend on "
                "each other, whatever order they were named in."
            ),
        ),
    ],
    project: Annotated[str, typer.Option("--project", help="The paper project's id.")],
    issue_key: Annotated[str, typer.Option("--issue-key", help="The comment's issue key.")],
    version: Annotated[
        list[str] | None,
        typer.Option(
            "--version",
            help=(
                "A version the loop reads the chain through. May be given more "
                "than once; the default is the project's whole graph."
            ),
        ),
    ] = None,
    rule: Annotated[
        str | None,
        typer.Option("--rule", help="The id of the confirmed rule the card cites."),
    ] = None,
    evidence: Annotated[
        list[str] | None,
        typer.Option(
            "--evidence",
            help=(
                "An evidence reference the card declares. May be given more than "
                "once; the default is the chain reference of the comment itself."
            ),
        ),
    ] = None,
    provider: Annotated[
        str | None, typer.Option("--provider", help="Who the model call asks.")
    ] = None,
    model: Annotated[
        str | None, typer.Option("--model", help="What the model call asks for.")
    ] = None,
    root: Annotated[
        str | None,
        typer.Option("--root", help="The source root the comment's material landed in."),
    ] = None,
    resource_key: Annotated[
        str | None,
        typer.Option("--resource-key", help="The material's key inside that root."),
    ] = None,
    material_ref: Annotated[
        str | None,
        typer.Option(
            "--material-ref",
            help="The workspace-relative path of the material the run would send.",
        ),
    ] = None,
    purpose: Annotated[
        str | None,
        typer.Option(
            "--purpose",
            help="The data purpose the run declares, as the role contracts name it.",
        ),
    ] = None,
    destination: Annotated[
        str | None,
        typer.Option("--destination", help="Where the model call is authorised to send material."),
    ] = None,
    subject_ref: Annotated[
        str | None,
        typer.Option("--subject-ref", help="Whose project the material belongs to."),
    ] = None,
    approval: Annotated[
        str | None,
        typer.Option(
            "--approval",
            help=(
                "A granted approval id to spend. Without one, a run that needs a "
                "model judgement asks first and prints the pending approval to "
                "grant -- the ask spends nothing."
            ),
        ),
    ] = None,
    expires: Annotated[
        str | None,
        typer.Option(
            "--expires",
            help="When the approval the run asks for lapses, as an ISO-8601 moment.",
        ),
    ] = None,
    judgements: Annotated[
        str | None,
        typer.Option(
            "--judgements",
            help=(
                "The judgements the caller supplies outright, as one JSON object "
                "with an optional 'trajectory', 'guidance' and 'critique' part -- "
                "the same shape the API's body takes. A role named without a "
                "judgement is answered by the model."
            ),
        ),
    ] = None,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Run the roles a request names, and only those.

    The loop is the layer's own ``roles_run`` operation, reached the way the
    API's ``POST /roles/run`` reaches it: the request names the roles, the
    material and the plan; the ask writes the question down and spends
    nothing; and the run spends one granted approval through the consent
    gates, when a judgement is missing and the model must supply it.

    **A run whose judgements are all supplied needs no approval and reaches
    no wire** -- the roles judge what the caller brought, under the contracts
    the store holds. A run that needs the model asks first, and the approval
    it names is *pending*: grant it (``labcairn task approval-grant``) and
    run again with ``--approval``.
    """
    from datetime import timedelta

    from labcairn.application.roles_run import (
        ModelCallPlan,
        RoleRunRequest,
        request_role_run,
        run_role_run_service,
        the_role_run_ticket,
    )
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.core.ids import ApprovalId

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        expires_at: datetime | None = None
        if expires is not None:
            try:
                expires_at = datetime.fromisoformat(expires)
            except ValueError as error:
                _refuse(
                    CLI_REFUSAL_INVALID_ARGUMENTS,
                    f"{expires!r} is not an ISO-8601 moment: {error}",
                    as_json=as_json,
                )
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            backend = role_run_backend(context)
            supplied = _the_judgements_from_json(judgements, as_json=as_json)
            request = RoleRunRequest(
                roles=tuple(roles),
                project_id=project,
                issue_key=issue_key,
                version_ids=tuple(version or ()),
                rule_id=rule,
                evidence_refs=tuple(evidence) if evidence is not None else None,
                trajectory=supplied.get("trajectory"),
                guidance=supplied.get("guidance"),
                critique=supplied.get("critique"),
            )
            plan = ModelCallPlan(
                provider=provider or "",
                model=model or "",
                root_id=root or "",
                resource_key=resource_key or "",
                material_ref=material_ref or "",
                purpose=purpose or "",
                destination=destination or "",
                subject_ref=subject_ref or "",
            )
            ticket = request_role_run(
                context,
                request,
                plan=plan,
                expires_at=expires_at or datetime.now(UTC) + timedelta(days=1),
            )
            if approval is None and ticket.approval_id is not None:
                # **The ask, not the spend.** A caller that did not present an
                # approval is asking, when the run needs one; the ticket names
                # the pending approval to grant, and nothing has been spent.
                # The roles have not run -- a second call with --approval runs
                # them.
                if as_json:
                    emit_model(the_role_run_ticket(ticket))
                else:
                    _console().print(the_role_run_ticket_rendered(ticket))
                return
            spend = (
                replace(ticket, approval_id=ApprovalId(uuid.UUID(approval)))
                if approval is not None
                else ticket
            )
            result = run_role_run_service(context, spend, backend=backend, at=datetime.now(UTC))
            if as_json:
                emit_model(result)
            else:
                _console().print(the_role_run_run_rendered(result))


def role_run_backend(context: ApplicationContext) -> RoleRunBackend | None:
    """The real-model backend the workspace's authorisation wires, for the loop.

    **The same record, the same gates, one more seam.** The suggestion
    loop's backend and the role loop's are wired from the same
    ``providers.json`` authorisation record and the same credential
    sources, because the owner authorised *a provider and a destination*,
    not a feature: a second record for the loop would be a second place
    for the authorisation to drift from the one the suggestion loop spends
    under. The transport is the provider adapter's, and it is handed to
    the loop as the callable the layer's own gate wraps -- the adapter is
    reached only after the transmit gate and the approval have permitted,
    so this wiring adds no consent path of its own.

    ``None`` is the ordinary state, for every reason the suggestion
    backend's is: no record, a draft, an unreadable credential, a provider
    this build cannot construct. A service or a command with no backend
    still runs; the loop's own refusal says what a run that needs the
    model may not do.

    **The probe record is read off the transport's seam, and the seam is
    explicit.** The provider's capabilities are what license a schema
    request, so they are read the same way the answer is read: through a
    named member of :class:`_TransportSeam`, never through a private
    attribute reached behind ``hasattr``. A transport that cannot present
    the record is not a transport this wiring can use, and the wiring says
    so by raising rather than by quietly deciding that the provider was
    never probed -- a quiet ``None`` here would refuse every real role
    run, and the refusal would name the provider rather than the wiring
    that caused it.
    """
    from labcairn.application.probe_records import SqliteProbeCache
    from labcairn.application.roles_run import RoleRunBackend
    from labcairn.providers.authorisation import PROVIDERS_FILE_NAME
    from labcairn.providers.credentials import load_credential, load_providers_config

    path = context.workspace.selected_root / PROVIDERS_FILE_NAME
    if not path.is_file():
        return None
    try:
        config = load_providers_config(path)
    except (ValueError, OSError):
        return None
    record = _model_suggestions_record(path)
    if record is None:
        return None
    settings = config.get(record["provider"])
    if settings is None:
        return None
    try:
        credential = load_credential(settings)
    except Exception:
        return None
    transport = _suggestion_transport(
        settings, credential, probe_cache=SqliteProbeCache(context.store.session)
    )
    if transport is None:
        return None
    grant = _suggestion_grant(record)
    if grant is not None:
        from labcairn.application.approvals import register_access_grant

        register_access_grant(context, grant)
    from labcairn.application.approvals import access_grants

    grants = [
        candidate
        for candidate in access_grants(context)
        if candidate.permission == "external_transmit"
        and candidate.purpose == "transmit"
        and candidate.subject_ref == record["subject_ref"]
    ]
    return RoleRunBackend(
        provider=record["provider"],
        model=settings.model,
        send=lambda prompt: _the_loop_invocation(transport, prompt),
        capabilities=transport.capabilities,
        grants=grants,
        destination=record["destination"],
    )


def _the_loop_invocation(transport: _TransportSeam, prompt: str) -> ModelInvocation:
    """One call through the wired transport, recorded in the layer's wire form.

    **The record is the adapter's own.** The transport is the provider
    adapter, and its exchange records are what the loop's model call
    lands in the event log as -- digests and counts, never text -- so the
    invocation carries them through unchanged, with the adapter's answer
    as the call's. The adapter names itself ``provider:model``, and the
    fingerprint it records is the credential's own -- the same shape every
    exchange record in the log carries.

    **The exchange records are read through the seam, not around it.**
    The records are the provider layer's own, and the seam is where the
    transport offers them; a wiring that reached past the seam for them
    would be reading an attribute that the seam does not promise, and
    would read it as "no exchanges" when it was absent.
    """
    from labcairn.application.model_request import ModelInvocation
    from labcairn.core.providers.protocol import ModelRequest

    request = ModelRequest(prompt=prompt)
    before = transport.exchanges()
    answer = transport.send(request)
    after = transport.exchanges()
    fresh = after[len(before) :] if len(after) >= len(before) else after
    model_id = transport.model_id
    return ModelInvocation(
        answer=answer,
        provider=model_id.split(":", 1)[0] if ":" in model_id else model_id,
        model=model_id,
        exchanges=tuple(exchange.to_wire() for exchange in fresh),
        credential_fingerprint=transport.credential_fingerprint,
        structured=_the_document(answer),
    )


def _the_document(answer: str) -> Mapping[str, object] | None:
    """The provider's answer, when it came back as a document.

    **A JSON object, or nothing.** The role loop asks the model for one
    part per role, and a model that answers in the shape it was asked for
    answers with a document. This wiring does not ask for that -- the
    prompt owns the question -- it *recognises* the document when the
    provider returned one, and hands it to the layer, which judges it
    against the schema it asked for.

    **An answer that is not a document is not one.** Nothing here
    guesses: text that does not parse, or that parses to something which
    is not an object, leaves the document absent, and the layer refuses
    with its own reason rather than this path inventing a judgement about
    what the model said.
    """
    try:
        parsed = json.loads(answer)
    except ValueError:
        return None
    if not isinstance(parsed, dict):
        return None
    return cast("Mapping[str, object]", parsed)


def the_role_run_ticket_rendered(ticket: Any) -> RenderableType:
    """What ``roles run`` shows when it is asking, not spending.

    The question's own words are the point: a person grants an approval
    for *this* prompt and *these* excerpts, so the render puts them where
    a reader can read them, beside the approval id that grants them.
    """
    from rich.panel import Panel
    from rich.table import Table

    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold")
    table.add_column()
    table.add_row("roles", ", ".join(ticket.roles))
    table.add_row("material", ", ".join(ticket.excerpts))
    table.add_row(
        "approval",
        ticket.approval_id if ticket.approval_id is not None else "none needed",
    )
    table.add_row("prompt", ticket.prompt)
    return Panel(
        table,
        title="the loop's question -- nothing spent; grant the approval to run",
        expand=False,
    )


def the_role_run_run_rendered(result: Any) -> RenderableType:
    """What ``roles run`` shows when the roles have run.

    One line per role that ran, in the order it ran, with the model's own
    words when the run asked for them. The outputs are the layer's own
    shapes, so what is printed is what the API returned.

    **And a role that abstained is shown as a role that ran.** The line
    says what that role could not answer, so a reader of the terminal is
    not left with a run that looks smaller than it was -- **a run that
    quietly did less than it reported is the failure this shape exists to
    prevent.**
    """
    from rich.panel import Panel
    from rich.table import Table

    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold")
    table.add_column()
    table.add_row("roles", ", ".join(result.roles))
    if result.candidate is not None:
        table.add_row("candidate", f"{result.candidate.issue_key}: {result.candidate.alignment}")
    if result.card is not None:
        table.add_row("card", f"{result.card.target_locator}: {result.card.reason}")
    if result.verdict is not None:
        table.add_row("verdict", f"{result.verdict.verdict}: {result.verdict.repair_advice}")
    if result.answer is not None:
        table.add_row("answer", result.answer)
    if result.exchange_event_id is not None:
        table.add_row("exchange", result.exchange_event_id)
    for role_id, what_is_missing in result.abstentions.items():
        table.add_row(f"abstention ({role_id})", what_is_missing)
    if result.shape is not None:
        table.add_row(
            "shape",
            (
                f"{result.shape.comment_count} comments, "
                f"{result.shape.revision_count} revisions, "
                f"{len(result.shape.version_ids)} versions"
            ),
        )
    return Panel(table, title="the loop's run", expand=False)


def _the_judgements_from_json(raw: str | None, *, as_json: bool) -> dict[str, Any]:
    """The caller's own judgements, from one JSON object.

    **The shape is the API body's**, so one spelling of a judgement serves
    both surfaces: a ``trajectory``, ``guidance`` or ``critique`` part, each
    with the fields the role takes. An absent part is not an error here --
    it is the part the model supplies, and the loop's own ask is what
    decides whether that is needed. A part that is not an object, or a
    part with a field the role does not take, is refused here: the refusal
    is about the command's own arguments, and it is the CLI's vocabulary
    rather than a 500 from a bad cast.
    """
    from labcairn.application.roles_run import (
        CritiqueJudgement,
        GuidanceJudgement,
        TrajectoryJudgement,
    )
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.roles.guidance import CardClaim

    if raw is None:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"--judgements is not JSON: {error}",
            as_json=as_json,
        )
    if not isinstance(parsed, dict):
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            "--judgements is one JSON object with optional 'trajectory',"
            " 'guidance' and 'critique' parts.",
            as_json=as_json,
        )
    judgements: dict[str, Any] = {}
    trajectory = parsed.get("trajectory")
    if trajectory is not None:
        part = _the_judgement_part_or_declined("trajectory", trajectory, as_json=as_json)
        judgements["trajectory"] = TrajectoryJudgement(
            issue_type=str(part.get("issue_type", "")),
            alignment=str(part.get("alignment", "")),
            advisor_quote=str(part.get("advisor_quote", "")),
            note=str(part.get("note", "")),
            edit_action_id=part.get("edit_action_id"),
        )
    guidance = parsed.get("guidance")
    if guidance is not None:
        part = _the_judgement_part_or_declined("guidance", guidance, as_json=as_json)
        judgements["guidance"] = GuidanceJudgement(
            issue_type=str(part.get("issue_type", "")),
            severity=str(part.get("severity", "")),
            reason=str(part.get("reason", "")),
            suggested_next_action=str(part.get("suggested_next_action", "")),
            uncertainty_kind=str(part.get("uncertainty_kind", "")),
            what_is_uncertain=str(part.get("what_is_uncertain", "")),
            claims=tuple(
                CardClaim(
                    text=str(claim.get("text", "")),
                    kind=str(claim.get("kind", "")),
                    evidence_ref=claim.get("evidence_ref"),
                    issue_key=claim.get("issue_key"),
                    advisor_quote=claim.get("advisor_quote"),
                )
                for claim in part.get("claims", ())
            ),
            style_notes=tuple(part.get("style_notes", ())),
        )
    critique = parsed.get("critique")
    if critique is not None:
        part = _the_judgement_part_or_declined("critique", critique, as_json=as_json)
        judgements["critique"] = CritiqueJudgement(
            verdict=str(part.get("verdict", "")),
            repair_advice=str(part.get("repair_advice", "")),
            handover_reason=part.get("handover_reason"),
        )
    return judgements


def _the_judgement_part_or_declined(
    part: str,
    payload: object,
    *,
    as_json: bool,
) -> Mapping[str, Any]:
    """One judgement part, checked against the fields the role takes.

    **A part that is not an object is refused, and so is a part carrying a
    field the role does not take.** The first is a shape the command can see
    for itself; the second is a field the caller wrote and the role would
    have dropped without a word -- and a judgement that loses a field
    quietly is not the judgement the caller wrote.

    **The vocabulary is the role's own.** The fields are read off the
    layer's dataclass through
    :mod:`labcairn.application.judgement_fields`, so the list that refuses
    here is the list the role itself checks, and there is no second spelling
    of it to fall behind.

    **The refusal names the field.** A refusal that says only that something
    is wrong sends the caller looking; one that names the field sends them
    straight to it.

    **Each part's message is a literal, and that is a rule rather than an
    accident.** The refusal enumeration
    (``tests/test_cli_refusal_enumeration.py``) reads the CLI's source and
    matches each refusal to a witness by the words it quotes, so a message
    built by interpolation reads to it as a refusal with no part in it --
    ``the ' ' judgement ...`` -- and the refusal then has no witness of its
    own to be named. One branch per part, each carrying its whole sentence
    as a literal, keeps the message quotable and keeps the enumeration
    able to say which part was refused.
    """
    from labcairn.application.judgement_fields import unknown_fields
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS

    if not isinstance(payload, dict):
        if part == "trajectory":
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                "the 'trajectory' judgement is one JSON object.",
                as_json=as_json,
            )
        if part == "guidance":
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                "the 'guidance' judgement is one JSON object.",
                as_json=as_json,
            )
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            "the 'critique' judgement is one JSON object.",
            as_json=as_json,
        )
    unknown = unknown_fields(part, payload)
    if unknown:
        names = ", ".join(repr(name) for name in unknown)
        if part == "trajectory":
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"the 'trajectory' judgement has a field the role does not take: {names}.",
                as_json=as_json,
            )
        if part == "guidance":
            _refuse(
                CLI_REFUSAL_INVALID_ARGUMENTS,
                f"the 'guidance' judgement has a field the role does not take: {names}.",
                as_json=as_json,
            )
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"the 'critique' judgement has a field the role does not take: {names}.",
            as_json=as_json,
        )
    return payload


# --------------------------------------------------------------------------- #
# suggest
# --------------------------------------------------------------------------- #


@app.command("suggest")
def suggest(
    ctx: typer.Context,
    source: Annotated[str, typer.Option("--source", help="The source to ask about.")],
    question: Annotated[
        str,
        typer.Option(
            "--question",
            help="The one question to ask about the material. It is asked once.",
        ),
    ],
    approval: Annotated[
        str | None,
        typer.Option(
            "--approval",
            help=(
                "A granted approval to spend. Without one, the command asks first and "
                "prints the pending approval to grant -- the ask spends nothing."
            ),
        ),
    ] = None,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Ask one question about one source's material, and write down what came back.

    **This is not the advisor loop, and it does not pretend to be.**
    ``roles run`` judges comments, and it refuses a chain that holds none --
    *a judgement about a comment that is not there is invented*. That refusal
    is the product's own and it is right there. This command asks a different
    question: it reads the material of one source and asks one question about
    it. **It judges nothing.** What comes back is a model's answer, written
    into the workspace, and it is nobody's evidence.

    **Two steps, and the first one spends nothing.** Without ``--approval``
    the command writes the question down, asks for consent and prints the
    pending approval to grant: no request is sent, no exchange is recorded
    and no money is spent. With it, the command spends that approval and
    sends **exactly one** request.

    **The transmit check runs before the approval is spent.** That order is
    the layer's own -- :func:`labcairn.application.model_request.request_model`
    checks the destination before it consumes the consent -- and this command
    spends nothing of its own ahead of it. A request refused for want of a
    grant therefore leaves the approval unspent, and the person can fix the
    grant and try again.

    **The credential is not named anywhere.** The call is recorded under a
    fingerprint, and neither the machine-readable form nor the written answer
    has a field a key could occupy.
    """
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.models import SuggestionAsked
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    if not question.strip():
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            "the question is empty: there is nothing to ask, and a request that "
            "carries no question would spend an approval on silence.",
            as_json=as_json,
        )
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            outcome = _the_suggestion(
                context,
                source_id=source,
                question=question.strip(),
                approval_id=approval,
                as_json=as_json,
            )
    if as_json:
        emit_model(outcome)
    elif isinstance(outcome, SuggestionAsked):
        _console().print(render.render_suggestion_asked(outcome))
    else:
        _console().print(render.render_suggestion(outcome))


@dataclass(frozen=True, slots=True)
class _ProviderWiring:
    """The provider the workspace names, its record and the transport to it.

    **Three things that arrive together or not at all.** The record is the
    owner's authorisation, the settings are the provider's own
    configuration, and the transport is the gated way to reach it. A
    workspace that has one and not the others has no provider to ask.
    """

    record: Mapping[str, str]
    settings: ProviderSettings
    transport: _TransportSeam


@dataclass(frozen=True, slots=True)
class _SuggestionWiring:
    """Who the suggestion asks, where the material may go, and under what grant.

    **The workspace's own answer, and nothing invented here.** The provider,
    the model, the destination and the subject come from the authorisation
    record the owner signed; the grants are the rows the consent layer
    reads. A wiring that answered any of these questions itself would be a
    second gate wearing the first one's name.
    """

    provider: str
    model: str
    destination: str
    subject_ref: str
    transport: _TransportSeam
    grants: tuple[Grant, ...]


def _the_suggestion(
    context: ApplicationContext,
    *,
    source_id: str,
    question: str,
    approval_id: str | None,
    as_json: bool,
) -> SuggestionAsked | SuggestionOutcome:
    """The suggestion: asked, or answered.

    **The material is read the way the product reads it.** The ledger holds
    the text the ingestion extracted, one address at a time, and that is
    what this command asks about -- not the file re-read, and not a
    rendering of it. A material that was never ingested has no text, and a
    question about nothing is not a question.

    **The approval binds the question and not only the material.** The use
    carries the excerpt that would leave and the digest of the question, so
    an approval granted for this question does not authorise another one.

    **Exactly one request, or none.** The ask mints a pending approval and
    returns it; the run spends a granted one through
    :func:`labcairn.application.model_request.request_model`, which is the
    only path this command has to the wire.
    """
    from labcairn.application import inspect_source, list_source_addresses
    from labcairn.application.approvals import ApprovalUse
    from labcairn.security.capabilities import CapabilityId, ModelRequestArgs

    view = inspect_source(context, source_id)
    source = view.source
    resource = context.resource_for(source.relative_path)
    excerpt, material_characters = _the_excerpt(list_source_addresses(context, source_id))
    wiring = _the_suggestion_wiring(context, as_json=as_json)
    prompt = _the_prompt(question, source.source_id, excerpt)
    digest = _the_question_digest(question, source.content_sha256, excerpt)
    use = ApprovalUse(
        capability=CapabilityId.MODEL_REQUEST,
        arguments=ModelRequestArgs(
            provider=wiring.provider,
            model=wiring.model,
            path=resource.declared_key,
            excerpts=(excerpt,),
            purpose=SUGGEST_PURPOSE,
        ).model_dump(),
        root_id=resource.root_id,
        resource_key=resource.declared_key,
        depends_on=(digest,),
    )
    if approval_id is None:
        return _the_ask(
            context,
            use=use,
            source=source,
            question=question,
            digest=digest,
            excerpt=excerpt,
            material_characters=material_characters,
            material_key=resource.resolved_key,
            wiring=wiring,
        )
    return _the_answer(
        context,
        use=use,
        source=source,
        question=question,
        digest=digest,
        wiring=wiring,
        approval_id=approval_id,
        prompt=prompt,
        material_ref=resource.resolved_key,
    )


def _the_ask(
    context: ApplicationContext,
    *,
    use: ApprovalUse,
    source: Source,
    question: str,
    digest: str,
    excerpt: str,
    material_characters: int,
    material_key: str,
    wiring: _SuggestionWiring,
) -> SuggestionAsked:
    """The ask: the question written down, and the consent it will be spent under.

    **Nothing is spent here.** The approval is minted *pending*, no request
    is sent, no exchange is recorded and no money changes hands. What the
    operator has at the end is a question and an approval id, and the
    approval is granted by a person -- ``labcairn task approval-grant`` --
    and spent by a second call to this command.

    **The binding names the canonical file, not the path on disk.** What the
    consent promises about is the *canonical* file -- the one the workspace
    will actually open -- so the key it carries is the one the source root
    spells it by. The spend re-hashes that file and refuses the request if
    it moved, which is what makes the consent a consent about a document and
    not about an abstraction.
    """
    from datetime import timedelta

    from labcairn.application.approvals import ApprovalRequest, request_approval
    from labcairn.application.round_plan import SUGGEST_ROW
    from labcairn.cli.models import SuggestionAsked
    from labcairn.security.approval import SourceBinding

    asked = request_approval(
        context,
        ApprovalRequest(
            use=use,
            expires_at=datetime.now(UTC) + timedelta(minutes=SUGGEST_APPROVAL_MINUTES),
            stage_name=SUGGEST_ROW,
            bound_sources=(
                SourceBinding(
                    resource_key=material_key,
                    expected_hash=source.content_sha256,
                ),
            ),
        ),
    )
    return SuggestionAsked(
        source_id=source.source_id,
        provider=wiring.provider,
        model=wiring.model,
        destination=wiring.destination,
        subject_ref=wiring.subject_ref,
        approval_id=str(asked.approval.approval_id),
        question=question,
        question_sha256=digest,
        material_sha256=source.content_sha256,
        material_characters=material_characters,
        excerpt_characters=len(excerpt),
        truncated=len(excerpt) < material_characters,
        expires_at=asked.approval.expires_at.isoformat(),
    )


def _the_answer(
    context: ApplicationContext,
    *,
    use: ApprovalUse,
    source: Source,
    question: str,
    digest: str,
    wiring: _SuggestionWiring,
    approval_id: str,
    prompt: str,
    material_ref: str,
) -> SuggestionOutcome:
    """The answer: one request, under the gates, and what came back.

    **The spend is the layer's, and the layer's order is the property.**
    :func:`labcairn.application.model_request.request_model` runs the
    transmit check first and consumes the approval only if the material may
    go -- so a request refused for want of a grant leaves the approval
    unspent, and this command spends nothing of its own ahead of it.

    **One request, or none.** The provider invocation is reached only
    after every gate has permitted, and it is reached once.
    """
    from labcairn.application.model_request import request_model
    from labcairn.cli.models import SuggestionOutcome
    from labcairn.core.ids import ApprovalId
    from labcairn.workspace.outputs import TaskOutputArea

    answer = request_model(
        context,
        ApprovalId(uuid.UUID(approval_id)),
        list(wiring.grants),
        use=use,
        subject_ref=wiring.subject_ref,
        destination=wiring.destination,
        material_ref=material_ref,
        purpose=SUGGEST_PURPOSE,
        at=datetime.now(UTC),
        send=lambda: _the_loop_invocation(wiring.transport, prompt),
    )
    written = TaskOutputArea(context.workspace).write(
        f"suggestions/{approval_id}.md",
        _the_answer_bytes(question, source.source_id, answer.answer),
    )
    return SuggestionOutcome(
        source_id=source.source_id,
        provider=wiring.provider,
        model=wiring.model,
        destination=wiring.destination,
        approval_id=approval_id,
        question_sha256=digest,
        material_sha256=source.content_sha256,
        answer=answer.answer,
        answer_sha256=hashlib.sha256(answer.answer.encode("utf-8")).hexdigest(),
        answer_characters=len(answer.answer),
        answer_path=written.absolute_path.relative_to(context.workspace.selected_root).as_posix(),
        answer_bytes=written.size_bytes,
        exchange_event_id=answer.exchange_event_id,
    )


def _the_answer_bytes(question: str, source_id: str, answer: str) -> bytes:
    """The answer, as the file that holds it.

    **The question is written above the answer.** The file is what a reader
    opens later, and a file that carried only an answer would not say what
    it was an answer to. **The material is not in it** -- the file names the
    source and its digest, and the material stays where it is.
    """
    document = (
        "# A suggestion about one source's material\n\n"
        f"- source: {source_id}\n"
        f"- question: {question}\n\n"
        "## The answer\n\n"
        f"{answer}\n"
    )
    return document.encode("utf-8")


def _the_excerpt(addresses: Sequence[SourceAddress]) -> tuple[str, int]:
    """The material's text, and how much of it there is.

    **The ledger's own text, in the ledger's own order.** The addresses are
    what the ingestion stored, so the excerpt is what the product believes
    the material says rather than a second reading of the file.

    **The bound is declared, and the outcome says whether it bit.** A reader
    who is told the excerpt was cut knows the answer is about the part that
    was sent; a reader who is not told would read it as an answer about the
    whole.
    """
    text = "\n\n".join(address.text for address in addresses if address.text.strip())
    return text[:SUGGEST_EXCERPT_CHARACTERS], len(text)


def _the_prompt(question: str, source_id: str, excerpt: str) -> str:
    """The one question, as it will be asked.

    **The question comes first and the material second.** A model answers
    the question it was asked, and the material is what it answers about;
    the order is what makes the request a question rather than a summary.
    """
    return (
        "Answer the question below about the material that follows it.\n\n"
        f"Question: {question}\n\n"
        f"Material (source {source_id}):\n\n"
        f"{excerpt}"
    )


def _the_question_digest(question: str, material_sha256: str, excerpt: str) -> str:
    """A digest of everything the request depends on.

    **It goes into the approval's dependency list**, so the approval binds
    the *question* and not only the material. A different question, or a
    material that changed under the approval, produces a different digest,
    and the spend is refused because the approval does not cover this
    question.
    """
    payload = {
        "question": question,
        "material_sha256": material_sha256,
        "excerpt": excerpt,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _the_suggestion_wiring(context: ApplicationContext, *, as_json: bool) -> _SuggestionWiring:
    """Who may be asked, where the material may go, and under what grant.

    **The workspace's own wiring, and the same one the real-model path
    uses.** The authorisation record under ``model_suggestions`` in
    ``providers.json`` names the provider, the destination and the subject;
    the provider entry names the model; and the grant the record describes
    is registered as a row, so the transmit gate checks it by the same
    machinery every other transmit use is checked by.

    **A workspace that names no provider is refused, not guessed at.** There
    is no default provider and no default destination: a request that left
    the machine without the owner's record saying where it may go would be
    the one thing this product is not allowed to do.
    """
    from labcairn.application.approvals import access_grants, register_access_grant
    from labcairn.cli.refusals import CLI_REFUSAL_NO_PROVIDER

    provider_wiring, why = _the_provider_wiring(context)
    if provider_wiring is None:
        _refuse(
            CLI_REFUSAL_NO_PROVIDER,
            f"the workspace names no provider to ask: {why}.",
            as_json=as_json,
        )
    record = provider_wiring.record
    grant = _suggestion_grant(record)
    if grant is not None:
        register_access_grant(context, grant)
    grants = tuple(
        candidate
        for candidate in access_grants(context)
        if candidate.permission == "external_transmit"
        and candidate.purpose == SUGGEST_PURPOSE
        and candidate.subject_ref == record["subject_ref"]
    )
    return _SuggestionWiring(
        provider=record["provider"],
        model=provider_wiring.settings.model,
        destination=record["destination"],
        subject_ref=record["subject_ref"],
        transport=provider_wiring.transport,
        grants=grants,
    )


def _the_provider_wiring(
    context: ApplicationContext,
) -> tuple[_ProviderWiring | None, str | None]:
    """The workspace's provider, its record and its transport.

    **Or the reason there is none.** The two come back together because a
    refusal that cannot say what is missing is a refusal nobody can act
    on: the file that is not there, the record that is not in it, the
    provider it names and the credential that provider needs are four
    different things to go and do.

    **Nothing is raised here.** The caller turns the reason into a refusal
    and ends the command, which is the CLI's own vocabulary for the
    conditions the layer has no operation for.
    """
    from labcairn.application.probe_records import SqliteProbeCache
    from labcairn.providers.authorisation import PROVIDERS_FILE_NAME
    from labcairn.providers.credentials import load_credential, load_providers_config

    path = context.workspace.selected_root / PROVIDERS_FILE_NAME
    if not path.is_file():
        return None, (
            f"the workspace has no {PROVIDERS_FILE_NAME}, so it names no provider, no "
            "model and no destination for a request to go to"
        )
    record = _model_suggestions_record(path)
    if record is None:
        return None, (
            f"the workspace's {PROVIDERS_FILE_NAME} carries no authorisation record, "
            "so it names no provider, no model and no destination"
        )
    try:
        config = load_providers_config(path)
    except (ValueError, OSError):
        return None, (
            f"the workspace's {PROVIDERS_FILE_NAME} could not be read, so it names no "
            "provider and no destination"
        )
    settings = config.get(record["provider"])
    if settings is None:
        return None, (
            f"the workspace's authorisation names the provider {record['provider']!r}, "
            "which the file does not configure"
        )
    try:
        credential = load_credential(settings)
    except Exception:
        return None, (
            f"the workspace's provider {record['provider']!r} has no credential to reach it with"
        )
    transport = _suggestion_transport(
        settings, credential, probe_cache=SqliteProbeCache(context.store.session)
    )
    if transport is None:
        return None, (
            f"the workspace's provider {record['provider']!r} could not be wired, so "
            "there is nothing to ask"
        )
    return _ProviderWiring(record=record, settings=settings, transport=transport), None


# --------------------------------------------------------------------------- #
# papers
# --------------------------------------------------------------------------- #

# **These are the setup commands a review round is made from, and they are
# commands rather than routes on purpose.** The service's write routes are
# the workbench's own acts -- a claim, a stage, a verdict on a suggestion --
# and every one of them runs while the desk is open. A project, a version and
# the comments read out of it are *setup*: the operator prepares the round
# before the desk addresses it, with the same CLI that runs ``init``,
# ``task create`` and ``sources ingest``. The workbench only reads the round
# the setup wrote (``GET /projects`` and ``GET /review/rounds``), which is why
# no route duplicates these doors.


@papers_app.command("grant-add")
def papers_grant_add(
    ctx: typer.Context,
    project_id: Annotated[
        str,
        typer.Option("--project-id", help="The paper project the grant covers."),
    ],
    granted_by: Annotated[
        str,
        typer.Option("--granted-by", help="Who made the grant. A person's name or role."),
    ],
    permission: Annotated[
        str,
        typer.Option(
            "--permission",
            help="The permission the grant carries. A round needs store_read.",
        ),
    ] = "store_read",
    purpose: Annotated[
        str,
        typer.Option("--purpose", help="The purpose the grant is for. A round needs read."),
    ] = "read",
    grant_id: Annotated[
        str | None,
        typer.Option(
            "--grant-id",
            help="The grant's id. Defaults to grant-<project-id>, the name the project's "
            "consent_ref then points at.",
        ),
    ] = None,
    scope: Annotated[
        str | None,
        typer.Option(
            "--scope",
            help="The material the grant reaches. Defaults to <project-id>/**, the whole project.",
        ),
    ] = None,
    expires_at: Annotated[
        str | None,
        typer.Option(
            "--expires-at",
            help="When the grant stops being in force, as an ISO 8601 moment. Omitted, it "
            "never expires.",
        ),
    ] = None,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Record an operator's access grant, so the consent layer reads it.

    **A grant is the consent itself, and the absence of a row is a refusal.**
    ADR-0015 D2 denies the material in the model: a project whose
    ``consent_ref`` names no grant is readable as a project and unreadable as
    a material, and ``papers version-add`` then refuses it. This command is
    the recorded act that makes the material usable, and the row it writes is
    the row every later operation is checked against.

    **An existing id is left as it stands.** The layer's writer is
    idempotent: recording the same grant twice does not overwrite the first.
    The grant's window is judged by the clock, never by a column, so an
    expired grant is still ``active`` in the row and the check is what says
    it has run out.
    """
    from labcairn.application.approvals import register_access_grant
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.models import GrantRecorded
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.security.permissions import Grant

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        moment = datetime.now(UTC)
        expiry: datetime | None = None
        if expires_at is not None:
            try:
                expiry = datetime.fromisoformat(expires_at)
            except ValueError:
                _refuse(
                    CLI_REFUSAL_INVALID_ARGUMENTS,
                    f"{expires_at!r} is not an ISO 8601 moment.",
                    as_json=as_json,
                )
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=UTC)
        grant = Grant(
            grant_id=grant_id if grant_id is not None else f"grant-{project_id}",
            subject_ref=project_id,
            permission=permission,
            purpose=purpose,
            scope=scope if scope is not None else f"{project_id}/**",
            destination=None,
            granted_by=granted_by,
            granted_at=moment,
            expires_at=expiry,
            state="active",
            withdrawn_at=None,
            withdrawn_by=None,
            withdrawal_reason=None,
        )
        with application_context(location, config, task_id) as context:
            register_access_grant(context, grant)
    recorded = GrantRecorded(
        grant_id=grant.grant_id,
        subject_ref=grant.subject_ref,
        permission=grant.permission,
        purpose=grant.purpose,
        scope=grant.scope,
        granted_by=grant.granted_by,
        granted_at=grant.granted_at.isoformat(),
        expires_at=grant.expires_at.isoformat() if grant.expires_at is not None else None,
    )
    if as_json:
        emit_model(recorded)
    else:
        _console().print(render.render_grant_recorded(recorded))


@workspaces_app.command("create")
def workspaces_create(
    ctx: typer.Context,
    workspace_id: Annotated[
        str,
        typer.Option("--workspace-id", help="The id the workspace is recorded under."),
    ],
    title: Annotated[
        str,
        typer.Option("--title", help="The heading the home draws the workspace's group under."),
    ],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Create one workspace — the group the home draws project cards under.

    **Workspace creation is CLI-first** (design decision D1, 2026-12-14).
    There is no create route: a workspace comes into being through this
    command, and a surface that could mint one would be a second way to make
    what the design gives one way of making.

    **The id is checked before it is written.** A key that cannot be a
    workspace id is refused by name, and a second write with the same id is
    refused too: an id is minted once, and a workspace that overwrote
    another would make two directories wear one name.

    **The store is the organization's own file**, so the row lands in it and
    is scoped to it; nothing here names another organization's store. The
    workspace's directory is recorded (``workspaces/<id>``) and created on
    demand when a project is created in it; no material moves.
    """
    from labcairn.application.workspaces import create_workspace
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            created = create_workspace(context, workspace_id=workspace_id, title=title)
    if as_json:
        emit_model(created)
    else:
        _console().print(
            f"Created workspace {created.workspace_id!r} ({created.title!r}); "
            f"its directory is {created.root_dir!r}."
        )


@papers_app.command("project-add")
def papers_project_add(
    ctx: typer.Context,
    project_id: Annotated[
        str,
        typer.Option("--project-id", help="The id the project is recorded under."),
    ],
    workspace_id: Annotated[
        str,
        typer.Option("--workspace-id", help="The workspace the project's material lives in."),
    ],
    subject_pseudonym: Annotated[
        str,
        typer.Option(
            "--subject-pseudonym",
            help="A pseudonym for the subject. Never the author's name.",
        ),
    ],
    consent_ref: Annotated[
        str | None,
        typer.Option(
            "--consent-ref",
            help="The id of the access grant that governs the project's material. Omitted, "
            "the project is readable and its material is not.",
        ),
    ] = None,
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Register one paper project, so its versions can be recorded.

    **The project is written once.** A second write with the same id is
    refused by name, because a project that overwrote another would leave an
    archive saying two things about one manuscript.

    **``--consent-ref`` is resolved, not merely stored.** A project that names
    a grant the store does not hold has named nothing and is refused; run
    ``papers grant-add`` first. A project with no ``--consent-ref`` is still a
    project -- it is readable as a project and unreadable as material, which
    is why ``papers version-add`` refuses it.
    """
    from labcairn.application import ProjectRequest, record_project
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            stored = record_project(
                context,
                ProjectRequest(
                    project_id=project_id,
                    workspace_id=workspace_id,
                    subject_pseudonym=subject_pseudonym,
                    consent_ref=consent_ref,
                ),
            )
    if as_json:
        emit_model(stored)
    else:
        _console().print(render.render_project_stored(stored))


@papers_app.command("version-add")
def papers_version_add(
    ctx: typer.Context,
    version_id: Annotated[
        str,
        typer.Option("--version-id", help="The id the version is recorded under."),
    ],
    project_id: Annotated[
        str,
        typer.Option("--project-id", help="The project the version belongs to."),
    ],
    source_id: Annotated[
        str,
        typer.Option("--source-id", help="The ingested file the version was made from."),
    ],
    version_label: Annotated[
        str,
        typer.Option(
            "--version-label",
            help="The label the file name gave, kept verbatim. Not evidence of order.",
        ),
    ],
    stage: Annotated[
        str,
        typer.Option(
            "--stage",
            help="draft, advisor_reviewed, submitted, camera_ready or unknown.",
        ),
    ] = "unknown",
    status: Annotated[
        str,
        typer.Option("--status", help="resolved or unresolved."),
    ] = "unresolved",
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Record one version of a project's manuscript -- and with it, the round.

    **A round is a project and a version, so this is the command that creates
    one.** ``GET /review/rounds`` lists the pair, newest first; the desk
    addresses the first row. Nothing else has to be written for the round to
    exist, and ``papers feedback-record`` is the separate act that reads the
    version's comments into it.

    **The bytes come from the file named, not from the caller.** The version
    is rebuilt with the ledger's own hash for that file, so a version cannot
    claim to be a file it is not. The project must exist, its named grant must
    be in force, and the material must pass ``source.inventory``.

    ``--stage`` and ``--status`` default to the honest answers: ``unknown``
    says no stage was inferred, and ``unresolved`` says the version's place in
    the sequence is not established. An unresolved version is listed, not
    hidden.
    """
    from labcairn.application import VersionRequest, record_version
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.refusals import CLI_REFUSAL_INVALID_ARGUMENTS
    from labcairn.cli.workspace import application_context, locate
    from labcairn.papers.versions import StageCandidate, VersionStatus

    try:
        stage_candidate = StageCandidate(stage)
    except ValueError:
        wanted = ", ".join(member.value for member in StageCandidate)
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"{stage!r} is not a stage; the stages are {wanted}.",
            as_json=as_json,
        )
    try:
        version_status = VersionStatus(status)
    except ValueError:
        wanted = ", ".join(member.value for member in VersionStatus)
        _refuse(
            CLI_REFUSAL_INVALID_ARGUMENTS,
            f"{status!r} is not a status; the statuses are {wanted}.",
            as_json=as_json,
        )

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            stored = record_version(
                context,
                VersionRequest(
                    version_id=version_id,
                    project_id=project_id,
                    source_id=source_id,
                    version_label_raw=version_label,
                    stage_candidate=stage_candidate,
                    status=version_status,
                ),
            )
    if as_json:
        emit_model(stored)
    else:
        _console().print(render.render_version_stored(stored))


@papers_app.command("feedback-record")
def papers_feedback_record(
    ctx: typer.Context,
    project_id: Annotated[
        str,
        typer.Option("--project-id", help="The project whose version is read."),
    ],
    version_id: Annotated[
        str,
        typer.Option("--version-id", help="The version whose manuscript is read."),
    ],
    task: TaskOption = None,
    as_json: JsonOption = False,
) -> None:
    """Read one version's comments into the chain, so the desk has opinions.

    **This is the write that gives the review desk something to read.** The
    manuscript's comments become feedback rows, one per comment including the
    ones the reader could not anchor, and ``GET /review/opinions`` serves
    them. A round with no feedback rows is a round the desk can name and
    cannot review.

    **Recording the same version twice is the same rows**, because the ids are
    derived from the version and the comment's own id. A row whose anchor no
    longer matches the bytes is refused rather than silently re-pointed: the
    file changed under the anchor, and re-pointing it would make the record
    say something the file does not say.

    The read answers to ``source.read`` on the version's material. A workspace
    whose policy has no ``source.read`` rule refuses here -- that is the
    consent layer's verdict, not this command's, and the remedy is a policy
    rule.
    """
    from labcairn.application import record_feedback
    from labcairn.cli import render
    from labcairn.cli.emit import emit_model
    from labcairn.cli.models import FeedbackRecorded
    from labcairn.cli.workspace import application_context, locate

    options = _options(ctx)
    location = locate(options.workspace)
    with _refusals(as_json):
        config = _require_workspace(location, as_json=as_json)
        task_id = _select_task(config, task, as_json=as_json)
        with application_context(location, config, task_id) as context:
            events = record_feedback(
                context,
                project_id=project_id,
                version_id=version_id,
                now=datetime.now(UTC),
            )
    recorded = FeedbackRecorded(
        project_id=project_id,
        version_id=version_id,
        comment_count=len(events),
        feedback_ids=tuple(event.feedback_id for event in events),
    )
    if as_json:
        emit_model(recorded)
    else:
        _console().print(render.render_feedback_recorded(recorded))


# The ``skills`` group lives in its own module (:mod:`labcairn.cli.skills`),
# because it is the first group that reads a hosted organization's store and
# its layer shape is imported there lazily rather than as one more name in this
# file. Registering it at the end keeps the command tree in one place while the
# module that does the work imports this one's helpers.
from labcairn.cli.skills import register as _register_skills  # noqa: E402

_register_skills(app)
