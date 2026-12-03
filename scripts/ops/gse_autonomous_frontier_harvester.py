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
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.gse_env_loader import load_gse_env  # noqa: E402
from scripts.ops.gse_openalex_client import search_openalex_works  # noqa: E402
FEED_OUT_PATH = REPO_ROOT / "brain" / "feeds" / "2026-11-25" / "autonomous_frontier_research_harvest.jsonl"
AUDIT_OUT_PATH = REPO_ROOT / "data" / "audits" / "autonomous_frontier_harvester_latest.json"

DEFAULT_KATANA_EXE = Path(r"C:\Users\Garrett\AppData\Roaming\npm\katana.exe")
ALLOWLIST_KATANA_HOSTS: frozenset[str] = frozenset(
    {
        "arxiv.org",
        "www.arxiv.org",
        "export.arxiv.org",
        "alphaxiv.org",
        "www.alphaxiv.org",
        "open-source-football.com",
        "www.open-source-football.com",
        "nflverse.com",
        "www.nflverse.com",
        "sumersports.com",
        "www.sumersports.com",
        "paperswithcode.com",
    }
)

ALLOWLIST_BENIGN_REPO_IDS: frozenset[str] = frozenset(
    {
        "projectdiscovery/katana",
        "projectdiscovery/awesome-search-queries",
        "ory/hydra",
        "ashleve/lightning-hydra-template",
        "bilawalsidhu/gods-eye-view",
        "threatdefence/agentic-attack-detections",
        "zupit/horusec",
        "noobleprime/bot-sleuth-bot_public",
        "c0nw0nk/nginx-lua-anti-ddos",
        "exorust/torchleet",
        "conorwilliams/libfork",
        "labuladong/fucking-algorithm",
        "obra/youtube2webpage",
        "doomemacs/core",
        "fla-org/flame",
        "caiuswang/regin",
        "pawelmalak/flame",
        "tesseract-ocr/tesseract",
        "ciphey/ciphey",
        "withsecurelabs/doublepulsar-detection-script",
        "yara-rules/rules",
    }
)

OFFENSIVE_QUARANTINE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:hawkar-usls/janus-demiurge|janus[-_]?demiurge)", re.I),
    re.compile(r"(?:credsniper|evilginx|phish[-_]?kit|love[-_]?phish|zphiser|fakelogon|blackeye)", re.I),
    re.compile(r"(?:2fa|otp)[-_]?(?:bypass|crack|extract)|crackedauth|extract_otp|2f2chrome", re.I),
    re.compile(r"(?:crackmapexec|thc-hydra|openwall(?:\.com)?/john|johnny|hashcat|cracklab|cracktivat|icloudcracker|idict|free-appleid|inc-icloud|idm_cracker|hate_crack|hashtopolis|navicatcracker|auth-cracker|wifi-password-tester|pw-manager-2fa|passvault-audit)", re.I),
    re.compile(r"(?:mhddos|ddos|lummac2|pysilon|adamantium[-_]?thief|bad[-_]?pdf|wormgpt|steal-an-egg|pet-simulator-99|jcraig949jfi/prometheus|hyperdm|unshackle|sigthief|infinition/bjorn)", re.I),
    re.compile(r"(?:scan4all|mailaccess|osintgram|torbot|evil[-_]?winrm|evil[-_]?m5|evil-huawei|dedsec|decepticon|masquerad|masqoverflow|artex|scopeweaver|theharvester|spiderfoot|amass|nuclei|naabu|uncover|proxify|dnsx|vulnx|shuffledns|asnmap|cloudlist|chaos-client)", re.I),
    re.compile(r"(?:pagodo|claude-osint|dorks-collections|dork-runner|dorking-scout|troll-hunter|hacktricks|awesome-osint|osint-framework|sinwindie/osint|photon|heroku-cybertor|6abd/horus|divinelabio/argus|tool-x|sherlock|zixun/godeye|project-eyes-on|non-typical-osint|h8mail|hack-sql|rsmangler|mentalist|hydralauncher|hydra-db|k8tools|awesome-hacking|travel-hacking|agentic-hacking|darknet-mcp|ramibot|torrent-search-mcp|inarrow12/angler|cybertexpert03-rgb/aether|hackdome|realwaan/otog|programmer-job-blacklist)", re.I),
    re.compile(r"\b(?:credential\s+harvest|password\s+cracker|malware|ransomware|keylogger|trojan|botnet|reverse\s+shell)\b", re.I),
    re.compile(r"(?:binary[-_ ]reverse[-_ ]engineering|darknet[-_ ]mcp|morluto/rea)", re.I),
    re.compile(r"(?:stuxnet|eternal[-_]?blue|cve[-_]?2017[-_]?0144|doublepulsar|equationgroupleak|mimikatz|pypykatz|impacket|cobalt[-_]?strike|metasploit|grayfish|grey[-_]?fish|fanny\.bmp|duqu|malware[-_]?sample|lycaonindustries/regin|loneicewolf|funnywolf/viper|wechat[-_]?dump|leo4j/amnesiac|red[-_]?team[-_]?tools|redteam[-_]?tools|awesome[-_]?pentest|ethical[-_]?hacking|hacker[-_]?roadmap|rockyou|sqlmap|ffuf|rustscan|masscan|zmap|fscan|tscanplus|chainreactors/gogo|railgun|atscan|xrcross|redamon|pentestgpt|keyfinder)", re.I),
    re.compile(r"(?:of[-_]?scraper|ofscraper|of[-_]?dl|of[-_]?drm|pywidevine|cdrm[-_]?project|maigret|holehe|blackbird|nebulaosint|naminter|username[-_]?anarchy|aliens[-_]?eye|voidscan|user[-_]?scanner|email[-_]?osint|openosint|social[-_]?analyzer|d4rk[-_]?intel|osint[-_]?kit|osint[-_]?arsenal|modern[-_]?osint|dehashed|leakcheck|snusbase|intelx|leak[-_]?lookup|osintleak|epieos|ghunt|spycloud|hudsonrock|leakradar|leakix|intelbase|proxynova|ilyasscodex/artex)", re.I),
)

PERMISSIVE_LICENSES: frozenset[str] = frozenset(
    {"MIT", "Apache-2.0", "BSD-3-Clause", "BSD-2-Clause", "ISC", "Unlicense", "CC0-1.0"}
)
COPYLEFT_LICENSES: frozenset[str] = frozenset({"GPL-2.0", "GPL-3.0", "AGPL-3.0", "LGPL-3.0", "SSPL-1.0"})

GITHUB_FRONTIER_QUERIES: tuple[str, ...] = (
    '"conformal prediction" calibration language:Python',
    '"bradley-terry" ranking OR preference language:Python',
    'nfl "play-by-play" OR epa language:Python',
    '"brier score" OR "proper scoring" calibration language:Python',
    '"dixon-coles" football OR soccer language:Python',
)

OPENALEX_FRONTIER_QUERIES: tuple[str, ...] = (
    "National Football League betting spread calibration conformal",
    "Bradley-Terry non-transitive pairwise preference learning",
    "selective classification abstention conformal prediction calibration",
    "Venn-Abers calibration smooth expected calibration error forecasting",
    "EWMA player usage survival injury hazard NFL tracking",
)

ARXIV_FRONTIER_QUERIES: tuple[str, ...] = (
    '(all:"conformal prediction" OR all:"proper scoring rule") AND (all:calibration OR all:forecasting)',
    '(all:"National Football League" OR all:"American football") AND (all:bayesian OR all:kalman OR all:probability)',
    '(all:"Venn-Abers" OR all:"beta calibration") AND (all:forecasting OR all:probability)',
    '(all:"survival analysis" OR all:"exponentially weighted") AND (all:sports OR all:injury OR all:football)',
)

S2_FRONTIER_QUERIES: tuple[str, ...] = (
    "NFL win probability calibration conformal prediction",
    "Davidson Bradley-Terry Dixon-Coles sports forecasting",
)

HF_FRONTIER_QUERIES: tuple[str, ...] = ("nfl", "conformal calibration", "sports forecasting")


def is_quarantined_offensive_item(
    name: str,
    description: str = "",
    topics: Sequence[str] = (),
    url: str = "",
) -> tuple[bool, str | None]:
    """Fail-closed quarantine check rejecting offensive security, phishing, cracking & DDoS repos."""
    norm_name = (name or "").strip().lower()
    if norm_name in ALLOWLIST_BENIGN_REPO_IDS:
        return False, None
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
    """Extract real function/class names and math indicators from multi-language source code."""
    prims: list[str] = []
    for line in source_text.splitlines():
        s = line.strip()
        m_py = re.match(r"^(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", s)
        if m_py and not m_py.group(1).startswith("_"):
            prims.append(m_py.group(1))
            continue
        m_ts = re.match(r"^export\s+(?:async\s+)?(?:function|class|const|interface|type)\s+([A-Za-z_][A-Za-z0-9_]*)", s)
        if m_ts:
            prims.append(m_ts.group(1))
            continue
        m_r = re.match(r"^([A-Za-z.][A-Za-z0-9_.]*)\s*(?:<-|=)\s*function\s*\(", s)
        if m_r and not m_r.group(1).startswith("."):
            prims.append(m_r.group(1))
            continue
        m_go = re.match(r"^func\s+(?:\([^)]+\)\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*\(", s)
        if m_go:
            prims.append(m_go.group(1))
            continue
        m_rs = re.match(r"^(?:pub\s+)?(?:fn|struct|enum|trait)\s+([A-Za-z_][A-Za-z0-9_]*)", s)
        if m_rs:
            prims.append(m_rs.group(1))
    seen: set[str] = set()
    uniq: list[str] = []
    for p in prims:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq[:40]


def _extract_ipynb_code(raw_ipynb: str) -> str:
    """Extract concatenated code cells from a Jupyter notebook JSON payload."""
    try:
        nb = json.loads(raw_ipynb)
        cells = nb.get("cells") or []
        parts: list[str] = []
        for cell in cells:
            if cell.get("cell_type") == "code":
                src = cell.get("source") or []
                parts.append("".join(src) if isinstance(src, list) else str(src))
        return "\n".join(parts)
    except Exception:
        return ""


INSPECTABLE_CODE_EXTS: tuple[str, ...] = (
    ".py", ".ts", ".js", ".r", ".R", ".ipynb", ".go", ".rs", ".jl", ".cpp", ".hpp", ".sql"
)
DEEP_INSPECT_OUT_PATH = REPO_ROOT / "data" / "audits" / "frontier_repos_deep_inspection_2026_11_25.json"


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


def _decode_github_file_source(full_name: str, rel_path: str) -> str:
    c_obj = _gh_api_json(f"repos/{full_name}/contents/{urllib.parse.quote(rel_path)}")
    b64 = (c_obj or {}).get("content")
    if isinstance(b64, str) and b64.strip():
        try:
            raw = base64.b64decode(b64).decode("utf-8", errors="ignore")
            if rel_path.lower().endswith(".ipynb"):
                return _extract_ipynb_code(raw)
            return raw
        except Exception:
            return ""
    return ""


def _prioritize_repo_code_paths(tree_entries: Sequence[Mapping[str, Any]], max_files: int) -> list[str]:
    candidates: list[tuple[int, str]] = []
    for t in tree_entries:
        p = str(t.get("path") or "")
        low = p.lower()
        if t.get("type") not in (None, "blob"):
            continue
        if not low.endswith(INSPECTABLE_CODE_EXTS):
            continue
        if any(skip in low for skip in ("node_modules/", ".venv/", "dist/", "build/", "__pycache__/", "/tests/", "/test/", "test_")):
            continue
        prio = 50
        if any(k in low for k in ("src/", "lib/", "core/", "models/", "calibration/", "scoring", "metric", "bayes", "kalman", "conformal", "brier", "bradley", "dixon", "predict", "engine", "cascade", "dag")):
            prio -= 30
        if low.endswith((".py", ".ts", ".r", ".ipynb")):
            prio -= 10
        candidates.append((prio, p))
    candidates.sort(key=lambda pair: (pair[0], len(pair[1]), pair[1]))
    return [p for _, p in candidates[:max_files]]


def inspect_github_repos_file_by_file(
    repo_specs: Sequence[str],
    max_files_per_repo: int = 25,
    write_output: bool = True,
) -> dict[str, Any]:
    """Deep file-by-file AST/symbol inspection of candidate GitHub repos with fail-closed quarantine."""
    existing_symbols = _collect_existing_gse_symbols()
    inspected: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    seen: set[str] = set()

    for raw_spec in repo_specs:
        norm = raw_spec.strip().replace("https://github.com/", "").strip("/")
        if not norm or "/" not in norm or norm.lower() in seen:
            continue
        seen.add(norm.lower())

        q_flag, q_reason = is_quarantined_offensive_item(norm, "", (), f"https://github.com/{norm}")
        if q_flag:
            quarantined.append(
                {
                    "repo": norm,
                    "disposition": "HARD_REJECTED_OFFENSIVE_QUARANTINE",
                    "reason": str(q_reason),
                    "fetched": False,
                    "inspected_files": 0,
                }
            )
            continue

        meta = _gh_api_json(f"repos/{norm}")
        if not meta or not isinstance(meta, dict) or meta.get("message") == "Not Found":
            errors.append({"repo": norm, "error": "repo_not_found_or_rate_limited"})
            continue

        desc = str(meta.get("description") or "")
        topics = [str(t) for t in (meta.get("topics") or [])]
        q_flag2, q_reason2 = is_quarantined_offensive_item(norm, desc, topics, str(meta.get("html_url") or ""))
        if q_flag2:
            quarantined.append(
                {
                    "repo": norm,
                    "disposition": "HARD_REJECTED_OFFENSIVE_QUARANTINE",
                    "reason": str(q_reason2),
                    "fetched": False,
                    "inspected_files": 0,
                }
            )
            continue

        spdx = str((meta.get("license") or {}).get("spdx_id") or "NONE")
        lic_info = classify_spdx_license(spdx)
        branch = str(meta.get("default_branch") or "main")
        tree_data = _gh_api_json(f"repos/{norm}/git/trees/{branch}?recursive=1")
        entries = (tree_data or {}).get("tree") or []
        all_code_count = sum(1 for t in entries if str(t.get("path") or "").lower().endswith(INSPECTABLE_CODE_EXTS))
        target_paths = _prioritize_repo_code_paths(entries, max_files=max_files_per_repo)

        file_summaries: list[dict[str, Any]] = []
        all_prims: list[str] = []
        for cp in target_paths:
            src_txt = _decode_github_file_source(norm, cp)
            if not src_txt:
                continue
            prims = _extract_python_ts_primitives(src_txt)
            file_summaries.append(
                {
                    "path": cp,
                    "bytes": len(src_txt.encode("utf-8", errors="ignore")),
                    "lines": len(src_txt.splitlines()),
                    "primitives": prims[:25],
                }
            )
            for p in prims:
                if p not in all_prims:
                    all_prims.append(p)

        novelty = score_candidate_novelty(norm, desc, all_prims[:40], existing_symbols, lic_info)
        inspected.append(
            {
                "repo": norm,
                "url": str(meta.get("html_url") or f"https://github.com/{norm}"),
                "stars": int(meta.get("stargazers_count") or 0),
                "language": str(meta.get("language") or "Unknown"),
                "description": desc[:320],
                "license": lic_info,
                "total_code_files_in_tree": all_code_count,
                "inspected_file_count": len(file_summaries),
                "extracted_primitives": all_prims[:50],
                "files": file_summaries,
                "novelty_score": novelty,
            }
        )

    report = {
        "schema": "gse.frontier_repos_deep_inspection.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_repos_requested": len(seen),
        "total_legitimate_inspected": len(inspected),
        "total_quarantined_offensive": len(quarantined),
        "total_not_found_or_skipped": len(errors),
        "quarantined_repos": quarantined,
        "errors": errors,
        "inspected_repos": inspected,
    }
    if write_output:
        DEEP_INSPECT_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        DEEP_INSPECT_OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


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
    load_gse_env(REPO_ROOT)
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for q in OPENALEX_FRONTIER_QUERIES:
        if len(out) >= max_items:
            break
        res = search_openalex_works(q, per_page=min(5, max_items))
        if not res.get("ok"):
            continue
        for w in res.get("items") or []:
            if len(out) >= max_items:
                break
            wid = str(w.get("openalex_id") or "").strip()
            title = str(w.get("title") or "").strip()
            if not wid or wid in seen_ids or not title:
                continue
            seen_ids.add(wid)
            lic_info = classify_spdx_license("CC0-1.0")
            topics = [str(t) for t in (w.get("topics") or []) if str(t).strip()]
            keywords = [str(k) for k in (w.get("keywords") or []) if str(k).strip()]
            prims = topics[:5] + [k for k in keywords[:5] if k not in topics]
            abstract_txt = str(w.get("abstract_excerpt") or "")
            summary_txt = abstract_txt or ", ".join(prims)
            out.append(
                {
                    "id": f"openalex:{wid.rsplit('/', 1)[-1]}",
                    "source": "openalex",
                    "title": title,
                    "url": wid,
                    "doi": str(w.get("doi") or ""),
                    "year": w.get("publication_year"),
                    "cited_by_count": int(w.get("cited_by_count") or 0),
                    "is_oa": bool(w.get("is_oa", False)),
                    "oa_pdf_url": str(w.get("oa_pdf_url") or ""),
                    "topics": topics,
                    "keywords": keywords,
                    "summary": summary_txt[:400],
                    "extracted_primitives": prims,
                    "license": lic_info,
                    "novelty_score": score_candidate_novelty(title, summary_txt, prims, existing_symbols, lic_info),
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


def harvest_semantic_scholar_frontier(
    max_items: int,
    existing_symbols: set[str],
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    """Query Semantic Scholar Graph API for calibration/forecasting papers (graceful on 429)."""
    if dry_run:
        return []
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for q in S2_FRONTIER_QUERIES:
        if len(out) >= max_items:
            break
        enc = urllib.parse.quote(q)
        url = f"https://api.semanticscholar.org/graph/v1/paper/search?query={enc}&limit={min(5, max_items)}&fields=title,year,citationCount,url,abstract"
        raw = _http_get_text(url, timeout=10.0)
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue
        for w in (data.get("data") or []):
            if len(out) >= max_items:
                break
            pid = str(w.get("paperId") or "").strip()
            title = str(w.get("title") or "").strip()
            if not pid or pid in seen_ids or not title:
                continue
            seen_ids.add(pid)
            abstr = str(w.get("abstract") or "")[:360]
            lic_info = classify_spdx_license("CLEAN_ROOM_RESEARCH_PAPER")
            out.append(
                {
                    "id": f"s2:{pid}",
                    "source": "semantic_scholar",
                    "title": title,
                    "url": str(w.get("url") or f"https://www.semanticscholar.org/paper/{pid}"),
                    "year": w.get("year"),
                    "cited_by_count": int(w.get("citationCount") or 0),
                    "summary": abstr or title,
                    "extracted_primitives": [],
                    "license": lic_info,
                    "novelty_score": score_candidate_novelty(title, abstr, [], existing_symbols, lic_info),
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
    """Run katana / katana.exe strictly on allow-listed academic/football research URLs."""
    local_katana = Path.home() / ".local" / "bin" / "katana"
    go_katana = Path.home() / "go" / "bin" / "katana"
    katana_bin = (
        str(DEFAULT_KATANA_EXE)
        if DEFAULT_KATANA_EXE.is_file()
        else (
            shutil.which("katana")
            or (str(local_katana) if local_katana.is_file() else "")
            or (str(go_katana) if go_katana.is_file() else "")
        )
    )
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

    if not katana_bin:
        return {"executed": False, "reason": "katana_binary_not_found", "discovered_urls": [], "rejected_urls": rejected}

    import tempfile

    discovered: list[str] = []
    for target in allowed[:3]:
        with tempfile.NamedTemporaryFile(prefix="gse_fkatana_", suffix=".txt", delete=False) as tf:
            tmp_out = Path(tf.name)
        out_lines: list[str] = []
        try:
            proc = subprocess.run(
                [
                    katana_bin,
                    "-u",
                    target,
                    "-d",
                    "1",
                    "-ct",
                    "8s",
                    "-duc",
                    "-nc",
                    "-silent",
                    "-timeout",
                    "6",
                    "-c",
                    "5",
                    "-o",
                    str(tmp_out),
                ],
                capture_output=True,
                text=True,
                timeout=14,
                check=False,
            )
            if proc.stdout:
                out_lines.extend(proc.stdout.splitlines())
        except subprocess.TimeoutExpired as exc:
            raw_so = exc.stdout.decode("utf-8", errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            out_lines.extend(raw_so.splitlines())
        except Exception:
            pass
        if tmp_out.is_file():
            out_lines.extend(tmp_out.read_text(encoding="utf-8", errors="ignore").splitlines())
            tmp_out.unlink(missing_ok=True)
        for line in out_lines:
            s = line.strip()
            h = urllib.parse.urlparse(s).hostname or ""
            if s.startswith("https://") and h.lower() in ALLOWLIST_KATANA_HOSTS and s not in discovered:
                discovered.append(s)
                if len(discovered) >= max_items:
                    break

    if len(discovered) < max_items:
        href_re = re.compile(r'href=["\']([^"\'>\s#]+)["\']', re.IGNORECASE)
        for target in allowed[:3]:
            raw_html = _http_get_text(target, timeout=8.0)
            if not raw_html:
                continue
            for m in href_re.finditer(raw_html):
                u_hit = urllib.parse.urljoin(target, m.group(1))
                h_hit = (urllib.parse.urlparse(u_hit).hostname or "").lower()
                if u_hit.startswith("https://") and h_hit in ALLOWLIST_KATANA_HOSTS and u_hit not in discovered:
                    discovered.append(u_hit)
                    if len(discovered) >= max_items:
                        break

    return {
        "executed": True,
        "katana_bin": katana_bin,
        "discovered_urls": discovered[:max_items],
        "rejected_urls": rejected,
    }


def run_autonomous_frontier_harvest(
    sources: Sequence[str] = ("github", "openalex", "arxiv", "s2", "hf", "kaggle"),
    max_per_source: int = 5,
    dry_run: bool = False,
    katana_crawl: bool = False,
    write_outputs: bool = True,
) -> dict[str, Any]:
    """Run unified multi-source frontier sweep and emit trainer-ready feed + audit JSON."""
    load_gse_env(REPO_ROOT)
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
    if "s2" in src_set:
        all_items.extend(harvest_semantic_scholar_frontier(max_per_source, existing_symbols, dry_run=dry_run))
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
        for ku in katana_res.get("discovered_urls") or []:
            lic_info = classify_spdx_license("CLEAN_ROOM_WEB_RESEARCH")
            all_items.append(
                {
                    "id": f"katana:{hashlib.sha1(ku.encode('utf-8')).hexdigest()[:12]}",
                    "source": "katana_allowlisted_crawl",
                    "title": ku,
                    "url": ku,
                    "summary": "Discovered via ProjectDiscovery katana.exe allow-listed research crawl",
                    "extracted_primitives": [],
                    "license": lic_info,
                    "novelty_score": score_candidate_novelty(ku, "conformal nfl calibration", [], existing_symbols, lic_info),
                }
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
    parser.add_argument("--sources", default="github,openalex,arxiv,s2,hf,kaggle", help="Comma-separated sources")
    parser.add_argument("--max-per-source", type=int, default=5)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--katana-crawl", action="store_true")
    parser.add_argument("--inspect-repos", default="", help="Comma-separated GitHub owner/repo specs for file-by-file audit")
    parser.add_argument("--inspect-repos-file", default="", help="Path to newline/comma-separated GitHub repo specs")
    parser.add_argument("--max-files-per-repo", type=int, default=25)
    args = parser.parse_args(argv)

    inspect_report: dict[str, Any] | None = None
    repo_specs: list[str] = []
    if args.inspect_repos.strip():
        repo_specs.extend([s.strip() for s in args.inspect_repos.split(",") if s.strip()])
    if args.inspect_repos_file.strip():
        p = Path(args.inspect_repos_file.strip())
        if p.is_file():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                line_c = line.strip()
                if line_c and not line_c.startswith("#"):
                    repo_specs.extend([s.strip() for s in line_c.split(",") if s.strip()])
    if repo_specs:
        inspect_report = inspect_github_repos_file_by_file(
            repo_specs,
            max_files_per_repo=max(1, int(args.max_files_per_repo)),
            write_output=True,
        )

    res = run_autonomous_frontier_harvest(
        sources=[s.strip() for s in args.sources.split(",") if s.strip()],
        max_per_source=max(1, int(args.max_per_source)),
        dry_run=bool(args.dry_run),
        katana_crawl=bool(args.katana_crawl),
        write_outputs=True,
    )
    out_obj: dict[str, Any] = {
        "ok": True,
        "schema": res["schema"],
        "dry_run": res["dry_run"],
        "total_items_harvested": res["total_items_harvested"],
        "total_quarantined_offensive": res["total_quarantined_offensive"],
        "katana_executed": bool((res.get("katana_crawl") or {}).get("executed")),
        "katana_discovered": len((res.get("katana_crawl") or {}).get("discovered_urls") or []),
        "feed_out": str(FEED_OUT_PATH),
        "audit_out": str(AUDIT_OUT_PATH),
    }
    if inspect_report is not None:
        out_obj["repo_deep_inspection"] = {
            "total_repos_requested": inspect_report["total_repos_requested"],
            "total_legitimate_inspected": inspect_report["total_legitimate_inspected"],
            "total_quarantined_offensive": inspect_report["total_quarantined_offensive"],
            "total_not_found_or_skipped": inspect_report["total_not_found_or_skipped"],
            "out_path": str(DEEP_INSPECT_OUT_PATH),
        }
    print(json.dumps(out_obj, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
