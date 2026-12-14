"""Lightweight hosted refusals shared by the CLI and the service."""

from __future__ import annotations


class HostedStoreError(RuntimeError):
    """A tenant store could not be resolved safely."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


class AdoptionRefusedError(RuntimeError):
    """The workspace cannot be adopted without losing or overwriting data."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


class BatchIngestionRefusedError(RuntimeError):
    """A curation batch cannot enter an organization's store as it stands.

    Raised before anything is written where the batch's own shape is the
    reason (a material outside its root, a copy whose bytes moved, a name the
    roster does not name), so a refused batch leaves no half import.
    """

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


__all__ = ["AdoptionRefusedError", "BatchIngestionRefusedError", "HostedStoreError"]
