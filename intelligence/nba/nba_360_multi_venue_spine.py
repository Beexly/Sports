#!/usr/bin/env python3
"""
NBA 360 Multi-Venue Spine (Wave 3 - w3-s01).

Provides clean-room, fail-closed parsers and mathematical consistency gates for:
1. DraftKings NBA League 42648 360 markets (`open_line` / `line_move`, two-sided de-vig).
2. Real DraftKings Classic/Showdown `draftables` salary parser with strict
   `dk_draftables_verified` provenance (True only when real DK draftables are present).
3. ActionNetwork NBA betting splits & Reverse Line Movement (`public_ticket_pct`,
   `public_money_pct`, `rlm_flag`).
4. Unauthenticated Kalshi `KXNBAGAME` / `KXNBASPREAD` / `KXNBATOTAL` orderbook
   ladder parser (`bid`, `ask`, `mid_prob`).
5. CRC Sheaf H^1 cohomological consistency gate (coboundary residual B^T / H^1
   obstruction energy classification: `consistent`, `statistical`, `structural`,
   `self_consistent_wrong_vs_ledger`).
6. V59 exact multinomial Pick'em Flex DP (`PUSH_VOID_DOWNGRADE` on integer NBA lines,
   computing exact 5-flex and 6-flex expected value with push downgrades).

Hard rules:
- Pure 7-bit ASCII ONLY (standard '-' only, no em-dash or non-ASCII bytes).
- Never fabricate odds, lines, or `dk_draftables_verified: True` status.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import unicodedata
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple
import urllib.request

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels import multisport_pickem_dp_nba_nhl_cfb_v59 as v59_pk  # noqa: E402

DK_NBA_LEAGUE_ID: int = 42648
DK_NBA_360_URL: str = (
    f"https://sportsbook-nash.draftkings.com/api/sportscontent/dkusoh/v1/leagues/{DK_NBA_LEAGUE_ID}"
)
DK_DRAFTABLES_URL_TEMPLATE: str = (
    "https://api.draftkings.com/draftgroups/v1/draftgroups/{draft_group_id}/draftables"
)
ACTIONNETWORK_NBA_SCOREBOARD_URL: str = "https://api.actionnetwork.com/web/v2/scoreboard/nba"
KALSHI_API_BASE: str = "https://api.elections.kalshi.com/trade-api/v2"
KALSHI_NBA_SERIES: Tuple[str, ...] = ("KXNBAGAME", "KXNBASPREAD", "KXNBATOTAL")

PUSH_VOID_DOWNGRADE_MODE: str = "PUSH_VOID_DOWNGRADE"

_NBA_TEAM_ALIASES: Dict[str, str] = {
    "GS": "GSW",
    "NO": "NOP",
    "NY": "NYK",
    "SA": "SAS",
    "UTAH": "UTA",
    "WSH": "WAS",
    "PHO": "PHX",
    "BRK": "BKN",
    "BK": "BKN",
    "CHO": "CHA",
}


def _to_ascii(val: Any) -> str:
    norm = unicodedata.normalize("NFKD", str(val or ""))
    return norm.encode("ascii", "ignore").decode("ascii").strip()


def _norm_team(team: Any) -> str:
    t = _to_ascii(team).upper().strip()
    return _NBA_TEAM_ALIASES.get(t, t)


def _norm_player(name: Any) -> str:
    txt = _to_ascii(name).lower()
    cleaned = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in txt)
    tokens = [tok for tok in cleaned.split() if tok not in {"jr", "sr", "ii", "iii", "iv", "v"}]
    return " ".join(tokens)


def _safe_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        f = float(val)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def _parse_american_odds(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if math.isfinite(f) and f != 0.0 else None
    s = _to_ascii(val).replace("EVEN", "+100").replace("EV", "+100").replace(" ", "")
    if not s:
        return None
    try:
        f = float(s)
        return f if math.isfinite(f) and f != 0.0 else None
    except ValueError:
        return None


def american_to_implied_prob(odds: float) -> float:
    if odds == 0.0:
        raise ValueError("American odds cannot be 0")
    if odds < 0.0:
        return abs(odds) / (abs(odds) + 100.0)
    return 100.0 / (odds + 100.0)


def devig_two_sided(odds_a: float, odds_b: float) -> Tuple[float, float, float]:
    """Two-sided multiplicative de-vig returning `(fair_p_a, fair_p_b, vig_pct)`."""
    p_a_raw = american_to_implied_prob(float(odds_a))
    p_b_raw = american_to_implied_prob(float(odds_b))
    total = p_a_raw + p_b_raw
    if total <= 0.0:
        raise ValueError("Invalid implied probability sum")
    vig_pct = (total - 1.0) * 100.0
    return p_a_raw / total, p_b_raw / total, vig_pct


def _http_get_json(url: str, timeout: int = 12) -> Optional[Any]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if getattr(resp, "status", 200) != 200:
                return None
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 1. DraftKings NBA League 42648 360 Markets Parser
# ---------------------------------------------------------------------------


def _normalize_dk_market_record(
    *,
    event_id: str,
    matchup: str,
    market_type: str,
    label_a: str,
    label_b: str,
    line_a: Optional[float],
    line_b: Optional[float],
    odds_a: float,
    odds_b: float,
    open_line_in: Optional[float],
    open_lines: Optional[Mapping[str, float]],
) -> Dict[str, Any]:
    fair_a, fair_b, vig_pct = devig_two_sided(odds_a, odds_b)
    cur_line = line_a if line_a is not None else line_b
    lookup_key = f"{event_id}:{market_type}"
    open_line = open_line_in
    if open_line is None and open_lines is not None:
        if lookup_key in open_lines:
            open_line = _safe_float(open_lines[lookup_key])
        elif market_type in open_lines:
            open_line = _safe_float(open_lines[market_type])
    if open_line is None:
        open_line = cur_line

    line_move = 0.0
    if cur_line is not None and open_line is not None:
        line_move = round(float(cur_line) - float(open_line), 4)

    return {
        "venue": "DraftKings",
        "league_id": DK_NBA_LEAGUE_ID,
        "event_id": _to_ascii(event_id),
        "matchup": _to_ascii(matchup),
        "market_type": _to_ascii(market_type).lower(),
        "side_a": _to_ascii(label_a),
        "side_b": _to_ascii(label_b),
        "line": cur_line,
        "open_line": open_line,
        "line_move": line_move,
        "odds_a": int(round(odds_a)),
        "odds_b": int(round(odds_b)),
        "fair_prob_a": round(fair_a, 6),
        "fair_prob_b": round(fair_b, 6),
        "vig_pct": round(vig_pct, 4),
    }


def parse_dk_nba_42648_360_markets(
    payload: Optional[Mapping[str, Any]],
    open_lines: Optional[Mapping[str, float]] = None,
) -> List[Dict[str, Any]]:
    """
    Parse DraftKings NBA League 42648 360 markets (`open_line`, `line_move`,
    and multiplicative two-sided de-vig).

    Supports both:
    - DK `eventGroup.offerCategories[].offerSubcategoryDescriptors[].offerSubcategory.offers`
    - DK `markets` / `selections` (sportscontent v1) or normalized `offers` list
    """
    if not isinstance(payload, Mapping):
        return []

    records: List[Dict[str, Any]] = []

    # Format A: sportscontent v1 (`events`, `markets`, `selections`)
    if isinstance(payload.get("markets"), list) and isinstance(payload.get("selections"), list):
        events_by_id: Dict[str, str] = {}
        for ev in payload.get("events") or []:
            if isinstance(ev, Mapping) and ev.get("id") is not None:
                events_by_id[str(ev["id"])] = _to_ascii(ev.get("name") or "")
        sels_by_mkt: Dict[str, List[Mapping[str, Any]]] = {}
        for sel in payload.get("selections") or []:
            if isinstance(sel, Mapping) and sel.get("marketId") is not None:
                sels_by_mkt.setdefault(str(sel["marketId"]), []).append(sel)

        for mk in payload.get("markets") or []:
            if not isinstance(mk, Mapping):
                continue
            mid = str(mk.get("id") or "")
            sels = sels_by_mkt.get(mid, [])
            if len(sels) != 2:
                continue
            s0, s1 = sels[0], sels[1]
            o0 = _parse_american_odds((s0.get("displayOdds") or {}).get("american") or s0.get("oddsAmerican"))
            o1 = _parse_american_odds((s1.get("displayOdds") or {}).get("american") or s1.get("oddsAmerican"))
            if o0 is None or o1 is None:
                continue
            ev_id = str(mk.get("eventId") or "")
            records.append(
                _normalize_dk_market_record(
                    event_id=ev_id,
                    matchup=events_by_id.get(ev_id, ""),
                    market_type=str(mk.get("name") or mk.get("marketType") or "market"),
                    label_a=str(s0.get("label") or "side_a"),
                    label_b=str(s1.get("label") or "side_b"),
                    line_a=_safe_float(s0.get("points")),
                    line_b=_safe_float(s1.get("points")),
                    odds_a=o0,
                    odds_b=o1,
                    open_line_in=_safe_float(mk.get("open_line") or mk.get("openingLine")),
                    open_lines=open_lines,
                )
            )
        return records

    # Format B: eventGroup.offerCategories (v5)
    eg = payload.get("eventGroup") if isinstance(payload.get("eventGroup"), Mapping) else payload
    events_map: Dict[str, str] = {}
    for ev in eg.get("events") or []:
        if isinstance(ev, Mapping) and ev.get("eventId") is not None:
            events_map[str(ev["eventId"])] = _to_ascii(ev.get("name") or "")

    for cat in eg.get("offerCategories") or []:
        if not isinstance(cat, Mapping):
            continue
        for sub_desc in cat.get("offerSubcategoryDescriptors") or []:
            if not isinstance(sub_desc, Mapping):
                continue
            sub = sub_desc.get("offerSubcategory") or {}
            sub_name = _to_ascii(sub.get("name") or sub_desc.get("name") or "market")
            for offer_group in sub.get("offers") or []:
                group_list = offer_group if isinstance(offer_group, list) else [offer_group]
                for offer in group_list:
                    if not isinstance(offer, Mapping):
                        continue
                    outcomes = offer.get("outcomes") or []
                    if len(outcomes) != 2:
                        continue
                    o0_raw, o1_raw = outcomes[0], outcomes[1]
                    am0 = _parse_american_odds(o0_raw.get("oddsAmerican"))
                    am1 = _parse_american_odds(o1_raw.get("oddsAmerican"))
                    if am0 is None or am1 is None:
                        continue
                    ev_id = str(offer.get("eventId") or "")
                    mkt_label = _to_ascii(offer.get("label") or sub_name)
                    records.append(
                        _normalize_dk_market_record(
                            event_id=ev_id,
                            matchup=events_map.get(ev_id, _to_ascii(offer.get("matchup") or "")),
                            market_type=mkt_label,
                            label_a=str(o0_raw.get("label") or "side_a"),
                            label_b=str(o1_raw.get("label") or "side_b"),
                            line_a=_safe_float(o0_raw.get("line")),
                            line_b=_safe_float(o1_raw.get("line")),
                            odds_a=am0,
                            odds_b=am1,
                            open_line_in=_safe_float(offer.get("open_line") or offer.get("openingLine")),
                            open_lines=open_lines,
                        )
                    )

    # Format C: flat `offers` list
    if not records and isinstance(payload.get("offers"), list):
        for offer in payload.get("offers") or []:
            if not isinstance(offer, Mapping):
                continue
            outcomes = offer.get("outcomes") or []
            if len(outcomes) != 2:
                continue
            am0 = _parse_american_odds(outcomes[0].get("oddsAmerican"))
            am1 = _parse_american_odds(outcomes[1].get("oddsAmerican"))
            if am0 is None or am1 is None:
                continue
            ev_id = str(offer.get("eventId") or offer.get("event_id") or "")
            records.append(
                _normalize_dk_market_record(
                    event_id=ev_id,
                    matchup=_to_ascii(offer.get("matchup") or ""),
                    market_type=str(offer.get("market_type") or offer.get("label") or "market"),
                    label_a=str(outcomes[0].get("label") or "side_a"),
                    label_b=str(outcomes[1].get("label") or "side_b"),
                    line_a=_safe_float(outcomes[0].get("line")),
                    line_b=_safe_float(outcomes[1].get("line")),
                    odds_a=am0,
                    odds_b=am1,
                    open_line_in=_safe_float(offer.get("open_line") or offer.get("openingLine")),
                    open_lines=open_lines,
                )
            )

    return records


def fetch_dk_nba_42648_360_markets(
    open_lines: Optional[Mapping[str, float]] = None,
    timeout: int = 12,
) -> Dict[str, Any]:
    payload = _http_get_json(DK_NBA_360_URL, timeout=timeout)
    markets = parse_dk_nba_42648_360_markets(payload, open_lines=open_lines)
    return {
        "venue": "DraftKings",
        "league_id": DK_NBA_LEAGUE_ID,
        "ok": bool(markets),
        "markets_count": len(markets),
        "markets": markets,
    }


# ---------------------------------------------------------------------------
# 2. Real DraftKings Classic/Showdown Draftables Salary Parser
# ---------------------------------------------------------------------------


def parse_dk_nba_draftables(
    payload: Optional[Mapping[str, Any]],
    *,
    draft_group_id: Optional[int] = None,
    mode: str = "classic",
) -> Dict[str, Any]:
    """
    Parse real DraftKings Classic/Showdown `draftables` salaries.

    Sets `dk_draftables_verified: True` ONLY when real DK draftables with positive
    salaries are present in the payload. Never fabricates verified status.
    """
    raw_items: Any = None
    if isinstance(payload, Mapping):
        raw_items = payload.get("draftables")
    elif isinstance(payload, list):
        raw_items = payload

    if not isinstance(raw_items, list) or len(raw_items) == 0:
        return {
            "source": "draftkings_draftables",
            "draft_group_id": draft_group_id,
            "mode": _to_ascii(mode).lower() or "classic",
            "dk_draftables_verified": False,
            "players_count": 0,
            "players": [],
        }

    merged_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in raw_items:
        if not isinstance(row, Mapping):
            continue
        sal_raw = _safe_float(row.get("salary"))
        if sal_raw is None or sal_raw <= 0.0:
            continue
        salary = int(round(sal_raw))

        p_obj = row.get("player") if isinstance(row.get("player"), Mapping) else {}
        full_name = _to_ascii(
            row.get("displayName")
            or f"{p_obj.get('firstName', '')} {p_obj.get('lastName', '')}".strip()
            or row.get("playerName")
            or row.get("name")
            or ""
        )
        if not full_name:
            continue
        norm_name = _norm_player(full_name)
        team = _norm_team(
            row.get("teamAbbreviation")
            or p_obj.get("teamAbbreviation")
            or row.get("team")
            or ""
        )
        pos = _to_ascii(row.get("position") or p_obj.get("position") or "UTIL").upper()
        pid = str(row.get("playerDkId") or row.get("playerId") or row.get("draftableId") or norm_name)
        did = row.get("draftableId")
        slot_id = row.get("rosterSlotId")
        is_cpt = (str(row.get("rosterSlotId") or "") == "511") or ("CPT" in pos)

        status_raw = _to_ascii(row.get("status") or "ACTIVE").upper()
        if status_raw in ("O", "OUT"):
            status = "OUT"
        elif status_raw in ("Q", "QUESTIONABLE"):
            status = "QUESTIONABLE"
        elif status_raw in ("D", "DOUBTFUL"):
            status = "DOUBTFUL"
        elif status_raw in ("IR", "INJ"):
            status = "IR"
        else:
            status = "ACTIVE" if status_raw in ("", "NONE", "ACTIVE") else status_raw

        fppg = 0.0
        for attr in row.get("draftStatAttributes") or []:
            if isinstance(attr, Mapping) and str(attr.get("id")) in ("219", "90"):
                fv = _safe_float(attr.get("value"))
                if fv is not None:
                    fppg = fv
                    break
        if fppg == 0.0:
            fppg = _safe_float(row.get("pointsPerContest") or row.get("fppg")) or 0.0

        comp = row.get("competition") if isinstance(row.get("competition"), Mapping) else {}
        game_id = str(comp.get("competitionId") or row.get("competitionId") or "")
        start_time = _to_ascii(comp.get("startTime") or row.get("startTime") or "")

        key = (norm_name, team)
        existing = merged_by_key.get(key)
        if existing is None:
            merged_by_key[key] = {
                "player_id": pid,
                "draftable_id": did,
                "player": full_name,
                "norm_name": norm_name,
                "team": team,
                "position": pos,
                "salary": salary if not is_cpt else int(round(salary / 1.5)),
                "cpt_salary": salary if is_cpt else int(round(salary * 1.5)),
                "roster_slot_ids": [slot_id] if slot_id is not None else [],
                "status": status,
                "fppg": round(float(fppg), 3),
                "game_id": game_id,
                "start_time": start_time,
                "dk_draftables_verified": True,
            }
        else:
            if slot_id is not None and slot_id not in existing["roster_slot_ids"]:
                existing["roster_slot_ids"].append(slot_id)
            if is_cpt:
                existing["cpt_salary"] = salary
            else:
                existing["salary"] = salary
                if pos and pos not in ("CPT", "FLEX", "UTIL") and existing.get("position") in ("", "CPT", "FLEX", "UTIL", None):
                    existing["position"] = pos
                if existing.get("cpt_salary", 0) <= 0:
                    existing["cpt_salary"] = int(round(salary * 1.5))

    players = list(merged_by_key.values())
    verified = len(players) > 0
    return {
        "source": "draftkings_draftables",
        "draft_group_id": draft_group_id,
        "mode": _to_ascii(mode).lower() or "classic",
        "dk_draftables_verified": verified,
        "players_count": len(players),
        "players": players,
    }


def merge_dk_draftables_into_pool(
    pool: Sequence[Mapping[str, Any]],
    draftables_result: Optional[Mapping[str, Any]],
) -> Tuple[List[Dict[str, Any]], bool]:
    """
    Merge real DK draftables salaries into a DFS player pool.
    Propagates `dk_draftables_verified` strictly (never faking True).
    """
    verified = bool(
        isinstance(draftables_result, Mapping)
        and draftables_result.get("dk_draftables_verified") is True
        and isinstance(draftables_result.get("players"), list)
        and len(draftables_result.get("players") or []) > 0
    )
    if not verified:
        out = []
        for p in pool:
            pc = dict(p)
            pc["dk_draftables_verified"] = False
            out.append(pc)
        return out, False

    by_name_team: Dict[Tuple[str, str], Mapping[str, Any]] = {}
    by_name: Dict[str, Mapping[str, Any]] = {}
    for dp in draftables_result["players"]:  # type: ignore[index]
        nm = str(dp.get("norm_name") or _norm_player(dp.get("player")))
        tm = _norm_team(dp.get("team"))
        if nm:
            by_name_team[(nm, tm)] = dp
            by_name.setdefault(nm, dp)

    updated: List[Dict[str, Any]] = []
    matched_count = 0
    for p in pool:
        pc = dict(p)
        nm = _norm_player(pc.get("player") or pc.get("name"))
        tm = _norm_team(pc.get("team"))
        match = by_name_team.get((nm, tm)) or by_name.get(nm)
        if match is not None and int(match.get("salary", 0)) > 0:
            pc["salary"] = int(match["salary"])
            pc["cpt_salary"] = int(match.get("cpt_salary") or round(int(match["salary"]) * 1.5))
            dk_pos = _to_ascii(match.get("position") or "").upper()
            if dk_pos and dk_pos not in ("CPT", "FLEX", "UTIL"):
                pc["position"] = dk_pos
            pc["dk_draftable_id"] = match.get("draftable_id")
            pc["dk_draftables_verified"] = True
            matched_count += 1
        else:
            pc["dk_draftables_verified"] = False
        updated.append(pc)

    return updated, matched_count > 0


def fetch_dk_nba_draftables(
    draft_group_id: int,
    *,
    mode: str = "classic",
    timeout: int = 12,
) -> Dict[str, Any]:
    url = DK_DRAFTABLES_URL_TEMPLATE.format(draft_group_id=int(draft_group_id))
    payload = _http_get_json(url, timeout=timeout)
    return parse_dk_nba_draftables(payload, draft_group_id=int(draft_group_id), mode=mode)


# ---------------------------------------------------------------------------
# 3. ActionNetwork NBA Splits & RLM Parser
# ---------------------------------------------------------------------------


def _detect_rlm_flag(
    market_type: str,
    side: str,
    public_ticket_pct: float,
    public_money_pct: float,
    line_move: float,
    rlm_divergence_threshold: float = 10.0,
) -> Tuple[bool, bool]:
    """
    Detect Reverse Line Movement (`rlm_flag`) and sharp handle divergence (`sharp_divergence_flag`).
    """
    mkt = market_type.lower().strip()
    sd = side.lower().strip()
    money_minus_ticket = public_money_pct - public_ticket_pct
    sharp_div = bool(money_minus_ticket >= float(rlm_divergence_threshold))

    moved_against_public = False
    if public_ticket_pct >= 55.0 and abs(line_move) >= 0.5:
        if "spread" in mkt:
            # Spread side: e.g. line moves from -4.5 to -3.5 -> line_move = +1.0 (worse/less favored = against public)
            moved_against_public = line_move > 0.0
        elif "total" in mkt:
            if "over" in sd:
                moved_against_public = line_move < 0.0
            elif "under" in sd:
                moved_against_public = line_move > 0.0
        elif "moneyline" in mkt or mkt == "ml":
            # Positive odds move (e.g. -150 -> -130, delta = +20) means price drifted against this side
            moved_against_public = line_move > 0.0

    # Also flag RLM if minority ticket side has heavy sharp money + favorable move toward it
    sharp_side_steam = False
    if public_ticket_pct <= 45.0 and sharp_div and abs(line_move) >= 0.5:
        if "spread" in mkt:
            sharp_side_steam = line_move < 0.0
        elif "total" in mkt:
            if "over" in sd:
                sharp_side_steam = line_move > 0.0
            elif "under" in sd:
                sharp_side_steam = line_move < 0.0
        elif "moneyline" in mkt or mkt == "ml":
            sharp_side_steam = line_move < 0.0

    return bool(moved_against_public or sharp_side_steam), sharp_div


def parse_actionnetwork_nba_splits(
    payload: Optional[Mapping[str, Any]],
    open_lines: Optional[Mapping[str, float]] = None,
    rlm_divergence_threshold: float = 10.0,
) -> List[Dict[str, Any]]:
    """
    Parse ActionNetwork NBA splits (`public_ticket_pct`, `public_money_pct`, `rlm_flag`).
    """
    if not isinstance(payload, Mapping):
        return []

    rows: List[Dict[str, Any]] = []
    for game in payload.get("games") or []:
        if not isinstance(game, Mapping):
            continue
        gid = str(game.get("id") or game.get("game_id") or "")
        teams_by_id: Dict[str, str] = {}
        for tm in game.get("teams") or []:
            if isinstance(tm, Mapping) and tm.get("id") is not None:
                teams_by_id[str(tm["id"])] = _norm_team(tm.get("abbr") or tm.get("display_name") or "")
        away_abbr = teams_by_id.get(str(game.get("away_team_id") or ""), "")
        home_abbr = teams_by_id.get(str(game.get("home_team_id") or ""), "")
        matchup = _to_ascii(game.get("matchup") or (f"{away_abbr}@{home_abbr}" if away_abbr and home_abbr else ""))

        markets = game.get("markets") or {}
        if not isinstance(markets, Mapping):
            continue
        for book_id, book_data in markets.items():
            if not isinstance(book_data, Mapping):
                continue
            event_mkts = book_data.get("event") if isinstance(book_data.get("event"), Mapping) else book_data
            for mkt_type, sides in event_mkts.items():
                if not isinstance(sides, list):
                    continue
                for s in sides:
                    if not isinstance(s, Mapping):
                        continue
                    bet_info = s.get("bet_info") if isinstance(s.get("bet_info"), Mapping) else {}
                    ticket_pct = _safe_float(
                        (bet_info.get("tickets") or {}).get("percent")
                        if isinstance(bet_info.get("tickets"), Mapping)
                        else s.get("public_ticket_pct")
                    )
                    money_pct = _safe_float(
                        (bet_info.get("money") or {}).get("percent")
                        if isinstance(bet_info.get("money"), Mapping)
                        else s.get("public_money_pct")
                    )
                    if ticket_pct is None or money_pct is None:
                        continue
                    side_str = _to_ascii(s.get("side") or "")
                    cur_line = _safe_float(s.get("value"))
                    odds_val = _safe_float(s.get("odds"))
                    if cur_line is None and ("moneyline" in str(mkt_type).lower() or str(mkt_type).lower() == "ml"):
                        cur_line = odds_val
                    key = f"{gid}:{mkt_type}:{side_str}"
                    open_val = _safe_float(s.get("open_line") or s.get("opening_line"))
                    if open_val is None and open_lines is not None:
                        open_val = _safe_float(open_lines.get(key) or open_lines.get(f"{gid}:{mkt_type}"))
                    if open_val is None:
                        open_val = cur_line
                    line_move = round(float(cur_line) - float(open_val), 4) if (cur_line is not None and open_val is not None) else 0.0
                    rlm_flag, sharp_div = _detect_rlm_flag(
                        str(mkt_type),
                        side_str,
                        ticket_pct,
                        money_pct,
                        line_move,
                        rlm_divergence_threshold=rlm_divergence_threshold,
                    )
                    rows.append(
                        {
                            "venue": "ActionNetwork",
                            "game_id": gid,
                            "matchup": matchup,
                            "book_id": str(book_id),
                            "market_type": _to_ascii(mkt_type).lower(),
                            "side": side_str.lower(),
                            "line": cur_line,
                            "open_line": open_val,
                            "line_move": line_move,
                            "odds": int(round(odds_val)) if odds_val is not None else None,
                            "public_ticket_pct": round(float(ticket_pct), 2),
                            "public_money_pct": round(float(money_pct), 2),
                            "money_ticket_diff_pct": round(float(money_pct) - float(ticket_pct), 2),
                            "sharp_divergence_flag": sharp_div,
                            "rlm_flag": rlm_flag,
                        }
                    )
    return rows


def fetch_actionnetwork_nba_splits(
    slate_date: Optional[str] = None,
    *,
    open_lines: Optional[Mapping[str, float]] = None,
    rlm_divergence_threshold: float = 10.0,
    timeout: int = 12,
) -> Dict[str, Any]:
    """Fetch live ActionNetwork NBA splits & RLM with clean timeout/fallback."""
    url = ACTIONNETWORK_NBA_SCOREBOARD_URL
    if slate_date:
        clean_date = _to_ascii(slate_date).replace("-", "")
        if len(clean_date) == 8 and clean_date.isdigit():
            url = f"{ACTIONNETWORK_NBA_SCOREBOARD_URL}?date={clean_date}"
    payload = _http_get_json(url, timeout=timeout)
    splits = parse_actionnetwork_nba_splits(
        payload,
        open_lines=open_lines,
        rlm_divergence_threshold=rlm_divergence_threshold,
    )
    return {
        "venue": "ActionNetwork",
        "ok": bool(splits),
        "splits_count": len(splits),
        "splits": splits,
        "error": None if payload is not None else "fetch_failed_or_empty",
    }


# ---------------------------------------------------------------------------
# 4. Unauthenticated Kalshi KXNBAGAME / KXNBASPREAD / KXNBATOTAL Parser
# ---------------------------------------------------------------------------


def _kalshi_price_to_prob(raw_price: Any) -> Optional[float]:
    val = _safe_float(raw_price)
    if val is None:
        return None
    if val > 1.0:
        val = val / 100.0
    if 0.0 <= val <= 1.0:
        return round(val, 6)
    return None


def parse_kalshi_nba_orderbook(
    payload: Optional[Mapping[str, Any]],
    *,
    ticker: str = "",
    series_ticker: str = "",
) -> Dict[str, Any]:
    """
    Parse unauthenticated Kalshi NBA orderbook ladder (`KXNBAGAME`, `KXNBASPREAD`, `KXNBATOTAL`).
    Computes best `bid`, best `ask`, and `mid_prob` in [0.0, 1.0].
    """
    if not isinstance(payload, Mapping):
        return {
            "venue": "Kalshi",
            "series_ticker": _to_ascii(series_ticker).upper(),
            "ticker": _to_ascii(ticker).upper(),
            "bid": None,
            "ask": None,
            "mid_prob": None,
            "spread": None,
            "bid_depth": 0,
            "ask_depth": 0,
            "ok": False,
        }

    ob = payload.get("orderbook") if isinstance(payload.get("orderbook"), Mapping) else payload
    yes_levels = ob.get("yes") or ob.get("yes_dollars") or ob.get("bids") or []
    no_levels = ob.get("no") or ob.get("no_dollars") or []
    direct_asks = ob.get("asks") or []

    def _extract_levels(raw_lvls: Any) -> List[Tuple[float, int]]:
        out: List[Tuple[float, int]] = []
        if not isinstance(raw_lvls, list):
            return out
        for lvl in raw_lvls:
            if isinstance(lvl, (list, tuple)) and len(lvl) >= 2:
                pr = _kalshi_price_to_prob(lvl[0])
                qty = _safe_float(lvl[1])
                if pr is not None and qty is not None and qty > 0:
                    out.append((pr, int(round(qty))))
            elif isinstance(lvl, Mapping):
                pr = _kalshi_price_to_prob(lvl.get("price") or lvl.get("prob"))
                qty = _safe_float(lvl.get("quantity") or lvl.get("size") or 1)
                if pr is not None and qty is not None and qty > 0:
                    out.append((pr, int(round(qty))))
        return out

    yes_parsed = _extract_levels(yes_levels)
    no_parsed = _extract_levels(no_levels)
    ask_parsed = _extract_levels(direct_asks)

    best_bid = max((p for p, _ in yes_parsed), default=_kalshi_price_to_prob(ob.get("yes_bid")))
    if ask_parsed:
        best_ask = min(p for p, _ in ask_parsed)
        ask_depth = sum(q for _, q in ask_parsed)
    elif no_parsed:
        best_no_bid = max(p for p, _ in no_parsed)
        best_ask = round(1.0 - best_no_bid, 6)
        ask_depth = sum(q for _, q in no_parsed)
    else:
        best_ask = _kalshi_price_to_prob(ob.get("yes_ask"))
        ask_depth = 0

    bid_depth = sum(q for _, q in yes_parsed)
    mid_prob: Optional[float] = None
    spread: Optional[float] = None
    if best_bid is not None and best_ask is not None:
        mid_prob = round(0.5 * (best_bid + best_ask), 6)
        spread = round(best_ask - best_bid, 6)
    elif best_bid is not None:
        mid_prob = best_bid
    elif best_ask is not None:
        mid_prob = best_ask

    tk = _to_ascii(ticker or payload.get("ticker") or "").upper()
    st = _to_ascii(series_ticker or payload.get("series_ticker") or "").upper()
    if not st and tk:
        for cand in KALSHI_NBA_SERIES:
            if tk.startswith(cand):
                st = cand
                break

    return {
        "venue": "Kalshi",
        "series_ticker": st,
        "ticker": tk,
        "bid": best_bid,
        "ask": best_ask,
        "mid_prob": mid_prob,
        "spread": spread,
        "bid_depth": bid_depth,
        "ask_depth": ask_depth,
        "ok": mid_prob is not None,
    }


def parse_kalshi_nba_markets_batch(
    markets_meta: Sequence[Mapping[str, Any]],
    orderbooks_by_ticker: Mapping[str, Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for mk in markets_meta:
        tk = _to_ascii(mk.get("ticker") or "").upper()
        st = _to_ascii(mk.get("series_ticker") or "").upper()
        if not tk:
            continue
        parsed = parse_kalshi_nba_orderbook(orderbooks_by_ticker.get(tk), ticker=tk, series_ticker=st)
        parsed["title"] = _to_ascii(mk.get("title") or mk.get("subtitle") or "")
        out.append(parsed)
    return out


def fetch_kalshi_nba_markets(
    *,
    series_tickers: Sequence[str] = KALSHI_NBA_SERIES,
    status: str = "open",
    limit: int = 100,
    timeout: int = 12,
) -> Dict[str, Any]:
    """Fetch live unauthenticated Kalshi KXNBA* markets and orderbooks with clean timeout/fallback."""
    all_meta: List[Mapping[str, Any]] = []
    orderbooks_by_ticker: Dict[str, Mapping[str, Any]] = {}
    fetch_errors: List[str] = []

    for series in series_tickers:
        st = _to_ascii(series).upper()
        if not st:
            continue
        url = f"{KALSHI_API_BASE}/markets?series_ticker={st}&status={_to_ascii(status)}&limit={int(limit)}"
        payload = _http_get_json(url, timeout=timeout)
        if not isinstance(payload, Mapping):
            fetch_errors.append(f"{st}:fetch_failed")
            continue
        mkts = payload.get("markets") or []
        if not isinstance(mkts, list):
            continue
        for mk in mkts:
            if not isinstance(mk, Mapping):
                continue
            tk = _to_ascii(mk.get("ticker") or "").upper()
            if not tk:
                continue
            mk_copy = dict(mk)
            mk_copy.setdefault("series_ticker", st)
            all_meta.append(mk_copy)

            ob_url = f"{KALSHI_API_BASE}/markets/{tk}/orderbook"
            ob_payload = _http_get_json(ob_url, timeout=timeout)
            if isinstance(ob_payload, Mapping):
                orderbooks_by_ticker[tk] = ob_payload
            elif mk.get("yes_bid") is not None or mk.get("yes_ask") is not None:
                orderbooks_by_ticker[tk] = {
                    "yes_bid": mk.get("yes_bid"),
                    "yes_ask": mk.get("yes_ask"),
                }

    parsed = parse_kalshi_nba_markets_batch(all_meta, orderbooks_by_ticker)
    return {
        "venue": "Kalshi",
        "series_tickers": [_to_ascii(s).upper() for s in series_tickers],
        "ok": bool(parsed),
        "markets_count": len(parsed),
        "markets": parsed,
        "errors": fetch_errors,
    }


# ---------------------------------------------------------------------------
# 5. CRC Sheaf H^1 Cohomological Consistency Gate
# ---------------------------------------------------------------------------


def _so2_rotation(theta: float) -> np.ndarray:
    c = float(math.cos(theta))
    s = float(math.sin(theta))
    return np.array([[c, -s], [s, c]], dtype=np.float64)


def _fundamental_cycles(nodes: Sequence[str], edges: Sequence[Tuple[str, str]]) -> List[List[Tuple[str, str]]]:
    parent: Dict[str, Optional[str]] = {n: None for n in nodes}
    depth: Dict[str, int] = {n: 0 for n in nodes}
    tree_edges: Set[frozenset[str]] = set()
    visited: Set[str] = set()
    adj: Dict[str, List[str]] = {n: [] for n in nodes}
    for s, t in edges:
        if s in adj and t in adj:
            adj[s].append(t)
            adj[t].append(s)

    def _dfs(u: str, p: Optional[str]) -> None:
        visited.add(u)
        for v in adj[u]:
            if v == p:
                continue
            if v not in visited:
                parent[v] = u
                depth[v] = depth[u] + 1
                tree_edges.add(frozenset((u, v)))
                _dfs(v, u)

    for n in nodes:
        if n not in visited:
            _dfs(n, None)

    cycles: List[List[Tuple[str, str]]] = []
    for s, t in edges:
        e_key = frozenset((s, t))
        if e_key in tree_edges or s == t:
            continue
        path_s: List[str] = []
        path_t: List[str] = []
        a: Optional[str] = s
        b: Optional[str] = t
        while a != b and a is not None and b is not None:
            if depth[a] >= depth[b]:
                path_s.append(a)
                a = parent[a]
            elif depth[b] > depth[a]:
                path_t.append(b)
                b = parent[b]
        if a is None:
            continue
        chain = path_s + [a] + list(reversed(path_t))
        cyc_edges = [(chain[i], chain[i + 1]) for i in range(len(chain) - 1)]
        cyc_edges.append((s, t))
        cycles.append(cyc_edges)
    return cycles


def evaluate_crc_sheaf_h1_consistency(
    nodes: Sequence[str],
    edges: Sequence[Tuple[str, str, float]],
    features: Mapping[str, Sequence[float]],
    *,
    d: int = 2,
    reference: Optional[Mapping[str, Sequence[float]]] = None,
    energy_tol: float = 1e-3,
    mismatch_tol: float = 2e-3,
) -> Dict[str, Any]:
    """
    Port of Project-Tree/sheaf_integrity CRC Sheaf H^1 cohomological consistency gate.

    Builds coboundary operator B^T (`delta`: C^0 -> C^1) with SO(2) restriction maps
    (when d == 2 and theta != 0) or identity restriction maps, computes coboundary
    residual `B^T x`, obstruction energy `||B^T x||^2`, `dim_H0`, `dim_H1`, cycle
    holonomy, and classifies into:
      - `consistent`
      - `statistical`
      - `structural`
      - `self_consistent_wrong_vs_ledger`
    """
    node_list = [str(n) for n in nodes]
    n = len(node_list)
    m = len(edges)
    if n == 0:
        return {
            "consistency_class": "consistent",
            "energy": 0.0,
            "normalized_energy": 0.0,
            "coboundary_residual_norm": 0.0,
            "dim_H0": 0,
            "dim_H1": 0,
            "holonomy_flag": False,
            "grounding_mismatch": 0.0,
            "gaps": [],
            "passed": True,
        }

    idx = {nd: i for i, nd in enumerate(node_list)}
    delta = np.zeros((m * d, n * d), dtype=np.float64)
    x = np.zeros(n * d, dtype=np.float64)

    for i, nd in enumerate(node_list):
        vec = np.asarray(features.get(nd, np.zeros(d)), dtype=np.float64).ravel()
        if vec.size < d:
            vec = np.pad(vec, (0, d - vec.size))
        x[i * d : (i + 1) * d] = vec[:d]

    edge_mats: Dict[frozenset[str], Tuple[str, str, float, np.ndarray]] = {}
    gaps: List[Dict[str, Any]] = []
    for e_i, (s, t, theta) in enumerate(edges):
        si, ti = idx[str(s)], idx[str(t)]
        if d == 2 and abs(float(theta)) > 1e-12:
            R = _so2_rotation(float(theta))
        else:
            R = np.eye(d, dtype=np.float64)
        delta[e_i * d : (e_i + 1) * d, ti * d : (ti + 1) * d] = R
        delta[e_i * d : (e_i + 1) * d, si * d : (si + 1) * d] = -np.eye(d, dtype=np.float64)
        edge_mats[frozenset((str(s), str(t)))] = (str(s), str(t), float(theta), R)

        xs = x[si * d : (si + 1) * d]
        xt = x[ti * d : (ti + 1) * d]
        diff = R @ xt - xs
        gaps.append(
            {
                "source": str(s),
                "target": str(t),
                "theta": float(theta),
                "disagreement": round(float(np.dot(diff, diff)), 8),
            }
        )

    residual = delta @ x
    energy = float(np.dot(residual, residual))
    res_norm = float(math.sqrt(max(0.0, energy)))
    rank = int(np.linalg.matrix_rank(delta, tol=1e-10)) if m > 0 else 0
    dim_h0 = n * d - rank
    dim_h1 = m * d - rank

    # Cycle holonomy check
    undirected = [(str(s), str(t)) for s, t, _ in edges]
    cycles = _fundamental_cycles(node_list, undirected)
    bad_cycles = 0
    for cyc in cycles:
        Hol = np.eye(d, dtype=np.float64)
        for a, b in cyc:
            em = edge_mats.get(frozenset((a, b)))
            if em is None:
                continue
            es, _, _, R = em
            Hol = (R @ Hol) if es == a else (R.T @ Hol)
        if float(np.linalg.norm(Hol - np.eye(d, dtype=np.float64), ord="fro")) > 1e-6:
            bad_cycles += 1

    holonomy_flag = (bad_cycles > 0) or (m > 0 and dim_h0 == 0)

    grounding_mismatch = 0.0
    if reference is not None:
        for i, nd in enumerate(node_list):
            if nd not in reference:
                continue
            rvec = np.asarray(reference[nd], dtype=np.float64).ravel()
            if rvec.size < d:
                rvec = np.pad(rvec, (0, d - rvec.size))
            diff_r = x[i * d : (i + 1) * d] - rvec[:d]
            grounding_mismatch += float(np.dot(diff_r, diff_r))

    if reference is not None and energy <= energy_tol and grounding_mismatch > mismatch_tol:
        consistency_class = "self_consistent_wrong_vs_ledger"
    elif energy <= energy_tol and not holonomy_flag:
        consistency_class = "consistent"
    elif holonomy_flag and energy > energy_tol:
        consistency_class = "structural"
    elif energy > energy_tol:
        consistency_class = "statistical"
    else:
        consistency_class = "consistent"

    gaps.sort(key=lambda g: -g["disagreement"])
    return {
        "consistency_class": consistency_class,
        "energy": round(energy, 8),
        "normalized_energy": round(energy / max(1, m), 8),
        "coboundary_residual_norm": round(res_norm, 8),
        "dim_H0": int(dim_h0),
        "dim_H1": int(dim_h1),
        "holonomy_flag": bool(holonomy_flag),
        "bad_cycles_count": int(bad_cycles),
        "grounding_mismatch": round(grounding_mismatch, 8),
        "gaps": gaps,
        "passed": consistency_class == "consistent",
    }


def check_nba_venue_sheaf_consistency(
    venue_probs: Mapping[str, float],
    *,
    reference_prob: Optional[float] = None,
    edge_twists: Optional[Mapping[Tuple[str, str], float]] = None,
    energy_tol: float = 1e-3,
    mismatch_tol: float = 2e-3,
) -> Dict[str, Any]:
    """
    Convenience multi-venue sheaf consistency check over venue implied probabilities.
    Constructs a pairwise venue graph with stalks `[p_v, 1.0 - p_v]` in R^2.
    """
    venues = [str(v) for v in venue_probs.keys()]
    features: Dict[str, List[float]] = {
        v: [float(venue_probs[v]), 1.0 - float(venue_probs[v])] for v in venues
    }
    edges: List[Tuple[str, str, float]] = []
    twists = edge_twists or {}
    for i in range(len(venues)):
        for j in range(i + 1, len(venues)):
            vi, vj = venues[i], venues[j]
            theta = float(twists.get((vi, vj), twists.get((vj, vi), 0.0)))
            edges.append((vi, vj, theta))
    ref_map = (
        {v: [float(reference_prob), 1.0 - float(reference_prob)] for v in venues}
        if reference_prob is not None
        else None
    )
    return evaluate_crc_sheaf_h1_consistency(
        venues,
        edges,
        features,
        d=2,
        reference=ref_map,
        energy_tol=energy_tol,
        mismatch_tol=mismatch_tol,
    )


# ---------------------------------------------------------------------------
# 6. V59 Exact Multinomial Pick'em Flex DP (PUSH_VOID_DOWNGRADE)
# ---------------------------------------------------------------------------


def evaluate_nba_integer_line_flex_ev(
    legs: Sequence[Mapping[str, Any]],
    *,
    slip_type: str = "5_flex",
    default_dnp_reboot_prob: float = 0.01,
) -> Dict[str, Any]:
    """
    V59 exact multinomial Pick'em Flex DP (`PUSH_VOID_DOWNGRADE`) for NBA lines.

    Each leg mapping may provide:
      - `stat_key` (e.g. `pts`, `reb`, `ast`, `threes`, `pra`)
      - `soft_line` / `line` (float; integer `.0` NBA lines trigger push mass)
      - `sharp_line` (optional float, defaults to `soft_line`)
      - `direction` (`OVER` or `UNDER`)
      - `sharp_fair_over_prob` or `fair_prob` (float in (0, 1))
      - `p_push_integer` (optional explicit push probability)
      - `p_dnp_reboot` (optional DNP reboot probability)
    """
    dp_legs: List[Tuple[float, float, float]] = []
    cond_win_probs: List[float] = []
    integer_legs = 0
    leg_details: List[Dict[str, Any]] = []

    for leg in legs:
        stat_key = str(leg.get("stat_key") or "pts").lower().strip()
        soft_line = float(leg.get("soft_line", leg.get("line", 0.0)))
        sharp_line = float(leg.get("sharp_line", soft_line))
        direction = str(leg.get("direction") or "OVER").upper().strip()
        p_reb = float(leg.get("p_dnp_reboot", default_dnp_reboot_prob))
        is_int = abs(soft_line - round(soft_line)) < 1e-6
        if is_int:
            integer_legs += 1

        if "p_push_integer" in leg and "fair_prob" in leg:
            p_push = max(0.0, float(leg["p_push_integer"])) if is_int else 0.0
            p_win_cond = float(leg["fair_prob"])
            p_win_uncond = p_win_cond * max(0.0, 1.0 - p_push - p_reb)
        else:
            sharp_over = leg.get("sharp_fair_over_prob")
            if sharp_over is None:
                fp = float(leg.get("fair_prob", 0.55))
                sharp_over = fp if direction == "OVER" else (1.0 - fp)
            est = v59_pk.compute_scale_aware_prop_prob_and_push(
                stat_key, soft_line, sharp_line, direction, float(sharp_over)
            )
            p_push = float(est["p_push_integer"]) if is_int else 0.0
            p_win_cond = float(est["p_win_given_action"])
            p_win_uncond = float(est["p_win_unconditional"]) * max(0.0, 1.0 - p_reb)

        dp_legs.append((p_win_uncond, p_push, p_reb))
        cond_win_probs.append(p_win_cond)
        leg_details.append(
            {
                "stat_key": stat_key,
                "soft_line": soft_line,
                "is_integer_line": is_int,
                "p_win_unconditional": round(p_win_uncond, 6),
                "p_push_integer": round(p_push, 6),
                "p_dnp_reboot": round(p_reb, 6),
                "p_win_given_action": round(p_win_cond, 6),
            }
        )

    exact_res = v59_pk.compute_exact_pickem_multinomial_slip_ev(dp_legs, slip_type=slip_type)
    naive_legs = [(pw, 0.0, 0.0) for pw in cond_win_probs]
    naive_res = v59_pk.compute_exact_pickem_multinomial_slip_ev(naive_legs, slip_type=slip_type)

    return {
        "slip_type": slip_type,
        "push_void_downgrade_mode": PUSH_VOID_DOWNGRADE_MODE,
        "n_legs": len(dp_legs),
        "integer_line_legs_count": integer_legs,
        "exact_expected_payout_multiplier": exact_res["expected_payout_multiplier"],
        "exact_slip_roi_pct": exact_res["slip_roi_pct"],
        "profit_probability": exact_res["profit_probability"],
        "push_or_reboot_downgrade_prob": exact_res["push_or_reboot_downgrade_prob"],
        "naive_binomial_roi_pct": naive_res["slip_roi_pct"],
        "push_downgrade_delta_roi_pct": round(
            exact_res["slip_roi_pct"] - naive_res["slip_roi_pct"], 4
        ),
        "legs": leg_details,
    }
