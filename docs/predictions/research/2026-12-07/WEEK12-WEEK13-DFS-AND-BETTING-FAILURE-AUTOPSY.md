# Week 12 & Week 13 DFS and Betting Failure Autopsy (Play-By-Play Ground Truth)

- **Generated (UTC):** `2026-12-07T19:12:28.608147+00:00`
- **Scope:** Joins static W1-W10 nflverse baseline (`150` games, `26,246` plays) against newly ingested live ESPN play-by-play across ALL `42` completed W11-W13 games, `GARRETT_WEEK12_SUN_MON_50_ENTRY_DK_2026_11_29.json`, `week13-tnf-kc-la-postgame-settlement-and-lessons-2026-12-03.md`, and W13 Sunday results.

## 1. Root Cause #1: Blindness to Post-Week-10 Snap & Play-Calling Shifts

Before this build, local PBP (`pbp_2026_w1_w10.parquet`) terminated after Week 10 (`Nov 2026`). Top team play-calling shifts measured directly from Week 11-13 snaps:

| Team | W1-W10 Pass Rate | W11-W13 Pass Rate | Pass-Rate Shift |
|---|---:|---:|---:|
| `LAR` | 58.3% | 40.5% | -17.8% |
| `NYJ` | 58.4% | 41.8% | -16.5% |
| `JAX` | 51.5% | 66.8% | +15.3% |
| `ARI` | 63.1% | 49.5% | -13.6% |
| `TB` | 48.0% | 59.7% | +11.7% |
| `MIA` | 53.0% | 64.7% | +11.6% |
| `DAL` | 61.3% | 50.0% | -11.3% |
| `TEN` | 59.5% | 50.2% | -9.3% |
| `PIT` | 62.7% | 55.6% | -7.1% |
| `MIN` | 55.2% | 61.9% | +6.7% |

## 2. Root Cause #2: Week 12 50-Entry DK DFS Chalk Exposure vs Realized W12 Boxscores

| Player | Entries (/50) | Actual W12 Team | Actual W12 DK Pts | Realized ESPN Boxscore Line |
|---|---:|---|---:|---|
| `Jaxon Smith-Njigba` | 22 | `SEA` | 29.80 | pass 0y/0td/0int, rec 7/8t/138y/1td |
| `Jonathan Taylor` | 22 | `IND` | 35.90 | rush 21c/133y/2td, rec 3/4t/46y/0td |
| `Omarion Hampton` | 22 | `LAC` | 22.90 | rush 22c/100y/1td, rec 2/2t/19y/0td |
| `DeMario Douglas` | 22 | `NE` | 4.00 | rush 1c/2y/0td, rec 2/3t/18y/0td |
| `Jakobi Meyers` | 22 | `JAX` | 12.00 | rec 6/8t/60y/0td |
| `Ja'Marr Chase` | 22 | `CIN` | 2.50 | rec 1/5t/15y/0td |
| `Vikings` | 22 | `?` | 0.00 | 0 stats (DNP/DST/team defense/missing from W12 ESPN offensive boxscore) |
| `Mack Hollins` | 21 | `NE` | 12.20 | rec 3/3t/32y/1td |
| `Brenton Strange` | 20 | `JAX` | 10.80 | rec 5/5t/58y/0td |
| `Tyler Allgeier` | 18 | `ARI` | 16.60 | rush 21c/83y/0td, rec 1/1t/13y/1td |
| `Bucky Irving` | 15 | `TB` | 32.70 | rush 15c/144y/2td, rec 2/2t/13y/0td |
| `Tyler Warren` | 14 | `IND` | 12.30 | rec 6/9t/63y/0td |
| `Isaiah Likely` | 14 | `NYG` | 4.00 | rec 1/2t/30y/0td |
| `Nico Collins` | 14 | `HOU` | 19.20 | rec 6/8t/102y/0td |
| `Tony Pollard` | 13 | `TEN` | 14.20 | rush 20c/75y/0td, rec 5/5t/17y/0td |
| `Buccaneers` | 12 | `?` | 0.00 | 0 stats (DNP/DST/team defense/missing from W12 ESPN offensive boxscore) |
| `Chase Brown` | 12 | `CIN` | 4.00 | rush 12c/27y/0td, rec 1/2t/3y/0td |
| `Antonio Williams` | 11 | `WAS` | 7.20 | rec 4/4t/32y/0td |
| `Seahawks` | 11 | `?` | 0.00 | 0 stats (DNP/DST/team defense/missing from W12 ESPN offensive boxscore) |
| `Tommy DeVito` | 9 | `NE` | 15.72 | pass 188y/2td/1int, rush 2c/12y/0td |

## 3. Root Cause #3: Situational Box-Score Mirages & Market Grading Traps (W12-W13)

1. **Unconditioned Pass-Yds / Rec-Yds Inflation vs Penalty-Wiped & DPI Noise:** Across 192 games, `96` explosive >=15y plays (`2384` yds) were wiped by penalties while `213` DPI flags added `3324` invisible yards to passing efficiency that NEVER show up in player prop boxscores.
2. **Q4 Blowout Garbage-Time Distortion:** `1366` Q4 scrimmage snaps occurred at `|score_diff| >= 17`, inflating trailing WR/QB yardage totals and leading RB carry totals (`kneels = 309`) when game script actually drove usage.
3. **Goal-Line Vulture & Short-Field Turnover Artifacts:** `247` rushing TDs came from `<=5 yds` and `87` TDs came on short-field drives (`<=35 yds`), masking red-zone efficiency regressions.
4. **W13 TNF Market-Rule & Role Bifurcation (KC 17 @ LAR 10):** Verified `Nate Landman` 2 solo vs 5 combined tackles graded Underdog Solo-only (loss on un-audited T+A line); `Travis Kelce` `3/7` for `14 yds` ADOT decoy trap; `Blake Corum` `19c/107y` vs `Kyren Williams` `4c/14y` hot-hand flip; `Emmett Johnson` `3 rec/32y` on `1` carry. Zero props should ever project solo tackles using combined tackle priors or backup carries using receiving snap %. 
5. **Corrective Action Locked:** Every projection pipeline MUST query up-to-the-minute W1-W13 ESPN snap logs (`pbp_2026_w11_w13_espn_snaps.parquet`), weight strictly by neutral score state (`abs(diff)<=6`, Q1-Q3), separate solo vs T+A markets, and discount W1-10 priors whenever W11-13 pass-rate/snap-share shift exceeds `>= 5.0%`.
