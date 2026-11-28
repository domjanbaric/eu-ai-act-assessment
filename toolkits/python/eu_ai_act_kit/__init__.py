"""Zero-dependency EU AI Act (Regulation (EU) 2024/1689) engineering toolkit."""

from .logging import AuditLogger, AuditRecord, ChainVerificationResult, redact_pii, verify_chain
from .oversight import (
    DecisionStatus,
    HumanOversightGate,
    OversightDecision,
    OversightPolicy,
)
from .transparency import (
    ContentProvenance,
    build_disclosure_headers,
    build_interaction_disclosure,
    requires_public_interest_disclosure,
    tag_synthetic_content,
    verify_content_provenance,
)
from .versioning import (
    AISystemVersion,
    DatasetRef,
    VersionDiff,
    create_version_snapshot,
    diff_versions,
    hash_prompt,
    is_unpinned_model_id,
)

__all__ = [
    "AISystemVersion",
    "AuditLogger",
    "AuditRecord",
    "ChainVerificationResult",
    "ContentProvenance",
    "DatasetRef",
    "DecisionStatus",
    "HumanOversightGate",
    "OversightDecision",
    "OversightPolicy",
    "VersionDiff",
    "build_disclosure_headers",
    "build_interaction_disclosure",
    "create_version_snapshot",
    "diff_versions",
    "hash_prompt",
    "is_unpinned_model_id",
    "redact_pii",
    "requires_public_interest_disclosure",
    "tag_synthetic_content",
    "verify_chain",
    "verify_content_provenance",
]
