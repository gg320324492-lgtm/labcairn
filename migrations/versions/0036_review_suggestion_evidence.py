"""a suggestion carries the evidence it rests on

Revision ID: 0036
Revises: 0035
Create Date: 2026-12-02

**Why this revision exists.** Plan §6.2 asks the workbench to show "the advice
and the evidence it rests on"; ADR-0018 D3 puts ``evidence_refs`` on the
advice's typed output, and ADR-0017 D5 defines the references as "what
decided it — the evidence rows, the check log, or the person". The review
seam's ``review_suggestions`` table carried no such column, so a suggestion
written with evidence could not be stored: the application layer refused the
write by name rather than recording a proposal that read as standing on
nothing. This revision adds the column, and the feature becomes whole.

**The column's shape is the chain's own.** ``response_links``,
``followup_assessments`` and ``reply_settlements`` already carry
``evidence_refs`` as a JSON list of opaque strings (revisions 0014 and later
built them), so this column mirrors them rather than inventing a second
spelling of the same vocabulary: one list of references, empty while a
proposal names nothing, interpreted by nothing here.

**``nullable=False`` with a server default, because the table it joins is
not empty.** Every suggestion recorded before this revision was a proposal
standing on its own words — nothing cited — and that is the state the empty
list means. The default is the fact about those rows (the way revision 0030's
``shared_scope`` default names the scope every rule predating it had), not a
blank somebody has to remember to fill.

**Direct DDL, for the reason 0032 records.** Batch mode reflects the live
schema; a column add is the one alteration batch mode is safe with, and the
statement below is the one it issues.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0036"
down_revision: str | None = "0035"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "review_suggestions",
        sa.Column(
            "evidence_refs",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'"),
        ),
    )


def downgrade() -> None:
    op.drop_column("review_suggestions", "evidence_refs")
