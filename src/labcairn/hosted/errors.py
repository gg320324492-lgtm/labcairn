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


__all__ = ["AdoptionRefusedError", "HostedStoreError"]
