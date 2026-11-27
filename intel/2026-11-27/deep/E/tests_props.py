#!/usr/bin/env python3
"""tests_props.py -- known-answer tests for props_model.

Run either way:
    python3 -m pytest -q tests_props.py
    python3 tests_props.py

Every expected value below is derived by hand from the closed form (Poisson
CDF, NB2 pmf, normal tail) and asserted to 3 decimal places.  That is the point:
the engine must reproduce arithmetic that can be checked on paper, so a
distribution rewrite that silently shifts the tail fails here.
"""
from __future__ import annotations

import csv
import math
import os
import random
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import props_model as pm


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def approx(actual: float, expected: float, places: int = 3) -> None:
    if round(actual, places) != round(expected, places):
        raise AssertionError(f"{actual!r} != {expected!r} at {places}dp")


def raises(exc: type[BaseException], fn, *a, **kw) -> None:
    try:
        fn(*a, **kw)
    except exc:
        return
    raise AssertionError(f"{fn.__name__}{a} did not raise {exc.__name__}")


# --------------------------------------------------------------------------
# Poisson: P(X > 1) at lam=2 is 1 - e^-2(1 + 2) = 0.593994
# --------------------------------------------------------------------------

def test_poisson_over_half_line() -> None:
    approx(pm.Poisson(2.0).p_over(1.5), 0.593994)


def test_poisson_over_two_half() -> None:
    # 1 - e^-2(1 + 2 + 2) = 0.323324
    approx(pm.Poisson(2.0).p_over(2.5), 0.323324)


def test_poisson_small_lambda_under() -> None:
    # 1 - e^-0.5 = 0.393469
    approx(pm.Poisson(0.5).p_over(0.5), 0.393469)


def test_poisson_zero_line() -> None:
    # over 0.5 at lam=4 is 1 - e^-4 = 0.981684
    approx(pm.Poisson(4.0).p_over(0.5), 0.981684)
    approx(pm.Poisson(4.0).p_under(0.5), math.exp(-4.0))


def test_poisson_push_at_whole_line() -> None:
    d = pm.Poisson(2.0)
    # P(X = 2) = e^-2 * 4/2 = 0.270671
    approx(d.p_push(2.0), 0.270671)
    # 0.323324 / (1 - 0.270671) = 0.443361
    approx(d.p_over(2.0), 0.443361)
    approx(d.p_over(2.0) + d.p_under(2.0), 1.0, 6)


def test_poisson_moments_and_normalisation() -> None:
    d = pm.Poisson(3.0)
    approx(d.mean(), 3.0, 9)
    approx(d.var(), 3.0, 9)
    total = sum(d.pmf(k) for k in range(60))
    approx(total, 1.0, 9)


def test_poisson_large_lambda_is_stable() -> None:
    # Summing the pmf to 400 leaves ~5e-14 of upper tail, so the complement is
    # itself the exact check: P(X > 149.5) = 1 - CDF(149) = 0.510858.
    d = pm.Poisson(150.0)
    approx(d.p_over(149.5), 0.510858, 6)
    assert d.p_over(120.5) > 0.99
    approx(d.p_over(149.5) + d.p_under(149.5), 1.0, 9)


def test_poisson_rejects_bad_lambda() -> None:
    raises(ValueError, pm.Poisson, 0.0)
    raises(ValueError, pm.Poisson, -1.0)


# --------------------------------------------------------------------------
# Negative binomial: Var = lam + alpha*lam^2, alpha -> 0 recovers Poisson
# --------------------------------------------------------------------------

def test_negbin_pmf_closed_form() -> None:
    d = pm.NegBin(2.0, 0.5)      # r=2, p=0.5
    approx(d.pmf(0), 0.25, 6)    # p^2
    approx(d.pmf(1), 0.25, 6)    # 2 * p^2 * q
    approx(sum(d.pmf(k) for k in range(4000)), 1.0, 3)


def test_negbin_moments() -> None:
    d = pm.NegBin(2.0, 0.5)
    approx(d.mean(), 2.0, 9)
    approx(d.var(), 4.0, 9)      # 2 + 0.5 * 4


def test_negbin_tends_to_poisson() -> None:
    nb = pm.NegBin(2.0, 1e-9)
    po = pm.Poisson(2.0)
    for line in (0.5, 1.5, 2.5, 3.5):
        approx(nb.p_over(line), po.p_over(line), 4)


def test_negbin_heavier_tail_than_poisson() -> None:
    nb = pm.NegBin(6.0, 0.4)
    po = pm.Poisson(6.0)
    assert nb.p_over(12.5) > po.p_over(12.5)
    assert nb.var() > po.var()


def test_negbin_rejects_negative_alpha() -> None:
    raises(ValueError, pm.NegBin, 2.0, -0.1)


# --------------------------------------------------------------------------
# Normal with variance floor
# --------------------------------------------------------------------------

def test_normal_tail_matches_closed_form() -> None:
    # mu=250 sd=40 -> z = -0.0125, 1 - Phi = 0.504986
    approx(pm.NormalDist(250.0, 40.0).p_over(249.5), 0.504986)


def test_normal_variance_floor_binds() -> None:
    d = pm.NormalDist(250.0, 1.0, sd_floor=8.0)
    approx(d.sd, 8.0, 9)
    assert d.floor_bound
    # z = (260-250)/8 = 1.25 -> 1 - Phi = 0.105650
    approx(d.p_over(260.0), 0.105650)


def test_normal_floor_not_applied_when_sd_large() -> None:
    d = pm.NormalDist(250.0, 60.0, sd_floor=8.0)
    approx(d.sd, 60.0, 9)
    assert not d.floor_bound


def test_normal_over_under_complement() -> None:
    d = pm.NormalDist(40.0, 12.0)
    approx(d.p_over(45.5) + d.p_under(45.5), 1.0, 9)


# --------------------------------------------------------------------------
# Odds conversion
# --------------------------------------------------------------------------

def test_american_to_decimal_known() -> None:
    approx(pm.american_to_decimal(-110), 1.909091, 6)
    approx(pm.american_to_decimal(150), 2.5, 6)
    approx(pm.american_to_decimal(-300), 1.333333, 6)


def test_decimal_american_round_trip() -> None:
    for a in (-500, -110, -101, 100, 250, 900):
        approx(pm.decimal_to_american(pm.american_to_decimal(a)), a, 6)


def test_fair_odds_from_probability() -> None:
    approx(pm.prob_to_american(0.5), 100.0, 6)
    approx(pm.prob_to_american(0.75), -300.0, 6)
    approx(pm.prob_to_decimal(0.25), 4.0, 9)
    assert pm.prob_to_decimal(0.0) == math.inf


def test_prob_to_fair_american_formats() -> None:
    assert pm.prob_to_fair_american(0.5) == "+100"
    assert pm.prob_to_fair_american(0.8) == "-400"
    assert pm.prob_to_fair_american(0.0) == "n/a"


# --------------------------------------------------------------------------
# De-vig: symmetric books must return 0.5/0.5, asymmetric must normalise
# --------------------------------------------------------------------------

def test_mult_devig_symmetric() -> None:
    o, u = pm.multiplicative_devig(0.523809, 0.523809)
    approx(o, 0.5, 9)
    approx(u, 0.5, 9)


def test_additive_devig_symmetric() -> None:
    o, u = pm.additive_devig(0.523809, 0.523809)
    approx(o, 0.5, 9)
    approx(u, 0.5, 9)


def test_shin_devig_symmetric() -> None:
    o, u = pm.shin_devig(0.523809, 0.523809)
    approx(o, 0.5, 6)
    approx(u, 0.5, 6)


def test_shin_devig_asymmetric_normalises_and_stays_between() -> None:
    po, pu = 1.0 / 1.5, 1.0 / 2.7     # -200 / +170, overround 3.7%
    o, u = pm.shin_devig(po, pu)
    approx(o + u, 1.0, 9)
    mo, _ = pm.multiplicative_devig(po, pu)
    assert mo <= o + 1e-9 <= po + 1e-9  # between proportional and raw
    assert 0.0 < o < 1.0


def test_power_devig_normalises() -> None:
    o, u = pm.power_devig(0.523809, 0.476190)
    approx(o + u, 1.0, 9)


def test_book_line_fair_and_vig() -> None:
    b = pm.BookLine(9.5, -110, -110)
    approx(b.vig(), 0.047619, 6)
    o, u = b.fair("shin")
    approx(o, 0.5, 6)
    approx(u, 0.5, 6)


# --------------------------------------------------------------------------
# Kelly
# --------------------------------------------------------------------------

def test_kelly_known_value() -> None:
    cfg = pm.PricingConfig(kelly_fraction=1.0, kelly_cap=1.0)
    # b = 0.909091; (0.55 * 0.909091 - 0.45) / 0.909091 = 0.055
    approx(pm.kelly_stake(0.55, pm.american_to_decimal(-110), cfg), 0.055, 9)


def test_kelly_fraction_and_cap() -> None:
    cfg = pm.PricingConfig(kelly_fraction=0.5, kelly_cap=1.0)
    approx(pm.kelly_stake(0.55, pm.american_to_decimal(-110), cfg), 0.0275, 9)
    capped = pm.PricingConfig(kelly_fraction=1.0, kelly_cap=0.05)
    approx(pm.kelly_stake(0.9, 3.0, capped), 0.05, 9)


def test_kelly_no_edge_is_zero() -> None:
    cfg = pm.PricingConfig()
    assert pm.kelly_stake(0.45, pm.american_to_decimal(-110), cfg) == 0.0


# --------------------------------------------------------------------------
# Context multipliers
# --------------------------------------------------------------------------

def test_rest_multiplier_monotone() -> None:
    assert pm.rest_multiplier(0) < pm.rest_multiplier(1) < pm.rest_multiplier(3)
    assert pm.rest_multiplier(3) < pm.rest_multiplier(5)
    assert pm.rest_multiplier(-2) == pm.rest_multiplier(0)


def test_adjusted_rate_applies_all_multipliers() -> None:
    ctx = pm.Context(1.10, 1.05, "home", 3)
    approx(pm.adjusted_rate(10.0, ctx), 10.0 * 1.10 * 1.05 * pm.VENUE_MULT["home"], 9)


def test_adjusted_rate_caps() -> None:
    ctx = pm.Context(3.0, 3.0, "neutral", 5)
    assert pm.adjusted_rate(10.0, ctx, cap=25.0) == 25.0


def test_context_rejects_unknown_venue() -> None:
    raises(ValueError, pm.Context(venue="moon").multiplier)


# --------------------------------------------------------------------------
# CSV shrinkage
# --------------------------------------------------------------------------

def _season_csv() -> str:
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["player", "market", "games", "total"])
        w.writerow(["Steady", "rebounds", 60, 480])     # 8.0/g
        w.writerow(["Steady", "rebounds", 60, 480])     # duplicate weight
        w.writerow(["Rookie", "rebounds", 2, 30])       # 15.0/g on 2 games
    return path


def test_shrinkage_pulls_small_sample_toward_prior() -> None:
    path = _season_csv()
    try:
        rates, priors = pm.load_season_csv(path, prior_strength=6.0)
    finally:
        os.unlink(path)
    prior = priors["rebounds"]
    approx(prior, 990.0 / 122.0, 6)
    assert rates[("rookie", "rebounds")] < 15.0          # shrunk down
    assert rates[("rookie", "rebounds")] > prior
    assert rates[("steady", "rebounds")] < 8.0 + 0.05    # long sample barely moves


# --------------------------------------------------------------------------
# Fitting
# --------------------------------------------------------------------------

def test_fit_recovers_poisson_rate() -> None:
    rng = random.Random(11)
    data = [pm.Poisson(7.0).sample(rng) for _ in range(300)]
    f = pm.fit(data)
    assert 6.4 < f.lam < 7.6
    assert f.overdispersed is False
    approx(f.alpha, 0.0, 9)


def test_fit_detects_overdispersion() -> None:
    rng = random.Random(12)
    data = [pm.NegBin(7.0, 0.5).sample(rng) for _ in range(300)]
    f = pm.fit(data)
    assert f.overdispersed is True
    assert f.alpha > 0.2
    assert f.alpha_p < 0.01


def test_fit_needs_minimum_sample() -> None:
    raises(ValueError, pm.fit, [1, 2, 3])


# --------------------------------------------------------------------------
# Calibration
# --------------------------------------------------------------------------

def test_calibrate_exact_values() -> None:
    cal = pm.calibrate([0.5, 0.5], [1, 0])
    approx(cal.brier, 0.25, 9)
    approx(cal.log_loss, math.log(2.0), 9)
    approx(cal.ece, 0.0, 9)


def test_calibrate_perfect_and_awful() -> None:
    good = pm.calibrate([0.99, 0.01], [1, 0])
    bad = pm.calibrate([0.01, 0.99], [1, 0])
    approx(good.brier, 0.0001, 9)
    assert bad.brier > good.brier
    assert bad.log_loss > good.log_loss


# --------------------------------------------------------------------------
# End to end pricing
# --------------------------------------------------------------------------

def _cfg() -> pm.PricingConfig:
    return pm.PricingConfig(family="poisson")


def test_price_leg_prices_a_mispriced_book() -> None:
    # lam=2 -> P(over 1.5)=0.594; book at +100 implies 0.50 raw.
    q = pm.price_leg(2.0, 1.5, pm.BookLine(1.5, 100, -120), _cfg())
    approx(q.p_over, 0.594, 3)
    assert q.edge_over > 0.05
    assert q.side == "over"
    assert q.kelly > 0.0


def test_price_leg_passes_when_book_is_sharp() -> None:
    # Fair price for 0.594 is about -146; give the book exactly that and the
    # vig eats the edge.
    q = pm.price_leg(2.0, 1.5, pm.BookLine(1.5, -146, 146), _cfg())
    assert q.side == "pass"
    assert q.kelly == 0.0


def test_price_leg_flags_the_under_when_model_is_low() -> None:
    q = pm.price_leg(1.0, 1.5, pm.BookLine(1.5, 140, -170), _cfg())
    assert q.p_over < 0.34
    assert q.side == "under"
    approx(q.p_over + q.p_under, 1.0, 9)


def test_price_ladder_is_monotone_in_line() -> None:
    sheet = pm.price_ladder("P", "shots", 3.0, pm.Context(), [0.5, 1.5, 2.5, 3.5],
                            {}, _cfg())
    ps = [l.p_over for l in sheet.legs]
    assert ps == sorted(ps, reverse=True)
    for l in sheet.legs:
        approx(l.p_over + l.p_under, 1.0, 9)


def test_price_sheet_json_round_trips() -> None:
    import json
    sheet = pm.price_ladder("P", "shots", 3.0, pm.Context(), [2.5], {}, _cfg())
    blob = json.loads(json.dumps(sheet.to_json()))
    approx(blob["legs"][0]["p_over"], sheet.legs[0].p_over, 3)


def test_build_dist_normal_has_floor() -> None:
    d = pm.build_dist(30.0, pm.PricingConfig(family="normal", sd_ratio=0.01,
                                             sd_floor=9.0))
    approx(d.sd, 9.0, 9)


def test_build_dist_rejects_unknown_family() -> None:
    raises(ValueError, pm.build_dist, 3.0, pm.PricingConfig(family="cauchy"))


# --------------------------------------------------------------------------
# runner (plain python3; pytest collects the same functions)
# --------------------------------------------------------------------------

def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = []
    for name, fn in tests:
        try:
            fn()
        except Exception:
            failed.append((name, traceback.format_exc()))
            print(f"FAIL {name}")
        else:
            print(f"ok   {name}")
    print(f"\n{len(tests) - len(failed)} passed, {len(failed)} failed, {len(tests)} total")
    for name, tb in failed:
        print(f"\n--- {name} ---\n{tb}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
