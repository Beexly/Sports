"""
Unit & Integration Tests for Phase 34:
  - BK-40: OT Anchor-Agility vs Edge Get-Off Acceleration Burst Trench Index
  - BK-41: WR Route-Kinetics, DB Hip-Transition Agility & Causal ESPN QBR Lookup
  - BK-42: Dual-Discipline 80%+ Ultra-Sniper Card Selector (<= 1 play/game deduplication)
"""

from __future__ import annotations

from intelligence.kernels.bdb2027_kinematics_and_ultrasniper_v9 import (
    bk40_ot_vs_edge_getoff_trench_kinematics,
    bk41_wr_route_kinetics_and_db_hip_transition,
    bk42_select_80pct_ultrasniper_card,
    load_player_kinematic_and_qbr_tables,
)


def test_bk40_ot_vs_edge_getoff_acceleration_beats_top_speed() -> None:
    # Elite explosive edge (high vertical/broad + fast cone) overwhelms heavy slow OT
    edge_wins = bk40_ot_vs_edge_getoff_trench_kinematics(
        ot_wt_lbs=302.0, ot_vertical_in=25.0, ot_broad_in=98.0, ot_cone_s=8.05,
        edge_wt_lbs=255.0, edge_vertical_in=39.0, edge_broad_in=127.0, edge_forty_s=4.62, edge_cone_s=6.88,
    )
    assert edge_wins["edge_getoff_index"] > 1.0
    assert edge_wins["net_ot_trench_adv"] < -1.5

    # Elite athletic OT shuts down average edge
    ot_wins = bk40_ot_vs_edge_getoff_trench_kinematics(
        ot_wt_lbs=324.0, ot_vertical_in=33.0, ot_broad_in=115.0, ot_cone_s=7.35,
        edge_wt_lbs=250.0, edge_vertical_in=31.0, edge_broad_in=112.0, edge_forty_s=4.78, edge_cone_s=7.35,
    )
    assert ot_wins["ot_protection_index"] > 0.8
    assert ot_wins["net_ot_trench_adv"] > 1.5


def test_bk41_wr_route_kinetics_and_local_combine_qbr_tables() -> None:
    # Agile route-runner WR vs stiff-hipped DB -> positive kinematic separation edge
    res = bk41_wr_route_kinetics_and_db_hip_transition(
        wr_vertical_in=39.0, wr_broad_in=128.0, wr_cone_s=6.68, wr_shuttle_s=4.05, wr_forty_s=4.42,
        db_cone_s=7.18, db_shuttle_s=4.34, db_vertical_in=33.5, draft_ovr=12.0,
    )
    assert res["wr_route_kinetics_idx"] > 0.9
    assert res["db_hip_transition_idx"] < -0.5
    assert res["wr_vs_db_kinematic_edge"] > 1.5
    assert res["draft_capital_pedigree"] > 0.25

    tables = load_player_kinematic_and_qbr_tables()
    assert len(tables["combine_by_name"]) > 5000
    assert len(tables["qbr_by_team_week"]) > 5000


def test_bk42_ultrasniper_enforces_1_per_game_and_blocks_role_shocks() -> None:
    cands = [
        {"player": "P1", "matchup": "NYG @ PHI", "unanimous": True, "is_role_shock": False, "memory_warnings": [], "p_pure_side": 0.68, "weighted_cat_bk33": 6.50, "conformal_z_bk33": 0.35},
        {"player": "P2_DUP_GAME", "matchup": "NYG @ PHI", "unanimous": True, "is_role_shock": False, "memory_warnings": [], "p_pure_side": 0.64, "weighted_cat_bk33": 6.32, "conformal_z_bk33": 0.20},
        {"player": "P3_ROLE_SHOCK", "matchup": "DET @ GB", "unanimous": True, "is_role_shock": True, "memory_warnings": [], "p_pure_side": 0.85, "weighted_cat_bk33": 7.50, "conformal_z_bk33": 0.80},
        {"player": "P4_CLEAN", "matchup": "KC @ BUF", "unanimous": True, "is_role_shock": False, "memory_warnings": [], "p_pure_side": 0.66, "weighted_cat_bk33": 6.10, "conformal_z_bk33": 0.30},
    ]
    card = bk42_select_80pct_ultrasniper_card(cands, min_pure_prob=0.60, min_weighted_catalysts=5.75, max_per_game=1, max_card_size=8)
    names = [x["player"] for x in card]
    assert names == ["P1", "P4_CLEAN"]
