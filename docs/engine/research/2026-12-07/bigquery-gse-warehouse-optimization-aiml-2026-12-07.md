# GSE BigQuery Warehouse Optimization, AI/ML SQL, and BigFrames Pipeline Architecture (2026-12-07)

**Target Scope:**
- `project_id`: `galaxysportsedge`
- `region`: `us` (`region-us` qualifier for `INFORMATION_SCHEMA.TABLE_STORAGE`)
- `dataset_id`: `gse_data`
- **Slot Estimator UI (Manual Editions / Capacity Review):**
  `https://console.cloud.google.com/bigquery/admin/reservations;region=us/slot-estimator;source=EDITION_UNSPECIFIED;resourceType=PROJECT;resource=galaxysportsedge?project=galaxysportsedge`

**Framing & Governance:** All warehouse guidance in this dossier is structured around **optimizing your bill**, **improving cost-efficiency**, and **spend optimization**. No autonomous reservation, capacity, or assignment DDL and no autonomous storage-billing CLI scripts are emitted; storage billing updates and capacity commitments are reviewed and executed manually in the Google Cloud Console UI.

---

## 1. Deliverables Wired in This Change

1. **SQL DDL & AI/ML Templates:** `sql/bigquery/001_gse_partitioned_clustered_ddl_and_aiml.sql`
2. **Python Builders, Governance Validators & Offline BigFrames Adapters:** `intelligence/warehouse/bigquery_gse_optimization_and_aiml.py`
3. **Offline Unit Test Suite:** `tests/unit/test_bigquery_gse_optimization_and_aiml.py`

---

## 2. Partitioning, Clustering & Lifecycle Optimization (`galaxysportsedge.gse_data`)

Every production telemetry and calibration table in `sql/bigquery/001_gse_partitioned_clustered_ddl_and_aiml.sql` enforces:

1. **Daily `TIMESTAMP` Partitioning:** `PARTITION BY TIMESTAMP_TRUNC(<ts_col>, DAY)`, staying well inside BigQuery's 10,000-partition-per-table limit while enabling 90-day unmutated long-term 50% storage tiering and partition-level expiration TTLs.
2. **Mandatory Partition Filter Enforcement:** `OPTIONS (require_partition_filter = true)` on every table prevents accidental unpruned full-table scans.
3. **Bounded Clustering (`<= 4` Columns):** Each `CLUSTER BY` clause places high-cardinality equality/filter keys first and stays strictly within `1..4` columns:
   - `prop_odds_telemetry`: `PARTITION BY TIMESTAMP_TRUNC(event_ts, DAY)`, `CLUSTER BY sport, book, market_type, player_id` (4 columns).
   - `clv_line_movement_timeseries`: `PARTITION BY TIMESTAMP_TRUNC(observation_ts, DAY)`, `CLUSTER BY sport, market_key, book, game_id` (4 columns).
   - `sniper_calibration_outcomes`: `PARTITION BY TIMESTAMP_TRUNC(settled_ts, DAY)`, `CLUSTER BY sport, market_type, tier` (3 columns).
   - `sovereign_reasoning_traces_partitioned`: CTAS migration from unpartitioned `sovereign_reasoning_traces` (`ALTER TABLE` cannot convert an unpartitioned table to partitioned), `PARTITION BY TIMESTAMP_TRUNC(trace_ts, DAY)`, `CLUSTER BY sport, stage, entity_id` (3 columns).
4. **SQL Pruning Discipline:** Queries inside AI/ML subqueries project explicit columns (never `SELECT *`), apply constant-compatible `TIMESTAMP` partition predicates, and use dry-run estimation (`bq query --use_legacy_sql=false --dry_run`) before execution.

---

## 3. `INFORMATION_SCHEMA.TABLE_STORAGE` Audit & Zero-Row Guards

Storage audits target `` `galaxysportsedge`.`region-us`.INFORMATION_SCHEMA.TABLE_STORAGE `` and enforce:

- **Zero-Row Metadata Guard (`total_rows > 0`):** Queries filter `table_schema = 'gse_data'`, `table_type = 'BASE TABLE'`, `deleted = FALSE`, `total_rows > 0`, and `(total_physical_bytes + fail_safe_physical_bytes) > 0`. In `evaluate_table_storage_rows()`, receiving 0 rows returns `status = "ZERO_ROWS_CONFIRM_REGION"` so a region mismatch or absence of native base tables is never misread as zero storage spend.
- **Zero-Division Guards (`NULLIF(..., 0)`):** Average row byte size (`total_logical_bytes / NULLIF(total_rows, 0)`) and active/long-term compression ratios (`SAFE_DIVIDE(..., NULLIF(..., 0))`) guard against zero denominators.
- **Logical vs. Physical Evaluation (US Multi-Region Rates):** Compares Logical (`$0.02/GiB` active, `$0.01/GiB` long-term; free Time Travel and Fail-Safe) against Physical (`$0.04/GiB` active including Time Travel + 7-day Fail-Safe, `$0.02/GiB` long-term). Physical billing improves cost-efficiency only above the ~2:1 US break-even compression threshold after Time Travel and Fail-Safe churn. Any Cloud Console dataset update triggers a **14-day lock-in cooldown** and up to **24-hour propagation delay**.

---

## 4. BigQuery AI & ML SQL Suite (`bigquery-ai-ml`)

All AI/ML builders in `intelligence/warehouse/bigquery_gse_optimization_and_aiml.py` wrap partition-filtered, explicit-column subqueries:

| Function | GSE Use Case | Model / Arguments | Key Validation Rules |
| :--- | :--- | :--- | :--- |
| `AI.FORECAST` (Univariate) | Multi-sport CLV trajectory forecasting (`clv_edge`) | `data_col => 'clv_edge'`, `model => 'TimesFM 2.5'` (default) | `horizon` in `[1, 10000]`; `context_window` in `[64, 15360]` for 2.5 |
| `AI.FORECAST` (Multivariate) | Joint `ev_pct` + `line_value` forecasting with `devig_prob` covariate | `target_cols => ['ev_pct', 'line_value']`, `model => 'TimesFM 3.0'`, `past_covariate_cols => ['devig_prob']` | Mutually exclusive with `data_col`; unnested per-target `STRUCT` fields; original `event_ts` retained; `horizon` in `[1, 1024]`; `context_window` multiple of `32` in `[64, 2048]` |
| `AI.DETECT_ANOMALIES` | Isolated outlier screening on live prop `+EV` telemetry | `historical_data`, `target_data`, `data_col => 'ev_pct'`, `model => 'TimesFM 2.5'`, `anomaly_prob_threshold => 0.95` | Separate partition-filtered history and target windows; threshold in `(0, 1)` |
| `ML.DETECT_CHANGE_POINTS` | Sustained structural shifts in `brier_score` calibration | `data_col => 'brier_score'`, `timestamp_col => 'settled_ts'` | Returns `[begin_timestamp, end_timestamp]` intervals and `metrics` `STRUCT` |
| `AI.KEY_DRIVERS` | Dimensional attribution (`sport`, `market_type`, `tier`) of post-turnaround calibration | `metric_col => 'brier_score'`, `dimension_cols`, `interest_label_col => 'is_post_turnaround'`, `top_k => 10` | `1..12` dimensions disjoint from metric/label; `min_apriori_support` and `top_k` strictly mutually exclusive |

### TimesFM 2.5 vs. TimesFM 3.0 API and Weight-License Distinction

- **TimesFM 2.5 (200M):** Uses Apache-2.0 open weights and is the default for univariate `AI.FORECAST` (`data_col`) and local CLI workflows.
- **TimesFM 3.0 (~330M):** Introduces the distinct multivariate `target_cols` + `past_covariate_cols` / `future_covariate_cols` API returning per-target `STRUCT` columns while preserving the original input timestamp column name. Downloaded standalone TimesFM 3.0 weights are restricted to non-commercial, non-production use, whereas managed BigQuery `AI.FORECAST(..., model => 'TimesFM 3.0')` runs under authorized Google Cloud BigQuery service terms (a Cloud entitlement does not change the license of downloaded standalone weights).

---

## 5. BigFrames Pipeline & Offline Verification (`bigquery-bigframes`)

`intelligence/warehouse/bigquery_gse_optimization_and_aiml.py` enforces every BigFrames best practice both at runtime (`OfflineBigFramesPandas`, `OfflineBigFramesDataFrame`, `OfflineBigFramesSeries`) and statically via AST inspection (`audit_bigframes_pipeline_ast()`):

1. **Partial Ordering Mode:** Always sets `ordering_mode = 'partial'` immediately on session configuration.
2. **Sampling with `.peek()`:** Previews records using `.peek(n)` rather than `.head(n)` (which raises `BigFramesGovernanceError` in `partial` ordering mode when unsorted).
3. **Pushdown Without Raw SQL:** Enforces `read_gbq_table(..., columns=[...], filters=[...])` with explicit column projection and partition timestamp filters, rejecting raw `SELECT ...` strings in `read_gbq()`.
4. **Vectorized Accessors Only:** Normalizes and extracts features via `.str` (`upper()`, `strip()`, `lower()`) and `.dt` (`floor("D")`, `hour`), blocking `.iterrows()`, `.itertuples()`, `.apply()`, `.map(lambda ...)`, and full `.to_pandas()` materialization.
5. **BigQuery-Delegated ML & Legacy Isolation:**
   - `BigQueryMLPipelineWrapper` models the `bigframes.bigquery.ml` package (`linear_regression`, `logistic_regression`, `forecast` with nominal interval labeling) and runs deterministically offline via NumPy without `sklearn` or live GCP billing/credentials.
   - `LegacyBigFramesMLWrapper` models `bigframes.ml` only when `explicitly_requested=True`, enforcing no `random_state`, no redundant `OneHotEncoder`/`StandardScaler` unless explicitly requested, chronological split + `horizon <= training_horizon` for `ARIMAPlus`, `.predict()` (not `.transform()`) for PCA, and `model.to_gbq()` / `bpd.read_gbq_model()` persistence plans.
