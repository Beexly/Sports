"""
Stream 16D: Causal Penalty Discipline, YAC Resilience & Defender Coverage Engine
================================================================================

Strictly causal (`week < as_of_week` in 2026 + shrunk 2025/2024 NFLverse PBP priors)
team-level evaluation of:
  1. Promoted OOS-verified signals (2026 REG Weeks 4-10 walk-forward beats baseline MSE):
     - `off_yac_share_resilience` (offensive yards after catch per completion, k = 12)
     - `def_yac_per_cmp_suppression` (defensive YAC suppression per completion allowed, k = 12)
     - `def_pass_breakup_rate` (defensive pass-breakup rate per pass attempt, k = 12)
  2. Honest Null-Hold Signals (`production_weight = 0.0` strictly):
     - `off_penalty_discipline_epa` (fails OOS baseline MSE on 2026 Weeks 4-10)
     - `def_dpi_roughing_rate` (fails OOS baseline MSE on 2026 Weeks 4-10)
  3. Week >= 11 PFR Micro Overlay (`data/engine/sources/pfr_2026_*.csv`):
     - `get_week11_plus_pfr_player_coverage_penalty_overlay()` enforces
       `causal_eligible = (target_week >= 11)` so cumulative PFR tables NEVER leak
       into Weeks 1-10 backtests.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from intelligence.coaching._shared_nflverse_cache import (
    read_parquet_cached,
    resolve_live_2026_parquet,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PBP_2026_PATH = resolve_live_2026_parquet("pbp")
PBP_2025_PATH = REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2025.parquet"
PBP_2024_PATH = REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2024.parquet"
PFR_SOURCES_DIR = REPO_ROOT / "data" / "engine" / "sources"
GATE_OUT_PATH = REPO_ROOT / "data" / "engine" / "stream_16d_oos_gate_2026.json"

TEAM_MAP: Dict[str, str] = {
    "ARI": "ARI", "ARZ": "ARI",
    "ATL": "ATL",
    "BAL": "BAL", "BLT": "BAL",
    "BUF": "BUF",
    "CAR": "CAR",
    "CHI": "CHI",
    "CIN": "CIN",
    "CLE": "CLE", "CLV": "CLE",
    "DAL": "DAL",
    "DEN": "DEN",
    "DET": "DET",
    "GB": "GB", "GNB": "GB",
    "HOU": "HOU", "HST": "HOU",
    "IND": "IND",
    "JAX": "JAX", "JAC": "JAX",
    "KC": "KC", "KAN": "KC",
    "LA": "LAR", "LAR": "LAR", "STL": "LAR",
    "LAC": "LAC", "SD": "LAC",
    "LV": "LV", "LVR": "LV", "OAK": "LV",
    "MIA": "MIA",
    "MIN": "MIN",
    "NE": "NE", "NWE": "NE",
    "NO": "NO", "NOR": "NO",
    "NYG": "NYG",
    "NYJ": "NYJ",
    "PHI": "PHI",
    "PIT": "PIT",
    "SEA": "SEA",
    "SF": "SF", "SFO": "SF",
    "TB": "TB", "TAM": "TB",
    "TEN": "TEN",
    "WAS": "WAS", "WSH": "WAS",
}
CANON_32_TEAMS = frozenset(TEAM_MAP.values())
DPI_ROUGH_TYPES = frozenset(
    {
        "Defensive Pass Interference",
        "Defensive Holding",
        "Unnecessary Roughness",
        "Roughing the Passer",
    }
)
PBP_COLS = [
    "season_type",
    "week",
    "game_id",
    "posteam",
    "defteam",
    "pass_attempt",
    "complete_pass",
    "yards_after_catch",
    "epa",
    "penalty",
    "penalty_team",
    "penalty_type",
    "pass_defense_1_player_name",
]

_CACHE: Dict[str, Any] = {}
_PROFILE_CACHE: Dict[Optional[int], Dict[str, Any]] = {}


def _norm_tm(team: Any) -> str:
    raw = str(team or "").strip().upper()
    if raw in ("NAN", "NONE", "NULL", ""):
        return ""
    return TEAM_MAP.get(raw, raw)


def _clamp(val: float, lo: float, hi: float) -> float:
    f = float(val)
    if not math.isfinite(f):
        return 0.0
    return max(lo, min(hi, f))


def _mse(y: Sequence[float], p: Sequence[float]) -> float:
    if not y:
        return 0.0
    ya = np.asarray(y, dtype=float)
    pa = np.asarray(p, dtype=float)
    return float(np.mean((ya - pa) ** 2))


def _corr(y: Sequence[float], p: Sequence[float]) -> float:
    if len(y) < 3:
        return 0.0
    ya = np.asarray(y, dtype=float)
    pa = np.asarray(p, dtype=float)
    if np.std(ya) < 1e-12 or np.std(pa) < 1e-12:
        return 0.0
    c = float(np.corrcoef(ya, pa)[0, 1])
    return c if math.isfinite(c) else 0.0


def _team_weeks_from_pbp(path: Path, season: int) -> pd.DataFrame:
    if not path.is_file():
        return pd.DataFrame()
    df = read_parquet_cached(path, columns=PBP_COLS)
    p = df[(df["season_type"] == "REG") & df["epa"].notna()].copy()
    if p.empty:
        return pd.DataFrame()

    p["posteam"] = p["posteam"].map(_norm_tm)
    p["defteam"] = p["defteam"].map(_norm_tm)
    p["p_team"] = p["penalty_team"].map(_norm_tm)
    p["is_off_pen"] = ((p["penalty"] == 1) & (p["p_team"] == p["posteam"])).astype(float)
    p["off_pen_epa"] = np.where(p["is_off_pen"] == 1.0, p["epa"], 0.0)
    p["is_dpi_rough"] = (
        (p["penalty"] == 1)
        & (p["p_team"] == p["defteam"])
        & p["penalty_type"].isin(DPI_ROUGH_TYPES)
    ).astype(float)
    p["has_pbu"] = p["pass_defense_1_player_name"].notna().astype(float)

    off_df = p[p["posteam"].isin(CANON_32_TEAMS)]
    def_df = p[p["defteam"].isin(CANON_32_TEAMS)]
    if off_df.empty or def_df.empty:
        return pd.DataFrame()

    off_base = (
        off_df.groupby(["week", "posteam"], sort=True)["off_pen_epa"]
        .mean()
        .mul(-1.0)
        .rename("off_penalty_discipline_epa")
        .reset_index()
        .rename(columns={"posteam": "team"})
    )
    def_base = (
        def_df.groupby(["week", "defteam"], sort=True)["is_dpi_rough"]
        .sum()
        .rename("_dpi_sum")
        .reset_index()
        .rename(columns={"defteam": "team"})
    )
    tw = off_base.merge(def_base, on=["week", "team"], how="inner")
    if tw.empty:
        return pd.DataFrame()

    ocmp = off_df[(off_df["complete_pass"] == 1) & off_df["yards_after_catch"].notna()]
    off_yac = (
        ocmp.groupby(["week", "posteam"], sort=True)["yards_after_catch"]
        .mean()
        .rename("off_yac_share_resilience")
        .reset_index()
        .rename(columns={"posteam": "team"})
    )
    dcmp = def_df[(def_df["complete_pass"] == 1) & def_df["yards_after_catch"].notna()]
    def_yac = (
        dcmp.groupby(["week", "defteam"], sort=True)["yards_after_catch"]
        .mean()
        .mul(-1.0)
        .rename("def_yac_per_cmp_suppression")
        .reset_index()
        .rename(columns={"defteam": "team"})
    )
    dpass = def_df[def_df["pass_attempt"] == 1]
    dpass_agg = (
        dpass.groupby(["week", "defteam"], sort=True)["has_pbu"]
        .agg(_dpass_n="count", def_pass_breakup_rate="mean")
        .reset_index()
        .rename(columns={"defteam": "team"})
    )

    tw = tw.merge(off_yac, on=["week", "team"], how="left")
    tw = tw.merge(def_yac, on=["week", "team"], how="left")
    tw = tw.merge(dpass_agg, on=["week", "team"], how="left")
    tw["def_dpi_roughing_rate"] = (
        tw["_dpi_sum"].astype(float) / tw["_dpass_n"].fillna(0).clip(lower=1).astype(float)
    )
    tw["season"] = season
    tw["week"] = tw["week"].astype(int)
    return tw[
        [
            "season",
            "week",
            "team",
            "off_penalty_discipline_epa",
            "def_dpi_roughing_rate",
            "def_yac_per_cmp_suppression",
            "def_pass_breakup_rate",
            "off_yac_share_resilience",
        ]
    ]


def _load_frames() -> Dict[str, pd.DataFrame]:
    if "frames" not in _CACHE:
        # 2024 frame is not consumed by Stream 16D; skip redundant PBP_2024_PATH read.
        tw25 = _team_weeks_from_pbp(PBP_2025_PATH, 2025)
        tw26 = _team_weeks_from_pbp(PBP_2026_PATH, 2026)
        _CACHE["frames"] = {"tw24": pd.DataFrame(), "tw25": tw25, "tw26": tw26}
    return _CACHE["frames"]


def _causal_eb_value(
    hist26: pd.DataFrame,
    tw25: pd.DataFrame,
    team: str,
    col: str,
    b_prior: float,
    k_shrink: float,
    lg26: float,
    lg25: float,
) -> float:
    th = hist26[hist26["team"] == team][col].dropna()
    t25 = tw25[tw25["team"] == team][col].dropna() if not tw25.empty else pd.Series(dtype=float)
    prior_val = lg26
    if not t25.empty:
        prior_val = lg26 + b_prior * (float(t25.mean()) - lg25)
    n = len(th)
    raw_v = float(th.mean()) if n > 0 else prior_val
    return float((n * raw_v + k_shrink * prior_val) / (n + k_shrink)) if (n + k_shrink) > 0 else lg26


def compute_causal_16d_profiles(as_of_week: Optional[int] = None) -> Dict[str, Any]:
    """Compute strictly causal (`week < as_of_week`) 32-team Stream 16D profiles."""
    if as_of_week in _PROFILE_CACHE:
        return _PROFILE_CACHE[as_of_week]

    frames = _load_frames()
    tw25: pd.DataFrame = frames["tw25"]
    tw26: pd.DataFrame = frames["tw26"]
    if tw26.empty and tw25.empty:
        return {"available": False, "as_of_week": as_of_week or 1, "team_count": 0, "teams": {}}

    max_wk = int(tw26["week"].max()) if not tw26.empty else 0
    ref_week = (max_wk + 1) if as_of_week is None else int(as_of_week)
    hist = tw26[tw26["week"] < ref_week] if not tw26.empty else pd.DataFrame()
    use_frame = hist if not hist.empty else tw25

    metrics_specs = (
        ("off_yac_share_resilience", 0.45, 12.0),
        ("def_yac_per_cmp_suppression", 0.45, 12.0),
        ("def_pass_breakup_rate", 0.45, 12.0),
        ("off_penalty_discipline_epa", 0.45, 12.0),
        ("def_dpi_roughing_rate", 0.45, 12.0),
    )

    lg_map: Dict[str, float] = {}
    lg25_map: Dict[str, float] = {}
    for col, _, _ in metrics_specs:
        lg25_val = float(tw25[col].dropna().mean()) if (not tw25.empty and not tw25[col].dropna().empty) else 0.0
        lg_val = float(use_frame[col].dropna().mean()) if not use_frame[col].dropna().empty else lg25_val
        lg_map[col] = lg_val
        lg25_map[col] = lg25_val

    raw_by_team: Dict[str, Dict[str, float]] = {}
    for tm in sorted(CANON_32_TEAMS):
        rec: Dict[str, float] = {}
        for col, bp, ks in metrics_specs:
            rec[col] = _causal_eb_value(
                hist26=hist if not hist.empty else pd.DataFrame(columns=["team", col]),
                tw25=tw25,
                team=tm,
                col=col,
                b_prior=bp,
                k_shrink=ks,
                lg26=lg_map[col],
                lg25=lg25_map[col],
            )
        raw_by_team[tm] = rec

    teams_out: Dict[str, Dict[str, float]] = {tm: {} for tm in CANON_32_TEAMS}
    for col, _, _ in metrics_specs:
        arr = np.array([raw_by_team[tm][col] for tm in sorted(CANON_32_TEAMS)], dtype=float)
        mu = float(np.mean(arr))
        sd = max(1e-8, float(np.std(arr)))
        for tm in sorted(CANON_32_TEAMS):
            teams_out[tm][f"{col}_z"] = round(_clamp((raw_by_team[tm][col] - mu) / sd, -3.0, 3.0), 6)
            teams_out[tm][col] = round(raw_by_team[tm][col], 6)

    out = {
        "schema": "stream_16d_profiles_v1",
        "available": True,
        "as_of_week": ref_week,
        "team_count": len(teams_out),
        "teams": teams_out,
    }
    _PROFILE_CACHE[as_of_week] = out
    return out


def evaluate_causal_16d_penalty_coverage_matchup(
    away_team: str,
    home_team: str,
    context: Optional[Mapping[str, Any]] = None,
    as_of_week: Optional[int] = None,
) -> Dict[str, Any]:
    """Symmetric, bounded Stream 16D matchup edges with strict NULL_HOLD at 0.0."""
    aw = _norm_tm(away_team)
    hm = _norm_tm(home_team)
    prof = compute_causal_16d_profiles(as_of_week=as_of_week)
    teams = prof.get("teams") or {}

    if aw not in teams or hm not in teams:
        return {
            "schema": "stream_16d_matchup_v1",
            "available": False,
            "as_of_week": prof.get("as_of_week", 1),
            "away_team": aw,
            "home_team": hm,
            "stream_16d_away_yac_resilience_edge": 0.0,
            "stream_16d_home_yac_resilience_edge": 0.0,
            "stream_16d_away_def_yac_suppression_edge": 0.0,
            "stream_16d_home_def_yac_suppression_edge": 0.0,
            "stream_16d_away_def_pbu_edge": 0.0,
            "stream_16d_home_def_pbu_edge": 0.0,
            "stream_16d_away_null_hold_edge": 0.0,
            "stream_16d_home_null_hold_edge": 0.0,
            "stream_16d_net_pen_cov_diff": 0.0,
        }

    ctx = context or {}
    wind_mph = float(ctx.get("wind_mph", 0.0) or 0.0)
    is_indoor = bool(ctx.get("is_indoor", False))
    pass_damp = 1.0 if is_indoor else max(0.75, 1.0 - max(0.0, wind_mph - 12.0) * 0.015)

    ap, hp = teams[aw], teams[hm]

    # Promoted components ONLY (`production_weight = 1.0`) paired offense vs opposing defense
    aw_yac = round(_clamp(0.0045 * pass_damp * float(ap["off_yac_share_resilience_z"]), -0.018, 0.018), 6)
    hm_yac = round(_clamp(0.0045 * pass_damp * float(hp["off_yac_share_resilience_z"]), -0.018, 0.018), 6)

    # Higher opp def_yac_per_cmp_suppression_z penalizes offense's YAC room -> negative offense edge
    aw_sup = round(_clamp(-0.0035 * pass_damp * float(hp["def_yac_per_cmp_suppression_z"]), -0.015, 0.015), 6)
    hm_sup = round(_clamp(-0.0035 * pass_damp * float(ap["def_yac_per_cmp_suppression_z"]), -0.015, 0.015), 6)

    # Higher opp def_pass_breakup_rate_z tightens coverage -> negative passing edge for offense
    aw_pbu = round(_clamp(-0.0030 * pass_damp * float(hp["def_pass_breakup_rate_z"]), -0.012, 0.012), 6)
    hm_pbu = round(_clamp(-0.0030 * pass_damp * float(ap["def_pass_breakup_rate_z"]), -0.012, 0.012), 6)

    net_diff = round((aw_yac + aw_sup + aw_pbu) - (hm_yac + hm_sup + hm_pbu), 6)
    return {
        "schema": "stream_16d_matchup_v1",
        "available": True,
        "as_of_week": prof["as_of_week"],
        "away_team": aw,
        "home_team": hm,
        "stream_16d_away_yac_resilience_edge": aw_yac,
        "stream_16d_home_yac_resilience_edge": hm_yac,
        "stream_16d_away_def_yac_suppression_edge": aw_sup,
        "stream_16d_home_def_yac_suppression_edge": hm_sup,
        "stream_16d_away_def_pbu_edge": aw_pbu,
        "stream_16d_home_def_pbu_edge": hm_pbu,
        "stream_16d_away_null_hold_edge": 0.0,
        "stream_16d_home_null_hold_edge": 0.0,
        "stream_16d_net_pen_cov_diff": net_diff,
    }


def evaluate_causal_16d_walkforward_oos(
    eval_weeks: Iterable[int] = range(4, 11),
) -> Dict[str, Any]:
    """Strict walk-forward OOS evaluation on 2026 Weeks 4-10 across promoted and null-held signals."""
    frames = _load_frames()
    tw25: pd.DataFrame = frames["tw25"]
    tw26: pd.DataFrame = frames["tw26"]
    if tw26.empty:
        return {
            "schema": "stream_16d_walkforward_oos_v1",
            "n_team_games": 0,
            "all_promoted_components_beat_baseline": False,
        }

    specs = (
        ("off_yac_share_resilience", 0.45, 12.0, True),
        ("def_yac_per_cmp_suppression", 0.45, 12.0, True),
        ("def_pass_breakup_rate", 0.45, 12.0, True),
        ("off_penalty_discipline_epa", 0.45, 12.0, False),
        ("def_dpi_roughing_rate", 0.45, 12.0, False),
    )

    records: Dict[str, Dict[str, List[float]]] = {
        col: {"y": [], "base": [], "raw": [], "eb": []} for col, _, _, _ in specs
    }
    for w in eval_weeks:
        hist = tw26[tw26["week"] < w]
        cur = tw26[tw26["week"] == w]
        if hist.empty or cur.empty:
            continue
        for col, bp, ks, _ in specs:
            lg = float(hist[col].dropna().mean())
            lg25 = float(tw25[col].dropna().mean()) if (not tw25.empty and not tw25[col].dropna().empty) else lg
            for _, row in cur.iterrows():
                yv = row.get(col)
                if pd.isna(yv):
                    continue
                tm = str(row["team"])
                th = hist[hist["team"] == tm][col].dropna()
                raw_v = float(th.mean()) if not th.empty else lg
                eb_v = _causal_eb_value(hist, tw25, tm, col, bp, ks, lg, lg25)
                records[col]["y"].append(float(yv))
                records[col]["base"].append(lg)
                records[col]["raw"].append(raw_v)
                records[col]["eb"].append(eb_v)

    components: Dict[str, Dict[str, Any]] = {}
    promoted_list: List[str] = []
    null_list: List[str] = []
    all_promoted_beat = True

    for col, bp, ks, promoted in specs:
        rec = records[col]
        bmse = _mse(rec["y"], rec["base"])
        rmse = _mse(rec["y"], rec["raw"])
        emse = _mse(rec["y"], rec["eb"])
        beats_base = bool(emse < bmse)
        beats_raw = bool(emse < rmse)
        if promoted and not beats_base:
            all_promoted_beat = False
        pw = 1.0 if (promoted and beats_base) else 0.0
        (promoted_list if pw == 1.0 else null_list).append(col)
        components[col] = {
            "n": len(rec["y"]),
            "promoted": promoted,
            "production_weight": pw,
            "b_prior": bp,
            "k": ks,
            "baseline_mse": round(bmse, 6),
            "raw_mse": round(rmse, 6),
            "eb_mse": round(emse, 6),
            "beats_baseline": beats_base,
            "beats_raw": beats_raw,
            "oos_corr": round(_corr(rec["y"], rec["eb"]), 4),
        }

    return {
        "schema": "stream_16d_walkforward_oos_v1",
        "eval_weeks": list(eval_weeks),
        "n_team_games": int(len(records["def_pass_breakup_rate"]["y"])),
        "components": components,
        "promoted_components": promoted_list,
        "null_hold_components": null_list,
        "all_promoted_components_beat_baseline": all_promoted_beat,
    }


def _safe_mean_team(df: pd.DataFrame, team_col: str, team: str, val_col: str) -> float:
    if df.empty or team_col not in df.columns or val_col not in df.columns:
        return 0.0
    sub = df[df[team_col].map(_norm_tm) == team]
    if sub.empty:
        return 0.0
    vals = pd.to_numeric(sub[val_col], errors="coerce").dropna()
    return float(vals.mean()) if not vals.empty else 0.0


def _safe_sum_team(df: pd.DataFrame, team_col: str, team: str, val_col: str) -> float:
    if df.empty or team_col not in df.columns or val_col not in df.columns:
        return 0.0
    sub = df[df[team_col].map(_norm_tm) == team]
    if sub.empty:
        return 0.0
    vals = pd.to_numeric(sub[val_col], errors="coerce").dropna()
    return float(vals.sum()) if not vals.empty else 0.0


def get_week11_plus_pfr_player_coverage_penalty_overlay(
    away_team: str,
    home_team: str,
    target_week: int,
    sources_dir: Path = PFR_SOURCES_DIR,
) -> Dict[str, Any]:
    """Strictly causal Week >= 11 PFR micro overlay built from extracted 2026 CSVs."""
    aw = _norm_tm(away_team)
    hm = _norm_tm(home_team)
    if int(target_week) <= 10:
        return {
            "schema": "stream_16d_pfr_week11_overlay_v1",
            "causal_eligible": False,
            "target_week": int(target_week),
            "away_team": aw,
            "home_team": hm,
            "away_overlay": 0.0,
            "home_overlay": 0.0,
            "net_overlay": 0.0,
            "reason": "STRICT_CAUSAL_BLOCK_W1_TO_W10",
        }

    pen_df = pd.read_csv(sources_dir / "pfr_2026_player_penalties.csv") if (sources_dir / "pfr_2026_player_penalties.csv").is_file() else pd.DataFrame()
    def_df = pd.read_csv(sources_dir / "pfr_2026_player_defense_coverage_rush_tackles.csv") if (sources_dir / "pfr_2026_player_defense_coverage_rush_tackles.csv").is_file() else pd.DataFrame()
    rec_df = pd.read_csv(sources_dir / "pfr_2026_player_receiving_advanced.csv") if (sources_dir / "pfr_2026_player_receiving_advanced.csv").is_file() else pd.DataFrame()
    qb_df = pd.read_csv(sources_dir / "pfr_2026_qb_passing_advanced.csv") if (sources_dir / "pfr_2026_qb_passing_advanced.csv").is_file() else pd.DataFrame()

    def _team_summary(tm: str) -> Dict[str, float]:
        pen_tot = _safe_sum_team(pen_df, "team", tm, "penalties")
        def_pr = _safe_mean_team(def_df, "team_name_abbr", tm, "def_pass_rating")
        def_miss = _safe_mean_team(def_df, "team_name_abbr", tm, "tackles_missed_pct")
        rec_yac = _safe_mean_team(rec_df, "team_name_abbr", tm, "rec_yac_per_rec")
        qb_pocket = _safe_mean_team(qb_df, "team_name_abbr", tm, "pocket_time")
        return {
            "total_penalties_flagged": round(pen_tot, 2),
            "mean_def_pass_rating_allowed": round(def_pr, 2),
            "mean_def_missed_tackle_pct": round(def_miss, 2),
            "mean_rec_yac_per_rec": round(rec_yac, 2),
            "mean_qb_pocket_time": round(qb_pocket, 3),
        }

    aw_s = _team_summary(aw)
    hm_s = _team_summary(hm)
    # Positive net means away holds cleaner YAC + tighter defensive passer rating allowed
    aw_score = round(_clamp(0.002 * aw_s["mean_rec_yac_per_rec"] - 0.0005 * (hm_s["mean_def_pass_rating_allowed"] - 92.0), -0.015, 0.015), 6)
    hm_score = round(_clamp(0.002 * hm_s["mean_rec_yac_per_rec"] - 0.0005 * (aw_s["mean_def_pass_rating_allowed"] - 92.0), -0.015, 0.015), 6)
    return {
        "schema": "stream_16d_pfr_week11_overlay_v1",
        "causal_eligible": True,
        "target_week": int(target_week),
        "away_team": aw,
        "home_team": hm,
        "away_summary": aw_s,
        "home_summary": hm_s,
        "away_overlay": aw_score,
        "home_overlay": hm_score,
        "net_overlay": round(aw_score - hm_score, 6),
    }


def write_gate_receipt(out_path: Path = GATE_OUT_PATH) -> Dict[str, Any]:
    oos = evaluate_causal_16d_walkforward_oos()
    sample_w9 = get_week11_plus_pfr_player_coverage_penalty_overlay("IND", "HOU", target_week=9)
    sample_w11 = get_week11_plus_pfr_player_coverage_penalty_overlay("IND", "HOU", target_week=11)
    payload = {
        "schema": "stream_16d_gate_receipt_v1",
        "oos_walkforward_2026_w4_w10": oos,
        "week9_causal_block_check": sample_w9,
        "week11_pfr_overlay_sample": sample_w11,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(write_gate_receipt(), indent=2))
