"""Cycle 17.1 regression tests distilled from the Week 11 weekend post-mortem (2026-11-23).

These tests assert structural invariants and calibration quality. They deliberately do NOT assert a
target win rate: the Nov 22 card is only ~44 plays, which is noise-dominated.
"""
from __future__ import annotations

import pytest
import json
import sys
from pathlib import Path

import numpy as np

from intelligence.gates.sniper_stage5_conjunction_gate import (
    build_sniper_and_research_cards,
    check_postmortem_structural_guards,
)

REPO = Path(__file__).resolve().parents[2]


def _prop(**kw):
    base = {
        "id": "T|player|market",
        "matchup": "AAA@BBB",
        "player": "Test Player",
        "market": "receptions",
        "position": "WR",
        "direction": "UNDER",
        "line": 3.5,
        "sim_mean": 2.5,
        "calibrated_prob": 0.58,
        "market_fair_prob": 0.50,
        "wilson_lower_90": 0.54,
        "edge_vs_market": 0.08,
        "publishAllowed": True,
    }
    base.update(kw)
    return base


def test_mean_direction_conflict_blocks_under_above_line_and_over_below_line():
    assert check_postmortem_structural_guards(_prop(direction="UNDER", line=1.5, sim_mean=1.72))["decision"] == "PASS_MEAN_DIRECTION_CONFLICT"
    assert check_postmortem_structural_guards(_prop(direction="UNDER", line=1.5, sim_mean=1.5))["publishAllowed"] is False
    assert check_postmortem_structural_guards(_prop(direction="OVER", line=40.5, sim_mean=38.0))["decision"] == "PASS_MEAN_DIRECTION_CONFLICT"
    ok = check_postmortem_structural_guards(_prop(direction="UNDER", line=3.5, sim_mean=2.5))
    assert ok["publishAllowed"] is True and ok["decision"] == "CLEAR"
    # legacy candidate without the optional fields is untouched
    assert check_postmortem_structural_guards({"matchup": "X@Y", "calibrated_prob": 0.6})["publishAllowed"] is True
    # sub-50% calibrated probability on a two-way prop is rejected
    low = check_postmortem_structural_guards(_prop(calibrated_prob=0.43))
    assert low["decision"] == "PASS_SUB_50_CALIBRATED_PROB"
    # TD / FG markets are exempt from the sub-50 rule (they are priced as binary longshots)
    assert check_postmortem_structural_guards(_prop(market="anytime_td", line=0.5, sim_mean=0.3, calibrated_prob=0.43))["publishAllowed"] is True


def test_returning_rb_under_guard_blocks_low_healthy_gp_rush_unders():
    blocked = check_postmortem_structural_guards(
        _prop(market="rush_yds", position="RB", line=55.5, sim_mean=36.0, healthy_gp=4)
    )
    assert blocked["decision"] == "PASS_RETURNING_RB_UNDER_GUARD"
    assert check_postmortem_structural_guards(
        _prop(market="rush_att", position="RB", line=14.5, sim_mean=10.1, healthy_gp=5)
    )["publishAllowed"] is False
    assert check_postmortem_structural_guards(
        _prop(market="rush_yds", position="RB", line=55.5, sim_mean=36.0, healthy_gp=9)
    )["publishAllowed"] is True
    # OVER on a thin-sample RB is not this guard's concern
    assert check_postmortem_structural_guards(
        _prop(market="rush_yds", position="RB", direction="OVER", line=20.5, sim_mean=36.0, healthy_gp=3)
    )["publishAllowed"] is True


def test_trailing_script_rec_under_guard_blocks_fg_plus_underdog_unders():
    # MIN at SF projected -4.07 (a >3 point underdog): receiving / volume Unders are a garbage-time trap
    for mkt in ("receptions", "rec_yds", "pass_att", "pass_comp", "pass_yds"):
        res = check_postmortem_structural_guards(_prop(market=mkt, projected_team_margin=-4.07, line=40.5, sim_mean=30.0))
        assert res["decision"] == "PASS_TRAILING_SCRIPT_REC_UNDER", mkt
    assert check_postmortem_structural_guards(_prop(market="rec_yds", projected_team_margin=-3.51, line=40.5, sim_mean=30.0))["publishAllowed"] is False
    assert check_postmortem_structural_guards(_prop(market="rec_yds", projected_team_margin=-3.0, line=40.5, sim_mean=30.0))["publishAllowed"] is True
    assert check_postmortem_structural_guards(_prop(market="rec_yds", projected_team_margin=6.0, line=40.5, sim_mean=30.0))["publishAllowed"] is True
    # OVERs for trailing teams remain allowed
    assert check_postmortem_structural_guards(
        _prop(market="rec_yds", direction="OVER", projected_team_margin=-9.0, line=40.5, sim_mean=55.0)
    )["publishAllowed"] is True


def test_1q_cointoss_and_high_total_shootout_under_guards():
    first_q = {
        "id": "A@B|1Q|spread", "matchup": "A@B", "period": "1Q", "market_family": "spread",
        "direction": "SPREAD", "edge_vs_market": 0.04, "calibrated_prob": 0.56,
    }
    assert check_postmortem_structural_guards(first_q)["decision"] == "PASS_1Q_COINTOSS_VARIANCE"
    assert check_postmortem_structural_guards({**first_q, "edge_vs_market": 0.07})["publishAllowed"] is True
    assert check_postmortem_structural_guards({**first_q, "period": "1H"})["publishAllowed"] is True

    shootout = {
        "id": "TEN@DAL|full_game|total", "matchup": "TEN@DAL", "period": "full_game", "market_family": "total",
        "direction": "UNDER", "line": 55.5, "market_line": 55.5, "sim_mean": 50.0, "edge_vs_market": 0.2,
    }
    assert check_postmortem_structural_guards(shootout)["decision"] == "PASS_HIGH_TOTAL_SHOOTOUT_UNDER"
    assert check_postmortem_structural_guards({**shootout, "has_weather_or_injury_catalyst": True})["publishAllowed"] is True
    assert check_postmortem_structural_guards({**shootout, "line": 45.5, "market_line": 45.5, "sim_mean": 41.0})["publishAllowed"] is True
    assert check_postmortem_structural_guards({**shootout, "direction": "OVER", "sim_mean": 58.0})["publishAllowed"] is True


def test_guards_are_wired_into_card_builder_and_logged_to_research():
    bad = _prop(id="bad", direction="UNDER", line=1.5, sim_mean=1.9, market="receptions")
    good = _prop(id="good", player="Other Player", direction="UNDER", line=3.5, sim_mean=2.4)
    bundle = build_sniper_and_research_cards([], [bad, good], {})
    published = {c["id"] for c in bundle["sniper_card"] + bundle["standard_card"]}
    assert "bad" not in published
    logged = {c["id"]: c for c in bundle["research_lean_log"]}
    assert logged["bad"]["decision"] == "PASS_MEAN_DIRECTION_CONFLICT"
    assert logged["bad"]["publishAllowed"] is False


def _load_calibrator():
    ops = str(REPO / "scripts" / "ops")
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    if ops not in sys.path:
        sys.path.insert(0, ops)
    from scripts.ops import run_calibrated_slate_and_mnf_card as mod  # noqa: WPS433

    return mod


# Motif Group A (2026-12-03): requires private jevkit package on Windows host
@pytest.mark.host_only
def test_post_sim_iqr_calibration_preserves_exact_integers_and_exact_yardage_means():
    mod = _load_calibrator()
    rng = np.random.default_rng(5)
    n = 4000
    rec = rng.poisson(3.0, size=(n, 3)).astype(np.float32)
    yds = np.where(rec > 0, rec * rng.gamma(4.0, 3.0, size=(n, 3)), 0.0).astype(np.float32)
    sim = {
        "receptions": rec,
        "pass_att": rng.poisson(30.0, size=(n, 3)).astype(np.float32),
        "pass_comp": rng.poisson(19.0, size=(n, 3)).astype(np.float32),
        "rush_att": rng.poisson(12.0, size=(n, 3)).astype(np.float32),
        "pass_yds": rng.gamma(9.0, 25.0, size=(n, 3)).astype(np.float32),
        "rush_yds": yds,
        "rec_yds": yds.copy(),
        "team_fg_made": {"KC": rng.poisson(2.0, size=n).astype(np.float32)},
    }
    out = mod._calibrate_post_sim_scale_for_iqr(sim, {}, {})
    # discrete counts: bit-for-bit identical, still exact integers
    for key in ("receptions", "pass_att", "pass_comp", "rush_att"):
        assert np.array_equal(out[key], sim[key]), key
        assert np.all(out[key] == np.round(out[key])), key
    assert np.array_equal(out["team_fg_made"]["KC"], sim["team_fg_made"]["KC"])
    # yardage: column means preserved to numeric precision, zero-stat worlds stay exactly 0.0
    for key in ("pass_yds", "rush_yds", "rec_yds"):
        assert np.allclose(out[key].mean(axis=0), sim[key].mean(axis=0), rtol=2e-3), key
        assert np.all(out[key][sim[key] == 0.0] == 0.0), key
        assert float(out[key].min()) >= 0.0, key


# Motif Group A (2026-12-03): requires private jevkit package on Windows host
@pytest.mark.host_only
def test_healthy_usage_tuning_excludes_injury_exit_weeks_in_eb_rush_weight():
    mod = _load_calibrator()
    base = {"rush_att": 46.0, "rush_yds": 230.0, "rush_tds": 2.0, "l4_gp": 4}
    weeks = {
        4: {"rush_att": 2.0, "rush_yds": 5.0},      # injury exit game (8% snaps)
        8: {"rush_att": 21.0, "rush_yds": 98.0, "rush_tds": 1.0},
        9: {"rush_att": 19.0, "rush_yds": 89.0, "rush_tds": 1.0},
        10: {"rush_att": 23.0, "rush_yds": 106.0},
    }
    rebuilt = mod._rebuild_usage_from_weeks(base, weeks, healthy={8, 9, 10})
    assert rebuilt is not None
    assert rebuilt["rush_att"] == 63.0 and rebuilt["rush_yds"] == 293.0
    assert rebuilt["rush_att"] / 3 >= 20.0  # healthy bell-cow rate, not dragged to 12.3 by the 2-carry exit game
    assert rebuilt["l4_gp"] == 3
    assert rebuilt["ewma_rush_att_pg"] > 18.0
    assert mod._rebuild_usage_from_weeks(base, weeks, healthy={99}) is None

    # the simulator's EB builders must read healthy_gp / healthy_pbp_usage
    src = (REPO / "scripts" / "ops" / "run_nov22_sun_mon_jev_pass3_and_variations.py").read_text(encoding="utf-8")
    assert 'pl.get("healthy_gp") or pl.get("player_gp")' in src
    assert 'pl.get("healthy_pbp_usage") or pl.get("pbp_usage")' in src


def test_cycle17_1_oos_calibration_and_guard_invariants():
    cmp_doc = json.loads((REPO / "data/eval/cycle17_vs_cycle16_oos_nov22_comparison_2026_11_23.json").read_text(encoding="utf-8"))
    board = cmp_doc["cycle17_oos_full_board"]["props"]
    base = cmp_doc["cycle16_baseline"]["props"]
    # calibration quality on the full 400+ prop board (not on the tiny published card)
    assert board["overall"]["total"] >= 400
    assert abs(board["by_market"]["rush_yds"]["signed_bias"]) < 3.0
    assert abs(board["by_market"]["rush_yds"]["signed_bias"]) < abs(base["by_market"]["rush_yds"]["signed_bias"]) / 3.0
    assert 0.75 <= board["range_80_pct"] <= 0.86
    assert 0.48 <= board["iqr_coverage_pct"] <= 0.60
    assert board["realized_ece_4bin"] < 0.085
    assert cmp_doc["multi_side_games_count"] == 0
    assert max(x["realized_dk_pts"] for x in cmp_doc["dfs_backtest"]["lineups"]) > 130.0

    verdicts = json.loads((REPO / "data/engine/nov22_cycle17_oos_verdicts_2026_11_23.json").read_text(encoding="utf-8"))
    published = [p for p in verdicts["player_prop_verdicts"] if p.get("publishAllowed")]
    assert published, "expected a non-empty published card"
    for p in published:
        side = str(p["recommended"]).split()[0].upper()
        line, mean = float(p["line"]), float(p["sim_mean"])
        if side == "UNDER":
            assert mean < line, p["id"]
        else:
            assert mean > line, p["id"]
        if p["market"] not in ("anytime_td", "fg_made"):
            assert float(p["calibrated_prob"]) >= 0.50, p["id"]
        if p["position"] == "RB" and p["market"] in ("rush_yds", "rush_att") and side == "UNDER":
            assert int(p["healthy_gp"]) > 5, p["id"]
        if p["market"] in ("receptions", "rec_yds", "pass_att", "pass_comp", "pass_yds") and side == "UNDER":
            assert float(p["projected_team_margin"]) > -3.5, p["id"]
        # pass_yds / pass_att remain research-only until the sample supports them
        assert p["market"] not in ("pass_yds", "pass_att"), p["id"]
