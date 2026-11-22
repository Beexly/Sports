#!/usr/bin/env python3
"""Layer 7 (Price-Check Only) 360-Degree Pinnacle Arcadia Two-Sided Markets & Props Fetcher.

Fetches full-game (p0), 1st-half (p1), 1st-quarter (p3), team totals, player props,
and game props from Pinnacle Guest API (League 889), computes Class B multiplicative de-vig
fair probabilities, hard-stamps ``used_in_simulation_features: false``, and updates the
freshness manifest.
"""

from __future__ import annotations

import json
import pathlib
import re
import urllib.request
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

TEAM_FULL_TO_ABBR = {
    "Arizona Cardinals": "ARI",
    "Atlanta Falcons": "ATL",
    "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR",
    "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN",
    "Cleveland Browns": "CLE",
    "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN",
    "Detroit Lions": "DET",
    "Green Bay Packers": "GB",
    "Houston Texans": "HOU",
    "Indianapolis Colts": "IND",
    "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC",
    "Las Vegas Raiders": "LV",
    "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LAR",
    "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN",
    "New England Patriots": "NE",
    "New Orleans Saints": "NO",
    "New York Giants": "NYG",
    "New York Jets": "NYJ",
    "Philadelphia Eagles": "PHI",
    "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF",
    "Seattle Seahawks": "SEA",
    "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN",
    "Washington Commanders": "WAS",
}

PERIOD_LABELS = {0: "full_game", 1: "1H", 3: "1Q"}

PROP_SUFFIX_MAP = [
    ("Total Rushing + Receiving Yards", "rush_rec_yds"),
    ("Total Passing + Rushing Yards", "pass_rush_yds"),
    ("Total Passing Yards", "pass_yds"),
    ("Total Pass Attempts", "pass_att"),
    ("Total Pass Completions", "pass_comp"),
    ("Total Touchdown Passes", "pass_tds"),
    ("Total Passing TDs", "pass_tds"),
    ("Total Interceptions", "ints"),
    ("Total Rushing Yards", "rush_yds"),
    ("Total Rush Attempts", "rush_att"),
    ("Total Receiving Yards", "rec_yds"),
    ("Total Receptions", "receptions"),
    ("Total Kicking Points", "kicking_pts"),
    ("Total Field Goals", "fg_made"),
    ("Total Touchdowns", "anytime_td"),
    ("Longest Reception", "longest_rec"),
    ("Longest Rush", "longest_rush"),
    ("Longest Completion", "longest_pass"),
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _get_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def american_to_implied(odds: int | float | None) -> float | None:
    if odds is None or odds == 0:
        return None
    o = float(odds)
    return abs(o) / (abs(o) + 100.0) if o < 0 else 100.0 / (o + 100.0)


def class_b_devig_pair(odds_a: int | float | None, odds_b: int | float | None) -> tuple[float | None, float | None, float | None]:
    pa = american_to_implied(odds_a)
    pb = american_to_implied(odds_b)
    if pa is None or pb is None or (pa + pb) <= 0:
        return None, None, None
    s = pa + pb
    return round(pa / s, 5), round(pb / s, 5), round((s - 1.0) * 100.0, 3)


def _parse_prop_desc(desc: str) -> tuple[str, str]:
    for suf, cat in PROP_SUFFIX_MAP:
        if desc.endswith(suf):
            player = desc[: -len(suf)].strip(" -")
            return player, cat
    m = re.match(r"^(.*?)\s*\((.+?)\)$", desc)
    if m:
        return m.group(1).strip(), m.group(2).strip().lower().replace(" ", "_")
    return desc, "other"


def fetch_and_build_pinnacle_360() -> dict[str, Any]:
    fetched_utc = _utc_now()
    matchups = _get_json("https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups")
    markets = _get_json("https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/markets/straight")
    m_by_id = {m["id"]: m for m in matchups}

    games: dict[str, dict[str, Any]] = {}
    parent_to_matchup: dict[int, str] = {}

    for m in matchups:
        if m.get("parentId") or m.get("type") != "matchup":
            continue
        parts = m.get("participants") or []
        hm_name = next((p.get("name") for p in parts if p.get("alignment") == "home"), "")
        aw_name = next((p.get("name") for p in parts if p.get("alignment") == "away"), "")
        hm = TEAM_FULL_TO_ABBR.get(hm_name, "")
        aw = TEAM_FULL_TO_ABBR.get(aw_name, "")
        if not hm or not aw:
            continue
        key = f"{aw}@{hm}"
        parent_to_matchup[m["id"]] = key
        games[key] = {
            "matchup": key,
            "away": aw,
            "home": hm,
            "start_utc": m.get("startTime"),
            "used_in_simulation_features": False,
            "periods": {"full_game": {}, "1H": {}, "1Q": {}},
            "player_props": [],
            "game_props": [],
        }

    total_two_sided_period = 0
    total_two_sided_player_props = 0
    total_game_props = 0
    prop_category_counts: dict[str, int] = {}

    for mk in markets:
        mu_id = mk.get("matchupId")
        mu = m_by_id.get(mu_id, {})
        sp = mu.get("special")
        prices = mk.get("prices") or []

        if not sp:
            matchup_key = parent_to_matchup.get(mu_id)
            if not matchup_key or matchup_key not in games:
                continue
            p_label = PERIOD_LABELS.get(int(mk.get("period", -1)))
            if not p_label or len(prices) < 2:
                continue
            mtype = str(mk.get("type"))
            is_alt = bool(mk.get("isAlternate", False))
            side = mk.get("side")

            by_desig = {str(p.get("designation", "")).lower(): p for p in prices}
            rec: dict[str, Any] = {"type": mtype, "is_alternate": is_alt, "status": mk.get("status")}
            if mtype == "moneyline" and "home" in by_desig and "away" in by_desig:
                fh, fa, hold = class_b_devig_pair(by_desig["home"].get("price"), by_desig["away"].get("price"))
                rec.update({
                    "home_odds": by_desig["home"].get("price"),
                    "away_odds": by_desig["away"].get("price"),
                    "fair_home_prob": fh,
                    "fair_away_prob": fa,
                    "hold_pct": hold,
                })
            elif mtype == "spread" and "home" in by_desig and "away" in by_desig:
                fh, fa, hold = class_b_devig_pair(by_desig["home"].get("price"), by_desig["away"].get("price"))
                rec.update({
                    "home_line": by_desig["home"].get("points"),
                    "home_odds": by_desig["home"].get("price"),
                    "away_line": by_desig["away"].get("points"),
                    "away_odds": by_desig["away"].get("price"),
                    "fair_home_cover_prob": fh,
                    "fair_away_cover_prob": fa,
                    "hold_pct": hold,
                })
            elif mtype in ("total", "team_total") and "over" in by_desig and "under" in by_desig:
                fo, fu, hold = class_b_devig_pair(by_desig["over"].get("price"), by_desig["under"].get("price"))
                rec.update({
                    "side": side,
                    "line": by_desig["over"].get("points"),
                    "over_odds": by_desig["over"].get("price"),
                    "under_odds": by_desig["under"].get("price"),
                    "fair_over_prob": fo,
                    "fair_under_prob": fu,
                    "hold_pct": hold,
                })
            else:
                continue

            total_two_sided_period += 1
            slot_key = f"{mtype}_{side}" if (mtype == "team_total" and side) else mtype
            per_dict = games[matchup_key]["periods"][p_label]
            if not is_alt:
                per_dict[slot_key] = rec
            else:
                per_dict.setdefault(f"{slot_key}_alts", []).append(rec)
        else:
            parent_id = mu.get("parentId")
            matchup_key = parent_to_matchup.get(parent_id)
            if not matchup_key or matchup_key not in games:
                continue
            cat = str(sp.get("category") or "")
            desc = str(sp.get("description") or "")
            parts = {p["id"]: p.get("name", "") for p in (mu.get("participants") or [])}
            priced_sides = [
                {
                    "label": parts.get(pr.get("participantId"), ""),
                    "line": pr.get("points"),
                    "odds": pr.get("price"),
                }
                for pr in prices
                if pr.get("price") is not None
            ]
            if cat == "Player Props" and len(priced_sides) == 2:
                over_s = next((x for x in priced_sides if str(x["label"]).lower() == "over"), priced_sides[0])
                under_s = next((x for x in priced_sides if str(x["label"]).lower() == "under"), priced_sides[1])
                fo, fu, hold = class_b_devig_pair(over_s["odds"], under_s["odds"])
                player_name, market_cat = _parse_prop_desc(desc)
                prop_category_counts[market_cat] = prop_category_counts.get(market_cat, 0) + 1
                total_two_sided_player_props += 1
                games[matchup_key]["player_props"].append({
                    "player": player_name,
                    "market": market_cat,
                    "description": desc,
                    "line": over_s.get("line"),
                    "over_label": over_s["label"],
                    "over_odds": over_s["odds"],
                    "under_label": under_s["label"],
                    "under_odds": under_s["odds"],
                    "fair_over_prob": fo,
                    "fair_under_prob": fu,
                    "hold_pct": hold,
                })
            elif cat == "Game Props" and priced_sides:
                total_game_props += 1
                games[matchup_key]["game_props"].append({
                    "description": desc,
                    "sides": priced_sides,
                })

    payload = {
        "schema": "gse_pinnacle_360_pricecheck_v1",
        "fetched_at_utc": fetched_utc,
        "used_in_simulation_features": False,
        "games_count": len(games),
        "total_two_sided_period_markets": total_two_sided_period,
        "total_two_sided_player_props": total_two_sided_player_props,
        "total_game_props": total_game_props,
        "player_prop_categories": prop_category_counts,
        "games": games,
    }
    return payload


def main() -> int:
    payload = fetch_and_build_pinnacle_360()
    out_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    manifest_path = REPO_ROOT / "data" / "audits" / "nov22_sun_mon_data_freshness_manifest_2026_11_21.json"
    if manifest_path.exists():
        man = json.loads(manifest_path.read_text(encoding="utf-8"))
        man["layer_7_pinnacle_360_pricecheck"] = {
            "fetched_at_utc": payload["fetched_at_utc"],
            "used_in_simulation_features": False,
            "games_count": payload["games_count"],
            "total_two_sided_period_markets": payload["total_two_sided_period_markets"],
            "total_two_sided_player_props": payload["total_two_sided_player_props"],
            "total_game_props": payload["total_game_props"],
            "player_prop_categories": payload["player_prop_categories"],
        }
        manifest_path.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")

    print(
        f"[PINNACLE 360 PRICECHECK] games={payload['games_count']} "
        f"period_2sided={payload['total_two_sided_period_markets']} "
        f"player_props_2sided={payload['total_two_sided_player_props']} "
        f"game_props={payload['total_game_props']} "
        f"cats={payload['player_prop_categories']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
