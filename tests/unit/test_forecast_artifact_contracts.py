"""Unit tests for versioned bitemporal forecast artifact contracts & canonical GSE mapping."""

from __future__ import annotations

import json
import re
from pathlib import Path

from intelligence.ops.forecast_artifact_contracts import (
    REPO_ROOT,
    SCHEMA_PATH,
    build_and_verify_forecast_run,
    build_pit_feature_snapshot,
    build_source_observation,
    evaluate_operational_observability,
    evaluate_promotion_gate,
    ingest_source_observations_idempotent,
    reconcile_normalized_facts,
    validate_contract_against_schema,
    validate_source_observation,
    validate_versa_state_transition,
    verify_offline_replay_and_settlement,
)


def _assert_pure_ascii(text: str, label: str) -> None:
    bad = [(i, ch) for i, ch in enumerate(text) if ord(ch) > 127]
    assert not bad, f"{label} contains non-ASCII byte(s): {bad[:5]}"


def test_end_to_end_pipeline_and_schema_validation() -> None:
    obs = build_source_observation(
        observation_id="obs_py_1",
        source="espn",
        external_id="nfl_2026_w14_buf_kc",
        event_time="2026-12-08T18:00:00Z",
        observed_at="2026-12-08T17:00:00Z",
        ingested_at="2026-12-08T17:00:05Z",
        payload={"spread": -3.5, "total": 48.5},
        source_revision="rev_001",
        sport="NFL",
        ingestion_run_id="run_001",
    )
    assert validate_source_observation(obs)["ok"] is True
    assert validate_contract_against_schema("SourceObservation", obs) == {"valid": True, "errors": []}

    fact = {
        "schema_version": "1.0.0",
        "fact_id": "fact_spread_1",
        "canonical_event_id": "nfl_2026_w14_buf_kc",
        "canonical_entity_id": "nfl_team_kc",
        "fact_key": "home_spread",
        "valid_time": "2026-12-08T17:00:00Z",
        "known_at": "2026-12-08T17:05:00Z",
        "value": -3.5,
        "unit": "points",
        "provenance": {
            "source_observation_ids": [obs["observation_id"]],
            "source": "espn",
            "source_tier": 1,
            "source_rights": "free_legal",
            "parser_version": "1.0.0",
            "state_transition_verified": True,
        },
        "quality_status": "VALID",
        "quarantine_reason": None,
    }
    assert validate_contract_against_schema("NormalizedFact", fact) == {"valid": True, "errors": []}

    reconciled = reconcile_normalized_facts([fact])
    assert len(reconciled["accepted"]) == 1
    assert reconciled["quarantined"] == []

    snapshot = build_pit_feature_snapshot(
        feature_snapshot_id="fs_py_1",
        event_id="nfl_2026_w14_buf_kc",
        as_of_time="2026-12-08T17:30:00Z",
        feature_definition_version="fdef_v1",
        feature_specs=[{"feature_name": "home_spread", "required": True, "max_staleness_sec": 3600, "unit": "points"}],
        facts=reconciled["accepted"],
    )
    assert snapshot["forecast_blocked"] is False
    assert validate_contract_against_schema("FeatureSnapshot", snapshot) == {"valid": True, "errors": []}

    run_bundle = build_and_verify_forecast_run(
        forecast_run_id="fr_py_1",
        event_id="nfl_2026_w14_buf_kc",
        as_of_time="2026-12-08T17:30:00Z",
        versions={
            "model_version": "sniper5_v1",
            "code_commit": "88f3ee679",
            "config_version": "cfg_v1",
            "feature_definition_version": "fdef_v1",
            "prompt_or_policy_version": "pol_v1",
            "runtime_env_version": "py312",
        },
        feature_snapshot=snapshot,
        source_observations=[obs],
        market_snapshot_id="mkt_pinnacle_1",
        probability_distribution={
            "market_family": "NFL_SPREAD",
            "outcomes": ["HOME", "AWAY"],
            "probabilities": [0.56, 0.44],
            "devig_method_tag": "proportional_devig_v1",
        },
        uncertainty={
            "p_low_90": 0.52,
            "p_high_90": 0.60,
            "interval_method": "cqr_v1",
            "allowed_mass_z": 1.0,
            "leakage_mass_l": 0.0,
        },
        gate_results=[{"gate_name": "stage5", "status": "PASS", "reason_code": "OK", "reason": "verified"}],
        provenance_valid=True,
        reconciliation_ok=True,
        production_weight=0.0,
        replay_mode="OFFLINE_FROZEN_REPLAY",
    )
    assert run_bundle["traces_dag_verification"]["ok"] is True
    assert run_bundle["traces_dag_verification"]["dag_acyclic"] is True
    assert run_bundle["trust_verification"]["hash_integrity_ok"] is True
    assert run_bundle["trust_verification"]["trustworthy"] is True
    assert validate_contract_against_schema("ForecastRun", run_bundle["forecast_run"]) == {"valid": True, "errors": []}

    settlement = {
        "schema_version": "1.0.0",
        "settlement_id": "set_py_1",
        "forecast_run_id": "fr_py_1",
        "event_id": "nfl_2026_w14_buf_kc",
        "official_result": {
            "outcome_label": "HOME",
            "outcome_index": 0,
            "home_score": 27.0,
            "away_score": 20.0,
            "status": "FINAL",
            "settled_at": "2026-12-08T21:30:00Z",
        },
        "settlement_source": {
            "provider": "espn",
            "source_observation_id": obs["observation_id"],
            "corroborating_run_ids": ["sr_1"],
            "anomaly_state": "NONE",
        },
        "correction_history": [
            {
                "correction_id": "corr_1",
                "corrected_at": "2026-12-08T21:32:00Z",
                "actor_type": "SYSTEM",
                "prior_result": "PENDING",
                "next_result": "HOME",
                "reason": "official_boxscore",
                "source_observation_id": obs["observation_id"],
            }
        ],
        "scoring_metrics": {
            "brier": 0.1936,
            "log_loss": 0.5798,
            "clv_fair": 0.018,
            "clv_verdict": "BEAT_CLOSE",
            "bss_vs_market": 0.04,
            "eligible_for_learning": True,
            "is_bootstrap": False,
        },
    }
    assert validate_contract_against_schema("Settlement", settlement) == {"valid": True, "errors": []}
    assert verify_offline_replay_and_settlement(
        forecast_run=run_bundle["forecast_run"],
        feature_snapshot=snapshot,
        settlement=settlement,
        rebuilt_from_live_mutated_feed=False,
    ) == {"ok": True, "errors": []}

    obs_mon = evaluate_operational_observability(
        snapshot_id="obs_snap_1",
        observed_at="2026-12-08T17:35:00Z",
        scope="nfl_pregame",
        feed_freshness_sec=120.0,
        feature_missingness_rate=0.0,
        schema_drift_count=0,
        reconciliation_failure_count=0,
        job_lag_sec=15.0,
        forecast_coverage_rate=1.0,
        quarantined_record_count=0,
    )
    assert obs_mon["healthy"] is True
    assert validate_contract_against_schema("OperationalObservabilitySnapshot", obs_mon) == {
        "valid": True,
        "errors": [],
    }

    promo = evaluate_promotion_gate(
        promotion_id="prm_ok",
        candidate_id="cand_v2",
        champion_id="champ_v1",
        market_family="NFL_SPREAD",
        requested_production_weight=0.5,
        unit_tests_passed=True,
        time_split_replay_passed=True,
        frozen_snapshot_replay_only=True,
        baseline_comparison_passed=True,
        leg1_paired_brier_pass=True,
        leg2_clv_non_inferiority_pass=True,
        leg3_procedural_integrity_pass=True,
        cross_stage_contract_parity_passed=True,
        owner_approved_promotion=False,
    )
    assert promo["eligible"] is True
    assert promo["production_weight"] == 0.0
    assert promo["promotion_verdict"] == "ELIGIBLE_PENDING_OWNER_APPROVAL"
    assert validate_contract_against_schema("PromotionGateRecord", promo) == {"valid": True, "errors": []}


def test_schema_validator_rejects_unknown_fields_and_bad_hashes() -> None:
    obs = build_source_observation(
        observation_id="obs_neg",
        source="espn",
        external_id="g1",
        event_time="2026-12-08T18:00:00Z",
        observed_at="2026-12-08T17:00:00Z",
        ingested_at="2026-12-08T17:00:05Z",
        payload={"a": 1},
        source_revision="r1",
    )
    bad_hash = {**obs, "payload_hash": "not_sha256"}
    r1 = validate_contract_against_schema("SourceObservation", bad_hash)
    assert r1["valid"] is False
    assert any("pattern" in e for e in r1["errors"])

    extra_prop = {**obs, "unexpected_field": 123}
    r2 = validate_contract_against_schema("SourceObservation", extra_prop)
    assert r2["valid"] is False
    assert any("additionalProperties" in e for e in r2["errors"])


def test_bitemporal_leaks_conflicts_versa_hash_truth_and_promotion_guards() -> None:
    versa_bad = validate_versa_state_transition(
        {"status": "LIVE", "period": 3, "home_score": 21, "away_score": 14, "american_odds": -120},
        {"status": "SCHEDULED", "period": 1, "home_score": 14, "away_score": 14, "american_odds": -50},
    )
    assert versa_bad["valid"] is False
    assert "IMPLAUSIBLE_AMERICAN_ODDS_BAND" in versa_bad["violations"]

    base_fact = {
        "schema_version": "1.0.0",
        "fact_id": "fc1",
        "canonical_event_id": "ev_x",
        "canonical_entity_id": "ent_x",
        "fact_key": "home_spread",
        "valid_time": "2026-12-08T17:00:00Z",
        "known_at": "2026-12-08T17:05:00Z",
        "value": -3.5,
        "unit": "points",
        "provenance": {
            "source_observation_ids": ["obs1"],
            "source": "espn",
            "source_tier": 1,
            "source_rights": "free_legal",
            "parser_version": "1.0.0",
            "state_transition_verified": True,
        },
        "quality_status": "VALID",
        "quarantine_reason": None,
    }
    alt_fact = {**base_fact, "fact_id": "fc2", "value": -6.0}
    rec = reconcile_normalized_facts([base_fact, alt_fact])
    assert rec["accepted"] == []
    assert len(rec["quarantined"]) == 2
    assert len(rec["conflict_keys"]) == 1

    future_known_fact = {**base_fact, "fact_id": "f_leak", "fact_key": "wr1_out", "value": True, "unit": "flag", "known_at": "2026-12-08T17:40:00Z"}
    snap = build_pit_feature_snapshot(
        feature_snapshot_id="fs_neg",
        event_id="ev_x",
        as_of_time="2026-12-08T17:30:00Z",
        feature_definition_version="v1",
        feature_specs=[{"feature_name": "wr1_out", "required": True, "max_staleness_sec": 3600, "unit": "flag"}],
        facts=[future_known_fact],
    )
    assert snap["forecast_blocked"] is True
    assert snap["reproducibility"]["bitemporal_pit_verified"] is False
    assert snap["inputs"][0]["state"] == "FUTURE_LEAK"

    obs_m = build_source_observation(
        observation_id="obs_m",
        source="espn",
        external_id="ev_x",
        event_time="2026-12-08T18:00:00Z",
        observed_at="2026-12-08T17:00:00Z",
        ingested_at="2026-12-08T17:00:05Z",
        payload={"ok": True},
        source_revision="r1",
    )
    run_bad_reconcile = build_and_verify_forecast_run(
        forecast_run_id="fr_neg",
        event_id="ev_x",
        as_of_time="2026-12-08T17:30:00Z",
        versions={
            "model_version": "m1",
            "code_commit": "abc123",
            "config_version": "c1",
            "feature_definition_version": "v1",
            "prompt_or_policy_version": "p1",
            "runtime_env_version": "py312",
        },
        feature_snapshot=snap,
        source_observations=[obs_m],
        market_snapshot_id="mkt_1",
        probability_distribution={
            "market_family": "NFL_SPREAD",
            "outcomes": ["HOME", "AWAY"],
            "probabilities": [0.5, 0.5],
            "devig_method_tag": "proportional_devig_v1",
        },
        uncertainty={"p_low_90": 0.45, "p_high_90": 0.55, "interval_method": "cqr", "allowed_mass_z": 1.0, "leakage_mass_l": 0.0},
        gate_results=[],
        provenance_valid=True,
        reconciliation_ok=False,
    )
    assert run_bad_reconcile["trust_verification"]["hash_integrity_ok"] is True
    assert run_bad_reconcile["trust_verification"]["trustworthy"] is False

    obs_breach = evaluate_operational_observability(
        snapshot_id="obs_b",
        observed_at="2026-12-08T17:35:00Z",
        scope="nfl_pregame",
        feed_freshness_sec=1200.0,
        feature_missingness_rate=0.25,
        schema_drift_count=2,
        reconciliation_failure_count=1,
        job_lag_sec=500.0,
        forecast_coverage_rate=0.70,
        quarantined_record_count=4,
    )
    assert obs_breach["healthy"] is False
    assert len(obs_breach["alerts"]) == 6

    promo_unit = evaluate_promotion_gate(
        promotion_id="p_unit",
        candidate_id="cand_v2",
        champion_id="champ_v1",
        market_family="NFL_SPREAD",
        requested_production_weight=1.0,
        unit_tests_passed=True,
        time_split_replay_passed=False,
        frozen_snapshot_replay_only=False,
        baseline_comparison_passed=False,
        leg1_paired_brier_pass=False,
        leg2_clv_non_inferiority_pass=False,
        leg3_procedural_integrity_pass=False,
        cross_stage_contract_parity_passed=False,
        owner_approved_promotion=True,
    )
    assert promo_unit["production_weight"] == 0.0
    assert promo_unit["eligible"] is False
    assert "UNIT_TESTS_DO_NOT_IMPLY_PREDICTIVE_VALIDITY" in promo_unit["blocking_reasons"]


def test_pure_ascii_and_browser_safe_ts_exports() -> None:
    ts_path = REPO_ROOT / "packages/types/src/forecast-artifact-contracts.ts"
    ts_text = ts_path.read_text(encoding="utf-8")
    _assert_pure_ascii(ts_text, "packages/types/src/forecast-artifact-contracts.ts")
    assert re.search(r"from\s+[\"']node:|Buffer\b", ts_text) is None

    for path in (
        SCHEMA_PATH,
        REPO_ROOT / "intelligence/ops/forecast_artifact_contracts.py",
        REPO_ROOT / "docs/engine/research/2026-12-08/VERSIONED-FORECAST-ARTIFACT-BACKEND-CONTRACTS-AND-CANONICAL-MAPPING.md",
        REPO_ROOT / "packages/types/src/__tests__/forecast-artifact-contracts.test.ts",
    ):
        _assert_pure_ascii(path.read_text(encoding="utf-8"), str(path.relative_to(REPO_ROOT)))

    schema_doc = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert len(schema_doc["$defs"]) >= 9


def test_idempotent_silent_mutation_quarantine_and_replay_skew_guard() -> None:
    obs1 = build_source_observation(
        observation_id="obs_idem_1",
        source="espn",
        external_id="g_idem",
        event_time="2026-12-08T18:00:00Z",
        observed_at="2026-12-08T17:00:00Z",
        ingested_at="2026-12-08T17:00:05Z",
        payload={"spread": -3.5},
        source_revision="r1",
    )
    obs_mut = build_source_observation(
        observation_id="obs_idem_mut",
        source="espn",
        external_id="g_idem",
        event_time="2026-12-08T18:00:00Z",
        observed_at="2026-12-08T17:00:00Z",
        ingested_at="2026-12-08T17:00:06Z",
        payload={"spread": -7.0},
        source_revision="r1",
    )
    batch = ingest_source_observations_idempotent([obs1], [obs1, obs_mut])
    assert len(batch["duplicates_skipped"]) == 1
    assert len(batch["quarantined"]) == 1
    assert "SILENT_MUTATION_CONFLICT" in batch["quarantined"][0]["reason"]

    snap = build_pit_feature_snapshot(
        feature_snapshot_id="fs_skew",
        event_id="g_idem",
        as_of_time="2026-12-08T17:30:00Z",
        feature_definition_version="fdef_v9",
        feature_specs=[{"feature_name": "home_spread", "required": True, "max_staleness_sec": 3600, "unit": "points"}],
        facts=[
            {
                "schema_version": "1.0.0",
                "fact_id": "f_sk",
                "canonical_event_id": "g_idem",
                "canonical_entity_id": "ent_1",
                "fact_key": "home_spread",
                "valid_time": "2026-12-08T17:00:00Z",
                "known_at": "2026-12-08T17:05:00Z",
                "value": -3.5,
                "unit": "points",
                "provenance": {
                    "source_observation_ids": [obs1["observation_id"]],
                    "source": "espn",
                    "source_tier": 1,
                    "source_rights": "free_legal",
                    "parser_version": "1.0.0",
                    "state_transition_verified": True,
                },
                "quality_status": "VALID",
                "quarantine_reason": None,
            }
        ],
    )
    run_ok = build_and_verify_forecast_run(
        forecast_run_id="fr_sk",
        event_id="g_idem",
        as_of_time="2026-12-08T17:30:00Z",
        versions={
            "model_version": "v1",
            "code_commit": "abc1234",
            "config_version": "cfg1",
            "feature_definition_version": "fdef_v1",
            "prompt_or_policy_version": "p1",
            "runtime_env_version": "py312",
        },
        feature_snapshot={**snap, "feature_snapshot_id": "fs_orig", "feature_definition_version": "fdef_v1"},
        source_observations=[obs1],
        market_snapshot_id="mkt_orig",
        probability_distribution={
            "market_family": "NFL_SPREAD",
            "outcomes": ["HOME", "AWAY"],
            "probabilities": [0.55, 0.45],
            "devig_method_tag": "proportional_devig_v1",
        },
        uncertainty={"p_low_90": 0.50, "p_high_90": 0.60, "interval_method": "cqr", "allowed_mass_z": 1.0, "leakage_mass_l": 0.0},
        gate_results=[],
        provenance_valid=True,
        reconciliation_ok=True,
    )
    replay_skew = verify_offline_replay_and_settlement(
        forecast_run=run_ok["forecast_run"],
        feature_snapshot=snap,
        settlement={
            "schema_version": "1.0.0",
            "settlement_id": "set_sk",
            "forecast_run_id": "fr_sk",
            "event_id": "g_idem",
            "official_result": {"outcome_label": "HOME", "outcome_index": 0, "home_score": 24.0, "away_score": 17.0, "status": "FINAL", "settled_at": "2026-12-08T21:30:00Z"},
            "settlement_source": {"provider": "espn", "source_observation_id": obs1["observation_id"], "corroborating_run_ids": ["sr1"], "anomaly_state": "NONE"},
            "correction_history": [],
            "scoring_metrics": {"brier": 0.2, "log_loss": 0.59, "clv_fair": 0.01, "clv_verdict": "BEAT_CLOSE", "bss_vs_market": 0.03, "eligible_for_learning": True, "is_bootstrap": False},
        },
        rebuilt_from_live_mutated_feed=False,
        expected_market_snapshot_id="mkt_other",
    )
    assert replay_skew["ok"] is False
    assert "REPLAY_FEATURE_SNAPSHOT_ID_MISMATCH" in replay_skew["errors"]
    assert "FEATURE_DEFINITION_SKEW" in replay_skew["errors"]
    assert "MARKET_SNAPSHOT_ID_MISMATCH" in replay_skew["errors"]
