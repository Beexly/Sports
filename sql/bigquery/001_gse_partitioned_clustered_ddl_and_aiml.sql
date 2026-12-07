-- =============================================================================
-- Galaxy Sports Edge (GSE) BigQuery Warehouse DDL, Storage Audit, and AI/ML
-- Scope:
--   project_id = galaxysportsedge
--   region     = us (INFORMATION_SCHEMA qualifier: region-us)
--   dataset_id = gse_data
-- Governance:
--   - Terminology: optimizing your bill, improving cost-efficiency, spend
--     optimization.
--   - Capacity / Editions reviews are executed manually via BigQuery Slot
--     Estimator UI:
--     https://console.cloud.google.com/bigquery/admin/reservations;region=us/slot-estimator;source=EDITION_UNSPECIFIED;resourceType=PROJECT;resource=galaxysportsedge?project=galaxysportsedge
--   - Zero autonomous reservation, capacity, assignment, or billing-model
--     mutation scripts are emitted here.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Partitioned & Clustered Production Tables (TIMESTAMP_TRUNC DAY + <=4 cols)
-- -----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `galaxysportsedge.gse_data.prop_odds_telemetry` (
  snapshot_id STRING NOT NULL,
  event_ts TIMESTAMP NOT NULL,
  sport STRING NOT NULL,
  game_id STRING NOT NULL,
  player_id STRING NOT NULL,
  book STRING NOT NULL,
  market_type STRING NOT NULL,
  line_value FLOAT64,
  over_odds INT64,
  under_odds INT64,
  devig_prob FLOAT64,
  ev_pct FLOAT64
)
PARTITION BY TIMESTAMP_TRUNC(event_ts, DAY)
CLUSTER BY sport, book, market_type, player_id
OPTIONS (
  require_partition_filter = true,
  partition_expiration_days = 365,
  description = 'GSE multi-sport prop odds telemetry partitioned by day for spend optimization'
);

CREATE TABLE IF NOT EXISTS `galaxysportsedge.gse_data.clv_line_movement_timeseries` (
  observation_ts TIMESTAMP NOT NULL,
  sport STRING NOT NULL,
  game_id STRING NOT NULL,
  market_key STRING NOT NULL,
  book STRING NOT NULL,
  open_line FLOAT64,
  current_line FLOAT64,
  pinnacle_fair_prob FLOAT64,
  clv_edge FLOAT64,
  is_closing_window BOOL
)
PARTITION BY TIMESTAMP_TRUNC(observation_ts, DAY)
CLUSTER BY sport, market_key, book, game_id
OPTIONS (
  require_partition_filter = true,
  partition_expiration_days = 730,
  description = 'GSE closing line value time-series partitioned by day for improving cost-efficiency'
);

CREATE TABLE IF NOT EXISTS `galaxysportsedge.gse_data.sniper_calibration_outcomes` (
  settled_ts TIMESTAMP NOT NULL,
  slate_id STRING NOT NULL,
  sport STRING NOT NULL,
  market_type STRING NOT NULL,
  tier STRING NOT NULL,
  predicted_prob FLOAT64,
  realized_outcome INT64,
  brier_score FLOAT64,
  stake_units FLOAT64,
  net_units FLOAT64,
  is_post_turnaround BOOL
)
PARTITION BY TIMESTAMP_TRUNC(settled_ts, DAY)
CLUSTER BY sport, market_type, tier
OPTIONS (
  require_partition_filter = true,
  partition_expiration_days = 1095,
  description = 'GSE Sniper 5 settled outcomes partitioned by day with enforced pruning'
);

-- CTAS migration pattern: BigQuery does not allow ALTER TABLE to convert an
-- existing unpartitioned table into a partitioned table.
CREATE TABLE IF NOT EXISTS `galaxysportsedge.gse_data.sovereign_reasoning_traces_partitioned`
PARTITION BY TIMESTAMP_TRUNC(trace_ts, DAY)
CLUSTER BY sport, stage, entity_id
OPTIONS (
  require_partition_filter = true,
  partition_expiration_days = 365,
  description = 'CTAS migration from unpartitioned sovereign_reasoning_traces to day-partitioned table'
)
AS
SELECT
  COALESCE(TIMESTAMP(created_at), CURRENT_TIMESTAMP()) AS trace_ts,
  sport,
  stage,
  entity_id,
  trace_id,
  payload_json
FROM `galaxysportsedge.gse_data.sovereign_reasoning_traces`;

-- -----------------------------------------------------------------------------
-- 2. INFORMATION_SCHEMA.TABLE_STORAGE Audit & Zero-Row Guards (region-us)
-- Note: If 0 rows are returned for dataset gse_data in region-us, treat as a
-- region mismatch or lack of native base tables rather than zero storage usage.
-- Switching LOGICAL <-> PHYSICAL in Cloud Console UI carries a 14-day lock-in
-- cooldown and up to 24-hour propagation delay.
-- -----------------------------------------------------------------------------

DECLARE active_logical_gib_price FLOAT64 DEFAULT 0.02;
DECLARE long_term_logical_gib_price FLOAT64 DEFAULT 0.01;
DECLARE active_physical_gib_price FLOAT64 DEFAULT 0.04;
DECLARE long_term_physical_gib_price FLOAT64 DEFAULT 0.02;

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
  FROM `galaxysportsedge`.`region-us`.INFORMATION_SCHEMA.TABLE_STORAGE
  WHERE table_schema = 'gse_data'
    AND table_type = 'BASE TABLE'
    AND deleted = FALSE
    AND total_rows > 0
    AND (total_physical_bytes + fail_safe_physical_bytes) > 0
)
SELECT
  'us' AS region,
  dataset_name,
  table_name,
  total_rows,
  ROUND(active_logical_gib, 4) AS active_logical_gib,
  ROUND(long_term_logical_gib, 4) AS long_term_logical_gib,
  ROUND(active_physical_gib, 4) AS active_physical_gib,
  ROUND(long_term_physical_gib, 4) AS long_term_physical_gib,
  ROUND(time_travel_physical_gib, 4) AS time_travel_physical_gib,
  ROUND(fail_safe_physical_gib, 4) AS fail_safe_physical_gib,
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
ORDER BY forecast_logical_monthly_usd DESC;

-- -----------------------------------------------------------------------------
-- 3A. AI.FORECAST (Univariate Default: TimesFM 2.5 via data_col)
-- TimesFM 2.5 (200M) carries Apache-2.0 standalone weights and is the default
-- univariate model for BigQuery AI.FORECAST (horizon [1, 10000], context [64, 15360]).
-- -----------------------------------------------------------------------------

SELECT
  sport,
  market_key,
  forecast_timestamp,
  forecast_value,
  prediction_interval_lower_bound,
  prediction_interval_upper_bound,
  confidence_level,
  ai_forecast_status
FROM AI.FORECAST(
  (
    SELECT
      observation_ts,
      sport,
      market_key,
      AVG(clv_edge) AS clv_edge
    FROM `galaxysportsedge.gse_data.clv_line_movement_timeseries`
    WHERE observation_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 90 DAY)
      AND sport IN ('NFL', 'NBA', 'NHL')
    GROUP BY observation_ts, sport, market_key
  ),
  data_col => 'clv_edge',
  timestamp_col => 'observation_ts',
  id_cols => ['sport', 'market_key'],
  horizon => 14,
  confidence_level => 0.90,
  model => 'TimesFM 2.5',
  context_window => 512,
  output_historical_time_series => FALSE
);

-- -----------------------------------------------------------------------------
-- 3B. AI.FORECAST (Multivariate API: TimesFM 3.0 via target_cols + covariates)
-- Distinct API & licensing note:
--   - Multivariate mode requires model => 'TimesFM 3.0', replaces data_col with
--     target_cols (mutually exclusive), accepts past_covariate_cols and
--     future_covariate_cols, returns one STRUCT per target column, and retains
--     the original timestamp column name (event_ts).
--   - Valid horizon range is [1, 1024]; context_window must be a multiple of 32
--     in [64, 2048].
--   - Weight license distinction: downloaded standalone TimesFM 3.0 weights are
--     restricted to non-commercial, non-production use, whereas managed BigQuery
--     AI.FORECAST(..., model => 'TimesFM 3.0') runs under authorized Google Cloud
--     BigQuery service terms.
-- -----------------------------------------------------------------------------

SELECT
  event_ts,
  sport,
  book,
  market_type,
  ev_pct.value AS ev_pct_forecast,
  ev_pct.prediction_interval_lower_bound AS ev_pct_lower_bound,
  ev_pct.prediction_interval_upper_bound AS ev_pct_upper_bound,
  line_value.value AS line_value_forecast,
  line_value.prediction_interval_lower_bound AS line_value_lower_bound,
  line_value.prediction_interval_upper_bound AS line_value_upper_bound,
  confidence_level,
  ai_forecast_status
FROM AI.FORECAST(
  (
    SELECT
      TIMESTAMP_TRUNC(event_ts, DAY) AS event_ts,
      sport,
      book,
      market_type,
      AVG(ev_pct) AS ev_pct,
      AVG(line_value) AS line_value,
      AVG(devig_prob) AS devig_prob
    FROM `galaxysportsedge.gse_data.prop_odds_telemetry`
    WHERE event_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 60 DAY)
      AND sport = 'NFL'
    GROUP BY event_ts, sport, book, market_type
  ),
  target_cols => ['ev_pct', 'line_value'],
  timestamp_col => 'event_ts',
  id_cols => ['sport', 'book', 'market_type'],
  past_covariate_cols => ['devig_prob'],
  horizon => 7,
  confidence_level => 0.90,
  model => 'TimesFM 3.0',
  context_window => 256,
  output_historical_time_series => FALSE
);

-- -----------------------------------------------------------------------------
-- 3C. AI.DETECT_ANOMALIES (Zero-Shot Point Outlier Screening on +EV Telemetry)
-- -----------------------------------------------------------------------------

SELECT
  sport,
  book,
  market_type,
  time_series_timestamp,
  time_series_data,
  is_anomaly,
  lower_bound,
  upper_bound,
  anomaly_probability,
  ai_detect_anomalies_status
FROM AI.DETECT_ANOMALIES(
  (
    SELECT
      TIMESTAMP_TRUNC(event_ts, DAY) AS event_ts,
      sport,
      book,
      market_type,
      AVG(ev_pct) AS ev_pct
    FROM `galaxysportsedge.gse_data.prop_odds_telemetry`
    WHERE event_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 90 DAY)
      AND event_ts < TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
    GROUP BY event_ts, sport, book, market_type
  ),
  (
    SELECT
      TIMESTAMP_TRUNC(event_ts, DAY) AS event_ts,
      sport,
      book,
      market_type,
      AVG(ev_pct) AS ev_pct
    FROM `galaxysportsedge.gse_data.prop_odds_telemetry`
    WHERE event_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
    GROUP BY event_ts, sport, book, market_type
  ),
  data_col => 'ev_pct',
  timestamp_col => 'event_ts',
  id_cols => ['sport', 'book', 'market_type'],
  model => 'TimesFM 2.5',
  anomaly_prob_threshold => 0.95
);

-- -----------------------------------------------------------------------------
-- 3D. ML.DETECT_CHANGE_POINTS (Sustained Calibration / Brier Regime Shifts)
-- -----------------------------------------------------------------------------

SELECT
  sport,
  market_type,
  begin_timestamp,
  end_timestamp,
  metrics.avg AS segment_avg_brier,
  metrics.min AS segment_min_brier,
  metrics.max AS segment_max_brier,
  metrics.stddev AS segment_stddev_brier,
  metrics.count AS segment_observation_count,
  status
FROM ML.DETECT_CHANGE_POINTS(
  (
    SELECT
      TIMESTAMP_TRUNC(settled_ts, DAY) AS settled_ts,
      sport,
      market_type,
      AVG(brier_score) AS brier_score
    FROM `galaxysportsedge.gse_data.sniper_calibration_outcomes`
    WHERE settled_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 180 DAY)
    GROUP BY settled_ts, sport, market_type
  ),
  data_col => 'brier_score',
  timestamp_col => 'settled_ts',
  id_cols => ['sport', 'market_type']
);

-- -----------------------------------------------------------------------------
-- 3E. AI.KEY_DRIVERS (Dimensional Attribution for Post-Turnaround Calibration)
-- Note: min_apriori_support and top_k are mutually exclusive.
-- -----------------------------------------------------------------------------

SELECT
  drivers,
  metric_interest,
  metric_reference,
  difference,
  relative_difference,
  unexpected_difference,
  relative_unexpected_difference,
  contribution,
  apriori_support
FROM AI.KEY_DRIVERS(
  (
    SELECT
      sport,
      market_type,
      tier,
      brier_score,
      is_post_turnaround
    FROM `galaxysportsedge.gse_data.sniper_calibration_outcomes`
    WHERE settled_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 180 DAY)
      AND brier_score >= 0
  ),
  metric_col => 'brier_score',
  dimension_cols => ['sport', 'market_type', 'tier'],
  interest_label_col => 'is_post_turnaround',
  top_k => 10,
  enable_pruning => TRUE
);
