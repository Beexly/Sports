"""FastAPI contract tests for POST /price/quote and POST /price/period-line."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.main as main

client = TestClient(main.app)


def test_quote_from_fair_prob_returns_no_price_when_posted_omitted() -> None:
    res = client.post("/price/quote", json={"fair_prob": 0.50, "hold": 0.05})
    assert res.status_code == 200
    body = res.json()
    assert "probability" not in body
    assert body["fair_prob"] == 0.5
    assert body["quote_odds"] == -111
    assert body["opposite_quote_odds"] == -111
    assert body["verdict"] == "no_price"
    assert body["ev"] is None
    assert body["edge"] is None
    assert body["kelly"] == 0.0


def test_quote_devigs_two_way_american_prices_accurately() -> None:
    res = client.post("/price/quote", json={"two_way_odds": [-110, -110], "posted_odds": 105})
    assert res.status_code == 200
    body = res.json()
    assert abs(body["fair_prob"] - 0.5) < 1e-5
    assert abs(body["source_hold"] - 0.047619) < 1e-4
    assert body["edge"] > 0.0
    assert body["ev"] > 0.0
    assert body["verdict"] == "bet"
    assert 0.0 < body["kelly"] <= 0.05


def test_quote_skews_toward_liability_by_fitted_slope() -> None:
    flat = client.post("/price/quote", json={"fair_prob": 0.50, "money_gap": 0.0}).json()
    public_heavy = client.post("/price/quote", json={"fair_prob": 0.50, "money_gap": 20.0}).json()
    assert public_heavy["skewed_prob"] < flat["skewed_prob"]
    assert abs(public_heavy["skewed_prob"] - 0.47) < 1e-6


def test_quote_short_price_negative_ev_returns_pass_and_zero_kelly() -> None:
    res = client.post("/price/quote", json={"fair_prob": 0.60, "posted_odds": -175})
    assert res.status_code == 200
    body = res.json()
    assert body["edge"] < 0.0
    assert body["ev"] < 0.0
    assert body["verdict"] == "pass"
    assert body["kelly"] == 0.0


def test_quote_ev_and_edge_share_consistent_sign_orientation() -> None:
    plus = client.post("/price/quote", json={"fair_prob": 0.56, "posted_odds": -110}).json()
    minus = client.post("/price/quote", json={"fair_prob": 0.48, "posted_odds": -110}).json()
    assert plus["edge"] > 0 and plus["ev"] > 0 and plus["verdict"] == "bet"
    assert minus["edge"] < 0 and minus["ev"] < 0 and minus["verdict"] == "pass"


def test_quote_kelly_is_capped_at_configured_maximum() -> None:
    body = client.post(
        "/price/quote",
        json={"fair_prob": 0.80, "posted_odds": 120, "kelly_cap": 0.05},
    ).json()
    assert body["verdict"] == "bet"
    assert body["kelly"] == 0.05


def test_quote_rejects_missing_fair_and_two_way_with_422() -> None:
    res = client.post("/price/quote", json={"posted_odds": -110})
    assert res.status_code == 422


def test_quote_rejects_invalid_american_odds_band_with_422() -> None:
    res = client.post("/price/quote", json={"fair_prob": 0.52, "posted_odds": -50})
    assert res.status_code == 422


def test_period_line_derives_half_at_0500_with_measured_band() -> None:
    res = client.post("/price/period-line", json={"full_game_line": 224.0, "period": "1h"})
    assert res.status_code == 200
    body = res.json()
    assert "probability" not in body
    assert body["ratio"] == 0.5
    assert body["derived_line"] == 112.0
    assert body["band_p10"] == round(224.0 * 0.481, 3)
    assert body["band_p90"] == round(224.0 * 0.508, 3)
    assert body["band_p10"] <= body["derived_line"] <= body["band_p90"]


def test_period_line_preserves_ordered_band_on_negative_spread() -> None:
    res = client.post("/price/period-line", json={"full_game_line": -7.0, "period": "1h"})
    assert res.status_code == 200
    body = res.json()
    assert body["derived_line"] == -3.5
    assert body["band_p10"] <= body["derived_line"] <= body["band_p90"]


def test_period_line_rejects_unsupported_period_with_422() -> None:
    res = client.post("/price/period-line", json={"full_game_line": 46.5, "period": "3q"})
    assert res.status_code == 422


def test_pricing_endpoints_return_503_when_module_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "pricing_module", None)
    monkeypatch.setitem(main._IMPORT_ERRORS, "pricing", "pricing import disabled")
    assert client.post("/price/quote", json={"fair_prob": 0.5}).status_code == 503
    assert client.post("/price/period-line", json={"full_game_line": 44.0}).status_code == 503
