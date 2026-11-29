#!/usr/bin/env python3
"""Runner for Wave 3: executes Hybrid RRF, Causal & Red-Team Audits, Bandit, Injury Hazards, and CQRS Replay."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.causal.wave5_causal_and_redteam_audits import (
    albert_angelis_qb_perturbation_audit,
    baumer_opponent_adjusted_ep_audit,
    decroos_vaep_calibration_audit,
    evaluate_wiring_change_causal_effect,
    millington_powers_rf_comps_and_ess,
    parikh_position_feature_and_walkforward_gate,
    yam_lopez_fourth_down_atc,
)
from intelligence.ops.wave3_4_bandit_cqrs_health import (
    fit_injury_return_hazards,
    replay_sweep_event_log_cqrs,
    run_sweep_bandit_allocation,
)
from intelligence.retrieval.hybrid_rrf_retriever import build_and_audit_hybrid_rrf


def main() -> int:
    rrf = build_and_audit_hybrid_rrf(write_artifact=True)
    bandit = run_sweep_bandit_allocation(write_artifact=True)
    causal = evaluate_wiring_change_causal_effect()
    yl = yam_lopez_fourth_down_atc()
    bau = baumer_opponent_adjusted_ep_audit()
    dec = decroos_vaep_calibration_audit()
    rf_comps = millington_powers_rf_comps_and_ess()
    qb_pert = albert_angelis_qb_perturbation_audit()
    parikh_chk = parikh_position_feature_and_walkforward_gate(
        qb_features=["passing_yards", "pass_tds", "attempts", "interceptions", "sacks"],
        train_dates=["2021-09-09", "2024-12-29"],
        test_dates=["2025-09-04", "2025-12-28"],
    )
    hazards = fit_injury_return_hazards()
    cqrs = replay_sweep_event_log_cqrs()

    audit_payload = {
        "schema": "wave3_4_5_causal_bandit_cqrs_audit_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        **causal,  # top-level 'effect_estimate' block required by Wave 5 Step 10
        "yam_lopez_4th_down_atc": yl,
        "baumer_opponent_adjusted_ep": bau,
        "decroos_vaep_calibration": dec,
        "millington_powers_rf_comps": rf_comps,
        "albert_angelis_qb_perturbation": qb_pert,
        "parikh_and_walkforward_gate": parikh_chk,
        "injury_return_hazards": hazards,
        "cqrs_event_replay_and_queue": cqrs,
    }
    out_path = REPO_ROOT / "data" / "ops" / "wave3_4_5_causal_bandit_cqrs_audit_2026_11_29.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(audit_payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"RRF docs={rrf['indexed_documents_count']} | BANDIT events={bandit['total_events_processed']} | "
        f"ATE={causal['effect_estimate']['ate']} Gamma*={causal['effect_estimate']['wager_marginal_sensitivity_gamma_flip']} | "
        f"CQRS replayed={cqrs['events_replayed']} dups={cqrs['duplicate_events_caught_by_replay']} -> {out_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
