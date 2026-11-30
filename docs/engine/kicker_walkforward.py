#!/usr/bin/env python3
"""Can a strictly-causal kicker family head be built from committed repo data?"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

P25 = "data/nflverse/stats_player_week_2025.parquet"
P26 = "data/nflverse/stats_player_week_2026_w1_w10.parquet"
TRAILING = 16
EVAL_WEEKS = [4, 5, 6, 7, 8, 9, 10]


def logit(p, eps=0.005):
    p = np.clip(p, eps, 1 - eps)
    return np.log(p / (1 - p))


def norm_sf(z):
    return 0.5 * np.array([math.erfc(float(v) / math.sqrt(2.0)) for v in np.atleast_1d(z)])


def load():
    frames = []
    for path, season in ((P25, 2025), (P26, 2026)):
        d = pd.read_parquet(path)
        d = d[d["season_type"].astype(str).str.upper() == "REG"].copy()
        d["season"] = season
        for c in ("fg_made", "fg_att", "pat_made", "pat_att", "week"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d = d[d["week"].between(1, 18)].copy()
    for c in ("fg_made", "pat_made", "fg_att", "pat_att"):
        d[c] = d[c].fillna(0)
    d = d[(d["fg_att"] > 0) | (d["pat_att"] > 0)].copy()
    d["kicking_points"] = 3 * d["fg_made"] + d["pat_made"]
    d["chrono"] = (d["season"] - 2025) * 18 + d["week"]
    return d.sort_values(["player_display_name", "chrono"])


def walk_forward(d, target):
    rows = []
    for pid, g in d.groupby("player_display_name"):
        g = g.sort_values("chrono")
        vals_all = g[target].to_numpy(float)
        chrono_all = g["chrono"].to_numpy(int)
        seasons_all = g["season"].to_numpy(int)
        wks_all = g["week"].to_numpy(int)
        for i in range(len(g)):
            if seasons_all[i] != 2026 or wks_all[i] not in EVAL_WEEKS:
                continue
            tgt = chrono_all[i]
            hist = vals_all[(chrono_all < tgt) & (chrono_all >= tgt - TRAILING)]
            if len(hist) < 2:
                continue
            med, mean = float(np.median(hist)), float(np.mean(hist))
            raw_l = 0.5 * med + 0.5 * mean
            actual = float(vals_all[i])
            if abs(actual - raw_l) < 1e-6:
                raw_l += 0.5
            line = math.floor(raw_l) + 0.5
            ewma = hist[0]
            for v in hist[1:]:
                ewma = 0.45 * v + 0.55 * ewma
            mu_base = 0.45 * ewma + 0.35 * mean + 0.20 * med
            sd = max(0.85, float(np.std(hist, ddof=1)) if len(hist) >= 3 else 0.85 * 1.4)
            p = float(np.clip(norm_sf((line - mu_base) / sd)[0], 0.08, 0.92))
            rows.append({"player": pid, "week": int(wks_all[i]), "line": line,
                         "actual": actual, "p_over": p,
                         "y_over": 1 if actual > line else 0})
    return pd.DataFrame(rows)


def fit_platt(df):
    X = np.column_stack([logit(df["p_over"].to_numpy(float)), np.ones(len(df))])
    y = df["y_over"].to_numpy(float)
    w = np.zeros(2)
    for _ in range(200):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -12, 12)))
        grad = X.T @ (p - y)
        H = X.T @ (X * (p * (1 - p))[:, None]) + 1e-9 * np.eye(2)
        step = np.linalg.solve(H, grad)
        w -= step
        if np.max(np.abs(step)) < 1e-10:
            break
    p = 1 / (1 + np.exp(-np.clip(X @ w, -12, 12)))
    cov = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]) + 1e-12 * np.eye(2))
    se = np.sqrt(np.diag(cov))
    return {"a": float(w[0]), "b": float(w[1]), "se_a": float(se[0]), "se_b": float(se[1]),
            "t_a": float(w[0] / se[0]), "t_b": float(w[1] / se[1]),
            "in_sample_brier": float(np.mean((p - y) ** 2)),
            "in_sample_acc": float(np.mean((p > 0.5) == (y > 0.5))),
            "n": int(len(df)),
            "brier_raw": float(np.mean((df["p_over"] - y) ** 2)),
            "acc_raw": float(np.mean((df["p_over"] > 0.5) == (y > 0.5)))}


def main():
    d = load()
    out = {"source_rows": int(len(d)), "families": {}}
    out["by_season_week"] = {f"{int(s)}_w{int(w)}": int(n) for (s, w), n in
                             d.groupby(["season", "week"]).size().items()}
    for fam, col in (("fg_made", "fg_made"), ("xp_made", "pat_made"), ("kicking_points", "kicking_points")):
        wf = walk_forward(d, col)
        wf.to_csv(f"/opt/data/work/findings/kicker_wf_{fam}.csv", index=False)
        st = fit_platt(wf)
        st["n_by_week"] = {str(k): int(v) for k, v in wf.groupby("week").size().items()}
        st["lines"] = {str(k): int(v) for k, v in wf["line"].value_counts().sort_index().items()}
        st["base_rate"] = float(wf["y_over"].mean())
        st["n_distinct_players"] = int(wf["player"].nunique())
        oos = []
        for w in sorted(wf["week"].unique()):
            tr, te = wf[wf["week"] < w], wf[wf["week"] == w]
            if tr.empty or te.empty:
                continue
            f = fit_platt(tr)
            pt = 1 / (1 + np.exp(-np.clip(f["a"] * logit(te["p_over"].to_numpy(float)) + f["b"], -12, 12)))
            yt = te["y_over"].to_numpy(float)
            oos.append({"week": int(w), "train_n": int(len(tr)), "test_n": int(len(te)),
                        "a": round(f["a"], 3), "b": round(f["b"], 3),
                        "platt_brier": round(float(np.mean((pt - yt) ** 2)), 4),
                        "platt_acc": round(float(np.mean((pt > 0.5) == (yt > 0.5))), 4),
                        "raw_brier": round(float(np.mean((te["p_over"] - yt) ** 2)), 4),
                        "raw_acc": round(float(np.mean((te["p_over"] > 0.5) == (yt > 0.5))), 4)})
        st["expanding_oos"] = oos
        if oos:
            n = np.array([o["test_n"] for o in oos], float)
            st["pooled_oos_brier"] = round(float(np.average([o["platt_brier"] for o in oos], weights=n)), 4)
            st["pooled_oos_acc"] = round(float(np.average([o["platt_acc"] for o in oos], weights=n)), 4)
            st["pooled_raw_brier"] = round(float(np.average([o["raw_brier"] for o in oos], weights=n)), 4)
            st["pooled_raw_acc"] = round(float(np.average([o["raw_acc"] for o in oos], weights=n)), 4)
        out["families"][fam] = st
    with open("/opt/data/work/findings/kicker_walkforward.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "by_season_week"}, indent=1))


if __name__ == "__main__":
    main()
