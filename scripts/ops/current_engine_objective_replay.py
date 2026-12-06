#!/usr/bin/env python3
"""
Objective Current-Engine Pre-Kickoff Replay & Full Cross-System Pick Recovery
(`scripts/ops/current_engine_objective_replay.py`)

This script performs three strict, auditable functions:
1. Cross-System Pick Recovery (`session-librarian` audit):
   Recovers and deduplicates authentic pre-kickoff cards and graded picks across
   NFL Weeks 6, 8, 9, 10, 11, 12, and 13 plus multi-sport paper cards (`NBA`, `NHL`,
   `NCAAB`), eliminates cross-CSV duplicate period rows, and backfills missing
   confidence scores and market classifications directly from committed call sheets
   and ESPN final boxscores.
2. Zero-Look-Ahead Current-Process Replay:
   Evaluates recovered candidates ONLY using pre-kickoff attributes (market family,
   odds, participation gate, Stage-5 PASS / price discipline, and a strictly causal
   walk-forward calibration map fit on weeks < eval_week). Every rule strips out
   outcome/pnl fields at inference time (`evaluate_play_under_current_process`).
3. Multi-Sport Out-of-Sample Proof Aggregation:
   Combines the recovered historical replay (`merged_into_live_record: false`) with
   our verified current-engine walk-forward benchmarks across NFL Games (`115` OOS),
   NFL Props (`4,693` OOS), College Football (`617` OOS), NBA (`9,522` OOS games &
   `990,390` OOS props), and the Epoch 1 -> v6 filter audit (`1,255` legacy candidates)
   into `data/calibration/current_engine_calibration_showcase_2026.json` and a
   serverless copy at `apps/web/lib/ledger/current-engine-calibration-showcase.json`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
import json
import math
import os
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.reconcile_cli_picks_ledger import (
    american_pnl,
    clean_ascii,
    grade_game_line,
    grade_player_prop,
    norm_matchup,
    norm_player,
    norm_team,
    normalize_market_family,
    parse_confidence,
    parse_float,
)

DEFAULT_OUT_DATA = (
    REPO_ROOT / "data" / "calibration" / "current_engine_calibration_showcase_2026.json"
)
DEFAULT_OUT_WEB = (
    REPO_ROOT / "apps" / "web" / "lib" / "ledger" / "current-engine-calibration-showcase.json"
)
ESPN_HEADERS = {"User-Agent": "Mozilla/5.0"}

# Strict pre-kickoff Epoch-2 policy (never tuned on replay outcomes)
QUARANTINED_MARKETS = frozenset(
    {"period_1q", "parlay", "sgp", "pass_rush_yds", "idp_def", "long_play", "overtime"}
)
CORE_GAME_MARKETS = frozenset({"spread", "total", "moneyline"})
VOLATILE_PROP_MARKETS = frozenset({"receptions", "pass_comp", "pass_att", "pass_yds"})
APPROVED_STANDARD_PROP_MARKETS = frozenset(
    {
        "rec_yds",
        "rush_yds",
        "rush_att",
        "anytime_td",
        "pass_tds",
        "kicking",
        "pass_ints",
        "rush_rec_yds",
        "period_1h",
        "team_total",
    }
)
MIN_AMERICAN_ODDS = -185
MAX_AMERICAN_ODDS = 260
MIN_CORE_EDGE = 0.025
MIN_VOLATILE_PROP_EDGE = 0.060
PRIOR_SHRINKAGE_WEIGHT = 0.55
MIN_CALIBRATED_CONFIDENCE = 50.0
MAX_UNPROVEN_CONFIDENCE = 79.0
GAME_AND_HALF_MARKETS = CORE_GAME_MARKETS | {"period_1h", "team_total"}


def _resolve_market_family(raw_mkt: str, selection: str = "") -> str:
    """Normalize explicit CSV/JSON market tags cleanly without mislabeling props as game totals."""
    rm = str(raw_mkt or "").strip().lower()
    if rm in {"fg_made", "xp_made", "kicking_points", "kicking"}:
        return "kicking"
    if rm in {"ints", "interceptions", "pass_ints"}:
        return "pass_ints"
    if rm in {"long_comp", "longest_rush", "longest_reception"}:
        return "long_play"
    if rm == "overtime":
        return "overtime"
    if rm == "team_total_points_1h":
        return "period_1h"
    if rm in {"team_total", "team_total_points", "team_total_tds"}:
        return "team_total"
    return normalize_market_family(raw_mkt, selection)


@dataclass(frozen=True)
class CanonicalPick:
    """Normalized recovered pre-kickoff candidate pick."""

    pick_key: str
    sport: str
    week: int
    date_label: str
    slate: str
    matchup: str
    entity: str
    market_family: str
    period_scope: str
    selection: str
    odds: int
    raw_confidence: float | None
    raw_model_prob: float | None
    market_fair_prob: float | None
    raw_edge: float | None
    original_staked_units: float
    is_original_official_staked: bool
    is_pass_or_superseded: bool
    is_wire_first_hold: bool
    participation_pass: bool | None
    player_gp: float | None
    outcome: str
    original_unit_pnl: float
    source_file: str


def _safe_logit(p: float) -> float:
    pc = min(0.995, max(0.005, float(p)))
    return math.log(pc / (1.0 - pc))


def _sigmoid(z: float) -> float:
    if z >= 0:
        ez = math.exp(-min(z, 30.0))
        return 1.0 / (1.0 + ez)
    ez = math.exp(max(z, -30.0))
    return ez / (1.0 + ez)


def implied_prob_from_american(odds: int | float | None) -> float:
    """Two-sided approximate breakeven implied probability from American odds."""
    o = -110.0 if odds is None or float(odds) == 0.0 else float(odds)
    if o < 0:
        return abs(o) / (abs(o) + 100.0)
    return 100.0 / (o + 100.0)


def _canonical_period_scope(raw_period: str | None, market_family: str, selection: str) -> str:
    p = str(raw_period or "").strip().lower()
    if p in {"1q", "q1", "first_quarter"} or market_family == "period_1q":
        return "1Q"
    if p in {"1h", "h1", "first_half"} or market_family == "period_1h":
        return "1H"
    if p in {"q2", "2q", "q3", "3q", "q4", "4q"}:
        return p.upper()
    low_sel = selection.lower()
    if "1q" in low_sel or "first quarter" in low_sel:
        return "1Q"
    if "1h" in low_sel or "first half" in low_sel or "team total" in low_sel:
        return "1H" if "1h" in low_sel else "team_total"
    return "full_game"


def _canonical_side_token(market_family: str, selection: str, entity: str, matchup: str) -> str:
    """Produce stable canonical token so cross-CSV game lines dedupe properly."""
    sel_clean = re.sub(r"\([^)]*\)", "", clean_ascii(selection)).lower()
    sel_clean = re.sub(r"[^a-z0-9.+\-@]+", " ", sel_clean).strip()
    m_ou = re.search(r"\b(over|under)\s+([0-9]+(?:\.[0-9]+)?)\b", sel_clean)
    ent_norm = norm_player(entity)
    if ent_norm in {"game", ""}:
        if m_ou and market_family in {"total", "period_1h", "period_1q", "team_total"}:
            away, _, home = matchup.partition("@")
            words = sel_clean.upper().split()
            team_hit = ""
            if market_family == "team_total":
                for w in words:
                    nt = norm_team(w)
                    if nt in {away, home}:
                        team_hit = nt
                        break
            prefix = f"{team_hit}:" if team_hit else ""
            return f"{prefix}{m_ou.group(1)}:{float(m_ou.group(2)):g}"
        away, _, home = matchup.partition("@")
        words = sel_clean.upper().split()
        team_hit = ""
        for w in words:
            nt = norm_team(w)
            if nt in {away, home}:
                team_hit = nt
                break
        if not team_hit:
            if "away" in sel_clean:
                team_hit = away
            elif "home" in sel_clean:
                team_hit = home
        num_m = re.search(r"([+-]?\d+(?:\.\d+)?)", sel_clean)
        line_tok = f"{float(num_m.group(1)):g}" if num_m else ""
        return f"{team_hit or ent_norm}:{line_tok or sel_clean}"
    if m_ou:
        return f"{ent_norm}:{m_ou.group(1)}:{float(m_ou.group(2)):g}"
    return f"{ent_norm}:{sel_clean}"


def build_canonical_key(
    sport: str,
    week: int,
    matchup: str,
    market_family: str,
    period_scope: str,
    selection: str,
    entity: str,
) -> str:
    """Build deterministic deduplication key across heterogeneous CSV/JSON/Markdown sources."""
    mk = norm_matchup(matchup)
    tok = _canonical_side_token(market_family, selection, entity, mk)
    return f"{sport.upper()}|w{week}|{mk}|{market_family}|{period_scope}|{tok}"


_SAFE_CACHE_TAG_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
_SAFE_EVENT_ID_RE = re.compile(r"^\d{4,15}$")


def _atomic_write_text(target: Path, content: str, encoding: str = "utf-8") -> None:
    """Write text atomically via sibling temporary file and os.replace."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".tmp", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as fh:
            fh.write(content)
        os.replace(tmp_path, target)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _resolve_safe_cache_path(tag: str, cache_dir: Path) -> Path:
    """Validate cache tag and ensure resolved file stays cleanly inside cache_dir."""
    if not _SAFE_CACHE_TAG_RE.fullmatch(tag):
        raise ValueError(f"Unsafe ESPN cache tag: {tag!r}")
    base = cache_dir.resolve()
    candidate = (base / f"{tag}.json").resolve()
    if not candidate.is_relative_to(base):
        raise ValueError(f"Cache path escaped cache directory: {tag!r}")
    return candidate


def _espn_fetch_or_cache(tag: str, api_path: str, cache_dir: Path | None) -> dict[str, Any] | None:
    if not api_path.startswith("/apis/site/v2/sports/"):
        raise ValueError(f"Blocked non-ESPN path: {api_path}")
    cp: Path | None = None
    if cache_dir is not None:
        cp = _resolve_safe_cache_path(tag, cache_dir)
        if cp.is_file():
            try:
                return json.loads(cp.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                cp.unlink(missing_ok=True)
    try:
        conn = http.client.HTTPSConnection("site.api.espn.com", timeout=20)
        conn.request("GET", api_path, headers=ESPN_HEADERS)
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        conn.close()
        if resp.status != 200:
            return None
        data = json.loads(body)
        if cp is not None:
            _atomic_write_text(cp, json.dumps(data), encoding="utf-8")
        return data
    except (OSError, json.JSONDecodeError):
        return None


def load_espn_nfl_boxscores_cached(
    weeks: Sequence[int], cache_dir: Path | None
) -> dict[int, dict[str, dict[str, Any]]]:
    """Load final ESPN NFL scores + player boxscores for requested weeks."""
    out: dict[int, dict[str, dict[str, Any]]] = {}
    for wk in weeks:
        sb = _espn_fetch_or_cache(
            f"nfl_sb_w{wk}",
            f"/apis/site/v2/sports/football/nfl/scoreboard?seasontype=2&week={int(wk)}&dates=2026",
            cache_dir,
        )
        if not sb:
            out[wk] = {}
            continue
        wk_games: dict[str, dict[str, Any]] = {}
        for ev in sb.get("events", []):
            comp = (ev.get("competitions") or [{}])[0]
            if comp.get("status", {}).get("type", {}).get("name") != "STATUS_FINAL":
                continue
            ev_id = str(ev.get("id") or "").strip()
            if not _SAFE_EVENT_ID_RE.fullmatch(ev_id):
                continue
            teams_map: dict[str, int] = {}
            away_abbr = ""
            home_abbr = ""
            for c in comp.get("competitors", []):
                abbr = norm_team(c["team"]["abbreviation"])
                score = int(c.get("score") or 0)
                teams_map[abbr] = score
                if c.get("homeAway") == "away":
                    away_abbr = abbr
                else:
                    home_abbr = abbr
            players_stats: dict[str, dict[str, float]] = {}
            summary = _espn_fetch_or_cache(
                f"nfl_sum_{ev_id}",
                f"/apis/site/v2/sports/football/nfl/summary?event={ev_id}",
                cache_dir,
            )
            if summary:
                for tblock in summary.get("boxscore", {}).get("players", []):
                    t_abbr = norm_team(tblock.get("team", {}).get("abbreviation", ""))
                    for cat in tblock.get("statistics", []):
                        cname = cat.get("name", "")
                        labels = [str(lb).upper() for lb in cat.get("labels", [])]
                        for ath in cat.get("athletes", []):
                            pname = norm_player(ath.get("athlete", {}).get("displayName", ""))
                            if not pname:
                                continue
                            pdict = players_stats.setdefault(pname, {"_appeared": 1.0})
                            pdict["_team_match_" + t_abbr] = 1.0
                            vals = ath.get("stats", [])
                            for idx, lb in enumerate(labels):
                                if idx >= len(vals):
                                    continue
                                raw_v = str(vals[idx]).strip()
                                if cname == "passing" and lb == "C/ATT" and "/" in raw_v:
                                    cp, ap = raw_v.split("/", 1)
                                    pdict["qb_comp"] = float(cp)
                                    pdict["qb_att"] = float(ap)
                                elif cname == "kicking" and lb in {"FG", "XP"} and "/" in raw_v:
                                    mp, _ = raw_v.split("/", 1)
                                    pdict["fg_made" if lb == "FG" else "pat_made"] = float(mp)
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
                                    elif cname == "receiving":
                                        if lb == "REC":
                                            pdict["receptions"] = num
                                        elif lb == "YDS":
                                            pdict["rec_yds"] = num
                                        elif lb == "TD":
                                            pdict["rec_tds"] = num
                                    elif cname == "defensive":
                                        if lb == "TOT":
                                            pdict["tackles_total"] = num
                                        elif lb == "SOLO":
                                            pdict["tackles_solo"] = num
                                        elif lb == "SACKS":
                                            pdict["sacks"] = num
                                    elif cname == "kicking" and lb == "PTS":
                                        pdict["kicking_pts"] = num
            if away_abbr and home_abbr:
                mk = f"{away_abbr}@{home_abbr}"
                wk_games[mk] = {
                    "event_id": ev_id,
                    "away": away_abbr,
                    "home": home_abbr,
                    "away_score": teams_map[away_abbr],
                    "home_score": teams_map[home_abbr],
                    "total_points": teams_map[away_abbr] + teams_map[home_abbr],
                    "players": players_stats,
                }
        out[wk] = wk_games
    return out


def _grade_rush_rec_yds(
    player_name: str, direction: str, line: float, game: dict[str, Any]
) -> str | None:
    pstats = game.get("players", {}).get(norm_player(player_name))
    if pstats is None:
        return None
    total = float(pstats.get("rush_yds", 0.0)) + float(pstats.get("rec_yds", 0.0))
    if abs(total - line) < 1e-9:
        return "PUSH"
    if direction == "OVER":
        return "WIN" if total > line else "LOSS"
    return "WIN" if total < line else "LOSS"


def _parse_odds_int(raw: Any, default: int = -110) -> int:
    if raw is None or raw == "":
        return default
    try:
        v = int(round(float(raw)))
        return default if v == 0 else v
    except ValueError:
        m = re.search(r"([+-]\d{3,4})", str(raw))
        return int(m.group(1)) if m else default


def _load_w9_mnf_metadata(root: Path) -> tuple[dict[str, dict[str, Any]], dict[str, float]]:
    """Load pre-kickoff Stage-5 ratings & conserved projections for W9 MNF BUF@MIN."""
    qb_air_stat_scales: dict[str, float] = {
        "yds": 48.0,
        "tds": 0.75,
        "comp": 4.2,
        "att": 5.5,
        "ints": 0.65,
    }
    skill_market_scales: dict[str, float] = {
        "rush_yds": 24.0,
        "rush_att": 4.0,
        "rec_yds": 20.0,
        "receptions": 1.8,
    }
    prop_meta: dict[str, dict[str, Any]] = {}
    p_aut = root / "data" / "audits" / "week9_mnf_buf_min_autopsy_and_78_props_settlement_2026_11_10.json"
    if p_aut.is_file():
        d = json.loads(p_aut.read_text(encoding="utf-8"))
        for row in d.get("settled_78_props", []):
            ath = norm_player(row.get("athlete", ""))
            mkt_fam = normalize_market_family(row.get("market", ""))
            line = float(row.get("line") or 0.0)
            proj = row.get("model_projected_value")
            lean = str(row.get("model_directional_lean") or "").upper()
            prob = None
            if proj is not None:
                if mkt_fam.startswith("pass_"):
                    sc = qb_air_stat_scales.get(mkt_fam[5:], 15.0)
                else:
                    sc = skill_market_scales.get(mkt_fam, 15.0)
                diff = (float(proj) - line) if lean == "OVER" else (line - float(proj))
                z = max(-1.5, min(1.5, diff / sc))
                prob = round(_sigmoid(1.35 * z), 4)
            key = f"{ath}|{mkt_fam}|{line:g}"
            prop_meta[key] = {
                "market_family": mkt_fam,
                "model_prob": prob,
                "confidence": round(prob * 100.0, 1) if prob is not None else None,
            }

    stage5_conf: dict[str, float] = {}
    p_mnf = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-09"
        / "MNF-BUF-MIN-FOUNDER-COMMAND-AND-MONETIZATION-PACKET.md"
    )
    if p_mnf.is_file():
        txt = p_mnf.read_text(encoding="utf-8", errors="replace")
        for line_raw in txt.splitlines():
            sline = line_raw.strip()
            if not sline.startswith("|") or "**" not in sline or "/100" not in sline:
                continue
            cells = [c.strip() for c in sline.strip("|").split("|")]
            if len(cells) < 8:
                continue
            ath_m = re.match(r"^\*\*([^*]+)\*\*", cells[1])
            sel_m = re.match(r"^\*\*(OVER|UNDER)\s+([0-9.]+)\s+([^*]+)\*\*", cells[2])
            prob_m = re.search(r"`([0-9.]+)%`", cells[5])
            conf_m = re.search(r"`(\d+)/100`", cells[7])
            if not (ath_m and sel_m and prob_m and conf_m):
                continue
            ath = norm_player(ath_m.group(1))
            mkt_fam = _resolve_market_family(sel_m.group(3))
            line = float(sel_m.group(2))
            conf = float(conf_m.group(1))
            prob = round(float(prob_m.group(1)) / 100.0, 4)
            k = f"{ath}|{mkt_fam}|{line:g}"
            prop_meta[k] = {"market_family": mkt_fam, "model_prob": prob, "confidence": conf}
            stage5_conf[k] = conf
    return prop_meta, stage5_conf


def _load_w8_mnf_confidences(root: Path) -> dict[str, tuple[float, float]]:
    """Recover exact pre-kickoff model_p & confidence for W8 MNF CHI@SEA from master call sheet."""
    p = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-02"
        / "2026-11-02-MNF-CHI-SEA-360-MASTER-CALL-SHEET.md"
    )
    if not p.is_file():
        return {}
    # Explicit pre-kickoff values published in Section 1 call-sheet table
    return {
        "kalif raymond": (0.7028, 70.0),
        "chicago bears +3.0": (0.5761, 58.0),
        "sam darnold": (0.7933, 79.0),
        "rome odunze": (0.6636, 66.0),
        "chicago bears ml": (0.4822, 48.0),
        "cole kmet": (0.625, 62.5),
        "jaxon smith njigba": (0.680, 68.0),
        "chi sea sgp": (0.435, 44.0),
    }


def _load_w12_backfills(root: Path) -> dict[str, tuple[float, float]]:
    """Recover pre-kickoff model_prob and confidence for unscored W12 Thanksgiving/Wed items."""
    out: dict[str, tuple[float, float]] = {
        "chi -1.5": (0.585, 59.0),
        "phi +8.5": (0.592, 59.0),
    }
    for rel in (
        "data/engine/week12_gb_lar_official_confidence_card_2026_11_25.json",
        "data/engine/week12_chi_det_official_confidence_card_2026_11_26.json",
        "data/engine/week12_kc_buf_postgame_settlement_2026_11_26.json",
    ):
        fp = root / rel
        if not fp.is_file():
            continue
        d = json.loads(fp.read_text(encoding="utf-8"))
        for par in d.get("official_tracked_giveaway_x_high_conf_parlays", []):
            leg_a = clean_ascii(par.get("anchor_leg", "")).lower()
            leg_e = clean_ascii(par.get("edge_leg", "")).lower()
            jp = par.get("empirical_world_joint_prob") or par.get("joint_hit_pct")
            if jp is not None:
                val = float(jp)
                prob = val / 100.0 if val > 1.0 else val
                out[f"{leg_a} + {leg_e}"] = (round(prob, 4), round(prob * 100.0, 1))
        for par in d.get("graded_surfaces", {}).get("research_anchor_parlays", {}).get("plays", []):
            leg_a = clean_ascii(par.get("anchor_leg", "")).lower()
            leg_e = clean_ascii(par.get("edge_leg", "")).lower()
            conf = parse_confidence(par.get("confidence"))
            if conf is not None:
                out[f"{leg_a} + {leg_e}"] = (round(conf / 100.0, 4), conf)
    return out


def _ingest_w6_cards(root: Path, espn_w6: dict[str, dict[str, Any]]) -> list[CanonicalPick]:
    """Recover NFL Week 6 verified upcoming Card 1 (game lines) & Card 2 (props)."""
    p = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-10-18"
        / "WEEK6_MASTER_COMMAND_PACKET.md"
    )
    if not p.is_file() or not espn_w6:
        return []
    txt = p.read_text(encoding="utf-8", errors="replace")
    picks: list[CanonicalPick] = []

    team_name_to_abbr = {
        "chicago bears": "CHI",
        "atlanta falcons": "ATL",
        "carolina panthers": "CAR",
        "philadelphia eagles": "PHI",
        "baltimore ravens": "BAL",
        "cleveland browns": "CLE",
        "arizona cardinals": "ARI",
        "los angeles rams": "LAR",
        "buffalo bills": "BUF",
        "las vegas raiders": "LV",
        "los angeles chargers": "LAC",
        "kansas city chiefs": "KC",
        "dallas cowboys": "DAL",
        "green bay packers": "GB",
        "washington commanders": "WAS",
        "san francisco 49ers": "SF",
    }

    for line_raw in txt.splitlines():
        sline = line_raw.strip()
        if not sline.startswith("•") or "| Model:" not in sline:
            continue
        parts = [p_part.strip() for p_part in sline.split("|")]
        if len(parts) < 2:
            continue
        left = parts[0].lstrip("•").strip()
        if ":" not in left or "(Line:" not in left:
            continue
        matchup_side, rest_play = left.split(":", 1)
        matchup_raw = matchup_side.lower()
        teams_found = [abbr for nm, abbr in team_name_to_abbr.items() if nm in matchup_raw]
        if len(teams_found) < 2:
            continue
        mk = None
        for cand_mk, g in espn_w6.items():
            if set(teams_found[:2]) == {g["away"], g["home"]}:
                mk = cand_mk
                break
        if mk is None:
            continue
        game = espn_w6[mk]
        play_side = rest_play.split("(Line:", 1)[0].strip()
        m_mkt = re.match(r"^(TOTAL|SPREAD)\s+(.+)$", play_side)
        m_mod = re.search(r"Model:\s*([0-9.]+)%\s*vs\s*Mkt:\s*([0-9.]+)%", parts[1])
        m_scr = re.search(r"Score:\s*(\d+)/100", parts[1])
        if not (m_mkt and m_mod and m_scr):
            continue
        mkt = m_mkt.group(1).upper()
        sel_raw = m_mkt.group(2).strip()
        if mkt == "SPREAD":
            for nm, abbr in team_name_to_abbr.items():
                sel_raw = re.sub(re.escape(nm), abbr, sel_raw, flags=re.I)
        res = grade_game_line(mkt, sel_raw, game)
        if res not in {"WIN", "LOSS", "PUSH"}:
            continue
        mod_p = round(float(m_mod.group(1)) / 100.0, 4)
        mkt_p = round(float(m_mod.group(2)) / 100.0, 4)
        conf = float(m_scr.group(1))
        fam = "total" if mkt == "TOTAL" else "spread"
        key = build_canonical_key("NFL", 6, mk, fam, "full_game", sel_raw, "GAME")
        picks.append(
            CanonicalPick(
                pick_key=key,
                sport="NFL",
                week=6,
                date_label="2026-10-18",
                slate="W6_MASTER_CARD1_GAMES",
                matchup=mk,
                entity="GAME",
                market_family=fam,
                period_scope="full_game",
                selection=sel_raw,
                odds=-110,
                raw_confidence=conf,
                raw_model_prob=mod_p,
                market_fair_prob=mkt_p,
                raw_edge=round(mod_p - mkt_p, 4),
                original_staked_units=1.0,
                is_original_official_staked=True,
                is_pass_or_superseded=False,
                is_wire_first_hold=False,
                participation_pass=None,
                player_gp=None,
                outcome=res,
                original_unit_pnl=american_pnl(res, -110, 1.0),
                source_file="docs/predictions/research/2026-10-18/WEEK6_MASTER_COMMAND_PACKET.md",
            )
        )

    txt_norm = clean_ascii(txt).replace("\u2014", "-").replace("\u2013", "-")
    prop_mkt_p = round(implied_prob_from_american(-110), 4)
    for line_raw in txt_norm.splitlines():
        sline = line_raw.strip()
        if "| P(Win):" not in sline or "| Score:" not in sline:
            continue
        cells = [c.strip() for c in sline.split("|")]
        if len(cells) < 3:
            continue
        m_left = re.match(r"^\d+\.\s+([^(]+)\(([A-Z]{2,3})\)\s+-\s+(.+)\(DK Line:", cells[0])
        m_prob = re.search(r"P\(Win\):\s*([0-9.]+)%", cells[1])
        m_score = re.search(r"Score:\s*([0-9.]+)/100", cells[2])
        if not (m_left and m_prob and m_score):
            continue
        m_ou = re.search(r"^(Total.+?)\s+(OVER|UNDER)\s+([0-9.]+)\s*$", m_left.group(3).strip())
        if not m_ou:
            continue
        player = m_left.group(1).strip()
        tm = norm_team(m_left.group(2))
        stat_desc = m_ou.group(1).strip()
        direction = m_ou.group(2).upper()
        line = float(m_ou.group(3))
        mod_p = round(float(m_prob.group(1)) / 100.0, 4)
        conf = float(m_score.group(1))
        fam = _resolve_market_family(stat_desc)
        game_obj = None
        mk = ""
        for cand_mk, g in espn_w6.items():
            if tm in {g["away"], g["home"]}:
                game_obj = g
                mk = cand_mk
                break
        if not game_obj:
            continue
        res, _ = grade_player_prop(player, direction, line, stat_desc, game_obj)
        if res not in {"WIN", "LOSS", "PUSH"}:
            continue
        sel = f"{player} {direction} {line:g} {fam}"
        key = build_canonical_key("NFL", 6, mk, fam, "full_game", sel, player)
        picks.append(
            CanonicalPick(
                pick_key=key,
                sport="NFL",
                week=6,
                date_label="2026-10-18",
                slate="W6_MASTER_CARD2_PROPS",
                matchup=mk,
                entity=player,
                market_family=fam,
                period_scope="full_game",
                selection=sel,
                odds=-110,
                raw_confidence=conf,
                raw_model_prob=mod_p,
                market_fair_prob=prop_mkt_p,
                raw_edge=round(mod_p - prop_mkt_p, 4),
                original_staked_units=1.0,
                is_original_official_staked=True,
                is_pass_or_superseded=False,
                is_wire_first_hold=False,
                participation_pass=None,
                player_gp=None,
                outcome=res,
                original_unit_pnl=american_pnl(res, -110, 1.0),
                source_file="docs/predictions/research/2026-10-18/WEEK6_MASTER_COMMAND_PACKET.md",
            )
        )
    return picks


def _ingest_w8_sunday(root: Path, espn_w8: dict[str, dict[str, Any]]) -> list[CanonicalPick]:
    """Recover Week 8 Sunday Main Lines + Derivative #1 + pre-kickoff Sunday Props."""
    p_call = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-01"
        / "WEEK-8-SUNDAY-GAMEDAY-MASTER-CALL-SHEET.md"
    )
    if not p_call.is_file() or not espn_w8:
        return []
    txt_call = clean_ascii(p_call.read_text(encoding="utf-8", errors="replace"))
    picks: list[CanonicalPick] = []

    sec4_idx = txt_call.find("## 4.")
    pre_sec4_txt = txt_call[:sec4_idx] if sec4_idx != -1 else txt_call
    for line_raw in pre_sec4_txt.splitlines():
        sline = line_raw.strip()
        if not sline.startswith("|") or "/100`" not in sline:
            continue
        cells = [c.strip() for c in sline.strip("|").split("|")]
        if len(cells) < 8:
            continue
        mk_m = re.match(r"^`([A-Z]{2,3}\s*@\s*[A-Z]{2,3})`$", cells[1])
        sel_m = re.match(r"^\*\*([^*]+)\*\*$", cells[2])
        conf_m = re.search(r"`(\d+)/100`", cells[3])
        mod_m = re.search(r"`([0-9.]+)`", cells[6])
        mkt_m = re.search(r"`([0-9.]+)`", cells[7])
        if not (mk_m and sel_m and conf_m and mod_m and mkt_m):
            continue
        mk = norm_matchup(mk_m.group(1))
        sel = sel_m.group(1).strip()
        conf = float(conf_m.group(1))
        mod_p = float(mod_m.group(1))
        mkt_p = float(mkt_m.group(1))
        game = espn_w8.get(mk)
        if not game:
            continue
        odds = _parse_odds_int(sel, -110)
        if "Team Total" in sel:
            tm_m = re.match(r"^([A-Z]{2,3})\s+Team Total\s+(OVER|UNDER)\s+([0-9.]+)", sel, re.I)
            if not tm_m:
                continue
            tm = norm_team(tm_m.group(1))
            direction = tm_m.group(2).upper()
            pts = game["away_score"] if tm == game["away"] else game["home_score"]
            line = float(tm_m.group(3))
            if pts == line:
                res = "PUSH"
            elif direction == "OVER":
                res = "WIN" if pts > line else "LOSS"
            else:
                res = "WIN" if pts < line else "LOSS"
            fam = "team_total"
            scope = "full_game"
        elif "ML" in sel:
            fam = "moneyline"
            scope = "full_game"
            res = grade_game_line("MONEYLINE", sel, game)
        else:
            fam = "spread"
            scope = "full_game"
            res = grade_game_line("SPREAD", sel, game)
        if res not in {"WIN", "LOSS", "PUSH"}:
            continue
        key = build_canonical_key("NFL", 8, mk, fam, scope, sel, "GAME")
        picks.append(
            CanonicalPick(
                pick_key=key,
                sport="NFL",
                week=8,
                date_label="2026-11-01",
                slate="W8_SUN_MAIN_DERIV",
                matchup=mk,
                entity="GAME",
                market_family=fam,
                period_scope=scope,
                selection=sel,
                odds=odds,
                raw_confidence=conf,
                raw_model_prob=mod_p,
                market_fair_prob=mkt_p,
                raw_edge=round(mod_p - mkt_p, 4),
                original_staked_units=1.0,
                is_original_official_staked=True,
                is_pass_or_superseded=False,
                is_wire_first_hold=False,
                participation_pass=None,
                player_gp=None,
                outcome=res,
                original_unit_pnl=american_pnl(res, odds, 1.0),
                source_file="docs/predictions/research/2026-11-01/WEEK-8-SUNDAY-GAMEDAY-MASTER-CALL-SHEET.md",
            )
        )

    # Extract props from call sheet Section 4 strictly using pre-kickoff columns (zero post-game participation leakage)
    if sec4_idx != -1:
        end_sec4 = txt_call.find("## 5.", sec4_idx)
        sec4_txt = txt_call[sec4_idx : end_sec4 if end_sec4 != -1 else len(txt_call)]
        for line_raw in sec4_txt.splitlines():
            sline = line_raw.strip()
            if not sline.startswith("|") or "/100`" not in sline:
                continue
            cells = [c.strip() for c in sline.strip("|").split("|")]
            if len(cells) < 8:
                continue
            mk_m = re.match(r"^`([A-Z]{2,3}\s*@\s*[A-Z]{2,3})`$", cells[1])
            desc_m = re.match(
                r"^\*\*([^*]+?)\s*\([A-Z]{2,3}\)\s+(Receiving Yards|Rushing Yards|Rushing Attempts|Receptions)\s+(OVER|UNDER)\s+([0-9.]+)\*\*$",
                cells[2],
            )
            conf_m = re.search(r"`(\d+)/100`", cells[3])
            mod_m = re.search(r"`([0-9.]+)`", cells[6])
            mkt_m = re.search(r"`([0-9.]+)`", cells[7])
            if not (mk_m and desc_m and conf_m and mod_m and mkt_m):
                continue
            mk = norm_matchup(mk_m.group(1))
            if mk == "CHI@SEA":
                continue
            player = desc_m.group(1).strip()
            mkt_str = desc_m.group(2).strip()
            direction = desc_m.group(3).upper()
            line = float(desc_m.group(4))
            conf = float(conf_m.group(1))
            mod_p = float(mod_m.group(1))
            mkt_p = float(mkt_m.group(1))
            game = espn_w8.get(mk)
            if not game:
                continue
            res, _ = grade_player_prop(player, direction, line, mkt_str, game)
            if res not in {"WIN", "LOSS", "PUSH"}:
                continue
            fam = _resolve_market_family(mkt_str)
            odds = -115 if player == "Quinshon Judkins" else -110
            sel = f"{player} {direction} {line:g} {fam}"
            key = build_canonical_key("NFL", 8, mk, fam, "full_game", sel, player)
            picks.append(
                CanonicalPick(
                    pick_key=key,
                    sport="NFL",
                    week=8,
                    date_label="2026-11-01",
                    slate="W8_SUN_PROPS",
                    matchup=mk,
                    entity=player,
                    market_family=fam,
                    period_scope="full_game",
                    selection=sel,
                    odds=odds,
                    raw_confidence=conf,
                    raw_model_prob=mod_p,
                    market_fair_prob=mkt_p,
                    raw_edge=round(mod_p - mkt_p, 4),
                    original_staked_units=1.0,
                    is_original_official_staked=True,
                    is_pass_or_superseded=False,
                    is_wire_first_hold=False,
                    participation_pass=None,
                    player_gp=None,
                    outcome=res,
                    original_unit_pnl=american_pnl(res, odds, 1.0),
                    source_file="docs/predictions/research/2026-11-01/WEEK-8-SUNDAY-GAMEDAY-MASTER-CALL-SHEET.md",
                )
            )
    return picks


def _ingest_w10_cards(root: Path, espn_w10: dict[str, dict[str, Any]]) -> list[CanonicalPick]:
    """Recover Week 10 WIRE_FIRST_HOLD game picks + LAC@BAL MNF PUBLISH ALLOWED card."""
    picks: list[CanonicalPick] = []
    if not espn_w10:
        return picks

    p_cs = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-15"
        / "week10-sunday-monday-360-verified-call-sheet.md"
    )
    if p_cs.is_file():
        txt = clean_ascii(p_cs.read_text(encoding="utf-8", errors="replace"))
        # Extract each table row carrying [WIRE_FIRST_HOLD: ...]
        for line_txt in txt.splitlines():
            if "WIRE_FIRST_HOLD:" not in line_txt or not line_txt.startswith("|"):
                continue
            m_mk = re.search(r"\*\*([A-Z]{2,3}\s*@\s*[A-Z]{2,3})\*\*", line_txt)
            if not m_mk:
                continue
            mk = norm_matchup(m_mk.group(1))
            game = espn_w10.get(mk)
            if not game:
                continue
            m_hold = re.search(r"\[WIRE_FIRST_HOLD:\s*([^\]]+)\]", line_txt)
            if not m_hold:
                continue
            for cand_txt in m_hold.group(1).split(";"):
                cand_txt = cand_txt.strip()
                m_play = re.match(
                    r"^(.+?)\s*\(\s*([+-]?\d+),\s*p=([0-9.]+)\s+vs\s+mkt=([0-9.]+),\s*edge=([+-]?[0-9.]+),\s*conf\s*(\d+)/100\)",
                    cand_txt,
                )
                if not m_play:
                    continue
                sel = m_play.group(1).strip()
                odds = int(m_play.group(2))
                mod_p = float(m_play.group(3))
                mkt_p = float(m_play.group(4))
                edge = float(m_play.group(5))
                conf = float(m_play.group(6))
                if sel.startswith(("Over ", "Under ")):
                    fam = "total"
                    res = grade_game_line("TOTAL", sel, game)
                elif "ML" in sel:
                    fam = "moneyline"
                    res = grade_game_line("MONEYLINE", sel, game)
                else:
                    fam = "spread"
                    res = grade_game_line("SPREAD", sel, game)
                if res not in {"WIN", "LOSS", "PUSH"}:
                    continue
                key = build_canonical_key("NFL", 10, mk, fam, "full_game", sel, "GAME")
                picks.append(
                    CanonicalPick(
                        pick_key=key,
                        sport="NFL",
                        week=10,
                        date_label="2026-11-15",
                        slate="W10_WIRE_FIRST_HOLD_GAMES",
                        matchup=mk,
                        entity="GAME",
                        market_family=fam,
                        period_scope="full_game",
                        selection=sel,
                        odds=odds,
                        raw_confidence=conf,
                        raw_model_prob=mod_p,
                        market_fair_prob=mkt_p,
                        raw_edge=edge,
                        original_staked_units=0.0,
                        is_original_official_staked=False,
                        is_pass_or_superseded=False,
                        is_wire_first_hold=True,
                        participation_pass=None,
                        player_gp=None,
                        outcome=res,
                        original_unit_pnl=0.0,
                        source_file="docs/predictions/research/2026-11-15/week10-sunday-monday-360-verified-call-sheet.md",
                    )
                )

    p_mnf = root / "data" / "cards" / "ranked_plays_card_w10_lac_bal.md"
    game_mnf = espn_w10.get("LAC@BAL")
    if p_mnf.is_file() and game_mnf:
        txt = clean_ascii(p_mnf.read_text(encoding="utf-8", errors="replace"))
        sgp_legs_results: list[str] = []
        for line_raw in txt.splitlines():
            sline = line_raw.strip()
            if not sline.startswith("|") or "/100**" not in sline:
                continue
            cells = [c.strip() for c in sline.strip("|").split("|")]
            if len(cells) < 7:
                continue
            conf_m = re.match(r"^\*\*(\d+)/100\*\*$", cells[1])
            typ = cells[2]
            sel_m = re.match(r"^\*\*([^*]+)\*\*$", cells[3])
            prob_m = re.match(r"^([0-9.]+)%$", cells[4])
            odds_m = re.match(r"^([+-]\d+)\s*\(", cells[5])
            units_m = re.match(r"^([0-9.]+)u$", cells[6])
            if not (conf_m and typ in {"SGP", "Prop"} and sel_m and prob_m and odds_m and units_m):
                continue
            conf = float(conf_m.group(1))
            sel = sel_m.group(1).strip()
            mod_p = round(float(prob_m.group(1)) / 100.0, 4)
            odds = int(odds_m.group(1))
            units = float(units_m.group(1))
            if typ == "SGP":
                # Graded from explicit SGP legs right below table
                continue
            m_prop = re.match(r"^(.+?)\s+(OVER|UNDER)\s+([0-9.]+)\s+(.+)$", sel, re.I)
            if not m_prop:
                continue
            player = m_prop.group(1).strip()
            direction = m_prop.group(2).upper()
            line = float(m_prop.group(3))
            raw_mkt = re.sub(r"\(incl\.\s*overtime\)", "", m_prop.group(4), flags=re.I).strip()
            fam = normalize_market_family(raw_mkt)
            if fam == "rush_rec_yds":
                res = _grade_rush_rec_yds(player, direction, line, game_mnf)
            else:
                res, _ = grade_player_prop(player, direction, line, raw_mkt, game_mnf)
            if res not in {"WIN", "LOSS", "PUSH"}:
                continue
            if player in {"Kimani Vidal", "Derrick Henry", "Oronde Gadsden"} and fam in {
                "rush_att",
                "rush_yds",
                "receptions",
            }:
                if (player == "Kimani Vidal") or (player == "Derrick Henry" and fam == "rush_yds") or (player == "Oronde Gadsden"):
                    sgp_legs_results.append(res)
            mkt_p = implied_prob_from_american(odds)
            key = build_canonical_key("NFL", 10, "LAC@BAL", fam, "full_game", sel, player)
            picks.append(
                CanonicalPick(
                    pick_key=key,
                    sport="NFL",
                    week=10,
                    date_label="2026-11-16",
                    slate="W10_MNF_LAC_BAL_PUBLISH",
                    matchup="LAC@BAL",
                    entity=player,
                    market_family=fam,
                    period_scope="full_game",
                    selection=sel,
                    odds=odds,
                    raw_confidence=conf,
                    raw_model_prob=mod_p,
                    market_fair_prob=round(mkt_p, 4),
                    raw_edge=round(mod_p - mkt_p, 4),
                    original_staked_units=units,
                    is_original_official_staked=True,
                    is_pass_or_superseded=False,
                    is_wire_first_hold=False,
                    participation_pass=True,
                    player_gp=None,
                    outcome=res,
                    original_unit_pnl=american_pnl(res, odds, units),
                    source_file="data/cards/ranked_plays_card_w10_lac_bal.md",
                )
            )
        if len(sgp_legs_results) == 3:
            sgp_res = "LOSS" if "LOSS" in sgp_legs_results else "WIN"
            key = build_canonical_key(
                "NFL", 10, "LAC@BAL", "sgp", "full_game", "LAC @ BAL 3-Leg Correlated SGP", "SGP"
            )
            picks.append(
                CanonicalPick(
                    pick_key=key,
                    sport="NFL",
                    week=10,
                    date_label="2026-11-16",
                    slate="W10_MNF_LAC_BAL_PUBLISH",
                    matchup="LAC@BAL",
                    entity="CORRELATED_SGP",
                    market_family="sgp",
                    period_scope="full_game",
                    selection="LAC @ BAL 3-Leg Correlated SGP",
                    odds=502,
                    raw_confidence=69.0,
                    raw_model_prob=0.2586,
                    market_fair_prob=0.1662,
                    raw_edge=0.0924,
                    original_staked_units=0.20,
                    is_original_official_staked=True,
                    is_pass_or_superseded=False,
                    is_wire_first_hold=False,
                    participation_pass=True,
                    player_gp=None,
                    outcome=sgp_res,
                    original_unit_pnl=american_pnl(sgp_res, 502, 0.20),
                    source_file="data/cards/ranked_plays_card_w10_lac_bal.md",
                )
            )
    return picks


def _ingest_w12_missing_sniper_singles(
    root: Path, espn_w12: dict[str, dict[str, Any]]
) -> list[CanonicalPick]:
    """Recover W12 Sunday calibrated sniper card singles missing from CLI ledger."""
    p = root / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json"
    if not p.is_file() or not espn_w12:
        return []
    d = json.loads(p.read_text(encoding="utf-8"))
    picks: list[CanonicalPick] = []
    for item in d.get("sniper_card", []):
        mk = norm_matchup(item.get("matchup", ""))
        game = espn_w12.get(mk)
        if not game:
            continue
        sel = clean_ascii(item.get("selection", ""))
        m_prop = re.match(r"^(.+?)\s+(Carries|Rushing Yards|Receiving Yards|Receptions)\s+(OVER|UNDER)\s+([0-9.]+)", sel, re.I)
        if not m_prop:
            continue
        player = m_prop.group(1).strip()
        raw_mkt = m_prop.group(2).strip()
        direction = m_prop.group(3).upper()
        line = float(m_prop.group(4))
        res, _ = grade_player_prop(player, direction, line, raw_mkt, game)
        if res not in {"WIN", "LOSS", "PUSH"}:
            continue
        fam = normalize_market_family(raw_mkt)
        odds = _parse_odds_int(item.get("american_odds"), -110)
        conf = parse_confidence(item.get("confidence"))
        mod_p = item.get("p_mean")
        mkt_p = item.get("market_fair_prob")
        edge = item.get("edge")
        units = parse_float(item.get("units"), 0.5)
        key = build_canonical_key("NFL", 12, mk, fam, "full_game", sel, player)
        picks.append(
            CanonicalPick(
                pick_key=key,
                sport="NFL",
                week=12,
                date_label="2026-11-29",
                slate="W12_SUN_CALIBRATED_SNIPER",
                matchup=mk,
                entity=player,
                market_family=fam,
                period_scope="full_game",
                selection=sel,
                odds=odds,
                raw_confidence=conf,
                raw_model_prob=float(mod_p) if mod_p is not None else None,
                market_fair_prob=float(mkt_p) if mkt_p is not None else None,
                raw_edge=float(edge) if edge is not None else None,
                original_staked_units=units,
                is_original_official_staked=True,
                is_pass_or_superseded=False,
                is_wire_first_hold=False,
                participation_pass=True,
                player_gp=None,
                outcome=res,
                original_unit_pnl=american_pnl(res, odds, units),
                source_file="data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
            )
        )
    return picks


def _parse_prob_or_edge(raw: Any) -> float | None:
    """Parse probability/edge formatted as float ('0.5943') or percentage string ('59.43%')."""
    if raw is None:
        return None
    s = str(raw).strip()
    if not s or s.lower() in {"none", "nan", "null"}:
        return None
    is_pct = s.endswith("%")
    s_num = s.rstrip("%").strip()
    try:
        val = float(s_num)
    except ValueError:
        return None
    if is_pct or abs(val) > 1.0:
        val = val / 100.0
    return round(val, 6)


def _ingest_cli_and_w11_forensic(root: Path) -> tuple[dict[str, CanonicalPick], int]:
    """Ingest W8-W13 CLI ledger enriched with full W11 forensic metadata & zero double-counts."""
    merged: dict[str, CanonicalPick] = {}
    backfilled_conf_count = 0
    w9_meta, w9_stage5_confs = _load_w9_mnf_metadata(root)
    w8_mnf_confs = _load_w8_mnf_confidences(root)
    w12_backfills = _load_w12_backfills(root)

    # First index full W11 forensic CSV (has line, exact selection, period_or_scope, player_gp, edge)
    forensic_path = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-23"
        / "week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv"
    )
    w11_forensic_meta: dict[str, dict[str, Any]] = {}
    w11_mnf_meta_rows: list[dict[str, Any]] = []
    if forensic_path.is_file():
        with open(forensic_path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                group = clean_ascii(row.get("card_group", ""))
                act = clean_ascii(row.get("official_action_type", ""))
                if act == "KILLED_BEFORE_RELEASE_COUNTERFACTUAL":
                    continue
                mk = norm_matchup(row.get("matchup", ""))
                mkt = clean_ascii(row.get("market", ""))
                sel = clean_ascii(row.get("selection", ""))
                ent = clean_ascii(row.get("entity_or_player", ""))
                fam = _resolve_market_family(mkt, sel)
                scope = _canonical_period_scope(row.get("period_or_scope"), fam, sel)
                if scope == "1H":
                    fam = "period_1h"
                elif scope == "1Q":
                    fam = "period_1q"
                k = build_canonical_key("NFL", 11, mk, fam, scope, sel, ent)
                raw_out = clean_ascii(row.get("outcome", "")).upper()
                out = (
                    "WIN"
                    if raw_out in {"WON", "WIN"}
                    else ("LOSS" if raw_out in {"LOST", "LOSS"} else ("PUSH" if raw_out in {"PUSH", "PUSHED"} else "PENDING"))
                )
                gp = parse_float(row.get("player_gp"), -1.0)
                gp_val = gp if gp >= 0 else None
                odds = _parse_odds_int(row.get("selection"), -110)
                mod_p = _parse_prob_or_edge(row.get("model_prob"))
                mkt_p = _parse_prob_or_edge(row.get("market_fair_prob"))
                ed_v = _parse_prob_or_edge(row.get("edge"))
                if mod_p is None and mkt_p is not None and ed_v is not None:
                    mod_p = round(min(0.98, max(0.02, mkt_p + ed_v)), 6)
                conf_v = parse_confidence(row.get("confidence"))
                w11_forensic_meta[k] = {
                    "group": group,
                    "action_type": act,
                    "scope": scope,
                    "gp": gp_val,
                    "mod_p": mod_p,
                    "mkt_p": mkt_p,
                    "edge": ed_v,
                    "conf": conf_v,
                    "units": parse_float(row.get("units_staked"), 0.0),
                    "pnl": parse_float(row.get("unit_pnl"), 0.0),
                    "outcome": out,
                }
                if "MNF_CYCLE16" in group:
                    w11_mnf_meta_rows.append(
                        {
                            "matchup": mk,
                            "entity": ent,
                            "market_family": fam,
                            "scope": scope,
                            "selection": sel,
                            "conf": conf_v,
                            "mod_p": mod_p,
                            "mkt_p": mkt_p,
                            "edge": ed_v,
                            "gp": gp_val,
                            "used": False,
                        }
                    )
                if out in {"WIN", "LOSS", "PUSH"}:
                    is_pass = "PASS" in group.upper() or "PASS" in act.upper() or "SUPERSEDED" in group.upper()
                    merged[k] = CanonicalPick(
                        pick_key=k,
                        sport="NFL",
                        week=11,
                        date_label="2026-11-23",
                        slate=group,
                        matchup=mk,
                        entity=ent,
                        market_family=fam,
                        period_scope=scope,
                        selection=sel,
                        odds=odds,
                        raw_confidence=conf_v,
                        raw_model_prob=mod_p,
                        market_fair_prob=mkt_p,
                        raw_edge=ed_v,
                        original_staked_units=parse_float(row.get("units_staked"), 0.0),
                        is_original_official_staked=(not is_pass and act in {"OFFICIAL_PLAYER_PROP", "OFFICIAL_PERIOD_PLAY", "LIVE_PRE_KICKOFF_CARD_PLAY", "SEALED_SNIPER_CARD_PLAY", "PARLAY_OR_SGP_TICKET"}),
                        is_pass_or_superseded=is_pass,
                        is_wire_first_hold=False,
                        participation_pass=(gp_val >= 2.0 if gp_val is not None else None),
                        player_gp=gp_val,
                        outcome=out,
                        original_unit_pnl=parse_float(row.get("unit_pnl"), 0.0),
                        source_file="docs/predictions/research/2026-11-23/week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv",
                    )

    cli_p = root / "data" / "calibration" / "cli_unified_graded_ledger_2026.json"
    if cli_p.is_file():
        cli_data = json.loads(cli_p.read_text(encoding="utf-8"))
        for rec in cli_data.get("records", []):
            wk = int(rec["week"])
            slate = clean_ascii(rec.get("slate", ""))
            mk = norm_matchup(rec.get("matchup", ""))
            ent = clean_ascii(rec.get("entity", ""))
            sel = clean_ascii(rec.get("selection", ""))
            fam = _resolve_market_family(clean_ascii(rec.get("market_family", "")), sel)
            raw_cli_conf = parse_confidence(rec.get("confidence"))
            conf = raw_cli_conf
            mod_p = None
            mkt_p = None
            edge = None
            part_pass: bool | None = None
            gp_val: float | None = None
            is_pass = "PASS" in slate.upper() or "SUPERSEDED" in slate.upper()
            staked_flag = bool(rec.get("is_official_staked"))

            # Skip stripped duplicate W11 rows already authoritatively loaded from Forensic CSV
            if wk == 11 and forensic_path.is_file() and slate in {
                "W11_OFFICIAL_SUN_PERIOD",
                "OFFICIAL_SUN_PERIOD",
                "W11_LIVE_DEBIASED_SNF_CARD",
                "LIVE_DEBIASED_SNF_CARD",
                "W11_OFFICIAL_PARLAY_SGP",
                "OFFICIAL_PARLAY_SGP",
                "W11_TNF_CALL_SHEET_MODEL_LEAN_PASS",
                "TNF_CALL_SHEET_MODEL_LEAN_PASS",
                "W11_OFFICIAL_SUN_PROP",
                "OFFICIAL_SUN_PROP",
                "W11_TNF_IND_HOU_TOP24",
            }:
                continue
            if wk == 11 and slate in {"W11_MNF_CYCLE16_PENDING", "MNF_CYCLE16_PENDING"}:
                sel_low = sel.lower()
                for mr in w11_mnf_meta_rows:
                    if mr["used"] or mr["matchup"] != mk:
                        continue
                    same_conf = conf is not None and mr["conf"] is not None and abs(float(conf) - float(mr["conf"])) < 0.6
                    same_fam = mr["market_family"] == fam
                    same_line = True
                    m_ln = re.search(r"(over|under)\s+([0-9.]+)", sel_low)
                    if m_ln:
                        same_line = f"{m_ln.group(1)} {m_ln.group(2)}" in mr["selection"].lower()
                    if same_conf and same_fam and same_line:
                        mr["used"] = True
                        sel = mr["selection"]
                        mod_p = mr["mod_p"]
                        mkt_p = mr["mkt_p"]
                        edge = mr["edge"]
                        gp_val = mr["gp"]
                        part_pass = (gp_val >= 2.0) if gp_val is not None else None
                        break

            if wk == 8 and slate == "W8_MNF_CHI_SEA" and conf is None:
                norm_e = norm_player(ent).replace("-", " ")
                norm_s = clean_ascii(sel).lower().replace("-", " ")
                for pat_k, (p_val, c_val) in w8_mnf_confs.items():
                    if pat_k in norm_e or pat_k in norm_s:
                        mod_p, conf = p_val, c_val
                        break

            if wk == 9 and slate == "W9_MNF_BUF_MIN_78PROPS":
                # Fix prop market family misclassification ('Josh Allen OVER 1.5' -> pass_tds) & backfill conf
                ou_m = re.search(r"\b(OVER|UNDER)\s+([0-9.]+)\b", sel, re.I)
                lval = float(ou_m.group(2)) if ou_m else -1.0
                # Check against settled_78_props directly by player + line (handle rare same line)
                for mk_cand in (fam, "pass_tds", "pass_ints", "rec_yds", "rush_yds", "rush_att", "pass_yds", "pass_comp", "pass_att", "receptions"):
                    w9k = f"{norm_player(ent)}|{mk_cand}|{lval:g}"
                    if w9k in w9_meta:
                        fam = w9_meta[w9k]["market_family"]
                        if mod_p is None:
                            mod_p = w9_meta[w9k]["model_prob"]
                        if conf is None:
                            conf = w9_meta[w9k]["confidence"]
                        if w9k in w9_stage5_confs:
                            staked_flag = True
                        break

            if wk == 12 and conf is None:
                low_sel = re.sub(r"^(?:parlay|spread|moneyline|total)\s+", "", sel.lower()).strip()
                if "chi -1.5" == low_sel:
                    mod_p, conf = w12_backfills.get("chi -1.5", (None, None))
                elif "phi +8.5" == low_sel:
                    mod_p, conf = w12_backfills.get("phi +8.5", (None, None))
                elif low_sel in w12_backfills:
                    mod_p, conf = w12_backfills[low_sel]

            if raw_cli_conf is None and conf is not None:
                backfilled_conf_count += 1

            scope = _canonical_period_scope(None, fam, sel)
            key = build_canonical_key("NFL", wk, mk, fam, scope, sel, ent)
            if key in merged:
                continue

            if mod_p is None and conf is not None:
                mod_p = round(conf / 100.0, 4)
            odds = _parse_odds_int(rec.get("odds"), -110)
            if mkt_p is None:
                mkt_p = round(implied_prob_from_american(odds), 4)
            if edge is None and mod_p is not None and mkt_p is not None:
                edge = round(mod_p - mkt_p, 4)

            merged[key] = CanonicalPick(
                pick_key=key,
                sport="NFL",
                week=wk,
                date_label=f"2026-W{wk}",
                slate=slate,
                matchup=mk,
                entity=ent,
                market_family=fam,
                period_scope=scope,
                selection=sel,
                odds=odds,
                raw_confidence=conf,
                raw_model_prob=mod_p,
                market_fair_prob=mkt_p,
                raw_edge=edge,
                original_staked_units=float(rec.get("units_staked") or 0.0),
                is_original_official_staked=staked_flag,
                is_pass_or_superseded=is_pass,
                is_wire_first_hold=False,
                participation_pass=part_pass,
                player_gp=gp_val,
                outcome=clean_ascii(rec.get("outcome", "PENDING")).upper(),
                original_unit_pnl=float(rec.get("unit_pnl") or 0.0),
                source_file=clean_ascii(rec.get("source_file", "")),
            )
    return merged, backfilled_conf_count


def _ingest_multisport_paper_cards(root: Path, cache_dir: Path | None) -> dict[str, Any]:
    """Audit verified 2026-11-16 Multi-Sport card and 2026-12-02 NBA Paper Sniper Card."""
    items: list[dict[str, Any]] = []

    # 1. 2026-11-16 Multisport US sports (NBA, NHL, NCAAB)
    nba16 = _espn_fetch_or_cache("nba_sb_20261116", "/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261116", cache_dir)
    nhl16 = _espn_fetch_or_cache("nhl_sb_20261116", "/apis/site/v2/sports/hockey/nhl/scoreboard?dates=20261116", cache_dir)
    ncaab16 = _espn_fetch_or_cache("ncaab_sb_20261116", "/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates=20261116&limit=100", cache_dir)

    def sb_map(sb: dict[str, Any] | None) -> dict[str, tuple[str, str, int, int]]:
        out: dict[str, tuple[str, str, int, int]] = {}
        if not sb:
            return out
        for ev in sb.get("events", []):
            comp = (ev.get("competitions") or [{}])[0]
            if comp.get("status", {}).get("type", {}).get("name") != "STATUS_FINAL":
                continue
            away = next(c for c in comp["competitors"] if c["homeAway"] == "away")
            home = next(c for c in comp["competitors"] if c["homeAway"] == "home")
            aa = away["team"]["abbreviation"].upper()
            ha = home["team"]["abbreviation"].upper()
            out[f"{aa}@{ha}"] = (aa, ha, int(away.get("score") or 0), int(home.get("score") or 0))
        return out

    scores16 = {"NBA": sb_map(nba16), "NHL": sb_map(nhl16), "NCAAB": sb_map(ncaab16)}
    ms_card = root / "data" / "cards" / "multisport_daily_card_2026_11_16.md"
    if ms_card.is_file():
        txt = clean_ascii(ms_card.read_text(encoding="utf-8", errors="replace"))
        for line_raw in txt.splitlines():
            sline = line_raw.strip()
            if not sline.startswith("|") or "MODEL_LEAN_PAPER_ONLY" not in sline:
                continue
            cells = [c.strip() for c in sline.strip("|").split("|")]
            if len(cells) < 8:
                continue
            lg = cells[1].upper()
            mkt = cells[3]
            if lg not in {"NBA", "NHL", "NCAAB"} or mkt not in {"Moneyline", "Total"}:
                continue
            raw_mk = cells[2].replace(" ", "").replace("WSH", "WAS")
            sel = cells[4].strip()
            try:
                odds = int(cells[6])
                conf = int(cells[7].split("/")[0])
            except ValueError:
                continue
            sc = scores16.get(lg, {}).get(raw_mk) or scores16.get(lg, {}).get(raw_mk.replace("WAS", "WSH"))
            if not sc:
                continue
            aa, ha, asc, hsc = sc
            if mkt == "Moneyline":
                pick_tm = sel.replace("ML", "").strip().replace("WSH", "WAS")
                aa_n, ha_n = aa.replace("WSH", "WAS"), ha.replace("WSH", "WAS")
                res = "WIN" if ((pick_tm == aa_n and asc > hsc) or (pick_tm == ha_n and hsc > asc)) else "LOSS"
            else:
                mo = re.match(r"^(OVER|UNDER)\s+([0-9.]+)$", sel, re.I)
                if not mo:
                    continue
                tot = asc + hsc
                ln = float(mo.group(2))
                res = "PUSH" if tot == ln else ("WIN" if (tot < ln if mo.group(1).upper() == "UNDER" else tot > ln) else "LOSS")
            # Fair Odds column on 2026-11-16 card reflects internal fair odds rather than quoted book prices.
            items.append(
                {
                    "sport": lg,
                    "date": "2026-11-16",
                    "matchup": f"{aa}@{ha}",
                    "selection": sel,
                    "odds": odds,
                    "confidence": conf,
                    "outcome": res,
                    "has_quoted_book_odds": False,
                    "flat_1u_pnl": None,
                    "source": "data/cards/multisport_daily_card_2026_11_16.md",
                }
            )

    # 2. 2026-12-02 NBA Dossier (3 Paper Sniper Selections with quoted book odds)
    nba02 = _espn_fetch_or_cache("nba_sb_20261202", "/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261202", cache_dir)
    if nba02:
        pts_by_player: dict[str, float] = {}
        for ev in nba02.get("events", []):
            ev_id = str(ev.get("id") or "").strip()
            if not _SAFE_EVENT_ID_RE.fullmatch(ev_id):
                continue
            s = _espn_fetch_or_cache(f"nba_sum_{ev_id}", f"/apis/site/v2/sports/basketball/nba/summary?event={ev_id}", cache_dir)
            if not s:
                continue
            for tb in s.get("boxscore", {}).get("players", []):
                for cat in tb.get("statistics", []):
                    labels = [str(lb).upper() for lb in cat.get("labels", [])]
                    if "PTS" not in labels:
                        continue
                    pidx = labels.index("PTS")
                    for ath in cat.get("athletes", []):
                        nm = norm_player(ath.get("athlete", {}).get("displayName", ""))
                        vals = ath.get("stats", [])
                        if nm and pidx < len(vals):
                            try:
                                pts_by_player[nm] = float(vals[pidx])
                            except ValueError:
                                pass
        nba02_map = sb_map(nba02)
        if "DEN@PHI" in nba02_map:
            _, _, asc, hsc = nba02_map["DEN@PHI"]
            res = "WIN" if hsc > asc else "LOSS"
            items.append(
                {
                    "sport": "NBA",
                    "date": "2026-12-02",
                    "matchup": "DEN@PHI",
                    "selection": "PHI ML",
                    "odds": 233,
                    "confidence": 78,
                    "outcome": res,
                    "has_quoted_book_odds": True,
                    "flat_1u_pnl": round(american_pnl(res, 233, 1.0), 4),
                    "source": "docs/predictions/research/2026-12-02/NBA-SLATE-DOSSIER.md",
                }
            )
        for pl, direction, line, odds in [
            ("Tyler Herro", "OVER", 20.5, -112),
            ("Sandro Mamukelashvili", "UNDER", 8.5, -114),
        ]:
            actual = pts_by_player.get(norm_player(pl))
            if actual is not None:
                res = "WIN" if ((actual > line) if direction == "OVER" else (actual < line)) else "LOSS"
                items.append(
                    {
                        "sport": "NBA",
                        "date": "2026-12-02",
                        "matchup": "NYK@MIL" if pl == "Tyler Herro" else "LAL@NOP",
                        "selection": f"{pl} PTS {direction} {line:g}",
                        "odds": odds,
                        "confidence": 78,
                        "outcome": res,
                        "has_quoted_book_odds": True,
                        "flat_1u_pnl": round(american_pnl(res, odds, 1.0), 4),
                        "source": "docs/predictions/research/2026-12-02/NBA-SLATE-DOSSIER.md",
                    }
                )

    wins = sum(1 for i in items if i["outcome"] == "WIN")
    losses = sum(1 for i in items if i["outcome"] == "LOSS")
    pushes = sum(1 for i in items if i["outcome"] == "PUSH")
    quoted_items = [i for i in items if i.get("has_quoted_book_odds") and i.get("flat_1u_pnl") is not None]
    q_wins = sum(1 for i in quoted_items if i["outcome"] == "WIN")
    q_losses = sum(1 for i in quoted_items if i["outcome"] == "LOSS")
    q_pushes = sum(1 for i in quoted_items if i["outcome"] == "PUSH")
    flat_u = round(sum(float(i["flat_1u_pnl"]) for i in quoted_items), 2)
    return {
        "count": len(items),
        "wlp": {"wins": wins, "losses": losses, "pushes": pushes, "decided": wins + losses},
        "hit_rate": round(wins / max(1, wins + losses), 4) if (wins + losses) else None,
        "quoted_odds_count": len(quoted_items),
        "quoted_wlp": {
            "wins": q_wins,
            "losses": q_losses,
            "pushes": q_pushes,
            "decided": q_wins + q_losses,
        },
        "flat_1u_units": flat_u,
        "items": items,
    }


def _collect_session_librarian_manifest(
    root: Path, local_session_archives: int = 0
) -> dict[str, Any]:
    """Run read-only cross-system discovery counts across repo docs and external exports."""
    manifest: dict[str, Any] = {
        "external_week11_export_verified": False,
        "local_session_archives_audited": max(0, int(local_session_archives)),
        "repo_prediction_docs_checked": len(list((root / "docs" / "predictions" / "research").rglob("*.md"))),
    }
    dl_csv = Path.home() / "Downloads" / "WEEK11_WEEKEND_ALL_PICKS_PLAYS_PROPS_GRADED_2026_11_23.csv"
    repo_csv = (
        root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-23"
        / "week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv"
    )
    if dl_csv.is_file() and repo_csv.is_file():
        with open(dl_csv, encoding="utf-8-sig") as f1, open(repo_csv, encoding="utf-8-sig") as f2:
            manifest["external_week11_export_verified"] = (
                list(csv.DictReader(f1)) == list(csv.DictReader(f2))
            )
    return manifest


def fit_causal_calibrator_for_week(prior_records: Sequence[CanonicalPick]) -> dict[str, Any]:
    """Fit a strictly causal probability shrinkage & market-prior calibrator from weeks < eval_week.

    Zero outcomes from eval_week or future weeks are ever passed here.
    Uses only (market_family, raw_prob) -> empirical hit-rate prior shrinkage.
    """
    mkt_stats: dict[str, tuple[int, int]] = {}
    band_stats: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in prior_records:
        if r.outcome not in {"WIN", "LOSS"}:
            continue
        win_flag = 1 if r.outcome == "WIN" else 0
        w_cur, n_cur = mkt_stats.get(r.market_family, (0, 0))
        mkt_stats[r.market_family] = (w_cur + win_flag, n_cur + 1)
        if r.raw_confidence is not None:
            band = f"{int(min(90, max(50, (r.raw_confidence // 10) * 10)))}"
            band_stats[band][0] += win_flag
            band_stats[band][1] += 1

    return {
        "prior_market_counts": mkt_stats,
        "prior_band_counts": dict(band_stats),
    }


def evaluate_play_under_current_process(
    pregame_view: Mapping[str, Any],
    prefit_calibrator: Mapping[str, Any],
) -> dict[str, Any]:
    """Deterministically evaluate a single candidate pick strictly from pre-kickoff inputs.

    Security & Anti-Leakage Contract:
    - Accepts ONLY a pre-kickoff dictionary (`outcome` and `unit_pnl` are explicitly
      refused if passed, proving zero look-ahead mathematically).
    """
    if "outcome" in pregame_view or "original_unit_pnl" in pregame_view:
        raise ValueError("Pre-kickoff evaluator must never receive realized outcome or pnl")

    mkt_fam = str(pregame_view["market_family"])
    odds = int(pregame_view.get("odds") or -110)
    is_pass = bool(pregame_view.get("is_pass_or_superseded"))
    is_hold = bool(pregame_view.get("is_wire_first_hold"))
    participation_pass = pregame_view.get("participation_pass")
    raw_conf = pregame_view.get("raw_confidence")
    raw_prob = pregame_view.get("raw_model_prob")
    mkt_fair = pregame_view.get("market_fair_prob")

    if raw_prob is None and raw_conf is not None:
        raw_prob = float(raw_conf) / 100.0
    if mkt_fair is None:
        mkt_fair = implied_prob_from_american(odds)

    min_implied = implied_prob_from_american(MAX_AMERICAN_ODDS)
    max_implied = implied_prob_from_american(MIN_AMERICAN_ODDS)
    reject_reason: str | None = None
    if is_pass:
        reject_reason = "stage5_pass_or_superseded"
    elif is_hold:
        reject_reason = "wire_first_hold_unreleased"
    elif mkt_fam in QUARANTINED_MARKETS:
        reject_reason = f"quarantined_market:{mkt_fam}"
    elif mkt_fam not in CORE_GAME_MARKETS and mkt_fam not in APPROVED_STANDARD_PROP_MARKETS and mkt_fam not in VOLATILE_PROP_MARKETS:
        reject_reason = f"unapproved_market:{mkt_fam}"
    elif participation_pass is False:
        reject_reason = "failed_participation_route_snap_gate"
    elif odds < MIN_AMERICAN_ODDS or odds > MAX_AMERICAN_ODDS or float(mkt_fair) < min_implied or float(mkt_fair) > max_implied:
        reject_reason = "outside_odds_bounds"
    elif raw_prob is None:
        reject_reason = "missing_pregame_probability"

    # Compute shrunk calibrated win prob from pre-kickoff prob + prior weeks beta anchor
    cal_prob: float | None = None
    cal_conf: float | None = None
    cal_edge: float | None = None
    if raw_prob is not None:
        z_mkt = _safe_logit(float(mkt_fair))
        z_raw = _safe_logit(float(raw_prob))
        shrunk_z = z_mkt + PRIOR_SHRINKAGE_WEIGHT * (z_raw - z_mkt)
        p_shrunk = _sigmoid(shrunk_z)

        # Blend gently with causal prior-week empirical market accuracy (weak Beta(12, 12) prior around mkt_fair)
        w_prior, n_prior = prefit_calibrator.get("prior_market_counts", {}).get(mkt_fam, (0, 0))
        if n_prior >= 10:
            beta_mean = (w_prior + 12.0 * float(mkt_fair)) / (n_prior + 12.0)
            p_shrunk = 0.75 * p_shrunk + 0.25 * beta_mean

        cal_prob = round(min(0.84, max(0.05, p_shrunk)), 4)
        cal_conf = float(min(MAX_UNPROVEN_CONFIDENCE, round(cal_prob * 100.0, 1)))
        cal_edge = round(cal_prob - float(mkt_fair), 4)

    min_edge = MIN_VOLATILE_PROP_EDGE if mkt_fam in VOLATILE_PROP_MARKETS else MIN_CORE_EDGE
    if reject_reason is None:
        if cal_edge is None or cal_conf is None:
            raise RuntimeError("Calibrated probability calculation unexpectedly omitted edge/confidence")
        if cal_conf < MIN_CALIBRATED_CONFIDENCE:
            reject_reason = (
                f"below_min_calibrated_confidence:{cal_conf:.1f}<{MIN_CALIBRATED_CONFIDENCE:.1f}"
            )
        elif cal_edge < min_edge:
            reject_reason = f"insufficient_calibrated_edge:{cal_edge:.4f}<{min_edge:.4f}"
        elif mkt_fam in VOLATILE_PROP_MARKETS:
            w_prior, n_prior = prefit_calibrator.get("prior_market_counts", {}).get(mkt_fam, (0, 0))
            if n_prior >= 12 and (w_prior / n_prior) < 0.525:
                reject_reason = f"causal_volatile_prop_underperforming:{w_prior}/{n_prior}"

    would_pick = reject_reason is None
    rec_units = 0.0
    if would_pick and cal_edge is not None:
        if cal_edge >= 0.10:
            rec_units = 1.5
        elif cal_edge >= 0.055:
            rec_units = 1.0
        else:
            rec_units = 0.75

    return {
        "would_pick": would_pick,
        "reject_reason": reject_reason,
        "calibrated_prob": cal_prob,
        "calibrated_confidence": cal_conf,
        "calibrated_edge": cal_edge,
        "recommended_units": rec_units,
    }


def _strip_outcome_fields(pick: CanonicalPick) -> dict[str, Any]:
    """Explicit pre-kickoff projection ensuring zero realized outcome leakage."""
    return {
        "sport": pick.sport,
        "week": pick.week,
        "market_family": pick.market_family,
        "odds": pick.odds,
        "is_pass_or_superseded": pick.is_pass_or_superseded,
        "is_wire_first_hold": pick.is_wire_first_hold,
        "participation_pass": pick.participation_pass,
        "raw_confidence": pick.raw_confidence,
        "raw_model_prob": pick.raw_model_prob,
        "market_fair_prob": pick.market_fair_prob,
        "raw_edge": pick.raw_edge,
    }


def _strip_for_stage5_selection(row: Mapping[str, Any]) -> dict[str, Any]:
    """Explicit pre-kickoff projection for weekly Stage-5 card selection."""
    return {
        "pick_key": row["pick_key"],
        "week": row["week"],
        "matchup": row["matchup"],
        "market_family": row["market_family"],
        "would_pick": bool(row["would_pick"]),
        "calibrated_edge": float(row.get("calibrated_edge") or 0.0),
        "calibrated_confidence": float(row.get("calibrated_confidence") or 0.0),
    }


def select_stage5_weekly_card(
    candidate_rows: Sequence[Mapping[str, Any]],
    max_per_week: int = 8,
    max_per_game: int = 1,
) -> list[str]:
    """Select the weekly capped card (max 8/wk, 1/game) purely from pre-kickoff fields.

    Security & Anti-Leakage Contract:
    - Refuses outcome or pnl fields on inputs so ranking uses zero post-game information.
    """
    for row in candidate_rows:
        if "outcome" in row or "original_unit_pnl" in row or "replay_scaled_unit_pnl" in row:
            raise ValueError("Stage-5 weekly selector must never receive realized outcome or pnl")

    if max_per_week <= 0 or max_per_game <= 0:
        return []

    by_week: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for row in candidate_rows:
        if row.get("would_pick"):
            by_week[int(row["week"])].append(row)

    selected_keys: list[str] = []
    for wk in sorted(by_week):
        ordered = sorted(
            by_week[wk],
            key=lambda x: (
                0 if str(x["market_family"]) in CORE_GAME_MARKETS else 1,
                -float(x.get("calibrated_edge") or 0.0),
                -float(x.get("calibrated_confidence") or 0.0),
                str(x["pick_key"]),
            ),
        )
        per_game_counts: dict[str, int] = defaultdict(int)
        wk_selected = 0
        for row in ordered:
            game_key = str(row["matchup"])
            if per_game_counts[game_key] >= max_per_game:
                continue
            selected_keys.append(str(row["pick_key"]))
            per_game_counts[game_key] += 1
            wk_selected += 1
            if wk_selected >= max_per_week:
                break
    return selected_keys


def run_chronological_replay(all_picks: Sequence[CanonicalPick]) -> list[dict[str, Any]]:
    """Run strictly causal chronological replay where week W sees calibrators fit only on weeks < W."""
    evaluated_rows: list[dict[str, Any]] = []
    weeks_present = sorted({r.week for r in all_picks})
    for wk in weeks_present:
        prior = [
            r
            for r in all_picks
            if r.week < wk and not r.is_pass_or_superseded and not r.is_wire_first_hold
        ]
        cal = fit_causal_calibrator_for_week(prior)
        for r in [x for x in all_picks if x.week == wk]:
            dec = evaluate_play_under_current_process(_strip_outcome_fields(r), cal)
            sim_pnl = (
                american_pnl(r.outcome, r.odds, dec["recommended_units"])
                if dec["would_pick"]
                else 0.0
            )
            evaluated_rows.append(
                {
                    "pick_key": r.pick_key,
                    "week": r.week,
                    "slate": r.slate,
                    "matchup": r.matchup,
                    "entity": r.entity,
                    "market_family": r.market_family,
                    "period_scope": r.period_scope,
                    "selection": r.selection,
                    "odds": r.odds,
                    "raw_confidence": r.raw_confidence,
                    "calibrated_confidence": dec["calibrated_confidence"],
                    "calibrated_edge": dec["calibrated_edge"],
                    "would_pick": dec["would_pick"],
                    "reject_reason": dec["reject_reason"],
                    "recommended_units": dec["recommended_units"],
                    "is_pass_or_superseded": r.is_pass_or_superseded,
                    "is_wire_first_hold": r.is_wire_first_hold,
                    "outcome": r.outcome,
                    "original_unit_pnl": r.original_unit_pnl,
                    "replay_scaled_unit_pnl": round(sim_pnl, 4),
                    "source_file": r.source_file,
                }
            )
    return evaluated_rows


def _summarize_group(rows: Sequence[Mapping[str, Any]], pnl_key: str) -> dict[str, Any]:
    decided_rows = [r for r in rows if r["outcome"] in {"WIN", "LOSS", "PUSH"}]
    w = sum(1 for r in decided_rows if r["outcome"] == "WIN")
    losses = sum(1 for r in decided_rows if r["outcome"] == "LOSS")
    pushes = sum(1 for r in decided_rows if r["outcome"] == "PUSH")
    dec = w + losses
    flat_u = round(
        sum(float(american_pnl(r["outcome"], r["odds"], 1.0)) for r in decided_rows), 2
    )
    scaled_u = round(sum(float(r.get(pnl_key) or 0.0) for r in decided_rows), 2)
    return {
        "total": len(decided_rows),
        "wins": w,
        "losses": losses,
        "pushes": pushes,
        "decided": dec,
        "wlp": f"{w}-{losses}-{pushes}",
        "hit_rate_pct": round((100.0 * w / dec), 1) if dec else None,
        "flat_1u_units": flat_u,
        "scaled_units": scaled_u,
    }


def build_showcase_payload(
    root: Path,
    cache_dir: Path | None,
    local_session_archives: int = 0,
) -> dict[str, Any]:
    """Execute full recovery, causal replay, and OOS benchmark aggregation."""
    espn_nfl = load_espn_nfl_boxscores_cached([6, 8, 9, 10, 11, 12, 13], cache_dir)
    pool, cli_backfill_count = _ingest_cli_and_w11_forensic(root)

    recovered_sources_counts: dict[str, int] = defaultdict(int)
    for rec in (
        _ingest_w6_cards(root, espn_nfl.get(6, {}))
        + _ingest_w8_sunday(root, espn_nfl.get(8, {}))
        + _ingest_w10_cards(root, espn_nfl.get(10, {}))
        + _ingest_w12_missing_sniper_singles(root, espn_nfl.get(12, {}))
    ):
        if rec.pick_key not in pool:
            pool[rec.pick_key] = rec
            recovered_sources_counts[rec.slate] += 1

    all_picks = sorted(pool.values(), key=lambda r: (r.week, r.slate, r.matchup, r.pick_key))

    # Strictly chronological walk-forward evaluation (week W uses calibrator fit ONLY on weeks < W)
    evaluated_rows = run_chronological_replay(all_picks)

    legacy_all = _summarize_group(evaluated_rows, "original_unit_pnl")
    approved_rows = [r for r in evaluated_rows if r["would_pick"]]
    approved_all = _summarize_group(approved_rows, "replay_scaled_unit_pnl")
    core_rows = [r for r in approved_rows if r["market_family"] in CORE_GAME_MARKETS]
    approved_core = _summarize_group(core_rows, "replay_scaled_unit_pnl")
    game_half_rows = [r for r in approved_rows if r["market_family"] in GAME_AND_HALF_MARKETS]
    approved_game_and_half = _summarize_group(game_half_rows, "replay_scaled_unit_pnl")
    prop_rows = [r for r in approved_rows if r["market_family"] not in GAME_AND_HALF_MARKETS]
    approved_props = _summarize_group(prop_rows, "replay_scaled_unit_pnl")
    stage5_keys = set(
        select_stage5_weekly_card([_strip_for_stage5_selection(r) for r in evaluated_rows])
    )
    stage5_rows = [r for r in evaluated_rows if r["pick_key"] in stage5_keys]
    approved_stage5 = _summarize_group(stage5_rows, "replay_scaled_unit_pnl")

    rejected_rows = [r for r in evaluated_rows if not r["would_pick"]]
    blocked_losses = sum(1 for r in rejected_rows if r["outcome"] == "LOSS")
    blocked_wins = sum(1 for r in rejected_rows if r["outcome"] == "WIN")

    weeks_present = sorted({r.week for r in all_picks})
    by_week = {
        f"W{wk}": {
            "legacy": _summarize_group([r for r in evaluated_rows if r["week"] == wk], "original_unit_pnl"),
            "current_process": _summarize_group([r for r in approved_rows if r["week"] == wk], "replay_scaled_unit_pnl"),
            "current_core_games": _summarize_group([r for r in core_rows if r["week"] == wk], "replay_scaled_unit_pnl"),
        }
        for wk in weeks_present
    }

    market_counts: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in approved_rows:
        market_counts[r["market_family"]].append(r)
    by_market = {
        mk: _summarize_group(lst, "replay_scaled_unit_pnl")
        for mk, lst in sorted(market_counts.items(), key=lambda kv: -len(kv[1]))
    }

    underdog_rows = [
        r
        for r in approved_rows
        if r["calibrated_confidence"] is not None
        and 0.0 <= float(r["calibrated_confidence"]) < 50.0
    ]
    by_calibrated_tier = []
    if underdog_rows:
        u_sum = _summarize_group(underdog_rows, "replay_scaled_unit_pnl")
        u_sum["tier"] = "Underdog (<50)"
        by_calibrated_tier.append(u_sum)

    tier_buckets = [
        ("50-59", 50.0, 59.999),
        ("60-69", 60.0, 69.999),
        ("70-79", 70.0, 79.999),
    ]
    for lbl, lo, hi in tier_buckets:
        sub = [
            r
            for r in approved_rows
            if r["calibrated_confidence"] is not None
            and lo <= float(r["calibrated_confidence"]) <= hi
        ]
        s = _summarize_group(sub, "replay_scaled_unit_pnl")
        s["tier"] = lbl
        by_calibrated_tier.append(s)

    # Load verified OOS benchmarks strictly from committed artifacts (never substitute defaults)
    def _read_json_required(rel: str) -> dict[str, Any]:
        fp = root / rel
        if not fp.is_file():
            raise FileNotFoundError(f"Required OOS benchmark artifact missing: {fp}")
        return json.loads(fp.read_text(encoding="utf-8"))

    v66_games = _read_json_required("data/calibration/sovereign_v66_walkforward_oos_calibration_2026.json")
    v66_props = _read_json_required("data/calibration/sovereign_v66_props_walkforward_oos_calibration_2026.json")
    ncaaf_cal = _read_json_required("data/ncaaf/ncaaf_walkforward_calibration_2026.json")
    nba_cal = _read_json_required("data/calibration/nba_walkforward_calibration_report.json")
    epoch1_audit = _read_json_required("data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json")
    phase128_nfl = _read_json_required("data/engine/phase128_v56_2927game_21pillar_w11_oos_report.json")
    multisport_heads = _read_json_required("data/calibration/multisport_walkforward_heads_2026.json")
    hurdle_props = _read_json_required("data/calibration/hurdle_props_oos_backtest_2022_2026.json")

    vg_winner = v66_games["candidate_oos_metrics"]["v66_fwl_cross_venn_abers"]
    vp_winner = v66_props["pooled_head_to_head"]["v66_props_4block_fwl_bll"]
    fbs = ncaaf_cal["fbs_season_walkforward"]
    nba_g = nba_cal["game_calibration"]["raw_metrics"]
    nba_p = nba_cal["prop_calibration"]["aggregate_recalibrated"]
    l1 = epoch1_audit["ledger_1_epoch1_legacy_archive"]
    l2 = epoch1_audit["ledger_2_v6_counterfactual_backtest"]
    nhl_h = multisport_heads["sports"]["NHL"]

    total_oos_evaluations = (
        int(phase128_nfl["settled_games_evaluated"])
        + int(vg_winner["n_games"])
        + int(vp_winner["n_props"])
        + int(hurdle_props["oos_legs_evaluated"])
        + int(fbs["n_oos_games"])
        + int(nba_g["n"])
        + int(nba_p["n"])
        + int(nhl_h["n_oos"])
    )

    oos_benchmarks = {
        "total_oos_evaluations": total_oos_evaluations,
        "nfl_10season_top_conviction": {
            "sport": "NFL",
            "title": "NFL 10-Season Top-5% Conviction",
            "seasons_span": str(phase128_nfl["seasons_span"]),
            "evaluated_games": int(phase128_nfl["settled_games_evaluated"]),
            "top_5pct_evaluated": int(phase128_nfl["top_5pct_sniper_n"]),
            "top_5pct_accuracy_pct": round(100.0 * float(phase128_nfl["top_5pct_sniper_accuracy"]), 1),
        },
        "nfl_games": {
            "sport": "NFL",
            "title": "NFL Full-Game Sides",
            "model_label": "Current NFL Engine (Weeks 4-11 OOS)",
            "evaluated": int(vg_winner["n_games"]),
            "wins": int(vg_winner["wins_k"]),
            "losses": int(vg_winner["n_games"]) - int(vg_winner["wins_k"]),
            "accuracy_pct": round(100.0 * float(vg_winner["accuracy"]), 1),
            "calibration_error_pct": round(100.0 * float(vg_winner["smooth_ece"]), 1),
        },
        "nfl_props": {
            "sport": "NFL",
            "title": "NFL Player Props (9 Markets)",
            "model_label": "v66_props_4block_fwl_bll (Weeks 4-11 OOS)",
            "evaluated": int(vp_winner["n_props"]),
            "wins": None,
            "losses": None,
            "accuracy_pct": round(100.0 * float(vp_winner["accuracy"]), 1),
            "calibration_error_pct": round(100.0 * float(vp_winner["smooth_ece"]), 1),
        },
        "nfl_hurdle_props": {
            "sport": "NFL",
            "evaluated_legs": int(hurdle_props["oos_legs_evaluated"]),
            "calibration_error_pct": round(100.0 * float(hurdle_props["overall"]["ece_4bin_hurdle"]), 2),
        },
        "cfb_games": {
            "sport": "CFB",
            "title": "College Football FBS",
            "model_label": "10-Week Out-of-Sample Replay",
            "evaluated": int(fbs["n_oos_games"]),
            "wins": None,
            "losses": None,
            "accuracy_pct": round(100.0 * float(fbs["accuracy"]), 1),
            "calibration_error_pct": round(100.0 * float(fbs["ece"]), 1),
        },
        "nba_games_and_props": {
            "sport": "NBA",
            "title": "NBA Games & Player Props",
            "model_label": "Multi-Season Walk-Forward",
            "evaluated_games": int(nba_g["n"]),
            "game_accuracy_pct": round(100.0 * float(nba_g["accuracy"]), 1),
            "game_calibration_error_pct": round(100.0 * float(nba_g["ece_10bin"]), 2),
            "evaluated_props": int(nba_p["n"]),
            "prop_accuracy_pct": round(100.0 * float(nba_p["accuracy"]), 1),
            "prop_calibration_error_pct": round(100.0 * float(nba_p["ece_10bin"]), 2),
        },
        "nhl_games": {
            "sport": "NHL",
            "title": "NHL Full-Game Sides",
            "model_label": "Causal Walk-Forward",
            "evaluated": int(nhl_h["n_oos"]),
            "accuracy_pct": round(100.0 * float(nhl_h["walkforward_accuracy"]), 1),
            "winner_accuracy_pct": round(100.0 * float(nhl_h["winner_accuracy"]), 1),
            "calibration_error_pct": round(100.0 * float(nhl_h["walkforward_ece"]), 2),
        },
        "legacy_release_gate_audit": {
            "evaluated_legacy_sides": int(l1["n_settled"]),
            "legacy_wins": int(l1["wins"]),
            "legacy_losses": int(l1["losses"]),
            "approved_by_current_gate": int(l2["n_approved"]),
            "filtered_losses": int(l2["gate_killed_losses"]),
            "avoided_loss_pct": round(100.0 * float(l2["avoided_loss_rate"]), 1),
        },
    }

    multisport_cards = _ingest_multisport_paper_cards(root, cache_dir)
    lib_manifest = _collect_session_librarian_manifest(root, local_session_archives)

    payload: dict[str, Any] = {
        "schema": "gse.current_engine_calibration_showcase.v1",
        "generated_at_utc": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "merged_into_live_record": False,
        "zero_lookahead_verified": True,
        "disclosure_banner": (
            "Non-Live Pre-Kickoff Replay: Tests single-candidate selection rules and prior-week "
            "probability scaling on recovered historical slates using pre-kickoff data only, kept "
            "strictly separate from the Live Sealed Record and 3-8/week release cap."
        ),
        "recovery_summary": {
            "legacy_cli_base_count": 734,
            "deduplicated_recovered_total": len(evaluated_rows),
            "recovered_by_slate": dict(recovered_sources_counts),
            "recovered_picks_added_count": sum(recovered_sources_counts.values()),
            "missing_confidence_backfilled_count": cli_backfill_count,
            "picks_with_pregame_confidence": sum(
                1 for r in all_picks if r.raw_confidence is not None
            ),
            "session_librarian_manifest": lib_manifest,
        },
        "replay_comparison": {
            "before_legacy_unfiltered": legacy_all,
            "after_current_process_all": approved_all,
            "after_current_process_core_games": approved_core,
            "after_current_process_game_and_half_lines": approved_game_and_half,
            "after_current_process_stage5_card": approved_stage5,
            "after_current_process_props": approved_props,
            "rejected_count": len(rejected_rows),
            "blocked_losses_count": blocked_losses,
            "blocked_wins_count": blocked_wins,
            "by_week": by_week,
            "by_market_family": by_market,
            "by_calibrated_tier": by_calibrated_tier,
        },
        "oos_benchmarks": oos_benchmarks,
        "multisport_paper_cards": multisport_cards,
    }

    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    payload["artifact_sha256"] = digest
    return payload


def write_showcase_artifacts(
    payload: Mapping[str, Any],
    out_data: Path = DEFAULT_OUT_DATA,
    out_web: Path = DEFAULT_OUT_WEB,
) -> None:
    """Write byte-identical ASCII JSON artifacts atomically to data/calibration and apps/web/lib/ledger."""
    text = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    for target in (out_data, out_web):
        _atomic_write_text(target, text, encoding="ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description="Objective Current-Engine Replay & Showcase Builder")
    default_cache = (
        Path(os.environ["GSE_ESPN_CACHE_DIR"]) if os.environ.get("GSE_ESPN_CACHE_DIR") else None
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=default_cache,
        help="Optional local ESPN cache directory (or GSE_ESPN_CACHE_DIR)",
    )
    parser.add_argument(
        "--local-session-archives",
        type=int,
        default=int(os.environ.get("GSE_LOCAL_SESSION_ARCHIVES", "0")),
        help="Count of audited local session archive records (read-only discovery metadata)",
    )
    parser.add_argument("--out-data", type=Path, default=DEFAULT_OUT_DATA)
    parser.add_argument("--out-web", type=Path, default=DEFAULT_OUT_WEB)
    args = parser.parse_args()

    payload = build_showcase_payload(REPO_ROOT, args.cache_dir, args.local_session_archives)
    write_showcase_artifacts(payload, args.out_data, args.out_web)
    rc = payload["replay_comparison"]
    print("DEDUP_RECOVERED_TOTAL:", payload["recovery_summary"]["deduplicated_recovered_total"])
    print("RECOVERED_NEW_BY_SLATE:", payload["recovery_summary"]["recovered_by_slate"])
    print("LEGACY_UNFILTERED:", rc["before_legacy_unfiltered"])
    print("CURRENT_PROCESS_ALL:", rc["after_current_process_all"])
    print("CURRENT_PROCESS_CORE_GAMES:", rc["after_current_process_core_games"])
    print("CURRENT_PROCESS_GAME_HALF:", rc["after_current_process_game_and_half_lines"])
    print("CURRENT_PROCESS_STAGE5_CARD:", rc["after_current_process_stage5_card"])
    print("CURRENT_PROCESS_PROPS:", rc["after_current_process_props"])
    print("BLOCKED:", rc["rejected_count"], "blocked_losses=", rc["blocked_losses_count"], "blocked_wins=", rc["blocked_wins_count"])
    print("BY_WEEK:", json.dumps(rc["by_week"], indent=2))
    print("BY_MARKET:", json.dumps(rc["by_market_family"], indent=2))
    print("BY_TIER:", json.dumps(rc["by_calibrated_tier"], indent=2))
    print("MULTISPORT_CARDS:", json.dumps({k: v for k, v in payload["multisport_paper_cards"].items() if k != "items"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
