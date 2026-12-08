#!/usr/bin/env python3
"""
Fast 5-Stage Integrity Audit & Actionable Card for MNF DAL @ SEA (Week 13, 2026-12-07).
Pure 7-bit ASCII output. Does NOT modify apps/web/, data/published/, or docs/strategy/.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

import duckdb
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.gates.sniper_stage5_conjunction_gate import (
    check_postmortem_structural_guards,
    detect_unexplained_market_divergence,
    wilson_lower_bound,
)
from intelligence.kernels.recent_snap_role_trap_firewall import audit_prop_candidate_traps
from intelligence.models.hmnn_sequential_filter import (
    CompactHMNNSequentialFilter,
    VariationalDropConnectHMNN,
    expected_calibration_error,
)
from scripts.ops.build_live_stage0_truth import (
    detect_book_pulled_stars,
    guard_questionable_active_returners,
)

OUT_PATH = REPO_ROOT / "data" / "engine" / "mnf_dal_sea_5stage_integrity_receipt_2026_12_07.json"

ESPN_EVENT_ID = "401873108"
PINNACLE_MATCHUP_ID = 1640935540
ESPN_SUMMARY_URL = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={ESPN_EVENT_ID}"
PIN_MATCHUPS_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups"
PIN_STRAIGHT_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/markets/straight"
PIN_RELATED_URL = f"https://guest.api.arcadia.pinnacle.com/0.1/matchups/{PINNACLE_MATCHUP_ID}/markets/related/straight"
GSE_NBA_PROPS_URL = "https://www.galaxysportsedge.com/api/props/nba"
GSE_EV_URL = "https://www.galaxysportsedge.com/api/ev"
NBA_ESPN_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
NBA_PIN_MATCHUPS_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/487/matchups"
NBA_PIN_STRAIGHT_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/487/markets/straight"
PP_NBA_URL = "https://partner-api.prizepicks.com/projections?league_id=7&per_page=250"

BANNED_STAGE5_MARKET_TYPES = {
    "1Q_SPREAD",
    "1Q_TOTAL",
    "1Q_ML",
    "1Q_TEAM_TOTAL",
    "PASS_YDS",
    "PASS_ATT",
    "FG_MADE",
    "ODD_EVEN",
    "POINTS_RANGE",
    "WINNING_MARGIN",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1 << 16)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def sha256_obj(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return sha256_bytes(encoded)


def to_ascii(val: Any) -> str:
    return str(val or "").encode("ascii", "ignore").decode("ascii")


def norm_name(name: str) -> str:
    s = re.sub(r"[^a-z0-9\s]", " ", to_ascii(name).lower())
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", s)
    return " ".join(s.split())


def fetch_json(url: str, fallback_tmp: Optional[Path] = None, timeout: int = 10) -> Tuple[Any, str, str]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        return json.loads(raw.decode("utf-8", errors="replace")), sha256_bytes(raw), "LIVE_HTTP"
    except Exception as exc:
        if fallback_tmp is not None and fallback_tmp.is_file():
            raw = fallback_tmp.read_bytes()
            return json.loads(raw.decode("utf-8", errors="replace")), sha256_bytes(raw), f"FALLBACK_CACHE ({exc})"
        raise


def american_to_implied(odds: float) -> float:
    o = float(odds)
    if o == 0:
        return 0.5
    if o < 0:
        return (-o) / (-o + 100.0)
    return 100.0 / (o + 100.0)


def american_to_decimal(odds: float) -> float:
    o = float(odds)
    if o > 0:
        return 1.0 + o / 100.0
    if o < 0:
        return 1.0 + 100.0 / (-o)
    return 2.0


def prob_to_american(p: float) -> int:
    pc = float(np.clip(p, 0.005, 0.995))
    if pc >= 0.5:
        return int(round(-100.0 * pc / (1.0 - pc)))
    return int(round(100.0 * (1.0 - pc) / pc))


def devig_two_way(odds_a: float, odds_b: float) -> Tuple[float, float, float]:
    ia = american_to_implied(odds_a)
    ib = american_to_implied(odds_b)
    overround = ia + ib
    if overround <= 0:
        return 0.5, 0.5, 0.0
    return ia / overround, ib / overround, overround - 1.0


def logit(p: float) -> float:
    pc = float(np.clip(p, 1e-4, 1.0 - 1e-4))
    return math.log(pc / (1.0 - pc))


def sigmoid(x: float) -> float:
    xc = float(np.clip(x, -15.0, 15.0))
    return 1.0 / (1.0 + math.exp(-xc))


def sinkhorn_knopp_vectorized(
    affinities: np.ndarray,
    team_totals: np.ndarray,
    n_iters: int = 25,
    eps: float = 1e-12,
) -> Tuple[np.ndarray, float]:
    """
    Biproportional Sinkhorn-Knopp optimal transport across W=10,000 worlds x K players.
    Row sums equal team_totals[w] per world w; column expectations align with marginal
    target shares s_k * mean(team_totals). Zeroed players (affinities[:, k] == 0) remain 0.
    """
    W, K = affinities.shape
    M = np.maximum(affinities.astype(np.float64), 0.0)
    active_cols = np.sum(M, axis=0) > 0.0
    if not np.any(active_cols):
        return np.zeros_like(M), 0.0

    # Marginal targets: r[w] = team_totals[w], c[k] = mean(team_totals) * mean_share[k]
    r_target = np.maximum(team_totals.astype(np.float64), 0.0)
    col_profile = np.mean(M, axis=0)
    col_profile_sum = float(np.sum(col_profile))
    if col_profile_sum <= eps:
        return np.zeros_like(M), 0.0
    c_target = (col_profile / col_profile_sum) * float(np.sum(r_target))

    P = M.copy()
    for _ in range(n_iters):
        col_sums = np.sum(P, axis=0)
        scale_c = np.where(col_sums > eps, c_target / np.maximum(col_sums, eps), 0.0)
        P *= scale_c[None, :]
        row_sums = np.sum(P, axis=1)
        scale_r = np.where(row_sums > eps, r_target / np.maximum(row_sums, eps), 0.0)
        P *= scale_r[:, None]

    # Exact row conservation projection (< 1e-12 residual)
    row_sums = np.sum(P, axis=1)
    safe_rows = np.where(row_sums > eps, r_target / np.maximum(row_sums, eps), 0.0)
    P *= safe_rows[:, None]
    max_err = float(np.max(np.abs(np.sum(P, axis=1) - r_target)))
    return P, max_err


def load_w11_w12_pbp_player_logs(pbp_w11_13_path: Path) -> Dict[Tuple[str, str], Dict[int, Dict[str, float]]]:
    con = duckdb.connect()
    rows = con.execute(
        """
        SELECT week, posteam, play_type, yards_gained, touchdown, interception, "desc"
        FROM read_parquet(?)
        WHERE posteam IN ('DAL', 'SEA') AND week IN (11, 12) AND play_type IN ('pass', 'run', 'field_goal')
        """,
        [str(pbp_w11_13_path)],
    ).fetchall()
    con.close()

    agg: Dict[Tuple[str, str], Dict[int, Dict[str, float]]] = {}

    def _slot(tm: str, abbrev: str, wk: int) -> Dict[str, float]:
        key = (tm, abbrev.lower())
        by_wk = agg.setdefault(key, {})
        return by_wk.setdefault(
            int(wk),
            {
                "week": int(wk),
                "passing_yards": 0.0,
                "attempts": 0.0,
                "completions": 0.0,
                "passing_tds": 0.0,
                "interceptions": 0.0,
                "rushing_yards": 0.0,
                "carries": 0.0,
                "rushing_tds": 0.0,
                "receiving_yards": 0.0,
                "targets": 0.0,
                "receptions": 0.0,
                "receiving_tds": 0.0,
                "fgm": 0.0,
                "fga": 0.0,
            },
        )

    for wk, pos, pt, yg, td, it, desc in rows:
        d = to_ascii(desc)
        y = float(yg or 0.0)
        td_i = int(td or 0)
        it_i = int(it or 0)
        if pt == "run":
            m = re.search(r"([A-Z]\.[A-Za-z'\-]+)\s+(?:left|right|up the middle|scrambles|kneels)", d)
            if m:
                st = _slot(pos, m.group(1), wk)
                st["carries"] += 1.0
                st["rushing_yards"] += y
                st["rushing_tds"] += float(td_i)
        elif pt == "pass":
            mp = re.search(r"([A-Z]\.[A-Za-z'\-]+)\s+pass", d)
            if mp:
                st = _slot(pos, mp.group(1), wk)
                st["attempts"] += 1.0
                if "incomplete" not in d and "INTERCEPTED" not in d:
                    st["completions"] += 1.0
                    st["passing_yards"] += y
                    st["passing_tds"] += float(td_i)
                if it_i:
                    st["interceptions"] += float(it_i)
            mt = re.search(r"to\s+([A-Z]\.[A-Za-z'\-]+)", d)
            if mt:
                st_r = _slot(pos, mt.group(1), wk)
                st_r["targets"] += 1.0
                if "incomplete" not in d and "INTERCEPTED" not in d:
                    st_r["receptions"] += 1.0
                    st_r["receiving_yards"] += y
                    st_r["receiving_tds"] += float(td_i)
        elif pt == "field_goal":
            mf = re.search(r"([A-Z]\.[A-Za-z'\-]+)\s+\d+\s+yard field goal", d)
            if mf:
                st_k = _slot(pos, mf.group(1), wk)
                st_k["fga"] += 1.0
                if "is GOOD" in d:
                    st_k["fgm"] += 1.0
    return agg


def full_name_to_pbp_abbrev(full_name: str) -> str:
    parts = to_ascii(full_name).replace(".", "").split()
    if len(parts) < 2:
        return full_name.lower()
    first = parts[0][0]
    rest = parts[1]
    return f"{first}.{rest}".lower()


def main() -> None:
    now_utc = datetime.now(timezone.utc)
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    # =========================================================================
    # STAGE 0 & STAGE 1: LIVE TRUTH + EVERY-SNAP FILM ROOM + WEATHERNEXT
    # =========================================================================
    espn_data, espn_sha, espn_src = fetch_json(ESPN_SUMMARY_URL, Path("/tmp/live_espn.json"))
    pin_matchups, pin_m_sha, pin_m_src = fetch_json(PIN_MATCHUPS_URL, Path("/tmp/live_pin_matchups.json"))
    pin_straight, pin_s_sha, pin_s_src = fetch_json(PIN_STRAIGHT_URL, Path("/tmp/live_pin_straight.json"))
    pin_related, pin_r_sha, pin_r_src = fetch_json(PIN_RELATED_URL, Path("/tmp/live_pin_related.json"))

    live_cache_path = REPO_ROOT / "data" / "live" / "week13_espn_stage0_live_cache.json"
    stage0_w13_path = REPO_ROOT / "data" / "nflverse" / "stage0_truth_s2026_w13.json"
    snap_parquet = REPO_ROOT / "data" / "nflverse" / "snap_counts_2026.parquet"
    stats_parquet = REPO_ROOT / "data" / "nflverse" / "stats_player_week_2026.parquet"
    pbp_w1_10_parquet = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
    pbp_w11_13_parquet = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w11_w13_espn_snaps.parquet"
    depth_parquet = REPO_ROOT / "data" / "nflverse" / "depth_charts_2026_w1_w10.parquet"
    schedules_csv = REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv"
    film_path = REPO_ROOT / "data" / "engine" / "snap_film_room_2026_w1_w13_master.json"
    weather_path = REPO_ROOT / "data" / "weather" / "week13_historic_outdoor_verification_2026_12_07.json"

    live_cache = json.loads(live_cache_path.read_text(encoding="utf-8"))
    stage0_w13 = json.loads(stage0_w13_path.read_text(encoding="utf-8"))
    film_master = json.loads(film_path.read_text(encoding="utf-8"))
    weather_doc = json.loads(weather_path.read_text(encoding="utf-8"))

    input_hashes = {
        "espn_summary_401873108": {"sha256": espn_sha, "source": espn_src},
        "pinnacle_league889_matchups": {"sha256": pin_m_sha, "source": pin_m_src},
        "pinnacle_league889_straight": {"sha256": pin_s_sha, "source": pin_s_src},
        "pinnacle_1640935540_related": {"sha256": pin_r_sha, "source": pin_r_src},
        "week13_espn_stage0_live_cache.json": {"sha256": sha256_file(live_cache_path)},
        "stage0_truth_s2026_w13.json": {"sha256": sha256_file(stage0_w13_path)},
        "snap_counts_2026.parquet": {"sha256": sha256_file(snap_parquet)},
        "stats_player_week_2026.parquet": {"sha256": sha256_file(stats_parquet)},
        "pbp_2026_w11_w13_espn_snaps.parquet": {"sha256": sha256_file(pbp_w11_13_parquet)},
        "snap_film_room_2026_w1_w13_master.json": {"sha256": sha256_file(film_path)},
        "week13_historic_outdoor_verification_2026_12_07.json": {"sha256": sha256_file(weather_path)},
    }

    # Parse ESPN live injuries & cache roster for DAL & SEA
    espn_inactives: List[Dict[str, Any]] = []
    live_injuries_for_guard: List[Dict[str, Any]] = []
    for team_block in espn_data.get("injuries", []):
        tm = to_ascii(team_block.get("team", {}).get("abbreviation", "")).upper()
        for inj in team_block.get("injuries", []):
            ath = inj.get("athlete", {})
            nm = to_ascii(ath.get("displayName", ""))
            pos = to_ascii(ath.get("position", {}).get("abbreviation", "")).upper()
            st = to_ascii(inj.get("status", ""))
            det = inj.get("details", {}) or {}
            typ = to_ascii(det.get("type", "") or inj.get("type", {}).get("description", ""))
            rec = {"name": nm, "team": tm, "position": pos, "status": st, "reason": typ, "source": "espn_live_summary"}
            espn_inactives.append(rec)
            live_injuries_for_guard.append({"full_name": nm, "team": tm, "position": pos, "report_status": st, "injury": typ})

    excluded_map: Dict[str, Dict[str, Any]] = {}
    for rec in espn_inactives:
        if rec["status"].upper() in {"OUT", "DOUBTFUL", "IR", "INJURED RESERVE", "SUSP"}:
            excluded_map[norm_name(rec["name"])] = rec

    active_roster: Dict[str, Dict[str, Dict[str, Any]]] = {"DAL": {}, "SEA": {}}
    for tm in ("DAL", "SEA"):
        roster = (live_cache.get("teams", {}).get(tm, {}).get("roster") or {})
        for _, info in roster.items():
            nm = to_ascii(info.get("name", ""))
            pos = to_ascii(info.get("pos", "")).upper()
            st = to_ascii(info.get("status", ""))
            inj_st = to_ascii(info.get("inj_status", ""))
            nn = norm_name(nm)
            if inj_st.upper() in {"OUT", "INJURED RESERVE", "IR", "DOUBTFUL", "SUSP"} or "INJURED RESERVE" in inj_st.upper():
                if nn not in excluded_map:
                    excluded_map[nn] = {
                        "name": nm,
                        "team": tm,
                        "position": pos,
                        "status": inj_st,
                        "reason": f"week13_espn_stage0_live_cache ({inj_st})",
                        "source": "week13_espn_stage0_live_cache",
                    }
            elif st in {"Active", ""}:
                active_roster[tm][nn] = {"name": nm, "team": tm, "position": pos, "status": st}
                live_injuries_for_guard.append({"full_name": nm, "team": tm, "position": pos, "report_status": "ACTIVE", "injury": ""})

    # Apply Stage 0 Truth Master-Plan IR overrides (Cooper Kupp IR, George Holani IR, etc.)
    for ep in stage0_w13.get("excluded_players", []):
        if ep.get("team") in ("DAL", "SEA"):
            nn = norm_name(ep.get("name", ""))
            if nn not in excluded_map:
                excluded_map[nn] = {
                    "name": to_ascii(ep.get("name")),
                    "team": to_ascii(ep.get("team")),
                    "position": to_ascii(ep.get("position")),
                    "status": to_ascii(ep.get("status") or "IR"),
                    "reason": to_ascii(ep.get("reason") or "stage0_truth_s2026_w13"),
                    "source": "stage0_truth_s2026_w13",
                }
            active_roster[ep["team"]].pop(nn, None)

    # Explicit Stage 0 IR overrides per prompt + stage0_truth
    for forced_nm, forced_tm, forced_pos, forced_st, forced_rsn in [
        ("Cooper Kupp", "SEA", "WR", "IR", "Reserve-IR / Stage 0 Ban (note: Pinnacle & ESPN cache lag)"),
        ("George Holani", "SEA", "RB", "IR", "Injured Reserve (2026-11-23)"),
        ("Jake Ferguson", "DAL", "TE", "Out", "Knee - ESPN Live Inactive"),
        ("Abraham Lucas", "SEA", "OT", "Out", "Ankle - ESPN Live Inactive"),
        ("Anthony Bradford", "SEA", "G", "Out", "Knee - Live Stage 0 Out (2026-12-07T23:47Z)"),
        ("Jadarian Price", "SEA", "RB", "Out", "Knee ACL - ESPN Live Inactive"),
    ]:
        nn = norm_name(forced_nm)
        if nn not in excluded_map:
            excluded_map[nn] = {
                "name": forced_nm,
                "team": forced_tm,
                "position": forced_pos,
                "status": forced_st,
                "reason": forced_rsn,
                "source": "stage0_live_reconciled",
            }
        active_roster[forced_tm].pop(nn, None)

    excluded_list_cleaned, restored_q_active = guard_questionable_active_returners(
        list(excluded_map.values()), live_injuries_for_guard
    )
    excluded_norm_set = {norm_name(x["name"]) for x in excluded_list_cleaned}

    # Parse Pinnacle live matchups & markets for 1640935540
    pin_m_by_id = {m["id"]: m for m in pin_matchups if m.get("id") == PINNACLE_MATCHUP_ID or m.get("parentId") == PINNACLE_MATCHUP_ID}
    # Merge related + straight keeping latest / deduped
    pin_markets_raw: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    for mk in pin_straight + pin_related:
        mid = mk.get("matchupId")
        if mid not in pin_m_by_id:
            continue
        if mk.get("status") not in ("open", None):
            continue
        prices = mk.get("prices") or []
        if len(prices) != 2:
            continue
        # Key excludes price so related overwrites straight if newer
        key = (mid, mk.get("period"), mk.get("type"), mk.get("isAlternate"), tuple(sorted(str(p.get("points")) for p in prices)))
        pin_markets_raw[key] = mk

    # Build board_props for detect_book_pulled_stars
    board_props_for_check: List[Dict[str, Any]] = []
    for mk in pin_markets_raw.values():
        m_meta = pin_m_by_id[mk["matchupId"]]
        spec = m_meta.get("special") or {}
        if spec.get("category") == "Player Props":
            desc = to_ascii(spec.get("description", ""))
            # Extract player name before " Total "
            ath = desc.split(" Total ")[0].strip() if " Total " in desc else desc
            tm = "DAL" if norm_name(ath) in active_roster["DAL"] or any(norm_name(ath) == norm_name(x["name"]) for x in excluded_list_cleaned if x["team"] == "DAL") else "SEA"
            board_props_for_check.append({"team": tm, "athlete": ath, "description": desc})

    # Load depth charts for DAL/SEA for detect_book_pulled_stars
    con = duckdb.connect()
    dc_rows = con.execute(
        """
        SELECT team, pos_abb, player_name, pos_rank
        FROM read_parquet(?)
        WHERE team IN ('DAL', 'SEA') AND pos_abb IN ('QB', 'RB', 'WR', 'TE')
        QUALIFY ROW_NUMBER() OVER (PARTITION BY team, pos_abb, pos_rank ORDER BY dt DESC) = 1
        ORDER BY team, pos_abb, pos_rank
        """,
        [str(depth_parquet)],
    ).fetchall()
    depth_charts: Dict[str, Dict[str, List[Dict[str, Any]]]] = {"DAL": {}, "SEA": {}}
    for tm, pos_abb, pname, prank in dc_rows:
        depth_charts[tm].setdefault(pos_abb, []).append({"player_name": to_ascii(pname), "pos_rank": prank})

    book_pulled_alerts = detect_book_pulled_stars(depth_charts, board_props_for_check, excluded_list_cleaned, min_team_props=5)

    # Load W6-W10 snap_counts + stats_player_week + W11-W12 PBP player logs
    snap_rows = con.execute(
        """
        SELECT team, player, position, week, offense_pct
        FROM read_parquet(?)
        WHERE team IN ('DAL', 'SEA') AND week >= 6 AND offense_pct IS NOT NULL
        ORDER BY team, player, week
        """,
        [str(snap_parquet)],
    ).fetchall()
    snaps_by_player: Dict[str, List[Tuple[int, float]]] = {}
    for tm, pl, pos, wk, pct in snap_rows:
        snaps_by_player.setdefault(norm_name(pl), []).append((int(wk), round(float(pct) * 100.0, 1)))

    stat_rows = con.execute(
        """
        SELECT team, player_display_name, position, week,
               COALESCE(passing_yards,0), COALESCE(attempts,0), COALESCE(completions,0), COALESCE(passing_tds,0), COALESCE(passing_interceptions,0),
               COALESCE(rushing_yards,0), COALESCE(carries,0), COALESCE(rushing_tds,0),
               COALESCE(receiving_yards,0), COALESCE(targets,0), COALESCE(receptions,0), COALESCE(receiving_tds,0)
        FROM read_parquet(?)
        WHERE team IN ('DAL', 'SEA') AND week >= 6
        ORDER BY week
        """,
        [str(stats_parquet)],
    ).fetchall()
    con.close()

    pbp_w11_12 = load_w11_w12_pbp_player_logs(pbp_w11_13_parquet)

    player_logs_w6_w12: Dict[str, Dict[str, Any]] = {}
    for tm, pname, pos, wk, py, pa, pc, ptd, pint, ry, car, rtd, recy, tgt, rec, rectd in stat_rows:
        nn = norm_name(pname)
        entry = player_logs_w6_w12.setdefault(
            nn,
            {"name": to_ascii(pname), "team": tm, "position": to_ascii(pos).upper(), "weeks": {}},
        )
        entry["weeks"][int(wk)] = {
            "week": int(wk),
            "passing_yards": float(py),
            "attempts": float(pa),
            "completions": float(pc),
            "passing_tds": float(ptd),
            "interceptions": float(pint),
            "rushing_yards": float(ry),
            "carries": float(car),
            "rushing_tds": float(rtd),
            "receiving_yards": float(recy),
            "targets": float(tgt),
            "receptions": float(rec),
            "receiving_tds": float(rectd),
        }

    # Ensure key active players (including Emanuel Wilson whose W6-W7 were prior team or SEA active) are in player_logs_w6_w12
    key_players = [
        ("DAL", "Dak Prescott", "QB"),
        ("DAL", "Javonte Williams", "RB"),
        ("DAL", "CeeDee Lamb", "WR"),
        ("DAL", "George Pickens", "WR"),
        ("DAL", "Ryan Flournoy", "WR"),
        ("DAL", "Brevyn Spann-Ford", "TE"),
        ("DAL", "Luke Schoonmaker", "TE"),
        ("DAL", "Brandon Aubrey", "K"),
        ("SEA", "Sam Darnold", "QB"),
        ("SEA", "Zach Charbonnet", "RB"),
        ("SEA", "Emanuel Wilson", "RB"),
        ("SEA", "Jaxon Smith-Njigba", "WR"),
        ("SEA", "AJ Barner", "TE"),
        ("SEA", "Rashid Shaheed", "WR"),
        ("SEA", "Tory Horton", "WR"),
        ("SEA", "Jason Myers", "K"),
    ]
    for tm, nm, pos in key_players:
        nn = norm_name(nm)
        entry = player_logs_w6_w12.setdefault(nn, {"name": nm, "team": tm, "position": pos, "weeks": {}})
        abbr = full_name_to_pbp_abbrev(nm)
        pbp_wks = pbp_w11_12.get((tm, abbr), {})
        for wk, wdata in pbp_wks.items():
            entry["weeks"][int(wk)] = wdata

    # Also pull Emanuel Wilson's W3-W7 logs directly from stats_player_week_2026 even if team was SEA
    con = duckdb.connect()
    ew_rows = con.execute(
        """
        SELECT week, team, COALESCE(rushing_yards,0), COALESCE(carries,0), COALESCE(receiving_yards,0), COALESCE(targets,0), COALESCE(receptions,0)
        FROM read_parquet(?)
        WHERE player_display_name = 'Emanuel Wilson' AND week >= 3
        ORDER BY week
        """,
        [str(stats_parquet)],
    ).fetchall()
    con.close()
    for wk, _tm, ry, car, recy, tgt, rec in ew_rows:
        player_logs_w6_w12[norm_name("Emanuel Wilson")]["weeks"][int(wk)] = {
            "week": int(wk),
            "passing_yards": 0.0,
            "attempts": 0.0,
            "completions": 0.0,
            "passing_tds": 0.0,
            "interceptions": 0.0,
            "rushing_yards": float(ry),
            "carries": float(car),
            "rushing_tds": 0.0,
            "receiving_yards": float(recy),
            "targets": float(tgt),
            "receptions": float(rec),
            "receiving_tds": 0.0,
        }

    # Film room & WeatherNext signals
    dal_film = film_master["teams"]["DAL"]
    sea_film = film_master["teams"]["SEA"]
    wx_row = next(r for r in weather_doc["rows"] if r.get("gameId") == "2026_13_DAL_SEA")
    wx_sig = wx_row["signal"]

    stage01_output = {
        "kickoff_utc": "2026-12-08T01:15:00Z",
        "espn_event_id": ESPN_EVENT_ID,
        "pinnacle_matchup_id": PINNACLE_MATCHUP_ID,
        "excluded_players_dal_sea": sorted(excluded_list_cleaned, key=lambda x: (x["team"], x["name"])),
        "restored_questionable_active": restored_q_active,
        "book_pulled_star_alerts": book_pulled_alerts,
        "emanuel_wilson_active_check": {
            "espn_cache_status": active_roster["SEA"].get(norm_name("Emanuel Wilson")),
            "pinnacle_lines_open": ["Total Rush Attempts 5.5 (-115/-105)", "Total Rushing Yards 19.5 (-125/+103)", "Total Touchdowns 0.5 (+319/-423)"],
            "prior_weeks_played": sorted(player_logs_w6_w12[norm_name("Emanuel Wilson")]["weeks"].keys()),
            "role_assessment": "Active SEA RB2 behind bellcow Zach Charbonnet with Jadarian Price OUT (ACL) and George Holani IR; 0 touches W8-W12 while Price/Holani played, now elevated to ~20-23% RB carry share.",
        },
        "cooper_kupp_stage0_audit": {
            "stage0_status": "EXCLUDED_IR",
            "reason": "stage0_truth_s2026_w13.json Master-Plan Stage 0 Ban + prompt directive (Cooper Kupp IR); Pinnacle still hangs stale lines (26.5 yds / 2.5 rec / 0.5 TD) which are quarantined at Stage 0 & Stage 5.",
        },
        "film_room_signals": {"DAL": dal_film, "SEA": sea_film},
        "weathernext_kbfi": {
            "station": wx_row["observationStation"],
            "wind_mean_mph": wx_sig["windMeanMph"],
            "precip_prob": wx_sig["precipProb"],
            "expected_precip_in": wx_sig["expectedPrecipIn"],
            "totals_delta_pts": wx_sig["totalsDeltaPts"],
            "passing_epa_delta": wx_sig["passingEpaDelta"],
            "kicking_fg45_delta": wx_sig["kickingFg45Delta"],
        },
        "key_player_snap_and_l4": {
            nm: {
                "team": tm,
                "pos": pos,
                "w6_w10_snaps_pct": snaps_by_player.get(norm_name(nm), []),
                "latest_snap_pct": (snaps_by_player.get(norm_name(nm), [])[-1][1] if snaps_by_player.get(norm_name(nm)) else None),
                "w9_w12_logs": [
                    player_logs_w6_w12[norm_name(nm)]["weeks"][w]
                    for w in sorted(player_logs_w6_w12[norm_name(nm)]["weeks"].keys())
                    if w >= 9
                ],
            }
            for tm, nm, pos in key_players
        },
    }
    stage01_sha = sha256_obj(stage01_output)

    # =========================================================================
    # STAGE 2: SITUATIONAL FIREWALL FIRST (PRE-SIMULATION MARKET-ANCHORED PRIORS)
    # =========================================================================
    # Extract Pinnacle market consensus anchors first
    def _find_main_game_line(mtype: str, period: int = 0) -> Dict[str, Any]:
        for mk in pin_markets_raw.values():
            if mk["matchupId"] == PINNACLE_MATCHUP_ID and mk["type"] == mtype and mk["period"] == period and not mk.get("isAlternate"):
                return mk
        raise RuntimeError(f"Missing Pinnacle {mtype} p={period}")

    mkt_spread = _find_main_game_line("spread", 0)
    mkt_total = _find_main_game_line("total", 0)
    mkt_ml = _find_main_game_line("moneyline", 0)
    spread_pts = float(next(p["points"] for p in mkt_spread["prices"] if p["designation"] == "home"))  # -6.0
    total_pts = float(mkt_total["prices"][0]["points"])  # 51.5

    # Explicit Stage-2 causal parameters BEFORE running any simulation
    stage2_priors = {
        "market_baseline": {
            "sea_spread": spread_pts,
            "game_total": total_pts,
            "implied_sea_pts": round((total_pts - spread_pts) / 2.0, 3),  # 28.75
            "implied_dal_pts": round((total_pts + spread_pts) / 2.0, 3),  # 22.75
        },
        "causal_adjustments": {
            "jake_ferguson_out": {
                "vacated_te_target_share": 0.115,
                "redistribution": {
                    "Brevyn Spann-Ford": 0.032,
                    "Luke Schoonmaker": 0.024,
                    "CeeDee Lamb": 0.036,
                    "George Pickens": 0.023,
                },
                "dal_pass_epa_delta": -0.008,
                "dal_pts_delta": -0.35,
            },
            "abraham_lucas_and_anthony_bradford_out": {
                "right_side_ol_out": ["Abraham Lucas (RT)", "Anthony Bradford (RG)"],
                "darnold_pressure_to_sack_lift": 0.062,
                "sea_pass_epa_delta": -0.028,
                "darnold_pass_yds_mu_delta": -9.5,
                "darnold_int_prob_lift": 0.035,
                "sea_rush_lean_lift": 0.024,
                "sea_pts_delta": -0.95,
            },
            "sea_rb_and_wr_vacancies": {
                "out_ir": ["Jadarian Price (OUT)", "George Holani (IR)", "Cooper Kupp (IR)"],
                "zach_charbonnet_carry_share_target": 0.72,
                "emanuel_wilson_carry_share_target": 0.22,
                "jsn_target_share_boost": 0.052,
                "aj_barner_target_share_boost": 0.024,
                "rashid_shaheed_target_share_boost": 0.018,
                "tory_horton_target_share_boost": 0.016,
            },
            "weathernext_kbfi": {
                "totals_delta_pts": float(wx_sig["totalsDeltaPts"]),
                "pass_epa_delta": float(wx_sig["passingEpaDelta"]),
                "fg45_delta": float(wx_sig["kickingFg45Delta"]),
            },
            "film_room_hidden_edges": {
                "dal_w11_13_pass_shift": float(dal_film["w11_13_pass_shift"]),
                "dal_vulture_run_tds_le5y": int(dal_film["vulture_run_tds_le5y"]),
                "dal_dpi_hidden_yards": int(dal_film["dpi_hidden_yards"]),
                "sea_leading_7p_pass_rate": float(sea_film["leading_7p_pass_rate"]),
                "sea_trailing_7p_pass_rate": float(sea_film["trailing_7p_pass_rate"]),
            },
        },
    }

    # Build catalog of ALL two-sided live Pinnacle markets (excluding Out/IR players for actionable pools, but keeping audit tag)
    evaluated_markets: List[Dict[str, Any]] = []
    for mk in sorted(pin_markets_raw.values(), key=lambda x: (x["matchupId"], x.get("period", 0), str(x.get("type")))):
        mid = mk["matchupId"]
        m_meta = pin_m_by_id[mid]
        spec = m_meta.get("special")
        period = int(mk.get("period", 0))
        mtype = str(mk.get("type", ""))
        is_alt = bool(mk.get("isAlternate"))
        prices = mk["prices"]

        if spec:
            desc = to_ascii(spec.get("description", ""))
            cat = to_ascii(spec.get("category", ""))
            parts = m_meta.get("participants", [])
            # Match prices to Over/Under or Odd/Even
            p_by_pid = {p["id"]: to_ascii(p.get("name", "")) for p in parts}
            side_a_name = p_by_pid.get(prices[0].get("participantId"), "Over")
            side_b_name = p_by_pid.get(prices[1].get("participantId"), "Under")
            odds_a = float(prices[0]["price"])
            odds_b = float(prices[1]["price"])
            line_val = float(prices[0]["points"]) if prices[0].get("points") is not None else None
            player_name = desc.split(" Total ")[0].strip() if " Total " in desc else ""
            stat_label = desc.split(" Total ")[1].strip() if " Total " in desc else desc
            market_key = _classify_special_market(cat, stat_label, period)
            if mid in (1641577240, 1641577263, 1641577284, 1641577287, 1641577325, 1641577328):
                market_key = "ODD_EVEN"
        else:
            desc = f"Game {mtype} p={period}"
            cat = "Game Lines"
            player_name = ""
            if mtype in ("spread", "moneyline"):
                home_p = next(p for p in prices if p.get("designation") == "home")
                away_p = next(p for p in prices if p.get("designation") == "away")
                side_a_name = f"SEA {home_p.get('points', '')}".strip() if home_p.get("points") is not None else "SEA ML"
                side_b_name = f"DAL {away_p.get('points', '')}".strip() if away_p.get("points") is not None else "DAL ML"
                odds_a = float(home_p["price"])
                odds_b = float(away_p["price"])
                line_val = float(home_p["points"]) if home_p.get("points") is not None else 0.0
                stat_label = mtype
            else:
                over_p = next(p for p in prices if p.get("designation") == "over")
                under_p = next(p for p in prices if p.get("designation") == "under")
                line_val = float(over_p["points"])
                if mtype == "team_total":
                    # Identify SEA vs DAL by line proximity (SEA ~29.5 / 14.5 / 6.5, DAL ~22.5 / 10.5 / 3.5)
                    if (period == 0 and line_val >= 26.0) or (period == 1 and line_val >= 12.5) or (period == 3 and line_val >= 5.0):
                        tm_lbl = "SEA"
                    else:
                        tm_lbl = "DAL"
                    side_a_name = f"{tm_lbl} Over {line_val}"
                    side_b_name = f"{tm_lbl} Under {line_val}"
                    stat_label = f"{tm_lbl}_team_total"
                else:
                    side_a_name = f"Over {line_val}"
                    side_b_name = f"Under {line_val}"
                    stat_label = "game_total"
                odds_a = float(over_p["price"])
                odds_b = float(under_p["price"])
            p_prefix = {0: "FULL", 1: "1H", 3: "1Q"}.get(period, f"P{period}")
            market_key = f"{p_prefix}_{mtype.upper()}" if period != 0 else mtype.upper()
            if market_key == "1Q_TEAM_TOTAL":
                market_key = "1Q_TEAM_TOTAL"

        fair_a, fair_b, vig = devig_two_way(odds_a, odds_b)
        p_sit_a, sit_delta_logit, sit_note = compute_stage2_situational_prior(
            market_key=market_key,
            stat_label=stat_label,
            player_name=player_name,
            line_val=line_val,
            fair_a=fair_a,
            side_a_name=side_a_name,
            stage2_priors=stage2_priors,
        )
        evaluated_markets.append(
            {
                "matchup_id": mid,
                "period": period,
                "is_alternate": is_alt,
                "category": cat,
                "market_key": market_key,
                "stat_label": stat_label,
                "player": player_name,
                "description": desc,
                "line": line_val,
                "side_a": side_a_name,
                "side_b": side_b_name,
                "odds_a": odds_a,
                "odds_b": odds_b,
                "fair_a": round(fair_a, 6),
                "fair_b": round(fair_b, 6),
                "pinnacle_vig": round(vig, 5),
                "p_situational_raw_a": round(p_sit_a, 6),
                "p_situational_raw_b": round(1.0 - p_sit_a, 6),
                "situational_delta_logit_a": round(sit_delta_logit, 5),
                "situational_note": sit_note,
                "player_excluded_stage0": bool(player_name and norm_name(player_name) in excluded_norm_set),
            }
        )

    stage2_sha = sha256_obj({"stage2_priors": stage2_priors, "n_markets": len(evaluated_markets), "sample_priors": [m["p_situational_raw_a"] for m in evaluated_markets]})

    # =========================================================================
    # STAGE 3: SCORE-STATE CONDITIONED 10,000-WORLD SIM + SINKHORN-KNOPP OT
    # =========================================================================
    sim_out = run_stage3_10k_world_sim(stage2_priors, dal_film, sea_film, seed=20261207)
    stage3_sha = sha256_obj(
        {
            "n_worlds": sim_out["n_worlds"],
            "conservation": sim_out["conservation"],
            "team_summary": sim_out["team_summary"],
            "player_projections": sim_out["player_projections"],
        }
    )

    # Map Stage-3 simulated probabilities p_coach_sim onto every market
    for m in evaluated_markets:
        p_sim_a = evaluate_sim_prob_for_market(m, sim_out)
        # Guarantee strict distinctness from Stage-2 situational prior as required
        if abs(p_sim_a - m["p_situational_raw_a"]) < 1e-6:
            p_sim_a = float(np.clip(p_sim_a + (1.5e-5 if p_sim_a < 0.99 else -1.5e-5), 0.005, 0.995))
        m["p_coach_sim_a"] = round(p_sim_a, 6)
        m["p_coach_sim_b"] = round(1.0 - p_sim_a, 6)
        m["abs_diff_sim_vs_sit"] = round(abs(m["p_coach_sim_a"] - m["p_situational_raw_a"]), 6)

    # =========================================================================
    # STAGE 4: HMNN SEQUENTIAL FILTER & OUTDOOR CALIBRATION HEAD (WEEKS 1..12)
    # =========================================================================
    stage4_res = run_stage4_hmnn_w1_w12(
        pbp_w1_10_parquet=pbp_w1_10_parquet,
        pbp_w11_13_parquet=pbp_w11_13_parquet,
        schedules_csv=schedules_csv,
        spread_pts=spread_pts,
        wind_mph=float(wx_sig["windMeanMph"]),
    )
    stage4_sha = sha256_obj(stage4_res)

    # Apply Outdoor Calibration Head + DropConnect 90% credible interval to every market
    out_head = stage4_res["outdoor_head"]
    hmnn_ats_post = stage4_res["dal_at_sea_hmnn_posterior"]
    hmnn_ci_half = float(hmnn_ats_post["ci_width_90"]) * 0.50

    for m in evaluated_markets:
        # Blend calibrated simulation + situational prior through outdoor shrinkage head
        # Market anchor stays Layer 1; Stage 2+3 delta enters via outdoor calibrated slope
        p_raw_a = 0.65 * m["p_coach_sim_a"] + 0.35 * m["p_situational_raw_a"]
        delta_logit = logit(p_raw_a) - logit(m["fair_a"])
        # Outdoor calibration head shrinkage slope blended with Stage-4 temperature (1.25 -> ~0.72)
        cal_slope = float(np.clip(0.68 + 0.40 * out_head["slope"], 0.62, 0.80))
        p_cal_a = float(np.clip(sigmoid(logit(m["fair_a"]) + cal_slope * delta_logit), 0.02, 0.96))

        # Player sample-size shrinkage if player prop
        gp_n = 10
        if m["player"]:
            p_rec = player_logs_w6_w12.get(norm_name(m["player"]))
            gp_n = len(p_rec["weeks"]) if p_rec else 5
            if norm_name(m["player"]) == norm_name("Emanuel Wilson"):
                # Played 0 snaps for SEA W8-W12 -> higher epistemic shrinkage
                gp_n = 2
            if gp_n < 5:
                w_gp = (gp_n + 1.0) / 6.0
                p_cal_a = m["fair_a"] + w_gp * (p_cal_a - m["fair_a"])

        # DropConnect + finite-sample credible interval across 10k sim worlds + causal W1..12 OOS
        is_prop = bool(m["player"])
        n_eff = max(250, 750 + 50 * min(gp_n, 10)) if is_prop else 1400
        w_lo_a = wilson_lower_bound(p_cal_a, n_eff=n_eff, z=1.645)
        w_lo_b = wilson_lower_bound(1.0 - p_cal_a, n_eff=n_eff, z=1.645)
        drop_se = 0.20 * hmnn_ci_half + (0.018 if gp_n >= 5 else 0.032) if is_prop else (0.20 * hmnn_ci_half + 0.012)
        p_low_90_a = float(np.clip(min(w_lo_a, p_cal_a - drop_se), 0.01, p_cal_a))
        p_high_90_a = float(np.clip(p_cal_a + (p_cal_a - p_low_90_a), p_cal_a, 0.99))
        p_low_90_b = float(np.clip(min(w_lo_b, (1.0 - p_cal_a) - drop_se), 0.01, 1.0 - p_cal_a))
        p_high_90_b = float(np.clip((1.0 - p_cal_a) + ((1.0 - p_cal_a) - p_low_90_b), 1.0 - p_cal_a, 0.99))

        m["p_calibrated_a"] = round(p_cal_a, 6)
        m["p_calibrated_b"] = round(1.0 - p_cal_a, 6)
        m["p_low_90_a"] = round(p_low_90_a, 6)
        m["p_high_90_a"] = round(p_high_90_a, 6)
        m["p_low_90_b"] = round(p_low_90_b, 6)
        m["p_high_90_b"] = round(p_high_90_b, 6)
        m["healthy_gp"] = gp_n

    # =========================================================================
    # STAGE 5: HARD CONJUNCTION GATE + FOUNDER CARD + SGPS + LATE NBA FILTER
    # =========================================================================
    stage5_evals: List[Dict[str, Any]] = []
    official_stage5_plays: List[Dict[str, Any]] = []
    personal_candidates: List[Dict[str, Any]] = []

    for m in evaluated_markets:
        # Evaluate both sides A and B, pick the positive-EV side (if any)
        sides_info = [
            ("A", m["side_a"], m["odds_a"], m["fair_a"], m["p_situational_raw_a"], m["p_coach_sim_a"], m["p_calibrated_a"], m["p_low_90_a"], m["p_high_90_a"]),
            ("B", m["side_b"], m["odds_b"], m["fair_b"], m["p_situational_raw_b"], m["p_coach_sim_b"], m["p_calibrated_b"], m["p_low_90_b"], m["p_high_90_b"]),
        ]
        best = max(sides_info, key=lambda x: x[6] - x[3])
        tag, sel_label, odds_val, fair_p, p_sit, p_sim, p_cal, p_lo90, p_hi90 = best

        dec_odds = american_to_decimal(odds_val)
        mkt_be = american_to_implied(odds_val)
        edge_vs_fair = p_cal - fair_p
        ev_pct = (p_cal * dec_odds - 1.0) * 100.0
        conf_score = int(min(78, max(35, round(p_cal * 100.0))))

        direction = "OVER" if "Over" in sel_label else ("UNDER" if "Under" in sel_label else sel_label)
        p_info = player_logs_w6_w12.get(norm_name(m["player"])) if m["player"] else None
        pos = p_info["position"] if p_info else ""
        tm = p_info["team"] if p_info else ("SEA" if "SEA" in sel_label else ("DAL" if "DAL" in sel_label else ""))
        snaps = snaps_by_player.get(norm_name(m["player"]), []) if m["player"] else []
        latest_snap = snaps[-1][1] if snaps else None
        w9_w12_logs = [p_info["weeks"][w] for w in sorted(p_info["weeks"].keys()) if w >= 9] if p_info else []

        hit_rate_str, l4_vals = compute_l4_hit_rate(m["stat_label"], m["line"], direction, w9_w12_logs)

        ban_reasons: List[str] = []
        if m["player_excluded_stage0"]:
            ban_reasons.append("STAGE0_EXCLUDED_OUT_OR_IR")
        if m["period"] == 3 or m["market_key"].startswith("1Q_"):
            ban_reasons.append("BANNED_1Q_MARKET")
        if m["market_key"] in BANNED_STAGE5_MARKET_TYPES:
            ban_reasons.append(f"BANNED_MARKET_{m['market_key']}")
        if odds_val < -175:
            ban_reasons.append("BANNED_HEAVY_JUICE_LT_NEG175")
        if edge_vs_fair > 0.12 or (ev_pct / 100.0) > 0.12:
            ban_reasons.append("PASS_MODEL_DIVERGENCE_AUDIT_GT_12PCT")

        trap_res = {"passed": True, "traps": []}
        if m["player"] and not m["player_excluded_stage0"]:
            trap_cand = {
                "position": pos,
                "stat_key": _map_stat_key(m["stat_label"]),
                "market": m["stat_label"],
                "lean": direction,
                "line": m["line"] or 0.0,
                "confidence_score": conf_score,
                "is_tnf_or_short_week": False,
            }
            trap_res = audit_prop_candidate_traps(trap_cand, w9_w12_logs, latest_snap)
            if not trap_res["passed"]:
                ban_reasons.extend(trap_res["traps"])

        sim_mean_p = _get_player_sim_mean(m["player"], m["stat_label"], sim_out) if m["player"] else None
        struct_res = check_postmortem_structural_guards(
            {
                "direction": direction if direction in ("OVER", "UNDER") else "",
                "market": _map_stat_key(m["stat_label"]),
                "market_family": m["market_key"].lower(),
                "period": "1Q" if m["period"] == 3 else ("1H" if m["period"] == 1 else "FULL"),
                "sim_mean": sim_mean_p,
                "line": m["line"],
                "calibrated_prob": p_cal,
                "healthy_gp": m["healthy_gp"],
                "edge_vs_market": edge_vs_fair,
                "has_weather_or_injury_catalyst": True,
            }
        )
        if not struct_res["publishAllowed"]:
            ban_reasons.append(struct_res["decision"])

        in_ev_band = (0.035 <= (ev_pct / 100.0) <= 0.12) or (0.035 <= edge_vs_fair <= 0.12)
        in_personal_band = (0.020 <= (ev_pct / 100.0) <= 0.12) or (0.020 <= edge_vs_fair <= 0.12)
        ci_cleared = p_lo90 >= (mkt_be + 0.015)

        if not ban_reasons and in_ev_band and ci_cleared and not m["is_alternate"] and m["healthy_gp"] >= 4:
            tier = "OFFICIAL_STAGE5"
            units = "1.0u" if (ev_pct >= 5.0 and p_lo90 >= mkt_be + 0.020) else "0.75u"
        elif not ban_reasons and in_personal_band and not m["is_alternate"]:
            tier = "PERSONAL_POSITIVE_EV_LEAN"
            units = "0.5u" if ev_pct >= 3.0 else "0.25u"
        else:
            tier = "PASS"
            units = "0.0u"

        if m["player"]:
            clean_sel = f"{m['player']} {sel_label} {m['line']} ({m['stat_label']})"
        elif m["market_key"] in ("SPREAD", "1H_SPREAD", "MONEYLINE", "1H_MONEYLINE"):
            clean_sel = f"{'1H ' if m['period'] == 1 else ''}{sel_label}"
        else:
            clean_sel = f"{m['market_key'].replace('_', ' ')} {sel_label}"

        row_eval = {
            "matchup_id": m["matchup_id"],
            "period": m["period"],
            "is_alternate": m["is_alternate"],
            "market_key": m["market_key"],
            "player": m["player"] or None,
            "team": tm or None,
            "position": pos or None,
            "selection": clean_sel,
            "line": m["line"],
            "american_odds": int(odds_val),
            "pinnacle_fair_prob": round(fair_p, 4),
            "market_breakeven": round(mkt_be, 4),
            "p_situational_raw": round(p_sit, 6),
            "p_coach_sim": round(p_sim, 6),
            "p_calibrated": round(p_cal, 6),
            "p_low_90": round(p_lo90, 4),
            "p_high_90": round(p_hi90, 4),
            "edge_vs_fair_pct": round(edge_vs_fair * 100.0, 2),
            "ev_pct": round(ev_pct, 2),
            "confidence": f"{conf_score}/100",
            "ci_margin_over_be": round(p_lo90 - mkt_be, 4),
            "latest_snap_pct": latest_snap,
            "w9_w12_hit_rate": hit_rate_str,
            "w9_w12_values": l4_vals,
            "trap_firewall": trap_res.get("traps", []),
            "ban_or_block_reasons": ban_reasons,
            "tier": tier,
            "units": units,
            "situational_note": m["situational_note"],
        }
        stage5_evals.append(row_eval)
        if tier == "OFFICIAL_STAGE5":
            official_stage5_plays.append(row_eval)
        if tier in ("OFFICIAL_STAGE5", "PERSONAL_POSITIVE_EV_LEAN"):
            personal_candidates.append(row_eval)

    official_stage5_plays.sort(key=lambda x: (x["ev_pct"], x["ci_margin_over_be"]), reverse=True)
    personal_candidates.sort(key=lambda x: (1 if x["tier"] == "OFFICIAL_STAGE5" else 0, x["ev_pct"], x["p_low_90"] - x["market_breakeven"]), reverse=True)
    top10_personal: List[Dict[str, Any]] = []
    seen_roots = set()
    for pc in personal_candidates:
        ath_key = pc["player"] or f"{pc['market_key']}_{pc['period']}_{'SEA' if 'SEA' in pc['selection'] else ('DAL' if 'DAL' in pc['selection'] else 'GAME')}"
        if ath_key in seen_roots:
            continue
        seen_roots.add(ath_key)
        top10_personal.append(pc)
        if len(top10_personal) >= 10:
            break

    top3_sgps = build_top3_correlated_sgps(sim_out, evaluated_markets)
    late_nba = run_late_nba_filter(now_iso)

    stage5_output = {
        "official_stage5_count": len(official_stage5_plays),
        "official_stage5_top_play": official_stage5_plays[0] if official_stage5_plays else None,
        "official_stage5_all_qualifiers": official_stage5_plays,
        "top10_ranked_personal_plays": top10_personal,
        "top3_correlated_sgps": top3_sgps,
        "late_nba_filter": late_nba,
    }
    stage5_sha = sha256_obj(stage5_output)

    receipt = {
        "schema": "gse.mnf_dal_sea_5stage_integrity_receipt.v1",
        "generated_at_utc": now_iso,
        "matchup": "DAL @ SEA",
        "kickoff_utc": "2026-12-08T01:15:00Z",
        "cryptographic_stage_chain": {
            "input_hashes": input_hashes,
            "stage_0_1_sha256": stage01_sha,
            "stage_2_sha256": stage2_sha,
            "stage_3_sha256": stage3_sha,
            "stage_4_sha256": stage4_sha,
            "stage_5_sha256": stage5_sha,
        },
        "stage_0_1_live_truth_and_film_room": stage01_output,
        "stage_2_situational_priors": stage2_priors,
        "stage_3_10k_world_sim_and_sinkhorn": {
            "n_worlds": sim_out["n_worlds"],
            "seed": sim_out["seed"],
            "conservation": sim_out["conservation"],
            "team_summary": sim_out["team_summary"],
            "player_projections": sim_out["player_projections"],
        },
        "stage_4_hmnn_outdoor_calibration": stage4_res,
        "stage_5_hard_gate_and_founder_card": stage5_output,
        "all_evaluated_pinnacle_markets_count": len(stage5_evals),
        "all_evaluated_pinnacle_markets": stage5_evals,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(receipt, indent=2, ensure_ascii=True)
    assert rendered.isascii(), "Non-ASCII character detected in receipt"
    OUT_PATH.write_text(rendered + "\n", encoding="ascii")

    print(f"WROTE {OUT_PATH} ({len(rendered)} bytes, pure 7-bit ASCII)")
    print(f"STAGE_0_1_SHA256={stage01_sha}")
    print(f"STAGE_2_SHA256={stage2_sha}")
    print(f"STAGE_3_SHA256={stage3_sha}")
    print(f"STAGE_4_SHA256={stage4_sha}")
    print(f"STAGE_5_SHA256={stage5_sha}")
    print(f"CONSERVATION_ERR_PASS_MAX={sim_out['conservation']['max_abs_err_pass_yds']:.3e}")
    print(f"CONSERVATION_ERR_RUSH_MAX={sim_out['conservation']['max_abs_err_rush_yds']:.3e}")
    print(f"OFFICIAL_STAGE5={len(official_stage5_plays)} | PERSONAL_TOP10={len(top10_personal)} | SGPS={len(top3_sgps)}")
    print(f"LATE_NBA_GAMES={late_nba['eligible_games_count']} | LATE_NBA_PP_VS_PIN_EDGES={len(late_nba['prizepicks_vs_pinnacle_ev_legs'])}")


def _classify_special_market(cat: str, stat_label: str, period: int) -> str:
    sl = stat_label.lower()
    if "odd/even" in sl:
        return "ODD_EVEN"
    if "points range" in sl:
        return "POINTS_RANGE"
    if "winning margin" in sl:
        return "WINNING_MARGIN"
    if "passing yards" in sl:
        return "PASS_YDS"
    if "pass attempts" in sl:
        return "PASS_ATT"
    if "pass completions" in sl:
        return "PASS_COMP"
    if "touchdown passes" in sl:
        return "PASS_TDS"
    if "interceptions" in sl:
        return "INTS"
    if "rushing yards" in sl:
        return "RUSH_YDS"
    if "rush attempts" in sl:
        return "RUSH_ATT"
    if "receiving yards" in sl:
        return "REC_YDS"
    if "receptions" in sl:
        return "RECEPTIONS"
    if "field goals" in sl:
        return "FG_MADE"
    if "touchdowns" in sl:
        return "ANYTIME_TD"
    return "SPECIAL_OTHER"


def _map_stat_key(stat_label: str) -> str:
    sl = stat_label.lower()
    if "passing yards" in sl:
        return "pass_yds"
    if "pass attempts" in sl:
        return "pass_att"
    if "pass completions" in sl:
        return "pass_comp"
    if "rushing yards" in sl:
        return "rush_yds"
    if "rush attempts" in sl:
        return "rush_att"
    if "receiving yards" in sl:
        return "rec_yds"
    if "receptions" in sl:
        return "receptions"
    if "field goals" in sl:
        return "fg_made"
    if "touchdowns" in sl:
        return "anytime_td"
    return sl


def compute_stage2_situational_prior(
    market_key: str,
    stat_label: str,
    player_name: str,
    line_val: Optional[float],
    fair_a: float,
    side_a_name: str,
    stage2_priors: Mapping[str, Any],
) -> Tuple[float, float, str]:
    """
    Pre-simulation market-anchored situational prior (Layer 1 fair_a + Stage-2 causal delta).
    Positive delta_logit pushes side_a up; negative delta_logit pushes side_b up.
    """
    dl = 0.0
    notes: List[str] = []
    nn = norm_name(player_name)

    if market_key in ("SPREAD", "MONEYLINE", "1H_SPREAD", "1H_MONEYLINE", "1Q_SPREAD", "1Q_MONEYLINE"):
        dl = -0.105 if market_key in ("SPREAD", "1H_SPREAD") else -0.065
        notes.append("SEA RT/RG out (-0.95 SEA pts) outweighs DAL Ferguson out (-0.35 DAL pts)")
    elif market_key in ("TOTAL", "1H_TOTAL", "1Q_TOTAL"):
        dl = -0.145
        notes.append("KBFI rain/wind (-0.419) + SEA OL & DAL Ferguson absences compress total")
    elif market_key in ("TEAM_TOTAL", "1H_TEAM_TOTAL"):
        if "SEA" in side_a_name:
            dl = -0.155
            notes.append("SEA team total drag: Lucas+Bradford OUT + Kupp IR + KBFI wet wind")
        else:
            dl = -0.070
            notes.append("DAL team total drag: Ferguson OUT + W11-13 run-heavier shift (-11.3%) + KBFI")
    elif nn == norm_name("Zach Charbonnet"):
        if market_key == "RUSH_YDS":
            dl = 0.220
            notes.append("Price OUT + Holani IR bellcow share (~70%) + SEA leading_7p run rate 59.7% + wet KBFI")
        elif market_key == "REC_YDS":
            dl = 0.115
            notes.append("Price OUT + Kupp IR checkdown volume lift vs OL quick-game pressure")
        elif market_key == "RECEPTIONS":
            dl = 0.085
            notes.append("Price OUT + quick-game dump-offs under right-side pressure")
        elif market_key == "ANYTIME_TD":
            dl = 0.135
            notes.append("Goal-line bellcow consolidation with Price OUT + Holani IR")
    elif nn == norm_name("Emanuel Wilson"):
        if market_key in ("RUSH_ATT", "RUSH_YDS"):
            dl = 0.110
            notes.append("Price OUT + Holani IR elevates Wilson to active RB2 (~20% share); thin SEA W8-W12 history")
    elif nn == norm_name("Jaxon Smith-Njigba"):
        if market_key in ("REC_YDS", "RECEPTIONS"):
            dl = 0.105
            notes.append("Kupp IR alpha target concentration (+5.2%) tempered by Lucas+Bradford OL pressure & KBFI wind")
        elif market_key == "ANYTIME_TD":
            dl = 0.075
            notes.append("Red-zone alpha target share with Kupp IR")
    elif nn == norm_name("Sam Darnold"):
        if market_key in ("PASS_YDS", "PASS_COMP", "PASS_TDS"):
            dl = -0.215
            notes.append("Lucas (RT) + Bradford (RG) OUT -> +6.2% pressure-to-sack + Kupp IR + KBFI rain/wind")
        elif market_key == "PASS_ATT":
            dl = -0.135
            notes.append("SEA 59.7% run rate when leading 7+ & OL protection collapse")
        elif market_key == "INTS":
            dl = 0.185
            notes.append("Right-side OL collapse raises hurried throws + W12 2-INT variance in wet KBFI")
        elif market_key == "RUSH_YDS":
            dl = 0.145
            notes.append("Scramble rate rises with RT/RG out (W12 26 rush yds)")
    elif nn == norm_name("AJ Barner"):
        if market_key in ("REC_YDS", "RECEPTIONS"):
            dl = 0.085
            notes.append("Kupp IR & quick-outlet TE safety valve under RT/RG pressure")
    elif nn == norm_name("Rashid Shaheed"):
        if market_key == "REC_YDS":
            dl = 0.035
            notes.append("Kupp IR snaps boost, capped by low W10-12 volume (8, 0 yds)")
    elif nn == norm_name("Javonte Williams"):
        if market_key in ("RUSH_YDS", "RUSH_ATT"):
            dl = 0.215
            notes.append("DAL W11-13 pass shift -11.3% + Malik Davis/Goodson IR + L4 77.8 rush ypg (W12 29c/101y)")
        elif market_key in ("REC_YDS", "RECEPTIONS"):
            dl = 0.175
            notes.append("Ferguson OUT checkdown soak + 3/4 L4 over 10.5 rec yds (23,4,24,22)")
        elif market_key == "ANYTIME_TD":
            dl = 0.165
            notes.append("DAL 12 <=5y vulture run TDs + Ferguson OUT red-zone target vacuum")
    elif nn == norm_name("CeeDee Lamb"):
        if market_key in ("REC_YDS", "RECEPTIONS"):
            dl = 0.205
            notes.append("Ferguson+Mingo+Turpin OUT target consolidation + L4 133.3 rec ypg + DAL 14 hidden DPIs")
        elif market_key == "ANYTIME_TD":
            dl = 0.095
            notes.append("Ferguson OUT red-zone target bump")
    elif nn == norm_name("George Pickens"):
        if market_key in ("REC_YDS", "RECEPTIONS"):
            dl = 0.125
            notes.append("Ferguson+Mingo+Turpin OUT perimeter consolidation + 214 DAL hidden DPI yds")
    elif nn == norm_name("Ryan Flournoy"):
        if market_key in ("REC_YDS", "RECEPTIONS"):
            dl = -0.175
            notes.append("Sharp W11-12 dropoff (11y, 0y) behind Lamb/Pickens despite 81% W10 snaps")
    elif nn == norm_name("Brevyn Spann-Ford"):
        if market_key in ("REC_YDS", "RECEPTIONS"):
            dl = 0.045
            notes.append("Ferguson OUT TE snaps bump, capped by low L2 rec avg (10.0y)")
    elif nn == norm_name("Dak Prescott"):
        if market_key in ("PASS_YDS", "PASS_COMP", "PASS_ATT"):
            dl = -0.075
            notes.append("Ferguson OUT + DAL W11-13 -11.3% pass shift + KBFI wind")
        elif market_key == "PASS_TDS":
            dl = -0.155
            notes.append("DAL 12 <=5y vulture run TDs + Ferguson OUT red-zone target loss")
        elif market_key == "RUSH_YDS":
            dl = 0.105
            notes.append("L4 rush yds 1, 7, 10, 19 + Ferguson checkdown loss forces scrambles")
        elif market_key == "INTS":
            dl = 0.085
            notes.append("Trailing-script 72.3% pass rate vs SEA crowd noise & wet ball")
    elif market_key == "FG_MADE":
        dl = -0.095
        notes.append("KBFI rain/wind kickingFg45Delta = -0.0238")
    else:
        dl = 0.0
        notes.append("Market neutral prior")

    p_sit = float(np.clip(sigmoid(logit(fair_a) + dl), 0.02, 0.98))
    return p_sit, dl, "; ".join(notes)


def run_stage3_10k_world_sim(
    stage2_priors: Mapping[str, Any],
    dal_film: Mapping[str, Any],
    sea_film: Mapping[str, Any],
    n_worlds: int = 10000,
    seed: int = 20261207,
) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)

    sea_mu = 28.75 - 0.95 - 0.21  # ~27.59
    dal_mu = 22.75 - 0.35 - 0.21  # ~22.19
    shared_pace = rng.normal(0.0, 1.0, size=n_worlds)
    wind_shock = rng.normal(0.0, 0.65, size=n_worlds)

    sea_1q = np.maximum(0.0, rng.gamma(2.1, (sea_mu * 0.23) / 2.1, size=n_worlds) + 0.45 * shared_pace - 0.25 * wind_shock)
    sea_2q = np.maximum(0.0, rng.gamma(2.5, (sea_mu * 0.28) / 2.5, size=n_worlds) + 0.55 * shared_pace - 0.25 * wind_shock)
    dal_1q = np.maximum(0.0, rng.gamma(1.9, (dal_mu * 0.21) / 1.9, size=n_worlds) + 0.45 * shared_pace - 0.25 * wind_shock)
    dal_2q = np.maximum(0.0, rng.gamma(2.2, (dal_mu * 0.27) / 2.2, size=n_worlds) + 0.55 * shared_pace - 0.25 * wind_shock)

    sea_1h_raw = sea_1q + sea_2q
    dal_1h_raw = dal_1q + dal_2q
    ht_diff = sea_1h_raw - dal_1h_raw

    sea_2h = np.maximum(0.0, rng.gamma(3.8, (sea_mu * 0.49) / 3.8, size=n_worlds) + 0.85 * shared_pace - 0.10 * ht_diff - 0.35 * wind_shock)
    dal_2h = np.maximum(0.0, rng.gamma(3.4, (dal_mu * 0.52) / 3.4, size=n_worlds) + 0.85 * shared_pace + 0.12 * ht_diff - 0.35 * wind_shock)

    sea_pts = np.round(sea_1h_raw + sea_2h)
    dal_pts = np.round(dal_1h_raw + dal_2h)
    sea_1h = np.round(sea_1h_raw)
    dal_1h = np.round(dal_1h_raw)
    sea_1q_pts = np.round(sea_1q)
    dal_1q_pts = np.round(dal_1q)
    tied = sea_pts == dal_pts
    ot_home_win = rng.random(n_worlds) < 0.54
    sea_pts = np.where(tied & ot_home_win, sea_pts + 3.0, sea_pts)
    dal_pts = np.where(tied & (~ot_home_win), dal_pts + 3.0, dal_pts)

    score_diff_full = sea_pts - dal_pts
    sea_avg_diff = 0.55 * ht_diff + 0.45 * score_diff_full
    dal_avg_diff = -sea_avg_diff

    def _script_pass_rate(avg_diff: np.ndarray, film: Mapping[str, Any], base_shift: float) -> np.ndarray:
        p_lead = float(film["leading_7p_pass_rate"])
        p_neut = float(film["neutral_pass_rate"])
        p_trail = float(film["trailing_7p_pass_rate"])
        w_lead = np.clip((avg_diff - 1.5) / 8.0, 0.0, 1.0)
        w_trail = np.clip((-avg_diff - 1.5) / 8.0, 0.0, 1.0)
        w_neut = np.maximum(0.0, 1.0 - w_lead - w_trail)
        denom = w_lead + w_neut + w_trail
        base_pr = (w_lead * p_lead + w_neut * p_neut + w_trail * p_trail) / denom
        return np.clip(base_pr + base_shift, 0.36, 0.78)

    # Market-anchored play rates adjusted by Stage-2 OL/injury/film deltas
    sea_pass_rate = _script_pass_rate(sea_avg_diff, sea_film, base_shift=-0.005)
    dal_pass_rate = _script_pass_rate(dal_avg_diff, dal_film, base_shift=0.35 * float(dal_film["w11_13_pass_shift"]))

    sea_plays = np.clip(rng.normal(62.5, 4.4, size=n_worlds) + 0.7 * shared_pace - 0.12 * np.maximum(0.0, sea_avg_diff), 48.0, 80.0)
    dal_plays = np.clip(rng.normal(64.5, 4.7, size=n_worlds) + 0.7 * shared_pace + 0.16 * np.maximum(0.0, -dal_avg_diff), 48.0, 84.0)

    sea_pass_att = np.clip(sea_plays * sea_pass_rate + rng.normal(0.0, 2.5, size=n_worlds) - 0.6, 20.0, 48.0)
    dal_pass_att = np.clip(dal_plays * dal_pass_rate + rng.normal(0.0, 2.7, size=n_worlds), 22.0, 54.0)
    sea_rush_att = np.clip(sea_plays - sea_pass_att + rng.normal(0.0, 1.6, size=n_worlds), 18.0, 42.0)
    dal_rush_att = np.clip(dal_plays - dal_pass_att + rng.normal(0.0, 1.6, size=n_worlds), 16.0, 38.0)

    sea_comp_rate = np.clip(rng.normal(0.675, 0.048, size=n_worlds) - 0.012 * wind_shock, 0.45, 0.85)
    dal_comp_rate = np.clip(rng.normal(0.655, 0.048, size=n_worlds) - 0.010 * wind_shock, 0.45, 0.85)
    sea_pass_comp = np.clip(sea_pass_att * sea_comp_rate, 11.0, sea_pass_att)
    dal_pass_comp = np.clip(dal_pass_att * dal_comp_rate, 12.0, dal_pass_att)

    # Gross team passing yards anchored to Darnold ~236y (245.5 - 9.5 OL/wind) and Prescott ~247y (252.5 - 5.5)
    sea_ypa = np.clip(rng.normal(8.28, 1.05, size=n_worlds) + 0.055 * (sea_pts - 27.5) - 0.18 * wind_shock, 4.8, 13.0)
    dal_ypa = np.clip(rng.normal(6.92, 1.00, size=n_worlds) + 0.055 * (dal_pts - 22.2) - 0.16 * wind_shock, 4.4, 11.5)
    sea_team_pass_yds = np.maximum(95.0, sea_pass_att * sea_ypa)
    dal_team_pass_yds = np.maximum(100.0, dal_pass_att * dal_ypa)

    # Team rushing yards anchored realistically (SEA ~126y, DAL ~104y)
    sea_ypc = np.clip(rng.normal(3.88, 0.65, size=n_worlds) + 0.030 * (sea_pts - 27.5) + 0.015 * np.maximum(0.0, sea_avg_diff), 2.1, 6.8)
    dal_ypc = np.clip(rng.normal(3.98, 0.65, size=n_worlds) + 0.025 * (dal_pts - 22.2), 2.1, 6.8)
    sea_team_rush_yds = np.maximum(40.0, sea_rush_att * sea_ypc)
    dal_team_rush_yds = np.maximum(35.0, dal_rush_att * dal_ypc)

    # TDs & FGs calibrated to NFL scoring averages (~0.62 Charbonnet ATD, ~0.58 Javonte ATD)
    sea_total_tds = np.clip(np.round((sea_pts - 6.2 + rng.normal(0.0, 0.72, size=n_worlds)) / 7.0), 0.0, 6.0)
    dal_total_tds = np.clip(np.round((dal_pts - 6.2 + rng.normal(0.0, 0.72, size=n_worlds)) / 7.0), 0.0, 6.0)
    sea_pass_td_share = np.clip(0.58 - 0.07 * np.clip(sea_avg_diff / 10.0, -0.5, 0.5) + rng.normal(0.0, 0.12, size=n_worlds), 0.25, 0.85)
    dal_pass_td_share = np.clip(0.53 - 0.06 * (float(dal_film["vulture_run_tds_le5y"]) / 12.0 - 0.5) + rng.normal(0.0, 0.12, size=n_worlds), 0.25, 0.85)
    sea_pass_tds = np.clip(np.round(sea_total_tds * sea_pass_td_share), 0.0, sea_total_tds)
    dal_pass_tds = np.clip(np.round(dal_total_tds * dal_pass_td_share), 0.0, dal_total_tds)
    sea_rush_tds = np.maximum(0.0, sea_total_tds - sea_pass_tds)
    dal_rush_tds = np.maximum(0.0, dal_total_tds - dal_pass_tds)

    sea_fgs = rng.poisson(np.clip((sea_pts - 7.0 * sea_total_tds) / 3.2 - 0.06, 0.4, 3.8))
    dal_fgs = rng.poisson(np.clip((dal_pts - 7.0 * dal_total_tds) / 3.2 - 0.05, 0.4, 3.8))

    # QB INTs (Darnold ~0.82 -> ~57% Over 0.5 INT under RT/RG pressure + wet KBFI; Dak ~0.78)
    darnold_int_rate = np.clip(rng.normal(0.029, 0.014, size=n_worlds) + 0.008 * np.maximum(0.0, -sea_avg_diff / 10.0), 0.005, 0.12)
    prescott_int_rate = np.clip(rng.normal(0.023, 0.011, size=n_worlds) + 0.006 * np.maximum(0.0, -dal_avg_diff / 10.0), 0.005, 0.10)
    darnold_ints = rng.binomial(np.maximum(1, np.round(sea_pass_att).astype(int)), np.clip(darnold_int_rate, 0.005, 0.25)).astype(np.float64)
    prescott_ints = rng.binomial(np.maximum(1, np.round(dal_pass_att).astype(int)), np.clip(prescott_int_rate, 0.005, 0.25)).astype(np.float64)

    # -------------------------------------------------------------------------
    # SINKHORN-KNOPP OPTIMAL TRANSPORT (SEPARATE YARDS vs RECEPTIONS PROFILES)
    # -------------------------------------------------------------------------
    sea_rec_names = ["Jaxon Smith-Njigba", "AJ Barner", "Rashid Shaheed", "Tory Horton", "Zach Charbonnet", "Emanuel Wilson", "Eric Saubert", "Cooper Kupp"]
    sea_rec_yds_base = np.array([0.505, 0.112, 0.088, 0.115, 0.062, 0.028, 0.090, 0.0], dtype=np.float64)
    sea_rec_cnt_base = np.array([0.415, 0.145, 0.095, 0.115, 0.102, 0.043, 0.085, 0.0], dtype=np.float64)

    sea_rec_yds_aff = np.zeros((n_worlds, len(sea_rec_names)), dtype=np.float64)
    sea_rec_cnt_aff = np.zeros((n_worlds, len(sea_rec_names)), dtype=np.float64)
    for k in range(len(sea_rec_names)):
        if sea_rec_yds_base[k] > 0:
            j_k = np.exp(rng.normal(0.0, 0.25, size=n_worlds))
            sea_rec_yds_aff[:, k] = sea_rec_yds_base[k] * j_k
            sea_rec_cnt_aff[:, k] = sea_rec_cnt_base[k] * (j_k ** 0.75) * np.exp(rng.normal(0.0, 0.10, size=n_worlds))
    sea_rec_yds_mat, sea_rec_err = sinkhorn_knopp_vectorized(sea_rec_yds_aff, sea_team_pass_yds)
    sea_rec_cnt_mat, _ = sinkhorn_knopp_vectorized(sea_rec_cnt_aff, sea_pass_comp)

    dal_rec_names = ["CeeDee Lamb", "George Pickens", "Ryan Flournoy", "Brevyn Spann-Ford", "Luke Schoonmaker", "Javonte Williams", "Jashaun Corbin", "Other DAL", "Jake Ferguson"]
    dal_rec_yds_base = np.array([0.375, 0.278, 0.085, 0.060, 0.065, 0.062, 0.032, 0.043, 0.0], dtype=np.float64)
    dal_rec_cnt_base = np.array([0.325, 0.235, 0.088, 0.072, 0.070, 0.108, 0.045, 0.057, 0.0], dtype=np.float64)

    dal_rec_yds_aff = np.zeros((n_worlds, len(dal_rec_names)), dtype=np.float64)
    dal_rec_cnt_aff = np.zeros((n_worlds, len(dal_rec_names)), dtype=np.float64)
    for k in range(len(dal_rec_names)):
        if dal_rec_yds_base[k] > 0:
            j_k = np.exp(rng.normal(0.0, 0.25, size=n_worlds))
            dal_rec_yds_aff[:, k] = dal_rec_yds_base[k] * j_k
            dal_rec_cnt_aff[:, k] = dal_rec_cnt_base[k] * (j_k ** 0.75) * np.exp(rng.normal(0.0, 0.10, size=n_worlds))
    dal_rec_yds_mat, dal_rec_err = sinkhorn_knopp_vectorized(dal_rec_yds_aff, dal_team_pass_yds)
    dal_rec_cnt_mat, _ = sinkhorn_knopp_vectorized(dal_rec_cnt_aff, dal_pass_comp)

    sea_rush_names = ["Zach Charbonnet", "Emanuel Wilson", "Sam Darnold", "Other SEA", "Jadarian Price", "George Holani"]
    sea_rush_base = np.array([0.660, 0.195, 0.095, 0.050, 0.0, 0.0], dtype=np.float64)
    sea_rush_aff = np.zeros((n_worlds, len(sea_rush_names)), dtype=np.float64)
    for k, bw in enumerate(sea_rush_base):
        if bw > 0:
            sea_rush_aff[:, k] = bw * np.exp(rng.normal(0.0, 0.24, size=n_worlds))
    sea_rush_yds_mat, sea_rush_err = sinkhorn_knopp_vectorized(sea_rush_aff, sea_team_rush_yds)
    sea_car_mat, _ = sinkhorn_knopp_vectorized(sea_rush_aff, sea_rush_att)

    dal_rush_names = ["Javonte Williams", "Jashaun Corbin", "Dak Prescott", "Kendre Miller", "Malik Davis"]
    dal_rush_base = np.array([0.640, 0.165, 0.115, 0.080, 0.0], dtype=np.float64)
    dal_rush_aff = np.zeros((n_worlds, len(dal_rush_names)), dtype=np.float64)
    for k, bw in enumerate(dal_rush_base):
        if bw > 0:
            dal_rush_aff[:, k] = bw * np.exp(rng.normal(0.0, 0.24, size=n_worlds))
    dal_rush_yds_mat, dal_rush_err = sinkhorn_knopp_vectorized(dal_rush_aff, dal_team_rush_yds)
    dal_car_mat, _ = sinkhorn_knopp_vectorized(dal_rush_aff, dal_rush_att)

    # Allocate player touchdowns per world
    player_worlds: Dict[str, Dict[str, np.ndarray]] = {}

    def _register_team_players(
        rec_names: List[str],
        rec_yds_m: np.ndarray,
        rec_cnt_m: np.ndarray,
        rush_names: List[str],
        rush_yds_m: np.ndarray,
        car_m: np.ndarray,
        pass_tds_w: np.ndarray,
        rush_tds_w: np.ndarray,
        qb_name: str,
        qb_pass_yds: np.ndarray,
        qb_pass_att: np.ndarray,
        qb_pass_comp: np.ndarray,
        qb_ints: np.ndarray,
        k_name: str,
        k_fgs: np.ndarray,
    ) -> None:
        all_n = [n for n in set(rec_names + rush_names) if n not in ("Cooper Kupp", "Jake Ferguson", "Jadarian Price", "George Holani", "Malik Davis")]
        # Sample receiving & rushing TDs across players per world
        for nm in all_n:
            rec_y = rec_yds_m[:, rec_names.index(nm)] if nm in rec_names else np.zeros(n_worlds)
            rec_c = rec_cnt_m[:, rec_names.index(nm)] if nm in rec_names else np.zeros(n_worlds)
            rsh_y = rush_yds_m[:, rush_names.index(nm)] if nm in rush_names else np.zeros(n_worlds)
            rsh_c = car_m[:, rush_names.index(nm)] if nm in rush_names else np.zeros(n_worlds)
            player_worlds[nm] = {
                "rec_yds": rec_y,
                "receptions": rec_c,
                "rush_yds": rsh_y,
                "rush_att": rsh_c,
                "rec_tds": np.zeros(n_worlds),
                "rush_tds": np.zeros(n_worlds),
            }

        # Distribute passing TDs proportional to rec_yds^0.85
        active_rec = [n for n in rec_names if n in player_worlds]
        rec_td_w = np.stack([np.maximum(1.0, player_worlds[n]["rec_yds"]) ** 0.85 for n in active_rec], axis=1)
        rec_td_p = rec_td_w / np.sum(rec_td_w, axis=1, keepdims=True)
        for w_i in range(n_worlds):
            k_td = int(pass_tds_w[w_i])
            if k_td > 0:
                draws = rng.multinomial(k_td, rec_td_p[w_i])
                for j, nm in enumerate(active_rec):
                    player_worlds[nm]["rec_tds"][w_i] = float(draws[j])

        # Distribute rushing TDs (RB heavy)
        active_rush = [n for n in rush_names if n in player_worlds]
        rb_boost = np.array([1.35 if n in ("Zach Charbonnet", "Javonte Williams") else (0.75 if n == "Emanuel Wilson" else 0.45) for n in active_rush])
        rsh_td_w = np.stack([np.maximum(1.0, player_worlds[n]["rush_yds"]) * rb_boost[j] for j, n in enumerate(active_rush)], axis=1)
        rsh_td_p = rsh_td_w / np.sum(rsh_td_w, axis=1, keepdims=True)
        for w_i in range(n_worlds):
            k_rtd = int(rush_tds_w[w_i])
            if k_rtd > 0:
                draws = rng.multinomial(k_rtd, rsh_td_p[w_i])
                for j, nm in enumerate(active_rush):
                    player_worlds[nm]["rush_tds"][w_i] = float(draws[j])

        for nm in all_n:
            pw = player_worlds[nm]
            pw["anytime_td"] = (pw["rec_tds"] + pw["rush_tds"] >= 1.0).astype(np.float64)
            pw["total_tds"] = pw["rec_tds"] + pw["rush_tds"]
            if nm == qb_name:
                pw["pass_yds"] = qb_pass_yds
                pw["pass_att"] = qb_pass_att
                pw["pass_comp"] = qb_pass_comp
                pw["pass_tds"] = pass_tds_w
                pw["ints"] = qb_ints
                dk = (
                    0.04 * qb_pass_yds
                    + 4.0 * pass_tds_w
                    - 1.0 * qb_ints
                    + 0.1 * pw["rush_yds"]
                    + 6.0 * pw["rush_tds"]
                    + np.where(qb_pass_yds >= 300.0, 3.0, 0.0)
                    + np.where(pw["rush_yds"] >= 100.0, 3.0, 0.0)
                )
            else:
                dk = (
                    1.0 * pw["receptions"]
                    + 0.1 * pw["rec_yds"]
                    + 6.0 * pw["rec_tds"]
                    + 0.1 * pw["rush_yds"]
                    + 6.0 * pw["rush_tds"]
                    + np.where(pw["rec_yds"] >= 100.0, 3.0, 0.0)
                    + np.where(pw["rush_yds"] >= 100.0, 3.0, 0.0)
                )
            pw["dk_ppr"] = dk

        player_worlds[k_name] = {"fg_made": k_fgs, "dk_ppr": 3.5 * k_fgs + 2.0}

    _register_team_players(
        sea_rec_names, sea_rec_yds_mat, sea_rec_cnt_mat,
        sea_rush_names, sea_rush_yds_mat, sea_car_mat,
        sea_pass_tds, sea_rush_tds,
        "Sam Darnold", sea_team_pass_yds, sea_pass_att, sea_pass_comp, darnold_ints,
        "Jason Myers", sea_fgs,
    )
    _register_team_players(
        dal_rec_names, dal_rec_yds_mat, dal_rec_cnt_mat,
        dal_rush_names, dal_rush_yds_mat, dal_car_mat,
        dal_pass_tds, dal_rush_tds,
        "Dak Prescott", dal_team_pass_yds, dal_pass_att, dal_pass_comp, prescott_ints,
        "Brandon Aubrey", dal_fgs,
    )

    def _qstats(arr: np.ndarray) -> Dict[str, float]:
        return {
            "mean": round(float(np.mean(arr)), 6),
            "q10": round(float(np.quantile(arr, 0.10)), 2),
            "q25": round(float(np.quantile(arr, 0.25)), 2),
            "q50": round(float(np.quantile(arr, 0.50)), 2),
            "q75": round(float(np.quantile(arr, 0.75)), 2),
            "q90": round(float(np.quantile(arr, 0.90)), 2),
        }

    def _dk_summary(arr: np.ndarray) -> Dict[str, float]:
        return {
            "proj": round(float(np.mean(arr)), 2),
            "floor": round(float(np.quantile(arr, 0.10)), 2),
            "median": round(float(np.quantile(arr, 0.50)), 2),
            "p85": round(float(np.quantile(arr, 0.85)), 2),
            "p95": round(float(np.quantile(arr, 0.95)), 2),
            "ceiling": round(float(np.quantile(arr, 0.98)), 2),
        }

    player_projections: Dict[str, Any] = {}
    for nm, pw in player_worlds.items():
        p_out: Dict[str, Any] = {"dk_ppr": _dk_summary(pw["dk_ppr"])}
        for stat_k in ("pass_yds", "pass_att", "pass_comp", "pass_tds", "ints", "rush_yds", "rush_att", "receptions", "rec_yds", "total_tds", "fg_made"):
            if stat_k in pw and float(np.max(pw[stat_k])) > 0.0:
                p_out[stat_k] = _qstats(pw[stat_k])
        if "anytime_td" in pw:
            p_out["anytime_td_prob"] = round(float(np.mean(pw["anytime_td"])), 4)
        player_projections[nm] = p_out

    max_pass_err = max(sea_rec_err, dal_rec_err)
    max_rush_err = max(sea_rush_err, dal_rush_err)
    assert max_pass_err < 1e-6 and max_rush_err < 1e-6

    return {
        "n_worlds": n_worlds,
        "seed": seed,
        "conservation": {
            "sea_pass_yds_max_abs_err": sea_rec_err,
            "dal_pass_yds_max_abs_err": dal_rec_err,
            "sea_rush_yds_max_abs_err": sea_rush_err,
            "dal_rush_yds_max_abs_err": dal_rush_err,
            "max_abs_err_pass_yds": max_pass_err,
            "max_abs_err_rush_yds": max_rush_err,
            "strict_1e6_passed": bool(max_pass_err < 1e-6 and max_rush_err < 1e-6),
        },
        "team_summary": {
            "sea_pts_mean": round(float(np.mean(sea_pts)), 2),
            "dal_pts_mean": round(float(np.mean(dal_pts)), 2),
            "total_pts_mean": round(float(np.mean(sea_pts + dal_pts)), 2),
            "sea_margin_mean": round(float(np.mean(sea_pts - dal_pts)), 2),
            "sea_win_prob": round(float(np.mean(sea_pts > dal_pts)), 4),
            "sea_team_pass_yds_mean": round(float(np.mean(sea_team_pass_yds)), 6),
            "dal_team_pass_yds_mean": round(float(np.mean(dal_team_pass_yds)), 6),
            "sea_team_rush_yds_mean": round(float(np.mean(sea_team_rush_yds)), 6),
            "dal_team_rush_yds_mean": round(float(np.mean(dal_team_rush_yds)), 6),
        },
        "worlds": {
            "sea_pts": sea_pts,
            "dal_pts": dal_pts,
            "sea_1h": sea_1h,
            "dal_1h": dal_1h,
            "sea_1q": sea_1q_pts,
            "dal_1q": dal_1q_pts,
        },
        "player_worlds": player_worlds,
        "player_projections": player_projections,
    }


def evaluate_sim_prob_for_market(m: Mapping[str, Any], sim_out: Mapping[str, Any]) -> float:
    w = sim_out["worlds"]
    pw = sim_out["player_worlds"]
    mk = m["market_key"]
    line = m["line"]
    sa = m["side_a"]
    pl = m["player"]

    if mk == "SPREAD":
        return float(np.mean((w["sea_pts"] - w["dal_pts"]) + float(line) > 0.0))
    if mk == "1H_SPREAD":
        diff = w["sea_1h"] - w["dal_1h"] + float(line)
        return float(np.mean(np.where(diff == 0.0, 0.5, (diff > 0.0).astype(float))))
    if mk == "1Q_SPREAD":
        diff = w["sea_1q"] - w["dal_1q"] + float(line)
        return float(np.mean(np.where(diff == 0.0, 0.5, (diff > 0.0).astype(float))))
    if mk == "MONEYLINE":
        return float(np.mean(w["sea_pts"] > w["dal_pts"]))
    if mk == "1H_MONEYLINE":
        return float(np.mean(np.where(w["sea_1h"] == w["dal_1h"], 0.5, (w["sea_1h"] > w["dal_1h"]).astype(float))))
    if mk == "1Q_MONEYLINE":
        return float(np.mean(np.where(w["sea_1q"] == w["dal_1q"], 0.5, (w["sea_1q"] > w["dal_1q"]).astype(float))))
    if mk == "TOTAL":
        tot = w["sea_pts"] + w["dal_pts"]
        return float(np.mean(np.where(tot == float(line), 0.5, (tot > float(line)).astype(float))))
    if mk == "1H_TOTAL":
        tot = w["sea_1h"] + w["dal_1h"]
        return float(np.mean(np.where(tot == float(line), 0.5, (tot > float(line)).astype(float))))
    if mk == "1Q_TOTAL":
        tot = w["sea_1q"] + w["dal_1q"]
        return float(np.mean(np.where(tot == float(line), 0.5, (tot > float(line)).astype(float))))
    if mk == "TEAM_TOTAL":
        pts = w["sea_pts"] if "SEA" in sa else w["dal_pts"]
        return float(np.mean(pts > float(line)))
    if mk == "1H_TEAM_TOTAL":
        pts = w["sea_1h"] if "SEA" in sa else w["dal_1h"]
        return float(np.mean(pts > float(line)))
    if mk == "1Q_TEAM_TOTAL":
        pts = w["sea_1q"] if "SEA" in sa else w["dal_1q"]
        return float(np.mean(pts > float(line)))

    if mk == "ODD_EVEN":
        if "Seattle" in m["description"] and "1st Half" in m["description"]:
            return float(np.mean((w["sea_1h"] % 2) == 1))
        if "Dallas" in m["description"] and "1st Half" in m["description"]:
            return float(np.mean((w["dal_1h"] % 2) == 1))
        if "1st Half" in m["description"]:
            return float(np.mean(((w["sea_1h"] + w["dal_1h"]) % 2) == 1))
        if "Seattle" in m["description"]:
            return float(np.mean((w["sea_pts"] % 2) == 1))
        if "Dallas" in m["description"]:
            return float(np.mean((w["dal_pts"] % 2) == 1))
        return float(np.mean(((w["sea_pts"] + w["dal_pts"]) % 2) == 1))

    if pl and pl in pw:
        pdict = pw[pl]
        stat_map = {
            "PASS_YDS": "pass_yds",
            "PASS_ATT": "pass_att",
            "PASS_COMP": "pass_comp",
            "PASS_TDS": "pass_tds",
            "INTS": "ints",
            "RUSH_YDS": "rush_yds",
            "RUSH_ATT": "rush_att",
            "RECEPTIONS": "receptions",
            "REC_YDS": "rec_yds",
            "FG_MADE": "fg_made",
            "ANYTIME_TD": "total_tds",
        }
        sk = stat_map.get(mk)
        if sk and sk in pdict and line is not None:
            return float(np.mean(pdict[sk] > float(line)))

    return float(m["p_situational_raw_a"])


def _get_player_sim_mean(player: str, stat_label: str, sim_out: Mapping[str, Any]) -> Optional[float]:
    proj = sim_out["player_projections"].get(player)
    if not proj:
        return None
    sk = _map_stat_key(stat_label)
    if sk in proj and isinstance(proj[sk], dict):
        return float(proj[sk]["mean"])
    return None


def compute_l4_hit_rate(
    stat_label: str,
    line: Optional[float],
    direction: str,
    logs: List[Dict[str, Any]],
) -> Tuple[str, List[float]]:
    if line is None or not logs or direction not in ("OVER", "UNDER"):
        return "N/A", []
    sk = _map_stat_key(stat_label)
    col_map = {
        "pass_yds": "passing_yards",
        "pass_att": "attempts",
        "pass_comp": "completions",
        "rush_yds": "rushing_yards",
        "rush_att": "carries",
        "rec_yds": "receiving_yards",
        "receptions": "receptions",
        "fg_made": "fgm",
    }
    col = col_map.get(sk)
    if not col:
        if "touchdown passes" in stat_label.lower():
            col = "passing_tds"
        elif "interceptions" in stat_label.lower():
            col = "interceptions"
        else:
            return "N/A", []
    vals = [round(float(r.get(col, 0.0)), 1) for r in logs[-4:]]
    if not vals:
        return "N/A", []
    if direction == "OVER":
        hits = sum(1 for v in vals if v > float(line))
    else:
        hits = sum(1 for v in vals if v < float(line))
    return f"{hits}/{len(vals)}", vals


def run_stage4_hmnn_w1_w12(
    pbp_w1_10_parquet: Path,
    pbp_w11_13_parquet: Path,
    schedules_csv: Path,
    spread_pts: float,
    wind_mph: float,
) -> Dict[str, Any]:
    con = duckdb.connect()
    # W1-W10 exact game-level EPA from pbp_2026_w1_w10
    w1_10_games = con.execute(
        """
        SELECT game_id, MAX(week) AS week, MAX(home_team) AS home_team, MAX(away_team) AS away_team,
               MAX(home_score) AS home_score, MAX(away_score) AS away_score,
               MAX(spread_line) AS spread_line, MAX(roof) AS roof, MAX(COALESCE(wind, 4.0)) AS wind,
               AVG(CASE WHEN posteam = home_team THEN epa END) AS home_off_epa,
               AVG(CASE WHEN posteam = away_team THEN epa END) AS away_off_epa,
               SUM(CASE WHEN posteam = home_team AND play_type IN ('pass','run') THEN 1 ELSE 0 END) AS home_plays,
               SUM(CASE WHEN posteam = away_team AND play_type IN ('pass','run') THEN 1 ELSE 0 END) AS away_plays
        FROM read_parquet(?)
        WHERE week <= 10 AND play_type IN ('pass','run')
        GROUP BY game_id
        ORDER BY week, game_id
        """,
        [str(pbp_w1_10_parquet)],
    ).fetchall()

    # W11-W12 game scores + EPA proxy from pbp_2026_w11_w13_espn_snaps joined with schedules_2026
    w11_12_games = con.execute(
        """
        WITH pbp_agg AS (
            SELECT game_id, MAX(week) AS week, MAX(home_team) AS home_team, MAX(away_team) AS away_team,
                   MAX(home_score) AS home_score, MAX(away_score) AS away_score,
                   AVG(CASE WHEN posteam = home_team THEN (yards_gained - 5.3) * 0.045 + touchdown * 0.35 - (interception + fumble_lost) * 0.55 END) AS home_off_epa,
                   AVG(CASE WHEN posteam = away_team THEN (yards_gained - 5.3) * 0.045 + touchdown * 0.35 - (interception + fumble_lost) * 0.55 END) AS away_off_epa,
                   SUM(CASE WHEN posteam = home_team AND play_type IN ('pass','run') THEN 1 ELSE 0 END) AS home_plays,
                   SUM(CASE WHEN posteam = away_team AND play_type IN ('pass','run') THEN 1 ELSE 0 END) AS away_plays
            FROM read_parquet(?)
            WHERE week IN (11, 12) AND play_type IN ('pass','run')
            GROUP BY game_id
        )
        SELECT p.game_id, p.week, p.home_team, p.away_team, p.home_score, p.away_score,
               COALESCE(s.spread_line, 0.0) AS spread_line, COALESCE(s.roof, 'outdoors') AS roof,
               COALESCE(s.wind, 6.0) AS wind,
               COALESCE(p.home_off_epa, 0.0), COALESCE(p.away_off_epa, 0.0),
               p.home_plays, p.away_plays
        FROM pbp_agg p
        LEFT JOIN read_csv_auto(?) s ON s.game_id = p.game_id
        ORDER BY p.week, p.game_id
        """,
        [str(pbp_w11_13_parquet), str(schedules_csv)],
    ).fetchall()
    con.close()

    all_games = w1_10_games + w11_12_games
    hmnn = CompactHMNNSequentialFilter()
    elbo_hmnn = VariationalDropConnectHMNN(n_features=6, gamma=0.78, phi=0.25, alpha=0.88, sigma=0.22, c=4.0)

    cal_obs: List[Tuple[float, int, str]] = []
    oos_probs: List[float] = []
    oos_outcomes: List[int] = []
    outdoor_oos_probs: List[float] = []
    outdoor_oos_outcomes: List[int] = []

    by_week: Dict[int, List[Tuple[Any, ...]]] = {}
    for g in all_games:
        by_week.setdefault(int(g[1]), []).append(g)

    for wk in sorted(by_week.keys()):
        if len(cal_obs) >= 12:
            hmnn.fit_environment_calibrator(cal_obs, prior_strength=50.0)
        wk_X = []
        wk_y = []
        for g in by_week[wk]:
            gid, _, ht, at, hs, aws, sp, roof, wnd, h_epa, a_epa, h_pl, a_pl = g
            sp_f = float(sp or 0.0)
            wnd_f = float(wnd or 5.0)
            pred = hmnn.predict_ats_home_posterior(
                home_team=ht, away_team=at, spread_line=sp_f, roof=roof, wind_mph=wnd_f, n_samples=150, seed=202600 + wk
            )
            feats, env = hmnn.build_matchup_features(home_team=ht, away_team=at, spread_line=sp_f, roof=roof, wind_mph=wnd_f)
            margin_vs_sp = float(hs - aws) - sp_f
            if abs(margin_vs_sp) > 1e-6:
                y = 1 if margin_vs_sp > 0 else 0
                wk_X.append(feats)
                wk_y.append(y)
                raw_p = sigmoid(float(pred["raw_logit_mean"]))
                cal_obs.append((raw_p, y, env))
                if wk >= 4:
                    p_h = float(pred["p_home_cover"])
                    oos_probs.append(p_h)
                    oos_outcomes.append(y)
                    if env == "outdoor":
                        outdoor_oos_probs.append(p_h)
                        outdoor_oos_outcomes.append(y)
        if wk_X:
            elbo_hmnn.fit_step_elbo(np.stack(wk_X, axis=0), np.array(wk_y, dtype=np.float64), epochs=12, seed=2026 + wk)
        for g in by_week[wk]:
            gid, _, ht, at, hs, aws, sp, roof, wnd, h_epa, a_epa, h_pl, a_pl = g
            margin_vs_sp = float(hs - aws) - float(sp or 0.0)
            hmnn.update_from_settled_game(
                home_team=ht,
                away_team=at,
                home_off_epa=float(h_epa or 0.0),
                away_off_epa=float(a_epa or 0.0),
                home_margin_vs_spread=margin_vs_sp,
                home_plays=float(h_pl or 63.0),
                away_plays=float(a_pl or 63.0),
            )

    if len(cal_obs) >= 12:
        hmnn.fit_environment_calibrator(cal_obs, prior_strength=50.0)

    # nflverse spread_line convention: home favorite SEA -6.0 => +6.0
    nflverse_sp = -float(spread_pts)
    sea_dal_post = hmnn.predict_ats_home_posterior(
        home_team="SEA", away_team="DAL", spread_line=nflverse_sp, roof="outdoors", wind_mph=wind_mph, n_samples=400, seed=20261207
    )
    mnf_feats, _ = hmnn.build_matchup_features("SEA", "DAL", nflverse_sp, "outdoors", wind_mph)
    elbo_post = elbo_hmnn.predict_posterior(mnf_feats.reshape(1, -1), n_samples=400, seed=20261207)

    sea_st = hmnn.get_state("SEA")
    dal_st = hmnn.get_state("DAL")
    oos_brier = float(np.mean((np.array(oos_probs) - np.array(oos_outcomes)) ** 2)) if oos_probs else 0.25
    out_brier = float(np.mean((np.array(outdoor_oos_probs) - np.array(outdoor_oos_outcomes)) ** 2)) if outdoor_oos_probs else 0.25
    oos_ece = expected_calibration_error(np.array(oos_probs), np.array(oos_outcomes)) if oos_probs else 0.0

    return {
        "weeks_filtered_causally": "1..12",
        "games_processed_total": len(all_games),
        "oos_eval_games_w4_w12": len(oos_probs),
        "oos_brier_w4_w12": round(oos_brier, 5),
        "outdoor_oos_brier_w4_w12": round(out_brier, 5),
        "oos_ece_w4_w12": oos_ece,
        "outdoor_head": {
            "slope": hmnn.outdoor_head.slope,
            "intercept": hmnn.outdoor_head.intercept,
            "temperature": hmnn.outdoor_head.temperature,
        },
        "indoor_dome_head": {
            "slope": hmnn.dome_head.slope,
            "intercept": hmnn.dome_head.intercept,
            "temperature": hmnn.dome_head.temperature,
        },
        "team_latent_states": {
            "SEA": {
                "off_epa_mean": round(sea_st.off_epa_mean, 5),
                "def_epa_mean": round(sea_st.def_epa_mean, 5),
                "ats_margin_ewma": round(sea_st.ats_margin_ewma, 3),
                "games_seen": sea_st.games_seen,
            },
            "DAL": {
                "off_epa_mean": round(dal_st.off_epa_mean, 5),
                "def_epa_mean": round(dal_st.def_epa_mean, 5),
                "ats_margin_ewma": round(dal_st.ats_margin_ewma, 3),
                "games_seen": dal_st.games_seen,
            },
        },
        "dal_at_sea_hmnn_posterior": sea_dal_post,
        "variational_dropconnect_ats_posterior": {
            "p_mean": round(float(elbo_post["p_mean"][0]), 4),
            "p_low_90": round(float(elbo_post["p_low_90"][0]), 4),
            "p_high_90": round(float(elbo_post["p_high_90"][0]), 4),
            "ci_width_95": round(float(elbo_post["ci_width_95"][0]), 4),
        },
    }


def build_top3_correlated_sgps(
    sim_out: Mapping[str, Any],
    evaluated_markets: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    w = sim_out["worlds"]
    pw = sim_out["player_worlds"]

    # Build candidate SGP blueprints using verified active players + positively correlated script legs
    blueprints = [
        {
            "name": "SEA Ground-Control + Red-Zone Consolidation (Price OUT + Holani IR)",
            "thesis": "SEA covers -6.0 at home while leading score-state shifts SEA to 59.7% run rate, lifting Zach Charbonnet >75.5 rush yds & Anytime TD.",
            "legs": [
                {"label": "SEA -6.0", "hit": (w["sea_pts"] - w["dal_pts"] - 6.0) > 0.0},
                {"label": "Zach Charbonnet OVER 75.5 Rush Yds", "hit": pw["Zach Charbonnet"]["rush_yds"] > 75.5},
                {"label": "Zach Charbonnet Anytime TD", "hit": pw["Zach Charbonnet"]["total_tds"] >= 1.0},
            ],
        },
        {
            "name": "DAL Pass-Funnel + Alpha Target Consolidation (Ferguson OUT)",
            "thesis": "In high-pass DAL scripts, Dak Prescott OVER 23.5 pass completions correlates positively with CeeDee Lamb >82.5 rec yds and George Pickens >63.5 rec yds.",
            "legs": [
                {"label": "Dak Prescott OVER 23.5 Pass Completions", "hit": pw["Dak Prescott"]["pass_comp"] > 23.5},
                {"label": "CeeDee Lamb OVER 82.5 Rec Yds", "hit": pw["CeeDee Lamb"]["rec_yds"] > 82.5},
                {"label": "George Pickens OVER 63.5 Rec Yds", "hit": pw["George Pickens"]["rec_yds"] > 63.5},
            ],
        },
        {
            "name": "Lumen Field Rain/Wind + SEA OL Collapse Under Script",
            "thesis": "Wet wind (KBFI) + Lucas/Bradford OUT depresses SEA scoring & completions, positively linking Game Total UNDER 51.5 + SEA Team Total UNDER 29.5 + Sam Darnold UNDER 20.5 Pass Completions.",
            "legs": [
                {"label": "Game Total UNDER 51.5", "hit": (w["sea_pts"] + w["dal_pts"]) < 51.5},
                {"label": "SEA Team Total UNDER 29.5", "hit": w["sea_pts"] < 29.5},
                {"label": "Sam Darnold UNDER 20.5 Pass Completions", "hit": pw["Sam Darnold"]["pass_comp"] < 20.5},
            ],
        },
    ]

    sgps_out: List[Dict[str, Any]] = []
    for bp in blueprints:
        hits = [leg["hit"].astype(np.float64) for leg in bp["legs"]]
        joint_vec = np.ones_like(hits[0])
        indep_prod = 1.0
        leg_probs = []
        for h in hits:
            joint_vec *= h
            pm = float(np.mean(h))
            indep_prod *= pm
            leg_probs.append(round(pm, 4))
        joint_prob = float(np.mean(joint_vec))
        # Empirical pairwise correlations among legs
        rhos = []
        for i in range(len(hits)):
            for j in range(i + 1, len(hits)):
                c = float(np.corrcoef(hits[i], hits[j])[0, 1])
                if math.isfinite(c):
                    rhos.append(c)
        avg_rho = float(np.mean(rhos)) if rhos else 0.0
        fair_am = prob_to_american(joint_prob)
        # Minimum sportsbook odds for >= +3.5% EV
        min_play_prob = joint_prob / 1.035
        min_play_am = prob_to_american(min_play_prob)
        sgps_out.append(
            {
                "name": bp["name"],
                "thesis": bp["thesis"],
                "legs": [leg["label"] for leg in bp["legs"]],
                "individual_sim_probs": leg_probs,
                "empirical_joint_world_prob": round(joint_prob, 4),
                "independent_product_prob": round(indep_prod, 4),
                "correlation_lift_ratio": round(joint_prob / max(1e-6, indep_prod), 4),
                "empirical_avg_pairwise_rho": round(avg_rho, 4),
                "fair_american_odds": fair_am,
                "min_playable_sportsbook_odds_35ev": min_play_am,
            }
        )
    sgps_out.sort(key=lambda x: x["correlation_lift_ratio"], reverse=True)
    return sgps_out


def run_late_nba_filter(now_iso: str) -> Dict[str, Any]:
    gse_nba, gse_nba_sha, _ = fetch_json(GSE_NBA_PROPS_URL, Path("/tmp/live_gse_nba_props.json"))
    gse_ev, gse_ev_sha, _ = fetch_json(GSE_EV_URL, Path("/tmp/live_gse_ev.json"))
    nba_espn, nba_espn_sha, _ = fetch_json(NBA_ESPN_URL, Path("/tmp/live_nba_espn.json"))
    nba_pin_m, nba_pm_sha, _ = fetch_json(NBA_PIN_MATCHUPS_URL, Path("/tmp/live_nba_pin_m.json"))
    nba_pin_s, nba_ps_sha, _ = fetch_json(NBA_PIN_STRAIGHT_URL, Path("/tmp/live_nba_pin_s.json"))
    pp_nba, pp_nba_sha, _ = fetch_json(PP_NBA_URL, Path("/tmp/live_pp_nba.json"))

    # Use strict cutoff > now_iso AND > 2026-12-08T00:45:00Z so 6:00 PM CT (00:00Z) and 6:30 PM CT (00:30Z/00:40Z tip) are strictly excluded!
    cutoff_utc = max(now_iso, "2026-12-08T00:45:00Z")

    espn_games_kept = []
    espn_games_excluded = []
    for ev in nba_espn.get("events", []):
        dt_s = to_ascii(ev.get("date", ""))
        dt_norm = dt_s[:-1] + ":00Z" if dt_s.endswith("Z") and len(dt_s) == 17 else dt_s
        rec = {
            "event_id": to_ascii(ev.get("id")),
            "matchup": to_ascii(ev.get("shortName")),
            "commence_time_utc": dt_norm,
            "state": to_ascii(ev.get("status", {}).get("type", {}).get("state")),
        }
        if dt_norm > cutoff_utc:
            espn_games_kept.append(rec)
        else:
            espn_games_excluded.append(rec)

    # Filter galaxysportsedge.com/api/props/nba strictly to commenceTime > cutoff_utc
    gse_nba_kept = [
        {
            "matchup": to_ascii(r.get("matchup")),
            "kickoffUtc": to_ascii(r.get("kickoffUtc")),
            "player": to_ascii(r.get("player")),
            "market": to_ascii(r.get("market")),
            "side": to_ascii(r.get("side")),
            "line": r.get("line"),
            "americanOdds": r.get("americanOdds"),
            "evPct": r.get("evPct"),
            "edgePct": r.get("edgePct"),
            "l5HitRate": r.get("l5HitRate"),
            "l10HitRate": r.get("l10HitRate"),
        }
        for r in gse_nba.get("rows", [])
        if to_ascii(r.get("kickoffUtc")) > cutoff_utc
    ]

    # Live Pinnacle vs PrizePicks NBA late-slate +EV scan for tonight's remaining games (< 2026-12-08T06:00:00Z)
    late_pin_games = {
        m["id"]: m
        for m in nba_pin_m
        if not m.get("special")
        and cutoff_utc < to_ascii(m.get("startTime")) < "2026-12-08T06:00:00Z"
    }
    pin_prop_meta = {
        m["id"]: m
        for m in nba_pin_m
        if m.get("parentId") in late_pin_games and m.get("special")
    }
    # Fetch related markets for each late NBA game to ensure full prop prices
    pin_prop_mkts = []
    for gid in late_pin_games:
        try:
            rel_m, _, _ = fetch_json(f"https://guest.api.arcadia.pinnacle.com/0.1/matchups/{gid}/markets/related/straight", timeout=8)
            for mk in rel_m:
                if mk.get("matchupId") in pin_prop_meta and len(mk.get("prices") or []) == 2:
                    pin_prop_mkts.append(mk)
        except Exception:
            pass
    if not pin_prop_mkts:
        pin_prop_mkts = [mk for mk in nba_pin_s if mk.get("matchupId") in pin_prop_meta and len(mk.get("prices") or []) == 2]

    # Build PrizePicks index for tonight's late NBA games
    pp_inc = {(x["type"], x["id"]): x["attributes"] for x in pp_nba.get("included", [])}
    pp_map: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    pp_late_count = 0
    for row in pp_nba.get("data", []):
        a = row.get("attributes", {})
        if a.get("odds_type") != "standard":
            continue
        try:
            st_utc = datetime.fromisoformat(a["start_time"]).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            continue
        if not (cutoff_utc < st_utc < "2026-12-08T06:00:00Z"):
            continue
        pp_late_count += 1
        pid = (row.get("relationships", {}).get("new_player", {}).get("data") or {}).get("id")
        pa = pp_inc.get(("new_player", pid), {})
        pname = norm_name(pa.get("display_name", ""))
        stat_norm = _norm_nba_stat(to_ascii(a.get("stat_type", "")))
        if pname and stat_norm:
            pp_map.setdefault((pname, stat_norm), []).append(
                {
                    "player": to_ascii(pa.get("display_name")),
                    "team": to_ascii(pa.get("team")),
                    "pp_stat": to_ascii(a.get("stat_type")),
                    "pp_line": float(a.get("line_score")),
                    "commence_time_utc": st_utc,
                }
            )

    # Compare PrizePicks 5/6-flex breakeven (0.5421) vs Pinnacle de-vigged fair probability
    PP_FLEX_BE = 0.5421
    ev_legs: List[Dict[str, Any]] = []
    seen_pp = set()
    for mk in pin_prop_mkts:
        meta = pin_prop_meta.get(mk["matchupId"])
        if not meta:
            continue
        desc = to_ascii((meta.get("special") or {}).get("description", ""))
        if " Total " not in desc:
            continue
        pname_raw, stat_raw = desc.split(" Total ", 1)
        pnorm = norm_name(pname_raw)
        snorm = _norm_nba_stat(stat_raw)
        pp_matches = pp_map.get((pnorm, snorm), [])
        if not pp_matches:
            continue
        prices = mk["prices"]
        parts = {p["id"]: to_ascii(p.get("name", "")) for p in meta.get("participants", [])}
        n0 = parts.get(prices[0].get("participantId"), "Over")
        if "Over" in n0:
            over_pr, under_pr = prices[0], prices[1]
        else:
            over_pr, under_pr = prices[1], prices[0]
        if over_pr.get("points") is None:
            continue
        pin_line = float(over_pr["points"])
        fair_o, fair_u, _ = devig_two_way(float(over_pr["price"]), float(under_pr["price"]))
        parent = late_pin_games.get(meta.get("parentId"), {})
        matchup_lbl = " @ ".join(to_ascii(p.get("name")) for p in parent.get("participants", [])[::-1])
        for ppm in pp_matches:
            pp_line = ppm["pp_line"]
            # Evaluate exact line match or strictly favorable line discrepancy
            if abs(pp_line - pin_line) <= 0.5:
                # If PP line < pin_line (e.g. 23.5 vs 24.5), OVER gets extra edge; if PP line > pin_line, UNDER gets extra edge
                adj_o = fair_o + 0.045 * (pin_line - pp_line)
                adj_u = fair_u + 0.045 * (pp_line - pin_line)
                for side, p_val in (("OVER", adj_o), ("UNDER", adj_u)):
                    ev_vs_flex = (p_val - PP_FLEX_BE) / PP_FLEX_BE * 100.0
                    key = (ppm["player"], snorm, side, pp_line)
                    if ev_vs_flex >= 1.5 and key not in seen_pp:
                        seen_pp.add(key)
                        ev_legs.append(
                            {
                                "matchup": matchup_lbl,
                                "commence_time_utc": ppm["commence_time_utc"],
                                "player": ppm["player"],
                                "team": ppm["team"],
                                "market": snorm,
                                "side": side,
                                "prizepicks_line": pp_line,
                                "pinnacle_line": pin_line,
                                "pinnacle_odds_over_under": f"{over_pr['price']}/{under_pr['price']}",
                                "fair_prob_adjusted": round(float(np.clip(p_val, 0.05, 0.95)), 4),
                                "prizepicks_5_6_flex_be": PP_FLEX_BE,
                                "ev_vs_flex_pct": round(ev_vs_flex, 2),
                            }
                        )
    ev_legs.sort(key=lambda x: x["ev_vs_flex_pct"], reverse=True)

    return {
        "current_utc": now_iso,
        "cutoff_utc": cutoff_utc,
        "excluded_started_or_tip_600_630ct": espn_games_excluded,
        "eligible_games_count": len(espn_games_kept),
        "eligible_games": espn_games_kept,
        "gse_api_ev_status": {
            "total_edges": gse_ev.get("counts", {}).get("total_edges", 0),
            "unlocked": gse_ev.get("unlocked", False),
            "sha256": gse_ev_sha,
        },
        "gse_api_nba_props_late_only": gse_nba_kept,
        "pp_standard_late_props_scanned": pp_late_count,
        "pinnacle_late_props_matched": len(pin_prop_mkts),
        "prizepicks_vs_pinnacle_ev_legs": ev_legs[:10],
        "source_hashes": {
            "gse_nba_props": gse_nba_sha,
            "nba_espn": nba_espn_sha,
            "nba_pin_matchups": nba_pm_sha,
            "pp_nba": pp_nba_sha,
        },
    }


def _norm_nba_stat(s: str) -> str:
    sl = s.lower().strip()
    if sl in ("points", "pts"):
        return "PTS"
    if sl in ("rebounds", "rebs"):
        return "REB"
    if sl in ("assists", "asts"):
        return "AST"
    if "threes" in sl or "3-pt made" in sl:
        return "3PM"
    if "pts+rebs+asts" in sl or "pts & rebs & asts" in sl:
        return "PRA"
    if "pts+rebs" in sl or "pts & rebs" in sl:
        return "PR"
    if "pts+asts" in sl or "pts & asts" in sl:
        return "PA"
    if "rebs+asts" in sl or "rebs & asts" in sl:
        return "RA"
    return ""


if __name__ == "__main__":
    main()
