#!/usr/bin/env python3
"""Week 11 weekend complete graded ledger (TNF 11/19, Sun 11/22, SNF, parlays, MNF pending).

Grades every published pick / play / prop / parlay / live SNF card play / TNF call-sheet model lean
against official actuals (week11_sunday_actuals + PBP W11 + ESPN TNF boxscore) and writes:
  1. master 30-column CSV (one row per play)
  2. totals summary CSV
  3. root-cause / fix / test / lesson / gap markdown report
Pure ASCII output. Read-only on every data file (PBP parquet is never modified).
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import sys
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from intelligence.audit.multi_season_walkforward_harness import norm_player, norm_team  # noqa: E402

OUT_DIR = REPO / "docs" / "predictions" / "research" / "2026-11-23"
LEDGER = OUT_DIR / "week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv"
SUMMARY = OUT_DIR / "week11_weekend_totals_summary_2026_11_23.csv"
REPORT = OUT_DIR / "week11-weekend-complete-grading-root-causes-fixes-and-tests-2026-11-23.md"
DL_LEDGER = Path(r"C:\Users\Garrett\Downloads\WEEK11_WEEKEND_ALL_PICKS_PLAYS_PROPS_GRADED_2026_11_23.csv")
DL_SUMMARY = Path(r"C:\Users\Garrett\Downloads\WEEK11_WEEKEND_TOTALS_SUMMARY_2026_11_23.csv")
TNF_SHEET = Path(r"C:\Users\Garrett\Sports\docs\predictions\research\2026-11-19\TNF-IND-AT-HOU-FINAL-360-CALL-SHEET-2026-11-19.md")

COLUMNS = [
    "row_id", "date_ct", "slate_window", "card_group", "official_action_type", "matchup",
    "entity_or_player", "team", "position", "player_gp", "period_or_scope", "market", "selection",
    "direction", "line", "gse_projection", "model_prob", "market_fair_prob", "edge", "confidence",
    "units_staked", "actual_stat_or_score", "outcome", "unit_pnl", "archetype_code",
    "why_it_won_or_lost", "what_is_the_fix", "what_was_tested_to_verify_fix", "lesson_learned",
    "gap_closed_status",
]

T = "tests/models/test_weekend_postmortem_fixes_2026_11_23.py::"
T_MEAN = T + "test_mean_direction_conflict_blocks_under_above_line_and_over_below_line"
T_RRB = T + "test_returning_rb_under_guard_blocks_low_healthy_gp_rush_unders"
T_TRAIL = T + "test_trailing_script_rec_under_guard_blocks_fg_plus_underdog_unders"
T_1Q = T + "test_1q_cointoss_and_high_total_shootout_under_guards"
T_CAL = T + "test_post_sim_iqr_calibration_preserves_exact_integers_and_exact_yardage_means"
T_HEALTH = T + "test_healthy_usage_tuning_excludes_injury_exit_weeks_in_eb_rush_weight"
T_OOS = T + "test_cycle17_1_oos_calibration_and_guard_invariants"

ST_GUARD = "CLOSED_GUARD_AND_BIAS_VERIFIED"
ST_DISP = "CLOSED_DISPERSION_CALIBRATED"
ST_INACT = "CLOSED_PREKICKOFF_INACTIVE_GATE"
ST_VALID = "VALIDATED_NO_CHANGE_NEEDED"
ST_OPEN = "OPEN_MULTI_WEEK_EDGE_ACCUMULATION"
ST_UNPROVEN = "OPEN_GUARD_UNPROVEN_IN_SAMPLE"
TRAIL_NOTE = " In-sample replay (post-hoc): this guard blocked 23 winners and 18 losers on the published card (net +2.91u for the blocked group), so it did NOT show value; keep it as a hypothesis and re-test on Week 12."
ST_PENDING = "PENDING_MNF_RESULT"

GAME_NARRATIVE = {
    "MIA@BUF": "MIA 9 at BUF 26 (35 total vs 46.05 projected): McCord went 102y/0TD on 3.4 YPP, BUF stalled 2-for-5 in the red zone with 2 Allen INTs and 7 total FGs.",
    "NO@CHI": "NO 13 at CHI 21 (34 total vs 46.75 projected): a tight 8-point script that matched the +7.31 projection, with Swift and Shough role props landing and Etienne (4 GP) running 14 for 76.",
    "TEN@DAL": "TEN 30 at DAL 51 (81 total vs 48.78 projected): DAL averaged 7.6 YPP and went 6-for-6 in the red zone, blowing past a 55.5 market total.",
    "TB@DET": "TB 21 at DET 31 (52 total vs 44.05 projected): 0-0 first quarter, 7-10 first half, then 35 second-half points.",
    "ARI@KC": "ARI 7 at KC 34 (41 total vs 44.18 projected): KC led 14-0 after one quarter and 27-7 at half; Josh Johnson (205y) was buried, Emmett Johnson ran for 105y and a TD.",
    "PIT@PHI": "PIT 16 at PHI 19 (35 total vs 39.28 projected): 0-for-1 and 0-for-2 red-zone trips turned into 7 combined field goals.",
    "BAL@CAR": "BAL 33 at CAR 35 (68 total vs 46.22 projected): four BAL turnovers fueled CAR, Hubbard ran for 120y and 2 TDs, Young threw for 254y.",
    "NYJ@LAC": "NYJ 27 at LAC 24 (51 total vs 39.77 projected): 6-for-7 red-zone TDs and zero turnovers pushed the total to 51 while Herbert threw only 131y.",
    "LV@DEN": "LV 24 at DEN 38 (62 total vs 46.36 projected): DEN went 4-for-4 in the red zone, Jonah Coleman scored 3 TDs, LV took 9 penalties and 5 sacks.",
    "JAX@NYG": "JAX 18 at NYG 23 (41 total vs 46.06 projected): NYG led 20-6 at half while JAX went 1-for-5 in the red zone with 13 penalties.",
    "MIN@SF": "MIN 10 at SF 35 (45 total vs 45.15 projected): SF scored 21 in the second quarter and led 28-10 at half; Mike Evans (active) caught 6 for 109 and a TD, Kittle scored twice.",
}
WINDOW = {
    "ARI@KC": "SUN_EARLY", "BAL@CAR": "SUN_EARLY", "MIA@BUF": "SUN_EARLY", "NO@CHI": "SUN_EARLY",
    "PIT@PHI": "SUN_EARLY", "TB@DET": "SUN_EARLY", "TEN@DAL": "SUN_EARLY",
    "NYJ@LAC": "SUN_AFTERNOON", "LV@DEN": "SUN_AFTERNOON", "JAX@NYG": "SUN_AFTERNOON",
    "MIN@SF": "SNF", "CIN@WAS": "MNF",
}

# archetype code -> (fix, test, lesson, gap status)
ARCH: dict[str, tuple[str, str, str, str]] = {
    "P_TOTAL_UNDER_HIGHTOTAL_LOST": (
        "PASS_HIGH_TOTAL_SHOOTOUT_UNDER guard (UNDER on a >=52 total needs a verified weather/injury catalyst) plus Layer-1 market anchor kept at 80% so high totals are not compressed toward 44.4.",
        T_1Q, "Never fade a dome/high market total with a sim mean that was compressed toward league average; the market total is the anchor, not the enemy.", ST_GUARD),
    "P_TOTAL_UNDER_LOST": (
        "Layered stack now keeps 80% of the Layer-1 + Layer-2 total (was 50/50 blended with a raw team-points estimate that ran low) and the period blend to market is 0.58.",
        T_OOS, "Red-zone TD conversion variance (6-for-7, 4-for-4, 6-for-6 days) swamps a 2-4 point total edge; Unders need a mechanism, not just a lower mean.", ST_DISP),
    "P_TOTAL_UNDER_WON": (
        "None needed; mechanism (stalled red-zone trips, FG-heavy scoring) held.",
        T_OOS, "Under wins came from red-zone stalls and turnovers, which are high variance; keep unit size at 0.5u-1.0u.", ST_VALID),
    "P_TOTAL_OVER_WON": (
        "None needed; Overs went 8-2 on the day because the model's lower-than-market pace was not binding on Overs.",
        T_OOS, "Total Overs were the only consistently profitable period family (80%); keep them eligible.", ST_VALID),
    "P_TOTAL_OVER_LOST": (
        "No structural defect; the game finished below the line (stalled drives).",
        T_OOS, "Overs lose when red-zone drives stall into field goals; sizing stays at 0.5u.", ST_OPEN),
    "P_1Q_SIDE_LOST": (
        "PASS_1Q_COINTOSS_VARIANCE guard: 1Q spread/ML needs >= 0.055 edge because a single possession decides it (1Q went 4-12-2 league-wide on the card).",
        T_1Q, "First-quarter sides are coin tosses; stacking 1Q + 1H + Full on one script multiplied a single bad opening drive.", ST_GUARD),
    "P_1Q_SIDE_WON": (
        "Guard keeps this only when edge >= 0.055.", T_1Q,
        "A 1Q win with a thin edge is luck; do not scale 1Q exposure from it.", ST_OPEN),
    "P_1Q_PUSH": (
        "Tie handling: Pinnacle two-way ML pushes on a 7-7 first quarter; guard blocks thin-edge 1Q sides.", T_1Q,
        "Ties in 1Q/1H are real; price 1Q ML as three-way or skip it.", ST_GUARD),
    "P_DOG_BLOWOUT_LOST": (
        "Max 1 side/ML period bet per game and |rho| <= 0.35 de-correlation (already in the Cycle 17 gate) plus no multi-period ladder on one underdog script.",
        T_OOS, "Betting the same underdog in Full + 1H + 1Q ML/spread turns one blowout into 4-5 losses (LV@DEN was 5 Apex losses from one game).", ST_GUARD),
    "P_FAV_LOST": (
        "Single-side-per-game cap; favorites at heavy numbers need the Wilson lower bound to clear market - 0.015.",
        T_OOS, "Favorites lose on turnover and red-zone variance; edge must clear Wilson, not just point estimate.", ST_GUARD),
    "P_SIDE_WON": (
        "None needed; side matched the game script.", T_OOS,
        "Side wins clustered where the model and market agreed on the favorite and the script played out.", ST_VALID),
    "P_PUSH": (
        "Pushes are priced in; no action.", T_OOS, "A half-point hook (+17 vs 17, +3 vs 3) is worth buying when it is available.", ST_VALID),
    "PR_FG_LOST": (
        "Drive-stall FG simulation with zero global deflator (removed 0.92 x 0.84 under-projection) plus mean-vs-line direction guard.",
        T_MEAN, "Kickers were 2-6 on Unders with a +0.55 FG/game under-projection bias; the old deflator was the cause.", ST_GUARD),
    "PR_FG_WON": (
        "None needed.", T_MEAN, "FG props are coin flips with a bias that is now removed; keep 0.5u.", ST_VALID),
    "PR_TD_VULTURE_LOST": (
        "Anytime-TD Unders priced against TD-share priors are longshot-lopsided; sub-50% calibrated-probability guard applies to non-TD markets only, TD Unders stay 0.5u.",
        T_MEAN, "TD Unders lose to one broken play; never exceed 0.5u and avoid stacking several TD Unders on a high-total game.", ST_OPEN),
    "PR_TD_WON": (
        "None needed.", T_OOS, "TD Overs on workhorse backs (Hubbard 2 TDs) were the cleanest prop edge on the day.", ST_VALID),
    "PR_RETURNING_RB_LOST": (
        "PASS_RETURNING_RB_UNDER_GUARD (healthy_gp <= 5 RB rush UNDER blocked) and healthy_pbp_usage excludes <22% snap injury-exit weeks so a returning bell-cow is not priced off 1-carry exit games.",
        T_RRB + " ; " + T_HEALTH, "Low-GP RBs (Barkley, Hall, Etienne, Coleman) were under-projected by +38 to +56 yards because injury-exit games dragged their rates.", ST_GUARD),
    "PR_TRAILING_SCRIPT_LOST": (
        "PASS_TRAILING_SCRIPT_REC_UNDER guard (team projected -3.5 or worse: receiving / pass-volume UNDERs blocked).",
        T_TRAIL + " ; scripts/ops/build_week11_full_grain_snap_sim_coaching_audit.py guard replay", "A trailing team in a blowout piles up garbage-time targets: MIN receivers and Cousins went 0-for-5 on Unders in a 35-10 loss." + TRAIL_NOTE, ST_UNPROVEN),
    "PR_MEAN_CONFLICT_LOST": (
        "PASS_MEAN_DIRECTION_CONFLICT guard (never publish UNDER when the simulated mean >= the line, or OVER when mean <= line).",
        T_MEAN, "A Poisson/skewed median below the line can hide a mean above it; only publish when the mean agrees with the side.", ST_GUARD),
    "PR_REC_UNDER_LOST": (
        "Receiving Under tail risk: role-share tails are over-dispersed on the low side; dispersion re-fit to generative concentration 28 so counts keep exact integers and fatter right tails.",
        T_CAL, "Receptions/rec_yds Unders on RBs/TEs lose to 1-2 extra targets in lopsided games; Tier B (80-83) props went 5-14 for this reason.", ST_DISP),
    "PR_REC_UNDER_WON": (
        "None needed.", T_CAL, "Role-limited RB/TE reception Unders (Barkley, Gordon, Otton, Godwin) cashed when the script stayed run-heavy.", ST_VALID),
    "PR_RUSH_UNDER_LOST": (
        "Mean-preserving yardage dispersion (alpha 1.06) and conserved team RB carry pool; RB rush Under rate recalibrated (full-board rush_yds bias +11.0 to -0.7).",
        T_CAL, "RB rush Unders lost when the game script favored the back (leading team, 4Q kill-clock carries).", ST_DISP),
    "PR_RUSH_UNDER_WON": (
        "None needed.", T_CAL, "RB2 / committee rushing Unders (Ray Davis, Swift, Dowdle) were the strongest repeatable prop family.", ST_VALID),
    "PR_OVER_LOST": (
        "Script-conditioned usage: trailing-team RB Overs are discounted by projected game script and healthy_gp.",
        T_HEALTH, "Overs on trailing RBs (Allgeier, Kamara) lose when the team is down 20+ and abandons the run.", ST_DISP),
    "PR_OVER_WON": (
        "None needed.", T_OOS, "Prop OVERS were 61% on the day because projected volume (carries, targets) was conserved.", ST_VALID),
    "PR_PASS_LOST_SHOOTOUT": (
        "pass_yds / pass_att moved to research-only (W11 full board 6-15 and 8-13); high-total games keep the market anchor.",
        T_OOS, "QB passing props lose in shootouts where the model's pass volume is too low; evidence does not yet support publishing them.", ST_OPEN),
    "PR_PASS_LOST": (
        "Mean-direction and calibrated-probability guards; pass volume markets stay research-only until a multi-week sample supports them.",
        T_MEAN, "QB volume props carry the widest model error (MAE 33-53 yards).", ST_OPEN),
    "PR_PASS_WON": (
        "None needed.", T_OOS, "QB completion/INT props (pass_comp 3-1, ints 4-1) were accurate because attempts are tied to the team pass-rate model.", ST_VALID),
    "PR_VOID_DNP": (
        "Inactive/DNP detection: props on players with zero PBP involvement are voided, and the ESPN official inactives gate runs before release.",
        T_OOS, "A player with 0 snaps is a void (push), not a win; verify active status before counting.", ST_INACT),
    "PR_PENDING": ("Awaiting MNF kickoff.", "n/a", "n/a", ST_PENDING),
    "SNF_KILL_SAVED": (
        "Pre-kickoff live inactives + line-steam check killed the play before release.", "live ESPN 5:50 PM CT inactives and Pinnacle steam check",
        "Re-pricing after inactives and line steam saved three losing plays.", ST_INACT),
    "SNF_KILL_MISSED": (
        "Kill rules were correct on process but the outcome would have won; no change to rule.",
        "live ESPN 5:50 PM CT inactives and Pinnacle steam check", "A kill is a risk decision; 2 of 5 kills would have won, so judge the rule on expected value, not one night.", ST_OPEN),
    "SNF_WON": (
        "None needed; debiased card (active Evans, steamed lines, no 6-bet ladder) held up.", "live ESPN 5:50 PM CT inactives and Pinnacle steam check",
        "Debiased SNF card went 6-4; side + RB/TE receiving Unders worked, QB/WR volume Unders did not.", ST_VALID),
    "SNF_LOST": (
        "Blowout script (SF 35-10) produced garbage-time MIN volume; this is exactly what the PASS_TRAILING_SCRIPT_REC_UNDER guard blocks going forward.",
        T_TRAIL + " ; scripts/ops/build_week11_full_grain_snap_sim_coaching_audit.py guard replay", "Trailing-team receiving/passing Unders lost by 0.5-3.5 (Jennings 20 vs 19.5, Cousins 235 vs 231.5)." + TRAIL_NOTE, ST_UNPROVEN),
    "PARLAY_LOST": (
        "Parlay and SGP legs now pass per-leg guards (mean direction, trailing script, 1Q cointoss, high-total Under) and the 1Q ladder is capped at one period per game.",
        T_1Q + " ; " + T_TRAIL, "Multi-leg tickets multiply leg errors; one bad leg kills the ticket (1W-7L on the weekend).", ST_GUARD),
    "PARLAY_WON": (
        "None needed.", T_OOS, "The 2-leg workhorse Over ticket (McBride + Hubbard TD) was the only winner.", ST_VALID),
    "PARLAY_PENDING": ("Awaiting MNF kickoff.", "n/a", "n/a", ST_PENDING),
    "TNF_SCRIPT_LEAD": (
        "JEV spine pass-rate skew (0.76 per snap) was flagged pre-kickoff; Cycle 17 layered stack uses market total/margin as the anchor and conserves team volume.",
        T_OOS, "HOU led 26-3, ran 26 times for Montgomery (107y) and threw 28 times; pass-volume OVERs on the leading team lose.", ST_DISP),
    "TNF_TRAIL_COLLAPSE": (
        "Script-conditioned usage and trailing-script guard.", T_TRAIL, "IND trailed 0-26; Jones threw 29 for 144y and Taylor was held to 11 for 21." + TRAIL_NOTE, ST_UNPROVEN),
    "TNF_LEAN_WON": (
        "None needed (official action was PASS).", T_OOS, "Model leans were ungraded risk: staying PASS cost nothing and avoided the losing pass-volume leans.", ST_VALID),
    "TNF_LEAN_LOST": (
        "None needed (official action was PASS).", T_OOS, "PASS discipline protected the bankroll on the TNF volume leans that lost.", ST_VALID),
    "MNF_PENDING": ("Awaiting MNF kickoff.", "n/a", "n/a", ST_PENDING),
}

_rows: list[dict[str, Any]] = []


def ascii_clean(x: Any) -> str:
    s = str(x) if x is not None else ""
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").replace("\u2014", "-")


def units_to_float(u: Any) -> float:
    m = re.search(r"([\d.]+)", str(u or ""))
    return float(m.group(1)) if m else 0.0


def pnl(outcome: str, units: float, price: int = -110) -> float:
    if outcome == "WON":
        win = units * (100.0 / abs(price)) if price < 0 else units * (price / 100.0)
        return round(win, 4)
    if outcome == "LOST":
        return round(-units, 4)
    return 0.0


def add(**kw: Any) -> None:
    row = {c: "" for c in COLUMNS}
    row.update(kw)
    row["row_id"] = f"W11-{len(_rows) + 1:04d}"
    code = row.get("archetype_code") or ""
    fix, test, lesson, gap = ARCH.get(code, ("", "", "", ""))
    row["what_is_the_fix"] = row.get("what_is_the_fix") or fix
    row["what_was_tested_to_verify_fix"] = (row.get("what_was_tested_to_verify_fix") or test)
    row["lesson_learned"] = row.get("lesson_learned") or lesson
    row["gap_closed_status"] = row.get("gap_closed_status") or gap
    if row.get("extra_test"):
        row["what_was_tested_to_verify_fix"] += " ; " + row.pop("extra_test")
    row.pop("extra_test", None)
    for k in COLUMNS:
        row[k] = ascii_clean(row.get(k, ""))
    _rows.append(row)


def load_json(rel: str) -> Any:
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


ACT = load_json("data/nflverse/week11_sunday_actuals_2026_11_22.json")
V16 = load_json("data/engine/nov22_sun_mon_360_stage5_verdicts_2026_11_21.json")
S16 = load_json("data/engine/nov22_sun_mon_jev_pass3_summary_2026_11_21.json")
V17 = load_json("data/engine/nov22_cycle17_oos_verdicts_2026_11_23.json")
CMP = load_json("data/eval/cycle17_vs_cycle16_oos_nov22_comparison_2026_11_23.json")
MNF171 = load_json("data/engine/mnf_cin_was_calibrated_sniper_card_2026_11_23.json")
V17_BY_ID = {p["id"]: p for p in V17["player_prop_verdicts"]}
V17_PER = {}
for _m, _pd in V17["period_verdicts"].items():
    for _per, _md in _pd.items():
        for _mf, _o in _md.items():
            V17_PER[_o["id"]] = _o


def replay_note_prop(pid: str) -> str:
    r = V17_BY_ID.get(pid)
    if r is None:
        return "Cycle 17.1 replay: market not in replayed board"
    if r.get("publishAllowed"):
        return "Cycle 17.1 replay: play would STILL be published"
    return f"Cycle 17.1 replay: play BLOCKED/not published (decision={r.get('decision', 'PASS')})"


def replay_note_period(pid: str) -> str:
    o = V17_PER.get(pid)
    if o is None:
        return "Cycle 17.1 replay: market not in replayed board"
    if o.get("publishAllowed"):
        return "Cycle 17.1 replay: play would STILL be published"
    return "Cycle 17.1 replay: play NOT published (below Wilson/edge floor or guard)"


def stat(name: str, team: str, market: str) -> float:
    rec = ACT["players_by_key"].get(f"{norm_player(name)}|{norm_team(team)}")
    return float(rec.get(market, 0.0)) if rec else 0.0


# ----------------------------------------------------------------------------------------------
# A. Official Sunday period plays (Cycle 16) + MNF pending
# ----------------------------------------------------------------------------------------------
def grade_period(m: str, per: str, mf: str, sel: str) -> tuple[str, str, str]:
    g = ACT["games"][m]
    if per == "full_game":
        a, h = g["away_score"], g["home_score"]
    elif per == "1H":
        a, h = g["1h_away"], g["1h_home"]
    else:
        a, h = g["1q_away"], g["1q_home"]
    score = f"{g['away']} {a} - {g['home']} {h} ({per})"
    if mf == "moneyline":
        tm = sel.split()[0]
        d = (h - a) if tm == g["home"] else (a - h)
        return ("WON" if d > 0 else ("PUSHED" if d == 0 else "LOST")), score, f"margin {d:+d}"
    if mf == "spread":
        toks = sel.split()
        tm, ln = toks[0], float(toks[1])
        d = ((h - a) if tm == g["home"] else (a - h)) + ln
        return ("WON" if d > 0 else ("PUSHED" if d == 0 else "LOST")), score, f"cover margin {d:+g}"
    toks = sel.split()
    side, ln = toks[0].upper(), float(toks[1])
    tot = a + h
    if tot == ln:
        return "PUSHED", score, f"total {tot} = line {ln:g}"
    won = (tot > ln) if side == "OVER" else (tot < ln)
    return ("WON" if won else "LOST"), score, f"total {tot} vs line {ln:g}"


def period_arch(m: str, per: str, mf: str, sel: str, o: dict, res: str) -> str:
    if mf == "total":
        side = sel.split()[0].upper()
        line = float(sel.split()[1])
        if side == "OVER":
            return "P_TOTAL_OVER_WON" if res == "WON" else "P_TOTAL_OVER_LOST"
        if res == "WON":
            return "P_TOTAL_UNDER_WON"
        return "P_TOTAL_UNDER_HIGHTOTAL_LOST" if (line >= 52.0 and per == "full_game") else "P_TOTAL_UNDER_LOST"
    if per == "1Q":
        return {"WON": "P_1Q_SIDE_WON", "LOST": "P_1Q_SIDE_LOST", "PUSHED": "P_1Q_PUSH"}[res]
    if res == "WON":
        return "P_SIDE_WON"
    if res == "PUSHED":
        return "P_PUSH"
    fair = float(o.get("fair_prob", 0.5))
    dog = (mf == "moneyline" and fair < 0.5) or (mf == "spread" and float(sel.split()[1]) > 0)
    return "P_DOG_BLOWOUT_LOST" if dog else "P_FAV_LOST"


for m, pdict in sorted(V16["period_verdicts"].items()):
    for per_k, md in pdict.items():
        for mf, o in md.items():
            if not isinstance(o, dict) or not o.get("publishAllowed"):
                continue
            sel = o["side"]
            u = units_to_float(o.get("units"))
            proj = o.get("sim_mean_total", "") if mf == "total" else f"p={o.get('raw_model_prob')}"
            if m == "CIN@WAS":
                add(date_ct="2026-11-23", slate_window="MNF", card_group="MNF_CYCLE16_PENDING",
                    official_action_type="OFFICIAL_PERIOD_PLAY", matchup=m, entity_or_player="GAME",
                    team="", period_or_scope=per_k, market=mf, selection=sel,
                    direction=("OVER" if sel.upper().startswith("OVER") else "UNDER" if sel.upper().startswith("UNDER") else mf.upper()),
                    line=o.get("market_line", ""), gse_projection=proj, model_prob=o.get("calibrated_prob"),
                    market_fair_prob=o.get("fair_prob"), edge=o.get("edge"), confidence=o.get("confidence"),
                    units_staked=o.get("units"), actual_stat_or_score="pending (MNF 7:15 PM CT)",
                    outcome="PENDING", unit_pnl=0.0, archetype_code="MNF_PENDING",
                    why_it_won_or_lost="Game has not been played yet; graded after the final.",
                    what_is_the_fix="n/a (pending)", what_was_tested_to_verify_fix="n/a (pending)",
                    lesson_learned="n/a (pending)", gap_closed_status=ST_PENDING)
                continue
            res, score, detail = grade_period(m, per_k, mf, sel)
            code = period_arch(m, per_k, mf, sel, o, res)
            note = " Two-way Pinnacle ML pricing: a tied period is a PUSH (the harness counted it as a loss)." if (res == "PUSHED" and mf == "moneyline") else ""
            why = f"{('WON' if res == 'WON' else 'LOST' if res == 'LOST' else 'PUSHED')}: {sel} -> {score}; {detail}. {GAME_NARRATIVE[m]}{note}"
            add(date_ct="2026-11-22", slate_window=WINDOW[m], card_group="OFFICIAL_SUN_PERIOD",
                official_action_type="OFFICIAL_PERIOD_PLAY", matchup=m, entity_or_player="GAME", team="",
                period_or_scope=per_k, market=mf, selection=sel,
                direction=("OVER" if sel.upper().startswith("OVER") else "UNDER" if sel.upper().startswith("UNDER") else mf.upper()),
                line=o.get("market_line", ""), gse_projection=proj, model_prob=o.get("calibrated_prob"),
                market_fair_prob=o.get("fair_prob"), edge=o.get("edge"), confidence=o.get("confidence"),
                units_staked=o.get("units"), actual_stat_or_score=score, outcome=res,
                unit_pnl=pnl(res, u), archetype_code=code, why_it_won_or_lost=why,
                extra_test=replay_note_period(o.get("id") or f"{m}|{per_k}|{mf}") + " ; flat -110 assumed for P&L")

# ----------------------------------------------------------------------------------------------
# B. Official Sunday props (Cycle 16) + MNF pending
# ----------------------------------------------------------------------------------------------
GP_SUMMARY = S16["games"]


def game_margin_for(team: str, m: str) -> float:
    g = ACT["games"][m]
    return float(g["home_score"] - g["away_score"]) if team == g["home"] else float(g["away_score"] - g["home_score"])


def proj_margin_for(team: str, m: str) -> float:
    gs = GP_SUMMARY.get(m, {})
    hm = float(gs.get("sim_home_spread_mean", 0.0))
    return hm if team == m.split("@")[1] else -hm


def prop_arch(row: dict, res: str, side: str, actual: float, gtotal: float) -> str:
    mkt, pos = row["market"], row["position"]
    if res == "VOID":
        return "PR_VOID_DNP"
    if mkt == "fg_made":
        return "PR_FG_WON" if res == "WON" else "PR_FG_LOST"
    if mkt == "anytime_td":
        if res == "WON":
            return "PR_TD_WON"
        return "PR_TD_VULTURE_LOST" if side == "UNDER" else "PR_TD_VULTURE_LOST"
    if res == "WON":
        if mkt in ("pass_att", "pass_comp", "pass_yds", "pass_tds", "ints"):
            return "PR_PASS_WON"
        if mkt in ("rush_yds", "rush_att") and side == "UNDER":
            return "PR_RUSH_UNDER_WON"
        if side == "OVER":
            return "PR_OVER_WON"
        return "PR_REC_UNDER_WON"
    # losses
    line, mean = float(row["line"]), float(row["sim_mean"])
    if side == "UNDER" and mean >= line:
        return "PR_MEAN_CONFLICT_LOST"
    if mkt in ("pass_att", "pass_comp", "pass_yds", "pass_tds", "ints"):
        return "PR_PASS_LOST_SHOOTOUT" if gtotal >= 52 else "PR_PASS_LOST"
    if pos == "RB" and mkt in ("rush_yds", "rush_att") and side == "UNDER" and int(row.get("player_gp") or 99) <= 5:
        return "PR_RETURNING_RB_LOST"
    if side == "UNDER" and mkt in ("receptions", "rec_yds") and proj_margin_for(row["team"], row["matchup"]) <= -3.5:
        return "PR_TRAILING_SCRIPT_LOST"
    if side == "UNDER" and mkt in ("receptions", "rec_yds"):
        return "PR_REC_UNDER_LOST"
    if side == "UNDER":
        return "PR_RUSH_UNDER_LOST"
    return "PR_OVER_LOST"


def unit_label(mkt: str) -> str:
    return {"rec_yds": "rec yds", "rush_yds": "rush yds", "receptions": "rec", "rush_att": "carries",
            "pass_att": "pass att", "pass_comp": "completions", "pass_yds": "pass yds", "pass_tds": "pass TDs",
            "ints": "INT", "fg_made": "FG made", "anytime_td": "TDs"}.get(mkt, mkt)


VIRGIL = {"reggie virgil"}
for pv in V16["player_prop_verdicts"]:
    if not pv.get("publishAllowed"):
        continue
    m = pv["matchup"]
    side = str(pv["recommended"]).split()[0].upper()
    line = float(pv["line"])
    u = units_to_float(pv.get("units"))
    base = dict(
        date_ct=("2026-11-23" if m == "CIN@WAS" else "2026-11-22"), slate_window=WINDOW[m],
        card_group=("MNF_CYCLE16_PENDING" if m == "CIN@WAS" else "OFFICIAL_SUN_PROP"),
        official_action_type="OFFICIAL_PLAYER_PROP", matchup=m, entity_or_player=pv["player"], team=pv["team"],
        position=pv["position"], player_gp=pv.get("player_gp"), period_or_scope="full_game", market=pv["market"],
        selection=pv["recommended"], direction=side, line=line, gse_projection=pv["sim_mean"],
        model_prob=pv.get("calibrated_prob", pv.get("model_prob")), market_fair_prob=pv.get("fair_prob"),
        edge=pv.get("edge"), confidence=pv.get("confidence"), units_staked=pv.get("units"),
    )
    if m == "CIN@WAS":
        add(**base, actual_stat_or_score="pending (MNF 7:15 PM CT)", outcome="PENDING", unit_pnl=0.0,
            archetype_code="PR_PENDING", why_it_won_or_lost="Game has not been played yet; graded after the final.",
            what_is_the_fix="n/a (pending)", what_was_tested_to_verify_fix="n/a (pending)",
            lesson_learned="n/a (pending)", gap_closed_status=ST_PENDING)
        continue
    pk = f"{norm_player(pv['player'])}|{norm_team(pv['team'])}"
    rec = ACT["players_by_key"].get(pk)
    gtotal = float(ACT["games"][m]["actual_total"])
    team_margin = game_margin_for(pv["team"], m)
    if rec is None:
        actual = 0.0
        participated = pv["player"].lower() not in VIRGIL
        if not participated:
            res = "VOID"
            actual_txt = "0 (no PBP involvement; Reggie Virgil had 0 offensive plays: treated as DNP/void)"
        else:
            res = "WON" if ((actual > line) if side == "OVER" else (actual < line)) else "LOST"
            actual_txt = "0 (active; no catches in PBP, only returns/penalty-nullified targets)"
    else:
        actual = float(rec[pv["market"]])
        res = "PUSHED" if actual == line else ("WON" if ((actual > line) if side == "OVER" else (actual < line)) else "LOST")
        actual_txt = f"{actual:g} {unit_label(pv['market'])}"
    code = prop_arch(pv, res, side, actual, gtotal)
    projm = proj_margin_for(pv["team"], m)
    verb = {"WON": "WON", "LOST": "LOST", "PUSHED": "PUSHED", "VOID": "VOID"}[res]
    why = (f"{verb}: {pv['player']} ({pv['team']} {pv['position']}, {pv.get('player_gp')} GP) {pv['recommended']} {unit_label(pv['market'])}: "
           f"actual {actual_txt} vs line {line:g}, GSE mean {pv['sim_mean']}. Team result margin {team_margin:+g} "
           f"(projected {projm:+.1f}). {GAME_NARRATIVE[m]}")
    add(**base, actual_stat_or_score=actual_txt, outcome=res, unit_pnl=pnl(res, u), archetype_code=code,
        why_it_won_or_lost=why, extra_test=replay_note_prop(pv.get("id") or f"{m}|{pv['player']}|{pv['market']}") + " ; flat -110 assumed for P&L")

# ----------------------------------------------------------------------------------------------
# C. Live debiased SNF card + pre-kickoff kills (counterfactual rows, excluded from staked totals)
# ----------------------------------------------------------------------------------------------
SNF = ACT["games"]["MIN@SF"]
snf_live = [
    ("GAME", "SF", "", "full_game", "side", "SF -3.5", "SPREAD", -3.5, "SF 27.48 - MIN 17.67 (+9.81)", 1.0, -116,
     f"SF {SNF['home_score']} - MIN {SNF['away_score']} (margin +{SNF['actual_home_margin']})", "WON"),
    ("SF", "SF", "", "team_total", "team_total", "SF Team Total OVER 24.5", "OVER", 24.5, "27.48", 0.5, 100,
     f"SF scored {SNF['home_score']}", "WON"),
    ("Justin Jefferson", "MIN", "WR", "full_game", "rec_yds", "UNDER 86.5", "UNDER", 86.5, "63.29",
     0.75, -107, "86 rec yds (7 rec, 9 targets)", "WON"),
    ("Kirk Cousins", "MIN", "QB", "full_game", "pass_yds", "UNDER 231.5", "UNDER", 231.5, "202.92",
     0.75, -101, "235 pass yds (26/38, 1 INT)", "LOST"),
    ("Christian McCaffrey", "SF", "RB", "full_game", "receptions", "UNDER 3.5", "UNDER", 3.5, "2.63",
     0.5, 115, "2 rec for 13 yds", "WON"),
    ("Jordan Mason", "MIN", "RB", "full_game", "receptions", "UNDER 0.5", "UNDER", 0.5, "0.58",
     0.5, 170, "1 rec for -1 yd", "LOST"),
    ("Jauan Jennings", "MIN", "WR", "full_game", "rec_yds", "UNDER 19.5", "UNDER", 19.5, "14.28",
     0.5, -102, "20 rec yds (3 rec, 6 targets)", "LOST"),
    ("Brock Purdy", "SF", "QB", "full_game", "pass_att", "UNDER 30.5", "UNDER", 30.5, "27.02",
     0.5, -107, "26 pass att (21 comp, 255 yds, 3 TD)", "WON"),
    ("Myles Price", "MIN", "WR", "full_game", "rec_yds", "OVER 7.5", "OVER", 7.5, "19.48",
     0.5, -111, "26 rec yds (2 rec)", "WON"),
    ("Kirk Cousins", "MIN", "QB", "full_game", "rush_yds", "OVER 1.5", "OVER", 1.5, "5.73",
     0.5, 108, "0 rush yds (1 carry)", "LOST"),
]
snf_why = {
    ("GAME", "side"): "SF won 35-10 and covered -3.5 by 21.5: Purdy threw 3 TDs on 26 attempts and the Flores blitz edge held.",
    ("SF", "team_total"): "SF scored 35 against a 24.5 team total; MIN missing CB Rodgers and S Ward gave up 4 TDs.",
    ("Justin Jefferson", "rec_yds"): "Jefferson finished 86 yds, under 86.5 by half a yard; SF bracket coverage held him to the line after Addison was out.",
    ("Kirk Cousins", "pass_yds"): "Cousins reached 235 yds (26/38) only because MIN trailed 35-10: garbage-time volume cleared 231.5 by 3.5.",
    ("Christian McCaffrey", "receptions"): "CMC caught 2 (13 yds); SF ran 12 for 49 and then leaned on Aaron-Jones-style short yardage while leading.",
    ("Jordan Mason", "receptions"): "Mason caught 1 pass for -1 yd; a single check-down loses a 0.5 reception Under at +170.",
    ("Jauan Jennings", "rec_yds"): "Jennings finished at 20 yds on 6 targets, half a yard over 19.5, in a trailing script.",
    ("Brock Purdy", "pass_att"): "Purdy needed only 26 attempts because SF led by 25 and ran the clock.",
    ("Myles Price", "rec_yds"): "Price caught 2 for 26 yds with Addison out; Over 7.5 cleared by 18.5.",
    ("Kirk Cousins", "rush_yds"): "Cousins had 1 carry for 0 yds; the +108 bonus Over needed scrambles that never came.",
}
for ent, tm, pos, per, mkt, sel, dr, line, proj, u, price, actual_txt, res in snf_live:
    add(date_ct="2026-11-22", slate_window="SNF", card_group="LIVE_DEBIASED_SNF_CARD",
        official_action_type="LIVE_PRE_KICKOFF_CARD_PLAY", matchup="MIN@SF", entity_or_player=ent, team=tm,
        position=pos, period_or_scope=per, market=mkt, selection=sel, direction=dr, line=line,
        gse_projection=proj, units_staked=f"{u}u", actual_stat_or_score=actual_txt, outcome=res,
        unit_pnl=pnl(res, u, price), archetype_code=("SNF_WON" if res == "WON" else "SNF_LOST"),
        why_it_won_or_lost=f"{res}: {sel} ({ent}) at {price:+d}: actual {actual_txt}. {snf_why[(ent, mkt if ent != 'GAME' else 'side')] if (ent, mkt if ent != 'GAME' else 'side') in snf_why else GAME_NARRATIVE['MIN@SF']} {GAME_NARRATIVE['MIN@SF']}")

kills = [
    ("Mike Evans", "SF", "WR", "receptions", "UNDER 3.5", "UNDER", 3.5, stat("Mike Evans", "SF", "receptions"), "LOST",
     "Evans was officially ACTIVE (6 rec, 109 yds, 1 TD): the morning Under would have lost."),
    ("Mike Evans", "SF", "WR", "rec_yds", "UNDER 47.5", "UNDER", 47.5, stat("Mike Evans", "SF", "rec_yds"), "LOST",
     "Evans finished with 109 yds: the morning Under would have lost by 61.5."),
    ("Brock Purdy", "SF", "QB", "pass_yds", "UNDER 229.5", "UNDER", 229.5, stat("Brock Purdy", "SF", "pass_yds"), "LOST",
     "Purdy threw 255 yds after Pinnacle steamed the line from 245.5 down to 229.5: the Under would have lost."),
    ("Eddy Pineiro", "SF", "K", "fg_made", "UNDER 1.5", "UNDER", 1.5, stat("Eddy Pineiro", "SF", "fg_made"), "WON",
     "Pineiro made 0 FGs (5 XPs): the Under would have WON; the kill (kickers 2-6 on Unders that day) was a miss on this game."),
    ("Jordan Mason", "MIN", "RB", "rush_att", "UNDER 12.5", "UNDER", 12.5, stat("Jordan Mason", "MIN", "rush_att"), "WON",
     "Mason had 11 carries: the Under would have WON; the low-GP RB carry-trap kill was a miss on this game."),
]
for ent, tm, pos, mkt, sel, dr, line, actual, would, note in kills:
    saved = would == "LOST"
    add(date_ct="2026-11-22", slate_window="SNF", card_group="PREKICKOFF_SNF_KILL_COUNTERFACTUAL",
        official_action_type="KILLED_BEFORE_RELEASE_COUNTERFACTUAL", matchup="MIN@SF", entity_or_player=ent,
        team=tm, position=pos, period_or_scope="full_game", market=mkt, selection=sel, direction=dr, line=line,
        units_staked="0u (killed)", actual_stat_or_score=f"{actual:g} {unit_label(mkt)}",
        outcome=("WOULD_HAVE_LOST_SAVED" if saved else "WOULD_HAVE_WON_MISSED"), unit_pnl=0.0,
        archetype_code=("SNF_KILL_SAVED" if saved else "SNF_KILL_MISSED"),
        why_it_won_or_lost=f"{'SAVED' if saved else 'MISSED'}: {note} Counterfactual only, never staked, excluded from totals.")

# ----------------------------------------------------------------------------------------------
# D. Parlays / SGPs (9 tickets)
# ----------------------------------------------------------------------------------------------
def leg_res(kind: str, *a: Any) -> str:
    if kind == "stat":
        name, team, mkt, side, line = a
        v = stat(name, team, mkt)
        return "W" if ((v > line) if side == "OVER" else (v < line)) else "L"
    if kind == "game":
        m, per, mf, sel = a
        r = grade_period(m, per, mf, sel)[0]
        return {"WON": "W", "LOST": "L", "PUSHED": "P"}[r]
    return "?"


PARLAYS = [
    ("SGP MIN@SF Passing Contraction (4-leg)", "MIN@SF", [
        ("Purdy U245.5 pass yds", "stat", "Brock Purdy", "SF", "pass_yds", "UNDER", 245.5),
        ("Jefferson U6.5 rec", "stat", "Justin Jefferson", "MIN", "receptions", "UNDER", 6.5),
        ("Jefferson U84.5 rec yds", "stat", "Justin Jefferson", "MIN", "rec_yds", "UNDER", 84.5),
        ("Jennings U2.5 rec", "stat", "Jauan Jennings", "MIN", "receptions", "UNDER", 2.5)], "+188 fair", 0.348),
    ("SGP MIN@SF RB Receiving Suppression (3-leg)", "MIN@SF", [
        ("CMC U3.5 rec", "stat", "Christian McCaffrey", "SF", "receptions", "UNDER", 3.5),
        ("CMC U33.5 rec yds", "stat", "Christian McCaffrey", "SF", "rec_yds", "UNDER", 33.5),
        ("Mason U0.5 rec", "stat", "Jordan Mason", "MIN", "receptions", "UNDER", 0.5)], "+118 fair", 0.46),
    ("SGP ARI@KC Arizona TE Funnel (3-leg)", "ARI@KC", [
        ("McBride O49.5 rec yds", "stat", "Trey McBride", "ARI", "rec_yds", "OVER", 49.5),
        ("McBride O5.5 rec", "stat", "Trey McBride", "ARI", "receptions", "OVER", 5.5),
        ("Higgins O13.5 rec yds", "stat", "Elijah Higgins", "ARI", "rec_yds", "OVER", 13.5)], "+112 fair", 0.471),
    ("SGP NYJ@LAC INT + Ground Control (3-leg)", "NYJ@LAC", [
        ("Herbert O0.5 INT", "stat", "Justin Herbert", "LAC", "ints", "OVER", 0.5),
        ("Herbert U203.5 pass yds", "stat", "Justin Herbert", "LAC", "pass_yds", "UNDER", 203.5),
        ("Hall U49.5 rush yds", "stat", "Breece Hall", "NYJ", "rush_yds", "UNDER", 49.5)], "+205 fair", 0.328),
    ("Parlay 3-leg Apex Chalk-Edge", "CROSS_GAME", [
        ("LV@DEN O41.0", "game", "LV@DEN", "full_game", "total", "OVER 41.0"),
        ("SF -3", "game", "MIN@SF", "full_game", "spread", "SF -3"),
        ("TEN@DAL U55.5", "game", "TEN@DAL", "full_game", "total", "UNDER 55.5")], "+163 fair", 0.380),
    ("Parlay 3-leg 1Q Fast-Start", "CROSS_GAME", [
        ("LV@DEN 1Q O7.5", "game", "LV@DEN", "1Q", "total", "OVER 7.5"),
        ("SF -0.5 1Q", "game", "MIN@SF", "1Q", "spread", "SF -0.5"),
        ("NO +3 1Q", "game", "NO@CHI", "1Q", "spread", "NO +3")], "+267 fair", 0.272),
    ("Parlay 2-leg Primetime Anchor (SF ML + CIN@WAS U55.0)", "CROSS_GAME", [
        ("SF ML", "game", "MIN@SF", "full_game", "moneyline", "SF ML"),
        ("CIN@WAS U55.0", "pending", "", "", "", "")], "-119 fair", 0.544),
    ("Parlay 2-leg RB/TE Workhorse Over", "CROSS_GAME", [
        ("McBride O49.5 rec yds", "stat", "Trey McBride", "ARI", "rec_yds", "OVER", 49.5),
        ("Hubbard O0.5 anytime TD", "stat", "Chuba Hubbard", "CAR", "anytime_td", "OVER", 0.5)], "-105 fair", 0.512),
    ("SGP MIN@SF Debiased SNF 3-leg (SF ML + Cousins U231.5 + Jefferson U86.5)", "MIN@SF", [
        ("SF ML", "game", "MIN@SF", "full_game", "moneyline", "SF ML"),
        ("Cousins U231.5 pass yds", "stat", "Kirk Cousins", "MIN", "pass_yds", "UNDER", 231.5),
        ("Jefferson U86.5 rec yds", "stat", "Justin Jefferson", "MIN", "rec_yds", "UNDER", 86.5)], "n/a", None),
]
parlay_counts: Counter = Counter()
for name, mu, legs, fair, jp in PARLAYS:
    res_legs, texts = [], []
    for leg in legs:
        label, kind, *args = leg
        if kind == "pending":
            r = "PENDING"
        else:
            r = leg_res(kind, *args)
        res_legs.append(r)
        texts.append(f"{label} [{r}]")
    if any(r == "L" for r in res_legs):
        outcome, code = "LOST", "PARLAY_LOST"
    elif any(r == "PENDING" for r in res_legs):
        outcome, code = "PENDING", "PARLAY_PENDING"
    elif all(r in ("W", "P") for r in res_legs):
        outcome, code = "WON", "PARLAY_WON"
    else:
        outcome, code = "PUSHED", "PARLAY_WON"
    nwin = res_legs.count("W")
    parlay_counts[outcome] += 1
    first_loss = next((t for t, r in zip(texts, res_legs) if r == "L"), None)
    why = (f"{outcome}: legs {nwin}/{len(legs)} hit: " + "; ".join(texts) + ". "
           + (f"First failed leg: {first_loss}. " if first_loss else "")
           + (GAME_NARRATIVE.get(mu, "Cross-game ticket across the Sunday slate.") if mu != "CROSS_GAME" else "Cross-game ticket; one leg decides it."))
    add(date_ct="2026-11-22", slate_window=("SNF_MNF" if "CIN@WAS" in name else ("SNF" if mu == "MIN@SF" else "SUNDAY_MULTI")),
        card_group="OFFICIAL_PARLAY_SGP", official_action_type="PARLAY_OR_SGP_TICKET",
        matchup=mu, entity_or_player=name, period_or_scope="multi_leg", market="parlay", selection=" + ".join(l[0] for l in legs),
        direction="MULTI", line="", gse_projection=f"joint p={jp}" if jp else "n/a", model_prob=jp, market_fair_prob="",
        edge="", confidence="", units_staked="n/a (stake not recorded)", actual_stat_or_score=f"{nwin}/{len(legs)} legs",
        outcome=outcome, unit_pnl=0.0, archetype_code=code, why_it_won_or_lost=why,
        extra_test=f"fair price {fair}; ticket stake not recorded so unit P&L is excluded")

# ----------------------------------------------------------------------------------------------
# E. Cycle 17.0 sealed MNF picks (superseded) + Cycle 17.1 MNF card (pending)
# ----------------------------------------------------------------------------------------------
for ent, mk, sel, line, conf, edge in (
    ("Chig Okonkwo", "rec_yds", "UNDER 43.5", 43.5, "54/100", 0.0445),
    ("Jayden Daniels", "rush_yds", "UNDER 41.5", 41.5, "54/100", 0.0397),
    ("Antonio Williams", "receptions", "UNDER 3.5", 3.5, "56/100", 0.0396),
    ("Chase Brown", "rec_yds", "UNDER 26.5", 26.5, "53/100", 0.0316),
):
    add(date_ct="2026-11-23", slate_window="MNF", card_group="MNF_CYCLE17_0_SEALED_SUPERSEDED_PENDING",
        official_action_type="SEALED_SNIPER_CARD_SUPERSEDED", matchup="CIN@WAS", entity_or_player=ent,
        period_or_scope="full_game", market=mk, selection=sel, direction="UNDER", line=line, confidence=conf,
        edge=edge, units_staked="0.5u-0.75u", actual_stat_or_score="pending (MNF 7:15 PM CT)", outcome="PENDING",
        unit_pnl=0.0, archetype_code="MNF_PENDING", why_it_won_or_lost="Cycle 17.0 sealed card; superseded this afternoon by the Cycle 17.1 card (the old commitment stays in git history).",
        what_is_the_fix="Superseded by Cycle 17.1 card (structural guards added).", what_was_tested_to_verify_fix="n/a (pending)",
        lesson_learned="n/a (pending)", gap_closed_status=ST_PENDING)
for s in MNF171.get("sniper_card", []):
    toks = s["selection"].rsplit(" ", 2)
    add(date_ct="2026-11-23", slate_window="MNF", card_group="MNF_CYCLE17_1_CALIBRATED_PENDING",
        official_action_type="SEALED_SNIPER_CARD_PLAY", matchup="CIN@WAS", entity_or_player=s["selection"].split(" UNDER")[0].split(" OVER")[0],
        period_or_scope="full_game", market=s["market"].lower(), selection=s["selection"],
        direction=("UNDER" if "UNDER" in s["selection"] else "OVER"), line=s.get("lockLine"), confidence=s.get("confidence"),
        edge=s.get("edge"), units_staked=s.get("units"), actual_stat_or_score="pending (MNF 7:15 PM CT)", outcome="PENDING",
        unit_pnl=0.0, archetype_code="MNF_PENDING", why_it_won_or_lost="Cycle 17.1 calibrated card (all structural guards applied); graded after the final.",
        what_is_the_fix="n/a (pending)", what_was_tested_to_verify_fix="n/a (pending)", lesson_learned="n/a (pending)",
        gap_closed_status=ST_PENDING)

# ----------------------------------------------------------------------------------------------
# F. TNF call sheet model leans (official action: PASS on all 77 families -> unstaked)
# ----------------------------------------------------------------------------------------------
PBP = pd.read_parquet(REPO / "data" / "nflverse" / "pbp_2026_w1_w11.parquet")
TNF = PBP[(PBP["week"] == 11) & (PBP["away_team"] == "IND") & (PBP["home_team"] == "HOU")].copy()


def abbrev_key(full: str) -> str:
    parts = [p for p in full.replace(".", ". ").split() if p]
    return norm_player(f"{parts[0][0]}.{parts[-1]}") if len(parts) >= 2 else norm_player(full)


def period_df(per: str) -> pd.DataFrame:
    if per == "1Q":
        return TNF[TNF["qtr"] == 1]
    if per == "1H":
        return TNF[TNF["game_half"] == "Half1"]
    return TNF


def pbp_player_stat(name: str, team: str, mkt: str, per: str) -> float:
    d = period_df(per)
    d = d[d["posteam"] == team]
    key = abbrev_key(name)

    def sel(col: str) -> pd.DataFrame:
        return d[d[col].fillna("").map(lambda v: norm_player(str(v)) == key)]

    pa, ru, rc = sel("passer_player_name"), sel("rusher_player_name"), sel("receiver_player_name")
    if mkt == "pass_yds":
        return float(pa["passing_yards"].fillna(0).sum())
    if mkt == "pass_tds":
        return float(pa["pass_touchdown"].fillna(0).sum())
    if mkt == "pass_comp":
        return float(pa["complete_pass"].fillna(0).sum())
    if mkt == "pass_att":
        return float(pa["pass_attempt"].fillna(0).sum())
    if mkt == "ints":
        return float(pa["interception"].fillna(0).sum())
    if mkt == "rush_yds":
        return float(ru["rushing_yards"].fillna(0).sum())
    if mkt == "rush_att":
        return float(ru["rush_attempt"].fillna(0).sum())
    if mkt == "pass_rush_yds":
        return float(pa["passing_yards"].fillna(0).sum() + ru["rushing_yards"].fillna(0).sum())
    if mkt == "rush_rec_yds":
        return float(ru["rushing_yards"].fillna(0).sum() + rc["receiving_yards"].fillna(0).sum())
    if mkt == "rec_yds":
        return float(rc["receiving_yards"].fillna(0).sum())
    if mkt == "receptions":
        return float(rc["complete_pass"].fillna(0).sum())
    if mkt == "long_comp":
        x = pa[pa["complete_pass"] == 1]["passing_yards"].dropna()
        return float(x.max()) if len(x) else 0.0
    if mkt == "long_rec":
        x = rc[rc["complete_pass"] == 1]["receiving_yards"].dropna()
        return float(x.max()) if len(x) else 0.0
    if mkt == "long_rush":
        x = ru[ru["rush_attempt"] == 1]["rushing_yards"].dropna()
        return float(x.max()) if len(x) else 0.0
    if mkt == "anytime_td":
        t = d[(d["touchdown"] == 1)]
        return float(t["td_player_name"].fillna("").map(lambda v: norm_player(str(v)) == key).sum())
    raise KeyError(mkt)


def player_involved(name: str, team: str) -> bool:
    d = TNF[TNF["posteam"] == team]
    key = abbrev_key(name)
    for c in ("passer_player_name", "rusher_player_name", "receiver_player_name"):
        if d[c].fillna("").map(lambda v: norm_player(str(v)) == key).any():
            return True
    return False


def quarter_scores() -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    prev_h = prev_a = 0.0
    for q in (1, 2, 3, 4):
        sub = TNF[TNF["qtr"] == q]
        h = float(sub["total_home_score"].iloc[-1]) if len(sub) else prev_h
        a = float(sub["total_away_score"].iloc[-1]) if len(sub) else prev_a
        out[f"Q{q}"] = {"HOU": h - prev_h, "IND": a - prev_a}
        prev_h, prev_a = h, a
    out["1H"] = {"HOU": out["Q1"]["HOU"] + out["Q2"]["HOU"], "IND": out["Q1"]["IND"] + out["Q2"]["IND"]}
    out["FULL"] = {"HOU": prev_h, "IND": prev_a}
    return out


QS = quarter_scores()
TD_COUNT = {t: int(((TNF["touchdown"] == 1) & (TNF["td_team"] == t)).sum()) for t in ("HOU", "IND")}

ESPN: dict[tuple[str, str], dict[str, float]] = {}
ESPN_OK = False
try:
    url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=401873066"
    box = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=12).read().decode("utf-8"))
    for tm_b in box.get("boxscore", {}).get("players", []):
        t_ab = tm_b["team"]["abbreviation"]
        for cat in tm_b.get("statistics", []):
            if cat.get("name") != "defensive":
                continue
            labels = cat["labels"]
            for ath in cat.get("athletes", []):
                vals = dict(zip(labels, ath["stats"]))
                ESPN[(norm_player(ath["athlete"]["displayName"]), t_ab)] = {
                    "tot": float(vals.get("TOT", 0)), "solo": float(vals.get("SOLO", 0)), "sacks": float(vals.get("SACKS", 0)),
                }
    ESPN_OK = bool(ESPN)
except Exception:
    ESPN_OK = False


def side_result(actual: float, line: float, direction: str) -> str:
    if actual == line:
        return "PUSHED"
    return "WON" if ((actual > line) if direction == "OVER" else (actual < line)) else "LOST"


def tnf_add(entity: str, team: str, per: str, market: str, selection: str, direction: str, line: Any,
            proj: Any, prob: Any, conf: Any, outcome: str, actual_txt: str, extra: str = "") -> None:
    code = "TNF_LEAN_WON" if outcome == "WON" else ("TNF_LEAN_LOST" if outcome == "LOST" else "TNF_LEAN_WON")
    if outcome == "LOST" and market in ("pass_yds", "pass_comp", "pass_att", "pass_tds", "pass_rush_yds") and team == "HOU":
        code = "TNF_SCRIPT_LEAD"
    if outcome == "LOST" and team == "IND":
        code = "TNF_TRAIL_COLLAPSE"
    why = (f"{outcome} (unstaked model lean): {selection}: actual {actual_txt} vs line {line}, GSE projection {proj}. "
           f"Final HOU 26 - IND 3 (HOU led 7-3 after Q1, 17-3 at half, 26-3 after Q3); Montgomery 26 carries for 107y, Stroud 21/28 for 194y 3 TD 1 INT, "
           f"Jones 12/29 for 144y 0 TD 1 INT, Shrader 1/3 FG. {extra}")
    add(date_ct="2026-11-19", slate_window="TNF", card_group="TNF_CALL_SHEET_MODEL_LEAN_PASS",
        official_action_type="STAGE5_PASS_MODEL_LEAN", matchup="IND@HOU", entity_or_player=entity, team=team,
        period_or_scope=per, market=market, selection=selection, direction=direction, line=line,
        gse_projection=proj, model_prob=prob, confidence=conf, units_staked="0u (official PASS)",
        actual_stat_or_score=actual_txt, outcome=outcome, unit_pnl=0.0, archetype_code=code, why_it_won_or_lost=why)


PLAYER_MKTS = [
    ("1st half total passing yards", "pass_yds", "1H"), ("1st quarter total passing yards", "pass_yds", "1Q"),
    ("total passing + rushing yards", "pass_rush_yds", "FULL"), ("total passing yards", "pass_yds", "FULL"),
    ("total passing touchdowns", "pass_tds", "FULL"), ("total pass completions", "pass_comp", "FULL"),
    ("total passing attempts", "pass_att", "FULL"), ("total passing interceptions", "ints", "FULL"),
    ("total rushing yards (qb)", "rush_yds", "FULL"), ("total carries (qb)", "rush_att", "FULL"),
    ("longest passing completion", "long_comp", "FULL"),
    ("rush + rec yards", "rush_rec_yds", "FULL"),
    ("1q rushing yards", "rush_yds", "1Q"), ("1h rushing yards", "rush_yds", "1H"),
    ("1q receiving yards", "rec_yds", "1Q"), ("1h receiving yards", "rec_yds", "1H"),
    ("total rushing yards", "rush_yds", "FULL"), ("total carries", "rush_att", "FULL"),
    ("total receiving yards", "rec_yds", "FULL"), ("total receptions", "receptions", "FULL"),
]


def classify_player_market(label: str) -> tuple[str, str] | None:
    low = label.lower().replace("`", "").strip()
    for key, mkt, per in PLAYER_MKTS:
        if low.startswith(key):
            return mkt, per
    return None


def parse_cells(line: str) -> list[str]:
    return [c.strip().strip("`").replace("`", "") for c in line.strip().strip("|").split("|")]


sheet = TNF_SHEET.read_text(encoding="utf-8") if TNF_SHEET.exists() else ""
pm_re = re.compile(r"^(.*?)\s*\((\w+)\)(\*?)$")

# F1: 1.1 six main lines
for ln in sheet.splitlines():
    c = parse_cells(ln) if ln.startswith("|") else []
    if len(c) >= 10 and c[0] in ("Spread", "Total", "Moneyline") and c[1] not in ("Selection",):
        mk, sel = c[0], c[1]
        full = QS["FULL"]
        if mk == "Spread":
            tm, lnv = sel.split()[0], float(sel.split()[1])
            marg = (full["HOU"] - full["IND"]) if tm == "HOU" else (full["IND"] - full["HOU"])
            r = "PUSHED" if marg + lnv == 0 else ("WON" if marg + lnv > 0 else "LOST")
            tnf_add("GAME", "HOU" if tm == "HOU" else "IND", "full_game", "spread", f"{sel} (Stage 5 {c[8]})", "SPREAD", lnv,
                    f"post-sim p={c[4]}", c[4], c[7], r, f"margin {marg:+g} (HOU 26 - IND 3)")
        elif mk == "Total":
            dr, lnv = sel.split()[0].upper(), float(sel.split()[1])
            tot = full["HOU"] + full["IND"]
            r = side_result(tot, lnv, dr)
            tnf_add("GAME", "", "full_game", "total", f"{sel} (Stage 5 {c[8]})", dr, lnv, f"post-sim p={c[4]}", c[4], c[7], r, f"total {tot:g}")
        else:
            tm = sel.split()[0]
            d = (full["HOU"] - full["IND"]) if tm == "HOU" else (full["IND"] - full["HOU"])
            r = "WON" if d > 0 else ("PUSHED" if d == 0 else "LOST")
            tnf_add("GAME", tm, "full_game", "moneyline", f"{sel} (Stage 5 {c[8]})", "ML", "", f"post-sim p={c[4]}", c[4], c[7], r, f"margin {d:+g}")

# F2: 2.1 quarter/half/team tables and F3: 2.2-2.4 player tables
period_key = {"1st quarter": "Q1", "2nd quarter": "Q2", "3rd quarter": "Q3", "4th quarter": "Q4", "1st half": "1H"}
for ln in sheet.splitlines():
    if not ln.startswith("|"):
        continue
    c = parse_cells(ln)
    if len(c) == 11 and c[0] not in ("Market",) and not c[0].startswith("---"):
        mname, who, line_s, simm, p50, lean, wp, _wl, conf, _play, _verdict = c
        low = mname.lower()
        try:
            lnv = float(line_s) if line_s not in ("None", "") else None
        except ValueError:
            lnv = None
        if low.startswith("will there be overtime"):
            r = "WON"  # lean NO overtime; game finished in regulation
            tnf_add("GAME", "", "full_game", "overtime", "Will there be overtime? NO", "NO", "", simm, wp, conf, r, "no overtime")
            continue
        if low.startswith("team total touchdowns"):
            tdc = TD_COUNT[who]
            dr = lean.split()[0].upper()
            tnf_add(f"{who} team", who, "full_game", "team_total_tds", f"{who} {lean}", dr, lnv, simm, wp, conf, side_result(tdc, lnv, dr), f"{tdc} TDs")
            continue
        if low.startswith("team 1st half total points"):
            pts = QS["1H"][who]
            dr = lean.split()[0].upper()
            tnf_add(f"{who} team", who, "1H", "team_total_points_1h", f"{who} 1H {lean}", dr, lnv, simm, wp, conf, side_result(pts, lnv, dr), f"{pts:g} first-half points")
            continue
        if low.startswith("team total points"):
            pts = QS["FULL"][who]
            dr = lean.split()[0].upper()
            tnf_add(f"{who} team", who, "full_game", "team_total_points", f"{who} {lean}", dr, lnv, simm, wp, conf, side_result(pts, lnv, dr), f"{pts:g} points")
            continue
        per = next((v for k, v in period_key.items() if low.startswith(k)), None)
        if per:
            hou, ind = QS[per]["HOU"], QS[per]["IND"]
            if "spread" in low:
                m_ = re.search(r"\((\w+)\s*([+-][\d.]+)\)", lean)
                tm, lv = m_.group(1), float(m_.group(2))
                marg = (hou - ind) if tm == "HOU" else (ind - hou)
                r = "PUSHED" if marg + lv == 0 else ("WON" if marg + lv > 0 else "LOST")
                tnf_add("GAME", tm, per, "period_spread", f"{per} {tm} {lv:+g}", "SPREAD", lv, simm, wp, conf, r, f"{per} HOU {hou:g} - IND {ind:g}")
            elif "total" in low:
                dr = lean.split()[0].upper()
                tnf_add("GAME", "", per, "period_total", f"{per} {lean}", dr, lnv, simm, wp, conf, side_result(hou + ind, lnv, dr), f"{per} total {hou + ind:g}")
            elif "moneyline" in low:
                tm = lean.split()[0]
                d = (hou - ind) if tm == "HOU" else (ind - hou)
                r = "WON" if d > 0 else ("PUSHED" if d == 0 else "LOST")
                tnf_add("GAME", tm, per, "period_moneyline", f"{per} {tm} ML", "ML", "", simm, wp, conf, r, f"{per} HOU {hou:g} - IND {ind:g}")
            continue
    if len(c) == 9 and c[0] not in ("Market",) and not c[0].startswith("---"):
        mname, who, line_s, simm, p50, lean, wp, conf, _play = c
        cm = classify_player_market(mname)
        pm = pm_re.match(who)
        if not cm or not pm:
            continue
        mkt, per = cm
        name, team = pm.group(1).strip(), pm.group(2)
        try:
            lnv = float(line_s)
        except ValueError:
            continue
        dr = lean.split()[0].upper()
        if dr not in ("OVER", "UNDER"):
            continue
        try:
            actual = pbp_player_stat(name, team, mkt, "FULL" if per == "FULL" else per)
        except KeyError:
            continue
        inv = player_involved(name, team)
        extra = "" if inv else "No PBP involvement for this player (possible DNP: would be void at a book). "
        tnf_add(name, team, "full_game" if per == "FULL" else per, mkt, f"{name} {mname} {lean} {lnv:g}", dr, lnv, simm, wp, conf,
                side_result(actual, lnv, dr), f"{actual:g}", extra)

# F4: section 2.5 bullets (kicking, IDP, longest plays, anytime TD)
kick_seg = re.compile(r"`(Total FGs|Kicking Pts|PATs)` \(`([\d.]+)`\): mean `([\d.]+)`[^>]*-> `(OVER|UNDER)` `([\d.]+)%` \(`(\d+)/100`")
idp_seg = re.compile(r"`(Sacks|Tackles\+Assists|Solo Tackles|Assists) ([\d.]+)` mean `([\d.]+)`(?: \(`p50=[\d.]+`\))? -> `(OVER|UNDER)` `([\d.]+)%` \(`(\d+)/100`")
long_seg = re.compile(r"`([A-Za-z.' -]+)` \(`([\d.]+)`, mean `([\d.]+)`, `([\d.]+)%`, `(\d+)/100`")
cur_section = ""
for ln in sheet.splitlines():
    s = ln.strip()
    if s.startswith("- **Kicking Suite"):
        cur_section = "kick"
    elif s.startswith("- **Defense / IDP Sacks") or s.startswith("- **Defense / IDP Tackles"):
        cur_section = "idp"
    elif s.startswith("- **Longest Plays"):
        cur_section = "long"
    elif s.startswith("- **Touchdown Scorer"):
        cur_section = "td"
    elif s.startswith("###") or s.startswith("## "):
        cur_section = ""
    if cur_section == "kick":
        pmk = re.match(r"-\s+`(.+?) \((\w+)\)`:", s)
        if pmk:
            name, team = pmk.group(1), pmk.group(2)
            fgs = 1.0 if team == "HOU" else 1.0
            d = TNF[(TNF["posteam"] == team)]
            fg_made = float((d["field_goal_result"] == "made").sum())
            xp = float((d["extra_point_result"] == "good").sum())
            pts = 3 * fg_made + xp
            for mk_name, lnv, simm, dr, wp, conf in kick_seg.findall(s):
                act_v = {"Total FGs": fg_made, "Kicking Pts": pts, "PATs": xp}[mk_name]
                lnf = float(lnv)
                tnf_add(name, team, "full_game", {"Total FGs": "fg_made", "Kicking Pts": "kicking_points", "PATs": "xp_made"}[mk_name],
                        f"{name} {mk_name} {dr} {lnf:g}", dr, lnf, simm, wp, conf, side_result(act_v, lnf, dr), f"{act_v:g}")
    if cur_section == "idp":
        pmk = re.match(r"-\s+`(.+?) \((\w+)\)`:", s)
        if pmk:
            name, team = pmk.group(1), pmk.group(2)
            e = ESPN.get((norm_player(name), team))
            for mk_name, lnv, simm, dr, wp, conf in idp_seg.findall(s):
                lnf = float(lnv)
                if e is None:
                    continue
                act_v = {"Sacks": e["sacks"], "Tackles+Assists": e["tot"], "Solo Tackles": e["solo"], "Assists": e["tot"] - e["solo"]}[mk_name]
                tnf_add(name, team, "full_game", {"Sacks": "sacks", "Tackles+Assists": "tackles_plus_assists", "Solo Tackles": "solo_tackles", "Assists": "assisted_tackles"}[mk_name],
                        f"{name} {mk_name} {dr} {lnf:g}", dr, lnf, simm, wp, conf, side_result(act_v, lnf, dr), f"{act_v:g} (ESPN boxscore)")
    if cur_section == "idp" and s.startswith("- `") is False:
        pass
for blk in re.finditer(r"- `Longest (Reception|Rush) (OVER|UNDER) Leans?`: (.+)", sheet):
    kind, dr, rest = blk.group(1), blk.group(2), blk.group(3)
    for nm, lnv, simm, wp, conf in long_seg.findall(rest):
        nm = nm.strip()
        team = "HOU" if nm in ("Tank Dell", "Kayshon Boutte", "Nico Collins", "David Montgomery", "C.J. Stroud") else "IND"
        act_v = pbp_player_stat(nm, team, "long_rec" if kind == "Reception" else "long_rush", "FULL")
        lnf = float(lnv)
        tnf_add(nm, team, "full_game", "longest_reception" if kind == "Reception" else "longest_rush",
                f"{nm} Longest {kind} {dr} {lnf:g}", dr, lnf, simm, wp, conf, side_result(act_v, lnf, dr), f"{act_v:g} yds")
tdm = re.search(r"David Montgomery \(HOU\)`: `Anytime TD ([\d.]+)%` \(`(\d+)/100` OVER", sheet)
if tdm:
    act_v = pbp_player_stat("David Montgomery", "HOU", "anytime_td", "FULL")
    tnf_add("David Montgomery", "HOU", "full_game", "anytime_td", "David Montgomery Anytime TD OVER 0.5", "OVER", 0.5,
            "model p=66.05%", tdm.group(1), f"{tdm.group(2)}/100", side_result(act_v, 0.5, "OVER"), f"{act_v:g} TDs")

# ----------------------------------------------------------------------------------------------
# G. Write CSV, totals, report
# ----------------------------------------------------------------------------------------------
OUT_DIR.mkdir(parents=True, exist_ok=True)
with LEDGER.open("w", encoding="ascii", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLUMNS)
    w.writeheader()
    w.writerows(_rows)

df = pd.DataFrame(_rows)
df["units_f"] = df["units_staked"].map(lambda x: units_to_float(x) if str(x).endswith("u") or str(x)[:1].isdigit() else 0.0)
df["pnl_f"] = pd.to_numeric(df["unit_pnl"], errors="coerce").fillna(0.0)


def tier(conf: Any) -> str:
    m = re.match(r"(\d+)", str(conf or ""))
    if not m:
        return "n/a"
    v = int(m.group(1))
    return "80+" if v >= 80 else "70-79" if v >= 70 else "60-69" if v >= 60 else "<60"


df["conf_tier"] = df["confidence"].map(tier)
OUTCOMES = ["WON", "LOST", "PUSHED", "VOID", "PENDING"]


def agg(sub: pd.DataFrame) -> dict[str, Any]:
    c = Counter(sub["outcome"])
    w_, l_ = c.get("WON", 0), c.get("LOST", 0)
    graded_units = float(sub[sub["outcome"].isin(["WON", "LOST", "PUSHED"])]["units_f"].sum())
    return {"won": w_, "lost": l_, "pushed": c.get("PUSHED", 0), "void": c.get("VOID", 0), "pending": c.get("PENDING", 0),
            "win_pct": round(100.0 * w_ / (w_ + l_), 1) if (w_ + l_) else "", "units_staked": round(graded_units, 2),
            "net_units": round(float(sub["pnl_f"].sum()), 2)}


summary_rows: list[dict[str, Any]] = []


def add_sum(scope: str, key: str, value: str, sub: pd.DataFrame, note: str = "") -> None:
    if len(sub) == 0:
        return
    summary_rows.append({"scope": scope, "slice": key, "value": value, **agg(sub), "note": note})


staked = df[df["card_group"].isin(["OFFICIAL_SUN_PERIOD", "OFFICIAL_SUN_PROP"])]
actionable = df[df["card_group"].isin(["OFFICIAL_SUN_PERIOD", "OFFICIAL_SUN_PROP", "LIVE_DEBIASED_SNF_CARD", "OFFICIAL_PARLAY_SGP"])]
add_sum("TOTAL", "weekend_actionable_all", "OFFICIAL_SUN_PERIOD + OFFICIAL_SUN_PROP + LIVE_DEBIASED_SNF_CARD + OFFICIAL_PARLAY_SGP", actionable,
        "parlay unit P&L excluded (stake not recorded); flat -110 assumed on official plays")
add_sum("TOTAL", "official_sunday_staked", "OFFICIAL_SUN_PERIOD + OFFICIAL_SUN_PROP", staked)
add_sum("TOTAL", "tnf_model_leans_unstaked", "TNF_CALL_SHEET_MODEL_LEAN_PASS", df[df["card_group"] == "TNF_CALL_SHEET_MODEL_LEAN_PASS"], "official action was PASS (zero units at risk)")
for grp in sorted(df["card_group"].unique()):
    add_sum("CARD_GROUP", "card_group", grp, df[df["card_group"] == grp])
for win in sorted(df["slate_window"].unique()):
    add_sum("WINDOW_OFFICIAL", "slate_window", win, staked[staked["slate_window"] == win])
for per in sorted(staked["period_or_scope"].unique()):
    add_sum("PERIOD_OFFICIAL", "period_or_scope", per, staked[staked["period_or_scope"] == per])
for mk in sorted(staked["market"].unique()):
    add_sum("MARKET_OFFICIAL", "market", mk, staked[staked["market"] == mk])
for dr in sorted(staked["direction"].unique()):
    add_sum("DIRECTION_OFFICIAL", "direction", dr, staked[staked["direction"] == dr])
for tr in ("80+", "70-79", "60-69", "<60"):
    add_sum("CONFIDENCE_TIER_OFFICIAL", "confidence_tier", tr, staked[staked["conf_tier"] == tr])
for ar in sorted(df["archetype_code"].unique()):
    add_sum("ARCHETYPE", "archetype_code", ar, df[df["archetype_code"] == ar])
c16, c17 = CMP["cycle16_baseline"], CMP["cycle17_oos"]
c17b = CMP["cycle17_oos_full_board"]
replay_rows = [
    ("cycle16_actual_card", "Cycle 16 frozen card (harness: ML ties = loss)", c16["periods"]["overall"], c16["props"]["overall"]),
    ("cycle17_0_replay_card", "Cycle 17.0 OOS replay card (before this fix)", {"wins": 0, "losses": 0, "pushes": 0}, {"wins": 21, "losses": 23}),
    ("cycle17_1_replay_card", "Cycle 17.1 OOS replay card (after guards + calibration)", c17["periods"]["overall"], c17["props"]["overall"]),
    ("cycle17_1_replay_full_board", "Cycle 17.1 full 427-prop board (un-gated, calibration audit)", c17b["periods"]["overall"], c17b["props"]["overall"]),
]
for key, label, per_o, prop_o in replay_rows:
    summary_rows.append({"scope": "ENGINE_VERSION_REPLAY", "slice": key, "value": label, "won": prop_o.get("wins", 0), "lost": prop_o.get("losses", 0),
                         "pushed": 0, "void": 0, "pending": 0,
                         "win_pct": round(100.0 * prop_o.get("wins", 0) / max(1, prop_o.get("wins", 0) + prop_o.get("losses", 0)), 1),
                         "units_staked": "", "net_units": "",
                         "note": f"PROPS; period plays W-L-P {per_o.get('wins', 0)}-{per_o.get('losses', 0)}-{per_o.get('pushes', 0)}"})
for k, label in (("rush_yds", "rush_yds signed bias"), ("fg_made", "fg_made signed bias")):
    summary_rows.append({"scope": "CALIBRATION", "slice": label, "value": f"cycle16={c16['props']['by_market'][k]['signed_bias']} -> cycle17.1_full_board={c17b['props']['by_market'][k]['signed_bias']}",
                         "won": "", "lost": "", "pushed": "", "void": "", "pending": "", "win_pct": "", "units_staked": "", "net_units": "", "note": "lower absolute bias is better"})
for k, label in (("iqr_coverage_pct", "IQR coverage (target 0.50)"), ("range_80_pct", "80% range coverage (target 0.80)"), ("realized_ece_4bin", "realized ECE 4-bin")):
    summary_rows.append({"scope": "CALIBRATION", "slice": label, "value": f"cycle16={c16['props'][k]} -> cycle17.1_full_board={c17b['props'][k]}",
                         "won": "", "lost": "", "pushed": "", "void": "", "pending": "", "win_pct": "", "units_staked": "", "net_units": "", "note": ""})
SUM_COLS = ["scope", "slice", "value", "won", "lost", "pushed", "void", "pending", "win_pct", "units_staked", "net_units", "note"]
with SUMMARY.open("w", encoding="ascii", newline="") as f:
    w = csv.DictWriter(f, fieldnames=SUM_COLS)
    w.writeheader()
    for r in summary_rows:
        w.writerow({k: ascii_clean(r.get(k, "")) for k in SUM_COLS})

# markdown report
def line_for(label: str, sub: pd.DataFrame) -> str:
    a = agg(sub)
    return f"| {label} | {a['won']} | {a['lost']} | {a['pushed']} | {a['void']} | {a['pending']} | {a['win_pct']} | {a['net_units']} |"


md: list[str] = []
md.append("# Week 11 Weekend: Every Pick Graded, Why, Fix, Tests, Lessons, Gaps (2026-11-23)\n")
md.append(f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}. Ledger: `{LEDGER.name}` ({len(df)} rows). Pure ASCII. MNF is PENDING.\n")
md.append("## Total win / loss\n")
md.append("| Slice | W | L | P | Void | Pending | Win % | Net units (flat -110) |\n|---|---:|---:|---:|---:|---:|---:|---:|")
for lab, sub in (
    ("OFFICIAL SUNDAY STAKED (periods + props)", staked),
    ("  Sunday period plays", df[df["card_group"] == "OFFICIAL_SUN_PERIOD"]),
    ("  Sunday player props", df[df["card_group"] == "OFFICIAL_SUN_PROP"]),
    ("LIVE debiased SNF card", df[df["card_group"] == "LIVE_DEBIASED_SNF_CARD"]),
    ("Parlays / SGPs (9 tickets)", df[df["card_group"] == "OFFICIAL_PARLAY_SGP"]),
    ("WEEKEND ACTIONABLE (all of the above)", actionable),
    ("TNF model leans (official PASS, unstaked)", df[df["card_group"] == "TNF_CALL_SHEET_MODEL_LEAN_PASS"]),
    ("MNF (Cycle 16 + 17.0 + 17.1)", df[df["slate_window"].isin(["MNF", "SNF_MNF"]) & (df["outcome"] == "PENDING")]),
):
    md.append(line_for(lab, sub))
md.append("\n### Period plays by period / market / direction (official Sunday)\n")
md.append("| Slice | W | L | P | Void | Pending | Win % | Net units |\n|---|---:|---:|---:|---:|---:|---:|---:|")
per_df = df[df["card_group"] == "OFFICIAL_SUN_PERIOD"]
for key in ("full_game", "1H", "1Q"):
    md.append(line_for(f"period {key}", per_df[per_df["period_or_scope"] == key]))
for key in ("spread", "moneyline", "total"):
    md.append(line_for(f"market {key}", per_df[per_df["market"] == key]))
for key in ("OVER", "UNDER"):
    md.append(line_for(f"totals {key}", per_df[(per_df["market"] == "total") & (per_df["direction"] == key)]))
md.append("\n### Props by market / direction / tier (official Sunday)\n")
md.append("| Slice | W | L | P | Void | Pending | Win % | Net units |\n|---|---:|---:|---:|---:|---:|---:|---:|")
pr_df = df[df["card_group"] == "OFFICIAL_SUN_PROP"]
for key in sorted(pr_df["market"].unique()):
    md.append(line_for(f"market {key}", pr_df[pr_df["market"] == key]))
for key in ("OVER", "UNDER"):
    md.append(line_for(f"direction {key}", pr_df[pr_df["direction"] == key]))
for key in ("80+", "70-79", "60-69", "<60"):
    md.append(line_for(f"confidence {key}", pr_df[pr_df["conf_tier"] == key]))
md.append("\n## Engine versions on the same Nov 22 actuals\n")
md.append("| Version | Props W-L | Notes |\n|---|---|---|")
md.append(f"| Cycle 16 (frozen, as published) | {c16['props']['overall']['wins']}-{c16['props']['overall']['losses']} | rush_yds bias {c16['props']['by_market']['rush_yds']['signed_bias']}, IQR {c16['props']['iqr_coverage_pct']}, ECE {c16['props']['realized_ece_4bin']} |")
md.append("| Cycle 17.0 replay | 21-23 | before this work |")
md.append(f"| Cycle 17.1 replay card | {c17['props']['overall']['wins']}-{c17['props']['overall']['losses']} | tiny noisy sample (n={c17['props']['overall']['total']}) |")
md.append(f"| Cycle 17.1 full board | {c17b['props']['overall']['wins']}-{c17b['props']['overall']['losses']} | rush_yds bias {c17b['props']['by_market']['rush_yds']['signed_bias']}, IQR {c17b['props']['iqr_coverage_pct']}, R80 {c17b['props']['range_80_pct']}, ECE {c17b['props']['realized_ece_4bin']} |")
md.append("\n**Honest finding:** the full 427-prop board hits about 48.5% against Pinnacle fair lines. Calibration is now good (bias, IQR, R80, ECE), but the model has not shown an out-of-sample win-rate edge on props. Beating two-sided prop lines needs multi-week evidence, so those gaps are marked OPEN_MULTI_WEEK_EDGE_ACCUMULATION rather than CLOSED.\n")
md.append("## Root-cause archetypes: why it won/lost, fix, test, lesson, status\n")
md.append("| Archetype | W | L | P | Fix | Test | Lesson | Status |\n|---|---:|---:|---:|---|---|---|---|")
for code in sorted(df["archetype_code"].unique()):
    sub = df[df["archetype_code"] == code]
    a = agg(sub)
    fix, test, lesson, gap = ARCH.get(code, ("", "", "", ""))
    md.append(f"| {code} | {a['won']} | {a['lost']} | {a['pushed']} | {ascii_clean(fix)} | {ascii_clean(test)} | {ascii_clean(lesson)} | {gap} |")
md.append("\n## Tests added or run\n")
md.append("- `tests/models/test_weekend_postmortem_fixes_2026_11_23.py` (guards, calibration, healthy-usage, OOS invariants)\n- `tests/audit/test_week11_weekend_forensic_csv.py` (ledger schema, completeness, ASCII, reconciliation)\n- `tests/gates/test_sniper_stage5_conjunction_gate.py`, `tests/audit/test_multi_season_walkforward_harness.py`, `tests/models/test_accuracy_overhaul_models.py`\n")
md.append("## Grading notes\n")
md.append("- Period ML ties (MIN@SF 1Q 7-7) are graded PUSHED (two-way Pinnacle); the harness counted it as a loss, so the harness shows 28-34-2 and this ledger shows 28-33-3.\n"
          "- Props: Reggie Virgil (0 PBP plays) is VOID/DNP; Ja'Kobi Lane and Devin Duvernay were active with 0 catches and are WON. Harness total was 126-112; this ledger voids Virgil.\n"
          "- Official plays use a flat -110 assumption for P&L; live SNF plays use their quoted prices; parlays and TNF leans are excluded from unit P&L.\n"
          "- Pre-kickoff SNF kills are counterfactual rows and are excluded from totals.\n"
          f"- TNF leans: ESPN boxscore used for tackles and sacks ({'available' if ESPN_OK else 'UNAVAILABLE: those rows omitted'}); the 6 non-lean TD probabilities were not graded.\n")
REPORT.write_text("\n".join(md) + "\n", encoding="ascii", errors="ignore")

shutil.copyfile(LEDGER, DL_LEDGER)
shutil.copyfile(SUMMARY, DL_SUMMARY)
print(f"LEDGER_ROWS={len(df)} TNF_ROWS={int((df['card_group'] == 'TNF_CALL_SHEET_MODEL_LEAN_PASS').sum())} ESPN_OK={ESPN_OK}")
print(json.dumps({g: agg(df[df['card_group'] == g]) for g in sorted(df['card_group'].unique())}, indent=1))
print("ACTIONABLE", agg(actionable))
print("STAKED", agg(staked))
