# X API v2 Metered NFL & NBA Analyst, Tracking & Situational Intel Harvest (2026-12-04)

This harvest used X API v2 pay-per-use read-only search (`GET /2/tweets/search/recent` + free `GET /2/usage/tweets`) with a hard `$2.75` safety cap out of Garrett's `$11.00` balance, leaving roughly `$8.27` reserved for live Sunday NFL and daily NBA pregame checks.

---

## 1. Verified Budget & Coverage Receipt

| Field | Verified Value |
| :--- | :--- |
| Max Budget Cap (`--max-budget-usd`) | `$2.75` |
| Estimated Deduplicated Spend | `$2.73` (`306` unique posts, `120` unique users across `8` calls) |
| Worst-Case Gross Spend | `$2.79` |
| X Usage Counter Delta (`/2/usage/tweets`) | `0 -> 274` out of `3,000,000` monthly cap |
| Total Unique Posts Captured | `306` (`167` NFL, `137` NBA, `2` cross-sport) |
| Unique Accounts Profiled | `120` total (`23` seeded analysts active, `97` newly discovered) |
| Engine JSON Feed | `data/engine/x_api_nfl_nba_situational_intel_2026_12_04.json` |
| Trainer JSONL Feed | `brain/feeds/2026-12-04/x_api_nfl_nba_situational_intel_2026_12_04.jsonl` |
| Engine Reader Module | `intelligence/context/x_api_situational_feed.py` |

---

## 2. Seeded & Newly Discovered Analysts Verified Active

### NFL Seeded Analysts Returning Live Signals
- **Trench, NGS & Efficiency Chartists:** `@tejfbanalytics` (`20` posts; EPA, EPA/play, BlitzRate, PressureRate), `@throwthedamball` (`8` posts; OT/OG run & pass blocking, Interior DL & EDGE pass rush/run D, CB separation prevented), `@benbbaldwin` (`6` posts; playoff leverage), `@SharpFootball` (`10` posts; EPA, SnapShare, TimeToThrow), `@SamHoppen` (`11` posts; EPA, YPRR, RouteParticipation, aDOT), `@HaydenWinks` (`6` posts), `@TheHonestNFL` (`5` posts), `@Nate_Tice` (`6` posts), `@JoshNorris` (`3` posts), `@adamlevitan` (`3` posts), `@BrandonThornNFL` (`2` posts).
- **Injury & Practice Context Insiders:** `@AdamSchefter` (`17` posts), `@RapSheet` (`15` posts), `@TomPelissero` (`2` posts), `@ProFootballDoc` (`1` post).

### NBA Seeded Analysts Returning Live Signals
- **Tracking, Impact & Pace/Rotation Analysts:** `@Tim_NBA` (`35` posts; BBall Index LEBRON luck splits, difficulty-adjusted Shot Making Efficiency, SOR), `@KeithSmithNBA` (`24` posts; rotation/pace/B2B observations, rule-clarification queries), `@automaticnba` (`8` posts; lineup minutes streaks, team defensive half-point records), `@FantasyLabsNBA` (`9` posts), `@BobbyMarks42` (`5` posts; roster/cap context), `@inpredict` (`2` posts; pace/efficiency), `@kirkgoldsberry` (`1` post; Efficiency Landscape), `@CrumpledJumper` (`1` post; asymmetric offense vs defense pace).

### High-Value Newly Discovered Accounts Worth Promoting
- **NFL Discovery:** `@FootballGuy_Al` (DET rookie RT/DE pass-block win rate `93.9%` and edge pressure rate `15.5%` via SumerSports), `@tashanreed` (WAS LB `Sonny Styles` `16.7%` pressure rate per TruMedia), `@BirdsEyeView410` (BAL `37.0%` team pressure-rate breakdown), `@ParagonDolphins` (MIA `Chop Robinson` NFL-leading pressure rate tracking), `@firstroundmock` (blitz/TTT scouting), `@Fantasy4Casts` (dedicated NFL game weather forecasts).
- **NBA Discovery:** `@MCAnalyticsHQ` (free on/off teammate split tool when star players sit, e.g. `PHI` without Brown/Wade), `@AlexCaruso` (conditional player prop filters pairing rebound chances + potential assists with top pace/defense splits), `@Hawks_HomeCourt` (`PHI @ ATL` pace, net rating, steal generation & injury context), `@NickNBADraft` (rotations, paint/rim physicality scouting), `@SGP_Lab` (weather pricing distributions & normal-game SGP bias note).

*(Note: keyword-only discovery lanes also returned a small number of off-topic non-sports posts matching generic tokens like "rest" or "minutes" and false-positive `"wind"` inside `"practice window"`; `scripts/ops/x_api_sports_intel_harvester.py` was hardened immediately after the run with word-boundary regexes so future runs do not emit those false tags.)*

---

## 3. Sharpest NFL Week 13 Context & Situations -> Engine Wiring

1. **SF QB Injury Cluster (`@AdamSchefter`, `@RapSheet`, Dec 2-3):** Both 49ers QBs (`Brock Purdy` and `Mac Jones`) logged consecutive limited practices with ankle injuries ahead of Week 13. Wire directly into Stage-0 QB health gates and `LAW_S1` (`x_situational_layer2_compiler.py`) before locking `SF @ NYG`.
2. **CIN WR Availability (`@AdamSchefter`, Dec 2):** QB `Joe Burrow` (ankle) practiced while WR `Tee Higgins` (hamstring) did not practice. Triggers `LAW_S3` (`Q50` target redistribution) review for Bengals pass-catchers.
3. **BUF Post-Bye Defensive Mirage Alert (`@tejfbanalytics`, Dec 3):** Bills defense looks strong statistically post-bye but faced weakened QB/weather environments (`Joe Fagnano`, `Carson Wentz`, `Cade Klubnik`, `Kyle McCord`, plus `Patrick Mahomes` in heavy rain) while changing defensive structure - guard against over-weighting unadjusted post-bye BUF defensive EPA.
4. **DET Rookie Trench Divergence (`@FootballGuy_Al`, `@RapSheet`):** Detroit added LB `Bobby Wagner` (PS) and has rookie RT `Blake Miller` (`93.9%` pass-block win rate since W9) + rookie DE `Derrick Moore` (`15.5%` pressure rate), feeding `evaluate_ol_attrition_cluster_py` and pressure-differential priors.
5. **TNF & Active 2026 Roster Truths Verified in Live Feed:** `LAR` OLB `Myles Garrett` sustained a hamstring injury; `LAR` WR `Davante Adams` remains a couple weeks away (`@HaydenWinks`); Chiefs RB `Kenneth Walker` was full participant; `SEA` starter `Sam Darnold` with `Drew Lock` on IR & `Nick Mullens` signed; `DET` opened RB `Isiah Pacheco` practice window; `NYG` missed `Abdul Carter` / `Malik Nabers` / `Cam Skattebo`; `ARI` opened rookie RB `Jeremiyah Love` IR return window.

---

## 4. Sharpest NBA Tracking, Luck & Pace Context -> Engine Wiring

1. **Asymmetric Pace Splits (`@CrumpledJumper`, Dec 3):** Atlanta ranks **1st in offensive pace** while forcing opponents into the **2nd-slowest defensive pace**. Modeling combined team pace misses one-sided possession drag - upgrade NBA pace features in `nba_connected_game_workflow.py` to track separate `off_pace` vs `opp_def_pace_forced`.
2. **BBall Index LEBRON "Luck" Adjustment (`@Tim_NBA`, Dec 3):** Tracks shooting-variance luck inside +/- metrics (e.g., `Reaves` 98th %ile O-Luck, `Grimes` 98th & `Luka` 97th D-Luck vs `Sexton`/`LaRavia` 0% O-Luck, `Williams` 7% & `Thybulle` 9% D-Luck). Provides an independent shrinkage/regression prior on noisy on/off ratings.
3. **Shot-Location Difficulty Regression (`@Tim_NBA`, Dec 2):** SGA's difficulty-adjusted Shot Making Efficiency improved on 3s, stayed flat at midrange, and dropped from **2nd to 200th at the rim** - reinforces breaking player scoring projections into zone-efficiency components (`3PT`, `mid`, `rim`) rather than aggregate TS%.
4. **Star-Out On/Off Redistribution & Opportunity Filters (`@MCAnalyticsHQ`, `@AlexCaruso`):** Pair `nba_stage0_roster_and_lineup_gate.py` scratch lists directly with season-level On/Off teammate splits and tracking opportunity thresholds (Rebound Chances & Potential Assists vs team pace/DRTG).

---

## 5. Free Local Feature Queue (Buildable Now on Existing Data - $0 Extra Spend)

1. Compute asymmetric `off_pace` vs `opp_def_pace_forced` splits directly from NBA play-by-play inside `intelligence/nba/`.
2. Add word-boundary sports-domain scoring in `intelligence/context/x_api_situational_feed.py` (`load_x_api_situational_pack`, `summarize_team_situational_flags`) and integrate `SF`/`CIN`/`DET`/`BUF`/`ATL`/`LAL` situational flags into pregame dossiers.
3. Preserve remaining `~$8.27` X API credit strictly for Sunday T-90m NFL inactives (`--max-budget-usd 1.25`) and T-30m NBA starting-lineup windows (`--max-budget-usd 0.60`).
