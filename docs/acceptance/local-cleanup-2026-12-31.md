# Local cleanup (2026-12-31)

**Date:** 2026-12-31.
**Type:** a dated acceptance record. It records the owner-approved local
cleanup of old build products, old temporary work and local package caches
on the development machine.
**Status:** the cleanup ran locally on 2026-12-31. No hosted service,
remote server, backup, secret or repository source file was changed. No
server address, hostname, instance identifier, credential value, token or
key is recorded here.

## 1. Approved scope

The owner approved the local cleanup on 2026-12-31. The executed scope was:

1. Clear the local package caches under the checkout's `.local` directory:
   `uv-cache`, `pip-cache` and `npm-cache`.
2. Remove entries under `E:/labcairn-local/tmp` whose newest file or
   directory timestamp was older than 2026-12-20, excluding the `free-1`
   entry.
3. Remove old packaged build directories under `E:/labcairn-local/dist`,
   keeping only the 2026-12-26 packaged build directory.

Kept: the materials library, both pilot-kit directories, the secrets
directory, backups, `free-1`, recent temporary work, and the 2026-12-26
packaged build directory. No other category was deleted. No hosted or
remote state was changed by this cleanup.

## 2. Result

The cleanup script ran on 2026-12-31 from 15:01:04 to 15:06:15 local time
and its final line reported `freed 38.2 GB`. Its log recorded:

| Target | Removed entries | Logged size | Errors |
|---|---:|---:|---|
| local package caches | 44 | 6,554,496,608 B (6.10 GiB) | 1 |
| `E:/labcairn-local/tmp` entries older than 2026-12-20, excluding `free-1` | 14,316 | 20,351,993,925 B (18.95 GiB) | 1,134 |
| old packaged build directories under `E:/labcairn-local/dist` | 13 | 13,685,597,995 B (12.75 GiB) | 0 |

The logged sizes are the sums of the per-entry rounded sizes printed in the
log. One cache entry under `uv-cache` could not be removed because a
running process held it (`WinError 32`); the cache directory remained with
about 1.08 GB. The 1,134 temporary-directory errors were access-denied
errors (`WinError 5`) on read-only Git object files inside old test
scratch directories; those directories were left in place or partially
cleaned, and their bytes are not counted in the freed sizes above. The 13
packaged build directories were removed without errors, and only the
2026-12-26 packaged build directory remains under `E:/labcairn-local/dist`.

## 3. Tracked external paths now absent

The cleanup removed the following 30 external paths that are named by live
records. Each is marked `absent` in `docs/ci/external-paths.json` with
kind `material`, presence `by-disk`, replacement `null`, and the
announcement `removed in the owner-approved 2026-12-31 cleanup`. Every
tracked record that names one of them now carries that announcement in the
same paragraph, and each path was absent on disk when
`scripts/check_external_paths.py` was run after the cleanup.

| External path | Status |
|---|---|
| `E:/labcairn-local/dist/native-surface-20261205` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/native-surface-20261205/LabCairn Setup 0.1.0.exe` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261208` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261208/LabCairn Setup 0.1.0.exe` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261209` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261209b` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261209c` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261211` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261212` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/packaged-ui-20261214` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/v0.1.0` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/v0.1.0-aligned` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/v0.1.0/win-unpacked/resources/backend/labcairn` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/dist/v0.1.0/win-unpacked/resources/backend/labcairn/migrations/versions` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/agent-trial-2026-12-09/cdp.mjs` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/agent-trial-2026-12-09/edge-profile` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/bt-runbook-w10` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/copy-cleanup-mutation/mutate.py` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/delivery-compare/before-light.jpg` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/design-measure` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/design-measure/scale_picker.py` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/g5_e2e.py` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/lc-5-4-audit/audit.py` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/p4-recheck-2026-12-06/fixture-workspace` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/packaged-walk-20261211` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/packaged-walk-20261211/ws` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/purge-send/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27-block1-4b0a9cd7eee0.md` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/purge-send/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27-block2-66523b6962b7.md` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/rehearsal-2026-11-29/temp` | removed in the owner-approved 2026-12-31 cleanup |
| `E:/labcairn-local/tmp/theme-measure-2026-12-06` | removed in the owner-approved 2026-12-31 cleanup |

## 4. What is not claimed

- No backup, secret, hosted store, hosted service or remote server was
  changed. This record covers the local cleanup only.
- No materials-library file, pilot-kit directory, `free-1` entry, recent
  temporary entry or the 2026-12-26 packaged build directory was deleted.
- The one locked cache entry and the 1,134 temporary directories that hit
  access-denied errors were not fully removed; the freed sizes in section 2
  do not include their bytes.
- No new external-path entry was introduced. The ledger update marks the
  30 entries listed in section 3 as absent with their announcements, adds
  this record as a site for the paths it names, refreshes existing sites
  from the tracked tree, and sets the ledger read date to 2026-12-31.

## 5. Repository checks

`PYTHONPATH=src python scripts/check_external_paths.py` reported
`every check passed`. `tests/test_external_path_references.py` passed 10
tests. `scripts/preflight.py` passed all 10 steps: ruff check, ruff format
check, mypy --strict, Python witnesses, web lint, web format:check, web
typecheck, web test, web build and shell npm test. The branch was checked
from `53c16be8`, the main commit that carried the import preview race fix.
