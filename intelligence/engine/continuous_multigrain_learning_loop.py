"""Continuous multi-grain (snap -> play -> game) causal prediction and Empirical-Bayes learning loop.

Doctrines enforced:
- Causal pre-snap inference only: never inspects post-snap yards, outcomes, or post-play scores.
- Chromatic chronological snap/play grading from ESPN /summary drives or live play-by-play.
- Bounded idempotent Empirical-Bayes team posterior updates (+/- 0.08 delta cap, event_id dedup).
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MULTIGRAIN_PRIORS_PATH = (
    REPO_ROOT / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json"
)

PRIOR_STRENGTH_SNAPS = 80.0
PRIOR_STRENGTH_4TH = 12.0
MAX_ABS_POSTERIOR_DELTA = 0.08

_TEAM_ALIAS = {
    "WSH": "WAS",
    "LA": "LAR",
    "JAC": "JAX",
}


def _norm_team(tm: str) -> str:
    t = str(tm or "").strip().upper()
    return _TEAM_ALIAS.get(t, t)


def _sigmoid(x: float) -> float:
    x_c = max(-20.0, min(20.0, float(x)))
    return 1.0 / (1.0 + math.exp(-x_c))


def _clip_delta(val: float, cap: float = MAX_ABS_POSTERIOR_DELTA) -> float:
    return round(max(-cap, min(cap, float(val))), 6)


def _parse_clock_seconds_remaining(quarter: int, clock_display: str) -> float:
    q = max(1, min(5, int(quarter)))
    mins, secs = 7, 30
    parts = str(clock_display or "").strip().split(":")
    if len(parts) == 2:
        try:
            mins = max(0, int(parts[0]))
            secs = max(0, min(59, int(parts[1])))
        except Exception:
            mins, secs = 7, 30
    q_rem = mins * 60 + secs
    if q <= 4:
        return float((4 - q) * 900 + q_rem)
    return float(q_rem)


def predict_presnap_state_distribution(
    state: Dict[str, Any],
    *,
    team_posterior: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Predict causal pre-snap playcall, explosive, and disruption distributions.

    Uses strictly pre-snap observable features and ignores any future/outcome keys.
    """
    down = max(1, min(4, int(state.get("down") or 1)))
    ydstogo = max(1.0, min(40.0, float(state.get("ydstogo") or 10.0)))
    yardline_100 = max(1.0, min(99.0, float(state.get("yardline_100") or 75.0)))
    score_diff = max(-35.0, min(35.0, float(state.get("score_diff") or 0.0)))
    game_sec_rem = max(0.0, min(3600.0, float(state.get("game_seconds_remaining") or 1800.0)))
    is_dome = bool(state.get("is_dome", False))
    wind_mph = 0.0 if is_dome else max(0.0, float(state.get("wind_mph") or 0.0))
    precip = False if is_dome else bool(state.get("precipitation_active", False))

    tp = team_posterior or {}
    pass_delta = max(-MAX_ABS_POSTERIOR_DELTA, min(MAX_ABS_POSTERIOR_DELTA, float(tp.get("pass_rate_delta") or 0.0)))
    exp_delta = max(-MAX_ABS_POSTERIOR_DELTA, min(MAX_ABS_POSTERIOR_DELTA, float(tp.get("explosive_delta") or 0.0)))
    dis_delta = max(-MAX_ABS_POSTERIOR_DELTA, min(MAX_ABS_POSTERIOR_DELTA, float(tp.get("disruption_delta") or 0.0)))
    fourth_delta = max(
        -MAX_ABS_POSTERIOR_DELTA,
        min(MAX_ABS_POSTERIOR_DELTA, float(tp.get("fourth_down_aggression_delta") or 0.0)),
    )

    late_factor = max(0.0, (1200.0 - game_sec_rem) / 1200.0)
    wx_pass_pen = (0.22 if precip else 0.0) + max(0.0, wind_mph - 10.0) * 0.045

    pass_logit = (
        -0.18
        + 0.42 * (down - 1)
        + 0.55 * math.log1p(ydstogo / 3.0)
        - 0.032 * score_diff * (0.65 + 0.70 * late_factor)
        + (0.12 if yardline_100 <= 20.0 else 0.0)
        - wx_pass_pen
        + pass_delta * 4.0
    )
    p_pass_given_go = _sigmoid(pass_logit)

    if down < 4:
        p_punt = 0.0005
        p_fg = 0.0005
        go_prob = 1.0 - p_punt - p_fg
        p_pass = go_prob * p_pass_given_go
        p_rush = go_prob * (1.0 - p_pass_given_go)
    else:
        trailing_late = 1.0 if (score_diff < -3.0 and game_sec_rem <= 300.0) else 0.0
        very_late_desp = 1.0 if (score_diff <= -4.0 and game_sec_rem <= 150.0) else 0.0
        short_yd = max(0.0, (4.0 - ydstogo)) * 0.65
        go_logit = (
            -1.45
            + short_yd
            - 0.22 * max(0.0, ydstogo - 3.0)
            + 1.65 * trailing_late
            + 2.25 * very_late_desp
            + (0.55 if (28.0 <= yardline_100 <= 45.0) else (-0.45 if yardline_100 >= 60.0 else 0.0))
            + fourth_delta * 6.0
        )
        # Field goal vs punt when kicking
        fg_range_logit = (
            2.4
            - 0.22 * max(0.0, yardline_100 - 38.0)
            - (1.4 if (score_diff < -3.0 and game_sec_rem <= 120.0) else 0.0)
            - (0.35 if precip else 0.0)
            - max(0.0, wind_mph - 12.0) * 0.08
        )
        punt_logit = (
            0.35
            + 0.14 * max(0.0, yardline_100 - 40.0)
            + (1.2 if score_diff > 0.0 else 0.0)
        )
        max_l = max(go_logit, fg_range_logit, punt_logit)
        w_go = math.exp(go_logit - max_l)
        w_fg = math.exp(fg_range_logit - max_l) if yardline_100 <= 52.0 else 0.01
        w_punt = math.exp(punt_logit - max_l) if yardline_100 >= 30.0 else 0.02
        tot_w = w_go + w_fg + w_punt
        go_prob = w_go / tot_w
        p_fg = w_fg / tot_w
        p_punt = w_punt / tot_w
        p_pass = go_prob * p_pass_given_go
        p_rush = go_prob * (1.0 - p_pass_given_go)

    total_p = p_pass + p_rush + p_punt + p_fg
    p_pass /= total_p
    p_rush /= total_p
    p_punt /= total_p
    p_fg /= total_p

    # Conditional explosive & backfield disruption probabilities on scrimmage snap
    wx_exp_pen = (0.18 if precip else 0.0) + max(0.0, wind_mph - 10.0) * 0.035
    exp_logit = (
        -1.98
        + 0.48 * p_pass_given_go
        + (0.15 if down == 1 else 0.0)
        - 0.015 * max(0.0, 20.0 - yardline_100)
        - wx_exp_pen
        + exp_delta * 3.5
    )
    explosive_prob = max(0.02, min(0.45, go_prob * _sigmoid(exp_logit)))

    dis_logit = (
        -2.22
        + 0.55 * p_pass_given_go
        + 0.055 * max(0.0, ydstogo - 4.0)
        + (0.28 if down == 3 else 0.0)
        + dis_delta * 3.5
    )
    disruption_prob = max(0.02, min(0.45, go_prob * _sigmoid(dis_logit)))

    return {
        "playcall_probs": {
            "pass": round(p_pass, 6),
            "rush": round(p_rush, 6),
            "punt": round(p_punt, 6),
            "field_goal": round(p_fg, 6),
        },
        "pass_prob": round(p_pass, 6),
        "rush_prob": round(p_rush, 6),
        "go_for_it_prob": round(p_pass + p_rush, 6),
        "explosive_prob": round(explosive_prob, 6),
        "disruption_prob": round(disruption_prob, 6),
    }


def _classify_espn_play(play: Dict[str, Any]) -> Optional[Tuple[str, bool, bool]]:
    """Map an ESPN summary play to (actual_playcall, is_explosive, is_disruption).

    Returns None for administrative/non-scrimmage markers (timeouts, kickoffs, EOP).
    """
    ptype = str((play.get("type") or {}).get("text") or "").strip().lower()
    ptext = str(play.get("text") or "").strip().lower()
    yards = int(play.get("statYardage") or 0)
    is_scoring = bool(play.get("scoringPlay", False))

    skip_tokens = (
        "kickoff",
        "timeout",
        "end period",
        "end of half",
        "end of game",
        "two-minute",
        "coin toss",
        "extra point",
        "two-point",
    )
    if any(tok in ptype for tok in skip_tokens) and "touchdown" not in ptype:
        return None
    if not ptype and not ptext:
        return None

    if "punt" in ptype or (" punts " in f" {ptext} " and "field goal" not in ptype):
        return ("punt", False, False)
    if "field goal" in ptype or "field goal" in ptext:
        blocked = "blocked" in ptype or "blocked" in ptext
        return ("field_goal", False, blocked)
    if "sack" in ptype or "sacked" in ptext:
        return ("pass", False, True)
    if "interception" in ptype or "intercepted" in ptext:
        return ("pass", False, True)
    if "pass" in ptype or " pass " in f" {ptext} " or "scramble" in ptext:
        is_exp = (yards >= 12) or (is_scoring and yards >= 8)
        is_dis = ("fumble" in ptext or "fumble" in ptype) or ("sack" in ptext)
        return ("pass", is_exp, is_dis)
    if "rush" in ptype or "kneel" in ptype or any(
        tok in ptext for tok in (" up the middle", " left tackle", " right tackle", " left guard", " right guard", " left end", " right end", " scrambles")
    ):
        is_exp = (yards >= 10) or (is_scoring and yards >= 6)
        is_dis = (yards < 0 and "kneel" not in ptype) or ("fumble" in ptext)
        return ("rush", is_exp, is_dis)

    # Generic scrimmage fallback if down is 1..4 and offensive yards exist
    down_val = int((play.get("start") or {}).get("down") or 0)
    if down_val in (1, 2, 3, 4) and ("penalty" not in ptype):
        return ("rush", yards >= 10, yards < 0)
    return None


def _build_team_id_map(
    summary_payload: Dict[str, Any],
    *,
    home_team: str,
    away_team: str,
) -> Tuple[Dict[str, str], str, str]:
    id_map: Dict[str, str] = {}
    hm = _norm_team(home_team)
    aw = _norm_team(away_team)

    for comp in ((summary_payload.get("header") or {}).get("competitions") or []):
        for c in (comp.get("competitors") or []):
            tm = c.get("team") or {}
            ab = _norm_team(str(tm.get("abbreviation") or ""))
            tid = str(tm.get("id") or "")
            if tid and ab:
                id_map[tid] = ab
            if c.get("homeAway") == "home" and ab and not hm:
                hm = ab
            elif c.get("homeAway") == "away" and ab and not aw:
                aw = ab

    for btm in ((summary_payload.get("boxscore") or {}).get("teams") or []):
        tm = btm.get("team") or {}
        ab = _norm_team(str(tm.get("abbreviation") or ""))
        tid = str(tm.get("id") or "")
        if tid and ab:
            id_map[tid] = ab

    return id_map, aw, hm


def grade_completed_game_snaps_and_plays(
    event_id: str,
    summary_payload: Dict[str, Any],
    *,
    home_team: str = "",
    away_team: str = "",
    wind_mph: float = 0.0,
    precipitation_active: bool = False,
    is_dome: bool = False,
    team_priors: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Grade all scrimmage snaps chronologically from an ESPN /summary payload without hindsight."""
    id_map, aw_ab, hm_ab = _build_team_id_map(summary_payload, home_team=home_team, away_team=away_team)

    drives_obj = summary_payload.get("drives") or {}
    drives: List[Dict[str, Any]] = list(drives_obj.get("previous") or [])
    if isinstance(drives_obj.get("current"), dict) and drives_obj["current"]:
        drives.append(drives_obj["current"])

    pre_away_score = 0
    pre_home_score = 0

    by_team: Dict[str, Dict[str, float]] = {}
    by_quarter: Dict[str, Dict[str, float]] = {}
    samples: List[Dict[str, Any]] = []

    total_snaps = 0
    playcall_brier_sum = 0.0
    exp_brier_sum = 0.0
    dis_brier_sum = 0.0

    for drv in drives:
        drv_tm_obj = drv.get("team") or {}
        drv_ab = _norm_team(str(drv_tm_obj.get("abbreviation") or id_map.get(str(drv_tm_obj.get("id") or ""), "")))
        for play in (drv.get("plays") or []):
            # Always capture play end score AFTER grading so pre-snap state stays causal
            post_away = int(play.get("awayScore") if play.get("awayScore") is not None else pre_away_score)
            post_home = int(play.get("homeScore") if play.get("homeScore") is not None else pre_home_score)

            classified = _classify_espn_play(play)
            if classified is None:
                pre_away_score, pre_home_score = post_away, post_home
                continue

            actual_call, is_exp, is_dis = classified
            start = play.get("start") or {}
            start_tm_id = str((start.get("team") or {}).get("id") or "")
            offense = _norm_team(id_map.get(start_tm_id, drv_ab or ""))
            if not offense:
                pre_away_score, pre_home_score = post_away, post_home
                continue
            defense = hm_ab if offense == aw_ab else aw_ab

            qtr = int((play.get("period") or {}).get("number") or 1)
            clock_disp = str((play.get("clock") or {}).get("displayValue") or "7:30")
            down = max(1, min(4, int(start.get("down") or 1)))
            ydstogo = max(1.0, float(start.get("distance") or 10.0))
            yardline_100 = max(1.0, min(99.0, float(start.get("yardsToEndzone") or 75.0)))

            # Strictly pre-snap score differential from offense's perspective
            if offense == hm_ab:
                presnap_score_diff = pre_home_score - pre_away_score
            elif offense == aw_ab:
                presnap_score_diff = pre_away_score - pre_home_score
            else:
                presnap_score_diff = 0

            causal_state = {
                "offense": offense,
                "defense": defense,
                "quarter": qtr,
                "down": down,
                "ydstogo": ydstogo,
                "yardline_100": yardline_100,
                "score_diff": presnap_score_diff,
                "wind_mph": float(wind_mph),
                "precipitation_active": bool(precipitation_active),
                "is_dome": bool(is_dome),
                "game_seconds_remaining": _parse_clock_seconds_remaining(qtr, clock_disp),
            }
            tm_post = (team_priors or {}).get(offense) if isinstance(team_priors, dict) else None
            pred = predict_presnap_state_distribution(causal_state, team_posterior=tm_post)
            probs = pred["playcall_probs"]

            # Normalized 4-class Brier score in [0, 1]
            pc_brier = 0.5 * sum(
                (probs[cls] - (1.0 if actual_call == cls else 0.0)) ** 2
                for cls in ("pass", "rush", "punt", "field_goal")
            )
            e_brier = (pred["explosive_prob"] - (1.0 if is_exp else 0.0)) ** 2
            d_brier = (pred["disruption_prob"] - (1.0 if is_dis else 0.0)) ** 2

            total_snaps += 1
            playcall_brier_sum += pc_brier
            exp_brier_sum += e_brier
            dis_brier_sum += d_brier

            tm_acc = by_team.setdefault(
                offense,
                {
                    "snaps": 0,
                    "pass_actual": 0.0,
                    "pass_expected": 0.0,
                    "explosive_actual": 0.0,
                    "explosive_expected": 0.0,
                    "disruption_actual": 0.0,
                    "disruption_expected": 0.0,
                    "fourth_down_attempts": 0,
                    "fourth_down_go_actual": 0.0,
                    "fourth_down_go_expected": 0.0,
                    "brier_sum": 0.0,
                },
            )
            tm_acc["snaps"] += 1
            tm_acc["pass_actual"] += 1.0 if actual_call == "pass" else 0.0
            tm_acc["pass_expected"] += float(pred["pass_prob"])
            tm_acc["explosive_actual"] += 1.0 if is_exp else 0.0
            tm_acc["explosive_expected"] += float(pred["explosive_prob"])
            tm_acc["disruption_actual"] += 1.0 if is_dis else 0.0
            tm_acc["disruption_expected"] += float(pred["disruption_prob"])
            if down == 4:
                tm_acc["fourth_down_attempts"] += 1
                tm_acc["fourth_down_go_actual"] += 1.0 if actual_call in ("pass", "rush") else 0.0
                tm_acc["fourth_down_go_expected"] += float(pred["go_for_it_prob"])
            tm_acc["brier_sum"] += pc_brier

            qk = str(qtr)
            q_acc = by_quarter.setdefault(qk, {"snaps": 0, "brier_sum": 0.0})
            q_acc["snaps"] += 1
            q_acc["brier_sum"] += pc_brier

            if len(samples) < 25:
                samples.append(
                    {
                        "play_id": str(play.get("id") or play.get("sequenceNumber") or len(samples)),
                        "offense": offense,
                        "quarter": qtr,
                        "down": down,
                        "ydstogo": ydstogo,
                        "yardline_100": yardline_100,
                        "presnap_score_diff": presnap_score_diff,
                        "actual_playcall": actual_call,
                        "pred_pass_prob": pred["pass_prob"],
                        "explosive_actual": bool(is_exp),
                        "disruption_actual": bool(is_dis),
                    }
                )

            pre_away_score, pre_home_score = post_away, post_home

    by_team_out: Dict[str, Dict[str, Any]] = {}
    for tm, acc in sorted(by_team.items()):
        n_tm = max(1, int(acc["snaps"]))
        by_team_out[tm] = {
            "snaps": int(acc["snaps"]),
            "pass_actual": round(acc["pass_actual"], 4),
            "pass_expected": round(acc["pass_expected"], 4),
            "explosive_actual": round(acc["explosive_actual"], 4),
            "explosive_expected": round(acc["explosive_expected"], 4),
            "disruption_actual": round(acc["disruption_actual"], 4),
            "disruption_expected": round(acc["disruption_expected"], 4),
            "fourth_down_attempts": int(acc["fourth_down_attempts"]),
            "fourth_down_go_actual": round(acc["fourth_down_go_actual"], 4),
            "fourth_down_go_expected": round(acc["fourth_down_go_expected"], 4),
            "brier_sum": round(acc["brier_sum"], 6),
            "playcall_brier": round(acc["brier_sum"] / n_tm, 6),
        }

    by_quarter_out = {
        qk: {
            "snaps": int(acc["snaps"]),
            "snap_playcall_brier": round(acc["brier_sum"] / max(1, int(acc["snaps"])), 6),
        }
        for qk, acc in sorted(by_quarter.items())
    }

    denom = max(1, total_snaps)
    return {
        "schema": "gse.multigrain_snap_autopsy.v1",
        "event_id": str(event_id),
        "away_team": aw_ab,
        "home_team": hm_ab,
        "total_snaps_graded": total_snaps,
        "total_plays_graded": total_snaps,
        "snap_playcall_brier": round(playcall_brier_sum / denom, 6),
        "explosive_brier": round(exp_brier_sum / denom, 6),
        "disruption_brier": round(dis_brier_sum / denom, 6),
        "by_team": by_team_out,
        "by_quarter": by_quarter_out,
        "sample_snap_predictions": samples,
    }


def _recompute_team_posteriors(tm_row: Dict[str, Any]) -> None:
    snaps = float(tm_row.get("snaps_graded") or 0)
    f4_att = float(tm_row.get("fourth_down_attempts") or 0)
    mean_brier = float(tm_row.get("brier_sum") or 0.0) / max(1.0, snaps)

    tm_row["pass_rate_delta"] = _clip_delta(
        (float(tm_row.get("pass_actual_sum") or 0.0) - float(tm_row.get("pass_expected_sum") or 0.0))
        / (snaps + PRIOR_STRENGTH_SNAPS)
    )
    tm_row["explosive_delta"] = _clip_delta(
        (float(tm_row.get("explosive_actual_sum") or 0.0) - float(tm_row.get("explosive_expected_sum") or 0.0))
        / (snaps + PRIOR_STRENGTH_SNAPS)
    )
    tm_row["disruption_delta"] = _clip_delta(
        (float(tm_row.get("disruption_actual_sum") or 0.0) - float(tm_row.get("disruption_expected_sum") or 0.0))
        / (snaps + PRIOR_STRENGTH_SNAPS)
    )
    tm_row["fourth_down_aggression_delta"] = _clip_delta(
        (float(tm_row.get("fourth_down_go_actual_sum") or 0.0) - float(tm_row.get("fourth_down_go_expected_sum") or 0.0))
        / (f4_att + PRIOR_STRENGTH_4TH)
    )
    tm_row["mean_snap_playcall_brier"] = round(mean_brier, 6)
    tm_row["game_residual_shrinkage"] = _clip_delta((0.25 - mean_brier) * 0.20)


def update_multigrain_empirical_bayes_priors(
    priors_path: Path | str,
    game_autopsy: Dict[str, Any],
) -> Dict[str, Any]:
    """Idempotently update Empirical-Bayes snap/play/game team posteriors by event_id."""
    p = Path(priors_path)
    p.parent.mkdir(parents=True, exist_ok=True)

    if p.is_file():
        doc = json.loads(p.read_text(encoding="utf-8"))
    else:
        doc = {
            "schema": "gse.multigrain_snap_play_game_priors.v1",
            "updated_at_utc": "",
            "games_graded": 0,
            "total_snaps_graded": 0,
            "graded_event_ids": [],
            "teams": {},
        }

    ev_id = str(game_autopsy.get("event_id") or "").strip()
    graded_ids = [str(x) for x in (doc.get("graded_event_ids") or [])]
    if ev_id and ev_id in graded_ids:
        out = dict(doc)
        out["idempotent_skip"] = True
        return out

    snaps_game = int(game_autopsy.get("total_snaps_graded") or 0)
    if snaps_game <= 0:
        out = dict(doc)
        out["idempotent_skip"] = True
        return out

    if ev_id:
        graded_ids.append(ev_id)
    doc["graded_event_ids"] = graded_ids
    doc["games_graded"] = int(doc.get("games_graded") or 0) + 1
    doc["total_snaps_graded"] = int(doc.get("total_snaps_graded") or 0) + snaps_game
    doc["updated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    teams = doc.setdefault("teams", {})
    for tm_raw, stats in (game_autopsy.get("by_team") or {}).items():
        tm = _norm_team(tm_raw)
        tm_row = teams.setdefault(
            tm,
            {
                "games": 0,
                "snaps_graded": 0,
                "pass_actual_sum": 0.0,
                "pass_expected_sum": 0.0,
                "explosive_actual_sum": 0.0,
                "explosive_expected_sum": 0.0,
                "disruption_actual_sum": 0.0,
                "disruption_expected_sum": 0.0,
                "fourth_down_attempts": 0,
                "fourth_down_go_actual_sum": 0.0,
                "fourth_down_go_expected_sum": 0.0,
                "brier_sum": 0.0,
                "pass_rate_delta": 0.0,
                "explosive_delta": 0.0,
                "disruption_delta": 0.0,
                "fourth_down_aggression_delta": 0.0,
                "game_residual_shrinkage": 0.0,
                "mean_snap_playcall_brier": 0.0,
            },
        )
        tm_row["games"] = int(tm_row.get("games") or 0) + 1
        tm_row["snaps_graded"] = int(tm_row.get("snaps_graded") or 0) + int(stats.get("snaps") or 0)
        tm_row["pass_actual_sum"] = round(float(tm_row["pass_actual_sum"]) + float(stats.get("pass_actual") or 0.0), 4)
        tm_row["pass_expected_sum"] = round(float(tm_row["pass_expected_sum"]) + float(stats.get("pass_expected") or 0.0), 4)
        tm_row["explosive_actual_sum"] = round(float(tm_row["explosive_actual_sum"]) + float(stats.get("explosive_actual") or 0.0), 4)
        tm_row["explosive_expected_sum"] = round(float(tm_row["explosive_expected_sum"]) + float(stats.get("explosive_expected") or 0.0), 4)
        tm_row["disruption_actual_sum"] = round(float(tm_row["disruption_actual_sum"]) + float(stats.get("disruption_actual") or 0.0), 4)
        tm_row["disruption_expected_sum"] = round(float(tm_row["disruption_expected_sum"]) + float(stats.get("disruption_expected") or 0.0), 4)
        tm_row["fourth_down_attempts"] = int(tm_row["fourth_down_attempts"]) + int(stats.get("fourth_down_attempts") or 0)
        tm_row["fourth_down_go_actual_sum"] = round(float(tm_row["fourth_down_go_actual_sum"]) + float(stats.get("fourth_down_go_actual") or 0.0), 4)
        tm_row["fourth_down_go_expected_sum"] = round(float(tm_row["fourth_down_go_expected_sum"]) + float(stats.get("fourth_down_go_expected") or 0.0), 4)
        tm_row["brier_sum"] = round(float(tm_row["brier_sum"]) + float(stats.get("brier_sum") or 0.0), 6)
        _recompute_team_posteriors(tm_row)

    tmp_p = p.with_suffix(p.suffix + ".tmp")
    tmp_p.write_text(json.dumps(doc, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    tmp_p.replace(p)

    out = dict(doc)
    out["idempotent_skip"] = False
    return out


def load_team_multigrain_posterior(
    team_abbr: str,
    priors_path: Path | str = DEFAULT_MULTIGRAIN_PRIORS_PATH,
) -> Dict[str, Any]:
    """Load bounded Empirical-Bayes posterior for a team, or neutral zero-delta defaults."""
    tm = _norm_team(team_abbr)
    neutral: Dict[str, Any] = {
        "team": tm,
        "games": 0,
        "snaps_graded": 0,
        "pass_rate_delta": 0.0,
        "explosive_delta": 0.0,
        "disruption_delta": 0.0,
        "fourth_down_aggression_delta": 0.0,
        "game_residual_shrinkage": 0.0,
        "mean_snap_playcall_brier": 0.0,
    }
    p = Path(priors_path)
    if not p.is_file():
        return neutral
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        row = (doc.get("teams") or {}).get(tm)
        if not isinstance(row, dict):
            return neutral
        return {
            "team": tm,
            "games": int(row.get("games") or 0),
            "snaps_graded": int(row.get("snaps_graded") or 0),
            "pass_rate_delta": float(row.get("pass_rate_delta") or 0.0),
            "explosive_delta": float(row.get("explosive_delta") or 0.0),
            "disruption_delta": float(row.get("disruption_delta") or 0.0),
            "fourth_down_aggression_delta": float(row.get("fourth_down_aggression_delta") or 0.0),
            "game_residual_shrinkage": float(row.get("game_residual_shrinkage") or 0.0),
            "mean_snap_playcall_brier": float(row.get("mean_snap_playcall_brier") or 0.0),
        }
    except Exception:
        return neutral
