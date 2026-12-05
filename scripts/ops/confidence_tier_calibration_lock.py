"""Confidence-tier record breakdown and walk-forward empirical calibration lock.

Stratifies settled picks by market (SPREAD, TOTAL, MONEYLINE, PLAYER_PROP, plus ALL),
computes 5-pt and 10-pt tier metrics (W-L-P, actual/flat-110 units, ROI, empirical hit
rate, expected confidence, calibration gap, Wilson 95% CI, Poisson-binomial z/p-value),
detects non-monotone inversions, and fits a strictly causal walk-forward out-of-fold
(OOF) PAVA isotonic + Empirical-Bayes Beta-Binomial shrinkage calibration lock per
market.

Usage:
    python scripts/ops/confidence_tier_calibration_lock.py
    python scripts/ops/confidence_tier_calibration_lock.py --csv <path> --out <path>
    python scripts/ops/confidence_tier_calibration_lock.py --live-neon --min-bucket-n 30
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CSV = (
    REPO_ROOT
    / "apps"
    / "web"
    / "__tests__"
    / "calibration-audit"
    / "evidence"
    / "prod-settled-sample-full.csv"
)
DEFAULT_OUT = REPO_ROOT / "data" / "calibration" / "confidence_tier_lock_2026.json"

NEON_PROJECT_ID = "summer-brook-99380762"
NEON_ROLE = "hermes_ro"
NEON_BRANCH = "main"

PRIMARY_MARKETS = ("SPREAD", "TOTAL", "MONEYLINE", "PLAYER_PROP")

FIVE_PT_BANDS: tuple[tuple[int, int, str], ...] = (
    (50, 54, "50-54"),
    (55, 59, "55-59"),
    (60, 64, "60-64"),
    (65, 69, "65-69"),
    (70, 74, "70-74"),
    (75, 79, "75-79"),
    (80, 84, "80-84"),
    (85, 89, "85-89"),
    (90, 100, "90-100"),
)

TEN_PT_BANDS: tuple[tuple[int, int, str], ...] = (
    (50, 59, "50-59"),
    (60, 69, "60-69"),
    (70, 79, "70-79"),
    (80, 89, "80-89"),
    (90, 100, "90-100"),
)

OOF_ECE_BINS: tuple[tuple[float, float, str], ...] = (
    (0.0, 0.50, "below-50"),
    (0.50, 0.60, "50-59"),
    (0.60, 0.70, "60-69"),
    (0.70, 0.80, "70-79"),
    (0.80, 0.90, "80-89"),
    (0.90, 1.001, "90-100"),
)

WILSON_Z_95 = 1.959963984540054
FLAT_110_WIN_UNIT = 100.0 / 110.0


def normalize_market(raw_market: Any) -> str:
    """Map raw market / pick_type labels into canonical market keys."""
    if not raw_market:
        return "UNKNOWN"
    val = str(raw_market).strip().upper().replace("-", "_").replace(" ", "_")
    aliases = {
        "SPREAD": "SPREAD",
        "SPREADS": "SPREAD",
        "ATS": "SPREAD",
        "TOTAL": "TOTAL",
        "TOTALS": "TOTAL",
        "OVER_UNDER": "TOTAL",
        "MONEYLINE": "MONEYLINE",
        "ML": "MONEYLINE",
        "H2H": "MONEYLINE",
        "PLAYER_PROP": "PLAYER_PROP",
        "PLAYER_PROPS": "PLAYER_PROP",
        "PROP": "PLAYER_PROP",
        "PROPS": "PLAYER_PROP",
    }
    return aliases.get(val, val)


def american_to_decimal(american: Any) -> float | None:
    """Convert American odds (-110, +150) to decimal odds; return None if invalid."""
    if american is None:
        return None
    try:
        val = float(american)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(val) or val == 0.0:
        return None
    if val > 0.0:
        return 1.0 + val / 100.0
    return 1.0 + 100.0 / abs(val)


def unit_profit(result: str, lock_price: float | None) -> float | None:
    """Compute 1u profit for a settled pick when price is known."""
    if result == "PUSH":
        return 0.0
    if result == "LOSS":
        return -1.0
    if result == "WIN":
        dec = american_to_decimal(lock_price)
        if dec is None:
            return None
        return dec - 1.0
    return None


def wilson_interval(wins: int, decided: int, z: float = WILSON_Z_95) -> tuple[float, float] | None:
    """Wilson score 95% interval on observed binary hit rate."""
    if decided <= 0:
        return None
    n = float(decided)
    k = float(wins)
    z2 = z * z
    denom = n + z2
    center = (k + z2 / 2.0) / denom
    half = z * math.sqrt(max(0.0, k * (n - k) / n + z2 / 4.0)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def poisson_binomial_stats(probs: Sequence[float], wins: int) -> tuple[float, float]:
    """Compute Poisson-binomial z-score and two-sided normal p-value."""
    if not probs:
        return 0.0, 1.0
    expected = sum(probs)
    variance = sum(p * (1.0 - p) for p in probs)
    if variance <= 1e-15:
        return 0.0, 1.0
    z = (wins - expected) / math.sqrt(variance)
    pval = math.erfc(abs(z) / math.sqrt(2.0))
    return z, pval


def classify_tier_status(
    decided: int,
    gap: float | None,
    min_bucket_n: int = 30,
) -> str:
    """Assign calibration status label using empirical - expected gap."""
    if decided < 15 or gap is None:
        return "INSUFFICIENT_SAMPLE"
    if gap < -0.03:
        return "OVERCONFIDENT_BLOCKED"
    if decided < min_bucket_n:
        return "EARLY_SIGNAL"
    if abs(gap) <= 0.03:
        return "LOCKED_CALIBRATED"
    return "UNDERCONFIDENT"


def _parse_timestamp_key(raw_ts: Any) -> float | None:
    if not raw_ts:
        return None
    txt = str(raw_ts).strip()
    if not txt:
        return None
    if txt.endswith("Z"):
        txt = txt[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(txt.replace(" ", "T"))
        return dt.timestamp()
    except ValueError:
        return None


def _normalize_row(rec: dict[str, Any], index: int) -> dict[str, Any] | None:
    raw_result = str(rec.get("result") or "").strip().upper()
    if not raw_result:
        raw_y = rec.get("y")
        if raw_y is None:
            return None
        try:
            y_val = float(raw_y)
        except (TypeError, ValueError):
            return None
        if abs(y_val - 1.0) < 1e-9:
            raw_result = "WIN"
        elif abs(y_val) < 1e-9:
            raw_result = "LOSS"
        elif abs(y_val - 0.5) < 1e-9:
            raw_result = "PUSH"
        else:
            return None

    if raw_result not in ("WIN", "LOSS", "PUSH"):
        return None

    raw_p = rec.get("p")
    if raw_p is None and rec.get("confidence") is not None:
        try:
            raw_p = float(rec["confidence"]) / 100.0
        except (TypeError, ValueError):
            return None
    if raw_p is None:
        return None
    try:
        p = float(raw_p)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(p) or p < 0.0 or p > 1.0:
        return None

    raw_price = rec.get("lock_price")
    if raw_price is None:
        raw_price = rec.get("clvLockPrice")
    if raw_price is None:
        raw_price = rec.get("entryOdds")
    lock_price = None
    if (
        raw_price is not None
        and str(raw_price).strip() != ""
        and american_to_decimal(raw_price) is not None
    ):
        lock_price = float(raw_price)

    market = normalize_market(
        rec.get("market_type") or rec.get("pick_type") or rec.get("pickType") or rec.get("market")
    )
    in_play_raw = rec.get("in_play")
    in_play = in_play_raw in (True, "t", "true", "True", "1", 1)

    ts = rec.get("_ts")
    if ts is None:
        ts = _parse_timestamp_key(
            rec.get("settled_at") or rec.get("settledAt") or rec.get("commence_time")
        )
    y_bin = 1 if raw_result == "WIN" else (0 if raw_result == "LOSS" else None)

    explicit_id = rec.get("id")
    if "_has_explicit_id" in rec:
        has_explicit_id = bool(rec["_has_explicit_id"])
    else:
        has_explicit_id = explicit_id is not None and str(explicit_id).strip() != ""

    return {
        "id": str(explicit_id) if has_explicit_id else f"row-{index}",
        "_has_explicit_id": has_explicit_id,
        "p": p,
        "score_100": round(p * 100.0, 6),
        "result": raw_result,
        "y": y_bin,
        "market": market,
        "lock_price": lock_price,
        "in_play": in_play,
        "model_version": str(rec.get("model_version") or rec.get("modelVersion") or "UNKNOWN"),
        "_ts": ts,
        "_idx": index,
    }


def normalize_rows(rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize raw records into canonical settled rows, preserving causal order."""
    out: list[dict[str, Any]] = []
    for idx, rec in enumerate(rows):
        norm = _normalize_row(rec, idx)
        if norm is not None:
            out.append(norm)
    if out and all(r["_ts"] is not None for r in out):
        out.sort(key=lambda r: (float(r["_ts"]), int(r["_idx"])))
    return out


def load_csv_rows(csv_path: Path, pregame_only: bool = False) -> list[dict[str, Any]]:
    """Load settled rows from CSV; restore chronological ascending order for DESC exports."""
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        raw_rows = list(csv.DictReader(fh))

    if pregame_only:
        raw_rows = [r for r in raw_rows if str(r.get("in_play", "f")).lower() not in ("t", "true")]

    # Production evidence CSVs are exported ORDER BY settledAt DESC (newest CUIDs first).
    if len(raw_rows) >= 2:
        has_ts = any(
            raw_rows[0].get(k) for k in ("settled_at", "settledAt", "commence_time")
        )
        first_id = str(raw_rows[0].get("id") or "")
        last_id = str(raw_rows[-1].get("id") or "")
        if (
            not has_ts
            and first_id.startswith("cm")
            and last_id.startswith("cm")
            and first_id > last_id
        ):
            raw_rows.reverse()

    return normalize_rows(raw_rows)


def load_extra_json_rows(json_path: Path) -> list[dict[str, Any]]:
    """Load additional settled rows from a JSON array or {rows: [...]} object."""
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        items = payload.get("rows") or payload.get("picks") or []
    elif isinstance(payload, list):
        items = payload
    else:
        items = []
    return normalize_rows(items)


def _neon_sleep_window_active() -> bool:
    now_ct = datetime.now(ZoneInfo("America/Chicago"))
    hhmm = now_ct.hour * 60 + now_ct.minute
    return (2 * 60 + 30) <= hhmm <= (6 * 60 + 30)


def load_neon_rows(
    project_id: str = NEON_PROJECT_ID,
    role_name: str = NEON_ROLE,
    branch: str = NEON_BRANCH,
) -> list[dict[str, Any]]:
    """Query settled official picks read-only via psycopg2 (never prints connection strings)."""
    if _neon_sleep_window_active():
        raise RuntimeError(
            "Refusing --live-neon query during Neon sleep window (02:30-06:30 America/Chicago)."
        )

    db_url = os.environ.get("NEON_RO_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not db_url:
        raise RuntimeError(
            f"Missing NEON_RO_DATABASE_URL or DATABASE_URL for {project_id}/{branch} ({role_name})."
        )

    import psycopg2  # noqa: PLC0415

    sql = (
        "SELECT p.id, p.\"pickType\"::text AS pick_type, "
        "(p.confidence / 100.0)::float AS p, "
        "p.result::text AS result, "
        "p.\"clvLockPrice\"::float AS lock_price, "
        "p.\"settledAt\"::text AS settled_at, "
        "p.\"modelVersion\" AS model_version "
        "FROM picks p "
        "JOIN pick_settlement_events e ON e.\"pickId\" = p.id "
        "WHERE p.\"isPublished\" = true "
        "AND p.tier = 'PREMIUM' "
        "AND p.\"pickGrade\" IN ('STRONG_PLAY', 'ELITE_PLAY') "
        "AND p.result IN ('WIN', 'LOSS', 'PUSH') "
        "AND p.confidence IS NOT NULL "
        "ORDER BY p.\"settledAt\" ASC NULLS LAST, p.id ASC;"
    )
    with psycopg2.connect(db_url) as conn, conn.cursor() as cur:
        cur.execute(sql)
        cols = [desc[0] for desc in cur.description]
        raw_rows = [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]
    return normalize_rows(raw_rows)


def _pava_blocks(points: Sequence[tuple[float, float, float]]) -> list[list[float]]:
    """Weighted stack-based Pool-Adjacent-Violators Algorithm.

    Each input point is (x, y_sum, weight). Returns blocks [y_sum, weight, x_min, x_max]
    guaranteed monotone non-decreasing in y_sum / weight.
    """
    blocks: list[list[float]] = []
    for x, y_sum, weight in points:
        if weight <= 0.0:
            continue
        blocks.append([float(y_sum), float(weight), float(x), float(x)])
        while (
            len(blocks) >= 2
            and (blocks[-2][0] / blocks[-2][1]) > (blocks[-1][0] / blocks[-1][1]) + 1e-12
        ):
            right = blocks.pop()
            left = blocks.pop()
            blocks.append([left[0] + right[0], left[1] + right[1], left[2], right[3]])
    return blocks


def fit_eb_pava_knots(
    train_xy: Sequence[tuple[float, int]],
    prior_strength: float = 20.0,
) -> list[dict[str, float | int]]:
    """Fit monotone PAVA + Empirical-Bayes Beta-Binomial shrinkage knots."""
    if not train_xy:
        return [
            {
                "x": 0.5,
                "calibrated_prob": 0.5,
                "support_n": 0,
                "support_wins": 0,
                "wilson_low": 0.0,
                "wilson_high": 1.0,
            }
        ]

    total_n = len(train_xy)
    total_wins = sum(y for _, y in train_xy)
    prior_mean = (total_wins + 1.0) / (total_n + 2.0)

    grouped: dict[float, list[int]] = defaultdict(lambda: [0, 0])
    for x, y in train_xy:
        key = round(float(x), 6)
        grouped[key][0] += int(y)
        grouped[key][1] += 1

    raw_pts = [(x, float(cnt[0]), float(cnt[1])) for x, cnt in sorted(grouped.items())]
    raw_blocks = _pava_blocks(raw_pts)

    shrunk_pts: list[tuple[float, float, float]] = []
    raw_support: list[tuple[int, int]] = []
    for y_sum, weight, x_min, _x_max in raw_blocks:
        shrunk_p = (y_sum + prior_strength * prior_mean) / (weight + prior_strength)
        eff_w = weight + prior_strength
        shrunk_pts.append((x_min, shrunk_p * eff_w, eff_w))
        raw_support.append((int(round(y_sum)), int(round(weight))))

    # Second stack-PAVA pass over shrunk blocks guarantees strict monotonicity
    # even when adjacent blocks have unequal sample sizes.
    final_blocks: list[list[Any]] = []
    for (x_min, y_eff, eff_w), (raw_w, raw_n) in zip(
        shrunk_pts, raw_support, strict=True
    ):
        final_blocks.append([y_eff, eff_w, x_min, raw_w, raw_n])
        while (
            len(final_blocks) >= 2
            and (final_blocks[-2][0] / final_blocks[-2][1])
            > (final_blocks[-1][0] / final_blocks[-1][1]) + 1e-12
        ):
            right = final_blocks.pop()
            left = final_blocks.pop()
            final_blocks.append(
                [
                    left[0] + right[0],
                    left[1] + right[1],
                    left[2],
                    left[3] + right[3],
                    left[4] + right[4],
                ]
            )

    knots: list[dict[str, float | int]] = []
    for y_eff, eff_w, x_min, raw_w, raw_n in final_blocks:
        prob = max(0.01, min(0.99, y_eff / eff_w))
        ci = wilson_interval(raw_w, raw_n)
        knots.append(
            {
                "x": round(x_min, 6),
                "calibrated_prob": round(prob, 6),
                "support_n": int(raw_n),
                "support_wins": int(raw_w),
                "wilson_low": round(ci[0], 6) if ci else 0.0,
                "wilson_high": round(ci[1], 6) if ci else 1.0,
            }
        )
    return knots


def predict_from_knots(knots: Sequence[dict[str, Any]], raw_p: float) -> float:
    """Evaluate a monotone step-function lookup table at raw_p."""
    if not knots:
        return 0.5
    out = float(knots[0]["calibrated_prob"])
    for knot in knots:
        if raw_p + 1e-12 >= float(knot["x"]):
            out = float(knot["calibrated_prob"])
        else:
            break
    return max(0.01, min(0.99, out))


def _band_for_score(
    score_100: float,
    bands: tuple[tuple[int, int, str], ...],
) -> str:
    if score_100 < bands[0][0]:
        return bands[0][2]
    for lo, hi, label in bands:
        if hi >= 100:
            if score_100 >= lo:
                return label
        elif lo <= score_100 < lo + (hi - lo + 1):
            return label
    return bands[-1][2]


def _compute_tier_rows(
    rows: Sequence[dict[str, Any]],
    bands: tuple[tuple[int, int, str], ...],
    min_bucket_n: int,
) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {label: [] for _, _, label in bands}
    for row in rows:
        label = _band_for_score(row["score_100"], bands)
        grouped[label].append(row)

    out: list[dict[str, Any]] = []
    for lo, hi, label in bands:
        sub = grouped[label]
        wins = sum(1 for r in sub if r["result"] == "WIN")
        losses = sum(1 for r in sub if r["result"] == "LOSS")
        pushes = sum(1 for r in sub if r["result"] == "PUSH")
        settled = wins + losses + pushes
        decided = wins + losses

        flat_units = wins * FLAT_110_WIN_UNIT - losses * 1.0
        actual_units = 0.0
        actual_priced = 0
        for r in sub:
            if r["lock_price"] is not None:
                prof = unit_profit(r["result"], r["lock_price"])
                if prof is not None:
                    actual_units += prof
                    actual_priced += 1

        decided_probs = [r["p"] for r in sub if r["y"] is not None]
        all_probs = [r["p"] for r in sub]
        empirical = (wins / decided) if decided > 0 else None
        expected_probs = decided_probs if decided > 0 else all_probs
        expected = (sum(expected_probs) / len(expected_probs)) if expected_probs else None
        gap = (empirical - expected) if (empirical is not None and expected is not None) else None
        ci = wilson_interval(wins, decided)
        z, pval = poisson_binomial_stats(decided_probs, wins)
        status = classify_tier_status(decided, gap, min_bucket_n=min_bucket_n)

        out.append(
            {
                "band": label,
                "min_score": lo,
                "max_score": hi,
                "n": settled,
                "wins": wins,
                "losses": losses,
                "pushes": pushes,
                "decided": decided,
                "units": {
                    "actual": round(actual_units, 2) if actual_priced > 0 else None,
                    "actual_priced_picks": actual_priced,
                    "flat_110": round(flat_units, 2),
                },
                "roi": {
                    "actual": round(actual_units / actual_priced, 4)
                    if actual_priced > 0
                    else None,
                    "flat_110": round(flat_units / decided, 4) if decided > 0 else None,
                },
                "empirical_hit_rate": round(empirical, 4) if empirical is not None else None,
                "expected_mean_confidence": round(expected, 4) if expected is not None else None,
                "calibration_gap": round(gap, 4) if gap is not None else None,
                "wilson_ci_95": (
                    {"low": round(ci[0], 4), "high": round(ci[1], 4)} if ci else None
                ),
                "poisson_binomial": {"z": round(z, 3), "p_value": round(pval, 8)},
                "status": status,
            }
        )
    return out


def _detect_inversions(tiers: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    populated = [t for t in tiers if t["decided"] >= 15 and t["empirical_hit_rate"] is not None]
    inversions: list[dict[str, Any]] = []
    for i in range(len(populated)):
        for j in range(i + 1, len(populated)):
            low_t = populated[i]
            high_t = populated[j]
            drop = float(low_t["empirical_hit_rate"]) - float(high_t["empirical_hit_rate"])
            if drop > 0.02:
                inversions.append(
                    {
                        "lower_band": low_t["band"],
                        "higher_band": high_t["band"],
                        "lower_hit_rate": low_t["empirical_hit_rate"],
                        "higher_hit_rate": high_t["empirical_hit_rate"],
                        "drop": round(drop, 4),
                    }
                )
    return inversions


def _walk_forward_oof_predictions(
    decided_rows: Sequence[dict[str, Any]],
    prior_strength: float,
) -> tuple[list[float], list[float], list[int]]:
    """Run strictly causal expanding-window OOF PAVA + EB calibration."""
    train_xy: list[tuple[float, int]] = []
    oof_probs: list[float] = []
    raw_probs: list[float] = []
    outcomes: list[int] = []

    for row in decided_rows:
        knots = fit_eb_pava_knots(train_xy, prior_strength=prior_strength)
        raw_p = float(row["p"])
        oof_p = predict_from_knots(knots, raw_p)
        y = int(row["y"])
        oof_probs.append(oof_p)
        raw_probs.append(raw_p)
        outcomes.append(y)
        train_xy.append((raw_p, y))

    return raw_probs, oof_probs, outcomes


def _oof_tier_summary(
    oof_probs: Sequence[float],
    outcomes: Sequence[int],
    min_bucket_n: int,
) -> dict[str, dict[str, Any]]:
    """Summarize walk-forward OOF performance across output conviction tiers."""
    summary: dict[str, dict[str, Any]] = {}
    for lo, hi, label in OOF_ECE_BINS:
        idx = [i for i, p in enumerate(oof_probs) if lo <= p < hi]
        decided = len(idx)
        wins = sum(outcomes[i] for i in idx)
        losses = decided - wins
        hit = (wins / decided) if decided > 0 else None
        mean_oof = (sum(oof_probs[i] for i in idx) / decided) if decided > 0 else None
        gap = (hit - mean_oof) if (hit is not None and mean_oof is not None) else None
        ci = wilson_interval(wins, decided)
        cert_80_plus = (
            lo >= 0.80
            and decided >= min_bucket_n
            and hit is not None
            and hit >= 0.78
            and ci is not None
            and ci[0] >= 0.70
        )
        summary[label] = {
            "band": label,
            "decided": decided,
            "wins": wins,
            "losses": losses,
            "empirical_hit_rate": round(hit, 4) if hit is not None else None,
            "mean_oof_prob": round(mean_oof, 4) if mean_oof is not None else None,
            "calibration_gap": round(gap, 4) if gap is not None else None,
            "wilson_ci_95": {"low": round(ci[0], 4), "high": round(ci[1], 4)} if ci else None,
            "status": classify_tier_status(decided, gap, min_bucket_n=min_bucket_n),
            "certified_80_plus": bool(cert_80_plus),
        }
    return summary


def _compute_group_error_metrics(
    probs: Sequence[float],
    outcomes: Sequence[int],
) -> dict[str, float | None]:
    n = len(outcomes)
    if n == 0:
        return {
            "brier": None,
            "ece": None,
            "max_bucket_gap": None,
            "max_bucket_gap_all_bins": None,
        }
    brier = sum((p - y) ** 2 for p, y in zip(probs, outcomes, strict=True)) / n
    ece = 0.0
    max_gap_all = 0.0
    max_gap_pop = 0.0
    has_pop = False
    for lo, hi, _ in OOF_ECE_BINS:
        idx = [i for i, p in enumerate(probs) if lo <= p < hi]
        if not idx:
            continue
        mp = sum(probs[i] for i in idx) / len(idx)
        my = sum(outcomes[i] for i in idx) / len(idx)
        gap = abs(mp - my)
        ece += (len(idx) / n) * gap
        max_gap_all = max(max_gap_all, gap)
        if len(idx) >= 15:
            has_pop = True
            max_gap_pop = max(max_gap_pop, gap)

    return {
        "brier": round(brier, 4),
        "ece": round(ece, 4),
        "max_bucket_gap": round(max_gap_pop if has_pop else max_gap_all, 4),
        "max_bucket_gap_all_bins": round(max_gap_all, 4),
    }


def _fit_single_market(
    market_key: str,
    rows: Sequence[dict[str, Any]],
    min_bucket_n: int,
    prior_strength: float,
) -> dict[str, Any]:
    wins = sum(1 for r in rows if r["result"] == "WIN")
    losses = sum(1 for r in rows if r["result"] == "LOSS")
    pushes = sum(1 for r in rows if r["result"] == "PUSH")
    settled = wins + losses + pushes
    decided = wins + losses

    tiers_5pt = _compute_tier_rows(rows, FIVE_PT_BANDS, min_bucket_n=min_bucket_n)
    tiers_10pt = _compute_tier_rows(rows, TEN_PT_BANDS, min_bucket_n=min_bucket_n)

    inversions_10pt = _detect_inversions(tiers_10pt)
    inversions_5pt = _detect_inversions(tiers_5pt)

    decided_rows = [r for r in rows if r["y"] is not None]
    raw_probs, oof_probs, outcomes = _walk_forward_oof_predictions(
        decided_rows, prior_strength=prior_strength
    )
    oof_tiers = _oof_tier_summary(oof_probs, outcomes, min_bucket_n=min_bucket_n)

    full_train = [(float(r["p"]), int(r["y"])) for r in decided_rows]
    lookup_table = fit_eb_pava_knots(full_train, prior_strength=prior_strength)
    max_lookup_prob = max((float(k["calibrated_prob"]) for k in lookup_table), default=0.5)
    max_lookup_int = min(99, max(1, int(round(max_lookup_prob * 100.0))))

    cert_90 = oof_tiers.get("90-100", {}).get("certified_80_plus", False)
    cert_80 = oof_tiers.get("80-89", {}).get("certified_80_plus", False)

    if decided < min_bucket_n:
        max_certified_tier_int = min(79, max_lookup_int) if decided > 0 else 50
    elif cert_90:
        max_certified_tier_int = max_lookup_int
    elif cert_80:
        max_certified_tier_int = min(89, max_lookup_int)
    else:
        max_certified_tier_int = min(79, max_lookup_int)

    flat_units = wins * FLAT_110_WIN_UNIT - losses * 1.0
    actual_units = 0.0
    actual_priced = 0
    for r in rows:
        if r["lock_price"] is not None:
            prof = unit_profit(r["result"], r["lock_price"])
            if prof is not None:
                actual_units += prof
                actual_priced += 1

    emp_hit = (wins / decided) if decided > 0 else None
    exp_mean = (sum(raw_probs) / decided) if decided > 0 else None
    overall_gap = (
        (emp_hit - exp_mean) if (emp_hit is not None and exp_mean is not None) else None
    )
    overall_ci = wilson_interval(wins, decided)
    overall_z, overall_pval = poisson_binomial_stats(raw_probs, wins)

    raw_err = _compute_group_error_metrics(raw_probs, outcomes)
    oof_err = _compute_group_error_metrics(oof_probs, outcomes)

    return {
        "market": market_key,
        "settled": settled,
        "decided": decided,
        "wlp": {"wins": wins, "losses": losses, "pushes": pushes, "settled": settled},
        "units": {
            "actual": round(actual_units, 2) if actual_priced > 0 else None,
            "actual_priced_picks": actual_priced,
            "flat_110": round(flat_units, 2),
        },
        "roi": {
            "actual": round(actual_units / actual_priced, 4) if actual_priced > 0 else None,
            "flat_110": round(flat_units / decided, 4) if decided > 0 else None,
        },
        "empirical_hit_rate": round(emp_hit, 4) if emp_hit is not None else None,
        "expected_mean_confidence": round(exp_mean, 4) if exp_mean is not None else None,
        "calibration_gap": round(overall_gap, 4) if overall_gap is not None else None,
        "wilson_ci_95": (
            {"low": round(overall_ci[0], 4), "high": round(overall_ci[1], 4)}
            if overall_ci
            else None
        ),
        "poisson_binomial": {"z": round(overall_z, 3), "p_value": round(overall_pval, 8)},
        "inversions_detected": bool(inversions_10pt or inversions_5pt),
        "inversions_10pt": inversions_10pt,
        "inversions_5pt": inversions_5pt,
        "tiers_5pt": tiers_5pt,
        "tiers_10pt": tiers_10pt,
        "oof_tiers": oof_tiers,
        "max_certified_tier_int": int(max_certified_tier_int),
        "certified_80_plus_any": bool(cert_80 or cert_90),
        "lookup_table": lookup_table,
        "metrics": {
            "raw_brier": raw_err["brier"],
            "oof_locked_brier": oof_err["brier"],
            "raw_ece": raw_err["ece"],
            "oof_locked_ece": oof_err["ece"],
            "raw_max_bucket_gap": raw_err["max_bucket_gap"],
            "oof_locked_max_bucket_gap": oof_err["max_bucket_gap"],
            "oof_locked_max_bucket_gap_all_bins": oof_err["max_bucket_gap_all_bins"],
        },
    }


def fit_market_calibration_lock(
    rows: Sequence[dict[str, Any]],
    min_bucket_n: int = 30,
    prior_strength: float = 20.0,
) -> dict[str, Any]:
    """Fit market-stratified walk-forward OOF PAVA + EB calibration lock artifact."""
    norm_rows = normalize_rows(rows)
    by_market: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in norm_rows:
        by_market[row["market"]].append(row)

    market_keys = list(PRIMARY_MARKETS)
    for extra_key in sorted(by_market.keys()):
        if extra_key not in market_keys and extra_key != "ALL":
            market_keys.append(extra_key)

    markets: dict[str, Any] = {}
    for mkt in market_keys:
        markets[mkt] = _fit_single_market(
            mkt,
            by_market.get(mkt, []),
            min_bucket_n=min_bucket_n,
            prior_strength=prior_strength,
        )
    markets["ALL"] = _fit_single_market(
        "ALL",
        norm_rows,
        min_bucket_n=min_bucket_n,
        prior_strength=prior_strength,
    )

    return {
        "schema": "gse.confidence_tier_calibration_lock.v1",
        "config": {
            "min_bucket_n": int(min_bucket_n),
            "prior_strength": float(prior_strength),
            "oof_80_plus_min_hit_rate": 0.78,
            "oof_80_plus_min_wilson_low": 0.70,
        },
        "population": {
            "settled": len(norm_rows),
            "decided": sum(1 for r in norm_rows if r["y"] is not None),
            "pregame_settled": sum(1 for r in norm_rows if not r["in_play"]),
            "in_play_settled": sum(1 for r in norm_rows if r["in_play"]),
        },
        "markets": markets,
    }


def calibrate_to_locked_tier(
    raw_score_0_100: float,
    market_type: str,
    lock_artifact: dict[str, Any],
) -> dict[str, Any]:
    """Map raw score (0-100) and market to a certified or capped conviction integer."""
    cfg = lock_artifact.get("config", {})
    min_bucket_n = int(cfg.get("min_bucket_n", 30))
    market = normalize_market(market_type)
    markets = lock_artifact.get("markets", {})
    mkt_entry = markets.get(market)

    clamped_score = max(0.0, min(100.0, float(raw_score_0_100)))
    raw_p = clamped_score / 100.0

    if not mkt_entry or int(mkt_entry.get("decided", 0)) == 0:
        return {
            "market": market,
            "raw_score_0_100": round(clamped_score, 2),
            "locked_hit_prob": 0.5,
            "display_conviction_int": 50,
            "tier_certified": False,
            "refusal_reason": f"{market} has 0 decided picks; high-conviction tiers blocked.",
        }

    lookup = mkt_entry.get("lookup_table", [])
    locked_prob = predict_from_knots(lookup, raw_p)
    candidate_int = max(1, min(99, int(round(locked_prob * 100.0))))
    oof_tiers = mkt_entry.get("oof_tiers", {})
    max_cert_int = int(mkt_entry.get("max_certified_tier_int", 79))

    if candidate_int >= 80:
        target_label = "90-100" if candidate_int >= 90 else "80-89"
        oof_info = oof_tiers.get(target_label, {})
        if oof_info.get("certified_80_plus"):
            return {
                "market": market,
                "raw_score_0_100": round(clamped_score, 2),
                "locked_hit_prob": round(locked_prob, 6),
                "display_conviction_int": candidate_int,
                "tier_certified": True,
                "refusal_reason": None,
            }

        # Check if 90-100 is uncertified while 80-89 cleared
        if candidate_int >= 90 and oof_tiers.get("80-89", {}).get("certified_80_plus"):
            capped_int = min(89, max_cert_int)
            return {
                "market": market,
                "raw_score_0_100": round(clamped_score, 2),
                "locked_hit_prob": round(locked_prob, 6),
                "display_conviction_int": capped_int,
                "tier_certified": False,
                "refusal_reason": (
                    f"{market} OOF tier 90-100 failed certification; capped at {capped_int}/100."
                ),
            }

        capped_int = min(candidate_int, 79, max_cert_int)
        d = int(oof_info.get("decided", 0))
        hr = oof_info.get("empirical_hit_rate")
        wl = (oof_info.get("wilson_ci_95") or {}).get("low")
        return {
            "market": market,
            "raw_score_0_100": round(clamped_score, 2),
            "locked_hit_prob": round(locked_prob, 6),
            "display_conviction_int": capped_int,
            "tier_certified": False,
            "refusal_reason": (
                f"{market} 80+ tier refused (decided={d}/{min_bucket_n}, "
                f"hit={hr}, wilson_low={wl}); capped at {capped_int}/100."
            ),
        }

    # Candidate is already < 80
    display_int = min(candidate_int, max_cert_int)
    if clamped_score >= 80.0:
        return {
            "market": market,
            "raw_score_0_100": round(clamped_score, 2),
            "locked_hit_prob": round(locked_prob, 6),
            "display_conviction_int": display_int,
            "tier_certified": False,
            "refusal_reason": (
                f"{market} raw {clamped_score:.0f}/100 compressed to {display_int}/100 "
                "under empirical ceiling."
            ),
        }

    if display_int < 50:
        band_label = "below-50"
    elif display_int < 60:
        band_label = "50-59"
    elif display_int < 70:
        band_label = "60-69"
    else:
        band_label = "70-79"
    band_info = oof_tiers.get(band_label, {})
    status = band_info.get("status", "INSUFFICIENT_SAMPLE")
    certified = status == "LOCKED_CALIBRATED"
    reason = None if certified else f"{market} tier {band_label} status={status}."

    return {
        "market": market,
        "raw_score_0_100": round(clamped_score, 2),
        "locked_hit_prob": round(locked_prob, 6),
        "display_conviction_int": display_int,
        "tier_certified": certified,
        "refusal_reason": reason,
    }


def compute_before_after_metrics(
    rows: Sequence[dict[str, Any]],
    lock_artifact: dict[str, Any],
) -> dict[str, Any]:
    """Compute raw vs strictly walk-forward OOF locked ECE, Brier, and max bucket gap."""
    cfg = lock_artifact.get("config", {})
    prior_strength = float(cfg.get("prior_strength", 20.0))
    norm_rows = normalize_rows(rows)
    decided_rows = [r for r in norm_rows if r["y"] is not None]

    by_market_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in decided_rows:
        by_market_rows[row["market"]].append(row)

    # Run causal market-stratified OOF in chronological order for overall summary
    strat_train: dict[str, list[tuple[float, int]]] = defaultdict(list)
    overall_raw_p: list[float] = []
    overall_oof_p: list[float] = []
    overall_y: list[int] = []
    for row in decided_rows:
        mkt = row["market"]
        raw_p = float(row["p"])
        y = int(row["y"])
        knots = fit_eb_pava_knots(strat_train[mkt], prior_strength=prior_strength)
        oof_p = predict_from_knots(knots, raw_p)
        overall_raw_p.append(raw_p)
        overall_oof_p.append(oof_p)
        overall_y.append(y)
        strat_train[mkt].append((raw_p, y))

    markets_out: dict[str, Any] = {}
    market_keys = sorted(set(PRIMARY_MARKETS) | set(by_market_rows.keys()))
    for mkt in market_keys:
        sub = by_market_rows.get(mkt, [])
        raw_p, oof_p, ys = _walk_forward_oof_predictions(sub, prior_strength=prior_strength)
        raw_m = _compute_group_error_metrics(raw_p, ys)
        oof_m = _compute_group_error_metrics(oof_p, ys)
        markets_out[mkt] = {
            "n_decided": len(ys),
            "raw_brier": raw_m["brier"],
            "oof_locked_brier": oof_m["brier"],
            "brier_delta": (
                round(float(oof_m["brier"]) - float(raw_m["brier"]), 4)
                if raw_m["brier"] is not None and oof_m["brier"] is not None
                else None
            ),
            "raw_ece": raw_m["ece"],
            "oof_locked_ece": oof_m["ece"],
            "ece_delta": (
                round(float(oof_m["ece"]) - float(raw_m["ece"]), 4)
                if raw_m["ece"] is not None and oof_m["ece"] is not None
                else None
            ),
            "raw_max_bucket_gap": raw_m["max_bucket_gap"],
            "oof_locked_max_bucket_gap": oof_m["max_bucket_gap"],
            "oof_locked_max_bucket_gap_all_bins": oof_m["max_bucket_gap_all_bins"],
        }

    # Pooled ALL view + market-stratified overall view
    all_raw_p, all_oof_p, all_y = _walk_forward_oof_predictions(
        decided_rows, prior_strength=prior_strength
    )
    all_raw_m = _compute_group_error_metrics(all_raw_p, all_y)
    all_oof_m = _compute_group_error_metrics(all_oof_p, all_y)
    markets_out["ALL"] = {
        "n_decided": len(all_y),
        "raw_brier": all_raw_m["brier"],
        "oof_locked_brier": all_oof_m["brier"],
        "brier_delta": (
            round(float(all_oof_m["brier"]) - float(all_raw_m["brier"]), 4)
            if all_raw_m["brier"] is not None and all_oof_m["brier"] is not None
            else None
        ),
        "raw_ece": all_raw_m["ece"],
        "oof_locked_ece": all_oof_m["ece"],
        "ece_delta": (
            round(float(all_oof_m["ece"]) - float(all_raw_m["ece"]), 4)
            if all_raw_m["ece"] is not None and all_oof_m["ece"] is not None
            else None
        ),
        "raw_max_bucket_gap": all_raw_m["max_bucket_gap"],
        "oof_locked_max_bucket_gap": all_oof_m["max_bucket_gap"],
        "oof_locked_max_bucket_gap_all_bins": all_oof_m["max_bucket_gap_all_bins"],
    }

    ov_raw_m = _compute_group_error_metrics(overall_raw_p, overall_y)
    ov_oof_m = _compute_group_error_metrics(overall_oof_p, overall_y)

    return {
        "overall": {
            "mode": "market_stratified_walk_forward_oof",
            "n_decided": len(overall_y),
            "raw_brier": ov_raw_m["brier"],
            "oof_locked_brier": ov_oof_m["brier"],
            "brier_delta": (
                round(float(ov_oof_m["brier"]) - float(ov_raw_m["brier"]), 4)
                if ov_raw_m["brier"] is not None and ov_oof_m["brier"] is not None
                else None
            ),
            "raw_ece": ov_raw_m["ece"],
            "oof_locked_ece": ov_oof_m["ece"],
            "ece_delta": (
                round(float(ov_oof_m["ece"]) - float(ov_raw_m["ece"]), 4)
                if ov_raw_m["ece"] is not None and ov_oof_m["ece"] is not None
                else None
            ),
            "raw_max_bucket_gap": ov_raw_m["max_bucket_gap"],
            "oof_locked_max_bucket_gap": ov_oof_m["max_bucket_gap"],
            "oof_locked_max_bucket_gap_all_bins": ov_oof_m["max_bucket_gap_all_bins"],
        },
        "markets": markets_out,
    }


def _attach_artifact_sha256(artifact: dict[str, Any]) -> None:
    """Compute canonical SHA-256 over the complete artifact excluding artifact_sha256."""
    artifact.pop("artifact_sha256", None)
    canonical = json.dumps(
        artifact, sort_keys=True, ensure_ascii=True, separators=(",", ":")
    ).encode("ascii")
    artifact["artifact_sha256"] = hashlib.sha256(canonical).hexdigest()


def build_lock_artifact(
    rows: Sequence[dict[str, Any]],
    min_bucket_n: int = 30,
    prior_strength: float = 20.0,
    source_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble deterministic lock artifact including before/after OOF metrics and sha256."""
    artifact = fit_market_calibration_lock(
        rows, min_bucket_n=min_bucket_n, prior_strength=prior_strength
    )
    before_after = compute_before_after_metrics(rows, artifact)
    artifact["before_after"] = before_after
    artifact["source"] = source_meta or {"transport": "in-memory"}
    _attach_artifact_sha256(artifact)
    return artifact


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for confidence-tier calibration lock generation."""
    parser = argparse.ArgumentParser(
        description="Confidence-tier record breakdown and walk-forward empirical lock."
    )
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Input settled picks CSV.")
    parser.add_argument(
        "--live-neon",
        action="store_true",
        help="Read settled picks from Neon via neon CLI (summer-brook-99380762, hermes_ro).",
    )
    parser.add_argument("--extra-json", type=Path, default=None, help="Optional extra JSON rows.")
    parser.add_argument(
        "--cli-ledger",
        type=Path,
        default=None,
        help="Optional reconciled CLI unified graded ledger JSON to attach as metadata.",
    )
    parser.add_argument("--min-bucket-n", type=int, default=30, help="Min decided n per bucket.")
    parser.add_argument("--prior-strength", type=float, default=20.0, help="EB prior strength.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output JSON artifact path.")
    args = parser.parse_args(argv)

    rows: list[dict[str, Any]] = []
    sources: list[str] = []

    if args.live_neon:
        neon_rows = load_neon_rows()
        rows.extend(neon_rows)
        sources.append(f"neon:{NEON_PROJECT_ID}:{NEON_ROLE}({len(neon_rows)})")
    else:
        if not args.csv.exists():
            print(f"Missing CSV input: {args.csv}", file=sys.stderr)
            return 2
        csv_rows = load_csv_rows(args.csv)
        rows.extend(csv_rows)
        try:
            rel_csv = args.csv.resolve().relative_to(REPO_ROOT).as_posix()
        except ValueError:
            rel_csv = args.csv.name
        sources.append(f"csv:{rel_csv}({len(csv_rows)})")

    if args.extra_json is not None:
        if not args.extra_json.exists():
            print(f"Missing extra JSON input: {args.extra_json}", file=sys.stderr)
            return 2
        extra_rows = load_extra_json_rows(args.extra_json)
        if (
            rows
            and extra_rows
            and (
                not all(r.get("_ts") is not None for r in rows)
                or not all(r.get("_ts") is not None for r in extra_rows)
            )
        ):
            print(
                "Mixed calibration inputs require timestamps on every row to verify chronology.",
                file=sys.stderr,
            )
            return 2
        seen_by_id: dict[str, dict[str, Any]] = {
            str(r["id"]): r for r in rows if r.get("_has_explicit_id")
        }
        added_extra = 0
        for er in extra_rows:
            if er.get("_has_explicit_id"):
                rid = str(er["id"])
                existing = seen_by_id.get(rid)
                if existing is not None:
                    if existing["result"] != er["result"]:
                        print(
                            f"Conflicting duplicate pick id {rid}: "
                            f"{existing['result']} vs {er['result']}",
                            file=sys.stderr,
                        )
                        return 2
                    continue
                seen_by_id[rid] = er
            rows.append(er)
            added_extra += 1
        if rows and all(r.get("_ts") is not None for r in rows):
            indexed_rows = [(idx, r) for idx, r in enumerate(rows)]
            indexed_rows.sort(key=lambda item: (float(item[1]["_ts"]), item[0]))
            rows = [r for _, r in indexed_rows]
        sources.append(f"json:{args.extra_json.name}({added_extra})")

    if not rows:
        print("No usable settled rows loaded.", file=sys.stderr)
        return 2

    artifact = build_lock_artifact(
        rows,
        min_bucket_n=args.min_bucket_n,
        prior_strength=args.prior_strength,
        source_meta={"inputs": sources, "chronological_order": "ascending_walk_forward"},
    )

    cli_ledger_path = args.cli_ledger
    if cli_ledger_path is None and args.live_neon:
        candidate_cli = REPO_ROOT / "data" / "calibration" / "cli_unified_graded_ledger_2026.json"
        if candidate_cli.exists():
            cli_ledger_path = candidate_cli
    if cli_ledger_path is not None:
        if not cli_ledger_path.exists():
            print(f"Missing CLI ledger JSON input: {cli_ledger_path}", file=sys.stderr)
            return 2
        cli_payload = json.loads(cli_ledger_path.read_text(encoding="ascii"))
        artifact["cli_unified_summary"] = {
            "schema": cli_payload.get("schema"),
            "generated_at_utc": cli_payload.get("generated_at_utc"),
            "all_cli_graded": cli_payload.get("all_cli_graded"),
            "official_staked_only": cli_payload.get("official_staked_only"),
            "newly_graded_w12_sun_and_w13_tnf_summary": (
                cli_payload.get("newly_graded_w12_sun_and_w13_tnf") or {}
            ).get("summary"),
            "artifact_sha256": cli_payload.get("artifact_sha256"),
        }
        _attach_artifact_sha256(artifact)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(artifact, indent=2, ensure_ascii=True) + "\n"
    args.out.write_text(rendered, encoding="ascii", newline="\n")

    ov = artifact["before_after"]["overall"]
    print(
        f"[confidence-tier-lock] wrote {args.out} "
        f"(n={ov['n_decided']}, raw_brier={ov['raw_brier']} -> oof_brier={ov['oof_locked_brier']}, "
        f"raw_ece={ov['raw_ece']} -> oof_ece={ov['oof_locked_ece']}, "
        f"sha256={artifact['artifact_sha256'][:12]})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
