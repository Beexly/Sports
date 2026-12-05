"""Automated reconciler and live ESPN grader for all CLI pick cards and settlement ledgers."""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
import json
import re
import sys
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO_ROOT / "data" / "calibration" / "cli_unified_graded_ledger_2026.json"
ESPN_HEADERS = {"User-Agent": "Mozilla/5.0"}

TEAM_ALIASES: dict[str, str] = {
    "WSH": "WAS",
    "JAC": "JAX",
    "LA": "LAR",
    "STL": "LAR",
    "SD": "LAC",
    "OAK": "LV",
}


def norm_team(abbr: str) -> str:
    """Normalize NFL team abbreviation into canonical 2-3 letter code."""
    cleaned = re.sub(r"[^A-Z]", "", str(abbr or "").upper())
    return TEAM_ALIASES.get(cleaned, cleaned)


def norm_player(name: str) -> str:
    """Normalize player name for deterministic matching across cards and ESPN."""
    s = str(name or "").lower().strip()
    s = re.sub(r"[^a-z0-9\s]", "", s)
    s = re.sub(r"\b(?:jr|sr|ii|iii|iv|v)\b", "", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_outcome(raw: Any) -> str:
    """Normalize settlement outcome labels into WIN/LOSS/PUSH/VOID/PENDING."""
    val = str(raw or "").strip().upper()
    if val in {"WIN", "WON", "W", "HIT"}:
        return "WIN"
    if val in {"LOSS", "LOST", "L", "MISS"}:
        return "LOSS"
    if val in {"PUSH", "PUSHED", "P"}:
        return "PUSH"
    if val in {"VOID", "CANCELLED", "NO_ACTION"}:
        return "VOID"
    if "WIN (" in val or val.startswith("WIN"):
        return "WIN"
    if "LOSS (" in val or val.startswith("LOSS"):
        return "LOSS"
    if "PUSH (" in val or val.startswith("PUSH"):
        return "PUSH"
    return val or "PENDING"


def parse_confidence(raw: Any) -> float | None:
    """Parse XX/100, percent, or unit probability into a bounded [0, 100] score."""
    if raw is None:
        return None
    txt = str(raw).strip().replace("/100", "").replace("%", "")
    if not txt:
        return None
    try:
        val = float(txt)
    except ValueError:
        return None
    if val <= 0.0:
        return None
    if val <= 1.0:
        val *= 100.0
    return round(min(100.0, max(0.0, val)), 2)


def parse_float(raw: Any, default: float = 0.0) -> float:
    """Safely parse float strings that may carry unit/currency suffixes (e.g. '0.5u')."""
    if raw is None:
        return default
    cleaned = str(raw).strip().lower().replace("`", "").replace("u", "").replace("$", "")
    if not cleaned:
        return default
    try:
        return float(cleaned)
    except ValueError:
        m = re.search(r"([+-]?\d+(?:\.\d+)?)", cleaned)
        return float(m.group(1)) if m else default


def american_pnl(outcome: str, odds: int | float | None, stake: float) -> float:
    """Compute signed unit profit/loss from American odds and stake size."""
    if outcome == "PUSH":
        return 0.0
    if outcome == "LOSS":
        return round(-float(stake), 4)
    if outcome != "WIN":
        return 0.0
    amp = -110.0 if odds is None or float(odds) == 0.0 else float(odds)
    if amp > 0:
        return round(float(stake) * (amp / 100.0), 4)
    return round(float(stake) * (100.0 / abs(amp)), 4)


def clean_ascii(text: Any) -> str:
    """Normalize text to strict 7-bit ASCII."""
    s = str(text or "")
    s = s.replace("\u2014", "-").replace("\u2013", "-").replace("\u00b7", "|")
    return s.encode("ascii", "ignore").decode("ascii").strip()


def _classify_market_text(low: str) -> str | None:
    """Classify normalized lowercase market or primary selection text."""
    if "sgp" in low:
        return "sgp"
    if "parlay" in low or "orthogonal" in low:
        return "parlay"
    if "1q" in low or "first quarter" in low or "period_1q" in low:
        return "period_1q"
    if "1h" in low or "first half" in low or "period_1h" in low:
        return "period_1h"
    if "anytime" in low or "1st td" in low or "2+ td" in low or "anytime_td" in low:
        return "anytime_td"
    if "rush+rec" in low or "rush_rec" in low or "rushing + receiving" in low:
        return "rush_rec_yds"
    if "pass+rush" in low or "pass_rush" in low or "passing + rushing" in low:
        return "pass_rush_yds"
    if "pass_td" in low or "pass td" in low or "passing td" in low:
        return "pass_tds"
    if "pass_comp" in low or "pass comp" in low or "completions" in low:
        return "pass_comp"
    if "pass_att" in low or "pass att" in low or "pass attempts" in low:
        return "pass_att"
    if "pass_yds" in low or "passing yards" in low or "pass yds" in low:
        return "pass_yds"
    if "interception" in low or re.search(r"\bint\b", low):
        return "pass_ints"
    if "rush_att" in low or "rushing attempts" in low or "carries" in low:
        return "rush_att"
    if "rush_yds" in low or "rushing yards" in low or "rush yds" in low:
        return "rush_yds"
    if "rec_yds" in low or "receiving yards" in low or "rec yds" in low:
        return "rec_yds"
    if "reception" in low or re.search(r"\brec\b", low):
        return "receptions"
    if "kicking" in low or "field goal" in low or "fgm" in low or "fg " in low or "pat" in low:
        return "kicking"
    if "tackle" in low or "assist" in low or "sack" in low or "idp" in low:
        return "idp_def"
    if "moneyline" in low or re.search(r"\bml\b", low):
        return "moneyline"
    if "spread" in low:
        return "spread"
    if "total" in low or "over " in low or "under " in low:
        return "total"
    return None


def normalize_market_family(raw_market: str, selection: str = "") -> str:
    """Map heterogeneous market labels to clean canonical market families."""
    raw_low = str(raw_market or "").lower().strip()
    primary_match = _classify_market_text(raw_low)
    if primary_match is not None:
        return primary_match

    # Strip parenthetical alternative-pick notes before classifying selection text.
    sel_clean = re.sub(r"\([^)]*\)", "", str(selection or "")).lower().strip()
    sel_match = _classify_market_text(sel_clean)
    if sel_match is not None:
        return sel_match

    cleaned = re.sub(r"[^a-z0-9_]+", "_", raw_low).strip("_")
    return cleaned or "other"


def norm_matchup(matchup: str) -> str:
    """Normalize away@home string so KC@LA and KC @ LAR deduplicate cleanly."""
    s = clean_ascii(matchup).upper().replace(" VS ", "@").replace(" AT ", "@")
    parts = [norm_team(p) for p in s.split("@") if norm_team(p)]
    if len(parts) == 2:
        return f"{parts[0]}@{parts[1]}"
    return re.sub(r"[^A-Z0-9]", "", s)


def make_dedupe_key(
    week: int, matchup: str, entity: str, market_family: str, selection: str
) -> str:
    """Build deterministic deduplication key across CSV/JSON/Markdown ledgers."""
    norm_sel = re.sub(r"\([^)]*\)", "", clean_ascii(selection)).lower()
    norm_sel = re.sub(r"[^a-z0-9.+\-]+", " ", norm_sel).strip()
    norm_ent = norm_player(entity) or "game"
    is_multi_leg = market_family in ("parlay_sgp", "teaser") or " + " in norm_sel
    if is_multi_leg:
        legs = sorted(p.strip() for p in re.split(r"\s+\+\s+", norm_sel) if p.strip())
        structured_sel = " + ".join(legs) if legs else norm_sel
    else:
        ou_m = re.search(r"\b(over|under)\s+([0-9]+(?:\.[0-9]+)?)\b", norm_sel)
        structured_sel = f"{ou_m.group(1)} {float(ou_m.group(2)):g}" if ou_m else norm_sel
    return f"w{week}|{norm_matchup(matchup)}|{market_family}|{norm_ent}|{structured_sel}"


@dataclass(frozen=True)
class GradedRecord:
    """Normalized graded CLI pick row."""

    week: int
    slate: str
    matchup: str
    entity: str
    market_family: str
    selection: str
    odds: int | None
    confidence: float | None
    units_staked: float
    outcome: str
    unit_pnl: float
    is_official_staked: bool
    source_file: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize record to an ASCII-safe dictionary."""
        return {
            "week": self.week,
            "slate": clean_ascii(self.slate),
            "matchup": norm_matchup(self.matchup),
            "entity": clean_ascii(self.entity),
            "market_family": self.market_family,
            "selection": clean_ascii(self.selection),
            "odds": self.odds,
            "confidence": self.confidence,
            "units_staked": round(self.units_staked, 4),
            "outcome": self.outcome,
            "unit_pnl": round(self.unit_pnl, 4),
            "is_official_staked": self.is_official_staked,
            "source_file": clean_ascii(self.source_file),
        }


def _espn_get_json(path: str, timeout: int = 20) -> dict[str, Any]:
    """Fetch JSON over HTTPS from ESPN site API with strict host/path validation."""
    if not path.startswith("/apis/site/v2/sports/football/nfl/"):
        raise ValueError(f"Unexpected ESPN API path: {path}")
    conn = http.client.HTTPSConnection("site.api.espn.com", timeout=timeout)
    try:
        conn.request("GET", path, headers=ESPN_HEADERS)
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        if resp.status != 200:
            raise RuntimeError(f"ESPN API {path} returned HTTP {resp.status}")
        return json.loads(body)
    finally:
        conn.close()


def fetch_espn_week_boxscores(season: int, week: int) -> dict[str, dict[str, Any]]:
    """Fetch official ESPN final game scores and per-player boxscore stats for an NFL week."""
    sb_path = (
        f"/apis/site/v2/sports/football/nfl/scoreboard"
        f"?seasontype=2&week={int(week)}&dates={int(season)}"
    )
    sb = _espn_get_json(sb_path, timeout=20)

    games: dict[str, dict[str, Any]] = {}
    for ev in sb.get("events", []):
        comp = (ev.get("competitions") or [{}])[0]
        if comp.get("status", {}).get("type", {}).get("name") != "STATUS_FINAL":
            continue
        ev_id = str(ev.get("id") or "").strip()
        if not re.fullmatch(r"\d+", ev_id):
            continue
        teams_map: dict[str, dict[str, Any]] = {}
        away_abbr = ""
        home_abbr = ""
        for c in comp.get("competitors", []):
            abbr = norm_team(c["team"]["abbreviation"])
            score = int(c.get("score") or 0)
            entry = {"abbr": abbr, "score": score, "homeAway": c.get("homeAway")}
            teams_map[abbr] = entry
            if c.get("homeAway") == "away":
                away_abbr = abbr
            else:
                home_abbr = abbr

        sum_path = f"/apis/site/v2/sports/football/nfl/summary?event={ev_id}"
        summary = _espn_get_json(sum_path, timeout=20)

        players_stats: dict[str, dict[str, float]] = {}
        for tblock in summary.get("boxscore", {}).get("players", []):
            t_abbr = norm_team(tblock.get("team", {}).get("abbreviation", ""))
            for cat in tblock.get("statistics", []):
                cname = cat.get("name", "")
                labels = [str(lb).upper() for lb in cat.get("labels", [])]
                for ath in cat.get("athletes", []):
                    pname = norm_player(ath.get("athlete", {}).get("displayName", ""))
                    if not pname:
                        continue
                    pdict = players_stats.setdefault(pname, {"_appeared": 1.0, "_team": 0.0})
                    pdict["_team_match_" + t_abbr] = 1.0
                    vals = ath.get("stats", [])
                    for idx, lb in enumerate(labels):
                        if idx >= len(vals):
                            continue
                        raw_v = str(vals[idx]).strip()
                        if cname == "passing" and lb == "C/ATT" and "/" in raw_v:
                            c_part, a_part = raw_v.split("/", 1)
                            pdict["qb_comp"] = float(c_part)
                            pdict["qb_att"] = float(a_part)
                        elif cname == "kicking" and lb in {"FG", "XP"} and "/" in raw_v:
                            m_part, _ = raw_v.split("/", 1)
                            key_name = "fg_made" if lb == "FG" else "pat_made"
                            pdict[key_name] = float(m_part)
                        else:
                            try:
                                num = float(raw_v)
                            except ValueError:
                                continue
                            if cname == "passing":
                                if lb == "YDS":
                                    pdict["qb_yds"] = num
                                elif lb == "TD":
                                    pdict["qb_tds"] = num
                                elif lb == "INT":
                                    pdict["qb_ints"] = num
                            elif cname == "rushing":
                                if lb == "CAR":
                                    pdict["rush_att"] = num
                                elif lb == "YDS":
                                    pdict["rush_yds"] = num
                                elif lb == "TD":
                                    pdict["rush_tds"] = num
                                elif lb == "LONG":
                                    pdict["rush_long"] = num
                            elif cname == "receiving":
                                if lb == "REC":
                                    pdict["receptions"] = num
                                elif lb == "YDS":
                                    pdict["rec_yds"] = num
                                elif lb == "TD":
                                    pdict["rec_tds"] = num
                                elif lb == "LONG":
                                    pdict["rec_long"] = num
                            elif cname == "defensive":
                                if lb == "TOT":
                                    pdict["tackles_total"] = num
                                elif lb == "SOLO":
                                    pdict["tackles_solo"] = num
                                    pdict["assists"] = max(
                                        0.0, pdict.get("tackles_total", num) - num
                                    )
                                elif lb == "SACKS":
                                    pdict["sacks"] = num
                            elif cname == "kicking" and lb == "PTS":
                                pdict["kicking_pts"] = num

        if away_abbr and home_abbr:
            mkey = f"{away_abbr}@{home_abbr}"
            games[mkey] = {
                "event_id": ev["id"],
                "away": away_abbr,
                "home": home_abbr,
                "away_score": teams_map[away_abbr]["score"],
                "home_score": teams_map[home_abbr]["score"],
                "total_points": teams_map[away_abbr]["score"] + teams_map[home_abbr]["score"],
                "players": players_stats,
            }
    return games


def grade_game_line(market: str, play_text: str, game: dict[str, Any]) -> str | None:
    """Grade SPREAD, TOTAL, or MONEYLINE against a verified final game boxscore."""
    away = game["away"]
    home = game["home"]
    away_pts = float(game["away_score"])
    home_pts = float(game["home_score"])
    total_pts = float(game["total_points"])
    clean_txt = clean_ascii(play_text).replace("*", "").strip()
    m_up = market.strip().upper()

    if m_up == "TOTAL":
        m = re.search(r"\b(Over|Under)\s+([0-9]+(?:\.[0-9]+)?)\b", clean_txt, re.I)
        if not m:
            return None
        side = m.group(1).upper()
        line = float(m.group(2))
        if total_pts == line:
            return "PUSH"
        if side == "OVER":
            return "WIN" if total_pts > line else "LOSS"
        return "WIN" if total_pts < line else "LOSS"

    if m_up == "SPREAD":
        upper_txt = clean_txt.upper()
        m = re.search(r"\b([A-Z]{2,3})\s+([+-][0-9]+(?:\.[0-9]+)?)\b", upper_txt)
        if m:
            pick_team = norm_team(m.group(1))
            spread = float(m.group(2))
        else:
            m_alt = re.search(
                r"\b([A-Z]{2,3})(?:\s+[A-Z0-9]+){1,2}\s+([+-][0-9]+(?:\.[0-9]+)?)\b",
                upper_txt,
            )
            if m_alt and norm_team(m_alt.group(1)) in {away, home}:
                pick_team = norm_team(m_alt.group(1))
                spread = float(m_alt.group(2))
            else:
                m_num = re.search(r"([+-][0-9]+(?:\.[0-9]+)?)\b", upper_txt)
                if not m_num:
                    return None
                spread = float(m_num.group(1))
                low = clean_txt.lower()
                if "kc" in low or "chiefs" in low:
                    pick_team = "KC"
                elif "lar" in low or "rams" in low:
                    pick_team = "LAR"
                else:
                    return None
        if pick_team == away:
            margin = away_pts - home_pts + spread
        elif pick_team == home:
            margin = home_pts - away_pts + spread
        else:
            return None
        if margin == 0.0:
            return "PUSH"
        return "WIN" if margin > 0 else "LOSS"

    if m_up == "MONEYLINE":
        low = clean_txt.lower()
        pick_team = ""
        if "kc" in low or "chiefs" in low:
            pick_team = "KC"
        elif "lar" in low or "rams" in low:
            pick_team = "LAR"
        else:
            m = re.search(r"\b([A-Z]{2,3})\b", clean_txt.upper())
            if m:
                pick_team = norm_team(m.group(1))
        if pick_team not in {away, home}:
            return None
        if away_pts == home_pts:
            return "PUSH"
        winner = away if away_pts > home_pts else home
        return "WIN" if pick_team == winner else "LOSS"

    return None


def _resolve_boxscore_field(canon_stat: str, raw_stat_key: str) -> str | None:
    """Resolve canonical prop market family to ESPN boxscore stat dictionary key."""
    if canon_stat == "pass_tds":
        return "qb_tds"
    if canon_stat == "pass_comp":
        return "qb_comp"
    if canon_stat == "pass_att":
        return "qb_att"
    if canon_stat == "pass_yds":
        return "qb_yds"
    if canon_stat == "pass_ints":
        return "qb_ints"
    if canon_stat in {"rush_att", "rush_yds", "rec_yds", "receptions"}:
        return canon_stat
    if canon_stat == "kicking":
        low = raw_stat_key.lower()
        if "fg" in low:
            return "fg_made"
        if "pat" in low:
            return "pat_made"
        return "kicking_pts"
    if canon_stat == "idp_def":
        low = raw_stat_key.lower()
        if "assist" in low:
            return "assists"
        if "solo" in low:
            return "tackles_solo"
        if "sack" in low:
            return "sacks"
        return "tackles_total"
    return None


def grade_player_prop(
    player_name: str,
    direction: str,
    line: float,
    stat_key: str,
    game: dict[str, Any],
) -> tuple[str | None, float | None]:
    """Grade a single-player prop leg against verified ESPN player boxscore stats."""
    pkey = norm_player(player_name)
    players = game.get("players", {})
    pstats = players.get(pkey)
    if pstats is None:
        return None, None

    canon_stat = normalize_market_family(stat_key)
    field = _resolve_boxscore_field(canon_stat, stat_key)
    if field is None:
        return None, None
    if field in pstats:
        actual = float(pstats[field])
    elif pstats.get("_appeared") == 1.0 and field in {
        "rush_att",
        "rush_yds",
        "rec_yds",
        "receptions",
        "qb_tds",
        "qb_comp",
        "qb_att",
        "qb_yds",
        "qb_ints",
    }:
        actual = 0.0
    else:
        return None, None

    if actual == line:
        return "PUSH", actual
    dir_up = direction.strip().upper()
    if dir_up == "OVER":
        return ("WIN" if actual > line else "LOSS"), actual
    if dir_up == "UNDER":
        return ("WIN" if actual < line else "LOSS"), actual
    return None, actual


def parse_odds_int(text: str) -> int | None:
    """Extract American integer odds (for example -112 or +107) from cell text."""
    m = re.search(r"([+-]\d{3,4})", str(text or ""))
    return int(m.group(1)) if m else None


def load_master_and_w11_csvs(root: Path) -> list[GradedRecord]:
    """Load W1-W11 master CSV and merge any missing decided W11 rows cleanly."""
    master_path = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-23"
        / "season_2026_w1_w11_master_graded_ledger.csv"
    )
    records: list[GradedRecord] = []
    seen_keys: set[str] = set()

    if master_path.exists():
        rel = master_path.relative_to(root).as_posix()
        with master_path.open(encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                out = norm_outcome(row.get("outcome"))
                if out not in {"WIN", "LOSS", "PUSH"}:
                    continue
                wk = int(float(row.get("week") or 0))
                matchup = row.get("matchup") or ""
                entity = row.get("entity") or ""
                mfam = normalize_market_family(
                    row.get("market_family") or "", f"{row.get('direction') or ''} {entity}"
                )
                sel = f"{row.get('direction') or ''} {row.get('line') or ''} {entity}".strip()
                conf = parse_confidence(row.get("confidence"))
                if conf is None:
                    conf = parse_confidence(row.get("model_prob"))
                stake = parse_float(row.get("units_staked"), 0.0)
                pnl = parse_float(row.get("unit_pnl"), 0.0)
                official = str(row.get("is_official_staked", "")).strip().lower() == "true"
                dkey = make_dedupe_key(wk, matchup, entity, mfam, sel)
                if dkey in seen_keys:
                    continue
                seen_keys.add(dkey)
                records.append(
                    GradedRecord(
                        week=wk,
                        slate=row.get("slate") or f"W{wk}",
                        matchup=matchup,
                        entity=entity,
                        market_family=mfam,
                        selection=sel,
                        odds=parse_odds_int(entity),
                        confidence=conf,
                        units_staked=stake,
                        outcome=out,
                        unit_pnl=pnl,
                        is_official_staked=official,
                        source_file=rel,
                    )
                )

    w11_path = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-23"
        / "week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv"
    )
    if w11_path.exists():
        rel = w11_path.relative_to(root).as_posix()
        with w11_path.open(encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                out = norm_outcome(row.get("outcome"))
                if out not in {"WIN", "LOSS", "PUSH"}:
                    continue
                matchup = row.get("matchup") or ""
                entity = row.get("entity_or_player") or "GAME"
                sel = (
                    f"{row.get('selection') or ''} "
                    f"{row.get('direction') or ''} "
                    f"{row.get('line') or ''}"
                ).strip()
                mfam = normalize_market_family(
                    f"{row.get('period_or_scope') or ''} {row.get('market') or ''}", sel
                )
                dkey = make_dedupe_key(11, matchup, entity, mfam, sel)
                if dkey in seen_keys:
                    continue
                seen_keys.add(dkey)
                conf = parse_confidence(row.get("confidence"))
                if conf is None:
                    conf = parse_confidence(row.get("model_prob"))
                stake = parse_float(row.get("units_staked"), 0.0)
                records.append(
                    GradedRecord(
                        week=11,
                        slate=row.get("card_group") or "W11_FORENSIC",
                        matchup=matchup,
                        entity=entity,
                        market_family=mfam,
                        selection=sel,
                        odds=parse_odds_int(sel),
                        confidence=conf,
                        units_staked=stake,
                        outcome=out,
                        unit_pnl=parse_float(row.get("unit_pnl"), 0.0),
                        is_official_staked=stake > 0.0,
                        source_file=rel,
                    )
                )
    return records


def load_settlement_jsons(root: Path, alt_root: Path | None) -> list[GradedRecord]:
    """Load Week 9, Week 11 MNF, and Week 12 Wed/Thanksgiving/Black Friday settlements."""
    records: list[GradedRecord] = []

    def resolve_file(rel: str) -> Path | None:
        p = root / rel
        if p.exists():
            return p
        if alt_root is not None and (alt_root / rel).exists():
            return alt_root / rel
        return None

    # 1. Week 11 MNF CIN@WAS settlement tickets
    mnf11 = resolve_file("data/engine/settlements/week11_mnf_cin_was_2026-11-23_settlement.json")
    if mnf11:
        doc = json.loads(mnf11.read_text(encoding="utf-8", errors="ignore"))
        for t in doc.get("official_play_tickets", []):
            out = norm_outcome(t.get("outcome"))
            if out not in {"WIN", "LOSS", "PUSH"}:
                continue
            sel = str(t.get("selection") or "")
            records.append(
                GradedRecord(
                    week=11,
                    slate="W11_MNF_CIN_WAS",
                    matchup=t.get("matchup") or "CIN@WAS",
                    entity=sel.split(" OVER ")[0].split(" UNDER ")[0].strip() or "CIN@WAS",
                    market_family=normalize_market_family(str(t.get("market") or ""), sel),
                    selection=sel,
                    odds=t.get("american_odds"),
                    confidence=parse_confidence(t.get("confidence")),
                    units_staked=float(t.get("stake_units") or 0.5),
                    outcome=out,
                    unit_pnl=float(t.get("unit_result") or 0.0),
                    is_official_staked=True,
                    source_file="data/engine/settlements/week11_mnf_cin_was_2026-11-23_settlement.json",
                )
            )

    # 2. Week 12 Wed GB@LAR complete settlement
    w12_wed = resolve_file(
        "data/engine/week12_gb_lar_settlement_and_forensic_autopsy_2026_11_25.json"
    )
    if w12_wed:
        doc = json.loads(w12_wed.read_text(encoding="utf-8", errors="ignore"))
        for p in doc.get("graded_singles", []):
            out = norm_outcome(p.get("outcome"))
            if out not in {"WIN", "LOSS", "PUSH"}:
                continue
            records.append(
                GradedRecord(
                    week=12,
                    slate="W12_WED_GB_LAR",
                    matchup="GB@LAR",
                    entity=p.get("athlete") or "GAME",
                    market_family=normalize_market_family(
                        str(p.get("stat_key") or ""), str(p.get("selection") or "")
                    ),
                    selection=str(p.get("selection") or ""),
                    odds=p.get("odds"),
                    confidence=parse_confidence(p.get("confidence")),
                    units_staked=float(p.get("units") or 0.5),
                    outcome=out,
                    unit_pnl=float(p.get("net_units") or 0.0),
                    is_official_staked=True,
                    source_file="data/engine/week12_gb_lar_settlement_and_forensic_autopsy_2026_11_25.json",
                )
            )
        for p in doc.get("graded_parlays", []):
            out = norm_outcome(p.get("outcome"))
            if out not in {"WIN", "LOSS", "PUSH"}:
                continue
            records.append(
                GradedRecord(
                    week=12,
                    slate="W12_WED_GB_LAR",
                    matchup="GB@LAR",
                    entity="PARLAY",
                    market_family="parlay",
                    selection=f"{p.get('anchor_leg', '')} + {p.get('edge_leg', '')}",
                    odds=p.get("combined_american_odds"),
                    confidence=parse_confidence(p.get("confidence")),
                    units_staked=float(p.get("units") or 0.5),
                    outcome=out,
                    unit_pnl=float(p.get("net_units") or 0.0),
                    is_official_staked=True,
                    source_file="data/engine/week12_gb_lar_settlement_and_forensic_autopsy_2026_11_25.json",
                )
            )

    # 3. Week 12 Thanksgiving + Black Friday settlement JSONs
    for rel, slate_lbl in (
        ("data/engine/week12_chi_det_postgame_settlement_2026_11_26.json", "W12_TDAY_CHI_DET"),
        ("data/engine/week12_phi_dal_postgame_settlement_2026_11_26.json", "W12_TDAY_PHI_DAL"),
        ("data/engine/week12_kc_buf_postgame_settlement_2026_11_26.json", "W12_TDAY_KC_BUF"),
        ("data/engine/week12_den_pit_postgame_settlement_2026_11_27.json", "W12_BF_DEN_PIT"),
    ):
        fp = resolve_file(rel)
        if not fp:
            continue
        doc = json.loads(fp.read_text(encoding="utf-8", errors="ignore"))
        matchup = doc.get("matchup") or slate_lbl.replace("_", "@")
        gs = doc.get("graded_surfaces", {})
        for surf_key in (
            "merkle_sniper_card",
            "official_tracked_singles",
            "research_anchor_parlays",
        ):
            plays = (gs.get(surf_key) or {}).get("plays") or []
            for item in plays:
                out = norm_outcome(item.get("status") or item.get("outcome"))
                if out not in {"WIN", "LOSS", "PUSH"}:
                    continue
                is_parlay = surf_key == "research_anchor_parlays"
                sel = (
                    f"{item.get('anchor_leg', '')} + {item.get('edge_leg', '')}"
                    if is_parlay
                    else str(item.get("selection") or "")
                )
                mkt = "parlay" if is_parlay else str(item.get("market") or "")
                ent = "PARLAY" if is_parlay else str(item.get("athlete") or matchup)
                conf = parse_confidence(item.get("confidence"))
                if conf is None:
                    conf = parse_confidence(item.get("p_mean"))
                records.append(
                    GradedRecord(
                        week=12,
                        slate=slate_lbl,
                        matchup=matchup,
                        entity=ent,
                        market_family=normalize_market_family(mkt, sel),
                        selection=sel,
                        odds=item.get("american_odds"),
                        confidence=conf,
                        units_staked=float(item.get("risk_units") or 0.5),
                        outcome=out,
                        unit_pnl=float(item.get("profit_units") or 0.0),
                        is_official_staked=(surf_key != "research_anchor_parlays"),
                        source_file=rel,
                    )
                )

    return records


def parse_week12_personal_card_markdown(md_text: str) -> dict[str, list[dict[str, Any]]]:
    """Parse Week 12 Sunday/MNF 35-play personal confidence card tables."""
    game_lines: list[dict[str, Any]] = []
    props: list[dict[str, Any]] = []
    sgps: list[dict[str, Any]] = []
    parlays: list[dict[str, Any]] = []

    section = ""
    for line in md_text.splitlines():
        if line.startswith("## 1."):
            section = "game_lines"
            continue
        if line.startswith("## 2."):
            section = "props"
            continue
        if line.startswith("## 3."):
            section = "sgps"
            continue
        if line.startswith("## 4."):
            section = "parlays"
            continue
        if line.startswith("## 5."):
            section = ""
            continue

        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if (
            not cells
            or cells[0].startswith("Rank")
            or cells[0].startswith("Parlay")
            or set(cells[0]) <= {"-", ":"}
        ):
            continue

        if section == "game_lines" and len(cells) >= 12 and cells[0].isdigit():
            game_lines.append(
                {
                    "matchup": cells[2].replace("`", ""),
                    "market": cells[3].replace("`", ""),
                    "selection": cells[4].replace("*", "").strip(),
                    "odds": parse_odds_int(cells[5]),
                    "confidence": parse_confidence(cells[10].replace("*", "")),
                    "units": float(cells[11].replace("`", "").replace("u", "")),
                }
            )
        elif section == "props" and len(cells) >= 13 and cells[0].isdigit():
            sel_clean = cells[5].replace("*", "").strip()
            m_sel = re.match(
                r"^(OVER|UNDER)\s+([0-9]+(?:\.[0-9]+)?)\s+([a-z0-9_]+)$",
                sel_clean,
                re.I,
            )
            if not m_sel:
                continue
            props.append(
                {
                    "matchup": cells[2].replace("`", ""),
                    "player": re.sub(r"\s*\([^)]*\)", "", cells[4].replace("`", "")).strip(),
                    "direction": m_sel.group(1).upper(),
                    "line": float(m_sel.group(2)),
                    "stat_key": m_sel.group(3),
                    "selection": sel_clean,
                    "odds": parse_odds_int(cells[6]),
                    "confidence": parse_confidence(cells[11].replace("*", "")),
                    "units": float(cells[12].replace("`", "").replace("u", "")),
                }
            )
        elif section == "sgps" and len(cells) >= 10 and cells[0].isdigit():
            sgps.append(
                {
                    "matchup": cells[2].replace("`", ""),
                    "legs_raw": cells[3],
                    "odds": parse_odds_int(cells[6]),
                    "confidence": parse_confidence(cells[8].replace("*", "")),
                    "units": float(cells[9].replace("`", "").replace("u", "")),
                }
            )
        elif section == "parlays" and len(cells) >= 8 and "ORTHOGONAL" in cells[0]:
            parlays.append(
                {
                    "parlay_id": cells[0].replace("`", ""),
                    "legs_raw": cells[1],
                    "odds": parse_odds_int(cells[4]),
                    "confidence": parse_confidence(cells[6].replace("*", "")),
                    "units": float(cells[7].replace("`", "").replace("u", "")),
                }
            )

    return {"game_lines": game_lines, "props": props, "sgps": sgps, "parlays": parlays}


def grade_week12_personal_card(
    root: Path, espn_w12: dict[str, dict[str, Any]]
) -> list[GradedRecord]:
    """Grade Week 12 Sunday/MNF 35-play personal confidence card using live ESPN boxscores."""
    rel = (
        "docs/predictions/research/2026-11-29/"
        "GARRETT-PERSONAL-WEEK12-CONFIDENCE-CARD-2026-11-29.md"
    )
    fp = root / rel
    if not fp.exists() or not espn_w12:
        return []

    parsed = parse_week12_personal_card_markdown(fp.read_text(encoding="utf-8", errors="ignore"))
    out_records: list[GradedRecord] = []

    for gl in parsed["game_lines"]:
        mkey = norm_matchup(gl["matchup"])
        game = espn_w12.get(mkey)
        if not game:
            continue
        res = grade_game_line(gl["market"], gl["selection"], game)
        if res not in {"WIN", "LOSS", "PUSH"}:
            continue
        out_records.append(
            GradedRecord(
                week=12,
                slate="W12_SUN_MNF_PERSONAL_CARD",
                matchup=mkey,
                entity=gl["selection"],
                market_family=normalize_market_family(gl["market"], gl["selection"]),
                selection=gl["selection"],
                odds=gl["odds"],
                confidence=gl["confidence"],
                units_staked=gl["units"],
                outcome=res,
                unit_pnl=american_pnl(res, gl["odds"], gl["units"]),
                is_official_staked=True,
                source_file=rel,
            )
        )

    for pr in parsed["props"]:
        mkey = norm_matchup(pr["matchup"])
        game = espn_w12.get(mkey)
        if not game:
            continue
        res, _actual = grade_player_prop(
            pr["player"], pr["direction"], pr["line"], pr["stat_key"], game
        )
        if res not in {"WIN", "LOSS", "PUSH"}:
            continue
        out_records.append(
            GradedRecord(
                week=12,
                slate="W12_SUN_MNF_PERSONAL_CARD",
                matchup=mkey,
                entity=pr["player"],
                market_family=normalize_market_family(pr["stat_key"]),
                selection=f"{pr['player']} {pr['selection']}",
                odds=pr["odds"],
                confidence=pr["confidence"],
                units_staked=pr["units"],
                outcome=res,
                unit_pnl=american_pnl(res, pr["odds"], pr["units"]),
                is_official_staked=False,
                source_file=rel,
            )
        )

    leg_rx = re.compile(
        r"`([A-Za-z0-9.\-'\s]+?)\s+([OU])\s+([0-9]+(?:\.[0-9]+)?)\s+([a-z0-9_]+)`",
        re.I,
    )
    for sgp in parsed["sgps"]:
        mkey = norm_matchup(sgp["matchup"])
        game = espn_w12.get(mkey)
        if not game:
            continue
        legs_clean = re.sub(r"\([^)]*\)", "", sgp["legs_raw"])
        expected_legs = len([seg for seg in legs_clean.split("+") if seg.strip()])
        matched_legs = leg_rx.findall(sgp["legs_raw"])
        if expected_legs < 2 or len(matched_legs) != expected_legs:
            continue
        leg_outcomes: list[str] = []
        for pname, ou_ch, line_str, skey in matched_legs:
            direction = "OVER" if ou_ch.upper() == "O" else "UNDER"
            res, _ = grade_player_prop(pname.strip(), direction, float(line_str), skey, game)
            if res is None:
                leg_outcomes = []
                break
            leg_outcomes.append(res)
        if len(leg_outcomes) != expected_legs:
            continue
        sgp_res = (
            "LOSS"
            if "LOSS" in leg_outcomes
            else ("WIN" if all(x == "WIN" for x in leg_outcomes) else "PUSH")
        )
        out_records.append(
            GradedRecord(
                week=12,
                slate="W12_SUN_MNF_PERSONAL_CARD",
                matchup=mkey,
                entity="CORRELATED_SGP",
                market_family="sgp",
                selection=clean_ascii(sgp["legs_raw"].replace("`", "")),
                odds=sgp["odds"],
                confidence=sgp["confidence"],
                units_staked=sgp["units"],
                outcome=sgp_res,
                unit_pnl=american_pnl(sgp_res, sgp["odds"], sgp["units"]),
                is_official_staked=False,
                source_file=rel,
            )
        )

    ortho_rx = re.compile(
        r"([A-Z]{2,3}@[A-Z]{2,3})\s+([A-Za-z0-9.\-'\s]+?)\s+([OU])\s+([0-9]+(?:\.[0-9]+)?)\s+([a-z0-9_]+)",
        re.I,
    )
    for par in parsed["parlays"]:
        legs_clean = re.sub(r"\([^)]*\)", "", par["legs_raw"])
        expected_legs = len([seg for seg in legs_clean.split("+") if seg.strip()])
        matched_legs = ortho_rx.findall(par["legs_raw"])
        if expected_legs < 2 or len(matched_legs) != expected_legs:
            continue
        leg_outcomes = []
        for raw_m, pname, ou_ch, line_str, skey in matched_legs:
            game = espn_w12.get(norm_matchup(raw_m))
            if not game:
                leg_outcomes = []
                break
            direction = "OVER" if ou_ch.upper() == "O" else "UNDER"
            res, _ = grade_player_prop(pname.strip(), direction, float(line_str), skey, game)
            if res is None:
                leg_outcomes = []
                break
            leg_outcomes.append(res)
        if len(leg_outcomes) != expected_legs:
            continue
        par_res = (
            "LOSS"
            if "LOSS" in leg_outcomes
            else ("WIN" if all(x == "WIN" for x in leg_outcomes) else "PUSH")
        )
        out_records.append(
            GradedRecord(
                week=12,
                slate="W12_SUN_MNF_PERSONAL_CARD",
                matchup="MULTI_GAME",
                entity=par["parlay_id"],
                market_family="parlay",
                selection=clean_ascii(par["legs_raw"].replace("`", "")),
                odds=par["odds"],
                confidence=par["confidence"],
                units_staked=par["units"],
                outcome=par_res,
                unit_pnl=american_pnl(par_res, par["odds"], par["units"]),
                is_official_staked=False,
                source_file=rel,
            )
        )

    return out_records


def grade_week13_tnf_card(root: Path, espn_w13: dict[str, dict[str, Any]]) -> list[GradedRecord]:
    """Grade Week 13 TNF KC@LAR red-teamed personal bet sheet + observed under-sweep."""
    rel = (
        "docs/predictions/research/2026-12-03/"
        "TNF-KC-AT-LA-W13-UPGRADED-360-DEEP-RESEARCH-AND-BET-SHEET-2026-12-03.md"
    )
    fp = root / rel
    game = espn_w13.get("KC@LAR")
    records: list[GradedRecord] = []
    if not fp.exists() or not game:
        return records

    in_sec3 = False
    is_tier1 = True
    for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("## 3."):
            in_sec3 = True
            continue
        if line.startswith("## 4."):
            break
        if not in_sec3:
            continue
        if line.startswith("### Tier 1"):
            is_tier1 = True
            continue
        if line.startswith("### Tier 2"):
            is_tier1 = False
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 8 or not cells[0].isdigit():
            continue
        cat = cells[1].replace("`", "").strip()
        raw_sel = (
            cells[2].replace("*", "").replace("_(or Rush+Rec OVER 42.5 `-114`)_", "").strip()
        )
        sel = clean_ascii(raw_sel)
        odds = parse_odds_int(cells[3])
        conf_m = re.search(r"([0-9]{2})/100", cells[6])
        conf = float(conf_m.group(1)) if conf_m else None
        if conf is None:
            prob_m = re.search(r"->\s*(0\.[0-9]+)", cells[4])
            conf = round(float(prob_m.group(1)) * 100.0, 2) if prob_m else None
        unit_m = re.search(r"([0-9]+(?:\.[0-9]+)?)u", cells[7])
        units = float(unit_m.group(1)) if unit_m else 0.5

        res: str | None = None
        entity = sel
        if cat == "Game Lines":
            mkt = "MONEYLINE" if "moneyline" in sel.lower() else "SPREAD"
            res = grade_game_line(mkt, sel, game)
        else:
            prop_rx = (
                r"^(.+?)\s+(Pass TDs|Rush Yds|Rec Yds|Kicking Pts|Solo Tackles)"
                r"\s+(OVER|UNDER)\s+([0-9]+(?:\.[0-9]+)?)"
            )
            m_prop = re.match(prop_rx, sel, re.I)
            if m_prop:
                entity = m_prop.group(1).strip()
                res, _ = grade_player_prop(
                    entity,
                    m_prop.group(3).upper(),
                    float(m_prop.group(4)),
                    m_prop.group(2),
                    game,
                )
        if res not in {"WIN", "LOSS", "PUSH"}:
            continue
        records.append(
            GradedRecord(
                week=13,
                slate="W13_TNF_KC_LAR_REDTEAM",
                matchup="KC@LAR",
                entity=entity,
                market_family=normalize_market_family(cat, sel),
                selection=sel,
                odds=odds,
                confidence=conf,
                units_staked=units,
                outcome=res,
                unit_pnl=american_pnl(res, odds, units),
                is_official_staked=is_tier1,
                source_file=rel,
            )
        )
    return records


def summarize_bucket_records(recs: Sequence[GradedRecord]) -> dict[str, Any]:
    """Compute tier 10-pt, confidence threshold, market, and week tables."""
    decided_recs = [r for r in recs if r.outcome in {"WIN", "LOSS", "PUSH"}]
    w_tot = sum(1 for r in decided_recs if r.outcome == "WIN")
    l_tot = sum(1 for r in decided_recs if r.outcome == "LOSS")
    p_tot = sum(1 for r in decided_recs if r.outcome == "PUSH")
    dec = w_tot + l_tot
    net_u = round(sum(r.unit_pnl for r in decided_recs), 2)

    def agg_group(items: Iterable[GradedRecord]) -> dict[str, Any]:
        lst = list(items)
        w = sum(1 for r in lst if r.outcome == "WIN")
        losses = sum(1 for r in lst if r.outcome == "LOSS")
        p = sum(1 for r in lst if r.outcome == "PUSH")
        d = w + losses
        u = round(sum(r.unit_pnl for r in lst), 2)
        confs = [r.confidence for r in lst if r.confidence is not None]
        avg_c = round(sum(confs) / len(confs), 1) if confs else None
        return {
            "count": len(lst),
            "wins": w,
            "losses": losses,
            "pushes": p,
            "decided": d,
            "hit_rate": round(w / d, 4) if d else None,
            "net_units": u,
            "avg_confidence": avg_c,
        }

    def band_key(c: float | None) -> str:
        if c is None:
            return "unscored"
        if c < 50:
            return "<50"
        if c < 60:
            return "50-59"
        if c < 70:
            return "60-69"
        if c < 80:
            return "70-79"
        if c < 90:
            return "80-89"
        return "90-100"

    by_band_map: dict[str, list[GradedRecord]] = defaultdict(list)
    by_mkt_map: dict[str, list[GradedRecord]] = defaultdict(list)
    by_wk_map: dict[int, list[GradedRecord]] = defaultdict(list)
    for r in decided_recs:
        by_band_map[band_key(r.confidence)].append(r)
        by_mkt_map[r.market_family].append(r)
        by_wk_map[r.week].append(r)

    bands_out = {
        k: agg_group(by_band_map[k])
        for k in ("<50", "50-59", "60-69", "70-79", "80-89", "90-100", "unscored")
        if k in by_band_map
    }
    thresholds_out = {
        f">={th}": agg_group(
            [r for r in decided_recs if r.confidence is not None and r.confidence >= th]
        )
        for th in (60, 65, 70, 75, 80)
    }
    markets_out = {
        m: agg_group(lst)
        for m, lst in sorted(by_mkt_map.items(), key=lambda kv: len(kv[1]), reverse=True)
    }
    weeks_out = {
        f"W{wk}": agg_group(lst)
        for wk, lst in sorted(by_wk_map.items())
    }

    return {
        "total": len(decided_recs),
        "wins": w_tot,
        "losses": l_tot,
        "pushes": p_tot,
        "decided": dec,
        "hit_rate": round(w_tot / dec, 4) if dec else None,
        "net_units": net_u,
        "by_confidence_tier_10pt": bands_out,
        "by_confidence_threshold": thresholds_out,
        "by_market_family": markets_out,
        "by_week": weeks_out,
    }


def reconcile_all(
    root: Path = REPO_ROOT,
    alt_root: Path | None = None,
    grade_espn: bool = False,
) -> dict[str, Any]:
    """Reconcile and optionally live-grade all CLI cards and settlements into one ledger."""
    candidates: list[GradedRecord] = []
    candidates.extend(load_master_and_w11_csvs(root))
    candidates.extend(
        load_settlement_jsons(root, alt_root if alt_root and alt_root.exists() else None)
    )

    espn_w12: dict[str, dict[str, Any]] = {}
    espn_w13: dict[str, dict[str, Any]] = {}
    if grade_espn:
        espn_w12 = fetch_espn_week_boxscores(2026, 12)
        espn_w13 = fetch_espn_week_boxscores(2026, 13)
        w12_recs = grade_week12_personal_card(root, espn_w12)
        w13_recs = grade_week13_tnf_card(root, espn_w13)
        if not w12_recs or not w13_recs:
            raise RuntimeError(
                f"Incomplete ESPN live grading coverage: w12={len(w12_recs)}, w13={len(w13_recs)}"
            )
        candidates.extend(w12_recs)
        candidates.extend(w13_recs)

    deduped: list[GradedRecord] = []
    seen: set[str] = set()
    for rec in candidates:
        dkey = make_dedupe_key(
            rec.week, rec.matchup, rec.entity, rec.market_family, rec.selection
        )
        if dkey in seen:
            continue
        seen.add(dkey)
        deduped.append(rec)

    official_recs = [r for r in deduped if r.is_official_staked]
    newly_graded = [
        r.to_dict()
        for r in deduped
        if r.slate in {"W12_SUN_MNF_PERSONAL_CARD", "W13_TNF_KC_LAR_REDTEAM"}
    ]

    newly_slates = {"W12_SUN_MNF_PERSONAL_CARD", "W13_TNF_KC_LAR_REDTEAM"}
    payload: dict[str, Any] = {
        "schema": "gse-cli-unified-graded-ledger-v1",
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "espn_live_graded": bool(grade_espn),
        "all_cli_graded": summarize_bucket_records(deduped),
        "official_staked_only": summarize_bucket_records(official_recs),
        "newly_graded_w12_sun_and_w13_tnf": {
            "count": len(newly_graded),
            "summary": summarize_bucket_records(
                [r for r in deduped if r.slate in newly_slates]
            ),
            "plays": newly_graded,
        },
        "records": [r.to_dict() for r in deduped],
    }
    canonical = json.dumps(
        payload, sort_keys=True, ensure_ascii=True, separators=(",", ":")
    ).encode("ascii")
    payload["artifact_sha256"] = hashlib.sha256(canonical).hexdigest()
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for unified CLI pick reconciliation and ESPN grading."""
    parser = argparse.ArgumentParser(description="Reconcile and grade all GSE CLI picks.")
    parser.add_argument(
        "--grade-espn",
        action="store_true",
        help="Grade ungraded W12/W13 cards vs ESPN.",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output JSON path.")
    args = parser.parse_args(argv)

    if not args.grade_espn and args.out.resolve() == DEFAULT_OUT.resolve():
        print(
            "Refusing to overwrite committed ledger in offline mode; "
            "pass --grade-espn or an explicit --out path.",
            file=sys.stderr,
        )
        return 2

    ledger = reconcile_all(REPO_ROOT, grade_espn=args.grade_espn)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(ledger, indent=2, ensure_ascii=True) + "\n",
        encoding="ascii",
        newline="\n",
    )

    all_s = ledger["all_cli_graded"]
    off_s = ledger["official_staked_only"]
    print(
        f"[cli-reconcile] total={all_s['total']} "
        f"({all_s['wins']}-{all_s['losses']}-{all_s['pushes']}, "
        f"{all_s['net_units']:+.2f}u) | official={off_s['total']} "
        f"({off_s['wins']}-{off_s['losses']}-{off_s['pushes']}, {off_s['net_units']:+.2f}u) "
        f"| newly_graded_w12_w13={ledger['newly_graded_w12_sun_and_w13_tnf']['count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
