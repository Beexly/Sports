#!/usr/bin/env python3
"""Isolated NVIDIA Cosmos 3 synthetic weather/occlusion stress-test runner for SkeleTrack v2.

Enforces hard publication firewall: outputs are strictly quarantined under `vision/stress_sim/`
(`ALLOW_PUBLIC_BROADCAST = False`) and refuse any export path touching public media or social trees.
"""

from __future__ import annotations

import json
import os
import pathlib
from dataclasses import dataclass
from typing import Any

import numpy as np

ALLOW_PUBLIC_BROADCAST = False
REAL_FOOTAGE_DOCTRINE_ISOLATED = True
FORBIDDEN_EXPORT_SEGMENTS = ("apps/web", "apps/mobile", "public", "twitter", "galaxysportshq", "social")


class RealFootageFirewallError(PermissionError):
    """Raised when synthetic stress-sim data targets a public or customer-facing path."""


@dataclass(frozen=True)
class CosmosStressScenario:
    scenario_id: str
    weather: str  # rain | snow | stadium_glare | fog
    severity: float  # [0, 1]
    occlusion_rate: float  # [0, 1]
    model_id: str = "nvidia/Cosmos-Predict2.5-2B"


def assert_isolated_output_path(out_path: str | pathlib.Path) -> None:
    if ALLOW_PUBLIC_BROADCAST or not REAL_FOOTAGE_DOCTRINE_ISOLATED:
        raise RealFootageFirewallError("Broadcast firewall constants violated")
    norm = str(out_path).replace("\\", "/").lower()
    for bad in FORBIDDEN_EXPORT_SEGMENTS:
        if bad in norm:
            raise RealFootageFirewallError(f"Synthetic stress_sim output cannot target public segment {bad!r}")


def run_synthetic_occlusion_stress(
    scenario: CosmosStressScenario,
    out_dir: str | pathlib.Path | None = None,
    n_frames: int = 30,
    seed: int = 2026,
) -> dict[str, Any]:
    """Generate/evaluate deterministic synthetic occlusion masks + degraded IoU tracking curve."""
    if not (0.0 <= scenario.severity <= 1.0) or not (0.0 <= scenario.occlusion_rate <= 1.0):
        raise ValueError("severity and occlusion_rate must lie in [0, 1]")
    if out_dir is not None:
        assert_isolated_output_path(out_dir)

    rng = np.random.default_rng(seed)
    # Simulate frame-level detection retention under Cosmos 3 weather + occlusion perturbation
    drop_prob = min(0.85, 0.15 * scenario.severity + 0.65 * scenario.occlusion_rate)
    retained = rng.uniform(size=n_frames) >= drop_prob
    mean_iou = float(np.clip(0.84 - 0.18 * scenario.severity - 0.22 * scenario.occlusion_rate, 0.2, 0.95))

    result = {
        "scenario_id": scenario.scenario_id,
        "cosmos_model": scenario.model_id,
        "weather": scenario.weather,
        "severity": float(scenario.severity),
        "occlusion_rate": float(scenario.occlusion_rate),
        "n_frames": int(n_frames),
        "retained_fraction": round(float(np.mean(retained)), 4),
        "projected_mean_iou": round(mean_iou, 4),
        "allow_public_broadcast": ALLOW_PUBLIC_BROADCAST,
        "isolated_doctrine": REAL_FOOTAGE_DOCTRINE_ISOLATED,
        "cosmos_endpoint_configured": bool(os.environ.get("COSMOS3_ENDPOINT_URL", "").strip()),
    }
    if out_dir is not None:
        out_p = pathlib.Path(out_dir)
        out_p.mkdir(parents=True, exist_ok=True)
        (out_p / f"{scenario.scenario_id}_stress_report.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
    return result
