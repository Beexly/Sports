"""Unit tests for Sovereign V68 Verification, Conformal Seasonal Pools & Travel Engine (BK-593..BK-598)."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pytest

from intelligence.governance import write_trainer_feed_jsonl
from intelligence.kernels.sovereign_v68_verification_csp_yates_siegert_travel import (
    bk593_siegert_generalized_score_decomposition,
    bk594_yates_sanders_spiegelhalter_brier_audit,
    bk595_merkle_flores_logscore_model_comparison,
    bk596_manokhin_conformal_seasonal_pools,
    bk597_sportrxiv1087_intercontinental_travel_prior,
    bk598_wilks_jolliffe_armstrong_verification_and_selector,
    run_v68_verification_csp_travel_showcase,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[1]
SYNTHESIS_DOC = (
    REPO_ROOT
    / "docs"
    / "arxiv-program"
    / "research"
    / "2026-11-26"
    / "FORECAST-VERIFICATION-CSP-SPORTRX1087-AND-ARMSTRONG-SYNTHESIS-2026-11-26.md"
)
V68_FEED_PATH = (
    REPO_ROOT
    / "brain"
    / "feeds"
    / "2026-11-26"
    / "trainer_feed_v68_verification_csp_travel_armstrong_wilks_2026_11_26.jsonl"
)


def test_bk593_siegert_generalized_identity_brier_log_crps() -> None:
    rng = np.random.default_rng(20261126)
    p = np.clip(rng.beta(2.0, 2.0, size=140), 0.05, 0.95)
    y = rng.binomial(1, p)

    for score_type in ("brier", "log"):
        for recal in ("binning", "logistic"):
            res = bk593_siegert_generalized_score_decomposition(
                p.tolist(), y.tolist(), score_type=score_type, recalibration=recal
            )
            assert res["siegert_identity_residual"] < 1e-10
            assert res["uncertainty"] > 0.0

    ens = p[:, None] + rng.normal(0.0, 0.25, size=(140, 15))
    cont_y = p + rng.normal(0.0, 0.20, size=140)
    crps_res = bk593_siegert_generalized_score_decomposition(ens.tolist(), cont_y.tolist(), score_type="crps")
    assert crps_res["siegert_identity_residual"] < 1e-10
    assert crps_res["score"] > 0.0


def test_bk594_yates_exact_partition_and_spiegelhalter_calibration() -> None:
    rng = np.random.default_rng(1087)
    p = np.clip(rng.uniform(0.15, 0.85, size=250), 0.15, 0.85)
    y = rng.binomial(1, p)
    good = bk594_yates_sanders_spiegelhalter_brier_audit(p.tolist(), y.tolist())
    assert good["yates_identity_residual"] < 1e-10
    assert 0.5 < good["roc_auc"] <= 1.0
    assert good["calibrated_at_05"] is True

    # Severely overconfident forecasts should fail Spiegelhalter H0 calibration
    bad_p = [0.95 if i % 2 == 0 else 0.05 for i in range(120)]
    bad_y = [0 if i % 3 == 0 else 1 for i in range(120)]
    bad = bk594_yates_sanders_spiegelhalter_brier_audit(bad_p, bad_y)
    assert bad["yates_identity_residual"] < 1e-10
    assert bad["calibrated_at_05"] is False


def test_bk595_merkle_flores_handles_missing_forecasts_and_vuong_preference() -> None:
    rng = np.random.default_rng(42)
    true_p = np.clip(rng.beta(0.7, 0.7, size=220), 0.05, 0.95)
    y = rng.binomial(1, true_p)
    noisy_b = [None if i % 10 == 0 else 0.50 for i in range(220)]
    res = bk595_merkle_flores_logscore_model_comparison(true_p.tolist(), y.tolist(), forecasts_b=noisy_b)
    assert res["vuong_comparison"] is not None
    assert res["vuong_comparison"]["n_shared"] == 198
    assert res["vuong_comparison"]["preferred_forecaster"] == "FORECASTER_A"


def test_bk596_manokhin_csp_adaptive_weight_and_coverage() -> None:
    rng = np.random.default_rng(2605)
    t = np.arange(60, dtype=np.float64)
    hist = 24.0 + 4.0 * np.sin(2.0 * math.pi * t / 4.0) + rng.normal(0.0, 0.9, size=60)
    fut = 24.0 + 4.0 * np.sin(2.0 * math.pi * np.arange(60, 64) / 4.0) + rng.normal(0.0, 0.9, size=4)

    csp_seas = bk596_manokhin_conformal_seasonal_pools(
        hist.tolist(), season_period=4, horizon=4, alpha=0.10, adaptive=True, actual_future=fut.tolist()
    )
    assert csp_seas["seasonal_pool_weight"] > 0.0
    assert csp_seas["evaluation"] is not None
    assert csp_seas["evaluation"]["mean_crps"] >= 0.0

    # Non-seasonal series falls back automatically to pure residual pool (weight = 0.0)
    csp_non = bk596_manokhin_conformal_seasonal_pools(hist.tolist(), season_period=1, horizon=2, adaptive=True)
    assert csp_non["seasonal_pool_weight"] == 0.0


def test_bk597_sportrxiv1087_travel_separates_fatigue_and_flags_caution() -> None:
    melb_short = bk597_sportrxiv1087_intercontinental_travel_prior(
        15.0, 17.0, direction="west", recovery_nights=1.15, arrival_strategy="short_stay", origin_body_clock_kickoff_hour=21.0
    )
    melb_early = bk597_sportrxiv1087_intercontinental_travel_prior(
        15.0, 17.0, direction="west", recovery_nights=7.0, arrival_strategy="early_acclimation", origin_body_clock_kickoff_hour=21.0
    )
    assert melb_short["journey_fatigue_load"] > melb_early["journey_fatigue_load"]
    assert -0.08 <= melb_short["delta_epa_per_play"] < melb_early["delta_epa_per_play"] <= 0.0
    assert melb_short["causal_attribution_caution"] is True
    assert melb_short["case_study_small_n_warning"] is True


def test_bk598_wilks_armstrong_mcp_tools_and_feed_integrity() -> None:
    res = bk598_wilks_jolliffe_armstrong_verification_and_selector(
        probs_matrix=[[0.7, 0.2, 0.1], [0.1, 0.6, 0.3], [0.1, 0.2, 0.7], [0.6, 0.3, 0.1]],
        obs_categories=[0, 1, 2, 0],
        binary_probs=[0.8, 0.7, 0.2, 0.1, 0.85, 0.15, 0.75, 0.25],
        binary_obs=[1, 1, 0, 0, 1, 0, 1, 0],
        ensemble_pit_values=np.linspace(0.05, 0.95, 100).tolist(),
        expected_structural_change="large",
        causal_knowledge="high",
        n_diverse_models=4,
    )
    assert res["rps_verification"]["rpss"] > 0.0
    assert res["binary_skill_verification"]["peirce_pss"] > 0.5
    assert res["pit_rank_histogram"]["diagnosis"] == "WELL_CALIBRATED"
    assert res["armstrong_selector"]["recommended_method"] == "CAUSAL_ECONOMETRIC_OR_RULE_BASED"
    assert "LARGE_CHANGE_AVOID_PURE_EXTRAPOLATION" in res["armstrong_selector"]["warnings"]

    showcase = run_v68_verification_csp_travel_showcase()
    assert showcase["kernels"] == ["BK-593", "BK-594", "BK-595", "BK-596", "BK-597", "BK-598"]

    # MCP compatibility: default extensions preserved (120 with all v61..v68_trap), +2 with v68_verification (122)
    srv = GSEIntelligenceMCPServer()
    base_120 = srv.list_tools(
        include_v61_extensions=True,
        include_v62_extensions=True,
        include_v63_extensions=True,
        include_v64_extensions=True,
        include_v65_extensions=True,
        include_v66_extensions=True,
        include_v66_props_extensions=True,
        include_openalex_extensions=True,
        include_v67_extensions=True,
        include_v68_research_extensions=True,
        include_v68_trap_radar_extensions=True,
    )
    assert len(base_120) == 120
    full_122 = srv.list_tools(
        include_v61_extensions=True,
        include_v62_extensions=True,
        include_v63_extensions=True,
        include_v64_extensions=True,
        include_v65_extensions=True,
        include_v66_extensions=True,
        include_v66_props_extensions=True,
        include_openalex_extensions=True,
        include_v67_extensions=True,
        include_v68_research_extensions=True,
        include_v68_trap_radar_extensions=True,
        include_v68_verification_extensions=True,
    )
    assert len(full_122) == 122

    call_out = srv.call_tool("gse_evaluate_v68_verification_csp_travel", {"seed": 20261126})
    assert call_out["isError"] is False
    parsed = json.loads(call_out["content"][0]["text"])
    assert parsed["ok"] is True
    assert parsed["kernels"] == ["BK-593", "BK-594", "BK-595", "BK-596", "BK-597", "BK-598"]

    assert SYNTHESIS_DOC.is_file()
    SYNTHESIS_DOC.read_text(encoding="ascii")

    # Verify trainer feed file exists, is pure ASCII, and contains SHA-256 hashes
    if not V68_FEED_PATH.is_file():
        write_trainer_feed_jsonl([{"schema": "gse.v68.verification.v1", "summary": showcase}], V68_FEED_PATH, REPO_ROOT)
    feed_text = V68_FEED_PATH.read_text(encoding="ascii")
    lines = [ln for ln in feed_text.splitlines() if ln.strip()]
    assert len(lines) >= 6
    for ln in lines:
        obj = json.loads(ln)
        assert "content_sha256" in obj
        canon = json.dumps({k: v for k, v in obj.items() if k != "content_sha256"}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
        assert hashlib.sha256(canon).hexdigest() == obj["content_sha256"]
