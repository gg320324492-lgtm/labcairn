"""The shape a role label takes, shared by the library and the consent record.

**One vocabulary, two callers.** A Skill's display name is a role pseudonym,
and so is the mentor's role label on a consent record and the curator's role
label on the same row. The words and the shape therefore live in one module:
a second list would be a second answer, and the consent would accept a label
the library refuses or the other way round.

**A structural rule, and it says what it can do.** It refuses the shapes a
person's name takes — spaces, capitals, a given name before a family name,
anything outside the role words — and it cannot tell a name that happens to
fit the shape. What the product can guarantee is that every stored name
starts with a role word and holds nothing but lowercase letters, digits and
hyphens.
"""

from __future__ import annotations

import re

#: The words a role pseudonym may start with. "advisor-2" and "reviewer-b"
#: are names a Skill may carry; "tianzhi-wang" is not.
ROLE_WORDS: tuple[str, ...] = (
    "advisor",
    "reviewer",
    "mentor",
    "editor",
    "curator",
    "chair",
    "coauthor",
    "lab",
    "panel",
    "journal",
)

#: The longest a role label may be, which is the column's own length.
MAX_ROLE_LABEL: int = 64

ROLE_PATTERN: re.Pattern[str] = re.compile(rf"^(?:{'|'.join(ROLE_WORDS)})(?:-[a-z0-9]+)*$")


def is_role_label(value: str) -> bool:
    """Whether *value* is shaped like a role pseudonym."""
    return len(value) <= MAX_ROLE_LABEL and bool(ROLE_PATTERN.match(value))
