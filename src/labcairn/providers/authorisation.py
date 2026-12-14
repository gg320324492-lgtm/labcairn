"""The workspace's real-model authorisation records, as one reader.

**One reader, two surfaces.** The CLI reads this record to wire the real-model
suggestion backend, and the API serves it to the workbench so the desk can
offer the real mode only when the workspace authorised one. Two readers would
be two spellings of what "authorised" means, and the surface that disagreed
would be the one a person trusted while the other refused the run.

**One record per feature, under its own key.** ``providers.json`` holds an
authorisation record for the suggestion loop (``model_suggestions``) and one
for hosted claim extraction (``claim_extraction``). The two carry the same
fields and the same rules — the record *is* the owner's grant, and a feature
asks only for what it needs — so they share :func:`_read_record` and differ
in the key they are filed under. A second reader would be a second spelling
of "authorised"; a second *key* is one authorisation per feature, because the
owner authorises a destination and a purpose, not a workspace.

**The record carries no secret.** The credential stays in the provider entry's
``credential_env`` / ``credential_file`` sources, never beside the
authorisation it is spent under. The fields here are the owner's answers —
which provider, which destination, whose material, who granted it and when —
and :func:`read_authorisation_record` returns only those.

**Every refusal resolves to ``None``.** A file that is not there, one that is
not JSON, a record that is not a mapping, an unknown field, a required field
left empty or still ``TBD by owner``, or a timestamp that will not parse: all
of them authorise nothing. The refusals are silent by design — the record's
own fill state is the operator's to check, and a service that logged one line
per missing field would turn every unauthorised start-up into a warning about
the one feature the record does not cover.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from labcairn.security.permissions import Grant

#: The file a workspace's model providers are configured in.
#:
#: The product's own format — :func:`labcairn.providers.credentials.
#: load_providers_config` reads it — so neither the CLI nor the API invents a
#: second one.
PROVIDERS_FILE_NAME = "providers.json"

#: The key of the real-model suggestion authorisation record, at the top
#: level of ``providers.json``.
#:
#: The record is the owner's answer to the fields
#: ``docs/plans/LC-P4-PILOT-model-authorisation-draft.md`` lays out — which
#: provider, which destination, whose project, who granted it and when. The
#: credential itself is **not** here: it stays in the provider entry's
#: ``credential_env`` / ``credential_file`` sources, so no secret sits beside
#: the authorisation it is spent under.
MODEL_SUGGESTIONS_KEY = "model_suggestions"

#: The key of the hosted claim-extraction authorisation record, at the top
#: level of ``providers.json``.
#:
#: Same fields, same rules, different feature: the owner authorises *a
#: provider, a destination, a project and a window* for claim extraction
#: separately from the suggestion loop, because the two send different
#: material to different places under different purposes. A hosted service
#: that finds no record under this key refuses every extraction with
#: ``claim_extraction_no_provider`` and writes nothing.
CLAIM_EXTRACTION_KEY = "claim_extraction"

#: The field value that means "the owner has not answered yet". An
#: authorisation record still carrying it is a draft, and a draft authorises
#: nothing: the service starts, and a real run is refused for want of a
#: provider rather than sent under an unfilled field.
TBD_BY_OWNER = "TBD by owner"

#: The fields an authorisation record may carry. **Closed**: an unknown field
#: is refused rather than ignored, on the same standard
#: ``ProviderSettings.from_mapping`` applies — a misspelled field is a field
#: that silently does not apply.
MODEL_SUGGESTIONS_FIELDS: Final[frozenset[str]] = frozenset(
    {
        "provider",
        "destination",
        "subject_ref",
        "granted_by",
        "granted_at",
        "expires_at",
        "scope",
        "grant_id",
    }
)

#: The fields that must hold a filled, non-placeholder value. The rest are
#: optional refinements (``expires_at``, ``scope``, ``grant_id``); an
#: absent optional field is narrowed to the value recorded here.
MODEL_SUGGESTIONS_REQUIRED: Final[tuple[str, ...]] = (
    "provider",
    "destination",
    "subject_ref",
    "granted_by",
    "granted_at",
)


def read_authorisation_record(path: Path) -> Mapping[str, str] | None:
    """The suggestion loop's authorisation record, or ``None``.

    A record that is not a mapping, that carries an unknown field, that
    leaves a required field empty or placeholder, or whose ``granted_at``
    is not a timestamp, authorises nothing.
    """
    return _read_record(
        path,
        key=MODEL_SUGGESTIONS_KEY,
        allowed=MODEL_SUGGESTIONS_FIELDS,
        required=MODEL_SUGGESTIONS_REQUIRED,
    )


def read_claim_extraction_record(path: Path) -> Mapping[str, str] | None:
    """The claim-extraction authorisation record, or ``None``.

    The same fields and the same rules as the suggestion loop's record; the
    only difference is the key it lives under. A hosted extraction with no
    filled record here has no provider, and the route says so with
    ``claim_extraction_no_provider`` rather than asking a model nobody
    authorised.
    """
    return _read_record(
        path,
        key=CLAIM_EXTRACTION_KEY,
        allowed=MODEL_SUGGESTIONS_FIELDS,
        required=MODEL_SUGGESTIONS_REQUIRED,
    )


def transmit_grant(record: Mapping[str, str], *, grant_id_prefix: str) -> Grant | None:
    """The transmit grant an authorisation record describes, as a value.

    **The record is the owner's grant**: it names the subject, the scope, the
    destination and the window. Building the :class:`Grant` here and writing
    the row is what makes the record checkable by the same machinery every
    other transmit use is checked by — a feature does not get a parallel
    permission path. ``grant_id_prefix`` distinguishes the rows two features
    write for the same subject; the record's own ``grant_id`` wins when it
    carries one.

    A timestamp that will not parse yields ``None``: a window that cannot be
    read is not a window, and the grant is not built. The reader has already
    refused such a record, so this is the second line rather than the first.
    """
    from datetime import UTC

    from labcairn.security.permissions import Grant

    try:
        granted_at = datetime.fromisoformat(record["granted_at"])
        if granted_at.tzinfo is None:
            granted_at = granted_at.replace(tzinfo=UTC)
        expires_at: datetime | None = None
        if "expires_at" in record:
            expires_at = datetime.fromisoformat(record["expires_at"])
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=UTC)
    except ValueError:
        return None
    return Grant(
        grant_id=record.get("grant_id", f"{grant_id_prefix}-{record['subject_ref']}"),
        subject_ref=record["subject_ref"],
        permission="external_transmit",
        purpose="transmit",
        scope=record.get("scope", f"{record['subject_ref']}/**"),
        destination=record["destination"],
        granted_by=record["granted_by"],
        granted_at=granted_at,
        expires_at=expires_at,
        state="active",
        withdrawn_at=None,
        withdrawn_by=None,
        withdrawal_reason=None,
    )


def _read_record(
    path: Path,
    *,
    key: str,
    allowed: frozenset[str],
    required: tuple[str, ...],
) -> Mapping[str, str] | None:
    """One record under *key*, or ``None`` when it does not authorise."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(raw, Mapping):
        return None
    record = raw.get(key)
    if not isinstance(record, Mapping):
        return None

    fields = set(record)
    if not fields <= set(allowed):
        return None
    values: dict[str, str] = {}
    for field in allowed:
        value = record.get(field)
        if value is None:
            if field in required:
                return None
            continue
        if not isinstance(value, str) or not value.strip():
            return None
        if value.strip() == TBD_BY_OWNER:
            return None
        values[field] = value.strip()

    try:
        datetime.fromisoformat(values["granted_at"])
    except (KeyError, ValueError):
        return None
    if "expires_at" in values:
        try:
            datetime.fromisoformat(values["expires_at"])
        except ValueError:
            return None
    return values


__all__ = [
    "CLAIM_EXTRACTION_KEY",
    "MODEL_SUGGESTIONS_FIELDS",
    "MODEL_SUGGESTIONS_KEY",
    "MODEL_SUGGESTIONS_REQUIRED",
    "PROVIDERS_FILE_NAME",
    "TBD_BY_OWNER",
    "read_authorisation_record",
    "read_claim_extraction_record",
    "transmit_grant",
]
