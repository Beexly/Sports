-- BigQuery Hourly API Billing Velocity Watchdog & Vertex Platform Anomaly Refund Audit
-- Project: galaxysportsedge (Reddit 90d Expansion D10 Guard)
-- Pure Standard SQL (replace `<BILLING_EXPORT_TABLE>` with your Cloud Billing export table).

-- Query 1: hourly_api_velocity_watchdog
-- Flags net cash burn anomalies across Vertex AI, Generative Language API, Cloud Run, and BigQuery
-- well before GCP budget notifications (which can lag up to 10+ hours).
SELECT
  TIMESTAMP_TRUNC(usage_start_time, HOUR) AS usage_hour_utc,
  service.description AS service_name,
  sku.description AS sku_name,
  ROUND(SUM(cost), 4) AS gross_usd,
  ROUND(SUM((SELECT IFNULL(SUM(c.amount), 0) FROM UNNEST(credits) c)), 4) AS credits_usd,
  ROUND(
    SUM(cost) + SUM((SELECT IFNULL(SUM(c.amount), 0) FROM UNNEST(credits) c)),
    4
  ) AS net_cash_usd,
  CASE
    WHEN (SUM(cost) + SUM((SELECT IFNULL(SUM(c.amount), 0) FROM UNNEST(credits) c))) > 5.0
      THEN 'CRITICAL_HOURLY_BURN'
    ELSE 'NORMAL'
  END AS velocity_alert
FROM `<BILLING_EXPORT_TABLE>`
WHERE project.id = 'galaxysportsedge'
  AND usage_start_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 48 HOUR)
GROUP BY usage_hour_utc, service_name, sku_name
ORDER BY usage_hour_utc DESC, net_cash_usd DESC;

-- Query 2: vertex_empty_200_and_kv_cache_refund_audit
-- Captures refund evidence for (a) HTTP 200 empty-output crash billing (1y1mdq2) and
-- (b) unexpected >50% hour-over-hour KV-cache hit rate collapses (1xolxf7).
WITH hourly_usage AS (
  SELECT
    TIMESTAMP_TRUNC(request_time, HOUR) AS hour_utc,
    model_id,
    COUNT(*) AS total_calls,
    COUNTIF(http_status = 200 AND IFNULL(output_tokens, 0) = 0 AND billed_usd > 0) AS empty_200_crashes,
    ROUND(SUM(IF(http_status = 200 AND IFNULL(output_tokens, 0) = 0, billed_usd, 0)), 4) AS empty_200_billed_usd,
    SAFE_DIVIDE(SUM(IFNULL(cached_input_tokens, 0)), NULLIF(SUM(IFNULL(input_tokens, 0)), 0)) AS kv_cache_hit_ratio
  FROM `galaxysportsedge.gse_analytics.vertex_gemini_call_telemetry`
  WHERE request_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 48 HOUR)
  GROUP BY hour_utc, model_id
)
SELECT
  hour_utc,
  model_id,
  total_calls,
  empty_200_crashes,
  empty_200_billed_usd,
  ROUND(kv_cache_hit_ratio, 4) AS kv_cache_hit_ratio,
  LAG(kv_cache_hit_ratio) OVER (PARTITION BY model_id ORDER BY hour_utc) AS prev_hour_kv_ratio,
  CASE
    WHEN empty_200_crashes > 0 THEN 'REFUND_ELIGIBLE_EMPTY_200'
    WHEN LAG(kv_cache_hit_ratio) OVER (PARTITION BY model_id ORDER BY hour_utc) >= 0.50
         AND kv_cache_hit_ratio < 0.15 THEN 'INVESTIGATE_KV_CACHE_BREAK'
    ELSE 'OK'
  END AS platform_anomaly_status
FROM hourly_usage
ORDER BY hour_utc DESC, empty_200_billed_usd DESC;
