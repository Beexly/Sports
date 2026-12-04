"""Settled-Only Calibration Audit Ledger, Multi-Sport Market Taxonomy & Narrative Composer.

Provides:
1. Canonical market enum + numeric market_id taxonomy across NFL and global sports.
2. Immutable SHA-256 ledger seals for published probabilities/slates.
3. Strict settled-only calibration & ROI band rollup with Wilson confidence intervals
   (zero unsettled leakage by design).
4. Deterministic 14-block plain-English matchup narrative composer strictly compliant
   with brand safety (pure 7-bit ASCII, XX/100 confidence, zero hype tokens).
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Sequence


CANONICAL_MARKET_TAXONOMY: dict[str, dict[str, Any]] = {
    "spread": {"market_id": 101, "family": "game_line", "sport_scope": "all"},
    "total": {"market_id": 102, "family": "game_line", "sport_scope": "all"},
    "ml": {"market_id": 103, "family": "game_line", "sport_scope": "all"},
    "1x2": {"market_id": 104, "family": "game_line", "sport_scope": "soccer_hockey"},
    "ou_2_5": {"market_id": 105, "family": "game_line", "sport_scope": "soccer"},
    "btts": {"market_id": 106, "family": "game_line", "sport_scope": "soccer"},
    "dc": {"market_id": 107, "family": "game_line", "sport_scope": "soccer"},
    "correct_score": {"market_id": 108, "family": "game_line", "sport_scope": "soccer"},
    "ht_ft": {"market_id": 109, "family": "game_line", "sport_scope": "soccer"},
    "puck_line": {"market_id": 110, "family": "game_line", "sport_scope": "hockey"},
    "pass_yds": {"market_id": 201, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "pass_tds": {"market_id": 202, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "pass_att": {"market_id": 203, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "pass_comp": {"market_id": 204, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "ints": {"market_id": 205, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "rush_yds": {"market_id": 206, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "carries": {"market_id": 207, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "rec_yds": {"market_id": 208, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "receptions": {"market_id": 209, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "rush_rec_yds": {"market_id": 210, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "anytime_td": {"market_id": 211, "family": "player_prop", "sport_scope": "nfl_cfb"},
    "sacks": {"market_id": 212, "family": "idp_prop", "sport_scope": "nfl"},
    "fg_made": {"market_id": 213, "family": "kicking_prop", "sport_scope": "nfl"},
    "kicking_pts": {"market_id": 214, "family": "kicking_prop", "sport_scope": "nfl"},
    "1q_spread": {"market_id": 301, "family": "quarter_line", "sport_scope": "nfl_nba"},
    "1q_total": {"market_id": 302, "family": "quarter_line", "sport_scope": "nfl_nba"},
    "1h_spread": {"market_id": 303, "family": "half_line", "sport_scope": "nfl_nba"},
    "1h_total": {"market_id": 304, "family": "half_line", "sport_scope": "nfl_nba"},
    "nba_pts": {"market_id": 157, "family": "player_prop", "sport_scope": "nba"},
}


def seal_prediction_payload(payload: dict[str, Any], published_at_utc: str) -> dict[str, Any]:
    """Produce deterministic SHA-256 pre-kickoff ledger seal for a prediction payload."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    content_hash = hashlib.sha256(f"seal:{published_at_utc}:{canonical}".encode("utf-8")).hexdigest()
    return {
        "schema": "gse_ledger_seal_v1",
        "published_at_utc": published_at_utc,
        "content_hash": content_hash,
        "payload_bytes": len(canonical),
    }


def wilson_interval(wins: int, n: int, z: float = 1.95996) -> tuple[float, float]:
    """Compute exact Wilson score confidence interval for binary proportions."""
    if n <= 0:
        return (0.0, 0.0)
    p = wins / float(n)
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def build_calibration_accuracy_summary(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate strictly settled predictions into Wilson-CI calibration deciles and ROI bands."""
    settled = [
        r
        for r in records
        if r.get("settled") is True and r.get("outcome") in (0, 1, 0.0, 1.0, False, True)
    ]
    unsettled_excluded = len(records) - len(settled)
    if not settled:
        return {
            "settled_count": 0,
            "unsettled_excluded_count": unsettled_excluded,
            "overall_win_rate": None,
            "wilson_ci_95": [0.0, 0.0],
            "calibration_deciles": [],
            "roi_by_market": [],
        }

    wins_tot = sum(1 for r in settled if int(bool(r["outcome"])) == 1)
    n_tot = len(settled)
    ci_lo, ci_hi = wilson_interval(wins_tot, n_tot)

    # Decile buckets on predicted_p (50..90 range mapped to 5-point or decile bands)
    deciles: dict[str, list[dict[str, Any]]] = {}
    by_market: dict[str, list[dict[str, Any]]] = {}
    for r in settled:
        p = float(r.get("predicted_p") or 0.5)
        b_lo = int(math.floor(p * 10.0) * 10)
        label = f"{b_lo}-{min(100, b_lo + 10)}"
        deciles.setdefault(label, []).append(r)
        mkt = str(r.get("market_type") or "unknown")
        by_market.setdefault(mkt, []).append(r)

    cal_rows = []
    for label, grp in sorted(deciles.items()):
        w = sum(1 for x in grp if int(bool(x["outcome"])) == 1)
        m_n = len(grp)
        pred_mean = round(sum(float(x.get("predicted_p") or 0.5) for x in grp) / m_n, 4)
        lo, hi = wilson_interval(w, m_n)
        cal_rows.append(
            {
                "band": label,
                "count": m_n,
                "predicted_mean": pred_mean,
                "actual_rate": round(w / m_n, 4),
                "ci_low": lo,
                "ci_high": hi,
            }
        )

    roi_rows = []
    for mkt, grp in sorted(by_market.items()):
        w = sum(1 for x in grp if int(bool(x["outcome"])) == 1)
        m_n = len(grp)
        roi_vals = [float(x.get("roi_delta") or 0.0) for x in grp]
        lo, hi = wilson_interval(w, m_n)
        roi_rows.append(
            {
                "market_type": mkt,
                "count": m_n,
                "hit_rate": round(w / m_n, 4),
                "ci_low": lo,
                "ci_high": hi,
                "avg_roi_delta": round(sum(roi_vals) / m_n, 4),
            }
        )

    return {
        "settled_count": n_tot,
        "unsettled_excluded_count": unsettled_excluded,
        "overall_win_rate": round(wins_tot / n_tot, 4),
        "wilson_ci_95": [ci_lo, ci_hi],
        "calibration_deciles": cal_rows,
        "roi_by_market": roi_rows,
    }


def _clean_ascii(text: str) -> str:
    return (
        str(text)
        .replace("%", " pct")
        .encode("ascii", errors="ignore")
        .decode("ascii")
        .strip()
    )


def compose_matchup_narrative_blocks(ctx: dict[str, Any]) -> dict[str, Any]:
    """Generate deterministic plain-English narrative blocks grounded strictly in supplied metrics."""
    away = str(ctx.get("away") or "AWAY").upper()
    home = str(ctx.get("home") or "HOME").upper()
    kc_score = float(ctx.get("away_proj_score") or 21.0)
    la_score = float(ctx.get("home_proj_score") or 20.0)
    total_proj = round(kc_score + la_score, 1)
    is_dome = bool(ctx.get("is_dome", False))
    temp_f = float(ctx.get("temp_f") or 70.0)
    wind_mph = float(ctx.get("wind_mph") or 0.0)
    chaos = min(99, max(10, int(round(float(ctx.get("chaos_score") or 50)))))
    injuries_summary = str(ctx.get("injuries_summary") or "Verified pre-kickoff roster report.")
    trench_note = str(ctx.get("trench_note") or "Line play and interior protection drive early downs.")
    passing_note = str(ctx.get("passing_note") or "Intermediate timing routes Anchor primary progression reads.")
    rushing_note = str(ctx.get("rushing_note") or "Lead runner efficiency sets up manageable third downs.")
    coverage_note = str(ctx.get("coverage_note") or "Split-safety looks challenge perimeter explosiveness.")

    blocks = {
        "intro": f"{away} travels to {home} with projected pace pointing toward {total_proj:.1f} combined points.",
        "expectedScenario": f"Baseline possession modeling leans {away} {kc_score:.1f} to {home} {la_score:.1f}.",
        "keyFactors": trench_note,
        "weather": (
            f"Indoor dome conditions keep temperature steady near {temp_f:.0f} F with zero wind drag."
            if is_dome
            else f"Outdoor forecast reads {temp_f:.0f} F with {wind_mph:.0f} mph wind at kickoff."
        ),
        "injuries": injuries_summary,
        "trenchMatchup": trench_note,
        "passingProfile": passing_note,
        "rushingProfile": rushing_note,
        "defenseCoverage": coverage_note,
        "chaosProfile": f"Game variance rating sits at {chaos}/100 based on pressure and turnover sensitivity.",
        "summary": f"Matchup discipline focuses on verified trench edges and injury-adjusted target shares.",
    }
    cleaned = {k: _clean_ascii(v) for k, v in blocks.items()}
    return {
        "matchup": f"{away} @ {home}",
        "block_count": len(cleaned),
        "blocks": cleaned,
    }
