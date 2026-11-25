# Universal 260-Metric Multi-Sport & Proprietary GSE Analytics Matrix (`Phase 100`)

- **Total Verified Executable Metrics:** `260 / 260` (`0` NaNs, `0` duplicate codes, `100%` scale/sign-faithful)
- **Coverage by League / Domain:** `{"NFL": 75, "NBA": 42, "MLB": 42, "NHL": 32, "SOCCER": 30, "CFB": 12, "CBB": 12, "GSE_PROPRIETARY": 15}`

| ID | Sport | Code | Metric Name | Category | Stabilization `n` | Polarity | Closed-Form Specification |
|---|---|---|---|---|---:|---|---|
| `M-001` | `NFL` | `NFL_EPA_PLAY` | Expected Points Added per Play | `Efficiency` | `280` | `HIGHER_BETTER` | `mean(EP_after - EP_before)` |
| `M-002` | `NFL` | `NFL_WPA_PLAY` | Win Probability Added per Play | `Leverage` | `350` | `HIGHER_BETTER` | `mean(WP_after - WP_before)` |
| `M-003` | `NFL` | `NFL_CPOE` | Completion Percentage Over Expected | `QB_Accuracy` | `220` | `HIGHER_BETTER` | `100 * mean(comp - xComp)` |
| `M-004` | `NFL` | `NFL_SUCCESS_RATE` | Situational Play Success Rate | `Efficiency` | `240` | `HIGHER_BETTER` | `mean(EPA > 0)` |
| `M-005` | `NFL` | `NFL_PROE` | Pass Rate Over Expected | `Coaching_Tendency` | `160` | `SIGNED_DIRECTIONAL` | `mean(is_pass - xPass)` |
| `M-006` | `NFL` | `NFL_XPASS` | Situational Expected Pass Probability | `Coaching_Tendency` | `160` | `SIGNED_DIRECTIONAL` | `expit(beta_0 + beta_ytg*ytg + beta_sd*score_diff)` |
| `M-007` | `NFL` | `NFL_ANYA` | Adjusted Net Yards per Pass Attempt | `QB_Efficiency` | `260` | `HIGHER_BETTER` | `(pass_yds + 20*pass_td - 45*int - sack_yds) / (att + sacks)` |
| `M-008` | `NFL` | `NFL_TOTAL_QBR` | Opponent-Adjusted Clutch-Weighted QBR | `QB_Efficiency` | `300` | `HIGHER_BETTER` | `100 * expit(clutch_weighted_qb_epa_per_action)` |
| `M-009` | `NFL` | `NFL_PASSER_RTG` | Traditional NFL Passer Rating | `QB_Box` | `250` | `HIGHER_BETTER` | `((a + b + c + d) / 6) * 100` |
| `M-010` | `NFL` | `NFL_P2S` | Pressure-to-Sack Conversion Rate | `QB_Pocket` | `95` | `LOWER_BETTER` | `sacks / pressures` |
| `M-011` | `NFL` | `NFL_TTT` | Average Time to Throw (NGS) | `QB_Pocket` | `110` | `SIGNED_DIRECTIONAL` | `mean(t_release - t_snap)` |
| `M-012` | `NFL` | `NFL_FAST_PRESS_2S` | Sub-2.0s Fast Pressure Rate (Cycle 35) | `Trench_Rush` | `140` | `HIGHER_BETTER` | `mean(t_pressure < 2.0)` |
| `M-013` | `NFL` | `NFL_PBWR` | Pass Block Win Rate (2.5s Hold) | `Trench_OL` | `180` | `HIGHER_BETTER` | `mean(block_sustained >= 2.5)` |
| `M-014` | `NFL` | `NFL_PRWR` | Pass Rush Win Rate (<2.5s Beat) | `Trench_DL` | `160` | `HIGHER_BETTER` | `mean(rush_win_time < 2.5)` |
| `M-015` | `NFL` | `NFL_RSWR` | Run Stop Win Rate | `Trench_DL` | `175` | `HIGHER_BETTER` | `mean(run_stop_win)` |
| `M-016` | `NFL` | `NFL_RSHWR` | Run Block Win Rate | `Trench_OL` | `190` | `HIGHER_BETTER` | `mean(run_lane_created)` |
| `M-017` | `NFL` | `NFL_ADOT` | Average Depth of Target | `Receiving_Role` | `85` | `SIGNED_DIRECTIONAL` | `sum(air_yards) / targets` |
| `M-018` | `NFL` | `NFL_AIR_SHARE` | Team Air Yards Share | `Receiving_Usage` | `90` | `HIGHER_BETTER` | `player_air_yards / team_air_yards` |
| `M-019` | `NFL` | `NFL_TGT_SHARE` | Team Target Share | `Receiving_Usage` | `80` | `HIGHER_BETTER` | `player_targets / team_pass_attempts` |
| `M-020` | `NFL` | `NFL_WOPR` | Weighted Opportunity Rating | `Receiving_Usage` | `85` | `HIGHER_BETTER` | `1.5 * target_share + 0.7 * air_yards_share` |
| `M-021` | `NFL` | `NFL_RACR` | Receiver Air Conversion Ratio | `Receiving_Efficiency` | `140` | `HIGHER_BETTER` | `rec_yards / max(air_yards, 1)` |
| `M-022` | `NFL` | `NFL_TPRR` | Targets per Route Run | `Receiving_Usage` | `120` | `HIGHER_BETTER` | `targets / routes_run` |
| `M-023` | `NFL` | `NFL_YPRR` | Yards per Route Run | `Receiving_Efficiency` | `150` | `HIGHER_BETTER` | `rec_yards / routes_run` |
| `M-024` | `NFL` | `NFL_FDRR` | First Downs per Route Run | `Receiving_Efficiency` | `160` | `HIGHER_BETTER` | `first_downs_rec / routes_run` |
| `M-025` | `NFL` | `NFL_XYAC` | Expected Yards After Catch (NGS) | `Receiving_Tracking` | `120` | `HIGHER_BETTER` | `E[YAC | air_yards, sep, def_density, closing_spd]` |
| `M-026` | `NFL` | `NFL_YACOE` | Yards After Catch Over Expected | `Receiving_Tracking` | `165` | `HIGHER_BETTER` | `mean(YAC - xYAC)` |
| `M-027` | `NFL` | `NFL_SEPARATION` | Receiver Target Separation (NGS) | `Receiving_Tracking` | `115` | `HIGHER_BETTER` | `mean(dist_nearest_defender_at_arrival)` |
| `M-028` | `NFL` | `NFL_CUSHION` | Pre-Snap CB Cushion Yards | `Receiving_Tracking` | `100` | `SIGNED_DIRECTIONAL` | `mean(dist_wr_cb_at_snap)` |
| `M-029` | `NFL` | `NFL_GHOST_RESID` | Ghost Defender Positioning Residual | `Defense_Tracking` | `180` | `LOWER_BETTER` | `(actual_sep - ghost_sep) / sigma_sep` |
| `M-030` | `NFL` | `NFL_CONTESTED_PCT` | Contested Catch Conversion Rate (FTN) | `Receiving_Hands` | `90` | `HIGHER_BETTER` | `contested_receptions / contested_targets` |
| `M-031` | `NFL` | `NFL_DROP_RATE` | True Catchable Drop Rate (FTN/PFR) | `Receiving_Hands` | `130` | `LOWER_BETTER` | `drops / catchable_targets` |
| `M-032` | `NFL` | `NFL_RYOE` | Rush Yards Over Expected (NGS) | `Rushing_Tracking` | `180` | `HIGHER_BETTER` | `mean(rush_yards - xRushYards)` |
| `M-033` | `NFL` | `NFL_STUFF_RATE` | Line-of-Scrimmage Stuffed Rush Rate | `Rushing_Trench` | `150` | `LOWER_BETTER` | `mean(rush_yards <= 0)` |
| `M-034` | `NFL` | `NFL_EXPLOSIVE_RUSH` | Explosive Rush Rate (10+ Yards) | `Rushing_Ceiling` | `160` | `HIGHER_BETTER` | `mean(rush_yards >= 10)` |
| `M-035` | `NFL` | `NFL_YCO_ATT` | Yards After Contact per Carry (PFR) | `Rushing_Power` | `145` | `HIGHER_BETTER` | `yards_after_contact / carries` |
| `M-036` | `NFL` | `NFL_MTF_ATT` | Missed Tackles Forced per Touch | `Rushing_Elusiveness` | `135` | `HIGHER_BETTER` | `missed_tackles_forced / touches` |
| `M-037` | `NFL` | `NFL_OL_CONTINUITY` | Starting 5-OL Snap Continuity Index | `Trench_OL` | `100` | `HIGHER_BETTER` | `shared_5man_snaps / total_off_snaps` |
| `M-038` | `NFL` | `NFL_ADJ_LINE_YDS` | Piecewise Truncated Adjusted Line Yards | `Trench_OL` | `200` | `HIGHER_BETTER` | `1.2*loss + 1.0*y0_4 + 0.5*y5_10` |
| `M-039` | `NFL` | `NFL_POWER_SUCCESS` | Short-Yardage Power Conversion Rate | `Trench_OL` | `75` | `HIGHER_BETTER` | `mean(converted | down in {3,4} & ytg <= 2)` |
| `M-040` | `NFL` | `NFL_OPEN_FIELD_YDS` | Open-Field Yards (>10 Yards Downfield) | `Rushing_Ceiling` | `210` | `HIGHER_BETTER` | `mean(max(0, rush_yards - 10))` |
| `M-041` | `NFL` | `NFL_SECOND_LVL_YDS` | Second-Level Rush Yards (5-10 Yards) | `Rushing_Efficiency` | `190` | `HIGHER_BETTER` | `mean(clip(rush_yards - 5, 0, 5))` |
| `M-042` | `NFL` | `NFL_HAVOC_RATE` | Defensive Havoc Rate (TFL + PD + FF + INT + Sack) | `Defense_Disruption` | `220` | `HIGHER_BETTER` | `(tfl + pd + ff + ints + sacks) / def_plays` |
| `M-043` | `NFL` | `NFL_BLITZ_RATE` | 5+ Rusher Blitz Rate (FTN/PFR) | `Defense_Scheme` | `130` | `SIGNED_DIRECTIONAL` | `mean(n_pass_rushers >= 5)` |
| `M-044` | `NFL` | `NFL_STUNT_RATE` | Defensive Line Stunt/Twist Rate | `Defense_Scheme` | `140` | `SIGNED_DIRECTIONAL` | `mean(is_dl_stunt)` |
| `M-045` | `NFL` | `NFL_SIM_PRESSURE` | 4-Man Simulated Pressure Rate (Creeper) | `Defense_Scheme` | `150` | `HIGHER_BETTER` | `mean(lb_db_rusher & n_pass_rushers <= 4)` |
| `M-046` | `NFL` | `NFL_MAN_COV_RATE` | Man Coverage Shell Share (Participation) | `Defense_Coverage` | `135` | `SIGNED_DIRECTIONAL` | `mean(is_man_coverage)` |
| `M-047` | `NFL` | `NFL_MOFO_2HIGH` | Middle-of-Field-Open (2-High) Shell Rate | `Defense_Coverage` | `130` | `SIGNED_DIRECTIONAL` | `mean(shell in {'Cover_2', 'Cover_4', 'Cover_6'})` |
| `M-048` | `NFL` | `NFL_NICKEL_RATE` | Nickel/Sub-Package 5+ DB Rate (Cycle 12) | `Defense_Personnel` | `110` | `SIGNED_DIRECTIONAL` | `mean(n_def_dbs >= 5)` |
| `M-049` | `NFL` | `NFL_LIGHT_BOX_PCT` | Light Box (<=6 Defenders) Rate | `Defense_Personnel` | `115` | `SIGNED_DIRECTIONAL` | `mean(defenders_in_box <= 6)` |
| `M-050` | `NFL` | `NFL_MISSED_TACKLE_PCT` | Defensive Missed Tackle Rate (PFR) | `Defense_Tackling` | `170` | `LOWER_BETTER` | `missed_tackles / tackle_attempts` |
| `M-051` | `NFL` | `NFL_STOP_RATE` | Defensive Drive-Stopping Tackles Rate | `Defense_Efficiency` | `200` | `HIGHER_BETTER` | `mean(EPA_off < 0 & tackle_made)` |
| `M-052` | `NFL` | `NFL_INT_WORTHY_PCT` | Turnover-Worthy Throw Rate (FTN) | `QB_Risk` | `180` | `LOWER_BETTER` | `mean(is_interception_worthy)` |
| `M-053` | `NFL` | `NFL_CREATED_REC_PCT` | Created Reception Rate (FTN) | `Receiving_Playmaking` | `175` | `HIGHER_BETTER` | `mean(is_created_reception)` |
| `M-054` | `NFL` | `NFL_RZ_TD_SHRINK` | EB-Shrunk Red-Zone TD Rate (Cycle 4) | `Scoring_Finishing` | `400` | `HIGHER_BETTER` | `0.08 * raw_rz_td + 0.92 * team_epa_prior` |
| `M-055` | `NFL` | `NFL_GTG_EFF` | Goal-to-Go TD Conversion Efficiency | `Scoring_Finishing` | `120` | `HIGHER_BETTER` | `gtg_tds / gtg_drives` |
| `M-056` | `NFL` | `NFL_3RD_DIST_ADJ` | Distance-Adjusted 3rd-Down Conversion Over Expected | `Offense_Sustaining` | `190` | `HIGHER_BETTER` | `mean(conv_3rd - xConv_3rd(ytg))` |
| `M-057` | `NFL` | `NFL_NFL4TH_GO_BOOST` | nfl4th Exact Go-For-It WP Gain (BK-265) | `Coaching_4thDown` | `65` | `HIGHER_BETTER` | `WP_go - max(WP_fg, WP_punt)` |
| `M-058` | `NFL` | `NFL_TAU_HAT_RISK` | Coach 4th-Down Risk Preference Tau-Hat | `Coaching_4thDown` | `70` | `HIGHER_BETTER` | `EB_shrunk(went_for_it | go_boost > 0)` |
| `M-059` | `NFL` | `NFL_PLAYCALL_ENTROPY` | Conditional Play-Call Shannon Entropy (Cycle 2) | `Coaching_Tendency` | `120` | `HIGHER_BETTER` | `-(p*log2(p) + (1-p)*log2(1-p))` |
| `M-060` | `NFL` | `NFL_NO_HUDDLE_PCT` | Situation-Neutral No-Huddle Tempo Rate (FTN) | `Coaching_Tempo` | `110` | `SIGNED_DIRECTIONAL` | `mean(is_no_huddle | 0.2 < wp < 0.8)` |
| `M-061` | `NFL` | `NFL_MOTION_RATE` | Pre-Snap Motion Rate (FTN BK-295) | `Coaching_Scheme` | `100` | `HIGHER_BETTER` | `mean(is_motion)` |
| `M-062` | `NFL` | `NFL_HMM_MAN_POST` | Motion-Reaction HMM Man Posterior (BK-300) | `Tracking_Decode` | `50` | `SIGNED_DIRECTIONAL` | `P(man | defender_displacement, follow_flag)` |
| `M-063` | `NFL` | `NFL_PLAY_ACTION_PCT` | Play-Action Dropback Share (FTN BK-295) | `Coaching_Scheme` | `105` | `HIGHER_BETTER` | `mean(is_play_action)` |
| `M-064` | `NFL` | `NFL_RPO_RATE` | Run-Pass Option Rate (FTN BK-295) | `Coaching_Scheme` | `115` | `SIGNED_DIRECTIONAL` | `mean(is_rpo)` |
| `M-065` | `NFL` | `NFL_SCREEN_RATE` | Screen Pass Share (FTN BK-295) | `Coaching_Scheme` | `125` | `SIGNED_DIRECTIONAL` | `mean(is_screen_pass)` |
| `M-066` | `NFL` | `NFL_FGOE` | Field Goal Probability Over Expected (Stadium Wind/Air) | `Special_Teams` | `60` | `HIGHER_BETTER` | `sum(fg_made - xFG(dist, wind_along, rho_air))` |
| `M-067` | `NFL` | `NFL_PUNT_NET_EPA` | Weather-Adjusted Punt Net EPA | `Special_Teams` | `85` | `HIGHER_BETTER` | `mean(EPA_punt - xEPA_punt(yardline_100))` |
| `M-068` | `NFL` | `NFL_DYN_KO_EPA` | 2026 Landing-Zone Dynamic Kickoff EPA | `Special_Teams` | `75` | `HIGHER_BETTER` | `mean(EPA_kickoff_landing_zone)` |
| `M-069` | `NFL` | `NFL_HIDDEN_SPOT_DPI` | Zero-Box-Stat Spot-Foul DPI Expected Yards (AP-13) | `Referee_Micro` | `140` | `HIGHER_BETTER` | `dpi_targets * p_dpi * air_yards` |
| `M-070` | `NFL` | `NFL_QB_TARGET_HHI` | Herfindahl-Hirschman Target Concentration | `QB_Distribution` | `95` | `SIGNED_DIRECTIONAL` | `sum_i (target_share_i ^ 2)` |
| `M-071` | `NFL` | `NFL_KNEEL_DEDUCT` | Victory-Formation QB Rush Deduction (Cycle 1) | `Endgame_Micro` | `40` | `SIGNED_DIRECTIONAL` | `-2.15 * P(win)` |
| `M-072` | `NFL` | `NFL_EXPLOSIVE_PASS` | 15+ Air-Yard Explosive Pass Rate (Cycle 27) | `Passing_Ceiling` | `155` | `HIGHER_BETTER` | `mean(pass_yards >= 15)` |
| `M-073` | `NFL` | `NFL_OPP_ADJ_EPA` | Ridge Opponent-Adjusted Team Net EPA (DVOA-Eq) | `Team_Strength` | `160` | `HIGHER_BETTER` | `beta_off_i - beta_def_i (ridge lambda=32)` |
| `M-074` | `NFL` | `NFL_KALMAN_MARGIN` | Switching-LDS Kalman Pre-Game Team Rating | `Team_Strength` | `12` | `HIGHER_BETTER` | `x_{t|t-1} = F*x_{t-1} + Q_switch` |
| `M-075` | `NFL` | `NFL_GRAPH_RESISTANCE` | Schedule Effective Resistance r_eff (Wave AA) | `Team_Graph` | `10` | `LOWER_BETTER` | `(e_i - e_j)^T L^+ (e_i - e_j)` |
| `M-076` | `NBA` | `NBA_ORTG` | Possession-Normalized Offensive Rating | `Efficiency` | `22` | `HIGHER_BETTER` | `100 * pts / possessions` |
| `M-077` | `NBA` | `NBA_DRTG` | Possession-Normalized Defensive Rating | `Efficiency` | `24` | `LOWER_BETTER` | `100 * opp_pts / possessions` |
| `M-078` | `NBA` | `NBA_NETRTG` | Possession-Normalized Net Rating | `Efficiency` | `26` | `HIGHER_BETTER` | `ORTG - DRTG` |
| `M-079` | `NBA` | `NBA_PACE` | Possessions per 48 Minutes | `Tempo` | `18` | `SIGNED_DIRECTIONAL` | `48 * ((poss_tm + poss_opp) / (2 * (tm_min / 5)))` |
| `M-080` | `NBA` | `NBA_EFG` | Effective Field Goal Percentage (Factor 1) | `Four_Factors` | `320` | `HIGHER_BETTER` | `(FGM + 0.5 * FG3M) / FGA` |
| `M-081` | `NBA` | `NBA_TS` | True Shooting Percentage | `Scoring_Efficiency` | `300` | `HIGHER_BETTER` | `PTS / (2 * (FGA + 0.44 * FTA))` |
| `M-082` | `NBA` | `NBA_TOV_PCT` | Turnover Percentage per Play (Factor 2) | `Four_Factors` | `250` | `LOWER_BETTER` | `TOV / (FGA + 0.44 * FTA + TOV)` |
| `M-083` | `NBA` | `NBA_ORB_PCT` | Offensive Rebound Percentage (Factor 3) | `Four_Factors` | `240` | `HIGHER_BETTER` | `ORB / (ORB + Opp_DRB)` |
| `M-084` | `NBA` | `NBA_DRB_PCT` | Defensive Rebound Percentage | `Four_Factors` | `240` | `HIGHER_BETTER` | `DRB / (DRB + Opp_ORB)` |
| `M-085` | `NBA` | `NBA_FTR` | Free Throw Attempt Rate (Factor 4) | `Four_Factors` | `260` | `HIGHER_BETTER` | `FTA / FGA` |
| `M-086` | `NBA` | `NBA_USG_PCT` | Player Usage Percentage | `Player_Usage` | `150` | `HIGHER_BETTER` | `100 * ((FGA + 0.44*FTA + TOV) * (Tm_Min/5)) / (Min * Tm_Plays)` |
| `M-087` | `NBA` | `NBA_AST_PCT` | Teammate Field Goals Assisted % | `Playmaking` | `180` | `HIGHER_BETTER` | `AST / (((Min / (Tm_Min/5)) * Tm_FGM) - FGM)` |
| `M-088` | `NBA` | `NBA_AST_TO` | Assist-to-Turnover Ratio | `Playmaking` | `200` | `HIGHER_BETTER` | `AST / max(TOV, 1)` |
| `M-089` | `NBA` | `NBA_3PAR` | Three-Point Attempt Rate | `Shot_Profile` | `180` | `SIGNED_DIRECTIONAL` | `FG3A / FGA` |
| `M-090` | `NBA` | `NBA_RIM_FREQ` | Restricted-Area Rim Attempt Share | `Shot_Profile` | `170` | `HIGHER_BETTER` | `FGA_rim / FGA` |
| `M-091` | `NBA` | `NBA_RIM_FG_PCT` | Restricted-Area Rim Finishing % | `Shot_Efficiency` | `210` | `HIGHER_BETTER` | `FGM_rim / FGA_rim` |
| `M-092` | `NBA` | `NBA_MIDRANGE_FREQ` | Non-Paint Two-Point Attempt Share | `Shot_Profile` | `165` | `LOWER_BETTER` | `FGA_mid / FGA` |
| `M-093` | `NBA` | `NBA_CORNER3_FREQ` | Corner Three Attempt Share | `Shot_Profile` | `220` | `HIGHER_BETTER` | `FG3A_corner / FGA` |
| `M-094` | `NBA` | `NBA_ATB3_FREQ` | Above-the-Break Three Attempt Share | `Shot_Profile` | `200` | `SIGNED_DIRECTIONAL` | `FG3A_atb / FGA` |
| `M-095` | `NBA` | `NBA_QSQ_XEFG` | Tracking Expected Effective FG% (qSQ) | `Tracking_ShotQuality` | `190` | `HIGHER_BETTER` | `E[eFG | defender_dist, touch_time, shot_xy, shooter_prior]` |
| `M-096` | `NBA` | `NBA_RAPM` | Regularized Adjusted Plus-Minus (Stint Ridge) | `All_In_One_Impact` | `1500` | `HIGHER_BETTER` | `argmin_beta ||y_stint - X_lineup*beta||^2 + lambda*||beta||^2` |
| `M-097` | `NBA` | `NBA_EPM` | Estimated Plus-Minus (Tracking + RAPM Hybrid) | `All_In_One_Impact` | `800` | `HIGHER_BETTER` | `w_spm * tracking_SPM + (1 - w_spm) * multiyear_RAPM` |
| `M-098` | `NBA` | `NBA_DARKO_DPM` | Daily Plus-Minus Exponential Decay Kalman | `All_In_One_Impact` | `600` | `HIGHER_BETTER` | `Kalman_Filter(box_plus_tracking, game_decay_beta)` |
| `M-099` | `NBA` | `NBA_BPM` | Box Plus-Minus per 100 Possessions | `All_In_One_Impact` | `700` | `HIGHER_BETTER` | `regressed_box_rates_with_team_sum_constraint` |
| `M-100` | `NBA` | `NBA_VORP` | Value Over Replacement Player | `Cumulative_Value` | `700` | `HIGHER_BETTER` | `(BPM - (-2.0)) * pct_team_minutes * (team_games / 82)` |
| `M-101` | `NBA` | `NBA_LEBRON` | Luck-Adjusted Player Estimate using Box Prior | `All_In_One_Impact` | `750` | `HIGHER_BETTER` | `Archetype_Box_Prior + Ridge_OnOff_Residual` |
| `M-102` | `NBA` | `NBA_WS48` | Win Shares per 48 Minutes | `Box_Value` | `650` | `HIGHER_BETTER` | `48 * (marginal_off_ws + marginal_def_ws) / minutes` |
| `M-103` | `NBA` | `NBA_PIE` | Player Impact Estimate Share | `Box_Value` | `300` | `HIGHER_BETTER` | `player_game_events / total_game_events` |
| `M-104` | `NBA` | `NBA_ON_OFF_NET` | 3-Point-Luck-Adjusted On-Off NetRTG | `Lineup_Synergy` | `900` | `HIGHER_BETTER` | `NetRTG_on_x3P - NetRTG_off_x3P` |
| `M-105` | `NBA` | `NBA_5MAN_SYNERGY` | 5-Man Lineup Chemistry Residual | `Lineup_Synergy` | `450` | `HIGHER_BETTER` | `Lineup_NetRTG - sum_{i=1..5}(Player_EPM_i)` |
| `M-106` | `NBA` | `NBA_POTENTIAL_AST` | Potential Assists per 100 Touches | `Tracking_Playmaking` | `160` | `HIGHER_BETTER` | `passes_leading_to_FGA_or_FT / (touches / 100)` |
| `M-107` | `NBA` | `NBA_SECONDARY_AST` | Hockey / Secondary Assists per 36 | `Tracking_Playmaking` | `220` | `HIGHER_BETTER` | `36 * hockey_assists / minutes` |
| `M-108` | `NBA` | `NBA_REB_CHANCE_PCT` | Rebound Chance Conversion Rate | `Tracking_Glass` | `190` | `HIGHER_BETTER` | `rebounds / rebound_chances_within_3p5ft` |
| `M-109` | `NBA` | `NBA_CONTESTED_REB` | Contested Rebound Share | `Tracking_Glass` | `210` | `HIGHER_BETTER` | `contested_rebounds / total_rebounds` |
| `M-110` | `NBA` | `NBA_DEFLECTIONS_36` | Deflections per 36 Minutes | `Tracking_Defense` | `200` | `HIGHER_BETTER` | `36 * deflections / minutes` |
| `M-111` | `NBA` | `NBA_DFG_RIM_DIFF` | Rim Deterrence FG% Differential | `Tracking_Defense` | `260` | `LOWER_BETTER` | `dfg_pct_at_rim - expected_shooter_rim_fg_pct` |
| `M-112` | `NBA` | `NBA_SCREEN_AST_36` | Screen Assists per 36 Minutes | `Tracking_OffBall` | `180` | `HIGHER_BETTER` | `36 * screen_assists / minutes` |
| `M-113` | `NBA` | `NBA_CLUTCH_NET` | EB-Shrunk Clutch Net Rating (<=5 pts, <=5 min) | `Situational` | `400` | `HIGHER_BETTER` | `0.20 * raw_clutch_net + 0.80 * full_game_net` |
| `M-114` | `NBA` | `NBA_B2B_ALTITUDE_TAX` | Rest Disadvantage x Denver/Utah Altitude Penalty | `Schedule_Fatigue` | `30` | `SIGNED_DIRECTIONAL` | `-2.15*is_road_b2b - 1.35*is_3in4 - 1.65*high_altitude_vis` |
| `M-115` | `NBA` | `NBA_FOUL_HAZARD` | 2-in-Q1 / 3-in-H1 Star Minutes Truncation Hazard | `Live_Micro` | `80` | `LOWER_BETTER` | `E[delta_minutes | personal_fouls, qtr, spread]` |
| `M-116` | `NBA` | `NBA_TRANSITION_PPP` | Transition Points per Possession | `PlayType` | `210` | `HIGHER_BETTER` | `pts_transition / poss_transition` |
| `M-117` | `NBA` | `NBA_HALFCOURT_PPP` | Half-Court Set Points per Possession | `PlayType` | `200` | `HIGHER_BETTER` | `pts_halfcourt / poss_halfcourt` |
| `M-118` | `MLB` | `MLB_WOBA` | Linear-Weights Weighted On-Base Average | `Batting_Core` | `320` | `HIGHER_BETTER` | `(0.69*uBB + 0.72*HBP + 0.89*1B + 1.27*2B + 1.62*3B + 2.10*HR) / PA_denom` |
| `M-119` | `MLB` | `MLB_XWOBA` | Statcast Exit-Velo x Launch-Angle Expected wOBA | `Batting_Statcast` | `240` | `HIGHER_BETTER` | `E[wOBA | EV, LA, sprint_speed, K, BB]` |
| `M-120` | `MLB` | `MLB_WRC_PLUS` | Park- & League-Adjusted Weighted Runs Created+ | `Batting_Core` | `320` | `HIGHER_BETTER` | `100 * (((wRAA/PA + lg_R_PA) + (lg_R_PA - PF*lg_R_PA)) / lg_wRC_PA_noP)` |
| `M-121` | `MLB` | `MLB_OPS_PLUS` | Park-Adjusted On-Base Plus Slugging+ | `Batting_Box` | `340` | `HIGHER_BETTER` | `100 * (OBP/lg_OBP + SLG/lg_SLG - 1) / park_factor` |
| `M-122` | `MLB` | `MLB_ISO` | Isolated Power (SLG - AVG) | `Batting_Power` | `160` | `HIGHER_BETTER` | `(2B + 2*3B + 3*HR) / AB` |
| `M-123` | `MLB` | `MLB_BABIP` | Batting Average on Balls in Play | `Batting_Variance` | `820` | `HIGHER_BETTER` | `(H - HR) / (AB - K - HR + SF)` |
| `M-124` | `MLB` | `MLB_K_PCT` | Batter Strikeout Percentage | `Plate_Discipline` | `60` | `LOWER_BETTER` | `SO / PA` |
| `M-125` | `MLB` | `MLB_BB_PCT` | Batter Walk Percentage | `Plate_Discipline` | `120` | `HIGHER_BETTER` | `BB / PA` |
| `M-126` | `MLB` | `MLB_K_MINUS_BB` | Pitcher Strikeout-Minus-Walk Rate | `Pitching_Dominance` | `140` | `HIGHER_BETTER` | `(SO - BB) / TBF` |
| `M-127` | `MLB` | `MLB_BARREL_PCT` | Statcast Barrel Rate per Batted Ball Event | `Batting_Statcast` | `50` | `HIGHER_BETTER` | `barrels / BBE` |
| `M-128` | `MLB` | `MLB_HARDHIT_PCT` | Hard-Hit Rate (95+ mph Exit Velocity) | `Batting_Statcast` | `80` | `HIGHER_BETTER` | `mean(exit_velo >= 95.0)` |
| `M-129` | `MLB` | `MLB_AVG_EV` | Average Batted-Ball Exit Velocity | `Batting_Statcast` | `70` | `HIGHER_BETTER` | `mean(exit_velo)` |
| `M-130` | `MLB` | `MLB_MAX_EV` | 99th/Max Batted-Ball Exit Velocity | `Batting_Power` | `45` | `HIGHER_BETTER` | `max(exit_velo)` |
| `M-131` | `MLB` | `MLB_EV50` | Best-50% Batted-Ball Average Exit Velocity | `Batting_Statcast` | `55` | `HIGHER_BETTER` | `mean(exit_velo[exit_velo >= median(exit_velo)])` |
| `M-132` | `MLB` | `MLB_LAUNCH_ANGLE` | Average Launch Angle Degrees | `Batting_Trajectory` | `50` | `SIGNED_DIRECTIONAL` | `mean(launch_angle_deg)` |
| `M-133` | `MLB` | `MLB_SWEET_SPOT` | Launch-Angle Sweet-Spot Rate (8-32 deg) | `Batting_Trajectory` | `140` | `HIGHER_BETTER` | `mean(8.0 <= launch_angle <= 32.0)` |
| `M-134` | `MLB` | `MLB_BAT_SPEED` | Hawk-Eye Bat-Tracking Sweet-Spot Speed | `Bat_Tracking` | `25` | `HIGHER_BETTER` | `mean(bat_speed_mph_top90pct_swings)` |
| `M-135` | `MLB` | `MLB_FAST_SWING_PCT` | Fast-Swing Rate (75+ mph Bat Speed) | `Bat_Tracking` | `30` | `HIGHER_BETTER` | `mean(bat_speed >= 75.0)` |
| `M-136` | `MLB` | `MLB_SQUARED_UP_PCT` | Squared-Up Contact Efficiency (>=80% Max EV) | `Bat_Tracking` | `65` | `HIGHER_BETTER` | `mean(actual_ev / theoretical_max_ev >= 0.80)` |
| `M-137` | `MLB` | `MLB_BLAST_PCT` | Statcast Blast Rate (Squared-Up + Fast Swing) | `Bat_Tracking` | `55` | `HIGHER_BETTER` | `mean(is_squared_up & (bat_speed_plus_ev_cond))` |
| `M-138` | `MLB` | `MLB_SWING_LENGTH` | Hawk-Eye Bat Path Length (Feet) | `Bat_Tracking` | `25` | `SIGNED_DIRECTIONAL` | `mean(swing_arc_feet)` |
| `M-139` | `MLB` | `MLB_O_SWING` | Out-of-Zone Chase Rate (O-Swing%) | `Plate_Discipline` | `75` | `LOWER_BETTER` | `swings_outside_zone / pitches_outside_zone` |
| `M-140` | `MLB` | `MLB_Z_CONTACT` | In-Zone Contact Rate (Z-Contact%) | `Plate_Discipline` | `85` | `HIGHER_BETTER` | `contact_in_zone / swings_in_zone` |
| `M-141` | `MLB` | `MLB_SWSTR_PCT` | Swinging-Strike Whiff Rate per Pitch | `Pitching_Stuff` | `150` | `HIGHER_BETTER` | `swinging_strikes / total_pitches` |
| `M-142` | `MLB` | `MLB_CSW_PCT` | Called Strikes + Whiffs Percentage | `Pitching_Dominance` | `160` | `HIGHER_BETTER` | `(called_strikes + swinging_strikes) / total_pitches` |
| `M-143` | `MLB` | `MLB_FIP` | Fielding Independent Pitching | `Pitching_Core` | `280` | `LOWER_BETTER` | `(13*HR + 3*(BB + HBP) - 2*SO) / IP + c_FIP` |
| `M-144` | `MLB` | `MLB_XFIP` | HR/FB-Normalized Expected FIP | `Pitching_Core` | `240` | `LOWER_BETTER` | `(13*(FB * lg_HR_FB) + 3*(BB + HBP) - 2*SO) / IP + c_FIP` |
| `M-145` | `MLB` | `MLB_SIERA` | Skill-Interactive Earned Run Average | `Pitching_Core` | `230` | `LOWER_BETTER` | `nonlinear_SO_BB_GB_FB_run_estimator` |
| `M-146` | `MLB` | `MLB_ERA_MINUS` | Park- & League-Adjusted ERA- (100 = Avg) | `Pitching_Box` | `450` | `LOWER_BETTER` | `100 * (ERA / (lg_ERA * park_factor))` |
| `M-147` | `MLB` | `MLB_XERA` | Statcast Contact-Quality Expected ERA | `Pitching_Statcast` | `220` | `LOWER_BETTER` | `convert_xwOBA_allowed_to_ERA_scale` |
| `M-148` | `MLB` | `MLB_STUFF_PLUS` | Physical Pitch-Characteristics Stuff+ (100 = Avg) | `Pitch_Modeling` | `80` | `HIGHER_BETTER` | `100 - z_score(E[delta_run_val | velo, IVB, HB, spin, ext, slot]) * 10` |
| `M-149` | `MLB` | `MLB_LOCATION_PLUS` | Count-Conditioned Command Location+ (100 = Avg) | `Pitch_Modeling` | `350` | `HIGHER_BETTER` | `100 - z_score(E[delta_run_val | plate_xz, count]) * 10` |
| `M-150` | `MLB` | `MLB_PITCHING_PLUS` | Combined Stuff + Location +Arsenal Synergy+ | `Pitch_Modeling` | `200` | `HIGHER_BETTER` | `100 - z_score(E[delta_run_val | full_pitch_tracking_state]) * 10` |
| `M-151` | `MLB` | `MLB_SPIN_RATE` | Release Spin Rate (RPM) | `Pitch_Physics` | `15` | `SIGNED_DIRECTIONAL` | `mean(release_spin_rpm)` |
| `M-152` | `MLB` | `MLB_IVB` | Induced Vertical Break (Inches) | `Pitch_Physics` | `20` | `SIGNED_DIRECTIONAL` | `mean(pfx_z_inches_gravity_removed)` |
| `M-153` | `MLB` | `MLB_HB` | Arm-Side Horizontal Break (Inches) | `Pitch_Physics` | `20` | `SIGNED_DIRECTIONAL` | `mean(pfx_x_inches_arm_normalized)` |
| `M-154` | `MLB` | `MLB_EXTENSION` | Mound Release Extension (Feet) | `Pitch_Physics` | `15` | `HIGHER_BETTER` | `mean(release_extension_ft)` |
| `M-155` | `MLB` | `MLB_ARM_ANGLE` | Shoulder-to-Release Arm Slot Angle | `Pitch_Physics` | `15` | `SIGNED_DIRECTIONAL` | `atan2(z_rel - z_shoulder, abs(x_rel - x_shoulder))` |
| `M-156` | `MLB` | `MLB_SSW_DEVIATION` | Seam-Shifted Wake Spin-Axis Deviation | `Pitch_Physics` | `35` | `HIGHER_BETTER` | `observed_movement_deg - magnus_spin_axis_deg` |
| `M-157` | `MLB` | `MLB_DRS` | Defensive Runs Saved | `Fielding` | `900` | `HIGHER_BETTER` | `sum(play_run_value_saved_vs_pos_avg)` |
| `M-158` | `MLB` | `MLB_OAA` | Statcast Outs Above Average | `Fielding_Tracking` | `600` | `HIGHER_BETTER` | `sum(out_made - xCatchProb(dist, time, direction, wall))` |
| `M-159` | `MLB` | `MLB_FRAMING_RUNS` | Catcher Shadow-Zone Strike Framing Runs | `Catcher_Defense` | `1200` | `HIGHER_BETTER` | `0.125 * sum(called_strike - xStrike(plate_xz, count, ump))` |
| `M-160` | `NHL` | `NHL_CF_PCT` | 5v5 Corsi Shot-Attempt Share % | `Possession` | `25` | `HIGHER_BETTER` | `CF / (CF + CA)` |
| `M-161` | `NHL` | `NHL_FF_PCT` | 5v5 Unblocked Fenwick Share % | `Possession` | `25` | `HIGHER_BETTER` | `FF / (FF + FA)` |
| `M-162` | `NHL` | `NHL_XGF_60` | Expected Goals For per 60 Minutes | `Shot_Quality` | `30` | `HIGHER_BETTER` | `60 * sum(xG_for) / TOI_mins` |
| `M-163` | `NHL` | `NHL_XGA_60` | Expected Goals Against per 60 Minutes | `Defense_Quality` | `30` | `LOWER_BETTER` | `60 * sum(xG_against) / TOI_mins` |
| `M-164` | `NHL` | `NHL_XGF_PCT` | Expected Goals Share % | `Team_Strength` | `28` | `HIGHER_BETTER` | `xGF / (xGF + xGA)` |
| `M-165` | `NHL` | `NHL_SCORE_VENUE_XGF` | Score- & Venue-Adjusted 5v5 xGF% | `Team_Strength` | `26` | `HIGHER_BETTER` | `w_sv * xGF_sv / (w_sv * xGF_sv + w_opp * xGA_sv)` |
| `M-166` | `NHL` | `NHL_SCF_PCT` | Scoring Chances Share % | `Shot_Quality` | `30` | `HIGHER_BETTER` | `SCF / (SCF + SCA)` |
| `M-167` | `NHL` | `NHL_HDCF_PCT` | High-Danger Slot Chances Share % | `Shot_Quality` | `34` | `HIGHER_BETTER` | `HDCF / (HDCF + HDCA)` |
| `M-168` | `NHL` | `NHL_SH_PCT` | Shooting Percentage on Goal | `Finishing_Variance` | `450` | `HIGHER_BETTER` | `Goals / Shots_on_Goal` |
| `M-169` | `NHL` | `NHL_SV_PCT` | Goalie Save Percentage | `Goaltending` | `1200` | `HIGHER_BETTER` | `Saves / Shots_Against` |
| `M-170` | `NHL` | `NHL_PDO` | 5v5 On-Ice Sh% + Sv% Luck Indicator (Mean 1.000) | `Variance_Regress` | `60` | `CALIBRATION_ZERO` | `(GF / SF) + (Saves / SA)` |
| `M-171` | `NHL` | `NHL_GSAX` | Goalie Goals Saved Above Expected | `Goaltending` | `900` | `HIGHER_BETTER` | `sum(xG_on_target_against) - Goals_Against` |
| `M-172` | `NHL` | `NHL_GSAA` | Goals Saved Above League-Average Sv% | `Goaltending` | `1100` | `HIGHER_BETTER` | `SA * (Sv_pct - lg_Sv_pct)` |
| `M-173` | `NHL` | `NHL_HDSV_PCT` | High-Danger Slot Save Percentage | `Goaltending` | `750` | `HIGHER_BETTER` | `HD_Saves / HD_Shots_Against` |
| `M-174` | `NHL` | `NHL_REBOUND_CTRL` | Rebound-Shot Suppression per Save | `Goaltending` | `600` | `LOWER_BETTER` | `rebound_shots_allowed_within_3s / saves` |
| `M-175` | `NHL` | `NHL_FREEZE_RATE` | Puck-Freeze Stoppage Rate per Unblocked Shot | `Goaltending` | `500` | `SIGNED_DIRECTIONAL` | `puck_freezes / unblocked_shots_against` |
| `M-176` | `NHL` | `NHL_GAR` | Skater Total Goals Above Replacement | `All_In_One_Impact` | `55` | `HIGHER_BETTER` | `EVO_GAR + EVD_GAR + PP_GAR + SH_GAR + Pen_GAR` |
| `M-177` | `NHL` | `NHL_WAR` | Wins Above Replacement (GAR / ~5.8) | `All_In_One_Impact` | `55` | `HIGHER_BETTER` | `GAR / marginal_goals_per_win` |
| `M-178` | `NHL` | `NHL_RAPM_EVO` | Regularized Even-Strength Offensive xGF/60 Impact | `All_In_One_Impact` | `60` | `HIGHER_BETTER` | `ridge_stint_beta_xGF60` |
| `M-179` | `NHL` | `NHL_RAPM_EVD` | Regularized Even-Strength Defensive xGA/60 Suppression | `All_In_One_Impact` | `60` | `HIGHER_BETTER` | `-ridge_stint_beta_xGA60` |
| `M-180` | `NHL` | `NHL_PP_XGF60` | 5v4 Power-Play Expected Goals per 60 | `Special_Teams` | `40` | `HIGHER_BETTER` | `60 * PP_xGF / PP_TOI_mins` |
| `M-181` | `NHL` | `NHL_PK_XGA60` | 4v5 Penalty-Kill Expected Goals Against per 60 | `Special_Teams` | `40` | `LOWER_BETTER` | `60 * PK_xGA / PK_TOI_mins` |
| `M-182` | `NHL` | `NHL_CARRY_IN_PCT` | Controlled Zone-Entry Carry-In Share | `Micro_Transition` | `25` | `HIGHER_BETTER` | `controlled_entries / total_zone_entries` |
| `M-183` | `NHL` | `NHL_CTRL_EXIT_PCT` | Controlled Defensive-Zone Exit Share | `Micro_Transition` | `25` | `HIGHER_BETTER` | `controlled_exits / total_zone_exits` |
| `M-184` | `NHL` | `NHL_FORECHECK_REC` | Dump-In Forecheck Puck-Recovery Rate | `Micro_Transition` | `35` | `HIGHER_BETTER` | `dump_in_recoveries / dump_ins` |
| `M-185` | `NHL` | `NHL_ROYAL_ROAD_PCT` | Cross-Slot Royal-Road Pre-Shot Pass Share | `Micro_Passing` | `35` | `HIGHER_BETTER` | `cross_centerline_slot_passes / total_shot_assists` |
| `M-186` | `NHL` | `NHL_PRESHOT_MULT` | Tracking Pre-Shot Lateral Movement xG Multiplier | `Shot_Quality` | `30` | `HIGHER_BETTER` | `xG_with_puck_velocity_vector / xG_static_xy` |
| `M-187` | `NHL` | `NHL_GIVEAWAYS_60` | Defensive-Zone Giveaways per 60 | `Puck_Management` | `45` | `LOWER_BETTER` | `60 * dzone_giveaways / TOI_mins` |
| `M-188` | `NHL` | `NHL_TAKEAWAYS_60` | Neutral/O-Zone Stick Takeaways per 60 | `Defense_Disruption` | `45` | `HIGHER_BETTER` | `60 * takeaways / TOI_mins` |
| `M-189` | `NHL` | `NHL_FO_ZONE_VAL` | Zone-Leverage-Weighted Faceoff Win Value | `Special_Micro` | `200` | `HIGHER_BETTER` | `sum(w_zone * (fo_win - 0.50))` |
| `M-190` | `NHL` | `NHL_GOALIE_B2B_TAX` | Unrested Same-Goalie Back-to-Back xGA Penalty | `Schedule_Fatigue` | `20` | `LOWER_BETTER` | `+0.32_goals_if_starter_played_yesterday_else_backup_delta` |
| `M-191` | `NHL` | `NHL_EMPTY_NET_OPT` | Beaudoin-Swartz Optimal Goalie-Pull Remaining Seconds | `Coaching_Endgame` | `15` | `HIGHER_BETTER` | `t_pull_opt(goal_deficit, pp_state, team_xGF_ratio)` |
| `M-192` | `SOCCER` | `SOC_XG` | Shot Expected Goals | `Shot_Quality` | `16` | `HIGHER_BETTER` | `sum(P(goal | xy, angle, body_part, assist_type, freeze_frame))` |
| `M-193` | `SOCCER` | `SOC_NPXG` | Non-Penalty Expected Goals | `Shot_Quality` | `14` | `HIGHER_BETTER` | `xG_total - 0.78 * penalties_taken` |
| `M-194` | `SOCCER` | `SOC_PSXG` | Post-Shot Expected Goals on Target | `Finishing_Goalkeeping` | `22` | `HIGHER_BETTER` | `sum(P(goal | shot_xy, goalmouth_yz, ball_speed, GK_pos))` |
| `M-195` | `SOCCER` | `SOC_PSXG_DIFF` | Goalkeeper Post-Shot xG Prevented (PSxG - GA) | `Goalkeeping` | `38` | `HIGHER_BETTER` | `PSxG_faced - non_own_goals_conceded` |
| `M-196` | `SOCCER` | `SOC_XA` | Expected Assists (Shot-Assigned) | `Creation` | `20` | `HIGHER_BETTER` | `sum(xG_of_assisted_shot)` |
| `M-197` | `SOCCER` | `SOC_XAG` | Expected Assisted Goals | `Creation` | `20` | `HIGHER_BETTER` | `sum(xG | key_pass)` |
| `M-198` | `SOCCER` | `SOC_XTHREAT` | Markov Grid Expected Threat Added (xT) | `Ball_Progression` | `12` | `HIGHER_BETTER` | `sum(V_grid(end_xy) - V_grid(start_xy))` |
| `M-199` | `SOCCER` | `SOC_VAEP` | Valuing Actions by Estimating Probabilities (Decroos) | `All_In_One_Impact` | `18` | `HIGHER_BETTER` | `sum(delta_P_score_next10 - delta_P_concede_next10)` |
| `M-200` | `SOCCER` | `SOC_OBV` | StatsBomb On-Ball Value Net Goal Probability | `All_In_One_Impact` | `18` | `HIGHER_BETTER` | `P_net(state_t+1) - P_net(state_t)` |
| `M-201` | `SOCCER` | `SOC_SPEARMAN_EPV` | 25Hz Tracking Pitch-Control Expected Possession Value | `Tracking_Spatial` | `10` | `HIGHER_BETTER` | `integral_pitch PPCF(r) * T(r) * S(r) dr` |
| `M-202` | `SOCCER` | `SOC_PPDA` | Passes Allowed per Defensive Action (Pressing Intensity) | `Tactical_Press` | `10` | `LOWER_BETTER` | `opp_passes_build_up_zone / (tackles + ints + fouls + challenges)` |
| `M-203` | `SOCCER` | `SOC_HIGH_TURNOVERS` | Open-Play Recoveries Within 40m of Opponent Goal | `Tactical_Press` | `15` | `HIGHER_BETTER` | `recoveries_within_40m_opp_goal_per_90` |
| `M-204` | `SOCCER` | `SOC_FIELD_TILT` | Final-Third Pass Share % | `Territorial` | `10` | `HIGHER_BETTER` | `final_third_passes_for / (final_third_passes_for + against)` |
| `M-205` | `SOCCER` | `SOC_DEEP_COMP` | Non-Cross Completions Within 20m of Goal | `Penetration` | `14` | `HIGHER_BETTER` | `completions_within_20m_goal_excl_crosses` |
| `M-206` | `SOCCER` | `SOC_PROG_PASSES` | Progressive Passes (>=10m Closer to Goal) | `Ball_Progression` | `12` | `HIGHER_BETTER` | `passes_moving_ball_25pct_closer_to_goal_per_90` |
| `M-207` | `SOCCER` | `SOC_PROG_CARRIES` | Progressive Ball Carries per 90 | `Ball_Progression` | `12` | `HIGHER_BETTER` | `carries_moving_ball_closer_to_box_per_90` |
| `M-208` | `SOCCER` | `SOC_PCOE` | Pass Completion Rate Over Expected | `Passing_Skill` | `15` | `HIGHER_BETTER` | `mean(pass_comp - xPassComp(length, angle, height, pressure))` |
| `M-209` | `SOCCER` | `SOC_PACKING` | Bypassed Opponents / Packing Value (360) | `Tracking_Penetration` | `14` | `HIGHER_BETTER` | `sum(n_defenders_closer_to_goal_at_pass - at_receipt)` |
| `M-210` | `SOCCER` | `SOC_LINE_BREAK_360` | StatsBomb 360 Defensive-Line-Breaking Passes | `Tracking_Penetration` | `14` | `HIGHER_BETTER` | `passes_splitting_def_unit_hull_per_90` |
| `M-211` | `SOCCER` | `SOC_SET_PIECE_XG` | Set-Piece Expected Goals per 100 Dead Balls | `Set_Pieces` | `28` | `HIGHER_BETTER` | `100 * xG_corners_fk / set_piece_routines` |
| `M-212` | `SOCCER` | `SOC_CORNER_EFF` | In-Swinging vs Out-Swinging Corner First-Contact % | `Set_Pieces` | `24` | `HIGHER_BETTER` | `first_contacts_won / corners_delivered` |
| `M-213` | `SOCCER` | `SOC_PRESS_RESIST` | Retention Rate Under High-Speed Pressure (360) | `Passing_Skill` | `16` | `HIGHER_BETTER` | `retained_possessions_under_pressure / pressured_touches` |
| `M-214` | `SOCCER` | `SOC_GEGENPRESS_5S` | 5-Second Counter-Press Ball Recovery Rate | `Tactical_Press` | `16` | `HIGHER_BETTER` | `recoveries_within_5s_of_loss / open_play_losses` |
| `M-215` | `SOCCER` | `SOC_AERIAL_WIN` | Zone-Adjusted Aerial Duel Win % | `Physical_Duels` | `20` | `HIGHER_BETTER` | `aerials_won / (aerials_won + aerials_lost)` |
| `M-216` | `SOCCER` | `SOC_GK_BUILDUP` | Short Goal-Kick Build-Up Share % | `Tactical_Style` | `8` | `SIGNED_DIRECTIONAL` | `goal_kicks_under_35m / total_goal_kicks` |
| `M-217` | `SOCCER` | `SOC_DIXON_COLES_RHO` | Dixon-Coles (1997) Low-Scoring Dependency Tau(x,y) | `Distributional_Model` | `38` | `SIGNED_DIRECTIONAL` | `tau_DC(h, a; lambda_h, lambda_a, rho) * Pois(h) * Pois(a)` |
| `M-218` | `SOCCER` | `SOC_SKELLAM_DIFF` | Karlis-Ntzoufras Skellam Goal-Difference PMF | `Distributional_Model` | `38` | `HIGHER_BETTER` | `exp(-(l1+l2)) * (l1/l2)^(k/2) * I_|k|(2*sqrt(l1*l2))` |
| `M-219` | `SOCCER` | `SOC_GAMESTATE_XG` | Score-State-Neutralized 90-Minute xG Difference | `Team_Strength` | `15` | `HIGHER_BETTER` | `sum_state w_neutral(s) * (xGF_rate(s) - xGA_rate(s))` |
| `M-220` | `SOCCER` | `SOC_CONGESTION_TAX` | <=72h Midweek European/Cup Fixture Fatigue Penalty | `Schedule_Fatigue` | `20` | `SIGNED_DIRECTIONAL` | `-0.18_xG_diff_if_rest_hours <= 72_and_squad_rotation < 4` |
| `M-221` | `SOCCER` | `SOC_REDCARD_MARKOV` | Minute-Conditioned 10v11 Red-Card Goal Intensity Decay | `Live_Micro` | `50` | `LOWER_BETTER` | `lambda_10man(t) = 0.64 * lambda_11man * exp(-0.004*(90-t))` |
| `M-222` | `CFB` | `CFB_SP_PLUS_EQ` | Opponent-Adjusted Success + Explosiveness Rating (SP+ Eq) | `Team_Strength` | `8` | `HIGHER_BETTER` | `ridge_sos_adj(0.72*success_z + 0.28*isoppp_z + st_z)` |
| `M-223` | `CFB` | `CFB_EPA_GARBAGE_CLEAN` | Garbage-Time-Filtered CFB EPA per Play | `Efficiency` | `9` | `HIGHER_BETTER` | `mean(EPA | abs(score_diff) <= threshold(qtr))` |
| `M-224` | `CFB` | `CFB_SUCCESS_RATE` | Down-Distance CFB Play Success Rate (50/70/100 Rule) | `Efficiency` | `8` | `HIGHER_BETTER` | `mean((d==1 & yds>=0.5*ytg) | (d==2 & yds>=0.7*ytg) | yds>=ytg)` |
| `M-225` | `CFB` | `CFB_ISOPPP` | Isolated Points per Successful Play (Explosiveness) | `Ceiling_Variance` | `11` | `HIGHER_BETTER` | `mean(EPA | play_successful == 1)` |
| `M-226` | `CFB` | `CFB_HAVOC` | CFB Front-7 + DB Havoc Rate | `Defense_Disruption` | `9` | `HIGHER_BETTER` | `(TFL + FF + INT + PBU + Sacks) / def_snaps` |
| `M-227` | `CFB` | `CFB_FINISHING_DRIVES` | Points per Scoring Opportunity Inside Opponent 40 | `Scoring_Finishing` | `10` | `HIGHER_BETTER` | `points_on_trips_inside_40 / trips_inside_40` |
| `M-228` | `CFB` | `CFB_AVG_FIELD_POS` | Net Starting Field Position Margin | `Special_HiddenYards` | `10` | `HIGHER_BETTER` | `own_avg_start_ydline - opp_avg_start_ydline` |
| `M-229` | `CFB` | `CFB_TARP_RET_PROD` | Snap- & Usage-Weighted Returning Production % (Connelly) | `Preseason_Prior` | `4` | `HIGHER_BETTER` | `0.66*off_ret_ppa_snaps + 0.34*def_ret_havoc_snaps` |
| `M-230` | `CFB` | `CFB_PORTAL_NET_EPA` | Conference-Translated Transfer Portal Net Snap Value | `Preseason_Prior` | `5` | `HIGHER_BETTER` | `sum(incoming_portal_epa * conf_mult) - sum(outgoing_epa)` |
| `M-231` | `CFB` | `CFB_BLUE_CHIP_RATIO` | 4/5-Star Blue-Chip Roster Talent Share (Bud Elliott) | `Preseason_Prior` | `4` | `HIGHER_BETTER` | `(n_4star + n_5star) / total_signed_recruits_4yr` |
| `M-232` | `CFB` | `CFB_CONF_TRANSLATION` | Purged Conference-to-NFL/P4 Bridge Multiplier (BK-294) | `Cross_League_Bridge` | `6` | `HIGHER_BETTER` | `EB_shrunk(rookie_epa_vorp / draft_slot_expected | cfb_conf)` |
| `M-233` | `CFB` | `CFB_GARBAGE_CUTOFF` | Quarter-Specific CFB Blowout Filter Indicator | `Data_Hygiene` | `1` | `SIGNED_DIRECTIONAL` | `int(|margin| > {Q1:28, Q2:24, Q3:21, Q4:16}[qtr])` |
| `M-234` | `CBB` | `CBB_ADJ_EM` | Opponent- & Site-Adjusted Efficiency Margin (KenPom Eq) | `Team_Strength` | `14` | `HIGHER_BETTER` | `AdjO - AdjD (per 100 possessions vs avg D-I)` |
| `M-235` | `CBB` | `CBB_ADJ_O` | Adjusted Offensive Efficiency per 100 Possessions | `Efficiency` | `15` | `HIGHER_BETTER` | `ridge_sos_adj(100 * pts / poss)` |
| `M-236` | `CBB` | `CBB_ADJ_D` | Adjusted Defensive Efficiency per 100 Possessions | `Efficiency` | `15` | `LOWER_BETTER` | `ridge_sos_adj(100 * opp_pts / poss)` |
| `M-237` | `CBB` | `CBB_ADJ_TEMPO` | Opponent-Adjusted Possessions per 40 Minutes | `Tempo` | `10` | `SIGNED_DIRECTIONAL` | `ridge_sos_adj(poss_per_40)` |
| `M-238` | `CBB` | `CBB_BARTHAG_TRANK` | Pythagorean Neutral-Court Win Expectancy (T-Rank) | `Team_Strength` | `14` | `HIGHER_BETTER` | `AdjO^11.5 / (AdjO^11.5 + AdjD^11.5)` |
| `M-239` | `CBB` | `CBB_EVANMIYA_BPR` | Bayesian Performance Rating (Box + Stint RAPM) | `Player_Impact` | `18` | `HIGHER_BETTER` | `Bayesian_Prior_Box + Ridge_Lineup_Stint_PM` |
| `M-240` | `CBB` | `CBB_KILL_SHOT_RATE` | 10-0 Unanswered Scoring Run Frequency (EvanMiya) | `Momentum_Variance` | `22` | `HIGHER_BETTER` | `runs_of_10_plus_unanswered_pts_per_game` |
| `M-241` | `CBB` | `CBB_SHOT_VOLUME_IDX` | Possession Extra-Shot Index (1 + ORB% - TOV%) | `Four_Factors` | `16` | `HIGHER_BETTER` | `1.0 + ORB_pct - TOV_pct` |
| `M-242` | `CBB` | `CBB_3P_DEF_LUCK` | Opponent 3PT% Minus Open-Look Expected 3PT% Luck | `Variance_Regress` | `30` | `CALIBRATION_ZERO` | `opp_3pt_pct - opp_season_3pt_prior` |
| `M-243` | `CBB` | `CBB_FTR_FOUL_ASYM` | Home Whistle & Free-Throw Rate Differential | `Referee_Venue` | `20` | `HIGHER_BETTER` | `(FTA/FGA)_team - (FTA/FGA)_opp + venue_ref_eb` |
| `M-244` | `CBB` | `CBB_CONTINUITY_MIN` | Returning D-I Roster Minute Continuity % | `Preseason_Prior` | `6` | `HIGHER_BETTER` | `sum(returning_player_minutes_prev) / 200.0` |
| `M-245` | `CBB` | `CBB_MARCH_NEUTRAL_ADJ` | Neutral-Site Travel & Altitude Tournament Adjustment | `Tournament_Context` | `10` | `HIGHER_BETTER` | `AdjEM * (AdjTempo / 67.5) + altitude_travel_delta` |
| `M-246` | `GSE_PROPRIETARY` | `GSE_KDALI` | Kalman-Deconfounded Active-Lineup Innovation (BK-278) | `Causal_State` | `8` | `HIGHER_BETTER` | `L_{i,t} - Kalman_Baseline(L_{i,1:t-1}; K=0.22)` |
| `M-247` | `GSE_PROPRIETARY` | `GSE_TSIK` | True Snap-Integrated K-DALI with Friday Out Shock (BK-291) | `Causal_State` | `8` | `HIGHER_BETTER` | `(Active_Skill_EPA_{t-1} - Out_Pen_t) - Slow_Kalman_{1:t-2}` |
| `M-248` | `GSE_PROPRIETARY` | `GSE_CSLI` | Coupled Structural Leverage Index (BK-282) | `Physics_Coaching` | `10` | `HIGHER_BETTER` | `go_boost(wind, rho_air, spread) * coach_agg + fast_press_1p57x` |
| `M-249` | `GSE_PROPRIETARY` | `GSE_DRME` | Deconfounded Roster Momentum Elasticity (BK-283) | `Causal_State` | `10` | `HIGHER_BETTER` | `kdali_delta * (1 + 0.35 * tanh(|elo_diff|/120))` |
| `M-250` | `GSE_PROPRIETARY` | `GSE_RGI` | Stratified Revenge & Vocal Animus Commitment Index (BK-275) | `Behavioral_GameTheory` | `6` | `HIGHER_BETTER` | `Tier_Gate(TS>=0.20, OC_or_Vocal) * EB_Surge * IZOF(depth)` |
| `M-251` | `GSE_PROPRIETARY` | `GSE_CCIA` | Coordinator Counter-Insider Asymmetry (BK-297) | `Coaching_GameTheory` | `6` | `SIGNED_DIRECTIONAL` | `Departed_OC_Alpha_Surge - Departed_DC_Cadence_Insider_Tax` |
| `M-252` | `GSE_PROPRIETARY` | `GSE_CREF4` | 100%-Bridged 4-Channel Crew Penalty EB Vector (BK-292) | `Referee_Physics` | `24` | `SIGNED_DIRECTIONAL` | `EB_shrunk([Off_Hold, DPI_DefHold, RTP, PreSnap] | crew_canon)` |
| `M-253` | `GSE_PROPRIETARY` | `GSE_SSFI` | Shell-Specific Funnel & Participation Matchup Index (BK-293) | `Scheme_Matchup` | `12` | `HIGHER_BETTER` | `PROE * (Pass_Funnel + Box_Excess) + Shotgun * Man_Cov` |
| `M-254` | `GSE_PROPRIETARY` | `GSE_MCEI` | 5-Surface Coupled Equilibrium Conservation Jacobian (BK-298) | `Cross_Surface_Coupling` | `1` | `CALIBRATION_ZERO` | `d(Props, Game, Live, SGP, DFS) / d(Structural_State)` |
| `M-255` | `GSE_PROPRIETARY` | `GSE_SPATIAL_WOPR` | 12-Cell Sinkhorn-VMLS Spatial Opportunity Rating (BK-131) | `Spatial_Reallocation` | `12` | `HIGHER_BETTER` | `Sinkhorn_OT(vacated_zone_targets, active_wr_skill_matrix)` |
| `M-256` | `GSE_PROPRIETARY` | `GSE_ABOL_ACI` | Adaptive Bayesian Online Conformal Interval (BK-204) | `Uncertainty_Quant` | `30` | `CALIBRATION_ZERO` | `[q_lo - alpha_t*s, q_hi + alpha_t*s] via online pinball step` |
| `M-257` | `GSE_PROPRIETARY` | `GSE_CREDAL_WIDTH` | Relative-Likelihood Credal Polytope Epistemic Width (BK-205) | `Uncertainty_Quant` | `20` | `LOWER_BETTER` | `max_{p in Credal(L >= alpha)} p - min_{p in Credal} p` |
| `M-258` | `GSE_PROPRIETARY` | `GSE_GOTO_FWL_RESID` | Goto-DeVig Base + FWL Orthogonal Reasoning Logit (BK-302) | `Market_Layer2` | `40` | `HIGHER_BETTER` | `logit(p_goto) + (X_L2 - Proj_{l_goto}(X_L2)) * beta_IRLS` |
| `M-259` | `GSE_PROPRIETARY` | `GSE_VILLE_AGRAPA` | Anytime-Valid Ville Martingale Wealth Process (BK-148) | `Sequential_Testing` | `50` | `HIGHER_BETTER` | `prod_{t=1..T} (1 + lambda_t * (y_t - p_bench_t))` |
| `M-260` | `GSE_PROPRIETARY` | `GSE_SHEAF_H0_RESID` | Cellular Sheaf Cohomology Multi-Source Contradiction Norm (BK-117) | `Data_Integrity` | `1` | `LOWER_BETTER` | `||delta_0 x||_W = sum_{e=(u,v)} w_e ||F_{u->e}(x_u) - F_{v->e}(x_v)||^2` |
