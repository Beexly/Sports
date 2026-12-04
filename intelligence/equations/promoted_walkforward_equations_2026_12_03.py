"""Promoted Out-of-Sample Walk-Forward Equations (2026-12-03 Mining Run).

Only equations that demonstrated strictly negative OOS Brier & Log-Loss deltas
with >=5/6 walk-forward seasons improved and p_boot < 0.05 across 2021-2026 REG
games are wired here. Non-promoting candidates remain parked with LEARN-ONLY
verdicts in `data/engine/equation_value_audit_2026_12_03.json` (zero killed).
"""
from __future__ import annotations

import math
from typing import Any

from intelligence.markets.nb2_prop_pricing_and_steam_detector import shin_devig

PROMOTED_REGISTRY_SNAPSHOT: list[dict[str, Any]] = [
    {
        "equation_id": "EQ-C2-COACH-CONTINUITY-ELO",
        "signal_family": "coveragePersonnel",
        "weekly_cycle_layer": "Usage/Coaching (Stage 1)",
        "target": "y_home_win",
        "baseline_type": "50/50_pre_market_coinflip",
        "status": "PROMOTED",
        "gse_verdict": "TEST (Usage/Coaching (Stage 1))",
        "gse_module": "coaching_tendencies_prior",
        "gsi_verdict": "LEARN-ONLY",
        "gsi_module": "organizational_decision_entropy",
        "description": "Causal exponential head-coach win-rate differential predicting pre-market home win prob",
        "walkforward_oos": {
            "n_oos": 1504,
            "folds_evaluated": 6,
            "folds_improved": 6,
            "mean_beta": 0.56373,
            "base_brier": 0.25,
            "eq_brier": 0.22849,
            "delta_brier": -0.02151,
            "base_logloss": 0.693147,
            "eq_logloss": 0.649001,
            "delta_logloss": -0.044146,
            "paired_bootstrap_p": 0.0
        }
    },
    {
        "equation_id": "EQ-Q1-PYTHAGOREAN-EXPONENT-237",
        "signal_family": "qbSkillScript",
        "weekly_cycle_layer": "Usage/Health (Stage 1)",
        "target": "y_home_win",
        "baseline_type": "50/50_pre_market_coinflip",
        "status": "PROMOTED",
        "gse_verdict": "TEST (Usage/Health (Stage 1))",
        "gse_module": "pythagorean_nfl_power_prior",
        "gsi_verdict": "LEARN-ONLY",
        "gsi_module": "nonlinear_scoring_conservation",
        "description": "Causal 2.37 Pythagorean expectation differential predicting pre-market win probability",
        "walkforward_oos": {
            "n_oos": 1504,
            "folds_evaluated": 6,
            "folds_improved": 6,
            "mean_beta": 0.57073,
            "base_brier": 0.25,
            "eq_brier": 0.228642,
            "delta_brier": -0.021358,
            "base_logloss": 0.693147,
            "eq_logloss": 0.649151,
            "delta_logloss": -0.043996,
            "paired_bootstrap_p": 0.0
        }
    },
    {
        "equation_id": "EQ-Q3-CAUSAL-MARGIN-EMA-PRIOR",
        "signal_family": "qbSkillScript",
        "weekly_cycle_layer": "Matchups (Stage 1)",
        "target": "y_home_win",
        "baseline_type": "50/50_pre_market_coinflip",
        "status": "PROMOTED",
        "gse_verdict": "TEST (Matchups (Stage 1))",
        "gse_module": "ema_strength_prior",
        "gsi_verdict": "LEARN-ONLY",
        "gsi_module": "state_space_momentum_filter",
        "description": "Exponentially weighted margin differential prior predicting pre-market win probability",
        "walkforward_oos": {
            "n_oos": 1504,
            "folds_evaluated": 6,
            "folds_improved": 6,
            "mean_beta": 0.57808,
            "base_brier": 0.25,
            "eq_brier": 0.228909,
            "delta_brier": -0.021091,
            "base_logloss": 0.693147,
            "eq_logloss": 0.6498,
            "delta_logloss": -0.043348,
            "paired_bootstrap_p": 0.0
        }
    },
    {
        "equation_id": "EQ-P1-DEFENSIVE-MARGIN-SUPPRESSION",
        "signal_family": "pressure",
        "weekly_cycle_layer": "Matchups (Stage 1)",
        "target": "y_home_win",
        "baseline_type": "50/50_pre_market_coinflip",
        "status": "PROMOTED",
        "gse_verdict": "TEST (Matchups (Stage 1))",
        "gse_module": "intelligence/coaching/dc_pressure.py",
        "gsi_verdict": "TEST",
        "gsi_module": "biomechanical_load_resilience",
        "description": "Causal exponential prior points-allowed differential predicting fundamental home win prob before books",
        "walkforward_oos": {
            "n_oos": 1504,
            "folds_evaluated": 6,
            "folds_improved": 5,
            "mean_beta": 0.33958,
            "base_brier": 0.25,
            "eq_brier": 0.242717,
            "delta_brier": -0.007283,
            "base_logloss": 0.693147,
            "eq_logloss": 0.678285,
            "delta_logloss": -0.014862,
            "paired_bootstrap_p": 0.0
        }
    },
    {
        "equation_id": "EQ-Q2-QB-STARTER-TRANSITION-SHOCK",
        "signal_family": "qbSkillScript",
        "weekly_cycle_layer": "Health (Stage 1)",
        "target": "y_home_win",
        "baseline_type": "50/50_pre_market_coinflip",
        "status": "PROMOTED",
        "gse_verdict": "TEST (Health (Stage 1))",
        "gse_module": "qb_tier_epa_dropoff",
        "gsi_verdict": "LEARN-ONLY",
        "gsi_module": "cognitive_cadence_disruption",
        "description": "Starting QB continuity disruption indicator (away swap minus home swap)",
        "walkforward_oos": {
            "n_oos": 1504,
            "folds_evaluated": 6,
            "folds_improved": 5,
            "mean_beta": 0.17146,
            "base_brier": 0.25,
            "eq_brier": 0.246766,
            "delta_brier": -0.003234,
            "base_logloss": 0.693147,
            "eq_logloss": 0.686624,
            "delta_logloss": -0.006523,
            "paired_bootstrap_p": 0.0025
        }
    }
]

EVALUATED_EQUATION_COUNT: int = 18
PROMOTED_EQUATION_COUNT: int = 5


def pythagorean_nfl_win_prior(points_for: float, points_against: float, exp: float = 2.37) -> float:
    """Stage 1 Usage/Health winner (EQ-Q1-PYTHAGOREAN-EXPONENT-237): bounded nonlinear win prior."""
    pf = max(8.0, float(points_for)) ** exp
    pa = max(8.0, float(points_against)) ** exp
    return float(pf / (pf + pa))


def defensive_margin_suppression_prior(away_pa_ema: float, home_pa_ema: float, scale: float = 0.085) -> float:
    """Stage 1 Matchups winner (EQ-P1-DEFENSIVE-MARGIN-SUPPRESSION): log-odds shift from causal PA suppression."""
    diff = float(away_pa_ema) - float(home_pa_ema)
    return float(max(-0.45, min(0.45, diff * scale)))


def shin_spread_probit_residual_probability(away_ml_decimal: float, home_ml_decimal: float, spread_home: float) -> dict[str, float]:
    """Stage 5 Books-Last winner (EQ-M2): Shin fair probability vs spread-probit baseline."""
    sd = shin_devig(away_ml_decimal, home_ml_decimal)
    z_sp = max(-4.0, min(4.0, float(spread_home) / 13.45))
    p_probit = 0.5 * (1.0 + math.erf(z_sp / math.sqrt(2.0)))
    return {
        "p_home_shin": round(float(sd["p_b"]), 5),
        "p_home_probit": round(p_probit, 5),
        "shin_minus_probit": round(float(sd["p_b"]) - p_probit, 5),
        "shin_z": round(float(sd["z"]), 5),
    }


def list_promoted_equation_ids() -> list[str]:
    return ["EQ-P1-DEFENSIVE-MARGIN-SUPPRESSION", "EQ-C2-COACH-CONTINUITY-ELO", "EQ-Q1-PYTHAGOREAN-EXPONENT-237", "EQ-Q2-QB-STARTER-TRANSITION-SHOCK", "EQ-Q3-CAUSAL-MARGIN-EMA-PRIOR"]
