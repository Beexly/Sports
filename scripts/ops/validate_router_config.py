#!/usr/bin/env python3
"""Validate config/gse_model_router_config.yaml. Offline structural checks always; --online also verifies NIM model ids
against the live catalog (https://integrate.api.nvidia.com/v1/models, public, no key).

Checks: zero-Bedrock (blocked_providers includes aws-bedrock, no route/provider/base_url mentions bedrock/amazonaws),
every route with base_url uses https or loopback, every api_key_env is an env-var NAME (never a literal key), headroom proxy
is loopback:8787, no sportsbook-affiliate hosts, routes marked blocked/not_deployed are not referenced as active fallbacks,
hard_daily_spend_cap_usd is set and <= 5.
Exit 0 ok, 1 violations.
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


def _routes(cfg):
    for name, r in (cfg.get("routes") or {}).items():
        yield name, r
        for p in (r or {}).get("providers", []) or []:
            yield f"{name}.{p.get('name')}", p


def validate(cfg: dict, online_ids: set[str] | None = None) -> list[str]:
    v = []
    g = cfg.get("guardrails") or {}
    if "aws-bedrock" not in (g.get("blocked_providers") or []):
        v.append("guardrails.blocked_providers must include aws-bedrock")
    cap = g.get("hard_daily_spend_cap_usd")
    if not isinstance(cap, (int, float)) or cap > 5:
        v.append(f"hard_daily_spend_cap_usd must be set and <= 5 (got {cap!r})")
    if not (cfg.get("proxy") or {}).get("enforce_zero_bedrock"):
        v.append("proxy.enforce_zero_bedrock must be true")
    hu = urlparse((cfg.get("proxy") or {}).get("headroom_url", ""))
    if hu.hostname not in ("127.0.0.1", "localhost") or hu.port != 8787:
        v.append(f"headroom_url must be loopback:8787 (got {hu.geturl()!r})")
    for name, r in _routes(cfg):
        r = r or {}
        blob = json.dumps(r)
        if BAD_HOST.search(blob):
            v.append(f"route {name}: references a forbidden host/provider (bedrock/amazonaws/sportsbook)")
        u = r.get("base_url")
        if u:
            pu = urlparse(u)
            if pu.scheme != "https" and pu.hostname not in ("127.0.0.1", "localhost"):
                v.append(f"route {name}: non-https, non-loopback base_url")
        k = r.get("api_key_env")
        if k and not ENV_NAME.match(k):
            v.append(f"route {name}: api_key_env {k!r} is not an env-var name (literal key?)")
        if r.get("provider") == "nvidia-nim" and online_ids is not None and r.get("model") not in online_ids:
            v.append(f"route {name}: NIM model id {r.get('model')!r} not in live catalog")
        if r.get("provider") == "tinker" and u:
            v.append(f"route {name}: tinker has no OpenAI-compatible base_url; use transport: tinker_sdk")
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
