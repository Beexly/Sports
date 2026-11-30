#!/usr/bin/env python3
"""Couple JEV snap-by-snap posterior distributions into Sovereign v61 priors.

Fixes Defect F9. The JEV spine previously altered only its N=1 realized narrative
path (`final_score_spine`) while v61's 10,000-world tensor distribution stayed
identical to the fourth decimal place: LV 3-27 versus LV 23-12 both produced a
38.38 total.

Design rules:
  1. NEVER couple to `final_score_spine` (single-path realization noise).
  2. Aggregate posterior expectations across all S snaps per offense:
     `off_play_call`, `pressure_disruption`, `snap_outcome`, `target_carrier`.
  3. Reliability-shrink toward the v61 Stage-1 priors with w = S / (S + kappa),
     citing foundry.db primitive 3178b5fdce0fc1a5:p5 (regression to the mean).
  4. Bound every shift: probabilities move in log-odds space, EPA is capped at
     +/-0.045, athlete share tilts at +/-20% so Sinkhorn conservation still
     closes to zero.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any

EPS = 1e-6
DEFAULT_KAPPA_SNAPS = 120.0
MAX_LOGODDS_DELTA = 0.32       # ~7.8pp max shift near p = 0.50
MAX_EPA_DELTA = 0.045          # bounded per-snap EPA tilt
MAX_SHARE_TILT = 0.20          # +/-20% multiplicative share prior tilt
CITATION = "3178b5fdce0fc1a5:p5"


def _clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _logit(p: float) -> float:
    p_c = _clip(p, EPS, 1.0 - EPS)
    return math.log(p_c / (1.0 - p_c))


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-_clip(z, -20.0, 20.0)))


def _blend_prob_logodds(p_prior: float, p_jev: float, weight: float,
                        max_delta: float = MAX_LOGODDS_DELTA) -> float:
    z0 = _logit(p_prior)
    z1 = _logit(p_jev)
    raw_shift = weight * (z1 - z0)
    return _sigmoid(z0 + _clip(raw_shift, -max_delta, max_delta))


@dataclass
class TeamSpineAggregate:
    team: str
    n_snaps: int = 0
    pass_prob_mean: float | None = None
    pressure_sack_prob_mean: float | None = None
    explosive_epa_signal: float | None = None
    carrier_share: dict[str, float] = field(default_factory=dict)


def extract_spine_posteriors(spine_game: dict[str, Any], away: str, home: str) -> dict[str, TeamSpineAggregate]:
    """Per-team posterior expectations from a JEV spine game block."""
    out = {away: TeamSpineAggregate(team=away), home: TeamSpineAggregate(team=home)}
    snaps = (
        spine_game.get("snap_posteriors")
        or spine_game.get("snaps")
        or spine_game.get("plays")
        or []
    )
    buckets: dict[str, dict[str, Any]] = {
        away: {"pass": [], "sack": [], "epa": [], "targets": {}},
        home: {"pass": [], "sack": [], "epa": [], "targets": {}},
    }

    for snap in snaps:
        if not isinstance(snap, dict):
            continue
        off = str(snap.get("offense") or snap.get("posteam") or snap.get("possession") or "").upper()
        if off not in buckets:
            continue
        b = buckets[off]
        post = snap.get("posteriors") or snap.get("jev_posteriors") or snap

        play_dist = post.get("off_play_call") or {}
        if isinstance(play_dist, dict) and play_dist:
            p_pass = sum(
                float(v) for k, v in play_dist.items()
                if any(tok in str(k).lower() for tok in
                       ("pass", "dropback", "play_action", "screen", "rpo_pass"))
            )
            b["pass"].append(_clip(p_pass, 0.0, 1.0))

        press_dist = post.get("pressure_disruption") or {}
        if isinstance(press_dist, dict) and press_dist:
            p_sack = sum(float(v) for k, v in press_dist.items() if "sack" in str(k).lower())
            p_press = sum(
                float(v) for k, v in press_dist.items()
                if any(tok in str(k).lower() for tok in ("pressure", "hurry", "hit", "collapse"))
            )
            b["sack"].append(_clip(p_sack + 0.18 * p_press, 0.0, 0.35))

        out_dist = post.get("snap_outcome") or {}
        if isinstance(out_dist, dict) and out_dist:
            epa_imp = (
                1.65 * float(out_dist.get("explosive_gain", 0.0) or 0.0)
                + 0.45 * float(out_dist.get("efficient_gain", out_dist.get("first_down", 0.0)) or 0.0)
                - 0.55 * float(out_dist.get("stuffed_or_inc", out_dist.get("incomplete", 0.0)) or 0.0)
                - 1.40 * float(out_dist.get("negative_play", out_dist.get("sack_or_tfl", 0.0)) or 0.0)
                - 3.80 * float(out_dist.get("turnover", 0.0) or 0.0)
            )
            b["epa"].append(epa_imp)

        tc_dist = post.get("target_carrier") or {}
        if isinstance(tc_dist, dict):
            for player, prob in tc_dist.items():
                if player and isinstance(prob, (int, float)) and prob > 0:
                    b["targets"][player] = b["targets"].get(player, 0.0) + float(prob)

    dual = spine_game.get("dual_oracle_summary") or {}
    for tm in (away, home):
        b = buckets[tm]
        agg = out[tm]
        agg.n_snaps = max(len(b["pass"]), len(b["sack"]), len(b["epa"]))
        if b["pass"]:
            agg.pass_prob_mean = sum(b["pass"]) / len(b["pass"])
        elif isinstance(dual.get(tm), dict) and dual[tm].get("pass_rate") is not None:
            agg.pass_prob_mean = float(dual[tm]["pass_rate"])
            agg.n_snaps = int(spine_game.get("total_snaps", 168)) // 2
        if b["sack"]:
            agg.pressure_sack_prob_mean = sum(b["sack"]) / len(b["sack"])
        if b["epa"]:
            agg.explosive_epa_signal = sum(b["epa"]) / len(b["epa"])
        tot_t = sum(b["targets"].values())
        if tot_t > 0:
            agg.carrier_share = {k: v / tot_t for k, v in b["targets"].items()}
    return out


def couple_jev_into_v61_priors(
    priors: dict[str, Any],
    spine_doc: dict[str, Any],
    away: str,
    home: str,
    kappa_snaps: float = DEFAULT_KAPPA_SNAPS,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return (coupled_priors, coupling_receipt) with fail-closed telemetry."""
    coupled = dict(priors)
    games = spine_doc.get("games") or {}
    spine_game = (
        games.get(f"{away}@{home}")
        or games.get(f"{away}_{home}")
        or (next(iter(games.values())) if len(games) == 1 else {})
    )

    aggs = extract_spine_posteriors(spine_game, away=away, home=home)
    deltas: dict[str, float] = {}
    share_tilts: dict[str, dict[str, float]] = {away: {}, home: {}}

    for side, tm in (("away", away), ("home", home)):
        agg = aggs[tm]
        w = agg.n_snaps / (agg.n_snaps + kappa_snaps) if agg.n_snaps > 0 else 0.0

        pass_key = f"{side}_pass_rate_adj"
        if agg.pass_prob_mean is not None and pass_key in coupled:
            old_v = float(coupled[pass_key])
            new_v = _blend_prob_logodds(old_v, agg.pass_prob_mean, w)
            coupled[pass_key] = round(new_v, 6)
            deltas[pass_key] = round(new_v - old_v, 6)

        sack_key = f"{side}_sack_prob"
        if agg.pressure_sack_prob_mean is not None and sack_key in coupled:
            old_v = float(coupled[sack_key])
            new_v = _blend_prob_logodds(old_v, agg.pressure_sack_prob_mean, w)
            coupled[sack_key] = round(new_v, 6)
            deltas[sack_key] = round(new_v - old_v, 6)

        epa_key = f"{side}_off_epa_adj"
        if agg.explosive_epa_signal is not None and epa_key in coupled:
            old_v = float(coupled[epa_key])
            epa_shift = _clip(w * 0.25 * (agg.explosive_epa_signal - old_v), -MAX_EPA_DELTA, MAX_EPA_DELTA)
            new_v = old_v + epa_shift
            coupled[epa_key] = round(new_v, 6)
            deltas[epa_key] = round(new_v - old_v, 6)

        if agg.carrier_share and w > 0:
            uniform = 1.0 / max(len(agg.carrier_share), 1)
            for player, sh in agg.carrier_share.items():
                raw_ratio = sh / max(uniform, EPS)
                tilt = 1.0 + _clip(w * 0.35 * (raw_ratio - 1.0), -MAX_SHARE_TILT, MAX_SHARE_TILT)
                share_tilts[tm][player] = round(tilt, 5)

    if any(share_tilts.values()):
        coupled["jev_athlete_share_tilts"] = share_tilts

    l1_shift = round(sum(abs(v) for v in deltas.values()), 6)
    total_snaps = aggs[away].n_snaps + aggs[home].n_snaps
    receipt_hash = hashlib.sha256(
        json.dumps({"deltas": deltas, "snaps": total_snaps}, sort_keys=True).encode()
    ).hexdigest()[:16]

    receipt = {
        "citation": CITATION,
        "away_snaps_consumed": aggs[away].n_snaps,
        "home_snaps_consumed": aggs[home].n_snaps,
        "kappa_snaps": kappa_snaps,
        "away_reliability_weight": round(aggs[away].n_snaps / (aggs[away].n_snaps + kappa_snaps), 4)
        if aggs[away].n_snaps else 0.0,
        "home_reliability_weight": round(aggs[home].n_snaps / (aggs[home].n_snaps + kappa_snaps), 4)
        if aggs[home].n_snaps else 0.0,
        "prior_deltas": deltas,
        "share_tilts": {k: len(v) for k, v in share_tilts.items()},
        "l1_prior_shift": l1_shift,
        "load_bearing_verified": bool(total_snaps == 0 or l1_shift > 0.0),
        "PersistSnapPosteriorsRequired": total_snaps == 0,
        "receipt_hash": receipt_hash,
    }
    return coupled, receipt
