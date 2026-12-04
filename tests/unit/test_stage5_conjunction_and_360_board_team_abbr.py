"""Unit tests for Stage-5 conjunction gate fail-closed checks and 360 board dynamic Pinnacle snapshot."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import numpy as np

from intelligence.gates.sniper_stage5_conjunction_gate import (
    build_sniper_and_research_cards,
    check_postmortem_structural_guards,
)
from scripts.ops import build_game_boards_360


def test_stage5_gate_fails_closed_on_zero_and_nan_calibrated_prob() -> None:
    for bad_prob in (0.0, float("nan")):
        for fam in ("", "receiving_yards"):
            cand = {
                "id": f"PROP_{bad_prob}_{fam or 'empty'}",
                "matchup": "CIN@CLE",
                "player": "Ja'Marr Chase",
                "market": "receiving_yards",
                "market_family": fam,
                "direction": "OVER",
                "line": 78.5,
                "sim_mean": 88.0,
                "calibrated_prob": bad_prob,
                "market_fair_prob": 0.50,
                "wilson_lower_90": 0.55,
                "edge_vs_market": 0.08,
                "publishAllowed": True,
            }
            guard_res = check_postmortem_structural_guards(cand)
            assert guard_res["publishAllowed"] is False
            assert guard_res["decision"] == "PASS_SUB_50_CALIBRATED_PROB"

            bundle = build_sniper_and_research_cards([], [cand], {})
            assert bundle["sniper_card"] == []
            assert bundle["standard_card"] == []
            assert len(bundle["research_lean_log"]) == 1
            assert bundle["research_lean_log"][0]["publishAllowed"] is False
            assert bundle["research_lean_log"][0]["decision"] == "PASS_SUB_50_CALIBRATED_PROB"

    nan_side = {
        "id": "SIDE_NAN",
        "matchup": "CIN@CLE",
        "market_family": "side",
        "period": "full_spread",
        "calibrated_prob": float("nan"),
        "market_fair_prob": 0.50,
        "wilson_lower_90": 0.55,
        "edge_vs_market": 0.08,
        "publishAllowed": True,
    }
    side_bundle = build_sniper_and_research_cards([nan_side], [], {})
    assert side_bundle["sniper_card"] == []
    assert side_bundle["standard_card"] == []
    assert side_bundle["research_lean_log"][0]["publishAllowed"] is False


def test_stage5_gate_default_enforces_max_one_play_per_game() -> None:
    n_worlds = 2000
    hv1 = np.zeros(n_worlds, dtype=float)
    hv1[:1200] = 1.0
    hv2 = np.zeros(n_worlds, dtype=float)
    hv2[600:1800] = 1.0

    props = [
        {
            "id": "CIN_CLE_P1",
            "matchup": "CIN@CLE",
            "player": "Ja'Marr Chase",
            "market": "rec_yds",
            "market_family": "receiving_yards",
            "direction": "OVER",
            "line": 79.5,
            "sim_mean": 92.0,
            "calibrated_prob": 0.64,
            "market_fair_prob": 0.52,
            "wilson_lower_90": 0.60,
            "edge_vs_market": 0.12,
            "publishAllowed": True,
        },
        {
            "id": "CIN_CLE_P2",
            "matchup": "CIN@CLE",
            "player": "Chase Brown",
            "market": "rush_yds",
            "market_family": "rushing_yards",
            "direction": "OVER",
            "line": 62.5,
            "sim_mean": 74.0,
            "calibrated_prob": 0.62,
            "market_fair_prob": 0.52,
            "wilson_lower_90": 0.58,
            "edge_vs_market": 0.10,
            "publishAllowed": True,
        },
    ]
    bundle = build_sniper_and_research_cards([], props, {"CIN_CLE_P1": hv1, "CIN_CLE_P2": hv2})
    published = [c for c in bundle["sniper_card"] + bundle["standard_card"] if c["matchup"] == "CIN@CLE"]
    assert len(published) == 1
    assert published[0]["id"] == "CIN_CLE_P1"
    logged = {c["id"]: c for c in bundle["research_lean_log"]}
    assert logged["CIN_CLE_P2"]["publishAllowed"] is False
    assert logged["CIN_CLE_P2"]["decision"] == "PASS_MAX_PLAYS_PER_GAME"


def test_build_game_boards_360_dynamic_pinnacle_snapshot(tmp_path: Path) -> None:
    snap = build_game_boards_360._load_pinnacle_360_snapshot()
    assert isinstance(snap, dict) and "WAS@ARI" in snap

    empty_root = tmp_path / "empty_repo"
    (empty_root / "data" / "engine").mkdir(parents=True)
    with patch.object(build_game_boards_360, "REPO_ROOT", empty_root):
        assert build_game_boards_360._load_pinnacle_360_snapshot() == {}
