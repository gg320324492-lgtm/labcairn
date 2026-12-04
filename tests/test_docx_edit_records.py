"""What the records print is what the mechanism does, or the records are wrong.

**Why this file exists.** `LC-P3-02` produces three things a reader trusts:
an ADR, a support matrix and a dated evidence record. None of them is
evidence — §"Claims are measured, not asserted" says the measurement wins and
the record is corrected. So the numbers and the class names in those files
are re-derived here from the code and from a fresh pass over the substitute
set. A record that stops matching its mechanism reddens rather than quietly
remaining believed.

**The three claims this file holds.**

* *The matrix is one thing.* The structure classes, the support table in
  :mod:`labcairn.editing.survey` and the rows printed in
  ``docs/acceptance/LC-P3-02-support-matrix.md`` are the same set, and a row
  that names a class the enum does not have is a row about nothing.
* *The verdicts are measurements.* Every ``carried`` cell in the record is
  re-derived from a fresh run of the adopted option, and every ``refused``
  cell is a refusal the gate really raises on a sample.
* *The human half is stated as open.* No row of the reopen checklist in the
  tree record claims a host result, because no host was started; §2 item 2
  forbids automating it and §5.10 forbids an empty row nobody is watching.

**Why this file declares no marker.** It watches records, not a protocol
behaviour, and the evaluation harness treats a repository-class file that
declares a protocol marker as a contradiction.
"""

from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path
from typing import Final, cast

import pytest
from evaluation_docx_edit_fidelity import Run, option_numbers, reopen_rows, run_substitute_set
from test_workspace_path_length import _NO_CEILING, _measure_ceiling

from labcairn.editing.drafts import REFUSALS, EditRefusedError, plan_edit
from labcairn.editing.evidence import (
    MAX_PATH,
    PRESENCE_BY_CLASS,
    PathBudgetError,
    host_snapshot,
    visible_path,
)
from labcairn.editing.samples import REFUSED, SAMPLES, WRITABLE, sample_bytes
from labcairn.editing.survey import SUPPORT, StructureClass

RECORDS: Path = Path(__file__).resolve().parent.parent / "docs/acceptance"
MATRIX_RECORD: Final[Path] = RECORDS / "LC-P3-02-support-matrix.md"
RUN_RECORD: Final[Path] = RECORDS / "LC-P3-02-substitute-run-2026-11-08.md"
ADR: Final[Path] = (
    Path(__file__).resolve().parent.parent / "docs/adr/ADR-0021-manuscript-editing-rewrite.md"
)

#: The measurement-parent length the record names for its evidence root. It is a
#: property of the recorded run, not of this test's temporary directory.
_CANONICAL_PARENT_CHARS: Final[int] = 36
_SEP: Final[str] = "\\" if os.name == "nt" else "/"


# --------------------------------------------------------------------------- #
# the run template: measured once, copied per test
# --------------------------------------------------------------------------- #

#: How many full substitute-set runs this process has built.
_RUNS: Final[list[int]] = []

#: How many copies of the template this process has handed out.
_COPIES: Final[list[int]] = []

#: The template itself, memoised on the process's temp base.
_TEMPLATE: Final[dict[str, Run]] = {}


def _template_key() -> str:
    """The memo key: this process's temp base and pid.

    **Why the pid.** pytest-xdist gives every worker its own temp base, but a
    plain re-run inside one process must not read a template another process
    left behind; the key is what makes the memo honest about its scope.
    """
    base = os.environ.get("TMPDIR") or os.environ.get("TEMP") or os.environ.get("TMP") or ""
    return f"{base}-{os.getpid()}"


def substitute_run() -> Run:
    """One full substitute-set run, built once and copied per test.

    **Why this exists.** ``run_substitute_set`` walks every sample through
    four options and two forms — measured on this machine on 2026-12-04, one
    call costs about six seconds, and this file's four readers each paid it.
    A ``Run`` is an in-memory result, so the copy is ``deepcopy``: every
    handed-out run is its own object, and a test that wrote into its arms
    could not reach the next test's.

    **A test that is about the run still runs it.** No test in this file is
    about the run itself — each is about a record the run feeds — and
    ``tests/evaluation_docx_edit_fidelity.py`` keeps the run as a command.
    """
    key = _template_key()
    if key not in _TEMPLATE:
        _RUNS.append(1)
        _TEMPLATE[key] = run_substitute_set()
    _COPIES.append(1)
    return copy.deepcopy(_TEMPLATE[key])


def runs_built() -> int:
    """How many full substitute-set runs this process has built."""
    return len(_RUNS)


def copies_made() -> int:
    """How many copies of the template this process has handed out."""
    return len(_COPIES)


#: A markdown table row's cells, split on the pipe and stripped.
def _rows(text: str, heading: str) -> list[list[str]]:
    """The cells of the table that follows ``heading``."""
    body = text.split(heading, 1)
    assert len(body) == 2, f"the record has no table under {heading!r}"
    rows: list[list[str]] = []
    for line in body[1].splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if all(set(cell) <= set("-: ") for cell in cells):
            continue
        rows.append(cells)
    assert rows, f"no rows found under {heading!r}"
    return rows


def _longest_relative_visible_path(run: Run, root: Path) -> int:
    """Write the substitute set under a temporary root and return the longest relative path."""
    longest = 0
    for folder, paths in (("samples", run.inputs), ("outputs", run.artifacts)):
        for name, data in paths.items():
            if folder == "samples" and run.sample(name.removesuffix(".docx")).hostile:
                continue
            path = root / folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            longest = max(longest, len(str(path.relative_to(root))))
    return longest


def test_the_three_records_exist_and_are_dated() -> None:
    """A ticket that produced no record produced nothing a reviewer can check."""
    for path in (MATRIX_RECORD, RUN_RECORD, ADR):
        assert path.is_file(), f"{path.name} is not in the tree"
        text = path.read_text(encoding="utf-8")
        assert "2026-11-08" in text, f"{path.name} carries no date"
        assert "bbed26c" in text or "c7d2f07e503483e2176ae9b486983a771d2c0f97" in text, (
            f"{path.name} prints no commit its numbers belong to"
        )


def test_the_visible_path_guard_refuses_the_length_the_machine_refuses(
    tmp_path: Path,
) -> None:
    """The ceiling is measured at its boundary, not read back from a constant.

    The review measured this machine on 2026-11-08: a visible path of 259
    characters was created and one of 260 was refused with
    ``FileNotFoundError``. The guard must refuse the first length the machine
    refuses, or it hands the caller a path that fails after the run has begun.
    """
    base = str(tmp_path)
    room = MAX_PATH - len(base) - 1
    assert room > 0, f"the temporary root is already longer than {MAX_PATH} characters"
    accepted = "a" * room
    assert len(str((tmp_path / accepted).absolute())) == MAX_PATH
    assert visible_path(tmp_path, accepted) == tmp_path / accepted
    with pytest.raises(PathBudgetError):
        visible_path(tmp_path, accepted + "a")


def test_the_recorded_ceiling_is_the_one_this_machine_enforces(tmp_path: Path) -> None:
    """The constant is anchored to a probe, not to itself.

    A witness that computes both sides from ``MAX_PATH`` stays green when the
    constant moves. This test measures the machine's exclusive-create ceiling
    with the probe ``tests/test_workspace_path_length.py`` uses and compares it
    with the number the evidence writer carries.
    """
    measured = _measured_ceiling_or_skip(tmp_path)
    assert measured == MAX_PATH


def _this_platform_is_not_windows() -> bool:
    """Whether this test's Windows-only body should skip.

    **Compared through a function so no checker narrows it away.** A checker
    running on Linux constant-folds ``sys.platform`` inside a module and
    judges everything after the skip unreachable; routing the question
    through a call keeps the runtime behaviour identical while every
    platform's checker sees the same reachable body.
    """
    return os.name != "nt"


def _measured_ceiling_or_skip(tmp_path: Path) -> int:
    """The probe result on Windows; a skip on any other platform.

    **The guard lives in a helper so both platforms type-check the same
    body.** A checker running on Linux judges the code after a
    ``sys.platform != "win32"`` skip unreachable, which is a false positive
    about test structure, not about the ceiling.
    """
    if _this_platform_is_not_windows():
        pytest.skip("the 259-character ceiling is this machine's Windows path semantics")
    try:
        return _measure_ceiling(tmp_path / "probe")
    except AssertionError as exc:
        if _NO_CEILING in str(exc):
            pytest.skip(str(exc))
        raise


def test_the_host_snapshot_reports_the_registry_reader() -> None:
    """The snapshot is checked against the registry, not its own helper."""
    snapshot = host_snapshot("2026-11-08T00:00:00Z", "0" * 40)
    assert snapshot["long_paths_enabled"] == _registry_long_paths_enabled()


def _registry_long_paths_enabled() -> str:
    """The registry value read directly, skipping off Windows.

    **The guard lives in a helper so both platforms type-check the same
    body**, for the reason :func:`_measured_ceiling_or_skip` states.
    """
    if _this_platform_is_not_windows():
        pytest.skip("the LongPathsEnabled registry value is a Windows facility")
    import winreg  # type: ignore[import-unreachable,unused-ignore]

    with winreg.OpenKey(  # type: ignore[attr-defined,unused-ignore]
        winreg.HKEY_LOCAL_MACHINE,  # type: ignore[attr-defined,unused-ignore]
        r"SYSTEM\CurrentControlSet\Control\FileSystem",
    ) as key:
        value, _ = winreg.QueryValueEx(key, "LongPathsEnabled")  # type: ignore[attr-defined,unused-ignore]
    return str(int(value))


def test_the_host_snapshot_follows_a_changed_registry_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A literal in the snapshot fails when the registry value is not that literal.

    The direct-registry witness above catches a reader replaced by a constant;
    this one catches a snapshot replaced by the literal the current machine
    happens to return. Both are green in a tree where the snapshot stopped
    reading the registry, so neither witness alone is enough.
    """
    assert _snapshot_with_stubbed_registry(monkeypatch) == "1"


def _snapshot_with_stubbed_registry(monkeypatch: pytest.MonkeyPatch) -> str:
    """The snapshot value with the registry answer stubbed to ``1``.

    **The guard lives in a helper so both platforms type-check the same
    body**, for the reason :func:`_measured_ceiling_or_skip` states.
    """
    if _this_platform_is_not_windows():
        pytest.skip("the LongPathsEnabled registry value is a Windows facility")
    import winreg  # type: ignore[import-unreachable,unused-ignore]

    def changed(_key: object, name: str) -> tuple[int, int]:
        assert name == "LongPathsEnabled"
        return 1, 4  # REG_DWORD

    monkeypatch.setattr(winreg, "QueryValueEx", changed)
    return host_snapshot("2026-11-08T00:00:00Z", "0" * 40)["long_paths_enabled"]


def test_the_reopen_cells_are_empty_only_where_a_person_decides(tmp_path: Path) -> None:
    """§5.10's empty row: 44 rows, machine cells filled, human cells empty."""
    run = substitute_run()
    rows = reopen_rows(run, tmp_path)
    human_columns = (
        "operator",
        "opened_at",
        "open_result",
        "prompt_verbatim_or_NONE",
        "presence_after_open",
        "close_action",
        "reopened_at",
        "presence_after_reopen",
        "reopen_result",
        "save_performed",
        "sha256_after",
        "byte_size_after",
        "hash_changed",
    )
    machine_columns = (
        "file_path",
        "file_path_chars",
        "sha256_before",
        "byte_size_before",
        "host_name",
        "host_file_version",
        "host_version_measured_at",
        "expected_presence",
    )
    assert len(rows) == 44
    for row in rows:
        assert row["verdict"] == "PENDING-HUMAN"
        assert all(row[column] == "" for column in human_columns), row["row_id"]
        assert all(row[column] != "" for column in machine_columns), row["row_id"]
        assert "body-text" in row["expected_presence"], row["row_id"]


def test_the_matrix_names_every_class_the_enum_has_exactly_once() -> None:
    """Three statements of the class list, one set.

    **The enum, the support table and the printed record.** A class in the
    enum and not in the record is a class nobody decided; a row in the record
    for a class the enum does not name is a row about nothing; a class the
    support table has no verdict for is a gate that will fall through to a
    default nobody wrote down.
    """
    text = MATRIX_RECORD.read_text(encoding="utf-8")
    printed = [row[0].strip("`") for row in _rows(text, "## The matrix")]
    enum = sorted(structure.value for structure in StructureClass)
    assert sorted(printed) == enum, (
        f"in the record and not the enum: {sorted(set(printed) - set(enum))}; "
        f"in the enum and not the record: {sorted(set(enum) - set(printed))}"
    )
    assert len(printed) == len(set(printed)), f"duplicate rows: {printed}"
    assert set(SUPPORT) == set(StructureClass), (
        f"the support table is not total: {sorted(set(StructureClass) - set(SUPPORT))}"
    )


def test_the_matrix_verdicts_are_the_ones_the_support_table_carries() -> None:
    """The record's ``carried`` and ``written into`` cells restate SUPPORT, not opinion."""
    text = MATRIX_RECORD.read_text(encoding="utf-8")
    for row in _rows(text, "## The matrix"):
        structure = StructureClass(row[0].strip("`"))
        support = SUPPORT[structure]
        carried, written = row[2].lower(), row[3].lower()
        if support.carried:
            assert carried.startswith("carried"), f"{structure.value}: record says {carried!r}"
        else:
            assert carried.startswith(("not carried", "refused")), (
                f"{structure.value}: not carried in the table, {carried!r} in the record"
            )
        if support.editable:
            assert written.startswith("written"), (
                f"{structure.value}: editable but record says {written!r}"
            )
        else:
            assert written.startswith(("refused", "not aimed")), (
                f"{structure.value}: not editable, and the record says {written!r}"
            )


def test_every_carried_claim_is_backed_by_a_sample_that_holds_it_outside_the_edit() -> None:
    """A row that says "carried" without a sample carrying it outside the edit is a wish.

    **The counter-mutation this is for.** Deleting the preserve samples and
    leaving the table standing keeps every other witness green: the matrix
    would still be self-consistent and the refusals would still fire. This is
    the witness that fails, because a preservation claim needs a sample whose
    edit went somewhere else.
    """
    text = MATRIX_RECORD.read_text(encoding="utf-8")
    for row in _rows(text, "## The matrix"):
        structure = StructureClass(row[0].strip("`"))
        if not SUPPORT[structure].carried:
            continue
        holders = [
            sample
            for sample in WRITABLE
            if structure in sample.carries and sample.role == "preserve"
        ]
        assert holders, (
            f"{structure.value} is claimed carried, and no sample the seam writes "
            "holds it in a region the edit does not name"
        )


def test_every_refused_claim_is_raised_by_a_sample() -> None:
    """The mirror image: a refusal in the record that no sample reaches."""
    for structure, support in SUPPORT.items():
        if support.editable:
            continue
        aimed = [sample for sample in REFUSED if sample.focus is structure]
        if structure in (StructureClass.COMMENT_PART,):
            continue  # refused for the part, not for a structure: its row is the gate's own
        assert aimed, f"{structure.value} is not editable and no sample aims a change at it"


def test_the_refusal_vocabulary_in_the_record_covers_every_reason_the_gate_gives() -> None:
    """Ten reasons, and the record prints all ten with a sample behind each."""
    text = MATRIX_RECORD.read_text(encoding="utf-8")
    printed = {
        row[0].strip("`") for row in _rows(text, "## What the gate refuses, and with what words")
    }
    assert printed == set(REFUSALS), (
        f"reasons the code gives and the record does not print: {sorted(set(REFUSALS) - printed)}; "
        f"reasons printed with no raise site: {sorted(printed - set(REFUSALS))}"
    )
    by_name = {sample.name: sample for sample in REFUSED}
    for row in _rows(text, "## What the gate refuses, and with what words"):
        reason, samples = row[0].strip("`"), row[2]
        named = re.findall(r"`([^`]+)`", samples)
        assert named, f"{reason}: the record names no sample behind it"
        for name in named:
            sample = by_name.get(name)
            assert sample is not None, f"{reason}: {name} is not a refusal sample"
            with pytest.raises(EditRefusedError) as refused:
                plan_edit(sample_bytes(sample), sample.edit)
            assert refused.value.refusal.reason == reason, (
                f"{reason}: {name} is recorded under this reason but the gate raises "
                f"{refused.value.refusal.reason}"
            )


def test_the_run_record_states_the_open_half_as_open() -> None:
    """§5.8's acceptance is half human and half advisor. Neither is faked here.

    **What each missing sentence would mean.** Without the host sentence the
    record would be claiming a dual-host result no person produced; without
    the machine-half sentence it would be reporting synthetic coverage as
    advisor use, which `LC-P3-00` §3 forbids. The real-sample loop's 42-arm
    measurement and its later human half have their own dated record; the
    substitute record must cite both measured states without back-filling a
    host observation into the substitute run.
    """
    text = RUN_RECORD.read_text(encoding="utf-8")
    assert "At this record's date the human half was **NOT RUN**" in text, (
        "the substitute record lost its dated open-half statement"
    )
    assert "real-sample loop: NOT RUN — held open pending the owner's sample" not in text, (
        "the substitute record has not followed the completed 42-arm record"
    )
    assert "LC-P3-02-real-sample-2026-11-10.md" in text, (
        "the substitute record does not cite the dated real-sample record"
    )
    assert "42/42 arms measured; complete = true" in text, (
        "the substitute record does not carry the measured machine-half state"
    )
    assert "a003a12ca9603a112e5ad962278238a978eea377a6cc1b05bed1667c947fb638" in text, (
        "the substitute record does not bind its statement to the report digest"
    )
    assert "human\ndual-host reopen: 16/16 PASS on 2026-11-16/17" in text, (
        "the substitute record has not followed the completed human half"
    )
    assert "human\ndual-host reopen: NOT RUN - held open pending the owner" not in text, (
        "the substitute record still closes the human half as NOT RUN"
    )
    real = (RECORDS / "LC-P3-02-real-sample-2026-11-10.json").read_text(encoding="utf-8")
    summary = json.loads(real)
    assert summary["complete"] is True
    assert summary["completed_arms"] == 42
    assert summary["produced"] == 14
    assert summary["refused"] == 28
    assert summary["artifact_count"] == 8
    assert (
        summary["report_sha256"]
        == "a003a12ca9603a112e5ad962278238a978eea377a6cc1b05bed1667c947fb638"
    )
    for phrase in ("PASS WITH NOTES", "the gate passed", "accepted on review"):
        assert phrase not in text, f"the record claims {phrase!r} without an independent review"
    assert "no operator" in text.lower() or "human" in text.lower(), (
        "the record does not say the reopen rows are waiting for a person"
    )


def test_the_run_record_reports_the_options_and_what_each_cost() -> None:
    """A decision basis that prints only the adopted option has not decided anything."""
    text = RUN_RECORD.read_text(encoding="utf-8")
    for option in ("surgical", "reserialize", "library", "rebuild"):
        assert option in text, f"the run record never mentions {option}"
    run = substitute_run()
    printed = {row[0].strip("`"): row for row in _rows(text, "## The four options, counted")}
    assert set(printed) == {"surgical", "reserialize", "library", "rebuild"}
    for option, numbers in ((option, option_numbers(run, option)) for option in printed):
        cells = [cell.strip().lower() for cell in printed[option][1:]]
        expected = (
            str(numbers["produced"]),
            str(numbers["refused"]),
            str(numbers["classes_identical"]),
            str(numbers["regions_identical"]),
            str(numbers["regions_respelled"]),
            "yes" if numbers["declaration_kept"] else "no",
            "yes" if numbers["entry_order_kept"] else "no",
            "yes" if numbers["marked_draft_carries_the_change"] else "no",
        )
        assert tuple(cells) == expected, (
            f"{option}: the record prints {cells}, a fresh run prints {expected}"
        )


def test_the_record_cites_hashes_and_counts_and_no_sample_text() -> None:
    """The manifest bridge: the tree cites row ids, digests, versions and counts.

    **Why a sentence of a sample would break it.** The substitute set is
    synthetic, so its words are not the corpus's words -- but the rule the
    bridge is built on is that the tree cites artifacts by digest rather than
    quoting them, and a record that starts quoting document text is a record
    that has stopped checking the digests.
    """
    text = RUN_RECORD.read_text(encoding="utf-8")
    digests = re.findall(r"\b[0-9a-f]{64}\b", text)
    assert len(digests) >= 3, "the record cites no artifact digests"
    for sentence in ("The baseline sentence stands at the head", "The caption inside the text box"):
        assert sentence not in text, f"the record quotes manuscript text: {sentence!r}"
    assert "LongPathsEnabled" in text or "260" in text, "the record ignores the path-length wall"
    assert str(MAX_PATH) in text, "the record does not state the ceiling it stayed under"


def test_the_adr_names_the_options_the_adopted_one_and_the_failure_branch() -> None:
    """§5.7 item 1: the options, what each showed, which is adopted, what a no does."""
    text = ADR.read_text(encoding="utf-8")
    for heading in (
        "## Context and concrete problem",
        "## Alternatives",
        "## Decision",
        "## Risks",
    ):
        assert heading in text, f"the ADR has no {heading!r} section"
    assert "temporary" in text.lower(), "the ADR does not label the independent copy temporary"
    assert "LC-P3-03" in text and "§7" in text, (
        "the ADR states neither dependency it sequences against"
    )
    assert "COM" in text and "ProgID" in text, (
        "the ADR does not record the owner's automation ruling"
    )
    for option in ("surgical", "reserialize", "library", "rebuild"):
        assert option in text, f"the ADR never weighs {option}"


def test_the_presence_vocabulary_covers_every_class_a_row_can_ask_for() -> None:
    """The checklist asks a person to confirm presence; every carried class has a word.

    **A class with no word is a class nobody is asked about.** The presence
    list is what turns "the table survived" into a row a person can answer,
    so each class the matrix says is carried must have one.
    """
    for structure, support in SUPPORT.items():
        if support.carried:
            assert structure in PRESENCE_BY_CLASS, (
                f"{structure.value} is claimed carried and no checklist row asks for it"
            )
    assert len(set(PRESENCE_BY_CLASS.values())) == len(PRESENCE_BY_CLASS), (
        "two carried classes share one word, so a row cannot name them apart"
    )


def test_the_sample_counts_in_the_records_match_the_corpus() -> None:
    """Every count the records print about the corpus is the corpus's own size."""
    text = RUN_RECORD.read_text(encoding="utf-8") + MATRIX_RECORD.read_text(encoding="utf-8")
    numbers = {int(match) for match in re.findall(r"(\d+) samples", text)}
    assert numbers == {len(SAMPLES)}, (
        f"the records say {sorted(numbers)} samples and the corpus holds {len(SAMPLES)}"
    )
    written = {
        int(match)
        for match in re.findall(r"(\d+)(?: of the \d+)? (?:samples )?the seam writes", text)
    }
    assert written == {len(WRITABLE)}, (
        f"the records say the seam writes {sorted(written)} and the corpus has {len(WRITABLE)}"
    )
    refused = {int(match) for match in re.findall(r"(\d+) it refuses", text)}
    assert refused == {len(REFUSED)}, (
        f"the records say the seam refuses {sorted(refused)} and the corpus has {len(REFUSED)}"
    )
    run = substitute_run()
    for sentence, observed in (
        (r"(\d+) results", len(run.results)),
        (r"(\d+) artifacts", len(run.artifacts)),
        (r"(\d+) reopen checklist\s+rows", len(reopen_rows(run, RECORDS))),
    ):
        printed = {int(match) for match in re.findall(sentence, text)}
        assert printed == {observed}, (
            f"the records say {sorted(printed)} for {sentence!r}; a fresh run says {observed}"
        )


def test_the_recorded_path_length_is_the_canonical_structural_bound(tmp_path: Path) -> None:
    """The record must name its root, parent and the measured longest path.

    A bare number cannot be watched without the root; a machine-specific root
    would make the test green on one machine and false on another. The record
    therefore names the evidence-root label and the measurement-parent length,
    while the relative artifact path is recomputed from the substitute set.
    """
    text = RUN_RECORD.read_text(encoding="utf-8")
    match = re.search(
        r"The evidence root was\s+`(?P<root>[^`]+)`\s+under a\s+"
        r"(?P<parent>\d+)-character measurement parent;\s*"
        r"its longest visible path was\s+(?P<length>\d+) characters\.",
        text,
    )
    assert match is not None, (
        "the run record does not name the evidence root, measurement parent "
        "and longest visible path in one sentence"
    )

    root_name = match["root"]
    parent = int(match["parent"])
    printed = int(match["length"])

    assert parent == _CANONICAL_PARENT_CHARS, (
        f"the record names a {parent}-character measurement parent; "
        f"the stored evidence root sits under a {_CANONICAL_PARENT_CHARS}-character parent"
    )

    run = substitute_run()
    longest_relative = _longest_relative_visible_path(run, tmp_path / root_name)
    recomputed = parent + len(_SEP) + len(root_name) + len(_SEP) + longest_relative

    assert printed == recomputed, (
        f"the record prints a {printed}-character path; the canonical structural bound is "
        f"{recomputed} = {parent} parent + separator + {len(root_name)} root + "
        f"separator + {longest_relative} longest relative artifact path"
    )

    assert recomputed < MAX_PATH, (
        f"the canonical structural bound is {recomputed} characters, "
        f"which is not below the {MAX_PATH}-character ceiling this ticket records"
    )


def test_one_tests_writes_into_its_run_are_invisible_to_the_next() -> None:
    """Two runs from one template, and a write into one is not in the other.

    **This is the witness of the copy.** Two runs are taken inside one test,
    so the witness does not depend on the order the file runs in: the first
    is written into, and the second — and the template — are asked for what
    was written.

    **Two writes, because there are two ways to copy.** An append to
    ``results`` catches a channel that hands out the template itself or one
    list to both runs. A write into a nested ``counts_before`` mapping
    catches a *shallow* copy, which shares every mutable the top level holds
    and would pass the first write while leaking the second.
    """
    first = substitute_run()
    second = substitute_run()
    template_results = len(_TEMPLATE[_template_key()].results)

    assert first is not second, "two runs are one object, so every write is shared"

    first.results.append(first.results[0])
    #: The field is typed Mapping, but the run builds it as a dict, so the
    #: cast is a statement about the constructor, not a waiver.
    cast(dict[str, int], first.results[0].counts_before)["witness-marker"] = 1

    assert len(second.results) == template_results, "the first run's write reached the second's"
    assert "witness-marker" not in second.results[0].counts_before, (
        "a shallow copy leaked the first run's write into the second's"
    )
    assert "witness-marker" not in _TEMPLATE[_template_key()].results[0].counts_before, (
        "a run's write reached the template, so every later copy carries it"
    )


def test_the_run_template_is_built_once_and_copied_per_test() -> None:
    """Asking for the run twice builds it once, and a run is a copy.

    **This is the witness of the saving, and it does not depend on the order
    the file runs in.** The counters are read around the calls this test
    makes itself: the first call may build (an earlier test may already
    have), the second must not, so the numbers it compares are deltas. A
    template an earlier test built does not make it pass or fail.

    **The mutation it is for.** Four readers each calling
    ``run_substitute_set`` — the shape measured on 2026-12-04 at about six
    seconds per call — moves the build count on the second call.
    """
    builds_before = runs_built()
    copies_before = copies_made()
    first = substitute_run()
    second = substitute_run()

    assert runs_built() - builds_before <= 1, (
        "asking for the run built the substitute set more than once"
    )
    assert copies_made() - copies_before >= 2, (
        "asking for the run twice handed out fewer than two copies"
    )
    assert first is not second, "the template was handed out instead of a copy"
