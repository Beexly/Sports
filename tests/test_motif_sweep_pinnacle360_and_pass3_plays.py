"""Verification suite for Cycle 2 Motif sweep corpus, Pinnacle 360 devig, Pass 3 JEV, and multi-surface HiGHS MILP."""

from __future__ import annotations

import json
import pathlib
import re

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_motif_sweep_corpus_ingested_and_isolated() -> None:
    sig_path = REPO_ROOT / "data" / "engine" / "motif_sweep_week11_structured_signals_2026_11_21.json"
    feed_path = REPO_ROOT / "brain" / "feeds" / "2026-11-21" / "motif_sweep_corpus_12353_feed.jsonl"
    assert sig_path.exists()
    assert feed_path.exists()
    data = json.loads(sig_path.read_text(encoding="utf-8"))
    assert data["provenance_policy"] == "research_and_learn_only_no_direct_commercial_resale"
    assert data["jsonl_files_count"] >= 35
    assert data["unique_dedup_records"] >= 13400
    assert len(data["team_signals"]) == 24
    assert len([l for l in feed_path.read_text(encoding="utf-8").splitlines() if l.strip()]) >= 50


def test_pinnacle_360_devig_and_pricecheck_only_isolation() -> None:
    pin_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json"
    assert pin_path.exists()
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    assert pin["used_in_simulation_features"] is False
    assert pin["games_count"] == 15
    assert pin["total_two_sided_period_markets"] >= 600
    # Week 12 Pinnacle 360 snapshot carries 15 games / 355 two-sided player props.
    assert pin["total_two_sided_player_props"] >= 300
    for m, g in pin["games"].items():
        assert g["used_in_simulation_features"] is False
        for pp in g["player_props"]:
            assert abs((pp["fair_over_prob"] + pp["fair_under_prob"]) - 1.0) < 1e-3, f"Unbalanced devig on {m} {pp['description']}"


def test_pass3_simulation_conservation_and_stage5_format() -> None:
    sum_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass3_summary_2026_11_21.json"
    v_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_360_stage5_verdicts_2026_11_21.json"
    assert sum_path.exists()
    assert v_path.exists()
    s = json.loads(sum_path.read_text(encoding="utf-8"))
    v = json.loads(v_path.read_text(encoding="utf-8"))
    assert s["n_worlds"] == 10000
    assert s["max_conservation_residual"] < 1e-6
    amon = next(p for p in s["players_baseline"] if p["name"] == "Amon-Ra St. Brown")
    kendre = next(p for p in s["players_baseline"] if p["name"] == "Kendre Miller")
    bam = next(p for p in s["players_baseline"] if p["name"] == "Bam Knight")
    btj = next(p for p in s["players_baseline"] if p["name"] == "Brian Thomas Jr.")
    assert amon["player_gp"] >= 4
    assert kendre["player_gp"] >= 4
    assert bam["player_gp"] >= 4
    assert btj["player_gp"] >= 4
    assert v["used_pinnacle_in_simulation_features"] is False
    assert "calibration_diagnostics_vs_pinnacle" in v
    cal = v["calibration_diagnostics_vs_pinnacle"]
    assert "period_calibration_vs_pinnacle" in cal
    assert "gate_selectivity_buckets" in cal
    assert cal["period_calibration_vs_pinnacle"]["full_total_mae"] < 2.95
    assert cal["period_calibration_vs_pinnacle"]["full_spread_mae"] < 3.35
    assert cal["period_calibration_vs_pinnacle"]["h1_total_mae"] < 1.20
    assert cal["period_calibration_vs_pinnacle"]["h1_spread_mae"] < 2.15
    assert cal["period_calibration_vs_pinnacle"]["full_ml_brier_vs_fair"] < 0.0095
    assert cal["period_calibration_vs_pinnacle"]["q1_ml_brier_vs_fair"] < 0.0050
    assert abs(cal["by_market"]["rush_yds"]["median_signed_diff"]) < 2.5
    assert abs(cal["by_market"]["pass_yds"]["median_signed_diff"]) < 3.2
    assert cal["by_market"]["rush_yds"]["brier_vs_fair"] < 0.02100
    assert cal["by_market"]["rush_att"]["brier_vs_fair"] < 0.01950
    assert cal["by_market"]["pass_comp"]["brier_vs_fair"] < 0.01300
    assert cal["by_market"]["receptions"]["brier_vs_fair"] < 0.02000
    assert "fg_made" in cal["by_market"] and cal["by_market"]["fg_made"]["n"] >= 20
    assert cal["by_market"]["fg_made"]["brier_vs_fair"] < 0.00900
    assert abs(cal["by_market"]["rush_att"]["median_signed_diff"]) < 1.0
    assert cal["overall_prop_brier_vs_fair"] < 0.01600
    assert "prop_ece_4bin" in cal
    assert cal["prop_ece_4bin"] < 0.10250
    assert "murphy_brier_decomposition" in cal
    assert cal["murphy_brier_decomposition"]["overall"]["reliability"] < 0.01320
    comp_out = json.loads((REPO_ROOT / "data" / "engine" / "nov22_sun_mon_pass1_pass2_pass3_comparison_2026_11_21.json").read_text(encoding="utf-8"))
    assert "lead_team_rec_yds_prob_out" in comp_out["sensitivity_branches"]["min_sf_mike_evans_100_vs_0_pass_catchers"][0]
    assert "by_position_market_bias" in cal
    assert "td_conservation_audit" in cal
    assert cal["td_conservation_audit"]["games_audited"] == 12
    assert cal["td_conservation_audit"]["max_abs_td_diff"] < 0.35
    assert abs(cal["by_position_market_bias"]["rec_yds:RB"]["median_signed_diff"]) < 3.0
    assert abs(cal["by_position_market_bias"]["anytime_td:RB"]["median_signed_diff"]) < 0.45
    assert len(cal["per_game_spread_total_audit"]) == 12
    assert v["player_props_evaluated"] >= 550
    allen_atd = next(p for p in v["player_prop_verdicts"] if p["player"] == "Josh Allen" and p["market"] == "anytime_td")
    assert allen_atd["sim_mean"] > 0.15
    assert allen_atd["model_prob"] < 0.85
    deebo_ru = next(p for p in v["player_prop_verdicts"] if p["player"] == "Deebo Samuel Sr." and p["market"] == "rush_yds")
    assert deebo_ru["sim_mean"] > 1.0
    for pp in v["player_prop_verdicts"]:
        assert re.match(r"^\d{2}/100$", pp["confidence"])
        assert pp["units"].endswith("u")


def test_exhaustive_multisurface_milp_and_paywall_safety() -> None:
    dfs_path = REPO_ROOT / "data" / "dfs" / "nov22_pass3_multisurface_exhaustive_personal_plays_2026_11_21.json"
    assert dfs_path.exists()
    dfs = json.loads(dfs_path.read_text(encoding="utf-8"))
    assert dfs["solver_certificate"]["mip_rel_gap"] == 0.0
    assert dfs["solver_certificate"]["sampled_subsets_used"] is False
    assert len(dfs["sun_mon_dg156776"]["cash_top3"]) == 3
    assert len(dfs["sun_mon_dg156776"]["gpp_top18"]) == 18
    assert len(dfs["sun_mon_dg156776"]["baker_0pct_out_gpp_top3"]) == 3
    for lu in dfs["sun_mon_dg156776"]["baker_0pct_out_gpp_top3"]:
        assert lu["solver_proof"]["mip_gap"] == 0.0
        assert lu["distribution"]["total_salary"] <= 50000
    assert "portfolio_telemetry" in dfs
    assert "pool_vs_field_exposure_gaps" in dfs["portfolio_telemetry"]["sun_mon_dg156776_gpp"]
    assert len(dfs["early_only_dg156775"]["cash_top3"]) == 3
    assert len(dfs["early_only_dg156775"]["gpp_top8"]) == 8
    assert len(dfs["early_only_dg156775"]["baker_0pct_out_gpp_top3"]) == 3
    for lu in dfs["early_only_dg156775"]["baker_0pct_out_gpp_top3"]:
        assert lu["solver_proof"]["mip_gap"] == 0.0
        assert lu["distribution"]["total_salary"] <= 50000
    assert len(dfs["afternoon_only_dg156777"]["cash_top3"]) == 3
    assert len(dfs["afternoon_only_dg156777"]["gpp_top8"]) == 8
    for sd_key, exp_builds in (("MIN@SF_SNF_dg156792", 10), ("MIN@SF_SNF_dg156792_evans_0pct_out", 5), ("CIN@WAS_MNF_dg156793", 10)):
        sd = dfs["showdown_cpt"][sd_key]
        assert len(sd["builds"]) == exp_builds
        assert sd["unique_captains"] >= (3 if exp_builds == 5 else 5)
        assert (REPO_ROOT / sd["upload_csv"].replace("\\", "/")).exists()
        for b in sd["builds"]:
            assert b["solver_proof"]["mip_gap"] == 0.0
            assert b["total_salary"] <= 50000
    for lu in dfs["sun_mon_dg156776"]["gpp_top18"] + dfs["early_only_dg156775"]["gpp_top8"] + dfs["afternoon_only_dg156777"]["gpp_top8"]:
        assert lu["solver_proof"]["mip_gap"] == 0.0
        assert lu["distribution"]["total_salary"] <= 50000
    assert not list((REPO_ROOT / "apps" / "web" / "public").rglob("*personal*"))
