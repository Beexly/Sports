#!/usr/bin/env python3
"""
Canonical simulation package alias for Sovereign V61 Coach-First Zero-Bookmaker Engine
(`intelligence/kernels/sovereign_v61_true_coach_first_zero_book_sim_engine.py`),
with Motif Nov 28 10-Finding Sweep Math Bridge (`motif_nov28_sweep_math_bridge`) wired
pre-Stage-5 under strict zero-bookmaker invariance (`BK-547`).

Pure 7-bit ASCII.
"""

from __future__ import annotations

from intelligence.kernels.motif_nov28_sweep_math_bridge import (
    compile_motif_nov28_matchup_signals,
)
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    BookmakerContaminationError,
    FORBIDDEN_PRE_STAGE5_BOOK_KEYS,
    allocate_pure_coach_first_players,
    assert_zero_bookmaker_contamination_pre_stage5,
    compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
    evaluate_books_last_and_anchor_parlays,
    load_causal_2026_coach_and_roster_features,
    simulate_pure_coach_first_matchup,
)

allocate_empirical_player_and_360_derivative_props = allocate_pure_coach_first_players

__all__ = [
    "BookmakerContaminationError",
    "FORBIDDEN_PRE_STAGE5_BOOK_KEYS",
    "allocate_empirical_player_and_360_derivative_props",
    "allocate_pure_coach_first_players",
    "assert_zero_bookmaker_contamination_pre_stage5",
    "compile_holistic_coach_psych_nutrition_and_sovereign_tensor",
    "compile_motif_nov28_matchup_signals",
    "evaluate_books_last_and_anchor_parlays",
    "load_causal_2026_coach_and_roster_features",
    "simulate_pure_coach_first_matchup",
]
