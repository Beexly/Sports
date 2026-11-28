#!/usr/bin/env python3
"""Sovereign V70 12-Repo Clean-Room & V54 Gap-Closure Kernel Engine (BK-613..BK-624).

Implements 12 vectorized, pure 7-bit ASCII mathematical and systems kernels across:
  - BK-613: jingyaogong/minimind (Apache-2.0) - Compact RoPE + RMSNorm + SwiGLU
            sequential drive-state residual distiller.
  - BK-614: openvinotoolkit/openvino (Apache-2.0) - Per-channel asymmetric INT8
            post-training quantization & OOS Brier/ECE drift gate.
  - BK-615: nginx/nginx (BSD-2-Clause) - Continuous-time leaky-bucket rate limiter,
            stale-while-revalidate (SWR) state machine & America/Chicago sleep shield.
  - BK-616: XiaoYouChR/Ghost-Downloader-3 (GPL-3.0 -> STRICT COPYLEFT QUARANTINE;
            clean-room mathematical RFC 9110 + Kleinrock work-stealing spec ONLY,
            zero GPL source code copied).
  - BK-617: zhouxiaoka/autoclip (MIT) - Lazy-greedy (1 - 1/e) monotone submodular
            |WPA| highlight & film-room keyframe summarizer under duration budget.
  - BK-618: backnotprop/plannotator (Apache-2.0) - LCS structural plan-diff hunk
            hasher & post-approval tamper-detection gate.
  - BK-619: n8n-io/nod + alibaba/open-code-review (Apache-2.0) - Kahn DAG topological
            idempotency scheduler + caller-graph blast-radius risk stratifier.
  - BK-620: 1337isnot1337/solved-conjectures (MIT, Lean) - Constructive formal
            proof-witness verifier for simplex conservation, Shin de-vig monotonicity,
            Murphy Brier identity, and fractional Kelly non-ruin bounds.
  - BK-621: google-labs-code/stitch-skills + GoogleChrome/modern-web-guidance-src
            (Apache-2.0) - WCAG 2.1 linearized sRGB contrast + p75 Core Web Vitals
            (LCP/INP/CLS) + Speculation Rules prefetch budget evaluator.
  - BK-622: vastsa/PI-Desktop (LGPL-3.0 -> STRICT COPYLEFT QUARANTINE; clean-room
            Newton cooling + PI thermal duty-cycle governor spec ONLY, zero LGPL
            source code copied).
  - BK-623: Sovereign V54 Items 52 & 53 - 5-Rung cascading scholarly identifier
            resolver (DOI -> arXiv -> OpenAlex -> Crossref Title/Year -> true
            Damerau-Levenshtein author-surname transposition fuzzy match).
  - BK-624: Sovereign V54 Items 56 & 29 - CTAN mtpro2 Private-Use-Area (PUA) glyph
            decoder + Halmos sigma-ring & Caratheodory pre-measure AST verifier.
"""
from __future__ import annotations

from collections import deque
from datetime import datetime
import hashlib
import math
import re
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

import numpy as np


SOVEREIGN_V70_KERNEL_IDS: tuple[str, ...] = tuple(f"BK-{i}" for i in range(613, 625))

GH12_LICENSE_CLASSIFICATION: dict[str, dict[str, Any]] = {
    "jingyaogong/minimind": {
        "spdx": "Apache-2.0",
        "kernel_id": "BK-613",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_VECTORIZED_KERNEL",
    },
    "openvinotoolkit/openvino": {
        "spdx": "Apache-2.0",
        "kernel_id": "BK-614",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_VECTORIZED_KERNEL",
    },
    "nginx/nginx": {
        "spdx": "BSD-2-Clause",
        "kernel_id": "BK-615",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_EDGE_CONFIG_AND_KERNEL",
    },
    "XiaoYouChR/Ghost-Downloader-3": {
        "spdx": "GPL-3.0",
        "kernel_id": "BK-616",
        "commercial_safe": False,
        "copyleft_quarantined": True,
        "integration_mode": "CLEAN_ROOM_RFC9110_MATH_SPEC_ONLY_ZERO_GPL_CODE",
    },
    "zhouxiaoka/autoclip": {
        "spdx": "MIT",
        "kernel_id": "BK-617",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_SUBMODULAR_WPA_KERNEL",
    },
    "backnotprop/plannotator": {
        "spdx": "Apache-2.0",
        "kernel_id": "BK-618",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_PLAN_DIFF_APPROVAL_GATE",
    },
    "n8n-io/nod": {
        "spdx": "Apache-2.0",
        "kernel_id": "BK-619",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_DAG_IDEMPOTENCY_KERNEL",
    },
    "alibaba/open-code-review": {
        "spdx": "Apache-2.0",
        "kernel_id": "BK-619",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "LIVE_OCR_CLI_DELEGATE_AND_BLAST_RADIUS_KERNEL",
    },
    "1337isnot1337/solved-conjectures": {
        "spdx": "MIT",
        "kernel_id": "BK-620",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_CONSTRUCTIVE_INVARIANT_WITNESS",
    },
    "google-labs-code/stitch-skills": {
        "spdx": "Apache-2.0",
        "kernel_id": "BK-621",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "CLEAN_ROOM_DESIGN_CONTRAST_SPEC_GATE",
    },
    "GoogleChrome/modern-web-guidance-src": {
        "spdx": "Apache-2.0",
        "kernel_id": "BK-621",
        "commercial_safe": True,
        "copyleft_quarantined": False,
        "integration_mode": "LIVE_SPECULATION_RULES_AND_CWV_BUDGET_GATE",
    },
    "vastsa/PI-Desktop": {
        "spdx": "LGPL-3.0",
        "kernel_id": "BK-622",
        "commercial_safe": False,
        "copyleft_quarantined": True,
        "integration_mode": "CLEAN_ROOM_THERMAL_PI_SPEC_ONLY_ZERO_LGPL_CODE",
    },
}


# ---------------------------------------------------------------------------
# BK-613: MiniMind RoPE + RMSNorm + SwiGLU Micro-Prior Residual Distiller
# ---------------------------------------------------------------------------


def bk613_minimind_rope_swiglu_distiller(
    drive_states: Sequence[Sequence[float]],
    teacher_logits: Sequence[float] | None = None,
    *,
    rope_theta: float = 10_000.0,
    distill_temp: float = 2.0,
    max_abs_logit_delta: float = 0.35,
    eps: float = 1e-6,
) -> dict[str, Any]:
    """Compute RMSNorm + RoPE + SwiGLU sequential drive representation and bounded logit delta."""
    X = np.asarray(drive_states, dtype=np.float64)
    if X.ndim != 2 or X.shape[0] < 1 or X.shape[1] < 2 or (X.shape[1] % 2 != 0):
        raise ValueError("drive_states must be 2D with shape (T >= 1, D >= 2 even)")
    if np.any(~np.isfinite(X)):
        raise ValueError("drive_states must contain finite values")
    if distill_temp <= 0.0 or max_abs_logit_delta <= 0.0:
        raise ValueError("distill_temp and max_abs_logit_delta must be strictly positive")

    t_steps, d_model = X.shape
    # 1. RMSNorm: x_norm = x / sqrt(mean(x^2) + eps)
    rms = np.sqrt(np.mean(np.square(X), axis=-1, keepdims=True) + float(eps))
    x_norm = X / rms

    # 2. RoPE complex plane rotation across even/odd feature pairs
    half_d = d_model // 2
    freq_idx = np.arange(half_d, dtype=np.float64)
    inv_freq = 1.0 / (float(rope_theta) ** (2.0 * freq_idx / float(d_model)))
    positions = np.arange(t_steps, dtype=np.float64)[:, None]
    angles = positions * inv_freq[None, :]
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)

    x_even = x_norm[:, 0::2]
    x_odd = x_norm[:, 1::2]
    x_rope = np.empty_like(x_norm)
    x_rope[:, 0::2] = x_even * cos_a - x_odd * sin_a
    x_rope[:, 1::2] = x_even * sin_a + x_odd * cos_a

    # Verify RoPE is norm-preserving up to floating-point precision
    rope_norm_max_err = float(
        np.max(np.abs(np.linalg.norm(x_rope, axis=-1) - np.linalg.norm(x_norm, axis=-1)))
    )

    # 3. Deterministic orthogonal-like SwiGLU projection: SiLU(gate) * up
    idx_grid = np.arange(1, d_model + 1, dtype=np.float64)
    w_gate = np.cos(np.outer(idx_grid, idx_grid) * 0.37) / math.sqrt(d_model)
    w_up = np.sin(np.outer(idx_grid, idx_grid) * 0.53) / math.sqrt(d_model)
    gate_pre = x_rope @ w_gate
    silu_gate = gate_pre / (1.0 + np.exp(-np.clip(gate_pre, -30.0, 30.0)))
    swiglu_hid = silu_gate * (x_rope @ w_up)

    # Recency-weighted pooling over sequential drives
    decay = np.exp(-0.25 * np.arange(t_steps - 1, -1, -1, dtype=np.float64))
    decay /= np.sum(decay)
    pooled = decay @ swiglu_hid
    raw_student_logit = float(np.mean(pooled))
    bounded_delta = float(max_abs_logit_delta * math.tanh(raw_student_logit / float(distill_temp)))

    kl_div = 0.0
    if teacher_logits is not None:
        t_arr = np.asarray(teacher_logits, dtype=np.float64)
        if t_arr.ndim != 1 or t_arr.shape[0] < 2 or np.any(~np.isfinite(t_arr)):
            raise ValueError("teacher_logits must be a finite 1D array with length >= 2")
        s_arr = np.linspace(-abs(raw_student_logit), abs(raw_student_logit), t_arr.shape[0])
        t_scaled = (t_arr - np.max(t_arr)) / float(distill_temp)
        s_scaled = (s_arr - np.max(s_arr)) / float(distill_temp)
        p_t = np.exp(t_scaled) / np.sum(np.exp(t_scaled))
        p_s = np.exp(s_scaled) / np.sum(np.exp(s_scaled))
        kl_div = float(np.sum(p_t * (np.log(np.clip(p_t, 1e-12, 1.0)) - np.log(np.clip(p_s, 1e-12, 1.0)))) * (distill_temp ** 2))

    return {
        "kernel_id": "BK-613",
        "source_repo": "jingyaogong/minimind",
        "sequence_steps": t_steps,
        "d_model": d_model,
        "rope_norm_preservation_error": round(rope_norm_max_err, 14),
        "bounded_logit_delta": round(bounded_delta, 6),
        "distillation_kl_loss": round(kl_div, 6),
    }


# ---------------------------------------------------------------------------
# BK-614: OpenVINO Per-Channel Asymmetric INT8 Quantization & Drift Gate
# ---------------------------------------------------------------------------


def _simple_ece_10(probs: np.ndarray, outcomes: np.ndarray) -> float:
    bins = np.linspace(0.0, 1.0, 11)
    ece = 0.0
    n = float(probs.shape[0])
    for b_idx in range(10):
        lo, hi = bins[b_idx], bins[b_idx + 1]
        mask = (probs >= lo) & (probs <= hi if b_idx == 9 else probs < hi)
        if np.any(mask):
            ece += (float(np.sum(mask)) / n) * abs(float(np.mean(probs[mask]) - np.mean(outcomes[mask])))
    return ece


def bk614_openvino_asymmetric_int8_drift_gate(
    weights_fp64: Sequence[Sequence[float]],
    features_fp64: Sequence[Sequence[float]],
    outcomes: Sequence[int | float],
    *,
    max_brier_drift: float = 0.001,
    max_ece_drift: float = 0.005,
) -> dict[str, Any]:
    """Quantize linear/MLP weights per output channel to uint8 [0, 255] and certify OOS Brier/ECE drift."""
    W = np.asarray(weights_fp64, dtype=np.float64)
    X = np.asarray(features_fp64, dtype=np.float64)
    y = np.asarray(outcomes, dtype=np.float64)
    if W.ndim != 2 or X.ndim != 2 or W.shape[1] != X.shape[1]:
        raise ValueError("weights_fp64 (C_out, D) and features_fp64 (N, D) must share feature dimension D")
    if y.ndim != 1 or y.shape[0] != X.shape[0] or X.shape[0] < 4:
        raise ValueError("outcomes length must match features_fp64 rows (N >= 4)")
    if np.any(~np.isfinite(W)) or np.any(~np.isfinite(X)) or np.any(~np.isfinite(y)):
        raise ValueError("All inputs must be finite")

    w_min = np.min(W, axis=1, keepdims=True)
    w_max = np.max(W, axis=1, keepdims=True)
    span = np.where((w_max - w_min) > 1e-12, w_max - w_min, 1.0)
    scales = span / 255.0
    zero_points = np.clip(np.round(-w_min / scales), 0.0, 255.0)
    q_uint8 = np.clip(np.round(W / scales + zero_points), 0.0, 255.0).astype(np.uint8)
    W_deq = (q_uint8.astype(np.float64) - zero_points) * scales

    logits_fp64 = np.mean(X @ W.T, axis=1)
    logits_int8 = np.mean(X @ W_deq.T, axis=1)
    p_fp64 = 1.0 / (1.0 + np.exp(-np.clip(logits_fp64, -30.0, 30.0)))
    p_int8 = 1.0 / (1.0 + np.exp(-np.clip(logits_int8, -30.0, 30.0)))

    brier_fp64 = float(np.mean(np.square(p_fp64 - y)))
    brier_int8 = float(np.mean(np.square(p_int8 - y)))
    ece_fp64 = _simple_ece_10(p_fp64, y)
    ece_int8 = _simple_ece_10(p_int8, y)

    brier_drift = abs(brier_int8 - brier_fp64)
    ece_drift = abs(ece_int8 - ece_fp64)
    gate_passed = bool(brier_drift <= max_brier_drift and ece_drift <= max_ece_drift)

    return {
        "kernel_id": "BK-614",
        "source_repo": "openvinotoolkit/openvino",
        "channels_quantized": int(W.shape[0]),
        "max_weight_reconstruction_err": round(float(np.max(np.abs(W - W_deq))), 8),
        "brier_fp64": round(brier_fp64, 6),
        "brier_int8": round(brier_int8, 6),
        "abs_brier_drift": round(brier_drift, 8),
        "abs_ece_drift": round(ece_drift, 8),
        "gate_passed": gate_passed,
    }


# ---------------------------------------------------------------------------
# BK-615: NGINX Leaky-Bucket Rate Limiter + SWR Cache + Chicago Sleep Shield
# ---------------------------------------------------------------------------


_CHICAGO_TZ = ZoneInfo("America/Chicago")


def bk615_nginx_leaky_bucket_swr_sleep_gate(
    request_timestamps_sec: Sequence[float],
    *,
    now_utc_iso: str,
    cache_age_sec: float,
    fresh_ttl_sec: float = 60.0,
    swr_ttl_sec: float = 300.0,
    rate_req_per_sec: float = 5.0,
    burst_capacity: int = 10,
) -> dict[str, Any]:
    """Evaluate NGINX-equivalent leaky-bucket admission, SWR cache state, and Neon sleep shield."""
    if rate_req_per_sec <= 0.0 or burst_capacity < 1:
        raise ValueError("rate_req_per_sec > 0 and burst_capacity >= 1 required")
    dt_utc = datetime.fromisoformat(now_utc_iso.replace("Z", "+00:00"))
    dt_chi = dt_utc.astimezone(_CHICAGO_TZ)
    chi_minutes = dt_chi.hour * 60 + dt_chi.minute
    neon_sleep_active = bool((2 * 60 + 30) <= chi_minutes < (6 * 60 + 30))

    water = 0.0
    prev_t: float | None = None
    accepted = 0
    rejected_429 = 0
    for raw_t in sorted(float(x) for x in request_timestamps_sec):
        if prev_t is not None:
            water = max(0.0, water - rate_req_per_sec * max(0.0, raw_t - prev_t))
        prev_t = raw_t
        if water + 1.0 <= float(burst_capacity) + 1e-9:
            water += 1.0
            accepted += 1
        else:
            rejected_429 += 1

    if cache_age_sec <= fresh_ttl_sec:
        cache_state = "HIT_FRESH"
        origin_wakeup_permitted = False
        http_status = 200
    elif cache_age_sec <= fresh_ttl_sec + swr_ttl_sec:
        cache_state = "STALE_WHILE_REVALIDATE"
        origin_wakeup_permitted = not neon_sleep_active
        http_status = 200
    else:
        cache_state = "EXPIRED_MISS"
        origin_wakeup_permitted = not neon_sleep_active
        http_status = 503 if neon_sleep_active else 200

    return {
        "kernel_id": "BK-615",
        "source_repo": "nginx/nginx",
        "accepted_requests": accepted,
        "rejected_429_requests": rejected_429,
        "cache_state": cache_state,
        "neon_sleep_active": neon_sleep_active,
        "origin_wakeup_permitted": origin_wakeup_permitted,
        "http_status": http_status,
    }


# ---------------------------------------------------------------------------
# BK-616: Clean-Room RFC 9110 Adaptive Range Work-Stealing Spec (GPL Quarantined)
# ---------------------------------------------------------------------------


def bk616_cleanroom_adaptive_range_work_stealing(
    total_bytes: int,
    worker_bandwidths_mbps: Sequence[float],
    *,
    min_chunk_bytes: int = 1_048_576,
) -> dict[str, Any]:
    """Clean-room RFC 9110 byte-range partitioner & midpoint work-stealing schedule (zero GPL code)."""
    if total_bytes <= 0 or min_chunk_bytes <= 0:
        raise ValueError("total_bytes and min_chunk_bytes must be positive integers")
    bw = np.asarray(worker_bandwidths_mbps, dtype=np.float64)
    if bw.ndim != 1 or bw.shape[0] < 1 or np.any(~np.isfinite(bw)) or np.any(bw <= 0.0):
        raise ValueError("worker_bandwidths_mbps must be positive finite 1D array")

    weights = bw / np.sum(bw)
    raw_sizes = np.floor(weights * float(total_bytes)).astype(np.int64)
    raw_sizes[-1] = int(total_bytes) - int(np.sum(raw_sizes[:-1]))

    segments: list[dict[str, int]] = []
    cursor = 0
    for idx, sz in enumerate(raw_sizes.tolist()):
        if sz <= 0:
            continue
        end_inclusive = cursor + sz - 1
        segments.append({"worker": idx, "start_byte": cursor, "end_byte": end_inclusive, "length": sz})
        cursor = end_inclusive + 1

    # Simulate one work-stealing bisection of the slowest/largest remaining segment by fastest worker
    fastest_worker = int(np.argmax(bw))
    largest_idx = max(range(len(segments)), key=lambda i: segments[i]["length"])
    stolen_segment: dict[str, int] | None = None
    if segments[largest_idx]["length"] >= 2 * min_chunk_bytes and len(bw) >= 2:
        seg = segments[largest_idx]
        mid = seg["start_byte"] + (seg["length"] // 2)
        stolen_segment = {
            "thief_worker": fastest_worker,
            "start_byte": mid,
            "end_byte": seg["end_byte"],
            "length": seg["end_byte"] - mid + 1,
        }
        seg["end_byte"] = mid - 1
        seg["length"] = seg["end_byte"] - seg["start_byte"] + 1
        segments.append(stolen_segment)

    covered = sum(s["length"] for s in segments)
    contiguous_ok = sorted((s["start_byte"], s["end_byte"]) for s in segments)
    no_gaps_or_overlaps = bool(
        covered == total_bytes
        and contiguous_ok[0][0] == 0
        and contiguous_ok[-1][1] == total_bytes - 1
        and all(contiguous_ok[i][1] + 1 == contiguous_ok[i + 1][0] for i in range(len(contiguous_ok) - 1))
    )
    est_completion_sec = float(total_bytes * 8) / (float(np.sum(bw)) * 1_000_000.0)

    return {
        "kernel_id": "BK-616",
        "source_repo": "XiaoYouChR/Ghost-Downloader-3",
        "spdx_license": "GPL-3.0",
        "copyleft_quarantined_clean_room_spec_only": True,
        "segment_count": len(segments),
        "exact_byte_partition_verified": no_gaps_or_overlaps,
        "work_steal_executed": stolen_segment is not None,
        "ideal_parallel_seconds": round(est_completion_sec, 6),
    }


# ---------------------------------------------------------------------------
# BK-617: AutoClip Submodular |WPA| Keyframe Highlight Summarizer
# ---------------------------------------------------------------------------


def bk617_autoclip_submodular_wpa_summarizer(
    play_wpa_deltas: Sequence[float],
    play_durations_sec: Sequence[float],
    feature_embeddings: Sequence[Sequence[float]],
    *,
    budget_sec: float = 60.0,
    diversity_weight: float = 0.35,
) -> dict[str, Any]:
    """Select high-|WPA| diverse game clips under duration budget via greedy submodular maximization."""
    wpa = np.abs(np.asarray(play_wpa_deltas, dtype=np.float64))
    dur = np.asarray(play_durations_sec, dtype=np.float64)
    emb = np.asarray(feature_embeddings, dtype=np.float64)
    n = wpa.shape[0]
    if n < 1 or dur.shape != (n,) or emb.ndim != 2 or emb.shape[0] != n:
        raise ValueError("Mismatched play arrays in bk617_autoclip_submodular_wpa_summarizer")
    if np.any(dur <= 0.0) or budget_sec <= 0.0:
        raise ValueError("Durations and budget_sec must be strictly positive")

    norms = np.linalg.norm(emb, axis=1, keepdims=True)
    emb_unit = emb / np.where(norms > 1e-12, norms, 1.0)
    sim = np.clip((emb_unit @ emb_unit.T + 1.0) * 0.5, 0.0, 1.0)

    selected: list[int] = []
    cov = np.zeros(n, dtype=np.float64)
    used_sec = 0.0
    total_utility = 0.0

    remaining = set(range(n))
    while remaining:
        best_i: int | None = None
        best_ratio = -1.0
        best_gain = 0.0
        for i in sorted(remaining):
            if used_sec + float(dur[i]) > float(budget_sec) + 1e-9:
                continue
            new_cov = np.maximum(cov, sim[:, i])
            fac_gain = float(np.sum((new_cov - cov) * (0.05 + wpa)))
            sal_gain = float(wpa[i])
            gain = sal_gain + float(diversity_weight) * fac_gain
            ratio = gain / float(dur[i])
            if ratio > best_ratio:
                best_ratio = ratio
                best_i = i
                best_gain = gain
        if best_i is None or best_gain <= 0.0:
            break
        selected.append(best_i)
        remaining.remove(best_i)
        cov = np.maximum(cov, sim[:, best_i])
        used_sec += float(dur[best_i])
        total_utility += best_gain

    return {
        "kernel_id": "BK-617",
        "source_repo": "zhouxiaoka/autoclip",
        "selected_play_indices": selected,
        "selected_count": len(selected),
        "used_duration_sec": round(used_sec, 3),
        "budget_sec": float(budget_sec),
        "submodular_objective_value": round(total_utility, 6),
    }


# ---------------------------------------------------------------------------
# BK-618: Plannotator Structural Plan-Diff & Cryptographic Approval Gate
# ---------------------------------------------------------------------------


def bk618_plannotator_plan_diff_approval_gate(
    baseline_plan_lines: Sequence[str],
    approved_plan_lines: Sequence[str],
    candidate_execution_lines: Sequence[str],
    *,
    annotations: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Compute LCS structural diff hunks and block execution on any post-approval plan mutation."""
    base = [str(x) for x in baseline_plan_lines]
    appr = [str(x) for x in approved_plan_lines]
    cand = [str(x) for x in candidate_execution_lines]

    # Dynamic-programming LCS length between baseline and approved plan
    m, n = len(base), len(appr)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if base[i] == appr[j]:
                dp[i][j] = 1 + dp[i + 1][j + 1]
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])
    lcs_len = dp[0][0]
    changed_lines = (m - lcs_len) + (n - lcs_len)

    approved_canon = "\n".join(appr).encode("utf-8")
    candidate_canon = "\n".join(cand).encode("utf-8")
    approved_sha256 = hashlib.sha256(approved_canon).hexdigest()
    candidate_sha256 = hashlib.sha256(candidate_canon).hexdigest()

    unresolved_blockers = sum(
        1 for ann in annotations if str(ann.get("severity") or "").lower() == "blocker" and not bool(ann.get("resolved", False))
    )
    tamper_detected = approved_sha256 != candidate_sha256
    execution_permitted = (not tamper_detected) and (unresolved_blockers == 0)

    return {
        "kernel_id": "BK-618",
        "source_repo": "backnotprop/plannotator",
        "lcs_unchanged_lines": lcs_len,
        "structural_changed_lines": changed_lines,
        "approved_plan_sha256": approved_sha256,
        "candidate_plan_sha256": candidate_sha256,
        "post_approval_tamper_detected": tamper_detected,
        "unresolved_blockers": unresolved_blockers,
        "execution_permitted": execution_permitted,
    }


# ---------------------------------------------------------------------------
# BK-619: Nod + Open-Code-Review DAG Topological Idempotency & Blast Radius
# ---------------------------------------------------------------------------


def bk619_nod_ocr_dag_idempotency_and_blast_radius(
    edges: Sequence[tuple[str, str]],
    modified_nodes: Sequence[str],
    *,
    run_nonce: str = "v70",
) -> dict[str, Any]:
    """Run Kahn DAG topological sort, compute transitive blast radius, and emit deterministic idempotency keys."""
    nodes: set[str] = set()
    adj: dict[str, set[str]] = {}
    rev_adj: dict[str, set[str]] = {}
    indeg: dict[str, int] = {}

    for u_raw, v_raw in edges:
        u, v = str(u_raw), str(v_raw)
        nodes.update((u, v))
        adj.setdefault(u, set())
        adj.setdefault(v, set())
        rev_adj.setdefault(u, set())
        rev_adj.setdefault(v, set())
        if v not in adj[u]:
            adj[u].add(v)
            rev_adj[v].add(u)
            indeg[v] = indeg.get(v, 0) + 1
            indeg.setdefault(u, 0)

    for m_node in modified_nodes:
        ms = str(m_node)
        nodes.add(ms)
        adj.setdefault(ms, set())
        rev_adj.setdefault(ms, set())
        indeg.setdefault(ms, 0)

    q = deque(sorted(n for n in nodes if indeg.get(n, 0) == 0))
    topo_order: list[str] = []
    indeg_work = dict(indeg)
    while q:
        cur = q.popleft()
        topo_order.append(cur)
        for nxt in sorted(adj.get(cur, ())):
            indeg_work[nxt] -= 1
            if indeg_work[nxt] == 0:
                q.append(nxt)

    is_acyclic = len(topo_order) == len(nodes)

    # Transitive downstream dependents (callers/consumers impacted by modified_nodes)
    impacted: set[str] = set()
    bfs = deque(str(x) for x in modified_nodes)
    while bfs:
        cur = bfs.popleft()
        for dep in adj.get(cur, ()):
            if dep not in impacted:
                impacted.add(dep)
                bfs.append(dep)

    blast_count = len(impacted)
    risk_tier = (
        "CRITICAL"
        if (not is_acyclic or blast_count >= 10)
        else ("HIGH" if blast_count >= 5 else ("MEDIUM" if blast_count >= 2 else "LOW"))
    )
    idempotency_keys = {
        n: hashlib.sha256(f"{run_nonce}:{n}".encode("utf-8")).hexdigest()[:24]
        for n in topo_order
    }

    return {
        "kernel_id": "BK-619",
        "source_repos": ["n8n-io/nod", "alibaba/open-code-review"],
        "is_acyclic": is_acyclic,
        "topological_order": topo_order,
        "transitive_blast_radius_count": blast_count,
        "risk_tier": risk_tier,
        "idempotency_keys": idempotency_keys,
    }


# ---------------------------------------------------------------------------
# BK-620: Lean Solved-Conjectures Constructive Formal Invariant Witness
# ---------------------------------------------------------------------------


def bk620_lean_formal_simplex_and_kelly_witness(
    implied_probs: Sequence[float],
    fair_probs: Sequence[float],
    forecast_probs: Sequence[float],
    outcomes: Sequence[int],
    *,
    decimal_odds: float = 1.9090909,
    kelly_fraction: float = 0.25,
    max_bankroll_cap: float = 0.05,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """Constructive algebraic proof witness over simplex conservation, de-vig dominance, Murphy Brier, and Kelly non-ruin."""
    q_imp = np.asarray(implied_probs, dtype=np.float64)
    p_fair = np.asarray(fair_probs, dtype=np.float64)
    f_prob = np.asarray(forecast_probs, dtype=np.float64)
    y_out = np.asarray(outcomes, dtype=np.float64)

    simplex_sum_err = abs(float(np.sum(p_fair)) - 1.0)
    simplex_valid = bool(
        p_fair.ndim == 1
        and p_fair.shape == q_imp.shape
        and np.all(p_fair >= 0.0)
        and np.all(p_fair <= 1.0)
        and simplex_sum_err <= tol
    )
    overround = float(np.sum(q_imp)) - 1.0
    devig_strict_dominance = bool(overround > tol and np.all(p_fair < q_imp))

    # Exact discrete Murphy Brier identity over unique forecast levels
    n = float(f_prob.shape[0])
    y_bar = float(np.mean(y_out))
    unc = y_bar * (1.0 - y_bar)
    rel = 0.0
    res = 0.0
    for uniq_p in np.unique(np.round(f_prob, 8)):
        mask = np.abs(f_prob - uniq_p) <= 1e-8
        n_k = float(np.sum(mask))
        o_k = float(np.mean(y_out[mask]))
        p_k = float(np.mean(f_prob[mask]))
        rel += (n_k / n) * ((p_k - o_k) ** 2)
        res += (n_k / n) * ((o_k - y_bar) ** 2)
    brier_direct = float(np.mean(np.square(f_prob - y_out)))
    brier_identity_err = abs(brier_direct - (rel - res + unc))

    b_net = float(decimal_odds) - 1.0
    p_win = float(p_fair[0])
    raw_kelly = max(0.0, (p_win * b_net - (1.0 - p_win)) / b_net) if b_net > 0.0 else 0.0
    staked = min(float(max_bankroll_cap), float(kelly_fraction) * raw_kelly)
    non_ruin_verified = bool(0.0 <= staked <= max_bankroll_cap < 1.0)

    all_theorems_proved = bool(
        simplex_valid and devig_strict_dominance and (brier_identity_err <= 1e-7) and non_ruin_verified
    )
    return {
        "kernel_id": "BK-620",
        "source_repo": "1337isnot1337/solved-conjectures",
        "simplex_sum_error": simplex_sum_err,
        "overround": round(overround, 6),
        "devig_strict_dominance": devig_strict_dominance,
        "murphy_identity_abs_error": brier_identity_err,
        "capped_kelly_stake": round(staked, 6),
        "non_ruin_verified": non_ruin_verified,
        "all_theorems_proved": all_theorems_proved,
    }


# ---------------------------------------------------------------------------
# BK-621: Stitch + Chrome Modern Web Guidance Contrast, CWV & Speculation Gate
# ---------------------------------------------------------------------------


def _hex_to_relative_luminance(hex_color: str) -> float:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError(f"Invalid hex color: {hex_color!r}")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def bk621_stitch_cwv_contrast_and_speculation_budget(
    fg_hex: str,
    bg_hex: str,
    *,
    lcp_ms: float,
    inp_ms: float,
    cls_score: float,
    candidate_prefetch_paths: Sequence[str],
    max_eagerness: str = "moderate",
) -> dict[str, Any]:
    """Verify WCAG 2.1 AA contrast, Google p75 Core Web Vitals, and safe Speculation Rules prefetch list."""
    l_fg = _hex_to_relative_luminance(fg_hex)
    l_bg = _hex_to_relative_luminance(bg_hex)
    l_hi, l_lo = max(l_fg, l_bg), min(l_fg, l_bg)
    contrast_ratio = (l_hi + 0.05) / (l_lo + 0.05)
    wcag_aa_normal = contrast_ratio >= 4.5
    wcag_aaa_normal = contrast_ratio >= 7.0

    cwv_good = bool(lcp_ms <= 2500.0 and inp_ms <= 200.0 and cls_score <= 0.10)
    forbidden_prefixes = ("/api/", "/auth", "/admin", "/cockpit", "/dashboard", "/account", "/checkout", "/logout")
    safe_prefetch = [
        p for p in (str(x).strip() for x in candidate_prefetch_paths)
        if p.startswith("/") and not any(p == fp.rstrip("/") or p.startswith(fp) for fp in forbidden_prefixes)
    ]
    eagerness_safe = max_eagerness in ("conservative", "moderate")

    return {
        "kernel_id": "BK-621",
        "source_repos": ["google-labs-code/stitch-skills", "GoogleChrome/modern-web-guidance-src"],
        "contrast_ratio": round(contrast_ratio, 4),
        "wcag_aa_normal_pass": wcag_aa_normal,
        "wcag_aaa_normal_pass": wcag_aaa_normal,
        "cwv_p75_all_good": cwv_good,
        "eagerness_safe": eagerness_safe,
        "approved_prefetch_urls": safe_prefetch,
    }


# ---------------------------------------------------------------------------
# BK-622: Clean-Room Thermal PI Duty-Cycle Governor (LGPL Quarantined)
# ---------------------------------------------------------------------------


def bk622_cleanroom_thermal_duty_cycle_controller(
    workload_steps: int = 30,
    *,
    ambient_c: float = 28.0,
    initial_temp_c: float = 55.0,
    target_temp_c: float = 72.0,
    thermal_limit_c: float = 82.0,
    kp: float = 0.045,
    ki: float = 0.008,
    min_duty: float = 0.20,
) -> dict[str, Any]:
    """Clean-room Newton cooling + PI anti-windup duty-cycle governor (zero LGPL code copied)."""
    if workload_steps < 1 or min_duty <= 0.0 or min_duty > 1.0:
        raise ValueError("Invalid thermal simulation parameters")
    temp = float(initial_temp_c)
    integral_err = 0.0
    duties: list[float] = []
    temps: list[float] = []

    for _ in range(workload_steps):
        err = temp - float(target_temp_c)
        integral_err = float(np.clip(integral_err + err, -25.0, 25.0))
        u = float(np.clip(1.0 - kp * err - ki * integral_err, min_duty, 1.0))
        # Discrete-time first-order thermal plant: dT = heat_gain * u - cooling * (T - T_amb)
        temp = temp + (11.5 * u) - 0.19 * (temp - float(ambient_c))
        duties.append(u)
        temps.append(temp)

    max_temp = max(temps)
    return {
        "kernel_id": "BK-622",
        "source_repo": "vastsa/PI-Desktop",
        "spdx_license": "LGPL-3.0",
        "copyleft_quarantined_clean_room_spec_only": True,
        "peak_temp_c": round(max_temp, 3),
        "final_temp_c": round(temps[-1], 3),
        "mean_duty_cycle": round(float(np.mean(duties)), 4),
        "stayed_below_thermal_limit": bool(max_temp < thermal_limit_c),
    }


# ---------------------------------------------------------------------------
# BK-623: V54 Items 52 & 53 - 5-Rung Scholarly DOI + Damerau-Levenshtein Cascade
# ---------------------------------------------------------------------------


def damerau_levenshtein_distance(a: str, b: str) -> int:
    """True Damerau-Levenshtein distance with adjacent character transpositions at unit cost."""
    s1 = a.strip().lower()
    s2 = b.strip().lower()
    len1, len2 = len(s1), len(s2)
    inf = len1 + len2
    da: dict[str, int] = {}
    score = [[0] * (len2 + 2) for _ in range(len1 + 2)]
    score[0][0] = inf
    for i in range(0, len1 + 1):
        score[i + 1][0] = inf
        score[i + 1][1] = i
    for j in range(0, len2 + 1):
        score[0][j + 1] = inf
        score[1][j + 1] = j

    for i in range(1, len1 + 1):
        db = 0
        for j in range(1, len2 + 1):
            i1 = da.get(s2[j - 1], 0)
            j1 = db
            cost = 0 if s1[i - 1] == s2[j - 1] else 1
            if cost == 0:
                db = j
            score[i + 1][j + 1] = min(
                score[i][j] + cost,
                score[i + 1][j] + 1,
                score[i][j + 1] + 1,
                score[i1][j1] + (i - i1 - 1) + 1 + (j - j1 - 1),
            )
        da[s1[i - 1]] = i
    return score[len1 + 1][len2 + 1]


_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b")
_ARXIV_RE = re.compile(r"\b(?:arxiv:)?(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.IGNORECASE)
_OPENALEX_RE = re.compile(r"\b(W\d{7,12})\b")


def bk623_five_rung_scholarly_doi_surname_cascade(
    query: Mapping[str, Any],
    catalog: Sequence[Mapping[str, Any]],
    *,
    min_fuzzy_similarity: float = 0.80,
) -> dict[str, Any]:
    """Resolve scholarly citation via 5 deterministic rungs: DOI -> arXiv -> OpenAlex -> Title/Year -> Damerau-Levenshtein Author+Year."""
    raw_doi = str(query.get("doi") or query.get("raw_citation") or "")
    doi_m = _DOI_RE.search(raw_doi)
    if doi_m:
        norm_doi = doi_m.group(1).lower().rstrip(".")
        for rec in catalog:
            if str(rec.get("doi") or "").strip().lower() == norm_doi:
                return {"kernel_id": "BK-623", "resolved": True, "rung": 1, "rung_name": "EXACT_DOI", "record_id": rec.get("id"), "confidence": 1.0}

    raw_ax = str(query.get("arxiv_id") or query.get("raw_citation") or "")
    ax_m = _ARXIV_RE.search(raw_ax)
    if ax_m:
        base_ax = ax_m.group(1).lower().split("v")[0]
        for rec in catalog:
            rec_ax = str(rec.get("arxiv_id") or "").strip().lower().split("v")[0]
            if rec_ax and rec_ax == base_ax:
                return {"kernel_id": "BK-623", "resolved": True, "rung": 2, "rung_name": "ARXIV_ID", "record_id": rec.get("id"), "confidence": 0.99}

    raw_oa = str(query.get("openalex_id") or query.get("raw_citation") or "")
    oa_m = _OPENALEX_RE.search(raw_oa)
    if oa_m:
        target_oa = oa_m.group(1)
        for rec in catalog:
            if str(rec.get("openalex_id") or "").strip() == target_oa:
                return {"kernel_id": "BK-623", "resolved": True, "rung": 3, "rung_name": "OPENALEX_WORK_ID", "record_id": rec.get("id"), "confidence": 0.98}

    q_title = re.sub(r"[^a-z0-9]+", " ", str(query.get("title") or "").lower()).strip()
    q_year = int(query["year"]) if query.get("year") is not None else None
    if q_title:
        for rec in catalog:
            r_title = re.sub(r"[^a-z0-9]+", " ", str(rec.get("title") or "").lower()).strip()
            r_year = int(rec["year"]) if rec.get("year") is not None else None
            if r_title and r_title == q_title and (q_year is None or r_year == q_year):
                return {"kernel_id": "BK-623", "resolved": True, "rung": 4, "rung_name": "CROSSREF_EXACT_TITLE_YEAR", "record_id": rec.get("id"), "confidence": 0.95}

    q_surname = str(query.get("first_author_surname") or "").strip().lower()
    if q_surname:
        best_rec: Mapping[str, Any] | None = None
        best_sim = 0.0
        best_dist = 999
        for rec in catalog:
            r_surname = str(rec.get("first_author_surname") or "").strip().lower()
            r_year = int(rec["year"]) if rec.get("year") is not None else None
            if not r_surname:
                continue
            if q_year is not None and r_year is not None and abs(q_year - r_year) > 1:
                continue
            dist = damerau_levenshtein_distance(q_surname, r_surname)
            max_len = max(len(q_surname), len(r_surname), 1)
            sim = 1.0 - (float(dist) / float(max_len))
            if sim > best_sim:
                best_sim = sim
                best_rec = rec
                best_dist = dist
        if best_rec is not None and best_sim >= min_fuzzy_similarity:
            return {
                "kernel_id": "BK-623",
                "resolved": True,
                "rung": 5,
                "rung_name": "DAMERAU_LEVENSHTEIN_SURNAME_YEAR",
                "record_id": best_rec.get("id"),
                "edit_distance": best_dist,
                "confidence": round(0.80 + 0.14 * best_sim, 4),
            }

    return {"kernel_id": "BK-623", "resolved": False, "rung": 0, "rung_name": "UNRESOLVED", "record_id": None, "confidence": 0.0}


# ---------------------------------------------------------------------------
# BK-624: V54 Items 56 & 29 - CTAN mtpro2 PUA Decoder + Halmos Sigma-Ring AST
# ---------------------------------------------------------------------------


MTPRO2_PUA_GLYPH_MAP: dict[str, str] = {
    "\ue000": "integral",
    "\ue001": "contour_integral",
    "\ue002": "sum",
    "\ue003": "prod",
    "\ue004": "cup",
    "\ue005": "cap",
    "\ue006": "subset_eq",
    "\ue007": "in",
    "\ue008": "emptyset",
    "\ue009": "forall",
    "\ue00a": "exists",
    "\ue010": "P",
    "\ue011": "E",
    "\ue012": "R",
}


def bk624_mtpro2_pua_decoder_and_halmos_sigma_ring_verifier(
    raw_formula_text: str,
    universe: Sequence[int],
    collection_subsets: Sequence[Sequence[int]],
    atomic_weights: Mapping[int, float],
    *,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """Decode CTAN mtpro2 PUA codepoints to pure 7-bit ASCII and verify Halmos sigma-ring & Caratheodory pre-measure axioms."""
    decoded = raw_formula_text
    pua_replaced = 0
    for glyph, token in MTPRO2_PUA_GLYPH_MAP.items():
        if glyph in decoded:
            cnt = decoded.count(glyph)
            decoded = decoded.replace(glyph, f" {token} ")
            pua_replaced += cnt
    # Replace any remaining Private Use Area U+E000..U+F8FF deterministically
    residual_pua: list[str] = []
    out_chars: list[str] = []
    for ch in decoded:
        cp = ord(ch)
        if 0xE000 <= cp <= 0xF8FF:
            residual_pua.append(f"PUA_{cp:04X}")
            out_chars.append(f" PUA_{cp:04X} ")
        elif cp > 127:
            out_chars.append(" ")
        else:
            out_chars.append(ch)
    clean_ascii = re.sub(r"\s+", " ", "".join(out_chars)).strip()

    u_set = frozenset(int(x) for x in universe)
    ring_sets = {frozenset(int(x) for x in sub) for sub in collection_subsets}

    has_empty = frozenset() in ring_sets
    subset_of_u = all(s.issubset(u_set) for s in ring_sets)
    closed_union = True
    closed_diff = True
    additivity_max_err = 0.0

    def measure(s: frozenset[int]) -> float:
        return sum(float(atomic_weights.get(elem, 0.0)) for elem in s)

    non_negative = all(float(v) >= -tol for v in atomic_weights.values())
    empty_zero = abs(measure(frozenset())) <= tol

    ordered_sets = list(ring_sets)
    for a in ordered_sets:
        for b in ordered_sets:
            if (a | b) not in ring_sets:
                closed_union = False
            if (a - b) not in ring_sets:
                closed_diff = False
            lhs = measure(a | b)
            rhs = measure(a) + measure(b) - measure(a & b)
            additivity_max_err = max(additivity_max_err, abs(lhs - rhs))

    is_sigma_ring = bool(has_empty and subset_of_u and closed_union and closed_diff)
    is_sigma_algebra = bool(is_sigma_ring and (u_set in ring_sets))
    caratheodory_premeasure_valid = bool(is_sigma_ring and non_negative and empty_zero and additivity_max_err <= tol)

    return {
        "kernel_id": "BK-624",
        "decoded_ascii_formula": clean_ascii,
        "pure_7bit_ascii_verified": all(ord(c) < 128 for c in clean_ascii),
        "mtpro2_glyphs_decoded": pua_replaced + len(residual_pua),
        "is_halmos_sigma_ring": is_sigma_ring,
        "is_sigma_algebra_on_universe": is_sigma_algebra,
        "caratheodory_premeasure_valid": caratheodory_premeasure_valid,
        "finite_additivity_max_error": additivity_max_err,
    }


def evaluate_sovereign_v70_suite() -> dict[str, Any]:
    """Run deterministic smoke & invariant verification across all 12 Sovereign V70 kernels (BK-613..BK-624)."""
    r613 = bk613_minimind_rope_swiglu_distiller(
        [[0.4, -0.2, 0.7, 0.1], [0.8, 0.3, -0.5, 0.6], [0.2, 0.9, 0.4, -0.3]],
        teacher_logits=[0.35, -0.15, 0.25],
    )
    rng = np.random.default_rng(20261128)
    w_mat = rng.normal(0.0, 0.4, size=(4, 6))
    x_mat = rng.normal(0.0, 1.0, size=(32, 6))
    y_vec = (np.mean(x_mat @ w_mat.T, axis=1) > 0.0).astype(int)
    r614 = bk614_openvino_asymmetric_int8_drift_gate(w_mat, x_mat, y_vec)
    r615 = bk615_nginx_leaky_bucket_swr_sleep_gate(
        [0.0, 0.05, 0.10, 0.20],
        now_utc_iso="2026-11-28T15:00:00Z",
        cache_age_sec=30.0,
    )
    r616 = bk616_cleanroom_adaptive_range_work_stealing(40_000_000, [120.0, 80.0, 40.0])
    r617 = bk617_autoclip_submodular_wpa_summarizer(
        [0.24, -0.31, 0.04, 0.19],
        [14.0, 18.0, 15.0, 16.0],
        [[1.0, 0.0], [0.1, 0.9], [0.95, 0.05], [-0.6, 0.8]],
        budget_sec=40.0,
    )
    r618 = bk618_plannotator_plan_diff_approval_gate(
        ["wave-1: calibrate", "wave-2: wire"],
        ["wave-1: calibrate", "wave-2: wire", "wave-3: gate"],
        ["wave-1: calibrate", "wave-2: wire", "wave-3: gate"],
    )
    r619 = bk619_nod_ocr_dag_idempotency_and_blast_radius(
        [("ingest", "calibrate"), ("calibrate", "gate"), ("gate", "publish")],
        ["calibrate"],
    )
    r620 = bk620_lean_formal_simplex_and_kelly_witness(
        [0.545, 0.500],
        [0.5215, 0.4785],
        [0.30, 0.30, 0.70, 0.70],
        [0, 1, 1, 1],
    )
    r621 = bk621_stitch_cwv_contrast_and_speculation_budget(
        "#F4F7FB",
        "#0B0F17",
        lcp_ms=1650.0,
        inp_ms=95.0,
        cls_score=0.02,
        candidate_prefetch_paths=["/ev", "/record", "/tools/promo-ev", "/admin", "/api/ingest"],
    )
    r622 = bk622_cleanroom_thermal_duty_cycle_controller()
    r623 = bk623_five_rung_scholarly_doi_surname_cascade(
        {"first_author_surname": "Breir", "year": 1950},
        [{"id": "brier-1950", "doi": "10.1175/1520-0493(1950)078<0001:vofeit>2.0.co;2", "first_author_surname": "Brier", "year": 1950}],
    )
    power_set_3 = [
        [],
        [1],
        [2],
        [3],
        [1, 2],
        [1, 3],
        [2, 3],
        [1, 2, 3],
    ]
    r624 = bk624_mtpro2_pua_decoder_and_halmos_sigma_ring_verifier(
        "\ue010(A \ue004 B) = \ue000 f d_mu",
        [1, 2, 3],
        power_set_3,
        {1: 0.2, 2: 0.3, 3: 0.5},
    )

    return {
        "schema": "gse.sovereign_v70_gh12_v54.v1",
        "kernel_ids": list(SOVEREIGN_V70_KERNEL_IDS),
        "gh12_repos_accounted": len(GH12_LICENSE_CLASSIFICATION),
        "copyleft_quarantined_repos": sorted(
            k for k, v in GH12_LICENSE_CLASSIFICATION.items() if v["copyleft_quarantined"]
        ),
        "results": {
            "BK-613": r613,
            "BK-614": r614,
            "BK-615": r615,
            "BK-616": r616,
            "BK-617": r617,
            "BK-618": r618,
            "BK-619": r619,
            "BK-620": r620,
            "BK-621": r621,
            "BK-622": r622,
            "BK-623": r623,
            "BK-624": r624,
        },
    }
