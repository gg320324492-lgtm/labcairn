# G6: the pilot workspace adopted, and the source root it needed

**Date:** 2026-12-17.
**Type:** a dated acceptance record. Server readings were measured on
2026-12-17 against `labcairn.mnb-lab.cn` (ECS `MNBS`).
**Status:** the pilot workspace is adopted into its organization. A second
defect found during the walk is fixed and witnessed. No credential value and
no material prose appears in this record.

## 1. What was adopted

| | |
|---|---|
| source (owner's machine) | `E:/labcairn-local/pilot-ws` |
| source store | `labcairn.db`, 93 MB, revision `0035`, `integrity_check` ok |
| target organization | `org_33b81fc37be7034a0d3478b3` |
| target store | `/srv/labcairn/hosted/org_33b81fc37be7034a0d3478b3.db` |

The owner chose: back up and move the organization's existing (empty) store
aside, then adopt; carry the product configuration (`.labcairn/policy.json`,
`.labcairn/workspace.json`) and not the local audit evidence or the local
backup files.

The snapshot was taken WAL-safe with SQLite's backup API on the owner's
machine, compressed, uploaded, and unpacked under
`/srv/labcairn/adopt-src-20261217` with the two configuration files beside the
store, because `labcairn hosted adopt` refuses a directory that is not an
initialised workspace (`workspace_not_initialised`).

The organization's previous store was copied to
`/srv/labcairn/backups/pre-adopt-20261217T065457Z/` (integrity ok) and its
files moved aside before adoption, because adoption refuses to overwrite a
different existing store (`hosted_store_conflict`).

## 2. What adoption produced

```
adopted org_33b81fc37be7034a0d3478b3: /srv/labcairn/hosted/org_33b81fc37be7034a0d3478b3.db
```

After adoption, read from the store:

| reading | value |
|---|---|
| `integrity_check` | `ok` |
| revision | `0046` (the source's `0035` migrated by the adopt step) |
| tasks | 2 |
| sources | 197 |
| source_texts | 76,577 |
| paper_projects | 10 |

## 3. The workspace row was rebuilt

Adoption copied the source workspace's row verbatim, so its `workspace_id` was
the owner's Windows path (`E:\labcairn-local\pilot-ws`) and its
`organization_id` was `local`. Both would have been drawn in the interface.
With the service stopped and the store backed up again
(`/srv/labcairn/backups/pre-workspace-rename-20261217T065824Z`), one
transaction inserted a clean row (`workspace_id` `pilot`, `organization_id`
the organization, `root_dir` `workspaces/pilot`), repointed the ten projects
to it, and deleted the old row. `pragma foreign_key_check` returned no rows.

## 4. The defect the walk found: no source root in a hosted workspace

With the data in place, `list_sources` answered **zero** while the task's
binding named 196 sources and the ledger held 197 rows — an empty answer, not
a refusal.

The cause is in `HostedStores.workspace`: it bound the workspace with
`Workspace.bind(root, task_id=task_id)` and no `source_dirs`, so the
organization's `materials/` directory fell inside the **output** root.
`source.inventory` and `source.read` are restricted to `source` roots
(`security/capabilities.py`), so every material read was refused by the
policy and the application layer skipped it — silently. The hosted batch
ingestion already bound the directory (`hosted/ingestion.py`), which is why
an ingested batch worked and an adopted store did not.

The fix binds the material directory as a source root and creates it on
demand, because `bind_root` resolves strictly:

```python
material_dir = root / _MATERIAL_DIRECTORY
material_dir.mkdir(parents=True, exist_ok=True)
return Workspace.bind(root, task_id=task_id, source_dirs=(material_dir,))
```

The new witness
`test_a_workspace_binds_the_material_directory_as_a_source_root` asserts the
root's kind and path, and goes red when the binding is removed (measured).

## 5. Measurements

| command | exit | result |
|---|---:|---|
| `pytest test_hosted_stores test_hosted_isolation` | 0 | 32 passed (before the new witness) |
| `pytest test_hosted_stores` | 0 | 8 passed (with the new witness) |
| mutation: drop `source_dirs` from the binding | 1 | exactly the new witness fails |
| `pytest test_hosted_stores test_hosted_isolation test_hosted_ingestion test_api` | 0 | 145 passed, 1 skipped |

## 6. What remains unverified, and what is next

- **The 197 material files are not on the server.** What was carried is the
  store: its source rows and the extracted text. Reads of the text work
  through the store; a surface that needs the original bytes (opening a
  manuscript, re-extracting, exporting the input) would need the files copied
  into the organization's `materials/` directory, which is a separate
  decision about 1.6 GB of real material.
  **Update, 2026-12-22 — the material files are on the server.** A reading of
  the organization's workspace on 2026-12-22 found all 197 `materials/` files
  present (1,701,826,478 bytes; 158 `docx`, 39 `other`), copied
  2026-12-17 15:49:10 +0800 — a minute after the workspace binding of PR #342
  landed. Every `sources` row (199: the 197 `materials/` rows and 2
  `output/.../published.bin` revisions) resolves to a file whose size and
  sha256 equal its recorded `size_bytes` and `content_sha256`. The statement
  above was true when written; the originals arrived after it.
- The fix is not yet deployed; the server runs the release from before it.
- No authenticated UI walk was made against the adopted organization.

## 7. Cleanup

The uploaded snapshot, the release and web archives in `/tmp`, the adoption
source directory, and the moved-aside store files were removed. The two
backups listed above are kept.
