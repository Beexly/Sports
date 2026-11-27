# Week 12 Thanksgiving Postgame Settlement and Autopsy (2026-11-27)

Settled against official ESPN final box scores on 2026-11-27 prior to the Black Friday `DEN @ PIT` workflow run.

## 1. Pre-Committed Merkle Sniper Spread Slate (Week 12 Thanksgiving)

- **Pre-Kickoff Merkle Root:** `efc819cd0843deaf96e42a8b7ff9d5101e1f2bf6482c9f26f4c6bac740a9b6df` (`frozen_at_utc`: `None`)
- **`CHI @ DET` (`CHI -1.5`, `-110`, `0.5u`):** Final `CHI 39, DET 35` -> **`WIN` (`+0.4545u`)**
- **`PHI @ DAL` (`PHI +8.5`, `-110`, `0.5u`):** Final `PHI 39, DAL 38` -> **`WIN` (`+0.4545u`)**
- **`KC @ BUF` Game Line:** `PASS` (Stage-5 divergence/circuit-breaker hold; actual `BUF 13, KC 10` push on `-3.0` / easy `Under 46.5` direction)
- **Thanksgiving Committed Sniper Net:** **`2-0-0` (`+0.9090u` on `1.00u` risked)**

## 2. Game-by-Game Official V69 Tracked Cards & Box-Score Findings

### PHI @ DAL (`401873080` - PHI 39, DAL 38)
- Game Line Verdict: `PASS` on full V69 card (`PHI +8.5` flagged `PASS` on divergence ceiling, approved on Merkle Sniper at `+0.4545u`).
- Official Tracked Single (`W12_PHI_DAL_S5_01`): Makai Lemon UNDER 3.5 Receptions (`-150`, `0.63u`, `67/100`) -> Actual `5` rec / 51 yds / 1 TD (`6` targets) -> **`LOSS` (`-0.6300u`)**.
- Quantile IQR Hit Rate: `0/3` (CeeDee Lamb `134` yds > q75 `102.79`; Will Shipley `10` car > q75 `9.36`).

### KC @ BUF (`401873082` - BUF 13, KC 10)
- Game Line Verdict: `PASS` (`KC +3.0` push / `Under 45.5` direction `66.13%` vs actual `23` pts hit directional weather total edge cleanly).
- `W12_KC_BUF_S5_01` (Patrick Mahomes UNDER 21.5 Pass Comp, `-130`, `0.63u`, `64/100`): Actual `16/29` -> **`WIN` (`+0.4846u`)**.
- `W12_KC_BUF_S5_02` (Cyrus Allen UNDER 11.5 Rec Yds, `-110`, `0.62u`, `60/100`): Actual `1 rec / 19 yds / 1 tgt` -> **`LOSS` (`-0.6200u`)**.
- `W12_KC_BUF_S5_03` (Khalil Shakir OVER 35.5 Rec Yds, `-150`, `0.61u`, `67/100`): Actual `3 rec / 33 yds / 6 tgts` -> **`LOSS` (`-0.6100u`)**.
- Research Anchor Parlay (`W12_KC_BUF_PARLAY_02`, `+137`, `0.64u`): Alt Under 53.5 (`23`) + Mahomes UNDER 21.5 Comp (`16`) -> **`WIN` (`+0.8768u`)**.

### Combined Week 12 Thanksgiving Official Tracked Singles Summary (`CHI@DET` + `PHI@DAL` + `KC@BUF`)
- `CHI @ DET`: `2-5-0` (`-1.3644u` on `3.39u` risked)
- `PHI @ DAL`: `0-1-0` (`-0.6300u` on `0.63u` risked)
- `KC @ BUF`: `1-2-0` (`-0.7454u` on `1.86u` risked)
- **Total Singles:** `3-8-0` (`-2.7398u`), **Research Anchor Parlays:** `2-4-0` (`-0.8282u`), **Merkle Sniper Spreads:** `2-0-0` (`+0.9090u`).

## 3. BK-295 RGI Confirmation, Thanksgiving In-Game Exits & Reconciled PFR Week 12 Baseline
- **BK-295 Stratified Revenge Kernel (`CHI @ DET`):** Amon-Ra St. Brown posted `7` catches (`10` targets) for `146` yards (`20.9` YPR) against former OC Ben Johnson's Chicago staff (`CHI` won `39-35` on `7-of-14` vs `4-of-12` 3rd down and `4-25` vs `9-70` penalty yds).
- **PHI @ DAL Key In-Game Injury Exits:** `PHI` lost `Saquon Barkley` (stinger), `Cooper DeJean` (concussion), and `Dallas Goedert` (shoulder) in Q1; `DAL` lost `Quinnen Williams` (back) in Q4.
- **Reconciled 2026 Standings Shifts Entering Black Friday:** `BUF 10-1-0` (`#1 AFC`, locks H2H over `KC 8-3-0`), handing **`DEN` (`8-2-0`, `PF 236 / PA 210`)** sole 1st place in AFC West entering `PIT` (`6-4-0`, `PF 214 / PA 202`). `CHI 9-2-0` takes `#1 NFC North` ahead of `DET 8-3-0`.
- **Stage-0 Live Injury Caution on `DEN @ PIT`:** While season PFR defense stats credit `PIT` (`20.2` PPG allowed `#6`) with `Alex Highsmith` (`5.5` sacks), official Nov 27 ESPN injury reports rule **`Alex Highsmith OUT`** alongside **`J.K. Dobbins SUSP`** and **`Taylor Rapp OUT`**. Stage-0 excludes Highsmith cleanly before simulation.

## 4. Pre-Sim Action Items Applied Before DEN @ PIT
1. Respect outdoor weather total suppression (`BUF 13, KC 10` confirmed Highmark outdoor Under direction).
2. Guard low-yardage WR3/WR4 UNDERs (`< 14.5` yds) against single-target explosive catch variance in `DEN @ PIT`.
3. Incorporate trailing-script QB/WR target concentration lessons into `DEN @ PIT` game-script variance.
