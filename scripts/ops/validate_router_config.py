#!/usr/bin/env python3
"""Validate config/gse_model_router_config.yaml.

Offline structural checks always run; `--online` verifies NVIDIA NIM model IDs
against https://integrate.api.nvidia.com/v1/models (public, keyless).

Enforces:
- Zero AWS Bedrock & zero exhausted alibaba-qwen4-max-free
- Loopback Headroom proxy on port 8787
- Hard daily spend cap <= $5.00
- Env-var names only in api_key_env (never literal secrets)
- Tier 1 Search Grounding daily cap <= 150 and monthly cap <= 5,000
- Paid genie-4 route locked behind manual_approval_required: true
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import yaml

DEFAULT = Path(__file__).resolve().parents[2] / "config" / "gse_model_router_config.yaml"
ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")
BAD_HOST = re.compile(r"bedrock|amazonaws|draftkings|fanduel|betmgm|caesars", re.I)
NIM_CATALOG = "https://integrate.api.nvidia.com/v1/models"


def _routes(cfg: dict):
    for name, r in (cfg.get("routes") or {}).items():
        yield name, r
        for p in (r or {}).get("providers", []) or []:
            yield f"{name}.{p.get('name')}", p


def validate(cfg: dict, online_ids: set[str] | None = None) -> list[str]:
    v: list[str] = []
    g = cfg.get("guardrails") or {}
    blocked = g.get("blocked_providers") or []
    if "aws-bedrock" not in blocked:
        v.append("guardrails.blocked_providers must include aws-bedrock")
    if "alibaba-qwen4-max-free" not in blocked:
        v.append("guardrails.blocked_providers must include alibaba-qwen4-max-free")
    cap = g.get("hard_daily_spend_cap_usd")
    if not isinstance(cap, (int, float)) or cap > 5:
        v.append(f"hard_daily_spend_cap_usd must be set and <= 5 (got {cap!r})")
    proxy = cfg.get("proxy") or {}
    if not proxy.get("enforce_zero_bedrock"):
        v.append("proxy.enforce_zero_bedrock must be true")
    hu = urlparse(proxy.get("headroom_url", ""))
    if hu.hostname not in ("127.0.0.1", "localhost") or hu.port != 8787:
        v.append(f"headroom_url must be loopback:8787 (got {hu.geturl()!r})")

    for name, r in _routes(cfg):
        r = r or {}
        blob = json.dumps(r)
        if BAD_HOST.search(blob):
            v.append(f"route {name}: references a forbidden host/provider (bedrock/amazonaws/sportsbook)")
        for url_key in ("base_url", "systemone_url", "free_api_fallback_url"):
            u = r.get(url_key)
            if u:
                pu = urlparse(u)
                if pu.scheme != "https" and pu.hostname not in ("127.0.0.1", "localhost"):
                    v.append(f"route {name}: non-https, non-loopback {url_key}")
        k = r.get("api_key_env")
        if k and not ENV_NAME.match(k):
            v.append(f"route {name}: api_key_env {k!r} is not an env-var name (literal key?)")
        if r.get("provider") == "nvidia-nim" and online_ids is not None and r.get("model") not in online_ids:
            v.append(f"route {name}: NIM model id {r.get('model')!r} not in live catalog")
        if r.get("provider") == "tinker" and r.get("base_url"):
            v.append(f"route {name}: tinker has no OpenAI-compatible base_url; use transport: tinker_sdk")
        if r.get("model") == "genie-4" and not r.get("manual_approval_required"):
            v.append(f"route {name}: genie-4 must lock manual_approval_required: true")
        if "google_search_grounding" in (r.get("tools") or []):
            dcap = r.get("hard_daily_request_cap")
            mcap = r.get("hard_monthly_request_cap")
            if not isinstance(dcap, int) or dcap > 150 or dcap <= 0:
                v.append(f"route {name}: hard_daily_request_cap must be 1..150 (got {dcap!r})")
            if not isinstance(mcap, int) or mcap > 5000 or mcap <= 0:
                v.append(f"route {name}: hard_monthly_request_cap must be 1..5000 (got {mcap!r})")
    return v


def fetch_nim_ids(timeout: int = 20) -> set[str]:
    with urllib.request.urlopen(NIM_CATALOG, timeout=timeout) as r:
        return {m["id"] for m in json.load(r)["data"]}


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    path = Path(next((x for x in a if not x.startswith("--")), DEFAULT))
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    ids = fetch_nim_ids() if "--online" in a else None
    viol = validate(cfg, ids)
    print(json.dumps({"config": str(path), "online": ids is not None, "violations": viol}, indent=2))
    return 1 if viol else 0


if __name__ == "__main__":
    raise SystemExit(main())
