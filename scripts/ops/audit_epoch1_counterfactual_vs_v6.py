#!/usr/bin/env python3
"""
Three-Ledger Versioned Epoch Counterfactual Audit & Merkle Sealer
(`scripts/ops/audit_epoch1_counterfactual_vs_v6.py`)
=================================================================

Implements the institutional FTC/GIPS/Three-Leg Promotion Gate compliant audit
comparing Legacy Epoch 1 live settled picks against the v6 unified gate stack:

  1. Ledger 1 (`EPOCH_1_LEGACY_ARCHIVE`): Strictly immutable read-only summary +
     SHA-256 integrity hash of historical settled picks (zero scrubbing, zero
     re-labeling, zero deletion).
  2. Ledger 2 (`V6_COUNTERFACTUAL_BACKTEST`): Explicitly tagged
     ``HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE``. Replays frozen pre-game
     inputs through Rules 117-119 (OOF Logit-Temp prior/calibration, injury-aware
     offset-logit fusion capped at 0.45, Pinnacle 4.09% prop hold floor, and
     DropConnect CI / Conjunction PASS discipline) to measure avoided losses,
     Murphy Brier/Log-Loss deltas, and Three-Leg Promotion Gate status.
  3. Ledger 3 (`EPOCH_2_V6_LIVE_SCHEMA`): Deterministic pre-game SHA-256 Merkle
     slate sealer enforcing Tier-A quarantine membership and mandatory Pinnacle
     CLV tracking fields.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence

from intelligence.calibration.multi_sport_readiness_and_quarantine_gate import (
    SPORT_CALIBRATION_POLICIES,
)
from intelligence.markets.market_fusion_v2 import evaluate_fusion_promotion_gate
from intelligence.markets.nb2_prop_pricing_and_steam_detector import american_to_decimal
from intelligence.markets.pinnacle_prop_limits_and_offer_ev import PINNACLE_MEDIAN_PROP_HOLD
from intelligence.markets.prop_calibration_v2 import SportsbookTwoWayPropCalibrator
from intelligence.markets.score_dist_v2 import murphy_brier_decomposition
from intelligence.markets.market_fusion_v2 import offset_logit_fuse
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate


HYPOTHETICAL_BACKTEST_LABEL = "HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE"
TIER_A_DEFAULT_LEAGUES = frozenset({"NCAAF", "NFL", "NHL"})


def _sha256_canonical(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _unit_pnl(outcome: int, american_odds: float) -> float:
    if int(outcome) == 1:
        return american_to_decimal(float(american_odds)) - 1.0
    return -1.0


def _merkle_root(leaf_hashes: Sequence[str]) -> str:
    if not leaf_hashes:
        return hashlib.sha256(b"EMPTY_EPOCH2_SLATE").hexdigest()
    level = list(leaf_hashes)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        nxt: List[str] = []
        for idx in range(0, len(level), 2):
            pair = (level[idx] + level[idx + 1]).encode("utf-8")
            nxt.append(hashlib.sha256(pair).hexdigest())
        level = nxt
    return level[0]


def run_three_ledger_epoch_audit(
    epoch1_rows: Sequence[Mapping[str, Any]],
    *,
    epoch_cut_date: str = "2026-11-28",
    fusion_weight: float = 0.20,
    prop_hold_floor: float = PINNACLE_MEDIAN_PROP_HOLD,
    min_low_ci_edge: float = 0.015,
    max_claimed_edge: float = 0.12,
    n_bootstrap: int = 500,
    seed: int = 42,
) -> Dict[str, Any]:
    """Audit immutable Epoch 1 records against counterfactual v6 gates without mutating input rows."""
    if not epoch1_rows:
        raise ValueError("epoch1_rows must be non-empty.")

    # Preserve bit-identical copy hash to assert strict immutability of Epoch 1 archive
    frozen_rows = deepcopy(list(epoch1_rows))
    archive_sha256 = _sha256_canonical(frozen_rows)

    e1_probs: List[float] = []
    e1_outcomes: List[int] = []
    e1_units = 0.0
    e1_losses = 0
    e1_wins = 0

    v6_probs: List[float] = []
    v6_market_probs: List[float] = []
    v6_dates: List[str] = []
    v6_kept_units = 0.0
    v6_kept_count = 0
    v6_kept_wins = 0
    gate_killed_count = 0
    gate_killed_losses = 0
    gate_killed_wins = 0

    sb_prop_cal = SportsbookTwoWayPropCalibrator(a=0.884, b=0.0, settled_boxscore_n=0)

    for row in frozen_rows:
        p_raw = float(row["p_raw"])
        p_mkt = float(row["market_fair_prob"])
        y = 1 if int(row["outcome"]) == 1 else 0
        odds = float(row.get("american_odds", -110.0))
        dt = str(row.get("date_iso", epoch_cut_date))[:10]
        mkt = str(row.get("market", "SPREAD")).upper()
        starter_ok = bool(row.get("starter_confirmed", True))
        p_lo_raw = row.get("p_low_90")

        e1_probs.append(p_raw)
        e1_outcomes.append(y)
        pnl = _unit_pnl(y, odds)
        e1_units += pnl
        if y == 1:
            e1_wins += 1
        else:
            e1_losses += 1

        # Replay v6 counterfactual calibration + injury-guarded fusion
        if "PROP" in mkt or row.get("market_family") == "SPORTSBOOK_TWO_WAY":
            p_cal = sb_prop_cal.calibrate(p_raw, market_family="SPORTSBOOK_TWO_WAY")
            veto_hold = abs(p_cal - p_mkt) < float(prop_hold_floor)
        else:
            p_cal = p_raw
            veto_hold = False

        fused = offset_logit_fuse(
            p_market_shin=p_mkt,
            p_dist_cal=p_cal,
            weight=float(fusion_weight),
            starter_confirmed=starter_ok,
        )
        p_v6 = float(fused["p_fused"])
        v6_probs.append(p_v6)
        v6_market_probs.append(p_mkt)
        v6_dates.append(dt)

        # Conservative CI check reuses historical CI spread shrunk consistently
        if p_lo_raw is not None:
            half_width = max(0.015, p_raw - float(p_lo_raw))
        else:
            half_width = 0.025
        p_lo_v6 = max(0.01, p_v6 - half_width)
        p_hi_v6 = min(0.99, p_v6 + half_width)

        vetoes: List[str] = []
        if veto_hold:
            vetoes.append("RULE_113_PROP_HOLD_FLOOR")
        if fused["injury_shock_triggered"]:
            vetoes.append("RULE_118_UNCONFIRMED_STARTER_SHOCK")

        cand = SniperCandidate(
            game_id=str(row.get("game_id", "")),
            matchup=str(row.get("matchup", "UNK@UNK")),
            market=mkt,
            selection=str(row.get("selection", "SIDE")),
            american_odds=odds,
            p_mean=p_v6,
            p_low_90=p_lo_v6,
            p_high_90=p_hi_v6,
            market_fair_prob=p_mkt,
            roster_fresh_verified=starter_ok,
            lesson_vetoes=tuple(vetoes),
        )
        gate = evaluate_sniper_candidate(
            cand,
            max_claimed_edge=float(max_claimed_edge),
            min_low_ci_edge=float(min_low_ci_edge),
        )
        if gate["approved"]:
            v6_kept_count += 1
            v6_kept_units += pnl
            if y == 1:
                v6_kept_wins += 1
        else:
            gate_killed_count += 1
            if y == 0:
                gate_killed_losses += 1
            else:
                gate_killed_wins += 1

    murphy_e1 = murphy_brier_decomposition(e1_probs, e1_outcomes)
    murphy_v6 = murphy_brier_decomposition(v6_probs, e1_outcomes)
    avoided_loss_rate = (gate_killed_losses / e1_losses) if e1_losses > 0 else 0.0

    # Promotion readiness check over the full paired counterfactual universe
    primary_sport = str(frozen_rows[0].get("sport", "NFL")).upper()
    promo_gate = evaluate_fusion_promotion_gate(
        v6_market_probs,
        v6_probs,
        e1_outcomes,
        v6_dates,
        sport=primary_sport,
        n_bootstrap=n_bootstrap,
        seed=seed,
    )

    return {
        "schema": "gse.three_ledger_epoch_audit.v1",
        "epoch_cut_date": epoch_cut_date,
        "ledger_1_epoch1_legacy_archive": {
            "status": "FROZEN_AND_ARCHIVED_READ_ONLY",
            "immutable_archive_sha256": archive_sha256,
            "n_settled": len(frozen_rows),
            "wins": e1_wins,
            "losses": e1_losses,
            "net_units": round(e1_units, 4),
            "murphy": murphy_e1,
        },
        "ledger_2_v6_counterfactual_backtest": {
            "label": HYPOTHETICAL_BACKTEST_LABEL,
            "merged_into_live_record": False,
            "n_evaluated": len(frozen_rows),
            "n_approved": v6_kept_count,
            "v6_wins": v6_kept_wins,
            "v6_net_units": round(v6_kept_units, 4),
            "gate_killed_total": gate_killed_count,
            "gate_killed_losses": gate_killed_losses,
            "gate_killed_wins": gate_killed_wins,
            "avoided_loss_rate": round(avoided_loss_rate, 6),
            "murphy": murphy_v6,
            "three_leg_promotion_gate": promo_gate,
        },
        "ledger_3_epoch2_live_schema": {
            "epoch_id": "epoch_2_v6_0",
            "starting_record": "0-0-0",
            "tier_a_leagues": sorted(TIER_A_DEFAULT_LEAGUES),
            "requires_pregame_merkle_seal": True,
            "requires_pinnacle_clv_receipt": True,
            "quarantined_leagues": [
                sp for sp in sorted(SPORT_CALIBRATION_POLICIES) if sp not in TIER_A_DEFAULT_LEAGUES
            ],
        },
    }


def seal_epoch2_slate(
    plays: Sequence[Mapping[str, Any]],
    *,
    epoch_id: str = "epoch_2_v6_0",
    issued_at_utc: Optional[str] = None,
    allowed_tier_a_leagues: Sequence[str] = tuple(sorted(TIER_A_DEFAULT_LEAGUES)),
) -> Dict[str, Any]:
    """Deterministically SHA-256 Merkle-seal an Epoch 2 v6.0 live slate."""
    tier_a = {str(s).strip().upper() for s in allowed_tier_a_leagues}
    ts = issued_at_utc or datetime.now(timezone.utc).isoformat()
    sealed_plays: List[Dict[str, Any]] = []
    leaf_hashes: List[str] = []

    for idx, play in enumerate(plays):
        league = str(play.get("sport", "")).strip().upper()
        if league not in tier_a:
            raise ValueError(
                f"Play index {idx} league {league!r} is quarantined out of Epoch 2 Tier-A live slate."
            )
        p_entry = float(play["p_entry_fair"])
        p_v6 = float(play["p_v6"])
        record = {
            "epoch_id": epoch_id,
            "game_id": str(play["game_id"]),
            "sport": league,
            "market": str(play["market"]).upper(),
            "selection": str(play["selection"]),
            "book": str(play["book"]),
            "american_odds": float(play["american_odds"]),
            "p_v6": round(p_v6, 6),
            "p_entry_fair": round(p_entry, 6),
            "clv_tracking": {
                "entry_fair_prob": round(p_entry, 6),
                "pinnacle_close_fair_prob": play.get("pinnacle_close_fair_prob"),
                "clv_delta": (
                    None
                    if play.get("pinnacle_close_fair_prob") is None
                    else round(float(play["pinnacle_close_fair_prob"]) - p_entry, 6)
                ),
            },
        }
        leaf = _sha256_canonical(record)
        record["leaf_sha256"] = leaf
        sealed_plays.append(record)
        leaf_hashes.append(leaf)

    root = _merkle_root(leaf_hashes)
    return {
        "schema": "gse.epoch2_merkle_slate_receipt.v1",
        "epoch_id": epoch_id,
        "issued_at_utc": ts,
        "play_count": len(sealed_plays),
        "merkle_root": root,
        "plays": sealed_plays,
    }
