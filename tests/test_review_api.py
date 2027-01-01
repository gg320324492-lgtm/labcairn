"""The review workbench's API, witnessed end to end against real bytes.

The workbench's three columns read one round: the opinions (left), the
manuscript (middle), and the suggestions with their verdicts (right). What
this file witnesses is the seam between that workbench and the binding —
**the opinions read with their suggestion and their decision as separate
records, the manuscript read in the feedback reader's own numbering, a
verdict refused on nothing, and the apply step reading the approved set
from the store** — with a real commented DOCX on disk and no provider call.

The fixture is the binding's own three-case sample, so an opinion the
service reads here is the opinion the binding's own witnesses read — one
sample, two surfaces.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import zipfile
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from binding_support import (
    EDITABLE_TEXT,
    MODEL_AUTHOR,
    MOMENT,
    PARAGRAPH_TEXT,
    ROOT_ID,
    SECOND_PARAGRAPH_TEXT,
    SOURCE_KEY,
    BindingFixture,
    allow_all,
    build_binding_fixture,
    feedback_id_of,
)
from docx_fixtures import Fixture, write_fixture
from fastapi.testclient import TestClient
from sqlalchemy import select
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.api.app import create_app
from labcairn.application import review as review_application
from labcairn.application.context import ApplicationContext
from labcairn.application.papers import ProjectRequest, record_project
from labcairn.application.refusal import ApplicationRefusal, ApplicationRefusedError
from labcairn.application.tasks import create_task
from labcairn.core.ids import SourceId
from labcairn.db.materials import put_source
from labcairn.db.models import ArtifactRow, EventRow, ModelSuggestionRunRow, PaperVersionRow
from labcairn.material import ooxml
from labcairn.material.ingest import ingest_bytes
from labcairn.material.walk import _stable_source_id
from labcairn.papers import feedback as feedback_module
from labcairn.papers.binding import ReviewVerdict
from labcairn.papers.feedback import record_feedback
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.policy import Permission, PermissionPolicy, Rule
from labcairn.workspace.roots import Workspace

pytestmark = pytest.mark.integration

env = _shared_env


#: The approvals' expiry — an hour past the **real** clock, taken at the
#: call, not at the import. The apply round runs through the service, whose
#: clock is the wall clock, and a window anchored to the fixture's fixed
#: moment would already be closed. A module-level constant would go stale in
#: a long suite — the whole tree ran for over an hour once, and every apply
#: in this file met a window that had closed while earlier tests ran — so
#: the window is computed where the apply asks for it.
def _window() -> datetime:
    """An approval window that outlives this call, from the real clock."""
    return datetime.now(UTC) + timedelta(hours=1)


def _record_comments(fixture: BindingFixture) -> None:
    """Record the sample's comments through the product's own door.

    **The import precedes the review.** The workbench reads the opinions
    the import recorded; it does not record them itself — a read that wrote
    would be a side effect hiding in a GET. This is the same door the
    binding's open and the trial's import step walk.

    **And the fixture's session ends its transaction here.** Every read
    takes SQLite's write lock under ``BEGIN IMMEDIATE``, and the fixture's
    session outlives the requests — so the transaction is ended before the
    service's forked sessions ask for the lock, the same courtesy
    ``tests/test_api.py``'s own setup extends.
    """
    record_feedback(
        fixture.context,
        project_id=fixture.project_id,
        version_id=fixture.version_id,
        now=MOMENT,
    )
    fixture.context.store.session.commit()


def _feedback_id(fixture: BindingFixture, comment_id: str) -> str:
    """The opinion's id, with the fixture's transaction ended after it."""
    found = feedback_id_of(fixture, comment_id)
    fixture.context.store.session.commit()
    return found


@pytest.fixture
def fixture(env: StoreEnv, tmp_path: Path) -> BindingFixture:
    return build_binding_fixture(env.store(), tmp_path / "workspace")


class _NoEvents:
    """An event source that serves nothing: the review routes do not stream.

    It satisfies the ``EventSource`` protocol's shape, and it is never
    reached — the review witnesses call no stream route. A stream call
    would be a test of a route this file does not exercise, and the
    service's own unwired refusal is what a stream caller would meet.
    """

    def page(self, session: Any, request: Any) -> Any:
        raise NotImplementedError("the review witnesses read no event stream")


@pytest.fixture
def client(fixture: BindingFixture) -> Iterator[tuple[TestClient, str]]:
    """A client for the service, with the fixture's context behind it."""
    context: ApplicationContext = fixture.context
    app = create_app(context, event_source=_NoEvents())
    with TestClient(app) as wired:
        session = wired.get("/session")
        assert session.status_code == 200
        token = str(session.json()["token"])
        yield wired, token


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _opinions(client: TestClient, token: str, fixture: BindingFixture) -> list[dict[str, Any]]:
    response = client.get(
        "/review/opinions",
        params={"project_id": fixture.project_id, "version_id": fixture.version_id},
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    return list(response.json()["opinions"])


def _manuscript(client: TestClient, token: str, fixture: BindingFixture) -> dict[str, Any]:
    response = client.get(
        "/review/manuscript",
        params={"project_id": fixture.project_id, "version_id": fixture.version_id},
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def _store_suggestion(
    client: TestClient,
    token: str,
    fixture: BindingFixture,
    feedback_id: str,
    *,
    paragraph: int = 1,
    old_text: str = PARAGRAPH_TEXT,
) -> dict[str, Any]:
    body = {
        "project_id": fixture.project_id,
        "version_id": fixture.version_id,
        "feedback_id": feedback_id,
        "part": "word/document.xml",
        "paragraph": paragraph,
        "old_text": old_text,
        "new_text": old_text.replace("estimates", "re-estimates"),
        "author": MODEL_AUTHOR,
    }
    response = client.post("/review/suggestion", json=body, headers=_headers(token))
    assert response.status_code == 201, response.text
    return dict(response.json())


# --------------------------------------------------------------------------- #
# the opinion read
# --------------------------------------------------------------------------- #


def test_every_opinion_is_listed_with_its_state(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The three-case sample lands in the binding's own vocabulary.

    **An opinion the chain holds is an opinion the read carries**, whatever
    its state: the editable comment is located, the unplaceable one is an
    uncertain location with its anchor's own status carried beside it. An
    opinion absent from this list would be an opinion the workbench cannot
    show, which is the one outcome the binding exists to make impossible.
    """
    _record_comments(fixture)
    wired, token = client
    opinions = _opinions(wired, token, fixture)
    assert len(opinions) == 3
    by_text = {opinion["comment_text"]: opinion for opinion in opinions}
    assert by_text[EDITABLE_TEXT]["location_state"] == "located"
    unplaceable = by_text["This whole section needs work."]
    assert unplaceable["location_state"] == "uncertain_location"
    assert unplaceable["anchor_status"] == "unknown"
    assert unplaceable["anchor_reason"]


def test_a_suggestion_and_its_decision_are_separate_records(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The stored proposal and the stored verdict travel as separate fields.

    **ADR-0016's rule, at the surface.** Before either is written both are
    ``None``; after the suggestion is written only ``suggestion`` is set; a
    pending verdict fills ``decision`` without touching ``suggestion``. A
    reader who wants the model's words reads one field; a reader who wants
    the reviewer's reads the other; neither says anything about the other.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    (opinion,) = [o for o in _opinions(wired, token, fixture) if o["feedback_id"] == feedback_id]
    assert opinion["suggestion"] is None
    assert opinion["decision"] is None

    stored = _store_suggestion(wired, token, fixture, feedback_id)
    assert stored["old_text"] == PARAGRAPH_TEXT
    (opinion,) = [o for o in _opinions(wired, token, fixture) if o["feedback_id"] == feedback_id]
    assert opinion["suggestion"]["new_text"] != opinion["suggestion"]["old_text"]
    assert opinion["decision"] is None

    response = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": "pending",
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    (opinion,) = [o for o in _opinions(wired, token, fixture) if o["feedback_id"] == feedback_id]
    assert opinion["decision"]["verdict"] == "pending"
    assert opinion["decision"]["operator"] == "Dr. Chen"
    # **The suggestion did not move.** A verdict is a read of the proposal,
    # never a write to it.
    assert opinion["suggestion"]["old_text"] == stored["old_text"]


def test_the_opinion_read_names_the_chain_states(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The response states travel with the opinion they belong to.

    The chain's judgements are the fourth fact the workbench renders; a
    read that omitted them would send the workbench back to
    ``/trajectory`` for a second answer to a question this read already
    holds.
    """
    _record_comments(fixture)
    wired, token = client
    for opinion in _opinions(wired, token, fixture):
        assert isinstance(opinion["response_states"], list)


# --------------------------------------------------------------------------- #
# the manuscript read
# --------------------------------------------------------------------------- #


def _paragraph_blocks(manuscript: dict[str, Any]) -> list[dict[str, Any]]:
    """The manuscript's paragraph blocks, in document order."""
    return [
        block["paragraph"] for block in manuscript["blocks"] if block["block_kind"] == "paragraph"
    ]


def _block_for_anchor(manuscript: dict[str, Any], anchor: int) -> dict[str, Any] | None:
    """The visible block an opinion's canonical anchor names, if any."""
    blocks: list[dict[str, Any]] = manuscript["blocks"]
    for block in blocks:
        if block["block_kind"] == "paragraph":
            paragraph: dict[str, Any] = block["paragraph"]
            if paragraph["index"] == anchor:
                return block
        elif anchor in block["table"]["paragraphs"]:
            return block
    return None


def test_the_manuscript_is_read_in_the_anchor_numbering(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The paragraphs are 1-based, in document order, and the anchor matches.

    The workbench joins an opinion's ``anchor_paragraph`` to a manuscript
    block's canonical ``index`` (or a table's ``paragraphs``) — so the two
    must be the same numbering. The chain stores the reader's 0-based
    index, so the read converts it at the boundary; this witness holds the
    conversion by naming, for each located opinion, the block its anchor's
    text was cut from. **What makes it red:** serving the stored number
    verbatim — the first comment's anchor is 0, and no paragraph of the
    read is.
    """
    _record_comments(fixture)
    wired, token = client
    manuscript = _manuscript(wired, token, fixture)
    assert manuscript["project_id"] == fixture.project_id
    assert manuscript["version_id"] == fixture.version_id
    assert manuscript["sha256"]
    paragraphs = _paragraph_blocks(manuscript)
    assert [p["index"] for p in paragraphs] == [1, 2, 3]
    assert [p["number"] for p in paragraphs] == [1, 2, 3]
    assert paragraphs[0]["text"] == PARAGRAPH_TEXT

    opinions = _opinions(wired, token, fixture)
    located = [o for o in opinions if o["location_state"] == "located"]
    assert located, "the sample carries a located opinion"
    for opinion in located:
        anchor = opinion["anchor_paragraph"]
        block = _block_for_anchor(manuscript, anchor)
        assert block is not None, (
            "the served anchor is the workbench's 1-based index; the chain's own "
            "row is 0-based, and serving it raw would put a paragraph the "
            "manuscript read does not name in front of the desk"
        )
        text = (
            block["paragraph"]["text"]
            if block["block_kind"] == "paragraph"
            else "\n".join(cell["text"] for row in block["table"]["rows"] for cell in row["cells"])
        )
        assert opinion["anchor_text"] in text, (
            "the anchor's number names the paragraph its text was cut from"
        )


#: The WordprocessingML namespace the headed manuscript below is written in.
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _headed_docx() -> bytes:
    """A ``.docx`` whose paragraphs carry heading styles, as real bytes.

    The sample the fixture binds has no heading in it, so a route that only
    ever answers the sample can only ever show body text. This is the
    smallest document that makes the difference visible: a heading at each
    of two levels, with a body paragraph under each.
    """
    paragraphs = (
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
        "<w:r><w:t>Introduction</w:t></w:r></w:p>"
        f"<w:p><w:r><w:t>{PARAGRAPH_TEXT}</w:t></w:r></w:p>"
        '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>'
        "<w:r><w:t>Methods</w:t></w:r></w:p>"
        f"<w:p><w:r><w:t>{SECOND_PARAGRAPH_TEXT}</w:t></w:r></w:p>"
    )
    document = f'<w:document xmlns:w="{_W}"><w:body>{paragraphs}</w:body></w:document>'
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Override PartName="/word/document.xml" ContentType="'
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
        '"/></Types>'
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("word/document.xml", document)
    return buffer.getvalue()


def _add_docx_version(fixture: BindingFixture, *, key: str, data: bytes, version_id: str) -> str:
    """A second version of the fixture's project, from the given bytes.

    The source row and the version row are written through the writers the
    fixture itself uses, against the same project, so the route reads this
    version the way it reads the sample.
    """
    path = fixture.source_dir / key
    path.write_bytes(data)
    session = fixture.context.store.session
    ingested = ingest_bytes(
        path.read_bytes(),
        relative_path=f"materials/{key}",
        display_name=key,
        ingested_at=MOMENT,
        source_id=_stable_source_id(ROOT_ID, key),
    )
    put_source(session, ingested.source)
    session.commit()
    session.add(
        PaperVersionRow(
            version_id=version_id,
            project_id=fixture.project_id,
            source_id=str(ingested.source.source_id),
            source_content_sha256=ingested.source.content_sha256,
            version_label_raw=key,
            stage_candidate="advisor_reviewed",
            status="resolved",
            created_at=MOMENT,
        )
    )
    session.commit()
    return version_id


def _add_headed_version(fixture: BindingFixture) -> str:
    """A second version of the fixture's project, whose bytes carry headings."""
    return _add_docx_version(
        fixture, key="headed.docx", data=_headed_docx(), version_id="ver-headed"
    )


def _structured_docx() -> bytes:
    """A ``.docx`` with a heading, a blank paragraph, captions and a table.

    The table's cells are ``w:p`` elements in the file, so the canonical
    paragraph list counts them; the manuscript read groups them into one
    table block and skips the blank paragraph, numbering the visible blocks
    continuously.
    """
    body = (
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
        "<w:r><w:t>Introduction</w:t></w:r></w:p>"
        f"<w:p><w:r><w:t>{PARAGRAPH_TEXT}</w:t></w:r></w:p>"
        "<w:p/>"
        "<w:p><w:r><w:t>表1 餐厨沼渣的初始理化性质</w:t></w:r></w:p>"
        "<w:p><w:r><w:t>Tab. 1 Initial physicochemical properties</w:t></w:r></w:p>"
        "<w:tbl>"
        "<w:tr>"
        "<w:tc><w:p><w:r><w:t>指标</w:t></w:r></w:p></w:tc>"
        "<w:tc><w:p><w:r><w:t>检测值</w:t></w:r></w:p></w:tc>"
        "</w:tr>"
        "<w:tr>"
        "<w:tc><w:p><w:r><w:t>全氮 (TN)</w:t></w:r></w:p></w:tc>"
        "<w:tc><w:p><w:r><w:t>4.87%</w:t></w:r></w:p></w:tc>"
        "</w:tr>"
        "</w:tbl>"
        f"<w:p><w:r><w:t>{SECOND_PARAGRAPH_TEXT}</w:t></w:r></w:p>"
        "<w:p/>"
        "<w:p><w:r><w:t>References</w:t></w:r></w:p>"
    )
    document = f'<w:document xmlns:w="{_W}"><w:body>{body}</w:body></w:document>'
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Override PartName="/word/document.xml" ContentType="'
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
        '"/></Types>'
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("word/document.xml", document)
    return buffer.getvalue()


def test_the_manuscript_route_carries_the_heading_level(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """``GET /review/manuscript`` answers each paragraph with the level the file gave it.

    **What breaks it:** a route that drops the field, or a model that does
    not carry it. The desk would then be asked to draw an outline from a
    wire that has nothing to draw one from, and the refusal would be
    silent: every paragraph would read as body text.
    """
    version_id = _add_headed_version(fixture)
    wired, token = client
    response = wired.get(
        "/review/manuscript",
        params={"project_id": fixture.project_id, "version_id": version_id},
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    paragraphs = _paragraph_blocks(response.json())
    assert [(p["index"], p["number"], p["heading_level"]) for p in paragraphs] == [
        (1, 1, 1),
        (2, 2, None),
        (3, 3, 2),
        (4, 4, None),
    ]
    assert paragraphs[1]["text"] == PARAGRAPH_TEXT


def test_a_manuscript_with_no_headings_carries_no_level(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The sample's three paragraphs are body text, and each says so with ``null``.

    **What breaks it:** a reader that fabricates a level where the file
    gives none. Three body paragraphs would arrive as three headings, and
    the desk would draw an outline of nothing — the column of numbers the
    design refused.
    """
    # The fixture's session ends its transaction here, before the service's
    # forked sessions ask for the write lock.
    fixture.context.store.session.commit()
    wired, token = client
    manuscript = _manuscript(wired, token, fixture)
    assert [p["heading_level"] for p in _paragraph_blocks(manuscript)] == [None, None, None]


def test_the_manuscript_groups_tables_and_skips_blank_paragraphs(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """A table is one block, a blank paragraph is not drawn, and numbers are continuous.

    **What breaks it:** flattening every ``w:p`` into a paragraph — the
    table's cells become separate numbered lines and the blank paragraph
    leaves a gap in the numbering. The canonical ``index`` still counts
    every ``w:p`` so stored anchors keep naming the paragraph they were
    written against; the visible ``number`` is continuous over the blocks
    the desk draws.
    """
    version_id = _add_docx_version(
        fixture,
        key="structured.docx",
        data=_structured_docx(),
        version_id="ver-structured",
    )
    wired, token = client
    response = wired.get(
        "/review/manuscript",
        params={"project_id": fixture.project_id, "version_id": version_id},
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    blocks = response.json()["blocks"]
    assert [block["block_kind"] for block in blocks] == [
        "paragraph",
        "paragraph",
        "paragraph",
        "paragraph",
        "table",
        "paragraph",
        "paragraph",
    ]
    numbers = [
        block["paragraph"]["number"]
        if block["block_kind"] == "paragraph"
        else block["table"]["number"]
        for block in blocks
    ]
    assert numbers == [1, 2, 3, 4, 5, 6, 7]
    paragraphs = _paragraph_blocks(response.json())
    assert [p["index"] for p in paragraphs] == [1, 2, 4, 5, 10, 12]
    assert all(p["text"].strip() for p in paragraphs)
    assert [p["caption"] for p in paragraphs] == [False, False, True, True, False, False]
    table = next(block["table"] for block in blocks if block["block_kind"] == "table")
    assert table["index"] == 6
    assert table["number"] == 5
    assert table["paragraphs"] == [6, 7, 8, 9]
    assert [[cell["text"] for cell in row["cells"]] for row in table["rows"]] == [
        ["指标", "检测值"],
        ["全氮 (TN)", "4.87%"],
    ]


def test_a_repeat_manuscript_read_parses_the_document_once(
    fixture: BindingFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two reads of the same verified bytes parse the DOCX once."""
    review_application.clear_manuscript_caches()
    calls = 0
    original = ooxml.read_document

    def counting(data: bytes) -> Any:
        nonlocal calls
        calls += 1
        return original(data)

    monkeypatch.setattr(ooxml, "read_document", counting)
    first = review_application.read_review_manuscript(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    second = review_application.read_review_manuscript(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    assert calls == 1
    assert second == first
    paragraphs = review_application.read_manuscript_paragraphs(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    assert paragraphs == (
        PARAGRAPH_TEXT,
        SECOND_PARAGRAPH_TEXT,
        "The discussion collects the threads.",
    )
    assert calls == 1


def test_a_drifted_manuscript_still_refuses_after_a_cached_read(
    fixture: BindingFixture,
) -> None:
    """A changed file refuses before the cache can answer with the old parse."""
    review_application.clear_manuscript_caches()
    first = review_application.read_review_manuscript(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    assert first.blocks
    fixture.manuscript.write_bytes(fixture.manuscript.read_bytes() + b"\n")
    with pytest.raises(ApplicationRefusedError) as caught:
        review_application.read_review_manuscript(
            fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
        )
    assert caught.value.reason is ApplicationRefusal.CHAIN_MATERIAL_DRIFTED
    with pytest.raises(ApplicationRefusedError) as caught_paragraphs:
        review_application.read_manuscript_paragraphs(
            fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
        )
    assert caught_paragraphs.value.reason is ApplicationRefusal.CHAIN_MATERIAL_DRIFTED


def test_the_manuscript_cache_is_bounded_and_evicts_the_oldest(
    fixture: BindingFixture, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The cache holds a bounded number of entries and evicts the oldest."""
    review_application.clear_manuscript_caches()
    variants: list[bytes] = []
    for index in range(review_application._MANUSCRIPT_CACHE_SIZE + 1):
        path = write_fixture(
            Fixture(name=f"variant-{index}", paragraphs=(f"Paragraph {index}.",)),
            tmp_path / f"variant-{index}",
        )
        variants.append(path.read_bytes())
    current = {"data": variants[0]}

    def fake_read_material(context: Any, version_id: str, *, resource: Any = None) -> bytes:
        del context, version_id, resource
        return current["data"]

    monkeypatch.setattr(feedback_module, "_read_material", fake_read_material)
    calls = 0
    original = ooxml.read_document

    def counting(data: bytes) -> Any:
        nonlocal calls
        calls += 1
        return original(data)

    monkeypatch.setattr(ooxml, "read_document", counting)
    for data in variants:
        current["data"] = data
        review_application.read_review_manuscript(
            fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
        )
    assert calls == len(variants)
    current["data"] = variants[-1]
    review_application.read_review_manuscript(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    assert calls == len(variants), "the newest entry was evicted instead of the oldest"
    current["data"] = variants[0]
    review_application.read_review_manuscript(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    assert calls == len(variants) + 1, "the oldest entry stayed in the cache past the bound"


def test_the_manuscript_cache_does_not_cross_workspaces(
    fixture: BindingFixture, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The same bytes in another workspace are parsed for that workspace."""
    review_application.clear_manuscript_caches()
    calls = 0
    original = ooxml.read_document

    def counting(data: bytes) -> Any:
        nonlocal calls
        calls += 1
        return original(data)

    monkeypatch.setattr(ooxml, "read_document", counting)
    first = review_application.read_review_manuscript(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    other_root = tmp_path / "other-workspace"
    other_materials = other_root / "materials"
    other_materials.mkdir(parents=True)
    (other_materials / SOURCE_KEY).write_bytes(fixture.manuscript.read_bytes())
    other_workspace = Workspace.bind(
        other_root, task_id=fixture.context.task_id, source_dirs=(other_materials,)
    )
    other_context = replace(fixture.context, workspace=other_workspace)
    second = review_application.read_review_manuscript(
        other_context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    assert calls == 2
    assert second == first


# --------------------------------------------------------------------------- #
# the decision write
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("verdict", ["accepted", "partly_accepted"])
def test_an_acceptance_without_a_suggestion_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture, verdict: str
) -> None:
    """A verdict on nothing is refused, not recorded.

    **Reviewing a proposal nobody made would be a decision about nothing** —
    the record would say a decision was made, and nothing was behind it. The
    refusal is the layer's own vocabulary, so the surface renders the same
    two fields it renders for every other refusal.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    response = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": verdict,
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    assert response.status_code == 403
    payload = response.json()
    assert payload["reason"] == "arguments_invalid"
    assert "no stored suggestion" in payload["message"]


def test_a_verdict_on_an_unknown_opinion_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The chain holds the opinions; a verdict about another one decides nothing."""
    _record_comments(fixture)
    wired, token = client
    response = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": "fb-does-not-exist",
            "verdict": "rejected",
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    assert response.status_code == 403
    assert response.json()["reason"] == "chain_feedback_not_found"


def test_a_verdict_outside_the_vocabulary_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The four words are closed; a fifth is a typo, and a typo is loud."""
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    response = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": "maybe",
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    # **The vocabulary is the contract's `Literal`.** A word outside the four
    # is refused at the wire, before the layer is reached — 422, the same
    # answer a typo'd field name would get.
    assert response.status_code == 422


def test_a_revised_verdict_stands_alone(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The store holds the verdict that stands, not the history of the asks.

    **One row per opinion.** A reviewer who revises writes the row again;
    the read then answers with the revision, and the apply step applies
    what the read answers.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    _store_suggestion(wired, token, fixture, feedback_id)
    for verdict in ("rejected", "accepted"):
        response = wired.post(
            "/review/decision",
            json={
                "project_id": fixture.project_id,
                "feedback_id": feedback_id,
                "verdict": verdict,
                "operator": "Dr. Chen",
            },
            headers=_headers(token),
        )
        assert response.status_code == 200, response.text
    (opinion,) = [o for o in _opinions(wired, token, fixture) if o["feedback_id"] == feedback_id]
    assert opinion["decision"]["verdict"] == "accepted"


def test_a_decision_without_an_operator_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """A decision names its reviewer; an anonymous verdict is a shrug."""
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-2")
    response = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": "rejected",
            "operator": "",
        },
        headers=_headers(token),
    )
    assert response.status_code == 422


# --------------------------------------------------------------------------- #
# the suggestion write
# --------------------------------------------------------------------------- #


def test_a_suggestion_about_an_unknown_opinion_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """A suggestion answers an opinion; a suggestion about nothing proposes
    nothing."""
    _record_comments(fixture)
    wired, token = client
    response = wired.post(
        "/review/suggestion",
        json={
            "project_id": fixture.project_id,
            "version_id": fixture.version_id,
            "feedback_id": "fb-does-not-exist",
            "part": "word/document.xml",
            "paragraph": 1,
            "old_text": PARAGRAPH_TEXT,
            "new_text": "different",
            "author": MODEL_AUTHOR,
        },
        headers=_headers(token),
    )
    assert response.status_code == 403
    assert response.json()["reason"] == "chain_feedback_not_found"


def test_a_suggestion_with_a_zero_paragraph_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The seam's numbering is 1-based; a zero is a typo, and a typo is loud."""
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    response = wired.post(
        "/review/suggestion",
        json={
            "project_id": fixture.project_id,
            "version_id": fixture.version_id,
            "feedback_id": feedback_id,
            "part": "word/document.xml",
            "paragraph": 0,
            "old_text": PARAGRAPH_TEXT,
            "new_text": "different",
            "author": MODEL_AUTHOR,
        },
        headers=_headers(token),
    )
    assert response.status_code == 422


# --------------------------------------------------------------------------- #
# the apply round
# --------------------------------------------------------------------------- #


def test_apply_without_a_decision_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """Applying nothing would publish a version nobody reviewed."""
    _record_comments(fixture)
    wired, token = client
    response = wired.post(
        "/review/apply",
        json={
            "project_id": fixture.project_id,
            "input_version_id": fixture.version_id,
            "source_root_id": fixture.source_root_id,
            "source_key": fixture.source_key,
            "output_label": "output.docx",
            "window_end": _window().isoformat(),
        },
        headers=_headers(token),
    )
    assert response.status_code == 403
    assert response.json()["reason"] == "arguments_invalid"
    assert "no review decision" in response.json()["message"]


def test_apply_runs_the_stored_approved_set_and_binds_the_deliverables(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The full round, end to end: suggest, decide, apply, and the bindings hold.

    **The decisions come from the store, not from the request.** The apply
    body carries the addresses; the verdicts are what the reviewer wrote
    through ``/review/decision``. The approved edit lands in the marked and
    the clean draft, the output version is registered with a human-accepted
    edge, and the dossier ties the deliverables to the round — the binding's
    own discipline, reached through the workbench's seam.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    _store_suggestion(wired, token, fixture, feedback_id, paragraph=1)
    response = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": ReviewVerdict.ACCEPTED.value,
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text

    apply_response = wired.post(
        "/review/apply",
        json={
            "project_id": fixture.project_id,
            "input_version_id": fixture.version_id,
            "source_root_id": fixture.source_root_id,
            "source_key": fixture.source_key,
            "output_label": "binding-sample-output.docx",
            "window_end": _window().isoformat(),
        },
        headers=_headers(token),
    )
    assert apply_response.status_code == 200, apply_response.text
    result = apply_response.json()
    assert result["project_id"] == fixture.project_id
    assert result["input_version_id"] == fixture.version_id
    assert result["output_version_id"] != fixture.version_id
    assert result["edge_id"]
    assert result["marked_receipt_id"] and result["clean_receipt_id"]
    assert result["marked_sha256"] and result["clean_sha256"]
    assert result["dossier_artifact_id"]
    assert result["applied"] == [feedback_id]
    assert result["handovers"] == []

    # **A second opinion the reviewer did not decide stays unresolved** —
    # an honest answer, carried as an explicit task rather than dropped.
    unresolved_ids = {task["feedback_id"] for task in result["unresolved"]}
    assert feedback_id not in unresolved_ids
    assert len(unresolved_ids) >= 1


def test_a_custom_xml_package_applies_zero_edits_and_reports_handovers(
    env: StoreEnv, tmp_path: Path
) -> None:
    """A customXml DOCX is handed over, not called applied or quality-green.

    The package carries a bound customXml part, so the seam refuses every
    approved edit with ``package_outside_support_matrix``. The preview and
    apply both say zero edits landed and name the handover; the drafts are
    byte-identical to the original; the quality report fails ``edit_delivery``
    instead of showing every check green; and ``GET /review/round`` carries the
    handovers so a fresh mount can draw the same truthful state.
    """
    custom = build_binding_fixture(env.store(), tmp_path / "custom-xml-workspace", custom_xml=True)
    _record_comments(custom)
    app = create_app(custom.context, event_source=_NoEvents())
    with TestClient(app) as wired:
        session = wired.get("/session")
        assert session.status_code == 200
        token = str(session.json()["token"])
        feedback_id = _feedback_id(custom, "c-1")
        _store_suggestion(wired, token, custom, feedback_id, paragraph=1)
        verdict = wired.post(
            "/review/decision",
            json={
                "project_id": custom.project_id,
                "feedback_id": feedback_id,
                "verdict": ReviewVerdict.ACCEPTED.value,
                "operator": "Dr. Chen",
            },
            headers=_headers(token),
        )
        assert verdict.status_code == 200, verdict.text

        status, preview = _preview(wired, token, custom)
        assert status == 200, preview
        assert preview["applied"] == 0
        assert preview["affected_paragraphs"] == []
        assert preview["edits"] == []
        assert [entry["reason"] for entry in preview["handovers"]] == [
            "package_outside_support_matrix"
        ]
        assert preview["handovers"][0]["feedback_id"] == feedback_id
        assert preview["marked_sha256"] == preview["clean_sha256"] == preview["original_sha256"]
        assert (
            preview["marked_size_bytes"]
            == preview["clean_size_bytes"]
            == preview["original_size_bytes"]
        )

        apply_response = wired.post(
            "/review/apply",
            json={
                "project_id": custom.project_id,
                "input_version_id": custom.version_id,
                "source_root_id": custom.source_root_id,
                "source_key": custom.source_key,
                "output_label": "custom-xml-output.docx",
                "window_end": _window().isoformat(),
            },
            headers=_headers(token),
        )
        assert apply_response.status_code == 200, apply_response.text
        applied = apply_response.json()
        assert applied["applied"] == []
        assert [entry["reason"] for entry in applied["handovers"]] == [
            "package_outside_support_matrix"
        ]
        handover = applied["handovers"][0]
        assert handover["feedback_id"] == feedback_id
        assert "customXml" in handover["detail"]
        assert handover["handover"]

        original_bytes = custom.manuscript.read_bytes()
        original_sha = hashlib.sha256(original_bytes).hexdigest()
        assert applied["marked_sha256"] == original_sha
        assert applied["clean_sha256"] == original_sha

        quality = applied["quality"]
        assert quality is not None
        by_check = {outcome["check"]: outcome for outcome in quality["checks"]}
        assert by_check["edit_delivery"]["passed"] is False
        fact = by_check["edit_delivery"]["facts"][0]
        assert fact["feedback_id"] == feedback_id
        assert fact["actual"] == "package_outside_support_matrix"
        assert "package_outside_support_matrix" in fact["detail"]
        assert "customXml" in fact["detail"]
        assert not all(outcome["passed"] for outcome in quality["checks"])

        quality_response = wired.get(
            "/review/quality",
            params={
                "project_id": custom.project_id,
                "dossier_artifact_id": applied["dossier_artifact_id"],
            },
            headers=_headers(token),
        )
        assert quality_response.status_code == 200, quality_response.text
        served = {
            outcome["check"]: outcome["passed"] for outcome in quality_response.json()["checks"]
        }
        assert served["edit_delivery"] is False

        round_response = wired.get(
            "/review/round",
            params={"project_id": custom.project_id, "version_id": custom.version_id},
            headers=_headers(token),
        )
        assert round_response.status_code == 200, round_response.text
        closed = round_response.json()
        assert closed["applied"] is True
        assert closed["applied_count"] == 0
        assert [entry["reason"] for entry in closed["applied_handovers"]] == [
            "package_outside_support_matrix"
        ]
        assert closed["applied_handovers"][0]["feedback_id"] == feedback_id

        cards = wired.get("/projects/cards", headers=_headers(token))
        assert cards.status_code == 200, cards.text
        card = next(entry for entry in cards.json() if entry["project_id"] == custom.project_id)
        assert card["latest_round_applied"] is True
        assert card["latest_round_applied_count"] == 0
        assert card["latest_round_handover_count"] == 1
        assert card["display_name"] == card["subject_pseudonym"]
        assert card["display_name"]

        status, export = _export(wired, token, custom, applied["dossier_artifact_id"])
        assert status == 200, export
        files = {file["kind"]: file for file in export["deliverables"]}
        assert set(files) == {"marked", "clean", "response_table", "quality_report"}
        for kind in ("marked", "clean"):
            content = base64.b64decode(files[kind]["content_base64"])
            assert content == original_bytes
            assert hashlib.sha256(content).hexdigest() == original_sha
            assert files[kind]["sha256"] == original_sha
        quality_report = base64.b64decode(files["quality_report"]["content_base64"]).decode("utf-8")
        assert "0 of 1 approved edits were written through the seam" in quality_report
        assert "package_outside_support_matrix" in quality_report


def test_apply_and_export_bind_the_projects_own_task_not_the_selected_task(
    env: StoreEnv,
    client: tuple[TestClient, str],
    fixture: BindingFixture,
) -> None:
    """Two tasks and two projects: the round's output belongs to its own task.

    The service context is deliberately bound to the second project's task
    while the first project is applied. The apply must resolve the first
    project's own task from its material binding, write the dossier and
    publications under that task's output area, and leave the second task's
    output area without a dossier. Exporting the dossier through the same
    mismatched context reads it from the project's task as well.
    """
    second_created = create_task(
        store=env.store(),
        policy=allow_all(),
        workspace_root=fixture.workspace_root,
        title="Second project task",
        goal=TaskGoal(
            objective="Hold the second project.",
            success_criterion="The second project has its own task.",
        ),
        source_dirs=(fixture.source_dir,),
        now=MOMENT,
    )
    bookkeeping = replace(fixture.context, workspace=second_created.workspace, policy=allow_all())
    record_project(
        bookkeeping,
        ProjectRequest(
            project_id="proj-second-binding",
            workspace_id="ws-binding",
            subject_pseudonym="subject-2",
            consent_ref=None,
        ),
        now=MOMENT,
    )
    second_bytes = b"# Second project manuscript\n\nSecond paragraph.\n"
    second_source = ingest_bytes(
        second_bytes,
        relative_path="materials/second.md",
        display_name="second.md",
        ingested_at=MOMENT,
        source_id=_stable_source_id(ROOT_ID, "second.md"),
    )
    put_source(env.session, second_source.source)
    env.session.commit()
    env.store().bind_sources(
        second_created.task.task_id,
        (SourceId(second_source.source.source_id),),
        occurred_at=MOMENT,
    )
    env.session.add(
        PaperVersionRow(
            version_id="ver-second-binding",
            project_id="proj-second-binding",
            source_id=str(second_source.source.source_id),
            source_content_sha256=hashlib.sha256(second_bytes).hexdigest(),
            version_label_raw="second.md",
            stage_candidate="advisor_reviewed",
            status="resolved",
            created_at=MOMENT,
        )
    )
    env.session.commit()

    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    _store_suggestion(wired, token, fixture, feedback_id, paragraph=1)
    decision = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": ReviewVerdict.ACCEPTED.value,
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    assert decision.status_code == 200, decision.text
    env.session.commit()

    mismatched_workspace = Workspace.bind(
        fixture.workspace_root,
        task_id=second_created.task.task_id,
        source_dirs=(fixture.source_dir,),
    )
    mismatched = replace(fixture.context, workspace=mismatched_workspace)
    app = create_app(mismatched, event_source=_NoEvents())
    with TestClient(app) as mismatched_client:
        session = mismatched_client.get("/session")
        assert session.status_code == 200
        mismatched_token = str(session.json()["token"])
        apply_response = mismatched_client.post(
            "/review/apply",
            json={
                "project_id": fixture.project_id,
                "input_version_id": fixture.version_id,
                "source_root_id": fixture.source_root_id,
                "source_key": fixture.source_key,
                "output_label": "binding-sample-output.docx",
                "window_end": _window().isoformat(),
            },
            headers=_headers(mismatched_token),
        )
        assert apply_response.status_code == 200, apply_response.text
        result = apply_response.json()
        assert result["project_id"] == fixture.project_id

        export_response = mismatched_client.get(
            "/review/deliverables",
            params={
                "project_id": fixture.project_id,
                "dossier_artifact_id": result["dossier_artifact_id"],
            },
            headers=_headers(mismatched_token),
        )
        assert export_response.status_code == 200, export_response.text
        assert export_response.json()["task_id"] == str(fixture.context.task_id)

    env.session.expire_all()
    own_output = fixture.workspace_root / "output" / str(fixture.context.task_id)
    other_output = fixture.workspace_root / "output" / str(second_created.task.task_id)
    own_dossiers = list(own_output.rglob("binding-dossier.json"))
    assert len(own_dossiers) == 1
    manifest = json.loads(own_dossiers[0].read_text(encoding="utf-8"))
    assert manifest["task_id"] == str(fixture.context.task_id)
    assert manifest["project_id"] == fixture.project_id
    assert list(other_output.rglob("binding-dossier.json")) == []
    artifact = env.session.scalar(
        select(ArtifactRow).where(ArtifactRow.artifact_id == result["dossier_artifact_id"])
    )
    assert artifact is not None
    assert artifact.task_id == str(fixture.context.task_id)


def test_project_cards_read_each_projects_own_dossier_across_tasks(
    env: StoreEnv, tmp_path: Path
) -> None:
    """Two projects, two tasks, and each card reads its own round's dossier.

    A zero-write customXml round closes with a dossier whose manifest records
    zero applied edits and one handover; a clean round closes with applied
    edits. The home card listing is read while the workspace is bound to one
    task and lists both projects, so each project's dossier must be read from
    the task the project belongs to, not from whichever task is selected.
    """
    workspace_root = tmp_path / "workspace"
    custom = build_binding_fixture(
        env.store(),
        workspace_root,
        custom_xml=True,
        project_id="proj-custom-card",
        version_id="ver-custom-card",
        source_key="custom.docx",
        task_title="Custom XML project task",
        subject_pseudonym="subject-custom",
    )
    clean = build_binding_fixture(
        env.store(),
        workspace_root,
        project_id="proj-clean-card",
        version_id="ver-clean-card",
        source_key="clean.docx",
        task_title="Clean project task",
        subject_pseudonym="subject-clean",
    )
    _record_comments(custom)
    _record_comments(clean)

    clean_app = create_app(clean.context, event_source=_NoEvents())
    with TestClient(clean_app) as clean_client:
        session = clean_client.get("/session")
        assert session.status_code == 200
        token = str(session.json()["token"])
        custom_applied = _apply_round(clean_client, token, custom)
        clean_applied = _apply_round(clean_client, token, clean)

        assert custom_applied["applied"] == []
        assert [entry["reason"] for entry in custom_applied["handovers"]] == [
            "package_outside_support_matrix"
        ]
        assert len(clean_applied["applied"]) > 0
        assert clean_applied["handovers"] == []

        cards = clean_client.get("/projects/cards", headers=_headers(token))
        assert cards.status_code == 200, cards.text
        by_project = {card["project_id"]: card for card in cards.json()}
        custom_card = by_project[custom.project_id]
        clean_card = by_project[clean.project_id]
        assert custom_card["latest_round_applied"] is True
        assert custom_card["latest_round_applied_count"] == 0
        assert custom_card["latest_round_handover_count"] == 1
        assert clean_card["latest_round_applied"] is True
        assert clean_card["latest_round_applied_count"] == len(clean_applied["applied"])
        assert clean_card["latest_round_handover_count"] == 0

        custom_round = clean_client.get(
            "/review/round",
            params={"project_id": custom.project_id, "version_id": custom.version_id},
            headers=_headers(token),
        )
        assert custom_round.status_code == 200, custom_round.text
        closed_custom = custom_round.json()
        assert closed_custom["applied"] is True
        assert closed_custom["applied_count"] == 0
        assert closed_custom["applied_dossier_artifact_id"] == custom_applied["dossier_artifact_id"]
        assert [entry["reason"] for entry in closed_custom["applied_handovers"]] == [
            "package_outside_support_matrix"
        ]

        clean_round = clean_client.get(
            "/review/round",
            params={"project_id": clean.project_id, "version_id": clean.version_id},
            headers=_headers(token),
        )
        assert clean_round.status_code == 200, clean_round.text
        closed_clean = clean_round.json()
        assert closed_clean["applied"] is True
        assert closed_clean["applied_count"] == len(clean_applied["applied"])
        assert closed_clean["applied_dossier_artifact_id"] == clean_applied["dossier_artifact_id"]
        assert closed_clean["applied_handovers"] == []

    custom_app = create_app(custom.context, event_source=_NoEvents())
    with TestClient(custom_app) as custom_client:
        session = custom_client.get("/session")
        assert session.status_code == 200
        token = str(session.json()["token"])
        cards = custom_client.get("/projects/cards", headers=_headers(token))
        assert cards.status_code == 200, cards.text
        by_project = {card["project_id"]: card for card in cards.json()}
        assert by_project[custom.project_id]["latest_round_applied"] is True
        assert by_project[custom.project_id]["latest_round_applied_count"] == 0
        assert by_project[custom.project_id]["latest_round_handover_count"] == 1
        assert by_project[clean.project_id]["latest_round_applied"] is True
        assert by_project[clean.project_id]["latest_round_applied_count"] == len(
            clean_applied["applied"]
        )
        assert by_project[clean.project_id]["latest_round_handover_count"] == 0

        clean_round = custom_client.get(
            "/review/round",
            params={"project_id": clean.project_id, "version_id": clean.version_id},
            headers=_headers(token),
        )
        assert clean_round.status_code == 200, clean_round.text
        closed_clean = clean_round.json()
        assert closed_clean["applied"] is True
        assert closed_clean["applied_count"] == len(clean_applied["applied"])
        assert closed_clean["applied_dossier_artifact_id"] == clean_applied["dossier_artifact_id"]


def test_the_apply_output_version_is_readable_through_the_review_read(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The published draft is a version of its own, and the chain sees it.

    **The round's output is not a file that happens to exist** — it is a
    version row, reached through the same reads the input version was. The
    workbench can show the before and the after from one seam.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    _store_suggestion(wired, token, fixture, feedback_id, paragraph=1)
    wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": ReviewVerdict.ACCEPTED.value,
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    apply_response = wired.post(
        "/review/apply",
        json={
            "project_id": fixture.project_id,
            "input_version_id": fixture.version_id,
            "source_root_id": fixture.source_root_id,
            "source_key": fixture.source_key,
            "output_label": "binding-sample-output.docx",
            "window_end": _window().isoformat(),
        },
        headers=_headers(token),
    )
    assert apply_response.status_code == 200, apply_response.text
    output_version_id = apply_response.json()["output_version_id"]

    after = _manuscript(wired, token, fixture)
    assert after["version_id"] == fixture.version_id
    # The input read is unchanged; the output version is a different
    # address, and the read that names the input does not silently become
    # the read that names the output.
    assert output_version_id != after["version_id"]


def test_a_foreign_token_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The session guard covers the review routes like every other route.

    **A read is free, a mutation is not.** The guard's rule is that the safe
    methods may proceed on any token and a mutation may not proceed on a
    wrong one — so the witness is a *write*: a decision posted with a token
    that is not the service's is refused, the same way a foreign grant on
    ``/approvals`` is.
    """
    wired, _token = client
    response = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": "fb-whatever",
            "verdict": "pending",
            "operator": "Dr. Chen",
        },
        headers={"Authorization": "Bearer not-the-token"},
    )
    assert response.status_code == 401
    assert response.json()["reason"] == "session_required"


# --------------------------------------------------------------------------- #
# the pre-apply preview
# --------------------------------------------------------------------------- #


def _preview(wired: TestClient, token: str, fixture: BindingFixture) -> tuple[int, dict[str, Any]]:
    """One preview call, with the apply body's own addresses."""
    response = wired.post(
        "/review/preview",
        json={
            "project_id": fixture.project_id,
            "input_version_id": fixture.version_id,
            "source_root_id": fixture.source_root_id,
            "source_key": fixture.source_key,
            "output_label": "binding-sample-output.docx",
            "window_end": _window().isoformat(),
        },
        headers=_headers(token),
    )
    return response.status_code, response.json()


def _artifact_count(fixture: BindingFixture) -> int:
    """How many artefact rows the store holds — the dry-run's witness gauge.

    **A preview that wrote would move this number.** The apply round writes
    four artefacts (two drafts, the output version's source row is not an
    artefact, the two receipts are) plus the dossier; the preview writes
    none of them. The count is read in its own transaction, because the
    fixture's session and the service's forked sessions take the same
    SQLite write lock.
    """
    from sqlalchemy import func, select

    from labcairn.db.models import ArtifactRow

    session = fixture.context.store.session
    count = session.scalar(select(func.count()).select_from(ArtifactRow))
    session.commit()
    return int(count or 0)


def test_the_preview_matches_the_apply_byte_for_byte(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The preview's digests are the apply's digests — the preview does not lie.

    **The core witness of the dry run.** The same round is previewed and
    then applied, and the two answers must agree on every number a reader
    could act on: the applied count, the affected paragraphs, and above all
    the sha256 of the marked and the clean draft. A preview whose digests
    differed from the apply's would be a forecast the operator cannot
    trust, which is the one outcome execution plan §3.2's requirement
    (read 2026-11-25: *before changes are applied, the number of changes,
    the affected paragraphs and a summary of the output changes must be
    previewed*) exists to prevent.

    **And the preview writes nothing.** The artefact count is read before
    and after the preview call: a dry run that published a draft, wrote a
    manifest or left a store row behind would be the apply step wearing a
    preview's name.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    _store_suggestion(wired, token, fixture, feedback_id, paragraph=1)
    verdict = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": ReviewVerdict.ACCEPTED.value,
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    assert verdict.status_code == 200, verdict.text

    before = _artifact_count(fixture)
    status, preview = _preview(wired, token, fixture)
    assert status == 200, preview
    after = _artifact_count(fixture)
    assert before == after, (
        "the preview wrote store rows: the artefact count moved from "
        f"{before} to {after}. A dry run that writes is an apply, not a preview."
    )

    assert preview["project_id"] == fixture.project_id
    assert preview["input_version_id"] == fixture.version_id
    assert preview["applied"] == 1
    assert preview["pending"] == 0
    assert preview["rejected"] == 0
    assert preview["affected_paragraphs"] == [1]
    assert [edit["feedback_id"] for edit in preview["edits"]] == [feedback_id]
    assert preview["edits"][0]["old_text"] == PARAGRAPH_TEXT
    assert preview["edits"][0]["new_text"] == PARAGRAPH_TEXT.replace("estimates", "re-estimates")
    assert preview["handovers"] == []
    assert preview["original_sha256"] and preview["original_size_bytes"] > 0

    apply_response = wired.post(
        "/review/apply",
        json={
            "project_id": fixture.project_id,
            "input_version_id": fixture.version_id,
            "source_root_id": fixture.source_root_id,
            "source_key": fixture.source_key,
            "output_label": "binding-sample-output.docx",
            "window_end": _window().isoformat(),
        },
        headers=_headers(token),
    )
    assert apply_response.status_code == 200, apply_response.text
    applied = apply_response.json()

    # **The equality the whole preview stands on.** The drafts the preview
    # measured are the drafts the apply published — same sha256, same size.
    assert preview["marked_sha256"] == applied["marked_sha256"]
    assert preview["clean_sha256"] == applied["clean_sha256"]
    assert preview["applied"] == len(applied["applied"])


def test_the_preview_holds_back_undecided_suggestions(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """A suggestion the reviewer has not approved is counted, never applied.

    **The model does not decide.** An undecided suggestion is `pending`, a
    refused one is `rejected`, and neither reaches the affected paragraphs
    nor the edit summaries — applying either would be the model's word
    overriding the reviewer's, which is the separation the whole review
    step exists to keep. The verdict is revised through the store, exactly
    as the apply step would read it, so the preview's counts follow the
    reviewer's word rather than the suggestion's presence.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")
    _store_suggestion(wired, token, fixture, feedback_id, paragraph=1)

    def _decide(verdict_value: str) -> None:
        response = wired.post(
            "/review/decision",
            json={
                "project_id": fixture.project_id,
                "feedback_id": feedback_id,
                "verdict": verdict_value,
                "operator": "Dr. Chen",
            },
            headers=_headers(token),
        )
        assert response.status_code == 200, response.text

    # **No verdict at all is the apply's own refusal, mirrored.** The apply
    # refuses a round with no decision; the preview answers the same
    # refusal rather than forecasting an empty, harmless round.
    status, body = _preview(wired, token, fixture)
    assert status == 403, body
    assert body["reason"] == "arguments_invalid"
    assert "no review decision" in body["message"]

    _decide(ReviewVerdict.PENDING.value)
    status, body = _preview(wired, token, fixture)
    assert status == 200, body
    assert body["applied"] == 0
    assert body["pending"] == 1
    assert body["affected_paragraphs"] == []
    assert body["edits"] == []

    _decide(ReviewVerdict.REJECTED.value)
    status, body = _preview(wired, token, fixture)
    assert status == 200, body
    assert body["applied"] == 0
    assert body["rejected"] == 1
    assert body["pending"] == 0
    assert body["affected_paragraphs"] == []

    _decide(ReviewVerdict.ACCEPTED.value)
    status, body = _preview(wired, token, fixture)
    assert status == 200, body
    assert body["applied"] == 1
    assert body["affected_paragraphs"] == [1]


def test_the_preview_counts_needs_evidence_decisions_separately(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """A pending decision waiting on evidence is not an undecided opinion.

    The desk's four verdicts include *needs evidence*, which stands as a
    decision while still being pending in the stored vocabulary. The preview
    splits those rows out so the delivery centre can draw them beside the
    undecided and rejected ones without calling them plain pending.
    """
    _record_comments(fixture)
    wired, token = client
    feedback_id = _feedback_id(fixture, "c-1")

    def _decide(*, needs_evidence: bool) -> None:
        response = wired.post(
            "/review/decision",
            json={
                "project_id": fixture.project_id,
                "feedback_id": feedback_id,
                "verdict": ReviewVerdict.PENDING.value,
                "needs_evidence": needs_evidence,
                "operator": "Dr. Chen",
            },
            headers=_headers(token),
        )
        assert response.status_code == 200, response.text

    _decide(needs_evidence=True)
    status, body = _preview(wired, token, fixture)
    assert status == 200, body
    assert body["pending"] == 0
    assert body["needs_evidence"] == 1
    assert body["rejected"] == 0

    _decide(needs_evidence=False)
    status, body = _preview(wired, token, fixture)
    assert status == 200, body
    assert body["pending"] == 1
    assert body["needs_evidence"] == 0


def test_the_preview_counts_reviewer_decisions_without_stored_suggestions(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The verdict counts are over the reviewer's decisions, not the model's.

    All three opinions are rejected before any suggestion exists: the preview
    must report three rejected decisions and zero applied edits, not zero
    rejected because the model proposed nothing. Flipping one to pending
    moves it from rejected to pending while the applied count stays zero.
    """
    _record_comments(fixture)
    wired, token = client
    ids = [_feedback_id(fixture, comment_id) for comment_id in ("c-1", "c-2", "c-3")]

    def _decide(feedback_id: str, verdict_value: str) -> None:
        response = wired.post(
            "/review/decision",
            json={
                "project_id": fixture.project_id,
                "feedback_id": feedback_id,
                "verdict": verdict_value,
                "operator": "Dr. Chen",
            },
            headers=_headers(token),
        )
        assert response.status_code == 200, response.text

    for feedback_id in ids:
        _decide(feedback_id, ReviewVerdict.REJECTED.value)
    status, body = _preview(wired, token, fixture)
    assert status == 200, body
    assert body["applied"] == 0
    assert body["rejected"] == 3
    assert body["pending"] == 0
    assert body["affected_paragraphs"] == []
    assert body["edits"] == []

    _decide(ids[0], ReviewVerdict.PENDING.value)
    status, body = _preview(wired, token, fixture)
    assert status == 200, body
    assert body["applied"] == 0
    assert body["pending"] == 1
    assert body["rejected"] == 2


# --------------------------------------------------------------------------- #
# the four-deliverable export
# --------------------------------------------------------------------------- #


def _apply_round(wired: TestClient, token: str, fixture: BindingFixture) -> dict[str, Any]:
    """One full approved round, applied through the workbench's own seam."""
    feedback_id = _feedback_id(fixture, "c-1")
    _store_suggestion(wired, token, fixture, feedback_id, paragraph=1)
    verdict = wired.post(
        "/review/decision",
        json={
            "project_id": fixture.project_id,
            "feedback_id": feedback_id,
            "verdict": ReviewVerdict.ACCEPTED.value,
            "operator": "Dr. Chen",
        },
        headers=_headers(token),
    )
    assert verdict.status_code == 200, verdict.text
    apply_response = wired.post(
        "/review/apply",
        json={
            "project_id": fixture.project_id,
            "input_version_id": fixture.version_id,
            "source_root_id": fixture.source_root_id,
            "source_key": fixture.source_key,
            "output_label": "binding-sample-output.docx",
            "window_end": _window().isoformat(),
        },
        headers=_headers(token),
    )
    assert apply_response.status_code == 200, apply_response.text
    return dict(apply_response.json())


def _export(
    wired: TestClient, token: str, fixture: BindingFixture, dossier_artifact_id: str
) -> tuple[int, dict[str, Any]]:
    """One deliverables-export call, addressed the way the route names it."""
    response = wired.get(
        "/review/deliverables",
        params={"project_id": fixture.project_id, "dossier_artifact_id": dossier_artifact_id},
        headers=_headers(token),
    )
    return response.status_code, response.json()


def test_the_export_serves_the_four_bound_deliverables(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """One closed binding exports as four files, and the bindings hold.

    **The four are one round's four.** The marked and the clean drafts are
    the apply's own published bytes, hash-checked against the dossier; the
    response table names every opinion the chain holds, the applied one
    with its verdict and its change; and the quality report carries the
    binding's ids — the same input version, output version, edge and
    receipts the manifest binds. A reader who decodes, saves and hashes
    each file verifies it against the digest the binding recorded, which
    is execution plan §7.1's step 9 reached through the API.
    """
    _record_comments(fixture)
    wired, token = client
    applied = _apply_round(wired, token, fixture)
    status, export = _export(wired, token, fixture, applied["dossier_artifact_id"])
    assert status == 200, export

    assert export["project_id"] == fixture.project_id
    assert export["dossier_artifact_id"] == applied["dossier_artifact_id"]
    assert export["input_version_id"] == fixture.version_id
    assert export["output_version_id"] == applied["output_version_id"]
    assert export["marked_receipt_id"] == applied["marked_receipt_id"]
    assert export["clean_receipt_id"] == applied["clean_receipt_id"]
    assert export["edge_id"] == applied["edge_id"]
    assert export["task_id"]

    files = {item["kind"]: item for item in export["deliverables"]}
    assert set(files) == {"marked", "clean", "response_table", "quality_report"}
    expected_extensions = {
        "marked": ".docx",
        "clean": ".docx",
        "response_table": ".md",
        "quality_report": ".md",
    }
    expected_types = {
        "marked": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "clean": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "response_table": "text/markdown; charset=utf-8",
        "quality_report": "text/markdown; charset=utf-8",
    }
    filenames: list[str] = []
    for kind, item in files.items():
        assert item["size_bytes"] > 0, f"the {kind} deliverable is empty"
        assert item["content_base64"], f"the {kind} deliverable carries no bytes"
        assert item["sha256"], f"the {kind} deliverable carries no digest"
        assert item["filename"].endswith(expected_extensions[kind]), item["filename"]
        assert applied["output_version_id"] in item["filename"], item["filename"]
        assert item["content_type"] == expected_types[kind]
        filenames.append(item["filename"])
    assert len(set(filenames)) == 4

    cards = wired.get("/projects/cards", headers=_headers(token))
    assert cards.status_code == 200, cards.text
    card = next(entry for entry in cards.json() if entry["project_id"] == fixture.project_id)
    assert card["latest_round_applied"] is True
    assert card["latest_round_applied_count"] == len(applied["applied"])
    assert card["latest_round_applied_count"] > 0
    assert card["latest_round_handover_count"] == 0

    marked = base64.b64decode(files["marked"]["content_base64"])
    clean = base64.b64decode(files["clean"]["content_base64"])
    assert hashlib.sha256(marked).hexdigest() == applied["marked_sha256"]
    assert hashlib.sha256(marked).hexdigest() == files["marked"]["sha256"]
    assert hashlib.sha256(clean).hexdigest() == applied["clean_sha256"]
    assert hashlib.sha256(clean).hexdigest() == files["clean"]["sha256"]

    response_table = base64.b64decode(files["response_table"]["content_base64"]).decode("utf-8")
    feedback_id = _feedback_id(fixture, "c-1")
    assert feedback_id in response_table, (
        "the response table does not name the approved opinion — an opinion "
        "absent from the table is an opinion silently dropped"
    )
    assert applied["output_version_id"] in response_table

    quality_report = base64.b64decode(files["quality_report"]["content_base64"]).decode("utf-8")
    assert applied["marked_receipt_id"] in quality_report
    assert applied["clean_receipt_id"] in quality_report
    assert applied["output_version_id"] in quality_report
    assert applied["edge_id"] in quality_report
    assert fixture.version_id in quality_report

    plan = wired.get("/plan", headers=_headers(token))
    assert plan.status_code == 200, plan.text
    export_step = next(step for step in plan.json()["steps"] if step["stage"] == "export")
    assert export_step["status"] == "completed"


def test_the_deliverables_download_route_sets_the_filename_and_content_type(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """Each deliverable downloads with its own name, extension and media type.

    The drafts are published under ``published.bin`` receipt paths, so the
    download route must not let that tail decide the name or type. The marked
    and clean drafts are DOCX packages; the response table and quality report
    are Markdown; the disposition carries the same unique name the export wire
    serves.
    """
    _record_comments(fixture)
    wired, token = client
    applied = _apply_round(wired, token, fixture)
    status, export = _export(wired, token, fixture, applied["dossier_artifact_id"])
    assert status == 200, export
    files = {item["kind"]: item for item in export["deliverables"]}

    for kind, item in files.items():
        response = wired.get(
            "/review/deliverables/download",
            params={
                "project_id": fixture.project_id,
                "dossier_artifact_id": applied["dossier_artifact_id"],
                "kind": kind,
            },
            headers=_headers(token),
        )
        assert response.status_code == 200, response.text
        assert response.headers["content-type"] == item["content_type"]
        assert (
            response.headers["content-disposition"] == f'attachment; filename="{item["filename"]}"'
        )
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.content == base64.b64decode(item["content_base64"])
        if kind in {"marked", "clean"}:
            assert response.content[:2] == b"PK"
            assert response.headers["content-type"].endswith("wordprocessingml.document")

    unknown = wired.get(
        "/review/deliverables/download",
        params={
            "project_id": fixture.project_id,
            "dossier_artifact_id": applied["dossier_artifact_id"],
            "kind": "unknown",
        },
        headers=_headers(token),
    )
    assert unknown.status_code == 403
    assert unknown.json()["reason"] == "arguments_invalid"


def test_the_export_audit_record_names_the_manifest_model_and_approval(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The export carries the manifest, model, parameters, prompt digest and approval.

    **The record is read from the workspace's own rows.** The suggestion run
    supplies the model, mode, counts and approval id; the ``model_exchanged``
    event supplies the provider and prompt digest. A field with no row is
    ``None`` rather than an invented value.
    """
    session = fixture.context.store.session
    session.add(
        ModelSuggestionRunRow(
            run_id="run-audit-1",
            project_id=fixture.project_id,
            version_id=fixture.version_id,
            mode="real",
            model_id="model-audit",
            requests_made=1,
            tokens_estimated=128,
            stopped_reason=None,
            suggestions_recorded=1,
            opinions_skipped=0,
            requests_json=[
                {
                    "feedback_id": "fb-audit",
                    "outcome": "answered",
                    "attempts": 1,
                    "tokens_estimated": 128,
                    "approval_id": "approval-audit-1",
                }
            ],
            started_at=MOMENT,
            finished_at=MOMENT,
        )
    )
    session.add(
        EventRow(
            seq=9999,
            event_id="evt-audit-1",
            task_id=str(fixture.context.task_id),
            run_id=None,
            stage_id=None,
            operation_id=None,
            type="model_exchanged",
            from_state=None,
            to_state=None,
            schema_version=1,
            occurred_at=MOMENT,
            document="{}",
            payload=json.dumps(
                {
                    "provider": "provider-audit",
                    "model": "model-audit",
                    "destination": "https://models.example.test/v1",
                    "exchanges": [{"prompt_digest": "digest-audit-1"}],
                    "credential_fingerprint": "fingerprint-audit",
                }
            ),
        )
    )
    session.commit()
    _record_comments(fixture)
    wired, token = client
    applied = _apply_round(wired, token, fixture)
    status, export = _export(wired, token, fixture, applied["dossier_artifact_id"])
    assert status == 200, export
    audit = export["audit_record"]
    assert audit["manifest_artifact_id"] == applied["dossier_artifact_id"]
    assert len(audit["manifest_sha256"]) == 64
    assert audit["project_id"] == fixture.project_id
    assert audit["input_version_id"] == fixture.version_id
    assert audit["output_version_id"] == applied["output_version_id"]
    assert audit["model_id"] == "model-audit"
    assert audit["provider"] == "provider-audit"
    assert audit["prompt_digest"] == "digest-audit-1"
    assert audit["approval_id"] == "approval-audit-1"
    assert audit["run_id"] == "run-audit-1"
    assert audit["parameters"]["mode"] == "real"
    assert audit["parameters"]["destination"] == "https://models.example.test/v1"


def test_the_export_refuses_an_unknown_dossier(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """An export of nothing is refused in the layer's own vocabulary.

    **The manifest is the export's authority, so a missing one is a
    refusal, not an empty bundle.** The refusal is the artefact layer's own
    `artifact_not_found`, rendered in the same two fields every other
    refusal uses — a caller branches on the reason without reading the
    message, the same discipline the whole API's error surface keeps.
    """
    _record_comments(fixture)
    wired, token = client
    status, body = _export(wired, token, fixture, "no-such-dossier-artifact")
    assert status == 403, body
    assert body["reason"] == "artifact_not_found"
    assert "no artefact" in body["message"]


# --------------------------------------------------------------------------- #
# the round the service names
# --------------------------------------------------------------------------- #


def test_the_service_names_the_round_the_workspace_holds(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The service says which round it holds — **and names no material**.

    **This is the read the workbench was missing.** The paper projects were
    in the store and nothing exposed them, so a surface that wanted to work
    on a round had to name one it had been told about by something other
    than the service — and the thing it named was a sample round, forever.
    The route that names the round is what ends that.

    **A round is an address.** The pair of ids says which paper and which
    revision of it; the words behind them are reached through the review
    routes, which apply the policy. So the listing carries its addresses and
    no paragraph, no comment and no file name — asserted here, because a
    listing that leaked the material would leak it *by being useful*. The
    fourth field is the Skills library's selection for the round: an id, and
    ``None`` for a round that selected nothing. The fifth is the task the
    project's round belongs to, so a surface can scope a round to its task.
    """
    wired, token = client
    response = wired.get("/review/rounds", headers=_headers(token))
    assert response.status_code == 200, response.text
    rounds = response.json()
    assert rounds, "the service named no round at all"
    named = {(round_["project_id"], round_["version_id"]) for round_ in rounds}
    assert (fixture.project_id, fixture.version_id) in named

    for round_ in rounds:
        assert set(round_) == {
            "project_id",
            "version_id",
            "created_at",
            "skill_id",
            "task_id",
        }
        assert round_["skill_id"] is None
        assert round_["task_id"] == str(fixture.context.task_id)
    assert PARAGRAPH_TEXT not in response.text
    assert EDITABLE_TEXT not in response.text


def test_a_round_the_policy_denies_is_not_named(
    fixture: BindingFixture,
) -> None:
    """A denied version is dropped from the listing, not named in it.

    **ADR-0003 C5's rule, kept where the listing is.** Refusing the whole
    listing would disclose that a version is there and deny the work the
    operator wanted allowed; naming it would say the same thing more
    quietly. So a denied version is simply not in the answer.
    """
    denied = PermissionPolicy.from_rules(
        [
            Rule(
                effect=Permission.DENY,
                pattern="**",
                capabilities=frozenset({"source.inventory"}),
            )
        ]
    )
    narrow = replace(fixture.context, policy=denied)
    app = create_app(narrow, event_source=_NoEvents())
    with TestClient(app) as refused:
        session = refused.get("/session")
        assert session.status_code == 200
        refused_token = str(session.json()["token"])
        response = refused.get("/review/rounds", headers=_headers(refused_token))
    assert response.status_code == 200, response.text
    assert response.json() == [], "a denied version was named in the listing"


def test_the_round_read_names_the_apply_address_and_the_rounds_own_apply(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The library names no file; this read names the one the apply needs.

    **The listing stays addresses and the apply cannot invent one.** ``GET
    /review/rounds`` names the round and no material; the apply body needs
    the root and the key the round's material was ingested under. This read
    carries them, and it carries the round's own applied state so a rail can
    stop reading the plan's accumulating ``apply`` and ``export`` steps.

    **Before the apply, this round is not applied; after it, it is.** The
    apply writes a human version edge whose parent is the input version, and
    the listing does not name the output version, so the input version stays
    the newest round and the field turns true when that edge exists.
    """
    wired, token = client
    before = wired.get("/review/round", headers=_headers(token))
    assert before.status_code == 200, before.text
    named = before.json()
    assert named["project_id"] == fixture.project_id
    assert named["version_id"] == fixture.version_id
    assert named["source_root_id"] == fixture.source_root_id
    assert named["source_key"] == fixture.source_key
    assert named["applied"] is False
    assert named["applied_output_version_id"] is None
    assert named["applied_dossier_artifact_id"] is None
    assert named["applied_count"] is None
    assert named["applied_handovers"] == []

    applied = _apply_round(wired, token, fixture)

    after = wired.get("/review/round", headers=_headers(token))
    assert after.status_code == 200, after.text
    closed = after.json()
    assert closed["applied"] is True
    assert closed["applied_output_version_id"] == applied["output_version_id"]
    assert closed["applied_dossier_artifact_id"] == applied["dossier_artifact_id"]
    assert closed["applied_count"] == len(applied["applied"])
    assert closed["applied_handovers"] == []


# --------------------------------------------------------------------------- #
# the run's own record, read back
# --------------------------------------------------------------------------- #


def test_the_suggest_run_record_is_readable_back_after_the_run(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The run's account outlives the run, and can be read back.

    **The gate needs exactly this.** G2-3's evidence is the suggest run's
    own record — the mode, the model id, the request count, the tokens,
    the durations, the stop reason and the approvals spent per opinion —
    and before this there was no way to collect it: the run answered with
    its account, the row held it, and nothing read either back, so the
    evidence collector could only record the slot as unknown.

    **The account that comes back is the account the run gave.** The two
    are the same object, so a reader that compared them would be comparing
    a thing with itself — and a difference between them would be a bug in
    one of them, which is why they are compared here.
    """
    _record_comments(fixture)
    wired, token = client
    started = wired.post(
        "/review/suggest",
        json={
            "project_id": fixture.project_id,
            "version_id": fixture.version_id,
            "mode": "substitute",
        },
        headers=_headers(token),
    )
    assert started.status_code == 201, started.text
    account = started.json()

    read = wired.get(f"/review/suggest/runs/{account['run_id']}", headers=_headers(token))
    assert read.status_code == 200, read.text
    record = read.json()

    assert record["run_id"] == account["run_id"]
    assert record["mode"] == account["mode"] == "substitute"
    assert record["model_id"] == account["model_id"]
    assert record["requests_made"] == account["requests_made"]
    assert record["tokens_estimated"] == account["tokens_estimated"]
    assert record["duration_seconds"] == account["duration_seconds"]
    assert record["requests"] == account["requests"]

    # The record answers what the gate asks for.
    assert record["requests"], "the run made no request and recorded none"
    for entry in record["requests"]:
        assert set(entry) == {
            "feedback_id",
            "source",
            "outcome",
            "attempts",
            "elapsed_s",
            "tokens_estimated",
            "tokens_measured",
            "detail",
            "retryable",
            "user_action",
            "approval_id",
            "approval_spent",
        }
        assert entry["elapsed_s"] >= 0.0
        # **The wire says which of the tokens were measured.** The entry
        # carries the request's token figure and the part of it the
        # provider reported, so a reader of one request can tell a
        # measurement from a count of characters. A substitute run reports
        # nothing, so all of its tokens are the estimate.
        assert entry["tokens_measured"] == 0
        assert entry["tokens_estimated"] > 0
    assert record["duration_seconds"] >= 0.0

    # **And no prose.** The boundary holds on the way out too: ids, counts
    # and durations, never the request and never the answer.
    assert PARAGRAPH_TEXT not in read.text
    assert EDITABLE_TEXT not in read.text


def test_a_suggest_run_completes_the_plan_s_suggest_step(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The desk's suggestion run is the round's suggest stage, recorded.

    **The plan the product serves reads its suggest step from the row a
    suggestion run writes.** A run that stored suggestions and recorded no
    stage would leave the step the workbench draws at waiting over a round
    that had already asked, so the step is read back from ``GET /plan``
    before and after the run.
    """
    _record_comments(fixture)
    wired, token = client
    before = wired.get("/plan", headers=_headers(token))
    assert before.status_code == 200, before.text
    suggest_before = next(step for step in before.json()["steps"] if step["stage"] == "suggest")
    assert suggest_before["status"] == "pending"

    started = wired.post(
        "/review/suggest",
        json={
            "project_id": fixture.project_id,
            "version_id": fixture.version_id,
            "mode": "substitute",
        },
        headers=_headers(token),
    )
    assert started.status_code == 201, started.text

    after = wired.get("/plan", headers=_headers(token))
    assert after.status_code == 200, after.text
    suggest_after = next(step for step in after.json()["steps"] if step["stage"] == "suggest")
    assert suggest_after["status"] == "completed"


def test_the_suggestion_runs_are_listed_without_a_token(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The runs are listed, and the listing names a run without accounting for it.

    **A listing is what lets a reader name a run it did not drive.** The
    run's id exists only in the write's answer, so a read-only reader had
    nothing to name; the listing is that reader's source of ids. It is a
    read, and it asks for no token.

    **The listing's shape stops at the name.** A summary carries no
    ``requests`` entry, so a caller that wants the account still reads it
    by the id. And the project filter is the caller's: another project's
    listing is empty.
    """
    _record_comments(fixture)
    wired, token = client
    started = wired.post(
        "/review/suggest",
        json={
            "project_id": fixture.project_id,
            "version_id": fixture.version_id,
            "mode": "substitute",
        },
        headers=_headers(token),
    )
    assert started.status_code == 201, started.text
    run = started.json()

    listing = wired.get("/review/suggest/runs")
    assert listing.status_code == 200, listing.text
    rows = listing.json()
    assert [row["run_id"] for row in rows] == [run["run_id"]]
    summary = rows[0]
    assert summary["project_id"] == fixture.project_id
    assert summary["mode"] == "substitute"
    assert summary["model_id"] == run["model_id"]
    assert summary["requests_made"] == run["requests_made"]
    assert summary["duration_seconds"] == run["duration_seconds"]
    assert "requests" not in summary, "the listing carried the account"
    assert PARAGRAPH_TEXT not in listing.text
    assert EDITABLE_TEXT not in listing.text

    narrowed = wired.get("/review/suggest/runs", params={"project_id": "another-project"})
    assert narrowed.status_code == 200, narrowed.text
    assert narrowed.json() == []


def test_a_workspace_that_holds_no_run_lists_nothing(
    client: tuple[TestClient, str],
) -> None:
    """An empty workspace answers an empty listing, not a refusal.

    **No run is a fact about the workspace, not a failure of the read.**
    A listing that refused would leave a reader unable to tell "there are
    no runs" from "the route is broken", which is the distinction the
    collector's G2-3 reason rests on.
    """
    wired, _token = client
    listing = wired.get("/review/suggest/runs")
    assert listing.status_code == 200, listing.text
    assert listing.json() == []


def test_the_record_of_a_run_that_never_happened_is_refused(
    client: tuple[TestClient, str],
) -> None:
    """A run id the store does not hold is refused, not answered with nothing.

    **An empty account would be a false account.** A reader that asked for
    a run and got a zeroed one would read "the run spent nothing" where
    the truth is "there is no such run" — and the second is the one a
    refusal says.
    """
    wired, token = client
    response = wired.get("/review/suggest/runs/no-such-run", headers=_headers(token))
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "arguments_invalid"
