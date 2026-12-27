"""Printing a model's machine-readable form.

Kept apart from :mod:`labcairn.cli.models` so a command that prints the
layer's own model does not import the CLI model catalogue and the
skill-library models behind it.
"""

from __future__ import annotations

from types import GenericAlias
from typing import Any

import typer
from pydantic import BaseModel, TypeAdapter


def emit_model(model: BaseModel) -> None:
    """Print a model's machine-readable form.

    The model's own serialization, byte for byte. Not a re-encoding of a
    rendered string, and not a hand-written dict: pydantic's output is what
    the API will serve, and matching it is the point.
    """
    typer.echo(model.model_dump_json())


def emit_models(models: tuple[BaseModel, ...], element: type[BaseModel]) -> None:
    """Print an array of models, as the layer's models serialise them.

    The adapter is pydantic's, so an array of the layer's models is spelled
    the way pydantic spells it rather than the way a JSON library would.

    **The element type is named, and it has to be.** A pydantic adapter
    built for :class:`~pydantic.BaseModel` serialises a subclass through the
    *base* schema, which has no fields: ``TypeAdapter(tuple[BaseModel, ...])``
    turns every model into ``{}``. That is not a hypothetical — it is what
    this function did, and an empty listing could not tell. The adapter is
    therefore built for the concrete model, and the caller says which.

    The array type is assembled with :class:`types.GenericAlias` rather than
    written as ``tuple[element, ...]``, because the element is a value and a
    subscript is a type expression; the two produce the same object, and only
    one of them is something a type checker can read.
    """
    array_type: Any = GenericAlias(tuple, (element, Ellipsis))
    adapter: TypeAdapter[Any] = TypeAdapter(array_type)
    typer.echo(adapter.dump_json(models).decode("utf-8"))


__all__ = ["emit_model", "emit_models"]
