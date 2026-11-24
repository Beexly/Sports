"""
Phase 36 Unit & Integration Tests:
  - BK-47: GSE 10-Gate DraftKings NFL DFS Operating System (Week 3 failure replay + clean 10/10 lock)
  - BK-48: PFR 2026 Statistical Reference PDF PUA Glyph Decoder (exact 0xe071..0xe07a + 0xe094)
  - BK-49: Open Source Football 5-Method Alpha Suite (Student-t EPA, HFA, Penalty-EPA, QB Gini/VOLoe, WR1-Split)
  - Mem0 MEM-15 / MEM-16 + MCP Server 14-tool dispatch
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from intelligence.corpus.pfr_2026_statistical_reference_decoder import (
    DEFAULT_OUT_JSON as PFR_DECODED_JSON,
    decode_pfr_pua_text,
)
from intelligence.dfs.gse_10gate_dfs_process_engine import (
    ALLOWED_LOCKED_V1_SOURCES,
    DFSLockContext,
    DFSPlayerInput,
    GarrettCallRecord,
    WeatherReading,
    audit_85pct_ownership_and_stack_correlation,
    build_core_four_candidates,
    compute_garbage_time_discounted_projection,
    evaluate_dfs_10gate_audit,
    scan_qb_pool_for_rushing_value,
    score_garrett_calls_post_slate,
)
from intelligence.kernels.osf_and_eyi_alpha_kernels_v11 import (
    osf_qb_volatility_gini_and_voloe,
    osf_selective_penalty_epa_decomposition,
    osf_student_t_multilevel_team_epa,
    osf_team_specific_random_slope_hfa,
    osf_wr1_split_defense_epa,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_clean_qb_pool() -> tuple[DFSPlayerInput, ...]:
    qbs = [
        DFSPlayerInput("qb1", "Marcus Mariota", "WAS", "PHI", "QB", 4800, "QB", 18.8, 4.0, 38.0, 0.35),
        DFSPlayerInput("qb2", "Josh Allen", "BUF", "KC", "QB", 8200, "QB", 24.1, 18.0, 44.0, 0.55),
        DFSPlayerInput("qb3", "Jared Goff", "DET", "CHI", "QB", 6800, "QB", 21.0, 12.0, 4.0, 0.05),
        DFSPlayerInput("qb4", "Deshaun Watson", "CLE", "CAR", "QB", 5100, "QB", 17.6, 3.0, 31.0, 0.25),
        DFSPlayerInput("qb5", "Patrick Mahomes", "KC", "BUF", "QB", 7400, "QB", 22.5, 14.0, 26.0, 0.20),
        DFSPlayerInput("qb6", "Brock Purdy", "SF", "SEA", "QB", 6900, "QB", 21.4, 11.0, 16.0, 0.15),
        DFSPlayerInput("qb7", "Dak Prescott", "DAL", "PHI", "QB", 6700, "QB", 20.6, 9.0, 12.0, 0.10),
        DFSPlayerInput("qb8", "Jordan Love", "GB", "LAR", "QB", 6500, "QB", 20.2, 8.0, 14.0, 0.10),
        DFSPlayerInput("qb9", "Joe Burrow", "CIN", "BAL", "QB", 7100, "QB", 22.1, 13.0, 11.0, 0.10),
        DFSPlayerInput("qb10", "C.J. Stroud", "HOU", "IND", "QB", 6400, "QB", 19.5, 7.0, 10.0, 0.08),
    ]
    return tuple(qbs)


def _make_clean_lineup() -> list[DFSPlayerInput]:
    return [
        DFSPlayerInput("qb1", "Marcus Mariota", "WAS", "PHI", "QB", 4800, "QB", 18.8, 4.0, 38.0, 0.35, ol_vs_dl_grade=25.0),
        DFSPlayerInput("rb1", "Jahmyr Gibbs", "DET", "CHI", "RB", 8200, "RB", 23.4, 24.0, ol_vs_dl_grade=65.0),
        DFSPlayerInput("rb2", "James Cook", "BUF", "KC", "RB", 6900, "RB", 18.2, 14.0, ol_vs_dl_grade=40.0),
        DFSPlayerInput("wr1", "Terry McLaurin", "WAS", "PHI", "WR", 6600, "WR", 17.5, 11.0, ol_vs_dl_grade=20.0),
        DFSPlayerInput("wr2", "Amon-Ra St. Brown", "DET", "CHI", "WR", 8100, "WR", 21.2, 19.0, ol_vs_dl_grade=55.0),
        DFSPlayerInput("wr3", "Khalil Shakir", "BUF", "KC", "WR", 5300, "WR", 13.8, 8.0, ol_vs_dl_grade=30.0),
        DFSPlayerInput("te1", "Zach Ertz", "WAS", "PHI", "TE", 3900, "TE", 11.2, 6.0, ol_vs_dl_grade=15.0),
        DFSPlayerInput("flx", "Jayden Reed", "GB", "LAR", "WR", 3500, "FLEX", 11.4, 5.0, ol_vs_dl_grade=10.0),
        DFSPlayerInput("dst", "Vikings", "MIN", "NO", "DST", 2700, "DST", 9.6, 9.0),
    ]


def test_bk47_clean_lineup_passes_all_10_gates_and_flags_cheap_rushing_qbs():
    lineup = _make_clean_lineup()
    ctx = DFSLockContext(
        slate_id="2026_wk12_sun_mon",
        locked_sources=tuple(sorted(ALLOWED_LOCKED_V1_SOURCES)),
        sources_swapped_midweek=False,
        full_qb_pool=_make_clean_qb_pool(),
        faded_game_teams=("CAR",),
        weather_readings=(
            WeatherReading("DET_CHI", 0.0, 72.0, 0.0, True, 1.5),
            WeatherReading("BUF_KC", 11.0, 44.0, 0.1, False, 1.5),
        ),
        written_theses_teams=("DET", "BUF"),
        garrett_calls=(
            GarrettCallRecord("2026-11-23", "Marcus Mariota", "start", "Min-salary rushing floor", True, True),
            GarrettCallRecord("2026-11-23", "Dalton Schultz", "fade", "Q4 garbage-time mirage", True, False),
        ),
        sims_run=12_500,
        lineup_sim_top_decile_ceiling=198.4,
        field_top_decile_threshold=191.0,
        lineup_sim_roi=0.142,
    )
    report = evaluate_dfs_10gate_audit(lineup, ctx)
    assert report.ship_approved is True
    assert report.gates_passed == 10
    assert report.salary_spent == 50_000
    assert report.failed_gates == []
    # Cheap rushing QBs flagged in Gate 01
    rushing = scan_qb_pool_for_rushing_value(ctx.full_qb_pool)
    cheap_names = {r["player"] for r in rushing if r["is_cheap_rushing_value"]}
    assert "Marcus Mariota" in cheap_names
    assert "Deshaun Watson" in cheap_names

    # Core Four constructor & Garrett's Calls post-slate scorer
    c4 = build_core_four_candidates(lineup, max_chalk_pieces=1)
    assert set(c4["core_four"].keys()) == {"QB", "RB", "WR", "TE"}
    assert c4["chalk_count"] <= 1
    call_score = score_garrett_calls_post_slate(ctx.garrett_calls)
    assert call_score["hits"] == 1 and call_score["misses"] == 1 and call_score["hit_rate"] == 0.5

    own_audit = audit_85pct_ownership_and_stack_correlation(lineup)
    assert own_audit["in_85pct_winner_band"] is True
    assert own_audit["stack_shape"] == "QB_WR_TE_TRIPLE_HIGH_CORR"
    assert own_audit["leverage_piece_count"] >= 2


def test_bk47_week3_failure_replay_blocks_every_known_leak():
    """Replay Week 3 failures (injury flag, Q4 garbage-time Schultz, TE at FLEX, >=35% road-fav stack, orphan thesis, stale weather)."""
    bad_lineup = [
        DFSPlayerInput("qb", "Josh Allen", "BUF", "NYJ", "QB", 8300, "QB", 22.0, 20.0, is_road_favorite=True),
        DFSPlayerInput("rb1", "James Cook", "BUF", "NYJ", "RB", 7200, "RB", 18.0, 15.0, is_road_favorite=True),
        DFSPlayerInput("rb2", "De'Von Achane", "MIA", "NE", "RB", 7100, "RB", 17.0, 14.0),
        DFSPlayerInput("wr1", "Khalil Shakir", "BUF", "NYJ", "WR", 5400, "WR", 14.0, 10.0, is_road_favorite=True),
        DFSPlayerInput("wr2", "Jalen Coker", "CAR", "CLE", "WR", 4100, "WR", 10.0, 4.0, injury_status="Q"),
        DFSPlayerInput("wr3", "Keon Coleman", "BUF", "NYJ", "WR", 4800, "WR", 12.0, 7.0, is_road_favorite=True),
        DFSPlayerInput("te1", "Dalton Schultz", "HOU", "CIN", "TE", 4400, "TE", 13.5, 9.0, garbage_time_q4_target_share=0.57),
        DFSPlayerInput("flx", "Dalton Kincaid", "BUF", "NYJ", "TE", 5100, "FLEX", 12.0, 8.0, is_road_favorite=True),
        DFSPlayerInput("dst", "Panthers", "CAR", "CLE", "DST", 2800, "DST", 7.0, 5.0),
    ]
    bad_ctx = DFSLockContext(
        slate_id="2026_wk3_replay",
        locked_sources=("draftkings_salaries",),
        sources_swapped_midweek=True,
        full_qb_pool=(bad_lineup[0],),
        faded_game_teams=("CLE",),
        weather_readings=(WeatherReading("BUF_NYJ", 24.0, 62.0, 0.2, False, 14.0, source="narrative_rumor"),),
        written_theses_teams=("DET",),  # Zero Lions rostered!
        sims_run=0,
    )
    report = evaluate_dfs_10gate_audit(bad_lineup, bad_ctx)
    assert report.ship_approved is False
    for expected_fail in ("GATE_00", "GATE_01", "GATE_02", "GATE_03", "GATE_04", "GATE_05", "GATE_06", "GATE_07", "GATE_09"):
        assert expected_fail in report.failed_gates

    # Garbage-time discount sharply trims Schultz's 57% Q4 trailing projection
    discounted = compute_garbage_time_discounted_projection(13.5, 0.57)
    assert discounted < 9.0


def test_bk48_pfr_pua_glyph_decoder_and_extracted_json():
    # Buffalo Bills row encoded in PFR PUA glyphs: 8 1 0 .889 287 199 88
    encoded = "Buffalo Bills* \ue079 \ue072 \ue071 \ue094\ue079\ue079\ue07a \ue073\ue079\ue078 \ue072\ue07a\ue07a \ue079\ue079"
    assert decode_pfr_pua_text(encoded) == "Buffalo Bills* 8 1 0 .889 287 199 88"

    if PFR_DECODED_JSON.exists():
        data = json.loads(PFR_DECODED_JSON.read_text(encoding="utf-8"))
        assert data["counts"]["standings_teams"] == 32
        assert data["counts"]["def_vs_rb_teams"] == 32
        assert data["counts"]["def_vs_te_teams"] == 32
        assert data["counts"]["def_vs_qb_teams"] == 32
        assert data["counts"]["def_vs_wr_teams"] == 32
        assert data["counts"]["team_adv_pass_teams"] == 32
        assert data["counts"]["rz_receiving_players"] == 315
        assert data["counts"]["rz_rushing_players"] == 174
        assert data["standings"]["BUF"]["w"] == 8 and data["standings"]["BUF"]["srs"] == 9.4


def test_bk49_osf_5_methods_math_and_robustness():
    # 1. Student-t Multilevel EPA resists a single fluke outlier game
    games = [
        {"offense": "BUF", "defense": "MIA", "epa_per_play": 0.20, "weight": 60},
        {"offense": "BUF", "defense": "NYJ", "epa_per_play": 0.18, "weight": 60},
        {"offense": "KC", "defense": "MIA", "epa_per_play": 0.15, "weight": 60},
        {"offense": "KC", "defense": "NYJ", "epa_per_play": 0.12, "weight": 60},
        {"offense": "MIA", "defense": "BUF", "epa_per_play": -0.15, "weight": 60},
        {"offense": "NYJ", "defense": "BUF", "epa_per_play": -0.18, "weight": 60},
        {"offense": "MIA", "defense": "KC", "epa_per_play": -0.10, "weight": 60},
        # Single fluke outlier game (-1.20 EPA from two 99-yard fumble returns)
        {"offense": "BUF", "defense": "KC", "epa_per_play": -1.20, "weight": 60},
    ]
    res_t = osf_student_t_multilevel_team_epa(games, df=4.0, ridge_lambda=5.0)
    assert res_t["downweighted_flukes"] >= 1
    assert res_t["min_robust_weight"] < 0.50

    # 2. Team-specific random-slope HFA shrinks toward league mean
    hfa = osf_team_specific_random_slope_hfa([("DEN", 6.0), ("DEN", 4.0), ("NYJ", -4.0), ("NYJ", -2.0)], prior_strength_games=16.0)
    assert hfa["team_hfa"]["DEN"]["shrunk_hfa"] > hfa["team_hfa"]["NYJ"]["shrunk_hfa"]
    assert abs(hfa["team_hfa"]["DEN"]["shrunk_hfa"]) < abs(hfa["team_hfa"]["DEN"]["raw_hfa"])

    # 3. Selective Penalty-EPA retains pre-snap false starts and strips noisy DPI flukes
    pen = osf_selective_penalty_epa_decomposition(
        [
            {"epa": 0.5, "penalty": 0, "penalty_type": ""},
            {"epa": -0.6, "penalty": 1, "penalty_type": "False Start"},
            {"epa": 2.8, "penalty": 1, "penalty_type": "Defensive Pass Interference"},
        ]
    )
    assert pen["stable_penalty_count"] == 1
    assert pen["noisy_penalty_count"] == 1
    assert pen["noisy_ref_epa_stripped_total"] == pytest.approx(2.8, abs=1e-4)
    assert pen["clean_signal_epa_per_play"] < pen["raw_epa_per_play"]

    # 4. QB Volatility Gini / VOLoe detects high-variance boom/bust passer vs steady floor passer
    boom_bust = [2.5, -2.2, 2.8, -2.4, 2.3, -2.1, 2.6, -2.5, 0.1, 0.0] * 3
    steady = [0.15, 0.10, 0.12, 0.08, 0.14, 0.11, 0.09, 0.13, 0.10, 0.12] * 3
    v_boom = osf_qb_volatility_gini_and_voloe(boom_bust)
    v_steady = osf_qb_volatility_gini_and_voloe(steady)
    assert v_boom["modified_gini"] > v_steady["modified_gini"]
    assert v_boom["tail_scale_multiplier"] > v_steady["tail_scale_multiplier"]

    # 5. WR1-split defense classifies shadow lockdown vs WR1 funnel
    lockdown = osf_wr1_split_defense_epa(def_wr1_epa_allowed=-0.10, def_non_wr1_epa_allowed=0.20, n_wr1_targets=50)
    funnel = osf_wr1_split_defense_epa(def_wr1_epa_allowed=0.45, def_non_wr1_epa_allowed=0.05, n_wr1_targets=50)
    assert lockdown["coverage_archetype"] == "SHADOW_WR1_LOCKDOWN_FEED_WR2_TE"
    assert lockdown["wr1_proj_mult"] < 1.0 < lockdown["wr2_te_proj_mult"]
    assert funnel["coverage_archetype"] == "WR1_FUNNEL_DEFENSE"
    assert funnel["wr1_proj_mult"] > 1.0


def test_phase36_mem0_rules_and_mcp_14_tools():
    mem = EpisodicBettingMemory()
    ids = {x["lesson_id"] for x in mem.lessons}
    assert "MEM-15" in ids and "MEM-16" in ids

    srv = GSEIntelligenceMCPServer()
    tool_names = {t["name"] for t in srv.list_tools()}
    assert len(tool_names) == 14
    assert "evaluate_bk47_dfs_10gate_audit" in tool_names
    assert "evaluate_bk49_osf_qb_volatility_and_wr1" in tool_names

    resp = srv.call_tool(
        "evaluate_bk49_osf_qb_volatility_and_wr1",
        {
            "play_epas": [0.2, -0.1, 0.4, 0.1, -0.2, 0.3, 0.0, 0.2],
            "def_wr1_epa_allowed": -0.08,
            "def_non_wr1_epa_allowed": 0.22,
        },
    )
    assert resp["isError"] is False
    parsed = json.loads(resp["content"][0]["text"])
    assert "qb_volatility" in parsed and parsed["wr1_split_defense"]["coverage_archetype"] == "SHADOW_WR1_LOCKDOWN_FEED_WR2_TE"
