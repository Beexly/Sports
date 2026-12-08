"""Versioned Forecast Artifact Backend Contracts & Canonical GSE Mapping.

Python runtime parity layer matching schemas/v1/forecast_artifact_contracts.schema.json
and packages/types/src/forecast-artifact-contracts.ts:
  1. source_observation: idempotent raw ingest preserving event_time, observed_at,
     ingested_at, payload_hash, schema_version, and source_revision.
  2. normalized_fact: VERSA (arXiv:2601.21981) pre-ingestion transition check +
     explicit valid_time vs known_at bitemporal provenance + conflict quarantine.
  3. feature_snapshot: reproducible PIT snapshots (valid_time <= as_of_time AND
     known_at <= as_of_time) with explicit MISSING / STALE / CONFLICTING /
     QUARANTINED / FUTURE_LEAK blocking states.
  4. forecast_run: TRACEs (arXiv:2610.39981) embedded Kahn DAG provenance via
     verify_embedded_provenance_dag_and_config + hash_is_not_truth_guard.
  5. settlement: offline frozen-snapshot replay verifier + append-only corrections.
  6. OperationalObservabilitySnapshot & PromotionGateRecord (MLOps-Bench 2610.23506
     & UnespDataLens-RM 2609.08184 + MODEL_PROMOTION_GATE_CONTRACT.md).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

try:
    import jsonschema  # type: ignore
except ImportError:  # pragma: no cover - optional fallback when jsonschema unavailable
    jsonschema = None  # type: ignore

from intelligence.ops.autonomous_mlops_reliability_guards import (
    verify_embedded_provenance_dag_and_config,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "v1" / "forecast_artifact_contracts.schema.json"
FORECAST_ARTIFACT_SCHEMA_VERSION = "1.0.0"

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_VALID_VERSA_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    "SCHEDULED": ("SCHEDULED", "LIVE", "POSTPONED", "CANCELLED"),
    "LIVE": ("LIVE", "FINAL", "POSTPONED", "CANCELLED"),
    "POSTPONED": ("POSTPONED", "SCHEDULED", "CANCELLED"),
    "FINAL": ("FINAL",),
    "CANCELLED": ("CANCELLED",),
}


def canonical_sha256(obj: Any) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def is_valid_sha256_hex(value: Any) -> bool:
    return isinstance(value, str) and bool(_SHA256_RE.match(value.strip()))


def parse_iso_timestamp(iso_str: Any) -> Optional[dt.datetime]:
    if iso_str is None:
        return None
    raw = str(iso_str).strip()
    if not raw or _DATE_ONLY_RE.match(raw):
        return None
    norm = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        parsed = dt.datetime.fromisoformat(norm)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def build_source_observation_idempotency_key(
    source: str,
    external_id: str,
    source_revision: str,
    payload_hash: str,
) -> str:
    return "::".join(
        [
            source.strip().lower(),
            external_id.strip(),
            source_revision.strip(),
            payload_hash.strip().lower(),
        ]
    )


def build_source_observation(
    *,
    observation_id: str,
    source: str,
    external_id: str,
    event_time: str,
    observed_at: str,
    ingested_at: str,
    payload: Any,
    source_revision: str,
    source_rights: str = "free_legal",
    storage_mode: str = "hash-only",
    raw_payload_uri: Optional[str] = None,
    sport: Optional[str] = None,
    ingestion_run_id: Optional[str] = None,
) -> Dict[str, Any]:
    payload_bytes_raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    payload_hash = hashlib.sha256(payload_bytes_raw).hexdigest()
    return {
        "schema_version": FORECAST_ARTIFACT_SCHEMA_VERSION,
        "observation_id": observation_id,
        "source": source,
        "external_id": external_id,
        "event_time": event_time,
        "observed_at": observed_at,
        "ingested_at": ingested_at,
        "payload_hash": payload_hash,
        "source_revision": source_revision,
        "idempotency_key": build_source_observation_idempotency_key(
            source, external_id, source_revision, payload_hash
        ),
        "source_rights": source_rights,
        "storage_mode": storage_mode,
        "payload_bytes": len(payload_bytes_raw),
        "raw_payload_uri": raw_payload_uri,
        "sport": sport,
        "ingestion_run_id": ingestion_run_id,
    }


def validate_source_observation(
    obs: Mapping[str, Any],
    *,
    max_clock_skew_sec: int = 120,
) -> Dict[str, Any]:
    errors: List[str] = []
    if obs.get("schema_version") != FORECAST_ARTIFACT_SCHEMA_VERSION:
        errors.append("INVALID_SCHEMA_VERSION")
    if not str(obs.get("observation_id") or "").strip():
        errors.append("MISSING_OBSERVATION_ID")
    if not str(obs.get("source") or "").strip():
        errors.append("MISSING_SOURCE")
    if not str(obs.get("external_id") or "").strip():
        errors.append("MISSING_EXTERNAL_ID")
    if not str(obs.get("source_revision") or "").strip():
        errors.append("MISSING_SOURCE_REVISION")
    if not is_valid_sha256_hex(obs.get("payload_hash")):
        errors.append("INVALID_PAYLOAD_HASH")

    pbytes = obs.get("payload_bytes")
    if isinstance(pbytes, bool) or not isinstance(pbytes, int) or pbytes < 0:
        errors.append("INVALID_PAYLOAD_BYTES")

    expected_key = build_source_observation_idempotency_key(
        str(obs.get("source") or ""),
        str(obs.get("external_id") or ""),
        str(obs.get("source_revision") or ""),
        str(obs.get("payload_hash") or ""),
    )
    if obs.get("idempotency_key") != expected_key:
        errors.append("IDEMPOTENCY_KEY_MISMATCH")

    ev_dt = parse_iso_timestamp(obs.get("event_time"))
    ob_dt = parse_iso_timestamp(obs.get("observed_at"))
    in_dt = parse_iso_timestamp(obs.get("ingested_at"))
    if ev_dt is None:
        errors.append("INVALID_EVENT_TIME")
    if ob_dt is None:
        errors.append("INVALID_OBSERVED_AT")
    if in_dt is None:
        errors.append("INVALID_INGESTED_AT")
    if ob_dt is not None and in_dt is not None:
        if ob_dt > in_dt + dt.timedelta(seconds=max_clock_skew_sec):
            errors.append("OBSERVED_AFTER_INGESTED_SKEW")

    return {"ok": len(errors) == 0, "errors": errors}


def ingest_source_observations_idempotent(
    existing: Sequence[Mapping[str, Any]],
    incoming: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Idempotent batch ingest skipping duplicate keys and quarantining silent payload mutations."""
    by_idem: Dict[str, Mapping[str, Any]] = {}
    by_rev: Dict[str, Mapping[str, Any]] = {}

    for row in existing:
        by_idem[str(row["idempotency_key"])] = row
        rev_key = f"{str(row['source']).strip().lower()}::{str(row['external_id']).strip()}::{str(row['source_revision']).strip()}"
        by_rev[rev_key] = row

    admitted: List[Dict[str, Any]] = []
    duplicates_skipped: List[Dict[str, Any]] = []
    quarantined: List[Dict[str, Any]] = []

    for obs in incoming:
        chk = validate_source_observation(obs)
        if not chk["ok"]:
            quarantined.append({
                "observation": dict(obs),
                "reason": f"MALFORMED_OBSERVATION:{','.join(chk['errors'])}",
            })
            continue
        idem = str(obs["idempotency_key"])
        if idem in by_idem:
            duplicates_skipped.append(dict(obs))
            continue
        rev_key = f"{str(obs['source']).strip().lower()}::{str(obs['external_id']).strip()}::{str(obs['source_revision']).strip()}"
        prior = by_rev.get(rev_key)
        if prior is not None and prior["payload_hash"] != obs["payload_hash"]:
            quarantined.append({
                "observation": dict(obs),
                "reason": f"SILENT_MUTATION_CONFLICT:{rev_key}",
            })
            continue
        by_idem[idem] = obs
        by_rev[rev_key] = obs
        admitted.append(dict(obs))

    return {
        "admitted": admitted,
        "duplicates_skipped": duplicates_skipped,
        "quarantined": quarantined,
    }


def validate_versa_state_transition(
    prev: Optional[Mapping[str, Any]],
    next_state: Mapping[str, Any],
) -> Dict[str, Any]:
    """VERSA (arXiv:2601.21981) pre-ingestion event state-transition & plausibility check."""
    violations: List[str] = []

    for field, code in (
        ("home_score", "NEGATIVE_OR_NONFINITE_HOME_SCORE"),
        ("away_score", "NEGATIVE_OR_NONFINITE_AWAY_SCORE"),
        ("period", "NEGATIVE_OR_NONFINITE_PERIOD"),
    ):
        val = next_state.get(field)
        if val is not None:
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)) or float(val) < 0:
                violations.append(code)

    odds = next_state.get("american_odds")
    if odds is not None:
        if isinstance(odds, bool) or not isinstance(odds, (int, float)) or not math.isfinite(float(odds)):
            violations.append("IMPLAUSIBLE_AMERICAN_ODDS_BAND")
        elif abs(float(odds)) < 100.0 or abs(float(odds)) > 10000.0:
            violations.append("IMPLAUSIBLE_AMERICAN_ODDS_BAND")

    if prev is not None:
        p_status = str(prev.get("status") or "")
        n_status = str(next_state.get("status") or "")
        if n_status not in _VALID_VERSA_TRANSITIONS.get(p_status, ()):
            violations.append(f"INVALID_STATUS_TRANSITION:{p_status}->{n_status}")
        for field, label in (("period", "PERIOD"), ("home_score", "HOME_SCORE"), ("away_score", "AWAY_SCORE")):
            pv = prev.get(field)
            nv = next_state.get(field)
            if pv is not None and nv is not None and float(nv) < float(pv):
                violations.append(f"REGRESSIVE_{label}:{pv}->{nv}")

    return {"valid": len(violations) == 0, "violations": violations}


def _values_conflict(a: Any, b: Any, numeric_tolerance: float) -> bool:
    if type(a) is bool or type(b) is bool:
        return a is not b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) > numeric_tolerance
    return a != b


def reconcile_normalized_facts(
    candidates: Sequence[Mapping[str, Any]],
    *,
    numeric_tolerance: float = 1e-6,
) -> Dict[str, Any]:
    """Quarantine malformed or conflicting normalized facts instead of silently selecting one."""
    well_formed: List[Dict[str, Any]] = []
    quarantined: List[Dict[str, Any]] = []

    for raw in candidates:
        fact = dict(raw)
        prov = dict(fact.get("provenance") or {})
        val = fact.get("value")
        val_bad = isinstance(val, (int, float)) and not isinstance(val, bool) and not math.isfinite(float(val))
        malformed = (
            not str(fact.get("fact_id") or "").strip()
            or not str(fact.get("canonical_event_id") or "").strip()
            or not str(fact.get("canonical_entity_id") or "").strip()
            or not str(fact.get("fact_key") or "").strip()
            or not str(fact.get("unit") or "").strip()
            or parse_iso_timestamp(fact.get("valid_time")) is None
            or parse_iso_timestamp(fact.get("known_at")) is None
            or not prov.get("source_observation_ids")
            or prov.get("source_rights") == "rights_hold"
            or not bool(prov.get("state_transition_verified"))
            or fact.get("quality_status") == "QUARANTINED_MALFORMED"
            or val_bad
        )
        if malformed:
            fact["quality_status"] = "QUARANTINED_MALFORMED"
            fact["quarantine_reason"] = fact.get("quarantine_reason") or "FAILED_NORMALIZATION_OR_PROVENANCE_VALIDATION"
            quarantined.append(fact)
        elif fact.get("quality_status") == "QUARANTINED_CONFLICT":
            quarantined.append(fact)
        else:
            well_formed.append(fact)

    grouped: Dict[Tuple[str, str, str, str], List[Dict[str, Any]]] = {}
    for fact in well_formed:
        key = (
            str(fact["canonical_event_id"]),
            str(fact["canonical_entity_id"]),
            str(fact["fact_key"]),
            str(fact["valid_time"]),
        )
        grouped.setdefault(key, []).append(fact)

    accepted: List[Dict[str, Any]] = []
    conflict_keys: List[str] = []

    for key, group in grouped.items():
        first = group[0]
        has_conflict = any(
            other["unit"] != first["unit"] or _values_conflict(first["value"], other["value"], numeric_tolerance)
            for other in group[1:]
        )
        key_str = "::".join(key)
        if has_conflict:
            conflict_keys.append(key_str)
            for item in group:
                q_item = dict(item)
                q_item["quality_status"] = "QUARANTINED_CONFLICT"
                q_item["quarantine_reason"] = f"CROSS_SOURCE_VALUE_OR_UNIT_CONFLICT:{key_str}"
                quarantined.append(q_item)
        else:
            accepted.extend(group)

    return {"accepted": accepted, "quarantined": quarantined, "conflict_keys": conflict_keys}


def build_pit_feature_snapshot(
    *,
    feature_snapshot_id: str,
    event_id: str,
    as_of_time: str,
    feature_definition_version: str,
    feature_specs: Sequence[Mapping[str, Any]],
    facts: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Build reproducible point-in-time FeatureSnapshot enforcing valid_time <= as_of AND known_at <= as_of."""
    as_of_dt = parse_iso_timestamp(as_of_time)
    reconciled = reconcile_normalized_facts(facts)
    accepted_facts = reconciled["accepted"]
    quarantined_facts = reconciled["quarantined"]

    parent_obs_ids = set()
    inputs: List[Dict[str, Any]] = []
    blocking_states: List[str] = []
    missing_required: List[str] = []
    stale_names: List[str] = []

    present_count = 0
    max_age_sec: Optional[float] = None
    future_leak_detected = False

    for spec in feature_specs:
        fname = str(spec["feature_name"])
        required = bool(spec["required"])
        max_stale = float(spec["max_staleness_sec"])
        unit = str(spec["unit"])

        q_matches = [
            f
            for f in quarantined_facts
            if f["canonical_event_id"] == event_id
            and f["fact_key"] == fname
            and (as_of_dt is None or ((kdt := parse_iso_timestamp(f.get("known_at"))) is not None and kdt <= as_of_dt))
        ]
        if q_matches:
            has_conflict = any(q["quality_status"] == "QUARANTINED_CONFLICT" for q in q_matches)
            state = "CONFLICTING" if has_conflict else "QUARANTINED"
            reason = f"{state}:{fname}"
            if required:
                blocking_states.append(reason)
                missing_required.append(fname)
            inputs.append(
                {
                    "feature_name": fname,
                    "value": None,
                    "unit": unit,
                    "state": state,
                    "required": required,
                    "fact_ids": [q["fact_id"] for q in q_matches],
                    "valid_time": None,
                    "known_at": None,
                    "freshness_age_sec": None,
                    "max_staleness_sec": max_stale,
                    "blocks_forecast": required,
                    "block_reason": reason if required else None,
                }
            )
            continue

        valid_matches = [f for f in accepted_facts if f["canonical_event_id"] == event_id and f["fact_key"] == fname]
        eligible: List[Tuple[dt.datetime, Dict[str, Any]]] = []
        leaked_count = 0
        if as_of_dt is not None:
            for f in valid_matches:
                vdt = parse_iso_timestamp(f.get("valid_time"))
                kdt = parse_iso_timestamp(f.get("known_at"))
                if vdt is not None and kdt is not None and vdt <= as_of_dt and kdt <= as_of_dt:
                    eligible.append((kdt, f))
                else:
                    leaked_count += 1

        if not eligible:
            if leaked_count > 0:
                future_leak_detected = True
            state = "FUTURE_LEAK" if leaked_count > 0 else "MISSING"
            reason = f"{state}:{fname}"
            if required:
                blocking_states.append(reason)
                missing_required.append(fname)
            inputs.append(
                {
                    "feature_name": fname,
                    "value": None,
                    "unit": unit,
                    "state": state,
                    "required": required,
                    "fact_ids": [],
                    "valid_time": None,
                    "known_at": None,
                    "freshness_age_sec": None,
                    "max_staleness_sec": max_stale,
                    "blocks_forecast": required,
                    "block_reason": reason if required else None,
                }
            )
            continue

        eligible.sort(key=lambda pair: pair[0], reverse=True)
        chosen_kdt, chosen = eligible[0]
        age_sec = max(0.0, (as_of_dt - chosen_kdt).total_seconds()) if as_of_dt is not None else None
        if age_sec is not None:
            max_age_sec = age_sec if max_age_sec is None else max(max_age_sec, age_sec)

        is_stale = age_sec is None or age_sec > max_stale
        state = "STALE" if is_stale else "OK"
        if is_stale:
            stale_names.append(fname)
            if required:
                blocking_states.append(f"STALE:{fname}")

        present_count += 1
        for obs_id in chosen["provenance"]["source_observation_ids"]:
            parent_obs_ids.add(obs_id)

        inputs.append(
            {
                "feature_name": fname,
                "value": chosen["value"],
                "unit": chosen["unit"],
                "state": state,
                "required": required,
                "fact_ids": [chosen["fact_id"]],
                "valid_time": chosen["valid_time"],
                "known_at": chosen["known_at"],
                "freshness_age_sec": round(age_sec, 4) if age_sec is not None else None,
                "max_staleness_sec": max_stale,
                "blocks_forecast": required and is_stale,
                "block_reason": f"STALE:{fname}" if (required and is_stale) else None,
            }
        )

    total_features = len(feature_specs)
    missing_count = total_features - present_count
    missingness_rate = (missing_count / float(total_features)) if total_features > 0 else 0.0
    bitemporal_ok = as_of_dt is not None and not future_leak_detected
    if as_of_dt is None:
        blocking_states.append("INVALID_AS_OF_TIME")

    forecast_blocked = len(blocking_states) > 0 or not bitemporal_ok
    payload_for_hash = {
        "feature_snapshot_id": feature_snapshot_id,
        "event_id": event_id,
        "as_of_time": as_of_time,
        "feature_definition_version": feature_definition_version,
        "inputs": inputs,
    }
    content_hash = canonical_sha256(payload_for_hash)

    return {
        "schema_version": FORECAST_ARTIFACT_SCHEMA_VERSION,
        "feature_snapshot_id": feature_snapshot_id,
        "event_id": event_id,
        "as_of_time": as_of_time,
        "feature_definition_version": feature_definition_version,
        "inputs": inputs,
        "missingness": {
            "total_features": total_features,
            "present_count": present_count,
            "missing_count": missing_count,
            "missing_required_features": missing_required,
            "missingness_rate": round(missingness_rate, 6),
        },
        "freshness": {
            "max_age_sec": round(max_age_sec, 4) if max_age_sec is not None else None,
            "stale_feature_names": stale_names,
            "all_required_fresh": not any(i["required"] and i["state"] == "STALE" for i in inputs),
        },
        "reproducibility": {
            "bitemporal_pit_verified": bitemporal_ok,
            "frozen_replay_eligible": (not forecast_blocked) and bitemporal_ok,
            "parent_observation_ids": sorted(parent_obs_ids),
            "content_hash": content_hash,
        },
        "blocking_states": blocking_states,
        "forecast_blocked": forecast_blocked,
    }


def build_and_verify_forecast_run(
    *,
    forecast_run_id: str,
    event_id: str,
    as_of_time: str,
    versions: Mapping[str, str],
    feature_snapshot: Mapping[str, Any],
    source_observations: Sequence[Mapping[str, Any]],
    market_snapshot_id: str,
    probability_distribution: Mapping[str, Any],
    uncertainty: Mapping[str, Any],
    gate_results: Sequence[Mapping[str, Any]],
    provenance_valid: bool,
    reconciliation_ok: bool,
    production_weight: float = 0.0,
    replay_mode: str = "SHADOW",
) -> Dict[str, Any]:
    """Assemble ForecastRun, verify TRACEs Kahn DAG lineage, and enforce hash-is-not-truth guard."""
    c_tuple = {
        "k_commit": str(versions.get("code_commit") or ""),
        "d_snapshot": str(feature_snapshot.get("feature_snapshot_id") or ""),
        "f_features": str(versions.get("feature_definition_version") or ""),
        "theta_weights": str(versions.get("model_version") or ""),
        "p_prompt": str(versions.get("prompt_or_policy_version") or ""),
        "e_env": str(versions.get("runtime_env_version") or ""),
    }

    obs_ids: List[str] = []
    dag_artifacts: List[Dict[str, Any]] = []
    for obs in source_observations:
        oid = str(obs["observation_id"])
        obs_ids.append(oid)
        dag_artifacts.append(
            {
                "uuid": oid,
                "inputs": [],
                "application": str(obs["source"]),
                "execution_command": "ingest_source_observation",
                "sha256": str(obs["payload_hash"]),
                "timestamp": str(obs["ingested_at"]),
                "config_tuple": c_tuple,
                "decision_context": "source_observation",
            }
        )

    feat_id = str(feature_snapshot["feature_snapshot_id"])
    dag_artifacts.append(
        {
            "uuid": feat_id,
            "inputs": obs_ids,
            "application": "pit_feature_builder",
            "execution_command": "build_pit_feature_snapshot",
            "sha256": str(feature_snapshot["reproducibility"]["content_hash"]),
            "timestamp": str(feature_snapshot["as_of_time"]),
            "config_tuple": c_tuple,
            "decision_context": "feature_snapshot",
        }
    )

    preliminary = {
        "schema_version": FORECAST_ARTIFACT_SCHEMA_VERSION,
        "forecast_run_id": forecast_run_id,
        "event_id": event_id,
        "as_of_time": as_of_time,
        "versions": dict(versions),
        "feature_snapshot_id": feat_id,
        "market_snapshot_id": market_snapshot_id,
        "probability_distribution": dict(probability_distribution),
        "uncertainty": dict(uncertainty),
        "gate_results": [dict(g) for g in gate_results],
        "production_weight": float(production_weight),
        "replay_mode": replay_mode,
    }
    content_hash = canonical_sha256(preliminary)

    dag_artifacts.append(
        {
            "uuid": forecast_run_id,
            "inputs": [feat_id],
            "application": "forecast_engine",
            "execution_command": f"emit_{replay_mode.lower()}_forecast_run",
            "sha256": content_hash,
            "timestamp": as_of_time,
            "config_tuple": c_tuple,
            "decision_context": "forecast_run",
        }
    )
    traces_dag = verify_embedded_provenance_dag_and_config(dag_artifacts)

    repro = feature_snapshot.get("reproducibility") or {}
    bitemporal_pit_ok = bool(repro.get("bitemporal_pit_verified"))
    completeness_ok = not bool(feature_snapshot.get("forecast_blocked"))
    hash_integrity_ok = is_valid_sha256_hex(content_hash) and bool(traces_dag.get("ok"))

    probs = [float(p) for p in (probability_distribution.get("probabilities") or [])]
    outcomes = list(probability_distribution.get("outcomes") or [])
    errors: List[str] = []
    if len(probs) != len(outcomes) or len(probs) < 2 or abs(sum(probs) - 1.0) > 1e-6:
        errors.append("PROBABILITY_DISTRIBUTION_NOT_ON_SIMPLEX")
    p_low = float(uncertainty.get("p_low_90", 0.0))
    p_high = float(uncertainty.get("p_high_90", 1.0))
    if p_low < 0.0 or p_high > 1.0 or p_low > p_high:
        errors.append("INVALID_CREDIBLE_INTERVAL_BOUNDS")
    if not traces_dag.get("ok"):
        errors.extend(traces_dag.get("violations", []))
    if not provenance_valid:
        errors.append("PROVENANCE_NOT_VALIDATED")
    if not bitemporal_pit_ok:
        errors.append("BITEMPORAL_PIT_NOT_VERIFIED")
    if not reconciliation_ok:
        errors.append("RECONCILIATION_NOT_VERIFIED")
    if not completeness_ok:
        errors.append("FEATURE_SNAPSHOT_BLOCKED")

    forecast_run = {
        **preliminary,
        "trust_posture": {
            "hash_integrity_ok": hash_integrity_ok,
            "provenance_valid": bool(provenance_valid),
            "bitemporal_pit_ok": bitemporal_pit_ok,
            "reconciliation_ok": bool(reconciliation_ok),
            "completeness_ok": completeness_ok,
            "hash_is_not_truth_guard": True,
        },
        "content_hash": content_hash,
    }
    trustworthy = (
        hash_integrity_ok
        and bool(provenance_valid)
        and bitemporal_pit_ok
        and bool(reconciliation_ok)
        and completeness_ok
        and len(errors) == 0
    )

    return {
        "forecast_run": forecast_run,
        "traces_dag_verification": traces_dag,
        "trust_verification": {
            "hash_integrity_ok": hash_integrity_ok,
            "trustworthy": trustworthy,
            "errors": errors,
        },
    }


def verify_offline_replay_and_settlement(
    *,
    forecast_run: Mapping[str, Any],
    feature_snapshot: Mapping[str, Any],
    settlement: Mapping[str, Any],
    rebuilt_from_live_mutated_feed: bool,
    expected_market_snapshot_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Enforce frozen-snapshot replay invariance and append-only settlement history."""
    errors: List[str] = []
    if rebuilt_from_live_mutated_feed:
        errors.append("HISTORICAL_REPLAY_REBUILT_FROM_MUTATED_LIVE_FEED")
    if not (feature_snapshot.get("reproducibility") or {}).get("frozen_replay_eligible"):
        errors.append("FEATURE_SNAPSHOT_NOT_FROZEN_REPLAY_ELIGIBLE")
    if feature_snapshot.get("feature_snapshot_id") != forecast_run.get("feature_snapshot_id"):
        errors.append("REPLAY_FEATURE_SNAPSHOT_ID_MISMATCH")
    if feature_snapshot.get("feature_definition_version") != (forecast_run.get("versions") or {}).get("feature_definition_version"):
        errors.append("FEATURE_DEFINITION_SKEW")
    if not str(forecast_run.get("market_snapshot_id") or "").strip():
        errors.append("MISSING_MARKET_SNAPSHOT_ID")
    if expected_market_snapshot_id is not None and expected_market_snapshot_id != forecast_run.get("market_snapshot_id"):
        errors.append("MARKET_SNAPSHOT_ID_MISMATCH")

    as_of_dt = parse_iso_timestamp(forecast_run.get("as_of_time"))
    settled_dt = parse_iso_timestamp((settlement.get("official_result") or {}).get("settled_at"))
    if as_of_dt is None:
        errors.append("INVALID_FORECAST_AS_OF_TIME")
    if settled_dt is None:
        errors.append("INVALID_SETTLED_AT")
    if as_of_dt is not None and settled_dt is not None and settled_dt <= as_of_dt:
        errors.append("SETTLED_AT_NOT_STRICTLY_AFTER_FORECAST_AS_OF")

    if as_of_dt is not None:
        for feat in feature_snapshot.get("inputs") or []:
            k_raw = feat.get("known_at")
            if k_raw is not None:
                k_dt = parse_iso_timestamp(k_raw)
                if k_dt is None or k_dt > as_of_dt:
                    errors.append(f"REPLAY_KNOWN_AT_LEAK:{feat.get('feature_name')}")

    if settlement.get("forecast_run_id") != forecast_run.get("forecast_run_id"):
        errors.append("SETTLEMENT_FORECAST_RUN_MISMATCH")
    if settlement.get("event_id") != forecast_run.get("event_id"):
        errors.append("SETTLEMENT_EVENT_ID_MISMATCH")

    prev_corr: Optional[dt.datetime] = None
    for corr in settlement.get("correction_history") or []:
        c_dt = parse_iso_timestamp(corr.get("corrected_at"))
        if c_dt is None or (prev_corr is not None and c_dt < prev_corr):
            errors.append(f"NON_MONOTONIC_CORRECTION_HISTORY:{corr.get('correction_id')}")
            break
        prev_corr = c_dt

    return {"ok": len(errors) == 0, "errors": errors}


def evaluate_operational_observability(
    *,
    snapshot_id: str,
    observed_at: str,
    scope: str,
    feed_freshness_sec: float,
    feature_missingness_rate: float,
    schema_drift_count: int,
    reconciliation_failure_count: int,
    job_lag_sec: float,
    forecast_coverage_rate: float,
    quarantined_record_count: int,
    max_feed_freshness_sec: float = 900.0,
    max_missingness_rate: float = 0.05,
    max_schema_drift_count: int = 0,
    max_reconciliation_failure_count: int = 0,
    max_job_lag_sec: float = 300.0,
    min_forecast_coverage_rate: float = 0.95,
) -> Dict[str, Any]:
    alerts: List[str] = []
    if feed_freshness_sec > max_feed_freshness_sec:
        alerts.append("FEED_FRESHNESS_SLA_BREACH")
    if feature_missingness_rate > max_missingness_rate:
        alerts.append("FEATURE_MISSINGNESS_BREACH")
    if schema_drift_count > max_schema_drift_count:
        alerts.append("SCHEMA_DRIFT_DETECTED")
    if reconciliation_failure_count > max_reconciliation_failure_count:
        alerts.append("RECONCILIATION_FAILURES_DETECTED")
    if job_lag_sec > max_job_lag_sec:
        alerts.append("JOB_LAG_SLA_BREACH")
    if forecast_coverage_rate < min_forecast_coverage_rate:
        alerts.append("FORECAST_COVERAGE_BELOW_FLOOR")

    return {
        "schema_version": FORECAST_ARTIFACT_SCHEMA_VERSION,
        "snapshot_id": snapshot_id,
        "observed_at": observed_at,
        "scope": scope,
        "feed_freshness_sec": float(feed_freshness_sec),
        "feature_missingness_rate": float(feature_missingness_rate),
        "schema_drift_count": int(schema_drift_count),
        "reconciliation_failure_count": int(reconciliation_failure_count),
        "job_lag_sec": float(job_lag_sec),
        "forecast_coverage_rate": float(forecast_coverage_rate),
        "quarantined_record_count": int(quarantined_record_count),
        "alerts": alerts,
        "healthy": len(alerts) == 0,
    }


def evaluate_promotion_gate(
    *,
    promotion_id: str,
    candidate_id: str,
    champion_id: str,
    market_family: str,
    requested_production_weight: float,
    unit_tests_passed: bool,
    time_split_replay_passed: bool,
    frozen_snapshot_replay_only: bool,
    baseline_comparison_passed: bool,
    leg1_paired_brier_pass: bool,
    leg2_clv_non_inferiority_pass: bool,
    leg3_procedural_integrity_pass: bool,
    cross_stage_contract_parity_passed: bool,
    owner_approved_promotion: bool,
) -> Dict[str, Any]:
    blocking: List[str] = []
    if not frozen_snapshot_replay_only:
        blocking.append("REQUIRES_FROZEN_SNAPSHOT_REPLAY")
    if not time_split_replay_passed:
        blocking.append("TIME_SPLIT_REPLAY_NOT_PASSED")
    if not baseline_comparison_passed:
        blocking.append("BASELINE_COMPARISON_NOT_PASSED")
    if not leg1_paired_brier_pass:
        blocking.append("LEG1_PAIRED_BRIER_NOT_PASSED")
    if not leg2_clv_non_inferiority_pass:
        blocking.append("LEG2_CLV_NON_INFERIORITY_NOT_PASSED")
    if not leg3_procedural_integrity_pass:
        blocking.append("LEG3_PROCEDURAL_INTEGRITY_NOT_PASSED")
    if not cross_stage_contract_parity_passed:
        blocking.append("CROSS_STAGE_PARITY_NOT_PASSED")
    if unit_tests_passed and blocking:
        blocking.append("UNIT_TESTS_DO_NOT_IMPLY_PREDICTIVE_VALIDITY")

    eligible = len(blocking) == 0
    if eligible and not owner_approved_promotion:
        blocking.append("AWAITING_EXPLICIT_OWNER_APPROVAL")

    approved_and_eligible = eligible and owner_approved_promotion
    prod_weight = max(0.0, min(1.0, float(requested_production_weight))) if approved_and_eligible else 0.0
    verdict = (
        "APPROVED_FOR_OWNER_FLIP"
        if approved_and_eligible
        else ("ELIGIBLE_PENDING_OWNER_APPROVAL" if eligible else "NOT_ELIGIBLE")
    )

    return {
        "schema_version": FORECAST_ARTIFACT_SCHEMA_VERSION,
        "promotion_id": promotion_id,
        "candidate_id": candidate_id,
        "champion_id": champion_id,
        "market_family": market_family,
        "production_weight": prod_weight,
        "unit_tests_passed": bool(unit_tests_passed),
        "unit_tests_passed_alone_insufficient": True,
        "time_split_replay_passed": bool(time_split_replay_passed),
        "frozen_snapshot_replay_only": bool(frozen_snapshot_replay_only),
        "baseline_comparison_passed": bool(baseline_comparison_passed),
        "leg1_paired_brier_pass": bool(leg1_paired_brier_pass),
        "leg2_clv_non_inferiority_pass": bool(leg2_clv_non_inferiority_pass),
        "leg3_procedural_integrity_pass": bool(leg3_procedural_integrity_pass),
        "cross_stage_contract_parity_passed": bool(cross_stage_contract_parity_passed),
        "owner_approved_promotion": bool(owner_approved_promotion),
        "eligible": eligible,
        "promotion_verdict": verdict,
        "blocking_reasons": blocking,
    }


def _matches_json_type(expected_type: str, value: Any) -> bool:
    if expected_type == "null":
        return value is None
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "object":
        return isinstance(value, Mapping)
    return True


def _json_equal(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def _validate_node(
    node: Mapping[str, Any],
    value: Any,
    defs: Mapping[str, Any],
    path: str,
    errors: List[str],
) -> None:
    ref = node.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/$defs/"):
        target_name = ref[len("#/$defs/") :]
        target_schema = defs.get(target_name)
        if not isinstance(target_schema, Mapping):
            errors.append(f"{path}: unknown $ref {ref}")
            return
        _validate_node(target_schema, value, defs, path, errors)
        return

    type_spec = node.get("type")
    if type_spec is not None:
        allowed_types = [type_spec] if isinstance(type_spec, str) else list(type_spec)
        if not any(_matches_json_type(t, value) for t in allowed_types):
            errors.append(f"{path}: type mismatch (expected {allowed_types}, got {type(value).__name__})")
            return

    if "const" in node and not _json_equal(value, node["const"]):
        errors.append(f"{path}: const mismatch (expected {node['const']!r})")

    if "enum" in node and not any(_json_equal(value, cand) for cand in node["enum"]):
        errors.append(f"{path}: enum violation (value={value!r})")

    if isinstance(value, str):
        if "minLength" in node and len(value) < int(node["minLength"]):
            errors.append(f"{path}: minLength violation (< {node['minLength']})")
        if "pattern" in node and not re.search(str(node["pattern"]), value):
            errors.append(f"{path}: pattern mismatch (does not match {node['pattern']})")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in node and float(value) < float(node["minimum"]):
            errors.append(f"{path}: minimum violation (< {node['minimum']})")
        if "maximum" in node and float(value) > float(node["maximum"]):
            errors.append(f"{path}: maximum violation (> {node['maximum']})")

    if isinstance(value, list):
        if "minItems" in node and len(value) < int(node["minItems"]):
            errors.append(f"{path}: minItems violation (< {node['minItems']})")
        item_schema = node.get("items")
        if isinstance(item_schema, Mapping):
            for idx, elem in enumerate(value):
                _validate_node(item_schema, elem, defs, f"{path}[{idx}]", errors)

    if isinstance(value, Mapping):
        props = node.get("properties") or {}
        for req_key in node.get("required") or ():
            if req_key not in value:
                errors.append(f"{path}: required property missing ({req_key})")
        for key, prop_schema in props.items():
            if key in value and isinstance(prop_schema, Mapping):
                _validate_node(prop_schema, value[key], defs, f"{path}.{key}", errors)
        if node.get("additionalProperties") is False:
            extra_keys = sorted(k for k in value.keys() if k not in props)
            if extra_keys:
                errors.append(f"{path}: additionalProperties not allowed ({extra_keys})")


def validate_contract_against_schema(def_name: str, instance: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate an emitted backend artifact dictionary against schemas/v1/forecast_artifact_contracts.schema.json."""
    schema_doc = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    defs = schema_doc.get("$defs") or {}
    if def_name not in defs:
        return {"valid": False, "errors": [f"UNKNOWN_SCHEMA_DEF:{def_name}"]}
    errors: List[str] = []
    _validate_node(defs[def_name], dict(instance), defs, def_name, errors)
    if not errors and jsonschema is not None:
        sub_schema = {
            "$schema": schema_doc["$schema"],
            "$defs": defs,
            **defs[def_name],
        }
        try:
            jsonschema.validate(instance=dict(instance), schema=sub_schema)
        except jsonschema.ValidationError as exc:
            errors.append(f"{def_name}: jsonschema error: {exc.message}")
    return {"valid": len(errors) == 0, "errors": errors}



__all__ = [
    "FORECAST_ARTIFACT_SCHEMA_VERSION",
    "SCHEMA_PATH",
    "build_and_verify_forecast_run",
    "build_pit_feature_snapshot",
    "build_source_observation",
    "build_source_observation_idempotency_key",
    "canonical_sha256",
    "evaluate_operational_observability",
    "evaluate_promotion_gate",
    "ingest_source_observations_idempotent",
    "is_valid_sha256_hex",
    "parse_iso_timestamp",
    "reconcile_normalized_facts",
    "validate_contract_against_schema",
    "validate_source_observation",
    "validate_versa_state_transition",
    "verify_offline_replay_and_settlement",
]
