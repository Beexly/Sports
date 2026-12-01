"""Stage B -> Stage C attrition (236 on CAR@TB) is a disclosed weather-physics gate, not a silent loss."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
for p in (str(REPO), str(REPO / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
_spec = importlib.util.spec_from_file_location("gcw", REPO / "scripts/ops/gse_connected_game_workflow.py")
gcw = importlib.util.module_from_spec(_spec)
sys.modules["gcw"] = gcw
_spec.loader.exec_module(gcw)
f = gcw.stage_b_weather_filter_reason


def test_dome_drops_only_weather_only_bits():
    assert f(29, True, 20.0) == "indoor_weather_only_bit"
    assert f(58, True, 20.0) == "indoor_weather_only_bit"
    assert f(30, True, 20.0) is None
    assert f(29, False, 20.0) is None  # outdoors the weather-only bit is legitimate


def test_calm_wind_drops_high_wind_only_bits():
    assert f(37, False, 5.0) == "calm_wind_high_wind_only_bit"
    assert f(37, False, 12.0) is None  # at/above 12 mph the bit is expressible
    assert f(74, True, 3.0) == "calm_wind_high_wind_only_bit"


def test_no_family_index_is_never_dropped():
    assert f(None, True, 0.0) is None


def test_ledger_reconciles_exactly_on_a_synthetic_corpus():
    eqs = [{"category": "A", "signalFamilyIdx": i} for i in range(1, 400)] + [{"category": "B", "signalFamilyIdx": None}] * 7
    stage_b, kept, ledger = {}, {}, {}
    for eq in eqs:
        c = eq["category"]
        stage_b[c] = stage_b.get(c, 0) + 1
        why = f(eq["signalFamilyIdx"], True, 4.0)
        if why:
            ledger.setdefault(c, {})
            ledger[c][why] = ledger[c].get(why, 0) + 1
            continue
        kept[c] = kept.get(c, 0) + 1
    for c in stage_b:
        assert stage_b[c] - kept.get(c, 0) == sum(ledger.get(c, {}).values())
    assert sum(ledger["A"].values()) > 0 and "B" not in ledger


def test_real_matrix_reproduces_the_236_drop_by_cluster_for_car_tb_conditions():
    import collections
    import json

    path = REPO / "data/engine/thousand_equation_matrix_2026.json"
    if not path.is_file():
        import pytest
        pytest.skip("thousand_equation_matrix_2026.json absent")
    eqs = json.loads(path.read_text(encoding="utf-8"))["equations"]
    per, why = collections.Counter(), collections.Counter()
    for e in eqs:
        r = f(e.get("signalFamilyIdx"), False, 5.3)  # CAR@TB: outdoor, 5.3 mph
        if r:
            per[str(e.get("category") or "A")] += 1
            why[r] += 1
    assert len(eqs) == 10414
    assert dict(per) == {"A": 45, "B": 6, "C": 17, "D": 16, "E": 16, "F": 118, "G": 18}
    assert sum(per.values()) == 236 and set(why) == {"calm_wind_high_wind_only_bit"}
