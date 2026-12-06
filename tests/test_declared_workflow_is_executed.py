"""The plan the product serves and the stage rows ``src/`` writes are one vocabulary.

**What this watches.** The product serves a task's plan from
:func:`labcairn.application.stages.read_plan`, which answers from the
declaration in :mod:`labcairn.application.round_plan`. The store's stage rows
are written by the call sites in ``src/`` that name a stage: an approval's ask
(``ApprovalRequest(stage_name=...)``), a stage run
(``StageRequest(stage_name=...)``) and a direct ``records.ensure_stage(...)``.
The plan and the rows are two different things — one is a declaration, the other
is a record — so nothing in the running product makes them agree. This file is
what makes them agree: it reads the declaration, reads every name ``src/``
spells at a stage-writing call site, and refuses a tree in which the two sets
differ.

**Why the two directions are separate properties.** They fail for different
reasons, and neither one implies the other:

* **Declared and never written** is a promise the product cannot keep. The plan
  tells a reader the task will pass through a stage that nothing runs, so the
  step stays ``pending`` however far the task gets and anything drawn from the
  plan reports work as waiting that never starts. A plan could hold this
  property while every row the product writes is declared.
* **Written and never declared** is a fact the product hides. Work happens
  under a name the plan does not carry, so the plan cannot report progress
  through it and the step that should show it is drawn as untouched. A tree
  could hold this property while the plan still names a stage nobody runs.

So each direction is its own test with its own message. One test that asserted
set equality would report *that* the two disagree and leave a reader to work
out which side is wrong; two tests say which side moved.

**What the scan can and cannot see.** A name ``src/`` itself spells is read: a
string literal, a module constant, or an enum member of a stage vocabulary. A
name that arrives as a value — a request's field, a function parameter, an HTTP
body — is a *pass-through*: the witness cannot see through it, so the
pass-throughs are pinned and a new one fails here rather than passing unseen.

**The two writers that are outside the plan, and why they are named.** The
report line's own vocabulary (:class:`~labcairn.skills.artifacts.StageName`) is
spelled through its enum and is declared by ``research_report_skill()``; it is
the report line's stage runner, not a step of the round, and the round's plan
does not serve it. The generic consent command (``labcairn task
approval-request``) asks for an arbitrary operation and so belongs to no
workflow; its ask names no stage and is written under the ask's own default.
That is one call site, it is pinned here, and any other ask that names no stage
fails — because a second one would be a second place where a row is written
under a name the plan does not carry.

**The front end asks under names too.** A stage name can arrive over the wire —
``POST /approvals`` and ``POST /stages`` take it from the body — and the
service writes the row. So the front end's request bodies are read as well, for
the names they spell, and a name there is held to the same rule. The figure's
ask is the one the front end sends that the plan does not carry: a figure is
drawn from a source's material, which is an analysis of the material and not a
step of the revision round, so the plan has no step to report it under and the
row is where the steps show it. The name belongs to
:data:`labcairn.application.analysis.ANALYSIS_STAGE_NAME`, and the front end's
copy is compared with it here and in ``web/src/views/stageFeedback.test.ts``.
"""

from __future__ import annotations

import ast
import importlib
import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Final

from labcairn.application.analysis import ANALYSIS_STAGE_NAME
from labcairn.application.approvals import ApprovalRequest
from labcairn.application.round_plan import ROUND_STAGES
from labcairn.skills.artifacts import StageName
from labcairn.skills.declaration import research_report_skill

# **No protocol marker on purpose.** This is a repository gate, not a unit of
# the protocol's five classes, and the evaluation partition files it as one:
# a file that declares ``unit`` and is filed under the repository class says
# two different things about itself, which is what
# ``tests/test_evaluation_harness.py`` refuses.

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
SRC_ROOT: Final = REPO_ROOT / "src"

#: The callables whose argument *is* a stage name, and where it sits when it is
#: passed positionally. A call that names its stage somewhere else is a writer
#: this witness does not read.
NAME_ARGUMENTS: Final[dict[str, int]] = {
    "ensure_stage": 2,
    "StageRequest": 0,
    "ApprovalRequest": 2,
    "record_completed_stage": 1,
}

#: The stage the approval's ask is written under when a caller names none.
APPROVAL_DEFAULT_STAGE: Final = next(
    field.default for field in fields(ApprovalRequest) if field.name == "stage_name"
)

#: The one ask in ``src/`` that names no stage: the generic consent command,
#: which asks for an arbitrary operation and belongs to no workflow. It is
#: pinned by module and function, so a second such ask fails rather than
#: passing as "the generic one".
GENERIC_CONSENT_ASK: Final = ("labcairn.cli.commands", "task_approval_request")

#: The front end's source tree, where the request bodies a page sends are built.
FRONT_END_ROOT: Final = REPO_ROOT / "web" / "src"

#: A stage name spelled in one of those bodies.
_FRONT_END_STAGE_NAME: Final = re.compile(r"stage_name:\s*'([^']+)'")

#: The one name the front end asks under that the plan does not carry: the
#: figure's ask, in the body ``analysisApprovalBody`` builds.
FIGURE_ASK: Final = ("web/src/api/paths.ts", str(ANALYSIS_STAGE_NAME))

_MISSING: Final = object()


@dataclass(frozen=True, slots=True)
class Writer:
    """One name ``src/`` spells at a stage-writing call site."""

    name: str
    module: str
    function: str
    line: int
    spelling: str
    #: Whether the name is spelled through the report line's own enum.
    report_line: bool
    #: Whether this is the ask's own default, which the caller did not name.
    default: bool


@dataclass(frozen=True, slots=True)
class PassThrough:
    """A stage name that arrives as a value, which this witness cannot read."""

    module: str
    line: int
    spelling: str


@dataclass(frozen=True, slots=True)
class Hidden:
    """A stage-writing call whose name this witness does not read."""

    module: str
    line: int
    callee: str


@dataclass(frozen=True, slots=True)
class Scan:
    writers: tuple[Writer, ...]
    pass_throughs: tuple[PassThrough, ...]
    hidden: tuple[Hidden, ...]


def _module_name(path: Path) -> str:
    return ".".join(path.relative_to(SRC_ROOT).with_suffix("").parts)


def _aliases(tree: ast.Module) -> dict[str, tuple[str, str | None]]:
    """Every name the file imports, whatever scope the import sits in."""
    found: dict[str, tuple[str, str | None]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module is not None:
            for alias in node.names:
                found[alias.asname or alias.name] = (node.module, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                found[alias.asname or alias.name.split(".")[0]] = (alias.name, None)
    return found


def _value(expr: ast.expr, module: str, aliases: dict[str, tuple[str, str | None]]) -> object:
    """What an expression evaluates to, or ``_MISSING`` when it is a value in motion."""
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    if isinstance(expr, ast.Name):
        if expr.id in aliases:
            source, attribute = aliases[expr.id]
            imported = importlib.import_module(source)
            return imported if attribute is None else getattr(imported, attribute, _MISSING)
        return getattr(importlib.import_module(module), expr.id, _MISSING)
    if isinstance(expr, ast.Attribute):
        inner = _value(expr.value, module, aliases)
        return _MISSING if inner is _MISSING else getattr(inner, expr.attr, _MISSING)
    return _MISSING


def _spelled_with(
    expr: ast.expr,
    vocabulary: type[StageName],
    module: str,
    aliases: dict[str, tuple[str, str | None]],
) -> bool:
    """Whether the expression reaches its string through the vocabulary's own enum."""
    if isinstance(expr, ast.Attribute):
        if isinstance(_value(expr.value, module, aliases), vocabulary):
            return True
        return _spelled_with(expr.value, vocabulary, module, aliases)
    if isinstance(expr, ast.Name):
        return isinstance(_value(expr, module, aliases), vocabulary)
    return False


def _callee(func: ast.expr) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def _argument(call: ast.Call, index: int, keyword: str) -> ast.expr | None:
    for named in call.keywords:
        if named.arg == keyword:
            return named.value
    return call.args[index] if len(call.args) > index else None


def _name_expression(call: ast.Call, callee: str) -> ast.expr | None:
    """The expression that carries the stage name into this call, if it has one."""
    if callee in NAME_ARGUMENTS:
        return _argument(call, NAME_ARGUMENTS[callee], "stage_name")
    for named in call.keywords:
        if named.arg == "stage_name":
            return named.value
    return None


def _bound_to_stage_request(name: ast.Name, tree: ast.Module) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or target.id != name.id:
            continue
        if isinstance(node.value, ast.Call) and _callee(node.value.func) == "StageRequest":
            return True
    return False


def _request_is_visible(request: ast.expr | None, tree: ast.Module) -> bool:
    """Whether a ``run_stage`` call's request carries a name the scan reads."""
    if isinstance(request, ast.Call):
        if _callee(request.func) == "StageRequest":
            return True
        return any(named.arg == "stage_name" for named in request.keywords)
    if isinstance(request, ast.Name):
        return _bound_to_stage_request(request, tree)
    return False


def _functions(tree: ast.Module) -> dict[int, str]:
    """The function each node sits in, by the node's line."""
    found: dict[int, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            for line in range(node.lineno, (node.end_lineno or node.lineno) + 1):
                found[line] = node.name
    return found


def _scan() -> Scan:
    writers: list[Writer] = []
    pass_throughs: list[PassThrough] = []
    hidden: list[Hidden] = []
    for path in sorted(SRC_ROOT.rglob("*.py")):
        module = _module_name(path)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = _aliases(tree)
        functions = _functions(tree)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            callee = _callee(node.func)
            function = functions.get(node.lineno, "<module>")
            expression = _name_expression(node, callee)
            if callee in NAME_ARGUMENTS and expression is None:
                if callee == "ApprovalRequest":
                    writers.append(
                        Writer(
                            name=str(APPROVAL_DEFAULT_STAGE),
                            module=module,
                            function=function,
                            line=node.lineno,
                            spelling="<the ask's default>",
                            report_line=False,
                            default=True,
                        )
                    )
                else:
                    hidden.append(Hidden(module=module, line=node.lineno, callee=callee))
            if expression is not None:
                spelling = ast.unparse(expression)
                value = _value(expression, module, aliases)
                if isinstance(value, str):
                    writers.append(
                        Writer(
                            name=str(value),
                            module=module,
                            function=function,
                            line=node.lineno,
                            spelling=spelling,
                            report_line=_spelled_with(expression, StageName, module, aliases),
                            default=False,
                        )
                    )
                else:
                    pass_throughs.append(
                        PassThrough(module=module, line=node.lineno, spelling=spelling)
                    )
            if callee == "run_stage" and not _request_is_visible(
                _argument(node, 1, "request"), tree
            ):
                hidden.append(Hidden(module=module, line=node.lineno, callee=callee))
    return Scan(tuple(writers), tuple(pass_throughs), tuple(hidden))


def _front_end_asks() -> tuple[tuple[str, str, int], ...]:
    """Every stage name the front end's request bodies send, with where it is."""
    found: list[tuple[str, str, int]] = []
    for path in sorted(FRONT_END_ROOT.rglob("*.ts*")):
        if ".test." in path.name or path.name == "generated.ts":
            continue
        text = path.read_text(encoding="utf-8")
        for match in _FRONT_END_STAGE_NAME.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            found.append((path.relative_to(REPO_ROOT).as_posix(), match.group(1), line))
    return tuple(found)


_SCAN: Final = _scan()


def _declared_rows() -> dict[str, tuple[str, ...]]:
    """The stages the served plan declares, each with the store rows it reads."""
    return {spec.stage.value: spec.rows for spec in ROUND_STAGES}


def _plan_rows() -> set[str]:
    return {row for rows in _declared_rows().values() for row in rows}


def test_every_stage_the_plan_declares_has_a_writer_in_src() -> None:
    """Direction one: nothing the plan promises is a stage no code runs."""
    written = {writer.name for writer in _SCAN.writers}
    unwritten = {
        stage: [row for row in rows if row not in written]
        for stage, rows in _declared_rows().items()
        if any(row not in written for row in rows)
    }
    assert not unwritten, (
        "the plan declares stages that nothing in src/ writes a stage row for, "
        f"so the plan can only ever report them as waiting: {unwritten}"
    )


def test_every_stage_row_src_writes_is_declared_by_the_plan() -> None:
    """Direction two: nothing the product runs is a stage the plan does not carry."""
    declared = _plan_rows()
    undeclared = sorted(
        {
            (writer.name, f"{writer.module}:{writer.line}")
            for writer in _SCAN.writers
            if writer.name not in declared
            and not writer.report_line
            and (writer.module, writer.function) != GENERIC_CONSENT_ASK
        }
    )
    assert not undeclared, (
        "src/ writes stage rows under names the plan does not declare, so the "
        f"plan cannot report progress through them: {undeclared}"
    )


def test_every_stage_name_the_front_end_asks_under_is_declared_or_the_figure_s() -> None:
    """A name the front end sends is a name the service writes a row under."""
    outside = sorted(
        (where, name) for where, name, _line in _front_end_asks() if name not in _plan_rows()
    )
    assert outside == [FIGURE_ASK], (
        "the front end asks under these stage names, which the plan does not "
        "declare, so the service writes rows the plan does not carry: "
        f"{outside}. The figure's ask is the one that is right — a figure is "
        "an analysis of the material, not a step of the revision round — and "
        "any other is a name to declare or to stop sending."
    )


def test_the_generic_consent_command_is_the_only_ask_that_names_no_stage() -> None:
    """The one writer outside the plan is the one this file says it is."""
    naming_none = sorted(
        {(writer.module, writer.function) for writer in _SCAN.writers if writer.default}
    )
    assert naming_none == [GENERIC_CONSENT_ASK], (
        "an ask that names no stage is written under the ask's own default, a "
        "name the plan does not carry. Exactly one is expected — the generic "
        f"consent command — and these are not it: {naming_none}"
    )


def test_a_name_spelled_through_the_report_vocabulary_is_one_the_report_line_declares() -> None:
    """The report line's enum is the one vocabulary written outside the plan."""
    report_line = {stage.value for stage in StageName}
    declared_by_report = {spec.stage.value for spec in research_report_skill().stages}
    assert report_line <= declared_by_report
    written = {writer.name for writer in _SCAN.writers if writer.report_line}
    assert written <= declared_by_report, (
        f"src/ writes report-line stage rows its own declaration does not name: "
        f"{sorted(written - declared_by_report)}"
    )


def test_no_stage_writer_hides_its_name_from_this_witness() -> None:
    """Every stage-writing call names its stage where the scan reads it."""
    assert not _SCAN.hidden, (
        "these calls write a stage row under a name this witness does not read: "
        f"{[(hidden.module, hidden.line, hidden.callee) for hidden in _SCAN.hidden]}"
    )


def test_the_stage_names_that_arrive_as_values_are_the_ones_this_witness_expects() -> None:
    """A new pass-through is a new way for an undeclared row to be written."""
    found = sorted({(entry.module, entry.spelling) for entry in _SCAN.pass_throughs})
    expected = sorted(
        {
            ("labcairn.api.routes", "body.stage_name"),
            ("labcairn.application.approvals", "request.stage_name"),
            ("labcairn.application.revision_loop", "stage_name"),
            ("labcairn.application.stages", "request.stage_name"),
        }
    )
    assert found == expected, (
        "the stage names that reach a writer as a value have changed. A name "
        "this witness cannot read is a row it cannot check against the plan: "
        f"{found}"
    )
