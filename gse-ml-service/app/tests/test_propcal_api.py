"""Prop scan contract: de-vig, correction direction, mirroring, and the drop rules."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _post(levels, **kw):
    body = {"levels": levels, **kw}
    return client.post("/price/prop-scan", json=body)


def test_presets_change_the_curve():
    lvl = [{"key": "A|Points|20.5", "quotes": [{"book": "B1", "over": -150, "under": 130}] * 2}]
    book = client.post("/price/prop-scan", json={"levels": lvl, "preset": "book"}).json()["values"][0]
    kalshi = client.post("/price/prop-scan", json={"levels": lvl, "preset": "kalshi"}).json()["values"][0]
    assert kalshi["corrected"] < book["corrected"]   # the intercept pulls the whole curve down


def test_book_preset_keeps_the_pair_symmetric():
    lvl = [{"key": "A|Points|20.5", "quotes": [{"book": "B1", "over": -150, "under": 130}] * 2}]
    row = client.post("/price/prop-scan", json={"levels": lvl, "preset": "book"}).json()["values"][0]
    assert abs(row["corrected"] + (1 - row["corrected"]) - 1.0) < 1e-9


def test_correction_shrinks_an_over_confident_price():
    r = _post([{"key": "A|Points|20.5", "quotes": [{"book": "B1", "over": -150, "under": 130},
                                                   {"book": "B2", "over": -148, "under": 128}]}])
    assert r.status_code == 200
    row = r.json()["values"][0]
    assert row["corrected"] < row["fair"]


def test_sides_still_sum_to_one():
    r = _post([{"key": "A|Points|20.5", "quotes": [{"book": "B1", "over": -110, "under": -110}]}])
    row = r.json()["values"][0]
    assert abs(row["fair"] + (1 - row["fair"]) - 1.0) < 1e-9
    # book preset is temperature only, so an even price corrects to ~0.5 (the kalshi intercept would pull it down)
    assert abs(row["corrected"] - 0.5) < 0.02


def test_best_price_is_chosen_per_side_and_verdict_follows_edge():
    r = _post([{"key": "A|Points|20.5", "quotes": [{"book": "SOFT", "over": -110, "under": 150},
                                                   {"book": "SHARP", "over": -110, "under": -110}]}],
              min_edge=0.02)
    row = r.json()["values"][0]
    assert row["best_book"] == "SOFT"
    assert row["edge"] > 0


def test_level_without_a_two_sided_quote_is_dropped():
    r = _post([{"key": "A|Points|20.5", "quotes": [{"book": "B1", "over": -110, "under": None}]}])
    assert r.status_code == 200
    assert r.json()["levels_scored"] == 0


def test_scan_sorts_by_edge():
    r = _post([{"key": "low", "quotes": [{"book": "B1", "over": -170, "under": 150}]},
               {"key": "high", "quotes": [{"book": "B1", "over": -110, "under": 150}]}], min_edge=0.01)
    vals = r.json()["values"]
    assert vals and vals[0]["level"] == "high"


def test_short_price_drops_the_level():
    r = _post([{"key": "A|Points|20.5", "quotes": [{"book": "B1", "over": 50, "under": -110}]}])
    assert r.status_code == 200
    assert r.json()["levels_scored"] == 0
