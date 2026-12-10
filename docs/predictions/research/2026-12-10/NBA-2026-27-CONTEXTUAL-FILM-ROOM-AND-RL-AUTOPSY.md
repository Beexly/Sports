# NBA 2026-27 Every-Game Contextual Film Room, Cadence & RL Autopsy

- **Generated (UTC):** `2026-12-10T13:41:34.515405+00:00`
- **As-Of Date:** `2026-12-10`
- **Completed Games Analyzed:** `342` (`lake=311`, `espn_recent=31`)
- **Total Play-By-Play Rows Audited:** `169215`
- **Model Readiness Gate:** `TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING` (`publish_official_picks_allowed=False`, `live_487_paper_n=0`)

## 1. Contextual Distortion & Rotation-Shock Summary

- **Blowout Games (|Margin| >= 18 or >= 20 Q4 Garbage Plays):** `141` (`41.2%` of all games, `12468` garbage-time plays)
- **Clutch Games (Q4 <= 5:00 & |Diff| <= 5 or OT):** `165` (`48.2%`, `OT games=14`, `6907` clutch plays)
- **Early Foul-Trouble Starter Hooks (2+ PF Q1 or 3+ PF 1H):** `619` starter games
- **Technical / Flagrant Free-Throw Distortions:** `852` plays

## 2. Empirical RL Calibration Signals (Why NBA Props Win or Lose)

| Contextual Bucket | Sample N | Avg Starter Min | Avg Starter PTS | RL Delta vs Clean Normal |
|---|---:|---:|---:|---|
| Clean Normal Games | 1635 | 31.73 | 16.13 | Baseline |
| Blowout Games (Q4 Bench Clear) | 1155 | 28.35 | 14.85 | -3.38 min / -1.28 pts (mult 0.893) |
| Early Foul Trouble (2PF Q1 / 3PF 1H) | 619 | 28.43 | 14.47 | -3.30 min / -1.66 pts |

### Cadence Timing Splits (Schedule Fatigue)
- **Rested Team Games (`rest >= 2d`):** `572` games -> `111.28` team PPG
- **Back-to-Back (`B2B`) Team Games:** `112` games -> `111.98` team PPG (`delta=+0.70` pts)
- **High-Altitude Away (`@DEN/@UTA`):** `22` games -> `115.23` team PPG (`delta=+3.94` pts)

## 3. All Teams Situational Profile (2026-27 Season)

| Team | GP | Avg PTS | Allowed | B2B GP | B2B PPG | Rested PPG | Blowout Rate | Avg Q4 Garb Plays |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ATL` | 23 | 113.6 | 111.3 | 4 | 117.8 | 112.7 | 30.4% | 24.0 |
| `BKN` | 22 | 109.1 | 115.8 | 4 | 102.5 | 110.6 | 45.5% | 50.9 |
| `BOS` | 24 | 111.1 | 102.4 | 6 | 105.5 | 113.0 | 41.7% | 41.0 |
| `CHA` | 21 | 101.6 | 109.1 | 2 | 109.5 | 100.7 | 28.6% | 27.7 |
| `CHI` | 22 | 113.3 | 120.2 | 3 | 118.3 | 112.5 | 40.9% | 43.3 |
| `CLE` | 23 | 112.7 | 113.2 | 3 | 111.7 | 112.8 | 47.8% | 31.3 |
| `DAL` | 22 | 111.1 | 112.0 | 4 | 110.2 | 111.3 | 63.6% | 51.5 |
| `DEN` | 21 | 114.2 | 114.5 | 1 | 99.0 | 115.0 | 23.8% | 22.2 |
| `DET` | 22 | 110.1 | 105.0 | 4 | 113.2 | 109.4 | 40.9% | 32.2 |
| `GS` | 22 | 110.1 | 111.1 | 3 | 111.7 | 109.8 | 54.5% | 46.7 |
| `HOU` | 23 | 118.2 | 108.7 | 4 | 117.2 | 118.4 | 52.2% | 46.7 |
| `IND` | 23 | 113.3 | 114.7 | 5 | 113.0 | 113.4 | 30.4% | 33.9 |
| `LAC` | 22 | 108.6 | 114.0 | 2 | 120.0 | 107.5 | 40.9% | 30.0 |
| `LAL` | 23 | 114.1 | 108.6 | 5 | 113.4 | 114.3 | 34.8% | 30.4 |
| `MEM` | 25 | 112.8 | 106.3 | 4 | 113.5 | 112.7 | 52.0% | 46.2 |
| `MIA` | 22 | 117.7 | 117.5 | 3 | 114.0 | 118.3 | 50.0% | 48.9 |
| `MIL` | 24 | 107.6 | 116.4 | 4 | 109.8 | 107.2 | 33.3% | 34.7 |
| `MIN` | 24 | 113.6 | 104.3 | 4 | 115.8 | 113.2 | 41.7% | 42.0 |
| `NO` | 24 | 113.0 | 119.2 | 6 | 110.2 | 113.9 | 37.5% | 34.2 |
| `NY` | 23 | 108.8 | 105.7 | 4 | 113.0 | 108.0 | 26.1% | 21.4 |
| `OKC` | 23 | 111.4 | 109.3 | 4 | 116.8 | 110.3 | 39.1% | 32.1 |
| `ORL` | 21 | 107.5 | 109.3 | 3 | 107.3 | 107.5 | 38.1% | 33.9 |
| `PHI` | 24 | 112.5 | 111.2 | 5 | 109.8 | 113.2 | 29.2% | 29.4 |
| `PHX` | 22 | 110.8 | 112.9 | 4 | 119.8 | 108.8 | 50.0% | 40.3 |
| `POR` | 23 | 114.0 | 108.5 | 3 | 108.7 | 114.8 | 43.5% | 33.1 |
| `SA` | 25 | 117.0 | 106.4 | 4 | 122.2 | 116.0 | 44.0% | 42.2 |
| `SAC` | 22 | 104.8 | 117.8 | 2 | 101.0 | 105.2 | 59.1% | 46.0 |
| `TOR` | 22 | 110.5 | 110.3 | 4 | 111.2 | 110.4 | 31.8% | 34.2 |
| `UTAH` | 24 | 109.0 | 113.6 | 4 | 104.0 | 110.0 | 45.8% | 29.0 |
| `WSH` | 23 | 108.1 | 114.4 | 4 | 111.0 | 107.5 | 39.1% | 33.7 |

## 4. Most Recent Completed NBA Games (Contextual Log)

| Date | Matchup | Final Score | Plays | Q4 Garb Plays | Clutch Plays | Blowout | OT |
|---|---|---|---:|---:|---:|---|---|
| `2026-12-08` | `BOS @ ATL` | `107-89` | 475 | 42 | 0 | True | False |
| `2026-12-08` | `SA @ MEM` | `106-89` | 530 | 86 | 0 | True | False |
| `2026-12-07` | `MIA @ IND` | `110-138` | 484 | 115 | 0 | True | False |
| `2026-12-07` | `CHA @ TOR` | `111-117` | 541 | 0 | 48 | False | False |
| `2026-12-07` | `BKN @ CHI` | `118-91` | 451 | 96 | 0 | True | False |
| `2026-12-07` | `GS @ NO` | `120-119` | 569 | 0 | 51 | False | False |
| `2026-12-06` | `PHX @ HOU` | `110-121` | 472 | 98 | 0 | True | False |
| `2026-12-06` | `MIL @ UTAH` | `109-136` | 504 | 75 | 0 | True | False |
| `2026-12-06` | `ORL @ CLE` | `118-105` | 478 | 60 | 0 | True | False |
| `2026-12-06` | `WSH @ NY` | `115-112` | 481 | 0 | 41 | False | False |
| `2026-12-06` | `LAC @ MIN` | `104-105` | 476 | 0 | 66 | False | False |
| `2026-12-06` | `LAL @ OKC` | `91-94` | 485 | 0 | 60 | False | False |
| `2026-12-06` | `SAC @ DEN` | `102-115` | 441 | 15 | 0 | False | False |
| `2026-12-05` | `BOS @ DET` | `117-103` | 470 | 0 | 0 | False | False |
| `2026-12-05` | `MEM @ POR` | `102-88` | 485 | 51 | 0 | True | False |
| `2026-12-04` | `PHI @ ATL` | `98-107` | 444 | 0 | 24 | False | False |
| `2026-12-04` | `SA @ DAL` | `129-124` | 491 | 0 | 35 | False | False |
| `2026-12-03` | `WSH @ MIA` | `107-112` | 504 | 0 | 42 | False | False |
| `2026-12-03` | `CLE @ CHI` | `116-104` | 536 | 77 | 0 | True | False |
| `2026-12-03` | `UTAH @ POR` | `109-118` | 516 | 0 | 0 | False | False |
| `2026-12-02` | `MEM @ DET` | `89-97` | 524 | 0 | 9 | False | False |
| `2026-12-02` | `DEN @ PHI` | `103-119` | 465 | 125 | 0 | True | False |
| `2026-12-02` | `CHA @ BOS` | `99-105` | 485 | 0 | 16 | False | False |
| `2026-12-02` | `ORL @ DAL` | `104-96` | 491 | 0 | 35 | False | False |
| `2026-12-02` | `NY @ MIL` | `103-114` | 462 | 0 | 0 | False | False |
