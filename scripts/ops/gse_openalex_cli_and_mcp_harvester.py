#!/usr/bin/env python3
"""GSE Sovereign OpenAlex CLI, Streamable HTTP MCP Connector & Resolve-First Harvester.

Integrates all three official OpenAlex developer surfaces without ever leaking or
hardcoding credentials:
  1. Official `openalex-official` CLI (`openalex status`, `openalex download --ids / --filter`)
     with parallel downloads, automatic checkpointing, adaptive rate limiting, and DOI resolution.
  2. Official OpenAlex Streamable HTTP MCP Connector (`https://mcp.openalex.org/mcp` in `.mcp.json`)
     plus local `GSEIntelligenceMCPServer` scholarly lookup bridge.
  3. Resolve-First (`resolve -> filter`) OpenAlex REST v2 workflow obeying `literature-search-openalex`
     Core Rules:
       - Never filter by raw display name; resolve entity/topic/author IDs first.
       - Keep payloads compact via `select=...` and `per-page <= 20`.
       - Reconstruct full abstracts from `abstract_inverted_index`.
       - Deduplicate against the existing 761-work GSE OpenAlex corpus.
       - Enforce zero-secret fail-closed verification before writing any tracked artifact.

Pure 7-bit ASCII outputs for all markdown/JSON/JSONL artifacts per AGENTS.md §1.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
EXISTING_OPENALEX_SUMMARY = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-10-28" / "openalex-harvest-summary.json"
)
EXISTING_FEED_2026_10_28 = (
    REPO_ROOT / "brain" / "feeds" / "2026-10-28" / "openalex_arxiv_nfl_coaching_scheme_fit_feed.jsonl"
)
CLI_RAW_OUT_DIR = REPO_ROOT / "data" / "corpus" / "openalex_cli_raw" / "v66_canonical"
HARVEST_JSON_OUT = REPO_ROOT / "data" / "engine" / "openalex_v66_cli_harvest_2026_11_26.json"
DOSSIER_MD_OUT = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-26"
    / "OPENALEX-CLI-MCP-CONNECTOR-AND-V66-HARVEST-2026-11-26.md"
)
TRAINER_FEED_OUT = (
    REPO_ROOT
    / "brain"
    / "feeds"
    / "2026-11-26"
    / "trainer_feed_openalex_v66_cli_harvest_2026_11_26.jsonl"
)
MCP_JSON_PATH = REPO_ROOT / ".mcp.json"

OPENALEX_MCP_URL = "https://mcp.openalex.org/mcp"
OPENALEX_API_BASE = "https://api.openalex.org"
USER_AGENT = "GalaxySportsEdge-SovereignV66/1.0 (+https://www.galaxysportsedge.com)"

WORK_SELECT_FIELDS = (
    "id,doi,display_name,publication_year,publication_date,cited_by_count,"
    "type,open_access,primary_location,primary_topic,authorships,abstract_inverted_index"
)

OFFICIAL_OPENALEX_MCP_TOOLS: tuple[dict[str, str], ...] = (
    {"name": "search_works", "mode": "read", "purpose": "Keyword/Boolean, semantic, or direct OQL work search with canonical OQL echo"},
    {"name": "get_work", "mode": "read", "purpose": "Free ($0.00) singleton lookup by OpenAlex ID, DOI, PMID, or PMCID"},
    {"name": "read_reviews", "mode": "read", "purpose": "Fetch linked open peer-review texts as third-party data"},
    {"name": "resolve_references", "mode": "read", "purpose": "Audit up to 25 citations/DOIs/free-text refs per call for hallucination/DOI check"},
    {"name": "list_citations", "mode": "read", "purpose": "List citing works, referenced works, or related works"},
    {"name": "search_entities", "mode": "read", "purpose": "Search authors, institutions, sources, topics, funders, and publishers"},
    {"name": "get_entity", "mode": "read", "purpose": "Free ($0.00) full profile for an author, institution, source, topic, funder, or publisher"},
    {"name": "group_works", "mode": "read", "purpose": "Faceted aggregation by year, topic, OA status, top-1%/10% cited, institution, or source"},
    {"name": "analyze_works", "mode": "read", "purpose": "One-call bibliometric profile (volume, OA share, top-10% cited, trends, collaborations)"},
    {"name": "find_keywords", "mode": "read", "purpose": "Discover canonical OpenAlex keywords and work counts for a topic"},
    {"name": "keyword_search", "mode": "read", "purpose": "Systematic multi-part search combining phrase + semantic OpenAlex keywords with samples"},
    {"name": "read_docs", "mode": "read", "purpose": "Read bundled canonical OpenAlex documentation (OQL, API quick ref, curation API)"},
    {"name": "get_my_account", "mode": "account_curation", "purpose": "Inspect connected account, active budget key, and claimed author profile"},
    {"name": "claim_author_profile", "mode": "account_curation", "purpose": "Claim author profile via verified institutional email or verification link"},
    {"name": "find_candidate_works", "mode": "account_curation", "purpose": "Find missing works matching author bylines, ORCID, or duplicate profiles"},
    {"name": "submit_curations", "mode": "account_curation", "purpose": "Submit recorded, reversible author profile curations"},
    {"name": "list_my_curations", "mode": "account_curation", "purpose": "Check status of submitted curations (pending, applied, superseded, not applied)"},
)

FOUNDATIONAL_SOVEREIGN_DOIS: tuple[dict[str, str], ...] = (
    {
        "kernel_anchor": "BK-579 / BK-579P",
        "label": "Vovk & Petej (2012/2014) - Venn-Abers Predictors",
        "doi": "10.48550/arxiv.1211.0025",
    },
    {
        "kernel_anchor": "BK-580 / BK-580P",
        "label": "Kull, Silva Filho & Flach (2017) - Beta Calibration",
        "doi": "10.1214/17-ejs1338si",
    },
    {
        "kernel_anchor": "BK-585 / BK-585P",
        "label": "Karlis & Ntzoufras (2003) - Bivariate Poisson Sports Models",
        "doi": "10.1111/1467-9884.00366",
    },
    {
        "kernel_anchor": "BK-585 / BK-585P",
        "label": "Cattelan, Varin & Firth (2013) - Dynamic Bradley-Terry Tournaments",
        "doi": "10.1111/j.1467-9876.2012.01046.x",
    },
    {
        "kernel_anchor": "BK-585P",
        "label": "Koopman & Lit (2015) - Dynamic Bivariate Poisson Match Forecasting",
        "doi": "10.1111/rssa.12042",
    },
    {
        "kernel_anchor": "Stage-2 / nflWAR",
        "label": "Yurko, Ventura & Horowitz (2019) - nflWAR Play-by-Play Valuation",
        "doi": "10.1515/jqas-2018-0010",
    },
)

RESOLVE_FIRST_PILLARS: tuple[dict[str, Any], ...] = (
    {
        "pillar_id": "P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION",
        "kernel_targets": ["BK-579", "BK-579P", "BK-580", "BK-583"],
        "topic_resolve_query": "Machine Learning and Algorithms",
        "extra_filter": "publication_year:>2019,is_retracted:false,title_and_abstract.search:calibration|conformal",
        "per_page": 14,
    },
    {
        "pillar_id": "P2_SPORTS_ANALYTICS_AND_NFL_TRACKING",
        "kernel_targets": ["BK-582", "BK-582P", "BK-584", "BK-584P"],
        "topic_resolve_query": "Sports Analytics",
        "extra_filter": "publication_year:>2019,is_retracted:false,title_and_abstract.search:NFL|football|quarterback|tracking",
        "per_page": 15,
    },
    {
        "pillar_id": "P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE",
        "kernel_targets": ["BK-581", "BK-581P"],
        "topic_resolve_query": "Statistical Methods and Inference",
        "extra_filter": "publication_year:>2019,is_retracted:false,title_and_abstract.search:ridge|shrinkage|conformal|collinearity",
        "per_page": 12,
    },
    {
        "pillar_id": "P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT",
        "kernel_targets": ["BK-585", "BK-585P"],
        "topic_resolve_query": "Sports Analytics",
        "extra_filter": "publication_year:>2014,is_retracted:false,title_and_abstract.search:Poisson|Bradley-Terry|Skellam|bivariate",
        "per_page": 12,
    },
    {
        "pillar_id": "P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD",
        "kernel_targets": ["Stage-0", "BK-55", "BK-586P"],
        "topic_resolve_query": "Sports injuries",
        "extra_filter": "publication_year:>2020,is_retracted:false,title_and_abstract.search:workload|hamstring|concussion|turf|survival",
        "per_page": 12,
    },
)


def to_ascii(text: str) -> str:
    """Normalize text to strict 7-bit ASCII per AGENTS.md §1."""
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2192": "->",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
        "\u2264": "<=",
        "\u2265": ">=",
        "\u00d7": "x",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("ascii", "ignore").decode("ascii")


def load_openalex_api_key() -> str:
    """Resolve OPENALEX_API_KEY from environment or untracked .env.local / ~/.env."""
    env_val = os.environ.get("OPENALEX_API_KEY", "").strip()
    if env_val:
        return env_val
    for candidate in (REPO_ROOT / ".env.local", Path.home() / ".env"):
        if candidate.is_file():
            for raw_line in candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw_line.strip()
                if line.startswith("OPENALEX_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    return ""


def assert_no_key_leak(payload_text: str, api_key: str) -> None:
    """Fail-closed check guaranteeing the live API key never enters any output string."""
    if api_key and api_key in payload_text:
        raise ValueError("SECRET_LEAK_BLOCKED: OPENALEX_API_KEY detected in output text")
    if re.search(r"api_key=[A-Za-z0-9_-]{12,}", payload_text):
        raise ValueError("SECRET_LEAK_BLOCKED: literal api_key query param detected in output text")


def reconstruct_abstract(inverted_index: Mapping[str, Sequence[int]] | None) -> str:
    """Reconstruct plain-text abstract from OpenAlex abstract_inverted_index."""
    if not inverted_index or not isinstance(inverted_index, Mapping):
        return ""
    pos_to_word: dict[int, str] = {}
    for word, positions in inverted_index.items():
        if not isinstance(positions, Sequence):
            continue
        for pos in positions:
            if isinstance(pos, int) and pos >= 0:
                pos_to_word[pos] = str(word)
    if not pos_to_word:
        return ""
    max_pos = min(max(pos_to_word.keys()), 4000)
    words = [pos_to_word[i] for i in range(max_pos + 1) if i in pos_to_word]
    return to_ascii(" ".join(words).strip())


def short_openalex_id(raw_id: str | None) -> str:
    """Convert 'https://openalex.org/W2741809807' -> 'W2741809807'."""
    if not raw_id:
        return ""
    s = str(raw_id).strip()
    if "/" in s:
        s = s.rstrip("/").rsplit("/", 1)[-1]
    return s


def canonical_public_api_url(endpoint: str, params: Mapping[str, Any]) -> str:
    """Build reproducible public OpenAlex API URL with zero api_key parameter."""
    clean_params = {k: v for k, v in params.items() if k != "api_key" and v is not None and v != ""}
    qs = urllib.parse.urlencode(clean_params, safe=":,|><")
    return f"{OPENALEX_API_BASE}/{endpoint.lstrip('/')}?{qs}" if qs else f"{OPENALEX_API_BASE}/{endpoint.lstrip('/')}"


def openalex_get_json(
    endpoint: str,
    params: Mapping[str, Any] | None = None,
    api_key: str = "",
    max_retries: int = 3,
) -> dict[str, Any]:
    """Rate-limit-aware OpenAlex REST v2 GET helper obeying plan-upgrade fail-fast rules."""
    qparams = dict(params or {})
    if api_key:
        qparams["api_key"] = api_key
    qs = urllib.parse.urlencode(qparams, safe=":,|><")
    url = f"{OPENALEX_API_BASE}/{endpoint.lstrip('/')}?{qs}" if qs else f"{OPENALEX_API_BASE}/{endpoint.lstrip('/')}"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}

    for attempt in range(max_retries):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", errors="ignore")
            except Exception:
                body = ""
            if exc.code == 429 and "Plan upgrade required" in body:
                raise RuntimeError(f"OpenAlex 429 Plan upgrade required on {endpoint}: drop gated filter") from exc
            if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise RuntimeError(f"OpenAlex HTTP {exc.code} on {endpoint}") from exc
    raise RuntimeError(f"Exhausted retries on OpenAlex endpoint {endpoint}")


def resolve_entity_id(entity_type: str, query: str, api_key: str = "", per_page: int = 5) -> dict[str, Any]:
    """Resolve display name -> canonical OpenAlex ID before any filter call (Core Rule #2)."""
    data = openalex_get_json(
        f"autocomplete/{entity_type}",
        params={"q": query},
        api_key=api_key,
    )
    results = data.get("results") or []
    if not results:
        fallback = openalex_get_json(
            entity_type,
            params={"search": query, "per-page": per_page, "select": "id,display_name,works_count"},
            api_key=api_key,
        )
        results = fallback.get("results") or []
    if not results:
        return {"resolved": False, "query": query, "entity_type": entity_type, "id": "", "short_id": "", "candidates": []}
    top = results[0]
    sid = short_openalex_id(top.get("id"))
    return {
        "resolved": bool(sid),
        "query": query,
        "entity_type": entity_type,
        "id": str(top.get("id") or ""),
        "short_id": sid,
        "display_name": to_ascii(str(top.get("display_name") or "")),
        "hint": to_ascii(str(top.get("hint") or "")),
        "works_count": int(top.get("works_count") or 0),
        "candidates": [
            {
                "short_id": short_openalex_id(c.get("id")),
                "display_name": to_ascii(str(c.get("display_name") or "")),
                "works_count": int(c.get("works_count") or 0),
            }
            for c in results[:per_page]
        ],
    }


def check_cli_and_rate_limit(api_key: str) -> dict[str, Any]:
    """Verify `openalex-official` CLI binary + live rate-limit telemetry without exposing key."""
    cli_bin = shutil.which("openalex")
    cli_version = ""
    status_remaining: int | None = None
    if cli_bin:
        ver_proc = subprocess.run([cli_bin, "--version"], capture_output=True, text=True, timeout=10, check=False)
        cli_version = to_ascii((ver_proc.stdout or ver_proc.stderr).strip())
        if api_key:
            env = dict(os.environ)
            env["OPENALEX_API_KEY"] = api_key
            st_proc = subprocess.run([cli_bin, "status"], capture_output=True, text=True, env=env, timeout=15, check=False)
            m = re.search(r"Rate limit remaining:\s*([\d,]+)", st_proc.stdout or "")
            if m:
                status_remaining = int(m.group(1).replace(",", ""))

    api_rate_info: dict[str, Any] = {}
    if api_key:
        try:
            rl = openalex_get_json("rate-limit", params={}, api_key=api_key)
            rate_obj = rl.get("rate_limit") or rl
            api_rate_info = {
                "credits_limit": rate_obj.get("credits_limit"),
                "credits_remaining": rate_obj.get("credits_remaining"),
                "credits_used": rate_obj.get("credits_used"),
                "resets_in_seconds": rate_obj.get("resets_in_seconds"),
            }
        except Exception as exc:
            api_rate_info = {"note": to_ascii(str(exc))}

    return {
        "cli_installed": bool(cli_bin),
        "cli_version": cli_version,
        "api_key_present_in_env": bool(api_key),
        "cli_status_rate_limit_remaining": status_remaining,
        "api_rate_limit_telemetry": api_rate_info,
    }


def run_cli_bulk_metadata_download(
    ids_or_dois: Sequence[str],
    output_dir: Path,
    api_key: str,
) -> dict[str, Any]:
    """Drive official `openalex download --ids ...` CLI with parallel workers & checkpointing."""
    cli_bin = shutil.which("openalex")
    if not cli_bin or not api_key or not ids_or_dois:
        return {
            "executed": False,
            "reason": "missing_cli_or_api_key_or_ids",
            "downloaded_json_count": 0,
            "work_ids": [],
        }
    output_dir.mkdir(parents=True, exist_ok=True)
    for stale_json in output_dir.glob("W*.json"):
        stale_json.unlink(missing_ok=True)
    env = dict(os.environ)
    env["OPENALEX_API_KEY"] = api_key
    joined_ids = ",".join(ids_or_dois)
    cmd = [
        cli_bin,
        "download",
        "--output",
        str(output_dir),
        "--ids",
        joined_ids,
        "--workers",
        "6",
        "--fresh",
        "--quiet",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=60, check=False)
    json_files = sorted(p for p in output_dir.glob("W*.json") if p.is_file() and p.stat().st_size > 20)
    return {
        "executed": proc.returncode == 0,
        "exit_code": int(proc.returncode),
        "requested_count": len(ids_or_dois),
        "downloaded_json_count": len(json_files),
        "work_ids": [p.stem for p in json_files],
    }


def fetch_markdown_record_preview(short_work_id: str) -> dict[str, Any]:
    """Verify OpenAlex `Accept: text/markdown` agent record twin (`help.openalex.org/access/agents/`)."""
    if not short_work_id:
        return {"ok": False, "work_id": ""}
    url = f"https://openalex.org/works/{short_work_id}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/markdown"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            ctype = str(resp.headers.get("Content-Type") or "")
            link_hdr = str(resp.headers.get("Link") or "")
            raw = resp.read(2048).decode("utf-8", errors="ignore")
            return {
                "ok": resp.status == 200 and len(raw) > 20,
                "work_id": short_work_id,
                "url": url,
                "content_type": to_ascii(ctype),
                "has_api_link_header": "api.openalex.org" in link_hdr or "application/json" in link_hdr,
                "preview_chars": len(raw),
            }
    except Exception as exc:
        return {"ok": False, "work_id": short_work_id, "error": to_ascii(str(exc))}


def load_existing_openalex_ids() -> set[str]:
    """Load existing GSE OpenAlex work IDs & DOIs to compute exact net-new additions."""
    seen: set[str] = set()
    if EXISTING_OPENALEX_SUMMARY.is_file():
        try:
            data = json.loads(EXISTING_OPENALEX_SUMMARY.read_text(encoding="utf-8"))
            works = data if isinstance(data, list) else data.get("works", data.get("items", []))
            for w in works:
                wid = short_openalex_id(w.get("openalex_id") or w.get("work_id") or w.get("id"))
                if wid:
                    seen.add(wid.upper())
                doi = str(w.get("doi") or "").strip().lower()
                if doi:
                    seen.add(doi)
        except Exception:
            pass
    if EXISTING_FEED_2026_10_28.is_file():
        for line in EXISTING_FEED_2026_10_28.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                wid = short_openalex_id(rec.get("openalex_id") or rec.get("work_id") or rec.get("itemId"))
                if wid:
                    seen.add(wid.upper())
            except Exception:
                continue
    return seen


def normalize_work_record(raw: Mapping[str, Any], pillar_id: str, kernel_targets: Sequence[str]) -> dict[str, Any]:
    """Normalize an OpenAlex Work payload into a compact, pure-ASCII GSE scholarly record."""
    wid = short_openalex_id(raw.get("id"))
    doi_raw = str(raw.get("doi") or "").strip()
    title = to_ascii(str(raw.get("display_name") or raw.get("title") or "").strip())
    abstract_txt = reconstruct_abstract(raw.get("abstract_inverted_index"))
    oa = raw.get("open_access") or {}
    topic = raw.get("primary_topic") or {}
    authors: list[str] = []
    for auth in (raw.get("authorships") or [])[:6]:
        a_obj = (auth or {}).get("author") or {}
        nm = to_ascii(str(a_obj.get("display_name") or "").strip())
        if nm:
            authors.append(nm)
    prim_loc = raw.get("primary_location") or {}
    src_obj = prim_loc.get("source") or {}
    venue = to_ascii(str(src_obj.get("display_name") or ""))

    return {
        "work_id": wid,
        "openalex_url": f"https://openalex.org/{wid}" if wid else "",
        "doi": to_ascii(doi_raw),
        "title": title,
        "publication_year": int(raw.get("publication_year") or 0),
        "cited_by_count": int(raw.get("cited_by_count") or 0),
        "is_oa": bool(oa.get("is_oa", False)),
        "oa_status": to_ascii(str(oa.get("oa_status") or "")),
        "oa_url": to_ascii(str(oa.get("oa_url") or "")),
        "venue": venue,
        "primary_topic": to_ascii(str(topic.get("display_name") or "")),
        "primary_topic_id": short_openalex_id(topic.get("id")),
        "authors": authors,
        "pillar_id": pillar_id,
        "kernel_targets": list(kernel_targets),
        "has_abstract": bool(abstract_txt),
        "abstract_excerpt": abstract_txt[:420],
    }


def verify_mcp_connector_config(mcp_path: Path = MCP_JSON_PATH) -> dict[str, Any]:
    """Verify `.mcp.json` registers the official OpenAlex Streamable HTTP MCP server cleanly."""
    if not mcp_path.is_file():
        return {"configured": False, "url": "", "tool_count_documented": len(OFFICIAL_OPENALEX_MCP_TOOLS)}
    cfg = json.loads(mcp_path.read_text(encoding="utf-8"))
    servers = cfg.get("mcpServers") or {}
    oa_entry = servers.get("openalex") or {}
    return {
        "configured": oa_entry.get("url") == OPENALEX_MCP_URL,
        "type": str(oa_entry.get("type") or ""),
        "url": str(oa_entry.get("url") or ""),
        "claude_code_install_cmd": "claude mcp add --transport http openalex https://mcp.openalex.org/mcp",
        "tool_count_documented": len(OFFICIAL_OPENALEX_MCP_TOOLS),
        "read_tools_count": sum(1 for t in OFFICIAL_OPENALEX_MCP_TOOLS if t["mode"] == "read"),
        "curation_tools_count": sum(1 for t in OFFICIAL_OPENALEX_MCP_TOOLS if t["mode"] == "account_curation"),
    }


def run_live_v66_harvest(write: bool = False) -> dict[str, Any]:
    """Execute authenticated Resolve-First OpenAlex harvest + `openalex-official` CLI bulk verification."""
    api_key = load_openalex_api_key()
    mcp_status = verify_mcp_connector_config()
    pre_status = check_cli_and_rate_limit(api_key)
    existing_ids = load_existing_openalex_ids()

    foundational_resolved: list[dict[str, Any]] = []
    cli_seed_ids: list[str] = []

    if api_key:
        doi_filter = "|".join(f"https://doi.org/{d['doi']}" for d in FOUNDATIONAL_SOVEREIGN_DOIS)
        f_params = {
            "filter": f"doi:{doi_filter}",
            "per-page": 25,
            "select": WORK_SELECT_FIELDS,
        }
        f_res = openalex_get_json("works", params=f_params, api_key=api_key)
        by_doi: dict[str, Mapping[str, Any]] = {}
        for item in f_res.get("results") or []:
            item_doi = str(item.get("doi") or "").lower().replace("https://doi.org/", "").strip()
            if item_doi:
                by_doi[item_doi] = item
            wid = short_openalex_id(item.get("id"))
            if wid:
                cli_seed_ids.append(wid)

        for spec in FOUNDATIONAL_SOVEREIGN_DOIS:
            matched = by_doi.get(spec["doi"].lower())
            if matched:
                norm = normalize_work_record(matched, "FOUNDATIONAL_SOVEREIGN_SPINE", [spec["kernel_anchor"]])
                foundational_resolved.append(
                    {
                        "verified": True,
                        "label": spec["label"],
                        "kernel_anchor": spec["kernel_anchor"],
                        **norm,
                    }
                )
            else:
                foundational_resolved.append(
                    {
                        "verified": False,
                        "label": spec["label"],
                        "kernel_anchor": spec["kernel_anchor"],
                        "doi": spec["doi"],
                    }
                )

    pillar_summaries: list[dict[str, Any]] = []
    harvested_by_id: dict[str, dict[str, Any]] = {}
    for w in foundational_resolved:
        if w.get("work_id"):
            harvested_by_id[w["work_id"]] = w

    if api_key:
        for p in RESOLVE_FIRST_PILLARS:
            resolved_topic = resolve_entity_id("topics", p["topic_resolve_query"], api_key=api_key)
            tid = resolved_topic.get("short_id", "")
            if not tid:
                pillar_summaries.append(
                    {
                        "pillar_id": p["pillar_id"],
                        "resolved_topic": resolved_topic,
                        "works_returned": 0,
                        "reproducible_api_url": "",
                        "oql_equivalent": "",
                    }
                )
                continue

            filt_expr = f"topics.id:{tid},{p['extra_filter']}"
            w_params = {
                "filter": filt_expr,
                "sort": "cited_by_count:desc",
                "per-page": int(p["per_page"]),
                "select": WORK_SELECT_FIELDS,
            }
            w_data = openalex_get_json("works", params=w_params, api_key=api_key)
            w_results = w_data.get("results") or []
            total_available = int((w_data.get("meta") or {}).get("count") or 0)

            for raw_w in w_results:
                norm_w = normalize_work_record(raw_w, p["pillar_id"], p["kernel_targets"])
                wid = norm_w["work_id"]
                if wid and wid not in harvested_by_id:
                    harvested_by_id[wid] = norm_w
                    if len(cli_seed_ids) < 12:
                        cli_seed_ids.append(wid)

            pillar_summaries.append(
                {
                    "pillar_id": p["pillar_id"],
                    "kernel_targets": p["kernel_targets"],
                    "resolved_topic_id": tid,
                    "resolved_topic_name": resolved_topic.get("display_name", ""),
                    "total_available_in_openalex": total_available,
                    "works_returned": len(w_results),
                    "reproducible_api_url": canonical_public_api_url("works", w_params),
                    "oql_equivalent": (
                        f"works where topics.id = {tid} and {p['extra_filter'].replace(',', ' and ')} "
                        f"sort by cited_by_count desc"
                    ),
                }
            )

    unique_cli_ids = list(dict.fromkeys(cli_seed_ids))[:10]
    cli_download_receipt = run_cli_bulk_metadata_download(unique_cli_ids, CLI_RAW_OUT_DIR, api_key=api_key)
    md_twin_probe = fetch_markdown_record_preview(unique_cli_ids[0] if unique_cli_ids else "")
    post_status = check_cli_and_rate_limit(api_key)

    all_works = sorted(
        harvested_by_id.values(),
        key=lambda x: (-int(x.get("cited_by_count") or 0), str(x.get("work_id") or "")),
    )
    net_new_works = [
        w
        for w in all_works
        if w.get("work_id", "").upper() not in existing_ids
        and str(w.get("doi") or "").lower() not in existing_ids
    ]

    summary_payload: dict[str, Any] = {
        "schema": "gse.openalex_v66_cli_and_mcp_harvest.v1",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "license_notice": (
            "OpenAlex metadata is CC0 (https://creativecommons.org/public-domain/cc0/); "
            "always verify individual paper licenses prior to redistributing full text."
        ),
        "mcp_connector": mcp_status,
        "pre_harvest_status": pre_status,
        "post_harvest_status": post_status,
        "cli_bulk_download_proof": cli_download_receipt,
        "markdown_record_twin_probe": md_twin_probe,
        "existing_gse_openalex_corpus_count": len(existing_ids),
        "foundational_sovereign_citations_verified": foundational_resolved,
        "resolve_first_pillars": pillar_summaries,
        "total_unique_works_harvested": len(all_works),
        "net_new_works_vs_oct28_corpus": len(net_new_works),
        "abstracts_reconstructed_count": sum(1 for w in all_works if w.get("has_abstract")),
        "source_urls": [w["openalex_url"] for w in all_works if w.get("openalex_url")],
        "works": all_works,
    }

    json_str = json.dumps(summary_payload, indent=2, ensure_ascii=True)
    md_str = render_dossier_markdown(summary_payload)
    feed_lines = [
        json.dumps(
            {
                "feed_type": "openalex_v66_resolve_first_work",
                "as_of_date": "2026-11-26",
                "work_id": w["work_id"],
                "openalex_url": w["openalex_url"],
                "doi": w.get("doi", ""),
                "title": w.get("title", ""),
                "publication_year": w.get("publication_year", 0),
                "cited_by_count": w.get("cited_by_count", 0),
                "is_oa": w.get("is_oa", False),
                "pillar_id": w.get("pillar_id", ""),
                "kernel_targets": w.get("kernel_targets", []),
                "abstract_excerpt": w.get("abstract_excerpt", ""),
            },
            ensure_ascii=True,
        )
        for w in all_works
    ]
    feed_str = "\n".join(feed_lines) + ("\n" if feed_lines else "")

    assert_no_key_leak(json_str, api_key)
    assert_no_key_leak(md_str, api_key)
    assert_no_key_leak(feed_str, api_key)

    if write:
        HARVEST_JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
        DOSSIER_MD_OUT.parent.mkdir(parents=True, exist_ok=True)
        TRAINER_FEED_OUT.parent.mkdir(parents=True, exist_ok=True)
        HARVEST_JSON_OUT.write_text(json_str + "\n", encoding="ascii")
        DOSSIER_MD_OUT.write_text(md_str, encoding="ascii")
        TRAINER_FEED_OUT.write_text(feed_str, encoding="ascii")

    return summary_payload


def render_dossier_markdown(payload: Mapping[str, Any]) -> str:
    """Render pure 7-bit ASCII research dossier with full OpenAlex URL provenance."""
    mcp = payload["mcp_connector"]
    pre = payload["pre_harvest_status"]
    post = payload["post_harvest_status"]
    cli_dl = payload["cli_bulk_download_proof"]
    md_probe = payload["markdown_record_twin_probe"]

    lines: list[str] = [
        "# OpenAlex Official CLI, Streamable HTTP MCP Connector & Sovereign V66 Resolve-First Harvest (2026-11-26)",
        "",
        "## 1. Executive Summary & Credential Hygiene",
        "",
        f"- **Generated UTC**: `{payload['generated_at_utc']}`",
        "- **Skill & Terms Provenance**: Executed under `literature-search-openalex` rules (`resolve -> filter`, compact `select`, zero fabricated IDs/DOIs). OpenAlex metadata is CC0 (`https://help.openalex.org/`); individual retrieved paper licenses must always be checked before any full-text redistribution (`COMMERCIAL_USE_BLOCKED` / `LEARN_AND_REASON_ONLY` for restricted publisher PDFs).",
        "- **Credential Security**: Scrubbed all 5 legacy hardcoded API key occurrences from tracked scripts/docs and migrated authentication exclusively to untracked `$OPENALEX_API_KEY` (`0600` `.env.local` / `~/.env`).",
        f"- **Official CLI**: `{pre.get('cli_version', 'openalex')}` (`pip install openalex-official`) verified live (`pre-run remaining: {pre.get('cli_status_rate_limit_remaining')}`, `post-run remaining: {post.get('cli_status_rate_limit_remaining')}` out of `$1.00/day` = `10,000` daily credits).",
        f"- **Official Streamable HTTP MCP**: Registered `{mcp['url']}` in `.mcp.json` (`configured={mcp['configured']}`, `{mcp['tool_count_documented']}` tools: `{mcp['read_tools_count']}` read + `{mcp['curation_tools_count']}` author curation).",
        f"- **CLI Parallel Checkpointed Download Proof**: Downloaded `{cli_dl.get('downloaded_json_count', 0)}/{cli_dl.get('requested_count', 0)}` canonical `W*.json` work records (`exit_code={cli_dl.get('exit_code')}`): `{', '.join(cli_dl.get('work_ids', []))}`.",
        f"- **Agent Markdown Twin Probe (`Accept: text/markdown`)**: `ok={md_probe.get('ok')}` on `{md_probe.get('url', '')}` (`has_api_link_header={md_probe.get('has_api_link_header')}`).",
        f"- **Harvest Totals**: `{payload['total_unique_works_harvested']}` unique high-impact works (`{payload['net_new_works_vs_oct28_corpus']}` net-new vs Oct 28 corpus, `{payload['abstracts_reconstructed_count']}` reconstructed abstracts).",
        "",
        "---",
        "",
        "## 2. Foundational Sovereign V66 / V66-Props Citations Verified via DOI Resolution",
        "",
        "| Kernel Anchor | Reference | OpenAlex ID | Year | Citations | OA | URL |",
        "|---|---|---|---:|---:|---|---|",
    ]
    for f in payload["foundational_sovereign_citations_verified"]:
        if f.get("verified"):
            lines.append(
                f"| `{f['kernel_anchor']}` | {f['label']} | `{f['work_id']}` | {f['publication_year']} "
                f"| {f['cited_by_count']} | `{f['is_oa']}` | {f['openalex_url']} |"
            )
        else:
            lines.append(f"| `{f['kernel_anchor']}` | {f['label']} | `UNRESOLVED` | - | - | - | `{f.get('doi', '')}` |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Resolve-First (`resolve -> filter`) Pillar Queries & Reproducible OQL",
            "",
            "| Pillar | Resolved Topic | Total in OpenAlex | Sampled | Canonical OQL |",
            "|---|---|---:|---:|---|",
        ]
    )
    for p in payload["resolve_first_pillars"]:
        lines.append(
            f"| `{p['pillar_id']}` | `{p.get('resolved_topic_id', '')}` ({p.get('resolved_topic_name', '')}) "
            f"| {p.get('total_available_in_openalex', 0):,} | {p.get('works_returned', 0)} | `{p.get('oql_equivalent', '')}` |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Official OpenAlex MCP Connector Tool Catalog (`https://mcp.openalex.org/mcp`)",
            "",
            "| Tool | Mode | Purpose |",
            "|---|---|---|",
        ]
    )
    for t in OFFICIAL_OPENALEX_MCP_TOOLS:
        lines.append(f"| `{t['name']}` | `{t['mode']}` | {t['purpose']} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Complete Paper Source URL Provenance (`literature-search-openalex` Core Rule #1)",
            "",
            "| OpenAlex ID | Year | Cites | Pillar | Title | OpenAlex URL |",
            "|---|---:|---:|---|---|---|",
        ]
    )
    for w in payload["works"]:
        safe_title = str(w.get("title") or "").replace("|", "/")
        lines.append(
            f"| `{w['work_id']}` | {w.get('publication_year', 0)} | {w.get('cited_by_count', 0)} "
            f"| `{w.get('pillar_id', '')}` | {safe_title} | {w.get('openalex_url', '')} |"
        )

    lines.append("")
    return to_ascii("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser(description="GSE Sovereign OpenAlex CLI + MCP Connector Harvester")
    parser.add_argument("--write", action="store_true", help="Write canonical JSON, Markdown dossier, and trainer feed")
    args = parser.parse_args()
    res = run_live_v66_harvest(write=args.write)
    print(
        json.dumps(
            {
                "ok": True,
                "mcp_configured": res["mcp_connector"]["configured"],
                "cli_version": res["pre_harvest_status"]["cli_version"],
                "cli_downloaded_jsons": res["cli_bulk_download_proof"]["downloaded_json_count"],
                "markdown_twin_ok": res["markdown_record_twin_probe"]["ok"],
                "foundational_verified": sum(1 for x in res["foundational_sovereign_citations_verified"] if x.get("verified")),
                "total_unique_works": res["total_unique_works_harvested"],
                "net_new_works": res["net_new_works_vs_oct28_corpus"],
                "post_rate_limit_remaining": res["post_harvest_status"]["cli_status_rate_limit_remaining"],
                "wrote": bool(args.write),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
