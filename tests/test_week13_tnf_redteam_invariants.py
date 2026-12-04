#!/usr/bin/env python3
"""Regression tests pinning Week 13 TNF red-team engineering fixes and delivery invariants."""
from __future__ import annotations

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

RUNNER_PATH = REPO_ROOT / "scripts" / "ops" / "run_week13_tnf_kc_la_5stage_jev.py"
EVALUATOR_PATH = REPO_ROOT / "intelligence" / "props" / "tnf_360_conserved_prop_evaluator.py"
MANIFEST_PATH = REPO_ROOT / "data" / "published" / "active_member_delivery_manifest.json"
COMMITMENT_PATH = REPO_ROOT / "data" / "engine" / "week13_tnf_merkle_commitment.json"
CARD_PATH = REPO_ROOT / "data" / "engine" / "week13_tnf_calibrated_sniper_card_2026_12_03.json"


def test_one_owner_injury_accounting_and_ir_recency_cutoff() -> None:
    src = RUNNER_PATH.read_text(encoding="utf-8")
    assert "def _is_recent_absence(" in src
    assert 'dt >= "2026-11-18"' in src
    assert "_sync_active_storefront_pack_files(dossier, release_vault=release_vault)" in src
    # simulate_matchup_pbp must receive empty injury flag lists because Stage 2 owns injury EPA deltas
    sim_idx = src.index("sim_res = simulate_matchup_pbp(")
    sim_block = src[sim_idx : sim_idx + 220]
    assert "[]" in sim_block
    assert "kc_inj_flags" not in sim_block
    assert "la_inj_flags" not in sim_block


def test_evaluator_uses_receiver_max_longest_pass_and_discrete_quarters() -> None:
    src = EVALUATOR_PATH.read_text(encoding="utf-8")
    assert "def _split_quarters_discrete(" in src
    assert 'pvecs["patrick mahomes"]["longest_pass"] = np.clip(np.maximum.reduce(kc_longest_list)' in src
    assert 'pvecs["matthew stafford"]["longest_pass"] = np.clip(np.maximum.reduce(la_longest_list)' in src


def test_la_double_wr_vacuum_ranks_mumpfield_above_higbee() -> None:
    from intelligence.props.tnf_360_conserved_prop_evaluator import _build_la_double_wr_vacuum_shares

    shares, meta = _build_la_double_wr_vacuum_shares(["Puka Nacua", "Davante Adams"], {})
    assert abs(sum(shares.values()) - 1.0) < 1e-3
    assert shares["konata mumpfield"] > shares["tyler higbee"]
    assert meta["mass_moved"] > 0.30


def test_manifest_merkle_root_matches_commitment_without_selection_leaks() -> None:
    manifest_raw = MANIFEST_PATH.read_text(encoding="utf-8")
    manifest = json.loads(manifest_raw)
    commitment = json.loads(COMMITMENT_PATH.read_text(encoding="utf-8"))
    card = json.loads(CARD_PATH.read_text(encoding="utf-8"))

    assert manifest["expected_merkle_root"] == commitment["merkle_root"]
    assert len(manifest["expected_merkle_root"]) == 64
    plays = card["sniper_card"]
    assert 1 <= len(plays) <= 5
    assert len(manifest["committed_pick_ids"]) == len(plays)
    for play in plays:
        assert play["selection"] not in manifest_raw


def test_fantasy_pts_composite_uses_real_dk_ppr_history(tmp_path: Path) -> None:
    import duckdb
    from intelligence.props.tnf_360_conserved_prop_evaluator import _load_nflverse_player_logs

    src = EVALUATOR_PATH.read_text(encoding="utf-8")
    assert '"fantasy_pts": "fantasy_pts"' in src
    assert '"fantasy_pts": "rec_yds"' not in src

    parquet_path = tmp_path / "stats_player_week_2026.parquet"
    con = duckdb.connect()
    con.execute(
        f"""
        COPY (
            SELECT 'Test Runner' AS player_display_name, 'LA' AS team, 'RB' AS position, 12 AS week, 'REG' AS season_type,
                   0.0 AS passing_yards, 0.0 AS passing_tds, 0.0 AS passing_interceptions, 0.0 AS attempts, 0.0 AS completions,
                   105.0 AS rushing_yards, 20.0 AS carries, 1.0 AS rushing_tds,
                   15.0 AS receiving_yards, 2.0 AS receptions, 3.0 AS targets, 0.0 AS receiving_tds,
                   0.0 AS fg_made, 0.0 AS pat_made, 0.0 AS def_sacks, 0.0 AS def_tackles_solo, 0.0 AS def_tackle_assists
            UNION ALL
            SELECT 'Test Quarterback' AS player_display_name, 'KC' AS team, 'QB' AS position, 12 AS week, 'REG' AS season_type,
                   310.0 AS passing_yards, 2.0 AS passing_tds, 1.0 AS passing_interceptions, 34.0 AS attempts, 23.0 AS completions,
                   20.0 AS rushing_yards, 4.0 AS carries, 0.0 AS rushing_tds,
                   0.0 AS receiving_yards, 0.0 AS receptions, 0.0 AS targets, 0.0 AS receiving_tds,
                   0.0 AS fg_made, 0.0 AS pat_made, 0.0 AS def_sacks, 0.0 AS def_tackles_solo, 0.0 AS def_tackle_assists
        ) TO '{parquet_path.as_posix()}' (FORMAT PARQUET)
        """
    )
    con.close()

    logs = _load_nflverse_player_logs(parquet_path, "KC", "LA")
    # RB: 105*0.1 + 1*6 + 15*0.1 + 2*1 + 3 (100+ rush bonus) = 23.0 (NOT rec_yds 15.0)
    assert logs["test runner"]["fantasy_pts"] == [23.0]
    # QB: 310*0.04 + 2*4 - 1*1 + 20*0.1 + 3 (300+ pass bonus) = 24.4
    assert logs["test quarterback"]["fantasy_pts"] == [24.4]
