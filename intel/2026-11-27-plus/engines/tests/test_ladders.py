"""Tests for the Phase 1 ladder engines. Pure functions only — no network, no database."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import arb
import ladder_cdf
import lip_optimize
import poly_rebate_optimize
import settlement_audit


def test_cdf_monotone_and_quantiles():
    rows = [(k, None, p, None, None, 0) for k, p in [(1, .1), (2, .3), (3, .6), (4, .9)]]
    out = ladder_cdf.summarise(ladder_cdf.cdf(rows))
    assert out["n"] == 4
    assert out["median"] == 3
    assert out["q1"] <= out["median"] <= out["q3"]
    assert abs(sum(out["pmf"].values()) - 1.0) < 5e-3  # pmf is rounded to 4dp for output


def test_cdf_empty():
    assert ladder_cdf.summarise([]) == {"n": 0}


def test_cdf_cover_strike_is_first_above_half():
    rows = [(k, None, p, None, None, 0) for k, p in [(-3, .2), (-2, .55), (0, .7)]]
    assert ladder_cdf.summarise(ladder_cdf.cdf(rows))["cover_strike"] == -2


def test_fee_scales_with_uncertainty():
    assert arb.fee("kalshi", 0.5) > arb.fee("kalshi", 0.05)
    assert arb.fee("polymarket", 0.5) < arb.fee("kalshi", 0.5)


def test_arb_scan_finds_locked_profit():
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE ladder(venue TEXT, sport TEXT, event_id TEXT, market_type TEXT,
                  strike REAL, bid REAL, ask REAL, bid_depth REAL, ask_depth REAL, ts INTEGER, fixture TEXT)""")
    db.execute("INSERT INTO ladder VALUES('kalshi','nfl','k1','spread',-3,0.40,0.42,10,10,9e9,'f')")
    db.execute("INSERT INTO ladder VALUES('polymarket','nfl','p1','spread',-3,0.50,0.52,10,10,9e9,'f')")
    hits = arb.scan(db, 0.005, 0)
    assert hits and hits[0]["edge"] > 0.05
    assert hits[0]["buy_yes"] == "kalshi"


def test_arb_ignores_thin_edge_after_fees():
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE ladder(venue TEXT, sport TEXT, event_id TEXT, market_type TEXT,
                  strike REAL, bid REAL, ask REAL, bid_depth REAL, ask_depth REAL, ts INTEGER, fixture TEXT)""")
    db.execute("INSERT INTO ladder VALUES('kalshi','nfl','k1','spread',-3,0.49,0.50,10,10,9e9,'f')")
    db.execute("INSERT INTO ladder VALUES('polymarket','nfl','p1','spread',-3,0.50,0.505,10,10,9e9,'f')")
    assert arb.scan(db, 0.005, 0) == []


def test_lip_score_decays_behind_target():
    assert lip_optimize.score(0.5, 0.5, 0.5, 1000) == 1000
    assert lip_optimize.score(0.5, 0.5, 0.4, 1000) < 1000
    assert lip_optimize.score(0.5, 0.5, 0.6, 1000) == 1000   # closer than target, no bonus


def test_lip_share_split():
    ours = lip_optimize.score(0.5, 0.5, 0.49, 1000)
    theirs = lip_optimize.score(0.5, 0.5, 0.49, 1000)
    assert abs(ours / (ours + theirs) - 0.5) < 1e-9


def test_rebate_tier_ladder():
    assert poly_rebate_optimize.tier(0) == 0.03
    assert poly_rebate_optimize.tier(1_000_000) == 0.15
    assert poly_rebate_optimize.tier(250_000) == 0.09
    assert poly_rebate_optimize.tier(249_999) == 0.06


def test_settlement_grading():
    assert settlement_audit.grade(200, 5000) == "OK"
    assert settlement_audit.grade(403, 0) == "PAYWALL"
    assert settlement_audit.grade(404, 0) == "DEAD"
    assert settlement_audit.grade(0, 0) == "DEAD"


def test_gameable_flags():
    assert settlement_audit.gameable([{"url": "a"}, {"url": "b"}], "") == "multi-source"
    assert settlement_audit.gameable([{"url": "a"}], "may be amended at any time") == "human-call"
    assert settlement_audit.gameable([{"url": "a"}], "final score") == ""


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
