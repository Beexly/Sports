# Versioned Forecast Artifact Backend Contracts and Canonical GSE Mapping

**Date:** `2026-12-08`
**Doctrine:** Map directly onto existing [CANONICAL.md](file:///home/antigravity/Beexly/Sports/docs/ops/CANONICAL.md), [CALIBRATION_PIPELINE.md](file:///home/antigravity/Beexly/Sports/docs/ops/CALIBRATION_PIPELINE.md), [MODEL_PROMOTION_GATE_CONTRACT.md](file:///home/antigravity/Beexly/Sports/docs/frontier/MODEL_PROMOTION_GATE_CONTRACT.md), and [schema.prisma](file:///home/antigravity/Beexly/Sports/packages/db/prisma/schema.prisma) surfaces without introducing a parallel stack.

---

## 1. Operational Unit: 5 Versioned Forecast Artifacts Mapped to GSE Spine

| Artifact Contract | Canonical Schema & Code | Existing Prisma / Schema / Code Surfaces | Incremental Hardening Delta (Non-Parallel) |
| --- | --- | --- | --- |
| `source_observation` | `SourceObservation` in [forecast_artifact_contracts.schema.json](file:///home/antigravity/Beexly/Sports/schemas/v1/forecast_artifact_contracts.schema.json), `SourceObservationContract` in [forecast-artifact-contracts.ts](file:///home/antigravity/Beexly/Sports/packages/types/src/forecast-artifact-contracts.ts) | `SourceSnapshot`, `OddsLineSnapshot`, `SettlementObservation` in [schema.prisma](file:///home/antigravity/Beexly/Sports/packages/db/prisma/schema.prisma); [source-snapshot.ts](file:///home/antigravity/Beexly/Sports/packages/ingestion-pipeline/src/source-snapshot.ts) | Enforce `idempotency_key = source::external_id::source_revision::payload_hash` so new revisions never overwrite prior payloads; store explicit `event_time` vs `observed_at` vs `ingested_at`. |
| `normalized_fact` | `NormalizedFact` in JSON Schema & TS/Python modules | `Entity`, `GameSignal` in `schema.prisma`; `intelligence/sheaf_integrity` | Enforce VERSA (`2601.21981`) state transitions pre-accept; require `valid_time` + `known_at`; route malformed/conflicting inputs into `QUARANTINED_MALFORMED` or `QUARANTINED_CONFLICT`. |
| `feature_snapshot` | `FeatureSnapshot` in JSON Schema & TS/Python modules | `PickSignalSnapshot` in `schema.prisma`; [pit-validate.ts](file:///home/antigravity/Beexly/Sports/packages/feature-store/src/pit-validate.ts); [context_packet.schema.json](file:///home/antigravity/Beexly/Sports/schemas/v1/context_packet.schema.json) | Filter strictly by BOTH `valid_time <= as_of_time` AND `known_at <= as_of_time`; persist explicit `MISSING`, `STALE`, `CONFLICTING`, `QUARANTINED`, `FUTURE_LEAK` blocking states (`forecast_blocked`). |
| `forecast_run` | `ForecastRun` in JSON Schema & TS/Python modules | `Pick`, `PickProofReceipt`, `GateDecision`, `SealedSlatePacket` in `schema.prisma`; [pick-proof-receipt.ts](file:///home/antigravity/Beexly/Sports/packages/prediction-engine/src/pick-proof-receipt.ts); [reasoning_trace.schema.json](file:///home/antigravity/Beexly/Sports/schemas/v1/reasoning_trace.schema.json) | Bind atomic TRACEs version bundle (`model_version`, `code_commit`, `config_version`, `feature_definition_version`, `prompt_or_policy_version`, `runtime_env_version`), distribution, uncertainty `[p_low_90, p_high_90]`, gates, and `trust_posture`. |
| `settlement` | `Settlement` in JSON Schema & TS/Python modules | `SettlementRun`, `SettlementObservation`, `SettlementAnomaly`, `SettlementDecisionEvent`, `PickSettlementEvent`, `LossAutopsy` in `schema.prisma`; [settlement-evidence.ts](file:///home/antigravity/Beexly/Sports/packages/ingestion-pipeline/src/settlement-evidence.ts); [settlement-snapshots.ts](file:///home/antigravity/Beexly/Sports/packages/ingestion-pipeline/src/settlement-snapshots.ts) | Preserve append-only `correction_history` linked to `forecast_run_id` and score settled outputs (`brier`, `log_loss`, `clv_fair`, `bss_vs_market`) strictly on frozen replay snapshots. |

---

## 2. Six Hardening Workflows -> Existing Ops & Calibration Enforcement

1. **Ingest -> Preserve Raw -> Normalize -> Validate -> Reconcile:**
   - **Canonical mapping:** `CANONICAL.md` (`storage-source-payloads`, `src-clearance`, `src-free-first`) + `source-snapshot.ts` + `sheaf_integrity`.
   - **Executable contracts:** `validateSourceObservation`, `validateVersaStateTransition`, `reconcileNormalizedFacts` (TS & Python). Conflicting or malformed records never tie-break silently; they enter quarantine states with `quarantine_reason`.
2. **Point-in-Time Feature Building (`valid_time` vs `known_at`):**
   - **Canonical mapping:** `CALIBRATION_PIPELINE.md` (`timeHoldoutSplit`) + [pit-validate.ts](file:///home/antigravity/Beexly/Sports/packages/feature-store/src/pit-validate.ts) + `PickSignalSnapshot`.
   - **Executable contracts:** `buildPointInTimeFeatureSnapshot` / `build_pit_feature_snapshot` require both `valid_time <= as_of_time` AND `known_at <= as_of_time`. Updates true before cutoff (`valid_time <= as_of_time`) but learned after cutoff (`known_at > as_of_time`) trigger `FUTURE_LEAK` and set `forecast_blocked = true` on required inputs.
3. **Forecast Run Capture:**
   - **Canonical mapping:** `CANONICAL.md` (`Integrity`, `model-proof-receipt`, `model-commit-reveal`) + [proof-graph.ts](file:///home/antigravity/Beexly/Sports/apps/web/lib/proof/proof-graph.ts) + [autonomous_mlops_reliability_guards.py](file:///home/antigravity/Beexly/Sports/intelligence/ops/autonomous_mlops_reliability_guards.py).
   - **Executable contracts:** `build_and_verify_forecast_run` builds an embedded TRACEs artifact DAG (`source_observation -> feature_snapshot -> forecast_run`) validated directly via `verify_embedded_provenance_dag_and_config`.
4. **Offline Replay and Settlement:**
   - **Canonical mapping:** `CALIBRATION_PIPELINE.md` (offline dry-run & walk-forward scoring) + [settlement-evidence.ts](file:///home/antigravity/Beexly/Sports/packages/ingestion-pipeline/src/settlement-evidence.ts).
   - **Executable contracts:** `validateOfflineReplayAndSettlement` / `verify_offline_replay_and_settlement` fail closed when `rebuilt_from_live_mutated_feed` is true, when any frozen feature violates `known_at <= forecast_run.as_of_time`, or when `correction_history` timestamps are non-monotonic.
5. **Operational Observability:**
   - **Canonical mapping:** `CANONICAL.md` (`obs-tracing`, `obs-alerts`, `clv-coverage`, `settlement-health`).
   - **Executable contracts:** `evaluateOperationalObservability` / `evaluate_operational_observability` continuously monitor `feed_freshness_sec`, `feature_missingness_rate`, `schema_drift_count`, `reconciliation_failure_count`, `job_lag_sec`, `forecast_coverage_rate`, and `quarantined_record_count`.
6. **Promotion Gates:**
   - **Canonical mapping:** [MODEL_PROMOTION_GATE_CONTRACT.md](file:///home/antigravity/Beexly/Sports/docs/frontier/MODEL_PROMOTION_GATE_CONTRACT.md) + `CALIBRATION_PIPELINE.md` (`MODEL_VERSION` & `CALIBRATION_ADJUSTMENTS_ENABLED` owner gates).
   - **Executable contracts:** `evaluatePromotionGateContract` / `evaluate_promotion_gate` force `production_weight = 0.0` unless time-split replay on frozen snapshots, baseline comparison, all 3 promotion legs, cross-stage parity, and explicit owner approval hold (`unit_tests_passed` alone adds `UNIT_TESTS_DO_NOT_IMPLY_PREDICTIVE_VALIDITY`).

---

## 3. Mapping the 4 Starting Papers onto GSE Systems

| Paper | Verified Citation | Core Mechanism Translated | Bound GSE Surface |
| --- | --- | --- | --- |
| **VERSA** | [arXiv:2601.21981](https://arxiv.org/abs/2601.21981) (`Geonhee Jo et al., Jan 2026`) | Finite-state transition validation over sports event streams preventing impossible status/period/score progressions (`18.81%` baseline K-League stream errors). | `validateVersaStateTransition` / `validate_versa_state_transition` in [forecast-artifact-contracts.ts](file:///home/antigravity/Beexly/Sports/packages/types/src/forecast-artifact-contracts.ts) and [forecast_artifact_contracts.py](file:///home/antigravity/Beexly/Sports/intelligence/ops/forecast_artifact_contracts.py) |
| **UnespDataLens-RM** | [arXiv:2609.08184](https://arxiv.org/abs/2609.08184) (`Ronaldo Celso Messias Correia et al., Sep 2026`) | Cross-cutting M1-M8 governance, quality gates, bitemporal lineage, and explicit validation criteria instead of disconnected post-hoc cleanup. | `SourceObservation` -> `NormalizedFact` -> `FeatureSnapshot` -> `OperationalObservabilitySnapshot` lifecycle in JSON Schema + TS/Python contracts |
| **TRACEs** | [arXiv:2610.39981](https://arxiv.org/abs/2610.39981) (`Ty Anderson et al., Oct 2026`) | Embedded UUID provenance envelopes + Kahn DAG acyclicity + atomic rollback config tuple `c=(k,d,f,theta,p,e)` inside every artifact. | Direct reuse of `verify_embedded_provenance_dag_and_config` in [autonomous_mlops_reliability_guards.py](file:///home/antigravity/Beexly/Sports/intelligence/ops/autonomous_mlops_reliability_guards.py) inside `build_and_verify_forecast_run` |
| **MLOps-Bench** | [arXiv:2610.23506](https://arxiv.org/abs/2610.23506) (`Quoc Co Tran et al., Oct 2026`) | Rejecting unit-test-only proxy confidence in favor of Fail-to-Pass contract tests and cross-stage train-serve parity before promotion. | `PromotionGateRecord` (`unit_tests_passed_alone_insufficient: true`, `cross_stage_contract_parity_passed`) + cross-language parity tests in [test_forecast_artifact_contracts.py](file:///home/antigravity/Beexly/Sports/tests/unit/test_forecast_artifact_contracts.py) |

---

## 4. Hashes Prove Immutability, Never Source Truth

A valid SHA-256 `payload_hash` or `content_hash` proves byte-level immutability after capture (`hash_integrity_ok`). It does **not** prove the upstream source was accurate, timely, uncorrupted, or known before the forecast cutoff. Accordingly, `ForecastRun.trust_posture` separates `hash_integrity_ok` from `provenance_valid`, `bitemporal_pit_ok`, `reconciliation_ok`, and `completeness_ok` (`hash_is_not_truth_guard: true`), and `validateForecastRunContract` / `build_and_verify_forecast_run` mark `trustworthy = false` whenever any epistemic precondition fails even when all SHA-256 digests match.
