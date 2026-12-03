"""Wave AA tests: Causal Graph Laplacian + Effective Resistance, MacKay TrueSkill, Kalman,
Student-t key-number BrowseConf PMF, 4-family logit GRPO-LOO, Murphy decomposition wiring,
Boole-Frechet coherence, fail-closed market gate, XX/100 conviction, real N=2,751 / N=1,136
artifacts, synchronized equation matrix hash, additive LanceDB Mind, and ASCII/path hygiene.
"""
from __future__ import annotations

import pytest
import hashlib
import json
import math
from pathlib import Path
import re
import numpy as np
import pandas as pd

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.features.wave_aa_state_space_graph_laplacian_qb_spine import (
    OMEGA_V3_BASE_12_FEATURES,
    compute_causal_graph_laplacian_and_resistance,
)
from intelligence.models.wave_aa_gse_omega_v3_foundry_engine import (
    GRID_M,
    GSEOmegaV3FoundryEngine,
    acme_kl_grpo_loo_weights,
    browseconf_student_t_key_number_pmf,
    compute_graph_precision_conviction,
    compute_logit_space_grpo_pool,
    enforce_boole_frechet_coherence,
)
from intelligence.models.wave_z_gse_omega_v3_autoresearch_engine import (
    compute_murphy_brier_decomposition,
    compute_probast_cox_calibration,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_aa_graph_laplacian_murphy_browseconf_and_gate() -> None:
    # 1. Strictly causal Graph Laplacian + Effective Resistance (week 2 updates ONLY after week 1)
    toy = pd.DataFrame(
        [
            {"season": 2025, "week": 1, "gameday": "2025-09-07", "game_id": "g1", "home_n": "BUF", "away_n": "MIA", "home_score": 28.0, "away_score": 14.0},
            {"season": 2025, "week": 1, "gameday": "2025-09-07", "game_id": "g2", "home_n": "KC", "away_n": "LV", "home_score": 24.0, "away_score": 17.0},
            {"season": 2025, "week": 2, "gameday": "2025-09-14", "game_id": "g3", "home_n": "BUF", "away_n": "LV", "home_score": np.nan, "away_score": np.nan},
        ]
    )
    lap_df = compute_causal_graph_laplacian_and_resistance(toy, ridge_reg=0.35)
    assert lap_df.shape == (3, 2)
    assert float(lap_df.loc[0, "lap_diff"]) == 0.0
    assert (lap_df["r_eff"] > 0.0).all()

    # Connected sub-graph pairs vs distant pair after >= 8 edges
    rng_g = np.random.default_rng(7)
    rows_big = []
    tms = ["A", "B", "C", "D", "E", "F"]
    for wk in range(1, 5):
        for i in range(0, 6, 2):
            rows_big.append(
                {
                    "season": 2025, "week": wk, "gameday": f"2025-09-0{wk}", "game_id": f"{wk}_{i}",
                    "home_n": tms[i], "away_n": tms[i + 1], "home_score": float(20 + rng_g.integers(0, 14)), "away_score": 17.0,
                }
            )
    rows_big.append({"season": 2025, "week": 5, "gameday": "2025-10-05", "game_id": "5_0_dense", "home_n": "A", "away_n": "B", "home_score": np.nan, "away_score": np.nan})
    rows_big.append({"season": 2025, "week": 5, "gameday": "2025-10-05", "game_id": "5_1_bridge", "home_n": "A", "away_n": "F", "home_score": np.nan, "away_score": np.nan})
    lap_big = compute_causal_graph_laplacian_and_resistance(pd.DataFrame(rows_big), ridge_reg=0.35)
    assert float(lap_big.iloc[-2]["r_eff"]) < float(lap_big.iloc[-1]["r_eff"])

    # 2. Student-t df=7 key-number PMF + adaptive BrowseConf 5-node GH
    p_zero, pmf_zero = browseconf_student_t_key_number_pmf(0.0, sigma_alea=13.0, epistemic_sd=0.0)
    assert abs(p_zero - 0.5) < 1e-6
    assert abs(float(np.sum(pmf_zero)) - 1.0) < 1e-9
    idx_p3 = int(np.where(GRID_M == 3)[0][0])
    idx_p2 = int(np.where(GRID_M == 2)[0][0])
    assert pmf_zero[idx_p3] > pmf_zero[idx_p2]

    p_ep, _ = browseconf_student_t_key_number_pmf(7.0, sigma_alea=13.0, epistemic_sd=2.5)
    p_noep, _ = browseconf_student_t_key_number_pmf(7.0, sigma_alea=13.0, epistemic_sd=0.0)
    assert 0.5 < p_ep < p_noep

    # 3. Exact Murphy Brier identity & live compute_probast_cox_calibration wiring
    rng = np.random.default_rng(123)
    p_disc = np.round(rng.uniform(0.15, 0.85, size=800), 1)
    y_disc = (rng.random(800) < p_disc).astype(np.float64)
    cal = compute_probast_cox_calibration(y_disc, p_disc, n_bins=10)
    mur = compute_murphy_brier_decomposition(y_disc, p_disc, n_bins=10)
    assert {"murphy_rel", "murphy_res", "murphy_unc", "murphy_brier_binned"}.issubset(cal.keys())
    assert abs(mur["brier_binned"] - (mur["murphy_rel"] - mur["murphy_res"] + mur["murphy_unc"])) < 2e-5

    # 4. Logit GRPO-LOO + Boole-Frechet coherence + XX/100 conviction + fail-closed market gate
    w_kl = acme_kl_grpo_loo_weights([0.217, 0.218, 0.220, 0.225])
    assert abs(float(np.sum(w_kl)) - 1.0) < 1e-9 and w_kl[0] > w_kl[3]
    p_pool = compute_logit_space_grpo_pool([0.65, 0.64, 0.62, 0.60], w_kl)
    p_c, is_coh = enforce_boole_frechet_coherence(p_pool, 0.62, 4.5)
    assert is_coh is True and 0.54 <= p_c <= 0.70

    conv_hi, badge_hi = compute_graph_precision_conviction(0.75, r_eff=0.12)
    conv_lo, _ = compute_graph_precision_conviction(0.75, r_eff=0.45)
    assert badge_hi.endswith("/100") and conv_hi > conv_lo

    # Fit toy engine and verify fail-closed gate rejects spread_line
    syn_df = pd.DataFrame(
        {
            **{c: rng.normal(0.0, 1.0, size=180) for c in OMEGA_V3_BASE_12_FEATURES},
            "rd_roster_qb_synergy_raw": rng.normal(0.0, 1.0, size=180),
            "r_eff": rng.uniform(0.10, 0.30, size=180),
            "is_settled": 1,
            "margin": rng.normal(1.5, 13.0, size=180),
        }
    )
    syn_df["home_win"] = (syn_df["margin"] > 0.0).astype(float)
    eng = GSEOmegaV3FoundryEngine().fit_from_spine(syn_df)
    blocked = False
    try:
        eng.predict_matchup("KC", "BUF", {"elo_diff": 2.0, "spread_line": -3.0})
    except ValueError:
        blocked = True
    assert blocked is True
    fc = eng.predict_matchup("BAL", "HOU", {c: 0.2 for c in OMEGA_V3_BASE_12_FEATURES})
    assert fc.boole_frechet_coherent is True and fc.conviction_score.endswith("/100")


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_aa_real_artifacts_matrix_lancedb_and_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_aa_omega_v3_state_space_catalog_2026_11_24.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_aa_omega_v3_state_space_benchmark_2026_11_24.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_aa_omega_v3_state_space_graph_laplacian.jsonl"
    doc_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24" / "wave_aa_omega_v3_state_space_graph_laplacian_benchmark_2026_11_24.md"

    for p in (cat_p, ev_p, sh_p, doc_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {p}"

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] > 20252
    b = ev["omega_v3_state_space_benchmark"]
    assert b["zero_bookmaker_anchoring"] is True
    assert b["oos_2016_2025"]["n"] == 2751
    assert b["zero_peek_2022_2025"]["n"] == 1136
    assert b["oos_2016_2025"]["boole_frechet_coherence_rate_pct"] == 100.0
    assert math.isfinite(b["oos_2016_2025"]["v3_master"]["brier"])
    assert b["production_self_test"]["fail_closed_market_blocked"] is True
    assert str(b["production_self_test"]["sample_forecast"]["conviction_score"]).endswith("/100")

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WAA-00{i}" for i in range(1, 7)}.issubset(eq_ids)

    hits = query_mind_hybrid("Graph Laplacian Effective Resistance MacKay TrueSkill", top_k=3)
    assert len(hits) == 3
