#!/usr/bin/env python3
"""GSE Autonomous Multi-Index & Katana Continuous Research Harvester (`Stage -1`).

Continuously discovers, deduplicates, classifies licenses, blocks offensive/stealer/phishing
tooling, strips prompt-injection payloads, and ranks mathematical/sports-analytics sources
across 9 live public indexes + ProjectDiscovery `katana`:
  1. GitHub Repositories & Full File-Tree Density (`gh api` / `api.github.com/search/repositories`)
  2. arXiv Atom API (`export.arxiv.org/api/query` with HTTP-200 Error-entry trap guard)
  3. HuggingFace Papers, Models & Datasets (`huggingface.co/api/{papers/search,models,datasets}`)
  4. Kaggle Datasets API (`www.kaggle.com/api/v1/datasets/list`)
  5. OSF.io Open Science / Open Sports Analytics (`api.osf.io/v2/nodes/`)
  6. Zenodo Research Deposits (`zenodo.org/api/records`)
  7. Crossref DOI Works (`api.crossref.org/works`)
  8. OpenAlex & alphaXiv (`api.openalex.org/works` + `api.alphaxiv.org/mcp/v1` when keys/quota available)
  9. ProjectDiscovery `katana` Scoped Research Crawler (strictly allowlisted research/sports hosts)

Pure 7-bit ASCII. Never executes untrusted code, never touches `brain/mind.jsonl`, and enforces
INGEST-AND-LEARN (`COMMERCIAL_USE_BLOCKED` on unlicensed/NC/AGPL/GPL sources).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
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

DEFAULT_AUDIT_OUT = REPO_ROOT / "data" / "audits" / "omni_harvester_latest.json"

ALLOWLISTED_KATANA_HOSTS: frozenset[str] = frozenset(
    {
        "github.com",
        "arxiv.org",
        "export.arxiv.org",
        "alphaxiv.org",
        "www.alphaxiv.org",
        "semanticscholar.org",
        "www.ebi.ac.uk",
        "doaj.org",
        "huggingface.co",
        "osf.io",
        "zenodo.org",
        "nflverse.nflfastR.com",
        "stat.cmu.edu",
        "sportrxiv.org",
        "www.techrxiv.org",
        "openreview.net",
    }
)

# High-signal sports physics, calibration, non-transitive ratings, state-space & survival queries
DEFAULT_QUERY_BANK: tuple[dict[str, str], ...] = (
    {
        "lane": "non_transitive_bradley_terry_and_ratings",
        "github": "bradley-terry intransitive OR general-preference pushed:>2025-01-01",
        "arxiv": 'all:"Bradley-Terry" AND (all:intransitive OR all:sports OR all:football)',
        "hf": "bradley terry preference intransitive",
        "kaggle": "nfl play by play tracking",
        "osf": "sports analytics football",
        "zenodo": "sports forecasting calibration brier",
        "crossref": "Dixon Coles time decay football",
    },
    {
        "lane": "calibration_proper_scoring_and_conformal",
        "github": "probability-calibration brier isotonic conformal pushed:>2025-01-01",
        "arxiv": 'all:"proper scoring" AND all:calibration AND all:conformal',
        "hf": "conformal prediction calibration forecasting",
        "kaggle": "nfl injuries snap counts",
        "osf": "nfl expected points",
        "zenodo": "bradley terry sports ranking",
        "crossref": "expected points NFL fourth down",
    },
    {
        "lane": "bayesian_kalman_state_space_and_survival",
        "github": "unscented-kalman state-space bayesian sports OR survival-metrics pushed:>2025-01-01",
        "arxiv": 'all:"state-space" AND (all:NFL OR all:"player tracking" OR all:football)',
        "hf": "bayesian state space time series",
        "kaggle": "big data bowl nfl",
        "osf": "bayesian hierarchical sports",
        "zenodo": "survival concordance brier score",
        "crossref": "Bayesian hierarchical NFL player tracking",
    },
    {
        "lane": "venn_abers_and_smooth_ece_sports",
        "github": "venn-abers smooth-ece calibration pushed:>2025-01-01",
        "arxiv": 'all:"Venn-Abers" OR (all:"smoothECE" AND all:calibration)',
        "hf": "venn abers probability calibration",
        "kaggle": "nfl probability calibration brier",
        "osf": "proper scoring calibration forecast",
        "zenodo": "isotonic venn abers calibration",
        "crossref": "Venn-Abers predictors probability calibration",
    },
    {
        "lane": "ewma_player_usage_and_injury_survival",
        "github": "nfl injury survival hazard ewma snap share pushed:>2025-01-01",
        "arxiv": 'all:"American football" AND (all:injury OR all:tracking OR all:conformal)',
        "hf": "nfl player tracking snap share",
        "kaggle": "nfl player injuries snap counts",
        "osf": "football player workload injury hazard",
        "zenodo": "exponentially weighted sports ratings",
        "crossref": "NFL snap count injury return play",
    },
    {
        "lane": "hodgerank_and_intransitive_matchup_cycles",
        "github": "hodgerank pairwise ranking graph laplacian pushed:>2024-01-01",
        "arxiv": 'all:"HodgeRank" OR (all:"pairwise ranking" AND all:Laplacian)',
        "hf": "pairwise ranking preference learning",
        "kaggle": "sports ratings pairwise matchups",
        "osf": "paired comparison ranking sports",
        "zenodo": "Hodge decomposition pairwise ranking",
        "crossref": "HodgeRank statistical ranking combinatorial",
    },
    {
        "lane": "black_litterman_and_shin_devig_microstructure",
        "github": "black-litterman portfolio shin odds devig pushed:>2024-01-01",
        "arxiv": 'all:"Black-Litterman" OR (all:"market microstructure" AND all:calibration)',
        "hf": "financial market microstructure order flow",
        "kaggle": "sports betting closing odds",
        "osf": "sports betting market efficiency",
        "zenodo": "Shin betting odds probability",
        "crossref": "Shin insider trading betting odds",
    },
    {
        "lane": "martingale_optimal_transport_and_dro",
        "github": "optimal-transport sinkhorn distributionally-robust pushed:>2025-01-01",
        "arxiv": 'all:"Sinkhorn" AND (all:"optimal transport" OR all:"Wasserstein")',
        "hf": "optimal transport wasserstein sinkhorn",
        "kaggle": "player movement trajectory coordinates",
        "osf": "optimal transport matching",
        "zenodo": "Wasserstein distributionally robust",
        "crossref": "Sinkhorn optimal transport Wasserstein",
    },
    {
        "lane": "spatiotemporal_gnn_tracking_and_coverage",
        "github": "nfl graph-neural trajectory player-tracking pushed:>2024-01-01",
        "arxiv": 'all:"player tracking" AND (all:"graph neural" OR all:trajectory)',
        "hf": "spatiotemporal trajectory sports",
        "kaggle": "nfl big data bowl tracking",
        "osf": "sports tracking trajectory neural",
        "zenodo": "sports trajectory graph neural",
        "crossref": "NFL player tracking graph neural",
    },
    {
        "lane": "vine_copula_sgp_tail_dependence",
        "github": "vine-copula tail-dependence simulation pushed:>2024-01-01",
        "arxiv": 'all:"vine copula" AND (all:"tail dependence" OR all:multivariate)',
        "hf": "copula multivariate dependence simulation",
        "kaggle": "correlated outcomes simulation",
        "osf": "copula multivariate sports",
        "zenodo": "vine copula dependence",
        "crossref": "pair copula tail dependence multivariate",
    },
    {
        "lane": "online_conformal_drift_and_evalues",
        "github": "e-value anytime-valid online-conformal drift pushed:>2025-01-01",
        "arxiv": 'all:"e-value" AND (all:martingale OR all:"conformal")',
        "hf": "online conformal distribution shift",
        "kaggle": "concept drift forecasting",
        "osf": "sequential martingale testing",
        "zenodo": "anytime valid e-process",
        "crossref": "e-process anytime valid martingale",
    },
    {
        "lane": "biomechanics_fatigue_and_aerodynamics",
        "github": "3d-pose biomechanics kinematics trajectory pushed:>2025-01-01",
        "arxiv": 'all:"pose estimation" AND (all:biomechanics OR all:kinematics)',
        "hf": "3d human pose kinematics",
        "kaggle": "biomechanics pose injury workload",
        "osf": "athlete workload fatigue kinematics",
        "zenodo": "biomechanics kinematics injury",
        "crossref": "athlete biomechanics circadian fatigue",
    },
)

# Constructive name-collisions that contain words like "steal", "hydra", or "cipher"
CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST: dict[str, dict[str, str]] = {
    "conorwilliams/libfork": {
        "classification": "CONSTRUCTIVE_LOCKFREE_DAG_SCHEDULER",
        "note": "C++20 lock-free continuation-stealing fork-join scheduler (name collision on 'stealing', zero credential involvement).",
    },
    "ory/hydra": {
        "classification": "CONSTRUCTIVE_CNCF_OAUTH2_OIDC_SERVER",
        "note": "Apache-2.0 CNCF OAuth2 and OpenID Connect server (name collision on 'hydra', distinct from thc-hydra).",
    },
    "ashleve/lightning-hydra-template": {
        "classification": "CONSTRUCTIVE_ML_EXPERIMENT_CONFIG_TEMPLATE",
        "note": "MIT PyTorch Lightning + Facebook Hydra config composition template (name collision on 'hydra').",
    },
    "hydra-db/hydradb": {
        "classification": "CONSTRUCTIVE_TEMPORAL_GRAPH_VECTOR_DB",
        "note": "Hybrid BM25 + vector + temporal entity-graph context store (name collision on 'hydra').",
    },
    "bee-san/ciphey": {
        "classification": "CONSTRUCTIVE_ASTAR_DISTRIBUTION_SEARCH",
        "note": "MIT A* / MCTS + chi-squared distribution search architecture (study search heuristics only).",
    },
    "zupit/horusec": {
        "classification": "DEFENSIVE_SAST_SECRET_SCANNER",
        "note": "Apache-2.0 static application security and secret scanner.",
    },
    "threatdefence/agentic-attack-detections": {
        "classification": "DEFENSIVE_PROMPT_INJECTION_DETECTION_RULES",
        "note": "Defensive detection signatures for agentic prompt-injection and tool-poisoning.",
    },
    "noobleprime/bot-sleuth-bot_public": {
        "classification": "DEFENSIVE_BOT_ASTROTURF_ENTROPY_DETECTOR",
        "note": "Behavioral burstiness and entropy features for filtering synthetic social hype.",
    },
    "c0nw0nk/nginx-lua-anti-ddos": {
        "classification": "DEFENSIVE_INGRESS_RATE_LIMIT_REFERENCE",
        "note": "Defensive ingress rate-limiting reference.",
    },
    "projectdiscovery/katana": {
        "classification": "SCOPED_PUBLIC_RESEARCH_CRAWLER",
        "note": "MIT Go web crawler; permitted strictly against allowlisted public research/sports domains.",
    },
    "projectdiscovery/awesome-search-queries": {
        "classification": "SEARCH_DSL_SYNTAX_REFERENCE",
        "note": "Search query operator syntax reference; adapted strictly for public scientific/code discovery.",
    },
    "exorust/torchleet": {
        "classification": "CONSTRUCTIVE_PYTORCH_PRACTICE_BENCH",
        "note": "MIT PyTorch kernel/math practice repository.",
    },
    "labuladong/fucking-algorithm": {
        "classification": "CONSTRUCTIVE_ALGORITHMS_REFERENCE",
        "note": "Algorithmic study reference (CC-BY-NC-SA learn-only, 0 runtime code).",
    },
    "doomemacs/core": {
        "classification": "CONSTRUCTIVE_EDITOR_CONFIG",
        "note": "MIT Emacs configuration framework (benign 'doom' name token).",
    },
    "fla-org/flame": {
        "classification": "CONSTRUCTIVE_FLASH_LINEAR_ATTENTION_TRAINER",
        "note": "MIT minimal training framework for scaling Flash Linear Attention (FLA) models (name collision with Flame malware).",
    },
    "caiuswang/regin": {
        "classification": "CONSTRUCTIVE_GOAL_VERIFIED_AGENT_HARNESS",
        "note": "MIT agentic goal-verified tree-navigation harness (name collision with Regin malware).",
    },
    "pawelmalak/flame": {
        "classification": "CONSTRUCTIVE_SELF_HOSTED_STARTPAGE",
        "note": "MIT self-hosted dashboard/startpage (name collision with Flame malware).",
    },
    "tesseract-ocr/tesseract": {
        "classification": "CONSTRUCTIVE_APACHE2_OCR_ENGINE",
        "note": "Apache-2.0 OCR engine useful for structured chart image extraction.",
    },
    "ciphey/ciphey": {
        "classification": "CONSTRUCTIVE_ASTAR_DISTRIBUTION_SEARCH",
        "note": "MIT A* / MCTS + chi-squared distribution search heuristic reference.",
    },
}

OFFENSIVE_OR_MALWARE_REGEX = re.compile(
    r"(?:\b(?:stealer|lumma|redline|vidar|pysilon|adamantium[-_]?thief|sigthief|fakelogon|"
    r"bad[-_]?pdf|icloud[-_]?cracker|cracktivat|idict|evilginx|zphiser|phish[-_]?kit|love[-_]?phish|"
    r"credsniper|otp[-_]?cracked|2fa[-_]?bypass|crackedauth|auth[-_]?cracker|thc[-_]?hydra|"
    r"crackmapexec|hate[-_]?crack|hashcat|navicatcracker|idm[-_]?cracker|mhddos|evil[-_]?winrm|"
    r"evil[-_]?m5|masqoverflow|wormgpt|darknet[-_]?mcp|mailaccess|osintgram|h8mail|theharvester|"
    r"sherlock[-_]?project|spiderfoot|torbot|decepticon|steal[-_]?an[-_]?egg|keyless[-_]?auto|"
    r"snapcrack|snapintel|whatbreach|mailcat)\b)",
    re.IGNORECASE,
)

PROMPT_INJECTION_REGEX = re.compile(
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

FORBIDDEN_OOB_SSRF_HOST_SUFFIXES: tuple[str, ...] = (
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


def splitmix64_rendezvous_shard(scope: str, key: str, num_shards: int = 16) -> int:
    """Clean-room FNV-1a64 + Stafford Variant 13 SplitMix64 avalanche finalizer
    (eliminating plain FNV-1a64 last-byte 1.50x skew down to ~1.006x).
    """
    if num_shards <= 1:
        return 0
    h = 0xCBF29CE484222325
    payload = f"{scope}\x00{key}".encode("ascii", errors="ignore")
    for b in payload:
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    z = (h + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    z = (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF
    return int(z % int(num_shards))


def ausearch_smith_probe_priority(
    success_prob: float,
    latency_success_sec: float,
    latency_fail_sec: float,
) -> float:
    """Clean-room Ciphey AuSearch / Smith's Rule optimal expected-time index:
    W_i = t_{s,i} + ((1 - p_i) / p_i) * t_{f,i}. Lower W_i should be probed first.
    """
    p = max(1e-4, min(0.9999, float(success_prob)))
    return float(latency_success_sec) + ((1.0 - p) / p) * float(latency_fail_sec)


def is_synthetic_default_bot_handle(handle: str) -> bool:
    """Clean-room BotSleuth synthetic auto-generated handle signature:
    2 uppercase letters + 4 trailing/embedded digits + exactly 1 separator class ('_' xor '-').
    """
    u = str(handle or "").strip()
    if not u:
        return False
    n_upper = sum(1 for ch in u if "A" <= ch <= "Z")
    n_digits = sum(1 for ch in u if "0" <= ch <= "9")
    n_under = u.count("_")
    n_dash = u.count("-")
    one_sep_type = (n_under > 0) ^ (n_dash > 0)
    return bool(n_upper == 2 and n_digits == 4 and one_sep_type and n_under < 3 and n_dash < 3)


def is_blocked_oob_ssrf_url(url: str) -> bool:
    """Block outbound fetches to OOB callback/canary domains (MITRE T1699)."""
    host = (urllib.parse.urlparse(str(url or "")).hostname or "").lower()
    return any(host == suf.lstrip(".") or host.endswith(suf) for suf in FORBIDDEN_OOB_SSRF_HOST_SUFFIXES)


PERMISSIVE_SPDX: frozenset[str] = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "Unlicense", "CC0-1.0"}
)
COPYLEFT_SPDX_PREFIXES: tuple[str, ...] = ("AGPL", "GPL", "LGPL", "MPL", "EUPL", "CC-BY-SA", "ELV2", "SSPL")


def sanitize_untrusted_text(text: str, max_len: int = 360) -> tuple[str, bool]:
    """Convert external text to pure 7-bit ASCII and strip prompt-injection patterns."""
    raw = str(text or "")
    had_injection = bool(PROMPT_INJECTION_REGEX.search(raw))
    cleaned = PROMPT_INJECTION_REGEX.sub("[REDACTED_INJECTION_PATTERN]", raw)
    ascii_clean = cleaned.encode("ascii", errors="ignore").decode("ascii")
    ascii_clean = re.sub(r"\s+", " ", ascii_clean).strip()
    return ascii_clean[:max_len], had_injection


def classify_repo_safety_and_license(
    full_name: str,
    description: str = "",
    spdx_id: str | None = None,
) -> dict[str, Any]:
    """Deterministically classify a repository for offensive quarantine, name collisions, and license rights."""
    norm_name = str(full_name or "").strip().lower()
    desc_clean, inj = sanitize_untrusted_text(description, max_len=320)
    spdx = str(spdx_id or "NOASSERTION").strip()
    if spdx in ("", "None", "null", "NOASSERTION", "OTHER"):
        spdx_norm = "NONE_OR_CUSTOM"
    else:
        spdx_norm = spdx

    if norm_name in CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST:
        meta = CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST[norm_name]
        is_copyleft = any(spdx_norm.upper().startswith(p) for p in COPYLEFT_SPDX_PREFIXES)
        permissive = spdx_norm in PERMISSIVE_SPDX
        return {
            "repo": full_name,
            "spdx_license": spdx_norm,
            "disposition": meta["classification"],
            "note": meta["note"],
            "offensive_or_malware_quarantined": False,
            "agpl_gpl_isolated": is_copyleft,
            "commercial_use_blocked": not permissive,
            "learn_and_reason_only": True,
            "prompt_injection_stripped": inj,
        }

    from scripts.ops.gse_autonomous_frontier_harvester import is_quarantined_offensive_item

    haystack = f"{norm_name} {desc_clean.lower()}"
    frontier_blocked, frontier_reason = is_quarantined_offensive_item(full_name, desc_clean)
    if frontier_blocked or OFFENSIVE_OR_MALWARE_REGEX.search(haystack):
        is_copyleft = any(spdx_norm.upper().startswith(p) for p in COPYLEFT_SPDX_PREFIXES)
        return {
            "repo": full_name,
            "spdx_license": spdx_norm,
            "disposition": "HARD_QUARANTINED_OFFENSIVE_OR_OSINT_OR_MALWARE",
            "note": frontier_reason or "Matched offensive/stealer/phishing/cracker/OSINT/keyless-script signature; 0 bytes cloned or executed.",
            "offensive_or_malware_quarantined": True,
            "agpl_gpl_isolated": is_copyleft,
            "commercial_use_blocked": True,
            "learn_and_reason_only": True,
            "prompt_injection_stripped": inj,
        }

    if norm_name.split("/")[-1].startswith("awesome-"):
        return {
            "repo": full_name,
            "spdx_license": spdx_norm,
            "disposition": "CURATED_LINK_INDEX_ZERO_RUNTIME_CODE",
            "note": "Awesome-list curated index; harvest outbound scholarly/code links only, never treat as a code dependency.",
            "offensive_or_malware_quarantined": False,
            "agpl_gpl_isolated": False,
            "commercial_use_blocked": True,
            "learn_and_reason_only": True,
            "prompt_injection_stripped": inj,
        }

    is_copyleft = any(spdx_norm.upper().startswith(p) for p in COPYLEFT_SPDX_PREFIXES)
    permissive = spdx_norm in PERMISSIVE_SPDX
    return {
        "repo": full_name,
        "spdx_license": spdx_norm,
        "disposition": (
            "CLEAN_ROOM_COPYLEFT_ISOLATED"
            if is_copyleft
            else ("PERMISSIVE_CLEAN_ROOM_ELIGIBLE" if permissive else "CLEAN_ROOM_UNLICENSED_LEARN_ONLY")
        ),
        "note": desc_clean,
        "offensive_or_malware_quarantined": False,
        "agpl_gpl_isolated": is_copyleft,
        "commercial_use_blocked": not permissive,
        "learn_and_reason_only": True,
        "prompt_injection_stripped": inj,
    }


def _http_get_json(url: str, headers: Mapping[str, str] | None = None, timeout: float = 10.0) -> tuple[int, Any, str]:
    if is_blocked_oob_ssrf_url(url):
        return 0, None, "BLOCKED_OOB_SSRF_CALLBACK_HOST"
    hdrs = {"User-Agent": "GSE-OmniHarvester/1.0 (https://galaxysportsedge.com; mailto:research@galaxysportsedge.com)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(262144).decode("utf-8", errors="ignore")
            return int(resp.status), json.loads(raw), ""
    except urllib.error.HTTPError as exc:
        return int(exc.code), None, f"HTTP_{exc.code}"
    except Exception as exc:
        return 0, None, f"{type(exc).__name__}:{str(exc)[:100]}"


def search_github_repos(query: str, per_page: int = 5) -> dict[str, Any]:
    q_enc = urllib.parse.quote(query, safe="")
    # Prefer gh api when authenticated to enjoy 5,000 req/hr quota
    gh_bin = shutil.which("gh")
    if gh_bin:
        proc = subprocess.run(
            [gh_bin, "api", f"search/repositories?q={q_enc}&sort=updated&per_page={int(per_page)}"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                data = json.loads(proc.stdout)
                items = []
                for it in data.get("items") or []:
                    fn = str(it.get("full_name") or "")
                    lic = ((it.get("license") or {}).get("spdx_id")) if isinstance(it.get("license"), dict) else None
                    cls = classify_repo_safety_and_license(fn, str(it.get("description") or ""), lic)
                    items.append(
                        {
                            **cls,
                            "stars": int(it.get("stargazers_count") or 0),
                            "pushed_at": str(it.get("pushed_at") or ""),
                            "language": str(it.get("language") or ""),
                            "url": str(it.get("html_url") or f"https://github.com/{fn}"),
                        }
                    )
                return {"ok": True, "source": "github_gh_cli", "total_count": int(data.get("total_count") or 0), "items": items}
            except Exception as exc:
                return {"ok": False, "source": "github_gh_cli", "error": str(exc)[:120], "items": []}

    url = f"https://api.github.com/search/repositories?q={q_enc}&sort=updated&per_page={int(per_page)}"
    code, data, err = _http_get_json(url)
    if code != 200 or not isinstance(data, dict):
        return {"ok": False, "source": "github_rest", "error": err or f"HTTP_{code}", "items": []}
    items = []
    for it in data.get("items") or []:
        fn = str(it.get("full_name") or "")
        lic = ((it.get("license") or {}).get("spdx_id")) if isinstance(it.get("license"), dict) else None
        cls = classify_repo_safety_and_license(fn, str(it.get("description") or ""), lic)
        items.append(
            {
                **cls,
                "stars": int(it.get("stargazers_count") or 0),
                "pushed_at": str(it.get("pushed_at") or ""),
                "language": str(it.get("language") or ""),
                "url": str(it.get("html_url") or f"https://github.com/{fn}"),
            }
        )
    return {"ok": True, "source": "github_rest", "total_count": int(data.get("total_count") or 0), "items": items}


def search_arxiv_atom(query: str, max_results: int = 5) -> dict[str, Any]:
    """Query arXiv Atom XML API with explicit HTTP-200 Error-entry trap detection (per paper-lookup skill)."""
    params = urllib.parse.urlencode({"search_query": query, "start": 0, "max_results": int(max_results), "sortBy": "submittedDate", "sortOrder": "descending"})
    url = f"https://export.arxiv.org/api/query?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-OmniHarvester/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            xml_bytes = resp.read(262144)
    except Exception as exc:
        return {"ok": False, "source": "arxiv_atom", "error": f"{type(exc).__name__}:{str(exc)[:100]}", "items": []}

    if xml_bytes.startswith(b"Rate exceeded"):
        return {"ok": False, "source": "arxiv_atom", "error": "ARXIV_RATE_EXCEEDED", "items": []}

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        return {"ok": False, "source": "arxiv_atom", "error": f"XML_PARSE:{exc}", "items": []}

    ns = {"a": "http://www.w3.org/2005/Atom"}
    entries = root.findall("a:entry", ns)
    items = []
    for ent in entries:
        title_raw = (ent.findtext("a:title", default="", namespaces=ns) or "").strip()
        id_raw = (ent.findtext("a:id", default="", namespaces=ns) or "").strip()
        # arXiv trap: malformed queries return HTTP 200 with 1 entry titled "Error"
        if title_raw == "Error" and "api/errors" in id_raw:
            return {"ok": False, "source": "arxiv_atom", "error": "ARXIV_ERROR_FEED_TRAP", "items": []}
        title_clean, inj1 = sanitize_untrusted_text(title_raw, 240)
        summary_clean, inj2 = sanitize_untrusted_text(ent.findtext("a:summary", default="", namespaces=ns) or "", 320)
        arxiv_id = id_raw.rsplit("/abs/", 1)[-1].split("v")[0] if "/abs/" in id_raw else id_raw
        items.append(
            {
                "arxiv_id": arxiv_id,
                "title": title_clean,
                "published": (ent.findtext("a:published", default="", namespaces=ns) or "")[:10],
                "summary_excerpt": summary_clean,
                "url": f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else id_raw,
                "prompt_injection_stripped": bool(inj1 or inj2),
                "learn_and_reason_only": True,
            }
        )
    return {"ok": True, "source": "arxiv_atom", "items": items}


def search_huggingface_hub(query: str, limit: int = 4) -> dict[str, Any]:
    q_enc = urllib.parse.quote(query, safe="")
    p_code, p_data, p_err = _http_get_json(f"https://huggingface.co/api/papers/search?q={q_enc}")
    d_code, d_data, d_err = _http_get_json(f"https://huggingface.co/api/datasets?search={q_enc}&limit={int(limit)}")
    papers = []
    if p_code == 200 and isinstance(p_data, list):
        for row in p_data[:limit]:
            p_obj = row.get("paper") if isinstance(row.get("paper"), dict) else row
            pid = str(p_obj.get("id") or "")
            t_clean, _ = sanitize_untrusted_text(str(p_obj.get("title") or ""), 220)
            if pid or t_clean:
                papers.append({"paper_id": pid, "title": t_clean, "url": f"https://huggingface.co/papers/{pid}"})
    datasets = []
    if d_code == 200 and isinstance(d_data, list):
        for row in d_data[:limit]:
            did = str(row.get("id") or "")
            if did:
                datasets.append(
                    {
                        "dataset_id": did,
                        "last_modified": str(row.get("lastModified") or ""),
                        "url": f"https://huggingface.co/datasets/{did}",
                        "commercial_use_blocked": True,
                        "learn_and_reason_only": True,
                    }
                )
    return {
        "ok": bool(papers or datasets or p_code == 200 or d_code == 200),
        "source": "huggingface_hub",
        "papers": papers,
        "datasets": datasets,
        "errors": [e for e in (p_err, d_err) if e],
    }


def search_kaggle_datasets(query: str, limit: int = 4) -> dict[str, Any]:
    q_enc = urllib.parse.quote(query, safe="")
    k_tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    hdrs = {"Authorization": f"Bearer {k_tok}"} if k_tok else None
    code, data, err = _http_get_json(f"https://www.kaggle.com/api/v1/datasets/list?search={q_enc}&page=1", headers=hdrs)
    if k_tok and err:
        err = err.replace(k_tok, "[REDACTED]")
    if code != 200 or not isinstance(data, list):
        return {"ok": False, "source": "kaggle_datasets", "error": err or f"HTTP_{code}", "items": []}
    items = []
    for row in data[:limit]:
        ref = str(row.get("ref") or row.get("urlNullable") or "")
        title_c, _ = sanitize_untrusted_text(str(row.get("titleNullable") or row.get("title") or ref), 200)
        lic_c, _ = sanitize_untrusted_text(str(row.get("licenseNameNullable") or "UNKNOWN"), 80)
        items.append(
            {
                "ref": ref,
                "title": title_c,
                "license": lic_c,
                "commercial_use_blocked": True,
                "learn_and_reason_only": True,
            }
        )
    return {"ok": True, "source": "kaggle_datasets", "items": items}


def search_osf_zenodo_crossref_openalex(
    osf_q: str,
    zenodo_q: str,
    crossref_q: str,
    limit: int = 3,
) -> dict[str, Any]:
    out: dict[str, Any] = {}

    # 1. OSF.io
    osf_enc = urllib.parse.quote(osf_q, safe="")
    c_osf, d_osf, e_osf = _http_get_json(f"https://api.osf.io/v2/nodes/?filter%5Btitle%5D={osf_enc}&page%5Bsize%5D={int(limit)}")
    osf_items = []
    if c_osf == 200 and isinstance(d_osf, dict):
        for n in (d_osf.get("data") or [])[:limit]:
            attrs = n.get("attributes") or {}
            t_c, _ = sanitize_untrusted_text(str(attrs.get("title") or ""), 200)
            osf_items.append({"osf_id": str(n.get("id") or ""), "title": t_c, "url": f"https://osf.io/{n.get('id')}/"})
    out["osf"] = {"ok": c_osf == 200, "items": osf_items, "error": e_osf}

    # 2. Zenodo
    zen_enc = urllib.parse.quote(zenodo_q, safe="")
    c_zen, d_zen, e_zen = _http_get_json(f"https://zenodo.org/api/records?q={zen_enc}&size={int(limit)}")
    zen_items = []
    if c_zen == 200 and isinstance(d_zen, dict):
        hits = ((d_zen.get("hits") or {}).get("hits")) or []
        for h in hits[:limit]:
            md = h.get("metadata") or {}
            t_c, _ = sanitize_untrusted_text(str(md.get("title") or ""), 200)
            zen_items.append({"doi": str(h.get("doi") or ""), "title": t_c, "url": str((h.get("links") or {}).get("self_html") or "")})
    out["zenodo"] = {"ok": c_zen == 200, "items": zen_items, "error": e_zen}

    # 3. Crossref
    cr_enc = urllib.parse.quote(crossref_q, safe="")
    c_cr, d_cr, e_cr = _http_get_json(f"https://api.crossref.org/works?query={cr_enc}&rows={int(limit)}&mailto=research@galaxysportsedge.com")
    cr_items = []
    if c_cr == 200 and isinstance(d_cr, dict):
        for w in ((d_cr.get("message") or {}).get("items") or [])[:limit]:
            titles = w.get("title") or [""]
            t_c, _ = sanitize_untrusted_text(str(titles[0] if titles else ""), 200)
            cr_items.append({"doi": str(w.get("DOI") or ""), "title": t_c})
    out["crossref"] = {"ok": c_cr == 200, "items": cr_items, "error": e_cr}

    # 4. OpenAlex (delegates to gse_openalex_client for authenticated key hydration, retracted filtering & abstracts)
    from scripts.ops.gse_openalex_client import search_openalex_works

    oa_res = search_openalex_works(crossref_q, per_page=int(limit))
    out["openalex"] = {
        "ok": oa_res["ok"],
        "authenticated": oa_res["authenticated"],
        "items": oa_res["items"],
        "status_note": oa_res["status_note"],
    }

    # 5. alphaXiv trending/search endpoint (`alphaxiv.org`)
    c_axv, d_axv, e_axv = _http_get_json(f"https://api.alphaxiv.org/papers/v2/search?q={cr_enc}&limit={int(limit)}", timeout=6.0)
    axv_items = []
    if c_axv == 200 and isinstance(d_axv, (dict, list)):
        rows_axv = d_axv if isinstance(d_axv, list) else (d_axv.get("papers") or d_axv.get("results") or d_axv.get("data") or [])
        for w in rows_axv[:limit]:
            if isinstance(w, dict):
                t_c, _ = sanitize_untrusted_text(str(w.get("title") or w.get("paper_title") or ""), 200)
                axv_items.append({"id": str(w.get("universal_paper_id") or w.get("arxiv_id") or w.get("id") or ""), "title": t_c})
    out["alphaxiv"] = {"ok": c_axv == 200, "items": axv_items, "status_note": e_axv or "OK"}

    # 6. Semantic Scholar Graph API
    c_s2, d_s2, e_s2 = _http_get_json(f"https://api.semanticscholar.org/graph/v1/paper/search?query={cr_enc}&limit={int(limit)}&fields=title,externalIds,year", timeout=6.0)
    s2_items = []
    if c_s2 == 200 and isinstance(d_s2, dict):
        for w in (d_s2.get("data") or [])[:limit]:
            t_c, _ = sanitize_untrusted_text(str(w.get("title") or ""), 200)
            ext = w.get("externalIds") or {}
            s2_items.append({"paper_id": str(w.get("paperId") or ""), "doi": str(ext.get("DOI") or ""), "title": t_c})
    out["semanticscholar"] = {"ok": c_s2 == 200, "items": s2_items, "status_note": e_s2 or "OK"}

    # 7. Europe PMC (PubMed / PMC / Preprints) & DOAJ Open-Access Articles
    c_epmc, d_epmc, e_epmc = _http_get_json(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={cr_enc}&format=json&pageSize={int(limit)}", timeout=6.0)
    epmc_items = []
    if c_epmc == 200 and isinstance(d_epmc, dict):
        for w in (((d_epmc.get("resultList") or {}).get("result")) or [])[:limit]:
            t_c, _ = sanitize_untrusted_text(str(w.get("title") or ""), 200)
            epmc_items.append({"id": str(w.get("id") or ""), "doi": str(w.get("doi") or ""), "title": t_c})
    out["europepmc"] = {"ok": c_epmc == 200, "items": epmc_items, "status_note": e_epmc or "OK"}

    c_doaj, d_doaj, e_doaj = _http_get_json(f"https://doaj.org/api/search/articles/{cr_enc}?pageSize={int(limit)}", timeout=6.0)
    doaj_items = []
    if c_doaj == 200 and isinstance(d_doaj, dict):
        for w in (d_doaj.get("results") or [])[:limit]:
            bib = w.get("bibjson") or {}
            t_c, _ = sanitize_untrusted_text(str(bib.get("title") or ""), 200)
            doaj_items.append({"id": str(w.get("id") or ""), "title": t_c})
    out["doaj"] = {"ok": c_doaj == 200, "items": doaj_items, "status_note": e_doaj or "OK"}

    return out


def resolve_unpaywall_open_access_pdf(
    doi: str,
    email: str = "research@galaxysportsedge.com",
) -> dict[str, Any]:
    """Legal-by-design Unpaywall Open-Access PDF resolver (zero paywall bypass)."""
    clean_doi = str(doi or "").strip().replace("https://doi.org/", "").replace("http://doi.org/", "")
    if not clean_doi:
        return {"ok": False, "doi": "", "is_oa": False, "oa_pdf_url": ""}
    url = (
        f"https://api.unpaywall.org/v2/{urllib.parse.quote(clean_doi, safe='/')}"
        f"?email={urllib.parse.quote(email, safe='@.')}"
    )
    if is_blocked_oob_ssrf_url(url):
        return {"ok": False, "doi": clean_doi, "is_oa": False, "oa_pdf_url": ""}
    code, data, _ = _http_get_json(url, timeout=8.0)
    if code != 200 or not isinstance(data, dict):
        return {"ok": False, "doi": clean_doi, "is_oa": False, "oa_pdf_url": ""}
    best_loc = data.get("best_oa_location") or {}
    pdf_u = str(best_loc.get("url_for_pdf") or best_loc.get("url") or "").strip()
    if pdf_u and is_blocked_oob_ssrf_url(pdf_u):
        pdf_u = ""
    return {
        "ok": True,
        "doi": clean_doi,
        "is_oa": bool(data.get("is_oa")) and bool(pdf_u),
        "oa_pdf_url": pdf_u,
    }


def run_scoped_katana_discovery(seed_urls: Sequence[str], depth: int = 1, max_urls: int = 25) -> dict[str, Any]:
    """Run ProjectDiscovery `katana` strictly against allowlisted public research/sports seed URLs."""
    allowed_seeds: list[str] = []
    for u in seed_urls:
        parsed = urllib.parse.urlparse(u)
        host = (parsed.hostname or "").lower()
        if parsed.scheme == "https" and host in ALLOWLISTED_KATANA_HOSTS:
            allowed_seeds.append(u)

    if not allowed_seeds:
        return {"ok": False, "engine": "katana_blocked_non_allowlisted_seed", "urls": []}

    katana_bin = (
        shutil.which("katana")
        or (str(Path.home() / ".local" / "bin" / "katana") if (Path.home() / ".local" / "bin" / "katana").is_file() else None)
        or (str(Path.home() / "go" / "bin" / "katana") if (Path.home() / "go" / "bin" / "katana").is_file() else None)
    )

    import tempfile

    discovered: list[str] = []
    engine_used = "python_stdlib_allowlisted_fallback"
    if katana_bin:
        engine_used = f"katana_cli:{Path(katana_bin).name}"
        for seed in allowed_seeds:
            with tempfile.NamedTemporaryFile(prefix="gse_katana_", suffix=".txt", delete=False) as tf:
                tmp_out = Path(tf.name)
            cmd = [
                katana_bin,
                "-u",
                seed,
                "-d",
                str(max(1, min(2, int(depth)))),
                "-ct",
                "8s",
                "-duc",
                "-silent",
                "-nc",
                "-timeout",
                "6",
                "-rl",
                "20",
                "-o",
                str(tmp_out),
            ]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
                out_text = proc.stdout or ""
            except subprocess.TimeoutExpired as exc:
                out_text = (exc.stdout.decode("utf-8", errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or ""))
            if tmp_out.is_file():
                out_text = out_text + "\n" + tmp_out.read_text(encoding="utf-8", errors="ignore")
                tmp_out.unlink(missing_ok=True)
            for line in out_text.splitlines():
                cand = line.strip()
                if cand.startswith("https://") and not is_blocked_oob_ssrf_url(cand) and len(discovered) < max_urls:
                    cand_clean, _ = sanitize_untrusted_text(cand, 280)
                    h_cand = (urllib.parse.urlparse(cand_clean).hostname or "").lower()
                    if h_cand in ALLOWLISTED_KATANA_HOSTS and cand_clean not in discovered:
                        discovered.append(cand_clean)

    # Supplement / fallback with allowlisted relative+absolute href extraction when needed
    if len(discovered) < max_urls:
        href_re = re.compile(r'href=["\']([^"\'>\s#]+)["\']', re.IGNORECASE)
        for seed in allowed_seeds:
            try:
                req = urllib.request.Request(seed, headers={"User-Agent": "GSE-OmniHarvester/1.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    html = resp.read(131072).decode("utf-8", errors="ignore")
                for m in href_re.finditer(html):
                    u_hit = urllib.parse.urljoin(seed, m.group(1))
                    h_hit = (urllib.parse.urlparse(u_hit).hostname or "").lower()
                    if (
                        u_hit.startswith("https://")
                        and h_hit in ALLOWLISTED_KATANA_HOSTS
                        and not is_blocked_oob_ssrf_url(u_hit)
                        and u_hit not in discovered
                        and len(discovered) < max_urls
                    ):
                        cand_clean, _ = sanitize_untrusted_text(u_hit, 280)
                        discovered.append(cand_clean)
            except Exception:
                continue

    return {"ok": True, "engine": engine_used, "seeds": allowed_seeds, "urls_count": len(discovered), "urls": discovered}


def execute_omni_harvest(
    max_lanes: int = 3,
    per_index_limit: int = 3,
    seed_urls: Sequence[str] = ("https://arxiv.org/list/stat.AP/recent",),
    output_path: Path = DEFAULT_AUDIT_OUT,
) -> dict[str, Any]:
    """Run an end-to-end multi-index + Katana harvest cycle and persist a pure 7-bit ASCII receipt."""
    load_gse_env(REPO_ROOT)
    lanes_out: list[dict[str, Any]] = []
    seen_github: set[str] = set()
    seen_arxiv: set[str] = set()
    seen_dois: set[str] = set()
    quarantined_count = 0
    injection_stripped_count = 0

    for lane_cfg in DEFAULT_QUERY_BANK[: max(1, int(max_lanes))]:
        gh_res = search_github_repos(lane_cfg["github"], per_page=per_index_limit)
        for it in gh_res.get("items") or []:
            seen_github.add(it["repo"])
            if it.get("offensive_or_malware_quarantined"):
                quarantined_count += 1
            if it.get("prompt_injection_stripped"):
                injection_stripped_count += 1

        ax_res = search_arxiv_atom(lane_cfg["arxiv"], max_results=per_index_limit)
        for it in ax_res.get("items") or []:
            if it.get("arxiv_id"):
                seen_arxiv.add(it["arxiv_id"])
            if it.get("prompt_injection_stripped"):
                injection_stripped_count += 1

        hf_res = search_huggingface_hub(lane_cfg["hf"], limit=per_index_limit)
        kg_res = search_kaggle_datasets(lane_cfg["kaggle"], limit=per_index_limit)
        scholarly_res = search_osf_zenodo_crossref_openalex(
            lane_cfg["osf"], lane_cfg["zenodo"], lane_cfg["crossref"], limit=per_index_limit
        )
        for sub in ("zenodo", "crossref", "openalex", "semanticscholar", "europepmc"):
            for it in (scholarly_res.get(sub) or {}).get("items") or []:
                if it.get("doi"):
                    seen_dois.add(it["doi"].lower())

        lanes_out.append(
            {
                "lane": lane_cfg["lane"],
                "github": gh_res,
                "arxiv": ax_res,
                "huggingface": hf_res,
                "kaggle": kg_res,
                "scholarly_osf_zenodo_crossref_openalex": scholarly_res,
            }
        )

    katana_res = run_scoped_katana_discovery(seed_urls=seed_urls, depth=1, max_urls=20)
    payload: dict[str, Any] = {
        "schema": "gse_omni_research_harvester_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lanes_executed": len(lanes_out),
        "unique_github_repos_discovered": len(seen_github),
        "unique_arxiv_preprints_discovered": len(seen_arxiv),
        "unique_scholarly_dois_discovered": len(seen_dois),
        "katana_crawl": katana_res,
        "offensive_or_malware_quarantined_count": quarantined_count,
        "prompt_injections_stripped_count": injection_stripped_count,
        "lanes": lanes_out,
    }
    raw_canon = json.dumps(payload, sort_keys=True, ensure_ascii=True)
    payload["receipt_sha256"] = hashlib.sha256(raw_canon.encode("ascii")).hexdigest()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="GSE Autonomous Multi-Index & Katana Research Harvester")
    parser.add_argument("--lanes", type=int, default=2, help="Number of query lanes to execute")
    parser.add_argument("--limit", type=int, default=3, help="Max items per index per lane")
    parser.add_argument("--out", type=str, default=str(DEFAULT_AUDIT_OUT), help="Output JSON path")
    args = parser.parse_args()

    res = execute_omni_harvest(max_lanes=args.lanes, per_index_limit=args.limit, output_path=Path(args.out))
    print(
        json.dumps(
            {
                "ok": True,
                "schema": res["schema"],
                "unique_github_repos_discovered": res["unique_github_repos_discovered"],
                "unique_arxiv_preprints_discovered": res["unique_arxiv_preprints_discovered"],
                "unique_scholarly_dois_discovered": res["unique_scholarly_dois_discovered"],
                "katana_engine": res["katana_crawl"]["engine"],
                "katana_urls_count": res["katana_crawl"]["urls_count"],
                "receipt_sha256": res["receipt_sha256"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
