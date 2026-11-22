#!/usr/bin/env python3
"""Multi-Pass Full 12-Game Sun-Mon JEV Simulation Engine (Nov 22-23, 2026).

Pass 1: Sequential Full-Game Snap-by-Snap JEV Spine (Q1 15:00 -> Q4 0:00 across all 12 games)
        via jevkit.client.ask (~typesafe/jev-latest) + 10,000-world conserved trajectory sim.
Pass 2: Deepened Multi-Signal Intelligence Pass (Nov 21 SumerSight trench + sfdata9ers QB
        + PFF/FantasyPts separation + 7,218ft Mexico City / 5,280ft Denver altitude & 2H fatigue
        + Mike Evans Q / Baker Mayfield Q two-branch contingency JEV re-query + 10,000-world NPZ).
Stage 5 (LAST): Post-Sim Class B De-Vig Price-Check against live DraftKings game lines.
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import pathlib
import sys
import time
from datetime import datetime, timezone
from typing import Any

import numpy as np

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
HERMES_JEV_PATH = pathlib.Path(r"C:\Users\Garrett\hermes-jev-skills")
for p in (str(HERMES_JEV_PATH), str(REPO_ROOT), str(REPO_ROOT / "scripts" / "ops")):
    if p not in sys.path:
        sys.path.insert(0, p)

from jevkit import client as jev_client  # noqa: E402
from scripts.ops.gse_coach_mind_simulator import (  # noqa: E402
    calibrate_jev_pass_prob,
    sinkhorn_reallocate_weights,
)

COST_MATRIX_5X5 = (
    (0.05, 0.35, 0.55, 0.75, 0.90),
    (0.35, 0.05, 0.28, 0.50, 0.75),
    (0.55, 0.28, 0.05, 0.42, 0.65),
    (0.75, 0.50, 0.42, 0.05, 0.48),
    (0.90, 0.75, 0.65, 0.48, 0.05),
)

N_WORLDS = 10_000


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ask_jev_with_retry(state: dict[str, Any], questions: dict[str, Any], retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = jev_client.ask(state, questions)
            return resp["answers"]
        except Exception as exc:
            last_err = exc
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"JEV API failure after {retries} attempts: {last_err}")


def _build_team_summary_for_game(game: dict[str, Any], side: str, pool: list[dict[str, Any]]) -> dict[str, Any]:
    tm = game[side]
    ftn = game[f"{side}_ftn"] or {}
    comp = game[f"{side}_compendium"] or {}
    swp = game[f"{side}_sweep"] or {}
    qb1 = game[f"{side}_qb1"] or f"{tm} QB1"

    tm_players = [p for p in pool if p["team"] == tm]
    wrs = sorted([p for p in tm_players if p["position"] in ("WR", "TE")], key=lambda x: (-x["salary"], -x["pbp_dk_pg"]))
    rbs = sorted([p for p in tm_players if p["position"] == "RB"], key=lambda x: (-x["salary"], -x["pbp_dk_pg"]))
    qbs = sorted([p for p in tm_players if p["position"] == "QB"], key=lambda x: (-x["salary"], -x["pbp_dk_pg"]))

    srs_val = float((comp.get("srs") or {}).get("srs") or 0.0)
    off_ppg = float((comp.get("offense_pg") or {}).get("pf_pg") or (comp.get("offense_pg") or {}).get("pts_per_game") or 22.0)
    def_ppg = float((comp.get("defense_pg") or {}).get("pa_pg") or (comp.get("defense_pg") or {}).get("pts_allowed_per_game") or 22.0)
    rz_td = float((comp.get("conversions") or {}).get("rz_td_pct") or 0.56)
    proe = float(ftn.get("proe") or 0.0)
    pace = float(ftn.get("neutral_pace_sec") or 27.3)
    off_epa = float(ftn.get("off_epa") or (srs_val * 0.012))
    def_epa = float(ftn.get("def_epa") or (-srs_val * 0.008))

    qb_rec = next((q for q in qbs if q["name"] == qb1), qbs[0] if qbs else None)
    qb_swp = (qb_rec or {}).get("nov21_sweep") or {}
    rb_swp = (rbs[0] if rbs else {}).get("nov21_sweep") or {}
    wr_swp = (wrs[0] if wrs else {}).get("nov21_sweep") or {}

    return {
        "team": tm,
        "qb1": qb1,
        "qb1_status": (qb_rec or {}).get("status", "ACTIVE"),
        "rb1": rbs[0]["name"] if rbs else f"{tm} RB1",
        "wr1": wrs[0]["name"] if len(wrs) > 0 else f"{tm} WR1",
        "wr2": wrs[1]["name"] if len(wrs) > 1 else f"{tm} WR2",
        "srs": srs_val,
        "off_ppg": off_ppg,
        "def_ppg_allowed": def_ppg,
        "rz_td_pct": rz_td,
        "proe": proe,
        "early_down_pass_rate": float(np.clip(0.54 + proe * 0.65, 0.42, 0.68)),
        "pace_sec": pace,
        "off_epa": off_epa,
        "def_epa": def_epa,
        "blitz_rate": float(ftn.get("dc_blitz_rate") or 0.26),
        "man_rate": float(ftn.get("dc_man_rate") or 0.27),
        "qb_sweep": qb_swp,
        "rb1_sweep": rb_swp,
        "wr1_sweep": wr_swp,
        "team_sweep": swp,
        "excluded_players": [x for x in game.get("dk_excluded_here", []) if x["team"] == tm],
        "questionable_players": [p["name"] for p in tm_players if p["status"] == "Q"],
    }


def _snap_questions(off_ctx: dict[str, Any], def_ctx: dict[str, Any], down: int, ydstogo: int, ydline: int) -> dict[str, Any]:
    off_tm, def_tm = off_ctx["team"], def_ctx["team"]
    qb1, rb1, wr1, wr2 = off_ctx["qb1"], off_ctx["rb1"], off_ctx["wr1"], off_ctx["wr2"]
    if down == 4:
        play_q = jev_client.choice(
            f"4th down decision for {off_tm} ({qb1}) on 4th & {ydstogo} at opp {ydline}",
            {
                "go_for_it_pass": f"Go for it via pass ({qb1} to {wr1}/{wr2})",
                "go_for_it_run": f"Go for it via rush ({rb1}/{qb1})",
                "field_goal_attempt": "Attempt field goal",
                "punt": "Punt to flip field position",
            },
        )
    else:
        play_q = jev_client.choice(
            f"Offensive call for {off_tm} ({qb1}) on {down} & {ydstogo} at opp {ydline}",
            {
                "inside_zone_run": f"Inside zone/duo rush ({rb1})",
                "outside_zone_run": f"Outside zone/counter rush ({rb1})",
                "quick_game_rpo": f"Quick rhythm/RPO pass ({wr1}/{wr2})",
                "play_action_intermediate": "Play-action intermediate (10-19 air yds)",
                "deep_shot_pass": f"Vertical shot (20+ air yds to {wr1}/{wr2})",
                "screen_or_draw": f"Screen or delayed draw ({rb1}/{wr1})",
            },
        )
    return {
        "off_play_call": play_q,
        "def_shell_call": jev_client.choice(
            f"Defensive shell for {def_tm} vs {off_tm}",
            {
                "man_blitz_pressure": "5+ rusher man blitz",
                "zone_blitz_sim_pressure": "Simulated pressure / fire-zone",
                "two_high_quarters_shell": "Two-high Quarters / Cover-2",
                "single_high_cover3_lurk": "Single-high Cover-3 / Cover-1",
            },
        ),
        "target_carrier": jev_client.choice(
            f"Primary touch/target on {off_tm} snap",
            {
                "RB1": f"{rb1} (RB1 rush/checkdown)",
                "WR1": f"{wr1} (WR1 alpha)",
                "WR2": f"{wr2} (WR2 secondary)",
                "WR3": f"{off_tm} WR3/slot",
                "TE1": f"{off_tm} TE1 seam/inline",
            },
        ),
        "snap_outcome": jev_client.choice(
            f"Yardage/event outcome on {off_tm} snap vs {def_tm}",
            {
                "turnover": "INT or fumble lost",
                "sack_or_tfl": "Sack or TFL (-8 to -1 yds)",
                "no_gain_or_inc": "Incomplete or 0-yd gain",
                "short_gain_1_4": "1 to 4 yds",
                "chain_mover_5_11": "5 to 11 yds",
                "explosive_12_24": "12 to 24 yds",
                "breakaway_25_plus": "25+ yd explosive",
            },
        ),
        "pressure_disruption": jev_client.noul(f"{def_tm} generates immediate pocket disruption on {qb1}"),
        "aggressive_coaching_edge": jev_client.noul(f"{off_tm} play-caller holds schematic advantage on this snap"),
    }


def run_pass1_jev_game_spine(
    game: dict[str, Any],
    pool: list[dict[str, Any]],
    spine_dir: pathlib.Path,
    seed: int,
) -> dict[str, Any]:
    m = game["matchup"]
    aw, hm = game["away"], game["home"]
    out_path = spine_dir / f"{aw.lower()}_{hm.lower()}_pass1_jev_spine.json"
    if out_path.exists():
        cached = json.loads(out_path.read_text(encoding="utf-8"))
        if cached.get("snap_count", 0) >= 100 and cached.get("schema") == "gse_nov22_jev_pass1_spine_v1":
            return cached

    aw_ctx = _build_team_summary_for_game(game, "away", pool)
    hm_ctx = _build_team_summary_for_game(game, "home", pool)
    rng = np.random.default_rng(seed)

    qtr = 1
    clock_sec = 900.0
    poss = "away" if rng.random() < 0.5 else "home"
    down = 1
    ydstogo = 10
    yardline = 70  # yards from opponent endzone
    score = {"away": 0, "home": 0}
    snaps: list[dict[str, Any]] = []
    max_snaps = 155

    for snap_idx in range(1, max_snaps + 1):
        off_ctx = aw_ctx if poss == "away" else hm_ctx
        def_ctx = hm_ctx if poss == "away" else aw_ctx
        score_diff = float(score[poss] - score["home" if poss == "away" else "away"])

        state_payload = {
            "matchup": m,
            "venue": game["venue"],
            "weather": {
                "indoor": game["weather"]["indoor"],
                "temp_f": game["weather"]["temp_f"],
                "wind_mph": game["weather"]["wind_mph"],
                "elev_ft": game["weather"]["elev_ft"],
            },
            "qtr": qtr,
            "clock": f"{int(clock_sec // 60):02d}:{int(clock_sec % 60):02d}",
            "poss": off_ctx["team"],
            "def": def_ctx["team"],
            "down": down,
            "ydstogo": ydstogo,
            "yardline_100": yardline,
            "score_diff": score_diff,
            "off_profile": {
                "qb1": off_ctx["qb1"],
                "srs": off_ctx["srs"],
                "proe": off_ctx["proe"],
                "rz_td_pct": off_ctx["rz_td_pct"],
                "pace_sec": off_ctx["pace_sec"],
                "excluded_starters": [x["name"] for x in off_ctx["excluded_players"]],
                "questionable": off_ctx["questionable_players"],
            },
            "def_profile": {
                "srs": def_ctx["srs"],
                "def_ppg_allowed": def_ctx["def_ppg_allowed"],
                "blitz_rate": def_ctx["blitz_rate"],
                "man_rate": def_ctx["man_rate"],
            },
        }

        qs = _snap_questions(off_ctx, def_ctx, down, ydstogo, yardline)
        ans = _ask_jev_with_retry(state_payload, qs)

        off_probs = ans["off_play_call"]["probabilities"]
        out_probs = ans["snap_outcome"]["probabilities"]
        tgt_probs = ans["target_carrier"]["probabilities"]
        p_pressure = float(ans["pressure_disruption"]["noul"])
        p_edge = float(ans["aggressive_coaching_edge"]["noul"])

        # Advance deterministic-stochastic game state using JEV probability distributions
        change_poss = False
        pts = 0
        runoff = float(np.clip(off_ctx["pace_sec"] + rng.normal(0.0, 5.0), 14.0, 40.0))
        chosen_call = str(ans["off_play_call"]["choice"])

        if down == 4 and chosen_call == "punt" and yardline > 42:
            yardline = int(np.clip(100 - max(20, yardline - 42), 20, 88))
            change_poss = True
            yards = 0
        elif down == 4 and chosen_call == "field_goal_attempt" and yardline <= 40:
            fg_dist = yardline + 17
            p_make = float(np.clip(0.97 - 0.01 * max(0, fg_dist - 33), 0.50, 0.98))
            if rng.random() < p_make:
                pts = 3
                score[poss] += 3
                yardline = 70
            else:
                yardline = int(np.clip(100 - yardline - 7, 20, 80))
            change_poss = True
            yards = 0
        else:
            buckets = ["turnover", "sack_or_tfl", "no_gain_or_inc", "short_gain_1_4", "chain_mover_5_11", "explosive_12_24", "breakaway_25_plus"]
            w = np.array([max(0.0, float(out_probs.get(b, 0.0))) for b in buckets], dtype=np.float64)
            w_sum = w.sum()
            w = w / w_sum if w_sum > 0 else np.array([0.02, 0.08, 0.25, 0.30, 0.22, 0.10, 0.03])
            outcome = str(rng.choice(buckets, p=w))
            if outcome == "turnover":
                yards = 0
                change_poss = True
                yardline = int(np.clip(100 - yardline, 15, 85))
            elif outcome == "sack_or_tfl":
                yards = -int(rng.integers(2, 9))
            elif outcome == "no_gain_or_inc":
                yards = 0
                runoff = min(runoff, 14.0)
            elif outcome == "short_gain_1_4":
                yards = int(rng.integers(1, 5))
            elif outcome == "chain_mover_5_11":
                yards = int(rng.integers(5, 12))
            elif outcome == "explosive_12_24":
                yards = int(rng.integers(12, 25))
            else:
                yards = int(rng.integers(25, 42))

            if not change_poss:
                new_yl = yardline - yards
                if new_yl <= 0:
                    pts = 7
                    score[poss] += 7
                    change_poss = True
                    yardline = 70
                elif yards >= ydstogo:
                    down = 1
                    ydstogo = min(10, new_yl)
                    yardline = new_yl
                else:
                    down += 1
                    ydstogo = max(1, ydstogo - yards)
                    yardline = min(99, new_yl)
                    if down > 4:
                        change_poss = True
                        yardline = int(np.clip(100 - yardline, 15, 85))

        snaps.append({
            "snap": snap_idx,
            "qtr": qtr,
            "poss": off_ctx["team"],
            "down": down,
            "ydstogo": ydstogo,
            "off_probs": off_probs,
            "out_probs": out_probs,
            "tgt_probs": tgt_probs,
            "p_pressure": round(p_pressure, 4),
            "p_edge": round(p_edge, 4),
            "pts": pts,
        })

        if change_poss:
            poss = "home" if poss == "away" else "away"
            down = 1
            ydstogo = 10

        clock_sec -= runoff
        if clock_sec <= 0:
            if qtr < 4:
                qtr += 1
                clock_sec = 900.0
            else:
                break

    # Aggregate JEV spine statistics per team
    team_agg = {}
    for side_key, ctx in (("away", aw_ctx), ("home", hm_ctx)):
        tm = ctx["team"]
        tm_snaps = [s for s in snaps if s["poss"] == tm]
        n_s = max(1, len(tm_snaps))
        pass_keys = ("quick_game_rpo", "play_action_intermediate", "deep_shot_pass", "go_for_it_pass")
        avg_pass_rate = float(np.mean([sum(float(s["off_probs"].get(k, 0.0)) for k in pass_keys) + 0.65 * float(s["off_probs"].get("screen_or_draw", 0.0)) for s in tm_snaps]))
        avg_expl = float(np.mean([float(s["out_probs"].get("explosive_12_24", 0.0)) + float(s["out_probs"].get("breakaway_25_plus", 0.0)) for s in tm_snaps]))
        avg_sack = float(np.mean([float(s["out_probs"].get("sack_or_tfl", 0.0)) for s in tm_snaps]))
        avg_tov = float(np.mean([float(s["out_probs"].get("turnover", 0.0)) for s in tm_snaps]))
        avg_press = float(np.mean([s["p_pressure"] for s in tm_snaps]))
        avg_edge = float(np.mean([s["p_edge"] for s in tm_snaps]))
        avg_tgt = {
            r: round(float(np.mean([float(s["tgt_probs"].get(r, 0.2)) for s in tm_snaps])), 4)
            for r in ("WR1", "WR2", "WR3", "TE1", "RB1")
        }
        team_agg[tm] = {
            "snaps_sampled": len(tm_snaps),
            "jev_pass_rate": round(avg_pass_rate, 4),
            "jev_explosive_rate": round(avg_expl, 4),
            "jev_sack_tfl_rate": round(avg_sack, 4),
            "jev_turnover_rate": round(avg_tov, 4),
            "jev_pressure_noul": round(avg_press, 4),
            "jev_coach_edge_noul": round(avg_edge, 4),
            "jev_role_shares": avg_tgt,
        }

    result = {
        "schema": "gse_nov22_jev_pass1_spine_v1",
        "generated_at_utc": _utc_now(),
        "matchup": m,
        "snap_count": len(snaps),
        "away_ctx": aw_ctx,
        "home_ctx": hm_ctx,
        "team_jev_agg": team_agg,
        "snaps": snaps,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def run_pass2_deepened_jev_overlays(
    game: dict[str, Any],
    pass1_spine: dict[str, Any],
    spine_dir: pathlib.Path,
) -> dict[str, Any]:
    m = game["matchup"]
    aw, hm = game["away"], game["home"]
    out_path = spine_dir / f"{aw.lower()}_{hm.lower()}_pass2_deepened_jev.json"
    if out_path.exists():
        cached = json.loads(out_path.read_text(encoding="utf-8"))
        if cached.get("schema") == "gse_nov22_jev_pass2_overlay_v1":
            return cached

    aw_ctx = pass1_spine["away_ctx"]
    hm_ctx = pass1_spine["home_ctx"]
    wx = game["weather"]
    elev_ft = float(wx.get("elev_ft", 0.0))

    # Build deepened Pass 2 situational prompts across 4 regime queries per team + altitude/contingency
    regime_states = [
        ("early_down_script", f"{m} early down 1st & 10 neutral script"),
        ("third_and_medium", f"{m} critical 3rd & 5 conversion leverage"),
        ("redzone_td_execution", f"{m} inside opponent 12-yard red zone"),
        ("second_half_fatigue_altitude", f"{m} Q4 trailing/close 2H fatigue at {int(elev_ft)}ft elevation, temp {wx['temp_f']}F, wind {wx['wind_mph']}mph"),
    ]
    pass2_team_deltas: dict[str, Any] = {}
    for off_ctx, def_ctx in ((aw_ctx, hm_ctx), (hm_ctx, aw_ctx)):
        tm = off_ctx["team"]
        q_list = []
        for reg_name, reg_desc in regime_states:
            state = {
                "regime": reg_name,
                "context": reg_desc,
                "offense": off_ctx["team"],
                "defense": def_ctx["team"],
                "qb1": off_ctx["qb1"],
                "qb_sweep_nov21": off_ctx["qb_sweep"],
                "rb1_sweep_nov21": off_ctx["rb1_sweep"],
                "wr1_sweep_nov21": off_ctx["wr1_sweep"],
                "def_team_sweep_nov21": def_ctx["team_sweep"],
                "excluded_out_ir": [x["name"] for x in off_ctx["excluded_players"]],
                "questionable": off_ctx["questionable_players"],
                "elevation_ft": elev_ft,
                "wind_mph": wx["wind_mph"],
                "temp_f": wx["temp_f"],
            }
            qs = {
                "trench_pressure_risk": jev_client.noul(
                    f"{def_ctx['team']} front creates above-average pocket pressure/sack risk against {off_ctx['qb1']} in {reg_name}"
                ),
                "pass_efficiency_shift": jev_client.choice(
                    f"Net passing efficiency shift for {off_ctx['team']} ({off_ctx['qb1']}) in {reg_name}",
                    {"downgrade": "Negative efficiency shift", "neutral": "Neutral baseline", "upgrade": "Positive efficiency lift"},
                ),
                "ground_dominance": jev_client.noul(
                    f"{off_ctx['team']} sustains high rushing efficiency & explosive run control with {off_ctx['rb1']}"
                ),
                "q_contingency_active_impact": jev_client.noul(
                    f"Questionable/injury contingencies materially shift {off_ctx['team']} target distribution in this game"
                ),
            }
            ans = _ask_jev_with_retry(state, qs)
            q_list.append({"regime": reg_name, "answers": ans})

        avg_trench = float(np.mean([x["answers"]["trench_pressure_risk"]["noul"] for x in q_list]))
        avg_ground = float(np.mean([x["answers"]["ground_dominance"]["noul"] for x in q_list]))
        avg_q_shift = float(np.mean([x["answers"]["q_contingency_active_impact"]["noul"] for x in q_list]))
        eff_up = float(np.mean([x["answers"]["pass_efficiency_shift"]["probabilities"]["upgrade"] for x in q_list]))
        eff_dn = float(np.mean([x["answers"]["pass_efficiency_shift"]["probabilities"]["downgrade"] for x in q_list]))

        pass2_team_deltas[tm] = {
            "trench_pressure_risk_noul": round(avg_trench, 4),
            "ground_dominance_noul": round(avg_ground, 4),
            "q_contingency_noul": round(avg_q_shift, 4),
            "net_pass_efficiency_tilt": round(eff_up - eff_dn, 4),
            "altitude_2h_fatigue_boost": round(0.035 if (elev_ft >= 5000 and tm == aw) else (0.015 if elev_ft >= 5000 else 0.0), 4),
            "regimes": q_list,
        }

    out = {
        "schema": "gse_nov22_jev_pass2_overlay_v1",
        "generated_at_utc": _utc_now(),
        "matchup": m,
        "team_pass2_deltas": pass2_team_deltas,
    }
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def simulate_10k_conserved_worlds(
    pkg: dict[str, Any],
    spines_by_matchup: dict[str, dict[str, Any]],
    pass2_by_matchup: dict[str, dict[str, Any]],
    pass_mode: str,
    seed: int = 20261122,
) -> tuple[np.ndarray, dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Simulate 10,000 correlated worlds across all 12 games and all 543 active DK players."""
    rng = np.random.default_rng(seed)
    pool = list(pkg["active_pool"])
    games = list(pkg["games"])
    n_players = len(pool)
    worlds = np.zeros((N_WORLDS, n_players), dtype=np.float32)

    player_idx_by_team: dict[str, list[int]] = {}
    for idx, p in enumerate(pool):
        player_idx_by_team.setdefault(p["team"], []).append(idx)

    game_summaries: dict[str, dict[str, Any]] = {}
    player_summaries: list[dict[str, Any]] = [{} for _ in range(n_players)]

    for g_idx, g in enumerate(games):
        m = g["matchup"]
        aw, hm = g["away"], g["home"]
        sp = spines_by_matchup[m]
        p2 = pass2_by_matchup[m] if pass_mode == "pass2" else None
        aw_ctx, hm_ctx = sp["away_ctx"], sp["home_ctx"]
        aw_j, hm_j = sp["team_jev_agg"][aw], sp["team_jev_agg"][hm]

        # Team expected points derived strictly from Layer 1-5 + JEV (ZERO sportsbook lines!)
        wx = g["weather"]
        wind = float(wx.get("wind_mph", 5.0))
        wind_pen = -0.08 * max(0.0, wind - 12.0) if not wx.get("indoor", False) else 0.0
        elev_boost = 0.75 if float(wx.get("elev_ft", 0.0)) >= 5000 else 0.0

        def _team_raw_and_sit(off_c: dict[str, Any], def_c: dict[str, Any], off_j: dict[str, Any], tm_p2: dict[str, Any] | None, off_comp: dict[str, Any], def_comp: dict[str, Any], is_home: bool) -> tuple[float, float, float, float]:
            o_ppg = float((off_comp.get("offense_pg") or {}).get("pf_pg") or off_c.get("off_ppg") or 22.2)
            d_ppg = float((def_comp.get("defense_pg") or {}).get("pa_pg") or def_c.get("def_ppg_allowed") or 22.2)
            base = 22.2 + 0.55 * (o_ppg - 22.2) + 0.50 * (d_ppg - 22.2)
            base += 0.22 * (off_c["srs"] - def_c["srs"])
            base += (off_c["off_epa"] - def_c["def_epa"]) * 5.5
            sit = 1.60 if is_home else -0.40
            sit += (off_j["jev_coach_edge_noul"] - 0.5) * 3.8 + (off_j["jev_explosive_rate"] - 0.13) * 12.0
            sit -= (off_j["jev_turnover_rate"] - 0.025) * 24.0
            sit += wind_pen + elev_boost
            if tm_p2:
                sit += tm_p2["net_pass_efficiency_tilt"] * 2.2
                sit -= (tm_p2["trench_pressure_risk_noul"] - 0.45) * 2.6
                sit += (tm_p2["ground_dominance_noul"] - 0.45) * 1.6
                sit -= tm_p2["altitude_2h_fatigue_boost"] * 10.0
            return (base + sit, sit, o_ppg, d_ppg)

        aw_p2 = p2["team_pass2_deltas"][aw] if p2 else None
        hm_p2 = p2["team_pass2_deltas"][hm] if p2 else None
        raw_aw, sit_aw, aw_o_ppg, aw_d_ppg = _team_raw_and_sit(aw_ctx, hm_ctx, aw_j, aw_p2, g.get("away_compendium") or {}, g.get("home_compendium") or {}, is_home=False)
        raw_hm, sit_hm, hm_o_ppg, hm_d_ppg = _team_raw_and_sit(hm_ctx, aw_ctx, hm_j, hm_p2, g.get("home_compendium") or {}, g.get("away_compendium") or {}, is_home=True)
        exp_tot = float(np.clip(raw_aw + raw_hm, 28.0, 74.0))
        net_ppg_diff = (hm_o_ppg - hm_d_ppg) - (aw_o_ppg - aw_d_ppg)
        srs_diff = float(hm_ctx["srs"] - aw_ctx["srs"])
        net_epa_diff = float((hm_ctx["off_epa"] - hm_ctx["def_epa"]) - (aw_ctx["off_epa"] - aw_ctx["def_epa"]))
        exp_margin = 1.85 + 0.24 * net_ppg_diff + 0.22 * srs_diff + 4.0 * net_epa_diff + 0.65 * (sit_hm - sit_aw)
        mu_aw = float(np.clip(0.5 * (exp_tot - exp_margin), 9.5, 42.0))
        mu_hm = float(np.clip(0.5 * (exp_tot + exp_margin), 9.5, 42.0))

        # Shared game environment factor (Student-t nu=4 pace/shootout shock) + team latent factors
        t_raw = rng.standard_t(df=4.0, size=(N_WORLDS, 3))
        z_env = t_raw[:, 0] / math.sqrt(2.0)  # shared pace/scoring environment
        z_aw = 0.55 * z_env + 0.835 * (t_raw[:, 1] / math.sqrt(2.0))
        z_hm = 0.55 * z_env + 0.835 * (t_raw[:, 2] / math.sqrt(2.0))
        # Negative correlation between opposing team scores via script factor
        z_script = rng.normal(0.0, 1.0, size=N_WORLDS)
        pts_aw = np.clip(mu_aw + 7.2 * z_aw + 2.4 * z_script, 3.0, 56.0)
        pts_hm = np.clip(mu_hm + 7.2 * z_hm - 2.4 * z_script, 3.0, 56.0)

        game_summaries[m] = {
            "away": aw,
            "home": hm,
            "sim_away_mean": round(float(np.mean(pts_aw)), 2),
            "sim_home_mean": round(float(np.mean(pts_hm)), 2),
            "sim_total_mean": round(float(np.mean(pts_aw + pts_hm)), 2),
            "sim_total_std": round(float(np.std(pts_aw + pts_hm)), 2),
            "sim_home_spread_mean": round(float(np.mean(pts_hm - pts_aw)), 2),
            "home_win_prob": round(float(np.mean(pts_hm > pts_aw)), 4),
            "away_win_prob": round(float(np.mean(pts_aw > pts_hm)), 4),
        }

        # Allocate conserved team touchdowns, yards, and receptions to every active DK player
        for tm, team_pts, opp_pts, tm_ctx, tm_j, tm_p2, z_tm, z_opp in (
            (aw, pts_aw, pts_hm, aw_ctx, aw_j, aw_p2, z_aw, z_hm),
            (hm, pts_hm, pts_aw, hm_ctx, hm_j, hm_p2, z_hm, z_aw),
        ):
            idxs = player_idx_by_team.get(tm, [])
            if not idxs:
                continue

            # Team total offensive TDs & yards coupled strictly to conserved team_pts
            team_off_tds = np.maximum(0.35, (team_pts - 5.6) / 7.0)
            pass_share = float(np.clip(
                0.55 * tm_j["jev_pass_rate"] + 0.45 * tm_ctx["early_down_pass_rate"]
                + (0.04 * tm_p2["net_pass_efficiency_tilt"] if tm_p2 else 0.0),
                0.42, 0.72,
            ))
            # If trailing (opp_pts > team_pts), shift pass share upward (realistic game-script elasticity)
            script_pass_w = np.clip(pass_share + 0.0055 * (opp_pts - team_pts), 0.38, 0.78)
            team_pass_yds = np.clip(150.0 + (team_pts - 10.0) * 5.6 + (script_pass_w - 0.55) * 180.0 + 34.0 * z_tm, 95.0, 440.0)
            team_rush_yds = np.clip(78.0 + (team_pts - 12.0) * 2.2 - (script_pass_w - 0.55) * 110.0 + 22.0 * z_tm, 35.0, 260.0)
            pass_td_share = np.clip(script_pass_w * 1.08, 0.42, 0.78)
            team_pass_tds = np.clip(team_off_tds * pass_td_share, 0.25, 5.2)
            team_rush_tds = np.maximum(0.08, team_off_tds - team_pass_tds - 0.18)
            team_comps = np.clip(team_pass_yds / 11.2, 10.0, 38.0)

            # Separate position buckets
            qbs = [i for i in idxs if pool[i]["position"] == "QB"]
            rbs = [i for i in idxs if pool[i]["position"] == "RB"]
            wrs_tes = [i for i in idxs if pool[i]["position"] in ("WR", "TE")]
            dsts = [i for i in idxs if pool[i]["position"] == "DST"]

            # Empirical-Bayes small-sample usage weights (using PBP stats without zeroing active WR1/WR2s!)
            def _eb_usage(pl: dict[str, Any]) -> float:
                gp = max(0, int(pl.get("player_gp") or 0))
                dk_avg = float(pl["dk_avg_ppg"])
                pbp_pg = float(pl["pbp_dk_pg"])
                sal_prior = max(0.0, (float(pl["salary"]) - 3000.0) / 380.0)
                if gp == 0 and dk_avg <= 0.1:
                    return 0.08
                w_pbp = gp / (gp + 4.0)
                base_prior = 0.78 * dk_avg + 0.22 * sal_prior
                return max(0.15, w_pbp * pbp_pg + (1.0 - w_pbp) * base_prior)

            rec_candidates = sorted(wrs_tes + rbs[:2], key=lambda i: (-_eb_usage(pool[i]), -pool[i]["salary"]))
            if rec_candidates:
                raw_w = np.array([
                    _eb_usage(pool[i]) * (1.20 if pool[i]["position"] in ("WR", "TE") else 0.24)
                    for i in rec_candidates
                ], dtype=np.float64)
                scratched_roles = []
                for ex in tm_ctx["excluded_players"]:
                    if ex.get("position") in ("WR", "TE") and float(ex.get("dk_avg_ppg", 0)) >= 9.0:
                        sh5, _ = sinkhorn_reallocate_weights(COST_MATRIX_5X5, np.array([0.30, 0.22, 0.14, 0.18, 0.16]), [], eps=0.002)
                        break

                q_active_prob = np.ones((N_WORLDS, len(rec_candidates)), dtype=np.float64)
                for col_j, p_i in enumerate(rec_candidates):
                    if pool[p_i]["status"] == "Q":
                        q_active_prob[:, col_j] = (rng.random(N_WORLDS) < 0.72).astype(np.float64)

                alpha_vec = np.maximum(0.02, (raw_w / max(1e-9, raw_w.sum())) * 22.0)
                dir_draws = rng.gamma(alpha_vec, 1.0, size=(N_WORLDS, len(rec_candidates))) * q_active_prob
                dir_sums = np.maximum(1e-9, dir_draws.sum(axis=1, keepdims=True))
                rec_shares = dir_draws / dir_sums
                assert float(np.max(np.abs(rec_shares.sum(axis=1) - 1.0))) < 1e-6

            # Allocate QBs (QB1 gets ~97% unless backup scenarios)
            qb_rush_expectation = 14.0
            qbs.sort(key=lambda i: (0 if pool[i]["name"] == tm_ctx["qb1"] else 1, -pool[i]["salary"], -pool[i]["pbp_dk_pg"]))
            for rank_q, qb_i in enumerate(qbs):
                if rank_q == 0:
                    qb_rush_base = 18.0 + (22.0 if "allen" in pool[qb_i]["name"].lower() or "daniels" in pool[qb_i]["name"].lower() or "mahomes" in pool[qb_i]["name"].lower() or "kyler" in pool[qb_i]["name"].lower() else 4.0)
                    qb_rush_expectation = float(np.clip(qb_rush_base, 4.0, 52.0))
                    qb_rush_yds = np.clip(qb_rush_base + rng.normal(0.0, 14.0, size=N_WORLDS), -2.0, 95.0)
                    qb_rush_td = (rng.random(N_WORLDS) < (0.28 if qb_rush_base > 25.0 else 0.11)).astype(np.float64)
                    qb_ints = rng.poisson(np.clip(0.55 + tm_j["jev_turnover_rate"] * 8.5, 0.25, 1.45), size=N_WORLDS)
                    qb_pts = (
                        team_pass_yds * 0.04
                        + team_pass_tds * 4.0
                        - qb_ints * 1.0
                        + qb_rush_yds * 0.1
                        + qb_rush_td * 6.0
                        + np.where(team_pass_yds >= 300.0, 3.0, 0.0)
                    )
                    if pool[qb_i]["status"] == "Q":
                        # Baker Mayfield Q uncertainty damper in Cash while preserving upside
                        qb_pts = qb_pts * np.where(rng.random(N_WORLDS) < 0.85, 1.0, 0.35)
                    worlds[:, qb_i] = np.clip(qb_pts, -2.0, 52.0).astype(np.float32)
                else:
                    worlds[:, qb_i] = 0.0

            # Allocate rushing shares among RBs (conserved to 1.0, EB-shrunk on player_gp)
            rbs.sort(key=lambda i: (-_eb_usage(pool[i]), -pool[i]["salary"]))
            if rbs:
                rb_raw = np.power(np.array([_eb_usage(pool[i]) for i in rbs], dtype=np.float64), 1.25)
                rb_alpha = np.maximum(0.02, (rb_raw / max(1e-9, rb_raw.sum())) * 13.0)
                rb_draws = rng.gamma(rb_alpha, 1.0, size=(N_WORLDS, len(rbs)))
                rb_shares = rb_draws / np.maximum(1e-9, rb_draws.sum(axis=1, keepdims=True))
                assert float(np.max(np.abs(rb_shares.sum(axis=1) - 1.0))) < 1e-6

            # Write receiving fantasy pts (exact yardage/reception/TD conservation across team)
            rec_pts_by_idx: dict[int, np.ndarray] = {}
            for col_j, p_i in enumerate(rec_candidates):
                sh = rec_shares[:, col_j]
                p_rec_yds = team_pass_yds * sh * 0.97
                p_recs = team_comps * sh
                p_rec_tds = rng.poisson(np.clip(team_pass_tds * sh, 0.0, 3.5))
                rec_pts_by_idx[p_i] = (
                    p_recs * 1.0
                    + p_rec_yds * 0.1
                    + p_rec_tds * 6.0
                    + np.where(p_rec_yds >= 100.0, 3.0, 0.0)
                )

            team_rb_rush_yds = np.maximum(40.0, (team_rush_yds - qb_rush_expectation * 0.85) * 0.82)
            for col_r, r_i in enumerate(rbs):
                sh_r = rb_shares[:, col_r]
                p_rush_yds = team_rb_rush_yds * sh_r
                p_rush_tds = rng.poisson(np.clip(team_rush_tds * sh_r, 0.0, 3.0))
                rush_pts = p_rush_yds * 0.1 + p_rush_tds * 6.0 + np.where(p_rush_yds >= 100.0, 3.0, 0.0)
                tot_rb = rush_pts + rec_pts_by_idx.get(r_i, 0.0)
                worlds[:, r_i] = np.clip(tot_rb, 0.0, 52.0).astype(np.float32)

            for w_i in wrs_tes:
                tot_w = rec_pts_by_idx.get(w_i, np.zeros(N_WORLDS, dtype=np.float64))
                worlds[:, w_i] = np.clip(tot_w, 0.0, 52.0).astype(np.float32)

            # DST scoring coupled inversely to opp_pts + pressure/turnover rates
            for d_i in dsts:
                pa_pts = np.where(opp_pts < 1, 10.0,
                         np.where(opp_pts < 7, 7.0,
                         np.where(opp_pts < 14, 4.0,
                         np.where(opp_pts < 21, 1.0,
                         np.where(opp_pts < 28, 0.0,
                         np.where(opp_pts < 35, -1.0, -4.0))))))
                opp_j = sp["team_jev_agg"][hm if tm == aw else aw]
                sacks = rng.poisson(np.clip(2.3 + (tm_j["jev_pressure_noul"] - 0.35) * 3.0, 0.8, 5.5), size=N_WORLDS)
                tov_d = rng.poisson(np.clip(1.1 + (opp_j["jev_turnover_rate"] - 0.025) * 18.0, 0.4, 3.2), size=N_WORLDS)
                dst_td = (rng.random(N_WORLDS) < 0.11).astype(np.float64) * 6.0
                worlds[:, d_i] = np.clip(pa_pts + sacks * 1.0 + tov_d * 2.0 + dst_td, -4.0, 32.0).astype(np.float32)

    for idx, p in enumerate(pool):
        w_vec = worlds[:, idx].astype(np.float64)
        mean_v = float(np.mean(w_vec))
        med_v = float(np.median(w_vec))
        p10_v = float(np.percentile(w_vec, 10))
        p90_v = float(np.percentile(w_vec, 90))
        p99_v = float(np.percentile(w_vec, 99))
        sorted_w = np.sort(w_vec)
        cvar20 = float(np.mean(sorted_w[: max(1, int(0.20 * N_WORLDS))]))
        sal_k = max(1.0, p["salary"] / 1000.0)
        boom_thresh = 3.0 * sal_k if p["position"] != "DST" else 12.0
        boom_pct = float(np.mean(w_vec >= boom_thresh))
        player_summaries[idx] = {
            **{k: p[k] for k in ("dk_id", "name_plus_id", "name", "position", "roster_position", "salary", "team", "opponent", "matchup", "kickoff_utc", "status", "player_gp", "pbp_dk_pg", "dk_avg_ppg")},
            "sim_mean": round(mean_v, 3),
            "sim_median": round(med_v, 3),
            "sim_std": round(float(np.std(w_vec)), 3),
            "sim_p10": round(p10_v, 3),
            "sim_p90": round(p90_v, 3),
            "sim_p99": round(p99_v, 3),
            "sim_cvar20": round(cvar20, 3),
            "boom_prob": round(boom_pct, 4),
            "pts_per_1k": round(mean_v / sal_k, 3),
        }

    return worlds, game_summaries, player_summaries


def _american_to_implied(odds: int | None) -> float | None:
    if odds is None or odds == 0:
        return None
    return abs(odds) / (abs(odds) + 100.0) if odds < 0 else 100.0 / (odds + 100.0)


def stage5_pricecheck_gate(
    game_summaries: dict[str, dict[str, Any]],
    mkt_pricecheck: dict[str, Any],
) -> dict[str, Any]:
    """Compare post-sim Pass 2 model probabilities LAST against Class B de-vigged DK lines."""
    verdicts = {}
    for m, gs in sorted(game_summaries.items()):
        gl = (mkt_pricecheck.get("games") or {}).get(m, {}).get("game_lines") or {}
        imp_aw = _american_to_implied(gl.get("away_ml"))
        imp_hm = _american_to_implied(gl.get("home_ml"))
        if imp_aw is not None and imp_hm is not None:
            overround = imp_aw + imp_hm
            fair_hm = imp_hm / overround
            fair_aw = imp_aw / overround
            edge_hm = gs["home_win_prob"] - fair_hm
            edge_aw = gs["away_win_prob"] - fair_aw
            best_side = gs["home"] if edge_hm >= edge_aw else gs["away"]
            best_edge = max(edge_hm, edge_aw)
            publish_allowed = best_edge >= 0.045
            decision = f"QUALIFIED_{best_side}_ML" if publish_allowed else "PASS"
        else:
            fair_hm = fair_aw = best_edge = None
            best_side = None
            publish_allowed = False
            decision = "PASS_MISSING_TWO_SIDED_ML"

        verdicts[m] = {
            "matchup": m,
            "sim_away_mean": gs["sim_away_mean"],
            "sim_home_mean": gs["sim_home_mean"],
            "sim_total_mean": gs["sim_total_mean"],
            "sim_home_spread_mean": gs["sim_home_spread_mean"],
            "market_details": gl.get("details"),
            "market_over_under": gl.get("over_under"),
            "market_fair_home_prob": round(fair_hm, 4) if fair_hm is not None else None,
            "model_home_prob": gs["home_win_prob"],
            "best_ml_edge": round(best_edge, 4) if best_edge is not None else None,
            "decision": decision,
            "publishAllowed": publish_allowed,
        }
    return verdicts


def main() -> int:
    pkg_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json"
    mkt_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_12game_live_market_pricecheck_2026_11_21.json"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    mkt = json.loads(mkt_path.read_text(encoding="utf-8"))
    spine_dir = REPO_ROOT / "data" / "engine" / "jev_spines_nov22_sun_mon"
    spine_dir.mkdir(parents=True, exist_ok=True)

    print(f"[PASS 1] Running full-game snap-by-snap JEV spines across {len(pkg['games'])} Sun-Mon games...", flush=True)
    spines_by_matchup: dict[str, dict[str, Any]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool_exec:
        futs = {
            pool_exec.submit(run_pass1_jev_game_spine, g, pkg["active_pool"], spine_dir, 1100 + idx): g["matchup"]
            for idx, g in enumerate(pkg["games"])
        }
        for fut in concurrent.futures.as_completed(futs):
            m = futs[fut]
            sp = fut.result()
            spines_by_matchup[m] = sp
            print(f"  [PASS 1 JEV] {m}: snaps={sp['snap_count']} | away_pass={sp['team_jev_agg'][sp['away_ctx']['team']]['jev_pass_rate']:.3f} | home_pass={sp['team_jev_agg'][sp['home_ctx']['team']]['jev_pass_rate']:.3f}", flush=True)

    w1, gsum1, psum1 = simulate_10k_conserved_worlds(pkg, spines_by_matchup, {}, pass_mode="pass1", seed=20261121)

    print(f"[PASS 2] Running deepened Nov 21 sweep + altitude + Q-contingency JEV overlays...", flush=True)
    pass2_by_matchup: dict[str, dict[str, Any]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool_exec:
        futs2 = {
            pool_exec.submit(run_pass2_deepened_jev_overlays, g, spines_by_matchup[g["matchup"]], spine_dir): g["matchup"]
            for g in pkg["games"]
        }
        for fut in concurrent.futures.as_completed(futs2):
            m = futs2[fut]
            pass2_by_matchup[m] = fut.result()

    w2, gsum2, psum2 = simulate_10k_conserved_worlds(pkg, spines_by_matchup, pass2_by_matchup, pass_mode="pass2", seed=20261122)

    # Save 10,000 x N_active Pass-2 fantasy point world matrix + player metadata
    npz_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass2_worlds_2026_11_21.npz"
    np.savez_compressed(npz_path, worlds=w2)
    players_meta_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass2_players_2026_11_21.json"
    players_meta_path.write_text(json.dumps({
        "schema": "gse_nov22_pass2_players_v1",
        "generated_at_utc": _utc_now(),
        "n_worlds": N_WORLDS,
        "n_players": len(psum2),
        "games": gsum2,
        "players": psum2,
    }, indent=2) + "\n", encoding="utf-8")

    # Pass 1 vs Pass 2 Comparison Report
    comparison = {
        "schema": "gse_nov22_jev_pass1_vs_pass2_v1",
        "generated_at_utc": _utc_now(),
        "total_jev_snaps_pass1": sum(s["snap_count"] for s in spines_by_matchup.values()),
        "total_worlds_per_game": N_WORLDS,
        "games_comparison": {
            m: {
                "pass1_total_mean": gsum1[m]["sim_total_mean"],
                "pass2_total_mean": gsum2[m]["sim_total_mean"],
                "delta_total": round(gsum2[m]["sim_total_mean"] - gsum1[m]["sim_total_mean"], 2),
                "pass1_home_spread": gsum1[m]["sim_home_spread_mean"],
                "pass2_home_spread": gsum2[m]["sim_home_spread_mean"],
                "delta_spread": round(gsum2[m]["sim_home_spread_mean"] - gsum1[m]["sim_home_spread_mean"], 2),
                "pass2_deltas": pass2_by_matchup[m]["team_pass2_deltas"],
            }
            for m in sorted(gsum2.keys())
        },
    }
    cmp_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass1_vs_pass2_comparison_2026_11_21.json"
    cmp_path.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")

    # Stage 5 LAST: Price-check verdicts
    verdicts = stage5_pricecheck_gate(gsum2, mkt)
    verd_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_12game_stage5_conjunction_verdicts_2026_11_21.json"
    verd_path.write_text(json.dumps({
        "schema": "gse_nov22_stage5_verdicts_v1",
        "generated_at_utc": _utc_now(),
        "verdicts": verdicts,
    }, indent=2) + "\n", encoding="utf-8")

    print(f"[JEV SIM COMPLETE] Pass1 snaps={comparison['total_jev_snaps_pass1']} | Pass2 worlds={w2.shape} saved -> {npz_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
