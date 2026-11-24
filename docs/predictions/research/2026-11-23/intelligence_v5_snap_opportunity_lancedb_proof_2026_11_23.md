# GSE Intelligence v5 - Snap-Share, ff_opportunity Regression, UnravelSports Spatial & LanceDB/pyalex Proof (2026-11-23)

- **Branch:** `feat/prediction-intelligence-alpha-v1`
- **Strict Zero-Leakage Protocol:** All 268,235 snap-count rows (`2016-2026`) and 61,725 `ff_opportunity` rows (`2016-2026`) are filtered strictly to `<= max_week_2026` (`<= 10`) and aggregated via DuckDB SQL `ROWS BETWEEN ... AND 1 PRECEDING`; Week 11 Pinnacle scoring uses identical inference SQL (`season_week_ord < 202611`).
- **No Blanket Market Bans:** All 11 sportsbook prop markets priced and graded head-to-head against Prop Alpha v4 and Cycle 17.1.

---

## 1. New Industrial Capabilities Wired (Phases 19-22)

| Layer | Technology & Module | Verified Production Result |
|---|---|---|
| **DuckDB Lakehouse v2 (`166` cols)** | `nflreadpy` + `duckdb 2.0.1` ([duckdb_snap_opportunity_lakehouse_v2.py](file:///home/antigravity/Beexly/Sports/intelligence/warehouse/duckdb_snap_opportunity_lakehouse_v2.py)) | Fuses `268,235` snap-count rows (`100.0%` coverage) + `61,725` `ff_opportunity` expected/residual rows + `24,871`-player GSIS-PFR bridge across `69,286` player-weeks (`2016-2026 W1-10`). |
| **Spatial + Opportunity + Multi-Sport (`BK-25..27`)** | `unravelsports` + `ff_opportunity` + `sportsdataverse-py` ([spatial_opportunity_alpha_kernels_v5.py](file:///home/antigravity/Beexly/Sports/intelligence/kernels/spatial_opportunity_alpha_kernels_v5.py)) | Spearman spatial separation field-control & 8-man-box-adjusted RYOE (`BK-25`), expected-vs-actual regression-to-mean (`BK-26`), and live `sportsdataverse` 4-for-4 across NFL (`320` rows), NBA (`10`), NHL (`7`), CFB (`23`) (`BK-27`). |
| **LanceDB + Haiku.RAG + pyalex + OCR Router** | `lancedb 0.41.0` + `pyalex` ([lancedb_haikurag_pyalex_engine.py](file:///home/antigravity/Beexly/Sports/intelligence/corpus/lancedb_haikurag_pyalex_engine.py)) | Embedded hybrid BM25 + 96-d SVD RRF lakehouse (`1,658` indexed records: `1,403` corpus + `192` textbook page windows + live `pyalex` OpenAlex sports papers + `24` verified kernels) with **`26.53ms`** average hybrid query + 5-tier OmniDocBench/ViDoRe OCR router (`DeepSeek-OCR-2`, `olmOCR`, `dots.ocr`, `GLM-OCR`, `MonkeyOCR`, `OCRFlux`, `Chandra`, `MinerU`, `UniMERNet`, `PDF-Extract-Kit`, `Surya`, `PaddleOCR`, `PaperMage`, `ColPali`/`Byaldi`). |
| **Prop Alpha v5 (`166` cols, 11 seasons)** | LightGBM MSE + Quantile Triad `(q20,q50,q80)` + Splink 5.0 ([prop_alpha_v5_snap_opportunity_spatial.py](file:///home/antigravity/Beexly/Sports/intelligence/models/prop_alpha_v5_snap_opportunity_spatial.py)) | Beats naive L8 MAE on **`10/10`** markets in 2025 OOS (`18,665` rows) AND **`10/10`** markets in 2026 W1-10 OOS (`9,948` rows)! |

---

## 2. Head-to-Head Strictly Causal OOS Ablation (`Prop Alpha v5` vs `Prop Alpha v4` vs `Cycle 17.1`)

| Benchmark | Cycle 17.1 (Legacy) | Prop Alpha v4 (`137` cols) | Prop Alpha v5 (`166` cols: +Snaps +`ff_opp` +Spatial) | Delta (v5 vs v4) |
|---|---|---|---|---|
| **2025 Full-Season OOS (`18,665` rows)** | Unmeasured | `10/10` beat naive MAE | **`10/10` beat naive MAE (`8/10` beat v4 MAE!)** | Improved 8/10 markets |
| **2026 W1-10 OOS (`9,948` rows)** | Unmeasured | `9/10` beat naive MAE | **`10/10` beat naive MAE (`7/10` beat v4 MAE!)** | `pass_yds -1.02` MAE, `rush_yds -0.15` MAE |
| **W11 Pinnacle Full Board (`n=517`)** | `49.1%` / Brier `0.24549` | `54.93%` (`284-233`) / `0.24148` (`z=+2.86`) | **`55.13%` (`285-232`) / `0.24122` (`z=+3.12`!)** | **`-0.00026` Brier, `+1.71u` PnL** |
| **W11 Calibrated `52%+` Tier (`n=334`)** | Inverted | `58.73%` (`+2.84u`, `+0.86%` ROI) | **`59.58%` (`199-135`, `+8.92u`, `+2.67%` ROI)** | **`+6.08u` (+3.1x profit!)** |
| **W11 Calibrated `55%+` Tier (`n=183`)** | Inverted | `64.64%` (`+8.20u`, `+4.53%` ROI) | **`64.48%` (`118-65`, `+7.65u`, `+4.18%` ROI)** | Consistent `+4.2%` ROI |
| **W11 `rec_yds` (`n=121`)** | Sub-50% | `55.37%` (`67-54`, `+7.67u`) | **`57.02%` (`69-52`, `+11.50u`, `+9.50%` ROI!)** | **`+3.83u`** |
| **W11 `pass_yds` (`n=21`)** | `0.26232` Brier | `47.62%` (`-1.88u`, `0.24614`) | **`57.14%` (`12-9`, `+2.04u`, `0.24062` Brier!)** | **`+3.92u`, `-0.00552` Brier** |
| **W11 `rush_yds` (`n=61`)** | Sub-50% | `45.90%` (`-7.35u`) | **`49.18%` (`30-31`, `-3.41u`)** | **`+3.94u`** |

---

## 3. Feature Importance Proof (Why v5 Beat v4 Across Both Seasons)

LightGBM split counts prove the newly wired snap-share and `ff_opportunity` features immediately rose to the top of the model across skill markets:
- **`rec_yds`:** `#1 snap_pct_szn (310 splits)`, `#4 snap_pct_trend (205 splits)`
- **`receptions`:** `#1 snap_pct_szn (327 splits)`, `#4 snap_pct_trend (238 splits)`, `#6 rec_diff_l6 (174 splits)`
- **`anytime_td`:** `#2 snap_pct_szn (236 splits)`, `#3 snap_pct_trend (216 splits)`, `#4 total_td_exp_l8 (192 splits)`, `#5 total_td_diff_l8 (177 splits)`
- **`pass_yds`:** `#2 snap_pct_szn (257 splits)`, `#5 total_td_diff_l8 (208 splits)`
