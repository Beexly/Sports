import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  FORECAST_ARTIFACT_REPO_CROSSWALK,
  FORECAST_ARTIFACT_SCHEMA_VERSION,
  buildPointInTimeFeatureSnapshot,
  buildSourceObservationIdempotencyKey,
  canonicalizeForDigest,
  evaluateOperationalObservability,
  evaluatePromotionGateContract,
  ingestSourceObservationsIdempotent,
  parseIsoTimestampMs,
  reconcileNormalizedFacts,
  validateForecastRunContract,
  validateOfflineReplayAndSettlement,
  validateSourceObservation,
  validateVersaStateTransition,
  type ForecastRunContract,
  type NormalizedFactContract,
  type SettlementContract,
  type SourceObservationContract,
} from "../forecast-artifact-contracts.js";

const VALID_SHA = "a".repeat(64);
const VALID_OBS_SHA = "b".repeat(64);

function makeSampleObs(): SourceObservationContract {
  const hash = VALID_OBS_SHA;
  return {
    schema_version: FORECAST_ARTIFACT_SCHEMA_VERSION,
    observation_id: "obs_espn_1",
    source: "espn",
    external_id: "nfl_2026_w14_buf_kc",
    event_time: "2026-12-08T18:00:00Z",
    observed_at: "2026-12-08T17:00:00Z",
    ingested_at: "2026-12-08T17:00:05Z",
    payload_hash: hash,
    source_revision: "rev_001",
    idempotency_key: buildSourceObservationIdempotencyKey({
      source: "espn",
      external_id: "nfl_2026_w14_buf_kc",
      source_revision: "rev_001",
      payload_hash: hash,
    }),
    source_rights: "free_legal",
    storage_mode: "hash-only",
    payload_bytes: 512,
  };
}

function makeFact(overrides: Partial<NormalizedFactContract> = {}): NormalizedFactContract {
  return {
    schema_version: FORECAST_ARTIFACT_SCHEMA_VERSION,
    fact_id: "fact_1",
    canonical_event_id: "nfl_2026_w14_buf_kc",
    canonical_entity_id: "player_allen_17",
    fact_key: "qb_status",
    valid_time: "2026-12-08T17:00:00Z",
    known_at: "2026-12-08T17:05:00Z",
    value: "ACTIVE",
    unit: "designation",
    provenance: {
      source_observation_ids: ["obs_espn_1"],
      source: "espn",
      source_tier: 1,
      source_rights: "free_legal",
      parser_version: "1.0.0",
      state_transition_verified: true,
    },
    quality_status: "VALID",
    quarantine_reason: null,
    ...overrides,
  };
}

describe("forecast-artifact-contracts", () => {
  it("validates source_observation idempotency, timestamps, and hashes", () => {
    const obs = makeSampleObs();
    expect(validateSourceObservation(obs)).toEqual({ ok: true, errors: [] });

    const bad = {
      ...obs,
      event_time: "2026-12-08",
      observed_at: "2026-12-08T19:00:00Z",
      payload_hash: "short",
      idempotency_key: "tampered",
    };
    const res = validateSourceObservation(bad);
    expect(res.ok).toBe(false);
    expect(res.errors).toContain("INVALID_EVENT_TIME");
    expect(res.errors).toContain("OBSERVED_AFTER_INGESTED_SKEW");
    expect(res.errors).toContain("INVALID_PAYLOAD_HASH");
    expect(res.errors).toContain("IDEMPOTENCY_KEY_MISMATCH");
    expect(parseIsoTimestampMs("2026-12-08")).toBeNull();
  });

  it("enforces VERSA state-transition rules and quarantines conflicting/malformed facts", () => {
    const okTrans = validateVersaStateTransition(
      { status: "LIVE", period: 2, home_score: 14, away_score: 10, american_odds: -110 },
      { status: "LIVE", period: 3, home_score: 21, away_score: 10, american_odds: -145 },
    );
    expect(okTrans).toEqual({ valid: true, violations: [] });

    const badTrans = validateVersaStateTransition(
      { status: "FINAL", period: 4, home_score: 24, away_score: 17, american_odds: -115 },
      { status: "LIVE", period: 3, home_score: 20, away_score: 17, american_odds: -45 },
    );
    expect(badTrans.valid).toBe(false);
    expect(badTrans.violations.some((v) => v.includes("INVALID_STATUS_TRANSITION:FINAL->LIVE"))).toBe(true);
    expect(badTrans.violations.some((v) => v.includes("REGRESSIVE_PERIOD:4->3"))).toBe(true);
    expect(badTrans.violations.some((v) => v.includes("REGRESSIVE_HOME_SCORE:24->20"))).toBe(true);
    expect(badTrans.violations).toContain("IMPLAUSIBLE_AMERICAN_ODDS_BAND");

    const f1 = makeFact({ fact_id: "f1", fact_key: "home_spread", value: -3.5, unit: "points" });
    const f2 = makeFact({
      fact_id: "f2",
      fact_key: "home_spread",
      value: -5.5,
      unit: "points",
      provenance: { ...makeFact().provenance, source: "pinnacle" },
    });
    const f3 = makeFact({
      fact_id: "f3_blocked",
      fact_key: "injury",
      provenance: { ...makeFact().provenance, source_rights: "rights_hold" },
    });
    const rec = reconcileNormalizedFacts([f1, f2, f3]);
    expect(rec.accepted).toHaveLength(0);
    expect(rec.conflict_keys).toHaveLength(1);
    expect(rec.quarantined).toHaveLength(3);
    expect(rec.quarantined.filter((q) => q.quality_status === "QUARANTINED_CONFLICT")).toHaveLength(2);
    expect(rec.quarantined.filter((q) => q.quality_status === "QUARANTINED_MALFORMED")).toHaveLength(1);
  });

  it("blocks bitemporal known_at future leaks even when valid_time <= as_of_time", () => {
    const leakedInjury = makeFact({
      fact_id: "f_inj_leak",
      fact_key: "rb1_inactive",
      valid_time: "2026-12-08T17:10:00Z",
      known_at: "2026-12-08T17:45:00Z",
      value: true,
      unit: "flag",
    });
    const staleLine = makeFact({
      fact_id: "f_stale",
      fact_key: "home_spread",
      valid_time: "2026-12-08T10:00:00Z",
      known_at: "2026-12-08T10:01:00Z",
      value: -3.0,
      unit: "points",
    });

    const snapshot = buildPointInTimeFeatureSnapshot({
      feature_snapshot_id: "fs_pit_1",
      event_id: "nfl_2026_w14_buf_kc",
      as_of_time: "2026-12-08T17:30:00Z",
      feature_definition_version: "fdef_v1",
      feature_specs: [
        { feature_name: "rb1_inactive", required: true, max_staleness_sec: 3600, unit: "flag" },
        { feature_name: "home_spread", required: true, max_staleness_sec: 3600, unit: "points" },
        { feature_name: "wind_mph", required: true, max_staleness_sec: 3600, unit: "mph" },
      ],
      facts: [leakedInjury, staleLine],
      content_hash: VALID_SHA,
    });

    expect(snapshot.forecast_blocked).toBe(true);
    expect(snapshot.reproducibility.bitemporal_pit_verified).toBe(false);
    expect(snapshot.reproducibility.frozen_replay_eligible).toBe(false);
    expect(snapshot.inputs.find((i) => i.feature_name === "rb1_inactive")?.state).toBe("FUTURE_LEAK");
    expect(snapshot.inputs.find((i) => i.feature_name === "home_spread")?.state).toBe("STALE");
    expect(snapshot.inputs.find((i) => i.feature_name === "wind_mph")?.state).toBe("MISSING");
  });

  it("enforces hash_is_not_truth_guard and blocks offline replay from mutated live feeds", () => {
    const cleanSnapshot = buildPointInTimeFeatureSnapshot({
      feature_snapshot_id: "fs_clean",
      event_id: "nfl_2026_w14_buf_kc",
      as_of_time: "2026-12-08T17:30:00Z",
      feature_definition_version: "fdef_v1",
      feature_specs: [{ feature_name: "qb_status", required: true, max_staleness_sec: 3600, unit: "designation" }],
      facts: [makeFact()],
      content_hash: VALID_SHA,
    });
    expect(cleanSnapshot.forecast_blocked).toBe(false);

    const runWithValidHashBadProv: ForecastRunContract = {
      schema_version: FORECAST_ARTIFACT_SCHEMA_VERSION,
      forecast_run_id: "fr_1",
      event_id: "nfl_2026_w14_buf_kc",
      as_of_time: "2026-12-08T17:30:00Z",
      versions: {
        model_version: "sniper5_v1",
        code_commit: "88f3ee679",
        config_version: "cfg_v1",
        feature_definition_version: "fdef_v1",
        prompt_or_policy_version: "pol_v1",
        runtime_env_version: "node22",
      },
      feature_snapshot_id: "fs_clean",
      market_snapshot_id: "mkt_pinnacle_1",
      probability_distribution: {
        market_family: "NFL_SPREAD",
        outcomes: ["HOME", "AWAY"],
        probabilities: [0.56, 0.44],
        devig_method_tag: "proportional_devig_v1",
      },
      uncertainty: {
        p_low_90: 0.52,
        p_high_90: 0.6,
        interval_method: "cqr_v1",
        allowed_mass_z: 1.0,
        leakage_mass_l: 0.0,
      },
      gate_results: [{ gate_name: "stage5", status: "PASS", reason_code: "OK", reason: "all clear" }],
      trust_posture: {
        hash_integrity_ok: true,
        provenance_valid: false,
        bitemporal_pit_ok: true,
        reconciliation_ok: true,
        completeness_ok: true,
        hash_is_not_truth_guard: true,
      },
      production_weight: 0,
      replay_mode: "OFFLINE_FROZEN_REPLAY",
      content_hash: VALID_SHA,
    };

    const trustCheck = validateForecastRunContract(runWithValidHashBadProv, cleanSnapshot);
    expect(trustCheck.hash_integrity_ok).toBe(true);
    expect(trustCheck.trustworthy).toBe(false);
    expect(trustCheck.errors).toContain("PROVENANCE_NOT_VALIDATED");

    const settlement: SettlementContract = {
      schema_version: FORECAST_ARTIFACT_SCHEMA_VERSION,
      settlement_id: "set_1",
      forecast_run_id: "fr_1",
      event_id: "nfl_2026_w14_buf_kc",
      official_result: {
        outcome_label: "HOME",
        outcome_index: 0,
        home_score: 27,
        away_score: 20,
        status: "FINAL",
        settled_at: "2026-12-08T21:15:00Z",
      },
      settlement_source: {
        provider: "espn",
        source_observation_id: "obs_espn_final_1",
        corroborating_run_ids: ["sr_1"],
        anomaly_state: "NONE",
      },
      correction_history: [
        {
          correction_id: "corr_1",
          corrected_at: "2026-12-08T21:20:00Z",
          actor_type: "SYSTEM",
          prior_result: "PENDING",
          next_result: "HOME",
          reason: "official_boxscore_posted",
          source_observation_id: "obs_espn_final_1",
        },
      ],
      scoring_metrics: {
        brier: 0.1936,
        log_loss: 0.5798,
        clv_fair: 0.018,
        clv_verdict: "BEAT_CLOSE",
        bss_vs_market: 0.04,
        eligible_for_learning: true,
        is_bootstrap: false,
      },
    };

    const badReplay = validateOfflineReplayAndSettlement({
      forecast_run: runWithValidHashBadProv,
      feature_snapshot: cleanSnapshot,
      settlement,
      rebuilt_from_live_mutated_feed: true,
    });
    expect(badReplay.ok).toBe(false);
    expect(badReplay.errors).toContain("HISTORICAL_REPLAY_REBUILT_FROM_MUTATED_LIVE_FEED");

    const goodReplay = validateOfflineReplayAndSettlement({
      forecast_run: runWithValidHashBadProv,
      feature_snapshot: cleanSnapshot,
      settlement,
      rebuilt_from_live_mutated_feed: false,
    });
    expect(goodReplay).toEqual({ ok: true, errors: [] });

    const skewedReplay = validateOfflineReplayAndSettlement({
      forecast_run: runWithValidHashBadProv,
      feature_snapshot: { ...cleanSnapshot, feature_definition_version: "fdef_v99_skewed" },
      settlement,
      rebuilt_from_live_mutated_feed: false,
      expected_market_snapshot_id: "mkt_other",
    });
    expect(skewedReplay.ok).toBe(false);
    expect(skewedReplay.errors).toContain("FEATURE_DEFINITION_SKEW");
    expect(skewedReplay.errors).toContain("MARKET_SNAPSHOT_ID_MISMATCH");

    expect(canonicalizeForDigest({ z: 1, a: { c: 3, b: 2 } })).toBe('{"a":{"b":2,"c":3},"z":1}');
    const obsExisting = makeSampleObs();
    const obsBadIdem = { ...obsExisting, observation_id: "obs_espn_bad_idem", payload_hash: VALID_SHA };
    const obsMutatedHash = {
      ...obsExisting,
      observation_id: "obs_espn_mut",
      payload_hash: VALID_SHA,
      idempotency_key: buildSourceObservationIdempotencyKey({
        source: obsExisting.source,
        external_id: obsExisting.external_id,
        source_revision: obsExisting.source_revision,
        payload_hash: VALID_SHA,
      }),
    };
    const batch = ingestSourceObservationsIdempotent([obsExisting], [obsExisting, obsBadIdem, obsMutatedHash]);
    expect(batch.duplicates_skipped).toHaveLength(1);
    expect(batch.quarantined).toHaveLength(2);
    expect(batch.quarantined[0]?.reason).toContain("MALFORMED_OBSERVATION");
    expect(batch.quarantined[1]?.reason).toContain("SILENT_MUTATION_CONFLICT");
  });

  it("tracks operational observability SLA alerts and holds zero weight until full promotion + owner approval", () => {
    const obsBad = evaluateOperationalObservability({
      snapshot_id: "obs_mon_1",
      observed_at: "2026-12-08T17:35:00Z",
      scope: "nfl_pregame",
      feed_freshness_sec: 1500,
      feature_missingness_rate: 0.12,
      schema_drift_count: 1,
      reconciliation_failure_count: 2,
      job_lag_sec: 600,
      forecast_coverage_rate: 0.88,
      quarantined_record_count: 3,
    });
    expect(obsBad.healthy).toBe(false);
    expect(obsBad.alerts).toHaveLength(6);

    const promoUnitOnly = evaluatePromotionGateContract({
      promotion_id: "prm_1",
      candidate_id: "cand_v2",
      champion_id: "champ_v1",
      market_family: "NFL_SPREAD",
      requested_production_weight: 0.5,
      unit_tests_passed: true,
      time_split_replay_passed: false,
      frozen_snapshot_replay_only: true,
      baseline_comparison_passed: false,
      leg1_paired_brier_pass: false,
      leg2_clv_non_inferiority_pass: false,
      leg3_procedural_integrity_pass: false,
      cross_stage_contract_parity_passed: true,
      owner_approved_promotion: false,
    });
    expect(promoUnitOnly.production_weight).toBe(0);
    expect(promoUnitOnly.eligible).toBe(false);
    expect(promoUnitOnly.promotion_verdict).toBe("NOT_ELIGIBLE");
    expect(promoUnitOnly.blocking_reasons).toContain("UNIT_TESTS_DO_NOT_IMPLY_PREDICTIVE_VALIDITY");

    const promoPendingOwner = evaluatePromotionGateContract({
      promotion_id: "prm_2",
      candidate_id: "cand_v2",
      champion_id: "champ_v1",
      market_family: "NFL_SPREAD",
      requested_production_weight: 0.5,
      unit_tests_passed: true,
      time_split_replay_passed: true,
      frozen_snapshot_replay_only: true,
      baseline_comparison_passed: true,
      leg1_paired_brier_pass: true,
      leg2_clv_non_inferiority_pass: true,
      leg3_procedural_integrity_pass: true,
      cross_stage_contract_parity_passed: true,
      owner_approved_promotion: false,
    });
    expect(promoPendingOwner.eligible).toBe(true);
    expect(promoPendingOwner.production_weight).toBe(0);
    expect(promoPendingOwner.promotion_verdict).toBe("ELIGIBLE_PENDING_OWNER_APPROVAL");

    const promoApproved = evaluatePromotionGateContract({
      promotion_id: "prm_3",
      candidate_id: "cand_v2",
      champion_id: "champ_v1",
      market_family: "NFL_SPREAD",
      requested_production_weight: 0.5,
      unit_tests_passed: true,
      time_split_replay_passed: true,
      frozen_snapshot_replay_only: true,
      baseline_comparison_passed: true,
      leg1_paired_brier_pass: true,
      leg2_clv_non_inferiority_pass: true,
      leg3_procedural_integrity_pass: true,
      cross_stage_contract_parity_passed: true,
      owner_approved_promotion: true,
    });
    expect(promoApproved.production_weight).toBe(0.5);
    expect(promoApproved.promotion_verdict).toBe("APPROVED_FOR_OWNER_FLIP");
  });

  it("matches schemas/v1/forecast_artifact_contracts.schema.json with pure 7-bit ASCII and complete crosswalk", () => {
    const schemaPath = resolve(__dirname, "../../../../schemas/v1/forecast_artifact_contracts.schema.json");
    const raw = readFileSync(schemaPath, "utf8");
    for (let i = 0; i < raw.length; i += 1) {
      expect(raw.charCodeAt(i)).toBeLessThanOrEqual(127);
    }
    const parsed = JSON.parse(raw) as { $defs: Record<string, unknown> };
    for (const defName of [
      "SourceObservation",
      "NormalizedFact",
      "FeatureSnapshot",
      "ForecastRun",
      "Settlement",
      "OperationalObservabilitySnapshot",
      "PromotionGateRecord",
    ]) {
      expect(parsed.$defs[defName]).toBeDefined();
    }
    expect(FORECAST_ARTIFACT_REPO_CROSSWALK.length).toBeGreaterThanOrEqual(6);
  });
});
