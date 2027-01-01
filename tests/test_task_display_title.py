"""The task switcher's display title: a task bound to a manuscript is named by it.

**The property.** A task's stored ``title`` is the name it was created with —
``pilot`` in the hosted pilot workspace — and the switcher used to show that
placeholder. The layer now derives ``display_title`` from the newest manuscript
version whose source the task binds, using the same first-paragraph / version
label / source display name order the home's project cards use. A task bound
to no manuscript version keeps its stored title and carries no derived title.

**Why the layer and the wire are both watched.** The switcher reads
``GET /tasks`` and ``GET /task``; a derivation that never reached the response
would leave the placeholder on screen. The API test reads the two routes back
and asserts the fields are there.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from feedback_chain_fixtures import PARAGRAPH, a_comment, build_chain
from sqlalchemy import select
from store_support import StoreEnv, ensure_workspace
from store_support import env as _shared_env

from labcairn.api import create_app
from labcairn.api.events import UnwiredEventSource
from labcairn.application import ApplicationContext, create_task, list_tasks, read_task_state
from labcairn.application.titles import (
    TITLE_FROM_CONTENT,
    TITLE_FROM_SOURCE_NAME,
    TITLE_FROM_VERSION_LABEL,
)
from labcairn.core.ids import SourceId
from labcairn.db.models import PaperProjectRow, PaperVersionRow, SourceRow, SourceTextRow
from labcairn.material.ingest import ingest_into_store
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.security.approval import ApprovalLedger
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.integration

env = _shared_env

MOMENT = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
OWN_ORIGIN = "http://127.0.0.1:8000"


def _allow_all() -> PermissionPolicy:
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


def _task_context(
    env: StoreEnv,
    tmp_path: Path,
    *,
    name: str,
    title: str,
    bound_source_ids: tuple[SourceId, ...] = (),
) -> ApplicationContext:
    root = tmp_path / name
    (root / "materials").mkdir(parents=True)
    created = create_task(
        store=env.store(),
        policy=_allow_all(),
        workspace_root=root,
        title=title,
        goal=TaskGoal(
            objective="Name the task by the manuscript it binds.",
            success_criterion="A readable name, or the stored title when there is none.",
        ),
        source_dirs=(root / "materials",),
        bound_source_ids=bound_source_ids,
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=env.store(),
        policy=_allow_all(),
        ledger=ApprovalLedger(),
    )


def _source(env: StoreEnv, source_id: str, display_name: str, sha: str) -> None:
    env.session.add(
        SourceRow(
            source_id=source_id,
            kind="text",
            display_name=display_name,
            relative_path=f"materials/{source_id}.txt",
            content_sha256=sha,
            size_bytes=1,
            readability="readable",
            identifiers=[],
            ingested_at=MOMENT,
        )
    )


def _text(env: StoreEnv, sha: str, text: str) -> None:
    env.session.add(
        SourceTextRow(
            source_content_sha256=sha,
            extraction_version="test-extraction",
            locator_kind="text",
            locator_key="text:line=1",
            line_start=1,
            line_end=1,
            text=text,
            text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            created_at=MOMENT,
        )
    )


def _version(
    env: StoreEnv,
    *,
    version_id: str,
    source_id: str,
    sha: str,
    label: str,
    created_at: datetime,
) -> None:
    ensure_workspace(env.session, "ws-1")
    if env.session.get(PaperProjectRow, "proj-1") is None:
        env.session.add(
            PaperProjectRow(
                project_id="proj-1",
                workspace_id="ws-1",
                subject_pseudonym="subject-1",
                consent_ref=None,
                created_at=MOMENT,
            )
        )
    env.session.add(
        PaperVersionRow(
            version_id=version_id,
            project_id="proj-1",
            source_id=source_id,
            source_content_sha256=sha,
            version_label_raw=label,
            stage_candidate="draft",
            status="resolved",
            created_at=created_at,
        )
    )


def test_a_task_bound_to_a_manuscript_is_named_by_its_first_paragraph(
    env: StoreEnv, tmp_path: Path
) -> None:
    chain = build_chain(env.store(), tmp_path / "workspace")

    state = read_task_state(chain.context)
    assert state.task.title == "Recording the feedback chain"
    assert state.task.display_title == PARAGRAPH
    assert state.task.display_title_source == TITLE_FROM_CONTENT

    listed = list_tasks(chain.context)
    assert [task.display_title for task in listed] == [PARAGRAPH]
    assert [task.display_title_source for task in listed] == [TITLE_FROM_CONTENT]


def test_the_newest_bound_version_names_the_task(env: StoreEnv, tmp_path: Path) -> None:
    chain = build_chain(
        env.store(),
        tmp_path / "workspace",
        second_comments=(a_comment("201"),),
    )
    session = chain.context.store.session
    second_sha = session.scalar(
        select(SourceRow.content_sha256).where(SourceRow.source_id == chain.second_source_id)
    )
    assert second_sha is not None
    for row in session.scalars(
        select(SourceTextRow).where(SourceTextRow.source_content_sha256 == second_sha)
    ):
        row.text = "The second manuscript opens with this sentence."
    first_version = session.get(PaperVersionRow, chain.version_id)
    second_version = session.get(PaperVersionRow, chain.second_version_id)
    assert first_version is not None and second_version is not None
    first_version.created_at = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)
    second_version.created_at = datetime(2026, 5, 1, 9, 0, tzinfo=UTC)
    session.commit()

    state = read_task_state(chain.context)
    assert state.task.display_title == "The second manuscript opens with this sentence."

    # A task bound only to the older manuscript is named by that manuscript,
    # not by the newest version in the store.
    older = _task_context(
        env,
        tmp_path,
        name="older-only",
        title="Older manuscript task",
        bound_source_ids=(SourceId(chain.source_id),),
    )
    older_state = read_task_state(older)
    assert older_state.task.display_title == PARAGRAPH
    assert older_state.task.display_title_source == TITLE_FROM_CONTENT


def test_the_version_label_and_source_name_are_the_fallbacks(env: StoreEnv, tmp_path: Path) -> None:
    _source(env, "src-aaaaaaaaaaaaaaaa", "label-file.txt", "a" * 64)
    _version(
        env,
        version_id="ver-label",
        source_id="src-aaaaaaaaaaaaaaaa",
        sha="a" * 64,
        label="final-draft.docx",
        created_at=MOMENT,
    )
    _source(env, "src-bbbbbbbbbbbbbbbb", "The named file.txt", "b" * 64)
    _version(
        env,
        version_id="ver-name",
        source_id="src-bbbbbbbbbbbbbbbb",
        sha="b" * 64,
        label="",
        created_at=MOMENT,
    )
    env.session.commit()

    label_task = _task_context(
        env,
        tmp_path,
        name="label-task",
        title="Label task",
        bound_source_ids=(SourceId("src-aaaaaaaaaaaaaaaa"),),
    )
    label_state = read_task_state(label_task)
    assert label_state.task.display_title == "final-draft.docx"
    assert label_state.task.display_title_source == TITLE_FROM_VERSION_LABEL

    name_task = _task_context(
        env,
        tmp_path,
        name="name-task",
        title="Name task",
        bound_source_ids=(SourceId("src-bbbbbbbbbbbbbbbb"),),
    )
    name_state = read_task_state(name_task)
    assert name_state.task.display_title == "The named file.txt"
    assert name_state.task.display_title_source == TITLE_FROM_SOURCE_NAME


@pytest.mark.parametrize(
    ("first_paragraph", "expected"),
    [
        ("# Heading title", "Heading title"),
        ("## Second-level title ##", "Second-level title"),
        ("  - # List-wrapped title  ", "List-wrapped title"),
        ("1. Ordered title", "Ordered title"),
        ("Plain first paragraph.", "Plain first paragraph."),
    ],
)
def test_markdown_title_markers_are_not_part_of_the_derived_title(
    env: StoreEnv, tmp_path: Path, first_paragraph: str, expected: str
) -> None:
    sha = "d" * 64
    _source(env, "src-dddddddddddddddd", "manuscript.md", sha)
    _text(env, sha, first_paragraph)
    _version(
        env,
        version_id="ver-markdown",
        source_id="src-dddddddddddddddd",
        sha=sha,
        label="manuscript.md",
        created_at=MOMENT,
    )
    env.session.commit()
    context = _task_context(
        env,
        tmp_path,
        name="markdown-task",
        title="Markdown task",
        bound_source_ids=(SourceId("src-dddddddddddddddd"),),
    )

    state = read_task_state(context)
    assert state.task.display_title == expected
    assert state.task.display_title_source == TITLE_FROM_CONTENT


def test_a_docx_comment_never_names_the_task(env: StoreEnv, tmp_path: Path) -> None:
    """The title is the document's opening, not a comment in another part.

    Leading empty paragraphs push the first non-empty document paragraph to
    paragraph 3. The comment part's element path starts at 1, so an ordering
    that flattened path indices into one sequence would let the comment's row
    sort before the manuscript's own opening; the part rank and candidate
    filter keep the title in ``word/document.xml``.
    """
    chain = build_chain(
        env.store(),
        tmp_path / "workspace",
        paragraphs=("", "", "The manuscript title."),
        comments=(
            a_comment(
                "1",
                text="Define the parameter.",
                anchor_text="manuscript",
                paragraph=2,
            ),
        ),
    )

    state = read_task_state(chain.context)
    assert state.task.display_title == "The manuscript title."
    assert state.task.display_title_source == TITLE_FROM_CONTENT


def _pdf_bytes() -> bytes:
    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 720, "Indoor plants and attention")
    pdf.drawString(72, 700, "Abstract: a measurement paragraph.")
    pdf.drawString(72, 680, "Parameter estimates were reported.")
    pdf.showPage()
    pdf.drawString(72, 720, "Results")
    pdf.drawString(72, 700, "The second page reports the findings.")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def test_a_pdf_title_is_the_first_line_of_the_first_page(env: StoreEnv, tmp_path: Path) -> None:
    """A PDF page keeps its line breaks; the title is the first non-empty line.

    The whole page text contains the title, abstract and parameter lines, so
    taking the page row verbatim would make the card carry the abstract too.
    The title stops at the first line of the first page.
    """
    ingested = ingest_into_store(
        env.session,
        _pdf_bytes(),
        relative_path="materials/manuscript.pdf",
        display_name="manuscript.pdf",
        ingested_at=MOMENT,
    )
    source_id = str(ingested.material.source.source_id)
    sha = str(ingested.material.source.content_sha256)
    _version(
        env,
        version_id="ver-pdf",
        source_id=source_id,
        sha=sha,
        label="manuscript.pdf",
        created_at=MOMENT,
    )
    env.session.commit()
    context = _task_context(
        env,
        tmp_path,
        name="pdf-task",
        title="PDF task",
        bound_source_ids=(SourceId(source_id),),
    )

    state = read_task_state(context)
    assert state.task.display_title == "Indoor plants and attention"
    assert state.task.display_title_source == TITLE_FROM_CONTENT


def test_a_pdf_title_joins_wrapped_lines_and_stops_before_the_byline(
    env: StoreEnv, tmp_path: Path
) -> None:
    """A title wrapped over two PDF lines is complete on the card.

    The page's extracted text keeps the title's visual line break, so taking
    only the first non-empty line dropped the second half of the title. The
    wrapped block joins until the byline, and the abstract after it is not
    part of the title.
    """
    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 720, "ARCS: Towards Precise Text-to-SQL via")
    pdf.drawString(72, 700, "Structured Disambiguation")
    pdf.drawString(72, 680, "Example Author, Another Author")
    pdf.drawString(72, 660, "Abstract")
    pdf.drawString(72, 640, "A measurement paragraph.")
    pdf.showPage()
    pdf.save()
    ingested = ingest_into_store(
        env.session,
        buffer.getvalue(),
        relative_path="materials/arcs.pdf",
        display_name="arcs.pdf",
        ingested_at=MOMENT,
    )
    source_id = str(ingested.material.source.source_id)
    sha = str(ingested.material.source.content_sha256)
    _version(
        env,
        version_id="ver-arcs",
        source_id=source_id,
        sha=sha,
        label="arcs.pdf",
        created_at=MOMENT,
    )
    env.session.commit()
    context = _task_context(
        env,
        tmp_path,
        name="arcs-task",
        title="ARCS task",
        bound_source_ids=(SourceId(source_id),),
    )

    state = read_task_state(context)
    assert (
        state.task.display_title
        == "ARCS: Towards Precise Text-to-SQL via Structured Disambiguation"
    )
    assert state.task.display_title_source == TITLE_FROM_CONTENT


def test_a_long_opening_title_is_kept_complete(env: StoreEnv, tmp_path: Path) -> None:
    """The card wraps a long title instead of shortening it with an ellipsis."""
    long_title = "A measurement study of " + "very long opening words " * 8
    chain = build_chain(env.store(), tmp_path / "long-title", paragraphs=(long_title.strip(),))
    state = read_task_state(chain.context)
    assert state.task.display_title == long_title.strip()
    assert "…" not in state.task.display_title


def test_a_task_bound_to_no_manuscript_keeps_its_stored_title(
    env: StoreEnv, tmp_path: Path
) -> None:
    _source(env, "src-cccccccccccccccc", "plain.txt", "c" * 64)
    env.session.commit()
    context = _task_context(
        env,
        tmp_path,
        name="plain-task",
        title="install drill",
        bound_source_ids=(SourceId("src-cccccccccccccccc"),),
    )

    state = read_task_state(context)
    assert state.task.title == "install drill"
    assert state.task.display_title is None
    assert state.task.display_title_source is None


def test_the_routes_serve_the_derived_title(env: StoreEnv, tmp_path: Path) -> None:
    chain = build_chain(env.store(), tmp_path / "workspace")
    app = create_app(chain.context, event_source=UnwiredEventSource())
    with TestClient(app) as client:
        token = client.get("/session").json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Origin": OWN_ORIGIN}
        tasks = client.get("/tasks", headers=headers).json()
        state = client.get("/task", headers=headers).json()

    assert tasks[0]["title"] == "Recording the feedback chain"
    assert tasks[0]["display_title"] == PARAGRAPH
    assert tasks[0]["display_title_source"] == TITLE_FROM_CONTENT
    assert state["task"]["display_title"] == PARAGRAPH
    assert state["task"]["display_title_source"] == TITLE_FROM_CONTENT
