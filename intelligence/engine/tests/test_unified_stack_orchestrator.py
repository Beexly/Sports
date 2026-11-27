"""Comprehensive tests for the Unified 5-Layer Dynamic Stack Orchestrator and live Stage-5/Shin upgrades."""

from __future__ import annotations

import pytest

from intelligence.engine import (
    build_layer1_book_baseline,
    compute_layer2_situational_overlay,
    evaluate_permanent_lessons_firewall,
    evaluate_unified_stack_play,
    fuse_coach_mind_and_situational,
    spread_implied_by_win_prob,
)
from intelligence.markets import CountingPropContext, SteamAlert
from scripts.ops.evaluate_slate_360_full_markets import _devig_two_way
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate


class TestLiveShinAndSniperGateUpgrades:
    def test_360_evaluator_devig_uses_shin_symmetric_half(self):
        dev = _devig_two_way(-110, -110)
        assert dev is not None
        assert dev[0] == pytest.approx(0.5, abs=1e-6)
        assert dev[1] == pytest.approx(0.5, abs=1e-6)

    def test_360_evaluator_devig_shin_corrects_favorite_longshot_bias(self):
        # Compare Shin against naive multiplicative (-300 -> 0.75, +240 -> 0.2941; mult=0.7183)
        dev = _devig_two_way(-300, 240)
        assert dev is not None
        assert dev[0] + dev[1] == pytest.approx(1.0, abs=1e-6)
        assert dev[0] > 0.7185
        assert dev[1] < 0.2815

    def test_sniper_candidate_lesson_veto_blocks_even_with_high_edge(self):
        cand = SniperCandidate(
            game_id="2026_12_TEST",
            matchup="CHI@DET",
            market="PLAYER_PROP",
            selection="D'Andre Swift UNDER 47.5",
            american_odds=-110,
            p_mean=0.61,
            p_low_90=0.57,
            p_high_90=0.65,
            market_fair_prob=0.50,
            lesson_vetoes=("RULE_077_REVENGE_POSITIVE_SNAP_OR_Q50_UNDER",),
        )
        verdict = evaluate_sniper_candidate(cand)
        assert verdict["approved"] is False
        assert any("VETO_LESSON_FIREWALL:RULE_077" in r for r in verdict["reasons"])

    def test_sniper_candidate_ci_penalty_forces_pass_when_margin_collapses(self):
        cand = SniperCandidate(
            game_id="2026_12_TEST2",
            matchup="SEA@SF",
            market="SPREAD",
            selection="SEA +3",
            american_odds=-110,
            p_mean=0.585,
            p_low_90=0.545,  # Clears 0.5238 + 0.015 = 0.5388 on its own...
            p_high_90=0.625,
            market_fair_prob=0.50,
            cross_layer_ci_penalty=0.020,  # ...until cross-layer disagreement widens CI below bar
        )
        verdict = evaluate_sniper_candidate(cand)
        assert verdict["approved"] is False
        assert verdict["effective_p_low_90"] == pytest.approx(0.525, abs=1e-4)
        assert any("FAIL_DROPCONNECT_CI_GATE" in r for r in verdict["reasons"])


class TestLayer1To3StackMechanics:
    def test_layer1_detects_intra_book_ml_vs_spread_split(self):
        # Home is posted at -3.5 on total 37, yet Shin fair ML from -300/+240 (~72.4% -> implies -8.0 spread)
        res = build_layer1_book_baseline(
            side_american=-110,
            opp_american=-110,
            posted_home_spread=-3.5,
            market_total=37.0,
            ml_home_american=-300,
            ml_away_american=240,
            candidate_side="AWAY",
        )
        assert res["ml_implied_home_spread"] <= -7.0
        assert res["ml_vs_spread_gap_pts"] <= -3.5
        assert res["ml_spread_skew_flag"] is True
        assert res["ml_origin_against_candidate"] is True

    def test_spread_implied_symmetry_at_even(self):
        assert spread_implied_by_win_prob(0.50, 44.0) == pytest.approx(0.0, abs=1e-9)

    def test_layer1_includes_optional_nb2_counting_prior(self):
        ctx = CountingPropContext(
            player_rate=7.0,
            sample_games=10.0,
            league_prior_rate=4.2,
            alpha=0.12,
        )
        res = build_layer1_book_baseline(
            side_american=-110,
            opp_american=-110,
            candidate_side="OVER",
            counting_ctx=ctx,
            prop_line=5.5,
        )
        assert res["nb2_counting_prior"] is not None
        assert res["nb2_counting_prior"]["model"] == "nb2"
        assert res["nb2_counting_prior"]["p_over_no_push"] > 0.50

    def test_layer2_enforces_bounded_035_delta_logit_cap(self):
        res = compute_layer2_situational_overlay(
            p_market_fair=0.50,
            p_situational_raw=0.80,  # extreme raw belief > +1.38 logits
            max_delta_logit=0.35,
        )
        assert res["capped"] is True
        assert res["bounded_delta_logit"] == pytest.approx(0.35, abs=1e-5)
        assert res["p_situational_bounded"] == pytest.approx(0.5866, abs=1e-3)

    def test_layer3_aligned_vs_conflict_with_steam_and_coach_sim(self):
        aligned = fuse_coach_mind_and_situational(
            p_situational=0.585,
            p_sit_low_90=0.555,
            p_sit_high_90=0.615,
            p_coach_sim=0.595,
            p_coach_low_90=0.560,
            p_coach_high_90=0.630,
        )
        assert aligned["coherence_status"] == "ALIGNED"
        assert aligned["cross_layer_ci_penalty"] == 0.0

        steam = SteamAlert(
            ts=100.0,
            market="SPREAD",
            side="HOME",
            price=0.56,
            baseline_mean=0.50,
            z_score=-4.5,
            vel_bps_per_s=-18.0,
            imbalance=-0.8,
            severity=82.0,
            displacement_bps=-300.0,
            escalated=False,
        )
        b1 = build_layer1_book_baseline(candidate_side="HOME", steam_alert=steam)
        assert b1["steam_against_candidate"] is True

        conflict = fuse_coach_mind_and_situational(
            p_situational=0.585,
            p_sit_low_90=0.555,
            p_sit_high_90=0.615,
            p_coach_sim=0.450,  # opposite side!
            ml_origin_against_candidate=True,
        )
        assert "CONFLICT_WIDENED_CI" in conflict["coherence_status"]
        assert "MARKET_ORIGIN_CONFLICT" in conflict["coherence_status"]
        assert conflict["cross_layer_ci_penalty"] >= 0.08


class TestLayer4FirewallAndLayer5EndToEnd:
    def test_rule_077_revenge_positive_snap_vetoes_under(self):
        fw = evaluate_permanent_lessons_firewall(
            market="PLAYER_PROP",
            lean="UNDER",
            american_odds=-110,
            is_revenge_game=True,
            snap_velocity=0.14,
            calibrated_q50=51.3,
            prop_line=47.5,
        )
        assert fw["blocked"] is True
        assert "RULE_077_REVENGE_POSITIVE_SNAP_OR_Q50_UNDER" in fw["vetoes"]

    def test_rule_078_binary_int_under_heavy_juice_vetoed(self):
        fw = evaluate_permanent_lessons_firewall(
            market="PLAYER_PASS_INTERCEPTIONS",
            lean="UNDER",
            american_odds=-170,
        )
        assert fw["blocked"] is True
        assert "RULE_078_BINARY_INT_UNDER_HEAVY_JUICE" in fw["vetoes"]

    def test_rule_079_flags_stale_opp_dvp_when_coach_first_surges(self):
        fw = evaluate_permanent_lessons_firewall(
            market="RUSH_YDS",
            lean="UNDER",
            american_odds=-110,
            stale_opp_dvp_tough_under=True,
            calibrated_q50=77.5,
            coach_first_p50=126.0,
        )
        assert "RULE_079_RECENCY_OVERRIDE_OVER_STALE_DVP" in fw["warnings"]

    def test_rule_080_dome_alt_under_anchor_vetoed(self):
        fw = evaluate_permanent_lessons_firewall(
            market="ALT_TOTAL",
            lean="UNDER",
            american_odds=-125,
            environment="indoor_dome",
            closing_total=52.5,
            is_alt_total_under_parlay_anchor=True,
        )
        assert fw["blocked"] is True
        assert "RULE_080_DOME_ALT_TOTAL_UNDER_ANCHOR_50_5" in fw["vetoes"]

    def test_rule_081_uncalibrated_static_yardage_vetoed(self):
        fw = evaluate_permanent_lessons_firewall(
            market="REC_YDS",
            lean="OVER",
            american_odds=-110,
            is_static_normal_yardage_rd_only=True,
        )
        assert fw["blocked"] is True
        assert "RULE_081_STATIC_YARDAGE_RD_ONLY_NEEDS_HOLDOUT" in fw["vetoes"]

    def test_end_to_end_approved_play_with_bounded_kelly_and_pass_on_conflict(self):
        good = evaluate_unified_stack_play(
            game_id="2026_12_NE_LAC",
            matchup="NE@LAC",
            market="SPREAD",
            selection="NE -2.5",
            candidate_side="AWAY",
            side_american=-110,
            opp_american=-110,
            p_situational_raw=0.61,
            p_sit_low_90=0.568,
            p_sit_high_90=0.628,
            p_coach_sim=0.60,
            p_coach_low_90=0.57,
            p_coach_high_90=0.63,
            posted_home_spread=2.5,
            market_total=35.5,
            environment="indoor_dome",
        )
        assert good["approved"] is True
        assert good["decision"] == "APPROVED"
        assert 0.0 < good["kelly_fraction"] <= 0.05
        assert good["confidence_100"].endswith("/100")

        conflicted = evaluate_unified_stack_play(
            game_id="2026_12_NE_LAC",
            matchup="NE@LAC",
            market="SPREAD",
            selection="NE -2.5",
            candidate_side="AWAY",
            side_american=-110,
            opp_american=-110,
            p_situational_raw=0.585,
            p_sit_low_90=0.555,
            p_sit_high_90=0.615,
            p_coach_sim=0.450,  # Coach-Mind disagrees -> widens CI -> forces PASS
            posted_home_spread=2.5,
            market_total=35.5,
            environment="indoor_dome",
        )
        assert conflicted["approved"] is False
        assert conflicted["decision"] == "PASS"
        assert conflicted["kelly_fraction"] == 0.0
