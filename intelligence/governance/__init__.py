"""GSE Research Governance package (quarantine, SSRF, injection, licensing, safe feed emission)."""
from __future__ import annotations

from intelligence.governance.research_governance import (
    ALLOWLIST_BENIGN_REPO_IDS,
    CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST,
    FORBIDDEN_OOB_SSRF_HOST_SUFFIXES,
    OFFENSIVE_OR_MALWARE_REGEX,
    OFFENSIVE_QUARANTINE_PATTERNS,
    PROMPT_INJECTION_REGEX,
    GovernanceDecision,
    classify_spdx_license,
    evaluate_research_source,
    evaluate_sportrxiv_data_caps_and_evidence_gate,
    is_blocked_outbound_url,
    redact_secrets_in_text,
    sanitize_untrusted_text,
    write_trainer_feed_jsonl,
)

__all__ = [
    "ALLOWLIST_BENIGN_REPO_IDS",
    "CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST",
    "FORBIDDEN_OOB_SSRF_HOST_SUFFIXES",
    "GovernanceDecision",
    "OFFENSIVE_OR_MALWARE_REGEX",
    "OFFENSIVE_QUARANTINE_PATTERNS",
    "PROMPT_INJECTION_REGEX",
    "classify_spdx_license",
    "evaluate_research_source",
    "evaluate_sportrxiv_data_caps_and_evidence_gate",
    "is_blocked_outbound_url",
    "redact_secrets_in_text",
    "sanitize_untrusted_text",
    "write_trainer_feed_jsonl",
]
