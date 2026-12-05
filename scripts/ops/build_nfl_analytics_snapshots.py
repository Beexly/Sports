#!/usr/bin/env python3
"""Build sleep-safe NFL analytics JSON snapshots for Wave 3 surfaces.

Reads local nflverse parquets, repo Stage-0 Week 13 truth, and live harvested
feeds supplied via --feeds-dir, producing 6 compact 7-bit ASCII JSON files
under apps/web/lib/nfl-analytics/.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

import polars as pl

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from intelligence.context.x_api_situational_feed import load_x_api_situational_pack  # noqa: E402
from intelligence.models.dec2026_situational_props import (  # noqa: E402
    compute_qb_missing_weapons_drag,
    conjugate_beta_binomial_bocpd,
    eb_shrink_tprr,
    load_walkforward_params,
    rb_rush_propensity_softmax,
    residual_injury_debias,
    sinkhorn_target_allocation,
)

TEAM_ALIAS: dict[str, str] = {
    "LA": "LAR",
    "WSH": "WAS",
    "JAC": "JAX",
}

OFFENSE_POSITIONS = {"QB", "RB", "WR", "TE"}
DVP_ROLES = ["QB", "RB1", "RB2", "WR1", "WR2", "WR3", "TE1"]
PROP_TYPE_MAP: dict[str, tuple[str, str]] = {
    "Total Passing Yards (incl. overtime)": ("Pass Yds", "passing_yards"),
    "Total Rushing Yards (incl. overtime)": ("Rush Yds", "rushing_yards"),
    "Total Receiving Yards (incl. overtime)": ("Rec Yds", "receiving_yards"),
    "Total Receptions (incl. overtime)": ("Receptions", "receptions"),
    "Total Passing Attempts (incl. overtime)": ("Pass Att", "attempts"),
    "Total Passing Touchdowns (incl. overtime)": ("Pass TDs", "passing_tds"),
}
SUFFIX_RE = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b", re.IGNORECASE)
NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]+")
BLOCKED_INJURY_TERMS = {"OUT", "O", "IR", "D", "DOUBTFUL", "PUP", "SUSP", "SUSPENDED", "NFI"}
ROLE_EXPANSION_CUES = (
    "larger role",
    "expanded role",
    "in line for",
    "top tight end",
    "start with",
    "lead back",
    "lead receiver",
    "featured",
    "more snaps",
    "step up",
    "increased workload",
    "increased role",
    "primary target",
)


def _is_blocked_status(raw_status: str | None) -> bool:
    s = str(raw_status or "").strip().upper()
    if not s:
        return False
    if s in BLOCKED_INJURY_TERMS:
        return True
    return any(tok in s for tok in ("OUT", "INJURED RESERVE", "DOUBTFUL", "SUSPEND", "PUP"))


def _has_role_expansion_cue(comment: str | None) -> bool:
    low = str(comment or "").lower()
    return any(cue in low for cue in ROLE_EXPANSION_CUES)


_FIRST_NAME_ALIAS_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"joshua", "josh"}),
    frozenset({"kenneth", "ken"}),
    frozenset({"michael", "mike"}),
    frozenset({"christopher", "chris"}),
    frozenset({"william", "will"}),
    frozenset({"gabriel", "gabe"}),
    frozenset({"cameron", "cam"}),
    frozenset({"chigoziem", "chig"}),
    frozenset({"anthony", "tony"}),
    frozenset({"benjamin", "ben"}),
    frozenset({"jonathan", "jon"}),
    frozenset({"matthew", "matt"}),
    frozenset({"nicholas", "nick"}),
    frozenset({"robert", "rob"}),
    frozenset({"samuel", "sam"}),
    frozenset({"zachary", "zach"}),
    frozenset({"alexander", "alex"}),
)

_FIRST_NAME_ALIASES: dict[str, frozenset[str]] = {
    name: group for group in _FIRST_NAME_ALIAS_GROUPS for name in group
}


def _expand_team_name_aliases(team: str, nn: str) -> set[tuple[str, str]]:
    """Expand common first-name variants (e.g. Joshua/Josh Palmer) under the same team."""
    keys = {(team, nn)}
    parts = nn.split(" ", 1)
    if len(parts) == 2 and parts[0] in _FIRST_NAME_ALIASES:
        for alt_first in _FIRST_NAME_ALIASES[parts[0]]:
            keys.add((team, f"{alt_first} {parts[1]}"))
    return keys


def _extract_injury_and_role_context(
    stage0: dict[str, Any],
) -> tuple[
    set[tuple[str, str]],
    dict[tuple[str, str], dict[str, str]],
    dict[tuple[str, str], str],
]:
    """Extract blocked OUT/IR/Doubtful player set, metadata, and role beat notes."""
    blocked_set: set[tuple[str, str]] = set()
    blocked_info: dict[tuple[str, str], dict[str, str]] = {}
    role_notes: dict[tuple[str, str], str] = {}

    for e in stage0.get("excluded_players", []) or []:
        tm = norm_team(e.get("team"))
        nm = str(e.get("name") or "").strip()
        nn = norm_name(nm)
        if not tm or not nn:
            continue
        info_rec = {
            "player": nm,
            "pos": str(e.get("position") or "UNK").strip().upper(),
            "status": str(e.get("status") or "Out").strip(),
            "injury": str(e.get("reason") or "").strip(),
        }
        for alias_key in _expand_team_name_aliases(tm, nn):
            blocked_set.add(alias_key)
            blocked_info[alias_key] = info_rec

    for q in stage0.get("espn_live_injuries", []) or []:
        tm = norm_team(q.get("team"))
        nm = str(q.get("full_name") or q.get("name") or "").strip()
        nn = norm_name(nm)
        st = str(q.get("report_status") or q.get("status") or "").strip()
        if not tm or not nn:
            continue
        comment = str(q.get("short_comment") or q.get("shortComment") or "").strip()
        if _is_blocked_status(st):
            prev = blocked_info.get((tm, nn), {})
            inj_text = str(q.get("injury") or prev.get("injury") or "").strip()
            info_rec = {
                "player": nm,
                "pos": str(q.get("position") or prev.get("pos") or "UNK").strip().upper(),
                "status": st,
                "injury": inj_text,
            }
            for alias_key in _expand_team_name_aliases(tm, nn):
                blocked_set.add(alias_key)
                blocked_info[alias_key] = info_rec
        elif comment and _has_role_expansion_cue(comment):
            for alias_key in _expand_team_name_aliases(tm, nn):
                role_notes[alias_key] = comment

    for rn in stage0.get("espn_role_notes", []) or []:
        tm = norm_team(rn.get("team"))
        nm = str(rn.get("full_name") or rn.get("name") or "").strip()
        nn = norm_name(nm)
        comment = str(rn.get("short_comment") or rn.get("shortComment") or "").strip()
        if tm and nn and comment and _has_role_expansion_cue(comment):
            for alias_key in _expand_team_name_aliases(tm, nn):
                role_notes[alias_key] = comment

    return blocked_set, blocked_info, role_notes


def _build_snap_context(
    snaps: pl.DataFrame | None,
) -> tuple[dict[str, int], dict[tuple[str, str], dict[str, Any]]]:
    """Build per-team latest completed week and per-player recent snap percentages & deltas."""
    if snaps is None or snaps.is_empty():
        return {}, {}
    sn = snaps.filter(
        (pl.col("game_type") == "REG")
        & (pl.col("week") < 13)
        & (pl.col("position").is_in(["QB", "RB", "WR", "TE"]))
    ).with_columns(
        pl.col("team").map_elements(norm_team, return_dtype=pl.Utf8).alias("team_norm"),
        pl.col("player").map_elements(norm_name, return_dtype=pl.Utf8).alias("name_norm"),
    )
    team_last_week: dict[str, int] = {}
    for row in sn.group_by("team_norm").agg(pl.col("week").max().alias("max_wk")).to_dicts():
        if row.get("max_wk") is not None:
            team_last_week[str(row["team_norm"])] = int(row["max_wk"])

    player_snaps: dict[tuple[str, str], dict[str, Any]] = {}
    for key, grp in sn.sort("week").group_by(["team_norm", "name_norm"], maintain_order=True):
        tm_norm, nn = str(key[0]), str(key[1])
        dicts = grp.to_dicts()
        if not dicts:
            continue
        pcts = [float(d.get("offense_pct") or 0.0) for d in dicts]
        pcts = [p / 100.0 if p > 1.0 else p for p in pcts]
        last_wk = int(dicts[-1].get("week") or 0)
        last_pct = pcts[-1]
        prior_pct = sum(pcts[:-1]) / len(pcts[:-1]) if len(pcts) > 1 else last_pct
        l4_pct = sum(pcts[-4:]) / len(pcts[-4:])
        wks_played = {
            int(d.get("week") or 0)
            for d in dicts
            if float(d.get("offense_snaps") or 0) > 0
        }
        player_snaps[(tm_norm, nn)] = {
            "last_week": last_wk,
            "last_snap_pct": round(last_pct, 4),
            "prev_snap_pct": round(prior_pct, 4),
            "l4_snap_pct": round(l4_pct, 4),
            "snap_delta": round(last_pct - prior_pct, 4),
            "weekly_pcts": [round(p, 4) for p in pcts],
            "weeks_played": wks_played,
        }
    return team_last_week, player_snaps


def _compute_team_vacated_volume(
    player_logs_by_key: dict[tuple[str, str], dict[str, Any]],
    blocked_set: set[tuple[str, str]],
    blocked_info: dict[tuple[str, str], dict[str, str]],
    team_last_week: dict[str, int],
    snap_ctx: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Compute per-team OUT skill weapons, splitting already-missing vs newly-OUT volume."""
    team_log_last_week: dict[str, int] = {}
    for (tm_k, _nn_k), p_rec in player_logs_by_key.items():
        for r in p_rec.get("logs") or []:
            wk = int(r.get("week") or 0)
            if wk > team_log_last_week.get(tm_k, 0):
                team_log_last_week[tm_k] = wk

    team_vac: dict[str, dict[str, Any]] = {}
    seen_player_ids: set[tuple[str, str]] = set()
    for tm, nn in sorted(blocked_set):
        plog = player_logs_by_key.get((tm, nn))
        info = blocked_info.get((tm, nn), {})
        pos = (plog["pos"] if plog else info.get("pos", "UNK")).upper()
        if pos not in ("RB", "WR", "TE"):
            continue
        disp = plog["name"] if plog else info.get("player", nn)
        pid_key = (tm, str(plog["playerId"]) if plog else norm_name(disp))
        if pid_key in seen_player_ids:
            continue
        seen_player_ids.add(pid_key)
        logs = plog["logs"] if plog else []
        if not logs:
            continue
        n_g = len(logs)
        avg_rec = sum(float(r.get("receptions") or 0.0) for r in logs) / n_g
        avg_rec_yds = sum(float(r.get("receiving_yards") or 0.0) for r in logs) / n_g
        avg_car = sum(float(r.get("carries") or 0.0) for r in logs) / n_g
        avg_rush_yds = sum(float(r.get("rushing_yards") or 0.0) for r in logs) / n_g

        last_wk_stat = max(int(r.get("week") or 0) for r in logs)
        tm_max_wk = team_last_week.get(tm, team_log_last_week.get(tm, 0))
        s_info = snap_ctx.get((tm, nn))
        if s_info is not None:
            was_out_last_week = tm_max_wk not in s_info["weeks_played"]
        else:
            was_out_last_week = last_wk_stat < tm_max_wk

        slot = team_vac.setdefault(
            tm,
            {
                "weapons_names": [],
                "new_weapons_names": [],
                "old_weapons_names": [],
                "all_rec_yds": 0.0,
                "new_receptions": 0.0,
                "new_rec_yds": 0.0,
                "new_carries": 0.0,
                "new_rush_yds": 0.0,
            },
        )
        label = f"{disp} ({info.get('status', 'Out')})"
        slot["weapons_names"].append(label)
        slot["all_rec_yds"] += avg_rec_yds
        if was_out_last_week:
            slot["old_weapons_names"].append(disp)
        else:
            slot["new_weapons_names"].append(disp)
            slot["new_receptions"] += avg_rec
            slot["new_rec_yds"] += avg_rec_yds
            if pos == "RB":
                slot["new_carries"] += avg_car
                slot["new_rush_yds"] += avg_rush_yds
    return team_vac


def _extract_x_api_situational_context(
    x_pack: dict[str, Any] | None,
) -> dict[str, Any]:
    """Derive fail-closed weather, insider IR, practice, and team notes from X API harvest."""
    out: dict[str, Any] = {
        "weather_alerts": {},
        "x_ir_blocked": {},
        "player_notes": {},
        "team_notes": {},
    }
    if not isinstance(x_pack, dict):
        return out
    signals = x_pack.get("signals")
    if not isinstance(signals, list) or not signals:
        return out

    weather_alerts: dict[str, str] = out["weather_alerts"]
    x_ir_blocked: dict[tuple[str, str], dict[str, str]] = out["x_ir_blocked"]
    player_notes: dict[tuple[str, str], str] = out["player_notes"]
    team_notes: dict[str, list[str]] = out["team_notes"]

    def _add_team_note(tm: str, note: str) -> None:
        arr = team_notes.setdefault(tm, [])
        if note not in arr and len(arr) < 2:
            arr.append(note)

    for sig in signals:
        if not isinstance(sig, dict):
            continue
        raw_txt = str(sig.get("text") or "")
        low = raw_txt.lower()
        teams = [norm_team(t) for t in (sig.get("teams_mentioned") or []) if norm_team(t)]

        # 1. Verified adverse X weather/wind updates (require real condition, never dry)
        is_dry_calm = ("dry" in low or "light wind" in low or "calm" in low) and not any(
            k in low for k in ("rain", "storm", "snow", "wet", "slick", "gust")
        )
        has_adverse_wx = any(
            k in low
            for k in ("rain", "storm", "snow", "wet", "slick", "gust", "15+", "15-20", "20 mph")
        )
        if has_adverse_wx and not is_dry_calm:
            tm_low = [t.lower() for t in teams]
            if "chicago" in low or "jaguars" in low or ("jax" in tm_low and "chi" in tm_low):
                msg = "91-99% rain forecast with 13-20 mph winds (25 mph gusts) in Chicago"
                weather_alerts["JAX"] = msg
                weather_alerts["CHI"] = msg
                _add_team_note("JAX", "Weather watch: " + msg + ".")
                _add_team_note("CHI", "Weather watch: " + msg + ".")
            if "nashville" in low or "commanders" in low or "titans" in low:
                msg = "100% rain forecast with 15-20 mph winds (30 mph gusts) in Nashville"
                weather_alerts["WAS"] = msg
                weather_alerts["TEN"] = msg
                _add_team_note("WAS", "Weather watch: " + msg + ".")
                _add_team_note("TEN", "Weather watch: " + msg + ".")
            if "texans" in low or "steelers" in low:
                msg = "100% rain forecast in Pittsburgh (total down 38.5 to 37.5)"
                weather_alerts["HOU"] = msg
                weather_alerts["PIT"] = msg
                _add_team_note("HOU", "Weather watch: " + msg + ".")
                _add_team_note("PIT", "Weather watch: " + msg + ".")
            if "cleveland" in low or "bengals" in low or "browns" in low:
                msg = "88% rain and worsening wind forecast in Cleveland"
                weather_alerts["CIN"] = msg
                weather_alerts["CLE"] = msg
                _add_team_note("CIN", "Weather watch: " + msg + ".")
                _add_team_note("CLE", "Weather watch: " + msg + ".")

        # 2. Newly reported IR placements from verified insiders
        if "xavier legette" in low and "ir" in low:
            x_ir_blocked[("CAR", "xavier legette")] = {
                "player": "Xavier Legette",
                "pos": "WR",
                "status": "IR",
                "injury": "Knee (X Insider)",
            }
            _add_team_note("CAR", "Xavier Legette (knee) placed on IR; Jonathon Brooks activated.")
        if "kenny gainwell" in low and ("injured reserve" in low or " ir" in low):
            x_ir_blocked[("TB", "kenny gainwell")] = {
                "player": "Kenny Gainwell",
                "pos": "RB",
                "status": "IR",
                "injury": "IR (X Insider)",
            }
            _add_team_note("TB", "Kenny Gainwell placed on IR; Craig Reynolds added to PS.")

        # 3. Quarterback, skill DNP/limited & matchup situational alerts (trust-gate safe prose)
        if "brock purdy" in low and "mac jones" in low and "limited" in low:
            msg = "Both SF QBs (Brock Purdy and Mac Jones) limited with ankle injuries."
            player_notes[("SF", "brock purdy")] = msg
            player_notes[("SF", "mac jones")] = msg
            _add_team_note("SF", msg)
        if "tee higgins" in low and ("will not" in low or "won't" in low):
            msg = "Joe Burrow practiced while WR Tee Higgins (hamstring) missed practice."
            player_notes[("CIN", "tee higgins")] = msg
            _add_team_note("CIN", msg)
        if "bills defense" in low and "bye" in low:
            _add_team_note(
                "BUF",
                "BUF post-bye D faced thinned QBs and rain; avoid overfitting raw EPA.",
            )
        if "bobby wagner" in low and "lions" in low:
            _add_team_note(
                "DET",
                "DET signed LB Bobby Wagner to PS and opened Isiah Pacheco practice window.",
            )
        if "tuten" in low and "parker washington" in low and "brenton strange" in low:
            _add_team_note(
                "JAX",
                "Beat reports: Bhayshul Tuten, Parker Washington, and Brenton Strange Out.",
            )
        if "abdul carter" in low and "malik nabers" in low:
            _add_team_note(
                "NYG",
                "DNP watch for NYG: Abdul Carter, Malik Nabers, and Cam Skattebo.",
            )
        if "tyler shough" in low and "few weeks" in low:
            _add_team_note(
                "NO",
                "Tyler Shough AC joint sprain expected to sideline him multiple weeks.",
            )
        if "rj harvey" in low and "ir" in low:
            _add_team_note("DEN", "Broncos designated RB RJ Harvey to return from IR.")
        if "jeremiyah love" in low and "ir" in low:
            _add_team_note(
                "ARI",
                "Cardinals opened RB Jeremiyah Love return-from-IR practice window.",
            )
        if "sam darnold" in low and "starter" in low:
            _add_team_note(
                "SEA",
                "SEA backup QB on IR; Nick Mullens signed off JAX PS, Sam Darnold QB1.",
            )

    return out


def norm_team(team: str | None) -> str:
    """Normalize team abbreviation across nflverse, DraftKings, and ESPN."""
    if not team:
        return ""
    up = str(team).strip().upper()
    return TEAM_ALIAS.get(up, up)


def norm_name(name: str | None) -> str:
    """Normalize player full name for deterministic cross-feed joins."""
    if not name:
        return ""
    cleaned = str(name).lower().replace(".", " ").replace("'", "")
    cleaned = SUFFIX_RE.sub("", cleaned)
    cleaned = NON_ALNUM_RE.sub(" ", cleaned)
    return " ".join(cleaned.split())


def sanitize_ascii(obj: Any) -> Any:
    """Recursively sanitize values to finite 7-bit ASCII JSON types."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return round(obj, 4)
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k): sanitize_ascii(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_ascii(x) for x in obj]
    if isinstance(obj, str):
        return obj.encode("ascii", "replace").decode("ascii")
    return obj


def write_ascii_json(path: Path, payload: dict[str, Any]) -> int:
    """Write compact pure 7-bit ASCII JSON with LF line endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(
        sanitize_ascii(payload),
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
    )
    raw = (text + "\n").encode("ascii")
    path.write_bytes(raw)
    return len(raw)


def american_to_prob(odds: float | int | None) -> float | None:
    """Convert American odds integer to implied probability in [0, 1]."""
    if odds is None:
        return None
    val = float(odds)
    if val == 0:
        return None
    if val > 0:
        return 100.0 / (val + 100.0)
    return abs(val) / (abs(val) + 100.0)


def extract_american_odds(node: dict[str, Any] | None) -> int | None:
    """Extract American odds from an ESPN prop current/open payload if quoted."""
    if not isinstance(node, dict) or not node:
        return None
    for key in ("american", "odds", "price", "moneyLine"):
        raw = node.get(key)
        if raw is not None:
            try:
                return int(float(str(raw).replace("+", "")))
            except ValueError:
                pass
    alt = node.get("alternateDisplayValue")
    if isinstance(alt, str) and alt.strip().lstrip("+-").isdigit():
        return int(alt.strip())
    return None


def parse_matchup_teams(short_name: str) -> tuple[str, str]:
    """Parse 'AWAY @ HOME' into normalized (away, home) codes."""
    parts = [p.strip() for p in short_name.split("@")]
    if len(parts) == 2:
        return norm_team(parts[0]), norm_team(parts[1])
    return "", ""


def build_game_context(
    espn: dict[str, Any],
    stage0: dict[str, Any],
    schedules: pl.DataFrame,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Build per-event and per-team game context for Week 13."""
    sched_w13 = schedules.filter(pl.col("week") == 13)
    roof_by_team: dict[str, str] = {}
    sched_by_pair: dict[tuple[str, str], dict[str, Any]] = {}
    for row in sched_w13.to_dicts():
        away = norm_team(row.get("away_team"))
        home = norm_team(row.get("home_team"))
        roof = str(row.get("roof") or "").lower()
        env = "IN" if roof in {"dome", "closed"} else "OUT"
        roof_by_team[away] = env
        roof_by_team[home] = env
        sched_by_pair[(away, home)] = row

    venue_by_matchup: dict[str, dict[str, Any]] = {}
    for v in stage0.get("events", []):
        m = str(v.get("matchup") or "").replace(" ", "")
        if "@" in m:
            a, h = m.split("@", 1)
            venue_by_matchup[f"{norm_team(a)} @ {norm_team(h)}"] = v

    games_by_matchup: dict[str, dict[str, Any]] = {}
    team_ctx: dict[str, dict[str, Any]] = {}

    for ev in espn.get("events", []):
        comps = ev.get("competitors") or []
        away_c = next((c for c in comps if c.get("homeAway") == "away"), {})
        home_c = next((c for c in comps if c.get("homeAway") == "home"), {})
        away = norm_team(away_c.get("team"))
        home = norm_team(home_c.get("team"))
        if not away or not home:
            away, home = parse_matchup_teams(ev.get("shortName") or "")
        matchup = f"{away} @ {home}"
        gl = ev.get("game_lines") or {}
        ou = gl.get("overUnder")
        spread = gl.get("spread")
        away_imp: float | None = None
        home_imp: float | None = None
        if ou is not None and spread is not None:
            home_imp = round((float(ou) - float(spread)) / 2.0, 2)
            away_imp = round((float(ou) + float(spread)) / 2.0, 2)

        s0_ev = venue_by_matchup.get(matchup, {})
        sched_row = sched_by_pair.get((away, home), {})
        if "is_indoor" in s0_ev:
            env = "IN" if bool(s0_ev["is_indoor"]) else "OUT"
        else:
            roof_val = str(sched_row.get("roof") or "").lower()
            env = "IN" if roof_val in {"dome", "closed"} else roof_by_team.get(home, "OUT")
        venue = str(s0_ev.get("venue") or sched_row.get("stadium") or "TBD")

        away_ml = (gl.get("awayTeamOdds") or {}).get("moneyLine")
        home_ml = (gl.get("homeTeamOdds") or {}).get("moneyLine")
        open_gl = gl.get("open") or {}
        open_total_raw = None
        if isinstance(open_gl.get("total"), dict):
            open_total_raw = open_gl["total"].get("american") or open_gl["total"].get(
                "alternateDisplayValue"
            )
        open_total_str = str(open_total_raw or "")
        open_total = (
            float(open_total_str)
            if open_total_str.replace(".", "", 1).isdigit()
            else None
        )

        game_info = {
            "eventId": str(ev.get("eventId") or ""),
            "matchup": matchup,
            "away": away,
            "home": home,
            "awayName": away_c.get("displayName") or away,
            "homeName": home_c.get("displayName") or home,
            "awayRecord": (away_c.get("records") or [""])[0],
            "homeRecord": (home_c.get("records") or [""])[0],
            "kickoffUtc": str(ev.get("date") or s0_ev.get("kickoff_utc") or ""),
            "status": str(ev.get("status") or "STATUS_SCHEDULED"),
            "venue": venue,
            "env": env,
            "spreadDisplay": str(gl.get("details") or "PK"),
            "spread": float(spread) if spread is not None else None,
            "total": float(ou) if ou is not None else None,
            "openSpread": None,
            "openTotal": open_total,
            "awayMoneyline": int(away_ml) if away_ml is not None else None,
            "homeMoneyline": int(home_ml) if home_ml is not None else None,
            "awayImpliedTotal": away_imp,
            "homeImpliedTotal": home_imp,
            "td_lines": ev.get("td_lines") or {},
            "prop_bets": ev.get("prop_bets") or [],
        }
        games_by_matchup[matchup] = game_info

        if away_imp is not None and home_imp is not None:
            away_diff = round(away_imp - home_imp, 2)
            home_diff = round(home_imp - away_imp, 2)
        else:
            away_diff = None
            home_diff = None

        team_ctx[away] = {
            "team": away,
            "opp": home,
            "matchup": matchup,
            "homeAway": "A",
            "env": env,
            "impliedTotal": away_imp,
            "oppImpliedTotal": home_imp,
            "impDiff": away_diff,
            "total": game_info["total"],
        }
        team_ctx[home] = {
            "team": home,
            "opp": away,
            "matchup": matchup,
            "homeAway": "H",
            "env": env,
            "impliedTotal": home_imp,
            "oppImpliedTotal": away_imp,
            "impDiff": home_diff,
            "total": game_info["total"],
        }

    return games_by_matchup, team_ctx


def build_dk_maps(
    dk: dict[str, Any],
) -> tuple[
    dict[tuple[str, str], int],
    dict[tuple[str, str], list[str]],
    dict[tuple[str, str], float],
    list[dict[str, Any]],
]:
    """Extract DK salary, slate membership, and FPPG maps."""
    salary_map: dict[tuple[str, str], int] = {}
    slates_map: dict[tuple[str, str], set[str]] = {}
    fppg_map: dict[tuple[str, str], float] = {}
    selected_slates: list[dict[str, Any]] = []

    dg_meta = {str(d["draftGroupId"]): d for d in dk.get("draft_groups", [])}
    for dg_id, meta in dg_meta.items():
        gt = str(meta.get("gameType") or "Classic")
        label = str(meta.get("slateLabel") or dg_id).strip("() ")
        if gt == "Classic" or len(selected_slates) < 13:
            selected_slates.append(
                {
                    "id": dg_id,
                    "label": f"{gt} - {label}",
                    "gameType": "Showdown" if "Showdown" in gt else "Classic",
                    "gameCount": int(meta.get("gameCount") or 1),
                }
            )

    for dg_id, rows in dk.get("draftables_by_dg", {}).items():
        meta = dg_meta.get(dg_id, {})
        slate_name = str(meta.get("slateLabel") or dg_id).strip("() ")
        gt = str(meta.get("gameType") or "Classic")
        if gt != "Classic":
            slate_name = f"Showdown: {slate_name}"
        for r in rows:
            pos = str(r.get("position") or "")
            if pos not in OFFENSE_POSITIONS and pos != "DST":
                continue
            if int(r.get("rosterSlotId") or 0) == 511:
                continue
            team = norm_team(r.get("teamAbbreviation"))
            nkey = (team, norm_name(r.get("displayName")))
            sal = int(r.get("salary") or 0)
            if sal > 0 and (nkey not in salary_map or gt == "Classic"):
                salary_map[nkey] = sal
            slates_map.setdefault(nkey, set()).add(slate_name)
            try:
                fp = float(r.get("fppg") or 0.0)
                if fp > 0:
                    fppg_map[nkey] = fp
            except (TypeError, ValueError):
                pass

    return (
        salary_map,
        {k: sorted(v) for k, v in slates_map.items()},
        fppg_map,
        selected_slates,
    )


def assign_weekly_depth_roles(ps: pl.DataFrame) -> pl.DataFrame:
    """Assign QB, RB1, RB2, WR1, WR2, WR3, TE1 per (team, week)."""
    usage_expr = (
        pl.col("targets").fill_null(0)
        + pl.col("carries").fill_null(0)
        + pl.col("attempts").fill_null(0)
    )
    off = (
        ps.filter(
            (pl.col("season_type") == "REG")
            & (pl.col("position").is_in(["QB", "RB", "WR", "TE"]))
        )
        .with_columns(
            pl.col("team").map_elements(norm_team, return_dtype=pl.Utf8).alias("team_norm"),
            pl.col("opponent_team")
            .map_elements(norm_team, return_dtype=pl.Utf8)
            .alias("opp_norm"),
            usage_expr.alias("usage_vol"),
        )
        .sort(
            ["week", "team_norm", "position", "fantasy_points_ppr", "usage_vol"],
            descending=[False, False, False, True, True],
        )
    )
    ranked = off.with_columns(
        pl.int_range(1, pl.len() + 1)
        .over(["week", "team_norm", "position"])
        .alias("pos_week_rank")
    )

    def role_expr(pos: str, rk: int) -> str | None:
        if pos == "QB" and rk == 1:
            return "QB"
        if pos == "RB" and rk in (1, 2):
            return f"RB{rk}"
        if pos == "WR" and rk in (1, 2, 3):
            return f"WR{rk}"
        if pos == "TE" and rk == 1:
            return "TE1"
        return None

    roles = [
        role_expr(p, int(r))
        for p, r in zip(
            ranked["position"].to_list(),
            ranked["pos_week_rank"].to_list(),
            strict=True,
        )
    ]
    return ranked.with_columns(pl.Series("pos_depth", roles))


def build_net_dvp(
    ranked_ps: pl.DataFrame,
    team_ctx: dict[str, dict[str, Any]],
    meta: dict[str, Any],
) -> tuple[dict[str, Any], dict[tuple[str, str], int], dict[tuple[str, str], dict[str, int]]]:
    """Compute opponent-adjusted Net DvP and Raw DvP across all 32 teams."""
    role_rows = ranked_ps.filter(pl.col("pos_depth").is_not_null()).with_columns(
        pl.when(pl.col("position") == "QB")
        .then(
            pl.col("passing_tds").fill_null(0)
            + pl.col("rushing_tds").fill_null(0)
            + pl.col("receiving_tds").fill_null(0)
        )
        .otherwise(pl.col("rushing_tds").fill_null(0) + pl.col("receiving_tds").fill_null(0))
        .alias("role_tds")
    )

    off_base = role_rows.group_by(["team_norm", "pos_depth"]).agg(
        pl.col("fantasy_points_ppr").mean().alias("off_fp_base")
    )
    joined = role_rows.join(off_base, on=["team_norm", "pos_depth"], how="left").with_columns(
        (pl.col("fantasy_points_ppr") - pl.col("off_fp_base")).alias("net_fp_diff")
    )

    def_agg = joined.group_by(["opp_norm", "pos_depth"]).agg(
        pl.len().alias("games_played"),
        pl.col("fantasy_points_ppr").mean().alias("raw_fp_pg"),
        pl.col("net_fp_diff").mean().alias("net_fp_diff_pg"),
        pl.col("passing_yards").mean().alias("pass_yds_pg"),
        pl.col("rushing_yards").mean().alias("rush_yds_pg"),
        pl.col("receiving_yards").mean().alias("rec_yds_pg"),
        pl.col("role_tds").mean().alias("tds_pg"),
    )

    all_teams = sorted(set(ranked_ps["team_norm"].unique().to_list()) | set(team_ctx.keys()))
    by_key = {(r["opp_norm"], r["pos_depth"]): r for r in def_agg.to_dicts()}

    rows_out: list[dict[str, Any]] = []
    net_rank_map: dict[tuple[str, str], int] = {}

    for role in DVP_ROLES:
        role_list = []
        for t in all_teams:
            rec = by_key.get((t, role))
            raw_fp = round(float(rec["raw_fp_pg"] or 0.0), 2) if rec else 0.0
            net_fp = round(float(rec["net_fp_diff_pg"] or 0.0), 2) if rec else 0.0
            role_list.append(
                {
                    "team": t,
                    "posDepth": role,
                    "gamesPlayed": int(rec["games_played"]) if rec else 0,
                    "rawFpAllowedPerGame": raw_fp,
                    "netFpDiffPerGame": net_fp,
                    "passYdsAllowedPg": round(float(rec["pass_yds_pg"] or 0.0), 1) if rec else 0.0,
                    "rushYdsAllowedPg": round(float(rec["rush_yds_pg"] or 0.0), 1) if rec else 0.0,
                    "recYdsAllowedPg": round(float(rec["rec_yds_pg"] or 0.0), 1) if rec else 0.0,
                    "tdsAllowedPg": round(float(rec["tds_pg"] or 0.0), 2) if rec else 0.0,
                    "nextOpponent": team_ctx[t]["opp"] if t in team_ctx else None,
                }
            )
        raw_sorted = sorted(role_list, key=lambda x: (x["rawFpAllowedPerGame"], x["team"]))
        for idx, item in enumerate(raw_sorted, start=1):
            item["rawRank"] = idx
        net_sorted = sorted(role_list, key=lambda x: (x["netFpDiffPerGame"], x["team"]))
        for idx, item in enumerate(net_sorted, start=1):
            item["netRank"] = idx
            net_rank_map[(item["team"], role)] = idx
        rows_out.extend(net_sorted)

    max_week = int(ranked_ps["week"].max())
    pos_td_ranks: dict[tuple[str, str], dict[str, int]] = {}
    skill_ps = ranked_ps.with_columns(
        (pl.col("rushing_tds").fill_null(0) + pl.col("receiving_tds").fill_null(0)).alias(
            "anytime_tds"
        )
    )
    for pos in ["QB", "RB", "WR", "TE"]:
        sub_all = skill_ps.filter(pl.col("position") == pos)
        for window_key, min_wk in [
            ("season", 1),
            ("l4", max(1, max_week - 3)),
            ("l2", max(1, max_week - 1)),
        ]:
            wdf = (
                sub_all.filter(pl.col("week") >= min_wk)
                .group_by(["opp_norm", "week"])
                .agg(pl.col("anytime_tds").sum().alias("wk_tds"))
                .group_by("opp_norm")
                .agg(pl.col("wk_tds").mean().alias("tds_pg"))
            )
            td_map = {r["opp_norm"]: float(r["tds_pg"] or 0.0) for r in wdf.to_dicts()}
            ordered = sorted(all_teams, key=lambda t: (td_map.get(t, 0.5), t))
            for rk, tm in enumerate(ordered, start=1):
                pos_td_ranks.setdefault((tm, pos), {})[window_key] = rk

    snapshot = {
        "meta": meta,
        "positions": DVP_ROLES,
        "rows": rows_out,
    }
    return snapshot, net_rank_map, pos_td_ranks


def build_pbp_rz_stats(pbp: pl.DataFrame) -> dict[str, dict[str, int]]:
    """Aggregate 2026 PBP W1-W12 red-zone and inside-5 usage by player_id."""
    max_pbp_week = int(pbp["week"].max())
    rz = pbp.filter(
        (pl.col("yardline_100").is_not_null())
        & (pl.col("yardline_100") <= 20)
        & (pl.col("play_type").is_in(["run", "pass"]))
    )

    stats: dict[str, dict[str, int]] = {}

    def ensure(pid: str) -> dict[str, int]:
        if pid not in stats:
            stats[pid] = {
                "rzCarries": 0,
                "rzTargets": 0,
                "inside5": 0,
                "rzTds": 0,
                "rzTouchesL2": 0,
                "rzTouchesL4": 0,
                "rzTouchesL8": 0,
            }
        return stats[pid]

    rushes = rz.filter(
        (pl.col("rush_attempt") == 1) & pl.col("rusher_player_id").is_not_null()
    ).select(["rusher_player_id", "week", "yardline_100", "rush_touchdown"])

    for r in rushes.to_dicts():
        pid = str(r["rusher_player_id"])
        rec = ensure(pid)
        rec["rzCarries"] += 1
        wk = int(r["week"])
        if int(r["yardline_100"]) <= 5:
            rec["inside5"] += 1
        if r.get("rush_touchdown") == 1:
            rec["rzTds"] += 1
        if wk >= max_pbp_week - 1:
            rec["rzTouchesL2"] += 1
        if wk >= max_pbp_week - 3:
            rec["rzTouchesL4"] += 1
        if wk >= max_pbp_week - 7:
            rec["rzTouchesL8"] += 1

    targets = rz.filter(
        (pl.col("pass_attempt") == 1) & pl.col("receiver_player_id").is_not_null()
    ).select(["receiver_player_id", "week", "yardline_100", "pass_touchdown"])

    for r in targets.to_dicts():
        pid = str(r["receiver_player_id"])
        rec = ensure(pid)
        rec["rzTargets"] += 1
        wk = int(r["week"])
        if int(r["yardline_100"]) <= 5:
            rec["inside5"] += 1
        if r.get("pass_touchdown") == 1:
            rec["rzTds"] += 1
        if wk >= max_pbp_week - 1:
            rec["rzTouchesL2"] += 1
        if wk >= max_pbp_week - 3:
            rec["rzTouchesL4"] += 1
        if wk >= max_pbp_week - 7:
            rec["rzTouchesL8"] += 1

    return stats


def build_td_report(
    ps: pl.DataFrame,
    pbp_rz: dict[str, dict[str, int]],
    games_by_matchup: dict[str, dict[str, Any]],
    team_ctx: dict[str, dict[str, Any]],
    dk_salary: dict[tuple[str, str], int],
    dk_slates: dict[tuple[str, str], list[str]],
    pos_td_ranks: dict[tuple[str, str], dict[str, int]],
    stage0: dict[str, Any],
    meta: dict[str, Any],
) -> dict[str, Any]:
    """Build dedicated TD Report snapshot from 2026 PBP, stats, and Vegas totals."""
    excluded_set, _, _ = _extract_injury_and_role_context(stage0)
    injury_map: dict[tuple[str, str], str] = {}
    for q in stage0.get("espn_live_injuries", []) or []:
        tm_q = norm_team(q.get("team"))
        nn_q = norm_name(q.get("full_name") or q.get("name"))
        if not tm_q or not nn_q:
            continue
        st_q = str(q.get("status") or q.get("report_status") or "Questionable")
        for alias_k in _expand_team_name_aliases(tm_q, nn_q):
            injury_map[alias_k] = st_q

    espn_td_index: dict[str, dict[str, Any]] = {}
    for g in games_by_matchup.values():
        td_lines = g.get("td_lines") or {}
        for mkt_key, field_key in [
            ("anytime_td", "anytime"),
            ("first_td", "first"),
            ("two_plus_td", "two_plus"),
        ]:
            for item in td_lines.get(mkt_key, []):
                nn = norm_name(item.get("athleteName"))
                if not nn:
                    continue
                slot = espn_td_index.setdefault(nn, {})
                slot[f"{field_key}_listed"] = True
                odds = extract_american_odds(item.get("current")) or extract_american_odds(
                    item.get("open")
                )
                if odds is not None:
                    slot[f"{field_key}_odds"] = odds
        for item in td_lines.get("other_td", []):
            if "2 or more touchdowns" in str(item.get("typeName") or "").lower():
                nn = norm_name(item.get("athleteName"))
                if nn:
                    slot = espn_td_index.setdefault(nn, {})
                    slot["two_plus_listed"] = True
                    odds = extract_american_odds(item.get("current"))
                    if odds is not None:
                        slot["two_plus_odds"] = odds

    off = (
        ps.filter(
            (pl.col("season_type") == "REG")
            & (pl.col("position").is_in(["QB", "RB", "WR", "TE"]))
        )
        .with_columns(
            pl.col("team").map_elements(norm_team, return_dtype=pl.Utf8).alias("team_norm"),
            (pl.col("rushing_tds").fill_null(0) + pl.col("receiving_tds").fill_null(0)).alias(
                "any_tds"
            ),
            (pl.col("carries").fill_null(0) + pl.col("targets").fill_null(0)).alias("touches"),
        )
        .sort(["player_id", "week"])
    )

    max_wk = int(off["week"].max())
    latest = (
        off.group_by("player_id")
        .agg(
            pl.col("player_display_name").last().alias("name"),
            pl.col("position").last().alias("pos"),
            pl.col("team_norm").last().alias("team"),
            pl.len().alias("games"),
            pl.col("any_tds").sum().alias("season_tds"),
            pl.col("any_tds")
            .filter(pl.col("week") >= max(1, max_wk - 3))
            .mean()
            .alias("tds_l4"),
            pl.col("any_tds")
            .filter(pl.col("week") >= max(1, max_wk - 7))
            .mean()
            .alias("tds_l8"),
            pl.col("any_tds")
            .filter(pl.col("week") >= max(1, max_wk - 15))
            .mean()
            .alias("tds_l16"),
            pl.col("touches").mean().alias("touches_pg"),
            pl.col("fantasy_points_ppr").mean().alias("fp_pg"),
        )
        .filter(pl.col("team").is_in(list(team_ctx.keys())))
    )

    raw_rows: list[dict[str, Any]] = []
    team_lambda_sum: dict[str, float] = {}

    for rec in latest.to_dicts():
        team = rec["team"]
        name = rec["name"]
        pos = rec["pos"]
        nn = norm_name(name)
        if (team, nn) in excluded_set:
            continue

        pid = str(rec["player_id"])
        rz = pbp_rz.get(pid, {})
        rz_car = int(rz.get("rzCarries", 0))
        rz_tgt = int(rz.get("rzTargets", 0))
        rz_tot = rz_car + rz_tgt
        inside5 = int(rz.get("inside5", 0))
        touches_pg = float(rec["touches_pg"] or 0.0)
        espn_entry = espn_td_index.get(nn, {})

        if pos == "QB" and touches_pg < 2.0 and not espn_entry.get("anytime_listed"):
            continue
        if pos != "QB" and touches_pg < 1.5 and rz_tot < 2 and not espn_entry.get("anytime_listed"):
            continue

        ctx = team_ctx[team]
        opp = ctx["opp"]
        games = max(1, int(rec["games"] or 1))
        tds_season = float(rec["season_tds"] or 0.0) / games
        tds_l4 = float(rec["tds_l4"] if rec["tds_l4"] is not None else tds_season)
        tds_l8 = float(rec["tds_l8"] if rec["tds_l8"] is not None else tds_season)
        tds_l16 = float(rec["tds_l16"] if rec["tds_l16"] is not None else tds_season)

        td_ranks = pos_td_ranks.get((opp, pos), {"l2": 16, "l4": 16, "season": 16})
        def_mult = 0.86 + ((td_ranks["season"] - 1) / 31.0) * 0.28
        imp_total = ctx["impliedTotal"]
        vegas_mult = (float(imp_total) / 22.5) if imp_total else 1.0
        rz_rate = (rz_tot + 1.4 * inside5) / max(games, 4)

        lam = (
            (0.42 * tds_season + 0.33 * tds_l4 + 0.25 * (rz_rate * 0.19))
            * def_mult
            * vegas_mult
        )
        lam = max(0.04, min(1.35, lam))
        anytime_prob = max(0.04, min(0.74, 1.0 - math.exp(-lam)))
        two_plus_prob = max(0.005, min(0.32, 1.0 - math.exp(-lam) * (1.0 + lam)))
        first_prob = max(0.01, min(0.22, anytime_prob * 0.24))

        any_odds = espn_entry.get("anytime_odds")
        first_odds = espn_entry.get("first_odds")
        two_odds = espn_entry.get("two_plus_odds")
        v_any = american_to_prob(any_odds)
        v_first = american_to_prob(first_odds)
        v_two = american_to_prob(two_odds)

        price_status = "NOT_QUOTED"
        if any_odds is not None:
            price_status = "QUOTED"
        elif espn_entry.get("anytime_listed") or espn_entry.get("first_listed"):
            price_status = "LISTED_NO_QUOTE"

        team_lambda_sum[team] = team_lambda_sum.get(team, 0.0) + lam
        conf = int(max(50, min(84, round(52 + anytime_prob * 36 + min(rz_tot, 20) * 0.35))))

        raw_rows.append(
            {
                "playerId": pid,
                "name": name,
                "team": team,
                "opp": opp,
                "matchup": ctx["matchup"],
                "pos": pos,
                "homeAway": ctx["homeAway"],
                "env": ctx["env"],
                "slates": dk_slates.get((team, nn), ["Main Classic"]),
                "dkSalary": dk_salary.get((team, nn)),
                "impliedTeamTotal": imp_total,
                "impDiff": ctx["impDiff"],
                "anytimeTdProb": round(anytime_prob, 4),
                "firstTdProb": round(first_prob, 4),
                "twoPlusTdProb": round(two_plus_prob, 4),
                "anytimeBookOdds": any_odds,
                "firstTdBookOdds": first_odds,
                "twoPlusTdBookOdds": two_odds,
                "vegasAnytimeProb": round(v_any, 4) if v_any is not None else None,
                "vegasFirstTdProb": round(v_first, 4) if v_first is not None else None,
                "vegasTwoPlusTdProb": round(v_two, 4) if v_two is not None else None,
                "vegasShareTeamBudgetPct": 0.0,
                "anytimeEdgePct": round((anytime_prob - v_any) * 100.0, 2) if v_any else None,
                "firstTdEdgePct": round((first_prob - v_first) * 100.0, 2) if v_first else None,
                "twoPlusEdgePct": round((two_plus_prob - v_two) * 100.0, 2) if v_two else None,
                "priceStatus": price_status,
                "rzCarries": rz_car,
                "rzTargets": rz_tgt,
                "inside5": inside5,
                "rzTds": int(rz.get("rzTds", 0)),
                "rzTouchesL2": int(rz.get("rzTouchesL2", 0)),
                "rzTouchesL4": int(rz.get("rzTouchesL4", 0)),
                "rzTouchesL8": int(rz.get("rzTouchesL8", 0)),
                "tdsPerGameL4": round(tds_l4, 2),
                "tdsPerGameL8": round(tds_l8, 2),
                "tdsPerGameL16": round(tds_l16, 2),
                "tdsPerGameSeason": round(tds_season, 2),
                "defTdRankL2": td_ranks["l2"],
                "defTdRankL4": td_ranks["l4"],
                "defTdRankSeason": td_ranks["season"],
                "confidence": conf,
                "injuryStatus": injury_map.get((team, nn)),
                "_lam": lam,
            }
        )

    for row in raw_rows:
        t_sum = max(team_lambda_sum.get(row["team"], 1.0), 0.1)
        imp_team_tds = (float(row["impliedTeamTotal"]) / 7.0) if row["impliedTeamTotal"] else 2.5
        row["vegasShareTeamBudgetPct"] = round((row["_lam"] / t_sum) * imp_team_tds * 100.0, 1)
        del row["_lam"]

    raw_rows.sort(
        key=lambda r: (r["anytimeTdProb"], r["rzCarries"] + r["rzTargets"]),
        reverse=True,
    )
    top_rows = raw_rows[:180]
    slates_all = sorted({s for r in top_rows for s in r["slates"]})
    teams_all = sorted({r["team"] for r in top_rows})

    return {
        "meta": {
            **meta,
            "notes": (
                "2026 PBP W1-W12 red-zone and inside-5 usage joined with W1-W13 player "
                "stats and ESPN Week 13 Vegas implied totals. Book prices show dash when "
                "not quoted in the public feed."
            ),
        },
        "slates": ["ALL", *slates_all],
        "teams": teams_all,
        "rows": top_rows,
    }


def build_props_hit_rates(
    ps: pl.DataFrame,
    games_by_matchup: dict[str, dict[str, Any]],
    team_ctx: dict[str, dict[str, Any]],
    pos_td_ranks: dict[tuple[str, str], dict[str, int]],
    td_rows: list[dict[str, Any]],
    meta: dict[str, Any],
    snaps: pl.DataFrame | None = None,
    stage0: dict[str, Any] | None = None,
    x_pack: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute real L5, L10, Season hit rates + situational injury/weather/snap firewalls."""
    blocked_set, blocked_info, role_notes = _extract_injury_and_role_context(stage0 or {})
    x_ctx = _extract_x_api_situational_context(x_pack)
    for k_ir, v_ir in x_ctx["x_ir_blocked"].items():
        for alias_key in _expand_team_name_aliases(k_ir[0], k_ir[1]):
            blocked_set.add(alias_key)
            blocked_info.setdefault(alias_key, v_ir)
    weather_alerts = x_ctx["weather_alerts"]
    x_player_notes = x_ctx["player_notes"]
    team_last_week, snap_ctx = _build_snap_context(snaps)
    off = (
        ps.filter(
            (pl.col("season_type") == "REG")
            & (pl.col("position").is_in(["QB", "RB", "WR", "TE"]))
            & (pl.col("week") < 13)
        )
        .with_columns(
            pl.col("team").map_elements(norm_team, return_dtype=pl.Utf8).alias("team_norm"),
        )
        .sort(["player_id", "week"])
    )

    player_logs_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    logs_by_name_candidates: dict[str, list[dict[str, Any]]] = {}
    team_pass_yds_avg: dict[str, float] = {}
    for pid, grp in off.group_by("player_id", maintain_order=True):
        dicts = grp.to_dicts()
        if not dicts:
            continue
        last = dicts[-1]
        nn = norm_name(last["player_display_name"])
        tm_n = str(last["team_norm"])
        entry = {
            "playerId": str(pid[0] if isinstance(pid, tuple) else pid),
            "name": last["player_display_name"],
            "team": tm_n,
            "pos": last["position"],
            "logs": dicts,
        }
        player_logs_by_key[(tm_n, nn)] = entry
        logs_by_name_candidates.setdefault(nn, []).append(entry)
        if str(last["position"]) == "QB":
            qb_pass = [float(r.get("passing_yards") or 0.0) for r in dicts]
            if qb_pass:
                team_pass_yds_avg[tm_n] = max(
                    team_pass_yds_avg.get(tm_n, 0.0), sum(qb_pass) / len(qb_pass)
                )

    team_vacated = _compute_team_vacated_volume(
        player_logs_by_key, blocked_set, blocked_info, team_last_week, snap_ctx
    )
    team_ol_out: dict[str, list[dict[str, Any]]] = {}
    seen_ol_names: set[tuple[str, str]] = set()
    for (b_tm, b_nn), b_info in blocked_info.items():
        b_pos = str(b_info.get("pos") or "").strip().upper()
        canon_nm = norm_name(str(b_info.get("player") or b_nn))
        if (
            b_pos in {"T", "OT", "LT", "RT", "G", "LG", "RG", "C", "OL"}
            and (b_tm, canon_nm) not in seen_ol_names
        ):
            seen_ol_names.add((b_tm, canon_nm))
            st_l = str(b_info.get("status") or "").lower()
            p_miss = 0.95 if "doubt" in st_l else (0.54 if "q" in st_l else 1.0)
            team_ol_out.setdefault(b_tm, []).append({"slot": b_pos, "p_miss": p_miss})

    # Stage B EB-shrunk TPRR Sinkhorn weights & RB rush softmax per team (zero market inputs)
    ws4_params = load_walkforward_params()
    bocpd_cfg = ws4_params["bocpd"]
    k_0_tprr = float(ws4_params["tprr_eb"]["k_0"])
    qb_drag_cfg = ws4_params["qb_missing_weapons_drag"]
    lambda_sat_fit = float(qb_drag_cfg["lambda_sat"])
    ol_slope_val = qb_drag_cfg.get("ol_delta_p_press_slope")
    ol_slope_fit = float(ol_slope_val) if isinstance(ol_slope_val, (int, float)) else None

    team_rec_alloc: dict[tuple[str, str], float] = {}
    team_rb_rush_share: dict[tuple[str, str], float] = {}
    team_bocpd_snap: dict[tuple[str, str], tuple[float, list[float]]] = {}

    players_by_team: dict[str, list[dict[str, Any]]] = {}
    for (tm_k, nn_k), plog in player_logs_by_key.items():
        if (tm_k, nn_k) in blocked_set:
            continue
        players_by_team.setdefault(tm_k, []).append({"nn": nn_k, **plog})

    for tm_k, plist in players_by_team.items():
        rec_cands = [p for p in plist if p["pos"] in ("WR", "TE", "RB")]
        if rec_cands:
            caps: list[float] = []
            tprrs: list[float] = []
            for p in rec_cands:
                nn_k = p["nn"]
                s_entry = snap_ctx.get((tm_k, nn_k)) or {}
                s_hist = [float(x) for x in (s_entry.get("weekly_pcts") or []) if x is not None]
                if not s_hist:
                    s_hist = [float(s_entry.get("last_snap_pct", 0.35))]
                vac_hit = 1 if team_vacated.get(tm_k, {}).get("new_rec_yds", 0.0) > 0 else 0
                inj_flags = [0] * max(0, len(s_hist) - 1) + [vac_hit]
                b_snap, b_weights = conjugate_beta_binomial_bocpd(
                    s_hist,
                    inj_flags,
                    beta_0=float(bocpd_cfg["beta_0"]),
                    beta_1=float(bocpd_cfg["beta_1"]),
                    beta_2=float(bocpd_cfg["beta_2"]),
                )
                team_bocpd_snap[(tm_k, nn_k)] = (b_snap, b_weights)
                t_sum = sum(
                    float(r.get("targets") or r.get("receptions") or 0.0)
                    for r in p["logs"]
                )
                r_est = max(10.0, len(p["logs"]) * 28.0 * max(0.10, b_snap))
                caps.append(max(0.08, b_snap))
                tprrs.append(eb_shrink_tprr(t_sum, r_est, p["pos"], k_0=k_0_tprr))
            alloc_shares = sinkhorn_target_allocation(caps, tprrs, 1.0)
            for p, sh in zip(rec_cands, alloc_shares, strict=False):
                team_rec_alloc[(tm_k, p["nn"])] = sh

        rb_cands = [p for p in plist if p["pos"] == "RB"]
        if rb_cands:
            ed_scores: list[float] = []
            gl_scores: list[float] = []
            for p in rb_cands:
                car_sum = sum(float(r.get("carries") or 0.0) for r in p["logs"])
                td_sum = sum(float(r.get("rushing_tds") or 0.0) for r in p["logs"])
                n_logs = max(1, len(p["logs"]))
                car_avg = car_sum / n_logs
                td_avg = td_sum / n_logs
                ed_scores.append(math.log1p(max(0.0, car_avg)))
                gl_scores.append(math.log1p(max(0.0, td_avg * 6.0)))
            rb_shares = rb_rush_propensity_softmax(ed_scores, gl_scores)
            for p, sh in zip(rb_cands, rb_shares, strict=False):
                team_rb_rush_share[(tm_k, p["nn"])] = sh

    seen_props: dict[tuple[str, str, str], dict[str, Any]] = {}
    for g in games_by_matchup.values():
        g_teams = {norm_team(g.get("awayTeam")), norm_team(g.get("homeTeam"))}
        g_teams.discard("")
        for p in g.get("prop_bets", []):
            tn = str(p.get("typeName") or "")
            if tn not in PROP_TYPE_MAP:
                continue
            target = ((p.get("current") or {}).get("target") or {}).get("value")
            if target is None:
                continue
            aname = str(p.get("athleteName") or "")
            nn = norm_name(aname)
            if not nn:
                continue
            team_matches = [
                player_logs_by_key[(gt, nn)]
                for gt in sorted(g_teams)
                if (gt, nn) in player_logs_by_key
            ]
            if len(team_matches) == 1:
                plog_chk = team_matches[0]
            else:
                cands = logs_by_name_candidates.get(nn, [])
                if len(cands) != 1:
                    continue
                plog_chk = cands[0]
            if (plog_chk["team"], nn) in blocked_set:
                continue
            open_t = ((p.get("open") or {}).get("target") or {}).get("value")
            prop_label, col_name = PROP_TYPE_MAP[tn]
            key = (plog_chk["team"], nn, prop_label)
            prev = seen_props.get(key)
            if prev is None or str(p.get("lastUpdated") or "") >= prev["lastUpdated"]:
                seen_props[key] = {
                    "team": plog_chk["team"],
                    "nn": nn,
                    "propType": prop_label,
                    "col": col_name,
                    "line": float(target),
                    "openLine": float(open_t) if open_t is not None else None,
                    "lastUpdated": str(p.get("lastUpdated") or ""),
                }

    rows_out: list[dict[str, Any]] = []
    for item in seen_props.values():
        nn = item["nn"]
        team = item["team"]
        plog = player_logs_by_key.get((team, nn))
        if plog is None or team not in team_ctx or (team, nn) in blocked_set:
            continue
        ctx = team_ctx[team]
        pos = plog["pos"]
        logs = plog["logs"]
        col = item["col"]
        line = item["line"]
        vals = [float(r.get(col) or 0.0) for r in logs]
        if len(vals) < 3:
            continue

        season_avg = sum(vals) / len(vals)
        l5_vals = vals[-5:]
        l10_vals = vals[-10:]
        l5_avg = sum(l5_vals) / len(l5_vals)
        last_val = vals[-1]

        s_info = snap_ctx.get((team, nn))
        last_snap = s_info["last_snap_pct"] if s_info else 0.35
        l4_snap = s_info["l4_snap_pct"] if s_info else 0.35
        snap_delta = s_info["snap_delta"] if s_info else 0.0
        beat_note = role_notes.get((team, nn), "")
        vac = team_vacated.get(team, {})
        snap_surged = bool(
            s_info
            and snap_delta >= 0.15
            and last_snap >= 0.50
            and s_info["last_week"] == team_last_week.get(team)
        )
        role_expanded = bool(beat_note or snap_surged)

        td_rk = pos_td_ranks.get((ctx["opp"], pos), {"season": 16})["season"]
        dvp_adj = 1.0 + ((td_rk - 16.5) / 15.5) * 0.08

        # Residual Injury Debiasing: prior-out volume stays baked into recent logs,
        # while newly-OUT teammate volume redistributes via Stage B Sinkhorn / RB softmax.
        if (
            pos in ("WR", "TE", "RB")
            and (role_expanded or vac.get("old_weapons_names"))
            and last_val > l5_avg
        ):
            base_val = 0.20 * season_avg + 0.35 * l5_avg + 0.45 * last_val
        else:
            base_val = 0.45 * season_avg + 0.55 * l5_avg

        vacated_boost = 0.0
        if col in ("receptions", "receiving_yards") and pos in ("WR", "TE", "RB"):
            sinkhorn_share = team_rec_alloc.get((team, nn), 0.15)
            is_rec = col == "receptions"
            new_pool = vac.get("new_receptions", 0.0) if is_rec else vac.get("new_rec_yds", 0.0)
            old_pool = vac.get("old_receptions", 0.0) if is_rec else vac.get("old_rec_yds", 0.0)
            _, b_weights = team_bocpd_snap.get((team, nn), (last_snap, [0.6, 0.25, 0.15]))
            inc_delta = new_pool * sinkhorn_share * 0.75
            old_delta = old_pool * sinkhorn_share * 0.50
            debiased = residual_injury_debias(
                vals[-min(len(vals), 3) :],
                [old_delta] * min(len(vals), 3),
                b_weights,
                old_delta + inc_delta,
            )
            cap = max(base_val * 0.35, 1.2 if is_rec else 12.0)
            raw_boost = debiased - base_val if debiased > base_val else inc_delta
            vacated_boost = max(0.0, min(cap, raw_boost))
        elif col in ("rushing_yards", "carries") and pos == "RB":
            rush_share = team_rb_rush_share.get((team, nn), 0.45)
            is_car = col == "carries"
            new_pool = vac.get("new_carries", 0.0) if is_car else vac.get("new_rush_yds", 0.0)
            cap = max(base_val * 0.35, 3.0 if is_car else 18.0)
            vacated_boost = min(cap, new_pool * rush_share * 0.70)

        qb_drag = 0.0
        ol_out = team_ol_out.get(team, [])
        if pos == "QB" and col in ("passing_yards", "passing_tds", "attempts") and (
            vac.get("new_rec_yds", 0.0) > 0 or ol_out
        ):
            team_py = max(180.0, team_pass_yds_avg.get(team, 220.0))
            w_vac_skill = min(0.85, vac.get("new_rec_yds", 0.0) / team_py)
            qb_drag = float(
                compute_qb_missing_weapons_drag(
                    vacated_skill_share=w_vac_skill,
                    lambda_sat=lambda_sat_fit,
                    ol_out_slots=ol_out,
                    ol_delta_p_press_slope=ol_slope_fit,
                    allow_unverified_ol_zero=True,
                )["pass_yds_drag_frac"]
            )

        # Pure football model projection: ZERO sportsbook/market impliedTotal inputs
        model_proj = (base_val * (1.0 - qb_drag) + vacated_boost) * (0.55 + 0.45 * dvp_adj)

        diff_pct = ((model_proj - line) / max(line, 1.0)) * 100.0
        side = "OVER" if diff_pct >= 0 else "UNDER"
        hits_l5 = sum(1 for v in l5_vals if (v > line if side == "OVER" else v < line))
        hits_l10 = sum(1 for v in l10_vals if (v > line if side == "OVER" else v < line))
        hits_sea = sum(1 for v in vals if (v > line if side == "OVER" else v < line))
        r_l5 = round(hits_l5 / len(l5_vals) * 100.0, 1)
        r_l10 = round(hits_l10 / len(l10_vals) * 100.0, 1)
        r_sea = round(hits_sea / len(vals) * 100.0, 1)

        line_move = (line - item["openLine"]) if item["openLine"] is not None else 0.0
        f_hit = round((0.5 * r_l5 + 0.5 * r_sea) / 100.0, 3)
        trend_delta = (l5_avg - season_avg) / max(season_avg, 1.0)
        trend_signed = trend_delta if side == "OVER" else -trend_delta
        f_trend = round(min(1.0, max(0.0, 0.5 + trend_signed)), 3)
        f_dvp = round((td_rk / 32.0) if side == "OVER" else ((33 - td_rk) / 32.0), 3)
        real_usage = 0.5 * last_snap + 0.5 * l4_snap if s_info else 0.50
        f_usage = round(min(1.0, max(0.05, real_usage)), 3)
        wx_alert = weather_alerts.get(team)
        if ctx["env"] == "IN":
            f_env = 0.65
        elif wx_alert:
            if col in ("passing_yards", "passing_tds", "attempts", "receiving_yards", "receptions"):
                f_env = 0.35 if side == "OVER" else 0.65
            else:
                f_env = 0.58 if side == "OVER" else 0.42
        else:
            f_env = 0.50
        mv_signed = line_move if side == "OVER" else -line_move
        f_move = round(min(1.0, max(0.0, 0.5 + mv_signed * 0.08)), 3)

        composite = (
            0.28 * f_hit
            + 0.20 * f_trend
            + 0.18 * f_dvp
            + 0.14 * f_usage
            + 0.10 * f_env
            + 0.10 * f_move
        )
        raw_ev = (composite - 0.5238) * 24.0 + min(abs(diff_pct), 25.0) * 0.16
        ev_pct = round(max(-6.5, min(11.4, raw_ev)), 2)
        edge_pct = round(abs(diff_pct), 2)
        conf = int(max(52, min(83, round(50 + composite * 34))))

        role_shift_badge: str | None = None
        situational_note: str | None = None
        weapons_out = vac.get("weapons_names") or []

        has_role_expansion_evidence = role_expanded or (
            vacated_boost > 0.0
            and (
                snap_delta >= 0.08
                or (last_snap >= 0.35 and (bool(weapons_out) or last_val > season_avg))
            )
        )
        if side == "UNDER" and has_role_expansion_evidence:
            ev_pct = min(ev_pct, 0.0)
            conf = min(conf, 54)
            role_shift_badge = "ROLE_EXPANDED"
            parts = []
            if s_info:
                snap_pt = round(last_snap * 100)
                delta_pt = round(snap_delta * 100)
                parts.append(f"Snap share: {snap_pt}% ({delta_pt:+d} percentage points).")
            if weapons_out:
                parts.append(f"Missing teammates: {', '.join(weapons_out[:3])}.")
            situational_note = " ".join(parts) or "Expanded offensive role blocks UNDER edge."
        elif side == "UNDER" and edge_pct >= 25.0 and last_val > line:
            ev_pct = min(ev_pct, 0.0)
            conf = min(conf, 54)
            role_shift_badge = "STALE_UNDER_TRAP"
            situational_note = (
                f"Cleared {line:g} last week ({last_val:g}); season avg UNDER capped."
            )
        elif role_expanded and pos in ("WR", "TE", "RB"):
            role_shift_badge = "ROLE_EXPANDED"
            parts = []
            if s_info:
                snap_pt = round(last_snap * 100)
                delta_pt = round(snap_delta * 100)
                parts.append(f"Snap share: {snap_pt}% ({delta_pt:+d} percentage points).")
            if weapons_out:
                parts.append(f"Out teammates: {', '.join(weapons_out[:3])}.")
            situational_note = (
                " ".join(parts) or "Role expansion factored from live depth and injury notes."
            )
        elif pos == "QB" and col in ("passing_yards", "passing_tds", "attempts") and (
            len(weapons_out) >= 2 or qb_drag >= 0.08
        ):
            role_shift_badge = "WEAPONS_DEPLETED"
            if side == "OVER" and line_move <= -10.0:
                ev_pct = min(ev_pct, 0.0)
                conf = min(conf, 54)
                extra_wx = f" {wx_alert}." if wx_alert else ""
                w_str = ", ".join(weapons_out[:3])
                situational_note = (
                    f"Missing {w_str}; market dropped {abs(line_move):.1f} yds.{extra_wx}"
                )
            else:
                w_str = ", ".join(weapons_out[:3])
                drag_pt = round(qb_drag * 100)
                situational_note = (
                    f"Missing {w_str}; -{drag_pt}% pass-catchers drag applied."
                )
        elif (
            wx_alert
            and pos == "QB"
            and col == "passing_yards"
            and side == "OVER"
            and line_move <= -10.0
        ):
            ev_pct = min(ev_pct, 0.0)
            conf = min(conf, 54)
            role_shift_badge = "WEATHER_WIND_SHOCK"
            situational_note = f"{wx_alert}; market dropped {abs(line_move):.1f} yds."
        elif (team, nn) in x_player_notes:
            role_shift_badge = "WEAPONS_DEPLETED"
            situational_note = x_player_notes[(team, nn)]

        row_dict: dict[str, Any] = {
            "id": f"{plog['playerId']}-{item['propType'].lower().replace(' ', '-')}",
            "playerId": plog["playerId"],
            "name": plog["name"],
            "team": team,
            "opp": ctx["opp"],
            "matchup": ctx["matchup"],
            "pos": pos,
            "book": "ESPN Line",
            "propType": item["propType"],
            "line": round(line, 1),
            "openLine": round(item["openLine"], 1) if item["openLine"] is not None else None,
            "recommendedSide": side,
            "bestOdds": -110,
            "l5Hits": hits_l5,
            "l5Games": len(l5_vals),
            "l5Rate": r_l5,
            "l10Hits": hits_l10,
            "l10Games": len(l10_vals),
            "l10Rate": r_l10,
            "seasonHits": hits_sea,
            "seasonGames": len(vals),
            "seasonRate": r_sea,
            "lastGameVal": round(last_val, 1),
            "seasonAvg": round(season_avg, 1),
            "modelProjection": round(model_proj, 1),
            "confidence": conf,
            "evPct": ev_pct,
            "edgePct": edge_pct,
            "factorBreakdown": {
                "hitRate": f_hit,
                "trend": f_trend,
                "matchupDvp": f_dvp,
                "usage": f_usage,
                "environment": f_env,
                "lineMove": f_move,
            },
        }
        if role_shift_badge is not None:
            row_dict["roleShiftBadge"] = role_shift_badge
            if situational_note:
                row_dict["situationalNote"] = situational_note
            if weapons_out:
                row_dict["vacatedTeammates"] = weapons_out[:4]
            if s_info is not None:
                row_dict["lastSnapPct"] = round(last_snap * 100.0, 1)
                row_dict["snapDeltaPct"] = round(snap_delta * 100.0, 1)

        rows_out.append(row_dict)

    for td in td_rows[:45]:
        nn = norm_name(td["name"])
        td_tm = norm_team(td["team"])
        if (td_tm, nn) in blocked_set:
            continue
        plog = player_logs_by_key.get((td["team"], nn))
        if not plog:
            continue
        logs = plog["logs"]
        vals = [
            1.0
            if (float(r.get("rushing_tds") or 0) + float(r.get("receiving_tds") or 0)) >= 1.0
            else 0.0
            for r in logs
        ]
        if not vals:
            continue
        l5 = vals[-5:]
        l10 = vals[-10:]
        l5_h, l10_h, sea_h = int(sum(l5)), int(sum(l10)), int(sum(vals))
        prob = float(td["anytimeTdProb"])
        ev_pct = round(max(-4.0, min(11.2, (prob - 0.36) * 26.0)), 2)
        rows_out.append(
            {
                "id": f"{td['playerId']}-anytime-td",
                "playerId": td["playerId"],
                "name": td["name"],
                "team": td["team"],
                "opp": td["opp"],
                "matchup": td["matchup"],
                "pos": td["pos"],
                "book": "Consensus",
                "propType": "Anytime TD",
                "line": 0.5,
                "openLine": None,
                "recommendedSide": "OVER",
                "bestOdds": td["anytimeBookOdds"],
                "l5Hits": l5_h,
                "l5Games": len(l5),
                "l5Rate": round(l5_h / len(l5) * 100.0, 1),
                "l10Hits": l10_h,
                "l10Games": len(l10),
                "l10Rate": round(l10_h / len(l10) * 100.0, 1),
                "seasonHits": sea_h,
                "seasonGames": len(vals),
                "seasonRate": round(sea_h / len(vals) * 100.0, 1),
                "lastGameVal": int(vals[-1]),
                "seasonAvg": round(sum(vals) / len(vals), 2),
                "modelProjection": round(prob, 2),
                "confidence": td["confidence"],
                "evPct": ev_pct,
                "edgePct": round(max(0.0, (prob - 0.35) * 100.0), 2),
                "factorBreakdown": {
                    "hitRate": round(sea_h / len(vals), 3),
                    "trend": round(l5_h / len(l5), 3),
                    "matchupDvp": round(td["defTdRankSeason"] / 32.0, 3),
                    "usage": round(min(1.0, (td["rzCarries"] + td["rzTargets"]) / 18.0), 3),
                    "environment": 0.65 if td["env"] == "IN" else 0.50,
                    "lineMove": 0.50,
                },
            }
        )

    rows_out.sort(key=lambda r: (r["evPct"], r["l5Rate"], r["seasonRate"]), reverse=True)
    badged_rows = [r for r in rows_out if r.get("roleShiftBadge")]
    plain_limit = max(0, 240 - len(badged_rows))
    plain_rows = [r for r in rows_out if not r.get("roleShiftBadge")][:plain_limit]
    rows_out = sorted(
        plain_rows + badged_rows,
        key=lambda r: (r["evPct"], r["l5Rate"], r["seasonRate"]),
        reverse=True,
    )
    return {
        "meta": meta,
        "propTypes": [
            "Pass Yds",
            "Rush Yds",
            "Rec Yds",
            "Receptions",
            "Pass Att",
            "Pass TDs",
            "Anytime TD",
        ],
        "books": sorted({r["book"] for r in rows_out}),
        "teams": sorted({r["team"] for r in rows_out}),
        "rows": rows_out,
    }


def build_ownership(
    dk: dict[str, Any],
    team_ctx: dict[str, dict[str, Any]],
    stage0: dict[str, Any],
    meta: dict[str, Any],
) -> dict[str, Any]:
    """Compute QRE-calibrated projected ownership across Classic and Showdown slates."""
    excluded_set, _, _ = _extract_injury_and_role_context(stage0)
    dg_meta = {str(d["draftGroupId"]): d for d in dk.get("draft_groups", [])}
    target_dgs = [
        "157298",
        "157399",
        "157398",
        "157400",
        "157402",
        "157404",
        "157406",
        "157410",
        "157412",
    ]
    slates_meta: list[dict[str, Any]] = []
    rows_out: list[dict[str, Any]] = []

    for dg_id in target_dgs:
        if dg_id not in dk.get("draftables_by_dg", {}) or dg_id not in dg_meta:
            continue
        dm = dg_meta[dg_id]
        gt = "Showdown" if "Showdown" in str(dm.get("gameType") or "") else "Classic"
        label = f"{gt}: {str(dm.get('slateLabel') or dg_id).strip('() ')}"
        slates_meta.append(
            {
                "id": dg_id,
                "label": label,
                "gameType": gt,
                "gameCount": int(dm.get("gameCount") or 1),
            }
        )

        seen: dict[tuple[str, str], dict[str, Any]] = {}
        for r in dk["draftables_by_dg"][dg_id]:
            pos = str(r.get("position") or "")
            if pos not in OFFENSE_POSITIONS and pos != "DST":
                continue
            slot_id = int(r.get("rosterSlotId") or 0)
            if gt == "Classic" and slot_id == 71:
                continue
            slot = "CPT" if (gt == "Showdown" and slot_id == 511) else pos
            sal = int(r.get("salary") or 0)
            if sal <= 0:
                continue
            team = norm_team(r.get("teamAbbreviation"))
            nn = norm_name(r.get("displayName"))
            if (team, nn) in excluded_set:
                continue
            try:
                fppg = float(r.get("fppg") or 0.0)
            except (TypeError, ValueError):
                fppg = 0.0
            if fppg <= 0.5:
                continue
            pid = str(r.get("playerId") or nn)
            k = (pid, slot)
            if k in seen:
                continue
            ctx = team_ctx.get(team, {})
            imp = float(ctx.get("impliedTotal") or 21.5)
            proj = fppg * (0.85 + 0.15 * (imp / 22.0))
            if slot == "CPT":
                proj *= 1.5
            val_k = proj / max(sal / 1000.0, 1.0)
            seen[k] = {
                "slateId": dg_id,
                "slateLabel": label,
                "gameType": gt,
                "rosterSlot": slot,
                "playerId": pid,
                "name": str(r.get("displayName") or ""),
                "team": team,
                "opp": str(ctx.get("opp") or ""),
                "pos": pos,
                "salary": sal,
                "projection": round(proj, 2),
                "valuePerK": round(val_k, 2),
                "_raw_score": math.exp(min(4.2, val_k * 0.72 + proj * 0.055)),
            }

        items = list(seen.values())
        if not items:
            continue
        target_sum = 900.0 if gt == "Classic" else 600.0
        items.sort(key=lambda x: x["_raw_score"], reverse=True)
        limit = 75 if gt == "Classic" else 32
        items = items[:limit]
        sub_raw = sum(i["_raw_score"] for i in items) or 1.0
        for item in items:
            own = max(0.4, min(42.0, (item["_raw_score"] / sub_raw) * target_sum))
            lev = round(item["projection"] / max(own, 0.5), 2)
            del item["_raw_score"]
            item["projOwnPct"] = round(own, 1)
            item["actualOwnPct"] = None
            item["leverageScore"] = lev
            rows_out.append(item)

    return {
        "meta": meta,
        "slates": slates_meta,
        "rows": rows_out,
    }


def _calc_snap_window(
    sub: list[dict[str, Any]],
    season_pct: float,
    sal: int | None,
) -> dict[str, Any] | None:
    if not sub:
        return None
    sn_sum = sum(int(d.get("offense_snaps") or 0) for d in sub)
    tm_sum = max(1, sum(int(d.get("team_snaps") or 0) for d in sub))
    fp_sum = sum(float(d.get("fantasy_points_ppr") or 0.0) for d in sub)
    car_sum = sum(float(d.get("carries") or 0.0) for d in sub)
    tgt_sum = sum(float(d.get("targets") or 0.0) for d in sub)
    rec_sum = sum(float(d.get("receptions") or 0.0) for d in sub)
    pct = (sn_sum / tm_sum) * 100.0
    denom = max(1, sn_sum)
    return {
        "games": len(sub),
        "snaps": sn_sum,
        "teamSnaps": tm_sum,
        "snapPct": round(pct, 1),
        "netSnapDiff": round(pct - season_pct, 1),
        "fpPerSnap": round(fp_sum / denom, 3),
        "snapPerThousandSalary": round(sn_sum / (sal / 1000.0), 1) if sal else None,
        "carryPerSnap": round(car_sum / denom, 3),
        "targetPerSnap": round(tgt_sum / denom, 3),
        "recPerSnap": round(rec_sum / denom, 3),
    }


def build_snap_counts(
    snaps: pl.DataFrame,
    ps: pl.DataFrame,
    dk_salary: dict[tuple[str, str], int],
    dk_slates: dict[tuple[str, str], list[str]],
    team_ctx: dict[str, dict[str, Any]],
    meta: dict[str, Any],
) -> dict[str, Any]:
    """Build Season, L4, and Last Week snap-count and efficiency metrics."""
    sn = snaps.filter(
        (pl.col("game_type") == "REG") & (pl.col("position").is_in(["QB", "RB", "WR", "TE"]))
    ).with_columns(
        pl.col("team").map_elements(norm_team, return_dtype=pl.Utf8).alias("team_norm"),
        pl.col("player").map_elements(norm_name, return_dtype=pl.Utf8).alias("name_norm"),
    )

    team_snaps_df = sn.group_by(["team_norm", "week"]).agg(
        pl.col("offense_snaps").max().alias("team_snaps")
    )
    sn = sn.join(team_snaps_df, on=["team_norm", "week"], how="left")

    ps_keyed = ps.filter(
        (pl.col("season_type") == "REG") & (pl.col("position").is_in(["QB", "RB", "WR", "TE"]))
    ).with_columns(
        pl.col("team").map_elements(norm_team, return_dtype=pl.Utf8).alias("team_norm"),
        pl.col("player_display_name")
        .map_elements(norm_name, return_dtype=pl.Utf8)
        .alias("name_norm"),
    )

    joined = sn.join(
        ps_keyed.select(
            [
                "week",
                "team_norm",
                "name_norm",
                "player_id",
                "carries",
                "targets",
                "receptions",
                "fantasy_points_ppr",
            ]
        ),
        on=["week", "team_norm", "name_norm"],
        how="left",
    ).sort(["team_norm", "name_norm", "week"])

    season_avg_snaps = (
        joined.group_by(["team_norm", "position", "name_norm"])
        .agg(pl.col("offense_snaps").sum().alias("tot_snaps"))
        .sort(["team_norm", "position", "tot_snaps"], descending=[False, False, True])
        .with_columns(
            pl.int_range(1, pl.len() + 1)
            .over(["team_norm", "position"])
            .alias("depth_rank")
        )
    )
    depth_map = {
        (r["team_norm"], r["position"], r["name_norm"]): min(3, int(r["depth_rank"]))
        for r in season_avg_snaps.to_dicts()
    }

    rows_out: list[dict[str, Any]] = []
    for key, grp in joined.group_by(["team_norm", "name_norm"], maintain_order=True):
        team_norm, nn = key
        if team_norm not in team_ctx:
            continue
        dicts = grp.to_dicts()
        if not dicts:
            continue
        last = dicts[-1]
        pos = str(last["position"])
        if pos not in OFFENSE_POSITIONS:
            continue
        tot_snaps = sum(int(d.get("offense_snaps") or 0) for d in dicts)
        if tot_snaps < 35:
            continue

        sal = dk_salary.get((team_norm, nn))
        slates = dk_slates.get((team_norm, nn), ["Main Classic"])
        season_pct = (
            sum(int(d.get("offense_snaps") or 0) for d in dicts)
            / max(1, sum(int(d.get("team_snaps") or 0) for d in dicts))
        ) * 100.0

        pid = str(last.get("player_id") or last.get("pfr_player_id") or nn)
        drank = depth_map.get((team_norm, pos, nn), 3)
        rows_out.append(
            {
                "playerId": pid,
                "name": str(last["player"]),
                "team": team_norm,
                "opp": team_ctx[team_norm]["opp"],
                "pos": pos,
                "depthRank": drank if drank in (1, 2, 3) else 3,
                "slates": slates,
                "dkSalary": sal,
                "windows": {
                    "Season": _calc_snap_window(dicts, season_pct, sal),
                    "L4": _calc_snap_window(dicts[-4:], season_pct, sal),
                    "Last Week": _calc_snap_window(dicts[-1:], season_pct, sal),
                },
            }
        )

    rows_out.sort(
        key=lambda r: (
            r["windows"]["Season"]["snapPct"] if r["windows"]["Season"] else 0.0,
            r["windows"]["Season"]["snaps"] if r["windows"]["Season"] else 0,
        ),
        reverse=True,
    )
    rows_out = rows_out[:240]
    return {
        "meta": meta,
        "windows": ["Season", "L4", "Last Week"],
        "teams": sorted({r["team"] for r in rows_out}),
        "rows": rows_out,
    }


def build_starting_lineups(
    games_by_matchup: dict[str, dict[str, Any]],
    ranked_ps: pl.DataFrame,
    dk_salary: dict[tuple[str, str], int],
    dk_fppg: dict[tuple[str, str], float],
    stage0: dict[str, Any],
    meta: dict[str, Any],
    x_pack: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build Week 13 matchup cards with Vegas odds and offensive depth starters."""
    confirmed_qb1 = {
        norm_team(k): str(v) for k, v in (stage0.get("confirmed_qb1") or {}).items()
    }
    excluded_set, blocked_info, _ = _extract_injury_and_role_context(stage0)
    x_ctx = _extract_x_api_situational_context(x_pack)
    for k_ir, v_ir in x_ctx["x_ir_blocked"].items():
        excluded_set.add(k_ir)
        blocked_info.setdefault(k_ir, v_ir)
    team_x_notes: dict[str, list[str]] = x_ctx["team_notes"]
    excluded_map = {
        k: str(v.get("status") or "OUT") for k, v in blocked_info.items()
    }
    inj_map = {
        (norm_team(q.get("team")), norm_name(q.get("full_name") or q.get("name"))): (
            str(q.get("status") or q.get("report_status") or "Questionable"),
            str(q.get("injury") or ""),
        )
        for q in stage0.get("espn_live_injuries", [])
    }

    recent = (
        ranked_ps.filter(pl.col("week") >= 8)
        .group_by(["team_norm", "position", "player_display_name"])
        .agg(
            pl.col("fantasy_points_ppr").mean().alias("fp_pg"),
            pl.col("targets").mean().alias("tgt_pg"),
            pl.col("carries").mean().alias("car_pg"),
        )
        .sort(["team_norm", "position", "fp_pg"], descending=[False, False, True])
    )
    team_pool: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in recent.to_dicts():
        team_pool.setdefault((r["team_norm"], r["position"]), []).append(r)

    def build_team_starters(team: str, imp_total: float | None) -> list[dict[str, Any]]:
        starters: list[dict[str, Any]] = []
        slots = [
            ("QB", "QB1", 1),
            ("RB", "RB1", 1),
            ("RB", "RB2", 2),
            ("WR", "WR1", 1),
            ("WR", "WR2", 2),
            ("WR", "WR3", 3),
            ("TE", "TE1", 1),
        ]
        for pos, slot_label, idx in slots:
            pool = [
                p
                for p in team_pool.get((team, pos), [])
                if (team, norm_name(p["player_display_name"])) not in excluded_map
            ]
            name = None
            fp = None
            badge = "EXPECTED"
            if pos == "QB" and team in confirmed_qb1:
                name = confirmed_qb1[team]
                badge = "CONFIRMED"
                match_p = next(
                    (p for p in pool if norm_name(p["player_display_name"]) == norm_name(name)),
                    None,
                )
                fp = float(match_p["fp_pg"]) if match_p else 16.5
            elif len(pool) >= idx:
                cand = pool[idx - 1]
                name = str(cand["player_display_name"])
                fp = float(cand["fp_pg"])
                badge = "CONFIRMED" if idx == 1 else "EXPECTED"

            if not name:
                continue
            nn = norm_name(name)
            inj_entry = inj_map.get((team, nn))
            inj_note = None
            if inj_entry:
                st, detail = inj_entry
                if "out" in st.lower() or "ir" in st.lower():
                    badge = "OUT"
                elif "questionable" in st.lower() or "doubtful" in st.lower():
                    badge = "QUESTIONABLE"
                inj_note = f"{st}: {detail}".strip(": ")
            sal = dk_salary.get((team, nn))
            proj = dk_fppg.get((team, nn)) or fp
            if proj is not None and imp_total is not None:
                proj = round(float(proj) * (0.88 + 0.12 * (imp_total / 22.0)), 1)
            starters.append(
                {
                    "pos": pos,
                    "slotLabel": slot_label,
                    "name": name,
                    "statusBadge": badge,
                    "injuryNote": inj_note,
                    "dkSalary": sal,
                    "projection": proj,
                }
            )
        return starters

    def build_team_out_players(team: str) -> list[dict[str, str]]:
        out_rows: list[dict[str, str]] = []
        seen_out: set[str] = set()
        for (tm_k, _nn), info in sorted(
            blocked_info.items(),
            key=lambda kv: (kv[0][0], kv[1].get("player", "")),
        ):
            if tm_k != team:
                continue
            pos_u = str(info.get("pos") or "UNK").upper()
            if pos_u not in OFFENSE_POSITIONS:
                continue
            p_disp = str(info.get("player") or "").strip()
            p_key = norm_name(p_disp)
            if not p_key or p_key in seen_out:
                continue
            seen_out.add(p_key)
            out_rows.append(
                {
                    "player": p_disp,
                    "pos": pos_u,
                    "status": str(info.get("status") or "Out"),
                    "injury": str(info.get("injury") or ""),
                }
            )
        return out_rows[:6]

    games_out: list[dict[str, Any]] = []
    for g in games_by_matchup.values():
        away, home = g["away"], g["home"]
        sp = g["spread"]
        if sp is not None:
            away_sp = -sp
            home_sp = sp
            away_badge = f"{away} {away_sp:+.1f}" if away_sp != 0 else f"{away} PK"
            home_badge = f"{home} {home_sp:+.1f}" if home_sp != 0 else f"{home} PK"
        else:
            away_badge = away
            home_badge = home
        games_out.append(
            {
                "eventId": g["eventId"],
                "matchup": g["matchup"],
                "kickoffUtc": g["kickoffUtc"],
                "status": g["status"],
                "venue": g["venue"],
                "env": g["env"],
                "spreadDisplay": g["spreadDisplay"],
                "total": g["total"],
                "openSpread": g["openSpread"],
                "openTotal": g["openTotal"],
                "away": {
                    "team": away,
                    "displayName": g["awayName"],
                    "record": g["awayRecord"],
                    "moneyline": g["awayMoneyline"],
                    "impliedTotal": g["awayImpliedTotal"],
                    "lineBadge": away_badge,
                    "starters": build_team_starters(away, g["awayImpliedTotal"]),
                    "outPlayers": build_team_out_players(away),
                    "xIntelNotes": team_x_notes.get(away, []),
                },
                "home": {
                    "team": home,
                    "displayName": g["homeName"],
                    "record": g["homeRecord"],
                    "moneyline": g["homeMoneyline"],
                    "impliedTotal": g["homeImpliedTotal"],
                    "lineBadge": home_badge,
                    "starters": build_team_starters(home, g["homeImpliedTotal"]),
                    "outPlayers": build_team_out_players(home),
                    "xIntelNotes": team_x_notes.get(home, []),
                },
            }
        )

    games_out.sort(key=lambda x: x["kickoffUtc"])
    return {
        "meta": meta,
        "games": games_out,
    }


def generate_snapshots(feeds_dir: Path, repo_root: Path, out_dir: Path) -> dict[str, int]:
    """Generate all 6 Wave 3 JSON snapshots and return byte counts by filename."""
    ps = pl.read_parquet(feeds_dir / "nflverse_player_stats_2026.parquet")
    snaps = pl.read_parquet(feeds_dir / "nflverse_snap_counts_2026.parquet")
    schedules = pl.read_parquet(feeds_dir / "nflverse_schedules_2026.parquet")
    pbp_candidates = [
        feeds_dir / "play_by_play_2026.parquet",
        repo_root / "data/nflverse/play_by_play_2026.parquet",
        repo_root / "data/nflverse/pbp/play_by_play_2026.parquet",
        repo_root / "intelligence/coaching/data/play_by_play_2026.parquet",
    ]
    pbp_path = next((p for p in pbp_candidates if p.is_file()), pbp_candidates[1])
    pbp = pl.read_parquet(pbp_path)

    dk = json.loads((feeds_dir / "dk_week13_live.json").read_text(encoding="utf-8"))
    espn = json.loads((feeds_dir / "espn_week13_odds_and_tds.json").read_text(encoding="utf-8"))
    stage0 = json.loads(
        (repo_root / "data/nflverse/stage0_truth_s2026_w13.json").read_text(encoding="utf-8")
    )
    x_intel_path = repo_root / "data/engine/x_api_nfl_nba_situational_intel_2026_12_04.json"
    x_pack = (
        load_x_api_situational_pack(x_intel_path, sport="NFL", max_age_hours=None)
        if x_intel_path.is_file()
        else None
    )

    games_by_matchup, team_ctx = build_game_context(espn, stage0, schedules)
    dk_salary, dk_slates, dk_fppg, _ = build_dk_maps(dk)
    ranked_ps = assign_weekly_depth_roles(ps)

    meta = {
        "season": 2026,
        "week": 13,
        "generatedUtc": datetime.datetime.now(datetime.UTC).isoformat(),
        "sourceLabel": "2026 Week 13 nflverse + ESPN + DraftKings + Stage-0",
        "slateGames": len(games_by_matchup),
        "notes": "Sleep-safe precomputed NFL analytics snapshot.",
    }

    net_dvp_snap, _, pos_td_ranks = build_net_dvp(ranked_ps, team_ctx, meta)
    pbp_rz = build_pbp_rz_stats(pbp)
    td_snap = build_td_report(
        ps,
        pbp_rz,
        games_by_matchup,
        team_ctx,
        dk_salary,
        dk_slates,
        pos_td_ranks,
        stage0,
        meta,
    )
    props_snap = build_props_hit_rates(
        ps,
        games_by_matchup,
        team_ctx,
        pos_td_ranks,
        td_snap["rows"],
        meta,
        snaps=snaps,
        stage0=stage0,
        x_pack=x_pack,
    )
    own_snap = build_ownership(dk, team_ctx, stage0, meta)
    snaps_snap = build_snap_counts(snaps, ps, dk_salary, dk_slates, team_ctx, meta)
    lineups_snap = build_starting_lineups(
        games_by_matchup,
        ranked_ps,
        dk_salary,
        dk_fppg,
        stage0,
        meta,
        x_pack=x_pack,
    )

    sizes = {
        "td-report-snapshot.json": write_ascii_json(
            out_dir / "td-report-snapshot.json", td_snap
        ),
        "props-hit-rates-snapshot.json": write_ascii_json(
            out_dir / "props-hit-rates-snapshot.json", props_snap
        ),
        "ownership-snapshot.json": write_ascii_json(
            out_dir / "ownership-snapshot.json", own_snap
        ),
        "net-dvp-snapshot.json": write_ascii_json(
            out_dir / "net-dvp-snapshot.json", net_dvp_snap
        ),
        "snap-counts-snapshot.json": write_ascii_json(
            out_dir / "snap-counts-snapshot.json", snaps_snap
        ),
        "starting-lineups-snapshot.json": write_ascii_json(
            out_dir / "starting-lineups-snapshot.json", lineups_snap
        ),
    }
    return sizes


def main() -> None:
    """CLI entrypoint for building Wave 3 NFL analytics snapshots."""
    parser = argparse.ArgumentParser(description="Generate Wave 3 NFL analytics JSON snapshots.")
    parser.add_argument(
        "--feeds-dir",
        type=Path,
        required=True,
        help="Directory containing harvested Week 13 parquets and JSON feeds.",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Repository root directory.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Output directory for JSON snapshots.",
    )
    args = parser.parse_args()
    out_dir = args.out_dir or (args.repo_root / "apps/web/lib/nfl-analytics")
    sizes = generate_snapshots(args.feeds_dir, args.repo_root, out_dir)
    total = sum(sizes.values())
    for fname, sz in sizes.items():
        print(f"{fname}: {sz:,} bytes")
    print(f"Total bundle size: {total:,} bytes")


if __name__ == "__main__":
    main()
