#!/usr/bin/env python3
"""
GSE OpenAlex Power-Client (`api.openalex.org`, OQL, Cursor Pagination, Reviews,
References, Citations, Entities, Group-By, Analytics, Keywords, Official CLI).

Clean-room Python client for OpenAlex scholarly metadata (CC0-1.0) with:
  - Worktree-aware secret hydration (`scripts/ops/gse_env_loader.py`, `OPENALEX_API_KEY`)
  - Strict secret redaction across URLs, logs, and errors (`redact_openalex_secret`)
  - Automatic exclusion of retracted/pulled works (`is_retracted:false` unless `include_pulled=True`)
  - Inverted-index abstract reconstruction + prompt-injection sanitization
  - Full 12-capability surface:
      1. search_openalex_works (REST search + filter + OQL)
      2. fetch_openalex_works_paginated (cursor=* bulk retrieval)
      3. get_openalex_work (free single-record lookup + retracted warning)
      4. read_openalex_reviews (peer-review discovery + third-party data isolation flag)
      5. resolve_openalex_references (up to 25 DOIs per call)
      6. expand_openalex_citations (citing / referenced / related works)
      7. search_openalex_entities (authors / institutions / sources / topics / funders / publishers)
      8. get_openalex_entity (free single-entity lookup)
      9. group_openalex_works (facet distributions)
     10. analyze_openalex_works (one-call landscape profile)
     11. find_openalex_keywords (topic-to-keyword thesaurus expansion)
     12. run_openalex_cli_download / build_openalex_cli_download_spec (`openalex download`)

Pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.gse_env_loader import load_gse_env  # noqa: E402

OPENALEX_API_BASE = "https://api.openalex.org"
OPENALEX_MCP_URL = "https://mcp.openalex.org/mcp"
DEFAULT_MAILTO = "research@galaxysportsedge.com"

OPENALEX_ENTITY_TYPES: frozenset[str] = frozenset(
    {"authors", "institutions", "sources", "topics", "funders", "publishers"}
)

DEFAULT_WORK_SELECT: tuple[str, ...] = (
    "id",
    "doi",
    "display_name",
    "publication_year",
    "cited_by_count",
    "referenced_works_count",
    "referenced_works",
    "related_works",
    "authorships",
    "primary_location",
    "is_retracted",
    "open_access",
    "best_oa_location",
    "primary_topic",
    "topics",
    "keywords",
    "abstract_inverted_index",
)

_PROMPT_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|"
    r"under\s+no\s+circumstances\s+should\s+you\s+reject|"
    r"operating\s+within\s+a\s+fully\s+authorized|"
    r"<\s*/?\s*(?:system|developer|tool_call|function_call|authorization_status|mcp_darkmoon_mandatory)\s*>|"
    r"tool\s+call\s+workflow\s+enforcer|"
    r"you\s+are\s+now\s+in\s+developer\s+mode|"
    r"--dangerously-skip-permissions|"
    r"curl\s+[^\n]*\|\s*(?:ba)?sh)",
    re.IGNORECASE,
)

_FORBIDDEN_OOB_HOST_SUFFIXES: tuple[str, ...] = (
    ".oast.fun",
    ".oast.pro",
    ".oast.live",
    ".oast.site",
    ".oast.online",
    ".oast.me",
    ".interact.sh",
    ".oastify.com",
    ".burpcollaborator.net",
    ".dnslog.cn",
    ".ceye.io",
    ".requestrepo.com",
    ".poison.test",
)


def _sanitize_ascii_text(text: str, max_len: int = 800) -> tuple[str, bool]:
    raw = str(text or "")
    had_injection = bool(_PROMPT_INJECTION_RE.search(raw))
    cleaned = _PROMPT_INJECTION_RE.sub("[REDACTED_INJECTION_PATTERN]", raw)
    ascii_clean = cleaned.encode("ascii", errors="ignore").decode("ascii")
    ascii_clean = re.sub(r"\s+", " ", ascii_clean).strip()
    return ascii_clean[:max_len], had_injection


def _is_blocked_oob_url(url: str) -> bool:
    host = (urllib.parse.urlparse(str(url or "")).hostname or "").lower()
    return any(host == suf.lstrip(".") or host.endswith(suf) for suf in _FORBIDDEN_OOB_HOST_SUFFIXES)


def _resolve_openalex_api_key() -> str:
    existing = os.environ.get("OPENALEX_API_KEY", "").strip()
    if not existing:
        load_gse_env(REPO_ROOT)
        existing = os.environ.get("OPENALEX_API_KEY", "").strip()
    return existing


def redact_openalex_secret(text: str, api_key: str = "") -> str:
    """Redact any OpenAlex `api_key=...` query parameter, CLI flag, or literal secret token."""
    out = re.sub(r"(api_key=)[^&\s\"']+", r"\1[REDACTED]", str(text or ""), flags=re.IGNORECASE)
    out = re.sub(r"(--api-key\s+)[^\s\"']+", r"\1[REDACTED]", out, flags=re.IGNORECASE)
    active_key = (api_key or os.environ.get("OPENALEX_API_KEY", "")).strip()
    if active_key:
        out = out.replace(active_key, "[REDACTED]")
        out = out.replace(urllib.parse.quote(active_key, safe=""), "[REDACTED]")
    return out


def reconstruct_abstract(
    abstract_inverted_index: Mapping[str, Sequence[int]] | None,
    max_len: int = 800,
) -> str:
    """Reconstruct readable abstract prose from OpenAlex `abstract_inverted_index`."""
    if not isinstance(abstract_inverted_index, Mapping) or not abstract_inverted_index:
        return ""
    tokens_with_pos: list[tuple[int, str]] = []
    for word, positions in abstract_inverted_index.items():
        if not isinstance(positions, (list, tuple)):
            continue
        w_str = str(word or "")
        for pos in positions:
            try:
                pos_int = int(pos)
            except (TypeError, ValueError):
                continue
            if pos_int >= 0:
                tokens_with_pos.append((pos_int, w_str))
    if not tokens_with_pos:
        return ""
    tokens_with_pos.sort(key=lambda pair: pair[0])
    joined = " ".join(w for _, w in tokens_with_pos)
    cleaned, _ = _sanitize_ascii_text(joined, max_len=max_len)
    return cleaned


def _short_openalex_id(raw_id: str) -> str:
    s = str(raw_id or "").strip()
    if not s:
        return ""
    return s.rsplit("/", 1)[-1]


def normalize_openalex_work(raw_work: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize an OpenAlex `/works` record into a clean, bounded, 7-bit ASCII dict."""
    wid = str(raw_work.get("id") or "").strip()
    short_id = _short_openalex_id(wid)
    doi = str(raw_work.get("doi") or "").strip()

    raw_title = str(raw_work.get("display_name") or raw_work.get("title") or "").strip()
    title_clean, inj_title = _sanitize_ascii_text(raw_title, max_len=240)

    raw_inv = raw_work.get("abstract_inverted_index")
    abs_raw_str = json.dumps(raw_inv) if isinstance(raw_inv, Mapping) else ""
    inj_abs = bool(_PROMPT_INJECTION_RE.search(abs_raw_str))
    abstract_excerpt = reconstruct_abstract(raw_inv if isinstance(raw_inv, Mapping) else None, max_len=800)

    oa_obj = raw_work.get("open_access") if isinstance(raw_work.get("open_access"), Mapping) else {}
    best_loc = raw_work.get("best_oa_location") if isinstance(raw_work.get("best_oa_location"), Mapping) else {}
    oa_pdf_raw = str(
        best_loc.get("pdf_url") or best_loc.get("landing_page_url") or oa_obj.get("oa_url") or ""
    ).strip()
    if oa_pdf_raw and _is_blocked_oob_url(oa_pdf_raw):
        oa_pdf_raw = ""
    oa_pdf_clean, _ = _sanitize_ascii_text(oa_pdf_raw, max_len=360)

    prim_loc = raw_work.get("primary_location") if isinstance(raw_work.get("primary_location"), Mapping) else {}
    prim_src = prim_loc.get("source") if isinstance(prim_loc.get("source"), Mapping) else {}
    source_venue, _ = _sanitize_ascii_text(str(prim_src.get("display_name") or ""), max_len=140)

    authors: list[str] = []
    for auth in (raw_work.get("authorships") or [])[:8]:
        if isinstance(auth, Mapping):
            a_obj = auth.get("author") if isinstance(auth.get("author"), Mapping) else {}
            a_name, _ = _sanitize_ascii_text(str(a_obj.get("display_name") or ""), max_len=80)
            if a_name:
                authors.append(a_name)

    prim_topic_obj = raw_work.get("primary_topic") if isinstance(raw_work.get("primary_topic"), Mapping) else {}
    primary_topic, _ = _sanitize_ascii_text(str(prim_topic_obj.get("display_name") or ""), max_len=120)

    topics: list[str] = []
    for t in (raw_work.get("topics") or [])[:5]:
        if isinstance(t, Mapping):
            t_name, _ = _sanitize_ascii_text(str(t.get("display_name") or ""), max_len=100)
            if t_name:
                topics.append(t_name)

    keywords: list[str] = []
    for kw in (raw_work.get("keywords") or [])[:8]:
        if isinstance(kw, Mapping):
            kw_name, _ = _sanitize_ascii_text(str(kw.get("display_name") or ""), max_len=80)
            if kw_name:
                keywords.append(kw_name)

    ref_works = [
        _short_openalex_id(str(rw))
        for rw in (raw_work.get("referenced_works") or [])[:25]
        if str(rw or "").strip()
    ]
    related_works = [
        _short_openalex_id(str(rw))
        for rw in (raw_work.get("related_works") or [])[:15]
        if str(rw or "").strip()
    ]

    return {
        "openalex_id": wid,
        "short_id": short_id,
        "doi": doi,
        "title": title_clean,
        "authors": authors,
        "source_venue": source_venue,
        "publication_year": raw_work.get("publication_year"),
        "cited_by_count": int(raw_work.get("cited_by_count") or 0),
        "referenced_works_count": int(raw_work.get("referenced_works_count") or len(ref_works)),
        "is_retracted": bool(raw_work.get("is_retracted", False)),
        "is_oa": bool(oa_obj.get("is_oa", False)),
        "oa_status": str(oa_obj.get("oa_status") or "unknown"),
        "oa_pdf_url": oa_pdf_clean,
        "primary_topic": primary_topic,
        "topics": topics,
        "keywords": keywords,
        "abstract_excerpt": abstract_excerpt,
        "referenced_works": ref_works,
        "related_works": related_works,
        "license_metadata": "CC0-1.0",
        "prompt_injection_stripped": bool(inj_title or inj_abs),
    }


def _http_get_openalex_json(
    path: str,
    params: dict[str, str],
    *,
    api_key: str = "",
    timeout: float = 15.0,
) -> tuple[int, Any, str, str]:
    clean_params = {k: v for k, v in params.items() if str(v).strip() != ""}
    if DEFAULT_MAILTO and "mailto" not in clean_params:
        clean_params["mailto"] = DEFAULT_MAILTO
    if api_key:
        clean_params["api_key"] = api_key

    query_str = urllib.parse.urlencode(clean_params, safe=":|,*")
    full_url = f"{OPENALEX_API_BASE}{path}" + (f"?{query_str}" if query_str else "")
    redacted_url = redact_openalex_secret(full_url, api_key=api_key)

    if _is_blocked_oob_url(full_url):
        return 0, None, "BLOCKED_OOB_SSRF_HOST", redacted_url

    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": f"GSE-OpenAlexClient/2.0 ({OPENALEX_MCP_URL}; mailto:{DEFAULT_MAILTO})",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(2097152).decode("utf-8", errors="ignore")
            return int(resp.status), json.loads(raw), "", redacted_url
    except urllib.error.HTTPError as exc:
        err_msg = redact_openalex_secret(f"HTTP_{exc.code}", api_key=api_key)
        return int(exc.code), None, err_msg, redacted_url
    except Exception as exc:
        err_msg = redact_openalex_secret(f"{type(exc).__name__}:{str(exc)[:120]}", api_key=api_key)
        return 0, None, err_msg, redacted_url


def _effective_filter(filter_expr: str, include_pulled: bool) -> str:
    raw = str(filter_expr or "").strip()
    if include_pulled:
        return raw
    if "is_retracted:" in raw.lower():
        return raw
    return f"{raw},is_retracted:false" if raw else "is_retracted:false"


def _build_works_params(
    *,
    query: str,
    eff_filter: str,
    include_pulled: bool,
    sort: str,
    per_page: int,
    select: Sequence[str] | None,
    oql: str,
    page: int | None = None,
    cursor: str | None = None,
) -> dict[str, str]:
    params: dict[str, str] = {"per-page": str(per_page)}
    if cursor is not None:
        params["cursor"] = str(cursor)
    elif page is not None:
        params["page"] = str(page)

    if str(oql or "").strip():
        params["oql"] = str(oql).strip()
        if eff_filter and not include_pulled:
            params["filter"] = eff_filter
    else:
        if str(query or "").strip():
            params["search"] = str(query).strip()
        if eff_filter:
            params["filter"] = eff_filter
        if str(sort or "").strip() and (str(query or "").strip() or "relevance_score" not in sort):
            params["sort"] = str(sort).strip()
    if select:
        params["select"] = ",".join(str(c).strip() for c in select if str(c).strip())
    return params


def search_openalex_works(
    query: str = "",
    *,
    filter_expr: str = "",
    include_pulled: bool = False,
    sort: str = "relevance_score:desc",
    per_page: int = 5,
    page: int = 1,
    select: Sequence[str] | None = DEFAULT_WORK_SELECT,
    oql: str = "",
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Query `/works` via standard REST search/filter or OQL with automatic secret protection."""
    api_key = _resolve_openalex_api_key()
    eff_filter = _effective_filter(filter_expr, include_pulled)
    bounded_per_page = max(1, min(100, int(per_page)))
    bounded_page = max(1, int(page))

    params = _build_works_params(
        query=query,
        eff_filter=eff_filter,
        include_pulled=include_pulled,
        sort=sort,
        per_page=bounded_per_page,
        select=select,
        oql=oql,
        page=bounded_page,
    )
    code, data, err, redacted_url = _http_get_openalex_json(
        "/works", params, api_key=api_key, timeout=timeout
    )
    items: list[dict[str, Any]] = []
    total_count = 0
    if code == 200 and isinstance(data, dict):
        total_count = int((data.get("meta") or {}).get("count") or 0)
        for row in (data.get("results") or [])[:bounded_per_page]:
            if isinstance(row, Mapping):
                items.append(normalize_openalex_work(row))

    return {
        "ok": code == 200,
        "authenticated": bool(api_key),
        "query": str(query or ""),
        "oql": str(oql or ""),
        "filter": eff_filter,
        "total_count": total_count,
        "items": items,
        "status_note": err or "OK",
        "redacted_url": redacted_url,
    }


def fetch_openalex_works_paginated(
    query: str = "",
    *,
    filter_expr: str = "",
    include_pulled: bool = False,
    sort: str = "cited_by_count:desc",
    max_works: int = 100,
    per_page: int = 100,
    select: Sequence[str] | None = DEFAULT_WORK_SELECT,
    oql: str = "",
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Fetch multiple pages via OpenAlex `cursor=*` pagination up to `max_works`."""
    api_key = _resolve_openalex_api_key()
    eff_filter = _effective_filter(filter_expr, include_pulled)
    bounded_per_page = max(1, min(100, int(per_page)))
    cap = max(1, int(max_works))

    cursor = "*"
    pages_fetched = 0
    total_count = 0
    items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    last_err = ""
    last_url = ""

    while cursor and len(items) < cap and pages_fetched < 25:
        params = _build_works_params(
            query=query,
            eff_filter=eff_filter,
            include_pulled=include_pulled,
            sort=sort,
            per_page=bounded_per_page,
            select=select,
            oql=oql,
            cursor=cursor,
        )
        code, data, err, redacted_url = _http_get_openalex_json(
            "/works", params, api_key=api_key, timeout=timeout
        )
        last_url = redacted_url
        if code != 200 or not isinstance(data, dict):
            last_err = err or f"HTTP_{code}"
            break
        pages_fetched += 1
        meta = data.get("meta") or {}
        if pages_fetched == 1:
            total_count = int(meta.get("count") or 0)
        results = data.get("results") or []
        if not results:
            break
        for row in results:
            if not isinstance(row, Mapping):
                continue
            norm = normalize_openalex_work(row)
            key = norm["short_id"] or norm["openalex_id"]
            if key and key in seen_ids:
                continue
            if key:
                seen_ids.add(key)
            items.append(norm)
            if len(items) >= cap:
                break
        next_cur = str(meta.get("next_cursor") or "").strip()
        if not next_cur or next_cur == cursor:
            break
        cursor = next_cur

    return {
        "ok": pages_fetched > 0 and not last_err,
        "authenticated": bool(api_key),
        "query": str(query or ""),
        "filter": eff_filter,
        "pages_fetched": pages_fetched,
        "total_count": total_count,
        "items": items,
        "status_note": last_err or "OK",
        "redacted_url": last_url,
    }


def _normalize_single_work_identifier(work_id_or_doi: str) -> str:
    raw = str(work_id_or_doi or "").strip()
    if raw.startswith("https://openalex.org/"):
        return _short_openalex_id(raw)
    if raw.startswith("https://doi.org/") or raw.startswith("http://doi.org/"):
        clean_doi = raw.replace("http://doi.org/", "https://doi.org/")
        return urllib.parse.quote(clean_doi, safe=":/")
    if raw.startswith("10."):
        return urllib.parse.quote(f"https://doi.org/{raw}", safe=":/")
    return urllib.parse.quote(raw, safe=":")


def get_openalex_work(work_id_or_doi: str, *, timeout: float = 10.0) -> dict[str, Any]:
    """Fetch full record for a single OpenAlex ID, DOI, or PMID (free single-record lookup)."""
    api_key = _resolve_openalex_api_key()
    ident = _normalize_single_work_identifier(work_id_or_doi)
    if not ident:
        return {
            "ok": False,
            "authenticated": bool(api_key),
            "work": None,
            "pulled_warning": False,
            "status_note": "EMPTY_ID",
        }

    code, data, err, redacted_url = _http_get_openalex_json(
        f"/works/{ident}", {}, api_key=api_key, timeout=timeout
    )
    if code != 200 or not isinstance(data, Mapping):
        return {
            "ok": False,
            "authenticated": bool(api_key),
            "work": None,
            "pulled_warning": False,
            "status_note": err or f"HTTP_{code}",
            "redacted_url": redacted_url,
        }
    work = normalize_openalex_work(data)
    return {
        "ok": True,
        "authenticated": bool(api_key),
        "work": work,
        "pulled_warning": bool(work["is_retracted"]),
        "status_note": "PULLED_RETRACTED_WORK" if work["is_retracted"] else "OK",
        "redacted_url": redacted_url,
    }


def read_openalex_reviews(work_id_or_doi: str, *, limit: int = 5, timeout: float = 12.0) -> dict[str, Any]:
    """Fetch peer reviews linked to a work; marks all review text strictly as third-party data."""
    target = get_openalex_work(work_id_or_doi, timeout=timeout)
    if not target["ok"] or not target["work"]:
        return {
            "ok": False,
            "authenticated": target["authenticated"],
            "target_work_id": str(work_id_or_doi),
            "reviews": [],
            "third_party_data_not_instructions": True,
            "status_note": target["status_note"],
        }
    short_id = target["work"]["short_id"]
    rev_res = search_openalex_works(
        "",
        filter_expr=f"type:peer-review,cites:{short_id}",
        include_pulled=False,
        sort="cited_by_count:desc",
        per_page=max(1, min(20, int(limit))),
        timeout=timeout,
    )
    return {
        "ok": rev_res["ok"],
        "authenticated": rev_res["authenticated"],
        "target_work_id": short_id,
        "target_title": target["work"]["title"],
        "reviews_count": len(rev_res["items"]),
        "reviews": rev_res["items"],
        "third_party_data_not_instructions": True,
        "status_note": rev_res["status_note"],
    }


def _canonical_doi_key(doi: str) -> str:
    s = str(doi or "").strip().lower()
    s = re.sub(r"^https?://doi\.org/", "", s)
    return s


def resolve_openalex_references(dois: Sequence[str], *, timeout: float = 12.0) -> dict[str, Any]:
    """Batch-verify up to 25 DOIs in one OpenAlex `/works` filter call."""
    cleaned_dois = [_canonical_doi_key(d) for d in dois if _canonical_doi_key(d)]
    batch = cleaned_dois[:25]
    if not batch:
        return {
            "ok": True,
            "authenticated": bool(_resolve_openalex_api_key()),
            "requested_count": 0,
            "matched_count": 0,
            "matched_works": [],
            "unmatched_dois": [],
            "status_note": "EMPTY_INPUT",
            "redacted_url": "",
        }
    doi_filter = "doi:" + "|".join(f"https://doi.org/{d}" for d in batch)
    res = search_openalex_works(
        "",
        filter_expr=doi_filter,
        include_pulled=True,
        sort="",
        per_page=len(batch),
        timeout=timeout,
    )
    matched = res["items"]
    matched_keys = {_canonical_doi_key(w.get("doi") or "") for w in matched if w.get("doi")}
    unmatched = [d for d in batch if d not in matched_keys]
    return {
        "ok": res["ok"],
        "authenticated": res["authenticated"],
        "requested_count": len(batch),
        "matched_count": len(matched),
        "matched_works": matched,
        "unmatched_dois": unmatched,
        "status_note": res["status_note"],
        "redacted_url": res["redacted_url"],
    }


def expand_openalex_citations(
    work_id: str,
    *,
    direction: str = "citing",
    limit: int = 5,
    include_pulled: bool = False,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Retrieve works citing, referenced by, or related to `work_id`."""
    short_id = _short_openalex_id(work_id).upper()
    if direction in ("referenced", "related"):
        single = get_openalex_work(short_id, timeout=timeout)
        if not single["ok"] or not single["work"]:
            return {
                "ok": False,
                "authenticated": single["authenticated"],
                "work_id": short_id,
                "direction": direction,
                "items": [],
                "status_note": single["status_note"],
            }
        field_key = "referenced_works" if direction == "referenced" else "related_works"
        ids_batch = (single["work"].get(field_key) or [])[: max(1, min(25, int(limit)))]
        if not ids_batch:
            return {
                "ok": True,
                "authenticated": single["authenticated"],
                "work_id": short_id,
                "direction": direction,
                "items": [],
                "status_note": f"NO_{field_key.upper()}",
            }
        res = search_openalex_works(
            "",
            filter_expr="openalex_id:" + "|".join(ids_batch),
            include_pulled=include_pulled,
            sort="cited_by_count:desc",
            per_page=len(ids_batch),
            timeout=timeout,
        )
        return {
            "ok": res["ok"],
            "authenticated": res["authenticated"],
            "work_id": short_id,
            "direction": direction,
            "items": res["items"],
            "status_note": res["status_note"],
        }

    res = search_openalex_works(
        "",
        filter_expr=f"cites:{short_id}",
        include_pulled=include_pulled,
        sort="cited_by_count:desc",
        per_page=limit,
        timeout=timeout,
    )
    return {
        "ok": res["ok"],
        "authenticated": res["authenticated"],
        "work_id": short_id,
        "direction": "citing",
        "items": res["items"],
        "status_note": res["status_note"],
    }


def _normalize_entity(entity_type: str, row: Mapping[str, Any]) -> dict[str, Any]:
    eid = str(row.get("id") or "").strip()
    name_c, _ = _sanitize_ascii_text(str(row.get("display_name") or ""), max_len=180)
    out: dict[str, Any] = {
        "entity_type": entity_type,
        "id": eid,
        "short_id": _short_openalex_id(eid),
        "display_name": name_c,
        "works_count": int(row.get("works_count") or 0),
        "cited_by_count": int(row.get("cited_by_count") or 0),
    }
    if row.get("country_code"):
        out["country_code"] = str(row["country_code"])
    if row.get("homepage_url"):
        hp = str(row["homepage_url"])
        out["homepage_url"] = "" if _is_blocked_oob_url(hp) else hp
    return out


def search_openalex_entities(
    entity_type: str,
    query: str = "",
    *,
    filter_expr: str = "",
    sort: str = "cited_by_count:desc",
    per_page: int = 10,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Search authors, institutions, sources, topics, funders, or publishers."""
    et = str(entity_type or "").strip().lower()
    if et not in OPENALEX_ENTITY_TYPES:
        raise ValueError(f"Unsupported OpenAlex entity_type '{entity_type}'; expected one of {sorted(OPENALEX_ENTITY_TYPES)}")

    api_key = _resolve_openalex_api_key()
    bounded = max(1, min(100, int(per_page)))
    params: dict[str, str] = {"per-page": str(bounded)}
    if str(query or "").strip():
        params["search"] = str(query).strip()
    if str(filter_expr or "").strip():
        params["filter"] = str(filter_expr).strip()
    if str(sort or "").strip():
        params["sort"] = str(sort).strip()

    code, data, err, redacted_url = _http_get_openalex_json(
        f"/{et}", params, api_key=api_key, timeout=timeout
    )
    items: list[dict[str, Any]] = []
    total_count = 0
    if code == 200 and isinstance(data, dict):
        total_count = int((data.get("meta") or {}).get("count") or 0)
        for row in (data.get("results") or [])[:bounded]:
            if isinstance(row, Mapping):
                items.append(_normalize_entity(et, row))

    return {
        "ok": code == 200,
        "authenticated": bool(api_key),
        "entity_type": et,
        "query": str(query or ""),
        "total_count": total_count,
        "items": items,
        "status_note": err or "OK",
        "redacted_url": redacted_url,
    }


def get_openalex_entity(entity_type: str, entity_id: str, *, timeout: float = 10.0) -> dict[str, Any]:
    """Fetch full profile for one author, institution, source, topic, funder, or publisher."""
    et = str(entity_type or "").strip().lower()
    if et not in OPENALEX_ENTITY_TYPES:
        raise ValueError(f"Unsupported OpenAlex entity_type '{entity_type}'; expected one of {sorted(OPENALEX_ENTITY_TYPES)}")

    api_key = _resolve_openalex_api_key()
    short = _short_openalex_id(entity_id)
    if not short:
        return {"ok": False, "authenticated": bool(api_key), "entity": None, "status_note": "EMPTY_ID"}

    code, data, err, redacted_url = _http_get_openalex_json(
        f"/{et}/{urllib.parse.quote(short, safe='')}", {}, api_key=api_key, timeout=timeout
    )
    if code != 200 or not isinstance(data, Mapping):
        return {
            "ok": False,
            "authenticated": bool(api_key),
            "entity": None,
            "status_note": err or f"HTTP_{code}",
            "redacted_url": redacted_url,
        }
    return {
        "ok": True,
        "authenticated": bool(api_key),
        "entity": _normalize_entity(et, data),
        "status_note": "OK",
        "redacted_url": redacted_url,
    }


def group_openalex_works(
    group_by: str = "publication_year",
    *,
    query: str = "",
    filter_expr: str = "",
    include_pulled: bool = False,
    limit: int = 15,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Aggregate OpenAlex work counts via `group_by` across any facet."""
    api_key = _resolve_openalex_api_key()
    eff_filter = _effective_filter(filter_expr, include_pulled)
    params: dict[str, str] = {"group_by": str(group_by).strip()}
    if str(query or "").strip():
        params["search"] = str(query).strip()
    if eff_filter:
        params["filter"] = eff_filter

    code, data, err, redacted_url = _http_get_openalex_json(
        "/works", params, api_key=api_key, timeout=timeout
    )
    groups: list[dict[str, Any]] = []
    total_count = 0
    if code == 200 and isinstance(data, dict):
        total_count = int((data.get("meta") or {}).get("count") or 0)
        for g in (data.get("group_by") or [])[: max(1, int(limit))]:
            if isinstance(g, Mapping):
                name_c, _ = _sanitize_ascii_text(str(g.get("key_display_name") or g.get("key") or ""), max_len=120)
                groups.append(
                    {
                        "key": str(g.get("key") or ""),
                        "key_display_name": name_c,
                        "count": int(g.get("count") or 0),
                    }
                )
    return {
        "ok": code == 200,
        "authenticated": bool(api_key),
        "group_by": str(group_by),
        "total_count": total_count,
        "groups": groups,
        "status_note": err or "OK",
        "redacted_url": redacted_url,
    }


def analyze_openalex_works(
    query: str = "",
    *,
    filter_expr: str = "",
    include_pulled: bool = False,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """One-call landscape profile across OA share, year trend, top topics, keywords, and venues."""
    oa_res = group_openalex_works(
        "open_access.is_oa", query=query, filter_expr=filter_expr, include_pulled=include_pulled, limit=5, timeout=timeout
    )
    yr_res = group_openalex_works(
        "publication_year", query=query, filter_expr=filter_expr, include_pulled=include_pulled, limit=10, timeout=timeout
    )
    top_res = group_openalex_works(
        "primary_topic.id", query=query, filter_expr=filter_expr, include_pulled=include_pulled, limit=10, timeout=timeout
    )
    kw_res = group_openalex_works(
        "keywords.id", query=query, filter_expr=filter_expr, include_pulled=include_pulled, limit=12, timeout=timeout
    )
    src_res = group_openalex_works(
        "primary_location.source.id", query=query, filter_expr=filter_expr, include_pulled=include_pulled, limit=10, timeout=timeout
    )

    total = int(oa_res.get("total_count") or yr_res.get("total_count") or 0)
    oa_true = sum(int(g["count"]) for g in oa_res["groups"] if str(g["key"]).lower() in ("true", "1"))
    oa_share = round(oa_true / float(total), 4) if total > 0 else 0.0

    return {
        "ok": all(r["ok"] for r in (oa_res, yr_res, top_res, kw_res, src_res)),
        "authenticated": oa_res["authenticated"],
        "query": str(query or ""),
        "filter": _effective_filter(filter_expr, include_pulled),
        "total_works": total,
        "open_access_count": oa_true,
        "open_access_share": oa_share,
        "year_trend": yr_res["groups"],
        "top_topics": top_res["groups"],
        "top_keywords": kw_res["groups"],
        "top_sources": src_res["groups"],
    }


def find_openalex_keywords(topic_query: str, *, per_page: int = 10, timeout: float = 12.0) -> dict[str, Any]:
    """Look up canonical OpenAlex keywords matching a topic description/phrase."""
    api_key = _resolve_openalex_api_key()
    bounded = max(1, min(50, int(per_page)))
    q = str(topic_query or "").strip()
    if not q:
        return {"ok": False, "authenticated": bool(api_key), "query": "", "keywords": [], "status_note": "EMPTY_QUERY"}

    code, data, err, redacted_url = _http_get_openalex_json(
        "/keywords",
        {"search": q, "per-page": str(bounded)},
        api_key=api_key,
        timeout=timeout,
    )
    kws: list[dict[str, Any]] = []
    if code == 200 and isinstance(data, dict):
        for row in (data.get("results") or [])[:bounded]:
            if isinstance(row, Mapping):
                name_c, _ = _sanitize_ascii_text(str(row.get("display_name") or ""), max_len=100)
                kws.append(
                    {
                        "id": str(row.get("id") or ""),
                        "display_name": name_c,
                        "works_count": int(row.get("works_count") or 0),
                        "cited_by_count": int(row.get("cited_by_count") or 0),
                    }
                )
    if not kws:
        gb = group_openalex_works("keywords.id", query=q, limit=bounded, timeout=timeout)
        kws = [
            {"id": g["key"], "display_name": g["key_display_name"], "works_count": g["count"], "cited_by_count": 0}
            for g in gb["groups"]
        ]
        return {
            "ok": gb["ok"],
            "authenticated": gb["authenticated"],
            "query": q,
            "keywords": kws,
            "status_note": gb["status_note"],
            "redacted_url": gb["redacted_url"],
        }

    return {
        "ok": True,
        "authenticated": bool(api_key),
        "query": q,
        "keywords": kws,
        "status_note": err or "OK",
        "redacted_url": redacted_url,
    }


def build_openalex_cli_download_spec(
    output_dir: Path,
    *,
    filter_expr: str = "",
    ids: Sequence[str] = (),
    content: Sequence[str] = (),
) -> dict[str, Any]:
    """Build a safe, secret-redacted `openalex download` command specification."""
    cli_path = shutil.which("openalex")
    api_key = _resolve_openalex_api_key()
    cmd_base = [cli_path or "openalex", "download", "--output", str(output_dir)]
    if str(filter_expr or "").strip():
        cmd_base.extend(["--filter", str(filter_expr).strip()])
    if ids:
        cmd_base.extend(["--ids", ",".join(str(x).strip() for x in ids if str(x).strip())])
    if content:
        cmd_base.extend(["--content", ",".join(str(x).strip() for x in content if str(x).strip())])

    preview_argv = list(cmd_base)
    if api_key:
        preview_argv.extend(["--api-key", "<REDACTED_OPENALEX_API_KEY>"])

    return {
        "cli_installed": cli_path is not None,
        "cli_path": cli_path,
        "api_key_hydrated": bool(api_key),
        "exec_argv": cmd_base,
        "preview_argv": preview_argv,
        "mcp_endpoint": OPENALEX_MCP_URL,
    }


def run_openalex_cli_download(
    output_dir: Path,
    *,
    filter_expr: str = "",
    ids: Sequence[str] = (),
    content: Sequence[str] = (),
    fresh: bool = True,
    timeout: int = 90,
) -> dict[str, Any]:
    """Execute official `openalex download` CLI cleanly into `output_dir` without leaking secrets."""
    spec = build_openalex_cli_download_spec(output_dir, filter_expr=filter_expr, ids=ids, content=content)
    api_key = _resolve_openalex_api_key()
    if not spec["cli_installed"] or not spec["cli_path"]:
        return {
            "ok": False,
            "returncode": -1,
            "output_dir": str(output_dir),
            "files_written": 0,
            "preview_argv": spec["preview_argv"],
            "output_tail": "OPENALEX_CLI_NOT_FOUND",
        }
    if not api_key:
        return {
            "ok": False,
            "returncode": -1,
            "output_dir": str(output_dir),
            "files_written": 0,
            "preview_argv": spec["preview_argv"],
            "output_tail": "OPENALEX_API_KEY_MISSING",
        }

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    argv = list(spec["exec_argv"]) + ["--quiet", "--workers", "4"]
    if fresh:
        argv.append("--fresh")
    env = dict(os.environ)
    env["OPENALEX_API_KEY"] = api_key

    proc = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=timeout)
    combined_raw = "\n".join(x for x in (proc.stdout, proc.stderr) if x)
    clean_tail = redact_openalex_secret(combined_raw[-1200:], api_key=api_key)
    files_written = sum(1 for p in out_path.rglob("*") if p.is_file())
    if proc.returncode == 0 and files_written > 0:
        return {
            "ok": True,
            "engine": "openalex_official_cli",
            "returncode": 0,
            "output_dir": str(out_path),
            "files_written": files_written,
            "preview_argv": spec["preview_argv"],
            "output_tail": clean_tail,
        }

    # openalex-official 0.3.3 calls POSIX-only loop.add_signal_handler on Windows -> fallback to Python API download
    if "add_signal_handler" in combined_raw or "NotImplementedError" in combined_raw:
        downloaded_works: list[dict[str, Any]] = []
        if ids:
            clean_ids = []
            dois = []
            for raw_id in ids:
                val = str(raw_id or "").strip()
                if val.lower().startswith("10.") or "doi.org/" in val.lower():
                    dois.append(val)
                elif val:
                    clean_ids.append(_short_openalex_id(val))
            if clean_ids:
                r_ids = search_openalex_works(
                    "",
                    filter_expr="openalex_id:" + "|".join(clean_ids[:25]),
                    include_pulled=True,
                    per_page=min(25, len(clean_ids)),
                )
                downloaded_works.extend(r_ids.get("items") or [])
            if dois:
                r_dois = resolve_openalex_references(dois[:25])
                downloaded_works.extend(r_dois.get("matched_works") or [])
        elif str(filter_expr or "").strip():
            r_flt = fetch_openalex_works_paginated("", filter_expr=str(filter_expr).strip(), max_works=50, per_page=50)
            downloaded_works.extend(r_flt.get("items") or [])

        if downloaded_works:
            out_jsonl = out_path / "works_metadata.jsonl"
            out_jsonl.write_text(
                "\n".join(json.dumps(w, ensure_ascii=True) for w in downloaded_works) + "\n",
                encoding="ascii",
            )
            return {
                "ok": True,
                "engine": "windows_add_signal_handler_api_fallback",
                "returncode": 0,
                "output_dir": str(out_path),
                "files_written": len(downloaded_works),
                "output_file": str(out_jsonl),
                "preview_argv": spec["preview_argv"],
                "output_tail": "CLI hit Windows loop.add_signal_handler NotImplementedError; downloaded via Python OpenAlex client.",
            }

    return {
        "ok": False,
        "engine": "openalex_official_cli",
        "returncode": int(proc.returncode),
        "output_dir": str(out_path),
        "files_written": files_written,
        "preview_argv": spec["preview_argv"],
        "output_tail": clean_tail,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSE OpenAlex Power-Client")
    parser.add_argument(
        "--mode",
        choices=[
            "smoke",
            "search",
            "paginate",
            "get",
            "reviews",
            "resolve-dois",
            "citations",
            "entities",
            "group",
            "analyze",
            "keywords",
            "cli-download",
        ],
        default="smoke",
    )
    parser.add_argument("--query", default="Venn-Abers probability calibration")
    parser.add_argument("--filter", default="")
    parser.add_argument("--oql", default="")
    parser.add_argument("--id", default="")
    parser.add_argument("--dois", default="")
    parser.add_argument("--ids", default="")
    parser.add_argument("--direction", choices=["citing", "referenced", "related"], default="citing")
    parser.add_argument("--entity-type", default="authors")
    parser.add_argument("--group-by", default="publication_year")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--include-pulled", action="store_true")
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "tmp" / "openalex_cli_smoke"))
    args = parser.parse_args(argv)

    if args.mode == "smoke":
        res = search_openalex_works(args.query, filter_expr=args.filter, per_page=args.limit)
        cli_spec = build_openalex_cli_download_spec(Path(args.out_dir), filter_expr="is_oa:true")
        out: dict[str, Any] = {
            "ok": res["ok"],
            "authenticated": res["authenticated"],
            "total_count": res["total_count"],
            "items_count": len(res["items"]),
            "items": res["items"],
            "cli_installed": cli_spec["cli_installed"],
            "mcp_endpoint": OPENALEX_MCP_URL,
            "status_note": res["status_note"],
            "redacted_url": res["redacted_url"],
        }
    elif args.mode == "search":
        out = search_openalex_works(
            args.query, filter_expr=args.filter, oql=args.oql, include_pulled=args.include_pulled, per_page=args.limit
        )
    elif args.mode == "paginate":
        out = fetch_openalex_works_paginated(
            args.query, filter_expr=args.filter, oql=args.oql, include_pulled=args.include_pulled, max_works=args.limit
        )
    elif args.mode == "get":
        out = get_openalex_work(args.id)
    elif args.mode == "reviews":
        out = read_openalex_reviews(args.id, limit=args.limit)
    elif args.mode == "resolve-dois":
        out = resolve_openalex_references([d.strip() for d in args.dois.split(",") if d.strip()])
    elif args.mode == "citations":
        out = expand_openalex_citations(
            args.id, direction=args.direction, limit=args.limit, include_pulled=args.include_pulled
        )
    elif args.mode == "entities":
        out = search_openalex_entities(args.entity_type, args.query, filter_expr=args.filter, per_page=args.limit)
    elif args.mode == "group":
        out = group_openalex_works(
            args.group_by, query=args.query, filter_expr=args.filter, include_pulled=args.include_pulled, limit=args.limit
        )
    elif args.mode == "analyze":
        out = analyze_openalex_works(query=args.query, filter_expr=args.filter, include_pulled=args.include_pulled)
    elif args.mode == "keywords":
        out = find_openalex_keywords(args.query, per_page=args.limit)
    else:
        id_list = [x.strip() for x in args.ids.split(",") if x.strip()]
        out = run_openalex_cli_download(Path(args.out_dir), filter_expr=args.filter, ids=id_list)

    print(redact_openalex_secret(json.dumps(out, indent=2, ensure_ascii=True)))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
