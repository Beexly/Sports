# NBA 2026-27 Every-Game Contextual Film Room, Cadence & RL Autopsy

- **Generated (UTC):** `2026-12-07T20:58:17.697662+00:00`
- **As-Of Date:** `2026-12-07`
- **Completed Games Analyzed:** `336` (`lake=311`, `espn_recent=25`)
- **Total Play-By-Play Rows Audited:** `166165`
- **Model Readiness Gate:** `TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING` (`publish_official_picks_allowed=False`, `live_487_paper_n=0`)

## 1. Contextual Distortion & Rotation-Shock Summary

- **Blowout Games (|Margin| >= 18 or >= 20 Q4 Garbage Plays):** `137` (`40.8%` of all games, `12129` garbage-time plays)
- **Clutch Games (Q4 <= 5:00 & |Diff| <= 5 or OT):** `163` (`48.5%`, `OT games=14`, `6808` clutch plays)
- **Early Foul-Trouble Starter Hooks (2+ PF Q1 or 3+ PF 1H):** `611` starter games
- **Technical / Flagrant Free-Throw Distortions:** `834` plays

## 2. Empirical RL Calibration Signals (Why NBA Props Win or Lose)

| Contextual Bucket | Sample N | Avg Starter Min | Avg Starter PTS | RL Delta vs Clean Normal |
|---|---:|---:|---:|---|
| Clean Normal Games | 1621 | 31.75 | 16.12 | Baseline |
| Blowout Games (Q4 Bench Clear) | 1117 | 28.37 | 14.89 | -3.38 min / -1.24 pts (mult 0.893) |
| Early Foul Trouble (2PF Q1 / 3PF 1H) | 611 | 28.47 | 14.49 | -3.27 min / -1.63 pts |

### Cadence Timing Splits (Schedule Fatigue)
- **Rested Team Games (`rest >= 2d`):** `560` games -> `111.32` team PPG
- **Back-to-Back (`B2B`) Team Games:** `112` games -> `111.98` team PPG (`delta=+0.66` pts)
- **High-Altitude Away (`@DEN/@UTA`):** `22` games -> `115.23` team PPG (`delta=+3.91` pts)

## 3. All Teams Situational Profile (2026-27 Season)

| Team | GP | Avg PTS | Allowed | B2B GP | B2B PPG | Rested PPG | Blowout Rate | Avg Q4 Garb Plays |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ATL` | 22 | 114.7 | 111.5 | 4 | 117.8 | 114.0 | 27.3% | 23.2 |
| `BKN` | 21 | 108.7 | 117.0 | 4 | 102.5 | 110.1 | 42.9% | 48.8 |
| `BOS` | 23 | 111.3 | 103.0 | 6 | 105.5 | 113.3 | 39.1% | 41.0 |
| `CHA` | 20 | 101.1 | 108.8 | 2 | 109.5 | 100.2 | 30.0% | 29.1 |
| `CHI` | 21 | 114.4 | 120.3 | 3 | 118.3 | 113.7 | 38.1% | 40.8 |
| `CLE` | 23 | 112.7 | 113.2 | 3 | 111.7 | 112.8 | 47.8% | 31.3 |
| `DAL` | 22 | 111.1 | 112.0 | 4 | 110.2 | 111.3 | 63.6% | 51.5 |
| `DEN` | 21 | 114.2 | 114.5 | 1 | 99.0 | 115.0 | 23.8% | 22.2 |
| `DET` | 22 | 110.1 | 105.0 | 4 | 113.2 | 109.4 | 40.9% | 32.2 |
| `GS` | 21 | 109.6 | 110.8 | 3 | 111.7 | 109.3 | 57.1% | 48.9 |
| `HOU` | 23 | 118.2 | 108.7 | 4 | 117.2 | 118.4 | 52.2% | 46.7 |
| `IND` | 22 | 112.2 | 114.9 | 5 | 113.0 | 111.9 | 27.3% | 30.2 |
| `LAC` | 22 | 108.6 | 114.0 | 2 | 120.0 | 107.5 | 40.9% | 30.0 |
| `LAL` | 23 | 114.1 | 108.6 | 5 | 113.4 | 114.3 | 34.8% | 30.4 |
| `MEM` | 24 | 113.8 | 106.3 | 4 | 113.5 | 113.9 | 50.0% | 44.5 |
| `MIA` | 21 | 118.0 | 116.5 | 3 | 114.0 | 118.7 | 47.6% | 45.7 |
| `MIL` | 24 | 107.6 | 116.4 | 4 | 109.8 | 107.2 | 33.3% | 34.7 |
| `MIN` | 24 | 113.6 | 104.3 | 4 | 115.8 | 113.2 | 41.7% | 42.0 |
| `NO` | 23 | 112.7 | 119.2 | 6 | 110.2 | 113.7 | 39.1% | 35.7 |
| `NY` | 23 | 108.8 | 105.7 | 4 | 113.0 | 108.0 | 26.1% | 21.4 |
| `OKC` | 23 | 111.4 | 109.3 | 4 | 116.8 | 110.3 | 39.1% | 32.1 |
| `ORL` | 21 | 107.5 | 109.3 | 3 | 107.3 | 107.5 | 38.1% | 33.9 |
| `PHI` | 24 | 112.5 | 111.2 | 5 | 109.8 | 113.2 | 29.2% | 29.4 |
| `PHX` | 22 | 110.8 | 112.9 | 4 | 119.8 | 108.8 | 50.0% | 40.3 |
| `POR` | 23 | 114.0 | 108.5 | 3 | 108.7 | 114.8 | 43.5% | 33.1 |
| `SA` | 24 | 117.5 | 107.1 | 4 | 122.2 | 116.5 | 41.7% | 40.3 |
| `SAC` | 22 | 104.8 | 117.8 | 2 | 101.0 | 105.2 | 59.1% | 46.0 |
| `TOR` | 21 | 110.2 | 110.2 | 4 | 111.2 | 110.0 | 33.3% | 35.9 |
| `UTAH` | 24 | 109.0 | 113.6 | 4 | 104.0 | 110.0 | 45.8% | 29.0 |
| `WSH` | 23 | 108.1 | 114.4 | 4 | 111.0 | 107.5 | 39.1% | 33.7 |

## 4. Most Recent Completed NBA Games (Contextual Log)

| Date | Matchup | Final Score | Plays | Q4 Garb Plays | Clutch Plays | Blowout | OT |
|---|---|---|---:|---:|---:|---|---|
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
| `2026-12-02` | `LAL @ NO` | `129-123` | 529 | 0 | 37 | False | False |
| `2026-12-02` | `BKN @ OKC` | `119-111` | 519 | 0 | 3 | False | False |
| `2026-12-02` | `SAC @ PHX` | `101-116` | 480 | 88 | 0 | True | False |
| `2026-12-02` | `MIN @ LAC` | `124-122` | 496 | 0 | 45 | False | False |
| `2026-12-02` | `IND @ ATL` | `127-119` | 467 | 1 | 0 | False | False |
| `2026-12-02` | `TOR @ SA` | `109-120` | 500 | 0 | 16 | False | False |
