"""Regression, zero-leakage, and OOS monotonicity tests for Wave J Multi-Season Intelligence."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
    build_asof_player_and_defense_snapshots,
    build_causal_player_week_frame,
    load_multi_season_ats_priors,
)
from intelligence.gates.sniper_stage5_conjunction_gate import score_tri_signal_prop_conjunction
from intelligence.models.prop_quantile_matchup_engine import (
    predict_player_prop_quantiles,
    run_strict_oos_2026_w6_w10_quantile_benchmark,
    train_quantile_prop_models,
)
from scripts.ops.verify_sniper_walkforward_2026 import run_walkforward_verification

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_causal_feature_store_respects_asof_cutoff_and_strict_lag():
    priors = load_multi_season_ats_priors(REPO_ROOT, min_season=2019, max_season=2025)
    assert priors["outdoor_n"] >= 1000
    assert priors["dome_n"] >= 400
    assert 0.44 <= priors["outdoor_home_cover_rate"] <= 0.54

    snaps_w10 = build_asof_player_and_defense_snapshots(REPO_ROOT, season=2026, as_of_week=10)
    snaps_w11 = build_asof_player_and_defense_snapshots(REPO_ROOT, season=2026, as_of_week=11)
    assert snaps_w10["as_of_week"] == 10
    assert snaps_w11["as_of_week"] == 11
    for p in snaps_w10["players"].values():
        assert p["max_week_seen"] <= 10

    df_w10 = build_causal_player_week_frame(REPO_ROOT, max_season=2026, max_week=10)
    assert not df_w10.empty
    assert int(df_w10.loc[df_w10["season"] == 2026, "week"].max()) <= 10
    # First appearance in any season (`lag_gp == 0`) must have strictly NaN lagged historical stats (no week-W leakage)
    gp0 = df_w10[df_w10["lag_gp"] == 0]
    assert gp0["szn_receiving_yards"].isna().all()
    assert gp0["szn_rushing_yards"].isna().all()


def test_quantile_prop_models_monotonic_and_oos_w6_w10_above_58pct():
    df_w10 = build_causal_player_week_frame(REPO_ROOT, max_season=2026, max_week=10)
    models = train_quantile_prop_models(df_w10)
    for mkt in ("rec_yds", "receptions", "rush_yds", "rush_att", "pass_yds", "pass_comp", "pass_att"):
        assert mkt in models, f"Expected model for {mkt} (no blanket bans)"

    snaps = build_asof_player_and_defense_snapshots(REPO_ROOT, season=2026, as_of_week=10)
    sample_wr = next(p for p in snaps["players"].values() if p["pos"] == "WR" and p["gp"] >= 5)
    pred = predict_player_prop_quantiles(
        models,
        "rec_yds",
        sample_wr,
        {"dvp_rec": 1.05},
        {"opp_ypt": 7.2, "opp_cmp": 0.64, "opp_press_pg": 12.0},
        {"implied_pts": 23.0, "team_spread": -2.5, "total_line": 46.5, "is_dome": 0.0, "wind_c": 5.0},
        line=50.5,
    )
    assert pred is not None
    assert 0.0 <= pred["q25"] <= pred["q50"] <= pred["q75"]
    assert 0.05 <= pred["p_q50_over"] <= 0.95

    bench = run_strict_oos_2026_w6_w10_quantile_benchmark(REPO_ROOT)
    assert bench["pooled"]["n_eval"] >= 800
    assert bench["pooled"]["oos_dir_hit_rate"] >= 0.58


def test_tri_signal_prop_conjunction_zero_bans_and_strict_tier_ordering():
    # Every market competes fairly (pass_yds, pass_att, fg_made, anytime_td, rec_yds, rush_yds)
    for mkt in ("pass_yds", "pass_att", "fg_made", "anytime_td", "rec_yds", "rush_yds"):
        sniper = score_tri_signal_prop_conjunction(
            market=mkt,
            pinnacle_fair_over=0.585,
            pinnacle_fair_under=0.415,
            sim_over_prob=0.61,
            q50_over_prob=0.58,
        )
        assert sniper["publishAllowed"] is True
        assert sniper["tier"] == "SNIPER_TIER_A"
        assert sniper["side"] == "OVER"

    std = score_tri_signal_prop_conjunction(
        market="receptions",
        pinnacle_fair_over=0.45,
        pinnacle_fair_under=0.55,
        sim_over_prob=0.46,  # p_sim_under = 0.54
        q50_over_prob=0.44,
    )
    assert std["publishAllowed"] is True
    assert std["tier"] == "STANDARD_TIER_B"
    assert std["side"] == "UNDER"

    # Anti-steam fade without catalyst must abstain into RESEARCH_TIER_C
    fade_blocked = score_tri_signal_prop_conjunction(
        market="rec_yds",
        pinnacle_fair_over=0.42,
        pinnacle_fair_under=0.58,  # sharp UNDER
        sim_over_prob=0.62,       # sim wants OVER -> anti-steam conflict
        has_verified_catalyst=False,
    )
    assert fade_blocked["publishAllowed"] is False
    assert fade_blocked["tier"] == "RESEARCH_TIER_C"
    assert fade_blocked["decision"] == "PASS_ANTI_STEAM_OR_BELOW_THRESHOLD"


def test_walkforward_wave_j_invariants():
    rep = run_walkforward_verification(write_outputs=False)
    assert rep["schema"] == "gse.walkforward_2026_w1_w11.v3"
    assert rep["overall_brier_model"] < 0.235
    assert rep["environment_metrics"]["outdoor"]["ece"] < 0.06
    assert rep["environment_metrics"]["indoor_dome"]["ece"] < 0.085
    assert rep["google_research_uq_audit"]["business_metric_kelly_vs_close"]["expected_units_per_100"] > 0.0
    assert rep["sniper5_filtered"]["walkforward_verified_positive"] is True
    assert rep["sniper5_filtered"]["win_rate"] >= 0.70


def test_week12_thanksgiving_artifact_has_props_and_zero_out_players():
    card_p = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_calibrated_sniper_card_2026_11_26.json"
    if not card_p.is_file():
        return
    doc = json.loads(card_p.read_text(encoding="utf-8"))
    props = doc.get("player_prop_projections") or []
    assert len(props) >= 15
    # Verify any player marked Out / Injured Reserve in game injuries is excluded from prop projections
    out_names: set[str] = set()
    for g in doc.get("games") or []:
        for entries in (g.get("injuries") or {}).values():
            for ent in entries or []:
                u = str(ent).upper()
                if ": OUT" in u or ": INJURED RESERVE" in u:
                    out_names.add(str(ent).split("(", 1)[0].strip().lower())
    for p in props:
        assert str(p.get("player") or "").strip().lower() not in out_names
