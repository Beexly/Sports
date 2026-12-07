"""Live 360-Degree Sportsbook Market, Multi-Book Splits & Next Gen Stats Connectors.

Clean-room connectors fetching strictly live public endpoints:
1. DraftKings Nash v1 Sportscontent API (all ~20 categories, 400+ strictly two-sided
   Over/Under, Spread, Moneyline, Yes/No, and H2H markets across 1Q-4Q, 1H/2H, QB,
   Skill, Kicking, Special Teams, and Defense/IDP; one-sided milestone ladders are
   logged separately without fabricating two-sided juice).
2. ActionNetwork public scoreboard splits (7+ books consensus, opening vs current line
   movement, ticket% vs money% splits, reverse-line-movement detection, consensus outliers).
3. NFL Next Gen Stats statboard API (`passing`, `receiving`, `rushing`) with Referer
   header joined on `gsis_id` against local `nflverse` `roster_2026.parquet`.
"""
from __future__ import annotations

import concurrent.futures
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import duckdb
import httpx

from intelligence.props.gse_prop_composite_and_edge_engine import (
    detect_consensus_line_outliers,
)

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

TEAM_SYNONYMS: dict[str, tuple[str, ...]] = {
    "ARI": ("ARI CARDINALS", "ARIZONA CARDINALS", "CARDINALS"),
    "ATL": ("ATL FALCONS", "ATLANTA FALCONS", "FALCONS"),
    "BAL": ("BAL RAVENS", "BALTIMORE RAVENS", "RAVENS"),
    "BUF": ("BUF BILLS", "BUFFALO BILLS", "BILLS"),
    "CAR": ("CAR PANTHERS", "CAROLINA PANTHERS", "PANTHERS"),
    "CHI": ("CHI BEARS", "CHICAGO BEARS", "BEARS"),
    "CIN": ("CIN BENGALS", "CINCINNATI BENGALS", "BENGALS"),
    "CLE": ("CLE BROWNS", "CLEVELAND BROWNS", "BROWNS"),
    "DAL": ("DAL COWBOYS", "DALLAS COWBOYS", "COWBOYS"),
    "DEN": ("DEN BRONCOS", "DENVER BRONCOS", "BRONCOS"),
    "DET": ("DET LIONS", "DETROIT LIONS", "LIONS"),
    "GB": ("GB PACKERS", "GREEN BAY PACKERS", "PACKERS"),
    "HOU": ("HOU TEXANS", "HOUSTON TEXANS", "TEXANS"),
    "IND": ("IND COLTS", "INDIANAPOLIS COLTS", "COLTS"),
    "JAX": ("JAX JAGUARS", "JAC JAGUARS", "JACKSONVILLE JAGUARS", "JAGUARS"),
    "KC": ("KC CHIEFS", "KANSAS CITY CHIEFS", "CHIEFS"),
    "LA": ("LA RAMS", "LOS ANGELES RAMS", "RAMS"),
    "LAR": ("LA RAMS", "LOS ANGELES RAMS", "RAMS"),
    "LAC": ("LA CHARGERS", "LOS ANGELES CHARGERS", "CHARGERS"),
    "LV": ("LV RAIDERS", "LAS VEGAS RAIDERS", "RAIDERS"),
    "MIA": ("MIA DOLPHINS", "MIAMI DOLPHINS", "DOLPHINS"),
    "MIN": ("MIN VIKINGS", "MINNESOTA VIKINGS", "VIKINGS"),
    "NE": ("NE PATRIOTS", "NEW ENGLAND PATRIOTS", "PATRIOTS"),
    "NO": ("NO SAINTS", "NEW ORLEANS SAINTS", "SAINTS"),
    "NYG": ("NY GIANTS", "NEW YORK GIANTS", "GIANTS"),
    "NYJ": ("NY JETS", "NEW YORK JETS", "JETS"),
    "PHI": ("PHI EAGLES", "PHILADELPHIA EAGLES", "EAGLES"),
    "PIT": ("PIT STEELERS", "PITTSBURGH STEELERS", "STEELERS"),
    "SEA": ("SEA SEAHAWKS", "SEATTLE SEAHAWKS", "SEAHAWKS"),
    "SF": ("SF 49ERS", "SAN FRANCISCO 49ERS", "49ERS"),
    "TB": ("TB BUCCANEERS", "TAMPA BAY BUCCANEERS", "BUCCANEERS"),
    "TEN": ("TEN TITANS", "TENNESSEE TITANS", "TITANS"),
    "WAS": ("WAS COMMANDERS", "WSH COMMANDERS", "WASHINGTON COMMANDERS", "COMMANDERS"),
    "WSH": ("WAS COMMANDERS", "WSH COMMANDERS", "WASHINGTON COMMANDERS", "COMMANDERS"),
}


def _parse_dk_american(raw: Any) -> int | None:
    """Parse DraftKings display American odds, normalizing Unicode minus signs."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        v = int(round(float(raw)))
        return v if v != 0 else None
    s = str(raw).strip().upper().replace("\u2212", "-").replace("\u2013", "-").replace("+", "")
    if not s:
        return None
    if s in ("EVEN", "EV"):
        return 100
    try:
        val = int(float(s))
        return val if val != 0 else None
    except Exception:
        return None


def _http_get_json(
    url: str, *, headers: dict[str, str] | None = None, timeout: float = 12.0
) -> dict[str, Any]:
    if not str(url).lower().startswith(("https://", "http://")):
        raise ValueError(f"Unsupported URL scheme: {url!r}")
    resp = httpx.get(
        url,
        headers=headers or BROWSER_HEADERS,
        timeout=timeout,
        trust_env=False,
        follow_redirects=True,
    )
    resp.raise_for_status()
    return resp.json()


def _resolve_dk_event_id(
    away: str,
    home: str,
    *,
    timeout: float = 12.0,
    league_data: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Resolve DraftKings NFL league event ID matching `(away, home)`."""
    data = league_data or _http_get_json(
        "https://sportsbook-nash.draftkings.com/api/sportscontent/dkusnj/v1/leagues/88808",
        timeout=timeout,
    )
    away_syns = TEAM_SYNONYMS.get(away.upper(), (away.upper(),))
    home_syns = TEAM_SYNONYMS.get(home.upper(), (home.upper(),))
    for ev in data.get("events") or []:
        name_u = str(ev.get("name") or "").upper()
        if any(a in name_u for a in away_syns) and any(h in name_u for h in home_syns):
            return str(ev["id"]), str(ev.get("name") or "")
    raise RuntimeError(f"DraftKings Nash event not found for {away} @ {home}")


def _extract_market_player(market_name: str, selections: Sequence[dict[str, Any]]) -> str:
    for sel in selections:
        for part in sel.get("participants") or []:
            if str(part.get("type") or "") == "Player" and part.get("name"):
                return str(part["name"]).strip()
    # Fallback prefix extraction for markets formatted like "<Player> Receiving Yards O/U"
    for marker in (
        " Passing ",
        " Rushing ",
        " Receiving ",
        " Receptions",
        " Longest ",
        " Total Sacks",
        " Tackles ",
        " Assists ",
        " Field Goals ",
        " Kicking Points",
        " Extra Points ",
        " Interceptions ",
        " Anytime TD",
        " 1st TD",
        ": 1st Catch",
    ):
        if marker in market_name:
            return market_name.split(marker, 1)[0].strip()
    return ""


def _classify_two_sided_pair(
    market_name: str,
    cat_name: str,
    selections: Sequence[dict[str, Any]],
) -> dict[str, Any] | None:
    """Validate strictly two-sided market (no synthetic odds or milestone fakes)."""
    if len(selections) != 2:
        return None
    s0, s1 = selections[0], selections[1]
    l0 = str(s0.get("label") or "").strip()
    l1 = str(s1.get("label") or "").strip()
    o0 = _parse_dk_american((s0.get("displayOdds") or {}).get("american"))
    o1 = _parse_dk_american((s1.get("displayOdds") or {}).get("american"))
    if o0 is None or o1 is None:
        return None

    low0, low1 = l0.lower(), l1.lower()
    # Exclude 1-sided milestone pairs such as ("1+", "2+") or ("5+", "10+")
    if l0.endswith("+") and l1.endswith("+"):
        return None
    if (low0.startswith("under") and low1.startswith("over")) or (
        low0 == "no" and low1 == "yes"
    ):
        s0, s1 = s1, s0
        l0, l1 = l1, l0
        o0, o1 = o1, o0

    line = s0.get("points")
    if line is None:
        line = s1.get("points")
    player = _extract_market_player(market_name, (s0, s1))
    return {
        "category_name": cat_name.strip(),
        "market_id": str(s0.get("marketId") or ""),
        "market_name": market_name.strip(),
        "player_name": player,
        "line": float(line) if line is not None else None,
        "side_a_label": l0,
        "side_a_odds": int(o0),
        "side_a_points": float(s0["points"]) if s0.get("points") is not None else None,
        "side_b_label": l1,
        "side_b_odds": int(o1),
        "side_b_points": float(s1["points"]) if s1.get("points") is not None else None,
        "two_sided": True,
    }


def fetch_draftkings_nash_360_board(
    away: str,
    home: str,
    *,
    dk_event_id: str | None = None,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Pull all live DraftKings Nash v1 categories and strictly classify two-sided markets."""
    ev_name = f"{away} @ {home}"
    if not dk_event_id:
        dk_event_id, ev_name = _resolve_dk_event_id(away, home, timeout=timeout)

    base = (
        "https://sportsbook-nash.draftkings.com/api/sportscontent/dkusnj/v1/"
        f"events/{dk_event_id}"
    )
    root_cat = _http_get_json(f"{base}/categories", timeout=timeout)
    ev0 = (root_cat.get("events") or [{}])[0]
    cats = ev0.get("categories") or []

    def _pull_cat(c: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
        cid = str(c.get("id") or "")
        cname = str(c.get("name") or "").strip()
        payload = _http_get_json(f"{base}/categories/{cid}", timeout=timeout)
        return cid, cname, payload

    two_sided_markets: list[dict[str, Any]] = []
    one_sided_milestones: list[dict[str, Any]] = []
    seen_market_ids: set[str] = set()
    category_counts: dict[str, int] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_pull_cat, c) for c in cats if c.get("id")]
        for f in concurrent.futures.as_completed(futs):
            cid, cname, payload = f.result()
            sels_by_mkt: dict[str, list[dict[str, Any]]] = {}
            for s in payload.get("selections") or []:
                mid = str(s.get("marketId") or "")
                sels_by_mkt.setdefault(mid, []).append(s)
            cat_two = 0
            for m in payload.get("markets") or []:
                mid = str(m.get("id") or "")
                if not mid or mid in seen_market_ids:
                    continue
                seen_market_ids.add(mid)
                mname = str(m.get("name") or "").strip()
                sl = sels_by_mkt.get(mid, [])
                parsed = _classify_two_sided_pair(mname, cname, sl)
                if parsed is not None:
                    parsed["category_id"] = cid
                    two_sided_markets.append(parsed)
                    cat_two += 1
                else:
                    one_sided_milestones.append(
                        {
                            "category_id": cid,
                            "category_name": cname,
                            "market_id": mid,
                            "market_name": mname,
                            "selection_count": len(sl),
                            "gate_status": "ONE_SIDED_OR_MULTI_PASS_ONLY",
                        }
                    )
            category_counts[cname] = cat_two

    two_sided_markets.sort(key=lambda r: (r["category_name"], r["market_name"]))
    return {
        "schema": "gse_dk_nash_360_board_v1",
        "dk_event_id": str(dk_event_id),
        "event_name": ev_name,
        "categories_scanned": len(cats),
        "total_distinct_markets": len(seen_market_ids),
        "two_sided_count": len(two_sided_markets),
        "one_sided_or_multi_count": len(one_sided_milestones),
        "category_two_sided_counts": dict(sorted(category_counts.items())),
        "two_sided_markets": two_sided_markets,
        "one_sided_milestones_sample": one_sided_milestones[:50],
    }


def fetch_action_network_multibook_splits(
    away: str,
    home: str,
    *,
    week: int = 13,
    season: int = 2026,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Pull multi-book spreads/totals/moneylines + ticket/money splits + RLM detection."""
    url = (
        f"https://api.actionnetwork.com/web/v2/scoreboard/nfl"
        f"?week={int(week)}&season={int(season)}&seasonType=reg"
    )
    data = _http_get_json(url, timeout=timeout)
    away_u = "LAR" if away.upper() == "LA" else away.upper()
    home_u = "LAR" if home.upper() == "LA" else home.upper()
    away_opts = {away.upper(), away_u}
    home_opts = {home.upper(), home_u}

    game = None
    for g in data.get("games") or []:
        abbrs = {str(t.get("abbr") or "").upper() for t in (g.get("teams") or [])}
        if (abbrs & away_opts) and (abbrs & home_opts):
            game = g
            break
    if game is None:
        raise RuntimeError(f"ActionNetwork game not found for {away} @ {home} week={week}")

    book_names = {
        "15": "consensus",
        "30": "opening",
        "49": "betmgm",
        "68": "draftkings",
        "69": "fanduel",
        "71": "caesars",
        "75": "bet365",
    }
    mkts = game.get("markets") or {}
    books_summary: list[dict[str, Any]] = []
    spread_quotes: list[dict[str, Any]] = []
    total_quotes: list[dict[str, Any]] = []
    open_row: dict[str, Any] = {}
    cons_row: dict[str, Any] = {}

    for bid, block in sorted(mkts.items()):
        ev = (block or {}).get("event") or {}
        bname = book_names.get(str(bid), f"book_{bid}")
        row: dict[str, Any] = {"book_id": str(bid), "book": bname}
        for sp in ev.get("spread") or []:
            bet_info = sp.get("bet_info") or {}
            tix_pct = (bet_info.get("tickets") or {}).get("percent")
            mon_pct = (bet_info.get("money") or {}).get("percent")
            if sp.get("side") == "away":
                row["away_spread"] = sp.get("value")
                row["away_spread_odds"] = sp.get("odds")
                row["away_spread_tickets_pct"] = tix_pct
                row["away_spread_money_pct"] = mon_pct
            elif sp.get("side") == "home":
                row["home_spread"] = sp.get("value")
                row["home_spread_odds"] = sp.get("odds")
                row["home_spread_tickets_pct"] = tix_pct
                row["home_spread_money_pct"] = mon_pct
        for tot in ev.get("total") or []:
            bet_info = tot.get("bet_info") or {}
            tix_pct = (bet_info.get("tickets") or {}).get("percent")
            mon_pct = (bet_info.get("money") or {}).get("percent")
            if tot.get("side") == "over":
                row["total"] = tot.get("value")
                row["over_odds"] = tot.get("odds")
                row["over_tickets_pct"] = tix_pct
                row["over_money_pct"] = mon_pct
            elif tot.get("side") == "under":
                row["under_odds"] = tot.get("odds")
                row["under_tickets_pct"] = tix_pct
                row["under_money_pct"] = mon_pct
        for ml in ev.get("moneyline") or []:
            bet_info = ml.get("bet_info") or {}
            tix_pct = (bet_info.get("tickets") or {}).get("percent")
            mon_pct = (bet_info.get("money") or {}).get("percent")
            if ml.get("side") == "away":
                row["away_ml"] = ml.get("odds")
                row["away_ml_tickets_pct"] = tix_pct
                row["away_ml_money_pct"] = mon_pct
            elif ml.get("side") == "home":
                row["home_ml"] = ml.get("odds")
                row["home_ml_tickets_pct"] = tix_pct
                row["home_ml_money_pct"] = mon_pct

        books_summary.append(row)
        if str(bid) == "30":
            open_row = row
        if str(bid) == "15":
            cons_row = row
        if str(bid) != "30":
            if row.get("away_spread") is not None:
                spread_quotes.append({"book": bname, "line": float(row["away_spread"])})
            if row.get("total") is not None:
                total_quotes.append({"book": bname, "line": float(row["total"])})

    total_open = open_row.get("total")
    total_cons = cons_row.get("total")
    total_move = (
        round(float(total_cons) - float(total_open), 2)
        if (total_open is not None and total_cons is not None)
        else None
    )
    over_tix = cons_row.get("over_tickets_pct")
    total_rlm_under = bool(
        total_move is not None
        and total_move <= -1.5
        and over_tix is not None
        and float(over_tix) >= 60.0
    )

    spread_open = open_row.get("away_spread")
    spread_cons = cons_row.get("away_spread")
    spread_move = (
        round(float(spread_cons) - float(spread_open), 2)
        if (spread_open is not None and spread_cons is not None)
        else None
    )

    return {
        "schema": "gse_action_network_multibook_splits_v1",
        "game_id": game.get("id"),
        "status": game.get("status"),
        "start_time": game.get("start_time"),
        "books_count": len(books_summary),
        "opening": open_row,
        "consensus": cons_row,
        "books": books_summary,
        "line_movement": {
            "away_spread_open_to_cons": spread_move,
            "total_open_to_cons": total_move,
            "total_rlm_under_detected": total_rlm_under,
        },
        "consensus_outliers": {
            "away_spread": detect_consensus_line_outliers(spread_quotes, outlier_threshold=0.5),
            "total": detect_consensus_line_outliers(total_quotes, outlier_threshold=0.5),
        },
    }


def fetch_live_ngs_matchup_profiles(
    away: str,
    home: str,
    roster_parquet: Path,
    *,
    season: int = 2026,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Fetch live NFL Next Gen Stats passing/receiving/rushing and join on `gsis_id`."""
    con = duckdb.connect()
    aliases_a = ("LA", "LAR") if away.upper() in ("LA", "LAR") else (away.upper(),)
    aliases_h = ("LA", "LAR") if home.upper() in ("LA", "LAR") else (home.upper(),)
    alias_set = set(aliases_a + aliases_h)
    raw_rows = con.execute(
        "SELECT gsis_id, full_name, team, position FROM read_parquet(?) WHERE gsis_id IS NOT NULL",
        [roster_parquet.as_posix()],
    ).fetchall()
    con.close()
    rows = [r for r in raw_rows if str(r[2] or "").upper() in alias_set]

    gsis_map: dict[str, dict[str, str]] = {
        str(gid): {
            "name": str(nm),
            "team": ("LA" if str(tm).upper() == "LAR" else str(tm).upper()),
            "pos": str(pos),
        }
        for gid, nm, tm, pos in rows
    }

    profiles_by_name: dict[str, dict[str, Any]] = {}
    counts: dict[str, int] = {}
    for kind in ("passing", "receiving", "rushing"):
        url = (
            f"https://nextgenstats.nfl.com/api/statboard/{kind}"
            f"?season={int(season)}&seasonType=REG"
        )
        headers = {
            "User-Agent": BROWSER_HEADERS["User-Agent"],
            "Referer": f"https://nextgenstats.nfl.com/stats/{kind}",
            "Accept": "application/json",
        }
        data = _http_get_json(url, headers=headers, timeout=timeout)
        matched_n = 0
        for item in data.get("stats") or []:
            gid = (item.get("player") or {}).get("gsisId") or item.get("playerGsisId")
            if gid not in gsis_map:
                continue
            meta = gsis_map[gid]
            nm = meta["name"]
            matched_n += 1
            rec = profiles_by_name.setdefault(
                nm.lower(),
                {"name": nm, "team": meta["team"], "pos": meta["pos"], "gsis_id": gid},
            )
            if kind == "passing":
                rec["passing"] = {
                    "attempts": item.get("attempts"),
                    "cpoe": item.get("completionPercentageAboveExpectation"),
                    "avg_time_to_throw": item.get("avgTimeToThrow"),
                    "avg_air_yards": item.get("avgIntendedAirYards"),
                    "aggressiveness": item.get("aggressiveness"),
                }
            elif kind == "receiving":
                rec["receiving"] = {
                    "targets": item.get("targets"),
                    "receptions": item.get("receptions"),
                    "avg_separation": item.get("avgSeparation"),
                    "avg_cushion": item.get("avgCushion"),
                    "yac_above_exp": item.get("avgYACAboveExpectation"),
                    "air_yards_share_pct": item.get("percentShareOfIntendedAirYards"),
                }
            elif kind == "rushing":
                rec["rushing"] = {
                    "rush_attempts": item.get("rushAttempts"),
                    "ryoe": item.get("rushYardsOverExpected"),
                    "ryoe_per_att": item.get("rushYardsOverExpectedPerAtt"),
                    "efficiency": item.get("efficiency"),
                    "pct_8_box": item.get("percentAttemptsGteEightDefenders"),
                }
        counts[kind] = matched_n

    return {
        "schema": "gse_live_ngs_matchup_profiles_v1",
        "season": int(season),
        "matched_counts": counts,
        "players_by_lower_name": profiles_by_name,
    }
