#!/usr/bin/env python3
"""
GSE Windows-Native Overnight Calibration Lab (R&D Only).

Executes two synchronized R&D verification tracks without mutating live picks or
bypassing CALIBRATION_ADJUSTMENTS_ENABLED:
  Track 1: Captures Pinnacle guest-API sharp player props + limits into WAL-mode
           SQLite snapshots, grades completed NHL/NBA/NFL fixtures against free
           ESPN public box scores, and fits chronological time-holdout calibrators
           (enforcing b=0 symmetric temperature until n >= 1,000 settled rows).
  Track 2: Runs deterministic multi-sport walk-forward sweeps across
           score_dist_v2, market_fusion_v2, prop_calibration_v2, and
           oof_logit_temp_calibration (including Murphy Brier, selected-slice
           ECE, Injury Shock Guard, and fractional Kelly x clvDeflator).

Polymarket is strictly excluded under compliance hold. Trainer-ready JSONL rows
write to brain/feeds/2026-11-28/ only (never brain/mind.jsonl).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
import urllib.error
import urllib.request

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.oof_logit_temp_calibration import (  # noqa: E402
    barber_conformal_abstention_gate,
    logit,
    sigmoid,
    verify_shuffled_time_placebo_clv,
)
from intelligence.markets.market_fusion_v2 import (  # noqa: E402
    evaluate_fusion_promotion_gate,
    fit_nested_walkforward_fusion,
    offset_logit_fuse,
)
from intelligence.markets.nb2_prop_pricing_and_steam_detector import (  # noqa: E402
    american_to_decimal,
    shin_devig,
)
from intelligence.markets.pinnacle_prop_limits_and_offer_ev import (  # noqa: E402
    compute_prop_limit_aware_kelly_cap,
)
from intelligence.markets.prop_calibration_v2 import (  # noqa: E402
    KalshiBinaryCalibrator,
    SportsbookTwoWayPropCalibrator,
    get_league_prop_routing_profile,
)
from intelligence.markets.score_dist_v2 import (  # noqa: E402
    GameResult,
    calibrate_score_dist_oof,
    fit_weighted_glm_ratings,
    football_key_number_dist,
    mlb_nb2_dist,
    murphy_brier_decomposition,
    nba_pace_ot_dist,
    nhl_regulation_ot_eng_matrix,
)

DEFAULT_DB_PATH = REPO_ROOT / "data" / "calibration" / "overnight_pin_snaps.db"
DEFAULT_LOG_MD = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-28" / "overnight-calibration-lab-log.md"
DEFAULT_FEED_JSONL = REPO_ROOT / "brain" / "feeds" / "2026-11-28" / "2026-11-28-overnight-calibration-lab.jsonl"

PINNACLE_GUEST_BASE = "https://guest.api.arcadia.pinnacle.com/0.1"
PINNACLE_SPORT_IDS: Dict[str, int] = {"nhl": 19, "nba": 4, "nfl": 15}
ESPN_SPORT_PATHS: Dict[str, Tuple[str, str]] = {
    "nhl": ("hockey", "nhl"),
    "nba": ("basketball", "nba"),
    "nfl": ("football", "nfl"),
}

MIN_SETTLED_FOR_INTERCEPT = 1000
MIN_CLV_SAMPLES_FOR_DEFLATOR = 50
DEFAULT_KELLY_KAPPA = 0.25


def _assert_not_polymarket(label: str) -> None:
    if "polymarket" in str(label or "").strip().lower():
        raise ValueError("Polymarket is under compliance hold and excluded from calibration.")


def init_overnight_db(db_path: Path) -> sqlite3.Connection:
    """Initialize WAL-mode SQLite database for timestamped prop snapshots and box-score settlements."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.execute("PRAGMA busy_timeout=20000")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pin_props_snap (
            ts INTEGER NOT NULL,
            sport TEXT NOT NULL,
            game_date TEXT NOT NULL,
            away TEXT NOT NULL,
            home TEXT NOT NULL,
            player TEXT NOT NULL,
            market TEXT NOT NULL,
            period INTEGER NOT NULL,
            line REAL NOT NULL,
            side TEXT NOT NULL,
            price INTEGER NOT NULL,
            fair REAL NOT NULL,
            limit_amount REAL NOT NULL,
            PRIMARY KEY (ts, sport, game_date, player, market, line, side)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pin_settled (
            sport TEXT NOT NULL,
            game_date TEXT NOT NULL,
            game TEXT NOT NULL,
            player TEXT NOT NULL,
            stat TEXT NOT NULL,
            line REAL NOT NULL,
            actual REAL NOT NULL,
            over_won INTEGER NOT NULL,
            fair REAL NOT NULL,
            price INTEGER NOT NULL,
            settled_ts INTEGER NOT NULL,
            PRIMARY KEY (sport, game_date, game, player, stat, line)
        )
        """
    )
    conn.commit()
    return conn


def _http_get_json(url: str, headers: Optional[Mapping[str, str]] = None, timeout: int = 20) -> Any:
    req_headers = {
        "accept": "application/json",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GSE-Research/1.0",
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        return json.loads(raw.decode("utf-8") if raw else "[]")


def time_holdout_split(
    records: Sequence[Mapping[str, Any]],
    *,
    train_fraction: float = 0.7,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Split settled records chronologically without shuffling across time."""
    if not (0.1 <= train_fraction <= 0.9):
        raise ValueError(f"train_fraction must lie in [0.1, 0.9], got {train_fraction!r}")
    ordered = sorted(
        (dict(r) for r in records),
        key=lambda r: (str(r.get("game_date") or ""), int(r.get("ts") or 0), str(r.get("player") or "")),
    )
    if len(ordered) < 2:
        return ordered, []
    cut = max(1, min(len(ordered) - 1, int(len(ordered) * train_fraction)))
    return ordered[:cut], ordered[cut:]


def compute_clv_deflator(clv_sample_count: int) -> float:
    """Return conservative CLV deflator: 0.0 below 50 settled CLV samples, scaling to 1.0."""
    n = int(clv_sample_count)
    if n < MIN_CLV_SAMPLES_FOR_DEFLATOR:
        return 0.0
    return min(1.0, float(n - MIN_CLV_SAMPLES_FOR_DEFLATOR + 1) / 50.0)


def compute_selected_slice_ece(
    probs: Sequence[float],
    outcomes: Sequence[int | float],
    fair_probs: Sequence[float],
    *,
    min_edge: float = 0.0,
) -> Dict[str, Any]:
    """Compute signed calibration gap on the +EV selected slice (mean(p_cal - y) on selected items)."""
    p_arr = np.asarray(probs, dtype=np.float64)
    y_arr = np.asarray(outcomes, dtype=np.float64)
    q_arr = np.asarray(fair_probs, dtype=np.float64)
    mask = (p_arr - q_arr) > float(min_edge)
    if not np.any(mask):
        return {
            "selected_n": 0,
            "selected_slice_signed_gap": 0.0,
            "selected_slice_abs_ece": 0.0,
            "population_mean_p": float(np.mean(p_arr)) if p_arr.size else 0.0,
            "population_mean_y": float(np.mean(y_arr)) if y_arr.size else 0.0,
        }
    sel_p = p_arr[mask]
    sel_y = y_arr[mask]
    signed_gap = float(np.mean(sel_p - sel_y))
    return {
        "selected_n": int(np.sum(mask)),
        "selected_slice_signed_gap": signed_gap,
        "selected_slice_abs_ece": abs(signed_gap),
        "population_mean_p": float(np.mean(p_arr)),
        "population_mean_y": float(np.mean(y_arr)),
    }


def size_after_calibration(
    p_cal: float,
    american_price: int,
    *,
    clv_sample_count: int,
    market: str = "POINTS",
    limit_usd: float = 250.0,
    bankroll_usd: float = 10_000.0,
    kappa: float = DEFAULT_KELLY_KAPPA,
) -> Dict[str, Any]:
    """Compute fractional Kelly [0.25, 0.30] x clvDeflator capped by Pinnacle liquidity & hold floor."""
    if not (0.25 <= kappa <= 0.30):
        raise ValueError(f"Fractional Kelly kappa must stay in [0.25, 0.30], got {kappa!r}")
    dec = american_to_decimal(int(american_price))
    b_net = dec - 1.0
    p = float(p_cal)
    q = 1.0 - p
    full_kelly = max(0.0, ((p * b_net) - q) / b_net) if b_net > 0.0 else 0.0
    deflator = compute_clv_deflator(clv_sample_count)
    effective_fraction = full_kelly * float(kappa) * deflator
    raw_edge = max(0.0, p - (1.0 / dec))
    cap_info = compute_prop_limit_aware_kelly_cap(
        market=market,
        raw_edge=raw_edge,
        limit_amount_usd=float(limit_usd),
    )
    capped_fraction = min(effective_fraction, float(cap_info["effective_max_kelly"]))
    raw_usd = bankroll_usd * effective_fraction
    capped_usd = round(min(bankroll_usd * capped_fraction, float(limit_usd)), 2)
    return {
        "full_kelly_fraction": full_kelly,
        "clv_deflator": deflator,
        "effective_fraction": capped_fraction,
        "uncapped_usd": raw_usd,
        "capped_usd": capped_usd,
        "limit_usd": float(cap_info["inferred_limit_usd"]),
        "inside_sharp_hold_veto": bool(cap_info["inside_sharp_hold_veto"]),
    }


def capture_pinnacle_live_props(
    conn: sqlite3.Connection,
    sports: Sequence[str] = ("nhl", "nba", "nfl"),
    *,
    max_specials_per_sport: int = 30,
) -> Dict[str, Any]:
    """Attempt live Pinnacle guest prop capture when PINNACLE_GUEST_API_KEY is configured."""
    for sp in sports:
        _assert_not_polymarket(sp)
    api_key = os.environ.get("PINNACLE_GUEST_API_KEY", "").strip()
    if not api_key:
        return {
            "capture_status": "skipped_no_pinnacle_key",
            "captured_rows": 0,
            "sports_attempted": list(sports),
        }

    headers = {"x-api-key": api_key}
    ts_now = int(time.time())
    captured = 0
    errors: List[str] = []

    for sp in sports:
        sid = PINNACLE_SPORT_IDS.get(sp.lower())
        if sid is None:
            continue
        try:
            feed = _http_get_json(f"{PINNACLE_GUEST_BASE}/sports/{sid}/matchups", headers=headers, timeout=15)
        except Exception as exc:
            errors.append(f"{sp}: {exc}")
            continue

        fixture_info: Dict[int, Tuple[str, str, str]] = {}
        for m in feed if isinstance(feed, list) else []:
            parts = [str(p.get("name") or "") for p in (m.get("participants") or [])]
            if len(parts) >= 2 and m.get("id") is not None:
                fixture_info[int(m["id"])] = (str(m.get("startTime") or "")[:10], parts[0], parts[1])

        specials = [
            x
            for x in (feed if isinstance(feed, list) else [])
            if x.get("type") == "special" and (x.get("special") or {}).get("category") == "Player Props"
        ][:max_specials_per_sport]

        for spec in specials:
            desc = str((spec.get("special") or {}).get("description") or "")
            player, _, tail = desc.rpartition(" Total ")
            market = f"Total {tail}" if tail else desc
            try:
                mkts = _http_get_json(
                    f"{PINNACLE_GUEST_BASE}/matchups/{spec['id']}/markets/related/straight",
                    headers=headers,
                    timeout=15,
                )
            except Exception:
                continue

            for mkt in mkts if isinstance(mkts, list) else []:
                if mkt.get("type") not in ("total", "spread", "moneyline"):
                    continue
                prices = {
                    str(p.get("designation") or "").lower(): (p.get("price"), p.get("points"))
                    for p in (mkt.get("prices") or [])
                    if p.get("price") is not None
                }
                if "over" not in prices or "under" not in prices:
                    continue
                over_price, pts = prices["over"]
                under_price, _ = prices["under"]
                try:
                    fair_res = shin_devig(american_to_decimal(float(over_price)), american_to_decimal(float(under_price)))
                except ValueError:
                    continue
                lim = float(((mkt.get("limits") or [{}])[0]).get("amount") or 250.0)
                g_date, away, home = fixture_info.get(int(spec.get("parentId") or 0), ("", "", ""))
                if not g_date:
                    continue
                line_val = float(pts or 0.0)
                period = int(mkt.get("period") or 0)
                for side_name, am_price, f_prob in (
                    ("over", int(over_price), float(fair_res["p_a"])),
                    ("under", int(under_price), float(fair_res["p_b"])),
                ):
                    conn.execute(
                        "INSERT OR REPLACE INTO pin_props_snap VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (ts_now, sp.lower(), g_date, away, home, player.strip() or desc, market, period, line_val, side_name, am_price, f_prob, lim),
                    )
                    captured += 1
        conn.commit()

    status = "captured_live" if captured > 0 else ("upstream_unavailable_graceful" if errors else "no_props_open")
    return {
        "capture_status": status,
        "captured_rows": captured,
        "sports_attempted": list(sports),
        "errors": errors[:5],
    }


def probe_espn_public_scoreboards(sports: Sequence[str] = ("nhl", "nba", "nfl")) -> Dict[str, Any]:
    """Read-only free-first health check of ESPN public scoreboards (zero auth)."""
    summary: Dict[str, Any] = {}
    for sp in sports:
        _assert_not_polymarket(sp)
        pair = ESPN_SPORT_PATHS.get(sp.lower())
        if not pair:
            continue
        espn_sp, espn_lg = pair
        try:
            payload = _http_get_json(
                f"https://site.api.espn.com/apis/site/v2/sports/{espn_sp}/{espn_lg}/scoreboard",
                timeout=12,
            )
            events = payload.get("events") or []
            completed = sum(
                1 for ev in events if bool(((ev.get("status") or {}).get("type") or {}).get("completed"))
            )
            summary[sp] = {"ok": True, "events": len(events), "completed": completed}
        except Exception as exc:
            summary[sp] = {"ok": False, "error": str(exc)[:140]}
    return summary


_MARKET_TO_ESPN_STAT: Dict[str, Tuple[str, ...]] = {
    "total points": ("pts", "points"),
    "total goals": ("g", "goals"),
    "total assists": ("a", "assists", "ast"),
    "total shots on goal": ("s", "sog", "shots"),
    "total rebounds": ("reb", "rebounds"),
    "total passing yards": ("yds", "passing_yards"),
    "total rushing yards": ("yds", "rushing_yards"),
    "total receiving yards": ("yds", "receiving_yards"),
    "total receptions": ("rec", "receptions"),
}


def extract_espn_player_stats(summary_payload: Mapping[str, Any]) -> Dict[str, Dict[str, float]]:
    """Extract normalized lowercase player -> {stat_key: value} from ESPN summary JSON."""
    player_stats: Dict[str, Dict[str, float]] = {}
    box = summary_payload.get("boxscore") or {}
    for team_block in box.get("players") or []:
        for stat_cat in team_block.get("statistics") or []:
            labels = [str(lbl or "").strip().lower() for lbl in (stat_cat.get("labels") or stat_cat.get("names") or [])]
            cat_name = str(stat_cat.get("name") or "").strip().lower()
            for ath_entry in stat_cat.get("athletes") or []:
                ath = ath_entry.get("athlete") or {}
                pname = str(ath.get("displayName") or "").strip().lower()
                if not pname:
                    continue
                vals = ath_entry.get("stats") or []
                dest = player_stats.setdefault(pname, {})
                for idx, raw_v in enumerate(vals):
                    if idx >= len(labels):
                        break
                    lbl = labels[idx]
                    try:
                        num = float(str(raw_v).split("/")[0])
                    except ValueError:
                        continue
                    dest[lbl] = num
                    if cat_name:
                        dest[f"{cat_name}.{lbl}"] = num
                if "g" in dest and "a" in dest and "points" not in dest:
                    dest["points"] = dest["g"] + dest["a"]
    return player_stats


def _team_match(team_name: str, espn_name: str) -> bool:
    a = str(team_name or "").strip().lower()
    b = str(espn_name or "").strip().lower()
    return bool(a and b and (a in b or b in a or a.split()[-1] == b.split()[-1]))


def settle_pending_props_from_espn(
    conn: sqlite3.Connection,
    *,
    before_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Grade unsettled pin_props_snap Over rows against completed ESPN public box scores."""
    todo = conn.execute(
        """
        SELECT s.sport, s.game_date, s.away, s.home, s.player, s.market, s.line, AVG(s.fair), MAX(s.price)
        FROM pin_props_snap s
        WHERE s.side = 'over'
          AND NOT EXISTS (
              SELECT 1 FROM pin_settled p
              WHERE UPPER(p.sport) = UPPER(s.sport)
                AND p.game_date = s.game_date
                AND p.player = s.player
                AND p.line = s.line
          )
        GROUP BY s.sport, s.game_date, s.away, s.home, s.player, s.market, s.line
        """
    ).fetchall()
    if before_date:
        todo = [r for r in todo if r[1] and str(r[1]) < str(before_date)]

    by_fixture: Dict[Tuple[str, str, str, str], List[Tuple[Any, ...]]] = {}
    for row in todo:
        _assert_not_polymarket(row[0])
        by_fixture.setdefault((str(row[0]).lower(), str(row[1]), str(row[2]), str(row[3])), []).append(row)

    graded = 0
    ts_now = int(time.time())
    for (sport, g_date, away, home), f_rows in sorted(by_fixture.items()):
        pair = ESPN_SPORT_PATHS.get(sport)
        if not pair or not g_date:
            continue
        espn_sp, espn_lg = pair
        ymd = g_date.replace("-", "")
        try:
            sb = _http_get_json(
                f"https://site.api.espn.com/apis/site/v2/sports/{espn_sp}/{espn_lg}/scoreboard?dates={ymd}",
                timeout=12,
            )
        except Exception:
            continue

        matched_ev_id: Optional[str] = None
        for ev in sb.get("events") or []:
            if not bool(((ev.get("status") or {}).get("type") or {}).get("completed")):
                continue
            comps = (ev.get("competitions") or [{}])[0].get("competitors") or []
            names = [str((c.get("team") or {}).get("displayName") or "") for c in comps]
            if any(_team_match(away, n) for n in names) and any(_team_match(home, n) for n in names):
                matched_ev_id = str(ev.get("id") or "")
                break
        if not matched_ev_id:
            continue

        try:
            summary_json = _http_get_json(
                f"https://site.api.espn.com/apis/site/v2/sports/{espn_sp}/{espn_lg}/summary?event={matched_ev_id}",
                timeout=12,
            )
        except Exception:
            continue

        player_map = extract_espn_player_stats(summary_json)
        for _, _, _, _, player, market, line, avg_fair, max_price in f_rows:
            pstats = player_map.get(str(player).strip().lower())
            if not pstats:
                continue
            stat_keys = _MARKET_TO_ESPN_STAT.get(str(market).strip().lower(), ())
            actual: Optional[float] = None
            matched_stat = str(market).strip().lower()
            for sk in stat_keys:
                if sk in pstats:
                    actual = float(pstats[sk])
                    matched_stat = sk
                    break
            if actual is None:
                continue
            over_won = int(actual > float(line))
            conn.execute(
                "INSERT OR REPLACE INTO pin_settled VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    sport.upper(),
                    g_date,
                    f"{away}@{home}",
                    player,
                    matched_stat,
                    float(line),
                    actual,
                    over_won,
                    float(avg_fair),
                    int(max_price),
                    ts_now,
                ),
            )
            graded += 1
        conn.commit()
    return {"checked_levels": len(todo), "graded_new": graded}


def seed_deterministic_selftest_rows(conn: sqlite3.Connection, n_rows: int = 120) -> int:
    """Insert deterministic chronological SQLite prop rows for --offline-selftest verification."""
    rng = np.random.default_rng(20261128)
    base_ts = 1764000000
    inserted = 0
    for idx in range(n_rows):
        day_offset = idx // 8
        day_str = f"2026-11-{(10 + day_offset):02d}"
        ts_val = base_ts + idx * 900
        fair_over = float(np.clip(0.32 + 0.36 * rng.random(), 0.25, 0.75))
        # Realistic slight over-optimism at tails (slope ~ 0.88, unbiased median)
        z = float(logit(fair_over))
        true_p = float(sigmoid(0.88 * z))
        over_won = int(rng.random() < true_p)
        price_over = -115 if fair_over > 0.52 else (-110 if fair_over > 0.48 else 110)
        sport = ("nhl", "nba", "nfl")[idx % 3]
        player = f"TestPlayer_{idx % 24:02d}"
        game = f"Away{idx % 6}@Home{idx % 6}"
        conn.execute(
            "INSERT OR REPLACE INTO pin_props_snap VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ts_val, sport, day_str, f"Away{idx % 6}", f"Home{idx % 6}", player, "Total Points", 0, 1.5, "over", price_over, fair_over, 500.0),
        )
        conn.execute(
            "INSERT OR REPLACE INTO pin_settled VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (sport.upper(), day_str, game, player, "points", 1.5, float(over_won * 2.0), over_won, fair_over, price_over, ts_val + 7200),
        )
        inserted += 1
    conn.commit()
    return inserted


def evaluate_track1_prop_calibration(
    conn: sqlite3.Connection,
    *,
    clv_sample_count: int = 0,
) -> Dict[str, Any]:
    """Run Track 1 chronological time-holdout evaluation on settled SQLite prop records."""
    rows = conn.execute(
        "SELECT sport, game_date, game, player, stat, line, actual, over_won, fair, price, settled_ts "
        "FROM pin_settled ORDER BY game_date ASC, settled_ts ASC, player ASC"
    ).fetchall()

    if len(rows) < 20:
        return {
            "status": "INSUFFICIENT_SETTLED_DATA",
            "settled_n": len(rows),
            "effective_b": 0.0,
            "promotion_status": "QUARANTINED_SHADOW_BELOW_1000",
            "polymarket_excluded": True,
        }

    records = [
        {
            "sport": r[0],
            "game_date": r[1],
            "game": r[2],
            "player": r[3],
            "stat": r[4],
            "line": r[5],
            "actual": r[6],
            "over_won": int(r[7]),
            "fair": float(r[8]),
            "price": int(r[9]),
            "ts": int(r[10]),
        }
        for r in rows
    ]
    for rec in records:
        _assert_not_polymarket(rec["sport"])

    train_rows, test_rows = time_holdout_split(records, train_fraction=0.7)
    train_fairs = [r["fair"] for r in train_rows]
    train_y = [r["over_won"] for r in train_rows]
    train_dates = [r["game_date"] for r in train_rows]

    cal = SportsbookTwoWayPropCalibrator(a=0.884, b=0.0, settled_boxscore_n=len(train_rows))
    fit_summary = cal.fit_from_settled_boxscores(train_fairs, train_y, train_dates)

    test_fairs = [r["fair"] for r in test_rows]
    test_y = [r["over_won"] for r in test_rows]
    two_way_pairs = [cal.calibrate_two_way(p_over_fair=f) for f in test_fairs]
    cal_probs = [p["p_over"] for p in two_way_pairs]
    two_way_sum_err = max(abs((p["p_over"] + p["p_under"]) - 1.0) for p in two_way_pairs)

    murphy_before = murphy_brier_decomposition(test_fairs, test_y)
    murphy_after = murphy_brier_decomposition(cal_probs, test_y)
    slice_ece = compute_selected_slice_ece(cal_probs, test_y, test_fairs, min_edge=0.0)

    sample_kelly = size_after_calibration(
        p_cal=cal_probs[0],
        american_price=test_rows[0]["price"],
        clv_sample_count=clv_sample_count,
        limit_usd=500.0,
        kappa=DEFAULT_KELLY_KAPPA,
    )

    promotion_status = (
        "READY_FOR_PROMOTION_REVIEW"
        if len(rows) >= MIN_SETTLED_FOR_INTERCEPT
        else "QUARANTINED_SHADOW_BELOW_1000"
    )
    return {
        "status": "OK",
        "settled_n": len(rows),
        "train_n": len(train_rows),
        "test_n": len(test_rows),
        "a_sb": fit_summary["a_sb"],
        "effective_b": cal.effective_b,
        "mode": cal.mode,
        "promotion_status": promotion_status,
        "two_way_max_sum_error": two_way_sum_err,
        "murphy_before": murphy_before,
        "murphy_after": murphy_after,
        "selected_slice": slice_ece,
        "sample_kelly_zero_clv": size_after_calibration(
            p_cal=0.58,
            american_price=-110,
            clv_sample_count=12,
            limit_usd=250.0,
            kappa=DEFAULT_KELLY_KAPPA,
        ),
        "sample_kelly": sample_kelly,
        "polymarket_excluded": True,
    }


def run_track2_multisport_sweep(seed: int = 20261128) -> Dict[str, Any]:
    """Run Track 2 deterministic multi-sport walk-forward sweeps across score_dist_v2, fusion, and props."""
    rng = np.random.default_rng(seed)
    teams = ["BUF", "KC", "BAL", "DET", "PHI", "SF", "DAL", "MIN"]
    games: List[GameResult] = []
    for idx in range(96):
        h = teams[idx % len(teams)]
        a = teams[(idx + 3) % len(teams)]
        if h == a:
            a = teams[(idx + 5) % len(teams)]
        day = f"2026-{9 + (idx // 30):02d}-{1 + (idx % 28):02d}"
        h_pts = float(max(0, round(22.0 + rng.normal(0.0, 7.5))))
        a_pts = float(max(0, round(20.0 + rng.normal(0.0, 7.5))))
        games.append(GameResult(f"nfl_{idx}", day, "NFL", h, a, h_pts, a_pts))

    ratings = fit_weighted_glm_ratings(games[:-16], as_of_date="2026-12-10", half_life_days=45.0, ridge_lambda=5.0)
    lh, la, _ = ratings.expected_rates("BUF", "KC")
    nhl_res = nhl_regulation_ot_eng_matrix(lam_home=2.95, lam_away=2.55)
    nfl_res = football_key_number_dist(mu_margin=2.5, mu_total=45.5, home_spread=-3.0, total_line=45.5, sport="NFL")
    nba_res = nba_pace_ot_dist(mu_margin=4.0, mu_total=224.5, home_spread=-3.5, total_line=224.5)
    mlb_res = mlb_nb2_dist(lam_home=4.4, lam_away=4.1, total_line=8.5)

    # Walk-forward fusion + injury shock + OOF score-dist calibration
    n_wf = 180
    start_day = date(2026, 9, 1)
    wf_dates = [(start_day + timedelta(days=i // 3)).isoformat() for i in range(n_wf)]
    wf_ts = [datetime.fromisoformat(d).replace(tzinfo=timezone.utc) for d in wf_dates]
    mkt_probs = np.clip(0.30 + 0.40 * rng.random(n_wf), 0.15, 0.85)
    dist_raw = np.clip(mkt_probs + rng.normal(0.0, 0.06, n_wf), 0.12, 0.88)
    y_wf = (rng.random(n_wf) < mkt_probs).astype(np.float64)
    confirmed = np.ones(n_wf, dtype=bool)
    confirmed[10] = False

    oof_cal = calibrate_score_dist_oof(dist_raw, y_wf, wf_ts, purge_days=7.0, embargo_days=7.0)
    fusion_records = [
        {
            "date_iso": wf_dates[i],
            "p_market_shin": float(mkt_probs[i]),
            "p_dist_cal": float(oof_cal["calibrated_probs"][i]),
            "outcome": int(y_wf[i]),
            "starter_confirmed": bool(confirmed[i]),
        }
        for i in range(n_wf)
    ]
    wf_fusion = fit_nested_walkforward_fusion(
        fusion_records,
        sport="NHL",
        purge_days=7.0,
        max_weight=0.45,
    )
    promo_gate = evaluate_fusion_promotion_gate(
        market_probs=wf_fusion["oof_market_probs"],
        fused_probs=wf_fusion["oof_fused_probs"],
        outcomes=wf_fusion["oof_outcomes"],
        dates=wf_fusion["oof_dates"],
        sport="NHL",
    )
    shock_guard = offset_logit_fuse(
        p_market_shin=0.52,
        p_dist_cal=0.72,
        weight=0.35,
        starter_confirmed=False,
    )
    kalshi_cal = KalshiBinaryCalibrator()
    sb_cal = SportsbookTwoWayPropCalibrator()
    routing_nhl = get_league_prop_routing_profile("NHL")
    conformal_gate = barber_conformal_abstention_gate(
        p_calibrated=0.59,
        q_devig=0.5128,
        calibration_residuals=np.abs(oof_cal["calibrated_probs"] - y_wf)[:40],
    )
    placebo_clv = verify_shuffled_time_placebo_clv(
        signal_scores=oof_cal["calibrated_probs"] - mkt_probs,
        closing_line_deltas=oof_cal["calibrated_probs"] - mkt_probs,
        n_permutations=100,
        seed=seed,
    )

    return {
        "glm_rated_teams": len(ratings.attack),
        "glm_sample_rates": {"lam_home": round(lh, 4), "lam_away": round(la, 4)},
        "nhl_p_home_ml": round(nhl_res["p_home_ml"], 4),
        "nfl_p_home_cover_minus_3": round(nfl_res["p_home_cover"], 4),
        "nba_p_home_ml": round(nba_res["p_home_ml"], 4),
        "mlb_p_home_ml": round(mlb_res["p_home_ml"], 4),
        "oof_score_dist_murphy_after": oof_cal["murphy_after"],
        "fusion_final_weight": round(float(wf_fusion["final_weight"]), 4),
        "fusion_promotion_eligible": bool(promo_gate["promotion_eligible"]),
        "fusion_blocking_reasons": promo_gate["blocking_reasons"],
        "injury_shock_w_eff": shock_guard["w_eff"],
        "kalshi_p": round(kalshi_cal.calibrate(0.62, market_family="KALSHI_BINARY"), 4),
        "sportsbook_two_way": sb_cal.calibrate_two_way(0.62),
        "nhl_routing_softest": routing_nhl["softest_books"],
        "conformal_gate_passed": conformal_gate.gate_passed,
        "placebo_abs_mean_clv": round(abs(placebo_clv.mean_placebo_clv), 6),
        "placebo_passed": bool(placebo_clv.passed),
    }


def _sanitize_ascii_md(text: str) -> str:
    return text.replace("\u2014", "-").replace("\u2013", "-")


def write_cycle_outputs(
    cycle_report: Mapping[str, Any],
    *,
    log_md_path: Path,
    feed_jsonl_path: Path,
) -> None:
    """Write human-readable Markdown cycle log (0 em/en-dashes) and append trainer JSONL feed."""
    t1 = cycle_report["track1"]
    t2 = cycle_report["track2"]
    cap = cycle_report["capture"]
    md_lines = [
        "# GSE Overnight Calibration Lab Log (R&D Only)",
        "",
        f"- **Updated UTC:** `{cycle_report['generated_at']}`",
        f"- **Mode:** `{cycle_report['mode']}`",
        f"- **CALIBRATION_ADJUSTMENTS_ENABLED:** `{cycle_report['calibration_adjustments_enabled']}` (live picks untouched)",
        f"- **Polymarket Compliance Hold:** excluded (`{t1.get('polymarket_excluded', True)}`)",
        "",
        "## Track 1: Pinnacle Props -> SQLite -> ESPN Box-Score Chronological Calibration",
        f"- Capture Status: `{cap['capture_status']}` (`captured_rows={cap['captured_rows']}`)",
        f"- Settled Rows: `{t1.get('settled_n', 0)}` (train=`{t1.get('train_n', 0)}`, test=`{t1.get('test_n', 0)}`)",
        f"- Calibrator Mode: `{t1.get('mode', 'QUARANTINED')}` (`effective_b={t1.get('effective_b', 0.0)}`, `a_sb={t1.get('a_sb', 0.884)}`)",
        f"- Promotion Status: `{t1.get('promotion_status', 'QUARANTINED_SHADOW_BELOW_1000')}`",
        f"- Zero-CLV Kelly Deflator Guard (`n_clv=12 < 50`): `capped_usd={t1.get('sample_kelly_zero_clv', {}).get('capped_usd', 0.0):.2f}`",
        "",
        "## Track 2: Multi-Sport Walk-Forward & Fusion Sweep",
        f"- ScoreDist v2 GLM teams rated: `{t2['glm_rated_teams']}` (NHL ML=`{t2['nhl_p_home_ml']}`, NFL cover=`{t2['nfl_p_home_cover_minus_3']}`, NBA ML=`{t2['nba_p_home_ml']}`, MLB ML=`{t2['mlb_p_home_ml']}`)",
        f"- Fusion weight (`<= 0.45`): `{t2['fusion_final_weight']}` | Injury Shock `w_eff`: `{t2['injury_shock_w_eff']}`",
        f"- Promotion Eligible (honest OOS gate): `{t2['fusion_promotion_eligible']}`",
        f"- Shuffled-Time Placebo CLV check passed (`<= 0.005`): `{t2['placebo_passed']}` (`{t2['placebo_abs_mean_clv']}`)",
        "",
    ]
    log_md_path.parent.mkdir(parents=True, exist_ok=True)
    log_md_path.write_text(_sanitize_ascii_md("\n".join(md_lines)), encoding="utf-8", newline="\n")

    feed_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    feed_row = {
        "schema_version": 1,
        "source": "gse_overnight_calibration_lab",
        "ts_utc": cycle_report["generated_at"],
        "rd_only": True,
        "polymarket_excluded": True,
        "track1": {
            "settled_n": t1.get("settled_n", 0),
            "effective_b": t1.get("effective_b", 0.0),
            "promotion_status": t1.get("promotion_status", "QUARANTINED_SHADOW_BELOW_1000"),
            "murphy_after_brier": (t1.get("murphy_after") or {}).get("raw_brier"),
            "selected_slice_signed_gap": (t1.get("selected_slice") or {}).get("selected_slice_signed_gap"),
        },
        "track2": {
            "fusion_final_weight": t2["fusion_final_weight"],
            "fusion_promotion_eligible": t2["fusion_promotion_eligible"],
            "injury_shock_w_eff": t2["injury_shock_w_eff"],
            "placebo_passed": t2["placebo_passed"],
        },
    }
    with feed_jsonl_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(feed_row, ensure_ascii=True, separators=(",", ":")) + "\n")


def run_cycle(
    *,
    offline_selftest: bool = False,
    db_path: Path = DEFAULT_DB_PATH,
    log_md_path: Path = DEFAULT_LOG_MD,
    feed_jsonl_path: Path = DEFAULT_FEED_JSONL,
    clv_sample_count: int = 0,
) -> Dict[str, Any]:
    """Execute one complete Track 1 + Track 2 calibration cycle and write durable outputs."""
    conn = init_overnight_db(db_path)
    try:
        if offline_selftest:
            seeded = seed_deterministic_selftest_rows(conn, n_rows=120)
            capture_info = {"capture_status": "offline_selftest_seeded", "captured_rows": seeded}
            espn_probe = {"mode": "offline_selftest"}
        else:
            capture_info = capture_pinnacle_live_props(conn, sports=("nhl", "nba", "nfl"))
            espn_probe = probe_espn_public_scoreboards(sports=("nhl", "nba", "nfl"))
            espn_settle = settle_pending_props_from_espn(conn)
            capture_info["espn_settlement"] = espn_settle

        track1 = evaluate_track1_prop_calibration(conn, clv_sample_count=clv_sample_count)
        track2 = run_track2_multisport_sweep()
    finally:
        conn.close()

    report = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "offline_selftest" if offline_selftest else "live_cycle",
        "calibration_adjustments_enabled": os.environ.get("CALIBRATION_ADJUSTMENTS_ENABLED", "false"),
        "capture": capture_info,
        "espn_probe": espn_probe,
        "track1": track1,
        "track2": track2,
    }
    write_cycle_outputs(report, log_md_path=log_md_path, feed_jsonl_path=feed_jsonl_path)
    return report


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="GSE Windows-native Overnight Calibration Lab (R&D only).")
    parser.add_argument("--offline-selftest", action="store_true", help="Run deterministic offline self-test cycle.")
    parser.add_argument("--once", action="store_true", help="Execute a single cycle and exit.")
    parser.add_argument("--hours", type=float, default=8.0, help="Total daemon duration in hours (default: 8.0).")
    parser.add_argument("--cycle-min", type=float, default=25.0, help="Minutes between cycles (default: 25.0).")
    parser.add_argument("--db-path", default=str(DEFAULT_DB_PATH), help="SQLite snapshot/settlement DB path.")
    parser.add_argument("--log-md", default=str(DEFAULT_LOG_MD), help="Markdown cycle log output path.")
    parser.add_argument("--feed-jsonl", default=str(DEFAULT_FEED_JSONL), help="Trainer JSONL output path.")
    args = parser.parse_args(argv)

    db_path = Path(args.db_path)
    log_md = Path(args.log_md)
    feed_jsonl = Path(args.feed_jsonl)

    if args.offline_selftest or args.once:
        res = run_cycle(
            offline_selftest=bool(args.offline_selftest),
            db_path=db_path,
            log_md_path=log_md,
            feed_jsonl_path=feed_jsonl,
        )
        print(json.dumps(res, indent=2, default=str))
        return 0

    stop_at = time.time() + max(0.05, float(args.hours)) * 3600.0
    cycle_sec = max(10.0, float(args.cycle_min) * 60.0)
    cycle_idx = 0
    while True:
        cycle_idx += 1
        res = run_cycle(
            offline_selftest=False,
            db_path=db_path,
            log_md_path=log_md,
            feed_jsonl_path=feed_jsonl,
        )
        print(
            f"[{res['generated_at']}] cycle={cycle_idx} capture={res['capture']['capture_status']} "
            f"track1_n={res['track1'].get('settled_n', 0)} promo_eligible={res['track2']['fusion_promotion_eligible']}",
            flush=True,
        )
        if time.time() + cycle_sec > stop_at:
            break
        time.sleep(cycle_sec)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
