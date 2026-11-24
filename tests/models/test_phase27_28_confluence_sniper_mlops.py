"""
Unit & Integration Tests for Phases 27-28:
  - Phase 27: Zero-Book-Copying 8-Catalyst Confluence Sniper Reasoning Engine
              + Monotonic OOS Accuracy Curve + AG-UI Event Stream
  - Phase 28: Great Expectations Data Contracts, Evidently PSI Drift Monitor,
              MLflow+OpenLineage Ledger, and Mem0 Episodic Betting Memory
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from intelligence.ops.mlops_drift_lineage_memory_hub import (
    EpisodicBettingMemory,
    compute_psi,
    validate_lakehouse_expectations,
)
from intelligence.reasoning.sniper_confluence_reasoning_engine import (
    score_8_situational_catalysts,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase28_psi_drift_detects_shift_and_stability():
    rng = np.random.default_rng(7)
    ref = rng.normal(0.0, 1.0, size=1000)
    same = rng.normal(0.0, 1.0, size=1000)
    shifted = rng.normal(1.2, 1.0, size=1000)
    assert compute_psi(ref, same) < 0.08
    assert compute_psi(ref, shifted) > 0.25


def test_phase28_mem0_episodic_memory_critique():
    mem = EpisodicBettingMemory()
    assert len(mem.lessons) >= 8

    # High-confluence buy-low breakout spot -> positive boosts, zero warnings
    good = mem.critique_prop_candidate({
        "qb_changed_flag": 0.0,
        "snap_pct_trend": 0.11,
        "vacated_tgt_share": 0.20,
        "luck_z": -0.8,
        "arch_disagreement_cv": 0.04,
        "side": "OVER",
    })
    assert len(good["memory_boosts"]) >= 3
    assert len(good["memory_warnings"]) == 0

    # Backup QB + high model disagreement -> warnings fired!
    bad = mem.critique_prop_candidate({
        "qb_changed_flag": 1.0,
        "snap_pct_trend": 0.0,
        "vacated_tgt_share": 0.0,
        "luck_z": 0.0,
        "arch_disagreement_cv": 0.22,
        "side": "OVER",
    })
    assert len(bad["memory_warnings"]) >= 2
    assert bad["net_memory_score"] < 0


def test_phase27_8_catalyst_confluence_scoring():
    strong_row = pd.Series({
        "snap_pct_l8": 0.88,
        "snap_pct_trend": 0.09,
        "depth_rank_curr": 1.0,
        "vacated_tgt_share": 0.18,
        "rec_yds_diff_l6": -12.0,
        "yprr_l8": 2.35,
        "spatial_rec_control_prob": 0.71,
        "opp_ed_pass_epa_l6": 0.11,
        "opp_pass_funnel_l6": 0.62,
        "team_implied_pts": 27.5,
        "team_fav_spread": -4.5,
        "wind_mph": 0.0,
        "is_dome": 1.0,
        "tm_proe_l6": 0.045,
    })
    res = score_8_situational_catalysts(
        market="rec_yds",
        side="OVER",
        line=64.5,
        row=strong_row,
        mu_ens=79.0,
        mu_lgb=78.5,
        mu_xgb=79.2,
        mu_cat=79.3,
    )
    assert res["unanimous"] is True
    assert res["catalyst_count"] == 8
    assert res["arch_cv"] < 0.02


def test_phase27_28_persisted_confluence_and_agui_artifacts():
    cp = REPO_ROOT / "data" / "engine" / "sniper_confluence_reasoning_proof_2026_11_23.json"
    ap = REPO_ROOT / "data" / "engine" / "sniper_confluence_agui_events_2026_11_23.jsonl"
    if cp.exists():
        d = json.loads(cp.read_text(encoding="utf-8"))
        assert d["doctrine"] == "ZERO_BOOK_COPYING_MULTI_CATALYST_CONFLUENCE_PASS_FIRST"
        assert d["data_contracts_gx"]["success"] is True
        c26 = d["oos_2026_w1_10_monotonic_accuracy_curve"]
        # High-confluence Sniper tier MUST substantially beat raw full-board accuracy OOS!
        assert c26["pure_p_70plus_and_4cat"]["accuracy_pct"] > c26["all_2026_w1_10_board"]["accuracy_pct"] + 10.0
    if ap.exists():
        evs = [json.loads(ln) for ln in ap.read_text(encoding="utf-8").splitlines() if ln.strip()]
        assert evs[0]["type"] == "RUN_STARTED"
        assert evs[-1]["type"] == "RUN_FINISHED"
