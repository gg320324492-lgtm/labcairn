# LC-P4-PILOT — the migration ran, and the purge request is ready to send

**Ticket:** the owner decided on 2026-12-01 to publish the rewritten
history, to send the host purge request, and to migrate the pilot's own
workspace. **This record is the first two of those and the readiness of
the third.**

**Date:** 2026-12-01.
**Tree:** the branch the batch was merged into, before the pull request
landed.
**Status:** local evidence, and one action that belongs to the owner.

---

## 1. The pilot's store was migrated

**The store is at `0035`, at head, with its journal mode and its events
intact.** The operation is `docs/acceptance/LC-P4-PILOT-the-execution-checklist-2026-11-30.md`
§2.2 — the tree's own `upgrade_to_head`, not a script — and the judgement
is that checklist's §3 command, whose exit code is the judgement.

### Before

| what | reading | worth |
| --- | --- | --- |
| the store's revision | `0034` | the work was not done at all |
| the journal mode | `wal` | the store's own property, read by a connection that does not write |
| the material | `E:\labcairn-local\pilot-ws\materials` present | what the workspace looked like, before |
| the backup | did not exist | the undo had not been made yet |

### The backup, made before it was needed

```
E:\labcairn-local\pilot-ws\labcairn.db.backup.before-0035-20261130
```

**96,612,352 bytes, and the same sha256 as the store it was copied from** —
the copy is byte for byte the store ✓. It is the cheapest undo, and it was
made **before** the operation rather than after something went wrong ✓.

### The operation

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "from labcairn.db.migrations import
upgrade_to_head, current_revision; p=r'E:\labcairn-local\pilot-ws\labcairn.db';
upgrade_to_head(p); print(current_revision(p))"
```

with `TEMP` and `TMP` pointing at `E:\labcairn-local\tmp` — the temporary
directory is the one thing that can stop the rebuild, and the rehearsal
measured what happens without it: the rebuild dies at `DROP TABLE events`
with *"unable to open database file"*, which names the temporary
directory and not the store.

**`0034` before, `0035` after** ✓

### After — the command whose exit code is the judgement

```
PASS: revision 0035, at head, 10401 events, wal, integrity ok
exit=0
```

**And `doctor` reads the same thing** — `{"revision": "0035",
"at_head": true, "problem": null}` ✓ — the store is not merely migrated,
it is not reported as damaged ✓

**The backup is still there** ✓ — nothing in the operation deleted it ✓

---

## 2. The purge request is ready to send, and not sent

`scripts/check_purge_chain.py` is one entry point for the whole thing: it
checks the request, writes **the text to send**, and — with `--confirm` —
asks the host afterwards whether the object is gone.

### What the check found

**The request names two objects, and one of them cannot be sent as it
stands.** The blob it asks about is still held by **four refs**, and the
commit it names **never held that blob** — it holds a different one at that
path. So that entry is not a purge candidate at all, and it does not need a
different id sent in its place: **it needs to come out of the request** ✓

The other one is a genuine candidate: no ref reaches the blob or the
commit, and the commit does hold the blob it asks about ✓

### The text, and its digest

```
E:\labcairn-local\tmp\purge-send\LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27-block1-4b0a9cd7eee0.md
sha256 4b0a9cd7eee0…
E:\labcairn-local\tmp\purge-send\LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27-block2-66523b6962b7.md
sha256 66523b6962b7…
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

**Send those two files, not a retyped copy** — the check vouched for those
bytes, and a different file is a different request ✓

### After sending

`python scripts/check_purge_chain.py --confirm` re-runs the check and asks
the host for each object by its id, reading **the status code and no
body**: **404** says the object is not served by that id any more, **200**
says it is still there ✓ A copy taken before the purge keeps the object,
and no request reaches it ✓

**Nothing has been sent.** Sending it is the owner's, and the request
text says so itself ✓

---

## Where each finding went

| Finding | Where it went |
| --- | --- |
| the pilot's store was at `0034` | closed — it is at `0035`, at head, with its events, its journal mode and its integrity intact |
| the undo had not been made | closed — the backup was made before the operation, and it is byte for byte the store |
| the request named an object the tree still holds | closed — the chain drops that entry and writes the text that remains |
| the request had never been checked | closed — `scripts/check_purge_chain.py`, from the check to the send to the confirmation |
