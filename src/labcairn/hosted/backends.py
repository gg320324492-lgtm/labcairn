"""Request-scoped hosted backends.

The local service can close over its startup context. A hosted service cannot:
a stage or model backend built over that context would write the deployment's
bootstrap store instead of the caller's organization. The host therefore
supplies factories, and every hosted call rebuilds its backend over the
request's already-resolved tenant context.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from labcairn.application.context import ApplicationContext
from labcairn.application.conversation_reply import ConversationReplyBackend
from labcairn.application.extraction import ClaimExtractionBackend
from labcairn.application.model_suggestions import ModelSuggestionBackend
from labcairn.application.roles_run import RoleRunBackend
from labcairn.application.stages import StageWork


@dataclass(frozen=True, slots=True)
class HostedBackendFactories:
    """The host's backend builders, each given the request's tenant context."""

    stage_work: Callable[[ApplicationContext], StageWork]
    model_suggestions: Callable[[ApplicationContext], ModelSuggestionBackend | None]
    role_runs: Callable[[ApplicationContext], RoleRunBackend | None]
    claim_extraction: Callable[[ApplicationContext], ClaimExtractionBackend | None]
    conversation_reply: Callable[[ApplicationContext], ConversationReplyBackend | None]


__all__ = ["HostedBackendFactories"]
