#!/usr/bin/env python3
"""
Unit & Integration Tests for NBA Zero-Bookmaker N=10,000 Simulator (w3-s01).

Covers:
  - Pure 7-bit ASCII & relative Path(__file__) roots across owned files
  - BookmakerContaminationError on injected odds/spread/pinnacle + L26 isolation
  - Stage-0 OUT/DOUBTFUL/BOOK_PULLED exclusion & Stage0NbaRosterContaminationError
  - Exact 10,000 paired antithetic worlds & zero tied worlds
  - Exact per-world box conservation < 1e-6 (MIN, FGA, PTS, AST<=FGM, REB, 3PM<=FGM)
  - Overtime extension +25 team-minutes per OT & multi-OT handling
  - Q4 blowout truncation vs NBA Cup Group Play override
  - Chu/Swartz foul-out DQ=6 ceiling & Duma 3-referee whistle conditioning
  - Weimer timeout/sub cooling, STOR 538 foul-up-3, Sinkhorn/Dwight/NESSIS/Scorekeeper
  - Analytic cross-check (`nba_pace_ot_dist`) KL < 0.15 nats
  - Rizzo antithetic + martingale control-variate variance reduction
  - Live sample verification receipt (`data/nba/nba_sim_verification_receipt.json`)

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (  # noqa: E402
    BookmakerContaminationError,
)
from intelligence.nba.nba_stage0_roster_and_lineup_gate import (  # noqa: E402
    Stage0NbaRosterContaminationError,
)
from intelligence.nba.sim.nba_zero_book_possession_simulator import (  # noqa: E402
    DEFAULT_RECEIPT_PATH,
    L26_KEY,
    SAMPLE_PACKET_PATH,
    STAGE0_TRUTH_LATEST_PATH,
    build_and_write_nba_sim_verification_receipt,
    simulate_nba_game_10k_worlds,
)


SIM_MODULE_PATH = REPO_ROOT / "intelligence" / "nba" / "sim" / "nba_zero_book_possession_simulator.py"
TEST_FILE_PATH = Path(__file__).resolve()


def _load_sample_packet() -> dict:
    return json.loads(SAMPLE_PACKET_PATH.read_text(encoding="utf-8"))


def _load_stage0_truth() -> dict:
    return json.loads(STAGE0_TRUTH_LATEST_PATH.read_text(encoding="utf-8"))


def _synthetic_rosters() -> dict:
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
                    "PTS": 19.0 - 1.8 * i if is_st else 6.8,
                    "PotAST": 6.0 if i == 0 else (3.5 if is_st else 1.8),
                    "RebChances": 11.0 if i in (4, 9) else 5.5,
                    "REB_p36": 11.5 if i in (4, 9) else 5.0,
                    "pf_per_36": 3.0 if i in (4, 9) else 2.3,
                    "ft_pct": 0.84 if i < 2 else 0.76,
                    "starter_rate": 1.0 if is_st else 0.0,
                    "is_rim_protector": i in (4, 9),
                }
            )
        return players

    return {"home": _make_team("PHI"), "away": _make_team("DEN")}


@pytest.fixture(scope="module")
def sample_10k_result() -> dict:
    pkt = _load_sample_packet()
    s0 = _load_stage0_truth()
    return simulate_nba_game_10k_worlds(
        pkt,
        stage0_truth=s0,
        n_worlds=10000,
        seed=20261202,
        strip_l26=True,
    )


def test_pure_7bit_ascii_and_relative_roots() -> None:
    for path in (SIM_MODULE_PATH, TEST_FILE_PATH, DEFAULT_RECEIPT_PATH):
        assert path.is_file(), f"Missing owned file: {path}"
        raw = path.read_bytes()
        non_ascii = [(idx, b) for idx, b in enumerate(raw) if b >= 128]
        assert not non_ascii, f"Non-ASCII bytes found in {path}: {non_ascii[:5]}"

    sim_src = SIM_MODULE_PATH.read_text(encoding="ascii")
    assert "Path(__file__).resolve()" in sim_src
    assert "/home/" not in sim_src
    assert "C:\\" not in sim_src


def test_bookmaker_firewall_rejects_injected_odds_and_spread() -> None:
    pkt = _load_sample_packet()
    rosters = _synthetic_rosters()

    for bad_key in (
        "posted_home_spread",
        "posted_total",
        "spread_line",
        "total_line",
        "american_odds",
        "dk_line",
        "odds",
        "spread",
        "pinnacle_ml",
    ):
        bad_pkt = copy.deepcopy(pkt)
        bad_pkt["layers"]["L03_nba_net_rating_and_lrapm"]["signals"][bad_key] = -5.5
        with pytest.raises(BookmakerContaminationError):
            simulate_nba_game_10k_worlds(bad_pkt, rosters=rosters, n_worlds=100, seed=7)

    # Top-level injection also fails closed
    bad_top = copy.deepcopy(pkt)
    bad_top["spread"] = -8.0
    with pytest.raises(BookmakerContaminationError):
        simulate_nba_game_10k_worlds(bad_top, rosters=rosters, n_worlds=100, seed=7)

    # strip_l26=False rejects L26 directly
    with pytest.raises(BookmakerContaminationError):
        simulate_nba_game_10k_worlds(pkt, rosters=rosters, n_worlds=100, seed=7, strip_l26=False)


def test_l26_completely_isolated_from_simulation_outputs() -> None:
    pkt_a = _load_sample_packet()
    pkt_b = copy.deepcopy(pkt_a)
    pkt_b["layers"][L26_KEY]["signals"]["pinnacle_spread_home"] = -14.5
    pkt_b["layers"][L26_KEY]["signals"]["pinnacle_total_line"] = 248.5
    pkt_b["layers"][L26_KEY]["signals"]["pinnacle_ml_fair_home"] = 0.89

    rosters = _synthetic_rosters()
    res_a = simulate_nba_game_10k_worlds(pkt_a, rosters=rosters, n_worlds=200, seed=42)
    res_b = simulate_nba_game_10k_worlds(pkt_b, rosters=rosters, n_worlds=200, seed=42)

    assert res_a["l26_stripped"] is True
    assert res_b["l26_stripped"] is True
    assert res_a["stage2_receipt_sha256"] == res_b["stage2_receipt_sha256"]
    assert res_a["expected_margin"] == res_b["expected_margin"]
    assert res_a["expected_total"] == res_b["expected_total"]


def test_stage0_exclusion_and_contamination_guard() -> None:
    pkt = _load_sample_packet()
    s0 = _load_stage0_truth()
    rosters = _synthetic_rosters()
    rosters["home"].append(
        {
            "player_id": "203954",
            "player_name": "Joel Embiid",
            "position": "C",
            "MIN": 32.0,
            "USG": 28.9,
            "FGA": 16.0,
            "PTS": 20.0,
        }
    )
    # Stage-0 truth excludes Joel Embiid before simulation; injecting him directly via raw active gate fails if not in full_roster
    res = simulate_nba_game_10k_worlds(pkt, stage0_truth=s0, rosters=rosters, n_worlds=100, seed=11)
    assert "Joel Embiid" not in res["player_world_arrays"]["home"]

    # If a player carries an explicit OUT status in a minimal roster without being blocked earlier, Stage0 gate blocks it
    bad_rosters = _synthetic_rosters()
    bad_rosters["home"][0]["status"] = "OUT"
    with pytest.raises(Stage0NbaRosterContaminationError):
        simulate_nba_game_10k_worlds(pkt, stage0_truth={}, rosters=bad_rosters, n_worlds=100, seed=11)


def test_exact_10k_worlds_shapes_conservation_and_no_ties(sample_10k_result: dict) -> None:
    res = sample_10k_result
    assert res["n_worlds"] == 10000
    assert res["conservation_max_abs_err"] < 1e-6
    assert res["conservation_checks"]["tied_worlds_count"] == 0

    for k, arr in res["team_world_arrays"].items():
        assert len(arr) == 10000, f"team_world_arrays[{k}] length {len(arr)} != 10000"

    for pk in ("Q1", "Q2", "Q3", "Q4", "OT"):
        assert pk in res["period_world_arrays"]
        for sk, arr in res["period_world_arrays"][pk].items():
            assert len(arr) == 10000, f"period_world_arrays[{pk}][{sk}] length != 10000"

    for side in ("home", "away"):
        assert len(res["player_world_arrays"][side]) >= 5
        for pname, pdict in res["player_world_arrays"][side].items():
            for stat_k, arr in pdict.items():
                assert len(arr) == 10000, f"{side}.{pname}.{stat_k} length != 10000"

    # Explicit conservation verification from raw arrays
    tw = res["team_world_arrays"]
    ot_cnt = tw["ot_count"]
    expected_min = 240.0 + 25.0 * ot_cnt

    for side in ("home", "away"):
        p_dict = res["player_world_arrays"][side]
        sum_min = sum(v["min"] for v in p_dict.values())
        sum_fga = sum(v["fga"] for v in p_dict.values())
        sum_fgm = sum(v["fgm"] for v in p_dict.values())
        sum_fg3m = sum(v["fg3m"] for v in p_dict.values())
        sum_pts = sum(v["pts"] for v in p_dict.values())
        sum_ast = sum(v["ast"] for v in p_dict.values())
        sum_reb = sum(v["reb"] for v in p_dict.values())

        assert float(np.max(np.abs(sum_min - expected_min))) < 1e-6
        assert float(np.max(np.abs(sum_fga - tw[f"{side}_fga"]))) < 1e-6
        assert float(np.max(np.abs(sum_pts - tw[f"{side}_pts"]))) < 1e-6
        assert float(np.max(np.abs(sum_reb - tw[f"{side}_reb"]))) < 1e-6
        assert int(np.sum(sum_ast > sum_fgm + 1e-9)) == 0
        for pname, v in p_dict.items():
            assert int(np.sum(v["fg3m"] > v["fgm"] + 1e-9)) == 0, f"{pname} 3PM > FGM"
            assert float(np.max(v["pf"])) <= 6.0, f"{pname} exceeded DQ=6 fouls"

    # Verify chained SHA-256 receipts
    assert len(res["stage0_receipt_sha256"]) == 64
    assert len(res["stage1_receipt_sha256"]) == 64
    assert len(res["stage2_receipt_sha256"]) == 64
    assert res["stage2_receipt_sha256"] != res["stage1_receipt_sha256"]


def test_ot_extension_adds_25_team_minutes_and_multi_ot(sample_10k_result: dict) -> None:
    tw = sample_10k_result["team_world_arrays"]
    ot_cnt = tw["ot_count"]
    ot_mask = ot_cnt >= 1
    reg_mask = ot_cnt == 0
    assert int(np.sum(ot_mask)) >= 50, "Expected meaningful OT sample across 10,000 worlds"

    assert np.allclose(tw["home_min"][reg_mask], 240.0)
    assert np.allclose(tw["away_min"][reg_mask], 240.0)
    assert np.allclose(tw["home_min"][ot_mask], 240.0 + 25.0 * ot_cnt[ot_mask])
    assert np.allclose(tw["away_min"][ot_mask], 240.0 + 25.0 * ot_cnt[ot_mask])

    ot_pts = sample_10k_result["period_world_arrays"]["OT"]["total_pts"]
    assert np.all(ot_pts[reg_mask] == 0.0)
    assert float(np.mean(ot_pts[ot_mask])) > 10.0

    # Also test tight game forces multi-OT worlds with +50 team minutes
    pkt = _load_sample_packet()
    tight = simulate_nba_game_10k_worlds(
        pkt,
        rosters=_synthetic_rosters(),
        n_worlds=2000,
        seed=99,
        overrides={"force_tight_game_for_ot_test": True},
    )
    assert tight["ot_rate"] > 0.02
    assert tight["conservation_max_abs_err"] < 1e-6


def test_blowout_truncation_vs_nba_cup_override() -> None:
    pkt_reg = _load_sample_packet()
    # Create a strong blowout mismatch via L03 net rating (zero bookmaker)
    pkt_reg["layers"]["L03_nba_net_rating_and_lrapm"]["signals"]["home_ortg_adj"] = 122.0
    pkt_reg["layers"]["L03_nba_net_rating_and_lrapm"]["signals"]["away_ortg_adj"] = 101.0
    pkt_reg["layers"]["L05_nba_standings_cup_and_tanking"]["signals"]["nba_cup_game"] = False
    pkt_reg["layers"]["L05_nba_standings_cup_and_tanking"]["signals"]["nba_cup_point_diff_blowout_override"] = False

    pkt_cup = copy.deepcopy(pkt_reg)
    pkt_cup["layers"]["L05_nba_standings_cup_and_tanking"]["signals"]["nba_cup_game"] = True
    pkt_cup["layers"]["L05_nba_standings_cup_and_tanking"]["signals"]["nba_cup_point_diff_blowout_override"] = True

    rosters = _synthetic_rosters()
    res_reg = simulate_nba_game_10k_worlds(pkt_reg, rosters=rosters, n_worlds=600, seed=1234)
    res_cup = simulate_nba_game_10k_worlds(pkt_cup, rosters=rosters, n_worlds=600, seed=1234)

    assert res_reg["mechanics_telemetry"]["is_nba_cup_group"] is False
    assert res_cup["mechanics_telemetry"]["is_nba_cup_group"] is True
    assert res_reg["mechanics_telemetry"]["blowout_bench_clear_events"] > res_cup["mechanics_telemetry"]["blowout_bench_clear_events"]


def test_chu_swartz_foul_out_dq6_and_duma_whistle_conditioning(sample_10k_result: dict) -> None:
    # Verify DQ=6 occurs in 10k run and limits fouled-out players' minutes
    assert sample_10k_result["mechanics_telemetry"]["chu_swartz_dq_total"] > 0
    assert sample_10k_result["mechanics_telemetry"]["chu_swartz_foul_hook_events"] > 0

    found_dq = False
    for side in ("home", "away"):
        for pdict in sample_10k_result["player_world_arrays"][side].values():
            dq_mask = pdict["fouled_out"] > 0.5
            assert np.all(pdict["pf"] <= 6.0)
            if np.any(dq_mask):
                found_dq = True
                assert np.all(pdict["pf"][dq_mask] == 6.0)
    assert found_dq

    # Verify Duma 3-ref crew whistle multiplier drives higher fouls & FTAs
    pkt_lo = _load_sample_packet()
    pkt_lo["layers"]["L07_nba_three_referee_crew_eb"]["signals"]["pf_per_48_mult"] = 0.80
    pkt_lo["layers"]["L07_nba_three_referee_crew_eb"]["signals"]["fta_per_48_mult"] = 0.82
    pkt_lo["layers"]["L07_nba_three_referee_crew_eb"]["signals"]["whistle_z"] = -1.8

    pkt_hi = copy.deepcopy(pkt_lo)
    pkt_hi["layers"]["L07_nba_three_referee_crew_eb"]["signals"]["pf_per_48_mult"] = 1.22
    pkt_hi["layers"]["L07_nba_three_referee_crew_eb"]["signals"]["fta_per_48_mult"] = 1.20
    pkt_hi["layers"]["L07_nba_three_referee_crew_eb"]["signals"]["whistle_z"] = 1.8

    rosters = _synthetic_rosters()
    res_lo = simulate_nba_game_10k_worlds(pkt_lo, rosters=rosters, n_worlds=600, seed=555)
    res_hi = simulate_nba_game_10k_worlds(pkt_hi, rosters=rosters, n_worlds=600, seed=555)

    mean_pf_lo = float(np.mean(res_lo["team_world_arrays"]["home_pf"] + res_lo["team_world_arrays"]["away_pf"]))
    mean_pf_hi = float(np.mean(res_hi["team_world_arrays"]["home_pf"] + res_hi["team_world_arrays"]["away_pf"]))
    mean_fta_lo = float(np.mean(res_lo["team_world_arrays"]["home_fta"] + res_lo["team_world_arrays"]["away_fta"]))
    mean_fta_hi = float(np.mean(res_hi["team_world_arrays"]["home_fta"] + res_hi["team_world_arrays"]["away_fta"]))
    assert mean_pf_hi > mean_pf_lo + 4.0
    assert mean_fta_hi > mean_fta_lo + 4.0


def test_kl_analytic_crosscheck_and_rizzo_variance_reduction(sample_10k_result: dict) -> None:
    res = sample_10k_result
    assert 0.0 <= res["kl_sim_vs_analytic_nats"] < 0.15
    assert res["analytic_crosscheck"]["kl_margin_nats"] < 0.10

    rvr = res["rizzo_variance_reduction"]
    assert rvr["antithetic_variance_reduction_pct"] > 10.0
    assert rvr["control_variate_variance_reduction_pct"] > 40.0
    assert rvr["combined_variance_reduction_pct"] > 45.0
    assert rvr["margin_combined_variance_reduction_pct"] > 45.0
    assert rvr["total"]["forbid_delete1_jackknife_on_quantiles"] is True

    mt = res["mechanics_telemetry"]
    assert mt["weimer_cooling_events"] > 0
    assert mt["foul_up_3_close_events"] > 0
    assert mt["stor538_lt3s_policy"] == "DEFEND_3PT"
    assert mt["home_sinkhorn"]["applied"] is True
    assert abs(mt["home_scorekeeper_ast_pg_mult"] - 1.0) > 1e-4


def test_live_verification_receipt_emitted_and_compact() -> None:
    receipt = build_and_write_nba_sim_verification_receipt(
        packet_path=SAMPLE_PACKET_PATH,
        stage0_path=STAGE0_TRUTH_LATEST_PATH,
        out_path=DEFAULT_RECEIPT_PATH,
        n_worlds=10000,
        seed=20261202,
    )
    assert DEFAULT_RECEIPT_PATH.is_file()
    raw_bytes = DEFAULT_RECEIPT_PATH.read_bytes()
    assert len(raw_bytes) < 120_000, "Receipt must be compact summary without giant 10k arrays"
    assert all(b < 128 for b in raw_bytes), "Receipt must be pure 7-bit ASCII"

    loaded = json.loads(raw_bytes.decode("ascii"))
    assert loaded["matchup"] == "DEN@PHI"
    assert loaded["n_worlds"] == 10000
    assert loaded["l26_stripped"] is True
    assert loaded["conservation_max_abs_err"] < 1e-6
    assert loaded["kl_sim_vs_analytic_nats"] < 0.15
    assert loaded["rizzo_variance_reduction"]["combined_variance_reduction_pct"] > 45.0
    assert len(loaded["stage2_receipt_sha256"]) == 64
    assert "team_world_arrays" not in loaded
    assert "player_world_arrays" not in loaded
    assert len(loaded["top_players_summary"]["home"]) >= 5
    assert len(loaded["top_players_summary"]["away"]) >= 5
    assert loaded["stage2_receipt_sha256"] == receipt["stage2_receipt_sha256"]
