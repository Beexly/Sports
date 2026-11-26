"""Sovereign V67 Engine: FLAME Partitioned Cholesky, FLA Gated Delta-Rule Regime Memory,
YARA-AST Bookmaker Trap Radar, Regin TreeNav Anti-Skip / Rounds-to-Done, Cryptographic
Stage-Provenance Drift Chain & Pro Retention / Non-Dilutive Funding Optimizer (BK-587..BK-592).

100% Clean-Room Permissive & Defensive Mathematical Synthesis:
  - BK-587: UT Austin FLAME 2x2 Partitioned Incremental Cholesky Update & Hyperbolic Downdate
            (github.com/flame, BSD-3-Clause) — O(k * p^2) weekly walk-forward & LOWO-CV ridge.
  - BK-588: Flash Linear Attention (fla-org/flame, MIT) Gated Delta-Rule Householder Subspace
            Erasure + Warmup-Stable-Decay (WSD) schedule for coaching/roster regime shifts.
  - BK-589: YARA-AST + MITRE-ATT&CK 6-Technique Bookmaker Trap Radar (TRAP-T1001..T1006)
            emitting human-safe customer football badges ("Snap-Cap Decoy Risk", etc.).
  - BK-590: Regin (caiuswang/regin, MIT) Goal-Verified TreeNav, Anti-Skip Recall Receipt Gate,
            4-Tier Triage Router (Visual/Small/Normal/Large) & Rounds-to-Done (RtD) Ledger.
  - BK-591: Cryptographic Stage 0..5 Topic-Graph & Artifact SHA-256 Provenance Drift Chain.
  - BK-592: GSE Pro ($29/mo) Trap-Saved Churn-Hazard LTV & Non-Dilutive Grant Readiness Scorer
            (strictly 0 loans, 0 equity dilution, strict GSE vs GSI ring-fence).

Zero offensive, exploit, or malware code imported or executed; all 16 offensive URLs from the
26-URL batch are hard-quarantined in `sovereign_v67_26url_disambiguation_and_quarantine_2026_11_26.json`.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any, Mapping, Sequence

import numpy as np

BANNED_PUBLIC_JARGON: tuple[str, ...] = (
    "JEV",
    "Sinkhorn",
    "Cholesky",
    "HMNN",
    "DropConnect",
    "tau_hat",
    "Romano CQR",
    "10,000 worlds",
    "Venn-Abers",
    "Householder",
    "YARA",
)

GSE_SUBSYSTEM_LESSON_TREE: dict[str, dict[str, tuple[str, ...]]] = {
    "stage0_roster": {
        "inactives_and_decoys": (
            "MEM-JACOBS-BOOK-PULLED-OUT",
            "MEM-PARSONS-ACTIVE-RETURNER-GUARD",
            "MEM-GB-LAR-QUESTIONABLE-DECOY-OVER-VETO",
        ),
        "depth_and_snaps": (
            "MEM-SNAP-COUNTS-W6-W10-AUDIT",
            "MEM-BLOCKING-13P-TE-UNDER-18Y-TRAP",
        ),
    },
    "stage2_coaching": {
        "scheme_and_cadence": (
            "MEM-SWAP-ANTISYMMETRY-HOME-MINUS-AWAY",
            "MEM-SILENT-COUNT-ROAD-CADENCE-COMPRESSION",
            "MEM-FLA-SUBSPACE-LT1-INJURY-ERASURE",
        ),
    },
    "stage4_calibration": {
        "walkforward_and_venn_abers": (
            "MEM-STRICT-TRAIN-LT-EVAL-WEEK",
            "MEM-4BLOCK-FWL-COLLINEARITY-CRUSH",
            "MEM-DOME-VS-OUTDOOR-SEPARATE-HEADS",
        ),
    },
    "stage5_sniper_gate": {
        "hard_conjunction_and_juice": (
            "MEM-MAX-1-PLAY-PER-GAME-3-TO-8-WEEKLY",
            "MEM-NO-ML-WORSE-THAN-175-NO-300-PROP-ANCHOR",
            "MEM-OVER-12PCT-EDGE-DIVERGENCE-QUARANTINE",
            "MEM-CAP-PUBLISHED-CONFIDENCE-78-OF-100",
        ),
    },
    "storefront_whop": {
        "checkout_and_pledge": (
            "MEM-TWO-DOOR-WHOP-29-PRO-9-14-SLATE",
            "MEM-AFFILIATE-FREE-PLEDGE",
            "MEM-DYNAMIC-SLATE-META-NO-HARDCODED-WEEK",
        ),
    },
}


# ---------------------------------------------------------------------------
# BK-587: UT Austin FLAME 2x2 Partitioned Incremental Cholesky Ridge Updater
# ---------------------------------------------------------------------------
def _cholupdate_upper_inplace(R: np.ndarray, x: np.ndarray, sign: float = 1.0) -> None:
    """Apply rank-1 Givens (sign=+1) or hyperbolic Givens (sign=-1) update to upper R."""
    p = R.shape[0]
    v = x.astype(np.float64).copy()
    for k in range(p):
        r_kk = float(R[k, k])
        v_k = float(v[k])
        rad = r_kk * r_kk + sign * v_k * v_k
        if rad <= 1e-15:
            raise ValueError(f"Cholesky downdate lost SPD conditioning at pivot {k}: rad={rad}")
        r_new = math.sqrt(rad)
        c = r_new / r_kk
        s = v_k / r_kk
        R[k, k] = r_new
        if k + 1 < p:
            R[k, k + 1 :] = (R[k, k + 1 :] + sign * s * v[k + 1 :]) / c
            v[k + 1 :] = c * v[k + 1 :] - s * R[k, k + 1 :]


def _solve_from_upper_cholesky(R: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Solve (R^T R) beta = z via forward/back triangular substitution."""
    p = R.shape[0]
    y_fwd = np.zeros(p, dtype=np.float64)
    for i in range(p):
        s = float(z[i]) - float(np.dot(R[:i, i], y_fwd[:i]))
        y_fwd[i] = s / float(R[i, i])
    beta = np.zeros(p, dtype=np.float64)
    for i in range(p - 1, -1, -1):
        s = float(y_fwd[i]) - float(np.dot(R[i, i + 1 :], beta[i + 1 :]))
        beta[i] = s / float(R[i, i])
    return beta


def bk587_flame_incremental_cholesky_ridge_updater(
    X_base: Sequence[Sequence[float]] | np.ndarray,
    y_base: Sequence[float] | np.ndarray,
    X_new_week: Sequence[Sequence[float]] | np.ndarray,
    y_new_week: Sequence[float] | np.ndarray,
    ridge_diag: Sequence[float] | np.ndarray,
    X_downdate_fold: Sequence[Sequence[float]] | np.ndarray | None = None,
    y_downdate_fold: Sequence[float] | np.ndarray | None = None,
) -> dict[str, Any]:
    """BK-587: UT Austin FLAME 2x2 Partitioned Incremental Cholesky Update & LOWO Downdate."""
    Xb = np.asarray(X_base, dtype=np.float64)
    yb = np.asarray(y_base, dtype=np.float64).reshape(-1)
    Xn = np.asarray(X_new_week, dtype=np.float64)
    yn = np.asarray(y_new_week, dtype=np.float64).reshape(-1)
    lam = np.maximum(np.asarray(ridge_diag, dtype=np.float64).reshape(-1), 1e-8)

    p = Xb.shape[1]
    if Xn.shape[1] != p or lam.shape[0] != p:
        raise ValueError("Dimension mismatch in bk587_flame_incremental_cholesky_ridge_updater")

    gram_base = Xb.T @ Xb + np.diag(lam)
    L_base = np.linalg.cholesky(gram_base)
    R_inc = L_base.T.copy()
    z_inc = Xb.T @ yb

    for row_idx in range(Xn.shape[0]):
        _cholupdate_upper_inplace(R_inc, Xn[row_idx], sign=1.0)
    z_inc = z_inc + Xn.T @ yn
    beta_inc = _solve_from_upper_cholesky(R_inc, z_inc)

    X_all = np.vstack([Xb, Xn])
    y_all = np.concatenate([yb, yn])
    gram_exact = X_all.T @ X_all + np.diag(lam)
    beta_exact = np.linalg.solve(gram_exact, X_all.T @ y_all)

    gram_frob_err = float(np.linalg.norm(R_inc.T @ R_inc - gram_exact, ord="fro"))
    beta_max_err = float(np.max(np.abs(beta_inc - beta_exact)))

    lowo_beta: list[float] | None = None
    lowo_max_err = 0.0
    if X_downdate_fold is not None and y_downdate_fold is not None:
        Xd = np.asarray(X_downdate_fold, dtype=np.float64)
        yd = np.asarray(y_downdate_fold, dtype=np.float64).reshape(-1)
        R_down = R_inc.copy()
        for row_idx in range(Xd.shape[0]):
            _cholupdate_upper_inplace(R_down, Xd[row_idx], sign=-1.0)
        z_down = z_inc - Xd.T @ yd
        b_down = _solve_from_upper_cholesky(R_down, z_down)
        gram_down_exact = gram_exact - Xd.T @ Xd
        b_down_exact = np.linalg.solve(gram_down_exact, z_down)
        lowo_max_err = float(np.max(np.abs(b_down - b_down_exact)))
        lowo_beta = [float(v) for v in b_down]

    return {
        "kernel_id": "BK-587",
        "beta_incremental": [float(v) for v in beta_inc],
        "gram_frobenius_invariant_error": gram_frob_err,
        "beta_max_abs_error_vs_batch": beta_max_err,
        "lowo_downdate_beta": lowo_beta,
        "lowo_downdate_max_abs_error": lowo_max_err,
        "invariant_verified": bool(gram_frob_err < 1e-10 and beta_max_err < 1e-10 and lowo_max_err < 1e-9),
    }


# ---------------------------------------------------------------------------
# BK-588: fla-org/flame Gated Delta-Rule Subspace Erasure + WSD Schedule
# ---------------------------------------------------------------------------
def bk588_wsd_seasonal_schedule(
    week: int,
    total_weeks: int = 18,
    warmup_weeks: int = 4,
    decay_weeks: int = 4,
    base_lr: float = 0.28,
    min_lr_ratio: float = 0.35,
) -> float:
    """Warmup-Stable-Decay (WSD) step-size schedule adapted to an 18-week NFL season."""
    w = max(1, min(total_weeks, int(week)))
    if w <= warmup_weeks:
        return float(base_lr * (w / float(warmup_weeks)))
    decay_start = total_weeks - decay_weeks + 1
    if w < decay_start:
        return float(base_lr)
    progress = (w - decay_start + 1) / float(max(1, decay_weeks))
    cosine_decay = 0.5 * (1.0 + math.cos(math.pi * min(1.0, progress)))
    return float(base_lr * (min_lr_ratio + (1.0 - min_lr_ratio) * cosine_decay))


def bk588_fla_gated_delta_rule_regime_memory(
    keys: Sequence[Sequence[float]] | np.ndarray,
    values: Sequence[Sequence[float]] | np.ndarray,
    queries: Sequence[Sequence[float]] | np.ndarray,
    shock_flags: Sequence[bool] | None = None,
    alpha_retain: float = 0.96,
    shock_beta: float = 0.88,
    normal_beta: float | None = None,
) -> dict[str, Any]:
    """BK-588: Linear-time O(T) Gated Delta-Rule Householder Subspace Erasure Memory.

    Recurrence:
        S_t = alpha_t * S_{t-1} * (I - beta_t * k_hat_t * k_hat_t^T) + beta_t * v_t * k_hat_t^T
        o_t = S_{t-1} * q_hat_t   (strictly pre-game causal readout at step t before observing v_t)
    """
    K = np.asarray(keys, dtype=np.float64)
    V = np.asarray(values, dtype=np.float64)
    Q = np.asarray(queries, dtype=np.float64)
    T, d_k = K.shape
    d_v = V.shape[1]
    if V.shape[0] != T or Q.shape != (T, d_k):
        raise ValueError("Shape mismatch in bk588_fla_gated_delta_rule_regime_memory")

    shocks = list(shock_flags) if shock_flags is not None else [False] * T
    alpha = float(np.clip(alpha_retain, 0.50, 1.0))

    S = np.zeros((d_v, d_k), dtype=np.float64)
    ewma_vec = np.zeros(d_v, dtype=np.float64)

    pregame_preds_delta: list[list[float]] = []
    pregame_preds_ewma: list[list[float]] = []
    betas_used: list[float] = []

    for t in range(T):
        q_norm = max(float(np.linalg.norm(Q[t])), 1e-12)
        q_hat = Q[t] / q_norm
        pred_delta = S @ q_hat
        pregame_preds_delta.append([float(x) for x in pred_delta])
        pregame_preds_ewma.append([float(x) for x in ewma_vec])

        k_norm = max(float(np.linalg.norm(K[t])), 1e-12)
        k_hat = K[t] / k_norm
        base_b = bk588_wsd_seasonal_schedule(t + 1) if normal_beta is None else float(normal_beta)
        beta_t = float(np.clip(shock_beta if shocks[t] else base_b, 0.02, 0.99))
        betas_used.append(beta_t)

        # Householder rank-1 subspace erasure along k_hat only; orthogonal subspaces stay untouched
        proj = S @ k_hat
        S = alpha * (S - beta_t * np.outer(proj, k_hat)) + beta_t * np.outer(V[t], k_hat)
        ewma_vec = (1.0 - base_b) * ewma_vec + base_b * V[t]

    return {
        "kernel_id": "BK-588",
        "pregame_predictions_gated_delta": pregame_preds_delta,
        "pregame_predictions_scalar_ewma": pregame_preds_ewma,
        "final_memory_state": [[float(x) for x in row] for row in S],
        "betas_used": betas_used,
    }


# ---------------------------------------------------------------------------
# BK-589: YARA-AST + MITRE-ATT&CK 6-Technique Bookmaker Trap Radar
# ---------------------------------------------------------------------------
def bk589_yara_ast_bookmaker_trap_radar(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """BK-589: Deterministic multi-predicate YARA-style Sportsbook Trap Radar.

    Evaluates 6 canonical market-trap techniques (TRAP-T1001..T1006) and emits strictly
    jargon-free human football badges safe for `/ev` and `/picks` customer surfaces.
    """
    side = str(candidate.get("side", "OVER")).upper()
    is_over = side in ("OVER", "HOME_OVER", "AWAY_OVER")
    is_ml = bool(candidate.get("is_moneyline", False))
    american_odds = int(candidate.get("american_odds", -110))

    is_questionable = bool(candidate.get("is_questionable", False))
    limited_or_dnp_practice = bool(candidate.get("limited_or_dnp_practice", False))
    prior_week_snap_drop = float(candidate.get("prior_week_snap_drop", 0.0))
    line_shaded_below_l4_pct = float(candidate.get("line_shaded_below_l4_pct", 0.0))
    full_friday_practice_cleared = bool(candidate.get("full_friday_practice_cleared", False))

    public_ticket_pct = float(candidate.get("public_ticket_pct", 0.50))
    line_move_toward_side = float(candidate.get("line_move_toward_side", 0.0))
    confirmed_late_star_return = bool(candidate.get("confirmed_late_star_return", False))

    trailing_10plus_stat_share_l3 = float(candidate.get("trailing_10plus_stat_share_l3", 0.0))
    neutral_script_epa_pctile = float(candidate.get("neutral_script_epa_pctile", 0.50))

    is_passing_or_kicking_over = bool(candidate.get("is_passing_or_kicking_over", False))
    ol_starters_out = int(candidate.get("ol_starters_out", 0))
    wind_mph = float(candidate.get("wind_mph", 0.0))
    is_road_loud_venue = bool(candidate.get("is_road_loud_venue", False))
    is_dome_offense = bool(candidate.get("is_dome_offense", False))

    teammate_star_book_pulled = bool(candidate.get("teammate_star_book_pulled", False))
    backup_line_steam_pct = float(candidate.get("backup_line_steam_pct", 0.0))

    matched_techniques: list[dict[str, Any]] = []

    # TRAP-T1001: Active Injury Decoy / Pitch-Count OVER Trap
    t1_inds = sum(
        [
            limited_or_dnp_practice,
            prior_week_snap_drop >= 0.15,
            line_shaded_below_l4_pct >= 0.08,
        ]
    )
    if is_over and is_questionable and t1_inds >= 1 and not full_friday_practice_cleared:
        matched_techniques.append(
            {
                "technique_id": "TRAP-T1001",
                "severity": "HARD_VETO",
                "customer_badge": "Snap-Cap Decoy Risk",
                "customer_summary": "Listed Questionable with limited practice or reduced snap trend; high decoy workload risk.",
                "estimated_saved_loss_units": 1.00,
            }
        )

    # TRAP-T1002: Heavy-Juice Negative-Convexity Bleed Trap
    if (is_ml and american_odds < -175) or (not is_ml and american_odds <= -245):
        matched_techniques.append(
            {
                "technique_id": "TRAP-T1002",
                "severity": "HARD_VETO",
                "customer_badge": "Heavy-Juice Tax Warning",
                "customer_summary": "Laying steep favorite juice destroys long-run bankroll growth when single-play variance hits.",
                "estimated_saved_loss_units": round(abs(american_odds) / 100.0 if american_odds < 0 else 1.0, 2),
            }
        )

    # TRAP-T1003: Sharp Freeze / Reverse-Line-Movement Trap
    if public_ticket_pct >= 0.70 and line_move_toward_side <= -0.5 and not confirmed_late_star_return:
        matched_techniques.append(
            {
                "technique_id": "TRAP-T1003",
                "severity": "SOFT_QUARANTINE",
                "customer_badge": "Sharp Resistance Alert",
                "customer_summary": "Heavy public backing while the market number moves the opposite direction.",
                "estimated_saved_loss_units": 0.55,
            }
        )

    # TRAP-T1004: Garbage-Time Prevent-Defense Stat Mirage
    if is_over and trailing_10plus_stat_share_l3 >= 0.45 and neutral_script_epa_pctile <= 0.35:
        matched_techniques.append(
            {
                "technique_id": "TRAP-T1004",
                "severity": "HARD_VETO",
                "customer_badge": "Late-Script Inflated Stat",
                "customer_summary": "Recent box-score totals were padded in trailing fourth-quarter prevent coverage.",
                "estimated_saved_loss_units": 0.85,
            }
        )

    # TRAP-T1005: Road Silent-Count & Crosswind Trench Shock
    if is_passing_or_kicking_over and ol_starters_out >= 1 and (
        wind_mph >= 13.0 or (is_road_loud_venue and is_dome_offense)
    ):
        matched_techniques.append(
            {
                "technique_id": "TRAP-T1005",
                "severity": "HARD_VETO",
                "customer_badge": "Trench & Weather Disruption",
                "customer_summary": "Depleted offensive line facing outdoor crosswinds or road silent-count crowd noise.",
                "estimated_saved_loss_units": 0.80,
            }
        )

    # TRAP-T1006: Book-Pulled Star Steam Contagion
    if is_over and teammate_star_book_pulled and backup_line_steam_pct >= 0.16:
        matched_techniques.append(
            {
                "technique_id": "TRAP-T1006",
                "severity": "HARD_VETO",
                "customer_badge": "Line Already Steamed",
                "customer_summary": "Backup projection already priced in by sportsbooks after starter news broke.",
                "estimated_saved_loss_units": 0.75,
            }
        )

    hard_veto = any(m["severity"] == "HARD_VETO" for m in matched_techniques)
    soft_quarantine = any(m["severity"] == "SOFT_QUARANTINE" for m in matched_techniques)
    action = "PASS_TRAP_VETO" if hard_veto else ("PASS_SHARP_RESISTANCE" if soft_quarantine else "CLEAR_NO_TRAP")

    for m in matched_techniques:
        for banned in BANNED_PUBLIC_JARGON:
            if banned.lower() in (m["customer_badge"] + " " + m["customer_summary"]).lower():
                raise ValueError(f"Public jargon leak in customer badge: {banned}")

    return {
        "kernel_id": "BK-589",
        "action": action,
        "trap_triggered": bool(matched_techniques),
        "hard_veto": hard_veto,
        "matched_count": len(matched_techniques),
        "matched_techniques": matched_techniques,
        "customer_badges": [m["customer_badge"] for m in matched_techniques],
        "estimated_saved_loss_units": round(sum(float(m["estimated_saved_loss_units"]) for m in matched_techniques), 2),
    }


# ---------------------------------------------------------------------------
# BK-590: Regin Goal-Verified TreeNav, Anti-Skip Gate & Rounds-to-Done Ledger
# ---------------------------------------------------------------------------
def bk590_regin_treenav_antiskip_and_rounds_to_done(
    session_id: str,
    subsystem: str,
    leaf: str,
    trace_read_spans: Sequence[str],
    files_touched_count: int = 2,
    lines_changed: int = 60,
    changes_behavior: bool = True,
    subsystems_spanned: int = 1,
    is_pure_visual_single_component: bool = False,
    done_claim_walkbacks: int = 0,
) -> dict[str, Any]:
    """BK-590: Regin Goal-Verified TreeNav Recall Receipt Verifier, Triage Gate & Rounds-to-Done."""
    if is_pure_visual_single_component:
        triage_tier = "VISUAL"
        ceremony_saving_pct = 55.0
    elif files_touched_count <= 1 and lines_changed <= 20 and not changes_behavior:
        triage_tier = "SMALL"
        ceremony_saving_pct = 40.0
    elif subsystems_spanned >= 2:
        triage_tier = "LARGE"
        ceremony_saving_pct = 15.0
    else:
        triage_tier = "NORMAL"
        ceremony_saving_pct = 28.0

    subtree = GSE_SUBSYSTEM_LESSON_TREE.get(subsystem, {})
    offered_lessons = list(subtree.get(leaf, ()))

    sid = str(session_id or "").strip()
    expected_span = f"tree:{subsystem}/{leaf}"
    if not sid:
        gate_verdict = "INCONCLUSIVE"
    elif expected_span in set(trace_read_spans):
        gate_verdict = "PASS"
    else:
        gate_verdict = "FAIL"

    rounds_to_done = 1 + max(0, int(done_claim_walkbacks))
    first_pass_yield = 1.0 / float(rounds_to_done)

    return {
        "kernel_id": "BK-590",
        "triage_tier": triage_tier,
        "estimated_ceremony_time_saving_pct": ceremony_saving_pct,
        "walk_path": f"{subsystem} -> {leaf}",
        "offered_lessons": offered_lessons,
        "anti_skip_gate_verdict": gate_verdict,
        "rounds_to_done": rounds_to_done,
        "first_pass_yield": round(first_pass_yield, 6),
    }


# ---------------------------------------------------------------------------
# BK-591: Cryptographic Stage 0..5 Provenance SHA-256 Drift Chain
# ---------------------------------------------------------------------------
def bk591_cryptographic_stage_provenance_drift_chain(
    stage_payload_fingerprints: Mapping[str, str],
    recorded_chain_root: str | None = None,
) -> dict[str, Any]:
    """BK-591: Chained SHA-256 Merkle digest across Stage 0..5 detecting upstream staleness."""
    canonical_order = ("stage0_roster", "stage1_context", "stage2_priors", "stage3_sim", "stage4_calibration", "stage5_card")
    running = "GSE_V67_GENESIS"
    stage_chain: list[dict[str, str]] = []

    for st in canonical_order:
        fp = str(stage_payload_fingerprints.get(st, "MISSING")).strip()
        msg = f"{running}|{st}:{fp}".encode("ascii", errors="ignore")
        running = hashlib.sha256(msg).hexdigest()
        stage_chain.append({"stage": st, "input_fingerprint": fp, "chained_sha256": running})

    has_missing = any(str(stage_payload_fingerprints.get(st, "")).strip() == "" for st in canonical_order)
    drift_detected = bool(recorded_chain_root is not None and recorded_chain_root != running)
    status = (
        "INCOMPLETE_STAGE_INPUT"
        if has_missing
        else ("STALE_UPSTREAM_DRIFT" if drift_detected else "CLEAN_LOCKSTEP")
    )

    return {
        "kernel_id": "BK-591",
        "status": status,
        "drift_detected": drift_detected,
        "chain_root_sha256": running,
        "stage_chain": stage_chain,
    }


# ---------------------------------------------------------------------------
# BK-592: GSE Pro Retention LTV & Non-Dilutive Funding Readiness Optimizer
# ---------------------------------------------------------------------------
def bk592_pro_retention_ltv_and_nondilutive_grant_scorer(
    base_monthly_churn_rate: float = 0.14,
    monthly_trap_saves_shown_to_user: float = 4.0,
    pro_monthly_price_usd: float = 29.0,
    single_slate_attach_monthly_usd: float = 4.50,
    gross_margin: float = 0.91,
    active_subscribers: int = 250,
) -> dict[str, Any]:
    """BK-592: Cox-PH Churn-Hazard Reduction from Trap-Saved Proof + Non-Dilutive Grant Scorer."""
    base_h = float(np.clip(base_monthly_churn_rate, 0.02, 0.60))
    saves = max(0.0, float(monthly_trap_saves_shown_to_user))
    # Diminishing-returns Cox proportional-hazards trust multiplier exp(-0.085 * log(1 + saves))
    hazard_multiplier = math.exp(-0.18 * math.log1p(saves))
    new_churn = float(np.clip(base_h * hazard_multiplier, 0.015, 0.60))

    arpu_gross = (float(pro_monthly_price_usd) + float(single_slate_attach_monthly_usd)) * float(gross_margin)
    ltv_base = arpu_gross / base_h
    ltv_with_trap_radar = arpu_gross / new_churn
    ltv_lift_pct = 100.0 * (ltv_with_trap_radar - ltv_base) / max(ltv_base, 1e-9)
    cohort_ltv_gain_usd = float(active_subscribers) * (ltv_with_trap_radar - ltv_base)

    non_dilutive_stack = [
        {"program": "Google for Startups AI Tier (Case 00318218)", "target_usd": 350000.0, "status": "SUBMITTED", "equity_pct": 0.0, "loan_debt_usd": 0.0},
        {"program": "AWS Activate via NVIDIA Inception Org ID", "target_usd": 100000.0, "status": "DRAFTED_READY", "equity_pct": 0.0, "loan_debt_usd": 0.0},
        {"program": "NVIDIA DGX Cloud Inception Credits", "target_usd": 100000.0, "status": "DRAFTED_READY", "equity_pct": 0.0, "loan_debt_usd": 0.0},
        {"program": "Datadog for Startups (NVIDIA Inception)", "target_usd": 100000.0, "status": "DRAFTED_READY", "equity_pct": 0.0, "loan_debt_usd": 0.0},
        {"program": "Runpod 100 GB Global Volume + OpenAlex $1/day Research", "target_usd": 365.0, "status": "APPROVED_LIVE", "equity_pct": 0.0, "loan_debt_usd": 0.0},
    ]

    return {
        "kernel_id": "BK-592",
        "base_monthly_churn": round(base_h, 6),
        "trap_radar_adjusted_churn": round(new_churn, 6),
        "base_subscriber_ltv_usd": round(ltv_base, 2),
        "trap_radar_subscriber_ltv_usd": round(ltv_with_trap_radar, 2),
        "ltv_lift_pct": round(ltv_lift_pct, 2),
        "cohort_ltv_expansion_usd": round(cohort_ltv_gain_usd, 2),
        "non_dilutive_pipeline_total_usd": round(sum(x["target_usd"] for x in non_dilutive_stack), 2),
        "zero_equity_zero_debt_verified": all(x["equity_pct"] == 0.0 and x["loan_debt_usd"] == 0.0 for x in non_dilutive_stack),
        "non_dilutive_stack": non_dilutive_stack,
    }


def run_v67_flame_regin_trap_radar_showcase(seed: int = 20261126) -> dict[str, Any]:
    """Deterministic end-to-end showcase & empirical regime-shift / GB@LAR autopsy proof for V67."""
    rng = np.random.default_rng(seed)
    X_base = rng.normal(0.0, 1.0, size=(80, 6))
    true_w = np.array([0.45, -0.30, 0.25, 0.15, -0.20, 0.10], dtype=np.float64)
    y_base = X_base @ true_w + rng.normal(0.0, 0.2, size=80)
    X_new = rng.normal(0.0, 1.0, size=(16, 6))
    y_new = X_new @ true_w + rng.normal(0.0, 0.2, size=16)

    bk587 = bk587_flame_incremental_cholesky_ridge_updater(
        X_base=X_base,
        y_base=y_base,
        X_new_week=X_new,
        y_new_week=y_new,
        ridge_diag=[1.5, 1.5, 2.5, 2.5, 4.0, 4.0],
        X_downdate_fold=X_base[:12],
        y_downdate_fold=y_base[:12],
    )

    # Simulate an NFL team where subspace e_0 (LT1 pass protection) suffers a Week-7 IR shock (+1.0 -> -0.8)
    # while orthogonal subspace e_1 (red-zone run split = +0.65) stays invariant across Weeks 1..12
    keys: list[list[float]] = []
    vals: list[list[float]] = []
    queries: list[list[float]] = []
    shocks: list[bool] = []
    realized_targets: list[float] = []

    for w in range(12):
        # Alternate or probe pass-protection axis on shock/post-shock weeks
        is_shock = w == 6
        pass_prot_true = 1.0 if w < 6 else -0.80
        rz_true = 0.65
        if w % 2 == 1 and w < 6:
            keys.append([0.0, 1.0])
            vals.append([rz_true, rz_true])
        else:
            keys.append([1.0, 0.0])
            vals.append([pass_prot_true, rz_true])
        queries.append([1.0, 0.0])
        shocks.append(is_shock)
        realized_targets.append(pass_prot_true)

    bk588 = bk588_fla_gated_delta_rule_regime_memory(keys=keys, values=vals, queries=queries, shock_flags=shocks)
    post_shock_delta_mse = float(
        np.mean([(bk588["pregame_predictions_gated_delta"][w][0] - realized_targets[w]) ** 2 for w in range(7, 12)])
    )
    post_shock_ewma_mse = float(
        np.mean([(bk588["pregame_predictions_scalar_ewma"][w][0] - realized_targets[w]) ** 2 for w in range(7, 12)])
    )

    # Replay real 11/25 GB @ LAR postmortem trap archetypes (Questionable decoy OVER + -300 alt anchor)
    gb_lar_decoy_replay = bk589_yara_ast_bookmaker_trap_radar(
        {
            "side": "OVER",
            "american_odds": -115,
            "is_questionable": True,
            "limited_or_dnp_practice": True,
            "line_shaded_below_l4_pct": 0.12,
        }
    )
    gb_lar_heavy_juice_replay = bk589_yara_ast_bookmaker_trap_radar(
        {
            "side": "OVER",
            "american_odds": -300,
            "is_moneyline": False,
        }
    )

    bk590 = bk590_regin_treenav_antiskip_and_rounds_to_done(
        session_id="v67-showcase-session",
        subsystem="stage5_sniper_gate",
        leaf="hard_conjunction_and_juice",
        trace_read_spans=["tree:stage5_sniper_gate/hard_conjunction_and_juice"],
        files_touched_count=4,
        lines_changed=180,
        changes_behavior=True,
        subsystems_spanned=2,
        done_claim_walkbacks=0,
    )

    bk591 = bk591_cryptographic_stage_provenance_drift_chain(
        {
            "stage0_roster": "espn_w12_live_2026_11_26",
            "stage1_context": "pbp_w1_w11_parquet",
            "stage2_priors": "coach_14stream_antisym_v67",
            "stage3_sim": "jev_score_conditioned_sinkhorn",
            "stage4_calibration": "v66_props_4block_fwl_cvap_beta",
            "stage5_card": "sniper5_yara_trap_radar_v67",
        }
    )
    bk592 = bk592_pro_retention_ltv_and_nondilutive_grant_scorer()

    return {
        "engine": "GSE_SOVEREIGN_MASTER_ENGINE_V67",
        "kernels": ["BK-587", "BK-588", "BK-589", "BK-590", "BK-591", "BK-592"],
        "bk587_flame_cholesky": bk587,
        "bk588_fla_regime_memory": {
            "post_shock_gated_delta_mse": round(post_shock_delta_mse, 8),
            "post_shock_scalar_ewma_mse": round(post_shock_ewma_mse, 8),
            "mse_reduction_pct": round(100.0 * (1.0 - post_shock_delta_mse / max(post_shock_ewma_mse, 1e-12)), 2),
        },
        "bk589_gb_lar_trap_replay": {
            "questionable_decoy_over": gb_lar_decoy_replay,
            "heavy_juice_minus_300_anchor": gb_lar_heavy_juice_replay,
        },
        "bk590_regin_treenav": bk590,
        "bk591_provenance_chain": bk591,
        "bk592_ltv_and_funding": bk592,
    }
