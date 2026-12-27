"""The refusal tables: each machinery's reasons, named in the layer's vocabulary.

**Why this is a module of its own.** The tables import the refusal vocabularies
of the chain, the guidance memory, the roles, the intake guards, the version
graph, the model path and the Skills library — and those modules import the
store and the material stack. The layer's own refusal type and its enum are
needed by every operation, including a read that never refuses; importing the
tables eagerly made every operation pay for the vocabularies it might never
name. :mod:`labcairn.application.refusal` resolves a table on first use and
caches it, and its helper functions import the one table they need.
"""

from __future__ import annotations

from collections.abc import Mapping

from labcairn.application.model_refusals import ModelRefusal
from labcairn.application.refusal import ApplicationRefusal
from labcairn.guidance.refusals import GuidanceRefusal
from labcairn.material.intake import IntakeRefusal
from labcairn.papers.chain import ChainRefusal
from labcairn.papers.versions import PaperRefusal
from labcairn.roles.refusals import RoleRefusal
from labcairn.security.permissions import ConsentRefusal
from labcairn.skill_library.refusals import SkillRefusal

CONSENT_REFUSALS: Mapping[ConsentRefusal, ApplicationRefusal] = {
    ConsentRefusal.NO_GRANT: ApplicationRefusal.CONSENT_NO_GRANT,
    ConsentRefusal.PURPOSE_NOT_GRANTED: ApplicationRefusal.CONSENT_PURPOSE_NOT_GRANTED,
    ConsentRefusal.DESTINATION_NOT_GRANTED: ApplicationRefusal.CONSENT_DESTINATION_NOT_GRANTED,
    ConsentRefusal.GRANT_WITHDRAWN: ApplicationRefusal.CONSENT_GRANT_WITHDRAWN,
    ConsentRefusal.GRANT_EXPIRED: ApplicationRefusal.CONSENT_GRANT_EXPIRED,
    ConsentRefusal.GRANT_NOT_YET_ACTIVE: ApplicationRefusal.CONSENT_GRANT_NOT_YET_ACTIVE,
    ConsentRefusal.SCOPE_NOT_COVERED: ApplicationRefusal.CONSENT_SCOPE_NOT_COVERED,
}

INTAKE_REFUSALS: Mapping[IntakeRefusal, ApplicationRefusal] = {
    IntakeRefusal.NO_GRANT: ApplicationRefusal.INTAKE_NO_GRANT,
    IntakeRefusal.ZIP_BOMB: ApplicationRefusal.INTAKE_ZIP_BOMB,
    IntakeRefusal.PATH_TRAVERSAL: ApplicationRefusal.INTAKE_PATH_TRAVERSAL,
    IntakeRefusal.MACRO_NOT_EXECUTED: ApplicationRefusal.INTAKE_MACRO_NOT_EXECUTED,
    IntakeRefusal.ARCHIVE_TOO_LARGE: ApplicationRefusal.INTAKE_ARCHIVE_TOO_LARGE,
    IntakeRefusal.NOT_AN_ARCHIVE: ApplicationRefusal.INTAKE_NOT_AN_ARCHIVE,
}

CHAIN_REFUSALS: Mapping[ChainRefusal, ApplicationRefusal] = {
    ChainRefusal.PROJECT_NOT_FOUND: ApplicationRefusal.CHAIN_PROJECT_NOT_FOUND,
    ChainRefusal.VERSION_NOT_FOUND: ApplicationRefusal.CHAIN_VERSION_NOT_FOUND,
    ChainRefusal.FEEDBACK_NOT_FOUND: ApplicationRefusal.CHAIN_FEEDBACK_NOT_FOUND,
    ChainRefusal.EDIT_NOT_FOUND: ApplicationRefusal.CHAIN_EDIT_NOT_FOUND,
    ChainRefusal.SOURCE_NOT_FOUND: ApplicationRefusal.CHAIN_SOURCE_NOT_FOUND,
    ChainRefusal.MATERIAL_UNREADABLE: ApplicationRefusal.CHAIN_MATERIAL_UNREADABLE,
    ChainRefusal.MATERIAL_DRIFTED: ApplicationRefusal.CHAIN_MATERIAL_DRIFTED,
    ChainRefusal.ANCHOR_STALE: ApplicationRefusal.CHAIN_ANCHOR_STALE,
    ChainRefusal.ANCHOR_RESOLVED_WITHOUT_TEXT: (
        ApplicationRefusal.CHAIN_ANCHOR_RESOLVED_WITHOUT_TEXT
    ),
    ChainRefusal.MODEL_MAY_NOT_WRITE_A_COMMENT: (
        ApplicationRefusal.CHAIN_MODEL_MAY_NOT_WRITE_A_COMMENT
    ),
    ChainRefusal.RESPONSE_NEEDS_EVIDENCE: ApplicationRefusal.CHAIN_RESPONSE_NEEDS_EVIDENCE,
    ChainRefusal.RESPONSE_MAY_NOT_BE_DECIDED_BY_A_MODEL: (
        ApplicationRefusal.CHAIN_RESPONSE_MAY_NOT_BE_DECIDED_BY_A_MODEL
    ),
    ChainRefusal.ASSESSMENT_NEEDS_EVIDENCE: ApplicationRefusal.CHAIN_ASSESSMENT_NEEDS_EVIDENCE,
    ChainRefusal.ASSESSMENT_BASIS_REFUSED: ApplicationRefusal.CHAIN_ASSESSMENT_BASIS_REFUSED,
    ChainRefusal.ASSESSMENT_ISSUE_NOT_FOUND: ApplicationRefusal.CHAIN_ASSESSMENT_ISSUE_NOT_FOUND,
    ChainRefusal.ISSUE_KEY_MAY_NOT_BE_INFERRED: (
        ApplicationRefusal.CHAIN_ISSUE_KEY_MAY_NOT_BE_INFERRED
    ),
    ChainRefusal.REPLY_NOT_FOUND: ApplicationRefusal.CHAIN_REPLY_NOT_FOUND,
    ChainRefusal.SETTLEMENT_NEEDS_EVIDENCE: (ApplicationRefusal.CHAIN_SETTLEMENT_NEEDS_EVIDENCE),
    ChainRefusal.SETTLEMENT_MAY_NOT_BE_DECIDED_BY_A_MODEL: (
        ApplicationRefusal.CHAIN_SETTLEMENT_MAY_NOT_BE_DECIDED_BY_A_MODEL
    ),
    ChainRefusal.SETTLEMENT_ALREADY_DECIDED: (ApplicationRefusal.CHAIN_SETTLEMENT_ALREADY_DECIDED),
    ChainRefusal.CLAIM_NOT_IN_MANUSCRIPT: (ApplicationRefusal.CHAIN_CLAIM_NOT_IN_MANUSCRIPT),
}

GUIDANCE_REFUSALS: Mapping[GuidanceRefusal, ApplicationRefusal] = {
    GuidanceRefusal.PROBLEM_OUTSIDE_VOCABULARY: (
        ApplicationRefusal.GUIDANCE_PROBLEM_OUTSIDE_VOCABULARY
    ),
    GuidanceRefusal.RULE_FIELD_EMPTY: ApplicationRefusal.GUIDANCE_RULE_FIELD_EMPTY,
    GuidanceRefusal.RULE_WITHOUT_SOURCE: ApplicationRefusal.GUIDANCE_RULE_WITHOUT_SOURCE,
    GuidanceRefusal.RULE_NOT_FOUND: ApplicationRefusal.GUIDANCE_RULE_NOT_FOUND,
    GuidanceRefusal.CONFIRMER_IS_PROPOSER: (ApplicationRefusal.GUIDANCE_CONFIRMER_IS_PROPOSER),
    GuidanceRefusal.TRANSITION_NOT_POSSIBLE: (ApplicationRefusal.GUIDANCE_TRANSITION_NOT_POSSIBLE),
    GuidanceRefusal.RESOLUTION_WITHOUT_REASON: (
        ApplicationRefusal.GUIDANCE_RESOLUTION_WITHOUT_REASON
    ),
    GuidanceRefusal.COUNTEREXAMPLE_EMPTY: (ApplicationRefusal.GUIDANCE_COUNTEREXAMPLE_EMPTY),
    GuidanceRefusal.CHECK_FIELD_EMPTY: (ApplicationRefusal.GUIDANCE_CHECK_FIELD_EMPTY),
    GuidanceRefusal.CHECK_NOT_FOUND: (ApplicationRefusal.GUIDANCE_CHECK_NOT_FOUND),
    GuidanceRefusal.CHECK_NOT_CONFIRMED: (ApplicationRefusal.GUIDANCE_CHECK_NOT_CONFIRMED),
    GuidanceRefusal.PUBLISH_NOT_CONFIRMED: (ApplicationRefusal.GUIDANCE_PUBLISH_NOT_CONFIRMED),
    GuidanceRefusal.PUBLISHER_IS_PROPOSER: (ApplicationRefusal.GUIDANCE_PUBLISHER_IS_PROPOSER),
}

ROLE_REFUSALS: Mapping[RoleRefusal, ApplicationRefusal] = {
    RoleRefusal.SPEC_FIELD_EMPTY: ApplicationRefusal.ROLE_SPEC_FIELD_EMPTY,
    RoleRefusal.SPEC_CAPABILITY_UNKNOWN: ApplicationRefusal.ROLE_SPEC_CAPABILITY_UNKNOWN,
    RoleRefusal.SPEC_FORBIDDEN_ACTION_UNKNOWN: (
        ApplicationRefusal.ROLE_SPEC_FORBIDDEN_ACTION_UNKNOWN
    ),
    RoleRefusal.SPEC_PURPOSE_EMPTY: ApplicationRefusal.ROLE_SPEC_PURPOSE_EMPTY,
    RoleRefusal.SPEC_CAPABILITY_NOT_LISTED: (ApplicationRefusal.ROLE_SPEC_CAPABILITY_NOT_LISTED),
    RoleRefusal.SPEC_FORBIDDEN_ACTION_REQUESTED: (
        ApplicationRefusal.ROLE_SPEC_FORBIDDEN_ACTION_REQUESTED
    ),
    RoleRefusal.SPEC_NOT_FOUND: ApplicationRefusal.ROLE_SPEC_NOT_FOUND,
    RoleRefusal.SPEC_ALREADY_DEFINED: ApplicationRefusal.ROLE_SPEC_ALREADY_DEFINED,
    RoleRefusal.COMMENT_NOT_IN_THE_CHAIN: (ApplicationRefusal.ROLE_COMMENT_NOT_IN_THE_CHAIN),
    RoleRefusal.QUOTE_NOT_IN_THE_CHAIN: ApplicationRefusal.ROLE_QUOTE_NOT_IN_THE_CHAIN,
    RoleRefusal.ALIGNMENT_STATE_UNKNOWN: (ApplicationRefusal.ROLE_ALIGNMENT_STATE_UNKNOWN),
    RoleRefusal.CANDIDATE_ISSUE_TYPE_UNKNOWN: (
        ApplicationRefusal.ROLE_CANDIDATE_ISSUE_TYPE_UNKNOWN
    ),
    RoleRefusal.EDIT_DOES_NOT_ANSWER_THE_COMMENT: (
        ApplicationRefusal.ROLE_EDIT_DOES_NOT_ANSWER_THE_COMMENT
    ),
    RoleRefusal.VERSION_OUTSIDE_THE_GRAPH: (ApplicationRefusal.ROLE_VERSION_OUTSIDE_THE_GRAPH),
    RoleRefusal.VERSION_ORDER_AMBIGUOUS: (ApplicationRefusal.ROLE_VERSION_ORDER_AMBIGUOUS),
    RoleRefusal.CARD_FIELD_EMPTY: ApplicationRefusal.ROLE_CARD_FIELD_EMPTY,
    RoleRefusal.CARD_WITHOUT_EVIDENCE: ApplicationRefusal.ROLE_CARD_WITHOUT_EVIDENCE,
    RoleRefusal.CARD_WITHOUT_AN_ADDRESS: (ApplicationRefusal.ROLE_CARD_WITHOUT_AN_ADDRESS),
    RoleRefusal.CARD_ADDRESS_AMBIGUOUS: (ApplicationRefusal.ROLE_CARD_ADDRESS_AMBIGUOUS),
    RoleRefusal.SEVERITY_UNKNOWN: ApplicationRefusal.ROLE_SEVERITY_UNKNOWN,
    RoleRefusal.CLAIM_KIND_UNKNOWN: ApplicationRefusal.ROLE_CLAIM_KIND_UNKNOWN,
    RoleRefusal.CLAIM_WITHOUT_EVIDENCE: (ApplicationRefusal.ROLE_CLAIM_WITHOUT_EVIDENCE),
    RoleRefusal.ADVICE_NOT_IN_THE_CHAIN: (ApplicationRefusal.ROLE_ADVICE_NOT_IN_THE_CHAIN),
    RoleRefusal.UNCERTAINTY_KIND_UNKNOWN: (ApplicationRefusal.ROLE_UNCERTAINTY_KIND_UNKNOWN),
    RoleRefusal.ABSTENTION_WITHOUT_A_MISSING: (
        ApplicationRefusal.ROLE_ABSTENTION_WITHOUT_A_MISSING
    ),
    RoleRefusal.RULE_NOT_IN_THE_MEMORY: (ApplicationRefusal.ROLE_RULE_NOT_IN_THE_MEMORY),
    RoleRefusal.RULE_NOT_SERVED_BY_THE_MEMORY: (
        ApplicationRefusal.ROLE_RULE_NOT_SERVED_BY_THE_MEMORY
    ),
    RoleRefusal.CITATION_NOT_MINTED_BY_THE_MEMORY: (
        ApplicationRefusal.ROLE_CITATION_NOT_MINTED_BY_THE_MEMORY
    ),
    RoleRefusal.VERDICT_UNKNOWN: ApplicationRefusal.ROLE_VERDICT_UNKNOWN,
    RoleRefusal.UNVERIFIABLE_EVIDENCE_ACCEPTED: (
        ApplicationRefusal.ROLE_UNVERIFIABLE_EVIDENCE_ACCEPTED
    ),
    RoleRefusal.EVIDENCE_NOT_IN_THE_CHAIN: (ApplicationRefusal.ROLE_EVIDENCE_NOT_IN_THE_CHAIN),
    RoleRefusal.HANDOVER_WITHOUT_A_REASON: (ApplicationRefusal.ROLE_HANDOVER_WITHOUT_A_REASON),
    RoleRefusal.SPEC_COST_UNMEASURED: (ApplicationRefusal.ROLE_SPEC_COST_UNMEASURED),
    RoleRefusal.REQUEST_KIND_UNKNOWN: ApplicationRefusal.ROLE_REQUEST_KIND_UNKNOWN,
    RoleRefusal.REQUEST_RISK_UNKNOWN: ApplicationRefusal.ROLE_REQUEST_RISK_UNKNOWN,
    RoleRefusal.DECISION_UNKNOWN: ApplicationRefusal.ROLE_DECISION_UNKNOWN,
    RoleRefusal.DECISION_WITHOUT_A_PERSON: (ApplicationRefusal.ROLE_DECISION_WITHOUT_A_PERSON),
    RoleRefusal.DECISION_WITHOUT_A_REASON: (ApplicationRefusal.ROLE_DECISION_WITHOUT_A_REASON),
}

PAPER_REFUSALS: Mapping[PaperRefusal, ApplicationRefusal] = {
    PaperRefusal.PROJECT_NOT_FOUND: ApplicationRefusal.PAPER_PROJECT_NOT_FOUND,
    PaperRefusal.VERSION_NOT_FOUND: ApplicationRefusal.PAPER_VERSION_NOT_FOUND,
    PaperRefusal.EDGE_NOT_FOUND: ApplicationRefusal.PAPER_EDGE_NOT_FOUND,
    PaperRefusal.CONTRACT_REFUSED: ApplicationRefusal.PAPER_CONTRACT_REFUSED,
    PaperRefusal.CROSS_PROJECT: ApplicationRefusal.PAPER_CROSS_PROJECT,
    PaperRefusal.ALREADY_RECORDED: ApplicationRefusal.PAPER_ALREADY_RECORDED,
}

MODEL_REFUSALS: Mapping[ModelRefusal, ApplicationRefusal] = {
    ModelRefusal.SCHEMA_UNPROBED: ApplicationRefusal.MODEL_SCHEMA_UNPROBED,
    ModelRefusal.SCHEMA_UNSUPPORTED: ApplicationRefusal.MODEL_SCHEMA_UNSUPPORTED,
    ModelRefusal.ANSWER_EMPTY: ApplicationRefusal.MODEL_ANSWER_EMPTY,
    ModelRefusal.ANSWER_UNDECODABLE: ApplicationRefusal.MODEL_ANSWER_UNDECODABLE,
    ModelRefusal.SUGGESTION_NO_PROVIDER: ApplicationRefusal.MODEL_SUGGESTION_NO_PROVIDER,
}

SKILL_REFUSALS: Mapping[SkillRefusal, ApplicationRefusal] = {
    SkillRefusal.SKILL_NOT_FOUND: ApplicationRefusal.SKILL_NOT_FOUND,
    SkillRefusal.ORGANIZATION_NOT_FOUND: ApplicationRefusal.ORGANIZATION_NOT_FOUND,
    SkillRefusal.SKILL_NAME_NOT_A_ROLE: ApplicationRefusal.SKILL_NAME_NOT_A_ROLE,
    SkillRefusal.SKILL_SUMMARY_INVALID: ApplicationRefusal.SKILL_SUMMARY_INVALID,
    SkillRefusal.SKILL_VERSION_NOT_IN_PROJECT: ApplicationRefusal.SKILL_VERSION_NOT_IN_PROJECT,
    SkillRefusal.SKILL_MATERIAL_NOT_FOUND: ApplicationRefusal.SKILL_MATERIAL_NOT_FOUND,
    SkillRefusal.SKILL_WITHOUT_SOURCE: ApplicationRefusal.SKILL_WITHOUT_SOURCE,
    SkillRefusal.SKILL_NOT_ACTIVE: ApplicationRefusal.SKILL_NOT_ACTIVE,
    SkillRefusal.SKILL_SELECTION_NOT_FOUND: ApplicationRefusal.SKILL_SELECTION_NOT_FOUND,
    SkillRefusal.SKILL_CONSENT_REQUIRED: ApplicationRefusal.SKILL_CONSENT_REQUIRED,
    SkillRefusal.SKILL_CONSENT_NOT_FOUND: ApplicationRefusal.SKILL_CONSENT_NOT_FOUND,
    SkillRefusal.SKILL_CONSENT_DUPLICATE: ApplicationRefusal.SKILL_CONSENT_DUPLICATE,
    SkillRefusal.SKILL_CONSENT_INVALID: ApplicationRefusal.SKILL_CONSENT_INVALID,
    SkillRefusal.SKILL_CONSENT_VERSION_NOT_IN_PROJECT: (
        ApplicationRefusal.SKILL_CONSENT_VERSION_NOT_IN_PROJECT
    ),
    SkillRefusal.SKILL_NOT_DRAFT: ApplicationRefusal.SKILL_NOT_DRAFT,
    SkillRefusal.SKILL_MANIFEST_INVALID: ApplicationRefusal.SKILL_MANIFEST_INVALID,
    SkillRefusal.SKILL_BATCH_RECORD_INVALID: ApplicationRefusal.SKILL_BATCH_RECORD_INVALID,
    SkillRefusal.SKILL_BATCH_RECORD_REFUSED: ApplicationRefusal.SKILL_BATCH_RECORD_REFUSED,
}
