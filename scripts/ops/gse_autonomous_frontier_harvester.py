#!/usr/bin/env python3
"""
GSE Autonomous Multi-Source Frontier Research Harvester (v1).

Replaces manual repository pasting by autonomously sweeping 6 sanctioned research
surfaces and inspecting actual source code / AST mathematical primitives:
  1. GitHub (`gh api` search + file-tree + AST/source-code extraction — never README-only)
  2. OpenAlex API (scholarly calibration, sports prediction, causal/tracking papers)
  3. arXiv Atom API + alphaXiv companion links
  4. HuggingFace Hub API (public datasets & conformal/forecasting models)
  5. Kaggle Local Registry (`KAGGLE-HF-HARVEST-MANIFEST.json` + local zone1 parquets)
  6. `katana.exe` Allow-Listed Research Link Crawler (`arxiv.org`, `alphaxiv.org`, `open-source-football.com`)

Hard Safety & Compliance Controls:
  - Fail-closed offensive-security / phishing / credential-theft / cracking / DDoS
    quarantine filter applied BEFORE any source-file inspection or feed emission.
  - Strict SPDX license tagging (`PERMISSIVE_ADAPTABLE` vs `COPYLEFT_ISOLATED_LEARN_ONLY`
    vs `CLEAN_ROOM_MATH_ONLY`).
  - Trainer-ready JSONL output ONLY to `brain/feeds/2026-11-25/autonomous_frontier_research_harvest.jsonl`
    (NEVER writes `brain/mind.jsonl` — single-writer trainer rule).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
FEED_OUT_PATH = REPO_ROOT / "brain" / "feeds" / "2026-11-25" / "autonomous_frontier_research_harvest.jsonl"
AUDIT_OUT_PATH = REPO_ROOT / "data" / "audits" / "autonomous_frontier_harvester_latest.json"

DEFAULT_KATANA_EXE = Path(r"C:\Users\Garrett\AppData\Roaming\npm\katana.exe")
ALLOWLIST_KATANA_HOSTS: frozenset[str] = frozenset(
    {
        "arxiv.org",
        "www.arxiv.org",
        "alphaxiv.org",
        "www.alphaxiv.org",
        "open-source-football.com",
        "www.open-source-football.com",
        "nflverse.com",
        "sumersports.com",
    }
)

OFFENSIVE_QUARANTINE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:credsniper|evilginx|phish[-_]?kit|love[-_]?phish|zphiser|fakelogon)", re.I),
    re.compile(r"(?:2fa|otp)[-_]?(?:bypass|crack|extract)|crackedauth", re.I),
    re.compile(r"(?:crackmapexec|thc-hydra|openwall/john|hashcat|cracklab|cracktivat|icloudcracker)", re.I),
    re.compile(r"(?:mhddos|ddos|lummac2|pysilon|adamantium[-_]?thief|bad[-_]?pdf|wormgpt)", re.I),
    re.compile(r"(?:scan4all|mailaccess|osintgram|torbot|evil[-_]?winrm|evil[-_]?m5)", re.I),
    re.compile(r"\b(?:credential\s+harvest|password\s+cracker|malware|ransomware|keylogger|trojan|botnet|reverse\s+shell)\b", re.I),
    re.compile(r"(?:binary[-_ ]reverse[-_ ]engineering|darknet[-_ ]mcp)", re.I),
)

PERMISSIVE_LICENSES: frozenset[str] = frozenset(
    {"MIT", "Apache-2.0", "BSD-3-Clause", "BSD-2-Clause", "ISC", "Unlicense", "CC0-1.0"}
)
COPYLEFT_LICENSES: frozenset[str] = frozenset({"GPL-2.0", "GPL-3.0", "AGPL-3.0", "LGPL-3.0", "SSPL-1.0"})

GITHUB_FRONTIER_QUERIES: tuple[str, ...] = (
    "conformal prediction calibration sports forecasting language:Python",
    "bradley-terry preference learning non-transitive calibration language:Python",
    "nfl play-by-play epa kalman state-space model language:Python",
    "proper scoring rules brier selective classification cascade language:Python",
)

OPENALEX_FRONTIER_QUERIES: tuple[str, ...] = (
    "National Football League betting spread calibration conformal",
    "Bradley-Terry non-transitive pairwise preference learning",
    "selective classification abstention conformal prediction calibration",
)

ARXIV_FRONTIER_QUERIES: tuple[str, ...] = (
    '(all:"conformal prediction" OR all:"proper scoring rule") AND (all:calibration OR all:forecasting)',
    '(all:"National Football League" OR all:"American football") AND (all:bayesian OR all:kalman OR all:probability)',
)

HF_FRONTIER_QUERIES: tuple[str, ...] = ("nfl", "conformal calibration", "sports forecasting")


def is_quarantined_offensive_item(
    name: str,
    description: str = "",
    topics: Sequence[str] = (),
    url: str = "",
) -> tuple[bool, str | None]:
    """Fail-closed quarantine check rejecting offensive security, phishing, cracking & DDoS repos."""
    blob = " ".join([name or "", description or "", " ".join(topics or ()), url or ""]).strip()
    for pat in OFFENSIVE_QUARANTINE_PATTERNS:
        m = pat.search(blob)
        if m:
            return True, f"OFFENSIVE_QUARANTINE_MATCH:{m.group(0).lower()}"
    return False, None


def classify_spdx_license(spdx_id: str | None) -> dict[str, Any]:
    """Classify SPDX license into commercial adaptability vs clean-room/copyleft isolation."""
    raw = str(spdx_id or "NONE").strip() or "NONE"
    upper = raw.upper()
    if raw in PERMISSIVE_LICENSES or upper in {x.upper() for x in PERMISSIVE_LICENSES}:
        return {
            "spdx": raw,
            "disposition": "PERMISSIVE_ADAPTABLE",
            "commercial_use_blocked": False,
            "clean_room_only": False,
        }
    if any(tok in upper for tok in ("GPL", "AGPL", "SSPL")):
        return {
            "spdx": raw,
            "disposition": "COPYLEFT_ISOLATED_LEARN_ONLY",
            "commercial_use_blocked": True,
            "clean_room_only": True,
        }
    return {
        "spdx": raw,
        "disposition": "CLEAN_ROOM_MATH_ONLY",
        "commercial_use_blocked": True,
        "clean_room_only": True,
    }


def _collect_existing_gse_symbols() -> set[str]:
    """Index existing GSE kernel modules and function names for novelty scoring."""
    symbols: set[str] = set()
    for folder in (
        REPO_ROOT / "intelligence" / "kernels",
        REPO_ROOT / "intelligence" / "coaching",
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl",
    ):
        if not folder.is_dir():
            continue
        for fp in folder.glob("*.py"):
            symbols.update(re.findall(r"[a-z]{4,}", fp.stem.lower()))
        for fp in folder.glob("*.ts"):
            symbols.update(re.findall(r"[a-z]{4,}", fp.stem.lower()))
    return symbols


def score_candidate_novelty(
    title: str,
    summary: str,
    primitives: Sequence[str],
    existing_symbols: set[str],
    license_info: Mapping[str, Any],
) -> float:
    """Compute bounded [0, 1] novelty & engineering leverage score."""
    tokens = set(re.findall(r"[a-z]{4,}", f"{title} {summary} {' '.join(primitives)}".lower()))
    if not tokens:
        return 0.0
    unseen_ratio = len(tokens - existing_symbols) / float(len(tokens))
    code_depth = min(1.0, len(primitives) / 8.0)
    domain_hits = sum(
        1
        for kw in (
            "conformal", "kalman", "bradley", "terry", "brier", "calibration",
            "dag", "abstain", "cascade", "shrinkage", "copula", "nfl", "football",
            "saerens", "mondrian", "crupi", "evpi", "scoring",
        )
        if kw in tokens
    )
    domain_fit = min(1.0, domain_hits / 4.0)
    lic_bonus = 0.10 if not license_info.get("commercial_use_blocked", True) else 0.0
    score = 0.35 * unseen_ratio + 0.30 * code_depth + 0.25 * domain_fit + lic_bonus
    return round(min(1.0, max(0.0, score)), 4)


def _extract_python_ts_primitives(source_text: str) -> list[str]:
    """Extract real function/class names and math indicators from source code."""
    prims: list[str] = []
    for line in source_text.splitlines():
        s = line.strip()
        m_py = re.match(r"^(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", s)
        if m_py and not m_py.group(1).startswith("_"):
            prims.append(m_py.group(1))
            continue
        m_ts = re.match(r"^export\s+(?:async\s+)?(?:function|class|const)\s+([A-Za-z_][A-Za-z0-9_]*)", s)
        if m_ts:
            prims.append(m_ts.group(1))
    seen: set[str] = set()
    uniq: list[str] = []
    for p in prims:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq[:25]


def _gh_api_json(endpoint: str) -> Any | None:
    try:
        proc = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout)
    except Exception:
        return None
    return None


def harvest_github_frontier(
    max_items: int,
    existing_symbols: set[str],
    dry_run: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Search GitHub repos and inspect top Python/TS source files (never README-only)."""
    if dry_run:
        return [], []
    items: list[dict[str, Any]] = []
    quarantined: list[dict[str, str]] = []
    seen_repos: set[str] = set()

    for q in GITHUB_FRONTIER_QUERIES:
        if len(items) >= max_items:
            break
        enc = urllib.parse.quote(q)
        data = _gh_api_json(f"search/repositories?q={enc}&sort=stars&order=desc&per_page={min(8, max_items)}")
        for repo in (data or {}).get("items") or []:
            if len(items) >= max_items:
                break
            full_name = str(repo.get("full_name") or "").strip()
            if not full_name or full_name in seen_repos:
                continue
            seen_repos.add(full_name)
            desc = str(repo.get("description") or "")
            topics = [str(t) for t in (repo.get("topics") or [])]
            q_flag, q_reason = is_quarantined_offensive_item(
                full_name, desc, topics, str(repo.get("html_url") or "")
            )
            if q_flag:
                quarantined.append({"source": "github", "target": full_name, "reason": str(q_reason)})
                continue

            spdx = str((repo.get("license") or {}).get("spdx_id") or "NONE")
            lic_info = classify_spdx_license(spdx)

            branch = str(repo.get("default_branch") or "main")
            tree_data = _gh_api_json(f"repos/{full_name}/git/trees/{branch}?recursive=1")
            code_paths = [
                str(t.get("path") or "")
                for t in ((tree_data or {}).get("tree") or [])
                if str(t.get("path") or "").endswith((".py", ".ts"))
                and not str(t.get("path") or "").split("/")[-1].startswith("test_")
            ][:2]
            primitives: list[str] = []
            for cp in code_paths:
                c_obj = _gh_api_json(f"repos/{full_name}/contents/{urllib.parse.quote(cp)}")
                b64 = (c_obj or {}).get("content")
                if isinstance(b64, str) and b64.strip():
                    try:
                        decoded = base64.b64decode(b64).decode("utf-8", errors="ignore")
                        primitives.extend(_extract_python_ts_primitives(decoded))
                    except Exception:
                        pass

            novelty = score_candidate_novelty(full_name, desc, primitives, existing_symbols, lic_info)
            items.append(
                {
                    "id": f"github:{full_name}",
                    "source": "github_ast_code_inspection",
                    "title": full_name,
                    "url": str(repo.get("html_url") or ""),
                    "summary": desc[:320],
                    "stars": int(repo.get("stargazers_count") or 0),
                    "inspected_code_files": code_paths,
                    "extracted_primitives": primitives[:20],
                    "license": lic_info,
                    "novelty_score": novelty,
                }
            )
    return items, quarantined


def _http_get_text(url: str, timeout: float = 12.0) -> str | None:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "GalaxySportsEdge-AutonomousHarvester/1.0 (mailto:garrett@galaxysportsedge.com)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if getattr(resp, "status", 200) == 200:
                return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return None
    return None


def harvest_openalex_frontier(max_items: int, existing_symbols: set[str], dry_run: bool = False) -> list[dict[str, Any]]:
    if dry_run:
        return []
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    api_key = os.environ.get("OPENALEX_API_KEY", "").strip()
    for q in OPENALEX_FRONTIER_QUERIES:
        if len(out) >= max_items:
            break
        url = f"https://api.openalex.org/works?search={urllib.parse.quote(q)}&per-page={min(5, max_items)}"
        if api_key:
            url += f"&api_key={urllib.parse.quote(api_key)}"
        raw = _http_get_text(url)
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue
        for w in data.get("results") or []:
            if len(out) >= max_items:
                break
            wid = str(w.get("id") or "").strip()
            title = str(w.get("display_name") or "").strip()
            if not wid or wid in seen_ids or not title:
                continue
            seen_ids.add(wid)
            lic_info = classify_spdx_license("CLEAN_ROOM_RESEARCH_PAPER")
            prims = [str(c.get("display_name") or "") for c in (w.get("concepts") or [])[:6]]
            out.append(
                {
                    "id": f"openalex:{wid.rsplit('/', 1)[-1]}",
                    "source": "openalex",
                    "title": title,
                    "url": wid,
                    "year": w.get("publication_year"),
                    "cited_by_count": int(w.get("cited_by_count") or 0),
                    "summary": ", ".join(prims),
                    "extracted_primitives": prims,
                    "license": lic_info,
                    "novelty_score": score_candidate_novelty(title, ", ".join(prims), prims, existing_symbols, lic_info),
                }
            )
    return out


def harvest_arxiv_frontier(max_items: int, existing_symbols: set[str], dry_run: bool = False) -> list[dict[str, Any]]:
    if dry_run:
        return []
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for q in ARXIV_FRONTIER_QUERIES:
        if len(out) >= max_items:
            break
        url = (
            "https://export.arxiv.org/api/query?"
            f"search_query={urllib.parse.quote(q)}&start=0&max_results={min(5, max_items)}&sortBy=submittedDate&sortOrder=descending"
        )
        xml_txt = _http_get_text(url)
        if not xml_txt:
            continue
        try:
            root = ET.fromstring(xml_txt)
        except Exception:
            continue
        for entry in root.findall("a:entry", ns):
            if len(out) >= max_items:
                break
            aid = str(entry.findtext("a:id", default="", namespaces=ns)).strip()
            title = re.sub(r"\s+", " ", entry.findtext("a:title", default="", namespaces=ns)).strip()
            summ = re.sub(r"\s+", " ", entry.findtext("a:summary", default="", namespaces=ns)).strip()
            short_id = aid.rsplit("/", 1)[-1]
            if not short_id or short_id in seen_ids:
                continue
            seen_ids.add(short_id)
            lic_info = classify_spdx_license("CLEAN_ROOM_ARXIV_PREPRINT")
            out.append(
                {
                    "id": f"arxiv:{short_id}",
                    "source": "arxiv_alphaxiv",
                    "title": title,
                    "url": aid,
                    "alphaxiv_url": f"https://www.alphaxiv.org/abs/{short_id.split('v')[0]}",
                    "summary": summ[:360],
                    "extracted_primitives": [],
                    "license": lic_info,
                    "novelty_score": score_candidate_novelty(title, summ, [], existing_symbols, lic_info),
                }
            )
    return out


def harvest_hf_frontier(max_items: int, existing_symbols: set[str], dry_run: bool = False) -> list[dict[str, Any]]:
    if dry_run:
        return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for q in HF_FRONTIER_QUERIES:
        if len(out) >= max_items:
            break
        url = f"https://huggingface.co/api/datasets?search={urllib.parse.quote(q)}&limit={min(5, max_items)}"
        raw = _http_get_text(url)
        if not raw:
            continue
        try:
            rows = json.loads(raw)
        except Exception:
            continue
        for r in rows if isinstance(rows, list) else []:
            if len(out) >= max_items:
                break
            did = str(r.get("id") or "").strip()
            if not did or did in seen:
                continue
            seen.add(did)
            lic_info = classify_spdx_license("HF_DATASET_VERIFY_CARD")
            out.append(
                {
                    "id": f"hf_dataset:{did}",
                    "source": "huggingface_hub",
                    "title": did,
                    "url": f"https://huggingface.co/datasets/{did}",
                    "downloads": int(r.get("downloads") or 0),
                    "summary": "Public HuggingFace dataset candidate",
                    "extracted_primitives": [str(t) for t in (r.get("tags") or [])[:8]],
                    "license": lic_info,
                    "novelty_score": score_candidate_novelty(did, "", [], existing_symbols, lic_info),
                }
            )
    return out


def harvest_kaggle_local_registry(max_items: int, existing_symbols: set[str]) -> list[dict[str, Any]]:
    """Inventory local Kaggle datasets & KAGGLE-HF-HARVEST-MANIFEST entries without credential scraping."""
    out: list[dict[str, Any]] = []
    manifest_p = REPO_ROOT / "docs" / "data-sources" / "research" / "2026-10-28" / "KAGGLE-HF-HARVEST-MANIFEST.json"
    if manifest_p.is_file():
        try:
            m = json.loads(manifest_p.read_text(encoding="utf-8"))
            for row in (m.get("kaggle_datasets") or [])[:max_items]:
                slug = str(row.get("slug") or row.get("ref") or row.get("name") or "").strip()
                if not slug:
                    continue
                lic_info = classify_spdx_license("KAGGLE_LEARN_AND_REASON_ONLY")
                out.append(
                    {
                        "id": f"kaggle:{slug}",
                        "source": "kaggle_manifest",
                        "title": slug,
                        "url": f"https://www.kaggle.com/datasets/{slug}" if "/" in slug else "",
                        "summary": str(row.get("notes") or row.get("title") or "Local Kaggle registry dataset"),
                        "extracted_primitives": [],
                        "license": lic_info,
                        "novelty_score": score_candidate_novelty(slug, "", [], existing_symbols, lic_info),
                    }
                )
        except Exception:
            pass
    for pq in sorted((REPO_ROOT / "data" / "nflverse").glob("kaggle_*.parquet"))[: max(0, max_items - len(out))]:
        lic_info = classify_spdx_license("KAGGLE_LEARN_AND_REASON_ONLY")
        out.append(
            {
                "id": f"kaggle_local:{pq.stem}",
                "source": "kaggle_local_parquet",
                "title": pq.name,
                "url": "",
                "summary": f"Local Kaggle zone1 parquet ({pq.stat().st_size} bytes)",
                "extracted_primitives": [],
                "license": lic_info,
                "novelty_score": score_candidate_novelty(pq.stem, "", [], existing_symbols, lic_info),
            }
        )
    return out[:max_items]


def run_katana_allowlisted_crawl(seed_urls: Sequence[str], max_items: int = 8) -> dict[str, Any]:
    """Run katana.exe strictly on allow-listed academic/football research URLs."""
    katana_bin = str(DEFAULT_KATANA_EXE) if DEFAULT_KATANA_EXE.is_file() else (shutil.which("katana") or "")
    if not katana_bin:
        return {"executed": False, "reason": "katana_binary_not_found", "discovered_urls": [], "rejected_urls": []}

    allowed: list[str] = []
    rejected: list[str] = []
    for u in seed_urls:
        host = urllib.parse.urlparse(u).hostname or ""
        if host.lower() in ALLOWLIST_KATANA_HOSTS:
            allowed.append(u)
        else:
            rejected.append(u)

    if not allowed:
        return {"executed": False, "reason": "no_allowlisted_seed_urls", "discovered_urls": [], "rejected_urls": rejected}

    discovered: list[str] = []
    for target in allowed[:2]:
        try:
            proc = subprocess.run(
                [katana_bin, "-u", target, "-d", "1", "-silent", "-timeout", "8"],
                capture_output=True,
                text=True,
                timeout=18,
                check=False,
            )
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    s = line.strip()
                    h = urllib.parse.urlparse(s).hostname or ""
                    if s and h.lower() in ALLOWLIST_KATANA_HOSTS and s not in discovered:
                        discovered.append(s)
                        if len(discovered) >= max_items:
                            break
        except Exception:
            continue
    return {
        "executed": True,
        "katana_bin": katana_bin,
        "discovered_urls": discovered[:max_items],
        "rejected_urls": rejected,
    }


def run_autonomous_frontier_harvest(
    sources: Sequence[str] = ("github", "openalex", "arxiv", "hf", "kaggle"),
    max_per_source: int = 5,
    dry_run: bool = False,
    katana_crawl: bool = False,
    write_outputs: bool = True,
) -> dict[str, Any]:
    """Run unified multi-source frontier sweep and emit trainer-ready feed + audit JSON."""
    existing_symbols = _collect_existing_gse_symbols()
    all_items: list[dict[str, Any]] = []
    quarantined: list[dict[str, str]] = []
    src_set = {s.strip().lower() for s in sources}

    if "github" in src_set:
        gh_items, gh_q = harvest_github_frontier(max_per_source, existing_symbols, dry_run=dry_run)
        all_items.extend(gh_items)
        quarantined.extend(gh_q)
    if "openalex" in src_set:
        all_items.extend(harvest_openalex_frontier(max_per_source, existing_symbols, dry_run=dry_run))
    if "arxiv" in src_set:
        all_items.extend(harvest_arxiv_frontier(max_per_source, existing_symbols, dry_run=dry_run))
    if "hf" in src_set:
        all_items.extend(harvest_hf_frontier(max_per_source, existing_symbols, dry_run=dry_run))
    if "kaggle" in src_set:
        all_items.extend(harvest_kaggle_local_registry(max_per_source, existing_symbols))

    katana_res: dict[str, Any] = {"executed": False, "reason": "katana_crawl_disabled", "discovered_urls": []}
    if "katana" in src_set and katana_crawl and not dry_run:
        katana_res = run_katana_allowlisted_crawl(
            ["https://open-source-football.com/", "https://arxiv.org/list/stat.AP/recent"],
            max_items=max_per_source,
        )

    all_items.sort(key=lambda r: float(r.get("novelty_score") or 0.0), reverse=True)
    generated_at = datetime.now(timezone.utc).isoformat()
    summary = {
        "schema": "gse.autonomous_frontier_harvest.v1",
        "generated_at_utc": generated_at,
        "dry_run": bool(dry_run),
        "sources_requested": sorted(src_set),
        "total_items_harvested": len(all_items),
        "total_quarantined_offensive": len(quarantined),
        "quarantined_items": quarantined,
        "katana_crawl": katana_res,
        "top_novel_candidates": all_items[:15],
        "items": all_items,
    }
    if write_outputs:
        FEED_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        feed_lines = [
            json.dumps(
                {
                    "schema": "gse.trainer_feed_item.v1",
                    "ingested_at_utc": generated_at,
                    "content_sha256": hashlib.sha256(json.dumps(it, sort_keys=True).encode("utf-8")).hexdigest(),
                    **it,
                },
                sort_keys=True,
            )
            for it in all_items
        ]
        FEED_OUT_PATH.write_text("\n".join(feed_lines) + ("\n" if feed_lines else ""), encoding="utf-8")
        AUDIT_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        AUDIT_OUT_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSE Autonomous Multi-Source Frontier Research Harvester")
    parser.add_argument("--sources", default="github,openalex,arxiv,hf,kaggle", help="Comma-separated sources")
    parser.add_argument("--max-per-source", type=int, default=5)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--katana-crawl", action="store_true")
    args = parser.parse_args(argv)

    res = run_autonomous_frontier_harvest(
        sources=[s.strip() for s in args.sources.split(",") if s.strip()],
        max_per_source=max(1, int(args.max_per_source)),
        dry_run=bool(args.dry_run),
        katana_crawl=bool(args.katana_crawl),
        write_outputs=True,
    )
    print(
        json.dumps(
            {
                "ok": True,
                "schema": res["schema"],
                "dry_run": res["dry_run"],
                "total_items_harvested": res["total_items_harvested"],
                "total_quarantined_offensive": res["total_quarantined_offensive"],
                "feed_out": str(FEED_OUT_PATH),
                "audit_out": str(AUDIT_OUT_PATH),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
