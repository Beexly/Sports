#!/usr/bin/env python3
"""TDD unit tests for GSE BigQuery optimization, AI/ML SQL, and BigFrames pipelines."""

from __future__ import annotations

import inspect
import re
from pathlib import Path

import pandas as pd
import pytest

from intelligence.warehouse import bigquery_gse_optimization_and_aiml as bq_gse

REPO_ROOT = Path(__file__).resolve().parents[2]
SQL_FILE = REPO_ROOT / "sql" / "bigquery" / "001_gse_partitioned_clustered_ddl_and_aiml.sql"
PY_FILE = REPO_ROOT / "intelligence" / "warehouse" / "bigquery_gse_optimization_and_aiml.py"
DOC_FILE = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-12-07"
    / "bigquery-gse-warehouse-optimization-aiml-2026-12-07.md"
)

FORBIDDEN_COST_HYPHEN = "cost" + "-" + "reduction"
FORBIDDEN_COST_SPACE = "cost" + " " + "reduction"
FORBIDDEN_EXPEND = "reducing" + " " + "expenditure"
FORBIDDEN_RESERVATION_DDL = (
    "CREATE " + "CAPACITY",
    "CREATE " + "RESERVATION",
    "CREATE " + "ASSIGNMENT",
)


def _assert_pure_ascii(text: str, label: str) -> None:
    non_ascii = [(idx, ch, ord(ch)) for idx, ch in enumerate(text) if ord(ch) > 127]
    assert not non_ascii, f"{label} contains non-ASCII characters: {non_ascii[:5]}"


def test_scope_config_defaults_and_concrete_links() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    assert scope.project_id == "galaxysportsedge"
    assert scope.region == "us"
    assert scope.dataset_id == "gse_data"
    assert scope.info_schema_region_dataset == "region-us"
    assert scope.qualify_table("prop_odds_telemetry") == "`galaxysportsedge.gse_data.prop_odds_telemetry`"
    assert (
        scope.qualify_info_schema("TABLE_STORAGE")
        == "`galaxysportsedge`.`region-us`.INFORMATION_SCHEMA.TABLE_STORAGE"
    )
    url = scope.slot_estimator_url()
    assert "project=galaxysportsedge" in url
    assert "region=us" in url
    assert "{" not in url and "}" not in url


def test_scope_config_rejects_unexpanded_placeholders() -> None:
    with pytest.raises(ValueError, match="placeholder"):
        bq_gse.BigQueryScopeConfig(project_id="{project_id}")
    with pytest.raises(ValueError, match="placeholder"):
        bq_gse.BigQueryScopeConfig(region="{region}")


def test_ddl_builder_enforces_day_partitioning_cluster_limit_and_filter() -> None:
    cols = [
        bq_gse.ColumnDef("snapshot_id", "STRING"),
        bq_gse.ColumnDef("event_ts", "TIMESTAMP"),
        bq_gse.ColumnDef("sport", "STRING"),
        bq_gse.ColumnDef("book", "STRING"),
        bq_gse.ColumnDef("market_type", "STRING"),
        bq_gse.ColumnDef("player_id", "STRING"),
        bq_gse.ColumnDef("ev_pct", "FLOAT64"),
    ]
    ddl = bq_gse.build_partitioned_clustered_table_ddl(
        scope=bq_gse.BigQueryScopeConfig(),
        table_name="prop_odds_telemetry",
        columns=cols,
        partition_column="event_ts",
        cluster_columns=["sport", "book", "market_type", "player_id"],
        partition_expiration_days=365,
        description="GSE prop odds telemetry",
    )
    assert "PARTITION BY TIMESTAMP_TRUNC(event_ts, DAY)" in ddl
    assert "CLUSTER BY sport, book, market_type, player_id" in ddl
    assert "require_partition_filter = true" in ddl
    assert "`galaxysportsedge.gse_data.prop_odds_telemetry`" in ddl

    with pytest.raises(ValueError, match="4"):
        bq_gse.build_partitioned_clustered_table_ddl(
            scope=bq_gse.BigQueryScopeConfig(),
            table_name="too_many_clusters",
            columns=cols,
            partition_column="event_ts",
            cluster_columns=["sport", "book", "market_type", "player_id", "snapshot_id"],
        )

    with pytest.raises(ValueError, match="require_partition_filter"):
        bq_gse.build_partitioned_clustered_table_ddl(
            scope=bq_gse.BigQueryScopeConfig(),
            table_name="unfiltered_table",
            columns=cols,
            partition_column="event_ts",
            cluster_columns=["sport"],
            require_partition_filter=False,
        )


def test_table_storage_sql_contains_region_us_and_zero_row_guards() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    sql = bq_gse.build_table_storage_audit_sql(scope=scope)
    assert "`galaxysportsedge`.`region-us`.INFORMATION_SCHEMA.TABLE_STORAGE" in sql
    assert "total_rows > 0" in sql
    assert "NULLIF(" in sql
    audit = bq_gse.validate_table_storage_sql(sql)
    assert audit["passed"] is True


def test_evaluate_table_storage_zero_rows_returns_region_mismatch_warning() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    empty_res = bq_gse.evaluate_table_storage_rows([], scope=scope)
    assert empty_res["status"] == "ZERO_ROWS_CONFIRM_REGION"
    assert "region-us" in empty_res["message"]

    zero_row_res = bq_gse.evaluate_table_storage_rows(
        [{"table_name": "empty_tbl", "total_rows": 0, "active_logical_bytes": 0}],
        scope=scope,
    )
    assert zero_row_res["status"] == "ZERO_ROWS_CONFIRM_REGION"


def test_evaluate_table_storage_recommends_bill_optimization_without_forbidden_terms() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    gib = 1024**3
    rows = [
        {
            "table_schema": "gse_data",
            "table_name": "prop_odds_telemetry",
            "total_rows": 5_000_000,
            "active_logical_bytes": 400 * gib,
            "long_term_logical_bytes": 200 * gib,
            "active_physical_bytes": 100 * gib,
            "time_travel_physical_bytes": 10 * gib,
            "fail_safe_physical_bytes": 10 * gib,
            "long_term_physical_bytes": 40 * gib,
        }
    ]
    res = bq_gse.evaluate_table_storage_rows(rows, scope=scope)
    assert res["status"] == "EVALUATED"
    assert res["recommended_billing_model"] == "PHYSICAL"
    assert res["forecast_total_spend_delta_usd"] > 0.0
    assert res["active_compression_ratio"] > 2.0
    assert "14-day" in res["cooldown_notice"]
    gov = bq_gse.audit_sql_and_prose_governance(res["recommendation_summary"])
    assert gov["passed"] is True


def test_governance_auditor_rejects_forbidden_terms_and_autonomous_reservations() -> None:
    bad_text = f"We guarantee {FORBIDDEN_COST_HYPHEN} via " + "CREATE " + "RESERVATION my_res;"
    gov = bq_gse.audit_sql_and_prose_governance(bad_text)
    assert gov["passed"] is False
    assert any("terminology" in v for v in gov["violations"])
    assert any("reservation" in v for v in gov["violations"])

    bad_space = f"Achieve {FORBIDDEN_COST_SPACE} by running " + "CREATE " + "CAPACITY c1;"
    gov2 = bq_gse.audit_sql_and_prose_governance(bad_space)
    assert gov2["passed"] is False
    assert len(gov2["violations"]) >= 2

    with pytest.raises(bq_gse.BigQueryGovernanceError):
        bq_gse.assert_governance_compliant("Run " + "CREATE " + "ASSIGNMENT a1;")


def test_ai_forecast_univariate_timesfm25_and_multivariate_timesfm30_contracts() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    uni_sql = bq_gse.build_ai_forecast_univariate_sql(
        scope=scope,
        source_table="clv_line_movement_timeseries",
        selected_columns=["observation_ts", "sport", "market_key", "clv_edge"],
        partition_column="observation_ts",
        partition_filter_sql="observation_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 90 DAY)",
        data_col="clv_edge",
        timestamp_col="observation_ts",
        id_cols=["sport", "market_key"],
        horizon=14,
        confidence_level=0.90,
        context_window=512,
    )
    assert "AI.FORECAST(" in uni_sql
    assert "data_col => 'clv_edge'" in uni_sql
    assert "target_cols =>" not in uni_sql
    assert "model => 'TimesFM 2.5'" in uni_sql
    assert "SELECT *" not in uni_sql

    multi_sql = bq_gse.build_ai_forecast_multivariate_sql(
        scope=scope,
        source_table="prop_odds_telemetry",
        selected_columns=["event_ts", "sport", "book", "market_type", "ev_pct", "line_value", "devig_prob"],
        partition_column="event_ts",
        partition_filter_sql="event_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 60 DAY)",
        target_cols=["ev_pct", "line_value"],
        timestamp_col="event_ts",
        id_cols=["sport", "book", "market_type"],
        past_covariate_cols=["devig_prob"],
        horizon=7,
        context_window=256,
    )
    assert "AI.FORECAST(" in multi_sql
    assert "target_cols => ['ev_pct', 'line_value']" in multi_sql
    assert "data_col =>" not in multi_sql
    assert "model => 'TimesFM 3.0'" in multi_sql
    assert "past_covariate_cols => ['devig_prob']" in multi_sql
    assert "ev_pct.value" in multi_sql
    assert "ev_pct.prediction_interval_lower_bound" in multi_sql

    with pytest.raises(ValueError, match="multiple of 32"):
        bq_gse.build_ai_forecast_multivariate_sql(
            scope=scope,
            source_table="prop_odds_telemetry",
            selected_columns=["event_ts", "sport", "ev_pct", "line_value"],
            partition_column="event_ts",
            partition_filter_sql="event_ts >= TIMESTAMP('2026-09-01')",
            target_cols=["ev_pct", "line_value"],
            timestamp_col="event_ts",
            context_window=100,
        )

    assert "Apache-2.0" in bq_gse.TIMESFM_LICENSE_NOTES["TimesFM 2.5"]["weights_license"]
    assert "non-commercial" in bq_gse.TIMESFM_LICENSE_NOTES["TimesFM 3.0"]["weights_license"].lower()


def test_ai_detect_anomalies_change_points_and_key_drivers_sql_builders() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    anom_sql = bq_gse.build_ai_detect_anomalies_sql(
        scope=scope,
        source_table="prop_odds_telemetry",
        selected_columns=["event_ts", "sport", "book", "market_type", "ev_pct"],
        partition_column="event_ts",
        history_filter_sql="event_ts BETWEEN TIMESTAMP('2026-09-01') AND TIMESTAMP('2026-11-30')",
        target_filter_sql="event_ts BETWEEN TIMESTAMP('2026-12-01') AND TIMESTAMP('2026-12-07')",
        data_col="ev_pct",
        timestamp_col="event_ts",
        id_cols=["sport", "book", "market_type"],
        anomaly_prob_threshold=0.95,
    )
    assert "AI.DETECT_ANOMALIES(" in anom_sql
    assert "model => 'TimesFM 2.5'" in anom_sql
    assert "is_anomaly" in anom_sql

    cp_sql = bq_gse.build_ml_detect_change_points_sql(
        scope=scope,
        source_table="sniper_calibration_outcomes",
        selected_columns=["settled_ts", "sport", "market_type", "brier_score"],
        partition_column="settled_ts",
        partition_filter_sql="settled_ts >= TIMESTAMP('2026-09-01')",
        data_col="brier_score",
        timestamp_col="settled_ts",
        id_cols=["sport", "market_type"],
    )
    assert "ML.DETECT_CHANGE_POINTS(" in cp_sql
    assert "begin_timestamp" in cp_sql
    assert "end_timestamp" in cp_sql

    kd_sql = bq_gse.build_ai_key_drivers_sql(
        scope=scope,
        source_table="sniper_calibration_outcomes",
        selected_columns=["settled_ts", "sport", "market_type", "tier", "brier_score", "is_post_turnaround"],
        partition_column="settled_ts",
        partition_filter_sql="settled_ts >= TIMESTAMP('2026-09-01')",
        metric_col="brier_score",
        dimension_cols=["sport", "market_type", "tier"],
        interest_label_col="is_post_turnaround",
        top_k=10,
    )
    assert "AI.KEY_DRIVERS(" in kd_sql
    assert "interest_label_col => 'is_post_turnaround'" in kd_sql
    assert "top_k => 10" in kd_sql

    with pytest.raises(ValueError, match="mutually exclusive"):
        bq_gse.build_ai_key_drivers_sql(
            scope=scope,
            source_table="sniper_calibration_outcomes",
            selected_columns=["settled_ts", "sport", "brier_score", "is_post_turnaround"],
            partition_column="settled_ts",
            partition_filter_sql="settled_ts >= TIMESTAMP('2026-09-01')",
            metric_col="brier_score",
            dimension_cols=["sport"],
            interest_label_col="is_post_turnaround",
            min_apriori_support=0.1,
            top_k=5,
        )


def test_bigframes_offline_pipeline_enforces_partial_peek_pushdown_and_vectorized_ops() -> None:
    bpd = bq_gse.OfflineBigFramesPandas()
    sample_df = pd.DataFrame(
        {
            "event_ts": pd.to_datetime(
                [
                    "2026-12-05T18:00:00Z",
                    "2026-12-06T18:00:00Z",
                    "2026-12-07T15:00:00Z",
                    "2026-11-01T12:00:00Z",
                ]
            ),
            "sport": ["nfl", "nba", "nfl", "nhl"],
            "book": ["Pinnacle", "PrizePicks", "Underdog", "Pinnacle"],
            "market_type": [" rec_yds ", "pts", " rush_yds", "sog"],
            "ev_pct": [0.048, 0.036, 0.052, 0.025],
            "line_value": [64.5, 24.5, 78.5, 3.5],
        }
    )
    bpd.register_offline_table("galaxysportsedge.gse_data.prop_odds_telemetry", sample_df)

    result = bq_gse.run_prop_telemetry_feature_pipeline(
        bpd=bpd,
        table_fqn="galaxysportsedge.gse_data.prop_odds_telemetry",
        start_ts="2026-12-01T00:00:00Z",
        end_ts="2026-12-08T00:00:00Z",
        sample_n=2,
    )
    assert result["ordering_mode"] == "partial"
    assert result["row_count"] == 3
    assert len(result["peek_records"]) == 2
    assert set(result["columns_pushed_down"]) == {
        "event_ts",
        "sport",
        "book",
        "market_type",
        "ev_pct",
        "line_value",
    }
    assert any(f[0] == "event_ts" for f in result["filters_pushed_down"])
    assert all(r["sport"] in {"NFL", "NBA"} for r in result["peek_records"])
    assert "event_day" in result["schema_dtypes"]

    # Governance enforcement checks on OfflineBigFramesDataFrame
    frame = bpd.read_gbq_table(
        "galaxysportsedge.gse_data.prop_odds_telemetry",
        columns=["event_ts", "sport", "ev_pct"],
        filters=[("event_ts", ">=", "2026-12-01T00:00:00Z")],
    )
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="peek"):
        frame.head(2)
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="to_pandas"):
        frame.to_pandas()
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="iterrows"):
        list(frame.iterrows())
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="UDF"):
        frame["sport"].map(lambda s: s.upper())
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="raw SQL"):
        bpd.read_gbq("SELECT * FROM galaxysportsedge.gse_data.prop_odds_telemetry")

    # AST static audit of the production pipeline function itself
    fn_source = inspect.getsource(bq_gse.run_prop_telemetry_feature_pipeline)
    ast_audit = bq_gse.audit_bigframes_pipeline_ast(fn_source)
    assert ast_audit["passed"] is True, f"AST audit failed: {ast_audit}"


def test_bigframes_bigquery_ml_and_legacy_ml_offline_wrappers() -> None:
    bpd = bq_gse.OfflineBigFramesPandas()
    bpd.options.bigquery.ordering_mode = "partial"
    train_df = pd.DataFrame(
        {
            "settled_ts": pd.date_range("2026-10-01", periods=12, freq="D", tz="UTC"),
            "devig_prob": [0.50 + 0.01 * i for i in range(12)],
            "clv_edge": [0.02 + 0.005 * i for i in range(12)],
            "realized_outcome": [0, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1],
            "net_units": [-1.0, -1.0, 0.91, -1.0, 0.91, 0.91, -1.0, 0.91, 0.91, 0.91, 0.91, 0.91],
        }
    )
    bpd.register_offline_table("galaxysportsedge.gse_data.sniper_calibration_outcomes", train_df)
    bf_df = bpd.read_gbq_table(
        "galaxysportsedge.gse_data.sniper_calibration_outcomes",
        columns=["settled_ts", "devig_prob", "clv_edge", "realized_outcome", "net_units"],
        filters=[("settled_ts", ">=", "2026-10-01T00:00:00Z")],
    )

    bqml = bq_gse.BigQueryMLPipelineWrapper(scope=bq_gse.BigQueryScopeConfig())
    lin_res = bqml.linear_regression(bf_df, target_col="net_units", feature_cols=["devig_prob", "clv_edge"])
    assert lin_res["package"] == "bigframes.bigquery.ml"
    assert lin_res["row_count"] == 12
    assert len(lin_res["predictions_preview"]) <= 5

    log_res = bqml.logistic_regression(
        bf_df, target_col="realized_outcome", feature_cols=["devig_prob", "clv_edge"]
    )
    assert log_res["package"] == "bigframes.bigquery.ml"
    assert all(0.0 <= p <= 1.0 for p in log_res["predicted_probabilities_preview"])

    fc_res = bqml.forecast(
        bf_df,
        data_col="net_units",
        timestamp_col="settled_ts",
        horizon=4,
        model="TimesFM 2.5",
    )
    assert fc_res["interval_calibration_status"] == "nominal"
    assert len(fc_res["forecast_points"]) == 4

    # Legacy bigframes.ml requires explicit request and forbids random_state
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="legacy"):
        bq_gse.LegacyBigFramesMLWrapper(explicitly_requested=False)

    legacy = bq_gse.LegacyBigFramesMLWrapper(explicitly_requested=True)
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="random_state"):
        legacy.arima_plus_forecast(
            bf_df,
            timestamp_col="settled_ts",
            target_col="net_units",
            split_ts="2026-10-10T00:00:00Z",
            horizon=3,
            random_state=42,
        )

    arima_df = legacy.arima_plus_forecast(
        bf_df,
        timestamp_col="settled_ts",
        target_col="net_units",
        split_ts="2026-10-10T00:00:00Z",
        horizon=3,
    )
    assert "predicted_net_units" in arima_df.columns
    assert "net_units" in arima_df.columns

    pca_df = legacy.pca_predict(bf_df, feature_cols=["devig_prob", "clv_edge"], n_components=2)
    assert "pc_1" in pca_df.columns
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="predict"):
        legacy.pca_transform(bf_df, feature_cols=["devig_prob", "clv_edge"])


def test_sql_python_and_doc_deliverables_ascii_and_invariants() -> None:
    assert SQL_FILE.is_file(), f"Missing SQL deliverable: {SQL_FILE}"
    assert PY_FILE.is_file(), f"Missing Python deliverable: {PY_FILE}"
    assert DOC_FILE.is_file(), f"Missing Doc deliverable: {DOC_FILE}"

    sql_text = SQL_FILE.read_text(encoding="utf-8")
    py_text = PY_FILE.read_text(encoding="utf-8")
    doc_text = DOC_FILE.read_text(encoding="utf-8")

    for label, content in [("SQL", sql_text), ("Python", py_text), ("Doc", doc_text)]:
        _assert_pure_ascii(content, label)
        gov = bq_gse.audit_sql_and_prose_governance(content)
        assert gov["passed"] is True, f"{label} governance violation: {gov['violations']}"
        for kw in FORBIDDEN_RESERVATION_DDL:
            assert kw not in content.upper(), f"{label} contains forbidden DDL {kw}"

    # Verify SQL file invariants directly
    ddl_audit = bq_gse.validate_table_ddl_invariants(sql_text)
    assert ddl_audit["passed"] is True, f"SQL DDL check failed: {ddl_audit}"
    assert ddl_audit["table_count"] >= 4
    storage_audit = bq_gse.validate_table_storage_sql(sql_text)
    assert storage_audit["passed"] is True, f"SQL TABLE_STORAGE check failed: {storage_audit}"

    for required_fn in ("AI.FORECAST", "AI.DETECT_ANOMALIES", "ML.DETECT_CHANGE_POINTS", "AI.KEY_DRIVERS"):
        assert required_fn in sql_text, f"Missing {required_fn} in SQL deliverable"
    assert "TimesFM 2.5" in sql_text and "TimesFM 3.0" in sql_text
    assert "data_col" in sql_text and "target_cols" in sql_text
    assert "`galaxysportsedge`.`region-us`.INFORMATION_SCHEMA.TABLE_STORAGE" in sql_text

    # Verify Doc covers required terminology, region, TimesFM licensing, and BigFrames rules
    assert "galaxysportsedge" in doc_text
    assert "region-us" in doc_text
    assert "optimizing your bill" in doc_text or "improving cost-efficiency" in doc_text
    assert "TimesFM 2.5" in doc_text and "TimesFM 3.0" in doc_text
    assert re.search(r"ordering_mode\s*=\s*['\"]partial['\"]", doc_text)


def test_ddl_ctas_and_validators_reject_broken_ddl_and_storage_sql() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    ctas = bq_gse.build_partitioned_clustered_table_ddl(
        scope=scope,
        table_name="traces_partitioned",
        columns=[],
        partition_column="trace_ts",
        cluster_columns=["sport", "stage"],
        ctas_source_query="SELECT TIMESTAMP(created_at) AS trace_ts, sport, stage FROM `galaxysportsedge.gse_data.raw_traces`",
    )
    assert "AS\nSELECT" in ctas
    assert bq_gse.validate_table_ddl_invariants(ctas)["passed"] is True

    with pytest.raises(ValueError, match="SELECT \\*"):
        bq_gse.build_partitioned_clustered_table_ddl(
            scope=scope,
            table_name="bad_ctas",
            columns=[],
            partition_column="trace_ts",
            cluster_columns=["sport"],
            ctas_source_query="SELECT * FROM `galaxysportsedge.gse_data.raw_traces`",
        )

    bad_ddl = (
        "CREATE TABLE `galaxysportsedge.gse_data.bad_tbl` (ts TIMESTAMP, a STRING, b STRING, c STRING, d STRING, e STRING) "
        "PARTITION BY DATE_TRUNC(ts, MONTH) CLUSTER BY a, b, c, d, e;"
    )
    ddl_res = bq_gse.validate_table_ddl_invariants(bad_ddl)
    assert ddl_res["passed"] is False
    assert len(ddl_res["violations"]) >= 3

    bad_storage = "SELECT table_name FROM `galaxysportsedge`.`region-eu`.INFORMATION_SCHEMA.TABLE_STORAGE;"
    st_res = bq_gse.validate_table_storage_sql(bad_storage)
    assert st_res["passed"] is False
    assert len(st_res["violations"]) == 3


def test_timesfm3_single_target_covariate_rule_ast_failures_and_legacy_limits() -> None:
    scope = bq_gse.BigQueryScopeConfig()
    with pytest.raises(ValueError, match="univariate"):
        bq_gse.build_ai_forecast_multivariate_sql(
            scope=scope,
            source_table="prop_odds_telemetry",
            selected_columns=["event_ts", "ev_pct"],
            partition_column="event_ts",
            partition_filter_sql="event_ts >= TIMESTAMP('2026-11-01')",
            target_cols=["ev_pct"],
            timestamp_col="event_ts",
        )

    cov_sql = bq_gse.build_ai_forecast_multivariate_sql(
        scope=scope,
        source_table="prop_odds_telemetry",
        selected_columns=["event_ts", "ev_pct", "devig_prob"],
        partition_column="event_ts",
        partition_filter_sql="event_ts >= TIMESTAMP('2026-11-01')",
        target_cols=["ev_pct"],
        timestamp_col="event_ts",
        future_covariate_cols=["devig_prob"],
    )
    assert "future_covariate_cols => ['devig_prob']" in cov_sql

    bad_py = """
import sklearn.linear_model
def bad_pipe(bpd):
    df = bpd.read_gbq("SELECT * FROM tbl")
    df.head(5)
    df.to_pandas()
    for _ in df.iterrows():
        pass
    df["a"].map(lambda x: x.upper())
"""
    ast_res = bq_gse.audit_bigframes_pipeline_ast(bad_py)
    assert ast_res["passed"] is False
    assert any("sklearn" in v for v in ast_res["violations"])
    assert any("to_pandas" in v for v in ast_res["violations"])
    assert any("iterrows" in v for v in ast_res["violations"])
    assert any("lambda" in v for v in ast_res["violations"])

    legacy = bq_gse.LegacyBigFramesMLWrapper(explicitly_requested=True)
    with pytest.raises(bq_gse.BigFramesGovernanceError, match="OneHotEncoder"):
        legacy.validate_preprocessing_request("OneHotEncoder")
    plan = legacy.build_model_persistence_plan(model_name="sniper_arima_v1", scope=scope)
    assert "model.to_gbq('galaxysportsedge.gse_data.sniper_arima_v1'" in plan["persist_method"]
    assert "bpd.read_gbq_model('galaxysportsedge.gse_data.sniper_arima_v1')" in plan["load_method"]

