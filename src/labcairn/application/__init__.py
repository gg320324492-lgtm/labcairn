"""The application layer: the operations the CLI, the API and the UI all call.

``docs/plans/LC-P1-11-12-task-breakdown.md`` §2.5 is the requirement: *"CLI/
API/UI call same application layer"*, and the acceptance clause behind it is
*"CLI and UI show identical Task state"*. A property like that is not made by
three implementations agreeing; it is made by there being one implementation
for the three to call.

What the layer is for
---------------------

**It is the only way to the task state.** Everything here reads and writes
through :class:`~labcairn.db.repository.TaskStore`, so a surface that holds an
:class:`~labcairn.application.context.ApplicationContext` can call the layer and
a surface that does not cannot reach the task at all. That is what makes it a
seam rather than a convenience: a guard applied to an operation applies to
every caller, because there is only one caller path.

**Every operation on the task's own state goes through the capability model.**
The capability id, the policy verdict and the approval ledger's ``consume`` —
with the arguments' digest recomputed at the moment of use — are applied in
:mod:`labcairn.application.consent`, once, for every such operation. So a
surface cannot grant itself a permission the other surfaces would not, and
the question "may this happen?" is answered in one place.

**The exceptions are named, not hidden.** Some operations do not ask the
capability model, and the table below says which and why. The reason is
always the same shape: the rows they reach name **no resource of their own**,
so the permission that governs them is the permission on something else, and
it is asked where that something is named. A row that names no path cannot be
judged by a policy about paths. The modules that hold those operations carry
the argument in full: :mod:`labcairn.application.chain`,
:mod:`labcairn.application.guidance` and :mod:`labcairn.application.roles`
say which permission governs them and who asks it.

**Every operation returns data.** A CLI's ``--json`` output and an API's
response body are the same model, rendered the same way, because
``docs/ARCHITECTURE.md`` says formatting must never be load-bearing for a
machine-readable command.

One refusal, one shape
-----------------------

Every refusal raises :class:`~labcairn.application.refusal.ApplicationRefusedError`
with a machine-readable reason and a message that names what was wrong. A
surface renders it with :meth:`~labcairn.application.refusal.ApplicationRefusedError.to_payload`
and does not need to know which operation produced it.

The operations
--------------

=========================  ===========================================
Operation                  Capability
=========================  ===========================================
``create_task``            ``fs.write``
``read_task_state``        ``fs.read``
``read_events``            ``fs.read``
``list_tasks``             ``fs.list``
``run_stage``              the caller's
``read_plan``              ``fs.read``
``read_steps``             ``fs.read``
``list_sources``           ``source.inventory``
``inspect_source``         ``source.inventory``
``list_source_addresses``  ``source.inventory``
``record_claim``           ``source.inventory``
``record_model_proposal``  ``source.inventory``
``attest_claim``           ``source.inventory``
``verify_claim``           — (the record's own log)
``relocate_claim``         ``source.inventory``
``confirm_proposal``       ``source.inventory``
``claim_extraction_use``   ``model.request``
``extract_claim``          ``model.request``
``list_task_records``      ``fs.read``
``ingest_material``        ``source.inventory``
``list_artifacts``         ``fs.list``
``read_artifact``          ``fs.read``
``request_approval``       the caller's
``grant_approval``         — (it *is* the consent)
``consume_approval``       the approved one
``render_report``          ``report.render``
``run_figure``             ``analysis.run``
``check_chart_recipe``     — (pre-consent recipe check)
``record_project``         ``fs.write``
``record_version``         ``source.inventory``
``record_edge``            ``source.inventory``
``record_confirmation``    ``source.inventory``
``read_project``           ``fs.read``
``read_version``           ``source.inventory``
``read_edge``              ``source.inventory``
``list_versions``          ``source.inventory``
``list_edges``             ``source.inventory``
``list_rejections``        — (the project's own rows)
``describe_abandoned``     — (the task's own operations)
``reconcile_abandoned``    — (the task's own operations)
``resolve_abandoned``      — (the task's own operations)
``record_identifier``      ``fs.write``
``request_outbound_resolution``
                           ``fs.write``
``confirm_identifier_resolution``
                           ``fs.write``
``list_task_identifiers``  ``fs.read``
``list_skills``            — (the organization's own rows)
``read_skill``             — (the organization's own rows)
``distil_skill``           ``source.inventory``
``archive_skill``          — (the organization's own rows)
``select_round_skill``     — (the round's own rows)
``clear_round_skill``      — (the round's own rows)
``read_round_skill``       — (the round's own rows)
``import_context``         ``fs.read``
``list_imports``           ``fs.read``
``load_import_file``       — (the CLI's own file read)
``read_import``            ``fs.read``
``run_import``             ``fs.write``
=========================  ===========================================

**The mentor line's own rows.** The operations below reach rows that belong
to a paper project, to the guidance memory and to the role contracts rather
than to a task. **The reads of them name no path**, so no read is judged by a
policy about paths: the permission that governs what a reader may be shown is
the permission on the material, and it is asked where the material is named —
the retrieval asks it per source at serve time and drops the sources the
reader may not reach (ADR-0003 C5). A role contract names no material either,
and it holds its own boundary: the capabilities it lists, and the actions it
forbids.

**The chain's write doors are the exception, and they are listed with the
permission they answer to.** A write that reads a manuscript names that
manuscript's path, and the door asks the permission on it before it reads a
byte: ``source.read`` where the row is made from the bytes of one file,
``source.inventory`` where it is made from the materials of several. The
capability below is the one the domain function's own `consent` call asks —
not the one its reader would guess. :func:`settle_reply` is conditional and
the row says so: a pending settlement, or one whose anchor is ``unknown``,
names no material and asks nothing; one that resolves an address reads the
manuscript it places the change in.

**And the checks name no material either.** A check is a question a reader
runs against a manuscript, and the rule it decides is a rule of the memory
— neither names a path, and neither is reachable by anybody but through the
operations below. **A check that a rule names is part of that rule's
version**, so the binding is made against a version and a new version starts
with none.

**And the loop that runs the roles.** :mod:`labcairn.application.roles_run`
routes a request to the roles it names and runs those and no others. Its
two operations are listed with the mentor line's rows because they are bound
by the same boundary: **a role's contract decides what may be asked of it,
and the run asks only what the contract lists.** The model call the loop
may spend is spent through the model path, and the consent it asks for is
the consent layer's.

Centralising these reads is what makes a guard added to those modules reach
**every** caller, which is the property the seam exists for.

====================================  ========================================
Operation  The permission that governs it
====================================  ========================================
``read_comments``                     the material's — asked where it is named
``read_edits``                        the material's — asked where it is named
``read_response_states``              the material's — asked where it is named
``read_replies``                      the material's — asked where it is named
``read_material_paths``               the material's — asked where it is named
``read_project_graph``                the material's — asked where it is named
``read_issue_keys``                   the material's — asked where it is named
``record_feedback``                   ``source.read``, asked at the door on the manuscript
``record_edit``                       ``source.inventory``, on both materials
``record_revision_events``            ``source.read``, asked at the door on the manuscript
``record_response``                   ``source.inventory``, on the comment's material
``settle_reply``                      ``source.read``, only when it places the change
``record_assessment``                 ``source.inventory``, on the project's materials
``read_guidance_rule``                the material's — asked where it is named
``read_guidance_rules``               the material's — asked where it is named
``read_guidance_rule_version``        the material's — asked where it is named
``write_guidance_rule_version``       the material's — asked where it is named
``write_guidance_rule_confirmation``  the material's — asked where it is named
``write_guidance_rule_resolution``    the material's — asked where it is named
``write_guidance_rule_withdrawal``    the material's — asked where it is named
``write_guidance_counterexample``     the material's — asked where it is named
``read_guidance_check``               the material's — asked where it is named
``read_guidance_checks``              the material's — asked where it is named
``read_guidance_rule_checks``         the material's — asked where it is named
``read_guidance_check_rules``         the material's — asked where it is named
``read_guidance_rule_project_ids``    the material's — asked where it is named
``write_guidance_check``              the material's — asked where it is named
``write_guidance_check_confirmation`` the material's — asked where it is named
``write_guidance_check_withdrawal``   the material's — asked where it is named
``write_guidance_rule_check``         the material's — asked where it is named
``write_guidance_rule_publication``   the material's — asked where it is named
``write_guidance_rule_retraction``    the material's — asked where it is named
``read_role_spec``                    the contract's own allowed capabilities
``write_role_spec``                   the contract's own allowed capabilities
``request_role_run``                  the contract's own allowed capabilities
``run_role_run``                      the contract's own allowed capabilities
``run_role_run_service``              the contract's own allowed capabilities
``the_role_run_question``             the contract's own allowed capabilities
``run_round_quality_checks``          ``fs.read`` — the round's own records
====================================  ========================================

**The paper-project listing lives in its own module.**
:func:`labcairn.application.trajectory.list_paper_projects` reads only the
paper projects a caller has already named. It is not aggregated into this
package's namespace because that import would close a cycle (see the note
above); the capability is no different for being reached from the submodule.

**And one of them is not the mentor's rows at all.** ``read_replies`` reads
the exchanges a *response document* holds: a reviewer's objection and the
authors' answer. **It is not the mentor's exchange and not the student's** —
it is the paper's own review history — and it is listed here because the
permission that governs it is the same one: the permission on the material,
asked where the material is named. **The chain's keys, its judgements and
its issue keys do not reach it**, because a reply is a record of what was
said rather than a verdict on anything.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from labcairn.application.analysis import (
        ChartRecipeCheck,
        FigureRequest,
        FigureRun,
        check_chart_recipe,
        run_figure,
    )
    from labcairn.application.approvals import (
        ApprovalConsumed,
        ApprovalGranted,
        ApprovalRequest,
        ApprovalRequested,
        ApprovalUse,
        consume_approval,
        grant_approval,
        request_approval,
    )
    from labcairn.application.artifacts import (
        ArtifactContent,
        ArtifactView,
        list_artifacts,
        read_artifact,
    )
    from labcairn.application.chain import (
        ChainComment,
        ChainEdge,
        ChainEdit,
        ChainReply,
        ProjectGraph,
        read_comments,
        read_edits,
        read_issue_keys,
        read_material_paths,
        read_project_graph,
        read_replies,
        read_response_states,
        record_assessment,
        record_edit,
        record_feedback,
        record_response,
        record_revision_events,
        settle_reply,
    )
    from labcairn.application.context import ApplicationContext
    from labcairn.application.events import (
        EventPage,
        read_events,
    )
    from labcairn.application.evidence import (
        ClaimRecorded,
        ClaimRelocated,
        ClaimRequest,
        ClaimVerified,
        ProposalSettled,
        SourceAddress,
        attest_claim,
        confirm_proposal,
        list_source_addresses,
        list_task_records,
        record_claim,
        record_model_proposal,
        relocate_claim,
        verify_claim,
    )
    from labcairn.application.extraction import (
        ClaimExtractionBackend,
        ExtractClaimRequest,
        ExtractedClaimModel,
        claim_extraction_use,
        extract_claim,
    )
    from labcairn.application.guidance import (
        CheckDraft,
        RuleDraft,
        read_guidance_check,
        read_guidance_check_rules,
        read_guidance_checks,
        read_guidance_rule,
        read_guidance_rule_checks,
        read_guidance_rule_project_ids,
        read_guidance_rule_version,
        read_guidance_rules,
        write_guidance_check,
        write_guidance_check_confirmation,
        write_guidance_check_withdrawal,
        write_guidance_counterexample,
        write_guidance_rule_check,
        write_guidance_rule_confirmation,
        write_guidance_rule_publication,
        write_guidance_rule_resolution,
        write_guidance_rule_retraction,
        write_guidance_rule_version,
        write_guidance_rule_withdrawal,
    )
    from labcairn.application.identifiers import (
        IdentifierRecorded,
        IdentifierRequest,
        confirm_identifier_resolution,
        list_task_identifiers,
        record_identifier,
        request_outbound_resolution,
    )
    from labcairn.application.imports import (
        ImportContext,
        ImportJob,
        ImportList,
        ImportStep,
        import_context,
        list_imports,
        load_import_file,
        read_import,
        run_import,
    )
    from labcairn.application.material_ingestion import (
        IngestedFile,
        IngestFailure,
        MaterialIngested,
        ingest_material,
    )
    from labcairn.application.models import Result
    from labcairn.application.papers import (
        ConfirmationRecorded,
        ConfirmationRequest,
        EdgeRequest,
        EdgeStored,
        ProjectRequest,
        ProjectStored,
        VersionRequest,
        VersionStored,
        list_edges,
        list_rejections,
        list_versions,
        read_edge,
        read_project,
        read_version,
        record_confirmation,
        record_edge,
        record_project,
        record_version,
    )
    from labcairn.application.quality_checks import (
        CheckOutcome,
        QualityCheckFact,
        RoundQualityReport,
        run_round_quality_checks,
    )
    from labcairn.application.recovery import (
        describe_abandoned,
        reconcile_abandoned,
        resolve_abandoned,
    )
    from labcairn.application.refusal import (
        ApplicationRefusal,
        ApplicationRefusedError,
    )
    from labcairn.application.reports import (
        DEFAULT_TEMPLATE_ID,
        REPORT_TEMPLATES,
        ReportRendered,
        ReportRequest,
        render_report,
    )
    from labcairn.application.roles import (
        RoleSpecDraft,
        read_role_spec,
        write_role_spec,
    )
    from labcairn.application.roles_run import (
        CritiqueJudgement,
        GuidanceJudgement,
        MaterialAddress,
        ModelCallPlan,
        RoleRunBackend,
        RoleRunQuestion,
        RoleRunRequest,
        RoleRunResult,
        RoleRunTicket,
        TrajectoryJudgement,
        request_role_run,
        run_role_run,
        run_role_run_service,
        the_role_run_question,
    )
    from labcairn.application.skill_library import (
        RoundSkillSelection,
        SkillCount,
        SkillDetail,
        SkillProvenance,
        SkillSummary,
        archive_skill,
        clear_round_skill,
        distil_skill,
        list_skills,
        read_round_skill,
        read_skill,
        select_round_skill,
    )
    from labcairn.application.sources import (
        SourceView,
        inspect_source,
        list_sources,
    )
    from labcairn.application.stages import (
        PlanStage,
        StageOutcome,
        StageRequest,
        StageRun,
        StageWork,
        TaskPlan,
        TaskStep,
        read_plan,
        read_steps,
        run_stage,
    )
    from labcairn.application.tasks import (
        TaskCreated,
        TaskState,
        create_task,
        list_tasks,
        read_task_state,
    )

#: Every name this package exports, and the module that owns it.
#: **The package is a lazy index, not an eager import.** Importing the
#: application package used to import every operation module — the analysis
#: chart stack, the report renderers, the provider loop — so a CLI command
#: that only read a task paid for all of them. The names are resolved on
#: first use and cached in this module's globals, so `from
#: labcairn.application import read_task_state` imports only the module that
#: owns it.
_EXPORTS: dict[str, str] = {
    "ApplicationContext": "labcairn.application.context",
    "ApplicationRefusal": "labcairn.application.refusal",
    "ApplicationRefusedError": "labcairn.application.refusal",
    "ApprovalConsumed": "labcairn.application.approvals",
    "ApprovalGranted": "labcairn.application.approvals",
    "ApprovalRequest": "labcairn.application.approvals",
    "ApprovalRequested": "labcairn.application.approvals",
    "ApprovalUse": "labcairn.application.approvals",
    "ArtifactContent": "labcairn.application.artifacts",
    "ArtifactView": "labcairn.application.artifacts",
    "ChainComment": "labcairn.application.chain",
    "ChainEdge": "labcairn.application.chain",
    "ChainEdit": "labcairn.application.chain",
    "ChainReply": "labcairn.application.chain",
    "CheckDraft": "labcairn.application.guidance",
    "CheckOutcome": "labcairn.application.quality_checks",
    "ClaimExtractionBackend": "labcairn.application.extraction",
    "ClaimRecorded": "labcairn.application.evidence",
    "ClaimRelocated": "labcairn.application.evidence",
    "ClaimRequest": "labcairn.application.evidence",
    "ClaimVerified": "labcairn.application.evidence",
    "ConfirmationRecorded": "labcairn.application.papers",
    "ConfirmationRequest": "labcairn.application.papers",
    "CritiqueJudgement": "labcairn.application.roles_run",
    "DEFAULT_TEMPLATE_ID": "labcairn.application.reports",
    "EdgeRequest": "labcairn.application.papers",
    "EdgeStored": "labcairn.application.papers",
    "EventPage": "labcairn.application.events",
    "ExtractClaimRequest": "labcairn.application.extraction",
    "ExtractedClaimModel": "labcairn.application.extraction",
    "ChartRecipeCheck": "labcairn.application.analysis",
    "FigureRequest": "labcairn.application.analysis",
    "FigureRun": "labcairn.application.analysis",
    "GuidanceJudgement": "labcairn.application.roles_run",
    "IdentifierRecorded": "labcairn.application.identifiers",
    "IdentifierRequest": "labcairn.application.identifiers",
    "ImportContext": "labcairn.application.imports",
    "ImportJob": "labcairn.application.imports",
    "ImportList": "labcairn.application.imports",
    "ImportStep": "labcairn.application.imports",
    "IngestFailure": "labcairn.application.material_ingestion",
    "IngestedFile": "labcairn.application.material_ingestion",
    "MaterialAddress": "labcairn.application.roles_run",
    "MaterialIngested": "labcairn.application.material_ingestion",
    "ModelCallPlan": "labcairn.application.roles_run",
    "PlanStage": "labcairn.application.stages",
    "ProjectGraph": "labcairn.application.chain",
    "ProjectRequest": "labcairn.application.papers",
    "ProjectStored": "labcairn.application.papers",
    "ProposalSettled": "labcairn.application.evidence",
    "QualityCheckFact": "labcairn.application.quality_checks",
    "REPORT_TEMPLATES": "labcairn.application.reports",
    "ReportRendered": "labcairn.application.reports",
    "ReportRequest": "labcairn.application.reports",
    "Result": "labcairn.application.models",
    "RoleRunBackend": "labcairn.application.roles_run",
    "RoleRunQuestion": "labcairn.application.roles_run",
    "RoleRunRequest": "labcairn.application.roles_run",
    "RoleRunResult": "labcairn.application.roles_run",
    "RoleRunTicket": "labcairn.application.roles_run",
    "RoleSpecDraft": "labcairn.application.roles",
    "RoundQualityReport": "labcairn.application.quality_checks",
    "RoundSkillSelection": "labcairn.application.skill_library",
    "RuleDraft": "labcairn.application.guidance",
    "SkillCount": "labcairn.application.skill_library",
    "SkillDetail": "labcairn.application.skill_library",
    "SkillProvenance": "labcairn.application.skill_library",
    "SkillSummary": "labcairn.application.skill_library",
    "SourceAddress": "labcairn.application.evidence",
    "SourceView": "labcairn.application.sources",
    "StageOutcome": "labcairn.application.stages",
    "StageRequest": "labcairn.application.stages",
    "StageRun": "labcairn.application.stages",
    "StageWork": "labcairn.application.stages",
    "TaskCreated": "labcairn.application.tasks",
    "TaskPlan": "labcairn.application.stages",
    "TaskState": "labcairn.application.tasks",
    "TaskStep": "labcairn.application.stages",
    "TrajectoryJudgement": "labcairn.application.roles_run",
    "VersionRequest": "labcairn.application.papers",
    "VersionStored": "labcairn.application.papers",
    "archive_skill": "labcairn.application.skill_library",
    "attest_claim": "labcairn.application.evidence",
    "check_chart_recipe": "labcairn.application.analysis",
    "claim_extraction_use": "labcairn.application.extraction",
    "clear_round_skill": "labcairn.application.skill_library",
    "confirm_identifier_resolution": "labcairn.application.identifiers",
    "confirm_proposal": "labcairn.application.evidence",
    "consume_approval": "labcairn.application.approvals",
    "create_task": "labcairn.application.tasks",
    "describe_abandoned": "labcairn.application.recovery",
    "distil_skill": "labcairn.application.skill_library",
    "extract_claim": "labcairn.application.extraction",
    "grant_approval": "labcairn.application.approvals",
    "import_context": "labcairn.application.imports",
    "ingest_material": "labcairn.application.material_ingestion",
    "inspect_source": "labcairn.application.sources",
    "list_artifacts": "labcairn.application.artifacts",
    "list_edges": "labcairn.application.papers",
    "list_imports": "labcairn.application.imports",
    "list_rejections": "labcairn.application.papers",
    "list_skills": "labcairn.application.skill_library",
    "list_source_addresses": "labcairn.application.evidence",
    "list_sources": "labcairn.application.sources",
    "list_task_identifiers": "labcairn.application.identifiers",
    "list_task_records": "labcairn.application.evidence",
    "list_tasks": "labcairn.application.tasks",
    "list_versions": "labcairn.application.papers",
    "load_import_file": "labcairn.application.imports",
    "read_artifact": "labcairn.application.artifacts",
    "read_comments": "labcairn.application.chain",
    "read_edge": "labcairn.application.papers",
    "read_edits": "labcairn.application.chain",
    "read_events": "labcairn.application.events",
    "read_guidance_check": "labcairn.application.guidance",
    "read_guidance_check_rules": "labcairn.application.guidance",
    "read_guidance_checks": "labcairn.application.guidance",
    "read_guidance_rule": "labcairn.application.guidance",
    "read_guidance_rule_checks": "labcairn.application.guidance",
    "read_guidance_rule_project_ids": "labcairn.application.guidance",
    "read_guidance_rule_version": "labcairn.application.guidance",
    "read_guidance_rules": "labcairn.application.guidance",
    "read_import": "labcairn.application.imports",
    "read_issue_keys": "labcairn.application.chain",
    "read_material_paths": "labcairn.application.chain",
    "read_plan": "labcairn.application.stages",
    "read_project": "labcairn.application.papers",
    "read_project_graph": "labcairn.application.chain",
    "read_replies": "labcairn.application.chain",
    "read_response_states": "labcairn.application.chain",
    "read_role_spec": "labcairn.application.roles",
    "read_round_skill": "labcairn.application.skill_library",
    "read_skill": "labcairn.application.skill_library",
    "read_steps": "labcairn.application.stages",
    "read_task_state": "labcairn.application.tasks",
    "read_version": "labcairn.application.papers",
    "reconcile_abandoned": "labcairn.application.recovery",
    "record_assessment": "labcairn.application.chain",
    "record_claim": "labcairn.application.evidence",
    "record_confirmation": "labcairn.application.papers",
    "record_edge": "labcairn.application.papers",
    "record_edit": "labcairn.application.chain",
    "record_feedback": "labcairn.application.chain",
    "record_identifier": "labcairn.application.identifiers",
    "record_model_proposal": "labcairn.application.evidence",
    "record_project": "labcairn.application.papers",
    "record_response": "labcairn.application.chain",
    "record_revision_events": "labcairn.application.chain",
    "record_version": "labcairn.application.papers",
    "relocate_claim": "labcairn.application.evidence",
    "render_report": "labcairn.application.reports",
    "request_approval": "labcairn.application.approvals",
    "request_outbound_resolution": "labcairn.application.identifiers",
    "request_role_run": "labcairn.application.roles_run",
    "resolve_abandoned": "labcairn.application.recovery",
    "run_figure": "labcairn.application.analysis",
    "run_import": "labcairn.application.imports",
    "run_role_run": "labcairn.application.roles_run",
    "run_role_run_service": "labcairn.application.roles_run",
    "run_round_quality_checks": "labcairn.application.quality_checks",
    "run_stage": "labcairn.application.stages",
    "select_round_skill": "labcairn.application.skill_library",
    "settle_reply": "labcairn.application.chain",
    "the_role_run_question": "labcairn.application.roles_run",
    "verify_claim": "labcairn.application.evidence",
    "write_guidance_check": "labcairn.application.guidance",
    "write_guidance_check_confirmation": "labcairn.application.guidance",
    "write_guidance_check_withdrawal": "labcairn.application.guidance",
    "write_guidance_counterexample": "labcairn.application.guidance",
    "write_guidance_rule_check": "labcairn.application.guidance",
    "write_guidance_rule_confirmation": "labcairn.application.guidance",
    "write_guidance_rule_publication": "labcairn.application.guidance",
    "write_guidance_rule_resolution": "labcairn.application.guidance",
    "write_guidance_rule_retraction": "labcairn.application.guidance",
    "write_guidance_rule_version": "labcairn.application.guidance",
    "write_guidance_rule_withdrawal": "labcairn.application.guidance",
    "write_role_spec": "labcairn.application.roles",
}

__all__ = [
    "DEFAULT_TEMPLATE_ID",
    "REPORT_TEMPLATES",
    "ApplicationContext",
    "ApplicationRefusal",
    "ApplicationRefusedError",
    "ApprovalConsumed",
    "ApprovalGranted",
    "ApprovalRequest",
    "ApprovalRequested",
    "ApprovalUse",
    "ArtifactContent",
    "ArtifactView",
    "ChainComment",
    "ChainEdge",
    "ChainEdit",
    "ChainReply",
    "ChartRecipeCheck",
    "CheckDraft",
    "CheckOutcome",
    "ClaimExtractionBackend",
    "ClaimRecorded",
    "ClaimRelocated",
    "ClaimRequest",
    "ClaimVerified",
    "ConfirmationRecorded",
    "ConfirmationRequest",
    "CritiqueJudgement",
    "EdgeRequest",
    "EdgeStored",
    "EventPage",
    "ExtractClaimRequest",
    "ExtractedClaimModel",
    "FigureRequest",
    "FigureRun",
    "GuidanceJudgement",
    "IdentifierRecorded",
    "IdentifierRequest",
    "ImportContext",
    "ImportJob",
    "ImportList",
    "ImportStep",
    "IngestFailure",
    "IngestedFile",
    "MaterialAddress",
    "MaterialIngested",
    "ModelCallPlan",
    "PlanStage",
    "ProjectGraph",
    "ProjectRequest",
    "ProjectStored",
    "ProposalSettled",
    "QualityCheckFact",
    "ReportRendered",
    "ReportRequest",
    "Result",
    "RoleRunBackend",
    "RoleRunQuestion",
    "RoleRunRequest",
    "RoleRunResult",
    "RoleRunTicket",
    "RoleSpecDraft",
    "RoundQualityReport",
    "RoundSkillSelection",
    "RuleDraft",
    "SkillCount",
    "SkillDetail",
    "SkillProvenance",
    "SkillSummary",
    "SourceAddress",
    "SourceView",
    "StageOutcome",
    "StageRequest",
    "StageRun",
    "StageWork",
    "TaskCreated",
    "TaskPlan",
    "TaskState",
    "TaskStep",
    "TrajectoryJudgement",
    "VersionRequest",
    "VersionStored",
    "archive_skill",
    "attest_claim",
    "check_chart_recipe",
    "claim_extraction_use",
    "clear_round_skill",
    "confirm_identifier_resolution",
    "confirm_proposal",
    "consume_approval",
    "create_task",
    "describe_abandoned",
    "distil_skill",
    "extract_claim",
    "grant_approval",
    "import_context",
    "ingest_material",
    "inspect_source",
    "list_artifacts",
    "list_edges",
    "list_imports",
    "list_rejections",
    "list_skills",
    "list_source_addresses",
    "list_sources",
    "list_task_identifiers",
    "list_task_records",
    "list_tasks",
    "list_versions",
    "load_import_file",
    "read_artifact",
    "read_comments",
    "read_edge",
    "read_edits",
    "read_events",
    "read_guidance_check",
    "read_guidance_check_rules",
    "read_guidance_checks",
    "read_guidance_rule",
    "read_guidance_rule_checks",
    "read_guidance_rule_project_ids",
    "read_guidance_rule_version",
    "read_guidance_rules",
    "read_import",
    "read_issue_keys",
    "read_material_paths",
    "read_plan",
    "read_project",
    "read_project_graph",
    "read_replies",
    "read_response_states",
    "read_role_spec",
    "read_round_skill",
    "read_skill",
    "read_steps",
    "read_task_state",
    "read_version",
    "reconcile_abandoned",
    "record_assessment",
    "record_claim",
    "record_confirmation",
    "record_edge",
    "record_edit",
    "record_feedback",
    "record_identifier",
    "record_model_proposal",
    "record_project",
    "record_response",
    "record_revision_events",
    "record_version",
    "relocate_claim",
    "render_report",
    "request_approval",
    "request_outbound_resolution",
    "request_role_run",
    "resolve_abandoned",
    "run_figure",
    "run_import",
    "run_role_run",
    "run_role_run_service",
    "run_round_quality_checks",
    "run_stage",
    "select_round_skill",
    "settle_reply",
    "the_role_run_question",
    "verify_claim",
    "write_guidance_check",
    "write_guidance_check_confirmation",
    "write_guidance_check_withdrawal",
    "write_guidance_counterexample",
    "write_guidance_rule_check",
    "write_guidance_rule_confirmation",
    "write_guidance_rule_publication",
    "write_guidance_rule_resolution",
    "write_guidance_rule_retraction",
    "write_guidance_rule_version",
    "write_guidance_rule_withdrawal",
    "write_role_spec",
]


def __getattr__(name: str) -> Any:
    """Resolve one exported name from the module that owns it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(module_name)
    value = getattr(module, name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """The exported names and the loaded globals, so ``dir()`` is not a lie."""
    return sorted(set(globals()) | set(__all__))
