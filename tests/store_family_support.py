"""What to do with a store's file family after a writer was hard-killed.

**Not a test module.** It defines no ``test_*`` functions.

**The rule this module carries.** A store's file family is one unit. In WAL
mode a committed transaction lives in the ``-wal`` until a checkpoint, so the
``-wal`` holds the store's committed rows and -- before a checkpoint -- its
schema as well. The rule is in
``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``.

Two consequences, and the second is the one that is easy to get wrong:

* **The ``-shm`` may be discarded.** It is the shared-memory index of the
  ``-wal``: a cache, holding no committed rows of its own, and the file whose
  stale mapping is the hazard when a writer was killed on Windows -- the
  kernel has not finished tearing the dead process's section objects down, and
  the next connection's ``PRAGMA journal_mode=WAL`` can hit ``disk I/O error``
  on a ``-shm`` that is still mapped.
* **The ``-wal`` may not.** Deleting it loses the committed rows, and on a
  store whose schema was created after the last checkpoint it loses the
  **table** as well: measured on 2026-11-29, the next connection read
  ``no such table: t`` from a store whose writer had committed and then been
  killed.

So the remedy is :func:`discard_shared_memory_file`, and it discards the
``-shm`` **alone**.
"""

from __future__ import annotations

import time
from pathlib import Path

#: How many times the removal is attempted. The kernel may hold a file for a
#: moment after the process that had it mapped is reaped, so the removal is
#: retried -- and the loop is bounded, because a test that hangs here is
#: failing for a reason outside the thing under test.
REMOVAL_ATTEMPTS = 20

#: How long the loop waits between attempts.
REMOVAL_INTERVAL_SECONDS = 0.05


def discard_shared_memory_file(db_path: Path) -> None:
    """Remove the ``-shm`` left behind by a writer that was hard-killed.

    **The ``-wal`` stays.** See this module's docstring: the ``-wal`` is the
    store's committed data.

    Giving up quietly would reintroduce the flake the remedy exists to
    remove; giving up loudly would fail a test for a reason outside the thing
    under test. So the loop is bounded and the last attempt is allowed to
    leave the file.
    """
    sidecar = db_path.with_name(db_path.name + "-shm")
    for _ in range(REMOVAL_ATTEMPTS):
        try:
            sidecar.unlink(missing_ok=True)
            return
        except PermissionError:  # pragma: no cover - Windows teardown
            time.sleep(REMOVAL_INTERVAL_SECONDS)
