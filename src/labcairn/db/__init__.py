"""The task store: SQLite as the application-owned authority for Task state.

Phase 1 of LC-P1-05. What this package is responsible for:

* the eight tables (task, run, stage, event, operation, approval, checkpoint,
  artifact) and the migrations that create them,
* a per-Task gapless event sequence that is **not** the rowid,
* the transaction boundary that couples events to the state rows they describe,
* stable Task identity across a restart.

What it deliberately is not: a crash-recovery mechanism. Reconciling an
interrupted side effect, resuming from a checkpoint and deciding whether a model
call happened are LC-P1-06, and the pieces it needs — ``checkpoints``,
``operation_uncertain``, ``through_seq`` — are present here as storage but no
logic reads them back yet.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from labcairn.db.base import Base
    from labcairn.db.ledger import (
        DEFAULT_LEDGER_ID,
        SqliteArtifactLedgerStore,
    )
    from labcairn.db.models import (
        LOCAL_USER_ID,
        ApprovalRow,
        ArtifactRow,
        CheckpointRow,
        EventRow,
        OperationRow,
        RunRow,
        StageRow,
        TaskRow,
    )
    from labcairn.db.repository import (
        StoredApprovalLedger,
        StoreError,
        TaskStore,
        UnitOfWork,
        UnknownTaskError,
        count_events,
        events_after,
        last_seq,
        select_events,
    )
    from labcairn.db.session import (
        create_db_engine,
        create_session_factory,
        session_scope,
    )

#: Every name this package exports, and the module that owns it.
#: The store is a lazy index so a read does not import the ledger or the
#: session factory it never uses.
_EXPORTS: dict[str, str] = {
    "ApprovalRow": "labcairn.db.models",
    "ArtifactRow": "labcairn.db.models",
    "Base": "labcairn.db.base",
    "CheckpointRow": "labcairn.db.models",
    "DEFAULT_LEDGER_ID": "labcairn.db.ledger",
    "EventRow": "labcairn.db.models",
    "LOCAL_USER_ID": "labcairn.db.models",
    "OperationRow": "labcairn.db.models",
    "RunRow": "labcairn.db.models",
    "SqliteArtifactLedgerStore": "labcairn.db.ledger",
    "StageRow": "labcairn.db.models",
    "StoreError": "labcairn.db.repository",
    "StoredApprovalLedger": "labcairn.db.repository",
    "TaskRow": "labcairn.db.models",
    "TaskStore": "labcairn.db.repository",
    "UnitOfWork": "labcairn.db.repository",
    "UnknownTaskError": "labcairn.db.repository",
    "count_events": "labcairn.db.repository",
    "create_db_engine": "labcairn.db.session",
    "create_session_factory": "labcairn.db.session",
    "events_after": "labcairn.db.repository",
    "last_seq": "labcairn.db.repository",
    "select_events": "labcairn.db.repository",
    "session_scope": "labcairn.db.session",
}

__all__ = [
    "DEFAULT_LEDGER_ID",
    "LOCAL_USER_ID",
    "ApprovalRow",
    "ArtifactRow",
    "Base",
    "CheckpointRow",
    "EventRow",
    "OperationRow",
    "RunRow",
    "SqliteArtifactLedgerStore",
    "StageRow",
    "StoreError",
    "StoredApprovalLedger",
    "TaskRow",
    "TaskStore",
    "UnitOfWork",
    "UnknownTaskError",
    "count_events",
    "create_db_engine",
    "create_session_factory",
    "events_after",
    "last_seq",
    "select_events",
    "session_scope",
]


def __getattr__(name: str) -> Any:
    """Resolve one exported name from the module that owns it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(module_name)
    value = getattr(module, name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """The exported names and the loaded globals, so ``dir()`` is not a lie."""
    return sorted(set(globals()) | set(__all__))
