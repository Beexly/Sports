# Week 13 MNF (DAL @ SEA) Verified Pregame Audit & Live Market Cross-Check (2026-12-06)

- **Audit Generated (UTC):** `2026-12-07T00:56:15Z` (Live API snapshots pulled `2026-12-07T00:55:15Z` to `2026-12-07T00:56:09Z`)
- **Matchup:** Dallas Cowboys (`DAL`, team `6`) at Seattle Seahawks (`SEA`, team `26`)
- **Kickoff:** Monday Dec 7, 2026 at `8:15 PM ET` / `5:15 PM PT` (`2026-12-08T01:15:00Z`)
- **Venue:** Lumen Field, Seattle, WA (`47.5952, -122.3316`, outdoor artificial turf, `is_indoor=False`)
- **ESPN Event ID:** `401873108` | **Pinnacle Matchup ID:** `1640935540` | **DraftKings Nash Event ID:** `34118020`

## Live Source Provenance (Unauthenticated Public Endpoints)

| Source | Exact Query Timestamp (UTC) | Status | Endpoint / URL |
|---|---|---|---|
| ESPN Summary (`DAL @ SEA`) | `2026-12-07T00:55:15Z` | `200` | `https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=401873108` |
| ESPN Rosters (`DAL` & `SEA`) | `2026-12-07T00:55:15Z` | `200` | `https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/dal/roster` & `.../teams/sea/roster` |
| ESPN Schedules (`DAL` & `SEA`) | `2026-12-07T00:55:15Z` | `200` | `https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/dal/schedule` & `.../teams/sea/schedule` |
| ESPN Core Injuries (`DAL=6`, `SEA=26`) | `2026-12-07T00:55:15Z` - `00:55:16Z` | `200` | `https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/teams/6/injuries?limit=100` & `.../teams/26/injuries?limit=100` |
| ESPN W1-W12 Completed Boxscores (`23` games) | `2026-12-07T00:55:28Z` - `00:55:30Z` | `200` | `https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=<event_id>` |
| Open-Meteo Lumen Field Hourly | `2026-12-07T00:55:16Z` | `200` | `https://api.open-meteo.com/v1/forecast?latitude=47.5952&longitude=-122.3316&hourly=temperature_2m,apparent_temperature,precipitation_probability,precipitation,rain,snowfall,wind_speed_10m,wind_gusts_10m,wind_direction_10m,weather_code&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch&timezone=America/Los_Angeles&start_date=2026-12-07&end_date=2026-12-08` |
| Pinnacle Arcadia League + MNF Matchup/Related | `2026-12-07T00:55:16Z` | `200` | `https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups`, `.../markets/straight`, `.../matchups/1640935540`, `.../1640935540/related`, `.../1640935540/markets/straight` |
| PrizePicks NFL (`league_id=9`) | `2026-12-07T00:55:16Z` | `200` | `https://partner-api.prizepicks.com/projections?league_id=9` (`563` DAL/SEA rows; `108` `standard`) |
| Underdog v2 NFL (`over_under_lines`) | `2026-12-07T00:55:16Z` | `200` | `https://api.underdogfantasy.com/v2/over_under_lines?product=fantasy&sport_id=NFL` (`322` DAL/SEA rows; `97` `1.0x`) |
| DraftKings Nash v1 (`dkusnj`, event `34118020`) | `2026-12-07T00:55:54Z` - `00:56:09Z` | `200` | `https://sportsbook-nash.draftkings.com/api/sportscontent/dkusnj/v1/events/34118020/categories` (`20` cats, `293` two-sided markets) |

---

## 1. Verified Environment, Rosters & Active/Out/IR Audit

### 1.1 Lumen Field Hourly Weather Forecast (Mon Dec 7, 2026, PT)

| Local Time (PT) | Temp (F) | Feels Like (F) | Wind Speed (mph) | Wind Gusts (mph) | Dir (deg) | Precip Prob (%) | Precip / Rain / Snow (in) | WMO Code |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `2026-12-07T15:00` | `48.9` | `42.3` | `12.2` | `29.3` | `195` | `18` | `0.0 / 0.0 / 0.0` | `3` (Overcast) |
| `2026-12-07T16:00` | `47.6` | `41.4` | `10.5` | `26.6` | `198` | `21` | `0.0 / 0.0 / 0.0` | `3` (Overcast) |
| `2026-12-07T17:00` (Kickoff `17:15`) | `47.6` | `41.2` | `11.2` | `28.6` | `196` | `20` | `0.0 / 0.0 / 0.0` | `3` (Overcast) |
| `2026-12-07T18:00` | `47.5` | `41.0` | `11.3` | `30.4` | `194` | `24` | `0.0 / 0.0 / 0.0` | `3` (Overcast) |
| `2026-12-07T19:00` | `48.3` | `41.5` | `12.0` | `30.9` | `197` | `26` | `0.0 / 0.0 / 0.0` | `3` (Overcast) |
| `2026-12-07T20:00` (End ~`20:30`) | `47.9` | `40.8` | `12.5` | `30.4` | `199` | `28` | `0.0 / 0.0 / 0.0` | `3` (Overcast) |
| `2026-12-07T21:00` | `48.4` | `41.6` | `12.3` | `31.3` | `192` | `31` | `0.0 / 0.0 / 0.0` | `3` (Overcast) |

- **Weather Gate Check (`is_severe_weather`):** Sustained winds sit at `11.2-12.5 mph` SSW (`< 15.0 mph`), with `0.0 in` forecast precipitation (`20%-28%` PoP during game window), **HOWEVER peak gusts of `28.6-30.9 mph` exceed the `22.0 mph` severe-gust threshold** (`compute_weather_log_odds_penalty`: `eff_wind = max(12.5, 30.9 * 0.68) = 21.01 mph` -> `-0.036` log-odds passing/kicking penalty). ESPN `gameInfo.weather` independently reports `50F`, `21 mph` gust, `38%` precipitation.

### 1.2 Verified Active / Questionable / Out / IR Roster Audit (DAL & SEA)

| Team | Player | Pos | Live ESPN Status | Primary ESPN Injury / Note & Timestamp (UTC) | MNF Pregame Verdict |
|---|---|---|---|---|---|
| `SEA` | `Sam Darnold` | `QB` | `Active` | Active QB1 (`2026-11-30T23:11Z`: HC Mike Macdonald confirmed Darnold remains starter) | **ACTIVE QB1** |
| `SEA` | `Drew Lock` | `QB` | `Injured Reserve` | `2026-12-04T19:38Z`: Right elbow season-ending surgery (`returnDate=2027-02-15`); `Jalen Milroe` is QB2 (`2026-12-01T22:33Z`), `Nick Mullens` signed Dec 2 | **IR (OUT)** |
| `SEA` | `Zach Charbonnet` | `RB` | `Active` | Healthy RB1; no injury designation | **ACTIVE BELLCOW RB1** |
| `SEA` | `Jadarian Price` | `RB` | `Out` | `2026-12-05T20:06Z`: Torn ACL in Thursday practice, season-ending surgery (`returnDate=2027-02-15`). Matches Motif Dec 6 addendum | **OUT (SEASON ACL)** |
| `SEA` | `George Holani` | `RB` | `Injured Reserve` | `2026-11-23T23:11Z`: Knee MCL sprain (`returnDate=2026-12-25`) | **IR (OUT)** |
| `SEA` | `Emanuel Wilson` | `RB` | `Active` | Healthy on roster; was W12 inactive coach's decision (`2026-11-29T20:07Z`); `Velus Jones Jr.` signed from PS Dec 2 | **ACTIVE (CHECK T-90M)** |
| `SEA` | `Jaxon Smith-Njigba` | `WR` | `Active` | Healthy WR1 (`86/117 rec, 1,345 yds, 11 TD` in 11g) | **ACTIVE WR1** |
| `SEA` | `Cooper Kupp` | `WR` | `Active` | `2026-12-05T22:04Z`: `Kupp (hip) does not carry an injury designation into Monday's game against the Cowboys` | **ACTIVE WR2** |
| `SEA` | `Rashid Shaheed` | `WR` | `Active` | Healthy; primarily KR/PR (`1 rec / 3 tgts / 8 yds` W10-W12) | **ACTIVE WR4 / RS** |
| `SEA` | `Tory Horton` | `WR` | `Active` | `2026-12-05T15:39Z`: OC Brian Fleury noted increased offensive role ahead | **ACTIVE WR3 CANDIDATE** |
| `SEA` | `AJ Barner` | `TE` | `Active` | Healthy TE1 (`Elijah Arroyo` is on `IR`) | **ACTIVE TE1** |
| `SEA` | `Abraham Lucas` | `OT` | `Out` | `2026-12-06T02:05Z`: Ankle sprain (`returnDate=2026-12-13`) | **OUT (RT1)** |
| `SEA` | `Anthony Bradford` | `G` | `Out` | `2026-12-06T02:11Z`: Knee surgery, out rest of 2026 season (`returnDate=2027-02-15`) | **OUT (RG1)** |
| `SEA` | `Jarran Reed` | `DT` | `Out` | `2026-12-06T02:08Z`: Toe (`returnDate=2026-12-13`) | **OUT (IDL)** |
| `SEA` | `Terrion Arnold` | `CB` | `News / Out` | `2026-08-29T20:22Z`: `RESERVE-CEL` (`returnDate=2026-12-13`), `0` snaps W1-W10, `0` W1-W12 boxscore apps | **NON-ACTIVE RESERVE** |
| `DAL` | `Dak Prescott` | `QB` | `Active` | Healthy QB1 (`3,340 pass yds, 27 TD, 7 INT` in 12g) | **ACTIVE QB1** |
| `DAL` | `Javonte Williams` | `RB` | `Active` | Healthy RB1 (`Malik Davis` and `Tyler Goodson` on `IR`; `Jashaun Corbin` on PS) | **ACTIVE RB1** |
| `DAL` | `CeeDee Lamb` | `WR` | `Active` | Healthy WR1 (`95/143 rec, 1,242 yds, 9 TD` in 12g) | **ACTIVE WR1** |
| `DAL` | `George Pickens` | `WR` | `Active` | Healthy WR2 (`62/99 rec, 847 yds, 6 TD` in 11g) | **ACTIVE WR2** |
| `DAL` | `Ryan Flournoy` | `WR` | `Active` | Healthy WR3 (`39/55 rec, 477 yds, 3 TD` in 11g; 0 tgts W12) | **ACTIVE WR3** |
| `DAL` | `KaVontae Turpin` | `WR` | `Out` | `2026-12-04T23:55Z`: Left toe (`returnDate=2026-12-20`) | **OUT** |
| `DAL` | `Jonathan Mingo` | `WR` | `Out` | `2026-12-06T01:38Z`: Ankle (`returnDate=2026-12-20`) | **OUT** |
| `DAL` | `Jake Ferguson` | `TE` | `Out` | `2026-12-05T21:52Z`: Knee/ankle (`returnDate=2026-12-20`); missed W10-W12 | **OUT (TE1)** |
| `DAL` | `Brevyn Spann-Ford` | `TE` | `Active` | Healthy TE starter with Ferguson Out; `Luke Schoonmaker` TE2 | **ACTIVE TE1** |
| `DAL` | `Tyler Booker` | `G` | `Questionable` | `2026-12-06T02:24Z`: Left ankle sprain (`returnDate=2026-12-07`) | **QUESTIONABLE (CHECK T-90M)** |
| `DAL` | `T.J. Bass` | `G` | `Out` | `2026-12-03T02:33Z`: Left knee arthroscopic surgery (`returnDate=2027-01-16`) | **OUT (OL)** |
| `DAL` | `DaRon Bland` | `CB` | `Injured Reserve` | `2026-11-23T21:40Z`: Ankle sprain (`returnDate=2026-12-27`), 9 snaps W10, missed W11-W12 | **IR (OUT)** |
| `DAL` | `LT Overton` | `DT` | `Out` | `2026-12-06T02:20Z`: Shoulder (`returnDate=2026-12-20`) | **OUT (DL)** |
| `DAL` | `Malachi Lawrence` | `LB` | `Injured Reserve` | Summary lists `IR-R` (`2026-12-06T01:44Z`, ankle); comment notes Questionable | **CHECK T-90M ACTIVATION** |

### 1.3 Reconciliation of Stale Repo / CLI Claims vs Live ESPN Truth

1. **`Cooper Kupp` (`SEA` WR) - RECONCILED TO `ACTIVE`:** `data/published/stage0_truth_active.json` (line 706) placed `Cooper Kupp` on `OUT / Reserve-IR / Master-Plan Stage 0 Ban`. Live ESPN `sea/roster` and `sports.core.api.espn.com` (`2026-12-05T22:04Z`) explicitly verify Kupp has **no injury designation** (`Active`), played all 11 SEA games (`27 rec / 40 tgts / 310 yds / 4 TD`, including W12 `4/5 for 38 yds, 1 TD` at SF), and has active two-sided lines on DK (`25.5`), PP (`25.5`), and UD (`24.5`).
2. **`Terrion Arnold` (`SEA` CB) - RECONCILED TO `NON-ACTIVE RESERVE-CEL`:** Any CLI claim treating Arnold as a fresh Week 13 defensive injury loss is false. ESPN `sea/injuries` (`2026-08-29T20:22Z`) shows `RESERVE-CEL` (`Out`), he logged `0` snaps in W1-W10 `snap_counts_2026.parquet` and `0` appearances in all W1-W12 ESPN boxscores, and he is absent from `summary?event=401873108`'s 5-player SEA injury list.
3. **`DaRon Bland` (`DAL` CB) - CONFIRMED `IR` (OUT):** ESPN `dal/roster` and `2026-11-23T21:40Z` injury feed verify Bland is on **Injured Reserve** (`Ankle Sprain`, `returnDate=2026-12-27`) after playing 100% defensive snaps in W8-W9, exiting after 9 snaps (`14%`) in W10, and sitting out W11-W12.
4. **`Rashid Shaheed` (`SEA` WR) - CONFIRMED `ACTIVE` BUT MINIMAL OFFENSIVE USAGE + NO PINNACLE PROP:** Shaheed is healthy and active, but his W10-W12 receiving volume is `1 rec / 3 tgts / 8 yds` (`0` targets in W8 and W9, W11 Bye, `0/1` in W12 while handling 4 KR + 4 PR). Pinnacle has **no** 2-sided prop posted on Shaheed (Gate R9 blocks OVER).
5. **`Jadarian Price` (`SEA` RB) & `Sam Darnold` (`SEA` QB1):** Live ESPN (`2026-12-05T20:06Z`) confirms Motif's Dec 6 addendum (`GAMEDAY-ADDENDUM-2026-12-06.md`) that Price tore his ACL in Thursday practice and is out for the season. Live ESPN (`2026-11-30T23:11Z`) and all four sportsbooks/pick'em feeds confirm **`Sam Darnold`** starts at QB for SEA (correcting an earlier `Geno Smith` placeholder in `docs/predictions/research/2026-12-04/week13-sunday-snf-mnf-5stage-jev-prep-2026-12-04.md`).

---

## 2. Real W10-W12 Boxscore Usage Table (DAL & SEA Skill Players + QBs)

- **Data Freshness Context (Gate R1):** Local `pbp_2026_w1_w10.parquet`, `stats_player_week_2026.parquet`, and `snap_counts_2026.parquet` terminate at **`max_week=10`**, whereas Week 13 requires data through **`Week 12`**. All W10-W12 figures below come directly from completed ESPN `summary?event=<id>` boxscores (`SEA` had a **Week 11 BYE**, so `SEA` W8-W9 are shown alongside W10 & W12; `DAL` played W10 `SF @ DAL 40-46`, W11 `TEN @ DAL 51-30`, and W12 Thanksgiving `PHI @ DAL 38-39`).

### 2.1 Dallas Cowboys (`DAL`) W10-W12 & Season W1-W12 Boxscore Usage

| Player | Pos | W10 (`SF @ DAL 40-46`) | W11 (`TEN @ DAL 51-30`) | W12 (`PHI @ DAL 38-39`) | Season W1-W12 Totals (`GP`) |
|---|---|---|---|---|---|
| `Dak Prescott` | `QB` | `30/51, 343y, 5TD/1INT; 4c/7y` | `28/33, 325y, 4TD/0INT; 4c/9y/1TD` | `19/28, 291y, 2TD/1INT; 2c/19y/1TD` | `295/448, 3340y, 27TD/7INT; 35c/137y/3TD` (`12g`) |
| `Javonte Williams` | `RB` | `16c/63y; 1/1t/4y` | `18c/67y/1TD; 3/3t/24y/1TD` | `29c/101y/2TD; 3/3t/22y/1TD` | `217c/860y/12TD; 31/36t/177y/3TD` (`12g`) |
| `Jashaun Corbin` | `RB` | `DNP` | `5c/32y; 1/1t/5y` | `5c/21y; 0t` | `10c/53y; 1/1t/5y` (`2g`, PS) |
| `CeeDee Lamb` | `WR` | `7/13t/72y/1TD` | `11/12t/132y/1TD` | `7/10t/134y/0TD` | `95/143t/1242y/9TD` (`12g`) |
| `George Pickens` | `WR` | `11/18t/145y/3TD` | `1c/6y; 7/10t/102y/1TD` | `5/9t/67y/0TD` | `62/99t/847y/6TD` (`11g`) |
| `Ryan Flournoy` | `WR` | `6/7t/71y/1TD` | `1/1t/11y/0TD` | `0t (0 rec)` | `39/55t/477y/3TD` (`11g`) |
| `Brevyn Spann-Ford` | `TE` | `1/3t/26y/0TD` | `2/2t/5y/1TD` | `1/1t/15y/0TD` | `19/27t/176y/1TD` (`11g`) |
| `Luke Schoonmaker` | `TE` | `1/2t/12y/0TD` | `1/1t/6y/0TD` | `0t (0 rec)` | `5/6t/48y/0TD` (`5g`) |
| `Jake Ferguson` | `TE` | `DNP (Knee)` | `DNP (Knee)` | `DNP (Knee)` | `19/27t/136y/4TD` (`8g`, **OUT**) |
| `KaVontae Turpin` | `WR` | `1c/9y; 1/3t/10y` | `2c/41y/1TD; 0/1t` | `1c/10y; 1/3t/31y/1TD` | `6c/70y/2TD; 6/14t/80y/1TD` (**OUT**) |

### 2.2 Seattle Seahawks (`SEA`) W8-W12 & Season W1-W12 Boxscore Usage

| Player | Pos | W8 (`CHI 34-17`) / W9 (`ARI 17-3`) | W10 (`@ LV 21-13`) | W11 | W12 (`@ SF 17-20`) | Season W1-W12 Totals |
|---|---|---|---|---|---|---|
| `Sam Darnold` | `QB` | W8: `17/34, 188y, 2TD/1INT; 2c/20y` / W9: `DNP` | `DNP (Lock started)` | `BYE` | `19/27, 211y, 2TD/2INT; 2c/26y` | `146/238, 1689y, 12TD/11INT; 13c/98y` (`8g`) |
| `Zach Charbonnet` | `RB` | W8: `6c/23y; 3/4t/6y` / W9: `16c/77y; 1/2t/9y` | `20c/94y; 0t` | `BYE` | `15c/58y; 3/3t/12y` | `57c/252y/0TD; 7/9t/27y` (`4g`) |
| `Jadarian Price` | `RB` | W8: `10c/29y; 2/4t/8y` / W9: `9c/24y; 4/4t/54y` | `9c/36y/1TD; 1/1t/8y` | `BYE` | `8c/27y; 1/1t/7y` | `64c/235y/1TD; 12/17t/98y` (**OUT - ACL**) |
| `Emanuel Wilson` | `RB` | W8: `0 off (7 ST)` / W9: `DNP` | `DNP` | `BYE` | `Inactive (Coach's Dec.)` | `111c/403y/3TD; 6/9t/65y/1TD` (W1-W7) |
| `Jaxon Smith-Njigba` | `WR` | W8: `6/11t/118y/1TD` / W9: `7/10t/51y` | `8/10t/171y/1TD` | `BYE` | `7/8t/138y/1TD; 0/1 pass` | `86/117t/1345y/11TD` (`11g`) |
| `Cooper Kupp` | `WR` | W8: `1/3t/7y/1TD` / W9: `3/4t/32y` | `1/1t/34y/1TD` | `BYE` | `4/5t/38y/1TD` | `27/40t/310y/4TD` (`11g`, **ACTIVE**) |
| `AJ Barner` | `TE` | W8: `2/5t/23y` / W9: `3c/3y/1TD; 2/4t/7y/1TD` | `3/3t/19y/0TD` | `BYE` | `4/6t/16y/0TD` | `30/47t/245y/1TD; 7c/8y/2TD` (`11g`) |
| `Rashid Shaheed` | `WR` | W8: `0t` / W9: `0t` | `1/2t/8y` (`44%` snaps) | `BYE` | `0/1t/0y` (`96 KR, 45 PR`) | `17/33t/171y/0TD; 4c/39y/1TD` (`9g`) |
| `Tory Horton` | `WR` | W8: `3/6t/26y` / W9: `2/3t/22y` | `0t (18% snaps)` | `BYE` | `DNP` | `10/19t/115y/1TD` (`6g`) |

### 2.3 Key Usage Verification Highlights (Boxscore-Proven)

- **`Zach Charbonnet` Carry Share Progression:**
  - `W8 (CHI @ SEA)`: `6` of `17` RB carries (`35.3%`), `6` of `19` team carries (`31.6%`).
  - `W9 (ARI @ SEA)`: `16` of `25` RB carries (`64.0%`), `16` of `33` team carries (`48.5%`).
  - `W10 (SEA @ LV)`: `20` of `29` RB carries (`69.0%`), `20` of `35` team carries (`57.1%`), `72%` offensive snaps.
  - `W12 (SEA @ SF)`: `15` of `23` RB carries (`65.2%`), `15` of `25` team carries (`60.0%`).
  - **Combined W10+W12:** `35` of `52` RB carries (**`67.3%`**) and `35` of `60` team carries (**`58.3%`**), with `Jadarian Price` (`17` carries across W10+W12) now **OUT** (ACL) and `George Holani` on **IR**.
- **`Rashid Shaheed` Real W10-W12 Usage:** Across W8-W12 (`4` games played + W11 Bye), Shaheed logged **`1` reception on `3` targets for `8` receiving yards** (`0` in W8, `0` in W9, `1/2` for `8` yds in W10, Bye in W11, `0/1` for `0` yds in W12), acting primarily as Seattle's kickoff/punt returner.
- **`Sam Darnold` 2026 Rushing Logs:** Across his last 4 starts (`W6 @ DEN`: `2/19y`, `W7 vs KC`: `2/17y`, `W8 vs CHI`: `2/20y`, `W12 @ SF`: `2/26y`), Darnold rushed for **`17+` yards in 4 straight starts** (`0/4` under `6.5` yds; full-season rushing games: `W3: 1/5y`, `W4: 3/6y`, `W5: 1/5y`, `W6: 2/19y`, `W7: 2/17y`, `W8: 2/20y`, `W12: 2/26y`).

---

## 3. Live Pinnacle Sharp Board vs DraftKings / Underdog / PrizePicks

### 3.1 Main, Half & Quarter Lines (`Pinnacle 1640935540` vs `DraftKings 34118020`)

| Period / Market | Pinnacle Line & Juice | Pinnacle Shin Fair Prob | DraftKings Nash Line & Juice | Stage-5 / Gate R12 Audit |
|---|---|---|---|---|
| **Full Game Spread** | `DAL +7.0 (-111)` / `SEA -7.0 (-101)` | `DAL 0.5118` / `SEA 0.4882` | `DAL +7.0 (-112)` / `SEA -7.0 (-107)` | `ALIGNED` (`DAL -112` slightly worse price than Pin `-111`) |
| **Full Game Moneyline** | `DAL +256` / `SEA -307` | `DAL 0.2633` / `SEA 0.7367` | `DAL +266` / `SEA -329` | `SEA -329` blocked (`STAGE5_HEAVY_ML_BLOCKED` & `R10 <= -250`) |
| **Full Game Total** | `51.5 (O -108 / U -106)` | `O 0.5023` / `U 0.4977` | `51.5 (O -112 / U -107)` | `ALIGNED` (`51.5` consensus) |
| **Full Game Team Totals** | `DAL 22.5 (O -105 / U -111)` / `SEA 29.5 (O -124 / U +106)` | `DAL O 0.4931` / `SEA O 0.5341` | `DAL TD 2.5 (-105/-125)` / `SEA TD 3.5 (-110/-120)` | No team-total points O/U on DK Nash |
| **1H Spread** | `DAL +4.0 (-104)` / `SEA -4.0 (-108)` | `DAL 0.4953` / `SEA 0.5047` | **`DAL +3.5 (+102)` / `SEA -3.5 (-123)`** | **`DAL 1H +3.5` FLAGGED `R12_WORSE_THAN_PINNACLE_LINE`** (`3.5 < 4.0`) |
| **1H Moneyline** | `DAL +196` / `SEA -227` | `DAL 0.3218` / `SEA 0.6782` | `DAL +198` / `SEA -245` | `SEA 1H -245` blocked (`STAGE5_HEAVY_ML_BLOCKED`) |
| **1H Total** | `26.5 (O -112 / U -102)` | `O 0.5117` / `U 0.4883` | `26.5 (O -109 / U -110)` | `ALIGNED` (`26.5`) |
| **1H Team Totals** | `DAL 10.5 (+117/-134)` / `SEA 14.5 (+105/-121)` | `DAL O 0.4441` / `SEA O 0.4701` | `DAL 10.5 (+110/-145)` / `SEA 14.5 (-110/-115)` | `ALIGNED` |
| **1Q Spread** | `DAL +0.5 (-114)` / `SEA -0.5 (-101)` | `DAL 0.5151` / `SEA 0.4849` | `DAL +0.5 (-114)` / `SEA -0.5 (-106)` | **CUT** (`STAGE5_BANNED_MARKET:1Q_SPREAD`) |
| **1Q Total** | `10.0 (O -105 / U -111)` | `O 0.4931` / `U 0.5069` | `9.5 (O -155 / U +128)` | **CUT** (`STAGE5_BANNED_MARKET:1Q_TOTAL`) |
| **`1Q BTTS` (Both Score 1Q)** | `N/A` (Not offered on Pinnacle) | `N/A` | `Yes -120 / No -105` (`Shin 0.5166 / 0.4834`) | **CUT** (`STAGE5_BANNED_MARKET:1Q_BTTS`) |

### 3.2 All 42 Open 2-Sided Pinnacle Player Props vs DraftKings, PrizePicks & Underdog

| Player | Stat | Pinnacle Line (O/U Odds) | Pin Shin Fair (`p_O` / `p_U`) | DraftKings Line (O/U) | PrizePicks (`standard`) | Underdog v2 (`1.0x` or `MULT`) |
|---|---|---|---|---|---|---|
| `Dak Prescott` | `pass_yds` | `255.5` (`-112/-112`) | `0.5000 / 0.5000` | `252.5` (`-112/-112`) | `255.5` | `257.5` (`1.0x`) |
| `Dak Prescott` | `pass_att` | `37.5` (`-100/-125`) | `0.4722 / 0.5278` | `37.5` (`-116/-110`) | `37.0` | `37.5` (`hi=1.04/lo=0.95`) |
| `Dak Prescott` | `pass_comp` | `23.5` (`+102/-129`) | `0.4659 / 0.5341` | `22.5` (`-130/+102`) | `23.0` | `22.5` (`1.0x`) |
| `Dak Prescott` | `pass_tds` | `1.5` (`+102/-129`) | `0.4659 / 0.5341` | `1.5` (`-103/-124`) | `1.5` | `1.5` (`hi=1.04/lo=0.91`) |
| `Dak Prescott` | `interceptions` | `0.5` (`-155/+123`) | `0.5797 / 0.4203` | `0.5` (`-147/+115`) | `N/A` | `0.5` (`hi=0.86/lo=1.11`) |
| `Dak Prescott` | `rush_yds` | `7.5` (`-122/-103`) | `0.5211 / 0.4789` | `7.5` (`-121/-104`) | `7.5` | `7.5` (`1.0x`) |
| `Sam Darnold` | `pass_yds` | `245.5` (`-113/-111`) | `0.5022 / 0.4978` | `245.5` (`-111/-113`) | `245.5` | `245.5` (`1.0x`) |
| `Sam Darnold` | `pass_att` | `30.5` (`+101/-127`) | `0.4690 / 0.5310` | `30.5` (`-112/-114`) | `30.5` | `30.5` (`1.0x`) |
| `Sam Darnold` | `pass_comp` | `20.5` (`-112/-112`) | `0.5000 / 0.5000` | `20.5` (`-120/-106`) | `20.5` | `20.5` (`1.0x`) |
| `Sam Darnold` | `pass_tds` | `2.5` (`+157/-201`) | `0.3607 / 0.6393` | `1.5` (`-221/+171`) | `2.0` | `2.5` (`hi=1.21/lo=0.74`) |
| `Sam Darnold` | `interceptions` | `0.5` (`-122/-103`) | `0.5211 / 0.4789` | `0.5` (`-123/-103`) | `N/A` | `0.5` (`1.0x`) |
| **`Sam Darnold`** | **`rush_yds`** | **`5.5` (`-119/-105`)** | **`0.5156 / 0.4844`** | **`6.5` (`-111/-113`)** | **`5.5`** | **`5.5` (`1.0x`)** |
| `Zach Charbonnet` | `rush_yds` | `79.5` (`-114/-114`) | `0.5000 / 0.5000` | `79.5` (`-114/-110`) | `77.5` | `79.5` (`1.0x`) |
| `Zach Charbonnet` | `rush_att` | `19.5` (`-104/-120`) | `0.4822 / 0.5178` | `19.5` (`-102/-125`) | `19.0` | `19.5` (`hi=1.04/lo=0.95`) |
| `Zach Charbonnet` | `rec_yds` | `12.5` (`-112/-112`) | `0.5000 / 0.5000` | `12.5` (`-117/-107`) | `12.5` | `12.5` (`1.0x`) |
| `Zach Charbonnet` | `receptions` | `1.5` (`-169/+134`) | `0.6005 / 0.3995` | `1.5` (`-181/+141`) | `N/A` | `1.5` (`hi=0.79/lo=1.07`) |
| `Zach Charbonnet` | `touchdowns` | `0.5` (`-189/+148`) | `0.6254 / 0.3746` | `N/A` (1-sided) | `N/A` | `2.5` (`hi=8.0/lo=None`) |
| `Emanuel Wilson` | `rush_yds` | `19.5` (`-112/-112`) | `0.5000 / 0.5000` | `19.5` (`-110/-114`) | `19.5` | `19.5` (`1.0x`) |
| `Javonte Williams` | `rush_yds` | `57.5` (`-104/-121`) | `0.4811 / 0.5189` | `57.5` (`-113/-111`) | `57.5` | `57.5` (`1.0x`) |
| `Javonte Williams` | `rush_att` | `16.5` (`-128/+102`) | `0.5332 / 0.4668` | `16.5` (`-115/-111`) | `16.5` | `16.5` (`1.0x`) |
| `Javonte Williams` | `rec_yds` | `10.5` (`-112/-112`) | `0.5000 / 0.5000` | `10.5` (`-118/-106`) | `10.5` | `10.5` (`1.0x`) |
| `Javonte Williams` | `receptions` | `2.5` (`+108/-136`) | `0.4522 / 0.5478` | `2.5` (`+102/-129`) | `N/A` | `2.5` (`hi=1.09/lo=0.88`) |
| `Javonte Williams` | `touchdowns` | `0.5` (`-129/+102`) | `0.5341 / 0.4659` | `N/A` (1-sided) | `N/A` | `0.5` (`hi=0.87/lo=1.10`) |
| `Jaxon Smith-Njigba` | `rec_yds` | `113.5` (`-116/-108`) | `0.5089 / 0.4911` | `112.5` (`-113/-111`) | `113.5` | `113.5` (`1.0x`) |
| `Jaxon Smith-Njigba` | `receptions` | `7.5` (`-127/+101`) | `0.5310 / 0.4690` | `7.5` (`-145/+113`) | `8.0` | `7.5` (`hi=0.91/lo=1.04`) |
| `Jaxon Smith-Njigba` | `touchdowns` | `0.5` (`-186/+146`) | `0.6219 / 0.3781` | `N/A` (1-sided) | `N/A` | `0.5` (`hi=0.81/lo=1.04`) |
| `AJ Barner` | `rec_yds` | `24.5` (`-115/-109`) | `0.5067 / 0.4933` | `25.5` (`-111/-113`) | `25.5` | `24.5` (`1.0x`) |
| `AJ Barner` | `receptions` | `2.5` (`-174/+137`) | `0.6065 / 0.3935` | `2.5` (`-173/+135`) | `3.0` | `2.5` (`hi=0.80/lo=1.16`) |
| `AJ Barner` | `touchdowns` | `0.5` (`+219/-289`) | `0.2853 / 0.7147` | `N/A` (1-sided) | `N/A` | `0.5` (`hi=1.40/lo=None`) |
| `Tory Horton` | `rec_yds` | `3.5` (`-112/-112`) | `0.5000 / 0.5000` | `2.5` (`-114/-110`) | `3.5` | `3.5` (`1.0x`) |
| `CeeDee Lamb` | `rec_yds` | `82.5` (`-111/-113`) | `0.4978 / 0.5022` | `84.5` (`-111/-114`) | `82.5` | `82.5` (`1.0x`) |
| `CeeDee Lamb` | `receptions` | `7.5` (`+106/-133`) | `0.4573 / 0.5427` | `7.5` (`+105/-134`) | `7.0` | `7.5` (`hi=1.10/lo=0.87`) |
| `CeeDee Lamb` | `touchdowns` | `0.5` (`+107/-135`) | `0.4543 / 0.5457` | `N/A` (1-sided) | `N/A` | `0.5` (`hi=1.10/lo=0.85`) |
| `George Pickens` | `rec_yds` | `63.5` (`-112/-112`) | `0.5000 / 0.5000` | `61.5` (`-114/-110`) | `63.5` | `63.5` (`1.0x`) |
| `George Pickens` | `receptions` | `5.5` (`+125/-158`) | `0.4160 / 0.5840` | `5.5` (`+119/-152`) | `5.0` | `5.5` (`hi=1.14/lo=0.82`) |
| `George Pickens` | `touchdowns` | `0.5` (`+173/-224`) | `0.3375 / 0.6625` | `N/A` (1-sided) | `N/A` | `0.5` (`hi=1.12/lo=0.76`) |
| `Ryan Flournoy` | `rec_yds` | `25.5` (`-109/-115`) | `0.4933 / 0.5067` | `24.5` (`-115/-109`) | `25.5` | `25.5` (`1.0x`) |
| `Ryan Flournoy` | `receptions` | `2.5` (`-102/-123`) | `0.4767 / 0.5233` | `2.5` (`-102/-125`) | `2.5` | `2.5` (`hi=1.08/lo=0.89`) |
| `Brevyn Spann-Ford` | `rec_yds` | `12.5` (`-112/-112`) | `0.5000 / 0.5000` | `13.5` (`-109/-115`) | `13.5` | `12.5` (`1.0x`) |
| `Brevyn Spann-Ford` | `receptions` | `1.5` (`-182/+143`) | `0.6169 / 0.3831` | `1.5` (`-182/+142`) | `N/A` | `1.5` (`hi=0.78/lo=1.07`) |
| `Brandon Aubrey` | `fg_made` | `1.5` (`-131/+104`) | `0.5385 / 0.4615` | `1.5` (`-137/+107`) | `N/A` | `1.5` (`hi=0.89/lo=1.08`) |
| `Jason Myers` | `fg_made` | `1.5` (`-180/+142`) | `0.6148 / 0.3852` | `1.5` (`-179/+139`) | `N/A` | `1.5` (`hi=0.80/lo=1.06`) |

### 3.3 Explicit Audit of Spotlight Markets (`Sam Darnold Rush Yds`, `DAL 1H +3.5`, `1Q BTTS`, Combo Props)

1. **`Sam Darnold` Rush Yds `UNDER 6.5` (`-113` DK) vs Pinnacle `5.5` (`-119/-105`) - `PASS`:**
   - **Live Lines:** DraftKings hangs `6.5 (Over -111 / Under -113; Shin fair 0.4978 / 0.5022; -113 implied breakeven = 0.5305)`. Pinnacle hangs `5.5 (Over -119 / Under -105; Shin fair p_over=0.5156 / p_under=0.4844)`. PrizePicks (`5.5`) and Underdog (`5.5`, `1.0x`) sit at Pinnacle's number.
   - **Why It Does NOT Qualify:** Even though DK gives `+1.0` yd above Pinnacle `5.5`, Pinnacle is juiced Over (`p_under=0.4844`). Running `estimate_calibrated_line_gap_prob(p_ref_side=0.4844, ref_line=5.5, app_line=6.5, side="UNDER", stat_key="rush_yds")` yields `cal_p_under = 0.5201` (`edge = -0.0104` vs `-113` breakeven `0.5305`), failing `check_stage5_banned_market_and_pinnacle_benchmark` (`STAGE5_EDGE_BELOW_MIN`). On top of negative sharp EV, Darnold logged `19, 17, 20, 26` rushing yards across his last 4 starts (`0/4` under `6.5`), and `Abraham Lucas` (`OT`) + `Anthony Bradford` (`G`) are both **OUT**, increasing scramble pressure against DAL.
2. **`DAL 1H +3.5` (`+102` DK) vs Pinnacle `1H +4.0` (`-104`) - `BLOCKED (R12)`:**
   - Calling `check_stage5_banned_market_and_pinnacle_benchmark(market="1H_SPREAD", side="AWAY", ..., book_line=3.5, pinnacle_line=4.0)` returns `(False, "R12_WORSE_THAN_PINNACLE_LINE")`. Taking `+3.5` gives up half a point inside a key margin relative to sharp Pinnacle `+4.0`.
3. **`1Q BTTS` (`Both Teams to Score - 1st Quarter`, DK `Yes -120 / No -105`) - `CUT (STAGE 5)`:**
   - Calling `check_stage5_banned_market_and_pinnacle_benchmark(market="1Q_BTTS", ...)` returns `(False, "STAGE5_BANNED_MARKET:1Q_BTTS")`. All `1Q` period markets are banned at Stage 5 until multi-week OOS proof.
4. **Combo Props (`Passing + Rushing Yards`, `Rush + Rec Yards`) - `R11` NAIVE-SUM GUARDRAIL:**
   - Live combo lines (`Zach Charbonnet Rush+Rec 97.5` DK/PP vs `96.5` UD; `Javonte Williams Rush+Rec 73.5` DK/PP vs `72.5` UD; `Dak Prescott Pass+Rush 263.5` DK vs `264.5` PP/UD; `Sam Darnold Pass+Rush 255.5` DK/UD vs `251.5` PP) sit `0.5` to `5.5` yards above the sum of Pinnacle's component medians (`79.5+12.5=92.0`, `57.5+10.5=68.0`, `255.5+7.5=263.0`, `245.5+5.5=251.0`). Because right-skewed component distributions satisfy `median(X+Y) > median(X) + median(Y)`, `reject_naive_combo_median_sum` returns `(False, "R11_NAIVE_COMBO_MEDIAN_SUM_FORBIDDEN")` whenever `"summed_medians"` / `"pinnacle_summed_medians"` / `"naive_sum"` is passed as benchmark.

---

## 4. Engine A (`+EV` Pick'em Legs) vs Engine B (Sniper 5 `<= 1` Play/Game Rule)

### 4.1 Engine A (`+EV` Pick'em Scanner Audit)

- **Scope Checked:** All `108` PrizePicks `standard` DAL/SEA projections (`29` matched directly to open 2-sided Pinnacle props), all `97` Underdog v2 `1.0x` DAL/SEA lines (`21` matched directly to Pinnacle), and `15` Underdog `MULT` asymmetric markets matched to Pinnacle.
- **Breakeven Law:** PrizePicks 5-flex breakeven is `54.25%` (`6`-flex `54.21%`); Engine A requires `>= +3.0%` EV (`p >= 0.5588` on 5-flex). Underdog `1.0x` standard 3-pick (`6x`) breakeven is `55.03%`.
- **Top Matched DAL/SEA Pick'em Candidates (All Negative EV at Snapshot `2026-12-07T00:55:16Z`):**
  1. `Javonte Williams` `rush_att` `OVER 16.5` (PP `standard` & UD `1.0x` vs Pin `16.5 -128/+102`): `p_fair_over = 0.5332` -> `-0.93pp` vs `54.25%` (`-1.71%` EV).
  2. `Jaxon Smith-Njigba` `receptions` `UNDER 8.0` (PP `standard` vs Pin `7.5 -127/+101`): `cal_p = 0.5310` -> `-1.15pp` vs `54.25%` (`-2.12%` EV).
  3. `Sam Darnold` `pass_att` `UNDER 30.5` (PP `standard` & UD `1.0x` vs Pin `30.5 +101/-127`): `p_fair_under = 0.5310` -> `-1.15pp` vs `54.25%` (`-2.12%` EV; `Pass Att` also banned under Stage 5).
  4. `Brevyn Spann-Ford` `rec_yds` `UNDER 13.5` (PP `standard` vs Pin `12.5 -112/-112`): `cal_p = 0.5309` -> `-1.16pp` vs `54.25%` (`-2.14%` EV).
  5. `Dak Prescott` `pass_tds` `UNDER 1.5` (PP `standard` vs Pin `1.5 +102/-129`): `cal_p = 0.5273` -> `-1.52pp` vs `54.25%` (`-2.80%` EV).
  6. `CeeDee Lamb` `receptions` `OVER 7.0` (PP `standard` vs Pin `7.5 +106/-133`): `cal_p = 0.5249` -> `-1.76pp` vs `54.25%` (`-3.24%` EV).
  7. `Zach Charbonnet` `rush_yds` `OVER 77.5` (PP `standard` vs Pin `79.5 -114/-114`): `cal_p = 0.5245` -> `-1.80pp` vs `54.25%` (`-3.32%` EV).
  8. `Underdog MULT` legs (`15` matched markets): Best is `Ryan Flournoy receptions HIGHER 2.5 (1.08x)` at `p_fair=0.4767` vs `50.86%` (`-3.19pp`).
- **Engine A Verdict:** **`0` qualifying `+3.0%` EV legs on `DAL @ SEA` right now -> `PASS / MONITOR FOR LINE DRIFT`.**

### 4.2 Engine B (Sniper 5 `<= 1` Play/Game Law & Stage-5 Conjunction Gate)

- **Hard Rules Active (`check_stage5_banned_market_and_pinnacle_benchmark`):**
  - Strictly `<= 1` official Sniper 5 play per game (`3-8` max/week). Currently `data/published/active_sniper_card.json` holds `7` Sunday plays and `0` MNF `DAL @ SEA` plays (`1` slot remaining if an MNF play legitimately clears all 5 gates after T-90m verification; never force a placeholder).
  - Banned at Stage 5: `1Q` periods (`1Q_BTTS`, `1Q_SPREAD`, `1Q_TOTAL`, `1Q_TEAM_TOTAL`), `Pass Attempts`, `Passing Yards`, `Field Goals Made`, un-catalyzed `TOTAL UNDER`, `MONEYLINE < -175` (`SEA -329` / `SEA 1H -245`), any `edge > +12.0%` (`PASS_MODEL_DIVERGENCE_AUDIT`), any `edge < +3.5%`, any `p_low_90 < market_breakeven + 0.015`, and any `SPREAD` / `1H_SPREAD` worse than Pinnacle (`DAL 1H +3.5 < +4.0`).
- **Engine B Verdict:** **`PASS / PENDING T-90M INACTIVES & FULL STAGE 3-4 SIMULATION`** (zero edge clears Stage 5 against Pinnacle at `2026-12-07T00:56Z`; if post-T-90m news opens a single legitimate `+3.5%..+12.0%` play, at most `1` selection may enter).

---

## 5. Exact Monday T-90m (`6:45 PM ET` / `3:45 PM PT`) Pre-Lock Re-Check Checklist

Run this exact checklist at `2026-12-07T23:45:00Z` (`6:45 PM ET` / `3:45 PM PT`, 90 minutes before kickoff):

1. **NFL Official Pregame Inactives (`https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=401873108`):**
   - Check **`Tyler Booker` (`DAL` G, `Questionable` - Left Ankle Sprain)**: confirm active vs inactive (alongside `T.J. Bass` Out) for Dak Prescott pass-pro and Javonte Williams run blocking.
   - Check **`Malachi Lawrence` (`DAL` LB, `IR-R` / Questionable comment)**: confirm activation status.
   - Check **`Emanuel Wilson` (`SEA` RB, `Active` after W12 healthy scratch)**: confirm active vs inactive! With `Jadarian Price` Out (ACL) and `George Holani` on IR, if Wilson is inactive again, `Velus Jones Jr.` is sole RB2 behind `Zach Charbonnet` and any `Emanuel Wilson 19.5 rush_yds` line scratches/voids.
   - Confirm **`Cooper Kupp` (`SEA` WR, `Active`)**, **`Jaxon Smith-Njigba`**, **`CeeDee Lamb`**, and **`George Pickens`** have zero surprise late designations; check **`Rashid Shaheed` vs `Tory Horton`** pregame beat notes.
2. **Open-Meteo Lumen Field Weather Refresh (`47.5952, -122.3316`):**
   - Re-verify `17:00-20:30 PT` wind gusts (`28.6-30.9 mph` SSW) and whether `20%-28%` precipitation probability crosses `>= 50%` or `>= 0.05 in` rain (`is_severe_weather` full passing/kicking catalyst).
3. **Live Pinnacle vs DK / PP / UD Re-Scan (`T-90m` & `T-30m`):**
   - Re-pull Pinnacle `1640935540` + `/related`, DraftKings `34118020`, PrizePicks `league_id=9`, and Underdog v2 to catch late injury/weather line lag (`>= +3.0%` EV on Engine A; `<= 1` play on Engine B only if `edge` in `[+3.5%, +12.0%]` and `p_low_90 >= breakeven + 0.015`).
4. **Guardrail Pre-Flight Execution (`R1`, `R9`, `R10`, `R11`, `R12`):**
   - Confirm `overlay_player_rows > 0` on ESPN Week 11-12 overlay (`check_data_freshness` R1).
   - Confirm zero OVER props on missing-Pinnacle players like `Rashid Shaheed` (`check_book_pulled_prop_canary` R9).
   - Confirm `-250` heavy-juice & T-90m unconfirmed-Questionable OVER firewall (`check_t90m_inactive_and_heavy_juice_gate` R10).
   - Confirm zero summed-median benchmarks on `Pass+Rush` / `Rush+Rec` combo props (`reject_naive_combo_median_sum` R11).
   - Confirm zero `1Q` / `Pass Yds` / `Pass Att` / `FG Made` / un-catalyzed `TOTAL UNDER` / `ML < -175` / worse-than-Pinnacle spreads (`check_stage5_banned_market_and_pinnacle_benchmark` R12).
