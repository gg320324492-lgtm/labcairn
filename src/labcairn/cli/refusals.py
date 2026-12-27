"""The CLI's own refusal vocabulary and its one rendering.

Kept apart from :mod:`labcairn.cli.models` so a command that only refuses or
prints a refusal does not import the CLI model catalogue and the skill-library
models behind it.
"""

from __future__ import annotations

import json
from typing import Any

import typer

#: The JSON style every machine-readable form uses.
#:
#: Compact separators and no ASCII escaping, so the bytes are the same ones
#: pydantic's own ``model_dump_json`` produces for the layer's models. A
#: command that switched styles would break the property the whole scheme
#: rests on: that the CLI's output and the API's response are one
#: serialization.
_JSON_SEPARATORS = (",", ":")

#: The reasons the CLI itself refuses with.
#:
#: The layer has its own vocabulary, and a refusal it produces is rendered
#: from :meth:`labcairn.application.ApplicationRefusedError.to_payload` without
#: being renamed. These are for the conditions the layer has no operation for:
#: a workspace that is not there, a workspace that is already one, a task the
#: operator did not name, an argument the CLI will not act on, a workspace the
#: CLI cannot use, and a workspace that names no provider to ask. The shape is
#: the same two fields, so a caller reads one refusal format whichever surface
#: produced it.
CLI_REFUSAL_INVALID_ARGUMENTS = "invalid_arguments"
CLI_REFUSAL_NO_PROVIDER = "no_provider"
CLI_REFUSAL_NO_TASK_SELECTED = "task_not_selected"
CLI_REFUSAL_WORKSPACE_EXISTS = "workspace_exists"
CLI_REFUSAL_WORKSPACE_MIGRATION_FAILED = "workspace_migration_failed"
CLI_REFUSAL_WORKSPACE_NOT_INITIALISED = "workspace_not_initialised"
CLI_REFUSAL_WORKSPACE_UNUSABLE = "workspace_unusable"
#: The supplied material could not all be read.
#:
#: The layer's ingestion reports a file it could not read as a **fact** rather
#: than as a refusal, because one unreadable file should not stop the rest of
#: a workspace being inventoried — and ``sources ingest`` has a model with a
#: field for it. A command whose model has nowhere to put that fact has to
#: refuse instead, and ``task create`` prints the Task, which has no field
#: for a file that could not be read: a task that quietly holds less than the
#: material it was given is a task nobody can check a claim against.
CLI_REFUSAL_MATERIAL_INCOMPLETE = "material_incomplete"


def dumps(value: Any) -> str:
    """A value as the CLI's JSON.

    Used for the shapes pydantic does not model — a refusal payload, which is
    the layer's own two-field mapping.
    """
    return json.dumps(value, ensure_ascii=False, separators=_JSON_SEPARATORS)


def emit_refusal(reason: str, message: str, *, as_json: bool) -> None:
    """Print a refusal, and say what was refused.

    The machine-readable form is the two fields the layer uses, so a script
    reads one refusal format whichever surface produced it. The human form
    goes to stderr, because a refusal on stdout would be indistinguishable
    from a result to a script that forgot to check the exit code.
    """
    if as_json:
        typer.echo(dumps({"reason": reason, "message": message}))
        return
    from rich.console import Console

    Console(stderr=True).print(f"[bold red]refused[/bold red] ({reason}): {message}")


__all__ = [
    "CLI_REFUSAL_INVALID_ARGUMENTS",
    "CLI_REFUSAL_MATERIAL_INCOMPLETE",
    "CLI_REFUSAL_NO_PROVIDER",
    "CLI_REFUSAL_NO_TASK_SELECTED",
    "CLI_REFUSAL_WORKSPACE_EXISTS",
    "CLI_REFUSAL_WORKSPACE_MIGRATION_FAILED",
    "CLI_REFUSAL_WORKSPACE_NOT_INITIALISED",
    "CLI_REFUSAL_WORKSPACE_UNUSABLE",
    "dumps",
    "emit_refusal",
]
