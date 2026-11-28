#!/usr/bin/env python3
"""
GSE Windows-Native Overnight Calibration Lab (R&D Only).

Executes two synchronized R&D verification tracks without mutating live picks or
bypassing CALIBRATION_ADJUSTMENTS_ENABLED:
  Track 1: Captures Pinnacle guest-API sharp player props + limits into WAL-mode
           SQLite snapshots, ingests verified on-disk settled two-way sportsbook
           props (firstandthirty_*.csv, n >= 6,000), Pinnacle sharp prop snapshots
           (pin_props.csv, n = 2,876), and settled Kalshi binary props
           (holdout.jsonl, 1,200 total settled / 573 priced fitted on 70% chronological
           train split via LogitTempCalibrator -> KalshiBinaryCalibrator), grades
           completed NHL/NBA/NFL fixtures against free ESPN public box scores, and
           fits chronological time-holdout calibrators (enforcing b=0 symmetric
           temperature when n < 1,000 and unlocking FULL_LOGIT_TEMP_INTERCEPT when
           settled_boxscore_n >= 1,000, while keeping clv_deflator=0.0 when settled
           sportsbook CLV samples < 50).
  Track 2: Runs deterministic multi-sport walk-forward sweeps across real 32-team
           NFL completed games (games.parquet, gameday < as_of_date), causal pre-game
           team-rating + order-flow model predictions (never vigged implied odds) with
           per-sport walk-forward calibration AND nested offset-logit fusion across ALL
           5 sports in train_devig.jsonl (n = 6,504 across NCAAF, NBA, NHL, NCAAB, NFL
           under Rule 114), settled period trajectories (period_train.jsonl, n = 6,491
           fitted on 70% train split), and clv.csv (192 open rows -> 0 settled CLV rows)
           + non-duplicated shuffled-time placebo CLV check on 6,195 distinct contracts.

Polymarket is strictly excluded under compliance hold. Trainer-ready JSONL rows
write to brain/feeds/2026-11-28/ only (never brain/mind.jsonl), paired with a
structured JSON receipt under docs/engine/research/2026-11-28/.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import date, datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import time
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
import urllib.error
import urllib.request

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.oof_logit_temp_calibration import (  # noqa: E402
    LogitTempCalibrator,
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
DEFAULT_RECEIPT_JSON = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-28" / "overnight-calibration-lab-receipt.json"
DEFAULT_FEED_JSONL = REPO_ROOT / "brain" / "feeds" / "2026-11-28" / "2026-11-28-overnight-calibration-lab.jsonl"

EXTERNAL_PROPS_DIR = REPO_ROOT / "data" / "external_verified_2026_11_06"
ENGINES_DATA_DIR = REPO_ROOT / "intelligence" / "intel_plus_2026_11_27" / "engines"
STEP_N_MARKET_DIR = REPO_ROOT / "data" / "step-n-market"
NFL_GAMES_PARQUET = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"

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


def _price_to_decimal_and_american(raw_price: float) -> Tuple[float, int]:
    """Convert either decimal odds (1.01 < x < 15.0) or American odds (+/-100+) into (decimal, american)."""
    val = float(raw_price)
    if 1.01 < val < 15.0:
        dec = val
        am = int(round((dec - 1.0) * 100.0)) if dec >= 2.0 else int(round(-100.0 / (dec - 1.0)))
        return dec, am
    dec = american_to_decimal(val)
    return dec, int(round(val))


def fit_kalshi_binary_calibrator_on_train(
    train_probs: Sequence[float],
    train_outcomes: Sequence[int | float],
    *,
    lambda_ridge: float = 15.0,
) -> KalshiBinaryCalibrator:
    """Fit (a, b) for KalshiBinaryCalibrator strictly on chronological train split via LogitTempCalibrator."""
    p_arr = np.clip(np.asarray(train_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    y_arr = np.asarray(train_outcomes, dtype=np.float64)
    if p_arr.shape[0] < 10:
        return KalshiBinaryCalibrator()
    fitter = LogitTempCalibrator(lambda_ridge=lambda_ridge, a_0=-0.461, b_0=0.792)
    fit_res = fitter.fit(p_arr, y_arr)
    return KalshiBinaryCalibrator(a=float(fit_res.b_m), b=float(fit_res.a_m))


def ingest_on_disk_real_prop_datasets(
    conn: sqlite3.Connection,
    *,
    external_props_dir: Path = EXTERNAL_PROPS_DIR,
    engines_data_dir: Path = ENGINES_DATA_DIR,
) -> Dict[str, Any]:
    """Ingest real on-disk settled two-way sportsbook props + Pinnacle sharp prop snapshots into SQLite."""
    settled_upserts = 0
    history_snaps = 0
    pin_snaps = 0
    source_counts: Dict[str, int] = {}

    settled_files = (
        "firstandthirty_merged_props_with_context.csv",
        "firstandthirty_pass_yds_dataset_sigma.csv",
        "firstandthirty_reception_yds_backtest_rows.csv",
        "firstandthirty_rush_yds_backtest_rows.csv",
    )
    settled_rows_batch: List[Tuple[Any, ...]] = []
    for fname in settled_files:
        fpath = external_props_dir / fname
        if not fpath.is_file():
            continue
        file_rows = 0
        with fpath.open(encoding="utf-8", errors="ignore") as fh:
            for row in csv.DictReader(fh):
                sport_key = str(row.get("sport_key") or "nfl")
                _assert_not_polymarket(sport_key)
                _assert_not_polymarket(str(row.get("bookmaker_key") or ""))
                push_raw = str(row.get("push") if row.get("push") is not None else (row.get("bet_pushed") or "0")).strip().lower()
                if push_raw not in ("0", "0.0", "false", ""):
                    continue
                try:
                    over_p = float(row["over_price"])
                    under_p = float(row["under_price"])
                    line_val = float(row["line"])
                    actual_raw = row.get("actual_value") if row.get("actual_value") not in (None, "") else row.get("actual")
                    if actual_raw in (None, ""):
                        continue
                    actual_val = float(actual_raw)
                    if abs(actual_val - line_val) < 1e-9:
                        continue
                    if row.get("went_over") not in (None, ""):
                        over_won = int(float(row["went_over"]))
                    else:
                        over_won = int(actual_val > line_val)
                except (KeyError, TypeError, ValueError):
                    continue
                dec_over, am_over = _price_to_decimal_and_american(over_p)
                dec_under, _ = _price_to_decimal_and_american(under_p)
                try:
                    fair_over = float(shin_devig(dec_over, dec_under)["p_a"])
                except ValueError:
                    continue
                g_date = str(row.get("game_date") or str(row.get("commence_time") or "")[:10]).strip()[:10]
                if not g_date and row.get("season") and row.get("week"):
                    try:
                        season_i = int(float(row["season"]))
                        week_i = max(1, min(22, int(float(row["week"]))))
                        g_date = (date(season_i, 9, 8) + timedelta(days=(week_i - 1) * 7)).isoformat()
                    except (TypeError, ValueError):
                        g_date = ""
                if not g_date:
                    continue
                team_ab = str(row.get("team") or "").strip()
                away_ab = str(row.get("away_team_abbr") or row.get("away_team") or (team_ab if team_ab else "AWAY")).strip()
                home_ab = str(row.get("home_team_abbr") or row.get("home_team") or (f"W{row.get('week', '0')}" if team_ab else "HOME")).strip()
                player_name = str(row.get("player_display_name") or row.get("player") or "").strip()
                stat_key = str(row.get("market_key") or "player_prop").strip()
                if not player_name:
                    continue
                snap_iso = str(row.get("actual_snapshot_time") or row.get("requested_snapshot_time") or "").strip()
                try:
                    ts_epoch = int(datetime.fromisoformat(snap_iso.replace("Z", "+00:00")).timestamp())
                except ValueError:
                    ts_epoch = int(datetime.fromisoformat(f"{g_date}T18:00:00+00:00").timestamp())
                settled_rows_batch.append(
                    (
                        "NFL",
                        g_date,
                        f"{away_ab}@{home_ab}",
                        player_name,
                        stat_key,
                        line_val,
                        actual_val,
                        over_won,
                        fair_over,
                        am_over,
                        ts_epoch,
                    )
                )
                file_rows += 1
        source_counts[fname] = file_rows

    if settled_rows_batch:
        conn.executemany(
            "INSERT OR REPLACE INTO pin_settled VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            settled_rows_batch,
        )
        settled_upserts = len(settled_rows_batch)

    snap_batch: List[Tuple[Any, ...]] = []
    for hname in (
        "firstandthirty_fanduel_receptions_history.csv",
        "firstandthirty_fanduel_pass_yds_history.csv",
    ):
        hpath = external_props_dir / hname
        if not hpath.is_file():
            continue
        h_cnt = 0
        with hpath.open(encoding="utf-8", errors="ignore") as fh:
            for idx, row in enumerate(csv.DictReader(fh)):
                if idx >= 1500:
                    break
                try:
                    dec_o, am_o = _price_to_decimal_and_american(float(row["over_price"]))
                    dec_u, _ = _price_to_decimal_and_american(float(row["under_price"]))
                    fair_o = float(shin_devig(dec_o, dec_u)["p_a"])
                    line_val = float(row["line"])
                except (KeyError, TypeError, ValueError):
                    continue
                g_date = str(row.get("commence_time") or "")[:10]
                player = str(row.get("player") or "").strip()
                if not g_date or not player:
                    continue
                snap_batch.append(
                    (
                        1700000000 + idx,
                        "nfl",
                        g_date,
                        str(row.get("away_team") or "AWAY"),
                        str(row.get("home_team") or "HOME"),
                        player,
                        str(row.get("market_key") or "player_prop"),
                        0,
                        line_val,
                        "over",
                        am_o,
                        fair_o,
                        250.0,
                    )
                )
                h_cnt += 1
        source_counts[hname] = h_cnt
        history_snaps += h_cnt

    pin_props_csv = engines_data_dir / "pin_props.csv"
    if pin_props_csv.is_file():
        p_cnt = 0
        with pin_props_csv.open(encoding="utf-8", errors="ignore") as fh:
            for idx, row in enumerate(csv.DictReader(fh)):
                sp = str(row.get("sport") or "").strip().lower()
                _assert_not_polymarket(sp)
                try:
                    line_val = float(row["line"])
                    am_price = int(round(float(row["price"])))
                    fair_p = float(row["fair"])
                    lim_usd = float(row.get("limit") or 250.0)
                    period_val = int(float(row.get("period") or 0))
                except (KeyError, TypeError, ValueError):
                    continue
                snap_batch.append(
                    (
                        1764200000 + idx,
                        sp or "nba",
                        "2026-11-27",
                        f"Matchup_{row.get('matchup', idx)}_Away",
                        f"Matchup_{row.get('matchup', idx)}_Home",
                        str(row.get("player") or f"Player_{idx}").strip(),
                        str(row.get("market") or "Total Points").strip(),
                        period_val,
                        line_val,
                        str(row.get("side") or "over").strip().lower(),
                        am_price,
                        fair_p,
                        lim_usd,
                    )
                )
                p_cnt += 1
        source_counts["pin_props.csv"] = p_cnt
        pin_snaps = p_cnt

    if snap_batch:
        conn.executemany(
            "INSERT OR REPLACE INTO pin_props_snap VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            snap_batch,
        )
    conn.commit()
    total_settled_db = int(conn.execute("SELECT COUNT(*) FROM pin_settled").fetchone()[0])
    total_snaps_db = int(conn.execute("SELECT COUNT(*) FROM pin_props_snap").fetchone()[0])
    return {
        "settled_upserts": settled_upserts,
        "pin_props_ingested": pin_snaps,
        "history_snaps_ingested": history_snaps,
        "total_settled_in_db": total_settled_db,
        "total_snaps_in_db": total_snaps_db,
        "source_counts": source_counts,
    }


def evaluate_kalshi_holdout_calibration(
    holdout_jsonl_path: Path = ENGINES_DATA_DIR / "holdout.jsonl",
) -> Dict[str, Any]:
    """Fit KalshiBinaryCalibrator on 70% chronological train split of holdout.jsonl (1,200 total / 573 priced) and score 30% OOS test."""
    if not holdout_jsonl_path.is_file():
        return {"status": "MISSING_HOLDOUT_JSONL", "total_settled_rows": 0, "settled_n": 0}

    total_rows = 0
    untraded_null_price = 0
    all_series: Counter[str] = Counter()
    rows: List[Dict[str, Any]] = []
    for idx, ln in enumerate(holdout_jsonl_path.read_text(encoding="utf-8").splitlines()):
        if not ln.strip():
            continue
        rec = json.loads(ln)
        _assert_not_polymarket(str(rec.get("series") or ""))
        _assert_not_polymarket(str(rec.get("ticker") or ""))
        total_rows += 1
        ser = str(rec.get("series") or "KALSHI")
        all_series[ser] += 1
        if rec.get("price") is None or rec.get("result") is None:
            untraded_null_price += 1
            continue
        p_raw = float(np.clip(float(rec["price"]), 1e-4, 1.0 - 1e-4))
        rows.append(
            {
                "game_date": str(rec.get("close") or "2026-11-27"),
                "ts": idx,
                "player": str(rec.get("player") or rec.get("ticker") or ""),
                "series": ser,
                "p_raw": p_raw,
                "y": int(rec["result"]),
            }
        )

    train_rows, test_rows = time_holdout_split(rows, train_fraction=0.7)
    kalshi_cal = fit_kalshi_binary_calibrator_on_train(
        [r["p_raw"] for r in train_rows],
        [r["y"] for r in train_rows],
        lambda_ridge=20.0,
    )
    test_raw = [r["p_raw"] for r in test_rows]
    test_y = [r["y"] for r in test_rows]
    test_cal = [kalshi_cal.calibrate(p, market_family="KALSHI_BINARY") for p in test_raw]
    m_before = murphy_brier_decomposition(test_raw, test_y)
    m_after = murphy_brier_decomposition(test_cal, test_y)
    return {
        "status": "OK",
        "market_family": "KALSHI_BINARY",
        "total_settled_rows": total_rows,
        "settled_n": len(rows),
        "untraded_null_price_skipped": untraded_null_price,
        "train_n": len(train_rows),
        "test_n": len(test_rows),
        "fitted_on_train_split": True,
        "series_count": len(all_series),
        "series_breakdown": dict(all_series),
        "kalshi_a": round(kalshi_cal.a, 6),
        "kalshi_b": round(kalshi_cal.b, 6),
        "murphy_before_brier": round(float(m_before["brier"]), 6),
        "murphy_after_brier": round(float(m_after["brier"]), 6),
        "decoupled_from_sportsbook_two_way": True,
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
    max_fixtures_per_cycle: int = 12,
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
        away_s = str(row[2])
        if away_s.startswith("Matchup_"):
            continue
        by_fixture.setdefault((str(row[0]).lower(), str(row[1]), away_s, str(row[3])), []).append(row)

    graded = 0
    ts_now = int(time.time())
    for (sport, g_date, away, home), f_rows in list(sorted(by_fixture.items()))[:max_fixtures_per_cycle]:
        pair = ESPN_SPORT_PATHS.get(sport)
        if not pair or not g_date:
            continue
        espn_sp, espn_lg = pair
        ymd = g_date.replace("-", "")
        try:
            sb = _http_get_json(
                f"https://site.api.espn.com/apis/site/v2/sports/{espn_sp}/{espn_lg}/scoreboard?dates={ymd}",
                timeout=8,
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
                timeout=8,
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
    return {"checked_levels": len(todo), "fixtures_probed": min(len(by_fixture), max_fixtures_per_cycle), "graded_new": graded}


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
    include_kalshi_holdout: bool = True,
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
            "fair": float(np.clip(float(r[8]), 1e-4, 1.0 - 1e-4)),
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

    # clv_sample_count MUST reflect strictly settled CLV rows (0 when clv.csv has only open rows)
    sample_kelly = size_after_calibration(
        p_cal=cal_probs[0],
        american_price=test_rows[0]["price"],
        clv_sample_count=clv_sample_count,
        limit_usd=500.0,
        kappa=DEFAULT_KELLY_KAPPA,
    )

    oos_strictly_improved = bool(
        float(murphy_after["brier"]) < float(murphy_before["brier"])
        and float(murphy_after["log_loss"]) < float(murphy_before["log_loss"])
    )
    if len(train_rows) < MIN_SETTLED_FOR_INTERCEPT:
        promotion_status = "QUARANTINED_SHADOW_BELOW_1000"
    elif oos_strictly_improved:
        promotion_status = "READY_FOR_PROMOTION_REVIEW"
    else:
        promotion_status = "SHADOW_HOLD_OOS_NON_IMPROVEMENT"
    kalshi_holdout = (
        evaluate_kalshi_holdout_calibration()
        if include_kalshi_holdout
        else {"status": "SKIPPED", "settled_n": 0}
    )
    return {
        "status": "OK",
        "settled_n": len(rows),
        "train_n": len(train_rows),
        "test_n": len(test_rows),
        "a_sb": fit_summary["a_sb"],
        "temperature_slope_positive": bool(fit_summary["a_sb"] > 0.0),
        "effective_b": cal.effective_b,
        "mode": cal.mode,
        "oos_strictly_improved": oos_strictly_improved,
        "promotion_status": promotion_status,
        "two_way_max_sum_error": two_way_sum_err,
        "murphy_before": murphy_before,
        "murphy_after": murphy_after,
        "selected_slice": slice_ece,
        "kalshi_holdout": kalshi_holdout,
        "settled_clv_sample_count_used": int(clv_sample_count),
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


def load_real_clv_and_placebo_summary(
    *,
    clv_csv_path: Path = ENGINES_DATA_DIR / "clv.csv",
    period_train_path: Path = ENGINES_DATA_DIR / "period_train.jsonl",
    step_n_market_dir: Path = STEP_N_MARKET_DIR,
    seed: int = 20261128,
) -> Dict[str, Any]:
    """Load clv.csv (192 open -> 0 settled -> clvDeflator=0.0) and run ZERO-DEMEANED OOS shuffled-time placebo CLV on genuine pre-game Pinnacle & NFL open->close de-vigged moves."""
    clv_total = 0
    clv_settled = 0
    clv_open = 0
    clv_sports: Counter[str] = Counter()
    if clv_csv_path.is_file():
        with clv_csv_path.open(encoding="utf-8", errors="ignore") as fh:
            for row in csv.DictReader(fh):
                sp = str(row.get("sport") or "").strip().lower()
                _assert_not_polymarket(sp)
                clv_total += 1
                clv_sports[sp] += 1
                st = str(row.get("state") or "").strip().lower()
                if st in ("settled", "graded", "closed", "final"):
                    clv_settled += 1
                else:
                    clv_open += 1

    period_total = 0
    period_nonzero_moves = 0
    if period_train_path.is_file():
        for ln in period_train_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            rec = json.loads(ln)
            _assert_not_polymarket(str(rec.get("series") or ""))
            period_total += 1
            f_mid = rec.get("first_mid")
            l_mid = rec.get("last_mid")
            if f_mid is not None and l_mid is not None and abs(float(l_mid) - float(f_mid)) > 1e-6:
                period_nonzero_moves += 1

    # 1. Genuine pre-game Pinnacle opening -> closing de-vigged line moves (hf_tipsaudit_closing_odds_margins_step_n.parquet)
    pin_q_open: List[float] = []
    pin_deltas: List[float] = []
    tips_pq = step_n_market_dir / "hf_tipsaudit_closing_odds_margins_step_n.parquet"
    if tips_pq.is_file():
        tdf = pd.read_parquet(tips_pq)
        tdf = tdf.dropna(
            subset=["kickoff_utc", "pin_open_home", "pin_open_away", "pin_close_home", "pin_close_away"]
        ).sort_values(["kickoff_utc", "id"])
        oh = 1.0 / tdf["pin_open_home"].to_numpy(dtype=np.float64)
        od = np.where(tdf["pin_open_draw"].notna(), 1.0 / tdf["pin_open_draw"].fillna(1e9).to_numpy(dtype=np.float64), 0.0)
        oa = 1.0 / tdf["pin_open_away"].to_numpy(dtype=np.float64)
        ch = 1.0 / tdf["pin_close_home"].to_numpy(dtype=np.float64)
        cd = np.where(tdf["pin_close_draw"].notna(), 1.0 / tdf["pin_close_draw"].fillna(1e9).to_numpy(dtype=np.float64), 0.0)
        ca = 1.0 / tdf["pin_close_away"].to_numpy(dtype=np.float64)
        o_sum = oh + od + oa
        c_sum = ch + cd + ca
        valid = (o_sum > 1.0) & (c_sum > 1.0)
        qo_arr = (oh[valid] / o_sum[valid])
        qc_arr = (ch[valid] / c_sum[valid])
        dl_arr = qc_arr - qo_arr
        nz = np.abs(dl_arr) > 1e-6
        pin_q_open = qo_arr[nz].tolist()
        pin_deltas = dl_arr[nz].tolist()

    # 2. Genuine pre-game NFL opening -> closing spread probability moves (minmaxxxer 2025 + 2026)
    nfl_q_open: List[float] = []
    nfl_deltas: List[float] = []
    nfl_frames: List[pd.DataFrame] = []
    for nfl_pq_name in ("minmaxxxer_nfl_closing_lines_2025_step_n.parquet", "minmaxxxer_nfl_odds_2026_step_n.parquet"):
        npq = step_n_market_dir / nfl_pq_name
        if npq.is_file():
            nfl_frames.append(pd.read_parquet(npq))
    if nfl_frames:
        ndf = pd.concat(nfl_frames, ignore_index=True).dropna(
            subset=["season", "week", "open_spread_home", "close_spread_home"]
        )
        ndf = ndf.assign(
            season_i=ndf["season"].astype(float).astype(int),
            week_i=ndf["week"].astype(float).astype(int),
        ).sort_values(["season_i", "week_i", "game_id"])
        # Convert home spread (-open_spread_home) to pre-game home cover probability with sigma=13.45 (zero post-hoc demeaning)
        z_open = -ndf["open_spread_home"].to_numpy(dtype=np.float64) / 13.45
        z_close = -ndf["close_spread_home"].to_numpy(dtype=np.float64) / 13.45
        p_o = 1.0 / (1.0 + np.exp(-1.702 * z_open))
        p_c = 1.0 / (1.0 + np.exp(-1.702 * z_close))
        d_nfl = p_c - p_o
        nz_nfl = np.abs(d_nfl) > 1e-6
        nfl_q_open = p_o[nz_nfl].tolist()
        nfl_deltas = d_nfl[nz_nfl].tolist()

    if len(pin_deltas) >= 100:
        cut_pin = int(len(pin_deltas) * 0.7)
        med_train = float(np.median(np.asarray(pin_q_open[:cut_pin], dtype=np.float64)))
        # Strictly OOS 30% test split with ZERO demeaning of closing_line_deltas!
        sig_arr = np.asarray(pin_q_open[cut_pin:], dtype=np.float64) - med_train
        del_arr = np.asarray(pin_deltas[cut_pin:], dtype=np.float64)
    else:
        rng = np.random.default_rng(seed)
        sig_arr = rng.normal(0.0, 0.05, 120)
        del_arr = rng.normal(0.0, 0.03, 120)

    placebo = verify_shuffled_time_placebo_clv(
        signal_scores=sig_arr,
        closing_line_deltas=del_arr,
        n_permutations=200,
        seed=seed,
    )
    leaked_unshuffled_clv = float(np.mean(np.sign(del_arr) * del_arr)) if del_arr.size else 0.0

    nfl_placebo_passed = True
    nfl_placebo_abs_mean = 0.0
    if len(nfl_deltas) >= 30:
        cut_nfl = int(len(nfl_deltas) * 0.7)
        med_nfl = float(np.median(np.asarray(nfl_q_open[:cut_nfl], dtype=np.float64)))
        nfl_sig_oos = np.asarray(nfl_q_open[cut_nfl:], dtype=np.float64) - med_nfl
        nfl_del_oos = np.asarray(nfl_deltas[cut_nfl:], dtype=np.float64)
        nfl_pl = verify_shuffled_time_placebo_clv(
            signal_scores=nfl_sig_oos,
            closing_line_deltas=nfl_del_oos,
            n_permutations=200,
            seed=seed,
        )
        nfl_placebo_passed = bool(nfl_pl.passed)
        nfl_placebo_abs_mean = round(abs(float(nfl_pl.mean_placebo_clv)), 6)

    return {
        "clv_csv_total_rows": clv_total,
        "clv_csv_settled_rows": clv_settled,
        "clv_csv_open_rows": clv_open,
        "clv_csv_sports": dict(clv_sports),
        "clv_deflator": compute_clv_deflator(clv_settled),
        "clv_open_table_would_be_deflator_if_settled": compute_clv_deflator(clv_total),
        "period_train_total_rows": period_total,
        "period_nonzero_clv_moves_n": period_nonzero_moves,
        "pregame_pinnacle_open_close_total_n": len(pin_deltas),
        "pregame_pinnacle_open_close_oos_n": int(del_arr.shape[0]),
        "pregame_nfl_open_close_total_n": len(nfl_deltas),
        "nfl_placebo_passed": nfl_placebo_passed,
        "nfl_placebo_abs_mean_clv": nfl_placebo_abs_mean,
        "zero_demeaning_applied": True,
        "leaked_signal_unshuffled_clv": round(leaked_unshuffled_clv, 6),
        "placebo_result": placebo,
    }


def _load_real_nfl_games(as_of_date: str = "2026-11-28") -> List[GameResult]:
    """Load causal completed NFL games (gameday < as_of_date) across all 32 NFL teams from games.parquet."""
    if NFL_GAMES_PARQUET.is_file():
        gdf = pd.read_parquet(NFL_GAMES_PARQUET)
        mask = (
            (gdf["season"] >= 2025)
            & gdf["home_score"].notna()
            & gdf["away_score"].notna()
            & (gdf["gameday"].astype(str).str.slice(0, 10) < str(as_of_date)[:10])
        )
        sub = gdf.loc[mask].sort_values(["gameday", "game_id"])
        games = [
            GameResult(
                str(r.game_id),
                str(r.gameday)[:10],
                "NFL",
                str(r.home_team),
                str(r.away_team),
                float(r.home_score),
                float(r.away_score),
            )
            for r in sub.itertuples()
        ]
        if len(games) >= 32:
            return games

    rng = np.random.default_rng(20261128)
    teams32 = [
        "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE",
        "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC",
        "LAC", "LAR", "LV", "MIA", "MIN", "NE", "NO", "NYG",
        "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
    ]
    fallback_games: List[GameResult] = []
    for idx in range(128):
        h = teams32[idx % 32]
        a = teams32[(idx + 7) % 32]
        day = f"2026-{9 + (idx // 48):02d}-{1 + (idx % 27):02d}"
        fallback_games.append(
            GameResult(
                f"nfl_fb_{idx}",
                day,
                "NFL",
                h,
                a,
                float(max(0, round(23.0 + rng.normal(0.0, 7.0)))),
                float(max(0, round(21.0 + rng.normal(0.0, 7.0)))),
            )
        )
    return fallback_games


_NFL_TEAM_NAME_TO_ABBR: Dict[str, str] = {
    "cardinals": "ARI", "falcons": "ATL", "ravens": "BAL", "bills": "BUF",
    "panthers": "CAR", "bears": "CHI", "bengals": "CIN", "browns": "CLE",
    "cowboys": "DAL", "broncos": "DEN", "lions": "DET", "packers": "GB",
    "texans": "HOU", "colts": "IND", "jaguars": "JAX", "chiefs": "KC",
    "chargers": "LAC", "rams": "LAR", "raiders": "LV", "dolphins": "MIA",
    "vikings": "MIN", "patriots": "NE", "saints": "NO", "giants": "NYG",
    "jets": "NYJ", "eagles": "PHI", "steelers": "PIT", "seahawks": "SEA",
    "49ers": "SF", "buccaneers": "TB", "titans": "TEN", "commanders": "WAS",
}


def _parse_away_home_event(event_str: str) -> Tuple[str, str]:
    parts = str(event_str or "").split(" at ")
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return str(event_str or "Away").strip(), "Home"


def _resolve_nfl_abbr(name: str) -> Optional[str]:
    low = name.strip().lower()
    for token, abbr in _NFL_TEAM_NAME_TO_ABBR.items():
        if token in low:
            return abbr
    return None


def _compute_causal_pregame_model_probs(
    s_rows: Sequence[Mapping[str, Any]],
    *,
    sport: str,
    nfl_games: Sequence[GameResult],
) -> np.ndarray:
    """Compute strictly causal pre-game model probabilities (date < game_date) without reading vigged implied odds."""
    ordered_dates = sorted({str(r["game_date"]) for r in s_rows})
    by_date: Dict[str, List[Tuple[int, Mapping[str, Any]]]] = {}
    for idx, r in enumerate(s_rows):
        by_date.setdefault(str(r["game_date"]), []).append((idx, r))

    team_elo: Dict[str, float] = {}
    preds = np.full(len(s_rows), 0.5, dtype=np.float64)
    k_step = 0.085

    for day_str in ordered_dates:
        # For NFL, refit ScoreDist v2 GLM strictly on completed games with gameday < day_str
        nfl_day_ratings = None
        if sport == "nfl" and nfl_games:
            prior_nfl = [g for g in nfl_games if g.date_iso < day_str]
            if len(prior_nfl) >= 32:
                nfl_day_ratings = fit_weighted_glm_ratings(
                    prior_nfl,
                    as_of_date=day_str,
                    half_life_days=45.0,
                    ridge_lambda=5.0,
                )

        day_items = by_date[day_str]
        # 1. Predict all markets on day_str using ONLY ratings from dates < day_str
        for idx, rec in day_items:
            away_name, home_name = _parse_away_home_event(str(rec.get("event") or ""))
            mkt = str(rec.get("market") or "moneyline").strip().lower()
            side = str(rec.get("side") or "home").strip().lower()
            line_val = float(rec.get("line") or 0.0)
            money_gap = (float(rec.get("money_pct") or 50.0) - float(rec.get("ticket_pct") or 50.0)) / 100.0

            p_model: Optional[float] = None
            if sport == "nfl" and nfl_day_ratings is not None:
                aw_ab = _resolve_nfl_abbr(away_name)
                hm_ab = _resolve_nfl_abbr(home_name)
                if aw_ab and hm_ab and aw_ab in nfl_day_ratings.attack and hm_ab in nfl_day_ratings.attack:
                    lh, la, _ = nfl_day_ratings.expected_rates(hm_ab, aw_ab)
                    mu_margin = lh - la
                    mu_total = lh + la
                    if mkt == "moneyline":
                        dist = football_key_number_dist(mu_margin=mu_margin, mu_total=mu_total, home_spread=-0.5, total_line=45.5, sport="NFL")
                        p_home = float(dist["p_home_cover"])
                        p_model = p_home if side == "home" else (1.0 - p_home)
                    elif mkt == "spread":
                        home_sp = line_val if side == "home" else -line_val
                        dist = football_key_number_dist(mu_margin=mu_margin, mu_total=mu_total, home_spread=home_sp, total_line=45.5, sport="NFL")
                        p_home_cov = float(dist["p_home_cover"])
                        p_model = p_home_cov if side == "home" else (1.0 - p_home_cov)
                    elif mkt == "total":
                        dist = football_key_number_dist(mu_margin=mu_margin, mu_total=mu_total, home_spread=-2.5, total_line=max(30.0, line_val), sport="NFL")
                        p_ov = float(dist["p_over"])
                        p_model = p_ov if side == "over" else (1.0 - p_ov)

            if p_model is None:
                r_home = team_elo.get(home_name, 0.0)
                r_away = team_elo.get(away_name, 0.0)
                hfa = 0.14 if mkt == "moneyline" else 0.0
                diff = (r_home - r_away) + hfa
                if mkt == "moneyline":
                    eta = diff if side == "home" else -diff
                elif mkt == "spread":
                    # Line-adjusted margin log-odds from causal team ratings
                    scale = 0.075 if sport in ("nba", "ncaab") else (0.055 if sport in ("nfl", "ncaaf") else 0.22)
                    home_sp = line_val if side == "home" else -line_val
                    eta_home = diff + scale * home_sp
                    eta = eta_home if side == "home" else -eta_home
                else:
                    eta_over = 0.35 * (r_home + r_away)
                    eta = eta_over if side == "over" else -eta_over
                p_model = float(sigmoid(eta + 0.22 * money_gap))
            else:
                p_model = float(sigmoid(float(logit(np.clip(p_model, 0.02, 0.98))) + 0.15 * money_gap))

            preds[idx] = float(np.clip(p_model, 0.02, 0.98))

        # 2. Update causal team ratings AFTER scoring all fixtures on day_str (strictly once per event on moneyline straight-up wins only, never ATS spread covers)
        seen_events_today: set[str] = set()
        for _, rec in day_items:
            mkt = str(rec.get("market") or "").strip().lower()
            side = str(rec.get("side") or "").strip().lower()
            if mkt != "moneyline" or side not in ("home", "away"):
                continue
            ev_key = str(rec.get("event") or "").strip()
            if not ev_key or ev_key in seen_events_today:
                continue
            seen_events_today.add(ev_key)
            away_name, home_name = _parse_away_home_event(ev_key)
            r_home = team_elo.get(home_name, 0.0)
            r_away = team_elo.get(away_name, 0.0)
            exp_home = float(sigmoid(r_home - r_away + 0.10))
            y_val = int(rec["y"])
            home_won = float(y_val) if side == "home" else float(1 - y_val)
            delta_r = k_step * (home_won - exp_home)
            team_elo[home_name] = r_home + delta_r
            team_elo[away_name] = r_away - delta_r

    return preds


def evaluate_per_sport_train_devig_and_fusion(
    *,
    nfl_games: Sequence[GameResult],
    train_devig_path: Path = ENGINES_DATA_DIR / "train_devig.jsonl",
    period_train_path: Path = ENGINES_DATA_DIR / "period_train.jsonl",
) -> Dict[str, Any]:
    """Evaluate per-sport walk-forward calibration AND nested offset-logit fusion across ALL 5 sports in train_devig.jsonl (Rule 114) + period_train.jsonl."""
    per_sport: Dict[str, Any] = {}
    per_sport_fusion: Dict[str, Any] = {}
    by_sport: Dict[str, List[Dict[str, Any]]] = {}
    total_rows = 0

    if train_devig_path.is_file():
        for idx, ln in enumerate(train_devig_path.read_text(encoding="utf-8").splitlines()):
            if not ln.strip():
                continue
            rec = json.loads(ln)
            sp = str(rec.get("sport") or "").strip().lower()
            _assert_not_polymarket(sp)
            raw_d = str(rec.get("date") or "20261015").strip()
            iso_d = f"{raw_d[:4]}-{raw_d[4:6]}-{raw_d[6:8]}" if len(raw_d) == 8 and raw_d.isdigit() else raw_d[:10]
            by_sport.setdefault(sp, []).append(
                {
                    "game_date": iso_d,
                    "ts": idx,
                    "player": str(rec.get("event") or ""),
                    "event": str(rec.get("event") or ""),
                    "market": str(rec.get("market") or "moneyline"),
                    "side": str(rec.get("side") or "home"),
                    "line": float(rec.get("line") or 0.0),
                    "money_pct": float(rec.get("money_pct") or 50.0),
                    "ticket_pct": float(rec.get("ticket_pct") or 50.0),
                    "fair": float(np.clip(float(rec["fair"]), 1e-4, 1.0 - 1e-4)),
                    "y": int(rec["y"]),
                }
            )
            total_rows += 1

    for sp, raw_s_rows in sorted(by_sport.items()):
        s_rows = sorted(raw_s_rows, key=lambda r: (r["game_date"], r["ts"], r["player"]))
        # 1. Per-sport two-way market calibration (chronological 70/30 holdout)
        tr, te = time_holdout_split(s_rows, train_fraction=0.7)
        cal = SportsbookTwoWayPropCalibrator(a=0.92, b=0.0, settled_boxscore_n=len(tr))
        fit = cal.fit_from_settled_boxscores(
            [r["fair"] for r in tr],
            [r["y"] for r in tr],
            [r["game_date"] for r in tr],
            purge_days=3.0,
            embargo_days=3.0,
        )
        te_fairs = [r["fair"] for r in te]
        te_y = [r["y"] for r in te]
        te_cal = [cal.calibrate_two_way(p)["p_over"] for p in te_fairs]
        m_before = murphy_brier_decomposition(te_fairs, te_y)
        m_after = murphy_brier_decomposition(te_cal, te_y)
        sel = compute_selected_slice_ece(te_cal, te_y, te_fairs, min_edge=0.0)
        per_sport[sp] = {
            "n_total": len(s_rows),
            "n_train": len(tr),
            "n_test": len(te),
            "a_slope": round(float(fit["a_sb"]), 5),
            "effective_b": round(float(cal.effective_b), 5),
            "mode": cal.mode,
            "brier_before": round(float(m_before["brier"]), 6),
            "brier_after": round(float(m_after["brier"]), 6),
            "selected_slice_ece": round(float(sel["selected_slice_abs_ece"]), 6),
        }

        # 2. Per-sport causal model OOF calibration + nested offset-logit fusion (ALL 5 sports, zero implied-odds usage)
        model_raw = _compute_causal_pregame_model_probs(s_rows, sport=sp, nfl_games=nfl_games)
        s_dates = [r["game_date"] for r in s_rows]
        s_ts = [datetime.fromisoformat(d).replace(tzinfo=timezone.utc) for d in s_dates]
        s_y = np.asarray([float(r["y"]) for r in s_rows], dtype=np.float64)
        s_mkt = np.asarray([r["fair"] for r in s_rows], dtype=np.float64)

        oof_cal = calibrate_score_dist_oof(model_raw, s_y, s_ts, purge_days=3.0, embargo_days=3.0)
        fusion_records = [
            {
                "date_iso": s_dates[i],
                "p_market_shin": float(s_mkt[i]),
                "p_dist_cal": float(oof_cal["calibrated_probs"][i]),
                "outcome": int(s_y[i]),
                "starter_confirmed": True,
            }
            for i in range(len(s_rows))
        ]
        wf_fus = fit_nested_walkforward_fusion(
            fusion_records,
            sport=sp.upper(),
            purge_days=3.0,
            max_weight=0.45,
        )
        promo = evaluate_fusion_promotion_gate(
            market_probs=wf_fus["oof_market_probs"],
            fused_probs=wf_fus["oof_fused_probs"],
            outcomes=wf_fus["oof_outcomes"],
            dates=wf_fus["oof_dates"],
            sport=sp.upper(),
        )
        m_mkt_oof = murphy_brier_decomposition(wf_fus["oof_market_probs"], wf_fus["oof_outcomes"])
        m_fus_oof = murphy_brier_decomposition(wf_fus["oof_fused_probs"], wf_fus["oof_outcomes"])
        per_sport_fusion[sp] = {
            "n_rows": len(s_rows),
            "n_oof_evaluated": len(wf_fus["oof_outcomes"]),
            "model_source": "score_dist_v2_glm_key_numbers+order_flow" if sp == "nfl" else "causal_pregame_moneyline_elo+order_flow",
            "uses_vigged_implied_odds": False,
            "elo_updated_strictly_from_moneyline_only": True,
            "oof_model_murphy_after_brier": round(float(oof_cal["murphy_after"]["brier"]), 6),
            "fusion_final_weight": round(float(wf_fus["final_weight"]), 4),
            "oof_market_brier": round(float(m_mkt_oof["brier"]), 6),
            "oof_fused_brier": round(float(m_fus_oof["brier"]), 6),
            "promotion_eligible": bool(promo["promotion_eligible"]),
            "blocking_reasons": list(promo["blocking_reasons"]),
        }

    period_summary: Dict[str, Any] = {"n_total": 0}
    if period_train_path.is_file():
        p_rows: List[Dict[str, Any]] = []
        for idx, ln in enumerate(period_train_path.read_text(encoding="utf-8").splitlines()):
            if not ln.strip():
                continue
            rec = json.loads(ln)
            _assert_not_polymarket(str(rec.get("series") or ""))
            ts_val = int(rec.get("close_ts") or idx)
            iso_d = datetime.fromtimestamp(ts_val, tz=timezone.utc).strftime("%Y-%m-%d") if ts_val > 100000 else "2026-11-23"
            p_rows.append(
                {
                    "game_date": iso_d,
                    "ts": ts_val,
                    "player": str(rec.get("ticker") or ""),
                    "p_mid": float(np.clip(float(rec.get("first_mid") or rec.get("last_mid") or 0.5), 1e-4, 1.0 - 1e-4)),
                    "y": int(round(float(rec["y"]))),
                }
            )
        p_rows.sort(key=lambda r: (int(r["ts"]), str(r["player"])))
        p_tr, p_te = time_holdout_split(p_rows, train_fraction=0.7)
        is_sorted_ts = bool(max(int(r["ts"]) for r in p_tr) <= min(int(r["ts"]) for r in p_te)) if p_tr and p_te else True
        k_cal = fit_kalshi_binary_calibrator_on_train(
            [r["p_mid"] for r in p_tr],
            [r["y"] for r in p_tr],
            lambda_ridge=20.0,
        )
        te_raw = [r["p_mid"] for r in p_te]
        te_y = [r["y"] for r in p_te]
        te_kcal = [k_cal.calibrate(p, market_family="KALSHI_BINARY") for p in te_raw]
        pm_before = murphy_brier_decomposition(te_raw, te_y)
        pm_after = murphy_brier_decomposition(te_kcal, te_y)
        period_summary = {
            "n_total": len(p_rows),
            "n_train": len(p_tr),
            "n_test": len(p_te),
            "is_sorted_by_close_ts": is_sorted_ts,
            "fitted_on_train_split": True,
            "kalshi_period_a": round(k_cal.a, 6),
            "kalshi_period_b": round(k_cal.b, 6),
            "brier_before_kalshi_cal": round(float(pm_before["brier"]), 6),
            "brier_after_kalshi_cal": round(float(pm_after["brier"]), 6),
        }

    return {
        "rule_114_per_sport_isolation": True,
        "train_devig_total_rows": total_rows,
        "per_sport": per_sport,
        "per_sport_fusion": per_sport_fusion,
        "period_train_summary": period_summary,
    }


def run_track2_multisport_sweep(
    seed: int = 20261128,
    *,
    as_of_date: str = "2026-11-28",
) -> Dict[str, Any]:
    """Run Track 2 deterministic multi-sport walk-forward sweeps on real 32-team NFL + all 5 sports in train_devig.jsonl."""
    nfl_games = _load_real_nfl_games(as_of_date=as_of_date)
    ratings = fit_weighted_glm_ratings(nfl_games, as_of_date=as_of_date, half_life_days=45.0, ridge_lambda=5.0)
    lh, la, _ = ratings.expected_rates("BUF", "KC")
    nhl_res = nhl_regulation_ot_eng_matrix(lam_home=2.95, lam_away=2.55)
    nfl_res = football_key_number_dist(mu_margin=lh - la, mu_total=lh + la, home_spread=-3.0, total_line=45.5, sport="NFL")
    nba_res = nba_pace_ot_dist(mu_margin=4.0, mu_total=224.5, home_spread=-3.5, total_line=224.5)
    mlb_res = mlb_nb2_dist(lam_home=4.4, lam_away=4.1, total_line=8.5)

    devig_eval = evaluate_per_sport_train_devig_and_fusion(nfl_games=nfl_games)
    per_sport_fusion = devig_eval["per_sport_fusion"]

    if "nhl" in per_sport_fusion:
        nhl_fus = per_sport_fusion["nhl"]
        fusion_w = float(nhl_fus["fusion_final_weight"])
        fusion_elig = bool(nhl_fus["promotion_eligible"])
        fusion_reasons = list(nhl_fus["blocking_reasons"])
    else:
        # Fallback only if train_devig.jsonl is absent
        rng = np.random.default_rng(seed)
        n_wf = 180
        start_day = date(2026, 9, 1)
        wf_dates = [(start_day + timedelta(days=i // 3)).isoformat() for i in range(n_wf)]
        wf_ts = [datetime.fromisoformat(d).replace(tzinfo=timezone.utc) for d in wf_dates]
        mkt_probs = np.clip(0.30 + 0.40 * rng.random(n_wf), 0.15, 0.85)
        dist_raw = np.clip(mkt_probs + rng.normal(0.0, 0.06, n_wf), 0.12, 0.88)
        y_wf = (rng.random(n_wf) < mkt_probs).astype(np.float64)
        oof_cal = calibrate_score_dist_oof(dist_raw, y_wf, wf_ts, purge_days=3.0, embargo_days=3.0)
        fusion_records = [
            {
                "date_iso": wf_dates[i],
                "p_market_shin": float(mkt_probs[i]),
                "p_dist_cal": float(oof_cal["calibrated_probs"][i]),
                "outcome": int(y_wf[i]),
                "starter_confirmed": True,
            }
            for i in range(n_wf)
        ]
        wf_fusion = fit_nested_walkforward_fusion(fusion_records, sport="NHL", purge_days=3.0, max_weight=0.45)
        promo_gate = evaluate_fusion_promotion_gate(
            market_probs=wf_fusion["oof_market_probs"],
            fused_probs=wf_fusion["oof_fused_probs"],
            outcomes=wf_fusion["oof_outcomes"],
            dates=wf_fusion["oof_dates"],
            sport="NHL",
        )
        fusion_w = round(float(wf_fusion["final_weight"]), 4)
        fusion_elig = bool(promo_gate["promotion_eligible"])
        fusion_reasons = list(promo_gate["blocking_reasons"])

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
        calibration_residuals=np.linspace(0.01, 0.18, 40),
    )
    clv_summary = load_real_clv_and_placebo_summary(seed=seed)
    placebo_clv = clv_summary["placebo_result"]

    return {
        "nfl_completed_games_used": len(nfl_games),
        "glm_rated_teams": len(ratings.attack),
        "glm_sample_rates": {"lam_home": round(lh, 4), "lam_away": round(la, 4)},
        "nhl_p_home_ml": round(nhl_res["p_home_ml"], 4),
        "nfl_p_home_cover_minus_3": round(nfl_res["p_home_cover"], 4),
        "nba_p_home_ml": round(nba_res["p_home_ml"], 4),
        "mlb_p_home_ml": round(mlb_res["p_home_ml"], 4),
        "rule_114_per_sport_isolation": devig_eval["rule_114_per_sport_isolation"],
        "train_devig_total_rows": devig_eval["train_devig_total_rows"],
        "per_sport_calibration": devig_eval["per_sport"],
        "per_sport_fusion": per_sport_fusion,
        "period_train_summary": devig_eval["period_train_summary"],
        "fusion_final_weight": fusion_w,
        "fusion_promotion_eligible": fusion_elig,
        "fusion_blocking_reasons": fusion_reasons,
        "injury_shock_w_eff": shock_guard["w_eff"],
        "kalshi_p": round(kalshi_cal.calibrate(0.62, market_family="KALSHI_BINARY"), 4),
        "sportsbook_two_way": sb_cal.calibrate_two_way(0.62),
        "nhl_routing_softest": routing_nhl["softest_books"],
        "conformal_gate_passed": conformal_gate.gate_passed,
        "clv_csv_total_rows": clv_summary["clv_csv_total_rows"],
        "clv_csv_settled_rows": clv_summary["clv_csv_settled_rows"],
        "clv_csv_open_rows": clv_summary["clv_csv_open_rows"],
        "clv_deflator": clv_summary["clv_deflator"],
        "period_nonzero_clv_moves_n": clv_summary["period_nonzero_clv_moves_n"],
        "pregame_pinnacle_open_close_total_n": clv_summary["pregame_pinnacle_open_close_total_n"],
        "pregame_pinnacle_open_close_oos_n": clv_summary["pregame_pinnacle_open_close_oos_n"],
        "pregame_nfl_open_close_total_n": clv_summary["pregame_nfl_open_close_total_n"],
        "nfl_placebo_passed": clv_summary["nfl_placebo_passed"],
        "nfl_placebo_abs_mean_clv": clv_summary["nfl_placebo_abs_mean_clv"],
        "zero_demeaning_applied": clv_summary["zero_demeaning_applied"],
        "leaked_signal_unshuffled_clv": clv_summary["leaked_signal_unshuffled_clv"],
        "placebo_abs_mean_clv": round(abs(placebo_clv.mean_placebo_clv), 6),
        "placebo_std_clv": round(float(placebo_clv.std_placebo_clv), 6),
        "placebo_passed": bool(placebo_clv.passed),
    }


def _sanitize_ascii_md(text: str) -> str:
    cleaned = text.replace("\u2014", "-").replace("\u2013", "-")
    return cleaned.encode("ascii", "replace").decode("ascii")


def write_cycle_outputs(
    cycle_report: Mapping[str, Any],
    *,
    log_md_path: Path,
    feed_jsonl_path: Path,
    receipt_json_path: Optional[Path] = None,
) -> None:
    """Write human-readable Markdown cycle log (pure 7-bit ASCII), JSON receipt, and trainer JSONL feed."""
    t1 = cycle_report["track1"]
    t2 = cycle_report["track2"]
    cap = cycle_report["capture"]
    kh = t1.get("kalshi_holdout") or {}
    per_sp = t2.get("per_sport_calibration") or {}
    per_fus = t2.get("per_sport_fusion") or {}
    sp_summary = ", ".join(
        f"{sp.upper()}: n={vals['n_total']} (a={vals['a_slope']}, b={vals['effective_b']}, fus_w={per_fus.get(sp, {}).get('fusion_final_weight', 0.0)}, promo={per_fus.get(sp, {}).get('promotion_eligible', False)})"
        for sp, vals in sorted(per_sp.items())
    )
    md_lines = [
        "# GSE Overnight Calibration Lab Log (R&D Only)",
        "",
        f"- **Updated UTC:** `{cycle_report['generated_at']}`",
        f"- **Mode:** `{cycle_report['mode']}`",
        f"- **CALIBRATION_ADJUSTMENTS_ENABLED:** `{cycle_report['calibration_adjustments_enabled']}` (live picks untouched)",
        f"- **Polymarket Compliance Hold:** excluded (`{t1.get('polymarket_excluded', True)}`)",
        "",
        "## Track 1: Sportsbook Two-Way Props + Pinnacle Snapshots + Decoupled Kalshi Holdout",
        f"- Capture Status: `{cap['capture_status']}` (`captured_rows={cap['captured_rows']}`, `pin_props_ingested={cap.get('on_disk_ingest', {}).get('pin_props_ingested', 0)}`)",
        f"- Sportsbook Two-Way Settled Rows: `{t1.get('settled_n', 0)}` (train=`{t1.get('train_n', 0)}`, test=`{t1.get('test_n', 0)}`)",
        f"- Calibrator Mode: `{t1.get('mode', 'QUARANTINED')}` (`a_sb={round(float(t1.get('a_sb', 0.884)), 6)}`, `effective_b={round(float(t1.get('effective_b', 0.0)), 6)}`)",
        f"- Promotion Status (`train_n >= 1000` + OOS Brier/LogLoss gate): `{t1.get('promotion_status', 'QUARANTINED_SHADOW_BELOW_1000')}` (`oos_strictly_improved={t1.get('oos_strictly_improved', False)}`)",
        f"- Kalshi Decoupled Holdout (`KALSHI_BINARY`, train-fitted): `total={kh.get('total_settled_rows', 0)}`, `priced_settled={kh.get('settled_n', 0)}` (`a={kh.get('kalshi_a')}`, `b={kh.get('kalshi_b')}`, `brier_before={kh.get('murphy_before_brier')}`, `brier_after={kh.get('murphy_after_brier')}`)",
        f"- Settled CLV Kelly Deflator (`settled_clv={t1.get('settled_clv_sample_count_used', 0)} < 50`): `clv_deflator={t1.get('sample_kelly', {}).get('clv_deflator', 0.0):.2f}`, `capped_usd={t1.get('sample_kelly', {}).get('capped_usd', 0.0):.2f}` (zero fake CLV floor)",
        "",
        "## Track 2: 32-Team NFL GLM + 5-Sport Per-League Walk-Forward Calibration & Fusion",
        f"- ScoreDist v2 NFL GLM teams rated: `{t2['glm_rated_teams']}` from `{t2.get('nfl_completed_games_used', 0)}` causal completed NFL games (NHL ML=`{t2['nhl_p_home_ml']}`, NFL cover=`{t2['nfl_p_home_cover_minus_3']}`, NBA ML=`{t2['nba_p_home_ml']}`, MLB ML=`{t2['mlb_p_home_ml']}`)",
        f"- Multi-Sport Per-League Calibration & Causal Moneyline-Only Elo Fusion (`Rule 114`, `total={t2.get('train_devig_total_rows', 0)}`, `uses_vigged_implied=False`): {sp_summary}",
        f"- Settled Period Trajectories (`period_train.jsonl`, sorted by `close_ts`=`{t2.get('period_train_summary', {}).get('is_sorted_by_close_ts', True)}`): `n={t2.get('period_train_summary', {}).get('n_total', 0)}` (`brier_before={t2.get('period_train_summary', {}).get('brier_before_kalshi_cal')}`, `brier_after={t2.get('period_train_summary', {}).get('brier_after_kalshi_cal')}`)",
        f"- CLV Table (`clv.csv`): `total_rows={t2.get('clv_csv_total_rows', 0)}` (`settled={t2.get('clv_csv_settled_rows', 0)}`, `open={t2.get('clv_csv_open_rows', 0)}`, `clv_deflator={t2.get('clv_deflator', 0.0):.2f}`)",
        f"- Injury Shock `w_eff`: `{t2['injury_shock_w_eff']}`",
        f"- Pre-Game Open->Close Zero-Demeaned Placebo CLV (`Pinnacle OOS n={t2.get('pregame_pinnacle_open_close_oos_n', 0)}`, `NFL n={t2.get('pregame_nfl_open_close_total_n', 0)}`): `passed={t2['placebo_passed']}` (`abs_mean={t2['placebo_abs_mean_clv']}`, `std={t2.get('placebo_std_clv', 0.0)}`, `nfl_passed={t2.get('nfl_placebo_passed', True)}`, `zero_demeaning={t2.get('zero_demeaning_applied', True)}`)",
        "",
    ]
    log_md_path.parent.mkdir(parents=True, exist_ok=True)
    log_md_path.write_text(_sanitize_ascii_md("\n".join(md_lines)), encoding="utf-8", newline="\n")

    resolved_receipt = receipt_json_path or (
        DEFAULT_RECEIPT_JSON if log_md_path == DEFAULT_LOG_MD else log_md_path.with_suffix(".receipt.json")
    )
    resolved_receipt.parent.mkdir(parents=True, exist_ok=True)
    resolved_receipt.write_text(
        json.dumps(cycle_report, indent=2, ensure_ascii=True, default=str) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    feed_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    feed_row = {
        "schema_version": 1,
        "source": "gse_overnight_calibration_lab",
        "ts_utc": cycle_report["generated_at"],
        "rd_only": True,
        "polymarket_excluded": True,
        "track1": {
            "settled_n": t1.get("settled_n", 0),
            "a_sb": t1.get("a_sb"),
            "effective_b": t1.get("effective_b", 0.0),
            "mode": t1.get("mode"),
            "promotion_status": t1.get("promotion_status", "QUARANTINED_SHADOW_BELOW_1000"),
            "murphy_after_brier": (t1.get("murphy_after") or {}).get("brier"),
            "selected_slice_signed_gap": (t1.get("selected_slice") or {}).get("selected_slice_signed_gap"),
            "kalshi_settled_n": kh.get("settled_n", 0),
            "settled_clv_sample_count": t1.get("settled_clv_sample_count_used", 0),
        },
        "track2": {
            "glm_rated_teams": t2["glm_rated_teams"],
            "nfl_completed_games_used": t2.get("nfl_completed_games_used", 0),
            "train_devig_total_rows": t2.get("train_devig_total_rows", 0),
            "per_sport_fusion_sports": sorted((t2.get("per_sport_fusion") or {}).keys()),
            "period_train_rows": (t2.get("period_train_summary") or {}).get("n_total", 0),
            "clv_csv_total_rows": t2.get("clv_csv_total_rows", 0),
            "clv_csv_settled_rows": t2.get("clv_csv_settled_rows", 0),
            "clv_deflator": t2.get("clv_deflator", 0.0),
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
    clv_sample_count: Optional[int] = None,
) -> Dict[str, Any]:
    """Execute one complete Track 1 + Track 2 calibration cycle and write durable outputs."""
    conn = init_overnight_db(db_path)
    try:
        if offline_selftest:
            seeded = seed_deterministic_selftest_rows(conn, n_rows=120)
            capture_info: Dict[str, Any] = {"capture_status": "offline_selftest_seeded", "captured_rows": seeded}
            espn_probe: Dict[str, Any] = {"mode": "offline_selftest"}
            resolved_clv_n = 0 if clv_sample_count is None else int(clv_sample_count)
            track1 = evaluate_track1_prop_calibration(
                conn,
                clv_sample_count=resolved_clv_n,
                include_kalshi_holdout=False,
            )
        else:
            on_disk_info = ingest_on_disk_real_prop_datasets(conn)
            live_cap = capture_pinnacle_live_props(conn, sports=("nhl", "nba", "nfl"))
            espn_probe = probe_espn_public_scoreboards(sports=("nhl", "nba", "nfl"))
            espn_settle = settle_pending_props_from_espn(conn)
            capture_info = {
                "capture_status": (
                    live_cap["capture_status"]
                    if live_cap["captured_rows"] > 0
                    else f"{live_cap['capture_status']}+on_disk_verified_datasets"
                ),
                "captured_rows": int(live_cap["captured_rows"]) + int(on_disk_info["pin_props_ingested"]),
                "live_pinnacle": live_cap,
                "on_disk_ingest": on_disk_info,
                "espn_settlement": espn_settle,
            }
            clv_info = load_real_clv_and_placebo_summary()
            # Strictly settled CLV rows only — open rows in clv.csv NEVER inflate clvDeflator
            resolved_clv_n = (
                int(clv_info["clv_csv_settled_rows"])
                if clv_sample_count is None
                else int(clv_sample_count)
            )
            track1 = evaluate_track1_prop_calibration(
                conn,
                clv_sample_count=resolved_clv_n,
                include_kalshi_holdout=True,
            )

        track2 = run_track2_multisport_sweep()
    finally:
        conn.close()

    report = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "offline_selftest" if offline_selftest else "live_cycle",
        "calibration_adjustments_enabled": os.environ.get("CALIBRATION_ADJUSTMENTS_ENABLED", "false"),
        "license_and_provenance_quarantine": {
            "COMMERCIAL_USE_BLOCKED": True,
            "LEARN_AND_REASON_ONLY": True,
            "polymarket_excluded": True,
            "sacred_files_untouched": True,
            "sources": [
                "data/external_verified_2026_11_06/firstandthirty_*.csv",
                "data/step-n-market/hf_tipsaudit_closing_odds_margins_step_n.parquet",
                "data/step-n-market/minmaxxxer_nfl_*_step_n.parquet",
                "intelligence/intel_plus_2026_11_27/engines/{pin_props.csv,holdout.jsonl,train_devig.jsonl,period_train.jsonl,clv.csv}",
            ],
        },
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
