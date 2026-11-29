"""Standalone Sovereign NCAAF / CFB Prediction, Calibration & Execution Package."""

from intelligence.ncaaf.data_ingestor import (
    DEFAULT_FBS_DATA_PATH,
    harvest_2026_fbs_and_live_slate,
)
from intelligence.ncaaf.sovereign_ncaaf_engine import (
    NCAAF_CANONICAL_CONSTANTS,
    evaluate_ncaaf_slate,
    fit_chronological_college_ratings,
    simulate_ncaaf_game_10k,
)
from intelligence.ncaaf.walkforward_calibration import (
    run_ncaaf_walkforward_calibration,
)

__all__ = [
    "DEFAULT_FBS_DATA_PATH",
    "NCAAF_CANONICAL_CONSTANTS",
    "evaluate_ncaaf_slate",
    "fit_chronological_college_ratings",
    "harvest_2026_fbs_and_live_slate",
    "run_ncaaf_walkforward_calibration",
    "simulate_ncaaf_game_10k",
]
