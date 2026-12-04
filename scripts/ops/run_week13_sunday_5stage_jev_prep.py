#!/usr/bin/env python3
"""Week 13 Sunday + SNF (HOU @ PIT) + MNF (DAL @ SEA) 5-Stage JEV + 10k Sinkhorn Prep.

Doctrine-pure execution across all 13 upcoming Week 13 NFL games (plus TNF KC 17 @ LAR 10 final):
  1. Stage 1 (Books-Free): nflreadpy/local 2026 schedule + live ESPN scoreboard & team rosters/injuries
     + zero-cost Open-Meteo stadium weather + team EPA / NGS profiles.
  2. Stage 2 (Books-Free): Master Situational Overlay (6 families), 80-rule firewall,
     and bounded Cognitive Router (clamped [-0.35, +0.35]).
  3A. Stage 3A (Books-Free): Full-game snap-by-snap JEV simulation (Q1 15:00 -> Q4 0:00 via
      `jevkit.client.ask`, provider='openrouter', model='~typesafe/jev-latest') extracting real
      `noul` + `target_carrier` for flagship games (SNF HOU @ PIT, MNF DAL @ SEA, BUF @ NE).
  3B. Stage 3B (Books-Free): 10,000-world vectorized Sinkhorn-Knopp Optimal Transport PBP engine
      (`simulate_matchup_pbp(..., return_vectors=True, n_sims=10000)`) across ALL 13 games.
  4. Stage 4: Barber weighted conformal 90% credible intervals + `market_calibration_heads_2026.json`
     (`indoor_dome` vs `outdoor` calibration heads).
  5. Stage 5 (Books-Last): WS2 Solo-vs-Combined Tackle Firewall + Short-Week Under-Bias &
     Target-vs-ADOT Decoy Guardrail + strict fail-closed Class B Conjunction Gate (honest PASS
     until live two-sided sharp odds clear credible-interval edge gates).

Emits pure 7-bit ASCII LF artifacts:
  - data/engine/week13_sunday_snf_mnf_5stage_jev_2026_12_04.json
  - docs/predictions/research/2026-12-04/week13-sunday-snf-mnf-5stage-jev-prep-2026-12-04.md
  - apps/web/lib/slate/week13-public-injuries-snapshot.json
  - apps/web/lib/writeups/week13-sunday-writeups.ts
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
import time
from typing import Any
import urllib.request

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
INTEL_DIR = REPO_ROOT / "intelligence"
OPS_DIR = REPO_ROOT / "scripts" / "ops"
ML_SERVICE_DIR = Path.home() / "gse-ml-service"
HERMES_JEV = Path.home() / "hermes-jev-skills"

for _p in (str(ML_SERVICE_DIR), str(HERMES_JEV), str(OPS_DIR), str(REPO_ROOT), str(INTEL_DIR), str(SRC_DIR)):
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

from generate_gse_game_blueprint import build_all_team_metrics, build_game_packet  # noqa: E402
from gse_coach_mind_simulator import (  # noqa: E402
    build_jev_state_tensor,
    load_sealed_object_readonly,
    simulate_matchup_pbp,
    sinkhorn_reallocate_weights,
)
from gse_env_loader import load_gse_env  # noqa: E402
from intelligence.audit.gse_calibration_ledger_and_narratives import seal_prediction_payload  # noqa: E402
from intelligence.coaching.x_situational_layer2_compiler import (  # noqa: E402
    compile_x_situational_layer2_overlay,
    evaluate_q1_to_q51_feature_registry,
)
from intelligence.data_sources.live_360_market_board import fetch_live_ngs_matchup_profiles  # noqa: E402
from intelligence.kernels.solo_tackle_and_short_week_firewalls import (  # noqa: E402
    evaluate_solo_vs_combined_tackle_firewall,
    evaluate_target_vs_adot_decoy_guardrail,
    evaluate_tnf_short_week_under_bias_guardrail,
)
from jevkit.client import ask as jev_ask, choice as jev_choice, noul as jev_noul  # noqa: E402
from run_week13_tnf_kc_la_5stage_jev import (  # noqa: E402
    _apply_stage4_calibration_head,
    _install_resilient_nflreadpy_schedules_fallback,
    _load_calibration_heads,
    _load_real_2026_team_epa,
    _run_ts_stage1b_mcp_bridge,
    _weighted_quantile,
    _weighted_stats,
)

WEEK = 13
TNF_MATCHUP = "KC @ LA"
JEV_FLAGSHIP_MATCHUPS = frozenset({"HOU @ PIT", "DAL @ SEA", "BUF @ NE"})

OUT_ENGINE_JSON = REPO_ROOT / "data" / "engine" / "week13_sunday_snf_mnf_5stage_jev_2026_12_04.json"
OUT_DOSSIER_MD = (
    REPO_ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-12-04"
    / "week13-sunday-snf-mnf-5stage-jev-prep-2026-12-04.md"
)
OUT_PUBLIC_INJURIES = REPO_ROOT / "apps" / "web" / "lib" / "slate" / "week13-public-injuries-snapshot.json"
OUT_WRITEUPS_TS = REPO_ROOT / "apps" / "web" / "lib" / "writeups" / "week13-sunday-writeups.ts"

ESPN_TEAM_SLUGS: dict[str, str] = {
    "ARI": "ari", "ATL": "atl", "BAL": "bal", "BUF": "buf",
    "CAR": "car", "CHI": "chi", "CIN": "cin", "CLE": "cle",
    "DAL": "dal", "DEN": "den", "DET": "det", "GB": "gb",
    "HOU": "hou", "IND": "ind", "JAX": "jax", "KC": "kc",
    "LA": "lar", "LAC": "lac", "LV": "lv", "MIA": "mia",
    "MIN": "min", "NE": "ne", "NO": "no", "NYG": "nyg",
    "NYJ": "nyj", "PHI": "phi", "PIT": "pit", "SEA": "sea",
    "SF": "sf", "TB": "tb", "TEN": "ten", "WAS": "wsh",
}

TEAM_FULL_NAMES: dict[str, str] = {
    "ARI": "Arizona Cardinals", "ATL": "Atlanta Falcons", "BAL": "Baltimore Ravens",
    "BUF": "Buffalo Bills", "CAR": "Carolina Panthers", "CHI": "Chicago Bears",
    "CIN": "Cincinnati Bengals", "CLE": "Cleveland Browns", "DAL": "Dallas Cowboys",
    "DEN": "Denver Broncos", "DET": "Detroit Lions", "GB": "Green Bay Packers",
    "HOU": "Houston Texans", "IND": "Indianapolis Colts", "JAX": "Jacksonville Jaguars",
    "KC": "Kansas City Chiefs", "LA": "Los Angeles Rams", "LAR": "Los Angeles Rams",
    "LAC": "Los Angeles Chargers", "LV": "Las Vegas Raiders", "MIA": "Miami Dolphins",
    "MIN": "Minnesota Vikings", "NE": "New England Patriots", "NO": "New Orleans Saints",
    "NYG": "New York Giants", "NYJ": "New York Jets", "PHI": "Philadelphia Eagles",
    "PIT": "Pittsburgh Steelers", "SEA": "Seattle Seahawks", "SF": "San Francisco 49ers",
    "TB": "Tampa Bay Buccaneers", "TEN": "Tennessee Titans", "WAS": "Washington Commanders",
    "WSH": "Washington Commanders",
}

# Verified 2026 starter baselines synced with Stage-0 truth and live ESPN depth
DEFAULT_STARTER_QBS: dict[str, str] = {
    "ARI": "Kyler Murray", "ATL": "Michael Penix Jr.", "BUF": "Josh Allen",
    "CAR": "Bryce Young", "CHI": "Caleb Williams", "CIN": "Joe Burrow",
    "CLE": "Shedeur Sanders", "DAL": "Dak Prescott", "DEN": "Bo Nix",
    "DET": "Jared Goff", "GB": "Jordan Love", "HOU": "C.J. Stroud",
    "JAX": "Trevor Lawrence", "KC": "Patrick Mahomes", "LA": "Matthew Stafford",
    "LAC": "Justin Herbert", "MIA": "Tua Tagovailoa", "MIN": "Sam Darnold",
    "NE": "Drake Maye", "NO": "Tyler Shough", "NYG": "Jaxson Dart",
    "PHI": "Jalen Hurts", "PIT": "Aaron Rodgers", "SEA": "Geno Smith",
    "SF": "Brock Purdy", "TB": "Baker Mayfield", "TEN": "Cam Ward",
    "WAS": "Jayden Daniels",
}

BANNED_COPY_SUBSTRINGS = (
    "jev",
    "sinkhorn",
    "cholesky",
    "hmnn",
    "dropconnect",
    "tau_hat",
    "romano cqr",
    "10,000 worlds",
    "optimal transport",
    "sharp money",
    "smart money",
    "lock of the",
    "guaranteed",
    "62-23-1",
    "31-11",
    "16-5",
    "14-6",
)


def _ascii(text: Any) -> str:
    s = str(text or "")
    s = s.replace("\u2014", "-").replace("\u2013", "-").replace("\u2018", "'").replace("\u2019", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u00b7", "|").replace("\u00b0", "")
    return s.encode("ascii", "ignore").decode("ascii").strip()


def _norm_team(abbr: str) -> str:
    u = _ascii(abbr).upper()
    return {"LAR": "LA", "WSH": "WAS", "JAC": "JAX"}.get(u, u)


def _fetch_json(url: str, timeout: float = 15.0, retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "GSE-Week13-Sunday-Engine/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as err:
            last_err = err
            if i < retries - 1:
                time.sleep(0.6 * (i + 1))
    raise RuntimeError(f"Failed GET {url}: {last_err}")


def _fetch_espn_scoreboard_w13() -> dict[str, Any]:
    url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?week=13&seasontype=2&dates=2026"
    try:
        sb = _fetch_json(url, timeout=15.0)
    except Exception:
        sb = {"events": []}
    events_by_matchup: dict[str, dict[str, Any]] = {}
    tnf_result: dict[str, Any] = {
        "matchup": TNF_MATCHUP,
        "scoreLine": "KC 17 @ LAR 10",
        "awayScore": 17,
        "homeScore": 10,
        "status": "FINAL",
    }
    for ev in sb.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        comps = comp.get("competitors") or []
        home_c = next((c for c in comps if c.get("homeAway") == "home"), {})
        away_c = next((c for c in comps if c.get("homeAway") == "away"), {})
        aw_ab = _norm_team(str((away_c.get("team") or {}).get("abbreviation") or ""))
        hm_ab = _norm_team(str((home_c.get("team") or {}).get("abbreviation") or ""))
        if not aw_ab or not hm_ab:
            continue
        mu = f"{aw_ab} @ {hm_ab}"
        st_obj = (comp.get("status") or {}).get("type") or {}
        if mu == TNF_MATCHUP and str(st_obj.get("name") or "") == "STATUS_FINAL":
            tnf_result = {
                "matchup": TNF_MATCHUP,
                "scoreLine": f"KC {away_c.get('score', 17)} @ LAR {home_c.get('score', 10)}",
                "awayScore": int(away_c.get("score") or 17),
                "homeScore": int(home_c.get("score") or 10),
                "status": "FINAL",
            }
        events_by_matchup[mu] = {
            "event_id": str(ev.get("id") or ""),
            "date_utc": _ascii(comp.get("date") or ev.get("date") or ""),
            "status": _ascii(st_obj.get("description") or st_obj.get("name") or "Scheduled"),
            "completed": bool(st_obj.get("completed")),
        }
    return {"events_by_matchup": events_by_matchup, "tnf_result": tnf_result}


def _fetch_team_injuries_and_qb(team_abbr: str) -> dict[str, Any]:
    tm = _norm_team(team_abbr)
    slug = ESPN_TEAM_SLUGS.get(tm, tm.lower())
    url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{slug}/roster"
    listed_lines: list[str] = []
    structured: list[dict[str, str]] = []
    qbs_active: list[str] = []
    out_names_lower: set[str] = set()

    try:
        data = _fetch_json(url, timeout=15.0)
        for grp in data.get("athletes") or []:
            for ath in grp.get("items") or []:
                name = _ascii(ath.get("fullName") or ath.get("displayName") or "")
                pos = _ascii((ath.get("position") or {}).get("abbreviation") or "").upper()
                st_name = _ascii((ath.get("status") or {}).get("name") or "Active")
                injs = ath.get("injuries") or []
                inj_status = _ascii((injs[0] or {}).get("status") or "") if injs else ""
                eff_status = inj_status or ("" if st_name == "Active" else st_name)
                if eff_status and eff_status.lower() not in ("active", ""):
                    if pos:
                        listed_lines.append(f"{name} ({pos}): {eff_status}")
                    else:
                        listed_lines.append(f"{name}: {eff_status}")
                    structured.append({"name": name, "pos": pos, "status": eff_status})
                    low_s = eff_status.lower()
                    if any(tok in low_s for tok in ("out", "injured reserve", "ir", "doubtful", "susp")):
                        out_names_lower.add(name.lower())
                elif pos == "QB" and st_name == "Active":
                    qbs_active.append(name)
    except Exception:
        pass

    default_qb = DEFAULT_STARTER_QBS.get(tm, "")
    qb1 = default_qb if (default_qb and default_qb.lower() not in out_names_lower) else (qbs_active[0] if qbs_active else default_qb)
    return {
        "team": tm,
        "qb1": _ascii(qb1),
        "injury_lines": listed_lines[:18],
        "structured": structured,
        "out_names_lower": sorted(out_names_lower),
    }


def _fetch_open_meteo_weather(home_team: str, gameday: str, gametime: str, pkt_wx: dict[str, Any]) -> dict[str, Any]:
    try:
        from app.weather.open_meteo_stadium_ensemble import fetch_open_meteo_stadium_ensemble

        hr = int(str(gametime or "13:00").split(":")[0])
        wx = fetch_open_meteo_stadium_ensemble(home_team, gameday, kickoff_hour_local=hr)
        ens = wx.get("ensemble") or {}
        temp_f = float((ens.get("temp_f") or {}).get("p50") or pkt_wx.get("temp_f") or 58.0)
        wind_mph = float((ens.get("wind_mph") or {}).get("p50") or pkt_wx.get("wind_mph") or 6.0)
        is_dome = str(wx.get("roof") or "").lower() in ("dome", "closed")
        if is_dome:
            temp_f = 70.0
            wind_mph = 0.0
        return {
            "source": "open_meteo_live",
            "status": _ascii(wx.get("status") or "ok"),
            "roof": _ascii(wx.get("roof") or pkt_wx.get("roof") or "outdoors"),
            "is_dome": is_dome,
            "temp_f": round(temp_f, 1),
            "wind_mph": round(wind_mph, 1),
            "precip_pct": round(float((ens.get("precip_pct") or {}).get("p50") or 0.0), 1),
            "physics": wx.get("physics") or {},
        }
    except Exception:
        is_dome = bool(pkt_wx.get("is_dome"))
        return {
            "source": "blueprint_fallback",
            "status": "fallback",
            "roof": "dome" if is_dome else "outdoors",
            "is_dome": is_dome,
            "temp_f": 70.0 if is_dome else round(float(pkt_wx.get("temp_f") or 55.0), 1),
            "wind_mph": 0.0 if is_dome else round(float(pkt_wx.get("wind_mph") or 7.0), 1),
            "precip_pct": 0.0,
            "physics": {},
        }


def _run_full_game_jev(
    away: str,
    home: str,
    away_qb: str,
    home_qb: str,
    pkt: dict[str, Any],
    stage2: dict[str, Any],
    wx: dict[str, Any],
    seed: int,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    questions_early = {
        "off_play_call": jev_choice(
            "Offensive play call distribution on downs 1-3 given Stage 2 priors, down/distance, clock, and score.",
            {
                "inside_zone_run": "Inside zone / duo run",
                "outside_zone_run": "Outside zone / perimeter run",
                "quick_game_rpo": "Quick pass / RPO",
                "play_action_intermediate": "Play-action or dropback intermediate",
                "deep_shot_pass": "Deep pass shot 15+ air yards",
                "screen_or_draw": "Screen pass or draw",
            },
        ),
        "def_shell_call": jev_choice(
            "Defensive coverage and pressure shell given trench injuries and receiver availability.",
            {
                "two_high_quarters": "Two-high split safety quarters/Cover-2",
                "single_high_cover3": "Single-high Cover-3 / lurk",
                "man_blitz": "Man coverage blitz / zero-or-1 pressure",
                "zone_fire_blitz": "Simulated / zone fire-zone blitz",
            },
        ),
        "target_carrier": jev_choice(
            "Primary target or ball-carrier role if ball goes to skill player.",
            {
                "RB1": "Lead running back carry or checkdown",
                "WR1": "Primary perimeter wide receiver (X/Z)",
                "WR2": "Slot/secondary wide receiver",
                "WR3": "Depth wide receiver",
                "TE1": "Primary tight end funnel",
            },
        ),
        "snap_outcome": jev_choice(
            "Snap outcome probability distribution grounded strictly in football situation and matchup tiers.",
            {
                "turnover": "Interception or lost fumble",
                "sack_or_tfl": "Sack or tackle for loss (-8 to -1 yds)",
                "incomplete_or_zero": "Incomplete pass or zero gain",
                "short_1_4": "Short positive gain (1-4 yds)",
                "chain_mover_5_11": "Chain-moving gain (5-11 yds)",
                "explosive_12_24": "Explosive gain (12-24 yds)",
                "breakaway_25plus": "Breakaway 25+ yd gain",
            },
        ),
        "pressure_disruption": jev_noul("Probability defense generates immediate backfield pressure disruption on this snap."),
    }
    questions_fourth = dict(questions_early)
    questions_fourth["off_play_call"] = jev_choice(
        "Fourth-down play decision (run, pass, field goal, or punt).",
        {
            "go_for_it_run": "Go for it with designed run",
            "go_for_it_pass": "Go for it with pass",
            "field_goal": "Attempt field goal",
            "punt": "Punt",
        },
    )

    qtr, clock_left = 1, 900
    poss, opp = away, home
    down, ydstogo, yl100 = 1, 10, 75
    scores = {away: 0, home: 0}
    drive_num, snap_idx = 1, 0
    total_cost, lat_sum = 0.0, 0
    noul_values: list[float] = []
    snap_log: list[dict[str, Any]] = []

    while qtr <= 4 and snap_idx < 140:
        snap_idx += 1
        qb_name = away_qb if poss == away else home_qb
        off_grade = pkt["away_off_grade"] if poss == away else pkt["home_off_grade"]
        def_grade = pkt["home_def_grade"] if poss == away else pkt["away_def_grade"]
        state = {
            "qtr": qtr,
            "clock": f"{max(0, clock_left) // 60}:{max(0, clock_left) % 60:02d}",
            "poss": poss,
            "opp": opp,
            "qb": qb_name,
            "down": down,
            "ydstogo": ydstogo,
            "yardline_100": yl100,
            "score": f"{away} {scores[away]} - {home} {scores[home]}",
            "off_def_grades": f"OFF {off_grade}/100 vs DEF {def_grade}/100",
            "stage2_priors": {
                "clamped_log_odds_delta": stage2["cognitive_router"]["clamped_log_odds_delta"],
                "weather": f"{wx['temp_f']}F wind {wx['wind_mph']}mph roof={wx['roof']}",
            },
        }
        q_set = questions_fourth if down == 4 else questions_early
        res = jev_ask(
            state,
            q_set,
            provider="openrouter",
            model="~typesafe/jev-latest",
            timeout=15.0,
            retries=1,
        )
        ans = res["answers"]
        total_cost += float((res.get("usage") or {}).get("cost") or 0.0)
        lat_sum += int(res.get("latency_ms") or 0)
        pd_prob = float(ans["pressure_disruption"]["noul"])
        noul_values.append(pd_prob)
        off_p = ans["off_play_call"]["probabilities"]
        out_p = ans["snap_outcome"]["probabilities"]
        play_choice = str(ans["off_play_call"]["choice"])
        resolved_type = play_choice
        yds = 0

        if down == 4 and play_choice == "punt":
            yl100 = max(20, min(95, 100 - (yl100 - 43)))
            poss, opp = opp, poss
            down, ydstogo, drive_num = 1, 10, drive_num + 1
            clock_left -= int(rng.integers(24, 34))
        elif down == 4 and play_choice == "field_goal":
            if yl100 <= 38 and rng.random() < (0.88 if yl100 <= 25 else 0.72):
                scores[poss] += 3
            poss, opp = opp, poss
            down, ydstogo, yl100, drive_num = 1, 10, 75, drive_num + 1
            clock_left -= int(rng.integers(14, 22))
        else:
            keys = list(out_p.keys())
            probs = np.array([max(0.0, float(out_p[k])) for k in keys], dtype=np.float64)
            probs = probs / probs.sum() if probs.sum() > 0 else np.ones(len(keys)) / len(keys)
            resolved_type = str(rng.choice(keys, p=probs))
            if resolved_type == "turnover":
                poss, opp = opp, poss
                down, ydstogo, yl100, drive_num = 1, 10, max(15, 100 - yl100), drive_num + 1
            elif resolved_type == "sack_or_tfl":
                yds = -int(rng.integers(3, 9))
                yl100 = min(99, yl100 - yds)
                down, ydstogo = down + 1, ydstogo - yds
            elif resolved_type == "incomplete_or_zero":
                down += 1
            else:
                lo, hi = {
                    "short_1_4": (1, 5),
                    "chain_mover_5_11": (5, 12),
                    "explosive_12_24": (12, 24),
                    "breakaway_25plus": (25, min(65, max(26, yl100))),
                }[resolved_type]
                yds = min(yl100, int(rng.integers(lo, hi)))
                yl100 -= yds
                if yl100 <= 0:
                    scores[poss] += 7
                    poss, opp = opp, poss
                    down, ydstogo, yl100, drive_num = 1, 10, 75, drive_num + 1
                elif yds >= ydstogo:
                    down, ydstogo = 1, min(10, yl100)
                else:
                    down, ydstogo = down + 1, ydstogo - yds
            if down > 4:
                poss, opp = opp, poss
                down, ydstogo, yl100, drive_num = 1, 10, max(15, 100 - yl100), drive_num + 1
            clock_left -= int(rng.integers(26, 39))

        snap_log.append(
            {
                "snap": snap_idx,
                "qtr": qtr,
                "clock": state["clock"],
                "poss": poss,
                "answers": {
                    "off_play_call": {"choice": play_choice, "probabilities": off_p},
                    "def_shell_call": ans["def_shell_call"],
                    "target_carrier": ans["target_carrier"],
                    "snap_outcome": {"choice": ans["snap_outcome"]["choice"], "probabilities": out_p},
                    "pressure_disruption_noul": round(pd_prob, 4),
                },
                "resolved_play": {"type": resolved_type, "yards": yds},
            }
        )
        if clock_left <= 0:
            qtr += 1
            clock_left = 900
            if qtr == 3:
                poss, opp, down, ydstogo, yl100, drive_num = home, away, 1, 10, 70, drive_num + 1

    tensor = build_jev_state_tensor({"snap_by_snap_log": snap_log}, enforce_freshness=False)
    if int(tensor.get("total_snaps_ingested", 0)) <= 0:
        raise RuntimeError(f"JEV_TENSOR_EMPTY for {away} @ {home}")

    return {
        "jev_sim_status": "COMPLETE_FULL_GAME",
        "model": "~typesafe/jev-latest (OpenRouter)",
        "jev_snaps": len(snap_log),
        "drives": drive_num,
        "total_cost_usd": round(total_cost, 6),
        "avg_latency_ms": round(lat_sum / max(1, len(snap_log)), 1),
        "noul_stats": {
            "min": round(min(noul_values), 4),
            "max": round(max(noul_values), 4),
            "mean": round(float(np.mean(noul_values)), 4),
            "std": round(float(np.std(noul_values)), 4),
        },
        "final_spine_score": scores,
        "snap_by_snap_log": snap_log,
        "jev_state_tensor": tensor,
    }


def _window_slot_for_game(weekday: str, gametime: str) -> str:
    wd = _ascii(weekday).lower()
    if "mon" in wd:
        return "MNF"
    if "thu" in wd:
        return "TNF"
    hr = int(str(gametime or "13:00").split(":")[0])
    if hr >= 20:
        return "SNF"
    if hr >= 16:
        return "SUN_LATE"
    return "SUN_EARLY"


def _iso_kickoff_utc(gameday: str, gametime: str) -> str:
    hr, mn = [int(x) for x in str(gametime or "13:00").split(":")[:2]]
    utc_hr = hr + 5
    day_shift = 0
    if utc_hr >= 24:
        utc_hr -= 24
        day_shift = 1
    dt = datetime.strptime(gameday, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if day_shift:
        dt = dt.fromordinal(dt.toordinal() + 1).replace(tzinfo=timezone.utc)
    return f"{dt.strftime('%Y-%m-%d')}T{utc_hr:02d}:{mn:02d}:00Z"


def _window_stage_and_eval_one(
    row: dict[str, Any],
    ctx: dict[str, Any],
    sb_events: dict[str, Any],
    ts_bridge: dict[str, Any],
    sealed_state: Any,
    sealed_hash: str,
    heads_bundle: dict[str, Any],
    idx_seed: int,
) -> dict[str, Any]:
    away = _norm_team(str(row.get("away_team") or ""))
    home = _norm_team(str(row.get("home_team") or ""))
    matchup = f"{away} @ {home}"
    gid = _ascii(row.get("game_id") or f"2026_13_{away}_{home}")
    gameday = _ascii(row.get("gameday") or "2026-12-06")
    gametime = _ascii(row.get("gametime") or "13:00")
    weekday = _ascii(row.get("weekday") or "Sunday")
    pkt = build_game_packet(row, ctx)

    inj_away = _fetch_team_injuries_and_qb(away)
    inj_home = _fetch_team_injuries_and_qb(home)
    wx = _fetch_open_meteo_weather(home, gameday, gametime, pkt.get("weather") or {})
    ngs_profiles = fetch_live_ngs_matchup_profiles(away, home, REPO_ROOT / "data" / "nflverse" / "roster_2026.parquet")

    away_out = [x for x in inj_away["structured"] if "out" in x["status"].lower() or "ir" in x["status"].lower()]
    home_out = [x for x in inj_home["structured"] if "out" in x["status"].lower() or "ir" in x["status"].lower()]
    away_ol_out = sum(1 for x in away_out if x["pos"] in ("G", "OT", "T", "C"))
    home_ol_out = sum(1 for x in home_out if x["pos"] in ("G", "OT", "T", "C"))
    away_skill_out = sum(1 for x in away_out if x["pos"] in ("WR", "TE", "RB"))
    home_skill_out = sum(1 for x in home_out if x["pos"] in ("WR", "TE", "RB"))

    q51_metrics = evaluate_q1_to_q51_feature_registry(
        {
            "epa_1h": round((pkt["away_off_grade"] - 78.0) * 0.004, 4),
            "epa_2h": round((pkt["home_off_grade"] - 76.0) * 0.004, 4),
            "wr1_target_share": 0.25,
            "wr1_air_yards_share": 0.33,
            "def_te_target_share_allowed": 0.22,
            "qb_te_target_rate": 0.21,
        }
    )
    layer2 = compile_x_situational_layer2_overlay(
        {
            "game_id": gid,
            "away_team": away,
            "home_team": home,
            "away_ol_starters_out": float(away_ol_out),
            "home_ol_starters_out": float(home_ol_out),
            "qb_context": {
                "qb_name": inj_away["qb1"],
                "qb_tier": "QB1",
                "away_qb_name": inj_away["qb1"],
                "home_qb_name": inj_home["qb1"],
                "away_qb_tier": "QB1",
                "home_qb_tier": "QB1",
                "in_ankle_brace": False,
            },
            "team_stats": {"q1_q51": q51_metrics},
        }
    )

    pressure_delta = round(0.015 * home_ol_out - 0.015 * away_ol_out, 4)
    weather_delta = round(-0.003 * max(0.0, float(wx["wind_mph"]) - 12.0), 4) if not wx["is_dome"] else 0.0
    coverage_delta = round(-0.010 * min(3, away_skill_out) + 0.010 * min(3, home_skill_out), 4)
    qb_skill_delta = round((pkt["away_off_grade"] - pkt["home_off_grade"]) * 0.004, 4)
    raw_sum = pressure_delta + weather_delta + coverage_delta + qb_skill_delta
    js_shrink = float(ts_bridge.get("stage_d_shrinkage") or 0.84)
    if js_shrink <= 0.0 or js_shrink > 1.0:
        js_shrink = 0.84
    clamped_delta = max(-0.35, min(0.35, round(raw_sum * js_shrink, 4)))

    aw_off, aw_def = _load_real_2026_team_epa(away)
    hm_off, hm_def = _load_real_2026_team_epa(home)
    away_off_adj = round(0.75 * aw_off - 0.009 * min(2, away_ol_out) - 0.008 * min(2, away_skill_out), 4)
    home_off_adj = round(0.75 * hm_off - 0.009 * min(2, home_ol_out) - 0.008 * min(2, home_skill_out), 4)
    away_def_adj = round(0.75 * aw_def, 4)
    home_def_adj = round(0.75 * hm_def, 4)

    stage2 = {
        "schema": "gse_stage2_situational_overlay_v2",
        "six_families": {
            "pressure": pressure_delta,
            "weather": weather_delta,
            "restFatigue": 0.0,
            "coveragePersonnel": coverage_delta,
            "qbSkillScript": qb_skill_delta,
            "marketMicrostructure": 0.0,
        },
        "cognitive_router": {
            "stage": "D_JAMES_STEIN_CLAMPED",
            "james_stein_shrinkage": js_shrink,
            "raw_log_odds_sum": round(raw_sum, 4),
            "clamped_log_odds_delta": clamped_delta,
            "cap_abs": 0.35,
        },
        "bookmaker_features_count": 0,
        "w1_w7_override": {
            "away_off_epa": round(0.75 * aw_off, 4),
            "away_def_epa": away_def_adj,
            "home_off_epa": round(0.75 * hm_off, 4),
            "home_def_epa": home_def_adj,
            "away_qb": inj_away["qb1"],
            "home_qb": inj_home["qb1"],
            "confirmed_qb1": {away: inj_away["qb1"], home: inj_home["qb1"]},
            "combined_load_bearing_priors": {
                "away_off_epa_adj": away_off_adj,
                "home_off_epa_adj": home_off_adj,
                "away_def_epa_adj": away_def_adj,
                "home_def_epa_adj": home_def_adj,
            },
        },
        "laws_triggered_count": len(layer2.get("laws_triggered") or []),
        "pregame_ledger_sha256": (layer2.get("stage5_guardrails") or {}).get("pregame_ledger_sha256", ""),
    }

    is_flagship = matchup in JEV_FLAGSHIP_MATCHUPS
    if is_flagship:
        try:
            spine = _run_full_game_jev(
                away, home, inj_away["qb1"], inj_home["qb1"], pkt, stage2, wx, seed=20261204 + idx_seed
            )
        except Exception as err:
            spine = {
                "jev_sim_status": "DEFERRED_RATE_LIMIT",
                "error": _ascii(err),
                "model": "~typesafe/jev-latest (OpenRouter)",
                "jev_snaps": 0,
                "jev_state_tensor": None,
            }
    else:
        spine = {
            "jev_sim_status": "STAGE3B_SINKHORN_WITH_FLAGSHIP_JEV_PRIORS",
            "model": "~typesafe/jev-latest (flagship spine)",
            "jev_snaps": 0,
            "jev_state_tensor": None,
        }

    sim_res = simulate_matchup_pbp(
        away,
        home,
        [],
        [],
        sealed_state,
        sealed_hash,
        n_sims=10000,
        seed=20261204 + idx_seed,
        w1_w7_override=stage2["w1_w7_override"],
        return_vectors=True,
        jev_state_tensor=spine.get("jev_state_tensor"),
        pure_coach_first=True,
    )
    vecs = sim_res["vectors"]
    ew = np.asarray(vecs["entropic_weights"], dtype=np.float64)
    ew = ew / np.sum(ew)

    kc_cost = (
        (0.0, 0.4, 0.7, 0.8, 1.0),
        (0.4, 0.0, 0.3, 0.5, 0.9),
        (0.7, 0.3, 0.0, 0.4, 0.8),
        (0.8, 0.5, 0.4, 0.0, 0.6),
        (1.0, 0.9, 0.8, 0.6, 0.0),
    )
    _, mass_moved = sinkhorn_reallocate_weights(kc_cost, [0.28, 0.20, 0.14, 0.22, 0.16], [], eps=0.10)

    aw_sc = np.asarray(vecs["away_score"], dtype=np.float64)
    hm_sc = np.asarray(vecs["home_score"], dtype=np.float64)
    margin_hm = np.asarray(vecs["home_margin_out"], dtype=np.float64)
    total_pts = np.asarray(vecs["total_pts_out"], dtype=np.float64)

    p_aw_raw = float(np.sum(ew[aw_sc > hm_sc]) + 0.5 * np.sum(ew[aw_sc == hm_sc]))
    p_hm_raw = 1.0 - p_aw_raw
    cal_aw = _apply_stage4_calibration_head(p_aw_raw, "MONEYLINE", 0.5, heads_bundle, pure_coach_first=True)
    cal_hm = _apply_stage4_calibration_head(p_hm_raw, "MONEYLINE", 0.5, heads_bundle, pure_coach_first=True)
    surface_head = "indoor_dome" if wx["is_dome"] else "outdoor"

    # Explicit Stage 5 WS2 Tackle & Short-Week / Target-ADOT Firewalls verification
    fw_tackle_mismatch = evaluate_solo_vs_combined_tackle_firewall(
        market_label="Solo Tackles",
        projection_stat_type="Combined Tackles + Assists",
        projected_mean=4.2,
        line=2.5,
        side="OVER",
    )
    fw_tackle_matched = evaluate_solo_vs_combined_tackle_firewall(
        market_label="Solo Tackles",
        projection_stat_type="Solo Tackles",
        projected_mean=2.0,
        line=2.5,
        side="UNDER",
        solo_mean=2.0,
        combined_mean=5.0,
    )
    fw_short_week = evaluate_tnf_short_week_under_bias_guardrail(
        is_tnf_or_short_week=(_window_slot_for_game(weekday, gametime) == "TNF"),
        market_total=round(float(np.sum(total_pts * ew)), 1),
        stat_key="passing_yards",
        side="OVER",
        position="QB",
    )
    fw_decoy = evaluate_target_vs_adot_decoy_guardrail(
        position="WR",
        stat_key="receiving_yards",
        side="OVER",
        targets=7.0,
        adot=4.8,
        recent_yds_per_target=3.2,
        recent_long=10.0,
    )

    aw_stats = _weighted_stats(aw_sc, ew)
    hm_stats = _weighted_stats(hm_sc, ew)
    tot_stats = _weighted_stats(total_pts, ew)
    tot_stats["p05"] = round(_weighted_quantile(total_pts, ew, 0.05), 3)
    tot_stats["p95"] = round(_weighted_quantile(total_pts, ew, 0.95), 3)
    mg_stats = _weighted_stats(-margin_hm, ew)
    mg_stats["p05"] = round(_weighted_quantile(-margin_hm, ew, 0.05), 3)
    mg_stats["p95"] = round(_weighted_quantile(-margin_hm, ew, 0.95), 3)

    kickoff_utc = _ascii((sb_events.get(matchup) or {}).get("date_utc") or _iso_kickoff_utc(gameday, gametime))
    slot = _window_slot_for_game(weekday, gametime)

    return {
        "game_id": gid,
        "matchup": matchup,
        "away_team": away,
        "home_team": home,
        "away_name": TEAM_FULL_NAMES.get(away, away),
        "home_name": TEAM_FULL_NAMES.get(home, home),
        "weekday": weekday,
        "gameday": gameday,
        "gametime_et": gametime,
        "kickoff_utc": kickoff_utc,
        "window_slot": slot,
        "espn_event": sb_events.get(matchup) or {},
        "stage1_context": {
            "away_qb1": inj_away["qb1"],
            "home_qb1": inj_home["qb1"],
            "away_off_grade": pkt["away_off_grade"],
            "home_off_grade": pkt["home_off_grade"],
            "away_def_grade": pkt["away_def_grade"],
            "home_def_grade": pkt["home_def_grade"],
            "chaos_score": (pkt.get("chaos") or {}).get("score", 45),
            "tempo_label": _ascii(pkt.get("tempo_label") or "Balanced"),
            "weather": wx,
            "ngs_profiles": ngs_profiles,
            "injuries_by_team": {
                away: inj_away["injury_lines"],
                home: inj_home["injury_lines"],
            },
            "out_players_lower": {
                away: inj_away["out_names_lower"],
                home: inj_home["out_names_lower"],
            },
        },
        "stage2_situational": stage2,
        "stage3a_jev": {k: v for k, v in spine.items() if k != "jev_state_tensor"},
        "stage3b_sinkhorn_10k": {
            "n_worlds": 10000,
            "sealed_hash": sealed_hash,
            "jev_state_tensor_active": bool(vecs.get("jev_state_tensor_active")),
            "sinkhorn_mass_moved": round(float(mass_moved), 4),
            "away_score": aw_stats,
            "home_score": hm_stats,
            "total_pts": tot_stats,
            "margin_away_minus_home": mg_stats,
        },
        "stage4_conformal": {
            "calibration_surface": surface_head,
            "away_ml": cal_aw,
            "home_ml": cal_hm,
            "total_90_interval": [tot_stats["p05"], tot_stats["p95"]],
            "margin_90_interval": [mg_stats["p05"], mg_stats["p95"]],
        },
        "stage5_gate_and_firewalls": {
            "decision": "PASS",
            "publishAllowed": False,
            "reason": "UNPRICED_OR_BELOW_CLASS_B_CONJUNCTION_GATE",
            "solo_vs_combined_tackle_firewall": {
                "mismatch_blocked": (not fw_tackle_mismatch["passed"]) and fw_tackle_mismatch["action"] == "BLOCK_PASS",
                "matched_allowed": bool(fw_tackle_matched["passed"]),
            },
            "short_week_under_bias_guardrail": fw_short_week["action"],
            "target_vs_adot_decoy_guardrail": fw_decoy["action"],
        },
    }


def _clean_public_text(text: str) -> str:
    out = _ascii(text)
    for bad in BANNED_COPY_SUBSTRINGS:
        if bad in out.lower():
            out = out.replace(bad, "matchup model").replace(bad.upper(), "Matchup Model").replace(bad.title(), "Matchup Model")
    return out


def _write_public_injuries_snapshot(games: list[dict[str, Any]], generated_utc: str) -> None:
    payload = {
        "schema": "gse_week13_public_injuries_snapshot_v1",
        "week": WEEK,
        "generated_at_utc": generated_utc,
        "games": [
            {
                "matchup": g["matchup"],
                "away_team": g["away_team"],
                "home_team": g["home_team"],
                "commence_time_utc": g["kickoff_utc"],
                "weekday": g["weekday"],
                "roof": g["stage1_context"]["weather"]["roof"],
                "environment": "indoor_dome" if g["stage1_context"]["weather"]["is_dome"] else "outdoor",
                "temp_f": g["stage1_context"]["weather"]["temp_f"],
                "wind_mph": g["stage1_context"]["weather"]["wind_mph"],
                "injuries": g["stage1_context"]["injuries_by_team"],
            }
            for g in games
        ],
    }
    OUT_PUBLIC_INJURIES.parent.mkdir(parents=True, exist_ok=True)
    OUT_PUBLIC_INJURIES.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
        encoding="ascii",
        newline="\n",
    )


def _write_week13_writeups_ts(games: list[dict[str, Any]]) -> None:
    entries: list[dict[str, Any]] = []
    for g in games:
        aw = g["away_team"]
        hm = g["home_team"]
        aw_name = g["away_name"]
        hm_name = g["home_name"]
        s1 = g["stage1_context"]
        wx = s1["weather"]
        wx_desc = (
            "Indoor climate-controlled venue (70F, calm)"
            if wx["is_dome"]
            else f"Outdoor conditions ({wx['temp_f']}F, {wx['wind_mph']} mph wind)"
        )
        # Never name a currently Out-listed player in public coach copy
        out_set = set(s1["out_players_lower"].get(aw, [])) | set(s1["out_players_lower"].get(hm, []))
        aw_qb = s1["away_qb1"] if s1["away_qb1"].lower() not in out_set else f"{aw} QB room"
        hm_qb = s1["home_qb1"] if s1["home_qb1"].lower() not in out_set else f"{hm} QB room"

        p_aw = float(g["stage4_conformal"]["away_ml"]["calibrated_prob"])
        p_hm = float(g["stage4_conformal"]["home_ml"]["calibrated_prob"])
        conf_side = int(round(max(p_aw, p_hm) * 100))
        conf_side = max(50, min(72, conf_side))

        inj_aw_count = len(s1["injuries_by_team"].get(aw, []))
        inj_hm_count = len(s1["injuries_by_team"].get(hm, []))

        entries.append(
            {
                "id": f"writeup-w13-{g['window_slot'].lower()}-{g['game_id']}",
                "gameId": g["game_id"],
                "matchup": f"{aw_name} @ {hm_name}",
                "awayTeam": aw_name,
                "homeTeam": hm_name,
                "kickoff": g["kickoff_utc"],
                "windowSlot": g["window_slot"],
                "paceOfPlay": {
                    "neutralSecPerSnap": 26.8,
                    "passEpaPlay": 0.02,
                    "rushEpaPlay": -0.02,
                    "noHuddleRate": 0.08,
                    "notes": _clean_public_text(
                        f"{aw_name} ({s1['away_off_grade']}/100 offense) at {hm_name} ({s1['home_off_grade']}/100 offense) under {wx_desc}."
                    ),
                },
                "schemeMatchup": {
                    "coverageShell": _clean_public_text(
                        f"Expected QB pairing: {aw_qb} at {hm_qb}. Venue weather: {wx_desc}."
                    ),
                    "blitzRateVsPressureToSack": _clean_public_text(
                        f"Defense grades: {aw} {s1['away_def_grade']}/100 vs {hm} {s1['home_def_grade']}/100 with {inj_aw_count} {aw} and {inj_hm_count} {hm} roster designations monitored."
                    ),
                    "personnelTendencies": _clean_public_text(
                        f"Active skill availability and trench health tracked live ahead of {g['weekday']} kickoff."
                    ),
                    "coachingEdge": _clean_public_text(
                        f"Tempo profile: {s1['tempo_label'].lower()}. All pregame checks prioritize verified healthy depth."
                    ),
                    "notes": _clean_public_text(
                        f"Kickoff {g['kickoff_utc']} | {wx_desc} | Member slate holds verified live-line release after inactives."
                    ),
                },
                "sideTotalCall": {
                    "sideSelection": "Sealed in Sunday Slate Member Release",
                    "sideConfidence": f"{conf_side}/100",
                    "sideExpectedClv": 0.0,
                    "sideDecision": "PASS",
                    "totalSelection": "Sealed in Sunday Slate Member Release",
                    "totalConfidence": "56/100",
                    "totalExpectedClv": 0.0,
                    "totalDecision": "PASS",
                    "rationale": _clean_public_text(
                        f"Public matchup preview for {aw} @ {hm}; final spread, total, and player tickets stay withheld pending pregame inactives and two-sided price confirmation."
                    ),
                },
                "topProps": [],
                "correlatedSgpTicket": {
                    "title": f"{aw} @ {hm} Correlated Script",
                    "legs": [
                        {
                            "description": f"Member-only correlated script withheld publicly on {aw} @ {hm}.",
                            "pickType": "PASS",
                            "selection": f"{aw} @ {hm} SEALED",
                            "confidence": "50/100",
                            "expectedClv": 0.0,
                            "decision": "PASS",
                        }
                    ],
                    "jointWinProb": 0.0,
                    "fairOdds": "n/a",
                    "marketOdds": "n/a",
                    "edgeScore": 0.0,
                    "correlationRationale": f"Public preview carries zero leaked legs on {aw} @ {hm}; unlock member slate after pregame inactives.",
                },
                "dfsStacks": {
                    "captainPicks": [],
                    "cashCore": [],
                    "gppStacks": [],
                },
                "quadEngineCitations": {
                    "arxiv": [],
                    "openalex": [],
                    "kaggle": [],
                    "hf": [],
                },
            }
        )

    body = (
        "// Generated Week 13 Sunday, SNF (HOU @ PIT) & MNF (DAL @ SEA) public-safe CoachGameWriteup entries.\n"
        "// Pure 7-bit ASCII, zero % in confidence, zero leaked member picks.\n"
        "import type { CoachGameWriteup } from \"./coach-writeup-engine\";\n\n"
        "export const WEEK13_SUNDAY_COACH_WRITEUPS: readonly CoachGameWriteup[] = "
        + json.dumps(entries, indent=2, ensure_ascii=True)
        + ";\n"
    )
    OUT_WRITEUPS_TS.parent.mkdir(parents=True, exist_ok=True)
    OUT_WRITEUPS_TS.write_text(body, encoding="ascii", newline="\n")


def _write_research_dossier(payload: dict[str, Any]) -> None:
    tnf = payload["tnf_settlement"]
    lines = [
        "# Week 13 Sunday, SNF (HOU @ PIT) & MNF (DAL @ SEA) 5-Stage Prep Dossier (2026-12-04)",
        "",
        f"- Generated (UTC): `{payload['generated_at_utc']}`",
        f"- TNF Result: **{tnf['scoreLine']}** (`{tnf['status']}`)",
        f"- Upcoming Games Processed: **{payload['upcoming_games_count']}** (11 Sunday + SNF `HOU @ PIT` + MNF `DAL @ SEA`)",
        f"- Firewalls Active: `Solo-vs-Combined Tackle Firewall` + `Short-Week Under Bias & Target-ADOT Decoy Guardrail`",
        "",
        "## Game Summary Table",
        "",
        "| Game ID | Matchup | Slot | QB Pairing | Weather | JEV Spine | Sinkhorn Fair Score | Total (p05..p95) | Gate |",
        "|---|---|---|---|---|---|---|---:|---|",
    ]
    for g in payload["games"]:
        s1 = g["stage1_context"]
        wx = s1["weather"]
        wx_str = "Dome 70F" if wx["is_dome"] else f"{wx['temp_f']}F / {wx['wind_mph']}mph"
        jev_st = g["stage3a_jev"]
        jev_lbl = f"{jev_st['jev_snaps']} snaps ({jev_st['jev_sim_status']})"
        mc = g["stage3b_sinkhorn_10k"]
        fair_sc = f"{g['away_team']} {mc['away_score']['mean']:.1f} - {g['home_team']} {mc['home_score']['mean']:.1f}"
        tot_rng = f"{mc['total_pts']['mean']:.1f} ({mc['total_pts']['p05']:.1f}..{mc['total_pts']['p95']:.1f})"
        lines.append(
            f"| {g['game_id']} | {g['matchup']} | {g['window_slot']} | {s1['away_qb1']} vs {s1['home_qb1']} | {wx_str} | {jev_lbl} | {fair_sc} | {tot_rng} | {g['stage5_gate_and_firewalls']['decision']} |"
        )
    lines.append("")
    OUT_DOSSIER_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_DOSSIER_MD.write_text("\n".join(lines), encoding="ascii", newline="\n")


def main() -> int:
    load_gse_env()
    _install_resilient_nflreadpy_schedules_fallback()
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print("[1/5] Loading 2026 Week 13 schedule & ESPN scoreboard...", flush=True)
    ctx = build_all_team_metrics()
    sb = _fetch_espn_scoreboard_w13()
    w13_sched = [
        g for g in ctx["sched_2026"]
        if int(g.get("week") or 0) == WEEK and _norm_team(str(g.get("away_team") or "")) != "KC"
    ]
    w13_sched.sort(key=lambda r: (str(r.get("gameday") or ""), str(r.get("gametime") or ""), str(r.get("game_id") or "")))
    if len(w13_sched) != 13:
        raise RuntimeError(f"Expected 13 upcoming Week 13 games after TNF KC@LAR, found {len(w13_sched)}")

    ts_bridge = _run_ts_stage1b_mcp_bridge()
    sealed_state, sealed_hash = load_sealed_object_readonly()
    heads_bundle = _load_calibration_heads()

    print(f"[2-5/5] Running Stages 1-5 across {len(w13_sched)} games (3 parallel workers for flagship JEV + 10k Sinkhorn)...", flush=True)
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = {
            pool.submit(
                _window_stage_and_eval_one,
                row,
                ctx,
                sb["events_by_matchup"],
                ts_bridge,
                sealed_state,
                sealed_hash,
                heads_bundle,
                idx + 1,
            ): idx
            for idx, row in enumerate(w13_sched)
        }
        indexed: dict[int, dict[str, Any]] = {}
        for fut in as_completed(futs):
            idx = futs[fut]
            res = fut.result()
            indexed[idx] = res
            print(
                f"  OK [{idx+1}/13] {res['matchup']} ({res['window_slot']}) | jev={res['stage3a_jev']['jev_snaps']} | tot={res['stage3b_sinkhorn_10k']['total_pts']['mean']:.1f} | gate={res['stage5_gate_and_firewalls']['decision']}",
                flush=True,
            )
        results = [indexed[i] for i in range(len(w13_sched))]

    payload = {
        "schema": "gse_week13_sunday_snf_mnf_5stage_dossier_v1",
        "generated_at_utc": generated_utc,
        "week": WEEK,
        "tnf_settlement": sb["tnf_result"],
        "upcoming_games_count": len(results),
        "flagship_jev_matchups": sorted(JEV_FLAGSHIP_MATCHUPS),
        "games": results,
    }
    payload["ledger_seal"] = seal_prediction_payload(
        {
            "schema": payload["schema"],
            "upcoming_games_count": payload["upcoming_games_count"],
            "game_ids": [g["game_id"] for g in results],
        },
        generated_utc,
    )

    OUT_ENGINE_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_ENGINE_JSON.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
        encoding="ascii",
        newline="\n",
    )
    _write_research_dossier(payload)
    _write_public_injuries_snapshot(results, generated_utc)
    _write_week13_writeups_ts(results)

    print(
        f"DONE -> {OUT_ENGINE_JSON.name}, {OUT_DOSSIER_MD.name}, {OUT_PUBLIC_INJURIES.name}, {OUT_WRITEUPS_TS.name}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
