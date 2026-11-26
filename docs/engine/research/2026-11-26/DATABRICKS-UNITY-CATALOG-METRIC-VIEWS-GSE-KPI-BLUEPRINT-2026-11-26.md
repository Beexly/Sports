# Databricks Unity Catalog Metric Views Blueprint: GSE Settled Performance & Calibration KPI Layer

**Date:** 2026-11-26  
**Skill Applied:** `/databricks:databricks-metric-views` (YAML v1.1 Spec, DBR 17.2+ / 17.3+ Semantic Metadata & Pattern 8 Window Measures)  
**Target Pattern:** Governed `CREATE OR REPLACE VIEW ... WITH METRICS LANGUAGE YAML` + Declarative Automation Bundle (`databricks.yml`) + Boundary Separation into Governed UC SQL Functions (`databricks-dbsql`)

---

## 1. Mandatory First Step: Re-Aggregation Decision Gate

Before writing YAML, every GSE performance and calibration KPI must pass the Unity Catalog Metric Views **query-time re-aggregation gate**. Only additive sums, distinct entity counts recomputed per cell, `MEASURE()` ratios (divide last), and supported Pattern 8 window measures qualify for a Metric View. Any metric that is **iterative**, **selection-dependent** (depends on a dynamic candidate pool or shifting density), **non-additive across dimensions**, or returns a **table bundle** is explicitly **disqualified** and MUST be authored instead as a **governed Unity Catalog SQL function** (`databricks-dbsql`) exposed to Genie as a trusted registered SQL function -- and validated to N-decimal numerical parity against Python `BK-579..BK-592` prior to Genie routing benchmarks.

| GSE KPI / Kernel | Re-Aggregates at Arbitrary Grain? | Decision Gate Verdict | Implementation Surface | Rationale |
|---|---|---|---|---|
| **Settled Picks, Wins, Losses, Pushes** | Yes (`COUNT(1)`, `FILTER (WHERE ...)`) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Pure additive counts across sport/market/tier/week |
| **Distinct Games / Distinct Athletes** | Yes (`COUNT(DISTINCT ...)`) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Recomputes exact cardinality per grouped cell |
| **Total Staked Units & Net Profit Units** | Yes (`SUM(...)`) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Strictly additive money/unit flows |
| **Win Rate & Unit ROI** | Yes (`MEASURE()` divide-last ratios) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Composed `MEASURE()` guarantees numerator/denominator sum at runtime grain |
| **Stake-Weighted Mean CLV (pp)** | Yes (`SUM(clv_pp * units) / SUM(units)`) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Exact ratio of two additive sums |
| **Mean Brier Score** | Yes (`SUM(POW(pred_prob - outcome, 2)) / COUNT(1)`) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Pointwise quadratic loss averages cleanly over any slice |
| **Mean SGP Quoted Hold & Correlation Lift** | Yes (`AVG(...)` / unit-weighted ratio) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Evaluates at ticket grain across SGP leg counts |
| **Trailing 7D / 30D Units, ROI & WoW Delta** | Yes (Pattern 8 Window Measures) | **PASS -- Metric View** | UC Metric View YAML 1.1 | Uses `window:` (`trailing 7 day`, `trailing 30 day`, `semiadditive: last`) |
| **`BK-579` Cross-Venn-Abers `[p0, p1]` Interval** | **NO -- Iterative + Selection-Dependent** | **DISQUALIFIED -> UC SQL Function** | Governed UC SQL Function | Pool-Adjacent-Violators (PAVA) isotonic refit re-runs iteratively over the active slice |
| **`BK-583` Reflected RBF SmoothECE** | **NO -- Selection-Dependent KDE** | **DISQUALIFIED -> UC SQL Function** | Governed UC SQL Function | Reflection kernel density bandwidth scales dynamically with sample size `n` in slice |
| **`BK-590` Tweedie Selection-Bias Shrinkage** | **NO -- Selection-Dependent Marginal Density** | **DISQUALIFIED -> UC SQL Function** | Governed UC SQL Function | Depends on score `f'(z)/f(z)` of candidate edge pool; shifts when filter redistributes candidates |
| **`BK-592` Anytime-Valid GROW E-Process** | **NO -- Sequential Path-Dependent** | **DISQUALIFIED -> UC SQL Function** | Governed UC SQL Function | Multiplying predictable bets `prod(1 + lam_t * (y_t - p_t))` requires chronological ordering |
| **`BK-587` HodgeRank Curl Decomposition** | **NO -- Linear Solve + Bundle Output** | **DISQUALIFIED -> UC SQL Function** | Governed UC SQL Function | Solves `L s = B^T W y` and emits scores + cycle residual diagnostics |

---

## 2. Governed Metric View SQL Definition (`src/gse_settled_performance.metric_view.sql`)

**Deployment Notes Verified from Skill Spec (`databricks-metric-views`):**
- Requires **DBR 17.2+** for `version: 1.1` and **DBR 17.3+** for `synonyms`, `display_name`, and `format` metadata.
- Every dimension and measure includes non-empty `comment` and `display_name` (up to 10 `synonyms` for Genie NL matching), zero `#` comments inside the YAML body (stripped by v1.1 parser), `joins` prefixed `dim_` (never matching a fact column prefix), `'on':` quoted, colons in SQL expressions double-quoted, and every `format:` block includes its required `type:` discriminator.
- Global `filter:` enforces `batch_voided = false` so the voided Nov 5 legacy batch can never contaminate live KPIs, and enforces `settlement_status = 'SETTLED'` + `eligible_for_learning = true`.
- **Deploy via Databricks Statement Execution API or DAB `sql_task` ONLY** (never `aitools tools query`, which flattens leading YAML indentation and triggers `METRIC_VIEW_INVALID_VIEW_DEFINITION`).

```sql
CREATE OR REPLACE VIEW ${catalog}.${schema}.gse_settled_performance
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: ${catalog}.${schema}.fact_settled_picks
comment: "Governed Galaxy Sports Edge (GSE) KPI layer for settled, eligible, non-voided NFL/sports picks, CLV, Brier, and SGP hold microstructure."
filter: settlement_status = 'SETTLED' AND eligible_for_learning = true AND batch_voided = false
joins:
  - name: dim_games
    source: ${catalog}.${schema}.dim_nfl_games
    'on': source.game_id = dim_games.game_id
  - name: dim_markets
    source: ${catalog}.${schema}.dim_betting_markets
    'on': source.market_code = dim_markets.market_code
dimensions:
  - name: Settlement Date
    expr: source.settled_date
    display_name: "Settlement Date"
    comment: "UTC calendar date on which the graded ticket settled."
    synonyms:
      - settled day
      - grade date
    format:
      type: date
      date_format: year_month_day
      leading_zeros: true
  - name: Season Week
    expr: dim_games.season_week_label
    display_name: "NFL Season Week"
    comment: "Canonical season and week identifier such as 2026-W12."
    synonyms:
      - week
      - nfl week
  - name: Sport
    expr: source.sport_code
    display_name: "Sport"
    comment: "League or sport code (NFL, NBA, CFB)."
    synonyms:
      - league
  - name: Market Family
    expr: dim_markets.market_family
    display_name: "Market Family"
    comment: "Top-level betting family: GAME_LINE, PLAYER_PROP, SGP, QUARTER_HALF, KICKING, IDP."
    synonyms:
      - bet type
      - market category
  - name: Generation Path
    expr: source.generation_path
    display_name: "Generation Path"
    comment: "Model pipeline origin (STAGE5_CARD_COMPILER, SIGNAL_SLATE, BOOK_PATH)."
    synonyms:
      - engine path
      - pipeline
  - name: Venue Roof Regime
    expr: CASE WHEN dim_games.is_dome = true THEN 'DOME' ELSE 'OUTDOOR' END
    display_name: "Venue Roof Regime"
    comment: "Stadium environment split isolating indoor domes from wind/precipitation exposure."
    synonyms:
      - dome vs outdoor
      - roof
  - name: SGP Leg Bucket
    expr: CASE WHEN source.leg_count <= 1 THEN 'STRAIGHT' WHEN source.leg_count = 2 THEN '2_LEG_SGP' ELSE '3PLUS_LEG_SGP' END
    display_name: "SGP Leg Bucket"
    comment: "Parlay leg-count tier separating straights from 2-leg and 3+-leg correlated SGPs."
    synonyms:
      - parlay legs
      - sgp legs
measures:
  - name: Settled Picks
    expr: COUNT(1)
    display_name: "Settled Picks"
    comment: "Count of settled, eligible, non-voided tickets matching current slice."
    synonyms:
      - graded bets
      - pick count
    format:
      type: number
      decimal_places:
        type: exact
        places: 0
  - name: Wins
    expr: COUNT(1) FILTER (WHERE source.outcome_code = 'WIN')
    display_name: "Wins"
    comment: "Count of graded winning tickets excluding pushes and voids."
    synonyms:
      - winning picks
    format:
      type: number
      decimal_places:
        type: exact
        places: 0
  - name: Losses
    expr: COUNT(1) FILTER (WHERE source.outcome_code = 'LOSS')
    display_name: "Losses"
    comment: "Count of graded losing tickets excluding pushes and voids."
    synonyms:
      - losing picks
    format:
      type: number
      decimal_places:
        type: exact
        places: 0
  - name: Pushes
    expr: COUNT(1) FILTER (WHERE source.outcome_code = 'PUSH')
    display_name: "Pushes"
    comment: "Count of graded push tickets refunded at 0 net units."
    synonyms:
      - ties
    format:
      type: number
      decimal_places:
        type: exact
        places: 0
  - name: Distinct Games Covered
    expr: COUNT(DISTINCT source.game_id)
    display_name: "Distinct Games"
    comment: "Distinct scheduled fixtures with at least one settled eligible pick."
    synonyms:
      - unique matchups
    format:
      type: number
      decimal_places:
        type: exact
        places: 0
  - name: Total Staked Units
    expr: SUM(source.staked_units)
    display_name: "Total Staked Units"
    comment: "Sum of Fractional-Kelly staked units across graded non-push or all settled tickets."
    synonyms:
      - handle units
      - volume staked
    format:
      type: number
      decimal_places:
        type: exact
        places: 2
  - name: Net Profit Units
    expr: SUM(source.net_profit_units)
    display_name: "Net Profit Units"
    comment: "Cumulative realized unit profit/loss net of vig at settlement."
    synonyms:
      - unit profit
      - pnl units
    format:
      type: number
      decimal_places:
        type: exact
        places: 2
  - name: Decided Picks
    expr: COUNT(1) FILTER (WHERE source.outcome_code IN ('WIN', 'LOSS'))
    display_name: "Decided Picks"
    comment: "Wins plus losses (excludes pushes from win-rate denominator)."
    synonyms:
      - graded non push
    format:
      type: number
      decimal_places:
        type: exact
        places: 0
  - name: Win Rate
    expr: "MEASURE(`Wins`) * 1.0 / NULLIF(MEASURE(`Decided Picks`), 0)"
    display_name: "Win Rate"
    comment: "Push-excluded hit rate computed as Wins divided by Decided Picks at query grain."
    synonyms:
      - hit rate
      - accuracy
    format:
      type: percentage
      decimal_places:
        type: exact
        places: 1
  - name: Unit ROI
    expr: "MEASURE(`Net Profit Units`) / NULLIF(MEASURE(`Total Staked Units`), 0)"
    display_name: "Unit ROI"
    comment: "Return on staked capital computed as Net Profit Units divided by Total Staked Units."
    synonyms:
      - yield
      - roi
    format:
      type: percentage
      decimal_places:
        type: exact
        places: 2
  - name: Weighted Mean CLV pp
    expr: SUM(source.clv_pp * source.staked_units) / NULLIF(SUM(source.staked_units), 0)
    display_name: "Weighted Mean CLV (pp)"
    comment: "Stake-weighted Closing Line Value edge in percentage points vs de-vigged close."
    synonyms:
      - closing line value
      - clv
    format:
      type: number
      decimal_places:
        type: exact
        places: 2
  - name: Mean Brier Score
    expr: SUM(POW(source.model_fair_prob - CASE WHEN source.outcome_code = 'WIN' THEN 1.0 WHEN source.outcome_code = 'PUSH' THEN 0.5 ELSE 0.0 END, 2)) / NULLIF(COUNT(1), 0)
    display_name: "Mean Brier Score"
    comment: "Proper quadratic probability score (lower is better calibration accuracy)."
    synonyms:
      - brier
      - probability error
    format:
      type: number
      decimal_places:
        type: exact
        places: 4
  - name: SGP Mean Quoted Hold Pct
    expr: SUM(source.quoted_hold_pct) FILTER (WHERE source.leg_count >= 2) / NULLIF(COUNT(1) FILTER (WHERE source.leg_count >= 2), 0)
    display_name: "SGP Mean Quoted Hold %"
    comment: "Average sportsbook quoted hold percentage across multi-leg SGP tickets."
    synonyms:
      - sgp vig
      - parlay hold
    format:
      type: number
      decimal_places:
        type: exact
        places: 2
  - name: Trailing 7D Net Profit Units
    expr: SUM(source.net_profit_units)
    display_name: "Trailing 7D Profit (Units)"
    comment: "Rolling 7-day net profit units preceding and up to Settlement Date."
    synonyms:
      - 7d pnl
    format:
      type: number
      decimal_places:
        type: exact
        places: 2
    window:
      - order: Settlement Date
        range: trailing 7 day
        semiadditive: last
  - name: Trailing 30D Staked Units
    expr: SUM(source.staked_units)
    display_name: "Trailing 30D Staked Units"
    comment: "Rolling 30-day staked units for windowed ROI denominator."
    synonyms:
      - 30d handle
    format:
      type: number
      decimal_places:
        type: exact
        places: 2
    window:
      - order: Settlement Date
        range: trailing 30 day
        semiadditive: last
  - name: Trailing 30D Net Profit Units
    expr: SUM(source.net_profit_units)
    display_name: "Trailing 30D Profit (Units)"
    comment: "Rolling 30-day realized profit units."
    synonyms:
      - 30d pnl
    format:
      type: number
      decimal_places:
        type: exact
        places: 2
    window:
      - order: Settlement Date
        range: trailing 30 day
        semiadditive: last
  - name: Trailing 30D ROI
    expr: "MEASURE(`Trailing 30D Net Profit Units`) / NULLIF(MEASURE(`Trailing 30D Staked Units`), 0)"
    display_name: "Trailing 30D ROI"
    comment: "Rolling 30-day unit ROI composed via MEASURE() from 30-day profit and stake windows."
    synonyms:
      - rolling roi
    format:
      type: percentage
      decimal_places:
        type: exact
        places: 2
$$;
```

*(Note on Experimental Materialization: if latency across >10M historical simulations becomes material, add an `aggregated` materialized view over `[Season Week, Market Family, Generation Path]` keeping serverless compute billing bounded; avoid `materialization` until query volume justifies Lakeflow Declarative Pipelines refresh cost under Zero-Waste Doctrine.)*

---

## 3. Consumer Query Patterns (`MEASURE()`)

```sql
-- Rule: always wrap measures in MEASURE(), never call OVER() directly on MEASURE()
SELECT
  `Season Week`,
  `Market Family`,
  MEASURE(`Settled Picks`)        AS settled_picks,
  MEASURE(`Win Rate`)             AS win_rate,
  MEASURE(`Unit ROI`)             AS unit_roi,
  MEASURE(`Weighted Mean CLV pp`) AS clv_pp,
  MEASURE(`Mean Brier Score`)     AS brier_score,
  MEASURE(`Trailing 30D ROI`)     AS rolling_30d_roi
FROM ${catalog}.${schema}.gse_settled_performance
WHERE `Sport` = 'NFL'
  AND `Generation Path` = 'STAGE5_CARD_COMPILER'
GROUP BY ALL
ORDER BY `Season Week` DESC, settled_picks DESC;
```

---

## 4. Governed UC SQL Functions for Disqualified Kernels (Genie Surface #11)

Author these in `databricks-dbsql` (Python/Pandas UDF or SQL TVF) and validate parity to `< 1e-7` against `sovereign_v67_*.py` and `sovereign_v66_*.py` before registering on Genie:
1. `gse_eval_venn_abers_interval(model_probs ARRAY<DOUBLE>, outcomes ARRAY<INT>, query_prob DOUBLE) -> STRUCT<p0 DOUBLE, p1 DOUBLE, width DOUBLE>`
2. `gse_eval_reflected_smoothece(model_probs ARRAY<DOUBLE>, outcomes ARRAY<DOUBLE>, bandwidth DOUBLE) -> DOUBLE`
3. `gse_eval_grow_eprocess(model_probs ARRAY<DOUBLE>, outcomes ARRAY<DOUBLE>, alpha DOUBLE) -> STRUCT<max_e_val DOUBLE, final_e_val DOUBLE, drift_alarm BOOLEAN>`

---

## 5. Declarative Automation Bundle (`databricks.yml`) & Safe CLI Deploy

```yaml
# databricks.yml
bundle:
  name: gse_kpi_metric_views

variables:
  catalog:
    default: gse_prod
  schema:
    default: analytics
  warehouse_id:
    default: ""

resources:
  jobs:
    deploy_gse_settled_performance_mv:
      name: deploy_gse_settled_performance_mv
      parameters:
        - name: catalog
          default: ${var.catalog}
        - name: schema
          default: ${var.schema}
      tasks:
        - task_key: create_gse_settled_performance_metric_view
          sql_task:
            warehouse_id: ${var.warehouse_id}
            file:
              path: ../src/gse_settled_performance.metric_view.sql
```

```bash
# Deploy and execute via DAB (preserves exact YAML indentation inside $$...$$)
databricks bundle deploy --target prod --profile <PROFILE>
databricks bundle run deploy_gse_settled_performance_mv --target prod --profile <PROFILE>

# Verify metric view registration (metric views do NOT appear in SHOW VIEWS)
databricks experimental aitools tools query \
  "SELECT table_name, table_type FROM gse_prod.information_schema.tables WHERE table_schema = 'analytics' AND table_type = 'METRIC_VIEW'" \
  --profile <PROFILE>
```
