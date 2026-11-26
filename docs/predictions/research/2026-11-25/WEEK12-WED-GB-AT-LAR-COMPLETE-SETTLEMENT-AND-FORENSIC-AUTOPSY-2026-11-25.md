# Week 12 Wednesday Primetime (`GB 13 @ LAR 26`) Complete 11/25 Settlement & Forensic Autopsy

- **Settled (UTC):** `2026-11-26T05:28:12.897913+00:00` | **ESPN Event:** `401873079` (`Final`)
- **11/25 Card Coverage:** `1` NFL primetime card (`GB @ LAR`, 14 tracked plays); `0` official NBA/NHL/NCAAB picks issued (`data/ev/live_ev_board.json`: `0` edges at 19:30 CT).
- **Official Scorecard:** **Singles `3-7` (`-2.9339u`, `-36.67%` ROI)** | **Parlays `2-2` (`+0.5000u`, `+15.38%` ROI)** | **Combined `5-9` (`-2.4339u`, `-21.63%` ROI)**.

## 1. Boxscore & Game-Script Shock (`LAR 26, GB 13` | `1H: 13-13` | `2H: LAR 13 - GB 0`)

| Team | Score (Q1/Q2/Q3/Q4) | Plays | Total Yds | Pass (C/A, Yds, TD/INT) | Rush (Att/Yds/YPC) | Turnovers | TOP | 2H Rush/Pass |
|---|---|---:|---:|---|---|---:|---|---|
| **GB** | `13` (`3/10/0/0`) | 44 | 244 | `17/29, 198y, 1/2` | `14/55 (3.9)` | 3 | `19:20` | `4 rush / 12 pass` |
| **LAR** | `26` (`6/7/7/6`) | 71 | 373 | `16/23, 140y, 0/1` | `47/241 (5.1)` | 1 | `40:40` | `35 rush / 8 pass` |

## 2. Official Singles Grading (`S1..S10`: `3-7`, `-2.9339u` on `8.00u` Risked)

| ID | Selection | Odds | Units | Conf | Coach Mean | Actual | Result | Net Units | Root Cause / PBP Trace |
|---|---|---:|---:|---|---:|---:|---|---:|---|
| `GB_LAR_W12_S1` | Kaleb Johnson OVER 31.5 Rush Yds (playable up to 41.5) | -115 | 1.00 | `70/100` | 52.89 | 13 | **LOSS** | `-1.0000u` | `BYPASSED_ANTI_GRIFT_GATE + RB1_VACANCY_OVERALLOCATION + CORRELATED_GB_RUSH_VS_ELITE_DL`: First 3 carries went -2 (B.Young), -4 (M.Garrett), -2 (A.Donald/K.Turner); finished 8 car / 13 yds (1.6 YPC) as GB had only 44 total plays (19:20 TOP). |
| `GB_LAR_W12_S2` | Tyler Higbee UNDER 29.5 Rec Yds (alt: U3.5 Receptions -135, 69/100) | -115 | 1.25 | `68/100` | 18.96 | 14 | **WIN** | `+1.0870u` | `THESIS_CONFIRMED_INLINE_CHIP_TAX`: With Avila+Shelton Out vs Micah Parsons, Higbee caught 1/3 for 14 yds (only 1H 14y catch; 2H targets fell incomplete/INT). Alt U3.5 Rec (-135) also cashed cleanly (1 vs 3.5). |
| `GB_LAR_W12_S3` | Blake Corum UNDER 13.5 Rec Yds | -115 | 1.00 | `68/100` | 6.48 | 21 | **LOSS** | `-1.0000u` | `BYPASSED_ANTI_GRIFT_GATE + MISSED_W7_W10_CORUM_BELLCOW_SHIFT`: Corum logged 3 targets / 2 catches / 21 yds (7y Q2 + 14y Q4) while playing 71% rush-bellcow role (32 car, 184 rush yds). Open line was 11.5 -> steamed to 13.5. |
| `GB_LAR_W12_S4` | Kaleb Johnson OVER 9.5 Carries (playable up to 10.5) | -115 | 0.75 | `64/100` | 12.77 | 8 | **LOSS** | `-0.7500u` | `BYPASSED_ANTI_GRIFT_GATE + CORRELATED_EXPOSURE_TO_S1 + 44_PLAY_TOP_STARVATION`: Double-exposed to S1 on GB rush volume. GB ran 14 team rushes total in 44 plays (only 4 rushes in 2H); Johnson took 8 carries (57% share, hit target share, missed volume). |
| `GB_LAR_W12_S5` | Tucker Kraft UNDER 38.5 Rec Yds (alt: U4.5 Receptions -160, 65/100) | -115 | 0.75 | `60/100` | 33.85 | 24 | **WIN** | `+0.6522u` | `THESIS_CONFIRMED_6DB_DIME_UMBRELLA_AND_TURNOVER_DRAG`: 3/5 for 24 yds plus a Q1 lost fumble. Rams 43.5% 6-DB dime capped explosive TE gains (long 10). Alt U4.5 Rec (-160) also cashed (3 vs 4.5). |
| `GB_LAR_W12_S6` | MarShawn Lloyd OVER 21.5 Rush+Rec Yds (playable up to 24.5) | -115 | 0.75 | `60/100` | 28.85 | 16 | **LOSS** | `-0.7500u` | `BYPASSED_ANTI_GRIFT_GATE + PASSED_OUT_BY_CHRIS_BROOKS_3RD_DOWN_ROLE + 44_PLAYS`: Had only 2 touches all night (1 car 10y + 1 rec 6y = 16y, both in Q2 D09) while Chris Brooks monopolized passing-down RB snaps (4 rec / 22 yds on 5 tgts). |
| `GB_LAR_W12_S7` | Matthew Golden OVER 5.5 Receptions | -125 | 0.75 | `59/100` | 6.67 | 1 | **LOSS** | `-0.7500u` | `BYPASSED_ANTI_GRIFT_GATE + SHADOW_COVERAGE_MC_DUFFIE_DIME + 44_PLAY_COLLAPSE`: 5 targets produced just 1 catch (39 yds D07): PD by T.McDuffie Q2, PD by Q.Lake Q2, OPI Q2, INT by J.McCollough Q3, reversed INT by McDuffie Q4. Target rate held; catch % collapsed. |
| `GB_LAR_W12_S8` | Matthew Stafford UNDER 1.5 Pass TDs | -130 | 0.75 | `58/100` | 1.22 | 0 | **WIN** | `+0.5769u` | `THESIS_CONFIRMED_MISSING_NACUA_ADAMS_FERGUSON + LAR_47_RUSH_BALL_CONTROL`: Finished 0 Pass TDs (140 yds, 16/23, 1 INT; lone D11 2y TD pass to Mumpfield was erased/offset on defensive holding then Corum scored 1y rush TD). |
| `GB_LAR_W12_S9` | Jordan Love UNDER 3.5 Rush Yds | -115 | 0.50 | `57/100` | 3.09 | 7 | **LOSS** | `-0.5000u` | `MICRO_LINE_QB_RUSH_VARIANCE_TRAP`: One 7-yard Q2 9:39 scramble cleared 3.5 in a single snap; kneels/zero scrambles did not materialize before trailing 2H. |
| `GB_LAR_W12_S10` | Christian Watson OVER 4.5 Receptions (prefer over steamed 73.5 Rec Yds) | -130 | 0.50 | `57/100` | 5.30 | 4 | **LOSS** | `-0.5000u` | `INJURY_DECOY_FLAG_BROKEN + Q2_2MIN_KNOCKOUT_BY_KINCHENS_DQ`: Started 4/4 for 65 yds + 1 TD in first 28 minutes (projected 8+ catches), left briefly in Q1 then exited permanently at Q2 2:00 on K.Kinchens disqualifying hit. |

## 3. Official Parlays Grading (`P1..P4`: `2-2`, `+0.5000u` on `3.25u` Risked)

- **Game-Environment Total Under Anchors (`Alt U52.5`):** **`2-0`, `+2.2500u` (`+150.00%` ROI)**.
- **Single-Player Volume Over Anchors (`Golden 4+`, `Love 215+`):** **`0-2`, `-1.7500u` (`-100.00%` ROI)**.
- **Pre-Kickoff Anchor Discipline Saved Money:** `d9ea7b82d` (`0-6`, `-5.25u`) -> `70d42844e` (`1-5`, `-3.125u`) -> locked `e8817f888` (`2-2`, `+0.5000u`).

| ID | Anchor Leg | Edge Leg | Odds | Units | Outcome | Net Units |
|---|---|---|---:|---:|---|---:|
| `GB_LAR_W12_P1` | Matthew Golden 4+ Receptions (-320) (`1`) | Blake Corum UNDER 13.5 Rec Yds (-115) (`21`) | +145 | 1.00 | **LOSS** | `-1.0000u` |
| `GB_LAR_W12_P2` | Alt Total Under 52.5 (-295) (`39`) | Tyler Higbee UNDER 29.5 Rec Yds (-115) (`14`) | +150 | 1.00 | **WIN** | `+1.5000u` |
| `GB_LAR_W12_P3` | Jordan Love 215+ Pass Yds (-305) (`198`) | Kaleb Johnson OVER 31.5 Rush Yds (-115) (`13`) | +148 | 0.75 | **LOSS** | `-0.7500u` |
| `GB_LAR_W12_P4` | Alt Total Under 52.5 (-295) (`39`) | Tucker Kraft UNDER 38.5 Rec Yds (-115) (`24`) | +150 | 0.50 | **WIN** | `+0.7500u` |

## 4. Full 72-Prop Board & Model Architecture Head-to-Head

- **All Modeled Dossier Props (`56`):** `20-36` (`35.71%`).
- **`sniper_stage5_eligible=True` Dossier Props (`6`):** `1-5` (`16.67%`) -- sole winner `Savion Williams O4.5 Rush Yds` (`18`) was left off the card.
- **Unmodeled/Unpriced Board:** `16` props (`4/4` Kicking FG & Kicking Pts OVERs hit cleanly alongside Stage 3/4 kicking projections `8.4`/`8.6`; `7/10` IDP tackles followed the `71 vs 44` play-volume skew).
- **Model Brier (`y_LAR=1`):** V61 Official Card `0.3005` vs V61 Dossier Sim `0.2955` vs **V65 Walk-Forward OOS `0.1855` (`56.93%` LAR)**. V56 also picked `LAR 23.8 - GB 20.7`.

## 5. Eight Forensic Smoking Guns & Immediate Pre-Thanksgiving Fixes

1. **`SG-01` [CRITICAL] Bypassed +12% Over-Divergence Firewall & Draft-Card Override**
   - *Evidence:* All 9 top singles (S1..S9) carried sniper_stage5_eligible=False inside connected_workflow_dossier_gb_lar_week12.json, yet 9/10 official card picks ignored that rejection; the only card pick with eligible=True (S10 Watson) exited injured in Q2. Meanwhile Savion Williams O4.5 Rush Yds (eligible=True) cashed cleanly at 18 yds and was omitted.
   - *Permanent Fix:* Make sniper_stage5_eligible=True a mandatory CI gate in verify_official_confidence_cards(); forbid manual card construction from unshrunk Stage 3/4 outputs.
1. **`SG-02` [CRITICAL] Zaire Franklin INACTIVE Missed by Stage 0 & Confused in Web/Social Copy**
   - *Evidence:* Zaire Franklin was officially Out and logged 0 snaps, yet `Zaire Franklin` does NOT appear in stage0_truth_s2026_w12.json (`in_stage0_excluded=False`), and sales-blitz / sealed-slate copy claimed he was returning. LAR exploited GB's run fit for 47 rushes, 241 yds (5.1 YPC), 40:40 TOP, and 35 2H rushes (81.4% run), starving GB to 44 offensive plays (-22.3 plays vs V61 sim 66.3).
   - *Permanent Fix:* Sync live ESPN game-day inactives directly into Stage 0 within 5m of official 90m inactive drop and trigger automatic 2H TOP/play-volume re-allocation when a starting LB/IDL is Out.
1. **`SG-03` [CRITICAL] Undecayed Full-Season Shares Missed Blake Corum Bellcow Shift, Mumpfield Breakout & Chris Brooks Passing Role**
   - *Evidence:* Weeks 7-10 nflverse data already showed Corum (56 car / 324 yds / 5.79 YPC, W10 17/100 + 3 rec) overtaking Kyren (W10 12/23), Mumpfield breaking out (W10 81 yds), and Chris Brooks acting as GB's pass-down RB. Flat season shares priced Brooks U1.5 rec at 90.7% (actual 4 rec / 22 yds -> 0-3 LOSS) and Corum U11.5 car / U13.5 rec yds at 86.9% (actual 32 car / 184 rush / 2 rec / 21 rec yds -> 0-5 LOSS).
   - *Permanent Fix:* Apply exponential EWMA recency decay (lambda=0.65, last 3 games weighted ~70%) to RB/WR snap, carry, and route shares in Stage 3/4.
1. **`SG-04` [HIGH] Unchecked Correlated Exposure (3.25u = 28.9% of Card) on #32 Rush Offense vs Elite DL**
   - *Evidence:* Placed S1 (1.00u), S4 (0.75u), S6 (0.75u), and P3 (0.75u) all betting on GB rush/play volume despite GB ranking #32 in rush EPA (-0.206/rush) against Aaron Donald, Myles Garrett, and Byron Young. Kaleb Johnson started -2, -4, -2 (-8 yds on 3 carries).
   - *Permanent Fix:* Enforce hard <= 1.50u (or <= 15% card risk) correlated team-volume cluster cap across singles + parlays combined.
1. **`SG-05` [HIGH] Broken injury_decoy_audit Marked Questionable Christian Watson False**
   - *Evidence:* ESPN listed Christian Watson as Questionable pregame, yet dossier `injury_decoy_audit['Christian Watson']` recorded `questionable: false, is_decoy_trap: false`. Watson briefly exited Q1, then suffered a game-ending head/neck hit at Q2 2:00 (4 rec / 65 yds / 1 TD) half a reception short of O4.5.
   - *Permanent Fix:* Join ESPN Questionable/DNP/LP feed before setting `questionable` booleans and raise Q4 exit hazard in Stage 3 Monte Carlo paths.
1. **`SG-06` [HIGH] Fragile -300 Single-Player Volume Anchors vs Game-Environment Anchors (+2.25u vs -1.75u)**
   - *Evidence:* Alt Total Under 52.5 (-295) anchor cashed 2-0 (+2.25u, +69.2% ROI) matching the low-scoring missing-WR/OL thesis. Player-volume Overs (Golden 4+ rec 1/5, Love 215+ pass yds 198 on 44 plays) went 0-2 (-1.75u) because one blowout/TOP squeeze + shadow coverage kills a -305 anchor.
   - *Permanent Fix:* Ban -300/+ single-player OVER anchors in parlay builder unless game TOP >= 60 plays AND opponent DB shadow risk is cleared; prefer game-environment Alt Total anchors.
1. **`SG-07` [MEDIUM] V61 vs V65 Model Split, Stale TS Metadata, Storefront Copy Drift & /api/picks 503**
   - *Evidence:* V61 favored GB (54.4% win, Brier 0.2955-0.3005), whereas V65 walk-forward OOS model (LAR 56.93%, Brier 0.1855) and V56 (LAR 23.8-20.7) correctly backed LAR with 13/14 causal streams pointing LAR. Meanwhile `GB_LAR_ts_overlay_receipt.json` logged `indoor: false, gameSlot: SUN_EARLY`, `current-sovereign-sealed-slate.json` mentioned Emanuel Wilson (0 snaps) in pass rationale, `active_sniper_card.json` still lists GB@LAR spread ACTIVE conflicting with sealed slate PASS, and `GET /api/picks` returned HTTP 503.
   - *Permanent Fix:* Couple V65 OOS causal logits into Stage 2 consensus gating, validate TS overlay roof/slot metadata against schedule, purge unused inactive names from PASS rationales, and check /api/picks runtime error.
1. **`SG-08` [MEDIUM] Unmonetized 360 Edges: 4/4 Kicking OVERs, 7/10 Play-Volume IDP Tackles & Killed-Trap Fades**
   - *Evidence:* All 4 Kicking OVERs (McManus 4 FG / 14 pts vs L1.5 / L7.5; Smack 2 FG / 7 pts vs L1.5 / L6.5) cashed cleanly and aligned with Stage 3/4 kicking projections (8.4 and 8.6 pts), yet went unpriced/unplayed. Meanwhile flipping killed traps (Parkinson U17.5 -> -1, Atwell U24.5 -> 0, Stafford U232.5 -> 140) and taking Full-Game Under 44.5/43.5 (total 39) all won.
   - *Permanent Fix:* Fetch multi-book (Bovada/Pinnacle/DK) prices for Kicking, IDP tackles, and Alt Totals so unpriced DK props become playable, and formalize 'Fade-Eligible Killed Trap' flags.
