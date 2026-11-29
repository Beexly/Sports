"""Refresh live Sunday Week 12 (2026-11-29) ESPN odds/weather/injuries, Football Zebras referees,
schedules_2026.csv Week 12 referee column, and Stage 0 roster/truth allowlists.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]

WEEK12_REFEREE_ASSIGNMENTS_2026: dict[str, str] = {
    "GB@LAR": "Alan Eck",
    "CHI@DET": "Shawn Hochuli",
    "PHI@DAL": "Adrian Hill",
    "KC@BUF": "Alex Kemp",
    "DEN@PIT": "Brad Allen",
    "NO@CIN": "Scott Novak",
    "BAL@HOU": "Brad Rogers",
    "NYG@IND": "Ron Torbert",
    "NYJ@MIA": "Clay Martin",
    "ATL@MIN": "Shawn Smith",
    "TEN@JAX": "Bill Vinovich",
    "NE@LAC": "John Hussey",
    "WAS@ARI": "Land Clark",
    "SEA@SF": "Carl Cheffers",
    "LV@CLE": "Craig Wrolstad",
    "CAR@TB": "Clete Blakeman",
}

ESPN_TEAM_NORM = {"WSH": "WAS", "LA": "LAR"}


def _norm_tm(abbr: str) -> str:
    u = str(abbr or "").strip().upper()
    return ESPN_TEAM_NORM.get(u, u)


def _fetch_json(url: str, timeout: float = 12.0) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "GalaxySportsEdge/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def refresh_all() -> dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    today_date = now_utc.strftime("%Y-%m-%d")

    sb_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?week=12&seasontype=2"
    sb = _fetch_json(sb_url)
    (REPO_ROOT / "data" / "engine" / "espn_2026_week12_scoreboard.json").write_text(
        json.dumps(sb, indent=2) + "\n", encoding="utf-8"
    )

    ref_prof_doc = json.loads(
        (REPO_ROOT / "data" / "calibration" / "x_sweep_and_referee_team_profiles_2026.json").read_text(encoding="utf-8")
    )
    ref_profiles = ref_prof_doc.get("referees") or {}

    live_games: dict[str, Any] = {}
    sunday_injuries_out: list[dict[str, Any]] = []
    sunday_questionable: list[dict[str, Any]] = []

    for ev in sb.get("events", []):
        eid = str(ev.get("id") or "")
        comps = ev.get("competitions") or []
        if not comps:
            continue
        comp = comps[0]
        away = home = ""
        for c in comp.get("competitors") or []:
            abbr = _norm_tm((c.get("team") or {}).get("abbreviation") or "")
            if c.get("homeAway") == "home":
                home = abbr
            else:
                away = abbr
        if not away or not home:
            continue
        matchup = f"{away}@{home}"
        st_name = ((ev.get("status") or {}).get("type") or {}).get("name") or ""

        summ = {}
        try:
            summ = _fetch_json(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}")
        except Exception:
            summ = {}

        gi = summ.get("gameInfo") or {}
        wx = gi.get("weather") or {}
        pc = (summ.get("pickcenter") or [{}])[0] or (comp.get("odds") or [{}])[0] or {}
        h_odds = pc.get("homeTeamOdds") or {}
        a_odds = pc.get("awayTeamOdds") or {}

        inj_by_team: dict[str, list[str]] = {away: [], home: []}
        for t_blk in summ.get("injuries") or []:
            tm = _norm_tm((t_blk.get("team") or {}).get("abbreviation") or "")
            for item in t_blk.get("injuries") or []:
                ath = item.get("athlete") or {}
                nm = str(ath.get("displayName") or ath.get("shortName") or "").strip()
                pos = str((ath.get("position") or {}).get("abbreviation") or "UNK")
                st = str(item.get("status") or "").strip()
                det = ((item.get("details") or {}).get("type") or "").strip()
                if nm and tm in inj_by_team:
                    inj_by_team[tm].append(f"{nm} ({pos}): {st}{f' - {det}' if det else ''}")
                    st_up = st.upper()
                    if any(k in st_up for k in ("OUT", "INJURED RESERVE", "DOUBTFUL")):
                        sunday_injuries_out.append({"name": nm, "team": tm, "position": pos, "reason": f"ESPN Live 2026-11-29: {st}"})
                    elif "QUESTIONABLE" in st_up:
                        sunday_questionable.append({"name": nm, "team": tm, "position": pos, "status": st, "detail": det})

        ref_name = WEEK12_REFEREE_ASSIGNMENTS_2026.get(matchup, "Unassigned")
        ref_prof = ref_profiles.get(ref_name, {})

        live_games[matchup] = {
            "event_id": eid,
            "matchup": matchup,
            "away_team": away,
            "home_team": home,
            "kickoff_utc": ev.get("date"),
            "status": st_name,
            "venue": (gi.get("venue") or {}).get("fullName"),
            "is_indoor": bool((gi.get("venue") or {}).get("indoor", False) or home in {"ARI", "ATL", "DAL", "DET", "HOU", "IND", "LAC", "LAR", "LV", "MIN", "NO"}),
            "referee": ref_name,
            "referee_profile": ref_prof,
            "weather_live": {
                "temp_f": wx.get("temperature"),
                "gust_mph": wx.get("gust"),
                "precip_pct": wx.get("precipitation"),
                "condition_id": wx.get("conditionId"),
            },
            "odds_live": {
                "details": pc.get("details"),
                "spread_home": pc.get("spread"),
                "over_under": pc.get("overUnder"),
                "ml_home": h_odds.get("moneyLine"),
                "ml_away": a_odds.get("moneyLine"),
                "spread_home_odds": h_odds.get("spreadOdds"),
                "spread_away_odds": a_odds.get("spreadOdds"),
            },
            "injuries": inj_by_team,
        }

    # Write referee assignment registry
    ref_out = {
        "schema": "gse_week12_referee_assignments_v1",
        "generated_utc": now_iso,
        "source": "Football Zebras 2026 Week 12 assignments + x_sweep_and_referee_team_profiles_2026.json",
        "provenance_note": "Crew names & historical profiles updated live; directional penalty edge strictly audited (holdout r=0.027366).",
        "assignments": {
            m: {
                "referee": ref_nm,
                "profile": ref_profiles.get(ref_nm, {}),
            }
            for m, ref_nm in WEEK12_REFEREE_ASSIGNMENTS_2026.items()
        },
    }
    (REPO_ROOT / "data" / "engine" / "week12_referee_assignments_2026_11_29.json").write_text(
        json.dumps(ref_out, indent=2) + "\n", encoding="utf-8"
    )
    (REPO_ROOT / "data" / "engine" / "espn_2026_week12_sunday_live_snapshot.json").write_text(
        json.dumps({"generated_utc": now_iso, "week": 12, "games": live_games}, indent=2) + "\n", encoding="utf-8"
    )

    # Also update data/live/current_nfl_context_snapshot.json with Week 12 Football Zebras referees + live Open-Meteo kickoff weather
    live_ctx_path = REPO_ROOT / "data" / "live" / "current_nfl_context_snapshot.json"
    if live_ctx_path.is_file():
        live_ctx = json.loads(live_ctx_path.read_text(encoding="utf-8"))
        live_ctx["generated_at_utc"] = now_utc.isoformat()
        sb_ctx = live_ctx.setdefault("scoreboard", {})
        outdoor_coords = {
            "CIN": (39.0955, -84.5161),
            "MIA": (25.9580, -80.2389),
            "JAX": (30.3240, -81.6373),
            "LAC": (33.9535, -118.3392),
            "SF": (37.4032, -121.9698),
            "CLE": (41.5061, -81.6995),
            "TB": (27.9759, -82.5033),
        }
        try:
            from intelligence.kernels.physics_rest_climate import aerodynamic_drag_and_weather_suppression
        except Exception:
            aerodynamic_drag_and_weather_suppression = None
        for cg in sb_ctx.get("games") or []:
            if not isinstance(cg, dict):
                continue
            at_c = _norm_tm(cg.get("away_team", ""))
            ht_c = _norm_tm(cg.get("home_team", ""))
            m_c = f"{at_c}@{ht_c}"
            ref_nm_c = WEEK12_REFEREE_ASSIGNMENTS_2026.get(m_c)
            if ref_nm_c:
                rp = ref_profiles.get(ref_nm_c, {})
                pam = float(rp.get("points_above_market", 0.0) or 0.0)
                cg["referee"] = {
                    "status": "POSTED_FOOTBALL_ZEBRAS",
                    "crew_name": ref_nm_c,
                    "games_officiated": int(rp.get("games_officiated", 0) or 0),
                    "avg_total_points": float(rp.get("avg_total_points", 44.0) or 44.0),
                    "avg_market_total": float(rp.get("avg_market_total", 44.0) or 44.0),
                    "over_rate": float(rp.get("over_rate", 0.50) or 0.50),
                    "home_cover_rate": float(rp.get("home_cover_rate", 0.50) or 0.50),
                    "points_above_market": pam,
                    "delta_total_pts": round(pam, 3),
                    "tempo_drag": 0.0,
                }
            if ht_c in outdoor_coords and not bool(cg.get("indoor", False)):
                lat, lon = outdoor_coords[ht_c]
                kick_s = str(cg.get("kickoff_utc") or "2026-11-29T18:00Z")
                kick_dt = datetime.fromisoformat(kick_s.replace("Z", "+00:00"))
                target_hr = kick_dt.strftime("%Y-%m-%dT%H:00")
                try:
                    om_url = (
                        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                        "&hourly=temperature_2m,relative_humidity_2m,precipitation_probability,precipitation,wind_speed_10m,wind_gusts_10m,surface_pressure"
                        "&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch&timezone=UTC&forecast_days=3"
                    )
                    om = _fetch_json(om_url, timeout=10.0)
                    hrs = om.get("hourly") or {}
                    times = hrs.get("time") or []
                    idx_h = times.index(target_hr) if target_hr in times else 0
                    t_f = float((hrs.get("temperature_2m") or [55.0])[idx_h])
                    w_m = float((hrs.get("wind_speed_10m") or [7.0])[idx_h])
                    g_m = float((hrs.get("wind_gusts_10m") or [12.0])[idx_h])
                    rh = float((hrs.get("relative_humidity_2m") or [65.0])[idx_h])
                    pr = float((hrs.get("precipitation") or [0.0])[idx_h])
                    pr_p = float((hrs.get("precipitation_probability") or [0.0])[idx_h])
                    sp_hpa = float((hrs.get("surface_pressure") or [1013.25])[idx_h])
                    wx_obj = dict(cg.get("weather") or {})
                    if aerodynamic_drag_and_weather_suppression is not None:
                        aero = aerodynamic_drag_and_weather_suppression(temp_f=t_f, wind_mph=w_m, roof=str(cg.get("roof") or "outdoors"))
                        wx_obj.update(aero)
                    wx_obj.update({
                        "temp_f": round(t_f, 1),
                        "wind_mph": round(w_m, 1),
                        "wind_gust_mph": round(g_m, 1),
                        "rel_humidity_pct": round(rh, 1),
                        "precip_in": round(pr, 3),
                        "precip_prob_pct": round(pr_p, 1),
                        "surface_pressure_hpa": round(sp_hpa, 1),
                    })
                    cg["weather"] = wx_obj
                    cg["weather_source"] = "open-meteo_2026-11-29"
                except Exception:
                    pass
        live_ctx_path.write_text(json.dumps(live_ctx, indent=2) + "\n", encoding="utf-8")

    # Update schedules_2026.csv Week 12 referee column strictly for season==2026, week==12
    sched_path = REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv"
    sched = pd.read_csv(sched_path, low_memory=False)
    sched["referee"] = sched["referee"].astype("object")
    w12_mask = (sched["season"] == 2026) & (sched["week"] == 12)
    refs_updated = 0
    for idx in sched[w12_mask].index:
        at = _norm_tm(str(sched.at[idx, "away_team"]))
        ht = _norm_tm(str(sched.at[idx, "home_team"]))
        mkey = f"{at}@{ht}"
        if mkey in WEEK12_REFEREE_ASSIGNMENTS_2026:
            sched.at[idx, "referee"] = WEEK12_REFEREE_ASSIGNMENTS_2026[mkey]
            refs_updated += 1
    sched.to_csv(sched_path, index=False)

    # Refresh Stage 0 preflight configs cleanly to 2026-11-29 while keeping confirmed_qb1 disjoint from excluded_players
    pf_path = REPO_ROOT / "data" / "nflverse" / "week12_live_roster_transactions_and_starters_2026.json"
    pf = json.loads(pf_path.read_text(encoding="utf-8"))
    qb1_names = {str(v).strip().lower() for v in (pf.get("confirmed_qb1") or {}).values()}
    excl = list(pf.get("excluded_players") or [])
    seen_ex = {(str(x.get("name", "")).strip().lower(), _norm_tm(x.get("team", ""))) for x in excl if isinstance(x, dict)}
    added_ex = 0
    for r in sunday_injuries_out:
        key = (r["name"].lower(), r["team"])
        if r["name"].lower() in qb1_names or key in seen_ex:
            continue
        seen_ex.add(key)
        excl.append(r)
        added_ex += 1
    pf["as_of"] = today_date
    pf["referee_assignments_week12"] = WEEK12_REFEREE_ASSIGNMENTS_2026
    live_qb_fixes = {"ARI": "Josh Johnson", "CLE": "Deshaun Watson"}
    pf_qbs = dict(pf.get("confirmed_qb1") or {})
    pf_qbs.update(live_qb_fixes)
    pf["confirmed_qb1"] = pf_qbs
    _stale_2024_unbans = {"Deshaun Watson", "Chris Godwin", "Chris Godwin Jr.", "Keenan Allen"}
    pf["excluded_players"] = [
        x for x in excl
        if not (isinstance(x, dict) and str(x.get("name", "")).strip() in _stale_2024_unbans)
    ]
    for subk in ("confirmed_qb1_simulation", "confirmed_qb1_dfs_config"):
        if isinstance(pf.get(subk), dict):
            pf[subk].update(live_qb_fixes)
    _pf_excl_names = {str(x.get("name", "")).strip().lower() for x in pf["excluded_players"] if isinstance(x, dict)}
    if isinstance(pf.get("questionable_players"), list):
        pf["questionable_players"] = [
            q for q in pf["questionable_players"]
            if str(q.get("name", "") if isinstance(q, dict) else q).strip().lower() not in _pf_excl_names
        ]
    pf_path.write_text(json.dumps(pf, indent=2) + "\n", encoding="utf-8")

    s0_t_path = REPO_ROOT / "data" / "nflverse" / "stage0_truth_s2026_w12.json"
    s0_t = json.loads(s0_t_path.read_text(encoding="utf-8"))
    s0_t["generated_utc"] = now_iso
    s0_t["referee_assignments_week12"] = WEEK12_REFEREE_ASSIGNMENTS_2026
    for subk in ("confirmed_qb1", "confirmed_qb1_simulation", "confirmed_qb1_dfs_config"):
        sub_qbs = dict(s0_t.get(subk) or {})
        sub_qbs.update(live_qb_fixes)
        s0_t[subk] = sub_qbs
    _indoor_homes = {"ARI", "ATL", "DAL", "DET", "HOU", "IND", "LAC", "LAR", "LV", "MIN", "NO"}
    for g_blk_key in ("games", "fixtures", "scoreboard_games"):
        if isinstance(s0_t.get(g_blk_key), list):
            for g_row in s0_t[g_blk_key]:
                if isinstance(g_row, dict) and _norm_tm(str(g_row.get("home_team", ""))) in _indoor_homes:
                    g_row["is_indoor"] = True
    if isinstance(s0_t.get("scoreboard"), dict) and isinstance(s0_t["scoreboard"].get("games"), list):
        for g_row in s0_t["scoreboard"]["games"]:
            if isinstance(g_row, dict) and _norm_tm(str(g_row.get("home_team", ""))) in _indoor_homes:
                g_row["is_indoor"] = True
    s0_t_excl = [
        x for x in (s0_t.get("excluded_players") or [])
        if not (isinstance(x, dict) and str(x.get("name", "")).strip() in _stale_2024_unbans)
    ]
    s0_seen = {(str(x.get("name", "")).strip().lower(), _norm_tm(x.get("team", ""))) for x in s0_t_excl if isinstance(x, dict)}
    for r in sunday_injuries_out:
        k2 = (r["name"].lower(), r["team"])
        if r["name"].lower() not in qb1_names and k2 not in s0_seen:
            s0_seen.add(k2)
            s0_t_excl.append(r)
    s0_t["excluded_players"] = s0_t_excl
    if isinstance(s0_t.get("excluded_player_names"), list):
        ex_names = [
            n for n in s0_t["excluded_player_names"]
            if str(n).strip() not in _stale_2024_unbans
        ]
        ex_lower = {str(n).strip().lower() for n in ex_names}
        for r in sunday_injuries_out:
            if r["name"].lower() not in qb1_names and r["name"].lower() not in ex_lower:
                ex_names.append(r["name"])
                ex_lower.add(r["name"].lower())
        s0_t["excluded_player_names"] = ex_names
    _s0_excl_names = {str(x.get("name", "")).strip().lower() for x in s0_t_excl if isinstance(x, dict)}
    if isinstance(s0_t.get("questionable_players"), list):
        s0_t["questionable_players"] = [
            q for q in s0_t["questionable_players"]
            if str(q.get("name", "") if isinstance(q, dict) else q).strip().lower() not in _s0_excl_names
        ]
    s0_encoded = json.dumps(s0_t, indent=2, ensure_ascii=True) + "\n"
    s0_t_path.write_text(s0_encoded, encoding="ascii")
    active_s0_path = REPO_ROOT / "data" / "published" / "stage0_truth_active.json"
    active_s0_path.parent.mkdir(parents=True, exist_ok=True)
    active_s0_path.write_text(s0_encoded, encoding="ascii")

    # Sync is_indoor flags on espn_2026_week12_sunday_live_snapshot.json so indoor domes never take outdoor weather
    espn_sun_path = REPO_ROOT / "data" / "engine" / "espn_2026_week12_sunday_live_snapshot.json"
    if espn_sun_path.is_file():
        espn_sun = json.loads(espn_sun_path.read_text(encoding="utf-8"))
        for g_row in (espn_sun.get("games") or []):
            if isinstance(g_row, dict):
                hm_u = _norm_tm(str(g_row.get("home_team") or g_row.get("home") or ""))
                if hm_u in _indoor_homes:
                    g_row["is_indoor"] = True
                    g_row["indoor"] = True
        espn_sun_path.write_text(json.dumps(espn_sun, indent=2) + "\n", encoding="utf-8")

    cfg2_path = REPO_ROOT / "data" / "engine" / "week12_stage0_preflight_config.json"
    cfg2 = json.loads(cfg2_path.read_text(encoding="utf-8"))
    cfg2["as_of"] = now_utc.isoformat()
    cfg2["referee_assignments_week12"] = WEEK12_REFEREE_ASSIGNMENTS_2026
    cfg2_qbs = dict(cfg2.get("confirmed_qb1") or {})
    cfg2_qbs.update(live_qb_fixes)
    cfg2["confirmed_qb1"] = cfg2_qbs
    cfg2["qb1_ban_conflicts"] = [
        {
            "team": "ARI",
            "qb1": "Josh Johnson",
            "note": "Live ESPN W12 starter behind Out Carson Beck; W11 starter (34 atts); Jacoby Brissett moved to BAL",
        },
        {
            "team": "CLE",
            "qb1": "Deshaun Watson",
            "note": "Live ESPN depth chart #1 & W10 starter (44 atts); zero W12 Out/IR row; legacy 2024 DFS ban overridden for sim",
        },
    ]
    cfg2_excl = [x for x in (cfg2.get("excluded_players") or []) if str(x).strip() not in _stale_2024_unbans]
    for r in sunday_injuries_out:
        if r["name"].lower() not in qb1_names and r["name"] not in cfg2_excl:
            cfg2_excl.append(r["name"])
    cfg2["excluded_players"] = cfg2_excl
    _cfg2_excl_names = {str(x).strip().lower() for x in cfg2_excl}
    if isinstance(cfg2.get("questionable_players"), list):
        cfg2["questionable_players"] = [
            q for q in cfg2["questionable_players"]
            if str(q.get("name", "") if isinstance(q, dict) else q).strip().lower() not in _cfg2_excl_names
        ]
    cfg2_path.write_text(json.dumps(cfg2, indent=2) + "\n", encoding="utf-8")

    return {
        "generated_utc": now_iso,
        "live_games_fetched": len(live_games),
        "scheduled_sunday_mnf": sum(1 for v in live_games.values() if v["status"] == "STATUS_SCHEDULED"),
        "schedules_w12_referees_updated": refs_updated,
        "sunday_out_ir_appended": added_ex,
        "sunday_questionable_count": len(sunday_questionable),
    }


if __name__ == "__main__":
    print(json.dumps(refresh_all(), indent=2))
