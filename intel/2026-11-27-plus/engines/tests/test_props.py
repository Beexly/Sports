"""Tests for Phase 4: holdout scoring, correlation pricing, injury impact."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import corr_model
import news_impact
import props_model_v2


def rows(n, hits, price=0.5, series="KXNFLTD", line=1.0, close="2023-10-01"):
    return [{"ticker": f"{series}-g-{i}", "series": series, "line": line,
             "result": 1 if i < hits else 0, "price": price, "close": close} for i in range(n)]


def test_split_dates_win_over_hash():
    assert props_model_v2.split_of("2023-10-01", "KXNFLTD-zzz") == "train"
    assert props_model_v2.split_of("2024-12-01", "KXNFLTD-zzz") == "val"


def test_split_hash_is_deterministic_and_covers_all_three():
    seen = {props_model_v2.split_of("2025-12-01", f"KX-{i}") for i in range(60)}
    assert seen == {"train", "val", "test"}


def test_fit_learns_high_rate():
    p = props_model_v2.fit(rows(100, 80))
    assert props_model_v2.predict(p, rows(1, 1)[0]) > 0.6


def test_fit_learns_low_rate():
    p = props_model_v2.fit(rows(100, 10))
    assert props_model_v2.predict(p, rows(1, 1)[0]) < 0.3


def test_unseen_bucket_falls_back_to_family_base():
    p = props_model_v2.fit(rows(100, 50))
    unseen = dict(rows(1, 1)[0], line=9.0)
    assert 0.2 < props_model_v2.predict(p, unseen) < 0.8


def test_score_beats_market_when_model_is_right():
    p = {"params": {"KXNFLTD:1.0": 0.95}, "base": {"KXNFLTD": 0.95}}
    s = props_model_v2.score(rows(100, 95, price=0.6), p)
    assert s["beats_market"] is True and s["brier"] < s["market_brier"]


def test_score_loses_when_model_is_wrong():
    p = {"params": {"KXNFLTD:1.0": 0.10}, "base": {"KXNFLTD": 0.10}}
    s = props_model_v2.score(rows(100, 95, price=0.9), p)
    assert s["beats_market"] is False


def test_ece_zero_for_perfect_model():
    p = {"params": {"KXNFLTD:1.0": 0.5}, "base": {}}
    assert props_model_v2.score(rows(100, 50), p)["ece"] < 0.1


def test_phi_detects_correlation():
    assert corr_model.phi([1, 1, 0, 0] * 10, [1, 1, 0, 0] * 10) == 1.0
    assert abs(corr_model.phi([1, 0] * 20, [0, 1] * 20) + 1.0) < 1e-9


def test_phi_needs_samples():
    assert corr_model.phi([1, 0], [1, 0]) is None


def test_correlated_price_is_above_product():
    legs = [("KXNFLTD-x", 0.6), ("KXNFLPASSYDS-y", 0.5)]
    out = corr_model.price(legs, {"KXNFLPASSYDS|KXNFLTD": 0.4})
    assert out["correlated"] > out["independent"]


def test_price_without_corr_equals_product():
    legs = [("A-x", 0.5), ("B-y", 0.5)]
    out = corr_model.price(legs, {})
    assert out["correlated"] == out["independent"] == 0.25


def test_attack_ranks_by_severity_and_overlap():
    rep = [{"player": "Starter RB", "pos": "RB", "status": "Out", "detail": ""}]
    props = [("Backup RB", "RB", 1, .33), ("Goalline RB", "RB", 3, .2)]
    out = news_impact.attack(rep, props)
    assert out[0]["affected"] == "Backup RB"
    assert out[0]["shift_pct"] > out[-1]["shift_pct"]


def test_attack_skips_the_injured_player_himself():
    rep = [{"player": "Same", "pos": "QB", "status": "Out", "detail": ""}]
    props = [("Same", "QB", 250, .5)]
    assert news_impact.attack(rep, props) == []


def test_attack_ignores_full_participation():
    rep = [{"player": "A", "pos": "RB", "status": "Full", "detail": ""}]
    assert news_impact.attack(rep, [("B", "RB", 1, .3)]) == []


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
