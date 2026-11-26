"""Multi-season zero-leakage feature store and replay calibration benchmark.

Provides:
  1. `load_settled_week11_sunday_ground_truth`: Loads settled Week 11 Sunday
     (2026-11-22) game/quarter/player/DST actuals alongside frozen Cycle 16
     baseline summaries/verdicts for reproducible A/B regression tracking.
  2. `build_multi_season_feature_frame`: As-of filtered feature table across
     2019-2026 (strictly enforcing `(season < max_season) | (season == max_season & week <= max_week)`
     and lagging team rolling efficiency features strictly by prior completed weeks).
  3. `evaluate_prop_and_period_calibration`: Exact period, prop, IQR/80% empirical
     interval coverage, signed bias, PIT KS statistic, 4-bin ECE, and outcome Brier.
  4. `evaluate_dfs_portfolio_backtest`: Realized DraftKings scoring and 50-man field
     beat-rate audit.
"""
from __future__ import annotations

import json
import math
import unicodedata
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

TEAM_ALIASES: dict[str, str] = {
    "WSH": "WAS",
    "JAC": "JAX",
    "LVR": "LV",
    "LA": "LAR",
    "OAK": "LV",
    "STL": "LAR",
    "SD": "LAC",
    "KAN": "KC",
    "GBP": "GB",
    "NEP": "NE",
    "NOS": "NO",
    "SFO": "SF",
    "TBB": "TB",
    "ARZ": "ARI",
    "BLT": "BAL",
    "CLV": "CLE",
    "HST": "HOU",
}


def norm_team(team: str | None) -> str:
    c = (team or "").strip().upper()
    return TEAM_ALIASES.get(c, c)


def norm_player(name: str | None) -> str:
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii").lower()
    s = s.replace(".", "").replace("'", "").replace("-", " ")
    toks = [t for t in s.split() if t not in {"jr", "sr", "ii", "iii", "iv", "v"}]
    return "".join(toks)


def _compute_pit_ks(vectors: np.ndarray, actuals: np.ndarray) -> float:
    """Probability Integral Transform KS statistic (lower is better; uniform target = 0)."""
    n = len(actuals)
    if n < 5:
        return 0.0
    rng = np.random.default_rng(17)
    u = np.empty(n, dtype=np.float64)
    for i in range(n):
        vec = vectors[i]
        act = actuals[i]
        lt = float(np.mean(vec < act))
        eq = float(np.mean(vec == act))
        u[i] = lt + rng.uniform(0.0, 1.0) * eq
    u_sorted = np.sort(u)
    grid = (np.arange(1, n + 1, dtype=np.float64)) / n
    grid_lo = np.arange(0, n, dtype=np.float64) / n
    ks = float(max(np.max(np.abs(u_sorted - grid)), np.max(np.abs(u_sorted - grid_lo))))
    return round(ks, 4)


class _PlayerDict(dict):
    """Dictionary with automatic `norm_player` fallback lookup for suffix variants (III/Jr.)."""

    def __init__(self, initial: Mapping[str, dict[str, Any]]):
        super().__init__(initial)
        self._by_norm = {norm_player(k): v for k, v in initial.items()}

    def __contains__(self, key: object) -> bool:
        return super().__contains__(key) or (isinstance(key, str) and norm_player(key) in self._by_norm)

    def __getitem__(self, key: str) -> dict[str, Any]:
        if super().__contains__(key):
            return super().__getitem__(key)
        nk = norm_player(key)
        if nk in self._by_norm:
            return self._by_norm[nk]
        raise KeyError(key)

    def get(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default


def load_settled_week11_sunday_ground_truth(repo_root: Path) -> dict[str, Any]:
    """Load frozen Nov 22 Sunday actuals plus convenient name lookups."""
    act_path = repo_root / "data" / "nflverse" / "week11_sunday_actuals_2026_11_22.json"
    raw = json.loads(act_path.read_text(encoding="utf-8"))
    by_name: dict[str, dict[str, Any]] = {}
    for _pk, rec in (raw.get("players_by_key") or {}).items():
        nm = rec["name"]
        if nm not in by_name or rec.get("dk_pts", 0.0) > by_name[nm].get("dk_pts", 0.0):
            by_name[nm] = rec
    raw["players"] = _PlayerDict(by_name)
    return raw


def build_multi_season_feature_frame(
    repo_root: Path,
    min_season: int = 2018,
    max_season: int = 2026,
    max_week: int = 10,
) -> pd.DataFrame:
    """Build strictly leak-free historical game feature table through (max_season, max_week)."""
    sched_path = repo_root / "data" / "nflverse" / "schedules_2026.csv"
    df = pd.read_csv(sched_path, low_memory=False)
    df = df[df["game_type"] == "REG"].copy() if "game_type" in df.columns else df.copy()
    df["season"] = df["season"].astype(int)
    df["week"] = df["week"].astype(int)
    asof_mask = (df["season"] >= int(min_season)) & (
        (df["season"] < int(max_season))
        | ((df["season"] == int(max_season)) & (df["week"] <= int(max_week)))
    )
    df = df.loc[asof_mask].copy()
    df = df[df["home_score"].notna() & df["away_score"].notna()].copy()

    df["home_team"] = df["home_team"].map(norm_team)
    df["away_team"] = df["away_team"].map(norm_team)
    df["actual_home_score"] = df["home_score"].astype(float)
    df["actual_away_score"] = df["away_score"].astype(float)
    df["actual_total"] = df["actual_home_score"] + df["actual_away_score"]
    df["actual_home_margin"] = df["actual_home_score"] - df["actual_away_score"]
    # schedules_2026 spread_line > 0 means home favored; convert to Vegas home spread (-spread_line)
    sp_raw = pd.to_numeric(df["spread_line"], errors="coerce").fillna(0.0)
    df["home_spread_line"] = -sp_raw
    df["market_home_margin"] = sp_raw
    df["total_line"] = pd.to_numeric(df["total_line"], errors="coerce")
    roof_l = df["roof"].fillna("").astype(str).str.lower()
    df["is_indoor"] = roof_l.isin({"dome", "closed"}).astype(int)
    df["temp_clean"] = np.where(df["is_indoor"] == 1, 70.0, pd.to_numeric(df["temp"], errors="coerce").fillna(58.0))
    df["wind_clean"] = np.where(df["is_indoor"] == 1, 0.0, pd.to_numeric(df["wind"], errors="coerce").fillna(6.0))
    df["rest_diff"] = (
        pd.to_numeric(df["home_rest"], errors="coerce").fillna(7.0)
        - pd.to_numeric(df["away_rest"], errors="coerce").fillna(7.0)
    )
    df["div_game"] = pd.to_numeric(df.get("div_game", 0), errors="coerce").fillna(0).astype(int)

    # Strictly lagged team scoring/allowing EMA priors computed chronologically
    df = df.sort_values(["season", "week", "gameday", "game_id"]).reset_index(drop=True)
    tm_pf: dict[str, list[float]] = {}
    tm_pa: dict[str, list[float]] = {}
    h_pf_l5, h_pa_l5, a_pf_l5, a_pa_l5 = [], [], [], []
    last_season: int | None = None
    for row in df.itertuples(index=False):
        szn = int(row.season)
        if last_season is not None and szn != last_season:
            # Mild offseason mean reversion (50% carryover to next season)
            tm_pf = {k: [22.2 + 0.5 * (float(np.mean(v[-8:])) - 22.2)] for k, v in tm_pf.items()}
            tm_pa = {k: [22.2 + 0.5 * (float(np.mean(v[-8:])) - 22.2)] for k, v in tm_pa.items()}
        last_season = szn
        hm, aw = str(row.home_team), str(row.away_team)
        h_pf_l5.append(float(np.mean(tm_pf.get(hm, [22.2])[-5:])))
        h_pa_l5.append(float(np.mean(tm_pa.get(hm, [22.2])[-5:])))
        a_pf_l5.append(float(np.mean(tm_pf.get(aw, [22.2])[-5:])))
        a_pa_l5.append(float(np.mean(tm_pa.get(aw, [22.2])[-5:])))
        # Update AFTER recording strictly pregame lagged expectations
        tm_pf.setdefault(hm, []).append(float(row.actual_home_score))
        tm_pa.setdefault(hm, []).append(float(row.actual_away_score))
        tm_pf.setdefault(aw, []).append(float(row.actual_away_score))
        tm_pa.setdefault(aw, []).append(float(row.actual_home_score))

    df["home_pf_prior"] = h_pf_l5
    df["home_pa_prior"] = h_pa_l5
    df["away_pf_prior"] = a_pf_l5
    df["away_pa_prior"] = a_pa_l5
    df["total_residual_target"] = df["actual_total"] - df["total_line"]
    df["margin_residual_target"] = df["actual_home_margin"] - df["market_home_margin"]
    return df.dropna(subset=["total_line"]).reset_index(drop=True)


def evaluate_prop_and_period_calibration(
    sim_archive: Mapping[str, np.ndarray] | Any,
    players_meta: Sequence[Mapping[str, Any]],
    verdicts: Mapping[str, Any],
    actuals: Mapping[str, Any],
) -> dict[str, Any]:
    """Grade period plays & props, signed bias, empirical IQR / 80% coverage, ECE, and KS."""
    games_act: Mapping[str, Mapping[str, Any]] = actuals.get("games") or {}
    players_by_key: Mapping[str, Mapping[str, Any]] = actuals.get("players_by_key") or {}

    per_overall = {"wins": 0, "losses": 0, "pushes": 0}
    per_by_period: dict[str, dict[str, int]] = {}
    per_by_market: dict[str, dict[str, int]] = {}

    for matchup, g in games_act.items():
        pv = (verdicts.get("period_verdicts") or {}).get(matchup, {})
        aw_t, hm_t = matchup.split("@")
        for per_name, per_dict in pv.items():
            if per_name == "full_game":
                a_s, h_s = int(g["away_score"]), int(g["home_score"])
            elif per_name == "1H":
                a_s, h_s = int(g["1h_away"]), int(g["1h_home"])
            else:
                a_s, h_s = int(g["1q_away"]), int(g["1q_home"])
            bp = per_by_period.setdefault(per_name, {"wins": 0, "losses": 0, "pushes": 0})
            for mkt_family, md in per_dict.items():
                if not isinstance(md, dict) or not md.get("publishAllowed"):
                    continue
                side = str(md.get("side") or "")
                outcome = "loss"
                mkt_key = mkt_family
                if mkt_family == "moneyline":
                    if h_s == a_s:
                        outcome = "loss"
                    elif (side.startswith(hm_t) and h_s > a_s) or (side.startswith(aw_t) and a_s > h_s):
                        outcome = "win"
                elif mkt_family == "spread":
                    toks = side.split()
                    tm_s, ln = norm_team(toks[0]), float(toks[1])
                    diff = (h_s - a_s + ln) if tm_s == norm_team(hm_t) else (a_s - h_s + ln)
                    outcome = "win" if diff > 0 else ("loss" if diff < 0 else "push")
                elif mkt_family == "total":
                    toks = side.split()
                    dr, ln = toks[0].upper(), float(toks[1])
                    tot = h_s + a_s
                    mkt_key = f"total_{dr.lower()}"
                    if (tot > ln and dr == "OVER") or (tot < ln and dr == "UNDER"):
                        outcome = "win"
                    elif tot == ln:
                        outcome = "push"
                bm = per_by_market.setdefault(mkt_key, {"wins": 0, "losses": 0, "pushes": 0})
                slot = {"win": "wins", "loss": "losses", "push": "pushes"}[outcome]
                per_overall[slot] += 1
                bp[slot] += 1
                bm[slot] += 1

    npz_files = set(getattr(sim_archive, "files", list(sim_archive.keys())))
    idx_by_key = {(norm_player(p["name"]), norm_team(p["team"])): i for i, p in enumerate(players_meta)}

    prop_overall = {"wins": 0, "losses": 0, "total": 0}
    prop_by_market: dict[str, dict[str, Any]] = {}
    prop_by_dir: dict[str, dict[str, int]] = {"OVER": {"wins": 0, "losses": 0}, "UNDER": {"wins": 0, "losses": 0}}
    iqr_hits, iqr_tot = 0, 0
    r80_hits, r80_tot = 0, 0
    pit_vecs: list[np.ndarray] = []
    pit_acts: list[float] = []
    probs_all: list[float] = []
    outcomes_all: list[float] = []

    for pp in verdicts.get("player_prop_verdicts") or []:
        if not pp.get("publishAllowed") or pp.get("matchup") not in games_act:
            continue
        p_key = f"{norm_player(pp['player'])}|{norm_team(pp['team'])}"
        rec = players_by_key.get(p_key)
        mkt = str(pp["market"])
        act = float(rec.get(mkt, 0.0)) if rec else 0.0
        line = float(pp["line"])
        side = str(pp["recommended"]).split()[0].upper()
        hit = (act > line) if side == "OVER" else (act < line)

        prop_overall["total"] += 1
        prop_overall["wins" if hit else "losses"] += 1
        prop_by_dir.setdefault(side, {"wins": 0, "losses": 0})["wins" if hit else "losses"] += 1
        probs_all.append(float(pp.get("calibrated_prob", pp.get("model_prob", 0.5))))
        outcomes_all.append(1.0 if hit else 0.0)

        bm = prop_by_market.setdefault(
            mkt, {"wins": 0, "losses": 0, "biases": [], "abs_errs": [], "iqr_hits": 0, "iqr_n": 0}
        )
        bm["wins" if hit else "losses"] += 1
        bm["biases"].append(act - float(pp["sim_mean"]))
        bm["abs_errs"].append(abs(act - float(pp["sim_mean"])))

        arr_key = "any_tds" if mkt == "anytime_td" else mkt
        if arr_key in npz_files:
            idx = idx_by_key.get((norm_player(pp["player"]), norm_team(pp["team"])))
            if idx is not None:
                vec = np.asarray(sim_archive[arr_key][:, idx], dtype=np.float64)
                p10, p25, p75, p90 = np.percentile(vec, [10, 25, 75, 90])
                in_iqr = bool(p25 <= act <= p75)
                in_80 = bool(p10 <= act <= p90)
                bm["iqr_hits"] += int(in_iqr)
                bm["iqr_n"] += 1
                iqr_hits += int(in_iqr)
                iqr_tot += 1
                r80_hits += int(in_80)
                r80_tot += 1
                pit_vecs.append(vec)
                pit_acts.append(act)

    formatted_mkt: dict[str, Any] = {}
    for mkt, d in sorted(prop_by_market.items()):
        n_m = d["wins"] + d["losses"]
        formatted_mkt[mkt] = {
            "wins": d["wins"],
            "losses": d["losses"],
            "hit_rate": round(d["wins"] / max(1, n_m), 4),
            "signed_bias": round(float(np.mean(d["biases"])), 3) if d["biases"] else 0.0,
            "mae": round(float(np.mean(d["abs_errs"])), 3) if d["abs_errs"] else 0.0,
            "iqr_hits": d["iqr_hits"],
            "iqr_n": d["iqr_n"],
            "iqr_pct": round(d["iqr_hits"] / max(1, d["iqr_n"]), 4) if d["iqr_n"] else None,
        }

    # 4-bin realized ECE vs outcome
    ece_bins = [(0.0, 0.60), (0.60, 0.70), (0.70, 0.80), (0.80, 1.01)]
    ece_realized = 0.0
    if probs_all:
        p_arr = np.asarray(probs_all, dtype=np.float64)
        y_arr = np.asarray(outcomes_all, dtype=np.float64)
        for lo_b, hi_b in ece_bins:
            mask = (p_arr >= lo_b) & (p_arr < hi_b)
            if np.any(mask):
                ece_realized += (float(np.sum(mask)) / len(p_arr)) * abs(float(np.mean(p_arr[mask])) - float(np.mean(y_arr[mask])))
        brier_outcome = float(np.mean((p_arr - y_arr) ** 2))
    else:
        brier_outcome = 0.0

    pit_ks = _compute_pit_ks(np.vstack(pit_vecs), np.asarray(pit_acts)) if pit_vecs else 0.0

    return {
        "periods": {
            "overall": per_overall,
            "by_period": per_by_period,
            "by_market": per_by_market,
        },
        "props": {
            "overall": prop_overall,
            "by_direction": prop_by_dir,
            "by_market": formatted_mkt,
            "iqr_hits": iqr_hits,
            "iqr_n": iqr_tot,
            "iqr_coverage_pct": round(iqr_hits / max(1, iqr_tot), 4) if iqr_tot else 0.0,
            "range_80_pct": round(r80_hits / max(1, r80_tot), 4) if r80_tot else 0.0,
            "realized_ece_4bin": round(ece_realized, 5),
            "outcome_brier": round(brier_outcome, 5),
            "pit_ks_stat": pit_ks,
        },
    }


def evaluate_dfs_portfolio_backtest(
    lineups: Sequence[Mapping[str, Any]],
    actuals: Mapping[str, Any],
    field_scores: np.ndarray | Sequence[float] | None = None,
) -> dict[str, Any]:
    """Score DFS lineups against Nov 22 actuals and compute simulated 50-man finish rank."""
    players_by_key = actuals.get("players_by_key") or {}
    dst_map = actuals.get("dst") or {}
    fld = np.asarray(field_scores, dtype=np.float64) if field_scores is not None else np.zeros(0, dtype=np.float64)
    results = []

    for lu in lineups:
        tot = 0.0
        breakdown: dict[str, float] = {}
        tokens = lu.get("players")
        if tokens is None and isinstance(lu.get("slots"), Mapping):
            tokens = [f"{v['name']}|{v['team']}|{v.get('position', '')}" for v in lu["slots"].values()]
        for tok in tokens or []:
            parts = str(tok).split("|")
            nm = parts[0]
            tm = norm_team(parts[1]) if len(parts) > 1 else ""
            pos = parts[2].upper() if len(parts) > 2 else ""
            if pos == "DST" or nm.lower() in {"49ers", "eagles", "cowboys", "cardinals", "panthers", "saints", "giants", "buccaneers", "dolphins", "chiefs", "bills", "steelers", "jets", "chargers", "jaguars", "broncos", "vikings"}:
                pts = float((dst_map.get(tm) or {}).get("dk_pts", 0.0))
            else:
                pk = f"{norm_player(nm)}|{tm}"
                pts = float((players_by_key.get(pk) or (actuals.get("players") or {}).get(nm) or {}).get("dk_pts", 0.0))
            tot += pts
            breakdown[nm] = round(pts, 2)
        beat_field_rate = float(np.mean(tot > fld)) if len(fld) > 0 else 0.0
        results.append({
            "id": lu.get("id", "LU"),
            "realized_dk_pts": round(tot, 2),
            "field_beat_rate": round(beat_field_rate, 4),
            "breakdown": breakdown,
        })
    best = max((r["realized_dk_pts"] for r in results), default=0.0)
    mean_v = float(np.mean([r["realized_dk_pts"] for r in results])) if results else 0.0
    return {"lineups": results, "best_dk_pts": round(best, 2), "mean_dk_pts": round(mean_v, 2)}
