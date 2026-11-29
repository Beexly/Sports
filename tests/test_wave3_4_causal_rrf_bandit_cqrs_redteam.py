"""Tests for Wave 3: Hybrid RRF (k_rrf=60), Causal Harness (AIPW + Gamma* + SC + Weak-IV + ENDE + Liu),
Deliveries 11-19 / Red-Team Audits (Yam-Lopez, Baumer, Decroos, Millington-Powers RF+ESS, Albert-Angelis, Parikh),
Sweep Thompson/UCB1 Bandit, Injury Survival Hazards, and CQRS Replay + NER + Queueing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.causal.wave5_causal_and_redteam_audits import (
    albert_angelis_qb_perturbation_audit,
    balke_pearl_iv_bounds,
    baumer_opponent_adjusted_ep_audit,
    check_backdoor_frontdoor,
    decroos_vaep_calibration_audit,
    evaluate_wiring_change_causal_effect,
    millington_powers_rf_comps_and_ess,
    parikh_position_feature_and_walkforward_gate,
    synthetic_control_placebo,
    yam_lopez_fourth_down_atc,
)
from intelligence.ops.wave3_4_bandit_cqrs_health import (
    fit_injury_return_hazards,
    replay_sweep_event_log_cqrs,
    run_sweep_bandit_allocation,
)
from intelligence.retrieval.hybrid_rrf_retriever import HybridRRFRetriever


def test_hybrid_rrf_retriever_returns_expected_dossiers_at_k60():
    ret = HybridRRFRetriever.from_directory(k_rrf=60)
    assert ret.n_docs >= 40
    hits = ret.search("CLIPP Ben Jenkins offensive linemen tracking", top_k=5)
    assert len(hits) == 5
    assert any("clipp" in h["doc_path"].lower() for h in hits)
    assert all(0.0 < h["rrf_score"] <= 2.0 / 61.0 + 1e-6 for h in hits)


def test_causal_harness_effect_estimate_and_dag():
    rng = np.random.default_rng(2026)
    n = 400
    x = rng.normal(0.0, 1.0, size=(n, 2))
    p_t = 1.0 / (1.0 + np.exp(-0.5 * x[:, 0]))
    t = (rng.random(n) < p_t).astype(np.int32)
    y = 2.0 * t + 1.5 * x[:, 0] + rng.normal(0.0, 0.5, size=n)
    groups = [f"TM{i % 16}" for i in range(n)]
    z_syn = (rng.random(n) < 0.5).astype(np.int32)
    t_syn = np.where(rng.random(n) < (0.75 * z_syn + 0.15 * (1 - z_syn)), 1, 0).astype(np.int32)
    y_syn = 2.0 * t_syn + 1.5 * x[:, 0] + rng.normal(0.0, 0.5, size=n)
    res = evaluate_wiring_change_causal_effect(
        y=y_syn, treat=t_syn, x_conf=x, z_inst=z_syn, groups=groups, is_non_intervention_exposure=False
    )
    eff = res["effect_estimate"]
    assert 1.6 < eff["ate"] < 2.4
    assert eff["liu_promotion_gate_passed"] is True
    assert eff["wager_marginal_sensitivity_gamma_flip"] > 1.2
    assert eff["wager_sensitivity_detail"]["aipw_ate_at_gamma_1"] == eff["ate"]
    assert eff["weak_iv_first_stage_F"] is not None and eff["weak_iv_first_stage_F"] > 100.0
    assert abs(eff["weak_iv_expected_2sls_bias_over_ols"] - (1.0 / (eff["weak_iv_first_stage_F"] + 1.0))) < 1e-4

    # Default NFL workload must compute empirical first-stage F, Balke-Pearl IV bounds, and dynamic DAG
    res_def = evaluate_wiring_change_causal_effect()
    eff_def = res_def["effect_estimate"]
    assert eff_def["weak_iv_first_stage_F"] is not None and eff_def["weak_iv_first_stage_F"] > 1000.0
    assert eff_def["balke_pearl_iv_bounds"]["iv_assumptions_feasible"] is True
    assert eff_def["pearl_dag_check"]["backdoor_valid"] is True
    assert eff_def["pearl_dag_check"]["adjustment_set"] == ["divGame", "season_scaled", "spreadLineHome"]

    panel = rng.normal(0.0, 0.3, size=(8, 12))
    panel[0, 8:] += 2.5
    sc = synthetic_control_placebo(panel, t_pre=8, treated_idx=0)
    assert sc["treated_post_effect"] > 1.5
    assert sc["placebo_rank_p_value"] <= 0.25

    # True front-door DAG (NO direct T -> Y edge; U confounds T & Y; M mediates cleanly)
    dag_fd_ok = check_backdoor_frontdoor(
        {"U": ["T", "Y"], "T": ["M"], "M": ["Y"]},
        treatment="T",
        outcome="Y",
        adjustment_set=[],
        mediator="M",
    )
    assert dag_fd_ok["backdoor_valid"] is False
    assert dag_fd_ok["frontdoor_valid"] is True

    # Direct bypass T -> Y MUST fail frontdoor_valid!
    dag_fd_bypass = check_backdoor_frontdoor(
        {"U": ["T", "Y"], "T": ["M", "Y"], "M": ["Y"]},
        treatment="T",
        outcome="Y",
        adjustment_set=["U"],
        mediator="M",
    )
    assert dag_fd_bypass["backdoor_valid"] is True
    assert dag_fd_bypass["frontdoor_valid"] is False

    # Conditioned collider T -> K <- Y opens backdoor path when K is conditioned
    dag_collider = check_backdoor_frontdoor(
        {"T": ["K", "Y"], "Y": ["K"]},
        treatment="T",
        outcome="Y",
        adjustment_set=["K"],
    )
    assert dag_collider["backdoor_valid"] is False

    bp = balke_pearl_iv_bounds(
        p_y1_d1_z1=0.32, p_y1_d0_z1=0.14, p_y0_d1_z1=0.28, p_y0_d0_z1=0.26,
        p_y1_d1_z0=0.15, p_y1_d0_z0=0.27, p_y0_d1_z0=0.18, p_y0_d0_z0=0.40,
    )
    assert bp["iv_assumptions_feasible"] is True
    assert -1.0 <= bp["ace_lower_bound"] <= bp["ace_upper_bound"] <= 1.0


def test_delivery11_to_19_domain_audits():
    yl = yam_lopez_fourth_down_atc()
    assert yl["matched_conservative_plays_n"] > 10000
    assert 0.0 < yl["lopez_sub_2yd_rounding_warning"]["pct_of_ydstogo_le_2_recorded_as_1"] < 1.0

    bau = baumer_opponent_adjusted_ep_audit()
    assert bau["n_teams"] == 32
    assert bau["baumer_printed_elo_bug_excluded"] is True
    assert bau["mean_abs_season_pts_misallocated_without_opp_adj"] > 0.0

    dec = decroos_vaep_calibration_audit()
    assert dec["n_plays"] > 10000
    assert dec["ep_td_model_brier"] < dec["class_prior_brier"]

    rf = millington_powers_rf_comps_and_ess()
    assert len(rf["top_5_comps"]) == 5
    assert rf["effective_sample_size_ess"] > 1.0
    assert sum(c["leaf_cooccurrence_weight"] for c in rf["top_5_comps"]) <= 1.0 + 1e-4

    pert = albert_angelis_qb_perturbation_audit()
    assert pert["n_qbs"] >= 20
    assert pert["plus_1_td_total_rank_changes"] >= 0
    assert pert["burke_int_sign_error_avoided"] is True

    bad_parikh = parikh_position_feature_and_walkforward_gate(["passing_yards", "attempts"], ["2024-09-01"], ["2024-08-01"])
    assert bad_parikh["parikh_qb_required_features_present"] is False
    assert bad_parikh["walk_forward_strictly_chronological"] is False


def test_bandit_hazards_cqrs_and_shipped_wave3_artifacts(tmp_path):
    ban = run_sweep_bandit_allocation(write_artifact=False)
    assert ban["total_events_processed"] > 1000
    assert len(ban["allocation_trajectory"]) == 3
    early_s = ban["allocation_trajectory"][0]["thompson_allocation_shares"]
    final_s = ban["allocation_trajectory"][-1]["thompson_allocation_shares"]
    assert abs(sum(final_s.values()) - 1.0) < 0.02
    assert early_s != final_s
    for lane_info in ban["lanes"].values():
        expected_pm = round((1.0 + lane_info["high_yield_wins"]) / (2.0 + lane_info["n_items"]), 4)
        assert abs(lane_info["posterior_mean"] - expected_pm) < 1e-4
        assert lane_info["ucb1_index"] >= (lane_info["high_yield_wins"] / max(1, lane_info["n_items"]))

    haz = fit_injury_return_hazards()
    assert haz["n_injury_rows"] > 5000
    assert haz["spell_status_filter"] == ["Out", "Doubtful"]
    for cat_info in haz["categories"].values():
        assert cat_info["n_returned_events"] > cat_info["n_right_censored"]
        assert cat_info["n_right_censored"] >= 10
        assert 0.03 <= (cat_info["n_right_censored"] / cat_info["n_spells"]) <= 0.25
        assert cat_info["n_returned_events"] + cat_info["n_right_censored"] == cat_info["n_spells"]
        km = cat_info["km_still_on_report_survival"]
        vals = [km[f"week_{t}"] for t in range(1, 7)]
        assert all(vals[i] >= vals[i + 1] - 1e-9 for i in range(len(vals) - 1))

    # Controlled bye-week bridging + team-season right-censoring check
    syn_inj = tmp_path / "syn_injuries.csv"
    syn_inj.write_text(
        "season,team,week,gsis_id,report_primary_injury,report_status,practice_status\n"
        "2025,KC,8,P1,Hamstring,Out,Did Not Participate In Practice\n"
        "2025,KC,10,P1,Hamstring,Doubtful,Limited Participation\n"  # week 9 is KC bye -> single 2-week spell, censored at KC max wk 10
        "2025,KC,7,P2,Knee,Questionable,Full Participation\n"       # ignored for missed_proxy spell, gives KC active wk 7
        "2025,BUF,18,P3,Ankle,Out,Did Not Participate In Practice\n"  # BUF stops at wk 18 -> censored (returned=0)
        "2025,KC,8,P4,Hamstring,Out,Did Not Participate In Practice\n",
        encoding="utf-8",
    )
    haz_syn = fit_injury_return_hazards([syn_inj])
    # P1: 2-wk spell ending wk 10 (KC end -> censored); P4: 1-wk spell ending wk 8 (<10 -> returned)
    assert haz_syn["categories"]["Hamstring"]["n_spells"] == 2
    assert haz_syn["categories"]["Hamstring"]["n_returned_events"] == 1
    assert haz_syn["categories"]["Hamstring"]["n_right_censored"] == 1
    assert haz_syn["categories"]["Ankle"]["n_right_censored"] == 1
    assert "Knee" not in haz_syn["categories"]  # Questionable ignored under missed_proxy
    assert ban["lanes"]["x-for-you"]["high_yield_wins"] >= 300
    assert abs(sum(ban["allocation_trajectory"][-1]["thompson_allocation_shares"].values()) - 1.0) < 0.02

    cq = replay_sweep_event_log_cqrs()
    assert cq["events_replayed"] == ban["total_events_processed"]
    assert cq["duplicate_events_caught_by_replay"] > 0
    assert cq["ner_entity_recovery"]["handles_extracted_total"] > 0
    q_info = cq["ig_pm_littles_law_mmm_queue"]
    assert 0.0 <= q_info["erlang_c_prob_wait"] <= 1.0
    assert 0.0 < q_info["utilization_rho"] < 1.0
    assert q_info["littles_law_predicted_L"] > 0.0

    # Controlled CQRS dedup + NER fixture with missing item_key & missing author
    syn_dir = tmp_path / "syn_sweep"
    syn_dir.mkdir()
    rows_syn = [
        {"run_date": "2026-11-28", "lane": "x-am", "item_key": "", "author": "", "title_or_hook": "EPA edge arXiv:2401.12345", "summary": "by @SamHoppen"},
        {"run_date": "2026-11-28", "lane": "x-am", "item_key": "", "author": "", "title_or_hook": "EPA edge arXiv:2401.12345", "summary": "dup hook by @SamHoppen"},
        {"run_date": "2026-11-29", "lane": "ig-pm", "item_key": "k2", "author": "@tester", "title_or_hook": "Unique item", "summary": "fresh"},
    ]
    (syn_dir / "delta-2026-11-28-x-am.jsonl").write_text("\n".join(json.dumps(r) for r in rows_syn) + "\n", encoding="utf-8")
    cq_syn = replay_sweep_event_log_cqrs(sweep_dir=syn_dir)
    assert cq_syn["events_replayed"] == 3
    assert cq_syn["unique_projected_items"] == 2
    assert cq_syn["duplicate_events_caught_by_replay"] == 1
    assert cq_syn["ner_entity_recovery"]["recovered_via_handles_or_arxiv"] >= 2

    for rel in (
        "data/ops/hybrid_rrf_corpus_audit_2026_11_29.json",
        "data/ops/bandit_sweep_allocation_2026_11_29.json",
        "data/ops/wave3_4_5_causal_bandit_cqrs_audit_2026_11_29.json",
    ):
        assert (ROOT / rel).is_file()
    main_audit = json.loads((ROOT / "data" / "ops" / "wave3_4_5_causal_bandit_cqrs_audit_2026_11_29.json").read_text(encoding="utf-8"))
    assert "effect_estimate" in main_audit and "ate" in main_audit["effect_estimate"]
    assert "balke_pearl_iv_bounds" in main_audit["effect_estimate"]
