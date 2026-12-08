"""Point-in-Time Frozen Decision Ledger, Simplex De-Vig Brier Audit, and Event-Gated Execution.

Synthesized from:
  1. D. Maniscalco (2025), "How Accurate Are Betting Odds? A Brier Score Study"
     (empirical exposure of raw-vig winner-only Brier bias and uniform-0.250 floor neglect).
  2. L. Xu (2026), SSRN 7103799 / DOI 10.2139/ssrn.7103799 (OpenAlex W7171531632) and
     companion SSRN 7012278 / 7098039 / 7109358:
     - Measure-theoretic F_{t^-}-adapted append-only SHA-256 frozen decision ledger
       eliminating non-adapted calibration drift;
     - Power & multiplicative simplex de-vigging and aleatoric-floor / market-relative BSS;
     - PIT friction-adjusted entry thresholds & bounded confidence-blended fractional Kelly;
     - Event-gated in-play innovation entry blocking pre-match disagreement re-observation;
     - Absorbed-martingale information-clock local volatility Sigma_t(p) & first-crossing cash-out.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List, Optional, Sequence, Union

import numpy as np

_INV_SQRT_2 = 1.0 / math.sqrt(2.0)
_INV_SQRT_2PI = 1.0 / math.sqrt(2.0 * math.pi)
_GENESIS_HASH = "0" * 64


class NonAdaptedLedgerError(RuntimeError):
    """Raised when decision-ledger entries violate F_{t^-} monotonicity or SHA-256 integrity."""


def _is_scalar_like(val: Any) -> bool:
    return isinstance(val, (int, float, np.number)) and not isinstance(val, bool)


def american_to_raw_implied(american_odds: Union[float, int, Sequence[float], np.ndarray]) -> Union[float, np.ndarray]:
    """Convert American moneyline odds to raw (pre-devig) implied probability."""
    scalar = _is_scalar_like(american_odds)
    arr = np.atleast_1d(np.asarray(american_odds, dtype=np.float64))
    if not np.all(np.isfinite(arr)):
        raise ValueError("Non-finite American odds encountered")
    if np.any(np.abs(arr) < 100.0):
        raise ValueError("American odds must have magnitude >= 100")
    out = np.where(arr < 0.0, (-arr) / (-arr + 100.0), 100.0 / (arr + 100.0))
    return float(out[0]) if scalar else out


def decimal_to_raw_implied(decimal_odds: Union[float, int, Sequence[float], np.ndarray]) -> Union[float, np.ndarray]:
    """Convert European decimal odds (> 1.0) to raw (pre-devig) implied probability."""
    scalar = _is_scalar_like(decimal_odds)
    arr = np.atleast_1d(np.asarray(decimal_odds, dtype=np.float64))
    if not np.all(np.isfinite(arr)) or np.any(arr <= 1.0):
        raise ValueError("Decimal odds must be finite and strictly > 1.0")
    out = 1.0 / arr
    return float(out[0]) if scalar else out


def devig_odds_to_simplex(
    raw_implied: Union[Sequence[float], Sequence[Sequence[float]], np.ndarray],
    method: str = "power",
) -> np.ndarray:
    """Project raw overround implied probabilities onto the K-outcome probability simplex Delta^{K-1}.

    Parameters
    ----------
    raw_implied:
        1D array of shape (K,) or 2D array of shape (N, K) with K >= 2 and entries in (0, 1).
    method:
        "power" solves sum_k p_k^alpha = 1 via 60-step vectorized bisection (strips longshot bias);
        "multiplicative" divides each row by its sum.
    """
    if method not in ("power", "multiplicative"):
        raise ValueError(f"Unsupported devig method: {method!r}")

    arr = np.asarray(raw_implied, dtype=np.float64)
    was_1d = arr.ndim == 1
    if was_1d:
        arr = arr[np.newaxis, :]
    if arr.ndim != 2 or arr.shape[0] < 1 or arr.shape[1] < 2:
        raise ValueError("raw_implied must have shape (K,) or (N, K) with N >= 1 and K >= 2")
    if not np.all(np.isfinite(arr)):
        raise ValueError("raw_implied contains non-finite values")
    if np.any(arr <= 0.0) or np.any(arr >= 1.0):
        raise ValueError("Each raw_implied probability must lie strictly in (0, 1)")

    if method == "multiplicative":
        totals = np.sum(arr, axis=1, keepdims=True)
        q = arr / totals
        return q[0] if was_1d else q

    # Power de-vig: monotonic decreasing function f(alpha) = sum_k p_{i,k}^alpha - 1.0
    n_rows = arr.shape[0]
    lo = np.full(n_rows, 0.05, dtype=np.float64)
    hi = np.full(n_rows, 12.0, dtype=np.float64)

    while np.any(np.sum(np.power(arr, lo[:, np.newaxis]), axis=1) < 1.0):
        lo = lo * 0.5
        if np.any(lo < 1e-6):
            raise ValueError("Unable to bracket lower exponent for power devig")
    while np.any(np.sum(np.power(arr, hi[:, np.newaxis]), axis=1) > 1.0):
        hi = hi * 2.0
        if np.any(hi > 128.0):
            raise ValueError("Unable to bracket upper exponent for power devig")

    for _ in range(60):
        mid = 0.5 * (lo + hi)
        vals = np.sum(np.power(arr, mid[:, np.newaxis]), axis=1)
        gt = vals > 1.0
        lo = np.where(gt, mid, lo)
        hi = np.where(gt, hi, mid)

    alpha = 0.5 * (lo + hi)
    q = np.power(arr, alpha[:, np.newaxis])
    q = q / np.sum(q, axis=1, keepdims=True)
    return q[0] if was_1d else q


def _validate_outcome_indices(outcome_indices: Sequence[int] | np.ndarray, n_rows: int, k_outcomes: int) -> np.ndarray:
    raw = list(outcome_indices) if not isinstance(outcome_indices, np.ndarray) else outcome_indices
    if isinstance(raw, np.ndarray) and raw.dtype == bool:
        raise ValueError("outcome_indices cannot be boolean")
    if not isinstance(raw, np.ndarray) and any(isinstance(v, bool) for v in raw):
        raise ValueError("outcome_indices cannot contain booleans")
    idx_float = np.asarray(raw, dtype=np.float64)
    if idx_float.ndim != 1 or len(idx_float) != n_rows:
        raise ValueError(f"outcome_indices length must equal {n_rows}")
    if not np.all(np.isfinite(idx_float)) or not np.all(idx_float == np.floor(idx_float)):
        raise ValueError("outcome_indices must contain integers")
    idx = idx_float.astype(np.int64)
    if np.any(idx < 0) or np.any(idx >= k_outcomes):
        raise ValueError(f"outcome_indices must lie in [0, {k_outcomes - 1}]")
    return idx


def _validate_simplex_matrix(matrix: Sequence[Sequence[float]] | np.ndarray, n_rows: int, k_outcomes: int, name: str) -> np.ndarray:
    mat = np.asarray(matrix, dtype=np.float64)
    if mat.shape != (n_rows, k_outcomes):
        raise ValueError(f"{name} must have shape ({n_rows}, {k_outcomes}), got {mat.shape}")
    if not np.all(np.isfinite(mat)) or np.any(mat < 0.0) or np.any(mat > 1.0):
        raise ValueError(f"{name} entries must be finite and inside [0, 1]")
    row_sums = np.sum(mat, axis=1)
    if np.any(np.abs(row_sums - 1.0) > 1e-5):
        raise ValueError(f"{name} rows must lie on the probability simplex (sum to 1.0 +/- 1e-5)")
    return mat


def audit_raw_vs_devig_brier(
    raw_implied_matrix: Sequence[Sequence[float]] | np.ndarray,
    outcome_indices: Sequence[int] | np.ndarray,
    model_probs_matrix: Optional[Sequence[Sequence[float]] | np.ndarray] = None,
    devig_method: str = "power",
) -> Dict[str, Any]:
    """Audit raw-vig winner-only Brier fallacy vs proper simplex-devigged Brier and aleatoric floor."""
    raw = np.asarray(raw_implied_matrix, dtype=np.float64)
    if raw.ndim != 2 or raw.shape[0] < 1 or raw.shape[1] < 2:
        raise ValueError("raw_implied_matrix must have shape (N, K) with N >= 1 and K >= 2")
    n_rows, k_outcomes = raw.shape
    outcomes = _validate_outcome_indices(outcome_indices, n_rows, k_outcomes)

    q_devig = devig_odds_to_simplex(raw, method=devig_method)
    one_hot = np.zeros((n_rows, k_outcomes), dtype=np.float64)
    one_hot[np.arange(n_rows), outcomes] = 1.0

    overround = np.sum(raw, axis=1) - 1.0
    multiclass_brier_devig_market = float(np.mean(np.sum((q_devig - one_hot) ** 2, axis=1)))
    if k_outcomes == 2:
        binary_brier_devig_market: Optional[float] = float(np.mean((q_devig[:, 1] - one_hot[:, 1]) ** 2))
        aleatoric_floor = float(np.mean(q_devig[:, 1] * (1.0 - q_devig[:, 1])))
        uniform_baseline = 0.25
        market_score_for_bss = binary_brier_devig_market
    else:
        binary_brier_devig_market = None
        aleatoric_floor = float(np.mean(np.sum(q_devig * (1.0 - q_devig), axis=1)))
        uniform_baseline = float(k_outcomes - 1) / float(k_outcomes)
        market_score_for_bss = multiclass_brier_devig_market

    row_arange = np.arange(n_rows)
    fair_winner_probs = q_devig[row_arange, outcomes]
    raw_winner_probs = raw[row_arange, outcomes]
    fair_winner_brier = float(np.mean((fair_winner_probs - 1.0) ** 2))
    maniscalco_raw_winner_brier = float(np.mean((raw_winner_probs - 1.0) ** 2))
    vig_bias = fair_winner_brier - maniscalco_raw_winner_brier

    bss_market_vs_uniform = 1.0 - (market_score_for_bss / uniform_baseline)
    reducible_var = max(1e-12, uniform_baseline - aleatoric_floor)
    capture_ratio = (uniform_baseline - market_score_for_bss) / reducible_var

    result: Dict[str, Any] = {
        "n": int(n_rows),
        "k_outcomes": int(k_outcomes),
        "devig_method": devig_method,
        "mean_overround": float(np.mean(overround)),
        "multiclass_brier_devig_market": multiclass_brier_devig_market,
        "binary_brier_devig_market": binary_brier_devig_market,
        "fair_winner_brier": fair_winner_brier,
        "maniscalco_raw_winner_brier": maniscalco_raw_winner_brier,
        "vig_induced_optimistic_brier_bias": float(vig_bias),
        "aleatoric_irreducible_brier_floor": aleatoric_floor,
        "uniform_baseline_brier": uniform_baseline,
        "bss_market_vs_uniform": float(bss_market_vs_uniform),
        "market_resolution_capture_ratio": float(capture_ratio),
    }

    if model_probs_matrix is not None:
        p_mod = _validate_simplex_matrix(model_probs_matrix, n_rows, k_outcomes, "model_probs_matrix")
        mc_mod = float(np.mean(np.sum((p_mod - one_hot) ** 2, axis=1)))
        bin_mod: Optional[float] = float(np.mean((p_mod[:, 1] - one_hot[:, 1]) ** 2)) if k_outcomes == 2 else None
        bss_mod_vs_mkt = 1.0 - (mc_mod / max(1e-12, multiclass_brier_devig_market))
        result["multiclass_brier_model"] = mc_mod
        result["binary_brier_model"] = bin_mod
        result["bss_model_vs_devig_market"] = float(bss_mod_vs_mkt)

    return result


def apply_simplex_temperature(probs_matrix: Sequence[float] | Sequence[Sequence[float]] | np.ndarray, beta: float) -> np.ndarray:
    """Apply inverse-temperature beta scaling on the simplex: q_k = p_k^beta / sum_j p_j^beta."""
    if not math.isfinite(beta) or beta <= 0.0:
        raise ValueError(f"beta must be finite and > 0, got {beta}")
    arr = np.asarray(probs_matrix, dtype=np.float64)
    was_1d = arr.ndim == 1
    if was_1d:
        arr = arr[np.newaxis, :]
    clipped = np.clip(arr, 1e-9, 1.0 - 1e-9)
    scaled = np.power(clipped, float(beta))
    out = scaled / np.sum(scaled, axis=1, keepdims=True)
    return out[0] if was_1d else out


def fit_simplex_temperature(
    probs_matrix: Sequence[Sequence[float]] | np.ndarray,
    outcome_indices: Sequence[int] | np.ndarray,
    beta_min: float = 0.25,
    beta_max: float = 4.0,
) -> float:
    """Fit simplex inverse-temperature beta minimizing out-of-sample/historical multiclass Brier."""
    p = np.asarray(probs_matrix, dtype=np.float64)
    if p.ndim != 2 or p.shape[0] < 1 or p.shape[1] < 2:
        raise ValueError("probs_matrix must have shape (N, K) with N >= 1 and K >= 2")
    n_rows, k_outcomes = p.shape
    p = _validate_simplex_matrix(p, n_rows, k_outcomes, "probs_matrix")
    outcomes = _validate_outcome_indices(outcome_indices, n_rows, k_outcomes)

    one_hot = np.zeros((n_rows, k_outcomes), dtype=np.float64)
    one_hot[np.arange(n_rows), outcomes] = 1.0
    log_p = np.log(np.clip(p, 1e-9, 1.0 - 1e-9))

    def _loss(b: float) -> float:
        scaled = np.exp(b * log_p)
        probs = scaled / np.sum(scaled, axis=1, keepdims=True)
        return float(np.mean(np.sum((probs - one_hot) ** 2, axis=1)))

    # Coarse grid sweep guarantees global bracket before golden-section refinement
    grid = np.linspace(float(beta_min), float(beta_max), 31)
    losses = [_loss(float(b)) for b in grid]
    best_i = int(np.argmin(losses))
    lo = float(grid[max(0, best_i - 1)])
    hi = float(grid[min(len(grid) - 1, best_i + 1)])

    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - phi * (hi - lo)
    d = lo + phi * (hi - lo)
    fc = _loss(c)
    fd = _loss(d)
    for _ in range(45):
        if fc < fd:
            hi = d
            d = c
            fd = fc
            c = hi - phi * (hi - lo)
            fc = _loss(c)
        else:
            lo = c
            c = d
            fc = fd
            d = lo + phi * (hi - lo)
            fd = _loss(d)

    return float(round(0.5 * (lo + hi), 10))


def _canonical_entry_hash(
    prev_sha256: str,
    decision_id: str,
    epoch_idx: int,
    p_raw: List[float],
    p_pit_frozen: List[float],
    q_devig: List[float],
    beta_pit: float,
) -> str:
    payload = {
        "prev_sha256": str(prev_sha256),
        "decision_id": str(decision_id),
        "epoch_idx": int(epoch_idx),
        "p_raw": [round(float(x), 12) for x in p_raw],
        "p_pit_frozen": [round(float(x), 12) for x in p_pit_frozen],
        "q_devig": [round(float(x), 12) for x in q_devig],
        "beta_pit": round(float(beta_pit), 10),
    }
    raw_bytes = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(raw_bytes).hexdigest()


def verify_frozen_decision_ledger_integrity(entries: Sequence[Dict[str, Any]]) -> bool:
    """Verify monotonic epoch progression and SHA-256 pre-kickoff hash-chain integrity."""
    if not entries:
        return True
    expected_prev = _GENESIS_HASH
    prev_epoch: Optional[int] = None
    for idx, row in enumerate(entries):
        try:
            epoch_idx = int(row["epoch_idx"])
            prev_sha = str(row["prev_sha256"])
            entry_sha = str(row["entry_sha256"])
            decision_id = str(row["decision_id"])
            p_raw = [float(x) for x in row["p_raw"]]
            p_pit_frozen = [float(x) for x in row["p_pit_frozen"]]
            q_devig = [float(x) for x in row["q_devig"]]
            beta_pit = float(row["beta_pit"])
        except (KeyError, TypeError, ValueError) as exc:
            raise NonAdaptedLedgerError(f"Malformed ledger entry at index {idx}: {exc}") from exc

        if prev_epoch is not None and epoch_idx < prev_epoch:
            raise NonAdaptedLedgerError(
                f"Non-monotonic epoch order at index {idx}: {epoch_idx} < {prev_epoch}"
            )
        if prev_sha != expected_prev:
            raise NonAdaptedLedgerError(
                f"Hash chain link broken at index {idx}: expected prev_sha256={expected_prev}, got {prev_sha}"
            )
        recomputed = _canonical_entry_hash(
            prev_sha256=prev_sha,
            decision_id=decision_id,
            epoch_idx=epoch_idx,
            p_raw=p_raw,
            p_pit_frozen=p_pit_frozen,
            q_devig=q_devig,
            beta_pit=beta_pit,
        )
        if recomputed != entry_sha:
            raise NonAdaptedLedgerError(
                f"Pre-kickoff commitment tampered at index {idx} ({decision_id}): {entry_sha} != {recomputed}"
            )
        expected_prev = entry_sha
        prev_epoch = epoch_idx
    return True


def build_and_audit_pit_decision_ledger(
    decision_ids: Sequence[str],
    epoch_indices: Sequence[int] | np.ndarray,
    raw_probs_matrix: Sequence[Sequence[float]] | np.ndarray,
    devig_market_matrix: Sequence[Sequence[float]] | np.ndarray,
    outcome_indices: Sequence[int] | np.ndarray,
    min_warmup: int = 12,
) -> Dict[str, Any]:
    """Build an append-only F_{t^-}-adapted frozen decision ledger and measure non-adapted drift.

    For every row in epoch e_t, calibration beta_{<e_t} is fitted strictly on settled rows with
    epoch < e_t (never peeking at current or future epochs), and each decision is sealed into a
    pre-kickoff SHA-256 hash chain before outcome revelation. A full-sample retroactive fit on all
    rows quantifies non-adapted hindsight optimism drift.
    """
    p_raw = np.asarray(raw_probs_matrix, dtype=np.float64)
    if p_raw.ndim != 2 or p_raw.shape[0] < 1 or p_raw.shape[1] < 2:
        raise ValueError("raw_probs_matrix must have shape (N, K) with N >= 1 and K >= 2")
    n_rows, k_outcomes = p_raw.shape
    p_raw = _validate_simplex_matrix(p_raw, n_rows, k_outcomes, "raw_probs_matrix")
    q_devig = _validate_simplex_matrix(devig_market_matrix, n_rows, k_outcomes, "devig_market_matrix")
    outcomes = _validate_outcome_indices(outcome_indices, n_rows, k_outcomes)

    if len(decision_ids) != n_rows:
        raise ValueError(f"decision_ids length {len(decision_ids)} != {n_rows}")

    epochs_raw = list(epoch_indices) if not isinstance(epoch_indices, np.ndarray) else epoch_indices
    if any(isinstance(v, bool) for v in epochs_raw):
        raise ValueError("epoch_indices cannot contain booleans")
    epochs_float = np.asarray(epochs_raw, dtype=np.float64)
    if epochs_float.shape != (n_rows,) or not np.all(np.isfinite(epochs_float)) or not np.all(epochs_float == np.floor(epochs_float)):
        raise ValueError("epoch_indices must be finite 1D integers of length N")
    epochs = epochs_float.astype(np.int64)
    if np.any(np.diff(epochs) < 0):
        raise NonAdaptedLedgerError("epoch_indices must be non-decreasing for causal PIT adaptation")

    epoch_beta_cache: Dict[int, float] = {}
    pit_probs = np.empty_like(p_raw)
    entries: List[Dict[str, Any]] = []
    prev_sha = _GENESIS_HASH

    for i in range(n_rows):
        e_t = int(epochs[i])
        if e_t not in epoch_beta_cache:
            past_mask = epochs < e_t
            if int(np.sum(past_mask)) < int(min_warmup):
                epoch_beta_cache[e_t] = 1.0
            else:
                epoch_beta_cache[e_t] = fit_simplex_temperature(p_raw[past_mask], outcomes[past_mask])
        beta_pit = epoch_beta_cache[e_t]
        p_pit_row = apply_simplex_temperature(p_raw[i], beta_pit)
        pit_probs[i] = p_pit_row

        p_raw_list = [round(float(x), 12) for x in p_raw[i]]
        p_pit_list = [round(float(x), 12) for x in p_pit_row]
        q_devig_list = [round(float(x), 12) for x in q_devig[i]]
        entry_sha = _canonical_entry_hash(
            prev_sha256=prev_sha,
            decision_id=str(decision_ids[i]),
            epoch_idx=e_t,
            p_raw=p_raw_list,
            p_pit_frozen=p_pit_list,
            q_devig=q_devig_list,
            beta_pit=beta_pit,
        )
        entries.append(
            {
                "decision_id": str(decision_ids[i]),
                "epoch_idx": e_t,
                "p_raw": p_raw_list,
                "p_pit_frozen": p_pit_list,
                "q_devig": q_devig_list,
                "beta_pit": round(float(beta_pit), 10),
                "outcome_idx": int(outcomes[i]),
                "prev_sha256": prev_sha,
                "entry_sha256": entry_sha,
            }
        )
        prev_sha = entry_sha

    integrity_ok = verify_frozen_decision_ledger_integrity(entries)
    beta_retro = fit_simplex_temperature(p_raw, outcomes)
    p_retro = apply_simplex_temperature(p_raw, beta_retro)

    one_hot = np.zeros((n_rows, k_outcomes), dtype=np.float64)
    one_hot[np.arange(n_rows), outcomes] = 1.0

    pit_brier = float(np.mean(np.sum((pit_probs - one_hot) ** 2, axis=1)))
    retro_brier = float(np.mean(np.sum((p_retro - one_hot) ** 2, axis=1)))
    max_l_inf = float(np.max(np.abs(pit_probs - p_retro)))

    return {
        "n": int(n_rows),
        "k_outcomes": int(k_outcomes),
        "min_warmup": int(min_warmup),
        "pit_multiclass_brier": pit_brier,
        "retroactive_non_adapted_brier": retro_brier,
        "non_adapted_optimism_drift": float(pit_brier - retro_brier),
        "max_prob_restatement_l_inf": max_l_inf,
        "beta_retro": float(beta_retro),
        "ledger_integrity_ok": integrity_ok,
        "head_sha256": prev_sha,
        "entries": entries,
    }


def confidence_blended_friction_kelly(
    p_pit: float,
    q_devig: float,
    american_odds: float,
    confidence_weight: float = 0.5,
    max_confidence_weight: float = 0.75,
    base_threshold: float = 0.015,
    longshot_friction_coeff: float = 0.12,
    market_friction: float = 0.0,
    kelly_fraction: float = 0.25,
    max_stake_fraction: float = 0.03,
    max_divergence: float = 0.12,
) -> Dict[str, Any]:
    """Price known longshot/market frictions into threshold tau_req and size via confidence-blended Kelly."""
    p_m = float(p_pit)
    q_m = float(q_devig)
    if not (0.0 < p_m < 1.0) or not (0.0 < q_m < 1.0):
        raise ValueError("p_pit and q_devig must lie strictly in (0, 1)")
    breakeven = american_to_raw_implied(float(american_odds))
    assert isinstance(breakeven, float)

    w_c = min(max(float(confidence_weight), 0.0), float(max_confidence_weight))
    p_blend = (1.0 - w_c) * q_m + w_c * p_m
    claimed_edge = p_m - q_m
    quarantined = claimed_edge > float(max_divergence)

    longshot_penalty = float(longshot_friction_coeff) * (max(0.0, 0.50 - q_m) ** 2)
    tau_req = float(base_threshold) + longshot_penalty + float(market_friction)
    net_edge_vs_vig = p_blend - breakeven
    edge_vs_devig = p_blend - q_m

    if quarantined:
        approved = False
        reason = "PASS_MODEL_DIVERGENCE_AUDIT"
    elif net_edge_vs_vig < tau_req:
        approved = False
        reason = "PASS_BELOW_FRICTION_THRESHOLD"
    else:
        approved = True
        reason = "APPROVED_FRICTION_CLEARED"

    odds_f = float(american_odds)
    b = (100.0 / (-odds_f)) if odds_f < 0.0 else (odds_f / 100.0)
    full_kelly = max(0.0, (p_blend * b - (1.0 - p_blend)) / b)
    stake_fraction = min(float(max_stake_fraction), float(kelly_fraction) * full_kelly) if approved else 0.0

    return {
        "approved": approved,
        "quarantined": quarantined,
        "reason": reason,
        "confidence_weight_applied": round(w_c, 6),
        "p_blend": round(p_blend, 6),
        "claimed_edge": round(claimed_edge, 6),
        "breakeven_prob": round(breakeven, 6),
        "tau_req": round(tau_req, 6),
        "net_edge_vs_vig": round(net_edge_vs_vig, 6),
        "edge_vs_devig": round(edge_vs_devig, 6),
        "kelly_fraction_full": round(full_kelly, 6),
        "stake_fraction": round(stake_fraction, 6),
    }


def evaluate_event_gated_inplay_entry(
    p_pre_pit: float,
    q_pre_devig: float,
    p_live_cond: float,
    q_live_devig: float,
    live_american_odds: float,
    remaining_info_ratio: float,
    material_event_occurred: bool,
    event_type: Optional[str] = None,
    min_innovation_edge: float = 0.025,
    min_vig_edge: float = 0.015,
    max_divergence: float = 0.12,
) -> Dict[str, Any]:
    """Block un-gated pre-event disagreement re-observation; require fresh event + innovation edge."""
    for name, val in (
        ("p_pre_pit", p_pre_pit),
        ("q_pre_devig", q_pre_devig),
        ("p_live_cond", p_live_cond),
        ("q_live_devig", q_live_devig),
    ):
        if not (0.0 < float(val) < 1.0):
            raise ValueError(f"{name} must lie strictly in (0, 1)")

    breakeven = american_to_raw_implied(float(live_american_odds))
    assert isinstance(breakeven, float)

    r_clip = min(max(float(remaining_info_ratio), 0.0), 1.0)
    pre_disagreement = float(p_pre_pit) - float(q_pre_devig)
    delta_carry = math.sqrt(r_clip) * pre_disagreement
    live_disagreement = float(p_live_cond) - float(q_live_devig)
    delta_innov = live_disagreement - delta_carry
    vig_edge = float(p_live_cond) - breakeven

    event_clean = str(event_type).strip() if event_type is not None else ""
    if not material_event_occurred or not event_clean:
        return {
            "approved": False,
            "reason": "BLOCKED_PRE_EVENT_DISAGREEMENT_REOBSERVATION",
            "event_type": event_clean or None,
            "remaining_info_ratio": round(r_clip, 6),
            "delta_carry": round(delta_carry, 6),
            "delta_innov": round(delta_innov, 6),
            "vig_edge": round(vig_edge, 6),
            "live_divergence": round(live_disagreement, 6),
        }

    if live_disagreement > float(max_divergence):
        reason = "PASS_LIVE_DIVERGENCE_AUDIT"
        approved = False
    elif delta_innov < float(min_innovation_edge):
        reason = "BLOCKED_INSUFFICIENT_INNOVATION_EDGE"
        approved = False
    elif vig_edge < float(min_vig_edge):
        reason = "BLOCKED_BELOW_LIVE_VIG_FLOOR"
        approved = False
    else:
        reason = "APPROVED_EVENT_GATED_INNOVATION"
        approved = True

    return {
        "approved": approved,
        "reason": reason,
        "event_type": event_clean,
        "remaining_info_ratio": round(r_clip, 6),
        "delta_carry": round(delta_carry, 6),
        "delta_innov": round(delta_innov, 6),
        "vig_edge": round(vig_edge, 6),
        "live_divergence": round(live_disagreement, 6),
    }


def _norm_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z * _INV_SQRT_2)


def _norm_pdf(z: float) -> float:
    return math.exp(-0.5 * z * z) * _INV_SQRT_2PI


def _norm_ppf(p: float) -> float:
    """High-precision standard normal inverse CDF (Acklam approximation + Halley refinement)."""
    if not (0.0 < p < 1.0):
        raise ValueError(f"p must lie strictly in (0, 1), got {p}")

    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )

    p_low = 0.02425
    p_high = 1.0 - p_low
    if p < p_low:
        q = math.sqrt(-2.0 * math.log(p))
        z = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    elif p <= p_high:
        q = p - 0.5
        r = q * q
        z = (
            (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
            / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
        )
    else:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        z = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )

    # Single Halley step drives |Phi(z) - p| < 1e-14
    err = _norm_cdf(z) - p
    u = err / _norm_pdf(z)
    z -= u / (1.0 + 0.5 * z * u)
    return float(z)


def absorbed_martingale_local_vol(
    p: float,
    info_rate_nu: float = 1.0,
    remaining_info_R: float = 1.0,
) -> float:
    """Normal-threshold Brownian information-clock local vol: Sigma_t(p) = phi(Phi^{-1}(p))*sqrt(nu/R)."""
    if not math.isfinite(p) or not math.isfinite(info_rate_nu) or not math.isfinite(remaining_info_R):
        raise ValueError("Inputs to absorbed_martingale_local_vol must be finite")
    if info_rate_nu < 0.0:
        raise ValueError("info_rate_nu must be >= 0")
    if remaining_info_R <= 0.0:
        raise ValueError("remaining_info_R must be > 0")
    if p <= 0.0 or p >= 1.0:
        return 0.0
    z = _norm_ppf(float(p))
    return float(_norm_pdf(z) * math.sqrt(float(info_rate_nu) / float(remaining_info_R)))


def evaluate_first_crossing_cashout(
    p_live_cond: float,
    q_live_bid: float,
    half_spread: float = 0.01,
    remaining_info_R: float = 0.5,
    z_buffer: float = 0.5,
    min_margin: float = 0.02,
) -> Dict[str, Any]:
    """Evaluate model-aware first-crossing cash-out when market bid overshoots fair value."""
    p_val = float(p_live_cond)
    q_bid = float(q_live_bid)
    if not (0.0 <= p_val <= 1.0) or not (0.0 <= q_bid <= 1.0):
        raise ValueError("p_live_cond and q_live_bid must lie inside [0, 1]")
    if remaining_info_R <= 0.0:
        raise ValueError("remaining_info_R must be > 0")

    sigma_local = absorbed_martingale_local_vol(p_val, info_rate_nu=1.0, remaining_info_R=remaining_info_R)
    overshoot = q_bid - p_val
    required_margin = max(float(min_margin), float(half_spread) + float(z_buffer) * sigma_local)
    cashout_triggered = overshoot >= required_margin

    return {
        "cashout_triggered": cashout_triggered,
        "action": "CASH_OUT_FIRST_CROSSING" if cashout_triggered else "HOLD",
        "overshoot": round(overshoot, 6),
        "required_margin": round(required_margin, 6),
        "sigma_local": round(sigma_local, 6),
    }


__all__ = [
    "NonAdaptedLedgerError",
    "absorbed_martingale_local_vol",
    "american_to_raw_implied",
    "apply_simplex_temperature",
    "audit_raw_vs_devig_brier",
    "build_and_audit_pit_decision_ledger",
    "confidence_blended_friction_kelly",
    "decimal_to_raw_implied",
    "devig_odds_to_simplex",
    "evaluate_event_gated_inplay_entry",
    "evaluate_first_crossing_cashout",
    "fit_simplex_temperature",
    "verify_frozen_decision_ledger_integrity",
]
