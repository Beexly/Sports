# X API v2 Metered NFL & NBA Analyst, Tracking & Situational Intel Harvest (2026-12-04)

This harvest used X API v2 pay-per-use read-only search (`GET /2/tweets/search/recent` + free `GET /2/usage/tweets`) with a hard `$2.75` safety cap out of Garrett's `$11.00` balance, leaving roughly `$8.27` reserved for live Sunday NFL and daily NBA pregame checks.

---

## 1. Verified Budget & Coverage Receipt

| Field | Verified Value |
| :--- | :--- |
| Max Budget Cap (`--max-budget-usd`) | `$2.75` |
| Estimated Deduplicated Spend | `$2.73` (`306` unique raw posts, `120` unique users billed across `8` calls) |
| Worst-Case Gross Spend | `$2.79` |
| X Usage Counter Delta (`/2/usage/tweets`) | `0 -> 274` out of `3,000,000` monthly cap |
| Signal-Classified Posts Retained | `172` (`110` NFL, `61` NBA, `1` cross-sport; `134` unclassified/off-topic posts quarantined offline) |
| Signal-Classified Accounts Profiled | `93` total (`18` seeded analysts active in classified signals, `75` newly discovered) |
| Engine JSON Feed | `data/engine/x_api_nfl_nba_situational_intel_2026_12_04.json` |
| Trainer JSONL Feed | `brain/feeds/2026-12-04/x_api_nfl_nba_situational_intel_2026_12_04.jsonl` |
| Engine Reader Module | `intelligence/context/x_api_situational_feed.py` |

---

## 2. Seeded & Newly Discovered Analysts Verified Active

### NFL Seeded Analysts Returning Classified Signals
- **Trench, NGS & Efficiency Chartists:** `@tejfbanalytics` (`9` classified posts / `20` raw; EPA, EPA/play, BlitzRate, PressureRate, PersonnelGrouping), `@throwthedamball` (`8` classified; OT/OG run & pass blocking, Interior DL & EDGE pass rush/run D, CB separation prevented), `@SharpFootball` (`4` classified / `10` raw; EPA, SnapShare, TimeToThrow), `@SamHoppen` (`4` classified / `11` raw; EPA, YPRR, RouteParticipation, aDOT), `@HaydenWinks` (`2` classified / `6` raw), `@Nate_Tice` (`1` classified / `6` raw), `@adamlevitan` (`1` classified / `3` raw), `@BrandonThornNFL` (`1` classified / `2` raw). *(Additional raw-harvested accounts such as `@benbbaldwin`, `@JoshNorris`, and `@TheHonestNFL` appeared in general commentary posts that were filtered out by strict signal gating.)*
- **Injury & Practice Context Insiders:** `@AdamSchefter` (`17` classified), `@RapSheet` (`15` classified), `@TomPelissero` (`2` classified).

### NBA Seeded Analysts Returning Classified Signals
- **Tracking, Impact & Pace/Rotation Analysts:** `@Tim_NBA` (`9` classified / `35` raw; BBall Index LEBRON luck splits, difficulty-adjusted Shot Making Efficiency, SOR, P&R coverage), `@FantasyLabsNBA` (`9` classified; live starting lineups and injury designations), `@KeithSmithNBA` (`2` classified / `24` raw; rotation/pace/B2B observations), `@automaticnba` (`2` classified / `8` raw; lineup minutes streaks, team defensive half-point records), `@inpredict` (`1` classified / `2` raw; pace/efficiency), `@kirkgoldsberry` (`1` classified; Efficiency Landscape), `@CrumpledJumper` (`1` classified; asymmetric offense vs defense pace).

### High-Value Newly Discovered Accounts Worth Promoting
- **NFL Discovery:** `@FootballGuy_Al` (DET rookie RT/DE pass-block win rate `93.9%` and edge pressure rate `15.5%` via SumerSports), `@tashanreed` (WAS LB `Sonny Styles` `16.7%` pressure rate per TruMedia), `@BirdsEyeView410` (BAL `37.0%` team pressure-rate breakdown), `@ParagonDolphins` (MIA `Chop Robinson` NFL-leading pressure rate tracking), `@firstroundmock` (blitz/TTT scouting), `@Fantasy4Casts` (dedicated NFL game weather forecasts).
- **NBA Discovery:** `@MCAnalyticsHQ` (free on/off teammate split tool when star players sit, e.g. `PHI` without Brown/Wade), `@AlexCaruso` (conditional player prop filters pairing rebound chances + potential assists with top pace/defense splits), `@Hawks_HomeCourt` (`PHI @ ATL` pace, net rating, steal generation & injury context), `@NickNBADraft` (rotations, paint/rim physicality scouting), `@SGP_Lab` (weather pricing distributions & normal-game SGP bias note).

*(Hardening note: offline reclassification over the `$2.73` raw harvest quarantined `134` generic chatter or off-topic keyword hits into `counts.quarantined_unclassified_posts`, eliminated substring `"wind"` inside `"practice window"` false-positives via word-boundary regexes, expanded `_TEAM_NAME_HINTS` to all `32` NFL + `30` NBA clubs, and added strict schema/freshness/sport-filter validation in `intelligence/context/x_api_situational_feed.py`.)*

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
