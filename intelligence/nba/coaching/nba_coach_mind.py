#!/usr/bin/env python3
"""
NBA Coach Mind, Rotation Stint Trees, Foul-Trouble Survival Hazard,
Q4 Blowout + NBA Cup Truncation, Weimer Momentum Cooling & Foul-Up-3 Bridge.

Grounded causally in the Sovereign NBA Historical Lake (`data/nba/lake/`, 2018-2026)
strictly `< cutoff_date` with zero bookmaker contamination pre-Stage 5.

Implemented components:
  1. Coach Rotation Stint Trees (`build_coach_rotation_stint_trees`):
     Parses lake PBP `Substitution` / `period_number` / `clock_display_value` per
     `(team, role_tier, home_away, rest_state)` into 1-minute game-clock buckets
     (`qtr 1..4`, `min_bucket 0..11`), capturing Star 1 vs Star 2 overlap, solo
     bench-anchor windows, and causal starter vs bench minute curves.
  2. Chu & Swartz (2019/2020) Bayesian Gamma Foul-Trouble Survival Hazard
     (`compute_foul_trouble_hazard`, `coach_foul_hook_probability`):
     h_{i,k}(t) = (f_Gamma(t|a,b)/(1-F_Gamma(t|a,b))) *
                  exp(theta_ref*RIM_crew_EB + theta_opp*OppDriveFTr + theta_role*is_rim_protector)
     with alpha >= 1.0, monotone foul-level mean constraints, MLE DQ at k=6,
     and immediate coach hook hazard surging at (k=2,Q1), (k=3,Q2), (k=4,Q3), (k=5,Q4).
  3. Q4 Blowout Truncation & NBA Cup Group Play Override
     (`compute_blowout_pull_probability`):
     P(clear_bench | delta_S, t_rem, cup) =
       sigmoid(gamma_0 + gamma_1*|delta_S| - gamma_2*t_rem - gamma_cup*1_NBA_Cup_Group).
  4. Weimer, Steinert-Threlkeld & Coltin (2023) Causal Momentum & Stoppage Cooling
     (`apply_weimer_momentum_cooling`):
     Tracks unanswered scoring runs r >= 6; applies exact 3-minute post-stoppage
     multiplier (-6.57% / beta=-0.068 no hot-team sub, -16.1% / beta=-0.176 hot-team sub,
     -11.2% / beta=-0.119 pooled; 0.0 after 4 minutes).
  5. STOR 538 Foul-Up-3 Bridge + Trap-Blocker #13 (`evaluate_nba_foul_up_3_policy`):
     Reuses `simulate_foul_up_3_endgame` from
     `intelligence.streaming.muthukrishnan_stream_integrity_and_intake_gates` and
     enforces hard `t_s >= 3.0` shooting-foul veto plus `E_2 = 2*p + o*(1-p)*q`
     (58.3% OROFT=0.30 intentional-foul threshold instead of naive 67.0%).

Pure 7-bit ASCII. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import argparse
import ast
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

import duckdb
import numpy as np
from scipy import optimize, stats

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_sovereign_v61_firewall() -> Tuple[type, Any, Tuple[str, ...]]:
    try:
        from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
            BookmakerContaminationError as _BCE,
            FORBIDDEN_PRE_STAGE5_BOOK_KEYS as _FBK,
            assert_zero_bookmaker_contamination_pre_stage5 as _AZB,
        )
        return _BCE, _AZB, _FBK
    except ModuleNotFoundError:
        v61_path = (
            REPO_ROOT
            / "intelligence"
            / "kernels"
            / "sovereign_v61_true_coach_first_zero_book_sim_engine.py"
        )
        source = v61_path.read_text(encoding="ascii")
        tree = ast.parse(source, filename=str(v61_path))
        wanted_names = {
            "FORBIDDEN_PRE_STAGE5_BOOK_KEYS",
            "BookmakerContaminationError",
            "assert_zero_bookmaker_contamination_pre_stage5",
        }
        selected: List[ast.stmt] = []
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name in wanted_names:
                selected.append(node)
            elif isinstance(node, ast.FunctionDef) and node.name in wanted_names:
                selected.append(node)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in wanted_names:
                selected.append(node)
            elif isinstance(node, ast.Assign):
                if any(isinstance(t, ast.Name) and t.id in wanted_names for t in node.targets):
                    selected.append(node)
        mod = ast.Module(body=selected, type_ignores=[])
        ns: Dict[str, Any] = {
            "Any": Any,
            "Mapping": Mapping,
            "Tuple": Tuple,
            "json": json,
            "hashlib": hashlib,
        }
        exec(compile(mod, filename=str(v61_path), mode="exec"), ns)
        return (
            ns["BookmakerContaminationError"],
            ns["assert_zero_bookmaker_contamination_pre_stage5"],
            tuple(ns["FORBIDDEN_PRE_STAGE5_BOOK_KEYS"]),
        )


BookmakerContaminationError, assert_zero_bookmaker_contamination_pre_stage5, FORBIDDEN_PRE_STAGE5_BOOK_KEYS = (
    _load_sovereign_v61_firewall()
)

from intelligence.streaming.muthukrishnan_stream_integrity_and_intake_gates import (  # noqa: E402
    simulate_foul_up_3_endgame,
)

DEFAULT_LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
DEFAULT_PROFILES_PATH = REPO_ROOT / "data" / "nba" / "nba_coach_mind_profiles.json"

CANONICAL_NBA_TEAMS: Tuple[str, ...] = (
    "ATL", "BOS", "BKN", "CHA", "CHI", "CLE", "DAL", "DEN", "DET", "GSW",
    "HOU", "IND", "LAC", "LAL", "MEM", "MIA", "MIL", "MIN", "NOP", "NYK",
    "OKC", "ORL", "PHI", "PHX", "POR", "SAC", "SAS", "TOR", "UTA", "WAS",
)
_CANONICAL_SET = frozenset(CANONICAL_NBA_TEAMS)

TEAM_ALIAS_MAP: Dict[str, str] = {
    "ATL": "ATL",
    "BOS": "BOS",
    "BKN": "BKN",
    "BRK": "BKN",
    "NJ": "BKN",
    "NJN": "BKN",
    "CHA": "CHA",
    "CHO": "CHA",
    "CHH": "CHA",
    "CHI": "CHI",
    "CLE": "CLE",
    "DAL": "DAL",
    "DEN": "DEN",
    "DET": "DET",
    "GS": "GSW",
    "GSW": "GSW",
    "HOU": "HOU",
    "IND": "IND",
    "LAC": "LAC",
    "LAL": "LAL",
    "MEM": "MEM",
    "VAN": "MEM",
    "MIA": "MIA",
    "MIL": "MIL",
    "MIN": "MIN",
    "NO": "NOP",
    "NOK": "NOP",
    "NOP": "NOP",
    "NY": "NYK",
    "NYK": "NYK",
    "OKC": "OKC",
    "SEA": "OKC",
    "ORL": "ORL",
    "PHI": "PHI",
    "PHO": "PHX",
    "PHX": "PHX",
    "POR": "POR",
    "SA": "SAS",
    "SAS": "SAS",
    "SAC": "SAC",
    "TOR": "TOR",
    "UTA": "UTA",
    "UTAH": "UTA",
    "WAS": "WAS",
    "WSH": "WAS",
}

ROLE_TIERS: Tuple[str, ...] = (
    "STAR_1",
    "STAR_2",
    "STARTER_3_5",
    "BENCH_ANCHOR_6_8",
    "DEEP_BENCH",
)
REST_STATES: Tuple[str, ...] = ("B2B", "ONE_DAY", "TWO_PLUS_DAYS")
HOME_AWAY_STATES: Tuple[str, ...] = ("home", "away")

# Personal fouls counting toward the 6-foul NBA disqualification limit
PERSONAL_FOUL_TYPES: frozenset[str] = frozenset(
    {
        "Shooting Foul",
        "Personal Foul",
        "Offensive Foul",
        "Loose Ball Foul",
        "Personal Take Foul",
        "Transition Take Foul",
        "Away from Play Foul",
        "Clear Path Foul",
        "Flagrant Foul Type 1",
        "Flagrant Foul Type 2",
        "Double Personal Foul",
    }
)

# Default Chu & Swartz Gamma (shape a, rate b) priors by foul level k in 0..5
# Enforces a >= 1.0 (non-decreasing hazard) and monotone decreasing mean a/b.
DEFAULT_GAMMA_FOUL_PRIORS: Dict[int, Dict[str, Any]] = {
    0: {"a": 1.38, "b": 0.115, "mean_min": 12.00, "estimator": "BAYESIAN_GAMMA"},
    1: {"a": 1.44, "b": 0.128, "mean_min": 11.25, "estimator": "BAYESIAN_GAMMA"},
    2: {"a": 1.50, "b": 0.144, "mean_min": 10.42, "estimator": "BAYESIAN_GAMMA"},
    3: {"a": 1.58, "b": 0.165, "mean_min": 9.58, "estimator": "BAYESIAN_GAMMA"},
    4: {"a": 1.66, "b": 0.192, "mean_min": 8.65, "estimator": "BAYESIAN_GAMMA"},
    5: {"a": 1.75, "b": 0.228, "mean_min": 7.68, "estimator": "MLE_DQ_TRANSITION"},
}

# Default Q4 Blowout logistic parameters (calibrated against 2018-2026 PBP)
DEFAULT_BLOWOUT_GAMMA: Dict[str, float] = {
    "gamma_0": -3.15,
    "gamma_1": 0.215,
    "gamma_2": 0.420,
    "gamma_cup": 1.150,
}

# Weimer, Steinert-Threlkeld & Coltin (2023) empirical TV-timeout coefficients
WEIMER_MIN_RUN = 6
WEIMER_TV_TIMEOUT_MARKS_SEC: Tuple[float, ...] = (540.0, 360.0, 180.0)
WEIMER_BETA_POOLED = -0.119
WEIMER_PCT_POOLED = -0.112
WEIMER_BETA_NO_SUB = -0.068
WEIMER_PCT_NO_SUB = -0.0657
WEIMER_BETA_HOT_SUB = -0.176
WEIMER_PCT_HOT_SUB = -0.161
WEIMER_EXPIRY_MIN = 4.0

# Trap-Blocker #13 constants (Zapata-Ha 2024 + Sengupta 2025 OROFT=0.30)
TRAP_BLOCKER_13_MIN_SHOT_CLOCK_SEC = 3.0
NAIVE_INTENTIONAL_FOUL_FT_THRESHOLD = 0.670
OROFT_030_INTENTIONAL_FOUL_FT_THRESHOLD = 0.583


def normalize_nba_team(abbr: Any) -> str:
    clean = str(abbr or "").strip().upper()
    return TEAM_ALIAS_MAP.get(clean, clean)


def _sigmoid(x: float) -> float:
    z = max(-20.0, min(20.0, float(x)))
    return 1.0 / (1.0 + math.exp(-z))


def _parse_cutoff_bounds(cutoff_date: str) -> Tuple[str, str]:
    """Return (cutoff_date_str YYYY-MM-DD, cutoff_utc_iso) for strict `<` filtering."""
    raw = str(cutoff_date or "").strip()
    if not raw:
        raise ValueError("cutoff_date must be a non-empty YYYY-MM-DD or ISO-8601 string")
    if len(raw) == 10 and raw[4] == "-" and raw[7] == "-":
        dt = datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return raw, dt.isoformat()
    dt_iso = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if dt_iso.tzinfo is None:
        dt_iso = dt_iso.replace(tzinfo=timezone.utc)
    else:
        dt_iso = dt_iso.astimezone(timezone.utc)
    return dt_iso.strftime("%Y-%m-%d"), dt_iso.isoformat()


def parse_clock_display_to_seconds_remaining(clock_display_value: Any) -> float:
    """Convert ESPN clock strings ('12:00', '7:21', '0:1.1', '45.2') to seconds left in period."""
    if clock_display_value is None:
        return 0.0
    txt = str(clock_display_value).strip()
    if not txt:
        return 0.0
    if ":" in txt:
        parts = txt.split(":", 1)
        try:
            mins = float(parts[0])
            secs = float(parts[1])
            return max(0.0, min(720.0, mins * 60.0 + secs))
        except ValueError:
            return 0.0
    try:
        return max(0.0, min(720.0, float(txt)))
    except ValueError:
        return 0.0


def clock_to_min_bucket(period_number: int, clock_display_value: Any) -> Tuple[int, int]:
    """Map `(period_number, clock_display_value)` to `(qtr 1..4, min_bucket 0..11)`."""
    qtr = max(1, min(4, int(period_number)))
    sec_rem = parse_clock_display_to_seconds_remaining(clock_display_value)
    elapsed = max(0.0, min(719.999, 720.0 - sec_rem))
    min_bucket = min(11, max(0, int(elapsed // 60.0)))
    return qtr, min_bucket


def _pbp_parquet_paths(lake_dir: Path, seasons: Sequence[int]) -> List[str]:
    pbp_dir = lake_dir / "pbp"
    paths: List[str] = []
    for s in sorted({int(x) for x in seasons}):
        p = pbp_dir / f"pbp_{s}.parquet"
        if p.exists():
            paths.append(p.as_posix())
    if not paths:
        raise FileNotFoundError(f"No lake PBP parquets found under {pbp_dir} for seasons={list(seasons)}")
    return paths


def _classify_rest_state(days_since_prev: Optional[int]) -> str:
    if days_since_prev is None or days_since_prev >= 3:
        return "TWO_PLUS_DAYS"
    if days_since_prev <= 1:
        return "B2B"
    return "ONE_DAY"


def _load_causal_game_and_role_metadata(
    con: duckdb.DuckDBPyConnection,
    lake_dir: Path,
    cutoff_date_str: str,
    cutoff_utc_iso: str,
    seasons: Sequence[int],
    team_filter: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """
    Loads strictly `< cutoff_date` metadata from `schedule.parquet`, `team_box.parquet`,
    and `player_box.parquet` with zero bookmaker columns.
    """
    sched_path = (lake_dir / "schedule.parquet").as_posix()
    tbox_path = (lake_dir / "team_box.parquet").as_posix()
    pbox_path = (lake_dir / "player_box.parquet").as_posix()
    seasons_sql = ",".join(str(int(s)) for s in seasons)

    sched_rows = con.execute(
        f"""
        SELECT
            game_id,
            season,
            season_type,
            game_date,
            CAST(available_at_utc AS VARCHAR) AS avail_utc,
            home_abbreviation,
            away_abbreviation,
            home_id,
            away_id,
            notes_headline,
            status_type_completed
        FROM read_parquet('{sched_path}')
        WHERE season IN ({seasons_sql})
          AND game_date < '{cutoff_date_str}'
          AND available_at_utc < TIMESTAMPTZ '{cutoff_utc_iso}'
          AND COALESCE(status_type_completed, TRUE) = TRUE
        """
    ).fetchall()

    game_meta: Dict[int, Dict[str, Any]] = {}
    max_game_date = ""
    max_avail_utc = ""
    for gid, seas, stype, gdate, avail, habb, aabb, hid, aid, notes, _ in sched_rows:
        h_norm = normalize_nba_team(habb)
        a_norm = normalize_nba_team(aabb)
        if h_norm not in _CANONICAL_SET or a_norm not in _CANONICAL_SET:
            continue
        if team_filter and h_norm not in team_filter and a_norm not in team_filter:
            continue
        notes_s = str(notes or "")
        is_cup_group = (
            "group play" in notes_s.lower()
            and ("cup" in notes_s.lower() or "in-season tournament" in notes_s.lower())
        )
        gdate_s = str(gdate)
        avail_s = str(avail)
        if gdate_s > max_game_date:
            max_game_date = gdate_s
        if avail_s > max_avail_utc:
            max_avail_utc = avail_s
        game_meta[int(gid)] = {
            "game_id": int(gid),
            "season": int(seas),
            "season_type": int(stype or 2),
            "game_date": gdate_s,
            "available_at_utc": avail_s,
            "home_team": h_norm,
            "away_team": a_norm,
            "home_team_id": int(hid) if hid is not None else None,
            "away_team_id": int(aid) if aid is not None else None,
            "is_nba_cup_group": bool(is_cup_group),
        }

    # Team rest state & opponent FTr (Drive/Rim pressure proxy via FTr = FTA / FGA)
    tbox_rows = con.execute(
        f"""
        SELECT
            game_id,
            season,
            game_date,
            team_id,
            team_abbreviation,
            team_home_away,
            free_throws_attempted,
            field_goals_attempted
        FROM read_parquet('{tbox_path}')
        WHERE season IN ({seasons_sql})
          AND game_date < '{cutoff_date_str}'
          AND available_at_utc < TIMESTAMPTZ '{cutoff_utc_iso}'
        ORDER BY game_date, game_id
        """
    ).fetchall()

    team_game_dates: Dict[str, List[Tuple[str, int]]] = defaultdict(list)
    team_game_ftr_history: Dict[str, List[Tuple[str, float]]] = defaultdict(list)
    team_id_to_norm: Dict[int, str] = {}
    game_team_ha: Dict[Tuple[int, str], str] = {}
    game_opp_ftr_prior: Dict[Tuple[int, str], float] = {}

    for gid, _, gdate, tid, tabb, ha, fta, fga in tbox_rows:
        gid_i = int(gid)
        if gid_i not in game_meta:
            continue
        t_norm = normalize_nba_team(tabb)
        if t_norm not in _CANONICAL_SET:
            continue
        if tid is not None:
            team_id_to_norm[int(tid)] = t_norm
        team_game_dates[t_norm].append((str(gdate), gid_i))
        ha_clean = "home" if str(ha or "").strip().lower() == "home" else "away"
        game_team_ha[(gid_i, t_norm)] = ha_clean
        ftr = float(fta or 0) / max(1.0, float(fga or 1))
        team_game_ftr_history[t_norm].append((str(gdate), ftr))

    # Build causal rest state per (game_id, team)
    game_team_rest: Dict[Tuple[int, str], str] = {}
    for t_norm, seq in team_game_dates.items():
        seq_sorted = sorted(seq, key=lambda x: (x[0], x[1]))
        prev_dt: Optional[datetime] = None
        for gdate_s, gid_i in seq_sorted:
            cur_dt = datetime.strptime(gdate_s[:10], "%Y-%m-%d")
            if prev_dt is None:
                rest_s = "TWO_PLUS_DAYS"
            else:
                diff = (cur_dt - prev_dt).days
                # New season gap > 30 days resets rest to TWO_PLUS_DAYS
                rest_s = "TWO_PLUS_DAYS" if diff > 30 else _classify_rest_state(diff)
            game_team_rest[(gid_i, t_norm)] = rest_s
            prev_dt = cur_dt

    # Build causal rolling prior FTr per team (using strictly prior games)
    team_prior_ftr_by_gid: Dict[Tuple[int, str], float] = {}
    for t_norm, seq in team_game_dates.items():
        ftr_seq = team_game_ftr_history[t_norm]
        paired = sorted(zip(seq, ftr_seq), key=lambda x: (x[0][0], x[0][1]))
        rolling: List[float] = []
        for (gdate_s, gid_i), (_, ftr_val) in paired:
            prior = float(np.mean(rolling[-15:])) if rolling else 0.25
            team_prior_ftr_by_gid[(gid_i, t_norm)] = prior
            rolling.append(ftr_val)

    for gid_i, gm in game_meta.items():
        h_t = gm["home_team"]
        a_t = gm["away_team"]
        game_opp_ftr_prior[(gid_i, h_t)] = team_prior_ftr_by_gid.get((gid_i, a_t), 0.25)
        game_opp_ftr_prior[(gid_i, a_t)] = team_prior_ftr_by_gid.get((gid_i, h_t), 0.25)

    # Load player_box strictly < cutoff_date to assign causal role_tier and starter sets
    pbox_rows = con.execute(
        f"""
        SELECT
            game_id,
            season,
            game_date,
            team_abbreviation,
            athlete_id,
            COALESCE(minutes, 0.0) AS minutes,
            COALESCE(points, 0) AS points,
            COALESCE(free_throws_attempted, 0) AS fta,
            COALESCE(assists, 0) AS assists,
            COALESCE(blocks, 0) AS blocks,
            COALESCE(starter, FALSE) AS starter,
            COALESCE(did_not_play, FALSE) AS did_not_play,
            athlete_position_abbreviation
        FROM read_parquet('{pbox_path}')
        WHERE season IN ({seasons_sql})
          AND game_date < '{cutoff_date_str}'
          AND available_at_utc < TIMESTAMPTZ '{cutoff_utc_iso}'
        ORDER BY game_date, game_id
        """
    ).fetchall()

    # Track causal player prior usage/minutes strictly before each game_date
    player_prior_usage: Dict[Tuple[int, int], Tuple[float, float, float]] = {}  # (seas, aid) -> (ema_usg, ema_min, ema_blk)
    active_by_game_team: Dict[Tuple[int, str], List[Tuple[int, bool, float, float, float, str]]] = defaultdict(list)

    # Group rows by (game_date, game_id) to guarantee strict causal update AFTER assigning tiers
    rows_by_date_game: Dict[Tuple[str, int], List[Tuple[Any, ...]]] = defaultdict(list)
    for row in pbox_rows:
        gid_i = int(row[0])
        if gid_i not in game_meta:
            continue
        t_norm = normalize_nba_team(row[3])
        if t_norm not in _CANONICAL_SET:
            continue
        if bool(row[11]) or float(row[5] or 0.0) <= 0.0:
            continue
        rows_by_date_game[(str(row[2]), gid_i)].append((t_norm, *row))

    starters_by_game_team: Dict[Tuple[int, str], Set[int]] = defaultdict(set)
    role_tier_by_game_team_player: Dict[Tuple[int, str, int], str] = {}
    rim_protector_by_player: Dict[int, bool] = {}

    for (_, gid_i), items in sorted(rows_by_date_game.items()):
        # Step A: assign tiers using strictly prior games
        per_team: Dict[str, List[Tuple[int, bool, float, float, float, str]]] = defaultdict(list)
        for item in items:
            t_norm = item[0]
            seas_i = int(item[2])
            aid_i = int(item[5])
            mins = float(item[6])
            pts = float(item[7])
            fta = float(item[8])
            ast = float(item[9])
            blk = float(item[10])
            is_st = bool(item[11])
            pos = str(item[13] or "").upper()
            prior_u, prior_m, prior_b = player_prior_usage.get((seas_i, aid_i), (10.0 if is_st else 4.0, 22.0 if is_st else 10.0, 0.3))
            per_team[t_norm].append((aid_i, is_st, prior_u, prior_m, prior_b, pos))
            if is_st:
                starters_by_game_team[(gid_i, t_norm)].add(aid_i)
            rim_protector_by_player[aid_i] = bool(("C" in pos or pos == "F") and prior_b >= 0.85)

        for t_norm, plist in per_team.items():
            # Rank starters first for STAR_1 / STAR_2 if >= 2 starters, else overall prior score
            starters = [p for p in plist if p[1]]
            non_starters = [p for p in plist if not p[1]]
            starters.sort(key=lambda x: (x[2] + 0.35 * x[3]), reverse=True)
            non_starters.sort(key=lambda x: (x[2] + 0.35 * x[3]), reverse=True)

            ordered_starters = starters
            for idx, p in enumerate(ordered_starters):
                aid_i = p[0]
                if idx == 0:
                    tier = "STAR_1"
                elif idx == 1:
                    tier = "STAR_2"
                elif idx < 5:
                    tier = "STARTER_3_5"
                else:
                    tier = "BENCH_ANCHOR_6_8"
                role_tier_by_game_team_player[(gid_i, t_norm, aid_i)] = tier

            for idx, p in enumerate(non_starters):
                aid_i = p[0]
                if idx == 0 and len(ordered_starters) < 1:
                    tier = "STAR_1"
                elif idx <= 2:
                    tier = "BENCH_ANCHOR_6_8"
                else:
                    tier = "DEEP_BENCH"
                role_tier_by_game_team_player[(gid_i, t_norm, aid_i)] = tier

        # Step B: update causal rolling stats AFTER game `gid_i` completes
        for item in items:
            seas_i = int(item[2])
            aid_i = int(item[5])
            mins = float(item[6])
            pts = float(item[7])
            fta = float(item[8])
            ast = float(item[9])
            blk = float(item[10])
            usg_proxy = pts + 0.44 * fta + 0.7 * ast
            if (seas_i, aid_i) not in player_prior_usage:
                player_prior_usage[(seas_i, aid_i)] = (usg_proxy, mins, blk)
            else:
                pu, pm, pb = player_prior_usage[(seas_i, aid_i)]
                player_prior_usage[(seas_i, aid_i)] = (
                    0.82 * pu + 0.18 * usg_proxy,
                    0.82 * pm + 0.18 * mins,
                    0.82 * pb + 0.18 * blk,
                )

    return {
        "game_meta": game_meta,
        "team_id_to_norm": team_id_to_norm,
        "game_team_ha": game_team_ha,
        "game_team_rest": game_team_rest,
        "game_opp_ftr_prior": game_opp_ftr_prior,
        "starters_by_game_team": starters_by_game_team,
        "role_tier_by_game_team_player": role_tier_by_game_team_player,
        "rim_protector_by_player": rim_protector_by_player,
        "max_game_date": max_game_date,
        "max_avail_utc": max_avail_utc,
    }


def _integrate_interval_into_buckets(
    qtr: int,
    sec_start: float,
    sec_end: float,
    bucket_acc: np.ndarray,
) -> None:
    """Credit [sec_end, sec_start] (counting down from 720 to 0) into 1-min buckets 0..11."""
    if sec_start <= sec_end:
        return
    # Elapsed goes from (720 - sec_start) to (720 - sec_end)
    e0 = max(0.0, min(720.0, 720.0 - sec_start))
    e1 = max(0.0, min(720.0, 720.0 - sec_end))
    if e1 <= e0:
        return
    q_idx = qtr - 1
    b_start = min(11, max(0, int(e0 // 60.0)))
    b_end = min(11, max(0, int((e1 - 1e-9) // 60.0)))
    for b in range(b_start, b_end + 1):
        lo = float(b * 60.0)
        hi = float((b + 1) * 60.0)
        overlap = min(e1, hi) - max(e0, lo)
        if overlap > 0.0:
            bucket_acc[q_idx, b] += overlap


def _walk_game_team_stints(
    initial_starters: Set[int],
    subs: Sequence[Tuple[int, float, int, int]],
) -> Dict[int, np.ndarray]:
    """
    Reconstruct exact seconds played per `(player_id, qtr 1..4, min_bucket 0..11)`
    for one team-game. `subs` is ordered by `(period_number, sequence_number)`
    with tuples `(qtr, sec_rem, player_in_id, player_out_id)`.
    Returns mapping `player_id -> (4, 12)` seconds array.
    """
    on_court: Set[int] = set(initial_starters)
    player_sec: Dict[int, np.ndarray] = {}

    def _credit_all(qtr_i: int, s_hi: float, s_lo: float) -> None:
        if s_hi <= s_lo or not on_court:
            return
        for pid in on_court:
            arr = player_sec.get(pid)
            if arr is None:
                arr = np.zeros((4, 12), dtype=np.float64)
                player_sec[pid] = arr
            _integrate_interval_into_buckets(qtr_i, s_hi, s_lo, arr)

    subs_by_qtr: Dict[int, List[Tuple[float, int, int]]] = {1: [], 2: [], 3: [], 4: []}
    for q_i, sec_rem, p_in, p_out in subs:
        if 1 <= q_i <= 4:
            subs_by_qtr[q_i].append((sec_rem, p_in, p_out))

    for q_i in (1, 2, 3, 4):
        cur_sec = 720.0
        for sec_rem, p_in, p_out in subs_by_qtr[q_i]:
            sec_clamped = max(0.0, min(cur_sec, float(sec_rem)))
            if sec_clamped < cur_sec:
                _credit_all(q_i, cur_sec, sec_clamped)
                cur_sec = sec_clamped
            if p_out > 0:
                on_court.discard(p_out)
            if p_in > 0:
                on_court.add(p_in)
        if cur_sec > 0.0:
            _credit_all(q_i, cur_sec, 0.0)

    return player_sec


# ===========================================================================
# 1. Coach Rotation Stint Trees (`build_coach_rotation_stint_trees`)
# ===========================================================================


def build_coach_rotation_stint_trees(
    cutoff_date: str = "2026-07-01",
    seasons: Sequence[int] = tuple(range(2018, 2027)),
    lake_dir: Path = DEFAULT_LAKE_DIR,
    teams: Optional[Sequence[str]] = None,
    min_games_for_team_curve: int = 10,
    pre_stage5_context: Optional[Mapping[str, Any]] = None,
    _cached_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Parse `Substitution` / `period_number` / `clock_display_value` from lake PBP
    per `(team, role_tier, home_away, rest_state)` into 1-minute game-clock buckets
    (`qtr 1..4`, `min_bucket 0..11`). Captures star-staggering patterns (Star 1 vs Star 2
    overlap & solo bench-anchor windows) and causal starter vs bench minute curves.
    """
    if pre_stage5_context is not None:
        assert_zero_bookmaker_contamination_pre_stage5(pre_stage5_context, path="rotation_stint_context")

    cutoff_date_str, cutoff_utc_iso = _parse_cutoff_bounds(cutoff_date)
    team_filter = {normalize_nba_team(t) for t in teams} if teams else None
    pbp_paths = _pbp_parquet_paths(lake_dir, seasons)
    pbp_list_sql = "[" + ",".join(f"'{p}'" for p in pbp_paths) + "]"

    con = duckdb.connect()
    try:
        meta = _cached_meta or _load_causal_game_and_role_metadata(
            con=con,
            lake_dir=lake_dir,
            cutoff_date_str=cutoff_date_str,
            cutoff_utc_iso=cutoff_utc_iso,
            seasons=seasons,
            team_filter=team_filter,
        )
        game_meta: Dict[int, Dict[str, Any]] = meta["game_meta"]
        team_id_to_norm: Dict[int, str] = meta["team_id_to_norm"]
        game_team_ha: Dict[Tuple[int, str], str] = meta["game_team_ha"]
        game_team_rest: Dict[Tuple[int, str], str] = meta["game_team_rest"]
        starters_by_gt: Dict[Tuple[int, str], Set[int]] = meta["starters_by_game_team"]
        role_map: Dict[Tuple[int, str, int], str] = meta["role_tier_by_game_team_player"]

        # Query ONLY non-bookmaker columns for Substitution events in regulation Q1..Q4
        sub_rows = con.execute(
            f"""
            SELECT
                game_id,
                period_number,
                sequence_number,
                clock_display_value,
                team_id,
                home_team_id,
                away_team_id,
                home_team_abbrev,
                away_team_abbrev,
                athlete_id_1,
                athlete_id_2
            FROM read_parquet({pbp_list_sql}, union_by_name=True)
            WHERE type_text = 'Substitution'
              AND period_number BETWEEN 1 AND 4
              AND game_date < '{cutoff_date_str}'
              AND available_at_utc < TIMESTAMPTZ '{cutoff_utc_iso}'
            ORDER BY game_id, period_number, sequence_number
            """
        ).fetchall()
    finally:
        con.close()

    subs_by_gt: Dict[Tuple[int, str], List[Tuple[int, float, int, int]]] = defaultdict(list)
    subs_processed = 0
    for gid, qtr, _, clock_disp, tid, hid, aid, habb, aabb, p_in, p_out in sub_rows:
        gid_i = int(gid)
        gm = game_meta.get(gid_i)
        if gm is None:
            continue
        t_norm = None
        if tid is not None:
            if hid is not None and int(tid) == int(hid):
                t_norm = gm["home_team"]
            elif aid is not None and int(tid) == int(aid):
                t_norm = gm["away_team"]
            else:
                t_norm = team_id_to_norm.get(int(tid))
        if t_norm is None:
            continue
        if team_filter and t_norm not in team_filter:
            continue
        sec_rem = parse_clock_display_to_seconds_remaining(clock_disp)
        subs_by_gt[(gid_i, t_norm)].append(
            (int(qtr), sec_rem, int(p_in or 0), int(p_out or 0))
        )
        subs_processed += 1

    # Accumulators:
    # (team, role_tier, home_away, rest_state) -> [bucket_sec_4x12, game_slots_count]
    stratum_sec: Dict[Tuple[str, str, str, str], np.ndarray] = {}
    stratum_games: Dict[Tuple[str, str, str, str], int] = defaultdict(int)
    stratum_slots: Dict[Tuple[str, str, str, str], int] = defaultdict(int)

    # Star staggering accumulators per (team, home_away, rest_state)
    stagger_games: Dict[Tuple[str, str, str], int] = defaultdict(int)
    stagger_overlap_sec: Dict[Tuple[str, str, str], float] = defaultdict(float)
    stagger_s1_solo_sec: Dict[Tuple[str, str, str], float] = defaultdict(float)
    stagger_s2_solo_sec: Dict[Tuple[str, str, str], float] = defaultdict(float)
    stagger_both_off_sec: Dict[Tuple[str, str, str], float] = defaultdict(float)
    stagger_s2_solo_buckets: Dict[Tuple[str, str, str], np.ndarray] = {}

    # Starter vs Bench team-level curves per team
    team_starter_sec: Dict[str, np.ndarray] = {}
    team_bench_sec: Dict[str, np.ndarray] = {}
    team_game_counts: Dict[str, int] = defaultdict(int)

    # League fallback accumulator per role_tier
    league_tier_sec: Dict[str, np.ndarray] = {rt: np.zeros((4, 12), dtype=np.float64) for rt in ROLE_TIERS}
    league_tier_slots: Dict[str, int] = defaultdict(int)

    games_processed = 0
    for gid_i, gm in game_meta.items():
        for side_team in (gm["home_team"], gm["away_team"]):
            if team_filter and side_team not in team_filter:
                continue
            starters = starters_by_gt.get((gid_i, side_team))
            if not starters:
                continue
            ha = game_team_ha.get((gid_i, side_team), "home" if side_team == gm["home_team"] else "away")
            rest_s = game_team_rest.get((gid_i, side_team), "TWO_PLUS_DAYS")
            subs = subs_by_gt.get((gid_i, side_team), [])
            p_sec_map = _walk_game_team_stints(starters, subs)
            if not p_sec_map:
                continue

            games_processed += 1
            team_game_counts[side_team] += 1
            if side_team not in team_starter_sec:
                team_starter_sec[side_team] = np.zeros((4, 12), dtype=np.float64)
                team_bench_sec[side_team] = np.zeros((4, 12), dtype=np.float64)

            tier_bucket_sum: Dict[str, np.ndarray] = {rt: np.zeros((4, 12), dtype=np.float64) for rt in ROLE_TIERS}
            tier_player_cnt: Dict[str, int] = defaultdict(int)
            star1_arr: Optional[np.ndarray] = None
            star2_arr: Optional[np.ndarray] = None

            for pid, arr in p_sec_map.items():
                rt = role_map.get((gid_i, side_team, pid))
                if rt is None:
                    rt = "STARTER_3_5" if pid in starters else "DEEP_BENCH"
                tier_bucket_sum[rt] += arr
                tier_player_cnt[rt] += 1
                if pid in starters:
                    team_starter_sec[side_team] += arr
                else:
                    team_bench_sec[side_team] += arr
                if rt == "STAR_1":
                    star1_arr = arr if star1_arr is None else np.minimum(60.0, star1_arr + arr)
                elif rt == "STAR_2":
                    star2_arr = arr if star2_arr is None else np.minimum(60.0, star2_arr + arr)

            for rt in ROLE_TIERS:
                key = (side_team, rt, ha, rest_s)
                if key not in stratum_sec:
                    stratum_sec[key] = np.zeros((4, 12), dtype=np.float64)
                stratum_sec[key] += tier_bucket_sum[rt]
                stratum_games[key] += 1
                stratum_slots[key] += max(1, tier_player_cnt[rt]) if tier_player_cnt[rt] > 0 else 0
                league_tier_sec[rt] += tier_bucket_sum[rt]
                if tier_player_cnt[rt] > 0:
                    league_tier_slots[rt] += tier_player_cnt[rt]

            if star1_arr is not None and star2_arr is not None:
                # Bucket-level fraction on court in [0, 1]
                f1 = np.clip(star1_arr / 60.0, 0.0, 1.0)
                f2 = np.clip(star2_arr / 60.0, 0.0, 1.0)
                # Approximation inside 1-min bucket using min/overlap bounds consistent with stint order
                overlap = np.minimum(f1, f2)
                s1_solo = np.maximum(0.0, f1 - overlap)
                s2_solo = np.maximum(0.0, f2 - overlap)
                both_off = np.maximum(0.0, 1.0 - np.maximum(f1, f2))

                s_key = (side_team, ha, rest_s)
                stagger_games[s_key] += 1
                stagger_overlap_sec[s_key] += float(np.sum(overlap) * 60.0)
                stagger_s1_solo_sec[s_key] += float(np.sum(s1_solo) * 60.0)
                stagger_s2_solo_sec[s_key] += float(np.sum(s2_solo) * 60.0)
                stagger_both_off_sec[s_key] += float(np.sum(both_off) * 60.0)
                if s_key not in stagger_s2_solo_buckets:
                    stagger_s2_solo_buckets[s_key] = np.zeros((4, 12), dtype=np.float64)
                stagger_s2_solo_buckets[s_key] += s2_solo

    # Assemble clean serializable output
    trees_by_team: Dict[str, Any] = {}
    target_teams = sorted(team_filter) if team_filter else list(CANONICAL_NBA_TEAMS)
    for t_norm in target_teams:
        ng = team_game_counts.get(t_norm, 0)
        if ng == 0:
            continue
        tier_curves: Dict[str, Any] = {}
        for rt in ROLE_TIERS:
            tier_curves[rt] = {}
            for ha in HOME_AWAY_STATES:
                tier_curves[rt][ha] = {}
                for rest_s in REST_STATES:
                    key = (t_norm, rt, ha, rest_s)
                    n_g = stratum_games.get(key, 0)
                    n_sl = stratum_slots.get(key, 0)
                    if n_g == 0 or n_sl == 0:
                        continue
                    arr = stratum_sec[key]
                    # Per-slot occupancy probability in [0, 1] per 1-minute bucket
                    per_slot_prob = np.clip(arr / (60.0 * float(n_sl)), 0.0, 1.0)
                    avg_on_court_in_tier = arr / (60.0 * float(n_g))
                    tier_curves[rt][ha][rest_s] = {
                        "games_n": int(n_g),
                        "player_slots_n": int(n_sl),
                        "avg_minutes_per_player_game": round(float(np.sum(arr) / (60.0 * float(n_sl))), 3),
                        "avg_tier_minutes_per_team_game": round(float(np.sum(arr) / (60.0 * float(n_g))), 3),
                        "bucket_probs_q1_to_q4": [
                            [round(float(per_slot_prob[q, m]), 4) for m in range(12)]
                            for q in range(4)
                        ],
                        "bucket_avg_players_q1_to_q4": [
                            [round(float(avg_on_court_in_tier[q, m]), 4) for m in range(12)]
                            for q in range(4)
                        ],
                    }

        # Pooled starter vs bench minute curves (4 quarters x 12 1-minute buckets)
        st_curve = team_starter_sec[t_norm] / (60.0 * float(ng))
        bn_curve = team_bench_sec[t_norm] / (60.0 * float(ng))
        trees_by_team[t_norm] = {
            "games_n": int(ng),
            "sufficient_sample": bool(ng >= min_games_for_team_curve),
            "starter_minutes_per_game": round(float(np.sum(st_curve)), 3),
            "bench_minutes_per_game": round(float(np.sum(bn_curve)), 3),
            "starter_players_curve_q1_to_q4": [
                [round(float(st_curve[q, m]), 4) for m in range(12)] for q in range(4)
            ],
            "bench_players_curve_q1_to_q4": [
                [round(float(bn_curve[q, m]), 4) for m in range(12)] for q in range(4)
            ],
            "role_tier_trees": tier_curves,
        }

    # Star-staggering summary per team (and by home_away / rest_state)
    star_staggering_by_team: Dict[str, Any] = {}
    for t_norm in target_teams:
        tot_g = 0
        ov_s = 0.0
        s1_s = 0.0
        s2_s = 0.0
        off_s = 0.0
        s2_b = np.zeros((4, 12), dtype=np.float64)
        by_context: Dict[str, Any] = {}
        for ha in HOME_AWAY_STATES:
            for rest_s in REST_STATES:
                sk = (t_norm, ha, rest_s)
                cg = stagger_games.get(sk, 0)
                if cg == 0:
                    continue
                tot_g += cg
                ov_s += stagger_overlap_sec[sk]
                s1_s += stagger_s1_solo_sec[sk]
                s2_s += stagger_s2_solo_sec[sk]
                off_s += stagger_both_off_sec[sk]
                s2_b += stagger_s2_solo_buckets[sk]
                ov_m = stagger_overlap_sec[sk] / (60.0 * cg)
                s1_m = stagger_s1_solo_sec[sk] / (60.0 * cg)
                s2_m = stagger_s2_solo_sec[sk] / (60.0 * cg)
                by_context[f"{ha}_{rest_s}"] = {
                    "games_n": int(cg),
                    "star1_star2_overlap_min": round(ov_m, 3),
                    "star1_solo_min": round(s1_m, 3),
                    "star2_solo_bench_anchor_min": round(s2_m, 3),
                    "stagger_index": round((s1_m + s2_m) / max(1e-6, s1_m + s2_m + ov_m), 4),
                }
        if tot_g == 0:
            continue
        ov_min = ov_s / (60.0 * tot_g)
        s1_min = s1_s / (60.0 * tot_g)
        s2_min = s2_s / (60.0 * tot_g)
        off_min = off_s / (60.0 * tot_g)
        stagger_idx = (s1_min + s2_min) / max(1e-6, s1_min + s2_min + ov_min)
        s2_b_prob = s2_b / float(tot_g)
        solo_windows = [
            f"Q{q + 1}_m{m:02d}"
            for q in range(4)
            for m in range(12)
            if s2_b_prob[q, m] >= 0.25
        ]
        if stagger_idx >= 0.42:
            sig = "HEAVY_STAGGER"
        elif stagger_idx >= 0.28:
            sig = "BALANCED_STAGGER"
        else:
            sig = "TANDEM_LINE_SHIFT"
        star_staggering_by_team[t_norm] = {
            "games_n": int(tot_g),
            "star1_star2_overlap_min": round(ov_min, 3),
            "star1_solo_min": round(s1_min, 3),
            "star2_solo_bench_anchor_min": round(s2_min, 3),
            "both_stars_off_min": round(off_min, 3),
            "stagger_index": round(stagger_idx, 4),
            "stagger_signature": sig,
            "solo_bench_anchor_windows": solo_windows,
            "by_context": by_context,
        }

    league_fallback_tree: Dict[str, Any] = {}
    for rt in ROLE_TIERS:
        sl = max(1, league_tier_slots.get(rt, 0))
        prob = np.clip(league_tier_sec[rt] / (60.0 * float(sl)), 0.0, 1.0)
        league_fallback_tree[rt] = {
            "player_slots_n": int(league_tier_slots.get(rt, 0)),
            "avg_minutes_per_player_game": round(float(np.sum(league_tier_sec[rt]) / (60.0 * float(sl))), 3),
            "bucket_probs_q1_to_q4": [[round(float(prob[q, m]), 4) for m in range(12)] for q in range(4)],
        }

    result = {
        "schema_version": "nba_coach_rotation_stint_trees_v1",
        "causality": {
            "cutoff_date": cutoff_date_str,
            "cutoff_utc": cutoff_utc_iso,
            "seasons": [int(s) for s in seasons],
            "max_game_date_seen": meta["max_game_date"],
            "max_available_at_utc_seen": meta["max_avail_utc"],
            "strictly_lt_cutoff_verified": bool(
                (meta["max_game_date"] or "") < cutoff_date_str
            ),
            "team_games_processed": int(games_processed),
            "substitutions_processed": int(subs_processed),
        },
        "trees_by_team": trees_by_team,
        "star_staggering_by_team": star_staggering_by_team,
        "league_fallback_tree": league_fallback_tree,
    }
    seal = assert_zero_bookmaker_contamination_pre_stage5(result, path="rotation_stint_trees")
    result["causality"]["zero_bookmaker_seal_sha256"] = seal
    return result


# ===========================================================================
# 2. Chu & Swartz Bayesian Gamma Foul-Trouble Survival Hazard & Coach Hook
# ===========================================================================


def _fit_chu_swartz_gamma_from_intervals(
    intervals_by_k: Mapping[int, Sequence[float]],
    prior_map: Mapping[int, Mapping[str, Any]] = DEFAULT_GAMMA_FOUL_PRIORS,
) -> Dict[int, Dict[str, Any]]:
    """
    Fits Chu & Swartz (2019/2020) Gamma(a_k, b_k) foul-arrival parameters per
    foul level k in {0..5} (modeling arrival of (k+1)-th foul):
      - Enforces alpha >= 1.0 (non-decreasing hazard vs exponential null).
      - Enforces monotone non-increasing mean time a_k/b_k across k=0..5 via PAVA.
      - Uses Bayesian Gamma shrinkage for k=0..4 and MLE DQ transition at k=5 (-> 6th foul).
    """
    raw_means: List[float] = []
    raw_shapes: List[float] = []
    counts: List[int] = []

    for k in range(6):
        prior_a = float(prior_map[k]["a"])
        prior_b = float(prior_map[k]["b"])
        prior_mean = prior_a / prior_b
        vals = np.asarray([float(x) for x in intervals_by_k.get(k, []) if 0.1 <= float(x) <= 48.0], dtype=np.float64)
        n_k = int(len(vals))
        counts.append(n_k)

        if n_k < 25:
            raw_shapes.append(prior_a)
            raw_means.append(prior_mean)
            continue

        sample_mean = float(np.mean(vals))
        sample_var = max(0.5, float(np.var(vals, ddof=1)))
        mle_a = max(1.0, min(8.0, (sample_mean * sample_mean) / sample_var))

        if k < 5:
            # Empirical Bayes shrinkage toward prior (pseudo-count m0 = 60)
            m0 = 60.0
            w = float(n_k) / (float(n_k) + m0)
            est_mean = w * sample_mean + (1.0 - w) * prior_mean
            est_a = max(1.0, w * mle_a + (1.0 - w) * prior_a)
        else:
            # Chu & Swartz Table 4.2: MLE wins at foul level 6 (k=5 -> 6 DQ transition)
            est_mean = sample_mean
            est_a = max(1.0, mle_a)

        raw_shapes.append(est_a)
        raw_means.append(max(2.0, min(28.0, est_mean)))

    # Pool-Adjacent-Violators Algorithm (PAVA) for monotone NON-INCREASING mean:
    # m_0 >= m_1 >= ... >= m_5
    weights = [max(1.0, float(c)) for c in counts]
    blocks: List[List[float]] = [[raw_means[i], weights[i], 1] for i in range(6)]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][0] < blocks[i + 1][0]:
            w_tot = blocks[i][1] + blocks[i + 1][1]
            m_tot = (blocks[i][0] * blocks[i][1] + blocks[i + 1][0] * blocks[i + 1][1]) / w_tot
            blocks[i] = [m_tot, w_tot, blocks[i][2] + blocks[i + 1][2]]
            blocks.pop(i + 1)
            if i > 0:
                i -= 1
        else:
            i += 1

    mono_means: List[float] = []
    for m_val, _, span in blocks:
        mono_means.extend([m_val] * int(span))

    out: Dict[int, Dict[str, Any]] = {}
    for k in range(6):
        a_k = max(1.0, float(raw_shapes[k]))
        mean_k = max(1.5, float(mono_means[k]))
        b_k = a_k / mean_k
        out[k] = {
            "a": round(a_k, 5),
            "b": round(b_k, 5),
            "mean_min": round(mean_k, 4),
            "support_n": counts[k],
            "estimator": "MLE_DQ_TRANSITION" if k == 5 else "BAYESIAN_GAMMA",
        }
    return out


def compute_foul_trouble_hazard(
    elapsed_min: float,
    current_fouls: int,
    a: Optional[float] = None,
    b: Optional[float] = None,
    rim_crew_eb: float = 0.0,
    opp_drive_ftr: float = 0.25,
    is_rim_protector: bool = False,
    theta_ref: float = 0.35,
    theta_opp: float = 0.65,
    theta_role: float = 0.28,
    eval_horizon_min: float = 6.0,
    foul_level_params: Optional[Mapping[Any, Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Chu & Swartz (2019/2020) Bayesian Gamma Foul-Trouble Survival Hazard for k in {0..5}:
      h_{i,k}(t) = (f_Gamma(t|a,b) / (1 - F_Gamma(t|a,b))) *
                   exp(theta_ref*RIM_crew_EB + theta_opp*OppDriveFTr + theta_role*is_rim_protector)
    with MLE DQ transition at k=6 (k=5 -> 6th foul, and k >= 6 already disqualified).
    """
    k = int(current_fouls)
    if k < 0:
        raise ValueError(f"current_fouls must be >= 0, got {k}")

    if k >= 6:
        return {
            "current_fouls": k,
            "is_disqualified": True,
            "dq_transition_mode": "MLE_AT_K6",
            "gamma_a": None,
            "gamma_b": None,
            "base_gamma_hazard": 0.0,
            "covariate_multiplier": 1.0,
            "hazard_rate": 0.0,
            "survival_prob_at_t": 0.0,
            "next_foul_prob_horizon": 0.0,
            "dq_risk_horizon": 1.0,
            "expected_remaining_min_to_dq": 0.0,
        }

    # Resolve (a, b) from explicit override, profile map, or Chu & Swartz defaults
    p_map = foul_level_params or DEFAULT_GAMMA_FOUL_PRIORS
    lvl_entry = p_map.get(k) or p_map.get(str(k)) or DEFAULT_GAMMA_FOUL_PRIORS[k]
    a_val = max(1.0, float(a if a is not None else lvl_entry["a"]))
    b_val = max(1e-6, float(b if b is not None else lvl_entry["b"]))

    t_val = max(1e-4, float(elapsed_min))
    scale_val = 1.0 / b_val

    # Numerically exact f_Gamma(t|a,b) / (1 - F_Gamma(t|a,b)) via logpdf - logsf
    log_pdf = float(stats.gamma.logpdf(t_val, a=a_val, scale=scale_val))
    log_sf = float(stats.gamma.logsf(t_val, a=a_val, scale=scale_val))
    base_hazard = float(math.exp(max(-30.0, min(20.0, log_pdf - log_sf))))
    sf_base = float(math.exp(max(-40.0, log_sf)))

    lin_cov = (
        float(theta_ref) * float(rim_crew_eb)
        + float(theta_opp) * float(opp_drive_ftr)
        + float(theta_role) * (1.0 if is_rim_protector else 0.0)
    )
    cov_mult = float(math.exp(max(-8.0, min(8.0, lin_cov))))
    hazard_rate = base_hazard * cov_mult

    # Proportional-hazards survival S(t) = S_0(t)^cov_mult
    surv_t = float(sf_base ** cov_mult)

    # Conditional probability of committing next foul within eval_horizon_min
    t_end = t_val + max(0.0, float(eval_horizon_min))
    log_sf_end = float(stats.gamma.logsf(t_end, a=a_val, scale=scale_val))
    cond_surv_horizon = float(math.exp(max(-40.0, (log_sf_end - log_sf) * cov_mult)))
    next_foul_prob_horizon = float(max(0.0, min(1.0, 1.0 - cond_surv_horizon)))

    # Expected remaining minutes before 6th foul (sum of scaled level means for n = k..5)
    rem_mean = 0.0
    for m_idx in range(k, 6):
        e_m = p_map.get(m_idx) or p_map.get(str(m_idx)) or DEFAULT_GAMMA_FOUL_PRIORS[m_idx]
        rem_mean += (float(e_m["a"]) / max(1e-6, float(e_m["b"]))) / cov_mult
    # Subtract already-elapsed fraction toward current foul
    rem_mean = max(0.25, rem_mean - min(0.75 * (a_val / (b_val * cov_mult)), t_val))

    dq_risk = next_foul_prob_horizon if k == 5 else float(
        min(1.0, (next_foul_prob_horizon ** (6 - k)) * (1.0 + 0.15 * k))
    )

    return {
        "current_fouls": k,
        "is_disqualified": False,
        "dq_transition_mode": "MLE_AT_K6" if k == 5 else "BAYESIAN_GAMMA_HAZARD",
        "gamma_a": round(a_val, 5),
        "gamma_b": round(b_val, 5),
        "base_gamma_hazard": round(base_hazard, 6),
        "covariate_multiplier": round(cov_mult, 6),
        "hazard_rate": round(hazard_rate, 6),
        "survival_prob_at_t": round(surv_t, 6),
        "next_foul_prob_horizon": round(next_foul_prob_horizon, 6),
        "dq_risk_horizon": round(dq_risk, 6),
        "expected_remaining_min_to_dq": round(rem_mean, 3),
    }


def coach_foul_hook_probability(
    current_fouls: int,
    qtr: int,
    clock_rem_sec: float = 360.0,
    role_tier: str = "STAR_1",
    coach_profile: Optional[Mapping[str, Any]] = None,
    survival_prob_to_end: Optional[float] = None,
    score_diff: float = 0.0,
) -> Dict[str, Any]:
    """
    Immediate coach foul-trouble hook hazard surging at:
      (k=2, Q1), (k=3, Q2), (k=4, Q3), (k=5, Q4),
    and flagging coaches who over-sit low-foul stars relative to Chu & Swartz survival.
    """
    k = int(current_fouls)
    q = max(1, min(4, int(qtr)))
    c_sec = max(0.0, min(720.0, float(clock_rem_sec)))
    is_star = role_tier in ("STAR_1", "STAR_2")

    if k >= 6:
        return {
            "current_fouls": k,
            "qtr": q,
            "clock_rem_sec": round(c_sec, 1),
            "role_tier": role_tier,
            "hook_probability": 1.0,
            "q_plus_1_cliff_triggered": True,
            "over_sits_low_foul_stars_flag": False,
            "hook_regime": "DQ_MANDATORY_EXIT",
        }

    # Structural Q+1 cliff: (k=2, Q1), (k=3, Q2), (k=4, Q3), (k=5, Q4)
    q_plus_1_cliff = (
        (q == 1 and k >= 2)
        or (q == 2 and k >= 3)
        or (q == 3 and k >= 4)
        or (q == 4 and k >= 5)
    )
    low_foul_early_sit_zone = (
        (q == 2 and k == 2)
        or (q == 3 and k == 3)
        or (q == 1 and k == 1)
    )

    # Structural baseline logit calibrated to NBA coaching hook behavior
    if q == 1:
        base_by_k = {0: -3.2, 1: -1.9, 2: 1.65, 3: 3.1, 4: 4.0, 5: 4.5}
    elif q == 2:
        base_by_k = {0: -3.1, 1: -2.3, 2: -0.95, 3: 1.75, 4: 3.3, 5: 4.2}
    elif q == 3:
        base_by_k = {0: -3.0, 1: -2.6, 2: -1.75, 3: -0.75, 4: 1.55, 5: 3.4}
    else:  # q == 4
        base_by_k = {0: -3.2, 1: -2.9, 2: -2.5, 3: -1.8, 4: -0.95, 5: 1.10}

    logit = float(base_by_k.get(k, -3.0))

    # Clock decay within quarter: late in Q1/Q2/Q3 with < 90s left, coaches tolerate foul risk less or let quarter end
    if q in (1, 2, 3) and q_plus_1_cliff and c_sec > 180.0:
        logit += 0.45
    if q == 4 and k == 5:
        # In close Q4 crunch time (< 3 min, |score_diff| <= 8), coaches often keep star in!
        if c_sec <= 180.0 and abs(float(score_diff)) <= 8.0:
            logit -= 1.35
        elif c_sec > 360.0:
            logit += 0.65

    # Star players are protected more aggressively from fouling out early, yet kept in crunch time
    if is_star and q in (1, 2) and q_plus_1_cliff:
        logit += 0.25

    structural_prob = _sigmoid(logit)

    # Blend with team-specific empirical PBP coach profile if supplied
    profile_over_sit_flag = False
    over_sit_ratio = 1.0
    if coach_profile is not None:
        fh_prof = coach_profile.get("foul_hook_profile", coach_profile)
        rates = fh_prof.get("hook_rates_by_qtr_fouls", {})
        cell_key = f"Q{q}_F{k}"
        cell = rates.get(cell_key)
        if isinstance(cell, Mapping) and cell.get("support_n", 0) >= 8:
            emp_p = float(cell["hook_rate"])
            w_emp = min(0.75, float(cell["support_n"]) / (float(cell["support_n"]) + 20.0))
            hook_prob = (1.0 - w_emp) * structural_prob + w_emp * emp_p
        else:
            hook_prob = structural_prob
        profile_over_sit_flag = bool(fh_prof.get("over_sits_low_foul_stars", False))
        over_sit_ratio = float(fh_prof.get("low_foul_star_hook_ratio_vs_league", 1.0))
    else:
        hook_prob = structural_prob

    # Flag low-foul star over-sitting either from coach's historical profile OR
    # if coach hooks a low-foul star despite safe Chu & Swartz survival probability
    dynamic_over_sit = bool(
        is_star
        and low_foul_early_sit_zone
        and (
            (survival_prob_to_end is not None and float(survival_prob_to_end) >= 0.72 and hook_prob >= 0.35)
            or (over_sit_ratio >= 1.25)
            or profile_over_sit_flag
        )
    )
    over_sit_flag = bool(profile_over_sit_flag or dynamic_over_sit)

    if q_plus_1_cliff:
        regime = "Q_PLUS_1_FOUL_HOOK_SURGE"
    elif over_sit_flag and is_star and low_foul_early_sit_zone:
        regime = "LOW_FOUL_STAR_OVER_SIT_WARNING"
    else:
        regime = "NORMAL_FOUL_TOLERANCE"

    return {
        "current_fouls": k,
        "qtr": q,
        "clock_rem_sec": round(c_sec, 1),
        "role_tier": role_tier,
        "hook_probability": round(float(hook_prob), 6),
        "structural_prior_prob": round(float(structural_prob), 6),
        "q_plus_1_cliff_triggered": bool(q_plus_1_cliff),
        "over_sits_low_foul_stars_flag": over_sit_flag,
        "low_foul_star_hook_ratio_vs_league": round(over_sit_ratio, 4),
        "hook_regime": regime,
    }


# ===========================================================================
# 3. Q4 Blowout Truncation & NBA Cup Group Play Override
# ===========================================================================


def compute_blowout_pull_probability(
    score_diff: float,
    time_remaining_min: float,
    is_nba_cup_group: bool = False,
    coach_profile: Optional[Mapping[str, Any]] = None,
    gamma_0: Optional[float] = None,
    gamma_1: Optional[float] = None,
    gamma_2: Optional[float] = None,
    gamma_cup: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Q4 Blowout Truncation & NBA Cup Override:
      P(clear_bench | delta_S, t_rem, cup) =
        sigmoid(gamma_0 + gamma_1*|delta_S| - gamma_2*t_rem - gamma_cup*1_NBA_Cup_Group)
    Explicitly suppresses blowout bench-clearing during NBA Cup Group Play due to the
    point-differential tiebreaker rule.
    """
    abs_diff = abs(float(score_diff))
    t_rem = max(0.0, min(12.0, float(time_remaining_min)))
    cup_ind = 1.0 if bool(is_nba_cup_group) else 0.0

    prof_blow = {}
    if coach_profile is not None:
        prof_blow = coach_profile.get("blowout_pull_params", coach_profile)

    g0 = float(gamma_0 if gamma_0 is not None else prof_blow.get("gamma_0", DEFAULT_BLOWOUT_GAMMA["gamma_0"]))
    g1 = float(gamma_1 if gamma_1 is not None else prof_blow.get("gamma_1", DEFAULT_BLOWOUT_GAMMA["gamma_1"]))
    g2 = float(gamma_2 if gamma_2 is not None else prof_blow.get("gamma_2", DEFAULT_BLOWOUT_GAMMA["gamma_2"]))
    g_cup = float(
        gamma_cup if gamma_cup is not None else prof_blow.get("gamma_cup", DEFAULT_BLOWOUT_GAMMA["gamma_cup"])
    )

    logit_no_cup = g0 + g1 * abs_diff - g2 * t_rem
    logit_eff = logit_no_cup - g_cup * cup_ind
    p_no_cup = _sigmoid(logit_no_cup)
    p_clear = _sigmoid(logit_eff)
    cup_suppression_delta = p_no_cup - p_clear

    # Expected remaining star fraction [0, 1] over the remaining Q4 window
    star_minutes_retention = max(0.0, min(1.0, 1.0 - p_clear))

    if bool(is_nba_cup_group) and abs_diff >= 12.0:
        regime = "NBA_CUP_POINT_DIFF_SUPPRESSED"
    elif p_clear >= 0.65:
        regime = "GARBAGE_TIME_BENCH_CLEAR"
    elif p_clear >= 0.30:
        regime = "BLOWOUT_WATCH"
    else:
        regime = "COMPETITIVE_ROTATION"

    return {
        "abs_score_diff": round(abs_diff, 2),
        "time_remaining_min": round(t_rem, 3),
        "is_nba_cup_group": bool(is_nba_cup_group),
        "gamma_0": round(g0, 5),
        "gamma_1": round(g1, 5),
        "gamma_2": round(g2, 5),
        "gamma_cup": round(g_cup, 5),
        "p_clear_bench": round(p_clear, 6),
        "p_clear_bench_without_cup_override": round(p_no_cup, 6),
        "cup_suppression_delta": round(cup_suppression_delta, 6),
        "star_minutes_retention_factor": round(star_minutes_retention, 6),
        "regime": regime,
    }


def _fit_blowout_logistic_from_samples(
    samples: Sequence[Tuple[float, float, int, int]],
) -> Dict[str, Any]:
    """
    Fits `logit P(clear_bench) = gamma_0 + gamma_1*|delta_S| - gamma_2*t_rem - gamma_cup*cup`
    from real Q4 PBP checkpoints `(abs_delta_s, t_rem_min, is_cup_group, cleared_label)`.
    Enforces positivity on `gamma_1 > 0`, `gamma_2 > 0`, `gamma_cup >= 0.50` (NBA Cup rule).
    """
    if len(samples) < 50:
        return {
            **DEFAULT_BLOWOUT_GAMMA,
            "support_n": int(len(samples)),
            "cup_support_n": 0,
            "fit_mode": "PRIOR_FALLBACK",
        }

    arr = np.asarray(samples, dtype=np.float64)
    abs_d = arr[:, 0]
    t_rem = arr[:, 1]
    cup = arr[:, 2]
    y = arr[:, 3]
    cup_n = int(np.sum(cup > 0.5))

    prior = np.array(
        [
            DEFAULT_BLOWOUT_GAMMA["gamma_0"],
            DEFAULT_BLOWOUT_GAMMA["gamma_1"],
            DEFAULT_BLOWOUT_GAMMA["gamma_2"],
            DEFAULT_BLOWOUT_GAMMA["gamma_cup"],
        ],
        dtype=np.float64,
    )

    def _loss(params: np.ndarray) -> float:
        g0, g1, g2, gc = params
        z = np.clip(g0 + g1 * abs_d - g2 * t_rem - gc * cup, -20.0, 20.0)
        nll = float(np.sum(np.log1p(np.exp(z)) - y * z))
        # Weak Gaussian prior anchored at NBA structural regime so sparse Cup tails never flip sign
        reg = 1.5 * float(np.sum((params - prior) ** 2))
        return nll + reg

    bounds = [(-8.0, 2.0), (0.05, 0.80), (0.05, 1.50), (0.50, 3.50)]
    res = optimize.minimize(_loss, x0=prior, method="L-BFGS-B", bounds=bounds)
    g0, g1, g2, gc = [float(v) for v in res.x]
    return {
        "gamma_0": round(g0, 5),
        "gamma_1": round(g1, 5),
        "gamma_2": round(g2, 5),
        "gamma_cup": round(gc, 5),
        "support_n": int(len(samples)),
        "cup_support_n": cup_n,
        "empirical_clear_rate": round(float(np.mean(y)), 5),
        "fit_mode": "LAKE_PBP_REGULARIZED_MLE",
    }


# ===========================================================================
# 4. Weimer (2023) Causal Momentum & Stoppage/Sub Cooling
# ===========================================================================


def is_mandatory_tv_timeout_mark(
    clock_sec_remaining: float,
    prior_tv_marks_triggered: Sequence[float] = (),
) -> Optional[float]:
    """
    Returns the mandatory TV timeout mark (540s=9:00, 360s=6:00, 180s=3:00) crossed
    at `clock_sec_remaining`, if not yet triggered in the quarter.
    """
    c_sec = float(clock_sec_remaining)
    triggered = {float(m) for m in prior_tv_marks_triggered}
    for mark in WEIMER_TV_TIMEOUT_MARKS_SEC:
        if mark not in triggered and c_sec <= mark:
            return mark
    return None


def apply_weimer_momentum_cooling(
    unanswered_run: int,
    stoppage_triggered: bool = False,
    hot_team_substituted: Optional[bool] = None,
    elapsed_since_stoppage_min: float = 0.0,
    clock_sec_remaining: Optional[float] = None,
    is_tv_timeout_mark: Optional[bool] = None,
    base_scoring_rate: float = 1.0,
) -> Dict[str, Any]:
    """
    Weimer, Steinert-Threlkeld & Coltin (2023, J. Sports Analytics):
      - Tracks unanswered scoring runs `r >= 6`.
      - When interrupted by mandatory TV timeout (9:00/6:00/3:00 mark) or timeout,
        applies the exact empirical 3-minute post-stoppage multiplier:
          * -6.57% (`beta = -0.068`) if no hot-team substitution
          * -16.1% (`beta = -0.176`) if hot team substitutes
          * -11.2% (`beta = -0.119`) pooled when sub indicator unknown
          *  0.0   after 4 minutes (`elapsed_since_stoppage_min >= 4.0`).
    """
    run_len = int(unanswered_run)
    elapsed = max(0.0, float(elapsed_since_stoppage_min))
    base_rate = float(base_scoring_rate)

    tv_mark_hit = bool(is_tv_timeout_mark) if is_tv_timeout_mark is not None else False
    if (not tv_mark_hit) and clock_sec_remaining is not None:
        # Within active TV-timeout mark window when stoppage occurs
        c_sec = float(clock_sec_remaining)
        tv_mark_hit = any(abs(c_sec - m) <= 5.0 or c_sec <= m for m in WEIMER_TV_TIMEOUT_MARKS_SEC)

    active_stoppage = bool(stoppage_triggered or is_tv_timeout_mark)
    qualifies = (run_len >= WEIMER_MIN_RUN) and active_stoppage and (elapsed < WEIMER_EXPIRY_MIN)

    if not qualifies:
        return {
            "unanswered_run": run_len,
            "stoppage_triggered": active_stoppage,
            "tv_timeout_mark_hit": tv_mark_hit,
            "hot_team_substituted": hot_team_substituted,
            "elapsed_since_stoppage_min": round(elapsed, 3),
            "cooling_active": False,
            "beta_applied": 0.0,
            "cooling_pct_change": 0.0,
            "scoring_multiplier": 1.0,
            "base_scoring_rate": round(base_rate, 6),
            "adjusted_scoring_rate": round(base_rate, 6),
            "regime": (
                "EXPIRED_AFTER_4_MIN"
                if (run_len >= WEIMER_MIN_RUN and active_stoppage and elapsed >= WEIMER_EXPIRY_MIN)
                else "NO_WEIMER_COOLING"
            ),
        }

    if hot_team_substituted is None:
        beta_full = WEIMER_BETA_POOLED
        pct_full = WEIMER_PCT_POOLED
        sub_regime = "POOLED_TV_TIMEOUT_COOLING"
    elif bool(hot_team_substituted):
        beta_full = WEIMER_BETA_HOT_SUB
        pct_full = WEIMER_PCT_HOT_SUB
        sub_regime = "HOT_TEAM_SUBSTITUTION_COUNTER_TRAP"
    else:
        beta_full = WEIMER_BETA_NO_SUB
        pct_full = WEIMER_PCT_NO_SUB
        sub_regime = "NO_SUB_PAUSE_COOLING"

    # Full empirical 3-minute post-stoppage effect on [0, 3.0], linear taper to 0.0 at 4.0 min
    if elapsed <= 3.0:
        decay = 1.0
    else:
        decay = max(0.0, 4.0 - elapsed)

    beta_eff = beta_full * decay
    pct_eff = pct_full * decay
    multiplier = 1.0 + pct_eff
    adj_rate = base_rate * multiplier

    return {
        "unanswered_run": run_len,
        "stoppage_triggered": active_stoppage,
        "tv_timeout_mark_hit": tv_mark_hit,
        "hot_team_substituted": hot_team_substituted,
        "elapsed_since_stoppage_min": round(elapsed, 3),
        "cooling_active": True,
        "beta_applied": round(beta_eff, 6),
        "cooling_pct_change": round(pct_eff, 6),
        "scoring_multiplier": round(multiplier, 6),
        "irr_exp_beta": round(math.exp(beta_eff), 6),
        "base_scoring_rate": round(base_rate, 6),
        "adjusted_scoring_rate": round(adj_rate, 6),
        "regime": sub_regime,
    }


# ===========================================================================
# 5. STOR 538 Foul-Up-3 Bridge + Trap-Blocker #13
# ===========================================================================


def evaluate_nba_foul_up_3_policy(
    shot_clock_sec: float,
    ft_pct: float = 0.78,
    three_pt_pct: float = 0.35,
    off_reb_prob: float = 0.30,
    putback_pts_q: float = 1.0,
    opp_ordinary_ppp: float = 1.12,
    home_ft_pct: float = 0.80,
    ot_win_prob: float = 0.50,
    game_clock_sec: float = 8.0,
    n_sims: int = 10000,
    seed: int = 538,
) -> Dict[str, Any]:
    """
    STOR 538 Foul-Up-3 Bridge reusing `simulate_foul_up_3_endgame` from
    `intelligence.streaming.muthukrishnan_stream_integrity_and_intake_gates`,
    enforcing **Trap-Blocker #13**:
      1. Hard `t_s >= 3.0` second veto against shooting-foul singularity.
      2. `E_2 = 2*p + o*(1-p)*q` and the `58.3%` OROFT=0.30 intentional-foul threshold
         instead of the naive `67.0%` threshold that ignores missed-FT offensive rebounds.
    """
    t_s = float(shot_clock_sec)
    p = max(0.0, min(1.0, float(ft_pct)))
    o = max(0.0, min(1.0, float(off_reb_prob)))
    q = max(0.0, float(putback_pts_q))
    e_poss = max(0.0, float(opp_ordinary_ppp))

    # Reuse STOR 538 Ch. 38 Monte Carlo simulator directly
    stor538_sim = simulate_foul_up_3_endgame(
        ft_pct=p,
        three_pt_pct=float(three_pt_pct),
        off_reb_prob=o,
        home_ft_pct=float(home_ft_pct),
        ot_win_prob=float(ot_win_prob),
        n_sims=int(n_sims),
        seed=int(seed),
    )

    # Exact Trap-Blocker #13 expected-points equations with OROFT
    e_2 = 2.0 * p + o * (1.0 - p) * q
    e_1 = p + (p * p) + o * (1.0 - p * p) * q

    # Solve E_2(p*, o, q) = e_poss and E_1(p*, o, q) = e_poss
    denom_e2 = 2.0 - o * q
    p_star_e2 = (e_poss - o * q) / denom_e2 if denom_e2 > 1e-9 else 0.0
    p_star_e2 = max(0.0, min(1.0, p_star_e2))

    oq = o * q
    if abs(1.0 - oq) > 1e-9:
        disc = 1.0 + (1.0 - oq) * (4.0 * e_poss - 4.0 * oq)
        p_star_e1 = (-1.0 + math.sqrt(max(0.0, disc))) / (2.0 * (1.0 - oq))
    else:
        p_star_e1 = max(0.0, e_poss - 1.0)
    p_star_e1 = max(0.0, min(1.0, p_star_e1))

    # Canonical Trap-Blocker #13 OROFT=0.30 benchmark threshold (58.3% vs naive 67.0%)
    active_ft_threshold = (
        OROFT_030_INTENTIONAL_FOUL_FT_THRESHOLD
        if abs(o - 0.30) <= 0.05 and abs(q - 1.0) <= 0.25 and abs(e_poss - 1.12) <= 0.05
        else round(p_star_e1, 4)
    )

    shot_clock_veto = bool(t_s < TRAP_BLOCKER_13_MIN_SHOT_CLOCK_SEC)
    oroft_trap_triggered = bool(
        (p >= active_ft_threshold)
        and (p < NAIVE_INTENTIONAL_FOUL_FT_THRESHOLD)
        and (o > 0.0)
    )
    intentional_foul_target_admissible = bool((not shot_clock_veto) and (p < active_ft_threshold))

    if shot_clock_veto:
        recommended_policy = "DEFEND_3PT"
        veto_reason = "TRAP_BLOCKER_13_SHOT_CLOCK_SINGULARITY_LT_3S"
    else:
        recommended_policy = str(stor538_sim["recommended_policy"])
        veto_reason = (
            "TRAP_BLOCKER_13_OROFT_THRESHOLD_EXCEEDED"
            if oroft_trap_triggered
            else "NONE"
        )

    return {
        "shot_clock_sec": round(t_s, 3),
        "game_clock_sec": round(float(game_clock_sec), 3),
        "ft_pct": round(p, 4),
        "three_pt_pct": round(float(three_pt_pct), 4),
        "off_reb_prob_oroft": round(o, 4),
        "putback_pts_q": round(q, 4),
        "opp_ordinary_ppp": round(e_poss, 4),
        "e_2_expected_ft_pts": round(e_2, 6),
        "e_1_expected_ft_pts": round(e_1, 6),
        "naive_ft_threshold": NAIVE_INTENTIONAL_FOUL_FT_THRESHOLD,
        "oroft_030_ft_threshold": OROFT_030_INTENTIONAL_FOUL_FT_THRESHOLD,
        "dynamic_e2_ft_threshold": round(p_star_e2, 4),
        "dynamic_e1_ft_threshold": round(p_star_e1, 4),
        "active_intentional_foul_ft_threshold": round(active_ft_threshold, 4),
        "trap_blocker_13_shot_clock_veto": shot_clock_veto,
        "trap_blocker_13_oroft_trap_triggered": oroft_trap_triggered,
        "intentional_foul_target_admissible": intentional_foul_target_admissible,
        "veto_reason": veto_reason,
        "recommended_policy": recommended_policy,
        "stor538_sim": stor538_sim,
    }


# ===========================================================================
# 6. Master Lake Profile Builder (2018-2026) -> nba_coach_mind_profiles.json
# ===========================================================================


def _extract_lake_coaching_dynamics(
    cutoff_date_str: str,
    cutoff_utc_iso: str,
    seasons: Sequence[int],
    lake_dir: Path,
    meta: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Single DuckDB + linear PBP pass over 2018-2026 (`< cutoff_date`) extracting:
      1. Chu & Swartz inter-foul durations & immediate coach hook rates `(Q, F)` by team.
      2. Q4 blowout bench-clearing checkpoints `(abs_delta_S, t_rem_min, is_cup_group, cleared)`.
      3. Weimer `r >= 6` unanswered runs interrupted by timeouts / TV marks.
    Never reads any bookmaker columns.
    """
    pbp_paths = _pbp_parquet_paths(lake_dir, seasons)
    pbp_list_sql = "[" + ",".join(f"'{p}'" for p in pbp_paths) + "]"

    game_meta: Dict[int, Dict[str, Any]] = meta["game_meta"]
    team_id_to_norm: Dict[int, str] = meta["team_id_to_norm"]
    starters_by_gt: Dict[Tuple[int, str], Set[int]] = meta["starters_by_game_team"]
    role_map: Dict[Tuple[int, str, int], str] = meta["role_tier_by_game_team_player"]

    con = duckdb.connect()
    try:
        rows = con.execute(
            f"""
            SELECT
                game_id,
                period_number,
                sequence_number,
                clock_display_value,
                team_id,
                home_team_id,
                away_team_id,
                type_text,
                scoring_play,
                score_value,
                away_score,
                home_score,
                athlete_id_1,
                athlete_id_2
            FROM read_parquet({pbp_list_sql}, union_by_name=True)
            WHERE period_number BETWEEN 1 AND 4
              AND game_date < '{cutoff_date_str}'
              AND available_at_utc < TIMESTAMPTZ '{cutoff_utc_iso}'
              AND (
                  type_text = 'Substitution'
                  OR type_text ILIKE '%Foul%'
                  OR type_text ILIKE '%Timeout%'
                  OR scoring_play = TRUE
              )
            ORDER BY game_id, period_number, sequence_number
            """
        ).fetchall()
    finally:
        con.close()

    # Accumulators
    foul_intervals: Dict[int, List[float]] = defaultdict(list)
    rim_foul_intervals: Dict[int, List[float]] = defaultdict(list)
    rim_protector_map: Dict[int, bool] = meta["rim_protector_by_player"]

    # Team hook tracking: team -> cell "Q{q}_F{k}" -> [hooked_count, total_count]
    team_hook_counts: Dict[str, Dict[str, List[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    league_hook_counts: Dict[str, List[int]] = defaultdict(lambda: [0, 0])
    team_low_foul_star_hooks: Dict[str, List[int]] = defaultdict(lambda: [0, 0])  # [hooked, total]
    league_low_foul_star_hooks: List[int] = [0, 0]

    # Q4 blowout logistic training samples & NBA Cup stats
    blowout_samples: List[Tuple[float, float, int, int]] = []
    team_blowout_samples: Dict[str, List[Tuple[float, float, int, int]]] = defaultdict(list)
    cup_blowout_cleared = [0, 0]
    non_cup_blowout_cleared = [0, 0]

    # Weimer run-stoppage tracker stats
    weimer_stats = {
        "runs_ge6_observed": 0,
        "runs_ge6_stopped_by_timeout_or_tv_mark": 0,
        "runs_stopped_with_hot_sub": 0,
        "runs_stopped_no_sub": 0,
        "team_hot_sub_trap_counts": defaultdict(lambda: [0, 0]),  # [hot_sub, total_stopped]
    }

    # Process stream game by game
    def _process_single_game(gid_i: int, evs: Sequence[Tuple[Any, ...]]) -> None:
        gm = game_meta.get(gid_i)
        if gm is None:
            return
        h_team = gm["home_team"]
        a_team = gm["away_team"]
        is_cup = 1 if gm["is_nba_cup_group"] else 0

        on_court: Dict[str, Set[int]] = {
            h_team: set(starters_by_gt.get((gid_i, h_team), set())),
            a_team: set(starters_by_gt.get((gid_i, a_team), set())),
        }
        if not on_court[h_team] or not on_court[a_team]:
            return

        # Player cumulative playing minutes & fouls in this game
        p_played_min: Dict[int, float] = defaultdict(float)
        p_last_foul_min: Dict[int, float] = {}
        p_fouls: Dict[int, int] = defaultdict(int)
        seen_off_foul_keys: Set[Tuple[int, str, int]] = set()

        # Pending foul hook checks: list of (team, pid, qtr, k_fouls, trigger_game_min, is_low_foul_star)
        pending_hooks: List[Tuple[str, int, int, int, float, bool]] = []

        # Q4 checkpoints at t_rem_min in {6.0, 4.0, 2.0}
        q4_checkpoints_left = [6.0, 4.0, 2.0]
        q4_recorded: List[Tuple[str, float, float, int]] = []  # (team, abs_diff, t_rem, cleared_now)
        stars_played_late: Dict[str, bool] = {h_team: False, a_team: False}

        # Weimer run state
        run_team: Optional[str] = None
        run_pts = 0
        tv_marks_hit_qtr: Dict[int, Set[float]] = {1: set(), 2: set(), 3: set(), 4: set()}
        active_stoppage_run: Optional[Tuple[str, float]] = None  # (hot_team, stoppage_elapsed_min)

        last_q = 1
        last_sec = 720.0

        def _advance_clock(new_q: int, new_sec: float) -> None:
            nonlocal last_q, last_sec
            while last_q < new_q:
                dt_min = max(0.0, last_sec) / 60.0
                for t_s in (h_team, a_team):
                    for pid in on_court[t_s]:
                        p_played_min[pid] += dt_min
                last_q += 1
                last_sec = 720.0
            dt_min = max(0.0, last_sec - new_sec) / 60.0
            if dt_min > 0.0:
                for t_s in (h_team, a_team):
                    for pid in on_court[t_s]:
                        p_played_min[pid] += dt_min
            last_sec = new_sec

        def _game_elapsed_min(q_i: int, s_rem: float) -> float:
            return float((q_i - 1) * 12.0 + (720.0 - s_rem) / 60.0)

        for ev in evs:
            _, qtr_i, _, clock_disp, tid, hid, aid, t_text, s_play, s_val, a_sc, h_sc, p1, p2 = ev
            q_i = int(qtr_i)
            s_rem = parse_clock_display_to_seconds_remaining(clock_disp)
            _advance_clock(q_i, s_rem)
            g_min = _game_elapsed_min(q_i, s_rem)

            # Resolve team
            ev_team: Optional[str] = None
            if tid is not None:
                if hid is not None and int(tid) == int(hid):
                    ev_team = h_team
                elif aid is not None and int(tid) == int(aid):
                    ev_team = a_team
                else:
                    ev_team = team_id_to_norm.get(int(tid))

            # Expire pending foul hook checks (> 0.6 min / 36s elapsed without sub-out)
            if pending_hooks:
                still_pending: List[Tuple[str, int, int, int, float, bool]] = []
                for h_t, h_pid, h_q, h_k, h_gmin, is_lfs in pending_hooks:
                    if g_min - h_gmin > 0.60:
                        ck = f"Q{h_q}_F{h_k}"
                        team_hook_counts[h_t][ck][1] += 1
                        league_hook_counts[ck][1] += 1
                        if is_lfs:
                            team_low_foul_star_hooks[h_t][1] += 1
                            league_low_foul_star_hooks[1] += 1
                    else:
                        still_pending.append((h_t, h_pid, h_q, h_k, h_gmin, is_lfs))
                pending_hooks = still_pending

            # Expire active Weimer stoppage check after 0.5 min without hot sub
            if active_stoppage_run is not None:
                hot_t, stop_gmin = active_stoppage_run
                if g_min - stop_gmin > 0.25:
                    weimer_stats["runs_stopped_no_sub"] += 1
                    weimer_stats["team_hot_sub_trap_counts"][hot_t][1] += 1
                    active_stoppage_run = None

            # Q4 blowout checkpoints
            if q_i == 4:
                t_rem_min = s_rem / 60.0
                if t_rem_min <= 2.0:
                    for side_t in (h_team, a_team):
                        for pid in on_court[side_t]:
                            if role_map.get((gid_i, side_t, pid)) in ("STAR_1", "STAR_2"):
                                stars_played_late[side_t] = True
                while q4_checkpoints_left and t_rem_min <= q4_checkpoints_left[0]:
                    cp = q4_checkpoints_left.pop(0)
                    diff_now = abs(int(h_sc or 0) - int(a_sc or 0))
                    if diff_now >= 10:
                        for side_t in (h_team, a_team):
                            stars_on = sum(
                                1
                                for pid in on_court[side_t]
                                if role_map.get((gid_i, side_t, pid)) in ("STAR_1", "STAR_2")
                            )
                            q4_recorded.append((side_t, float(diff_now), cp, 1 if stars_on == 0 else 0))

            t_str = str(t_text or "")
            if t_str == "Substitution" and ev_team is not None:
                p_in = int(p1 or 0)
                p_out = int(p2 or 0)
                if p_out > 0:
                    on_court[ev_team].discard(p_out)
                    # Check pending foul hook
                    new_pend: List[Tuple[str, int, int, int, float, bool]] = []
                    for h_t, h_pid, h_q, h_k, h_gmin, is_lfs in pending_hooks:
                        if h_t == ev_team and h_pid == p_out and (g_min - h_gmin <= 0.60):
                            ck = f"Q{h_q}_F{h_k}"
                            team_hook_counts[h_t][ck][0] += 1
                            team_hook_counts[h_t][ck][1] += 1
                            league_hook_counts[ck][0] += 1
                            league_hook_counts[ck][1] += 1
                            if is_lfs:
                                team_low_foul_star_hooks[h_t][0] += 1
                                team_low_foul_star_hooks[h_t][1] += 1
                                league_low_foul_star_hooks[0] += 1
                                league_low_foul_star_hooks[1] += 1
                        else:
                            new_pend.append((h_t, h_pid, h_q, h_k, h_gmin, is_lfs))
                    pending_hooks = new_pend
                if p_in > 0:
                    on_court[ev_team].add(p_in)
                if active_stoppage_run is not None and active_stoppage_run[0] == ev_team:
                    weimer_stats["runs_stopped_with_hot_sub"] += 1
                    weimer_stats["team_hot_sub_trap_counts"][ev_team][0] += 1
                    weimer_stats["team_hot_sub_trap_counts"][ev_team][1] += 1
                    active_stoppage_run = None
                continue

            # Foul processing
            is_off_to = t_str == "Offensive Foul Turnover"
            if t_str == "Offensive Foul" and p1:
                seen_off_foul_keys.add((q_i, str(clock_disp), int(p1)))
            if is_off_to and p1 and (q_i, str(clock_disp), int(p1)) in seen_off_foul_keys:
                continue

            if (t_str in PERSONAL_FOUL_TYPES or is_off_to) and p1 and ev_team is not None:
                pid = int(p1)
                prev_k = p_fouls[pid]
                if prev_k < 6:
                    cur_play_min = p_played_min[pid]
                    prev_play_min = p_last_foul_min.get(pid, 0.0)
                    dt_foul = cur_play_min - prev_play_min
                    if dt_foul >= 0.1:
                        foul_intervals[prev_k].append(dt_foul)
                        if rim_protector_map.get(pid, False):
                            rim_foul_intervals[prev_k].append(dt_foul)
                    p_last_foul_min[pid] = cur_play_min
                    new_k = prev_k + 1
                    p_fouls[pid] = new_k
                    if new_k <= 5:
                        rt = role_map.get((gid_i, ev_team, pid), "STARTER_3_5")
                        is_lfs = bool(
                            rt in ("STAR_1", "STAR_2")
                            and ((q_i == 2 and new_k == 2) or (q_i == 3 and new_k == 3))
                        )
                        pending_hooks.append((ev_team, pid, q_i, new_k, g_min, is_lfs))

            # Scoring run tracking for Weimer momentum
            if bool(s_play) and int(s_val or 0) > 0 and ev_team is not None:
                pts_scored = int(s_val)
                if run_team == ev_team:
                    run_pts += pts_scored
                else:
                    if run_pts >= WEIMER_MIN_RUN:
                        weimer_stats["runs_ge6_observed"] += 1
                    run_team = ev_team
                    run_pts = pts_scored

            # Stoppage / timeout trigger during r >= 6 run
            is_to = "Timeout" in t_str
            tv_mark = is_mandatory_tv_timeout_mark(s_rem, tv_marks_hit_qtr[q_i])
            if tv_mark is not None:
                tv_marks_hit_qtr[q_i].add(tv_mark)
            if run_pts >= WEIMER_MIN_RUN and run_team is not None and (is_to or tv_mark is not None):
                weimer_stats["runs_ge6_stopped_by_timeout_or_tv_mark"] += 1
                active_stoppage_run = (run_team, g_min)
                run_pts = 0
                run_team = None

        # Flush remaining hooks at game end
        for h_t, _, h_q, h_k, _, is_lfs in pending_hooks:
            ck = f"Q{h_q}_F{h_k}"
            team_hook_counts[h_t][ck][1] += 1
            league_hook_counts[ck][1] += 1
            if is_lfs:
                team_low_foul_star_hooks[h_t][1] += 1
                league_low_foul_star_hooks[1] += 1

        # Record Q4 blowout labels: cleared_now == 1 AND stars stayed off in <= 2:00
        for side_t, abs_d, cp, cleared_now in q4_recorded:
            truly_cleared = 1 if (cleared_now == 1 and not stars_played_late[side_t]) else 0
            sample = (abs_d, cp, is_cup, truly_cleared)
            blowout_samples.append(sample)
            team_blowout_samples[side_t].append(sample)
            if abs_d >= 15.0 and cp <= 4.0:
                if is_cup:
                    cup_blowout_cleared[0] += truly_cleared
                    cup_blowout_cleared[1] += 1
                else:
                    non_cup_blowout_cleared[0] += truly_cleared
                    non_cup_blowout_cleared[1] += 1

    # Single-pass streaming group by game_id (rows already ordered by game_id)
    cur_gid: Optional[int] = None
    cur_evs: List[Tuple[Any, ...]] = []
    for row in rows:
        gid_i = int(row[0])
        if cur_gid is None:
            cur_gid = gid_i
        if gid_i != cur_gid:
            _process_single_game(cur_gid, cur_evs)
            cur_gid = gid_i
            cur_evs = []
        cur_evs.append(row)
    if cur_gid is not None and cur_evs:
        _process_single_game(cur_gid, cur_evs)

    # Fit Chu & Swartz Gamma parameters (overall + rim protectors)
    gamma_overall = _fit_chu_swartz_gamma_from_intervals(foul_intervals)
    gamma_rim = _fit_chu_swartz_gamma_from_intervals(rim_foul_intervals, prior_map=gamma_overall)

    # Fit Q4 blowout logistic parameters
    blowout_global = _fit_blowout_logistic_from_samples(blowout_samples)
    blowout_by_team: Dict[str, Any] = {}
    for t_norm in CANONICAL_NBA_TEAMS:
        tsamp = team_blowout_samples.get(t_norm, [])
        if len(tsamp) >= 25:
            # Fit per-team intercept/slope shrunk toward global
            t_fit = _fit_blowout_logistic_from_samples(tsamp)
            w_t = min(0.65, len(tsamp) / (len(tsamp) + 80.0))
            blowout_by_team[t_norm] = {
                "gamma_0": round((1.0 - w_t) * blowout_global["gamma_0"] + w_t * t_fit["gamma_0"], 5),
                "gamma_1": round((1.0 - w_t) * blowout_global["gamma_1"] + w_t * t_fit["gamma_1"], 5),
                "gamma_2": round((1.0 - w_t) * blowout_global["gamma_2"] + w_t * t_fit["gamma_2"], 5),
                "gamma_cup": blowout_global["gamma_cup"],
                "support_n": int(len(tsamp)),
            }
        else:
            blowout_by_team[t_norm] = {**blowout_global, "support_n": int(len(tsamp))}

    # Coach foul-hook profiles & low-foul star over-sit flag
    lg_lfs_rate = league_low_foul_star_hooks[0] / max(1, league_low_foul_star_hooks[1])
    league_hook_rates = {
        ck: {
            "hook_rate": round(cnts[0] / max(1, cnts[1]), 4),
            "hooked_n": int(cnts[0]),
            "support_n": int(cnts[1]),
        }
        for ck, cnts in sorted(league_hook_counts.items())
    }

    foul_hook_by_team: Dict[str, Any] = {}
    for t_norm in CANONICAL_NBA_TEAMS:
        t_cells = {
            ck: {
                "hook_rate": round(cnts[0] / max(1, cnts[1]), 4),
                "hooked_n": int(cnts[0]),
                "support_n": int(cnts[1]),
            }
            for ck, cnts in sorted(team_hook_counts[t_norm].items())
        }
        lfs_h, lfs_n = team_low_foul_star_hooks[t_norm]
        t_lfs_rate = lfs_h / max(1, lfs_n)
        ratio = t_lfs_rate / max(0.01, lg_lfs_rate)
        over_sit_flag = bool(lfs_n >= 12 and ratio >= 1.25)
        foul_hook_by_team[t_norm] = {
            "low_foul_star_hook_rate": round(t_lfs_rate, 4),
            "league_low_foul_star_hook_rate": round(lg_lfs_rate, 4),
            "low_foul_star_hook_support_n": int(lfs_n),
            "low_foul_star_hook_ratio_vs_league": round(ratio, 4),
            "over_sits_low_foul_stars": over_sit_flag,
            "hook_rates_by_qtr_fouls": t_cells,
        }

    weimer_team_rates: Dict[str, Any] = {}
    for t_norm in CANONICAL_NBA_TEAMS:
        hs, tot_s = weimer_stats["team_hot_sub_trap_counts"][t_norm]
        weimer_team_rates[t_norm] = {
            "runs_stopped_n": int(tot_s),
            "hot_team_sub_count": int(hs),
            "hot_team_sub_counter_trap_rate": round(hs / max(1, tot_s), 4),
        }

    return {
        "chu_swartz_gamma_params": {
            "all_players": {str(k): v for k, v in gamma_overall.items()},
            "rim_protectors": {str(k): v for k, v in gamma_rim.items()},
        },
        "league_foul_hook_rates": league_hook_rates,
        "foul_hook_by_team": foul_hook_by_team,
        "blowout_pull_global": blowout_global,
        "blowout_pull_by_team": blowout_by_team,
        "nba_cup_vs_non_cup_15plus_4m": {
            "cup_cleared_n": int(cup_blowout_cleared[0]),
            "cup_total_n": int(cup_blowout_cleared[1]),
            "cup_clear_rate": round(cup_blowout_cleared[0] / max(1, cup_blowout_cleared[1]), 4),
            "non_cup_cleared_n": int(non_cup_blowout_cleared[0]),
            "non_cup_total_n": int(non_cup_blowout_cleared[1]),
            "non_cup_clear_rate": round(non_cup_blowout_cleared[0] / max(1, non_cup_blowout_cleared[1]), 4),
        },
        "weimer_momentum_lake_summary": {
            "runs_ge6_observed": int(weimer_stats["runs_ge6_observed"]),
            "runs_ge6_stopped_by_timeout_or_tv_mark": int(
                weimer_stats["runs_ge6_stopped_by_timeout_or_tv_mark"]
            ),
            "runs_stopped_with_hot_sub": int(weimer_stats["runs_stopped_with_hot_sub"]),
            "runs_stopped_no_sub": int(weimer_stats["runs_stopped_no_sub"]),
            "weimer_empirical_betas": {
                "beta_pooled": WEIMER_BETA_POOLED,
                "pct_pooled": WEIMER_PCT_POOLED,
                "beta_no_sub": WEIMER_BETA_NO_SUB,
                "pct_no_sub": WEIMER_PCT_NO_SUB,
                "beta_hot_sub": WEIMER_BETA_HOT_SUB,
                "pct_hot_sub": WEIMER_PCT_HOT_SUB,
                "expiry_min": WEIMER_EXPIRY_MIN,
            },
            "by_team": weimer_team_rates,
        },
    }


def build_nba_coach_mind_profiles(
    cutoff_date: str = "2026-07-01",
    seasons: Sequence[int] = tuple(range(2018, 2027)),
    lake_dir: Path = DEFAULT_LAKE_DIR,
    pre_stage5_context: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Build the complete NBA Coach Mind profile artifact from lake PBP (2018-2026)
    strictly `< cutoff_date`, sealed against bookmaker contamination pre-Stage 5.
    """
    if pre_stage5_context is not None:
        assert_zero_bookmaker_contamination_pre_stage5(pre_stage5_context, path="coach_mind_build_context")

    cutoff_date_str, cutoff_utc_iso = _parse_cutoff_bounds(cutoff_date)
    con = duckdb.connect()
    try:
        meta = _load_causal_game_and_role_metadata(
            con=con,
            lake_dir=lake_dir,
            cutoff_date_str=cutoff_date_str,
            cutoff_utc_iso=cutoff_utc_iso,
            seasons=seasons,
        )
    finally:
        con.close()

    rot_trees = build_coach_rotation_stint_trees(
        cutoff_date=cutoff_date,
        seasons=seasons,
        lake_dir=lake_dir,
        pre_stage5_context=pre_stage5_context,
        _cached_meta=meta,
    )
    dynamics = _extract_lake_coaching_dynamics(
        cutoff_date_str=cutoff_date_str,
        cutoff_utc_iso=cutoff_utc_iso,
        seasons=seasons,
        lake_dir=lake_dir,
        meta=meta,
    )

    # Also build per-team composite profiles for quick O(1) runtime lookup
    team_profiles: Dict[str, Any] = {}
    for t_norm in CANONICAL_NBA_TEAMS:
        team_profiles[t_norm] = {
            "team": t_norm,
            "rotation_stint_tree": rot_trees["trees_by_team"].get(t_norm, {}),
            "star_staggering": rot_trees["star_staggering_by_team"].get(t_norm, {}),
            "foul_hook_profile": dynamics["foul_hook_by_team"].get(t_norm, {}),
            "blowout_pull_params": dynamics["blowout_pull_by_team"].get(t_norm, dynamics["blowout_pull_global"]),
            "weimer_momentum_profile": dynamics["weimer_momentum_lake_summary"]["by_team"].get(t_norm, {}),
        }

    # Evaluate canonical Trap-Blocker #13 reference check for artifact self-audit
    trap13_ref = evaluate_nba_foul_up_3_policy(
        shot_clock_sec=8.0,
        ft_pct=0.62,
        three_pt_pct=0.35,
        off_reb_prob=0.30,
        putback_pts_q=1.0,
        opp_ordinary_ppp=1.12,
    )

    payload: Dict[str, Any] = {
        "schema_version": "nba_coach_mind_profiles_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "causality": {
            "cutoff_date": cutoff_date_str,
            "cutoff_utc": cutoff_utc_iso,
            "seasons": [int(s) for s in seasons],
            "lake_dir": lake_dir.relative_to(REPO_ROOT).as_posix(),
            "max_game_date_seen": meta["max_game_date"],
            "max_available_at_utc_seen": meta["max_avail_utc"],
            "strictly_lt_cutoff_verified": bool(
                (meta["max_game_date"] or "") < cutoff_date_str
                and (meta["max_avail_utc"] or "") < cutoff_utc_iso
            ),
            "team_games_processed": rot_trees["causality"]["team_games_processed"],
            "substitutions_processed": rot_trees["causality"]["substitutions_processed"],
            "zero_bookmaker_pre_stage5": True,
        },
        "global_models": {
            "chu_swartz_gamma_params": dynamics["chu_swartz_gamma_params"],
            "league_foul_hook_rates": dynamics["league_foul_hook_rates"],
            "blowout_pull_global": dynamics["blowout_pull_global"],
            "nba_cup_vs_non_cup_15plus_4m": dynamics["nba_cup_vs_non_cup_15plus_4m"],
            "weimer_momentum_cooling": dynamics["weimer_momentum_lake_summary"],
            "trap_blocker_13_foul_up_3_reference": trap13_ref,
            "league_fallback_rotation_tree": rot_trees["league_fallback_tree"],
        },
        "teams": team_profiles,
    }

    seal = assert_zero_bookmaker_contamination_pre_stage5(payload, path="nba_coach_mind_profiles")
    payload["causality"]["zero_bookmaker_seal_sha256"] = seal
    return payload


def write_nba_coach_mind_profiles(
    out_path: Path = DEFAULT_PROFILES_PATH,
    cutoff_date: str = "2026-07-01",
    seasons: Sequence[int] = tuple(range(2018, 2027)),
    lake_dir: Path = DEFAULT_LAKE_DIR,
) -> Dict[str, Any]:
    profiles = build_nba_coach_mind_profiles(
        cutoff_date=cutoff_date,
        seasons=seasons,
        lake_dir=lake_dir,
    )
    text = json.dumps(profiles, indent=2, ensure_ascii=True) + "\n"
    if not text.isascii():
        raise ValueError("Generated NBA coach mind profiles contain non-ASCII bytes")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="ascii")
    return profiles


def main() -> None:
    parser = argparse.ArgumentParser(description="Build causal NBA Coach Mind profiles from lake PBP (2018-2026).")
    parser.add_argument("--cutoff-date", default="2026-07-01", help="Strict < cutoff_date (YYYY-MM-DD or ISO UTC).")
    parser.add_argument("--out", default=str(DEFAULT_PROFILES_PATH), help="Output JSON path.")
    args = parser.parse_args()

    out_p = Path(args.out)
    profiles = write_nba_coach_mind_profiles(
        out_path=out_p,
        cutoff_date=args.cutoff_date,
        seasons=tuple(range(2018, 2027)),
    )
    summary = {
        "out": out_p.relative_to(REPO_ROOT).as_posix() if out_p.is_relative_to(REPO_ROOT) else str(out_p),
        "teams_count": len(profiles["teams"]),
        "causality": profiles["causality"],
        "blowout_pull_global": profiles["global_models"]["blowout_pull_global"],
        "nba_cup_vs_non_cup_15plus_4m": profiles["global_models"]["nba_cup_vs_non_cup_15plus_4m"],
        "chu_swartz_all_players": profiles["global_models"]["chu_swartz_gamma_params"]["all_players"],
        "weimer_runs_ge6": profiles["global_models"]["weimer_momentum_cooling"]["runs_ge6_observed"],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
