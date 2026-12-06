"""Empirical football reality and data-freshness guardrails for GSE NFL pipelines."""

from .empirical_football_reality_gate import (
    CANONICAL_NFL_STADIUM_COORDS,
    CANONICAL_NFL_STADIUM_ROOFS,
    EmpiricalRealityGateError,
    assert_zero_overlap_tickets,
    check_data_freshness,
    check_extreme_model_disagreement,
    check_prop_snap_floor,
    check_weather_integrity,
    compute_qb_swap_epa_haircut,
    compute_realistic_player_share_weight,
    compute_weather_log_odds_penalty,
    detect_backfield_committee,
    is_indoor_venue,
    is_severe_weather,
    normalize_player_name,
    run_empirical_football_reality_gate,
)

__all__ = [
    "CANONICAL_NFL_STADIUM_COORDS",
    "CANONICAL_NFL_STADIUM_ROOFS",
    "EmpiricalRealityGateError",
    "assert_zero_overlap_tickets",
    "check_data_freshness",
    "check_extreme_model_disagreement",
    "check_prop_snap_floor",
    "check_weather_integrity",
    "compute_qb_swap_epa_haircut",
    "compute_realistic_player_share_weight",
    "compute_weather_log_odds_penalty",
    "detect_backfield_committee",
    "is_indoor_venue",
    "is_severe_weather",
    "normalize_player_name",
    "run_empirical_football_reality_gate",
]
