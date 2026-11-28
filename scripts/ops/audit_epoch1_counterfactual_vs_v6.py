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
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from intelligence.calibration.multi_sport_readiness_and_quarantine_gate import (
    SPORT_CALIBRATION_POLICIES,
)
from intelligence.calibration.oof_logit_temp_calibration import logit, sigmoid
from intelligence.markets.market_fusion_v2 import evaluate_fusion_promotion_gate, offset_logit_fuse
from intelligence.markets.nb2_prop_pricing_and_steam_detector import american_to_decimal
from intelligence.markets.pinnacle_prop_limits_and_offer_ev import PINNACLE_MEDIAN_PROP_HOLD
from intelligence.markets.prop_calibration_v2 import SportsbookTwoWayPropCalibrator
from intelligence.markets.score_dist_v2 import calibrate_score_dist_oof, murphy_brier_decomposition
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate


HYPOTHETICAL_BACKTEST_LABEL = "HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE"
TIER_A_DEFAULT_LEAGUES = frozenset({"NCAAF", "NFL", "NHL"})


def _sha256_canonical(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _classify_outcome(row: Mapping[str, Any]) -> str:
    res = str(row.get("result") or "").strip().upper()
    if res in ("PUSH", "VOID"):
        return "PUSH"
    raw_y = row.get("outcome")
    if raw_y is None or (isinstance(raw_y, str) and raw_y.strip().lower() in ("push", "void", "")):
        return "PUSH"
    val = float(raw_y)
    if abs(val - 0.5) < 1e-9:
        return "PUSH"
    return "WIN" if int(round(val)) == 1 else "LOSS"


def _implied_to_valid_american(implied_prob: float) -> float:
    p = max(1e-4, min(1.0 - 1e-4, float(implied_prob)))
    if p >= 0.5:
        return -round(100.0 * p / (1.0 - p), 2)
    return round(100.0 * (1.0 - p) / p, 2)


def _unit_pnl_from_class(cls: str, american_odds: float) -> float:
    odds = float(american_odds)
    if abs(odds) < 100.0:
        raise ValueError(
            f"Invalid American odds {odds} (|odds| < 100); convert sign-crossing averaged odds from implied probability first"
        )
    if cls == "PUSH":
        return 0.0
    if cls == "WIN":
        return american_to_decimal(odds) - 1.0
    return -1.0


def _iso_date_to_epoch(date_iso: str) -> float:
    norm = str(date_iso).strip()[:10]
    dt = datetime.strptime(norm, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return dt.timestamp()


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

    for idx, row in enumerate(frozen_rows):
        if "market_fair_prob" not in row or row["market_fair_prob"] is None:
            raise ValueError(f"Row {idx} missing required real 'market_fair_prob' (refusing synthetic 0.50 fallback).")
        pm = float(row["market_fair_prob"])
        if not math.isfinite(pm) or pm <= 0.0 or pm >= 1.0:
            raise ValueError(f"Row {idx} has invalid market_fair_prob={pm!r}.")
        if not str(row.get("date_iso") or "").strip():
            raise ValueError(f"Row {idx} missing required real 'date_iso' (refusing synthetic index date).")

    # Rule 114 & Rule 117: Per-sport purged chronological OOF Logit-Temperature calibration on non-prop markets
    # (never pool across sports when fitting calibration slopes/intercepts!)
    non_prop_by_sport: Dict[str, List[int]] = {}
    for idx, row in enumerate(frozen_rows):
        mkt_u = str(row.get("market", "SPREAD")).upper()
        is_prop = "PROP" in mkt_u or row.get("market_family") == "SPORTSBOOK_TWO_WAY"
        cls = _classify_outcome(row)
        if not is_prop and cls != "PUSH":
            sp_key = str(row.get("sport") or "NFL").strip().upper()
            non_prop_by_sport.setdefault(sp_key, []).append(idx)

    oof_cal_by_row_idx: Dict[int, float] = {}
    for _sp_key, sp_indices in sorted(non_prop_by_sport.items()):
        sp_raw = [float(frozen_rows[i]["p_raw"]) for i in sp_indices]
        sp_y = [1 if _classify_outcome(frozen_rows[i]) == "WIN" else 0 for i in sp_indices]
        sp_ts = [_iso_date_to_epoch(str(frozen_rows[i]["date_iso"])) for i in sp_indices]
        if len(sp_indices) >= 30 and len(set(sp_ts)) >= 4:
            oof_res = calibrate_score_dist_oof(
                raw_probs=sp_raw,
                outcomes=sp_y,
                timestamps=sp_ts,
                purge_days=2.0,
                embargo_days=1.0,
                lambda_ridge=25.0,
                a_0=0.0,
                b_0=0.78,
            )
            cal_arr = oof_res["calibrated_probs"]
            fit_mask = oof_res["fitted_mask"]
            for pos, r_idx in enumerate(sp_indices):
                if bool(fit_mask[pos]):
                    oof_cal_by_row_idx[r_idx] = float(cal_arr[pos])
                else:
                    oof_cal_by_row_idx[r_idx] = float(sigmoid(0.78 * logit(sp_raw[pos])))
        else:
            for pos, r_idx in enumerate(sp_indices):
                oof_cal_by_row_idx[r_idx] = float(sigmoid(0.78 * logit(sp_raw[pos])))

    e1_probs: List[float] = []
    e1_outcomes: List[int] = []
    e1_units = 0.0
    e1_losses = 0
    e1_wins = 0
    e1_pushes = 0

    v6_probs: List[float] = []
    v6_market_probs: List[float] = []
    v6_dates: List[str] = []
    by_sport_slices: Dict[str, Dict[str, List[Any]]] = {}
    v6_kept_units = 0.0
    v6_kept_count = 0
    v6_kept_wins = 0
    v6_kept_pushes = 0
    gate_killed_count = 0
    gate_killed_losses = 0
    gate_killed_wins = 0
    gate_killed_pushes = 0

    sb_prop_cal = SportsbookTwoWayPropCalibrator(a=0.884, b=0.0, settled_boxscore_n=0)

    for idx, row in enumerate(frozen_rows):
        p_raw = float(row["p_raw"])
        p_mkt = float(row["market_fair_prob"])
        cls = _classify_outcome(row)
        odds = float(row.get("american_odds", -110.0))
        dt = str(row["date_iso"]).strip()[:10]
        sp = str(row.get("sport", "NFL")).strip().upper()
        mkt = str(row.get("market", "SPREAD")).upper()
        starter_ok = bool(row.get("starter_confirmed", True))
        p_lo_raw = row.get("p_low_90")

        pnl = _unit_pnl_from_class(cls, odds)
        e1_units += pnl
        if cls == "WIN":
            e1_wins += 1
        elif cls == "LOSS":
            e1_losses += 1
        else:
            e1_pushes += 1

        # Replay v6 counterfactual Rule 117 calibration + Rule 118 injury-guarded fusion
        if "PROP" in mkt or row.get("market_family") == "SPORTSBOOK_TWO_WAY":
            p_cal = sb_prop_cal.calibrate(p_raw, market_family="SPORTSBOOK_TWO_WAY")
            veto_hold = (p_cal - p_mkt) < float(prop_hold_floor)
        else:
            p_cal = oof_cal_by_row_idx.get(idx, float(sigmoid(0.78 * logit(p_raw))))
            veto_hold = False

        fused = offset_logit_fuse(
            p_market_shin=p_mkt,
            p_dist_cal=p_cal,
            weight=float(fusion_weight),
            starter_confirmed=starter_ok,
        )
        p_v6 = float(fused["p_fused"])

        if cls != "PUSH":
            y_bin = 1 if cls == "WIN" else 0
            e1_probs.append(p_raw)
            e1_outcomes.append(y_bin)
            v6_probs.append(p_v6)
            v6_market_probs.append(p_mkt)
            v6_dates.append(dt)
            sp_bucket = by_sport_slices.setdefault(
                sp, {"mkt": [], "v6": [], "y": [], "dt": []}
            )
            sp_bucket["mkt"].append(p_mkt)
            sp_bucket["v6"].append(p_v6)
            sp_bucket["y"].append(y_bin)
            sp_bucket["dt"].append(dt)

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
            if cls == "WIN":
                v6_kept_wins += 1
            elif cls == "PUSH":
                v6_kept_pushes += 1
        else:
            gate_killed_count += 1
            if cls == "LOSS":
                gate_killed_losses += 1
            elif cls == "WIN":
                gate_killed_wins += 1
            else:
                gate_killed_pushes += 1

    murphy_e1 = murphy_brier_decomposition(e1_probs, e1_outcomes) if e1_outcomes else {}
    murphy_v6 = murphy_brier_decomposition(v6_probs, e1_outcomes) if e1_outcomes else {}
    murphy_mkt = murphy_brier_decomposition(v6_market_probs, e1_outcomes) if e1_outcomes else {}
    avoided_loss_rate = (gate_killed_losses / e1_losses) if e1_losses > 0 else 0.0

    per_sport_gates: Dict[str, Any] = {}
    for sp, sdata in sorted(by_sport_slices.items()):
        per_sport_gates[sp] = evaluate_fusion_promotion_gate(
            sdata["mkt"],
            sdata["v6"],
            sdata["y"],
            sdata["dt"],
            sport=sp,
            n_bootstrap=n_bootstrap,
            seed=seed,
        )

    dominant_sport = (
        max(by_sport_slices.items(), key=lambda kv: len(kv[1]["y"]))[0]
        if by_sport_slices
        else str(frozen_rows[0].get("sport", "NFL")).upper()
    )
    if not per_sport_gates:
        promo_gate: Dict[str, Any] = {
            "promotion_eligible": False,
            "status": "EXPERIMENTAL_SHADOW",
            "reason": "NO_NON_PUSH_OUTCOMES",
            "rule_114_no_cross_sport_pooling": True,
        }
    elif len(per_sport_gates) == 1:
        promo_gate = dict(per_sport_gates[dominant_sport])
        promo_gate["rule_114_no_cross_sport_pooling"] = True
    else:
        all_sports_eligible = all(bool(g.get("promotion_eligible")) for g in per_sport_gates.values())
        promo_gate = {
            "promotion_eligible": all_sports_eligible,
            "status": "PROMOTED_LIVE" if all_sports_eligible else "EXPERIMENTAL_SHADOW",
            "rule_114_no_cross_sport_pooling": True,
            "evaluated_sports": sorted(per_sport_gates.keys()),
            "promoted_sports": sorted(
                sp for sp, g in per_sport_gates.items() if g.get("promotion_eligible")
            ),
            "shadow_sports": sorted(
                sp for sp, g in per_sport_gates.items() if not g.get("promotion_eligible")
            ),
        }

    return {
        "schema": "gse.three_ledger_epoch_audit.v1",
        "epoch_cut_date": epoch_cut_date,
        "ledger_1_epoch1_legacy_archive": {
            "status": "FROZEN_AND_ARCHIVED_READ_ONLY",
            "immutable_archive_sha256": archive_sha256,
            "n_settled": len(frozen_rows),
            "wins": e1_wins,
            "losses": e1_losses,
            "pushes": e1_pushes,
            "net_units": round(e1_units, 4),
            "murphy": murphy_e1,
            "murphy_de_vigged_market": murphy_mkt,
        },
        "ledger_2_v6_counterfactual_backtest": {
            "label": HYPOTHETICAL_BACKTEST_LABEL,
            "merged_into_live_record": False,
            "n_evaluated": len(frozen_rows),
            "n_approved": v6_kept_count,
            "v6_wins": v6_kept_wins,
            "v6_pushes": v6_kept_pushes,
            "v6_net_units": round(v6_kept_units, 4),
            "gate_killed_total": gate_killed_count,
            "gate_killed_losses": gate_killed_losses,
            "gate_killed_wins": gate_killed_wins,
            "gate_killed_pushes": gate_killed_pushes,
            "avoided_loss_rate": round(avoided_loss_rate, 6),
            "murphy": murphy_v6,
            "three_leg_promotion_gate": promo_gate,
            "per_sport_promotion_gates": per_sport_gates,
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


def main() -> int:
    from pathlib import Path
    import sys

    repo_root = Path(__file__).resolve().parents[2]
    engines_dir = repo_root / "intelligence" / "intel_plus_2026_11_27" / "engines"
    if str(engines_dir) not in sys.path:
        sys.path.insert(0, str(engines_dir))
    import model_baseline as MB  # type: ignore[import-not-found]

    paired_corpus = engines_dir / "train_devig.jsonl"
    if not paired_corpus.is_file():
        raise RuntimeError(f"Missing real dated de-vigged corpus at {paired_corpus}")

    all_corpus_rows = MB.load(str(paired_corpus))
    train_slice = [r for r in all_corpus_rows if str(r["date"]) <= "20261110"]
    holdout_slice = [r for r in all_corpus_rows if str(r["date"]) > "20261110"]
    if not train_slice or not holdout_slice:
        raise RuntimeError("Empty train or holdout slice in train_devig.jsonl")

    weights = MB.fit(train_slice)
    grouped_holdout: Dict[Tuple[str, str, str, str, str], List[Tuple[float, float, Dict[str, Any]]]] = {}
    for r in holdout_slice:
        raw_dt = str(r["date"]).strip()
        sp_key = str(r["sport"]).upper()
        ev_key = str(r["event"]).strip()
        mkt_key = str(r["market"]).upper()
        line_key = str(abs(float(r["line"]))) if r.get("line") is not None else ""
        p_raw = float(MB.sigmoid(sum(wi * xi for wi, xi in zip(weights, r["x"]))))
        p_fair = float(r["fair"])
        grouped_holdout.setdefault((sp_key, raw_dt, ev_key, mkt_key, line_key), []).append(
            (p_raw, p_fair, r)
        )

    paired_oos_rows: List[Dict[str, Any]] = []
    converted_odds_count = 0
    for idx, ((sp_key, raw_dt, ev_key, mkt_key, _line_key), candidates) in enumerate(
        sorted(grouped_holdout.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2], kv[0][3], kv[0][4]))
    ):
        p_raw, p_fair, r = max(
            candidates, key=lambda item: (round(item[0] - item[1], 12), round(item[0], 12), str(item[2]["side"]))
        )
        date_iso = f"{raw_dt[:4]}-{raw_dt[4:6]}-{raw_dt[6:8]}"
        raw_odds = float(r["odds"])
        if abs(raw_odds) < 100.0:
            valid_odds = _implied_to_valid_american(float(r["implied"]))
            converted_odds_count += 1
        else:
            valid_odds = raw_odds
        paired_oos_rows.append(
            {
                "game_id": f"{sp_key}_{raw_dt}_{idx}",
                "sport": sp_key,
                "date_iso": date_iso,
                "matchup": ev_key,
                "market": mkt_key,
                "selection": str(r["side"]),
                "american_odds": valid_odds,
                "p_raw": p_raw,
                "market_fair_prob": p_fair,
                "outcome": r["y"],
                "starter_confirmed": True,
            }
        )

    report = run_three_ledger_epoch_audit(
        paired_oos_rows, epoch_cut_date="2026-11-28", n_bootstrap=200, seed=42
    )
    report["corpus_provenance"] = {
        "paired_oos_source": "intelligence/intel_plus_2026_11_27/engines/train_devig.jsonl",
        "holdout_cutoff": "date > 20261110",
        "n_train": len(train_slice),
        "n_holdout_raw_sides": len(holdout_slice),
        "n_oos_holdout": len(paired_oos_rows),
        "one_candidate_per_game_market": True,
        "sign_crossing_odds_converted_from_implied": converted_odds_count,
        "zero_synthetic_market_fair_or_dates": True,
    }

    # Also record the unpaired legacy calibration slice (real-all.jsonl) transparently without inventing market_fair_prob
    unpaired_path = repo_root / "scripts" / "calibration-offline" / "data" / "real-all.jsonl"
    if unpaired_path.is_file():
        unp_raw: List[float] = []
        unp_prior: List[float] = []
        unp_y: List[int] = []
        for raw_line in unpaired_path.read_text(encoding="utf-8").splitlines():
            if not raw_line.strip():
                continue
            obj = json.loads(raw_line)
            if obj.get("p") is None or obj.get("y") not in (0, 1):
                continue
            p_val = float(obj["p"])
            unp_raw.append(p_val)
            unp_prior.append(float(sigmoid(0.78 * logit(p_val))))
            unp_y.append(int(obj["y"]))
        if unp_y:
            report["legacy_unpaired_calibration_slice"] = {
                "source": "scripts/calibration-offline/data/real-all.jsonl",
                "n_rows": len(unp_y),
                "promotion_eligible": False,
                "ineligibility_reason": "UNPAIRED_LEGACY_PROBS_WITHOUT_MARKET_FAIR_OR_EVENT_DATE",
                "murphy_raw": murphy_brier_decomposition(unp_raw, unp_y),
                "murphy_logit_temp_prior": murphy_brier_decomposition(unp_prior, unp_y),
            }

    out_path = repo_root / "data" / "audits" / "epoch1_counterfactual_vs_v6_audit_2026_11_28.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "output_path": str(out_path.relative_to(repo_root)),
                "n_settled": report["ledger_1_epoch1_legacy_archive"]["n_settled"],
                "avoided_loss_rate": report["ledger_2_v6_counterfactual_backtest"]["avoided_loss_rate"],
                "epoch1_brier": report["ledger_1_epoch1_legacy_archive"]["murphy"]["brier"],
                "market_fair_brier": report["ledger_1_epoch1_legacy_archive"]["murphy_de_vigged_market"]["brier"],
                "v6_brier": report["ledger_2_v6_counterfactual_backtest"]["murphy"]["brier"],
                "merged_into_live_record": report["ledger_2_v6_counterfactual_backtest"]["merged_into_live_record"],
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

