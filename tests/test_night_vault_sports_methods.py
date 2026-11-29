#!/usr/bin/env python3
"""Unit and regression tests for Night-Vault Lane B sports, betting, and DFS methods."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from intelligence.kernels.night_vault_sports_betting_and_dfs_methods import (
    LEARNED_PRIORS_PATH,
    PRIMARY_KEY_NUMBERS,
    REFIT_CADENCE,
    REPO_ROOT,
    STAGE_5_MARKET_TAG,
    UNACQUIRED_DO_NOT_CITE_AS_READ_REGISTRY,
    audit_buchdahl_yield_t_stat_and_selection_bias,
    audit_kaunitz_closing_line_and_stale_odds,
    compute_ed_miller_synthetic_hold_and_derivative_bounds,
    compute_epa_fundamental_luck_and_unit_injury_adjustment,
    compute_peta_cluster_luck_and_injury_adjustment,
    compute_pythagorean_and_log5,
    devig_shin_and_power,
    exact_bivariate_gaussian_expected_max,
    fit_gompertz_asymptotic_ceiling,
    king_yao_half_point_value_from_push_prob,
    mack_benter_log_opinion_pool_stage5,
    mathletics_pythagorean_and_log5,
    optimize_dfl_opt_showdown_captain_portfolio,
    optimize_hvz_dfs_portfolio_classic,
    predict_dobson_goddard_parallel,
    shrink_qb_scheme_matchup_posterior,
    walsh_joshi_calibration_gated_kelly,
)

DOSSIER_DIR = (
    REPO_ROOT / "docs" / "data-sources" / "research" / "2026-11-29" / "night-vault-sports"
)
DOSSIER_MD_PATH = DOSSIER_DIR / "NIGHT-VAULT-SPORTS-EXTRACTION-2026-11-29.md"
MANIFEST_JSON_PATH = DOSSIER_DIR / "manifest.json"
KERNEL_PY_PATH = (
    REPO_ROOT / "intelligence" / "kernels" / "night_vault_sports_betting_and_dfs_methods.py"
)


def test_pure_7bit_ascii_and_no_hardcoded_paths_across_lane_b_outputs() -> None:
    targets = [
        DOSSIER_MD_PATH,
        MANIFEST_JSON_PATH,
        KERNEL_PY_PATH,
        LEARNED_PRIORS_PATH,
        Path(__file__).resolve(),
    ]
    for path in targets:
        assert path.exists(), f"Missing expected Lane B file: {path}"
        raw = path.read_bytes()
        assert all(b < 128 for b in raw), f"Non-ASCII byte detected in {path}"

    # Code files must use relative Path(__file__) roots, never hardcoded user-home paths
    for code_path in (KERNEL_PY_PATH, Path(__file__).resolve()):
        txt = code_path.read_text(encoding="ascii")
        assert "/" + "home/" not in txt, f"Hardcoded home path in {code_path}"


def test_manifest_sha256_dedupe_and_delivery23_citation_hygiene() -> None:
    manifest = json.loads(MANIFEST_JSON_PATH.read_text(encoding="ascii"))
    counts = manifest["summary_counts"]
    assert counts["total_items_inspected"] == 62
    assert counts["google_drive_items"] == 59
    assert counts["open_url_items"] == 3
    assert counts["unique_sha256_binaries"] == 51
    assert counts["exact_sha256_duplicate_copies_collapsed"] == 11

    items = manifest["items"]
    assert len(items) == 62
    for rec in items:
        assert len(rec["sha256"]) == 64
        assert rec["bytes"] > 0
        assert rec["COMMERCIAL_USE_BLOCKED"] is True
        assert rec["LEARN_AND_REASON_ONLY"] is True
        assert rec["clean_room_source_code_copied"] is False

    by_id = {r["source_id"]: r for r in items}
    # Statistical Thinking in Sports (12pp TOC/Intro) must NOT be falsely marked closed
    assert by_id["1awZKbA36eayLWLjbceLf6TrVkXHqJa-F"]["page_count"] == 12
    assert "REMAINS OPEN" in by_id["1awZKbA36eayLWLjbceLf6TrVkXHqJa-F"]["needed_books_impact"]

    # All 4 copies of Thomas W. Miller (9780133886436) share identical SHA-256 and 46 pages
    miller_ids = [
        "1e4_VuhMBlaEgF8uOXEmaA8udWgfjc5TD",
        "11jdthDlXSGCQkDJDK6ez1sHJG8HRIOal",
        "1ZldMenN16Rxl175Ugt5ZU6kfpSeV2UuB",
        "1U3XPzVj1dXGkIohZlR3F9EiKKWAZ9aIJ",
    ]
    miller_shas = {by_id[mid]["sha256"] for mid in miller_ids}
    assert len(miller_shas) == 1
    assert all(by_id[mid]["page_count"] == 46 for mid in miller_ids)

    # Delivery 23 Item 5 Citation Hygiene: Wong (Bookey), Peta (SoBrief + promo), Mathletics 2e (review)
    unacquired_ids = [
        "1R9vWKroSU9-tcpUiGp7U5VqTl56a1vxu",  # Wong Sharp Sports Betting (Bookey summary)
        "1AY-vgCkG1fngPbotHN2G3HOP0RP25Ih9",  # Peta Trading Bases (SoBrief summary)
        "17vNYbEGWXMtdRVPbaV2IogMI-q0o9gEj",  # Peta Trading Bases (promo stub)
        "1sLWzyD2aXwlD455sDlk6iRGojUf1M1-w",  # Winston Mathletics 2e (Technometrics review)
    ]
    for uid in unacquired_ids:
        assert (
            by_id[uid]["completeness_status"]
            == "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY - DO NOT CITE AS READ"
        )
        assert by_id[uid]["evaluation_status"] == "UNTESTED - QUEUED FOR EVALUATION"
        assert by_id[uid]["COMMERCIAL_USE_BLOCKED"] is True
        assert by_id[uid]["LEARN_AND_REASON_ONLY"] is True
        assert by_id[uid]["cited_as_read"] is False
        assert by_id[uid]["wired_target"] is None

    dossier_txt = DOSSIER_MD_PATH.read_text(encoding="ascii")
    assert "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY - DO NOT CITE AS READ" in dossier_txt
    assert "UNTESTED - QUEUED FOR EVALUATION" in dossier_txt
    assert "ASTROPHYSICS" in by_id["open_arxiv_1901_03717"]["completeness_status"]


def test_learned_priors_artifact_walk_forward_integrity() -> None:
    priors = json.loads(LEARNED_PRIORS_PATH.read_text(encoding="ascii"))
    assert priors["refit_cadence"] == REFIT_CADENCE
    assert "pillar_4_mathletics_and_peta_trading_bases" not in priors
    assert "pillar_2_wong_miller_yao_mack_stage5_market_microstructure" not in priors
    assert "citation_hygiene_delivery_23" in priors
    assert len(UNACQUIRED_DO_NOT_CITE_AS_READ_REGISTRY) == 3

    tw = priors["training_window"]
    assert tw["max_2026_week_included"] == 11
    assert tw["zero_week_12_peek_verified"] is True
    assert tw["zero_pre_sim_market_columns_verified"] is True
    assert tw["games_parquet_total_settled_through_2026_w11"] > 7000

    p1 = priors["pillar_1_statistical_thinking_in_sports"]
    assert p1["gompertz_scoring_ceiling_ch2_3_3"]["bounded_below_asymptote"] is True
    assert (
        p1["stern_sugano_qb_scheme_shrinkage_ch9_ftn"]["walk_forward_oos_eval"][
            "eb_beats_unshrunk_raw_matchup"
        ]
        is True
    )
    assert (
        p1["stern_sugano_qb_scheme_shrinkage_ch9_pbp_only"]["walk_forward_oos_eval"][
            "eb_beats_unshrunk_raw_matchup"
        ]
        is True
    )
    assert (
        p1["stefani_home_advantage_fairness_cap_ch12_6"]["modern_hfa_compression_pts_vs_pre2020"]
        < 0.0
    )

    p4 = priors["pillar_4_pythagorean_log5_clutch_and_unit_injury"]
    assert p4["pythagorean_walk_forward"]["stor538_reference_exponent"] == 2.37
    assert p4["clutch_null_persistence_2026_w1_w11"]["clutch_null_confirmed"] is True
    assert p4["clutch_null_persistence_2026_w1_w11"]["split_half_corr_base_epa"] > 0.40
    assert p4["epa_fundamental_luck_walk_forward_2026"]["debiased_beats_raw_ppg"] is True


def test_pillar1_gompertz_parallel_and_stern_sugano_shrinkage() -> None:
    t = np.linspace(0.0, 20.0, 21)
    y = 25.0 * np.exp(-0.35 * np.exp(-0.22 * t))
    gomp = fit_gompertz_asymptotic_ceiling(t, y)
    assert math.isclose(gomp["alpha_asymptotic_limit"], 25.0, rel_tol=0.02)
    assert gomp["bounded_below_asymptote"] is True

    priors = json.loads(LEARNED_PRIORS_PATH.read_text(encoding="ascii"))
    par_model = priors["pillar_1_statistical_thinking_in_sports"][
        "dobson_goddard_parallel_score_vs_outcome_ch6"
    ]
    weak_home = predict_dobson_goddard_parallel(
        {"net_pts_diff": -6.0, "lagged_win_pct_diff": -0.25, "non_neutral_home": 1.0}, par_model
    )
    strong_home = predict_dobson_goddard_parallel(
        {"net_pts_diff": 8.0, "lagged_win_pct_diff": 0.30, "non_neutral_home": 1.0}, par_model
    )
    assert strong_home["p_parallel_blend"] > weak_home["p_parallel_blend"]

    with pytest.raises(ValueError, match="Forbidden sportsbook columns"):
        predict_dobson_goddard_parallel({"net_pts_diff": 3.0, "spread_line": -3.5}, par_model)

    # Stern & Sugano Ch. 9 shrinkage behavior
    eb_zero = shrink_qb_scheme_matchup_posterior(0.90, 0, 0.10, -0.04)
    assert math.isclose(eb_zero["posterior_matchup_epa"], 0.06, abs_tol=1e-6)
    eb_small = shrink_qb_scheme_matchup_posterior(0.80, 6, 0.10, -0.04, 1.65, 0.005)
    assert eb_small["shrinkage_to_prior_pct"] > 0.95
    eb_huge = shrink_qb_scheme_matchup_posterior(0.45, 50000, 0.10, -0.04, 1.65, 0.02)
    assert math.isclose(eb_huge["posterior_matchup_epa"], 0.45, abs_tol=0.01)


def test_pillar2_king_yao_golden_cents_synthetic_hold_and_stage5_firewall() -> None:
    # Stage-5 firewall blocks pre-sim calls
    for bad_stage in ("pre_sim", "stage_1", "stage_2", "stage_3"):
        with pytest.raises(ValueError, match=STAGE_5_MARKET_TAG):
            king_yao_half_point_value_from_push_prob(0.10, caller_stage=bad_stage)
        with pytest.raises(ValueError, match=STAGE_5_MARKET_TAG):
            compute_ed_miller_synthetic_hold_and_derivative_bounds(
                [[1.91, 1.91]], caller_stage=bad_stage
            )
        with pytest.raises(ValueError, match=STAGE_5_MARKET_TAG):
            mack_benter_log_opinion_pool_stage5(0.52, 0.58, caller_stage=bad_stage)

    # King Yao Ch. 2 worked example: 10.2% push on 3 -> 22.717 cents (~23c), +/-122.72 ML
    yao_3 = king_yao_half_point_value_from_push_prob(0.102, caller_stage="stage_5")
    assert math.isclose(yao_3["half_point_value_cents"], 22.717, abs_tol=0.01)
    assert math.isclose(yao_3["equivalent_worse_half_ml"], 122.72, abs_tol=0.02)
    assert yao_3["profitable_at_standard_10cent_buy_minus120"] is True

    # King Yao Ch. 9 Table 6 worked example: 6.8% push on 7 -> 14.592 cents (~15c)
    yao_7 = king_yao_half_point_value_from_push_prob(0.068, caller_stage="stage_5")
    assert math.isclose(yao_7["half_point_value_cents"], 14.592, abs_tol=0.01)
    assert yao_7["profitable_at_standard_10cent_buy_minus120"] is True

    # Verify all primary key numbers carry era_field stamps in learned priors
    priors = json.loads(LEARNED_PRIORS_PATH.read_text(encoding="ascii"))
    p2 = priors["pillar_2_yao_miller_mack_stage5_market_microstructure"]
    for k in PRIMARY_KEY_NUMBERS:
        sk = str(k)
        assert "era_field" in p2["modern_dynamic_kickoff_era_table"][sk]
        assert "era_field" in p2["pre_2024_pat33_era_table"][sk]
        assert "era_field" in p2["walk_forward_blended_table"][sk]
    assert (
        p2["walk_forward_blended_table"]["3"]["half_point_value_cents"]
        > p2["walk_forward_blended_table"]["7"]["half_point_value_cents"]
        > p2["walk_forward_blended_table"]["4"]["half_point_value_cents"]
    )

    # King Yao Ch. 5 Lakers +3.5 (+100 -> 2.00) vs Spurs -3.5 (+110 -> 2.10) perfect scalp
    syn = compute_ed_miller_synthetic_hold_and_derivative_bounds(
        [[2.00, 1.8333], [1.80, 2.10]],
        parent_novig_total=47.5,
        derivative_line=28.5,  # stale 1H line > 54% of 47.5
        caller_stage="stage_5",
    )
    assert syn["synthetic_hold"] < 0.0
    assert syn["pure_arbitrage_scalp_exists"] is True
    assert syn["derivative_consistency_audit"]["stale_or_inconsistent_derivative_flag"] is True
    assert syn["derivative_consistency_audit"]["synthetic_half_projection_used"] is False

    # Andrew Mack Ch. 13 Benter-Boost / LoOp 80/20 blend
    loop = mack_benter_log_opinion_pool_stage5(0.52, 0.62, w_market=0.80, w_model=0.20)
    assert 0.52 < loop["p_posterior_loop"] < 0.62


def test_pillar3_shin_power_buchdahl_kaunitz_and_walsh_kelly() -> None:
    with pytest.raises(ValueError, match=STAGE_5_MARKET_TAG):
        devig_shin_and_power([1.91, 1.91], caller_stage="stage_2")

    # Favorite-longshot bias check: Power and Shin assign lower true probability to longshot than mult
    dv = devig_shin_and_power([1.22, 4.50], caller_stage="stage_5")
    assert math.isclose(sum(dv["multiplicative_probs"]), 1.0, abs_tol=1e-5)
    assert math.isclose(sum(dv["power_probs"]), 1.0, abs_tol=1e-5)
    assert math.isclose(sum(dv["shin_probs"]), 1.0, abs_tol=1e-5)
    assert dv["power_probs"][1] < dv["multiplicative_probs"][1]
    assert dv["shin_probs"][1] < dv["multiplicative_probs"][1]

    # Buchdahl parametric t-stat and multiple-testing selection deflation
    buch = audit_buchdahl_yield_t_stat_and_selection_bias(
        n_bets=100, yield_roi=0.20, avg_decimal_odds=2.05, n_strategies_tested=40
    )
    assert buch["one_sided_p_value"] < 0.05
    assert buch["selection_adjusted_sidak_p_value"] > 0.05
    assert buch["statistically_significant_5pct_post_selection"] is False

    # Kaunitz stale quote & >12% divergence quarantine
    stale = audit_kaunitz_closing_line_and_stale_odds(
        [1.92, 1.98], 2.08, quote_age_seconds=1200.0, max_fresh_seconds=900.0
    )
    assert stale["gate_decision"] == "PASS_STALE_QUOTE"

    div_q = audit_kaunitz_closing_line_and_stale_odds([1.92, 1.98], 2.35, quote_age_seconds=30.0)
    assert div_q["gate_decision"] == "PASS_MODEL_DIVERGENCE_AUDIT"

    # Walsh & Joshi ECE gate blocks miscalibrated Kelly; calibrated play passes
    blocked = walsh_joshi_calibration_gated_kelly(0.57, 0.53, 1.95, walk_forward_ece=0.075)
    assert blocked["decision"] == "PASS_MISCALIBRATED_ECE_GATE"
    assert blocked["recommended_stake_fraction"] == 0.0

    passed = walsh_joshi_calibration_gated_kelly(0.57, 0.54, 1.95, walk_forward_ece=0.020)
    assert passed["decision"] == "SNIPER_ELIGIBLE"
    assert 0.0 < passed["recommended_stake_fraction"] <= 0.05


def test_pillar4_pythagorean_log5_and_unit_injury_with_alias_hygiene() -> None:
    m1 = compute_pythagorean_and_log5(420, 310, 310, 420, exponent=2.6473)
    m2 = compute_pythagorean_and_log5(310, 420, 420, 310, exponent=2.6473)
    assert math.isclose(m1["log5_head_to_head_prob"] + m2["log5_head_to_head_prob"], 1.0, abs_tol=1e-6)
    assert m1["log5_head_to_head_prob"] > 0.65
    assert mathletics_pythagorean_and_log5(420, 310, 310, 420, exponent=2.6473) == m1
    assert "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY" in (mathletics_pythagorean_and_log5.__doc__ or "")

    # Positional-unit super-additivity when 2 starters in same OL unit are out vs different units
    same_unit = compute_epa_fundamental_luck_and_unit_injury_adjustment(
        realized_points_per_game=27.0,
        offensive_epa_per_play=0.02,
        absent_unit_starters=[
            {"unit_group": "ol", "snap_share": 0.95, "pts_above_replacement_per_full_game": 1.2},
            {"unit_group": "ol", "snap_share": 0.95, "pts_above_replacement_per_full_game": 1.0},
        ],
    )
    split_units = compute_epa_fundamental_luck_and_unit_injury_adjustment(
        realized_points_per_game=27.0,
        offensive_epa_per_play=0.02,
        absent_unit_starters=[
            {"unit_group": "ol", "snap_share": 0.95, "pts_above_replacement_per_full_game": 1.2},
            {"unit_group": "wr", "snap_share": 0.95, "pts_above_replacement_per_full_game": 1.0},
        ],
    )
    assert same_unit["cluster_unit_synergy_penalty_pts"] > 0.0
    assert split_units["cluster_unit_synergy_penalty_pts"] == 0.0
    assert same_unit["total_injury_dropoff_pts"] > split_units["total_injury_dropoff_pts"]
    assert (
        compute_peta_cluster_luck_and_injury_adjustment(
            realized_points_per_game=27.0,
            offensive_epa_per_play=0.02,
            absent_unit_starters=[
                {"unit_group": "ol", "snap_share": 0.95, "pts_above_replacement_per_full_game": 1.2},
                {"unit_group": "ol", "snap_share": 0.95, "pts_above_replacement_per_full_game": 1.0},
            ],
        )
        == same_unit
    )
    assert "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY" in (
        compute_peta_cluster_luck_and_injury_adjustment.__doc__ or ""
    )


def test_pillar5_hvz_classic_and_dfl_opt_showdown_portfolios() -> None:
    # Build synthetic 4-team (2-game) NFL Classic slate pool
    classic_rows = [
        # Game 1: KC vs BUF
        ("qb_kc", "QB", "KC", "BUF", 7600, 22.8),
        ("rb1_kc", "RB", "KC", "BUF", 6100, 14.2),
        ("wr1_kc", "WR", "KC", "BUF", 6800, 16.5),
        ("wr2_kc", "WR", "KC", "BUF", 4900, 11.4),
        ("te1_kc", "TE", "KC", "BUF", 6300, 15.6),
        ("dst_kc", "DST", "KC", "BUF", 3100, 7.2),
        ("qb_buf", "QB", "BUF", "KC", 7800, 23.4),
        ("rb1_buf", "RB", "BUF", "KC", 6400, 15.1),
        ("wr1_buf", "WR", "BUF", "KC", 6200, 14.9),
        ("wr2_buf", "WR", "BUF", "KC", 4700, 11.1),
        ("te1_buf", "TE", "BUF", "KC", 4400, 10.2),
        ("dst_buf", "DST", "BUF", "KC", 3000, 6.9),
        # Game 2: DET vs GB
        ("qb_det", "QB", "DET", "GB", 6900, 20.5),
        ("rb1_det", "RB", "DET", "GB", 7200, 17.8),
        ("wr1_det", "WR", "DET", "GB", 7500, 18.4),
        ("wr2_det", "WR", "DET", "GB", 4500, 10.8),
        ("te1_det", "TE", "DET", "GB", 4800, 11.5),
        ("dst_det", "DST", "DET", "GB", 3300, 7.8),
        ("qb_gb", "QB", "GB", "DET", 6500, 19.6),
        ("rb1_gb", "RB", "GB", "DET", 6600, 16.0),
        ("wr1_gb", "WR", "GB", "DET", 5800, 13.9),
        ("wr2_gb", "WR", "GB", "DET", 4300, 10.4),
        ("te1_gb", "TE", "GB", "DET", 4100, 9.8),
        ("dst_gb", "DST", "GB", "DET", 2900, 6.6),
    ]
    pool_df = pd.DataFrame(
        classic_rows, columns=["player_id", "position", "team", "opponent", "salary", "proj_points"]
    )
    res_classic = optimize_hvz_dfs_portfolio_classic(
        pool_df,
        n_lineups=4,
        max_overlap_u=5,
        salary_cap=50000.0,
        min_qb_pass_catchers=1,
        min_opposing_bringback=1,
        forbid_offense_vs_dst=True,
    )
    assert res_classic["lineups_built"] == 4
    assert res_classic["overlap_constraint_satisfied"] is True
    assert res_classic["max_realized_pairwise_overlap"] <= 5
    assert res_classic["diversity_lifts_gpp_ceiling"] is True

    by_pid = pool_df.set_index("player_id").to_dict(orient="index")
    for lu in res_classic["lineups"]:
        pids = lu["player_ids"]
        assert len(pids) == 9
        assert lu["total_salary"] <= 50000.0
        qbs = [p for p in pids if by_pid[p]["position"] == "QB"]
        dsts = [p for p in pids if by_pid[p]["position"] == "DST"]
        assert len(qbs) == 1 and len(dsts) == 1
        qb_tm = by_pid[qbs[0]]["team"]
        qb_opp = by_pid[qbs[0]]["opponent"]
        # Verify primary stack and bring-back stack
        assert any(
            by_pid[p]["team"] == qb_tm and by_pid[p]["position"] in {"WR", "TE"} for p in pids
        )
        assert any(
            by_pid[p]["team"] == qb_opp and by_pid[p]["position"] in {"RB", "WR", "TE"}
            for p in pids
        )
        # Verify no offensive player faces selected DST
        dst_opp = by_pid[dsts[0]]["opponent"]
        assert not any(
            by_pid[p]["team"] == dst_opp and by_pid[p]["position"] != "DST" for p in pids
        )

    # Showdown Captain Mode (Aurori 2020 DFL-Opt)
    sd_pool = pool_df[pool_df["team"].isin({"KC", "BUF"})].reset_index(drop=True)
    res_sd = optimize_dfl_opt_showdown_captain_portfolio(
        sd_pool, n_lineups=3, max_overlap_u=4, salary_cap=50000.0
    )
    assert res_sd["lineups_built"] == 3
    assert res_sd["overlap_constraint_satisfied"] is True
    for lu in res_sd["lineups"]:
        assert lu["captain_id"] not in lu["utility_ids"]
        assert len(lu["utility_ids"]) == 5
        assert lu["total_salary"] <= 50000.0
        roster_teams = {by_pid[p]["team"] for p in [lu["captain_id"]] + lu["utility_ids"]}
        assert len(roster_teams) == 2

    # Bergman / Clark exact E[max] monotonicity under lower correlation
    high_corr_max = exact_bivariate_gaussian_expected_max(135.0, 134.0, 400.0, 400.0, 380.0)
    low_corr_max = exact_bivariate_gaussian_expected_max(135.0, 134.0, 400.0, 400.0, 80.0)
    assert low_corr_max > high_corr_max > 135.0
