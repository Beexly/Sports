#!/usr/bin/env python3
"""Offline tests for dataset Law-5 push/side, manufacture OLS CI, kalshi_periods patterns, and offers EV."""
import json, pathlib, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dataset as D
import kalshi_periods as KP
import manufacture as MF
import model_baseline as MB
import offers as OF


def test_dataset_side_distinguishes_home_and_away():
    match = (100, 106, "76ers")  # PHI 106 @ NYK 100
    assert D.label({"market": "moneyline", "side": "away", "line": 0.0}, match) == 1
    assert D.label({"market": "moneyline", "side": "home", "line": 0.0}, match) == 0
    assert D.label({"market": "moneyline", "side": None, "line": 0.0}, match) is None
    assert D.label({"market": "spread", "side": "over", "line": -3.5}, match) is None
    assert D.label({"market": "total", "side": None, "line": 205.5}, match) is None
    assert D.label({"market": "total", "side": "home", "line": 205.5}, match) is None


def test_dataset_push_is_own_class_law5():
    match = (24, 21, "Chiefs")  # Home won by 3, total 45
    assert D.label({"market": "spread", "side": "home", "line": -3.0}, match) == "push"
    assert D.label({"market": "spread", "side": "away", "line": 3.0}, match) == "push"
    assert D.label({"market": "total", "side": "over", "line": 45.0}, match) == "push"
    assert D.label({"market": "total", "side": "under", "line": 45.0}, match) == "push"


def test_model_baseline_load_skips_push_class():
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as tf:
        tf.write(json.dumps({"date": "20261101", "implied": 0.52, "books": 5, "y": "push"}) + "\n")
        tf.write(json.dumps({"date": "20261101", "implied": 0.52, "books": 5, "y": 1}) + "\n")
        path = tf.name
    rows = MB.load(path)
    assert len(rows) == 1 and rows[0]["y"] == 1


def test_manufacture_fit_ols_ci_brackets_true_slope():
    xs = [float(i - 100) for i in range(220)]
    ys = [-0.15 * x + 0.2 for x in xs]
    slope, icpt, se, lo, hi = MF.fit_ols_ci(xs, ys)
    assert abs(slope - (-0.15)) < 1e-9
    assert abs(icpt - 0.2) < 1e-9
    assert lo <= slope <= hi


def test_kalshi_period_patterns_cover_1i_f5_and_quarters():
    sample = ["KXNBA1HTOTAL", "KXNFL1QSPREAD", "KXMLB1IRUNS", "KXMLBF5WINNER", "KXNFLGAME"]
    matched = KP.match_period_series(sample, "ALL")
    assert matched == ["KXNBA1HTOTAL", "KXNFL1QSPREAD", "KXMLB1IRUNS", "KXMLBF5WINNER"]


def test_offers_ev_matches_doc_table():
    assert round(OF.ev(1500, 14, 0.05), 2) == 0.0
    assert round(OF.ev(2000, 35, 0.045), 2) == -1750.0


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok   {name}")
