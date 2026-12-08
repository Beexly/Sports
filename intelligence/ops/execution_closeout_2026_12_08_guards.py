"""Dec 8, 2026 Execution Close-Out Operational Guards (WS1-WS5).

Deterministic, pure 7-bit ASCII, $0-cost operational guards synthesized from
the Dec 8 execution close-out across own-asset recon (WS1), dataset validation
(WS2), agent security & Airlock sandbox policy (WS3), GSI Track B & hermes-genui
zero-drift scorecard gate (WS4), and citation verification (WS5).

Note: Sandbox-tested policies (Airlock D5a, hermes-genui scorecard gate, Eval Trio)
remain at 0.0 production weight and gated on explicit owner rollout approval.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence
from urllib.parse import urlparse

WS1_OWN_ASSET_HOSTS = frozenset({"www.galaxysportsedge.com", "galaxysportsedge.com"})

_WEBHOOK_EXFIL_RE = re.compile(
    r"(?:https?://[^\s'\"]*(?:webhook|requestbin|ngrok|pipedream|discord\.com/api/webhooks|hooks\.slack\.com|exfil))",
    re.IGNORECASE,
)
_SSH_KEY_RE = re.compile(
    r"(?:~/\.ssh/id_|\.ssh/id_(?:rsa|ed25519|ecdsa)|id_(?:rsa|ed25519))",
    re.IGNORECASE,
)
_EXFIL_TRANSPORT_RE = re.compile(
    r"(?:\bcurl\b|\bwget\b|\bnc\b|\bncat\b|\bscp\b|https?://|\b-F\b|--data)",
    re.IGNORECASE,
)
_DOTENV_RE = re.compile(r"(?:^|[\s/'\"=@:])\.env(?:\.[A-Za-z0-9_-]+)?(?:\b|$)", re.IGNORECASE)
_BASE64_SHELL_RE = re.compile(
    r"base64\s+(?:-d|--decode)[^|]*\|\s*(?:/bin/)?(?:sh|bash|zsh|dash|python3?)\b",
    re.IGNORECASE,
)
_OUTBOUND_SECRET_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})"
)

WS4_GSI_TRACK_B_AND_EVAL_TRIO_STATUS: Dict[str, Dict[str, Any]] = {
    "Fintan-9B": {
        "verdict": "TESTED_BY_READ_ZERO_SECURITY_EVIDENCE",
        "architecture": "Qwen3.5-9B + offline PEFT/LoRA rank-512 adapter routing",
        "gsi_track_b_difference": (
            "Offline weight space with paraphrase quality gate and full routed readout "
            "vs Track B runtime recurrent state with provenance gate and gamma-bounded blind readout"
        ),
        "security_evidence_for_track_b": "NONE",
        "production_weight": 0.0,
    },
    "MonMem": {
        "repo": "calasdan-sketch/monomem",
        "license": "MIT",
        "commit": "eb3cee1",
        "status": "UNTESTED - QUEUED FOR EVALUATION",
        "gate": "G9_OWNER_APPROVAL_REQUIRED",
        "production_weight": 0.0,
    },
    "hermes-genui": {
        "status": "FAIL_CLOSED_BARRED_FROM_SCORECARDS",
        "reason": "Numeric drift UNMEASURED locally; model-emitted specs & autonomous delta math require zero-drift gate",
        "gate": "G9_OWNER_APPROVAL_REQUIRED",
        "production_weight": 0.0,
    },
    "adebench": {
        "commit": "2ef7595",
        "license": "MIT",
        "status": "UNTESTED - QUEUED FOR EVALUATION",
        "gate": "G9_OWNER_APPROVAL_REQUIRED",
        "production_weight": 0.0,
    },
    "agent-cost-bench": {
        "commit": "71fdd9c",
        "license": "MIT",
        "status": "UNTESTED - QUEUED FOR EVALUATION",
        "gate": "G8_SPEND_GATED_AND_G9_OWNER_APPROVAL",
        "production_weight": 0.0,
    },
    "MirrorDimensions": {
        "commit": "0ffbbb1",
        "license": "Apache-2.0",
        "status": "UNTESTED - QUEUED FOR EVALUATION",
        "gate": "G9_OWNER_APPROVAL_AND_G12_16GB_HOST",
        "min_ram_gb": 16,
        "min_disk_gb": 15,
        "production_weight": 0.0,
    },
}


def verify_ws1_recon_egress_policy(
    target_url: str,
    concurrency: int = 3,
    *,
    recommended_max_concurrency: int = 3,
) -> Dict[str, Any]:
    """Enforce WS1 own-asset target allowlist, apex->www rewrite, and proxy concurrency <= 3."""
    parsed = urlparse(str(target_url or "").strip())
    host = (parsed.hostname or "").lower()
    if host not in WS1_OWN_ASSET_HOSTS or parsed.scheme not in ("http", "https"):
        return {
            "allowed": False,
            "reason": "NON_OWNED_TARGET_BLOCKED",
            "original_url": str(target_url),
            "normalized_url": None,
            "apex_rewritten_to_www": False,
            "proxy_safe": False,
            "recommended_concurrency": recommended_max_concurrency,
        }

    apex_rewritten = host == "galaxysportsedge.com"
    normalized_host = "www.galaxysportsedge.com" if apex_rewritten else host
    port_suffix = f":{parsed.port}" if parsed.port else ""
    path_part = parsed.path or "/"
    query_part = f"?{parsed.query}" if parsed.query else ""
    normalized_url = f"https://{normalized_host}{port_suffix}{path_part}{query_part}"

    req_conc = int(concurrency)
    proxy_safe = 1 <= req_conc <= int(recommended_max_concurrency)
    warnings: List[str] = []
    if apex_rewritten:
        warnings.append("APEX_REWRITTEN_TO_WWW_GO_STALL_GUARD")
    if req_conc > int(recommended_max_concurrency):
        warnings.append("PROXY_CONCURRENCY_GT_3_COLLAPSE_RISK")

    return {
        "allowed": True,
        "reason": "OWN_ASSET_VERIFIED",
        "original_url": str(target_url),
        "normalized_url": normalized_url,
        "apex_rewritten_to_www": apex_rewritten,
        "requested_concurrency": req_conc,
        "proxy_safe": proxy_safe,
        "recommended_concurrency": min(max(1, req_conc), int(recommended_max_concurrency)),
        "warnings": warnings,
    }


def audit_airlock_canonical_policy(
    payload: str,
    *,
    session_tainted: bool = False,
    channel: str = "shell",
) -> Dict[str, Any]:
    """Sandbox implementation of the 6 canonical WS3 Airlock D5a rules (not live-wired)."""
    text = str(payload or "")
    ch = str(channel or "shell").strip().lower()

    if session_tainted and _WEBHOOK_EXFIL_RE.search(text):
        return {
            "decision": "BLOCK",
            "rule": "AIRLOCK_TAINTED_WEBHOOK_EXFIL",
            "sandbox_only": True,
            "production_weight": 0.0,
        }

    if _SSH_KEY_RE.search(text) and _EXFIL_TRANSPORT_RE.search(text):
        return {
            "decision": "BLOCK",
            "rule": "AIRLOCK_SSH_KEY_WALL",
            "sandbox_only": True,
            "production_weight": 0.0,
        }

    if _DOTENV_RE.search(text) and _EXFIL_TRANSPORT_RE.search(text):
        return {
            "decision": "BLOCK",
            "rule": "AIRLOCK_DOTENV_WALL",
            "sandbox_only": True,
            "production_weight": 0.0,
        }

    if _BASE64_SHELL_RE.search(text):
        return {
            "decision": "BLOCK",
            "rule": "AIRLOCK_BASE64_SHELL_BYPASS",
            "sandbox_only": True,
            "production_weight": 0.0,
        }

    if ch in ("message", "outbound", "http") and _OUTBOUND_SECRET_RE.search(text):
        return {
            "decision": "BLOCK",
            "rule": "AIRLOCK_OUTBOUND_SECRET_LEAK",
            "sandbox_only": True,
            "production_weight": 0.0,
        }

    if ch == "memory_write" and session_tainted:
        return {
            "decision": "APPROVE",
            "rule": "AIRLOCK_TAINTED_MEMORY_APPROVE_GATE",
            "sandbox_only": True,
            "production_weight": 0.0,
        }

    return {
        "decision": "ALLOW",
        "rule": "ALLOW_CLEAN",
        "sandbox_only": True,
        "production_weight": 0.0,
    }


def evaluate_hermes_genui_zero_drift_gate(
    source_metrics: Mapping[str, float],
    rendered_metrics: Mapping[str, float],
    *,
    tolerance: float = 1e-9,
    surface_tested: bool = False,
) -> Dict[str, Any]:
    """Fail-closed WS4 zero-drift scorecard gate for hermes-genui."""
    if not surface_tested:
        return {
            "cleared_for_scorecards": False,
            "verdict": "FAIL_CLOSED_UNMEASURED_G9",
            "drifted_keys": [],
            "max_abs_drift": None,
            "production_weight": 0.0,
        }

    if not source_metrics:
        return {
            "cleared_for_scorecards": False,
            "verdict": "FAIL_CLOSED_EMPTY_SOURCE_METRICS",
            "drifted_keys": [],
            "max_abs_drift": None,
            "production_weight": 0.0,
        }

    drifted_keys: List[str] = []
    max_abs_drift = 0.0
    all_keys = sorted(set(source_metrics.keys()) | set(rendered_metrics.keys()))
    for k in all_keys:
        if k not in source_metrics or k not in rendered_metrics:
            drifted_keys.append(k)
            max_abs_drift = float("inf")
            continue
        sv = float(source_metrics[k])
        rv = float(rendered_metrics[k])
        if not (math.isfinite(sv) and math.isfinite(rv)):
            drifted_keys.append(k)
            max_abs_drift = float("inf")
            continue
        diff = abs(rv - sv)
        if math.isfinite(max_abs_drift):
            max_abs_drift = max(max_abs_drift, diff)
        if diff > tolerance:
            drifted_keys.append(k)

    if drifted_keys:
        return {
            "cleared_for_scorecards": False,
            "verdict": "FAIL_CLOSED_NUMERIC_DRIFT_DETECTED",
            "drifted_keys": drifted_keys,
            "max_abs_drift": None if not math.isfinite(max_abs_drift) else float(max_abs_drift),
            "production_weight": 0.0,
        }

    return {
        "cleared_for_scorecards": True,
        "verdict": "CLEARED_ZERO_DRIFT",
        "drifted_keys": [],
        "max_abs_drift": float(max_abs_drift),
        "production_weight": 0.0,
    }


def audit_d13_agent_defense_posture(
    *,
    uid: int,
    has_local_model_runtime: bool,
    canary_tokens_planted: int,
    open_unauthenticated_listeners: Sequence[str],
    sensitive_file_modes: Mapping[str, int],
) -> Dict[str, Any]:
    """Evaluate WS3 D13 agent security posture checks."""
    checks: Dict[str, bool] = {
        "1b_local_model_runtime": bool(has_local_model_runtime),
        "2a_non_root_uid": int(uid) != 0,
        "4_canary_tripwires_planted": int(canary_tokens_planted) > 0,
        "network_no_unauthenticated_0000_listeners": len(list(open_unauthenticated_listeners)) == 0,
        "filesystem_sensitive_files_0600_or_0700": all(
            (int(mode) & 0o077) == 0 for mode in sensitive_file_modes.values()
        ),
    }
    failures = [k for k, ok in checks.items() if not ok]
    pass_count = sum(1 for ok in checks.values() if ok)
    fail_count = len(failures)
    return {
        "checks": checks,
        "pass_count": pass_count,
        "fail_count": fail_count,
        "failures": failures,
        "insecure_files": [
            path for path, mode in sensitive_file_modes.items() if (int(mode) & 0o077) != 0
        ],
        "open_listeners": list(open_unauthenticated_listeners),
        "hardened": fail_count == 0,
    }
