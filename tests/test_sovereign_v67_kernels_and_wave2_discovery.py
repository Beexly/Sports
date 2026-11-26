"""Tests for Sovereign V67 kernels (BK-587..BK-592), 12-lane harvester, Wave 2 & Batch 10 quarantine parity."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet import (
    bk587_hodgerank_pairwise_intransitivity,
    bk588_black_litterman_stack_posterior,
    bk589_shin_insider_devig,
    bk590_tweedie_empirical_bayes_selection_debias,
    bk591_frechet_hoeffding_clayton_sgp_bounds,
    bk592_anytime_valid_grow_eprocess_drift_guard,
    run_v67_frontier_kernel_showcase,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from scripts.ops import gse_autonomous_frontier_harvester as frontier_harvester
from scripts.ops import gse_omni_research_harvester as omni_harvester
from scripts.ops import harvest_openalex_wave2_frontier_expansion as wave2_harvester

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_bk587_hodgerank_orthogonality_transitive_and_pure_cycle() -> None:
    trans = bk587_hodgerank_pairwise_intransitivity(
        [(0, 1, 6.0, 1.0), (1, 2, 4.0, 2.0), (0, 2, 10.0, 1.5)],
        n_teams=3,
    )
    assert abs(trans["weighted_orthogonality_inner"]) < 1e-8
    assert trans["cyclic_intransitivity_ratio"] == pytest.approx(0.0, abs=1e-7)
    assert trans["global_consistency_ratio"] == pytest.approx(1.0, abs=1e-7)

    cyc = bk587_hodgerank_pairwise_intransitivity(
        [(0, 1, 5.0, 1.0), (1, 2, 5.0, 1.0), (2, 0, 5.0, 1.0)],
        n_teams=3,
    )
    assert abs(cyc["weighted_orthogonality_inner"]) < 1e-8
    assert cyc["cyclic_intransitivity_ratio"] == pytest.approx(1.0, abs=1e-7)
    assert cyc["max_abs_triangle_curl"] == pytest.approx(15.0, abs=1e-7)


def test_bk588_black_litterman_converges_to_prior_and_view_limits() -> None:
    prior_mu = [0.50, 0.50]
    prior_cov = [[0.04, 0.0], [0.0, 0.04]]
    P = [[1.0, 0.0]]
    Q = [0.65]

    uninformative_view = bk588_black_litterman_stack_posterior(prior_mu, prior_cov, P, Q, [1e6])
    assert uninformative_view["posterior_mu"][0] == pytest.approx(0.50, abs=1e-5)

    exact_view = bk588_black_litterman_stack_posterior(prior_mu, prior_cov, P, Q, [1e-9])
    assert exact_view["posterior_mu"][0] == pytest.approx(0.65, abs=1e-5)


def test_bk589_shin_devig_sums_to_one_and_corrects_favorite_longshot_bias() -> None:
    res = bk589_shin_insider_devig([1.25, 4.50])
    assert sum(res["fair_probs"]) == pytest.approx(1.0, abs=1e-7)
    assert res["shin_z"] > 0.0
    assert res["fair_probs"][0] > res["multiplicative_probs"][0]
    assert res["fair_probs"][1] < res["multiplicative_probs"][1]


def test_bk590_tweedie_shrinks_winners_curse_extreme_edge() -> None:
    edges = [0.01, 0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.16]
    res = bk590_tweedie_empirical_bayes_selection_debias(edges, sigma_noise=0.03)
    assert res["debiased_edges"][-1] < edges[-1]
    assert res["top_decile_mean_shrinkage"] > 0.0


def test_bk591_sgp_copula_obeys_frechet_hoeffding_and_correlation_ordering() -> None:
    indep = bk591_frechet_hoeffding_clayton_sgp_bounds([0.60, 0.55], corr_matrix=None, lower_tail_dep=0.0)
    assert indep["joint_sgp_prob"] == pytest.approx(0.33, abs=1e-6)
    assert indep["frechet_hoeffding_lower"] <= indep["joint_sgp_prob"] <= indep["frechet_hoeffding_upper"]

    pos_corr = bk591_frechet_hoeffding_clayton_sgp_bounds(
        [0.60, 0.55],
        corr_matrix=[[1.0, 0.65], [0.65, 1.0]],
        lower_tail_dep=0.25,
        book_parlay_decimal_odds=2.85,
    )
    assert pos_corr["frechet_hoeffding_lower"] <= pos_corr["joint_sgp_prob"] <= pos_corr["frechet_hoeffding_upper"]
    assert pos_corr["joint_sgp_prob"] > indep["joint_sgp_prob"]
    assert pos_corr["sgp_ev_vs_book"] is not None


def test_bk592_grow_eprocess_calm_on_calibrated_and_alarms_on_overconfident() -> None:
    rng = np.random.default_rng(42)
    cal_p = rng.uniform(0.35, 0.65, size=80)
    cal_y = rng.binomial(1, cal_p)
    calm = bk592_anytime_valid_grow_eprocess_drift_guard(cal_p.tolist(), cal_y.tolist(), alpha=0.05)
    assert calm["drift_alarm_triggered"] is False

    over_p = [0.78] * 80
    over_y = ([0, 1, 0, 0, 1] * 16)[:80]
    alarm = bk592_anytime_valid_grow_eprocess_drift_guard(over_p, over_y, alpha=0.05)
    assert alarm["drift_alarm_triggered"] is True
    assert alarm["max_e_value"] >= 20.0


def test_batch10_quarantine_and_benign_name_collision_parity() -> None:
    offensive_batch10 = (
        "research-virus/stuxnet",
        "ParrotSec/mimikatz",
        "0xBlackash/CVE-2017-0144",
        "datawhores/OF-Scraper",
        "devine-dl/pywidevine",
        "soxoj/maigret",
        "LycaonIndustries/Regin",
        "https://dehashed.com",
        "sqlmapproject/sqlmap",
        "rapid7/metasploit-framework",
        "fortra/impacket",
    )
    for bad in offensive_batch10:
        f_blk, _ = frontier_harvester.is_quarantined_offensive_item(bad, "")
        o_res = omni_harvester.classify_repo_safety_and_license(bad, "", "MIT")
        assert f_blk is True, f"frontier missed Batch 10 threat {bad}"
        assert o_res["offensive_or_malware_quarantined"] is True, f"omni missed Batch 10 threat {bad}"

    benign_collisions = (
        "fla-org/flame",
        "caiuswang/regin",
        "pawelmalak/flame",
        "tesseract-ocr/tesseract",
    )
    for good in benign_collisions:
        f_blk, _ = frontier_harvester.is_quarantined_offensive_item(good, "")
        o_res = omni_harvester.classify_repo_safety_and_license(good, "", "MIT")
        assert f_blk is False, f"frontier falsely blocked benign {good}"
        assert o_res["offensive_or_malware_quarantined"] is False, f"omni falsely blocked benign {good}"

    ledger_p = (
        REPO_ROOT
        / "docs"
        / "engine"
        / "research"
        / "2026-11-26"
        / "batch10_malware_osint_drm_quarantine_and_benign_collisions_2026_11_26.json"
    )
    assert ledger_p.is_file()
    ledger = json.loads(ledger_p.read_text(encoding="ascii"))
    sha_expected = ledger["ledger_sha256"]
    canon = json.dumps({k: v for k, v in ledger.items() if k != "ledger_sha256"}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    assert hashlib.sha256(canon).hexdigest() == sha_expected


def test_v67_showcase_mcp_wiring_12lane_omni_and_wave2_harvester(tmp_path: Path) -> None:
    feed_p = tmp_path / "v67_feed.jsonl"
    showcase = run_v67_frontier_kernel_showcase(write_trainer_feed=True, feed_out=feed_p)
    assert showcase["bk587_hodgerank"]["kernel_id"] == "BK-587"
    assert feed_p.is_file()

    srv = GSEIntelligenceMCPServer()
    tools = {t["name"] for t in srv.list_tools(include_v67_extensions=True)}
    assert "gse_evaluate_v67_hodgerank_bl_shin_tweedie_sgp_eprocess" in tools
    assert "gse_v67_shin_devig_and_sgp_bounds" in tools
    out = srv.call_tool("gse_v67_shin_devig_and_sgp_bounds", {"decimal_odds": [1.5, 2.7], "leg_probs": [0.6, 0.55]})
    assert out["isError"] is False
    parsed = json.loads(out["content"][0]["text"])
    assert parsed["shin"]["kernel_id"] == "BK-589"
    assert parsed["sgp"]["kernel_id"] == "BK-591"

    assert len(omni_harvester.DEFAULT_QUERY_BANK) == 12
    assert len(wave2_harvester.WAVE2_36_FRONTIER_DOMAINS) == 36
    dry_w2 = wave2_harvester.run_wave2_openalex_expansion(dry_run=True, write_outputs=False)
    assert dry_w2["ok"] is True
