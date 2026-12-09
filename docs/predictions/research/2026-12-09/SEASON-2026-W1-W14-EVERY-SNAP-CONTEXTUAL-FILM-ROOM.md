# 2026 NFL Season W1-W13 Every-Game Every-Snap Contextual Film Room

- **Generated (UTC):** `2026-12-09T13:41:07.740941+00:00`
- **Completed Games Analyzed:** `193` (`W1-W10 nflverse = 150`, `W11 ESPN = 13`, `W12 ESPN = 16`, `W13 ESPN completed = 14`)
- **Upcoming Week 13 Game (Excluded Until Final):** `[{'week': 14, 'espn_event_id': '401873109', 'shortName': 'MIN @ NE', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873119', 'shortName': 'KC @ CIN', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873110', 'shortName': 'ATL @ CLE', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873117', 'shortName': 'TEN @ DET', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873111', 'shortName': 'CHI @ MIA', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873112', 'shortName': 'DEN @ NYJ', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873114', 'shortName': 'IND @ PHI', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873113', 'shortName': 'HOU @ WSH', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873115', 'shortName': 'NO @ CAR', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873116', 'shortName': 'TB @ BAL', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873118', 'shortName': 'LAC @ LV', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873120', 'shortName': 'LAR @ SF', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873121', 'shortName': 'NYG @ SEA', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873122', 'shortName': 'BUF @ GB', 'status': 'STATUS_SCHEDULED'}, {'week': 14, 'espn_event_id': '401873123', 'shortName': 'PIT @ JAX', 'status': 'STATUS_SCHEDULED'}]`
- **Total Snaps / Play Rows Audited:** `34033`

## 1. League-Wide Contextual Distortion Totals (W1-W13 Completed Games)

- **Hidden DPI Yards (Zero Receiving Stats Recorded):** `213` flags for `3324` penalty yards
- **Penalty-Wiped Explosives (>=15 yd No Play):** `96` plays wiping `2384` air/rush yards
- **Goal-Line Vulture Rushing TDs (<=5 yd):** `251` TDs
- **Q4 Garbage-Time Scrimmage Mirage (|diff| >= 17):** `1394` scrimmage snaps
- **Short-Field Turnover-Gift TDs (Drive Start <= 35):** `89` TDs
- **4th-Down Failed Conversions:** `246` | **QB Kneels:** `309`

## 2. All 32 Teams: Score-State Pass Rate, Role Shifts (W1-10 -> W11-13) & Hidden Noise

| Team | GP | Scrim Plays | Neutral PR | Lead 7+ PR | Trail 7+ PR | W1-10 PR -> W11-13 PR (Shift) | RZ PR | Wiped Exp Yds | DPI Hidden Yds | Q4 Garb% | Vulture TD |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `ARI` | 13 | 816 | 53.0% | 46.4% | 66.6% | 63.1% -> 49.5% (-13.6%) | 59.0% | 0 | 106 | 9.8% | 2 |
| `ATL` | 12 | 715 | 54.7% | 34.6% | 57.1% | 54.1% -> 53.2% (-0.9%) | 51.4% | 90 | 94 | 11.8% | 8 |
| `BAL` | 12 | 714 | 52.1% | 54.7% | 57.5% | 53.8% -> 54.5% (+0.8%) | 42.6% | 19 | 120 | 4.7% | 12 |
| `BUF` | 12 | 753 | 49.6% | 52.5% | 56.8% | 50.3% -> 52.0% (+1.8%) | 40.7% | 108 | 97 | 1.3% | 20 |
| `CAR` | 12 | 767 | 59.2% | 55.3% | 69.6% | 63.2% -> 59.0% (-4.2%) | 56.9% | 114 | 71 | 9.0% | 10 |
| `CHI` | 12 | 810 | 55.6% | 47.5% | 62.0% | 53.0% -> 57.5% (+4.5%) | 43.5% | 24 | 0 | 3.2% | 15 |
| `CIN` | 12 | 725 | 63.2% | 54.0% | 75.9% | 64.9% -> 65.2% (+0.3%) | 57.3% | 102 | 84 | 3.0% | 7 |
| `CLE` | 12 | 726 | 55.0% | 46.0% | 62.0% | 59.7% -> 55.8% (-4.0%) | 47.1% | 88 | 77 | 7.1% | 4 |
| `DAL` | 13 | 848 | 54.5% | 50.5% | 69.7% | 61.3% -> 50.5% (-10.8%) | 51.8% | 135 | 214 | 4.5% | 12 |
| `DEN` | 12 | 721 | 60.4% | 49.0% | 61.6% | 58.4% -> 53.4% (-5.0%) | 53.4% | 35 | 239 | 4.9% | 11 |
| `DET` | 12 | 767 | 55.9% | 48.4% | 72.3% | 56.2% -> 51.9% (-4.3%) | 49.3% | 69 | 43 | 5.6% | 13 |
| `GB` | 12 | 712 | 62.1% | 57.2% | 78.9% | 65.0% -> 61.2% (-3.9%) | 50.8% | 113 | 163 | 8.6% | 4 |
| `HOU` | 12 | 749 | 62.3% | 48.8% | 66.4% | 61.1% -> 59.4% (-1.7%) | 58.2% | 16 | 161 | 5.1% | 3 |
| `IND` | 12 | 735 | 52.0% | 50.8% | 62.3% | 55.9% -> 52.3% (-3.6%) | 37.0% | 18 | 121 | 4.7% | 11 |
| `JAX` | 12 | 718 | 55.5% | 47.6% | 67.3% | 51.5% -> 66.8% (+15.3%) | 54.1% | 105 | 24 | 3.2% | 9 |
| `KC` | 12 | 731 | 60.2% | 49.5% | 71.0% | 56.8% -> 61.8% (+5.0%) | 55.9% | 46 | 30 | 4.9% | 6 |
| `LAC` | 12 | 726 | 46.1% | 46.3% | 57.2% | 53.2% -> 52.6% (-0.6%) | 48.4% | 23 | 109 | 9.3% | 4 |
| `LAR` | 12 | 787 | 61.0% | 35.8% | 65.6% | 58.3% -> 40.5% (-17.8%) | 51.2% | 83 | 163 | 4.6% | 10 |
| `LV` | 12 | 724 | 56.0% | 40.0% | 69.6% | 61.2% -> 55.2% (-6.0%) | 57.0% | 0 | 130 | 7.1% | 4 |
| `MIA` | 12 | 676 | 53.4% | 42.4% | 58.4% | 53.0% -> 64.7% (+11.6%) | 42.4% | 83 | 65 | 12.4% | 6 |
| `MIN` | 12 | 700 | 54.4% | 53.8% | 65.5% | 55.2% -> 61.9% (+6.7%) | 64.1% | 120 | 57 | 5.5% | 5 |
| `NE` | 12 | 711 | 48.1% | 51.4% | 66.1% | 55.7% -> 50.0% (-5.7%) | 60.4% | 77 | 171 | 9.2% | 6 |
| `NO` | 12 | 795 | 52.6% | 30.0% | 67.2% | 62.0% -> 57.1% (-5.0%) | 51.6% | 18 | 148 | 3.8% | 7 |
| `NYG` | 12 | 751 | 56.4% | 53.8% | 67.8% | 56.7% -> 59.8% (+3.1%) | 48.0% | 60 | 74 | 2.9% | 8 |
| `NYJ` | 12 | 703 | 49.7% | 46.5% | 67.6% | 58.4% -> 41.8% (-16.5%) | 50.0% | 154 | 83 | 4.7% | 4 |
| `PHI` | 12 | 697 | 58.5% | 45.1% | 68.2% | 61.0% -> 58.8% (-2.2%) | 33.3% | 75 | 164 | 4.0% | 8 |
| `PIT` | 12 | 721 | 62.7% | 43.4% | 70.7% | 62.7% -> 55.6% (-7.1%) | 67.3% | 50 | 79 | 9.4% | 2 |
| `SEA` | 12 | 728 | 50.0% | 37.7% | 64.5% | 53.5% -> 43.6% (-9.9%) | 43.8% | 95 | 80 | 4.7% | 8 |
| `SF` | 12 | 704 | 55.3% | 47.8% | 74.0% | 52.3% -> 58.1% (+5.8%) | 50.0% | 37 | 58 | 4.2% | 10 |
| `TB` | 12 | 752 | 48.6% | 28.5% | 62.8% | 48.0% -> 59.7% (+11.7%) | 43.0% | 180 | 97 | 7.6% | 9 |
| `TEN` | 12 | 706 | 51.6% | 47.1% | 62.9% | 59.5% -> 50.2% (-9.3%) | 44.4% | 76 | 151 | 12.5% | 7 |
| `WAS` | 12 | 728 | 54.6% | 50.0% | 60.9% | 57.4% -> 57.0% (-0.4%) | 48.9% | 171 | 51 | 3.2% | 6 |

## 3. Tonight's MNF Context: DAL vs SEA Full-Season Situational Snap Profile (W1-W12 Read-Only)

### DAL (13 completed games, 848 scrimmage plays)
- **Score-State Split:** Neutral pass rate `54.5%` vs Leading 7+ `50.5%` vs Trailing 7+ `69.7%` (W1-10 `61.3%` -> W11-12 `50.5%`, shift `-10.8%`).
- **Red-Zone & Goal-Line:** `164` RZ snaps (`51.8%` pass), `80` GL snaps (`<=10y`), `12` vulture TDs (`<=5y`).
- **Hidden Signal / Boxscore Noise:** `14` DPI flags (`214` yds), `6` wiped explosives (`135` yds), `5` short-field gift TDs, `4.5%` Q4 garbage-time yardage share, `7` 4th-down fails.

### SEA (12 completed games, 728 scrimmage plays)
- **Score-State Split:** Neutral pass rate `50.0%` vs Leading 7+ `37.7%` vs Trailing 7+ `64.5%` (W1-10 `53.5%` -> W11-12 `43.6%`, shift `-9.9%`).
- **Red-Zone & Goal-Line:** `112` RZ snaps (`43.8%` pass), `61` GL snaps (`<=10y`), `8` vulture TDs (`<=5y`).
- **Hidden Signal / Boxscore Noise:** `5` DPI flags (`80` yds), `4` wiped explosives (`95` yds), `7` short-field gift TDs, `4.7%` Q4 garbage-time yardage share, `6` 4th-down fails.

## 4. Week 11-13 All 42 Completed Games: Key Snap-By-Snap Context & Inflections

| Wk | Matchup | Score | Snaps | Wiped Exp (Yds) | DPI (Yds) | Vulture TDs | Q4 Garb Snaps | Short-Field TDs | 4th Fails |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| W11 | `ARI @ KC` | `7-34` | 172 | 0 (0y) | 0 (0y) | 1 | 27 | 0 | 2 |
| W11 | `BAL @ CAR` | `33-35` | 193 | 0 (0y) | 1 (9y) | 1 | 0 | 1 | 0 |
| W11 | `CIN @ WAS` | `20-22` | 181 | 0 (0y) | 2 (14y) | 1 | 0 | 0 | 1 |
| W11 | `IND @ HOU` | `3-26` | 159 | 0 (0y) | 0 (0y) | 0 | 26 | 0 | 2 |
| W11 | `JAX @ NYG` | `18-23` | 197 | 2 (44y) | 1 (37y) | 1 | 0 | 0 | 1 |
| W11 | `LV @ DEN` | `24-38` | 199 | 0 (0y) | 1 (3y) | 2 | 0 | 0 | 3 |
| W11 | `MIA @ BUF` | `9-26` | 187 | 0 (0y) | 1 (3y) | 1 | 11 | 0 | 2 |
| W11 | `MIN @ SF` | `10-35` | 167 | 0 (0y) | 0 (0y) | 0 | 28 | 0 | 2 |
| W11 | `NO @ CHI` | `13-21` | 178 | 0 (0y) | 0 (0y) | 0 | 0 | 0 | 2 |
| W11 | `NYJ @ LAC` | `27-24` | 165 | 0 (0y) | 0 (0y) | 0 | 0 | 0 | 0 |
| W11 | `PIT @ PHI` | `16-19` | 181 | 0 (0y) | 0 (0y) | 0 | 0 | 0 | 1 |
| W11 | `TB @ DET` | `21-31` | 176 | 1 (80y) | 2 (31y) | 3 | 6 | 1 | 2 |
| W11 | `TEN @ DAL` | `30-51` | 181 | 0 (0y) | 1 (38y) | 2 | 35 | 1 | 0 |
| W12 | `ATL @ MIN` | `14-28` | 174 | 1 (19y) | 2 (15y) | 3 | 0 | 2 | 3 |
| W12 | `BAL @ HOU` | `23-26` | 202 | 0 (0y) | 0 (0y) | 1 | 0 | 0 | 1 |
| W12 | `CAR @ TB` | `38-20` | 183 | 0 (0y) | 1 (8y) | 3 | 31 | 1 | 0 |
| W12 | `CHI @ DET` | `39-35` | 202 | 0 (0y) | 1 (5y) | 4 | 0 | 0 | 2 |
| W12 | `DEN @ PIT` | `5-27` | 170 | 0 (0y) | 0 (0y) | 0 | 28 | 0 | 1 |
| W12 | `GB @ LAR` | `13-26` | 179 | 1 (25y) | 1 (37y) | 1 | 0 | 0 | 0 |
| W12 | `KC @ BUF` | `10-13` | 173 | 1 (16y) | 0 (0y) | 3 | 0 | 0 | 0 |
| W12 | `LV @ CLE` | `16-13` | 179 | 1 (22y) | 0 (0y) | 0 | 0 | 1 | 1 |
| W12 | `NE @ LAC` | `35-10` | 185 | 1 (23y) | 2 (11y) | 2 | 33 | 2 | 2 |
| W12 | `NO @ CIN` | `9-19` | 182 | 1 (26y) | 4 (67y) | 1 | 0 | 0 | 5 |
| W12 | `NYG @ IND` | `34-30` | 178 | 0 (0y) | 2 (21y) | 2 | 0 | 2 | 1 |
| W12 | `NYJ @ MIA` | `23-12` | 190 | 1 (16y) | 1 (6y) | 1 | 14 | 1 | 1 |
| W12 | `PHI @ DAL` | `39-38` | 195 | 0 (0y) | 5 (72y) | 1 | 0 | 0 | 2 |
| W12 | `SEA @ SF` | `17-20` | 190 | 1 (16y) | 1 (13y) | 0 | 0 | 1 | 1 |
| W12 | `TEN @ JAX` | `20-37` | 179 | 0 (0y) | 1 (5y) | 4 | 11 | 1 | 4 |
| W12 | `WAS @ ARI` | `27-17` | 178 | 0 (0y) | 0 (0y) | 2 | 14 | 0 | 0 |
| W13 | `BUF @ NE` | `24-26` | 179 | 1 (41y) | 1 (7y) | 1 | 0 | 0 | 2 |
| W13 | `CAR @ MIN` | `17-30` | 186 | 0 (0y) | 0 (0y) | 1 | 14 | 0 | 1 |
| W13 | `CIN @ CLE` | `10-27` | 188 | 0 (0y) | 1 (3y) | 1 | 6 | 1 | 0 |
| W13 | `DAL @ SEA` | `10-36` | 167 | 0 (0y) | 0 (0y) | 4 | 28 | 2 | 0 |
| W13 | `DET @ ATL` | `20-12` | 190 | 0 (0y) | 1 (9y) | 1 | 0 | 0 | 1 |
| W13 | `GB @ NO` | `33-20` | 194 | 0 (0y) | 1 (21y) | 0 | 0 | 1 | 1 |
| W13 | `HOU @ PIT` | `10-13` | 172 | 0 (0y) | 0 (0y) | 0 | 0 | 0 | 1 |
| W13 | `JAX @ CHI` | `9-27` | 188 | 0 (0y) | 0 (0y) | 0 | 4 | 1 | 2 |
| W13 | `KC @ LAR` | `17-10` | 177 | 0 (0y) | 2 (43y) | 0 | 0 | 0 | 1 |
| W13 | `LAC @ TB` | `12-20` | 167 | 0 (0y) | 0 (0y) | 2 | 0 | 0 | 0 |
| W13 | `MIA @ DEN` | `10-41` | 170 | 0 (0y) | 3 (61y) | 2 | 30 | 0 | 1 |
| W13 | `PHI @ ARI` | `38-39` | 177 | 0 (0y) | 0 (0y) | 1 | 0 | 1 | 0 |
| W13 | `SF @ NYG` | `33-23` | 181 | 1 (16y) | 3 (60y) | 1 | 0 | 1 | 1 |
| W13 | `WAS @ TEN` | `20-27` | 176 | 0 (0y) | 0 (0y) | 2 | 0 | 0 | 0 |
