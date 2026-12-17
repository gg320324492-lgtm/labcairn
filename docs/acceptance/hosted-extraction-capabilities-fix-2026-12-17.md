# The hosted extraction seam read `capabilities` as a method — a live defect

**Date:** 2026-12-17.
**Type:** a dated fix record. The defect was found while wiring a real model
provider into the hosted deployment; the fix and its witness are the change.
**Tree:** branch `claude/fix-extraction-capabilities` over `c6937df0` (`main`).

## 1. What was wrong

`_ExtractionTransport.capabilities()` (in `src/labcairn/hosted/extraction.py`)
wrapped `PydanticAiModelProvider` and called the adapter's member as a
method:

```python
return cast("ProviderCapabilities | None", self._adapter.capabilities())
```

But the adapter answers `capabilities` as a **property**
(`src/labcairn/providers/adapter.py`), and so does the CLI's own seam
(`cli/commands.py:3501` reads it by attribute). The call therefore raised
`TypeError: 'NoneType' object is not callable` against the real adapter, and
`extraction_backend_for` propagated it: **every real hosted claim extraction
would have failed with a server error**, while every existing witness passed.

## 2. Why the tests did not catch it

`tests/extraction_fixtures.py`'s `FixtureExtractionTransport` answered
`capabilities` as a **method**, matching the seam's mistake rather than the
adapter's shape. The fixture replaced the wire, so the seam's own call looked
correct; the mismatch only appears when the seam wraps the real adapter.

Measured on the deployed server (`MNBS`, `labcairn.mnb-lab.cn`, release
`e985a8d7`) by building the backend through `extraction_backend_for` against
the tenant's real `providers.json`:

```
File "/srv/labcairn/releases/e985a8d7/src/labcairn/hosted/extraction.py", line 281
    return cast("ProviderCapabilities | None", self._adapter.capabilities())
TypeError: 'NoneType' object is not callable
```

## 3. The fix

- `_ExtractionTransport.capabilities` is now a **property**, reading
  `self._adapter.capabilities` by attribute; `extraction_backend_for` reads it
  by attribute too.
- `FixtureExtractionTransport.capabilities` is now a property as well, so the
  fixture's shape matches the thing it stands in for and can no longer hide
  this class of bug.
- A new witness, `test_the_real_seam_reads_capabilities_as_an_attribute`,
  builds the seam over an adapter whose `capabilities` is a property — the
  production shape — and asserts the wiring reaches it without raising.

## 4. Witnesses

| command | exit | result |
|---|---:|---|
| `pytest tests/test_hosted_extraction.py` | 0 | 10 passed |
| mutation: restore `self._adapter.capabilities()` | 1 | the new witness fails, the other 9 pass |
| `pytest test_hosted_extraction test_api test_status_consistency test_ci_shard_coverage test_no_reference_leakage` | 0 | 1260 passed, 1 skipped (POSIX permission bits) |
| `ruff check .` | 0 | all checks passed |
| `ruff format --check .` | 0 | 708 files already formatted |
| `mypy --strict` on the two touched source files | 0 | no issues |

The mutation result is the point: with the old call restored, exactly the new
witness goes red, so the witness holds the property rather than the shape of
the fix.

## 5. What was not verified

- The fix was measured locally and on the server's Python only by building the
  backend; **no authenticated extraction request was made through the service
  after the fix** (the deployment runs the released `e985a8d7`, which does not
  yet carry this change).
- The `probed: false` provider entry the deployment now carries means a real
  extraction still refuses with `model_schema_unprobed` until a probe record
  exists; this record does not run that probe.
