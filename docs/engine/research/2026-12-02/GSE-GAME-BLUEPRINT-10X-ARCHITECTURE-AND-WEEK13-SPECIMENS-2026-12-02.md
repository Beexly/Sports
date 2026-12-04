# GSE Game Intelligence Blueprint Architecture & Week 13 Specimens (2026-12-02)

## Purpose
This specification documents the per-game intelligence blueprint generator built in `scripts/ops/generate_gse_game_blueprint.py` and verified by `scripts/ops/test_gse_game_blueprint.py`. Every game sheet converts multi-source NFL telemetry, coaching/trench context, crowd acoustics, healthy payroll availability, and live hourly stadium weather into a zero-jargon, single-page executive infographic while keeping all paid picks, totals, and props strictly behind the paywall (`galaxysportsedge.com/packages`).

## 10x Plain-English Design Principles
1. **Zero Technical Acronyms on Reader Surfaces:** Internal modeling metrics and pipeline internals are translated into plain football language (`Overall Efficiency Grade` 0-100, `Staying On Schedule`, `Big-Play Spark Rate`, `QB Hit + Sack Rate`, `Clock IQ`, `Healthy Payroll On Field`, `Turnover Luck Reversion`).
2. **Dynamic Matchup Storytelling & Chaos Scoring:**
   - **Archetype & Pace Tags:** Classifies every matchup dynamically (`HIGH-OCTANE SHOWDOWN`, `WEATHER GRIND`, `GROUND & CLOCK CONTROL`, `AIR RAID MATCHUP`) along with recent 4-week directional form (`STEADY L4` / `COOLING L4`) and pace tags (`GRIND PACE`, etc.).
   - **Chaos Volatility Gauge (0-100):** Combines close-game script sensitivity, turnover luck gaps (risky throws vs actual interceptions and drop rates), outdoor wind/rain friction, and pass-protection pressure spread into `CONTROLLED`, `SWING GAME`, or `HIGH CHAOS`.
3. **Retractable Roof & Night-Window Weather Accuracy:**
   - Pulls hourly Open-Meteo temperature, rain probability, wind speed, gusts, wind direction, and local sunset across the 5-hour kickoff window (crossing midnight cleanly into `12AM` for primetime night games).
   - Evaluates retractable roofs automatically under bad weather (`precip >= 20%`, `wind >= 12 mph`, or `temp <= 55 F`) so dome-closed games (such as `DET @ ATL` in Week 13) switch cleanly to `DOME (CLIMATE CONTROLLED)` instead of being misclassified as outdoor weather grinds.
   - Maps field orientation (`NNW-SSE AXIS`, `NW-SE FIELD`) and historical weather twins (`SD 3 | KC 10`, `DAL 27 | PHI 20`).
4. **7-Gap Run Trench + Pass Rush & Receiver Separation Matrix:**
   - Visualizes all 7 offensive/defensive rushing lanes (`L Edge`, `L Tackle`, `L Guard`, `Middle`, `R Guard`, `R Tackle`, `R Edge`) with carry volume, yards/carry, and NFL 1-32 ranks on both sides of the ball.
   - Pairs defensive pass-rush mix (`Drop-8`, `Standard-4`, `Blitz 5+`) and `QB Hit + Sack Rate` with offensive protection (`QB vs Blitz Grade`, `Sack Rate Allowed`, `Release Speed`, `Motion | Play-Action`), highlighted playmaker open-space averages, 4-quarter scoring pulse bars (color-separated automatically when team primaries sit close in RGB space), turnover luck gaps, and Week 12/13 injury statuses.

## Real Data Feeds Used
- **2026 Play-by-Play & 2010-2026 Schedules:** Loaded via `nflreadpy` (`load_pbp([2026])`, `load_schedules(2010..2026)`), filtered strictly to regular season (`REG`).
- **2026 FTN Charting & Next Gen Stats:** Joined on `play_id` (`Int32`) via `load_ftn_charting([2026])` and supplemented with `load_nextgen_stats` (passing/rushing/receiving) and `load_injuries([2026])`.
- **Situational & Environmental Priors:** Loaded from local empirical datasets in `archive (2).zip` (venue acoustic Z-scores, coach clock IQ & two-minute drill rankings, healthy vs IR payroll percentages, historical weather scoring impact) paired with live Open-Meteo stadium forecasts.

## Week 13 Generated Blueprint Inventory (14 Matchups)
All 14 Week 13 JSON and HTML blueprints were generated and verified from live 2026 data through Week 12, with 3 flagship 2x-retina PNG renders (`width=2200`):

| Game ID | Matchup | Chaos Score | Chaos Tier | Archetype | Retina PNG Specimen |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `2026_13_KC_LA` | KC @ LA | 52 | SWING GAME | HIGH-OCTANE SHOWDOWN | `2026_13_KC_LA_blueprint.png` |
| `2026_13_CIN_CLE` | CIN @ CLE | 57 | SWING GAME | WEATHER GRIND | - |
| `2026_13_DET_ATL` | DET @ ATL | 46 | SWING GAME | GROUND & CLOCK CONTROL | - |
| `2026_13_GB_NO` | GB @ NO | 61 | SWING GAME | AIR RAID MATCHUP | - |
| `2026_13_JAX_CHI` | JAX @ CHI | 70 | HIGH CHAOS | WEATHER GRIND | - |
| `2026_13_LAC_TB` | LAC @ TB | 51 | SWING GAME | GROUND & CLOCK CONTROL | - |
| `2026_13_SF_NYG` | SF @ NYG | 57 | SWING GAME | GROUND & CLOCK CONTROL | - |
| `2026_13_WAS_TEN` | WAS @ TEN | 59 | SWING GAME | WEATHER GRIND | - |
| `2026_13_MIA_DEN` | MIA @ DEN | 41 | CONTROLLED | GROUND & CLOCK CONTROL | - |
| `2026_13_PHI_ARI` | PHI @ ARI | 51 | SWING GAME | AIR RAID MATCHUP | - |
| `2026_13_BUF_NE` | BUF @ NE | 45 | SWING GAME | HIGH-OCTANE SHOWDOWN | `2026_13_BUF_NE_blueprint.png` |
| `2026_13_CAR_MIN` | CAR @ MIN | 38 | CONTROLLED | GROUND & CLOCK CONTROL | - |
| `2026_13_HOU_PIT` | HOU @ PIT | 73 | HIGH CHAOS | WEATHER GRIND | `2026_13_HOU_PIT_blueprint.png` |
| `2026_13_DAL_SEA` | DAL @ SEA | 40 | CONTROLLED | GROUND & CLOCK CONTROL | - |

## Reproduction & Verification CLI
```powershell
python scripts/ops/generate_gse_game_blueprint.py --week 13 --all --png-games 2026_13_KC_LA,2026_13_HOU_PIT,2026_13_BUF_NE --out-dir reports/game-blueprints/week13
python -m pytest -q scripts/ops/test_gse_game_blueprint.py
```
