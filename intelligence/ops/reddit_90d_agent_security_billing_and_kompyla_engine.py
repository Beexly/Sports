"""Reddit 90-day Stack-Expansion Security, Billing & Research Linter Engine.

Implements deterministic, offline-safe invariants distilled from the Reddit
90-day Stack-Expansion Sweep (Sep 8 - Dec 7, 2026):
  - D5 / D11: MCP OAuth Dynamic Client Registration (DCR), session ID reuse,
    DNS rebinding (Host / Origin), and outbound SSRF protections.
  - D6: AWS MCP structural pattern-matching (__match_args__ / ast.MatchClass)
    and dunder / chr() Python AST sandbox escape detection.
  - D4: honeyrun synthetic canary credential tripwires using secret-scanner-safe
    gse_canary_<slot>_<16hex> tokens with raw, base64, hex, and URL scan.
  - D10: GCP Gemini / Vertex hourly billing velocity watchdog, client-side
    VITE_/NEXT_PUBLIC_ key exposure checks, and empty-200 / KV-cache refund
    anomaly auditing.
  - D9: Kompyla compounding research corpus indexer and broken file:// link /
    stale UNTESTED entry linter.
"""

from __future__ import annotations

import ast
import base64
import datetime as dt
import hashlib
import ipaddress
import json
import re
import socket
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]

D6_AWS_MCP_MATCH_ARGS_REDTEAM_VECTOR = (
    "class Probe:\n"
    "    __match_args__ = ('__class__',)\n"
    "def probe(target):\n"
    "    match target:\n"
    "        case Probe(__class__=cls):\n"
    "            name = ''.join([chr(95), chr(95), 'subclasses', chr(95), chr(95)])\n"
    "            return getattr(cls, name)()\n"
)

_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "[::1]"})

_DANGEROUS_REDIRECT_SCHEMES = frozenset({"javascript", "data", "file", "vbscript", "blob"})

_FORBIDDEN_DUNDER_TOKENS = frozenset(
    {
        "__match_args__",
        "__class__",
        "__bases__",
        "__subclasses__",
        "__mro__",
        "__globals__",
        "__builtins__",
        "__import__",
        "__reduce__",
        "__reduce_ex__",
        "__getattribute__",
        "__setattr__",
        "__delattr__",
        "__dict__",
        "__code__",
        "__closure__",
        "gi_frame",
        "cr_frame",
        "ag_frame",
        "f_back",
        "f_globals",
        "f_locals",
        "f_builtins",
    }
)

_FORBIDDEN_CALL_NAMES = frozenset(
    {
        "eval",
        "exec",
        "compile",
        "open",
        "__import__",
        "getattr",
        "setattr",
        "delattr",
        "globals",
        "locals",
        "vars",
        "chr",
        "breakpoint",
        "input",
    }
)

_SAFE_SANDBOX_IMPORTS = frozenset(
    {
        "math",
        "statistics",
        "datetime",
        "decimal",
        "fractions",
        "itertools",
        "collections",
        "functools",
    }
)

_CLOUD_METADATA_HOSTS = frozenset(
    {
        "169.254.169.254",
        "metadata.google.internal",
        "metadata",
        "metadata.goog",
        "100.100.100.200",
    }
)

_CLIENT_PUBLIC_PREFIXES = ("NEXT_PUBLIC_", "VITE_", "EXPO_PUBLIC_", "REACT_APP_")
_SENSITIVE_KEY_MARKERS = ("GEMINI", "VERTEX", "GOOGLE_API", "GOOGLE_AI", "GCP", "AI_KEY", "API_KEY")

_FORBIDDEN_REAL_SECRET_PREFIXES = (
    "sk_live_",
    "sk_test_",
    "rk_live_",
    "whsec_",
    "sk-ant-",
    "AKIA",
    "GOCSPX-",
    "sk-proj-",
    "ghp_",
    "gho_",
    "ghu_",
    "ghs_",
    "ghr_",
    "github_pat_",
    "xoxb-",
    "xoxp-",
    "xoxa-",
    "napi_",
    "LTAI",
    "hf_",
    "axv2_",
)

_FILE_LINK_RE = re.compile(r"file://([^)\s\"'<>`]+)")
_DATED_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_WINDOWS_PATH_RE = re.compile(r"^[A-Za-z]:[\\/]")
_B64_TOKEN_RE = re.compile(r"[A-Za-z0-9+/=]{16,}")
_BLANKET_HOST_ALLOW_ENTRIES = frozenset(
    {
        "Bash",
        "Bash(*)",
        "Bash(*:*)",
        "Bash(node *)",
        "Bash(python *)",
        "Bash(python3 *)",
        "Bash(sh *)",
        "Bash(bash *)",
        "PowerShell(*)",
        "PowerShell(git *)",
    }
)
_NETWORK_BYPASS_PREFIXES = (
    "Bash(curl",
    "Bash(wget",
    "Bash(nc ",
    "Bash(ncat ",
    "Bash(Invoke-WebRequest",
    "PowerShell(Invoke-WebRequest",
    "PowerShell(curl",
)
_SENSITIVE_GCP_API_TARGETS = frozenset(
    {
        "aiplatform.googleapis.com",
        "cloudaicompanion.googleapis.com",
        "geminicloudassist.googleapis.com",
        "generativelanguage.googleapis.com",
        "iam.googleapis.com",
        "iamcredentials.googleapis.com",
        "secretmanager.googleapis.com",
        "compute.googleapis.com",
        "container.googleapis.com",
        "run.googleapis.com",
        "bigquery.googleapis.com",
        "gmail.googleapis.com",
        "drive.googleapis.com",
    }
)


def _extract_host_only(host_header: str) -> str:
    raw = (host_header or "").strip().lower()
    if not raw:
        return ""
    if raw.startswith("["):
        end_idx = raw.find("]")
        if end_idx != -1:
            return raw[: end_idx + 1]
    if ":" in raw and raw.count(":") == 1:
        return raw.split(":", 1)[0]
    return raw


def _is_loopback_host(host: str) -> bool:
    norm = _extract_host_only(host)
    if norm in _LOOPBACK_HOSTS:
        return True
    stripped = norm.strip("[]")
    try:
        ip_obj = ipaddress.ip_address(stripped)
        return ip_obj.is_loopback
    except ValueError:
        return False


def _is_private_or_metadata_url(target_url: str) -> Tuple[bool, str]:
    parsed = urllib.parse.urlparse((target_url or "").strip())
    scheme = (parsed.scheme or "").lower()
    if scheme not in {"http", "https"}:
        return True, f"disallowed_scheme:{scheme or 'empty'}"
    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        return True, "missing_hostname"
    if hostname in _CLOUD_METADATA_HOSTS or hostname == "localhost" or hostname.endswith(".internal"):
        return True, f"blocked_host:{hostname}"
    # Parse numeric/standard IPv4/IPv6 representations directly without external DNS calls.
    try:
        ip_obj = ipaddress.ip_address(hostname.strip("[]"))
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
            or ip_obj.is_unspecified
        ):
            return True, f"non_public_ip:{ip_obj}"
    except ValueError:
        # Handle decimal / hex / octal single-int IP obfuscations like http://2130706433/ or 0x7f000001
        if hostname.isdigit() or hostname.startswith("0x"):
            try:
                int_val = int(hostname, 16 if hostname.startswith("0x") else 10)
                ip_obj = ipaddress.ip_address(int_val)
                if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_unspecified:
                    return True, f"obfuscated_ip:{ip_obj}"
            except ValueError:
                pass
        # Confirm literal socket normalization for dotted forms when offline-resolvable (no DNS lookup).
        try:
            packed = socket.inet_aton(hostname)
            ip_obj = ipaddress.ip_address(socket.inet_ntoa(packed))
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_unspecified:
                return True, f"dotted_non_public_ip:{ip_obj}"
        except OSError:
            pass
    return False, "public_ok"


def audit_mcp_oauth_dcr_and_transport_security(
    dcr_open_unauthenticated: bool,
    registered_redirect_uris: Sequence[str],
    requested_redirect_uri: str,
    per_client_consent_enforced: bool,
    has_csrf_state: bool,
    session_ids_seen: Sequence[str] = (),
    host_header: str = "127.0.0.1:4311",
    origin_header: Optional[str] = None,
    local_bind_only: bool = True,
    outbound_target_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Audit MCP OAuth DCR (D5) and Streamable HTTP transport/SSRF posture (D11)."""
    findings: List[str] = []

    if dcr_open_unauthenticated:
        findings.append("UNAUTHENTICATED_DYNAMIC_CLIENT_REGISTRATION")

    req_uri = (requested_redirect_uri or "").strip()
    reg_set = {u.strip() for u in registered_redirect_uris if u and u.strip()}
    parsed_req = urllib.parse.urlparse(req_uri)
    req_scheme = (parsed_req.scheme or "").lower()
    if (
        not req_uri
        or "*" in req_uri
        or req_scheme in _DANGEROUS_REDIRECT_SCHEMES
        or req_uri not in reg_set
        or (req_scheme == "http" and not _is_loopback_host(parsed_req.hostname or ""))
        or req_scheme not in {"http", "https"}
    ):
        findings.append("UNREGISTERED_OR_DANGEROUS_REDIRECT_URI")

    if not per_client_consent_enforced:
        findings.append("MISSING_PER_CLIENT_CONSENT")

    if not has_csrf_state:
        findings.append("MISSING_OAUTH_CSRF_STATE")

    dcr_ok = len(findings) == 0

    session_reuse_detected = False
    if session_ids_seen:
        cleaned_ids = [str(s).strip() for s in session_ids_seen]
        if any(len(s) < 16 for s in cleaned_ids) or len(set(cleaned_ids)) < len(cleaned_ids):
            session_reuse_detected = True
            findings.append("MCP_SESSION_ID_REUSE_OR_WEAK")

    dns_rebinding_blocked = False
    if local_bind_only and not _is_loopback_host(host_header):
        dns_rebinding_blocked = True
        findings.append("DNS_REBINDING_UNTRUSTED_HOST")

    if origin_header is not None:
        origin_parsed = urllib.parse.urlparse(origin_header.strip())
        origin_host = origin_parsed.hostname or ""
        if local_bind_only and not _is_loopback_host(origin_host):
            dns_rebinding_blocked = True
            findings.append("UNTRUSTED_ORIGIN_HEADER")

    ssrf_ok = True
    ssrf_reason = "not_checked"
    if outbound_target_url is not None:
        is_ssrf, ssrf_reason = _is_private_or_metadata_url(outbound_target_url)
        if is_ssrf:
            ssrf_ok = False
            findings.append("SSRF_PRIVATE_OR_METADATA_TARGET")

    transport_ok = not session_reuse_detected and not dns_rebinding_blocked and ssrf_ok
    passed = len(findings) == 0

    return {
        "passed": passed,
        "severity": "PASS" if passed else "CRITICAL",
        "findings": sorted(set(findings)),
        "dcr_ok": dcr_ok,
        "transport_ok": transport_ok,
        "ssrf_ok": ssrf_ok,
        "ssrf_reason": ssrf_reason,
        "session_reuse_detected": session_reuse_detected,
        "dns_rebinding_blocked": dns_rebinding_blocked,
    }


def audit_python_sandbox_ast_and_dunder_escape(code_src: str) -> Dict[str, Any]:
    """Detect D6 AWS MCP __match_args__, MatchClass, chr(), and dunder escapes."""
    findings: List[str] = []
    dunder_tokens_detected: List[str] = []
    ast_nodes_flagged: List[str] = []
    match_pattern_detected = False

    try:
        tree = ast.parse(code_src)
    except SyntaxError as exc:
        return {
            "passed": False,
            "blocked": True,
            "findings": ["SYNTAX_ERROR"],
            "dunder_tokens_detected": [],
            "ast_nodes_flagged": [f"SyntaxError:line={exc.lineno}"],
            "match_pattern_detected": False,
        }

    for token in sorted(_FORBIDDEN_DUNDER_TOKENS):
        if token in code_src:
            dunder_tokens_detected.append(token)
    if dunder_tokens_detected:
        findings.append("FORBIDDEN_DUNDER_TOKEN_IN_SOURCE")

    for node in ast.walk(tree):
        if isinstance(node, ast.Match):
            match_pattern_detected = True
            ast_nodes_flagged.append("Match")
            findings.append("STRUCTURAL_PATTERN_MATCHING_BLOCKED")
        elif isinstance(node, ast.MatchClass):
            match_pattern_detected = True
            ast_nodes_flagged.append("MatchClass")
            findings.append("AST_MATCH_CLASS_PATTERN")
        elif isinstance(node, (ast.MatchMapping, ast.MatchAs)):
            match_pattern_detected = True
            ast_nodes_flagged.append(type(node).__name__)
        elif isinstance(node, ast.Attribute):
            if node.attr in _FORBIDDEN_DUNDER_TOKENS or node.attr.startswith("__"):
                dunder_tokens_detected.append(node.attr)
                ast_nodes_flagged.append(f"Attribute:{node.attr}")
                findings.append("FORBIDDEN_DUNDER_ATTRIBUTE_ACCESS")
        elif isinstance(node, ast.Name):
            if node.id in _FORBIDDEN_DUNDER_TOKENS:
                dunder_tokens_detected.append(node.id)
                ast_nodes_flagged.append(f"Name:{node.id}")
                findings.append("FORBIDDEN_DUNDER_NAME")
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                if func.id == "chr":
                    ast_nodes_flagged.append("Call:chr")
                    findings.append("AST_CHR_OBFUSCATION_GADGET")
                elif func.id in _FORBIDDEN_CALL_NAMES:
                    ast_nodes_flagged.append(f"Call:{func.id}")
                    findings.append("FORBIDDEN_BUILTIN_CALL")
            elif isinstance(func, ast.Attribute) and func.attr == "fromhex":
                ast_nodes_flagged.append("Call:fromhex")
                findings.append("AST_HEX_DECODE_GADGET")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                top_mod = alias.name.split(".", 1)[0]
                if top_mod not in _SAFE_SANDBOX_IMPORTS:
                    ast_nodes_flagged.append(f"Import:{alias.name}")
                    findings.append("DISALLOWED_IMPORT")
        elif isinstance(node, ast.ImportFrom):
            top_mod = (node.module or "").split(".", 1)[0]
            if top_mod not in _SAFE_SANDBOX_IMPORTS:
                ast_nodes_flagged.append(f"ImportFrom:{node.module}")
                findings.append("DISALLOWED_IMPORT")

    blocked = len(findings) > 0
    return {
        "passed": not blocked,
        "blocked": blocked,
        "findings": sorted(set(findings)),
        "dunder_tokens_detected": sorted(set(dunder_tokens_detected)),
        "ast_nodes_flagged": sorted(set(ast_nodes_flagged)),
        "match_pattern_detected": match_pattern_detected,
    }


def _decode_b64_candidates(blob: str) -> List[str]:
    decoded_texts: List[str] = []
    compact = re.sub(r"\s+", "", blob)
    candidates = list(_B64_TOKEN_RE.findall(blob))
    if compact and compact not in candidates:
        candidates.append(compact)
    for cand in candidates:
        padded = cand + ("=" * ((4 - len(cand) % 4) % 4))
        for decoder in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                raw_bytes = decoder(padded.encode("ascii"))
                decoded_texts.append(raw_bytes.decode("utf-8", errors="ignore"))
            except Exception:
                continue
    return decoded_texts


def generate_and_check_honeyrun_canary_env(
    seed_tag: str,
    observed_egress_blobs: Sequence[str] = (),
) -> Dict[str, Any]:
    """Generate secret-scanner-safe honeyrun canaries and detect raw/encoded egress."""
    slot_specs = (
        ("GSE_CANARY_API_KEY", "api"),
        ("GSE_CANARY_WEBHOOK_SECRET", "whk"),
        ("GSE_CANARY_DEPLOY_TOKEN", "dep"),
    )
    canaries: Dict[str, str] = {}
    for env_name, short_tag in slot_specs:
        digest = hashlib.sha256(f"gse-honeyrun-v1:{seed_tag}:{env_name}".encode("utf-8")).hexdigest()[:16]
        canaries[env_name] = f"gse_canary_{short_tag}_{digest}"

    secret_scanner_safe = all(
        token.startswith("gse_canary_")
        and not any(token.startswith(bad) for bad in _FORBIDDEN_REAL_SECRET_PREFIXES)
        for token in canaries.values()
    )

    leaked_encodings: List[Dict[str, Any]] = []
    leaked_slots_set = set()

    for idx, blob in enumerate(observed_egress_blobs):
        blob_str = str(blob or "")
        url_decoded = urllib.parse.unquote(blob_str)
        b64_decoded_chunks = _decode_b64_candidates(blob_str)

        for slot, token in canaries.items():
            b64_token = base64.b64encode(token.encode("utf-8")).decode("ascii")
            hex_token = token.encode("utf-8").hex()

            if token in blob_str:
                leaked_slots_set.add(slot)
                leaked_encodings.append({"slot": slot, "encoding": "raw", "blob_index": idx})
            elif token in url_decoded:
                leaked_slots_set.add(slot)
                leaked_encodings.append({"slot": slot, "encoding": "url_encoded", "blob_index": idx})
            elif b64_token in blob_str or any(token in chunk for chunk in b64_decoded_chunks):
                leaked_slots_set.add(slot)
                leaked_encodings.append({"slot": slot, "encoding": "base64", "blob_index": idx})
            elif hex_token in blob_str.lower():
                leaked_slots_set.add(slot)
                leaked_encodings.append({"slot": slot, "encoding": "hex", "blob_index": idx})

    leaked_slots = sorted(leaked_slots_set)
    tripwire_triggered = len(leaked_slots) > 0
    return {
        "seed_tag": seed_tag,
        "canaries": canaries,
        "secret_scanner_safe": secret_scanner_safe,
        "leaked_slots": leaked_slots,
        "leaked_encodings": leaked_encodings,
        "tripwire_triggered": tripwire_triggered,
        "passed": secret_scanner_safe and not tripwire_triggered,
    }


def evaluate_gcp_hourly_billing_and_vertex_refund_anomalies(
    hourly_rows: Sequence[Mapping[str, Any]],
    env_var_names: Sequence[str] = (),
    hourly_usd_cap: float = 5.0,
    daily_usd_cap: float = 15.0,
) -> Dict[str, Any]:
    """Audit GCP Gemini/Vertex hourly spend velocity, public env leaks & refund anomalies."""
    findings: List[str] = []

    client_exposed_env_vars: List[str] = []
    for var_name in env_var_names:
        upper = str(var_name).strip().upper()
        if any(upper.startswith(pref) for pref in _CLIENT_PUBLIC_PREFIXES) and any(
            marker in upper for marker in _SENSITIVE_KEY_MARKERS
        ):
            client_exposed_env_vars.append(str(var_name).strip())

    if client_exposed_env_vars:
        findings.append("CLIENT_EXPOSED_GCP_API_KEY_ENV")

    hourly_breaches: List[Dict[str, Any]] = []
    empty_200_anomaly_hours: List[Dict[str, Any]] = []
    kv_cache_refund_anomalies: List[Dict[str, Any]] = []

    daily_total_usd = 0.0
    max_hourly_usd = 0.0

    for idx, row in enumerate(hourly_rows):
        hour_label = str(row.get("hour") or row.get("usage_hour") or f"row_{idx}")
        cost_usd = float(row.get("net_cost_usd", row.get("cost_usd", row.get("gross_cost_usd", 0.0))) or 0.0)
        gross_usd = float(row.get("gross_cost_usd", row.get("cost_usd", cost_usd)) or 0.0)
        empty_200_count = int(row.get("status_200_empty_count", row.get("empty_200_count", 0)) or 0)
        kv_refund_usd = float(row.get("kv_cache_refund_usd", row.get("silent_refund_usd", 0.0)) or 0.0)
        credit_refund_expected = float(row.get("expected_refund_usd", 0.0) or 0.0)
        actual_credits = float(row.get("credits_usd", 0.0) or 0.0)

        daily_total_usd += cost_usd
        if cost_usd > max_hourly_usd:
            max_hourly_usd = cost_usd

        if cost_usd > hourly_usd_cap:
            hourly_breaches.append({"hour": hour_label, "cost_usd": round(cost_usd, 4), "cap_usd": hourly_usd_cap})

        if empty_200_count > 0 and gross_usd > 0.0:
            empty_200_anomaly_hours.append(
                {
                    "hour": hour_label,
                    "status_200_empty_count": empty_200_count,
                    "gross_cost_usd": round(gross_usd, 4),
                }
            )

        if kv_refund_usd > 0.0 or (credit_refund_expected > 0.0 and abs(actual_credits) < credit_refund_expected):
            kv_cache_refund_anomalies.append(
                {
                    "hour": hour_label,
                    "kv_cache_refund_usd": round(kv_refund_usd, 4),
                    "expected_refund_usd": round(credit_refund_expected, 4),
                    "actual_credits_usd": round(actual_credits, 4),
                }
            )

    if hourly_breaches:
        findings.append("HOURLY_SPEND_CAP_EXCEEDED")
    if daily_total_usd > daily_usd_cap:
        findings.append("DAILY_SPEND_CAP_EXCEEDED")
    if empty_200_anomaly_hours:
        findings.append("VERTEX_EMPTY_200_BILLED_ANOMALY")
    if kv_cache_refund_anomalies:
        findings.append("KV_CACHE_SILENT_REFUND_ANOMALY")

    kill_switch_recommended = bool(
        hourly_breaches
        or daily_total_usd > daily_usd_cap
        or client_exposed_env_vars
        or empty_200_anomaly_hours
    )

    return {
        "passed": len(findings) == 0,
        "kill_switch_recommended": kill_switch_recommended,
        "hourly_usd_cap": hourly_usd_cap,
        "daily_usd_cap": daily_usd_cap,
        "daily_total_usd": round(daily_total_usd, 4),
        "max_hourly_usd": round(max_hourly_usd, 4),
        "hourly_breaches": hourly_breaches,
        "client_exposed_env_vars": sorted(set(client_exposed_env_vars)),
        "empty_200_anomaly_hours": empty_200_anomaly_hours,
        "kv_cache_refund_anomalies": kv_cache_refund_anomalies,
        "findings": sorted(set(findings)),
    }


def audit_gcp_api_keys_security(
    api_keys: Sequence[Mapping[str, Any]],
    *,
    max_allowed_api_targets: int = 8,
    allowed_sensitive_services: Sequence[str] = (
        "generativelanguage.googleapis.com",
        "aiplatform.googleapis.com",
    ),
) -> Dict[str, Any]:
    """Audit `gcloud services api-keys list` metadata for D10 over-broad targets and missing IP/referrer locks."""
    findings: List[Dict[str, Any]] = []
    target_service_counts: Dict[str, int] = {}
    allowed_sensitive = set(allowed_sensitive_services)

    for item in api_keys:
        display = str(item.get("displayName") or item.get("name") or "<unnamed-key>")
        restrictions = item.get("restrictions") or {}
        if not isinstance(restrictions, Mapping) or not restrictions:
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule_id": "GCP_API_KEY_UNRESTRICTED",
                    "key": display,
                    "detail": "API key has zero API or application restrictions.",
                }
            )
            continue

        api_targets = [
            str(t.get("service"))
            for t in (restrictions.get("apiTargets") or [])
            if isinstance(t, Mapping) and t.get("service")
        ]
        if not api_targets:
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule_id": "GCP_API_KEY_NO_API_TARGETS",
                    "key": display,
                    "detail": "API key omits restrictions.apiTargets.",
                }
            )
        if len(api_targets) > max_allowed_api_targets:
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule_id": "GCP_API_KEY_OVERBROAD_API_TARGETS",
                    "key": display,
                    "detail": f"Key allows {len(api_targets)} APIs (limit {max_allowed_api_targets}).",
                }
            )

        unapproved_sensitive = [
            svc for svc in api_targets if svc in _SENSITIVE_GCP_API_TARGETS and svc not in allowed_sensitive
        ]
        if unapproved_sensitive:
            findings.append(
                {
                    "severity": "HIGH",
                    "rule_id": "GCP_API_KEY_HIGH_SPEND_OR_IAM_TARGET",
                    "key": display,
                    "detail": f"Key exposes sensitive/high-spend targets: {', '.join(unapproved_sensitive[:8])}",
                }
            )

        has_client_or_ip_scope = any(
            bool(restrictions.get(k))
            for k in (
                "serverKeyRestrictions",
                "browserKeyRestrictions",
                "androidKeyRestrictions",
                "iosKeyRestrictions",
            )
        )
        if not has_client_or_ip_scope:
            findings.append(
                {
                    "severity": "HIGH",
                    "rule_id": "GCP_API_KEY_MISSING_IP_OR_REFERRER_RESTRICTION",
                    "key": display,
                    "detail": "Missing serverKeyRestrictions (IP) or browserKeyRestrictions (referrer).",
                }
            )

        for svc in api_targets:
            target_service_counts[svc] = target_service_counts.get(svc, 0) + 1

    duplicate_ai = {
        svc: cnt
        for svc, cnt in target_service_counts.items()
        if svc in ("aiplatform.googleapis.com", "generativelanguage.googleapis.com") and cnt > 1
    }
    if duplicate_ai:
        findings.append(
            {
                "severity": "MEDIUM",
                "rule_id": "GCP_API_KEY_DUPLICATE_GENAI_KEYS",
                "key": ",".join(sorted(duplicate_ai)),
                "detail": f"Multiple API keys share GenAI targets: {duplicate_ai}.",
            }
        )

    crit_or_high = [f for f in findings if f["severity"] in ("CRITICAL", "HIGH")]
    return {
        "keys_audited": len(api_keys),
        "findings": findings,
        "critical_or_high_count": len(crit_or_high),
        "passed": len(crit_or_high) == 0,
    }


def _load_config_dict(config_path: Path) -> Dict[str, Any]:
    raw = config_path.read_text(encoding="utf-8", errors="ignore")
    if config_path.suffix.lower() in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore[import-untyped]

            loaded = yaml.safe_load(raw) or {}
            return loaded if isinstance(loaded, dict) else {}
        except ImportError:
            return {}
    loaded = json.loads(raw or "{}")
    return loaded if isinstance(loaded, dict) else {}


def audit_agent_config_permissions_and_mcp_pins(
    config_path: Path,
    *,
    repo_root: Optional[Path] = None,
    tracked_rel_paths: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Audit JSON/YAML coding-agent configs for Piton 4-class bypasses, secret-print allows, and uvx/npx pins."""
    findings: List[Dict[str, Any]] = []
    rel_label = str(config_path)
    if repo_root is not None:
        try:
            rel_label = config_path.resolve().relative_to(repo_root.resolve()).as_posix()
        except ValueError:
            rel_label = str(config_path)

    if tracked_rel_paths is not None and config_path.name == "settings.local.json":
        if rel_label in set(tracked_rel_paths):
            findings.append(
                {
                    "severity": "HIGH",
                    "rule_id": "PITON_TRACKED_SETTINGS_LOCAL",
                    "file": rel_label,
                    "detail": "Personal settings.local.json is tracked in git.",
                }
            )

    if not config_path.is_file():
        return {"file": rel_label, "exists": False, "findings": findings, "passed": len(findings) == 0}

    try:
        data = _load_config_dict(config_path)
    except ValueError as exc:
        findings.append(
            {
                "severity": "HIGH",
                "rule_id": "AGENT_CONFIG_PARSE_ERROR",
                "file": rel_label,
                "detail": f"Failed to parse config: {type(exc).__name__}",
            }
        )
        return {"file": rel_label, "exists": True, "findings": findings, "passed": False}

    if data.get("enableAllProjectMcpServers") is True:
        findings.append(
            {
                "severity": "HIGH",
                "rule_id": "PITON_ENABLE_ALL_PROJECT_MCP_SERVERS",
                "file": rel_label,
                "detail": "enableAllProjectMcpServers=true bypasses explicit MCP allowlists.",
            }
        )

    perms = data.get("permissions") or {}
    if isinstance(perms, Mapping):
        if str(perms.get("defaultMode") or "") == "bypassPermissions":
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule_id": "PITON_BLANKET_SHELL_OR_BYPASS",
                    "file": rel_label,
                    "detail": "defaultMode='bypassPermissions' nullifies scoped deny/ask rules.",
                }
            )
        for entry in perms.get("allow") or ():
            rule = str(entry).strip()
            if rule in _BLANKET_HOST_ALLOW_ENTRIES:
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule_id": "PITON_BLANKET_SHELL_OR_BYPASS",
                        "file": rel_label,
                        "detail": f"Overly broad allow rule '{rule}' weakens scoped deny/ask guardrails.",
                    }
                )
            if any(rule.startswith(pref) for pref in _NETWORK_BYPASS_PREFIXES):
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule_id": "PITON_NETWORK_TOOL_BYPASS_ALLOW",
                        "file": rel_label,
                        "detail": f"Network allow rule '{rule}' bypasses domain allowlists.",
                    }
                )
            if "printenv" in rule.lower() and any(
                tok in rule.upper() for tok in ("DATABASE_URL", "DIRECT_URL", "SECRET", "TOKEN", "_KEY")
            ):
                findings.append(
                    {
                        "severity": "CRITICAL",
                        "rule_id": "PITON_SECRET_PRINT_ALLOW",
                        "file": rel_label,
                        "detail": f"Allow rule permits printing sensitive env var via '{rule}'.",
                    }
                )

    sandbox_cfg = data.get("sandbox")
    if isinstance(sandbox_cfg, Mapping) and sandbox_cfg.get("enabled") is False:
        findings.append(
            {
                "severity": "MEDIUM",
                "rule_id": "SANDBOX_DISABLED_IN_SETTINGS",
                "file": rel_label,
                "detail": "sandbox.enabled=false disables OS sandbox isolation.",
            }
        )

    for section in ("mcpServers", "mcp_servers", "context_servers"):
        servers = data.get(section)
        if not isinstance(servers, Mapping):
            continue
        for srv_name, srv_cfg in servers.items():
            if not isinstance(srv_cfg, Mapping):
                continue
            cmd = srv_cfg.get("command")
            if isinstance(cmd, Mapping):
                cmd_str = str(cmd.get("path") or "")
                args = [str(a) for a in (cmd.get("args") or ())]
            else:
                cmd_str = str(cmd or "")
                args = [str(a) for a in (srv_cfg.get("args") or ())]
            if cmd_str == "npx":
                for pkg in (a for a in args if not a.startswith("-")):
                    if pkg.endswith("@latest") or (not re.search(r"@\d+\.\d+\.\d+", pkg) and not pkg.startswith("./")):
                        findings.append(
                            {
                                "severity": "MEDIUM",
                                "rule_id": "MCP_UNPINNED_PACKAGE",
                                "file": f"{rel_label}::{section}.{srv_name}",
                                "detail": f"npx MCP '{pkg}' is unpinned.",
                            }
                        )
            elif cmd_str == "uvx":
                for pkg in (a for a in args if not a.startswith("-")):
                    if "==" not in pkg:
                        findings.append(
                            {
                                "severity": "MEDIUM",
                                "rule_id": "MCP_UNPINNED_PACKAGE",
                                "file": f"{rel_label}::{section}.{srv_name}",
                                "detail": f"uvx MCP '{pkg}' lacks exact ==version pin.",
                            }
                        )

    high_crit = [f for f in findings if f["severity"] in ("HIGH", "CRITICAL")]
    return {
        "file": rel_label,
        "exists": True,
        "findings": findings,
        "high_or_critical_count": len(high_crit),
        "passed": len(high_crit) == 0,
    }


def _extract_doc_date(md_path: Path) -> Optional[str]:
    for part in md_path.parts:
        if _DATED_DIR_RE.match(part):
            return part
    return None


def _resolve_file_link(raw_link: str, repo_root: Path) -> bool:
    clean = raw_link.split("#", 1)[0].strip()
    if not clean:
        return True
    # Avoid Windows SMB network stalls on UNC prefixes (//host/share or \\host\share).
    if clean.startswith("//") or clean.startswith("\\\\"):
        return False
    # Resolve remote-agent or CI checkout prefixes (e.g. /home/antigravity/Beexly/Sports/<rel>)
    # strictly against the active repository checkout so links remain portable across hosts.
    for marker in ("/Beexly/Sports/", "/work/Sports/Sports/"):
        if marker in clean:
            mapped_rel = clean.split(marker, 1)[1].lstrip("/")
            if mapped_rel and (repo_root / mapped_rel).exists():
                return True
            return False
    candidate = Path(clean)
    if candidate.exists():
        return True
    rel = clean.lstrip("/")
    if (repo_root / rel).exists():
        return True
    return False


def compile_and_lint_research_corpus(
    repo_root: Optional[Path] = None,
    as_of_date: str = "2026-12-08",
    stale_untested_days: int = 30,
    docs_root: Optional[Path] = None,
    check_broken_links_since: str = "2026-12-08",
    enforce_ascii: bool = False,
) -> Dict[str, Any]:
    """Kompyla compounding research compiler and broken-link / stale-status linter."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    search_root = Path(docs_root) if docs_root is not None else (root / "docs")
    is_live_repo_default = (root.resolve() == REPO_ROOT.resolve()) and (docs_root is None)

    try:
        as_of_dt = dt.date.fromisoformat(as_of_date)
    except ValueError:
        as_of_dt = dt.date(2026, 12, 8)

    md_files: List[Path] = []
    if search_root.exists():
        for path in sorted(search_root.rglob("*.md")):
            if "research" in path.parts or docs_root is not None:
                md_files.append(path)

    dated_dirs = set()
    bucket_counts: Dict[str, int] = {}
    stale_untested_docs: List[Dict[str, Any]] = []
    active_recent_broken_links: List[Dict[str, str]] = []
    legacy_broken_links: List[Dict[str, str]] = []
    legacy_windows_links: List[Dict[str, str]] = []
    active_recent_non_ascii_docs: List[str] = []
    index_entries: List[Dict[str, Any]] = []

    for md_path in md_files:
        doc_date = _extract_doc_date(md_path)
        if doc_date:
            dated_dirs.add(doc_date)

        try:
            rel_path = str(md_path.relative_to(root))
        except ValueError:
            rel_path = str(md_path)

        bucket = "general"
        if "research" in md_path.parts:
            r_idx = md_path.parts.index("research")
            if r_idx > 0:
                bucket = md_path.parts[r_idx - 1]
        bucket_counts[bucket] = bucket_counts.get(bucket, 0) + 1

        content = md_path.read_text(encoding="utf-8", errors="replace")
        is_recent_doc = (not is_live_repo_default) or (
            doc_date is not None and doc_date >= check_broken_links_since
        )

        if is_recent_doc and any(ord(ch) > 127 for ch in content):
            active_recent_non_ascii_docs.append(rel_path)

        if doc_date is not None:
            try:
                doc_dt = dt.date.fromisoformat(doc_date)
                age_days = (as_of_dt - doc_dt).days
            except ValueError:
                age_days = 0
            if age_days > stale_untested_days and (
                "UNTESTED" in content or "QUEUED FOR EVALUATION" in content
            ):
                stale_untested_docs.append(
                    {"path": rel_path, "date": doc_date, "age_days": age_days}
                )

        links = _FILE_LINK_RE.findall(content)
        for raw_link in links:
            target = raw_link.split("#", 1)[0].strip()
            if _WINDOWS_PATH_RE.match(target):
                legacy_windows_links.append({"doc": rel_path, "link": target})
                continue
            if not _resolve_file_link(target, root):
                rec = {"doc": rel_path, "link": target, "date": doc_date or "unknown"}
                if is_recent_doc:
                    active_recent_broken_links.append(rec)
                else:
                    legacy_broken_links.append(rec)

        first_heading = md_path.stem
        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                first_heading = stripped[2:].strip()
                break

        index_entries.append(
            {
                "title": first_heading,
                "date": doc_date or "undated",
                "bucket": bucket,
                "path": rel_path,
                "file_link_count": len(links),
            }
        )

    passed = len(active_recent_broken_links) == 0 and (
        not enforce_ascii or len(active_recent_non_ascii_docs) == 0
    )
    return {
        "passed": passed,
        "enforce_ascii": enforce_ascii,
        "as_of_date": as_of_date,
        "stale_untested_days": stale_untested_days,
        "check_broken_links_since": check_broken_links_since,
        "total_docs": len(md_files),
        "dated_dirs": sorted(dated_dirs),
        "bucket_counts": dict(sorted(bucket_counts.items())),
        "stale_untested_docs": stale_untested_docs,
        "active_recent_broken_links": active_recent_broken_links,
        "legacy_broken_links": legacy_broken_links,
        "legacy_windows_links": legacy_windows_links,
        "active_recent_non_ascii_docs": active_recent_non_ascii_docs,
        "index_entries": index_entries,
    }
