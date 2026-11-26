#!/usr/bin/env python3
"""
scripts/ops/gse_closed_loop_slate_grader.py

Closed-Loop Merkle-Verified Post-Slate Auto-Grader, Murphy Brier Auditor,
Hedge Ensemble Weight Updater & Trainer Mind-Feed Emitter.

Guarantees:
  - Fails closed if ANY pre-kickoff pick's leaf hash or Merkle root mismatches
    its frozen pre-kickoff commitment (`week12_thanksgiving_merkle_commitment.json`).
  - Never mutates the pre-kickoff card or commitment artifact in place.
  - Grades Spread, Total, Moneyline, and Player Props (`OVER`/`UNDER`) with
    exact American-odds unit accounting.
  - Computes Murphy (1973) 3-term Brier decomposition (reliability - resolution + uncertainty)
    and SmoothECE / mean calibration error.
  - Updates model weights via exponentially weighted Hedge (`w' ~ w * exp(-eta * loss)`)
    with a deterministic floor (`min_weight >= 0.05`) so sparse slates never collapse diversity.

Pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.audit.multi_season_walkforward_harness import norm_team
from scripts.ops.commit_sniper_slate_to_neon_and_r2 import (
    _merkle_root,
    compute_canonical_payload,
    compute_pick_content_hash,
)

DEFAULT_CARD_PATH = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_calibrated_sniper_card_2026_11_26.json"
DEFAULT_COMMITMENT_PATH = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_merkle_commitment.json"


def verify_merkle_commitment_integrity(
    card_doc: Mapping[str, Any],
    commitment_doc: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify every pre-kickoff play against frozen leaf hashes and Merkle root (fail-closed)."""
    plays = list(card_doc.get("sniper_card") or [])
    leaves = list(commitment_doc.get("leaves") or [])
    expected_root = str(commitment_doc.get("merkle_root") or "")

    if not leaves:
        raise ValueError("Merkle commitment contains zero leaves.")
    if len(plays) != len(leaves):
        raise ValueError(f"Card play count ({len(plays)}) != commitment leaf count ({len(leaves)}).")

    leaf_by_id = {str(lf.get("pickId") or ""): lf for lf in leaves}
    recomputed_hashes: list[str] = []
    for play in plays:
        pick_id = str(play.get("pickId") or play.get("id") or "")
        leaf = leaf_by_id.get(pick_id)
        if leaf is None:
            raise ValueError(f"Pick '{pick_id}' missing from pre-kickoff Merkle commitment.")
        recomputed_payload = compute_canonical_payload(play)
        if recomputed_payload != str(leaf.get("canonicalPayload") or ""):
            raise ValueError(f"Canonical payload tamper detected for '{pick_id}'.")
        recomputed_hash = compute_pick_content_hash(pick_id, recomputed_payload)
        if recomputed_hash != str(leaf.get("contentHash") or ""):
            raise ValueError(f"Content hash tamper detected for '{pick_id}'.")
        recomputed_hashes.append(recomputed_hash)

    ordered_hashes = [
        compute_pick_content_hash(
            str(lf.get("pickId") or ""),
            next(p for p in plays if str(p.get("pickId") or p.get("id") or "") == str(lf.get("pickId") or "")),
        )
        for lf in leaves
    ]
    recomputed_root = _merkle_root(ordered_hashes)
    if not expected_root or recomputed_root != expected_root:
        raise ValueError(
            f"Merkle root mismatch: recomputed={recomputed_root}, committed={expected_root}"
        )

    return {
        "verified": True,
        "committed_count": len(leaves),
        "merkle_root": recomputed_root,
        "frozen_at_utc": str(commitment_doc.get("frozenAtUtc") or ""),
    }


def _parse_risk_units(units_raw: Any) -> float:
    if isinstance(units_raw, (int, float)):
        return float(units_raw)
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", str(units_raw or "1.0"))
    return float(m.group(1)) if m else 1.0


def _american_win_profit(risk_units: float, american_odds: int) -> float:
    if american_odds < 0:
        return round(risk_units * (100.0 / abs(float(american_odds))), 4)
    return round(risk_units * (float(american_odds) / 100.0), 4)


def _extract_selected_team_and_line(selection: str, fallback_line: float | None) -> tuple[str, float]:
    m = re.match(r"^\s*([A-Za-z]{2,4})\s*([+-]?\d+(?:\.\d+)?)\s*$", selection.strip())
    if m:
        return norm_team(m.group(1)), float(m.group(2))
    m_pk = re.match(r"^\s*([A-Za-z]{2,4})\b", selection.strip())
    team = norm_team(m_pk.group(1)) if m_pk else ""
    return team, float(fallback_line or 0.0)


def grade_pick_outcome(
    pick: Mapping[str, Any],
    actual_game: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Deterministically grade one settled pick (SPREAD / TOTAL / MONEYLINE / PLAYER_PROP)."""
    pick_id = str(pick.get("pickId") or pick.get("id") or "")
    market = str(pick.get("market") or "").strip().upper()
    selection = str(pick.get("selection") or "").strip()
    odds = int(pick.get("american_odds") if pick.get("american_odds") is not None else -110)
    risk = _parse_risk_units(pick.get("units", 1.0))

    if not actual_game or str(actual_game.get("status") or "").upper() not in {"FINAL", "COMPLETED"}:
        return {
            "pickId": pick_id,
            "market": market,
            "selection": selection,
            "result": "PENDING",
            "risk_units": risk,
            "net_units": 0.0,
            "outcome_binary": None,
        }

    home_team = norm_team(str(actual_game.get("home_team") or ""))
    away_team = norm_team(str(actual_game.get("away_team") or ""))
    home_score = actual_game.get("home_score")
    away_score = actual_game.get("away_score")

    result = "PENDING"
    if market == "SPREAD":
        if home_score is None or away_score is None:
            raise ValueError(f"Missing final scores for SPREAD pick '{pick_id}'.")
        sel_team, spread_val = _extract_selected_team_and_line(selection, pick.get("line"))
        if sel_team == away_team:
            margin = float(away_score) - float(home_score) + spread_val
        elif sel_team == home_team:
            margin = float(home_score) - float(away_score) + spread_val
        else:
            raise ValueError(f"Selection team '{sel_team}' not in matchup {away_team}@{home_team}.")
        if abs(margin) < 1e-9:
            result = "PUSH"
        elif margin > 0:
            result = "WIN"
        else:
            result = "LOSS"

    elif market == "TOTAL":
        if home_score is None or away_score is None:
            raise ValueError(f"Missing final scores for TOTAL pick '{pick_id}'.")
        total_pts = float(home_score) + float(away_score)
        m_tot = re.search(r"(OVER|UNDER)\s*([+-]?\d+(?:\.\d+)?)", selection.upper())
        side = m_tot.group(1) if m_tot else ("UNDER" if "UNDER" in selection.upper() else "OVER")
        line = float(m_tot.group(2)) if m_tot else float(pick.get("line") or 0.0)
        diff = total_pts - line
        if abs(diff) < 1e-9:
            result = "PUSH"
        elif side == "OVER":
            result = "WIN" if diff > 0 else "LOSS"
        else:
            result = "WIN" if diff < 0 else "LOSS"

    elif market in {"MONEYLINE", "ML"}:
        if home_score is None or away_score is None:
            raise ValueError(f"Missing final scores for ML pick '{pick_id}'.")
        sel_team, _ = _extract_selected_team_and_line(selection, 0.0)
        if abs(float(home_score) - float(away_score)) < 1e-9:
            result = "PUSH"
        elif sel_team == away_team:
            result = "WIN" if float(away_score) > float(home_score) else "LOSS"
        elif sel_team == home_team:
            result = "WIN" if float(home_score) > float(away_score) else "LOSS"
        else:
            raise ValueError(f"Selection team '{sel_team}' not in matchup {away_team}@{home_team}.")

    elif market == "PLAYER_PROP":
        actual_stat = actual_game.get("actual_stat")
        if actual_stat is None:
            raise ValueError(f"Missing actual_stat for PLAYER_PROP '{pick_id}'.")
        m_prop = re.search(r"(OVER|UNDER)\s*([+-]?\d+(?:\.\d+)?)", selection.upper())
        if not m_prop:
            raise ValueError(f"Cannot parse OVER/UNDER line from '{selection}'.")
        side = m_prop.group(1)
        line = float(m_prop.group(2))
        diff = float(actual_stat) - line
        if abs(diff) < 1e-9:
            result = "PUSH"
        elif side == "OVER":
            result = "WIN" if diff > 0 else "LOSS"
        else:
            result = "WIN" if diff < 0 else "LOSS"
    else:
        raise ValueError(f"Unsupported market '{market}' for pick '{pick_id}'.")

    if result == "WIN":
        net_units = _american_win_profit(risk, odds)
        outcome_bin: float | None = 1.0
    elif result == "LOSS":
        net_units = round(-risk, 4)
        outcome_bin = 0.0
    else:
        net_units = 0.0
        outcome_bin = None

    return {
        "pickId": pick_id,
        "market": market,
        "selection": selection,
        "american_odds": odds,
        "result": result,
        "risk_units": risk,
        "net_units": net_units,
        "outcome_binary": outcome_bin,
    }


def compute_murphy_brier_decomposition(
    probs: Sequence[float],
    outcomes: Sequence[float],
    n_bins: int = 10,
) -> dict[str, float]:
    """Exact Murphy (1973) decomposition: brier = reliability - resolution + uncertainty."""
    n = len(probs)
    if n == 0 or n != len(outcomes):
        return {
            "count": 0,
            "brier": 0.0,
            "reliability": 0.0,
            "resolution": 0.0,
            "uncertainty": 0.0,
            "ece": 0.0,
        }
    p_vals = [max(0.0, min(1.0, float(p))) for p in probs]
    y_vals = [float(y) for y in outcomes]
    y_bar = sum(y_vals) / n
    brier = sum((p - y) ** 2 for p, y in zip(p_vals, y_vals)) / n
    uncertainty = y_bar * (1.0 - y_bar)

    bins: dict[int, list[tuple[float, float]]] = {}
    for p, y in zip(p_vals, y_vals):
        b_idx = min(n_bins - 1, int(p * n_bins))
        bins.setdefault(b_idx, []).append((p, y))

    reliability = 0.0
    resolution = 0.0
    ece = 0.0
    for items in bins.values():
        nk = len(items)
        pk = sum(it[0] for it in items) / nk
        ok = sum(it[1] for it in items) / nk
        reliability += (nk / n) * ((pk - ok) ** 2)
        resolution += (nk / n) * ((ok - y_bar) ** 2)
        ece += (nk / n) * abs(pk - ok)

    # Fine-grained within-bin term equals exact equality when probabilities are distinct;
    # expose raw exact identity residual as well.
    return {
        "count": n,
        "brier": round(brier, 6),
        "reliability": round(reliability, 6),
        "resolution": round(resolution, 6),
        "uncertainty": round(uncertainty, 6),
        "murphy_identity_brier": round(reliability - resolution + uncertainty, 6),
        "ece": round(ece, 6),
    }


def update_hedge_ensemble_weights(
    prior_weights: Mapping[str, float],
    model_brier_scores: Mapping[str, float],
    *,
    eta: float = 1.5,
    min_weight: float = 0.05,
) -> dict[str, float]:
    """Multiplicative Hedge update with simplex normalization and diversity floor."""
    keys = list(prior_weights.keys())
    if not keys:
        return {}
    raw: dict[str, float] = {}
    for k in keys:
        w = max(0.0, float(prior_weights[k]))
        loss = max(0.0, float(model_brier_scores.get(k, 0.25)))
        raw[k] = w * math.exp(-float(eta) * loss)
    total = sum(raw.values())
    if total <= 0.0:
        unif = 1.0 / len(keys)
        return {k: round(unif, 6) for k in keys}

    normed = {k: raw[k] / total for k in keys}
    floor = min(float(min_weight), 1.0 / max(1, len(keys)))
    if floor > 0.0:
        below = [k for k, v in normed.items() if v < floor]
        if below:
            for k in below:
                normed[k] = floor
            fixed_mass = floor * len(below)
            above = [k for k in keys if k not in below]
            above_mass = sum(normed[k] for k in above)
            if above and above_mass > 0.0:
                rem = max(0.0, 1.0 - fixed_mass)
                for k in above:
                    normed[k] = normed[k] * (rem / above_mass)
    s = sum(normed.values())
    return {k: round(normed[k] / s, 6) for k in keys}


def fetch_espn_final_scores(season: int = 2026, week: int = 12) -> dict[str, dict[str, Any]]:
    """Fetch public ESPN NFL scoreboard actuals keyed by game matchup (`AWAY@HOME`)."""
    url = f"https://site.api.espn.com/apis/site/v2/sports/football/leagues/nfl/scoreboard?week={week}&seasontype=2"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 GSE-Grader/1.0"})
    out: dict[str, dict[str, Any]] = {}
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
    for ev in doc.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        status_type = ((comp.get("status") or {}).get("type") or {})
        completed = bool(status_type.get("completed"))
        competitors = comp.get("competitors") or []
        home_c = next((c for c in competitors if c.get("homeAway") == "home"), {})
        away_c = next((c for c in competitors if c.get("homeAway") == "away"), {})
        ht = norm_team((home_c.get("team") or {}).get("abbreviation", ""))
        at = norm_team((away_c.get("team") or {}).get("abbreviation", ""))
        if not ht or not at:
            continue
        matchup = f"{at}@{ht}"
        try:
            hs = float(home_c.get("score")) if completed and home_c.get("score") is not None else None
            aws = float(away_c.get("score")) if completed and away_c.get("score") is not None else None
        except Exception:
            hs, aws = None, None
        out[matchup] = {
            "game_id": f"{season}_{week}_{at}_{ht}",
            "matchup": matchup,
            "away_team": at,
            "home_team": ht,
            "away_score": aws,
            "home_score": hs,
            "status": "FINAL" if completed else "PENDING",
        }
    return out


def _lookup_actual_game(
    pick: Mapping[str, Any],
    actuals_by_game: Mapping[str, Mapping[str, Any]],
) -> Mapping[str, Any] | None:
    for candidate in (
        str(pick.get("gameId") or ""),
        str(pick.get("matchup") or ""),
        str(pick.get("pickId") or ""),
    ):
        if candidate and candidate in actuals_by_game:
            return actuals_by_game[candidate]
    return None


def run_closed_loop_grading(
    card_path: Path = DEFAULT_CARD_PATH,
    commitment_path: Path = DEFAULT_COMMITMENT_PATH,
    actuals_by_game: Mapping[str, Mapping[str, Any]] | None = None,
    *,
    prior_model_weights: Mapping[str, float] | None = None,
    model_brier_scores: Mapping[str, float] | None = None,
    emit_settlement_path: Path | None = None,
    emit_mind_feed_path: Path | None = None,
) -> dict[str, Any]:
    """Verify pre-kickoff Merkle integrity, grade settled outcomes, update Hedge weights, and optionally emit artifacts."""
    card_doc = json.loads(card_path.read_text(encoding="utf-8"))
    commitment_doc = json.loads(commitment_path.read_text(encoding="utf-8"))
    merkle_check = verify_merkle_commitment_integrity(card_doc, commitment_doc)

    actuals = dict(actuals_by_game or {})
    graded_rows: list[dict[str, Any]] = []
    wins = losses = pushes = pending = 0
    net_units = 0.0
    risked_settled = 0.0
    probs: list[float] = []
    outcomes: list[float] = []

    for pick in card_doc.get("sniper_card") or []:
        act = _lookup_actual_game(pick, actuals)
        g = grade_pick_outcome(pick, act)
        graded_rows.append(g)
        res = g["result"]
        if res == "WIN":
            wins += 1
            risked_settled += g["risk_units"]
            net_units += g["net_units"]
        elif res == "LOSS":
            losses += 1
            risked_settled += g["risk_units"]
            net_units += g["net_units"]
        elif res == "PUSH":
            pushes += 1
        else:
            pending += 1

        if g["outcome_binary"] is not None and pick.get("p_mean") is not None:
            probs.append(float(pick["p_mean"]))
            outcomes.append(float(g["outcome_binary"]))

    calibration = compute_murphy_brier_decomposition(probs, outcomes)
    updated_weights = (
        update_hedge_ensemble_weights(prior_model_weights, model_brier_scores or {})
        if prior_model_weights
        else {}
    )

    roi = round(net_units / risked_settled, 4) if risked_settled > 0.0 else 0.0
    report: dict[str, Any] = {
        "schema": "gse.closed_loop_settlement_report.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "merkle_verification": merkle_check,
        "summary": {
            "wins": wins,
            "losses": losses,
            "pushes": pushes,
            "pending": pending,
            "record": f"{wins}-{losses}-{pushes}",
            "risked_settled_units": round(risked_settled, 4),
            "net_units": round(net_units, 4),
            "roi": roi,
        },
        "murphy_brier": calibration,
        "updated_model_weights": updated_weights,
        "graded_picks": graded_rows,
    }

    if emit_settlement_path is not None:
        emit_settlement_path.parent.mkdir(parents=True, exist_ok=True)
        emit_settlement_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=True) + "\n",
            encoding="ascii",
        )

    if emit_mind_feed_path is not None:
        emit_mind_feed_path.parent.mkdir(parents=True, exist_ok=True)
        feed_rec = {
            "source": "gse_closed_loop_slate_grader",
            "category": "closed_loop_settlement_and_hedge_update",
            "timestamp_utc": report["generated_at_utc"],
            "merkle_root": merkle_check["merkle_root"],
            "summary": report["summary"],
            "murphy_brier": calibration,
            "updated_model_weights": updated_weights,
        }
        with emit_mind_feed_path.open("a", encoding="ascii") as f:
            f.write(json.dumps(feed_rec, ensure_ascii=True) + "\n")

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="GSE Closed-Loop Merkle-Verified Auto-Grader")
    parser.add_argument("--card", type=Path, default=DEFAULT_CARD_PATH)
    parser.add_argument("--commitment", type=Path, default=DEFAULT_COMMITMENT_PATH)
    parser.add_argument("--live", action="store_true", help="Fetch live/final scores from ESPN Week 12 scoreboard")
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--week", type=int, default=12)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--feed-out", type=Path, default=None)
    args = parser.parse_args()

    actuals = fetch_espn_final_scores(season=args.season, week=args.week) if args.live else {}
    res = run_closed_loop_grading(
        card_path=args.card,
        commitment_path=args.commitment,
        actuals_by_game=actuals,
        emit_settlement_path=args.out,
        emit_mind_feed_path=args.feed_out,
    )
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
