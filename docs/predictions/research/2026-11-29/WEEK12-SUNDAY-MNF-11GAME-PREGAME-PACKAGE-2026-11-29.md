# Week 12 Sunday Main Slate & MNF 11-Game 360 Pregame Master Package (2026-11-29)

- **Generated (UTC):** `2026-11-29T19:39:13Z`
- **Slate Coverage:** All `11` Sunday & MNF NFL Games (`NO@CIN`, `NYG@IND`, `NYJ@MIA`, `ATL@MIN`, `TEN@JAX`, `BAL@HOU`, `NE@LAC`, `WAS@ARI`, `SEA@SF`, `LV@CLE`, `CAR@TB`)
- **360 Board Coverage:** `2189` evaluated market rows (`271` live Class B two-sided DraftKings rows) across all `7` mandatory 360 suites (`quarters_and_halves`, `qb_props`, `rushing_and_receiving`, `td_scorers`, `kicking`, `defense_and_idp`, `sgp_and_parlay_constructions`)
- **Starting QB1 Integrity:** `22/22` unique live Sunday/MNF QB1 starters verified (`WAS@ARI`: `Jayden Daniels` vs `Josh Johnson`; `BAL@HOU`: `Jacoby Brissett` vs `C.J. Stroud`; `LV@CLE`: `Fernando Mendoza` vs `Deshaun Watson`; `0` duplicate starters across games)
- **Referee Coverage:** `16/16` official Week 12 NFL referee crews wired (`11/11` Sunday/MNF crews active with 2018-2026 empirical-Bayes penalty, offensive holding, and DPI tendencies)
- **Wiring Order V2 Calibration:** Diebold Ch. 11 PIT monotone spline active (`calibration_slope = 1.2926`, 90 conformal halfwidth `0.0117`, Walsh-Joshi occupancy gate `PASS`, integer `XX/100` conviction ceiling `<= 78/100`)

---

## 1. Executive Summary - All 11 Sunday & MNF Matchups

| Matchup | Kickoff (UTC) | Referee (EB Pen/G) | QB1 Starters (Away @ Home) | Posted Spread / Total / ML | Fair Spread / Fair Total | Home Win Prob (`90 CI`) | Conv | Official Sniper Verdict |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `NO @ CIN` | `2026-11-29T18:00:00Z` | Scott Novak (`12.14`) | Tyler Shough @ Joe Burrow | `CIN -9.5` / `48.5` / `410/-542` | `CIN -6.57` / `21.85` | `0.7357` (`[0.724, 0.747]`) | `70/100` | **PASS** |
| `NYG @ IND` | `2026-11-29T18:00:00Z` | Ron Torbert (`12.28`) | J.J. McCarthy @ Anthony Richardson Sr. | `IND +4.5` / `41.5` / `-253/209` | `IND +5.67` / `35.86` | `0.3298` (`[0.318, 0.341]`) | `64/100` | **PASS** |
| `NYJ @ MIA` | `2026-11-29T18:00:00Z` | Clay Martin (`12.08`) | Geno Smith @ Kyle McCord | `MIA +6.0` / `39.5` / `-279/227` | `MIA +4.71` / `31.09` | `0.3500` (`[0.338, 0.362]`) | `63/100` | **PASS** |
| `ATL @ MIN` | `2026-11-29T18:00:00Z` | Shawn Smith (`12.17`) | Michael Penix Jr. @ Kirk Cousins | `MIN -6.5` / `41.5` / `252/-310` | `MIN -4.01` / `31.15` | `0.6308` (`[0.619, 0.643]`) | `61/100` | **PASS** |
| `TEN @ JAX` | `2026-11-29T18:00:00Z` | Bill Vinovich (`11.20`) | Cam Ward @ Trevor Lawrence | `JAX -13.5` / `47.5` / `620/-930` | `JAX -10.80` / `39.70` | `0.8139` (`[0.802, 0.826]`) | `77/100` | **PASS** |
| `BAL @ HOU` | `2026-11-29T18:00:00Z` | Brad Rogers (`12.16`) | Jacoby Brissett @ C.J. Stroud | `HOU -6.5` / `47.5` / `253/-311` | `HOU -1.87` / `38.12` | `0.5566` (`[0.545, 0.568]`) | `55/100` | **PASS** |
| `NE @ LAC` | `2026-11-29T21:05:00Z` | John Hussey (`11.56`) | Tommy DeVito @ DJ Uiagalelei | `LAC +3.0` / `36.5` / `-178/150` | `LAC +5.88` / `34.12` | `0.3253` (`[0.314, 0.337]`) | `65/100` | **PASS** |
| `WAS @ ARI` | `2026-11-29T21:25:00Z` | Land Clark (`12.11`) | Jayden Daniels @ Josh Johnson | `ARI +6.5` / `42.5` / `-313/254` | `ARI +8.91` / `33.08` | `0.2216` (`[0.210, 0.233]`) | `74/100` | **PASS** |
| `SEA @ SF` | `2026-11-29T21:25:00Z` | Carl Cheffers (`12.61`) | Sam Darnold @ Mac Jones | `SF +1.5` / `40.5` / `-120/102` | `SF -4.83` / `28.73` | `0.6607` (`[0.649, 0.672]`) | `64/100` | **Deebo Samuel Sr. Rushing Yards OVER 8.5** |
| `LV @ CLE` | `2026-11-30T01:20:00Z` | Craig Wrolstad (`12.33`) | Fernando Mendoza @ Deshaun Watson | `CLE -6.0` / `37.5` / `210/-254` | `CLE -10.24` / `32.51` | `0.8142` (`[0.802, 0.826]`) | `77/100` | **Dylan Sampson Carries UNDER 5.5** |
| `CAR @ TB` | `2026-12-01T01:15:00Z` | Clete Blakeman (`12.58`) | Bryce Young @ Baker Mayfield | `TB -3.0` / `43.5` / `143/-170` | `TB +1.09` / `37.69` | `0.4649` (`[0.453, 0.477]`) | `53/100` | **PASS** |

---

## 2. Official Calibrated Sniper 5 Card, Cross-Game Parlays & 11-Game SGP Matrix

### 2.1 Official Stage-5 Cleared Sniper Card (`<= 1` Play Per Game)

| Pick ID | Matchup | Market | Official Selection | Book Odds | Posterior Mean & 90 CI | Net Edge | Units | Conviction |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| `w12_sun_2026_12_lv_cle_prop` | `LV@CLE` | `PLAYER_PROP` | **Dylan Sampson Carries UNDER 5.5** | `-118` | `0.6014` (`[0.5897, 0.6131]`) | `+0.0852` | `0.5u` | `60/100` |
| `w12_sun_2026_12_sea_sf_prop` | `SEA@SF` | `PLAYER_PROP` | **Deebo Samuel Sr. Rushing Yards OVER 8.5** | `-109` | `0.5733` (`[0.5616, 0.5850]`) | `+0.0755` | `0.5u` | `57/100` |

### 2.2 Cross-Game Multi-Leg Slate Parlays (Independent Conformal / BCa Joint Pricing)

| Parlay ID | Construction | Legs | Joint Cal Prob (`BCa 90 CI`) | Book Odds | Fair No-Vig Odds | Expected ROI | Conviction |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `w12_xparlay_afternoon_2leg` | **2-Leg Late Afternoon Pinnacle Two-Sided Parlay** | `SEA@SF`: Christian McCaffrey Receptions UNDER 3.5 (`+131`) + `NE@LAC`: Corey Kiner Rushing Attempts UNDER 7.5 (`+123`) | `0.6084` (`[0.5940, 0.6232]`) | `+415` | `-155` | `+2.1341` | `75/100` |
| `w12_xparlay_prime_snf_mnf_2leg` | **2-Leg SNF & MNF Prime Pinnacle Parlay** | `CAR@TB`: Bucky Irving Rushing Attempts OVER 18.5 (`-105`) + `LV@CLE`: Ashton Jeanty Receptions UNDER 3.5 (`-104`) | `0.6084` (`[0.5942, 0.6232]`) | `+283` | `-155` | `+1.3300` | `75/100` |
| `w12_xparlay_sniper_3leg` | **3-Leg Sunday Official Sniper Card Parlay** | `LV@CLE`: Dylan Sampson Carries UNDER 5.5 (`-118`) + `SEA@SF`: Deebo Samuel Sr. Rushing Yards OVER 8.5 (`-109`) + `NE@LAC`: Corey Kiner Rushing Attempts UNDER 7.5 (`+123`) | `0.2689` (`[0.2594, 0.2787]`) | `+690` | `+272` | `+1.1244` | `75/100` |
| `w12_xparlay_upcoming_slate_4leg` | **4-Leg Upcoming Slate Pinnacle 360 Parlay** | `SEA@SF`: Christian McCaffrey Receptions UNDER 3.5 (`+131`) + `NE@LAC`: Corey Kiner Rushing Attempts UNDER 7.5 (`+123`) + `WAS@ARI`: Simi Fehoko Receptions UNDER 1.5 (`+120`) + `CAR@TB`: Bucky Irving Rushing Attempts OVER 18.5 (`-105`) | `0.3702` (`[0.3577, 0.3826]`) | `+2113` | `+170` | `+7.1900` | `75/100` |

### 2.3 All 11 Games Wired-Sim Correlated SGP Matrix (`Student-t nu=4` + Nelsen Kendall `tau` + BCa 90 CI)

| SGP ID | Matchup | Legs (`GAME_ENV` Anchor + Correlated Starters) | Indep Prob | Copula Joint Prob (`BCa 90 CI`) | Lift | Fair Odds | Target Playable | Conv |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `w12_no_cin_sgp_2leg` | `NO@CIN` | NO +9.5 (`-106`) + Joe Burrow Longest Passing Completion (incl. overtime) UNDER 40.5 (`-355`) | `0.4819` | `0.4657` (`[0.4474, 0.4798]`) | `-0.0162` | `+115` | `-112` | `66/100` |
| `w12_no_cin_sgp_3leg` | `NO@CIN` | NO +9.5 (`-106`) + Joe Burrow Longest Passing Completion (incl. overtime) UNDER 40.5 (`-355`) + Ja'Marr Chase Longest Reception (incl. overtime) OVER 25.5 (`-217`) | `0.3300` | `0.3718` (`[0.3406, 0.3988]`) | `+0.0418` | `+169` | `+131` | `65/100` |
| `w12_nyg_ind_sgp_2leg` | `NYG@IND` | NYG -4.5 (`-114`) + J.J. McCarthy Longest Passing Completion (incl. overtime) UNDER 37.5 (`-181`) | `0.3517` | `0.4095` (`[0.3912, 0.4236]`) | `+0.0578` | `+144` | `+115` | `61/100` |
| `w12_nyg_ind_sgp_3leg` | `NYG@IND` | NYG -4.5 (`-114`) + J.J. McCarthy Longest Passing Completion (incl. overtime) UNDER 37.5 (`-181`) + Malik Nabers Longest Reception (incl. overtime) UNDER 23.5 (`-101`) | `0.1767` | `0.2806` (`[0.2495, 0.3074]`) | `+0.1039` | `+256` | `+206` | `57/100` |
| `w12_nyj_mia_sgp_2leg` | `NYJ@MIA` | MIA +6.0 (`-111`) + Geno Smith Longest Passing Completion (incl. overtime) UNDER 33.5 (`-141`) | `0.3221` | `0.3054` (`[0.2874, 0.3192]`) | `-0.0167` | `+227` | `+188` | `52/100` |
| `w12_nyj_mia_sgp_3leg` | `NYJ@MIA` | MIA +6.0 (`-111`) + Geno Smith Longest Passing Completion (incl. overtime) UNDER 33.5 (`-141`) + Garrett Wilson Longest Reception (incl. overtime) OVER 21.5 (`-106`) | `0.1659` | `0.2075` (`[0.1766, 0.2342]`) | `+0.0416` | `+382` | `+314` | `51/100` |
| `w12_atl_min_sgp_2leg` | `ATL@MIN` | ATL +6.5 (`-104`) + Kirk Cousins Longest Passing Completion (incl. overtime) UNDER 36.5 (`-355`) | `0.4680` | `0.4623` (`[0.4440, 0.4764]`) | `-0.0057` | `+116` | `-111` | `65/100` |
| `w12_atl_min_sgp_3leg` | `ATL@MIN` | ATL +6.5 (`-104`) + Kirk Cousins Longest Passing Completion (incl. overtime) UNDER 36.5 (`-355`) + Justin Jefferson Longest Reception (incl. overtime) UNDER 26.5 (`-213`) | `0.3184` | `0.3642` (`[0.3330, 0.3912]`) | `+0.0458` | `+175` | `+136` | `64/100` |
| `w12_ten_jax_sgp_2leg` | `TEN@JAX` | TEN +13.5 (`-104`) + Trevor Lawrence Longest Passing Completion (incl. overtime) UNDER 41.5 (`-127`) | `0.3404` | `0.3263` (`[0.3082, 0.3402]`) | `-0.0141` | `+206` | `+170` | `54/100` |
| `w12_ten_jax_sgp_3leg` | `TEN@JAX` | TEN +13.5 (`-104`) + Trevor Lawrence Longest Passing Completion (incl. overtime) UNDER 41.5 (`-127`) + Jakobi Meyers Longest Reception (incl. overtime) OVER 25.5 (`-218`) | `0.2334` | `0.2843` (`[0.2532, 0.3112]`) | `+0.0509` | `+252` | `+202` | `57/100` |
| `w12_bal_hou_sgp_2leg` | `BAL@HOU` | BAL +6.5 (`-110`) + C.J. Stroud Longest Passing Completion (incl. overtime) UNDER 38.5 (`-122`) | `0.3752` | `0.3603` (`[0.3421, 0.3743]`) | `-0.0149` | `+178` | `+144` | `57/100` |
| `w12_bal_hou_sgp_3leg` | `BAL@HOU` | BAL +6.5 (`-110`) + C.J. Stroud Longest Passing Completion (incl. overtime) UNDER 38.5 (`-122`) + Nico Collins Longest Reception (incl. overtime) OVER 24.5 (`-247`) | `0.2672` | `0.3235` (`[0.2923, 0.3504]`) | `+0.0563` | `+209` | `+166` | `60/100` |
| `w12_ne_lac_sgp_2leg` | `NE@LAC` | LAC 1st Half Total Points UNDER 9.5 (`-144`) + Corey Kiner Rushing Attempts UNDER 7.5 (`+123`) | `0.5528` | `0.5543` (`[0.5360, 0.5684]`) | `+0.0015` | `-124` | `-170` | `73/100` |
| `w12_ne_lac_sgp_3leg` | `NE@LAC` | LAC 1st Half Total Points UNDER 9.5 (`-144`) + Corey Kiner Rushing Attempts UNDER 7.5 (`+123`) + Kimani Vidal Receptions UNDER 1.5 (`+117`) | `0.4312` | `0.4698` (`[0.4385, 0.4969]`) | `+0.0386` | `+113` | `-120` | `72/100` |
| `w12_was_ari_sgp_2leg` | `WAS@ARI` | 1st Half Total UNDER 20.5 (`-101`) + Simi Fehoko Receptions UNDER 1.5 (`+120`) | `0.5553` | `0.6146` (`[0.5964, 0.6286]`) | `+0.0593` | `-159` | `-232` | `74/100` |
| `w12_was_ari_sgp_3leg` | `WAS@ARI` | 1st Half Total UNDER 20.5 (`-101`) + Simi Fehoko Receptions UNDER 1.5 (`+120`) + Chig Okonkwo Receptions UNDER 3.5 (`+119`) | `0.4331` | `0.4828` (`[0.4515, 0.5099]`) | `+0.0497` | `+107` | `-128` | `72/100` |
| `w12_sea_sf_sgp_2leg` | `SEA@SF` | SEA 1st Half Total Points UNDER 10.5 (`-151`) + Christian McCaffrey Receptions UNDER 3.5 (`+131`) | `0.6084` | `0.6043` (`[0.5860, 0.6183]`) | `-0.0041` | `-153` | `-219` | `74/100` |
| `w12_sea_sf_sgp_3leg` | `SEA@SF` | SEA 1st Half Total Points UNDER 10.5 (`-151`) + Christian McCaffrey Receptions UNDER 3.5 (`+131`) + Zach Charbonnet Rushing Attempts OVER 14.5 (`+104`) | `0.4746` | `0.5136` (`[0.4823, 0.5407]`) | `+0.0390` | `-106` | `-148` | `72/100` |
| `w12_lv_cle_sgp_2leg` | `LV@CLE` | LV 1st Half Total Points UNDER 8.5 (`-143`) + Ashton Jeanty Receptions UNDER 3.5 (`-104`) | `0.5770` | `0.6253` (`[0.6071, 0.6393]`) | `+0.0483` | `-167` | `-246` | `74/100` |
| `w12_lv_cle_sgp_3leg` | `LV@CLE` | LV 1st Half Total Points UNDER 8.5 (`-143`) + Ashton Jeanty Receptions UNDER 3.5 (`-104`) + Brock Bowers Receptions UNDER 4.5 (`-110`) | `0.4500` | `0.5310` (`[0.4997, 0.5581]`) | `+0.0810` | `-113` | `-161` | `72/100` |
| `w12_car_tb_sgp_2leg` | `CAR@TB` | 1st Half Total UNDER 21.5 (`-106`) + Bucky Irving Rushing Attempts OVER 18.5 (`-105`) | `0.5075` | `0.5512` (`[0.5329, 0.5653]`) | `+0.0437` | `-123` | `-168` | `73/100` |
| `w12_car_tb_sgp_3leg` | `CAR@TB` | 1st Half Total UNDER 21.5 (`-106`) + Bucky Irving Rushing Attempts OVER 18.5 (`-105`) + Baker Mayfield Passing Yards UNDER 203.5 (`-113`) | `0.3959` | `0.5002` (`[0.4689, 0.5273]`) | `+0.1043` | `-100` | `-139` | `72/100` |

---

## 3. Complete Game-by-Game 360 Pregame Dossiers (`3.1` - `3.11`)

### 3.1 `NO @ CIN` (`2026_12_NO_CIN`)

- **Kickoff & Lines:** `2026-11-29T18:00:00Z` | Posted Spread `CIN -9.5` (`-106/-113`) | Posted Total `48.5` (`-106/-113`) | Moneyline `NO 410` / `CIN -542`
- **Official Referee Crew:** **Scott Novak** (EB penalties/game `12.14`, EB offensive holding/game `2.42`, DPI/game `0.95`)
- **Verified Starting QBs:** `NO` **Tyler Shough** vs `CIN` **Joe Burrow** | Slate-Board Posterior Home `0.7357` | Conserved `10,000`-World Projection: `NO 7.64` - `CIN 14.21` (Fair Spread `CIN -6.57`, Fair Total `21.85`)
- **360 Board Depth:** `198` evaluated rows (`0` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| NO @ CIN Period (`CIN`) | `TEAM` | 1st Half Total | `UNDER 23.5` | `10.57` / `10.25` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joe Burrow (`CIN`) | `QB` | 1st Half Total Passing Yards | `UNDER 153.5` | `111.01` / `106.57` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | 1st Half Total Passing Yards | `UNDER 100.5` | `60.10` / `57.70` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Olave (`NO`) | `WR` | 1st Half Total Receiving Yards | `UNDER 28.5` | `20.21` / `18.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jordyn Tyson (`NO`) | `WR` | 1st Half Total Receiving Yards | `UNDER 18.5` | `10.44` / `9.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Devaughn Vele (`NO`) | `WR` | 1st Half Total Receiving Yards | `OVER 8.5` | `13.46` / `12.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Noah Fant (`NO`) | `TE` | 1st Half Total Receiving Yards | `UNDER 7.5` | `1.46` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Travis Etienne Jr. (`NO`) | `RB` | 1st Half Total Receiving Yards | `UNDER 4.5` | `0.30` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jack Endries (`CIN`) | `TE` | 1st Half Total Receiving Yards | `OVER 0.5` | `3.97` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Travis Etienne Jr. (`NO`) | `RB` | 1st Half Total Rushing Yards | `UNDER 25.5` | `0.06` / `0.06` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Joe Burrow (`CIN`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 40.5` | `31.10` / `29.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 32.5` | `22.52` / `21.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joe Burrow (`CIN`) | `QB` | Pass Completions | `UNDER 25.5` | `20.92` / `21.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | Pass Completions | `UNDER 22.5` | `16.22` / `16.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joe Burrow (`CIN`) | `QB` | Passing TDs | `UNDER 2.5` | `0.97` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | Passing TDs | `UNDER 1.5` | `0.37` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joe Burrow (`CIN`) | `QB` | Passing Yards | `UNDER 280.5` | `211.10` / `209.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | Passing Yards | `UNDER 227.5` | `124.86` / `123.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 36.5` | `30.19` / `30.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joe Burrow (`CIN`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 291.5` | `220.15` / `215.75` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 253.5` | `142.03` / `139.19` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Shough (`NO`) | `QB` | Rushing Yards | `UNDER 22.5` | `17.17` / `15.00` | `Sim Fair` | `0.7283` (`[0.717, 0.740]`) | `+0.0000` | `-268` | `69/100` | `PASS_UNPRICED_MARKET` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Chris Olave (`NO`) | `WR` | Longest Reception (incl. overtime) | `UNDER 23.5` | `18.05` / `16.60` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jordyn Tyson (`NO`) | `WR` | Longest Reception (incl. overtime) | `UNDER 18.5` | `12.64` / `11.63` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Noah Fant (`NO`) | `TE` | Longest Reception (incl. overtime) | `UNDER 11.5` | `7.71` / `7.09` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Travis Etienne Jr. (`NO`) | `RB` | Longest Rush (incl. overtime) | `UNDER 12.5` | `5.20` / `4.73` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chase Brown (`CIN`) | `RB` | Longest Rush (incl. overtime) | `OVER 11.5` | `21.65` / `19.71` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Olave (`NO`) | `WR` | Receiving Yards | `UNDER 67.5` | `42.06` / `39.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jordyn Tyson (`NO`) | `WR` | Receiving Yards | `UNDER 46.5` | `21.66` / `20.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Noah Fant (`NO`) | `TE` | Receiving Yards | `UNDER 20.5` | `3.04` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Travis Etienne Jr. (`NO`) | `RB` | Receiving Yards | `UNDER 12.5` | `0.63` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Olave (`NO`) | `WR` | Receptions | `UNDER 5.5` | `4.23` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jordyn Tyson (`NO`) | `WR` | Receptions | `UNDER 4.5` | `2.77` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Mike Gesicki (`CIN`) | `TE` | Receptions | `UNDER 2.5` | `1.45` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Noah Fant (`NO`) | `TE` | Receptions | `UNDER 2.5` | `0.55` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Travis Etienne Jr. (`NO`) | `RB` | Receptions | `UNDER 2.5` | `0.19` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| NO Offense (`NO`) | `TEAM` | NO Team Total Touchdowns | `UNDER 3.5` | `0.69` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| CIN Offense (`CIN`) | `TEAM` | CIN Team Total Touchdowns | `UNDER 2.5` | `1.47` / `1.32` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ja'Marr Chase (`CIN`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.35` / `0.28` | `Sim Fair` | `0.2094` (`[0.198, 0.221]`) | `+0.0000` | `+378` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Chase Brown (`CIN`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.28` / `0.23` | `Sim Fair` | `0.1482` (`[0.137, 0.160]`) | `+0.0000` | `+575` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Samaje Perine (`CIN`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.26` / `0.22` | `Sim Fair` | `0.1345` (`[0.123, 0.146]`) | `+0.0000` | `+643` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Ja'Marr Chase (`CIN`) | `WR` | First TD Scorer | `YES 0.5` | `0.35` / `0.18` | `Sim Fair` | `0.0776` (`[0.066, 0.089]`) | `+0.0000` | `+1189` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Mike Gesicki (`CIN`) | `TE` | Anytime TD Scorer | `YES 0.5` | `0.17` / `0.15` | `Sim Fair` | `0.0408` (`[0.029, 0.052]`) | `+0.0000` | `+2351` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Chase Brown (`CIN`) | `RB` | First TD Scorer | `YES 0.5` | `0.28` / `0.14` | `Sim Fair` | `0.0380` (`[0.026, 0.050]`) | `+0.0000` | `+2532` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Samaje Perine (`CIN`) | `RB` | First TD Scorer | `YES 0.5` | `0.26` / `0.14` | `Sim Fair` | `0.0292` (`[0.018, 0.041]`) | `+0.0000` | `+3325` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Ja'Marr Chase (`CIN`) | `WR` | 2+ Touchdowns Scored | `YES 1.5` | `0.35` / `0.04` | `Sim Fair` | `0.0200` (`[0.010, 0.032]`) | `+0.0000` | `+4900` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Evan McPherson (`CIN`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.37` / `1.31` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Charlie Smyth (`NO`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 1.5` | `0.83` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Evan McPherson (`CIN`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 8.5` | `5.01` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Charlie Smyth (`NO`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 5.5` | `3.16` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Charlie Smyth (`NO`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.12` / `1.07` | `Sim Fair` | `0.7596` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Evan McPherson (`CIN`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 1.5` | `1.19` / `1.00` | `Sim Fair` | `0.7263` (`[0.715, 0.738]`) | `+0.0000` | `-265` | `69/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Bryan Cook (`CIN`) | `S` | Total Assists (incl. overtime) | `UNDER 2.5` | `1.73` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Dax Hill (`CIN`) | `CB` | Total Assists (incl. overtime) | `OVER 0.5` | `1.35` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Demetrius Knight Jr. (`CIN`) | `LB` | Total Tackles (incl. overtime) | `UNDER 4.5` | `3.31` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kool-Aid McKinstry (`NO`) | `CB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.29` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Julian Blackmon (`NO`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 5.5` | `4.38` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Dax Hill (`CIN`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 4.5` | `3.23` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Carl Granderson (`NO`) | `DE` | Total Tackles Plus Assists (incl. overtime) | `OVER 2.5` | `3.93` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| NO D/ST (`NO`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `8.81` / `8.46` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| CIN D/ST (`CIN`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `13.59` / `13.24` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Dax Hill (`CIN`) | `CB` | Total Tackles (incl. overtime) | `UNDER 2.5` | `1.88` / `2.00` | `Sim Fair` | `0.7742` (`[0.762, 0.786]`) | `+0.0000` | `-343` | `73/100` | `PASS_UNPRICED_MARKET` |
| Barrett Carter (`CIN`) | `LB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.83` / `3.00` | `Sim Fair` | `0.7436` (`[0.732, 0.755]`) | `+0.0000` | `-290` | `71/100` | `PASS_UNPRICED_MARKET` |
| Demetrius Knight Jr. (`CIN`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 7.5` | `6.46` / `6.00` | `Sim Fair` | `0.7290` (`[0.717, 0.741]`) | `+0.0000` | `-269` | `69/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_no_cin_sgp_2leg` (2-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `NO +9.5` (`-106`) + `Joe Burrow Longest Passing Completion (incl. overtime) UNDER 40.5` (`-355`) -> Joint Prob `0.4657` (`BCa 90 CI [0.4474, 0.4798]`, Indep `0.4819`, Lift `-0.0162`), Fair `+115`, Target Playable `-112`, Conviction `66/100`
- **`w12_no_cin_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `NO +9.5` (`-106`) + `Joe Burrow Longest Passing Completion (incl. overtime) UNDER 40.5` (`-355`) + `Ja'Marr Chase Longest Reception (incl. overtime) OVER 25.5` (`-217`) -> Joint Prob `0.3718` (`BCa 90 CI [0.3406, 0.3988]`, Indep `0.3300`, Lift `+0.0418`), Fair `+169`, Target Playable `+131`, Conviction `65/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Ja'Marr Chase` (`CIN WR`, `$15000`, `25.71` pts) | **FLEX:** Chase Brown (`RB`, `$9200`, `15.54` pts), CIN DST (`DST`, `$4000`, `13.59` pts), Joe Burrow (`QB`, `$8200`, `12.95` pts), NO DST (`DST`, `$3800`, `8.81` pts), Chris Olave (`WR`, `$6400`, `8.80` pts) | **Total Salary:** `$46600` | **Projected:** `85.40` DK pts

### 3.2 `NYG @ IND` (`2026_12_NYG_IND`)

- **Kickoff & Lines:** `2026-11-29T18:00:00Z` | Posted Spread `IND +4.5` (`-114/-105`) | Posted Total `41.5` (`-112/-107`) | Moneyline `NYG -253` / `IND 209`
- **Official Referee Crew:** **Ron Torbert** (EB penalties/game `12.28`, EB offensive holding/game `2.37`, DPI/game `0.90`)
- **Verified Starting QBs:** `NYG` **J.J. McCarthy** vs `IND` **Anthony Richardson Sr.** | Slate-Board Posterior Home `0.3298` | Conserved `10,000`-World Projection: `NYG 20.77` - `IND 15.09` (Fair Spread `IND +5.67`, Fair Total `35.86`)
- **360 Board Depth:** `207` evaluated rows (`0` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| NYG @ IND Period (`NYG`) | `TEAM` | NYG 1st Half Spread (+2.5) | `OVER 2.5` | `2.91` / `2.82` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | 1st Half Total Passing Yards | `UNDER 78.5` | `58.73` / `56.38` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Laquon Treadwell (`IND`) | `WR` | 1st Half Total Receiving Yards | `OVER 7.5` | `13.24` / `12.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Gould (`IND`) | `WR` | 1st Half Total Receiving Yards | `UNDER 7.5` | `3.65` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jonathan Taylor (`IND`) | `RB` | 1st Half Total Rushing Yards | `OVER 37.5` | `74.36` / `69.15` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Skattebo (`NYG`) | `RB` | 1st Half Total Rushing Yards | `OVER 34.5` | `56.73` / `52.76` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | 1st Half Total Rushing Yards | `UNDER 21.5` | `3.26` / `3.03` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Laquon Treadwell (`IND`) | `WR` | 1st Quarter Total Receiving Yards | `OVER 0.5` | `5.34` / `4.70` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | 1st Quarter Total Rushing Yards | `UNDER 9.5` | `1.26` / `1.14` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Malachi Fields (`NYG`) | `WR` | 1st Quarter Total Receiving Yards | `OVER 0.5` | `6.40` / `5.63` | `Sim Fair` | `0.7791` (`[0.767, 0.791]`) | `+0.0000` | `-353` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Anthony Richardson Sr. (`IND`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 31.5` | `25.62` / `24.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | Longest Rush (incl. overtime) | `UNDER 13.5` | `6.23` / `5.67` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| J.J. McCarthy (`NYG`) | `QB` | Pass Completions | `UNDER 18.5` | `15.76` / `16.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | Passing Yards | `UNDER 163.5` | `124.36` / `121.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | Rushing Attempts | `UNDER 8.5` | `1.59` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | Rushing Yards | `UNDER 40.5` | `6.65` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 28.5` | `24.11` / `24.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Richardson Sr. (`IND`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 209.5` | `131.01` / `128.39` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| J.J. McCarthy (`NYG`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 30.5` | `27.85` / `28.00` | `Sim Fair` | `0.7580` (`[0.746, 0.770]`) | `+0.0000` | `-313` | `72/100` | `PASS_UNPRICED_MARKET` |
| J.J. McCarthy (`NYG`) | `QB` | Passing TDs | `UNDER 1.5` | `1.18` / `1.00` | `Sim Fair` | `0.7307` (`[0.719, 0.742]`) | `+0.0000` | `-271` | `70/100` | `PASS_UNPRICED_MARKET` |
| J.J. McCarthy (`NYG`) | `QB` | Passing Yards | `UNDER 214.5` | `190.99` / `187.00` | `Sim Fair` | `0.7133` (`[0.702, 0.725]`) | `+0.0000` | `-249` | `68/100` | `PASS_UNPRICED_MARKET` |
| J.J. McCarthy (`NYG`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 234.5` | `210.68` / `206.47` | `Sim Fair` | `0.7103` (`[0.699, 0.722]`) | `+0.0000` | `-245` | `68/100` | `PASS_UNPRICED_MARKET` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Darnell Mooney (`NYG`) | `WR` | Longest Reception (incl. overtime) | `UNDER 14.5` | `10.00` / `9.20` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ashton Dulin (`IND`) | `WR` | Longest Reception (incl. overtime) | `UNDER 14.5` | `10.41` / `9.58` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Deion Burks (`IND`) | `WR` | Longest Reception (incl. overtime) | `UNDER 13.5` | `7.77` / `7.15` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Gould (`IND`) | `WR` | Longest Reception (incl. overtime) | `UNDER 12.5` | `8.96` / `8.24` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jonathan Taylor (`IND`) | `RB` | Longest Rush (incl. overtime) | `OVER 15.5` | `37.41` / `34.05` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Skattebo (`NYG`) | `RB` | Longest Rush (incl. overtime) | `OVER 15.5` | `29.68` / `27.01` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Warren (`IND`) | `TE` | Receiving Yards | `UNDER 28.5` | `18.80` / `17.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Darnell Mooney (`NYG`) | `WR` | Receiving Yards | `UNDER 18.5` | `11.70` / `10.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Anthony Gould (`IND`) | `WR` | Receiving Yards | `UNDER 18.5` | `7.78` / `6.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Deion Burks (`IND`) | `WR` | Receiving Yards | `UNDER 16.5` | `3.29` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyler Warren (`IND`) | `TE` | Receptions | `UNDER 3.5` | `2.43` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Skattebo (`NYG`) | `RB` | Receptions | `UNDER 2.5` | `1.46` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Darnell Mooney (`NYG`) | `WR` | Receptions | `UNDER 1.5` | `0.95` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ashton Dulin (`IND`) | `WR` | Receptions | `UNDER 1.5` | `1.03` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| NYG Offense (`NYG`) | `TEAM` | NYG Team Total Touchdowns | `UNDER 2.5` | `2.05` / `1.90` | `Sim Fair` | `0.7175` (`[0.706, 0.729]`) | `+0.0000` | `-254` | `68/100` | `PASS_UNPRICED_MARKET` |
| IND Offense (`IND`) | `TEAM` | IND Team Total Touchdowns | `UNDER 1.5` | `1.34` / `1.19` | `Sim Fair` | `0.6594` (`[0.648, 0.671]`) | `+0.0000` | `-194` | `64/100` | `PASS_UNPRICED_MARKET` |
| Jonathan Taylor (`IND`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.73` / `0.47` | `Sim Fair` | `0.4618` (`[0.450, 0.473]`) | `+0.0000` | `+117` | `47/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Isaiah Likely (`NYG`) | `TE` | Anytime TD Scorer | `YES 0.5` | `0.54` / `0.39` | `Sim Fair` | `0.3520` (`[0.340, 0.364]`) | `+0.0000` | `+184` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Cam Skattebo (`NYG`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.53` / `0.38` | `Sim Fair` | `0.3454` (`[0.334, 0.357]`) | `+0.0000` | `+190` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Jonathan Taylor (`IND`) | `RB` | First TD Scorer | `YES 0.5` | `0.73` / `0.21` | `Sim Fair` | `0.1180` (`[0.106, 0.130]`) | `+0.0000` | `+747` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Malik Nabers (`NYG`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.22` / `0.19` | `Sim Fair` | `0.0978` (`[0.086, 0.110]`) | `+0.0000` | `+922` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Isaiah Likely (`NYG`) | `TE` | First TD Scorer | `YES 0.5` | `0.54` / `0.17` | `Sim Fair` | `0.0669` (`[0.055, 0.079]`) | `+0.0000` | `+1395` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Cam Skattebo (`NYG`) | `RB` | First TD Scorer | `YES 0.5` | `0.53` / `0.17` | `Sim Fair` | `0.0640` (`[0.052, 0.076]`) | `+0.0000` | `+1462` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Devin Singletary (`NYG`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.17` / `0.15` | `Sim Fair` | `0.0454` (`[0.034, 0.057]`) | `+0.0000` | `+2103` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Dominic Zvada (`NYG`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.91` / `1.83` | `Sim Fair` | `0.7660` (`[0.754, 0.778]`) | `+0.0000` | `-327` | `73/100` | `PASS_UNPRICED_MARKET` |
| Spencer Shrader (`IND`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.25` / `1.20` | `Sim Fair` | `0.7011` (`[0.689, 0.713]`) | `+0.0000` | `-235` | `67/100` | `PASS_UNPRICED_MARKET` |
| Dominic Zvada (`NYG`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 8.5` | `7.83` / `8.00` | `Sim Fair` | `0.5972` (`[0.586, 0.609]`) | `+0.0000` | `-148` | `58/100` | `PASS_UNPRICED_MARKET` |
| Dominic Zvada (`NYG`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.95` / `2.00` | `Sim Fair` | `0.5937` (`[0.582, 0.605]`) | `+0.0000` | `-146` | `58/100` | `PASS_UNPRICED_MARKET` |
| Spencer Shrader (`IND`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.80` / `2.00` | `Sim Fair` | `0.5353` (`[0.524, 0.547]`) | `+0.0000` | `-115` | `53/100` | `PASS_UNPRICED_MARKET` |
| Spencer Shrader (`IND`) | `K` | Total Kicking Points (incl. overtime) | `OVER 6.5` | `6.68` / `6.00` | `Sim Fair` | `0.5247` (`[0.513, 0.536]`) | `+0.0000` | `-110` | `52/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Bryce Boettcher (`IND`) | `LB` | Total Assists (incl. overtime) | `UNDER 4.5` | `3.46` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Micah McFadden (`NYG`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.39` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Abdul Carter (`NYG`) | `LB` | Total Assists (incl. overtime) | `UNDER 2.5` | `1.48` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Sauce Gardner (`IND`) | `CB` | Total Assists (incl. overtime) | `UNDER 1.5` | `0.81` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Micah McFadden (`NYG`) | `LB` | Total Tackles (incl. overtime) | `UNDER 4.5` | `3.40` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| CJ Allen (`IND`) | `LB` | Total Tackles (incl. overtime) | `UNDER 4.5` | `2.82` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Justin Walley (`IND`) | `CB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.60` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Bryce Boettcher (`IND`) | `LB` | Total Tackles (incl. overtime) | `UNDER 2.5` | `1.85` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Abdul Carter (`NYG`) | `LB` | Total Tackles (incl. overtime) | `UNDER 1.5` | `0.93` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| CJ Allen (`IND`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 10.5` | `7.45` / `7.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Micah McFadden (`NYG`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 8.5` | `5.80` / `6.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Bryce Boettcher (`IND`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 7.5` | `5.31` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_nyg_ind_sgp_2leg` (2-Leg, `student_t_nu4_plus_clayton_gumbel_compatible`):** `NYG -4.5` (`-114`) + `J.J. McCarthy Longest Passing Completion (incl. overtime) UNDER 37.5` (`-181`) -> Joint Prob `0.4095` (`BCa 90 CI [0.3912, 0.4236]`, Indep `0.3517`, Lift `+0.0578`), Fair `+144`, Target Playable `+115`, Conviction `61/100`
- **`w12_nyg_ind_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `NYG -4.5` (`-114`) + `J.J. McCarthy Longest Passing Completion (incl. overtime) UNDER 37.5` (`-181`) + `Malik Nabers Longest Reception (incl. overtime) UNDER 23.5` (`-101`) -> Joint Prob `0.2806` (`BCa 90 CI [0.2495, 0.3074]`, Indep `0.1767`, Lift `+0.1039`), Fair `+256`, Target Playable `+206`, Conviction `57/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `J.J. McCarthy` (`NYG QB`, `$13200`, `21.50` pts) | **FLEX:** Jonathan Taylor (`RB`, `$11200`, `23.84` pts), Cam Skattebo (`RB`, `$10000`, `17.23` pts), Malik Nabers (`WR`, `$7800`, `12.27` pts), NYG DST (`DST`, `$3800`, `9.16` pts), IND DST (`DST`, `$4000`, `6.63` pts) | **Total Salary:** `$50000` | **Projected:** `90.62` DK pts

### 3.3 `NYJ @ MIA` (`2026_12_NYJ_MIA`)

- **Kickoff & Lines:** `2026-11-29T18:00:00Z` | Posted Spread `MIA +6.0` (`-108/-111`) | Posted Total `39.5` (`-116/-104`) | Moneyline `NYJ -279` / `MIA 227`
- **Official Referee Crew:** **Clay Martin** (EB penalties/game `12.08`, EB offensive holding/game `2.58`, DPI/game `0.92`)
- **Verified Starting QBs:** `NYJ` **Geno Smith** vs `MIA` **Kyle McCord** | Slate-Board Posterior Home `0.35` | Conserved `10,000`-World Projection: `NYJ 17.90` - `MIA 13.19` (Fair Spread `MIA +4.71`, Fair Total `31.09`)
- **360 Board Depth:** `211` evaluated rows (`0` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| NYJ @ MIA Period (`NYJ`) | `TEAM` | NYJ 1st Half Spread (+3.5) | `OVER 3.5` | `2.06` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | 1st Half Total Passing Yards | `UNDER 78.5` | `63.62` / `61.08` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kenyon Sadiq (`NYJ`) | `TE` | 1st Half Total Receiving Yards | `UNDER 9.5` | `6.41` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Bell (`MIA`) | `WR` | 1st Half Total Receiving Yards | `OVER 1.5` | `5.11` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Isaiah Williams (`NYJ`) | `WR` | 1st Half Total Receiving Yards | `OVER 0.5` | `5.76` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Braelon Allen (`NYJ`) | `RB` | 1st Half Total Rushing Yards | `OVER 19.5` | `29.85` / `27.76` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | 1st Quarter Total Passing Yards | `UNDER 34.5` | `25.80` / `24.25` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Malik Washington (`MIA`) | `WR` | 1st Quarter Total Receiving Yards | `OVER 0.5` | `5.98` / `5.26` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| NYJ @ MIA Period (`NYJ`) | `TEAM` | NYJ 2nd Quarter Spread (+2.5) | `OVER 2.5` | `1.32` / `1.28` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Adonai Mitchell (`NYJ`) | `WR` | 1st Quarter Total Receiving Yards | `OVER 0.5` | `6.24` / `5.49` | `Sim Fair` | `0.7767` (`[0.765, 0.788]`) | `+0.0000` | `-348` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Geno Smith (`NYJ`) | `QB` | Longest Rush (incl. overtime) | `OVER 3.5` | `6.32` / `5.75` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | Pass Completions | `UNDER 15.5` | `12.34` / `12.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Geno Smith (`NYJ`) | `QB` | Passing TDs | `UNDER 1.5` | `0.92` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | Passing Yards | `UNDER 169.5` | `131.36` / `128.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 30.5` | `24.23` / `24.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 181.5` | `137.50` / `134.75` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Geno Smith (`NYJ`) | `QB` | Rushing Yards | `OVER 3.5` | `7.05` / `6.00` | `Sim Fair` | `0.7723` (`[0.761, 0.784]`) | `+0.0000` | `-339` | `73/100` | `PASS_UNPRICED_MARKET` |
| Geno Smith (`NYJ`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.43` / `0.00` | `Sim Fair` | `0.7535` (`[0.742, 0.765]`) | `+0.0000` | `-306` | `72/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | Passing TDs | `UNDER 0.5` | `0.49` / `0.00` | `Sim Fair` | `0.7024` (`[0.691, 0.714]`) | `+0.0000` | `-236` | `67/100` | `PASS_UNPRICED_MARKET` |
| Geno Smith (`NYJ`) | `QB` | Pass Completions | `UNDER 19.5` | `18.27` / `18.00` | `Sim Fair` | `0.6662` (`[0.654, 0.678]`) | `+0.0000` | `-200` | `64/100` | `PASS_UNPRICED_MARKET` |
| Kyle McCord (`MIA`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 31.5` | `29.00` / `27.00` | `Sim Fair` | `0.6498` (`[0.638, 0.661]`) | `+0.0000` | `-186` | `63/100` | `PASS_UNPRICED_MARKET` |
| Geno Smith (`NYJ`) | `QB` | Passing Yards | `UNDER 205.5` | `191.18` / `189.00` | `Sim Fair` | `0.6405` (`[0.629, 0.652]`) | `+0.0000` | `-178` | `62/100` | `PASS_UNPRICED_MARKET` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Adonai Mitchell (`NYJ`) | `WR` | Longest Reception (incl. overtime) | `UNDER 19.5` | `15.60` / `14.35` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ollie Gordon II (`MIA`) | `RB` | Longest Rush (incl. overtime) | `OVER 15.5` | `28.35` / `25.80` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Breece Hall (`NYJ`) | `RB` | Longest Rush (incl. overtime) | `OVER 14.5` | `20.82` / `18.95` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Braelon Allen (`NYJ`) | `RB` | Longest Rush (incl. overtime) | `OVER 12.5` | `19.06` / `17.35` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Greg Dulcich (`MIA`) | `TE` | Receiving Yards | `UNDER 22.5` | `16.16` / `15.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kenyon Sadiq (`NYJ`) | `TE` | Receiving Yards | `UNDER 19.5` | `12.84` / `12.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ollie Gordon II (`MIA`) | `RB` | Receiving Yards | `UNDER 10.5` | `4.66` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Braelon Allen (`NYJ`) | `RB` | Receiving Yards | `OVER 2.5` | `6.05` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Malik Washington (`MIA`) | `WR` | Receptions | `UNDER 3.5` | `2.59` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Caleb Douglas (`MIA`) | `WR` | Receptions | `UNDER 3.5` | `2.26` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Greg Dulcich (`MIA`) | `TE` | Receptions | `UNDER 2.5` | `1.52` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ollie Gordon II (`MIA`) | `RB` | Receptions | `UNDER 2.5` | `0.87` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kenyon Sadiq (`NYJ`) | `TE` | Receptions | `UNDER 2.5` | `1.36` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Bell (`MIA`) | `WR` | Receptions | `UNDER 1.5` | `0.98` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| NYJ Offense (`NYJ`) | `TEAM` | NYJ Team Total Touchdowns | `UNDER 2.5` | `1.61` / `1.46` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| MIA Offense (`MIA`) | `TEAM` | MIA Team Total Touchdowns | `UNDER 1.5` | `1.11` / `1.00` | `Sim Fair` | `0.7623` (`[0.751, 0.774]`) | `+0.0000` | `-321` | `72/100` | `PASS_UNPRICED_MARKET` |
| Ollie Gordon II (`MIA`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.41` / `0.32` | `Sim Fair` | `0.2599` (`[0.248, 0.272]`) | `+0.0000` | `+285` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Braelon Allen (`NYJ`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.34` / `0.28` | `Sim Fair` | `0.2041` (`[0.192, 0.216]`) | `+0.0000` | `+390` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Breece Hall (`NYJ`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.26` / `0.22` | `Sim Fair` | `0.1318` (`[0.120, 0.143]`) | `+0.0000` | `+659` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Ollie Gordon II (`MIA`) | `RB` | First TD Scorer | `YES 0.5` | `0.41` / `0.16` | `Sim Fair` | `0.0620` (`[0.050, 0.074]`) | `+0.0000` | `+1513` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Garrett Wilson (`NYJ`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.18` / `0.16` | `Sim Fair` | `0.0535` (`[0.042, 0.065]`) | `+0.0000` | `+1769` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Braelon Allen (`NYJ`) | `RB` | First TD Scorer | `YES 0.5` | `0.34` / `0.14` | `Sim Fair` | `0.0326` (`[0.021, 0.044]`) | `+0.0000` | `+2967` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Ollie Gordon II (`MIA`) | `RB` | 2+ Touchdowns Scored | `YES 1.5` | `0.41` / `0.06` | `Sim Fair` | `0.0200` (`[0.010, 0.032]`) | `+0.0000` | `+4900` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Braelon Allen (`NYJ`) | `RB` | 2+ Touchdowns Scored | `YES 1.5` | `0.34` / `0.04` | `Sim Fair` | `0.0200` (`[0.010, 0.032]`) | `+0.0000` | `+4900` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Jason Sanders (`NYJ`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.50` / `1.44` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Daniel Carlson (`MIA`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.12` / `1.07` | `Sim Fair` | `0.7596` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Jason Sanders (`NYJ`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `2.08` / `2.00` | `Sim Fair` | `0.6402` (`[0.628, 0.652]`) | `+0.0000` | `-178` | `62/100` | `PASS_UNPRICED_MARKET` |
| Daniel Carlson (`MIA`) | `K` | Total Kicking Points (incl. overtime) | `OVER 5.5` | `6.27` / `6.00` | `Sim Fair` | `0.6145` (`[0.603, 0.626]`) | `+0.0000` | `-159` | `60/100` | `PASS_UNPRICED_MARKET` |
| Jason Sanders (`NYJ`) | `K` | Total Kicking Points (incl. overtime) | `OVER 7.5` | `7.77` / `8.00` | `Sim Fair` | `0.5375` (`[0.526, 0.549]`) | `+0.0000` | `-116` | `53/100` | `PASS_UNPRICED_MARKET` |
| Daniel Carlson (`MIA`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.73` / `2.00` | `Sim Fair` | `0.5067` (`[0.495, 0.518]`) | `+0.0000` | `-103` | `51/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Demario Davis (`NYJ`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.64` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Johnson (`MIA`) | `CB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.53` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Brandon Stephens (`NYJ`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 3.5` | `2.67` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| NYJ D/ST (`NYJ`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `9.74` / `9.39` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Dante Trader Jr. (`MIA`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 5.5` | `4.55` / `4.00` | `Sim Fair` | `0.7534` (`[0.742, 0.765]`) | `+0.0000` | `-306` | `72/100` | `PASS_UNPRICED_MARKET` |
| David Bailey (`NYJ`) | `LB` | Total Tackles (incl. overtime) | `OVER 1.5` | `2.44` / `2.00` | `Sim Fair` | `0.7493` (`[0.738, 0.761]`) | `+0.0000` | `-299` | `71/100` | `PASS_UNPRICED_MARKET` |
| Azareye'h Thomas (`NYJ`) | `CB` | Total Tackles (incl. overtime) | `UNDER 2.5` | `2.09` / `2.00` | `Sim Fair` | `0.7039` (`[0.692, 0.716]`) | `+0.0000` | `-238` | `67/100` | `PASS_UNPRICED_MARKET` |
| Jordyn Brooks (`MIA`) | `LB` | Total Tackles (incl. overtime) | `UNDER 4.5` | `3.88` / `4.00` | `Sim Fair` | `0.7013` (`[0.690, 0.713]`) | `+0.0000` | `-235` | `67/100` | `PASS_UNPRICED_MARKET` |
| Brandon Stephens (`NYJ`) | `CB` | Total Assists (incl. overtime) | `UNDER 0.5` | `0.51` / `0.00` | `Sim Fair` | `0.6858` (`[0.674, 0.698]`) | `+0.0000` | `-218` | `66/100` | `PASS_UNPRICED_MARKET` |
| Jordyn Brooks (`MIA`) | `LB` | Total Assists (incl. overtime) | `UNDER 5.5` | `4.87` / `5.00` | `Sim Fair` | `0.6835` (`[0.672, 0.695]`) | `+0.0000` | `-216` | `66/100` | `PASS_UNPRICED_MARKET` |
| Brandon Stephens (`NYJ`) | `CB` | Total Tackles (incl. overtime) | `UNDER 2.5` | `2.16` / `2.00` | `Sim Fair` | `0.6803` (`[0.669, 0.692]`) | `+0.0000` | `-213` | `65/100` | `PASS_UNPRICED_MARKET` |
| Jacob Rodriguez (`MIA`) | `LB` | Total Tackles (incl. overtime) | `UNDER 4.5` | `3.98` / `4.00` | `Sim Fair` | `0.6770` (`[0.665, 0.689]`) | `+0.0000` | `-210` | `65/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_nyj_mia_sgp_2leg` (2-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `MIA +6.0` (`-111`) + `Geno Smith Longest Passing Completion (incl. overtime) UNDER 33.5` (`-141`) -> Joint Prob `0.3054` (`BCa 90 CI [0.2874, 0.3192]`, Indep `0.3221`, Lift `-0.0167`), Fair `+227`, Target Playable `+188`, Conviction `52/100`
- **`w12_nyj_mia_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `MIA +6.0` (`-111`) + `Geno Smith Longest Passing Completion (incl. overtime) UNDER 33.5` (`-141`) + `Garrett Wilson Longest Reception (incl. overtime) OVER 21.5` (`-106`) -> Joint Prob `0.2075` (`BCa 90 CI [0.1766, 0.2342]`, Indep `0.1659`, Lift `+0.0416`), Fair `+382`, Target Playable `+314`, Conviction `51/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Ollie Gordon II` (`MIA RB`, `$13500`, `22.12` pts) | **FLEX:** Breece Hall (`RB`, `$8000`, `12.58` pts), Geno Smith (`QB`, `$7800`, `11.96` pts), Garrett Wilson (`WR`, `$7400`, `11.08` pts), Braelon Allen (`RB`, `$7000`, `10.43` pts), NYJ DST (`DST`, `$3800`, `9.74` pts) | **Total Salary:** `$47500` | **Projected:** `77.91` DK pts

### 3.4 `ATL @ MIN` (`2026_12_ATL_MIN`)

- **Kickoff & Lines:** `2026-11-29T18:00:00Z` | Posted Spread `MIN -6.5` (`-104/-115`) | Posted Total `41.5` (`-104/-115`) | Moneyline `ATL 252` / `MIN -310`
- **Official Referee Crew:** **Shawn Smith** (EB penalties/game `12.17`, EB offensive holding/game `2.08`, DPI/game `1.21`)
- **Verified Starting QBs:** `ATL` **Michael Penix Jr.** vs `MIN` **Kirk Cousins** | Slate-Board Posterior Home `0.6308` | Conserved `10,000`-World Projection: `ATL 13.57` - `MIN 17.58` (Fair Spread `MIN -4.01`, Fair Total `31.15`)
- **360 Board Depth:** `178` evaluated rows (`0` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Kirk Cousins (`MIN`) | `QB` | 1st Half Total Passing Yards | `UNDER 137.5` | `90.14` / `86.53` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Michael Penix Jr. (`ATL`) | `QB` | 1st Half Total Passing Yards | `UNDER 89.5` | `58.46` / `56.12` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Justin Jefferson (`MIN`) | `WR` | 1st Half Total Receiving Yards | `UNDER 46.5` | `31.17` / `29.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| T.J. Hockenson (`MIN`) | `TE` | 1st Half Total Receiving Yards | `UNDER 23.5` | `16.85` / `15.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jauan Jennings (`MIN`) | `WR` | 1st Half Total Receiving Yards | `UNDER 11.5` | `7.37` / `6.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle Pitts Sr. (`ATL`) | `TE` | 1st Half Total Receiving Yards | `UNDER 11.5` | `0.53` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Bijan Robinson (`ATL`) | `RB` | 1st Half Total Rushing Yards | `OVER 38.5` | `56.83` / `52.85` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Aaron Jones Sr. (`MIN`) | `RB` | 1st Half Total Rushing Yards | `UNDER 15.5` | `0.12` / `0.11` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kirk Cousins (`MIN`) | `QB` | 1st Quarter Total Passing Yards | `UNDER 60.5` | `37.16` / `34.93` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Michael Penix Jr. (`ATL`) | `QB` | 1st Quarter Total Passing Yards | `UNDER 36.5` | `23.30` / `21.90` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Kirk Cousins (`MIN`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 36.5` | `31.31` / `29.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kirk Cousins (`MIN`) | `QB` | Pass Completions | `UNDER 21.5` | `17.37` / `17.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Michael Penix Jr. (`ATL`) | `QB` | Pass Completions | `UNDER 16.5` | `12.08` / `12.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kirk Cousins (`MIN`) | `QB` | Passing TDs | `UNDER 1.5` | `0.82` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kirk Cousins (`MIN`) | `QB` | Passing Yards | `UNDER 245.5` | `179.50` / `177.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Michael Penix Jr. (`ATL`) | `QB` | Passing Yards | `UNDER 190.5` | `124.51` / `121.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kirk Cousins (`MIN`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 33.5` | `29.43` / `29.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Michael Penix Jr. (`ATL`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 31.5` | `20.54` / `20.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kirk Cousins (`MIN`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 249.5` | `181.90` / `178.26` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Michael Penix Jr. (`ATL`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 200.5` | `132.78` / `130.12` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Michael Penix Jr. (`ATL`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 32.5` | `27.73` / `26.00` | `Sim Fair` | `0.7719` (`[0.760, 0.784]`) | `+0.0000` | `-338` | `73/100` | `PASS_UNPRICED_MARKET` |
| Kirk Cousins (`MIN`) | `QB` | Rushing Yards | `OVER 0.5` | `2.40` / `0.00` | `Sim Fair` | `0.7350` (`[0.723, 0.747]`) | `+0.0000` | `-277` | `70/100` | `PASS_UNPRICED_MARKET` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Jauan Jennings (`MIN`) | `WR` | Longest Reception (incl. overtime) | `UNDER 15.5` | `10.79` / `9.92` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle Pitts Sr. (`ATL`) | `TE` | Longest Reception (incl. overtime) | `UNDER 15.5` | `7.40` / `6.81` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Bijan Robinson (`ATL`) | `RB` | Longest Rush (incl. overtime) | `OVER 16.5` | `31.95` / `29.07` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Aaron Jones Sr. (`MIN`) | `RB` | Longest Rush (incl. overtime) | `UNDER 12.5` | `5.20` / `4.73` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Justin Jefferson (`MIN`) | `WR` | Receiving Yards | `UNDER 86.5` | `62.08` / `59.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| T.J. Hockenson (`MIN`) | `TE` | Receiving Yards | `UNDER 45.5` | `33.54` / `31.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle Pitts Sr. (`ATL`) | `TE` | Receiving Yards | `UNDER 30.5` | `1.11` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jauan Jennings (`MIN`) | `WR` | Receiving Yards | `UNDER 25.5` | `14.67` / `13.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Bijan Robinson (`ATL`) | `RB` | Receiving Yards | `UNDER 21.5` | `13.29` / `12.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Olamide Zaccheaus (`ATL`) | `WR` | Receiving Yards | `UNDER 15.5` | `6.28` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Beaux Collins (`ATL`) | `WR` | Receiving Yards | `UNDER 10.5` | `1.17` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Aaron Jones Sr. (`MIN`) | `RB` | Receiving Yards | `UNDER 7.5` | `0.89` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Justin Jefferson (`MIN`) | `WR` | Receptions | `UNDER 6.5` | `4.93` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| T.J. Hockenson (`MIN`) | `TE` | Receptions | `UNDER 4.5` | `3.22` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| ATL Offense (`ATL`) | `TEAM` | ATL Team Total Touchdowns | `UNDER 2.5` | `1.14` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| MIN Offense (`MIN`) | `TEAM` | MIN Team Total Touchdowns | `UNDER 1.5` | `1.43` / `1.28` | `Sim Fair` | `0.6193` (`[0.608, 0.631]`) | `+0.0000` | `-163` | `60/100` | `PASS_UNPRICED_MARKET` |
| Bijan Robinson (`ATL`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.40` / `0.31` | `Sim Fair` | `0.2516` (`[0.240, 0.263]`) | `+0.0000` | `+297` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Justin Jefferson (`MIN`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.29` / `0.24` | `Sim Fair` | `0.1584` (`[0.147, 0.170]`) | `+0.0000` | `+531` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Bijan Robinson (`ATL`) | `RB` | First TD Scorer | `YES 0.5` | `0.40` / `0.18` | `Sim Fair` | `0.0769` (`[0.065, 0.089]`) | `+0.0000` | `+1200` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| T.J. Hockenson (`MIN`) | `TE` | Anytime TD Scorer | `YES 0.5` | `0.19` / `0.17` | `Sim Fair` | `0.0623` (`[0.051, 0.074]`) | `+0.0000` | `+1505` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Jordan Mason (`MIN`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.15` / `0.14` | `Sim Fair` | `0.0269` (`[0.015, 0.039]`) | `+0.0000` | `+3617` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Justin Jefferson (`MIN`) | `WR` | First TD Scorer | `YES 0.5` | `0.29` / `0.13` | `Sim Fair` | `0.0232` (`[0.011, 0.035]`) | `+0.0000` | `+4210` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Bijan Robinson (`ATL`) | `RB` | 2+ Touchdowns Scored | `YES 1.5` | `0.40` / `0.06` | `Sim Fair` | `0.0200` (`[0.010, 0.032]`) | `+0.0000` | `+4900` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Justin Jefferson (`MIN`) | `WR` | 2+ Touchdowns Scored | `YES 1.5` | `0.29` / `0.03` | `Sim Fair` | `0.0200` (`[0.010, 0.032]`) | `+0.0000` | `+4900` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Will Reichard (`MIN`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.33` / `1.28` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jake Moody (`ATL`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.12` / `1.07` | `Sim Fair` | `0.7596` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Will Reichard (`MIN`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `2.32` / `2.00` | `Sim Fair` | `0.7152` (`[0.704, 0.727]`) | `+0.0000` | `-251` | `68/100` | `PASS_UNPRICED_MARKET` |
| Jake Moody (`ATL`) | `K` | Total Kicking Points (incl. overtime) | `OVER 5.5` | `6.26` / `6.00` | `Sim Fair` | `0.6130` (`[0.601, 0.625]`) | `+0.0000` | `-158` | `60/100` | `PASS_UNPRICED_MARKET` |
| Will Reichard (`MIN`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 8.5` | `8.36` / `8.00` | `Sim Fair` | `0.5170` (`[0.505, 0.529]`) | `+0.0000` | `-107` | `51/100` | `PASS_UNPRICED_MARKET` |
| Jake Moody (`ATL`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.72` / `2.00` | `Sim Fair` | `0.5026` (`[0.491, 0.514]`) | `+0.0000` | `-101` | `50/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Kendal Daniels (`ATL`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.59` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joshua Metellus (`MIN`) | `S` | Total Assists (incl. overtime) | `UNDER 2.5` | `1.45` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| C.J. Henderson (`ATL`) | `CB` | Total Assists (incl. overtime) | `UNDER 1.5` | `0.89` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Byron Murphy Jr. (`MIN`) | `CB` | Total Assists (incl. overtime) | `OVER 0.5` | `1.48` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joshua Metellus (`MIN`) | `S` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.04` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Xavier Watts (`ATL`) | `S` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.62` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kendal Daniels (`ATL`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 8.5` | `6.70` / `7.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Eric Wilson (`MIN`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 6.5` | `5.13` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joshua Metellus (`MIN`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 5.5` | `3.49` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| A.J. Terrell Jr. (`ATL`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 4.5` | `3.39` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| MIN D/ST (`MIN`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `10.32` / `9.97` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Xavier Watts (`ATL`) | `S` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.71` / `3.00` | `Sim Fair` | `0.7762` (`[0.764, 0.788]`) | `+0.0000` | `-347` | `73/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_atl_min_sgp_2leg` (2-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `ATL +6.5` (`-104`) + `Kirk Cousins Longest Passing Completion (incl. overtime) UNDER 36.5` (`-355`) -> Joint Prob `0.4623` (`BCa 90 CI [0.4440, 0.4764]`, Indep `0.4680`, Lift `-0.0057`), Fair `+116`, Target Playable `-111`, Conviction `65/100`
- **`w12_atl_min_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `ATL +6.5` (`-104`) + `Kirk Cousins Longest Passing Completion (incl. overtime) UNDER 36.5` (`-355`) + `Justin Jefferson Longest Reception (incl. overtime) UNDER 26.5` (`-213`) -> Joint Prob `0.3642` (`BCa 90 CI [0.3330, 0.3912]`, Indep `0.3184`, Lift `+0.0458`), Fair `+175`, Target Playable `+136`, Conviction `64/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Bijan Robinson` (`ATL RB`, `$15900`, `27.64` pts) | **FLEX:** Drake London (`WR`, `$8200`, `12.88` pts), Justin Jefferson (`WR`, `$8200`, `12.82` pts), MIN DST (`DST`, `$4000`, `10.32` pts), Kirk Cousins (`QB`, `$7000`, `10.18` pts), Jordan Mason (`RB`, `$6200`, `8.31` pts) | **Total Salary:** `$49500` | **Projected:** `82.16` DK pts

### 3.5 `TEN @ JAX` (`2026_12_TEN_JAX`)

- **Kickoff & Lines:** `2026-11-29T18:00:00Z` | Posted Spread `JAX -13.5` (`-104/-115`) | Posted Total `47.5` (`-116/-104`) | Moneyline `TEN 620` / `JAX -930`
- **Official Referee Crew:** **Bill Vinovich** (EB penalties/game `11.20`, EB offensive holding/game `1.82`, DPI/game `1.00`)
- **Verified Starting QBs:** `TEN` **Cam Ward** vs `JAX` **Trevor Lawrence** | Slate-Board Posterior Home `0.8139` | Conserved `10,000`-World Projection: `TEN 14.45` - `JAX 25.25` (Fair Spread `JAX -10.80`, Fair Total `39.70`)
- **360 Board Depth:** `210` evaluated rows (`0` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Cam Ward (`TEN`) | `QB` | 1st Half Total Passing Yards | `UNDER 98.5` | `72.14` / `69.25` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Josh Cameron (`JAX`) | `WR` | 1st Half Total Receiving Yards | `UNDER 22.5` | `15.63` / `13.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Rodriguez Jr. (`JAX`) | `RB` | 1st Half Total Rushing Yards | `OVER 36.5` | `62.70` / `58.31` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tony Pollard (`TEN`) | `RB` | 1st Half Total Rushing Yards | `OVER 27.5` | `59.18` / `55.03` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | 1st Quarter Total Passing Yards | `UNDER 40.5` | `29.40` / `27.64` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| TEN @ JAX Period (`TEN`) | `TEAM` | TEN 1st Half Total Points | `UNDER 16.5` | `7.05` / `6.84` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| TEN @ JAX Period (`JAX`) | `TEAM` | JAX 1st Half Total Points | `OVER 7.5` | `12.84` / `12.45` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| TEN @ JAX 2H Simulated (`JAX`) | `TEAM` | JAX 2nd Half Fair Spread | `OVER (Sim)` | `-5.12` / `-4.92` | `Sim Fair` | `0.7706` (`[0.759, 0.782]`) | `+0.0000` | `-336` | `73/100` | `PASS_NO_TWO_SIDED_BOOK_PRICE` |
| Tony Pollard (`TEN`) | `RB` | 1st Quarter Total Rushing Yards | `OVER 12.5` | `23.33` / `20.99` | `Sim Fair` | `0.7705` (`[0.759, 0.782]`) | `+0.0000` | `-336` | `73/100` | `PASS_UNPRICED_MARKET` |
| Brenton Strange (`JAX`) | `TE` | 1st Half Total Receiving Yards | `OVER 21.5` | `29.00` / `26.00` | `Sim Fair` | `0.7583` (`[0.747, 0.770]`) | `+0.0000` | `-314` | `72/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Cam Ward (`TEN`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 31.5` | `26.24` / `25.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Trevor Lawrence (`JAX`) | `QB` | Pass Completions | `UNDER 21.5` | `18.22` / `18.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | Pass Completions | `UNDER 21.5` | `17.96` / `18.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Trevor Lawrence (`JAX`) | `QB` | Passing TDs | `UNDER 2.5` | `1.76` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | Passing TDs | `UNDER 1.5` | `0.63` / `0.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | Passing Yards | `UNDER 216.5` | `155.49` / `153.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | Rushing Yards | `OVER 8.5` | `14.70` / `13.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 36.5` | `30.44` / `30.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 227.5` | `170.19` / `166.79` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Ward (`TEN`) | `QB` | Longest Rush (incl. overtime) | `OVER 6.5` | `7.96` / `7.24` | `Sim Fair` | `0.6598` (`[0.648, 0.671]`) | `+0.0000` | `-194` | `64/100` | `PASS_UNPRICED_MARKET` |
| Trevor Lawrence (`JAX`) | `QB` | Rushing Yards | `OVER 8.5` | `11.27` / `10.00` | `Sim Fair` | `0.6580` (`[0.646, 0.670]`) | `+0.0000` | `-192` | `63/100` | `PASS_UNPRICED_MARKET` |
| Trevor Lawrence (`JAX`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 30.5` | `29.11` / `29.00` | `Sim Fair` | `0.6479` (`[0.636, 0.660]`) | `+0.0000` | `-184` | `63/100` | `PASS_UNPRICED_MARKET` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Josh Cameron (`JAX`) | `WR` | Longest Reception (incl. overtime) | `UNDER 20.5` | `14.71` / `13.53` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Elic Ayomanor (`TEN`) | `WR` | Longest Reception (incl. overtime) | `UNDER 16.5` | `12.09` / `11.12` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Brenton Strange (`JAX`) | `TE` | Longest Reception (incl. overtime) | `OVER 15.5` | `21.44` / `19.73` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chimere Dike (`TEN`) | `WR` | Longest Reception (incl. overtime) | `UNDER 15.5` | `11.71` / `10.78` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Nate Boerkircher (`JAX`) | `TE` | Longest Reception (incl. overtime) | `OVER 8.5` | `11.96` / `11.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Rodriguez Jr. (`JAX`) | `RB` | Longest Rush (incl. overtime) | `OVER 15.5` | `32.30` / `29.39` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tony Pollard (`TEN`) | `RB` | Longest Rush (incl. overtime) | `OVER 13.5` | `30.75` / `27.99` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jakobi Meyers (`JAX`) | `WR` | Receiving Yards | `OVER 66.5` | `85.74` / `82.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Carnell Tate (`TEN`) | `WR` | Receiving Yards | `UNDER 52.5` | `37.37` / `34.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Josh Cameron (`JAX`) | `WR` | Receiving Yards | `UNDER 44.5` | `29.47` / `26.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Brenton Strange (`JAX`) | `TE` | Receiving Yards | `OVER 39.5` | `54.87` / `52.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chimere Dike (`TEN`) | `WR` | Receiving Yards | `UNDER 29.5` | `18.16` / `16.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Elic Ayomanor (`TEN`) | `WR` | Receiving Yards | `UNDER 27.5` | `19.59` / `18.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tony Pollard (`TEN`) | `RB` | Receiving Yards | `UNDER 17.5` | `9.78` / `9.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| TEN Offense (`TEN`) | `TEAM` | TEN Team Total Touchdowns | `UNDER 3.5` | `1.22` / `1.07` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| JAX Offense (`JAX`) | `TEAM` | JAX Team Total Touchdowns | `OVER 1.5` | `2.81` / `2.66` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chris Rodriguez Jr. (`JAX`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.91` / `0.54` | `Sim Fair` | `0.5477` (`[0.536, 0.559]`) | `+0.0000` | `-121` | `54/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Tony Pollard (`TEN`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.47` / `0.35` | `Sim Fair` | `0.3048` (`[0.293, 0.317]`) | `+0.0000` | `+228` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Brian Thomas Jr. (`JAX`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.36` / `0.29` | `Sim Fair` | `0.2189` (`[0.207, 0.231]`) | `+0.0000` | `+357` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Jakobi Meyers (`JAX`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.34` / `0.27` | `Sim Fair` | `0.1966` (`[0.185, 0.208]`) | `+0.0000` | `+409` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Brenton Strange (`JAX`) | `TE` | Anytime TD Scorer | `YES 0.5` | `0.31` / `0.26` | `Sim Fair` | `0.1787` (`[0.167, 0.190]`) | `+0.0000` | `+460` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Josh Cameron (`JAX`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.28` / `0.23` | `Sim Fair` | `0.1505` (`[0.139, 0.162]`) | `+0.0000` | `+564` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Chris Rodriguez Jr. (`JAX`) | `RB` | 2+ Touchdowns Scored | `YES 1.5` | `0.91` / `0.21` | `Sim Fair` | `0.1200` (`[0.108, 0.132]`) | `+0.0000` | `+733` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Nate Boerkircher (`JAX`) | `TE` | Anytime TD Scorer | `YES 0.5` | `0.24` / `0.21` | `Sim Fair` | `0.1179` (`[0.106, 0.130]`) | `+0.0000` | `+748` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Cam Little (`JAX`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 3.5` | `2.61` / `2.51` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Cam Little (`JAX`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 2.5` | `1.82` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joey Slye (`TEN`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.13` / `1.09` | `Sim Fair` | `0.7513` (`[0.740, 0.763]`) | `+0.0000` | `-302` | `71/100` | `PASS_UNPRICED_MARKET` |
| Cam Little (`JAX`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 9.5` | `8.13` / `8.00` | `Sim Fair` | `0.7057` (`[0.694, 0.717]`) | `+0.0000` | `-240` | `67/100` | `PASS_UNPRICED_MARKET` |
| Joey Slye (`TEN`) | `K` | Total Kicking Points (incl. overtime) | `OVER 5.5` | `6.53` / `6.00` | `Sim Fair` | `0.6533` (`[0.642, 0.665]`) | `+0.0000` | `-188` | `63/100` | `PASS_UNPRICED_MARKET` |
| Joey Slye (`TEN`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.79` / `2.00` | `Sim Fair` | `0.5314` (`[0.520, 0.543]`) | `+0.0000` | `-113` | `53/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Jessie Bates III (`JAX`) | `S` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.03` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jessie Bates III (`JAX`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 5.5` | `3.50` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Joshua Williams (`TEN`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `OVER 4.5` | `6.83` / `7.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| JAX D/ST (`JAX`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `9.76` / `9.41` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Anthony Hill Jr. (`TEN`) | `LB` | Total Assists (incl. overtime) | `OVER 3.5` | `4.87` / `5.00` | `Sim Fair` | `0.7704` (`[0.759, 0.782]`) | `+0.0000` | `-336` | `73/100` | `PASS_UNPRICED_MARKET` |
| Foyesade Oluokun (`JAX`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.76` / `3.00` | `Sim Fair` | `0.7631` (`[0.751, 0.775]`) | `+0.0000` | `-322` | `72/100` | `PASS_UNPRICED_MARKET` |
| Ventrell Miller (`JAX`) | `LB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.82` / `3.00` | `Sim Fair` | `0.7465` (`[0.735, 0.758]`) | `+0.0000` | `-294` | `71/100` | `PASS_UNPRICED_MARKET` |
| Montaric Brown (`JAX`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 3.5` | `2.86` / `3.00` | `Sim Fair` | `0.7353` (`[0.724, 0.747]`) | `+0.0000` | `-278` | `70/100` | `PASS_UNPRICED_MARKET` |
| Joshua Williams (`TEN`) | `CB` | Total Assists (incl. overtime) | `OVER 1.5` | `2.35` / `2.00` | `Sim Fair` | `0.7240` (`[0.712, 0.736]`) | `+0.0000` | `-262` | `69/100` | `PASS_UNPRICED_MARKET` |
| Alontae Taylor (`TEN`) | `CB` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.22` / `1.00` | `Sim Fair` | `0.7128` (`[0.701, 0.725]`) | `+0.0000` | `-248` | `68/100` | `PASS_UNPRICED_MARKET` |
| Joshua Williams (`TEN`) | `CB` | Total Tackles (incl. overtime) | `OVER 3.5` | `4.48` / `4.00` | `Sim Fair` | `0.6926` (`[0.681, 0.704]`) | `+0.0000` | `-225` | `66/100` | `PASS_UNPRICED_MARKET` |
| Antonio Johnson (`JAX`) | `S` | Total Assists (incl. overtime) | `OVER 1.5` | `2.24` / `2.00` | `Sim Fair` | `0.6913` (`[0.680, 0.703]`) | `+0.0000` | `-224` | `66/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_ten_jax_sgp_2leg` (2-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `TEN +13.5` (`-104`) + `Trevor Lawrence Longest Passing Completion (incl. overtime) UNDER 41.5` (`-127`) -> Joint Prob `0.3263` (`BCa 90 CI [0.3082, 0.3402]`, Indep `0.3404`, Lift `-0.0141`), Fair `+206`, Target Playable `+170`, Conviction `54/100`
- **`w12_ten_jax_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `TEN +13.5` (`-104`) + `Trevor Lawrence Longest Passing Completion (incl. overtime) UNDER 41.5` (`-127`) + `Jakobi Meyers Longest Reception (incl. overtime) OVER 25.5` (`-218`) -> Joint Prob `0.2843` (`BCa 90 CI [0.2532, 0.3112]`, Indep `0.2334`, Lift `+0.0509`), Fair `+252`, Target Playable `+202`, Conviction `57/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Chris Rodriguez Jr.` (`JAX RB`, `$15000`, `24.00` pts) | **FLEX:** Trevor Lawrence (`QB`, `$10200`, `17.78` pts), Tony Pollard (`RB`, `$10200`, `17.64` pts), Jakobi Meyers (`WR`, `$9400`, `15.61` pts), Brenton Strange (`TE`, `$7800`, `11.97` pts), Cam Ward (`QB`, `$7000`, `10.07` pts) | **Total Salary:** `$47800` | **Projected:** `82.40` DK pts

### 3.6 `BAL @ HOU` (`2026_12_BAL_HOU`)

- **Kickoff & Lines:** `2026-11-29T18:00:00Z` | Posted Spread `HOU -6.5` (`-110/-110`) | Posted Total `47.5` (`-108/-111`) | Moneyline `BAL 253` / `HOU -311`
- **Official Referee Crew:** **Brad Rogers** (EB penalties/game `12.16`, EB offensive holding/game `2.42`, DPI/game `1.05`)
- **Verified Starting QBs:** `BAL` **Jacoby Brissett** vs `HOU` **C.J. Stroud** | Slate-Board Posterior Home `0.5566` | Conserved `10,000`-World Projection: `BAL 18.12` - `HOU 19.99` (Fair Spread `HOU -1.87`, Fair Total `38.12`)
- **360 Board Depth:** `209` evaluated rows (`0` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Xavier Hutchinson (`HOU`) | `WR` | 1st Half Total Receiving Yards | `OVER 14.5` | `22.16` / `20.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Dalton Schultz (`HOU`) | `TE` | 1st Half Total Receiving Yards | `UNDER 10.5` | `4.86` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| David Montgomery (`HOU`) | `RB` | 1st Half Total Receiving Yards | `OVER 1.5` | `4.53` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Josh Cuevas (`BAL`) | `TE` | 1st Half Total Receiving Yards | `OVER 0.5` | `2.89` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Derrick Henry (`BAL`) | `RB` | 1st Half Total Rushing Yards | `OVER 28.5` | `57.87` / `53.82` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| David Montgomery (`HOU`) | `RB` | 1st Half Total Rushing Yards | `OVER 20.5` | `39.35` / `36.60` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Mark Andrews (`BAL`) | `TE` | 1st Quarter Total Receiving Yards | `OVER 0.5` | `4.68` / `4.12` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Xavier Hutchinson (`HOU`) | `WR` | 1st Quarter Total Receiving Yards | `OVER 0.5` | `8.41` / `7.40` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| BAL @ HOU Period (`BAL`) | `TEAM` | BAL 1st Half Total Points | `UNDER 13.5` | `8.99` / `8.72` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| C.J. Stroud (`HOU`) | `QB` | 1st Half Total Passing Yards | `UNDER 137.5` | `113.68` / `109.13` | `Sim Fair` | `0.7758` (`[0.764, 0.787]`) | `+0.0000` | `-346` | `73/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Jacoby Brissett (`BAL`) | `QB` | Pass Completions | `UNDER 22.5` | `17.19` / `17.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| C.J. Stroud (`HOU`) | `QB` | Pass Completions | `UNDER 21.5` | `18.17` / `18.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| C.J. Stroud (`HOU`) | `QB` | Passing TDs | `UNDER 2.5` | `1.35` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jacoby Brissett (`BAL`) | `QB` | Passing TDs | `UNDER 1.5` | `0.98` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jacoby Brissett (`BAL`) | `QB` | Passing Yards | `UNDER 231.5` | `188.86` / `186.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jacoby Brissett (`BAL`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 34.5` | `27.51` / `27.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jacoby Brissett (`BAL`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 238.5` | `191.38` / `187.55` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| C.J. Stroud (`HOU`) | `QB` | Passing Yards | `UNDER 259.5` | `227.14` / `225.00` | `Sim Fair` | `0.7621` (`[0.750, 0.774]`) | `+0.0000` | `-320` | `72/100` | `PASS_UNPRICED_MARKET` |
| C.J. Stroud (`HOU`) | `QB` | Total Passing Plus Rushing Yards (incl. overtime) | `UNDER 272.5` | `239.76` / `234.96` | `Sim Fair` | `0.7617` (`[0.750, 0.773]`) | `+0.0000` | `-320` | `72/100` | `PASS_UNPRICED_MARKET` |
| C.J. Stroud (`HOU`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 31.5` | `29.07` / `29.00` | `Sim Fair` | `0.7357` (`[0.724, 0.747]`) | `+0.0000` | `-278` | `70/100` | `PASS_UNPRICED_MARKET` |
| Jacoby Brissett (`BAL`) | `QB` | Longest Rush (incl. overtime) | `OVER 3.5` | `5.34` / `4.86` | `Sim Fair` | `0.6987` (`[0.687, 0.710]`) | `+0.0000` | `-232` | `67/100` | `PASS_UNPRICED_MARKET` |
| C.J. Stroud (`HOU`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.50` / `0.00` | `Sim Fair` | `0.6940` (`[0.682, 0.706]`) | `+0.0000` | `-227` | `66/100` | `PASS_UNPRICED_MARKET` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Rashod Bateman (`BAL`) | `WR` | Longest Reception (incl. overtime) | `UNDER 18.5` | `14.65` / `13.48` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Dalton Schultz (`HOU`) | `TE` | Longest Reception (incl. overtime) | `UNDER 13.5` | `9.47` / `8.71` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Derrick Henry (`BAL`) | `RB` | Longest Rush (incl. overtime) | `OVER 12.5` | `30.18` / `27.47` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| David Montgomery (`HOU`) | `RB` | Longest Rush (incl. overtime) | `OVER 12.5` | `22.06` / `20.07` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Zay Flowers (`BAL`) | `WR` | Receiving Yards | `UNDER 73.5` | `59.11` / `56.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Nico Collins (`HOU`) | `WR` | Receiving Yards | `OVER 62.5` | `84.08` / `80.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Xavier Hutchinson (`HOU`) | `WR` | Receiving Yards | `OVER 32.5` | `44.28` / `41.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Dalton Schultz (`HOU`) | `TE` | Receiving Yards | `UNDER 24.5` | `9.69` / `8.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Justice Hill (`BAL`) | `RB` | Receiving Yards | `UNDER 18.5` | `10.73` / `10.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Justice Hill (`BAL`) | `RB` | Receptions | `UNDER 3.5` | `1.72` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Derrick Henry (`BAL`) | `RB` | Receptions | `UNDER 2.5` | `1.50` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Dalton Schultz (`HOU`) | `TE` | Receptions | `UNDER 2.5` | `0.92` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Rashod Bateman (`BAL`) | `WR` | Receptions | `UNDER 2.5` | `1.75` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tank Dell (`HOU`) | `WR` | Receptions | `UNDER 2.5` | `1.80` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| BAL Offense (`BAL`) | `TEAM` | BAL Team Total Touchdowns | `UNDER 3.5` | `1.72` / `1.57` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| HOU Offense (`HOU`) | `TEAM` | HOU Team Total Touchdowns | `UNDER 2.5` | `1.95` / `1.80` | `Sim Fair` | `0.7513` (`[0.740, 0.763]`) | `+0.0000` | `-302` | `71/100` | `PASS_UNPRICED_MARKET` |
| Derrick Henry (`BAL`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.70` / `0.46` | `Sim Fair` | `0.4429` (`[0.431, 0.455]`) | `+0.0000` | `+126` | `45/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Nico Collins (`HOU`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.63` / `0.43` | `Sim Fair` | `0.4048` (`[0.393, 0.416]`) | `+0.0000` | `+147` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| David Montgomery (`HOU`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.47` / `0.35` | `Sim Fair` | `0.3012` (`[0.289, 0.313]`) | `+0.0000` | `+232` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Zay Flowers (`BAL`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.27` / `0.23` | `Sim Fair` | `0.1416` (`[0.130, 0.153]`) | `+0.0000` | `+606` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Xavier Hutchinson (`HOU`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.25` / `0.21` | `Sim Fair` | `0.1212` (`[0.110, 0.133]`) | `+0.0000` | `+725` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Derrick Henry (`BAL`) | `RB` | First TD Scorer | `YES 0.5` | `0.70` / `0.18` | `Sim Fair` | `0.0780` (`[0.066, 0.090]`) | `+0.0000` | `+1182` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Nico Collins (`HOU`) | `WR` | First TD Scorer | `YES 0.5` | `0.63` / `0.17` | `Sim Fair` | `0.0622` (`[0.051, 0.074]`) | `+0.0000` | `+1508` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Rashod Bateman (`BAL`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.17` / `0.15` | `Sim Fair` | `0.0417` (`[0.030, 0.053]`) | `+0.0000` | `+2298` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Ka'imi Fairbairn (`HOU`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.81` / `1.74` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Riley Patterson (`BAL`) | `K` | Total Kicking Points (incl. overtime) | `OVER 6.5` | `7.37` / `7.00` | `Sim Fair` | `0.6265` (`[0.615, 0.638]`) | `+0.0000` | `-168` | `61/100` | `PASS_UNPRICED_MARKET` |
| Ka'imi Fairbairn (`HOU`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 8.5` | `7.72` / `7.00` | `Sim Fair` | `0.6124` (`[0.601, 0.624]`) | `+0.0000` | `-158` | `60/100` | `PASS_UNPRICED_MARKET` |
| Ka'imi Fairbairn (`HOU`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.96` / `2.00` | `Sim Fair` | `0.5974` (`[0.586, 0.609]`) | `+0.0000` | `-148` | `58/100` | `PASS_UNPRICED_MARKET` |
| Riley Patterson (`BAL`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.92` / `2.00` | `Sim Fair` | `0.5823` (`[0.571, 0.594]`) | `+0.0000` | `-139` | `57/100` | `PASS_UNPRICED_MARKET` |
| Riley Patterson (`BAL`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.60` / `1.54` | `Sim Fair` | `0.5438` (`[0.532, 0.555]`) | `+0.0000` | `-119` | `54/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Henry To'oTo'o (`HOU`) | `LB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.66` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Nate Wiggins (`BAL`) | `CB` | Total Tackles (incl. overtime) | `UNDER 2.5` | `1.81` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Henry To'oTo'o (`HOU`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 7.5` | `5.70` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Nate Wiggins (`BAL`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 3.5` | `2.59` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Kyle Hamilton (`BAL`) | `S` | Total Assists (incl. overtime) | `UNDER 2.5` | `1.91` / `2.00` | `Sim Fair` | `0.7648` (`[0.753, 0.776]`) | `+0.0000` | `-325` | `73/100` | `PASS_UNPRICED_MARKET` |
| Jalen Pitre (`HOU`) | `S` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.21` / `1.00` | `Sim Fair` | `0.7173` (`[0.706, 0.729]`) | `+0.0000` | `-254` | `68/100` | `PASS_UNPRICED_MARKET` |
| Malaki Starks (`BAL`) | `S` | Total Assists (incl. overtime) | `UNDER 2.5` | `2.09` / `2.00` | `Sim Fair` | `0.7039` (`[0.692, 0.716]`) | `+0.0000` | `-238` | `67/100` | `PASS_UNPRICED_MARKET` |
| Kamari Lassiter (`HOU`) | `CB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `3.00` / `3.00` | `Sim Fair` | `0.6960` (`[0.684, 0.708]`) | `+0.0000` | `-229` | `67/100` | `PASS_UNPRICED_MARKET` |
| Calen Bullock (`HOU`) | `S` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.28` / `1.00` | `Sim Fair` | `0.6860` (`[0.674, 0.698]`) | `+0.0000` | `-218` | `66/100` | `PASS_UNPRICED_MARKET` |
| Henry To'oTo'o (`HOU`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `3.04` / `3.00` | `Sim Fair` | `0.6848` (`[0.673, 0.697]`) | `+0.0000` | `-217` | `66/100` | `PASS_UNPRICED_MARKET` |
| Kamari Lassiter (`HOU`) | `CB` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.30` / `1.00` | `Sim Fair` | `0.6771` (`[0.665, 0.689]`) | `+0.0000` | `-210` | `65/100` | `PASS_UNPRICED_MARKET` |
| Derek Stingley Jr. (`HOU`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 3.5` | `3.08` / `3.00` | `Sim Fair` | `0.6736` (`[0.662, 0.685]`) | `+0.0000` | `-206` | `65/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_bal_hou_sgp_2leg` (2-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `BAL +6.5` (`-110`) + `C.J. Stroud Longest Passing Completion (incl. overtime) UNDER 38.5` (`-122`) -> Joint Prob `0.3603` (`BCa 90 CI [0.3421, 0.3743]`, Indep `0.3752`, Lift `-0.0149`), Fair `+178`, Target Playable `+144`, Conviction `57/100`
- **`w12_bal_hou_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `BAL +6.5` (`-110`) + `C.J. Stroud Longest Passing Completion (incl. overtime) UNDER 38.5` (`-122`) + `Nico Collins Longest Reception (incl. overtime) OVER 24.5` (`-247`) -> Joint Prob `0.3235` (`BCa 90 CI [0.2923, 0.3504]`, Indep `0.2672`, Lift `+0.0563`), Fair `+209`, Target Playable `+166`, Conviction `60/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Zay Flowers` (`BAL WR`, `$11700`, `18.50` pts) | **FLEX:** Derrick Henry (`RB`, `$10400`, `18.25` pts), Nico Collins (`WR`, `$10200`, `17.60` pts), C.J. Stroud (`QB`, `$9400`, `15.73` pts), HOU DST (`DST`, `$4000`, `7.43` pts), BAL DST (`DST`, `$3800`, `6.76` pts) | **Total Salary:** `$49500` | **Projected:** `84.27` DK pts

### 3.7 `NE @ LAC` (`2026_12_NE_LAC`)

- **Kickoff & Lines:** `2026-11-29T21:05:00Z` | Posted Spread `LAC +3.0` (`-118/-102`) | Posted Total `36.5` (`-104/-116`) | Moneyline `NE -178` / `LAC 150`
- **Official Referee Crew:** **John Hussey** (EB penalties/game `11.56`, EB offensive holding/game `1.99`, DPI/game `1.04`)
- **Verified Starting QBs:** `NE` **Tommy DeVito** vs `LAC` **DJ Uiagalelei** | Slate-Board Posterior Home `0.3253` | Conserved `10,000`-World Projection: `NE 20.00` - `LAC 14.12` (Fair Spread `LAC +5.88`, Fair Total `34.12`)
- **360 Board Depth:** `178` evaluated rows (`52` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| NE @ LAC Period (`LAC`) | `TEAM` | LAC 1st Half Total Points | `UNDER 9.5` | `6.91` / `6.70` | `125/-144` | `0.7087` (`[0.697, 0.720]`) | `+0.1383` | `-243` | `77/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| NE @ LAC Period (`NE`) | `TEAM` | NE 1st Quarter Spread (-0.5) | `OVER -0.5` | `1.05` / `1.02` | `135/-156` | `0.5437` (`[0.532, 0.555]`) | `+0.1325` | `-119` | `62/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| NE @ LAC Period (`LAC`) | `TEAM` | 1st Half Total | `UNDER 17.5` | `16.71` / `16.21` | `-103/-111` | `0.5415` (`[0.530, 0.553]`) | `+0.0325` | `-118` | `56/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| NE @ LAC Period (`NE`) | `TEAM` | NE 1st Half Total Points | `OVER 8.5` | `9.80` / `9.51` | `-155/134` | `0.6078` (`[0.596, 0.620]`) | `+0.0206` | `-155` | `61/100` | `PASS_SUB_3P5_PCT_EDGE` |
| NE @ LAC Period (`LAC`) | `TEAM` | 1st Quarter Total | `UNDER 7.0` | `6.41` / `6.22` | `107/-125` | `0.5449` (`[0.533, 0.557]`) | `+0.0100` | `-120` | `54/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| NE @ LAC Period (`NE`) | `TEAM` | NE 1st Half Spread (-2.5) | `OVER -2.5` | `2.89` / `2.80` | `-113/101` | `0.5207` (`[0.509, 0.532]`) | `+0.0046` | `-109` | `52/100` | `PASS_SUB_3P5_PCT_EDGE` |
| NE @ LAC Period (`LAC`) | `TEAM` | LAC 1st Half Spread (+2.5) | `OVER 2.5` | `-2.89` / `-2.80` | `101/-113` | `0.4760` (`[0.464, 0.488]`) | `-0.0079` | `+110` | `48/100` | `PASS_SUB_3P5_PCT_EDGE` |
| NE @ LAC Period (`LAC`) | `TEAM` | LAC 1st Quarter Spread (+0.5) | `OVER 0.5` | `-1.05` / `-1.02` | `-156/135` | `0.4545` (`[0.443, 0.466]`) | `-0.1343` | `+120` | `46/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| Mack Hollins (`NE`) | `WR` | 1st Half Total Receiving Yards | `OVER 14.5` | `28.21` / `26.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| DeMario Douglas (`NE`) | `WR` | 1st Half Total Receiving Yards | `OVER 12.5` | `25.84` / `23.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| DJ Uiagalelei (`LAC`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 25.5` | `23.04` / `23.00` | `-124/103` | `0.7636` (`[0.752, 0.775]`) | `+0.2927` | `-323` | `78/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| DJ Uiagalelei (`LAC`) | `QB` | Rushing Yards | `UNDER 12.5` | `1.41` / `0.00` | `-109/-111` | `0.7800` (`[0.768, 0.792]`) | `+0.2778` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tommy DeVito (`NE`) | `QB` | Rushing Yards | `UNDER 20.5` | `10.12` / `8.00` | `-107/-113` | `0.7800` (`[0.768, 0.792]`) | `+0.2735` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| DJ Uiagalelei (`LAC`) | `QB` | Pass Completions | `UNDER 14.5` | `13.51` / `13.00` | `-135/112` | `0.6609` (`[0.649, 0.673]`) | `+0.2100` | `-195` | `77/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tommy DeVito (`NE`) | `QB` | Total Passing Interceptions (incl. overtime) | `OVER 0.5` | `1.06` / `1.00` | `100/-121` | `0.6721` (`[0.660, 0.684]`) | `+0.1948` | `-205` | `77/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Tommy DeVito (`NE`) | `QB` | Passing Yards | `OVER 175.5` | `190.64` / `188.00` | `108/-130` | `0.6420` (`[0.630, 0.654]`) | `+0.1824` | `-179` | `74/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| DJ Uiagalelei (`LAC`) | `QB` | Passing Yards | `UNDER 153.5` | `139.99` / `137.00` | `-110/-110` | `0.6472` (`[0.635, 0.659]`) | `+0.1472` | `-183` | `72/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| DJ Uiagalelei (`LAC`) | `QB` | Passing TDs | `UNDER 0.5` | `0.60` / `0.00` | `-113/-107` | `0.6145` (`[0.603, 0.626]`) | `+0.1210` | `-159` | `68/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tommy DeVito (`NE`) | `QB` | Pass Completions | `UNDER 17.5` | `16.67` / `17.00` | `102/-123` | `0.6271` (`[0.615, 0.639]`) | `+0.1001` | `-168` | `67/100` | `PLAY` |
| DJ Uiagalelei (`LAC`) | `QB` | Total Passing Interceptions (incl. overtime) | `OVER 0.5` | `0.96` / `1.00` | `-140/115` | `0.6211` (`[0.609, 0.633]`) | `+0.0647` | `-164` | `64/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Tommy DeVito (`NE`) | `QB` | Passing TDs | `OVER 0.5` | `1.16` / `1.00` | `-223/180` | `0.7178` (`[0.706, 0.730]`) | `+0.0587` | `-254` | `72/100` | `PASS_HEAVY_JUICE_CAP` |
| Tommy DeVito (`NE`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 27.5` | `27.38` / `27.00` | `-110/-110` | `0.5290` (`[0.517, 0.541]`) | `+0.0290` | `-112` | `54/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Corey Kiner (`NE`) | `RB` | Rushing Attempts | `UNDER 7.5` | `2.78` / `2.00` | `-150/123` | `0.7800` (`[0.768, 0.792]`) | `+0.3523` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Kimani Vidal (`LAC`) | `RB` | Receptions | `UNDER 1.5` | `0.95` / `1.00` | `-141/117` | `0.7800` (`[0.768, 0.792]`) | `+0.3394` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Eli Raridon (`NE`) | `TE` | Receptions | `UNDER 1.5` | `0.74` / `1.00` | `-131/108` | `0.7800` (`[0.768, 0.792]`) | `+0.3212` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Mack Hollins (`NE`) | `WR` | Receiving Yards | `OVER 31.5` | `55.92` / `53.00` | `102/-123` | `0.7800` (`[0.768, 0.792]`) | `+0.3070` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Hunter Henry (`NE`) | `TE` | Receptions | `UNDER 2.5` | `1.11` / `1.00` | `-122/101` | `0.7800` (`[0.768, 0.792]`) | `+0.3048` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Omarion Hampton (`LAC`) | `RB` | Rushing Attempts | `OVER 16.5` | `26.99` / `27.00` | `-104/-117` | `0.7800` (`[0.768, 0.792]`) | `+0.2940` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Omarion Hampton (`LAC`) | `RB` | Rushing Yards | `OVER 63.5` | `121.02` / `118.00` | `-107/-114` | `0.7800` (`[0.768, 0.792]`) | `+0.2875` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Corey Kiner (`NE`) | `RB` | Rushing Yards | `UNDER 27.5` | `12.80` / `11.00` | `-113/-107` | `0.7800` (`[0.768, 0.792]`) | `+0.2865` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Rhamondre Stevenson (`NE`) | `RB` | Rushing Yards | `OVER 48.5` | `97.51` / `95.00` | `-109/-111` | `0.7800` (`[0.768, 0.792]`) | `+0.2822` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Hunter Henry (`NE`) | `TE` | Receiving Yards | `UNDER 22.5` | `11.01` / `10.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tre' Harris (`LAC`) | `WR` | Receiving Yards | `UNDER 25.5` | `11.41` / `10.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Eli Raridon (`NE`) | `TE` | Receiving Yards | `UNDER 14.5` | `7.22` / `5.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Efton Chism III (`NE`) | `WR` | Receiving Yards | `OVER 12.5` | `20.30` / `18.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Kyle Williams (`NE`) | `WR` | Receiving Yards | `UNDER 10.5` | `3.50` / `0.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Rhamondre Stevenson (`NE`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.38` / `0.29` | `125/-152` | `0.7701` (`[0.758, 0.782]`) | `+0.1943` | `-335` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Omarion Hampton (`LAC`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.42` / `0.32` | `150/-184` | `0.7353` (`[0.724, 0.747]`) | `+0.1170` | `-278` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| LAC Offense (`LAC`) | `TEAM` | LAC Team Total Touchdowns | `UNDER 1.5` | `1.20` / `1.05` | `Sim Fair` | `0.7217` (`[0.710, 0.733]`) | `+0.0000` | `-259` | `69/100` | `PASS_UNPRICED_MARKET` |
| NE Offense (`NE`) | `TEAM` | NE Team Total Touchdowns | `OVER 1.5` | `2.02` / `1.87` | `Sim Fair` | `0.6193` (`[0.608, 0.631]`) | `+0.0000` | `-163` | `60/100` | `PASS_UNPRICED_MARKET` |
| DeMario Douglas (`NE`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.39` / `0.31` | `Sim Fair` | `0.2436` (`[0.232, 0.255]`) | `+0.0000` | `+311` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Quentin Johnston (`LAC`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.18` / `0.16` | `Sim Fair` | `0.0516` (`[0.040, 0.063]`) | `+0.0000` | `+1838` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Corey Kiner (`NE`) | `RB` | Anytime TD Scorer | `YES 0.5` | `0.17` / `0.15` | `Sim Fair` | `0.0494` (`[0.038, 0.061]`) | `+0.0000` | `+1924` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Efton Chism III (`NE`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.16` / `0.14` | `Sim Fair` | `0.0318` (`[0.020, 0.043]`) | `+0.0000` | `+3045` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Omarion Hampton (`LAC`) | `RB` | First TD Scorer | `YES 0.5` | `0.42` / `0.14` | `Sim Fair` | `0.0307` (`[0.019, 0.042]`) | `+0.0000` | `+3157` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Mack Hollins (`NE`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.15` / `0.14` | `Sim Fair` | `0.0260` (`[0.014, 0.038]`) | `+0.0000` | `+3746` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Cameron Dicker (`LAC`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 1.5` | `1.67` / `2.00` | `-132/109` | `0.5136` (`[0.502, 0.525]`) | `+0.0568` | `-106` | `55/100` | `PASS_BANNED_FG_MADE_GOVERNANCE` |
| Andy Borregales (`NE`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 1.5` | `1.79` / `2.00` | `-134/111` | `0.4660` (`[0.454, 0.478]`) | `+0.0132` | `+115` | `48/100` | `PASS_BANNED_FG_MADE_GOVERNANCE` |
| Cameron Dicker (`LAC`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.12` / `1.07` | `Sim Fair` | `0.7596` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Andy Borregales (`NE`) | `K` | Total Kicking Points (incl. overtime) | `OVER 6.5` | `7.34` / `7.00` | `Sim Fair` | `0.6242` (`[0.613, 0.636]`) | `+0.0000` | `-166` | `61/100` | `PASS_UNPRICED_MARKET` |
| Andy Borregales (`NE`) | `K` | Total Extra Points Made (incl. overtime) | `OVER 1.5` | `1.88` / `1.80` | `Sim Fair` | `0.5666` (`[0.555, 0.578]`) | `+0.0000` | `-131` | `56/100` | `PASS_UNPRICED_MARKET` |
| Cameron Dicker (`LAC`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 6.5` | `6.19` / `6.00` | `Sim Fair` | `0.5455` (`[0.534, 0.557]`) | `+0.0000` | `-120` | `54/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Robert Spillane (`NE`) | `LB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.18` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| NE D/ST (`NE`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `9.65` / `9.30` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Robert Spillane (`NE`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.86` / `3.00` | `Sim Fair` | `0.7353` (`[0.724, 0.747]`) | `+0.0000` | `-278` | `70/100` | `PASS_UNPRICED_MARKET` |
| Elijah Molden (`LAC`) | `CB` | Total Assists (incl. overtime) | `OVER 1.5` | `2.28` / `2.00` | `Sim Fair` | `0.7034` (`[0.692, 0.715]`) | `+0.0000` | `-237` | `67/100` | `PASS_UNPRICED_MARKET` |
| Christian Elliss (`NE`) | `LB` | Total Tackles (incl. overtime) | `OVER 2.5` | `3.41` / `3.00` | `Sim Fair` | `0.7018` (`[0.690, 0.714]`) | `+0.0000` | `-235` | `67/100` | `PASS_UNPRICED_MARKET` |
| Christian Gonzalez (`NE`) | `CB` | Total Tackles (incl. overtime) | `OVER 2.5` | `3.33` / `3.00` | `Sim Fair` | `0.6818` (`[0.670, 0.694]`) | `+0.0000` | `-214` | `65/100` | `PASS_UNPRICED_MARKET` |
| Elijah Ponder (`NE`) | `LB` | Total Sacks (incl. overtime) | `OVER 0.25` | `0.62` / `0.41` | `Sim Fair` | `0.6574` (`[0.646, 0.669]`) | `+0.0000` | `-192` | `63/100` | `PASS_UNPRICED_MARKET` |
| Tony Jefferson (`LAC`) | `S` | Total Tackles (incl. overtime) | `UNDER 2.5` | `2.24` / `2.00` | `Sim Fair` | `0.6533` (`[0.642, 0.665]`) | `+0.0000` | `-188` | `63/100` | `PASS_UNPRICED_MARKET` |
| Christian Gonzalez (`NE`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `OVER 3.5` | `4.15` / `4.00` | `Sim Fair` | `0.6149` (`[0.603, 0.627]`) | `+0.0000` | `-160` | `60/100` | `PASS_UNPRICED_MARKET` |
| Elijah Molden (`LAC`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `OVER 4.5` | `5.22` / `5.00` | `Sim Fair` | `0.6148` (`[0.603, 0.626]`) | `+0.0000` | `-160` | `60/100` | `PASS_UNPRICED_MARKET` |
| Tony Jefferson (`LAC`) | `S` | Total Tackles Plus Assists (incl. overtime) | `OVER 3.5` | `4.12` / `4.00` | `Sim Fair` | `0.6091` (`[0.597, 0.621]`) | `+0.0000` | `-156` | `59/100` | `PASS_UNPRICED_MARKET` |
| Cam Hart (`LAC`) | `CB` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.48` / `1.00` | `Sim Fair` | `0.5967` (`[0.585, 0.608]`) | `+0.0000` | `-148` | `58/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_ne_lac_sgp_2leg` (2-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `LAC 1st Half Total Points UNDER 9.5` (`-144`) + `Corey Kiner Rushing Attempts UNDER 7.5` (`+123`) -> Joint Prob `0.5543` (`BCa 90 CI [0.5360, 0.5684]`, Indep `0.5528`, Lift `+0.0015`), Fair `-124`, Target Playable `-170`, Conviction `73/100`
- **`w12_ne_lac_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `LAC 1st Half Total Points UNDER 9.5` (`-144`) + `Corey Kiner Rushing Attempts UNDER 7.5` (`+123`) + `Kimani Vidal Receptions UNDER 1.5` (`+117`) -> Joint Prob `0.4698` (`BCa 90 CI [0.4385, 0.4969]`, Indep `0.4312`, Lift `+0.0386`), Fair `+113`, Target Playable `-120`, Conviction `72/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Omarion Hampton` (`LAC RB`, `$14100`, `23.76` pts) | **FLEX:** Rhamondre Stevenson (`RB`, `$8800`, `14.55` pts), Tommy DeVito (`QB`, `$8000`, `12.70` pts), DeMario Douglas (`WR`, `$7400`, `11.14` pts), Mack Hollins (`WR`, `$7200`, `10.81` pts), NE DST (`DST`, `$3800`, `9.65` pts) | **Total Salary:** `$49300` | **Projected:** `82.61` DK pts

### 3.8 `WAS @ ARI` (`2026_12_WAS_ARI`)

- **Kickoff & Lines:** `2026-11-29T21:25:00Z` | Posted Spread `ARI +6.5` (`-109/-110`) | Posted Total `42.5` (`-105/-114`) | Moneyline `WAS -313` / `ARI 254`
- **Official Referee Crew:** **Land Clark** (EB penalties/game `12.11`, EB offensive holding/game `2.37`, DPI/game `0.89`)
- **Verified Starting QBs:** `WAS` **Jayden Daniels** vs `ARI` **Josh Johnson** | Slate-Board Posterior Home `0.2216` | Conserved `10,000`-World Projection: `WAS 20.99` - `ARI 12.08` (Fair Spread `ARI +8.91`, Fair Total `33.08`)
- **360 Board Depth:** `178` evaluated rows (`55` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| WAS @ ARI Period (`ARI`) | `TEAM` | 1st Half Total | `UNDER 20.5` | `16.47` / `15.98` | `-114/-101` | `0.7119` (`[0.700, 0.724]`) | `+0.2265` | `-247` | `78/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| WAS @ ARI Period (`WAS`) | `TEAM` | WAS 1st Half Total Points | `UNDER 13.5` | `10.37` / `10.06` | `104/-119` | `0.7484` (`[0.737, 0.760]`) | `+0.2227` | `-297` | `78/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| WAS @ ARI Period (`ARI`) | `TEAM` | ARI 1st Half Total Points | `UNDER 7.5` | `6.10` / `5.92` | `-110/-104` | `0.6161` (`[0.604, 0.628]`) | `+0.1229` | `-160` | `68/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| WAS @ ARI Period (`WAS`) | `TEAM` | WAS 1st Quarter Spread (-0.5) | `OVER -0.5` | `1.73` / `1.68` | `102/-116` | `0.6002` (`[0.589, 0.612]`) | `+0.1205` | `-150` | `66/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| WAS @ ARI Period (`ARI`) | `TEAM` | 1st Quarter Total | `UNDER 7.5` | `6.39` / `6.20` | `107/-125` | `0.5863` (`[0.575, 0.598]`) | `+0.0514` | `-142` | `61/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| WAS @ ARI Period (`WAS`) | `TEAM` | WAS 1st Half Spread (-4.0) | `OVER -4.0` | `4.27` / `4.14` | `102/-115` | `0.5136` (`[0.502, 0.525]`) | `+0.0329` | `-106` | `53/100` | `PASS_SUB_3P5_PCT_EDGE` |
| WAS @ ARI Period (`ARI`) | `TEAM` | ARI 1st Half Spread (+4.0) | `OVER 4.0` | `-4.27` / `-4.14` | `-115/102` | `0.4826` (`[0.471, 0.494]`) | `-0.0367` | `+107` | `49/100` | `PASS_SUB_3P5_PCT_EDGE` |
| WAS @ ARI Period (`ARI`) | `TEAM` | ARI 1st Quarter Spread (+0.5) | `OVER 0.5` | `-1.73` / `-1.68` | `-116/102` | `0.4017` (`[0.390, 0.413]`) | `-0.1186` | `+149` | `42/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| Jayden Daniels (`WAS`) | `QB` | 1st Half Total Passing Yards | `UNDER 126.5` | `100.38` / `96.36` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chig Okonkwo (`WAS`) | `TE` | 1st Half Total Receiving Yards | `UNDER 18.5` | `9.24` / `8.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Josh Johnson (`ARI`) | `QB` | Passing TDs | `UNDER 0.5` | `0.51` / `0.00` | `-215/174` | `0.6858` (`[0.674, 0.698]`) | `+0.3374` | `-218` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jayden Daniels (`WAS`) | `QB` | Passing Yards | `UNDER 227.5` | `195.70` / `193.00` | `-124/102` | `0.7800` (`[0.768, 0.792]`) | `+0.3079` | `-355` | `78/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Josh Johnson (`ARI`) | `QB` | Rushing Yards | `UNDER 12.5` | `7.88` / `6.00` | `-119/-102` | `0.7800` (`[0.768, 0.792]`) | `+0.2983` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jayden Daniels (`WAS`) | `QB` | Passing TDs | `UNDER 1.5` | `1.13` / `1.00` | `-123/102` | `0.7534` (`[0.742, 0.765]`) | `+0.2804` | `-306` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jayden Daniels (`WAS`) | `QB` | Pass Completions | `UNDER 19.5` | `17.66` / `18.00` | `-121/100` | `0.7338` (`[0.722, 0.746]`) | `+0.2565` | `-276` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jayden Daniels (`WAS`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.39` / `0.00` | `182/-225` | `0.7800` (`[0.768, 0.792]`) | `+0.1187` | `-355` | `78/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Josh Johnson (`ARI`) | `QB` | Passing Yards | `UNDER 176.5` | `167.58` / `165.00` | `-120/-101` | `0.5916` (`[0.580, 0.603]`) | `+0.1121` | `-145` | `65/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Jayden Daniels (`WAS`) | `QB` | Rushing Yards | `OVER 31.5` | `34.64` / `33.00` | `-110/-110` | `0.5863` (`[0.575, 0.598]`) | `+0.0863` | `-142` | `63/100` | `PLAY` |
| Jayden Daniels (`WAS`) | `QB` | Total Passing Attempts (incl. overtime) | `OVER 28.5` | `29.53` / `29.00` | `-111/-109` | `0.5786` (`[0.567, 0.590]`) | `+0.0764` | `-137` | `62/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Josh Johnson (`ARI`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.68` / `0.00` | `-121/100` | `0.5536` (`[0.542, 0.565]`) | `+0.0763` | `-124` | `60/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Josh Johnson (`ARI`) | `QB` | Total Passing Attempts (incl. overtime) | `OVER 30.5` | `31.04` / `31.00` | `-111/-109` | `0.5303` (`[0.519, 0.542]`) | `+0.0281` | `-113` | `54/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Josh Johnson (`ARI`) | `QB` | Pass Completions | `UNDER 18.5` | `18.88` / `19.00` | `-121/100` | `0.4765` (`[0.465, 0.488]`) | `-0.0008` | `+110` | `48/100` | `PASS_SUB_3P5_PCT_EDGE` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Simi Fehoko (`ARI`) | `WR` | Receptions | `UNDER 1.5` | `0.43` / `0.00` | `-146/120` | `0.7800` (`[0.768, 0.792]`) | `+0.3463` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Chig Okonkwo (`WAS`) | `TE` | Receptions | `UNDER 3.5` | `1.77` / `2.00` | `-144/119` | `0.7800` (`[0.768, 0.792]`) | `+0.3438` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jacory Croskey-Merritt (`WAS`) | `RB` | Rushing Attempts | `OVER 14.5` | `19.50` / `19.00` | `115/-140` | `0.7800` (`[0.768, 0.792]`) | `+0.3364` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tyler Allgeier (`ARI`) | `RB` | Rushing Attempts | `OVER 9.5` | `18.03` / `18.00` | `113/-137` | `0.7800` (`[0.768, 0.792]`) | `+0.3318` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Harrison Wallace III (`ARI`) | `WR` | Receiving Yards | `UNDER 25.5` | `10.72` / `9.00` | `-129/107` | `0.7800` (`[0.768, 0.792]`) | `+0.3183` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Simi Fehoko (`ARI`) | `WR` | Receiving Yards | `UNDER 18.5` | `3.84` / `0.00` | `-116/-104` | `0.7800` (`[0.768, 0.792]`) | `+0.2930` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Zay Jones (`ARI`) | `WR` | Receiving Yards | `UNDER 11.5` | `2.60` / `0.00` | `-112/-108` | `0.7800` (`[0.768, 0.792]`) | `+0.2843` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Chig Okonkwo (`WAS`) | `TE` | Receiving Yards | `UNDER 38.5` | `18.02` / `16.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Austin Ekeler (`WAS`) | `RB` | Rushing Yards | `OVER 19.5` | `38.30` / `36.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tyler Allgeier (`ARI`) | `RB` | Rushing Yards | `OVER 27.5` | `73.78` / `71.00` | `-111/-109` | `0.7800` (`[0.768, 0.792]`) | `+0.2778` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jacory Croskey-Merritt (`WAS`) | `RB` | Rushing Yards | `OVER 54.5` | `84.08` / `82.00` | `-113/-107` | `0.7800` (`[0.768, 0.792]`) | `+0.2735` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Harrison Wallace III (`ARI`) | `WR` | Receptions | `UNDER 2.5` | `1.00` / `1.00` | `100/-121` | `0.7800` (`[0.768, 0.792]`) | `+0.2573` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Antonio Williams (`WAS`) | `WR` | Receiving Yards | `OVER 43.5` | `57.57` / `54.00` | `-122/101` | `0.7800` (`[0.768, 0.792]`) | `+0.2552` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Trey McBride (`ARI`) | `TE` | Receiving Yards | `UNDER 60.5` | `53.07` / `50.00` | `-126/104` | `0.6896` (`[0.678, 0.701]`) | `+0.2217` | `-222` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Trey McBride (`ARI`) | `TE` | Anytime TD Scorer | `UNDER 0.5` | `0.16` / `0.14` | `172/-212` | `0.7800` (`[0.768, 0.792]`) | `+0.1311` | `-355` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Tyler Allgeier (`ARI`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.19` / `0.17` | `201/-252` | `0.7800` (`[0.768, 0.792]`) | `+0.0970` | `-355` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Jacory Croskey-Merritt (`WAS`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.52` / `0.38` | `129/-157` | `0.6641` (`[0.652, 0.676]`) | `+0.0809` | `-198` | `69/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Jayden Daniels (`WAS`) | `QB` | Anytime TD Scorer | `UNDER 0.5` | `0.19` / `0.17` | `265/-342` | `0.7800` (`[0.768, 0.792]`) | `+0.0415` | `-355` | `76/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| ARI Offense (`ARI`) | `TEAM` | ARI Team Total Touchdowns | `UNDER 1.5` | `0.86` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| WAS Offense (`WAS`) | `TEAM` | WAS Team Total Touchdowns | `UNDER 2.5` | `1.98` / `1.83` | `Sim Fair` | `0.7411` (`[0.729, 0.753]`) | `+0.0000` | `-286` | `70/100` | `PASS_UNPRICED_MARKET` |
| Antonio Williams (`WAS`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.27` / `0.22` | `Sim Fair` | `0.1354` (`[0.124, 0.147]`) | `+0.0000` | `+639` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Treylon Burks (`WAS`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.26` / `0.22` | `Sim Fair` | `0.1282` (`[0.117, 0.140]`) | `+0.0000` | `+680` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Jacory Croskey-Merritt (`WAS`) | `RB` | First TD Scorer | `YES 0.5` | `0.52` / `0.19` | `Sim Fair` | `0.0944` (`[0.083, 0.106]`) | `+0.0000` | `+959` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Jacory Croskey-Merritt (`WAS`) | `RB` | 2+ Touchdowns Scored | `YES 1.5` | `0.52` / `0.09` | `Sim Fair` | `0.0200` (`[0.010, 0.032]`) | `+0.0000` | `+4900` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Drew Stevens (`WAS`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.84` / `1.77` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chad Ryland (`ARI`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.12` / `1.07` | `Sim Fair` | `0.7596` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Drew Stevens (`WAS`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `2.25` / `2.00` | `Sim Fair` | `0.6943` (`[0.683, 0.706]`) | `+0.0000` | `-227` | `67/100` | `PASS_UNPRICED_MARKET` |
| Chad Ryland (`ARI`) | `K` | Total Kicking Points (incl. overtime) | `OVER 5.5` | `6.65` / `6.00` | `Sim Fair` | `0.6631` (`[0.651, 0.675]`) | `+0.0000` | `-197` | `64/100` | `PASS_UNPRICED_MARKET` |
| Drew Stevens (`WAS`) | `K` | Total Kicking Points (incl. overtime) | `OVER 7.5` | `8.66` / `8.00` | `Sim Fair` | `0.6615` (`[0.650, 0.673]`) | `+0.0000` | `-195` | `64/100` | `PASS_UNPRICED_MARKET` |
| Chad Ryland (`ARI`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.95` / `2.00` | `Sim Fair` | `0.5937` (`[0.582, 0.605]`) | `+0.0000` | `-146` | `58/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Mack Wilson Sr. (`ARI`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `1.52` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Mack Wilson Sr. (`ARI`) | `LB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.11` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Mack Wilson Sr. (`ARI`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 7.5` | `3.63` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| WAS D/ST (`WAS`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `10.58` / `10.23` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Nick Cross (`WAS`) | `S` | Total Assists (incl. overtime) | `UNDER 2.5` | `2.12` / `2.00` | `Sim Fair` | `0.6938` (`[0.682, 0.706]`) | `+0.0000` | `-227` | `66/100` | `PASS_UNPRICED_MARKET` |
| Budda Baker (`ARI`) | `S` | Total Tackles (incl. overtime) | `UNDER 3.5` | `3.11` / `3.00` | `Sim Fair` | `0.6652` (`[0.653, 0.677]`) | `+0.0000` | `-199` | `64/100` | `PASS_UNPRICED_MARKET` |
| Nick Cross (`WAS`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 5.5` | `4.96` / `5.00` | `Sim Fair` | `0.6641` (`[0.652, 0.676]`) | `+0.0000` | `-198` | `64/100` | `PASS_UNPRICED_MARKET` |
| Budda Baker (`ARI`) | `S` | Total Assists (incl. overtime) | `OVER 2.5` | `3.23` / `3.00` | `Sim Fair` | `0.6557` (`[0.644, 0.667]`) | `+0.0000` | `-190` | `63/100` | `PASS_UNPRICED_MARKET` |
| Frankie Luvu (`WAS`) | `LB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `3.25` / `3.00` | `Sim Fair` | `0.6264` (`[0.615, 0.638]`) | `+0.0000` | `-168` | `61/100` | `PASS_UNPRICED_MARKET` |
| Sonny Styles (`WAS`) | `LB` | Total Assists (incl. overtime) | `OVER 3.5` | `4.07` / `4.00` | `Sim Fair` | `0.5946` (`[0.583, 0.606]`) | `+0.0000` | `-147` | `58/100` | `PASS_UNPRICED_MARKET` |
| Odafe Oweh (`WAS`) | `LB` | Total Sacks (incl. overtime) | `OVER 0.25` | `0.44` / `0.28` | `Sim Fair` | `0.5794` (`[0.568, 0.591]`) | `+0.0000` | `-138` | `57/100` | `PASS_UNPRICED_MARKET` |
| Budda Baker (`ARI`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 6.5` | `6.34` / `6.00` | `Sim Fair` | `0.5735` (`[0.562, 0.585]`) | `+0.0000` | `-134` | `56/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_was_ari_sgp_2leg` (2-Leg, `student_t_nu4_plus_clayton_gumbel_compatible`):** `1st Half Total UNDER 20.5` (`-101`) + `Simi Fehoko Receptions UNDER 1.5` (`+120`) -> Joint Prob `0.6146` (`BCa 90 CI [0.5964, 0.6286]`, Indep `0.5553`, Lift `+0.0593`), Fair `-159`, Target Playable `-232`, Conviction `74/100`
- **`w12_was_ari_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `1st Half Total UNDER 20.5` (`-101`) + `Simi Fehoko Receptions UNDER 1.5` (`+120`) + `Chig Okonkwo Receptions UNDER 3.5` (`+119`) -> Joint Prob `0.4828` (`BCa 90 CI [0.4515, 0.5099]`, Indep `0.4331`, Lift `+0.0497`), Fair `+107`, Target Playable `-128`, Conviction `72/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Jayden Daniels` (`WAS QB`, `$14700`, `24.84` pts) | **FLEX:** Trey McBride (`TE`, `$8000`, `12.58` pts), Jacory Croskey-Merritt (`RB`, `$8000`, `12.57` pts), Antonio Williams (`WR`, `$7800`, `12.03` pts), WAS DST (`DST`, `$3800`, `10.58` pts), Tyler Allgeier (`RB`, `$7000`, `10.29` pts) | **Total Salary:** `$49300` | **Projected:** `82.89` DK pts

### 3.9 `SEA @ SF` (`2026_12_SEA_SF`)

- **Kickoff & Lines:** `2026-11-29T21:25:00Z` | Posted Spread `SF +1.5` (`-108/-111`) | Posted Total `40.5` (`-108/-111`) | Moneyline `SEA -120` / `SF 102`
- **Official Referee Crew:** **Carl Cheffers** (EB penalties/game `12.61`, EB offensive holding/game `2.51`, DPI/game `1.08`)
- **Verified Starting QBs:** `SEA` **Sam Darnold** vs `SF` **Mac Jones** | Slate-Board Posterior Home `0.6607` | Conserved `10,000`-World Projection: `SEA 11.95` - `SF 16.78` (Fair Spread `SF -4.83`, Fair Total `28.73`)
- **360 Board Depth:** `213` evaluated rows (`53` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| SEA @ SF Period (`SF`) | `TEAM` | 1st Quarter Total | `UNDER 9.5` | `5.27` / `5.11` | `124/-146` | `0.7800` (`[0.768, 0.792]`) | `+0.2093` | `-355` | `78/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| SEA @ SF Period (`SEA`) | `TEAM` | SEA 1st Half Total Points | `UNDER 10.5` | `5.71` / `5.54` | `131/-151` | `0.7800` (`[0.768, 0.792]`) | `+0.1985` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| SEA @ SF Period (`SF`) | `TEAM` | 1st Half Total | `UNDER 23.5` | `13.80` / `13.39` | `154/-180` | `0.7800` (`[0.768, 0.792]`) | `+0.1598` | `-355` | `78/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| SEA @ SF Period (`SF`) | `TEAM` | SF 1st Quarter Spread (-0.5) | `OVER -0.5` | `0.95` / `0.92` | `149/-174` | `0.5353` (`[0.524, 0.547]`) | `+0.1479` | `-115` | `63/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| SEA @ SF Period (`SF`) | `TEAM` | SF 1st Half Spread (+0.5) | `OVER 0.5` | `2.37` / `2.30` | `-125/111` | `0.6637` (`[0.652, 0.675]`) | `+0.1241` | `-197` | `72/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| SEA @ SF Period (`SF`) | `TEAM` | SF 1st Half Total Points | `UNDER 13.5` | `8.08` / `7.84` | `184/-218` | `0.7800` (`[0.768, 0.792]`) | `+0.1193` | `-355` | `78/100` | `PASS_HEAVY_JUICE_CAP` |
| SEA @ SF Period (`SEA`) | `TEAM` | SEA 1st Half Spread (-0.5) | `OVER -0.5` | `-2.37` / `-2.30` | `111/-125` | `0.3397` (`[0.328, 0.351]`) | `-0.1207` | `+194` | `42/100` | `PASS_SUB_3P5_PCT_EDGE` |
| SEA @ SF Period (`SEA`) | `TEAM` | SEA 1st Quarter Spread (+0.5) | `OVER 0.5` | `-0.95` / `-0.92` | `-174/149` | `0.4623` (`[0.451, 0.474]`) | `-0.1503` | `+116` | `47/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| Sam Darnold (`SEA`) | `QB` | 1st Half Total Passing Yards | `UNDER 113.5` | `83.24` / `79.91` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Christian McCaffrey (`SF`) | `RB` | 1st Half Total Rushing Yards | `OVER 26.5` | `39.22` / `36.48` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Sam Darnold (`SEA`) | `QB` | Passing Yards | `UNDER 224.5` | `176.24` / `174.00` | `-102/-118` | `0.7800` (`[0.768, 0.792]`) | `+0.2626` | `-355` | `78/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Sam Darnold (`SEA`) | `QB` | Rushing Yards | `OVER 5.5` | `9.76` / `7.00` | `107/-129` | `0.7237` (`[0.712, 0.735]`) | `+0.2620` | `-262` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Mac Jones (`SF`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.52` / `0.00` | `-141/117` | `0.6778` (`[0.666, 0.690]`) | `+0.2372` | `-210` | `78/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Sam Darnold (`SEA`) | `QB` | Passing TDs | `UNDER 1.5` | `0.65` / `1.00` | `143/-175` | `0.7800` (`[0.768, 0.792]`) | `+0.1727` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Sam Darnold (`SEA`) | `QB` | Pass Completions | `UNDER 19.5` | `18.24` / `18.00` | `-108/-112` | `0.6696` (`[0.658, 0.681]`) | `+0.1653` | `-203` | `75/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Sam Darnold (`SEA`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 31.5` | `30.17` / `30.00` | `-119/-102` | `0.6403` (`[0.629, 0.652]`) | `+0.1586` | `-178` | `72/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Mac Jones (`SF`) | `QB` | Passing Yards | `UNDER 207.5` | `192.66` / `190.00` | `-109/-111` | `0.6397` (`[0.628, 0.651]`) | `+0.1375` | `-178` | `71/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Mac Jones (`SF`) | `QB` | Passing TDs | `UNDER 1.5` | `1.07` / `1.00` | `194/-243` | `0.7793` (`[0.768, 0.791]`) | `+0.1037` | `-353` | `78/100` | `PASS_HEAVY_JUICE_CAP` |
| Mac Jones (`SF`) | `QB` | Rushing Yards | `UNDER 6.5` | `5.63` / `5.00` | `100/-122` | `0.5889` (`[0.577, 0.601]`) | `+0.0653` | `-143` | `62/100` | `PASS_BANNED_QB_MICRO_RUSH_UNDER` |
| Sam Darnold (`SEA`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.73` / `1.00` | `-133/110` | `0.5178` (`[0.506, 0.529]`) | `+0.0630` | `-107` | `56/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Sam Darnold (`SEA`) | `QB` | Longest Passing Completion (incl. overtime) | `UNDER 34.5` | `29.05` / `27.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Mac Jones (`SF`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 32.5` | `28.07` / `28.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Christian McCaffrey (`SF`) | `RB` | Receptions | `UNDER 3.5` | `2.05` / `2.00` | `-160/131` | `0.7800` (`[0.768, 0.792]`) | `+0.3670` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Christian McCaffrey (`SF`) | `RB` | Rushing Attempts | `OVER 14.5` | `21.12` / `21.00` | `107/-130` | `0.7800` (`[0.768, 0.792]`) | `+0.3192` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Christian McCaffrey (`SF`) | `RB` | Rushing Yards | `OVER 52.5` | `87.16` / `85.00` | `100/-133` | `0.7800` (`[0.768, 0.792]`) | `+0.3131` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Zach Charbonnet (`SEA`) | `RB` | Rushing Attempts | `OVER 14.5` | `19.91` / `20.00` | `104/-126` | `0.7800` (`[0.768, 0.792]`) | `+0.3121` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Deebo Samuel Sr. (`SF`) | `WR` | Receptions | `UNDER 2.5` | `1.79` / `2.00` | `-121/100` | `0.7800` (`[0.768, 0.792]`) | `+0.3027` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Christian McCaffrey (`SF`) | `RB` | Receiving Yards | `UNDER 28.5` | `19.88` / `18.00` | `-114/-106` | `0.7800` (`[0.768, 0.792]`) | `+0.2887` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Zach Charbonnet (`SEA`) | `RB` | Rushing Yards | `OVER 51.5` | `77.57` / `75.00` | `-111/-109` | `0.7800` (`[0.768, 0.792]`) | `+0.2778` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Mike Evans (`SF`) | `WR` | Receiving Yards | `UNDER 50.5` | `36.22` / `33.00` | `-105/-116` | `0.7800` (`[0.768, 0.792]`) | `+0.2682` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Kaelon Black (`SF`) | `RB` | Rushing Yards | `OVER 22.5` | `29.33` / `27.00` | `-121/100` | `0.7693` (`[0.758, 0.781]`) | `+0.2466` | `-333` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| AJ Barner (`SEA`) | `TE` | Receiving Yards | `UNDER 20.5` | `13.51` / `12.00` | `109/-132` | `0.7800` (`[0.768, 0.792]`) | `+0.2368` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jadarian Price (`SEA`) | `RB` | Receptions | `UNDER 1.5` | `1.24` / `1.00` | `-124/102` | `0.7038` (`[0.692, 0.716]`) | `+0.2317` | `-238` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jaxon Smith-Njigba (`SEA`) | `WR` | Receptions | `OVER 7.5` | `8.38` / `8.00` | `115/-140` | `0.6231` (`[0.611, 0.635]`) | `+0.1795` | `-165` | `72/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| George Kittle (`SF`) | `TE` | Receptions | `UNDER 4.5` | `3.85` / `4.00` | `110/-133` | `0.7087` (`[0.697, 0.720]`) | `+0.1635` | `-243` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Mike Evans (`SF`) | `WR` | Receptions | `UNDER 4.5` | `2.37` / `2.00` | `154/-189` | `0.7800` (`[0.768, 0.792]`) | `+0.1558` | `-355` | `78/100` | `PASS_HEAVY_JUICE_CAP` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Zach Charbonnet (`SEA`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.07` / `0.06` | `130/-158` | `0.7800` (`[0.768, 0.792]`) | `+0.1952` | `-355` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Jaxon Smith-Njigba (`SEA`) | `WR` | Anytime TD Scorer | `UNDER 0.5` | `0.44` / `0.33` | `121/-147` | `0.7203` (`[0.709, 0.732]`) | `+0.1522` | `-258` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Christian McCaffrey (`SF`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.64` / `0.43` | `-142/117` | `0.5908` (`[0.579, 0.603]`) | `+0.1509` | `-144` | `68/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| George Kittle (`SF`) | `TE` | Anytime TD Scorer | `UNDER 0.5` | `0.34` / `0.27` | `252/-323` | `0.7800` (`[0.768, 0.792]`) | `+0.0512` | `-355` | `77/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Mike Evans (`SF`) | `WR` | Anytime TD Scorer | `UNDER 0.5` | `0.15` / `0.14` | `256/-329` | `0.7800` (`[0.768, 0.792]`) | `+0.0481` | `-355` | `77/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| SEA Offense (`SEA`) | `TEAM` | SEA Team Total Touchdowns | `UNDER 2.5` | `1.04` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| SF Offense (`SF`) | `TEAM` | SF Team Total Touchdowns | `UNDER 2.5` | `1.75` / `1.60` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Christian McCaffrey (`SF`) | `RB` | First TD Scorer | `YES 0.5` | `0.64` / `0.22` | `Sim Fair` | `0.1355` (`[0.124, 0.147]`) | `+0.0000` | `+638` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Deebo Samuel Sr. (`SF`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.22` / `0.19` | `Sim Fair` | `0.0964` (`[0.085, 0.108]`) | `+0.0000` | `+937` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Jaxon Smith-Njigba (`SEA`) | `WR` | First TD Scorer | `YES 0.5` | `0.44` / `0.17` | `Sim Fair` | `0.0674` (`[0.056, 0.079]`) | `+0.0000` | `+1384` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Eddy Pineiro (`SF`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 1.5` | `1.37` / `1.00` | `-137/113` | `0.6462` (`[0.634, 0.658]`) | `+0.1980` | `-183` | `75/100` | `PASS_BANNED_FG_MADE_GOVERNANCE` |
| Jason Myers (`SEA`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 1.5` | `1.43` / `1.00` | `-140/116` | `0.6193` (`[0.608, 0.631]`) | `+0.1768` | `-163` | `72/100` | `PASS_BANNED_FG_MADE_GOVERNANCE` |
| Jason Myers (`SEA`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 7.5` | `5.28` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Eddy Pineiro (`SF`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 7.5` | `5.79` / `6.00` | `Sim Fair` | `0.7645` (`[0.753, 0.776]`) | `+0.0000` | `-325` | `72/100` | `PASS_UNPRICED_MARKET` |
| Jason Myers (`SEA`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.12` / `1.07` | `Sim Fair` | `0.7596` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Eddy Pineiro (`SF`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.63` / `1.56` | `Sim Fair` | `0.5317` (`[0.520, 0.543]`) | `+0.0000` | `-114` | `53/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Ernest Jones IV (`SEA`) | `LB` | Total Assists (incl. overtime) | `UNDER 4.5` | `1.50` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ernest Jones IV (`SEA`) | `LB` | Total Tackles (incl. overtime) | `UNDER 4.5` | `2.05` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ji'Ayir Brown (`SF`) | `S` | Total Tackles (incl. overtime) | `OVER 1.5` | `2.56` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ernest Jones IV (`SEA`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 9.5` | `3.56` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| SF D/ST (`SF`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `10.88` / `10.53` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Deommodore Lenoir (`SF`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 4.5` | `3.55` / `3.00` | `Sim Fair` | `0.7796` (`[0.768, 0.791]`) | `+0.0000` | `-354` | `74/100` | `PASS_UNPRICED_MARKET` |
| Byron Murphy II (`SEA`) | `DT` | Total Assists (incl. overtime) | `UNDER 2.5` | `1.91` / `2.00` | `Sim Fair` | `0.7648` (`[0.753, 0.776]`) | `+0.0000` | `-325` | `73/100` | `PASS_UNPRICED_MARKET` |
| Nick Emmanwori (`SEA`) | `S` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.80` / `3.00` | `Sim Fair` | `0.7521` (`[0.740, 0.764]`) | `+0.0000` | `-303` | `71/100` | `PASS_UNPRICED_MARKET` |
| Renardo Green (`SF`) | `CB` | Total Assists (incl. overtime) | `OVER 0.5` | `1.24` / `1.00` | `Sim Fair` | `0.7513` (`[0.740, 0.763]`) | `+0.0000` | `-302` | `71/100` | `PASS_UNPRICED_MARKET` |
| Drake Thomas (`SEA`) | `LB` | Total Tackles (incl. overtime) | `UNDER 3.5` | `2.86` / `3.00` | `Sim Fair` | `0.7353` (`[0.724, 0.747]`) | `+0.0000` | `-278` | `70/100` | `PASS_UNPRICED_MARKET` |
| Devon Witherspoon (`SEA`) | `CB` | Total Assists (incl. overtime) | `UNDER 2.5` | `2.05` / `2.00` | `Sim Fair` | `0.7175` (`[0.706, 0.729]`) | `+0.0000` | `-254` | `68/100` | `PASS_UNPRICED_MARKET` |
| Malik Mustapha (`SF`) | `S` | Total Tackles (incl. overtime) | `UNDER 2.5` | `2.08` / `2.00` | `Sim Fair` | `0.7073` (`[0.696, 0.719]`) | `+0.0000` | `-242` | `68/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_sea_sf_sgp_2leg` (2-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `SEA 1st Half Total Points UNDER 10.5` (`-151`) + `Christian McCaffrey Receptions UNDER 3.5` (`+131`) -> Joint Prob `0.6043` (`BCa 90 CI [0.5860, 0.6183]`, Indep `0.6084`, Lift `-0.0041`), Fair `-153`, Target Playable `-219`, Conviction `74/100`
- **`w12_sea_sf_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `SEA 1st Half Total Points UNDER 10.5` (`-151`) + `Christian McCaffrey Receptions UNDER 3.5` (`+131`) + `Zach Charbonnet Rushing Attempts OVER 14.5` (`+104`) -> Joint Prob `0.5136` (`BCa 90 CI [0.4823, 0.5407]`, Indep `0.4746`, Lift `+0.0390`), Fair `-106`, Target Playable `-148`, Conviction `72/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Jaxon Smith-Njigba` (`SEA WR`, `$16800`, `31.61` pts) | **FLEX:** Christian McCaffrey (`RB`, `$9800`, `16.53` pts), Mac Jones (`QB`, `$7800`, `12.27` pts), SF DST (`DST`, `$4000`, `10.88` pts), Zach Charbonnet (`RB`, `$7000`, `10.43` pts), SEA DST (`DST`, `$3800`, `7.94` pts) | **Total Salary:** `$49200` | **Projected:** `89.66` DK pts

### 3.10 `LV @ CLE` (`2026_12_LV_CLE`)

- **Kickoff & Lines:** `2026-11-30T01:20:00Z` | Posted Spread `CLE -6.0` (`-110/-109`) | Posted Total `37.5` (`-113/-106`) | Moneyline `LV 210` / `CLE -254`
- **Official Referee Crew:** **Craig Wrolstad** (EB penalties/game `12.33`, EB offensive holding/game `2.51`, DPI/game `1.14`)
- **Verified Starting QBs:** `LV` **Fernando Mendoza** vs `CLE` **Deshaun Watson** | Slate-Board Posterior Home `0.8142` | Conserved `10,000`-World Projection: `LV 11.13` - `CLE 21.38` (Fair Spread `CLE -10.24`, Fair Total `32.51`)
- **360 Board Depth:** `198` evaluated rows (`54` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| LV @ CLE Period (`LV`) | `TEAM` | LV 1st Half Total Points | `UNDER 8.5` | `5.49` / `5.33` | `124/-143` | `0.7397` (`[0.728, 0.751]`) | `+0.1711` | `-284` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| LV @ CLE Period (`CLE`) | `TEAM` | CLE 1st Quarter Spread (-0.5) | `OVER -0.5` | `1.98` / `1.92` | `109/-125` | `0.6209` (`[0.609, 0.633]`) | `+0.1582` | `-164` | `71/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| LV @ CLE Period (`CLE`) | `TEAM` | 1st Half Total | `UNDER 20.5` | `15.93` / `15.45` | `139/-161` | `0.7379` (`[0.726, 0.750]`) | `+0.1421` | `-282` | `78/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| LV @ CLE Period (`CLE`) | `TEAM` | CLE 1st Half Spread (-3.0) | `OVER -3.0` | `4.95` / `4.80` | `-117/104` | `0.6124` (`[0.601, 0.624]`) | `+0.0886` | `-158` | `65/100` | `PLAY` |
| LV @ CLE Period (`CLE`) | `TEAM` | CLE 1st Half Total Points | `OVER 10.5` | `10.44` / `10.13` | `108/-124` | `0.4928` (`[0.481, 0.504]`) | `+0.0280` | `+103` | `51/100` | `PASS_SUB_3P5_PCT_EDGE` |
| LV @ CLE Period (`CLE`) | `TEAM` | 1st Quarter Total | `UNDER 7.5` | `6.18` / `5.99` | `129/-152` | `0.6030` (`[0.591, 0.615]`) | `+0.0229` | `-152` | `60/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| LV @ CLE Period (`LV`) | `TEAM` | LV 1st Half Spread (+3.0) | `OVER 3.0` | `-4.95` / `-4.80` | `104/-117` | `0.3903` (`[0.379, 0.402]`) | `-0.0859` | `+156` | `42/100` | `PASS_SUB_3P5_PCT_EDGE` |
| LV @ CLE Period (`LV`) | `TEAM` | LV 1st Quarter Spread (+0.5) | `OVER 0.5` | `-1.98` / `-1.92` | `-125/109` | `0.3824` (`[0.371, 0.394]`) | `-0.1549` | `+162` | `42/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| Quinshon Judkins (`CLE`) | `RB` | 1st Half Total Rushing Yards | `OVER 29.5` | `42.87` / `39.87` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| LV @ CLE 2H Simulated (`CLE`) | `TEAM` | CLE 2nd Half Fair Spread | `OVER (Sim)` | `-5.29` / `-5.08` | `Sim Fair` | `0.7781` (`[0.766, 0.790]`) | `+0.0000` | `-351` | `74/100` | `PASS_NO_TWO_SIDED_BOOK_PRICE` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Fernando Mendoza (`LV`) | `QB` | Passing TDs | `UNDER 0.5` | `0.57` / `0.00` | `-182/149` | `0.6382` (`[0.626, 0.650]`) | `+0.2546` | `-176` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Deshaun Watson (`CLE`) | `QB` | Rushing Attempts | `UNDER 6.5` | `5.32` / `5.00` | `104/-126` | `0.7769` (`[0.765, 0.789]`) | `+0.2448` | `-348` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Deshaun Watson (`CLE`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.39` / `0.00` | `113/-137` | `0.7800` (`[0.768, 0.792]`) | `+0.2282` | `-355` | `78/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Deshaun Watson (`CLE`) | `QB` | Pass Completions | `OVER 18.5` | `20.16` / `20.00` | `109/-132` | `0.6671` (`[0.655, 0.679]`) | `+0.2103` | `-200` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Deshaun Watson (`CLE`) | `QB` | Total Passing Attempts (incl. overtime) | `OVER 29.5` | `32.72` / `33.00` | `-144/119` | `0.7618` (`[0.750, 0.773]`) | `+0.1980` | `-320` | `78/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Fernando Mendoza (`LV`) | `QB` | Passing Yards | `UNDER 189.5` | `167.36` / `165.50` | `103/-125` | `0.7090` (`[0.697, 0.721]`) | `+0.1790` | `-244` | `78/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Fernando Mendoza (`LV`) | `QB` | Rushing Yards | `UNDER 16.5` | `13.62` / `12.00` | `-111/-109` | `0.6575` (`[0.646, 0.669]`) | `+0.1597` | `-192` | `74/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Deshaun Watson (`CLE`) | `QB` | Passing Yards | `OVER 206.5` | `223.39` / `221.00` | `-108/-112` | `0.6515` (`[0.640, 0.663]`) | `+0.1558` | `-187` | `73/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Deshaun Watson (`CLE`) | `QB` | Passing TDs | `UNDER 1.5` | `1.20` / `1.00` | `131/-159` | `0.7217` (`[0.710, 0.733]`) | `+0.1352` | `-259` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Fernando Mendoza (`LV`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.68` / `0.00` | `-136/112` | `0.5536` (`[0.542, 0.565]`) | `+0.1035` | `-124` | `61/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Fernando Mendoza (`LV`) | `QB` | Pass Completions | `UNDER 16.5` | `16.06` / `16.00` | `103/-125` | `0.5801` (`[0.568, 0.592]`) | `+0.0501` | `-138` | `60/100` | `PLAY` |
| Deshaun Watson (`CLE`) | `QB` | Rushing Yards | `OVER 25.5` | `26.96` / `25.00` | `-113/-107` | `0.5530` (`[0.541, 0.565]`) | `+0.0465` | `-124` | `58/100` | `PASS_ROLE_LOG_FIREWALL_HOLD` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Ashton Jeanty (`LV`) | `RB` | Receptions | `UNDER 3.5` | `2.42` / `2.00` | `-116/-104` | `0.7800` (`[0.768, 0.792]`) | `+0.2930` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Brock Bowers (`LV`) | `TE` | Receptions | `UNDER 4.5` | `3.31` / `3.00` | `-110/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Harold Fannin Jr. (`CLE`) | `TE` | Receptions | `UNDER 4.5` | `3.65` / `3.00` | `-121/100` | `0.7573` (`[0.746, 0.769]`) | `+0.2800` | `-312` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Quinshon Judkins (`CLE`) | `RB` | Rushing Yards | `OVER 60.5` | `95.26` / `93.00` | `-113/-107` | `0.7800` (`[0.768, 0.792]`) | `+0.2735` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Ashton Jeanty (`LV`) | `RB` | Rushing Yards | `OVER 42.5` | `67.14` / `64.00` | `-113/-107` | `0.7800` (`[0.768, 0.792]`) | `+0.2735` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Quinshon Judkins (`CLE`) | `RB` | Receiving Yards | `OVER 7.5` | `12.01` / `11.00` | `-110/-110` | `0.7722` (`[0.760, 0.784]`) | `+0.2722` | `-339` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Ashton Jeanty (`LV`) | `RB` | Receiving Yards | `UNDER 33.5` | `22.43` / `20.00` | `-106/-114` | `0.7800` (`[0.768, 0.792]`) | `+0.2713` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Mike Washington Jr. (`LV`) | `RB` | Rushing Attempts | `UNDER 9.5` | `6.87` / `6.00` | `-106/-114` | `0.7800` (`[0.768, 0.792]`) | `+0.2713` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Jerry Jeudy (`CLE`) | `WR` | Receptions | `UNDER 2.5` | `1.81` / `2.00` | `-105/-115` | `0.7800` (`[0.768, 0.792]`) | `+0.2692` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Brock Bowers (`LV`) | `TE` | Receiving Yards | `UNDER 51.5` | `39.27` / `36.00` | `-105/-115` | `0.7800` (`[0.768, 0.792]`) | `+0.2692` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Dylan Sampson (`CLE`) | `RB` | Rushing Yards | `OVER 18.5` | `25.71` / `24.00` | `-119/-102` | `0.7800` (`[0.768, 0.792]`) | `+0.2617` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Ashton Jeanty (`LV`) | `RB` | Rushing Attempts | `OVER 11.5` | `17.26` / `17.00` | `-127/105` | `0.7800` (`[0.768, 0.792]`) | `+0.2458` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Mike Washington Jr. (`LV`) | `RB` | Rushing Yards | `UNDER 31.5` | `25.60` / `23.00` | `104/-126` | `0.7515` (`[0.740, 0.763]`) | `+0.2194` | `-302` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Quinshon Judkins (`CLE`) | `RB` | Rushing Attempts | `OVER 15.5` | `19.86` / `20.00` | `-143/118` | `0.7800` (`[0.768, 0.792]`) | `+0.2180` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Quinshon Judkins (`CLE`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.39` / `0.30` | `115/-139` | `0.7639` (`[0.752, 0.776]`) | `+0.2083` | `-324` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Harold Fannin Jr. (`CLE`) | `TE` | Anytime TD Scorer | `UNDER 0.5` | `0.34` / `0.27` | `169/-209` | `0.7800` (`[0.768, 0.792]`) | `+0.1347` | `-355` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Ashton Jeanty (`LV`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.16` / `0.14` | `171/-211` | `0.7800` (`[0.768, 0.792]`) | `+0.1323` | `-355` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Brock Bowers (`LV`) | `TE` | Anytime TD Scorer | `UNDER 0.5` | `0.14` / `0.13` | `278/-361` | `0.7800` (`[0.768, 0.792]`) | `+0.0325` | `-355` | `76/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| LV Offense (`LV`) | `TEAM` | LV Team Total Touchdowns | `UNDER 2.5` | `0.88` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| CLE Offense (`CLE`) | `TEAM` | CLE Team Total Touchdowns | `OVER 1.5` | `2.07` / `1.92` | `Sim Fair` | `0.6368` (`[0.625, 0.648]`) | `+0.0000` | `-175` | `62/100` | `PASS_UNPRICED_MARKET` |
| Denzel Boston (`CLE`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.31` / `0.26` | `Sim Fair` | `0.1780` (`[0.166, 0.190]`) | `+0.0000` | `+462` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| KC Concepcion (`CLE`) | `WR` | Anytime TD Scorer | `YES 0.5` | `0.20` / `0.17` | `Sim Fair` | `0.0757` (`[0.064, 0.087]`) | `+0.0000` | `+1221` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Quinshon Judkins (`CLE`) | `RB` | First TD Scorer | `YES 0.5` | `0.39` / `0.15` | `Sim Fair` | `0.0441` (`[0.032, 0.056]`) | `+0.0000` | `+2168` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Harold Fannin Jr. (`CLE`) | `TE` | First TD Scorer | `YES 0.5` | `0.34` / `0.14` | `Sim Fair` | `0.0263` (`[0.015, 0.038]`) | `+0.0000` | `+3702` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Andre Szmyt (`CLE`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `2.16` / `2.00` | `-147/121` | `0.6662` (`[0.654, 0.678]`) | `+0.0981` | `-200` | `71/100` | `PASS_BANNED_FG_MADE_GOVERNANCE` |
| Matt Gay (`LV`) | `K` | Total Field Goals Made (incl. overtime) | `UNDER 1.5` | `1.57` / `1.00` | `-105/-116` | `0.5567` (`[0.545, 0.568]`) | `+0.0449` | `-126` | `58/100` | `PASS_BANNED_FG_MADE_GOVERNANCE` |
| Andre Szmyt (`CLE`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.93` / `1.85` | `Sim Fair` | `0.7597` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Matt Gay (`LV`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 1.5` | `1.12` / `1.07` | `Sim Fair` | `0.7596` (`[0.748, 0.771]`) | `+0.0000` | `-316` | `72/100` | `PASS_UNPRICED_MARKET` |
| Matt Gay (`LV`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 6.5` | `5.53` / `5.00` | `Sim Fair` | `0.6505` (`[0.639, 0.662]`) | `+0.0000` | `-186` | `63/100` | `PASS_UNPRICED_MARKET` |
| Andre Szmyt (`CLE`) | `K` | Total Kicking Points (incl. overtime) | `UNDER 8.5` | `8.49` / `8.00` | `Sim Fair` | `0.4991` (`[0.487, 0.511]`) | `+0.0000` | `+100` | `50/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Quincy Williams (`CLE`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.41` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Carson Schwesinger (`CLE`) | `LB` | Total Tackles (incl. overtime) | `UNDER 5.5` | `4.00` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Carson Schwesinger (`CLE`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 10.5` | `8.66` / `8.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Quincy Williams (`CLE`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 7.5` | `5.67` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Grant Delpit (`CLE`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 4.5` | `3.37` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| CLE D/ST (`CLE`) | `DST` | Parikh 8-PA + 9-YA D/ST Fantasy Points | `OVER 6.5` | `11.61` / `11.26` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_DFS_DST_TIER_MODEL` |
| Grant Delpit (`CLE`) | `S` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.07` / `1.00` | `Sim Fair` | `0.7793` (`[0.768, 0.791]`) | `+0.0000` | `-353` | `74/100` | `PASS_UNPRICED_MARKET` |
| Jeremy Chinn (`LV`) | `S` | Total Tackles (incl. overtime) | `OVER 3.5` | `4.84` / `5.00` | `Sim Fair` | `0.7660` (`[0.754, 0.778]`) | `+0.0000` | `-327` | `73/100` | `PASS_UNPRICED_MARKET` |
| Denzel Ward (`CLE`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 3.5` | `3.02` / `3.00` | `Sim Fair` | `0.6905` (`[0.679, 0.702]`) | `+0.0000` | `-223` | `66/100` | `PASS_UNPRICED_MARKET` |
| Denzel Ward (`CLE`) | `CB` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.28` / `1.00` | `Sim Fair` | `0.6860` (`[0.674, 0.698]`) | `+0.0000` | `-218` | `66/100` | `PASS_UNPRICED_MARKET` |
| Jeremy Chinn (`LV`) | `S` | Total Tackles Plus Assists (incl. overtime) | `OVER 6.5` | `7.46` / `7.00` | `Sim Fair` | `0.6411` (`[0.629, 0.653]`) | `+0.0000` | `-179` | `62/100` | `PASS_UNPRICED_MARKET` |
| Maxx Crosby (`LV`) | `DE` | Total Sacks (incl. overtime) | `UNDER 0.75` | `0.43` / `0.28` | `Sim Fair` | `0.6375` (`[0.626, 0.649]`) | `+0.0000` | `-176` | `62/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_lv_cle_sgp_2leg` (2-Leg, `student_t_nu4_plus_clayton_gumbel_compatible`):** `LV 1st Half Total Points UNDER 8.5` (`-143`) + `Ashton Jeanty Receptions UNDER 3.5` (`-104`) -> Joint Prob `0.6253` (`BCa 90 CI [0.6071, 0.6393]`, Indep `0.5770`, Lift `+0.0483`), Fair `-167`, Target Playable `-246`, Conviction `74/100`
- **`w12_lv_cle_sgp_3leg` (3-Leg, `student_t_nu4_plus_clayton_gumbel_compatible`):** `LV 1st Half Total Points UNDER 8.5` (`-143`) + `Ashton Jeanty Receptions UNDER 3.5` (`-104`) + `Brock Bowers Receptions UNDER 4.5` (`-110`) -> Joint Prob `0.5310` (`BCa 90 CI [0.4997, 0.5581]`, Indep `0.4500`, Lift `+0.0810`), Fair `-113`, Target Playable `-161`, Conviction `72/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Deshaun Watson` (`CLE QB`, `$15000`, `25.50` pts) | **FLEX:** Quinshon Judkins (`RB`, `$9000`, `14.74` pts), Ashton Jeanty (`RB`, `$8000`, `12.34` pts), CLE DST (`DST`, `$4000`, `11.61` pts), KC Concepcion (`WR`, `$7000`, `10.25` pts), Harold Fannin Jr. (`TE`, `$6800`, `9.91` pts) | **Total Salary:** `$49800` | **Projected:** `84.35` DK pts

### 3.11 `CAR @ TB` (`2026_12_CAR_TB`)

- **Kickoff & Lines:** `2026-12-01T01:15:00Z` | Posted Spread `TB -3.0` (`-107/-112`) | Posted Total `43.5` (`-110/-109`) | Moneyline `CAR 143` / `TB -170`
- **Official Referee Crew:** **Clete Blakeman** (EB penalties/game `12.58`, EB offensive holding/game `2.36`, DPI/game `0.98`)
- **Verified Starting QBs:** `CAR` **Bryce Young** vs `TB` **Baker Mayfield** | Slate-Board Posterior Home `0.4649` | Conserved `10,000`-World Projection: `CAR 19.39` - `TB 18.30` (Fair Spread `TB +1.09`, Fair Total `37.69`)
- **360 Board Depth:** `209` evaluated rows (`57` live Class B two-sided DraftKings rows)

#### A. Quarters & Halves (Team Period Lines + `1Q/1H` Player Props)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| CAR @ TB Period (`TB`) | `TEAM` | 1st Half Total | `UNDER 21.5` | `18.70` / `18.14` | `-108/-106` | `0.6507` (`[0.639, 0.662]`) | `+0.1530` | `-186` | `73/100` | `PASS_UNCATALYZED_PERIOD_UNDER_HOLD` |
| CAR @ TB Period (`TB`) | `TEAM` | TB 1st Half Total Points | `UNDER 10.5` | `9.04` / `8.77` | `-107/-107` | `0.6211` (`[0.609, 0.633]`) | `+0.1211` | `-164` | `68/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| CAR @ TB Period (`CAR`) | `TEAM` | CAR 1st Half Spread (+0.5) | `OVER 0.5` | `0.61` / `0.59` | `104/-117` | `0.5633` (`[0.552, 0.575]`) | `+0.0871` | `-129` | `61/100` | `PLAY` |
| CAR @ TB Period (`CAR`) | `TEAM` | CAR 1st Half Total Points | `UNDER 9.5` | `9.65` / `9.36` | `-139/121` | `0.4857` (`[0.474, 0.497]`) | `+0.0481` | `+106` | `52/100` | `PLAY` |
| CAR @ TB Period (`TB`) | `TEAM` | TB 1st Quarter Spread (-0.5) | `OVER -0.5` | `-0.25` / `-0.24` | `127/-146` | `0.4389` (`[0.427, 0.451]`) | `+0.0129` | `+128` | `46/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| CAR @ TB Period (`TB`) | `TEAM` | 1st Quarter Total | `OVER 7.5` | `7.27` / `7.05` | `100/-117` | `0.4803` (`[0.469, 0.492]`) | `-0.0009` | `+108` | `48/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| CAR @ TB Period (`CAR`) | `TEAM` | CAR 1st Quarter Spread (+0.5) | `OVER 0.5` | `0.25` / `0.24` | `-146/127` | `0.5604` (`[0.549, 0.572]`) | `-0.0136` | `-127` | `55/100` | `PASS_STAGE5_1Q_GOVERNANCE` |
| CAR @ TB Period (`TB`) | `TEAM` | TB 1st Half Spread (-0.5) | `OVER -0.5` | `-0.61` / `-0.59` | `-117/104` | `0.4362` (`[0.424, 0.448]`) | `-0.0876` | `+129` | `45/100` | `PASS_SUB_3P5_PCT_EDGE` |
| Baker Mayfield (`TB`) | `QB` | 1st Half Total Passing Yards | `UNDER 104.5` | `73.65` / `70.70` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tetairoa McMillan (`CAR`) | `WR` | 1st Half Total Receiving Yards | `OVER 24.5` | `34.59` / `32.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### B. Starting QB Full-Game Props
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Baker Mayfield (`TB`) | `QB` | Passing Yards | `UNDER 203.5` | `150.18` / `148.00` | `-111/-113` | `0.7800` (`[0.768, 0.792]`) | `+0.2779` | `-355` | `78/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Baker Mayfield (`TB`) | `QB` | Pass Completions | `UNDER 18.5` | `16.62` / `17.00` | `-126/101` | `0.7444` (`[0.733, 0.756]`) | `+0.2728` | `-291` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Baker Mayfield (`TB`) | `QB` | Passing TDs | `UNDER 1.5` | `0.73` / `1.00` | `100/-125` | `0.7800` (`[0.768, 0.792]`) | `+0.2537` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Bryce Young (`CAR`) | `QB` | Total Passing Interceptions (incl. overtime) | `UNDER 0.5` | `0.58` / `0.00` | `-110/-110` | `0.6304` (`[0.619, 0.642]`) | `+0.1304` | `-171` | `70/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Baker Mayfield (`TB`) | `QB` | Rushing Attempts | `UNDER 3.5` | `3.22` / `3.00` | `110/-139` | `0.6345` (`[0.623, 0.646]`) | `+0.0847` | `-174` | `67/100` | `PLAY` |
| Bryce Young (`CAR`) | `QB` | Passing TDs | `UNDER 1.5` | `1.43` / `1.00` | `105/-132` | `0.6193` (`[0.608, 0.631]`) | `+0.0809` | `-163` | `65/100` | `PLAY` |
| Baker Mayfield (`TB`) | `QB` | Total Passing Attempts (incl. overtime) | `UNDER 29.5` | `28.75` / `29.00` | `-104/-121` | `0.5893` (`[0.578, 0.601]`) | `+0.0715` | `-143` | `62/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Baker Mayfield (`TB`) | `QB` | Rushing Yards | `OVER 15.5` | `16.32` / `15.00` | `-112/-112` | `0.5375` (`[0.526, 0.549]`) | `+0.0375` | `-116` | `56/100` | `PASS_ROLE_LOG_FIREWALL_HOLD` |
| Baker Mayfield (`TB`) | `QB` | Total Passing Interceptions (incl. overtime) | `OVER 0.5` | `0.79` / `1.00` | `-103/-117` | `0.5180` (`[0.506, 0.530]`) | `+0.0332` | `-107` | `54/100` | `PASS_BANNED_BINARY_INT_GOVERNANCE` |
| Bryce Young (`CAR`) | `QB` | Total Passing Attempts (incl. overtime) | `OVER 33.5` | `34.05` / `34.00` | `-112/-112` | `0.5297` (`[0.518, 0.541]`) | `+0.0297` | `-113` | `54/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |
| Bryce Young (`CAR`) | `QB` | Rushing Yards | `OVER 5.5` | `5.75` / `4.00` | `-112/-112` | `0.5169` (`[0.505, 0.529]`) | `+0.0169` | `-107` | `53/100` | `PASS_SUB_3P5_PCT_EDGE` |
| Bryce Young (`CAR`) | `QB` | Passing Yards | `UNDER 235.5` | `233.64` / `232.00` | `-112/-112` | `0.5136` (`[0.502, 0.525]`) | `+0.0136` | `-106` | `52/100` | `PASS_BANNED_PASS_YDS_ATT_GOVERNANCE` |

#### C. Rushing & Receiving Props (Active Stage-0 RBs, WRs, TEs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Bucky Irving (`TB`) | `RB` | Rushing Attempts | `OVER 18.5` | `27.69` / `28.00` | `-105/-119` | `0.7800` (`[0.768, 0.792]`) | `+0.2948` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Bucky Irving (`TB`) | `RB` | Receiving Yards | `UNDER 16.5` | `11.07` / `10.00` | `-112/-112` | `0.7800` (`[0.768, 0.792]`) | `+0.2800` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Bucky Irving (`TB`) | `RB` | Rushing Yards | `OVER 81.5` | `144.16` / `141.00` | `-114/-110` | `0.7800` (`[0.768, 0.792]`) | `+0.2758` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Chuba Hubbard (`CAR`) | `RB` | Rushing Attempts | `OVER 16.5` | `21.42` / `21.00` | `-123/-102` | `0.7800` (`[0.768, 0.792]`) | `+0.2579` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Chuba Hubbard (`CAR`) | `RB` | Rushing Yards | `OVER 66.5` | `92.37` / `89.00` | `-125/100` | `0.7800` (`[0.768, 0.792]`) | `+0.2537` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| John Metchie III (`CAR`) | `WR` | Receiving Yards | `OVER 10.5` | `14.61` / `13.00` | `121/-152` | `0.6787` (`[0.667, 0.690]`) | `+0.2501` | `-211` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tetairoa McMillan (`CAR`) | `WR` | Receiving Yards | `OVER 55.5` | `68.37` / `65.00` | `-114/-114` | `0.7400` (`[0.728, 0.752]`) | `+0.2400` | `-285` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Ted Hurst III (`TB`) | `WR` | Receiving Yards | `UNDER 23.5` | `18.16` / `16.00` | `-113/-111` | `0.7198` (`[0.708, 0.732]`) | `+0.2219` | `-257` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Darren Waller (`CAR`) | `TE` | Receptions | `UNDER 2.5` | `1.96` / `2.00` | `101/-127` | `0.7479` (`[0.736, 0.760]`) | `+0.2186` | `-297` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Tommy Tremble (`CAR`) | `TE` | Receptions | `UNDER 2.5` | `1.84` / `2.00` | `119/-150` | `0.7800` (`[0.768, 0.792]`) | `+0.2122` | `-355` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Chris Godwin Jr. (`TB`) | `WR` | Receiving Yards | `UNDER 22.5` | `18.84` / `17.00` | `-112/-112` | `0.6870` (`[0.675, 0.699]`) | `+0.1870` | `-219` | `78/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Chris Godwin Jr. (`TB`) | `WR` | Receptions | `UNDER 2.5` | `2.25` / `2.00` | `-129/102` | `0.6501` (`[0.638, 0.662]`) | `+0.1824` | `-186` | `75/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Ted Hurst III (`TB`) | `WR` | Receptions | `UNDER 1.5` | `1.53` / `1.00` | `-172/136` | `0.5744` (`[0.563, 0.586]`) | `+0.1732` | `-135` | `68/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |
| Chuba Hubbard (`CAR`) | `RB` | Receptions | `UNDER 2.5` | `2.43` / `2.00` | `-158/125` | `0.5882` (`[0.577, 0.600]`) | `+0.1677` | `-143` | `68/100` | `PASS_MODEL_DIVERGENCE_AUDIT` |

#### D. Touchdown Scorers (`Parikh` NB2 Anytime / First / `2+` TDs & Team Total TDs)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Tetairoa McMillan (`CAR`) | `WR` | Anytime TD Scorer | `UNDER 0.5` | `0.30` / `0.25` | `168/-216` | `0.7800` (`[0.768, 0.792]`) | `+0.1331` | `-355` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Emeka Egbuka (`TB`) | `WR` | Anytime TD Scorer | `UNDER 0.5` | `0.18` / `0.16` | `185/-240` | `0.7800` (`[0.768, 0.792]`) | `+0.1120` | `-355` | `78/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Chuba Hubbard (`CAR`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.65` / `0.44` | `103/-130` | `0.5807` (`[0.569, 0.592]`) | `+0.0464` | `-138` | `60/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Bucky Irving (`TB`) | `RB` | Anytime TD Scorer | `UNDER 0.5` | `0.76` / `0.48` | `-124/-102` | `0.5230` (`[0.511, 0.535]`) | `+0.0460` | `-110` | `55/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Jalen Coker (`CAR`) | `WR` | Anytime TD Scorer | `UNDER 0.5` | `0.25` / `0.21` | `280/-384` | `0.7800` (`[0.768, 0.792]`) | `+0.0291` | `-355` | `76/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| Cade Otton (`TB`) | `TE` | Anytime TD Scorer | `UNDER 0.5` | `0.08` / `0.08` | `345/-496` | `0.7800` (`[0.768, 0.792]`) | `-0.0074` | `-355` | `74/100` | `PASS_BANNED_ANYTIME_TD_GOVERNANCE` |
| TB Offense (`TB`) | `TEAM` | TB Team Total Touchdowns | `UNDER 2.5` | `1.72` / `1.57` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| CAR Offense (`CAR`) | `TEAM` | CAR Team Total Touchdowns | `UNDER 2.5` | `2.02` / `1.87` | `Sim Fair` | `0.7276` (`[0.716, 0.739]`) | `+0.0000` | `-267` | `69/100` | `PASS_UNPRICED_MARKET` |
| Bucky Irving (`TB`) | `RB` | First TD Scorer | `YES 0.5` | `0.76` / `0.20` | `Sim Fair` | `0.1022` (`[0.090, 0.114]`) | `+0.0000` | `+878` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |
| Darren Waller (`CAR`) | `TE` | Anytime TD Scorer | `YES 0.5` | `0.22` / `0.19` | `Sim Fair` | `0.0920` (`[0.080, 0.104]`) | `+0.0000` | `+987` | `42/100` | `PASS_SIM_CONSERVED_TD_FAIR_PRICE` |

#### E. Kicking Props (`FG Made`, `XP Made`, `Kicking Points`)
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Chase McLaughlin (`TB`) | `K` | Total Extra Points Made (incl. overtime) | `UNDER 2.5` | `1.60` / `1.54` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Chase McLaughlin (`TB`) | `K` | Total Field Goals Made (incl. overtime) | `OVER 1.5` | `1.97` / `2.00` | `Sim Fair` | `0.6011` (`[0.589, 0.613]`) | `+0.0000` | `-151` | `59/100` | `PASS_UNPRICED_MARKET` |
| Chase McLaughlin (`TB`) | `K` | Total Kicking Points (incl. overtime) | `OVER 7.5` | `7.52` / `7.00` | `Sim Fair` | `0.5006` (`[0.489, 0.512]`) | `+0.0000` | `-100` | `50/100` | `PASS_UNPRICED_MARKET` |

#### F. Defense, IDP Tackles/Assists/Sacks & `Parikh` `8-PA + 9-YA` Team D/ST
| Athlete / Unit | Pos | Market | Side & Line | Sim Mean / P50 | Book Odds (O/U) | PIT Prob & 90 CI | Net Edge | Fair Odds | Conv | Stage-5 Gate |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Alex Anzalone (`TB`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.51` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyrel Dodson (`CAR`) | `LB` | Total Assists (incl. overtime) | `UNDER 3.5` | `2.44` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Zakee Wheatley (`CAR`) | `S` | Total Assists (incl. overtime) | `UNDER 2.5` | `1.69` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Mike Jackson (`CAR`) | `CB` | Total Assists (incl. overtime) | `UNDER 1.5` | `1.04` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyrel Dodson (`CAR`) | `LB` | Total Tackles (incl. overtime) | `UNDER 4.5` | `2.34` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Alex Anzalone (`TB`) | `LB` | Total Tackles (incl. overtime) | `UNDER 2.5` | `1.76` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ifeatu Melifonwu (`TB`) | `S` | Total Tackles (incl. overtime) | `UNDER 2.5` | `1.66` / `1.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tyrel Dodson (`CAR`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 8.5` | `4.79` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Tykee Smith (`TB`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 6.5` | `5.26` / `5.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Alex Anzalone (`TB`) | `LB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 5.5` | `4.27` / `4.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Ifeatu Melifonwu (`TB`) | `S` | Total Tackles Plus Assists (incl. overtime) | `UNDER 4.5` | `2.81` / `3.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |
| Mike Jackson (`CAR`) | `CB` | Total Tackles Plus Assists (incl. overtime) | `UNDER 3.5` | `2.57` / `2.00` | `Sim Fair` | `0.7800` (`[0.768, 0.792]`) | `+0.0000` | `-355` | `74/100` | `PASS_UNPRICED_MARKET` |

#### G. Wired-Sim Correlated Same-Game Parlays (`2-Leg` & `3-Leg`)
- **`w12_car_tb_sgp_2leg` (2-Leg, `student_t_nu4_plus_clayton_gumbel_compatible`):** `1st Half Total UNDER 21.5` (`-106`) + `Bucky Irving Rushing Attempts OVER 18.5` (`-105`) -> Joint Prob `0.5512` (`BCa 90 CI [0.5329, 0.5653]`, Indep `0.5075`, Lift `+0.0437`), Fair `-123`, Target Playable `-168`, Conviction `73/100`
- **`w12_car_tb_sgp_3leg` (3-Leg, `student_t_nu4_elliptical_heterogeneous_tau`):** `1st Half Total UNDER 21.5` (`-106`) + `Bucky Irving Rushing Attempts OVER 18.5` (`-105`) + `Baker Mayfield Passing Yards UNDER 203.5` (`-113`) -> Joint Prob `0.5002` (`BCa 90 CI [0.4689, 0.5273]`, Indep `0.3959`, Lift `+0.1043`), Fair `-100`, Target Playable `-139`, Conviction `72/100`

#### H. DraftKings Showdown Captain Optimal (`$50,000` Cap)
- **CPT (1.5x):** `Bucky Irving` (`TB RB`, `$15000`, `24.00` pts) | **FLEX:** Chuba Hubbard (`RB`, `$10200`, `17.47` pts), Bryce Young (`QB`, `$9200`, `15.30` pts), Tetairoa McMillan (`WR`, `$8400`, `13.67` pts), Baker Mayfield (`QB`, `$7000`, `10.37` pts), Jalen Coker (`WR`, `$6400`, `8.92` pts) | **Total Salary:** `$47800` | **Projected:** `82.40` DK pts

---

## 4. Parikh / Bergman / MMIP DraftKings Classic & Showdown Portfolio + Official Record

- **Active Position Feature Groups (`Parikh` Item H/R):** `5` distinct position feature groups active (`QB`, `RB`, `WR`, `TE`, `DST`) with zero shared cross-position feature collapse, `8-PA + 9-YA` discrete D/ST tier scoring, and `Eq. 2.1` component-wise `floor()` verified (`294` pass yds -> `22` pts).
- **Classic EFPIP Max-Points Portfolio Anchor:** Mean `157.24` DK pts (`SD = 26.98`, salary `$50000`).
- **Classic MMIP Tournament Payout Lineup:** Mean `152.43` DK pts (`1-in-100k` tail score `292.11`, salary `$49900`).

### Dual-Panel Official Record & Calibration Governance
- **Panel A (Walk-Forward Historical Replay):** `15,947` bitemporal walk-forward replay evaluations audited under strict `as_of < kickoff` leakage firewall and Diebold Ch. 11 PIT + split conformal calibration.
- **Panel B (Official Tracked 5-Stage Sniper Era & Season Ledger of Record):** `16-5` recent 5-Stage Wilson lower-bound benchmark (`0.7619` point rate) inside the `47-19-1` (`+26.50u`) Official Season Ledger of Record (voided Nov 5 batch permanently excluded).
