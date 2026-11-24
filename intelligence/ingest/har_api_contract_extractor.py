"""Fail-closed HAR -> Typed Endpoint Contract Extractor & Verification/CVE Guards.

Adapted from MIT-licensed `kalil0321/reverse-api-engineer` (`base_engineer.py` explicit
`report_client_verified` receipt pattern) and Apache-2.0 `vercel-labs/agent-browser`
(`cli/src/browser_security.rs` 4-tuple browser CVE version comparator): parses HTTP Archive
captures into deduplicated `(method, host, path_template)` schemas while stripping ALL
credentials and failing closed on Cloudflare/CAPTCHA challenges.
"""
from __future__ import annotations

import json
import re
from typing import Any, Iterable
from urllib.parse import urlparse

_SENSITIVE_HEADERS = {
    "authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "x-auth-token",
    "x-csrf-token",
    "proxy-authorization",
}
_BOT_CHALLENGE_RE = re.compile(
    r"cf-chl-|turnstile|recaptcha|hcaptcha|verify you are human|just a moment",
    re.I,
)
_NUMERIC_SEGMENT_RE = re.compile(r"^\d+$")
_UUID_SEGMENT_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


def _normalize_path_template(path: str) -> str:
    segs = [s for s in str(path or "/").split("/") if s]
    out: list[str] = []
    for s in segs:
        if _UUID_SEGMENT_RE.match(s):
            out.append("{uuid}")
        elif _NUMERIC_SEGMENT_RE.match(s):
            out.append("{id}")
        else:
            out.append(s)
    return "/" + "/".join(out)


def _infer_json_schema(obj: Any, depth: int = 0) -> Any:
    if depth >= 3:
        return type(obj).__name__
    if isinstance(obj, dict):
        return {str(k): _infer_json_schema(v, depth + 1) for k, v in list(obj.items())[:25]}
    if isinstance(obj, list):
        return [_infer_json_schema(obj[0], depth + 1)] if obj else []
    if obj is None:
        return "null"
    return type(obj).__name__


def extract_typed_api_contracts_from_har(
    har_payload: dict[str, Any],
    allowed_hosts: set[str] | None = None,
) -> dict[str, Any]:
    """Extract credential-free typed API endpoint contracts from a HAR capture."""
    entries = ((har_payload.get("log") or {}).get("entries") or [])
    contracts: dict[tuple[str, str, str], dict[str, Any]] = {}
    blocked_challenges: list[dict[str, Any]] = []
    skipped_hosts = 0

    allow_lower = {h.strip().lower() for h in allowed_hosts} if allowed_hosts else None

    for entry in entries:
        req = entry.get("request") or {}
        resp = entry.get("response") or {}
        url_str = str(req.get("url") or "")
        parsed = urlparse(url_str)
        host = parsed.netloc.lower()
        if not host:
            continue
        if allow_lower is not None and host not in allow_lower:
            skipped_hosts += 1
            continue

        status = int(resp.get("status") or 0)
        resp_headers = {str(h.get("name", "")).lower(): str(h.get("value", "")) for h in (resp.get("headers") or [])}
        body_txt = str((resp.get("content") or {}).get("text") or "")

        is_cf_mitigated = "cf-mitigated" in resp_headers
        is_bot_gate = status in (403, 429) or is_cf_mitigated or bool(_BOT_CHALLENGE_RE.search(body_txt[:2000]))
        if is_bot_gate:
            blocked_challenges.append({
                "host": host,
                "path": parsed.path,
                "status": status,
                "reason": "anti_bot_or_access_control_fail_closed",
            })
            continue

        method = str(req.get("method") or "GET").upper()
        path_tmpl = _normalize_path_template(parsed.path)
        clean_req_headers = sorted(
            str(h.get("name", "")).lower()
            for h in (req.get("headers") or [])
            if str(h.get("name", "")).lower() not in _SENSITIVE_HEADERS
        )

        schema: Any = None
        if body_txt.strip().startswith(("{", "[")):
            try:
                schema = _infer_json_schema(json.loads(body_txt))
            except Exception:
                schema = "unparsed_text"

        key = (method, host, path_tmpl)
        if key not in contracts:
            contracts[key] = {
                "method": method,
                "host": host,
                "path_template": path_tmpl,
                "status": status,
                "safe_request_headers": clean_req_headers,
                "credentials_stripped": True,
                "response_schema": schema,
            }

    return {
        "schema": "gse.har_api_contracts.v1",
        "contract_count": len(contracts),
        "blocked_challenge_count": len(blocked_challenges),
        "skipped_hosts": skipped_hosts,
        "contracts": list(contracts.values()),
        "blocked_challenges": blocked_challenges,
    }


def build_client_verification_receipt(
    endpoint_contract: dict[str, Any],
    http_status: int,
    response_byte_count: int,
    observed_keys: Iterable[str],
) -> dict[str, Any]:
    """Explicit verification receipt (`reverse-api-engineer` `report_client_verified` pattern).

    Requires genuine observed HTTP 2xx status + non-empty body rather than inferring
    verification from shell regex.
    """
    status = int(http_status)
    nbytes = int(response_byte_count)
    keys = sorted({str(k) for k in observed_keys if str(k).strip()})
    verified = 200 <= status < 300 and nbytes > 0 and len(keys) > 0
    return {
        "schema": "gse.client_verification_receipt.v1",
        "verified": verified,
        "method": str(endpoint_contract.get("method") or "GET"),
        "host": str(endpoint_contract.get("host") or ""),
        "path_template": str(endpoint_contract.get("path_template") or ""),
        "http_status": status,
        "response_byte_count": nbytes,
        "observed_keys": keys,
    }


def _parse_4tuple_version(version_str: str) -> tuple[int, int, int, int] | None:
    for tok in re.split(r"[^0-9.]+", str(version_str or "")):
        parts = [p for p in tok.strip(".").split(".") if p]
        if len(parts) >= 4 and all(p.isdigit() for p in parts[:4]):
            return (int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3]))
    return None


def evaluate_browser_version_cve_guard(
    installed_version_str: str,
    latest_stable_str: str,
    cve_list: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Compare 4-tuple browser versions (`vercel-labs/agent-browser` `browser_security.rs`)."""
    inst = _parse_4tuple_version(installed_version_str)
    latest = _parse_4tuple_version(latest_stable_str)
    cves = sorted({c for c in (cve_list or []) if re.match(r"^CVE-\d{4}-\d{4,}$", str(c))})
    if inst is None or latest is None:
        return {"outdated": False, "warning": None, "cve_count": len(cves)}
    outdated = inst < latest and len(cves) > 0
    fmt = lambda v: ".".join(str(x) for x in v)
    warning = (
        f"Browser {fmt(inst)} is behind stable {fmt(latest)} fixing {len(cves)} CVEs ({', '.join(cves[:3])})."
        if outdated
        else None
    )
    return {
        "outdated": outdated,
        "installed": fmt(inst),
        "latest_stable": fmt(latest),
        "cve_count": len(cves),
        "cves": cves,
        "warning": warning,
    }
