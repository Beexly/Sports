"""Unit tests for confidence_tier_calibration_lock.py."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.ops.confidence_tier_calibration_lock import (
    DEFAULT_CSV,
    DEFAULT_OUT,
    _walk_forward_oof_predictions,
    build_lock_artifact,
    calibrate_to_locked_tier,
    classify_tier_status,
    compute_before_after_metrics,
    fit_eb_pava_knots,
    fit_market_calibration_lock,
    load_csv_rows,
    normalize_rows,
)
from scripts.ops.confidence_tier_calibration_lock import main as lock_main


def _make_rows(
    market: str,
    specs: list[tuple[float, int, int, float | None]],
) -> list[dict[str, object]]:
    """Build synthetic rows from (p, wins, losses, lock_price) tuples."""
    rows: list[dict[str, object]] = []
    idx = 0
    for p, wins, losses, price in specs:
        total = wins + losses
        w_left = wins
        l_left = losses
        for step in range(total):
            # Interleave wins/losses proportionally so expanding OOF sees steady rate
            take_win = w_left > 0 and (
                l_left == 0 or (step * wins) // max(1, total) >= (wins - w_left)
            )
            if take_win:
                y = 1
                w_left -= 1
            else:
                y = 0
                l_left -= 1
            rows.append(
                {
                    "id": f"syn-{market}-{idx}",
                    "p": p,
                    "y": y,
                    "pick_type": market,
                    "lock_price": price,
                }
            )
            idx += 1
    return rows


def test_pava_monotonicity_and_shrinkage() -> None:
    """PAVA + EB shrinkage always produces non-decreasing calibrated probabilities."""
    # Deliberately inverted empirical outcomes across rising raw scores
    train_xy = (
        [(0.55, 1)] * 35
        + [(0.55, 0)] * 5
        + [(0.75, 1)] * 20
        + [(0.75, 0)] * 20
        + [(0.92, 1)] * 10
        + [(0.92, 0)] * 30
    )
    knots = fit_eb_pava_knots(train_xy, prior_strength=20.0)
    probs = [float(k["calibrated_prob"]) for k in knots]
    assert len(probs) == 1
    assert all(0.01 <= p <= 0.99 for p in probs)

    # Also verify strict non-decreasing monotonicity across multiple plateaus
    rising_xy = (
        [(0.55, 1)] * 15
        + [(0.55, 0)] * 15
        + [(0.75, 1)] * 25
        + [(0.75, 0)] * 10
        + [(0.90, 1)] * 35
        + [(0.90, 0)] * 5
    )
    rising_knots = fit_eb_pava_knots(rising_xy, prior_strength=20.0)
    rising_probs = [float(k["calibrated_prob"]) for k in rising_knots]
    assert len(rising_probs) >= 2
    for i in range(len(rising_probs) - 1):
        assert rising_probs[i] <= rising_probs[i + 1] + 1e-12


def test_walk_forward_zero_leakage_on_future_perturbation() -> None:
    """Perturbing future rows must never change earlier OOF predictions."""
    base_rows = normalize_rows(
        _make_rows("MONEYLINE", [(0.62, 20, 10, -110), (0.85, 25, 5, -180)])
    )
    perturbed = list(base_rows)
    for k in range(35, len(perturbed)):
        perturbed[k] = {
            **perturbed[k],
            "p": 0.99,
            "score_100": 99.0,
            "y": 0,
            "result": "LOSS",
        }

    _, oof_base, _ = _walk_forward_oof_predictions(base_rows, prior_strength=20.0)
    _, oof_pert, _ = _walk_forward_oof_predictions(perturbed, prior_strength=20.0)
    assert oof_base[:35] == oof_pert[:35]


def test_market_stratification_separates_markets() -> None:
    """MONEYLINE vs SPREAD vs TOTAL stay isolated with distinct caps and knots."""
    rows = (
        _make_rows("MONEYLINE", [(0.65, 22, 13, -150), (0.88, 54, 6, -250)])
        + _make_rows("SPREAD", [(0.65, 18, 22, -110), (0.85, 16, 24, -110)])
        + _make_rows("TOTAL", [(0.65, 20, 20, -110), (0.85, 15, 25, -110)])
    )
    artifact = fit_market_calibration_lock(rows, min_bucket_n=30, prior_strength=20.0)

    ml_out = calibrate_to_locked_tier(88, "MONEYLINE", artifact)
    sp_out = calibrate_to_locked_tier(85, "SPREAD", artifact)
    tot_out = calibrate_to_locked_tier(85, "TOTAL", artifact)
    prop_out = calibrate_to_locked_tier(85, "PLAYER_PROP", artifact)

    assert ml_out["locked_hit_prob"] > sp_out["locked_hit_prob"]
    assert ml_out["display_conviction_int"] >= 80
    assert ml_out["tier_certified"] is True
    assert ml_out["refusal_reason"] is None

    assert sp_out["display_conviction_int"] < 80
    assert sp_out["tier_certified"] is False
    assert sp_out["refusal_reason"] is not None

    assert tot_out["display_conviction_int"] < 80
    assert tot_out["tier_certified"] is False

    assert prop_out["display_conviction_int"] == 50
    assert prop_out["tier_certified"] is False


def test_80_plus_refusal_gates_hit_rate_sample_and_wilson_lower_bound() -> None:
    """Refuse 80/100+ whenever decided < 30, hit < 78%, or Wilson lower < 0.70."""
    # Case 1: 18/18 perfect wins (decided=18 < 30) -> must still refuse 80+
    thin_perfect = _make_rows("MONEYLINE", [(0.92, 18, 0, -250)])
    art_thin = fit_market_calibration_lock(thin_perfect, min_bucket_n=30, prior_strength=20.0)
    res_thin = calibrate_to_locked_tier(92, "MONEYLINE", art_thin)
    assert res_thin["display_conviction_int"] <= 79
    assert res_thin["tier_certified"] is False
    assert res_thin["refusal_reason"] is not None

    # Case 2: 60/80 = 75% (< 78% threshold even though decided=80 >= 30)
    sub_78 = _make_rows("MONEYLINE", [(0.86, 60, 20, -200)])
    art_sub = fit_market_calibration_lock(sub_78, min_bucket_n=30, prior_strength=20.0)
    res_sub = calibrate_to_locked_tier(86, "MONEYLINE", art_sub)
    assert res_sub["display_conviction_int"] <= 79
    assert res_sub["tier_certified"] is False

    # Case 3: 24/30 = 80.0% (>= 78% and n=30, BUT Wilson 95% lower bound is 0.6269 < 0.70)
    low_wilson = _make_rows("MONEYLINE", [(0.88, 24, 6, -220)])
    art_wl = fit_market_calibration_lock(low_wilson, min_bucket_n=30, prior_strength=20.0)
    res_wl = calibrate_to_locked_tier(88, "MONEYLINE", art_wl)
    assert res_wl["display_conviction_int"] <= 79
    assert res_wl["tier_certified"] is False


def test_inversion_detection_and_tier_status_labels() -> None:
    """Inversion detector flags mid tiers out-hitting higher raw confidence tiers."""
    assert classify_tier_status(10, 0.0) == "INSUFFICIENT_SAMPLE"
    assert classify_tier_status(20, -0.05) == "OVERCONFIDENT_BLOCKED"
    assert classify_tier_status(20, 0.01) == "EARLY_SIGNAL"
    assert classify_tier_status(35, 0.02) == "LOCKED_CALIBRATED"
    assert classify_tier_status(35, 0.08) == "UNDERCONFIDENT"

    inv_rows = _make_rows(
        "SPREAD",
        [(0.65, 22, 13, -110), (0.85, 14, 26, -110)],
    )
    art = fit_market_calibration_lock(inv_rows, min_bucket_n=30, prior_strength=20.0)
    sp = art["markets"]["SPREAD"]
    assert sp["inversions_detected"] is True
    assert len(sp["inversions_10pt"]) >= 1


def test_units_actual_vs_flat_110_and_roi() -> None:
    """Actual units use recorded American price when available alongside flat -110."""
    rows = [
        {"id": "u1", "p": 0.65, "result": "WIN", "pick_type": "MONEYLINE", "lock_price": 150},
        {"id": "u2", "p": 0.65, "result": "LOSS", "pick_type": "MONEYLINE", "lock_price": 150},
        {"id": "u3", "p": 0.65, "result": "PUSH", "pick_type": "MONEYLINE", "lock_price": 150},
    ]
    art = fit_market_calibration_lock(rows)
    ml = art["markets"]["MONEYLINE"]
    assert ml["wlp"] == {"wins": 1, "losses": 1, "pushes": 1, "settled": 3}
    assert ml["units"]["actual"] == 0.5
    assert ml["units"]["actual_priced_picks"] == 3
    assert ml["units"]["flat_110"] == round(100.0 / 110.0 - 1.0, 2)


def test_prod_settled_sample_full_improvement_and_committed_artifact() -> None:
    """Verify OOF calibration beats raw on real sample and matches committed JSON."""
    assert DEFAULT_CSV.exists()
    assert DEFAULT_OUT.exists()

    rows = load_csv_rows(DEFAULT_CSV)
    assert len(rows) == 2662

    artifact = build_lock_artifact(
        rows,
        min_bucket_n=30,
        prior_strength=20.0,
        source_meta={
            "inputs": [
                "csv:apps/web/__tests__/calibration-audit/evidence/prod-settled-sample-full.csv(2662)"
            ],
            "chronological_order": "ascending_walk_forward",
        },
    )
    ba = compute_before_after_metrics(rows, artifact)
    overall = ba["overall"]
    assert overall["oof_locked_ece"] <= overall["raw_ece"]
    assert overall["oof_locked_brier"] < overall["raw_brier"]

    for mkt in ("SPREAD", "TOTAL", "MONEYLINE", "ALL"):
        m_ba = ba["markets"][mkt]
        assert m_ba["oof_locked_ece"] <= m_ba["raw_ece"]
        assert m_ba["oof_locked_brier"] < m_ba["raw_brier"]
        # None of the live markets clear the 80/100+ walk-forward empirical bar
        capped = calibrate_to_locked_tier(95, mkt, artifact)
        assert capped["display_conviction_int"] <= 79
        assert capped["tier_certified"] is False

    committed = json.loads(DEFAULT_OUT.read_text(encoding="ascii"))
    assert committed["artifact_sha256"] == artifact["artifact_sha256"]


def test_pure_seven_bit_ascii_and_lf_endings() -> None:
    """All deliverables (script, tests, JSON artifact) must be pure 7-bit ASCII with LF."""
    script_path = Path(__file__).resolve().parent / "confidence_tier_calibration_lock.py"
    test_path = Path(__file__).resolve()
    for path in (script_path, test_path, DEFAULT_OUT):
        raw = path.read_bytes()
        assert b"\r\n" not in raw, f"CRLF found in {path}"
        assert all(b < 128 for b in raw), f"Non-ASCII byte found in {path}"


def test_mixed_inputs_preserve_idless_rows_and_sort_chronologically(tmp_path: Path) -> None:
    """ID-less rows across CSV and extra JSON must not collide on row-0 and must sort by _ts."""
    csv_path = tmp_path / "base.csv"
    csv_path.write_text(
        "p,result,pick_type,settled_at\n0.72,WIN,SPREAD,2026-12-02T20:00:00Z\n",
        encoding="utf-8",
    )
    extra_json = tmp_path / "extra.json"
    extra_rows = [
        {
            "p": 0.61,
            "result": "LOSS",
            "pick_type": "TOTAL",
            "settled_at": "2026-12-01T20:00:00Z",
        }
    ]
    extra_json.write_text(json.dumps(extra_rows), encoding="utf-8")
    out_json = tmp_path / "out.json"
    rc = lock_main(
        ["--csv", str(csv_path), "--extra-json", str(extra_json), "--out", str(out_json)]
    )
    assert rc == 0
    art = json.loads(out_json.read_text(encoding="ascii"))
    assert art["markets"]["ALL"]["wlp"]["settled"] == 2

    re_norm = normalize_rows(
        [
            {
                "id": "",
                "_has_explicit_id": False,
                "p": 0.72,
                "result": "WIN",
                "pick_type": "SPREAD",
                "_ts": 200.0,
            },
            {
                "id": "",
                "_has_explicit_id": False,
                "p": 0.61,
                "result": "LOSS",
                "pick_type": "TOTAL",
                "_ts": 100.0,
            },
        ]
    )
    assert re_norm[0]["_ts"] == 100.0
    assert re_norm[1]["_ts"] == 200.0
