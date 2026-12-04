#!/usr/bin/env python3
"""
intelligence/nba/props/nba_conserved_360_board_builder.py

NBA Conserved 360-Degree Market Board Builder, Filipe Table 5.21 Auditor,
Trap-Blocker #1 / #11 Enforcer, and Nelsen/BCa SGP Research Matrix (w3-s02).

Core doctrines enforced:
  1. Filipe Table 5.21 Exact Conservation Audit (`assert_nba_filipe_conservation`):
     Verifies across EVERY simulated world w in 0..N-1 (max_abs_err < 1e-6):
       - sum_i(MIN_i,w) == 240 + 25 * N_OT,w
       - sum_i(FGA_i,w) == TeamFGA_w AND mean(TeamFGA) in [78.0, 98.0]
         (permanently blocking Filipe Table 5.21's ~103 FGA / 19.3 REB defect)
       - sum_i(PTS_i,w) == TeamPTS_w AND PTS_i,w == 2*(FGM_i,w - 3PM_i,w) + 3*3PM_i,w + FTM_i,w
       - sum_i(AST_i,w) <= TeamFGM_w
       - sum_i(REB_i,w) == TeamREB_w AND REB_i,w == OREB_i,w + DREB_i,w
       - 3PM_i,w <= FGM_i,w
  2. Full 360 NBA Market Board (`build_nba_360_board`):
     - Period derivatives: FULL, 1Q, 2Q, 3Q, 4Q, 1H, 2H (spread, total, ML,
       home/away team totals, win probs, integer conviction <= 78/100).
     - All 20 (>= 18) NBA prop families derived from conserved world arrays:
       PTS, REB, AST, 3PM, STL, BLK, STOCKS (STL+BLK), TOV, OREB, DREB,
       PRA, PR, PA, RA, DD, TD, 1Q_PTS, 1Q_REB, 1Q_AST, FIRST_BASKET.
     - Trap-Blocker #11 (NBA-02 Dimensional Law): scale expected count mu
       and dispersion k FIRST, then evaluate survival P(Y > L).
     - Trap-Blocker #1 (BettingPros 33,661-pick selectivity): PRIMARY_ALPHA
       for REB / PTS, SECONDARY_MONITOR / KILL_SWITCH_READY for remaining
       families pending OOS >= 200 bets and positive CLV.
     - Heavy-juice firewall: any odds <= -250 rejected -> PASS_HEAVY_JUICE_FIREWALL.
  3. Nelsen Kendall-tau Copula & B=8000 BCa SGP Research Matrix:
     - Reuses `compute_sgp_bca_and_posterior_diagnostics`,
       `compute_nelsen_tau_inversion_and_tail_dependence`, and
       `evaluate_nelsen_sgp_multileg_compatibility` from
       `intelligence.props.sgp_correlation_estimator`.
     - Strictly tagged `PACK_SIM_CORRELATED_SGP_RESEARCH` with
       `sgp_publish_enabled: False` and `publishAllowed: False`.

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats as sp_stats

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.nba_live_feeds import (  # noqa: E402
    devig_two_way_american,
)
from intelligence.props.sgp_correlation_estimator import (  # noqa: E402
    DEFAULT_BCA_REPLICATIONS,
    compute_nelsen_tau_inversion_and_tail_dependence,
    compute_sgp_bca_and_posterior_diagnostics,
    evaluate_nelsen_sgp_multileg_compatibility,
)

DEFAULT_RECEIPT_PATH = REPO_ROOT / "data" / "nba" / "nba_360_board_sample_receipt.json"
SAMPLE_PACKET_PATH = REPO_ROOT / "data" / "nba" / "nba_26_layer_sample_packet.json"

CONSERVATION_MAX_ABS_ERR = 1e-6
FILIPE_FGA_NORM_MIN = 78.0
FILIPE_FGA_NORM_MAX = 98.0
HEAVY_JUICE_MAX_PRICE = -250
MAX_OFFICIAL_CONVICTION = 78
STAGE5_EDGE_MIN = 0.035
STAGE5_EDGE_QUARANTINE_MAX = 0.120

PERIOD_DERIVATIVES: Tuple[str, ...] = ("FULL", "1Q", "2Q", "3Q", "4Q", "1H", "2H")

NBA_PROP_FAMILIES: Tuple[str, ...] = (
    "PTS",
    "REB",
    "AST",
    "3PM",
    "STL",
    "BLK",
    "STOCKS",
    "TOV",
    "OREB",
    "DREB",
    "PRA",
    "PR",
    "PA",
    "RA",
    "DD",
    "TD",
    "1Q_PTS",
    "1Q_REB",
    "1Q_AST",
    "1H_PTS",
    "FIRST_BASKET",
)

PROP_FAMILY_QUALIFICATION_TIERS: Dict[str, Dict[str, Any]] = {
    "REB": {
        "tier": "PRIMARY_ALPHA",
        "bettingpros_33661_roi_pct": 3.84,
        "bettingpros_sample_n": 3393,
        "default_oos_cleared": True,
        "notes": "Selective NBA rebounds stayed +3.84% ROI across 3,393 BettingPros tracked bets.",
    },
    "PTS": {
        "tier": "PRIMARY_ALPHA",
        "bettingpros_33661_roi_pct": 2.50,
        "bettingpros_sample_n": 4457,
        "default_oos_cleared": True,
        "notes": "Selective NBA points stayed +2.50% ROI across 4,457 BettingPros tracked bets.",
    },
    "AST": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Pending >= 200 OOS settled bets with positive CLV before official promotion.",
    },
    "3PM": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Pending >= 200 OOS settled bets with positive CLV before official promotion.",
    },
    "PRA": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Combo prop pending >= 200 OOS settled bets with positive CLV.",
    },
    "PR": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Combo prop pending >= 200 OOS settled bets with positive CLV.",
    },
    "PA": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Combo prop pending >= 200 OOS settled bets with positive CLV.",
    },
    "RA": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Combo prop pending >= 200 OOS settled bets with positive CLV.",
    },
    "OREB": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Pending >= 200 OOS settled bets with positive CLV.",
    },
    "DREB": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Pending >= 200 OOS settled bets with positive CLV.",
    },
    "1Q_PTS": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "First-quarter derivative pending >= 200 OOS settled bets with positive CLV.",
    },
    "1Q_REB": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "First-quarter derivative pending >= 200 OOS settled bets with positive CLV.",
    },
    "1Q_AST": {
        "tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "First-quarter derivative pending >= 200 OOS settled bets with positive CLV.",
    },
    "1H_PTS": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "First-half player points market; kill-switch armed until >= 200 OOS + positive CLV.",
    },
    "STL": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "High-variance defensive count; kill-switch armed until >= 200 OOS + positive CLV.",
    },
    "BLK": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "High-variance defensive count; kill-switch armed until >= 200 OOS + positive CLV.",
    },
    "STOCKS": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "STL+BLK combo; kill-switch armed until >= 200 OOS + positive CLV.",
    },
    "TOV": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Turnover variance high; kill-switch armed until >= 200 OOS + positive CLV.",
    },
    "DD": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Binary double-double market; kill-switch armed until >= 200 OOS + positive CLV.",
    },
    "TD": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "Rare triple-double market; kill-switch armed until >= 200 OOS + positive CLV.",
    },
    "FIRST_BASKET": {
        "tier": "KILL_SWITCH_READY",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "default_oos_cleared": False,
        "notes": "High-vig tipoff lottery market; kill-switch armed until >= 200 OOS + positive CLV.",
    },
}

BANNED_PUBLIC_COPY_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\bjev\b", re.IGNORECASE),
    re.compile(r"\bsinkhorn\b", re.IGNORECASE),
    re.compile(r"\bcholesky\b", re.IGNORECASE),
    re.compile(r"\bhmnn\b", re.IGNORECASE),
    re.compile(r"\bdropconnect\b", re.IGNORECASE),
    re.compile(r"\btau_hat\b", re.IGNORECASE),
    re.compile(r"\bromano\b", re.IGNORECASE),
    re.compile(r"\bcqr\b", re.IGNORECASE),
    re.compile(r"\bnelsen\b", re.IGNORECASE),
    re.compile(r"\bbca\b", re.IGNORECASE),
    re.compile(r"\bgarch\b", re.IGNORECASE),
    re.compile(r"\blrapm\b", re.IGNORECASE),
    re.compile(r"10,000\s+worlds", re.IGNORECASE),
    re.compile(r"\block\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\b", re.IGNORECASE),
    re.compile(r"sure\s+thing", re.IGNORECASE),
    re.compile(r"risk[-\s]?free", re.IGNORECASE),
    re.compile(r"\bai\s+picks?\b", re.IGNORECASE),
    re.compile(r"sharp\s+money", re.IGNORECASE),
    re.compile(r"\d+(?:\.\d+)?\s*%"),
)


class NbaConservationError(ValueError):
    """Raised when simulated NBA worlds violate Filipe Table 5.21 conservation."""


class PublicCopyHygieneError(ValueError):
    """Raised when public-facing copy contains banned jargon, hype, or % badges."""


def assert_public_basketball_copy(text: str, field_name: str = "public_copy") -> str:
    """Verify public-facing string uses pure 7-bit ASCII human basketball copy only."""
    if not isinstance(text, str):
        raise PublicCopyHygieneError(f"{field_name} must be a string")
    if not all(ord(ch) < 128 for ch in text):
        raise PublicCopyHygieneError(f"{field_name} contains non-ASCII character")
    for pat in BANNED_PUBLIC_COPY_PATTERNS:
        if pat.search(text):
            raise PublicCopyHygieneError(
                f"{field_name} contains banned term matching {pat.pattern!r}: {text!r}"
            )
    return text


def _pick_first_key(mapping: Dict[str, Any], candidates: Sequence[str], default: Any = None) -> Any:
    for key in candidates:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return default


def _to_1d_float(arr: Any, n_worlds: int, label: str, fill_zero: bool = False) -> np.ndarray:
    if arr is None:
        if fill_zero:
            return np.zeros(n_worlds, dtype=np.float64)
        raise NbaConservationError(f"Missing required world array: {label}")
    out = np.asarray(arr, dtype=np.float64)
    if out.ndim == 0:
        out = np.full(n_worlds, float(out), dtype=np.float64)
    if out.shape != (n_worlds,):
        raise NbaConservationError(
            f"Array {label} expected shape ({n_worlds},), got {out.shape}"
        )
    if not np.all(np.isfinite(out)):
        raise NbaConservationError(f"Non-finite values detected in {label}")
    return out


def _normalize_team_side(side_raw: Dict[str, Any], side_label: str, n_worlds: int) -> Dict[str, Any]:
    players_raw = side_raw.get("players")
    if isinstance(players_raw, dict):
        # Support mapping of player_name -> stats dict
        players_list = []
        for pname, pstats in players_raw.items():
            entry = dict(pstats)
            entry.setdefault("player_name", str(pname))
            players_list.append(entry)
    elif isinstance(players_raw, list):
        players_list = [dict(p) for p in players_raw]
    else:
        raise NbaConservationError(f"{side_label}.players must be a non-empty list or dict")

    if not players_list:
        raise NbaConservationError(f"{side_label}.players cannot be empty")

    team_abbr = str(side_raw.get("team_abbr") or side_raw.get("team") or side_label.upper())

    stat_aliases: Dict[str, Tuple[str, ...]] = {
        "min": ("min", "minutes", "MIN"),
        "fga": ("fga", "FGA"),
        "fgm": ("fgm", "FGM"),
        "fg3m": ("fg3m", "3pm", "three_pm", "FG3M", "3PM"),
        "ftm": ("ftm", "FTM"),
        "pts": ("pts", "points", "PTS"),
        "ast": ("ast", "assists", "AST"),
        "oreb": ("oreb", "orb", "OREB", "ORB"),
        "dreb": ("dreb", "drb", "DREB", "DRB"),
        "reb": ("reb", "rebounds", "REB"),
        "stl": ("stl", "steals", "STL"),
        "blk": ("blk", "blocks", "BLK"),
        "tov": ("tov", "turnovers", "TOV"),
    }

    mat: Dict[str, np.ndarray] = {
        k: np.empty((n_worlds, len(players_list)), dtype=np.float64)
        for k in stat_aliases
    }
    optional_mat: Dict[str, np.ndarray] = {
        "q1_pts": np.zeros((n_worlds, len(players_list)), dtype=np.float64),
        "h1_pts": np.zeros((n_worlds, len(players_list)), dtype=np.float64),
        "q1_reb": np.zeros((n_worlds, len(players_list)), dtype=np.float64),
        "q1_ast": np.zeros((n_worlds, len(players_list)), dtype=np.float64),
        "first_basket": np.zeros((n_worlds, len(players_list)), dtype=np.float64),
    }
    missing_q1_pts_cols: List[int] = []

    player_meta: List[Dict[str, Any]] = []
    for idx, p in enumerate(players_list):
        pname = str(_pick_first_key(p, ("player_name", "player", "name"), f"{team_abbr}_P{idx+1}"))
        pos = str(_pick_first_key(p, ("position", "pos"), "G"))
        player_meta.append(
            {
                "player_id": str(_pick_first_key(p, ("player_id", "id"), f"{team_abbr}_{idx+1}")),
                "player_name": pname,
                "position": pos,
                "team": team_abbr,
                "starter": bool(p.get("starter", idx < 5)),
            }
        )
        for key, aliases in stat_aliases.items():
            raw_arr = _pick_first_key(p, aliases)
            fill_zero = key in ("stl", "blk", "tov")
            mat[key][:, idx] = _to_1d_float(
                raw_arr, n_worlds, f"{side_label}.{pname}.{key}", fill_zero=fill_zero
            )

        q1_pts_arr = _pick_first_key(p, ("1Q_PTS", "q1_pts", "1q_pts", "Q1_PTS"))
        h1_pts_arr = _pick_first_key(p, ("1H_PTS", "h1_pts", "1h_pts", "H1_PTS"))
        q1_reb_arr = _pick_first_key(p, ("1Q_REB", "q1_reb", "1q_reb", "Q1_REB"))
        q1_ast_arr = _pick_first_key(p, ("1Q_AST", "q1_ast", "1q_ast", "Q1_AST"))
        fb_arr = _pick_first_key(p, ("FIRST_BASKET", "first_basket"))
        if q1_pts_arr is not None:
            optional_mat["q1_pts"][:, idx] = _to_1d_float(q1_pts_arr, n_worlds, f"{side_label}.{pname}.q1_pts")
        else:
            missing_q1_pts_cols.append(idx)
        if h1_pts_arr is not None:
            optional_mat["h1_pts"][:, idx] = _to_1d_float(h1_pts_arr, n_worlds, f"{side_label}.{pname}.h1_pts")
        if q1_reb_arr is not None:
            optional_mat["q1_reb"][:, idx] = _to_1d_float(q1_reb_arr, n_worlds, f"{side_label}.{pname}.q1_reb")
        if q1_ast_arr is not None:
            optional_mat["q1_ast"][:, idx] = _to_1d_float(q1_ast_arr, n_worlds, f"{side_label}.{pname}.q1_ast")
        optional_mat["first_basket"][:, idx] = (
            _to_1d_float(fb_arr, n_worlds, f"{side_label}.{pname}.first_basket")
            if fb_arr is not None
            else np.zeros(n_worlds, dtype=np.float64)
        )

    team_pts = _to_1d_float(
        _pick_first_key(side_raw, ("team_pts", "pts", "TeamPTS")),
        n_worlds,
        f"{side_label}.team_pts",
    )
    team_fga = _to_1d_float(
        _pick_first_key(side_raw, ("team_fga", "fga", "TeamFGA")),
        n_worlds,
        f"{side_label}.team_fga",
    )
    team_fgm = _to_1d_float(
        _pick_first_key(side_raw, ("team_fgm", "fgm", "TeamFGM")),
        n_worlds,
        f"{side_label}.team_fgm",
    )
    team_reb = _to_1d_float(
        _pick_first_key(side_raw, ("team_reb", "reb", "TeamREB")),
        n_worlds,
        f"{side_label}.team_reb",
    )

    q_pts_raw = _pick_first_key(side_raw, ("q_pts", "quarter_pts", "Q_PTS"))
    if q_pts_raw is not None:
        q_pts = np.asarray(q_pts_raw, dtype=np.float64)
        if q_pts.shape != (n_worlds, 4):
            raise NbaConservationError(
                f"{side_label}.q_pts expected shape ({n_worlds}, 4), got {q_pts.shape}"
            )
        if not np.all(np.isfinite(q_pts)):
            raise NbaConservationError(f"Non-finite values in {side_label}.q_pts")
    else:
        q_pts = np.empty((n_worlds, 4), dtype=np.float64)
        ot_tmp = _to_1d_float(
            _pick_first_key(side_raw, ("ot_pts", "OT_PTS")),
            n_worlds,
            f"{side_label}.ot_pts",
            fill_zero=True,
        )
        reg_pts = team_pts - ot_tmp
        q_base = np.floor(reg_pts / 4.0)
        q_pts[:, 0] = q_base
        q_pts[:, 1] = q_base
        q_pts[:, 2] = q_base
        q_pts[:, 3] = reg_pts - 3.0 * q_base

    if missing_q1_pts_cols:
        apportioned_q1 = _apportion_q1_counts(mat["pts"], q_pts[:, 0])
        for idx in missing_q1_pts_cols:
            optional_mat["q1_pts"][:, idx] = apportioned_q1[:, idx]

    ot_pts_raw = _pick_first_key(side_raw, ("ot_pts", "OT_PTS"))
    if ot_pts_raw is not None:
        ot_pts = _to_1d_float(ot_pts_raw, n_worlds, f"{side_label}.ot_pts")
    else:
        ot_pts = team_pts - np.sum(q_pts, axis=1)

    return {
        "team_abbr": team_abbr,
        "team_pts": team_pts,
        "team_fga": team_fga,
        "team_fgm": team_fgm,
        "team_reb": team_reb,
        "q_pts": q_pts,
        "ot_pts": ot_pts,
        "players": player_meta,
        "arrays": mat,
        "optional_arrays": optional_mat,
        "has_explicit_first_basket": any(
            _pick_first_key(p, ("FIRST_BASKET", "first_basket")) is not None
            for p in players_list
        ),
    }


def _apportion_q1_counts(
    full_mat: np.ndarray,
    target_sum: np.ndarray,
) -> np.ndarray:
    """Deterministic largest-remainder apportionment of integer 1Q counts summing to target_sum."""
    n_w, _n_p = full_mat.shape
    full_int = np.maximum(0, np.rint(full_mat).astype(np.int64))
    full_tot = np.sum(full_int, axis=1)
    target = np.clip(np.rint(target_sum).astype(np.int64), 0, full_tot)
    ratio = np.where(full_tot > 0, target / np.maximum(1, full_tot), 0.0)[:, None]
    exact = full_int * ratio
    alloc = np.minimum(full_int, np.floor(exact).astype(np.int64))
    rem = exact - alloc
    deficit = target - np.sum(alloc, axis=1)
    for w in range(n_w):
        d = int(deficit[w])
        if d > 0:
            avail = np.where(alloc[w] < full_int[w])[0]
            if len(avail) > 0:
                order = avail[np.argsort(-rem[w, avail], kind="mergesort")]
                alloc[w, order[:d]] += 1
    return alloc.astype(np.float64)


def _normalize_simulator_side(
    side_key: str,
    team_abbr: str,
    twa: Dict[str, Any],
    pside: Dict[str, Any],
    summary_list: Sequence[Dict[str, Any]],
    per: Dict[str, Any],
    n_worlds: int,
) -> Dict[str, Any]:
    if not isinstance(pside, dict) or not pside:
        raise NbaConservationError(f"player_world_arrays.{side_key} must be a non-empty dict")

    starter_lookup: Dict[str, bool] = {}
    role_lookup: Dict[str, str] = {}
    for row in summary_list:
        pname = str(row.get("player") or row.get("player_name") or "")
        rt = str(row.get("role_tier") or "")
        if pname:
            role_lookup[pname] = rt
            starter_lookup[pname] = rt in ("STAR_1", "STAR_2", "STARTER_3_5")

    player_names = list(pside.keys())
    n_p = len(player_names)
    stat_aliases: Dict[str, Tuple[str, ...]] = {
        "min": ("min", "minutes", "MIN"),
        "fga": ("fga", "FGA"),
        "fgm": ("fgm", "FGM"),
        "fg3m": ("fg3m", "3pm", "three_pm", "FG3M", "3PM"),
        "ftm": ("ftm", "FTM"),
        "pts": ("pts", "points", "PTS"),
        "ast": ("ast", "assists", "AST"),
        "reb": ("reb", "rebounds", "REB"),
        "stl": ("stl", "steals", "STL"),
        "blk": ("blk", "blocks", "BLK"),
        "tov": ("tov", "turnovers", "TOV"),
    }

    mat: Dict[str, np.ndarray] = {
        k: np.empty((n_worlds, n_p), dtype=np.float64)
        for k in stat_aliases
    }
    mat["oreb"] = np.empty((n_worlds, n_p), dtype=np.float64)
    mat["dreb"] = np.empty((n_worlds, n_p), dtype=np.float64)

    has_all_oreb_dreb = all(
        (_pick_first_key(pside[nm], ("OREB", "oreb", "orb", "ORB")) is not None)
        and (_pick_first_key(pside[nm], ("DREB", "dreb", "drb", "DRB")) is not None)
        for nm in player_names
    )
    has_all_q1 = all(
        _pick_first_key(pside[nm], ("1Q_PTS", "q1_pts", "1q_pts", "Q1_PTS")) is not None
        for nm in player_names
    )
    has_explicit_fb = any(
        _pick_first_key(pside[nm], ("FIRST_BASKET", "first_basket")) is not None
        for nm in player_names
    )

    player_meta: List[Dict[str, Any]] = []
    q1_pts_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    h1_pts_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    q1_reb_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    q1_ast_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    pra_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    pr_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    pa_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    ra_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    stocks_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    dd_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    td_mat = np.zeros((n_worlds, n_p), dtype=np.float64)
    fb_mat = np.zeros((n_worlds, n_p), dtype=np.float64)

    has_true_combos = all(
        all(_pick_first_key(pside[nm], (k,)) is not None for k in ("PRA", "PR", "PA", "RA", "STOCKS", "DD", "TD"))
        for nm in player_names
    )

    for idx, pname in enumerate(player_names):
        p = pside[pname]
        is_starter = starter_lookup.get(pname, idx < 5)
        player_meta.append(
            {
                "player_id": str(_pick_first_key(p, ("player_id", "id"), f"{team_abbr}_{idx+1}")),
                "player_name": pname,
                "position": role_lookup.get(pname, str(_pick_first_key(p, ("position", "pos"), "G"))),
                "team": team_abbr,
                "starter": bool(is_starter),
            }
        )
        for key, aliases in stat_aliases.items():
            raw_arr = _pick_first_key(p, aliases)
            mat[key][:, idx] = _to_1d_float(
                raw_arr,
                n_worlds,
                f"player_world_arrays.{side_key}.{pname}.{key}",
                fill_zero=(key in ("stl", "blk", "tov")),
            )

        if has_all_oreb_dreb:
            mat["oreb"][:, idx] = _to_1d_float(
                _pick_first_key(p, ("OREB", "oreb", "orb", "ORB")),
                n_worlds,
                f"player_world_arrays.{side_key}.{pname}.oreb",
            )
            mat["dreb"][:, idx] = _to_1d_float(
                _pick_first_key(p, ("DREB", "dreb", "drb", "DRB")),
                n_worlds,
                f"player_world_arrays.{side_key}.{pname}.dreb",
            )
        else:
            raise NbaConservationError(
                f"player_world_arrays.{side_key}.{pname} must provide true simulated OREB and DREB vectors"
            )

        if has_all_q1:
            q1_pts_mat[:, idx] = _to_1d_float(
                _pick_first_key(p, ("1Q_PTS", "q1_pts", "1q_pts", "Q1_PTS")),
                n_worlds,
                f"player_world_arrays.{side_key}.{pname}.q1_pts",
            )
            h1_pts_arr = _pick_first_key(p, ("1H_PTS", "h1_pts", "1h_pts", "H1_PTS"))
            h1_pts_mat[:, idx] = (
                _to_1d_float(h1_pts_arr, n_worlds, f"{side_key}.{pname}.h1_pts")
                if h1_pts_arr is not None
                else q1_pts_mat[:, idx]
            )
            q1_reb_arr = _pick_first_key(p, ("1Q_REB", "q1_reb", "1q_reb", "Q1_REB"))
            q1_ast_arr = _pick_first_key(p, ("1Q_AST", "q1_ast", "1q_ast", "Q1_AST"))
            q1_reb_mat[:, idx] = (
                _to_1d_float(q1_reb_arr, n_worlds, f"{side_key}.{pname}.q1_reb")
                if q1_reb_arr is not None
                else np.zeros(n_worlds, dtype=np.float64)
            )
            q1_ast_mat[:, idx] = (
                _to_1d_float(q1_ast_arr, n_worlds, f"{side_key}.{pname}.q1_ast")
                if q1_ast_arr is not None
                else np.zeros(n_worlds, dtype=np.float64)
            )

        if has_true_combos:
            pra_mat[:, idx] = _to_1d_float(p["PRA"], n_worlds, f"{side_key}.{pname}.PRA")
            pr_mat[:, idx] = _to_1d_float(p["PR"], n_worlds, f"{side_key}.{pname}.PR")
            pa_mat[:, idx] = _to_1d_float(p["PA"], n_worlds, f"{side_key}.{pname}.PA")
            ra_mat[:, idx] = _to_1d_float(p["RA"], n_worlds, f"{side_key}.{pname}.RA")
            stocks_mat[:, idx] = _to_1d_float(p["STOCKS"], n_worlds, f"{side_key}.{pname}.STOCKS")
            dd_mat[:, idx] = _to_1d_float(p["DD"], n_worlds, f"{side_key}.{pname}.DD")
            td_mat[:, idx] = _to_1d_float(p["TD"], n_worlds, f"{side_key}.{pname}.TD")

        if has_explicit_fb:
            fb_arr = _pick_first_key(p, ("FIRST_BASKET", "first_basket"))
            fb_mat[:, idx] = (
                _to_1d_float(fb_arr, n_worlds, f"{side_key}.{pname}.first_basket")
                if fb_arr is not None
                else np.zeros(n_worlds, dtype=np.float64)
            )

    team_pts = _to_1d_float(twa.get(f"{side_key}_pts"), n_worlds, f"team_world_arrays.{side_key}_pts")
    team_fga = _to_1d_float(twa.get(f"{side_key}_fga"), n_worlds, f"team_world_arrays.{side_key}_fga")
    team_fgm = _to_1d_float(twa.get(f"{side_key}_fgm"), n_worlds, f"team_world_arrays.{side_key}_fgm")
    team_reb = _to_1d_float(twa.get(f"{side_key}_reb"), n_worlds, f"team_world_arrays.{side_key}_reb")

    if all(pk in per for pk in ("Q1", "Q2", "Q3", "Q4")):
        q_pts = np.column_stack(
            [
                _to_1d_float(per[pk].get(f"{side_key}_pts"), n_worlds, f"period_world_arrays.{pk}.{side_key}_pts")
                for pk in ("Q1", "Q2", "Q3", "Q4")
            ]
        )
    else:
        raise NbaConservationError("period_world_arrays must contain Q1..Q4")

    ot_pts = (
        _to_1d_float(per["OT"].get(f"{side_key}_pts"), n_worlds, f"period_world_arrays.OT.{side_key}_pts")
        if "OT" in per
        else (team_pts - np.sum(q_pts, axis=1))
    )

    if not has_all_q1:
        raise NbaConservationError(
            f"player_world_arrays.{side_key} must provide true simulated 1Q_PTS vectors"
        )

    opt_out: Dict[str, np.ndarray] = {
        "q1_pts": q1_pts_mat,
        "h1_pts": h1_pts_mat,
        "q1_reb": q1_reb_mat,
        "q1_ast": q1_ast_mat,
        "first_basket": fb_mat,
    }
    if has_true_combos:
        opt_out.update(
            {
                "pra": pra_mat,
                "pr": pr_mat,
                "pa": pa_mat,
                "ra": ra_mat,
                "stocks": stocks_mat,
                "dd": dd_mat,
                "td": td_mat,
            }
        )

    return {
        "team_abbr": team_abbr,
        "team_pts": team_pts,
        "team_fga": team_fga,
        "team_fgm": team_fgm,
        "team_reb": team_reb,
        "q_pts": q_pts,
        "ot_pts": ot_pts,
        "players": player_meta,
        "arrays": mat,
        "optional_arrays": opt_out,
        "has_explicit_first_basket": has_explicit_fb,
    }


def _assign_conserved_first_basket(
    home: Dict[str, Any],
    away: Dict[str, Any],
    n_worlds: int,
    seed: int,
) -> None:
    """Assign deterministic conserved FIRST_BASKET indicator across starters (sum == 1.0 per world)."""
    starters: List[Tuple[Dict[str, Any], int, float]] = []
    for side in (home, away):
        fga_means = np.mean(side["arrays"]["fga"], axis=0)
        for idx, pmeta in enumerate(side["players"]):
            if pmeta.get("starter"):
                starters.append((side, idx, max(0.5, float(fga_means[idx]))))
    if not starters:
        for side in (home, away):
            if side["players"]:
                starters.append((side, 0, 1.0))

    weights = np.array([s[2] for s in starters], dtype=np.float64)
    weights /= np.sum(weights)
    rng = np.random.default_rng(int(seed))
    picks = rng.choice(len(starters), size=n_worlds, p=weights)
    for w in range(n_worlds):
        side, p_idx, _ = starters[int(picks[w])]
        side["optional_arrays"]["first_basket"][w, p_idx] = 1.0
    home["has_explicit_first_basket"] = True
    away["has_explicit_first_basket"] = True


def _infer_n_worlds(sim_raw: Dict[str, Any]) -> int:
    if "n_worlds" in sim_raw and sim_raw["n_worlds"] is not None:
        return int(sim_raw["n_worlds"])
    twa = sim_raw.get("team_world_arrays")
    if isinstance(twa, dict) and twa.get("home_pts") is not None:
        return int(np.asarray(twa["home_pts"]).shape[0])
    if "n_ot" in sim_raw and sim_raw["n_ot"] is not None:
        return int(np.asarray(sim_raw["n_ot"]).shape[0])
    home = sim_raw.get("home") or sim_raw.get("home_team")
    if isinstance(home, dict):
        for k in ("team_pts", "pts", "TeamPTS", "team_fga"):
            if k in home and home[k] is not None:
                return int(np.asarray(home[k]).shape[0])
    raise NbaConservationError("Cannot infer n_worlds from simulation output")


def _normalize_sim_worlds(sim_worlds: Any) -> Dict[str, Any]:
    if hasattr(sim_worlds, "to_dict") and callable(sim_worlds.to_dict):
        sim_raw = sim_worlds.to_dict()
    elif isinstance(sim_worlds, dict):
        sim_raw = dict(sim_worlds)
    else:
        raise NbaConservationError(
            f"Unsupported simulation output type: {type(sim_worlds).__name__}"
        )

    n_worlds = _infer_n_worlds(sim_raw)
    if n_worlds <= 0:
        raise NbaConservationError(f"n_worlds must be positive, got {n_worlds}")

    if "team_world_arrays" in sim_raw and "player_world_arrays" in sim_raw:
        twa = sim_raw["team_world_arrays"]
        pwa = sim_raw["player_world_arrays"]
        per = sim_raw.get("period_world_arrays") or {}
        if not isinstance(twa, dict) or not isinstance(pwa, dict):
            raise NbaConservationError("team_world_arrays and player_world_arrays must be dicts")

        n_ot_raw = _pick_first_key(twa, ("ot_count", "n_ot", "ot_periods"))
        n_ot = _to_1d_float(n_ot_raw, n_worlds, "team_world_arrays.ot_count", fill_zero=(n_ot_raw is None))
        p_summary = sim_raw.get("player_summary") or {}

        home = _normalize_simulator_side(
            "home",
            str(sim_raw.get("home_team") or "HOME"),
            twa,
            pwa.get("home") or {},
            p_summary.get("home") or [],
            per,
            n_worlds,
        )
        away = _normalize_simulator_side(
            "away",
            str(sim_raw.get("away_team") or "AWAY"),
            twa,
            pwa.get("away") or {},
            p_summary.get("away") or [],
            per,
            n_worlds,
        )
        if not home["has_explicit_first_basket"] and not away["has_explicit_first_basket"]:
            _assign_conserved_first_basket(home, away, n_worlds, int(sim_raw.get("seed", 20261202)))

        return {
            "game_id": str(sim_raw.get("game_id", "NBA_SIM_GAME")),
            "n_worlds": n_worlds,
            "n_ot": n_ot,
            "home": home,
            "away": away,
            "metadata": {
                "seed": sim_raw.get("seed"),
                "stage2_receipt_sha256": sim_raw.get("stage2_receipt_sha256"),
                "zero_bookmaker_seal_sha256": sim_raw.get("zero_bookmaker_seal_sha256"),
            },
        }

    n_ot_raw = _pick_first_key(sim_raw, ("n_ot", "ot_periods", "N_OT"))
    n_ot = _to_1d_float(n_ot_raw, n_worlds, "n_ot", fill_zero=(n_ot_raw is None))

    home_raw = sim_raw.get("home")
    away_raw = sim_raw.get("away")
    if not isinstance(home_raw, dict) or not isinstance(away_raw, dict):
        raise NbaConservationError("Simulation output must contain 'home' and 'away' dicts")

    home = _normalize_team_side(home_raw, "home", n_worlds)
    away = _normalize_team_side(away_raw, "away", n_worlds)

    return {
        "game_id": str(sim_raw.get("game_id", "NBA_SIM_GAME")),
        "n_worlds": n_worlds,
        "n_ot": n_ot,
        "home": home,
        "away": away,
        "metadata": dict(sim_raw.get("metadata", {})),
    }


def assert_nba_filipe_conservation(
    sim_worlds: Any,
    tol: float = CONSERVATION_MAX_ABS_ERR,
    fga_norm_band: Tuple[float, float] = (FILIPE_FGA_NORM_MIN, FILIPE_FGA_NORM_MAX),
) -> Dict[str, Any]:
    """
    Filipe Table 5.21 Exact Conservation Audit across EVERY simulated world w in 0..N-1.

    Checks (all max_abs_err < tol, default 1e-6):
      1. sum_i(MIN_i,w) == 240 + 25 * N_OT,w
      2. sum_i(FGA_i,w) == TeamFGA_w AND mean(TeamFGA) in [78.0, 98.0]
         (permanently blocking Filipe's ~103 FGA / 19.3 REB inflation bug)
      3. sum_i(PTS_i,w) == TeamPTS_w AND PTS_i,w == 2*(FGM_i,w - 3PM_i,w) + 3*3PM_i,w + FTM_i,w
      4. sum_i(AST_i,w) <= TeamFGM_w
      5. sum_i(REB_i,w) == TeamREB_w AND REB_i,w == OREB_i,w + DREB_i,w
      6. 3PM_i,w <= FGM_i,w
    """
    norm = _normalize_sim_worlds(sim_worlds)
    n_worlds = int(norm["n_worlds"])
    n_ot = norm["n_ot"]
    expected_min = 240.0 + 25.0 * n_ot

    if np.any(n_ot < -tol):
        raise NbaConservationError("Negative N_OT count detected")

    side_reports: Dict[str, Any] = {}
    max_errors: Dict[str, float] = {}

    for side_key in ("home", "away"):
        side = norm[side_key]
        arr = side["arrays"]

        for stat_name, mat in arr.items():
            if float(np.min(mat)) < -tol:
                raise NbaConservationError(
                    f"{side_key}.{stat_name} contains negative values (min={float(np.min(mat)):.6g})"
                )

        # 1. Minutes conservation: sum(MIN_i,w) == 240 + 25 * N_OT,w
        min_sum = np.sum(arr["min"], axis=1)
        min_err = float(np.max(np.abs(min_sum - expected_min)))
        if min_err >= tol:
            worst_w = int(np.argmax(np.abs(min_sum - expected_min)))
            raise NbaConservationError(
                f"{side_key} MIN conservation failed at world {worst_w}: "
                f"sum(MIN)={min_sum[worst_w]:.6f} vs expected={expected_min[worst_w]:.6f} "
                f"(max_abs_err={min_err:.6g} >= {tol})"
            )

        # 2. FGA conservation + Filipe Table 5.21 modern NBA FGA norm [78.0, 98.0]
        fga_sum = np.sum(arr["fga"], axis=1)
        fga_err = float(np.max(np.abs(fga_sum - side["team_fga"])))
        if fga_err >= tol:
            worst_w = int(np.argmax(np.abs(fga_sum - side["team_fga"])))
            raise NbaConservationError(
                f"{side_key} FGA conservation failed at world {worst_w}: "
                f"sum(FGA)={fga_sum[worst_w]:.6f} vs TeamFGA={side['team_fga'][worst_w]:.6f} "
                f"(max_abs_err={fga_err:.6g} >= {tol})"
            )
        mean_team_fga = float(np.mean(side["team_fga"]))
        if not (fga_norm_band[0] <= mean_team_fga <= fga_norm_band[1]):
            raise NbaConservationError(
                f"{side_key} mean TeamFGA={mean_team_fga:.4f} violates Filipe Table 5.21 "
                f"modern NBA norm [{fga_norm_band[0]}, {fga_norm_band[1]}] "
                "(blocks ~103 FGA / 19.3 REB inflation defect)"
            )

        # 3. PTS identity & team sum conservation
        expected_player_pts = (
            2.0 * (arr["fgm"] - arr["fg3m"]) + 3.0 * arr["fg3m"] + arr["ftm"]
        )
        pts_identity_err = float(np.max(np.abs(arr["pts"] - expected_player_pts)))
        if pts_identity_err >= tol:
            raise NbaConservationError(
                f"{side_key} player PTS identity violated: "
                f"PTS != 2*(FGM-3PM)+3*3PM+FTM (max_abs_err={pts_identity_err:.6g} >= {tol})"
            )
        pts_sum = np.sum(arr["pts"], axis=1)
        pts_sum_err = float(np.max(np.abs(pts_sum - side["team_pts"])))
        if pts_sum_err >= tol:
            worst_w = int(np.argmax(np.abs(pts_sum - side["team_pts"])))
            raise NbaConservationError(
                f"{side_key} team PTS conservation failed at world {worst_w}: "
                f"sum(PTS)={pts_sum[worst_w]:.6f} vs TeamPTS={side['team_pts'][worst_w]:.6f} "
                f"(max_abs_err={pts_sum_err:.6g} >= {tol})"
            )

        # 4. AST <= TeamFGM conservation
        ast_sum = np.sum(arr["ast"], axis=1)
        ast_excess = float(np.max(ast_sum - side["team_fgm"]))
        if ast_excess >= tol:
            worst_w = int(np.argmax(ast_sum - side["team_fgm"]))
            raise NbaConservationError(
                f"{side_key} AST conservation failed at world {worst_w}: "
                f"sum(AST)={ast_sum[worst_w]:.6f} > TeamFGM={side['team_fgm'][worst_w]:.6f}"
            )

        # 5. REB identity (OREB + DREB) & team sum conservation
        reb_identity_err = float(np.max(np.abs(arr["reb"] - (arr["oreb"] + arr["dreb"]))))
        if reb_identity_err >= tol:
            raise NbaConservationError(
                f"{side_key} player REB identity violated: "
                f"REB != OREB+DREB (max_abs_err={reb_identity_err:.6g} >= {tol})"
            )
        reb_sum = np.sum(arr["reb"], axis=1)
        reb_sum_err = float(np.max(np.abs(reb_sum - side["team_reb"])))
        if reb_sum_err >= tol:
            worst_w = int(np.argmax(np.abs(reb_sum - side["team_reb"])))
            raise NbaConservationError(
                f"{side_key} team REB conservation failed at world {worst_w}: "
                f"sum(REB)={reb_sum[worst_w]:.6f} vs TeamREB={side['team_reb'][worst_w]:.6f} "
                f"(max_abs_err={reb_sum_err:.6g} >= {tol})"
            )

        # 6. 3PM <= FGM
        fg3m_excess = float(np.max(arr["fg3m"] - arr["fgm"]))
        if fg3m_excess >= tol:
            raise NbaConservationError(
                f"{side_key} 3PM <= FGM violated (max excess={fg3m_excess:.6g} >= {tol})"
            )

        # Quarter + OT points conservation
        q_total = np.sum(side["q_pts"], axis=1) + side["ot_pts"]
        q_err = float(np.max(np.abs(q_total - side["team_pts"])))
        if q_err >= tol:
            raise NbaConservationError(
                f"{side_key} quarter+OT points sum != TeamPTS (max_abs_err={q_err:.6g})"
            )

        mean_reb = float(np.mean(side["team_reb"]))
        max_player_mean_reb = float(np.max(np.mean(arr["reb"], axis=0)))

        side_reports[side_key] = {
            "team_abbr": side["team_abbr"],
            "n_players": len(side["players"]),
            "mean_team_fga": round(mean_team_fga, 4),
            "mean_team_pts": round(float(np.mean(side["team_pts"])), 4),
            "mean_team_reb": round(mean_reb, 4),
            "max_player_mean_reb": round(max_player_mean_reb, 4),
            "max_abs_errors": {
                "min_sum_err": min_err,
                "fga_sum_err": fga_err,
                "pts_sum_err": pts_sum_err,
                "pts_identity_err": pts_identity_err,
                "ast_vs_fgm_max_excess": max(0.0, ast_excess),
                "reb_sum_err": reb_sum_err,
                "reb_identity_err": reb_identity_err,
                "fg3m_vs_fgm_max_excess": max(0.0, fg3m_excess),
                "quarter_sum_err": q_err,
            },
        }
        for ek, ev in side_reports[side_key]["max_abs_errors"].items():
            max_errors[f"{side_key}_{ek}"] = ev

    if norm["home"]["has_explicit_first_basket"] or norm["away"]["has_explicit_first_basket"]:
        fb_total = np.sum(norm["home"]["optional_arrays"]["first_basket"], axis=1) + np.sum(
            norm["away"]["optional_arrays"]["first_basket"], axis=1
        )
        fb_err = float(np.max(np.abs(fb_total - 1.0)))
        if fb_err >= tol:
            raise NbaConservationError(
                f"FIRST_BASKET conservation failed across teams: max_abs_err={fb_err:.6g}"
            )
        max_errors["first_basket_sum_err"] = fb_err

    overall_max_err = max(max_errors.values()) if max_errors else 0.0
    return {
        "passed": True,
        "audit_standard": "Filipe_Table_5_21_Exact_World_Conservation",
        "n_worlds": n_worlds,
        "ot_world_rate": round(float(np.mean(n_ot > 0.0)), 6),
        "tolerance": tol,
        "overall_max_abs_err": overall_max_err,
        "fga_norm_band": [fga_norm_band[0], fga_norm_band[1]],
        "filipe_103_fga_19_3_reb_defect_blocked": True,
        "sides": side_reports,
    }


def evaluate_nba_prop_survival_nba02(
    base_samples: np.ndarray,
    line: float,
    pace_ratio: float = 1.0,
    matchup_ratio: float = 1.0,
    minutes_ratio: float = 1.0,
    dispersion_k: Optional[float] = None,
    is_binary_event: bool = False,
) -> Dict[str, Any]:
    """
    Trap-Blocker #11 (NBA-02 Dimensional Law):
      Scale expected count mu (and dispersion k) FIRST for pace/matchup/minutes,
      THEN evaluate survival probability P(Y > L). NEVER multiply probability P by ratio.
    """
    arr = np.asarray(base_samples, dtype=np.float64)
    if arr.ndim != 1 or len(arr) == 0:
        raise ValueError("base_samples must be a non-empty 1D array")
    for name, r in (
        ("pace_ratio", pace_ratio),
        ("matchup_ratio", matchup_ratio),
        ("minutes_ratio", minutes_ratio),
    ):
        if not math.isfinite(r) or r <= 0.0:
            raise ValueError(f"{name} must be finite and > 0, got {r}")

    mu_base = float(np.mean(arr))
    var_base = float(np.var(arr, ddof=1)) if len(arr) > 1 else mu_base
    scale_factor = float(pace_ratio * matchup_ratio * minutes_ratio)

    if is_binary_event:
        # Bounded indicator in {0, 1}: scale odds/logit or preserve conserved frequency in [0, 1]
        p_base = float(np.clip(mu_base, 1e-6, 1.0 - 1e-6))
        if abs(scale_factor - 1.0) < 1e-12:
            p_over = float(np.mean(arr > line))
        else:
            logit_scaled = math.log(p_base / (1.0 - p_base)) + math.log(scale_factor)
            p_over = 1.0 / (1.0 + math.exp(-logit_scaled))
        p_push = 0.0
        p_under = float(max(0.0, 1.0 - p_over))
        return {
            "method": "NBA02_BINARY_LOGIT_BOUNDED",
            "mu_base": round(mu_base, 6),
            "mu_scaled": round(p_over, 6),
            "dispersion_k_base": None,
            "dispersion_k_scaled": None,
            "scale_factor": round(scale_factor, 6),
            "line": float(line),
            "p_over": round(p_over, 6),
            "p_under": round(p_under, 6),
            "p_push": 0.0,
            "naive_prob_multiplication_avoided": True,
        }

    # Estimate base NB dispersion k_0 from method of moments: Var(Y) = mu + mu^2 / k
    if dispersion_k is not None:
        k_base = float(max(0.25, dispersion_k))
    else:
        excess_var = var_base - mu_base
        if excess_var > 1e-6 and mu_base > 1e-6:
            k_base = float(max(0.25, (mu_base * mu_base) / excess_var))
        else:
            k_base = 1e6

    mu_scaled = float(max(1e-9, mu_base * scale_factor))
    # Dispersion scales cleanly with exposure square root so Fano factor remains coherent
    k_scaled = float(max(0.25, k_base * math.sqrt(minutes_ratio * pace_ratio)))

    if abs(scale_factor - 1.0) < 1e-12:
        p_over = float(np.mean(arr > line))
        p_under = float(np.mean(arr < line))
        p_push = float(np.mean(arr == line))
        method = "CONSERVED_EMPIRICAL_10K_WORLDS"
    else:
        cutoff = math.floor(line + 1e-12)
        if k_scaled >= 1e5:
            p_over = float(sp_stats.poisson.sf(cutoff, mu_scaled))
            p_under = float(sp_stats.poisson.cdf(cutoff - 1, mu_scaled)) if line == cutoff else 1.0 - p_over
            p_push = float(sp_stats.poisson.pmf(cutoff, mu_scaled)) if abs(line - cutoff) < 1e-9 else 0.0
        else:
            nb_p = k_scaled / (k_scaled + mu_scaled)
            p_over = float(sp_stats.nbinom.sf(cutoff, k_scaled, nb_p))
            if abs(line - cutoff) < 1e-9:
                p_push = float(sp_stats.nbinom.pmf(cutoff, k_scaled, nb_p))
                p_under = float(max(0.0, 1.0 - p_over - p_push))
            else:
                p_push = 0.0
                p_under = float(max(0.0, 1.0 - p_over))
        method = "NBA02_DIMENSIONAL_MU_K_THEN_SURVIVAL"

    return {
        "method": method,
        "mu_base": round(mu_base, 6),
        "mu_scaled": round(mu_scaled, 6),
        "dispersion_k_base": round(k_base, 6),
        "dispersion_k_scaled": round(k_scaled, 6),
        "scale_factor": round(scale_factor, 6),
        "line": float(line),
        "p_over": round(float(np.clip(p_over, 0.0, 1.0)), 6),
        "p_under": round(float(np.clip(p_under, 0.0, 1.0)), 6),
        "p_push": round(float(np.clip(p_push, 0.0, 1.0)), 6),
        "naive_prob_multiplication_avoided": True,
    }


def evaluate_heavy_juice_firewall(
    american_odds: Optional[float | int],
    alt_candidates: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Enforce Heavy-Juice Firewall: any odds <= -250 (-250 / -300+) is rejected
    with PASS_HEAVY_JUICE_FIREWALL and publishAllowed=False; recommends nearest
    playable alt line (> -250) when supplied or PASS.
    """
    if american_odds is None or isinstance(american_odds, bool):
        return {
            "heavy_juice_rejected": True,
            "reason": "MISSING_PRICE",
            "decision": "PASS_NO_TWO_SIDED_MARKET_PRICE",
            "publishAllowed": False,
            "alt_line_recommendation": None,
        }

    price = float(american_odds)
    if price <= float(HEAVY_JUICE_MAX_PRICE):
        playable_alt = None
        if alt_candidates:
            valid = [
                dict(c)
                for c in alt_candidates
                if c.get("odds") is not None and float(c["odds"]) > float(HEAVY_JUICE_MAX_PRICE)
            ]
            if valid:
                # Choose playable alt line closest to even money (-110)
                valid.sort(key=lambda c: abs(float(c["odds"]) + 110.0))
                playable_alt = valid[0]
        return {
            "heavy_juice_rejected": True,
            "reason": f"PRICE_{int(round(price))}_WORSE_THAN_MINUS_250_THRESHOLD",
            "decision": "PASS_HEAVY_JUICE_FIREWALL",
            "publishAllowed": False,
            "alt_line_recommendation": playable_alt if playable_alt is not None else "PASS",
        }

    return {
        "heavy_juice_rejected": False,
        "reason": "WITHIN_JUICE_THRESHOLD",
        "decision": "PRICE_ELIGIBLE",
        "publishAllowed": True,
        "alt_line_recommendation": None,
    }


def american_odds_expected_value(p_win: float, american_odds: float | int, p_push: float = 0.0) -> float:
    """Compute exact expected value per 1 unit staked."""
    price = float(american_odds)
    if price < 0.0:
        win_profit = 100.0 / (-price)
    else:
        win_profit = price / 100.0
    p_loss = max(0.0, 1.0 - p_win - p_push)
    return float(p_win * win_profit - p_loss)


def compute_integer_conviction(
    edge: float,
    p_model: float,
    qualification_tier: str = "PRIMARY_ALPHA",
    max_cap: int = MAX_OFFICIAL_CONVICTION,
) -> Dict[str, Any]:
    """
    Format conviction strictly as an integer XX/100 (capped at 78/100).
    Never outputs '%' confidence badges.
    """
    if edge <= 0.0:
        score = max(25, int(round(50.0 + edge * 200.0)))
    else:
        raw_score = 54.0 + edge * 220.0 + max(0.0, p_model - 0.50) * 14.0
        if qualification_tier == "SECONDARY_MONITOR":
            raw_score = min(raw_score, 66.0)
        elif qualification_tier == "KILL_SWITCH_READY":
            raw_score = min(raw_score, 58.0)
        score = int(round(raw_score))
    score = max(1, min(int(max_cap), score))
    return {
        "conviction_score": score,
        "conviction_badge": f"{score}/100",
        "conviction_cap": int(max_cap),
    }


def _evaluate_two_sided_market_offer(
    p_side_a: float,
    p_side_b: float,
    odds_a: Optional[float | int],
    odds_b: Optional[float | int],
    side_a_label: str,
    side_b_label: str,
    qualification_tier: str = "PRIMARY_ALPHA",
    oos_bets_count: int = 250,
    oos_clv: float = 0.018,
    alt_candidates: Optional[Sequence[Dict[str, Any]]] = None,
    p_push: float = 0.0,
) -> Dict[str, Any]:
    """Evaluate two-sided market offer through devig, heavy-juice firewall, and Stage-5 gates."""
    if odds_a is None or odds_b is None:
        return {
            "two_sided_verified": False,
            "odds_a": odds_a,
            "odds_b": odds_b,
            "selected_side": side_a_label if p_side_a >= p_side_b else side_b_label,
            "selected_odds": None,
            "p_model": round(max(p_side_a, p_side_b), 6),
            "p_market_fair": None,
            "edge": None,
            "ev_pct": None,
            "decision": "PASS_NO_TWO_SIDED_MARKET_PRICE",
            "publishAllowed": False,
            "heavy_juice_rejected": False,
            "alt_line_recommendation": None,
            **compute_integer_conviction(0.0, max(p_side_a, p_side_b), qualification_tier),
        }

    # Conditional non-push win probability for fair comparison against two-way line
    denom_non_push = max(1e-9, 1.0 - p_push)
    p_cond_a = float(np.clip(p_side_a / denom_non_push, 0.0, 1.0))
    p_cond_b = float(np.clip(p_side_b / denom_non_push, 0.0, 1.0))

    devig = devig_two_way_american(odds_a, odds_b, method="shin")
    fair_a = float(devig["fair_prob_a"])
    fair_b = float(devig["fair_prob_b"])

    edge_a = p_cond_a - fair_a
    edge_b = p_cond_b - fair_b

    if edge_a >= edge_b:
        sel_side = side_a_label
        sel_odds = float(odds_a)
        sel_p_model = p_cond_a
        sel_p_raw = p_side_a
        sel_fair = fair_a
        sel_edge = edge_a
    else:
        sel_side = side_b_label
        sel_odds = float(odds_b)
        sel_p_model = p_cond_b
        sel_p_raw = p_side_b
        sel_fair = fair_b
        sel_edge = edge_b

    ev = american_odds_expected_value(sel_p_raw, sel_odds, p_push=p_push)
    conv = compute_integer_conviction(sel_edge, sel_p_model, qualification_tier=qualification_tier)

    # 1. Heavy-Juice Firewall FIRST (checks selected side and rejects <= -250)
    juice_check = evaluate_heavy_juice_firewall(sel_odds, alt_candidates=alt_candidates)
    if juice_check["heavy_juice_rejected"]:
        return {
            "two_sided_verified": True,
            "odds_a": float(odds_a),
            "odds_b": float(odds_b),
            "overround": devig["overround"],
            "selected_side": sel_side,
            "selected_odds": sel_odds,
            "p_model": round(sel_p_model, 6),
            "p_market_fair": round(sel_fair, 6),
            "edge": round(sel_edge, 6),
            "ev_pct": round(ev * 100.0, 3),
            "decision": "PASS_HEAVY_JUICE_FIREWALL",
            "publishAllowed": False,
            "heavy_juice_rejected": True,
            "alt_line_recommendation": juice_check["alt_line_recommendation"],
            **conv,
        }

    # 2. Stage-5 divergence quarantine (>12% edge) & min edge floor (+3.5%)
    if sel_edge > STAGE5_EDGE_QUARANTINE_MAX:
        decision = "PASS_MODEL_DIVERGENCE_AUDIT"
        publish_allowed = False
    elif sel_edge < STAGE5_EDGE_MIN or ev <= 0.0:
        decision = "PASS"
        publish_allowed = False
    elif qualification_tier != "PRIMARY_ALPHA" and (oos_bets_count < 200 or oos_clv <= 0.0):
        decision = "PASS_TRAP_BLOCKER_1_OOS_PENDING"
        publish_allowed = False
    else:
        decision = "QUALIFIED_CANDIDATE"
        publish_allowed = True

    return {
        "two_sided_verified": True,
        "odds_a": float(odds_a),
        "odds_b": float(odds_b),
        "overround": devig["overround"],
        "selected_side": sel_side,
        "selected_odds": sel_odds,
        "p_model": round(sel_p_model, 6),
        "p_market_fair": round(sel_fair, 6),
        "edge": round(sel_edge, 6),
        "ev_pct": round(ev * 100.0, 3),
        "decision": decision,
        "publishAllowed": publish_allowed,
        "heavy_juice_rejected": False,
        "alt_line_recommendation": None,
        **conv,
    }


def _prob_to_fair_american(prob: float) -> int:
    p = float(np.clip(prob, 0.01, 0.99))
    if p >= 0.5:
        return int(round(-100.0 * p / (1.0 - p)))
    return int(round(100.0 * (1.0 - p) / p))


def _summary_quantiles(arr: np.ndarray) -> Dict[str, float]:
    return {
        "mean": round(float(np.mean(arr)), 3),
        "sd": round(float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0, 3),
        "p10": round(float(np.quantile(arr, 0.10)), 2),
        "p25": round(float(np.quantile(arr, 0.25)), 2),
        "p50": round(float(np.quantile(arr, 0.50)), 2),
        "p75": round(float(np.quantile(arr, 0.75)), 2),
        "p90": round(float(np.quantile(arr, 0.90)), 2),
    }


def build_period_derivatives(
    norm_worlds: Dict[str, Any],
    market_lines: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Build Period Derivatives across FULL, 1Q, 2Q, 3Q, 4Q, 1H, 2H from conserved
    10k-world arrays: spread, total, moneyline, home/away team total, win probs,
    and integer conviction <= 78/100.
    """
    home = norm_worlds["home"]
    away = norm_worlds["away"]
    home_abbr = home["team_abbr"]
    away_abbr = away["team_abbr"]
    period_markets = (market_lines or {}).get("periods", {})

    periods_out: Dict[str, Any] = {}
    for period in PERIOD_DERIVATIVES:
        if period == "FULL":
            h_pts = home["team_pts"]
            a_pts = away["team_pts"]
        elif period == "1Q":
            h_pts = home["q_pts"][:, 0]
            a_pts = away["q_pts"][:, 0]
        elif period == "2Q":
            h_pts = home["q_pts"][:, 1]
            a_pts = away["q_pts"][:, 1]
        elif period == "3Q":
            h_pts = home["q_pts"][:, 2]
            a_pts = away["q_pts"][:, 2]
        elif period == "4Q":
            h_pts = home["q_pts"][:, 3]
            a_pts = away["q_pts"][:, 3]
        elif period == "1H":
            h_pts = home["q_pts"][:, 0] + home["q_pts"][:, 1]
            a_pts = away["q_pts"][:, 0] + away["q_pts"][:, 1]
        elif period == "2H":
            h_pts = home["q_pts"][:, 2] + home["q_pts"][:, 3] + home["ot_pts"]
            a_pts = away["q_pts"][:, 2] + away["q_pts"][:, 3] + away["ot_pts"]
        else:
            continue

        total_pts = h_pts + a_pts
        margin_home = h_pts - a_pts
        p_home_win = float(np.mean(h_pts > a_pts))
        p_away_win = float(np.mean(a_pts > h_pts))
        p_tie = float(np.mean(h_pts == a_pts))
        non_tie = max(1e-9, 1.0 - p_tie)

        mkt_p = period_markets.get(period, {})

        # Spread (home_spread convention: e.g. +8.0 means home + 8.0 > away)
        spread_line = float(
            mkt_p.get("home_spread", round(-float(np.mean(margin_home)) * 2.0) / 2.0)
        )
        p_home_cover = float(np.mean((margin_home + spread_line) > 0.0))
        p_away_cover = float(np.mean((margin_home + spread_line) < 0.0))
        p_spread_push = float(np.mean((margin_home + spread_line) == 0.0))
        spread_eval = _evaluate_two_sided_market_offer(
            p_side_a=p_home_cover,
            p_side_b=p_away_cover,
            odds_a=mkt_p.get("spread_home_odds"),
            odds_b=mkt_p.get("spread_away_odds"),
            side_a_label=f"{home_abbr} {spread_line:+.1f}",
            side_b_label=f"{away_abbr} {-spread_line:+.1f}",
            qualification_tier="PRIMARY_ALPHA",
            p_push=p_spread_push,
            alt_candidates=mkt_p.get("spread_alt_lines"),
        )
        spread_eval["line"] = spread_line
        spread_eval["projected_home_margin"] = round(float(np.mean(margin_home)), 3)

        # Total
        total_line = float(
            mkt_p.get("total_line", round(float(np.mean(total_pts)) * 2.0) / 2.0)
        )
        p_tot_over = float(np.mean(total_pts > total_line))
        p_tot_under = float(np.mean(total_pts < total_line))
        p_tot_push = float(np.mean(total_pts == total_line))
        total_eval = _evaluate_two_sided_market_offer(
            p_side_a=p_tot_over,
            p_side_b=p_tot_under,
            odds_a=mkt_p.get("total_over_odds"),
            odds_b=mkt_p.get("total_under_odds"),
            side_a_label=f"OVER {total_line:.1f}",
            side_b_label=f"UNDER {total_line:.1f}",
            qualification_tier="PRIMARY_ALPHA",
            p_push=p_tot_push,
            alt_candidates=mkt_p.get("total_alt_lines"),
        )
        total_eval["line"] = total_line
        total_eval["projected_total"] = round(float(np.mean(total_pts)), 3)

        # Moneyline (2-way DNB for quarters/halves with tie push)
        ml_eval = _evaluate_two_sided_market_offer(
            p_side_a=p_home_win,
            p_side_b=p_away_win,
            odds_a=mkt_p.get("ml_home_odds"),
            odds_b=mkt_p.get("ml_away_odds"),
            side_a_label=f"{home_abbr} ML",
            side_b_label=f"{away_abbr} ML",
            qualification_tier="PRIMARY_ALPHA",
            p_push=p_tie,
            alt_candidates=mkt_p.get("ml_alt_lines"),
        )
        ml_eval["fair_home_ml"] = _prob_to_fair_american(p_home_win / non_tie)
        ml_eval["fair_away_ml"] = _prob_to_fair_american(p_away_win / non_tie)

        # Home & Away Team Totals
        h_tt_line = float(
            mkt_p.get("home_team_total", round(float(np.mean(h_pts)) * 2.0) / 2.0)
        )
        h_tt_eval = _evaluate_two_sided_market_offer(
            p_side_a=float(np.mean(h_pts > h_tt_line)),
            p_side_b=float(np.mean(h_pts < h_tt_line)),
            odds_a=mkt_p.get("home_team_total_over_odds"),
            odds_b=mkt_p.get("home_team_total_under_odds"),
            side_a_label=f"{home_abbr} TT OVER {h_tt_line:.1f}",
            side_b_label=f"{home_abbr} TT UNDER {h_tt_line:.1f}",
            qualification_tier="PRIMARY_ALPHA",
            p_push=float(np.mean(h_pts == h_tt_line)),
        )
        h_tt_eval["line"] = h_tt_line
        h_tt_eval["projected_team_total"] = round(float(np.mean(h_pts)), 3)

        a_tt_line = float(
            mkt_p.get("away_team_total", round(float(np.mean(a_pts)) * 2.0) / 2.0)
        )
        a_tt_eval = _evaluate_two_sided_market_offer(
            p_side_a=float(np.mean(a_pts > a_tt_line)),
            p_side_b=float(np.mean(a_pts < a_tt_line)),
            odds_a=mkt_p.get("away_team_total_over_odds"),
            odds_b=mkt_p.get("away_team_total_under_odds"),
            side_a_label=f"{away_abbr} TT OVER {a_tt_line:.1f}",
            side_b_label=f"{away_abbr} TT UNDER {a_tt_line:.1f}",
            qualification_tier="PRIMARY_ALPHA",
            p_push=float(np.mean(a_pts == a_tt_line)),
        )
        a_tt_eval["line"] = a_tt_line
        a_tt_eval["projected_team_total"] = round(float(np.mean(a_pts)), 3)

        rationale = assert_public_basketball_copy(
            f"{period} matchup projects {away_abbr} {float(np.mean(a_pts)):.1f} at "
            f"{home_abbr} {float(np.mean(h_pts)):.1f} (total {float(np.mean(total_pts)):.1f}).",
            field_name=f"period_{period}_rationale",
        )

        periods_out[period] = {
            "period": period,
            "home_mean_pts": round(float(np.mean(h_pts)), 3),
            "away_mean_pts": round(float(np.mean(a_pts)), 3),
            "total_quantiles": _summary_quantiles(total_pts),
            "margin_home_quantiles": _summary_quantiles(margin_home),
            "home_win_prob": round(p_home_win, 6),
            "away_win_prob": round(p_away_win, 6),
            "tie_prob": round(p_tie, 6),
            "markets": {
                "spread": spread_eval,
                "total": total_eval,
                "moneyline": ml_eval,
                "home_team_total": h_tt_eval,
                "away_team_total": a_tt_eval,
            },
            "public_rationale": rationale,
        }

    return periods_out


def _extract_player_family_samples(
    side_arrays: Dict[str, np.ndarray],
    optional_arrays: Dict[str, np.ndarray],
    p_idx: int,
) -> Dict[str, np.ndarray]:
    pts = side_arrays["pts"][:, p_idx]
    reb = side_arrays["reb"][:, p_idx]
    ast = side_arrays["ast"][:, p_idx]
    fg3m = side_arrays["fg3m"][:, p_idx]
    stl = side_arrays["stl"][:, p_idx]
    blk = side_arrays["blk"][:, p_idx]
    tov = side_arrays["tov"][:, p_idx]
    oreb = side_arrays["oreb"][:, p_idx]
    dreb = side_arrays["dreb"][:, p_idx]

    cats_ge10 = (
        (pts >= 10.0).astype(np.int32)
        + (reb >= 10.0).astype(np.int32)
        + (ast >= 10.0).astype(np.int32)
        + (stl >= 10.0).astype(np.int32)
        + (blk >= 10.0).astype(np.int32)
    )

    return {
        "PTS": pts,
        "REB": reb,
        "AST": ast,
        "3PM": fg3m,
        "STL": stl,
        "BLK": blk,
        "STOCKS": optional_arrays["stocks"][:, p_idx] if "stocks" in optional_arrays else (stl + blk),
        "TOV": tov,
        "OREB": oreb,
        "DREB": dreb,
        "PRA": optional_arrays["pra"][:, p_idx] if "pra" in optional_arrays else (pts + reb + ast),
        "PR": optional_arrays["pr"][:, p_idx] if "pr" in optional_arrays else (pts + reb),
        "PA": optional_arrays["pa"][:, p_idx] if "pa" in optional_arrays else (pts + ast),
        "RA": optional_arrays["ra"][:, p_idx] if "ra" in optional_arrays else (reb + ast),
        "DD": optional_arrays["dd"][:, p_idx] if "dd" in optional_arrays else (cats_ge10 >= 2).astype(np.float64),
        "TD": optional_arrays["td"][:, p_idx] if "td" in optional_arrays else (cats_ge10 >= 3).astype(np.float64),
        "1Q_PTS": optional_arrays["q1_pts"][:, p_idx],
        "1Q_REB": optional_arrays["q1_reb"][:, p_idx],
        "1Q_AST": optional_arrays["q1_ast"][:, p_idx],
        "1H_PTS": optional_arrays["h1_pts"][:, p_idx],
        "FIRST_BASKET": optional_arrays["first_basket"][:, p_idx],
    }


def _default_half_line(samples: np.ndarray, family: str) -> float:
    if family in ("DD", "TD", "FIRST_BASKET"):
        return 0.5
    med = float(np.median(samples))
    if med < 0.5:
        return 0.5
    return float(math.floor(med) + 0.5)


def build_nba_prop_board(
    norm_worlds: Dict[str, Any],
    market_lines: Optional[Dict[str, Any]] = None,
    scaling_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Build all 20 NBA prop families directly from conserved player world arrays,
    enforcing Trap-Blocker #11 (NBA-02 dimensional mu/k scaling before survival),
    Trap-Blocker #1 (BettingPros 33,661 selectivity tiers), and Heavy-Juice Firewall.
    """
    prop_quotes = (market_lines or {}).get("props", {})
    oos_ledger_stats = (market_lines or {}).get("oos_family_stats", {})
    scaling_map = (scaling_context or {}).get("players", {})
    global_pace_ratio = float((scaling_context or {}).get("pace_ratio", 1.0))

    offers: List[Dict[str, Any]] = []
    family_counts: Dict[str, int] = {fam: 0 for fam in NBA_PROP_FAMILIES}
    tier_counts: Dict[str, int] = {
        "PRIMARY_ALPHA": 0,
        "SECONDARY_MONITOR": 0,
        "KILL_SWITCH_READY": 0,
    }
    heavy_juice_rejected_count = 0
    qualified_count = 0

    for side_key in ("home", "away"):
        side = norm_worlds[side_key]
        arr = side["arrays"]
        opt = side["optional_arrays"]
        for p_idx, pmeta in enumerate(side["players"]):
            pname = pmeta["player_name"]
            # Build all 20 families for starters + top rotation players (or any quoted player)
            mean_min = float(np.mean(arr["min"][:, p_idx]))
            player_quotes = prop_quotes.get(pname, {})
            if not pmeta["starter"] and mean_min < 20.0 and not player_quotes:
                continue

            fam_samples = _extract_player_family_samples(arr, opt, p_idx)
            p_scale = scaling_map.get(pname, {})
            pace_r = float(p_scale.get("pace_ratio", global_pace_ratio))
            matchup_r = float(p_scale.get("matchup_ratio", 1.0))
            minutes_r = float(p_scale.get("minutes_ratio", 1.0))

            for family in NBA_PROP_FAMILIES:
                samples = fam_samples[family]
                tier_spec = PROP_FAMILY_QUALIFICATION_TIERS[family]
                tier = tier_spec["tier"]
                oos_fam = oos_ledger_stats.get(family, {})
                oos_bets = int(oos_fam.get("oos_bets", 250 if tier == "PRIMARY_ALPHA" else 0))
                oos_clv = float(oos_fam.get("oos_clv", 0.018 if tier == "PRIMARY_ALPHA" else 0.0))

                quote = player_quotes.get(family, {})
                line = float(quote.get("line", _default_half_line(samples, family)))
                is_binary = family in ("DD", "TD", "FIRST_BASKET")
                surv = evaluate_nba_prop_survival_nba02(
                    base_samples=samples,
                    line=line,
                    pace_ratio=float(quote.get("pace_ratio", pace_r)),
                    matchup_ratio=float(quote.get("matchup_ratio", matchup_r)),
                    minutes_ratio=float(quote.get("minutes_ratio", minutes_r)),
                    is_binary_event=is_binary,
                )

                eval_res = _evaluate_two_sided_market_offer(
                    p_side_a=surv["p_over"],
                    p_side_b=surv["p_under"],
                    odds_a=quote.get("over_odds"),
                    odds_b=quote.get("under_odds"),
                    side_a_label=f"OVER {line}",
                    side_b_label=f"UNDER {line}",
                    qualification_tier=tier,
                    oos_bets_count=oos_bets,
                    oos_clv=oos_clv,
                    alt_candidates=quote.get("alt_lines"),
                    p_push=surv["p_push"],
                )

                if eval_res["heavy_juice_rejected"]:
                    heavy_juice_rejected_count += 1
                if eval_res["publishAllowed"]:
                    qualified_count += 1

                family_counts[family] += 1
                tier_counts[tier] += 1

                if is_binary:
                    rationale = assert_public_basketball_copy(
                        f"{pname} ({side['team_abbr']}) {family} projects at fair {eval_res['p_model']:.3f} rate.",
                        field_name="prop_rationale",
                    )
                else:
                    rationale = assert_public_basketball_copy(
                        f"{pname} ({side['team_abbr']}) projects {surv['mu_scaled']:.1f} {family} vs line {line}.",
                        field_name="prop_rationale",
                    )

                offers.append(
                    {
                        "player_name": pname,
                        "team": side["team_abbr"],
                        "side": side_key,
                        "starter": pmeta["starter"],
                        "mean_minutes": round(mean_min, 2),
                        "prop_family": family,
                        "qualification_tier": tier,
                        "oos_gate_status": (
                            "OOS_CLEARED"
                            if (tier == "PRIMARY_ALPHA" or (oos_bets >= 200 and oos_clv > 0.0))
                            else "PENDING_OOS_200_AND_POSITIVE_CLV"
                        ),
                        "line": line,
                        "is_binary_event": is_binary,
                        "nba02_survival": surv,
                        "market_evaluation": eval_res,
                        "public_rationale": rationale,
                    }
                )

    return {
        "prop_families_supported": list(NBA_PROP_FAMILIES),
        "prop_families_count": len(NBA_PROP_FAMILIES),
        "total_prop_offers": len(offers),
        "family_offer_counts": family_counts,
        "qualification_tier_counts": tier_counts,
        "heavy_juice_rejected_count": heavy_juice_rejected_count,
        "qualified_publishable_count": qualified_count,
        "trap_blocker_1_selectivity_benchmark": "BettingPros_33661_props_REB_plus_3.84pct_PTS_plus_2.50pct",
        "offers": offers,
    }


def _select_top_sgp_legs(norm_worlds: Dict[str, Any]) -> Tuple[List[str], np.ndarray, List[Dict[str, str]]]:
    """
    Select 5 canonical correlated same-game legs from conserved 10k worlds:
      1. Away Team Total (`away_team_total`)
      2. Away Primary Scorer PTS (`away_star_pts`)
      3. Away Primary Creator AST (`away_star_ast`)
      4. Away Anchor REB (`away_star_reb`)
      5. Away Secondary Wing 3PM (`away_wing_3pm`)
    """
    away = norm_worlds["away"]
    arr = away["arrays"]
    players = away["players"]

    mean_pts = np.mean(arr["pts"], axis=0)
    mean_ast = np.mean(arr["ast"], axis=0)
    mean_reb = np.mean(arr["reb"], axis=0)
    mean_3pm = np.mean(arr["fg3m"], axis=0)

    scorer_idx = int(np.argmax(mean_pts))
    creator_idx = int(np.argmax(mean_ast))
    rebounder_idx = int(np.argmax(mean_reb))

    # Pick top 3PM shooter distinct from primary scorer when available
    order_3pm = np.argsort(-mean_3pm)
    wing_idx = int(order_3pm[0])
    for cand in order_3pm:
        if int(cand) != scorer_idx:
            wing_idx = int(cand)
            break

    away_abbr = away["team_abbr"]
    leg_specs = [
        {
            "leg_id": f"{away_abbr}_TEAM_TOTAL",
            "market": "TEAM_TOTAL",
            "entity": away_abbr,
        },
        {
            "leg_id": f"{players[scorer_idx]['player_name']}_PTS",
            "market": "PTS",
            "entity": players[scorer_idx]["player_name"],
        },
        {
            "leg_id": f"{players[creator_idx]['player_name']}_AST",
            "market": "AST",
            "entity": players[creator_idx]["player_name"],
        },
        {
            "leg_id": f"{players[rebounder_idx]['player_name']}_REB",
            "market": "REB",
            "entity": players[rebounder_idx]["player_name"],
        },
        {
            "leg_id": f"{players[wing_idx]['player_name']}_3PM",
            "market": "3PM",
            "entity": players[wing_idx]["player_name"],
        },
    ]

    X = np.column_stack(
        [
            away["team_pts"],
            arr["pts"][:, scorer_idx],
            arr["ast"][:, creator_idx],
            arr["reb"][:, rebounder_idx],
            arr["fg3m"][:, wing_idx],
        ]
    )
    leg_names = [s["leg_id"] for s in leg_specs]
    return leg_names, X, leg_specs


def build_nba_sgp_research_matrix(
    sim_worlds: Any,
    n_bootstrap: int = DEFAULT_BCA_REPLICATIONS,
    bca_max_rows: int = 1000,
    seed: int = 20261202,
) -> Dict[str, Any]:
    """
    Build Nelsen Kendall-tau Copula & B=8000 BCa SGP Research Matrix across top
    same-game prop legs, reusing `intelligence.props.sgp_correlation_estimator`.

    Strictly tagged `PACK_SIM_CORRELATED_SGP_RESEARCH` with `sgp_publish_enabled: False`
    and `publishAllowed: False` per Stage-5 SGP quarantine.
    """
    norm_worlds = (
        sim_worlds
        if isinstance(sim_worlds, dict) and "arrays" in sim_worlds.get("home", {})
        else _normalize_sim_worlds(sim_worlds)
    )
    n_worlds = int(norm_worlds["n_worlds"])
    leg_names, X_full, leg_specs = _select_top_sgp_legs(norm_worlds)

    # Full-N pairwise Nelsen Kendall-tau inversion & tail dependence across all 10k worlds
    nelsen_pairs: Dict[str, Any] = {}
    k = len(leg_names)
    for i in range(k):
        for j in range(i + 1, k):
            pair_key = f"{leg_names[i]}~{leg_names[j]}"
            nelsen_pairs[pair_key] = compute_nelsen_tau_inversion_and_tail_dependence(
                X_full[:, i],
                X_full[:, j],
                pair_name=pair_key,
            )

    with np.errstate(invalid="ignore", divide="ignore"):
        full_corr = np.corrcoef(X_full, rowvar=False)
    full_corr = np.nan_to_num(full_corr, nan=0.0, posinf=0.0, neginf=0.0)
    np.fill_diagonal(full_corr, 1.0)

    multileg_gate = evaluate_nelsen_sgp_multileg_compatibility(
        leg_pairs=nelsen_pairs,
        n_legs=k,
        assembled_corr_matrix=full_corr.tolist(),
    )

    # B=8000 BCa & Hotelling-Jeffreys posterior diagnostics (bounded subsample for runtime)
    if n_worlds > bca_max_rows:
        sample_idx = np.linspace(0, n_worlds - 1, bca_max_rows, dtype=int)
    else:
        sample_idx = np.arange(n_worlds, dtype=int)
    X_bca = X_full[sample_idx]
    row_labels = [f"world_{int(i)}" for i in sample_idx]

    bca_eigenvalue_band, posterior_intervals, casi_anchor_check = (
        compute_sgp_bca_and_posterior_diagnostics(
            X_same_side=X_bca,
            row_labels=row_labels,
            leg_names=leg_names,
            n_bootstrap=int(n_bootstrap),
            seed=int(seed),
        )
    )

    return {
        "research_tag": "PACK_SIM_CORRELATED_SGP_RESEARCH",
        "sgp_publish_enabled": False,
        "publishAllowed": False,
        "decision": "PASS_STAGE5_SGP_QUARANTINE",
        "quarantine_reason": "Stage-5 SGP and parlay outputs quarantined for internal simulation research only.",
        "n_worlds_nelsen_full": n_worlds,
        "n_worlds_bca_slice": int(len(sample_idx)),
        "n_bootstrap": int(n_bootstrap),
        "legs": leg_specs,
        "leg_names": leg_names,
        "full_world_correlation_matrix": [
            [round(float(val), 6) for val in row] for row in full_corr.tolist()
        ],
        "nelsen_tau_inversion_and_tail_dependence": nelsen_pairs,
        "nelsen_multileg_compatibility_gate": multileg_gate,
        "bca_eigenvalue_band": bca_eigenvalue_band,
        "posterior_correlation_intervals": posterior_intervals,
        "casi_ch3_anchor_check": casi_anchor_check,
    }


def _load_default_sample_packet() -> Dict[str, Any]:
    if not SAMPLE_PACKET_PATH.is_file():
        raise FileNotFoundError(f"Missing sample context packet: {SAMPLE_PACKET_PATH}")
    return json.loads(SAMPLE_PACKET_PATH.read_text(encoding="utf-8"))


def _resolve_or_simulate_worlds(
    sim_worlds: Optional[Any],
    game_context: Optional[Dict[str, Any]],
    *,
    n_worlds: int = 10000,
    seed: int = 20261202,
) -> Tuple[Any, str]:
    """
    Use provided `sim_worlds` OR runtime-import `simulate_nba_game_10k_worlds`
    from `intelligence.nba.sim.nba_zero_book_possession_simulator` and call
    `simulate_nba_game_10k_worlds(game_context, n_worlds=n_worlds, seed=seed)`.
    """
    if sim_worlds is not None:
        return sim_worlds, "injected_sim_worlds"

    ctx = game_context if game_context is not None else _load_default_sample_packet()
    sim_mod = importlib.import_module("intelligence.nba.sim.nba_zero_book_possession_simulator")
    sim_fn = getattr(sim_mod, "simulate_nba_game_10k_worlds")
    out = sim_fn(ctx, n_worlds=int(n_worlds), seed=int(seed))
    return out, "simulate_nba_game_10k_worlds"


def build_nba_360_board(
    sim_worlds: Optional[Any] = None,
    game_context: Optional[Dict[str, Any]] = None,
    market_lines: Optional[Dict[str, Any]] = None,
    scaling_context: Optional[Dict[str, Any]] = None,
    n_worlds: int = 10000,
    n_bootstrap: int = DEFAULT_BCA_REPLICATIONS,
    bca_max_rows: int = 1000,
    seed: int = 20261202,
) -> Dict[str, Any]:
    """
    Build complete conserved NBA 360-degree market board:
      1. Exact Filipe Table 5.21 conservation audit (`assert_nba_filipe_conservation`).
      2. Period derivatives (`FULL`, `1Q`, `2Q`, `3Q`, `4Q`, `1H`, `2H`).
      3. All 20 (>= 18) NBA prop families with Trap-Blocker #11 (NBA-02),
         Trap-Blocker #1 (33,661 selectivity), and Heavy-Juice Firewall (<= -250).
      4. Nelsen Kendall-tau & B=8000 BCa SGP research matrix (quarantined).
    """
    raw_worlds, world_source = _resolve_or_simulate_worlds(
        sim_worlds,
        game_context,
        n_worlds=int(n_worlds),
        seed=int(seed),
    )
    conservation_audit = assert_nba_filipe_conservation(raw_worlds)
    norm_worlds = _normalize_sim_worlds(raw_worlds)

    period_derivatives = build_period_derivatives(norm_worlds, market_lines=market_lines)
    prop_board = build_nba_prop_board(
        norm_worlds,
        market_lines=market_lines,
        scaling_context=scaling_context,
    )
    sgp_research = build_nba_sgp_research_matrix(
        norm_worlds,
        n_bootstrap=n_bootstrap,
        bca_max_rows=bca_max_rows,
        seed=seed,
    )

    home_abbr = norm_worlds["home"]["team_abbr"]
    away_abbr = norm_worlds["away"]["team_abbr"]
    headline = assert_public_basketball_copy(
        f"{away_abbr} at {home_abbr} full-game and period breakdown built from conserved team possessions.",
        field_name="board_headline",
    )

    period_hj_rejections = 0
    for pdata in period_derivatives.values():
        for mdata in pdata["markets"].values():
            if mdata.get("heavy_juice_rejected"):
                period_hj_rejections += 1

    return {
        "schema_version": "1.0.0",
        "module": "intelligence/nba/props/nba_conserved_360_board_builder.py",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "game_id": norm_worlds["game_id"],
        "matchup": f"{away_abbr}@{home_abbr}",
        "world_source": world_source,
        "headline": headline,
        "filipe_conservation_audit": conservation_audit,
        "period_derivatives": period_derivatives,
        "player_props": prop_board,
        "sgp_research_matrix": sgp_research,
        "governance_summary": {
            "heavy_juice_threshold": HEAVY_JUICE_MAX_PRICE,
            "heavy_juice_rejections_total": period_hj_rejections + prop_board["heavy_juice_rejected_count"],
            "conviction_format": "integer_XX_over_100_max_78",
            "trap_blocker_1_enforced": True,
            "trap_blocker_11_nba02_enforced": True,
            "sgp_publish_enabled": False,
            "pure_7bit_ascii": True,
        },
    }


def _build_sample_market_lines() -> Dict[str, Any]:
    """Sample two-sided market quotes calibrated to real DEN@PHI 10k-world sim outputs."""
    return {
        "periods": {
            "FULL": {
                "home_spread": 5.5,
                "spread_home_odds": -108,
                "spread_away_odds": -112,
                "total_line": 220.5,
                "total_over_odds": -110,
                "total_under_odds": -110,
                "ml_home_odds": 175,
                "ml_away_odds": -210,
                "home_team_total": 107.5,
                "home_team_total_over_odds": -115,
                "home_team_total_under_odds": -105,
                "away_team_total": 112.5,
                "away_team_total_over_odds": -112,
                "away_team_total_under_odds": -108,
            },
            "1Q": {
                "home_spread": 1.5,
                "spread_home_odds": -110,
                "spread_away_odds": -110,
                "total_line": 55.5,
                "total_over_odds": -108,
                "total_under_odds": -112,
                "ml_home_odds": 135,
                "ml_away_odds": -160,
            },
            "1H": {
                "home_spread": 3.0,
                "spread_home_odds": -110,
                "spread_away_odds": -110,
                "total_line": 110.5,
                "total_over_odds": -110,
                "total_under_odds": -110,
                "ml_home_odds": 155,
                "ml_away_odds": -185,
            },
        },
        "props": {
            "Nikola Jokic": {
                "REB": {"line": 12.5, "over_odds": -115, "under_odds": -115},
                "PTS": {"line": 19.5, "over_odds": -112, "under_odds": -118},
                "AST": {"line": 6.5, "over_odds": -110, "under_odds": -120},
                "DD": {
                    "line": 0.5,
                    "over_odds": -275,
                    "under_odds": 205,
                    "alt_lines": [{"line": "TD OVER 0.5", "odds": 175}],
                },
            },
            "Tyrese Maxey": {
                "PTS": {"line": 19.5, "over_odds": -105, "under_odds": -125},
                "REB": {"line": 4.5, "over_odds": -110, "under_odds": -120},
                "AST": {"line": 6.5, "over_odds": -115, "under_odds": -115},
                "1Q_PTS": {
                    "line": 2.5,
                    "over_odds": -290,
                    "under_odds": 215,
                    "alt_lines": [{"line": "1Q_PTS OVER 4.5", "odds": -118}],
                },
            },
            "Jamal Murray": {
                "PTS": {"line": 21.5, "over_odds": -112, "under_odds": -118},
                "3PM": {"line": 2.5, "over_odds": -115, "under_odds": -115},
            },
            "Aaron Gordon": {
                "PTS": {"line": 14.5, "over_odds": -110, "under_odds": -120},
                "REB": {"line": 6.5, "over_odds": -112, "under_odds": -118},
            },
        },
    }


def write_sample_receipt(out_path: Path = DEFAULT_RECEIPT_PATH) -> Path:
    sample_packet = _load_default_sample_packet()
    board = build_nba_360_board(
        sim_worlds=None,
        game_context=sample_packet,
        market_lines=_build_sample_market_lines(),
        n_worlds=10000,
        n_bootstrap=DEFAULT_BCA_REPLICATIONS,
        bca_max_rows=1000,
        seed=20261202,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(board, indent=2, ensure_ascii=True) + "\n"
    out_path.write_text(text, encoding="ascii")
    return out_path


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="NBA Conserved 360-Degree Board Builder")
    parser.add_argument(
        "--write-sample-receipt",
        action="store_true",
        help="Generate and write data/nba/nba_360_board_sample_receipt.json from simulate_nba_game_10k_worlds",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_RECEIPT_PATH,
        help="Output JSON path (default: data/nba/nba_360_board_sample_receipt.json)",
    )
    args = parser.parse_args(argv)
    if args.write_sample_receipt:
        written = write_sample_receipt(args.out)
        print(f"Wrote sample receipt: {written}")
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
