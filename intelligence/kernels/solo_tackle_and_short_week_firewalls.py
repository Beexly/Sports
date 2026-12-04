"""Week 13 TNF Post-Game Firewalls: Solo vs. Combined Tackles, Short-Week Under-Bias & Target-vs-ADOT Decoy.

Implements fail-closed market definition and structural prop guards derived from
the 2026-12-03 Week 13 TNF (KC 17 @ LAR 10) post-game settlement audit:
  1. Solo Tackles vs. Combined Tackles+Assists Market Firewall (Nate Landman 2 solo / 5 total rule).
  2. TNF / Short-Week Low-Total Under-Bias Guardrail (interior pressure + clock drain).
  3. Target Count vs. ADOT Decoy Trap Guardrail (Travis Kelce 3/7, 14 yds rule).
"""
from __future__ import annotations

import math
import re
from typing import Any, Literal

TackleMarketType = Literal["solo_tackles", "combined_tackles_assists", "unknown"]

_SOLO_TOKENS_RE = re.compile(
    r"(?:\bsolo\b|tackles_solo|solo_tackles|solo_tackle|defensive_solo)",
    re.IGNORECASE,
)
_COMBINED_TOKENS_RE = re.compile(
    r"(?:tackles\s*\+\s*assists|tackles_assists|tackles_and_assists|"
    r"combined_tackles|total_tackles|t\+a|\btot(?:al)?\s+tackles\b|"
    r"player_tackles_assists)",
    re.IGNORECASE,
)

_PASS_YDS_KEYS = frozenset({"pass_yds", "passing_yards", "total passing yards (incl. overtime)"})
_REC_YDS_KEYS = frozenset({"rec_yds", "receiving_yards", "total receiving yards (incl. overtime)"})
_RUSH_ATT_KEYS = frozenset({"rush_att", "rushing_attempts", "carries", "total rushing attempts (incl. overtime)"})
_FGM_KEYS = frozenset({"fgm", "fg_made", "field_goals_made", "total field goals made"})


def classify_tackle_market(market_label: str | None) -> TackleMarketType:
    """Classify a defensive tackle market label strictly.

    Generic labels such as 'tackles' or 'defensive tackles' return 'unknown' so
    downstream pricing and settlement fail closed instead of guessing.
    """
    text = str(market_label or "").strip()
    if not text:
        return "unknown"
    has_solo = bool(_SOLO_TOKENS_RE.search(text))
    has_combined = bool(_COMBINED_TOKENS_RE.search(text))
    if has_solo and not has_combined:
        return "solo_tackles"
    if has_combined and not has_solo:
        return "combined_tackles_assists"
    return "unknown"


def _is_finite_non_neg(value: float | None) -> bool:
    if value is None:
        return False
    try:
        v = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(v) and v >= 0.0


def evaluate_solo_vs_combined_tackle_firewall(
    *,
    market_label: str,
    projection_stat_type: str | None,
    projected_mean: float | None,
    line: float,
    side: str,
    solo_mean: float | None = None,
    combined_mean: float | None = None,
) -> dict[str, Any]:
    """Fail closed unless market definition and projection distribution strictly match."""
    market_type = classify_tackle_market(market_label)
    proj_type = classify_tackle_market(projection_stat_type)

    base = {
        "market_type": market_type,
        "projection_type": proj_type,
        "line": float(line),
        "side": str(side or "").strip().upper(),
    }

    if market_type == "unknown":
        return {
            **base,
            "passed": False,
            "action": "BLOCK_PASS",
            "reason": "AMBIGUOUS_TACKLE_MARKET_DEFINITION",
            "trap_code": "TRAP_AMBIGUOUS_TACKLE_MARKET",
        }

    if proj_type == "unknown":
        return {
            **base,
            "passed": False,
            "action": "BLOCK_PASS",
            "reason": "UNSPECIFIED_PROJECTION_STAT_TYPE",
            "trap_code": "TRAP_UNSPECIFIED_TACKLE_PROJECTION",
        }

    if market_type == "solo_tackles" and proj_type != "solo_tackles":
        return {
            **base,
            "passed": False,
            "action": "BLOCK_PASS",
            "reason": "SOLO_MARKET_PRICED_WITH_COMBINED_MEAN",
            "trap_code": "TRAP_SOLO_VS_COMBINED_MISMATCH",
        }

    if market_type == "combined_tackles_assists" and proj_type != "combined_tackles_assists":
        return {
            **base,
            "passed": False,
            "action": "BLOCK_PASS",
            "reason": "COMBINED_MARKET_PRICED_WITH_SOLO_MEAN",
            "trap_code": "TRAP_SOLO_VS_COMBINED_MISMATCH",
        }

    selected_mean = (
        solo_mean if market_type == "solo_tackles" and solo_mean is not None else
        combined_mean if market_type == "combined_tackles_assists" and combined_mean is not None else
        projected_mean
    )
    if not _is_finite_non_neg(selected_mean):
        return {
            **base,
            "passed": False,
            "action": "BLOCK_PASS",
            "reason": "MISSING_MATCHED_DISTRIBUTION_MEAN",
            "trap_code": "TRAP_MISSING_TACKLE_MEAN",
        }

    return {
        **base,
        "passed": True,
        "action": "ALLOW",
        "reason": "MATCHED_TACKLE_MARKET_AND_DISTRIBUTION",
        "trap_code": None,
        "selected_mean": float(selected_mean),
    }


def grade_tackle_prop_settlement(
    *,
    market_label: str,
    line: float,
    side: str,
    actual_solo: int,
    actual_assists: int,
) -> dict[str, Any]:
    """Grade a defensive tackle prop strictly by its verified market rule."""
    market_type = classify_tackle_market(market_label)
    norm_side = str(side or "").strip().upper()
    if market_type == "unknown":
        return {
            "market_type": "unknown",
            "actual_value": None,
            "grade": "INVALID_MARKET",
            "reason": "AMBIGUOUS_TACKLE_MARKET_DEFINITION",
        }

    actual_val = int(actual_solo) if market_type == "solo_tackles" else int(actual_solo) + int(actual_assists)
    line_f = float(line)
    if actual_val == line_f:
        grade = "PUSH"
    elif norm_side == "OVER":
        grade = "WIN" if actual_val > line_f else "LOSS"
    elif norm_side == "UNDER":
        grade = "WIN" if actual_val < line_f else "LOSS"
    else:
        grade = "INVALID_SIDE"

    return {
        "market_type": market_type,
        "actual_solo": int(actual_solo),
        "actual_assists": int(actual_assists),
        "actual_combined": int(actual_solo) + int(actual_assists),
        "actual_value": actual_val,
        "line": line_f,
        "side": norm_side,
        "grade": grade,
    }


def evaluate_tnf_short_week_under_bias_guardrail(
    *,
    is_tnf_or_short_week: bool,
    market_total: float,
    stat_key: str,
    side: str,
    position: str = "",
    opp_pressure_rate: float | None = None,
    neutral_pace_slow: bool = False,
    lead_rb_early_down_snap_share: float | None = None,
    is_backup_rb: bool = False,
    has_explicit_over_catalyst: bool = False,
) -> dict[str, Any]:
    """Guard against TNF / short-week low-total OVER volume traps."""
    norm_stat = str(stat_key or "").strip().lower()
    norm_side = str(side or "").strip().upper()
    norm_pos = str(position or "").strip().upper()

    pressure_rock_fight = (
        opp_pressure_rate is not None
        and float(opp_pressure_rate) >= 0.35
        and neutral_pace_slow
    )
    rock_fight = bool(is_tnf_or_short_week) and (float(market_total) <= 44.5 or pressure_rock_fight)

    if not rock_fight:
        return {
            "passed": True,
            "regime": "STANDARD",
            "aligned_with_regime": False,
            "action": "ALLOW",
            "trap_code": None,
            "shrinkage_factor": 1.0,
        }

    is_backup_carry_risk = (
        norm_stat in _RUSH_ATT_KEYS
        and is_backup_rb
        and lead_rb_early_down_snap_share is not None
        and float(lead_rb_early_down_snap_share) >= 0.70
    )
    is_under_sweep_market = (
        norm_stat in _PASS_YDS_KEYS
        or norm_stat in _FGM_KEYS
        or (norm_stat in _REC_YDS_KEYS and norm_pos in ("TE", "RB", ""))
        or is_backup_carry_risk
    )

    if norm_side == "UNDER" and is_under_sweep_market:
        return {
            "passed": True,
            "regime": "TNF_SHORT_WEEK_ROCK_FIGHT_UNDER_BIAS",
            "aligned_with_regime": True,
            "action": "ALLOW_ALIGNED_UNDER",
            "trap_code": None,
            "shrinkage_factor": 1.0,
        }

    if norm_side == "OVER" and is_under_sweep_market:
        if has_explicit_over_catalyst:
            return {
                "passed": True,
                "regime": "TNF_SHORT_WEEK_ROCK_FIGHT_UNDER_BIAS",
                "aligned_with_regime": False,
                "action": "ALLOW_WITH_SHRINKAGE",
                "trap_code": None,
                "shrinkage_factor": 0.85,
            }
        return {
            "passed": False,
            "regime": "TNF_SHORT_WEEK_ROCK_FIGHT_UNDER_BIAS",
            "aligned_with_regime": False,
            "action": "BLOCK_UNCAPPED_TNF_OVER",
            "trap_code": "TRAP_TNF_SHORT_WEEK_LOW_TOTAL_OVER",
            "shrinkage_factor": 0.80,
        }

    return {
        "passed": True,
        "regime": "TNF_SHORT_WEEK_ROCK_FIGHT_UNDER_BIAS",
        "aligned_with_regime": False,
        "action": "ALLOW",
        "trap_code": None,
        "shrinkage_factor": 1.0,
    }


def evaluate_target_vs_adot_decoy_guardrail(
    *,
    position: str,
    stat_key: str,
    side: str,
    targets: float | None = None,
    target_share: float | None = None,
    adot: float | None = None,
    recent_yds_per_target: float | None = None,
    recent_long: float | None = None,
    bracket_coverage: bool = False,
) -> dict[str, Any]:
    """Block WR/TE receiving-yard OVERs when target count masks collapsed ADOT/YAC."""
    norm_pos = str(position or "").strip().upper()
    norm_stat = str(stat_key or "").strip().lower()
    norm_side = str(side or "").strip().upper()

    if norm_pos not in ("WR", "TE") or norm_stat not in _REC_YDS_KEYS or norm_side != "OVER":
        return {
            "passed": True,
            "action": "ALLOW",
            "trap_code": None,
            "reason": "NOT_APPLICABLE",
        }

    high_targets = (targets is not None and float(targets) >= 6.0) or (
        target_share is not None and float(target_share) >= 0.18
    )
    collapsed_depth = (
        (adot is not None and float(adot) <= 6.0)
        or (bracket_coverage and recent_yds_per_target is not None and float(recent_yds_per_target) <= 4.5)
        or (
            recent_yds_per_target is not None
            and float(recent_yds_per_target) <= 3.5
            and recent_long is not None
            and float(recent_long) <= 12.0
        )
    )

    if high_targets and collapsed_depth:
        return {
            "passed": False,
            "action": "BLOCK_OVER_DECOY_TRAP",
            "trap_code": "TRAP_TARGET_VS_ADOT_DECOY",
            "reason": "HIGH_TARGETS_WITH_COLLAPSED_ADOT_OR_BRACKET_YPT",
        }

    return {
        "passed": True,
        "action": "ALLOW",
        "trap_code": None,
        "reason": "HEALTHY_TARGET_DEPTH_PROFILE",
    }
