# Engine Spec: F_{t^-}-Adapted PIT Decision Ledger, De-Vigged Brier Audit & Event-Gated Execution

Date: 2026-12-08 (UTC)
Module: `intelligence/calibration/pit_decision_ledger_and_devig_brier.py`
Wired Gates: `scripts/ops/gse_sniper_card.py`, `scripts/ops/verify_and_wire_all_layers_before_sim.py`

## 1. Architecture Mapping to GSE 5-Stage Pipeline

| Pipeline Surface | Math Kernel | Enforced Law / Failure Prevented |
|---|---|---|
| Layer 1 (`devig_odds_to_simplex`) | 60-step bisection power de-vig + multiplicative normalization onto Delta^{K-1} | Prevents Maniscalco (2025) raw-vig winner Brier optimism (`-110/-110` coin flip reporting `0.22676` instead of `0.25000`) and verifies `market_fair_prob` consistency on `SniperCandidate` (`QUARANTINE_UNDEVIGGED_MARKET_PROB`) |
| Stage 4 Calibration (`build_and_audit_pit_decision_ledger`) | Causal `epoch < e_t` simplex inverse-temperature fit + SHA-256 pre-kickoff hash chain (`entry_sha256` excludes `outcome_idx`) | Guarantees F_{t^-}-measurability; prevents retroactive hindsight calibration drift (`QUARANTINE_NON_ADAPTED_CALIBRATION`) and flags tampering via `NonAdaptedLedgerError` |
| Calibration Audit (`audit_raw_vs_devig_brier`) | Uniform baseline (`0.25` binary, `(K-1)/K` multiclass), Bayes aleatoric floor `E[q(1-q)]`, `BSS_vs_devig_mkt` | Blocks claiming `0.201 < 0.250` as standalone alpha without clearing de-vigged sharp consensus and aleatoric floor |
| Stage 5 Sizing (`confidence_blended_friction_kelly`) | `p_blend = (1 - w_c) q_devig + w_c p_pit`, quadratic longshot penalty `tau_req`, `<= 12%` divergence quarantine | Aligns market-shrunk posterior sizing with vig and longshot overround frictions |
| In-Play / Exit Guards (`evaluate_event_gated_inplay_entry`, `absorbed_martingale_local_vol`, `evaluate_first_crossing_cashout`) | Pre-event innovation subtraction (`Delta_innov`), boundary-degenerate Brownian vol `Sigma_t(p) = phi(Phi^{-1}(p)) * sqrt(nu/R)`, first-crossing cash-out buffer | Blocks stale pre-event disagreement re-observation (`BLOCKED_PRE_EVENT_DISAGREEMENT_REOBSERVATION`) and scales exit overshoot threshold cleanly near `{0, 1}` boundaries |
