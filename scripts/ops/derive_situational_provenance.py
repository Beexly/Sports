#!/usr/bin/env python3
"""Walk-forward empirical re-derivation of unsourced NFL situational constants.

Reads local committed NFL datasets (games_harness_rows.jsonl,
kaggle_tobycrabtree_scores_weather_zone1.parquet, play_by_play_2026.parquet,
hf_karmane_rest_travel_zone1.parquet) and runs strict temporal train/OOS
splits (train <= 2021, OOS 2022-2025; plus 2026 PBP rates) to replace
unsourced magic constants or mark them zero-effect/removed.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]

TEAM_COORDS_TZ: dict[str, tuple[float, float, int]] = {
    "ARI": (33.5276, -112.2626, -7), "ATL": (33.7554, -84.4008, -5),
    "BAL": (39.2780, -76.6227, -5), "BUF": (42.7738, -78.7870, -5),
    "CAR": (35.2258, -80.8528, -5), "CHI": (41.8623, -87.6167, -6),
    "CIN": (39.0954, -84.5160, -5), "CLE": (41.5061, -81.6995, -5),
    "DAL": (32.7473, -97.0945, -6), "DEN": (39.7439, -105.0201, -7),
    "DET": (42.3400, -83.0456, -5), "GB": (44.5013, -88.0622, -6),
    "HOU": (29.6847, -95.4107, -6), "IND": (39.7601, -86.1639, -5),
    "JAX": (30.3239, -81.6373, -5), "JAC": (30.3239, -81.6373, -5),
    "KC": (39.0489, -94.4839, -6), "LA": (33.9535, -118.3392, -8),
    "LAR": (33.9535, -118.3392, -8), "LAC": (33.9535, -118.3392, -8),
    "LV": (36.0909, -115.1833, -8), "OAK": (37.7516, -122.2005, -8),
    "MIA": (25.9580, -80.2389, -5), "MIN": (44.9735, -93.2575, -6),
    "NE": (42.0909, -71.2643, -5), "NO": (29.9511, -90.0812, -6),
    "NYG": (40.8135, -74.0745, -5), "NYJ": (40.8135, -74.0745, -5),
    "PHI": (39.9008, -75.1675, -5), "PIT": (40.4468, -80.0158, -5),
    "SEA": (47.5952, -122.3316, -8), "SF": (37.4033, -121.9694, -8),
    "STL": (38.6328, -90.1885, -6), "SD": (32.7831, -117.1196, -8),
    "TB": (27.9759, -82.5033, -5), "TEN": (36.1665, -86.7713, -6),
    "WAS": (38.9076, -76.8645, -5), "WSH": (38.9076, -76.8645, -5),
}


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def _ols_simple(x: np.ndarray, y: np.ndarray) -> dict[str, Any]:
    vx = float(np.var(x))
    n = int(len(x))
    if vx < 1e-12 or n < 5:
        return {"n": n, "beta": 0.0, "se": None, "t_stat": 0.0, "significant_p05": False}
    y_c = y - float(np.mean(y))
    x_c = x - float(np.mean(x))
    beta = float(np.dot(x_c, y_c) / np.dot(x_c, x_c))
    resid = y_c - beta * x_c
    se = float(math.sqrt(np.sum(resid ** 2) / max(1, n - 2) / np.dot(x_c, x_c)))
    t_stat = beta / se if se > 0 else 0.0
    return {
        "n": n,
        "beta": round(beta, 6),
        "se": round(se, 6),
        "t_stat": round(t_stat, 3),
        "significant_p05": abs(t_stat) >= 1.96,
    }


def main() -> int:
    games_path = REPO_ROOT / "data" / "nflverse" / "games_harness_rows.jsonl"
    df = pd.read_json(games_path, lines=True)
    df["gameday_dt"] = pd.to_datetime(df["gameday"], errors="coerce")
    df = df.sort_values(["season", "week", "gameday_dt"]).reset_index(drop=True)

    # Compute true rest days per team within each season
    last_played: dict[tuple[int, str], pd.Timestamp] = {}
    home_rest = []
    away_rest = []
    tz_deltas = []
    dist_miles = []
    for _, r in df.iterrows():
        s = int(r["season"])
        ht = str(r["homeTeam"])
        at = str(r["awayTeam"])
        dt = r["gameday_dt"]
        hr = (dt - last_played[(s, ht)]).days if (s, ht) in last_played and pd.notna(dt) else 7
        ar = (dt - last_played[(s, at)]).days if (s, at) in last_played and pd.notna(dt) else 7
        home_rest.append(min(21, max(3, int(hr))))
        away_rest.append(min(21, max(3, int(ar))))
        if pd.notna(dt):
            last_played[(s, ht)] = dt
            last_played[(s, at)] = dt
        hc = TEAM_COORDS_TZ.get(ht)
        ac = TEAM_COORDS_TZ.get(at)
        if hc and ac:
            dist_miles.append(round(haversine_miles(ac[0], ac[1], hc[0], hc[1]), 1))
            tz_deltas.append(float(hc[2] - ac[2]))
        else:
            dist_miles.append(np.nan)
            tz_deltas.append(np.nan)

    df["home_rest"] = home_rest
    df["away_rest"] = away_rest
    df["rest_diff"] = df["home_rest"] - df["away_rest"]
    df["home_bye"] = (df["home_rest"] >= 13).astype(float)
    df["away_short"] = (df["away_rest"] <= 5).astype(float)
    df["tz_delta_abs"] = np.abs(tz_deltas)
    df["travel_miles"] = dist_miles
    df["is_primetime"] = (~df["weekday"].isin(["Sunday"])).astype(float)
    # Market spread residual: result = homeScore - awayScore; spreadLineHome positive=home favored in harness
    df["ats_margin_resid"] = df["result"].astype(float) - df["spreadLineHome"].astype(float)
    # Home win binary residual vs market implied prob from homeMoneyline
    def _ml_prob(m):
        if pd.isna(m): return np.nan
        m = float(m)
        if m >= 100: return 100.0 / (m + 100.0)
        if m <= -100: return (-m) / ((-m) + 100.0)
        return np.nan
    df["mkt_home_p"] = df["homeMoneyline"].apply(_ml_prob)
    df["home_win"] = (df["result"] > 0).astype(float)
    df["win_resid"] = df["home_win"] - df["mkt_home_p"]

    sub = df.dropna(subset=["ats_margin_resid", "tz_delta_abs", "travel_miles"]).copy()
    train = sub[sub["season"] <= 2021]
    oos = sub[sub["season"] >= 2022]

    results: dict[str, Any] = {
        "generated_utc": pd.Timestamp.utcnow().isoformat(),
        "games_total": int(len(df)),
        "train_n": int(len(train)),
        "oos_n": int(len(oos)),
        "ats_margin_regressions": {},
        "win_prob_resid_regressions": {},
        "scoring_weather_regressions": {},
        "pbp_2026_measured_rates": {},
    }

    for feat in ["rest_diff", "home_bye", "away_short", "tz_delta_abs", "travel_miles", "divGame", "is_primetime"]:
        results["ats_margin_regressions"][feat] = {
            "train_1999_2021": _ols_simple(train[feat].values.astype(float), train["ats_margin_resid"].values.astype(float)),
            "oos_2022_2025": _ols_simple(oos[feat].values.astype(float), oos["ats_margin_resid"].values.astype(float)),
        }
        w_tr = train.dropna(subset=["win_resid"])
        w_te = oos.dropna(subset=["win_resid"])
        results["win_prob_resid_regressions"][feat] = {
            "train_1999_2021": _ols_simple(w_tr[feat].values.astype(float), w_tr["win_resid"].values.astype(float)),
            "oos_2022_2025": _ols_simple(w_te[feat].values.astype(float), w_te["win_resid"].values.astype(float)),
        }

    # Divisional margin error & spread std
    results["divisional_variance"] = {
        "div_mae": round(float(np.abs(sub.loc[sub["divGame"] == 1, "ats_margin_resid"]).mean()), 4),
        "non_div_mae": round(float(np.abs(sub.loc[sub["divGame"] == 0, "ats_margin_resid"]).mean()), 4),
        "div_std": round(float(sub.loc[sub["divGame"] == 1, "ats_margin_resid"].std()), 4),
        "non_div_std": round(float(sub.loc[sub["divGame"] == 0, "ats_margin_resid"].std()), 4),
    }

    # Weather on kaggle_tobycrabtree
    wdf = pd.read_parquet(REPO_ROOT / "data" / "nflverse" / "kaggle_tobycrabtree_scores_weather_zone1.parquet")
    wdf = wdf[(wdf["schedule_season"] >= 1999) & wdf["weather_wind_mph"].notna() & wdf["score_home"].notna() & wdf["score_away"].notna()].copy()
    wdf["total"] = wdf["score_home"].astype(float) + wdf["score_away"].astype(float)
    wdf["wind_excess_12"] = np.maximum(0.0, wdf["weather_wind_mph"].astype(float) - 12.0)
    w_tr = wdf[wdf["schedule_season"] <= 2020]
    w_te = wdf[wdf["schedule_season"] >= 2021]
    results["scoring_weather_regressions"]["wind_excess_12_total_pts"] = {
        "train_1999_2020": _ols_simple(w_tr["wind_excess_12"].values, w_tr["total"].values),
        "oos_2021_2025": _ols_simple(w_te["wind_excess_12"].values, w_te["total"].values),
    }

    # PBP 2026 empirical measurements (neutral pace, XP conversion rate vs 0.895, conversion EPA)
    pbp = pd.read_parquet(
        REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2026.parquet",
        columns=["play_type", "extra_point_result", "two_point_conv_result", "td_prob", "epa", "wp", "game_seconds_remaining"],
    )
    xp = pbp[pbp["extra_point_result"].notna()]
    tp = pbp[pbp["two_point_conv_result"].notna()]
    xp_made = int((xp["extra_point_result"] == "good").sum())
    results["pbp_2026_measured_rates"] = {
        "xp_attempts": int(len(xp)),
        "xp_made": xp_made,
        "xp_make_rate": round(xp_made / max(1, len(xp)), 4),
        "two_pt_attempts": int(len(tp)),
        "two_pt_share_of_pat": round(len(tp) / max(1, len(xp) + len(tp)), 4),
        "pbp_mean_total_plays": int(len(pbp)),
    }

    out_path = REPO_ROOT / "data" / "engine" / "situational_rederivation_2026_11_28.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
