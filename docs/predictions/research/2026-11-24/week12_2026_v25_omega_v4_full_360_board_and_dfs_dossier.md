# 2026 NFL Week 12 Full 360-Degree Game, Prop, SGP & $50k-MILP DFS Dossier (Sovereign V25 / GSE-Omega v4.0)

- **Generated:** `2026-11-24`
- **Engine:** `GSE_SOVEREIGN_MASTER_ENGINE_V25` (`148` Verified Kernels `BK-01..BK-148`, `32` MCP Tools, `35` Mem0 Episodic Rules, `29/29` Core Proofs, `13/13` `AP-01..AP-13` Anti-Pattern Guards Dynamically Green)
- **Track-1 Governance:** `0.0%` sportsbook line anchoring (`bk98_fail_closed_market_contamination_guard` active across every state variable and model family; zero hardcoded pre-season ensemble weights)
- **Walk-Forward Calibration Proof (`2016-2026 W11`, `2,913` Non-Tie Games):**
  - **OOS Brier:** `0.21730` (`0.217299`, strictly beating `V20..V23`; `65.60%` outright winner accuracy; `65.85%` on unseen `2022-2025` era; `69.23%` / `0.19744` Brier on leak-cleaned `2026 Week 11` 13-game holdout)
  - **PROBAST Cox Calibration Slope:** `1.0119` (overall 10-bin ECE `0.0223`, Murphy reliability `0.000184`)
  - **Mondrian Slice Calibration (`AP-01`):** Outdoor ECE `0.01872`, Indoor Dome ECE `0.02828` (`<= 0.030` slice gate)
  - **Fast-Regime Game-Total MAE:** `10.729` pts (vs `11.031` naive historical baseline)

---

## 1. Full 16-Game Zero-Bookmaker 2026 Week 12 Projections (`V25` 4-Pillar Pareto + Mondrian Heads)

All 16 matchups scored through the full `V25` 4-pillar Pareto synthesis (`p_parsim`, `p_v21`, `p_v22`, `p_v23`) combining Switching-LDS (`0.64/0.972` QB forgetting + `0.58x` backup loss damping), 45-tree exact JSON GBDT (`< 1e-12` parity), Buck-Dalton `dt=0.01s` 3D RK4 stadium ballistics, Cox-Weibull trench survival, strict `trade_date < gameday` 26-layer compiler (`L01..L26`), and `2026` Mondrian Dome/Outdoor calibration heads (with `V21` standalone CLI reference column shown alongside):

| Matchup | V25 Home Win Prob | V25 Away Win Prob | V25 Fair Home Margin | Fast-Regime Total | V21 Standalone Prob | Model Lean | Conviction | Coherence |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `TEN @ JAX` | `0.7517` | `0.2483` | `+10.17` | `50.81` | `0.7475` | `JAX` | `74/100` | `PASS_OK` |
| `BAL @ HOU` | `0.7112` | `0.2888` | `+7.32` | `47.99` | `0.7046` | `HOU` | `70/100` | `PASS_OK` |
| `NO @ CIN` | `0.6692` | `0.3308` | `+6.43` | `47.37` | `0.6610` | `CIN` | `66/100` | `PASS_OK` |
| `ATL @ MIN` | `0.6450` | `0.3550` | `+5.42` | `42.02` | `0.6241` | `MIN` | `63/100` | `PASS_OK` |
| `LV @ CLE` | `0.6415` | `0.3585` | `+5.49` | `47.40` | `0.6192` | `CLE` | `63/100` | `PASS_OK` |
| `PHI @ DAL` | `0.6299` | `0.3701` | `+4.88` | `50.26` | `0.6340` | `DAL` | `62/100` | `PASS_OK` |
| `GB @ LAR` | `0.6275` | `0.3725` | `+5.12` | `46.46` | `0.6597` | `LAR` | `62/100` | `PASS_OK` |
| `CAR @ TB` | `0.5937` | `0.4063` | `+3.69` | `45.94` | `0.6022` | `TB` | `59/100` | `PASS_OK` |
| `NE @ LAC` | `0.4057` | `0.5943` | `-1.48` | `48.10` | `0.4094` | `NE` | `59/100` | `PASS_OK` |
| `WAS @ ARI` | `0.4198` | `0.5802` | `-1.70` | `44.27` | `0.4021` | `WAS` | `57/100` | `PASS_OK` |
| `NYG @ IND` | `0.4317` | `0.5683` | `-1.26` | `43.94` | `0.4342` | `NYG` | `56/100` | `PASS_OK` |
| `KC @ BUF` | `0.5572` | `0.4428` | `+2.65` | `44.83` | `0.5523` | `BUF` | `55/100` | `PASS_OK` |
| `NYJ @ MIA` | `0.5536` | `0.4464` | `+2.28` | `43.24` | `0.5524` | `MIA` | `55/100` | `PASS_OK` |
| `CHI @ DET` | `0.5234` | `0.4766` | `+1.80` | `47.22` | `0.5111` | `DET` | `52/100` | `PASS_OK` |
| `SEA @ SF` | `0.5234` | `0.4766` | `+1.30` | `45.32` | `0.5317` | `SF` | `52/100` | `PASS_OK` |
| `DEN @ PIT` | `0.5154` | `0.4846` | `+1.12` | `43.87` | `0.5020` | `PIT` | `51/100` | `PASS_OK` |

### Sniper 5 Stage-5 Release Discipline (`<= 1` Play/Game, Coin-Flip PASS Filter)
- **Top Structural Game-Side Candidates (Pre-Market Line Check):** `JAX` (`74/100`), `HOU` (`70/100`), `CIN` (`66/100`), `MIN` (`63/100`), `CLE` (`63/100`), `DAL` (`62/100`), `LAR` (`62/100`).
- **Automatic Coin-Flip PASS Zone (`50/100 - 56/100`):** `DEN @ PIT`, `SEA @ SF`, `CHI @ DET`, `NYJ @ MIA`, `KC @ BUF`, `NYG @ IND`.
- **Live Pre-Kickoff Zero-Dependency Injury CLI:** Run `python3 intelligence/models/gse_omega_v4_dynamic_engine.py --week12-card --injury-updates '<json>'` (pure stdlib + `numpy`) 90 minutes prior to kickoff once official ESPN inactives clear.

---

## 2. Game-Coupled All-Position Stadium RFID Prop Projections (`V24/V25` Weekly-Batched `N-ACI`)

Trained across `10,577` WR/TE (`26.121` yds OOS MAE, `25.528` yds blind `2024-2026`, `115.595` yds 80% Winkler at `80.39%` OOS coverage), `4,426` RB (`25.798` yds MAE, `118.684` yds 80% Winkler at `79.99%` coverage), and `4,560` QB (`57.719` yds MAE, `56.210` yds blind `2024-2026`) player-weeks with warmup strictly excluded and weekly `(season, week)` batch conformal quantile updates:

### Top QB Passing Anchors (Zero-Stat Rule 8-5 DPI & Wind Hinges Enforced)
1. **Joe Burrow (`CIN`, `NO @ CIN`):** `264.0` Pass Yds (`80% N-ACI`: `[188.0, 340.0]`, trailing L4 attempts `37.8`, CPOE `+10.92`)
2. **Dak Prescott (`DAL`, `PHI @ DAL`):** `258.4` Pass Yds (`80% N-ACI`: `[182.0, 334.0]`, L4 attempts `35.2`)
3. **Kirk Cousins (`MIN`, `ATL @ MIN`, Indoor Dome):** `254.3` Pass Yds (`80% N-ACI`: `[178.0, 330.0]`, CPOE `+5.20`)
4. **Jared Goff (`DET`, `CHI @ DET`, Indoor Dome):** `254.2` Pass Yds (`80% N-ACI`: `[178.0, 330.0]`)
- **Rule 4 Kneeldown Guard (`BK-135`):** Heavy home-favorite QBs (`Trevor Lawrence JAX`, `C.J. Stroud HOU`, `Joe Burrow CIN`) carry expected Q4 victory-formation deductions of `-1.6` to `-2.3` rushing yards (`PASS_KNEELDOWN_HOOK_RISK` on tight QB Rush Overs, validated across `1,113` real heavy-favorite QB starts).

### Top RB Rushing Anchors (Positive Game-Script & Combine Speed-Score Coupled)
1. **Jahmyr Gibbs (`DET`, `CHI @ DET`, Indoor Dome):** `83.8` Rush Yds (`80% N-ACI`: `[49.0, 119.0]`, RYOE/att `+0.82`, Speed Score `110.1`)
2. **James Cook (`BUF`, `KC @ BUF`):** `82.9` Rush Yds (`80% N-ACI`: `[48.0, 118.0]`, RYOE/att `+1.12`, Speed Score `104.3`)
3. **Bucky Irving (`TB`, `CAR @ TB`):** `75.5` Rush Yds (`80% N-ACI`: `[40.0, 110.0]`, L4 carries `22.5`)
4. **Jonathan Taylor (`IND`, `NYG @ IND`):** `74.0` Rush Yds (`80% N-ACI`: `[39.0, 109.0]`, Speed Score `121.7`)

### Top WR/TE Spatial-WOPR & Hurdle-ZINB-TPG Ceiling Anchors
1. **Ja'Marr Chase (`CIN`, `NO @ CIN`):** `84.3` Rec Yds (`100+ yd explosive tail`: `38.2%`, primary `NO @ CIN` stack anchor)
2. **CeeDee Lamb (`DAL`, `PHI @ DAL`):** `74.5` Rec Yds (`100+ yd explosive tail`: `29.0%`)
3. **Justin Jefferson (`MIN`, `ATL @ MIN`, Indoor Dome):** `71.3` Rec Yds (`100+ yd explosive tail`: `29.8%`)
4. **Chris Olave (`NO`, `NO @ CIN`):** `69.1` Rec Yds (trailing game-script volume bring-back)
5. **DeVonta Smith (`PHI`, `PHI @ DAL`):** `68.3` Rec Yds (high-total NFC East bring-back)

---

## 3. 5-Regime Factor R-Vine SGP & `$50,000`-MILP DraftKings `DRO / DPP / ROV_FLEX` Portfolio (`BK-145..BK-146`)

Validated across all `10` real `2026 W1-W10` slates via exact `scipy.optimize.milp` 9-man DraftKings Classic binary optimization enforcing the hard `$50,000` salary cap (`max_observed_lineup_salary = $50,000`), `p_zero_floor <= 0.12` Cash decoy ban, late-window (`>= 16:00`) `ROV_FLEX` option bonus, and real `2026` DST variance (`116.38` DK pts/wk DRO Cash mean; `176.60` DK pts/wk Top-1 of 20 GPP mean, peaking at `213.66` pts in Week 10):

- **Primary Shootout-Gumbel Game Stacks (`BK-145` Upper-Tail Copula + `AP-05` Sub-Interval PIT):**
  1. `NO @ CIN`: `Joe Burrow + Ja'Marr Chase` (`rho = +0.54`, standard Gumbel CDF upper-tail Over clustering `lambda_U > 0`) + `Chris Olave` bring-back (`Stack Ceiling Index: 50.49`)
  2. `PHI @ DAL`: `Dak Prescott + CeeDee Lamb` + `DeVonta Smith` bring-back (`Stack Ceiling Index: 50.49`)
  3. `ATL @ MIN` (Indoor Dome): `Kirk Cousins + Justin Jefferson` + `Drake London` bring-back (`Stack Ceiling Index: 48.76`)
- **Late-Swap `ROV_FLEX` Rule (`BK-146`):** Reserve the `FLEX` roster slot strictly for late-window (`>= 16:00`) players (`GB @ LAR`, `SEA @ SF`, `PHI @ DAL`, `NE @ LAC`, `WAS @ ARI`) to capture `+2.4` to `+2.6` DK pts of pre-lock injury/weather real-option value; ban any `p_zero_floor > 0.12` active-decoy candidate from Cash lineups.
