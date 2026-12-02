"""Tests for NFL Big Data Bowl 2027 Pass-Set Distance & 10 Hz kinematics prototype."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import bdb2027_pass_set_distance_prototype as bdb  # noqa: E402


def test_frechet_identity_and_collapse_degradation() -> None:
    ideal = [(0.0, 0.0), (-0.4, -0.5), (-0.8, -1.1), (-1.2, -1.6)]
    same = bdb.discrete_frechet_pass_set_distance(ideal, ideal)
    assert same["frechet_distance_yds"] == 0.0
    assert same["curve_similarity"] == 1.0

    blown = [(0.0, 0.0), (0.3, -0.2), (1.1, 0.4), (2.2, 0.9)]
    degraded = bdb.discrete_frechet_pass_set_distance(blown, ideal)
    assert degraded["frechet_distance_yds"] > 2.0
    assert degraded["curve_similarity"] < 0.4


def test_pocket_anchor_efficiency_matches_engine_baselines_and_fails_closed() -> None:
    assert bdb.pocket_anchor_efficiency(1.82) == 0.5211
    assert bdb.pocket_anchor_efficiency(2.08) == 0.4526
    with pytest.raises(ValueError):
        bdb.pocket_anchor_efficiency(1.5, pocket_radius_yds=0.0)
    with pytest.raises(ValueError):
        bdb.pocket_anchor_efficiency(-0.1)


def test_combine_to_field_transfer_ranks_elite_anchor_above_collapse() -> None:
    ideal_ol = [(0.0, 0.0), (-0.4, -0.6), (-0.9, -1.2), (-1.3, -1.7)]
    wide_arc_rusher = [(1.5, 0.5), (2.2, -0.4), (2.6, -1.6), (2.1, -2.9), (1.0, -3.5)]
    short_bull_rusher = [(0.5, 0.5), (0.3, -0.3), (0.1, -1.2), (0.0, -2.0)]

    elite = bdb.combine_to_field_transfer_score(
        combine_10hz_lat_accel=4.35,
        observed_ol_xy=ideal_ol,
        ideal_ol_xy=ideal_ol,
        rusher_xy=wide_arc_rusher,
        depth_conceded_2_5s=1.10,
        getoff_sec=0.83,
    )
    collapsed = bdb.combine_to_field_transfer_score(
        combine_10hz_lat_accel=3.10,
        observed_ol_xy=[(0.0, 0.0), (0.4, -0.2), (1.0, 0.6), (1.8, 1.3)],
        ideal_ol_xy=ideal_ol,
        rusher_xy=short_bull_rusher,
        depth_conceded_2_5s=3.40,
        getoff_sec=0.72,
    )

    assert elite["pass_set_distance_index"] > collapsed["pass_set_distance_index"] + 30.0
    assert elite["pocket_hold_label"] == "ELITE ANCHOR"
    assert collapsed["pocket_hold_label"] == "COLLAPSE RISK"
