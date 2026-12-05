"""WS3 unit tests: Pooled Normalized-GCACI, HG-CRC N_min=30 pruning, e-process gate & Kelly wall."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path

import pytest
from offline_replay.pooled_gcaci import (
    WAVE3_EXPB_EMPIRICAL_SUMMARY,
    PooledNormalizedGCACI,
    SarcCpShrinkage,
    assert_disjoint,
    assign_weather_groups,
    e_process_recalibration_gate,
    recalibration_promotion_verdict,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_assert_disjoint_and_weather_grouping() -> None:
    """Enforce disjoint train/eval splits and non-timing-fragmented outdoor wind strata."""
    assert_disjoint(["g1", "g2"], ["g3", "g4"])
    with pytest.raises(ValueError, match="Disjoint split violation"):
        assert_disjoint(["g1", "g2"], ["g2", "g3"])

    assert assign_weather_groups("dome", 25.0) == ("global",)
    assert assign_weather_groups("closed", 20.0) == ("global",)
    assert assign_weather_groups("fixed-translucent", 22.0) == ("global",)
    assert assign_weather_groups("outdoors", 4.0) == ("global", "outdoor")
    assert assign_weather_groups("outdoors", 12.0) == ("global", "outdoor", "wind_10_14")
    assert assign_weather_groups("outdoors", 18.0) == ("global", "outdoor", "wind_15+")


def test_pooled_gcaci_hg_crc_pruning_floor_and_group_average() -> None:
    """Route windy cells < 30 observations to `outdoor`, then average active groups cleanly."""
    gcaci = PooledNormalizedGCACI(alpha=0.10, gamma=0.05, n_min=30, init_q=1.60)
    gcaci.theta["global"] = 1.50
    gcaci.theta["outdoor"] = 1.70
    gcaci.theta["wind_15+"] = 2.20

    # Counts = 0 (< 30): wind_15+ must prune to outdoor -> active groups (global, outdoor)
    b_pruned = gcaci.predict_band(y_hat=3.0, scale_hat=10.0, roof="outdoors", wind_mph=19.0)
    assert b_pruned.pruned_to_outdoor is True
    assert b_pruned.active_groups == ("global", "outdoor")
    assert math.isclose(b_pruned.q_t, (1.50 + 1.70) / 2.0, rel_tol=1e-12)

    # After 30 wind_15+ observations, wind_15+ un-prunes cleanly
    gcaci.counts["wind_15+"] = 30
    b_full = gcaci.predict_band(y_hat=3.0, scale_hat=10.0, roof="outdoors", wind_mph=19.0)
    assert b_full.pruned_to_outdoor is False
    assert b_full.active_groups == ("global", "outdoor", "wind_15+")
    assert math.isclose(b_full.q_t, (1.50 + 1.70 + 2.20) / 3.0, rel_tol=1e-12)


def test_wave3_expb_gate_stays_bypassed_and_sarc_kappa_sensitivity() -> None:
    """Pin Wave 3 Exp B values: Reliability 0.00128 < 0.00146 and E=0.88 -> BYPASSED."""
    assert WAVE3_EXPB_EMPIRICAL_SUMMARY["reliability"] == 0.00128
    assert WAVE3_EXPB_EMPIRICAL_SUMMARY["resolution"] == 0.00981
    assert WAVE3_EXPB_EMPIRICAL_SUMMARY["gate_verdict"] == "BYPASSED"
    assert WAVE3_EXPB_EMPIRICAL_SUMMARY["reachable_from_reliability_alone"] is False

    # Measured Wave 3 Exp B replay: E = 0.88, dBrier = +0.00007 -> strictly BYPASSED
    assert e_process_recalibration_gate(0.23986, 0.23993, 0.88) is False
    assert recalibration_promotion_verdict(0.23986, 0.23993, 0.88) == "BYPASSED"
    # Two consecutive failed windows (E < 1 AND dBrier >= 0) trigger removal
    assert (
        recalibration_promotion_verdict(
            0.23986, 0.23993, 0.88, consecutive_failed_windows=2
        )
        == "REMOVE"
    )

    # PROMOTE iff E >= 20 AND dBrier <= -0.0005
    assert e_process_recalibration_gate(0.2400, 0.2394, 20.0) is True
    assert recalibration_promotion_verdict(0.2400, 0.2394, 20.0) == "PROMOTE"
    assert e_process_recalibration_gate(0.2400, 0.2396, 50.0) is False  # dBrier too small
    assert e_process_recalibration_gate(0.2400, 0.2350, 19.9) is False  # E < 20

    stiff = SarcCpShrinkage(alpha=0.10, kappa=200.0)
    tuned = SarcCpShrinkage(alpha=0.10, kappa=50.0)
    for err in [0.9, 1.1, 1.3, 1.4, 1.6, 1.8]:
        stiff.update(norm_err=err, roof="outdoors", wind_mph=17.0)
        tuned.update(norm_err=err, roof="outdoors", wind_mph=17.0)
    assert tuned.predict_quantile(roof="outdoors", wind_mph=17.0) < stiff.predict_quantile(
        roof="outdoors", wind_mph=17.0
    )


def test_aci_kelly_architectural_wall_and_eval_artifact() -> None:
    """Assert ACI width/bands never touch Kelly sizing and 2022-2025 eval clears targets."""
    offline_dir = REPO_ROOT / "offline_replay"
    for py_path in offline_dir.glob("*.py"):
        tree = ast.parse(py_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                assert "kelly" not in node.name.lower()
                for arg in node.args.args + node.args.kwonlyargs:
                    assert "kelly" not in arg.arg.lower()

    eval_json = REPO_ROOT / "data" / "calibration" / "ws3_pooled_gcaci_eval_2022_2025.json"
    assert eval_json.is_file()
    payload = json.loads(eval_json.read_text(encoding="utf-8"))
    assert payload["zero_market_inputs"] is True
    assert payload["weather_conditioning"] == "conditional_on_observed_game_weather"
    assert payload["e_process_gate_checks"]["wave3_observed_E0_88_dBrier_p00007_promote"] is False
    assert payload["e_process_gate_checks"]["wave3_observed_verdict"] == "BYPASSED"

    gcaci_eval = payload["disjoint_eval_2022_2025"]["pooled_normalized_gcaci"]
    assert 0.89 <= gcaci_eval["global"]["coverage"] <= 0.94
    assert 0.88 <= gcaci_eval["wind_10+"]["coverage"] <= 0.95
    assert 0.88 <= gcaci_eval["wind_10_14"]["coverage"] <= 0.95
    assert 0.88 <= gcaci_eval["wind_15+"]["coverage"] <= 0.95
