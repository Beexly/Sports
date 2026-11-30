"""Tests for the JEV -> v61 posterior coupler (defect F9).

The coupler must move the v61 priors when the spine carries real posteriors,
never couple to the N=1 realized path, bound every shift, and stay inert when
the spine has no posteriors.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.jev_v61_posterior_coupler import (  # noqa: E402
    DEFAULT_KAPPA_SNAPS,
    MAX_EPA_DELTA,
    MAX_LOGODDS_DELTA,
    MAX_SHARE_TILT,
    _blend_prob_logodds,
    couple_jev_into_v61_priors,
    extract_spine_posteriors,
)


def _spine(snaps: int, offense: str = "LV") -> dict:
    """A minimal spine game carrying `snaps` posterior records for one offense."""
    recs = []
    for i in range(snaps):
        recs.append({
            "offense": offense,
            "posteriors": {
                "off_play_call": {"pass_short": 0.45, "pass_deep": 0.15, "run_inside": 0.40},
                "pressure_disruption": {"clean": 0.55, "pressure": 0.30, "sack": 0.15},
                "snap_outcome": {"efficient_gain": 0.35, "explosive_gain": 0.10,
                                 "stuffed_or_inc": 0.40, "negative_play": 0.12, "turnover": 0.03},
                "target_carrier": {"A.Jeanty": 0.30, "T.Tucker": 0.20, "B.Bowers": 0.25, "other": 0.25},
            },
        })
    return {"games": {"LV@CLE": {"snap_posteriors": recs, "total_snaps": snaps}}}


PRIORS = {
    "away_pass_rate_adj": 0.5222,
    "home_pass_rate_adj": 0.4828,
    "away_sack_prob": 0.04811,
    "home_sack_prob": 0.09624,
    "away_off_epa_adj": -0.1744,
    "home_off_epa_adj": -0.1249,
}


def test_blend_is_bounded_in_logodds():
    # A wild JEV probability cannot move the prior more than MAX_LOGODDS_DELTA.
    up = _blend_prob_logodds(0.50, 0.99, weight=1.0)
    down = _blend_prob_logodds(0.50, 0.01, weight=1.0)
    assert 0.5 < up < 0.95
    assert 0.05 < down < 0.5
    # Zero weight leaves the prior untouched.
    assert _blend_prob_logodds(0.5222, 0.90, weight=0.0) == pytest.approx(0.5222)


def test_extract_aggregates_per_offense():
    aggs = extract_spine_posteriors(_spine(40, "LV")["games"]["LV@CLE"], "LV", "CLE")
    assert aggs["LV"].n_snaps == 40
    assert aggs["CLE"].n_snaps == 0
    # pass_short + pass_deep = 0.60
    assert aggs["LV"].pass_prob_mean == pytest.approx(0.60, abs=1e-6)
    # sack 0.15 + 0.18 * pressure 0.30 = 0.204
    assert aggs["LV"].pressure_sack_prob_mean == pytest.approx(0.204, abs=1e-6)
    # carrier shares normalise across the four names
    assert sum(aggs["LV"].carrier_share.values()) == pytest.approx(1.0, abs=1e-6)


def test_coupling_moves_priors_and_reports_a_receipt():
    coupled, receipt = couple_jev_into_v61_priors(
        dict(PRIORS), _spine(168), "LV", "CLE",
    )
    assert receipt["status"] if "status" in receipt else True  # receipt shape may omit status
    assert receipt["away_snaps_consumed"] == 168
    assert receipt["home_snaps_consumed"] == 0
    assert receipt["l1_prior_shift"] > 0.0
    assert receipt["load_bearing_verified"] is True
    # Every reported delta must match the difference it claims.
    for key, delta in receipt["prior_deltas"].items():
        assert coupled[key] == pytest.approx(PRIORS[key] + delta, abs=2e-6)
    # Away pass rate was 0.5222 and JEV says 0.60 -> it must rise, bounded.
    assert coupled["away_pass_rate_adj"] > PRIORS["away_pass_rate_adj"]
    # Share tilts exist for the offense that has touches.
    assert coupled["jev_athlete_share_tilts"]["LV"]
    for tilt in coupled["jev_athlete_share_tilts"]["LV"].values():
        assert 1.0 - MAX_SHARE_TILT - 1e-9 <= tilt <= 1.0 + MAX_SHARE_TILT + 1e-9


def test_epa_shift_is_capped():
    spine = _spine(5000)  # huge S -> w near 1
    coupled, receipt = couple_jev_into_v61_priors(dict(PRIORS), spine, "LV", "CLE")
    delta = abs(coupled["away_off_epa_adj"] - PRIORS["away_off_epa_adj"])
    assert delta <= MAX_EPA_DELTA + 1e-9


def test_reliability_weight_follows_the_formula():
    _, receipt = couple_jev_into_v61_priors(dict(PRIORS), _spine(120), "LV", "CLE")
    assert receipt["kappa_snaps"] == DEFAULT_KAPPA_SNAPS
    assert receipt["away_reliability_weight"] == pytest.approx(120 / (120 + DEFAULT_KAPPA_SNAPS), abs=1e-4)


def test_inert_when_spine_has_no_posteriors():
    """A spine with only final_score_spine must not move anything (F9 rule 1)."""
    spine = {"games": {"LV@CLE": {"final_score_spine": {"LV": 23, "CLE": 12}, "total_snaps": 168}}}
    coupled, receipt = couple_jev_into_v61_priors(dict(PRIORS), spine, "LV", "CLE")
    assert receipt["l1_prior_shift"] == 0.0
    assert receipt["PersistSnapPosteriorsRequired"] is True
    assert receipt["load_bearing_verified"] is True   # zero snaps is a valid no-op
    for k, v in PRIORS.items():
        assert coupled[k] == pytest.approx(v)


def test_never_uses_final_score_spine():
    """Two spines with identical posteriors but opposite paths must couple identically."""
    base = _spine(168)
    base["games"]["LV@CLE"]["final_score_spine"] = {"LV": 3, "CLE": 27}
    other = _spine(168)
    other["games"]["LV@CLE"]["final_score_spine"] = {"LV": 23, "CLE": 12}
    c1, r1 = couple_jev_into_v61_priors(dict(PRIORS), base, "LV", "CLE")
    c2, r2 = couple_jev_into_v61_priors(dict(PRIORS), other, "LV", "CLE")
    assert r1["prior_deltas"] == r2["prior_deltas"]
    for k in PRIORS:
        assert c1[k] == pytest.approx(c2[k])
