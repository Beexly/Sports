# NBA 2026-27 Every-Game Contextual Film Room, Cadence & RL Autopsy

- **Generated (UTC):** `2026-12-11T13:41:37.671332+00:00`
- **As-Of Date:** `2026-12-11`
- **Completed Games Analyzed:** `355` (`lake=311`, `espn_recent=44`)
- **Total Play-By-Play Rows Audited:** `175637`
- **Model Readiness Gate:** `TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING` (`publish_official_picks_allowed=False`, `live_487_paper_n=0`)

## 1. Contextual Distortion & Rotation-Shock Summary

- **Blowout Games (|Margin| >= 18 or >= 20 Q4 Garbage Plays):** `147` (`41.4%` of all games, `12967` garbage-time plays)
- **Clutch Games (Q4 <= 5:00 & |Diff| <= 5 or OT):** `171` (`48.2%`, `OT games=15`, `7294` clutch plays)
- **Early Foul-Trouble Starter Hooks (2+ PF Q1 or 3+ PF 1H):** `638` starter games
- **Technical / Flagrant Free-Throw Distortions:** `891` plays

## 2. Empirical RL Calibration Signals (Why NBA Props Win or Lose)

| Contextual Bucket | Sample N | Avg Starter Min | Avg Starter PTS | RL Delta vs Clean Normal |
|---|---:|---:|---:|---|
| Clean Normal Games | 1694 | 31.73 | 16.14 | Baseline |
| Blowout Games (Q4 Bench Clear) | 1207 | 28.36 | 14.88 | -3.37 min / -1.25 pts (mult 0.894) |
| Early Foul Trouble (2PF Q1 / 3PF 1H) | 638 | 28.43 | 14.34 | -3.30 min / -1.80 pts |

### Cadence Timing Splits (Schedule Fatigue)
- **Rested Team Games (`rest >= 2d`):** `598` games -> `111.29` team PPG
- **Back-to-Back (`B2B`) Team Games:** `112` games -> `111.98` team PPG (`delta=+0.69` pts)
- **High-Altitude Away (`@DEN/@UTA`):** `22` games -> `115.23` team PPG (`delta=+3.93` pts)

## 3. All Teams Situational Profile (2026-27 Season)

| Team | GP | Avg PTS | Allowed | B2B GP | B2B PPG | Rested PPG | Blowout Rate | Avg Q4 Garb Plays |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ATL` | 23 | 113.6 | 111.3 | 4 | 117.8 | 112.7 | 30.4% | 24.0 |
| `BKN` | 23 | 109.3 | 115.7 | 4 | 102.5 | 110.7 | 43.5% | 48.7 |
| `BOS` | 24 | 111.1 | 102.4 | 6 | 105.5 | 113.0 | 41.7% | 41.0 |
| `CHA` | 22 | 101.6 | 109.4 | 2 | 109.5 | 100.8 | 27.3% | 26.4 |
| `CHI` | 23 | 113.0 | 119.4 | 3 | 118.3 | 112.2 | 39.1% | 41.4 |
| `CLE` | 24 | 111.2 | 113.5 | 3 | 111.7 | 111.1 | 50.0% | 34.9 |
| `DAL` | 23 | 111.9 | 111.3 | 4 | 110.2 | 112.2 | 65.2% | 54.2 |
| `DEN` | 22 | 114.3 | 115.7 | 1 | 99.0 | 115.0 | 27.3% | 24.3 |
| `DET` | 23 | 110.1 | 104.5 | 4 | 113.2 | 109.5 | 43.5% | 34.8 |
| `GS` | 23 | 111.5 | 111.4 | 3 | 111.7 | 111.5 | 56.5% | 47.6 |
| `HOU` | 24 | 118.6 | 108.9 | 4 | 117.2 | 118.8 | 54.2% | 46.0 |
| `IND` | 24 | 113.0 | 114.3 | 5 | 113.0 | 113.0 | 29.2% | 32.5 |
| `LAC` | 23 | 108.8 | 114.5 | 2 | 120.0 | 107.7 | 43.5% | 30.0 |
| `LAL` | 24 | 114.0 | 108.7 | 5 | 113.4 | 114.2 | 33.3% | 29.2 |
| `MEM` | 25 | 112.8 | 106.3 | 4 | 113.5 | 112.7 | 52.0% | 46.2 |
| `MIA` | 23 | 117.7 | 115.8 | 3 | 114.0 | 118.3 | 52.2% | 51.9 |
| `MIL` | 25 | 108.0 | 117.0 | 4 | 109.8 | 107.6 | 32.0% | 33.3 |
| `MIN` | 25 | 113.3 | 104.5 | 4 | 115.8 | 112.8 | 40.0% | 40.4 |
| `NO` | 25 | 113.0 | 119.0 | 6 | 110.2 | 113.9 | 36.0% | 32.8 |
| `NY` | 24 | 109.0 | 105.6 | 4 | 113.0 | 108.2 | 25.0% | 20.5 |
| `OKC` | 24 | 111.9 | 109.1 | 4 | 116.8 | 111.0 | 41.7% | 34.0 |
| `ORL` | 22 | 107.2 | 109.2 | 3 | 107.3 | 107.2 | 36.4% | 32.4 |
| `PHI` | 25 | 111.7 | 111.2 | 5 | 109.8 | 112.2 | 32.0% | 31.9 |
| `PHX` | 23 | 110.5 | 113.3 | 4 | 119.8 | 108.5 | 52.2% | 42.0 |
| `POR` | 24 | 113.2 | 109.4 | 3 | 108.7 | 113.9 | 45.8% | 36.4 |
| `SA` | 25 | 117.0 | 106.4 | 4 | 122.2 | 116.0 | 44.0% | 42.2 |
| `SAC` | 23 | 105.0 | 117.3 | 2 | 101.0 | 105.4 | 56.5% | 44.0 |
| `TOR` | 23 | 111.4 | 110.6 | 4 | 111.2 | 111.4 | 30.4% | 32.7 |
| `UTAH` | 25 | 109.0 | 113.6 | 4 | 104.0 | 110.0 | 44.0% | 27.8 |
| `WSH` | 24 | 108.0 | 114.0 | 4 | 111.0 | 107.4 | 37.5% | 32.3 |

## 4. Most Recent Completed NBA Games (Contextual Log)

| Date | Matchup | Final Score | Plays | Q4 Garb Plays | Clutch Plays | Blowout | OT |
|---|---|---|---:|---:|---:|---|---|
| `2026-12-10` | `NY @ CHA` | `114-103` | 461 | 0 | 24 | False | False |
| `2026-12-10` | `CHI @ ORL` | `106-101` | 485 | 0 | 78 | False | False |
| `2026-12-10` | `IND @ WSH` | `105-106` | 501 | 0 | 67 | False | False |
| `2026-12-10` | `NO @ BKN` | `113-114` | 513 | 0 | 116 | False | True |
| `2026-12-10` | `CLE @ MIA` | `78-119` | 465 | 118 | 0 | True | False |
| `2026-12-10` | `TOR @ MIL` | `130-117` | 496 | 0 | 0 | False | False |
| `2026-12-10` | `OKC @ PHX` | `123-104` | 488 | 78 | 0 | True | False |
| `2026-12-10` | `DEN @ GS` | `117-142` | 491 | 68 | 0 | True | False |
| `2026-12-10` | `UTAH @ LAL` | `111-113` | 509 | 0 | 54 | False | False |
| `2026-12-10` | `MIN @ SAC` | `106-109` | 512 | 0 | 48 | False | False |
| `2026-12-10` | `HOU @ LAC` | `127-113` | 519 | 30 | 0 | True | False |
| `2026-12-10` | `DET @ PHI` | `110-93` | 451 | 92 | 0 | True | False |
| `2026-12-10` | `POR @ DAL` | `95-129` | 531 | 113 | 0 | True | False |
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
