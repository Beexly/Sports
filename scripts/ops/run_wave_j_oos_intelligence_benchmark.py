"""Strict Zero-Hindsight Wave J Intelligence Benchmark.

Evaluates two strictly causal, leak-free out-of-sample benchmarks:
  1. Multi-season (`2025 + 2026 W1-W5` train -> `2026 W6-W10` OOS) Quantile-50
     player prop model across all 7 stat markets enriched with NGS, FTN, PFR AdvStats,
     Snap Velocity, and Opponent DVP.
  2. Nov 22 Sunday Week 11 Pinnacle 360 full-board replay (`as_of_week=10`, zero W11 data)
     comparing Cycle 17 vs Wave J Tri-Signal Conjunction across ALL 11 prop markets
     (zero blanket market bans).
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.audit.multi_season_walkforward_harness import (
    load_settled_week11_sunday_ground_truth,
    norm_player,
    norm_team,
)
from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
    build_asof_player_and_defense_snapshots,
    build_causal_player_week_frame,
)
from intelligence.gates.sniper_stage5_conjunction_gate import score_tri_signal_prop_conjunction
from intelligence.models.prop_quantile_matchup_engine import (
    predict_player_prop_quantiles,
    run_strict_oos_2026_w6_w10_quantile_benchmark,
    train_quantile_prop_models,
)

OUT_PATH = REPO_ROOT / "data" / "eval" / "wave_j_multi_season_and_tri_signal_oos_2026_11_23.json"


def run_wave_j_benchmark(repo_root: Path = REPO_ROOT, write_output: bool = True) -> dict[str, Any]:
    w6_w10 = run_strict_oos_2026_w6_w10_quantile_benchmark(repo_root)

    # Strictly as-of Week 10 (ZERO Week 11 data) for Nov 22 Sunday Pinnacle 360 replay
    df_w10 = build_causal_player_week_frame(repo_root, max_season=2026, max_week=10)
    q_models = train_quantile_prop_models(df_w10)
    snaps = build_asof_player_and_defense_snapshots(repo_root, season=2026, as_of_week=10)

    pin = json.loads((repo_root / "data" / "engine" / "nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json").read_text(encoding="utf-8"))
    v17 = json.loads((repo_root / "data" / "engine" / "nov22_cycle17_oos_verdicts_2026_11_23.json").read_text(encoding="utf-8"))
    pkg = json.loads((repo_root / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json").read_text(encoding="utf-8"))
    actuals = load_settled_week11_sunday_ground_truth(repo_root)

    c17_by_key = {(norm_player(x["player"]), x["market"]): x for x in v17.get("player_prop_verdicts") or []}
    gwx = {g["matchup"]: g["weather"] for g in pkg.get("games") or []}

    evaluated: list[dict[str, Any]] = []
    q50_abs_errs: list[float] = []
    c17_abs_errs: list[float] = []

    for matchup, pg in sorted((pin.get("games") or {}).items()):
        if matchup not in actuals["games"]:
            continue
        aw, hm = matchup.split("@")
        fg = (pg.get("periods") or {}).get("full_game") or {}
        tot_l = float((fg.get("total") or {}).get("line") or 45.0)
        hm_sp = -float((fg.get("spread") or {}).get("home_line") or 0.0)
        wx = gwx.get(matchup, {})
        is_dome = 1.0 if wx.get("indoor") else 0.0
        wind_c = 0.0 if is_dome else float(wx.get("wind_mph", 5.0))

        for pp in pg.get("player_props") or []:
            mkt = str(pp.get("market") or "")
            ln_raw = pp.get("line")
            if ln_raw is None:
                continue
            ln = float(ln_raw)
            nk = norm_player(pp["player"])
            c17 = c17_by_key.get((nk, mkt))
            if not c17:
                continue

            tm = norm_team(c17["team"])
            opp = norm_team(hm if tm == norm_team(aw) else aw)
            act_rec = actuals["players_by_key"].get(f"{nk}|{tm}")
            if not act_rec or mkt not in act_rec:
                continue
            actual_val = float(act_rec[mkt])
            if abs(actual_val - ln) < 1e-9:
                continue

            fo = float(pp.get("fair_over_prob") or 0.5)
            fu = float(pp.get("fair_under_prob") or 0.5)
            raw_p = float(c17.get("raw_model_prob") or 0.5)
            sim_over = raw_p if str(c17.get("direction")).upper() == "OVER" else (1.0 - raw_p)

            p_snap = snaps["players"].get(nk)
            q_out = None
            if p_snap and p_snap.get("gp", 0) >= 4 and mkt in q_models:
                sp_tm = hm_sp if tm == norm_team(hm) else -hm_sp
                gctx = {
                    "implied_pts": 0.5 * (tot_l + sp_tm),
                    "team_spread": sp_tm,
                    "total_line": tot_l,
                    "is_dome": is_dome,
                    "wind_c": wind_c,
                }
                q_out = predict_player_prop_quantiles(
                    q_models,
                    mkt,
                    p_snap,
                    snaps["dvp"].get((opp, p_snap["pos"])),
                    snaps["adv_def"].get(opp),
                    gctx,
                    line=ln,
                )

            verdict = score_tri_signal_prop_conjunction(
                market=mkt,
                pinnacle_fair_over=fo,
                pinnacle_fair_under=fu,
                sim_over_prob=sim_over,
                q50_over_prob=q_out.get("p_q50_over") if q_out else None,
                line=ln,
                q50=q_out.get("q50") if q_out else None,
                has_verified_catalyst=bool(str(c17.get("status") or "").upper() == "Q"),
                snap_velocity=q_out.get("snap_velocity") if q_out else None,
                opp_ypt=q_out.get("opp_ypt") if q_out else None,
                opp_dvp=q_out.get("dvp_index") if q_out else None,
            )
            hit = (actual_val > ln) if verdict["side"] == "OVER" else (actual_val < ln)
            evaluated.append({
                "matchup": matchup,
                "player": pp["player"],
                "market": mkt,
                "side": verdict["side"],
                "tier": verdict["tier"],
                "publishAllowed": verdict["publishAllowed"],
                "p_tri": verdict["p_tri"],
                "p_mkt": verdict["p_mkt"],
                "p_sim": verdict["p_sim"],
                "hit": int(hit),
            })
            if q_out is not None:
                q50_abs_errs.append(abs(actual_val - float(q_out["q50"])))
                c17_abs_errs.append(abs(actual_val - float(c17["sim_mean"])))

    def _summ(rows: list[dict[str, Any]]) -> dict[str, Any]:
        if not rows:
            return {"n": 0, "wins": 0, "losses": 0, "hit_rate": 0.0, "brier": None}
        w = sum(r["hit"] for r in rows)
        n = len(rows)
        brier = float(np.mean([(r["p_tri"] - r["hit"]) ** 2 for r in rows]))
        ov = [r for r in rows if r["side"] == "OVER"]
        un = [r for r in rows if r["side"] == "UNDER"]
        return {
            "n": n,
            "wins": w,
            "losses": n - w,
            "hit_rate": round(w / n, 4),
            "brier": round(brier, 5),
            "over_record": f"{sum(x['hit'] for x in ov)}-{len(ov)-sum(x['hit'] for x in ov)}",
            "under_record": f"{sum(x['hit'] for x in un)}-{len(un)-sum(x['hit'] for x in un)}",
        }

    tier_a = [r for r in evaluated if r["tier"] == "SNIPER_TIER_A"]
    tier_b = [r for r in evaluated if r["tier"] == "STANDARD_TIER_B"]
    tier_c = [r for r in evaluated if r["tier"] == "RESEARCH_TIER_C"]
    published = tier_a + tier_b
    by_mkt_pub: dict[str, dict[str, Any]] = {}
    for mkt in sorted({r["market"] for r in published}):
        sub = [r for r in published if r["market"] == mkt]
        by_mkt_pub[mkt] = {"n": len(sub), "wins": sum(x["hit"] for x in sub), "hit_rate": round(sum(x["hit"] for x in sub) / len(sub), 4)}

    report = {
        "schema": "gse_wave_j_multi_season_and_tri_signal_oos_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "multi_season_q50_w6_w10": w6_w10,
        "nov22_pinnacle360_tri_signal_oos": {
            "as_of_cutoff": "2026_W10",
            "cycle17_mae_on_matched": round(float(np.mean(c17_abs_errs)), 3) if c17_abs_errs else None,
            "wave_j_q50_mae_on_matched": round(float(np.mean(q50_abs_errs)), 3) if q50_abs_errs else None,
            "all_board": _summ(evaluated),
            "published_total": _summ(published),
            "SNIPER_TIER_A": _summ(tier_a),
            "STANDARD_TIER_B": _summ(tier_b),
            "RESEARCH_TIER_C": _summ(tier_c),
            "published_by_market": by_mkt_pub,
        },
    }
    if write_output:
        OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run_wave_j_benchmark(write_output=True), indent=2))
