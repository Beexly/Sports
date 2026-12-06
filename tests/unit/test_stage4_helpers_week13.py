"""Unit tests for Stage 4 market-anchor & Sinkhorn reallocation helpers."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = _REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gse_coach_mind_simulator import sinkhorn_reallocate_weights  # noqa: E402
from run_week13_gameday_all_hands_5stage import (  # noqa: E402
    _apply_stage4_calibration_head,
    _extract_ml_fair_probs_from_candidates,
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
