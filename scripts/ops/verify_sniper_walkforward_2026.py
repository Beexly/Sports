"""
Strict Causal Walk-Forward Verifier for 2026 NFL Weeks 1-11 (`pbp_2026_w1_w11.parquet`).

Protocol:
- Uses ONLY `data/nflverse/pbp_2026_w1_w11.parquet` (read-only).
- Weeks 1-3 initialize Bayesian team states; Weeks 4-11 are strictly out-of-sample
  (for Week W, predicts every Week W game BEFORE observing Week W outcomes).
- Reports `indoor_dome` vs `outdoor` ECE, Brier score vs closing line baseline,
  and Sniper-5 filtered ATS results at -110 vig.
- Automatically enforces honest Stage-5 PASS state in `data/published/active_sniper_card.json`
  unless walk-forward net units AND realized edge are strictly positive.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List
import numpy as np
import pandas as pd

from intelligence.models.hmnn_sequential_filter import (
    CompactHMNNSequentialFilter,
    VariationalDropConnectHMNN,
    expected_calibration_error,
)
from scripts.ops.gse_sniper_card import (
    ACTIVE_CARD_PATH,
    SniperCandidate,
    build_sniper_card,
    evaluate_sniper_candidate,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
PBP_2026_PATH = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w11.parquet"
REPORT_OUT_PATH = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "sniper_walkforward_2026_w1_w11.json"


def _build_game_table(df: pd.DataFrame) -> pd.DataFrame:
    plays = df[df["play_type"].isin(["pass", "run"])].copy()
    team_epa = (
        plays.groupby(["game_id", "posteam"], dropna=True)
        .agg(mean_epa=("epa", "mean"), n_plays=("epa", "count"))
        .reset_index()
    )

    games = (
        df.groupby("game_id")
        .agg(
            week=("week", "first"),
            home_team=("home_team", "first"),
            away_team=("away_team", "first"),
            home_score=("home_score", "last"),
            away_score=("away_score", "last"),
            spread_line=("spread_line", "first"),
            total_line=("total_line", "first"),
            roof=("roof", "first"),
            wind=("wind", "mean") if "wind" in df.columns else ("spread_line", lambda _: 0.0),
        )
        .reset_index()
    )

    epa_lookup: Dict[tuple[str, str], tuple[float, int]] = {
        (str(r["game_id"]), str(r["posteam"])): (float(r["mean_epa"]), int(r["n_plays"]))
        for _, r in team_epa.iterrows()
    }

    home_epas, away_epas, home_n, away_n = [], [], [], []
    for _, row in games.iterrows():
        gid = str(row["game_id"])
        he, hn = epa_lookup.get((gid, str(row["home_team"])), (0.0, 62))
        ae, an = epa_lookup.get((gid, str(row["away_team"])), (0.0, 62))
        home_epas.append(he)
        away_epas.append(ae)
        home_n.append(hn)
        away_n.append(an)

    games["home_off_epa"] = home_epas
    games["away_off_epa"] = away_epas
    games["home_plays"] = home_n
    games["away_plays"] = away_n
    games["home_margin"] = games["home_score"] - games["away_score"]
    # nflverse convention: spread_line > 0 means home is favored by `spread_line`.
    games["home_vs_spread"] = games["home_margin"] - games["spread_line"]
    games["wind"] = games["wind"].fillna(0.0)
    return games.sort_values(["week", "game_id"]).reset_index(drop=True)


def run_walkforward_verification(
    pbp_path: Path = PBP_2026_PATH,
    write_outputs: bool = True,
) -> Dict[str, Any]:
    df = pd.read_parquet(
        pbp_path,
        columns=[
            c
            for c in [
                "game_id",
                "week",
                "home_team",
                "away_team",
                "home_score",
                "away_score",
                "spread_line",
                "total_line",
                "roof",
                "wind",
                "play_type",
                "posteam",
                "epa",
            ]
        ],
    )
    games = _build_game_table(df)
    hmnn = CompactHMNNSequentialFilter()
    elbo_hmnn = VariationalDropConnectHMNN(n_features=6, gamma=0.75, phi=0.25, alpha=0.85, sigma=0.25, c=4.0)

    oos_records: List[Dict[str, Any]] = []
    historical_cal_obs: List[tuple[float, int, str]] = []
    sniper_bets: List[Dict[str, Any]] = []
    elbo_brier_list: List[float] = []
    elbo_ci95_widths: List[float] = []

    for week in sorted(games["week"].unique()):
        wk_df = games[games["week"] == week]
        wk_X: List[np.ndarray] = []
        wk_y: List[int] = []
        if int(week) >= 4:
            # Refit gentle calibration strictly from weeks < current week
            if len(historical_cal_obs) >= 24:
                hmnn.fit_environment_calibrator(historical_cal_obs)

            wk_candidates: List[tuple[SniperCandidate, float]] = []
            for idx, row in wk_df.iterrows():
                spread = float(row["spread_line"])
                margin_vs_spread = float(row["home_vs_spread"])
                if abs(margin_vs_spread) < 1e-6:
                    # Push excluded from binary ATS calibration; still counted in ledger
                    home_cover = None
                else:
                    home_cover = 1 if margin_vs_spread > 0 else 0

                feats, _ = hmnn.build_matchup_features(
                    home_team=str(row["home_team"]),
                    away_team=str(row["away_team"]),
                    spread_line=spread,
                    roof=str(row["roof"]),
                    wind_mph=float(row["wind"]),
                )
                elbo_pred = elbo_hmnn.predict_posterior(feats[None, :], n_samples=150, seed=202600 + int(week) * 100 + int(idx))
                p_elbo = float(elbo_pred["p_mean"][0])
                w95_elbo = float(elbo_pred["ci_width_95"][0])
                elbo_ci95_widths.append(w95_elbo)

                pred = hmnn.predict_ats_home_posterior(
                    home_team=str(row["home_team"]),
                    away_team=str(row["away_team"]),
                    spread_line=spread,
                    roof=str(row["roof"]),
                    wind_mph=float(row["wind"]),
                    n_samples=200,
                    seed=202600 + int(week) * 100 + int(idx),
                )

                env = str(pred["environment"])
                p_home = float(pred["p_home_cover"])
                p_away = float(pred["p_away_cover"])

                if home_cover is not None:
                    elbo_brier_list.append((p_elbo - home_cover) ** 2)
                    wk_X.append(feats)
                    wk_y.append(home_cover)
                    historical_cal_obs.append((p_home, home_cover, env))
                    oos_records.append(
                        {
                            "week": int(week),
                            "game_id": str(row["game_id"]),
                            "environment": env,
                            "p_home_cover": p_home,
                            "y_home_cover": home_cover,
                            "brier_model": (p_home - home_cover) ** 2,
                            "brier_close_baseline": (0.5 - home_cover) ** 2,
                        }
                    )

                # Evaluate both ATS sides against -110 market fair 0.50 (breakeven 0.5238)
                for side, team, p_m, p_lo, p_hi, vs_sp in (
                    ("HOME", str(row["home_team"]), p_home, float(pred["p_home_low_90"]), float(pred["p_home_high_90"]), margin_vs_spread),
                    ("AWAY", str(row["away_team"]), p_away, float(pred["p_away_low_90"]), float(pred["p_away_high_90"]), -margin_vs_spread),
                ):
                    cand = SniperCandidate(
                        game_id=str(row["game_id"]),
                        matchup=f"{row['away_team']}@{row['home_team']}",
                        market="Spread",
                        selection=f"{team} {side}",
                        american_odds=-110.0,
                        p_mean=p_m,
                        p_low_90=p_lo,
                        p_high_90=p_hi,
                        market_fair_prob=0.50,
                        environment=env,
                    )
                    verdict = evaluate_sniper_candidate(cand, min_low_ci_edge=0.01)
                    if verdict["approved"]:
                        wk_candidates.append((cand, vs_sp))

            # Portfolio cap: max 1/game, max 8/week
            wk_candidates.sort(key=lambda pair: pair[0].p_low_90, reverse=True)
            seen_g = set()
            wk_count = 0
            for cand, vs_sp in wk_candidates:
                if cand.game_id in seen_g:
                    continue
                seen_g.add(cand.game_id)
                wk_count += 1
                if abs(vs_sp) < 1e-6:
                    res = "PUSH"
                    units = 0.0
                elif vs_sp > 0:
                    res = "WIN"
                    units = round(100.0 / 110.0, 4)
                else:
                    res = "LOSS"
                    units = -1.0
                sniper_bets.append(
                    {
                        "week": int(week),
                        "game_id": cand.game_id,
                        "selection": cand.selection,
                        "environment": cand.environment,
                        "p_mean": cand.p_mean,
                        "p_low_90": cand.p_low_90,
                        "result": res,
                        "units": units,
                    }
                )
                if wk_count >= 8:
                    break

        # Strictly post-week causal state update AFTER week predictions are logged
        if len(wk_X) > 0:
            elbo_hmnn.fit_step_elbo(np.stack(wk_X, axis=0), np.array(wk_y, dtype=np.float64), epochs=15, lr=0.04, seed=2026 + int(week))
        for _, row in wk_df.iterrows():
            hmnn.update_from_settled_game(
                home_team=str(row["home_team"]),
                away_team=str(row["away_team"]),
                home_off_epa=float(row["home_off_epa"]),
                away_off_epa=float(row["away_off_epa"]),
                home_margin_vs_spread=float(row["home_vs_spread"]),
                home_plays=float(row["home_plays"]),
                away_plays=float(row["away_plays"]),
            )

    oos_df = pd.DataFrame(oos_records)
    env_metrics: Dict[str, Any] = {}
    for env in ("indoor_dome", "outdoor"):
        sub = oos_df[oos_df["environment"] == env]
        if len(sub) > 0:
            env_metrics[env] = {
                "games": int(len(sub)),
                "ece": expected_calibration_error(sub["p_home_cover"].to_numpy(), sub["y_home_cover"].to_numpy(), n_bins=5),
                "brier_model": round(float(sub["brier_model"].mean()), 5),
                "brier_close_baseline": round(float(sub["brier_close_baseline"].mean()), 5),
            }
        else:
            env_metrics[env] = {"games": 0, "ece": None, "brier_model": None, "brier_close_baseline": None}

    wins = sum(1 for b in sniper_bets if b["result"] == "WIN")
    losses = sum(1 for b in sniper_bets if b["result"] == "LOSS")
    pushes = sum(1 for b in sniper_bets if b["result"] == "PUSH")
    net_units = round(sum(b["units"] for b in sniper_bets), 4)
    graded = wins + losses
    win_rate = round(wins / graded, 4) if graded > 0 else 0.0
    roi = round(net_units / max(1, graded), 4) if graded > 0 else 0.0
    walkforward_verified = bool(graded >= 10 and net_units > 0 and win_rate > 0.5238)

    report = {
        "schema": "gse.walkforward_2026_w1_w11.v1",
        "total_games_in_parquet": int(len(games)),
        "oos_weeks_evaluated": "4-11",
        "oos_graded_games": int(len(oos_df)),
        "overall_brier_model": round(float(oos_df["brier_model"].mean()), 5) if len(oos_df) else None,
        "overall_brier_close_baseline": round(float(oos_df["brier_close_baseline"].mean()), 5) if len(oos_df) else None,
        "hmnn_2004_06963v3_elbo_brier": round(float(np.mean(elbo_brier_list)), 5) if elbo_brier_list else None,
        "hmnn_2004_06963v3_mean_ci95_width": round(float(np.mean(elbo_ci95_widths)), 4) if elbo_ci95_widths else None,
        "environment_metrics": env_metrics,
        "sniper5_filtered": {
            "bets_placed": len(sniper_bets),
            "wins": wins,
            "losses": losses,
            "pushes": pushes,
            "win_rate": win_rate,
            "net_units_at_minus_110": net_units,
            "roi": roi,
            "walkforward_verified_positive": walkforward_verified,
            "bets": sniper_bets,
        },
    }

    if write_outputs:
        REPORT_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_OUT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
        build_sniper_card(
            candidates=[],
            walkforward_verified=walkforward_verified,
            walkforward_summary={
                "oos_weeks": "4-11",
                "record": f"{wins}-{losses}-{pushes}",
                "win_rate": win_rate,
                "net_units": net_units,
                "roi": roi,
                "indoor_dome_ece": env_metrics["indoor_dome"]["ece"],
                "outdoor_ece": env_metrics["outdoor"]["ece"],
                "verified_positive": walkforward_verified,
            },
            output_path=ACTIVE_CARD_PATH,
        )

    return report


if __name__ == "__main__":
    summary = run_walkforward_verification(write_outputs=True)
    print(json.dumps(summary, indent=2))
