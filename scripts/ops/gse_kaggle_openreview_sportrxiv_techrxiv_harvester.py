#!/usr/bin/env python3
"""
GSE Wave-3 Multi-Platform Harvester: Kaggle Auth, 100% SportRxiv (~908 Preprints),
IEEE TechRxiv, and OpenReview API v2 + Ecosystem GitHub AST Inspection.

Clean-room scientific ingestion with:
  - Strict credential hydration (`scripts/ops/gse_env_loader.py`) & zero-leak secret redaction
  - Full Crossref `prefix:10.51224` cursor sweep of SportRxiv (~908 preprints) + OpenAlex enrichment
  - IEEE TechRxiv target DOIs + 10-lane ML/sports/calibration sweep + acronym-collision tagging
  - OpenReview API v2 search across 12 ML/calibration/causal/MCTS lanes + OpenReview GitHub inspection
  - Authenticated Kaggle competitions, datasets & model inspection (with remote-sensing collision notes)
  - Emits trainer-ready JSONL feeds to `brain/feeds/2026-11-26/` (NEVER writes `brain/mind.jsonl`).

Pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.gse_autonomous_frontier_harvester import (  # noqa: E402
    classify_spdx_license,
    inspect_github_repos_file_by_file,
    score_candidate_novelty,
)
from scripts.ops.gse_env_loader import load_gse_env  # noqa: E402
from scripts.ops.gse_openalex_client import resolve_openalex_references  # noqa: E402
from scripts.ops.gse_omni_research_harvester import sanitize_untrusted_text  # noqa: E402

DEFAULT_SPORTRXIV_FEED = REPO_ROOT / "brain" / "feeds" / "2026-11-26" / "sportrxiv_complete_preprint_corpus_2026_11_26.jsonl"
DEFAULT_SPORTRXIV_CORPUS = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "SPORTRXIV_COMPLETE_CORPUS_2026_11_26.json"
DEFAULT_TECHRXIV_FEED = REPO_ROOT / "brain" / "feeds" / "2026-11-26" / "techrxiv_frontier_corpus_2026_11_26.jsonl"
DEFAULT_OPENREVIEW_FEED = REPO_ROOT / "brain" / "feeds" / "2026-11-26" / "openreview_frontier_papers_and_ecosystem_2026_11_26.jsonl"
DEFAULT_WAVE3_INDEX = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "WAVE3_MULTI_PLATFORM_CORPUS_INDEX_2026_11_26.json"
DEFAULT_WAVE3_REPORT = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "WAVE3_KAGGLE_SPORTRXIV_TECHRXIV_OPENREVIEW_REPORT_2026_11_26.md"

TECHRXIV_TARGET_DOIS: tuple[dict[str, str], ...] = (
    {
        "doi": "10.36227/techrxiv.173156066.61508577/v1",
        "tag": "multimodal_xr_applications",
    },
    {
        "doi": "10.36227/techrxiv.173949145.56481429/v1",
        "tag": "slpo_preference_optimization_dpo",
    },
    {
        "doi": "10.36227/techrxiv.174836196.68692603/v1",
        "tag": "large_scale_paired_comparison",
    },
    {
        "doi": "10.36227/techrxiv.171073589.93784056/v1",
        "tag": "acronym_collision_mems_pda_nfl_circuit",
    },
)

TECHRXIV_QUERIES: tuple[str, ...] = (
    "conformal prediction calibration",
    "preference optimization pairwise comparison",
    "optimal transport Wasserstein",
    "causal inference treatment effect",
    "Kalman filter state space",
    "graph neural network trajectory",
    "copula tail dependence",
    "biomechanics pose estimation",
    "uncertainty quantification forecasting",
    "sports analytics tracking",
)

OPENREVIEW_FRONTIER_QUERIES: tuple[str, ...] = (
    "conformal prediction",
    "Venn-Abers calibration",
    "preference optimization Bradley-Terry",
    "optimal transport Sinkhorn",
    "causal inference double machine learning",
    "spatiotemporal graph neural trajectory",
    "anytime-valid e-value martingale",
    "selective classification abstention",
    "state-space Kalman forecasting",
    "copula multivariate dependence",
    "process reward model Monte Carlo tree search",
    "sports analytics trajectory prediction",
)

OPENREVIEW_GITHUB_REPOS: tuple[str, ...] = (
    "openreview/openreview-mcp",
    "openreview/openreview",
    "openreview/openreview-scripts",
    "openreview/dblp-rdf-service",
    "openreview/open-meta-extraction",
    "openreview/latex-validation",
)

KAGGLE_DATASET_QUERIES: tuple[str, ...] = (
    "nfl big data bowl",
    "nfl play by play",
    "nfl injuries",
    "sports betting odds",
    "srishanthsriramula/nfl-fold-weights",
)


def redact_wave3_secrets(text: str) -> str:
    """Strip any Kaggle, SportRxiv JWT, or OpenAlex credential from text."""
    out = str(text or "")
    out = re.sub(r"KGAT_[A-Za-z0-9]+", "[REDACTED_KAGGLE_TOKEN]", out)
    out = re.sub(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", "[REDACTED_JWT]", out)
    out = re.sub(r"(Bearer\s+)[^\s\"']+", r"\1[REDACTED]", out, flags=re.IGNORECASE)
    for env_k in ("KAGGLE_API_TOKEN", "SPORTRXIV_API_TOKEN", "OPENALEX_API_KEY"):
        val = os.environ.get(env_k, "").strip()
        if val:
            out = out.replace(val, "[REDACTED]")
    return out


def _http_get_json_clean(
    url: str,
    *,
    headers: Mapping[str, str] | None = None,
    timeout: float = 15.0,
) -> tuple[int, Any, str]:
    hdrs = {"User-Agent": "GSE-Wave3Harvester/1.0 (mailto:research@galaxysportsedge.com)", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(2097152).decode("utf-8", errors="ignore")
            return int(resp.status), json.loads(raw), ""
    except urllib.error.HTTPError as exc:
        return int(exc.code), None, redact_wave3_secrets(f"HTTP_{exc.code}")
    except Exception as exc:
        return 0, None, redact_wave3_secrets(f"{type(exc).__name__}:{str(exc)[:100]}")


def _strip_jats_xml(raw_abstract: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", str(raw_abstract or ""))
    clean, _ = sanitize_untrusted_text(no_tags, max_len=800)
    return clean


def _normalize_crossref_item(item: Mapping[str, Any], *, server: str, tag: str = "") -> dict[str, Any]:
    doi = str(item.get("DOI") or "").strip()
    titles = item.get("title") or [""]
    title_c, inj1 = sanitize_untrusted_text(str(titles[0] if titles else ""), max_len=240)
    abs_clean = _strip_jats_xml(str(item.get("abstract") or ""))
    date_parts = ((item.get("published") or item.get("issued") or {}).get("date-parts") or [[]])[0]
    pub_year = int(date_parts[0]) if date_parts and isinstance(date_parts[0], int) else None
    authors = [
        f"{str(a.get('given') or '').strip()} {str(a.get('family') or '').strip()}".strip()
        for a in (item.get("author") or [])[:8]
        if isinstance(a, Mapping)
    ]
    authors_clean = [sanitize_untrusted_text(a, 80)[0] for a in authors if a]
    return {
        "doi": doi,
        "title": title_c,
        "authors": authors_clean,
        "publication_year": pub_year,
        "abstract_excerpt": abs_clean,
        "publisher": sanitize_untrusted_text(str(item.get("publisher") or server), 100)[0],
        "is_referenced_by_count": int(item.get("is-referenced-by-count") or 0),
        "url": f"https://doi.org/{doi}" if doi else str(item.get("URL") or ""),
        "source_server": server,
        "tag": tag,
        "prompt_injection_stripped": bool(inj1),
        "learn_and_reason_only": True,
    }


def _enrich_with_openalex_abstracts(works: list[dict[str, Any]], max_enrich: int = 125) -> int:
    """Enrich top/recent Crossref items missing abstracts via OpenAlex batch DOI resolution."""
    targets = [w for w in works if not w.get("abstract_excerpt") and w.get("doi")][:max_enrich]
    enriched = 0
    for i in range(0, len(targets), 25):
        batch = targets[i : i + 25]
        oa_res = resolve_openalex_references([w["doi"] for w in batch], timeout=12.0)
        by_doi = {
            re.sub(r"^https?://doi\.org/", "", str(m.get("doi") or "").lower()): m
            for m in (oa_res.get("matched_works") or [])
            if m.get("doi")
        }
        for w in batch:
            hit = by_doi.get(w["doi"].lower())
            if hit:
                if hit.get("abstract_excerpt") and not w.get("abstract_excerpt"):
                    w["abstract_excerpt"] = hit["abstract_excerpt"]
                    enriched += 1
                if hit.get("topics"):
                    w["topics"] = hit["topics"]
                if hit.get("oa_pdf_url"):
                    w["oa_pdf_url"] = hit["oa_pdf_url"]
                if hit.get("cited_by_count") is not None:
                    w["openalex_cited_by_count"] = int(hit["cited_by_count"])
    return enriched


def harvest_sportrxiv_complete(
    *,
    max_items: int = 1200,
    enrich_openalex_limit: int = 125,
    pause_sec: float = 0.05,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Sweep 100% of SportRxiv (`prefix:10.51224`) via Crossref cursor pagination + OpenAlex enrichment."""
    load_gse_env(REPO_ROOT)
    if dry_run:
        return {"ok": True, "dry_run": True, "total_results": 0, "works": [], "enriched_abstracts": 0}

    cursor = "*"
    pages = 0
    total_reported = 0
    seen_dois: set[str] = set()
    works: list[dict[str, Any]] = []

    while cursor and len(works) < max_items and pages < 20:
        cur_enc = urllib.parse.quote(cursor, safe="*")
        url = (
            f"https://api.crossref.org/prefixes/10.51224/works"
            f"?rows=100&cursor={cur_enc}&mailto=research@galaxysportsedge.com"
        )
        code, data, _ = _http_get_json_clean(url, timeout=18.0)
        if code != 200 or not isinstance(data, Mapping):
            break
        msg = data.get("message") or {}
        if pages == 0:
            total_reported = int(msg.get("total-results") or 0)
        items = msg.get("items") or []
        if not items:
            break
        pages += 1
        for raw in items:
            if not isinstance(raw, Mapping):
                continue
            norm = _normalize_crossref_item(raw, server="sportrxiv", tag="sportrxiv_prefix_10_51224")
            d_key = norm["doi"].lower()
            if d_key and d_key in seen_dois:
                continue
            if d_key:
                seen_dois.add(d_key)
            works.append(norm)
            if len(works) >= max_items:
                break
        next_cur = str(msg.get("next-cursor") or "").strip()
        if not next_cur or next_cur == cursor:
            break
        cursor = next_cur
        if pause_sec > 0:
            time.sleep(pause_sec)

    enriched = _enrich_with_openalex_abstracts(works, max_enrich=enrich_openalex_limit)
    return {
        "ok": len(works) > 0,
        "pages_fetched": pages,
        "total_reported_by_crossref": total_reported,
        "unique_works_harvested": len(works),
        "enriched_abstracts": enriched,
        "works": works,
    }


def harvest_techrxiv_frontier(
    *,
    target_dois: Sequence[Mapping[str, str]] = TECHRXIV_TARGET_DOIS,
    queries: Sequence[str] = TECHRXIV_QUERIES,
    rows_per_query: int = 25,
    pause_sec: float = 0.05,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Resolve explicit IEEE TechRxiv target DOIs + sweep `prefix:10.36227` across 10 quantitative domains."""
    load_gse_env(REPO_ROOT)
    if dry_run:
        return {"ok": True, "dry_run": True, "target_dois_resolved": 0, "unique_works_harvested": 0, "works": []}

    seen_dois: set[str] = set()
    works: list[dict[str, Any]] = []
    targets_resolved = 0

    for td in target_dois:
        doi_str = str(td.get("doi") or "").strip()
        tag = str(td.get("tag") or "target_doi")
        url = f"https://api.crossref.org/works/{urllib.parse.quote(doi_str, safe='')}?mailto=research@galaxysportsedge.com"
        code, data, _ = _http_get_json_clean(url, timeout=12.0)
        if code == 200 and isinstance(data, Mapping) and isinstance(data.get("message"), Mapping):
            norm = _normalize_crossref_item(data["message"], server="ieee_techrxiv", tag=tag)
            if "acronym_collision" in tag:
                norm["domain_collision_note"] = "Hardware MEMS circuit titled 'PDA-NFL' (Negative Feedback Loop), not American Football."
            d_key = norm["doi"].lower()
            if d_key and d_key not in seen_dois:
                seen_dois.add(d_key)
                works.append(norm)
                targets_resolved += 1

    for q in queries:
        url = (
            "https://api.crossref.org/prefixes/10.36227/works"
            f"?query={urllib.parse.quote(q, safe='')}&rows={int(rows_per_query)}&mailto=research@galaxysportsedge.com"
        )
        code, data, _ = _http_get_json_clean(url, timeout=15.0)
        if code == 200 and isinstance(data, Mapping):
            for raw in ((data.get("message") or {}).get("items") or []):
                if not isinstance(raw, Mapping):
                    continue
                norm = _normalize_crossref_item(raw, server="ieee_techrxiv", tag=q)
                d_key = norm["doi"].lower()
                if d_key and d_key in seen_dois:
                    continue
                if d_key:
                    seen_dois.add(d_key)
                works.append(norm)
        if pause_sec > 0:
            time.sleep(pause_sec)

    enriched = _enrich_with_openalex_abstracts(works, max_enrich=100)
    return {
        "ok": len(works) > 0,
        "target_dois_resolved": targets_resolved,
        "unique_works_harvested": len(works),
        "enriched_abstracts": enriched,
        "works": works,
    }


def _openreview_field(content: Mapping[str, Any], key: str) -> Any:
    val = content.get(key)
    if isinstance(val, Mapping) and "value" in val:
        return val.get("value")
    return val


def search_openreview_notes(query: str, *, limit: int = 25, timeout: float = 12.0) -> dict[str, Any]:
    """Search OpenReview API v2 (`/notes/search?source=forum`) with sanitization & dedup."""
    q = str(query or "").strip()
    if not q:
        return {"ok": False, "query": "", "items": [], "error": "EMPTY_QUERY"}
    bounded = max(1, min(100, int(limit)))
    url = (
        "https://api2.openreview.net/notes/search"
        f"?term={urllib.parse.quote(q, safe='')}&limit={bounded}&source=forum"
    )
    code, data, err = _http_get_json_clean(url, timeout=timeout)
    if code != 200 or not isinstance(data, Mapping):
        return {"ok": False, "query": q, "items": [], "error": err or f"HTTP_{code}"}

    items: list[dict[str, Any]] = []
    for n in (data.get("notes") or [])[:bounded]:
        if not isinstance(n, Mapping):
            continue
        forum_id = str(n.get("forum") or n.get("id") or "").strip()
        content = n.get("content") if isinstance(n.get("content"), Mapping) else {}
        title_raw = str(_openreview_field(content, "title") or "").strip()
        abs_raw = str(_openreview_field(content, "abstract") or "").strip()
        venue_raw = str(_openreview_field(content, "venue") or _openreview_field(content, "venueid") or "").strip()
        kws_raw = _openreview_field(content, "keywords") or []
        title_c, inj1 = sanitize_untrusted_text(title_raw, 240)
        abs_c, inj2 = sanitize_untrusted_text(abs_raw, 700)
        venue_c, _ = sanitize_untrusted_text(venue_raw, 100)
        kws_c = [sanitize_untrusted_text(str(k), 60)[0] for k in kws_raw[:8]] if isinstance(kws_raw, list) else []
        if not forum_id or not title_c:
            continue
        items.append(
            {
                "forum_id": forum_id,
                "title": title_c,
                "venue": venue_c,
                "keywords": [k for k in kws_c if k],
                "abstract_excerpt": abs_c,
                "forum_url": f"https://openreview.net/forum?id={forum_id}",
                "pdf_url": f"https://openreview.net/pdf?id={forum_id}",
                "query_lane": q,
                "prompt_injection_stripped": bool(inj1 or inj2),
                "learn_and_reason_only": True,
            }
        )
    return {"ok": True, "query": q, "total_count": int(data.get("count") or len(items)), "items": items}


def harvest_openreview_api2_frontier(
    *,
    queries: Sequence[str] = OPENREVIEW_FRONTIER_QUERIES,
    per_query_limit: int = 35,
    inspect_github_ecosystem: bool = True,
    pause_sec: float = 0.08,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Sweep OpenReview API v2 across 12 research lanes + inspect OpenReview GitHub repos."""
    if dry_run:
        return {"ok": True, "dry_run": True, "unique_papers_harvested": 0, "papers": [], "github_ecosystem": []}

    seen_forums: set[str] = set()
    papers: list[dict[str, Any]] = []
    for q in queries:
        res = search_openreview_notes(q, limit=per_query_limit)
        for p in res.get("items") or []:
            fid = p["forum_id"]
            if fid in seen_forums:
                continue
            seen_forums.add(fid)
            papers.append(p)
        if pause_sec > 0:
            time.sleep(pause_sec)

    gh_eco: list[dict[str, Any]] = []
    if inspect_github_ecosystem:
        insp = inspect_github_repos_file_by_file(OPENREVIEW_GITHUB_REPOS, max_files_per_repo=6, write_output=False)
        gh_eco = list(insp.get("inspected_repos") or [])

    return {
        "ok": len(papers) > 0,
        "unique_papers_harvested": len(papers),
        "github_repos_inspected_count": len(gh_eco),
        "papers": papers,
        "github_ecosystem": gh_eco,
    }


def harvest_kaggle_frontier(
    *,
    dataset_queries: Sequence[str] = KAGGLE_DATASET_QUERIES,
    limit_per_query: int = 5,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Discover Kaggle competitions, datasets, and target model cards with strict Bearer auth & secret redaction."""
    load_gse_env(REPO_ROOT)
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if dry_run:
        return {"ok": True, "dry_run": True, "authenticated": bool(tok), "competitions": [], "datasets": [], "target_models": []}

    hdrs = {"Authorization": f"Bearer {tok}"} if tok else {}
    datasets: list[dict[str, Any]] = []
    seen_refs: set[str] = set()
    for q in dataset_queries:
        q_enc = urllib.parse.quote(q, safe="")
        code, data, _ = _http_get_json_clean(
            f"https://www.kaggle.com/api/v1/datasets/list?search={q_enc}&page=1",
            headers=hdrs,
            timeout=12.0,
        )
        if code == 200 and isinstance(data, list):
            for row in data[:limit_per_query]:
                if not isinstance(row, Mapping):
                    continue
                ref = str(row.get("ref") or "").strip()
                if not ref or ref in seen_refs:
                    continue
                seen_refs.add(ref)
                datasets.append(
                    {
                        "ref": ref,
                        "title": sanitize_untrusted_text(str(row.get("title") or ref), 180)[0],
                        "total_bytes": int(row.get("totalBytes") or 0),
                        "vote_count": int(row.get("voteCount") or 0),
                        "license": sanitize_untrusted_text(str(row.get("licenseName") or "UNKNOWN"), 60)[0],
                        "url": f"https://www.kaggle.com/datasets/{ref}",
                        "commercial_use_blocked": True,
                        "learn_and_reason_only": True,
                    }
                )

    competitions: list[dict[str, Any]] = []
    try:
        proc = subprocess.run(
            ["kaggle", "competitions", "list", "--search", "nfl", "-v"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            for ln in lines[1:12]:
                clean_ln, _ = sanitize_untrusted_text(redact_wave3_secrets(ln), 220)
                competitions.append({"csv_row": clean_ln})
    except Exception:
        pass

    target_models = [
        {
            "kaggle_ref": "serkanguer/gpu-accelerated-mastermind-strategy-optimizer",
            "url": "https://www.kaggle.com/models/serkanguer/gpu-accelerated-mastermind-strategy-optimizer",
            "classification": "COMBINATORIAL_ENTROPY_MINIMAX_SEARCH_STUDY",
            "note": "GPU-accelerated information-theoretic strategy search study (learn-only).",
        },
        {
            "kaggle_ref": "jownabbas/dfsnet-mlrsnet-trained-model",
            "url": "https://www.kaggle.com/models/jownabbas/dfsnet-mlrsnet-trained-model",
            "classification": "ACRONYM_COLLISION_REMOTE_SENSING_DFSNET",
            "note": "MLRSNet satellite aerial scene classifier; 'DFSNet' refers to Dual-Feature/Sensor network, NOT Daily Fantasy Sports.",
        },
        {
            "kaggle_ref": "srishanthsriramula/nfl-fold-weights",
            "url": "https://www.kaggle.com/datasets/srishanthsriramula/nfl-fold-weights",
            "classification": "KAGGLE_NFL_CV_WEIGHTS_STUDY",
            "note": "NFL cross-validation fold-weight experiment artifact (learn-only).",
        },
    ]

    return {
        "ok": bool(datasets or competitions),
        "authenticated": bool(tok),
        "competitions_count": len(competitions),
        "datasets_count": len(datasets),
        "competitions": competitions,
        "datasets": datasets,
        "target_models": target_models,
    }


def run_wave3_multi_platform_harvest(
    *,
    dry_run: bool = False,
    write_outputs: bool = True,
    sportrxiv_feed: Path = DEFAULT_SPORTRXIV_FEED,
    sportrxiv_corpus: Path = DEFAULT_SPORTRXIV_CORPUS,
    techrxiv_feed: Path = DEFAULT_TECHRXIV_FEED,
    openreview_feed: Path = DEFAULT_OPENREVIEW_FEED,
    index_out: Path = DEFAULT_WAVE3_INDEX,
    report_out: Path = DEFAULT_WAVE3_REPORT,
) -> dict[str, Any]:
    """Execute end-to-end Wave 3 sweep across SportRxiv, TechRxiv, OpenReview API v2, and Kaggle."""
    load_gse_env(REPO_ROOT)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    srx = harvest_sportrxiv_complete(dry_run=dry_run)
    trx = harvest_techrxiv_frontier(dry_run=dry_run)
    orv = harvest_openreview_api2_frontier(dry_run=dry_run)
    kgl = harvest_kaggle_frontier(dry_run=dry_run)

    total_docs = (
        len(srx.get("works") or [])
        + len(trx.get("works") or [])
        + len(orv.get("papers") or [])
    )

    index_payload = {
        "schema": "gse_wave3_multi_platform_corpus_v1",
        "generated_at_utc": generated_at,
        "total_scientific_records": total_docs,
        "sportrxiv": {k: v for k, v in srx.items() if k != "works"},
        "techrxiv": {k: v for k, v in trx.items() if k != "works"},
        "openreview": {
            "ok": orv.get("ok"),
            "unique_papers_harvested": orv.get("unique_papers_harvested", 0),
            "github_repos_inspected_count": orv.get("github_repos_inspected_count", 0),
            "github_ecosystem_repos": [r.get("repo") for r in (orv.get("github_ecosystem") or [])],
        },
        "kaggle": kgl,
    }
    canon = json.dumps(index_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    index_payload["index_sha256"] = hashlib.sha256(canon).hexdigest()

    if write_outputs:
        def _write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]], schema: str) -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            lines = []
            for r in rows:
                rec = {"schema": schema, "ingested_at_utc": generated_at, **r}
                rec["content_sha256"] = hashlib.sha256(
                    json.dumps(rec, sort_keys=True, ensure_ascii=True).encode("ascii")
                ).hexdigest()
                lines.append(redact_wave3_secrets(json.dumps(rec, sort_keys=True, ensure_ascii=True)))
            path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="ascii")

        _write_jsonl(sportrxiv_feed, srx.get("works") or [], "gse.trainer_feed_sportrxiv_preprint.v1")
        _write_jsonl(techrxiv_feed, trx.get("works") or [], "gse.trainer_feed_techrxiv_preprint.v1")
        orv_rows = [{"record_type": "openreview_paper", **p} for p in (orv.get("papers") or [])] + [
            {"record_type": "openreview_github_repo", **g} for g in (orv.get("github_ecosystem") or [])
        ]
        _write_jsonl(openreview_feed, orv_rows, "gse.trainer_feed_openreview_frontier.v1")

        sportrxiv_corpus.parent.mkdir(parents=True, exist_ok=True)
        sportrxiv_corpus.write_text(
            redact_wave3_secrets(
                json.dumps(
                    {
                        "schema": "gse_sportrxiv_complete_corpus_v1",
                        "generated_at_utc": generated_at,
                        "total_reported_by_crossref": srx.get("total_reported_by_crossref", 0),
                        "unique_works_harvested": len(srx.get("works") or []),
                        "works": srx.get("works") or [],
                    },
                    separators=(",", ":"),
                    ensure_ascii=True,
                )
            )
            + "\n",
            encoding="ascii",
        )

        index_out.parent.mkdir(parents=True, exist_ok=True)
        index_out.write_text(redact_wave3_secrets(json.dumps(index_payload, indent=2, ensure_ascii=True)) + "\n", encoding="ascii")

        md = [
            "# Wave 3 Multi-Platform Frontier Harvest: SportRxiv (100%), IEEE TechRxiv, OpenReview API v2 & Kaggle",
            "",
            f"- **Generated (UTC):** `{generated_at}`",
            f"- **SportRxiv Complete Corpus (`prefix:10.51224`):** `{len(srx.get('works') or [])}` unique preprints (Crossref reported total: `{srx.get('total_reported_by_crossref', 0)}`)",
            f"- **IEEE TechRxiv (`prefix:10.36227`):** `{len(trx.get('works') or [])}` unique preprints (`{trx.get('target_dois_resolved', 0)}/4` user DOIs resolved; `PDA-NFL` flagged as MEMS acronym collision)",
            f"- **OpenReview API v2 + GitHub Ecosystem:** `{len(orv.get('papers') or [])}` papers across 12 ML lanes + `{len(orv.get('github_ecosystem') or [])}` GitHub repos inspected",
            f"- **Kaggle Authenticated Discovery:** `{kgl.get('competitions_count', 0)}` NFL competitions + `{kgl.get('datasets_count', 0)}` datasets + 3 target models/weights (`dfsnet-mlrsnet` flagged as remote-sensing collision)",
            f"- **Index SHA-256:** `{index_payload['index_sha256']}`",
        ]
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text("\n".join(md) + "\n", encoding="ascii")

    return {
        "ok": True,
        "generated_at_utc": generated_at,
        "sportrxiv_works": len(srx.get("works") or []),
        "techrxiv_works": len(trx.get("works") or []),
        "openreview_papers": len(orv.get("papers") or []),
        "openreview_github_repos": len(orv.get("github_ecosystem") or []),
        "kaggle_datasets": kgl.get("datasets_count", 0),
        "kaggle_competitions": kgl.get("competitions_count", 0),
        "kaggle_authenticated": kgl.get("authenticated", False),
        "total_scientific_records": total_docs,
        "index_sha256": index_payload["index_sha256"],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wave 3 Harvester: SportRxiv + TechRxiv + OpenReview + Kaggle")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    res = run_wave3_multi_platform_harvest(dry_run=bool(args.dry_run), write_outputs=True)
    print(redact_wave3_secrets(json.dumps(res, indent=2, ensure_ascii=True)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
