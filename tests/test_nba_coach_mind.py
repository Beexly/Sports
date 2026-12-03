#!/usr/bin/env python3
"""
Tests for NBA Coach Mind (`intelligence/nba/coaching/nba_coach_mind.py`) and
causal lake profile artifact (`data/nba/nba_coach_mind_profiles.json`).

Pure 7-bit ASCII. Relative Path(__file__) roots only.
Zero mocked-out core assertions.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import pytest
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.coaching.nba_coach_mind import (  # noqa: E402
    BookmakerContaminationError,
    CANONICAL_NBA_TEAMS,
    DEFAULT_PROFILES_PATH,
    NAIVE_INTENTIONAL_FOUL_FT_THRESHOLD,
    OROFT_030_INTENTIONAL_FOUL_FT_THRESHOLD,
    REST_STATES,
    ROLE_TIERS,
    apply_weimer_momentum_cooling,
    assert_zero_bookmaker_contamination_pre_stage5,
    build_coach_rotation_stint_trees,
    clock_to_min_bucket,
    coach_foul_hook_probability,
    compute_blowout_pull_probability,
    compute_foul_trouble_hazard,
    evaluate_nba_foul_up_3_policy,
    is_mandatory_tv_timeout_mark,
    parse_clock_display_to_seconds_remaining,
)
from intelligence.streaming.muthukrishnan_stream_integrity_and_intake_gates import (  # noqa: E402
    simulate_foul_up_3_endgame,
)


def test_pure_ascii_and_relative_roots_across_owned_files() -> None:
    module_path = REPO_ROOT / "intelligence" / "nba" / "coaching" / "nba_coach_mind.py"
    test_path = Path(__file__).resolve()
    profiles_path = DEFAULT_PROFILES_PATH

    for p in (module_path, test_path, profiles_path):
        assert p.exists(), f"Missing owned file: {p}"
        raw = p.read_bytes()
        non_ascii = [b for b in raw if b >= 128]
        assert not non_ascii, f"Non-ASCII byte(s) detected in {p}: {non_ascii[:10]}"

    mod_text = module_path.read_text(encoding="ascii")
    assert "/home/" not in mod_text
    assert "Path(__file__).resolve().parents[3]" in mod_text


def test_zero_bookmaker_firewall_blocks_pre_stage5_leaks() -> None:
    for banned_key in ("posted_home_spread", "posted_total", "dk_line", "vegas_ml", "american_odds"):
        with pytest.raises(BookmakerContaminationError):
            build_coach_rotation_stint_trees(
                cutoff_date="2024-01-10",
                seasons=(2024,),
                teams=("BOS",),
                pre_stage5_context={banned_key: -4.5},
            )


def test_clock_parsing_and_minute_bucket_mapping() -> None:
    assert parse_clock_display_to_seconds_remaining("12:00") == pytest.approx(720.0)
    assert parse_clock_display_to_seconds_remaining("0:1.1") == pytest.approx(1.1)
    assert parse_clock_display_to_seconds_remaining("45.2") == pytest.approx(45.2)

    assert clock_to_min_bucket(1, "12:00") == (1, 0)
    assert clock_to_min_bucket(1, "11:01") == (1, 0)
    assert clock_to_min_bucket(2, "6:00") == (2, 6)
    assert clock_to_min_bucket(4, "0:12.4") == (4, 11)


def test_coach_rotation_stint_trees_causal_and_conserved() -> None:
    early = build_coach_rotation_stint_trees(
        cutoff_date="2024-01-15",
        seasons=(2024,),
        teams=("BOS", "NYK"),
    )
    later = build_coach_rotation_stint_trees(
        cutoff_date="2024-04-01",
        seasons=(2024,),
        teams=("BOS", "NYK"),
    )

    assert early["causality"]["strictly_lt_cutoff_verified"] is True
    assert early["causality"]["max_game_date_seen"] < "2024-01-15"
    assert early["causality"]["max_available_at_utc_seen"] < "2024-01-15T00:00:00+00:00"
    assert later["causality"]["max_game_date_seen"] < "2024-04-01"
    assert later["causality"]["team_games_processed"] > early["causality"]["team_games_processed"]
    assert later["causality"]["substitutions_processed"] > early["causality"]["substitutions_processed"]

    for team in ("BOS", "NYK"):
        t_tree = later["trees_by_team"][team]
        tot_min = t_tree["starter_minutes_per_game"] + t_tree["bench_minutes_per_game"]
        # 5 players x 48 regulation minutes = 240.0 minutes per team-game
        assert 236.0 <= tot_min <= 244.0, f"{team} regulation min conservation failed: {tot_min}"
        assert len(t_tree["starter_players_curve_q1_to_q4"]) == 4
        assert all(len(row) == 12 for row in t_tree["starter_players_curve_q1_to_q4"])

        # Check all role_tiers and context strata
        found_strata = 0
        for rt in ROLE_TIERS:
            assert rt in t_tree["role_tier_trees"]
            for ha in ("home", "away"):
                for rs in REST_STATES:
                    cell = t_tree["role_tier_trees"][rt][ha].get(rs)
                    if cell is not None:
                        found_strata += 1
                        probs = cell["bucket_probs_q1_to_q4"]
                        assert len(probs) == 4 and all(len(r) == 12 for r in probs)
                        assert all(0.0 <= p <= 1.0 for r in probs for p in r)
        assert found_strata >= 10

        stag = later["star_staggering_by_team"][team]
        assert stag["star1_star2_overlap_min"] > 10.0
        assert stag["star1_solo_min"] >= 0.0
        assert stag["star2_solo_bench_anchor_min"] >= 0.0
        assert 0.0 <= stag["stagger_index"] <= 1.0
        assert stag["stagger_signature"] in ("HEAVY_STAGGER", "BALANCED_STAGGER", "TANDEM_LINE_SHIFT")


def test_chu_swartz_gamma_foul_trouble_hazard_exact_and_dq() -> None:
    a, b = 1.60, 0.15
    t = 6.0
    rim_eb, opp_ftr, is_rim = 0.45, 0.31, True
    th_ref, th_opp, th_role = 0.35, 0.65, 0.28

    out = compute_foul_trouble_hazard(
        elapsed_min=t,
        current_fouls=2,
        a=a,
        b=b,
        rim_crew_eb=rim_eb,
        opp_drive_ftr=opp_ftr,
        is_rim_protector=is_rim,
        theta_ref=th_ref,
        theta_opp=th_opp,
        theta_role=th_role,
    )
    expected_base = stats.gamma.pdf(t, a=a, scale=1.0 / b) / stats.gamma.sf(t, a=a, scale=1.0 / b)
    expected_mult = math.exp(th_ref * rim_eb + th_opp * opp_ftr + th_role * 1.0)
    assert out["base_gamma_hazard"] == pytest.approx(expected_base, rel=1e-5)
    assert out["covariate_multiplier"] == pytest.approx(expected_mult, rel=1e-5)
    assert out["hazard_rate"] == pytest.approx(expected_base * expected_mult, rel=1e-5)
    assert out["dq_transition_mode"] == "BAYESIAN_GAMMA_HAZARD"

    # Increasing hazard (alpha > 1.0)
    h_early = compute_foul_trouble_hazard(elapsed_min=1.5, current_fouls=2, a=a, b=b)
    h_late = compute_foul_trouble_hazard(elapsed_min=12.0, current_fouls=2, a=a, b=b)
    assert h_late["hazard_rate"] > h_early["hazard_rate"]

    # High rim crew + high OppDriveFTr + rim protector strictly elevates hazard
    h_low = compute_foul_trouble_hazard(
        elapsed_min=6.0, current_fouls=2, rim_crew_eb=-0.2, opp_drive_ftr=0.18, is_rim_protector=False
    )
    h_high = compute_foul_trouble_hazard(
        elapsed_min=6.0, current_fouls=2, rim_crew_eb=0.5, opp_drive_ftr=0.35, is_rim_protector=True
    )
    assert h_high["hazard_rate"] > h_low["hazard_rate"]
    assert h_high["survival_prob_at_t"] < h_low["survival_prob_at_t"]

    # MLE DQ transition at k=6 (k=5 -> 6 and k=6 DQ)
    h_k5 = compute_foul_trouble_hazard(elapsed_min=5.0, current_fouls=5)
    assert h_k5["dq_transition_mode"] == "MLE_AT_K6"
    assert h_k5["is_disqualified"] is False

    h_k6 = compute_foul_trouble_hazard(elapsed_min=5.0, current_fouls=6)
    assert h_k6["dq_transition_mode"] == "MLE_AT_K6"
    assert h_k6["is_disqualified"] is True
    assert h_k6["hazard_rate"] == 0.0
    assert h_k6["survival_prob_at_t"] == 0.0


def test_coach_foul_hook_cliff_and_low_foul_star_over_sit_flag() -> None:
    # Surges at (k=2, Q1), (k=3, Q2), (k=4, Q3), (k=5, Q4)
    for qtr, cliff_k in ((1, 2), (2, 3), (3, 4), (4, 5)):
        below = coach_foul_hook_probability(current_fouls=cliff_k - 1, qtr=qtr, clock_rem_sec=420.0)
        at_cliff = coach_foul_hook_probability(current_fouls=cliff_k, qtr=qtr, clock_rem_sec=420.0)
        assert below["q_plus_1_cliff_triggered"] is False
        assert at_cliff["q_plus_1_cliff_triggered"] is True
        assert at_cliff["hook_probability"] > below["hook_probability"] + 0.30

    # Q4 close crunch-time keeps 5-foul star on the floor more than early Q4
    q4_early = coach_foul_hook_probability(current_fouls=5, qtr=4, clock_rem_sec=480.0, score_diff=2.0)
    q4_crunch = coach_foul_hook_probability(current_fouls=5, qtr=4, clock_rem_sec=90.0, score_diff=2.0)
    assert q4_crunch["hook_probability"] < q4_early["hook_probability"]

    # Over-sitting low-foul star flag
    over_sit_profile = {
        "over_sits_low_foul_stars": True,
        "low_foul_star_hook_ratio_vs_league": 1.48,
        "hook_rates_by_qtr_fouls": {
            "Q2_F2": {"hook_rate": 0.45, "support_n": 30},
        },
    }
    flagged = coach_foul_hook_probability(
        current_fouls=2,
        qtr=2,
        clock_rem_sec=420.0,
        role_tier="STAR_1",
        coach_profile=over_sit_profile,
        survival_prob_to_end=0.84,
    )
    assert flagged["over_sits_low_foul_stars_flag"] is True
    assert flagged["hook_regime"] == "LOW_FOUL_STAR_OVER_SIT_WARNING"


def test_blowout_pull_probability_and_nba_cup_group_override() -> None:
    close_game = compute_blowout_pull_probability(score_diff=4.0, time_remaining_min=4.0, is_nba_cup_group=False)
    blowout_reg = compute_blowout_pull_probability(score_diff=22.0, time_remaining_min=4.0, is_nba_cup_group=False)
    blowout_early = compute_blowout_pull_probability(score_diff=22.0, time_remaining_min=9.0, is_nba_cup_group=False)
    blowout_cup = compute_blowout_pull_probability(score_diff=22.0, time_remaining_min=4.0, is_nba_cup_group=True)

    assert blowout_reg["p_clear_bench"] > close_game["p_clear_bench"]
    assert blowout_reg["p_clear_bench"] > blowout_early["p_clear_bench"]
    assert blowout_cup["p_clear_bench"] < blowout_reg["p_clear_bench"]
    assert blowout_cup["cup_suppression_delta"] > 0.10
    assert blowout_cup["regime"] == "NBA_CUP_POINT_DIFF_SUPPRESSED"


def test_weimer_2023_momentum_cooling_exact_multipliers_and_expiry() -> None:
    assert is_mandatory_tv_timeout_mark(538.0, ()) == 540.0
    assert is_mandatory_tv_timeout_mark(355.0, (540.0,)) == 360.0
    assert is_mandatory_tv_timeout_mark(178.0, (540.0, 360.0)) == 180.0
    assert is_mandatory_tv_timeout_mark(120.0, (540.0, 360.0, 180.0)) is None

    # Below run threshold r < 6 -> no cooling
    no_run = apply_weimer_momentum_cooling(unanswered_run=5, stoppage_triggered=True, hot_team_substituted=True)
    assert no_run["cooling_active"] is False
    assert no_run["scoring_multiplier"] == 1.0

    # No hot-team substitution: -6.57% (beta = -0.068)
    no_sub = apply_weimer_momentum_cooling(
        unanswered_run=8,
        stoppage_triggered=True,
        hot_team_substituted=False,
        elapsed_since_stoppage_min=1.5,
        base_scoring_rate=10.0,
    )
    assert no_sub["cooling_active"] is True
    assert no_sub["beta_applied"] == pytest.approx(-0.068)
    assert no_sub["cooling_pct_change"] == pytest.approx(-0.0657)
    assert no_sub["scoring_multiplier"] == pytest.approx(0.9343)
    assert no_sub["adjusted_scoring_rate"] == pytest.approx(9.343)

    # Hot-team substitution counter-trap: -16.1% (beta = -0.176)
    hot_sub = apply_weimer_momentum_cooling(
        unanswered_run=8,
        stoppage_triggered=True,
        hot_team_substituted=True,
        elapsed_since_stoppage_min=2.0,
        base_scoring_rate=10.0,
    )
    assert hot_sub["cooling_active"] is True
    assert hot_sub["beta_applied"] == pytest.approx(-0.176)
    assert hot_sub["cooling_pct_change"] == pytest.approx(-0.161)
    assert hot_sub["scoring_multiplier"] == pytest.approx(0.839)
    assert hot_sub["adjusted_scoring_rate"] == pytest.approx(8.39)

    # Pooled TV timeout: -11.2% (beta = -0.119)
    pooled = apply_weimer_momentum_cooling(
        unanswered_run=6,
        stoppage_triggered=True,
        hot_team_substituted=None,
        elapsed_since_stoppage_min=0.5,
    )
    assert pooled["beta_applied"] == pytest.approx(-0.119)
    assert pooled["cooling_pct_change"] == pytest.approx(-0.112)

    # Expires to 0.0 after 4 minutes
    expired = apply_weimer_momentum_cooling(
        unanswered_run=10,
        stoppage_triggered=True,
        hot_team_substituted=True,
        elapsed_since_stoppage_min=4.0,
    )
    assert expired["cooling_active"] is False
    assert expired["cooling_pct_change"] == 0.0
    assert expired["scoring_multiplier"] == 1.0


def test_stor538_foul_up_3_bridge_and_trap_blocker_13() -> None:
    # 1. Hard t_s >= 3.0s shooting-foul singularity veto
    vetoed = evaluate_nba_foul_up_3_policy(
        shot_clock_sec=2.4,
        ft_pct=0.55,
        three_pt_pct=0.40,
        off_reb_prob=0.30,
    )
    assert vetoed["trap_blocker_13_shot_clock_veto"] is True
    assert vetoed["recommended_policy"] == "DEFEND_3PT"
    assert vetoed["intentional_foul_target_admissible"] is False

    # 2. E_2 = 2*p + o*(1-p)*q and 58.3% OROFT=0.30 threshold vs naive 67.0%
    trap_mid = evaluate_nba_foul_up_3_policy(
        shot_clock_sec=9.0,
        ft_pct=0.62,
        three_pt_pct=0.35,
        off_reb_prob=0.30,
        putback_pts_q=1.0,
        opp_ordinary_ppp=1.12,
    )
    assert trap_mid["trap_blocker_13_shot_clock_veto"] is False
    assert trap_mid["naive_ft_threshold"] == pytest.approx(0.670)
    assert trap_mid["oroft_030_ft_threshold"] == pytest.approx(0.583)
    assert NAIVE_INTENTIONAL_FOUL_FT_THRESHOLD == pytest.approx(0.670)
    assert OROFT_030_INTENTIONAL_FOUL_FT_THRESHOLD == pytest.approx(0.583)
    assert trap_mid["e_2_expected_ft_pts"] == pytest.approx(2.0 * 0.62 + 0.30 * (1.0 - 0.62) * 1.0, abs=1e-6)
    assert trap_mid["trap_blocker_13_oroft_trap_triggered"] is True
    assert trap_mid["intentional_foul_target_admissible"] is False

    # Direct reuse check against STOR 538 simulator
    direct_sim = simulate_foul_up_3_endgame(
        ft_pct=0.62,
        three_pt_pct=0.35,
        off_reb_prob=0.30,
        home_ft_pct=0.80,
        ot_win_prob=0.50,
        n_sims=10000,
        seed=538,
    )
    assert trap_mid["stor538_sim"] == direct_sim

    # Shooter below 58.3% with t_s >= 3.0s IS admissible
    admissible = evaluate_nba_foul_up_3_policy(
        shot_clock_sec=7.5,
        ft_pct=0.55,
        three_pt_pct=0.38,
        off_reb_prob=0.30,
    )
    assert admissible["trap_blocker_13_shot_clock_veto"] is False
    assert admissible["trap_blocker_13_oroft_trap_triggered"] is False
    assert admissible["intentional_foul_target_admissible"] is True


def test_generated_nba_coach_mind_profiles_json_integrity() -> None:
    assert DEFAULT_PROFILES_PATH.exists(), "nba_coach_mind_profiles.json must be generated"
    profiles = json.loads(DEFAULT_PROFILES_PATH.read_text(encoding="ascii"))

    # Zero bookmaker contamination pre-Stage 5
    seal = assert_zero_bookmaker_contamination_pre_stage5(profiles, path="profiles_artifact")
    assert len(seal) == 64

    causality = profiles["causality"]
    assert causality["strictly_lt_cutoff_verified"] is True
    assert causality["zero_bookmaker_pre_stage5"] is True
    assert causality["seasons"] == list(range(2018, 2027))
    assert causality["max_game_date_seen"] < causality["cutoff_date"]
    assert causality["team_games_processed"] >= 20000
    assert causality["substitutions_processed"] >= 550000

    assert set(profiles["teams"].keys()) == set(CANONICAL_NBA_TEAMS)

    # Chu & Swartz monotonicity across k=0..5 and alpha >= 1.0
    cs_all = profiles["global_models"]["chu_swartz_gamma_params"]["all_players"]
    means = [cs_all[str(k)]["mean_min"] for k in range(6)]
    for k in range(6):
        assert cs_all[str(k)]["a"] >= 1.0
    for k in range(5):
        assert means[k] >= means[k + 1] - 1e-4
    assert cs_all["5"]["estimator"] == "MLE_DQ_TRANSITION"

    # Blowout logistic + NBA Cup suppression verified on real lake
    blow_g = profiles["global_models"]["blowout_pull_global"]
    assert blow_g["gamma_1"] > 0.0
    assert blow_g["gamma_2"] > 0.0
    assert blow_g["gamma_cup"] >= 0.50
    cup_cmp = profiles["global_models"]["nba_cup_vs_non_cup_15plus_4m"]
    assert cup_cmp["cup_total_n"] > 0
    assert cup_cmp["non_cup_total_n"] > 0

    # Weimer runs observed in real lake
    weimer_g = profiles["global_models"]["weimer_momentum_cooling"]
    assert weimer_g["runs_ge6_observed"] > 10000
    assert weimer_g["runs_ge6_stopped_by_timeout_or_tv_mark"] > 1000


def test_zero_exec_or_eval_in_nba_modules() -> None:
    import ast
    nba_dir = REPO_ROOT / "intelligence" / "nba"
    offenders: List[str] = []
    for py_path in sorted(nba_dir.rglob("*.py")):
        tree = ast.parse(py_path.read_text(encoding="ascii"), filename=str(py_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("exec", "eval"):
                offenders.append(f"{py_path.relative_to(REPO_ROOT)}:{node.lineno}:{node.func.id}")
    assert not offenders, f"Forbidden exec/eval calls found: {offenders}"
