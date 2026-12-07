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
import json
import os
import re
import unicodedata
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import duckdb
import httpx

from intelligence.props.gse_prop_composite_and_edge_engine import (
    detect_consensus_line_outliers,
    shin_devig_pair,
)

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

PINNACLE_ARCADIA_BASE = "https://guest.api.arcadia.pinnacle.com/0.1"
PINNACLE_NFL_LEAGUE_ID = 889
PINNACLE_PUBLIC_GUEST_KEY = os.environ.get(
    "PINNACLE_GUEST_KEY", "CmX2KcMrXuFmNg6YFbmTxE0y9CIrOi0R"
)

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


def _pinnacle_headers() -> dict[str, str]:
    return {**BROWSER_HEADERS, "X-API-Key": PINNACLE_PUBLIC_GUEST_KEY}


def _norm_board_text(raw: Any) -> str:
    s = unicodedata.normalize("NFKD", str(raw or "")).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-zA-Z0-9\s+]", " ", s).lower()
    return " ".join(s.split())


_ABBR_ALIASES: dict[str, tuple[str, ...]] = {
    "LA": ("LA", "LAR"),
    "LAR": ("LA", "LAR"),
    "WAS": ("WAS", "WSH"),
    "WSH": ("WAS", "WSH"),
}


def _match_team_abbr_in_text(text: Any, away: str, home: str) -> str | None:
    raw = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    up = re.sub(r"\s+", " ", raw.upper()).strip()
    if not up:
        return None
    aw_u = away.strip().upper()
    hm_u = home.strip().upper()

    def _matches(abbr: str) -> bool:
        keys = _ABBR_ALIASES.get(abbr, (abbr,))
        for k in keys:
            for syn in TEAM_SYNONYMS.get(k, ()):
                if syn in up:
                    return True
            if re.search(rf"\b{re.escape(k)}\b", up):
                return True
        return False

    aw_hit = _matches(aw_u)
    hm_hit = _matches(hm_u)
    if aw_hit and not hm_hit:
        return aw_u
    if hm_hit and not aw_hit:
        return hm_u
    return None


_PINNACLE_PROP_STAT_RULES: tuple[tuple[tuple[str, ...], str, str, str, str], ...] = (
    (
        ("passing + rushing yards", "pass + rush yards", "passing and rushing yards"),
        "pass_rush_yds",
        "Passing + Rushing Yards O/U",
        "Passing + Rushing Yards",
        "QB Props",
    ),
    (
        ("rushing + receiving yards", "rush + rec yards", "rushing and receiving yards"),
        "rush_rec_yds",
        "Rushing + Receiving Yards O/U",
        "Rush + Rec Yards",
        "Skill Props",
    ),
    (
        ("passing yards", "pass yards", "pass yds"),
        "pass_yds",
        "Passing Yards O/U",
        "Passing Yards",
        "QB Props",
    ),
    (
        ("passing touchdowns", "passing tds", "pass tds"),
        "pass_tds",
        "Passing Touchdowns O/U",
        "Passing TDs",
        "QB Props",
    ),
    (
        ("passing attempts", "pass attempts", "pass att"),
        "pass_att",
        "Passing Attempts O/U",
        "Pass Attempts",
        "QB Props",
    ),
    (
        ("passing completions", "pass completions"),
        "pass_comp",
        "Passing Completions O/U",
        "Pass Completions",
        "QB Props",
    ),
    (
        ("interceptions thrown", "interceptions"),
        "ints",
        "Interceptions Thrown O/U",
        "Interceptions",
        "QB Props",
    ),
    (
        ("rushing yards", "rush yards", "rush yds"),
        "rush_yds",
        "Rushing Yards O/U",
        "Rushing Yards",
        "RB Props",
    ),
    (
        ("rushing attempts", "rush attempts", "carries"),
        "rush_att",
        "Rushing Attempts O/U",
        "Rushing Attempts",
        "RB Props",
    ),
    (
        ("receiving yards", "rec yards", "rec yds"),
        "rec_yds",
        "Receiving Yards O/U",
        "Receiving Yards",
        "WR Props",
    ),
    (
        ("receptions",),
        "receptions",
        "Receptions O/U",
        "Receptions",
        "WR Props",
    ),
    (
        ("field goals made", "fg made"),
        "fgm",
        "Field Goals Made O/U",
        "Field Goals Made",
        "Kicking",
    ),
    (
        ("kicking points",),
        "kicking_pts",
        "Kicking Points O/U",
        "Kicking Points",
        "Kicking",
    ),
    (
        ("extra points made",),
        "pat",
        "Extra Points Made O/U",
        "Extra Points Made",
        "Kicking",
    ),
)


def _parse_pinnacle_prop_descriptor(
    description: str, *, fallback_player: str = ""
) -> tuple[str, str, str, str, str] | None:
    """Return `(player_name, stat_key, dk_suffix, stat_family, cat_name)` if matched."""
    raw = unicodedata.normalize("NFKD", str(description or "")).encode("ascii", "ignore").decode("ascii")
    raw_clean = " ".join(raw.split()).strip()
    low = raw_clean.lower()
    for phrases, stat_key, dk_suffix, stat_family, cat_name in _PINNACLE_PROP_STAT_RULES:
        for phrase in phrases:
            idx = low.find(phrase)
            if idx == -1:
                continue
            prefix = raw_clean[:idx].strip(" :-")
            prefix = re.sub(r"(?i)\s+total$", "", prefix).strip()
            player_name = prefix or fallback_player.strip()
            if not player_name:
                return None
            return player_name, stat_key, dk_suffix, stat_family, cat_name
    return None


def _price_side_token(price_row: Mapping[str, Any], part_by_id: Mapping[Any, str]) -> str:
    desig = str(price_row.get("designation") or "").strip().lower()
    if desig:
        return desig
    pid = price_row.get("participantId")
    if pid is not None and pid in part_by_id:
        return str(part_by_id[pid]).strip().lower()
    return ""


def _build_pin_team_total_market_name(team_abbr: str, period: int) -> str:
    if period == 1:
        return f"{team_abbr}: Team Total Points - 1st Half"
    return f"{team_abbr}: Team Total Points"


def fetch_pinnacle_arcadia_nfl_benchmark(
    away: str,
    home: str,
    *,
    timeout: float = 12.0,
    league_id: int = PINNACLE_NFL_LEAGUE_ID,
    include_related: bool = True,
    matchups: Sequence[dict[str, Any]] | None = None,
    straight_markets: Sequence[dict[str, Any]] | None = None,
    related_markets: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Fetch Pinnacle Arcadia public guest benchmark (period=0, period=1, related props)."""
    aw_u = away.strip().upper()
    hm_u = home.strip().upper()
    headers = _pinnacle_headers()

    raw_matchups = (
        list(matchups)
        if matchups is not None
        else _http_get_json(
            f"{PINNACLE_ARCADIA_BASE}/leagues/{int(league_id)}/matchups",
            headers=headers,
            timeout=timeout,
        )
    )
    if isinstance(raw_matchups, Mapping):
        raw_matchups = list(raw_matchups.get("matchups") or raw_matchups.get("items") or [])

    parent_matchup: dict[str, Any] | None = None
    away_name = aw_u
    home_name = hm_u
    for mu in raw_matchups:
        if not isinstance(mu, Mapping):
            continue
        if str(mu.get("type") or "matchup").lower() not in ("matchup", "game", ""):
            continue
        parts = mu.get("participants") or []
        aw_p = next((p for p in parts if str(p.get("alignment") or "").lower() == "away"), None)
        hm_p = next((p for p in parts if str(p.get("alignment") or "").lower() == "home"), None)
        if not aw_p or not hm_p:
            continue
        if (
            _match_team_abbr_in_text(aw_p.get("name"), aw_u, hm_u) == aw_u
            and _match_team_abbr_in_text(hm_p.get("name"), aw_u, hm_u) == hm_u
        ):
            parent_matchup = dict(mu)
            away_name = str(aw_p.get("name") or aw_u).strip()
            home_name = str(hm_p.get("name") or hm_u).strip()
            break

    if parent_matchup is None:
        raise RuntimeError(f"Pinnacle Arcadia matchup not found for {aw_u} @ {hm_u}")

    parent_id = int(parent_matchup["id"])
    specials_by_id: dict[int, dict[str, Any]] = {}
    for mu in raw_matchups:
        if not isinstance(mu, Mapping):
            continue
        if str(mu.get("type") or "").lower() != "special":
            continue
        pid_raw = mu.get("parentId")
        if pid_raw is None or int(pid_raw) != parent_id:
            continue
        specials_by_id[int(mu["id"])] = dict(mu)

    raw_straight = (
        list(straight_markets)
        if straight_markets is not None
        else _http_get_json(
            f"{PINNACLE_ARCADIA_BASE}/leagues/{int(league_id)}/markets/straight",
            headers=headers,
            timeout=timeout,
        )
    )
    if isinstance(raw_straight, Mapping):
        raw_straight = list(raw_straight.get("markets") or raw_straight.get("items") or [])

    raw_related: list[dict[str, Any]] = []
    if related_markets is not None:
        raw_related = list(related_markets)
    elif include_related:
        try:
            rel_resp = _http_get_json(
                f"{PINNACLE_ARCADIA_BASE}/matchups/{parent_id}/markets/related/straight",
                headers=headers,
                timeout=timeout,
            )
            if isinstance(rel_resp, Mapping):
                raw_related = list(rel_resp.get("markets") or rel_resp.get("items") or [])
            elif isinstance(rel_resp, list):
                raw_related = list(rel_resp)
        except (httpx.HTTPError, RuntimeError, OSError, ValueError):
            raw_related = []

    periods: dict[str, dict[str, Any]] = {"full_game": {}, "1H": {}}
    two_sided_markets: list[dict[str, Any]] = []
    player_props: list[dict[str, Any]] = []

    for mkt in raw_straight:
        if not isinstance(mkt, Mapping):
            continue
        if int(mkt.get("matchupId") or -1) != parent_id:
            continue
        if bool(mkt.get("isAlternate")):
            continue
        status_l = str(mkt.get("status") or "open").strip().lower()
        if status_l and status_l not in ("open", "live", "active"):
            continue
        period = int(mkt.get("period") if mkt.get("period") is not None else -1)
        if period not in (0, 1):
            continue
        p_bucket = "full_game" if period == 0 else "1H"
        cat_name = "Game Lines" if period == 0 else "1st Half"
        mtype = str(mkt.get("type") or "").strip().lower()

        by_side: dict[str, Mapping[str, Any]] = {}
        for pr in mkt.get("prices") or []:
            tok = _price_side_token(pr, {})
            if tok:
                by_side[tok] = pr

        if mtype == "spread" and "away" in by_side and "home" in by_side:
            aw_pr, hm_pr = by_side["away"], by_side["home"]
            aw_o = _parse_dk_american(aw_pr.get("price"))
            hm_o = _parse_dk_american(hm_pr.get("price"))
            aw_pts = aw_pr.get("points")
            hm_pts = hm_pr.get("points")
            if aw_o is None or hm_o is None or aw_pts is None or hm_pts is None:
                continue
            fair_aw, fair_hm = shin_devig_pair(aw_o, hm_o)
            aw_f, hm_f = float(aw_pts), float(hm_pts)
            periods[p_bucket]["spread"] = {
                "away_line": aw_f,
                "home_line": hm_f,
                "away_odds": int(aw_o),
                "home_odds": int(hm_o),
                "fair_away_prob": round(float(fair_aw), 4),
                "fair_home_prob": round(float(fair_hm), 4),
                "two_sided": True,
            }
            two_sided_markets.append(
                {
                    "category_name": cat_name,
                    "market_id": f"pin_{mkt.get('id', '')}",
                    "market_name": "Spread" if period == 0 else "Spread 1st Half",
                    "player_name": "",
                    "line": aw_f,
                    "side_a_label": away_name,
                    "side_a_odds": int(aw_o),
                    "side_a_points": aw_f,
                    "side_b_label": home_name,
                    "side_b_odds": int(hm_o),
                    "side_b_points": hm_f,
                    "pinnacle_side_a_points": aw_f,
                    "pinnacle_side_b_points": hm_f,
                    "pinnacle_line": aw_f,
                    "pinnacle_source": "pinnacle_arcadia_889",
                    "two_sided": True,
                    "source": "pinnacle_arcadia_889",
                }
            )
        elif mtype == "total" and "over" in by_side and "under" in by_side:
            ov_pr, un_pr = by_side["over"], by_side["under"]
            ov_o = _parse_dk_american(ov_pr.get("price"))
            un_o = _parse_dk_american(un_pr.get("price"))
            pts_raw = ov_pr.get("points") if ov_pr.get("points") is not None else un_pr.get("points")
            if ov_o is None or un_o is None or pts_raw is None:
                continue
            fair_ov, fair_un = shin_devig_pair(ov_o, un_o)
            line_f = float(pts_raw)
            periods[p_bucket]["total"] = {
                "line": line_f,
                "over_odds": int(ov_o),
                "under_odds": int(un_o),
                "fair_over_prob": round(float(fair_ov), 4),
                "fair_under_prob": round(float(fair_un), 4),
                "two_sided": True,
            }
            two_sided_markets.append(
                {
                    "category_name": cat_name,
                    "market_id": f"pin_{mkt.get('id', '')}",
                    "market_name": "Total" if period == 0 else "Total 1st Half",
                    "player_name": "",
                    "line": line_f,
                    "side_a_label": "Over",
                    "side_a_odds": int(ov_o),
                    "side_a_points": line_f,
                    "side_b_label": "Under",
                    "side_b_odds": int(un_o),
                    "side_b_points": line_f,
                    "pinnacle_line": line_f,
                    "pinnacle_over_odds": int(ov_o),
                    "pinnacle_under_odds": int(un_o),
                    "pinnacle_fair_over_prob": round(float(fair_ov), 4),
                    "pinnacle_fair_under_prob": round(float(fair_un), 4),
                    "pinnacle_source": "pinnacle_arcadia_889",
                    "two_sided": True,
                    "source": "pinnacle_arcadia_889",
                }
            )
        elif mtype == "moneyline" and "away" in by_side and "home" in by_side:
            aw_o = _parse_dk_american(by_side["away"].get("price"))
            hm_o = _parse_dk_american(by_side["home"].get("price"))
            if aw_o is None or hm_o is None:
                continue
            fair_aw, fair_hm = shin_devig_pair(aw_o, hm_o)
            periods[p_bucket]["moneyline"] = {
                "away_odds": int(aw_o),
                "home_odds": int(hm_o),
                "fair_away_prob": round(float(fair_aw), 4),
                "fair_home_prob": round(float(fair_hm), 4),
                "two_sided": True,
            }
            two_sided_markets.append(
                {
                    "category_name": cat_name,
                    "market_id": f"pin_{mkt.get('id', '')}",
                    "market_name": "Moneyline" if period == 0 else "Moneyline 1st Half",
                    "player_name": "",
                    "line": None,
                    "side_a_label": away_name,
                    "side_a_odds": int(aw_o),
                    "side_a_points": None,
                    "side_b_label": home_name,
                    "side_b_odds": int(hm_o),
                    "side_b_points": None,
                    "pinnacle_side_a_odds": int(aw_o),
                    "pinnacle_side_b_odds": int(hm_o),
                    "pinnacle_source": "pinnacle_arcadia_889",
                    "two_sided": True,
                    "source": "pinnacle_arcadia_889",
                }
            )
        elif mtype == "team_total" and "over" in by_side and "under" in by_side:
            side_tok = str(mkt.get("side") or "").strip().lower()
            if side_tok not in ("away", "home"):
                continue
            ov_pr, un_pr = by_side["over"], by_side["under"]
            ov_o = _parse_dk_american(ov_pr.get("price"))
            un_o = _parse_dk_american(un_pr.get("price"))
            pts_raw = ov_pr.get("points") if ov_pr.get("points") is not None else un_pr.get("points")
            if ov_o is None or un_o is None or pts_raw is None:
                continue
            fair_ov, fair_un = shin_devig_pair(ov_o, un_o)
            line_f = float(pts_raw)
            tt_key = f"team_total_{side_tok}"
            team_abbr = aw_u if side_tok == "away" else hm_u
            periods[p_bucket][tt_key] = {
                "line": line_f,
                "over_odds": int(ov_o),
                "under_odds": int(un_o),
                "fair_over_prob": round(float(fair_ov), 4),
                "fair_under_prob": round(float(fair_un), 4),
                "two_sided": True,
            }
            two_sided_markets.append(
                {
                    "category_name": "Team Totals" if period == 0 else "1st Half",
                    "market_id": f"pin_{mkt.get('id', '')}",
                    "market_name": _build_pin_team_total_market_name(team_abbr, period),
                    "player_name": "",
                    "line": line_f,
                    "side_a_label": "Over",
                    "side_a_odds": int(ov_o),
                    "side_a_points": line_f,
                    "side_b_label": "Under",
                    "side_b_odds": int(un_o),
                    "side_b_points": line_f,
                    "pinnacle_line": line_f,
                    "pinnacle_over_odds": int(ov_o),
                    "pinnacle_under_odds": int(un_o),
                    "pinnacle_source": "pinnacle_arcadia_889",
                    "two_sided": True,
                    "source": "pinnacle_arcadia_889",
                }
            )

    seen_prop_keys: set[tuple[str, str, int, float]] = set()
    for mkt in list(raw_related) + list(raw_straight):
        if not isinstance(mkt, Mapping):
            continue
        mid = int(mkt.get("matchupId") or -1)
        if mid not in specials_by_id:
            continue
        if bool(mkt.get("isAlternate")):
            continue
        status_l = str(mkt.get("status") or "open").strip().lower()
        if status_l and status_l not in ("open", "live", "active"):
            continue
        period = int(mkt.get("period") if mkt.get("period") is not None else 0)
        if period != 0:
            continue
        spec = specials_by_id[mid]
        spec_meta = spec.get("special") or {}
        cat_s = str(spec_meta.get("category") or "").lower()
        desc_s = str(spec_meta.get("description") or "").strip()
        if "player" not in cat_s and not desc_s:
            continue
        parsed_prop = _parse_pinnacle_prop_descriptor(desc_s)
        if parsed_prop is None:
            continue
        player_name, stat_key, dk_suffix, stat_family, prop_cat = parsed_prop

        part_by_id = {
            p.get("id"): str(p.get("name") or "")
            for p in (spec.get("participants") or [])
            if p.get("id") is not None
        }
        by_side: dict[str, Mapping[str, Any]] = {}
        for pr in mkt.get("prices") or []:
            tok = _price_side_token(pr, part_by_id)
            if tok in ("over", "under"):
                by_side[tok] = pr
        if "over" not in by_side or "under" not in by_side:
            continue
        ov_pr, un_pr = by_side["over"], by_side["under"]
        ov_o = _parse_dk_american(ov_pr.get("price"))
        un_o = _parse_dk_american(un_pr.get("price"))
        pts_raw = ov_pr.get("points") if ov_pr.get("points") is not None else un_pr.get("points")
        if ov_o is None or un_o is None or pts_raw is None:
            continue
        line_f = float(pts_raw)
        dedupe_k = (_norm_board_text(player_name), stat_key, period, line_f)
        if dedupe_k in seen_prop_keys:
            continue
        seen_prop_keys.add(dedupe_k)

        fair_ov, fair_un = shin_devig_pair(ov_o, un_o)
        player_props.append(
            {
                "player": player_name,
                "player_name": player_name,
                "player_norm": _norm_board_text(player_name),
                "stat_key": stat_key,
                "stat_raw": desc_s,
                "stat_label": stat_family,
                "dk_market_suffix": dk_suffix,
                "dk_market_name": f"{player_name} {dk_suffix}",
                "period": period,
                "line": line_f,
                "over_odds": int(ov_o),
                "under_odds": int(un_o),
                "fair_over_prob": round(float(fair_ov), 4),
                "fair_under_prob": round(float(fair_un), 4),
                "two_sided": True,
                "source": "pinnacle_arcadia_889",
            }
        )
        two_sided_markets.append(
            {
                "category_name": prop_cat,
                "market_id": f"pin_{mkt.get('id', '')}",
                "market_name": f"{player_name} {dk_suffix}",
                "player_name": player_name,
                "line": line_f,
                "side_a_label": "Over",
                "side_a_odds": int(ov_o),
                "side_a_points": line_f,
                "side_b_label": "Under",
                "side_b_odds": int(un_o),
                "side_b_points": line_f,
                "pinnacle_line": line_f,
                "pinnacle_over_odds": int(ov_o),
                "pinnacle_under_odds": int(un_o),
                "pinnacle_fair_over_prob": round(float(fair_ov), 4),
                "pinnacle_fair_under_prob": round(float(fair_un), 4),
                "pinnacle_source": "pinnacle_arcadia_889",
                "two_sided": True,
                "source": "pinnacle_arcadia_889",
            }
        )

    return {
        "schema": "gse_pinnacle_arcadia_benchmark_v1",
        "source": "pinnacle_arcadia_889",
        "used_in_simulation_features": False,
        "away": aw_u,
        "home": hm_u,
        "matchup": f"{aw_u} @ {hm_u}",
        "pinnacle_matchup_id": parent_id,
        "periods": periods,
        "player_props": player_props,
        "two_sided_markets": two_sided_markets,
        "two_sided_count": len(two_sided_markets),
    }


def enrich_board_with_pinnacle_arcadia(
    board: dict[str, Any],
    pinnacle_benchmark: dict[str, Any] | None = None,
    *,
    away: str | None = None,
    home: str | None = None,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Attach Pinnacle Arcadia sharp lines/fair odds to a 360 board (Stage-5 benchmark only)."""
    out = dict(board)
    raw_mkts = [dict(m) for m in (board.get("two_sided_markets") or [])]
    aw_u = (away or out.get("away") or "").strip().upper()
    hm_u = (home or out.get("home") or "").strip().upper()

    bench = pinnacle_benchmark
    pin_error = ""
    if bench is None and aw_u and hm_u:
        try:
            bench = fetch_pinnacle_arcadia_nfl_benchmark(aw_u, hm_u, timeout=timeout)
        except (httpx.HTTPError, RuntimeError, OSError, ValueError) as exc:
            pin_error = str(exc)
            bench = None

    if not bench:
        out["two_sided_markets"] = raw_mkts
        out["used_in_simulation_features"] = False
        out["pinnacle_enriched"] = False
        out["pinnacle_matched_count"] = 0
        out["pinnacle_period0_matched"] = 0
        out["pinnacle_period1_matched"] = 0
        out["pinnacle_props_matched"] = 0
        if pin_error:
            out["pinnacle_error"] = pin_error
        return out

    if not aw_u:
        aw_u = str(bench.get("away") or "").strip().upper()
    if not hm_u:
        hm_u = str(bench.get("home") or "").strip().upper()

    periods = bench.get("periods") or {}
    fg = periods.get("full_game") or {}
    h1 = periods.get("1H") or {}
    props_by_key: dict[tuple[str, str, int], dict[str, Any]] = {}
    for prop in bench.get("player_props") or []:
        pnorm = str(prop.get("player_norm") or _norm_board_text(prop.get("player_name") or prop.get("player")))
        skey = str(prop.get("stat_key") or "")
        per = int(prop.get("period") or 0)
        if pnorm and skey and (pnorm, skey, per) not in props_by_key:
            props_by_key[(pnorm, skey, per)] = dict(prop)

    matched_total = 0
    matched_p0 = 0
    matched_p1 = 0
    matched_props = 0

    for mkt in raw_mkts:
        mname = str(mkt.get("market_name") or "").strip()
        mlow = mname.lower()
        lbl_a = str(mkt.get("side_a_label") or "").strip()
        lbl_b = str(mkt.get("side_b_label") or "").strip()

        if mname in ("Spread", "Spread 1st Half"):
            per_bucket = fg if mname == "Spread" else h1
            sp = per_bucket.get("spread")
            if sp:
                tm_a = _match_team_abbr_in_text(lbl_a, aw_u, hm_u)
                tm_b = _match_team_abbr_in_text(lbl_b, aw_u, hm_u)
                if tm_a == hm_u or tm_b == aw_u:
                    pin_a_pts, pin_b_pts = sp["home_line"], sp["away_line"]
                    pin_a_o, pin_b_o = sp["home_odds"], sp["away_odds"]
                    pin_a_f, pin_b_f = sp["fair_home_prob"], sp["fair_away_prob"]
                else:
                    pin_a_pts, pin_b_pts = sp["away_line"], sp["home_line"]
                    pin_a_o, pin_b_o = sp["away_odds"], sp["home_odds"]
                    pin_a_f, pin_b_f = sp["fair_away_prob"], sp["fair_home_prob"]
                mkt["pinnacle_side_a_points"] = float(pin_a_pts)
                mkt["pinnacle_side_b_points"] = float(pin_b_pts)
                mkt["pinnacle_side_a_odds"] = int(pin_a_o)
                mkt["pinnacle_side_b_odds"] = int(pin_b_o)
                mkt["pinnacle_side_a_fair_prob"] = float(pin_a_f)
                mkt["pinnacle_side_b_fair_prob"] = float(pin_b_f)
                mkt["pinnacle_line"] = float(pin_a_pts)
                mkt["pinnacle_source"] = "pinnacle_arcadia_889"
                matched_total += 1
                if mname == "Spread":
                    matched_p0 += 1
                else:
                    matched_p1 += 1
                continue

        if mname in ("Total", "Total 1st Half"):
            per_bucket = fg if mname == "Total" else h1
            tot = per_bucket.get("total")
            if tot:
                mkt["pinnacle_line"] = float(tot["line"])
                mkt["pinnacle_over_odds"] = int(tot["over_odds"])
                mkt["pinnacle_under_odds"] = int(tot["under_odds"])
                mkt["pinnacle_fair_over_prob"] = float(tot["fair_over_prob"])
                mkt["pinnacle_fair_under_prob"] = float(tot["fair_under_prob"])
                mkt["pinnacle_source"] = "pinnacle_arcadia_889"
                matched_total += 1
                if mname == "Total":
                    matched_p0 += 1
                else:
                    matched_p1 += 1
                continue

        if mname in ("Moneyline", "Moneyline 1st Half"):
            per_bucket = fg if mname == "Moneyline" else h1
            ml = per_bucket.get("moneyline")
            if ml:
                tm_a = _match_team_abbr_in_text(lbl_a, aw_u, hm_u)
                tm_b = _match_team_abbr_in_text(lbl_b, aw_u, hm_u)
                if tm_a == hm_u or tm_b == aw_u:
                    pin_a_o, pin_b_o = ml["home_odds"], ml["away_odds"]
                    pin_a_f, pin_b_f = ml["fair_home_prob"], ml["fair_away_prob"]
                else:
                    pin_a_o, pin_b_o = ml["away_odds"], ml["home_odds"]
                    pin_a_f, pin_b_f = ml["fair_away_prob"], ml["fair_home_prob"]
                mkt["pinnacle_side_a_odds"] = int(pin_a_o)
                mkt["pinnacle_side_b_odds"] = int(pin_b_o)
                mkt["pinnacle_side_a_fair_prob"] = float(pin_a_f)
                mkt["pinnacle_side_b_fair_prob"] = float(pin_b_f)
                mkt["pinnacle_source"] = "pinnacle_arcadia_889"
                matched_total += 1
                if mname == "Moneyline":
                    matched_p0 += 1
                else:
                    matched_p1 += 1
                continue

        if ": team total points" in mlow:
            is_1h_tt = "1st half" in mlow
            is_1q_tt = "1st quarter" in mlow
            if not is_1q_tt:
                per_bucket = h1 if is_1h_tt else fg
                tm_tt = _match_team_abbr_in_text(mname, aw_u, hm_u)
                tt_key = "team_total_away" if tm_tt == aw_u else ("team_total_home" if tm_tt == hm_u else "")
                tt = per_bucket.get(tt_key) if tt_key else None
                if tt:
                    mkt["pinnacle_line"] = float(tt["line"])
                    mkt["pinnacle_over_odds"] = int(tt["over_odds"])
                    mkt["pinnacle_under_odds"] = int(tt["under_odds"])
                    mkt["pinnacle_fair_over_prob"] = float(tt["fair_over_prob"])
                    mkt["pinnacle_fair_under_prob"] = float(tt["fair_under_prob"])
                    mkt["pinnacle_source"] = "pinnacle_arcadia_889"
                    matched_total += 1
                    if is_1h_tt:
                        matched_p1 += 1
                    else:
                        matched_p0 += 1
                    continue

        pname = str(mkt.get("player_name") or "").strip()
        if pname:
            parsed = _parse_pinnacle_prop_descriptor(mname, fallback_player=pname)
            if parsed is not None:
                _, skey, _, _, _ = parsed
                prop = props_by_key.get((_norm_board_text(pname), skey, 0))
                if prop:
                    mkt["pinnacle_line"] = float(prop["line"])
                    mkt["pinnacle_over_odds"] = int(prop["over_odds"])
                    mkt["pinnacle_under_odds"] = int(prop["under_odds"])
                    mkt["pinnacle_fair_over_prob"] = float(prop["fair_over_prob"])
                    mkt["pinnacle_fair_under_prob"] = float(prop["fair_under_prob"])
                    mkt["pinnacle_source"] = "pinnacle_arcadia_889"
                    matched_total += 1
                    matched_props += 1

    out["two_sided_markets"] = raw_mkts
    out["used_in_simulation_features"] = False
    out["pinnacle_enriched"] = matched_total > 0
    out["pinnacle_matched_count"] = matched_total
    out["pinnacle_period0_matched"] = matched_p0
    out["pinnacle_period1_matched"] = matched_p1
    out["pinnacle_props_matched"] = matched_props
    out["pinnacle_source"] = str(bench.get("source") or "pinnacle_arcadia_889")
    return out


def _find_cached_360_board_path(
    away: str,
    home: str,
    *,
    cache_dir: Path | str | None = None,
    cache_path: Path | str | None = None,
    week: int = 13,
    season: int = 2026,
) -> Path | None:
    if cache_path is not None:
        cp = Path(cache_path)
        return cp if cp.is_file() else None
    if cache_dir is None:
        return None
    root = Path(cache_dir)
    if not root.is_dir():
        return None
    aw_l, hm_l = away.strip().lower(), home.strip().lower()
    candidates = [
        root / f"dk_nash_360_{aw_l}_{hm_l}.json",
        root / f"dk_nash_360_{aw_l}_{hm_l}_w{int(week)}.json",
        root / f"dk_nash_360_{int(season)}_w{int(week)}_{aw_l}_{hm_l}.json",
        root / f"dk_360_{aw_l}_{hm_l}.json",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    glob_hits = sorted(
        (
            p
            for p in root.glob("*.json")
            if aw_l in p.name.lower() and hm_l in p.name.lower()
        ),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return glob_hits[0] if glob_hits else None


def _extract_espn_two_sided_fallback_markets(
    scoreboard: Mapping[str, Any],
    away: str,
    home: str,
    *,
    existing_market_names: set[str],
) -> list[dict[str, Any]]:
    """Build strictly two-sided full-game fallback lines from ESPN scoreboard odds."""
    aw_u = away.strip().upper()
    hm_u = home.strip().upper()
    aw_set = set(_ABBR_ALIASES.get(aw_u, (aw_u,)))
    hm_set = set(_ABBR_ALIASES.get(hm_u, (hm_u,)))

    target_comp: Mapping[str, Any] | None = None
    for ev in scoreboard.get("events") or []:
        for comp in ev.get("competitions") or []:
            comps = comp.get("competitors") or []
            aw_c = next((c for c in comps if str(c.get("homeAway") or "").lower() == "away"), None)
            hm_c = next((c for c in comps if str(c.get("homeAway") or "").lower() == "home"), None)
            if not aw_c or not hm_c:
                continue
            ca = str((aw_c.get("team") or {}).get("abbreviation") or "").strip().upper()
            ch = str((hm_c.get("team") or {}).get("abbreviation") or "").strip().upper()
            if ca in aw_set and ch in hm_set:
                target_comp = comp
                break
        if target_comp is not None:
            break
    if target_comp is None:
        return []

    out: list[dict[str, Any]] = []
    odds_list = target_comp.get("odds") or []
    if not odds_list:
        return out
    o0 = odds_list[0] or {}

    if "Spread" not in existing_market_names:
        ps = o0.get("pointSpread") or {}
        aw_c = (ps.get("away") or {}).get("close") or {}
        hm_c = (ps.get("home") or {}).get("close") or {}
        aw_o = _parse_dk_american(aw_c.get("odds"))
        hm_o = _parse_dk_american(hm_c.get("odds"))
        try:
            aw_pts = float(str(aw_c.get("line") or "").replace("+", ""))
            hm_pts = float(str(hm_c.get("line") or "").replace("+", ""))
        except ValueError:
            aw_pts, hm_pts = None, None
        if aw_o is not None and hm_o is not None and aw_pts is not None and hm_pts is not None:
            out.append(
                {
                    "category_name": "Game Lines",
                    "market_id": "espn_spread",
                    "market_name": "Spread",
                    "player_name": "",
                    "line": aw_pts,
                    "side_a_label": aw_u,
                    "side_a_odds": int(aw_o),
                    "side_a_points": aw_pts,
                    "side_b_label": hm_u,
                    "side_b_odds": int(hm_o),
                    "side_b_points": hm_pts,
                    "two_sided": True,
                    "source": "espn_scoreboard_odds",
                }
            )

    if "Total" not in existing_market_names:
        tot = o0.get("total") or {}
        ov_c = (tot.get("over") or {}).get("close") or {}
        un_c = (tot.get("under") or {}).get("close") or {}
        ov_o = _parse_dk_american(ov_c.get("odds"))
        un_o = _parse_dk_american(un_c.get("odds"))
        try:
            line_s = re.sub(r"^[ouOU]\s*", "", str(ov_c.get("line") or un_c.get("line") or "").strip())
            tot_pts = float(line_s)
        except ValueError:
            tot_pts = None
        if ov_o is not None and un_o is not None and tot_pts is not None:
            out.append(
                {
                    "category_name": "Game Lines",
                    "market_id": "espn_total",
                    "market_name": "Total",
                    "player_name": "",
                    "line": tot_pts,
                    "side_a_label": "Over",
                    "side_a_odds": int(ov_o),
                    "side_a_points": tot_pts,
                    "side_b_label": "Under",
                    "side_b_odds": int(un_o),
                    "side_b_points": tot_pts,
                    "two_sided": True,
                    "source": "espn_scoreboard_odds",
                }
            )

    if "Moneyline" not in existing_market_names:
        ml = o0.get("moneyline") or {}
        aw_c = (ml.get("away") or {}).get("close") or {}
        hm_c = (ml.get("home") or {}).get("close") or {}
        aw_o = _parse_dk_american(aw_c.get("odds"))
        hm_o = _parse_dk_american(hm_c.get("odds"))
        if aw_o is not None and hm_o is not None:
            out.append(
                {
                    "category_name": "Game Lines",
                    "market_id": "espn_moneyline",
                    "market_name": "Moneyline",
                    "player_name": "",
                    "line": None,
                    "side_a_label": aw_u,
                    "side_a_odds": int(aw_o),
                    "side_a_points": None,
                    "side_b_label": hm_u,
                    "side_b_odds": int(hm_o),
                    "side_b_points": None,
                    "two_sided": True,
                    "source": "espn_scoreboard_odds",
                }
            )

    return out


def fetch_resilient_360_board(
    away: str,
    home: str,
    *,
    dk_event_id: str | None = None,
    league_data: dict[str, Any] | None = None,
    cache_dir: Path | str | None = None,
    cache_path: Path | str | None = None,
    week: int = 13,
    season: int = 2026,
    timeout: float = 12.0,
    pinnacle_benchmark: dict[str, Any] | None = None,
    espn_scoreboard: dict[str, Any] | None = None,
    allow_live_pinnacle: bool = True,
    allow_live_espn: bool = True,
) -> dict[str, Any]:
    """Fetch 360 two-sided market board: DK live -> local cache -> Pinnacle+ESPN fallback."""
    aw_u = away.strip().upper()
    hm_u = home.strip().upper()
    dk_http_status: int | None = None
    dk_err = ""

    try:
        eid = dk_event_id
        if not eid and league_data is not None:
            eid, _ = _resolve_dk_event_id(aw_u, hm_u, timeout=timeout, league_data=league_data)
        board = fetch_draftkings_nash_360_board(aw_u, hm_u, dk_event_id=eid, timeout=timeout)
        board["away"] = aw_u
        board["home"] = hm_u
        board["board_source"] = "draftkings_nash_live"
        board["fallback_used"] = False
        board["dk_http_status"] = 200
        board["synthetic_halves_used"] = False
        board["waf_bypass_attempted"] = False
        if pinnacle_benchmark is not None or allow_live_pinnacle:
            board = enrich_board_with_pinnacle_arcadia(
                board, pinnacle_benchmark, away=aw_u, home=hm_u, timeout=timeout
            )
        return board
    except httpx.HTTPStatusError as exc:
        dk_http_status = int(exc.response.status_code) if exc.response is not None else None
        dk_err = str(exc)
    except (httpx.HTTPError, RuntimeError, OSError, ValueError) as exc:
        dk_err = str(exc)

    hit_cache = _find_cached_360_board_path(
        aw_u,
        hm_u,
        cache_dir=cache_dir,
        cache_path=cache_path,
        week=week,
        season=season,
    )
    if hit_cache is not None:
        try:
            loaded = json.loads(hit_cache.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and (loaded.get("two_sided_markets") or []):
                loaded["away"] = str(loaded.get("away") or aw_u).upper()
                loaded["home"] = str(loaded.get("home") or hm_u).upper()
                loaded["two_sided_count"] = len(loaded.get("two_sided_markets") or [])
                loaded["board_source"] = "local_cache"
                loaded["fallback_used"] = True
                loaded["dk_http_status"] = dk_http_status
                loaded["dk_error"] = dk_err
                loaded["cache_path"] = str(hit_cache)
                loaded["synthetic_halves_used"] = False
                loaded["waf_bypass_attempted"] = False
                if pinnacle_benchmark is not None or allow_live_pinnacle:
                    loaded = enrich_board_with_pinnacle_arcadia(
                        loaded, pinnacle_benchmark, away=aw_u, home=hm_u, timeout=timeout
                    )
                return loaded
        except (OSError, ValueError):
            pass

    bench = pinnacle_benchmark
    if bench is None and allow_live_pinnacle:
        try:
            bench = fetch_pinnacle_arcadia_nfl_benchmark(aw_u, hm_u, timeout=timeout)
        except (httpx.HTTPError, RuntimeError, OSError, ValueError):
            bench = None

    fallback_markets: list[dict[str, Any]] = [
        dict(m) for m in ((bench or {}).get("two_sided_markets") or []) if m.get("two_sided")
    ]
    existing_names = {str(m.get("market_name") or "").strip() for m in fallback_markets}

    sb_data = espn_scoreboard
    if sb_data is None and allow_live_espn:
        try:
            sb_data = _http_get_json(
                f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?week={int(week)}&seasontype=2&dates={int(season)}",
                timeout=timeout,
            )
        except (httpx.HTTPError, RuntimeError, OSError, ValueError):
            sb_data = None
    if isinstance(sb_data, Mapping):
        fallback_markets.extend(
            _extract_espn_two_sided_fallback_markets(
                sb_data, aw_u, hm_u, existing_market_names=existing_names
            )
        )

    fb_board: dict[str, Any] = {
        "schema": "gse_dk_nash_360_board_v1",
        "dk_event_id": str(dk_event_id or ""),
        "event_name": f"{aw_u} @ {hm_u}",
        "away": aw_u,
        "home": hm_u,
        "categories_scanned": 0,
        "two_sided_count": len(fallback_markets),
        "two_sided_markets": fallback_markets,
        "one_sided_milestones_logged": 0,
        "board_source": "pinnacle_espn_fallback",
        "fallback_used": True,
        "dk_http_status": dk_http_status,
        "dk_error": dk_err,
        "synthetic_halves_used": False,
        "waf_bypass_attempted": False,
    }
    if bench is not None:
        fb_board = enrich_board_with_pinnacle_arcadia(
            fb_board, bench, away=aw_u, home=hm_u, timeout=timeout
        )
    else:
        fb_board["used_in_simulation_features"] = False
        fb_board["pinnacle_enriched"] = False
        fb_board["pinnacle_matched_count"] = 0
        fb_board["pinnacle_period0_matched"] = 0
        fb_board["pinnacle_period1_matched"] = 0
        fb_board["pinnacle_props_matched"] = 0
    return fb_board

