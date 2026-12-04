# Week 13 TNF Post-Game Settlement and Lessons Learned: KC 17 @ LAR 10

**Game Date:** 2026-12-03 (Thursday Night Football, Week 13)
**Final Score:** Kansas City Chiefs 17, Los Angeles Rams 10 (Total: 27 points, Final Q4 0:00)
**Source:** Live ESPN final box score verified post-game 2026-12-03

---

## 1. Verified Final Box Score Summary

### Kansas City Chiefs (17)
- **Passing:** Patrick Mahomes `28/43, 315 yds, 0 TD, 2 INT, 0 sacks`
- **Rushing:** Kenneth Walker III `20 car, 60 yds, 1 TD, lng 11`; Patrick Mahomes `5 car, 26 yds, 0 TD, lng 11` (late Q4 scramble iced the game); Emmett Johnson `1 car, -2 yds`
- **Receiving:** Josh Downs `8/10, 86 yds`; Xavier Worthy `3/4, 55 yds (lng 38)`; Rashee Rice `4/7, 52 yds`; Kenneth Walker III `3/3, 40 yds`; Emmett Johnson `3/3, 32 yds`; Noah Gray `2/3, 21 yds`; Cyrus Allen `2/4, 15 yds`; Travis Kelce `3/7, 14 yds (lng 8)`
- **Defense & Kicking:** Drue Tranquill `11 tot (6 solo)`; Nick Bolton `11 tot (4 solo, 1 TFL)`; Chris Jones `3 tot, 2 sacks, 2 TFL`; George Karlaftis `3 tot, 1 sack, 2 TFL`; Alohi Gilman `2 tot (0 solo)`; Justin Tucker `3/4 FG, 0/0 XP, 9 pts`

### Los Angeles Rams (10)
- **Passing:** Matthew Stafford `14/22, 126 yds, 1 TD, 0 INT, 3 sacks (-24 yds)`
- **Rushing:** Blake Corum `19 car, 107 yds, 0 TD, lng 45`; Kyren Williams `4 car, 14 yds`; Matthew Stafford `3 car, 12 yds`; Xavier Smith `1 car, 3 yds`
- **Receiving:** Tyler Higbee `2/3, 33 yds`; Konata Mumpfield `3/4, 33 yds`; Colby Parkinson `4/4, 29 yds`; Max Klare `1/2, 16 yds, 1 TD`; Tutu Atwell `1/1, 11 yds`; Blake Corum `2/2, 3 yds`; Kyren Williams `1/2, 1 yd`
- **Defense & Kicking:** Trent McDuffie `6 tot`; Kam Curl `6 tot`; Kamren Kinchens `5 tot`; Nate Landman `5 tot (2 solo)`; Braden Fiske `5 tot`; Brandon McManus `1/2 FG, 1/1 XP, 4 pts`

---

## 2. Live Card & Under-Sweep Settlement

- **Live Slips:** 2 hit (`Atwell + Mahomes` and `Atwell + Rice + Mahomes`), 5 missed (honest net loss). Notably, the 4-leg ticket with Nate Landman `2.5` tackles missed because Underdog graded **Solo Tackles** (`2 solo`) rather than **Tackles + Assists** (`5 total`).
- **7-for-7 TNF Under Sweep (Observed Market Calibration):**
  1. `Matthew Stafford UNDER 204.5 Passing Yards` -> Actual `126 yds` (**HIT**, `-78.5 yds` below line)
  2. `Colby Parkinson UNDER 32.5 Receiving Yards` -> Actual `29 yds` (**HIT**)
  3. `Nate Landman UNDER 2.5 Solo Tackles` -> Actual `2 solo` (`5 total`) (**HIT**)
  4. `Emmett Johnson UNDER 5.5 Rushing Attempts` -> Actual `1 car` (**HIT**, `-4.5` carries)
  5. `Brandon McManus UNDER 1.5 Field Goals Made` -> Actual `1/2 FGM` (**HIT**)
  6. `Kyren Williams UNDER 9.5 1H Receiving Yards` -> Actual `1 rec / 1 yd` (**HIT**, `-8.5 yds`)
  7. `Travis Kelce UNDER 47.5 Receiving Yards` (and live `< 19.5`) -> Actual `3/7, 14 yds` (**HIT**, `-33.5 yds` below pregame)

---

## 3. Six Actionable Engine & Trading Lessons Locked Into the Mind

1. **Solo Tackles vs. Tackles + Assists Market Firewall (Critical Prop-Definition Rule):**
   Nate Landman posted `5` combined tackles but only `2` solo tackles; Alohi Gilman posted `2` combined tackles and `0` solo tackles. Sportsbooks and pick'em apps split unpredictably between `Solo Tackles` and `Tackles + Assists`. Before projecting or surfacing any defensive tackle prop, the engine must inspect the exact stat settlement rule and run strictly separate Solo vs. Combined posterior distributions. Never project a Solo Tackle line with Combined T+A rates.

2. **Primetime TNF Rock-Fight Under-Sweep Structure:**
   Short-week TNF matchups pairing elite interior pass rush (`Chris Jones 2 sacks`, `Karlaftis 1 sack`) against commitment to ball-control rushing (`Corum 19 car / 107 yds`, `Walker 20 car / 60 yds`) systematically depress passing volume (`Stafford 22 att, 126 yds`), opposing tight-end yards (`Parkinson 29 yds`), and kicker FGM (`McManus 1/2`) simultaneously. Structured under baskets outperform over-heavy parlays in compressed clock-drain environments.

3. **Target Count vs. ADOT Decoy Trap (`Travis Kelce 3/7, 14 yds`):**
   Seven targets generated only 14 receiving yards (2.0 yds/tgt, long 8). High target counts on short underneath drags and bracketed red-zone routes can hold a reception floor while completely failing to clear pregame yardage (`47.5`) or live yardage (`19.5`) lines. Receiving-yard priors must couple `target_share` with live `adot_regime` and bracket-coverage suppression rather than assuming mean yards per target.

4. **Backup RB Role Bifurcation: Receiving Work Without Carries (`Emmett Johnson 1 car, 3 rec / 32 yds`):**
   Even when a lead back handles early downs (`Kenneth Walker III 20 car`), a rotation RB (`Johnson`) can comfortably clear receiving yards (`32 vs 15.5`) on checkdowns and 2-minute offense while registering essentially zero rushing attempts (`1 vs 5.5`). Never allow receiving-snap share to inflate rushing-attempt projections when a workhorse carries lead early-down equity; price backup RB rushing-attempt unders separately.

5. **Backfield Snap-Share Flip Suppresses Incumbent Pass Equity (`Blake Corum 19/107` vs. `Kyren Williams 4/14, 1 rec/1 yd`):**
   When an early-game hot-hand RB (`Corum`) captures 80%+ of non-QB RB rushes, the former co-starter (`Kyren Williams`) loses both early-down rushes and play-action/checkdown snap availability (`1H rec yds 1 vs 9.5`). Live and pregame RB receiving unders correlate positively with backfield rotation volatility.

6. **Late-Q4 QB Scramble Asymmetry (`Patrick Mahomes 5 car, 26 yds, lng 11`):**
   Even in a low-scoring grind with 43 dropbacks, closing out a one-score Q4 lead creates non-linear QB rushing-yard tail events on crucial 3rd-down conversion scrambles (`Mahomes` gained an 11-yard burst late to seal the win). Q4 leverage state weighting is required for closing QB rushing projections.
