"""
Unit and Cross-Language Contract Tests for Bib87 Expansion / Unified Bib122 Corpus.

Covers:
  - Pillar A: JEV restricted readout, calibration vs discrimination collapse, selective escalation,
    ungrounded over-reasoning calibration penalty, and forecaster arbitrage checks.
  - Pillar B: NBA vacated-minutes role similarity redistribution, causal Gaussian box-score copula,
    and between- vs within-player load separation.
  - Pillar C: Dmochowski Proposition 1 profit-bias identity, Moshrefi Kalshi TTE/parlay drag, and
    LEAP tempered Bayesian likelihood aggregation + LOO deltas.
  - Pillar D: DARE multi-objective drift retraining bandit ({defer, fine_tune}) & TRACES DAG hashing.
  - Sniper 5 backward-compatible optional JEV escalation, arbitrage, and over-reasoning CI tightening.
  - Receipt JSON (87 entries, 0 retracted, pure ASCII), Trainer JSONL (87 lines, GSI clinical ring-fence
    weight 0.0), and TypeScript module parity contracts.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from intelligence.calibration.prediction_market_profit_bias_and_parlay_gate import (
    compute_dmochowski_profit_bias_decomposition,
    evaluate_kalshi_tte_and_parlay_overpricing,
    leap_tempered_likelihood_aggregation,
)
from intelligence.jev.jev_typed_decision_and_escalation_gate import (
    GSI_CLINICAL_RINGFENCED_IDS,
    audit_forecaster_arbitrage_consistency,
    audit_jev_calibration_vs_discrimination,
    brier_proper_rl_reward,
    compute_overreasoning_calibration_penalty,
    evaluate_jev_accept_or_escalate,
    restricted_readout_probabilities,
)
from intelligence.nba.nba_role_vacancy_and_boxscore_copula import (
    decompose_between_vs_within_player_injury_load,
    fit_and_sample_boxscore_gaussian_copula,
    redistribute_vacated_minutes_by_role_similarity,
)
from intelligence.nba.nba_sgp_and_portfolio_kelly import (
    fit_and_sample_boxscore_gaussian_copula as sgp_reexported_copula,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import (
    DARE_ALLOWED_ACTIONS,
    emit_traces_embedded_provenance_record,
    evaluate_multiobjective_drift_retrain_agent,
)
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_pillar_a_jev_readout_collapse_escalation_overreasoning_and_arbitrage() -> None:
    ro = restricted_readout_probabilities([2.0, 0.5, -1.0, 0.0, 1.0], [0, 1, 3], temperature=1.4)
    assert ro["direct_softmax_parity_max_diff"] < 1e-12
    assert abs(sum(ro["probabilities"]) - 1.0) < 1e-12
    assert 0.0 < ro["declared_mass_z"] < 1.0
    with pytest.raises(ValueError):
        restricted_readout_probabilities([1.0, 2.0], [0, 0])  # non-injective

    # Simulate RL correctness-reward collapse: ECE low after scaling, but AUROC ~0.50
    probs_collapsed = [[0.85, 0.15]] * 40 + [[0.15, 0.85]] * 10
    labels_collapsed = [0] * 34 + [1] * 6 + [1] * 9 + [0] * 1
    diag = audit_jev_calibration_vs_discrimination(
        probs_collapsed,
        labels_collapsed,
        temperature=1.0,
        max_ece=0.06,
        min_auroc=0.60,
    )
    assert diag["ece"] <= 0.06
    assert diag["discrimination_auroc"] < 0.60
    assert diag["correctness_reward_collapse"] is True
    assert diag["warning"] == "CORRECTNESS_REWARD_COLLAPSE"

    assert brier_proper_rl_reward([0.9, 0.1], 0) > brier_proper_rl_reward([0.6, 0.4], 0)

    acc = evaluate_jev_accept_or_escalate([0.91, 0.09], threshold=0.85, probs_rev_swapped=[0.89, 0.11])
    assert acc["action"] == "ACCEPT_JEV"
    assert acc["jev_calls"] == 2
    assert acc["savings_vs_frontier"] > 0.99

    esc = evaluate_jev_accept_or_escalate([0.78, 0.22], threshold=0.85)
    assert esc["action"] == "ESCALATE_FRONTIER"

    esc_math = evaluate_jev_accept_or_escalate(
        [0.99, 0.01], threshold=0.85, is_derived_reasoning_or_adversarial=True
    )
    assert esc_math["action"] == "ESCALATE_FRONTIER"

    over_ok = compute_overreasoning_calibration_penalty(0.85, reasoning_tokens=1024, evidence_grounded=True)
    over_pen = compute_overreasoning_calibration_penalty(0.85, reasoning_tokens=1024, evidence_grounded=False)
    assert over_ok["confidence_haircut"] == 0.0
    assert over_pen["penalty_applied"] is True
    assert over_pen["adjusted_prob"] < 0.85
    assert over_pen["warning"] == "OVERREASONING_UNGROUNDED_PENALTY"

    coh = audit_forecaster_arbitrage_consistency(
        p_a=0.4,
        p_not_a=0.6,
        p_b=0.52,
        p_a_and_b=0.28,
        p_b_given_a=0.70,
        p_b_given_not_a=0.40,
    )
    assert coh["coherent"] is True
    bad = audit_forecaster_arbitrage_consistency(p_a=0.65, p_not_a=0.50, p_b=0.40, p_a_and_b=0.55)
    assert not bad["coherent"]
    assert bad["arbitrage_violation_max"] > 0.10


def test_pillar_b_nba_role_vacancy_copula_and_workload_separation() -> None:
    vac = redistribute_vacated_minutes_by_role_similarity(
        {"role_vector": [0.24, 0.15, 0.10], "vacated_minutes": 8.0},
        [
            {"player_id": "wing_sim", "role_vector": [0.22, 0.14, 0.11], "ref_minutes": 26.0, "p90_minutes": 35.0},
            {"player_id": "big_diff", "role_vector": [0.02, 0.04, 0.34], "ref_minutes": 24.0, "p90_minutes": 34.0},
        ],
    )
    rows = {r["player_id"]: r for r in vac["teammates"]}
    assert rows["wing_sim"]["added_minutes"] > rows["big_diff"]["added_minutes"]
    assert vac["total_added_minutes"] == pytest.approx(8.0, abs=1e-9)
    assert rows["wing_sim"]["projected_minutes"] <= rows["wing_sim"]["hard_cap_minutes"] <= 40.0
    assert vac["team_margin_signal_active"] is False
    assert vac["team_role_output_p_value_ref"] == pytest.approx(0.070)

    # Verify strict headroom clamping even under 30.0 vacated minutes overflow
    vac_sat = redistribute_vacated_minutes_by_role_similarity(
        {"role_vector": [0.24, 0.15, 0.10], "vacated_minutes": 30.0},
        [
            {"player_id": "wing_sim", "role_vector": [0.22, 0.14, 0.11], "ref_minutes": 26.0, "p90_minutes": 35.0},
            {"player_id": "big_diff", "role_vector": [0.02, 0.04, 0.34], "ref_minutes": 24.0, "p90_minutes": 34.0},
        ],
    )
    rows_sat = {r["player_id"]: r for r in vac_sat["teammates"]}
    assert rows_sat["wing_sim"]["projected_minutes"] == pytest.approx(35.0, abs=1e-9)
    assert rows_sat["big_diff"]["projected_minutes"] == pytest.approx(34.0, abs=1e-9)
    assert vac_sat["total_added_minutes"] == pytest.approx(19.0, abs=1e-9)

    with pytest.raises(ValueError, match="CAUSAL_MIN_HISTORY_GUARD"):
        fit_and_sample_boxscore_gaussian_copula([[10, 2, 1]] * 19, (12.0, 3.0, 2.0))

    # Build positively correlated (PTS, REB, AST) history across 30 games
    hist = []
    for i in range(30):
        base = i / 29.0
        hist.append([12.0 + 18.0 * base + (i % 3), 3.0 + 7.0 * base, 2.0 + 6.0 * base])
    assert sgp_reexported_copula is fit_and_sample_boxscore_gaussian_copula
    cop_a = fit_and_sample_boxscore_gaussian_copula(hist, (24.0, 7.5, 6.0), n_sims=3000, seed=17)
    cop_b = fit_and_sample_boxscore_gaussian_copula(hist, (24.0, 7.5, 6.0), n_sims=3000, seed=17)
    assert cop_a == cop_b
    assert cop_a["min_eigenvalue"] > 0.0
    assert cop_a["joint_exceedance_prob"] > cop_a["independence_exceedance_prob"]

    wl = decompose_between_vs_within_player_injury_load([32.0, 38.0, 22.0, 26.0], [34.0, 34.0, 24.0, 24.0])
    assert wl["within_player_acute_deviation"] == [-2.0, 4.0, -2.0, 2.0]


def test_pillar_c_dmochowski_moshrefi_and_leap() -> None:
    dm = compute_dmochowski_profit_bias_decomposition(0.42, 0.68, 0.49, vig_phi=10.0 / 11.0)
    assert dm["identity_abs_error"] < 1e-12
    assert dm["hold_component"] == pytest.approx(1.0 / 22.0, abs=1e-12)
    total = dm["hold_component"] + dm["shading_lean_component"] + dm["outcome_cov_component"]
    assert total == pytest.approx(dm["expected_profit"], abs=1e-12)

    kal_single = evaluate_kalshi_tte_and_parlay_overpricing(0.55, tte_hours=0.10, leg_count=1)
    assert kal_single["near_expiry_prelec_warning"] is True
    assert kal_single["parlay_overpricing_drag"] == 0.0

    kal_parlay = evaluate_kalshi_tte_and_parlay_overpricing(0.45, tte_hours=6.0, leg_count=3)
    assert kal_parlay["parlay_overpricing_drag"] > 0.02
    assert kal_parlay["auto_quarantine_parlay"] is True

    lp = leap_tempered_likelihood_aggregation(0.50, [0.40, -0.10], temperature=1.0)
    assert lp["posterior_prob"] == pytest.approx(1.0 / (1.0 + math.exp(-0.30)), abs=1e-12)
    assert lp["loo_deltas"][0] > 0.0
    assert lp["loo_deltas"][1] < 0.0


def test_pillar_d_dare_and_traces_and_sniper_card_hooks() -> None:
    defer_res = evaluate_multiobjective_drift_retrain_agent(0.05, 0.25, drift_score=0.08, drift_threshold=0.15)
    assert defer_res["selected_action"] == "defer"
    ft_res = evaluate_multiobjective_drift_retrain_agent(0.40, 0.05, drift_score=0.25, drift_threshold=0.15)
    assert ft_res["selected_action"] == "fine_tune"
    assert set(ft_res["action_space"]) == set(DARE_ALLOWED_ACTIONS)

    tr = emit_traces_embedded_provenance_record("bib87_unit_check", {"x": 1, "y": "ok"}, parent_hashes=["b" * 64])
    assert len(tr["payload_sha256"]) == 64
    assert len(tr["provenance_sha256"]) == 64

    # Backward compatible standard candidate passes
    cand_ok = SniperCandidate(
        game_id="2026_14_BUF_LA",
        matchup="BUF @ LA",
        market="spread",
        selection="BUF -1.5",
        american_odds=-110,
        p_mean=0.585,
        p_low_90=0.545,
        p_high_90=0.625,
        market_fair_prob=0.525,
    )
    assert evaluate_sniper_candidate(cand_ok)["approved"] is True

    # JEV low confidence triggers escalation quarantine
    cand_esc = SniperCandidate(
        game_id="2026_14_BUF_LA",
        matchup="BUF @ LA",
        market="spread",
        selection="BUF -1.5",
        american_odds=-110,
        p_mean=0.585,
        p_low_90=0.545,
        p_high_90=0.625,
        market_fair_prob=0.525,
        jev_readout_confidence=0.72,
        jev_escalation_threshold=0.85,
    )
    v_esc = evaluate_sniper_candidate(cand_esc)
    assert v_esc["approved"] is False
    assert any(r.startswith("ESCALATE_JEV_LOW_CONFIDENCE") for r in v_esc["reasons"])

    # Arbitrage violation triggers quarantine
    cand_arb = SniperCandidate(
        game_id="2026_14_BUF_LA",
        matchup="BUF @ LA",
        market="spread",
        selection="BUF -1.5",
        american_odds=-110,
        p_mean=0.585,
        p_low_90=0.545,
        p_high_90=0.625,
        market_fair_prob=0.525,
        arbitrage_violation_max=0.09,
    )
    v_arb = evaluate_sniper_candidate(cand_arb)
    assert v_arb["approved"] is False
    assert any(r.startswith("QUARANTINE_FORECASTER_ARBITRAGE") for r in v_arb["reasons"])

    # Ungrounded extended reasoning tightens DropConnect CI
    cand_over = SniperCandidate(
        game_id="2026_14_BUF_LA",
        matchup="BUF @ LA",
        market="spread",
        selection="BUF -1.5",
        american_odds=-110,
        p_mean=0.60,
        p_low_90=0.542,
        p_high_90=0.65,
        market_fair_prob=0.525,
        jev_overreasoning_tokens=2048,
        jev_evidence_grounded=False,
    )
    v_over = evaluate_sniper_candidate(cand_over)
    assert v_over["overreasoning_haircut"] > 0.01
    assert v_over["approved"] is False


def test_bib87_receipt_jsonl_ringfence_and_ts_contracts() -> None:
    rec_path = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-12-08" / "bib87_expansion_verified_receipt.json"
    feed_path = REPO_ROOT / "brain" / "feeds" / "2026-12-08" / "bib87_jev_nba_markets_mlops_2026_12_08.jsonl"
    assert rec_path.is_file()
    assert feed_path.is_file()

    rec_bytes = rec_path.read_bytes()
    feed_bytes = feed_path.read_bytes()
    assert all(b <= 127 for b in rec_bytes)
    assert all(b <= 127 for b in feed_bytes)

    rec = json.loads(rec_bytes.decode("ascii"))
    assert rec["total_entries"] == 87
    assert rec["bib122_unified_total"] == 122
    assert rec["retracted_count"] == 0
    assert set(rec["gsi_clinical_ringfenced_ids"]) == set(GSI_CLINICAL_RINGFENCED_IDS)

    expected_status_counts = {
        "EXISTING_PYTHON_OR_TS_WIRED": 41,
        "GSI_CLINICAL_SEPARATED": 4,
        "UNTESTED - QUEUED FOR EVALUATION": 27,
        "WIRED_LIVE": 10,
        "WIRED_TS_REPAIRED": 5,
    }
    actual_counts: dict[str, int] = {}
    for entry in rec["entries"]:
        st = entry["status"]
        actual_counts[st] = actual_counts.get(st, 0) + 1
        for rel_mod in entry["wiredModules"]:
            assert (REPO_ROOT / rel_mod).is_file(), f"Missing wired module {rel_mod} for {entry['arxivId']}"
    assert actual_counts == expected_status_counts
    assert rec["status_counts"] == expected_status_counts

    feed_rows = [json.loads(line) for line in feed_bytes.decode("ascii").splitlines() if line.strip()]
    assert len(feed_rows) == 87
    assert all(r["production_weight"] == 0.0 for r in feed_rows)
    ring_rows = [r for r in feed_rows if r["ring_fenced"] == "GSI_CLINICAL_SEPARATED"]
    assert len(ring_rows) == 4
    assert all(len(r["wired_modules"]) == 0 for r in ring_rows)

    feed_by_arxiv = {r["arxiv_id"]: r for r in feed_rows}
    rec_by_base = {e["baseArxivId"]: e for e in rec["entries"]}
    for entry in rec["entries"]:
        fr = feed_by_arxiv[entry["arxivId"]]
        assert fr["status"] == entry["status"]
        assert fr["wired_modules"] == entry["wiredModules"]
        assert fr["production_weight"] == float(entry["productionWeight"])

    for contract_bid in ("2601.21981", "2609.08184", "2610.23506", "2610.39981"):
        mods = rec_by_base[contract_bid]["wiredModules"]
        assert "intelligence/ops/forecast_artifact_contracts.py" in mods
        assert "packages/types/src/forecast-artifact-contracts.ts" in mods

    ts_contracts = {
        "packages/data-ingestion/src/2609-06739v1-market-feed.ts": "dmochowskiProfitBiasDecomposition",
        "packages/data-ingestion/src/2602-16830v1-injury-risk.ts": "dmlPartiallingOutEffect",
        "packages/data-ingestion/src/2605-16066v1-calibration.ts": "weibullAftGoalSurvival",
        "packages/data-ingestion/src/2609-01337v1-calibration.ts": "leapLikelihoodAggregate",
        "packages/data-ingestion/src/2508-15956v1-market-feed.ts": "fitDynamicOddsGraphRatings",
    }
    for rel, symbol in ts_contracts.items():
        p = REPO_ROOT / rel
        raw = p.read_bytes()
        assert all(b <= 127 for b in raw), f"Non-ASCII byte in {rel}"
        assert symbol in raw.decode("ascii"), f"Missing symbol {symbol} in {rel}"

    # Golden cross-language parity anchors verified identically in TS Vitest specs
    dm_py = compute_dmochowski_profit_bias_decomposition(0.42, 0.68, 0.49, 10.0 / 11.0)
    lp_py = leap_tempered_likelihood_aggregation(0.50, [0.40, -0.10], 1.0)
    assert math.isclose(dm_py["expected_profit"], 0.25278181818181833, abs_tol=1e-12)
    assert math.isclose(lp_py["posterior_prob"], 0.574442516811659, abs_tol=1e-12)
    assert math.isclose(lp_py["loo_deltas"][0], 0.09942170429059904, abs_tol=1e-12)
    assert math.isclose(lp_py["loo_deltas"][1], -0.02424514330079297, abs_tol=1e-12)

    import shutil
    import subprocess

    node_bin = shutil.which("node")
    if node_bin:
        ver_proc = subprocess.run([node_bin, "-v"], capture_output=True, text=True)
        major = int(ver_proc.stdout.strip().lstrip("v").split(".")[0] or "0") if ver_proc.returncode == 0 else 0
        if major >= 22:
            js = (
                'import { dmochowskiProfitBiasDecomposition } from "./packages/data-ingestion/src/2609-06739v1-market-feed.ts";'
                'import { leapLikelihoodAggregate } from "./packages/data-ingestion/src/2609-01337v1-calibration.ts";'
                'console.log(JSON.stringify({dm: dmochowskiProfitBiasDecomposition(0.42, 0.68, 0.49), lp: leapLikelihoodAggregate(0.5, [0.4, -0.1])}));'
            )
            proc = subprocess.run(
                [node_bin, "--experimental-strip-types", "--input-type=module", "-e", js],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 0, proc.stderr
            ts_out = json.loads(proc.stdout.strip().splitlines()[-1])
            assert abs(ts_out["dm"]["expectedProfit"] - dm_py["expected_profit"]) < 1e-12
            assert abs(ts_out["lp"]["posteriorProb"] - lp_py["posterior_prob"]) < 1e-12
            assert abs(ts_out["lp"]["looDeltas"][0] - lp_py["loo_deltas"][0]) < 1e-12
            assert abs(ts_out["lp"]["looDeltas"][1] - lp_py["loo_deltas"][1]) < 1e-12

