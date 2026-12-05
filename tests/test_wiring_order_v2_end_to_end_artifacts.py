"""
End-to-End & Causal Perturbation Verification Suite for Wave-2 Step w2-s01:
Wiring Order V2, Amendment Squeeze (81 Acceptance Fields), Delivery 22/23 & Night-Vault.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from gse_engine.ingestion.feed_guard import verify_feed_payload
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    _AntitheticPairedRNG,
    allocate_pure_coach_first_players,
    assert_zero_bookmaker_contamination_pre_stage5,
    compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
    evaluate_books_last_and_anchor_parlays,
    simulate_pure_coach_first_matchup,
)
from scripts.ops.build_wiring_order_v2_artifact_ledger import (
    OUT_FEED_REL,
    OUT_JSON_REL,
    OUT_MD_REL,
    SQUEEZE_81_ACCEPTANCE_FIELDS,
    SUNDAY_MNF_11_MATCHUPS,
    resolve_on_disk_field,
)

REQUIRED_RIZZO_16_KEYS = (
    "n_worlds",
    "n_antithetic_pairs",
    "plain_mc_se_margin",
    "antithetic_mc_se_margin",
    "antithetic_cv_mc_se_margin",
    "antithetic_variance_reduction_pct_margin",
    "control_variate_variance_reduction_pct_margin",
    "combined_variance_reduction_pct_margin",
    "plain_mc_se_total",
    "combined_variance_reduction_pct_total",
    "plain_mc_se_win_prob",
    "combined_variance_reduction_pct_win_prob",
    "margin_mean_cv_adjusted",
    "total_mean_cv_adjusted",
    "home_win_prob_cv_adjusted",
    "forbid_delete1_jackknife_on_quantiles",
)


def test_rizzo_antithetic_paired_rng_exact_mirror_identities() -> None:
    base = np.random.default_rng(20261129)
    m_half = 500
    n = 2 * m_half
    arng = _AntitheticPairedRNG(base, m_half)

    u = arng.random(size=n)
    assert np.allclose(u[:m_half] + u[m_half:], 1.0, atol=1e-15)

    z = arng.normal(loc=2.5, scale=1.7, size=n)
    assert np.allclose(0.5 * (z[:m_half] + z[m_half:]), 2.5, atol=1e-15)

    t = arng.standard_t(df=12.0, size=n)
    assert np.allclose(t[:m_half] + t[m_half:], 0.0, atol=1e-15)

    b = arng.integers(0, 2, size=n)
    assert np.array_equal(b[:m_half] + b[m_half:], np.ones(m_half, dtype=b.dtype))

    g = arng.gamma(shape=2.25, scale=4.0, size=n)
    assert float(np.corrcoef(g[:m_half], g[m_half:])[0, 1]) < -0.70
    assert abs(float(np.mean(g)) - 9.0) < 0.15


def test_sovereign_v61_rizzo_cv_primary_outputs_and_causal_wave1_consumption() -> None:
    ten_base = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
    )
    assert_zero_bookmaker_contamination_pre_stage5(ten_base)
    res_base = simulate_pure_coach_first_matchup(ten_base, n_sims=2000, seed=20261125)
    assert_zero_bookmaker_contamination_pre_stage5(res_base["summary"])

    vr_top = res_base["rizzo_variance_reduction"]
    vr_sum = res_base["summary"]["rizzo_variance_reduction_diagnostics"]
    assert vr_top == vr_sum
    for k in REQUIRED_RIZZO_16_KEYS:
        assert k in vr_top, f"Missing Rizzo key {k}"
    assert vr_top["n_worlds"] == 2000
    assert vr_top["n_antithetic_pairs"] == 1000
    assert vr_top["forbid_delete1_jackknife_on_quantiles"] is True
    assert vr_top["finite_sample_unbiased_guaranteed"] is True
    assert float(vr_top["antithetic_cv_mc_se_margin"]) < float(vr_top["plain_mc_se_margin"])
    assert float(vr_top["combined_variance_reduction_pct_margin"]) > 40.0
    assert float(vr_top["combined_variance_reduction_pct_total"]) > 25.0
    assert float(vr_top["combined_variance_reduction_pct_win_prob"]) > 20.0

    # Fix 1.1: Primary simulation outputs MUST equal cross-fitted Rizzo CV-adjusted estimates
    summ = res_base["summary"]
    assert summ["gse_fair_home_spread"] == round(-float(vr_top["margin_mean_cv_adjusted"]), 2)
    assert summ["gse_fair_total"] == round(float(vr_top["total_mean_cv_adjusted"]), 2)
    assert summ["home_win_prob"] == round(float(vr_top["home_win_prob_cv_adjusted"]), 4)
    assert summ["away_win_prob"] == round(1.0 - float(vr_top["home_win_prob_cv_adjusted"]), 4)
    assert "raw_unadjusted_margin_mean" in vr_top
    assert "baker_mchale_analytic_crosscheck" in summ
    assert summ["baker_mchale_analytic_crosscheck"]["zero_bookmaker_verified"] is True

    # Fix 1.2: Perturbing Wave-1 calibration / referee / Michels / QB regime causally changes v61 tensor & sim
    ten_pert = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="NE",
        home_team="LAC",
        week=12,
        referee_crew="Brad Allen",
        questionable_players=[{"name": "Ladd McConkey", "team": "LAC", "position": "WR", "injury": "Shoulder"}],
        wiring_order_v2_override={
            "michels_shrinkage": 0.25,
            "positive_part_stein_factor": 0.95,
            "qb_regime_band_width": 9.8,
            "empirical_still_out_after_1wk_prob": 0.92,
        },
    )
    assert_zero_bookmaker_contamination_pre_stage5(ten_pert)
    assert float(ten_pert["away"]["holistic_epa_shift"]) != float(ten_base["away"]["holistic_epa_shift"])
    assert float(ten_pert["away"]["qb_mixture"]["mixture_talent_sd"]) != float(
        ten_base["away"]["qb_mixture"]["mixture_talent_sd"]
    )
    assert float(ten_pert["away"]["pre_snap_pen_rate"]) != float(ten_base["away"]["pre_snap_pen_rate"])
    res_pert = simulate_pure_coach_first_matchup(ten_pert, n_sims=2000, seed=20261125)
    assert (
        res_pert["summary"]["gse_fair_home_spread"] != summ["gse_fair_home_spread"]
        or res_pert["summary"]["gse_fair_total"] != summ["gse_fair_total"]
    )

    # Fix 1.2: treecomp similarity causally shifts player allocation while keeping exact conservation
    alloc_base = allocate_pure_coach_first_players(ten_base, res_base, seed=20261125)
    target_wr = next(
        nm
        for nm, ps in alloc_base["player_summaries"].items()
        if ps.get("position") == "WR"
        and float(((ps.get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)) > 20.0
    )
    base_wr_mean = float(alloc_base["player_summaries"][target_wr]["projections"]["rec_yds"]["mean"])
    base_wr_std = float(alloc_base["player_summaries"][target_wr]["projections"]["rec_yds"]["std"])
    alloc_tc = allocate_pure_coach_first_players(
        ten_base,
        res_base,
        treecomp_override={
            "c_hat": 5.0,
            "players": {
                target_wr.lower(): {
                    "receiving_yards": {
                        "ess": 45.0,
                        "fragile_low_ess": True,
                        "comp_mean": base_wr_mean + 38.0,
                    }
                }
            },
        },
        seed=20261125,
    )
    for side_c in ("away", "home"):
        assert float(alloc_tc["team_conservation"][side_c]["rec_yds_max_conservation_diff"]) < 1e-6
        assert float(alloc_tc["team_conservation"][side_c]["rush_yds_max_conservation_diff"]) < 1e-6
    assert float(alloc_tc["player_summaries"][target_wr]["projections"]["rec_yds"]["mean"]) > base_wr_mean
    assert float(alloc_tc["player_summaries"][target_wr]["projections"]["rec_yds"]["std"]) > base_wr_std

    # Fix 1.2: Stage-5 calibration override causally vetoes evaluate_books_last_and_anchor_parlays
    s5_pack_veto = evaluate_books_last_and_anchor_parlays(
        res_base,
        alloc_base,
        book_game_lines={"posted_home_spread": -3.5, "posted_total": 41.5},
        book_props=[
            {
                "athlete": target_wr,
                "market": "Total Receiving Yards (incl. overtime)",
                "line": max(15.5, round(base_wr_mean - 12.0, 1)),
                "over_american": -110,
                "under_american": -110,
            }
        ],
        stage5_calibration_override={"walsh_joshi_gate_pass": False},
    )
    assert s5_pack_veto["stage5_pit_conformal_and_copula_gate"]["walsh_joshi_gate_passed"] is False
    for rc in s5_pack_veto["ranked_prop_comparisons"]:
        assert rc["sniper_stage5_eligible"] is False


def test_connected_workflow_causal_presim_two_sided_ml_and_single_sided_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import scripts.ops.preflight_live_roster_injury_gate as gate

    class _FrozenW12Date(date):
        @classmethod
        def today(cls) -> date:
            return date(2026, 11, 29)

    monkeypatch.setattr(gate, "date", _FrozenW12Date)
    monkeypatch.setenv("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")
    from scripts.ops.gse_connected_game_workflow import (
        execute_connected_game_workflow,
        run_stage2_jev_spine_and_10k_world_simulation,
        run_stage3_and_4_conserved_post_sim_projections,
        run_stage5_360_conjunction_gate,
    )

    base_bundle = execute_connected_game_workflow("NE", "LAC", 12, n_sims=200, persist_outputs=False)

    # 1. Pre-sim override causally changes Stage 1A, Stage 1B, Stage 2 (0 bookmaker leakage)
    presim_pert = execute_connected_game_workflow(
        "NE",
        "LAC",
        12,
        n_sims=200,
        persist_outputs=False,
        overrides={
            "referee_crew": "Brad Allen",
            "wov2_presim_override": {
                "michels_shrinkage": 0.25,
                "positive_part_stein_factor": 0.96,
                "qb_regime_band_width": 9.5,
            },
        },
    )
    assert (
        presim_pert["stage1b_5367_equations_pre_sim_review"]["cognitive_router_4stage_execution"][
            "stage_d_unclamped_log_odds_delta"
        ]
        != base_bundle["stage1b_5367_equations_pre_sim_review"]["cognitive_router_4stage_execution"][
            "stage_d_unclamped_log_odds_delta"
        ]
    )
    assert (
        presim_pert["stage2_jev_spine_and_10k_simulation"]["sovereign_v61_coach_first_summary"][
            "gse_fair_home_spread"
        ]
        != base_bundle["stage2_jev_spine_and_10k_simulation"]["sovereign_v61_coach_first_summary"][
            "gse_fair_home_spread"
        ]
    )

    # 2. Book line move leaves Stages 2/3/4 at 0.0 diff while Stage-5 uses real two-sided ML devig (NOT spread erf!)
    ml_shift_bundle = execute_connected_game_workflow(
        "NE",
        "LAC",
        12,
        n_sims=200,
        persist_outputs=False,
        overrides={
            "book_lines": {
                "posted_home_spread": -1.5,
                "away_ml_odds": 240,
                "home_ml_odds": -300,
            }
        },
    )
    assert (
        ml_shift_bundle["stage2_jev_spine_and_10k_simulation"]["sovereign_v61_coach_first_summary"][
            "gse_fair_home_spread"
        ]
        == base_bundle["stage2_jev_spine_and_10k_simulation"]["sovereign_v61_coach_first_summary"][
            "gse_fair_home_spread"
        ]
    )
    s5_l26 = ml_shift_bundle["stage5_360_conjunction_gate"][
        "wiring_order_v2_stage5_market_and_calibration_gate"
    ]["l26_market_last_policy"]
    spread_erf_fake = 0.5 * (1.0 + math.erf((1.5 / 13.45) / math.sqrt(2.0)))
    assert s5_l26["ml_pricing_status"] == "TWO_SIDED_CLASS_B_DEVIG_VERIFIED"
    assert abs(float(s5_l26["devig_market_home_win_prob"]) - spread_erf_fake) > 0.15

    # 3 & 4. Direct Stage-5 conjunction gate checks on identical zero-bookmaker Stage 0..4 world vectors:
    #    - Missing / single-sided ML fails closed with UNPRICEABLE_SINGLE_SIDED and publishAllowed == False
    #    - Walsh-Joshi gate failure blocks all Stage-5 approvals
    s0_f = base_bundle["stage0_roster_and_board_allowlist"]
    s1a_f = base_bundle["stage1a_coaching_mind_and_schemes"]
    s1b_f = base_bundle["stage1b_5367_equations_pre_sim_review"]
    s2_f, sim_a_f, sim_b_f = run_stage2_jev_spine_and_10k_world_simulation(
        s0_f, s1a_f, s1b_f, n_sims=200
    )
    s34_f = run_stage3_and_4_conserved_post_sim_projections(s0_f, s2_f, sim_a_f, sim_b_f)
    board_rel_ne_lac = "data/engine/week12_ne_lac_dk_full_board_2026_11_25.json"

    s5_single = run_stage5_360_conjunction_gate(
        s0_f,
        s1a_f,
        s1b_f,
        s2_f,
        dict(s34_f),
        sim_a_f,
        board_rel_path=board_rel_ne_lac,
        book_lines_override={"away_ml_odds": None},
    )
    assert (
        s5_single["wiring_order_v2_stage5_market_and_calibration_gate"]["executable_stage5_gates"][
            "ml_pricing_status"
        ]
        == "UNPRICEABLE_SINGLE_SIDED"
    )
    ml_rows = [g for g in s5_single["game_line_evaluations"] if g["market"] == "Moneyline"]
    assert len(ml_rows) == 2
    for mr in ml_rows:
        assert mr["pricing_status"] == "UNPRICEABLE_SINGLE_SIDED"
        assert mr["publishAllowed"] is False
        assert mr["decision"] == "PASS"

    s5_wj = run_stage5_360_conjunction_gate(
        s0_f,
        s1a_f,
        s1b_f,
        s2_f,
        dict(s34_f),
        sim_a_f,
        board_rel_path=board_rel_ne_lac,
        book_lines_override={"_wov2_stage5_override": {"walsh_joshi_gate_pass": False}},
    )
    assert s5_wj["publishAllowed"] is False
    assert all(g["publishAllowed"] is False for g in s5_wj["game_line_evaluations"])
    assert all(p["publishAllowed"] is False for p in s5_wj["core_prop_evaluations"])


def test_all_16_week12_context_packets_and_two_way_probability_conservation_on_slate_board() -> None:
    cp_files = sorted((REPO_ROOT / "data" / "context_packets").glob("2026_12_*.json"))
    assert len(cp_files) == 16, f"Expected 16 Week-12 context packets, found {len(cp_files)}"

    for cp_path in cp_files:
        pkt = json.loads(cp_path.read_text(encoding="utf-8"))
        assert str(pkt.get("as_of") or "") < str(pkt.get("kickoff_utc") or ""), f"Temporal leak in {cp_path.name}"
        layers = pkt.get("layers") or {}
        assert len(layers) == 26, f"Expected 26 layers in {cp_path.name}"

        l06 = (layers.get("L06_venue_surface_and_weather") or {}).get("signals") or {}
        l07 = (layers.get("L07_officials_and_referee_crew") or {}).get("signals") or {}
        l08 = (layers.get("L08_rest_travel_and_circadian") or {}).get("signals") or {}
        l26 = layers.get("L26_market_microstructure_and_line_freeze") or {}

        assert l06.get("attendance_data") == "honest_empty: game-level attendance data absent"
        assert l08.get("player_sleep_data") == "honest_empty: no player-level sleep source"
        assert l07.get("referee_assignment_status") == "POSTED_LIVE", f"Expected POSTED_LIVE referee in {cp_path.name}"
        assert l07.get("referee_crew") and "unassigned" not in str(l07.get("referee_crew")).lower()
        assert isinstance(l07.get("referee_crew_tendency"), dict)
        assert float(l26.get("weight", 0.05)) <= 0.08

    from intelligence.context.context_packet_builder import build_context_packet

    pkt_w13_unposted = build_context_packet("2026_13_KC_LA", as_of_utc="2026-11-29T12:00:00Z", persist=False)
    l07_w13 = pkt_w13_unposted["layers"]["L07_officials_and_referee_crew"]["signals"]
    assert l07_w13["referee_assignment_status"] == "HONEST_EMPTY_UNPOSTED_PREGAME"
    assert l07_w13["referee_crew"] == "referee: unassigned at build time"

    board_path = REPO_ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-2026-11-29.json"
    assert board_path.is_file()
    board = json.loads(board_path.read_text(encoding="utf-8"))
    games = board.get("games") or []
    assert len(games) == 16
    assert "cap0.08" in str(board.get("update_architecture") or "")

    # Fix 6: Two-way home + away posteriors and priors MUST sum to 1.0 across all 16 games
    for g in games:
        cands = (g.get("ranked_board") or {}).get("candidates") or []
        dir_cands = [c for c in cands if c.get("has_directional_claim") is True]
        assert len(dir_cands) >= 2, f"Expected SPREAD + MONEYLINE directional candidates in {g.get('game_id')}"
        for c in dir_cands:
            post_sum = float(c["posterior_home"]) + float(c["posterior_away"])
            prior_sum = float(c["prior_home"]) + float(c["prior_away"])
            assert abs(post_sum - 1.0) < 1e-6, f"Two-way posterior sum={post_sum} != 1.0 in {g.get('game_id')} {c.get('play')}"
            assert abs(prior_sum - 1.0) < 1e-6, f"Two-way prior sum={prior_sum} != 1.0 in {g.get('game_id')} {c.get('play')}"


def test_all_11_sunday_mnf_dossiers_sniper_card_and_presim_layer10_gate() -> None:
    conf_pct_re = re.compile(r"\b\d+(?:\.\d+)?%")
    for aw, hm in SUNDAY_MNF_11_MATCHUPS:
        rel_p = f"data/engine/connected_workflow_dossier_{aw.lower()}_{hm.lower()}_week12.json"
        d_path = REPO_ROOT / rel_p
        assert d_path.is_file(), f"Missing dossier {rel_p}"
        doc = json.loads(d_path.read_text(encoding="utf-8"))

        s1a = doc["stage1a_coaching_mind_and_schemes"]
        s1b = doc["stage1b_5367_equations_pre_sim_review"]
        s2 = doc["stage2_jev_spine_and_10k_simulation"]
        s34 = doc["stage3_4_conserved_post_sim_projections"]
        s5 = doc["stage5_360_conjunction_gate"]

        presim_1a = s1a.get("wiring_order_v2_presim_intelligence")
        assert isinstance(presim_1a, dict) and presim_1a.get("zero_bookmaker_verified") is True
        assert_zero_bookmaker_contamination_pre_stage5(presim_1a)
        assert "wov2_presim_coaching_modifiers" in s1a["team_coaching_mind_profiles"][aw]
        assert "wov2_presim_coaching_modifiers" in s1a["team_coaching_mind_profiles"][hm]
        assert "wov2_5track_router_scale" in s1b["cognitive_router_4stage_execution"]
        assert isinstance(s1b.get("wiring_order_v2_learned_weights_and_treecomp"), dict)

        rv = s2.get("rizzo_variance_reduction_diagnostics")
        assert isinstance(rv, dict), f"Missing rizzo_variance_reduction_diagnostics in {rel_p}"
        for k in REQUIRED_RIZZO_16_KEYS:
            assert k in rv, f"Missing {k} in {rel_p}"
        assert int(rv["n_worlds"]) == 10000
        assert int(rv["n_antithetic_pairs"]) == 5000
        assert rv["forbid_delete1_jackknife_on_quantiles"] is True
        assert float(rv["antithetic_cv_mc_se_margin"]) < float(rv["plain_mc_se_margin"])
        assert float(rv["combined_variance_reduction_pct_margin"]) > 35.0
        assert float(rv["combined_variance_reduction_pct_total"]) > 25.0
        assert float(rv["combined_variance_reduction_pct_win_prob"]) > 15.0

        v61_sum = s2["sovereign_v61_coach_first_summary"]
        assert v61_sum["gse_fair_home_spread"] == round(-float(rv["margin_mean_cv_adjusted"]), 2)
        assert v61_sum["gse_fair_total"] == round(float(rv["total_mean_cv_adjusted"]), 2)
        assert v61_sum["home_win_prob"] == round(float(rv["home_win_prob_cv_adjusted"]), 4)
        assert "wiring_order_v2_tensor_coupling" in (s2.get("v61_tensor_coach_first") or {})

        bm = s2.get("baker_mchale_exact_score_crosscheck")
        assert isinstance(bm, dict) and bm.get("zero_bookmaker_verified") is True
        assert_zero_bookmaker_contamination_pre_stage5(bm)
        assert float(bm["kl_sim_vs_analytic_nats"]) >= 0.0

        ath_proj = s34.get("athlete_post_sim_projections") or {}
        assert s34.get("pbp_conservation_verified") is True
        assert len(ath_proj) >= 25, f"Expected >=25 conserved board athletes in {rel_p}, got {len(ath_proj)}"
        if (aw, hm) == ("NYJ", "MIA"):
            assert any("geno smith" in str(k).lower() for k in ath_proj.keys())
        if (aw, hm) == ("SEA", "SF"):
            assert any("mike evans" in str(k).lower() for k in ath_proj.keys())
            assert not any("brock purdy" in str(k).lower() for k in ath_proj.keys())

        s5_gate = s5.get("wiring_order_v2_stage5_market_and_calibration_gate")
        assert isinstance(s5_gate, dict)
        l26_pol = s5_gate["l26_market_last_policy"]
        assert l26_pol["ml_pricing_status"] == "TWO_SIDED_CLASS_B_DEVIG_VERIFIED"
        assert float(l26_pol["applied_market_weight"]) <= 0.08
        assert float(s5_gate["baker_mchale_market_divergence"]["kl_vs_market_nats"]) >= 0.0
        pit_blk = s5_gate["diebold_pit_conformal_and_walsh_joshi_gate"]
        assert pit_blk.get("walsh_joshi_promotion_and_occupancy_gate") is not None
        assert pit_blk.get("vakyr_template_calibration_package") is not None
        assert pit_blk.get("interval_vs_price") is not None
        assert s5_gate["nelsen_copula_and_sgp_bca_gate"].get("nelsen_tau_inversion_and_tail_dependence") is not None
        assert s5_gate["bergman_newell_dfs_and_parikh_counts_summary"].get("mmip_max_payout_lineup") is not None

        for pe in (s5.get("core_prop_evaluations") or [])[:40]:
            c_badge = str(pe.get("confidence_score") or "")
            if c_badge:
                assert not conf_pct_re.search(c_badge), f"Percent badge {c_badge} found in {rel_p}"

    # Fix 3: Sniper card per-game Wiring Order V2 gates (zero hardcoded single-game stub)
    sniper_src = (REPO_ROOT / "scripts" / "ops" / "build_week12_sunday_sniper_card.py").read_text(encoding="utf-8")
    assert "sim_home_win_prob=0.55" not in sniper_src
    assert "market_home_win_prob_devig=0.52" not in sniper_src

    sniper_path = REPO_ROOT / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json"
    assert sniper_path.is_file()
    sniper_doc = json.loads(sniper_path.read_text(encoding="utf-8"))
    wov2_card = sniper_doc.get("wiring_order_v2_calibration_and_squeeze_receipt")
    assert isinstance(wov2_card, dict)
    assert wov2_card["games_gated_before_selection"] == 11
    assert len(wov2_card["per_game_executable_gates"]) == 11
    assert float(wov2_card["l26_market_last_weight_cap"]) <= 0.08
    assert len(wov2_card.get("rizzo_10k_variance_reduction_by_matchup") or {}) == 11
    for g_ev in sniper_doc.get("games") or []:
        assert "wiring_order_v2_game_gate" in g_ev
        assert g_ev["wiring_order_v2_game_gate"]["matchup"].replace(" ", "") == g_ev["matchup"].replace(" ", "")

    # Counterfactual Sniper gate check: tripping Walsh-Joshi gate vetoes all candidate approvals
    from scripts.ops.build_week12_sunday_sniper_card import (
        FALLBACK_W12_SUNDAY_GAMES,
        build_week12_sunday_sniper_card,
    )

    cf_games = [{**json.loads(json.dumps(g)), "_wov2_stage5_override": {"walsh_joshi_gate_pass": False}} for g in FALLBACK_W12_SUNDAY_GAMES]
    cf_card = build_week12_sunday_sniper_card(fetch_live=False, persist_outputs=False, games_override=cf_games)
    assert len(cf_card["sniper_card"]) == 0
    assert all(g["approved_selection"] == "PASS" for g in cf_card["games"])

    # Fix 4.1: Layer-10 pre-sim gate runs 0 sims with zero hardcoded 0.58/0.53 dummy probs
    presim_src = (REPO_ROOT / "scripts" / "ops" / "verify_and_wire_all_layers_before_sim.py").read_text(encoding="utf-8")
    assert "sim_home_win_prob=0.58" not in presim_src
    from scripts.ops.verify_and_wire_all_layers_before_sim import (
        verify_layer_10_wiring_order_v2_and_delivery22_23_presim_gate,
    )

    l10 = verify_layer_10_wiring_order_v2_and_delivery22_23_presim_gate()
    assert l10["verified"] is True
    assert l10["simulations_executed"] == 0
    assert l10["presim_swap_symmetry_verified"] is True
    assert l10["v61_tensor_causal_coupling_verified"] is True
    assert l10["single_sided_ml_fail_closed_verified"] is True


def test_master_per_item_artifact_ledger_81_squeeze_fields_and_trainer_feed() -> None:
    ledger_builder_src = (REPO_ROOT / "scripts" / "ops" / "build_wiring_order_v2_artifact_ledger.py").read_text(
        encoding="utf-8"
    )
    assert "first_k = next(" not in ledger_builder_src, "Silent fallback key-rewrite hack must not exist"
    ok_bogus, val_bogus = resolve_on_disk_field(
        REPO_ROOT,
        "data/datasets/delivery22_2026_11_29/referee_crew_tendencies_2018_2026.json",
        "nonexistent_bogus_field_xyz",
    )
    assert ok_bogus is False and val_bogus is None

    ledger_json_path = REPO_ROOT / OUT_JSON_REL
    ledger_md_path = REPO_ROOT / OUT_MD_REL
    feed_path = REPO_ROOT / OUT_FEED_REL

    assert ledger_json_path.is_file()
    assert ledger_md_path.is_file()
    assert feed_path.is_file()

    for pth in (ledger_json_path, ledger_md_path, feed_path):
        raw_txt = pth.read_text(encoding="utf-8")
        assert all(ord(ch) <= 127 for ch in raw_txt), f"Non-ASCII byte in {pth.name}"
        assert "/" + "home/" not in raw_txt, f"Hardcoded host path leaked in {pth.name}"

    ledger = json.loads(ledger_json_path.read_text(encoding="utf-8"))
    counts = ledger["summary_counts"]
    assert counts["not_wired_count"] == 0
    assert counts["wired_count"] == counts["total_items_verified"]
    assert counts["total_items_verified"] >= 140
    assert counts["squeeze_81_acceptance_fields_verified"] == 81
    assert counts["sunday_mnf_dossiers_verified"] == 11

    items: list[dict[str, Any]] = ledger["items"]
    required_row_keys = (
        "item_id",
        "title",
        "weekly_cycle_layer",
        "artifact_path",
        "exact_field",
        "live_value_sample",
        "learned_weight_or_calibration_stat",
        "refit_cadence",
        "status",
    )
    for row in items:
        for rk in required_row_keys:
            assert rk in row and row[rk] is not None, f"Missing {rk} in {row}"
        assert row["status"] == "WIRED", f"Row not WIRED: {row}"
        ok, val = resolve_on_disk_field(REPO_ROOT, row["artifact_path"], row["exact_field"])
        assert ok and val is not None, (
            f"On-disk resolution failed for {row['item_id']}: {row['artifact_path']} :: {row['exact_field']}"
        )

    sq_map = ledger["squeeze_81_acceptance_fields_map"]
    for fld in SQUEEZE_81_ACCEPTANCE_FIELDS:
        assert fld in sq_map, f"Missing Squeeze acceptance field `{fld}` in ledger"
        assert sq_map[fld]["status"] == "WIRED"

    cit = ledger["citation_hygiene_enforcement"]
    assert cit["zero_false_read_citations_verified"] is True
    unacq_joined = " ".join(cit["unacquired_open_needed_books_never_cited_as_read"])
    for author_tok in ("Wong", "Peta", "Winston"):
        assert author_tok in unacq_joined

    lines = [ln for ln in feed_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 3
    for ln in lines:
        verdict = verify_feed_payload(ln.encode("utf-8"), "json")
        assert verdict.ok is True, f"Feed guard rejected JSONL line: {verdict.reason}"
        obj = json.loads(ln)
        assert obj["schema"] == "gse-mind-feed-v2"
        if "pit_chi2_p_value" in obj:
            assert isinstance(obj["pit_chi2_p_value"], float)
            assert 0.0 <= float(obj["pit_chi2_p_value"]) <= 1.0


def test_week12_sunday_360_full_props_parlays_t90_inactives_and_live_qbs() -> None:
    import inspect
    from scripts.ops.build_week12_360_props_and_parlays import _resolve_athlete_projection_stats
    from scripts.ops.run_pregame_consistency_gate import inv_06_unified_5layer_stack_evaluation

    # 1. Prove zero book_line leakage into _resolve_athlete_projection_stats & zero _ensure_distinct_sim_mean hack
    b360_src = (REPO_ROOT / "scripts" / "ops" / "build_week12_360_props_and_parlays.py").read_text(encoding="utf-8")
    assert "_ensure_distinct_sim_mean" not in b360_src
    sig_params = list(inspect.signature(_resolve_athlete_projection_stats).parameters.keys())
    assert "book_line" not in sig_params, f"book_line leaked into _resolve_athlete_projection_stats: {sig_params}"

    # 2. Prove live_dk_odds_and_props_latest.json has ISO-8601 fetched_at_utc and zero synthetic "-110" prop strings
    live_dk = json.loads((REPO_ROOT / "data" / "engine" / "live_dk_odds_and_props_latest.json").read_text(encoding="utf-8"))
    assert isinstance(live_dk.get("fetched_at_utc"), str) and live_dk["fetched_at_utc"].endswith("Z")
    assert all(
        not (p.get("over_odds") == "-110" and p.get("under_odds") == "-110")
        for ev in (live_dk.get("events") or [])
        for p in (ev.get("props") or [])
    ), "Synthetic -110/-110 ESPN prop odds found in live_dk_odds_and_props_latest.json!"

    pin_path = REPO_ROOT / "data" / "engine" / "week12_sunday_pinnacle_360_pricecheck_2026_11_29.json"
    assert pin_path.is_file(), "Missing live Pinnacle Arcadia 360 pricecheck artifact"
    pin_doc = json.loads(pin_path.read_text(encoding="utf-8"))
    assert int(pin_doc.get("total_two_sided_player_props") or 0) >= 200

    full_360_path = REPO_ROOT / "data" / "engine" / "week12_sunday_360_full_props_and_parlays_2026_11_29.json"
    sniper_path = REPO_ROOT / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json"
    pack_path = REPO_ROOT / "data" / "engine" / "week12_sunday_pack_2026_11_29.json"
    cards11_path = REPO_ROOT / "data" / "engine" / "week12_sunday_pregame_cards_11games_2026_11_29.json"
    pkg_md_path = (
        REPO_ROOT
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-29"
        / "WEEK12-SUNDAY-MNF-11GAME-PREGAME-PACKAGE-2026-11-29.md"
    )
    props_md_path = (
        REPO_ROOT
        / "docs"
        / "props"
        / "research"
        / "2026-11-29"
        / "WEEK12-SUNDAY-MNF-360-FULL-PROPS-AND-PARLAYS-BOARD-2026-11-29.md"
    )

    for p in (full_360_path, sniper_path, pack_path, cards11_path, pkg_md_path, props_md_path):
        assert p.is_file(), f"Missing required 360 artifact: {p}"
        assert all(b < 128 for b in p.read_bytes()), f"Non-ASCII byte in {p.name}"

    b360 = json.loads(full_360_path.read_text(encoding="utf-8"))
    sniper = json.loads(sniper_path.read_text(encoding="utf-8"))
    pack = json.loads(pack_path.read_text(encoding="utf-8"))

    assert b360["games_count"] == 11
    assert int(b360["total_evaluated_market_rows"]) > 1500
    assert int(b360["total_two_sided_class_b_rows"]) >= 200
    assert int(b360["per_game_sgp_count"]) >= 22
    assert int(b360["cross_game_parlay_count"]) >= 3
    assert int(b360["verified_unique_starting_qbs_count"]) == 22
    qbs_by_tm = b360["verified_starting_qbs_by_team"]
    assert qbs_by_tm["ARI"] == "Josh Johnson"
    assert qbs_by_tm["BAL"] == "Jacoby Brissett"
    assert qbs_by_tm["CLE"] == "Deshaun Watson"
    assert len(set(qbs_by_tm.values())) == 22

    # Verify Sniper card plays are strictly on upcoming games with real two-sided quotes & distinct p_coach_sim
    sniper_items = sniper.get("sniper_card") or []
    assert 1 <= len(sniper_items) <= 5
    upcoming_5 = {"NE@LAC", "WAS@ARI", "SEA@SF", "LV@CLE", "CAR@TB"}
    for sp_it in sniper_items:
        assert sp_it["matchup"] in upcoming_5, f"Started game leaked onto sniper_card: {sp_it}"
        assert sp_it.get("american_odds") is not None and sp_it.get("opp_american_odds") is not None
        assert sp_it.get("p_coach_sim") is not None and sp_it.get("p_situational_raw") is not None
        assert abs(float(sp_it["p_coach_sim"]) - float(sp_it["p_situational_raw"])) > 1e-6

    # Verify inv_06 fails closed (blocking=True) when opp_american_odds is missing or p_coach_sim == p_situational_raw
    bad_card = {
        "sniper_card": [
            {
                **dict(sniper_items[0]),
                "opp_american_odds": None,
            }
        ],
        "games": sniper.get("games") or [],
    }
    bad_r6 = inv_06_unified_5layer_stack_evaluation(bad_card, {}, "pre_slate", 5.0)
    assert bad_r6["passed"] is False and bad_r6["blocking"] is True

    assert "full_360_props_summary" in sniper
    assert "full_360_props_by_game" in pack
    assert len(pack.get("per_game_sgp_constructions") or []) >= 22
    assert len(pack.get("cross_game_parlay_constructions") or []) >= 3
    for xp in pack["cross_game_parlay_constructions"]:
        assert xp.get("quote_status") == "LIVE_PINNACLE_TWO_SIDED"
        for lg in xp["legs"]:
            assert lg["matchup"] in upcoming_5
            assert lg.get("quote_status") == "LIVE_PINNACLE_TWO_SIDED"

    req_suites = (
        "quarters_and_halves",
        "qb_props",
        "rushing_and_receiving",
        "td_scorers",
        "kicking",
        "defense_and_idp",
        "sgp_and_parlay_constructions",
    )
    unpriced_line_only_seen = 0
    pinnacle_two_sided_seen = 0
    for aw, hm in SUNDAY_MNF_11_MATCHUPS:
        mk = f"{aw}@{hm}"
        assert mk in b360["games"]
        g3 = b360["games"][mk]
        for s_nm in req_suites:
            assert s_nm in g3["suites"] and len(g3["suites"][s_nm]) >= 2, f"Empty suite {s_nm} in {mk}"
        for s_nm in req_suites[:6]:
            for r in g3["suites"][s_nm]:
                if r["pricing_class"] == "UNPRICED_LINE_ONLY":
                    unpriced_line_only_seen += 1
                    assert r["over_odds"] is None and r["under_odds"] is None
                    assert r["publishAllowed"] is False
                    assert r["stage5_decision"] == "PASS_UNPRICED_MARKET"
                elif r["pricing_class"] == "TWO_SIDED_CLASS_B_DEVIG":
                    pinnacle_two_sided_seen += 1
                    assert mk in upcoming_5, f"Started game {mk} should not have fake two-sided prop odds: {r}"
                    assert r["over_odds"] is not None and r["under_odds"] is not None
                assert re.fullmatch(r"\d{2}/100", str(r["conviction"]))
                assert float(r["pit_calibrated_prob"]) <= 0.780 + 1e-6

        indiv_md = (
            REPO_ROOT
            / "docs"
            / "predictions"
            / "research"
            / "2026-11-29"
            / f"WEEK12-SUNDAY-{aw}-AT-{hm}-DOSSIER-2026-11-29.md"
        )
        assert indiv_md.is_file(), f"Missing individual dossier {indiv_md.name}"
        assert all(b < 128 for b in indiv_md.read_bytes()), f"Non-ASCII byte in {indiv_md.name}"

    assert unpriced_line_only_seen >= 800
    assert pinnacle_two_sided_seen >= 200

    pkg_text = pkg_md_path.read_text(encoding="utf-8")
    assert "+0.0` / `42.0`" not in pkg_text
    for expected_line_tok in ("CIN -9.5", "48.5", "MIN -6.5", "JAX -13.5", "HOU -6.5", "CLE -6.0", "TB -3.0"):
        assert expected_line_tok in pkg_text, f"Missing live line token {expected_line_tok} in {pkg_md_path.name}"

    # Verify official 10:30 AM CT Sunday inactive Tee Higgins (CIN WR - Out) is NEVER active anywhere
    for check_p in (full_360_path, pack_path, pkg_md_path, props_md_path):
        assert "tee higgins" not in check_p.read_text(encoding="utf-8").lower(), (
            f"T-90 inactive Tee Higgins leaked into {check_p.name}!"
        )

