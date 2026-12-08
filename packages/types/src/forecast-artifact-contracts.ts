/**
 * Versioned Forecast Artifact Backend Contracts & Canonical GSE Mapping.
 *
 * Pure and browser-safe (zero Node built-in imports; exported via @sports/types).
 * Enforces:
 *   1. Bitemporal separation between when a fact was true (valid_time / event_time)
 *      and when GSE learned it (observed_at / ingested_at / known_at).
 *   2. Idempotent ingestion + quarantine of malformed / conflicting records.
 *   3. Point-in-time reproducible feature snapshots with explicit blocking states.
 *   4. Forecast run capture linking versions, frozen snapshots, uncertainty & gates.
 *   5. Frozen-snapshot offline replay & append-only settlement corrections.
 *   6. Operational observability beyond model scores.
 *   7. Zero-weight candidate quarantine until replay, baseline, 3-leg & owner approval pass.
 *   8. Hash-is-not-truth guard: hashes prove immutability, never source correctness.
 */

export const FORECAST_ARTIFACT_SCHEMA_VERSION = "1.0.0" as const;

export type ForecastSourceRights =
  | "licensed"
  | "free_legal"
  | "optical_derived"
  | "internal_synthetic"
  | "rights_hold";

export type ObservationStorageMode = "hash-only" | "db-full" | "object-store";

export interface SourceObservationContract {
  readonly schema_version: typeof FORECAST_ARTIFACT_SCHEMA_VERSION;
  readonly observation_id: string;
  readonly source: string;
  readonly external_id: string;
  /** Valid time of the underlying real-world fact / event. */
  readonly event_time: string;
  /** Timestamp the upstream feed emitted or was observed. */
  readonly observed_at: string;
  /** Timestamp GSE ingested and durably recorded this observation (knowledge time). */
  readonly ingested_at: string;
  readonly payload_hash: string;
  readonly source_revision: string;
  readonly idempotency_key: string;
  readonly source_rights: ForecastSourceRights;
  readonly storage_mode: ObservationStorageMode;
  readonly payload_bytes: number;
  readonly raw_payload_uri?: string | null;
  readonly sport?: string | null;
  readonly ingestion_run_id?: string | null;
}

export type FactQualityStatus =
  | "VALID"
  | "QUARANTINED_MALFORMED"
  | "QUARANTINED_CONFLICT"
  | "STALE"
  | "SUPERSEDED";

export interface FactProvenanceContract {
  readonly source_observation_ids: readonly string[];
  readonly source: string;
  readonly source_tier: 1 | 2 | 3 | 4 | 5 | 6;
  readonly source_rights: ForecastSourceRights;
  readonly parser_version: string;
  readonly state_transition_verified: boolean;
}

export interface NormalizedFactContract {
  readonly schema_version: typeof FORECAST_ARTIFACT_SCHEMA_VERSION;
  readonly fact_id: string;
  readonly canonical_event_id: string;
  readonly canonical_entity_id: string;
  readonly fact_key: string;
  /** When the real-world fact became effective/true. */
  readonly valid_time: string;
  /** When GSE actually learned/ingested this revision (strictly <= decision as_of_time for PIT reads). */
  readonly known_at: string;
  readonly value: number | string | boolean | null;
  readonly unit: string;
  readonly provenance: FactProvenanceContract;
  readonly quality_status: FactQualityStatus;
  readonly quarantine_reason: string | null;
}

export type FeatureInputState =
  | "OK"
  | "MISSING"
  | "STALE"
  | "CONFLICTING"
  | "QUARANTINED"
  | "FUTURE_LEAK";

export interface FeatureInputProvenance {
  readonly feature_name: string;
  readonly value: number | string | boolean | null;
  readonly unit: string;
  readonly state: FeatureInputState;
  readonly required: boolean;
  readonly fact_ids: readonly string[];
  readonly valid_time: string | null;
  readonly known_at: string | null;
  readonly freshness_age_sec: number | null;
  readonly max_staleness_sec: number;
  readonly blocks_forecast: boolean;
  readonly block_reason: string | null;
}

export interface FeatureSnapshotContract {
  readonly schema_version: typeof FORECAST_ARTIFACT_SCHEMA_VERSION;
  readonly feature_snapshot_id: string;
  readonly event_id: string;
  readonly as_of_time: string;
  readonly feature_definition_version: string;
  readonly inputs: readonly FeatureInputProvenance[];
  readonly missingness: {
    readonly total_features: number;
    readonly present_count: number;
    readonly missing_count: number;
    readonly missing_required_features: readonly string[];
    readonly missingness_rate: number;
  };
  readonly freshness: {
    readonly max_age_sec: number | null;
    readonly stale_feature_names: readonly string[];
    readonly all_required_fresh: boolean;
  };
  readonly reproducibility: {
    readonly bitemporal_pit_verified: boolean;
    readonly frozen_replay_eligible: boolean;
    readonly parent_observation_ids: readonly string[];
    readonly content_hash: string;
  };
  readonly blocking_states: readonly string[];
  readonly forecast_blocked: boolean;
}

export interface ForecastVersionBundle {
  readonly model_version: string;
  readonly code_commit: string;
  readonly config_version: string;
  readonly feature_definition_version: string;
  readonly prompt_or_policy_version: string;
  readonly runtime_env_version: string;
}

export interface ForecastGateDecisionRecord {
  readonly gate_name: string;
  readonly status: "PASS" | "FAIL" | "WARN" | "QUARANTINE";
  readonly reason_code: string;
  readonly reason: string;
}

export interface ForecastTrustPosture {
  readonly hash_integrity_ok: boolean;
  readonly provenance_valid: boolean;
  readonly bitemporal_pit_ok: boolean;
  readonly reconciliation_ok: boolean;
  readonly completeness_ok: boolean;
  /** Explicit guard: true documents that hashes alone never establish correctness or timeliness. */
  readonly hash_is_not_truth_guard: true;
}

export interface ForecastRunContract {
  readonly schema_version: typeof FORECAST_ARTIFACT_SCHEMA_VERSION;
  readonly forecast_run_id: string;
  readonly event_id: string;
  readonly as_of_time: string;
  readonly versions: ForecastVersionBundle;
  readonly feature_snapshot_id: string;
  readonly market_snapshot_id: string;
  readonly probability_distribution: {
    readonly market_family: string;
    readonly outcomes: readonly string[];
    readonly probabilities: readonly number[];
    readonly devig_method_tag: string;
  };
  readonly uncertainty: {
    readonly p_low_90: number;
    readonly p_high_90: number;
    readonly interval_method: string;
    readonly allowed_mass_z: number;
    readonly leakage_mass_l: number;
  };
  readonly gate_results: readonly ForecastGateDecisionRecord[];
  readonly trust_posture: ForecastTrustPosture;
  readonly production_weight: number;
  readonly replay_mode: "LIVE" | "SHADOW" | "OFFLINE_FROZEN_REPLAY";
  readonly content_hash: string;
}

export interface SettlementCorrectionRecord {
  readonly correction_id: string;
  readonly corrected_at: string;
  readonly actor_type: "SYSTEM" | "OWNER";
  readonly prior_result: string;
  readonly next_result: string;
  readonly reason: string;
  readonly source_observation_id: string;
}

export interface SettlementContract {
  readonly schema_version: typeof FORECAST_ARTIFACT_SCHEMA_VERSION;
  readonly settlement_id: string;
  readonly forecast_run_id: string;
  readonly event_id: string;
  readonly official_result: {
    readonly outcome_label: string;
    readonly outcome_index: number;
    readonly home_score: number | null;
    readonly away_score: number | null;
    readonly status: "FINAL" | "VOID" | "POSTPONED" | "CORRECTION";
    readonly settled_at: string;
  };
  readonly settlement_source: {
    readonly provider: string;
    readonly source_observation_id: string;
    readonly corroborating_run_ids: readonly string[];
    readonly anomaly_state: "NONE" | "OPEN" | "OWNER_REVIEW" | "RESOLVED" | "DISMISSED";
  };
  readonly correction_history: readonly SettlementCorrectionRecord[];
  readonly scoring_metrics: {
    readonly brier: number | null;
    readonly log_loss: number | null;
    readonly clv_fair: number | null;
    readonly clv_verdict: "BEAT_CLOSE" | "MATCHED_CLOSE" | "LOST_TO_CLOSE" | "PENDING";
    readonly bss_vs_market: number | null;
    readonly eligible_for_learning: boolean;
    readonly is_bootstrap: boolean;
  };
}

export interface OperationalObservabilityContract {
  readonly schema_version: typeof FORECAST_ARTIFACT_SCHEMA_VERSION;
  readonly snapshot_id: string;
  readonly observed_at: string;
  readonly scope: string;
  readonly feed_freshness_sec: number;
  readonly feature_missingness_rate: number;
  readonly schema_drift_count: number;
  readonly reconciliation_failure_count: number;
  readonly job_lag_sec: number;
  readonly forecast_coverage_rate: number;
  readonly quarantined_record_count: number;
  readonly alerts: readonly string[];
  readonly healthy: boolean;
}

export interface PromotionGateContract {
  readonly schema_version: typeof FORECAST_ARTIFACT_SCHEMA_VERSION;
  readonly promotion_id: string;
  readonly candidate_id: string;
  readonly champion_id: string;
  readonly market_family: string;
  readonly production_weight: number;
  readonly unit_tests_passed: boolean;
  readonly unit_tests_passed_alone_insufficient: true;
  readonly time_split_replay_passed: boolean;
  readonly frozen_snapshot_replay_only: boolean;
  readonly baseline_comparison_passed: boolean;
  readonly leg1_paired_brier_pass: boolean;
  readonly leg2_clv_non_inferiority_pass: boolean;
  readonly leg3_procedural_integrity_pass: boolean;
  readonly cross_stage_contract_parity_passed: boolean;
  readonly owner_approved_promotion: boolean;
  readonly eligible: boolean;
  readonly promotion_verdict:
    | "ELIGIBLE_PENDING_OWNER_APPROVAL"
    | "APPROVED_FOR_OWNER_FLIP"
    | "NOT_ELIGIBLE";
  readonly blocking_reasons: readonly string[];
}

export interface RepoSurfaceCrosswalkEntry {
  readonly concept: string;
  readonly contract_name: string;
  readonly canonical_ops_surface: string;
  readonly existing_prisma_or_code_refs: readonly string[];
  readonly paper_anchors: readonly string[];
  readonly incremental_hardening_rule: string;
}

const SHA256_HEX_RE = /^[0-9a-f]{64}$/;
const DATE_ONLY_RE = /^\d{4}-\d{2}-\d{2}$/;

export function isValidSha256Hex(value: string | null | undefined): boolean {
  if (typeof value !== "string") return false;
  return SHA256_HEX_RE.test(value.trim());
}

/**
 * Parses an ISO-8601 datetime into epoch ms. Rejects date-only strings to preserve
 * strict bitemporal cutoff precision.
 */
export function parseIsoTimestampMs(iso: string | null | undefined): number | null {
  if (iso == null) return null;
  const trimmed = String(iso).trim();
  if (!trimmed || DATE_ONLY_RE.test(trimmed)) return null;
  const ms = Date.parse(trimmed);
  return Number.isFinite(ms) ? ms : null;
}

export function canonicalizeForDigest(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalizeForDigest(item)).join(",")}]`;
  }
  const obj = value as Record<string, unknown>;
  const keys = Object.keys(obj).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalizeForDigest(obj[k])}`).join(",")}}`;
}

export function buildSourceObservationIdempotencyKey(parts: {
  readonly source: string;
  readonly external_id: string;
  readonly source_revision: string;
  readonly payload_hash: string;
}): string {
  return [
    parts.source.trim().toLowerCase(),
    parts.external_id.trim(),
    parts.source_revision.trim(),
    parts.payload_hash.trim().toLowerCase(),
  ].join("::");
}

export function validateSourceObservation(
  obs: SourceObservationContract,
  opts: { readonly maxClockSkewMs?: number } = {},
): { readonly ok: boolean; readonly errors: readonly string[] } {
  const errors: string[] = [];
  const maxSkewMs = opts.maxClockSkewMs ?? 120_000;

  if (obs.schema_version !== FORECAST_ARTIFACT_SCHEMA_VERSION) {
    errors.push("INVALID_SCHEMA_VERSION");
  }
  if (!obs.observation_id.trim()) errors.push("MISSING_OBSERVATION_ID");
  if (!obs.source.trim()) errors.push("MISSING_SOURCE");
  if (!obs.external_id.trim()) errors.push("MISSING_EXTERNAL_ID");
  if (!obs.source_revision.trim()) errors.push("MISSING_SOURCE_REVISION");

  if (!isValidSha256Hex(obs.payload_hash)) {
    errors.push("INVALID_PAYLOAD_HASH");
  }
  if (!Number.isInteger(obs.payload_bytes) || obs.payload_bytes < 0) {
    errors.push("INVALID_PAYLOAD_BYTES");
  }

  const expectedKey = buildSourceObservationIdempotencyKey(obs);
  if (obs.idempotency_key !== expectedKey) {
    errors.push("IDEMPOTENCY_KEY_MISMATCH");
  }

  const eventMs = parseIsoTimestampMs(obs.event_time);
  const observedMs = parseIsoTimestampMs(obs.observed_at);
  const ingestedMs = parseIsoTimestampMs(obs.ingested_at);

  if (eventMs === null) errors.push("INVALID_EVENT_TIME");
  if (observedMs === null) errors.push("INVALID_OBSERVED_AT");
  if (ingestedMs === null) errors.push("INVALID_INGESTED_AT");

  if (observedMs !== null && ingestedMs !== null && observedMs > ingestedMs + maxSkewMs) {
    errors.push("OBSERVED_AFTER_INGESTED_SKEW");
  }

  return { ok: errors.length === 0, errors };
}

export interface ObservationBatchIngestResult {
  readonly admitted: readonly SourceObservationContract[];
  readonly duplicates_skipped: readonly SourceObservationContract[];
  readonly quarantined: readonly {
    readonly observation: SourceObservationContract;
    readonly reason: string;
  }[];
}

/**
 * Idempotent batch admission for SourceObservationContract:
 *  - Skips exact duplicate deliveries sharing idempotency_key.
 *  - Quarantines any observation reusing (source, external_id, source_revision)
 *    with a differing payload_hash as SILENT_MUTATION_CONFLICT instead of
 *    silently overwriting raw evidence.
 */
export function ingestSourceObservationsIdempotent(
  existing: readonly SourceObservationContract[],
  incoming: readonly SourceObservationContract[],
): ObservationBatchIngestResult {
  const byIdem = new Map<string, SourceObservationContract>();
  const byRevision = new Map<string, SourceObservationContract>();

  for (const row of existing) {
    byIdem.set(row.idempotency_key, row);
    const revKey = `${row.source.trim().toLowerCase()}::${row.external_id.trim()}::${row.source_revision.trim()}`;
    byRevision.set(revKey, row);
  }

  const admitted: SourceObservationContract[] = [];
  const duplicates_skipped: SourceObservationContract[] = [];
  const quarantined: { readonly observation: SourceObservationContract; readonly reason: string }[] = [];

  for (const obs of incoming) {
    const check = validateSourceObservation(obs);
    if (!check.ok) {
      quarantined.push({
        observation: obs,
        reason: `MALFORMED_OBSERVATION:${check.errors.join(",")}`,
      });
      continue;
    }
    if (byIdem.has(obs.idempotency_key)) {
      duplicates_skipped.push(obs);
      continue;
    }
    const revKey = `${obs.source.trim().toLowerCase()}::${obs.external_id.trim()}::${obs.source_revision.trim()}`;
    const prior = byRevision.get(revKey);
    if (prior && prior.payload_hash !== obs.payload_hash) {
      quarantined.push({
        observation: obs,
        reason: `SILENT_MUTATION_CONFLICT:${revKey}`,
      });
      continue;
    }
    byIdem.set(obs.idempotency_key, obs);
    byRevision.set(revKey, obs);
    admitted.push(obs);
  }

  return { admitted, duplicates_skipped, quarantined };
}

export interface EventStateSnapshot {
  readonly status: "SCHEDULED" | "LIVE" | "POSTPONED" | "FINAL" | "CANCELLED";
  readonly period?: number | null;
  readonly home_score?: number | null;
  readonly away_score?: number | null;
  readonly american_odds?: number | null;
}

const VALID_VERSA_TRANSITIONS: Readonly<Record<EventStateSnapshot["status"], readonly EventStateSnapshot["status"][]>> = {
  SCHEDULED: ["SCHEDULED", "LIVE", "POSTPONED", "CANCELLED"],
  LIVE: ["LIVE", "FINAL", "POSTPONED", "CANCELLED"],
  POSTPONED: ["POSTPONED", "SCHEDULED", "CANCELLED"],
  FINAL: ["FINAL"],
  CANCELLED: ["CANCELLED"],
};

/**
 * VERSA (arXiv:2601.21981) pre-ingestion state-transition & plausibility check.
 */
export function validateVersaStateTransition(
  prev: EventStateSnapshot | null,
  next: EventStateSnapshot,
): { readonly valid: boolean; readonly violations: readonly string[] } {
  const violations: string[] = [];

  if (next.home_score != null && (!Number.isFinite(next.home_score) || next.home_score < 0)) {
    violations.push("NEGATIVE_OR_NONFINITE_HOME_SCORE");
  }
  if (next.away_score != null && (!Number.isFinite(next.away_score) || next.away_score < 0)) {
    violations.push("NEGATIVE_OR_NONFINITE_AWAY_SCORE");
  }
  if (next.period != null && (!Number.isFinite(next.period) || next.period < 0)) {
    violations.push("NEGATIVE_OR_NONFINITE_PERIOD");
  }
  if (
    next.american_odds != null &&
    (!Number.isFinite(next.american_odds) ||
      Math.abs(next.american_odds) < 100 ||
      Math.abs(next.american_odds) > 10000)
  ) {
    violations.push("IMPLAUSIBLE_AMERICAN_ODDS_BAND");
  }

  if (prev !== null) {
    const allowedNext = VALID_VERSA_TRANSITIONS[prev.status] ?? [];
    if (!allowedNext.includes(next.status)) {
      violations.push(`INVALID_STATUS_TRANSITION:${prev.status}->${next.status}`);
    }
    if (prev.period != null && next.period != null && next.period < prev.period) {
      violations.push(`REGRESSIVE_PERIOD:${prev.period}->${next.period}`);
    }
    if (prev.home_score != null && next.home_score != null && next.home_score < prev.home_score) {
      violations.push(`REGRESSIVE_HOME_SCORE:${prev.home_score}->${next.home_score}`);
    }
    if (prev.away_score != null && next.away_score != null && next.away_score < prev.away_score) {
      violations.push(`REGRESSIVE_AWAY_SCORE:${prev.away_score}->${next.away_score}`);
    }
  }

  return { valid: violations.length === 0, violations };
}

function valuesConflict(a: unknown, b: unknown, numericTolerance: number): boolean {
  if (a === b) return false;
  if (typeof a === "number" && typeof b === "number") {
    return Math.abs(a - b) > numericTolerance;
  }
  return true;
}

/**
 * Reconcile normalized facts across sources without silently picking a winner on conflict.
 * Malformed or conflicting records are quarantined explicitly.
 */
export function reconcileNormalizedFacts(
  candidates: readonly NormalizedFactContract[],
  opts: { readonly numericTolerance?: number } = {},
): {
  readonly accepted: readonly NormalizedFactContract[];
  readonly quarantined: readonly NormalizedFactContract[];
  readonly conflict_keys: readonly string[];
} {
  const numericTol = opts.numericTolerance ?? 1e-6;
  const wellFormed: NormalizedFactContract[] = [];
  const quarantined: NormalizedFactContract[] = [];

  for (const fact of candidates) {
    const validTimeMs = parseIsoTimestampMs(fact.valid_time);
    const knownAtMs = parseIsoTimestampMs(fact.known_at);
    const malformed =
      !fact.fact_id.trim() ||
      !fact.canonical_event_id.trim() ||
      !fact.canonical_entity_id.trim() ||
      !fact.fact_key.trim() ||
      !fact.unit.trim() ||
      validTimeMs === null ||
      knownAtMs === null ||
      fact.provenance.source_observation_ids.length === 0 ||
      fact.provenance.source_rights === "rights_hold" ||
      !fact.provenance.state_transition_verified ||
      fact.quality_status === "QUARANTINED_MALFORMED" ||
      (typeof fact.value === "number" && !Number.isFinite(fact.value));

    if (malformed) {
      quarantined.push({
        ...fact,
        quality_status: "QUARANTINED_MALFORMED",
        quarantine_reason:
          fact.quarantine_reason ?? "FAILED_NORMALIZATION_OR_PROVENANCE_VALIDATION",
      });
    } else if (fact.quality_status === "QUARANTINED_CONFLICT") {
      quarantined.push(fact);
    } else {
      wellFormed.push(fact);
    }
  }

  const grouped = new Map<string, NormalizedFactContract[]>();
  for (const fact of wellFormed) {
    const key = [
      fact.canonical_event_id,
      fact.canonical_entity_id,
      fact.fact_key,
      fact.valid_time,
    ].join("::");
    const list = grouped.get(key) ?? [];
    list.push(fact);
    grouped.set(key, list);
  }

  const accepted: NormalizedFactContract[] = [];
  const conflictKeys: string[] = [];

  for (const [key, group] of grouped.entries()) {
    const first = group[0];
    if (!first) continue;
    let hasConflict = false;
    for (let i = 1; i < group.length; i += 1) {
      const other = group[i];
      if (!other) continue;
      if (other.unit !== first.unit || valuesConflict(first.value, other.value, numericTol)) {
        hasConflict = true;
        break;
      }
    }

    if (hasConflict) {
      conflictKeys.push(key);
      for (const item of group) {
        quarantined.push({
          ...item,
          quality_status: "QUARANTINED_CONFLICT",
          quarantine_reason: `CROSS_SOURCE_VALUE_OR_UNIT_CONFLICT:${key}`,
        });
      }
    } else {
      for (const item of group) {
        accepted.push(item);
      }
    }
  }

  return { accepted, quarantined, conflict_keys: conflictKeys };
}

export interface FeatureSpecItem {
  readonly feature_name: string;
  readonly required: boolean;
  readonly max_staleness_sec: number;
  readonly unit: string;
}

/**
 * Build a point-in-time reproducible FeatureSnapshot using BOTH valid_time <= as_of_time
 * and known_at <= as_of_time. Post-cutoff knowledge is rejected cleanly as FUTURE_LEAK.
 */
export function buildPointInTimeFeatureSnapshot(input: {
  readonly feature_snapshot_id: string;
  readonly event_id: string;
  readonly as_of_time: string;
  readonly feature_definition_version: string;
  readonly feature_specs: readonly FeatureSpecItem[];
  readonly facts: readonly NormalizedFactContract[];
  readonly content_hash: string;
}): FeatureSnapshotContract {
  const asOfMs = parseIsoTimestampMs(input.as_of_time);
  const reconciled = reconcileNormalizedFacts(input.facts);
  const allRelevantObsIds = new Set<string>();
  const inputs: FeatureInputProvenance[] = [];
  const blockingStates: string[] = [];
  const missingRequired: string[] = [];
  const staleFeatureNames: string[] = [];

  let presentCount = 0;
  let maxAgeSec: number | null = null;
  let futureLeakDetected = false;

  for (const spec of input.feature_specs) {
    const quarantinedForKey = reconciled.quarantined.filter(
      (f) => f.canonical_event_id === input.event_id && f.fact_key === spec.feature_name,
    );
    const validForKey = reconciled.accepted.filter(
      (f) => f.canonical_event_id === input.event_id && f.fact_key === spec.feature_name,
    );

    const eligiblePit: NormalizedFactContract[] = [];
    let leakedFutureCount = 0;

    if (asOfMs !== null) {
      for (const f of validForKey) {
        const vMs = parseIsoTimestampMs(f.valid_time);
        const kMs = parseIsoTimestampMs(f.known_at);
        if (vMs !== null && kMs !== null && vMs <= asOfMs && kMs <= asOfMs) {
          eligiblePit.push(f);
        } else {
          leakedFutureCount += 1;
        }
      }
    }

    if (quarantinedForKey.some((q) => {
      if (asOfMs === null) return true;
      const kMs = parseIsoTimestampMs(q.known_at);
      return kMs !== null && kMs <= asOfMs;
    })) {
      const hasConflict = quarantinedForKey.some((q) => q.quality_status === "QUARANTINED_CONFLICT");
      const state: FeatureInputState = hasConflict ? "CONFLICTING" : "QUARANTINED";
      const reason = `${state}:${spec.feature_name}`;
      if (spec.required) {
        blockingStates.push(reason);
        missingRequired.push(spec.feature_name);
      }
      inputs.push({
        feature_name: spec.feature_name,
        value: null,
        unit: spec.unit,
        state,
        required: spec.required,
        fact_ids: quarantinedForKey.map((q) => q.fact_id),
        valid_time: null,
        known_at: null,
        freshness_age_sec: null,
        max_staleness_sec: spec.max_staleness_sec,
        blocks_forecast: spec.required,
        block_reason: spec.required ? reason : null,
      });
      continue;
    }

    if (eligiblePit.length === 0) {
      if (leakedFutureCount > 0) futureLeakDetected = true;
      const state: FeatureInputState = leakedFutureCount > 0 ? "FUTURE_LEAK" : "MISSING";
      const reason = `${state}:${spec.feature_name}`;
      if (spec.required) {
        blockingStates.push(reason);
        missingRequired.push(spec.feature_name);
      }
      inputs.push({
        feature_name: spec.feature_name,
        value: null,
        unit: spec.unit,
        state,
        required: spec.required,
        fact_ids: [],
        valid_time: null,
        known_at: null,
        freshness_age_sec: null,
        max_staleness_sec: spec.max_staleness_sec,
        blocks_forecast: spec.required,
        block_reason: spec.required ? reason : null,
      });
      continue;
    }

    // Choose latest observation known at or before as_of_time
    eligiblePit.sort((a, b) => {
      const ka = parseIsoTimestampMs(a.known_at) ?? 0;
      const kb = parseIsoTimestampMs(b.known_at) ?? 0;
      return kb - ka;
    });
    const chosen = eligiblePit[0]!;
    const chosenKnownMs = parseIsoTimestampMs(chosen.known_at) ?? 0;
    const ageSec = asOfMs !== null ? Math.max(0, (asOfMs - chosenKnownMs) / 1000) : null;
    if (ageSec !== null) {
      maxAgeSec = maxAgeSec === null ? ageSec : Math.max(maxAgeSec, ageSec);
    }

    const isStale = ageSec === null || ageSec > spec.max_staleness_sec;
    const state: FeatureInputState = isStale ? "STALE" : "OK";
    if (isStale) {
      staleFeatureNames.push(spec.feature_name);
      if (spec.required) {
        blockingStates.push(`STALE:${spec.feature_name}`);
      }
    }
    presentCount += 1;
    for (const obsId of chosen.provenance.source_observation_ids) {
      allRelevantObsIds.add(obsId);
    }

    inputs.push({
      feature_name: spec.feature_name,
      value: chosen.value,
      unit: chosen.unit,
      state,
      required: spec.required,
      fact_ids: [chosen.fact_id],
      valid_time: chosen.valid_time,
      known_at: chosen.known_at,
      freshness_age_sec: ageSec,
      max_staleness_sec: spec.max_staleness_sec,
      blocks_forecast: spec.required && isStale,
      block_reason: spec.required && isStale ? `STALE:${spec.feature_name}` : null,
    });
  }

  const totalFeatures = input.feature_specs.length;
  const missingCount = totalFeatures - presentCount;
  const missingnessRate = totalFeatures > 0 ? missingCount / totalFeatures : 0;
  const bitemporalPitVerified = asOfMs !== null && !futureLeakDetected;
  if (!bitemporalPitVerified && asOfMs === null) {
    blockingStates.push("INVALID_AS_OF_TIME");
  }

  const forecastBlocked =
    blockingStates.length > 0 || !bitemporalPitVerified || !isValidSha256Hex(input.content_hash);

  return {
    schema_version: FORECAST_ARTIFACT_SCHEMA_VERSION,
    feature_snapshot_id: input.feature_snapshot_id,
    event_id: input.event_id,
    as_of_time: input.as_of_time,
    feature_definition_version: input.feature_definition_version,
    inputs,
    missingness: {
      total_features: totalFeatures,
      present_count: presentCount,
      missing_count: missingCount,
      missing_required_features: missingRequired,
      missingness_rate: missingnessRate,
    },
    freshness: {
      max_age_sec: maxAgeSec,
      stale_feature_names: staleFeatureNames,
      all_required_fresh: !inputs.some((i) => i.required && i.state === "STALE"),
    },
    reproducibility: {
      bitemporal_pit_verified: bitemporalPitVerified,
      frozen_replay_eligible: !forecastBlocked && bitemporalPitVerified,
      parent_observation_ids: [...allRelevantObsIds].sort(),
      content_hash: input.content_hash,
    },
    blocking_states: blockingStates,
    forecast_blocked: forecastBlocked,
  };
}

/**
 * Validates ForecastRun integrity AND enforces the hash-is-not-truth boundary:
 * a valid SHA-256 hash never overrides missing provenance, bitemporal violations,
 * unresolved source conflicts, or incomplete inputs.
 */
export function validateForecastRunContract(
  run: ForecastRunContract,
  featureSnapshot?: FeatureSnapshotContract,
): {
  readonly ok: boolean;
  readonly hash_integrity_ok: boolean;
  readonly trustworthy: boolean;
  readonly errors: readonly string[];
} {
  const errors: string[] = [];
  if (run.schema_version !== FORECAST_ARTIFACT_SCHEMA_VERSION) {
    errors.push("INVALID_SCHEMA_VERSION");
  }
  if (!run.forecast_run_id.trim()) errors.push("MISSING_FORECAST_RUN_ID");
  if (!run.event_id.trim()) errors.push("MISSING_EVENT_ID");
  if (parseIsoTimestampMs(run.as_of_time) === null) errors.push("INVALID_AS_OF_TIME");

  const v = run.versions;
  if (
    !v.model_version.trim() ||
    !v.code_commit.trim() ||
    !v.config_version.trim() ||
    !v.feature_definition_version.trim() ||
    !v.prompt_or_policy_version.trim() ||
    !v.runtime_env_version.trim()
  ) {
    errors.push("INCOMPLETE_VERSION_BUNDLE");
  }

  const hashIntegrityOk = isValidSha256Hex(run.content_hash) && run.trust_posture.hash_integrity_ok;
  if (!isValidSha256Hex(run.content_hash)) errors.push("INVALID_CONTENT_HASH");

  const probs = run.probability_distribution.probabilities;
  if (probs.length !== run.probability_distribution.outcomes.length || probs.length < 2) {
    errors.push("INVALID_OUTCOME_PROBABILITY_ALIGNMENT");
  } else {
    const sum = probs.reduce((a, b) => a + b, 0);
    if (probs.some((p) => !Number.isFinite(p) || p < 0 || p > 1) || Math.abs(sum - 1) > 1e-6) {
      errors.push("PROBABILITY_DISTRIBUTION_NOT_ON_SIMPLEX");
    }
  }

  if (
    run.uncertainty.p_low_90 < 0 ||
    run.uncertainty.p_high_90 > 1 ||
    run.uncertainty.p_low_90 > run.uncertainty.p_high_90
  ) {
    errors.push("INVALID_CREDIBLE_INTERVAL_BOUNDS");
  }

  if (run.production_weight < 0 || run.production_weight > 1) {
    errors.push("INVALID_PRODUCTION_WEIGHT");
  }

  if (featureSnapshot) {
    if (featureSnapshot.feature_snapshot_id !== run.feature_snapshot_id) {
      errors.push("FEATURE_SNAPSHOT_ID_MISMATCH");
    }
    if (featureSnapshot.forecast_blocked) {
      errors.push("FEATURE_SNAPSHOT_BLOCKED");
    }
  }

  if (run.trust_posture.hash_is_not_truth_guard !== true) {
    errors.push("HASH_IS_NOT_TRUTH_GUARD_DISABLED");
  }
  if (!run.trust_posture.provenance_valid) errors.push("PROVENANCE_NOT_VALIDATED");
  if (!run.trust_posture.bitemporal_pit_ok) errors.push("BITEMPORAL_PIT_NOT_VERIFIED");
  if (!run.trust_posture.reconciliation_ok) errors.push("RECONCILIATION_NOT_VERIFIED");
  if (!run.trust_posture.completeness_ok) errors.push("COMPLETENESS_NOT_VERIFIED");

  const trustworthy =
    hashIntegrityOk &&
    run.trust_posture.provenance_valid &&
    run.trust_posture.bitemporal_pit_ok &&
    run.trust_posture.reconciliation_ok &&
    run.trust_posture.completeness_ok &&
    errors.length === 0;

  return {
    ok: errors.length === 0,
    hash_integrity_ok: hashIntegrityOk,
    trustworthy,
    errors,
  };
}

export function validateOfflineReplayAndSettlement(input: {
  readonly forecast_run: ForecastRunContract;
  readonly feature_snapshot: FeatureSnapshotContract;
  readonly settlement: SettlementContract;
  readonly rebuilt_from_live_mutated_feed: boolean;
  readonly expected_market_snapshot_id?: string;
}): { readonly ok: boolean; readonly errors: readonly string[] } {
  const errors: string[] = [];

  if (input.rebuilt_from_live_mutated_feed) {
    errors.push("HISTORICAL_REPLAY_REBUILT_FROM_MUTATED_LIVE_FEED");
  }
  if (!input.feature_snapshot.reproducibility.frozen_replay_eligible) {
    errors.push("FEATURE_SNAPSHOT_NOT_FROZEN_REPLAY_ELIGIBLE");
  }
  if (input.feature_snapshot.feature_snapshot_id !== input.forecast_run.feature_snapshot_id) {
    errors.push("REPLAY_FEATURE_SNAPSHOT_ID_MISMATCH");
  }
  if (
    input.feature_snapshot.feature_definition_version !==
    input.forecast_run.versions.feature_definition_version
  ) {
    errors.push("FEATURE_DEFINITION_SKEW");
  }
  if (!input.forecast_run.market_snapshot_id.trim()) {
    errors.push("MISSING_MARKET_SNAPSHOT_ID");
  }
  if (
    input.expected_market_snapshot_id !== undefined &&
    input.expected_market_snapshot_id !== input.forecast_run.market_snapshot_id
  ) {
    errors.push("MARKET_SNAPSHOT_ID_MISMATCH");
  }

  const runAsOfMs = parseIsoTimestampMs(input.forecast_run.as_of_time);
  const settledMs = parseIsoTimestampMs(input.settlement.official_result.settled_at);
  if (runAsOfMs === null) errors.push("INVALID_FORECAST_AS_OF_TIME");
  if (settledMs === null) errors.push("INVALID_SETTLED_AT");
  if (runAsOfMs !== null && settledMs !== null && settledMs <= runAsOfMs) {
    errors.push("SETTLED_AT_NOT_STRICTLY_AFTER_FORECAST_AS_OF");
  }

  if (runAsOfMs !== null) {
    for (const feat of input.feature_snapshot.inputs) {
      if (feat.known_at != null) {
        const knownMs = parseIsoTimestampMs(feat.known_at);
        if (knownMs === null || knownMs > runAsOfMs) {
          errors.push(`REPLAY_KNOWN_AT_LEAK:${feat.feature_name}`);
        }
      }
    }
  }

  if (input.settlement.forecast_run_id !== input.forecast_run.forecast_run_id) {
    errors.push("SETTLEMENT_FORECAST_RUN_MISMATCH");
  }
  if (input.settlement.event_id !== input.forecast_run.event_id) {
    errors.push("SETTLEMENT_EVENT_ID_MISMATCH");
  }

  let prevCorrMs = -Infinity;
  for (const corr of input.settlement.correction_history) {
    const cMs = parseIsoTimestampMs(corr.corrected_at);
    if (cMs === null || cMs < prevCorrMs) {
      errors.push(`NON_MONOTONIC_CORRECTION_HISTORY:${corr.correction_id}`);
      break;
    }
    prevCorrMs = cMs;
  }

  return { ok: errors.length === 0, errors };
}

export function evaluateOperationalObservability(
  metrics: Omit<OperationalObservabilityContract, "schema_version" | "alerts" | "healthy">,
  thresholds: Partial<{
    readonly max_feed_freshness_sec: number;
    readonly max_missingness_rate: number;
    readonly max_schema_drift_count: number;
    readonly max_reconciliation_failure_count: number;
    readonly max_job_lag_sec: number;
    readonly min_forecast_coverage_rate: number;
  }> = {},
): OperationalObservabilityContract {
  const maxFreshSec = thresholds.max_feed_freshness_sec ?? 900;
  const maxMissingRate = thresholds.max_missingness_rate ?? 0.05;
  const maxDrift = thresholds.max_schema_drift_count ?? 0;
  const maxReconcileFail = thresholds.max_reconciliation_failure_count ?? 0;
  const maxLagSec = thresholds.max_job_lag_sec ?? 300;
  const minCoverage = thresholds.min_forecast_coverage_rate ?? 0.95;

  const alerts: string[] = [];
  if (metrics.feed_freshness_sec > maxFreshSec) alerts.push("FEED_FRESHNESS_SLA_BREACH");
  if (metrics.feature_missingness_rate > maxMissingRate) alerts.push("FEATURE_MISSINGNESS_BREACH");
  if (metrics.schema_drift_count > maxDrift) alerts.push("SCHEMA_DRIFT_DETECTED");
  if (metrics.reconciliation_failure_count > maxReconcileFail) {
    alerts.push("RECONCILIATION_FAILURES_DETECTED");
  }
  if (metrics.job_lag_sec > maxLagSec) alerts.push("JOB_LAG_SLA_BREACH");
  if (metrics.forecast_coverage_rate < minCoverage) alerts.push("FORECAST_COVERAGE_BELOW_FLOOR");

  return {
    schema_version: FORECAST_ARTIFACT_SCHEMA_VERSION,
    ...metrics,
    alerts,
    healthy: alerts.length === 0,
  };
}

/**
 * Keeps research candidates strictly at 0.0 production weight until time-split
 * replay on frozen snapshots, baseline comparison, 3-leg promotion gate,
 * cross-stage contract parity, and owner approval all pass.
 */
export function evaluatePromotionGateContract(input: {
  readonly promotion_id: string;
  readonly candidate_id: string;
  readonly champion_id: string;
  readonly market_family: string;
  readonly requested_production_weight: number;
  readonly unit_tests_passed: boolean;
  readonly time_split_replay_passed: boolean;
  readonly frozen_snapshot_replay_only: boolean;
  readonly baseline_comparison_passed: boolean;
  readonly leg1_paired_brier_pass: boolean;
  readonly leg2_clv_non_inferiority_pass: boolean;
  readonly leg3_procedural_integrity_pass: boolean;
  readonly cross_stage_contract_parity_passed: boolean;
  readonly owner_approved_promotion: boolean;
}): PromotionGateContract {
  const blocking: string[] = [];

  if (!input.frozen_snapshot_replay_only) blocking.push("REQUIRES_FROZEN_SNAPSHOT_REPLAY");
  if (!input.time_split_replay_passed) blocking.push("TIME_SPLIT_REPLAY_NOT_PASSED");
  if (!input.baseline_comparison_passed) blocking.push("BASELINE_COMPARISON_NOT_PASSED");
  if (!input.leg1_paired_brier_pass) blocking.push("LEG1_PAIRED_BRIER_NOT_PASSED");
  if (!input.leg2_clv_non_inferiority_pass) blocking.push("LEG2_CLV_NON_INFERIORITY_NOT_PASSED");
  if (!input.leg3_procedural_integrity_pass) blocking.push("LEG3_PROCEDURAL_INTEGRITY_NOT_PASSED");
  if (!input.cross_stage_contract_parity_passed) blocking.push("CROSS_STAGE_PARITY_NOT_PASSED");

  if (input.unit_tests_passed && blocking.length > 0) {
    blocking.push("UNIT_TESTS_DO_NOT_IMPLY_PREDICTIVE_VALIDITY");
  }

  const eligible = blocking.length === 0;
  if (eligible && !input.owner_approved_promotion) {
    blocking.push("AWAITING_EXPLICIT_OWNER_APPROVAL");
  }

  const approvedAndEligible = eligible && input.owner_approved_promotion;
  const productionWeight = approvedAndEligible
    ? Math.max(0, Math.min(1, input.requested_production_weight))
    : 0;

  const promotionVerdict: PromotionGateContract["promotion_verdict"] = approvedAndEligible
    ? "APPROVED_FOR_OWNER_FLIP"
    : eligible
      ? "ELIGIBLE_PENDING_OWNER_APPROVAL"
      : "NOT_ELIGIBLE";

  return {
    schema_version: FORECAST_ARTIFACT_SCHEMA_VERSION,
    promotion_id: input.promotion_id,
    candidate_id: input.candidate_id,
    champion_id: input.champion_id,
    market_family: input.market_family,
    production_weight: productionWeight,
    unit_tests_passed: input.unit_tests_passed,
    unit_tests_passed_alone_insufficient: true,
    time_split_replay_passed: input.time_split_replay_passed,
    frozen_snapshot_replay_only: input.frozen_snapshot_replay_only,
    baseline_comparison_passed: input.baseline_comparison_passed,
    leg1_paired_brier_pass: input.leg1_paired_brier_pass,
    leg2_clv_non_inferiority_pass: input.leg2_clv_non_inferiority_pass,
    leg3_procedural_integrity_pass: input.leg3_procedural_integrity_pass,
    cross_stage_contract_parity_passed: input.cross_stage_contract_parity_passed,
    owner_approved_promotion: input.owner_approved_promotion,
    eligible,
    promotion_verdict: promotionVerdict,
    blocking_reasons: blocking,
  };
}

export const FORECAST_ARTIFACT_REPO_CROSSWALK: readonly RepoSurfaceCrosswalkEntry[] = [
  {
    concept: "source_observation",
    contract_name: "SourceObservationContract",
    canonical_ops_surface: "docs/ops/CANONICAL.md (storage-source-payloads, free-first-data)",
    existing_prisma_or_code_refs: [
      "packages/db/prisma/schema.prisma (SourceSnapshot, OddsLineSnapshot, SettlementObservation)",
      "packages/ingestion-pipeline/src/source-snapshot.ts",
    ],
    paper_anchors: ["arXiv:2609.08184 (UnespDataLens-RM)", "arXiv:2610.39981 (TRACEs)"],
    incremental_hardening_rule:
      "Add source_revision + idempotency_key uniqueness and keep separate event_time, observed_at, ingested_at instead of mutating or overwriting existing revisions.",
  },
  {
    concept: "normalized_fact",
    contract_name: "NormalizedFactContract",
    canonical_ops_surface: "docs/ops/CANONICAL.md (src-clearance, src-free-first)",
    existing_prisma_or_code_refs: [
      "packages/db/prisma/schema.prisma (Entity, GameSignal)",
      "intelligence/sheaf_integrity",
    ],
    paper_anchors: ["arXiv:2601.21981 (VERSA)", "arXiv:2609.08184 (UnespDataLens-RM M5)"],
    incremental_hardening_rule:
      "Validate VERSA state transitions prior to acceptance and route malformed or cross-provider conflicting facts into explicit QUARANTINED_* states instead of silent tie-breaking.",
  },
  {
    concept: "feature_snapshot",
    contract_name: "FeatureSnapshotContract",
    canonical_ops_surface: "docs/ops/CALIBRATION_PIPELINE.md (timeHoldoutSplit)",
    existing_prisma_or_code_refs: [
      "packages/feature-store/src/pit-validate.ts",
      "packages/db/prisma/schema.prisma (PickSignalSnapshot)",
      "schemas/v1/context_packet.schema.json",
    ],
    paper_anchors: ["arXiv:2609.08184 (UnespDataLens-RM)", "arXiv:2610.39981 (TRACEs)"],
    incremental_hardening_rule:
      "Filter strictly by BOTH valid_time <= as_of_time AND known_at <= as_of_time and serialize explicit MISSING/STALE/CONFLICTING/FUTURE_LEAK blocking flags.",
  },
  {
    concept: "forecast_run",
    contract_name: "ForecastRunContract",
    canonical_ops_surface: "docs/ops/CANONICAL.md (Integrity, proof-receipt, SealedSlatePacket)",
    existing_prisma_or_code_refs: [
      "packages/db/prisma/schema.prisma (Pick, PickProofReceipt, GateDecision, SealedSlatePacket)",
      "packages/prediction-engine/src/pick-proof-receipt.ts",
      "schemas/v1/reasoning_trace.schema.json",
    ],
    paper_anchors: ["arXiv:2610.39981 (TRACEs)", "arXiv:2610.23506 (MLOps-Bench)"],
    incremental_hardening_rule:
      "Embed atomic config/commit tuple c=(k,d,f,theta,p,e), uncertainty quantiles, and hash_is_not_truth_guard separating hash verification from provenance and bitemporal PIT validity.",
  },
  {
    concept: "settlement",
    contract_name: "SettlementContract",
    canonical_ops_surface: "docs/ops/CALIBRATION_PIPELINE.md (CLV, Brier, CIR, learning eligibility)",
    existing_prisma_or_code_refs: [
      "packages/db/prisma/schema.prisma (SettlementRun, SettlementObservation, SettlementAnomaly, SettlementDecisionEvent, LossAutopsy)",
      "packages/ingestion-pipeline/src/settlement-evidence.ts",
      "packages/ingestion-pipeline/src/settlement-snapshots.ts",
    ],
    paper_anchors: ["arXiv:2609.08184 (UnespDataLens-RM)", "arXiv:2610.39981 (TRACEs)"],
    incremental_hardening_rule:
      "Keep correction_history strictly append-only and refuse offline replay from live mutated feeds.",
  },
  {
    concept: "promotion_and_observability",
    contract_name: "PromotionGateContract & OperationalObservabilityContract",
    canonical_ops_surface:
      "docs/frontier/MODEL_PROMOTION_GATE_CONTRACT.md & docs/ops/CALIBRATION_PIPELINE.md",
    existing_prisma_or_code_refs: [
      "packages/prediction-engine/src/promotion/evaluate.ts",
      "packages/db/prisma/schema.prisma (CalibrationProposal, ModelJournalEntry)",
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
    ],
    paper_anchors: ["arXiv:2610.23506 (MLOps-Bench)", "arXiv:2610.39981 (TRACEs)"],
    incremental_hardening_rule:
      "Track feed/job/reconciliation/coverage telemetry continuously and hold candidate production_weight=0.0 until time-split frozen replay, 3-leg metrics, cross-stage parity, and owner approval pass.",
  },
] as const;
