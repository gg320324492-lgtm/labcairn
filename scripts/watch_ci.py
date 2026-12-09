"""Watch a pull request's checks, and print a line whenever the tally moves.

**Why this exists.** The desktop app's CI monitor wakes a session only on
**failure, merge conflict or a new review comment**. A run that *passes*
produces no notification at all, so a session that "waits for the CI" is
waiting for a message nobody sends. PR #255 sat three hours over a run that
had finished green in 7m42s. This script is what a session starts instead:
it polls the checks, prints the tally when it changes, and **exits when
nothing is pending** — the exit is the wake, and it fires green and red
alike.

**Two ways to run it, both correct.** Under `Monitor`, every printed line is
a notification, so a person sees progress. As a background command, the
final line and the exit code are the report. Use the first when someone is
watching, the second when only the result matters.

**JSON is parsed here rather than by `jq`.** One dependency (`gh`,
authenticated) and no shell pipeline whose exit code hides the command's —
`gh pr checks` itself exits non-zero while checks are pending or failing,
and a pipeline would report `jq`'s status instead.

**What it does not do.** It does not start runs, merge, or read the diff: it
reports the gate's own state and nothing else.

Usage:

    python scripts/watch_ci.py 255 --repo owner/name
    python scripts/watch_ci.py 255 --interval 30

Exit codes:

    0  settled, and no check failed
    1  settled, and at least one check failed or was cancelled
    2  the checks could not be read for 30 polls running
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from typing import Any, Final

#: The buckets `gh pr checks --json bucket` reports, in the order a reader
#: wants them: what is still running first, then the outcomes.
_BUCKETS: tuple[str, ...] = ("pending", "pass", "fail", "skipping", "cancel")

#: How many consecutive empty reads mean "this PR has no checks at all",
#: expressed in polls so the interval decides the wall time.
_EMPTY_GIVE_UP: int = 30

#: How long one `gh` read may take. The command talks to GitHub over the
#: network, so a hung connection is possible; the bound turns that into a
#: missed poll instead of a watcher parked forever. It bounds **one read**,
#: not the watch — the loop lives as long as the checks are unsettled.
_READ_TIMEOUT_SECONDS: Final[float] = 60.0


def _checks(pr: int, repo: str | None) -> list[dict[str, Any]]:
    """The PR's checks, as `gh pr checks --json` reports them.

    An unreadable answer is an empty list, not a crash: the first polls of a
    fresh push race the check registration, and `gh` itself exits non-zero
    while checks are pending — so the return code is not the question here,
    the JSON on stdout is. A read that outlives its deadline is the same
    case: a missed poll, and 30 missed polls in a row end the watch with
    exit code 2.
    """
    command = ["gh", "pr", "checks", str(pr), "--json", "name,state,bucket"]
    if repo is not None:
        command += ["--repo", repo]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            # **A text pipe states how it decodes.** `gh` writes UTF-8, and a
            # byte it cannot decode must cost this watcher a wrong character,
            # never a dead stream — so both the encoding and the error policy
            # are named here rather than left to the host's code page.
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=_READ_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return []
    try:
        parsed = json.loads(completed.stdout or "[]")
    except json.JSONDecodeError:
        return []
    if not isinstance(parsed, list):
        return []
    return [entry for entry in parsed if isinstance(entry, dict)]


#: The states `gh` reports, mapped onto the buckets above, for a check whose
#: bucket is missing. A state the table does not know counts as **pending**:
#: the watcher must not settle over a check it does not understand, and an
#: early settle is the failure that matters here — a late one only waits.
_STATE_BUCKETS: Final[dict[str, str]] = {
    "SUCCESS": "pass",
    "NEUTRAL": "pass",
    "SKIPPED": "skipping",
    "FAILURE": "fail",
    "ERROR": "fail",
    "CANCELLED": "cancel",
    "PENDING": "pending",
    "QUEUED": "pending",
    "IN_PROGRESS": "pending",
    "WAITING": "pending",
}


def _tally(checks: list[dict[str, Any]]) -> dict[str, int]:
    """How many checks sit in each bucket.

    A check whose bucket is missing falls back to its state, so a `gh` that
    grows a field the script does not know still counts the check instead of
    dropping it. An unknown state counts as pending — the safe direction,
    because it keeps the watcher awake rather than settling early.
    """
    counts: dict[str, int] = dict.fromkeys(_BUCKETS, 0)
    for check in checks:
        bucket = str(check.get("bucket") or "")
        if bucket in counts:
            counts[bucket] += 1
            continue
        state = str(check.get("state") or "")
        counts[_STATE_BUCKETS.get(state, "pending")] += 1
    return counts


def _line(tally: dict[str, int], elapsed: float) -> str:
    """One line a watcher can read at a glance."""
    minutes = int(elapsed // 60)
    seconds = int(elapsed % 60)
    return (
        f"[watch] {tally['pending']} pending, {tally['pass']} pass, "
        f"{tally['fail']} fail, {tally['skipping']} skipping "
        f"(elapsed {minutes}m{seconds:02d}s)"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Watch a PR's checks until they settle.")
    parser.add_argument("pr", type=int, help="the pull request number")
    parser.add_argument("--repo", default=None, help="owner/name, when gh cannot infer it")
    parser.add_argument(
        "--interval", type=float, default=60.0, help="seconds between polls (default 60)"
    )
    args = parser.parse_args()

    started = time.monotonic()
    last: dict[str, int] | None = None
    empty = 0
    while True:
        tally = _tally(_checks(args.pr, args.repo))
        if sum(tally.values()) == 0:
            empty += 1
            if empty == 1 or empty % 10 == 0:
                print(
                    f"[watch] no checks reported yet ({empty} poll(s)); "
                    "the run may still be queued",
                    flush=True,
                )
            if empty >= _EMPTY_GIVE_UP:
                print(
                    "[watch] gave up: the checks could not be read; is the PR number right "
                    "and is gh authenticated?",
                    flush=True,
                )
                return 2
        else:
            empty = 0
            if last != tally:
                print(_line(tally, time.monotonic() - started), flush=True)
                last = tally
            if tally["pending"] == 0:
                settled = (
                    f"[watch] settled: {tally['pass']} pass, {tally['fail']} fail, "
                    f"{tally['skipping']} skipping"
                )
                if tally["cancel"]:
                    settled += f", {tally['cancel']} cancelled"
                print(settled, flush=True)
                return 1 if (tally["fail"] or tally["cancel"]) else 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
