"""Run the local preflight pack before pushing a branch.

**Why this exists.** Pushes used to fail CI on findings the development
machine could have caught in a minute: drifted documentation anchors,
unenumerated write sites in the threat model, external-path ledger coverage
and presence witnesses, the size and binary registry witness, Python lint
and typing failures, lazy-import regressions, unregistered Chinese runs,
stale shard entries, and ESLint / Prettier / test failures under `web/`.
Each one cost a full CI run because local checks were chosen by hand each
time.

This script runs the same local checks every time, with no hand-picked
subset. It never pushes, never opens a pull request and never calls GitHub.
The temporary directories it uses live outside the repository, so the
repository-root guard and the leakage tests see the tree they expect.

Usage:

    python scripts/preflight.py              # full preflight (Python, web, shell)
    python scripts/preflight.py --python-only # skip web and shell checks
    python scripts/preflight.py --skip-web   # keep Python and shell checks
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT: Path = Path(__file__).resolve().parent.parent

#: Witness files whose properties CI checks on every pull request and that
#: are cheap enough to run before a push. A change to `src/` or `tests/`
#: still needs a runner `--durations=0` log to re-measure shard costs; this
#: pack checks that the partition table is consistent with the tree.
PYTHON_WITNESSES: tuple[str, ...] = (
    "tests/test_status_consistency.py",
    "tests/test_threat_model.py",
    "tests/test_external_path_references.py",
    "tests/test_tree_carries_no_oversized_or_undeclared_binaries.py",
    "tests/test_lazy_imports.py",
    "tests/test_api_concurrency.py",
    "tests/test_ci_shard_coverage.py",
    "tests/test_record_citations.py",
    "tests/test_next_batch_merge_review.py",
    "tests/test_next_batch_anchor_staleness.py",
    "tests/test_no_reference_leakage.py",
    "tests/test_chinese_totals_pin.py",
    "tests/test_chinese_run_classes.py",
)


def _npm() -> str:
    """The `npm` launcher on PATH, resolved as an executable path.

    On Windows `npm` is `npm.cmd`; `CreateProcess` does not resolve `.cmd`
    from a bare `"npm"` argument without a shell, and `shell=True` would
    hide a command's exit status behind the shell. `shutil.which` returns
    the full launcher path so the child's exit status is the status read.
    """
    found = shutil.which("npm")
    if found is None:
        raise SystemExit("npm is not on PATH; cannot run web or shell preflight")
    return found


def _run(
    label: str,
    argv: Sequence[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout_seconds: int = 900,
) -> bool:
    """Run one preflight step and report its exit status directly.

    Status is read from the child process, never from a pipeline.
    """
    print(f"\n=== preflight: {label} ===", flush=True)
    try:
        completed = subprocess.run(
            list(argv),
            cwd=str(cwd),
            env=env,
            check=False,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        print(f"FAILED {label}: timed out after {timeout_seconds}s", flush=True)
        return False
    outcome = "OK" if completed.returncode == 0 else "FAILED"
    print(f"{outcome} {label} (exit {completed.returncode})", flush=True)
    return completed.returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--python-only",
        action="store_true",
        help="run only the Python lint, typing and witness checks",
    )
    parser.add_argument(
        "--skip-web",
        action="store_true",
        help="run Python and shell checks but skip web/ npm checks",
    )
    args = parser.parse_args()

    temp_root = Path(os.environ.get("LABCAIRN_PREFLIGHT_TMP", "E:/labcairn-local/tmp")).resolve()
    if temp_root.is_relative_to(REPO_ROOT):
        print(f"preflight temp directory {temp_root} must be outside {REPO_ROOT}", file=sys.stderr)
        return 2
    base_temp = temp_root / f"labcairn-preflight-{os.getpid()}"
    base_temp.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env["TEMP"] = str(temp_root)
    env["TMP"] = str(temp_root)
    env["COLUMNS"] = "200"
    env["PYTHONIOENCODING"] = "utf-8"
    if os.name != "nt":
        env["NO_COLOR"] = "1"

    py = sys.executable
    steps: list[tuple[str, Sequence[str], Path]] = [
        ("ruff check", [py, "-m", "ruff", "check", "."], REPO_ROOT),
        ("ruff format check", [py, "-m", "ruff", "format", "--check", "."], REPO_ROOT),
        ("mypy --strict", [py, "-m", "mypy", "--strict", "."], REPO_ROOT),
        (
            "Python witnesses",
            [
                py,
                "-m",
                "pytest",
                *PYTHON_WITNESSES,
                "--basetemp=" + str(base_temp / "pytest"),
                "-q",
            ],
            REPO_ROOT,
        ),
    ]

    if not args.python_only and not args.skip_web:
        web = REPO_ROOT / "web"
        npm = _npm()
        for label, script in (
            ("web lint", "lint"),
            ("web format:check", "format:check"),
            ("web typecheck", "typecheck"),
            ("web test", "test"),
            ("web build", "build"),
        ):
            steps.append((label, [npm, "run", script], web))

    if not args.python_only:
        shell = REPO_ROOT / "shell"
        if (shell / "package.json").is_file():
            steps.append(("shell npm test", [_npm(), "test"], shell))

    failures: list[str] = []
    for label, argv, cwd in steps:
        if not _run(label, argv, cwd=cwd, env=env):
            failures.append(label)

    if failures:
        print(f"\npreflight FAILED ({len(failures)} step(s)): {', '.join(failures)}", flush=True)
        return 1
    print(f"\npreflight OK ({len(steps)} steps)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
