"""Week 12 Sunday Pre-Sim Coaches' Mind Wiring, Shortcut Removal & 6-Axis Sensitivity Tests.

Verifies:
  1. Stage 1B `stage_d_delta` sign orientation (`HOME - AWAY`, swap symmetry) and precision-shrunk
     TS (`mcp_cognitive_router` 0.30 + `master_situational_reasoning_aggregator` 0.20) + Python
     (`equation_gate` 0.50) blending clamped to `[-0.35, +0.35]` with exact `equation_gate` keys.
  2. `sovereign_v61` non-zero responsiveness to `coach_mind_upstream_priors`, `corpus_non_epa_scalars`,
     `gse_213_athlete_priors`, `jev_state_tensor`, and Nov 28 morning analytics CSVs, world-by-world
     simulated `1H` receiving yardage conservation (zero `0.49x` multipliers), and fail-closed
     `assert_zero_bookmaker_contamination_pre_stage5`.
  3. Replacement of synthetic `rng.normal` residuals in `compile_week12_sovereign_sealed_slate_and_receipt.py`
     with chronological OOS residuals from `games.parquet`, empirical OOS prop quantile calibration grid
     in `gse_connected_game_workflow.py`, and algebraic injury/OL/QB `feat14` + non-empty `layer2_context`
     & `q_inputs` in `build_week12_sunday_sniper_card.py`.
  4. All 6 counterfactual perturbation axes on real Week 12 Sunday matchups (`NO @ CIN`, `NE @ LAC`, `LV @ CLE`):
     (1) `QB1 -> Backup QB` drops pass EPA & win prob,
     (2) `WR1 / RB1 Out` redistributes conserved yardage (`max_diff < 1e-6`),
     (3) `2x OL Out` (with default status & omitted `snap_pct`) increases sack rate & applies TE1 chip-block tax,
     (4) `Calm 65F/4mph -> Cold Wind 28F/22mph` lowers YPA, FG LUT, and projected total monotonically,
     (5) `Coaching PROE / tau_hat / Blitz override` shifts pass rate, 4th-down attempts, and sack rate causally,
     (6) `Book spread / total / ML move` leaves Stage 2/3/4 projections `100.000%` identical (`0.0` diff)
         while shifting Stage 5 de-vigged edge & gate verdict.
"""
from __future__ import annotations

import inspect
import json
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    _load_nov28_morning_analytics_and_coaching_tables,
    allocate_pure_coach_first_players,
    assert_zero_bookmaker_contamination_pre_stage5,
    compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
    simulate_pure_coach_first_matchup,
)
from intelligence.reasoning.equation_gate import evaluate_12304_equations_cognitive_router
from scripts.ops.build_week12_sunday_sniper_card import (
    FALLBACK_W12_SUNDAY_GAMES,
    build_week12_sunday_sniper_card,
    compute_algebraic_injury_ol_qb_adjustments,
)
from scripts.ops.compile_week12_sovereign_sealed_slate_and_receipt import (
    BANNED_PUBLIC_WORDS,
    _canonical_receipt_digest,
    _load_chronological_oos_margin_residuals,
    compile_week12_sovereign_web_slate,
)
from scripts.ops.gse_connected_game_workflow import (
    _build_clean_coach_mind_priors,
    _load_empirical_oos_prop_calibration_grid,
    blend_stage1b_ts_and_python_cognitive_routers,
    compile_stage1_to_stage2_simulation_priors,
    compute_qb_tier_adjusted_epa,
    execute_connected_game_workflow,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# 1. Stage 1B Sign Orientation, Swap Symmetry & TS+Python Router Blending
# ---------------------------------------------------------------------------


def test_stage1b_sign_orientation_and_swap_symmetry(monkeypatch: pytest.MonkeyPatch) -> None:
    """`stage_d_delta > 0` (`HOME - AWAY`) must boost HOME EPA, reduce AWAY EPA, and obey swap symmetry."""
    monkeypatch.setenv("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")
    s1a = {
        "away": "NE",
        "home": "LAC",
        "week": 12,
        "pure_coach_first_mode": True,
        "away_qb1_starter": "Drake Maye",
        "home_qb1_starter": "Justin Herbert",
        "base_away_off_epa": 0.050,
        "base_home_off_epa": 0.050,
        "scheme_matchup_synthesis": {
            "bal_defense_vs_jax_offense": {"bdb2025_tlaw_epa_mofo_vs_mofc_delta": 0.0},
            "jax_defense_vs_bal_offense": {"bdb2025_home_epa_mofo_vs_mofc_delta": 0.0},
        },
    }

    def _eval_with_delta(delta_val: float) -> dict[str, Any]:
        s1b = {
            "pure_coach_first_mode": True,
            "clamped_log_odds_delta": delta_val,
            "cognitive_router_4stage_execution": {
                "stage_d_clamped_log_odds_delta": delta_val,
                "stage_d_james_stein_shrinkage": 0.88,
            },
        }
        return compile_stage1_to_stage2_simulation_priors(
            s1a,
            s1b,
            qb_status_override={
                "away_qb_tier": "QB1",
                "home_qb_tier": "QB1",
                "away_qb1": "Drake Maye",
                "home_qb1": "Justin Herbert",
            },
            game_context={"away": "NE", "home": "LAC", "verified_board_athletes": {}, "_persist_outputs": False},
        )

    res_neg = _eval_with_delta(-0.30)
    res_zero = _eval_with_delta(0.0)
    res_pos = _eval_with_delta(+0.30)

    assert res_pos["home"]["off_epa_override"] > res_zero["home"]["off_epa_override"] > res_neg["home"]["off_epa_override"]
    assert res_pos["away"]["off_epa_override"] < res_zero["away"]["off_epa_override"] < res_neg["away"]["off_epa_override"]

    # Exact swap-safe symmetry on the Stage 1B QB adjustment formula:
    # Swapping HOME <-> AWAY flips `stage_d_delta -> -stage_d_delta`.
    base_a, base_b = 0.062, -0.018
    mofo_a, mofo_b = 0.012, -0.008
    d = 0.28
    away_orig = compute_qb_tier_adjusted_epa(base_a + 0.25 * mofo_a - 0.015 * d, "QB1")["adjusted_off_epa"]
    home_orig = compute_qb_tier_adjusted_epa(base_b + 0.25 * mofo_b + 0.015 * d, "QB1")["adjusted_off_epa"]

    # Swap teams: former AWAY is now HOME with flipped delta `-d`; former HOME is now AWAY with `-d`
    away_swapped = compute_qb_tier_adjusted_epa(base_b + 0.25 * mofo_b - 0.015 * (-d), "QB1")["adjusted_off_epa"]
    home_swapped = compute_qb_tier_adjusted_epa(base_a + 0.25 * mofo_a + 0.015 * (-d), "QB1")["adjusted_off_epa"]

    assert away_orig == pytest.approx(home_swapped, abs=1e-12)
    assert home_orig == pytest.approx(away_swapped, abs=1e-12)


def test_stage1b_ts_and_python_router_blending_and_equation_gate_keys() -> None:
    """Verify exact `equation_gate.py` keys and 0.30/0.20/0.50 TS+Python router blend without 0.0 overwrite."""
    eq_gate_out = evaluate_12304_equations_cognitive_router(
        {
            "away_team": "NE",
            "home_team": "LAC",
            "week": 12,
            "is_indoor": True,
            "wind_mph": 0.0,
            "temp_f": 70.0,
            "home_off_epa": 0.06,
            "away_off_epa": 0.01,
        }
    )
    assert "stage_d_james_stein_factor" in eq_gate_out
    assert "raw_log_odds_delta" in eq_gate_out
    assert "clamped_log_odds_delta" in eq_gate_out
    assert "active_signal_families_count" in eq_gate_out

    blend = blend_stage1b_ts_and_python_cognitive_routers(
        raw_router={"clampedLogOddsDelta": 0.20},
        msra_block={"shrunkLogOddsDelta": 0.10},
        tactical_prior={},
        eq_gate_12k={
            "stage_d_james_stein_factor": 0.89,
            "raw_log_odds_delta": 0.18,
            "clamped_log_odds_delta": 0.16,
            "active_signal_families_count": 214,
        },
        fallback_orthogonal_sum=0.0,
        fallback_js=0.85,
        fallback_families_count=100,
    )
    # 0.30 * 0.20 + 0.20 * 0.10 + 0.50 * 0.16 = 0.06 + 0.02 + 0.08 = 0.16
    assert blend["stage_d_james_stein_factor"] == pytest.approx(0.89, abs=1e-6)
    assert blend["active_signal_families_count"] == 214
    assert blend["component_contributions"]["ts_mcp_cognitive_router"] == pytest.approx(0.06, abs=1e-6)
    assert blend["component_contributions"]["ts_master_situational_aggregator"] == pytest.approx(0.02, abs=1e-6)
    assert blend["component_contributions"]["python_equation_gate"] == pytest.approx(0.08, abs=1e-6)
    assert blend["blended_clamped_log_odds_delta"] == pytest.approx(0.16, abs=1e-6)

    # Verify [-0.35, +0.35] hard clamp on extreme aligned inputs
    extreme_hi = blend_stage1b_ts_and_python_cognitive_routers(
        raw_router={"clampedLogOddsDelta": 0.80},
        msra_block={"shrunkLogOddsDelta": 0.80},
        tactical_prior={},
        eq_gate_12k={"stage_d_james_stein_factor": 0.95, "raw_log_odds_delta": 0.90, "clamped_log_odds_delta": 0.80},
        fallback_orthogonal_sum=0.0,
        fallback_js=0.90,
        fallback_families_count=200,
    )
    extreme_lo = blend_stage1b_ts_and_python_cognitive_routers(
        raw_router={"clampedLogOddsDelta": -0.80},
        msra_block={"shrunkLogOddsDelta": -0.80},
        tactical_prior={},
        eq_gate_12k={"stage_d_james_stein_factor": 0.95, "raw_log_odds_delta": -0.90, "clamped_log_odds_delta": -0.80},
        fallback_orthogonal_sum=0.0,
        fallback_js=0.90,
        fallback_families_count=200,
    )
    assert extreme_hi["blended_clamped_log_odds_delta"] == pytest.approx(0.35, abs=1e-6)
    assert extreme_lo["blended_clamped_log_odds_delta"] == pytest.approx(-0.35, abs=1e-6)


# ---------------------------------------------------------------------------
# 2. Sovereign V61 Coach-Mind / JEV / Nov 28 CSVs / 1H Conservation / Zero-Book
# ---------------------------------------------------------------------------


def test_sovereign_v61_coach_mind_jev_nov28_csvs_1h_conservation_and_zero_book_guard() -> None:
    """Verify Nov 28 CSVs, upstream Coach-Mind/Corpus/GSE-213/JEV responsiveness, 1H conservation, and zero-book guard."""
    nov28 = _load_nov28_morning_analytics_and_coaching_tables()
    assert len(nov28["nov28_files_loaded"]) == 5
    assert len(nov28["coach_modules_loaded"]) >= 4
    assert len(nov28["tau_by_team"]) >= 28

    # Ensure zero static `0.49` 1H receiving shortcut remains in allocate_pure_coach_first_players
    alloc_src = inspect.getsource(allocate_pure_coach_first_players)
    assert "* 0.49" not in alloc_src

    base_tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
    )
    base_sim = simulate_pure_coach_first_matchup(base_tensor, n_sims=4000, seed=20261129)
    base_alloc = allocate_pure_coach_first_players(base_tensor, base_sim, seed=20261129)

    # Pass non-zero upstream Coach-Mind, Corpus scalars, GSE-213 priors, and JEV state tensor
    wired_coach_mind = {
        "away_tau_hat": 0.30,
        "home_tau_hat": 0.72,
        "away_proe": -0.04,
        "home_proe": 0.06,
        "away_rz_td_delta": -0.02,
        "home_rz_td_delta": 0.03,
    }
    wired_corpus = {
        "away_pass_rate_corpus_delta": -0.03,
        "home_pass_rate_corpus_delta": 0.04,
        "away_sack_prob_adj": 0.012,
        "home_sack_prob_adj": -0.008,
        "away_pace_sec_adj": 1.2,
        "home_pace_sec_adj": -1.4,
        "away_redzone_td_prob_delta": -0.015,
        "home_redzone_td_prob_delta": 0.025,
        "player_target_and_carry_multipliers": {
            "Ja'Marr Chase": {"target_mult": 1.16},
            "Chase Brown": {"carry_mult": 1.15},
        },
    }
    wired_g213 = {
        "Ja'Marr Chase": {"eb_shrunk_rec_yds_prior": 96.0},
        "Tee Higgins": {"eb_shrunk_rec_yds_prior": 52.0},
        "Chase Brown": {"eb_shrunk_rush_yds_prior": 78.0},
    }
    wired_jev = {
        "by_team": {
            "NO": {"pass_prob": 0.48, "pressure_disruption_noul": 0.36},
            "CIN": {"pass_prob": 0.66, "pressure_disruption_noul": 0.24},
        },
        "by_state": {
            "NO": {
                "neutral_within_6": {"pass_prob": 0.49, "pressure_noul": 0.35},
                "trailing_7plus": {"pass_prob": 0.62, "pressure_noul": 0.38},
                "leading_7plus": {"pass_prob": 0.38, "pressure_noul": 0.31},
            },
            "CIN": {
                "neutral_within_6": {"pass_prob": 0.65, "pressure_noul": 0.24},
                "trailing_7plus": {"pass_prob": 0.74, "pressure_noul": 0.26},
                "leading_7plus": {"pass_prob": 0.54, "pressure_noul": 0.22},
            },
        },
    }

    wired_tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
        coach_mind_upstream_priors=wired_coach_mind,
        corpus_non_epa_scalars=wired_corpus,
        gse_213_athlete_priors=wired_g213,
        jev_state_tensor=wired_jev,
    )
    wired_sim = simulate_pure_coach_first_matchup(wired_tensor, n_sims=4000, seed=20261129)
    wired_alloc = allocate_pure_coach_first_players(
        wired_tensor,
        wired_sim,
        gse_213_athlete_priors=wired_g213,
        corpus_non_epa_scalars=wired_corpus,
        coach_mind_upstream_priors=wired_coach_mind,
        seed=20261129,
    )

    assert wired_tensor["home"]["coach_tau_hat"] > base_tensor["home"]["coach_tau_hat"]
    assert wired_tensor["home"]["eff_pass_rate"] > base_tensor["home"]["eff_pass_rate"]
    assert wired_sim["summary"]["home_pass_rate_mean"] > base_sim["summary"]["home_pass_rate_mean"]
    assert (
        wired_alloc["player_summaries"]["Ja'Marr Chase"]["projections"]["rec_yds"]["mean"]
        > base_alloc["player_summaries"]["Ja'Marr Chase"]["projections"]["rec_yds"]["mean"]
    )

    # Verify world-by-world 1H receiving yardage conservation against simulated `vecs["{side}_h1_pass_yds"]`
    for side_key in ("away", "home"):
        tc = wired_alloc["team_conservation"][side_key]
        assert float(tc["h1_rec_yds_max_conservation_diff"]) < 1e-6
        assert float(tc["rec_yds_max_conservation_diff"]) < 1e-6
        assert float(tc["rush_yds_max_conservation_diff"]) < 1e-6

    # Fail-closed pre-Stage-5 zero-bookmaker contamination guard
    with pytest.raises(RuntimeError, match="COACH_FIRST_FIREWALL_VIOLATION"):
        assert_zero_bookmaker_contamination_pre_stage5({"coach_proe": 0.03, "posted_spread_line": -3.5})


# ---------------------------------------------------------------------------
# 3. Shortcut Removals: OOS Margin Residuals, Prop Calibration Grid & Sniper Card
# ---------------------------------------------------------------------------


def test_eliminated_shortcuts_oos_residuals_prop_cal_grid_and_sniper_card_wiring(tmp_path: Path) -> None:
    """Verify real OOS margin residuals, real OOS prop calibration grid, and Sniper Card injury/Layer-2/Q51 wiring."""
    compiler_path = REPO_ROOT / "scripts" / "ops" / "compile_week12_sovereign_sealed_slate_and_receipt.py"
    compiler_src = compiler_path.read_text(encoding="utf-8")
    assert "rng.normal" not in compiler_src

    oos_bundle = _load_chronological_oos_margin_residuals()
    assert oos_bundle["oos_games_count"] >= 240
    assert str(oos_bundle["latest_settled_game_id"]).startswith("2026_")

    # Compile Sunday Week 12 sealed slate into tmp_path (NEVER mutating apps/web/** in Wave 1)
    tmp_slate_out = tmp_path / "week12-sovereign-sealed-slate.json"
    compiled = compile_week12_sovereign_web_slate(
        primary_away="NE",
        primary_home="LAC",
        week=12,
        output_slate_path=tmp_slate_out,
        write_output=True,
    )
    assert tmp_slate_out.is_file()
    rec = compiled["execution_receipt"]
    assert rec["primary_matchup"] == "NE @ LAC"
    assert rec["gates_1_to_5_pass"] is True
    assert rec["n_over_ess_ratio"] <= 12.42
    assert rec["sinkhorn_scratched_jacobs_mass"] == 0.0
    assert rec["sinkhorn_l1_residual"] <= 1e-12
    receipt_core = {k: v for k, v in rec.items() if k not in ("generated_at_utc", "receipt_sha256")}
    assert _canonical_receipt_digest(receipt_core) == rec["receipt_sha256"]
    for row in list(compiled["sealed_plays"]) + list(compiled["documented_passes"]):
        assert row["publishAllowed"] is False
        for text_field in ("selection", "rationale", "matchup"):
            val = str(row[text_field])
            val.encode("ascii", "strict")
            for bad in BANNED_PUBLIC_WORDS:
                assert bad.lower() not in val.lower()

    # Verify empirical OOS prop calibration grid replaces 12-row toy constant
    prop_grid = _load_empirical_oos_prop_calibration_grid()
    assert int(prop_grid["n_quantile_knots"]) >= 32
    assert len(prop_grid["cal_raw_probs"]) == int(prop_grid["n_quantile_knots"])
    assert len(prop_grid["sources"]) >= 1

    # Verify bounded [-0.06, +0.06] algebraic injury/OL/QB adjustments & non-empty layer2_context / q_inputs
    extreme_inj = compute_algebraic_injury_ol_qb_adjustments(
        {
            "CIN": [
                "Joe Burrow (QB): Out",
                "Orlando Brown Jr. (LT): Out",
                "Ted Karras (C): Out",
                "Alex Cappa (RG): Out",
                "Ja'Marr Chase (WR): Out",
                "Tee Higgins (WR): Out",
            ],
            "NO": [],
        },
        home_team="CIN",
        away_team="NO",
    )
    for k_bound in ("trench_inj_adj", "epa_inj_adj", "air_inj_adj", "ed_inj_adj", "rz_inj_adj", "logit_inj_adj"):
        assert -0.06 <= float(extreme_inj[k_bound]) <= 0.06
    assert extreme_inj["trench_inj_adj"] < 0.0
    assert extreme_inj["epa_inj_adj"] < 0.0
    assert extreme_inj["home_ol_out"] == 3
    assert extreme_inj["home_qb_out"] is True

    no_cin_base = [dict(g) for g in FALLBACK_W12_SUNDAY_GAMES if g["matchup"] == "NO@CIN"]
    no_cin_inj = [
        {
            **no_cin_base[0],
            "injuries": {
                "NO": [],
                "CIN": [
                    "Joe Burrow (QB): Out",
                    "Orlando Brown Jr. (LT): Out",
                    "Ted Karras (C): Out",
                ],
            },
        }
    ]
    card_healthy = build_week12_sunday_sniper_card(
        fetch_live=False,
        games_override=no_cin_base,
        persist_outputs=False,
    )
    card_injured = build_week12_sunday_sniper_card(
        fetch_live=False,
        games_override=no_cin_inj,
        persist_outputs=False,
    )
    g_h = card_healthy["games"][0]
    g_i = card_injured["games"][0]
    assert g_h["layer2_context_populated"] is True
    assert g_h["q_inputs_populated"] is True
    xsit_i = g_i["canonical_unified_spine"]["xsituational_and_settlement_audit"]
    assert xsit_i["q1_to_q51_all_present"] is True
    assert xsit_i["ol_attrition"]["CIN"]["ol_starters_out"] == 2
    assert g_i["feat14_vector"] != g_h["feat14_vector"]
    assert g_i["p_home_cover"] < g_h["p_home_cover"]


# ---------------------------------------------------------------------------
# 4..9. All 6 Counterfactual Perturbation Axes on Week 12 Sunday Matchups
# ---------------------------------------------------------------------------


def test_axis1_qb1_to_backup_qb_drops_pass_epa_and_win_prob() -> None:
    """Axis (1): `QB1 -> Backup QB` on `NO @ CIN` drops pass EPA, pass yards, and win prob."""
    t_qb1 = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=6.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
        home_qb1_prob_starts=1.0,
    )
    s_qb1 = simulate_pure_coach_first_matchup(t_qb1, n_sims=6000, seed=20261201)

    t_qb2 = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=6.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Jake Browning",
        home_qb1_prob_starts=0.0,
        excluded_players=[{"team": "CIN", "name": "Joe Burrow", "position": "QB", "status": "out"}],
    )
    s_qb2 = simulate_pure_coach_first_matchup(t_qb2, n_sims=6000, seed=20261201)

    assert (
        t_qb2["home"]["qb_mixture"]["mixture_epa_per_dropback"]
        < t_qb1["home"]["qb_mixture"]["mixture_epa_per_dropback"]
    )
    assert t_qb2["home"]["holistic_epa_shift"] < t_qb1["home"]["holistic_epa_shift"]
    assert s_qb2["summary"]["home_pass_yds_mean"] < s_qb1["summary"]["home_pass_yds_mean"]
    assert s_qb2["summary"]["home_win_prob"] < s_qb1["summary"]["home_win_prob"]


def test_axis2_wr1_and_rb1_out_redistributes_conserved_yardage() -> None:
    """Axis (2): `WR1 / RB1 Out` redistributes target/carry share while conserving team yards (`max_diff < 1e-6`)."""
    t_full = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=6.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
    )
    s_full = simulate_pure_coach_first_matchup(t_full, n_sims=5000, seed=20261202)
    a_full = allocate_pure_coach_first_players(t_full, s_full, seed=20261202)

    excl = [
        {"team": "CIN", "name": "Ja'Marr Chase", "position": "WR", "status": "out"},
        {"team": "CIN", "name": "Chase Brown", "position": "RB", "status": "out"},
    ]
    t_out = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=6.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
        excluded_players=excl,
    )
    s_out = simulate_pure_coach_first_matchup(t_out, n_sims=5000, seed=20261202)
    a_out = allocate_pure_coach_first_players(t_out, s_out, excluded_players=excl, seed=20261202)

    ps_full = a_full["player_summaries"]
    ps_out = a_out["player_summaries"]
    assert "Ja'Marr Chase" not in ps_out
    assert "Chase Brown" not in ps_out
    assert (
        ps_out["Tee Higgins"]["projections"]["rec_yds"]["mean"]
        > ps_full["Tee Higgins"]["projections"]["rec_yds"]["mean"]
    )
    assert (
        ps_out["Samaje Perine"]["projections"]["rush_yds"]["mean"]
        > ps_full["Samaje Perine"]["projections"]["rush_yds"]["mean"]
    )

    tc_home = a_out["team_conservation"]["home"]
    assert float(tc_home["rec_yds_max_conservation_diff"]) < 1e-6
    assert float(tc_home["h1_rec_yds_max_conservation_diff"]) < 1e-6
    assert float(tc_home["rush_yds_max_conservation_diff"]) < 1e-6


def test_axis3_two_ol_out_increases_sack_rate_and_applies_te1_chip_tax() -> None:
    """Axis (3): `2x OL Out` (defaulting status='out' & snap_pct=0.80) raises sack rate & applies TE1 chip-block tax."""
    t_clean = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
        is_indoor=True,
        away_qb1_name="Drake Maye",
        home_qb1_name="Justin Herbert",
    )
    s_clean = simulate_pure_coach_first_matchup(t_clean, n_sims=6000, seed=20261203)
    a_clean = allocate_pure_coach_first_players(t_clean, s_clean, seed=20261203)

    # Deliberately omit `status` and `snap_pct` to verify counterfactual OL defaults!
    ol_excl = [
        {"team": "NE", "name": "Counterfactual Starting LT", "position": "LT"},
        {"team": "NE", "name": "Counterfactual Starting RG", "position": "RG"},
    ]
    t_ol2 = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
        is_indoor=True,
        away_qb1_name="Drake Maye",
        home_qb1_name="Justin Herbert",
        excluded_players=ol_excl,
    )
    s_ol2 = simulate_pure_coach_first_matchup(t_ol2, n_sims=6000, seed=20261203)
    a_ol2 = allocate_pure_coach_first_players(t_ol2, s_ol2, excluded_players=ol_excl, seed=20261203)

    assert len(t_ol2["away"]["ol_out_slots"]) == 2
    assert t_ol2["away"]["base_sack_rate"] > t_clean["away"]["base_sack_rate"]
    assert s_ol2["summary"]["away_sack_rate_mean"] > s_clean["summary"]["away_sack_rate_mean"]
    hh_clean = a_clean["player_summaries"]["Hunter Henry"]
    hh_ol2 = a_ol2["player_summaries"]["Hunter Henry"]
    assert hh_ol2["te1_chip_block_tax"] < 1.0
    assert hh_ol2["projections"]["rec_yds"]["mean"] < hh_clean["projections"]["rec_yds"]["mean"]


def test_axis4_calm_65f_4mph_to_cold_wind_28f_22mph_monotonic_drag() -> None:
    """Axis (4): Outdoor `LV @ CLE` `65F/4mph/Dry` -> `28F/22mph/Dry` -> `28F/22mph/Rain` lowers CPOE, YPA, FG LUT, and total monotonically."""
    t_calm = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="LV",
        home_team="CLE",
        week=12,
        is_indoor=False,
        temp_f=65.0,
        wind_mph=4.0,
        precip_active=False,
        precip_prob_pct=0.0,
        humidity_pct=45.0,
        auto_hydrate_week12_weather=True,
    )
    s_calm = simulate_pure_coach_first_matchup(t_calm, n_sims=6000, seed=20261204)

    t_dry_gale = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="LV",
        home_team="CLE",
        week=12,
        is_indoor=False,
        temp_f=28.0,
        wind_mph=22.0,
        precip_active=False,
        precip_prob_pct=0.0,
        humidity_pct=45.0,
        auto_hydrate_week12_weather=True,
    )
    s_dry_gale = simulate_pure_coach_first_matchup(t_dry_gale, n_sims=6000, seed=20261204)

    t_gale = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="LV",
        home_team="CLE",
        week=12,
        is_indoor=False,
        temp_f=28.0,
        wind_mph=22.0,
        precip_active=True,
        precip_prob_pct=85.0,
        humidity_pct=92.0,
        auto_hydrate_week12_weather=True,
    )
    s_gale = simulate_pure_coach_first_matchup(t_gale, n_sims=6000, seed=20261204)

    # Caller-provided weather & precipitation must never be overwritten by `auto_hydrate_week12_weather`
    assert t_calm["temp_f"] == 65.0
    assert t_calm["wind_mph"] == 4.0
    assert t_calm["precip_active"] is False
    assert t_gale["temp_f"] == 28.0
    assert t_gale["wind_mph"] == 22.0
    assert t_gale["precip_active"] is True
    assert t_gale["precip_prob_pct"] == 85.0
    assert (
        t_gale["motif_nov28_sweep_signals"]["away"]["weather_cpoe_env_delta"]
        - t_dry_gale["motif_nov28_sweep_signals"]["away"]["weather_cpoe_env_delta"]
    ) == pytest.approx(-0.0180, abs=1e-4)

    assert s_gale["summary"]["away_ypa_mean"] < s_calm["summary"]["away_ypa_mean"]
    assert s_gale["summary"]["home_ypa_mean"] < s_calm["summary"]["home_ypa_mean"]
    assert s_gale["summary"]["fg_lut_35_58_mean"] < s_dry_gale["summary"]["fg_lut_35_58_mean"] < s_calm["summary"]["fg_lut_35_58_mean"]
    assert s_gale["summary"]["gse_fair_total"] < s_dry_gale["summary"]["gse_fair_total"] < s_calm["summary"]["gse_fair_total"]


def test_axis5_coaching_proe_tau_hat_and_blitz_override_causal_shifts() -> None:
    """Axis (5): Coaching `proe_delta`, `fourth_down_aggression_delta`, and `def_blitz_delta` shift sim causally."""
    t_passive = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
        is_indoor=True,
        away_qb1_name="Drake Maye",
        home_qb1_name="Justin Herbert",
        coaching_override={
            "away": {
                "proe_delta": -0.08,
                "fourth_down_aggression_delta": -0.22,
                "def_blitz_delta": -0.10,
            },
            "home": {
                "proe_delta": -0.06,
                "fourth_down_aggression_delta": -0.20,
                "def_blitz_delta": -0.10,
            },
        },
    )
    s_passive = simulate_pure_coach_first_matchup(t_passive, n_sims=6000, seed=20261205)

    t_aggr = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
        is_indoor=True,
        away_qb1_name="Drake Maye",
        home_qb1_name="Justin Herbert",
        coaching_override={
            "away": {
                "proe_delta": +0.08,
                "fourth_down_aggression_delta": +0.24,
                "def_blitz_delta": +0.14,
            },
            "home": {
                "proe_delta": +0.08,
                "fourth_down_aggression_delta": +0.24,
                "def_blitz_delta": +0.14,
            },
        },
    )
    s_aggr = simulate_pure_coach_first_matchup(t_aggr, n_sims=6000, seed=20261205)

    assert s_aggr["summary"]["away_pass_rate_mean"] > s_passive["summary"]["away_pass_rate_mean"]
    assert s_aggr["summary"]["home_pass_rate_mean"] > s_passive["summary"]["home_pass_rate_mean"]
    assert s_aggr["summary"]["away_fourth_down_att_mean"] > s_passive["summary"]["away_fourth_down_att_mean"]
    assert s_aggr["summary"]["home_fourth_down_att_mean"] > s_passive["summary"]["home_fourth_down_att_mean"]
    assert s_aggr["summary"]["away_sack_rate_mean"] > s_passive["summary"]["away_sack_rate_mean"]
    assert s_aggr["summary"]["home_sack_rate_mean"] > s_passive["summary"]["home_sack_rate_mean"]


def test_axis6_book_spread_total_ml_move_zero_pre_stage5_diff_and_stage5_shift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Axis (6): Book line move leaves Stage 2/3/4 `100.000%` identical (`0.0` diff) while shifting Stage 5."""
    import scripts.ops.preflight_live_roster_injury_gate as gate

    class _FrozenW12Date(date):
        @classmethod
        def today(cls) -> date:
            return date(2026, 11, 29)

    monkeypatch.setattr(gate, "date", _FrozenW12Date)
    monkeypatch.setenv("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")
    run_open = execute_connected_game_workflow(
        away="NE",
        home="LAC",
        week=12,
        n_sims=2500,
        persist_outputs=False,
        pure_coach_first=True,
        overrides={
            "book_lines": {
                "posted_home_spread": -2.5,
                "posted_total": 35.5,
                "away_sp_odds": -110,
                "home_sp_odds": -110,
                "over_tot_odds": -110,
                "under_tot_odds": -110,
                "away_ml_odds": 120,
                "home_ml_odds": -142,
            }
        },
    )
    run_steamed = execute_connected_game_workflow(
        away="NE",
        home="LAC",
        week=12,
        n_sims=2500,
        persist_outputs=False,
        pure_coach_first=True,
        overrides={
            "book_lines": {
                "posted_home_spread": 5.5,
                "posted_total": 48.5,
                "away_sp_odds": -135,
                "home_sp_odds": 114,
                "over_tot_odds": -122,
                "under_tot_odds": 102,
                "away_ml_odds": -245,
                "home_ml_odds": 200,
            }
        },
    )

    s2_open = run_open["stage2_jev_spine_and_10k_simulation"]
    s2_steam = run_steamed["stage2_jev_spine_and_10k_simulation"]
    s34_open = run_open["stage3_4_conserved_post_sim_projections"]
    s34_steam = run_steamed["stage3_4_conserved_post_sim_projections"]
    s5_open = run_open["stage5_360_conjunction_gate"]
    s5_steam = run_steamed["stage5_360_conjunction_gate"]

    # Stage 2 & Stage 3/4 projections and zero-bookmaker seals MUST have exact 0.0 difference
    assert (
        s2_open["zero_bookmaker_pre_stage5_seal_sha256"]
        == s2_steam["zero_bookmaker_pre_stage5_seal_sha256"]
    )
    assert (
        s2_open["sovereign_v61_coach_first_summary"]
        == s2_steam["sovereign_v61_coach_first_summary"]
    )
    assert (
        s2_open["branch_a_tuten_out_primary"]
        == s2_steam["branch_a_tuten_out_primary"]
    )
    assert (
        json.dumps(s34_open["athlete_post_sim_projections"], sort_keys=True)
        == json.dumps(s34_steam["athlete_post_sim_projections"], sort_keys=True)
    )

    # Stage 5 game line evaluations MUST shift on spread, total, and moneyline de-vigged probabilities & edges
    gl_open = s5_open["game_line_evaluations"]
    gl_steam = s5_steam["game_line_evaluations"]
    assert s5_open["stage5_receipt_sha256"] != s5_steam["stage5_receipt_sha256"]
    assert gl_open[0]["selection"] != gl_steam[0]["selection"]
    assert gl_open[0]["market_prob_devig"] != gl_steam[0]["market_prob_devig"]
    assert gl_open[0]["net_edge"] != gl_steam[0]["net_edge"]
    assert gl_open[2]["selection"] != gl_steam[2]["selection"]
    assert gl_open[4]["market_prob_devig"] != gl_steam[4]["market_prob_devig"]


def test_jev_by_state_isolated_sensitivity_both_nested_and_pipe_formats() -> None:
    """Hold `by_team == {}` fixed and vary ONLY `jev_state_tensor['by_state']` (`trailing_7plus` `0.40 -> 0.85`,
    `leading_7plus` `0.75 -> 0.30`, plus pressure disruption) in BOTH nested and pipe-delimited formats."""
    # 1. Nested `{team: {"trailing_7plus": ..., "leading_7plus": ...}}` format with `by_team = {}`
    jev_nested_low_trail = {
        "by_team": {},
        "by_state": {
            "NO": {
                "trailing_7plus": {"pass_prob": 0.40, "pressure_disruption_noul": 0.20},
                "leading_7plus": {"pass_prob": 0.75, "pressure_disruption_noul": 0.20},
            },
            "CIN": {
                "trailing_7plus": {"pass_prob": 0.40, "pressure_disruption_noul": 0.20},
                "leading_7plus": {"pass_prob": 0.75, "pressure_disruption_noul": 0.20},
            },
        },
    }
    jev_nested_high_trail = {
        "by_team": {},
        "by_state": {
            "NO": {
                "trailing_7plus": {"pass_prob": 0.85, "pressure_disruption_noul": 0.50},
                "leading_7plus": {"pass_prob": 0.30, "pressure_disruption_noul": 0.50},
            },
            "CIN": {
                "trailing_7plus": {"pass_prob": 0.85, "pressure_disruption_noul": 0.50},
                "leading_7plus": {"pass_prob": 0.30, "pressure_disruption_noul": 0.50},
            },
        },
    }

    t_low = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
        jev_state_tensor=jev_nested_low_trail,
    )
    t_high = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
        jev_state_tensor=jev_nested_high_trail,
    )
    assert t_low["away"]["jev_team_state_tilts"]["trail_pass_prob"] == pytest.approx(0.40, abs=1e-4)
    assert t_high["away"]["jev_team_state_tilts"]["trail_pass_prob"] == pytest.approx(0.85, abs=1e-4)
    assert t_low["home"]["jev_team_state_tilts"]["lead_pass_prob"] == pytest.approx(0.75, abs=1e-4)
    assert t_high["home"]["jev_team_state_tilts"]["lead_pass_prob"] == pytest.approx(0.30, abs=1e-4)

    sim_low = simulate_pure_coach_first_matchup(t_low, n_sims=6000, seed=20261129)
    sim_high = simulate_pure_coach_first_matchup(t_high, n_sims=6000, seed=20261129)

    # Trailing pass rates MUST surge for both teams, leading pass rates MUST drop for both teams,
    # underdog NO overall pass rate & pass attempts MUST rise, and favorite CIN overall pass rate & pass attempts MUST fall!
    assert sim_high["summary"]["away_trailing_pass_rate_mean"] > sim_low["summary"]["away_trailing_pass_rate_mean"] + 0.12
    assert sim_high["summary"]["home_trailing_pass_rate_mean"] > sim_low["summary"]["home_trailing_pass_rate_mean"] + 0.12
    assert sim_high["summary"]["away_leading_pass_rate_mean"] < sim_low["summary"]["away_leading_pass_rate_mean"] - 0.12
    assert sim_high["summary"]["home_leading_pass_rate_mean"] < sim_low["summary"]["home_leading_pass_rate_mean"] - 0.12
    assert sim_high["summary"]["away_pass_rate_mean"] > sim_low["summary"]["away_pass_rate_mean"] + 0.015
    assert sim_high["summary"]["away_pass_att_mean"] > sim_low["summary"]["away_pass_att_mean"] + 0.8
    assert sim_high["summary"]["home_pass_rate_mean"] < sim_low["summary"]["home_pass_rate_mean"] - 0.015
    assert sim_high["summary"]["home_pass_att_mean"] < sim_low["summary"]["home_pass_att_mean"] - 0.8
    assert sim_high["summary"]["away_sack_rate_mean"] > sim_low["summary"]["away_sack_rate_mean"]

    # 2. Pipe-delimited `"{off}|{db}|{fz}|{ss}"` format from `gse_coach_mind_simulator.py:1114-1124` with `by_team = {}`
    base_no_jev = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
    )
    jev_pipe_low = {
        "by_team": {},
        "by_state": {
            "NO|2nd_long|midfield|trailing_7+": {"count": 14, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.40, "pressure_disruption_noul": 0.22},
            "NO|1st_10|own_territory|leading_7+": {"count": 10, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.75, "pressure_disruption_noul": 0.22},
            "CIN|2nd_long|midfield|trailing_7+": {"count": 10, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.40, "pressure_disruption_noul": 0.22},
            "CIN|1st_10|plus_territory|leading_7+": {"count": 16, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.75, "pressure_disruption_noul": 0.22},
        },
    }
    jev_pipe_high = {
        "by_team": {},
        "by_state": {
            "NO|2nd_long|midfield|trailing_7+": {"count": 14, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.85, "pressure_disruption_noul": 0.48},
            "NO|1st_10|own_territory|leading_7+": {"count": 10, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.30, "pressure_disruption_noul": 0.48},
            "CIN|2nd_long|midfield|trailing_7+": {"count": 10, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.85, "pressure_disruption_noul": 0.48},
            "CIN|1st_10|plus_territory|leading_7+": {"count": 16, "pass_prob": 0.54, "script_conditioned_pass_prob": 0.30, "pressure_disruption_noul": 0.48},
        },
    }
    sim_pipe_low = simulate_pure_coach_first_matchup(base_no_jev, n_sims=6000, seed=20261129, jev_state_tensor=jev_pipe_low)
    sim_pipe_high = simulate_pure_coach_first_matchup(base_no_jev, n_sims=6000, seed=20261129, jev_state_tensor=jev_pipe_high)
    assert sim_pipe_high["summary"]["away_trailing_pass_rate_mean"] > sim_pipe_low["summary"]["away_trailing_pass_rate_mean"] + 0.12
    assert sim_pipe_high["summary"]["home_leading_pass_rate_mean"] < sim_pipe_low["summary"]["home_leading_pass_rate_mean"] - 0.12
    assert sim_pipe_high["summary"]["away_pass_rate_mean"] > sim_pipe_low["summary"]["away_pass_rate_mean"] + 0.015
    assert sim_pipe_high["summary"]["home_pass_rate_mean"] < sim_pipe_low["summary"]["home_pass_rate_mean"] - 0.015


def test_stage1a_clean_coach_mind_forwarding_and_isolated_rz_td_delta() -> None:
    """Verify `_build_clean_coach_mind_priors` preserves all 5 Stage 1A coaching-mind keys,
    `pre_sim_total_intelligence_gate.py` finds 0 silent except swallowers, and isolated
    `coach_mind_upstream_priors={'home_rz_td_delta': +0.08, 'away_rz_td_delta': -0.08}` moves simulated RZ TD conversion."""
    from scripts.guardrails.pre_sim_total_intelligence_gate import scan_silent_except_blocks

    wf_hits = scan_silent_except_blocks(REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py", REPO_ROOT)
    assert wf_hits == []

    mock_s1a = {
        "away_proe": -0.025,
        "home_proe": 0.038,
        "away_rz_td_delta": -0.08,
        "home_rz_td_delta": 0.08,
        "team_coaching_mind_profiles": {
            "NO": {
                "tau_hat": 0.34,
                "script_elasticity": {"beta_script": -0.09},
                "dc_pressure": [{"n_dropbacks": 40, "pressure_proxy": 0.19}, {"n_dropbacks": 0, "pressure_proxy": float("nan")}],
                "pressure_answer": {"mean_answer_delta": -0.14},
                "redzone_mix": {"n_rz_plays": 24, "rz_proe": -0.04, "gtg_pass_rate": 0.44},
            },
            "CIN": {
                "tau_hat": 0.68,
                "script_elasticity": {"beta_script": -0.26},
                "dc_pressure": [{"n_dropbacks": 35, "pressure_proxy": 0.24}],
                "pressure_answer": {"mean_answer_delta": 0.18},
                "redzone_mix": {"n_rz_plays": 28, "rz_proe": 0.07, "gtg_pass_rate": 0.62},
            },
        },
    }
    mock_s1b = {"cognitive_router_4stage_execution": {"stage_d_clamped_log_odds_delta": 0.12}}
    mock_comp = {"away_proe": -0.025, "home_proe": 0.038}
    mock_lb = {"away_q41_scripted_epa_delta": -0.01, "home_q41_scripted_epa_delta": 0.015}

    clean_cm = _build_clean_coach_mind_priors(
        away="NO",
        home="CIN",
        stage1a_receipt=mock_s1a,
        stage1b_receipt=mock_s1b,
        compiled_stage1_priors=mock_comp,
        load_bearing_ref=mock_lb,
    )
    for side in ("away", "home"):
        for k_suffix in ("tau_hat", "script_elasticity", "dc_pressure", "pressure_answer", "rz_td_delta"):
            full_k = f"{side}_{k_suffix}"
            assert full_k in clean_cm, f"Missing {full_k} in _clean_coach_mind_priors"
    assert clean_cm["away_tau_hat"] == pytest.approx(0.34, abs=1e-4)
    assert clean_cm["home_tau_hat"] == pytest.approx(0.68, abs=1e-4)
    assert clean_cm["away_script_elasticity"] == pytest.approx(-0.09, abs=1e-4)
    assert clean_cm["home_script_elasticity"] == pytest.approx(-0.26, abs=1e-4)
    assert clean_cm["away_dc_pressure"] == pytest.approx(0.19, abs=1e-4)
    assert clean_cm["home_dc_pressure"] == pytest.approx(0.24, abs=1e-4)
    assert clean_cm["away_pressure_answer"] == pytest.approx(-0.14, abs=1e-4)
    assert clean_cm["home_pressure_answer"] == pytest.approx(0.18, abs=1e-4)
    assert clean_cm["away_rz_td_delta"] == pytest.approx(-0.08, abs=1e-5)
    assert clean_cm["home_rz_td_delta"] == pytest.approx(0.08, abs=1e-5)

    # Isolated red-zone TD delta perturbation (`home_rz_td_delta: +0.08`, `away_rz_td_delta: -0.08`)
    t_rz_base = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
    )
    t_rz_tilted = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
        coach_mind_upstream_priors={"home_rz_td_delta": 0.08, "away_rz_td_delta": -0.08},
    )
    assert t_rz_tilted["home"]["rz_td_efficiency"] > t_rz_base["home"]["rz_td_efficiency"] + 0.05
    assert t_rz_tilted["away"]["rz_td_efficiency"] < t_rz_base["away"]["rz_td_efficiency"] - 0.05

    sim_rz_base = simulate_pure_coach_first_matchup(t_rz_base, n_sims=6000, seed=20261129)
    sim_rz_tilted = simulate_pure_coach_first_matchup(
        t_rz_tilted,
        n_sims=6000,
        seed=20261129,
        coach_mind_upstream_priors={"home_rz_td_delta": 0.08, "away_rz_td_delta": -0.08},
    )
    sim_rz_rt_only = simulate_pure_coach_first_matchup(
        t_rz_base,
        n_sims=6000,
        seed=20261129,
        coach_mind_upstream_priors={"home_rz_td_delta": 0.08, "away_rz_td_delta": -0.08},
    )
    assert sim_rz_tilted["summary"]["home_rz_td_conv_rate"] > sim_rz_base["summary"]["home_rz_td_conv_rate"] + 0.015
    assert sim_rz_tilted["summary"]["away_rz_td_conv_rate"] < sim_rz_base["summary"]["away_rz_td_conv_rate"] - 0.015
    assert sim_rz_rt_only["summary"]["home_rz_td_conv_rate"] > sim_rz_base["summary"]["home_rz_td_conv_rate"] + 0.015
    assert sim_rz_rt_only["summary"]["away_rz_td_conv_rate"] < sim_rz_base["summary"]["away_rz_td_conv_rate"] - 0.015
    assert sim_rz_tilted["summary"]["home_total_tds_mean"] > sim_rz_base["summary"]["home_total_tds_mean"]
    assert sim_rz_tilted["summary"]["away_total_tds_mean"] < sim_rz_base["summary"]["away_total_tds_mean"]

    # Also verify non-zero tensor & simulation response to Stage 1A dc_pressure & pressure_answer
    t_press = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NO",
        home_team="CIN",
        week=12,
        is_indoor=False,
        temp_f=52.0,
        wind_mph=7.0,
        away_qb1_name="Tyler Shough",
        home_qb1_name="Joe Burrow",
        coach_mind_upstream_priors={
            "home_dc_pressure": 0.34,
            "away_pressure_answer": -0.25,
            "away_dc_pressure": 0.08,
            "home_pressure_answer": 0.25,
        },
    )
    assert t_press["away"]["base_sack_rate"] > t_rz_base["away"]["base_sack_rate"]
    assert t_press["home"]["base_sack_rate"] < t_rz_base["home"]["base_sack_rate"]
    assert t_press["home"]["base_comp_pct"] > t_rz_base["home"]["base_comp_pct"]


def test_week12_all_11_dossiers_audit_json_and_sunday_sovereign_sealed_slate() -> None:
    """Verify all 11 Sunday/MNF dossiers, 3-engine Sniper Card upgrade, 6-axis audit JSON/MD, and Web Sealed Slate."""
    import hashlib
    from intelligence.engine.canonical_unified_engine import _lookup_connected_dossier_prob
    from scripts.guardrails.pre_sim_total_intelligence_gate import scan_silent_except_blocks
    from scripts.ops.run_week12_sunday_sensitivity_and_harmony_suite import (
        AUDIT_JSON_OUT_PATH,
        AUDIT_MD_OUT_PATH,
        WEEK12_SUNDAY_MNF_MATCHUPS,
    )

    suite_hits = scan_silent_except_blocks(
        REPO_ROOT / "scripts" / "ops" / "run_week12_sunday_sensitivity_and_harmony_suite.py",
        REPO_ROOT,
    )
    assert suite_hits == []

    # 1. All 11 Week 12 Sunday + MNF dossiers exist and resolve in _lookup_connected_dossier_prob
    assert len(WEEK12_SUNDAY_MNF_MATCHUPS) == 11
    for aw, hm in WEEK12_SUNDAY_MNF_MATCHUPS:
        dp = REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{aw.lower()}_{hm.lower()}_week12.json"
        assert dp.is_file(), f"Missing Week 12 dossier: {dp.name}"
        probe = _lookup_connected_dossier_prob(aw, hm, 12, repo_root=REPO_ROOT)
        assert probe["found"] is True
        assert len(str(probe.get("master_bundle_sha256") or "")) == 64

    # 2. Sunday Calibrated Sniper Card upgraded all 11 games from SITUATIONAL_ONLY to 3-engine reconciliation
    sunday_card_p = REPO_ROOT / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json"
    assert sunday_card_p.is_file()
    sunday_doc = json.loads(sunday_card_p.read_text(encoding="utf-8"))
    assert len(sunday_doc["games"]) == 11
    for g in sunday_doc["games"]:
        arb_v = g["canonical_unified_spine"]["three_engine_arbiter"]["arbiter_verdict"]
        assert arb_v in ("MULTI_ENGINE_COHERENT", "CROSS_ENGINE_DISAGREEMENT_PASS")
        for sc in g["side_evaluations"]:
            assert sc["p_coach_sim"] is not None
            assert not str(sc["layer3_coherence_status"]).startswith("SITUATIONAL_ONLY")

    # 3. 6-Axis Sensitivity & Projections Audit JSON + pure 7-bit ASCII Markdown
    assert AUDIT_JSON_OUT_PATH.is_file()
    assert AUDIT_JSON_OUT_PATH.stat().st_size < 5 * 1024 * 1024
    raw_audit_bytes = AUDIT_JSON_OUT_PATH.read_bytes()
    assert all(b <= 127 for b in raw_audit_bytes)
    audit_doc = json.loads(raw_audit_bytes.decode("ascii"))
    expected_sha = str(audit_doc["audit_receipt_sha256"])
    core_doc = {k: v for k, v in audit_doc.items() if k != "audit_receipt_sha256"}
    canon_bytes = json.dumps(core_doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    assert hashlib.sha256(canon_bytes).hexdigest() == expected_sha
    assert audit_doc["games_count"] == 11
    for ds in audit_doc["eleven_game_projections"]:
        assert len(ds["top_qb_projections"]) >= 1
        assert len(ds["top_rb_projections"]) >= 1
        assert len(ds["top_wr_te_projections"]) >= 1
        assert float(ds["yardage_conservation"]["max_world_conservation_diff"]) < 1e-6

    sens = audit_doc["six_axis_sensitivity_battery"]
    assert sens["all_6_axes_passed"] is True
    assert all(float(r["win_prob_delta"]) < 0.0 for r in sens["axis1_qb1_to_backup"])
    assert all(float(r["max_yardage_conservation_diff"]) < 1e-6 for r in sens["axis2_wr1_rb1_out_conservation"])
    assert all(
        float(r["sack_rate_delta"]) > 0.0 and float(r["te1_chip_block_tax"]) < 1.0
        for r in sens["axis3_two_ol_out_trench_collapse"]
    )
    assert all(float(r["total_drop_pts"]) < 0.0 for r in sens["axis4_outdoor_weather_shock"])
    assert all(
        float(r["home_pass_rate_aggressive"]) > float(r["home_pass_rate_passive"])
        and float(r["home_rz_td_conv_aggressive"]) > float(r["home_rz_td_conv_passive"])
        for r in sens["axis5_coaches_mind_shift"]
    )
    ax6 = sens["axis6_market_steam_and_ml_origin"]
    assert ax6["pre_stage5_seal_identical"] is True
    assert float(ax6["stage2_team_projections_max_diff"]) == 0.0
    assert float(ax6["stage3_4_player_yards_max_diff"]) == 0.0
    assert "RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO" in ax6["rule106_ml_conflicted_vetoes"]

    assert AUDIT_MD_OUT_PATH.is_file()
    md_bytes = AUDIT_MD_OUT_PATH.read_bytes()
    assert all(b <= 127 for b in md_bytes)

    # 4. Week 12 Sunday Sovereign Sealed Slate & Current Sovereign Sealed Slate sync
    w12_slate_p = REPO_ROOT / "apps" / "web" / "lib" / "slate" / "week12-sovereign-sealed-slate.json"
    cur_slate_p = REPO_ROOT / "apps" / "web" / "lib" / "slate" / "current-sovereign-sealed-slate.json"
    assert w12_slate_p.is_file() and cur_slate_p.is_file()
    w12_doc = json.loads(w12_slate_p.read_text(encoding="ascii"))
    cur_doc = json.loads(cur_slate_p.read_text(encoding="ascii"))
    rec_w12 = w12_doc["execution_receipt"]
    rec_cur = cur_doc["execution_receipt"]
    assert rec_w12["primary_matchup"] == "NE @ LAC"
    assert rec_cur["primary_matchup"] == "NE @ LAC"
    assert rec_w12["receipt_sha256"] == rec_cur["receipt_sha256"]
    rec_core = {k: v for k, v in rec_w12.items() if k not in ("generated_at_utc", "receipt_sha256")}
    assert _canonical_receipt_digest(rec_core) == rec_w12["receipt_sha256"]
    assert w12_doc["window_label"] == "Sealed Member Slate (2026 Week 12 Sunday Main Slate & MNF)"
    assert 0 <= w12_doc["counts"]["sealed_member_plays"] <= 5
    assert w12_doc["counts"]["sealed_member_plays"] == len(sunday_doc["sniper_card"])
    assert w12_doc["counts"]["sealed_member_plays"] + w12_doc["counts"]["documented_passes"] == 11
    assert w12_doc["counts"]["publish_public_unredacted"] == 0
    assert len(cur_doc["multi_game_slate_index"]) >= 11


# ---------------------------------------------------------------------------
# 7. Motif Nov 28 10-Finding Sweep Math Bridge, Corpus Dedup & V61 Wiring
# ---------------------------------------------------------------------------


def test_motif_nov28_finding1_special_teams_and_field_position_trilogy_causal_w1_w11() -> None:
    """Verify Finding 1 ST EPA/play (`N/(N+40)` EB), monotone EP-by-yardline chain, and fair-catch EP delta."""
    from intelligence.kernels.motif_nov28_sweep_math_bridge import (
        ALL_32_NFL_TEAMS,
        compute_special_teams_and_field_position_trilogy,
        verify_zero_bookmaker_keys,
    )

    f1 = compute_special_teams_and_field_position_trilogy(max_week=11, repo_root=REPO_ROOT)
    assert f1["max_week"] == 11
    assert len(f1["teams"]) == len(ALL_32_NFL_TEAMS) == 32
    assert abs(float(f1["zero_sum_total_st_epa_residual"])) < 1e-9

    knots = f1["ep_by_own_yardline_knots"]
    assert (
        knots["own_10"]
        < knots["own_20"]
        < knots["own_25"]
        < knots["own_30"]
        < knots["own_35"]
        < knots["own_50"]
        < knots["opp_20_own_80"]
    )
    chain_ep = f1["absorbing_markov_chain_10zone_ep"]
    assert len(chain_ep) == 10
    assert chain_ep[-1] > chain_ep[0]

    st_vals = [float(v["st_epa_per_play"]) for v in f1["teams"].values()]
    dr_vals = [float(v["drive_start_ep_delta"]) for v in f1["teams"].values()]
    fc_vals = [float(v["fair_catch_ep_delta"]) for v in f1["teams"].values()]
    assert max(st_vals) - min(st_vals) > 0.05
    assert max(dr_vals) - min(dr_vals) > 0.15
    assert any(abs(v) > 0.01 for v in fc_vals)
    assert len(verify_zero_bookmaker_keys(f1)) == 64


def test_motif_nov28_findings_2_3_4_rank_tax_patton_neutral_band_and_sharpshotcalc_ridge() -> None:
    """Verify Finding 2 LOO Rank Tax, Finding 3 Patton 0.35-0.65 WP band, and Finding 4 DEN Ridge jump."""
    from intelligence.kernels.motif_nov28_sweep_math_bridge import (
        compute_loo_rank_tax_ratings,
        compute_opponent_adjusted_ridge_ratings,
        compute_patton_neutral_band_profiles,
    )

    f2 = compute_loo_rank_tax_ratings(max_week=11, repo_root=REPO_ROOT)
    assert len(f2["teams"]) == 32
    assert any(abs(float(v["rank_tax_epa"])) > 0.002 for v in f2["teams"].values())
    assert any(abs(float(v["rank_tax_positions"])) >= 0.5 for v in f2["teams"].values())

    f3 = compute_patton_neutral_band_profiles(max_week=11, repo_root=REPO_ROOT)
    assert f3["predicate"] == "0.35 <= wp <= 0.65 AND half_seconds_remaining > 120"
    assert len(f3["teams"]) == 32
    assert float(f3["teams"]["CIN"]["neutral_band_proe"]) > 0.05
    assert 0.40 <= float(f3["teams"]["CIN"]["neutral_band_dropback_rate"]) <= 0.75

    f4 = compute_opponent_adjusted_ridge_ratings(max_week=11, repo_root=REPO_ROOT)
    assert len(f4["teams"]) == 32
    den = f4["teams"]["DEN"]
    assert int(den["def_epa_rank_raw"]) == 14
    assert int(den["def_epa_rank_sched_adj"]) == 6
    assert int(den["def_rank_jump_raw_minus_adj"]) == 8
    assert len(f4["qb_epa_by_def_tier"]) >= 25


def test_motif_nov28_findings_5_6_7_8_10_awowy_eb_qb14_ten_jax_murphy_and_vskf() -> None:
    """Verify Findings 5, 6, 7, 8, and 10 on causal W1-W11 data + algebraic identities."""
    from intelligence.kernels.motif_nov28_sweep_math_bridge import (
        brier_murphy_decomposition,
        compute_14metric_qb_panel_and_matchup_cluster,
        compute_ridge_rapm_awowy_and_eb_prop_pooling,
        compute_vskf_online_team_ratings,
        compute_weather_adjusted_cpoe_delta,
        eb_normal_normal_shrink,
    )

    # Findings 5 & 8: Canonical roster rulings + EB shrinkage monotonicity + Ridge-RAPM stabilization
    s_small = eb_normal_normal_shrink(sample_mean=95.0, sample_var=900.0, n_obs=2.0, prior_mean=45.0, prior_var_tau2=225.0)
    s_large = eb_normal_normal_shrink(sample_mean=95.0, sample_var=900.0, n_obs=10.0, prior_mean=45.0, prior_var_tau2=225.0)
    assert 0.0 < s_small["weight_data"] < s_large["weight_data"] < 1.0
    assert 45.0 < s_small["posterior_mean"] < s_large["posterior_mean"] < 95.0

    f58 = compute_ridge_rapm_awowy_and_eb_prop_pooling(max_week=11, repo_root=REPO_ROOT)
    assert f58["canonical_roster_rulings_verified"]["Geno Smith"] == "NYJ"
    assert f58["canonical_roster_rulings_verified"]["Mike Evans"] == "SF"
    assert f58["wowy_variance_reduction"]["stabilized"] is True
    assert f58["wowy_variance_reduction"]["ridge_awowy_var"] < f58["wowy_variance_reduction"]["unregularized_wowy_var"]

    # Finding 6: 14-metric QB panel, weather CPOE delta, Under-Front drift, and TEN @ JAX deadline test
    assert compute_weather_adjusted_cpoe_delta(is_indoor=True, wind_mph=25.0, temp_f=20.0, precip_active=True) == 0.0
    wx_pen = compute_weather_adjusted_cpoe_delta(is_indoor=False, wind_mph=22.0, temp_f=26.0, precip_active=True)
    assert wx_pen < -0.03

    f6 = compute_14metric_qb_panel_and_matchup_cluster(max_week=11, repo_root=REPO_ROOT)
    assert len(f6["qb_14metric_panel"]) >= 25
    sample_qb = next(iter(f6["qb_14metric_panel"].values()))
    assert len(sample_qb["metrics_14"]) == 14
    tj = f6["ten_jax_explosive_pass_deadline_test"]
    assert tj["matchup"] == "TEN @ JAX"
    assert int(tj["jax_expl20_off_nfl_rank"]) <= 3
    assert int(tj["ten_expl20_def_worst_nfl_rank"]) == 1
    assert float(tj["net_jax_minus_ten_explosive_asymmetry"]) > 0.07
    assert tj["asymmetry_confirmed"] is True

    # Finding 7: Exact Murphy (1973) Brier = REL - RES + UNC decomposition (+ Stephenson within-bin term)
    probs = [0.12, 0.24, 0.38, 0.51, 0.63, 0.74, 0.82, 0.91, 0.45, 0.67, 0.29, 0.58]
    outcomes = [0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 0.0, 1.0]
    murphy = brier_murphy_decomposition(probs, outcomes, n_bins=5)
    assert abs(float(murphy["identity_residual"])) < 1e-12
    assert float(murphy["brier_binned_murphy"]) == pytest.approx(
        float(murphy["reliability"]) - float(murphy["resolution"]) + float(murphy["uncertainty"]),
        abs=1e-7,
    )
    assert float(murphy["brier"]) == pytest.approx(
        float(murphy["brier_binned_murphy"]) + float(murphy["within_bin_term"]),
        abs=1e-7,
    )
    disc_murphy = brier_murphy_decomposition([0.1, 0.1, 0.5, 0.5, 0.9, 0.9], [0.0, 0.0, 1.0, 0.0, 1.0, 1.0], n_bins=5)
    assert float(disc_murphy["brier"]) == pytest.approx(
        float(disc_murphy["reliability"]) - float(disc_murphy["resolution"]) + float(disc_murphy["uncertainty"]),
        abs=1e-7,
    )

    # Finding 10: Unified vSKF online skill ratings across all 3 families
    for mode_k in ("elo_sg_bt", "trueskill_thurstone_vskf", "glicko_bt_vskf"):
        f10 = compute_vskf_online_team_ratings(max_week=11, mode=mode_k, repo_root=REPO_ROOT)
        assert len(f10["teams"]) == 32
        assert all(float(t["sigma2_var"]) < float(f10["sigma0_sq"]) for t in f10["teams"].values())


def test_motif_nov28_finding9_sweep_corpus_15326_to_15325_dedup_betr_and_quarantine() -> None:
    """Verify exact 15,326 -> 15,325 sweep corpus item_key dedup, BETR monotonicity, and @nfl_simulator quarantine."""
    from intelligence.kernels.motif_nov28_sweep_math_bridge import (
        deduplicate_motif_sweep_corpus_and_score_graph,
        score_betr_corpus_item,
    )

    s_ad = float(score_betr_corpus_item(0.40, "ADOPT")["betr_score"])
    s_te = float(score_betr_corpus_item(0.40, "TEST")["betr_score"])
    s_wa = float(score_betr_corpus_item(0.40, "WATCH")["betr_score"])
    s_co = float(score_betr_corpus_item(0.40, "CONTEXT-ONLY")["betr_score"])
    assert s_ad > s_te > s_wa > s_co

    f9 = deduplicate_motif_sweep_corpus_and_score_graph(repo_root=REPO_ROOT)
    assert f9["manifest_raw_records"] == 15326
    assert f9["manifest_unique_records"] == 15325
    assert f9["manifest_duplicates_removed"] == 1
    assert f9["all_66_files_unique_records"] == 15325

    q_items = {str(q["item_key"]): q for q in f9["quarantined_items"]}
    q_item = q_items["2126190863286219063"]
    assert q_item["status"] == "UNVERIFIED / QUARANTINED"
    assert q_item["author"] == "@nfl_simulator"


def test_motif_nov28_sovereign_v61_pre_stage5_wiring_and_zero_bookmaker_invariance() -> None:
    """Verify Sovereign V61 responds causally to Motif sweep tilts while enforcing 0.0 bookmaker contamination."""
    from intelligence.simulation.sovereign_v61_coach_first_zero_book_sim import (
        BookmakerContaminationError,
        compile_holistic_coach_psych_nutrition_and_sovereign_tensor as sim_compile_tensor,
        simulate_pure_coach_first_matchup as sim_run_matchup,
    )

    t_low = sim_compile_tensor(
        away_team="TEN",
        home_team="JAX",
        week=12,
        is_indoor=False,
        temp_f=64.0,
        wind_mph=5.0,
        away_qb1_name="Cam Ward",
        home_qb1_name="Trevor Lawrence",
        motif_sweep_override={
            "home": {
                "st_epa_per_play": -0.055,
                "drive_start_ep_delta": -0.35,
                "fair_catch_ep_delta": -0.10,
                "neutral_band_proe": -0.08,
                "opp_def_sched_vs_raw_gap": -0.04,
                "rank_tax_epa": 0.03,
                "explosive_pass_matchup_delta": -0.06,
                "under_front_rush_drift_delta": -0.08,
            }
        },
    )
    t_high = sim_compile_tensor(
        away_team="TEN",
        home_team="JAX",
        week=12,
        is_indoor=False,
        temp_f=64.0,
        wind_mph=5.0,
        away_qb1_name="Cam Ward",
        home_qb1_name="Trevor Lawrence",
        motif_sweep_override={
            "home": {
                "st_epa_per_play": 0.055,
                "drive_start_ep_delta": 0.35,
                "fair_catch_ep_delta": 0.10,
                "neutral_band_proe": 0.08,
                "opp_def_sched_vs_raw_gap": 0.04,
                "rank_tax_epa": -0.03,
                "explosive_pass_matchup_delta": 0.08,
                "under_front_rush_drift_delta": 0.08,
            }
        },
    )

    assert "motif_nov28_sweep_signals" in t_high
    assert t_high["home"]["kickoff_yl_100"] < t_low["home"]["kickoff_yl_100"]
    assert t_high["home"]["holistic_epa_shift"] > t_low["home"]["holistic_epa_shift"]
    assert t_high["home"]["eff_pass_rate"] > t_low["home"]["eff_pass_rate"]
    assert t_high["home"]["base_ypc_pass"] > t_low["home"]["base_ypc_pass"]
    assert t_high["home"]["base_rush_ypc"] > t_low["home"]["base_rush_ypc"]

    s_low = sim_run_matchup(t_low, n_sims=4000, seed=20261129)
    s_high = sim_run_matchup(t_high, n_sims=4000, seed=20261129)
    assert s_high["summary"]["home_score_mean"] > s_low["summary"]["home_score_mean"]
    assert s_high["summary"]["home_win_prob"] > s_low["summary"]["home_win_prob"]

    with pytest.raises(BookmakerContaminationError):
        sim_compile_tensor(
            away_team="TEN",
            home_team="JAX",
            week=12,
            motif_sweep_override={"home": {"posted_home_spread": -3.5}},
        )


def test_week12_context_packets_gap3_closure_and_nov28_research_feed_integrity() -> None:
    """Verify SIGNAL-COVERAGE-MAP Gap #3 closure on 2026_12_*.json packets and pure-ASCII docs/trainer feed."""
    import sys as _sys

    _src_dir = REPO_ROOT / "src"
    if str(_src_dir) not in _sys.path:
        _sys.path.insert(0, str(_src_dir))
    from gse_engine.ingestion.feed_guard import verify_feed_payload

    cp_ne_lac = json.loads((REPO_ROOT / "data" / "context_packets" / "2026_12_NE_LAC.json").read_text(encoding="utf-8"))
    cp_lv_cle = json.loads((REPO_ROOT / "data" / "context_packets" / "2026_12_LV_CLE.json").read_text(encoding="utf-8"))
    cp_sea_sf = json.loads((REPO_ROOT / "data" / "context_packets" / "2026_12_SEA_SF.json").read_text(encoding="utf-8"))

    l08_lac = cp_ne_lac["layers"]["L08_rest_travel_and_circadian"]["signals"]
    l08_cle = cp_lv_cle["layers"]["L08_rest_travel_and_circadian"]["signals"]
    l08_sf = cp_sea_sf["layers"]["L08_rest_travel_and_circadian"]["signals"]
    assert float(l08_lac["rest_differential_days"]) == -7.0
    assert float(l08_lac["timezone_delta_hours"]) == 3.0
    assert float(l08_cle["rest_differential_days"]) == 7.0
    assert float(l08_cle["timezone_delta_hours"]) == -3.0
    assert float(l08_sf["rest_differential_days"]) == -7.0

    l07_lac = cp_ne_lac["layers"]["L07_officials_and_referee_crew"]["signals"]
    assert l07_lac["referee_assignment_status"] in ("HONEST_EMPTY_UNPOSTED_PREGAME", "POSTED_LIVE")

    schemes = {
        json.loads(p.read_text(encoding="utf-8"))["layers"]["L13_scheme_vs_scheme"]["signals"]["offensive_scheme"]
        for p in (REPO_ROOT / "data" / "context_packets").glob("2026_12_*.json")
    }
    shells = {
        json.loads(p.read_text(encoding="utf-8"))["layers"]["L13_scheme_vs_scheme"]["signals"]["defensive_shell"]
        for p in (REPO_ROOT / "data" / "context_packets").glob("2026_12_*.json")
    }
    assert len(schemes) >= 3
    assert len(shells) >= 3

    lessons_p = (
        REPO_ROOT
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-28"
        / "recent-picks-grading-root-causes-and-sunday-w12-lessons.md"
    )
    lessons_b = lessons_p.read_bytes()
    assert all(b <= 127 for b in lessons_b)
    lessons_txt = lessons_b.decode("ascii")
    for req_tok in (
        "@GalaxySportsHQ",
        "174",
        "0-4-0",
        "5-10",
        "UNVERIFIED / QUARANTINED",
        "Geno Smith -> NYJ QB",
        "Mike Evans -> SF WR",
        "Brock Purdy",
        "Mac Jones",
        "TEN @ JAX",
    ):
        assert req_tok in lessons_txt

    feed_p = (
        REPO_ROOT
        / "brain"
        / "feeds"
        / "2026-11-28"
        / "2026-11-28-motif-sweep-math-and-sunday-w12-feed.jsonl"
    )
    assert feed_p.is_file()
    feed_b = feed_p.read_bytes()
    assert all(b <= 127 for b in feed_b)
    feed_lines = [ln for ln in feed_b.splitlines() if ln.strip()]
    assert len(feed_lines) >= 5
    for idx, r_ln in enumerate(feed_lines):
        parsed = json.loads(r_ln.decode("ascii"))
        assert parsed["schema"] == "gse-mind-feed-v2"
        verdict = verify_feed_payload(r_ln, "json")
        assert verdict.ok, f"Motif feed line {idx} failed feed_guard: {verdict}"


def test_refuter_round1_was_ari_ts_overlay_nonzero_js_and_equation_gate_wiring() -> None:
    """Regression guard for all 3 Blind Adversarial Refuter Round-1 counter-evidence items:
    1. `WAS@ARI` has a real Week 12 TS overlay receipt (`WAS_ARI_ts_overlay_receipt.json`),
       `week12_ts_overlay_receipts.json` preserves >= 11 games, and `WAS @ ARI` dossier/audit
       has zero Nov 5 Week-9 `JAX@BAL` (`0.35` / `0.105`) fallback contamination.
    2. Every `s2026_w12/*_ts_overlay_receipt.json` file has `0.0 < jamesSteinShrinkage < 1.0`,
       team-specific `tauHatCoach` (not hardcoded `0.45`), and 11/11 distinct TS MCP router
       and MSRA contributions across Sunday/MNF games.
    3. `build_dynamic_matchup_situational_context` + `equation_gate.py` bind real matchup PBP/env
       with `spread_home == 0.0` & `market_anchor_prob == 0.0` when `pure_coach_first=True`,
       opposite-sign `home_qb_tier=QB2` vs `away_qb_tier=QB2` attribution, and 11/11 distinct
       `python_equation_gate` contributions across Sunday/MNF games.
    """
    from intelligence.coaching.situational_layer2_compiler_51q import (
        build_dynamic_matchup_situational_context,
    )
    from intelligence.reasoning.equation_gate import (
        extract_normalized_game_state_bindings,
        evaluate_12304_equations_cognitive_router,
    )
    from scripts.ops.gse_connected_game_workflow import _get_2026_team_pbp_ftn_stats
    from scripts.ops.run_week12_sunday_sensitivity_and_harmony_suite import (
        AUDIT_JSON_OUT_PATH,
        WEEK12_SUNDAY_MNF_MATCHUPS,
    )

    # --- Item 1 & Item 2: TS overlay receipts on disk ---
    ts_dir = REPO_ROOT / "data" / "engine" / "ts_overlays" / "s2026_w12"
    was_ari_ts_p = ts_dir / "WAS_ARI_ts_overlay_receipt.json"
    assert was_ari_ts_p.is_file(), "Missing WAS_ARI_ts_overlay_receipt.json"
    was_ari_ts = json.loads(was_ari_ts_p.read_text(encoding="utf-8"))
    assert was_ari_ts["matchup"] == "WAS@ARI"
    assert was_ari_ts["coachFirstMode"] is True
    assert 0.0 < float(was_ari_ts["mcpCognitiveRouter"]["jamesSteinShrinkage"]) < 1.0
    assert float(was_ari_ts["mcpCognitiveRouter"]["clampedLogOddsDelta"]) != pytest.approx(0.35, abs=1e-6)

    w12_summary_p = REPO_ROOT / "data" / "engine" / "week12_ts_overlay_receipts.json"
    w12_summary = json.loads(w12_summary_p.read_text(encoding="utf-8"))
    assert int(w12_summary["gamesProcessedCount"]) >= 11
    summary_matchups = {str(r["matchup"]) for r in w12_summary["receipts"]}
    assert "WAS@ARI" in summary_matchups

    all_ts_files = sorted(ts_dir.glob("*_ts_overlay_receipt.json"))
    assert len(all_ts_files) >= 11
    for p in all_ts_files:
        doc = json.loads(p.read_text(encoding="utf-8"))
        r = doc["mcpCognitiveRouter"]
        js = float(r["jamesSteinShrinkage"])
        assert 0.0 < js < 1.0, f"{p.name} has invalid jamesSteinShrinkage={js}"
        assert float(r["tauHatCoach"]) != pytest.approx(0.45, abs=1e-6), f"{p.name} still has hardcoded tauHatCoach=0.45"
        assert "shrunkLogOddsDelta" in doc["masterSituationalOverlay"]

    # --- Item 1, 2 & 3 on regenerated 11-game dossiers & audit JSON ---
    was_ari_dossier = json.loads(
        (REPO_ROOT / "data" / "engine" / "connected_workflow_dossier_was_ari_week12.json").read_text(encoding="utf-8")
    )
    was_ari_ts_block = was_ari_dossier["stage1b_5367_equations_pre_sim_review"][
        "cognitive_router_4stage_execution"
    ]["mcp_cognitive_router_ts_telemetry"]
    assert was_ari_ts_block["ts_overlay_receipt_path"] == "data/engine/ts_overlays/s2026_w12/WAS_ARI_ts_overlay_receipt.json"
    assert float(was_ari_ts_block["ts_mcp_clamped_log_odds_delta"]) != pytest.approx(0.35, abs=1e-6)
    assert 0.0 < float(was_ari_ts_block["ts_stage_d_james_stein_shrinkage"]) < 1.0
    assert 0.0 < float(was_ari_ts_block["stage_d_james_stein_shrinkage"]) < 1.0

    audit_doc = json.loads(AUDIT_JSON_OUT_PATH.read_text(encoding="ascii"))
    projs = audit_doc["eleven_game_projections"]
    assert len(projs) == len(WEEK12_SUNDAY_MNF_MATCHUPS) == 11

    ts_mcp_contribs = set()
    ts_msra_contribs = set()
    py_eq_contribs = set()
    blended_deltas = set()
    for g in projs:
        assert str(g.get("ts_overlay_receipt_path") or "").startswith("data/engine/ts_overlays/s2026_w12/")
        assert 0.0 < float(g["stage_d_james_stein_shrinkage"]) < 1.0
        assert 0.0 < float(g["ts_stage_d_james_stein_shrinkage"]) < 1.0
        cc = g["stage1b_component_contributions"]
        ts_mcp_contribs.add(float(cc["ts_mcp_cognitive_router"]))
        ts_msra_contribs.add(float(cc["ts_master_situational_aggregator"]))
        py_eq_contribs.add(float(cc["python_equation_gate"]))
        blended_deltas.add(float(g["stage1b_blended_log_odds_delta"]))
        if g["matchup"] == "WAS @ ARI":
            assert float(cc["ts_mcp_cognitive_router"]) != pytest.approx(0.105, abs=1e-6)
            assert float(cc["ts_master_situational_aggregator"]) != 0.0

    assert len(ts_mcp_contribs) == 11
    assert len(ts_msra_contribs) == 11
    assert len(py_eq_contribs) == 11
    assert len(blended_deltas) == 11

    # --- Item 3 direct QB2 side-attribution & pure_coach_first zero-bookmaker binding check ---
    pbp_stats = _get_2026_team_pbp_ftn_stats()
    env_cf = {"is_indoor": False, "wind_mph": 9.0, "temp_f": 44.0, "pure_coach_first": True}
    ctx_qb1_qb1 = build_dynamic_matchup_situational_context(
        "LV", "CLE", week=12, away_qb_tier="QB1", home_qb_tier="QB1", team_pbp_stats=pbp_stats, env_cfg=env_cf
    )
    ctx_hm_qb2 = build_dynamic_matchup_situational_context(
        "LV", "CLE", week=12, away_qb_tier="QB1", home_qb_tier="QB2", team_pbp_stats=pbp_stats, env_cfg=env_cf
    )
    ctx_aw_qb2 = build_dynamic_matchup_situational_context(
        "LV", "CLE", week=12, away_qb_tier="QB2", home_qb_tier="QB1", team_pbp_stats=pbp_stats, env_cfg=env_cf
    )

    b_base = extract_normalized_game_state_bindings(ctx_qb1_qb1)
    b_aw_qb2 = extract_normalized_game_state_bindings(ctx_aw_qb2)
    assert b_base["spread_home"] == 0.0
    assert b_base["market_anchor_prob"] == 0.0
    assert b_aw_qb2["home_qb_tier_delta"] == pytest.approx(b_base["home_qb_tier_delta"], abs=1e-9)
    assert b_aw_qb2["away_qb_tier_delta"] < b_base["away_qb_tier_delta"] - 0.20

    d_base = float(evaluate_12304_equations_cognitive_router(ctx_qb1_qb1)["clamped_log_odds_delta"])
    d_hm_qb2 = float(evaluate_12304_equations_cognitive_router(ctx_hm_qb2)["clamped_log_odds_delta"])
    d_aw_qb2 = float(evaluate_12304_equations_cognitive_router(ctx_aw_qb2)["clamped_log_odds_delta"])
    assert d_hm_qb2 < d_base < d_aw_qb2


def test_refuter_round2_context_packet_ol_bindings_rain_axis4_and_stage5_conjunction_gates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regression guard for all 3 Blind Adversarial Refuter Round-2 counter-evidence items:
    1. Stage-1B reads `layers.L08_rest_travel_and_circadian.signals.{rest_differential_days, timezone_delta_hours}`,
       `layers.L06_venue_surface_and_weather.signals`, and `excluded_players` OL attrition:
       - `NE@LAC` binds `rest_differential_days == -0.5` (`-7.0d`), `short_week == 1.0`,
         `time_zone_shift_hours == +0.5` (`+3.0h`), and `is_indoor == 1.0` (SoFi Dome `70F`).
       - `LV@CLE` binds `rest_differential_days == +0.5` (`+7.0d`), `time_zone_shift_hours == -0.5` (`-3.0h`).
       - `ATL@MIN`, `NO@CIN`, and `NYG@IND` bind non-zero `home_ol_starters_out` / `away_ol_starters_out`,
         and counterfactual OL exclusions shift Stage-1B bindings and `equation_gate` output.
    2. Axis 4 (`62F/4mph/Dry -> 28F/22mph/Rain`) perturbs precipitation (`precip_active=True`,
       `precip_prob_pct=85.0`, `humidity_pct=92.0`), fires `beta_precip = -0.0180`, and
       `execute_connected_game_workflow(..., overrides={"weather": {"precip_prob": 0.85}})`
       propagates `precip_active=True` into Stage 2 `sovereign_v61_coach_first_summary`.
    3. Every emitted Week 12 Sunday/MNF dossier obeys Stage-5 Hard Conjunction Gates:
       - `0` PLAYs with Moneyline or juice worse than `-175` (`NO@CIN -570`, `WAS@ARI -343`,
         `NYG@IND -276`, `NYJ@MIA -257`, `LV@CLE -236` all `PASS`),
       - `0` un-catalyzed / indoor dome `Totals UNDER` PLAYs (`NYG@IND Under 41.5`, `NE@LAC Under 34.5` both `PASS`),
       - `<= 1` PLAY per game (`NYG@IND` and `TEN@JAX` each `<= 1`),
       - every PLAY satisfies `0.035 <= net_edge <= 0.120` and `wilson_lower_90 >= market_prob_devig + 0.015`,
       - `correlated_sgp_constructions == []`.
    """
    from intelligence.coaching.situational_layer2_compiler_51q import (
        build_dynamic_matchup_situational_context,
    )
    from intelligence.reasoning.equation_gate import (
        evaluate_12304_equations_cognitive_router,
        extract_normalized_game_state_bindings,
    )
    from scripts.ops.gse_connected_game_workflow import (
        _enrich_env_with_context_packet_and_ol_exclusions,
        _get_2026_team_pbp_ftn_stats,
        _get_matchup_env_coach_safe,
        execute_connected_game_workflow,
    )
    from scripts.ops.run_week12_sunday_sensitivity_and_harmony_suite import (
        AUDIT_JSON_OUT_PATH,
        WEEK12_SUNDAY_MNF_MATCHUPS,
    )

    indoor_homes = {"ARI", "ATL", "DAL", "DET", "HOU", "IND", "LAC", "LAR", "LV", "MIN", "NO"}
    dossiers_by_pair: dict[tuple[str, str], dict] = {}
    total_slate_plays = 0

    for aw, hm in WEEK12_SUNDAY_MNF_MATCHUPS:
        d_path = REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{aw.lower()}_{hm.lower()}_week12.json"
        assert d_path.is_file(), f"Missing dossier {d_path}"
        doc = json.loads(d_path.read_text(encoding="utf-8"))
        dossiers_by_pair[(aw, hm)] = doc

        nb = doc["stage1b_5367_equations_pre_sim_review"]["cognitive_router_4stage_execution"][
            "normalized_game_state_bindings"
        ]
        if hm in indoor_homes:
            assert nb["is_indoor"] == 1.0, f"{aw}@{hm} Stage 1B should be indoor=1.0, got {nb['is_indoor']}"

        # --- Item 3: Stage-5 Hard Conjunction Gate invariants across all 11 dossiers ---
        s5 = doc["stage5_360_conjunction_gate"]
        assert s5["correlated_sgp_constructions"] == []
        assert s5["sgp_conjunction_gate"]["publishAllowed"] is False

        gl_plays = [
            g for g in s5["game_line_evaluations"]
            if g.get("publishAllowed") is True or str(g.get("decision") or "").upper() == "PLAY"
        ]
        pe_plays = [
            pe for pe in s5["core_prop_evaluations"]
            if pe.get("publishAllowed") is True or str(pe.get("decision") or "").upper() == "PLAY"
        ]
        game_total_plays = len(gl_plays) + len(pe_plays)
        assert game_total_plays <= 1, f"{aw}@{hm} emitted {game_total_plays} PLAYs (> 1 cap)"
        assert int(s5["board_summary"]["approved_plays_count"]) == game_total_plays
        total_slate_plays += game_total_plays

        for g in gl_plays:
            am = int(g["american_odds"])
            assert am >= -175, f"{aw}@{hm} approved heavy-juice line {g}"
            edge = float(g["net_edge"])
            assert 0.035 <= edge <= 0.120, f"{aw}@{hm} approved out-of-band edge {g}"
            w_lb = float(g["wilson_lower_90"])
            mkt_p = float(g["market_prob_devig"])
            assert w_lb >= mkt_p + 0.015 - 1e-6, f"{aw}@{hm} failed CI margin gate: {g}"
            if str(g["market"]).upper() == "TOTAL" and str(g["selection"]).upper().startswith("UNDER"):
                assert hm not in indoor_homes, f"{aw}@{hm} approved indoor dome Totals UNDER: {g}"

    assert total_slate_plays <= 8

    # Explicit verification of the exact historical Refuter Round-2 Stage-5 failure cases:
    for (aw, hm), banned_sel in (
        (("NO", "CIN"), "CIN ML"),
        (("WAS", "ARI"), "WAS ML"),
        (("NYG", "IND"), "NYG ML"),
        (("NYG", "IND"), "Under "),
        (("NYJ", "MIA"), "NYJ ML"),
        (("LV", "CLE"), "CLE ML"),
        (("NE", "LAC"), "Under "),
    ):
        gls = dossiers_by_pair[(aw, hm)]["stage5_360_conjunction_gate"]["game_line_evaluations"]
        matched = [g for g in gls if banned_sel in str(g.get("selection") or "")]
        assert matched, f"Could not find {banned_sel} in {aw}@{hm} game_line_evaluations"
        for m_row in matched:
            assert m_row["publishAllowed"] is False and m_row["decision"] == "PASS", (
                f"{aw}@{hm} {banned_sel} violated Stage-5 ban: {m_row}"
            )

    # --- Item 1: Specific ContextPacket rest/TZ/dome & Stage-0 OL starter exclusion bindings ---
    nb_ne_lac = dossiers_by_pair[("NE", "LAC")]["stage1b_5367_equations_pre_sim_review"][
        "cognitive_router_4stage_execution"
    ]["normalized_game_state_bindings"]
    assert nb_ne_lac["rest_differential_days"] == pytest.approx(-0.5, abs=1e-5)
    assert nb_ne_lac["short_week"] == pytest.approx(1.0, abs=1e-5)
    assert nb_ne_lac["time_zone_shift_hours"] == pytest.approx(0.5, abs=1e-5)
    assert nb_ne_lac["is_indoor"] == 1.0

    env_ne_lac_cf = _get_matchup_env_coach_safe("NE", "LAC", week=12, pure_coach_first=True)
    assert env_ne_lac_cf["is_indoor"] is True
    assert float(env_ne_lac_cf["wind_mph"]) == 0.0
    assert float(env_ne_lac_cf["temp_f"]) == 70.0

    ne_lac_ts = json.loads(
        (REPO_ROOT / "data" / "engine" / "ts_overlays" / "s2026_w12" / "NE_LAC_ts_overlay_receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert ne_lac_ts["matchup"] == "NE@LAC"
    assert 0.0 < float(ne_lac_ts["mcpCognitiveRouter"]["jamesSteinShrinkage"]) < 1.0

    nb_lv_cle = dossiers_by_pair[("LV", "CLE")]["stage1b_5367_equations_pre_sim_review"][
        "cognitive_router_4stage_execution"
    ]["normalized_game_state_bindings"]
    assert nb_lv_cle["rest_differential_days"] == pytest.approx(0.5, abs=1e-5)
    assert nb_lv_cle["time_zone_shift_hours"] == pytest.approx(-0.5, abs=1e-5)
    assert nb_lv_cle["is_indoor"] == 0.0

    nb_atl_min = dossiers_by_pair[("ATL", "MIN")]["stage1b_5367_equations_pre_sim_review"][
        "cognitive_router_4stage_execution"
    ]["normalized_game_state_bindings"]
    assert nb_atl_min["away_ol_starters_out"] > 0.0
    assert nb_atl_min["home_ol_starters_out"] > 0.0

    nb_no_cin = dossiers_by_pair[("NO", "CIN")]["stage1b_5367_equations_pre_sim_review"][
        "cognitive_router_4stage_execution"
    ]["normalized_game_state_bindings"]
    assert nb_no_cin["away_ol_starters_out"] > 0.0
    assert nb_no_cin["home_ol_starters_out"] > 0.0

    nb_nyg_ind = dossiers_by_pair[("NYG", "IND")]["stage1b_5367_equations_pre_sim_review"][
        "cognitive_router_4stage_execution"
    ]["normalized_game_state_bindings"]
    assert nb_nyg_ind["home_ol_starters_out"] > 0.0

    # Counterfactual OL starter exclusion override shifts Stage-1B OL bindings and equation_gate output:
    pbp_ftn = _get_2026_team_pbp_ftn_stats()
    base_env = _enrich_env_with_context_packet_and_ol_exclusions(
        dict(_get_matchup_env_coach_safe("NE", "LAC", 12, pure_coach_first=True)),
        "NE",
        "LAC",
        12,
        {"excluded_players": []},
    )
    cf_ol_env = _enrich_env_with_context_packet_and_ol_exclusions(
        dict(_get_matchup_env_coach_safe("NE", "LAC", 12, pure_coach_first=True)),
        "NE",
        "LAC",
        12,
        {
            "excluded_players": [
                {"team": "LAC", "name": "Rashawn Slater", "position": "LT", "status": "out"},
                {"team": "LAC", "name": "Joe Alt", "position": "RT", "status": "out"},
            ]
        },
    )
    ctx_clean = build_dynamic_matchup_situational_context("NE", "LAC", week=12, team_pbp_stats=pbp_ftn, env_cfg=base_env)
    ctx_ol2 = build_dynamic_matchup_situational_context("NE", "LAC", week=12, team_pbp_stats=pbp_ftn, env_cfg=cf_ol_env)
    b_clean = extract_normalized_game_state_bindings(ctx_clean)
    b_ol2 = extract_normalized_game_state_bindings(ctx_ol2)
    assert b_clean["home_ol_starters_out"] == 0.0
    assert b_ol2["home_ol_starters_out"] == pytest.approx(0.5, abs=1e-6)
    assert (
        evaluate_12304_equations_cognitive_router(ctx_ol2)["clamped_log_odds_delta"]
        < evaluate_12304_equations_cognitive_router(ctx_clean)["clamped_log_odds_delta"]
    )

    # --- Item 2: Axis 4 Rain perturbation in audit JSON + end-to-end workflow precip_prob override ---
    audit_doc = json.loads(AUDIT_JSON_OUT_PATH.read_text(encoding="ascii"))
    ax4_rows = audit_doc["six_axis_sensitivity_battery"]["axis4_outdoor_weather_shock"]
    assert len(ax4_rows) == 3
    for r4 in ax4_rows:
        assert r4["calm_env"] == "62F/4mph/Dry"
        assert r4["storm_env"] == "28F/22mph/Rain"
        assert r4["precip_active_calm"] is False
        assert r4["precip_active_storm"] is True
        assert float(r4["precip_prob_storm_pct"]) == 85.0
        assert float(r4["rain_incremental_cpoe_delta"]) == pytest.approx(-0.0180, abs=1e-4)
        assert float(r4["fg_lut_35_58_storm"]) < float(r4["fg_lut_35_58_dry_gale"]) < float(r4["fg_lut_35_58_calm"])
        assert float(r4["projected_total_storm"]) < float(r4["projected_total_dry_gale"]) < float(r4["projected_total_calm"])

    import scripts.ops.preflight_live_roster_injury_gate as gate

    class _FrozenW12Date(date):
        @classmethod
        def today(cls) -> date:
            return date(2026, 11, 29)

    monkeypatch.setattr(gate, "date", _FrozenW12Date)
    monkeypatch.setenv("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")
    wf_rain = execute_connected_game_workflow(
        "NO",
        "CIN",
        week=12,
        n_sims=1000,
        persist_outputs=False,
        overrides={
            "weather": {
                "is_indoor": False,
                "temp_f": 28.0,
                "wind_mph": 22.0,
                "precip_prob": 0.85,
                "humidity_pct": 92.0,
            }
        },
    )
    s2_rain_sum = wf_rain["stage2_jev_spine_and_10k_simulation"]["sovereign_v61_coach_first_summary"]
    assert s2_rain_sum["precip_active"] is True
    assert float(s2_rain_sum["precip_prob_pct"]) == pytest.approx(85.0, abs=1e-4)




