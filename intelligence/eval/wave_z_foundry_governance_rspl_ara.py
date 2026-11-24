"""Wave Z Foundry Governance: 5-Repo Non-Predictive Domain Quarantine, Skywork RSPL/SEPL Lineage & ARA/ResearchClawBench Seal.

Implements:
- Explicit domain quarantine registry keeping non-predictive codebases (`alibaba/alpha`,
  `google-deepmind/lab`, `liangdabiao/amazon-sorftime-research-MCP-skill`,
  `stepfun-ai/gelab-zero`, `darkzOGx/youtube-automation-agent`) at strictly 0.0 prediction weight.
- `RsplSeplLineageManager` separating immutable Resource Substrate Protocol Layer (`rspl_substrate_sha256`)
  from mutable Self-Evolution Protocol Layer (`sepl_commits`) with deterministic commit and rollback.
- `compute_ara_rigor_seal_and_rcb_score` evaluating all 6 Agent-Native Research Artifact (ARA) dimensions
  and ResearchClawBench dual-mode scoring strictly from measured empirical inputs.

Strict 7-bit ASCII, zero external network/pickle dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


NON_PREDICTIVE_QUARANTINED_REPOS: Dict[str, Dict[str, Any]] = {
    "alibaba/alpha": {
        "prediction_weight": 0.0,
        "non_predictive_quarantined": True,
        "gpl_quarantined": False,
        "reason": "Android app-startup PERT/DAG task scheduler (Java/XML), not quantitative alpha generation.",
        "permitted_non_predictive_role": "DAG orchestration scheduling topology only.",
    },
    "google-deepmind/lab": {
        "prediction_weight": 0.0,
        "non_predictive_quarantined": True,
        "gpl_quarantined": True,
        "reason": "GPL-2.0 Quake III first-person 3D maze navigation environment, non-sports domain.",
        "permitted_non_predictive_role": "Clean-room concept study only; GPL-2.0 excluded from production runtime.",
    },
    "liangdabiao/amazon-sorftime-research-MCP-skill": {
        "prediction_weight": 0.0,
        "non_predictive_quarantined": True,
        "gpl_quarantined": False,
        "reason": "E-commerce ASIN / SellerSprite / 1688 retail margin skill, zero predictive sports signal.",
        "permitted_non_predictive_role": "SSE/mojibake JSON sanitizer concept only.",
    },
    "stepfun-ai/gelab-zero": {
        "prediction_weight": 0.0,
        "non_predictive_quarantined": True,
        "gpl_quarantined": False,
        "reason": "Android ADB smartphone GUI click/slide automation agent.",
        "permitted_non_predictive_role": "Sliding-window trajectory compression pattern only.",
    },
    "darkzOGx/youtube-automation-agent": {
        "prediction_weight": 0.0,
        "non_predictive_quarantined": True,
        "gpl_quarantined": False,
        "reason": "YouTube script/TTS/thumbnail automation pipeline.",
        "permitted_non_predictive_role": "Non-simulated empirical provenance guard pattern only.",
    },
}


class RsplSeplLineageManager:
    """SkyworkAI/DeepResearchAgent RSPL/SEPL boundary enforcer with versioned commit & rollback."""

    def __init__(self, rspl_substrate_sha256: str) -> None:
        if not str(rspl_substrate_sha256).strip():
            raise ValueError("rspl_substrate_sha256 must be non-empty")
        self.rspl_substrate_sha256: str = str(rspl_substrate_sha256).strip()
        self.sepl_commits: List[Dict[str, Any]] = []
        self.active_commit_id: str | None = None

    def verify_rspl_integrity(self, current_hash: str) -> bool:
        """Fail closed if the immutable RSPL data/evaluation substrate hash drifted."""
        return str(current_hash).strip() == self.rspl_substrate_sha256

    def commit_mutation(
        self,
        commit_id: str,
        spec: Dict[str, Any],
        metric_brier: float,
        rspl_hash_check: str | None = None,
        status: str = "keep",
    ) -> Dict[str, Any]:
        """Record an SEPL config/hyperparameter commit only if RSPL integrity holds."""
        if rspl_hash_check is not None and not self.verify_rspl_integrity(rspl_hash_check):
            raise ValueError("RSPL immutable substrate hash mismatch; refusing SEPL mutation")
        cid = str(commit_id).strip()
        if not cid:
            raise ValueError("commit_id must be non-empty")
        entry = {
            "commit_id": cid,
            "spec": dict(spec),
            "metric_brier": float(metric_brier),
            "status": str(status),
            "rolled_back": False,
        }
        self.sepl_commits.append(entry)
        if status == "keep":
            self.active_commit_id = cid
        return dict(entry)

    def rollback_to(self, commit_id: str) -> Dict[str, Any]:
        """Roll back active SEPL pointer to an earlier kept commit cleanly."""
        target_idx = -1
        for i, c in enumerate(self.sepl_commits):
            if c["commit_id"] == str(commit_id).strip():
                target_idx = i
                break
        if target_idx < 0:
            raise KeyError(f"Unknown SEPL commit_id: {commit_id}")
        for j in range(target_idx + 1, len(self.sepl_commits)):
            self.sepl_commits[j]["rolled_back"] = True
        self.sepl_commits[target_idx]["rolled_back"] = False
        self.active_commit_id = self.sepl_commits[target_idx]["commit_id"]
        return dict(self.sepl_commits[target_idx])

    def summary(self) -> Dict[str, Any]:
        active = next((c for c in self.sepl_commits if c["commit_id"] == self.active_commit_id), None)
        return {
            "rspl_substrate_sha256": self.rspl_substrate_sha256,
            "total_commits": len(self.sepl_commits),
            "active_commit_id": self.active_commit_id,
            "active_metric_brier": active["metric_brier"] if active else None,
            "rolled_back_count": sum(1 for c in self.sepl_commits if c["rolled_back"]),
        }


def compute_ara_rigor_seal_and_rcb_score(audit_inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Compute 6-dimension ARA Rigor Seal and ResearchClawBench dual-mode composite from real empirical metrics."""
    causal_ok = bool(audit_inputs.get("line_free_and_causal_verified", False))
    rspl_ok = bool(audit_inputs.get("rspl_integrity_verified", False))
    quarantine_ok = bool(audit_inputs.get("non_predictive_quarantine_enforced", False))

    dm_z = float(audit_inputs.get("dm_z_game_brier", 0.0))
    rfid_dm_z = float(audit_inputs.get("dm_z_rfid_mae", 0.0))
    cox_slope = float(audit_inputs.get("cox_slope", 1.0))
    ece = float(audit_inputs.get("ece", 0.05))
    brier_imp_bps = float(audit_inputs.get("brier_improvement_bps", 0.0))
    rfid_mae_imp = float(audit_inputs.get("rfid_mae_improvement_yds", 0.0))
    aci90_err = abs(float(audit_inputs.get("aci_90_coverage_error", 0.05)))
    feature_reduction_ratio = float(audit_inputs.get("feature_reduction_ratio", 0.0))

    d_causality = 100.0 if (causal_ok and rspl_ok) else (70.0 if causal_ok else 35.0)
    z_best = max(-dm_z, -rfid_dm_z, 0.0)
    d_stat_power = float(min(100.0, max(40.0, 55.0 + 10.0 * min(z_best, 4.5))))
    slope_err = abs(cox_slope - 1.0)
    d_probast = float(min(100.0, max(35.0, 100.0 - 120.0 * slope_err - 200.0 * max(0.0, ece - 0.015))))
    d_simplicity = float(min(100.0, max(50.0, 75.0 + 100.0 * max(0.0, feature_reduction_ratio))))
    d_lineage = 100.0 if rspl_ok else 50.0
    d_quarantine = 100.0 if quarantine_ok else 0.0

    dims = {
        "bitemporal_causality": round(d_causality, 2),
        "oos_statistical_power": round(d_stat_power, 2),
        "calibration_probast": round(d_probast, 2),
        "simplicity_discipline": round(d_simplicity, 2),
        "reproducibility_lineage": round(d_lineage, 2),
        "domain_quarantine": round(d_quarantine, 2),
    }
    ara_mean = float(sum(dims.values()) / len(dims))

    # ResearchClawBench Mode A (Quantitative Metric Gains) + Mode B (Diagnostic Rigor & ACI/Calibration)
    mode_a = float(min(100.0, max(20.0, 50.0 + 2.5 * max(0.0, brier_imp_bps) + 20.0 * max(0.0, rfid_mae_imp) + 2.0 * min(z_best, 6.0))))
    mode_b = float(min(100.0, max(20.0, 0.55 * ara_mean + 0.45 * max(0.0, 100.0 - 400.0 * aci90_err))))
    rcb_composite = 0.55 * mode_a + 0.45 * mode_b
    if rcb_composite >= 70.0:
        tier = "New-Discovery"
    elif rcb_composite >= 50.0:
        tier = "Re-Discovery"
    else:
        tier = "Below-Baseline"

    return {
        "ara_dimensions": dims,
        "ara_mean_score": round(ara_mean, 2),
        "research_claw_bench": {
            "mode_a_quant": round(mode_a, 2),
            "mode_b_diagnostic": round(mode_b, 2),
            "composite_score": round(rcb_composite, 2),
            "discovery_tier": tier,
        },
    }


__all__ = [
    "NON_PREDICTIVE_QUARANTINED_REPOS",
    "RsplSeplLineageManager",
    "compute_ara_rigor_seal_and_rcb_score",
]
