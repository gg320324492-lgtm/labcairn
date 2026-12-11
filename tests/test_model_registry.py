"""The service-side model registry: its parsing, its refusals and its wire.

The witnesses here are about the registry's own properties. A missing field,
an unknown protocol, a duplicate id or an entry that claims availability it
cannot honour must reject the file; a valid entry must answer the interface
with exactly the five agreed fields and no configuration beside them.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from labcairn.providers.credentials import Protocol
from labcairn.providers.registry import MODELS_FILE_NAME, RegistryError, load_registry

pytestmark = pytest.mark.unit


def _write(directory: Path, models: object) -> Path:
    path = directory / MODELS_FILE_NAME
    path.write_text(json.dumps({"models": models}), encoding="utf-8")
    return path


def _entry(**changes: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "id": "minimax-flash",
        "display_name": "MiniMax M3.1 Flash",
        "protocol": "anthropic",
        "model_id": "MiniMax-M3.1-Flash",
        "base_url": "https://example.invalid/anthropic",
        "timeout_s": 60,
        "max_output_tokens": 6089,
        "available": True,
        "note": None,
        "credential_file": "secrets/example.txt",
    }
    entry.update(changes)
    return entry


def test_a_valid_registry_parses_the_shape_and_hides_its_configuration(tmp_path: Path) -> None:
    registry = load_registry(_write(tmp_path, [_entry()]))
    assert len(registry.models) == 1
    model = registry.models[0]
    assert model.protocol is Protocol.ANTHROPIC
    assert model.model_id == "MiniMax-M3.1-Flash"
    assert registry.get("minimax-flash") is model
    assert registry.get("other") is None
    assert registry.get(None) is None
    wire = registry.public()
    assert wire == [
        {
            "id": "minimax-flash",
            "display_name": "MiniMax M3.1 Flash",
            "protocol": "anthropic",
            "available": True,
            "note": None,
        }
    ]
    rendered = json.dumps(wire)
    assert "base_url" not in rendered
    assert "credential" not in rendered
    assert "MiniMax-M3.1-Flash" not in rendered


def test_several_models_and_protocols_share_one_registry(tmp_path: Path) -> None:
    second = _entry(
        id="another",
        display_name="Another",
        protocol="openai_compatible",
        model_id="other-model",
        base_url="https://example.invalid/v1",
        available=False,
        note="awaiting an endpoint",
    )
    registry = load_registry(_write(tmp_path, [_entry(), second]))
    assert [model.id for model in registry.models] == ["minimax-flash", "another"]
    assert registry.models[1].protocol is Protocol.OPENAI_COMPATIBLE
    assert registry.models[1].available is False


def test_an_unknown_protocol_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="protocol"):
        load_registry(_write(tmp_path, [_entry(protocol="gemini")]))


def test_a_duplicate_id_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="duplicate model id"):
        load_registry(_write(tmp_path, [_entry(), _entry(display_name="A second name")]))


@pytest.mark.parametrize("field", ["id", "display_name", "protocol", "model_id"])
def test_a_missing_field_is_refused(tmp_path: Path, field: str) -> None:
    entry = _entry()
    del entry[field]
    with pytest.raises(RegistryError, match="missing required field"):
        load_registry(_write(tmp_path, [entry]))


@pytest.mark.parametrize("field", ["id", "display_name", "model_id"])
def test_an_empty_field_is_refused(tmp_path: Path, field: str) -> None:
    with pytest.raises(RegistryError, match="non-empty string"):
        load_registry(_write(tmp_path, [_entry(**{field: "  "})]))


def test_an_available_model_without_a_credential_source_is_refused(tmp_path: Path) -> None:
    entry = _entry()
    del entry["credential_file"]
    with pytest.raises(RegistryError, match="credential source"):
        load_registry(_write(tmp_path, [entry]))


def test_an_available_model_whose_note_says_unavailable_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="note still says unavailable"):
        load_registry(_write(tmp_path, [_entry(note="unavailable")]))


def test_an_openai_compatible_model_without_a_base_url_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="base_url"):
        load_registry(_write(tmp_path, [_entry(protocol="openai_compatible", base_url=None)]))


def test_a_non_positive_timeout_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="timeout_s"):
        load_registry(_write(tmp_path, [_entry(timeout_s=0)]))


def test_an_unknown_key_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="unknown key"):
        load_registry(_write(tmp_path, [_entry(api_key="a secret must never be here")]))


def test_a_missing_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="does not exist"):
        load_registry(tmp_path / MODELS_FILE_NAME)


def test_malformed_json_is_refused(tmp_path: Path) -> None:
    path = tmp_path / MODELS_FILE_NAME
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(RegistryError, match="not valid JSON"):
        load_registry(path)
