# Week 13 TNF (KC @ LA) Red-Team Audit & Upgraded 360 Deep Research Bet Sheet

- **Red-Team Revision UTC:** `2026-12-03T23:39:17Z` (Original run: `2026-12-03T22:43:02Z`)
- **Kickoff:** Thursday Dec 3, 2026 -- `7:15 PM CT` (`8:15 PM ET`, SoFi Stadium, Indoor Dome 70F, 0 mph wind)
- **Matchup:** Kansas City Chiefs (8-3) at Los Angeles Rams (7-4)
- **Ledger Seal SHA-256:** `bc90588d630f62989f86ae363b4afee03b1826851d29a8b3b2d63239118db3aa`
- **Active Storefront Merkle Root:** `01dd4ff80facdd3d3cfc3d7adb0b4836def1393dd1bc0ed1c56caefb75eb0b47`

---

## 1. Red-Team Executive Summary & Primary-Source Verifications

Before Garrett places personal bets, every play, simulation input, and all 20 DraftKings categories were red-teamed directly against live ESPN rosters (`kc`, `lar`), live ESPN `summary?event=401873096`, Weeks 1-12 `stats_player_week_2026.parquet` actual box scores, live DraftKings Nash v1 API, and ActionNetwork 7-book consensus splits:

1. **Motif Flag `(a)` -- LA Kicker `Brandon McManus` PATs UNDER 1.5 (+141): `KILLED`**
   - **Roster Check:** `ESPN lar/roster` verifies `PK Brandon McManus` is **Active** with empty injury list (`PK Joshua Karty Active`, `PK Blake Grupe IR`).
   - **Box-Score Check (`stats_player_week_2026.parquet`):** McManus made `3` PATs (W8), `2` PATs (W9), `4` PATs (W10), and `2` PATs (W12) -- **`0` games under 1.5 PATs (`2.75` avg)** and `11/11` PATs (`100pct`).
   - **Engine Fix Check:** Fixing the Stage 2/3B triple-injury penalty raised LA's projected points from `16.28` -> **`19.35`** and pushed `McManus PAT UNDER 1.5` to **`PASS`** (`median 2.0`, `model_p 0.411` vs `fair_p 0.385`, `edge +0.0257 < 0.045`, `-0.92pct EV`).
2. **Motif Flag `(b)` -- KC Kicker `Justin Tucker` Starts / `Harrison Butker` Benched: `VERIFIED TRUE`**
   - **Primary Evidence:** Live `ESPN kc/roster` shows both `PK Harrison Butker (Active)` and `PK Justin Tucker (Active)`. Cross-checked news reports (NFL.com, FoxSports, SFGate, ProFootballRumors, Yardbarker) confirm Kansas City benched Harrison Butker (`15/23` = `65.2pct` FGs in 2026, missed 46-yd FG vs Buffalo Week 12) and elevated `Justin Tucker` as starting K1 for Week 13 TNF.
   - **Live Market Proof:** DraftKings Cat `1743` hangs active two-sided kicking props strictly for **`Justin Tucker`** (`FG O/U 1.5 -122/-104`, `PAT O/U 1.5 -190/+148`, `Kicking Pts O/U 6.5 -135/+106`) with zero lines posted on Butker.
3. **Critical Simulation Bug Found & Closed -- Triple-Counted Stage 2 + Stage 3B Injuries:**
   - Earlier `run_week13_tnf_kc_la_5stage_jev.py` counted stale historical IR linemen (`Josh Simmons`, `Matt Waletzko`, `Bill Murray`, `Dylan McMahon`) and `Jordan Whittington` (`IR 2026-11-11`) already priced into Season+L4 EPA, applied `-0.165` coverage penalty (`home_off_epa_adj = -0.0708`), AND passed `la_inj_flags = ["WR1", "WR2", "OL"]` / `kc_inj_flags = ["OL", "OL"]` into `simulate_matchup_pbp()` -- triple-penalizing LA down to `16.28` pts (`35.83` total).
   - Fixed via one-owner non-duplicated injury accounting (`kc_inj_flags=[]`, `la_inj_flags=[]` when Stage 2 owns `combined_load_bearing_priors`, filtering to fresh post-`2026-11-18` IR + `Out` statuses). Total shifted back to realistic **`41.87` mean (`41.7` median: KC `22.52` / LA `19.35`)**.
4. **Critical Prop Vector Bugs Found & Closed:**
   - **Higbee Sinkhorn Hallucination:** Replaced unconstrained `Tyler Higbee 23.6pct` TE target funnel with W8-12 usage (`Mumpfield` WR1 `23.7pct`, `Kyren` `18.6pct`, `Tutu` `16.9pct`, `Higbee` `13.6pct` with real `42.9pct` catch rate, `Parkinson` `10.2pct`, `Corum` `6.8pct`, `Xavier Smith` `5.1pct`, `CJ Daniels` `3.4pct`, `Max Klare` `1.7pct`).
   - **LA Backfield Split:** Corrected hardcoded `48pct/48pct` rush split to match W10 & W12 actual usage (`Blake Corum 60pct` vs `Kyren Williams 36pct`: W10 `17` vs `12` att; W12 `32` vs `12` att).
   - **QB Longest Completion Bug:** Replaced single-receiver `wr1_longest_rec * 1.12` (which gave Stafford `14.9y` median!) with `np.maximum.reduce` across all active team receivers (`Stafford median = 37.8y`, killing fake `Under 31.5`).
   - **Discrete NFL Quarter/Half Scoring:** Replaced continuous fractional `away_1q_score` (`q10 = 2.1`, causing `(aw_1q > 0)` to hit 99pct!) with conserved multinomial discrete TDs + FGs (`0, 3, 6, 7...`), killing fake `+1020 Both Teams Score Every Quarter (+168.6pct EV)`.

---

## 2. Line-by-Line Red-Team Verdict on Original Bet Sheet Picks

| Original Pick (Pre-Red-Team) | Odds Then -> Now | Verdict | Primary Evidence & Re-Derived Number |
|---|---|---|---|
| **Total UNDER 43.5** | `-112 -> -117 / -102` | **`KILLED`** | Projected total rose `35.83 -> 41.87` (`median 41.7`) once triple-injury penalty was fixed + market steamed juice to `-117`. `model_p 0.5388` vs `fair_p 0.5171` (`edge +0.0217`, `-0.95pct EV`) -> **`PASS`** |
| **Blake Corum Rush Att UNDER 15.5** (`3.00u`) | `+102 -> +102 / -130` | **`KILLED`** | Contradicts primary `stats_player_week_2026.parquet`: Corum logged **`17` carries (`100` yds) in W10** and **`32` carries (`184` yds) in W12** (with Puka Out). Do NOT fade bellcow volume behind injured WRs + C out |
| **Tyler Higbee Receptions OVER 3.5** (`3.00u`) | `+110 -> +114 / -146` | **`KILLED`** | Higbee had **`1, 3, 1, 1` catches (`42.9pct` catch rate)** in W8-W12 (`0/4` games over `3.5`). Re-derived median = `2.2` -> **`FLIPPED to UNDER 3.5 (-146)`** |
| **Tyler Higbee Rec Yds OVER 30.5** | `-109 -> -111 / -113` | **`KILLED`** | Higbee had **`14, 13, 17, 14` yds** in W8-W12 (`0/4` games over `17` yds!). Re-derived median = `26.5` -> **`FLIPPED to UNDER 29.5 (-113)`** |
| **Brandon McManus PATs UNDER 1.5** | `+142 -> +141 / -181` | **`KILLED`** | Active K1 (`2, 4, 2, 3` PATs W8-W12; `0/4` games under `1.5`). Re-derived `PASS` (`median 2.0`, `edge +0.0257`, `-0.92pct EV`) |
| **Matthew Stafford Longest Comp UNDER 31.5** | `-112 -> -112 / -116` | **`KILLED`** | Simulator vector only pulled `WR1` instead of `MAX` over all receivers (`14.9y` bug). Fixed median = `37.8y` -> **`FLIPPED to OVER 31.5 (-116)`** |
| **Total 1st Half UNDER 20.5** | `-108 -> -108 / -111` | **`KILLED`** | Re-derived 1H discrete mean/median = `20.0`, `model_p 0.504` vs `fair_p 0.497` (`edge +0.0076`, `-2.90pct EV`) -> **`PASS`** |
| **Colby Parkinson Receptions UNDER 2.5** (`3.00u`) | `+122 -> +103 / -132` | **`DOWNGRADED`** | W9-12 catches = `4, 2, 2` (2 of 3 under), BUT `TE Davis Allen` & `TE Terrance Ferguson` went on IR `11-23/11-28` + line cut `+122 -> +103`. No longer a `3.00u` hammer (`median 2.0`, keep `PASS`/small only if taking alt) |
| **CJ Daniels Receptions UNDER 0.5** (`0.23u`) | `+175 -> +176 / -228` | **`CAUTION / OPTIONAL`** | Caught `1/22` (2 tgts) in W10 (`1` career game log in 2026); with Nacua+Adams+Whittington all IR he is active WR3/4. Keep off core bet sheet despite `+31.2pct` EV model signal |
| **Both Teams Score 10+ Points No** | `+544 -> +487` | **`DOWNGRADED`** | Model `21.7pct` vs fair `14.1pct`, high-variance `+487` tail lottery (`22/100`), excluded from liquid Portfolio Kelly |
| **Moneyline KC Chiefs** | `-113 -> -108 / -110` | **`SURVIVED (UPGRADED)`** | LA took late public/steam to flip to `-110` fav -> **BETTER price on KC `-108`**! `model_p 0.5985` vs `fair_p 0.4977` (`+0.1008` edge, `A+`, **`1.00u`**) |
| **Spread KC Chiefs -1.5** | `+101 -> +106 / -127` | **`SURVIVED (UPGRADED)`** | Moved from `+101 -> +106` plus-money! `model_p 0.5429` vs `fair_p 0.4630` (`+0.0799` edge, `STRONG_PLAY`, **`0.75u`**) |
| **Patrick Mahomes Rush Yds UNDER 10.5** | `-112 -> -109 / -115` | **`SURVIVED`** | W8-12 actual: `6, 8, 15, 0, 2` (`4/5` games under `10.5`). `median 4.0`, `model_p 0.672` vs `fair_p 0.493` (`+0.1782` edge, `67/100`, **`1.50u`**) |
| **Alohi Gilman Assists UNDER 2.5** | `-147 -> -141 / +108` | **`SURVIVED`** | W7-12 assists: `4, 4, 1, 2, 2, 2` (`4/6` games <= `2`). `median 1.0`, `model_p 0.699` vs `fair_p 0.552` (`+0.1473` edge, `70/100`) |
| **LA Rams Team Total TDs UNDER 2.5** | `-154 -> -154 / +120` | **`SURVIVED`** | Model `median 2.0` (`p=0.705` vs `fair 0.576`, `+0.1289` edge) with Nacua+Adams+Allen+Shelton Out (`1.00u` core substitute if betting game script) |

---

## 3. Red-Teamed Final Personal Bet Sheet (Ready to Place Pre-Kickoff)

Every selection below survived box-score cross-verification (`stats_player_week_2026.parquet`), live roster verification, and live two-sided DraftKings Nash Shin de-vig (`2026-12-03T23:37:13Z`). Never bet `Xavier Worthy Over 17.5` (`0, 38, 0` L3) or `Blake Corum Under` (`17, 32` att L2).

### Tier 1 -- Official Storefront Sniper-5 Card & Core Bets (Zero Broken Legs)

| # | Category | Selection | Live DK Odds | Fair P -> Model P | Edge / EV | Box-Score Proof (W8-W12) | Sizing |
|---|---|---|---|---|---|---|---|
| 1 | `Game Lines` | **Moneyline KC Chiefs** | `-108` (vs `-110`) | `0.4977 -> 0.5985` | `+0.1008` / `+10.99pct` | Chiefs `+0.0643` adj EPA vs LA missing Nacua+Adams+Allen+Shelton (`60/100`) | **`1.00u`** |
| 2 | `Game Lines` | **Spread KC Chiefs -1.5** | `+106` (vs `-127`) | `0.4630 -> 0.5429` | `+0.0799` / `+8.22pct` | Median KC `+3.0` (`mean +3.16`); plus-money dog value on road fav (`54/100`) | **`0.75u`** |
| 3 | `Rushing Props` | **Patrick Mahomes Rush Yds UNDER 10.5** | `-109` (vs `-115`) | `0.4933 -> 0.6716` | `+0.1782` / `+28.77pct` | Actual W8-12: `6, 8, 15, 0, 2` yds (`4/5` under; `median 4.0`, `67/100`) | **`1.50u`** |
| 4 | `Receiving Props` | **Rashee Rice Rec Yds OVER 42.5** | `-114` (vs `-110`) | `0.504 -> 0.630` | `+0.1255` / `+18.26pct` | Actual W8-11: `53, 49, 82, 53`, W3 `88` (`5/6` S26 games over `48`; `median 54.0`, `rat 76.65`) | **`1.00u`** |
| 5 | `Receiving Props` | **Emmett Johnson Rec Yds OVER 15.5** *(or Rush+Rec OVER 42.5 `-114`)* | `-112` (vs `-112`) | `0.500 -> 0.662` | `+0.1619` / `+25.29pct` | Actual W8-12 Rec: `128, 0, 70, 38, 24` (`4/5` over `23` yds, `rat 76.31`; Rush `28.9` med + Walker returning) | **`1.00u`** |

### Tier 2 -- Verified Supplemental Liquid Props (Diversified Across Passing / Receiving / Kicking / IDP)

| # | Category | Selection | Live DK Odds | Fair P -> Model P | Edge / EV | Box-Score / Live Roster Proof | Sizing |
|---|---|---|---|---|---|---|---|
| 6 | `Receiving Props` | **Travis Kelce Rec Yds OVER 47.5** | `-112` (vs `-112`) | `0.500 -> 0.572` | `+0.0723` / `+8.32pct` | Actual W8-12: `67, 72, 30, 74, 71` (`4/5` over `66` yds; `median 53.8`, `rat 76.31`) | `0.75u` |
| 7 | `Receiving Props` | **Tutu Atwell Rec Yds OVER 7.5** | `-112` (vs `-112`) | `0.500 -> 0.680` | `+0.1800` / `+28.71pct` | Actual W8-10: `52, 16, 31` (`3/3` over `7.5`; Puka+Adams+Whittington all IR, `rat 75.40`) | `0.75u` |
| 8 | `Passing Props` | **Patrick Mahomes Pass TDs OVER 1.5** | `+107` (vs `-137`) | `0.453 -> 0.568` | `+0.1159` / `+17.66pct` | Actual W8-11: `3, 2, 5, 3` (`4/5` over `1.5` indoors at SoFi) | `0.75u` |
| 9 | `Special Teams` | **Justin Tucker Kicking Pts OVER 6.5** *(or FG Made OVER 1.5 `-122`)* | `-135` (vs `+106`) | `0.544 -> 0.625` | `+0.0800` / `+8.71pct` | Elevated KC K1 indoors at calm 70F SoFi (`median 9.0` pts, `2.0` FGs) | `0.50u` |
| 10 | `Defensive / IDP` | **Chamarri Conner Solo Tackles UNDER 2.5** | `+132` | `0.415 -> 0.580` | `+0.1650` / `+23.38pct` | Actual W7-12 solo tackles: `2, 3, 3, 0, 0, 2` (`4/6` games <= `2`) | `0.50u` |

*(Optional correlated SGP if offered better than Fair Odds `+326`: `Chiefs Control + Kelce Chain-Mover Script`: `Mahomes OVER 246.5` + `Kelce OVER 48.5` + `KC ML` -- `1.52x` D-vine copula lift, Fair Odds `+291` -> play ONLY `+326` or better.)*

---

## 4. Complete 20-Category DraftKings Nash 360 Audit (`363` Two-Sided / `292` Evaluated / `0` Defaulted)

Every DraftKings category with active two-sided markets (`17` of `20`; `DK Squares`, `Drive Props`, and `Quick Hits` currently carry `0` two-sided markets on DraftKings) was evaluated directly against live two-sided odds and simulated 10k conserved vectors:

| DraftKings Category | Live 2-Sided | Matched & Priced | Cleared Class B | Top Evaluated Candidate & Status |
|---|---|---|---|---|
| `Game Lines` | `3` | `3` | `2` | `Moneyline KC Chiefs (-108)` `+10.99pct` EV |
| `Halves` | `27` | `19` | `14` | `LA Rams Score in Both Halves No (+600)` |
| `Quarters` | `34` | `24` | `7` | `Any Quarter Scoreless Yes (+295)` *(discrete TD/FG fixed)* |
| `Team Props` | `9` | `3` | `3` | `LA Rams Team Total TDs UNDER 2.5 (-154)` `+16.25pct` EV |
| `Passing Props` | `18` | `18` | `8` | `Mahomes Pass TDs OVER 1.5 (+107)` `+17.66pct` EV |
| `Rushing Props` | `33` | `26` | `22` | `Mahomes Rush Yds UNDER 10.5 (-109)` `+28.77pct` EV |
| `Receiving Props` | `83` | `74` | `56` | `Max Klare Receptions UNDER 0.5 (+167)` *(0 S26 logs)* |
| `Player Props` (Fantasy) | `8` | `8` | `6` | Logged; note `composite_rating` uses `rec_yds` proxy on RBs (Corum fantasy excluded manually) |
| `H2H Player Props` | `24` | `24` | `18` | `Stafford + Mahomes Combined Rush Yds UNDER 12.5 (-108)` |
| `Special Teams Props` | `13` | `13` | `11` | `Total Field Goals 2nd Half OVER 1.5 (+105)` `+20.00pct` EV |
| `Kicking Props` | `1` | `1` | `1` | `Both Teams Make 33+ Yd FG Yes (-105)` `+2.69pct` EV |
| `Defensive Props` | `40` | `39` | `17` | `Chamarri Conner Solo Tackles UNDER 2.5 (+132)` `+23.38pct` EV |
| `Game Props` | `23` | `11` | `3` | `Both Teams Score 10+ Points No (+487)` |
| `Game Specials` | `1` | `1` | `1` | `Each Team 1+ TD & 1+ FG 1st Half Yes (+360)` `+17.67pct` EV |
| `TD Scorers` (2-way pairs) | `21` | `21` | `2` | `Corum or Worthy 1st TD Yes (+340)` |
| `1st Drive` | `21` | `5` | `0` | `1st LA Rams Drive Result Grouped` (`PASS`, `-1.18pct` EV) |
| `1st of Game` | `4` | `2` | `0` | `1st Team to Get 1st Down` (`PASS`, `-3.88pct` EV) |
| `DK Squares` / `Drive Props` / `Quick Hits` | `0` / `0` / `0` | `0` | `0` | Zero two-sided markets offered by DraftKings |

---

## 5. Gap Sweep Ledger (Closed vs. Open With Named Owners)

### Gaps Closed & Pushed by Antigravity
1. **Stale Pack Sync & Missing Merkle File Fixed:** `data/published/active_member_delivery_manifest.json` pointed to `week13_tnf_merkle_commitment.json` (which was missing on disk) and still served the stale `20:49:40Z` `OVER 43.5` card. Added `_sync_active_storefront_pack_files()` inside `scripts/ops/run_week13_tnf_kc_la_5stage_jev.py` so EVERY run atomically regenerates `week13_tnf_calibrated_sniper_card_2026_12_03.json`, `week13_tnf_merkle_commitment.json`, `active_sniper_card.json`, and `active_member_delivery_manifest.json` cleanly with passing Vitest invariants.
2. **Triple-Injury Double-Counting Removed:** Filtered Stage 2 IR counts to recent post-`2026-11-18` IR + `Out` statuses and enforced one-owner non-duplicated EPA accounting into `simulate_matchup_pbp()`.
3. **LA Backfield / Receiver Vacuum / QB Longest Comp / Discrete Quarters Fixed:** Anchored `intelligence/props/tnf_360_conserved_prop_evaluator.py` to Weeks 8-12 usage (`Corum 60pct`, `Mumpfield WR1`, discrete TD/FG quarter scoring, true `max(longest_rec)` QB completion distance, added `Chamarri Conner`, `Nohl Williams`, `Trent McDuffie`, `Mansoor Delane`, `Kamren Curl`, `Xavier Smith`, `Max Klare`).

### Remaining Open Gaps Handed Off With Named Owners
- **Motif:**
  1. Merge PR `#1319` once CI goes green on `feat/antigravity-overnight-deep-extraction-2026-12-02` + cherry-pick/merge `feat/tnf-w13-upgraded-360-live-2026-12-03` onto `main` so Vercel builds live Production with the updated `week13_tnf_calibrated_sniper_card_2026_12_03.json`, `week13_tnf_merkle_commitment.json`, `active_sniper_card.json`, and `active_member_delivery_manifest.json`.
  2. Flip `CHECKOUT_TNF=1` in Vercel Production env vars and verify `READY` on `https://www.galaxysportsedge.com` before `7:15 PM CT` kickoff.
  3. Trigger GitGuardian history-secret rotation sweep across the fleet post-merge.
  4. Verify Whop SKU titles (`plan_0hpAyNY6P0kCg` `$9`, `plan_YSP45q7ambsFX` `$19` Credit-Back) read `Week 13 TNF KC @ LA` prior to `CHECKOUT_TNF=1`.
- **Garrett:**
  1. Confirm the official 90-minute NFL pregame inactive list at `5:45 PM CT` (especially `Joshua Ezeudu Q`, `Peter Woods Q`, `Kenneth Walker III` touch note, and LA OL starters) before submitting tickets.
  2. Note `fantasy_pts` `composite_rating` in `tnf_360_conserved_prop_evaluator.py` currently compares against `rec_yds` for RBs; manually excluded from `sniper_card`, queued for next-slate Week 13 Sunday cleanup.
