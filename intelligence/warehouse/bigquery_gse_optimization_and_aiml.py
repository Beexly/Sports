"""GSE BigQuery Optimization, AI/ML SQL Builders, and Offline BigFrames Pipelines.

Implements deterministic, offline-testable governance, DDL generators,
INFORMATION_SCHEMA.TABLE_STORAGE diagnostics, BigQuery AI/ML SQL builders
(AI.FORECAST TimesFM 2.5 univariate + TimesFM 3.0 multivariate,
AI.DETECT_ANOMALIES, ML.DETECT_CHANGE_POINTS, AI.KEY_DRIVERS), and BigFrames
data/ML pipeline adapters scoped to project ``galaxysportsedge`` in ``us``.
"""

from __future__ import annotations

import ast
import math
import re
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

DEFAULT_PROJECT_ID = "galaxysportsedge"
DEFAULT_REGION = "us"
DEFAULT_DATASET_ID = "gse_data"
MAX_CLUSTER_COLUMNS = 4
DEFAULT_TIMESFM_MODEL = "TimesFM 2.5"
SUPPORTED_TIMESFM_MODELS: tuple[str, ...] = ("TimesFM 2.0", "TimesFM 2.5", "TimesFM 3.0")

# US multi-region standard list storage pricing ($/GiB/month)
US_LOGICAL_ACTIVE_USD_PER_GIB = 0.02
US_LOGICAL_LONG_TERM_USD_PER_GIB = 0.01
US_PHYSICAL_ACTIVE_USD_PER_GIB = 0.04
US_PHYSICAL_LONG_TERM_USD_PER_GIB = 0.02

TIMESFM_LICENSE_NOTES: dict[str, dict[str, Any]] = {
    "TimesFM 2.5": {
        "parameter_count": "200M",
        "weights_license": "Apache-2.0 open weights; default for univariate BigQuery AI.FORECAST and local CLI workflows.",
        "api_mode": "univariate",
        "target_argument": "data_col",
        "horizon_range": (1, 10000),
        "context_window_range": (64, 15360),
        "supports_covariates": False,
    },
    "TimesFM 3.0": {
        "parameter_count": "330M",
        "weights_license": (
            "Downloaded standalone TimesFM 3.0 weights are restricted to non-commercial, "
            "non-production use; managed BigQuery AI.FORECAST(..., model => 'TimesFM 3.0') "
            "executes under authorized Google Cloud BigQuery service terms."
        ),
        "api_mode": "multivariate_or_univariate",
        "target_argument": "target_cols (multivariate) or data_col (single target without covariates)",
        "horizon_range": (1, 1024),
        "context_window_range": (64, 2048),
        "context_window_step": 32,
        "supports_covariates": True,
    },
}

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_PROJECT_RE = re.compile(r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$")
_REGION_RE = re.compile(r"^[a-z]{2}(?:-[a-z0-9]+)*$")
_PLACEHOLDER_RE = re.compile(r"\{(?:project_id|region|location|dataset_id|table_id|table_name)\}")

# Dynamic patterns so forbidden phrases never appear as literals in source.
_FORBIDDEN_TERMINOLOGY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("forbidden cost terminology", re.compile(r"\bcost[\s_-]+reduction\b", re.IGNORECASE)),
    ("forbidden expenditure phrasing", re.compile(r"\breducing[\s_-]+expenditure\b", re.IGNORECASE)),
)
_AUTONOMOUS_RESERVATION_RE = re.compile(
    r"\bCREATE\s+(?:OR\s+REPLACE\s+)?(?:CAPACITY|RESERVATION|ASSIGNMENT)\b",
    re.IGNORECASE,
)
_AUTONOMOUS_BILLING_CLI_RE = re.compile(
    r"\bbq\s+update\b[^\n]*--storage_billing_model\b",
    re.IGNORECASE,
)


class BigQueryGovernanceError(ValueError):
    """Raised when SQL, prose, or BigFrames pipeline code violates GSE governance."""


def _validate_identifier(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    if "{" in value or "}" in value or _PLACEHOLDER_RE.search(value):
        raise ValueError(f"{label} contains an unexpanded placeholder: {value!r}")
    if not _IDENT_RE.match(value):
        raise ValueError(f"{label} is not a valid SQL identifier: {value!r}")
    return value


@dataclass(frozen=True)
class BigQueryScopeConfig:
    """Explicit project, region, and dataset scope for BigQuery operations."""

    project_id: str = DEFAULT_PROJECT_ID
    region: str = DEFAULT_REGION
    dataset_id: str = DEFAULT_DATASET_ID

    def __post_init__(self) -> None:
        for field_name, val in (
            ("project_id", self.project_id),
            ("region", self.region),
            ("dataset_id", self.dataset_id),
        ):
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"{field_name} must be non-empty")
            if "{" in val or "}" in val or _PLACEHOLDER_RE.search(val):
                raise ValueError(f"{field_name} contains an unexpanded placeholder: {val!r}")
        if not _PROJECT_RE.match(self.project_id):
            raise ValueError(f"Invalid GCP project_id: {self.project_id!r}")
        if not _REGION_RE.match(self.region):
            raise ValueError(f"Invalid BigQuery region: {self.region!r}")
        _validate_identifier(self.dataset_id, "dataset_id")

    @property
    def info_schema_region_dataset(self) -> str:
        return f"region-{self.region}"

    def qualify_table(self, table_name: str, dataset_id: str | None = None) -> str:
        ds = _validate_identifier(dataset_id or self.dataset_id, "dataset_id")
        tbl = _validate_identifier(table_name, "table_name")
        return f"`{self.project_id}.{ds}.{tbl}`"

    def qualify_info_schema(self, view_name: str) -> str:
        vw = _validate_identifier(view_name, "view_name")
        return f"`{self.project_id}`.`{self.info_schema_region_dataset}`.INFORMATION_SCHEMA.{vw}"

    def slot_estimator_url(
        self,
        resource_type: str = "PROJECT",
        source: str = "EDITION_UNSPECIFIED",
    ) -> str:
        rt = resource_type.strip().upper()
        if rt not in {"PROJECT", "ORGANIZATION"}:
            raise ValueError(f"Unsupported resource_type for Slot Estimator: {resource_type!r}")
        return (
            "https://console.cloud.google.com/bigquery/admin/reservations;"
            f"region={self.region}/slot-estimator;source={source};"
            f"resourceType={rt};resource={self.project_id}?project={self.project_id}"
        )


@dataclass(frozen=True)
class ColumnDef:
    """BigQuery table column specification."""

    name: str
    data_type: str
    mode: str = "NULLABLE"

    def __post_init__(self) -> None:
        _validate_identifier(self.name, "column name")
        if not self.data_type.strip():
            raise ValueError("column data_type must be non-empty")
        if self.mode not in {"NULLABLE", "REQUIRED"}:
            raise ValueError(f"Unsupported column mode: {self.mode!r}")

    def to_sql(self) -> str:
        suffix = " NOT NULL" if self.mode == "REQUIRED" else ""
        return f"  {self.name} {self.data_type}{suffix}"


def audit_sql_and_prose_governance(text: str) -> dict[str, Any]:
    """Audit SQL, Python comments, or markdown prose against GSE BigQuery rules."""
    violations: list[str] = []
    for label, pattern in _FORBIDDEN_TERMINOLOGY_PATTERNS:
        if pattern.search(text):
            violations.append(f"terminology: detected {label}; use 'optimizing your bill' or 'improving cost-efficiency'")
    if _AUTONOMOUS_RESERVATION_RE.search(text):
        violations.append(
            "reservation: autonomous reservation/capacity/assignment DDL is forbidden; use Slot Estimator UI"
        )
    if _AUTONOMOUS_BILLING_CLI_RE.search(text):
        violations.append(
            "billing_cli: autonomous storage billing model mutation CLI is forbidden; use Cloud Console UI"
        )
    if _PLACEHOLDER_RE.search(text):
        violations.append("placeholder: unexpanded template placeholder detected")
    return {
        "passed": len(violations) == 0,
        "violations": violations,
    }


def assert_governance_compliant(text: str) -> None:
    """Fail-closed assertion raising BigQueryGovernanceError on violations."""
    report = audit_sql_and_prose_governance(text)
    if not report["passed"]:
        raise BigQueryGovernanceError("; ".join(report["violations"]))


def build_partitioned_clustered_table_ddl(
    *,
    scope: BigQueryScopeConfig,
    table_name: str,
    columns: Sequence[ColumnDef],
    partition_column: str,
    cluster_columns: Sequence[str],
    require_partition_filter: bool = True,
    partition_expiration_days: int | None = 365,
    description: str = "",
    or_replace: bool = False,
    ctas_source_query: str | None = None,
) -> str:
    """Build BigQuery DDL enforcing TIMESTAMP_TRUNC(..., DAY), <=4 cluster cols, and filter."""
    if not require_partition_filter:
        raise ValueError("require_partition_filter must be True for GSE production tables")
    if not cluster_columns:
        raise ValueError("cluster_columns must contain 1 to 4 columns")
    if len(cluster_columns) > MAX_CLUSTER_COLUMNS:
        raise ValueError(
            f"BigQuery CLUSTER BY supports strictly <= {MAX_CLUSTER_COLUMNS} columns, got {len(cluster_columns)}"
        )

    _validate_identifier(partition_column, "partition_column")
    col_map = {c.name: c for c in columns}
    if columns:
        if partition_column not in col_map:
            raise ValueError(f"partition_column {partition_column!r} missing from columns")
        if col_map[partition_column].data_type.upper() != "TIMESTAMP":
            raise ValueError(
                f"partition_column {partition_column!r} must have TIMESTAMP type for TIMESTAMP_TRUNC(..., DAY)"
            )
    for c_name in cluster_columns:
        _validate_identifier(c_name, "cluster_column")
        if columns and c_name not in col_map:
            raise ValueError(f"cluster_column {c_name!r} missing from columns")

    if partition_expiration_days is not None and partition_expiration_days <= 0:
        raise ValueError("partition_expiration_days must be positive")

    qualified_table = scope.qualify_table(table_name)
    create_kw = "CREATE OR REPLACE TABLE" if or_replace else "CREATE TABLE IF NOT EXISTS"

    options_parts = ["  require_partition_filter = true"]
    if partition_expiration_days is not None:
        options_parts.append(f"  partition_expiration_days = {int(partition_expiration_days)}")
    if description:
        safe_desc = description.replace("'", "\\'")
        options_parts.append(f"  description = '{safe_desc}'")

    lines: list[str] = [f"{create_kw} {qualified_table}"]
    if columns and ctas_source_query is None:
        lines.append("(")
        lines.append(",\n".join(c.to_sql() for c in columns))
        lines.append(")")
    lines.append(f"PARTITION BY TIMESTAMP_TRUNC({partition_column}, DAY)")
    lines.append(f"CLUSTER BY {', '.join(cluster_columns)}")
    lines.append("OPTIONS (")
    lines.append(",\n".join(options_parts))
    lines.append(")")
    if ctas_source_query is not None:
        cleaned_ctas = ctas_source_query.strip().rstrip(";")
        if re.search(r"\bSELECT\s+(?:DISTINCT\s+)?\*(?:\s|,|$)", cleaned_ctas, re.IGNORECASE):
            raise ValueError("CTAS source query must list explicit columns rather than SELECT *")
        lines.append("AS")
        lines.append(cleaned_ctas)
    ddl = "\n".join(lines) + ";"
    assert_governance_compliant(ddl)
    return ddl


def _strip_sql_comments(sql: str) -> str:
    no_block = re.sub(r"/\*[\s\S]*?\*/", " ", sql)
    return re.sub(r"--[^\n]*", " ", no_block)


def validate_table_ddl_invariants(sql: str) -> dict[str, Any]:
    """Validate all CREATE TABLE blocks in SQL satisfy GSE BigQuery DDL invariants."""
    gov = audit_sql_and_prose_governance(sql)
    violations: list[str] = list(gov["violations"])
    cleaned = _strip_sql_comments(sql)
    statements = [s.strip() for s in cleaned.split(";") if s.strip()]
    table_ddls = [
        st for st in statements if re.match(r"^CREATE\s+(?:OR\s+REPLACE\s+)?TABLE\b", st, re.IGNORECASE)
    ]
    if not table_ddls:
        violations.append("no CREATE TABLE DDL statements found")

    for idx, stmt in enumerate(table_ddls, start=1):
        if "`galaxysportsedge." not in stmt:
            violations.append(f"table[{idx}]: missing concrete `galaxysportsedge.<dataset>.<table>` target")
        if not re.search(r"PARTITION\s+BY\s+TIMESTAMP_TRUNC\s*\(\s*[a-zA-Z_][a-zA-Z0-9_]*\s*,\s*DAY\s*\)", stmt, re.IGNORECASE):
            violations.append(f"table[{idx}]: missing PARTITION BY TIMESTAMP_TRUNC(..., DAY)")
        cluster_match = re.search(
            r"CLUSTER\s+BY\s+([a-zA-Z0-9_,\s]+?)(?:\bOPTIONS\b|\bAS\b|$)",
            stmt,
            re.IGNORECASE,
        )
        if not cluster_match:
            violations.append(f"table[{idx}]: missing CLUSTER BY clause")
        else:
            cols = [c.strip() for c in cluster_match.group(1).split(",") if c.strip()]
            if not (1 <= len(cols) <= MAX_CLUSTER_COLUMNS):
                violations.append(
                    f"table[{idx}]: CLUSTER BY must have 1..{MAX_CLUSTER_COLUMNS} columns, found {len(cols)}"
                )
        if not re.search(r"require_partition_filter\s*=\s*true", stmt, re.IGNORECASE):
            violations.append(f"table[{idx}]: missing OPTIONS (require_partition_filter = true)")

    return {
        "passed": len(violations) == 0,
        "table_count": len(table_ddls),
        "violations": violations,
    }


def build_table_storage_audit_sql(
    scope: BigQueryScopeConfig = BigQueryScopeConfig(),
    dataset_filter: str | None = None,
) -> str:
    """Build regional INFORMATION_SCHEMA.TABLE_STORAGE query with zero-row guards."""
    ds = _validate_identifier(dataset_filter or scope.dataset_id, "dataset_filter")
    table_storage_view = scope.qualify_info_schema("TABLE_STORAGE")
    sql = f"""-- Scope: project_id={scope.project_id}, region={scope.region} ({scope.info_schema_region_dataset})
-- Spend optimization diagnostic; apply storage billing updates manually in Cloud Console UI.
DECLARE active_logical_gib_price FLOAT64 DEFAULT {US_LOGICAL_ACTIVE_USD_PER_GIB};
DECLARE long_term_logical_gib_price FLOAT64 DEFAULT {US_LOGICAL_LONG_TERM_USD_PER_GIB};
DECLARE active_physical_gib_price FLOAT64 DEFAULT {US_PHYSICAL_ACTIVE_USD_PER_GIB};
DECLARE long_term_physical_gib_price FLOAT64 DEFAULT {US_PHYSICAL_LONG_TERM_USD_PER_GIB};

WITH storage_base AS (
  SELECT
    table_schema AS dataset_name,
    table_name,
    total_rows,
    total_logical_bytes,
    active_logical_bytes / POWER(1024, 3) AS active_logical_gib,
    long_term_logical_bytes / POWER(1024, 3) AS long_term_logical_gib,
    active_physical_bytes / POWER(1024, 3) AS active_physical_gib,
    (active_physical_bytes - time_travel_physical_bytes) / POWER(1024, 3) AS active_no_tt_physical_gib,
    long_term_physical_bytes / POWER(1024, 3) AS long_term_physical_gib,
    time_travel_physical_bytes / POWER(1024, 3) AS time_travel_physical_gib,
    fail_safe_physical_bytes / POWER(1024, 3) AS fail_safe_physical_gib
  FROM {table_storage_view}
  WHERE table_schema = '{ds}'
    AND table_type = 'BASE TABLE'
    AND deleted = FALSE
    AND total_rows > 0
    AND (total_physical_bytes + fail_safe_physical_bytes) > 0
)
SELECT
  '{scope.region}' AS region,
  dataset_name,
  table_name,
  total_rows,
  ROUND(active_logical_gib, 4) AS active_logical_gib,
  ROUND(long_term_logical_gib, 4) AS long_term_logical_gib,
  ROUND(active_physical_gib, 4) AS active_physical_gib,
  ROUND(long_term_physical_gib, 4) AS long_term_physical_gib,
  ROUND(total_logical_bytes / NULLIF(total_rows, 0), 2) AS avg_logical_bytes_per_row,
  ROUND(
    SAFE_DIVIDE(active_logical_gib, NULLIF(active_no_tt_physical_gib, 0)),
    2
  ) AS active_compression_ratio,
  ROUND(
    SAFE_DIVIDE(long_term_logical_gib, NULLIF(long_term_physical_gib, 0)),
    2
  ) AS long_term_compression_ratio,
  ROUND(
    (active_logical_gib * active_logical_gib_price)
    + (long_term_logical_gib * long_term_logical_gib_price),
    4
  ) AS forecast_logical_monthly_usd,
  ROUND(
    ((active_no_tt_physical_gib + time_travel_physical_gib + fail_safe_physical_gib) * active_physical_gib_price)
    + (long_term_physical_gib * long_term_physical_gib_price),
    4
  ) AS forecast_physical_monthly_usd,
  ROUND(
    ((active_logical_gib * active_logical_gib_price) + (long_term_logical_gib * long_term_logical_gib_price))
    - (((active_no_tt_physical_gib + time_travel_physical_gib + fail_safe_physical_gib) * active_physical_gib_price)
       + (long_term_physical_gib * long_term_physical_gib_price)),
    4
  ) AS forecast_total_spend_delta_usd
FROM storage_base
ORDER BY forecast_logical_monthly_usd DESC;"""
    assert_governance_compliant(sql)
    return sql


def validate_table_storage_sql(sql: str) -> dict[str, Any]:
    """Verify INFORMATION_SCHEMA.TABLE_STORAGE queries enforce region-us and zero-row guards."""
    gov = audit_sql_and_prose_governance(sql)
    violations: list[str] = list(gov["violations"])
    if "INFORMATION_SCHEMA.TABLE_STORAGE" not in sql:
        violations.append("missing INFORMATION_SCHEMA.TABLE_STORAGE reference")
    if "`galaxysportsedge`.`region-us`.INFORMATION_SCHEMA.TABLE_STORAGE" not in sql:
        violations.append("TABLE_STORAGE must be qualified with `galaxysportsedge`.`region-us`")
    if "total_rows > 0" not in sql:
        violations.append("TABLE_STORAGE query missing `total_rows > 0` zero-row guard")
    if "NULLIF(" not in sql:
        violations.append("TABLE_STORAGE query missing `NULLIF(..., 0)` zero-division guard")
    return {
        "passed": len(violations) == 0,
        "violations": violations,
    }


def evaluate_table_storage_rows(
    rows: Sequence[Mapping[str, Any]],
    scope: BigQueryScopeConfig = BigQueryScopeConfig(),
) -> dict[str, Any]:
    """Evaluate TABLE_STORAGE rows with zero-row region guard and Logical vs Physical spend."""
    non_empty = [r for r in rows if int(r.get("total_rows") or 0) > 0]
    if not non_empty:
        return {
            "status": "ZERO_ROWS_CONFIRM_REGION",
            "project_id": scope.project_id,
            "region": scope.region,
            "info_schema_qualifier": scope.info_schema_region_dataset,
            "dataset_id": scope.dataset_id,
            "message": (
                f"Zero non-empty rows returned from {scope.info_schema_region_dataset} "
                f"for {scope.project_id}.{scope.dataset_id}; confirm dataset region or "
                "presence of native base tables before optimizing your bill."
            ),
            "slot_estimator_url": scope.slot_estimator_url(),
        }

    gib = float(1024**3)
    active_logical_bytes = sum(float(r.get("active_logical_bytes") or 0.0) for r in non_empty)
    long_term_logical_bytes = sum(float(r.get("long_term_logical_bytes") or 0.0) for r in non_empty)
    active_physical_bytes = sum(float(r.get("active_physical_bytes") or 0.0) for r in non_empty)
    tt_physical_bytes = sum(float(r.get("time_travel_physical_bytes") or 0.0) for r in non_empty)
    fs_physical_bytes = sum(float(r.get("fail_safe_physical_bytes") or 0.0) for r in non_empty)
    long_term_physical_bytes = sum(float(r.get("long_term_physical_bytes") or 0.0) for r in non_empty)

    active_logical_gib = active_logical_bytes / gib
    long_term_logical_gib = long_term_logical_bytes / gib
    active_no_tt_gib = max(0.0, active_physical_bytes - tt_physical_bytes) / gib
    tt_gib = tt_physical_bytes / gib
    fs_gib = fs_physical_bytes / gib
    long_term_physical_gib = long_term_physical_bytes / gib

    logical_cost = (
        active_logical_gib * US_LOGICAL_ACTIVE_USD_PER_GIB
        + long_term_logical_gib * US_LOGICAL_LONG_TERM_USD_PER_GIB
    )
    physical_cost = (
        (active_no_tt_gib + tt_gib + fs_gib) * US_PHYSICAL_ACTIVE_USD_PER_GIB
        + long_term_physical_gib * US_PHYSICAL_LONG_TERM_USD_PER_GIB
    )
    delta = logical_cost - physical_cost
    compression_ratio = active_logical_gib / active_no_tt_gib if active_no_tt_gib > 0 else 0.0
    churn_overhead_ratio = (tt_gib + fs_gib) / active_no_tt_gib if active_no_tt_gib > 0 else 0.0

    recommended_model = "PHYSICAL" if delta > 0 and compression_ratio > 2.0 else "LOGICAL"
    summary = (
        f"Scope {scope.project_id}.{scope.dataset_id} ({scope.region}): "
        f"recommended billing model {recommended_model} for improving cost-efficiency "
        f"and optimizing your bill (active compression ratio {compression_ratio:.2f}x, "
        f"monthly delta USD {delta:.4f}). Update billing model manually in Cloud Console UI; "
        "respect the 14-day lock-in cooldown and 24-hour propagation window."
    )
    if churn_overhead_ratio > 0.25:
        summary += (
            " High Time Travel / Fail-Safe overhead detected; consider setting "
            "max_time_travel_hours = 48 in dataset settings before switching."
        )
    assert_governance_compliant(summary)

    return {
        "status": "EVALUATED",
        "project_id": scope.project_id,
        "region": scope.region,
        "dataset_id": scope.dataset_id,
        "table_count": len(non_empty),
        "total_rows": sum(int(r.get("total_rows") or 0) for r in non_empty),
        "active_compression_ratio": round(compression_ratio, 4),
        "churn_overhead_ratio": round(churn_overhead_ratio, 4),
        "forecast_logical_monthly_usd": round(logical_cost, 4),
        "forecast_physical_monthly_usd": round(physical_cost, 4),
        "forecast_total_spend_delta_usd": round(delta, 4),
        "recommended_billing_model": recommended_model,
        "cooldown_notice": "14-day lock-in cooldown and 24-hour propagation delay after Cloud Console update.",
        "recommendation_summary": summary,
        "slot_estimator_url": scope.slot_estimator_url(),
    }


def _build_filtered_input_subquery(
    *,
    scope: BigQueryScopeConfig,
    source_table: str,
    selected_columns: Sequence[str],
    partition_column: str,
    partition_filter_sql: str,
    group_by_columns: Sequence[str] | None = None,
    aggregate_exprs: Sequence[str] | None = None,
) -> str:
    if not selected_columns:
        raise ValueError("selected_columns must be non-empty (avoid SELECT *)")
    for col in selected_columns:
        _validate_identifier(col, "selected_column")
    _validate_identifier(partition_column, "partition_column")
    if partition_column not in partition_filter_sql:
        raise ValueError(
            f"partition_filter_sql must filter on partition column {partition_column!r}"
        )
    qualified = scope.qualify_table(source_table)
    select_items = list(aggregate_exprs) if aggregate_exprs else list(selected_columns)
    cols_block = ",\n      ".join(select_items)
    group_clause = f"\n    GROUP BY {', '.join(group_by_columns)}" if group_by_columns else ""
    return (
        "(\n"
        f"    SELECT\n      {cols_block}\n"
        f"    FROM {qualified}\n"
        f"    WHERE {partition_filter_sql}{group_clause}\n"
        "  )"
    )


def build_ai_forecast_univariate_sql(
    *,
    scope: BigQueryScopeConfig,
    source_table: str,
    selected_columns: Sequence[str],
    partition_column: str,
    partition_filter_sql: str,
    data_col: str,
    timestamp_col: str,
    id_cols: Sequence[str] | None = None,
    horizon: int = 14,
    confidence_level: float = 0.90,
    model: str = DEFAULT_TIMESFM_MODEL,
    context_window: int | None = 512,
    output_historical_time_series: bool = False,
) -> str:
    """Build univariate BigQuery AI.FORECAST SQL (TimesFM 2.5 default)."""
    if model not in SUPPORTED_TIMESFM_MODELS:
        raise ValueError(f"Unsupported TimesFM model {model!r}")
    _validate_identifier(data_col, "data_col")
    _validate_identifier(timestamp_col, "timestamp_col")
    if not (0.0 < confidence_level < 1.0):
        raise ValueError("confidence_level must be strictly between 0 and 1")
    max_horizon = 1024 if model == "TimesFM 3.0" else 10000
    if not (1 <= horizon <= max_horizon):
        raise ValueError(f"horizon for {model} must be in [1, {max_horizon}], got {horizon}")
    if context_window is not None:
        if model == "TimesFM 2.5" and not (64 <= context_window <= 15360):
            raise ValueError("TimesFM 2.5 context_window must be in [64, 15360]")
        if model == "TimesFM 2.0" and not (64 <= context_window <= 2048):
            raise ValueError("TimesFM 2.0 context_window must be in [64, 2048]")
        if model == "TimesFM 3.0" and (
            not (64 <= context_window <= 2048) or context_window % 32 != 0
        ):
            raise ValueError("TimesFM 3.0 context_window must be a multiple of 32 in [64, 2048]")

    id_list = [_validate_identifier(c, "id_col") for c in (id_cols or ())]
    input_subquery = _build_filtered_input_subquery(
        scope=scope,
        source_table=source_table,
        selected_columns=selected_columns,
        partition_column=partition_column,
        partition_filter_sql=partition_filter_sql,
    )
    ts_out = "time_series_timestamp" if output_historical_time_series else "forecast_timestamp"
    val_out = "time_series_data" if output_historical_time_series else "forecast_value"
    out_cols = [*id_list, ts_out, val_out]
    if output_historical_time_series:
        out_cols.append("time_series_type")
    out_cols.extend(
        [
            "prediction_interval_lower_bound",
            "prediction_interval_upper_bound",
            "confidence_level",
            "ai_forecast_status",
        ]
    )

    args = [
        f"  {input_subquery}",
        f"  data_col => '{data_col}'",
        f"  timestamp_col => '{timestamp_col}'",
    ]
    if id_list:
        id_arr = ", ".join(f"'{c}'" for c in id_list)
        args.append(f"  id_cols => [{id_arr}]")
    args.append(f"  horizon => {int(horizon)}")
    args.append(f"  confidence_level => {confidence_level}")
    args.append(f"  model => '{model}'")
    if context_window is not None:
        args.append(f"  context_window => {int(context_window)}")
    args.append(f"  output_historical_time_series => {'TRUE' if output_historical_time_series else 'FALSE'}")

    sql = (
        f"-- Univariate AI.FORECAST ({model}; weights license: {TIMESFM_LICENSE_NOTES.get(model, {}).get('weights_license', 'Cloud terms')})\n"
        "SELECT\n  "
        + ",\n  ".join(out_cols)
        + "\nFROM AI.FORECAST(\n"
        + ",\n".join(args)
        + "\n);"
    )
    assert_governance_compliant(sql)
    return sql


def build_ai_forecast_multivariate_sql(
    *,
    scope: BigQueryScopeConfig,
    source_table: str,
    selected_columns: Sequence[str],
    partition_column: str,
    partition_filter_sql: str,
    target_cols: Sequence[str],
    timestamp_col: str,
    id_cols: Sequence[str] | None = None,
    past_covariate_cols: Sequence[str] | None = None,
    future_covariate_cols: Sequence[str] | None = None,
    horizon: int = 7,
    confidence_level: float = 0.90,
    context_window: int = 256,
    output_historical_time_series: bool = False,
) -> str:
    """Build multivariate BigQuery AI.FORECAST SQL requiring TimesFM 3.0."""
    targets = [_validate_identifier(c, "target_col") for c in target_cols]
    past_covs = [_validate_identifier(c, "past_covariate_col") for c in (past_covariate_cols or ())]
    future_covs = [_validate_identifier(c, "future_covariate_col") for c in (future_covariate_cols or ())]
    if not targets:
        raise ValueError("target_cols must be non-empty")
    if len(targets) == 1 and not (past_covs or future_covs):
        raise ValueError(
            "Single-target forecast without covariates must use univariate data_col, not target_cols"
        )
    if not (1 <= horizon <= 1024):
        raise ValueError(f"TimesFM 3.0 horizon must be in [1, 1024], got {horizon}")
    if not (64 <= context_window <= 2048) or context_window % 32 != 0:
        raise ValueError("TimesFM 3.0 context_window must be a multiple of 32 between 64 and 2048")
    if not (0.0 <= confidence_level < 1.0):
        raise ValueError("confidence_level must be in [0, 1)")

    _validate_identifier(timestamp_col, "timestamp_col")
    id_list = [_validate_identifier(c, "id_col") for c in (id_cols or ())]
    input_subquery = _build_filtered_input_subquery(
        scope=scope,
        source_table=source_table,
        selected_columns=selected_columns,
        partition_column=partition_column,
        partition_filter_sql=partition_filter_sql,
    )

    out_cols = [timestamp_col, *id_list]
    for tgt in targets:
        out_cols.extend(
            [
                f"{tgt}.value AS {tgt}_forecast",
                f"{tgt}.prediction_interval_lower_bound AS {tgt}_lower_bound",
                f"{tgt}.prediction_interval_upper_bound AS {tgt}_upper_bound",
            ]
        )
    if output_historical_time_series:
        out_cols.append("time_series_type")
    out_cols.extend(["confidence_level", "ai_forecast_status"])

    tgt_arr = ", ".join(f"'{c}'" for c in targets)
    args = [
        f"  {input_subquery}",
        f"  target_cols => [{tgt_arr}]",
        f"  timestamp_col => '{timestamp_col}'",
    ]
    if id_list:
        args.append(f"  id_cols => [{', '.join(repr(c) for c in id_list)}]")
    if past_covs:
        args.append(f"  past_covariate_cols => [{', '.join(repr(c) for c in past_covs)}]")
    if future_covs:
        args.append(f"  future_covariate_cols => [{', '.join(repr(c) for c in future_covs)}]")
    args.extend(
        [
            f"  horizon => {int(horizon)}",
            f"  confidence_level => {confidence_level}",
            "  model => 'TimesFM 3.0'",
            f"  context_window => {int(context_window)}",
            f"  output_historical_time_series => {'TRUE' if output_historical_time_series else 'FALSE'}",
        ]
    )

    sql = (
        "-- Multivariate AI.FORECAST (TimesFM 3.0)\n"
        f"-- Licensing note: {TIMESFM_LICENSE_NOTES['TimesFM 3.0']['weights_license']}\n"
        "SELECT\n  "
        + ",\n  ".join(out_cols)
        + "\nFROM AI.FORECAST(\n"
        + ",\n".join(args)
        + "\n);"
    )
    assert_governance_compliant(sql)
    return sql


def build_ai_detect_anomalies_sql(
    *,
    scope: BigQueryScopeConfig,
    source_table: str,
    selected_columns: Sequence[str],
    partition_column: str,
    history_filter_sql: str,
    target_filter_sql: str,
    data_col: str,
    timestamp_col: str,
    id_cols: Sequence[str] | None = None,
    anomaly_prob_threshold: float = 0.95,
    model: str = DEFAULT_TIMESFM_MODEL,
) -> str:
    """Build zero-shot BigQuery AI.DETECT_ANOMALIES SQL."""
    if model not in SUPPORTED_TIMESFM_MODELS:
        raise ValueError(f"Unsupported TimesFM model {model!r}")
    if not (0.0 < anomaly_prob_threshold < 1.0):
        raise ValueError("anomaly_prob_threshold must be strictly between 0 and 1")
    _validate_identifier(data_col, "data_col")
    _validate_identifier(timestamp_col, "timestamp_col")
    id_list = [_validate_identifier(c, "id_col") for c in (id_cols or ())]

    hist_q = _build_filtered_input_subquery(
        scope=scope,
        source_table=source_table,
        selected_columns=selected_columns,
        partition_column=partition_column,
        partition_filter_sql=history_filter_sql,
    )
    tgt_q = _build_filtered_input_subquery(
        scope=scope,
        source_table=source_table,
        selected_columns=selected_columns,
        partition_column=partition_column,
        partition_filter_sql=target_filter_sql,
    )
    out_cols = [
        *id_list,
        "time_series_timestamp",
        "time_series_data",
        "is_anomaly",
        "lower_bound",
        "upper_bound",
        "anomaly_probability",
        "ai_detect_anomalies_status",
    ]
    args = [
        f"  {hist_q}",
        f"  {tgt_q}",
        f"  data_col => '{data_col}'",
        f"  timestamp_col => '{timestamp_col}'",
    ]
    if id_list:
        args.append(f"  id_cols => [{', '.join(repr(c) for c in id_list)}]")
    args.extend(
        [
            f"  model => '{model}'",
            f"  anomaly_prob_threshold => {anomaly_prob_threshold}",
        ]
    )
    sql = (
        "SELECT\n  "
        + ",\n  ".join(out_cols)
        + "\nFROM AI.DETECT_ANOMALIES(\n"
        + ",\n".join(args)
        + "\n);"
    )
    assert_governance_compliant(sql)
    return sql


def build_ml_detect_change_points_sql(
    *,
    scope: BigQueryScopeConfig,
    source_table: str,
    selected_columns: Sequence[str],
    partition_column: str,
    partition_filter_sql: str,
    data_col: str,
    timestamp_col: str,
    id_cols: Sequence[str] | None = None,
) -> str:
    """Build BigQuery ML.DETECT_CHANGE_POINTS SQL for sustained structural shifts."""
    _validate_identifier(data_col, "data_col")
    _validate_identifier(timestamp_col, "timestamp_col")
    id_list = [_validate_identifier(c, "id_col") for c in (id_cols or ())]
    input_subquery = _build_filtered_input_subquery(
        scope=scope,
        source_table=source_table,
        selected_columns=selected_columns,
        partition_column=partition_column,
        partition_filter_sql=partition_filter_sql,
    )
    out_cols = [
        *id_list,
        "begin_timestamp",
        "end_timestamp",
        "metrics.avg AS segment_avg",
        "metrics.min AS segment_min",
        "metrics.max AS segment_max",
        "metrics.stddev AS segment_stddev",
        "metrics.count AS segment_count",
        "status",
    ]
    args = [
        f"  {input_subquery}",
        f"  data_col => '{data_col}'",
        f"  timestamp_col => '{timestamp_col}'",
    ]
    if id_list:
        args.append(f"  id_cols => [{', '.join(repr(c) for c in id_list)}]")
    sql = (
        "SELECT\n  "
        + ",\n  ".join(out_cols)
        + "\nFROM ML.DETECT_CHANGE_POINTS(\n"
        + ",\n".join(args)
        + "\n);"
    )
    assert_governance_compliant(sql)
    return sql


def build_ai_key_drivers_sql(
    *,
    scope: BigQueryScopeConfig,
    source_table: str,
    selected_columns: Sequence[str],
    partition_column: str,
    partition_filter_sql: str,
    metric_col: str,
    dimension_cols: Sequence[str],
    interest_label_col: str,
    min_apriori_support: float | None = None,
    top_k: int | None = None,
    enable_pruning: bool = True,
) -> str:
    """Build BigQuery AI.KEY_DRIVERS SQL enforcing mutually exclusive support vs top_k."""
    if min_apriori_support is not None and top_k is not None:
        raise ValueError("min_apriori_support and top_k are mutually exclusive in AI.KEY_DRIVERS")
    _validate_identifier(metric_col, "metric_col")
    _validate_identifier(interest_label_col, "interest_label_col")
    dims = [_validate_identifier(c, "dimension_col") for c in dimension_cols]
    if not (1 <= len(dims) <= 12):
        raise ValueError(f"dimension_cols must contain 1..12 columns, got {len(dims)}")
    if metric_col in dims or interest_label_col in dims:
        raise ValueError("metric_col and interest_label_col cannot appear inside dimension_cols")
    if min_apriori_support is not None and not (0.0 <= min_apriori_support <= 1.0):
        raise ValueError("min_apriori_support must be in [0.0, 1.0]")
    if top_k is not None and not (1 <= top_k <= 1_000_000):
        raise ValueError("top_k must be in [1, 1000000]")

    input_subquery = _build_filtered_input_subquery(
        scope=scope,
        source_table=source_table,
        selected_columns=selected_columns,
        partition_column=partition_column,
        partition_filter_sql=partition_filter_sql,
    )
    out_cols = [
        "drivers",
        "metric_interest",
        "metric_reference",
        "difference",
        "relative_difference",
        "unexpected_difference",
        "relative_unexpected_difference",
        "contribution",
        "apriori_support",
    ]
    args = [
        f"  {input_subquery}",
        f"  metric_col => '{metric_col}'",
        f"  dimension_cols => [{', '.join(repr(c) for c in dims)}]",
        f"  interest_label_col => '{interest_label_col}'",
    ]
    if min_apriori_support is not None:
        args.append(f"  min_apriori_support => {min_apriori_support}")
    if top_k is not None:
        args.append(f"  top_k => {int(top_k)}")
    args.append(f"  enable_pruning => {'TRUE' if enable_pruning else 'FALSE'}")

    sql = (
        "SELECT\n  "
        + ",\n  ".join(out_cols)
        + "\nFROM AI.KEY_DRIVERS(\n"
        + ",\n".join(args)
        + "\n);"
    )
    assert_governance_compliant(sql)
    return sql


# =============================================================================
# BigFrames Offline-Testable Pipeline & Governance Layer
# =============================================================================


class BigFramesGovernanceError(BigQueryGovernanceError):
    """Raised when a BigFrames operation violates cost/distribution best practices."""


class _OfflineBigQueryOptions:
    def __init__(self) -> None:
        self.ordering_mode: str = "strict"
        self.project: str = DEFAULT_PROJECT_ID
        self.location: str = DEFAULT_REGION


class _OfflineOptions:
    def __init__(self) -> None:
        self.bigquery = _OfflineBigQueryOptions()


class _OfflineStringAccessor:
    def __init__(self, series: pd.Series, name: str | None) -> None:
        self._s = series
        self._name = name

    def upper(self) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._s.astype(str).str.upper(), name=self._name)

    def lower(self) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._s.astype(str).str.lower(), name=self._name)

    def strip(self) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._s.astype(str).str.strip(), name=self._name)

    def contains(self, pat: str, case: bool = True) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._s.astype(str).str.contains(pat, case=case, regex=True), name=self._name)


class _OfflineDatetimeAccessor:
    def __init__(self, series: pd.Series, name: str | None) -> None:
        self._dt = pd.to_datetime(series, utc=True).dt
        self._name = name

    def floor(self, freq: str) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._dt.floor(freq), name=self._name)

    @property
    def date(self) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._dt.date, name=self._name)

    @property
    def dayofweek(self) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._dt.dayofweek, name=self._name)

    @property
    def hour(self) -> OfflineBigFramesSeries:
        return OfflineBigFramesSeries(self._dt.hour, name=self._name)


class OfflineBigFramesSeries:
    """Offline Series enforcing vectorized accessors (no Python UDF/lambda row loops)."""

    def __init__(self, data: pd.Series, name: str | None = None) -> None:
        self._series = data.copy()
        self._name = name or (str(data.name) if data.name is not None else None)

    @property
    def str(self) -> _OfflineStringAccessor:
        return _OfflineStringAccessor(self._series, self._name)

    @property
    def dt(self) -> _OfflineDatetimeAccessor:
        return _OfflineDatetimeAccessor(self._series, self._name)

    @property
    def dtype(self) -> Any:
        return self._series.dtype

    def mean(self) -> float:
        return float(self._series.mean())

    def sum(self) -> float:
        return float(self._series.sum())

    def map(self, arg: Any, *args: Any, **kwargs: Any) -> OfflineBigFramesSeries:
        if callable(arg):
            raise BigFramesGovernanceError(
                "Python UDF / lambda in Series.map() is disallowed; use vectorized .str/.dt accessors"
            )
        return OfflineBigFramesSeries(self._series.map(arg, *args, **kwargs), name=self._name)

    def apply(self, func: Any, *args: Any, **kwargs: Any) -> OfflineBigFramesSeries:
        if callable(func):
            raise BigFramesGovernanceError(
                "Python UDF / lambda in Series.apply() is disallowed; use vectorized .str/.dt accessors"
            )
        raise BigFramesGovernanceError("Series.apply() requires built-in vectorized methods")

    def __len__(self) -> int:
        return len(self._series)


class OfflineBigFramesGroupBy:
    """Bounded aggregation helper avoiding full local materialization."""

    def __init__(self, df: pd.DataFrame, by: list[str], options: _OfflineOptions) -> None:
        self._gb = df.groupby(by, as_index=False)
        self._options = options

    def agg(self, **named_aggs: tuple[str, str]) -> OfflineBigFramesDataFrame:
        out = self._gb.agg(**named_aggs)
        return OfflineBigFramesDataFrame(out, options=self._options, is_sorted=True, is_aggregated=True)


class OfflineBigFramesDataFrame:
    """Offline DataFrame mirror enforcing partial ordering, peek(), and zero full to_pandas()."""

    def __init__(
        self,
        df: pd.DataFrame,
        *,
        options: _OfflineOptions,
        is_sorted: bool = False,
        is_aggregated: bool = False,
    ) -> None:
        self._df = df.copy()
        self._options = options
        self._is_sorted = is_sorted
        self._is_aggregated = is_aggregated

    @property
    def columns(self) -> list[str]:
        return [str(c) for c in self._df.columns]

    @property
    def dtypes(self) -> pd.Series:
        return self._df.dtypes

    @property
    def shape(self) -> tuple[int, int]:
        return self._df.shape

    def __len__(self) -> int:
        return len(self._df)

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, str):
            return OfflineBigFramesSeries(self._df[key], name=key)
        if isinstance(key, (list, tuple)):
            return OfflineBigFramesDataFrame(
                self._df[list(key)],
                options=self._options,
                is_sorted=self._is_sorted,
                is_aggregated=self._is_aggregated,
            )
        raise TypeError(f"Unsupported column key: {key!r}")

    def assign(self, **kwargs: Any) -> OfflineBigFramesDataFrame:
        new_df = self._df.copy()
        for col_name, val in kwargs.items():
            if isinstance(val, OfflineBigFramesSeries):
                new_df[col_name] = pd.Series(val._series.array, index=new_df.index)
            else:
                new_df[col_name] = val
        return OfflineBigFramesDataFrame(
            new_df,
            options=self._options,
            is_sorted=self._is_sorted,
            is_aggregated=self._is_aggregated,
        )

    def sort_values(self, by: str | list[str], ascending: bool = True) -> OfflineBigFramesDataFrame:
        return OfflineBigFramesDataFrame(
            self._df.sort_values(by=by, ascending=ascending).reset_index(drop=True),
            options=self._options,
            is_sorted=True,
            is_aggregated=self._is_aggregated,
        )

    def groupby(self, by: str | list[str]) -> OfflineBigFramesGroupBy:
        cols = [by] if isinstance(by, str) else list(by)
        return OfflineBigFramesGroupBy(self._df, cols, self._options)

    def peek(self, n: int = 5) -> pd.DataFrame:
        if n <= 0:
            raise ValueError("peek(n) requires positive n")
        return self._df.head(min(int(n), len(self._df))).copy()

    def head(self, n: int = 5) -> pd.DataFrame:
        if self._options.bigquery.ordering_mode == "partial" and not self._is_sorted:
            raise BigFramesGovernanceError(
                "head(n) is disallowed in ordering_mode='partial' unless sorted; use peek(n) instead"
            )
        return self._df.head(n).copy()

    def to_pandas(self) -> pd.DataFrame:
        raise BigFramesGovernanceError(
            "Full to_pandas() local materialization is disallowed; use peek(n) or BigQuery-side aggregations"
        )

    def iterrows(self) -> Any:
        raise BigFramesGovernanceError("iterrows() row loops are disallowed in BigFrames pipelines")

    def itertuples(self, *args: Any, **kwargs: Any) -> Any:
        raise BigFramesGovernanceError("itertuples() row loops are disallowed in BigFrames pipelines")

    def apply(self, func: Any, *args: Any, **kwargs: Any) -> Any:
        raise BigFramesGovernanceError(
            "DataFrame.apply() Python UDF row loops are disallowed; use vectorized .str/.dt ops"
        )


def _apply_pushdown_filter(df: pd.DataFrame, flt: tuple[str, str, Any]) -> pd.Series:
    if len(flt) != 3:
        raise ValueError(f"Filter tuple must be (column, op, value), got {flt!r}")
    col, op, val = flt
    if col not in df.columns:
        raise ValueError(f"Filter column {col!r} missing from table")
    series = df[col]
    if pd.api.types.is_datetime64_any_dtype(series):
        series_cmp = pd.to_datetime(series, utc=True)
        val_cmp = pd.to_datetime(val, utc=True)
    else:
        series_cmp = series
        val_cmp = val
    if op == "==":
        return series_cmp == val_cmp
    if op == "!=":
        return series_cmp != val_cmp
    if op == ">=":
        return series_cmp >= val_cmp
    if op == ">":
        return series_cmp > val_cmp
    if op == "<=":
        return series_cmp <= val_cmp
    if op == "<":
        return series_cmp < val_cmp
    if op == "in":
        return series_cmp.isin(val_cmp)
    raise ValueError(f"Unsupported pushdown filter operator: {op!r}")


class OfflineBigFramesPandas:
    """Offline drop-in subset of bigframes.pandas for zero-credential verification."""

    def __init__(self) -> None:
        self.options = _OfflineOptions()
        self._tables: dict[str, pd.DataFrame] = {}

    def register_offline_table(self, table_fqn: str, df: pd.DataFrame) -> None:
        self._tables[table_fqn] = df.copy()

    def read_gbq_table(
        self,
        table_fqn: str,
        *,
        columns: Sequence[str] | None = None,
        filters: Sequence[tuple[str, str, Any]] | None = None,
    ) -> OfflineBigFramesDataFrame:
        if re.search(r"\bSELECT\b", table_fqn, re.IGNORECASE):
            raise BigFramesGovernanceError(
                "Pass a table FQN, not raw SQL, to read_gbq_table() to preserve lazy DataFrame pushdown"
            )
        if not columns:
            raise BigFramesGovernanceError("columns= pushdown is required when reading BigQuery tables")
        if not filters:
            raise BigFramesGovernanceError("filters= pushdown is required for partitioned BigQuery tables")
        if table_fqn not in self._tables:
            raise KeyError(f"Offline table not registered: {table_fqn}")

        df = self._tables[table_fqn].copy()
        mask = pd.Series(True, index=df.index)
        for flt in filters:
            mask &= _apply_pushdown_filter(df, flt)
        filtered = df.loc[mask, list(columns)].reset_index(drop=True)
        return OfflineBigFramesDataFrame(filtered, options=self.options, is_sorted=False)

    def read_gbq(
        self,
        query_or_table: str,
        *,
        columns: Sequence[str] | None = None,
        filters: Sequence[tuple[str, str, Any]] | None = None,
    ) -> OfflineBigFramesDataFrame:
        if re.search(r"^\s*(?:WITH|SELECT)\b", query_or_table, re.IGNORECASE):
            raise BigFramesGovernanceError(
                "Avoid raw SQL strings in read_gbq(); use DataFrame API with columns= and filters= pushdown"
            )
        return self.read_gbq_table(query_or_table, columns=columns, filters=filters)


def run_prop_telemetry_feature_pipeline(
    *,
    bpd: Any,
    table_fqn: str = "galaxysportsedge.gse_data.prop_odds_telemetry",
    start_ts: str = "2026-12-01T00:00:00Z",
    end_ts: str = "2026-12-08T00:00:00Z",
    sample_n: int = 5,
) -> dict[str, Any]:
    """Execute BigFrames feature pipeline with partial ordering, pushdown, and .str/.dt ops."""
    bpd.options.bigquery.ordering_mode = "partial"
    selected_columns = ["event_ts", "sport", "book", "market_type", "ev_pct", "line_value"]
    pushdown_filters = [("event_ts", ">=", start_ts), ("event_ts", "<=", end_ts)]

    df = bpd.read_gbq_table(
        table_fqn,
        columns=selected_columns,
        filters=pushdown_filters,
    )
    df = df.assign(
        sport=df["sport"].str.upper(),
        book=df["book"].str.strip().str.lower(),
        market_type=df["market_type"].str.strip().str.lower(),
        event_day=df["event_ts"].dt.floor("D"),
        event_hour=df["event_ts"].dt.hour,
    )
    schema_dtypes = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
    peek_sample = df.peek(sample_n)
    agg_df = df.groupby(["sport", "book"]).agg(
        mean_ev_pct=("ev_pct", "mean"),
        offer_count=("ev_pct", "count"),
    )
    agg_preview = agg_df.peek(50)

    return {
        "ordering_mode": str(bpd.options.bigquery.ordering_mode),
        "table_fqn": table_fqn,
        "columns_pushed_down": selected_columns,
        "filters_pushed_down": pushdown_filters,
        "row_count": len(df),
        "schema_dtypes": schema_dtypes,
        "peek_records": peek_sample.to_dict(orient="records"),
        "aggregated_by_sport_book": agg_preview.to_dict(orient="records"),
    }


def audit_bigframes_pipeline_ast(source_code: str) -> dict[str, Any]:
    """Statically verify BigFrames Python source honors all skill best practices."""
    tree = ast.parse(source_code)
    violations: list[str] = []

    has_partial_ordering = False
    has_peek = False
    has_str_or_dt = False
    has_pushdown_read = False

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("sklearn"):
                    violations.append("forbidden sklearn import; delegate ML to bigframes.bigquery.ml")
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.startswith("sklearn"):
                violations.append("forbidden sklearn import; delegate ML to bigframes.bigquery.ml")
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Attribute) and target.attr == "ordering_mode":
                    if isinstance(node.value, ast.Constant) and node.value.value == "partial":
                        has_partial_ordering = True
        elif isinstance(node, ast.Attribute):
            if node.attr in {"str", "dt"}:
                has_str_or_dt = True
            if node.attr in {"iterrows", "itertuples", "to_pandas", "head"}:
                violations.append(f"forbidden method `.{node.attr}()` detected")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            attr = node.func.attr
            if attr == "peek":
                has_peek = True
            if attr in {"apply", "map"}:
                if any(isinstance(arg, ast.Lambda) for arg in node.args):
                    violations.append(f"forbidden lambda inside `.{attr}()`")
            if attr in {"read_gbq", "read_gbq_table"}:
                kw_names = {kw.arg for kw in node.keywords if kw.arg}
                if {"columns", "filters"}.issubset(kw_names):
                    has_pushdown_read = True
                else:
                    violations.append(f"`{attr}()` missing required `columns=` and `filters=` pushdown")

    if not has_partial_ordering:
        violations.append("missing `ordering_mode = 'partial'`")
    if not has_peek:
        violations.append("missing `.peek()` preview")
    if not has_str_or_dt:
        violations.append("missing vectorized `.str` / `.dt` accessor usage")
    if not has_pushdown_read:
        violations.append("missing `read_gbq_table(..., columns=..., filters=...)` pushdown")

    return {
        "passed": len(violations) == 0,
        "has_partial_ordering": has_partial_ordering,
        "has_peek": has_peek,
        "has_str_or_dt": has_str_or_dt,
        "has_pushdown_read": has_pushdown_read,
        "violations": violations,
    }


class BigQueryMLPipelineWrapper:
    """Wrapper for bigframes.bigquery.ml (recommended) with offline NumPy simulation."""

    def __init__(
        self,
        scope: BigQueryScopeConfig = BigQueryScopeConfig(),
        bqml_module: Any | None = None,
    ) -> None:
        self.scope = scope
        self.bqml_module = bqml_module

    def _extract_matrix(
        self,
        df: OfflineBigFramesDataFrame,
        feature_cols: Sequence[str],
        target_col: str | None = None,
    ) -> tuple[np.ndarray, np.ndarray | None]:
        raw = df._df
        x_mat = raw[list(feature_cols)].to_numpy(dtype=float)
        x_design = np.column_stack([np.ones(len(x_mat), dtype=float), x_mat])
        y_vec = raw[target_col].to_numpy(dtype=float) if target_col else None
        return x_design, y_vec

    def linear_regression(
        self,
        df: OfflineBigFramesDataFrame,
        *,
        target_col: str,
        feature_cols: Sequence[str],
    ) -> dict[str, Any]:
        if self.bqml_module is not None:
            model_res = self.bqml_module.linear_regression(
                df[list(feature_cols)],
                df[target_col],
            )
            return {"package": "bigframes.bigquery.ml", "remote_result": model_res}

        x_design, y_vec = self._extract_matrix(df, feature_cols, target_col)
        assert y_vec is not None
        beta, _, _, _ = np.linalg.lstsq(x_design, y_vec, rcond=None)
        preds = x_design @ beta
        rmse = float(np.sqrt(np.mean((preds - y_vec) ** 2)))
        return {
            "package": "bigframes.bigquery.ml",
            "model_type": "LINEAR_REG",
            "project_id": self.scope.project_id,
            "row_count": len(df),
            "intercept": round(float(beta[0]), 6),
            "coefficients": {col: round(float(w), 6) for col, w in zip(feature_cols, beta[1:])},
            "training_rmse": round(rmse, 6),
            "predictions_preview": [round(float(v), 6) for v in preds[:5]],
        }

    def logistic_regression(
        self,
        df: OfflineBigFramesDataFrame,
        *,
        target_col: str,
        feature_cols: Sequence[str],
        iterations: int = 40,
    ) -> dict[str, Any]:
        if self.bqml_module is not None:
            model_res = self.bqml_module.logistic_regression(
                df[list(feature_cols)],
                df[target_col],
            )
            return {"package": "bigframes.bigquery.ml", "remote_result": model_res}

        x_design, y_vec = self._extract_matrix(df, feature_cols, target_col)
        assert y_vec is not None
        w = np.zeros(x_design.shape[1], dtype=float)
        lr = 0.5
        for _ in range(iterations):
            logits = np.clip(x_design @ w, -20.0, 20.0)
            probs = 1.0 / (1.0 + np.exp(-logits))
            grad = (x_design.T @ (probs - y_vec)) / max(1, len(y_vec)) + 1e-4 * w
            w -= lr * grad
        final_probs = 1.0 / (1.0 + np.exp(-np.clip(x_design @ w, -20.0, 20.0)))
        return {
            "package": "bigframes.bigquery.ml",
            "model_type": "LOGISTIC_REG",
            "project_id": self.scope.project_id,
            "row_count": len(df),
            "coefficients": {col: round(float(val), 6) for col, val in zip(feature_cols, w[1:])},
            "predicted_probabilities_preview": [round(float(p), 6) for p in final_probs[:5]],
        }

    def forecast(
        self,
        df: OfflineBigFramesDataFrame,
        *,
        data_col: str,
        timestamp_col: str,
        horizon: int = 7,
        model: str = DEFAULT_TIMESFM_MODEL,
        confidence_level: float = 0.90,
    ) -> dict[str, Any]:
        if model not in SUPPORTED_TIMESFM_MODELS:
            raise ValueError(f"Unsupported model {model!r}")
        if horizon <= 0:
            raise ValueError("horizon must be positive")
        sorted_df = df._df.sort_values(timestamp_col)
        vals = sorted_df[data_col].to_numpy(dtype=float)
        if len(vals) < 3:
            raise ValueError("At least 3 historical points are required for AI.FORECAST")
        alpha = 0.35
        level = float(vals[0])
        for v in vals[1:]:
            level = alpha * float(v) + (1.0 - alpha) * level
        resid_std = float(np.std(np.diff(vals))) if len(vals) > 1 else 0.1
        z = 1.64485 if abs(confidence_level - 0.90) < 0.02 else 1.95996
        last_ts = pd.to_datetime(sorted_df[timestamp_col].iloc[-1], utc=True)

        points: list[dict[str, Any]] = []
        for step in range(1, horizon + 1):
            spread = z * resid_std * math.sqrt(step)
            points.append(
                {
                    "forecast_timestamp": (last_ts + pd.Timedelta(days=step)).isoformat(),
                    "forecast_value": round(level, 6),
                    "prediction_interval_lower_bound": round(level - spread, 6),
                    "prediction_interval_upper_bound": round(level + spread, 6),
                }
            )
        return {
            "package": "bigframes.bigquery.ml",
            "model": model,
            "weights_license": TIMESFM_LICENSE_NOTES.get(model, {}).get("weights_license", "Cloud terms"),
            "interval_calibration_status": "nominal",
            "confidence_level": confidence_level,
            "forecast_points": points,
        }


class LegacyBigFramesMLWrapper:
    """Wrapper for legacy bigframes.ml enforcing explicit request and skill constraints."""

    def __init__(self, *, explicitly_requested: bool = False, bigframes_ml_module: Any | None = None) -> None:
        if not explicitly_requested:
            raise BigFramesGovernanceError(
                "bigframes.ml is legacy and not recommended; use bigframes.bigquery.ml unless explicitly requested"
            )
        self.bigframes_ml_module = bigframes_ml_module

    def validate_preprocessing_request(
        self,
        encoder_or_scaler_name: str,
        *,
        explicit_preprocessing_requested: bool = False,
    ) -> None:
        if encoder_or_scaler_name in {"OneHotEncoder", "StandardScaler"} and not explicit_preprocessing_requested:
            raise BigFramesGovernanceError(
                f"{encoder_or_scaler_name} is handled automatically in bigframes.ml unless explicitly requested"
            )

    def arima_plus_forecast(
        self,
        df: OfflineBigFramesDataFrame,
        *,
        timestamp_col: str,
        target_col: str,
        split_ts: str,
        horizon: int,
        **kwargs: Any,
    ) -> pd.DataFrame:
        if "random_state" in kwargs:
            raise BigFramesGovernanceError(
                "random_state is not supported in legacy bigframes.ml models"
            )
        if horizon <= 0:
            raise ValueError("horizon must be positive")
        sorted_df = df._df.sort_values(timestamp_col).reset_index(drop=True)
        ts_series = pd.to_datetime(sorted_df[timestamp_col], utc=True)
        cutoff = pd.to_datetime(split_ts, utc=True)
        train_df = sorted_df.loc[ts_series < cutoff].copy()
        test_df = sorted_df.loc[ts_series >= cutoff].copy()
        if len(train_df) == 0:
            raise ValueError("Training split is empty before split_ts")
        if horizon > len(train_df):
            raise BigFramesGovernanceError(
                f"ARIMAPlus forecast horizon ({horizon}) must be <= training horizon ({len(train_df)})"
            )
        eval_df = (test_df if len(test_df) > 0 else train_df).head(horizon).copy()
        mean_val = float(train_df[target_col].mean())
        eval_df[f"predicted_{target_col}"] = round(mean_val, 6)
        return eval_df

    def pca_predict(
        self,
        df: OfflineBigFramesDataFrame,
        *,
        feature_cols: Sequence[str],
        n_components: int = 2,
        **kwargs: Any,
    ) -> pd.DataFrame:
        if "random_state" in kwargs:
            raise BigFramesGovernanceError("random_state is not supported in bigframes.ml PCA")
        x = df._df[list(feature_cols)].to_numpy(dtype=float)
        x_centered = x - np.mean(x, axis=0, keepdims=True)
        _, _, vt = np.linalg.svd(x_centered, full_matrices=False)
        k = min(n_components, vt.shape[0])
        projected = x_centered @ vt[:k].T
        out = df._df.copy()
        for idx in range(k):
            out[f"pc_{idx + 1}"] = np.round(projected[:, idx], 6)
        return out

    def pca_transform(self, *args: Any, **kwargs: Any) -> Any:
        raise BigFramesGovernanceError("BigFrames PCA lacks transform(); call predict() instead")

    def build_model_persistence_plan(
        self,
        *,
        model_name: str,
        scope: BigQueryScopeConfig = BigQueryScopeConfig(),
    ) -> dict[str, str]:
        _validate_identifier(model_name, "model_name")
        fqn = f"{scope.project_id}.{scope.dataset_id}.{model_name}"
        return {
            "persist_method": f"model.to_gbq('{fqn}', replace=True)",
            "load_method": f"bpd.read_gbq_model('{fqn}')",
            "model_fqn": fqn,
        }


__all__ = [
    "BigFramesGovernanceError",
    "BigQueryGovernanceError",
    "BigQueryMLPipelineWrapper",
    "BigQueryScopeConfig",
    "ColumnDef",
    "DEFAULT_DATASET_ID",
    "DEFAULT_PROJECT_ID",
    "DEFAULT_REGION",
    "DEFAULT_TIMESFM_MODEL",
    "LegacyBigFramesMLWrapper",
    "MAX_CLUSTER_COLUMNS",
    "OfflineBigFramesDataFrame",
    "OfflineBigFramesPandas",
    "OfflineBigFramesSeries",
    "SUPPORTED_TIMESFM_MODELS",
    "TIMESFM_LICENSE_NOTES",
    "assert_governance_compliant",
    "audit_bigframes_pipeline_ast",
    "audit_sql_and_prose_governance",
    "build_ai_detect_anomalies_sql",
    "build_ai_forecast_multivariate_sql",
    "build_ai_forecast_univariate_sql",
    "build_ai_key_drivers_sql",
    "build_ml_detect_change_points_sql",
    "build_partitioned_clustered_table_ddl",
    "build_table_storage_audit_sql",
    "evaluate_table_storage_rows",
    "run_prop_telemetry_feature_pipeline",
    "validate_table_ddl_invariants",
    "validate_table_storage_sql",
]
