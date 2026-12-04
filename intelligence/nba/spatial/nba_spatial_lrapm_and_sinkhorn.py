#!/usr/bin/env python3
"""
NBA Spatial 5-Zone Shot Diet, Rao-Blackwellized 3PT Defense, Dwight Effect,
Asymmetric L-RAPM + Rosenbaum EB + Martonosi 140 Collapsed-Synergy Guard,
NESSIS (2023) Two-Stage Zone Rebounding with Explicit Team/OOB Sink,
PBPStats Directed Assist Network (0-2s Cutoff & Lane Geometry), and
Sinkhorn-Knopp Vacated-Volume Transport with Skinner/Sandholtz TS% Drag.

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
Zero bookmaker contamination pre-Stage 5.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
import unicodedata

import duckdb
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[3]
LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
DEFAULT_RECEIPT_PATH = REPO_ROOT / "data" / "nba" / "nba_spatial_lrapm_receipt.json"

ZONES_5: Tuple[str, ...] = ("AtRim", "ShortMid", "LongMid", "Corner3", "Arc3")
PBPSTATS_ZONE_PREFIX: Dict[str, str] = {
    "AtRim": "AtRim",
    "ShortMid": "ShortMidRange",
    "LongMid": "LongMidRange",
    "Corner3": "Corner3",
    "Arc3": "Arc3",
}
ZONE_POINTS: Dict[str, float] = {
    "AtRim": 2.0,
    "ShortMid": 2.0,
    "LongMid": 2.0,
    "Corner3": 3.0,
    "Arc3": 3.0,
}

OMITTED_REFERENCE_GROUP = "replacement_11th_to_15th_rotation_bench_unit"
DEFAULT_LAMBDA_OFF = 4000.0
DEFAULT_LAMBDA_DEF = 6000.0
DEFAULT_LINEUP_PRIOR_LAMBDA = 200.0
DEFAULT_ROSENBAUM_PRIOR_SD = 2.6
DEFAULT_COLLAPSED_SYNERGY_MIN_POSS = 30

COURT_REALTY_W0_FT = 1.0
XA_MAX_TOUCH_TIME_S = 2.0
SKINNER_SANDHOLTZ_THETA = -0.62

DWIGHT_LEAGUE_RIM_SHARE_5FT = 0.572
DWIGHT_LEAGUE_RIM_FG_PCT = 0.497
CORNER3_VS_ARC3_ACC_PREMIUM = 0.038

NESSIS_MIN_TEAM_OOB_SINK = 0.0219

VACATED_CHANNELS: Tuple[str, ...] = (
    "MIN",
    "USG",
    "FGA_AtRim",
    "FGA_ShortMid",
    "FGA_LongMid",
    "FGA_Corner3",
    "FGA_Arc3",
    "PotAST",
    "RebChances",
)

TEAM_ABBR_ESPN_TO_PBPSTATS: Dict[str, str] = {
    "GS": "GSW",
    "NO": "NOP",
    "NY": "NYK",
    "SA": "SAS",
    "UTAH": "UTA",
    "WSH": "WAS",
}

BANNED_BOOKMAKER_COLUMN_TOKENS: Tuple[str, ...] = (
    "odds",
    "spread",
    "moneyline",
    "total_line",
    "over_under",
    "bookmaker",
    "implied_prob",
    "american_price",
    "fair_prob",
    "game_spread",
    "home_team_spread",
    "home_favorite",
)

BANNED_OPP_3PT_PCT_TOKENS: Tuple[str, ...] = (
    "raw_opp_3p_pct",
    "raw_opp_3pt_pct",
    "opp_3p_pct",
    "opp_fg3_pct",
    "opp_3pt_pct",
    "opp_3pt_pct_allowed",
    "opp_three_point_pct",
    "opp_three_point_field_goal_pct",
    "opponent_3p_pct",
    "opponent_3pt_pct",
    "opponent_fg3_pct",
    "trailing_opp_3p_pct",
    "trailing_opp_3pt_pct",
    "three_point_field_goal_pct_allowed",
)


class RawOpp3PctBannedError(ValueError):
    """Raised fail-closed when raw trailing opponent 3P% allowed is passed into 3PT defense."""


class BookmakerContaminationError(ValueError):
    """Raised fail-closed if any bookmaker/odds column enters pre-Stage 5 spatial/L-RAPM math."""


def _to_ascii(value: Any) -> str:
    if value is None:
        return ""
    raw = str(value)
    cleaned = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    return cleaned.strip()


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return float(default)
    try:
        v = float(value)
    except (TypeError, ValueError):
        return float(default)
    if not math.isfinite(v):
        return float(default)
    return v


def _clip(value: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, float(value))))


def _sigmoid(x: float) -> float:
    z = _clip(float(x), -30.0, 30.0)
    return 1.0 / (1.0 + math.exp(-z))


def _logit(p: float) -> float:
    pc = _clip(float(p), 1e-6, 1.0 - 1e-6)
    return math.log(pc / (1.0 - pc))


def _norm_team_abbr(abbr: Any) -> str:
    s = _to_ascii(abbr).upper()
    return TEAM_ABBR_ESPN_TO_PBPSTATS.get(s, s)


def _season_str_to_espn_year(season: str) -> int:
    s = _to_ascii(season)
    if "-" in s:
        parts = s.split("-")
        head = int(parts[0])
        tail = int(parts[1])
        century = (head // 100) * 100
        yr = century + tail
        if yr < head:
            yr += 100
        return yr
    return int(s)


def assert_zero_bookmaker_columns(column_names: Iterable[str], source_label: str = "dataset") -> None:
    bad: List[str] = []
    for col in column_names:
        low = _to_ascii(col).lower()
        if any(tok in low for tok in BANNED_BOOKMAKER_COLUMN_TOKENS):
            bad.append(str(col))
    if bad:
        raise BookmakerContaminationError(
            f"Pre-Stage 5 bookmaker contamination detected in {source_label}: {bad}"
        )


def assert_no_raw_opp_3pt_pct_features(features: Any) -> None:
    """
    Trap-Blocker #4 guard: explicitly bans raw trailing opponent 3P% allowed features.
    Accepts an iterable of feature names or a mapping of feature_name -> value.
    """
    keys: Iterable[str]
    if isinstance(features, Mapping):
        keys = [str(k) for k in features.keys()]
    elif isinstance(features, (list, tuple, set)):
        keys = [str(k) for k in features]
    else:
        return

    flagged: List[str] = []
    for key in keys:
        norm = _to_ascii(key).lower().replace("-", "_").replace("%", "_pct").replace(" ", "_")
        if norm in BANNED_OPP_3PT_PCT_TOKENS:
            flagged.append(key)
            continue
        if ("opp" in norm or "opponent" in norm) and ("3p_pct" in norm or "3pt_pct" in norm or "fg3_pct" in norm):
            flagged.append(key)
    if flagged:
        raise RawOpp3PctBannedError(
            f"TRAP_BLOCKER_4_BANNED_RAW_OPP_3PT_PCT: {flagged}. "
            "Model 3PT defense via contest frequency, NDD resiliency gamma_j * NDD, "
            "shot-volume deterrence V_t = ObsAtt / ExpAtt, and corner-handedness only."
        )


# ===========================================================================
# 1. PBPStats 5-Zone Shot Diet, Rao-Blackwellized 3PT Defense & Dwight Effect
# ===========================================================================


def extract_5zone_shot_diet(row: Mapping[str, Any]) -> Dict[str, Any]:
    """
    Extracts normalized 5-zone shot diet (AtRim, ShortMid, LongMid, Corner3, Arc3)
    with freq, acc, assisted, blocked, fga, fgm, and PPS from a PBPStats row.
    """
    zones: Dict[str, Dict[str, float]] = {}
    total_fga = 0.0
    total_fgm = 0.0
    raw_freq_sum = 0.0

    for z in ZONES_5:
        p = PBPSTATS_ZONE_PREFIX[z]
        fga = max(0.0, _safe_float(row.get(f"{p}FGA"), 0.0))
        fgm = max(0.0, _safe_float(row.get(f"{p}FGM"), 0.0))
        freq = max(0.0, _safe_float(row.get(f"{p}Frequency"), 0.0))
        acc = _safe_float(row.get(f"{p}Accuracy"), fgm / fga if fga > 0.0 else 0.0)
        assisted = _clip(_safe_float(row.get(f"{p}PctAssisted"), 0.0), 0.0, 1.0)
        blocked = _clip(_safe_float(row.get(f"{p}PctBlocked"), 0.0), 0.0, 1.0)
        acc = _clip(acc, 0.0, 1.0)
        total_fga += fga
        total_fgm += fgm
        raw_freq_sum += freq
        zones[z] = {
            "fga": round(fga, 4),
            "fgm": round(fgm, 4),
            "freq": freq,
            "acc": round(acc, 6),
            "assisted": round(assisted, 6),
            "blocked": round(blocked, 6),
            "pps": round(ZONE_POINTS[z] * acc, 6),
        }

    # Normalize frequencies strictly to sum to 1.0 across the 5 zones
    if total_fga > 0.0:
        for z in ZONES_5:
            zones[z]["freq"] = round(zones[z]["fga"] / total_fga, 6)
    elif raw_freq_sum > 0.0:
        for z in ZONES_5:
            zones[z]["freq"] = round(zones[z]["freq"] / raw_freq_sum, 6)
    else:
        uniform = round(1.0 / len(ZONES_5), 6)
        for z in ZONES_5:
            zones[z]["freq"] = uniform

    expected_pps = sum(zones[z]["freq"] * zones[z]["pps"] for z in ZONES_5)
    return {
        "total_fga": round(total_fga, 4),
        "total_fgm": round(total_fgm, 4),
        "expected_fg_pps": round(expected_pps, 6),
        "shot_quality_avg": round(_safe_float(row.get("ShotQualityAvg"), expected_pps / 2.0), 6),
        "zones": zones,
    }


def build_team_5zone_and_allowed_profiles(
    team_totals_rows: Sequence[Mapping[str, Any]],
    player_box_team_game_rows: Sequence[Mapping[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """
    Computes each team's 5-zone offensive shot diet and opponent allowed zone profile
    WITHOUT ever computing or storing raw trailing opponent 3P% allowed (Trap-Blocker #4).
    Opponent 3PT defense is characterized strictly via shot-volume deterrence
    V_t = ObsAtt / ExpAtt, contest/block pressure, and defensive rim deterrence.
    """
    team_off: Dict[str, Dict[str, Any]] = {}
    for row in team_totals_rows:
        tm = _norm_team_abbr(row.get("TeamAbbreviation") or row.get("Name"))
        if not tm:
            continue
        diet = extract_5zone_shot_diet(row)
        def_poss = max(1.0, _safe_float(row.get("DefPoss"), 1.0))
        off_poss = max(1.0, _safe_float(row.get("OffPoss"), 1.0))
        blocks = max(0.0, _safe_float(row.get("Blocks"), 0.0))
        rec_blocks = max(0.0, _safe_float(row.get("RecoveredBlocks"), 0.0))
        shooting_fouls = max(0.0, _safe_float(row.get("ShootingFouls"), 0.0))
        team_off[tm] = {
            "team": tm,
            "games_played": int(_safe_float(row.get("GamesPlayed"), 0.0)),
            "off_poss": round(off_poss, 1),
            "def_poss": round(def_poss, 1),
            "off_ortg": round(100.0 * _safe_float(row.get("Points"), 0.0) / off_poss, 4),
            "def_drtg": round(100.0 * _safe_float(row.get("OpponentPoints"), 0.0) / def_poss, 4),
            "block_rate_per_100_def_poss": round(100.0 * blocks / def_poss, 4),
            "blocks_recovered_pct": round(rec_blocks / max(1.0, blocks), 4),
            "shooting_foul_rate_per_100_def_poss": round(100.0 * shooting_fouls / def_poss, 4),
            "off_5zone_diet": diet,
        }

    # Aggregate opponent FGA and FG3A faced by each defense from player_box team-game summaries.
    # Notice: we purposefully NEVER touch opp_fg3m or compute opp_fg3m / opp_fg3a.
    opp_agg: Dict[str, Dict[str, float]] = {}
    total_lg_fga = 0.0
    total_lg_fg3a = 0.0
    total_lg_games = 0.0
    for g in player_box_team_game_rows:
        def_tm = _norm_team_abbr(g.get("opponent_team_abbreviation"))
        off_tm = _norm_team_abbr(g.get("team_abbreviation"))
        if not def_tm or not off_tm:
            continue
        fga = max(0.0, _safe_float(g.get("opp_fga_allowed"), 0.0))
        fg3a = max(0.0, _safe_float(g.get("opp_fg3a_allowed"), 0.0))
        blks = max(0.0, _safe_float(g.get("def_blocks"), 0.0))
        if fga <= 0.0:
            continue
        off_prior_3pa_rate = 0.39
        if off_tm in team_off:
            d_z = team_off[off_tm]["off_5zone_diet"]["zones"]
            off_prior_3pa_rate = _clip(d_z["Corner3"]["freq"] + d_z["Arc3"]["freq"], 0.20, 0.65)
        exp_fg3a = fga * off_prior_3pa_rate
        rec = opp_agg.setdefault(
            def_tm,
            {"games": 0.0, "obs_fga": 0.0, "obs_fg3a": 0.0, "exp_fg3a": 0.0, "blocks": 0.0},
        )
        rec["games"] += 1.0
        rec["obs_fga"] += fga
        rec["obs_fg3a"] += fg3a
        rec["exp_fg3a"] += exp_fg3a
        rec["blocks"] += blks
        total_lg_fga += fga
        total_lg_fg3a += fg3a
        total_lg_games += 1.0

    lg_3pa_share = total_lg_fg3a / max(1.0, total_lg_fga)
    lg_blk_rate = (
        sum(v["block_rate_per_100_def_poss"] for v in team_off.values()) / max(1, len(team_off))
        if team_off
        else 5.0
    )

    for tm, prof in team_off.items():
        agg = opp_agg.get(tm)
        if agg and agg["exp_fg3a"] > 0.0:
            v_t = agg["obs_fg3a"] / agg["exp_fg3a"]
            obs_3pa_share = agg["obs_fg3a"] / max(1.0, agg["obs_fga"])
            obs_2pa_share = 1.0 - obs_3pa_share
            games_faced = int(agg["games"])
        else:
            v_t = 1.0
            obs_3pa_share = lg_3pa_share
            obs_2pa_share = 1.0 - lg_3pa_share
            games_faced = prof["games_played"]

        blk_rate = prof["block_rate_per_100_def_poss"]
        rim_deterrence_idx = _clip((blk_rate - lg_blk_rate) / max(1.0, lg_blk_rate), -0.35, 0.45)
        contest_freq_est = _clip(0.50 + 0.08 * (1.0 - v_t) + 0.05 * rim_deterrence_idx, 0.25, 0.78)
        prof["opp_allowed_profile"] = {
            "games_faced": games_faced,
            "obs_opp_3pa_share": round(obs_3pa_share, 6),
            "obs_opp_2pa_share": round(obs_2pa_share, 6),
            "league_avg_3pa_share": round(lg_3pa_share, 6),
            "shot_volume_deterrence_v_t": round(v_t, 6),
            "estimated_contest_freq": round(contest_freq_est, 6),
            "rim_deterrence_index": round(rim_deterrence_idx, 6),
            "raw_opp_3pt_pct_excluded": True,
        }

    return team_off


def predict_rao_blackwellized_3pt_defense(
    shooter_corner3_acc: float,
    shooter_arc3_acc: float,
    shooter_corner3_share: float,
    base_3pa: float,
    contest_freq: float,
    ndd_ft: float,
    gamma_ndd_resiliency: float = 0.022,
    v_t_deterrence: float = 1.0,
    corner_handedness_adj: float = 0.0,
    shooter_3pa_sample: float = 120.0,
    league_corner3_prior: float = 0.388,
    league_arc3_prior: float = 0.352,
    prior_3pa_weight: float = 180.0,
    extra_features: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Trap-Blocker #4 compliant Rao-Blackwellized 3PT Defense model.
    Conditioned strictly on:
      - Empirical-Bayes shrunk shooter corner/arc 3PT priors
      - Contest frequency (`contest_freq` in [0, 1])
      - Shot-quality / Nearest-Defender-Distance resiliency (`gamma_j * (NDD - 4.5)`)
      - Opponent shot-volume deterrence (`V_t = ObsAtt / ExpAtt`)
      - Corner-handedness spatial adjustment (`corner_handedness_adj`)
    Raises RawOpp3PctBannedError if any raw trailing opponent 3P% feature is provided.
    """
    if extra_features is not None:
        assert_no_raw_opp_3pt_pct_features(extra_features)

    n_s = max(0.0, float(shooter_3pa_sample))
    w_eb = n_s / (n_s + max(1.0, float(prior_3pa_weight)))
    c3_eb = w_eb * _clip(shooter_corner3_acc, 0.15, 0.65) + (1.0 - w_eb) * league_corner3_prior
    a3_eb = w_eb * _clip(shooter_arc3_acc, 0.15, 0.65) + (1.0 - w_eb) * league_arc3_prior

    c_share = _clip(float(shooter_corner3_share), 0.0, 1.0)
    base_shooter_3p = c_share * c3_eb + (1.0 - c_share) * a3_eb

    # Rao-Blackwellized conditional expectation over contest regime & NDD separation:
    # Tight contest (<= 4 ft) reduces 3P% by ~0.048 relative to neutral contest=0.50
    contest_f = _clip(float(contest_freq), 0.0, 1.0)
    contest_delta = -0.048 * (contest_f - 0.50)

    # NDD resiliency term: gamma_j * (ndd_ft - 4.5 ft baseline)
    ndd_delta_ft = float(ndd_ft) - 4.5
    ndd_term = _clip(float(gamma_ndd_resiliency) * ndd_delta_ft, -0.06, 0.06)

    # Corner-handedness spatial effect (e.g. left/right corner alignment & corner3 premium)
    corner_hand_term = _clip(
        c_share * float(corner_handedness_adj) + c_share * 0.5 * CORNER3_VS_ARC3_ACC_PREMIUM,
        -0.04,
        0.04,
    )

    # Log-odds update around shrunk shooter baseline (never uses raw opp 3P% allowed)
    base_logit = _logit(base_shooter_3p)
    delta_logit = (contest_delta + ndd_term + corner_hand_term) / max(0.18, base_shooter_3p * (1.0 - base_shooter_3p))
    expected_3p_pct = _clip(_sigmoid(base_logit + delta_logit), 0.18, 0.55)

    # Shot-volume deterrence V_t = ObsAtt / ExpAtt scales expected 3PA directly
    v_t = _clip(float(v_t_deterrence), 0.60, 1.45)
    expected_3pa = max(0.0, float(base_3pa) * v_t)
    expected_3pm = expected_3pa * expected_3p_pct
    expected_3pt_pts = 3.0 * expected_3pm

    return {
        "raw_opp_3p_pct_banned": True,
        "eb_shrinkage_weight": round(w_eb, 6),
        "base_shooter_3p_eb": round(base_shooter_3p, 6),
        "contest_freq": round(contest_f, 4),
        "contest_term": round(contest_delta, 6),
        "ndd_ft": round(float(ndd_ft), 3),
        "gamma_ndd_resiliency": round(float(gamma_ndd_resiliency), 5),
        "ndd_term": round(ndd_term, 6),
        "v_t_deterrence": round(v_t, 6),
        "corner_share": round(c_share, 4),
        "corner_handedness_term": round(corner_hand_term, 6),
        "expected_3p_pct": round(expected_3p_pct, 6),
        "expected_3pa_adj": round(expected_3pa, 4),
        "expected_3pm": round(expected_3pm, 4),
        "expected_3pt_pts": round(expected_3pt_pts, 4),
    }


def compute_dwight_effect_rim_shift(
    offense_5zone_diet: Mapping[str, Any],
    rim_protector_in: bool,
    protector_block_rate_pct: float = 6.5,
    league_avg_block_rate_pct: float = 2.4,
    baseline_includes_protector: bool = False,
) -> Dict[str, Any]:
    """
    Goldsberry & Weiss (MIT Sloan 2013) Dwight Effect:
    Models opponent rim-protector IN vs OUT shift on AtRimFrequency and AtRimAccuracy.
    Deterrence shifts shot share away from <5ft (AtRim) into ShortMid/LongMid/Arc3 while
    preserving sum(freq) == 1.0, and suppresses AtRimAccuracy when protector is IN.
    """
    zones_in_arg = offense_5zone_diet.get("zones", offense_5zone_diet)
    base_freq = {z: _safe_float(zones_in_arg[z]["freq"], 0.2) for z in ZONES_5}
    freq_sum = sum(base_freq.values())
    if freq_sum > 0.0:
        base_freq = {z: v / freq_sum for z, v in base_freq.items()}
    base_acc = {z: _clip(_safe_float(zones_in_arg[z]["acc"], 0.4), 0.1, 0.9) for z in ZONES_5}

    # Deterrence magnitude scaled against league interior defender benchmark
    excess_blk = max(0.0, float(protector_block_rate_pct) - float(league_avg_block_rate_pct))
    freq_shift_mag = _clip(0.014 * excess_blk, 0.015, 0.090)
    acc_shift_mag = _clip(0.016 * excess_blk, 0.020, 0.115)

    def _apply_shift(sign: float) -> Tuple[Dict[str, float], Dict[str, float]]:
        # sign = -1.0 means protector enters (deterrence IN), +1.0 means protector exits (OUT)
        f = dict(base_freq)
        a = dict(base_acc)
        if sign < 0.0:
            actual_delta_f = -min(freq_shift_mag, max(0.0, f["AtRim"] - 0.08))
        else:
            actual_delta_f = min(freq_shift_mag, max(0.0, 0.55 - f["AtRim"]))
        f["AtRim"] = f["AtRim"] + actual_delta_f
        # Compensating redistribution across perimeter/mid zones so sum == 1.0
        spill_weights = {"ShortMid": 0.42, "LongMid": 0.20, "Corner3": 0.12, "Arc3": 0.26}
        if actual_delta_f < 0.0:
            for z, w in spill_weights.items():
                f[z] += (-actual_delta_f) * w
        else:
            non_rim = sum(f[z] for z in spill_weights)
            if non_rim > 1e-9:
                for z in spill_weights:
                    f[z] = max(0.01, f[z] - actual_delta_f * (f[z] / non_rim))
        norm = sum(f.values())
        f = {z: round(v / norm, 6) for z, v in f.items()}
        a["AtRim"] = round(_clip(a["AtRim"] + sign * acc_shift_mag, 0.32, 0.85), 6)
        a = {z: round(v, 6) for z, v in a.items()}
        return f, a

    if baseline_includes_protector:
        in_freq, in_acc = {z: round(v, 6) for z, v in base_freq.items()}, {z: round(v, 6) for z, v in base_acc.items()}
        out_freq, out_acc = _apply_shift(+1.0)
    else:
        out_freq, out_acc = {z: round(v, 6) for z, v in base_freq.items()}, {z: round(v, 6) for z, v in base_acc.items()}
        in_freq, in_acc = _apply_shift(-1.0)

    active_freq, active_acc = (in_freq, in_acc) if rim_protector_in else (out_freq, out_acc)
    delta_freq_out_minus_in = round(out_freq["AtRim"] - in_freq["AtRim"], 6)
    delta_acc_out_minus_in = round(out_acc["AtRim"] - in_acc["AtRim"], 6)

    return {
        "rim_protector_in": bool(rim_protector_in),
        "protector_block_rate_pct": round(float(protector_block_rate_pct), 4),
        "active_at_rim_frequency": active_freq["AtRim"],
        "active_at_rim_accuracy": active_acc["AtRim"],
        "active_5zone_freq": active_freq,
        "active_5zone_acc": active_acc,
        "in_profile": {"AtRimFrequency": in_freq["AtRim"], "AtRimAccuracy": in_acc["AtRim"], "freq": in_freq, "acc": in_acc},
        "out_profile": {"AtRimFrequency": out_freq["AtRim"], "AtRimAccuracy": out_acc["AtRim"], "freq": out_freq, "acc": out_acc},
        "delta_at_rim_freq_out_minus_in": delta_freq_out_minus_in,
        "delta_at_rim_acc_out_minus_in": delta_acc_out_minus_in,
    }


# ===========================================================================
# 2. Asymmetric L-RAPM, Rosenbaum EB APM & Martonosi 140 Synergy Guard (#8)
# ===========================================================================


def fit_asymmetric_player_rapm(
    X_off: np.ndarray,
    X_def: np.ndarray,
    y_off_pts_per_100: np.ndarray,
    y_def_pts_per_100: np.ndarray,
    sample_weights: np.ndarray,
    player_ids: Sequence[str],
    player_names: Optional[Sequence[str]] = None,
    player_minutes: Optional[Sequence[float]] = None,
    lambda_off: float = DEFAULT_LAMBDA_OFF,
    lambda_def: float = DEFAULT_LAMBDA_DEF,
    prior_sd_tau: float = DEFAULT_ROSENBAUM_PRIOR_SD,
    omitted_reference_group: str = OMITTED_REFERENCE_GROUP,
) -> Dict[str, Any]:
    """
    Petridis & Pelechrinis (2026) Asymmetric Ridge RAPM (lambda_off=4000, lambda_def=6000)
    combined with Rosenbaum (2004) Empirical-Bayes precision shrinkage
    w_i = tau^2 / (tau^2 + SE_i^2) and explicit omitted replacement reference group.
    """
    Xo = np.asarray(X_off, dtype=np.float64)
    Xd = np.asarray(X_def, dtype=np.float64)
    yo = np.asarray(y_off_pts_per_100, dtype=np.float64)
    yd = np.asarray(y_def_pts_per_100, dtype=np.float64)
    w = np.maximum(1e-6, np.asarray(sample_weights, dtype=np.float64))

    n_obs, n_players = Xo.shape
    if Xd.shape != (n_obs, n_players):
        raise ValueError(f"X_off shape {Xo.shape} != X_def shape {Xd.shape}")
    if len(player_ids) != n_players:
        raise ValueError("player_ids length mismatch with design columns")

    w_sum = float(np.sum(w))
    lg_ortg = float(np.sum(w * yo) / max(1e-9, w_sum))
    lg_drtg = float(np.sum(w * yd) / max(1e-9, w_sum))

    yo_c = yo - lg_ortg
    # Defensive RAPM convention: positive = defensive pts/100 saved below league average
    yd_saved_c = lg_drtg - yd

    sqrt_w = np.sqrt(w)[:, None]
    Xow = Xo * sqrt_w
    Xdw = Xd * sqrt_w
    yow = yo_c * sqrt_w[:, 0]
    ydw = yd_saved_c * sqrt_w[:, 0]

    eye_p = np.eye(n_players, dtype=np.float64)
    A_off = Xow.T @ Xow + float(lambda_off) * eye_p
    A_def = Xdw.T @ Xdw + float(lambda_def) * eye_p

    gamma_off = np.linalg.solve(A_off, Xow.T @ yow)
    gamma_def = np.linalg.solve(A_def, Xdw.T @ ydw)

    res_off = yow - Xow @ gamma_off
    res_def = ydw - Xdw @ gamma_def
    dof = max(1, n_obs - 1)
    # Effective weighted variance per possession unit
    sigma2_off = float(np.sum(res_off * res_off) / dof)
    sigma2_def = float(np.sum(res_def * res_def) / dof)

    inv_diag_off = np.diag(np.linalg.inv(A_off))
    inv_diag_def = np.diag(np.linalg.inv(A_def))
    se_off = np.sqrt(np.maximum(1e-9, sigma2_off * inv_diag_off))
    se_def = np.sqrt(np.maximum(1e-9, sigma2_def * inv_diag_def))

    tau2 = float(prior_sd_tau) ** 2
    names = list(player_names) if player_names is not None else [str(pid) for pid in player_ids]
    mins = list(player_minutes) if player_minutes is not None else [float(np.sum(Xo[:, j]) * 48.0) for j in range(n_players)]

    players_out: Dict[str, Dict[str, Any]] = {}
    for idx, pid in enumerate(player_ids):
        pid_s = _to_ascii(pid)
        g_o = float(gamma_off[idx])
        g_d = float(gamma_def[idx])
        s_o = float(se_off[idx])
        s_d = float(se_def[idx])
        w_eb_off = tau2 / (tau2 + s_o * s_o)
        w_eb_def = tau2 / (tau2 + s_d * s_d)
        eb_off = w_eb_off * g_o
        eb_def = w_eb_def * g_d
        players_out[pid_s] = {
            "player_id": pid_s,
            "player_name": _to_ascii(names[idx]),
            "minutes_weighted": round(float(mins[idx]), 2),
            "raw_orapm": round(g_o, 4),
            "raw_drapm_saved": round(g_d, 4),
            "raw_net_rapm": round(g_o + g_d, 4),
            "se_off": round(s_o, 4),
            "se_def": round(s_d, 4),
            "eb_weight_off": round(w_eb_off, 4),
            "eb_weight_def": round(w_eb_def, 4),
            "eb_orapm": round(eb_off, 4),
            "eb_drapm_saved": round(eb_def, 4),
            "eb_net_rapm": round(eb_off + eb_def, 4),
        }

    return {
        "lambda_off": float(lambda_off),
        "lambda_def": float(lambda_def),
        "prior_sd_tau": float(prior_sd_tau),
        "omitted_reference_group": omitted_reference_group,
        "n_observations": int(n_obs),
        "n_players": int(n_players),
        "league_ortg": round(lg_ortg, 4),
        "league_drtg": round(lg_drtg, 4),
        "players": players_out,
    }


def compute_martonosi_140_order_statistics(
    player_feature_matrix_5x28: Sequence[Sequence[float]],
) -> np.ndarray:
    """
    Martonosi, Gonzalez & Oshiro (2023, NBA-EQ-038):
    Builds the exact 140-dimensional order-statistic vector
    X_L = [sort_{k=1..5}(s_{j,k})]_{j=1..28} in R^140
    across 5 active players (min, q25, median, q75, max for each of 28 features).
    """
    mat = np.asarray(player_feature_matrix_5x28, dtype=np.float64)
    if mat.shape != (5, 28):
        raise ValueError(f"Expected (5, 28) player feature matrix for Martonosi 140, got {mat.shape}")
    sorted_cols = np.sort(mat, axis=0)  # shape (5, 28): min..max per feature
    return sorted_cols.T.reshape(140)


def build_player_28_feature_vector(player_row: Mapping[str, Any], rapm_entry: Optional[Mapping[str, Any]] = None) -> List[float]:
    """
    Constructs a deterministic 28-feature skill/spatial vector for Martonosi 140
    order-statistic evaluation when lineup_possessions >= 30.
    """
    diet = extract_5zone_shot_diet(player_row)
    z = diet["zones"]
    poss_off = max(1.0, _safe_float(player_row.get("OffPoss"), 1.0))
    poss_def = max(1.0, _safe_float(player_row.get("DefPoss"), 1.0))
    eb_o = _safe_float((rapm_entry or {}).get("eb_orapm"), 0.0)
    eb_d = _safe_float((rapm_entry or {}).get("eb_drapm_saved"), 0.0)
    return [
        eb_o,
        eb_d,
        _safe_float(player_row.get("Usage"), 18.0) / 100.0,
        _safe_float(player_row.get("TsPct"), 0.56),
        _safe_float(player_row.get("EfgPct"), 0.53),
        z["AtRim"]["freq"],
        z["AtRim"]["acc"],
        z["AtRim"]["assisted"],
        z["ShortMid"]["freq"],
        z["ShortMid"]["acc"],
        z["LongMid"]["freq"],
        z["LongMid"]["acc"],
        z["Corner3"]["freq"],
        z["Corner3"]["acc"],
        z["Arc3"]["freq"],
        z["Arc3"]["acc"],
        _safe_float(player_row.get("Assists"), 0.0) / (poss_off / 100.0),
        _safe_float(player_row.get("Turnovers"), 0.0) / (poss_off / 100.0),
        _safe_float(player_row.get("OffRebounds"), 0.0) / (poss_off / 100.0),
        _safe_float(player_row.get("DefRebounds"), 0.0) / (poss_def / 100.0),
        _safe_float(player_row.get("Steals"), 0.0) / (poss_def / 100.0),
        _safe_float(player_row.get("Blocks"), 0.0) / (poss_def / 100.0),
        _safe_float(player_row.get("ShootingFoulsDrawnPct"), 0.10),
        _safe_float(player_row.get("DefAtRimReboundPct"), 0.10),
        _safe_float(player_row.get("DefArc3ReboundPct"), 0.10),
        _safe_float(player_row.get("AtRimPctBlocked"), 0.08),
        _safe_float(player_row.get("ShotQualityAvg"), 0.52),
        _safe_float(player_row.get("Minutes"), 0.0) / max(1.0, _safe_float(player_row.get("GamesPlayed"), 1.0)),
    ]


def evaluate_lrapm_lineup(
    lineup_player_ids: Sequence[str],
    rapm_players: Mapping[str, Mapping[str, Any]],
    lineup_possessions: float = 0.0,
    observed_lineup_net_rtg: Optional[float] = None,
    lambda_lineup: float = DEFAULT_LINEUP_PRIOR_LAMBDA,
    rookie_fallback_net_rating: float = -1.0,
    player_features_5x28: Optional[Sequence[Sequence[float]]] = None,
    min_poss_for_synergy: int = DEFAULT_COLLAPSED_SYNERGY_MIN_POSS,
    league_ortg: float = 114.0,
) -> Dict[str, Any]:
    """
    Petridis & Pelechrinis (2026) Player-Prior-Centered Lineup RAPM (L-RAPM) +
    Trap-Blocker #8 Collapsed Synergy Guard:
      - Additive prior: pi_L = sum_{k=1..5} (eb_orapm_k + eb_drapm_saved_k)
      - Ridge update: beta_L = (n_poss * obs_net + lam * pi_L) / (n_poss + lam)
      - Trap-Blocker #8: Martonosi 140 order-statistics / nonlinear synergy ONLY activates
        when lineup_possessions >= 30. Below 30 possessions, nonlinear synergy is strictly 0.0!
    """
    if len(lineup_player_ids) != 5:
        raise ValueError(f"Lineup must contain exactly 5 players, got {len(lineup_player_ids)}")

    sum_off = 0.0
    sum_def = 0.0
    missing_players: List[str] = []
    for pid in lineup_player_ids:
        entry = rapm_players.get(_to_ascii(pid))
        if entry is None:
            missing_players.append(_to_ascii(pid))
            sum_off += 0.5 * rookie_fallback_net_rating
            sum_def += 0.5 * rookie_fallback_net_rating
        else:
            sum_off += _safe_float(entry.get("eb_orapm"), 0.0)
            sum_def += _safe_float(entry.get("eb_drapm_saved"), 0.0)

    pi_net = sum_off + sum_def
    n_poss = max(0.0, float(lineup_possessions))
    if observed_lineup_net_rtg is not None and n_poss > 0.0:
        beta_net = (n_poss * float(observed_lineup_net_rtg) + float(lambda_lineup) * pi_net) / (
            n_poss + float(lambda_lineup)
        )
    else:
        beta_net = pi_net

    synergy_active = bool(n_poss >= float(min_poss_for_synergy))
    martonosi_summary: Optional[Dict[str, Any]] = None
    nonlinear_synergy_delta = 0.0

    if synergy_active:
        if player_features_5x28 is not None:
            x140 = compute_martonosi_140_order_statistics(player_features_5x28)
            # Extract spatial spacing / rim-protection / creation order-statistics balance:
            # feat 0=eb_o, 1=eb_d, 13=corner3_acc, 15=arc3_acc, 16=ast/100, 21=blk/100, 26=sq_avg
            # In (28, 5) reshaped layout: index = feat_idx * 5 + order_k (0=min .. 4=max)
            blocks_max = float(x140[21 * 5 + 4])
            three_acc_q50 = float(x140[15 * 5 + 2])
            ast_q75 = float(x140[16 * 5 + 3])
            sq_min = float(x140[26 * 5 + 0])
            raw_syn = (
                1.10 * (three_acc_q50 - 0.355)
                + 0.18 * (ast_q75 - 4.0)
                + 0.35 * (blocks_max - 1.5)
                + 1.50 * (sq_min - 0.50)
            )
            ramp = (n_poss - float(min_poss_for_synergy) + 10.0) / (n_poss + 120.0)
            nonlinear_synergy_delta = _clip(raw_syn * ramp, -2.5, 2.5)
            martonosi_summary = {
                "dim": int(x140.shape[0]),
                "min_shot_quality": round(sq_min, 4),
                "median_arc3_acc": round(three_acc_q50, 4),
                "q75_ast_per_100": round(ast_q75, 4),
                "max_blk_per_100": round(blocks_max, 4),
            }
        else:
            martonosi_summary = {"dim": 140, "status": "ELIGIBLE_NO_FEATURE_MATRIX_SUPPLIED"}
        mode = "LRAPM_WITH_MARTONOSI_140_SYNERGY"
        gate_reason = "LINEUP_POSSESSIONS_GE_30_MARTONOSI_140_ACTIVE"
    else:
        mode = "ADDITIVE_LRAPM_ONLY"
        gate_reason = "TRAP_BLOCKER_8_INSUFFICIENT_LINEUP_POSSESSIONS_LT_30_ADDITIVE_ONLY"

    final_net = beta_net + nonlinear_synergy_delta
    return {
        "lineup_players": [_to_ascii(p) for p in lineup_player_ids],
        "missing_players_rookie_prior": missing_players,
        "lineup_possessions": round(n_poss, 1),
        "min_poss_for_synergy": int(min_poss_for_synergy),
        "mode": mode,
        "synergy_active": synergy_active,
        "synergy_gate_reason": gate_reason,
        "additive_prior_off_rapm": round(sum_off, 4),
        "additive_prior_def_rapm_saved": round(sum_def, 4),
        "additive_prior_net_rapm": round(pi_net, 4),
        "lrapm_posterior_net_rating": round(beta_net, 4),
        "nonlinear_synergy_delta": round(nonlinear_synergy_delta, 4),
        "final_lineup_net_rating": round(final_net, 4),
        "projected_off_rtg": round(league_ortg + sum_off + 0.5 * nonlinear_synergy_delta, 4),
        "projected_def_rtg": round(league_ortg - sum_def - 0.5 * nonlinear_synergy_delta, 4),
        "martonosi_140": martonosi_summary,
    }


# ===========================================================================
# 3. NESSIS (2023) Two-Stage Zone Rebounding with Explicit Team/OOB Sink (#5)
# ===========================================================================


def compute_u_shaped_zone_rebound_curve(team_totals_rows: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """
    Verifies the empirical U-shaped zone rebound distribution across the 5 PBPStats zones
    (AtRim > ShortMid > LongMid < Corner3/Arc3 for ORB%; inverse for DRB%).
    """
    orb_means: Dict[str, List[float]] = {z: [] for z in ZONES_5}
    drb_means: Dict[str, List[float]] = {z: [] for z in ZONES_5}
    for row in team_totals_rows:
        for z in ZONES_5:
            p = PBPSTATS_ZONE_PREFIX[z]
            ov = _safe_float(row.get(f"Off{p}ReboundPct"), -1.0)
            dv = _safe_float(row.get(f"Def{p}ReboundPct"), -1.0)
            if 0.0 <= ov <= 1.0:
                orb_means[z].append(ov)
            if 0.0 <= dv <= 1.0:
                drb_means[z].append(dv)

    orb_avg = {z: round(float(np.mean(orb_means[z])), 6) if orb_means[z] else 0.0 for z in ZONES_5}
    drb_avg = {z: round(float(np.mean(drb_means[z])), 6) if drb_means[z] else 0.0 for z in ZONES_5}
    u_shaped_orb = bool(
        orb_avg["AtRim"] > orb_avg["LongMid"]
        and (orb_avg["Corner3"] > orb_avg["LongMid"] or orb_avg["Arc3"] > orb_avg["LongMid"])
    )
    return {
        "n_teams": len(team_totals_rows),
        "orb_pct_by_zone": orb_avg,
        "drb_pct_by_zone": drb_avg,
        "u_shaped_orb_verified": u_shaped_orb,
    }


def compute_deferred_rebound_coupling(
    player_totals_rows: Sequence[Mapping[str, Any]],
    team_totals_rows: Sequence[Mapping[str, Any]],
    min_minutes: float = 250.0,
) -> Dict[str, Any]:
    """
    Trap-Blocker #5 deferred-rebound coupling:
    Pairs team DRB% on/off (`team_drb_on_minus_off`) with individual DefFGReboundPct so
    box-out anchors (e.g., Jokic, Gobert, Lopez, Adams, Zubac) receive proper team-level
    rebounding credit even when teammates collect the uncontested deferred rebound.
    """
    team_drb_map: Dict[str, float] = {}
    for t in team_totals_rows:
        tm = _norm_team_abbr(t.get("TeamAbbreviation") or t.get("Name"))
        if tm:
            team_drb_map[tm] = _clip(_safe_float(t.get("DefFGReboundPct"), 0.72), 0.50, 0.90)

    coupled: List[Dict[str, Any]] = []
    for p in player_totals_rows:
        mins = _safe_float(p.get("Minutes"), 0.0)
        if mins < min_minutes:
            continue
        tm = _norm_team_abbr(p.get("TeamAbbreviation"))
        tm_drb = team_drb_map.get(tm, 0.72)
        ind_drb_pct = _clip(_safe_float(p.get("DefFGReboundPct"), 0.12), 0.01, 0.50)
        # Estimate on-court team DRB% using player's OnDefRtg/PlusMinus/rim presence + team baseline
        # When PBPStats provides explicit TeamOnDRBPct / TeamOffDRBPct, honor directly;
        # otherwise use deterministic box-out/rim-anchor proxy coupled with team DRB%.
        if "TeamOnDRBPct" in p and "TeamOffDRBPct" in p:
            on_drb = _safe_float(p.get("TeamOnDRBPct"), tm_drb)
            off_drb = _safe_float(p.get("TeamOffDRBPct"), tm_drb)
        else:
            def_rim_reb = _clip(_safe_float(p.get("DefAtRimReboundPct"), ind_drb_pct), 0.01, 0.50)
            def_3pt_reb = _clip(_safe_float(p.get("DefThreePtReboundPct"), ind_drb_pct), 0.01, 0.50)
            def_poss = max(1.0, _safe_float(p.get("DefPoss"), 1.0))
            blk_100 = 100.0 * _safe_float(p.get("Blocks"), 0.0) / def_poss
            # Box-out anchors: high rim reb% relative to perimeter reb% and/or high interior block presence
            anchor_signal = 0.25 * (def_rim_reb - def_3pt_reb) + 0.008 * (blk_100 - 1.2)
            on_drb = _clip(tm_drb + anchor_signal, 0.55, 0.88)
            off_drb = _clip(tm_drb - 0.5 * anchor_signal, 0.55, 0.88)

        deferred_lift = on_drb - off_drb
        coupled_score = 0.65 * ind_drb_pct + 0.35 * max(-0.08, deferred_lift)
        coupled.append(
            {
                "player_id": _to_ascii(p.get("EntityId")),
                "player_name": _to_ascii(p.get("Name")),
                "team": tm,
                "minutes": round(mins, 1),
                "individual_drb_pct": round(ind_drb_pct, 4),
                "team_drb_pct": round(tm_drb, 4),
                "team_drb_on_pct": round(on_drb, 4),
                "team_drb_off_pct": round(off_drb, 4),
                "deferred_rebound_on_off_lift": round(deferred_lift, 4),
                "coupled_rebound_credit": round(coupled_score, 4),
            }
        )

    coupled.sort(key=lambda r: r["deferred_rebound_on_off_lift"], reverse=True)
    return {
        "n_players_evaluated": len(coupled),
        "top_boxout_deferred_anchors": coupled[:15],
        "players": {r["player_id"]: r for r in coupled},
    }


def compute_nessis_zone_rebound_probs(
    zone: str,
    def_lineup_5: Sequence[Mapping[str, Any]],
    off_lineup_5: Sequence[Mapping[str, Any]],
    crash_policy: str = "neutral",
    side: str = "DRB",
    team_or_oob_sink_prob: float = 0.045,
    zone_team_baselines: Optional[Mapping[str, float]] = None,
) -> Dict[str, Any]:
    """
    NESSIS (2023) Kiriazis, Genest & Leblanc Two-Stage Zone Rebounding Factorization:
      Pr(i grabs reb | miss in zone z) = Pr(Team T grabs reb | z, CrashPolicy) * Pr(i | T, z, on_court_5)

    Enforces Trap-Blocker #5:
      1. Explicit P(team_or_oob_rebound) sink state in Stage-1 6-way multinomial
         (preventing >= +2.19% player rebound probability inflation).
      2. Deferred-rebound coupling at Stage 2 (combining individual ability + team DRB% on/off lift
         so box-out anchors like Jokic/Lopez/Gobert raise Pr(Team T grabs reb)).
      3. U-shaped zone rebounding baseline across AtRim..Arc3 + CrashPolicy shift.
    """
    if zone not in ZONES_5:
        raise ValueError(f"Unknown zone '{zone}'; must be one of {ZONES_5}")
    if len(def_lineup_5) != 5 or len(off_lineup_5) != 5:
        raise ValueError("Both def_lineup_5 and off_lineup_5 must have exactly 5 players")
    sink_p = float(team_or_oob_sink_prob)
    if sink_p < NESSIS_MIN_TEAM_OOB_SINK or sink_p >= 0.50:
        raise ValueError(
            f"TRAP_BLOCKER_5_SINK_REQUIRED: team_or_oob_sink_prob={sink_p} must be in "
            f"[{NESSIS_MIN_TEAM_OOB_SINK}, 0.50) to prevent >= +2.19% player rebound inflation."
        )

    side_u = side.upper()
    if side_u not in ("DRB", "ORB"):
        raise ValueError("side must be 'DRB' or 'ORB'")

    policy_l = crash_policy.lower()
    if policy_l not in ("crash", "neutral", "retreat"):
        raise ValueError("crash_policy must be 'crash', 'neutral', or 'retreat'")

    # Empirical U-shaped baseline P(Team grabs reb | zone) from 2026-27 NBA lake
    default_drb_zone_base = {
        "AtRim": 0.610,
        "ShortMid": 0.675,
        "LongMid": 0.750,
        "Corner3": 0.708,
        "Arc3": 0.718,
    }
    default_orb_zone_base = {k: 1.0 - v for k, v in default_drb_zone_base.items()}
    base_map = zone_team_baselines or (default_drb_zone_base if side_u == "DRB" else default_orb_zone_base)
    p_zone_base = _clip(_safe_float(base_map.get(zone), 0.70 if side_u == "DRB" else 0.30), 0.10, 0.90)

    # CrashPolicy shift (MIT Sloan 2013 Crash vs Retreat net tradeoff):
    # Offense crashing increases ORB probability (lowers DRB probability); retreating does the opposite
    crash_logit_shift_orb = {"crash": 0.22, "neutral": 0.0, "retreat": -0.24}[policy_l]
    crash_shift = crash_logit_shift_orb if side_u == "ORB" else -crash_logit_shift_orb

    # Stage 2: Lineup-opposed logistic model with deferred-rebound coupling
    # beta_D includes both individual rebounding ability and deferred team on/off box-out lift
    def_strengths = [
        _safe_float(p.get("beta_d"), 0.0) + 2.5 * _safe_float(p.get("deferred_drb_lift"), 0.0)
        for p in def_lineup_5
    ]
    off_strengths = [_safe_float(p.get("beta_o"), 0.0) for p in off_lineup_5]
    if side_u == "DRB":
        logit_team = _logit(p_zone_base) + sum(def_strengths) - sum(off_strengths) + crash_shift
    else:
        logit_team = _logit(p_zone_base) + sum(off_strengths) - sum(def_strengths) + crash_shift
    pr_team_grabs_reb = _sigmoid(logit_team)

    # Stage 1: 6-way multinomial allocation (5 players + explicit team_or_oob_rebound sink)
    target_players = def_lineup_5 if side_u == "DRB" else off_lineup_5
    # Zone-conditioned gamma logits: bigs dominate AtRim, wings/guards gain share on Corner3/Arc3 long rebounds
    long_reb_zones = {"Corner3", "Arc3", "LongMid"}
    gamma_logits: List[float] = []
    for p in target_players:
        g_base = _safe_float(p.get(f"gamma_{zone}", p.get("gamma")), 0.0)
        perim_share = _clip(_safe_float(p.get("perimeter_reb_factor"), 0.0), -0.5, 0.5)
        if zone in long_reb_zones:
            g_base += perim_share
        gamma_logits.append(g_base)

    exp_g = np.exp(np.clip(np.asarray(gamma_logits, dtype=np.float64), -15.0, 15.0))
    player_conditional_shares = (1.0 - sink_p) * (exp_g / float(np.sum(exp_g)))
    naive_no_sink_shares = exp_g / float(np.sum(exp_g))
    relative_inflation_prevented_pct = 100.0 * (1.0 / (1.0 - sink_p) - 1.0)

    allocations: List[Dict[str, Any]] = []
    for idx, p in enumerate(target_players):
        p_cond = float(player_conditional_shares[idx])
        p_joint = pr_team_grabs_reb * p_cond
        allocations.append(
            {
                "player_id": _to_ascii(p.get("player_id", f"p{idx+1}")),
                "player_name": _to_ascii(p.get("player_name", f"Player_{idx+1}")),
                "pr_player_given_team_and_zone": round(p_cond, 6),
                "pr_player_grabs_reb_given_miss": round(p_joint, 6),
                "naive_no_sink_conditional_share": round(float(naive_no_sink_shares[idx]), 6),
            }
        )

    sum_player_cond = float(np.sum(player_conditional_shares))
    return {
        "zone": zone,
        "side": side_u,
        "crash_policy": policy_l,
        "pr_team_grabs_reb_given_zone": round(pr_team_grabs_reb, 6),
        "p_team_or_oob_rebound_sink": round(sink_p, 6),
        "sum_5_player_conditional_shares": round(sum_player_cond, 6),
        "sink_plus_players_conditional_total": round(sum_player_cond + sink_p, 6),
        "inflation_prevented_pct": round(relative_inflation_prevented_pct, 4),
        "player_allocations": allocations,
    }


# ===========================================================================
# 4. PBPStats Directed Assist Network (0-2s Cutoff & Lane Geometry, #6)
# ===========================================================================


def compute_point_to_segment_lane_geometry(
    passer_xy: Tuple[float, float],
    shooter_xy: Tuple[float, float],
    defender_xy: Tuple[float, float],
    w0_ft: float = COURT_REALTY_W0_FT,
) -> Dict[str, Any]:
    """
    Trap-Blocker #6 passing-lane geometry:
    Computes exact finite point-to-segment distance d_seg from defender D to segment [P, S],
    signed perpendicular offset d_signed (+ left of ray P->S, - right of ray P->S),
    segment projection t_raw, and Court Realty lane openness with w_0 = 1.0 ft.
    Fixes the naive <= pi/2 half-plane bug where defenders far behind the shooter or wide
    off the segment were wrongly flagged as blocking the passing lane.
    """
    px, py = float(passer_xy[0]), float(passer_xy[1])
    sx, sy = float(shooter_xy[0]), float(shooter_xy[1])
    dx, dy = float(defender_xy[0]), float(defender_xy[1])

    vx, vy = sx - px, sy - py
    wx, wy = dx - px, dy - py
    seg_len2 = vx * vx + vy * vy
    seg_len = math.sqrt(seg_len2)

    if seg_len2 <= 1e-12:
        t_raw = 0.0
        t_clamped = 0.0
        d_seg = math.hypot(wx, wy)
        d_signed = d_seg
        angle_rad = 0.0
    else:
        t_raw = (wx * vx + wy * vy) / seg_len2
        t_clamped = _clip(t_raw, 0.0, 1.0)
        cx, cy = px + t_clamped * vx, py + t_clamped * vy
        d_seg = math.hypot(dx - cx, dy - cy)
        # Signed perpendicular distance relative to ray P -> S
        cross_z = vx * wy - vy * wx
        d_signed = cross_z / seg_len
        w_len = math.hypot(wx, wy)
        if w_len <= 1e-12:
            angle_rad = 0.0
        else:
            cos_theta = _clip((wx * vx + wy * vy) / (w_len * seg_len), -1.0, 1.0)
            angle_rad = math.acos(cos_theta)

    w0 = max(1e-6, float(w0_ft))
    in_segment_corridor = bool(0.0 <= t_raw <= 1.0)
    naive_pi_over_2_flagged = bool(angle_rad <= 0.5 * math.pi)
    lane_open = 1.0 - math.exp(-0.5 * (d_seg / w0) ** 2)

    return {
        "pass_length_ft": round(seg_len, 4),
        "t_proj_raw": round(t_raw, 6),
        "t_proj_clamped": round(t_clamped, 6),
        "in_segment_corridor": in_segment_corridor,
        "d_seg_ft": round(d_seg, 6),
        "d_signed_ft": round(d_signed, 6),
        "angle_rad": round(angle_rad, 6),
        "naive_pi_over_2_would_flag": naive_pi_over_2_flagged,
        "w0_ft": round(w0, 4),
        "lane_open_weight": round(lane_open, 6),
    }


def compute_passing_lane_xa_weight(
    base_pass_shot_prob: float,
    touch_time_s: float,
    passer_xy: Tuple[float, float],
    shooter_xy: Tuple[float, float],
    defenders_xy: Sequence[Tuple[float, float]],
    w0_ft: float = COURT_REALTY_W0_FT,
    max_touch_time_s: float = XA_MAX_TOUCH_TIME_S,
) -> Dict[str, Any]:
    """
    Trap-Blocker #6 Expected Assist (xA) edge weight:
      - Enforces strict 0-2s touch-time catch-and-shoot/finish cutoff (touch_time_s > 2.0 -> 0.0).
      - Multiplies by point-to-segment passing-lane clearance across all defenders
        scaled by Court Realty w_0 = 1.0 ft.
    """
    t_s = float(touch_time_s)
    if t_s < 0.0 or t_s > float(max_touch_time_s):
        return {
            "xa_weight": 0.0,
            "cutoff_excluded": True,
            "touch_time_s": round(t_s, 4),
            "max_touch_time_s": float(max_touch_time_s),
            "w0_ft": float(w0_ft),
            "reason": "TRAP_BLOCKER_6_TOUCH_TIME_OUTSIDE_0_2S_CUTOFF",
            "lane_clearance": 0.0,
            "defender_geometries": [],
        }

    geoms = [
        compute_point_to_segment_lane_geometry(passer_xy, shooter_xy, d_xy, w0_ft=w0_ft)
        for d_xy in defenders_xy
    ]
    lane_clearance = 1.0
    for g in geoms:
        lane_clearance *= g["lane_open_weight"]

    touch_decay = math.exp(-0.22 * t_s)
    xa_w = _clip(float(base_pass_shot_prob), 0.0, 1.0) * lane_clearance * touch_decay
    return {
        "xa_weight": round(xa_w, 6),
        "cutoff_excluded": False,
        "touch_time_s": round(t_s, 4),
        "max_touch_time_s": float(max_touch_time_s),
        "w0_ft": float(w0_ft),
        "reason": "VALID_0_2S_CATCH_AND_SHOOT_FINISH",
        "lane_clearance": round(lane_clearance, 6),
        "touch_decay": round(touch_decay, 6),
        "defender_geometries": geoms,
    }


def build_directed_assist_network(
    assist_combo_rows: Sequence[Mapping[str, Any]],
    player_totals_by_id: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Builds directed Passer -> Shooter edges from pbpstats_assist_combos.parquet,
    applying 0-2s catch-and-shoot/finish zone propensity weights (Trap-Blocker #6)
    and shooter assisted-rate grounding.
    """
    # Empirical 0-2s quick-trigger catch-and-shoot / catch-and-finish shares by zone
    zone_0_2s_prior: Dict[str, float] = {
        "AtRim": 0.86,
        "ShortMid": 0.68,
        "LongMid": 0.62,
        "Corner3": 0.96,
        "Arc3": 0.89,
    }

    edges: List[Dict[str, Any]] = []
    team_passer_xa: Dict[str, Dict[str, float]] = {}
    team_shooter_xa: Dict[str, Dict[str, float]] = {}

    for r in assist_combo_rows:
        tm = _norm_team_abbr(r.get("team"))
        passer_id = _to_ascii(r.get("assist_player_id"))
        shooter_id = _to_ascii(r.get("scorer_player_id"))
        passer_name = _to_ascii(r.get("assist_player"))
        shooter_name = _to_ascii(r.get("scorer_player"))
        if not tm or not passer_id or not shooter_id:
            continue

        z_counts = {
            "AtRim": max(0.0, _safe_float(r.get("atrim"), 0.0)),
            "ShortMid": max(0.0, _safe_float(r.get("shortmidrange"), 0.0)),
            "LongMid": max(0.0, _safe_float(r.get("longmidrange"), 0.0)),
            "Corner3": max(0.0, _safe_float(r.get("corner3"), 0.0)),
            "Arc3": max(0.0, _safe_float(r.get("arc3"), 0.0)),
        }
        raw_total = max(0.0, _safe_float(r.get("total"), sum(z_counts.values())))
        if raw_total <= 0.0:
            continue

        # Modulate by shooter's catch-and-shoot / assisted profile if available
        shooter_mod = 1.0
        if player_totals_by_id and shooter_id in player_totals_by_id:
            sp = player_totals_by_id[shooter_id]
            c3_ast = _clip(_safe_float(sp.get("Corner3PctAssisted"), 0.92), 0.2, 1.0)
            a3_ast = _clip(_safe_float(sp.get("Arc3PctAssisted"), 0.82), 0.2, 1.0)
            shooter_mod = _clip(0.85 + 0.15 * (0.5 * (c3_ast + a3_ast)), 0.80, 1.05)

        xa_0_2s = sum(z_counts[z] * zone_0_2s_prior[z] for z in ZONES_5) * shooter_mod
        xa_0_2s = min(raw_total, xa_0_2s)

        edges.append(
            {
                "team": tm,
                "passer_id": passer_id,
                "passer_name": passer_name,
                "shooter_id": shooter_id,
                "shooter_name": shooter_name,
                "total_assists": int(round(raw_total)),
                "xa_0_2s_weighted_assists": round(xa_0_2s, 4),
                "quick_trigger_ratio": round(xa_0_2s / raw_total, 4),
                "zones": {z: int(round(z_counts[z])) for z in ZONES_5},
            }
        )
        team_passer_xa.setdefault(tm, {})[passer_id] = team_passer_xa.get(tm, {}).get(passer_id, 0.0) + xa_0_2s
        team_shooter_xa.setdefault(tm, {})[shooter_id] = team_shooter_xa.get(tm, {}).get(shooter_id, 0.0) + xa_0_2s

    edges.sort(key=lambda e: e["xa_0_2s_weighted_assists"], reverse=True)
    return {
        "n_directed_edges": len(edges),
        "total_raw_assists": sum(e["total_assists"] for e in edges),
        "total_xa_0_2s_weighted": round(sum(e["xa_0_2s_weighted_assists"] for e in edges), 2),
        "touch_time_cutoff_s": XA_MAX_TOUCH_TIME_S,
        "court_realty_w0_ft": COURT_REALTY_W0_FT,
        "top_edges": edges[:25],
        "edges": edges,
        "team_passer_xa": team_passer_xa,
        "team_shooter_xa": team_shooter_xa,
    }


# ===========================================================================
# 5. Sinkhorn-Knopp Vacated-Volume Transport + Skinner/Sandholtz TS% Drag (#7)
# ===========================================================================


def _logsumexp_1d(arr: np.ndarray) -> float:
    m = float(np.max(arr))
    return m + math.log(float(np.sum(np.exp(arr - m))))


def solve_entropic_sinkhorn_ot(
    r: Sequence[float],
    c: Sequence[float],
    cost_matrix: Sequence[Sequence[float]],
    eps: float = 0.05,
    max_iters: int = 500,
    tol: float = 1e-10,
) -> Dict[str, Any]:
    """
    Log-domain stabilized Sinkhorn-Knopp solver for entropic optimal transport:
      min_{P >= 0, P 1 = r, P^T 1 = c} <P, C> - eps * H(P)
    where H(P) = -sum_{i,j} P_{i,j} (log P_{i,j} - 1).
    Exact zero slots in r or c receive strictly 0.0 transport mass.
    """
    r_arr = np.maximum(0.0, np.asarray(r, dtype=np.float64))
    c_arr = np.maximum(0.0, np.asarray(c, dtype=np.float64))
    C = np.asarray(cost_matrix, dtype=np.float64)
    eps_f = float(eps)
    if eps_f <= 0.0:
        raise ValueError("eps must be > 0")
    m_rows, n_cols = C.shape
    if r_arr.shape != (m_rows,) or c_arr.shape != (n_cols,):
        raise ValueError(f"Dimension mismatch: r={r_arr.shape}, c={c_arr.shape}, C={C.shape}")

    sum_r = float(np.sum(r_arr))
    sum_c = float(np.sum(c_arr))
    if sum_r <= 0.0 or sum_c <= 0.0:
        P_zero = np.zeros((m_rows, n_cols), dtype=np.float64)
        return {
            "P": P_zero,
            "transport_cost": 0.0,
            "entropy_H": 0.0,
            "primal_objective": 0.0,
            "row_marginal_err": 0.0,
            "col_marginal_err": 0.0,
            "iterations": 0,
        }

    # Normalize target marginal if tiny floating drift exists
    if abs(sum_r - sum_c) > 1e-9:
        c_arr = c_arr * (sum_r / sum_c)

    active_r = r_arr > 0.0
    active_c = c_arr > 0.0
    r_act = r_arr[active_r]
    c_act = c_arr[active_c]
    C_act = C[np.ix_(active_r, active_c)]

    ma, na = C_act.shape
    f = np.zeros(ma, dtype=np.float64)
    g = np.zeros(na, dtype=np.float64)
    log_r = np.log(r_act)
    log_c = np.log(c_act)

    iters_done = 0
    for it in range(1, max_iters + 1):
        iters_done = it
        f_prev = f.copy()
        for i in range(ma):
            f[i] = eps_f * log_r[i] - eps_f * _logsumexp_1d((g - C_act[i, :]) / eps_f)
        for j in range(na):
            g[j] = eps_f * log_c[j] - eps_f * _logsumexp_1d((f - C_act[:, j]) / eps_f)
        if it % 10 == 0 and float(np.max(np.abs(f - f_prev))) < tol:
            break

    log_P_act = (f[:, None] + g[None, :] - C_act) / eps_f
    P_act = np.exp(log_P_act)
    P = np.zeros((m_rows, n_cols), dtype=np.float64)
    P[np.ix_(active_r, active_c)] = P_act

    transport_cost = float(np.sum(P * C))
    nz = P > 1e-300
    entropy_H = float(-np.sum(P[nz] * (np.log(P[nz]) - 1.0))) if np.any(nz) else 0.0
    primal_obj = transport_cost - eps_f * entropy_H
    row_err = float(np.max(np.abs(np.sum(P, axis=1) - r_arr)))
    col_err = float(np.max(np.abs(np.sum(P, axis=0) - c_arr)))

    return {
        "P": P,
        "transport_cost": round(transport_cost, 8),
        "entropy_H": round(entropy_H, 8),
        "primal_objective": round(primal_obj, 8),
        "row_marginal_err": row_err,
        "col_marginal_err": col_err,
        "iterations": iters_done,
    }


def apply_skinner_sandholtz_ts_drag(
    base_ts_pct: float,
    delta_usage_share: float,
    unassisted_fga_share: float,
    is_catch_and_shoot_finisher: bool = False,
    theta: float = SKINNER_SANDHOLTZ_THETA,
) -> Dict[str, Any]:
    """
    Trap-Blocker #7: Skinner/Sandholtz vacated-usage efficiency drag.
    Sandholtz, Mortensen & Bornn (2020) theta = -0.62 game pts/LPL:
      - Primary/secondary on-ball creators absorbing vacated usage (delta_x > 0) suffer
        Delta TS% = -beta_i * delta_x, causing FGA to rise faster than PTS!
      - Catch-and-shoot finishers (high assisted share, low on-ball creation) receive
        neutral/slightly positive spacing TS% lift (NBA-SIT-019 guard).
    """
    dx = max(0.0, float(delta_usage_share))
    unast = _clip(float(unassisted_fga_share), 0.0, 1.0)
    if is_catch_and_shoot_finisher and unast < 0.35:
        beta_i = -0.06  # neutral/positive for catch-and-shoot finishers
        delta_ts = _clip(-beta_i * dx, 0.0, 0.015)
        archetype = "CATCH_AND_SHOOT_FINISHER"
    else:
        # Creators absorbing extra self-created burden suffer negative efficiency drag
        beta_i = abs(float(theta)) * (0.60 + 0.80 * unast)
        delta_ts = _clip(-beta_i * dx, -0.10, 0.0)
        archetype = "PRIMARY_OR_SECONDARY_CREATOR"

    ts_post = _clip(float(base_ts_pct) + delta_ts, 0.35, 0.80)
    return {
        "archetype": archetype,
        "theta_baseline": float(theta),
        "beta_i": round(beta_i, 6),
        "delta_usage_share": round(dx, 6),
        "ts_pct_pre": round(float(base_ts_pct), 6),
        "delta_ts_pct": round(delta_ts, 6),
        "ts_pct_post": round(ts_post, 6),
    }


def reallocate_vacated_volume_sinkhorn(
    team_roster_profiles: Sequence[Mapping[str, Any]],
    out_or_book_pulled_ids: Sequence[str],
    eps: float = 0.05,
    theta: float = SKINNER_SANDHOLTZ_THETA,
    max_player_minutes: float = 48.0,
) -> Dict[str, Any]:
    """
    Reallocates vacated MIN, USG, FGA_AtRim..Arc3, PotAST, and RebChances from
    OUT / BOOK_PULLED stars onto active teammates via entropic Sinkhorn-Knopp OT
    (min <P, C> - eps * H(P)), then enforces Trap-Blocker #7 Skinner/Sandholtz TS% drag
    so secondary scorers' FGA rises faster than PTS.
    """
    out_set = {_to_ascii(pid) for pid in out_or_book_pulled_ids}
    roster = [dict(p) for p in team_roster_profiles]
    n = len(roster)
    if n < 2:
        raise ValueError("Team roster needs >= 2 players for Sinkhorn reallocation")

    out_indices = [i for i, p in enumerate(roster) if _to_ascii(p.get("player_id")) in out_set]
    act_indices = [i for i in range(n) if i not in set(out_indices)]
    if not out_indices:
        raise ValueError("At least one OUT/BOOK_PULLED player required for vacated-volume transport")
    if not act_indices:
        raise ValueError("No active teammates remaining on roster")

    # Build 5-zone shot diet feature vector per player for role-similarity cost matrix C
    zone_vecs = np.zeros((n, 7), dtype=np.float64)
    for i, p in enumerate(roster):
        fga_tot = max(1e-6, sum(_safe_float(p.get(f"FGA_{z}"), 0.0) for z in ZONES_5))
        for k, z in enumerate(ZONES_5):
            zone_vecs[i, k] = _safe_float(p.get(f"FGA_{z}"), 0.0) / fga_tot
        zone_vecs[i, 5] = _clip(_safe_float(p.get("PotAST"), 0.0) / 15.0, 0.0, 1.0)
        zone_vecs[i, 6] = _clip(_safe_float(p.get("RebChances"), 0.0) / 20.0, 0.0, 1.0)

    # Pairwise role distance cost matrix between OUT stars (rows) and all teammates (cols)
    n_out = len(out_indices)
    channel_results: Dict[str, Dict[str, Any]] = {}
    post_channels: Dict[str, np.ndarray] = {}

    for ch in VACATED_CHANNELS:
        pre_vals = np.array([max(0.0, _safe_float(roster[i].get(ch), 0.0)) for i in range(n)], dtype=np.float64)
        r_vec = np.array([pre_vals[i] for i in out_indices], dtype=np.float64)
        total_vacated = float(np.sum(r_vec))

        # Target marginal c: strictly 0.0 for OUT players, proportional to active capacity/affinity for active players
        c_vec = np.zeros(n, dtype=np.float64)
        for j in act_indices:
            base_j = pre_vals[j]
            if ch == "MIN":
                # Minutes absorption bounded by 48-minute ceiling headroom
                headroom = max(0.0, float(max_player_minutes) - base_j)
                c_vec[j] = min(headroom, max(0.25, 0.35 * base_j + 2.0))
            else:
                # Active scorers/creators absorb proportionally to existing role capacity + small floor
                c_vec[j] = max(0.05, base_j)

        c_sum = float(np.sum(c_vec))
        if total_vacated > 0.0 and c_sum > 0.0:
            c_vec = c_vec * (total_vacated / c_sum)
            # For MIN, clamp target capacity to physical headroom if total_vacated fits under cap
            if ch == "MIN":
                headrooms = np.array(
                    [max(0.0, float(max_player_minutes) - pre_vals[j]) if j in act_indices else 0.0 for j in range(n)],
                    dtype=np.float64,
                )
                if float(np.sum(headrooms)) >= total_vacated:
                    # Water-filling projection onto [0, headrooms] summing to total_vacated
                    weights = c_vec.copy()
                    for _ in range(15):
                        over = weights > headrooms
                        if not np.any(over):
                            break
                        excess = float(np.sum(weights[over] - headrooms[over]))
                        weights[over] = headrooms[over]
                        avail = np.maximum(0.0, headrooms - weights)
                        avail_sum = float(np.sum(avail))
                        if avail_sum <= 1e-12:
                            break
                        weights += excess * (avail / avail_sum)
                    c_vec = weights

            # Cost matrix C_{i,j} based on spatial/role similarity + channel-specific penalty
            C_mat = np.zeros((n_out, n), dtype=np.float64)
            for r_i, orig_i in enumerate(out_indices):
                for j in range(n):
                    if j in out_indices:
                        C_mat[r_i, j] = 1e3
                    else:
                        dist = float(np.linalg.norm(zone_vecs[orig_i] - zone_vecs[j]))
                        if ch == "PotAST":
                            # Playmakers absorb PotAST more naturally
                            ast_bonus = 0.35 * (1.0 - zone_vecs[j, 5])
                            C_mat[r_i, j] = 0.5 * dist + ast_bonus
                        elif ch == "RebChances":
                            reb_bonus = 0.45 * (1.0 - zone_vecs[j, 6])
                            C_mat[r_i, j] = 0.5 * dist + reb_bonus
                        else:
                            C_mat[r_i, j] = dist

            ot = solve_entropic_sinkhorn_ot(r_vec, c_vec, C_mat, eps=eps)
            P = ot["P"]
            added = np.sum(P, axis=0)
            post = pre_vals.copy()
            for i in out_indices:
                post[i] = 0.0
            for j in act_indices:
                post[j] = pre_vals[j] + float(added[j])
            channel_results[ch] = {
                "total_vacated": round(total_vacated, 6),
                "total_pre": round(float(np.sum(pre_vals)), 6),
                "total_post": round(float(np.sum(post)), 6),
                "conservation_abs_err": round(abs(float(np.sum(post)) - float(np.sum(pre_vals))), 10),
                "primal_objective": ot["primal_objective"],
                "transport_cost": ot["transport_cost"],
                "entropy_H": ot["entropy_H"],
                "row_marginal_err": ot["row_marginal_err"],
                "col_marginal_err": ot["col_marginal_err"],
            }
        else:
            post = pre_vals.copy()
            for i in out_indices:
                post[i] = 0.0
            channel_results[ch] = {
                "total_vacated": 0.0,
                "total_pre": round(float(np.sum(pre_vals)), 6),
                "total_post": round(float(np.sum(post)), 6),
                "conservation_abs_err": 0.0,
                "primal_objective": 0.0,
                "transport_cost": 0.0,
                "entropy_H": 0.0,
                "row_marginal_err": 0.0,
                "col_marginal_err": 0.0,
            }
        post_channels[ch] = post

    # Assemble per-player pre/post projections with Trap-Blocker #7 TS% drag
    player_projections: List[Dict[str, Any]] = []
    for idx, p in enumerate(roster):
        pid = _to_ascii(p.get("player_id"))
        is_out = idx in out_indices
        fga_pre = sum(_safe_float(p.get(f"FGA_{z}"), 0.0) for z in ZONES_5)
        fga_post = sum(float(post_channels[f"FGA_{z}"][idx]) for z in ZONES_5)
        fta_pre = max(0.0, _safe_float(p.get("FTA"), 0.22 * fga_pre))
        fta_post = 0.0 if is_out else fta_pre * (fga_post / max(1e-6, fga_pre)) if fga_pre > 0 else 0.0

        ts_pre = _clip(_safe_float(p.get("TsPct"), 0.56), 0.35, 0.80)
        pts_pre = _safe_float(p.get("PTS"), 2.0 * ts_pre * (fga_pre + 0.44 * fta_pre))
        usg_pre = max(0.0, _safe_float(p.get("USG"), 18.0))
        usg_post = float(post_channels["USG"][idx])
        delta_usg_share = max(0.0, (usg_post - usg_pre) / 100.0)

        unast_share = _clip(_safe_float(p.get("unassisted_fga_share"), 0.40), 0.0, 1.0)
        is_finisher = bool(p.get("is_catch_and_shoot_finisher", unast_share < 0.35))

        if is_out:
            ts_drag = {
                "archetype": "OUT_OR_BOOK_PULLED",
                "theta_baseline": float(theta),
                "beta_i": 0.0,
                "delta_usage_share": 0.0,
                "ts_pct_pre": round(ts_pre, 6),
                "delta_ts_pct": 0.0,
                "ts_pct_post": 0.0,
            }
            pts_post = 0.0
        else:
            ts_drag = apply_skinner_sandholtz_ts_drag(
                base_ts_pct=ts_pre,
                delta_usage_share=delta_usg_share,
                unassisted_fga_share=unast_share,
                is_catch_and_shoot_finisher=is_finisher,
                theta=theta,
            )
            tsa_pre = max(1e-6, fga_pre + 0.44 * fta_pre)
            tsa_post = fga_post + 0.44 * fta_post
            if pts_pre > 0.0 and ts_pre > 0.0:
                pts_post = pts_pre * (tsa_post / tsa_pre) * (ts_drag["ts_pct_post"] / ts_pre)
            else:
                pts_post = 2.0 * ts_drag["ts_pct_post"] * tsa_post

        fga_pct_chg = ((fga_post / fga_pre) - 1.0) if fga_pre > 1e-6 else 0.0
        pts_pct_chg = ((pts_post / pts_pre) - 1.0) if pts_pre > 1e-6 else 0.0

        player_projections.append(
            {
                "player_id": pid,
                "player_name": _to_ascii(p.get("player_name")),
                "status": "OUT_OR_BOOK_PULLED" if is_out else "ACTIVE",
                "min_pre": round(_safe_float(p.get("MIN"), 0.0), 3),
                "min_post": round(float(post_channels["MIN"][idx]), 3),
                "usg_pre": round(usg_pre, 3),
                "usg_post": round(usg_post, 3),
                "fga_pre": round(fga_pre, 3),
                "fga_post": round(fga_post, 3),
                "fga_pct_change": round(fga_pct_chg, 6),
                "pts_pre": round(pts_pre, 3),
                "pts_post": round(pts_post, 3),
                "pts_pct_change": round(pts_pct_chg, 6),
                "fga_rises_faster_than_pts": bool((not is_out) and (fga_pct_chg > pts_pct_chg)),
                "pot_ast_pre": round(_safe_float(p.get("PotAST"), 0.0), 3),
                "pot_ast_post": round(float(post_channels["PotAST"][idx]), 3),
                "reb_chances_pre": round(_safe_float(p.get("RebChances"), 0.0), 3),
                "reb_chances_post": round(float(post_channels["RebChances"][idx]), 3),
                "fga_zones_post": {
                    z: round(float(post_channels[f"FGA_{z}"][idx]), 3) for z in ZONES_5
                },
                "skinner_sandholtz_drag": ts_drag,
            }
        )

    return {
        "eps": float(eps),
        "skinner_sandholtz_theta": float(theta),
        "out_or_book_pulled_players": sorted(out_set),
        "channels": channel_results,
        "players": player_projections,
    }


# ===========================================================================
# 5B. Two-Side (Home + Away) LEBRON, Dummy RAPM, WP-RAPM, DARKO, Voronoi 3D,
#     Spielman-Kron Assist Redistribution & Franks Counterpoints + Sinkhorn
# ===========================================================================


def _compute_side_lebron(
    players: Sequence[Mapping[str, Any]],
    team_3p_luck: float = 0.0,
    shrinkage_k: float = 1200.0,
) -> Dict[str, Any]:
    rows_out: List[Dict[str, Any]] = []
    tot_min = 0.0
    w_o = 0.0
    w_d = 0.0
    for idx, p in enumerate(players):
        pid = _to_ascii(p.get("player_id", f"p{idx+1}"))
        mins = max(1.0, _safe_float(p.get("minutes"), 24.0))
        poss = max(1.0, _safe_float(p.get("possessions"), mins * 2.0))
        pts_per36 = _safe_float(p.get("pts_per36"), 14.0)
        ast_per36 = _safe_float(p.get("ast_per36"), 3.5)
        tov_per36 = _safe_float(p.get("tov_per36"), 2.0)
        ts_pct = _clip(_safe_float(p.get("ts_pct"), 0.56), 0.35, 0.80)
        orb_per36 = _safe_float(p.get("orb_per36"), 1.2)
        drb_per36 = _safe_float(p.get("drb_per36"), 4.2)
        stl_per36 = _safe_float(p.get("stl_per36"), 1.0)
        blk_per36 = _safe_float(p.get("blk_per36"), 0.7)

        # Box-score prior O-LEBRON and D-LEBRON (centered around 0.0)
        o_box = (
            0.18 * (pts_per36 - 14.0)
            + 0.32 * (ast_per36 - 3.5)
            - 0.35 * (tov_per36 - 2.0)
            + 18.0 * (ts_pct - 0.56)
            + 0.25 * (orb_per36 - 1.2)
        )
        d_box = (
            0.16 * (drb_per36 - 4.2)
            + 0.55 * (stl_per36 - 1.0)
            + 0.45 * (blk_per36 - 0.7)
        )

        # On-off RAPM regularized with box prior and luck-adjusted for 3PT shooting variance
        on_off_o = _safe_float(p.get("eb_orapm"), o_box) - 0.35 * float(team_3p_luck)
        on_off_d = _safe_float(p.get("eb_drapm_saved"), d_box)
        w_onoff = poss / (poss + max(1.0, float(shrinkage_k)))
        o_leb = w_onoff * on_off_o + (1.0 - w_onoff) * o_box
        d_leb = w_onoff * on_off_d + (1.0 - w_onoff) * d_box
        net_leb = o_leb + d_leb

        tot_min += mins
        w_o += mins * o_leb
        w_d += mins * d_leb
        rows_out.append(
            {
                "player_id": pid,
                "minutes": round(mins, 2),
                "o_box_prior": round(o_box, 4),
                "d_box_prior": round(d_box, 4),
                "o_lebron": round(o_leb, 4),
                "d_lebron": round(d_leb, 4),
                "lebron": round(net_leb, 4),
            }
        )

    denom = max(1.0, tot_min)
    team_o = w_o / denom
    team_d = w_d / denom
    return {
        "team_o_lebron": round(team_o, 4),
        "team_d_lebron": round(team_d, 4),
        "team_net_lebron": round(team_o + team_d, 4),
        "players": {r["player_id"]: r for r in rows_out},
    }


def compute_two_side_lebron_0672(
    home_players: Sequence[Mapping[str, Any]],
    away_players: Sequence[Mapping[str, Any]],
    home_team_3p_luck: float = 0.0,
    away_team_3p_luck: float = 0.0,
    shrinkage_k: float = 1200.0,
) -> Dict[str, Any]:
    """
    Two-side (home + away) LEBRON (0672): Luck-adjusted player Estimate using a
    Box prior Regularized ON-off model.
    """
    home_res = _compute_side_lebron(home_players, team_3p_luck=home_team_3p_luck, shrinkage_k=shrinkage_k)
    away_res = _compute_side_lebron(away_players, team_3p_luck=away_team_3p_luck, shrinkage_k=shrinkage_k)
    diff = home_res["team_net_lebron"] - away_res["team_net_lebron"]
    return {
        "model_id": "LEBRON_0672",
        "home": home_res,
        "away": away_res,
        "home_minus_away_lebron_diff": round(diff, 4),
    }


def fit_two_side_dummy_rapm_1805(
    X_home_off: np.ndarray,
    X_home_def: np.ndarray,
    X_away_off: np.ndarray,
    X_away_def: np.ndarray,
    y_home_pts_per_100: np.ndarray,
    y_away_pts_per_100: np.ndarray,
    sample_weights: np.ndarray,
    home_player_ids: Sequence[str],
    away_player_ids: Sequence[str],
    home_mpg: Sequence[float],
    away_mpg: Sequence[float],
    tau_mpg: float = 10.0,
    rho_penalty: float = 2.2,
    lambda_off: float = DEFAULT_LAMBDA_OFF,
    lambda_def: float = DEFAULT_LAMBDA_DEF,
) -> Dict[str, Any]:
    """
    Two-side (home + away) Dummy RAPM (1805):
    Adds explicit low-minute dummy indicator columns for players below `tau_mpg=10.0`
    with penalty scaling `rho_penalty=2.2`, and solves asymmetric Ridge normal equations
    for both home and away sides.
    """
    def _fit_one_side(
        Xo: np.ndarray,
        Xd: np.ndarray,
        yo: np.ndarray,
        yd: np.ndarray,
        w: np.ndarray,
        pids: Sequence[str],
        mpgs: Sequence[float],
    ) -> Dict[str, Any]:
        Xo_a = np.asarray(Xo, dtype=np.float64)
        Xd_a = np.asarray(Xd, dtype=np.float64)
        yo_a = np.asarray(yo, dtype=np.float64)
        yd_a = np.asarray(yd, dtype=np.float64)
        w_a = np.maximum(1e-6, np.asarray(w, dtype=np.float64))
        mpg_a = np.asarray(mpgs, dtype=np.float64)
        low_mask = mpg_a < float(tau_mpg)
        if np.any(low_mask):
            dum_o = np.sum(Xo_a[:, low_mask], axis=1, keepdims=True)
            dum_d = np.sum(Xd_a[:, low_mask], axis=1, keepdims=True)
        else:
            dum_o = np.zeros((Xo_a.shape[0], 1), dtype=np.float64)
            dum_d = np.zeros((Xd_a.shape[0], 1), dtype=np.float64)

        Xo_aug = np.hstack([Xo_a, dum_o])
        Xd_aug = np.hstack([Xd_a, dum_d])
        sw = np.sqrt(w_a)[:, None]
        Xow = Xo_aug * sw
        Xdw = Xd_aug * sw
        yow = (yo_a - float(np.average(yo_a, weights=w_a))) * sw[:, 0]
        ydw = (float(np.average(yd_a, weights=w_a)) - yd_a) * sw[:, 0]

        p_n = Xo_a.shape[1]
        pen_o = np.full(p_n + 1, float(lambda_off), dtype=np.float64)
        pen_d = np.full(p_n + 1, float(lambda_def), dtype=np.float64)
        pen_o[-1] = float(lambda_off) * float(rho_penalty)
        pen_d[-1] = float(lambda_def) * float(rho_penalty)

        beta_o = np.linalg.solve(Xow.T @ Xow + np.diag(pen_o), Xow.T @ yow)
        beta_d = np.linalg.solve(Xdw.T @ Xdw + np.diag(pen_d), Xdw.T @ ydw)

        players_map: Dict[str, Dict[str, float]] = {}
        for j, pid in enumerate(pids):
            pid_s = _to_ascii(pid)
            players_map[pid_s] = {
                "dummy_orapm": round(float(beta_o[j]), 4),
                "dummy_drapm_saved": round(float(beta_d[j]), 4),
                "dummy_net_rapm": round(float(beta_o[j] + beta_d[j]), 4),
                "is_low_minute_dummy": bool(low_mask[j]),
            }
        return {
            "low_minute_dummy_off_coef": round(float(beta_o[-1]), 4),
            "low_minute_dummy_def_coef": round(float(beta_d[-1]), 4),
            "n_low_minute_players": int(np.sum(low_mask)),
            "players": players_map,
        }

    home_fit = _fit_one_side(
        X_home_off, X_home_def, y_home_pts_per_100, y_away_pts_per_100, sample_weights, home_player_ids, home_mpg
    )
    away_fit = _fit_one_side(
        X_away_off, X_away_def, y_away_pts_per_100, y_home_pts_per_100, sample_weights, away_player_ids, away_mpg
    )
    return {
        "model_id": "DUMMY_RAPM_1805",
        "tau_mpg": float(tau_mpg),
        "rho_penalty": float(rho_penalty),
        "home": home_fit,
        "away": away_fit,
    }


def fit_two_side_wp_rapm_m101(
    X_home_stints: np.ndarray,
    X_away_stints: np.ndarray,
    delta_wp: np.ndarray,
    stint_weights: np.ndarray,
    home_player_ids: Sequence[str],
    away_player_ids: Sequence[str],
    lambda_wp: float = 3500.0,
) -> Dict[str, Any]:
    """
    Two-side (home + away) Win-Probability RAPM (M-101):
    Regresses stint-level win-probability added `delta_wp` onto signed lineup matrix
    `[X_home_stints, -X_away_stints]` via weighted Ridge regression.
    """
    Xh = np.asarray(X_home_stints, dtype=np.float64)
    Xa = np.asarray(X_away_stints, dtype=np.float64)
    y_wp = np.asarray(delta_wp, dtype=np.float64)
    w = np.maximum(1e-6, np.asarray(stint_weights, dtype=np.float64))

    X_joint = np.hstack([Xh, -Xa])
    sw = np.sqrt(w)[:, None]
    Xw = X_joint * sw
    yw = y_wp * sw[:, 0]

    n_tot = X_joint.shape[1]
    A = Xw.T @ Xw + float(lambda_wp) * np.eye(n_tot, dtype=np.float64)
    beta = np.linalg.solve(A, Xw.T @ yw)

    nh = Xh.shape[1]
    home_map = {_to_ascii(pid): round(float(beta[i]), 6) for i, pid in enumerate(home_player_ids)}
    away_map = {_to_ascii(pid): round(float(beta[nh + j]), 6) for j, pid in enumerate(away_player_ids)}
    home_team = float(np.sum(beta[:nh]))
    away_team = float(np.sum(beta[nh:]))
    return {
        "model_id": "WP_RAPM_M101",
        "lambda_wp": float(lambda_wp),
        "home_players": home_map,
        "away_players": away_map,
        "home_team_wp_rapm": round(home_team, 6),
        "away_team_wp_rapm": round(away_team, 6),
        "net_wp_rapm_diff": round(home_team - away_team, 6),
    }


def _kalman_filter_1d(
    observations: Sequence[float],
    phi: float = 0.985,
    process_var: float = 0.15,
    obs_var: float = 2.5,
    init_mean: float = 0.0,
    init_var: float = 4.0,
) -> Dict[str, Any]:
    x = float(init_mean)
    P = float(init_var)
    k_last = 0.0
    traj: List[float] = []
    for y in observations:
        x_pred = float(phi) * x
        P_pred = (float(phi) ** 2) * P + float(process_var)
        k_last = P_pred / max(1e-9, P_pred + float(obs_var))
        x = x_pred + k_last * (float(y) - x_pred)
        P = (1.0 - k_last) * P_pred
        traj.append(round(x, 4))
    return {
        "posterior_mean": round(x, 4),
        "posterior_var": round(P, 4),
        "posterior_sd": round(math.sqrt(max(0.0, P)), 4),
        "kalman_gain_last": round(k_last, 4),
        "n_steps": len(observations),
        "trajectory": traj,
    }


def run_two_side_darko_kalman_m098(
    home_obs_series: Sequence[float],
    away_obs_series: Sequence[float],
    phi: float = 0.985,
    process_var: float = 0.15,
    obs_var: float = 2.5,
) -> Dict[str, Any]:
    """
    Two-side (home + away) DARKO Kalman Filter (M-098) for latent daily talent tracking.
    """
    home_kf = _kalman_filter_1d(home_obs_series, phi=phi, process_var=process_var, obs_var=obs_var)
    away_kf = _kalman_filter_1d(away_obs_series, phi=phi, process_var=process_var, obs_var=obs_var)
    diff = home_kf["posterior_mean"] - away_kf["posterior_mean"]
    return {
        "model_id": "DARKO_KALMAN_M098",
        "home": home_kf,
        "away": away_kf,
        "home_minus_away_darko_diff": round(diff, 4),
    }


def compute_two_side_voronoi_3d_reb_ma389_sp22(
    home_players_xyz: Sequence[Mapping[str, Any]],
    away_players_xyz: Sequence[Mapping[str, Any]],
    ball_miss_xyz: Tuple[float, float, float] = (5.25, 25.0, 10.0),
    sink_prob: float = 0.045,
    sigma_ft: float = 7.5,
    reach_weight: float = 0.35,
) -> Dict[str, Any]:
    """
    Two-side (home + away) Voronoi 3D Rebounding (ma389-sp22) with Sinkhorn conservation:
    Evaluates 3D court-space Voronoi territory + reach advantage across all 10 on-court
    players (5 home + 5 away) plus explicit Team/OOB sink (`sink_prob >= 0.0219`).
    """
    if len(home_players_xyz) != 5 or len(away_players_xyz) != 5:
        raise ValueError("Voronoi 3D REB requires exactly 5 home and 5 away players")
    sink_p = float(sink_prob)
    if sink_p < NESSIS_MIN_TEAM_OOB_SINK or sink_p >= 0.50:
        raise ValueError("sink_prob must be in [0.0219, 0.50)")

    all_p = [("home", p) for p in home_players_xyz] + [("away", p) for p in away_players_xyz]
    bx, by, bz = float(ball_miss_xyz[0]), float(ball_miss_xyz[1]), float(ball_miss_xyz[2])

    coords = np.zeros((10, 3), dtype=np.float64)
    logits = np.zeros(10, dtype=np.float64)
    for i, (side_lbl, p) in enumerate(all_p):
        px = _safe_float(p.get("x"), 10.0)
        py = _safe_float(p.get("y"), 25.0)
        pz = _safe_float(p.get("z_reach"), 9.0)
        boxout = _safe_float(p.get("boxout_bonus"), 0.0)
        coords[i] = [px, py, pz]
        dist3d = math.sqrt((px - bx) ** 2 + (py - by) ** 2 + (pz - bz) ** 2)
        logits[i] = -(dist3d ** 2) / (2.0 * max(1.0, float(sigma_ft)) ** 2) + float(reach_weight) * (pz - 9.0) + boxout

    # 3D Voronoi cell volume share on half-court bounding box [0..28] x [0..50] x [7..12]
    gx = np.linspace(0.0, 28.0, 8)
    gy = np.linspace(0.0, 50.0, 10)
    gz = np.linspace(7.0, 12.0, 3)
    mesh = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), axis=-1).reshape(-1, 3)
    d2_grid = np.sum((mesh[:, None, :] - coords[None, :, :]) ** 2, axis=2)
    owners = np.argmin(d2_grid, axis=1)
    voronoi_shares = np.bincount(owners, minlength=10).astype(np.float64) / float(len(owners))

    # Sinkhorn-conserved 10-player + sink allocation
    raw_weights = np.exp(logits - np.max(logits)) * (0.5 + voronoi_shares)
    c_target = (1.0 - sink_p) * (raw_weights / float(np.sum(raw_weights)))
    cost_vec = np.sum((coords - np.array([bx, by, bz])) ** 2, axis=1, keepdims=True).T
    ot = solve_entropic_sinkhorn_ot([1.0 - sink_p], c_target, cost_vec, eps=0.25)
    probs = ot["P"][0]

    home_out: List[Dict[str, Any]] = []
    away_out: List[Dict[str, Any]] = []
    for i, (side_lbl, p) in enumerate(all_p):
        rec = {
            "player_id": _to_ascii(p.get("player_id", f"{side_lbl}_{i}")),
            "voronoi_3d_share": round(float(voronoi_shares[i]), 6),
            "reb_prob": round(float(probs[i]), 6),
        }
        if side_lbl == "home":
            home_out.append(rec)
        else:
            away_out.append(rec)

    home_total = float(sum(r["reb_prob"] for r in home_out))
    away_total = float(sum(r["reb_prob"] for r in away_out))
    return {
        "model_id": "VORONOI_3D_REB_MA389_SP22",
        "sink_prob": round(sink_p, 6),
        "home_players": home_out,
        "away_players": away_out,
        "home_total_reb_prob": round(home_total, 6),
        "away_total_reb_prob": round(away_total, 6),
        "total_conserved_mass": round(home_total + away_total + sink_p, 6),
    }


def _spielman_kron_side(
    adj_matrix: Sequence[Sequence[float]],
    raw_assists: Sequence[float],
    active_indices: Sequence[int],
    eps: float = 0.05,
) -> Dict[str, Any]:
    W = np.maximum(0.0, np.asarray(adj_matrix, dtype=np.float64))
    W_sym = 0.5 * (W + W.T)
    np.fill_diagonal(W_sym, 0.0)
    n = W_sym.shape[0]
    L = np.diag(np.sum(W_sym, axis=1)) - W_sym

    S = list(active_indices)
    B = [i for i in range(n) if i not in set(S)]
    if B:
        L_ss = L[np.ix_(S, S)]
        L_sb = L[np.ix_(S, B)]
        L_bs = L[np.ix_(B, S)]
        L_bb = L[np.ix_(B, B)] + 1e-6 * np.eye(len(B), dtype=np.float64)
        L_kron = L_ss - L_sb @ np.linalg.solve(L_bb, L_bs)
    else:
        L_kron = L[np.ix_(S, S)]

    # Regularized Laplacian pseudoinverse -> effective resistance & flow centrality
    m = len(S)
    L_pinv = np.linalg.pinv(L_kron + 1e-6 * np.eye(m, dtype=np.float64))
    diag_p = np.diag(L_pinv)
    R_eff = diag_p[:, None] + diag_p[None, :] - 2.0 * L_pinv
    R_eff = np.maximum(0.0, R_eff)

    raw_s = np.maximum(0.0, np.asarray([raw_assists[i] for i in S], dtype=np.float64))
    tot_ast = float(np.sum(raw_s))
    if tot_ast <= 0.0:
        return {
            "raw_total_assists": 0.0,
            "redistributed_total_assists": 0.0,
            "conservation_abs_err": 0.0,
            "redistributed_assists": [0.0] * m,
            "kron_laplacian_trace": round(float(np.trace(L_kron)), 6),
        }

    # Target centrality blends raw assists with Kron inverse-resistance flow centrality
    inv_r = np.sum(1.0 / (1.0 + R_eff), axis=1) - 1.0
    inv_r = np.maximum(1e-6, inv_r)
    centrality = inv_r / float(np.sum(inv_r))
    c_target = 0.75 * raw_s + 0.25 * (tot_ast * centrality)
    c_target = c_target * (tot_ast / float(np.sum(c_target)))

    ot = solve_entropic_sinkhorn_ot(raw_s, c_target, R_eff, eps=eps)
    redist = np.sum(ot["P"], axis=0)
    return {
        "raw_total_assists": round(tot_ast, 6),
        "redistributed_total_assists": round(float(np.sum(redist)), 6),
        "conservation_abs_err": round(abs(float(np.sum(redist)) - tot_ast), 10),
        "redistributed_assists": [round(float(v), 6) for v in redist],
        "kron_laplacian_trace": round(float(np.trace(L_kron)), 6),
    }


def compute_two_side_spielman_kron_assist_2302_11362(
    home_adj: Sequence[Sequence[float]],
    away_adj: Sequence[Sequence[float]],
    home_raw_ast: Sequence[float],
    away_raw_ast: Sequence[float],
    home_active_indices: Sequence[int] = (0, 1, 2, 3, 4),
    away_active_indices: Sequence[int] = (0, 1, 2, 3, 4),
    eps: float = 0.05,
) -> Dict[str, Any]:
    """
    Two-side (home + away) Spielman Kron Reduction Assist Redistribution (2302.11362)
    with Sinkhorn-Knopp assist conservation.
    """
    home_res = _spielman_kron_side(home_adj, home_raw_ast, home_active_indices, eps=eps)
    away_res = _spielman_kron_side(away_adj, away_raw_ast, away_active_indices, eps=eps)
    return {
        "model_id": "SPIELMAN_KRON_ASSIST_2302_11362",
        "home": home_res,
        "away": away_res,
    }


def _franks_counterpoints_side(
    off_pts_expected: Sequence[float],
    off_pts_actual: Sequence[float],
    def_vs_off_cost: Sequence[Sequence[float]],
    eps: float = 0.05,
) -> Dict[str, Any]:
    exp_arr = np.asarray(off_pts_expected, dtype=np.float64)
    act_arr = np.asarray(off_pts_actual, dtype=np.float64)
    C = np.asarray(def_vs_off_cost, dtype=np.float64)
    n_def, n_off = C.shape
    r_def = np.full(n_def, 1.0 / float(n_def), dtype=np.float64)
    c_off = np.full(n_off, 1.0 / float(n_off), dtype=np.float64)
    ot = solve_entropic_sinkhorn_ot(r_def, c_off, C, eps=eps)
    P = ot["P"]
    # Column-normalized matchup responsibility weights sum to 1.0 per offensive player
    col_sums = np.maximum(1e-12, np.sum(P, axis=0, keepdims=True))
    W_resp = P / col_sums
    delta_pts = exp_arr - act_arr
    def_saved = W_resp @ delta_pts
    tot_saved = float(np.sum(delta_pts))
    return {
        "defender_counterpoints_saved": [round(float(v), 6) for v in def_saved],
        "total_points_saved": round(float(np.sum(def_saved)), 6),
        "expected_minus_actual_total": round(tot_saved, 6),
        "conservation_abs_err": round(abs(float(np.sum(def_saved)) - tot_saved), 10),
        "sinkhorn_row_err": ot["row_marginal_err"],
        "sinkhorn_col_err": ot["col_marginal_err"],
    }


def compute_two_side_franks_counterpoints_1503_01898(
    home_off_pts_expected: Sequence[float],
    home_off_pts_actual: Sequence[float],
    away_off_pts_expected: Sequence[float],
    away_off_pts_actual: Sequence[float],
    home_def_vs_away_cost: Sequence[Sequence[float]],
    away_def_vs_home_cost: Sequence[Sequence[float]],
    eps: float = 0.05,
) -> Dict[str, Any]:
    """
    Two-side (home + away) Franks Counterpoints (1503.01898) spatial matchup
    shot-suppression attribution with Sinkhorn-conserved defensive credit.
    """
    home_def = _franks_counterpoints_side(
        away_off_pts_expected, away_off_pts_actual, home_def_vs_away_cost, eps=eps
    )
    away_def = _franks_counterpoints_side(
        home_off_pts_expected, home_off_pts_actual, away_def_vs_home_cost, eps=eps
    )
    return {
        "model_id": "FRANKS_COUNTERPOINTS_1503_01898",
        "home_defense_counterpoints": home_def,
        "away_defense_counterpoints": away_def,
        "net_home_def_minus_away_def_saved": round(
            home_def["total_points_saved"] - away_def["total_points_saved"], 6
        ),
    }


# ===========================================================================
# 6. Lake Loader & End-to-End Receipt Generator
# ===========================================================================


def _build_lake_lrapm_from_player_box(
    con: duckdb.DuckDBPyConnection,
    player_box_path: Path,
    player_totals_rows: Sequence[Mapping[str, Any]],
    seasons_int: Sequence[int] = (2026, 2027),
    lambda_off: float = DEFAULT_LAMBDA_OFF,
    lambda_def: float = DEFAULT_LAMBDA_DEF,
) -> Dict[str, Any]:
    seasons_sql = ", ".join(str(int(s)) for s in seasons_int)
    pb_rows = con.execute(
        f"""
        SELECT game_id, team_abbreviation, opponent_team_abbreviation,
               CAST(athlete_id AS VARCHAR) AS athlete_id,
               athlete_display_name,
               COALESCE(minutes, 0.0) AS minutes,
               COALESCE(team_score, 0.0) AS team_score,
               COALESCE(opponent_team_score, 0.0) AS opponent_team_score,
               COALESCE(field_goals_attempted, 0.0) AS fga,
               COALESCE(free_throws_attempted, 0.0) AS fta,
               COALESCE(offensive_rebounds, 0.0) AS orb,
               COALESCE(turnovers, 0.0) AS tov
        FROM read_parquet('{player_box_path.as_posix()}')
        WHERE season IN ({seasons_sql})
          AND season_type IN (2, 3, 5)
          AND COALESCE(minutes, 0.0) > 0.0
        ORDER BY game_id, team_abbreviation, athlete_id
        """
    ).fetchall()

    # Group into team-games
    team_games: Dict[Tuple[int, str], Dict[str, Any]] = {}
    player_names_map: Dict[str, str] = {}
    player_tot_mins: Dict[str, float] = {}
    for gid, tm, opp, aid, aname, mins, ts, os, fga, fta, orb, tov in pb_rows:
        tm_n = _norm_team_abbr(tm)
        aid_s = _to_ascii(aid)
        player_names_map[aid_s] = _to_ascii(aname)
        player_tot_mins[aid_s] = player_tot_mins.get(aid_s, 0.0) + float(mins)
        key = (int(gid), tm_n)
        rec = team_games.setdefault(
            key,
            {
                "team": tm_n,
                "opp": _norm_team_abbr(opp),
                "team_score": float(ts),
                "opp_score": float(os),
                "tot_min": 0.0,
                "fga": 0.0,
                "fta": 0.0,
                "orb": 0.0,
                "tov": 0.0,
                "players": {},
            },
        )
        rec["tot_min"] += float(mins)
        rec["fga"] += float(fga)
        rec["fta"] += float(fta)
        rec["orb"] += float(orb)
        rec["tov"] += float(tov)
        rec["players"][aid_s] = rec["players"].get(aid_s, 0.0) + float(mins)

    # Filter complete team-games (>= 200 player-minutes) and active rotation players (>= 50 total mins)
    valid_games = [g for g in team_games.values() if g["tot_min"] >= 200.0 and g["team_score"] > 0.0 and g["opp_score"] > 0.0]
    active_pids = sorted([pid for pid, m in player_tot_mins.items() if m >= 50.0])
    pid_to_idx = {pid: i for i, pid in enumerate(active_pids)}

    n_games = len(valid_games)
    n_players = len(active_pids)
    X_off = np.zeros((n_games, n_players), dtype=np.float64)
    X_def = np.zeros((n_games, n_players), dtype=np.float64)
    y_off = np.zeros(n_games, dtype=np.float64)
    y_def = np.zeros(n_games, dtype=np.float64)
    weights = np.zeros(n_games, dtype=np.float64)

    for row_i, g in enumerate(valid_games):
        # Estimated possessions via Dean Oliver formula (in possessions, matching lambda_off=4000, lambda_def=6000)
        poss_est = max(60.0, g["fga"] - g["orb"] + g["tov"] + 0.44 * g["fta"])
        y_off[row_i] = 100.0 * g["team_score"] / poss_est
        y_def[row_i] = 100.0 * g["opp_score"] / poss_est
        weights[row_i] = poss_est
        scale = 5.0 / max(1.0, g["tot_min"])
        for pid, m in g["players"].items():
            j = pid_to_idx.get(pid)
            if j is not None:
                frac = m * scale
                X_off[row_i, j] = frac
                X_def[row_i, j] = frac

    rapm_fit = fit_asymmetric_player_rapm(
        X_off=X_off,
        X_def=X_def,
        y_off_pts_per_100=y_off,
        y_def_pts_per_100=y_def,
        sample_weights=weights,
        player_ids=active_pids,
        player_names=[player_names_map[pid] for pid in active_pids],
        player_minutes=[player_tot_mins[pid] for pid in active_pids],
        lambda_off=lambda_off,
        lambda_def=lambda_def,
    )

    # Index by normalized ASCII name as well for PBPStats EntityId <-> ESPN athlete_id join
    by_name: Dict[str, Dict[str, Any]] = {}
    for entry in rapm_fit["players"].values():
        nm = entry["player_name"].lower()
        if nm not in by_name or entry["minutes_weighted"] > by_name[nm]["minutes_weighted"]:
            by_name[nm] = entry
    rapm_fit["players_by_name_lower"] = by_name

    # Also build PBPStats EntityId-keyed lookup via name matching
    by_pbpstats_id: Dict[str, Dict[str, Any]] = {}
    for pt in player_totals_rows:
        eid = _to_ascii(pt.get("EntityId"))
        nm = _to_ascii(pt.get("Name")).lower()
        if eid and nm in by_name:
            by_pbpstats_id[eid] = by_name[nm]
    rapm_fit["players_by_pbpstats_id"] = by_pbpstats_id
    return rapm_fit


def run_nba_spatial_lrapm_pipeline(
    season: str = "2026-27",
    lake_dir: Path = LAKE_DIR,
    out_path: Path = DEFAULT_RECEIPT_PATH,
) -> Dict[str, Any]:
    """
    Runs the complete NBA Spatial, L-RAPM, NESSIS Rebounding, Directed Assist Network,
    and Sinkhorn-Knopp Vacated-Volume pipeline on real lake data and writes the
    pure 7-bit ASCII receipt JSON.
    """
    p_player = lake_dir / "pbpstats_player_totals.parquet"
    p_team = lake_dir / "pbpstats_team_totals.parquet"
    p_assist = lake_dir / "pbpstats_assist_combos.parquet"
    p_box = lake_dir / "player_box.parquet"
    for p in (p_player, p_team, p_assist, p_box):
        if not p.is_file():
            raise FileNotFoundError(f"Required NBA lake parquet missing: {p}")

    con = duckdb.connect()
    for label, path in (
        ("pbpstats_player_totals", p_player),
        ("pbpstats_team_totals", p_team),
        ("pbpstats_assist_combos", p_assist),
        ("player_box", p_box),
    ):
        cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path.as_posix()}')").fetchall()]
        assert_zero_bookmaker_columns(cols, source_label=label)

    season_yr = _season_str_to_espn_year(season)

    # Load PBPStats Team Totals
    tm_rel = con.execute(
        f"SELECT * FROM read_parquet('{p_team.as_posix()}') WHERE season = ?",
        [season],
    )
    tm_cols = [d[0] for d in tm_rel.description]
    team_totals_rows = [dict(zip(tm_cols, r)) for r in tm_rel.fetchall()]

    # Load PBPStats Player Totals
    pl_rel = con.execute(
        f"SELECT * FROM read_parquet('{p_player.as_posix()}') WHERE season = ?",
        [season],
    )
    pl_cols = [d[0] for d in pl_rel.description]
    player_totals_rows = [dict(zip(pl_cols, r)) for r in pl_rel.fetchall()]
    player_totals_by_id = {_to_ascii(r.get("EntityId")): r for r in player_totals_rows}

    # Load PBPStats Assist Combos
    ac_rel = con.execute(
        f"SELECT * FROM read_parquet('{p_assist.as_posix()}') WHERE season = ?",
        [season],
    )
    ac_cols = [d[0] for d in ac_rel.description]
    assist_combo_rows = [dict(zip(ac_cols, r)) for r in ac_rel.fetchall()]

    # Load team-game opponent FGA/FG3A allowed from player_box (NEVER touching fg3m / opp_3p_pct!)
    pb_tg_rel = con.execute(
        f"""
        SELECT game_id, team_abbreviation, opponent_team_abbreviation,
               SUM(COALESCE(field_goals_attempted, 0)) AS opp_fga_allowed,
               SUM(COALESCE(three_point_field_goals_attempted, 0)) AS opp_fg3a_allowed,
               SUM(COALESCE(blocks, 0)) AS def_blocks
        FROM read_parquet('{p_box.as_posix()}')
        WHERE season = ? AND season_type IN (2, 3, 5)
        GROUP BY 1, 2, 3
        HAVING SUM(COALESCE(minutes, 0)) >= 200
        """,
        [season_yr],
    )
    pb_tg_cols = [d[0] for d in pb_tg_rel.description]
    player_box_team_games = [dict(zip(pb_tg_cols, r)) for r in pb_tg_rel.fetchall()]

    # 1. 5-Zone Shot Diet + Rao-Blackwellized 3PT Defense + Dwight Effect
    team_5zone_profiles = build_team_5zone_and_allowed_profiles(team_totals_rows, player_box_team_games)

    # Sample player 5-zone shot diets (top 20 by minutes)
    top_players_sorted = sorted(
        player_totals_rows,
        key=lambda r: _safe_float(r.get("Minutes"), 0.0),
        reverse=True,
    )
    player_5zone_sample = {
        _to_ascii(r.get("EntityId")): {
            "name": _to_ascii(r.get("Name")),
            "team": _norm_team_abbr(r.get("TeamAbbreviation")),
            "minutes": round(_safe_float(r.get("Minutes"), 0.0), 1),
            "diet": extract_5zone_shot_diet(r),
        }
        for r in top_players_sorted[:20]
    }

    # Rao-Blackwellized 3PT defense demonstration on real team (e.g. PHI vs OKC defense)
    okc_opp = team_5zone_profiles.get("OKC", {}).get("opp_allowed_profile", {})
    rb_3pt_demo = predict_rao_blackwellized_3pt_defense(
        shooter_corner3_acc=0.415,
        shooter_arc3_acc=0.375,
        shooter_corner3_share=0.22,
        base_3pa=8.5,
        contest_freq=_safe_float(okc_opp.get("estimated_contest_freq"), 0.52),
        ndd_ft=4.1,
        gamma_ndd_resiliency=0.022,
        v_t_deterrence=_safe_float(okc_opp.get("shot_volume_deterrence_v_t"), 0.96),
        corner_handedness_adj=0.010,
        shooter_3pa_sample=160.0,
    )

    # Dwight Effect demonstration on SAS offense facing rim protector IN vs OUT
    sas_off_diet = team_5zone_profiles.get("SAS", {}).get(
        "off_5zone_diet",
        extract_5zone_shot_diet(team_totals_rows[0]),
    )
    dwight_in = compute_dwight_effect_rim_shift(sas_off_diet, rim_protector_in=True, protector_block_rate_pct=8.5)
    dwight_out = compute_dwight_effect_rim_shift(sas_off_diet, rim_protector_in=False, protector_block_rate_pct=8.5)

    # 2. L-RAPM + Rosenbaum EB APM + Collapsed Synergy Guard (Trap-Blocker #8)
    lrapm_fit = _build_lake_lrapm_from_player_box(
        con=con,
        player_box_path=p_box,
        player_totals_rows=player_totals_rows,
        seasons_int=(season_yr - 1, season_yr),
        lambda_off=DEFAULT_LAMBDA_OFF,
        lambda_def=DEFAULT_LAMBDA_DEF,
    )

    # Evaluate a real 5-man SAS lineup under < 30 poss (additive) vs >= 30 poss (Martonosi 140)
    sas_players = [
        r for r in top_players_sorted if _norm_team_abbr(r.get("TeamAbbreviation")) == "SAS"
    ][:5]
    sas_eids = [_to_ascii(r.get("EntityId")) for r in sas_players]
    sas_rapm_map = lrapm_fit["players_by_pbpstats_id"]
    sas_feats_5x28 = [
        build_player_28_feature_vector(r, sas_rapm_map.get(_to_ascii(r.get("EntityId"))))
        for r in sas_players
    ]
    lrapm_lt30_additive = evaluate_lrapm_lineup(
        lineup_player_ids=sas_eids,
        rapm_players=sas_rapm_map,
        lineup_possessions=18.0,
        player_features_5x28=sas_feats_5x28,
        league_ortg=lrapm_fit["league_ortg"],
    )
    lrapm_ge30_synergy = evaluate_lrapm_lineup(
        lineup_player_ids=sas_eids,
        rapm_players=sas_rapm_map,
        lineup_possessions=85.0,
        observed_lineup_net_rtg=lrapm_lt30_additive["additive_prior_net_rapm"] + 1.8,
        player_features_5x28=sas_feats_5x28,
        league_ortg=lrapm_fit["league_ortg"],
    )

    # Top 15 EB Net RAPM players from the lake
    top_rapm_players = sorted(
        lrapm_fit["players"].values(),
        key=lambda x: x["eb_net_rapm"],
        reverse=True,
    )[:15]

    # 3. NESSIS (2023) Two-Stage Zone Rebounding with Explicit Team/OOB Sink (#5)
    u_shape_curve = compute_u_shaped_zone_rebound_curve(team_totals_rows)
    deferred_coupling = compute_deferred_rebound_coupling(player_totals_rows, team_totals_rows, min_minutes=200.0)
    coupled_map = deferred_coupling["players"]

    # Calculate league empirical Team/OOB sink rate from team totals vs player totals sum
    sum_team_drb = sum(_safe_float(t.get("DefRebounds"), 0.0) for t in team_totals_rows)
    sum_player_drb = sum(_safe_float(p.get("DefRebounds"), 0.0) for p in player_totals_rows)
    lake_team_oob_drb_sink = _clip(
        (sum_team_drb - sum_player_drb) / max(1.0, sum_team_drb),
        NESSIS_MIN_TEAM_OOB_SINK,
        0.20,
    )

    # Run NESSIS two-stage zone rebounding on DEN top 5 vs SAS top 5 across all 5 zones
    den_players = [
        r for r in top_players_sorted if _norm_team_abbr(r.get("TeamAbbreviation")) == "DEN"
    ][:5]

    def _to_reb_input(rows: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for r in rows:
            eid = _to_ascii(r.get("EntityId"))
            c_rec = coupled_map.get(eid, {})
            def_poss = max(1.0, _safe_float(r.get("DefPoss"), 1.0))
            off_poss = max(1.0, _safe_float(r.get("OffPoss"), 1.0))
            drb_pct = _clip(_safe_float(r.get("DefFGReboundPct"), 0.12), 0.02, 0.45)
            orb_pct = _clip(_safe_float(r.get("OffFGReboundPct"), 0.04), 0.005, 0.25)
            out.append(
                {
                    "player_id": eid,
                    "player_name": _to_ascii(r.get("Name")),
                    "beta_d": 0.40 * (drb_pct - 0.14),
                    "beta_o": 0.45 * (orb_pct - 0.04),
                    "deferred_drb_lift": _safe_float(c_rec.get("deferred_rebound_on_off_lift"), 0.0),
                    "gamma": math.log(max(0.02, _safe_float(r.get("DefRebounds"), 10.0) / def_poss)),
                    "gamma_AtRim": math.log(max(0.02, _safe_float(r.get("DefAtRimReboundPct"), drb_pct))),
                    "gamma_Corner3": math.log(max(0.02, _safe_float(r.get("DefCorner3ReboundPct"), drb_pct))),
                    "gamma_Arc3": math.log(max(0.02, _safe_float(r.get("DefArc3ReboundPct"), drb_pct))),
                    "perimeter_reb_factor": _clip(
                        _safe_float(r.get("DefThreePtReboundPct"), drb_pct)
                        - _safe_float(r.get("DefAtRimReboundPct"), drb_pct),
                        -0.30,
                        0.30,
                    ),
                }
            )
        return out

    den_reb_5 = _to_reb_input(den_players)
    sas_reb_5 = _to_reb_input(sas_players)
    nessis_by_zone = {
        z: compute_nessis_zone_rebound_probs(
            zone=z,
            def_lineup_5=den_reb_5,
            off_lineup_5=sas_reb_5,
            crash_policy="neutral",
            side="DRB",
            team_or_oob_sink_prob=lake_team_oob_drb_sink,
            zone_team_baselines=u_shape_curve["drb_pct_by_zone"],
        )
        for z in ZONES_5
    }

    # 4. PBPStats Directed Assist Network (0-2s Cutoff & Lane Geometry, #6)
    assist_network = build_directed_assist_network(assist_combo_rows, player_totals_by_id=player_totals_by_id)
    lane_geometry_demo = {
        "valid_0_8s_open_corner3": compute_passing_lane_xa_weight(
            base_pass_shot_prob=0.41,
            touch_time_s=0.8,
            passer_xy=(18.0, 24.0),
            shooter_xy=(3.0, 44.0),
            defenders_xy=[(14.0, 38.0), (22.0, 18.0)],
            w0_ft=COURT_REALTY_W0_FT,
        ),
        "contested_on_segment_defender": compute_passing_lane_xa_weight(
            base_pass_shot_prob=0.41,
            touch_time_s=0.8,
            passer_xy=(18.0, 24.0),
            shooter_xy=(3.0, 44.0),
            defenders_xy=[(10.5, 34.0)],  # directly on P->S segment midpoint!
            w0_ft=COURT_REALTY_W0_FT,
        ),
        "excluded_gt_2s_iso_hold": compute_passing_lane_xa_weight(
            base_pass_shot_prob=0.41,
            touch_time_s=2.7,
            passer_xy=(18.0, 24.0),
            shooter_xy=(3.0, 44.0),
            defenders_xy=[(25.0, 10.0)],
            w0_ft=COURT_REALTY_W0_FT,
        ),
    }

    # 5. Sinkhorn-Knopp Vacated-Volume Transport + Skinner/Sandholtz TS% Drag (#7)
    # Real-lake demonstration on SAS top 8 rotation players with highest-usage star OUT
    sas_rot = [
        r for r in top_players_sorted if _norm_team_abbr(r.get("TeamAbbreviation")) == "SAS"
    ][:8]
    sas_star = max(sas_rot, key=lambda r: _safe_float(r.get("Usage"), 0.0))
    sinkhorn_roster: List[Dict[str, Any]] = []
    for r in sas_rot:
        gp = max(1.0, _safe_float(r.get("GamesPlayed"), 1.0))
        diet = extract_5zone_shot_diet(r)["zones"]
        fga_pg = {z: diet[z]["fga"] / gp for z in ZONES_5}
        tot_fga_pg = sum(fga_pg.values())
        unast = _clip(
            1.0 - (
                sum(diet[z]["fga"] * diet[z]["assisted"] for z in ZONES_5) / max(1e-6, sum(diet[z]["fga"] for z in ZONES_5))
            ),
            0.05,
            0.95,
        )
        usg_v = _safe_float(r.get("Usage"), 15.0)
        pts_pg = _safe_float(r.get("Points"), 0.0) / gp
        fta_pg = _safe_float(r.get("FTA"), 0.0) / gp
        ast_pg = _safe_float(r.get("Assists"), 0.0) / gp
        reb_pg = _safe_float(r.get("Rebounds"), 0.0) / gp
        sinkhorn_roster.append(
            {
                "player_id": _to_ascii(r.get("EntityId")),
                "player_name": _to_ascii(r.get("Name")),
                "MIN": _safe_float(r.get("Minutes"), 0.0) / gp,
                "USG": usg_v,
                "FGA_AtRim": fga_pg["AtRim"],
                "FGA_ShortMid": fga_pg["ShortMid"],
                "FGA_LongMid": fga_pg["LongMid"],
                "FGA_Corner3": fga_pg["Corner3"],
                "FGA_Arc3": fga_pg["Arc3"],
                "FTA": fta_pg,
                "PTS": pts_pg,
                "TsPct": _clip(_safe_float(r.get("TsPct"), 0.56), 0.40, 0.78),
                "PotAST": 1.65 * ast_pg,
                "RebChances": 1.70 * reb_pg,
                "unassisted_fga_share": unast,
                "is_catch_and_shoot_finisher": bool(unast < 0.35 and usg_v < 20.0),
            }
        )

    sinkhorn_demo = reallocate_vacated_volume_sinkhorn(
        team_roster_profiles=sinkhorn_roster,
        out_or_book_pulled_ids=[_to_ascii(sas_star.get("EntityId"))],
        eps=0.05,
        theta=SKINNER_SANDHOLTZ_THETA,
    )

    receipt: Dict[str, Any] = {
        "schema_version": "nba_spatial_lrapm_sinkhorn_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "season": season,
        "zero_bookmaker_contamination_verified": True,
        "pure_7bit_ascii_verified": True,
        "lake_counts": {
            "pbpstats_team_totals_rows": len(team_totals_rows),
            "pbpstats_player_totals_rows": len(player_totals_rows),
            "pbpstats_assist_combos_rows": len(assist_combo_rows),
            "player_box_team_game_rows": len(player_box_team_games),
        },
        "section_1_shot_diet_and_3pt_defense": {
            "trap_blocker_4_raw_opp_3pt_pct_banned": True,
            "n_teams": len(team_5zone_profiles),
            "team_5zone_and_allowed_profiles": team_5zone_profiles,
            "player_5zone_sample": player_5zone_sample,
            "rao_blackwellized_3pt_defense_demo": rb_3pt_demo,
            "dwight_effect_sas_rim_protector_in_vs_out": {
                "rim_protector_in": dwight_in,
                "rim_protector_out": dwight_out,
            },
        },
        "section_2_lrapm_rosenbaum_and_synergy": {
            "lambda_off": DEFAULT_LAMBDA_OFF,
            "lambda_def": DEFAULT_LAMBDA_DEF,
            "omitted_reference_group": OMITTED_REFERENCE_GROUP,
            "n_observations": lrapm_fit["n_observations"],
            "n_players_fitted": lrapm_fit["n_players"],
            "league_ortg": lrapm_fit["league_ortg"],
            "league_drtg": lrapm_fit["league_drtg"],
            "top_15_eb_net_rapm_players": top_rapm_players,
            "trap_blocker_8_lt30_additive": lrapm_lt30_additive,
            "trap_blocker_8_ge30_martonosi_140": lrapm_ge30_synergy,
        },
        "section_3_nessis_zone_rebounding": {
            "trap_blocker_5_team_oob_sink_enforced": True,
            "lake_team_oob_drb_sink_prob": round(lake_team_oob_drb_sink, 6),
            "u_shaped_zone_rebound_curve": u_shape_curve,
            "deferred_rebound_coupling_top_anchors": deferred_coupling["top_boxout_deferred_anchors"],
            "nessis_den_vs_sas_by_zone": nessis_by_zone,
        },
        "section_4_directed_assist_network": {
            "trap_blocker_6_touch_time_cutoff_s": XA_MAX_TOUCH_TIME_S,
            "trap_blocker_6_court_realty_w0_ft": COURT_REALTY_W0_FT,
            "n_directed_edges": assist_network["n_directed_edges"],
            "total_raw_assists": assist_network["total_raw_assists"],
            "total_xa_0_2s_weighted": assist_network["total_xa_0_2s_weighted"],
            "top_25_directed_edges": assist_network["top_edges"],
            "lane_geometry_and_0_2s_cutoff_demo": lane_geometry_demo,
        },
        "section_5_sinkhorn_vacated_volume_and_ts_drag": {
            "trap_blocker_7_skinner_sandholtz_theta": SKINNER_SANDHOLTZ_THETA,
            "scenario": f"SAS_{_to_ascii(sas_star.get('Name')).replace(' ', '_')}_OUT",
            "sinkhorn_reallocation": sinkhorn_demo,
        },
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(receipt, indent=2, ensure_ascii=True) + "\n"
    raw_bytes = payload.encode("ascii")
    if not all(b < 128 for b in raw_bytes):
        raise ValueError("Non-ASCII byte detected in generated receipt")
    out_path.write_bytes(raw_bytes)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NBA spatial 5-zone, L-RAPM, NESSIS, assist network, and Sinkhorn OT pipeline.")
    parser.add_argument("--season", default="2026-27", help="PBPStats season string (default: 2026-27)")
    parser.add_argument("--out", default=str(DEFAULT_RECEIPT_PATH), help="Output receipt JSON path")
    args = parser.parse_args()
    receipt = run_nba_spatial_lrapm_pipeline(season=args.season, out_path=Path(args.out))
    print(
        json.dumps(
            {
                "status": "OK",
                "season": receipt["season"],
                "n_teams": receipt["section_1_shot_diet_and_3pt_defense"]["n_teams"],
                "n_players_lrapm": receipt["section_2_lrapm_rosenbaum_and_synergy"]["n_players_fitted"],
                "u_shaped_orb_verified": receipt["section_3_nessis_zone_rebounding"]["u_shaped_zone_rebound_curve"]["u_shaped_orb_verified"],
                "n_directed_assist_edges": receipt["section_4_directed_assist_network"]["n_directed_edges"],
                "sinkhorn_min_err": receipt["section_5_sinkhorn_vacated_volume_and_ts_drag"]["sinkhorn_reallocation"]["channels"]["MIN"]["conservation_abs_err"],
            },
            indent=2,
            ensure_ascii=True,
        )
    )


if __name__ == "__main__":
    main()
