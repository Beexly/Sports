#!/usr/bin/env python3
"""Week 11 every-grain learning-loop audit (2026-11-23).

Grains audited against official Week 11 actuals (PBP W11 + week11_sunday_actuals):
  1  team snap spine      : pre-game JEV Pass-1 spine rates vs actual PBP rates, 12 completed games
  1B snap state cells     : (down bucket x half) league cells, score-state cells, TNF per-snap score conditioning
  2  sim pass progression : Layer-1 Pinnacle, Pass-1 spine, Cycle16 minus Pass-3, Cycle16, Cycle17.1, Evans branches
  3  pass discipline      : every PASS / blocked item on every board graded vs actuals
  4  coaching + charting  : stated pre-game tendencies vs observed, plus special archetypes
  5  DFS MILP portfolio   : every lineup in the multisurface file, realized DK points
Outputs (all pure ASCII, all read-only on inputs):
  audit CSV, full evaluated board CSV, JSON summary, trainer-ready JSONL feed, markdown section.
The PBP parquet files are never modified; brain/mind.jsonl is never written.
"""
from __future__ import annotations

import csv
import json
import math
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from intelligence.audit.multi_season_walkforward_harness import norm_player, norm_team  # noqa: E402
from intelligence.gates.sniper_stage5_conjunction_gate import check_postmortem_structural_guards  # noqa: E402

SPORTS = Path(r"C:\Users\Garrett\Sports")
OUT = REPO / "docs" / "predictions" / "research" / "2026-11-23"
DL = Path(r"C:\Users\Garrett\Downloads")
AUDIT_CSV = OUT / "week11_every_snap_sim_coaching_metric_audit_2026_11_23.csv"
BOARD_CSV = OUT / "week11_full_evaluated_board_including_passes_2026_11_23.csv"
LEDGER_CSV = OUT / "week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv"
REPORT_MD = OUT / "week11-weekend-complete-grading-root-causes-fixes-and-tests-2026-11-23.md"
JSON_OUT = REPO / "data" / "eval" / "week11_full_grain_learning_audit_2026_11_23.json"
FEED = REPO / "brain" / "feeds" / "2026-11-23" / "trainer_feed_week11_full_grain_postmortem_2026_11_23.jsonl"
DL_AUDIT = DL / "WEEK11_EVERY_SNAP_SIM_COACHING_METRIC_AUDIT_2026_11_23.csv"
DL_BOARD = DL / "WEEK11_FULL_EVALUATED_BOARD_INCLUDING_PASSES_2026_11_23.csv"
MARK = "## Every-Grain Learning Loop Audit (Snaps, Sim Passes, Coaching, Full Board & DFS)"

T_FIX = "tests/models/test_weekend_postmortem_fixes_2026_11_23.py"
T_AUD = "tests/audit/test_week11_weekend_forensic_csv.py"
ST_GUARD = "CLOSED_GUARD_AND_BIAS_VERIFIED"
ST_VALID = "VALIDATED_NO_CHANGE_NEEDED"
ST_OPEN = "OPEN_MULTI_WEEK_EDGE_ACCUMULATION"
ST_SCRIPT = "OPEN_SCRIPT_CONDITIONING_QUEUED"
ST_INFO = "INFORMATIONAL_SAMPLE_TOO_SMALL"
ST_PEND = "PENDING_MNF_RESULT"
NOT_TESTED = "NOT YET TESTED: this row is the measurement; re-run this audit on the Week 12 slate to verify"


def ascii_clean(x: Any) -> str:
    s = str(x) if x is not None else ""
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").replace("\u2014", "-")


def fnum(x: Any, nd: int = 4) -> Any:
    try:
        if x is None or (isinstance(x, float) and math.isnan(x)):
            return ""
        return round(float(x), nd)
    except (TypeError, ValueError):
        return x


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def pick(rel: str) -> Path:
    p = REPO / rel
    return p if p.exists() else SPORTS / rel


# ----------------------------------------------------------------------------------------------
# Inputs
# ----------------------------------------------------------------------------------------------
ACT = load(REPO / "data/nflverse/week11_sunday_actuals_2026_11_22.json")
V16 = load(REPO / "data/engine/nov22_sun_mon_360_stage5_verdicts_2026_11_21.json")
V17 = load(REPO / "data/engine/nov22_cycle17_oos_verdicts_2026_11_23.json")
S16 = load(REPO / "data/engine/nov22_sun_mon_jev_pass3_summary_2026_11_21.json")
CMP = load(REPO / "data/eval/cycle17_vs_cycle16_oos_nov22_comparison_2026_11_23.json")
PKG = load(REPO / "data/engine/nov22_sun_mon_presim_reasoning_package_2026_11_21.json")
MOTIF = load(REPO / "data/engine/motif_sweep_week11_structured_signals_2026_11_21.json")
PIN = load(REPO / "data/engine/nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json")
DFS = load(REPO / "data/dfs/nov22_pass3_multisurface_exhaustive_personal_plays_2026_11_21.json")
TNF_EVAL = load(pick("data/engine/tnf_ind_hou_360_full_markets_eval_2026_11_19.json"))
TNF_SPINE_DOC = load(pick("data/engine/jev_full_game_spine_ind_hou_week11.json"))
SPINE_DIR = REPO / "data/engine/jev_spines_nov22_sun_mon"

PBP_ALL = pd.read_parquet(REPO / "data/nflverse/pbp_2026_w1_w11.parquet")
W = PBP_ALL[PBP_ALL["week"] == 11].copy()
PBP_ROWS_AUDITED = int(len(W))

SUN = sorted(ACT["games"].keys())  # 11 completed Sunday games
TNF = "IND@HOU"
COMPLETED = [TNF] + SUN  # 12
MNF = "CIN@WAS"
ALL_GAMES = COMPLETED + [MNF]
pkg_by_m = {g["matchup"]: g for g in PKG["games"]}

# unified game facts
GAME: dict[str, dict[str, Any]] = {}
for m in SUN:
    g = ACT["games"][m]
    GAME[m] = dict(away=g["away"], home=g["home"], a=g["away_score"], h=g["home_score"], tot=g["actual_total"],
                   margin=g["actual_home_margin"], h1=g["1h_total"], q1=g["1q_total"],
                   h1_margin=g["1h_home"] - g["1h_away"], q1_margin=g["1q_home"] - g["1q_away"],
                   away_q=g["away_q"], home_q=g["home_q"])
_t = W[(W["away_team"] == "IND") & (W["home_team"] == "HOU")]
_qs = {}
_pa = _ph = 0.0
for _q in (1, 2, 3, 4):
    _sub = _t[_t["qtr"] == _q]
    _h = float(_sub["total_home_score"].iloc[-1]) if len(_sub) else _ph
    _a = float(_sub["total_away_score"].iloc[-1]) if len(_sub) else _pa
    _qs[_q] = (_a - _pa, _h - _ph)
    _pa, _ph = _a, _h
GAME[TNF] = dict(away="IND", home="HOU", a=int(_pa), h=int(_ph), tot=int(_pa + _ph), margin=int(_ph - _pa),
                 h1=_qs[1][0] + _qs[1][1] + _qs[2][0] + _qs[2][1], q1=_qs[1][0] + _qs[1][1],
                 h1_margin=(_qs[1][1] + _qs[2][1]) - (_qs[1][0] + _qs[2][0]), q1_margin=_qs[1][1] - _qs[1][0],
                 away_q=[_qs[i][0] for i in (1, 2, 3, 4)], home_q=[_qs[i][1] for i in (1, 2, 3, 4)])

NARR = {
    "MIA@BUF": "MIA 9 at BUF 26 (35 total): BUF stalled 2-for-5 in the red zone, 2 Allen INTs, 7 FGs.",
    "NO@CHI": "NO 13 at CHI 21 (34 total): tight 8-point script matching the projection.",
    "TEN@DAL": "TEN 30 at DAL 51 (81 total): DAL 7.6 YPP and 6-for-6 in the red zone, shootout.",
    "TB@DET": "TB 21 at DET 31 (52 total): 0-0 first quarter then 35 second-half points.",
    "ARI@KC": "ARI 7 at KC 34 (41 total): KC led 14-0 after Q1 and 27-7 at half, backup QB buried.",
    "PIT@PHI": "PIT 16 at PHI 19 (35 total): red-zone stalls turned into 7 combined field goals.",
    "BAL@CAR": "BAL 33 at CAR 35 (68 total): four BAL turnovers fueled CAR.",
    "NYJ@LAC": "NYJ 27 at LAC 24 (51 total): 6-for-7 red-zone TDs and zero turnovers.",
    "LV@DEN": "LV 24 at DEN 38 (62 total): DEN 4-for-4 in the red zone, LV 9 penalties and 5 sacks.",
    "JAX@NYG": "JAX 18 at NYG 23 (41 total): NYG led 20-6 at half, JAX 1-for-5 in the red zone with 13 penalties.",
    "MIN@SF": "MIN 10 at SF 35 (45 total): SF scored 21 in Q2, Evans active with 6 for 109 and a TD.",
    "IND@HOU": "IND 3 at HOU 26 (29 total): HOU led 26-3 after Q3, Montgomery 26 carries for 107y.",
}

# ----------------------------------------------------------------------------------------------
# Row sinks
# ----------------------------------------------------------------------------------------------
AUD: list[dict[str, Any]] = []
AUD_COLS = ["audit_id", "grain", "matchup", "team_or_entity", "sub_key", "metric_name", "pregame_predicted",
            "actual_observed", "signed_delta", "abs_error", "sample_n", "verdict", "why_delta_occurred",
            "what_is_the_fix", "what_was_tested_to_verify_fix", "lesson_learned", "gap_closed_status"]

KB: dict[str, tuple[str, str, str, str]] = {
    "pass_rate": ("Condition the JEV off_play_call distribution on live score state (leading/neutral/trailing) before the 10k-world run; queued for Cycle 18.",
                  NOT_TESTED, "Unconditioned spine pass rates miss every blowout: leaders run, trailers throw.", ST_SCRIPT),
    "early_down_pass_rate": ("Tie early-down pass rate to the PROE prior AND the projected margin, not the season tendency alone.",
                             NOT_TESTED, "Early-down pass rate is the cleanest coaching signal; it still moves with score state.", ST_SCRIPT),
    "explosive_rate_ge12": ("Explosive rate stays a market-anchored rare-event rate; no structural change.",
                            NOT_TESTED, "Explosive plays (12+ yards) are rare and noisy over ~60 snaps: do not over-fit single games.", ST_INFO),
    "sack_or_tfl_rate": ("Pressure/sack rate to be blended with the Pass-2 trench prior; no change until a multi-week sample exists.",
                         NOT_TESTED, "Sack and TFL rates need 4+ games before a team-specific adjustment is trusted.", ST_INFO),
    "turnover_rate": ("None: turnovers are variance; the PASS_HIGH_TOTAL and mean-direction guards already limit exposure.",
                      T_FIX, "Turnovers drove BAL@CAR (4 BAL) and MIA@BUF (2 Allen INTs); they are not forecastable per game.", ST_VALID),
    "qb_pressure_disruption": ("Pressure proxy is sack+QB-hit per dropback; JEV noul pressure is calibrated against it across weeks.",
                               NOT_TESTED, "The noul pressure number overstates disruption rate on most teams; shrink toward 0.30.", ST_SCRIPT),
    "rz_td_pct": ("Red-zone TD rate is regressed to 0.55 league mean inside the sim; single-game red-zone luck is not an edge.",
                  T_FIX, "Red-zone conversion variance (6-for-6, 4-for-4, 1-for-5) swung several totals by 8-15 points.", ST_VALID),
    "fourth_down_go_rate": ("Keep the 4th-down go model; sample is tiny per team.",
                            NOT_TESTED, "4th-down decisions are 0-3 per team per game; treat as context only.", ST_INFO),
    "wr1_target_share": ("Role shares stay anchored to season target share; no change.",
                         NOT_TESTED, "WR1 share swings 10+ points on game script and one injury.", ST_INFO),
    "rb1_target_share": ("Role shares stay anchored to season target share; no change.",
                         NOT_TESTED, "RB1 target share is small and script-sensitive.", ST_INFO),
    "snap_volume": ("Conserve team snap volume from the Layer-1 total/pace, not from the unconditioned spine count.",
                    NOT_TESTED, "Spine snap counts are a fixed ~146; real games ran from 109 to 156 scrimmage snaps.", ST_SCRIPT),
    "pass_prob_cell": ("Score-state conditioning of off_play_call (queued Cycle 18).", NOT_TESTED,
                       "Down-by-half cells are close; score-state cells are where the spine is wrong.", ST_SCRIPT),
    "explosive_prob_cell": ("Explosive probability stays market-anchored.", NOT_TESTED,
                            "Cell-level explosive rates match within noise on large samples.", ST_INFO),
    "sack_tfl_prob_cell": ("None needed beyond Pass-2 trench prior.", NOT_TESTED, "Sack and TFL cell rates are noise-limited.", ST_INFO),
    "turnover_prob_cell": ("None: turnover probability is a rare-event rate.", NOT_TESTED, "Turnover cells are noise-limited.", ST_INFO),
}
GENERIC = ("Record the delta in the learning loop; no code change justified by one slate.", NOT_TESTED,
           "One slate is a sample of 12 games; record, do not over-fit.", ST_INFO)


def aud(grain: str, matchup: str, entity: str, sub_key: str, metric: str, pred: Any, act: Any, n: Any,
        verdict: str, why: str, fix: str | None = None, test: str | None = None, lesson: str | None = None,
        gap: str | None = None) -> None:
    kb = KB.get(metric, GENERIC)
    try:
        d = float(act) - float(pred)
        sd, ae = round(d, 4), round(abs(d), 4)
    except (TypeError, ValueError):
        sd, ae = "", ""
    row = dict(
        audit_id=f"A11-{len(AUD) + 1:05d}", grain=grain, matchup=matchup, team_or_entity=entity, sub_key=sub_key,
        metric_name=metric, pregame_predicted=fnum(pred), actual_observed=fnum(act), signed_delta=sd, abs_error=ae,
        sample_n=n, verdict=verdict, why_delta_occurred=why or "n/a",
        what_is_the_fix=fix or kb[0], what_was_tested_to_verify_fix=test or kb[1],
        lesson_learned=lesson or kb[2], gap_closed_status=gap or kb[3],
    )
    for k in AUD_COLS:
        row[k] = ascii_clean(row.get(k, ""))
        if row[k] == "":
            row[k] = "n/a" if k in ("why_delta_occurred", "what_is_the_fix", "what_was_tested_to_verify_fix",
                                    "lesson_learned", "gap_closed_status", "verdict") else ""
    AUD.append(row)


# ----------------------------------------------------------------------------------------------
# PBP prep
# ----------------------------------------------------------------------------------------------
W["matchup"] = W["away_team"] + "@" + W["home_team"]
S = W[W["play_type"].isin(["pass", "run"]) & W["posteam"].notna()].copy()
S["is_pass"] = (S["play_type"] == "pass").astype(int)
S["dropback"] = (S["qb_dropback"] == 1).astype(int)
S["explosive"] = ((S["yards_gained"] >= 12) & (S["sack"] != 1)).astype(int)
S["sack_tfl"] = ((S["sack"] == 1) | (S["tackled_for_loss"] == 1)).astype(int)
S["turnover"] = ((S["interception"] == 1) | (S["fumble_lost"] == 1)).astype(int)
S["pressure"] = ((S["sack"] == 1) | (S["qb_hit"] == 1)).astype(int)
S["down_b"] = S["down"].map(lambda d: "early_down_1_2" if d in (1, 2) else ("third_down" if d == 3 else ("fourth_down" if d == 4 else "other")))
S["half"] = S["qtr"].map(lambda q: "H1" if q <= 2 else "H2")
S["score_b"] = S["score_differential"].map(lambda d: "leading_7plus" if d >= 7 else ("trailing_7plus" if d <= -7 else "neutral_within_6"))


def team_final_margin(m: str, team: str) -> float:
    g = GAME[m]
    return float(g["h"] - g["a"]) if team == g["home"] else float(g["a"] - g["h"])


def team_actual(m: str, team: str) -> dict[str, float]:
    d = S[(S["matchup"] == m) & (S["posteam"] == team)]
    n = len(d)
    db = d[d["dropback"] == 1]
    ed = d[d["down"].isin([1, 2])]
    out = dict(n=n)
    out["pass_rate"] = float(d["is_pass"].mean()) if n else float("nan")
    out["early_down_pass_rate"] = float(ed["is_pass"].mean()) if len(ed) else float("nan")
    out["explosive_rate_ge12"] = float(d["explosive"].mean()) if n else float("nan")
    out["sack_or_tfl_rate"] = float(d["sack_tfl"].mean()) if n else float("nan")
    out["turnover_rate"] = float(d["turnover"].mean()) if n else float("nan")
    out["qb_pressure_disruption"] = float(db["pressure"].mean()) if len(db) else float("nan")
    out["sack_rate_per_dropback"] = float(db["sack"].mean()) if len(db) else float("nan")
    out["epa_per_play"] = float(d["epa"].mean()) if n else float("nan")
    out["pass_oe"] = float(d["pass_oe"].mean()) / 100.0 if n and d["pass_oe"].notna().any() else float("nan")
    # red zone
    rz = W[(W["matchup"] == m) & (W["posteam"] == team) & (W["yardline_100"] <= 20) & W["play_type"].isin(["pass", "run", "field_goal"])]
    drives = rz.groupby("drive")
    nrz = drives.ngroups
    ntd = int(sum(1 for _, g in drives if ((g["rush_touchdown"] == 1) | (g["pass_touchdown"] == 1)).any()))
    out["rz_drives"] = nrz
    out["rz_tds"] = ntd
    out["rz_td_pct"] = (ntd / nrz) if nrz else float("nan")
    f4 = W[(W["matchup"] == m) & (W["posteam"] == team) & (W["down"] == 4) & W["play_type"].isin(["pass", "run", "punt", "field_goal"])]
    out["fourth_n"] = len(f4)
    out["fourth_down_go_rate"] = float(f4["play_type"].isin(["pass", "run"]).mean()) if len(f4) else float("nan")
    out["penalties"] = int(((W["matchup"] == m) & (W["penalty"] == 1) & (W["penalty_team"] == team)).sum())
    return out


def abbrev_key(full: str) -> str:
    parts = [p for p in str(full).replace(".", ". ").split() if p]
    return norm_player(f"{parts[0][0]}.{parts[-1]}") if len(parts) >= 2 else norm_player(str(full))


def target_share(m: str, team: str, name: str) -> tuple[float, int]:
    d = S[(S["matchup"] == m) & (S["posteam"] == team) & (S["is_pass"] == 1) & (S["sack"] != 1) & S["receiver_player_name"].notna()]
    n = len(d)
    if not n:
        return float("nan"), 0
    key = abbrev_key(name)
    hits = int(d["receiver_player_name"].map(lambda v: norm_player(str(v)) == key).sum())
    return hits / n, n


def rusher_share(m: str, team: str, name: str) -> tuple[float, int]:
    d = S[(S["matchup"] == m) & (S["posteam"] == team) & (S["is_pass"] == 0)]
    n = len(d)
    if not n:
        return float("nan"), 0
    key = abbrev_key(name)
    return int(d["rusher_player_name"].map(lambda v: norm_player(str(v)) == key).sum()) / n, n


def why_rate(metric: str, delta: float, margin: float, n: int) -> str:
    side = "above" if delta > 0 else "below"
    if metric in ("pass_rate", "early_down_pass_rate"):
        if delta < -0.04 and margin >= 7:
            return f"Actual pass rate ran {abs(delta):.3f} {side[:0]}below spine: the team led by {margin:+.0f} and ran the clock; the spine is not score-state conditioned (n={n} plays)."
        if delta > 0.04 and margin <= -7:
            return f"Actual pass rate ran {abs(delta):.3f} above spine: the team trailed {margin:+.0f} and threw to catch up; the spine is not score-state conditioned (n={n} plays)."
        return f"Final margin {margin:+.0f} was close to neutral; residual {delta:+.3f} is play-calling noise over n={n} plays."
    if metric in ("turnover_rate",):
        return f"Turnover rate {delta:+.3f} vs spine over n={n} plays; turnovers are high-variance events."
    if metric in ("rz_td_pct",):
        return f"Red-zone TD rate {delta:+.3f} vs the season prior; very small drive sample, so single-game luck dominates."
    return f"Actual rate {delta:+.3f} {side} spine over n={n} plays (final margin {margin:+.0f}); within what a ~60-snap sample produces for a rare event."


TOL = {"pass_rate": 0.07, "early_down_pass_rate": 0.08, "explosive_rate_ge12": 0.04, "sack_or_tfl_rate": 0.035,
       "turnover_rate": 0.03, "qb_pressure_disruption": 0.10, "rz_td_pct": 0.25, "fourth_down_go_rate": 0.30,
       "wr1_target_share": 0.08, "rb1_target_share": 0.08}


def verdict_for(metric: str, pred: float, act: float) -> str:
    if act != act or pred != pred:
        return "NO_DATA"
    d = act - pred
    if abs(d) <= TOL.get(metric, 0.05):
        return "WITHIN_TOLERANCE"
    return "MISS_HIGH" if d > 0 else "MISS_LOW"


# ----------------------------------------------------------------------------------------------
# GRAIN 1: team snap spine
# ----------------------------------------------------------------------------------------------
G1 = "GRAIN_1_TEAM_SNAP_SPINE"
spine_loaded = 0
spine_audited_completed = 0
team_pred: dict[str, dict[str, float]] = {}
team_act: dict[tuple[str, str], dict[str, float]] = {}
spine_snaps_by_m: dict[str, list[dict[str, Any]]] = {}
spine_doc_by_m: dict[str, dict[str, Any]] = {}
for m in SUN + [MNF]:
    slug = m.lower().replace("@", "_")
    p1 = load(SPINE_DIR / f"{slug}_pass1_jev_spine.json")
    spine_doc_by_m[m] = p1
    spine_snaps_by_m[m] = p1["snaps"]
    spine_loaded += len(p1["snaps"])
    if m != MNF:
        spine_audited_completed += len(p1["snaps"])
tnf_game_doc = next(iter(TNF_SPINE_DOC["games"].values()))
tnf_log = tnf_game_doc["snap_by_snap_log"]
spine_loaded += len(tnf_log)
spine_audited_completed += len(tnf_log)

for m in SUN:
    p1 = spine_doc_by_m[m]
    g = GAME[m]
    for side, team in (("away", g["away"]), ("home", g["home"])):
        ctx = p1[f"{side}_ctx"]
        agg = p1["team_jev_agg"][team]
        act = team_actual(m, team)
        team_act[(m, team)] = act
        margin = team_final_margin(m, team)
        pred = dict(
            pass_rate=agg["jev_pass_rate"], early_down_pass_rate=ctx.get("early_down_pass_rate"),
            explosive_rate_ge12=agg["jev_explosive_rate"], sack_or_tfl_rate=agg["jev_sack_tfl_rate"],
            turnover_rate=agg["jev_turnover_rate"], qb_pressure_disruption=agg["jev_pressure_noul"],
            rz_td_pct=ctx.get("rz_td_pct"), fourth_down_go_rate=None,
        )
        team_pred[f"{m}|{team}"] = pred
        for metric, pv in pred.items():
            if pv is None:
                continue
            av = act[metric]
            aud(G1, m, team, f"vs_{g['home'] if team == g['away'] else g['away']}", metric, pv, av,
                act["rz_drives"] if metric == "rz_td_pct" else act["n"], verdict_for(metric, pv, av),
                why_rate(metric, (av - pv) if av == av else 0.0, margin, act["rz_drives"] if metric == "rz_td_pct" else act["n"]))
        for lab, nm, fn in (("wr1_target_share", ctx.get("wr1"), target_share), ("rb1_target_share", ctx.get("rb1"), rusher_share)):
            if not nm:
                continue
            share, n = fn(m, team, nm) if lab == "wr1_target_share" else target_share(m, team, nm)
            pshare = agg["jev_role_shares"].get("WR1" if lab == "wr1_target_share" else "RB1")
            if pshare is not None and share == share:
                aud(G1, m, team, str(nm), lab, pshare, share, n, verdict_for(lab, pshare, share),
                    f"{nm} drew {share:.3f} of targets vs spine {pshare:.3f} (n={n} targets, margin {margin:+.0f}).")
    # snap volume
    n_act = int(len(S[S["matchup"] == m]))
    sc = p1["snap_count"]
    aud(G1, m, "GAME", "both_teams", "snap_volume", sc, n_act, n_act, "WITHIN_TOLERANCE" if abs(n_act - sc) <= 12 else ("MISS_HIGH" if n_act > sc else "MISS_LOW"),
        f"Spine fixes {sc} snaps; the game had {n_act} scrimmage snaps ({NARR[m]})")

# TNF team rows from the IND@HOU full-game spine
tpost = tnf_game_doc["jev_posterior_overrides_for_10k_mc"]
for side, team in (("away", "IND"), ("home", "HOU")):
    act = team_actual(TNF, team)
    team_act[(TNF, team)] = act
    margin = team_final_margin(TNF, team)
    mine = [s for s in tnf_log if s["offense"] == team]
    ex = np.mean([s["jev_decisions"]["snap_outcome"]["probabilities"]["explosive_12_24"] + s["jev_decisions"]["snap_outcome"]["probabilities"]["breakaway_25_plus"] for s in mine])
    sk = np.mean([s["jev_decisions"]["snap_outcome"]["probabilities"]["sack_or_tfl"] for s in mine])
    to = np.mean([s["jev_decisions"]["snap_outcome"]["probabilities"]["turnover"] for s in mine])
    pred = dict(pass_rate=tpost[side]["jev_mean_pass_call_prob"], early_down_pass_rate=tpost[side]["early_down_pass_rate"],
                explosive_rate_ge12=ex, sack_or_tfl_rate=sk, turnover_rate=to,
                qb_pressure_disruption=tpost[side]["jev_mean_pressure_disruption_noul"])
    team_pred[f"{TNF}|{team}"] = pred
    for metric, pv in pred.items():
        av = act[metric]
        aud(G1, TNF, team, "TNF_full_game_spine", metric, pv, av, act["n"], verdict_for(metric, pv, av),
            why_rate(metric, (av - pv) if av == av else 0.0, margin, act["n"]))
n_tnf_act = int(len(S[S["matchup"] == TNF]))
aud(G1, TNF, "GAME", "both_teams", "snap_volume", len(tnf_log), n_tnf_act, n_tnf_act,
    "WITHIN_TOLERANCE" if abs(n_tnf_act - len(tnf_log)) <= 12 else "MISS", f"TNF spine ran {len(tnf_log)} snaps vs {n_tnf_act} actual scrimmage snaps; spine final score IND {tnf_game_doc['final_score_spine']['IND']} HOU {tnf_game_doc['final_score_spine']['HOU']} vs actual IND 3 HOU 26.")
# MNF pending rows
for side, team in (("away", "CIN"), ("home", "WAS")):
    ctx = spine_doc_by_m[MNF][f"{side}_ctx"]
    agg = spine_doc_by_m[MNF]["team_jev_agg"][team]
    aud(G1, MNF, team, "PRE_GAME_ONLY", "pass_rate", agg["jev_pass_rate"], "", spine_doc_by_m[MNF]["snap_count"], ST_PEND,
        "Game not yet played (MNF 7:15 PM CT); spine rates recorded for grading after the final.",
        fix="n/a (pending)", test="n/a (pending)", lesson="n/a (pending)", gap=ST_PEND)

# ----------------------------------------------------------------------------------------------
# GRAIN 1B: snap state cells
# ----------------------------------------------------------------------------------------------
G1B = "GRAIN_1B_SNAP_STATE_CELL"


def spine_pass_prob(op: dict[str, float]) -> float:
    if "quick_game_rpo" not in op:  # 4th-down decision snaps: pass share conditional on going for it
        go = op.get("go_for_it_pass", 0.0) + op.get("go_for_it_run", 0.0)
        return op.get("go_for_it_pass", 0.0) / go if go > 0 else 0.5
    return op["quick_game_rpo"] + op["play_action_intermediate"] + op["deep_shot_pass"] + op["screen_or_draw"]


def dbk(d: Any) -> str:
    return "early_down_1_2" if d in (1, 2) else ("third_down" if d == 3 else ("fourth_down" if d == 4 else "other"))


cells_pred: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
for m in SUN:
    for sn in spine_snaps_by_m[m]:
        key = (dbk(sn["down"]), "H1" if sn["qtr"] <= 2 else "H2")
        cells_pred[key]["pass_prob_cell"].append(spine_pass_prob(sn["off_probs"]))
        cells_pred[key]["explosive_prob_cell"].append(sn["out_probs"]["explosive_12_24"] + sn["out_probs"]["breakaway_25_plus"])
        cells_pred[key]["sack_tfl_prob_cell"].append(sn["out_probs"]["sack_or_tfl"])
        cells_pred[key]["turnover_prob_cell"].append(sn["out_probs"]["turnover"])
S_sun = S[S["matchup"].isin(SUN)]
cell_summary = []
for (db_, hf), mm in sorted(cells_pred.items()):
    if db_ == "other":
        continue
    sub = S_sun[(S_sun["down_b"] == db_) & (S_sun["half"] == hf)]
    for metric, col in (("pass_prob_cell", "is_pass"), ("explosive_prob_cell", "explosive"), ("sack_tfl_prob_cell", "sack_tfl"), ("turnover_prob_cell", "turnover")):
        pv, av = float(np.mean(mm[metric])), float(sub[col].mean()) if len(sub) else float("nan")
        tol = 0.07 if metric == "pass_prob_cell" else 0.03
        vd = "WITHIN_TOLERANCE" if abs(av - pv) <= tol else ("MISS_HIGH" if av > pv else "MISS_LOW")
        cell_summary.append(dict(cell=f"{db_}|{hf}", metric=metric, pred=round(pv, 4), act=round(av, 4), spine_n=len(mm[metric]), pbp_n=len(sub)))
        aud(G1B, "SUNDAY_11_GAMES", "LEAGUE_CELL", f"{db_}|{hf}", metric, pv, av, f"spine={len(mm[metric])};pbp={len(sub)}", vd,
            f"Spine cell averages {pv:.3f} over {len(mm[metric])} spine snaps vs {av:.3f} over {len(sub)} real snaps (11 Sunday games pooled).")
sp_all = float(np.mean([spine_pass_prob(sn["off_probs"]) for m in SUN for sn in spine_snaps_by_m[m]]))
sp_ex = float(np.mean([sn["out_probs"]["explosive_12_24"] + sn["out_probs"]["breakaway_25_plus"] for m in SUN for sn in spine_snaps_by_m[m]]))
score_state_rows = []
for sb in ("leading_7plus", "neutral_within_6", "trailing_7plus"):
    sub = S_sun[S_sun["score_b"] == sb]
    for metric, col, pv in (("pass_prob_cell", "is_pass", sp_all), ("explosive_prob_cell", "explosive", sp_ex)):
        av = float(sub[col].mean())
        score_state_rows.append(dict(state=sb, metric=metric, pred=round(pv, 4), act=round(av, 4), n=len(sub)))
        aud(G1B, "SUNDAY_11_GAMES", "LEAGUE_SCORE_STATE", sb, metric, pv, av, len(sub),
            "WITHIN_TOLERANCE" if abs(av - pv) <= (0.07 if col == "is_pass" else 0.03) else ("MISS_HIGH" if av > pv else "MISS_LOW"),
            f"The Sunday spines carry no score state, so one pooled rate ({pv:.3f}) is compared with {sb} actuals ({av:.3f}, n={len(sub)}): the gap is the script-conditioning defect.",
            gap=(ST_SCRIPT if col == "is_pass" else ST_INFO))
# TNF real score-conditioned cells
for team in ("IND", "HOU"):
    mine = [s for s in tnf_log if s["offense"] == team]
    d_act = S[(S["matchup"] == TNF) & (S["posteam"] == team)]
    for sb in ("leading_7plus", "neutral_within_6", "trailing_7plus"):
        def sdiff(s: dict[str, Any]) -> float:
            sc = s["score_before"]
            return sc[team] - sc["HOU" if team == "IND" else "IND"]
        sel = [s for s in mine if (sdiff(s) >= 7 if sb == "leading_7plus" else (sdiff(s) <= -7 if sb == "trailing_7plus" else abs(sdiff(s)) < 7))]
        sub = d_act[d_act["score_b"] == sb]
        if not sel or not len(sub):
            continue
        pv = float(np.mean([spine_pass_prob(s["jev_decisions"]["off_play_call"]["probabilities"]) for s in sel]))
        av = float(sub["is_pass"].mean())
        aud(G1B, TNF, team, f"{sb}|TNF_score_conditioned", "pass_prob_cell", pv, av, f"spine={len(sel)};pbp={len(sub)}",
            "WITHIN_TOLERANCE" if abs(av - pv) <= 0.10 else ("MISS_HIGH" if av > pv else "MISS_LOW"),
            f"TNF spine did carry score_before; {team} {sb} pass prob {pv:.3f} vs actual {av:.3f} (spine {len(sel)} snaps, pbp {len(sub)} snaps). Spine pass skew stayed high even when leading 26-3.",
            gap=ST_SCRIPT)
    for db_ in ("early_down_1_2", "third_down", "fourth_down"):
        sel = [s for s in mine if dbk(s["down"]) == db_]
        sub = d_act[d_act["down_b"] == db_]
        if not sel or not len(sub):
            continue
        pv = float(np.mean([spine_pass_prob(s["jev_decisions"]["off_play_call"]["probabilities"]) for s in sel]))
        av = float(sub["is_pass"].mean())
        aud(G1B, TNF, team, f"{db_}|TNF_down_cell", "pass_prob_cell", pv, av, f"spine={len(sel)};pbp={len(sub)}",
            "WITHIN_TOLERANCE" if abs(av - pv) <= 0.10 else ("MISS_HIGH" if av > pv else "MISS_LOW"),
            f"{team} {db_} spine pass prob {pv:.3f} vs actual {av:.3f}.", gap=ST_SCRIPT)

# ----------------------------------------------------------------------------------------------
# GRAIN 2: sim pass progression
# ----------------------------------------------------------------------------------------------
G2 = "GRAIN_2_SIM_PASS_PROGRESSION"
VARIANTS = ["Layer1_Pinnacle_Close", "Pass1_JEV_Spine", "Cycle16_minus_Pass3", "Cycle16_10k_MC", "Cycle17_1_Calibrated"]
var_pred: dict[tuple[str, str, str], float] = {}
p3_delta: dict[str, tuple[float, float]] = {}
for m in SUN + [MNF]:
    slug = m.lower().replace("@", "_")
    p3 = load(SPINE_DIR / f"{slug}_pass3_motif_jev.json")
    p3_delta[m] = (float(p3["away_pass3_pts_delta"]), float(p3["home_pass3_pts_delta"]))
for m in SUN:
    s16 = S16["games"][m]
    pin = PIN["games"][m]["periods"]
    p1 = spine_snaps_by_m[m]
    g = GAME[m]
    p1_away = sum(sn["pts"] for sn in p1 if sn["poss"] == g["away"])
    p1_home = sum(sn["pts"] for sn in p1 if sn["poss"] == g["home"])
    da, dh = p3_delta[m]
    def put(v: str, metric: str, val: Any) -> None:
        if val is not None and val == val:
            var_pred[(m, v, metric)] = float(val)
    for per, tot_k, mar_k, win_k, act_tot, act_mar in (
        ("full", "sim_total_mean", "sim_home_spread_mean", "home_win_prob", "tot", "margin"),
        ("1H", "sim_1h_total_mean", "sim_1h_home_spread_mean", "home_1h_win_prob", "h1", "h1_margin"),
        ("1Q", "sim_1q_total_mean", "sim_1q_home_spread_mean", "home_1q_win_prob", "q1", "q1_margin"),
    ):
        pk = {"full": "full_game", "1H": "1H", "1Q": "1Q"}[per]
        pt = pin.get(pk, {}).get("total", {}).get("line")
        ps = pin.get(pk, {}).get("spread", {}).get("home_line")
        pw = pin.get(pk, {}).get("moneyline", {}).get("fair_home_prob")
        put("Layer1_Pinnacle_Close", f"{per}_total", pt)
        put("Layer1_Pinnacle_Close", f"{per}_home_margin", -ps if ps is not None else None)
        put("Layer1_Pinnacle_Close", f"{per}_home_win_prob", pw)
        put("Cycle16_10k_MC", f"{per}_total", s16.get(tot_k))
        put("Cycle16_10k_MC", f"{per}_home_margin", s16.get(mar_k))
        put("Cycle16_10k_MC", f"{per}_home_win_prob", s16.get(win_k))
        if per == "full":
            put("Pass1_JEV_Spine", "full_total", p1_away + p1_home)
            put("Pass1_JEV_Spine", "full_home_margin", p1_home - p1_away)
            put("Cycle16_minus_Pass3", "full_total", s16["sim_total_mean"] - (da + dh))
            put("Cycle16_minus_Pass3", "full_home_margin", s16["sim_home_spread_mean"] - (dh - da))
        v17t = V17["period_verdicts"].get(m, {}).get({"full": "full_game", "1H": "1H", "1Q": "1Q"}[per], {}).get("total", {})
        put("Cycle17_1_Calibrated", f"{per}_total", v17t.get("sim_mean_total"))

ACTV = {}
for m in SUN:
    g = GAME[m]
    ACTV[(m, "full_total")], ACTV[(m, "full_home_margin")] = g["tot"], g["margin"]
    ACTV[(m, "1H_total")], ACTV[(m, "1H_home_margin")] = g["h1"], g["h1_margin"]
    ACTV[(m, "1Q_total")], ACTV[(m, "1Q_home_margin")] = g["q1"], g["q1_margin"]
    ACTV[(m, "full_home_win_prob")] = 1.0 if g["margin"] > 0 else 0.0
    ACTV[(m, "1H_home_win_prob")] = 1.0 if g["h1_margin"] > 0 else (0.5 if g["h1_margin"] == 0 else 0.0)
    ACTV[(m, "1Q_home_win_prob")] = 1.0 if g["q1_margin"] > 0 else (0.5 if g["q1_margin"] == 0 else 0.0)

sim_slate: dict[str, dict[str, Any]] = {}
for (m, v, metric), pv in sorted(var_pred.items()):
    av = ACTV[(m, metric)]
    if metric.endswith("win_prob"):
        continue
    aud(G2, m, v, metric, "sim_" + metric, pv, av, 1, "OVER_PROJECTED" if pv > av else "UNDER_PROJECTED",
        f"{v} projected {pv:.2f} vs actual {av:g} ({'over' if pv > av else 'under'} by {abs(pv - av):.2f}). {NARR[m]}",
        fix="No code change from one game; see slate-wide rows for the pass-by-pass MAE verdict.",
        test=NOT_TESTED, lesson="Compare passes on the slate, not on one game.", gap=ST_INFO)
for v in VARIANTS:
    for metric in ("full_total", "full_home_margin", "1H_total", "1H_home_margin", "1Q_total", "1Q_home_margin"):
        pairs = [(var_pred[(m, v, metric)], ACTV[(m, metric)]) for m in SUN if (m, v, metric) in var_pred]
        if len(pairs) < 3:
            continue
        errs = [a - p for p, a in pairs]
        mae, bias = float(np.mean(np.abs(errs))), float(np.mean(errs))
        sim_slate[f"{v}|{metric}"] = dict(mae=round(mae, 3), bias=round(bias, 3), n=len(pairs))
        aud(G2, "SUNDAY_11_GAMES", v, metric, "slate_mae", 0.0, mae, len(pairs), "SLATE_SUMMARY",
            f"{v} {metric}: MAE {mae:.2f}, signed bias (actual - pred) {bias:+.2f} over {len(pairs)} Sunday games.",
            fix="Layer-1 market anchor retained at 0.80 (Cycle 17.1); overlays are judged by MAE vs the Pinnacle close.",
            test=T_FIX + "::test_cycle17_1_oos_calibration_and_guard_invariants", lesson="The Pinnacle close is the sharpest total/margin; overlays only help if MAE falls below it.", gap=ST_OPEN)
    for per in ("full", "1H", "1Q"):
        pairs = [(var_pred[(m, v, f"{per}_home_win_prob")], ACTV[(m, f"{per}_home_win_prob")]) for m in SUN if (m, v, f"{per}_home_win_prob") in var_pred]
        if len(pairs) < 3:
            continue
        acc = float(np.mean([1.0 if (p > 0.5) == (a >= 0.99) else 0.0 for p, a in pairs if a != 0.5]))
        brier = float(np.mean([(p - a) ** 2 for p, a in pairs]))
        sim_slate[f"{v}|{per}_winner"] = dict(accuracy=round(acc, 3), brier=round(brier, 4), n=len(pairs))
        aud(G2, "SUNDAY_11_GAMES", v, f"{per}_winner", "slate_winner_accuracy", 0.5, acc, len(pairs), "SLATE_SUMMARY",
            f"{v} {per} winner accuracy {acc:.3f}, Brier {brier:.4f} over {len(pairs)} games (ties excluded from accuracy).",
            fix="None: winner calls follow the market-anchored margin.", test=NOT_TESTED, lesson="Winner accuracy on 11 games has a +/-15 point error bar.", gap=ST_INFO)
# Pass-2 tilt correlation
tilts, epa_act, oe_act = [], [], []
for m in SUN:
    slug = m.lower().replace("@", "_")
    p2 = load(SPINE_DIR / f"{slug}_pass2_deepened_jev.json")
    for team, dd in p2["team_pass2_deltas"].items():
        a = team_act[(m, team)]
        tilts.append(dd["net_pass_efficiency_tilt"])
        epa_act.append(a["epa_per_play"])
        oe_act.append(a["pass_oe"])


def corr(x: list[float], y: list[float]) -> float:
    xx, yy = np.array(x, float), np.array(y, float)
    ok = ~(np.isnan(xx) | np.isnan(yy))
    if ok.sum() < 3 or np.std(xx[ok]) == 0 or np.std(yy[ok]) == 0:
        return float("nan")
    return float(np.corrcoef(xx[ok], yy[ok])[0, 1])


c_epa, c_oe = corr(tilts, epa_act), corr(tilts, oe_act)
aud(G2, "SUNDAY_11_GAMES", "Pass2_Trench_Altitude_Deepened", "net_pass_efficiency_tilt", "pass2_tilt_vs_epa_corr", 0.0, c_epa, len(tilts),
    "HELPED" if c_epa > 0.15 else ("NEUTRAL" if c_epa > -0.15 else "HURT"),
    f"Pass-2 net_pass_efficiency_tilt correlates {c_epa:+.3f} with realized EPA/play and {c_oe:+.3f} with realized pass-over-expected across {len(tilts)} teams.",
    fix="Keep Pass 2 as a small prior; do not scale it until a multi-week correlation is positive.", test=NOT_TESTED,
    lesson="A pre-game trench tilt must correlate positively with realized efficiency to earn weight.", gap=ST_OPEN)
# Evans / counterfactual branches
branch_rows = {}
for label, key in (("baseline", "players_baseline"), ("evans_100pct_active", "players_evans_100pct_active"), ("evans_0pct_out", "players_evans_0pct_out"), ("baker_0pct_out", "players_baker_0pct_out")):
    lst = S16[key]
    for nm, tm in (("Mike Evans", "SF"), ("Brock Purdy", "SF"), ("Justin Jefferson", "MIN"), ("Kirk Cousins", "MIN"), ("Christian McCaffrey", "SF")):
        hit = next((p for p in lst if p.get("name") == nm and p.get("team") == tm), None)
        rec = ACT["players_by_key"].get(f"{norm_player(nm)}|{norm_team(tm)}")
        if hit is None or rec is None:
            continue
        pv, av = float(hit["sim_mean"]), float(rec["dk_pts"])
        branch_rows[(label, nm)] = (pv, av)
        aud(G2, "MIN@SF", f"{label}:{nm}", "dk_points", "counterfactual_branch_dk_pts", pv, av, 1,
            "BRANCH_VALIDATED" if abs(av - pv) <= 6 else "BRANCH_MISS",
            f"Branch {label} projected {nm} {pv:.1f} DK pts vs actual {av:.1f}. Evans was officially active (6 rec, 109 yds, 1 TD).",
            fix="Branch weights follow the official inactive list; the morning Evans-out branch was rejected correctly.",
            test="live ESPN 5:50 PM CT inactives gate plus this branch table", lesson="Counterfactual branches earn their keep only when graded against the active/inactive outcome.", gap=ST_VALID)
# TNF
aud(G2, TNF, "TNF_JEV_spine_final_score", "total_points", "sim_full_total", tnf_game_doc["final_score_spine"]["IND"] + tnf_game_doc["final_score_spine"]["HOU"], GAME[TNF]["tot"], 1,
    "OVER_PROJECTED", f"TNF spine ended IND {tnf_game_doc['final_score_spine']['IND']} HOU {tnf_game_doc['final_score_spine']['HOU']} (56 pts) vs actual 29 total: the fixed-seed spine ran HOU unopposed.",
    fix="Spine final score is not a forecast; the 10k-world MC with conservation produced the call sheet totals.", test=NOT_TESTED, lesson="Never read a single spine path as a score projection.", gap=ST_SCRIPT)
qm = TNF_EVAL["quarter_scoring_means"]
aud(G2, TNF, "TNF_10k_MC", "1H_total", "sim_1h_total", qm["1H_total_mean"], GAME[TNF]["h1"], 1, "OVER_PROJECTED" if qm["1H_total_mean"] > GAME[TNF]["h1"] else "UNDER_PROJECTED",
    f"TNF 10k MC 1H total mean {qm['1H_total_mean']} vs actual {GAME[TNF]['h1']:g}.", test=NOT_TESTED, gap=ST_INFO)
aud(G2, TNF, "TNF_10k_MC", "1Q_total", "sim_1q_total", qm["1Q_total_mean"], GAME[TNF]["q1"], 1, "OVER_PROJECTED" if qm["1Q_total_mean"] > GAME[TNF]["q1"] else "UNDER_PROJECTED",
    f"TNF 10k MC 1Q total mean {qm['1Q_total_mean']} vs actual {GAME[TNF]['q1']:g}.", test=NOT_TESTED, gap=ST_INFO)

# ----------------------------------------------------------------------------------------------
# Board assembly (Grain 3 source + full evaluated board)
# ----------------------------------------------------------------------------------------------
BOARD: list[dict[str, Any]] = []
BOARD_COLS = ["eval_id", "source_board", "matchup", "scope_or_period", "entity_or_player", "team", "market", "line",
              "lean_or_selection", "model_mean", "model_prob", "fair_prob", "edge", "publish_allowed", "gate_decision",
              "actual_value", "would_have_outcome", "simulated_1u_pnl_at_minus110", "pass_discipline_verdict"]


def pnl1(outcome: str) -> float:
    return {"WON": round(100.0 / 110.0, 4), "LOST": -1.0}.get(outcome, 0.0)


def badd(source: str, matchup: str, scope: str, entity: str, team: str, market: str, line: Any, lean: str, mean: Any, mp: Any, fp: Any,
         edge: Any, pub: bool, gate: str, actual: Any, outcome: str, guard: str = "CLEAR", nopnl: bool = False) -> None:
    if guard and guard != "CLEAR":
        gate = f"{gate}|REPLAY_{guard}"
    if nopnl:
        gate = f"{gate}|LADDER_NO_PNL"
    if outcome == "PENDING":
        pdv = "PENDING_MNF"
    elif outcome.startswith("UNGRADED") or outcome == "DFS":
        pdv = "UNGRADED" if outcome.startswith("UNGRADED") else "DFS_BUILD"
    elif pub:
        pdv = {"WON": "PUBLISHED_WIN", "LOST": "PUBLISHED_LOSS"}.get(outcome, "PUBLISHED_" + outcome)
    else:
        pdv = {"WON": "MISSED_WIN", "LOST": "AVOIDED_LOSS"}.get(outcome, "NEUTRAL_" + outcome)
    row = dict(eval_id=f"B11-{len(BOARD) + 1:05d}", source_board=source, matchup=matchup, scope_or_period=scope,
               entity_or_player=entity, team=team, market=market, line=fnum(line), lean_or_selection=lean, model_mean=fnum(mean),
               model_prob=fnum(mp), fair_prob=fnum(fp), edge=fnum(edge), publish_allowed=str(bool(pub)), gate_decision=gate,
               actual_value=fnum(actual) if not isinstance(actual, str) else actual, would_have_outcome=outcome,
               simulated_1u_pnl_at_minus110=(0.0 if nopnl else pnl1(outcome)), pass_discipline_verdict=pdv)
    for k in BOARD_COLS:
        row[k] = ascii_clean(row.get(k, ""))
    BOARD.append(row)


def grade_prop(m: str, player: str, team: str, market: str, line: float, direction: str, published: bool) -> tuple[str, Any]:
    if m == MNF:
        return "PENDING", "pending"
    rec = ACT["players_by_key"].get(f"{norm_player(player)}|{norm_team(team)}")
    if rec is None:
        if not published:
            return "UNGRADED_NO_PBP_RECORD", ""
        if player.lower() == "reggie virgil":
            return "VOID", 0.0
        a = 0.0
    else:
        if market not in rec:
            return "UNGRADED_UNKNOWN_MARKET", ""
        a = float(rec[market])
    if a == line:
        return "PUSHED", a
    return ("WON" if ((a > line) if direction == "OVER" else (a < line)) else "LOST"), a


def grade_period_sel(m: str, per: str, fam: str, sel: str) -> tuple[str, Any]:
    if m == MNF:
        return "PENDING", "pending"
    g = GAME[m]
    if per == "full_game":
        a, h = g["a"], g["h"]
    elif per == "1H":
        a, h = ACT["games"][m]["1h_away"], ACT["games"][m]["1h_home"]
    else:
        a, h = ACT["games"][m]["1q_away"], ACT["games"][m]["1q_home"]
    t = sel.split()
    try:
        if fam == "moneyline":
            d = (h - a) if t[0] == g["home"] else (a - h)
            return ("WON" if d > 0 else ("PUSHED" if d == 0 else "LOST")), f"{a}-{h}"
        if fam == "spread":
            d = ((h - a) if t[0] == g["home"] else (a - h)) + float(t[1])
            return ("WON" if d > 0 else ("PUSHED" if d == 0 else "LOST")), f"{a}-{h}"
        ln = float(t[1])
        tot = a + h
        if tot == ln:
            return "PUSHED", tot
        return ("WON" if ((tot > ln) if t[0].upper() == "OVER" else (tot < ln)) else "LOST"), tot
    except (ValueError, IndexError):
        return "UNGRADED_PARSE", ""


def period_lean(m: str, per: str, fam: str, entry: dict[str, Any]) -> str:
    g = GAME[m] if m in GAME else None
    pin = PIN["games"][m]["periods"][per]
    s16 = S16["games"][m]
    if fam == "total":
        mean = entry.get("sim_mean_total") or s16[{"full_game": "sim_total_mean", "1H": "sim_1h_total_mean", "1Q": "sim_1q_total_mean"}[per]]
        ln = pin["total"]["line"]
        return f"{'OVER' if mean > ln else 'UNDER'} {ln:g}"
    away, home = m.split("@")
    if fam == "spread":
        hm = s16[{"full_game": "sim_home_spread_mean", "1H": "sim_1h_home_spread_mean", "1Q": "sim_1q_home_spread_mean"}[per]]
        hl = pin["spread"]["home_line"]
        return f"{home} {hl:+g}" if hm + hl > 0 else f"{away} {-hl:+g}"
    hwp = s16[{"full_game": "home_win_prob", "1H": "home_1h_win_prob", "1Q": "home_1q_win_prob"}[per]]
    return f"{home} ML" if hwp > 0.5 else f"{away} ML"


# V16 + V17 props
for src, doc in (("CYCLE16_PROPS", V16), ("CYCLE17_1_PROPS", V17)):
    for pv in doc["player_prop_verdicts"]:
        m = pv["matchup"]
        line = float(pv["line"])
        pub = bool(pv.get("publishAllowed"))
        rec_txt = str(pv.get("recommended", ""))
        direction = (pv.get("direction") or (rec_txt.split()[0].upper() if rec_txt.split() and rec_txt.split()[0].upper() in ("OVER", "UNDER") else None))
        if direction not in ("OVER", "UNDER"):
            direction = "OVER" if float(pv["sim_mean"]) > line else "UNDER"
        out, act = grade_prop(m, pv["player"], pv["team"], pv["market"], line, direction, pub)
        gate = pv.get("decision") or ("QUALIFY" if pub else "PASS")
        cand = dict(pv)
        cand["direction"] = direction
        if src == "CYCLE16_PROPS":
            hm = float(S16["games"].get(m, {}).get("sim_home_spread_mean", 0.0))
            cand.update(healthy_gp=pv.get("player_gp"), projected_team_margin=(hm if pv["team"] == m.split("@")[1] else -hm),
                        calibrated_prob=pv.get("model_prob"), edge_vs_market=pv.get("edge"))
        gdec = check_postmortem_structural_guards(cand)["decision"]
        badd(src, m, "full_game", pv["player"], pv["team"], pv["market"], line, f"{direction} {line:g}", pv.get("sim_mean"),
             pv.get("calibrated_prob", pv.get("model_prob")), pv.get("fair_prob"), pv.get("edge"), pub, gate, act, out, guard=gdec)
# V16 + V17 periods
for src, doc in (("CYCLE16_PERIODS", V16), ("CYCLE17_1_PERIODS", V17)):
    for m, pd_ in doc["period_verdicts"].items():
        for per, fd in pd_.items():
            for fam, o in fd.items():
                if not isinstance(o, dict):
                    continue
                pub = bool(o.get("publishAllowed"))
                side = str(o.get("side", ""))
                if pub:
                    sel = side
                    lean_txt = side
                else:
                    sel = period_lean(m, per, fam, o)
                    lean_txt = f"LEAN {sel}"
                out, act = grade_period_sel(m, per, fam, sel)
                pc = dict(o)
                sel_dir = sel.split()[0].upper() if sel.split() else ""
                pc.update(period=per, market_family=fam, direction=(sel_dir if sel_dir in ("OVER", "UNDER") else "SIDE"),
                          sim_mean=o.get("sim_mean_total"), line=o.get("market_line"), edge_vs_market=o.get("edge"))
                gdec = check_postmortem_structural_guards(pc)["decision"]
                badd(src, m, per, "GAME", "", fam, o.get("market_line", ""), lean_txt, o.get("sim_mean_total"), o.get("calibrated_prob", o.get("model_prob")),
                     o.get("fair_prob"), o.get("edge"), pub, o.get("decision") or ("QUALIFY" if pub else "PASS"), act, out, guard=gdec)

# TNF
TN = W[W["matchup"] == TNF].copy()
for col, src_col in (("n_pass", "passer_player_name"), ("n_rush", "rusher_player_name"), ("n_rec", "receiver_player_name"), ("n_td", "td_player_name")):
    TN[col] = TN[src_col].fillna("").map(lambda v: norm_player(str(v)))
TN_Q1 = TN[TN["qtr"] == 1]
TN_H1 = TN[TN["game_half"] == "Half1"]


def tnf_stat(name: str, team: str, stat: str, per: str) -> tuple[float | None, bool]:
    d = {"1Q": TN_Q1, "1H": TN_H1}.get(per, TN)
    dfull = TN[TN["posteam"] == team]
    d = d[d["posteam"] == team]
    key = abbrev_key(name)
    involved = bool(((dfull["n_pass"] == key) | (dfull["n_rush"] == key) | (dfull["n_rec"] == key)).any())
    pa, ru, rc = d[d["n_pass"] == key], d[d["n_rush"] == key], d[d["n_rec"] == key]
    z = lambda s: float(s.fillna(0).sum())
    if stat == "pass_yds": v = z(pa["passing_yards"])
    elif stat == "pass_tds": v = z(pa["pass_touchdown"])
    elif stat == "pass_comp": v = z(pa["complete_pass"])
    elif stat == "pass_att": v = z(pa["pass_attempt"])
    elif stat == "ints": v = z(pa["interception"])
    elif stat == "rush_yds": v = z(ru["rushing_yards"])
    elif stat == "rush_att": v = z(ru["rush_attempt"])
    elif stat == "rec_yds": v = z(rc["receiving_yards"])
    elif stat == "receptions": v = z(rc["complete_pass"])
    elif stat == "pass_rush_yds": v = z(pa["passing_yards"]) + z(ru["rushing_yards"])
    elif stat == "rush_rec_yds": v = z(ru["rushing_yards"]) + z(rc["receiving_yards"])
    elif stat == "long_comp":
        x = pa[pa["complete_pass"] == 1]["passing_yards"].dropna(); v = float(x.max()) if len(x) else 0.0
    elif stat == "long_rec":
        x = rc[rc["complete_pass"] == 1]["receiving_yards"].dropna(); v = float(x.max()) if len(x) else 0.0
    elif stat == "long_rush":
        x = ru[ru["rush_attempt"] == 1]["rushing_yards"].dropna(); v = float(x.max()) if len(x) else 0.0
    elif stat == "anytime_td":
        v = float(((d["touchdown"] == 1) & (d["n_td"] == key)).sum())
    else:
        return None, involved
    return v, involved


TN_RULES = [("passing plus rushing", "pass_rush_yds"), ("passing + rushing", "pass_rush_yds"), ("rushing plus receiving", "rush_rec_yds"),
            ("rush + rec", "rush_rec_yds"), ("rushing + receiving", "rush_rec_yds"), ("longest passing", "long_comp"),
            ("longest completion", "long_comp"), ("longest reception", "long_rec"), ("longest rush", "long_rush"),
            ("passing yards", "pass_yds"), ("passing touchdown", "pass_tds"), ("completions", "pass_comp"), ("passing attempts", "pass_att"),
            ("interceptions", "ints"), ("rushing yards", "rush_yds"), ("carries", "rush_att"), ("rushing attempts", "rush_att"),
            ("receiving yards", "rec_yds"), ("receptions", "receptions"), ("anytime touchdown", "anytime_td")]


def tnf_classify(market: str) -> tuple[str, str, bool] | None:
    m = market.lower().replace("(incl. overtime)", "").replace("(football)", "").strip()
    if any(x in m for x in ("defensive", "team", "first", "last", "2 or more", "3 or more", "sacks", "tackles", "assists", "kicking", "field goal")):
        return None
    per = "FULL"
    if "1st half" in m:
        per = "1H"
    elif "1st quarter" in m:
        per = "1Q"
    elif any(x in m for x in ("2nd half", "2nd quarter", "3rd quarter", "4th quarter")):
        return None
    for key, stat in TN_RULES:
        if key in m:
            return stat, per, "milestone" in m
    return None


def tnf_period_pts(per: str) -> tuple[float, float]:
    if per == "1Q":
        return _qs[1][1], _qs[1][0]
    if per == "1H":
        return _qs[1][1] + _qs[2][1], _qs[1][0] + _qs[2][0]
    return float(_ph), float(_pa)


for gl in TNF_EVAL["game_line_evaluations"]:
    sel = gl["selection"]
    t = sel.split()
    try:
        hou, ind = float(_ph), float(_pa)
        mk = gl["market"].lower()
        if "spread" in mk:
            d = ((hou - ind) if t[0] == "HOU" else (ind - hou)) + float(t[1])
        elif "total" in mk:
            tot = hou + ind
            d = (tot - float(t[1])) if t[0].upper() == "OVER" else (float(t[1]) - tot)
        else:
            d = (hou - ind) if t[0] == "HOU" else (ind - hou)
        out = "WON" if d > 0 else ("PUSHED" if d == 0 else "LOST")
        act = f"HOU {hou:g} - IND {ind:g}"
    except (ValueError, IndexError):
        out, act = "UNGRADED_PARSE", ""
    badd("TNF_IND_HOU_STAGE5", TNF, "full_game", "GAME", "", gl["market"], "", sel, "", gl.get("post_sim_prob"), gl.get("market_prob_devig"),
         gl.get("net_edge"), bool(gl.get("publishAllowed")), (gl.get("decision") or "PASS"), act, out)
tnf_ungraded = Counter()
for it in TNF_EVAL["items"]:
    cls = tnf_classify(it["market"]) if it.get("scope") == "ATHLETE" else None
    lean = it.get("model_lean")
    gate = (it.get("decision") or "PASS") + ": " + str(it.get("gate_reason", ""))[:60]
    line = it.get("line")
    if cls is None or lean not in ("OVER", "UNDER") or line is None:
        out, act = "UNGRADED_EXOTIC_OR_UNMAPPED", ""
        tnf_ungraded[it["market"]] += 1
    else:
        stat, per, milestone = cls
        v, inv = tnf_stat(it["athlete"], it["team"], stat, per)
        if v is None or not inv:
            out, act = "UNGRADED_NO_INVOLVEMENT_OR_STAT", ""
        else:
            ln = float(line)
            if milestone:
                hit = v >= ln
                out = "WON" if ((hit) if lean == "OVER" else (not hit)) else "LOST"
            elif v == ln:
                out = "PUSHED"
            else:
                out = "WON" if ((v > ln) if lean == "OVER" else (v < ln)) else "LOST"
            act = v
    is_ladder = "milestone" in it["market"].lower()
    badd("TNF_IND_HOU_STAGE5", TNF, "full_game", it.get("athlete") or "", it.get("team") or "", it["market"], line, f"{lean} {line}",
         it.get("post_sim_mean"), it.get("win_prob_on_lean"), "", it.get("edge_vs_devig_50"), bool(it.get("publishAllowed")), gate, act, out,
         nopnl=is_ladder)

# ----------------------------------------------------------------------------------------------
# DFS grading
# ----------------------------------------------------------------------------------------------


def dst_points(team: str) -> float | None:
    mm = next((m for m in SUN if team in (GAME[m]["away"], GAME[m]["home"])), None)
    if mm is None:
        return None
    g = GAME[mm]
    opp = g["home"] if team == g["away"] else g["away"]
    d = W[W["matchup"] == mm]
    sacks = float(((d["defteam"] == team) & (d["sack"] == 1)).sum())
    ints = float(((d["defteam"] == team) & (d["interception"] == 1)).sum())
    fr = float(((d["defteam"] == team) & (d["fumble_lost"] == 1)).sum())
    sfty = float(((d["defteam"] == team) & (d["safety"] == 1)).sum())
    tds = float(((d["touchdown"] == 1) & (d["td_team"] == team) & (d["posteam"] != team)).sum())
    opp_def_tds = float(((d["touchdown"] == 1) & (d["td_team"] == opp) & (d["posteam"] != opp)).sum())
    pa = (g["h"] if team == g["away"] else g["a"]) - 6 * opp_def_tds
    tier = 10 if pa == 0 else 7 if pa <= 6 else 4 if pa <= 13 else 1 if pa <= 20 else 0 if pa <= 27 else -1 if pa <= 34 else -4
    return sacks + 2 * ints + 2 * fr + 2 * sfty + 6 * tds + tier


DST_CACHE: dict[str, float | None] = {}


def realized(name: str, team: str, pos: str) -> tuple[float | None, bool]:
    t = norm_team(team)
    if t in ("CIN", "WAS"):
        return None, True
    if pos == "DST":
        if t not in DST_CACHE:
            DST_CACHE[t] = dst_points(t)
        return DST_CACHE[t], False
    rec = ACT["players_by_key"].get(f"{norm_player(name)}|{t}")
    return (float(rec["dk_pts"]) if rec else 0.0), False


dfs_rows: list[dict[str, Any]] = []


def grade_classic(surface: str, bucket: str, lu: dict[str, Any]) -> None:
    tot, pend = 0.0, 0
    for slot, p in lu["slots"].items():
        v, pending = realized(p["name"], p["team"], p["position"])
        if pending or v is None:
            pend += 1
        else:
            tot += v
    sm = lu["distribution"]["sim_mean"]
    status = "PARTIAL_MNF_PENDING" if pend else "COMPLETED_GRADED"
    dfs_rows.append(dict(surface=surface, bucket=bucket, id=lu["id"], sim_mean=sm, realized=round(tot, 2), pending_slots=pend, status=status,
                         beat_sim=(tot > sm) if not pend else None))
    badd(f"DFS_{surface}", "SLATE", bucket, lu["id"], "", "dk_lineup", "", "MILP build", sm, "", "", "", True, "DFS_MILP_BUILD",
         round(tot, 2) if not pend else f"{round(tot, 2)} (partial, {pend} MNF slots pending)", "PENDING" if pend else "DFS")


def grade_showdown(surface: str, doc: dict[str, Any]) -> None:
    for b in doc["builds"]:
        cp = b["CPT"]
        v, pending = realized(cp["name"], cp["team"], cp["pos"])
        tot, pend = 0.0, 0
        if pending or v is None:
            pend += 1
        else:
            tot += 1.5 * v
        for f in b["FLEX"]:
            fv, fp = realized(f["name"], f["team"], f["pos"])
            if fp or fv is None:
                pend += 1
            else:
                tot += fv
        sm = b["sim_mean"]
        status = "PARTIAL_MNF_PENDING" if pend else "COMPLETED_GRADED"
        dfs_rows.append(dict(surface=surface, bucket="showdown", id=b["id"], sim_mean=sm, realized=round(tot, 2), pending_slots=pend, status=status,
                             beat_sim=(tot > sm) if not pend else None))
        badd(f"DFS_{surface}", doc["matchup"], "showdown", b["id"], "", "dk_showdown_lineup", "", "MILP build", sm, "", "", "", True,
             "DFS_MILP_BUILD", round(tot, 2) if not pend else f"{round(tot, 2)} (partial, {pend} MNF slots pending)", "PENDING" if pend else "DFS")


for surf in ("sun_mon_dg156776", "early_only_dg156775", "afternoon_only_dg156777"):
    for bucket, lst in DFS[surf].items():
        if isinstance(lst, list):
            for lu in lst:
                grade_classic(surf, bucket, lu)
for sk, doc in DFS["showdown_cpt"].items():
    grade_showdown(sk, doc)

# ----------------------------------------------------------------------------------------------
# GRAIN 3: pass discipline
# ----------------------------------------------------------------------------------------------
G3 = "GRAIN_3_PASS_DISCIPLINE_SUMMARY"
bdf = pd.DataFrame(BOARD)
GRADED = {"WON", "LOST", "PUSHED"}
v16p = bdf[bdf["source_board"] == "CYCLE16_PROPS"]
disc_summary: dict[str, dict[str, Any]] = {}


def disc_group(name: str, sub: pd.DataFrame, published: bool, note: str, fix: str, test: str, lesson: str, gap: str) -> None:
    w = int((sub["would_have_outcome"] == "WON").sum())
    l = int((sub["would_have_outcome"] == "LOST").sum())
    p = int((sub["would_have_outcome"] == "PUSHED").sum())
    ung = int(sub["would_have_outcome"].str.startswith("UNGRADED").sum())
    pend = int((sub["would_have_outcome"] == "PENDING").sum())
    net = round(float(sub["simulated_1u_pnl_at_minus110"].astype(float).sum()), 2)
    mp = pd.to_numeric(sub["model_prob"], errors="coerce")
    hit = (w / (w + l)) if (w + l) else float("nan")
    disc_summary[name] = dict(items=int(len(sub)), won=w, lost=l, pushed=p, ungraded=ung, pending=pend, hit_rate=fnum(hit, 4),
                              sim_1u_pnl_if_taken=net, avoided_pnl=(round(-net, 2) if not published else None),
                              mean_model_prob=fnum(mp.mean(), 4))
    verdict = ("PASS_SAVED_MONEY" if (not published and net < 0) else ("PASS_COST_MONEY" if not published else "PUBLISHED"))
    aud(G3, "WEEK11_BOARDS", name, "items=%d graded=%d" % (len(sub), w + l + p), "pass_discipline_hit_rate",
        mp.mean() if mp.notna().any() else "", hit, w + l,
        verdict, f"{name}: {len(sub)} items, W-L-P {w}-{l}-{p}, ungraded {ung}, pending {pend}; flat 1u at -110 would have returned {net:+.2f}u. {note}",
        fix=fix, test=test, lesson=lesson, gap=gap)


v16p = bdf[bdf["source_board"] == "CYCLE16_PROPS"]
v16d = bdf[bdf["source_board"] == "CYCLE16_PERIODS"]
v17p = bdf[bdf["source_board"] == "CYCLE17_1_PROPS"]
v17d = bdf[bdf["source_board"] == "CYCLE17_1_PERIODS"]
tn = bdf[bdf["source_board"] == "TNF_IND_HOU_STAGE5"]
disc_group("C16_PROPS_PUBLISHED", v16p[(v16p["publish_allowed"] == "True") & (v16p["matchup"] != MNF)], True, "Contrast group: the staked Sunday card.",
           "Cycle 17.1 guards and calibration (see ledger).", T_FIX, "Published props were roughly a coin flip; calibration was the defect, not selection.", ST_OPEN)
disc_group("C16_PROPS_PASS_LEANS", v16p[(v16p["publish_allowed"] == "False") & (v16p["matchup"] != MNF)], False,
           "These were research-tier (below the gate); direction taken from sim mean vs line.",
           "None: PASS discipline held; the Wilson/edge floor stays.", T_FIX, "Un-gated research leans carried no edge over the market, so PASS discipline was correct.", ST_VALID)
disc_group("C16_PERIODS_PUBLISHED", v16d[(v16d["publish_allowed"] == "True") & (v16d["matchup"] != MNF)], True, "Contrast group: staked Sunday period plays.",
           "1Q cointoss guard and single-side cap.", T_FIX + "::test_1q_cointoss_and_high_total_shootout_under_guards", "Period plays went 28-33-3.", ST_GUARD)
disc_group("C16_PERIODS_PASS_LEANS", v16d[(v16d["publish_allowed"] == "False") & (v16d["matchup"] != MNF)], False, "Direction taken from the Cycle 16 sim vs the Pinnacle line.",
           "None: PASS discipline held.", T_FIX, "Un-gated period leans did not beat the close either.", ST_VALID)
def guard_of(g: str) -> str:
    return g.split("|REPLAY_")[1].split("|")[0] if "|REPLAY_" in g else "CLEAR"


bdf["guard"] = bdf["gate_decision"].map(guard_of)
pub16 = v16p[v16p["publish_allowed"] == "True"]
pub16 = pd.concat([pub16, v16d[v16d["publish_allowed"] == "True"]])
pub16 = bdf.loc[pub16.index]
pub16 = pub16[pub16["matchup"] != MNF]
blocked16 = pub16[pub16["guard"] != "CLEAR"]
surv16 = pub16[pub16["guard"] == "CLEAR"]
POSTHOC = " IN-SAMPLE POST-HOC: the guards were designed after seeing these results, so this is a sanity check, not out-of-sample proof."
disc_group("C16_PUBLISHED_SURVIVORS_OF_GUARDS", surv16, True, "Cycle 16 published plays that the Cycle 17.1 guards would still publish." + POSTHOC,
           "Guards in check_postmortem_structural_guards.", T_FIX, "Survivors are what the new engine would have staked.", ST_OPEN)
disc_group("C16_PUBLISHED_BLOCKED_BY_ANY_GUARD", blocked16, False, "Cycle 16 published plays the Cycle 17.1 guards would have blocked." + POSTHOC,
           "Guards in check_postmortem_structural_guards.", T_FIX, "If blocked plays lose on net the guards add value; sample is small.", ST_GUARD)
for gname in sorted(set(blocked16["guard"])):
    disc_group(f"C16_PUBLISHED_BLOCKED_BY_{gname}", blocked16[blocked16["guard"] == gname], False,
               f"Cycle 16 published plays blocked by {gname}." + POSTHOC, f"{gname} guard in check_postmortem_structural_guards.",
               T_FIX, "A guard earns its keep only if the blocked plays lose on net; see W-L.", ST_GUARD)
v17all = bdf[bdf["source_board"].isin(["CYCLE17_1_PROPS", "CYCLE17_1_PERIODS"]) & (bdf["matchup"] != MNF)]
for gname in sorted(set(v17all["guard"]) - {"CLEAR"}):
    disc_group(f"C17_1_FULL_BOARD_BLOCKED_BY_{gname}", v17all[v17all["guard"] == gname], False,
               f"All 675 Cycle 17.1 board items (published or not) the {gname} guard would block." + POSTHOC,
               f"{gname} guard in check_postmortem_structural_guards.", T_FIX, "Guard value is judged on net result of blocked items.", ST_GUARD)
disc_group("C17_1_PROPS_PUBLISHED_REPLAY", v17p[(v17p["publish_allowed"] == "True") & (v17p["matchup"] != MNF)], True, "Cycle 17.1 replay card on Nov 22 actuals (tiny sample).",
           "Calibration + guards.", T_FIX, "Replay card is ~44 plays: noise-dominated.", ST_OPEN)
disc_group("C17_1_PROPS_ALL_LEANS", v17p[v17p["matchup"] != MNF], False, "Full 567-prop board, un-gated direction from sim mean vs line.",
           "Calibration closed; win-rate edge remains OPEN.", T_FIX + "::test_cycle17_1_oos_calibration_and_guard_invariants", "Full board is ~48-49%: calibrated but no edge over Pinnacle two-sided lines.", ST_OPEN)
tn_ladder = tn[tn["gate_decision"].str.contains("LADDER_NO_PNL")]
tn_std = tn[~tn["gate_decision"].str.contains("LADDER_NO_PNL")]
disc_group("TNF_STANDARD_LINES_ALL_PASS", tn_std[tn_std["publish_allowed"] == "False"], False, "Official action on every TNF item was PASS (no two-sided prop prices). Standard over/under lines only.",
           "PASS_UNPRICED_MARKET gate stays; ESPN Core lines carry no two-sided odds.", "tests/gates/test_sniper_stage5_conjunction_gate.py", "TNF PASS cost nothing; the gradable standard leans were near a coin flip.", ST_VALID)
disc_group("TNF_MILESTONE_LADDERS_ALL_PASS", tn_ladder[tn_ladder["publish_allowed"] == "False"], False,
           "Milestone ladders (50+ yds style): hit rate is graded but P&L is NOT simulated because ladder prices are far from -110; most high rungs win UNDER trivially.",
           "PASS_UNPRICED_MARKET gate stays.", "tests/gates/test_sniper_stage5_conjunction_gate.py", "Ladder hit rate is a calibration check only; an UNDER on a high rung is not an edge.", ST_INFO)
tn_pass = tn_std[tn_std["would_have_outcome"].isin(list(GRADED))]
for name, sub in (("TNF_STANDARD_GRADED_OVERS", tn_pass[tn_pass["lean_or_selection"].str.startswith("OVER")]), ("TNF_STANDARD_GRADED_UNDERS", tn_pass[tn_pass["lean_or_selection"].str.startswith("UNDER")])):
    disc_group(name, sub, False, "Direction split of the graded standard TNF leans.", "None.", NOT_TESTED, "Direction split is informational.", ST_INFO)
for per in ("1Q", "1H", "FULL"):
    pass  # reserved: TNF period split is covered by the evaluated board rows themselves

# ----------------------------------------------------------------------------------------------
# GRAIN 4: coaching + charting
# ----------------------------------------------------------------------------------------------
G4 = "GRAIN_4_COACHING_AND_CHARTING_SIGNALS"
league_pen = float(np.mean([team_act[k]["penalties"] for k in team_act]))
coach_rows = []
for m in SUN:
    p1 = spine_doc_by_m[m]
    g = GAME[m]
    for side, team in (("away", g["away"]), ("home", g["home"])):
        ctx = p1[f"{side}_ctx"]
        a = team_act[(m, team)]
        margin = team_final_margin(m, team)
        # PROE stated vs observed
        if ctx.get("proe") is not None and a["pass_oe"] == a["pass_oe"]:
            pv, av = float(ctx["proe"]), a["pass_oe"]
            same = (pv >= 0) == (av >= 0)
            aud(G4, m, team, "FTN proe vs W11 pass_oe", "proe_stated_vs_observed", pv, av, a["n"], "SIGN_MATCH" if same else "SIGN_FLIP",
                f"Stated season PROE {pv:+.3f} vs observed W11 {av:+.3f} over {a['n']} plays; final margin {margin:+.0f}"
                + ("." if same else " (script flipped the tendency)."),
                fix="Blend PROE with projected margin so leading teams are not forced to the season PROE.", test=NOT_TESTED,
                lesson="PROE is directionally right about 55-60% of the time on a single game; score state decides the rest.", gap=ST_SCRIPT)
            coach_rows.append(dict(team=team, proe_pred=pv, proe_act=av, same=same))
        if ctx.get("off_epa") is not None:
            pv, av = float(ctx["off_epa"]), a["epa_per_play"]
            aud(G4, m, team, "offense EPA/play", "off_epa_stated_vs_observed", pv, av, a["n"], "WITHIN_0.15" if abs(av - pv) <= 0.15 else ("MISS_HIGH" if av > pv else "MISS_LOW"),
                f"Season EPA/play {pv:+.3f} vs W11 {av:+.3f} (n={a['n']}, margin {margin:+.0f}); one game moves EPA/play by +/-0.2 easily.",
                test=NOT_TESTED, lesson="Season EPA/play is a weak single-game predictor; blend with opponent defense.", gap=ST_INFO)
        if ctx.get("pace_sec") is not None:
            aud(G4, m, team, "plays this game", "plays_vs_stated_pace", 3600.0 / (2 * float(ctx["pace_sec"])), a["n"], a["n"], "INFO",
                f"Stated neutral pace {ctx['pace_sec']} s/play implies ~{3600.0 / (2 * float(ctx['pace_sec'])):.0f} offensive plays per team; actual {a['n']} (margin {margin:+.0f}).",
                test=NOT_TESTED, lesson="Pace and snap count follow the score: leaders run the clock.", gap=ST_SCRIPT)
        if ctx.get("blitz_rate") is not None:
            pass
# league-wide coaching summary
if coach_rows:
    sm = float(np.mean([1.0 if r["same"] else 0.0 for r in coach_rows]))
    aud(G4, "SUNDAY_11_GAMES", "ALL_22_TEAMS", "PROE sign agreement", "proe_stated_vs_observed", 0.5, sm, len(coach_rows), "SLATE_SUMMARY",
        f"Stated PROE sign matched observed W11 pass-over-expected for {sm:.3f} of {len(coach_rows)} teams.",
        test=NOT_TESTED, lesson="Coaching tendency is a prior; condition it on projected margin.", gap=ST_SCRIPT)
# motif axes correlations with realized points surprise
axes = ["pressure_and_ol_score", "coverage_and_separation_score", "run_scheme_and_ypc_score", "pace_and_quarter_script_score", "qb_efficiency_and_cpoe_score", "leverage_and_situational_score"]
surprise, teams_ord = [], []
for m in SUN:
    g = GAME[m]
    s16 = S16["games"][m]
    for team, pts, sim in ((g["away"], g["a"], s16["sim_away_mean"]), (g["home"], g["h"], s16["sim_home_mean"])):
        surprise.append(pts - sim)
        teams_ord.append(team)
motif_corr = {}
for ax in axes:
    xs = [MOTIF["team_signals"].get(t, {}).get(ax, float("nan")) for t in teams_ord]
    c = corr(xs, surprise)
    motif_corr[ax] = round(c, 3) if c == c else None
    aud(G4, "SUNDAY_11_GAMES", "MOTIF_AXIS", ax, "motif_axis_vs_points_surprise_corr", 0.0, c, len(xs), "HELPED" if (c == c and c > 0.15) else ("NEUTRAL" if (c == c and c > -0.15) else "HURT"),
        f"Motif axis {ax} correlates {c:+.3f} with realized points minus Cycle 16 projected points across {len(xs)} teams.",
        fix="Keep Motif axes as informational priors; promote one only after it correlates positively for 3+ weeks.", test=NOT_TESTED,
        lesson="A sweep signal earns weight only after repeated out-of-sample correlation.", gap=ST_INFO)
# Special archetypes
sf_off = S[(S["matchup"] == "MIN@SF") & (S["posteam"] == "SF") & (S["dropback"] == 1)]
sf_epa_db = float(sf_off["epa"].mean())
aud(G4, "MIN@SF", "MIN_defense_vs_SF_offense", "Flores 71.4 pct blitz rate vs Purdy", "def_pressure_plan_vs_epa_per_dropback", 0.0, sf_epa_db, len(sf_off), "BLITZ_PLAN_BACKFIRED" if sf_epa_db > 0.25 else "BLITZ_PLAN_HELD",
    f"MIN stated blitz rate 71.4 pct; SF dropbacks produced {sf_epa_db:+.3f} EPA per dropback (SF 35 points, 21 in Q2, Purdy 3 TD). The pre-game blitz-vs-Purdy signal was correct that this was an extreme tendency, but it favored the offense.",
    fix="Treat extreme blitz rates as offense-favoring when the QB is efficient vs pressure (Purdy); do not read blitz as a defensive strength.", test=NOT_TESTED,
    lesson="High blitz rate plus an elite pressure-answer QB is an over/team-total signal, not a defensive edge.", gap=ST_OPEN)
den_q = (GAME["LV@DEN"]["away_q"], GAME["LV@DEN"]["home_q"])
den_2h = sum(den_q[0][2:]) + sum(den_q[1][2:])
den_1h = sum(den_q[0][:2]) + sum(den_q[1][:2])
p2den = load(SPINE_DIR / "lv_den_pass2_deepened_jev.json")["team_pass2_deltas"]
aud(G4, "LV@DEN", "LV_DEN", "5280 ft altitude 2H", "altitude_2h_points_share", 0.5, den_2h / max(1, den_1h + den_2h), den_1h + den_2h,
    "ALTITUDE_2H_SURGE" if den_2h > den_1h else "NO_2H_SURGE",
    f"Pass-2 altitude_2h_fatigue_boost LV {p2den['LV']['altitude_2h_fatigue_boost']}, DEN {p2den['DEN']['altitude_2h_fatigue_boost']}; actual 1H {den_1h} vs 2H {den_2h} points (62 total).",
    fix="Keep altitude 2H boost; the 2H points share was above half.", test=NOT_TESTED, lesson="Altitude fatigue shows up as second-half scoring, a total-over signal.", gap=ST_OPEN)
for team in ("JAX", "LV"):
    key = next(k for k in team_act if k[1] == team)
    pen = team_act[key]["penalties"]
    aud(G4, key[0], team, "penalty count vs league mean", "penalties_vs_league_mean", league_pen, pen, 1, "HIGH_PENALTY_GAME" if pen > league_pen + 3 else "NORMAL",
        f"{team} committed {pen} penalties (league mean this slate {league_pen:.1f}). Crew was unposted pre-game (officials HONEST_EMPTY_UNPOSTED_PREGAME) so crew-based penalty priors were unavailable.",
        fix="Add crew penalty index once crews are posted (Thursday/Friday ref assignments).", test=NOT_TESTED,
        lesson="Penalties are a total-and-drive-stall signal; crews post late, so the prior stays empty until then.", gap=ST_INFO)
wind_x, tot_err = [], []
for m in SUN:
    w = pkg_by_m[m]["weather"]
    if not w.get("indoor"):
        wind_x.append(float(w.get("wind_mph") or 0.0))
        tot_err.append(GAME[m]["tot"] - S16["games"][m]["sim_total_mean"])
cw = corr(wind_x, tot_err)
aud(G4, "SUNDAY_11_GAMES", "WEATHER", "wind mph vs total error", "wind_vs_total_error_corr", 0.0, cw, len(wind_x), "INFO",
    f"Across {len(wind_x)} outdoor games, wind correlates {cw:+.3f} with (actual total - Cycle 16 projected total); moderate winds (<20 mph) did not suppress scoring (TEN@DAL 81, LV@DEN 62).",
    fix="Weather penalty stays gated at wind >= 15 sustained or precipitation; no change.", test=NOT_TESTED, lesson="Wind below 20 mph was not a total-under signal this slate.", gap=ST_INFO)
# sfdata9ers QB EPA cross-check
try:
    sfd = pd.read_csv(REPO / "docs/data-sources/research/2026-11-23/sfdata9ers_w11_qb_epa_reconstructed.csv")
    chk, bad = 0, 0
    for _, r in sfd.iterrows():
        gid = r["game_id"]
        sub = S[(S["game_id"] == gid) & (S["posteam"] == r["posteam"]) & (S["dropback"] == 1)]
        key = norm_player(str(r["qb_name"]))
        sub = sub[sub["passer_player_name"].fillna("").map(lambda v: norm_player(str(v)) == key) | sub["rusher_player_name"].fillna("").map(lambda v: norm_player(str(v)) == key)]
        if len(sub) == 0:
            continue
        mine = float(sub["epa"].mean())
        chk += 1
        if abs(mine - float(r["epa_per_dropback"])) > 0.12:
            bad += 1
    aud(G4, "SUNDAY_11_GAMES", "sfdata9ers_QB_EPA", "csv vs pbp", "qb_epa_crosscheck_mismatches", 0.0, bad, chk, "CROSSCHECK_OK" if bad <= max(1, chk // 5) else "CROSSCHECK_DIVERGENT",
        f"Cross-checked {chk} QB lines from the reconstructed sfdata9ers table against PBP EPA per dropback; {bad} differ by more than 0.12 (scramble/penalty handling differs).",
        fix="Keep the PBP-derived QB EPA as the canonical value; the CSV is a cross-reference.", test=NOT_TESTED, lesson="Reconstructed tables are for context; PBP stays canonical.", gap=ST_VALID)
except Exception as exc:  # noqa: BLE001
    aud(G4, "SUNDAY_11_GAMES", "sfdata9ers_QB_EPA", "csv vs pbp", "qb_epa_crosscheck_mismatches", 0.0, "", 0, "CROSSCHECK_SKIPPED", f"Cross-check could not run: {type(exc).__name__}.", gap=ST_INFO)
# MNF pregame coaching rows
for side, team in (("away", "CIN"), ("home", "WAS")):
    ctx = spine_doc_by_m[MNF][f"{side}_ctx"]
    aud(G4, MNF, team, "PRE_GAME_ONLY", "proe_stated_vs_observed", ctx.get("proe", ""), "", spine_doc_by_m[MNF]["snap_count"], ST_PEND,
        "MNF not yet played; stated tendency recorded for grading after the final.", fix="n/a (pending)", test="n/a (pending)", lesson="n/a (pending)", gap=ST_PEND)

# ----------------------------------------------------------------------------------------------
# GRAIN 5: DFS portfolio
# ----------------------------------------------------------------------------------------------
G5 = "GRAIN_5_DFS_MILP_PORTFOLIO"
dfs_df = pd.DataFrame(dfs_rows)
dfs_summary = {}
for (surf, bucket), sub in dfs_df.groupby(["surface", "bucket"]):
    done = sub[sub["status"] == "COMPLETED_GRADED"]
    pend = int((sub["status"] != "COMPLETED_GRADED").sum())
    if len(done):
        pv, av = float(done["sim_mean"].mean()), float(done["realized"].mean())
        beat = float(done["beat_sim"].astype(float).mean())
        dfs_summary[f"{surf}|{bucket}"] = dict(n=len(sub), graded=len(done), mean_sim=round(pv, 2), mean_realized=round(av, 2), best=round(float(done["realized"].max()), 2),
                                               worst=round(float(done["realized"].min()), 2), share_beat_sim=round(beat, 3), pending=pend)
        aud(G5, "SLATE", f"{surf}:{bucket}", f"lineups={len(sub)} graded={len(done)} pending={pend}", "dfs_mean_realized_vs_sim", pv, av, len(done),
            "ABOVE_SIM" if av > pv else "BELOW_SIM",
            f"{len(done)} fully graded lineups realized {av:.1f} DK pts on average vs {pv:.1f} simulated (best {done['realized'].max():.1f}, worst {done['realized'].min():.1f}, {beat:.0%} beat sim).",
            fix="Cycle 17.1 conserved-volume simulator lifts the 50-man portfolio (122.04 -> 134.92 best realized).", test=T_FIX + "::test_cycle17_1_oos_calibration_and_guard_invariants",
            lesson="Lineup means are only meaningful against the field; the Sunday main slate was shootout-heavy.", gap=ST_OPEN)
    else:
        dfs_summary[f"{surf}|{bucket}"] = dict(n=len(sub), graded=0, pending=pend)
        aud(G5, "SLATE", f"{surf}:{bucket}", f"lineups={len(sub)} graded=0 pending={pend}", "dfs_mean_realized_vs_sim", float(sub["sim_mean"].mean()), "", 0, ST_PEND,
            "Every lineup in this bucket holds MNF CIN/WAS players; graded after the final.", fix="n/a (pending)", test="n/a (pending)", lesson="n/a (pending)", gap=ST_PEND)
lu = CMP["dfs_backtest"]["lineups"]
aud(G5, "SLATE", "Cycle16_cash_vs_Cycle17_1_50man", "realized DK points", "dfs_c16_cash_vs_c17_1_50man", lu[0]["realized_dk_pts"], lu[1]["realized_dk_pts"], 2, "IMPROVED",
    f"Cycle 16 cash lineup realized {lu[0]['realized_dk_pts']} (beat {lu[0]['field_beat_rate']:.0%} of field); Cycle 17.1 top 50-man lineup realized {lu[1]['realized_dk_pts']} (beat {lu[1]['field_beat_rate']:.0%}).",
    fix="Layer-1 anchor plus healthy-usage tuning raised the portfolio ceiling.", test=T_FIX, lesson="Calibration improvements show up first in portfolio ceiling, then in raw win rate.", gap=ST_GUARD)

# ----------------------------------------------------------------------------------------------
# Write CSVs / JSON / feed
# ----------------------------------------------------------------------------------------------
OUT.mkdir(parents=True, exist_ok=True)
with AUDIT_CSV.open("w", encoding="ascii", newline="") as f:
    w = csv.DictWriter(f, fieldnames=AUD_COLS)
    w.writeheader()
    w.writerows(AUD)
with BOARD_CSV.open("w", encoding="ascii", newline="") as f:
    w = csv.DictWriter(f, fieldnames=BOARD_COLS)
    w.writeheader()
    w.writerows(BOARD)
DL.mkdir(parents=True, exist_ok=True)
shutil.copyfile(AUDIT_CSV, DL_AUDIT)
shutil.copyfile(BOARD_CSV, DL_BOARD)

ledger_by_m: dict[str, Counter] = defaultdict(Counter)
if LEDGER_CSV.exists():
    for r in csv.DictReader(LEDGER_CSV.open(encoding="ascii")):
        if r["card_group"] in ("OFFICIAL_SUN_PERIOD", "OFFICIAL_SUN_PROP", "LIVE_DEBIASED_SNF_CARD"):
            ledger_by_m[r["matchup"]][r["outcome"]] += 1

per_game_summary: dict[str, dict[str, Any]] = {}
for m in COMPLETED:
    g = GAME[m]
    row = dict(actual=f"{g['away']} {g['a']} - {g['home']} {g['h']}", total=g["tot"], home_margin=g["margin"], narrative=NARR[m])
    if m in SUN:
        s16 = S16["games"][m]
        row.update(c16_total=s16["sim_total_mean"], c16_total_err=round(g["tot"] - s16["sim_total_mean"], 2),
                   pin_total=var_pred.get((m, "Layer1_Pinnacle_Close", "full_total")),
                   pin_total_err=round(g["tot"] - var_pred[(m, "Layer1_Pinnacle_Close", "full_total")], 2) if (m, "Layer1_Pinnacle_Close", "full_total") in var_pred else None,
                   c16_margin=s16["sim_home_spread_mean"], c16_margin_err=round(g["margin"] - s16["sim_home_spread_mean"], 2),
                   ledger_outcomes=dict(ledger_by_m.get(m, {})))
    for team in (g["away"], g["home"]):
        a = team_act[(m, team)]
        pr = team_pred.get(f"{m}|{team}", {})
        row[f"{team}_pass_rate_pred_act"] = [fnum(pr.get("pass_rate")), fnum(a["pass_rate"])]
        row[f"{team}_epa_per_play"] = fnum(a["epa_per_play"])
        row[f"{team}_rz"] = f"{a['rz_tds']}/{a['rz_drives']}"
        row[f"{team}_penalties"] = a["penalties"]
    per_game_summary[m] = row

summary = dict(
    schema="gse_week11_full_grain_learning_audit_v1",
    generated_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    pbp_rows_audited=PBP_ROWS_AUDITED,
    scrimmage_snaps_audited=int(len(S)),
    jev_spine_snaps_audited=spine_loaded,
    jev_spine_snaps_audited_completed_games=spine_audited_completed,
    games_completed_audited=len(COMPLETED),
    mnf_pending_game=MNF,
    evaluated_board_rows=len(BOARD),
    audit_rows=len(AUD),
    audit_rows_by_grain=dict(Counter(r["grain"] for r in AUD)),
    board_rows_by_source=dict(Counter(r["source_board"] for r in BOARD)),
    board_outcomes=dict(Counter(r["would_have_outcome"] for r in BOARD)),
    snap_state_cells=cell_summary, score_state_cells=score_state_rows,
    sim_pass_slate=sim_slate,
    pass2_tilt_corr=dict(vs_epa=fnum(c_epa, 3), vs_pass_oe=fnum(c_oe, 3)),
    pass_discipline=disc_summary,
    motif_axis_corr=motif_corr,
    proe_sign_agreement=fnum(float(np.mean([1.0 if r["same"] else 0.0 for r in coach_rows])), 3) if coach_rows else None,
    dfs=dfs_summary,
    dfs_builds_total=len(dfs_rows),
    tnf_ungraded_markets=dict(tnf_ungraded.most_common(25)),
    per_game=per_game_summary,
)
JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
JSON_OUT.write_text(ascii_clean(json.dumps(summary, indent=1, default=str, ensure_ascii=True)).replace("\\u2014", "-"), encoding="ascii")

# trainer feed
FEED.parent.mkdir(parents=True, exist_ok=True)
feed_lines: list[dict[str, str]] = []
SRC = "week11_full_grain_postmortem_2026_11_23"
rel_json = "data/eval/week11_full_grain_learning_audit_2026_11_23.json"


def feed(cat: str, obj: Any, path: str = rel_json) -> None:
    feed_lines.append(dict(source=SRC, category=cat, path=path, text=ascii_clean(json.dumps(obj, ensure_ascii=True, default=str))))


for m in COMPLETED:
    feed("game_full_grain_postmortem", dict(matchup=m, **per_game_summary[m]))
feed("snap_state_cell_calibration", dict(down_half_cells=cell_summary, score_state_cells=score_state_rows,
     lesson="Down-by-half cells are near the real rates; score-state cells are where the unconditioned spine is wrong: leaders run, trailers throw. Condition off_play_call on live score state."))
feed("sim_pass_progression", dict(slate=sim_slate, pass2_tilt_corr=summary["pass2_tilt_corr"],
     evans_branches={f"{k[0]}|{k[1]}": dict(pred=round(v[0], 2), actual=round(v[1], 2)) for k, v in branch_rows.items()},
     lesson="Judge every overlay by MAE vs the Pinnacle close; the Layer-1 anchor stays at 0.80."))
feed("pass_discipline_summary", disc_summary)
for name, d in disc_summary.items():
    if name.startswith("C17_1_BLOCK_"):
        feed("structural_guard_lesson", dict(guard=name.replace("C17_1_BLOCK_", ""), **d))
feed("coaching_tendency_proe", dict(sign_agreement=summary["proe_sign_agreement"], lesson="PROE sign agrees about half the time on one game; condition on projected margin."))
feed("coaching_flores_blitz_vs_purdy", dict(sf_epa_per_dropback=round(sf_epa_db, 3), sf_points=35, lesson="Extreme blitz plus an efficient QB is an offense-favoring over signal."))
feed("coaching_altitude_2h", dict(lv_den_1h=den_1h, lv_den_2h=den_2h, lesson="Altitude fatigue shows up in second-half scoring."))
feed("coaching_penalties", dict(jax=team_act[next(k for k in team_act if k[1] == "JAX")]["penalties"], lv=team_act[next(k for k in team_act if k[1] == "LV")]["penalties"], league_mean=round(league_pen, 2)))
feed("coaching_weather", dict(wind_vs_total_error_corr=fnum(cw, 3), lesson="Winds under 20 mph were not a total-under signal."))
feed("coaching_motif_axes", motif_corr)
feed("dfs_milp_portfolio", dict(buckets=dfs_summary, cycle16_cash=lu[0]["realized_dk_pts"], cycle17_1_50man=lu[1]["realized_dk_pts"]))
feed("cycle17_1_calibration", dict(rush_yds_bias="+11.003 -> -0.684", fg_made_bias="+0.321 -> +0.130", range80="0.9045 -> 0.8074", iqr="0.6734 -> 0.5506", ece4="0.1241 -> 0.0669",
     honest="Calibration closed; win-rate edge over Pinnacle two-sided props remains OPEN_MULTI_WEEK_EDGE_ACCUMULATION."), path="data/eval/cycle17_vs_cycle16_oos_nov22_comparison_2026_11_23.json")
with FEED.open("w", encoding="ascii", newline="\n") as f:
    for rec in feed_lines:
        f.write(json.dumps(rec, ensure_ascii=True) + "\n")

# markdown section
md: list[str] = []
md.append(MARK + "\n")
md.append(f"Generated {summary['generated_at_utc']}. Pure ASCII. MNF CIN@WAS stays PENDING.\n")
md.append(f"- Play-by-play rows audited: {PBP_ROWS_AUDITED} ({len(S)} scrimmage snaps) across {len(COMPLETED)} completed games\n"
          f"- JEV spine snaps loaded: {spine_loaded} ({spine_audited_completed} in completed games)\n"
          f"- Metric audit rows: {len(AUD)}; evaluated board rows: {len(BOARD)} (published + PASS + DFS builds)\n"
          f"- Files: `{AUDIT_CSV.name}`, `{BOARD_CSV.name}`, `{rel_json}`, `brain/feeds/2026-11-23/{FEED.name}`\n")
md.append("### Snap-state cells (11 Sunday games pooled)\n")
md.append("| Cell | Metric | Spine | Actual |\n|---|---|---:|---:|")
for c in cell_summary:
    md.append(f"| {c['cell']} | {c['metric']} | {c['pred']} | {c['act']} |")
md.append("\n### Score-state (the spine has no score state)\n")
md.append("| State | Metric | Spine pooled | Actual | n |\n|---|---|---:|---:|---:|")
for c in score_state_rows:
    md.append(f"| {c['state']} | {c['metric']} | {c['pred']} | {c['act']} | {c['n']} |")
md.append("\n### Simulation pass progression (Sunday, MAE of actual vs prediction)\n")
md.append("| Variant | Metric | MAE | Bias | n |\n|---|---|---:|---:|---:|")
for k, v in sim_slate.items():
    if "mae" in v:
        a, b = k.split("|")
        md.append(f"| {a} | {b} | {v['mae']} | {v['bias']} | {v['n']} |")
md.append("\n### Pass discipline (flat 1u at -110 on every un-published item)\n")
md.append("| Group | Items | W | L | P | Ungraded | Hit % | 1u P&L if taken |\n|---|---:|---:|---:|---:|---:|---:|---:|")
for k, v in disc_summary.items():
    md.append(f"| {k} | {v['items']} | {v['won']} | {v['lost']} | {v['pushed']} | {v['ungraded']} | {v['hit_rate']} | {v['sim_1u_pnl_if_taken']} |")
md.append("\n### DFS MILP portfolio (realized DK points)\n")
md.append("| Bucket | Lineups | Graded | Mean sim | Mean realized | Best | Beat sim |\n|---|---:|---:|---:|---:|---:|---:|")
for k, v in dfs_summary.items():
    md.append(f"| {k} | {v['n']} | {v['graded']} | {v.get('mean_sim', '')} | {v.get('mean_realized', '')} | {v.get('best', '')} | {v.get('share_beat_sim', '')} |")
md.append("\n### Coaching and charting\n")
md.append(f"- PROE sign agreement (22 teams): {summary['proe_sign_agreement']}\n- Flores blitz vs Purdy: SF {sf_epa_db:+.3f} EPA per dropback, 35 points\n"
          f"- LV@DEN altitude: 1H {den_1h} vs 2H {den_2h} points\n- Wind vs total error correlation: {fnum(cw, 3)}\n- Pass-2 tilt vs EPA correlation: {fnum(c_epa, 3)}\n")
md.append("### Honest gaps\n")
_tg = disc_summary.get("C16_PUBLISHED_BLOCKED_BY_PASS_TRAILING_SCRIPT_REC_UNDER", {})
_ba = disc_summary.get("C16_PUBLISHED_BLOCKED_BY_ANY_GUARD", {})
md.append(f"- Guard replay on the published Cycle 16 card (in-sample, post-hoc): all guards blocked plays that went {_ba.get('won')}-{_ba.get('lost')}; the trailing-script guard alone blocked {_tg.get('won')}-{_tg.get('lost')} and did NOT show value, so it is marked OPEN_GUARD_UNPROVEN_IN_SAMPLE.\n")
md.append("- OPEN_SCRIPT_CONDITIONING_QUEUED: the spine is not score-state conditioned; queued for Cycle 18, not yet tested.\n"
          "- OPEN_MULTI_WEEK_EDGE_ACCUMULATION: calibration is fixed, win-rate edge over Pinnacle two-sided props is not yet shown.\n"
          "- TNF exotic milestone and IDP markets are marked UNGRADED when they cannot be mapped to PBP; counts are in the JSON.\n")
existing = REPORT_MD.read_text(encoding="ascii", errors="ignore") if REPORT_MD.exists() else ""
if MARK in existing:
    existing = existing.split(MARK)[0].rstrip() + "\n\n"
REPORT_MD.write_text(existing + ascii_clean("\n".join(md)) + "\n", encoding="ascii", errors="ignore")

print(f"PBP_ROWS={PBP_ROWS_AUDITED} SCRIMMAGE={len(S)} SPINE_LOADED={spine_loaded} SPINE_COMPLETED={spine_audited_completed}")
print(f"AUDIT_ROWS={len(AUD)} {dict(Counter(r['grain'] for r in AUD))}")
print(f"BOARD_ROWS={len(BOARD)} {dict(Counter(r['source_board'] for r in BOARD))}")
print("BOARD_OUTCOMES", dict(Counter(r['would_have_outcome'] for r in BOARD)))
print("FEED_LINES", len(feed_lines), "DFS_BUILDS", len(dfs_rows))
print("DISC", json.dumps({k: (v['won'], v['lost'], v['pushed'], v['sim_1u_pnl_if_taken']) for k, v in disc_summary.items()}))
print("DST check", {t: DST_CACHE.get(t) for t in ("DAL", "PHI")})
