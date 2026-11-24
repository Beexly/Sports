"""
Phase 48 (V19) Unit & Integration Tests:
  - Autonomous BK-89/BK-99 Multi-Round Factor Discovery (Loop A 1999-2026 Games + Loop B RFID Receivers)
  - Live Zero-Bookmaker 2026 Week 12 16-Game Card + Standalone Receiver-Prop Board (FTN + NGS + ESPN)
  - Sports Universe Physics Codex (BK-102, 72 signals) + 102 Verified Kernels + 28 Mem0 Rules + V19 Engine
"""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase48_autoresearch_v19_zero_peek_proof():
    p = REPO_ROOT / "data" / "engine" / "phase48_autoresearch_bk89_bk99_discovery_v19_2026_11_24.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["zero_bookmaker_anchoring"] is True
    assert d["espn_w11_finals_applied"] == 13

    # Loop A: NFL 1999-2026 state-space autoresearch + Agent-R MCTS splice
    la = d["loop_a_nfl_games_1999_2026_spine"]
    assert la["selected_v19_spine"]["agent_r_splice_adopted"] is True
    assert la["full_2016_2026_oos"]["n_games"] >= 2900
    assert la["full_2016_2026_oos"]["v19_brier"] < la["full_2016_2026_oos"]["baseline_brier"]
    assert la["full_2016_2026_oos"]["boole_frechet_coherence_pct"] == 100.0
    assert la["blind_2022_2026_unseen_holdout"]["v19_brier"] < la["blind_2022_2026_unseen_holdout"]["baseline_brier"]
    assert la["live_2026_w11_holdout"]["n_games"] == 13

    # Loop B: Stadium RFID Receiver Props blind 2024-2026 win over both OLS and V18 Huber
    lb = d["loop_b_rfid_receivers_2018_2026"]
    assert lb["full_2018_2026_oos"]["v19_champion_mae_yds"] < lb["full_2018_2026_oos"]["v18_huber_mae_yds"]
    assert lb["full_2018_2026_oos"]["dm_z_v19_vs_v18_huber"] < -3.0
    assert lb["blind_2024_2026_unseen_holdout"]["v19_champion_mae_yds"] < lb["blind_2024_2026_unseen_holdout"]["v18_huber_mae_yds"]
    assert lb["blind_2024_2026_unseen_holdout"]["dm_z_v19_vs_v18_huber"] < -2.0


def test_phase48_live_week12_cards_and_102_kernels_v19():
    p = REPO_ROOT / "data" / "engine" / "phase48_live_2026_week12_cards_v19_2026_11_24.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["zero_bookmaker_anchoring"] is True
    assert d["live_espn_w11_finals_applied"] == 13
    assert d["week12_game_card_count"] == 16
    assert d["week12_receiver_board_count"] >= 80
    assert all(g["boole_frechet_coherent"] is True for g in d["week12_full_16_game_card"])
    assert all(g["conviction_badge"].endswith("/100") for g in d["week12_full_16_game_card"])
    assert any(r["taleb_100plus_prob_pct"] > 5.0 for r in d["week12_top_40_receiver_props"])

    # Platform totals: >= 102 verified kernels, >= 28 Mem0 rules, all core proofs present
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 102
    assert snap["mem0_lessons_count"] >= 28
    assert snap["all_core_proofs_present"] is True
