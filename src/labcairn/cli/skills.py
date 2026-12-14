"""The curation runbook's station 4, as commands: ``skills compare/verify/batch-check``.

**What this module is.** ``docs/plans/skill-curation-runbook-2026-12-14.md``
§12's O4 and O6, reached from the console script. O4 is *a read that compares a
``SkillDetail`` with a manifest and says which fields differ*; O6 is *a checker
that reads a batch record and refuses a missing id, a name or a count
mismatch*. The rules are
:mod:`labcairn.skill_library.compare`,
:mod:`labcairn.skill_library.manifest` and
:mod:`labcairn.skill_library.batch_record`'s; this module parses options, calls
them, and renders the answer.

**Why the commands live here and not in `commands.py`.** Every other command
is in :mod:`labcairn.cli.commands`, and this group is the first that reads a
skill out of a hosted organization's store. The command file is where the
CLI's own docstring says a layer import may not appear at module level, so
the module that needs the layer's shape is the one that imports it lazily —
and a separate module makes that lazy import local to the thing that needs
it rather than one more name in a five-thousand-line file. The command tree's
order is unaffected: this group is registered from ``commands.py``.

**A difference is the exit code.** ``EXIT_REFUSED`` is what a curator
scripting the station reads, so the comparison is a gate and not a report
somebody has to finish reading.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

if TYPE_CHECKING:
    from labcairn.application.context import ApplicationContext
    from labcairn.application.skill_library import SkillDetail

#: How many options every command of this group shares.
JsonOption = Annotated[
    bool,
    typer.Option("--json", help="Print the machine-readable form instead of a table."),
]
OrganizationOption = Annotated[
    str,
    typer.Option(
        "--organization",
        help="The organization whose store holds the skill. Required: a hosted deploy "
        "keeps one store per organization and the command will not guess which.",
    ),
]
HostedRootOption = Annotated[
    Path | None,
    typer.Option("--hosted-root", help="The deployment root; defaults to LABCAIRN_HOSTED_ROOT."),
]


def register(app: typer.Typer) -> None:
    """Attach this group's commands to the application.

    **Called by :mod:`labcairn.cli.commands` at import time**, so the command
    tree is the same tree whichever module a reader opens; the import of this
    module is the only cost, and it is a module of option declarations.
    """
    from labcairn.cli.commands import EXIT_REFUSED, _console, _refusals

    group = typer.Typer(
        help="Verify a curation batch — compare a Skill to its manifest, check its record.",
        no_args_is_help=True,
    )
    app.add_typer(group, name="skills")

    @group.command("compare")
    def compare(
        skill: Annotated[
            str, typer.Option("--skill", help="The skill id whose detail is compared.")
        ],
        manifest: Annotated[
            Path,
            typer.Option(
                "--manifest",
                help="The batch's import manifest. A comparison against the skill itself "
                "would always agree, so the manifest is written before the distillation "
                "and read from the file the batch keeps.",
            ),
        ],
        organization: OrganizationOption,
        hosted_root: HostedRootOption = None,
        as_json: JsonOption = False,
    ) -> None:
        """Compare one Skill detail to its manifest, and say which fields differ.

        **This is O4 of the curation runbook** (§12): the curator used to
        compare the detail's fields to the manifest by hand. The answer names
        every field that agrees and every field that differs, with both
        values and the count gap, so the batch record's "comparison of the
        two details" line can quote a measurement rather than a memory.

        **A difference is the exit code**, so the comparison is a gate.
        """
        from labcairn.cli import render
        from labcairn.cli.models import SkillComparisonReport, emit_model
        from labcairn.skill_library.compare import compare_skill_to_manifest
        from labcairn.skill_library.manifest import read_manifest

        with _refusals(as_json):
            expected = read_manifest(manifest)
            with _the_skill_store(organization, hosted_root, as_json=as_json) as context:
                detail = _the_skill_read(context, skill, organization)
            report = compare_skill_to_manifest(detail, expected)
        emitted = SkillComparisonReport(
            skill_id=detail.skill_id,
            organization_id=detail.organization_id,
            manifest=expected,
            report=report,
            agrees=report.agrees,
        )
        if as_json:
            emit_model(emitted)
        else:
            _console().print(render.render_comparison(emitted))
        if not report.agrees:
            raise typer.Exit(code=EXIT_REFUSED)

    @group.command("batch-check")
    def batch_check(
        record: Annotated[
            Path,
            typer.Option(
                "--record",
                help="The batch record under docs/acceptance/, written to the runbook's "
                "§Annex C template.",
            ),
        ],
        manifest: Annotated[
            Path | None,
            typer.Option(
                "--manifest",
                help="The batch's import manifest, when its counts should be compared "
                "with the record's.",
            ),
        ] = None,
        as_json: JsonOption = False,
    ) -> None:
        """Check a batch record's shape and arithmetic.

        **This is O6 of the curation runbook** (§12): the template said what a
        record should hold, and nothing refused a record that omitted the
        consent id or carried a name. The checker refuses a missing id, a
        Latin personal-name shape, and a count that disagrees with another
        count of the same fact — the record's own, or its manifest's.
        """
        from labcairn.cli.models import emit_model
        from labcairn.skill_library.batch_record import require_batch_record
        from labcairn.skill_library.manifest import read_manifest

        with _refusals(as_json):
            expected = read_manifest(manifest) if manifest is not None else None
            verdict = require_batch_record(_the_record_text(record), manifest=expected)
        if as_json:
            emit_model(verdict)
        else:
            _console().print(
                f"[bold]{verdict.batch_id}[/bold] — record holds: {verdict.sections} sections, "
                f"status {verdict.status}"
            )

    @group.command("verify")
    def verify(
        skill: Annotated[
            str, typer.Option("--skill", help="The skill id whose detail is compared.")
        ],
        manifest: Annotated[Path, typer.Option("--manifest", help="The batch's import manifest.")],
        record: Annotated[
            Path, typer.Option("--record", help="The batch record under docs/acceptance/.")
        ],
        organization: OrganizationOption,
        hosted_root: HostedRootOption = None,
        as_json: JsonOption = False,
    ) -> None:
        """The whole of station 4 as one report: the comparison, and the record's check.

        **The station's two machine-checkable parts in one answer.** §7.3
        asks the curator for one verdict with the numbers that support it,
        and the numbers are these two reads: the detail against the manifest,
        and the record against the template and the manifest. The verdict
        itself stays the curator's words — no score is invented here.
        """
        from labcairn.cli import render
        from labcairn.cli.models import SkillVerificationReport, emit_model
        from labcairn.skill_library.batch_record import check_batch_record
        from labcairn.skill_library.compare import compare_skill_to_manifest
        from labcairn.skill_library.manifest import read_manifest

        with _refusals(as_json):
            expected = read_manifest(manifest)
            with _the_skill_store(organization, hosted_root, as_json=as_json) as context:
                detail = _the_skill_read(context, skill, organization)
            report = compare_skill_to_manifest(detail, expected)
            verdict = check_batch_record(_the_record_text(record), manifest=expected)
        emitted = SkillVerificationReport(
            skill_id=detail.skill_id,
            organization_id=detail.organization_id,
            manifest=expected,
            comparison=report,
            record=verdict,
            holds=report.agrees and verdict.holds,
        )
        if as_json:
            emit_model(emitted)
        else:
            _console().print(render.render_comparison(emitted))
            _console().print(
                f"Record {verdict.batch_id}: "
                + ("holds" if verdict.holds else f"{len(verdict.findings)} finding(s)")
            )
            for finding in verdict.findings:
                _console().print(f"  [{finding.reason}] {finding.message}")
        if not emitted.holds:
            raise typer.Exit(code=EXIT_REFUSED)


@contextmanager
def _the_skill_store(
    organization: str, hosted_root: Path | None, *, as_json: bool
) -> Iterator[ApplicationContext]:
    """The hosted organization's store, opened the way a request opens it.

    **The organization is named, and there is no default.** A hosted deploy
    keeps one store per organization, and a command that guessed would be
    reading a library nobody asked for. The workspace, the policy and the task
    selection come from the same helpers a request uses
    (:mod:`labcairn.api.request_context`), so the command's read is the
    request's read.
    """
    from labcairn.application.context import ApplicationContext, approval_ledger_for
    from labcairn.hosted.policy import hosted_policy, write_hosted_policy
    from labcairn.hosted.stores import HostedStores

    root = hosted_root
    if root is None:
        configured = os.environ.get("LABCAIRN_HOSTED_ROOT", "").strip()
        if not configured:
            _refuse_hosted_root(as_json)
            raise AssertionError("unreachable")  # the refusal exits
        root = Path(configured)
    stores = HostedStores(root)
    forked = stores.store(organization)
    try:
        workspace_root = stores.workspace_root(organization)
        write_hosted_policy(workspace_root)
        task_id = stores.current_task(organization, forked)
        yield ApplicationContext(
            workspace=stores.workspace(organization, task_id),
            store=forked,
            policy=hosted_policy(workspace_root),
            ledger=approval_ledger_for(forked),
        )
    finally:
        forked.session.close()


def _refuse_hosted_root(as_json: bool) -> None:
    from labcairn.cli.commands import _refuse

    _refuse(
        "hosted_root_required",
        "LABCAIRN_HOSTED_ROOT is not configured, and the organization's store lives "
        "beneath the deployment root.",
        as_json=as_json,
    )


def _the_skill_read(context: ApplicationContext, skill_id: str, organization: str) -> SkillDetail:
    from labcairn.application.skill_library import read_skill

    return read_skill(context, skill_id=skill_id, organization_id=organization)


def _the_record_text(path: Path) -> str:
    """The record's bytes, or the library's refusal naming the file."""
    from labcairn.application.refusal import skill_refused
    from labcairn.skill_library.refusals import SkillRefusal

    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise skill_refused(
            SkillRefusal.SKILL_BATCH_RECORD_INVALID,
            f"the batch record at {path} could not be read: {error.strerror or error}.",
        ) from error


__all__ = ["register"]
