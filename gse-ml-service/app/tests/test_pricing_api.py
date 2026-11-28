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


def test_quote_shin_and_power_devig_handle_favorite_longshot_asymmetry() -> None:
    mult = client.post("/price/quote", json={"two_way_odds": [-300, 240], "devig_method": "multiplicative"}).json()
    shin = client.post("/price/quote", json={"two_way_odds": [-300, 240], "devig_method": "shin"}).json()
    power = client.post("/price/quote", json={"two_way_odds": [-300, 240], "devig_method": "power"}).json()
    # Shin and Power assign more overround to the +240 longshot than linear multiplicative devig,
    # so the heavy favorite (-300) fair probability is slightly higher under Shin/Power.
    assert shin["fair_prob"] > mult["fair_prob"]
    assert power["fair_prob"] > mult["fair_prob"]
    assert shin["devig_method"] == "shin"
    assert power["devig_method"] == "power"


def test_quote_baker_mchale_shrinkage_and_pinnacle_limit_cap() -> None:
    certain = client.post("/price/quote", json={"fair_prob": 0.60, "posted_odds": -110, "prob_se": 0.0}).json()
    uncertain = client.post("/price/quote", json={"fair_prob": 0.60, "posted_odds": -110, "prob_se": 0.08}).json()
    assert 0.0 < uncertain["kelly"] < certain["kelly"]

    wide_limit = client.post(
        "/price/quote",
        json={"fair_prob": 0.80, "posted_odds": 120, "kelly_cap": 0.05, "limit_usd": 1000.0},
    ).json()
    tight_limit = client.post(
        "/price/quote",
        json={"fair_prob": 0.80, "posted_odds": 120, "kelly_cap": 0.05, "limit_usd": 250.0},
    ).json()
    assert wide_limit["kelly"] == 0.05
    assert tight_limit["kelly"] == pytest.approx(0.0125, abs=1e-6)


def test_quote_canonical_wire_contract_fields() -> None:
    resp = client.post(
        "/price/quote",
        json={
            "fair": 0.58,
            "book_price": -102,
            "hold": 0.045,
            "money_pct": 65.0,
            "ticket_pct": 45.0,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["fair"] == pytest.approx(0.58, abs=1e-6)
    assert body["fair_prob"] == pytest.approx(0.58, abs=1e-6)
    assert body["verdict"] == "bet"
    assert body["kelly_fraction"] == body["kelly"] > 0.0


def test_fair_and_prices_together_are_rejected_with_422() -> None:
    res = client.post(
        "/price/quote",
        json={"fair": 0.55, "two_way_prices": [-110, -110], "book_price": -105},
    )
    assert res.status_code == 422
    res_legacy = client.post(
        "/price/quote",
        json={"fair_prob": 0.55, "two_way_odds": [-110, -110], "posted_odds": -105},
    )
    assert res_legacy.status_code == 422


def test_health_reports_pricing_desk_without_admitting_to_consensus(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ok_body = client.get("/health").json()
    assert ok_body["status"] == "ok"
    assert "pricing" in ok_body["desks"]
    assert ok_body["desks"]["pricing"]["importable"] is True
    assert ok_body["desks"]["pricing"]["returns_probability"] is False
    assert "pricing" not in ok_body["consensus_eligible"]

    monkeypatch.setattr(main, "pricing_module", None)
    monkeypatch.setitem(main._IMPORT_ERRORS, "pricing", "pricing import disabled")
    deg_body = client.get("/health").json()
    assert deg_body["status"] == "degraded"
    assert deg_body["desks"]["pricing"]["importable"] is False
    assert "pricing import disabled" in deg_body["desks"]["pricing"]["import_error"]


def test_non_positive_limit_usd_zeroes_kelly_and_rejects_invalid_quote() -> None:
    from app.models.pricing import baker_mchale_kelly, quote_market

    assert baker_mchale_kelly(0.60, 2.0, limit_usd=0.0) == 0.0
    assert baker_mchale_kelly(0.60, 2.0, limit_usd=-50.0) == 0.0
    with pytest.raises(ValueError, match="limit_usd"):
        quote_market(fair_prob=0.55, posted_odds=-105, limit_usd=0.0)


def test_conflicting_book_price_and_posted_odds_rejected_with_422() -> None:
    res = client.post(
        "/price/quote",
        json={"fair": 0.55, "book_price": -105, "posted_odds": 115},
    )
    assert res.status_code == 422


def test_single_sided_split_rejected_with_422() -> None:
    res = client.post(
        "/price/quote",
        json={"fair": 0.55, "book_price": -105, "money_pct": 68.0},
    )
    assert res.status_code == 422


def test_conflicting_split_and_money_gap_rejected_with_422() -> None:
    res = client.post(
        "/price/quote",
        json={"fair": 0.55, "book_price": -105, "money_pct": 70.0, "ticket_pct": 40.0, "money_gap": -15.0},
    )
    assert res.status_code == 422

