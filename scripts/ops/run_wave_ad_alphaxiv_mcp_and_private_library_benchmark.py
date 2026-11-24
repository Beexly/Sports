"""Wave AD Runner: alphaXiv Streamable HTTP MCP v1 Integration, Private Library Extraction,
NFL Ghosts RFCDE Benchmark, Szekely Combine Matriculation Hurdle, SuperMimic SHAC & IZOF Proofs.

Strictly enforces:
- Zero API secret leakage (zero token substrings in any generated JSON, JSONL, or MD output)
- Read-only alphaXiv MCP execution (`allow_writes=False`)
- Real local zero-peek NFL benchmarks on Combine + Snap Counts (2016-2026) and NGS Receiving (2023-2026)
- Synchronized `thousand_equation_matrix_2026.json` (`EQ-WAD-001`..`EQ-WAD-006`) + exact `matrix_sha256`
- Additive LanceDB Mind rebuild & doc_count sync across Waves S/V/W/X/Y/Z/AA/AB/AC eval JSONs
- Pure 7-bit ASCII, allow_nan=False, zero user-home paths.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.corpus.lancedb_hybrid_mind_rag import (
    DEFAULT_DB_DIR,
    _load_mind_documents,
    build_mind_index,
    optimize_lancedb_index_segments,
    query_mind_hybrid,
)
from intelligence.features.wave_ac_bdb_combine_motion_voronoi_and_flm_kernels import parse_height_inches
from intelligence.ingest.alphaxiv_mcp_client import (
    ALPHAXIV_25_TOOLS,
    LIBRARY_READ_TOOLS,
    MUTATING_OR_DESTRUCTIVE_TOOLS,
    READ_ONLY_TOOLS,
    RESEARCHER_READ_TOOLS,
    RESEARCH_READ_TOOLS,
    AlphaXivMCPClient,
)
from intelligence.models.prop_quantile_matchup_engine import (
    compute_supermimic_differentiable_survival_shac as wired_shac,
    fit_predict_rfcde_ghost_defender_epv as wired_rfcde,
)
from intelligence.models.wave_ad_alphaxiv_ghosts_supermimic_combine_and_izof_kernels import (
    compute_2d_ghost_defender_spatial_epv_delta,
    compute_izof_yerkes_dodson_arousal_modifier,
    fit_evaluate_szekely_combine_matriculation_hurdle,
)

USER_PATH_RE = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\s\"',;]+", re.IGNORECASE)
ALPHAXIV_KEY_PREFIX = "axv" + "2_"


def sanitize_ascii(text: str) -> str:
    norm = unicodedata.normalize("NFKD", str(text))
    txt = norm.encode("ascii", "ignore").decode("ascii")
    txt = USER_PATH_RE.sub("data/nflverse/pbp/lancedb_mind", txt)
    if ALPHAXIV_KEY_PREFIX in txt:
        raise ValueError("SECURITY VIOLATION: secret token substring detected in output text")
    return txt


def _normalize_record(rec: Dict[str, Any], source_name: str, idx: int) -> Dict[str, Any]:
    raw_id = str(rec.get("doc_id") or rec.get("id") or rec.get("rec_id") or rec.get("slug") or f"{source_name}#{idx}")
    title = str(rec.get("title") or rec.get("name") or rec.get("slug") or raw_id)
    text_parts = [
        str(rec.get("text") or ""),
        str(rec.get("content") or ""),
        str(rec.get("excerpt") or ""),
        str(rec.get("extracted_summary") or ""),
        str(rec.get("extracted_improvement") or ""),
        str(rec.get("formula") or ""),
        str(rec.get("description") or ""),
    ]
    body = sanitize_ascii(" ".join(p for p in text_parts if p).strip())
    if not body:
        body = sanitize_ascii(json.dumps(rec, ensure_ascii=True))
    return {
        "doc_id": sanitize_ascii(raw_id)[:140],
        "source_type": sanitize_ascii(str(rec.get("source_type") or rec.get("record_type") or "mind_staging")),
        "family": sanitize_ascii(str(rec.get("family") or rec.get("domain") or source_name))[:80],
        "title": sanitize_ascii(title)[:160],
        "text": sanitize_ascii(body)[:1800],
    }


def _norm_name(val: Any) -> str:
    return re.sub(r"[^a-z\s]", "", str(val or "").lower()).strip()


def run_live_alphaxiv_mcp_harvest() -> Dict[str, Any]:
    """Read live folder & feed metadata from alphaXiv Streamable HTTP MCP v1 (zero writes, zero secret echo)."""
    client = AlphaXivMCPClient(repo_root=REPO_ROOT, allow_writes=False)
    lib_data = client.list_library(include_papers=True)
    ann_data = client.list_annotated_papers(page=1)
    for_you = client.get_for_you_feed(limit=30)
    hot = client.get_hot_feed(limit=30)

    discover_ids: List[str] = []
    discover_status = "ok"
    try:
        disc = client.discover_papers(
            keywords=["RFCDE", "conformal", "HMM"],
            question="probabilistic sports player tracking and calibrated forecasting",
            difficulty=3,
        )
        disc_txt = json.dumps(disc) if not isinstance(disc, str) else disc
        discover_ids = sorted(set(re.findall(r"\[ID=([^\]]+)\]", disc_txt)))[:15]
    except Exception as exc:
        discover_status = sanitize_ascii(f"fallback_no_model_quota: {type(exc).__name__}")

    folders_summary = []
    private_papers = []
    for fld in lib_data.get("folders", []):
        folders_summary.append(
            {
                "folder_id": sanitize_ascii(str(fld.get("folder_id", ""))),
                "name": sanitize_ascii(str(fld.get("name", ""))),
                "type": sanitize_ascii(str(fld.get("type", ""))),
                "paper_count": int(fld.get("paper_count", 0)),
            }
        )
        if fld.get("type") == "private-papers":
            for pp in fld.get("papers", []):
                private_papers.append(
                    {
                        "universal_paper_id": sanitize_ascii(str(pp.get("universal_paper_id", ""))),
                        "title": sanitize_ascii(str(pp.get("title", ""))),
                        "publication_date": sanitize_ascii(str(pp.get("publication_date", ""))),
                    }
                )

    fy_ids = [sanitize_ascii(str(p.get("universal_paper_id", ""))) for p in for_you.get("papers", []) if p.get("universal_paper_id")]
    hot_ids = [sanitize_ascii(str(p.get("universal_paper_id", ""))) for p in hot.get("papers", []) if p.get("universal_paper_id")]

    return {
        "endpoint": client.mcp_url,
        "protocol_version": client.protocol_version,
        "read_only_guard_enforced": True,
        "folders": folders_summary,
        "private_papers": private_papers,
        "annotated_status": sanitize_ascii(str(ann_data))[:120],
        "for_you_count": len(fy_ids),
        "for_you_sample_ids": fy_ids[:10],
        "hot_feed_count": len(hot_ids),
        "hot_feed_sample_ids": hot_ids[:10],
        "discover_status": discover_status,
        "discovered_paper_ids": discover_ids,
    }


def run_benchmark_1_szekely_combine_hurdle() -> Dict[str, Any]:
    """Benchmark 1: Szekely et al. (2303.05774v1) Two-Stage NFL Combine -> Career Snap Hurdle (2016-2026)."""
    comb = pd.read_parquet(REPO_ROOT / "data" / "nflverse" / "combine_2000_2026.parquet")
    snaps = pd.read_parquet(REPO_ROOT / "data" / "nflverse" / "pbp" / "warehouse_2016_2026" / "snap_counts_2016_2026.parquet")

    comb = comb[(comb["season"] >= 2016) & (comb["season"] <= 2025)].copy()
    comb["height_in"] = comb["ht"].map(parse_height_inches)
    comb["wt_f"] = pd.to_numeric(comb["wt"], errors="coerce")
    comb["bmi"] = (703.0 * comb["wt_f"]) / np.maximum(3600.0, comb["height_in"] ** 2)
    comb["is_drafted"] = comb["draft_ovr"].notna().astype(float)
    comb["draft_ovr_fill"] = pd.to_numeric(comb["draft_ovr"], errors="coerce").fillna(280.0)
    comb["nk"] = comb["player_name"].map(_norm_name)

    snaps["tot_snaps"] = (
        snaps["offense_snaps"].fillna(0.0)
        + snaps["defense_snaps"].fillna(0.0)
        + snaps["st_snaps"].fillna(0.0)
    )
    snaps["nk"] = snaps["player"].map(_norm_name)
    by_pfr = snaps.dropna(subset=["pfr_player_id"]).groupby("pfr_player_id", as_index=False)["tot_snaps"].sum()
    pfr_map = dict(zip(by_pfr["pfr_player_id"].astype(str), by_pfr["tot_snaps"].astype(float)))
    by_nk = snaps.groupby("nk", as_index=False)["tot_snaps"].sum()
    nk_map = dict(zip(by_nk["nk"].astype(str), by_nk["tot_snaps"].astype(float)))

    def _lookup_snaps(row: pd.Series) -> float:
        pid = row.get("pfr_id")
        if pd.notna(pid) and str(pid) in pfr_map:
            return float(pfr_map[str(pid)])
        return float(nk_map.get(str(row["nk"]), 0.0))

    comb["career_snaps"] = comb.apply(_lookup_snaps, axis=1)
    feat_cols = ["height_in", "wt_f", "bmi", "forty", "vertical", "broad_jump", "cone", "shuttle", "draft_ovr_fill", "is_drafted"]

    tr = comb[comb["season"] <= 2022].copy()
    te = comb[comb["season"] >= 2023].copy()
    imp = SimpleImputer(strategy="median").fit(tr[feat_cols])
    X_tr = imp.transform(tr[feat_cols])
    X_te = imp.transform(te[feat_cols])

    res = fit_evaluate_szekely_combine_matriculation_hurdle(
        X_tr,
        tr["career_snaps"].to_numpy(dtype=np.float64),
        X_te,
        te["career_snaps"].to_numpy(dtype=np.float64),
    )
    return {
        "train_combine_years": "2016-2022",
        "test_combine_years": "2023-2025",
        **res,
    }


def run_benchmark_2_nfl_ghosts_rfcde() -> Dict[str, Any]:
    """Benchmark 2: Yurko et al. (2406.17220v2) RFCDE YAC Density & CRPS on real NGS Receiving (2023-2026)."""
    ngs = pd.read_parquet(REPO_ROOT / "data" / "nflverse" / "pbp" / "warehouse_2016_2026" / "ngs_receiving_2016_2026.parquet")
    sub = ngs[(ngs["week"] >= 1) & (ngs["targets"] >= 4)].dropna(
        subset=["avg_separation", "avg_cushion", "avg_intended_air_yards", "catch_percentage", "targets", "avg_yac"]
    ).copy()
    sub["is_te"] = (sub["player_position"] == "TE").astype(float)
    fcols = ["avg_separation", "avg_cushion", "avg_intended_air_yards", "catch_percentage", "targets", "is_te"]

    tr = sub[sub["season"].isin([2023, 2024])].copy()
    te = sub[sub["season"] >= 2025].copy()
    X_tr = tr[fcols].to_numpy(dtype=np.float64)
    y_tr = np.clip(tr["avg_yac"].to_numpy(dtype=np.float64), -3.0, 26.0)
    X_te = te[fcols].to_numpy(dtype=np.float64)
    y_te = np.clip(te["avg_yac"].to_numpy(dtype=np.float64), -3.0, 26.0)

    rfcde = wired_rfcde(X_tr, y_tr, X_te, bw_yds=1.5, n_trees=50, y_te=y_te)

    # Homoscedastic Gaussian Ridge baseline for exact CRPS comparison
    sc = StandardScaler().fit(X_tr)
    reg = Ridge(alpha=15.0, random_state=42).fit(sc.transform(X_tr), y_tr)
    mu_tr = reg.predict(sc.transform(X_tr))
    sig_tr = max(0.5, float(np.std(y_tr - mu_tr)))
    mu_te = reg.predict(sc.transform(X_te))
    grid = rfcde["y_grid"]
    dy = np.gradient(grid)
    cdf_ols = stats.norm.cdf((grid[None, :] - mu_te[:, None]) / sig_tr)
    heav = (grid[None, :] >= y_te[:, None]).astype(np.float64)
    ols_crps = float(np.mean(np.sum(((cdf_ols - heav) ** 2) * dy[None, :], axis=1)))
    ols_mae = float(np.mean(np.abs(y_te - mu_te)))
    q_z = float(stats.norm.ppf(0.90))
    ols_cov80 = float(np.mean((y_te >= mu_te - q_z * sig_tr) & (y_te <= mu_te + q_z * sig_tr)))

    return {
        "n_train_2023_2024": int(len(tr)),
        "n_oos_wr_te_weeks": int(len(te)),
        "rfcde_mae_yds": rfcde["mae"],
        "ols_mae_yds": round(ols_mae, 5),
        "rfcde_80_coverage": rfcde["interval_80_coverage"],
        "ols_80_coverage": round(ols_cov80, 5),
        "rfcde_mean_crps": rfcde["mean_crps"],
        "ols_mean_crps": round(ols_crps, 5),
        "crps_improvement_pct": round((ols_crps - rfcde["mean_crps"]) / max(1e-6, ols_crps) * 100.0, 3),
    }


def run_benchmark_3_supermimic_and_izof() -> Dict[str, Any]:
    """Benchmark 3: SuperMimic exact analytic vs finite-diff gradients, 2D Ghost Spatial EPV & IZOF."""
    rewards = np.array([1.4, 1.8, 1.2, 0.9, 0.5], dtype=np.float64)
    d_probs = np.array([0.12, 0.25, 0.18, 0.14, 0.10], dtype=np.float64)
    shac = wired_shac(rewards, d_probs, terminal_critic_val=2.2, gamma=0.96)
    eps = 1e-6
    max_err = 0.0
    for k in range(len(d_probs)):
        dp = d_probs.copy()
        dm = d_probs.copy()
        dp[k] += eps
        dm[k] -= eps
        jp = wired_shac(rewards, dp, 2.2, 0.96)["expected_return_j"]
        jm = wired_shac(rewards, dm, 2.2, 0.96)["expected_return_j"]
        fd = (jp - jm) / (2.0 * eps)
        max_err = max(max_err, abs(shac["grad_term_probs"][k] - fd))

    ghost_spatial = compute_2d_ghost_defender_spatial_epv_delta(
        [18.0, 22.0],
        [[18.0, 22.0], [21.0, 25.0], [23.0, 27.0], [25.0, 20.0]],
        [0.14, 0.42, 0.55, 0.48],
        observed_epv=0.14,
    )
    izof_in = compute_izof_yerkes_dodson_arousal_modifier(0.55)
    izof_under = compute_izof_yerkes_dodson_arousal_modifier(0.12)
    izof_over = compute_izof_yerkes_dodson_arousal_modifier(0.95)
    return {
        "supermimic_expected_return_j": round(shac["expected_return_j"], 6),
        "supermimic_terminal_survival_prob": round(shac["terminal_survival_prob"], 6),
        "max_analytic_vs_fd_grad_error": float(max_err),
        "ghost_defender_2d_spatial": ghost_spatial,
        "izof_profiles": {"in_zone": izof_in, "under_aroused": izof_under, "over_aroused": izof_over},
    }


def register_wave_ad_equations() -> Dict[str, Any]:
    mat_path = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    mat = json.loads(mat_path.read_text(encoding="utf-8"))
    eqs: List[Dict[str, Any]] = mat.get("equations", [])
    by_id = {e.get("id"): i for i, e in enumerate(eqs)}

    wave_ad_eqs = [
        {"id": "EQ-WAD-001", "family": "F_WAD_NFL_Ghosts_RFCDE", "family_name": "Random-Forest Conditional Density Estimation (RFCDE)", "name": "Leaf-Proximity Weighted Conditional YAC Density & CRPS", "formula": "f_hat(y|x) = sum_i w_RF(x, x_i) * K_h(y - y_i); w_RF(x,x_i) = (1/B) sum_b I[L_b(x)=L_b(x_i)]/|L_b(x)|", "source": "arXiv:2406.17220v2 (NFL Ghosts Private Library)", "production_allowed": True},
        {"id": "EQ-WAD-002", "family": "F_WAD_Ghost_Defender_EPV", "family_name": "2D Counterfactual Ghost Defender Delta-EPV", "name": "Observed Defender Positioning Minus Ghost Expectation", "formula": "DeltaEPV_ghost = EPV_obs(d_tj) - int int g_hat(u,v|z) * EPV(u,v) dudv", "source": "arXiv:2406.17220v2 (NFL Ghosts Private Library)", "production_allowed": True},
        {"id": "EQ-WAD-003", "family": "F_WAD_SuperMimic_SHAC", "family_name": "Differentiable Survival-Weighted SHAC Rollout", "name": "Analytic Backprop Through Soft Termination Survival", "formula": "J = sum_{t=0}^{H-1} gamma^t c_{t+1} r_t + gamma^H c_H V_H; c_{t+1} = c_t (1 - d_t)", "source": "SuperMimic (alphaXiv Private Library)", "production_allowed": True},
        {"id": "EQ-WAD-004", "family": "F_WAD_Szekely_Combine_Hurdle", "family_name": "Two-Stage NFL Scouting Combine Matriculation Hurdle", "name": "Binary NFL Entry Classification Followed by Matriculated Snap Regression", "formula": "Stage1: P(Snaps >= 1 | Combine); Stage2: E[Snaps | Snaps >= 1, Combine]", "source": "arXiv:2303.05774v1 (Combine Career Success Private Library)", "production_allowed": True},
        {"id": "EQ-WAD-005", "family": "F_WAD_Hanin_IZOF_Arousal", "family_name": "Hanin Individual Zones of Optimal Functioning (IZOF)", "name": "Smooth Inverted-U Arousal EPA Efficiency Modifier", "formula": "E(a) = exp(-0.5 * (max(0, |a - a*| - w_z/2) / w_z)^2)", "source": "Master Data Compendium Part III Ch. 5 (Private Library)", "production_allowed": True},
        {"id": "EQ-WAD-006", "family": "F_WAD_AlphaXiv_MCP_Transport", "family_name": "Stateless Streamable HTTP MCP v1 Transport & Write Guard", "name": "Bearer JSON-RPC/SSE 25-Tool Registry with Fail-Closed Mutation Lock", "formula": "call_tool(n, args) -> PermissionError if (n in MUTATING_10 and not allow_writes)", "source": "api.alphaxiv.org/mcp/v1 (MCP 2025-11-25)", "production_allowed": True},
    ]

    for eq in wave_ad_eqs:
        if eq["id"] in by_id:
            eqs[by_id[eq["id"]]] = eq
        else:
            by_id[eq["id"]] = len(eqs)
            eqs.append(eq)

    mat["equations"] = eqs
    mat["total_equations"] = len(eqs)
    sha = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    mat["matrix_sha256"] = sha
    mat_path.write_text(json.dumps(mat, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")
    return {"total_equations": len(eqs), "matrix_sha256": sha}


def main() -> None:
    mcp_harvest = run_live_alphaxiv_mcp_harvest()
    b1 = run_benchmark_1_szekely_combine_hurdle()
    b2 = run_benchmark_2_nfl_ghosts_rfcde()
    b3 = run_benchmark_3_supermimic_and_izof()
    mat_res = register_wave_ad_equations()

    shard_rows: List[Dict[str, Any]] = [
        {
            "id": "wave_ad:alphaxiv_mcp_v1_25_tools",
            "title": "alphaXiv Streamable HTTP MCP v1 Connector (25 Tools, Read-Only Guard, Zero Secrets)",
            "source_wave": "Wave_AD",
            "record_type": "mcp_integration_contract",
            "family": "Wave_AD_AlphaXiv_MCP_Private_Library",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Stateless SSE/JSON-RPC v2025-11-25 connector at https://api.alphaxiv.org/mcp/v1 covering {len(ALPHAXIV_25_TOOLS)} tools ({len(READ_ONLY_TOOLS)} read-only, {len(MUTATING_OR_DESTRUCTIVE_TOOLS)} fail-closed write-guarded); live ForYou={mcp_harvest['for_you_count']} papers, Hot={mcp_harvest['hot_feed_count']} papers, PrivatePapers={len(mcp_harvest['private_papers'])}."
            ),
        },
        {
            "id": "wave_ad:private_library_master_compendium_49_files",
            "title": "alphaXiv Private Paper: Master Data Compendium (49 Uploaded Files, Sports Psych IZOF, GCP Path 36)",
            "source_wave": "Wave_AD",
            "record_type": "private_library_synthesis",
            "family": "Wave_AD_AlphaXiv_MCP_Private_Library",
            "production_allowed": True,
            "description": sanitize_ascii(
                "Unified compilation of 39 PFR 2026 exports, 4 arXiv NFL analytics papers (Combine ML, Step-and-Turn, NFL Ghosts, Pass Rush), 2 sports psychology/coaching texts (Yerkes-Dodson, Hanin IZOF, Flow), and 17-item GSE/GSI GCP engineering backlog."
            ),
        },
        {
            "id": "wave_ad:private_library_nfl_ghosts_rfcde",
            "title": "alphaXiv Private Paper: NFL Ghosts (arXiv:2406.17220v2) RFCDE & Ghost Defender Delta-EPV",
            "source_wave": "Wave_AD",
            "record_type": "private_library_synthesis",
            "family": "Wave_AD_AlphaXiv_MCP_Private_Library",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Yurko, Nguyen & Pelechrinis RFCDE conditional YAC density benchmark across n={b2['n_oos_wr_te_weeks']} OOS 2025-2026 WR/TE player-weeks: RFCDE CRPS={b2['rfcde_mean_crps']} vs OLS CRPS={b2['ols_mean_crps']} ({b2['crps_improvement_pct']}% CRPS gain), 80% coverage={b2['rfcde_80_coverage']}."
            ),
        },
        {
            "id": "wave_ad:private_library_supermimic_shac",
            "title": "alphaXiv Private Paper: SuperMimic Differentiable World Model & Survival SHAC Gradients",
            "source_wave": "Wave_AD",
            "record_type": "private_library_synthesis",
            "family": "Wave_AD_AlphaXiv_MCP_Private_Library",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Liao et al. differentiable termination probability weighting c_{{t+1}} = c_t*(1 - d_t) achieving max analytic vs finite-diff gradient error={b3['max_analytic_vs_fd_grad_error']:.2e}."
            ),
        },
        {
            "id": "wave_ad:private_library_szekely_combine_hurdle",
            "title": "alphaXiv Private Paper: NFL Career Success as Predicted by Scouting Combine (arXiv:2303.05774v1)",
            "source_wave": "Wave_AD",
            "record_type": "private_library_synthesis",
            "family": "Wave_AD_AlphaXiv_MCP_Private_Library",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Szekely et al. two-stage hurdle on 2016-2025 Combine -> 2016-2026 Snap Counts (n_test={b1['n_test']}): Stage-1 matriculation AUC={b1['stage1_matriculation_roc_auc']} (acc={b1['stage1_matriculation_accuracy']}, brier={b1['stage1_matriculation_brier']}), Stage-2 snaps RMSE={b1['stage2_matriculated_snaps_rmse']}."
            ),
        },
    ]

    shard_path = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_ad_alphaxiv_mcp_and_private_library.jsonl"
    shard_path.write_text("\n".join(json.dumps(r, ensure_ascii=True, allow_nan=False) for r in shard_rows) + "\n", encoding="utf-8")

    # Additive LanceDB Mind rebuild
    merged_by_id: Dict[str, Dict[str, Any]] = {}
    for d in _load_mind_documents(REPO_ROOT):
        merged_by_id[str(d["doc_id"])] = {
            "doc_id": sanitize_ascii(str(d["doc_id"])),
            "source_type": sanitize_ascii(str(d["source_type"])),
            "family": sanitize_ascii(str(d["family"])),
            "title": sanitize_ascii(str(d["title"])),
            "text": sanitize_ascii(str(d["text"])),
        }

    for sp in sorted((REPO_ROOT / "data" / "mind_staging").glob("*.jsonl")):
        for idx, line in enumerate(sp.read_text(encoding="utf-8", errors="ignore").splitlines()):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                norm = _normalize_record(rec, sp.stem, idx)
                key = f"{sp.stem}:{norm['doc_id']}"
                if norm["doc_id"] not in merged_by_id:
                    merged_by_id[norm["doc_id"]] = norm
                elif key not in merged_by_id:
                    norm["doc_id"] = key[:140]
                    merged_by_id[norm["doc_id"]] = norm
            except Exception:
                continue

    idx_summary = build_mind_index(REPO_ROOT, db_dir=DEFAULT_DB_DIR, docs_override=list(merged_by_id.values()))
    idx_summary["db_dir"] = "data/nflverse/pbp/lancedb_mind"
    opt_summary = optimize_lancedb_index_segments(DEFAULT_DB_DIR)
    recall_probe = query_mind_hybrid("NFL Ghosts RFCDE SuperMimic alphaXiv MCP Private Papers", top_k=3)

    # Sync doc_count across ALL Waves S/V/W/X/Y/Z/AA/AB/AC eval JSONs
    for eval_rel in (
        "data/eval/wave_s_google_drive_lancedb_and_corpus_audit_2026_11_23.json",
        "data/eval/wave_v_osf_and_drive_books_audit_2026_11_23.json",
        "data/eval/wave_w_96_drive_links_and_kernels_audit_2026_11_23.json",
        "data/eval/wave_x_25_github_repos_benchmark_2026_11_23.json",
        "data/eval/wave_y_25_repos_live_icir_ars_mpo_benchmark_2026_11_24.json",
        "data/eval/wave_z_gse_omega_v3_autoresearch_benchmark_2026_11_24.json",
        "data/eval/wave_aa_omega_v3_state_space_benchmark_2026_11_24.json",
        "data/eval/wave_ab_26_alphaxiv_papers_benchmark_2026_11_24.json",
        "data/eval/wave_ac_42_bdb_nflverse_benchmark_2026_11_24.json",
    ):
        ep = REPO_ROOT / eval_rel
        if ep.is_file():
            obj = json.loads(ep.read_text(encoding="utf-8"))
            obj.setdefault("lancedb_index_summary", {})["doc_count"] = int(idx_summary["doc_count"])
            obj["lancedb_index_summary"]["db_dir"] = "data/nflverse/pbp/lancedb_mind"
            ep.write_text(json.dumps(obj, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")

    catalog = {
        "wave": "Wave_AD",
        "date": "2026-11-24",
        "mcp_endpoint": "https://api.alphaxiv.org/mcp/v1",
        "mcp_protocol_version": "2025-11-25",
        "mcp_tool_count": len(ALPHAXIV_25_TOOLS),
        "research_read_tools": list(RESEARCH_READ_TOOLS),
        "researcher_read_tools": list(RESEARCHER_READ_TOOLS),
        "library_read_tools": list(LIBRARY_READ_TOOLS),
        "mutating_or_destructive_tools": sorted(MUTATING_OR_DESTRUCTIVE_TOOLS),
        "live_private_library_paper_count": len(mcp_harvest["private_papers"]),
        "live_private_papers": mcp_harvest["private_papers"],
        "live_folders": mcp_harvest["folders"],
        "wired_production_modules": [
            "intelligence/ingest/alphaxiv_mcp_client.py (AlphaXivMCPClient)",
            "intelligence/models/wave_ad_alphaxiv_ghosts_supermimic_combine_and_izof_kernels.py",
            "intelligence/models/prop_quantile_matchup_engine.py (RFCDE + SuperMimic SHAC re-exports)",
        ],
        "total_equations_in_matrix": mat_res["total_equations"],
        "matrix_sha256": mat_res["matrix_sha256"],
    }
    eval_obj = {
        "wave": "Wave_AD",
        "date": "2026-11-24",
        "lancedb_index_summary": idx_summary,
        "lancedb_optimize_summary": opt_summary,
        "lancedb_recall_titles": [sanitize_ascii(h["title"]) for h in recall_probe],
        "live_mcp_harvest": mcp_harvest,
        "benchmark_1_szekely_combine_hurdle": b1,
        "benchmark_2_nfl_ghosts_rfcde_ngs": b2,
        "benchmark_3_supermimic_and_izof_proofs": b3,
    }

    cat_path = REPO_ROOT / "data" / "engine" / "wave_ad_alphaxiv_mcp_and_private_library_catalog_2026_11_24.json"
    ev_path = REPO_ROOT / "data" / "eval" / "wave_ad_alphaxiv_mcp_and_private_library_benchmark_2026_11_24.json"
    doc_dir = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-24"
    doc_dir.mkdir(parents=True, exist_ok=True)
    doc_path = doc_dir / "wave_ad_alphaxiv_mcp_and_private_library_synthesis_2026_11_24.md"

    cat_raw = json.dumps(catalog, indent=2, ensure_ascii=True, allow_nan=False)
    ev_raw = json.dumps(eval_obj, indent=2, ensure_ascii=True, allow_nan=False)
    assert ALPHAXIV_KEY_PREFIX not in cat_raw and ALPHAXIV_KEY_PREFIX not in ev_raw
    cat_path.write_text(cat_raw, encoding="utf-8")
    ev_path.write_text(ev_raw, encoding="utf-8")

    md_lines = [
        "# Wave AD Synthesis & Benchmarks: alphaXiv MCP v1 Connector & Private Library Kernels (2026-11-24)",
        "",
        f"- **Stateless MCP Connector**: `https://api.alphaxiv.org/mcp/v1` (`MCP-Protocol-Version: 2025-11-25`, `{len(ALPHAXIV_25_TOOLS)}` registered tools, `allow_writes=False` fail-closed guard, credentials read exclusively from local `.env.local` / env / home MCP configs and never committed).",
        f"- **Live Private Library Papers Verified**: `{len(mcp_harvest['private_papers'])}` (`for_you_feed={mcp_harvest['for_you_count']}`, `hot_feed={mcp_harvest['hot_feed_count']}`, `discover_status={mcp_harvest['discover_status']}`).",
        f"- **Additive LanceDB Mind Index**: `{idx_summary['doc_count']}` docs (`native_lancedb={idx_summary['native_lancedb']}`)",
        f"- **Equation Matrix Sync**: `{mat_res['total_equations']}` equations (`EQ-WAD-001`..`EQ-WAD-006`, `matrix_sha256={mat_res['matrix_sha256'][:16]}...`)",
        "",
        "## 1. Benchmark 1: Szekely Combine Matriculation Hurdle (2016-2022 Train, 2023-2025 Test)",
        f"- **Sample**: `n_train={b1['n_train']}`, `n_test={b1['n_test']}` (`matriculation_rate={b1['test_matriculation_rate']}`, `matriculated_n={b1['n_test_matriculated']}`)",
        f"- **Stage 1 (NFL Matriculation)**: `ROC-AUC={b1['stage1_matriculation_roc_auc']}`, `Accuracy={b1['stage1_matriculation_accuracy']}`, `Brier={b1['stage1_matriculation_brier']}`",
        f"- **Stage 2 (Matriculated Snap Volume)**: `RMSE={b1['stage2_matriculated_snaps_rmse']}`, `R^2={b1['stage2_matriculated_snaps_r2']}`",
        "",
        "## 2. Benchmark 2: NFL Ghosts RFCDE Conditional YAC Density on Real NGS Receiving (2023-2024 Train, 2025-2026 OOS)",
        f"- **Sample**: `n_train={b2['n_train_2023_2024']}`, `n_oos={b2['n_oos_wr_te_weeks']}` WR/TE weeks (`targets >= 4`)",
        f"- **RFCDE vs Gaussian OLS**: `RFCDE CRPS={b2['rfcde_mean_crps']:.5f}` vs `OLS CRPS={b2['ols_mean_crps']:.5f}` (**`+{b2['crps_improvement_pct']:.2f}%` CRPS improvement**); `MAE={b2['rfcde_mae_yds']:.4f}` vs `{b2['ols_mae_yds']:.4f}`; `80% coverage={b2['rfcde_80_coverage']:.4f}` vs `{b2['ols_80_coverage']:.4f}`.",
        "",
        "## 3. Benchmark 3: SuperMimic Differentiable Survival SHAC & Hanin IZOF",
        f"- **SuperMimic Analytic vs Central Finite-Diff Max Grad Error**: `{b3['max_analytic_vs_fd_grad_error']:.2e}`",
        f"- **2D Ghost Spatial Delta-EPV Demo**: `{b3['ghost_defender_2d_spatial']['delta_epv_vs_ghost']}`",
        f"- **Hanin IZOF Profiles**: In-Zone `{b3['izof_profiles']['in_zone']['epa_play_modifier']}` vs Over-Aroused `{b3['izof_profiles']['over_aroused']['epa_play_modifier']}` vs Under-Aroused `{b3['izof_profiles']['under_aroused']['epa_play_modifier']}`.",
        "",
        "## 4. Live Private Papers Harvested (folder: Private Papers)",
    ]
    for idx_p, pp in enumerate(mcp_harvest["private_papers"], 1):
        md_lines.append(f"{idx_p}. `{pp['universal_paper_id']}` | `{pp['publication_date']}` | {pp['title']}")
    doc_path.write_text(sanitize_ascii("\n".join(md_lines) + "\n"), encoding="utf-8")

    print(
        json.dumps(
            {
                "mcp_tools": len(ALPHAXIV_25_TOOLS),
                "private_papers": len(mcp_harvest["private_papers"]),
                "for_you": mcp_harvest["for_you_count"],
                "hot": mcp_harvest["hot_feed_count"],
                "lancedb_docs": idx_summary["doc_count"],
                "total_eqs": mat_res["total_equations"],
                "szekely_auc": b1["stage1_matriculation_roc_auc"],
                "rfcde_crps": b2["rfcde_mean_crps"],
                "ols_crps": b2["ols_mean_crps"],
                "rfcde_cov80": b2["rfcde_80_coverage"],
                "shac_grad_err": b3["max_analytic_vs_fd_grad_error"],
            },
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
