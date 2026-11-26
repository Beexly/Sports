#!/usr/bin/env python3
"""
GSE OpenAlex Power-Client (`api.openalex.org`, OQL, References, Citations, Group-By, CLI).

Clean-room Python client for OpenAlex scholarly metadata (CC0-1.0) with:
  - Worktree-aware secret hydration (`scripts/ops/gse_env_loader.py`, `OPENALEX_API_KEY`)
  - Strict secret redaction across URLs, logs, and errors (`redact_openalex_secret`)
  - Automatic exclusion of retracted/pulled works (`is_retracted:false` unless `include_pulled=True`)
  - Inverted-index abstract reconstruction + prompt-injection sanitization
  - Modern OpenAlex schema (`topics`, `keywords`, `open_access`, `best_oa_location`, `oql`, `group_by`)
  - Official `openalex-official` CLI command spec builder (`build_openalex_cli_download_spec`)

Pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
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

DEFAULT_WORK_SELECT: tuple[str, ...] = (
    "id",
    "doi",
    "display_name",
    "publication_year",
    "cited_by_count",
    "referenced_works_count",
    "referenced_works",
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
    """Redact any OpenAlex `api_key=...` query parameter or literal secret token."""
    out = re.sub(r"(api_key=)[^&\s\"']+", r"\1[REDACTED]", str(text or ""), flags=re.IGNORECASE)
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

    return {
        "openalex_id": wid,
        "short_id": short_id,
        "doi": doi,
        "title": title_clean,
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
        "license_metadata": "CC0-1.0",
        "prompt_injection_stripped": bool(inj_title or inj_abs),
    }


def _http_get_openalex_json(
    path: str,
    params: dict[str, str],
    *,
    api_key: str = "",
    timeout: float = 12.0,
) -> tuple[int, Any, str, str]:
    clean_params = {k: v for k, v in params.items() if str(v).strip() != ""}
    if DEFAULT_MAILTO and "mailto" not in clean_params:
        clean_params["mailto"] = DEFAULT_MAILTO
    if api_key:
        clean_params["api_key"] = api_key

    query_str = urllib.parse.urlencode(clean_params, safe=":|,")
    full_url = f"{OPENALEX_API_BASE}{path}" + (f"?{query_str}" if query_str else "")
    redacted_url = redact_openalex_secret(full_url, api_key=api_key)

    if _is_blocked_oob_url(full_url):
        return 0, None, "BLOCKED_OOB_SSRF_HOST", redacted_url

    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": f"GSE-OpenAlexClient/1.0 ({OPENALEX_MCP_URL}; mailto:{DEFAULT_MAILTO})",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(524288).decode("utf-8", errors="ignore")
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
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Query `/works` via standard REST search/filter or OQL with automatic secret protection."""
    api_key = _resolve_openalex_api_key()
    eff_filter = _effective_filter(filter_expr, include_pulled)
    bounded_per_page = max(1, min(100, int(per_page)))
    bounded_page = max(1, int(page))

    params: dict[str, str] = {
        "per-page": str(bounded_per_page),
        "page": str(bounded_page),
    }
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
        return {"ok": False, "authenticated": bool(api_key), "work": None, "pulled_warning": False, "status_note": "EMPTY_ID"}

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
    """Retrieve works citing `work_id` or works referenced by `work_id`."""
    short_id = _short_openalex_id(work_id).upper()
    if direction == "referenced":
        single = get_openalex_work(short_id, timeout=timeout)
        if not single["ok"] or not single["work"]:
            return {
                "ok": False,
                "authenticated": single["authenticated"],
                "work_id": short_id,
                "direction": "referenced",
                "items": [],
                "status_note": single["status_note"],
            }
        refs = (single["work"].get("referenced_works") or [])[: max(1, min(25, int(limit)))]
        if not refs:
            return {
                "ok": True,
                "authenticated": single["authenticated"],
                "work_id": short_id,
                "direction": "referenced",
                "items": [],
                "status_note": "NO_REFERENCED_WORKS",
            }
        res = search_openalex_works(
            "",
            filter_expr="openalex_id:" + "|".join(refs),
            include_pulled=include_pulled,
            sort="cited_by_count:desc",
            per_page=len(refs),
            timeout=timeout,
        )
        return {
            "ok": res["ok"],
            "authenticated": res["authenticated"],
            "work_id": short_id,
            "direction": "referenced",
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
    if code == 200 and isinstance(data, dict):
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
        "groups": groups,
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
        "preview_argv": preview_argv,
        "mcp_endpoint": OPENALEX_MCP_URL,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSE OpenAlex Power-Client")
    parser.add_argument(
        "--mode",
        choices=["smoke", "search", "get", "resolve-dois", "citations", "group"],
        default="smoke",
    )
    parser.add_argument("--query", default="Venn-Abers probability calibration")
    parser.add_argument("--filter", default="")
    parser.add_argument("--oql", default="")
    parser.add_argument("--id", default="")
    parser.add_argument("--dois", default="")
    parser.add_argument("--direction", choices=["citing", "referenced"], default="citing")
    parser.add_argument("--group-by", default="publication_year")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--include-pulled", action="store_true")
    args = parser.parse_args(argv)

    if args.mode == "smoke":
        res = search_openalex_works(args.query, filter_expr=args.filter, per_page=args.limit)
        cli_spec = build_openalex_cli_download_spec(REPO_ROOT / "tmp" / "openalex_out", filter_expr="is_oa:true")
        out = {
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
            args.query,
            filter_expr=args.filter,
            oql=args.oql,
            include_pulled=args.include_pulled,
            per_page=args.limit,
        )
    elif args.mode == "get":
        out = get_openalex_work(args.id)
    elif args.mode == "resolve-dois":
        doi_list = [d.strip() for d in args.dois.split(",") if d.strip()]
        out = resolve_openalex_references(doi_list)
    elif args.mode == "citations":
        out = expand_openalex_citations(
            args.id,
            direction=args.direction,
            limit=args.limit,
            include_pulled=args.include_pulled,
        )
    else:
        out = group_openalex_works(
            args.group_by,
            query=args.query,
            filter_expr=args.filter,
            include_pulled=args.include_pulled,
            limit=args.limit,
        )

    print(redact_openalex_secret(json.dumps(out, indent=2, ensure_ascii=True)))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
