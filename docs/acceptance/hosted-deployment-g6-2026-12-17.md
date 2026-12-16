# Hosted deployment G6: pilot workspace adoption not supplied or authorized

**Date:** 2026-12-17.
**Type:** a dated acceptance record. Nothing was adopted, copied, transferred
or ingested; what this record measures is the state of gate G6 and the inputs
the owner must supply before `labcairn hosted adopt` may run.
**Tree:** branch `claude/vibrant-mcclintock-07272c`, a worktree over `c94354dc`
(`main`). The record and the external-path ledger entry are the only repository
changes.
**Status:** blocked at G6. No SSH session was opened, no server file was read or
changed, no pilot workspace was copied or inspected, no material was ingested,
and no secret value or material prose appears in this record.

## 1. What G6 requires

`docs/plans/hosted-deployment-execution-plan-2026-12-15.md` §3 names G6 as
*"pilot-adoption decision and a transfer method for its copy"*, gating the
adoption step of Stage 8 (§12.4). The owner-supplied inputs it depends on are
§2 item 17 (*"Whether the pilot workspace is adopted, and the transfer method
for its copy"*) and §19 item 14 (*"Whether to adopt the pilot workspace, its
transfer method, and what non-database workspace files belong in the
organization workspace"*).

The tool's acceptance record is `docs/acceptance/hosted-alignment-2026-12-12.md`
§1.3. It records that `labcairn hosted adopt --organization <id> [--hosted-root
<dir>] --json` copies one local workspace's `labcairn.db` into one
organization's hosted store: a WAL-safe snapshot, migrated to head, a row count
and typed-value digest for every table, verification after a temporary copy,
and a no-overwrite install. A missing source, an unsafe organization id, a
source equal to the destination, a digest or revision mismatch, and an existing
different destination are refused. An identical re-run reports `adopted: false`
without writing. The witnesses are `tests/test_hosted_migration.py` and
`tests/test_hosted_cli.py`.

The deployment record is
`docs/acceptance/hosted-deployment-stage-0-to-6-2026-12-16.md` (worktree
`claude/hungry-rhodes-78260a`, local branch not yet on `main`). Its gate table
reads: *"G6 | Pilot workspace adoption was not
authorized; no tenant data was copied."* It also reads, from the owner's first
sign-up through the domain, the generated organization id
`org_33b81fc37be7034a0d3478b3` (account id
`acct_226cbb223a3df76543cd40f2`), the sign-in through the domain (G7), and the
hosted root `/srv/labcairn/hosted` on the shared ECS `MNBS`.

## 2. What was checked, locally only

- The execution plan at `c94354dc`: §2 items 17 and 19, §3's gate table, §12.4
  and §12.5, §17's backup-before-adoption points, §18's evidence rules, and §19
  item 14.
- The hosted adopt acceptance record
  `docs/acceptance/hosted-alignment-2026-12-12.md` §1.3.
- The deployment record at the local branch head named above.
- This session's hand-off, the shared notes folder, and the repository records:
  none contains an owner-supplied source path, a confirmed adoption target, or
  a dated authorization to run adoption against production.
- Nothing was supplied and no input was inferred or invented.

## 3. What is missing, exactly

1. **Source path.** The owner must name the workspace directory to adopt and
   the transfer method by which a copy of its `labcairn.db` reaches the server
   (§12.4: *"Transfer a copy of the pilot workspace to the server by the
   owner's chosen method. Do not commit it, do not place it in the repository,
   and do not copy its contents into the record."*). The development machine's
   local pilot workspace `E:/labcairn-local/pilot-ws` is named in the
   project's rule section and earlier notes as an existing local workspace, but
   the owner has not designated it as the adoption source, and it was not
   opened, copied or inspected here. No server-side copy exists by this
   record's reading, because no server was contacted.
2. **Target organization/workspace id.** The owner must supply and confirm the
   organization id to adopt into. The deployment record reads one generated
   organization id, `org_33b81fc37be7034a0d3478b3`, created at the owner's
   first sign-up, with the organization workspace at
   `/srv/labcairn/hosted/<organization-id>/workspace/`; that record does not
   name it as the G6 adoption target. The plan (§12.4) also states that an
   organization store is created on its first tenant request, and the
   deployment record shows the owner signed in through the domain (G7).
   Therefore, before adopting, the owner must either confirm that the
   organization's store does not yet exist or explicitly authorize moving an
   empty store aside after a backup. An existing different store is refused
   with `hosted_store_conflict`.
3. **Explicit production authorization.** A dated owner authorization is needed
   to run, on the shared ECS `MNBS` as the `labcairn` service user against
   `/srv/labcairn/hosted`:

   ```bash
   runuser -u labcairn -- env HOME=/srv/labcairn \
     /srv/labcairn/current/.venv/bin/labcairn hosted adopt \
     --organization <organization-id> \
     --workspace <path-to-pilot-workspace-copy> \
     --hosted-root /srv/labcairn/hosted
   ```

   together with the placement of the source copy on the server for that
   command and the required backup of the hosted root before the first
   adoption (§17). No such authorization exists in the records, the hand-off
   or the shared notes.
4. **Owner's decision on non-database files.** Whether any files outside
   `labcairn.db` belong in `/srv/labcairn/hosted/<organization-id>/workspace/`
   (§19 item 14, §12.4). Adoption copies the store only; the store and the
   file tree are separate surfaces.

## 4. What was not done

No SSH connection was opened; nothing on the server was read, written or
restarted. No pilot workspace or store was copied, opened, hashed or inspected.
`E:/trial-material` was not read. No material was ingested. No adoption claim,
row count or digest is stated. No source code, test, plan or server
configuration was changed. The external-path ledger records this document as a
site on `E:/labcairn-local/pilot-ws`, the one external path it names.

## 5. What closes G6

The owner supplies the four items in §3: (1) the source workspace path and
transfer method; (2) the confirmed target organization id, with the state of
its hosted store or authorization to move an empty one aside after backup;
(3) dated authorization for the production adoption command and the
pre-adoption backup; (4) the decision on non-database files. A following
session then transfers the copy outside the repository, runs the command once,
records the exit status, the `adopted` flag, the per-table counts and the
digest, re-runs it to show `adopted: false` without a write, checks
organization isolation, and confirms that no raw material or person names
entered the repository.
