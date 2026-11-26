"""Verified 2026-11-26 AM sweep kernels on local nflverse W1-W10 PBP & 2026 schedule data.

Covers:
1. @nflmcp clean-pocket CPOE allowed (no QB hit & no sack) + QB hit/sack/EPA rates.
2. W1 QB pocket-escape rate x EPA on scramble plays (`qb_scramble == 1`).
3. W2 Cumulative net rest differential (`sum(team_rest - opp_rest)`) full season & <= W12.
4. F1 MatchQuarters CHI@DET pre-game defense index hypothesis post-game grader hook.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PBP_PATH = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
DEFAULT_SCHED_PATH = REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv"
THANKSGIVING_TEAMS: tuple[str, ...] = ("CHI", "DET", "PHI", "DAL", "KC", "BUF")
THANKSGIVING_QBS: tuple[str, ...] = (
    "C.Williams",
    "J.Goff",
    "J.Hurts",
    "D.Prescott",
    "P.Mahomes",
    "J.Allen",
)


def compute_clean_pocket_cpoe_allowed(
    pbp_path: str | Path | None = None,
) -> dict[str, Any]:
    """Compute per-defense CPOE & EPA allowed on dropbacks with no QB hit and no sack."""
    path = Path(pbp_path) if pbp_path is not None else DEFAULT_PBP_PATH
    df = pd.read_parquet(path)

    dropbacks = df[(df["qb_dropback"] == 1) & df["defteam"].notna()].copy()
    dropbacks["qb_hit_f"] = dropbacks["qb_hit"].fillna(0).astype(int)
    dropbacks["sack_f"] = dropbacks["sack"].fillna(0).astype(int)
    dropbacks["is_clean"] = (dropbacks["qb_hit_f"] == 0) & (dropbacks["sack_f"] == 0)

    clean = dropbacks[dropbacks["is_clean"]].copy()
    clean_cpoe = clean.groupby("defteam")["cpoe"].mean()
    clean_epa = clean.groupby("defteam")["epa"].mean()
    clean_cnt = clean.groupby("defteam").size()

    all_epa = dropbacks.groupby("defteam")["epa"].mean()
    hit_rate = dropbacks.groupby("defteam")["qb_hit_f"].mean()
    sack_rate = dropbacks.groupby("defteam")["sack_f"].mean()
    total_cnt = dropbacks.groupby("defteam").size()

    rows: list[dict[str, Any]] = []
    for team in sorted(total_cnt.index):
        t_cnt = int(total_cnt[team])
        c_cnt = int(clean_cnt.get(team, 0))
        cpoe_val = float(clean_cpoe.get(team, math.nan))
        cepa_val = float(clean_epa.get(team, math.nan))
        aepa_val = float(all_epa.get(team, math.nan))
        rows.append(
            {
                "team": str(team),
                "total_dropbacks": t_cnt,
                "clean_dropbacks": c_cnt,
                "clean_share": round(c_cnt / max(1, t_cnt), 4),
                "qb_hit_rate": round(float(hit_rate.get(team, 0.0)), 4),
                "sack_rate": round(float(sack_rate.get(team, 0.0)), 4),
                "clean_cpoe_allowed": round(cpoe_val, 3) if math.isfinite(cpoe_val) else None,
                "clean_epa_per_db_allowed": round(cepa_val, 4) if math.isfinite(cepa_val) else None,
                "all_epa_per_db_allowed": round(aepa_val, 4) if math.isfinite(aepa_val) else None,
            }
        )

    # Rank 1 = lowest (toughest) CPOE allowed, 32 = highest CPOE allowed; same for EPA/hit_rate (32 = worst hit rate)
    cpoe_sorted = sorted(rows, key=lambda r: (r["clean_cpoe_allowed"] if r["clean_cpoe_allowed"] is not None else 999.0))
    for idx, r in enumerate(cpoe_sorted, 1):
        r["clean_cpoe_allowed_low_rank"] = idx

    hit_sorted = sorted(rows, key=lambda r: r["qb_hit_rate"], reverse=True)
    for idx, r in enumerate(hit_sorted, 1):
        r["qb_hit_rate_rank"] = idx

    epa_sorted = sorted(rows, key=lambda r: (r["clean_epa_per_db_allowed"] if r["clean_epa_per_db_allowed"] is not None else 999.0))
    for idx, r in enumerate(epa_sorted, 1):
        r["clean_epa_allowed_low_rank"] = idx

    by_team = {r["team"]: r for r in rows}
    league_clean_cpoe = float(clean["cpoe"].dropna().mean())
    league_clean_epa = float(clean["epa"].dropna().mean())
    league_hit_rate = float(dropbacks["qb_hit_f"].mean())

    return {
        "source_path": str(path),
        "weeks": sorted(int(w) for w in df["week"].dropna().unique()),
        "team_count": len(rows),
        "league_averages": {
            "clean_cpoe_allowed": round(league_clean_cpoe, 3),
            "clean_epa_per_db_allowed": round(league_clean_epa, 4),
            "qb_hit_rate": round(league_hit_rate, 4),
        },
        "rams_la_verification": by_team.get("LA"),
        "thanksgiving_teams": {t: by_team.get(t) for t in THANKSGIVING_TEAMS},
        "lowest_clean_cpoe_allowed_top10": cpoe_sorted[:10],
        "highest_clean_cpoe_allowed_bottom10": list(reversed(cpoe_sorted[-10:])),
        "all_teams": rows,
    }


def compute_qb_pocket_escape_epa(
    pbp_path: str | Path | None = None,
    min_dropbacks: int = 100,
) -> dict[str, Any]:
    """Compute per-QB pocket-escape rate (scrambles/dropbacks) x mean scramble EPA."""
    path = Path(pbp_path) if pbp_path is not None else DEFAULT_PBP_PATH
    df = pd.read_parquet(path)

    db = df[df["qb_dropback"] == 1].copy()
    db["qb_name"] = db["passer_player_name"].fillna(db["rusher_player_name"])
    db = db[db["qb_name"].notna()].copy()
    db["is_scramble"] = db["qb_scramble"].fillna(0).astype(int) == 1

    totals = db.groupby("qb_name").agg(
        total_dropbacks=("qb_dropback", "size"),
        posteam=("posteam", "last"),
    )
    scrambles = db[db["is_scramble"]].groupby("qb_name").agg(
        scrambles=("qb_scramble", "size"),
        mean_escape_epa=("epa", "mean"),
        total_escape_epa=("epa", "sum"),
        total_escape_yards=("rushing_yards", "sum"),
    )
    non_scrambles = db[~db["is_scramble"]].groupby("qb_name").agg(
        non_scramble_epa=("epa", "mean"),
    )

    merged = totals.join(scrambles, how="left").join(non_scrambles, how="left").fillna(
        {
            "scrambles": 0,
            "mean_escape_epa": 0.0,
            "total_escape_epa": 0.0,
            "total_escape_yards": 0.0,
            "non_scramble_epa": 0.0,
        }
    )

    rows: list[dict[str, Any]] = []
    for qb_name, rec in merged.iterrows():
        n_db = int(rec["total_dropbacks"])
        if n_db < min_dropbacks:
            continue
        n_scr = int(rec["scrambles"])
        esc_rate = n_scr / float(n_db)
        m_epa = float(rec["mean_escape_epa"]) if n_scr > 0 else 0.0
        esc_x_epa = esc_rate * m_epa
        rows.append(
            {
                "qb": str(qb_name),
                "team": str(rec["posteam"]),
                "total_dropbacks": n_db,
                "scrambles": n_scr,
                "escape_rate": round(esc_rate, 4),
                "mean_escape_epa": round(m_epa, 4),
                "total_escape_epa": round(float(rec["total_escape_epa"]), 2),
                "total_escape_yards": int(rec["total_escape_yards"]),
                "non_scramble_epa": round(float(rec["non_scramble_epa"]), 4),
                "escape_rate_x_epa": round(esc_x_epa, 5),
            }
        )

    by_escape_x_epa = sorted(rows, key=lambda r: r["escape_rate_x_epa"], reverse=True)
    by_total_escape_epa = sorted(rows, key=lambda r: r["total_escape_epa"], reverse=True)
    by_qb = {r["qb"]: r for r in rows}

    return {
        "source_path": str(path),
        "min_dropbacks": min_dropbacks,
        "qualified_qbs": len(rows),
        "top_15_escape_rate_x_epa": by_escape_x_epa[:15],
        "top_15_total_escape_epa": by_total_escape_epa[:15],
        "thanksgiving_qbs": {q: by_qb.get(q) for q in THANKSGIVING_QBS},
    }


def compute_cumulative_net_rest_differential(
    sched_path: str | Path | None = None,
    season: int = 2026,
    through_week: int = 12,
) -> dict[str, Any]:
    """Compute cumulative sum(team_rest - opp_rest) through_week and full regular season."""
    path = Path(sched_path) if sched_path is not None else DEFAULT_SCHED_PATH
    sched = pd.read_csv(path)
    reg = sched[(sched["season"] == season) & (sched["game_type"] == "REG")].copy()

    rows: list[dict[str, Any]] = []
    for _, g in reg.iterrows():
        wk = int(g["week"])
        hr = float(g["home_rest"])
        ar = float(g["away_rest"])
        rows.append({"team": str(g["home_team"]), "week": wk, "rest": hr, "opp_rest": ar, "net_rest": hr - ar, "is_home": True, "opp": str(g["away_team"])})
        rows.append({"team": str(g["away_team"]), "week": wk, "rest": ar, "opp_rest": hr, "net_rest": ar - hr, "is_home": False, "opp": str(g["home_team"])})

    df = pd.DataFrame(rows)
    full_totals = df.groupby("team")["net_rest"].sum().sort_values()
    thru_totals = df[df["week"] <= through_week].groupby("team")["net_rest"].sum().sort_values()

    w12_games: list[dict[str, Any]] = []
    w12 = reg[reg["week"] == through_week]
    for _, g in w12.iterrows():
        away = str(g["away_team"])
        home = str(g["home_team"])
        ar = float(g["away_rest"])
        hr = float(g["home_rest"])
        cum_a = float(thru_totals.get(away, 0.0))
        cum_h = float(thru_totals.get(home, 0.0))
        w12_games.append(
            {
                "game_id": str(g["game_id"]),
                "matchup": f"{away}@{home}",
                "weekday": str(g.get("weekday", "")),
                "away_rest": ar,
                "home_rest": hr,
                "single_game_home_minus_away_rest": hr - ar,
                "cum_through_w12_away": cum_a,
                "cum_through_w12_home": cum_h,
                "cum_through_w12_home_minus_away_gap": cum_h - cum_a,
            }
        )

    thanksgiving_matchups = [
        g for g in w12_games if g["matchup"] in {"CHI@DET", "PHI@DAL", "KC@BUF"}
    ]

    return {
        "source_path": str(path),
        "season": season,
        "through_week": through_week,
        "full_season_bottom_10": [{"team": t, "net_rest": float(v)} for t, v in full_totals.head(10).items()],
        "full_season_top_10": [{"team": t, "net_rest": float(v)} for t, v in reversed(list(full_totals.tail(10).items()))],
        "through_week_all_teams": {str(t): float(v) for t, v in thru_totals.items()},
        "full_season_all_teams": {str(t): float(v) for t, v in full_totals.items()},
        "w2_claim_check": {
            "LAC_full_season": float(full_totals.get("LAC", 0.0)),
            "PHI_full_season": float(full_totals.get("PHI", 0.0)),
            "PHI_through_w12": float(thru_totals.get("PHI", 0.0)),
        },
        "thanksgiving_matchups": thanksgiving_matchups,
    }


def evaluate_matchquarters_chi_det_hypothesis(actual_stats: Mapping[str, Any]) -> dict[str, Any]:
    """Post-game F1 test hook comparing MatchQuarters CHI@DET index against realized outcomes."""
    chi_pass_epa = float(actual_stats.get("chi_pass_epa", 0.0))
    chi_cpoe = float(actual_stats.get("chi_cpoe", 0.0))
    chi_rush_yds = float(actual_stats.get("chi_rush_yards", 0.0))
    det_rush_yds = float(actual_stats.get("det_rush_yards", 0.0))
    explosive_runs = int(actual_stats.get("combined_explosive_runs_10plus", 0))

    det_pass_strong = (chi_pass_epa <= 0.0) or (chi_cpoe <= 0.0)
    both_run_leaky = (chi_rush_yds >= 115.0 and det_rush_yds >= 115.0) or (explosive_runs >= 8)

    if det_pass_strong and both_run_leaky:
        verdict = "CONFIRMED"
    elif det_pass_strong or both_run_leaky:
        verdict = "MIXED"
    else:
        verdict = "REFUTED"

    return {
        "hypothesis_id": "X-AM-2026-11-26-F1",
        "matchup": "CHI@DET",
        "prior_claim": "DET pass defense execution strong; both CHI and DET run defenses leaky",
        "det_pass_def_strong_confirmed": det_pass_strong,
        "both_run_defenses_leaky_confirmed": both_run_leaky,
        "verdict": verdict,
        "observed": {
            "chi_pass_epa": chi_pass_epa,
            "chi_cpoe": chi_cpoe,
            "chi_rush_yards": chi_rush_yds,
            "det_rush_yards": det_rush_yds,
            "combined_explosive_runs_10plus": explosive_runs,
        },
    }


def build_all_verified_sweep_kernels(
    pbp_path: str | Path | None = None,
    sched_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run all local nflverse / schedule verification kernels from the 2026-11-26 AM sweeps."""
    return {
        "schema_version": "1.0.0",
        "nflmcp_clean_pocket_cpoe": compute_clean_pocket_cpoe_allowed(pbp_path=pbp_path),
        "w1_qb_pocket_escape_epa": compute_qb_pocket_escape_epa(pbp_path=pbp_path),
        "w2_cumulative_net_rest": compute_cumulative_net_rest_differential(sched_path=sched_path),
        "f1_matchquarters_chi_det_spec": {
            "matchup": "CHI@DET",
            "status": "PREGAME_LOCKED_FOR_POSTGAME_TEST",
            "rule": "CONFIRMED iff (chi_pass_epa<=0 or chi_cpoe<=0) AND ((chi_rush_yds>=115 and det_rush_yds>=115) or combined_explosive_runs_10plus>=8)",
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compute 2026-11-26 AM sweep verified kernels")
    parser.add_argument("--pbp", default=None, help="Optional pbp parquet path")
    parser.add_argument("--sched", default=None, help="Optional schedule csv path")
    parser.add_argument("--out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    payload = build_all_verified_sweep_kernels(pbp_path=args.pbp, sched_path=args.sched)
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    summary = {
        "ok": True,
        "rams_la_clean_pocket": payload["nflmcp_clean_pocket_cpoe"]["rams_la_verification"],
        "league_avg_clean_pocket": payload["nflmcp_clean_pocket_cpoe"]["league_averages"],
        "w1_top5_escape_rate_x_epa": payload["w1_qb_pocket_escape_epa"]["top_15_escape_rate_x_epa"][:5],
        "w2_claim_check": payload["w2_cumulative_net_rest"]["w2_claim_check"],
        "w2_thanksgiving": payload["w2_cumulative_net_rest"]["thanksgiving_matchups"],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
