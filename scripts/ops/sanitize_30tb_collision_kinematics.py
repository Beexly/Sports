"""Air-gapped 30TB broadcast collision kinematics sanitizer for GSI clean-room bailment."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
from typing import Any

PRONY_TAUS = (0.05, 2.5, 65.0)
FORBIDDEN_SOURCE_KEYS = frozenset({
    "ngs_tracking",
    "next_gen_stats",
    "kaggle_bdb",
    "raw_video_frame",
    "game_id",
    "play_id",
    "utc_timestamp",
    "stadium",
    "team",
    "jersey_number",
    "player_name",
    "score",
    "down_distance",
})
ALLOWED_SHELL_ARCHETYPES = frozenset({
    "BARE_COMPLIANT",
    "BARE_STIFF",
    "PADDED_COMPLIANT",
    "PADDED_STIFF",
})


def sanitize_collision_batch(
    raw_rows: list[dict[str, Any]],
    k_anonymity: int = 15,
    rng_seed: int | None = None,
) -> tuple[list[dict[str, Any]], str]:
    ephemeral_key = secrets.token_bytes(32)
    cell_counts: dict[tuple[str, str], int] = {}
    staged: list[tuple[tuple[str, str], dict[str, Any]]] = []

    for row in raw_rows:
        for bad in FORBIDDEN_SOURCE_KEYS:
            if bad in row and row[bad] not in (None, "", False):
                if bad in {"ngs_tracking", "next_gen_stats", "kaggle_bdb", "raw_video_frame"}:
                    raise ValueError(f"Clean-room license violation: prohibited source field {bad}")
        speed = float(row["closing_speed_mps"])
        if not (0.5 <= speed <= 12.5):
            continue
        dropped_ratio = float(row.get("occluded_ratio", 0.0))
        if dropped_ratio > 0.25:
            continue
        arch = str(row["shell_archetype"])
        if arch not in ALLOWED_SHELL_ARCHETYPES:
            raise ValueError(f"Invalid coarsened shell_archetype: {arch}")
        sector = str(row.get("impact_sector", "CROWN"))
        obliq = float(row["impact_obliquity_rad"])
        if not (0.0 <= obliq <= math.pi / 2.0 + 1e-6):
            raise ValueError("impact_obliquity_rad out of [0, pi/2]")

        raw_uid = f"{row.get('internal_track_id', '')}:{speed:.4f}:{obliq:.4f}".encode("utf-8")
        collision_uid = hmac.new(ephemeral_key, raw_uid, hashlib.sha256).hexdigest()[:16]

        dt = float(row.get("prior_hit_dt_sec", 300.0))
        dw = row["prv_xyz_rad_s"]
        dw_mag = math.sqrt(sum(float(v) ** 2 for v in dw))
        prony_q = [round(math.exp(-dt / tau) * 0.0 + g * dw_mag, 8) for tau, g in zip(PRONY_TAUS, (0.45, 0.35, 0.20))]

        out_row = {
            "collision_uid": collision_uid,
            "frame_rate_hz": round(float(row.get("frame_rate_hz", 59.94)), 2),
            "homography_cov_m2": [float(x) for x in row["homography_cov_m2"][:3]],
            "shell_archetype": arch,
            "mandibular_vector_flag": bool(row["mandibular_vector_flag"]),
            "closing_speed_mps": round(speed, 4),
            "impact_obliquity_rad": round(obliq, 5),
            "pla_peak_g": round(float(row["pla_peak_g"]), 4),
            "prv_xyz_rad_s": [round(float(x), 5) for x in dw[:3]],
            "pra_peak_rad_s2": round(float(row["pra_peak_rad_s2"]), 3),
            "prior_hit_dt_sec": round(min(max(dt, 0.5), 300.0), 3),
            "prony_q_modes": prony_q,
            "sulcal_strain_mps95": round(float(row["sulcal_strain_mps95"]), 6),
            "bric_score": round(float(row["bric_score"]), 5),
        }
        cell = (arch, sector)
        cell_counts[cell] = cell_counts.get(cell, 0) + 1
        staged.append((cell, out_row))

    # Destroy ephemeral key reference immediately
    del ephemeral_key

    # Enforce k-anonymity per (shell_archetype, impact_sector)
    filtered = [r for cell, r in staged if cell_counts.get(cell, 0) >= k_anonymity]
    if not filtered:
        raise ValueError(f"Zero records cleared k>={k_anonymity} anonymity threshold")

    # Deterministic or CSPRNG shuffle to destroy temporal order
    if rng_seed is not None:
        import random
        random.Random(rng_seed).shuffle(filtered)
    else:
        secrets.SystemRandom().shuffle(filtered)

    digest = hashlib.sha256(json.dumps(filtered, sort_keys=True).encode("utf-8")).hexdigest()
    for r in filtered:
        r["batch_receipt_sha256"] = digest
    return filtered, digest
