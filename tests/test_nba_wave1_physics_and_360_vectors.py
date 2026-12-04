#!/usr/bin/env python3
"""
tests/test_nba_wave1_physics_and_360_vectors.py

Wave 1 verification suite for modern NBA physics calibration, BK-547
`_AntitheticPairedRNG` variance reduction, true per-world 360 vector emission
and accounting conservation, and removal of synthetic 0.24x/0.255x scalars
and `_rebalance_conserved_pace_fga` from `nba_conserved_360_board_builder.py`.

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (  # noqa: E402
    _AntitheticPairedRNG,
)
from intelligence.nba.props.nba_conserved_360_board_builder import (  # noqa: E402
    _normalize_sim_worlds,
    assert_nba_filipe_conservation,
    build_nba_360_board,
)
from intelligence.nba.sim.nba_zero_book_possession_simulator import (  # noqa: E402
    MODERN_NBA_ORTG,
    MODERN_NBA_PACE,
    SAMPLE_PACKET_PATH,
    STAGE0_TRUTH_LATEST_PATH,
    simulate_nba_game_10k_worlds,
)

SIM_PATH = REPO_ROOT / "intelligence" / "nba" / "sim" / "nba_zero_book_possession_simulator.py"
BUILDER_PATH = REPO_ROOT / "intelligence" / "nba" / "props" / "nba_conserved_360_board_builder.py"
TEST_PATH = Path(__file__).resolve()


def _load_sample_packet() -> dict:
    return json.loads(SAMPLE_PACKET_PATH.read_text(encoding="utf-8"))


def _load_stage0_truth() -> dict:
    return json.loads(STAGE0_TRUTH_LATEST_PATH.read_text(encoding="utf-8"))


def _synthetic_healthy_rosters() -> dict:
    def _make_team(prefix: str) -> list[dict]:
        players = []
        for i in range(10):
            is_st = i < 5
            players.append(
                {
                    "player_id": f"{prefix}_{i+1}",
                    "player_name": f"{prefix} Player {i+1}",
                    "position": "PG" if i in (0, 5) else ("C" if i in (4, 9) else "SF"),
                    "MIN": 34.0 - 1.5 * i if is_st else 16.0 - 1.2 * (i - 5),
                    "USG": 26.0 - 2.0 * i if is_st else 16.0,
                    "FGA": 16.0 - 1.5 * i if is_st else 6.0,
                    "PTS": 19.5 - 1.8 * i if is_st else 7.0,
                    "PotAST": 6.0 if i == 0 else (3.5 if is_st else 1.8),
                    "RebChances": 11.0 if i in (4, 9) else 5.5,
                    "REB_p36": 11.5 if i in (4, 9) else 5.0,
                    "TsPct": 0.580,
                    "pf_per_36": 3.0 if i in (4, 9) else 2.3,
                    "ft_pct": 0.84 if i < 2 else 0.78,
                    "starter_rate": 1.0 if is_st else 0.0,
                    "is_rim_protector": i in (4, 9),
                }
            )
        return players

    return {"home": _make_team("HOM"), "away": _make_team("AWY")}


@pytest.fixture(scope="module")
def sample_sim() -> dict:
    pkt = _load_sample_packet()
    s0 = _load_stage0_truth()
    return simulate_nba_game_10k_worlds(
        pkt,
        stage0_truth=s0,
        n_worlds=2000,
        seed=20261204,
        strip_l26=True,
    )


def test_pure_7bit_ascii_and_no_synthetic_scalars() -> None:
    for path in (SIM_PATH, BUILDER_PATH, TEST_PATH):
        raw = path.read_bytes()
        assert all(b < 128 for b in raw), f"Non-ASCII byte detected in {path}"

    builder_src = BUILDER_PATH.read_text(encoding="ascii")
    assert "_rebalance_conserved_pace_fga" not in builder_src
    assert not re.search(r"\b0\.24\b", builder_src), "Synthetic 0.24 scalar still present"
    assert not re.search(r"\b0\.255\b", builder_src), "Synthetic 0.255 scalar still present"


def test_modern_nba_physics_calibration_pace_ortg_total(sample_sim: dict) -> None:
    assert abs(MODERN_NBA_PACE - 99.5) < 1e-6
    assert abs(MODERN_NBA_ORTG - 114.8) < 1e-6

    # 1. Sample packet (with Embiid OUT, unshifted 112.0 ORtg) lands in modern NBA total band [218.0, 236.0]
    assert 218.0 <= sample_sim["expected_total"] <= 236.0
    tw = sample_sim["team_world_arrays"]
    mean_poss_h = float(np.mean(tw["home_poss"]))
    mean_poss_a = float(np.mean(tw["away_poss"]))
    assert 96.5 <= mean_poss_h <= 102.5
    assert 96.5 <= mean_poss_a <= 102.5

    # 2. Neutral modern NBA baseline packet lands right around ~228.5 total, ~99.5 poss, ~114.8 ORtg
    neutral_pkt = {
        "game_id": "WAVE1_NEUTRAL_2026",
        "home_team": "BOS",
        "away_team": "OKC",
        "as_of": "2026-12-04T12:00:00Z",
        "kickoff_utc": "2026-12-05T00:00:00Z",
        "layers": {
            "L01_nba_schedule_and_tipoff": {"signals": {"home_is_b2b": False, "away_is_b2b": False}},
            "L02_nba_pace_and_four_factors_prior": {"signals": {"expected_game_pace": 99.5, "league_avg_pace": 99.5}},
            "L03_nba_net_rating_and_lrapm": {
                "signals": {
                    "home_ortg_adj": 114.8,
                    "home_drtg_adj": 114.8,
                    "away_ortg_adj": 114.8,
                    "away_drtg_adj": 114.8,
                }
            },
        },
    }
    neutral_sim = simulate_nba_game_10k_worlds(
        neutral_pkt,
        stage0_truth={},
        rosters=_synthetic_healthy_rosters(),
        n_worlds=2000,
        seed=20261204,
        enforce_allowlist=False,
    )
    ntw = neutral_sim["team_world_arrays"]
    n_poss_h = float(np.mean(ntw["home_poss"]))
    n_poss_a = float(np.mean(ntw["away_poss"]))
    n_ortg_h = float(np.mean(ntw["home_pts"])) / n_poss_h * 100.0
    n_ortg_a = float(np.mean(ntw["away_pts"])) / n_poss_a * 100.0

    assert 222.0 <= neutral_sim["expected_total"] <= 236.0
    assert abs(neutral_sim["expected_total"] - 228.5) <= 4.0
    assert abs(n_poss_h - 99.5) <= 2.0
    assert abs(n_poss_a - 99.5) <= 2.0
    assert abs(0.5 * (n_ortg_h + n_ortg_a) - 114.8) <= 2.5


def test_antithetic_paired_rng_variance_reduction_vs_naive(sample_sim: dict) -> None:
    m_half = 500
    n = 2 * m_half
    base_rng = np.random.default_rng(12345)
    paired_rng = _AntitheticPairedRNG(base_rng, m_half)

    u = paired_rng.random(n)
    z = paired_rng.normal(0.0, 1.0, size=n)
    assert np.allclose(u[m_half:], 1.0 - u[:m_half], atol=1e-12)
    assert np.allclose(z[m_half:], -z[:m_half], atol=1e-12)
    assert abs(float(np.mean(z))) < 1e-12

    # Compare estimator variance on a monotone scoring payoff across 40 trials
    anti_means = []
    naive_means = []
    for trial in range(40):
        rng_a = _AntitheticPairedRNG(np.random.default_rng(1000 + trial), m_half)
        z_a = rng_a.normal(0.0, 1.0, size=n)
        payoff_a = 114.8 + 10.5 * z_a + 0.4 * (z_a ** 2 - 1.0)
        anti_means.append(float(np.mean(payoff_a)))

        rng_n = np.random.default_rng(2000 + trial)
        z_n = rng_n.normal(0.0, 1.0, size=n)
        payoff_n = 114.8 + 10.5 * z_n + 0.4 * (z_n ** 2 - 1.0)
        naive_means.append(float(np.mean(payoff_n)))

    assert np.var(anti_means) < 0.25 * np.var(naive_means)
    assert abs(float(np.mean(anti_means)) - 114.8) < 0.15

    # Also verify simulator's built-in Rizzo antithetic variance reduction
    rvr = sample_sim["rizzo_variance_reduction"]
    assert rvr["antithetic_variance_reduction_pct"] > 10.0
    assert rvr["combined_variance_reduction_pct"] > 45.0


def test_per_world_accounting_conservation_and_360_vectors(sample_sim: dict) -> None:
    n = sample_sim["n_worlds"]
    tw = sample_sim["team_world_arrays"]
    per = sample_sim["period_world_arrays"]

    required_keys = (
        "1Q_PTS",
        "1H_PTS",
        "OREB",
        "DREB",
        "PRA",
        "PR",
        "PA",
        "RA",
        "STOCKS",
        "DD",
        "TD",
        "FIRST_BASKET",
    )

    fb_total_per_world = np.zeros(n, dtype=np.float64)
    for side in ("home", "away"):
        p_dict = sample_sim["player_world_arrays"][side]
        sum_pts = np.zeros(n, dtype=np.float64)
        sum_reb = np.zeros(n, dtype=np.float64)
        sum_oreb_dreb = np.zeros(n, dtype=np.float64)
        sum_1q_pts = np.zeros(n, dtype=np.float64)
        sum_1h_pts = np.zeros(n, dtype=np.float64)

        for pname, p in p_dict.items():
            for rk in required_keys:
                assert rk in p, f"Missing {rk} in {side}.{pname}"
                assert len(p[rk]) == n

            # 1Q_PTS <= 1H_PTS <= PTS
            assert np.all(p["1Q_PTS"] >= 0.0)
            assert np.all(p["1Q_PTS"] <= p["1H_PTS"] + 1e-9)
            assert np.all(p["1H_PTS"] <= p["pts"] + 1e-9)

            # OREB + DREB == REB
            assert np.allclose(p["OREB"] + p["DREB"], p["reb"], atol=1e-9)

            # Combo identities
            assert np.allclose(p["PRA"], p["pts"] + p["reb"] + p["ast"], atol=1e-9)
            assert np.allclose(p["PR"], p["pts"] + p["reb"], atol=1e-9)
            assert np.allclose(p["PA"], p["pts"] + p["ast"], atol=1e-9)
            assert np.allclose(p["RA"], p["reb"] + p["ast"], atol=1e-9)
            assert np.allclose(p["STOCKS"], p["stl"] + p["blk"], atol=1e-9)

            # DD / TD indicator consistency
            cats_ge10 = (
                (p["pts"] >= 10.0).astype(np.int32)
                + (p["reb"] >= 10.0).astype(np.int32)
                + (p["ast"] >= 10.0).astype(np.int32)
                + (p["stl"] >= 10.0).astype(np.int32)
                + (p["blk"] >= 10.0).astype(np.int32)
            )
            assert np.array_equal(p["DD"], (cats_ge10 >= 2).astype(np.float64))
            assert np.array_equal(p["TD"], (cats_ge10 >= 3).astype(np.float64))

            sum_pts += p["pts"]
            sum_reb += p["reb"]
            sum_oreb_dreb += p["OREB"] + p["DREB"]
            sum_1q_pts += p["1Q_PTS"]
            sum_1h_pts += p["1H_PTS"]
            fb_total_per_world += p["FIRST_BASKET"]

        assert np.allclose(sum_pts, tw[f"{side}_pts"], atol=1e-6)
        assert np.allclose(sum_reb, tw[f"{side}_reb"], atol=1e-6)
        assert np.allclose(sum_oreb_dreb, tw[f"{side}_reb"], atol=1e-6)
        assert np.allclose(sum_1q_pts, per["Q1"][f"{side}_pts"], atol=1e-6)
        assert np.allclose(sum_1h_pts, per["Q1"][f"{side}_pts"] + per["Q2"][f"{side}_pts"], atol=1e-6)

    assert np.all(fb_total_per_world <= 1.0 + 1e-9)
    assert float(np.sum(fb_total_per_world) / n) <= 1.0 + 1e-9


def test_board_builder_consumes_true_vectors_directly(sample_sim: dict) -> None:
    norm = _normalize_sim_worlds(sample_sim)
    for side in ("home", "away"):
        opt = norm[side]["optional_arrays"]
        assert "pra" in opt
        assert "stocks" in opt
        assert "h1_pts" in opt

    audit = assert_nba_filipe_conservation(sample_sim)
    assert audit["passed"] is True
    assert audit["overall_max_abs_err"] < 1e-6

    board = build_nba_360_board(
        sim_worlds=sample_sim,
        n_bootstrap=200,
        bca_max_rows=200,
        seed=20261204,
    )
    assert board["filipe_conservation_audit"]["passed"] is True
    assert board["player_props"]["prop_families_count"] == 21


def test_no_era_shift_two_sided_l25_and_unbiased_first_basket() -> None:
    from intelligence.nba.props.nba_conserved_360_board_builder import NBA_PROP_FAMILIES

    assert "1H_PTS" in NBA_PROP_FAMILIES
    sim_src = SIM_PATH.read_text(encoding="ascii")
    assert "era_shift" not in sim_src, "era_shift hack must be deleted from simulator"

    def _base_pkt(h_adj: float = 0.0, a_adj: float = 0.0) -> dict:
        return {
            "game_id": "WAVE5_PHYSICS_TEST",
            "home_team": "BOS",
            "away_team": "OKC",
            "as_of": "2026-12-04T12:00:00Z",
            "kickoff_utc": "2026-12-05T00:00:00Z",
            "layers": {
                "L01_nba_schedule_and_tipoff": {"signals": {"home_is_b2b": False, "away_is_b2b": False, "home_tip_win_prob": 0.50}},
                "L02_nba_pace_and_four_factors_prior": {"signals": {"expected_game_pace": 99.5, "league_avg_pace": 99.5}},
                "L03_nba_net_rating_and_lrapm": {
                    "signals": {
                        "home_ortg_adj": 114.8,
                        "home_drtg_adj": 114.8,
                        "away_ortg_adj": 114.8,
                        "away_drtg_adj": 114.8,
                    }
                },
                "L25_nba_80_rules_interactions_and_treecomp": {
                    "signals": {
                        "home_rules_80_net_firewall_adjustment": h_adj,
                        "away_rules_80_net_firewall_adjustment": a_adj,
                    }
                },
            },
        }

    rosters = _synthetic_healthy_rosters()
    sim_neutral = simulate_nba_game_10k_worlds(
        _base_pkt(0.0, 0.0),
        stage0_truth={},
        rosters=rosters,
        n_worlds=2000,
        seed=20261204,
        enforce_allowlist=False,
    )
    sim_away_boost = simulate_nba_game_10k_worlds(
        _base_pkt(0.0, 2.0),
        stage0_truth={},
        rosters=rosters,
        n_worlds=2000,
        seed=20261204,
        enforce_allowlist=False,
    )
    assert sim_away_boost["expected_away_pts"] > sim_neutral["expected_away_pts"] + 0.5
    assert abs(sim_away_boost["expected_home_pts"] - sim_neutral["expected_home_pts"]) < 0.3

    # FIRST_BASKET symmetry on identical rosters and 50/50 tipoff
    fb_home = sum(float(np.sum(p["FIRST_BASKET"])) for p in sim_neutral["player_world_arrays"]["home"].values())
    fb_away = sum(float(np.sum(p["FIRST_BASKET"])) for p in sim_neutral["player_world_arrays"]["away"].values())
    fb_tot = fb_home + fb_away
    assert fb_tot > 0.0
    assert abs((fb_home / fb_tot) - 0.50) < 0.06, f"FIRST_BASKET home bias detected: {fb_home}/{fb_tot}"
