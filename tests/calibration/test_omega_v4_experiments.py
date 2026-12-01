import numpy as np
import pandas as pd

from intelligence.calibration.omega_v4_benchmark import evaluate_candidate
from intelligence.calibration.run_omega_v4_experiments import (
    build_causal_features,
    compute_ece,
    compute_grouping_loss_proxy,
    compute_tail_ece,
)


def test_calibration_metrics_and_baseline_delta():
    preds = [0.55, 0.70, 0.30, 0.80]
    actuals = [1, 1, 0, 1]
    res = evaluate_candidate(preds, actuals)
    assert "brier" in res and "delta_vs_10yr" in res and "delta_vs_unseen" in res
    assert compute_ece(np.array(preds), np.array(actuals), n_bins=5) >= 0.0
    assert compute_tail_ece(np.array(preds), np.array(actuals), tail=0.35) >= 0.0
    assert compute_grouping_loss_proxy(np.array(preds), np.array(actuals), np.array([0, 0, 1, 1])) >= 0.0


def test_causal_features_never_use_bookmaker_lines():
    # Even with extreme sentinel odds, causal features must remain identical (zero bookmaker anchoring).
    base = pd.DataFrame([
        {
            "game_id": "2025_01_KC_BAL", "season": 2025, "week": 1, "gameday": "2025-09-05",
            "away_team": "BAL", "home_team": "KC", "away_score": 20, "home_score": 27,
            "away_rest": 7, "home_rest": 7, "div_game": 0, "roof": "outdoors", "temp": 72, "wind": 6,
            "spread_line": -3.0, "total_line": 46.5, "away_moneyline": 135, "home_moneyline": -155,
        },
        {
            "game_id": "2025_02_KC_CIN", "season": 2025, "week": 2, "gameday": "2025-09-14",
            "away_team": "CIN", "home_team": "KC", "away_score": 25, "home_score": 26,
            "away_rest": 7, "home_rest": 10, "div_game": 0, "roof": "outdoors", "temp": 75, "wind": 5,
            "spread_line": -6.0, "total_line": 48.0, "away_moneyline": 220, "home_moneyline": -260,
        },
    ])
    poisoned = base.copy()
    poisoned["spread_line"] = 999.0
    poisoned["total_line"] = 999.0
    poisoned["home_moneyline"] = -99999
    f1 = build_causal_features(base)
    f2 = build_causal_features(poisoned)
    pd.testing.assert_frame_equal(f1, f2)
