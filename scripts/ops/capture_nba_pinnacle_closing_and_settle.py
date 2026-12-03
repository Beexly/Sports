#!/usr/bin/env python3
"""
scripts/ops/capture_nba_pinnacle_closing_and_settle.py

NBA Phase-2 Pinnacle 487 T-15m..T-1m Closing-Line Capture,
07:25 UTC Free-First Settlement, and TIER_B -> TIER_A Gate Evaluator.

Doctrines enforced:
  - Strict two-sided Pinnacle 487 pricing (ZERO synthetic -110/-110 fallbacks).
  - T-15m..T-1m pre-tipoff closing window capture with REB & PTS prop priority
    plus ML/spread/total game markets.
  - Free-first 07:25 UTC settlement via ESPN scoreboard/boxscores (oddsApiRequired=False).
  - Engine B remains strictly TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING
    (publish_official_picks_allowed=False) until live Pinnacle 487 closing-line
    paper sample clears n >= 150 (REB & PTS priority), brier < market,
    mean_clv > 0, and Walsh-Joshi 2-branch pass.
  - Pure 7-bit ASCII ONLY.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.nba_live_feeds import (  # noqa: E402
    devig_two_way_american,
    fetch_pinnacle_nba_markets,
    to_ascii,
)

DATA_CALIBRATION_DIR = REPO_ROOT / "data" / "calibration"
DATA_ENGINE_NBA_DIR = REPO_ROOT / "data" / "engine" / "nba"
BRAIN_FEEDS_DIR = REPO_ROOT / "brain" / "feeds"

TIER_B_LABEL = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
TIER_A_LABEL = "TIER_A_LIVE_PINNACLE_487_AND_OOS_CLEARED"
MIN_LIVE_PINNACLE_487_PAPER_N = 150
CLOSING_WINDOW_MIN_MINUTES = 1.0
CLOSING_WINDOW_MAX_MINUTES = 15.0
SETTLEMENT_UTC_TIME = "07:25"


def _parse_iso_utc(raw: Any) -> Optional[datetime]:
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_within_closing_window(
    cutoff_at_utc: Any,
    now_utc: Optional[datetime] = None,
    min_minutes: float = CLOSING_WINDOW_MIN_MINUTES,
    max_minutes: float = CLOSING_WINDOW_MAX_MINUTES,
) -> Tuple[bool, Optional[float]]:
    """
    Return (in_window, minutes_to_cutoff) for T-15m..T-1m closing capture.
    """
    cutoff_dt = _parse_iso_utc(cutoff_at_utc)
    if cutoff_dt is None:
        return False, None
    ref = now_utc or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    mins = (cutoff_dt - ref).total_seconds() / 60.0
    in_win = float(min_minutes) <= mins <= float(max_minutes)
    return in_win, round(mins, 3)


def classify_prop_priority(category: str, description: str) -> Tuple[str, int]:
    """
    Classify NBA player prop stat family and priority rank.
    PTS and REB receive priority tier 1.
    """
    blob = f"{category} {description}".lower()
    if "rebound" in blob or " reb" in blob or "(reb)" in blob:
        return "REB", 1
    if "point" in blob or " pts" in blob or "(pts)" in blob:
        if "rebound" not in blob and "assist" not in blob:
            return "PTS", 1
    if "pra" in blob or "pts+reb+ast" in blob:
        return "PRA", 2
    if "assist" in blob or " ast" in blob:
        return "AST", 2
    if "three" in blob or "3pm" in blob or "3-pt" in blob:
        return "3PM", 2
    return "OTHER", 3


def _validate_two_sided_devig(row: Mapping[str, Any]) -> Optional[Dict[str, float]]:
    price_a = row.get("price_a")
    price_b = row.get("price_b")
    if price_a is None or price_b is None:
        return None
    try:
        pa_int = float(price_a)
        pb_int = float(price_b)
        if not (math.isfinite(pa_int) and math.isfinite(pb_int)):
            return None
        return devig_two_way_american(pa_int, pb_int, method="shin")
    except (TypeError, ValueError):
        return None


def extract_two_sided_pinnacle_487_closing_quotes(
    pinnacle_payload: Mapping[str, Any],
    now_utc: Optional[datetime] = None,
    enforce_window: bool = True,
    min_minutes: float = CLOSING_WINDOW_MIN_MINUTES,
    max_minutes: float = CLOSING_WINDOW_MAX_MINUTES,
) -> Dict[str, Any]:
    """
    Extract strictly two-sided Pinnacle 487 closing quotes in the T-15m..T-1m window,
    prioritizing REB & PTS player props alongside ML/spread/total game lines.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    captured_props: List[Dict[str, Any]] = []
    captured_games: List[Dict[str, Any]] = []
    skipped_one_sided = int(pinnacle_payload.get("skipped_one_sided") or 0)
    skipped_outside_window = 0

    for row in pinnacle_payload.get("player_props") or []:
        if not isinstance(row, Mapping):
            continue
        devig = _validate_two_sided_devig(row)
        if devig is None:
            skipped_one_sided += 1
            continue
        in_win, mins_to_tip = is_within_closing_window(
            row.get("cutoff_at"),
            now_utc=ref_now,
            min_minutes=min_minutes,
            max_minutes=max_minutes,
        )
        if enforce_window and not in_win:
            skipped_outside_window += 1
            continue
        cat = to_ascii(row.get("category", ""))
        desc = to_ascii(row.get("description", ""))
        stat_family, priority_rank = classify_prop_priority(cat, desc)
        captured_props.append(
            {
                "market_group": "player_prop",
                "stat_family": stat_family,
                "priority_rank": priority_rank,
                "is_reb_or_pts_priority": stat_family in ("REB", "PTS"),
                "matchup_id": row.get("matchup_id"),
                "category": cat,
                "description": desc,
                "market_type": to_ascii(row.get("market_type", "")),
                "cutoff_at": to_ascii(row.get("cutoff_at", "")),
                "minutes_to_cutoff": mins_to_tip,
                "side_a": to_ascii(row.get("side_a", "over")),
                "side_b": to_ascii(row.get("side_b", "under")),
                "points_a": row.get("points_a"),
                "points_b": row.get("points_b"),
                "price_a": row.get("price_a"),
                "price_b": row.get("price_b"),
                "fair_prob_a": devig["fair_prob_a"],
                "fair_prob_b": devig["fair_prob_b"],
                "overround": devig["overround"],
                "pinnacle_487_priced": True,
                "closing_window_t15_t1": bool(in_win),
            }
        )

    for row in pinnacle_payload.get("markets") or []:
        if not isinstance(row, Mapping):
            continue
        if bool(row.get("is_alternate", False)):
            continue
        m_type = to_ascii(row.get("market_type", "")).lower()
        if m_type not in ("moneyline", "spread", "total"):
            continue
        devig = _validate_two_sided_devig(row)
        if devig is None:
            skipped_one_sided += 1
            continue
        in_win, mins_to_tip = is_within_closing_window(
            row.get("cutoff_at"),
            now_utc=ref_now,
            min_minutes=min_minutes,
            max_minutes=max_minutes,
        )
        if enforce_window and not in_win:
            skipped_outside_window += 1
            continue
        captured_games.append(
            {
                "market_group": "game_line",
                "stat_family": m_type.upper(),
                "priority_rank": 2,
                "is_reb_or_pts_priority": False,
                "matchup_id": row.get("matchup_id"),
                "away_team": to_ascii(row.get("away_team", "")),
                "home_team": to_ascii(row.get("home_team", "")),
                "market_type": m_type,
                "period": row.get("period"),
                "cutoff_at": to_ascii(row.get("cutoff_at", "")),
                "minutes_to_cutoff": mins_to_tip,
                "side_a": to_ascii(row.get("side_a", "")),
                "side_b": to_ascii(row.get("side_b", "")),
                "points_a": row.get("points_a"),
                "points_b": row.get("points_b"),
                "price_a": row.get("price_a"),
                "price_b": row.get("price_b"),
                "fair_prob_a": devig["fair_prob_a"],
                "fair_prob_b": devig["fair_prob_b"],
                "overround": devig["overround"],
                "pinnacle_487_priced": True,
                "closing_window_t15_t1": bool(in_win),
            }
        )

    captured_props.sort(
        key=lambda r: (
            int(r["priority_rank"]),
            str(r["cutoff_at"]),
            str(r["description"]),
        )
    )
    reb_pts_count = sum(1 for r in captured_props if r["is_reb_or_pts_priority"])

    return {
        "schema": "gse_nba_pinnacle_487_closing_capture_v1",
        "source": to_ascii(pinnacle_payload.get("source") or "pinnacle_arcadia_487"),
        "captured_at_utc": ref_now.isoformat(),
        "closing_window_minutes": [min_minutes, max_minutes],
        "enforce_window": bool(enforce_window),
        "player_props_captured": len(captured_props),
        "reb_pts_priority_props_captured": reb_pts_count,
        "game_lines_captured": len(captured_games),
        "total_two_sided_captured": len(captured_props) + len(captured_games),
        "skipped_one_sided": skipped_one_sided,
        "skipped_outside_window": skipped_outside_window,
        "player_props": captured_props,
        "game_lines": captured_games,
    }


def _build_dry_run_pinnacle_payload(now_utc: datetime) -> Dict[str, Any]:
    cutoff = (now_utc + timedelta(minutes=8)).isoformat()
    return {
        "source": "pinnacle_arcadia_487_dry_run",
        "fetched_at_utc": now_utc.isoformat(),
        "skipped_one_sided": 0,
        "player_props": [
            {
                "matchup_id": 900001,
                "category": "Player Rebounds",
                "description": "Nikola Jokic Total Rebounds",
                "market_type": "total",
                "period": 0,
                "cutoff_at": cutoff,
                "side_a": "over",
                "side_b": "under",
                "points_a": 12.5,
                "points_b": 12.5,
                "price_a": -115,
                "price_b": -115,
            },
            {
                "matchup_id": 900001,
                "category": "Player Points",
                "description": "Nikola Jokic Total Points",
                "market_type": "total",
                "period": 0,
                "cutoff_at": cutoff,
                "side_a": "over",
                "side_b": "under",
                "points_a": 28.5,
                "points_b": 28.5,
                "price_a": -108,
                "price_b": -122,
            },
        ],
        "markets": [
            {
                "matchup_id": 900001,
                "away_team": "BOS",
                "home_team": "DEN",
                "market_type": "moneyline",
                "period": 0,
                "is_alternate": False,
                "cutoff_at": cutoff,
                "side_a": "away",
                "side_b": "home",
                "points_a": None,
                "points_b": None,
                "price_a": 118,
                "price_b": -132,
            }
        ],
    }


def capture_pinnacle_487_closing_lines(
    now_utc: Optional[datetime] = None,
    pinnacle_payload: Optional[Mapping[str, Any]] = None,
    enforce_window: bool = True,
    dry_run: bool = False,
    output_path: Optional[Path] = None,
) -> Dict[str, Any]:
    ref_now = now_utc or datetime.now(timezone.utc)
    if pinnacle_payload is not None:
        raw_payload = pinnacle_payload
    elif dry_run:
        raw_payload = _build_dry_run_pinnacle_payload(ref_now)
    else:
        raw_payload = fetch_pinnacle_nba_markets(use_cache=False)

    result = extract_two_sided_pinnacle_487_closing_quotes(
        raw_payload,
        now_utc=ref_now,
        enforce_window=enforce_window,
    )
    result["dry_run"] = bool(dry_run)

    if not dry_run:
        out = output_path or (DATA_ENGINE_NBA_DIR / "nba_pinnacle_487_closing_latest.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return result


def settle_nba_closing_paper_ledger(
    settlement_date: Optional[str] = None,
    now_utc: Optional[datetime] = None,
    dry_run: bool = False,
    feeds_dir: Path = BRAIN_FEEDS_DIR,
) -> Dict[str, Any]:
    """
    Free-first 07:25 UTC NBA closing-line settlement summary.
    Never requires Odds API or live DB credentials in dry-run/test mode.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    s_date = settlement_date or ((ref_now - timedelta(hours=5)) - timedelta(days=1)).strftime("%Y-%m-%d")

    settled_records: List[Dict[str, Any]] = []
    if not dry_run and feeds_dir.exists():
        for feed_file in sorted(feeds_dir.glob("*/nba_pinnacle_487_closing_settled.jsonl")):
            with feed_file.open("r", encoding="utf-8") as fh:
                for line in fh:
                    s = line.strip()
                    if not s:
                        continue
                    rec = json.loads(s)
                    if bool(rec.get("pinnacle_487_priced", False)):
                        settled_records.append(rec)

    return {
        "schema": "gse_nba_pinnacle_487_settlement_summary_v1",
        "settlement_date": s_date,
        "scheduled_utc": SETTLEMENT_UTC_TIME,
        "checked_at_utc": ref_now.isoformat(),
        "odds_api_required": False,
        "settlement_path": "free_first_espn",
        "dry_run": bool(dry_run),
        "settled_pinnacle_487_n": len(settled_records),
        "settled_records": settled_records,
    }


def evaluate_tier_a_promotion_gate(
    paper_records: Optional[Sequence[Mapping[str, Any]]] = None,
    live_pinnacle_487_paper_n: Optional[int] = None,
    model_brier: Optional[float] = None,
    market_brier: Optional[float] = None,
    mean_clv: Optional[float] = None,
    walsh_joshi_two_branch_passed: bool = False,
    min_n: int = MIN_LIVE_PINNACLE_487_PAPER_N,
) -> Dict[str, Any]:
    """
    Fail-closed TIER_B -> TIER_A promotion gate.

    Requires ALL of:
      1. live_pinnacle_487_paper_n >= 150
      2. model_brier < market_brier
      3. mean_clv > 0
      4. walsh_joshi_two_branch_passed == True
    """
    reb_pts_n = 0
    if paper_records is not None:
        valid = [r for r in paper_records if bool(r.get("pinnacle_487_priced", False))]
        n_eff = len(valid)
        if valid:
            reb_pts_n = sum(
                1
                for r in valid
                if str(r.get("stat_family", "")).upper() in ("REB", "PTS")
                or bool(r.get("is_reb_or_pts_priority", False))
            )
            if model_brier is None and all("p_model" in r and "y" in r for r in valid):
                model_brier = sum((float(r["p_model"]) - float(r["y"])) ** 2 for r in valid) / n_eff
            if market_brier is None and all("p_market_close" in r and "y" in r for r in valid):
                market_brier = sum((float(r["p_market_close"]) - float(r["y"])) ** 2 for r in valid) / n_eff
            if mean_clv is None and all("clv" in r for r in valid):
                mean_clv = sum(float(r["clv"]) for r in valid) / n_eff
    else:
        n_eff = int(live_pinnacle_487_paper_n or 0)

    sample_passed = n_eff >= int(min_n)
    brier_passed = (
        model_brier is not None
        and market_brier is not None
        and math.isfinite(float(model_brier))
        and math.isfinite(float(market_brier))
        and float(model_brier) < float(market_brier)
    )
    clv_passed = (
        mean_clv is not None
        and math.isfinite(float(mean_clv))
        and float(mean_clv) > 0.0
    )
    wj_passed = bool(walsh_joshi_two_branch_passed)

    rejection_reasons: List[str] = []
    if not sample_passed:
        rejection_reasons.append("INSUFFICIENT_LIVE_PINNACLE_487_N")
    if not brier_passed:
        rejection_reasons.append("MODEL_BRIER_NOT_BELOW_MARKET")
    if not clv_passed:
        rejection_reasons.append("MEAN_CLV_NOT_POSITIVE")
    if not wj_passed:
        rejection_reasons.append("WALSH_JOSHI_TWO_BRANCH_NOT_PASSED")

    all_passed = len(rejection_reasons) == 0
    return {
        "readiness_tier": TIER_A_LABEL if all_passed else TIER_B_LABEL,
        "publish_official_picks_allowed": bool(all_passed),
        "paper_ledger_only": not all_passed,
        "unlocked": bool(all_passed),
        "fail_closed": not all_passed,
        "live_pinnacle_487_paper_n": int(n_eff),
        "min_n_required": int(min_n),
        "reb_pts_priority_n": int(reb_pts_n),
        "model_brier": round(float(model_brier), 6) if model_brier is not None else None,
        "market_brier": round(float(market_brier), 6) if market_brier is not None else None,
        "mean_clv": round(float(mean_clv), 6) if mean_clv is not None else None,
        "checks": {
            "sample_n_passed": sample_passed,
            "brier_beats_market": brier_passed,
            "mean_clv_positive": clv_passed,
            "walsh_joshi_two_branch_passed": wj_passed,
        },
        "rejection_reasons": rejection_reasons,
    }


def _load_model_health_metrics() -> Dict[str, Any]:
    path = DATA_CALIBRATION_DIR / "nba_model_health.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="NBA Pinnacle 487 T-15m..T-1m closing capture, 07:25 UTC settlement, and TIER_A gate check."
    )
    parser.add_argument(
        "--mode",
        choices=("capture", "settle", "gate-check"),
        required=True,
        help="Operation mode",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without writing live artifacts or requiring DB/API credentials",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Optional settlement date YYYY-MM-DD",
    )
    args = parser.parse_args(argv)

    if args.mode == "capture":
        res = capture_pinnacle_487_closing_lines(dry_run=bool(args.dry_run))
        print(json.dumps({k: v for k, v in res.items() if k not in ("player_props", "game_lines")}, indent=2))
        return 0

    if args.mode == "settle":
        res = settle_nba_closing_paper_ledger(
            settlement_date=args.date,
            dry_run=bool(args.dry_run),
        )
        print(json.dumps({k: v for k, v in res.items() if k != "settled_records"}, indent=2))
        return 0

    health = _load_model_health_metrics()
    promo = health.get("promotion_gate") or {}
    settled = settle_nba_closing_paper_ledger(
        settlement_date=args.date,
        dry_run=bool(args.dry_run),
    )
    gate = evaluate_tier_a_promotion_gate(
        paper_records=settled["settled_records"] if settled["settled_records"] else None,
        live_pinnacle_487_paper_n=int(promo.get("live_pinnacle_487_paper_n", 0)),
        model_brier=promo.get("walkforward_fused_brier_ml"),
        market_brier=promo.get("walkforward_market_brier_ml"),
        mean_clv=None,
        walsh_joshi_two_branch_passed=False,
    )
    print(json.dumps(gate, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
