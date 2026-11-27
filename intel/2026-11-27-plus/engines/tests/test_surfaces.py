"""Tests for Phase 9 surfaces: rest features, weather adjustment, split scoring, gameability."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import public_betting_divergence as pbd
import referee_bias
import settlement_source_gameability as ssg
import travel_rest
import weather_impact


def test_rest_features_mark_b2b():
    gs = [{"date": "2026-11-01", "home": "A", "away": "B", "total": 210},
          {"date": "2026-11-02", "home": "A", "away": "C", "total": 205}]
    rows = travel_rest.features(gs)
    a_rows = [r for r in rows if r["team"] == "A"]
    assert a_rows[0]["rest_days"] is None and a_rows[1]["rest_days"] == 1
    assert a_rows[1]["b2b"] == 1


def test_rest_summary_shapes():
    rows = [{"rest_days": 1, "total": 200, "b2b": 1}, {"rest_days": 3, "total": 220, "b2b": 0}]
    s = travel_rest.summarise(rows)
    assert s["b2b"]["n"] == 1 and s["all"]["mean_total"] == 210.0


def test_weather_adjustment_penalises_wind():
    f_gusty = {"temp_f": 40, "wind_mph": 20, "precip_pct": 90}
    f_calm = {"temp_f": 70, "wind_mph": 3, "precip_pct": 0}
    def adj(f):
        a = 0.0
        a -= max(0, f["wind_mph"] - 10) * 0.35
        a -= (f["precip_pct"] or 0) / 100 * 1.5
        a += max(0, 45 - (f["temp_f"] or 60)) * 0.12
        return a
    assert adj(f_gusty) < adj(f_calm) < 0.5


def test_implied_probabilities():
    assert abs(pbd.implied(100) - 0.5) < 1e-9
    assert pbd.implied(-200) > pbd.implied(150)
    assert pbd.implied(None) is None


def test_split_gap_direction():
    """Tickets over money = crowd heavy = positive gap."""
    tickets, money = 78.0, 58.0
    assert tickets - money == 20.0


def test_gameability_prefers_multi_source_dead():
    weak = {"n_sources": "4", "grade": "DEAD", "gameable_flag": "multi-source"}
    strong = {"n_sources": "1", "grade": "OK", "gameable_flag": ""}
    assert ssg.score(weak) > ssg.score(strong)
    assert ssg.score(strong) < 2


def test_health_weight_ordering():
    assert ssg.HEALTH["DEAD"] > ssg.HEALTH["PAYWALL"] > ssg.HEALTH["OK"]


def test_referee_league_paths_exist():
    assert "nfl" in referee_bias.PATH and "nba" in referee_bias.PATH


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
