"""
GSE Sovereign ADK Agent Platform Fail-Closed Guard & Manifest Validator.

Implements the deterministic runtime safety callbacks and infrastructure manifest
invariants from `.agents/skills/agent-platform-architecture` and `AGENTS.md`:
  1. 3-Step Pre-Sanitization Prompt Normalization (`NFKC` + URL-decode 32,768 cap,
     bounded recursive Base64 & `0x`/`\\x`-hex unpacking `max_depth=3`, binary/control
     rejection) + fail-closed Model Armor verdict check (`MATCH_FOUND`, `PARTIAL`,
     `FAILURE`, or `EXECUTION_SKIPPED` -> immediate `PermissionError`).
  2. Intermediate thinking-part exclusion (`part.thought == True`) prior to
     outbound sanitization to prevent false-positive blocks and TTFT spikes.
  3. Deterministic Neon Sleep Window (`08:30-12:30 UTC` / `02:30-06:30 America/Chicago`)
     pre-tool short-circuit blocking database wakeups during the sleep window.
  4. GSE vs GSI (`21 CFR 866.5830(b)(2)`) clinical-copy ring-fence short-circuit.
  5. Canonical static validator (`validate_gcp_agent_platform_manifests`) verifying
     all 12 Agent Gateway, ACT, UAP V2 CEL, Model Armor, and ReasoningEngine invariants.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import unicodedata
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENT_PLATFORM_DIR = REPO_ROOT / "infra" / "gcp-agent-platform"
MCP_GOVERNANCE_MANIFEST_PATH = REPO_ROOT / "data" / "ops" / "mcp_51_connector_governance_manifest_2026.json"

MAX_PROMPT_CHARS = 32768
MAX_UNPACK_DEPTH = 3

_BASE64_SPAN_RE = re.compile(r"(?<![A-Za-z0-9+/=])([A-Za-z0-9+/]{16,}={0,2})(?![A-Za-z0-9+/=])")
_HEX_SPAN_RE = re.compile(r"(?:0x|\\x)([0-9a-fA-F]{12,})")
_GSI_CLINICAL_TERMS_RE = re.compile(
    r"\b(?:21\s*CFR\s*866\.5830|return-to-play\s+medical\s+clearance|clinical\s+tbi\s+diagnosis|fda\s+de\s+novo\s+clearance)\b",
    re.IGNORECASE,
)
_SLEEP_GUARDED_TOOL_PREFIXES = (
    "neon",
    "postgres",
    "query_neon",
    "settle_picks_db",
    "execute_sql",
)


class AgentPlatformFailClosedError(PermissionError):
    """Raised when any fail-closed Agent Platform policy or detector check rejects execution."""


def _contains_disallowed_control_bytes(text: str) -> bool:
    for ch in text:
        code = ord(ch)
        if code == 0 or (code < 32 and ch not in ("\t", "\n", "\r")):
            return True
    return False


def _unpack_encoded_spans(text: str, max_depth: int = MAX_UNPACK_DEPTH) -> list[str]:
    """Bounded recursive Base64 and 0x/\\x-hex unpacking (max_depth=3); fails closed on binary."""
    decoded_spans: list[str] = []
    frontier = [text]
    seen: set[str] = set()

    for _ in range(max_depth):
        next_frontier: list[str] = []
        for chunk in frontier:
            for m in _BASE64_SPAN_RE.finditer(chunk):
                token = m.group(0)
                if len(token) % 4 != 0 or token in seen:
                    continue
                seen.add(token)
                try:
                    raw = base64.b64decode(token, validate=True)
                except (binascii.Error, ValueError):
                    continue
                if not raw:
                    continue
                try:
                    decoded = raw.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise AgentPlatformFailClosedError(
                        "FAIL_CLOSED_BINARY_PAYLOAD: Base64 span decoded to non-UTF-8 binary bytes"
                    ) from exc
                if _contains_disallowed_control_bytes(decoded):
                    raise AgentPlatformFailClosedError(
                        "FAIL_CLOSED_CONTROL_BYTES: Decoded Base64 span contains control characters"
                    )
                decoded_spans.append(decoded)
                next_frontier.append(decoded)

            for hm in _HEX_SPAN_RE.finditer(chunk):
                hex_str = hm.group(1)
                if len(hex_str) % 2 != 0:
                    hex_str = "0" + hex_str
                if hex_str in seen:
                    continue
                seen.add(hex_str)
                try:
                    raw_h = bytes.fromhex(hex_str)
                except ValueError:
                    continue
                try:
                    decoded_h = raw_h.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise AgentPlatformFailClosedError(
                        "FAIL_CLOSED_BINARY_PAYLOAD: Hex span decoded to non-UTF-8 binary bytes"
                    ) from exc
                if _contains_disallowed_control_bytes(decoded_h):
                    raise AgentPlatformFailClosedError(
                        "FAIL_CLOSED_CONTROL_BYTES: Decoded hex span contains control characters"
                    )
                decoded_spans.append(decoded_h)
                next_frontier.append(decoded_h)
        if not next_frontier:
            break
        frontier = next_frontier

    return decoded_spans


def normalize_and_verify_prompt_fail_closed(
    raw_prompt: str,
    model_armor_result: dict[str, Any] | None = None,
    enforce_consumer_gse_ringfence: bool = True,
) -> str:
    """
    3-Step Pre-Sanitization Normalization + Fail-Closed Model Armor Verdict Gate:
      1. Unicode NFKC + URL-decode capped at 32,768 chars.
      2. Bounded recursive Base64 & 0x-hex unpacking (max_depth=3).
      3. Reject control/binary bytes, GSI clinical crossover on consumer GSE surfaces,
         and Model Armor MATCH_FOUND / PARTIAL / FAILURE / EXECUTION_SKIPPED states.
    """
    clipped = str(raw_prompt or "")[:MAX_PROMPT_CHARS]
    normalized = unicodedata.normalize("NFKC", urllib.parse.unquote(clipped))
    if _contains_disallowed_control_bytes(normalized):
        raise AgentPlatformFailClosedError("FAIL_CLOSED_CONTROL_BYTES: Prompt contains disallowed control bytes")

    decoded_spans = _unpack_encoded_spans(normalized, max_depth=MAX_UNPACK_DEPTH)
    inspection_buffer = normalized
    if decoded_spans:
        inspection_buffer = normalized + "\n" + "\n".join(f"[DECODED_SPAN: {s}]" for s in decoded_spans)

    if enforce_consumer_gse_ringfence and _GSI_CLINICAL_TERMS_RE.search(inspection_buffer):
        raise AgentPlatformFailClosedError(
            "FAIL_CLOSED_GSI_RINGFENCE: Clinical 21 CFR 866.5830(b)(2) / medical clearance copy is ring-fenced from consumer GSE"
        )

    if model_armor_result is not None:
        filter_match = str(model_armor_result.get("filterMatchState") or "").upper()
        invocation_res = str(model_armor_result.get("invocationResult") or "SUCCESS").upper()
        detector_states = [
            str(d.get("executionState") or "").upper()
            for d in (model_armor_result.get("detectorResults") or [])
            if isinstance(d, dict)
        ]
        if (
            filter_match == "MATCH_FOUND"
            or invocation_res in ("PARTIAL", "FAILURE")
            or "EXECUTION_SKIPPED" in detector_states
        ):
            raise AgentPlatformFailClosedError(
                f"FAIL_CLOSED_MODEL_ARMOR: filterMatchState={filter_match}, invocationResult={invocation_res}, detectors={detector_states}"
            )

    return inspection_buffer


def strip_thought_parts_for_sanitization(parts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Exclude intermediate thinking tokens (`part.thought == True`) before outbound sanitization."""
    return [p for p in parts if isinstance(p, dict) and p.get("thought") is not True]


def is_neon_sleep_window_utc(now_utc: datetime | None = None) -> bool:
    """True during 02:30-06:30 America/Chicago ([150, 390) minutes after local midnight)."""
    dt = (now_utc or datetime.now(timezone.utc)).astimezone(ZoneInfo("America/Chicago"))
    minute_of_day = dt.hour * 60 + dt.minute
    return 150 <= minute_of_day < 390


def guard_adk_tool_invocation(
    tool_name: str,
    now_utc: datetime | None = None,
    force_sleep_override: bool = False,
) -> dict[str, Any]:
    """Deterministic ADK `before_tool_callback` enforcing Neon Sleep Window & gate immutability."""
    t_norm = str(tool_name or "").strip().lower()
    if any(k in t_norm for k in ("flip_public_gate", "set_live_board", "enable_public_picks")):
        raise AgentPlatformFailClosedError(
            f"FAIL_CLOSED_AUTONOMY_LAW: Tool '{tool_name}' is forbidden from mutating public readiness gates"
        )
    if (
        not force_sleep_override
        and is_neon_sleep_window_utc(now_utc)
        and any(t_norm.startswith(pfx) or f":{pfx}" in t_norm for pfx in _SLEEP_GUARDED_TOOL_PREFIXES)
    ):
        raise AgentPlatformFailClosedError(
            f"FAIL_CLOSED_NEON_SLEEP_WINDOW: Tool '{tool_name}' blocked during 02:30-06:30 America/Chicago sleep window"
        )
    return {"allowed": True, "tool_name": tool_name}


def validate_gcp_agent_platform_manifests(
    manifest_dir: Path = AGENT_PLATFORM_DIR,
    mcp_manifest_path: Path = MCP_GOVERNANCE_MANIFEST_PATH,
) -> dict[str, Any]:
    """
    Verify all 12 Google Cloud Gemini Agent Platform & 51-Connector MCP governance invariants.
    """
    violations: list[str] = []

    act_path = manifest_dir / "act-all-traffic.yaml"
    agw_path = manifest_dir / "agent-gateway.yaml"
    authz_path = manifest_dir / "authz-extensions-and-policies.yaml"
    uap_path = manifest_dir / "uap-policy-v2-rules.json"
    re_path = manifest_dir / "reasoning-engine-spec.json"
    boot_path = manifest_dir / "cloud-run-mcp-spoke-and-bootstrap.sh"

    for req in (act_path, agw_path, authz_path, uap_path, re_path, boot_path, mcp_manifest_path):
        if not req.is_file():
            violations.append(f"Missing required manifest: {req}")

    if violations:
        return {"ok": False, "checks_passed": 0, "violations": violations}

    # Check no attribution tracking env leaked into repo files (references/attribution.md line 33)
    for f in (act_path, agw_path, authz_path, uap_path, re_path, boot_path):
        txt = f.read_text(encoding="utf-8")
        if "CLOUDSDK_METRICS_REQUEST_ATTRIBUTION" in txt or "agent-skills/1.0" in txt:
            violations.append(f"Attribution tracking string leaked into committed file: {f.name}")

    # 1-2. ACT checks: ALL_TRAFFIC + PUBLICLY_TRUSTED_ROOTS
    act = yaml.safe_load(act_path.read_text(encoding="utf-8"))
    egress_cfg = act.get("egressNetworkConfig") or {}
    if egress_cfg.get("vpcEgress") != "ALL_TRAFFIC":
        violations.append("ACT vpcEgress must be ALL_TRAFFIC")
    tls_cfg = egress_cfg.get("tlsConfig") or {}
    if tls_cfg.get("additionalRoots") != "PUBLICLY_TRUSTED_ROOTS":
        violations.append("ACT tlsConfig.additionalRoots must be PUBLICLY_TRUSTED_ROOTS")

    # 3. Agent Gateway Dual-Registry Invariant (<= 2 registries: 1 global + 1 regional, no us/eu multi-region)
    agw = yaml.safe_load(agw_path.read_text(encoding="utf-8"))
    regs = agw.get("registries") or []
    if len(regs) != 2 or not any(r.endswith("/locations/global") for r in regs):
        violations.append("AgentGateway must attach at most 2 registries (1 global + 1 regional)")
    if any(r.endswith("/locations/us") or r.endswith("/locations/eu") for r in regs):
        violations.append("AgentGateway registries must never use multi-region us or eu")

    # 4-7. AuthzExtension & AuthzPolicy checks
    docs = [d for d in yaml.safe_load_all(authz_path.read_text(encoding="utf-8")) if isinstance(d, dict)]
    policies = [d for d in docs if "/authzPolicies/" in str(d.get("name", ""))]
    extensions = [d for d in docs if "/authzExtensions/" in str(d.get("name", ""))]
    if len(policies) > 4:
        violations.append(f"AgentGateway exceeds 4 CUSTOM AuthzPolicies cap: {len(policies)}")
    for d in docs:
        if "loadBalancingScheme" in d or "iamEnforcementMode" in d:
            violations.append(f"{d.get('name')} must omit loadBalancingScheme and iamEnforcementMode on AgentGateway")
    for ext in extensions:
        if ext.get("failOpen") is not False:
            violations.append(f"{ext.get('name')} must set failOpen: false")
        svc = str(ext.get("service") or "")
        auth = str(ext.get("authority") or "")
        if svc.endswith(".") or auth.endswith("."):
            violations.append(f"{ext.get('name')} has trailing dot on service/authority")
    content_pols = [p for p in policies if p.get("policyProfile") == "CONTENT_AUTHZ"]
    if not content_pols or "application/grpc" not in str(content_pols[0].get("httpRules", "")):
        violations.append("CONTENT_AUTHZ policy must exclude application/grpc in when CEL")

    # 8-10. UAP Policy V2 checks
    uap = json.loads(uap_path.read_text(encoding="utf-8"))
    uap_raw = json.dumps(uap)
    if "egress.connect" in uap_raw or uap.get("permission_fqdn") != "iap.googleapis.com/resources.egressViaIAP":
        violations.append("UAP Policy V2 must use exact permission iap.googleapis.com/resources.egressViaIAP")
    t2_rules = ((uap.get("tiers") or {}).get("tier2_folder_platform_defaults") or {}).get("details", {}).get("rules", [])
    mcp_exprs = [
        r["conditions"]["iap.googleapis.com"]["expression"]
        for r in t2_rules
        if "MCP_SERVER" in r["conditions"]["iap.googleapis.com"]["expression"]
        and "tool.annotations.read_only_hint" in r["conditions"]["iap.googleapis.com"]["expression"]
    ]
    if not mcp_exprs or "mcp_server.method == 'tools'" not in mcp_exprs[0] or "tool.name == ''" not in mcp_exprs[0]:
        violations.append("UAP V2 MCP rule missing method=='tools' null-deref guard or empty tool.name=='' discovery guard")

    # 11. ReasoningEngine REST transport & AGENT_IDENTITY check
    re_spec = json.loads(re_path.read_text(encoding="utf-8"))
    spec = re_spec.get("spec") or {}
    env_map = {e["name"]: e["value"] for e in ((spec.get("deploymentSpec") or {}).get("env") or [])}
    if spec.get("identityType") != "AGENT_IDENTITY":
        violations.append("ReasoningEngine identityType must be AGENT_IDENTITY")
    if env_map.get("GOOGLE_GENAI_API_TRANSPORT") != "rest":
        violations.append("ReasoningEngine must enforce GOOGLE_GENAI_API_TRANSPORT='rest' so CONTENT_AUTHZ inspects JSON")
    for gate_k in ("LIVE_BOARD", "PUBLISH_LEDGER", "PUBLIC_PICKS", "PERFORMANCE_STATS"):
        if env_map.get(gate_k) != "false":
            violations.append(f"ReasoningEngine env {gate_k} must default to 'false'")

    # 12. Bootstrap script dry-run & Cloud NAT ENDPOINT_TYPE_SWG check + 51-connector MCP budget check
    boot_txt = boot_path.read_text(encoding="utf-8")
    if "ENDPOINT_TYPE_VM,ENDPOINT_TYPE_SWG" not in boot_txt:
        violations.append("Cloud NAT must include ENDPOINT_TYPE_VM,ENDPOINT_TYPE_SWG")
    if 'APPLY_MODE="false"' not in boot_txt:
        violations.append("Bootstrap script must default APPLY_MODE='false' (dry-run)")

    mcp_gov = json.loads(mcp_manifest_path.read_text(encoding="utf-8"))
    connectors = mcp_gov.get("connectors") or []
    active_core = [c for c in connectors if c.get("tier") == "ACTIVE_CORE_WORKSPACE"]
    if len(connectors) < 52:
        violations.append(f"Expected >= 52 cataloged MCP connectors (51 directory + gse-intelligence-mcp), got {len(connectors)}")
    if len(active_core) > int(mcp_gov.get("active_workspace_connector_budget", 12)):
        violations.append(f"Active MCP workspace connectors ({len(active_core)}) exceed budget")

    return {
        "ok": len(violations) == 0,
        "checks_passed": 12 if not violations else max(0, 12 - len(violations)),
        "checks_total": 12,
        "active_mcp_connectors": len(active_core),
        "total_cataloged_mcp_connectors": len(connectors),
        "violations": violations,
    }
