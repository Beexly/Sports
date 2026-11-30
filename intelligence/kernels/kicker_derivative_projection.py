"""Kicker derivative projections (audit-only, fail-closed).

Turns the Stream-15R causal kicker model into field-goal derivatives for a
matchup, but only surfaces a derivative when BOTH gates hold:

1. The walk-forward OOS model actually beats the distance-only baseline
   (Brier and log-loss both lower) with >= MIN_OOS_FG attempts.
2. The matchup edge for that team exceeds MIN_EDGE (default 0.01 = 1pp).

The OOS lift here is real but tiny (436 attempts, Brier 0.120132 -> 0.119948),
so most games correctly produce no derivative. Nothing in this module can
publish a pick or feed a prior; it is telemetry for the board only.
"""
from __future__ import annotations

from typing import Any

MIN_OOS_FG = 100
MIN_EDGE = 0.01


def oos_gate(oos: dict[str, Any]) -> tuple[bool, str]:
    """Return (passed, reason). Fail closed on missing or degenerate metrics."""
    n = oos.get("n_fg_attempts")
    if not isinstance(n, (int, float)) or n < MIN_OOS_FG:
        return False, "INSUFFICIENT_OOS_FG"
    try:
        b_phys = float(oos["brier_stream_15r_physics"])
        b_base = float(oos["brier_distance_baseline"])
        l_phys = float(oos["log_loss_stream_15r_physics"])
        l_base = float(oos["log_loss_distance_baseline"])
    except (KeyError, TypeError, ValueError):
        return False, "METRICS_UNAVAILABLE"
    if not (b_phys < b_base and l_phys < l_base):
        return False, "NO_OOS_LIFT"
    return True, "OOS_GATE_PASS"


def project_kicker_derivatives(matchup: dict[str, Any], oos: dict[str, Any],
                               min_edge: float = MIN_EDGE) -> dict[str, Any]:
    """Return {eligible, reasons, derivatives, gate}. Never publishes."""
    gate_ok, gate_reason = oos_gate(oos)
    base = {"eligible": False, "reasons": [gate_reason], "derivatives": {},
            "gate": gate_reason, "market_weight": 0.0, "use": "AUDIT_ONLY"}
    if not gate_ok or not matchup.get("available"):
        if matchup.get("available") is False and gate_ok:
            base["reasons"] = ["MODEL_UNAVAILABLE"]
            base["gate"] = "MODEL_UNAVAILABLE"
        return base

    away = str(matchup.get("away_team", "away"))
    home = str(matchup.get("home_team", "home"))
    edges = {
        away: matchup.get("stream_15r_away_kicker_edge"),
        home: matchup.get("stream_15r_home_kicker_edge"),
    }
    derivs = {}
    for team, edge in edges.items():
        if isinstance(edge, (int, float)) and abs(float(edge)) >= min_edge:
            derivs[team] = {
                "team": team, "fg_make_edge": round(float(edge), 6),
                "direction": "positive" if float(edge) > 0 else "negative",
            }
    base["reasons"] = [gate_reason if derivs else "NO_EDGE_CLEARS_THRESHOLD"]
    base["derivatives"] = derivs
    base["eligible"] = bool(derivs)
    base["threshold"] = min_edge
    base["air_density_ratio"] = matchup.get("air_density_ratio")
    return base
