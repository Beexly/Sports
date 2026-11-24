"""
Phase 66 (BK-175..BK-178) TDD Suite:
Motif 6-Item X Synthesis Empirical Reproduction & Falsification Lab +
32-Team 2026 Week 12 Streaming DST Rankings (@HaydenWinks W8b).
"""
from __future__ import annotations

import pytest

from intelligence.models.phase66_motif_6item_synthesis_falsifier_lab import (
    run_motif_6item_falsifier_lab,
)

VALID_VERDICTS = {"SURVIVOR", "ADAPTED", "PARTIAL_PROVENANCE", "KILLED", "STARVED"}


def test_motif_6item_synthesis_empirical_falsifier_lab_and_week12_dst_board():
    res = run_motif_6item_falsifier_lab()
    assert res["n_studies"] == 6
    studies = {s["study_id"]: s for s in res["studies"]}
    expected_ids = {
        "STUDY_1_EVANS_JSN_HIGGINS_RECEIVER_EXTREMUM_3WAY",
        "STUDY_2_CHICAGO_DEFENSE_WK8_BLITZ_SUBSTITUTION_CONVERGENCE",
        "STUDY_3_NFLSIM_NET_LUCKY_WINS_AND_SOS_TURN_CONVERGENCE",
        "STUDY_4_PATTON_COMPLETION_AIR_YAC_AND_QB_PRESSURE_SENSITIVITY",
        "STUDY_5_FANTASYPTS_PRECONTACT_YBC_AND_SEATTLE_2WAY_RUN_DEF",
        "STUDY_6_TEJF_WAS_NICKEL_AND_GRIDIRON_26ROW_DRIVE_START_AUDIT",
    }
    assert set(studies.keys()) == expected_ids
    for sid, st in studies.items():
        assert st["verdict"] in VALID_VERDICTS, f"Invalid verdict on {sid}: {st['verdict']}"
        assert st["sample_size"] > 0, f"Zero sample size on {sid}"
        assert len(st["empirical_findings"]) > 0

    # Verify Study 1 excludes trick-play QBs on the receiver extremum board
    s1_positions = set(studies["STUDY_1_EVANS_JSN_HIGGINS_RECEIVER_EXTREMUM_3WAY"]["top_board_positions"])
    assert "QB" not in s1_positions

    # Verify Study 6 confirms 26-row 2026 Drive Start (NYG 37.3 top, BAL 23.1 bottom)
    s6 = studies["STUDY_6_TEJF_WAS_NICKEL_AND_GRIDIRON_26ROW_DRIVE_START_AUDIT"]
    assert s6["empirical_findings"]["verified_drive_start_rows"] == 26
    assert s6["empirical_findings"]["nyg_top_drive_start"] == pytest.approx(37.3)
    assert s6["empirical_findings"]["bal_bottom_drive_start"] == pytest.approx(23.1)

    # Verify 32-team 2026 Week 12 Streaming DST Rankings (@HaydenWinks W8b) wire Track-1 opp projected points
    dst = res["week12_2026_dst_rankings"]
    assert len(dst) == 32
    assert dst[0]["proj_dst_fantasy_pts_track1"] >= dst[-1]["proj_dst_fantasy_pts_track1"]
    active_opp_pts = [r["opp_proj_pts_track1"] for r in dst if r["week12_opponent"] != "BYE"]
    assert max(active_opp_pts) - min(active_opp_pts) > 3.0
