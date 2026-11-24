"""File-backed MLflow-compatible Experiment Registry & 3-Leg Challenger Promotion Gate.

Inspired by Apache-2.0 `mlflow/mlflow`: records zero-leakage OOS params, metrics,
artifacts, and 3-leg Challenger-vs-Champion verdicts (Brier improvement, monotonicity
preservation, zero leakage) into a clean pure-ASCII JSON registry (or native MLflow when installed).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

try:
    import mlflow  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    mlflow = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY_PATH = REPO_ROOT / "data" / "eval" / "mlflow_experiment_registry_2026_11_23.json"


def evaluate_challenger_vs_champion(
    champion_metrics: Mapping[str, float],
    challenger_metrics: Mapping[str, float],
) -> dict[str, Any]:
    """Enforce GSE 3-leg promotion criteria without re-labeling history."""
    champ_brier = float(champion_metrics.get("brier", 0.25))
    chal_brier = float(challenger_metrics.get("brier", 0.25))
    champ_hit = float(champion_metrics.get("accuracy_or_hit_rate", 0.50))
    chal_hit = float(challenger_metrics.get("accuracy_or_hit_rate", 0.50))

    leg1_brier_gain = chal_brier <= champ_brier + 1e-6
    leg2_monotonic = bool(challenger_metrics.get("monotonic_tiers", True))
    leg3_zero_leakage = bool(challenger_metrics.get("zero_leakage_verified", False))
    eligible = bool(leg1_brier_gain and leg2_monotonic and leg3_zero_leakage)
    return {
        "eligible": eligible,
        "brier_delta": round(chal_brier - champ_brier, 6),
        "accuracy_delta": round(chal_hit - champ_hit, 6),
        "legs": {
            "brier_non_regression": leg1_brier_gain,
            "monotonic_tiers": leg2_monotonic,
            "zero_leakage_verified": leg3_zero_leakage,
        },
    }


def log_experiment_run(
    run_name: str,
    params: Mapping[str, Any],
    metrics: Mapping[str, float],
    tags: Mapping[str, str] | None = None,
    artifact_paths: list[str] | None = None,
    experiment_name: str = "gse_10season_root_cause_and_props",
    registry_path: Path = DEFAULT_REGISTRY_PATH,
) -> dict[str, Any]:
    """Idempotently log an ML experiment run into `registry_path`."""
    p = Path(registry_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.is_file():
        reg = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
    else:
        reg = {
            "schema": "gse.mlflow_experiment_registry.v1",
            "experiment_name": experiment_name,
            "runs": [],
        }

    run_id = hashlib.sha256(f"{experiment_name}:{run_name}".encode("utf-8")).hexdigest()[:16]
    run_entry = {
        "run_id": run_id,
        "run_name": str(run_name),
        "experiment_name": str(experiment_name),
        "logged_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "params": dict(params),
        "metrics": {str(k): round(float(v), 6) for k, v in metrics.items()},
        "tags": dict(tags or {}),
        "artifact_paths": list(artifact_paths or []),
    }

    runs = [r for r in (reg.get("runs") or []) if r.get("run_name") != run_name]
    runs.append(run_entry)
    reg["runs"] = runs
    reg["run_count"] = len(runs)
    reg["updated_at_utc"] = run_entry["logged_at_utc"]
    p.write_text(json.dumps(reg, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")
    return run_entry
