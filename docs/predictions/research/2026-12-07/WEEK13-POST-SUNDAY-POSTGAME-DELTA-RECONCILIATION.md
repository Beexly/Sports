# Week 13 Post-Sunday Postgame Delta Reconciliation (2026-12-07)

- **Source Workbook:** `gse_2026_nfl_postgame_delta_2026_12_07_post_sunday_week13.xlsx` (`Untitled` sheet, `19` rows)
- **Live Verification Authority:** ESPN 2026 Week 13 Scoreboard (`seasontype=2&week=13`) + ESPN 2026 NFL Standings API + direct HTTP audit of `https://www.galaxysportsedge.com`
- **Coverage:** `13/13` completed Week 13 games (`1` TNF + `12` Sunday) reconciled with **100% score and record match**; `DAL @ SEA` MNF remains `STATUS_SCHEDULED` (`2026-12-08T01:15Z`).

## 1. Completed Week 13 Finals (Reconciled 100% vs ESPN)

| Window | Matchup | Final Score | Key Verified Stats & Standings Swing |
| --- | --- | --- | --- |
| TNF | KC @ LAR | KC 17, LAR 10 | KC improves to 9-3; LAR moves to 7-5 |
| Sun 1:00 PM ET | CIN @ CLE | CIN 10, CLE 27 | Shedeur Sanders 14/21, 209 yds, 2 TD, 0 INT; Burrow 306 yds, 1 INT, 5 sacks (Chase 12-172); CIN 8-4, CLE 7-5 |
| Sun 1:00 PM ET | DET @ ATL | DET 20, ATL 12 | Goff 19/29, 258 yds, 1 TD, 0 INT; Dalton 23/40, 253 yds, 1 TD, 2 INT; DET 9-3, ATL 3-9 |
| Sun 1:00 PM ET | LAC @ TB | LAC 12, TB 20 | Mayfield 19/27, 234 yds, 1 TD, 1 INT; Herbert 17/28, 189 yds, 2 INT; TB 4-8, LAC 1-11 |
| Sun 1:00 PM ET | GB @ NO | GB 33, NO 20 | Love 19/31, 344 yds, 3 TD, 1 INT; Golden 6-136-1; Rattler 114 yds, 2 TD, 1 INT; GB 7-5, NO 3-9 |
| Sun 1:00 PM ET | JAX @ CHI | JAX 9, CHI 27 | CHI 7th straight win (10-2); C. Williams 234 yds, 3 TD, 0 INT (Odunze 5-129-2); Lawrence 3 INT; JAX 8-4 |
| Sun 1:00 PM ET | WAS @ TEN | WAS 20, TEN 27 | Cam Ward 19/25, 285 yds, 2 TD, 0 INT; Mariota 14/24, 240 yds after Daniels (0/4); WAS 5-6-1, TEN 2-10 |
| Sun 1:00 PM ET | SF @ NYG | SF 33, NYG 23 | Purdy 25/34, 308 yds, 4 TD, 0 INT; McCarthy 238 yds, 2 TD, 2 INT; SF 11-1, NYG 7-4-1 |
| Sun 4:05 PM ET | PHI @ ARI | PHI 38, ARI 39 | Kedon Slovis 17/23, 309 yds, 3 TD, 1 INT (91-yd long) tops Joe Milton III (155 yds, 2 TD, 2 INT); ARI 4-9, PHI 4-8 |
| Sun 4:05 PM ET | MIA @ DEN | MIA 10, DEN 41 | Bo Nix 23/27, 258 yds, 3 TD, 0 INT; DEN ties KC at 9-3 in AFC West; MIA 1-11 |
| Sun 4:25 PM ET | BUF @ NE | BUF 24, NE 26 | Tommy DeVito 19/25, 265 yds, 2 TD, 0 INT upsets Josh Allen (217 yds, 2 TD, 1 INT); NE 7-5, BUF 10-2 |
| Sun 4:25 PM ET | CAR @ MIN | CAR 17, MIN 30 | Cousins 28/42, 382 yds, 2 TD, 1 INT; Young 255 yds, 2 TD, 0 INT; MIN 9-3, CAR 6-6 |
| SNF 8:20 PM ET | HOU @ PIT | HOU 10, PIT 13 | Boswell 32-yd GW FG; Rudolph 286 yds, 1 TD, 1 INT; PIT 8-4 takes AFC North #1; HOU 5-7 |

## 2. Post-Sunday 2026 NFL Standings Verified (All 32 Teams via ESPN API)

- **AFC Leaders:** `BUF` `10-2-0` (PF `350`, PA `244`, PD `+106`), `KC` `9-3-0` (PF `298`, PA `186`, PD `+112`, `15.5 PPG`), `DEN` `9-3-0` (PF `282`, PA `247`, PD `+35`), `JAX` `8-4-0` (`+119`), `CIN` `8-4-0` (`+76`), `PIT` `8-4-0` (`+38`), `NE` `7-5-0` (`+6`), `CLE` `7-5-0` (`-18`), `HOU` `5-7-0` (`+37`), `LV` `5-7-0` (`-49`), `NYJ` `4-8-0` (`-46`), `BAL` `4-8-0` (`-55`), `IND` `3-9-0` (`-90`), `TEN` `2-10-0` (`-103`), `LAC` `1-11-0` (`-131`), `MIA` `1-11-0` (`-135`).
- **NFC Leaders:** `SF` `11-1-0` (PF `369`, PA `246`, PD `+123`), `CHI` `10-2-0` (PF `328`, PA `241`, PD `+87`), `DET` `9-3-0` (PF `343`, PA `271`, PD `+72`), `MIN` `9-3-0` (PF `244`, PA `192`, PD `+52`), `NYG` `7-4-1` (`+6`), `LAR` `7-5-0` (`+67`), `GB` `7-5-0` (`+5`), `SEA` `6-5-0` (plays MNF, `17.7 PPG` allowed), `CAR` `6-6-0` (`-10`), `WAS` `5-6-1` (`-22`), `DAL` `5-7-0` (`+24`), `TB` `4-8-0` (`+4`), `PHI` `4-8-0` (`-70`), `ARI` `4-9-0` (`-141`), `NO` `3-9-0` (`-65`), `ATL` `3-9-0` (`-79`).
- **Workbook Leader Figures (Provenance: Workbook Rows 16-17 / PFR references):** Passing yards `Burrow 3,542 (30 TD)`, `Love 3,380 (24 TD)`, `Cousins 3,350 (25 TD)`, `Purdy 120.6 rtg (2,932 yds, 27 TD, 5 INT in 11 G)`; Scoring Defense `KC 15.5 PPG`, `MIN 16.0 PPG`, `SEA 17.7 PPG`, `PIT 18.0 PPG`, `JAX 17.8 PPG`. Notice all `PF/PA/PD/G` figures align 100% with ESPN standings.

## 3. Row 19 Storefront Audit Reconciliation

- **Homepage (`/`):** Already live on Week 13 (`WEEK 13 - TNF KC @ LA - Sun Dec 6 Main Slate - MNF DAL @ SEA`), NOT stuck on `W12 GB @ LAR` (which came only from `public-feed.ts` holiday-slate history and `whop-live-catalog.json` legacy fallback metadata). However, homepage MNF writeup weather showed stale `54.0F, 7.0 mph wind`; updated to Lumen Field conditions (`48-49F, 10-13 mph wind, gusts 29-32 mph`).
- **Stale Public Pages Found & Fixed (`apps/web/lib/nfl-postgame/public-feed.ts`):**
  - `Beexly/gse-public-nfl-feed` `data/2026/latest/master_dataset.json` was still frozen at `2026-11-28T01:20:00Z` (`active_nfl_week: 12`), leaving `/standings` on pre-Week-12 records (`BUF 10-1`, `SF 9-1`, `DEN 8-2`) and `/matchups` missing final scores for all `12` Sunday Week 13 games.
  - Added all `12` Sunday Week 13 finals to `WEEK13_FINAL_RESULTS` and added ESPN-verified `POST_WEEK13_SUNDAY_AFC_ROWS` / `POST_WEEK13_SUNDAY_NFC_ROWS` (`asOf: "2026-12-07T05:20:00Z"`) with automatic upgrade whenever a remote feed `asOf` predates `2026-12-07T05:20:00Z`, while cleanly keeping `DAL @ SEA` unplayed ahead of tonight's MNF kickoff.

## 4. MNF `DAL @ SEA` Situational Framing

- `DAL (5-7)` (#3 scoring offense `375 PF`, #31 scoring defense `351 PA`) visits `SEA (6-5)` (#1 NFC scoring defense `195 PA` / `17.7 PPG` allowed, outdoor Lumen Field `48-49F`, `10-13 mph` wind with `29-32 mph` gusts).
- Win by `SEA` pulls Seattle to `7-5` alongside `LAR (7-5)` and `GB (7-5)` in the NFC Wild Card race.
