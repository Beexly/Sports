"""Verify Omega v5.6 shadow-4 fusion + TabICLv2 + NexCP + SAVI + Student-t receipt invariants."""

from __future__ import annotations

import json
import pathlib
import re

FORBIDDEN_BOOK_RE = re.compile(r"(odds|spread|implied|vig|book|closing|opening|moneyline|market|total_line)", re.I)


def test_omega_v56_receipt_zero_bookmaker_and_valid() -> None:
    root = pathlib.Path(__file__).resolve().parents[2]
    receipt = root / "docs" / "calibration" / "receipts_2026_12_02" / "omega_v56_wire_weight_calibrate_2026_12_02.json"
    assert receipt.exists(), "omega_v56 receipt must be mirrored into Sports/docs/calibration/receipts_2026_12_02/"
    data = json.loads(receipt.read_text(encoding="utf-8"))
    assert data["zero_bookmaker_anchoring_verified"] is True
    assert data["n_eval"] >= 2000
    assert data["n_unseen_2022_plus"] >= 1000
    for f in data["tabicl_v2_19_physical_features"]["features"]:
        assert not FORBIDDEN_BOOK_RE.search(f)
    assert data["savi_calibration_drift_monitor"]["clean_walk_forward_stream"]["alarm_triggered"] is False
    assert data["savi_calibration_drift_monitor"]["synthetic_drift_plus_009"]["alarm_triggered"] is True
    assert data["sgp_student_t_vs_gaussian"]["tail_dependence_at_max_rho"] > 0.10
