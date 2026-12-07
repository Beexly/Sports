"""Unit tests for Stage 4 market-anchor & Sinkhorn reallocation helpers."""
from __future__ import annotations

import importlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = _REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gse_coach_mind_simulator import sinkhorn_reallocate_weights  # noqa: E402
from intelligence.guardrails.empirical_football_reality_gate import (  # noqa: E402
    detect_backfield_committee,
)
from run_week13_gameday_all_hands_5stage import (  # noqa: E402
    _apply_stage4_calibration_head,
    _evaluate_stage5_dk_360_game,
    _extract_ml_fair_probs_from_candidates,
    _load_nflverse_player_logs,
    _match_side_to_team,
    _resolve_active_qb_share_and_tier,
    _resolve_scratched_skill_roles,
)


def test_resolve_scratched_skill_roles_moves_sinkhorn_mass() -> None:
    dk_players = [
        {"name": "Ja'Marr Chase", "depthRole": "WR1", "status": "S"},
        {"name": "Tee Higgins", "depthRole": "WR2", "status": "O"},
        {"name": "Andrei Iosivas", "depthRole": "WR3", "status": "Q"},
    ]
    scratched = _resolve_scratched_skill_roles(dk_players, {"tee higgins"})
    assert scratched == ["WR2"]

    cost_mat = (
        (0.0, 0.4, 0.7, 0.8, 1.0),
        (0.4, 0.0, 0.3, 0.5, 0.9),
        (0.7, 0.3, 0.0, 0.4, 0.8),
        (0.8, 0.5, 0.4, 0.0, 0.6),
        (1.0, 0.9, 0.8, 0.6, 0.0),
    )
    _, mass_moved = sinkhorn_reallocate_weights(
        cost_mat, [0.28, 0.20, 0.14, 0.22, 0.16], scratched, eps=0.10
    )
    assert mass_moved > 0.05


def test_extract_ml_fair_probs_and_stage4_calibration_head_activation() -> None:
    cands = [
        {"market": "SPREAD", "selection": "BUF -8.5", "market_fair_prob": 0.51},
        {"market": "MONEYLINE", "selection": "NE Patriots Moneyline", "market_fair_prob": 0.24},
    ]
    p_aw, p_hm = _extract_ml_fair_probs_from_candidates(cands, "BUF", "NE")
    assert p_aw == 0.76
    assert p_hm == 0.24

    heads_bundle = {
        "heads": {
            "MONEYLINE": {
                "skill": 0.04,
                "brier": 0.21,
                "brier_baseline": 0.24,
                "params": {"a": 1.05},
                "method": "logistic_platt",
            }
        }
    }
    res_anchored = _apply_stage4_calibration_head(
        0.70, "MONEYLINE", p_aw, heads_bundle, pure_coach_first=False
    )
    assert res_anchored["skill_gate_passed"] is True
    assert res_anchored["active_calibrator"] == "logistic_platt"
    assert res_anchored["calibrated_prob"] == round(0.70 * 0.70 + 0.30 * 0.76, 4)

    res_pure = _apply_stage4_calibration_head(
        0.70, "MONEYLINE", 0.5, heads_bundle, pure_coach_first=True
    )
    assert res_pure["skill_gate_passed"] is False
    assert res_pure["active_calibrator"] == "pure_coach_first_zero_market_blend"


def test_jevkit_missing_module_import_safe_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "jevkit", None)
    monkeypatch.setitem(sys.modules, "jevkit.client", None)
    sys.modules.pop("run_week13_gameday_all_hands_5stage", None)
    mod = importlib.import_module("run_week13_gameday_all_hands_5stage")
    assert callable(mod.jev_ask)
    assert callable(mod.jev_choice)
    assert callable(mod.jev_noul)
    with pytest.raises(RuntimeError, match="jevkit is required"):
        mod.jev_ask("prompt")
    with pytest.raises(RuntimeError, match="jevkit is required"):
        mod.jev_choice("opt")
    with pytest.raises(RuntimeError, match="jevkit is required"):
        mod.jev_noul()


def test_match_side_to_team_avoids_la_lac_and_no_ot_collisions() -> None:
    assert _match_side_to_team("LA Chargers", "LA", "BUF") is None
    assert _match_side_to_team("LA Chargers", "LAC", "BUF") == "LAC"
    assert _match_side_to_team("LA Rams", "LA", "BUF") == "LA"
    assert _match_side_to_team("No OT", "NO", "ATL") is None
    assert _match_side_to_team("NO -2.5", "NO", "ATL") == "NO"


def test_evaluate_stage5_swaps_home_away_ml_and_throttles_rush_rec_committee() -> None:
    n_worlds = 400
    ew = np.full(n_worlds, 1.0 / n_worlds, dtype=np.float64)
    mc_vecs = {
        "away_score": np.full(n_worlds, 28.0),
        "home_score": np.full(n_worlds, 17.0),
        "total_pts_out": np.full(n_worlds, 45.0),
        "away_1h_score": np.full(n_worlds, 14.0),
        "home_1h_score": np.full(n_worlds, 10.0),
        "away_1q_score": np.full(n_worlds, 7.0),
        "home_1q_score": np.full(n_worlds, 3.0),
    }
    rush_rec_vec = np.concatenate([np.full(292, 82.0), np.full(108, 52.0)])
    pvecs_both = {
        "kenneth walker": {
            "pos": "RB",
            "snap_pct": 52.0,
            "is_committee_rb1": True,
            "rush_rec_yds": rush_rec_vec,
        }
    }
    dk_board = {
        "two_sided_markets": [
            {
                "market_name": "Moneyline",
                "category_name": "Game Lines",
                "side_a_label": "ATL Falcons",
                "side_b_label": "NO Saints",
                "side_a_odds": 130,
                "side_b_odds": -150,
            },
            {
                "market_name": "Kenneth Walker III Rushing + Receiving Yards O/U",
                "category_name": "RB Props",
                "player_name": "Kenneth Walker III",
                "line": 70.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -110,
                "side_b_odds": -110,
            },
        ]
    }
    now = datetime(2026, 12, 6, 15, 0, 0, tzinfo=UTC)
    cands = _evaluate_stage5_dk_360_game(
        away="NO",
        home="ATL",
        game_id="2026_13_NO_ATL",
        kickoff_utc="2026-12-06T18:00:00Z",
        is_dome=True,
        mc_vecs=mc_vecs,
        ew=ew,
        pvecs_both=pvecs_both,
        dk_board=dk_board,
        out_all_lower=set(),
        now_utc=now,
    )
    ml_cand = next(c for c in cands if c["market"] == "MONEYLINE")
    assert ml_cand["away_fair_prob"] > ml_cand["home_fair_prob"]
    assert _extract_ml_fair_probs_from_candidates(cands, "NO", "ATL") == (
        ml_cand["away_fair_prob"],
        ml_cand["home_fair_prob"],
    )
    r5_cand = next(c for c in cands if c["market"] == "Rush + Rec Yards")
    assert r5_cand["decision"] == "PASS"
    assert r5_cand["blocked_reason"] == "R5_COMMITTEE_RB1_OVER_THROTTLED"


def test_scratched_statuses_qb_backup_share_and_l2_carries_list() -> None:
    dk_players = [
        {"name": "Player One", "depthRole": "WR1", "status": "IR"},
        {"name": "Player Two", "depthRole": "WR2", "status": "D"},
        {"name": "Player Three", "depthRole": "TE1", "status": "SUSP"},
        {"name": "Player Four", "depthRole": "RB1", "status": "OUT"},
    ]
    assert _resolve_scratched_skill_roles(dk_players, set()) == ["WR1", "WR2", "TE1", "RB1"]

    prim, share, tier = _resolve_active_qb_share_and_tier(
        "Backup QB", {"season_primary_qb": "Starter QB", "shares": {}}
    )
    assert prim == "Starter QB"
    assert share == 0.0
    assert tier == "QB3"

    _, share2, tier2 = _resolve_active_qb_share_and_tier(
        "Bridge QB", {"season_primary_qb": "Starter QB", "shares": {"bridge qb": 0.42}}
    )
    assert share2 == 0.42
    assert tier2 == "QB2"

    logs, _, _ = _load_nflverse_player_logs()
    assert any(
        "l2_carries_list" in v and isinstance(v["l2_carries_list"], list)
        for v in logs.values()
    )
    r5_res = detect_backfield_committee(
        [
            {"name": "RB1", "is_depth_rb1": True, "carries_l2": [20.0, 4.0]},
            {"name": "RB2", "is_depth_rb1": False, "carries_l2": [2.0, 16.0]},
        ]
    )
    assert r5_res["is_committee"] is True


def test_tnf_stage4_calibration_negative_brier_skill_and_missing_brier() -> None:
    from run_week13_tnf_kc_la_5stage_jev import (
        _apply_stage4_calibration_head as tnf_apply_cal,
    )

    heads_path = _REPO_ROOT / "data" / "calibration" / "market_calibration_heads_2026.json"
    heads_bundle = json.loads(heads_path.read_text(encoding="utf-8"))

    res_shrink = tnf_apply_cal(0.72, "MONEYLINE", 0.54, heads_bundle, pure_coach_first=False)
    assert res_shrink["skill_gate_passed"] is False
    assert res_shrink["active_calibrator"] == "bounded_market_shrinkage_negative_brier_skill"
    assert 0.54 < res_shrink["calibrated_prob"] < 0.72

    res_pure = tnf_apply_cal(0.72, "MONEYLINE", 0.54, heads_bundle, pure_coach_first=True)
    assert res_pure["active_calibrator"] == "pure_coach_first_zero_market_blend"
    assert res_pure["calibrated_prob"] == 0.72

    zero_brier_bundle = {
        "heads": {
            "SPREAD": {
                "skill": 0.05,
                "brier": 0.0,
                "brier_baseline": 0.25,
                "params": {"a": 1.0},
            }
        }
    }
    res_zero = tnf_apply_cal(0.70, "SPREAD", 0.50, zero_brier_bundle, pure_coach_first=False)
    assert res_zero["skill_gate_passed"] is False
    assert res_zero["active_calibrator"] == "bounded_market_shrinkage_negative_brier_skill"
