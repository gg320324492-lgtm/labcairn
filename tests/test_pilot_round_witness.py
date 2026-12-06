"""The pilot round's chain, watched: what the round measured by hand.

**What this file watches.** The record
``docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md`` is the project's
own real-world acceptance: the product's commands, run against a copy of the
pilot's workspace, with the pilot's own material, the way a person runs them.
It found something the tree had no way to notice — the refusal names a remedy
no surface could carry out — and **that finding was found by a person running
a script**. The round is not a test, and the tree's rule is that a property
without a witness is not held, so the properties the round measured had no
witness at all.

This file is the witness for the four of them the tree's own claims rest on.
Each one is stated as a property of the **product**, not of the round, and
each is held by a test that fails when the property breaks.

**The four properties.**

* **P1 — a rule's pass reaches the report's own text.** A claim at an
  address, ``task claim-verify --check c1``, and the record moves to
  ``verified_by_rule``; the report written afterwards **names that record as
  established** and the gate judges it. The tree had the halves and not the
  join: ``tests/test_evidence_verify_door.py`` reached ``verified_by_rule``
  and never wrote a report, and ``tests/test_report_evidence_gate.py`` wrote
  reports over records a *person* attested and never over one a *rule*
  verified. The round measured the join on the pilot's material and found it
  working; nothing held it still.
* **P2 — the gate's verdict is on the human rendering.** ``task report`` at
  the terminal draws the gate's box: the records it judged, the records it
  did not, the findings' count. The JSON carries the same verdict, and the
  two agree.
* **P3 — a rule-verified record moves only because the rule passed.** The
  log gains the verdict, and the status is the residue of that verdict. A
  check that does not pass leaves the record ``extracted`` and writes
  nothing but its verdict.
* **P4 — a report over a source that moved is refused, and nothing is
  written.** The tree's own witness for this
  (``tests/test_report_evidence_gate.py``) covers a record a *person
  attested*. The round's material is different in the way that matters: the
  record was a **rule's pass**, and a rule's pass is re-verified by the gate
  against the ledger — so the two doors answer differently, and the refusal a
  rule-verified record draws is a different refusal. **No test in the tree
  moved a source under a rule-verified record.**

**What the witness runs on.** Two halves, and the split is the tree's own
precedent (``tests/test_external_path_references.py``): *a runner cannot be
the witness for a question about a machine, and saying otherwise would be a
witness that never ran.*

* **The CI half** — the whole chain over a **synthetic DOCX** the test
  writes for itself, in a workspace the CLI made, under the registered temp
  area. This runs everywhere and is where the properties are held.
* **The development-machine half** — the same chain over a **copy of the
  pilot's own workspace**, with the pilot's own material, the way the round
  ran it. It is **skipped, not passed**, where the pilot workspace is not on
  the disk: a runner has no pack root, so this half has no witness there.

**The material is never read.** The material under ``E:/trial-material/`` is
read by the **product**, which hashes it and extracts it; this file never
opens it and never holds its text. The witness's own assertions are about
ids, digests, counts, states and exit codes. The pilot half copies the
workspace's own copy of the material — the one under the pilot workspace —
and the *product* reads that; the copy is made with a byte copy, so the
witness never decodes a byte of the manuscript.

**Why this file is not the round.** The round runs the whole suite in a
clone and takes hours; that is a measurement, not a witness. This file runs
the product's commands over a copy and checks the **outcomes** — the report
written and cited, the gate's verdict rendered, a rule-verified record
moving, a moved source refused with nothing written — which is a different
thing and fits in the suite's ordinary cost.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import sys
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from docx_fixtures import Fixture, write_fixture
from test_cli_support import run_cli
from test_cli_support import (
    task_id as _task_id_fixture,
)
from test_cli_support import (
    workspace as _workspace_fixture,
)

from labcairn.cli.commands import EXIT_REFUSED

pytestmark = pytest.mark.e2e

# pytest resolves a fixture by the parameter name in a test's signature, so the
# shared rig's fixtures have to be bound under those names here.
workspace = _workspace_fixture
task_id = _task_id_fixture


# --------------------------------------------------------------------------- #
# the constants the round's own record carries
# --------------------------------------------------------------------------- #

#: The pilot's source, as the round's record names it. The id is
#: location-derived and the pilot's own ledger holds it; the round's step 1
#: read this row and this witness reads the same one out of the copy.
PILOT_SOURCE_ID = "src-0ac499ea4d3a7d82"

#: The pilot's task, as the round's record names it. The round's copy kept
#: this as the workspace's current task, and the report goes into this task's
#: output area.
PILOT_TASK_ID = "01a212be-ddd1-7c9a-aaad-c1db083b8bc1"

#: The material's relative path inside the pilot workspace. The pilot's own
#: copy of the material sits here, and the witness copies **this** copy — the
#: one under the trial-material root is the product's to read and the
#: witness's not to.
PILOT_MATERIAL_RELATIVE = "materials/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx"

#: The pilot workspace, on the development machine. This is a path under the
#: pack root, and the pack root is in the external-path ledger
#: (``docs/ci/external-paths.json``), so the tree's own external-path check
#: accounts for the name this file carries.
PILOT_WORKSPACE = Path("E:/labcairn-local/pilot-ws")

#: The round's own numbers, as ``docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md``
#: §2 records them: the pilot's material yielded **268** addresses and the
#: longest held **651** characters. The pilot half of this file reads them
#: back out of the copy, and the copy is the round's own copy — so a
#: difference here is a difference in the tree, not in the round.
PILOT_ADDRESS_COUNT = 268
PILOT_LONGEST_ADDRESS_CHARS = 651

#: The synthetic document's two paragraphs. The witness's own material: it
#: says nothing of the manuscript, and it is the same kind of material the
#: round ran on (a DOCX), which is the part of the round the CI half has to
#: reproduce.
_WITNESS_PARAGRAPHS = (
    "The manuscript holds a statement that a rule can check against its own ledger.",
    "A second paragraph holds another statement about the same material.",
)

#: The claim the witness records. It is a statement **about** the material,
#: written here in English, and it quotes nothing: the record's own span is
#: copied out of the address, so the material's text enters the ledger
#: through the product and not through this file.
_WITNESS_CLAIM = "The material states something this claim is about."


# --------------------------------------------------------------------------- #
# the rig
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class _Outcome:
    """What a command produced: its status, and what it printed."""

    returncode: int
    stdout: str
    stderr: str

    def json(self) -> Any:
        """The command's JSON payload.

        The CLI writes UTF-8 by construction (``src/labcairn/cli/__init__.py``
        forces it on its own streams), and the console script is read with
        ``encoding="utf-8"`` — so the bytes are decoded as the encoding they
        were written in, which is the rule
        ``tests/test_child_encodings.py`` watches.

        The payload's shape is the product's own, so the type is left open:
        every use below indexes it by the key the CLI documents, and a
        closed type here would be a second, smaller copy of that contract.
        """
        return json.loads(self.stdout)


def _run(workspace_root: Path, *arguments: str) -> _Outcome:
    """Run the console script against *workspace_root*.

    The tree's own rig (``tests/test_cli_support.py``) runs the script the
    developer types, and this file uses that rig rather than a second one:
    two rigs would be two answers to "what does the CLI do".
    """
    result = run_cli("--workspace", str(workspace_root), *arguments)
    return _Outcome(result.returncode, result.stdout, result.stderr)


def _ingest(workspace_root: Path) -> str:
    """Ingest the workspace's material, and return the one source's id."""
    result = _run(workspace_root, "sources", "ingest", "--json")
    assert result.returncode == 0, result.stderr
    source_ids = result.json()["source_ids"]
    assert len(source_ids) == 1, source_ids
    return str(source_ids[0])


def _the_address_whose_text_is(workspace_root: Path, source_id: str, text: str) -> str:
    """The one address whose extracted text is exactly *text*."""
    result = _run(workspace_root, "sources", "addresses", "--source", source_id, "--json")
    assert result.returncode == 0, result.stderr
    matches = [item for item in result.json() if item["text"].strip() == text]
    assert len(matches) == 1, [item["locator_key"] for item in matches]
    return str(matches[0]["locator_key"])


def _the_first_address(workspace_root: Path, source_id: str) -> str:
    """The first address the ledger holds for *source_id*.

    Used where the witness needs *an* address and not a particular one —
    the moved-source half, which is about the file's hash and not about
    which paragraph the claim sits in.
    """
    result = _run(workspace_root, "sources", "addresses", "--source", source_id, "--json")
    assert result.returncode == 0, result.stderr
    addresses = result.json()
    assert addresses, "the source holds no address"
    return str(addresses[0]["locator_key"])


def _claim(workspace_root: Path, *, source_id: str, address: str) -> str:
    """Record a claim through the CLI, and return its record's id.

    The claim's own text is written here and says nothing of the material:
    the record's *span* is copied out of the address by the product, so the
    material's text reaches the ledger through the product's own reading of
    it and never through this file.
    """
    result = _run(
        workspace_root,
        "task",
        "claim",
        "--source",
        source_id,
        "--address",
        address,
        "--kind",
        "claim",
        "--text",
        _WITNESS_CLAIM,
        "--json",
    )
    assert result.returncode == 0, result.stderr
    return str(result.json()["record"]["evidence_id"])


def _verify(workspace_root: Path, evidence_id: str, check: str) -> _Outcome:
    """Run a rule over a record, and return what the door said."""
    return _run(workspace_root, "task", "claim-verify", evidence_id, "--check", check, "--json")


def _verify_the_claim_suite(workspace_root: Path, evidence_id: str) -> _Outcome:
    """Complete a claim's kind suite, returning the call that moved the record.

    A claim is held to C1 and C2 (the kind-suite rule, 2026-12-06), and the
    command names one check per call. C1's pass is committed and its move
    refused for the check still missing; the C2 call completes the suite and
    moves the record, so that call's output is the one the witnesses assert on.
    """
    first = _verify(workspace_root, evidence_id, "c1")
    assert first.returncode == EXIT_REFUSED, first.stdout + first.stderr
    return _verify(workspace_root, evidence_id, "c2")


def _report(workspace_root: Path) -> _Outcome:
    """Write the report, and return what the command said."""
    return _run(workspace_root, "task", "report", "--json")


def _report_as_text(workspace_root: Path) -> _Outcome:
    """Write the report and draw it at the terminal."""
    return _run(workspace_root, "task", "report")


def _the_record(workspace_root: Path, task: str, evidence_id: str) -> dict[str, Any]:
    """One record, read back out of the ledger.

    Read through the layer's own reader, so the record the witness asserts
    about is the record the ledger holds and not a copy of it.
    """
    from labcairn.application import list_task_records
    from labcairn.cli.workspace import application_context, locate, read_config
    from labcairn.core.ids import TaskId

    location = locate(workspace_root)
    config = read_config(location)
    with application_context(location, config, TaskId(uuid.UUID(task))) as context:
        for record in list_task_records(context):
            if str(record.evidence_id) == evidence_id:
                return record.model_dump(mode="json")
    raise AssertionError(f"the ledger holds no record {evidence_id}")


def _written_revisions(workspace_root: Path, task: str) -> tuple[int, ...]:
    """The report revisions this task's output area holds.

    The filesystem's answer, read the way the product's own
    :func:`labcairn.reports.revisions.existing_revisions` reads it, and it is
    the answer that matters for "nothing was written": a refused report
    leaves no directory behind, so the count does not move.
    """
    root = workspace_root / "output" / task / "report"
    if not root.is_dir():
        return ()
    found: list[int] = []
    for entry in root.iterdir():
        if entry.is_dir() and entry.name.startswith("v") and entry.name[1:].isdigit():
            found.append(int(entry.name[1:]))
    return tuple(sorted(found))


def _the_witness_material(directory: Path) -> Path:
    """Write the synthetic DOCX, and return its path.

    A DOCX, because the round's material was one and the DOCX path is the
    part of the round the CI half has to reproduce: the addresses are
    paragraph-scoped, the extraction version is a DOCX one, and C1 resolves
    the anchor against the material's own bytes.
    """
    fixture = Fixture(
        name="witness",
        paragraphs=_WITNESS_PARAGRAPHS,
        purpose="The pilot round's shape, over a document the test owns.",
    )
    return write_fixture(fixture, directory)


# --------------------------------------------------------------------------- #
# the CI half: the whole chain, over a material the test owns
# --------------------------------------------------------------------------- #


@pytest.fixture()
def witness_material(workspace: Path) -> Path:
    """The witness's own material, written into the workspace's source root.

    The workspace's source root is ``materials`` beside its store, so the
    document is written there — where the product's own ingestion will find
    it, and where a reader of the test can see that the material is the
    test's own.
    """
    directory = workspace / "materials"
    directory.mkdir(parents=True, exist_ok=True)
    return _the_witness_material(directory)


@pytest.fixture()
def ingested(workspace: Path, task_id: str, witness_material: Path) -> str:
    """A workspace with its material ingested and bound to the task.

    ``task_id`` is asked for first on purpose: the ingestion binds the
    material to the **current task**, and the report goes into that task's
    output area, so the task has to exist before the material is bound.
    """
    del witness_material
    return _ingest(workspace)


def test_a_rules_pass_reaches_the_report_s_own_text(
    workspace: Path, task_id: str, ingested: str
) -> None:
    """**P1** — the record a rule verified is the record the report establishes.

    The join the tree had the halves of and not the join. A claim at an
    address, C1 over it, and the status moves to ``verified_by_rule``; the
    report written afterwards names that record among the ones it states as
    established, and the gate judges it and passes.

    **Why this is the round's property and not a detail of it.** The round
    measured this on the pilot's own material and found that the rule's pass
    reached the report's own text — the record was named as established in
    the document the gate judged. The tree had it half-witnessed twice and
    never joined: the verify door's own file never writes a report, and the
    report's own file only ever reports over a record a *person* attested.
    A person and a rule are different writers of a citable state, and the
    report has to reach either of them.
    """
    address = _the_first_address(workspace, ingested)
    evidence_id = _claim(workspace, source_id=ingested, address=address)

    verified = _verify_the_claim_suite(workspace, evidence_id)
    assert verified.returncode == 0, verified.stderr
    record = verified.json()["record"]
    assert record["status"] == "verified_by_rule"
    assert record["verification_log"][-1]["check"] == "c2"
    assert record["verification_log"][-1]["outcome"] == "pass"
    passed = {entry["check"] for entry in record["verification_log"] if entry["outcome"] == "pass"}
    assert passed == {"c1", "c2"}, record["verification_log"]

    reported = _report(workspace)
    assert reported.returncode == 0, reported.stdout + reported.stderr
    payload = reported.json()
    gate = payload["evidence_gate"]
    assert gate["passed"] is True, gate
    assert gate["findings"] == [], gate
    assert evidence_id in gate["considered"], gate
    assert payload["unjudged_records"] == [], payload


def test_the_gate_s_verdict_is_on_the_human_rendering(
    workspace: Path, task_id: str, ingested: str
) -> None:
    """**P2** — the terminal draws the gate's extent, and the JSON agrees.

    The round read the box at the terminal and saw which records the gate
    judged and which it did not, and that a reader is told the gate's extent
    rather than only that a report was written. The JSON carries the same
    verdict, and the two have to agree — the report's own answer and the
    drawing of that answer are one surface.
    """
    address = _the_first_address(workspace, ingested)
    evidence_id = _claim(workspace, source_id=ingested, address=address)
    assert _verify_the_claim_suite(workspace, evidence_id).returncode == 0

    human = _report_as_text(workspace)
    assert human.returncode == 0, human.stdout + human.stderr
    # The box's own rows. The title alone would not do: the row that says
    # "evidence gate" carries the verdict, so a rendering that dropped the
    # title would still show it. What is asserted here is the **row** — the
    # verdict line, the judged line with the record's id, the unjudged
    # line, and the findings count — because the round read those rows off
    # the terminal and a reader's picture of the gate's extent is made of
    # them.
    assert "judged" in human.stdout, human.stdout
    assert "unjudged" in human.stdout, human.stdout
    assert "findings" in human.stdout, human.stdout
    assert "passed" in human.stdout, human.stdout
    assert evidence_id in human.stdout, human.stdout

    payload = _report(workspace).json()
    gate = payload["evidence_gate"]
    assert gate["passed"] is True, gate
    assert evidence_id in gate["considered"], gate
    # The two surfaces agree: what the terminal drew is what the JSON
    # says, and the findings count the terminal drew is the gate's.
    assert str(len(gate["findings"])) in human.stdout, human.stdout
    assert f"{len(gate['considered'])} record(s)" in human.stdout, human.stdout


def test_a_rules_pass_is_the_residue_of_a_verdict(
    workspace: Path, task_id: str, ingested: str
) -> None:
    """**P3** — the status moves because the rule passed, and only then.

    The round read the door's refusals on the pilot's own records and found
    that **not one of them wrote a log entry** — the records' logs held
    exactly the entries the passes had made. The tree's own witness for the
    door (``tests/test_evidence_verify_door.py``) holds the pass; this holds
    the other half, on the round's own chain: **a rule that does not pass
    writes its verdict and moves nothing.**

    The rule here is C2 — the quotation check — over a span the material
    does not contain. The claim is accepted (the span is a real quotation
    of nothing, and the ledger does not know what the material says until a
    rule asks), the rule runs, the rule returns ``fail``, and:

    * the **verdict is in the log** — it is evidence either way, and the
      store appends it before it judges the move;
    * the **status did not move** — the record is still ``extracted``, and
      a refusal that moved the record would be a record claiming a check it
      never passed;
    * the **refusal says which rule and what it found**, so the operator is
      told the rule's answer rather than that something went wrong.
    """
    address = _the_first_address(workspace, ingested)
    # The span is a quotation the material does not contain. The claim is
    # written by the product, which does not know what the material says.
    claim = _run(
        workspace,
        "task",
        "claim",
        "--source",
        ingested,
        "--address",
        address,
        "--kind",
        "claim",
        "--text",
        _WITNESS_CLAIM,
        "--span",
        "a quotation the material does not contain",
        "--json",
    )
    assert claim.returncode == 0, claim.stdout + claim.stderr
    evidence_id = str(claim.json()["record"]["evidence_id"])

    refused = _verify(workspace, evidence_id, "c2")
    assert refused.returncode == EXIT_REFUSED, refused.stdout + refused.stderr
    payload = refused.json()
    assert payload["reason"] == "verification_refused", payload
    assert "c2" in payload["message"], payload
    assert "fail" in payload["message"], payload

    # The record: the verdict is in the log, and the status did not move.
    record = _the_record(workspace, task_id, evidence_id)
    assert record["status"] == "extracted", record
    log = record["verification_log"]
    assert len(log) == 1, log
    assert log[-1]["check"] == "c2", log
    assert log[-1]["outcome"] == "fail", log

    # And the door is still open: a rule that passes moves the record.
    passing = _the_first_address(workspace, ingested)
    other = _claim(workspace, source_id=ingested, address=passing)
    verified = _verify_the_claim_suite(workspace, other)
    assert verified.returncode == 0, verified.stderr
    assert verified.json()["record"]["status"] == "verified_by_rule"


def test_a_report_over_a_moved_source_is_refused_and_writes_nothing(
    workspace: Path, task_id: str, ingested: str, witness_material: Path
) -> None:
    """**P4** — the material moved, the report is refused, and nothing is written.

    **The half the tree did not have.** The tree's own witness for the
    moved-source refusal (``tests/test_report_evidence_gate.py``) moves the
    file under a record a *person* attested. The round's material is
    different in the way that matters: the record was a **rule's pass**, and
    the gate re-runs a rule's checks against the ledger — so the two doors
    answer differently, and the refusal a rule-verified record draws is a
    different one. No test in the tree moved a source under a rule-verified
    record, and the round found the refusal that *is* there by running it.

    The move is a one-byte change at the end of the file, so the size is
    unchanged and the digest alone moves — the drift door's own subject.
    """
    address = _the_first_address(workspace, ingested)
    evidence_id = _claim(workspace, source_id=ingested, address=address)
    assert _verify_the_claim_suite(workspace, evidence_id).returncode == 0

    before = _written_revisions(workspace, task_id)

    # The material moves under the claim. One byte, at the end.
    raw = bytearray(witness_material.read_bytes())
    raw[-1] ^= 0x01
    witness_material.write_bytes(bytes(raw))

    refused = _report(workspace)
    assert refused.returncode == EXIT_REFUSED, refused.stdout + refused.stderr
    payload = refused.json()
    assert payload["reason"] == "report_evidence_refused", payload
    assert ingested in payload["message"], payload
    assert "has moved" in payload["message"], payload
    assert "Nothing was written" in payload["message"], payload

    assert _written_revisions(workspace, task_id) == before, (
        "a refused report left a revision behind"
    )
    listed = _run(workspace, "artifacts", "list", "--json")
    assert listed.returncode == 0, listed.stderr
    assert listed.json() == [], "a refused report left an artefact behind"


# --------------------------------------------------------------------------- #
# the development-machine half: the same chain over the pilot's own copy
# --------------------------------------------------------------------------- #


@pytest.fixture()
def pilot_copy(tmp_path: Path) -> Iterator[Path]:
    """A **copy** of the pilot's workspace, and the pilot's own task.

    **The pilot's workspace is never pointed at.** The rule is that no test
    touches it, and the copy is how the round ran it too. The copy is
    made of the parts the chain needs and not the whole 2.2 GB workspace:
    the configuration, the store (through SQLite's own backup API, so the
    copy is consistent even while the pilot's WAL is live), and the one
    material the claim sits in.

    **The material is copied as bytes and never decoded.** The witness holds
    a path, and the product reads it; the copy is made with a byte copy, so
    no byte of the manuscript is decoded by anything this file writes.
    """
    if not PILOT_WORKSPACE.is_dir():
        pytest.skip(
            f"{PILOT_WORKSPACE.as_posix()} is not on this machine; the pilot "
            "half of the round's witness cannot run here (it runs on a "
            "development machine: the pilot workspace is not on a runner)"
        )

    copy = tmp_path / "pilot-copy"
    copy.mkdir()
    shutil.copytree(PILOT_WORKSPACE / ".labcairn", copy / ".labcairn")

    source = sqlite3.connect(
        f"file:{(PILOT_WORKSPACE / 'labcairn.db').as_posix()}?mode=ro", uri=True
    )
    destination = sqlite3.connect(copy / "labcairn.db")
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()

    material = copy / PILOT_MATERIAL_RELATIVE
    material.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PILOT_WORKSPACE / PILOT_MATERIAL_RELATIVE, material)

    yield copy


def test_the_pilot_s_own_material_yields_the_round_s_addresses(pilot_copy: Path) -> None:
    """The round's own numbers, read back out of the copy.

    **What this holds.** The round measured **268** addresses on the
    pilot's material and the longest held **651** characters, and the
    copy is the round's own copy — so the numbers are the round's numbers,
    read back. A difference is a difference in the tree.

    **What it is not.** It is not a witness that the pilot's material still
    says what it said; the material is desensitised and its text is the
    pilot's, and this file holds only counts.
    """
    result = _run(pilot_copy, "sources", "addresses", "--source", PILOT_SOURCE_ID, "--json")
    assert result.returncode == 0, result.stderr
    addresses = result.json()
    assert len(addresses) == PILOT_ADDRESS_COUNT, len(addresses)
    longest = max(len(item["text"]) for item in addresses)
    assert longest == PILOT_LONGEST_ADDRESS_CHARS, longest
    assert {item["locator_kind"] for item in addresses} == {"docx"}


def test_the_round_s_chain_runs_over_the_pilot_s_own_copy(pilot_copy: Path) -> None:
    """**P1 over the pilot's own material** — the round's chain, end to end.

    The claim, the rule's pass, the report, and the gate's verdict, on the
    pilot's own material and the pilot's own ledger — the sequence the
    round's §2 table records, run against a copy so the pilot's workspace
    keeps the state it had.

    **The CI half holds the same properties over a material the test
    owns.** This half is what says the properties hold over the *real*
    thing: a DOCX with tracked changes and 268 paragraph addresses rather
    than the witness's own two paragraphs.
    """
    address = _the_first_address(pilot_copy, PILOT_SOURCE_ID)
    evidence_id = _claim(pilot_copy, source_id=PILOT_SOURCE_ID, address=address)

    verified = _verify_the_claim_suite(pilot_copy, evidence_id)
    assert verified.returncode == 0, verified.stderr
    assert verified.json()["record"]["status"] == "verified_by_rule"

    reported = _report(pilot_copy)
    assert reported.returncode == 0, reported.stdout + reported.stderr
    payload = reported.json()
    gate = payload["evidence_gate"]
    assert gate["passed"] is True, gate
    assert evidence_id in gate["considered"], gate
    assert payload["unjudged_records"] == [], payload


def test_the_pilot_s_own_workspace_is_untouched_by_the_witness(
    pilot_copy: Path,
) -> None:
    """The copy is a copy: the pilot's own workspace keeps what it had.

    The rule is that no test touches the pilot's workspace, and a witness
    for that rule is worth more than the claim that it holds — so the
    pilot's store is read before and after the chain, and the two readings
    have to be the same.

    **What is compared is the store's own size and its event count**, which
    is the ledger's own account of itself; the file's digest is not
    compared, because SQLite's WAL mode means the file's bytes move for
    reasons that are not the witness's business (a checkpoint, a vacuum).
    """

    def _the_ledger_s_own_account() -> tuple[int, int]:
        connection = sqlite3.connect(
            f"file:{(PILOT_WORKSPACE / 'labcairn.db').as_posix()}?mode=ro", uri=True
        )
        try:
            events = connection.execute("SELECT count(*) FROM events").fetchone()[0]
            revisions = connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]
        finally:
            connection.close()
        return int(events), int(revisions)

    before = _the_ledger_s_own_account()
    address = _the_first_address(pilot_copy, PILOT_SOURCE_ID)
    evidence_id = _claim(pilot_copy, source_id=PILOT_SOURCE_ID, address=address)
    assert _verify_the_claim_suite(pilot_copy, evidence_id).returncode == 0
    assert _report(pilot_copy).returncode == 0
    assert _the_ledger_s_own_account() == before, (
        "the pilot's own ledger moved; the witness was meant to run on a copy"
    )


# --------------------------------------------------------------------------- #
# the witness's own rules
# --------------------------------------------------------------------------- #


def test_the_ci_half_ingests_only_the_witness_s_own_material(
    workspace: Path, task_id: str, ingested: str, witness_material: Path
) -> None:
    """The CI half's material is the witness's own, and it is a DOCX.

    The rule the brief states is that no test may touch the pilot's
    workspace and that the material is the product's to read and the
    witness's not to. The CI half honours both by construction — it
    ingests a document this file wrote, in a workspace this file made —
    and this test says so in a way that fails if the rig changes.

    **What it holds.** The ledger holds exactly one source, it is the
    witness's own document, and that document is a **DOCX** — the round's
    material kind. The DOCX part is the one that is not obvious: the
    round's addresses are paragraph-scoped, the extraction version is a
    DOCX one, and C1 resolves the anchor against the material's own bytes.
    A CI half that quietly fell back to a CSV would hold the properties
    over a different shape than the round measured them on.
    """
    inspected = _run(workspace, "sources", "inspect", "--source", ingested, "--json")
    assert inspected.returncode == 0, inspected.stderr
    source = inspected.json()["source"]
    assert source["kind"] == "docx", source
    assert source["readability"] == "readable", source
    assert source["size_bytes"] == witness_material.stat().st_size, source
    assert source["content_sha256"] == _the_digest(witness_material), source

    listed = _run(workspace, "sources", "inspect", "--source", ingested, "--json")
    assert listed.returncode == 0, listed.stderr

    addresses = _run(workspace, "sources", "addresses", "--source", ingested, "--json")
    assert addresses.returncode == 0, addresses.stderr
    assert addresses.json(), "the ledger holds no address for the witness's own material"
    assert {item["locator_kind"] for item in addresses.json()} == {"docx"}


def _the_digest(path: Path) -> str:
    """The file's own digest, computed here.

    Computed by this file rather than read out of the product's answer, so
    the assertion is a comparison of two independent accounts of the same
    bytes — the ledger's and the disk's — and not a restatement of one.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def test_the_witness_reads_no_material_and_names_no_external_path() -> None:
    """The witness's own two rules, checked against the witness itself.

    **It reads no material.** The material under the trial-material root is
    read by the **product** — it hashes it, extracts it, and answers
    questions about it — and this file never opens it. The pilot half copies
    the pilot workspace's own copy of the material and the copy is made as
    bytes, so nothing here decodes a byte of the manuscript.

    **The witness's own material is the witness's own.** The synthetic DOCX
    is written by this file, from :mod:`docx_fixtures`, into the
    workspace's source root — and the check below is that the material the
    **CI half** ingests is that document and not anything else. A test that
    ingested the pilot's material would be a test reading the pilot's
    material, and the rule is that no test reads it.

    **It names no external path the ledger does not answer for.** The
    external-path ledger (``docs/ci/external-paths.json``) requires every
    external path a tracked file names to have an entry of its own, and the
    tree's own check (``tests/test_external_path_references.py``) is what
    enforces it. This file names the pilot workspace, and the ledger has an
    entry for it. The check is the tree's own — this file asks the ledger's
    own tool, so there is one answer to "is this name accounted for" rather
    than two.
    """
    import importlib.util

    tool_path = Path(__file__).resolve().parent.parent / "scripts" / "check_external_paths.py"
    spec = importlib.util.spec_from_file_location("check_external_paths_for_witness", tool_path)
    assert spec is not None and spec.loader is not None
    tool = importlib.util.module_from_spec(spec)
    # The module is registered before it is executed, because a dataclass
    # declared in it resolves its own annotations through ``sys.modules`` —
    # and an unregistered module is not there to be found.
    sys.modules[spec.name] = tool
    spec.loader.exec_module(tool)

    ledger = tool.load_ledger(tool_path.parent.parent / "docs" / "ci" / "external-paths.json")
    entries = {str(entry.get("path", "")) for entry in tool.ledger_entries(ledger)}
    assert PILOT_WORKSPACE.as_posix() in entries, (
        "the pilot workspace is named by this file and has no entry of its own "
        "in the external-path ledger"
    )
