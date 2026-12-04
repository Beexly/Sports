#!/usr/bin/env python3
"""Compile live Week 13 DraftKings, ESPN, nflverse, and Stage-0 feeds into JSON.

Outputs pure-ASCII compact JSON for Next.js static bundling and data/dfs.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

import polars as pl

TEAM_NORM_MAP: dict[str, str] = {
    "WSH": "WAS",
    "JAC": "JAX",
    "LA": "LAR",
    "LVR": "LV",
    "OAK": "LV",
    "ARZ": "ARI",
    "GNB": "GB",
    "KAN": "KC",
    "NEP": "NE",
    "NOR": "NO",
    "SFO": "SF",
    "TAM": "TB",
}

ALL_32_DST_NAMES: dict[str, str] = {
    "ARI": "Cardinals DST",
    "ATL": "Falcons DST",
    "BAL": "Ravens DST",
    "BUF": "Bills DST",
    "CAR": "Panthers DST",
    "CHI": "Bears DST",
    "CIN": "Bengals DST",
    "CLE": "Browns DST",
    "DAL": "Cowboys DST",
    "DEN": "Broncos DST",
    "DET": "Lions DST",
    "GB": "Packers DST",
    "HOU": "Texans DST",
    "IND": "Colts DST",
    "JAX": "Jaguars DST",
    "KC": "Chiefs DST",
    "LAC": "Chargers DST",
    "LAR": "Rams DST",
    "LV": "Raiders DST",
    "MIA": "Dolphins DST",
    "MIN": "Vikings DST",
    "NE": "Patriots DST",
    "NO": "Saints DST",
    "NYG": "Giants DST",
    "NYJ": "Jets DST",
    "PHI": "Eagles DST",
    "PIT": "Steelers DST",
    "SEA": "Seahawks DST",
    "SF": "49ers DST",
    "TB": "Buccaneers DST",
    "TEN": "Titans DST",
    "WAS": "Commanders DST",
}

BYE_TEAMS_W13 = {"BAL", "IND", "LV", "NYJ"}
TNF_TEAMS_W13 = {"KC", "LAR"}

POS_CV: dict[str, float] = {
    "QB": 0.28,
    "RB": 0.36,
    "WR": 0.44,
    "TE": 0.48,
    "DST": 0.52,
    "K": 0.32,
}


def norm_team(raw: str | None) -> str:
    """Normalize team abbreviations to canonical 2-3 letter NFL codes."""
    if not raw:
        return ""
    u = raw.strip().upper()
    return TEAM_NORM_MAP.get(u, u)


def norm_name_key(raw: str | None) -> str:
    """Normalize a player or DST display name for fuzzy/exact matching."""
    if not raw:
        return ""
    s = raw.strip().lower()
    s = re.sub(r"\(\s*\d+\s*\)", " ", s)
    s = re.sub(r"\b([a-z])\.([a-z])\.?", r"\1\2", s)
    s = s.replace("-", " ").replace("_", " ")
    s = re.sub(r"['.]", "", s)
    s = re.sub(r"\b(?:jr|sr|ii|iii|iv|v)\b", " ", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_oprk(raw: Any) -> int:
    """Parse DraftKings opponent rank string (e.g. '31st') into 1..32."""
    if isinstance(raw, int):
        return max(1, min(32, raw))
    if isinstance(raw, str):
        m = re.search(r"\d+", raw)
        if m:
            return max(1, min(32, int(m.group(0))))
    return 16


def parse_float(raw: Any, default: float = 0.0) -> float:
    """Parse finite float with safe fallback."""
    try:
        v = float(raw)
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def parse_matchup_opp(comp_name: str, team: str) -> str:
    """Extract the opposing team abbreviation from a DraftKings competition string."""
    parts = [norm_team(p) for p in comp_name.split("@") if p.strip()]
    for p in parts:
        if p and p != team:
            return p
    return ""


def compute_implied_totals(espn: dict[str, Any], stage0: dict[str, Any]) -> tuple[
    list[dict[str, Any]], dict[str, dict[str, Any]]
]:
    """Build per-game and per-team implied Vegas totals from ESPN odds."""
    stage0_events: dict[str, dict[str, Any]] = {}
    for ev in stage0.get("events", []):
        teams = [norm_team(t) for t in ev.get("teams", [])]
        for t in teams:
            if t:
                stage0_events[t] = ev

    games: list[dict[str, Any]] = []
    team_odds: dict[str, dict[str, Any]] = {}

    for ev in espn.get("events", []):
        comps = ev.get("competitors", [])
        home_team = ""
        away_team = ""
        for c in comps:
            tm = norm_team(c.get("team"))
            if c.get("homeAway") == "home":
                home_team = tm
            else:
                away_team = tm

        gl = ev.get("game_lines") or {}
        ou = parse_float(gl.get("overUnder"), 44.5)
        spread = parse_float(gl.get("spread"), 0.0)
        away_fav = bool((gl.get("awayTeamOdds") or {}).get("favorite"))
        home_fav = bool((gl.get("homeTeamOdds") or {}).get("favorite"))

        signed_home_spread = -abs(spread) if home_fav else (abs(spread) if away_fav else 0.0)
        home_imp = round(ou / 2.0 - signed_home_spread / 2.0, 2)
        away_imp = round(ou - home_imp, 2)

        s0_ev = stage0_events.get(home_team) or stage0_events.get(away_team) or {}
        kickoff = str(ev.get("date") or s0_ev.get("kickoff_utc") or "2026-12-06T18:00:00Z")
        if kickoff.endswith("Z") and len(kickoff) == 17:
            kickoff = kickoff[:-1] + ":00Z"

        matchup = f"{away_team} @ {home_team}" if away_team and home_team else str(
            ev.get("shortName", "")
        )
        game_rec = {
            "matchup": matchup,
            "homeTeam": home_team,
            "awayTeam": away_team,
            "kickoffUtc": kickoff,
            "status": str(ev.get("status") or "STATUS_SCHEDULED"),
            "spread": signed_home_spread,
            "overUnder": round(ou, 1),
            "homeImpliedPts": home_imp,
            "awayImpliedPts": away_imp,
            "isIndoor": bool(s0_ev.get("is_indoor", False)),
            "venue": str(s0_ev.get("venue") or ""),
        }
        games.append(game_rec)

        if home_team and away_team:
            team_odds[home_team] = {
                "opp": away_team,
                "impliedPts": home_imp,
                "oppImpliedPts": away_imp,
                "gameTotal": round(ou, 1),
                "kickoffUtc": kickoff,
            }
            team_odds[away_team] = {
                "opp": home_team,
                "impliedPts": away_imp,
                "oppImpliedPts": home_imp,
                "gameTotal": round(ou, 1),
                "kickoffUtc": kickoff,
            }

    return games, team_odds


def build_nflverse_lookup(feeds_dir: Path) -> tuple[
    dict[tuple[str, str], dict[str, float]], dict[tuple[str, str], float]
]:
    """Aggregate season/L4 PPR fantasy stats and latest snap shares from nflverse."""
    stats_path = feeds_dir / "nflverse_player_stats_2026.parquet"
    snaps_path = feeds_dir / "nflverse_snap_counts_2026.parquet"

    stats_by_key: dict[tuple[str, str], dict[str, float]] = {}
    if stats_path.exists():
        df = pl.read_parquet(stats_path)
        max_week = int(df["week"].max() or 12)
        l4_cut = max(1, max_week - 3)
        for row in df.iter_rows(named=True):
            name = row.get("player_display_name") or row.get("player_name")
            tm = norm_team(row.get("team"))
            nk = norm_name_key(name)
            if not nk or not tm:
                continue
            wk = int(row.get("week") or 0)
            pts = parse_float(row.get("fantasy_points_ppr"), 0.0)
            tgt = parse_float(row.get("targets"), 0.0)
            car = parse_float(row.get("carries"), 0.0)
            td = (
                parse_float(row.get("passing_tds"), 0.0)
                + parse_float(row.get("rushing_tds"), 0.0)
                + parse_float(row.get("receiving_tds"), 0.0)
            )
            bucket = stats_by_key.setdefault(
                (nk, tm),
                {
                    "szn_sum": 0.0,
                    "szn_n": 0.0,
                    "l4_sum": 0.0,
                    "l4_n": 0.0,
                    "pts_sq": 0.0,
                    "tgt_l4": 0.0,
                    "car_l4": 0.0,
                    "td_szn": 0.0,
                },
            )
            bucket["szn_sum"] += pts
            bucket["szn_n"] += 1.0
            bucket["pts_sq"] += pts * pts
            bucket["td_szn"] += td
            if wk >= l4_cut:
                bucket["l4_sum"] += pts
                bucket["l4_n"] += 1.0
                bucket["tgt_l4"] += tgt
                bucket["car_l4"] += car

    snaps_by_key: dict[tuple[str, str], float] = {}
    if snaps_path.exists():
        sdf = pl.read_parquet(snaps_path)
        latest_by_player: dict[tuple[str, str], tuple[int, float]] = {}
        for row in sdf.iter_rows(named=True):
            nk = norm_name_key(row.get("player"))
            tm = norm_team(row.get("team"))
            if not nk or not tm:
                continue
            wk = int(row.get("week") or 0)
            pct = parse_float(row.get("offense_pct"), 0.0)
            prev = latest_by_player.get((nk, tm))
            if prev is None or wk >= prev[0]:
                latest_by_player[(nk, tm)] = (wk, pct)
        for k, (_, pct) in latest_by_player.items():
            snaps_by_key[k] = round(pct * 100.0, 1)

    return stats_by_key, snaps_by_key


def map_status(
    dk_status: str,
    name_key: str,
    team: str,
    excluded_keys: set[tuple[str, str]],
    questionable_keys: set[tuple[str, str]],
    is_disabled: bool,
) -> str:
    """Map DraftKings and Stage-0 injury flags to S/Q/O/D/IR."""
    if (name_key, team) in excluded_keys or (name_key, "") in excluded_keys:
        return "O"
    s = (dk_status or "").strip().upper()
    if s in {"O", "OUT"}:
        return "O"
    if s == "IR":
        return "IR"
    if s == "D":
        return "D"
    if is_disabled:
        return "O"
    if s == "Q" or (name_key, team) in questionable_keys:
        return "Q"
    return "S"


def compile_active_pool(
    feeds_dir: Path,
    stage0_path: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compile DraftKings, ESPN, nflverse, and Stage-0 inputs into pool payload."""
    dk_raw = json.loads((feeds_dir / "dk_week13_live.json").read_text(encoding="utf-8"))
    espn_raw = json.loads(
        (feeds_dir / "espn_week13_odds_and_tds.json").read_text(encoding="utf-8")
    )
    stage0_raw = json.loads(stage0_path.read_text(encoding="utf-8"))

    games, team_odds = compute_implied_totals(espn_raw, stage0_raw)
    stats_lookup, snaps_lookup = build_nflverse_lookup(feeds_dir)

    confirmed_qb1: dict[str, str] = {
        norm_team(k): str(v) for k, v in (stage0_raw.get("confirmed_qb1") or {}).items()
    }
    confirmed_qb1_keys = {
        (norm_name_key(v), k) for k, v in confirmed_qb1.items()
    }

    excluded_keys: set[tuple[str, str]] = set()
    for item in stage0_raw.get("excluded_players", []):
        if isinstance(item, dict) and item.get("name"):
            excluded_keys.add(
                (norm_name_key(item["name"]), norm_team(item.get("team")))
            )

    questionable_keys: set[tuple[str, str]] = set()
    for item in stage0_raw.get("questionable_players", []):
        if isinstance(item, dict) and item.get("name"):
            questionable_keys.add(
                (norm_name_key(item["name"]), norm_team(item.get("team")))
            )

    slates_meta: list[dict[str, Any]] = []
    players_by_pid: dict[int, dict[str, Any]] = {}

    for dg in dk_raw.get("draft_groups", []):
        dg_id = int(dg["draftGroupId"])
        game_type = str(dg.get("gameType") or "Classic")
        slates_meta.append(
            {
                "draftGroupId": dg_id,
                "slateLabel": str(dg.get("slateLabel") or ""),
                "gameType": game_type,
                "gameCount": int(dg.get("gameCount") or 0),
                "startDateEst": str(dg.get("startDateEst") or ""),
                "contestCount": int(dg.get("contestCount") or 0),
                "uniquePlayersCount": int(dg.get("uniquePlayersCount") or 0),
                "competitions": dg.get("competitions") or [],
            }
        )

        rows = dk_raw.get("draftables_by_dg", {}).get(str(dg_id), [])
        for row in rows:
            pid = int(row.get("playerId") or 0)
            if pid <= 0:
                continue
            pos = str(row.get("position") or "WR").upper()
            team = norm_team(row.get("teamAbbreviation"))
            if not team:
                continue
            comp_name = str(row.get("competitionName") or "")
            opp = parse_matchup_opp(comp_name, team) or (
                team_odds.get(team, {}).get("opp", "")
            )
            salary = int(row.get("salary") or 0)
            draftable_id = int(row.get("draftableId") or 0)
            slot_id = int(row.get("rosterSlotId") or 0)
            is_showdown = "Showdown" in game_type
            is_cpt = is_showdown and slot_id == 511

            rec = players_by_pid.get(pid)
            if rec is None:
                rec = {
                    "playerId": pid,
                    "playerDkId": int(row.get("playerDkId") or pid),
                    "name": str(row.get("displayName") or "").strip(),
                    "pos": pos,
                    "team": team,
                    "opp": opp,
                    "classicSalary": 0,
                    "showdownSalary": 0,
                    "cptSalary": 0,
                    "primaryDraftableId": draftable_id,
                    "draftableByDg": {},
                    "slateIds": [],
                    "dkStatus": str(row.get("status") or "None"),
                    "isDisabled": bool(row.get("isDisabled", False)),
                    "kickoffUtc": str(
                        row.get("competitionStartTime")
                        or team_odds.get(team, {}).get("kickoffUtc")
                        or "2026-12-06T18:00:00Z"
                    ),
                    "fppg": parse_float(row.get("fppg"), 0.0),
                    "vsPosRank": parse_oprk(row.get("oprk")),
                }
                players_by_pid[pid] = rec

            if dg_id not in rec["slateIds"]:
                rec["slateIds"].append(dg_id)

            dg_entry = rec["draftableByDg"].setdefault(str(dg_id), {})
            if is_cpt:
                dg_entry["cptDraftableId"] = draftable_id
                dg_entry["cptSalary"] = salary
                if rec["cptSalary"] == 0:
                    rec["cptSalary"] = salary
            else:
                dg_entry["draftableId"] = draftable_id
                dg_entry["salary"] = salary
                if not is_showdown:
                    if rec["classicSalary"] == 0:
                        rec["classicSalary"] = salary
                        rec["primaryDraftableId"] = draftable_id
                elif rec["showdownSalary"] == 0:
                    rec["showdownSalary"] = salary

    # Compute team depth roles based on projected/fppg ordering
    active_list = list(players_by_pid.values())
    team_pos_groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for rec in active_list:
        nk = norm_name_key(rec["name"])
        tm = rec["team"]
        st = map_status(
            rec["dkStatus"],
            nk,
            tm,
            excluded_keys,
            questionable_keys,
            rec["isDisabled"],
        )
        rec["status"] = st
        rec["nameKey"] = nk
        st_row = stats_lookup.get((nk, tm))
        rec["formSzn"] = (
            round(st_row["szn_sum"] / st_row["szn_n"], 1)
            if st_row and st_row["szn_n"] > 0
            else None
        )
        rec["formL4"] = (
            round(st_row["l4_sum"] / st_row["l4_n"], 1)
            if st_row and st_row["l4_n"] > 0
            else None
        )
        rec["snapPct"] = snaps_lookup.get((nk, tm))

        # Determine initial rank score for depth ordering
        base_sal = rec["classicSalary"] or rec["showdownSalary"]
        rank_score = (
            rec["fppg"] * 1.2
            + (rec["formL4"] or 0.0) * 0.8
            + base_sal / 1200.0
            + (50.0 if (nk, tm) in confirmed_qb1_keys else 0.0)
            - (100.0 if st in {"O", "IR", "D"} else 0.0)
        )
        rec["_rankScore"] = rank_score
        team_pos_groups.setdefault((tm, rec["pos"]), []).append(rec)

    for (tm, pos), group in team_pos_groups.items():
        group.sort(key=lambda r: r["_rankScore"], reverse=True)
        for idx, rec in enumerate(group, start=1):
            if pos == "QB":
                if (rec["nameKey"], tm) in confirmed_qb1_keys:
                    rec["depthRole"] = "QB1"
                    rec["isStarter"] = rec["status"] in {"S", "Q"}
                else:
                    rec["depthRole"] = f"QB{max(2, idx)}"
                    rec["isStarter"] = False
            elif pos == "DST":
                rec["depthRole"] = "DST1"
                rec["isStarter"] = True
            elif pos == "K":
                rec["depthRole"] = f"K{idx}"
                rec["isStarter"] = idx == 1 and rec["status"] in {"S", "Q"}
            else:
                rec["depthRole"] = f"{pos}{idx}"
                starter_cap = 3 if pos == "WR" else (2 if pos == "RB" else 1)
                snap_ok = (rec["snapPct"] or 0.0) >= 42.0
                rec["isStarter"] = (
                    (idx <= starter_cap or snap_ok)
                    and rec["status"] in {"S", "Q"}
                    and rec["_rankScore"] > -50.0
                )

    compiled_players: list[dict[str, Any]] = []
    for rec in active_list:
        tm = rec["team"]
        pos = rec["pos"]
        st = rec["status"]
        odds = team_odds.get(tm, {})
        imp_pts = parse_float(odds.get("impliedPts"), 22.0)
        opp_imp = parse_float(odds.get("oppImpliedPts"), 22.0)
        game_total = parse_float(odds.get("gameTotal"), 44.0)
        salary = rec["classicSalary"] or rec["showdownSalary"]
        sd_salary = rec["showdownSalary"] or rec["classicSalary"]
        cpt_salary = rec["cptSalary"] or int(round(sd_salary * 1.5))

        fppg = rec["fppg"]
        form_l4 = rec["formL4"]
        form_szn = rec["formSzn"]
        vs_rank = rec["vsPosRank"]

        if st in {"O", "IR", "D", "BYE", "TNF"}:
            proj = 0.0
        else:
            parts: list[tuple[float, float]] = []
            if fppg > 0:
                parts.append((fppg, 0.55))
            if form_l4 is not None and form_l4 > 0:
                parts.append((form_l4, 0.30))
            if form_szn is not None and form_szn > 0:
                parts.append((form_szn, 0.15))

            if parts:
                w_sum = sum(w for _, w in parts)
                base_pts = sum(v * w for v, w in parts) / w_sum
            else:
                base_pts = (
                    max(2.0, round(salary / 1000.0 * 1.35, 1))
                    if rec["isStarter"]
                    else 0.8
                )

            if pos == "QB" and not rec["isStarter"] and tm in confirmed_qb1:
                base_pts = min(base_pts, 1.5)
            elif pos == "QB" and rec["isStarter"]:
                base_pts = max(base_pts, 13.8)
            elif pos == "DST":
                imp_factor = max(0.82, min(1.22, 1.0 + (22.0 - opp_imp) * 0.025))
                base_pts = max(4.5, base_pts * imp_factor)
            else:
                imp_factor = max(0.88, min(1.14, 1.0 + (imp_pts - 22.0) * 0.012))
                rank_factor = max(0.93, min(1.07, 1.0 + (vs_rank - 16.5) * 0.004))
                base_pts = base_pts * imp_factor * rank_factor

            if st == "Q":
                base_pts *= 0.96
            proj = round(max(0.0, base_pts), 1)

        cv = POS_CV.get(pos, 0.4)
        sd = max(1.2, proj * cv) if proj > 0 else 0.0
        if proj > 0:
            median = round(max(0.2, proj * 0.96), 1)
            floor = round(max(0.0, min(median, proj - 1.35 * sd)), 1)
            p85 = round(max(median, proj + 1.04 * sd), 1)
            p95 = round(max(p85, proj + 1.64 * sd), 1)
            ceiling = round(max(p95, proj + 1.95 * sd), 1)
        else:
            floor = median = p85 = p95 = ceiling = 0.0

        # Modeled QRE ownership band calibration (0.005 .. 0.36)
        if proj <= 0 or salary <= 0:
            proj_own = 0.0
        else:
            val_per_k = proj / max(3.0, salary / 1000.0)
            raw_logit = (val_per_k - 2.35) * 1.15 + (imp_pts - 22.0) * 0.06
            if rec["isStarter"]:
                raw_logit += 0.55
            else:
                raw_logit -= 1.45
            prob = 1.0 / (1.0 + math.exp(-raw_logit))
            proj_own = round(max(0.005, min(0.36, prob * 0.28)), 4)

        lev = round(ceiling / (proj_own * 100.0 + 1.5), 2) if ceiling > 0 else 0.0

        tags: list[str] = []
        if pos == "QB" and (form_szn or 0.0) >= 18.0:
            tags.append("QB-SZN")
        if pos == "QB" and (form_l4 or 0.0) >= 18.0:
            tags.append("QB-L4")
        if vs_rank >= 24:
            tags.append("D-QB" if pos == "QB" else "PLUS-M")
        elif vs_rank <= 6:
            tags.append("STOUT-D")
        if imp_pts >= 24.5 and pos in {"QB", "RB", "WR", "TE"}:
            tags.append("REDZ")
        if game_total >= 47.5:
            tags.append("PACE")
        if rec["isStarter"] and proj > 0 and not tags:
            tags.append("CORE")

        compiled_players.append(
            {
                "id": f"dk_{rec['playerId']}",
                "playerId": rec["playerId"],
                "playerDkId": rec["playerDkId"],
                "draftableId": rec["primaryDraftableId"],
                "draftableByDg": rec["draftableByDg"],
                "name": rec["name"],
                "pos": pos,
                "team": tm,
                "opp": rec["opp"],
                "salary": salary,
                "showdownSalary": sd_salary,
                "cptSalary": cpt_salary,
                "slateIds": sorted(rec["slateIds"]),
                "status": st,
                "isStarter": rec["isStarter"],
                "depthRole": rec["depthRole"],
                "kickoffUtc": rec["kickoffUtc"],
                "impliedPts": round(imp_pts, 1),
                "oppImpliedPts": round(opp_imp, 1),
                "gameTotal": round(game_total, 1),
                "vsPosRank": vs_rank,
                "matchupTags": tags[:4],
                "fppg": round(fppg, 1),
                "formL4": form_l4,
                "formSzn": form_szn,
                "snapPct": rec["snapPct"],
                "proj": proj,
                "floor": floor,
                "median": median,
                "p85": p85,
                "p95": p95,
                "ceiling": ceiling,
                "projOwn": proj_own,
                "leverage": lev,
            }
        )

    # Add BYE/TNF DST reference entries so all 32 NFL DSTs are present
    present_dst_teams = {p["team"] for p in compiled_players if p["pos"] == "DST"}
    for idx, (tm, dst_name) in enumerate(sorted(ALL_32_DST_NAMES.items()), start=1):
        if tm in present_dst_teams:
            continue
        st = "BYE" if tm in BYE_TEAMS_W13 else ("TNF" if tm in TNF_TEAMS_W13 else "O")
        odds = team_odds.get(tm, {})
        compiled_players.append(
            {
                "id": f"dst_ref_{tm.lower()}",
                "playerId": 900000 + idx,
                "playerDkId": 900000 + idx,
                "draftableId": 0,
                "draftableByDg": {},
                "name": dst_name,
                "pos": "DST",
                "team": tm,
                "opp": str(odds.get("opp") or ""),
                "salary": 0,
                "showdownSalary": 0,
                "cptSalary": 0,
                "slateIds": [],
                "status": st,
                "isStarter": False,
                "depthRole": "DST1",
                "kickoffUtc": str(odds.get("kickoffUtc") or ""),
                "impliedPts": parse_float(odds.get("impliedPts"), 0.0),
                "oppImpliedPts": parse_float(odds.get("oppImpliedPts"), 0.0),
                "gameTotal": parse_float(odds.get("gameTotal"), 0.0),
                "vsPosRank": 16,
                "matchupTags": [st],
                "fppg": 0.0,
                "formL4": None,
                "formSzn": None,
                "snapPct": None,
                "proj": 0.0,
                "floor": 0.0,
                "median": 0.0,
                "p85": 0.0,
                "p95": 0.0,
                "ceiling": 0.0,
                "projOwn": 0.0,
                "leverage": 0.0,
            }
        )

    compiled_players.sort(
        key=lambda p: (
            0 if p["status"] in {"S", "Q"} else 1,
            -p["salary"],
            -p["proj"],
            p["name"],
        )
    )

    payload = {
        "schema": "gse-active-dk-nfl-pool-v1",
        "season": int(stage0_raw.get("season") or 2026),
        "week": int(stage0_raw.get("week") or 13),
        "generatedUtc": str(dk_raw.get("fetched_utc") or stage0_raw.get("generated_utc") or ""),
        "ownershipModel": "qre-band-modeled",
        "slates": slates_meta,
        "games": games,
        "confirmedQb1": confirmed_qb1,
        "players": compiled_players,
    }
    return payload, stage0_raw


def write_ascii_json(path: Path, data: Any) -> None:
    """Write compact pure-ASCII LF-delimited JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=True, separators=(",", ":")) + "\n"
    path.write_bytes(text.encode("ascii"))


def main() -> int:
    """CLI entrypoint for compiling active Week 13 DFS pool JSON files."""
    parser = argparse.ArgumentParser(description="Build active Week 13 DK NFL DFS pool JSON")
    parser.add_argument("--feeds-dir", required=True, help="Directory with harvested W13 feeds")
    parser.add_argument(
        "--stage0",
        default="data/nflverse/stage0_truth_s2026_w13.json",
        help="Path to Stage-0 truth JSON",
    )
    parser.add_argument(
        "--out-web",
        default="apps/web/lib/fantasy/active-dk-nfl-pool.json",
        help="Bundled web JSON output path",
    )
    parser.add_argument(
        "--out-data",
        default="data/dfs/week13_dk_salaries_active.json",
        help="Mirrored data/dfs JSON output path",
    )
    parser.add_argument(
        "--out-stage0-active",
        default="data/published/stage0_truth_active.json",
        help="Synced published active Stage-0 truth JSON path",
    )
    args = parser.parse_args()

    feeds_dir = Path(args.feeds_dir)
    stage0_path = Path(args.stage0)
    payload, stage0_raw = compile_active_pool(feeds_dir, stage0_path)

    write_ascii_json(Path(args.out_web), payload)
    write_ascii_json(Path(args.out_data), payload)

    stage0_out = Path(args.out_stage0_active)
    stage0_out.parent.mkdir(parents=True, exist_ok=True)
    stage0_text = json.dumps(stage0_raw, ensure_ascii=True, indent=2) + "\n"
    stage0_out.write_bytes(stage0_text.encode("ascii"))

    print(
        f"Built {len(payload['players'])} players across {len(payload['slates'])} slates "
        f"(Season {payload['season']} Week {payload['week']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
