#!/usr/bin/env python3
"""
Verification suite for Worker `w1-s02` (`continuous-corpus-ingestion-and-wiring-loop`):
  - Wiring Order (2026-11-28) Items 1-6
  - Wiring Order V2 (2026-11-29) Standing Rules 1-4 & Items E, J, K
  - Wiring Order V2 Squeeze Amendment (2026-11-29) Items N, V, W, X, Y, AD, AE, AF
  - Delivery 21-22 Supplements (Good-Turing diagnostic-only Overclaim #2, Xu et al. Sec. 5.3
    video spotting inflation audit, Kvam-Sokol Overclaim #5 re-estimation with N, SAGE Ch. 2 FOC).
"""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_reasoning_first_bayesian_update_and_market_last_cap() -> None:
    from intelligence.reasoning import bayes
    from intelligence.reasoning.signals import MarketPrior, ReasoningPrior, Signal

    # Docstring must state Reasoning-First doctrine, not market-first headline prior
    doc_low = (bayes.__doc__ or "").lower()
    assert "reasoningprior" in doc_low
    assert "last" in doc_low

    rp = ReasoningPrior(
        hypothesis="KC@BUF home win",
        prior=0.58,
        source="reasoning_engine:epa_facets+ol+special_teams_trio",
    )
    sigs = [
        Signal(
            domain="on_field",
            metric="ngs_separation_elite",
            subject="Khalil Shakir (BUF)",
            direction="supports",
            hypothesis="KC@BUF home win",
            likelihood_ratio=1.18,
            verification="MEASURED",
            source="data/nflverse/ngs_receiving_2025_2026_w1_w10.parquet",
            layer_tag="L22",
            weight_provenance="walk_forward_5fold_1se",
        ),
        Signal(
            domain="on_field",
            metric="vision_receiver_separation_mean_yd",
            subject="Shadow Vision",
            direction="neutral",
            hypothesis="KC@BUF home win",
            likelihood_ratio=1.0,
            verification="MEASURED",
            source="intelligence/vision/data/sep_with_soe_pre_week6_2026.parquet",
            layer_tag="SHADOW",
            promotion_status="SHADOW_UNPROMOTED",
        ),
        Signal(
            domain="market",
            metric="book_spread_dispersion",
            subject="KC@BUF",
            direction="supports",
            hypothesis="KC@BUF home win",
            likelihood_ratio=1.09,
            verification="MEASURED",
            source="scoreboard.json",
            layer_tag="L26",
        ),
    ]

    res = bayes.reasoning_first_update(
        reasoning_prior=rp,
        signals=sigs,
        market_price_prob=0.52,
        market_weight=0.05,
        market_weight_cap=0.08,
        market_source="espn-inline de-vig",
    )
    assert res.prior == 0.58
    assert res.pre_market_posterior is not None and res.pre_market_posterior > 0.58
    assert res.posterior != 0.52
    assert res.market_weight_applied <= 0.08
    assert res.steps[-1].metric == "L26_market_price_check_last"
    assert res.kl_vs_market_nats is not None and res.kl_vs_market_nats > 0.0
    assert res.conformal_band_90 is not None and len(res.conformal_band_90) == 2
    assert res.conformal_band_90[0] < res.posterior < res.conformal_band_90[1]
    assert any("SHADOW_UNPROMOTED" in str(u.get("reason", "")) for u in res.unapplied)
    assert res.edge_status == "signal_backed_reasoning_first"

    # Hard ceiling > 0.08 must raise ValueError
    with pytest.raises(ValueError):
        bayes.reasoning_first_update(rp, sigs, market_price_prob=0.52, market_weight=0.10, market_weight_cap=0.10)

    # Zero-signal neutral candidate must carry explicit "no signal edge - market only"
    neutral_rp = ReasoningPrior(
        hypothesis="TOTAL",
        prior=0.50,
        source="neutral_coinflip:total_midpoint",
    )
    res_zero = bayes.reasoning_first_update(neutral_rp, [], market_price_prob=0.50, market_weight=0.05)
    assert res_zero.edge_status == "no signal edge - market only"

    # Legacy update / correlated_update compatibility
    mp = MarketPrior(hypothesis="KC@BUF home win", prior=0.54, source="test")
    leg = bayes.correlated_update(mp, sigs[:1])
    assert leg.posterior > 0.54


def test_signals_zero_frozen_lrs_and_all_six_loaders_wired() -> None:
    from intelligence.reasoning import signals as sig_mod

    sig_src = (REPO_ROOT / "intelligence" / "reasoning" / "signals.py").read_text(encoding="utf-8")
    analyst_src = (REPO_ROOT / "intelligence" / "reasoning" / "analyst.py").read_text(encoding="utf-8")

    # Zero hardcoded 1.06..1.16 likelihood_ratio literals in signals.py and no LR_BY_METRIC in analyst.py
    assert not re.search(r"likelihood_ratio\s*=\s*1\.(05|06|07|08|09|10|12|14|16)\b", sig_src)
    assert "LR_BY_METRIC" not in analyst_src

    weights, prov = sig_mod.load_learned_signal_weights()
    assert len(weights) >= 15
    assert "walk_forward" in prov or "wiring_order_v2_learned_weights" in prov

    # 1. NGS 2026 parquet loader + standing 2026 roster overrides
    nyj_summary = sig_mod.get_team_ngs_2026_summary("NYJ", before_week=12)
    assert nyj_summary.get("primary_qb") == "Geno Smith"
    ngs_sigs = sig_mod.signals_from_ngs_2026(hypotheses={"CIN": "NO@CIN home win", "SF": "SEA@SF home win"}, before_week=12)
    assert len(ngs_sigs) >= 1
    assert all(s.layer_tag in ("L21", "L22") and s.weight_provenance for s in ngs_sigs)

    # 2. Official practice DNP parquet loader (L09)
    dnp_sigs = sig_mod.signals_from_firecrawl_injuries(hypotheses={"SF": "SEA@SF home win", "BUF": "KC@BUF home win"}, season=2026, week=12)
    assert all(s.layer_tag == "L09" for s in dnp_sigs)

    # 3. ESPN 2026-11-25 injury digest loader (L09)
    espn_sigs = sig_mod.signals_from_injuries(
        REPO_ROOT / "data" / "engine" / "espn_nfl_injuries_2026-11-25.json",
        {"SF": "SEA@SF home win", "DET": "CHI@DET home win", "BAL": "BAL@HOU away win"},
        week=12,
    )
    assert len(espn_sigs) >= 1
    assert all(s.layer_tag == "L09" for s in espn_sigs)

    # 4. Cognitive digest + coach emotional deflection probe (L11/L17, deduplicated per team/type)
    cog_sigs = sig_mod.signals_from_cognitive_digest(
        hypotheses={"CIN": "NO@CIN home win", "PHI": "PHI@DAL away win"},
        transcripts_by_team={
            "PHI": "We have to look at the film and execute better across all three phases, he is day-to-day working through something."
        },
    )
    assert any(s.metric == "coach_emotional_deflection" and s.layer_tag == "L17" for s in cog_sigs)
    cin_presser = [s for s in cog_sigs if s.metric == "presser_sentiment" and "CIN" in s.subject]
    assert len(cin_presser) <= 1

    # 5. Action Network strictly tagged L26
    an_files = sorted((REPO_ROOT / "docs" / "data-sources" / "research").glob("2026-*/action-network/scoreboard_*.json"))
    if an_files:
        raw_an = json.loads(an_files[-1].read_text(encoding="utf-8"))
        first_g = (raw_an.get("games") or [{}])[0]
        tms = first_g.get("teams") or []
        if len(tms) >= 2:
            m_key = f"{sig_mod._norm_team(tms[0].get('abbr', ''))}@{sig_mod._norm_team(tms[1].get('abbr', ''))}"
            an_sigs = sig_mod.signals_from_action_network(an_files[-1], {m_key: f"{m_key} home win"})
            assert all(s.domain == "market" and s.layer_tag == "L26" for s in an_sigs)

    # 6. Nemotron vision BH FDR audit -> SHADOW_UNPROMOTED
    fdr = sig_mod.audit_nemotron_vision_fdr()
    assert fdr["passes_bh_fdr_gate"] is False
    assert fdr["promotion_status"] == "SHADOW_UNPROMOTED"
    vis_sigs = sig_mod.signals_from_nemotron_vision()
    assert len(vis_sigs) >= 1
    assert all(s.promotion_status == "SHADOW_UNPROMOTED" and s.likelihood_ratio == 1.0 for s in vis_sigs)


def test_week12_slate_board_trace_invariants() -> None:
    board_path = REPO_ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-2026-11-29.json"
    assert board_path.is_file()
    board = json.loads(board_path.read_text(encoding="utf-8"))
    assert board["season"] == 2026
    assert board["week"] == 12
    assert len(board["games"]) == 16

    active_count = 0
    zero_edge_count = 0
    for game in board["games"]:
        rb = game["ranked_board"]
        for cand in rb["candidates"]:
            contribs = cand.get("signal_contributions") or []
            if contribs:
                assert cand["posterior"] != cand["de_vigged_moneyline"]
                assert cand["kl_vs_market_nats"] is not None
                assert isinstance(cand["conformal_band_90"], list) and len(cand["conformal_band_90"]) == 2
                assert cand["market_weight_applied"] <= 0.08
                active_count += 1
            else:
                assert cand["edge_status"] == "no signal edge - market only"
                assert "no signal edge - market only" in cand["note"]
                zero_edge_count += 1

    assert active_count >= 16
    assert zero_edge_count >= 16


def test_26_layer_packets_zero_silent_fallbacks_and_two_game_differentiation() -> None:
    from intelligence.context.context_packet_builder import build_context_packet
    from intelligence.reasoning.layers.layer_registry import execute_layers_l01_to_l25_coach_first
    from intelligence.reasoning.reasoning_workflow_assembler import execute_reasoning_workflow

    cpb_src = (REPO_ROOT / "intelligence" / "context" / "context_packet_builder.py").read_text(encoding="utf-8")
    lr_src = (REPO_ROOT / "intelligence" / "reasoning" / "layers" / "layer_registry.py").read_text(encoding="utf-8")
    assert "_TEAM_OFF_SCHEME" not in cpb_src
    assert "_TEAM_DEF_SHELL_DEFAULT" not in cpb_src
    assert "SHANAHAN_WIDE_ZONE" not in lr_src
    assert "OFF-REF-01" not in lr_src
    assert '"rtp_degradation_factor": 0.94' not in lr_src

    pkt_buf = build_context_packet("2026_12_KC_BUF", as_of_utc="2026-11-29T12:00:00Z", persist=False)
    pkt_sf = build_context_packet("2026_12_SEA_SF", as_of_utc="2026-11-29T12:00:00Z", persist=False)

    l04_b = pkt_buf["layers"]["L04_divisional_and_historical"]["signals"]
    l04_s = pkt_sf["layers"]["L04_divisional_and_historical"]["signals"]
    assert "rivalry_flag" in l04_b and "lookahead_spot_flag" in l04_b and "sandwich_spot_flag" in l04_b
    assert l04_b["rivalry_flag"] is False and l04_s["rivalry_flag"] is True

    l06_b = pkt_buf["layers"]["L06_venue_surface_and_weather"]["signals"]
    assert l06_b["attendance_data"] == "honest_empty: game-level attendance data absent"
    assert "acoustic_venue_tier" in l06_b

    # Verify all Week-12 games resolve to posted referees + 2018-2026 crew tendencies
    assert pkt_buf["layers"]["L07_officials_and_referee_crew"]["signals"]["referee_crew"] == "Alex Kemp"
    assert pkt_sf["layers"]["L07_officials_and_referee_crew"]["signals"]["referee_crew"] == "Carl Cheffers"
    assert isinstance(pkt_sf["layers"]["L07_officials_and_referee_crew"]["signals"]["referee_crew_tendency"], dict)

    # Test unassigned referee honest-empty behavior on unposted Week 13 and when referee_id is omitted
    pkt_w13 = build_context_packet("2026_13_KC_LA", as_of_utc="2026-11-29T12:00:00Z", persist=False)
    assert (
        pkt_w13["layers"]["L07_officials_and_referee_crew"]["signals"]["referee_crew"]
        == "referee: unassigned at build time"
    )
    pkt_unassigned_ref = build_context_packet(
        {
            "game_id": "2026_12_KC_BUF",
            "away_team": "KC",
            "home_team": "BUF",
            "week": 12,
            "as_of": "2026-11-29T12:00:00Z",
            "kickoff_utc": "2026-11-29T21:25:00Z",
            "referee_id": None,
        },
        persist=False,
    )
    assert (
        pkt_unassigned_ref["layers"]["L07_officials_and_referee_crew"]["signals"]["referee_crew"]
        == "referee: unassigned at build time"
    )

    l08_b = pkt_buf["layers"]["L08_rest_travel_and_circadian"]["signals"]
    l08_s = pkt_sf["layers"]["L08_rest_travel_and_circadian"]["signals"]
    assert l08_b["travel_miles"] > 500.0
    assert l08_b["travel_miles"] != l08_s["travel_miles"]
    assert l08_b["player_sleep_data"] == "honest_empty: no player-level sleep source"

    l09_b = pkt_buf["layers"]["L09_injuries_and_availability"]["signals"]
    l10_b = pkt_buf["layers"]["L10_biomechanics_and_return_to_play"]["signals"]
    assert l09_b["player_nutrition_data"] == "honest_empty: no player-level nutrition source"
    assert l10_b["player_nutrition_data"] == "honest_empty: no player-level nutrition source"
    assert "survival_return_overlay" in l10_b

    l11_b = pkt_buf["layers"]["L11_coaching_minds_and_playcallers"]["signals"]
    assert l11_b["home_off_scheme"] and l11_b["away_off_scheme"]
    assert l11_b["home_def_shell"] and l11_b["away_def_shell"]
    assert "coach_change_recency" in l11_b

    l21_b = pkt_buf["layers"]["L21_qb_processing_and_pressure"]["signals"]
    l22_b = pkt_buf["layers"]["L22_receiving_separation_and_yac"]["signals"]
    l22_s = pkt_sf["layers"]["L22_receiving_separation_and_yac"]["signals"]
    assert l21_b["home_ngs_2026_qb_ttt"] is not None
    assert l22_b["home_ngs_avg_separation_yd"] != l22_s["home_ngs_avg_separation_yd"]

    l24_b = pkt_buf["layers"]["L24_special_teams_and_field_position"]["signals"]
    l24_s = pkt_sf["layers"]["L24_special_teams_and_field_position"]["signals"]
    assert l24_b["home_st_epa_per_play"] != l24_s["home_st_epa_per_play"]

    l26_b = pkt_buf["layers"]["L26_market_price_check_last"]["signals"]
    assert l26_b["entered_last_after_25_layers"] is True
    assert l26_b["applied_market_weight"] <= 0.08

    # Coach-first L01..L25 strips market inputs
    cf_layers = execute_layers_l01_to_l25_coach_first({"game_id": "2026_12_KC_BUF", "away_team": "KC", "home_team": "BUF", "week": 12})
    assert len(cf_layers) == 25 and "L26_market_price_check_last" not in cf_layers

    # Full 5-track reasoning workflow + perturbation sensitivity
    tr_base = execute_reasoning_workflow(pkt_buf, persist=False)
    assert tr_base["all_26_layers_consumed_by_tracks"] is True
    assert 0.005 <= abs(tr_base["final_reasoning_delta"]) <= 0.35

    pkt_pert = json.loads(json.dumps(pkt_buf))
    pkt_pert["layers"]["L22_receiving_separation_and_yac"]["signals"]["first_read_separation_score"] += 1.5
    tr_pert = execute_reasoning_workflow(pkt_pert, persist=False)
    assert tr_pert["final_reasoning_delta"] != tr_base["final_reasoning_delta"]


def test_health_survival_kaplan_meier_cox_c_index_and_immortal_time_gate() -> None:
    from intelligence.health.survival_return_and_streak_engine import (
        audit_immortal_time_and_future_covariates,
    )

    surv_path = REPO_ROOT / "data" / "calibration" / "wiring_order_v2_health_survival_2026_11_29.json"
    assert surv_path.is_file()
    art = json.loads(surv_path.read_text(encoding="utf-8"))

    assert art["n_events"] > 100
    assert art["n_censored"] > 50
    assert art["immortal_time_audit"]["immortal_time_audit_pass"] is True
    assert 0.55 <= art["c_index_comparable_pairs"] <= 0.95
    assert "spline_logit_hazard_casi_ch9" in str(art["hazard_ratio_curve_ref"])
    assert "call_center_churn_template" in art

    # Monotone KM curve check
    km_probs = [pt["s_hat"] for pt in art["kaplan_meier_absence_survival"]["km_curve"]]
    assert km_probs == sorted(km_probs, reverse=True)

    # Leaked post-spell covariate must be deterministically rejected by Sec. 11.7.3 gate
    bad_audit = audit_immortal_time_and_future_covariates(
        [{"onset_week": 3, "covariate_as_of_week": 6, "duration_weeks": 2, "player_name": "Leaked_Spell"}]
    )
    assert bad_audit["immortal_time_audit_pass"] is False
    assert bad_audit["violations_count"] >= 1


def test_streaming_integrity_casi_t61_lcp_conjoint_citation_and_xu_video_audit() -> None:
    from intelligence.streaming.muthukrishnan_stream_integrity_and_intake_gates import (
        compute_good_turing_and_casi_unseen_species,
        evaluate_xu_video_spotting_metric_inflation,
    )

    st_path = REPO_ROOT / "data" / "calibration" / "wiring_order_v2_streaming_integrity_and_business_2026_11_29.json"
    assert st_path.is_file()
    art = json.loads(st_path.read_text(encoding="utf-8"))

    # Item N: CASI Table 6.1 auto-insurance anchor
    t61 = art["item_n_minimum_support_and_casi_t61"]
    assert t61["raw_robbins_expectations"][5] == 6.0
    assert abs(t61["gamma_eb_smooth_expectations"][0] - 0.164) <= 0.005
    assert abs(t61["gamma_eb_smooth_expectations"][5] - 1.34) <= 0.03
    assert art["support_n"] == 9461
    assert art["support_floor_pass"] is True
    assert art["imputed_event_share"] > 0.0

    # Item W: Muthukrishnan streaming + F_q set reconciliation + M_2 superspreaders
    assert art["window_error_epsilon"] == 0.08
    assert art["m2_distinct_moment"] > 0
    assert art["query_checklist_coverage"] == "7/7"
    assert art["histogram_placement"]["offline_historical_batch"] == "batch_time_series"
    assert art["histogram_placement"]["live_corrected_odds_and_pbp_turnstile"] == "turnstile_robust_wavelet"
    assert art["item_w_muthukrishnan_streaming_and_integrity"]["fq_set_reconciliation"]["exact_match"] is True
    supers = art["item_w_muthukrishnan_streaming_and_integrity"]["distinct_neighbor_integrity"]["superspreaders_detected"]
    assert any(s["source"] == "acct_scraper_01" for s in supers)

    # Item X: LCP block lengths in {2, 3} + Alamar variant registry
    assert art["item_x_lcp_and_entity_resolution"]["sample_lcp_parse"]["all_blocks_in_2_to_3"] is True
    assert art["variant_table_size"] >= 100
    rulings = art["item_x_lcp_and_entity_resolution"]["standing_2026_rulings_verified"]
    assert rulings["Geno Smith"]["team_2026"] == "NYJ"
    assert rulings["Mike Evans"]["team_2026"] == "SF"

    # Item AD: Conjoint WTP, multi-start RFM, staged VOI, Miller 4-criteria gate
    assert art["wtp_by_tier"]["gse_pro_monthly_all_access"] > art["wtp_by_tier"]["single_slate_pack_sniper_only"]
    assert sum(art["rfm_segment"].values()) == 100
    assert art["item_ad_business_conjoint_rfm_voi"]["voi_halted_at_stage"] == "4_unverified_paid_tout_sentiment_feed"
    assert art["metric_criteria_pass"] is True

    # Item AE: 10-rule citation hygiene + Overclaim #2 Good-Turing diagnostic role + Xu et al. video spotting
    assert art["citation_audit_pass"] is True
    unseen_blk = art["item_ae_citation_and_intake_hygiene"]["vilnius_3layer_signal_coverage"]["unseen_species_casi_eq_6_19"]
    assert unseen_blk["role"] == "diagnostic_only_never_gate"
    with pytest.raises(ValueError):
        compute_good_turing_and_casi_unseen_species([10, 5, 2, 1], t_multiple=1.2)

    xu = evaluate_xu_video_spotting_metric_inflation()
    assert xu["metric_inflation_penalized_delta"] > 0.5
    assert xu["table3_dataset_census_16"]["american_football_datasets"] == 0
    assert xu["table3_dataset_census_16"]["baseball_datasets"] == 0
    assert xu["table3_dataset_census_16"]["hockey_datasets"] == 0

    # Item AF: STOR 538 DP 2-pt chart, foul-up-3 MC, Marcel, and repo runnability grades
    af = art["item_af_repos_and_stor538_implementations"]
    assert af["chart_dp_pat_go_for_2"]["down_2_after_td_1poss_left"] == "GO_FOR_2"
    assert 20.0 <= af["beltran_2004_marcel_worked_check"]["marcel_projection"] <= 32.0
    assert art["runnability_grade"]["STOR538_WEBSITE/MathleticsFiles"] == "RUNNABLE_PYTHON_REFERENCE"
    assert art["runnability_grade"]["BayesianForecastIntervals"] == "EMPTY_NOTES"


def test_nba_stars_at_the_gate_paired_hfa_sage_foc_and_docs_ascii_hygiene() -> None:
    nba_path = REPO_ROOT / "data" / "calibration" / "wiring_order_v2_nba_demand_and_hfa_2026_11_29.json"
    assert nba_path.is_file()
    nba = json.loads(nba_path.read_text(encoding="utf-8"))

    # Zarembka Box-Cox gate
    ft = nba["form_test_statistic"]
    assert abs(ft["zarembka_ln"] - 8.5151) < 0.01
    assert abs(ft["zarembka_log10"] - 3.698) < 0.01
    assert ft["paper_reported"] == 3.74 and ft["paper_reported"] < ft["chi2_crit_5pct"]
    assert ft["level_cleared"] == "10_pct_only_fails_5_pct"
    assert "WCHM20" in nba["zarembka_box_cox_gate"]["sd_exceeds_mean_log_or_twopart_flags"]
    assert "POP_millions" in nba["zarembka_box_cox_gate"]["sd_exceeds_mean_log_or_twopart_flags"]

    # Scully two-module win price + Overclaim #4 road-draw quarantine + Overclaim #5 paired HFA N
    assert 83000.0 <= nba["price_of_win_team"] <= 83150.0
    assert nba["road_draw_status"] == "UNMEASURED_REQUIRES_GAME_LEVEL_ESTIMATION"
    hb = nba["home_breakeven_margin"]
    assert hb["kvam_sokol_unreported_n_anchor"] == 21.33
    assert hb["pair_sample_n"] >= 100
    assert 2.0 <= hb["reestimated_single_venue_hfa"] <= 7.0
    assert 0.0 < nba["continuity_2yr"] <= 1.0
    assert nba["sage_2019_ch2_andreff_win_max_shrinkage"]["rm_strictly_below_wage_s"] is True

    # Pure 7-bit ASCII check on PROVENANCE.md and NBA-BUILD-PLAN.md + zero hardcoded workspace paths
    for md_rel in ("intelligence/PROVENANCE.md", "intelligence/NBA-BUILD-PLAN.md"):
        txt = (REPO_ROOT / md_rel).read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in txt), f"Non-ASCII byte in {md_rel}"
        assert ("/" + "home" + "/" + "antigravity") not in txt

    # Registry JSON completeness check
    reg_path = (
        REPO_ROOT
        / "docs"
        / "data-sources"
        / "research"
        / "2026-11-29"
        / "delivery20-book-corpus-and-needed-books-registry.json"
    )
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    assert reg["squeeze_supplements_and_5_flagged_overclaims"]["supplements"]["total_squeezed_items"] == 397
    assert len(reg["squeeze_supplements_and_5_flagged_overclaims"]["five_flagged_squeeze_overclaims"]) == 5
    assert reg["open_needed_books_count"] == 30
    assert len(reg["needed_books_open_items"]) == 30
    wei = next(d for d in reg["delivery_20_to_22_dossiers_indexed"] if "deep-learning-sports-data-analysis" in d["dossier"])
    assert "SCREENED_OUT" in wei["status"]


def test_round1_adversarial_refuter_all_5_fixes() -> None:
    """Explicit regression assertions for all 5 Wave-1 Round-1 adversarial refutations."""
    from intelligence.context.context_packet_builder import build_context_packet
    from intelligence.health.survival_return_and_streak_engine import (
        extract_2026_nfl_injury_return_spells,
    )
    from intelligence.reasoning import bayes
    from intelligence.reasoning import signals as sig_mod
    from intelligence.reasoning.reasoning_workflow_assembler import execute_reasoning_workflow
    from intelligence.reasoning.signals import MarketPrior, ReasoningPrior

    # 1. signals.py: zero hardcoded scalar multipliers, strict expanding-window in-fold std, all 20 keys
    sig_src = (REPO_ROOT / "intelligence" / "reasoning" / "signals.py").read_text(encoding="utf-8")
    for banned_mult in ("* 0.85", "* 0.90", "* 0.48", "* 1.20", "* 1.15", "med_total"):
        assert banned_mult not in sig_src
    inline_cv = sig_mod._fit_inline_walk_forward_cv_weights()
    assert inline_cv["in_fold_standardization_only"] is True
    assert inline_cv["zero_scalar_multipliers"] is True
    for req_key in ("key_starters_out", "ngs_cushion_tight", "coach_emotional_deflection"):
        assert req_key in inline_cv["learned_lrs"]

    # 2. bayes.py: signals=[] MUST produce res.steps == [], posterior == market_price_prob, and 'no signal edge - market only'
    rp_non_neutral = ReasoningPrior(
        hypothesis="PHI@DAL home win",
        prior=0.67,
        source="reasoning_engine:epa_facets+ol+special_teams_trio",
    )
    res_empty_sigs = bayes.reasoning_first_update(
        reasoning_prior=rp_non_neutral,
        signals=[],
        market_price_prob=0.53,
        market_weight=0.05,
        market_weight_cap=0.08,
    )
    assert res_empty_sigs.steps == []
    assert res_empty_sigs.posterior == 0.53
    assert res_empty_sigs.edge_status == "no signal edge - market only"

    res_empty_no_mkt = bayes.reasoning_first_update(
        reasoning_prior=rp_non_neutral,
        signals=[],
        market_price_prob=None,
    )
    assert res_empty_no_mkt.steps == []
    assert res_empty_no_mkt.posterior == 0.67
    assert res_empty_no_mkt.edge_status == "no signal edge - market only"

    # 3. survival_return_and_streak_engine.py: spells strictly sorted chronologically by (season, start_week, event_week)
    spells, _ = extract_2026_nfl_injury_return_spells(max_week=11)
    chrono_keys = [(sp["season"], sp["start_week"], sp["event_week"]) for sp in spells]
    assert chrono_keys == sorted(chrono_keys)
    surv_art = json.loads(
        (REPO_ROOT / "data" / "calibration" / "wiring_order_v2_health_survival_2026_11_29.json").read_text(
            encoding="utf-8"
        )
    )
    cox_art = surv_art["penalized_cox_efron_rtp"]
    assert cox_art["in_fold_standardization_only"] is True
    assert cox_art["zero_ongoing_spell_fold_leakage"] is True

    # 4. layer_registry.py + reasoning_workflow_assembler.py + analyst.py learned weights & pure ASCII
    pkt = build_context_packet("2026_12_KC_BUF", as_of_utc="2026-11-29T12:00:00Z", persist=False)
    assert "learned_weighted_layer_contribution" in pkt["layers"]["L12_trench_matchup_ol_vs_dl"]["signals"]
    assert pkt["layers"]["L26_market_price_check_last"]["signals"]["layers_26_learned_weights_wired"] is True
    assert pkt["layers"]["L26_market_price_check_last"]["signals"]["applied_market_weight"] <= 0.08

    tr = execute_reasoning_workflow(pkt, persist=False)
    assert "learned_track_weights_applied" in tr
    tr_shares = tr["learned_track_weights_applied"]["tracks"]
    assert abs(sum(v["learned_share"] for v in tr_shares.values()) - 1.0) < 1e-4
    assert tr["learned_track_weights_applied"]["l26_market_weight_cap"] <= 0.08
    assert all(ws["weight"] != 0.25 for ws in tr["weighed_signals"])

    analyst_txt = (REPO_ROOT / "intelligence" / "reasoning" / "analyst.py").read_text(encoding="utf-8")
    assert all(ord(ch) < 128 for ch in analyst_txt)
    assert "every LR in the Bayesian layer is ASSUMED or COMPUTED, none MEASURED" not in analyst_txt

    # 5. Parent SKILL.md compliance on delivery20-book-corpus-and-needed-books-registry.json & companion .md
    reg = json.loads(
        (
            REPO_ROOT
            / "docs"
            / "data-sources"
            / "research"
            / "2026-11-29"
            / "delivery20-book-corpus-and-needed-books-registry.json"
        ).read_text(encoding="utf-8")
    )
    for grp in ("closed_tonight_zero_dollar_acquisitions", "delivery_20_to_22_dossiers_indexed"):
        for entry in reg[grp]:
            assert entry["COMMERCIAL_USE_BLOCKED"] is True
            assert entry["LEARN_AND_REASON_ONLY"] is True
    closed_blob = json.dumps(reg["closed_tonight_zero_dollar_acquisitions"])
    for closed_work in ("Pearl", "Casella", "Nelsen", "Peng Ding", "Walsh & Joshi", "Bergman", "Krippendorff"):
        assert closed_work in closed_blob

    open_items = reg["needed_books_open_items"]
    assert len(open_items) == 30
    for open_b in open_items:
        assert open_b["COMMERCIAL_USE_BLOCKED"] is True
        assert open_b["LEARN_AND_REASON_ONLY"] is True
        assert open_b["evaluation_status"] == "UNTESTED - QUEUED FOR EVALUATION"
    for idx_unacq in (0, 1, 2):  # Wong, Peta, Winston
        assert open_items[idx_unacq]["acquisition_guard"] == "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY"
    assert "Brumback" in open_items[5]["citation"] and "NOT_CLOSED" in open_items[5]["acquisition_guard"]

    summary_md = (
        REPO_ROOT
        / "docs"
        / "data-sources"
        / "research"
        / "2026-11-29"
        / "delivery20-22-wiring-order-v2-corpus-summary.md"
    )
    assert summary_md.is_file()
    md_txt = summary_md.read_text(encoding="utf-8")
    assert all(ord(ch) < 128 for ch in md_txt)
    assert "COMMERCIAL_USE_BLOCKED" in md_txt and "LEARN_AND_REASON_ONLY" in md_txt
    assert "UNTESTED - QUEUED FOR EVALUATION" in md_txt
    assert "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY" in md_txt

