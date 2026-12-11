"""The service-side model registry: many models, no secrets.

**Where this configuration lives.** The registry is a sibling file of the
workspace's ``providers.json``, named ``models.json``. That file is *not* in the
repository: the workspace lives outside the checkout, and the credential file a
registry entry names is outside it too. The file holds a ``model`` name, a
``base_url`` and the *name* of a credential source; it never holds a key, and
:meth:`RegistryModel.wire` is the only place that resolves a credential. The
read route renders :meth:`RegistryModel.public` instead, whose fields are the
ones the interface agreed on and nothing else.

**Why not reuse the provider entry as the registry.** A provider is a wire
dialect with one credential; a registry model is what a reader chooses, and two
models can share a dialect and differ in their endpoint, ceiling, availability
or display name. Reusing the provider entry would make ``display_name`` a
second spelling of the provider's key and leave no place for a model that is
listed but not available. The registry therefore names its own fields and
records a credential *source* the same way the provider settings do.

**Refusals are eager.** An unknown protocol, a duplicate id, a missing or
empty field, a malformed number, or an entry marked available whose credential
cannot be resolved is a rejected file, not a shorter list: serving a partial
registry would quietly hide a model the reader was told they could choose.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from labcairn.providers.credentials import (
    Protocol,
    ProviderSettings,
    _as_bool,
    _as_float,
    output_ceiling,
)

#: The registry file's name, in the same directory as ``providers.json``.
MODELS_FILE_NAME: Final = "models.json"

#: The protocols the interface's contract can name.
MODEL_PROTOCOLS: Final = tuple(protocol.value for protocol in Protocol)


class RegistryError(ValueError):
    """The registry file cannot be honoured, so it is not served."""


@dataclass(frozen=True, slots=True)
class RegistryModel:
    """One chooseable model, as the registry names it.

    ``credential_env`` / ``credential_file`` are source descriptions, never a
    key. ``model_id`` is the provider's own model name, distinct from ``id``,
    which is the registry's stable address for the reader's choice.
    """

    id: str
    display_name: str
    protocol: Protocol
    model_id: str
    base_url: str | None
    timeout_s: float
    max_output_tokens: int | None
    available: bool
    note: str | None
    credential_env: str | None
    credential_file: Path | None

    def settings(self) -> ProviderSettings:
        """The provider settings this model is sent under.

        The registry's fields are the model's own: two entries may share a
        dialect and differ in endpoint, ceiling or credential source. Turning
        one into the provider layer's own settings is where those differences
        become the wire call, rather than a name looked up elsewhere.
        """
        return ProviderSettings(
            protocol=self.protocol,
            model=self.model_id,
            base_url=self.base_url,
            credential_env=self.credential_env,
            credential_file=self.credential_file,
            timeout_s=self.timeout_s,
            max_output_tokens=self.max_output_tokens,
        )

    def public(self) -> dict[str, object]:
        """The wire fields, exactly as the interface's contract declares them.

        No base URL, no provider model name, no credential source. Those are
        the service's configuration; a reader needs the id to choose and the
        note to know why a model is not available.
        """
        return {
            "id": self.id,
            "display_name": self.display_name,
            "protocol": self.protocol.value,
            "available": self.available,
            "note": self.note,
        }


@dataclass(frozen=True, slots=True)
class ModelRegistry:
    """The ordered entries of one registry file."""

    models: tuple[RegistryModel, ...]

    def public(self) -> list[dict[str, object]]:
        return [model.public() for model in self.models]

    def get(self, model_id: str | None) -> RegistryModel | None:
        """The model a request's ``model_id`` names, or ``None``."""
        if model_id is None:
            return None
        return next((model for model in self.models if model.id == model_id), None)


def load_registry(path: Path) -> ModelRegistry:
    """Read and validate the registry file.

    ``path`` is passed rather than looked up here, so a test can supply a
    temporary file and no reader can accidentally pick up an operator's real
    configuration.
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RegistryError(f"model registry file {path} does not exist") from exc
    except json.JSONDecodeError as exc:
        raise RegistryError(f"model registry file {path} is not valid JSON: {exc.msg}") from exc
    if not isinstance(raw, Mapping):
        raise RegistryError(f'model registry file {path} must have a top-level "models" array')
    entries = raw.get("models")
    if not isinstance(entries, Sequence) or isinstance(entries, (str, bytes)):
        raise RegistryError(f'model registry file {path} must have a top-level "models" array')

    models: list[RegistryModel] = []
    seen: set[str] = set()
    for position, entry in enumerate(entries):
        model = _parse_model(entry, position)
        if model.id in seen:
            raise RegistryError(f"duplicate model id {model.id!r} in {path}")
        seen.add(model.id)
        models.append(model)
    return ModelRegistry(tuple(models))


def _parse_model(entry: object, position: int) -> RegistryModel:
    where = f"models[{position}]"
    if not isinstance(entry, Mapping):
        raise RegistryError(f"{where} must be an object")
    known = {
        "id",
        "display_name",
        "protocol",
        "model_id",
        "base_url",
        "timeout_s",
        "max_output_tokens",
        "available",
        "note",
        "credential_env",
        "credential_file",
    }
    unknown = sorted(set(entry) - known)
    if unknown:
        raise RegistryError(f"{where} has unknown key(s): {', '.join(unknown)}")
    missing = [key for key in ("id", "display_name", "protocol", "model_id") if key not in entry]
    if missing:
        raise RegistryError(f"{where} is missing required field(s): {', '.join(missing)}")

    identifier = _required_text(entry, "id", where)
    display_name = _required_text(entry, "display_name", where)
    model_id = _required_text(entry, "model_id", where)
    raw_protocol = entry["protocol"]
    try:
        protocol = Protocol(str(raw_protocol))
    except ValueError as exc:
        raise RegistryError(
            f"{where} has protocol {raw_protocol!r}, not one of {', '.join(MODEL_PROTOCOLS)}"
        ) from exc

    timeout_s = _as_float(entry.get("timeout_s", 60.0), 60.0)
    if timeout_s <= 0:
        raise RegistryError(f"{where} has a non-positive timeout_s: {timeout_s!r}")
    ceiling = output_ceiling(entry.get("max_output_tokens"))
    base_url = _optional_text(entry.get("base_url"))
    if protocol is Protocol.OPENAI_COMPATIBLE and not base_url:
        raise RegistryError(f"{where} is openai_compatible and must name a base_url")
    available = _as_bool(entry.get("available", False), False)
    note = _optional_text(entry.get("note"))
    if available and note == "unavailable":
        raise RegistryError(f"{where} is available but its note still says unavailable")
    credential_env = _optional_text(entry.get("credential_env"))
    raw_file = entry.get("credential_file")
    credential_file = Path(str(raw_file)) if isinstance(raw_file, str) and raw_file else None
    if available and not (credential_env or credential_file):
        raise RegistryError(f"{where} is available but names no credential source")

    return RegistryModel(
        id=identifier,
        display_name=display_name,
        protocol=protocol,
        model_id=model_id,
        base_url=base_url,
        timeout_s=timeout_s,
        max_output_tokens=ceiling,
        available=available,
        note=note,
        credential_env=credential_env,
        credential_file=credential_file,
    )


def _required_text(entry: Mapping[str, object], key: str, where: str) -> str:
    value = entry[key]
    if not isinstance(value, str) or not value.strip():
        raise RegistryError(f"{where}.{key} must be a non-empty string")
    return value.strip()


def _optional_text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None
