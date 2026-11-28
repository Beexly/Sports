"""Verification suite for score_dist_v2, market_fusion_v2, and prop_calibration_v2."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

from intelligence.markets.market_fusion_v2 import (
    evaluate_fusion_promotion_gate,
    fit_nested_walkforward_fusion,
    offset_logit_fuse,
)
from intelligence.markets.prop_calibration_v2 import (
    KalshiBinaryCalibrator,
    SportsbookTwoWayPropCalibrator,
    get_league_prop_routing_profile,
    scan_two_way_props,
)
from intelligence.markets.score_dist_v2 import (
    GameResult,
    calibrate_score_dist_oof,
    fit_weighted_glm_ratings,
    football_key_number_dist,
    mlb_nb2_dist,
    murphy_brier_decomposition,
    nba_pace_ot_dist,
    nhl_regulation_ot_eng_matrix,
)


def _make_sample_games() -> list[GameResult]:
    base = date(2026, 10, 1)
    teams = ["BOS", "NYR", "EDM", "DAL", "CAR", "COL"]
    games: list[GameResult] = []
    gid = 0
    for day_offset in range(30):
        d_iso = (base + timedelta(days=day_offset)).isoformat()
        for k in range(3):
            home = teams[(day_offset + k) % len(teams)]
            away = teams[(day_offset + k + 3) % len(teams)]
            hs = 2 + ((day_offset + k) % 3)
            as_ = 1 + ((day_offset + 2 * k) % 3)
            games.append(
                GameResult(
                    game_id=f"G_{gid}",
                    date_iso=d_iso,
                    sport="NHL",
                    home=home,
                    away=away,
                    home_score=hs,
                    away_score=as_,
                    home_sog=28.0 + k * 2,
                    away_sog=26.0 + k,
                    went_ot=(hs == as_),
                )
            )
            gid += 1
    return games


def test_1_zero_leakage_invariance_glm_ratings() -> None:
    """Mutating or adding games with date >= T must leave fit_weighted_glm_ratings(..., as_of_date=T) bit-identical."""
    games_orig = _make_sample_games()
    cutoff = "2026-10-20"
    snap_a = fit_weighted_glm_ratings(games_orig, as_of_date=cutoff, sog_blend_weight=0.25)

    games_mutated: list[GameResult] = []
    for g in games_orig:
        if g.date_iso >= cutoff:
            games_mutated.append(
                GameResult(
                    game_id=g.game_id,
                    date_iso=g.date_iso,
                    sport=g.sport,
                    home=g.home,
                    away=g.away,
                    home_score=g.home_score + 15,
                    away_score=0,
                    home_sog=99.0,
                    away_sog=1.0,
                )
            )
        else:
            games_mutated.append(g)

    games_mutated.append(
        GameResult(
            game_id="FUTURE_EXPANSION_TEAM",
            date_iso=cutoff,
            sport="NHL",
            home="UTAH_NEW",
            away="SEA_NEW",
            home_score=10,
            away_score=0,
        )
    )

    snap_b = fit_weighted_glm_ratings(games_mutated, as_of_date=cutoff, sog_blend_weight=0.25)

    assert snap_a.mu_0 == snap_b.mu_0
    assert snap_a.home_adv == snap_b.home_adv
    assert snap_a.attack == snap_b.attack
    assert snap_a.defense == snap_b.defense
    assert snap_a.team_param_se == snap_b.team_param_se
    assert snap_a.n_games == snap_b.n_games
    assert "UTAH_NEW" not in snap_b.attack
    assert abs(sum(snap_a.attack.values())) < 1e-11

    lam_h_a, lam_a_a, se_a = snap_a.expected_rates("BOS", "NYR")
    lam_h_b, lam_a_b, se_b = snap_b.expected_rates("BOS", "NYR")
    assert (lam_h_a, lam_a_a, se_a) == (lam_h_b, lam_a_b, se_b)
    assert lam_h_a > 0.0 and lam_a_a > 0.0 and se_a > 0.0


def test_2_murphy_identity_and_overconfident_nba_oof_calibration() -> None:
    """Verify exact Murphy identity and OOF recalibration of an overconfident 53%-accuracy spread model."""
    rng = np.random.default_rng(42)
    n = 1500
    # Overconfident forecasts centered around 0.71 (pos) and 0.29 (neg), true hit rate 53%
    signs = np.where((np.arange(n) % 2) == 0, 1.0, -1.0)
    raw_probs = np.where(
        signs > 0,
        rng.uniform(0.66, 0.76, size=n),
        rng.uniform(0.24, 0.34, size=n),
    )
    true_win_probs = np.where(signs > 0, 0.53, 0.47)
    outcomes = rng.binomial(1, true_win_probs).astype(np.int64)

    base_ts = 1_760_000_000.0
    timestamps = base_ts + np.arange(n, dtype=np.float64) * (180.0 * 86_400.0 / n)

    murphy_raw = murphy_brier_decomposition(raw_probs, outcomes, n_bins=10)
    assert abs(murphy_raw["brier"] - (murphy_raw["reliability"] - murphy_raw["resolution"] + murphy_raw["uncertainty"])) < 1e-9
    assert murphy_raw["raw_brier"] > 0.265

    cal_res = calibrate_score_dist_oof(
        raw_probs=raw_probs,
        outcomes=outcomes,
        timestamps=timestamps,
        purge_days=7.0,
        embargo_days=7.0,
        lambda_ridge=10.0,
        a_0=0.0,
        b_0=0.78,
    )
    m_after = cal_res["murphy_after"]
    assert abs(m_after["brier"] - (m_after["reliability"] - m_after["resolution"] + m_after["uncertainty"])) < 1e-9
    assert m_after["brier"] < 0.250
    assert m_after["raw_brier"] < 0.250
    assert m_after["ece"] < 0.025

    mask = cal_res["fitted_mask"]
    assert np.any(mask)
    assert np.array_equal(cal_res["calibrated_probs"][mask] > 0.5, raw_probs[mask] > 0.5)


def test_3_nhl_regulation_ot_eng_matrix_conservation_and_effects() -> None:
    """Verify probability conservation, zero final ties, ENG lifts -1.5 & O5.5, and 6.0 conditional push."""
    with_eng = nhl_regulation_ot_eng_matrix(
        lam_home=3.15,
        lam_away=2.85,
        p_eng_lead1=0.30,
        p_tie_lead1=0.15,
        p_eng_lead2=0.12,
    )
    no_eng = nhl_regulation_ot_eng_matrix(
        lam_home=3.15,
        lam_away=2.85,
        p_eng_lead1=0.0,
        p_tie_lead1=0.0,
        p_eng_lead2=0.0,
    )

    mat = with_eng["final_matrix"]
    assert abs(float(np.sum(mat)) - 1.0) < 1e-12
    assert with_eng["p_final_tie"] == 0.0
    assert abs((with_eng["p_home_ml"] + with_eng["p_away_ml"]) - 1.0) < 1e-12

    # Empty-net goals + trailer ties increase -1.5 covers and 5.5 Over probability
    assert with_eng["p_home_minus_1_5"] > no_eng["p_home_minus_1_5"]
    assert with_eng["p_over"](5.5) > no_eng["p_over"](5.5)

    # Exact whole-number 6.0 conditional push math: P(T > 6) / (1 - P(T == 6))
    tp = with_eng["total_probs"]
    expected_p_over_6 = float(np.sum(tp[7:])) / (1.0 - float(tp[6]))
    assert abs(with_eng["p_over"](6.0) - expected_p_over_6) < 1e-12
    assert abs(with_eng["totals_probs"][6.0]["p_over"] - expected_p_over_6) < 1e-12

    # Sanity check auxiliary sport distributions
    nfl = football_key_number_dist(mu_margin=2.5, mu_total=45.5, home_spread=-3.0, total_line=46.0, sport="NFL")
    nba = nba_pace_ot_dist(mu_margin=3.0, mu_total=224.0, home_spread=-3.5, total_line=226.0)
    mlb = mlb_nb2_dist(lam_home=4.6, lam_away=4.1, total_line=9.0)
    assert nfl["p_push_spread"] > 0.05
    assert nba["ot_tail_applied"] == 1.0
    assert abs((mlb["p_home_ml"] + mlb["p_away_ml"]) - 1.0) < 1e-12


def test_4_offset_logit_fuse_caps_and_injury_shock_guard() -> None:
    """Verify w_eff <= 0.45 cap, unconfirmed-starter injury shock collapse, and walk-forward/promotion gate."""
    capped = offset_logit_fuse(
        p_market_shin=0.52,
        p_dist_cal=0.68,
        weight=0.90,
        max_weight=0.80,
        starter_confirmed=True,
    )
    assert capped["w_eff"] <= 0.45
    assert abs(capped["w_eff"] - 0.45) < 1e-12
    assert not capped["injury_shock_triggered"]

    shocked = offset_logit_fuse(
        p_market_shin=0.50,
        p_dist_cal=0.72,  # |delta_logit| = 0.944 >= 0.65
        weight=0.40,
        starter_confirmed=False,
        injury_divergence_threshold=0.65,
    )
    assert shocked["w_eff"] == 0.0
    assert shocked["injury_shock_triggered"]
    assert shocked["guard_reason"] == "UNCONFIRMED_STARTER_INJURY_SHOCK_SHRINK_TO_MARKET"
    assert abs(shocked["p_fused"] - 0.50) < 1e-12

    # Nested walk-forward & fail-closed promotion gate smoke test
    rng = np.random.default_rng(7)
    base = date(2026, 10, 1)
    recs = []
    for i in range(60):
        dt = (base + timedelta(days=i // 2)).isoformat()
        recs.append(
            {
                "date_iso": dt,
                "p_market_shin": 0.50,
                "p_dist_cal": 0.54 if (i % 2 == 0) else 0.46,
                "outcome": int(rng.binomial(1, 0.52 if (i % 2 == 0) else 0.48)),
                "starter_confirmed": True,
            }
        )
    wf = fit_nested_walkforward_fusion(recs, sport="NHL", purge_days=7.0)
    assert wf["n_oof"] > 0
    gate = evaluate_fusion_promotion_gate(
        wf["oof_market_probs"],
        wf["oof_fused_probs"],
        wf["oof_outcomes"],
        wf["oof_dates"],
        sport="NHL",
        n_bootstrap=200,
    )
    assert gate["status"] == "EXPERIMENTAL_SHADOW"
    assert not gate["promotion_eligible"]
    assert any("INSUFFICIENT_OOS_SAMPLES" in r for r in gate["blocking_reasons"])


def test_5_two_calibrator_decoupling_softness_routing_and_scanner() -> None:
    """Verify Kalshi/Sportsbook decoupling, b=0 symmetry, CFB routing profile, and anti-double-count warning."""
    kalshi_cal = KalshiBinaryCalibrator(a=0.792, b=-0.461)
    with pytest.raises(ValueError):
        kalshi_cal.calibrate(0.62, market_family="SPORTSBOOK_TWO_WAY")

    # Confirm the legacy Kalshi cross-contamination pattern (0.62 -> ~0.482)
    assert abs(kalshi_cal.calibrate(0.62, market_family="KALSHI_BINARY") - 0.4817) < 1e-3

    sb_cal = SportsbookTwoWayPropCalibrator(a=0.884, b=-0.461, settled_boxscore_n=250, min_settled_for_intercept=1000)
    assert sb_cal.effective_b == 0.0
    assert sb_cal.mode == "SYMMETRIC_TEMP_ONLY"
    with pytest.raises(ValueError):
        sb_cal.calibrate(0.62, market_family="KALSHI_BINARY")

    pair = sb_cal.calibrate_two_way(0.62, 0.38, market_family="SPORTSBOOK_TWO_WAY")
    assert pair["p_over"] > 0.55  # No phantom Under shift to 0.482
    assert abs((pair["p_over"] + pair["p_under"]) - 1.0) < 1e-12

    cfb_profile = get_league_prop_routing_profile("CFB")
    assert cfb_profile["softest_book"] == "ESPN"
    assert cfb_profile["sharpest_book"] == "FanDuel"
    assert cfb_profile["spread_bps"] == 14.0
    assert "RESEARCH_LEARN_ONLY" in cfb_profile["provenance"]
    assert "NO_COMMERCIAL_REDISTRIBUTION" in cfb_profile["source_policy"]

    sample_quotes = [
        {
            "player": "Star Guard",
            "market": "POINTS",  # tight limit ($250)
            "line": 24.5,
            "book": "BetMGM",
            "over_odds": +115,
            "under_odds": -135,
            "sharp_fair_over": 0.55,
            "raw_model_p_over": 0.62,
        },
        {
            "player": "Star Guard",
            "market": "REBOUNDS",  # wide limit ($1,000)
            "line": 7.5,
            "book": "FanDuel",
            "over_odds": -110,
            "under_odds": -110,
            "sharp_fair_over": 0.54,
            "raw_model_p_over": 0.58,
        },
    ]
    scan_clean = scan_two_way_props(sample_quotes, sb_cal, league="NBA", include_raw_model_edge=False)
    assert scan_clean["anti_double_count_warning"] is False

    scan_stacked = scan_two_way_props(sample_quotes, sb_cal, league="NBA", include_raw_model_edge=True)
    assert scan_stacked["anti_double_count_warning"] is True
    assert all(row["anti_double_count_warning"] is True for row in scan_stacked["all_evaluated"])
    tiers = {row["market"]: (row["limit_tier"], row["limit_usd"]) for row in scan_stacked["all_evaluated"]}
    assert tiers["POINTS"] == ("TIGHT_SCORING", 250.0)
    assert tiers["REBOUNDS"] == ("WIDE_VOLUME", 1000.0)


def test_6_three_ledger_epoch_counterfactual_audit_and_merkle_sealer() -> None:
    """Verify immutable Epoch 1 hashing, labeled Ledger 2 backtest avoided losses, and Epoch 2 Merkle seal."""
    from scripts.ops.audit_epoch1_counterfactual_vs_v6 import (
        HYPOTHETICAL_BACKTEST_LABEL,
        run_three_ledger_epoch_audit,
        seal_epoch2_slate,
    )

    epoch1_rows = [
        # Loser 1: unconfirmed starter shock against high raw claim -> killed by v6
        {
            "game_id": "NFL_1",
            "date_iso": "2026-10-18",
            "sport": "NFL",
            "matchup": "NYG@PHI",
            "market": "SPREAD",
            "selection": "NYG +6.5",
            "american_odds": -110.0,
            "p_raw": 0.72,
            "p_low_90": 0.67,
            "market_fair_prob": 0.50,
            "outcome": 0,
            "starter_confirmed": False,
        },
        # Loser 2: prop edge inside Pinnacle 4.09% hold floor -> killed by v6
        {
            "game_id": "NBA_1",
            "date_iso": "2026-10-20",
            "sport": "NBA",
            "matchup": "BOS@NYK",
            "market": "PLAYER_PROP_POINTS",
            "market_family": "SPORTSBOOK_TWO_WAY",
            "selection": "Player O 24.5",
            "american_odds": -110.0,
            "p_raw": 0.525,
            "p_low_90": 0.51,
            "market_fair_prob": 0.51,
            "outcome": 0,
            "starter_confirmed": True,
        },
        # Winner: genuine clear confirmed edge
        {
            "game_id": "NFL_2",
            "date_iso": "2026-10-25",
            "sport": "NCAAF",
            "matchup": "IOWA@MINN",
            "market": "SPREAD",
            "selection": "IOWA -3",
            "american_odds": -110.0,
            "p_raw": 0.63,
            "p_low_90": 0.59,
            "market_fair_prob": 0.54,
            "outcome": 1,
            "starter_confirmed": True,
        },
    ]
    before_snapshot = [dict(r) for r in epoch1_rows]
    audit = run_three_ledger_epoch_audit(epoch1_rows, n_bootstrap=100)
    assert epoch1_rows == before_snapshot
    assert audit["ledger_1_epoch1_legacy_archive"]["status"] == "FROZEN_AND_ARCHIVED_READ_ONLY"
    assert audit["ledger_1_epoch1_legacy_archive"]["n_settled"] == 3
    assert audit["ledger_2_v6_counterfactual_backtest"]["label"] == HYPOTHETICAL_BACKTEST_LABEL
    assert audit["ledger_2_v6_counterfactual_backtest"]["merged_into_live_record"] is False
    assert audit["ledger_2_v6_counterfactual_backtest"]["gate_killed_losses"] == 2
    assert audit["ledger_2_v6_counterfactual_backtest"]["avoided_loss_rate"] == 1.0

    # Deterministic Merkle seal on Epoch 2 Tier-A slate + quarantine rejection for NBA
    plays = [
        {
            "game_id": "NCAAF_WK14_1",
            "sport": "NCAAF",
            "market": "SPREAD",
            "selection": "OSU -3.5",
            "book": "Circa",
            "american_odds": -110,
            "p_v6": 0.575,
            "p_entry_fair": 0.525,
        }
    ]
    seal_a = seal_epoch2_slate(plays, issued_at_utc="2026-11-28T16:00:00+00:00")
    seal_b = seal_epoch2_slate(plays, issued_at_utc="2026-11-28T16:00:00+00:00")
    assert seal_a["merkle_root"] == seal_b["merkle_root"]
    assert len(seal_a["merkle_root"]) == 64

    with pytest.raises(ValueError):
        seal_epoch2_slate([{**plays[0], "sport": "NBA"}])


def test_7_unified_spine_rules_117_to_119_integration() -> None:
    """Verify Unified Stack Orchestrator and Canonical Spine enforce Rules 117-119 cleanly."""
    from intelligence.engine import evaluate_v6_calibrated_fusion_and_prop_guard
    from intelligence.engine.canonical_unified_engine import (
        evaluate_play_on_canonical_spine,
        get_canonical_unified_spine_status,
    )

    guard = evaluate_v6_calibrated_fusion_and_prop_guard(
        p_market_shin=0.50,
        p_dist_raw=0.75,
        fusion_weight=0.90,
        starter_confirmed=False,
        market_family="SPORTSBOOK_TWO_WAY",
        settled_boxscore_n=120,
        prop_hold=0.045,
        include_raw_model_edge=True,
    )
    assert guard["w_eff"] == 0.0
    assert guard["injury_shock_triggered"] is True
    assert guard["prop_calibration_mode"] == "SYMMETRIC_TEMP_ONLY"
    assert "RULE_119_ANTI_DOUBLE_COUNT_RAW_MODEL_PROP_WARNING" in guard["warnings"]

    status = get_canonical_unified_spine_status()
    assert "intelligence.markets.score_dist_v2" in status["v6_calibration_fusion_modules"]
    assert "intelligence.markets.prop_calibration_v2" in status["v6_calibration_fusion_modules"]

    play = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_NE_MIA",
            "away_team": "NE",
            "home_team": "MIA",
            "gameday": "2026-11-29",
            "matchup": "NE@MIA",
            "market": "SPREAD",
            "selection": "MIA -3.5",
            "candidate_side": "HOME",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.56,
            "p_dist_raw": 0.58,
            "fusion_weight": 0.25,
        }
    )
    assert "v6_calibration_and_fusion_guard" in play
    assert play["v6_calibration_and_fusion_guard"]["schema"] == "gse.v6_calibration_fusion_guard.v1"


def test_8_redteam_regression_guards_nba_grid_prop_sum_push_and_spine_vetoes() -> None:
    from intelligence.calibration.oof_logit_temp_calibration import LogitTempCalibrator  # noqa: F401
    from intelligence.engine.canonical_unified_engine import evaluate_play_on_canonical_spine
    from scripts.ops.audit_epoch1_counterfactual_vs_v6 import run_three_ledger_epoch_audit

    # 1. NBA total grid offset (totals=100..340): expected_total ~ 226.97 vs line 226.0 must sit near ~0.52, not 7e-11
    nba = nba_pace_ot_dist(mu_margin=3.0, mu_total=224.0, home_spread=-3.5, total_line=226.0)
    assert 0.45 < nba["p_over"] < 0.60
    assert abs((nba["p_over"] + nba["p_under"]) - 1.0) < 1e-12

    # 2. SportsbookTwoWayPropCalibrator two-way sum == 1.0 even when settled_boxscore_n >= 1000 unlocks b != 0
    sb_unlocked = SportsbookTwoWayPropCalibrator(
        a=0.884, b=-0.25, settled_boxscore_n=1500, min_settled_for_intercept=1000
    )
    assert sb_unlocked.mode == "FULL_LOGIT_TEMP_INTERCEPT"
    pair_unlocked = sb_unlocked.calibrate_two_way(0.62, 0.38, market_family="SPORTSBOOK_TWO_WAY")
    assert abs((pair_unlocked["p_over"] + pair_unlocked["p_under"]) - 1.0) < 1e-12

    # 3. fit_from_settled_boxscores with n < 1000 fits b=0 in every OOF fold (0.50 input -> exact 0.2500 OOF Brier)
    n_small = 240
    probs_half = np.full(n_small, 0.50, dtype=np.float64)
    outcomes_imb = np.array([1 if i % 4 == 0 else 0 for i in range(n_small)], dtype=np.int64)
    dates_iso = [(date(2026, 9, 1) + timedelta(days=i // 4)).isoformat() for i in range(n_small)]
    fitted_sb = SportsbookTwoWayPropCalibrator(min_settled_for_intercept=1000)
    meta = fitted_sb.fit_from_settled_boxscores(probs_half, outcomes_imb, dates_iso)
    assert fitted_sb.effective_b == 0.0
    assert abs(meta["oof_brier"] - 0.25) < 1e-9

    # 4. purge_days=0.0 strictly excludes same-day boundary games from training fold
    base_d = date(2026, 10, 1)
    boundary_recs = []
    for k in range(60):
        d_str = (base_d + timedelta(days=k // 2)).isoformat()
        boundary_recs.append(
            {
                "date_iso": d_str,
                "p_market_shin": 0.50,
                "p_dist_cal": 0.65,
                "outcome": 1 if k >= 40 else 0,
                "starter_confirmed": True,
            }
        )
    wf_zero_purge = fit_nested_walkforward_fusion(boundary_recs, sport="NHL", purge_days=0.0)
    assert wf_zero_purge["n_oof"] > 0

    # 5. Law-5 push settles at 0.0u (never -1.0u loss) in Three-Ledger Epoch Audit
    push_audit = run_three_ledger_epoch_audit(
        [
            {
                "game_id": "G_PUSH",
                "date_iso": "2026-10-18",
                "sport": "NFL",
                "matchup": "KC@BUF",
                "market": "SPREAD",
                "selection": "KC -3.0",
                "american_odds": -110.0,
                "p_raw": 0.62,
                "market_fair_prob": 0.54,
                "outcome": "push",
                "result": "PUSH",
                "starter_confirmed": True,
            },
            {
                "game_id": "G_WIN",
                "date_iso": "2026-10-25",
                "sport": "NFL",
                "matchup": "DET@GB",
                "market": "SPREAD",
                "selection": "DET -2.5",
                "american_odds": 100.0,
                "p_raw": 0.60,
                "market_fair_prob": 0.53,
                "outcome": 1,
                "starter_confirmed": True,
            },
        ],
        n_bootstrap=50,
    )
    assert push_audit["ledger_1_epoch1_legacy_archive"]["pushes"] == 1
    assert push_audit["ledger_1_epoch1_legacy_archive"]["losses"] == 0
    assert push_audit["ledger_1_epoch1_legacy_archive"]["net_units"] == 1.0

    # 6. Canonical spine blocks unconfirmed-starter injury shock & inside-4.09%-hold props via vetoes
    shocked_play = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_NYG_DAL",
            "away_team": "NYG",
            "home_team": "DAL",
            "gameday": "2026-11-29",
            "matchup": "NYG@DAL",
            "market": "SPREAD",
            "selection": "NYG +6.5",
            "candidate_side": "AWAY",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.72,
            "p_dist_raw": 0.74,
            "fusion_weight": 0.40,
            "starter_confirmed": False,
        }
    )
    assert shocked_play["approved"] is False
    assert "RULE_118_UNCONFIRMED_STARTER_INJURY_SHOCK_SHRINK_TO_MARKET" in shocked_play["v6_calibration_and_fusion_guard"]["vetoes"]

    # 7. NaN weight / b0 / injury_divergence_threshold rejected; NHL 3-way/2-way coherent; Stage-5 runs on p_fused; Rule 114 never pools sports
    with pytest.raises(ValueError, match="weight"):
        offset_logit_fuse(0.50, 0.58, weight=float("nan"))
    with pytest.raises(ValueError, match="injury_divergence_threshold"):
        offset_logit_fuse(0.50, 0.72, weight=0.35, starter_confirmed=False, injury_divergence_threshold=float("nan"))
    with pytest.raises(ValueError):
        LogitTempCalibrator(a_0=float("nan"), b_0=0.78)
    with pytest.raises(ValueError):
        LogitTempCalibrator(a_0=float("inf"), b_0=0.78)
    with pytest.raises(ValueError):
        nhl_regulation_ot_eng_matrix(float("nan"), 2.8)
    with pytest.raises(ValueError):
        mlb_nb2_dist(4.2, float("nan"))

    nhl_dist = nhl_regulation_ot_eng_matrix(3.05, 2.95)
    assert abs((nhl_dist["p_reg_home"] + nhl_dist["p_reg_draw"] + nhl_dist["p_reg_away"]) - 1.0) < 1e-12
    assert 0.21 <= nhl_dist["p_reg_draw"] <= 0.30
    p_ot_implied = (nhl_dist["p_home_ml"] - nhl_dist["p_reg_home"]) / nhl_dist["p_reg_draw"]
    assert 0.45 <= p_ot_implied <= 0.56

    fused_spine = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_CIN_NO",
            "away_team": "CIN",
            "home_team": "NO",
            "gameday": "2026-11-29",
            "matchup": "CIN@NO",
            "market": "SPREAD",
            "selection": "CIN -3.0",
            "candidate_side": "AWAY",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.68,
            "p_dist_raw": 0.51,
            "fusion_weight": 0.45,
            "starter_confirmed": True,
        }
    )
    assert fused_spine["p_low_90"] <= fused_spine["p_mean"] <= fused_spine["p_high_90"]
    assert fused_spine["p_mean"] == fused_spine["p_fused_v6"]

    extreme_dist_spine = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_SF_GB",
            "away_team": "SF",
            "home_team": "GB",
            "gameday": "2026-11-29",
            "matchup": "SF@GB",
            "market": "SPREAD",
            "selection": "GB -3.0",
            "candidate_side": "HOME",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.60,
            "p_dist_raw": 0.92,
            "fusion_weight": 0.45,
            "starter_confirmed": True,
        }
    )
    assert extreme_dist_spine["p_mean"] == extreme_dist_spine["p_fused_v6"]
    assert extreme_dist_spine["approved"] is False  # >12% Edge Quarantine fires on p_fused ~0.702!
    assert extreme_dist_spine["kelly_fraction"] == 0.0

    coached_conflict_spine = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_BAL_LAC",
            "away_team": "BAL",
            "home_team": "LAC",
            "gameday": "2026-11-29",
            "matchup": "BAL@LAC",
            "market": "SPREAD",
            "selection": "BAL -3.0",
            "candidate_side": "AWAY",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.59,
            "p_sit_low_90": 0.575,
            "p_sit_high_90": 0.605,
            "p_coach_sim": 0.41,
            "p_dist_raw": 0.68,
            "fusion_weight": 0.45,
            "starter_confirmed": True,
        }
    )
    assert coached_conflict_spine["approved"] is False
    assert coached_conflict_spine["kelly_fraction"] == 0.0
    assert coached_conflict_spine["p_mean"] == coached_conflict_spine["p_fused_v6"]

    coached_extreme_spine = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_DET_CHI",
            "away_team": "DET",
            "home_team": "CHI",
            "gameday": "2026-11-29",
            "matchup": "DET@CHI",
            "market": "SPREAD",
            "selection": "DET -7.0",
            "candidate_side": "AWAY",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.60,
            "p_coach_sim": 0.72,
            "p_dist_raw": 0.92,
            "fusion_weight": 0.45,
            "starter_confirmed": True,
        }
    )
    assert coached_extreme_spine["p_mean"] == coached_extreme_spine["p_fused_v6"]
    assert coached_extreme_spine["p_mean"] > 0.68  # Not pre-clamped to +-0.35 logit (~0.5866) before Coach fusion
    assert coached_extreme_spine["approved"] is False  # >12% Edge Quarantine fires on un-clamped coached fusion!

    zero_limit_spine = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_KC_BUF",
            "away_team": "KC",
            "home_team": "BUF",
            "gameday": "2026-11-29",
            "matchup": "KC@BUF",
            "market": "SPREAD",
            "selection": "BUF -2.5",
            "candidate_side": "HOME",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.58,
            "p_sit_low_90": 0.555,
            "p_sit_high_90": 0.605,
            "prop_limit_usd": 0.0,
            "starter_confirmed": True,
        }
    )
    assert zero_limit_spine["kelly_fraction"] == 0.0
    assert zero_limit_spine["p_mean"] == zero_limit_spine["p_fused_v6"]

    sit_only_spine = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_KC_BUF",
            "away_team": "KC",
            "home_team": "BUF",
            "gameday": "2026-11-29",
            "matchup": "KC@BUF",
            "market": "SPREAD",
            "selection": "BUF -2.5",
            "candidate_side": "HOME",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.58,
            "p_sit_low_90": 0.555,
            "p_sit_high_90": 0.605,
            "starter_confirmed": True,
        }
    )
    assert sit_only_spine["p_mean"] == sit_only_spine["p_fused_v6"]

    sit_unconfirmed_shock = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_NYJ_MIA",
            "away_team": "NYJ",
            "home_team": "MIA",
            "gameday": "2026-11-29",
            "matchup": "NYJ@MIA",
            "market": "SPREAD",
            "selection": "NYJ +6.5",
            "candidate_side": "AWAY",
            "side_american": -110.0,
            "opp_american": -110.0,
            "p_situational_raw": 0.78,
            "starter_confirmed": False,
        }
    )
    assert sit_unconfirmed_shock["approved"] is False
    assert sit_unconfirmed_shock["kelly_fraction"] == 0.0
    assert sit_unconfirmed_shock["p_mean"] == sit_unconfirmed_shock["p_fused_v6"]

    multi_sport_audit = run_three_ledger_epoch_audit(
        [
            {
                "game_id": "MS_1",
                "date_iso": "2026-10-18",
                "sport": "NCAAF",
                "matchup": "OSU@PSU",
                "market": "SPREAD",
                "selection": "OSU -3.5",
                "american_odds": -110.0,
                "p_raw": 0.58,
                "market_fair_prob": 0.52,
                "outcome": 1,
                "starter_confirmed": True,
            },
            {
                "game_id": "MS_2",
                "date_iso": "2026-10-19",
                "sport": "NHL",
                "matchup": "BOS@TOR",
                "market": "MONEYLINE",
                "selection": "BOS",
                "american_odds": -115.0,
                "p_raw": 0.56,
                "market_fair_prob": 0.52,
                "outcome": 0,
                "starter_confirmed": True,
            },
        ],
        n_bootstrap=25,
    )
    pg = multi_sport_audit["ledger_2_v6_counterfactual_backtest"]["three_leg_promotion_gate"]
    assert pg["rule_114_no_cross_sport_pooling"] is True
    assert pg["evaluated_sports"] == ["NCAAF", "NHL"]


