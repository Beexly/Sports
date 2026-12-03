# Week 13 TNF (KC @ LA) Upgraded 360 Deep Research & Personal Bet Sheet

- **Date (UTC):** `2026-12-03T22:43:02Z`
- **Matchup:** Kansas City Chiefs (8-3) at Los Angeles Rams (7-4) -- SoFi Stadium (Indoor Dome, 70F, 0 mph wind)
- **Ledger Seal SHA-256:** `2804b3f7eecf5e67a73edd193e0e399a14b05156ed9656b7ac9d9fea6384c180`

---

## 1. Deep-Research Delta (Why the Re-Run Shifted Sharply From Earlier Today)

Six concrete intelligence, data, and optimization upgrades were added, wired, tested, and executed end-to-end before generating this updated 360 board:

1. **Fresh 2026-12-03 `nflverse` Week 12 Data (Up From Week 10):**
   - Refreshed `play_by_play_2026.parquet` (`31,236` plays, max week `12`), `stats_player_week_2026.parquet` (`12,445` rows), `snap_counts_2026.parquet` (`16,709` rows), and `ftn_charting_2026.parquet` (`30,324` rows).
   - Recency L4 (`Weeks 9-12`) defense surge: **KC defense allowed `-0.1941` EPA/play** (full season `-0.0785`), and **LA defense allowed `-0.2177` EPA/play** (full season `-0.0793`).
2. **Double-WR IR Vacuum on Los Angeles + OL Attrition vs Myles Garrett on KC:**
   - Merging ESPN event summary + live team roster IR arrays confirmed **both** `Puka Nacua` (`IR 2026-11-22`, 102.1 rec yds/g, 13.3 tgt/g) **and** `Davante Adams` (`IR 2026-11-28`, 80.0 rec yds/g, 8.2 tgt/g) are out, along with `TE Davis Allen` (IR), `TE Terrance Ferguson` (IR), and starting `C Coleman Shelton` (Out).
   - POT Sinkhorn optimal transport redistributed `49.0pct` vacated LA target share onto `Tyler Higbee` (`23.6pct`), `Konata Mumpfield` (`21.6pct`), `Kyren Williams` (`19.6pct`), and `Tutu Atwell` (`15.7pct`).
   - On Kansas City, starting `G Trey Smith` (Out) and `OT Jaylon Moore` (Out) sit against active LA pass rusher `Myles Garrett` (`1.00` sacks/g over L3 games with LA).
3. **Kicking & Officiating Updates:**
   - **Chiefs Starting Kicker Change:** KC benched struggling `Harrison Butker` (`15/23` = `65.2pct` FGs in 2026) and elevated veteran `Justin Tucker` to start Week 13 TNF (verified on ESPN active roster and DraftKings lines).
   - **Referee Crew:** Veteran `Carl Cheffers` crew assigned (`~62pct` historical home-win clip with elevated road pre-snap/line penalty rate), included as a bounded `-0.025` home-advantage factor in Stage 2.
4. **Live TypeScript Stage 1B Cognitive Router Wired Direct:**
   - Replaced static Stage 2 shrinkage with live execution of `run_ts_prediction_and_mcp_engines.ts --season 2026 --week 13 --game KC@LA` (`1,640` equation matrix, `22/22` situational streams, `80` firewall rules, Merkle `512eb0a54a659346...`, Stage D James-Stein shrinkage `0.671478`, log-odds delta `-0.030793`).
5. **Live 363-Market DraftKings Nash v1 360 Board + ActionNetwork 7-Book Splits + 2026 NGS:**
   - Replaced zero-two-sided ESPN `propBets` with live DraftKings Nash v1 API across all 20 categories (`363` strictly two-sided markets + `533` one-sided milestone markets excluded cleanly without synthetic juice).
   - **ActionNetwork 7-Book Reverse Line Movement:** Total opened at `47.5` and dropped `-4.0` points to `43.5` despite `69pct` of tickets and `72pct` of money backing the Over (`total_rlm_under_detected: true`). Spread moved `-5.0` points from opening `KC +3.5` to consensus `KC -1.5`.
   - **Live 2026 Next Gen Stats (`gsis_id` joined):** `Patrick Mahomes` (`-0.53` CPOE), `Matthew Stafford` (`+0.54` CPOE), `Travis Kelce` (`3.79` yds sep), `Rashee Rice` (`3.88` yds sep), `Kenneth Walker III` (`+253.9` RYOE).
6. **Simultaneous Correlated Portfolio Kelly Optimizer (`SLSQP`) & `pyvinecopulib` D-Vine SGPs:**
   - Maximized expected log-wealth jointly across `10,000` entropic trajectories rather than sizing correlated legs independently.

---

## 2. Updated Core Simulation Summary (`10,000` Conserved Worlds + `128`-Snap JEV)

- **JEV Live Snap Spine (`~typesafe/jev-latest`):** `128` snaps across `20` drives, cost `$0.00693`, pressure disruption `noul` `0.28..0.48` (mean `0.3673`).
- **Kansas City Score:** Mean `19.55` | Median `19.9` (`q10..q90`: `6.95..30.8`)
- **Los Angeles Score:** Mean `16.28` | Median `16.9` (`q10..q90`: `6.95..27.8`)
- **Combined Total:** Mean `35.83` | Median `34.75` (`q10..q90`: `20.85..51.65`)
- **Projected Margin (`KC - LA`):** Mean `+3.26` | Median `+3.0` | **KC Win Prob:** `60/100` | **LA Win Prob:** `40/100`

---

## 3. Main Game Markets (Shin De-Vig + Class B Conjunction Gate)

| Market | Live Odds | Model P (Clamped) | Fair P (Shin) | Edge | EV | Confidence | Decision |
|---|---|---|---|---|---|---|---|
| Total UNDER 43.5 | -112 / -107 | 0.7198 | 0.5057 | +0.2141 | +32.13pct | 70/100 | PLAY |
| Moneyline KC Chiefs | -113 / -105 | 0.5963 | 0.5092 | +0.0871 | +14.15pct | 60/100 | PLAY |
| Spread KC Chiefs -1.5 | +101 / -121 | 0.5377 | 0.4750 | +0.0627 | +9.26pct | 54/100 | PLAY |
| Spread LA Rams +1.5 | -121 / +101 | 0.4623 | 0.5250 | -0.0627 | Negative | 46/100 | PASS |
| Total OVER 43.5 | -107 / -112 | 0.2802 | 0.4943 | -0.2141 | Negative | 28/100 | PASS |
| Moneyline LA Rams | -105 / -113 | 0.4037 | 0.4908 | -0.0871 | Negative | 40/100 | PASS |

---

## 4. Updated 360 Category Best Plays (`200` Conserved Markets Priced, `154` PLAY / `46` PASS)

| Category | Top Qualified Play | Odds | Floor/Med/Ceil | Conf | Edge | EV |
|---|---|---|---|---|---|---|
| Game Lines | Total UNDER 43.5 | -112 | 20.9 / 34.8 / 51.7 | 70/100 | +0.1923 | +32.13pct |
| Halves | Total 1st Half UNDER 20.5 | -108 | 10.1 / 16.9 / 25.0 | 69/100 | +0.1979 | +33.75pct |
| Quarters | 1st Quarter Moneyline KC Chiefs | -108 | - | 59/100 | +0.0914 | +13.03pct |
| Team Props | LA Rams Team Total TDs UNDER 2.5 | -154 | - | 78/100 | +0.2000 | +27.97pct |
| Passing Props | Stafford Longest Comp UNDER 31.5 | -112 | - | 70/100 | +0.2000 | +31.67pct |
| Rushing Props | Blake Corum Rushing Att UNDER 15.5 | +102 | 7.5 / 11.6 / 17.0 | 66/100 | +0.2000 | +34.31pct |
| Receiving Props | Colby Parkinson Receptions UNDER 2.5 | +122 | 0.5 / 1.5 / 3.2 | 62/100 | +0.2000 | +37.93pct |
| Receiving Props | Tyler Higbee Receptions OVER 3.5 | +110 | 2.7 / 4.8 / 7.8 | 65/100 | +0.2000 | +35.75pct |
| Special Teams | Brandon McManus PATs Made UNDER 1.5 | +142 | - | 50/100 | +0.1199 | +21.92pct |
| Defensive / IDP | Alohi Gilman Assists UNDER 2.5 | -147 | - | 74/100 | +0.1757 | +24.09pct |
| H2H Player Props | Corum + Walker Combined Rush UNDER 137.5 | -111 | - | 70/100 | +0.2000 | +32.43pct |

---

## 5. Liquid Core Simultaneous Portfolio Kelly Allocation (`10.0u` Max Game Exposure)

Naive uncorrelated sizing across the 14 liquid core selections totaled `41.29u`. Solving simultaneous log-utility over the `10,000`-world correlation matrix trimmed redundant script exposure by `75.8pct` to `10.00u` total (`90.5pct` probability of profitable night, `5pct` VaR `-1.88u`, expected portfolio ROI `+67.25pct`):

| Leg | Odds | Naive Kelly | Correlated Kelly | Cut | Why Sized Here |
|---|---|---|---|---|---|
| Colby Parkinson Receptions UNDER 2.5 | +122 | 3.00u | 3.00u | 0.0pct | Best LA target-concentration fades |
| Tyler Higbee Receptions OVER 3.5 | +110 | 3.00u | 3.00u | 0.0pct | Highest Sinkhorn beneficiary from IR WRs |
| Blake Corum Rushing Att UNDER 15.5 | +102 | 3.00u | 3.00u | 0.0pct | Trailing script + Kyren split cap |
| Patrick Mahomes Rushing Yds UNDER 10.5 | -112 | 3.00u | 0.77u | 74.3pct | Low scramble baseline (`9.3` avg) |
| CJ Daniels Receptions UNDER 0.5 | +175 | 3.00u | 0.23u | 92.4pct | Depth WR4 low snap path |
| Total UNDER 43.5 / KC ML / KC -1.5 / K / IDP | - | 26.29u | 0.00u | 100.0pct | Positively correlated with top-5 prop core; substitute `Total UNDER 43.5 (-112)` cleanly if high limits desired |

---

## 6. `pyvinecopulib` D-Vine Correlated SGP Benchmarks

- **Trench Warfare Under Script (`Myles Garrett OVER 0.75 Sacks` + `1H Under 20.5` + `Under 43.5`):** `36.3pct` blended joint hit prob (`1.41x` lift vs independence) -> **Fair Odds `+176` | Bet only at `+197` or better.**
- **Chiefs Control + Kelce Chain-Mover Script (`Mahomes OVER 246.5` + `Kelce OVER 48.5` + `KC ML`):** `18.4pct` blended joint hit prob (`1.83x` lift) -> **Fair Odds `+442` | Bet only at `+495` or better.**
- **Rams Underdog Script (`Corum OVER 70.5` + `Under 43.5` + `LA +1.5`):** `6.0pct` blended joint hit prob (`1.64x` lift) -> **Fair Odds `+1580` | Bet only at `+1770` or better.**

---

## 7. Sources & References

1. ESPN Live NFL Summary, Injuries & Team Rosters (`event=401873096`, `kc`, `lar`, retrieved 2026-12-03).
2. `nflverse` 2026 CC-BY Play-by-Play, Player Stats, Snap Counts & FTN Charting through Week 12 (2026-12-03 release).
3. NFL Next Gen Stats Statboard API (`passing`, `receiving`, `rushing`, season 2026 REG, joined via `gsis_id`).
4. DraftKings Nash v1 Sportscontent API (`events/34118094`, 20 categories, `363` two-sided markets, `533` one-sided milestones).
5. ActionNetwork NFL Week 13 Multi-Book Consensus & Splits (`game=291008`, 7 books, 2026-12-03).
6. FootballZebras Week 13 Referee Assignment (`Carl Cheffers`) & FOX Sports / NFL.com Week 13 KC Kicker Roster Elevation (`Justin Tucker` / `Harrison Butker`).
7. Multivariate Portfolio Kelly, Shin De-Vigging, and D-Vine Copula SGP Pricing Methodology.
