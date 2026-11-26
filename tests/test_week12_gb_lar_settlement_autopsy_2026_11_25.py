"""Deterministic verification tests for Week 12 Wednesday GB@LAR 11/25 settlement & autopsy."""
from __future__ import annotations

import json

from scripts.ops.settle_week12_wed_gb_lar_2026_11_25 import (
    AUTOPSY_MD_OUT,
    BRAIN_FEED_OUT,
    OFFICIAL_CARD_PATH,
    SETTLEMENT_JSON_OUT,
    run_settlement,
)


def test_week12_wed_gb_lar_settlement_math_and_lenses() -> None:
    rep = run_settlement(fetch_espn=False, write=False)
    sc = rep["official_scorecard"]

    assert sc["singles"]["record"] == "3-7"
    assert abs(sc["singles"]["units_risked"] - 8.0) < 1e-6
    assert abs(sc["singles"]["net_units"] - (-2.9339)) < 0.001

    assert sc["parlays"]["record"] == "2-2"
    assert abs(sc["parlays"]["units_risked"] - 3.25) < 1e-6
    assert abs(sc["parlays"]["net_units"] - 0.50) < 1e-6

    assert sc["combined"]["record"] == "5-9"
    assert abs(sc["combined"]["units_risked"] - 11.25) < 1e-6
    assert abs(sc["combined"]["net_units"] - (-2.4339)) < 0.001

    # Anchor type split
    by_anchor = sc["parlays_by_anchor_type"]
    assert by_anchor["game_env_total_under"]["record"] == "2-0"
    assert abs(by_anchor["game_env_total_under"]["net_units"] - 2.25) < 1e-6
    assert by_anchor["player_volume_over"]["record"] == "0-2"
    assert abs(by_anchor["player_volume_over"]["net_units"] - (-1.75)) < 1e-6

    # Full 72-prop board reconciliation
    board = rep["dk_72_prop_board_audit"]
    assert board["total_board_props"] == 72
    assert board["modeled_dossier_props"]["count"] == 56
    assert board["modeled_dossier_props"]["wins"] == 20
    assert board["modeled_dossier_props"]["losses"] == 36
    assert board["sniper_stage5_eligible_props"]["count"] == 6
    assert board["sniper_stage5_eligible_props"]["wins"] == 1
    assert board["sniper_stage5_eligible_props"]["losses"] == 5
    assert board["unmodeled_props"]["count"] == 16
    assert board["unmodeled_props"]["kicking_fg_and_pts_overs_hit"] == 4

    # V65 outperformed V61 on this game's moneyline probability
    mc = rep["model_architecture_head_to_head"]
    assert mc["v65_walkforward_oos"]["brier"] < mc["v61_dossier_sim"]["brier"]
    assert mc["v65_walkforward_oos"]["brier"] < mc["v61_official_card"]["brier"]


def test_immutable_pre_kickoff_card_and_outputs_present() -> None:
    card = json.loads(OFFICIAL_CARD_PATH.read_text(encoding="utf-8"))
    for p in card["official_tracked_single_confidence_picks"]:
        assert p["result"] == "PENDING"
    for p in card["official_tracked_giveaway_x_high_conf_parlays"]:
        assert p["result"] == "PENDING"

    assert SETTLEMENT_JSON_OUT.is_file()
    assert AUTOPSY_MD_OUT.is_file()
    assert BRAIN_FEED_OUT.is_file()
    SETTLEMENT_JSON_OUT.read_text(encoding="ascii")
    AUTOPSY_MD_OUT.read_text(encoding="ascii")
    BRAIN_FEED_OUT.read_text(encoding="ascii")
