"""
Phase 44 Unit & Integration Tests (151,633-Page Drive Audit Ledger, BK-65..BK-72,
72 Verified Kernels, 22 MCP Tools, 22 Mem0 Rules, GSE_SOVEREIGN_MASTER_ENGINE_V15).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.drive_150k_vault_alpha_kernels_v15 import (
    bk65_murphy_bocpd_regime_changepoint,
    bk66_polyanskiy_kl_info_gain_gate,
    bk67_bertsekas_rollout_and_voi_stopping,
    bk68_lattimore_exp3_klucb_allocator,
    bk69_vershynin_mp_spectral_cov_denoise,
    bk70_boyd_cvar_kelly_portfolio,
    bk71_pairwise_elo_and_overreaction_fade,
    bk72_zinb_and_skellam_football_pricing,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_drive_150k_pages_audit_ledger_integrity():
    p = REPO_ROOT / "data" / "engine" / "drive_150k_pages_audit_ledger_2026_11_23.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["unique_pdfs_scanned"] >= 2000
    assert d["cumulative_unique_pages_scanned"] >= 150_000
    assert d["cumulative_high_leverage_pages"] >= 10_000
    # Verify zero duplicate SHA-256 hashes in the ledger!
    hashes = [b["sha256"] for b in d["books"]]
    assert len(hashes) == len(set(hashes))


def test_bk65_bk66_bk67_bocpd_kl_and_voi():
    # Sharp step-function regime jump from ~30 yds -> ~95 yds
    series = [28, 32, 26, 35, 30, 92, 98, 95]
    cp = bk65_murphy_bocpd_regime_changepoint(series, hazard_rate=0.12)
    assert cp["valid"] is True
    assert cp["bocpd_posterior_mean"] > cp["naive_full_mean"]

    kl_hi = bk66_polyanskiy_kl_info_gain_gate(0.75, 0.54, min_kl_bits=0.015)
    kl_lo = bk66_polyanskiy_kl_info_gain_gate(0.55, 0.54, min_kl_bits=0.015)
    assert kl_hi["passes_info_gain_gate"] is True
    assert kl_lo["passes_info_gain_gate"] is False

    voi_now = bk67_bertsekas_rollout_and_voi_stopping(8.5, 3.0, line_decay_if_wait_pp=2.5)
    voi_wait = bk67_bertsekas_rollout_and_voi_stopping(1.8, 9.0, line_decay_if_wait_pp=1.0)
    assert voi_now["optimal_stopping_action"] == "EXECUTE_NOW"
    assert voi_wait["optimal_stopping_action"] == "WAIT_FOR_INACTIVES_OR_LIVE_SIGNAL"


def test_bk68_bk69_bk70_bandit_spectral_and_cvar_kelly():
    R = np.array([[0.05, 0.02, 0.40], [0.15, 0.40, 0.30], [-0.10, -0.10, -0.20], [0.01, 0.18, 0.55]])
    b = bk68_lattimore_exp3_klucb_allocator(["All", "Elite", "Ultra"], R, eta=0.6)
    assert b["valid"] is True
    assert b["next_round_allocations"]["Ultra"] > b["next_round_allocations"]["All"]
    assert b["lift_vs_uniform"] > 0.0

    C = np.array([[1.0, 0.39, 0.34, 0.29], [0.39, 1.0, 0.02, -0.01], [0.34, 0.02, 1.0, 0.02], [0.29, -0.01, 0.02, 1.0]])
    den = bk69_vershynin_mp_spectral_cov_denoise(C, n_samples=5214)
    assert den["valid"] is True
    assert den["condition_number_after"] <= den["condition_number_before"]

    kelly = bk70_boyd_cvar_kelly_portfolio([0.68, 0.66, 0.70, 0.65], [1.87, 1.91, 1.83, 1.91], max_cvar95_drawdown=0.075)
    assert kelly["valid"] is True
    assert kelly["portfolio_cvar95_loss_pct"] <= 7.55
    assert kelly["expected_log_growth_pct"] > 0.0


def test_bk71_bk72_pairwise_elo_and_skellam_zinb():
    pe = bk71_pairwise_elo_and_overreaction_fade(1580, 1565, [0.8, -0.4], [-0.3, 0.9], 10.0, -5.0)
    assert pe["wheatcroft_overreaction_pts_shift"] < 0.0

    sk = bk72_zinb_and_skellam_football_pricing(3.0, 1.8, prop_zero_inflate_pi=0.10, prop_nb_mu=5.0, prop_line=3.5)
    assert sk["skellam_p_home_more_tds"] > sk["skellam_p_away_more_tds"]
    assert abs(sk["skellam_p_home_more_tds"] + sk["skellam_p_td_tie"] + sk["skellam_p_away_more_tds"] - 1.0) < 1e-2
    assert sk["zinb_p_over"] > 0.50


def test_phase44_72_kernels_22_mcp_tools_22_mem0_rules():
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["verified_kernels_count"] == 72
    assert snap["mem0_lessons_count"] >= 22
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) == 22
    assert "evaluate_bk65_bk67_bocpd_kl_voi" in names
    assert "evaluate_bk69_bk72_mp_cvar_skellam" in names

    r = srv.call_tool("evaluate_bk65_bk67_bocpd_kl_voi", {"series": [30, 32, 29, 90, 95, 92], "p_model": 0.75, "p_market": 0.54})
    assert r["isError"] is False
    payload = json.loads(r["content"][0]["text"])
    assert payload["bk66_kl_info_gain"]["passes_info_gain_gate"] is True

    r2 = srv.call_tool(
        "evaluate_bk69_bk72_mp_cvar_skellam",
        {
            "corr_matrix": [[1.0, 0.38], [0.38, 1.0]],
            "n_samples": 1000,
            "win_probs": [0.70, 0.66],
            "decimal_odds": [1.87, 1.91],
            "lambda_home_tds": 2.9,
            "lambda_away_tds": 1.9,
        },
    )
    assert r2["isError"] is False
    payload2 = json.loads(r2["content"][0]["text"])
    assert payload2["bk69_mp_denoise"]["valid"] is True
    assert payload2["bk70_cvar_kelly"]["valid"] is True
    assert payload2["bk72_skellam_zinb"]["skellam_p_home_more_tds"] > payload2["bk72_skellam_zinb"]["skellam_p_away_more_tds"]

