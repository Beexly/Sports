#!/usr/bin/env python3
"""
tests/test_nba_360_conservation_and_sgp.py

Comprehensive tests for NBA Conserved 360-Degree Board Builder (w3-s02)
wired directly to the real w3-s01 `simulate_nba_game_10k_worlds` simulator:
  - Pure 7-bit ASCII and relative Path(__file__) compliance
  - Filipe Table 5.21 Exact Conservation Audit across real 10,000-world sim
    plus rejection of every conservation violation
  - Real `build_nba_360_board(sim_worlds=None, game_context=sample_packet)`
    integration with ZERO monkeypatching
  - Period derivatives (FULL, 1Q, 2Q, 3Q, 4Q, 1H, 2H) and <= 78/100 integer conviction
  - All 20 (>= 18) NBA prop families + Trap-Blocker #1 (33,661 selectivity)
  - Trap-Blocker #11 (NBA-02 dimensional mu/k scaling before survival)
  - Heavy-juice firewall (-250 / -300+ rejected -> PASS_HEAVY_JUICE_FIREWALL)
  - Nelsen Kendall-tau copula & B=8000 BCa SGP research matrix (quarantined)
  - Public copy hygiene & saved real-sim sample receipt validation

Pure 7-bit ASCII ONLY.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import re
import sys

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.props.nba_conserved_360_board_builder import (  # noqa: E402
    DEFAULT_RECEIPT_PATH,
    MAX_OFFICIAL_CONVICTION,
    NBA_PROP_FAMILIES,
    NbaConservationError,
    PERIOD_DERIVATIVES,
    SAMPLE_PACKET_PATH,
    _normalize_sim_worlds,
    assert_nba_filipe_conservation,
    assert_public_basketball_copy,
    build_nba_360_board,
    build_nba_sgp_research_matrix,
    evaluate_heavy_juice_firewall,
    evaluate_nba_prop_survival_nba02,
)
from intelligence.nba.sim.nba_zero_book_possession_simulator import (  # noqa: E402
    simulate_nba_game_10k_worlds,
)

BUILDER_PATH = REPO_ROOT / "intelligence" / "nba" / "props" / "nba_conserved_360_board_builder.py"
TEST_PATH = Path(__file__).resolve()


def _load_sample_packet() -> dict:
    return json.loads(SAMPLE_PACKET_PATH.read_text(encoding="utf-8"))


def test_pure_7bit_ascii_and_relative_path_roots() -> None:
    for p in (BUILDER_PATH, TEST_PATH, DEFAULT_RECEIPT_PATH):
        assert p.is_file(), f"Missing expected file: {p}"
        raw = p.read_bytes()
        assert all(b < 128 for b in raw), f"Non-ASCII byte found in {p}"

    src = BUILDER_PATH.read_text(encoding="ascii")
    assert "Path(__file__).resolve().parents[3]" in src
    assert "/home/antigravity" not in src
    assert "C:\\" not in src
    assert "generate_conserved_nba_10k_worlds" not in src


def test_real_simulator_10k_worlds_filipe_conservation() -> None:
    sample_packet = _load_sample_packet()
    worlds = simulate_nba_game_10k_worlds(sample_packet, n_worlds=10000, seed=20261202)
    audit = assert_nba_filipe_conservation(worlds)
    assert audit["passed"] is True
    assert audit["n_worlds"] == 10000
    assert audit["overall_max_abs_err"] < 1e-6
    assert audit["filipe_103_fga_19_3_reb_defect_blocked"] is True
    assert 0.0 <= audit["ot_world_rate"] <= 0.15
    for side in ("home", "away"):
        mean_fga = audit["sides"][side]["mean_team_fga"]
        assert 78.0 <= mean_fga <= 98.0
        for err_val in audit["sides"][side]["max_abs_errors"].values():
            assert err_val < 1e-6


def test_filipe_conservation_rejects_every_violation() -> None:
    sample_packet = _load_sample_packet()
    base = simulate_nba_game_10k_worlds(sample_packet, n_worlds=40, seed=99)
    assert assert_nba_filipe_conservation(base)["passed"] is True

    home_star = next(iter(base["player_world_arrays"]["home"].keys()))
    away_star = next(iter(base["player_world_arrays"]["away"].keys()))

    # 1. Minutes conservation violation: sum(MIN) != 240 + 25 * N_OT
    w_min = copy.deepcopy(base)
    w_min["player_world_arrays"]["home"][home_star]["min"][0] += 1.5
    with pytest.raises(NbaConservationError, match="MIN conservation"):
        assert_nba_filipe_conservation(w_min)

    # 2. FGA sum violation: sum(FGA) != TeamFGA
    w_fga = copy.deepcopy(base)
    w_fga["player_world_arrays"]["home"][home_star]["fga"][3] += 2.0
    with pytest.raises(NbaConservationError, match="FGA conservation"):
        assert_nba_filipe_conservation(w_fga)

    # 3. Filipe Table 5.21 ~103 FGA inflation bug (even when sum(FGA) == TeamFGA!)
    w_103 = copy.deepcopy(base)
    add_fga = np.full(40, 25.0, dtype=np.float64)
    w_103["player_world_arrays"]["away"][away_star]["fga"] = (
        w_103["player_world_arrays"]["away"][away_star]["fga"] + add_fga
    )
    w_103["team_world_arrays"]["away_fga"] = w_103["team_world_arrays"]["away_fga"] + add_fga
    assert float(np.mean(w_103["team_world_arrays"]["away_fga"])) > 98.0
    with pytest.raises(NbaConservationError, match="Filipe Table 5.21"):
        assert_nba_filipe_conservation(w_103)

    # 4. Below modern NBA FGA norm (< 78.0)
    w_low = copy.deepcopy(base)
    w_low["team_world_arrays"]["home_fga"][:] = 70.0
    for idx_p, pname in enumerate(w_low["player_world_arrays"]["home"]):
        w_low["player_world_arrays"]["home"][pname]["fga"][:] = 70.0 if idx_p == 0 else 0.0
    with pytest.raises(NbaConservationError, match="Filipe Table 5.21"):
        assert_nba_filipe_conservation(w_low)

    # 5. Player PTS formula violation: PTS != 2*(FGM-3PM)+3*3PM+FTM
    w_pts_id = copy.deepcopy(base)
    w_pts_id["player_world_arrays"]["home"][home_star]["pts"][1] += 1.0
    w_pts_id["team_world_arrays"]["home_pts"][1] += 1.0
    with pytest.raises(NbaConservationError, match="player PTS identity"):
        assert_nba_filipe_conservation(w_pts_id)

    # 6. Team PTS sum violation: sum(PTS) != TeamPTS
    w_pts_sum = copy.deepcopy(base)
    w_pts_sum["team_world_arrays"]["away_pts"][2] += 2.0
    with pytest.raises(NbaConservationError, match="team PTS conservation"):
        assert_nba_filipe_conservation(w_pts_sum)

    # 7. AST > TeamFGM violation
    w_ast = copy.deepcopy(base)
    w_ast["player_world_arrays"]["home"][home_star]["ast"][0] = (
        w_ast["team_world_arrays"]["home_fgm"][0] + 5.0
    )
    with pytest.raises(NbaConservationError, match="AST conservation"):
        assert_nba_filipe_conservation(w_ast)

    # 8. REB != OREB + DREB violation (verified on normalized home/away dict input)
    norm_base = _normalize_sim_worlds(base)
    w_reb_id = {
        "game_id": norm_base["game_id"],
        "n_worlds": norm_base["n_worlds"],
        "n_ot": norm_base["n_ot"].copy(),
        "home": {
            "team_abbr": norm_base["home"]["team_abbr"],
            "team_pts": norm_base["home"]["team_pts"].copy(),
            "team_fga": norm_base["home"]["team_fga"].copy(),
            "team_fgm": norm_base["home"]["team_fgm"].copy(),
            "team_reb": norm_base["home"]["team_reb"].copy(),
            "q_pts": norm_base["home"]["q_pts"].copy(),
            "ot_pts": norm_base["home"]["ot_pts"].copy(),
            "players": [
                {
                    "player_name": p["player_name"],
                    **{k: norm_base["home"]["arrays"][k][:, i].copy() for k in norm_base["home"]["arrays"]},
                }
                for i, p in enumerate(norm_base["home"]["players"])
            ],
        },
        "away": {
            "team_abbr": norm_base["away"]["team_abbr"],
            "team_pts": norm_base["away"]["team_pts"].copy(),
            "team_fga": norm_base["away"]["team_fga"].copy(),
            "team_fgm": norm_base["away"]["team_fgm"].copy(),
            "team_reb": norm_base["away"]["team_reb"].copy(),
            "q_pts": norm_base["away"]["q_pts"].copy(),
            "ot_pts": norm_base["away"]["ot_pts"].copy(),
            "players": [
                {
                    "player_name": p["player_name"],
                    **{k: norm_base["away"]["arrays"][k][:, i].copy() for k in norm_base["away"]["arrays"]},
                }
                for i, p in enumerate(norm_base["away"]["players"])
            ],
        },
    }
    w_reb_id["away"]["players"][0]["oreb"][0] += 1.0
    with pytest.raises(NbaConservationError, match="player REB identity"):
        assert_nba_filipe_conservation(w_reb_id)

    # 9. sum(REB) != TeamREB violation
    w_reb_sum = copy.deepcopy(base)
    w_reb_sum["team_world_arrays"]["home_reb"][4] += 1.0
    with pytest.raises(NbaConservationError, match="team REB conservation"):
        assert_nba_filipe_conservation(w_reb_sum)

    # 10. 3PM > FGM violation
    w_3pm = copy.deepcopy(base)
    p0 = w_3pm["player_world_arrays"]["home"][home_star]
    p0["fg3m"][0] = p0["fgm"][0] + 1.0
    p0["pts"][0] = 2.0 * (p0["fgm"][0] - p0["fg3m"][0]) + 3.0 * p0["fg3m"][0] + p0["ftm"][0]
    w_3pm["team_world_arrays"]["home_pts"][0] = float(
        sum(p["pts"][0] for p in w_3pm["player_world_arrays"]["home"].values())
    )
    with pytest.raises(NbaConservationError, match="3PM <= FGM"):
        assert_nba_filipe_conservation(w_3pm)


def test_real_build_nba_360_board_without_monkeypatch() -> None:
    sample_packet = _load_sample_packet()
    board = build_nba_360_board(
        sim_worlds=None,
        game_context=sample_packet,
        n_worlds=400,
        n_bootstrap=200,
        bca_max_rows=200,
        seed=20261202,
    )
    assert board["world_source"] == "simulate_nba_game_10k_worlds"
    assert board["filipe_conservation_audit"]["passed"] is True
    assert board["filipe_conservation_audit"]["n_worlds"] == 400
    assert board["filipe_conservation_audit"]["overall_max_abs_err"] < 1e-6
    assert tuple(board["period_derivatives"].keys()) == PERIOD_DERIVATIVES
    assert board["player_props"]["prop_families_count"] == 20
    assert board["sgp_research_matrix"]["research_tag"] == "PACK_SIM_CORRELATED_SGP_RESEARCH"
    assert board["sgp_research_matrix"]["sgp_publish_enabled"] is False


def test_period_derivatives_all_7_and_conviction_rules() -> None:
    sample_packet = _load_sample_packet()
    worlds = simulate_nba_game_10k_worlds(sample_packet, n_worlds=400, seed=2026)
    market_lines = {
        "periods": {
            "FULL": {
                "home_spread": 5.5,
                "spread_home_odds": -108,
                "spread_away_odds": -112,
                "total_line": 220.5,
                "total_over_odds": -110,
                "total_under_odds": -110,
                "ml_home_odds": 175,
                "ml_away_odds": -210,
                "home_team_total": 107.5,
                "home_team_total_over_odds": -110,
                "home_team_total_under_odds": -110,
                "away_team_total": 112.5,
                "away_team_total_over_odds": -110,
                "away_team_total_under_odds": -110,
            }
        }
    }
    board = build_nba_360_board(
        sim_worlds=worlds,
        market_lines=market_lines,
        n_bootstrap=200,
        bca_max_rows=200,
    )
    periods = board["period_derivatives"]
    assert tuple(periods.keys()) == PERIOD_DERIVATIVES
    assert periods["FULL"]["tie_prob"] == 0.0
    for p in PERIOD_DERIVATIVES:
        pdata = periods[p]
        assert set(pdata["markets"].keys()) == {
            "spread",
            "total",
            "moneyline",
            "home_team_total",
            "away_team_total",
        }
        assert 0.0 <= pdata["home_win_prob"] <= 1.0
        assert 0.0 <= pdata["away_win_prob"] <= 1.0
        assert abs(pdata["home_win_prob"] + pdata["away_win_prob"] + pdata["tie_prob"] - 1.0) < 1e-4
        assert_public_basketball_copy(pdata["public_rationale"], f"period_{p}")
        for mkt in pdata["markets"].values():
            assert 1 <= mkt["conviction_score"] <= MAX_OFFICIAL_CONVICTION
            assert re.fullmatch(r"\d{1,2}/100", mkt["conviction_badge"])
            assert "%" not in mkt["conviction_badge"]


def test_all_20_prop_families_and_trap_blocker_1_selectivity() -> None:
    sample_packet = _load_sample_packet()
    worlds = simulate_nba_game_10k_worlds(sample_packet, n_worlds=400, seed=123)
    market_lines = {
        "props": {
            "Nikola Jokic": {
                "PTS": {"line": 17.5, "over_odds": -105, "under_odds": -115},
                "REB": {"line": 10.5, "over_odds": -105, "under_odds": -115},
                "AST": {"line": 4.5, "over_odds": -105, "under_odds": -115},
                "STOCKS": {"line": 1.5, "over_odds": -105, "under_odds": -115},
            }
        }
    }
    board = build_nba_360_board(
        sim_worlds=worlds,
        market_lines=market_lines,
        n_bootstrap=200,
        bca_max_rows=200,
    )
    pboard = board["player_props"]
    assert pboard["prop_families_count"] == 20
    assert pboard["prop_families_count"] >= 18
    assert tuple(pboard["prop_families_supported"]) == NBA_PROP_FAMILIES
    for fam in NBA_PROP_FAMILIES:
        assert pboard["family_offer_counts"][fam] >= 10

    jokic_offers = {
        o["prop_family"]: o
        for o in pboard["offers"]
        if o["player_name"] == "Nikola Jokic"
    }
    assert jokic_offers["PTS"]["qualification_tier"] == "PRIMARY_ALPHA"
    assert jokic_offers["REB"]["qualification_tier"] == "PRIMARY_ALPHA"
    assert jokic_offers["AST"]["qualification_tier"] == "SECONDARY_MONITOR"
    assert jokic_offers["STOCKS"]["qualification_tier"] == "KILL_SWITCH_READY"
    assert jokic_offers["AST"]["market_evaluation"]["publishAllowed"] is False
    assert jokic_offers["AST"]["market_evaluation"]["decision"] in (
        "PASS_TRAP_BLOCKER_1_OOS_PENDING",
        "PASS_MODEL_DIVERGENCE_AUDIT",
        "PASS",
    )
    assert jokic_offers["STOCKS"]["market_evaluation"]["publishAllowed"] is False


def test_trap_blocker_11_nba02_dimensional_law_scales_mu_and_k_first() -> None:
    sample_packet = _load_sample_packet()
    worlds = simulate_nba_game_10k_worlds(sample_packet, n_worlds=2000, seed=11)
    jokic_reb = worlds["player_world_arrays"]["away"]["Nikola Jokic"]["reb"].astype(np.float64)
    p_base = float(np.mean(jokic_reb > 11.5))
    assert p_base > 0.55

    # Naive probability multiplication (scale * p_base) exceeds 1.0; NBA-02 scales mu & k first
    scale = 1.10 * 1.15 * 1.50
    assert scale * p_base > 1.0

    res = evaluate_nba_prop_survival_nba02(
        base_samples=jokic_reb,
        line=11.5,
        pace_ratio=1.10,
        matchup_ratio=1.15,
        minutes_ratio=1.50,
    )
    assert res["method"] == "NBA02_DIMENSIONAL_MU_K_THEN_SURVIVAL"
    assert res["naive_prob_multiplication_avoided"] is True
    assert abs(res["mu_scaled"] - res["mu_base"] * scale) < 1e-3
    assert 0.0 < res["p_over"] < 1.0
    assert abs(res["p_over"] + res["p_under"] + res["p_push"] - 1.0) < 1e-5
    assert res["p_over"] > p_base


def test_heavy_juice_firewall_rejects_minus_250_and_300_plus() -> None:
    for bad_price in (-250, -280, -340, -500):
        res = evaluate_heavy_juice_firewall(
            bad_price,
            alt_candidates=[{"line": "TD OVER 0.5", "odds": 170}],
        )
        assert res["heavy_juice_rejected"] is True
        assert res["decision"] == "PASS_HEAVY_JUICE_FIREWALL"
        assert res["publishAllowed"] is False
        assert res["alt_line_recommendation"] == {"line": "TD OVER 0.5", "odds": 170}

    no_alt = evaluate_heavy_juice_firewall(-310)
    assert no_alt["decision"] == "PASS_HEAVY_JUICE_FIREWALL"
    assert no_alt["publishAllowed"] is False
    assert no_alt["alt_line_recommendation"] == "PASS"

    ok = evaluate_heavy_juice_firewall(-115)
    assert ok["heavy_juice_rejected"] is False
    assert ok["publishAllowed"] is True


def test_nelsen_copula_and_b8000_bca_sgp_research_matrix() -> None:
    sample_packet = _load_sample_packet()
    worlds = simulate_nba_game_10k_worlds(sample_packet, n_worlds=400, seed=55)
    sgp = build_nba_sgp_research_matrix(
        worlds,
        n_bootstrap=8000,
        bca_max_rows=400,
        seed=55,
    )
    assert sgp["research_tag"] == "PACK_SIM_CORRELATED_SGP_RESEARCH"
    assert sgp["sgp_publish_enabled"] is False
    assert sgp["publishAllowed"] is False
    assert sgp["decision"] == "PASS_STAGE5_SGP_QUARANTINE"
    assert sgp["n_bootstrap"] == 8000
    assert len(sgp["legs"]) == 5
    assert sgp["casi_ch3_anchor_check"]["anchor_verified"] is True

    bca = sgp["bca_eigenvalue_band"]
    assert bca["n_bootstrap"] == 8000
    assert bca["ci95_low"] <= bca["max_eigenvalue_hat"] <= bca["ci95_high"]

    nelsen = sgp["nelsen_tau_inversion_and_tail_dependence"]
    assert len(nelsen) == 10  # 5 choose 2 pairs
    for pair_diag in nelsen.values():
        assert pair_diag["daniels_universal_band_pass"] is True
        assert pair_diag["gaussian_tail_independence_warning"] is True
        assert "nelsen_example_5_23_two_param" in pair_diag
        assert "theta_gumbel" in pair_diag
        assert "theta_clayton" in pair_diag
        assert "theta_frank" in pair_diag


def test_saved_sample_receipt_integrity_and_public_copy() -> None:
    assert DEFAULT_RECEIPT_PATH.is_file(), f"Missing sample receipt: {DEFAULT_RECEIPT_PATH}"
    receipt = json.loads(DEFAULT_RECEIPT_PATH.read_text(encoding="ascii"))

    assert receipt["world_source"] == "simulate_nba_game_10k_worlds"
    assert receipt["filipe_conservation_audit"]["passed"] is True
    assert receipt["filipe_conservation_audit"]["n_worlds"] == 10000
    assert receipt["filipe_conservation_audit"]["overall_max_abs_err"] < 1e-6
    assert tuple(receipt["period_derivatives"].keys()) == PERIOD_DERIVATIVES
    assert receipt["period_derivatives"]["FULL"]["tie_prob"] == 0.0
    assert receipt["player_props"]["prop_families_count"] == 20
    assert receipt["governance_summary"]["heavy_juice_rejections_total"] >= 2
    assert receipt["governance_summary"]["sgp_publish_enabled"] is False

    sgp = receipt["sgp_research_matrix"]
    assert sgp["research_tag"] == "PACK_SIM_CORRELATED_SGP_RESEARCH"
    assert sgp["sgp_publish_enabled"] is False
    assert sgp["publishAllowed"] is False
    assert sgp["n_bootstrap"] == 8000

    assert_public_basketball_copy(receipt["headline"], "receipt.headline")
    for p, pdata in receipt["period_derivatives"].items():
        assert_public_basketball_copy(pdata["public_rationale"], f"period_{p}")
        for mdata in pdata["markets"].values():
            assert mdata["conviction_score"] <= MAX_OFFICIAL_CONVICTION
            assert re.fullmatch(r"\d{1,2}/100", mdata["conviction_badge"])
    for offer in receipt["player_props"]["offers"]:
        assert_public_basketball_copy(offer["public_rationale"], "prop_rationale")
        me = offer["market_evaluation"]
        assert me["conviction_score"] <= MAX_OFFICIAL_CONVICTION
        assert re.fullmatch(r"\d{1,2}/100", me["conviction_badge"])
