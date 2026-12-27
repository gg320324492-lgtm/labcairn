"""The audit record one deliverables export carries.

**Why this is a module of its own.** The API's wire model imports the record,
and the review layer builds it. Keeping it in the review module made the wire
import the review layer's manuscript and binding stack; the record is only a
``Result`` with ids, counts and digests, so it lives where both sides can
reach it without importing the review layer.
"""

from __future__ import annotations

from pydantic import Field

from labcairn.application.models import Result

__all__ = ["ExportAuditRecord"]


class ExportAuditRecord(Result):
    """What produced one export: the manifest, the model, and the approvals.

    **The record is read from what the workspace already holds.** The
    manifest's id and digest are the dossier's own; the model, mode, counts
    and approval id come from the newest suggestion run for the round; the
    provider and prompt digest come from the newest ``model_exchanged``
    event. A field the workspace has no record of is ``None`` rather than a
    guess, so an export with no model call says so instead of inventing one.
    """

    manifest_artifact_id: str
    manifest_sha256: str
    project_id: str
    input_version_id: str
    output_version_id: str
    model_id: str | None = None
    provider: str | None = None
    parameters: dict[str, object] = Field(default_factory=dict)
    prompt_digest: str | None = None
    approval_id: str | None = None
    run_id: str | None = None
