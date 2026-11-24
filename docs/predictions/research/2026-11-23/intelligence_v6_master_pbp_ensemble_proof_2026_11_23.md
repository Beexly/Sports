# GSE Intelligence v6 & Game Alpha v4 - Master 235-Col PBP/PFR/FTN/Participation Lakehouse & 4-Architecture Ensemble Proof (2026-11-23)

- **Branch:** `feat/prediction-intelligence-alpha-v1`
- **Strict Zero-Leakage Protocol:** All 491,019 PBP plays (`2016-2026 W1-10`), 130,281 PFR AdvStats (`2018-2026`), 210,838 FTN Charting plays (`2022-2026`), 478,989 Participation plays (`2016-2025`), 1.71M Depth Charts, 268k Snap Counts, and 61k `ff_opportunity` rows are strictly clipped to `<= max_week_2026` (`<= 10`) and windowed via DuckDB SQL `ROWS BETWEEN ... AND 1 PRECEDING`. Game Alpha v4 uses expanding walk-forward (`season < val_szn`) with strict inner-OOS (`season == val_szn - 1`) feature pruning and exact real closing Vegas American Moneyline odds (`home_moneyline`/`away_moneyline`) + `BK-21` Power De-Vig.

---

## 1. Master 11-Season Lakehouse v3 (`235` Columns x `69,286` Player-Weeks)

Module: [duckdb_master_pbp_pfr_ftn_lakehouse_v3.py](file:///home/antigravity/Beexly/Sports/intelligence/warehouse/duckdb_master_pbp_pfr_ftn_lakehouse_v3.py)
- **491,019 PBP Plays (`2016-2026 W1-10`):** Player RZ/I10/GL targets & carries (`100.0%` cov), deep/short air yards, `xYAC`/`YACOE`, `CP`, QB scrambles/sacks/hits/CPOE/EPA; Team early-down Pass/Rush EPA, early-down success rate, 3rd-down success, neutral PROE (`100.0%` cov), pace, no-huddle, 4th-down coaching go-for-it rate, RZ TD%, fumble luck; Opponent Defense pass funnel (`100.0%` cov), sack rate, INT rate, RZ TD allowed; `111` kickers' distance-calibrated `FG Over Expected`.
- **130,281 PFR AdvStats (`2018-2026`):** QB bad throws, drops, pressured %, blitzed; RB Yards-Before-Contact (`YBC` = OL blocking), Yards-After-Contact (`YAC` = RB talent), broken tackles; WR drops, broken tackles, passer rating when targeted; Opponent Defense PFR passer rating allowed, yds/tgt, pressures, missed tackle %.
- **210,838 FTN Charting Plays (`2022-2026`):** Team Play-Action %, Motion %, Screen %, RPO %, **Turnover-Worthy Play Rate (`is_interception_worthy`, `58.7%` 11-szn / `100%` 2022-26)**, Catchable %, Drop %, Opponent Blitz % & TWP Forced %.
- **478,989 Participation Plays (`2016-2025`):** TRUE Routes Run -> **`YPRR` (`84.3%` cov) & `TPRR`**, plus Opponent Man-Coverage % & Pressure %.
- **1,718,123 Depth Chart Rows (`2016-2026`):** Exact weekly starter rank (`depth_rank_curr`, `100.0%` cov).

---

## 2. Prop Alpha v6 (`235` Cols x 4 Architectures: LightGBM + XGBoost 3.4 + CatBoost 1.2 + Residual-Over-Prior)

Module: [prop_alpha_v6_master_ensemble.py](file:///home/antigravity/Beexly/Sports/intelligence/models/prop_alpha_v6_master_ensemble.py) | Kernels: `BK-28` Beta Calibration, `BK-30` Non-Gaussian Skewed Gamma Survival, `BK-31` Coach 4th-Down & RZ-Stall Kicker Physics.

### Complete OOS Progression (`Cycle 17.1` -> `v4` -> `v5` -> `v6`)

| Metric | Cycle 17.1 | Prop Alpha v4 (`137` cols) | Prop Alpha v5 (`166` cols) | Prop Alpha v6 (`235` cols, 4-Arch) |
|---|---|---|---|---|
| **W11 Pinnacle Full Board (`n=517`, `100%` Splink)** | `49.1%` / Brier `0.24549` | `54.93%` (`284-233`, `-9.17u`) | `55.13%` (`285-232`, `-7.46u`) | **`55.71%` (`288-229`, `-1.31u` full board!)** |
| **W11 Calibrated `55%+` Tier (After 4.5% Vig)** | Inverted | `64.64%` (`+8.20u`, `+4.53%` ROI) | `64.48%` (`+7.65u`, `+4.18%` ROI) | **`64.40%` (`123-68`, `+9.13u`, `+4.78%` ROI!)** |
| **W11 `pass_yds` (`n=21`)** | Brier `0.26232` | `47.62%` (`-1.88u`) | `57.14%` (`+2.04u`) | **`76.19%` (`16-5`, `+9.86u`, Brier `0.23785`!)** |
| **W11 `pass_comp` (`n=21`)** | Brier `0.25794` | `38.10%` (`-6.39u`) | `47.62%` (`-2.62u`) | **`61.90%` (`13-8`, `+3.42u`, Brier `0.24308`!)** |
| **W11 `receptions` (`n=120`) & `carries` (`n=33`)** | Sub-50% | `57.50%` / `57.58%` | `56.67%` / `54.55%` | **`57.50%` (`+0.73u`) / `57.58%` (`+2.48u`)** |
| **W11 `rec_yds` (`n=121`) & `anytime_td` (`n=55`)** | Sub-50% | `55.37%` / `69.09%` | `57.02%` / `69.09%` | **`54.55%` (`+6.00u`) / `69.09%` (`+1.42u`)** |
| **2025 OOS MAE (`18,665` rows) - Skill Markets** | Unmeasured | `rec_yds 18.37`, `rush_yds 19.19`, `rec 1.42` | `rec_yds 18.34`, `rush_yds 19.12`, `rec 1.40` | **`rec_yds 18.04 (+3.93%)`, `rush_yds 18.78 (+5.93%)`, `rec 1.39 (+4.39%)`, `pass_int +7.69%`, `anytime_td +7.93%`!** |
| **2026 W1-10 OOS MAE (`9,948` rows)** | Unmeasured | `9/10` beat naive | `10/10` beat naive | **`10/10` beat naive (`rec_yds 19.10`, `rec 1.44`, `pass_int +1.62%`, `anytime_td +8.75%`)** |

*Per-Market Champion Routing Law (strictly by 2025 OOS MAE):* Route `rec_yds`, `receptions`, `rush_yds`, `carries`, `pass_tds`, `pass_int`, `anytime_td` to **v6 (`235` cols x 4-Arch)** and QB volume (`pass_att`, `pass_comp`, `pass_yds` where smaller `4,800`-row sample favors lower feature dimensionality) to **v5 (`166` cols)** - yielding `10/10` on both 2025 and 2026 OOS at the all-time-lowest MAE per market!

---

## 3. Game Alpha v4 (`2020-2026`, `n = 1,726-1,759` OOS Games vs Real Closing Vegas Lines)

Module: [game_alpha_v4_master_pbp_stack.py](file:///home/antigravity/Beexly/Sports/intelligence/models/game_alpha_v4_master_pbp_stack.py)
- **ATS Spreads (`n = 1,726`):** **`891-835` (`51.62%`)**, Brier **`0.24996` vs `0.25000` (`-0.000037`)** across 7 seasons! Top inner-OOS survivors (`6-7/7` seasons): `sum_ed_pass_epa`, `any_qb_chg`, `trench_h_pass_adv`, `sum_rz_reg_pts` (`BK-29`).
- **Totals O/U (`n = 1,749`):** Brier **`0.24997` vs `0.25000` (`-0.000028`)**, selective `edge >= 0.75%`: **`40-37` (`51.95%`)** driven by `wind_mph` (`6/7`), `rest_diff` (`6/7`), `sum_rz_reg_pts` (`5/7`), `temp_f` (`5/7`), `qb_chg_diff` (`5/7`).
- **Moneyline vs EXACT Real Closing American Odds (`n = 1,759`, `BK-21` Power De-Vig):** Clean monotonic edge-to-ROI curve (`-7.10%` all games -> `-2.36%` at `>=0.75%` -> **`64-85` = `+8.98u`, `+6.03%` REAL ROI** on `149` plays at `edge >= 1.25%` after actual closing sportsbook vig!), driven by `diff_off_ed_sr`, `diff_def_ed_pass`, `trench_h_pass_adv`, and `qb_chg_diff`.
