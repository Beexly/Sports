#!/usr/bin/env python3
"""Runner for Wave 2: emits Kalman states, absorbing-chain EP, and live JAX@BAL simulator verification JSON."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.reasoning.layers.layer_registry import build_context_packet
from intelligence.simulation.wave5_sim_math_suite import (
    build_absorbing_chain_drive_ep,
    fit_kalman_team_qb_states,
)
from scripts.ops.gse_coach_mind_simulator import (
    load_sealed_object_readonly,
    simulate_matchup_pbp,
)


def main() -> int:
    kal = fit_kalman_team_qb_states(write_artifact=True)
    ch = build_absorbing_chain_drive_ep(write_artifact=True)
    pkt_bal = build_context_packet(
        {
            "game_id": "2026_09_JAX_BAL",
            "home_team": "BAL",
            "away_team": "JAX",
            "kickoff_utc": "2026-11-06T01:15:00Z",
            "as_of": "2026-11-05T18:00:00Z",
        },
        write_to_disk=True,
    )
    sealed_obj, digest = load_sealed_object_readonly("/opt/model/sealed_baseline.json")
    sim_out = simulate_matchup_pbp(
        away="JAX",
        home="BAL",
        away_inj=[],
        home_inj=[],
        sealed_state=sealed_obj,
        expected_hash=digest,
        n_sims=2000,
        seed=2026,
        return_vectors=False,
        pre_sim_context_packet=pkt_bal,
    )
    out_path = REPO_ROOT / "data" / "engine" / "sim_wave5_verified_2026_09_JAX_BAL.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(sim_out, indent=2, default=str) + "\n", encoding="utf-8")
    print(
        f"KALMAN teams={len(kal['teams'])} qbs={len(kal['qbs'])} | "
        f"CHAIN states={ch['n_transient_states']} dis={ch['n_buckets_with_large_disagreement']} | "
        f"SIM matchup={sim_out['matchup']} W1_pass={sim_out.get('wasserstein_w1_yards', {}).get('combined_game_pass_yards_w1')} -> {out_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
