"""Unit & known-answer tests for NB2 counting-prop pricing, Shin de-vig, and sigma-floor steam detector."""

from __future__ import annotations

import math

import numpy as np
import pytest

from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    CountingPropContext,
    CountingPropPricer,
    SqliteSteamDetector,
    american_to_decimal,
    count_cdf,
    empirical_bayes_shrink,
    evaluate_calibration,
    fit_overdispersion_lrt,
    fractional_kelly,
    multiplicative_devig,
    nb2_pmf,
    poisson_pmf,
    power_devig,
    price_count_prop,
    price_normal_yardage_rd_only,
    run_synthetic_selftest,
    shin_devig,
)


class TestOddsAndDevig:
    def test_american_to_decimal_known_values(self):
        assert american_to_decimal(-110) == pytest.approx(1.9090909, rel=1e-5)
        assert american_to_decimal(100) == pytest.approx(2.0, rel=1e-6)
        assert american_to_decimal(150) == pytest.approx(2.5, rel=1e-6)
        assert american_to_decimal(-200) == pytest.approx(1.5, rel=1e-6)

    def test_american_zero_rejected(self):
        with pytest.raises(ValueError):
            american_to_decimal(0)

    def test_shin_devig_symmetric_returns_exact_half(self):
        dec = american_to_decimal(-110)
        res = shin_devig(dec, dec)
        assert res["p_a"] == pytest.approx(0.5, abs=1e-6)
        assert res["p_b"] == pytest.approx(0.5, abs=1e-6)
        assert res["p_a"] + res["p_b"] == pytest.approx(1.0, abs=1e-9)
        assert res["overround"] == pytest.approx(0.047619, abs=1e-4)

    def test_shin_devig_asymmetric_normalises_and_reduces_longshot_bias(self):
        fav = american_to_decimal(-300)  # raw 0.75
        dog = american_to_decimal(240)   # raw 0.2941
        shin = shin_devig(fav, dog)
        mult_fav, mult_dog = multiplicative_devig(fav, dog)
        assert shin["p_a"] + shin["p_b"] == pytest.approx(1.0, abs=1e-9)
        # Shin attributes proportionally more vig to the longshot -> favorite fair prob > multiplicative
        assert shin["p_a"] > mult_fav
        assert shin["p_b"] < mult_dog
        assert shin["z"] > 0.0

    def test_power_devig_normalises(self):
        pa, pb = power_devig(american_to_decimal(-150), american_to_decimal(125))
        assert pa + pb == pytest.approx(1.0, abs=1e-9)
        assert 0.5 < pa < 0.65

    def test_fractional_kelly_known_value_and_cap(self):
        # At p=0.60, dec=2.0 -> full Kelly=0.20, 0.25x = 0.05 (at cap)
        assert fractional_kelly(0.60, 2.0, fraction=0.25, max_stake=0.05) == pytest.approx(0.05, abs=1e-6)
        # At p=0.55, dec=2.0 -> full Kelly=0.10, 0.25x = 0.025
        assert fractional_kelly(0.55, 2.0, fraction=0.25, max_stake=0.05) == pytest.approx(0.025, abs=1e-6)
        # Huge edge still hard-capped at 5%
        assert fractional_kelly(0.85, 2.5, fraction=0.25, max_stake=0.05) == pytest.approx(0.05, abs=1e-6)
        # Negative edge -> 0
        assert fractional_kelly(0.45, 1.91, fraction=0.25, max_stake=0.05) == 0.0


class TestCountingDistributionsAndLrt:
    def test_empirical_bayes_shrinkage_kappa6(self):
        # 6 games at 6.0 toward league prior 4.0 with kappa=6 => exact midpoint 5.0
        assert empirical_bayes_shrink(6.0, 6.0, 4.0, kappa=6.0) == pytest.approx(5.0, abs=1e-9)
        # Zero games => exact prior
        assert empirical_bayes_shrink(9.0, 0.0, 4.0, kappa=6.0) == pytest.approx(4.0, abs=1e-9)

    def test_poisson_pmf_and_half_line_known_answer(self):
        # lam=2.0: P(X=0)=e^-2=0.13534, P(X=1)=0.27067, P(X=2)=0.27067 -> P(X>1.5)=0.59399
        assert poisson_pmf(2, 2.0) == pytest.approx(0.27067057, abs=1e-6)
        priced = price_count_prop(lam=2.0, line=1.5, alpha=0.0)
        assert priced["p_push"] == 0.0
        assert priced["p_over_no_push"] == pytest.approx(0.593994, abs=1e-4)
        assert priced["p_under_no_push"] == pytest.approx(0.406006, abs=1e-4)

    def test_poisson_whole_number_conditional_push(self):
        # At lam=2.0, line=2.0: P(X=2)=0.27067, P(X>2)=0.32332 -> conditional over = 0.32332/(1-0.27067) = 0.44332
        priced = price_count_prop(lam=2.0, line=2.0, alpha=0.0)
        assert priced["is_whole_line"] is True
        assert priced["p_push"] == pytest.approx(0.27067, abs=1e-4)
        assert priced["p_over_no_push"] == pytest.approx(0.44332, abs=1e-4)
        assert priced["p_over_no_push"] + priced["p_under_no_push"] == pytest.approx(1.0, abs=1e-9)

    def test_nb2_pmf_known_answer_geometric_case(self):
        # When alpha=1.0 -> r=1 (geometric): p=1/(1+lam). At lam=1.0 -> p=0.5, P(X=1)=0.25
        assert nb2_pmf(0, 1.0, alpha=1.0) == pytest.approx(0.5, abs=1e-9)
        assert nb2_pmf(1, 1.0, alpha=1.0) == pytest.approx(0.25, abs=1e-9)
        assert nb2_pmf(2, 1.0, alpha=1.0) == pytest.approx(0.125, abs=1e-9)

    def test_nb2_collapses_to_poisson_at_zero_alpha(self):
        for k in range(8):
            assert nb2_pmf(k, 3.7, alpha=0.0) == pytest.approx(poisson_pmf(k, 3.7), abs=1e-12)
        assert count_cdf(100, 3.7, alpha=0.0) == pytest.approx(1.0, abs=1e-9)

    def test_nb2_wider_tails_than_poisson(self):
        p_pois = price_count_prop(lam=4.0, line=7.5, alpha=0.0)["p_over_no_push"]
        p_nb2 = price_count_prop(lam=4.0, line=7.5, alpha=0.35)["p_over_no_push"]
        assert p_nb2 > p_pois

    def test_lrt_selects_poisson_on_equidispersed_data(self):
        rng = np.random.default_rng(42)
        lambdas = np.full(300, 4.5)
        counts = rng.poisson(lambdas).tolist()
        fit = fit_overdispersion_lrt(counts, lambdas.tolist())
        assert fit["selected_model"] == "poisson"
        assert fit["alpha"] == 0.0
        assert fit["overdispersed"] is False

    def test_lrt_selects_nb2_on_overdispersed_data(self):
        rng = np.random.default_rng(77)
        true_alpha = 0.30
        r = 1.0 / true_alpha
        lambdas = np.full(500, 6.0)
        p = r / (r + lambdas)
        counts = rng.negative_binomial(r, p).tolist()
        fit = fit_overdispersion_lrt(counts, lambdas.tolist())
        assert fit["selected_model"] == "nb2"
        assert fit["overdispersed"] is True
        assert 0.15 < fit["alpha"] < 0.50
        assert fit["p_value"] < 0.01

    def test_counting_prop_pricer_end_to_end_with_shin(self):
        pricer = CountingPropPricer()
        ctx = CountingPropContext(
            player_rate=7.2,
            sample_games=10.0,
            league_prior_rate=4.2,
            kappa=6.0,
            opponent_mult=1.08,
            pace_mult=1.03,
            venue_mult=1.02,
            rest_mult=1.0,
            alpha=0.12,
        )
        out = pricer.price(ctx, line=5.5, over_american=-110, under_american=-110)
        assert out["model"] == "nb2"
        assert out["lam"] > 6.5
        assert out["shin_devig"]["p_a"] == pytest.approx(0.5, abs=1e-6)
        assert out["edge_over"] > 0.0
        assert 0.0 < out["kelly_over"] <= 0.05

    def test_normal_yardage_strictly_tagged_rd_only(self):
        out = price_normal_yardage_rd_only(mean_yards=60.0, line=59.5)
        assert out["calibration_status"] == "RD_ONLY_NEEDS_HOLDOUT"
        assert 0.50 < out["p_over"] < 0.52
        floored = price_normal_yardage_rd_only(mean_yards=10.0, line=20.0, sd_floor=8.0)
        assert floored["sigma"] == pytest.approx(8.0)
        assert floored["p_over"] == pytest.approx(0.10565, abs=1e-4)

    def test_calibration_metrics(self):
        probs = [0.1, 0.2, 0.8, 0.9] * 25
        outcomes = [0, 0, 1, 1] * 25
        cal = evaluate_calibration(probs, outcomes, n_bins=10)
        assert cal["n"] == 100
        assert cal["brier"] == pytest.approx(0.025, abs=1e-4)
        assert cal["ece"] == pytest.approx(0.15, abs=1e-4)
        assert len(cal["reliability_bins"]) == 4


class TestSqliteSteamDetector:
    def test_flat_tick_jitter_suppressed_by_sigma_floor(self):
        det = SqliteSteamDetector(":memory:", use_sigma_floor=True, default_spread=0.0040)
        fired = 0
        price = 0.5000
        for t in range(300):
            # Tiny +-0.0005 micro bounces inside a 0.0040 spread
            price = 0.5000 + (0.0005 if (t % 4 in (1, 2)) else -0.0005)
            if det.record_tick(float(t), "MKT", "HOME", price, size=1.0, median_spread=0.0040):
                fired += 1
        det.close()
        assert fired == 0

    def test_disabling_sigma_floor_causes_false_positives_on_jitter(self):
        spread = 0.0250  # Realistic 250 bps two-sided prop spread
        det_no_floor = SqliteSteamDetector(":memory:", use_sigma_floor=False, default_spread=spread)
        det_floor = SqliteSteamDetector(":memory:", use_sigma_floor=True, default_spread=spread)
        fp_no_floor = 0
        fp_floor = 0
        for t in range(175):
            # Quiet flat tape followed by a 6-tick sub-spread 204bps quote drift (13.6 bps/s, 1.02 sigma with floor)
            if t < 160:
                p = 0.5000
            else:
                step = min(6, t - 159)
                p = 0.5000 + 0.0034 * step
            if det_no_floor.record_tick(float(t), "MKT", "HOME", p, size=3.0, median_spread=spread):
                fp_no_floor += 1
            if det_floor.record_tick(float(t), "MKT", "HOME", p, size=3.0, median_spread=spread):
                fp_floor += 1
        det_no_floor.close()
        det_floor.close()
        assert fp_no_floor >= 1
        assert fp_floor == 0

    def test_prior_window_detects_real_steam_and_enforces_cooldown(self):
        det = SqliteSteamDetector(":memory:", use_sigma_floor=True, default_spread=0.0040, cooldown_s=90.0)
        alerts = []
        # 150s flat baseline
        for t in range(150):
            det.record_tick(float(t), "NFL_1", "AWAY", 0.5000, size=1.0, median_spread=0.0040)
        # Sharp steam move over 12s (+240 bps, +20 bps/s)
        for step in range(1, 13):
            a = det.record_tick(150.0 + step, "NFL_1", "AWAY", 0.5000 + 0.0020 * step, size=6.0, median_spread=0.0040)
            if a is not None:
                alerts.append(a)
        det.close()
        assert len(alerts) >= 1
        assert alerts[0].z_score >= 4.0
        assert alerts[0].vel_bps_per_s >= 12.0
        assert alerts[0].severity >= 70.0
        assert alerts[0].escalated is False
        # Cooldown suppresses unescalated adjacent ticks
        assert len(alerts) <= 2

    def test_displacement_escalation_overrides_cooldown(self):
        det = SqliteSteamDetector(":memory:", use_sigma_floor=True, default_spread=0.0040, cooldown_s=90.0)
        for t in range(150):
            det.record_tick(float(t), "NFL_2", "HOME", 0.5000, size=1.0, median_spread=0.0040)
        first = None
        for step in range(1, 9):
            a = det.record_tick(150.0 + step, "NFL_2", "HOME", 0.5000 + 0.0026 * step, size=6.0, median_spread=0.0040)
            if a is not None and first is None:
                first = a
        assert first is not None
        # Continue accelerating to >1.5x initial displacement within cooldown
        escalated = None
        for step in range(9, 16):
            a = det.record_tick(150.0 + step, "NFL_2", "HOME", 0.5000 + 0.0030 * step, size=8.0, median_spread=0.0040)
            if a is not None and a.escalated:
                escalated = a
                break
        det.close()
        assert escalated is not None
        assert abs(escalated.displacement_bps) >= 1.5 * abs(first.displacement_bps)

    def test_five_seed_synthetic_selftest_passes_and_beats_unfloored(self):
        res_floored = run_synthetic_selftest(seeds=5, use_sigma_floor=True)
        res_unfloored = run_synthetic_selftest(seeds=5, use_sigma_floor=False)
        assert res_floored["passed"] is True
        assert res_floored["precision"] >= 0.85
        assert res_floored["recall"] >= 0.70
        assert res_floored["precision"] > res_unfloored["precision"]


class TestLearningLoopAndPackageContracts:
    def test_package_exports_canonical_market_api(self):
        from intelligence.markets import (
            CountingPropPricer as PkgPricer,
            SqliteSteamDetector as PkgDetector,
            fit_overdispersion_lrt as pkg_fit_lrt,
            shin_devig as pkg_shin,
        )

        assert PkgPricer is CountingPropPricer
        assert PkgDetector is SqliteSteamDetector
        assert pkg_fit_lrt is fit_overdispersion_lrt
        assert pkg_shin is shin_devig

    def test_permanent_lessons_ledger_includes_2026_11_27_rules(self):
        import json
        from pathlib import Path

        ledger_path = Path(__file__).resolve().parents[3] / "data" / "engine" / "lessons_learned_permanent_ledger.jsonl"
        assert ledger_path.is_file()
        rows = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        required_keys = {"lesson_id", "rule_number", "discovered_date", "title", "root_cause", "permanent_fix", "severity"}
        by_rule = {}
        seen_ids = set()
        for r in rows:
            lid = r["lesson_id"]
            assert lid not in seen_ids
            seen_ids.add(lid)
            rn = int(r.get("rule_number") or 0)
            if rn >= 81:
                assert required_keys.issubset(r.keys())
                by_rule[rn] = r
        for rn in range(81, 87):
            assert rn in by_rule
            assert by_rule[rn]["discovered_date"] == "2026-11-27"
            assert by_rule[rn]["lesson_id"] == f"LL-2026-11-27-{rn:03d}"
