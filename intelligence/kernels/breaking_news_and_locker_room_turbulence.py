#!/usr/bin/env python3
"""
Live NFL Breaking News, Transactions & Locker-Room Turbulence Kernel.

Pulls zero-auth live ESPN NFL transactions and team news feeds across all 32 teams
(with clean disk cache fallback when offline) and scores midweek disruptions:
  - QB1_RELEASED_OR_CUT_MIDWEEK (+0.55)
  - QB1_BENCHED_TRANSITION (+0.25)
  - COACHING_LOCKER_ROOM_TURBULENCE (+0.35)
  - SHORT_WEEK_COMPOUNDING (+0.15 when base shock > 0 on Thu/Fri kickoffs)

Outputs bounded, situationally conditioned simulation priors (EPA penalty,
sack/INT multipliers, conformal CQR interval widening, and Stage 5
block_backing_turbulent_team circuit breaker when severity == CRITICAL).
"""
from __future__ import annotations

import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Sequence
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_PATH = REPO_ROOT / "data" / "live" / "current_breaking_news_turbulence.json"

TEAM_TO_ESPN_ID: dict[str, int] = {
    "ARI": 22,
    "ATL": 1,
    "BAL": 33,
    "BUF": 2,
    "CAR": 29,
    "CHI": 3,
    "CIN": 4,
    "CLE": 5,
    "DAL": 6,
    "DEN": 7,
    "DET": 8,
    "GB": 9,
    "HOU": 34,
    "IND": 11,
    "JAX": 30,
    "KC": 12,
    "LV": 13,
    "LAC": 24,
    "LAR": 14,
    "LA": 14,
    "MIA": 15,
    "MIN": 16,
    "NE": 17,
    "NO": 18,
    "NYG": 19,
    "NYJ": 20,
    "PHI": 21,
    "PIT": 23,
    "SF": 25,
    "SEA": 26,
    "TB": 27,
    "TEN": 10,
    "WAS": 28,
    "WSH": 28,
}

ESPN_TRANSACTIONS_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/transactions?limit=60"
ESPN_TEAM_NEWS_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?team={team_id}&limit=10"

_QB_RELEASE_TX_RE = re.compile(
    r"(?:released|waived|cut)\s+qb\s+([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,2})(?=\s+(?:from|and)\b|[.,;:]|$)",
    re.IGNORECASE,
)
_QB_RELEASE_HEADLINE_RE = re.compile(
    r"(?:released|cut|parts?\s+ways|waived).*(?:quarterback|\bqb\b)|"
    r"(?:quarterback|\bqb\b).*(?:released|cut|parts?\s+ways|waived)",
    re.IGNORECASE,
)
_QB_BENCH_RE = re.compile(
    r"\b(?:bench|benched|benching)\b|"
    r"(?:named|names|turn(?:s|ed|ing)?\s+to|starting)\s+.*(?:quarterback|\bqb\b|starter)",
    re.IGNORECASE,
)
_LOCKER_ROOM_RE = re.compile(
    r"\b(?:accusations|defends?\s+himself|fallout|mcafee|podcast|fired|dismissed|"
    r"locker\s+room|rift|mutiny|blasts?\s+coach|criticizes?\s+coach|comments?\s+on|controversy)\b",
    re.IGNORECASE,
)

_TEAM_CACHE: dict[str, dict[str, Any]] = {}
_TX_LIST_CACHE: list[dict[str, Any]] | None = None


def _canon_team(team: str) -> str:
    t = str(team or "").strip().upper()
    if t == "LA":
        return "LAR"
    if t == "WSH":
        return "WAS"
    return t


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def is_short_week_kickoff(kickoff_utc: str | None) -> bool:
    """Return True if kickoff falls on Thursday (weekday 3) or Friday (weekday 4) US/Eastern."""
    dt = _parse_iso_utc(kickoff_utc)
    if dt is None:
        return False
    et = dt.astimezone(ZoneInfo("America/New_York"))
    return et.weekday() in (3, 4)


def _fetch_json(url: str, timeout: float = 8.0) -> dict[str, Any] | None:
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-BreakingNewsRadar/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _load_cached_snapshot() -> dict[str, Any]:
    if not CACHE_PATH.is_file():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _is_within_window(raw_ts: str | None, ref_utc: datetime, max_days: int = 7) -> bool:
    if not raw_ts:
        return True
    dt = _parse_iso_utc(raw_ts)
    if dt is None:
        return True
    delta = ref_utc - dt
    return timedelta(days=-1) <= delta <= timedelta(days=max_days)


def _clean_ascii(text: str) -> str:
    return text.encode("ascii", "ignore").decode("ascii").strip()


def score_team_turbulence_signals(
    team: str,
    transactions: Sequence[dict[str, Any]],
    headlines: Sequence[dict[str, Any]],
    *,
    kickoff_utc: str | None = None,
    as_of_utc: datetime | None = None,
) -> dict[str, Any]:
    """Pure, generalizable 32-team turbulence classifier over transactions & headlines."""
    tm = _canon_team(team)
    ref_dt = as_of_utc or datetime.now(timezone.utc)

    raw_score = 0.0
    flags: list[str] = []
    released_players: list[dict[str, str]] = []
    matched_tx: list[str] = []
    matched_headlines: list[str] = []
    qb_released_hit = False
    qb_bench_hit = False
    locker_room_hit = False

    for tx in transactions:
        tx_team = _canon_team(
            str((tx.get("team") or {}).get("abbreviation") or tx.get("team_abbr") or "")
        )
        if tx_team and tx_team != tm:
            continue
        ts_val = tx.get("date") or tx.get("timestamp")
        if not _is_within_window(str(ts_val) if ts_val else None, ref_dt):
            continue
        desc = _clean_ascii(str(tx.get("description") or tx.get("text") or ""))
        if not desc:
            continue
        if "practice squad" in desc.lower():
            continue
        m = _QB_RELEASE_TX_RE.search(desc)
        if m:
            qb_released_hit = True
            matched_tx.append(desc[:180])
            player_name = _clean_ascii(m.group(1)).rstrip(".,;:")
            if player_name and not any(r["name"].lower() == player_name.lower() for r in released_players):
                released_players.append(
                    {
                        "name": player_name,
                        "team": tm,
                        "position": "QB",
                        "status": "RELEASED_MIDWEEK",
                    }
                )

    for h in headlines:
        ts_val = h.get("published") or h.get("date")
        if not _is_within_window(str(ts_val) if ts_val else None, ref_dt):
            continue
        title = _clean_ascii(str(h.get("headline") or h.get("title") or ""))
        desc = _clean_ascii(str(h.get("description") or h.get("summary") or ""))
        combined = f"{title} {desc}".strip()
        if not combined:
            continue
        hit = False
        if _QB_RELEASE_HEADLINE_RE.search(combined):
            qb_released_hit = True
            hit = True
        if _QB_BENCH_RE.search(combined):
            qb_bench_hit = True
            hit = True
        if _LOCKER_ROOM_RE.search(combined):
            locker_room_hit = True
            hit = True
        if hit and title:
            matched_headlines.append(title[:160])

    if qb_released_hit:
        raw_score += 0.55
        flags.append("QB1_RELEASED_OR_CUT_MIDWEEK")
    if qb_bench_hit:
        raw_score += 0.25
        flags.append("QB1_BENCHED_TRANSITION")
    if locker_room_hit:
        raw_score += 0.35
        flags.append("COACHING_LOCKER_ROOM_TURBULENCE")
    if raw_score > 0.0 and is_short_week_kickoff(kickoff_utc):
        raw_score += 0.15
        flags.append("SHORT_WEEK_COMPOUNDING")

    score = min(1.0, round(raw_score, 4))
    severity = "CRITICAL" if score >= 0.70 else ("ELEVATED" if score >= 0.35 else "NORMAL")
    off_epa_penalty = round(-0.085 * score, 4) if score > 0.0 else 0.0
    sack_rate_mult_delta = round(0.16 * score, 4) if score > 0.0 else 0.0
    int_rate_mult_delta = round(0.18 * score, 4) if score > 0.0 else 0.0
    cqr_interval_width_mult = round(1.0 + 0.22 * score, 4)
    block_backing = bool(score >= 0.70)

    brief_parts: list[str] = []
    if released_players:
        names = ", ".join(r["name"] for r in released_players)
        brief_parts.append(f"{tm} released midweek QB(s): {names}.")
    elif matched_tx:
        brief_parts.append(f"{tm} transaction alert: {matched_tx[0]}")
    if matched_headlines:
        brief_parts.append(f"{tm} news: {'; '.join(matched_headlines[:2])}.")
    if block_backing:
        brief_parts.append(
            f"Severity CRITICAL (score={score:.2f}): apply offense EPA penalty {off_epa_penalty:+.4f}, "
            f"widen CQR {cqr_interval_width_mult:.2f}x, and block backing {tm}."
        )
    live_context_brief = _clean_ascii(" ".join(brief_parts)) or f"{tm} breaking news status NORMAL."

    return {
        "schema": "gse.team_turbulence_signal.v1",
        "team": tm,
        "turbulence_score": score,
        "severity": severity,
        "flags": flags,
        "released_players": released_players,
        "matched_transactions": matched_tx[:5],
        "matched_headlines": matched_headlines[:5],
        "off_epa_penalty": off_epa_penalty,
        "sack_rate_mult_delta": sack_rate_mult_delta,
        "int_rate_mult_delta": int_rate_mult_delta,
        "cqr_interval_width_mult": cqr_interval_width_mult,
        "block_backing_turbulent_team": block_backing,
        "live_context_brief": live_context_brief,
    }


def _get_live_transactions(*, fetch_live: bool = True) -> list[dict[str, Any]]:
    global _TX_LIST_CACHE
    if _TX_LIST_CACHE is not None:
        return _TX_LIST_CACHE
    if fetch_live:
        data = _fetch_json(ESPN_TRANSACTIONS_URL, timeout=8.0)
        if data and isinstance(data.get("transactions"), list):
            _TX_LIST_CACHE = list(data["transactions"])
            return _TX_LIST_CACHE
    cached = _load_cached_snapshot()
    tx_cached = cached.get("transactions")
    return list(tx_cached) if isinstance(tx_cached, list) else []


def _get_live_team_headlines(team: str, *, fetch_live: bool = True) -> list[dict[str, Any]]:
    tm = _canon_team(team)
    espn_id = TEAM_TO_ESPN_ID.get(tm)
    if fetch_live and espn_id is not None:
        data = _fetch_json(ESPN_TEAM_NEWS_URL.format(team_id=espn_id), timeout=8.0)
        if data and isinstance(data.get("articles"), list):
            return list(data["articles"])
    cached = _load_cached_snapshot()
    team_news = ((cached.get("teams") or {}).get(tm) or {}).get("matched_headlines") or []
    return [{"headline": h} for h in team_news]


def evaluate_team_breaking_news_and_turbulence(
    team: str,
    *,
    kickoff_utc: str | None = None,
    fetch_live: bool = True,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Evaluate breaking news & locker-room turbulence for a single NFL club."""
    tm = _canon_team(team)
    cache_key = f"{tm}|{kickoff_utc or ''}|{int(fetch_live)}"
    if use_cache and cache_key in _TEAM_CACHE:
        return _TEAM_CACHE[cache_key]

    txs = _get_live_transactions(fetch_live=fetch_live)
    headlines = _get_live_team_headlines(tm, fetch_live=fetch_live)
    res = score_team_turbulence_signals(tm, txs, headlines, kickoff_utc=kickoff_utc)
    if use_cache:
        _TEAM_CACHE[cache_key] = res
    return res


def evaluate_matchup_breaking_news_and_turbulence(
    away: str,
    home: str,
    *,
    kickoff_utc: str | None = None,
    fetch_live: bool = True,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Evaluate breaking news & locker-room turbulence across both teams in a matchup."""
    aw = _canon_team(away)
    hm = _canon_team(home)
    aw_res = evaluate_team_breaking_news_and_turbulence(
        aw, kickoff_utc=kickoff_utc, fetch_live=fetch_live, use_cache=use_cache
    )
    hm_res = evaluate_team_breaking_news_and_turbulence(
        hm, kickoff_utc=kickoff_utc, fetch_live=fetch_live, use_cache=use_cache
    )
    briefs = [b for b in (aw_res.get("live_context_brief"), hm_res.get("live_context_brief")) if b]
    return {
        "schema": "gse.breaking_news_turbulence.v1",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "matchup": f"{aw} @ {hm}",
        "away": aw_res,
        "home": hm_res,
        "any_critical": bool(
            aw_res["block_backing_turbulent_team"] or hm_res["block_backing_turbulent_team"]
        ),
        "combined_brief": _clean_ascii(" | ".join(briefs)),
    }


def scan_active_slate_breaking_news(
    *,
    write_disk: bool = True,
    upload_cloud: bool = False,
) -> dict[str, Any]:
    """Scan upcoming scoreboard teams for midweek breaking news / turbulence."""
    sb = _fetch_json(
        "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard", timeout=8.0
    ) or {}
    txs = _get_live_transactions(fetch_live=True)
    teams_checked: dict[str, str | None] = {}
    for ev in sb.get("events") or []:
        ko = ev.get("date")
        comp = (ev.get("competitions") or [{}])[0]
        for c in comp.get("competitors") or []:
            ab = _canon_team(str((c.get("team") or {}).get("abbreviation") or ""))
            if ab:
                teams_checked[ab] = str(ko) if ko else None

    if not teams_checked:
        for tm in sorted(set(TEAM_TO_ESPN_ID)):
            if tm not in {"LA", "WSH"}:
                teams_checked[tm] = None

    team_results: dict[str, Any] = {}
    critical_teams: list[str] = []
    elevated_teams: list[str] = []
    for tm, ko in sorted(teams_checked.items()):
        sig = score_team_turbulence_signals(
            tm, txs, _get_live_team_headlines(tm, fetch_live=True), kickoff_utc=ko
        )
        team_results[tm] = sig
        if sig["severity"] == "CRITICAL":
            critical_teams.append(tm)
        elif sig["severity"] == "ELEVATED":
            elevated_teams.append(tm)

    bundle: dict[str, Any] = {
        "schema": "gse.slate_breaking_news_turbulence.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "teams_scanned": len(team_results),
        "critical_teams": critical_teams,
        "elevated_teams": elevated_teams,
        "teams": team_results,
    }
    if write_disk:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(bundle, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
        if upload_cloud:
            try:
                from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud

                bundle["cloud_bus"] = publish_artifact_to_cloud(
                    CACHE_PATH, "current_breaking_news_turbulence.json"
                )
            except Exception as exc:
                bundle["cloud_bus"] = {"ok": False, "error": str(exc)}
    return bundle
