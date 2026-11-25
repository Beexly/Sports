# 20-Table nflverse Spine & 67-Source Provenance / HEAD Clearance Charter (2026-11-24)

- **Verified nflverse Loader Families:** `20 / 20` (`all_present_locally = True`)
- **Audited Canonical URLs:** `67 / 67`
- **Commercial Redistribution Blocked (`COMMERCIAL_USE_BLOCKED=True`):** `37`
- **Defaulted to `UNTESTED - QUEUED FOR EVALUATION` (Doctrine 3):** `6`

## 1. The 20-Table nflverse Spine

| Loader | Local Repo Artifact | Coverage | Bytes | Validation Role |
| :--- | :--- | :--- | ---: | :--- |
| `load_pbp()` | `data/nflverse/pbp_2026_w1_w10.parquet` | `1999-present` | `11867367` | EPA, WPA, CPOE, air yards, YAC, roof, temp, wind, spread_line, total_line |
| `load_player_stats()` | `data/nflverse/player_stats_weekly_archive.parquet` | `1999-present` | `5621855` | Weekly/season skill stats, passing/rushing/receiving EPA, target_share, WOPR |
| `load_team_stats()` | `data/nflverse/stats_team_week_2025.parquet` | `1999-present` | `128766` | Weekly/season team offensive, defensive, and special-teams aggregates |
| `load_schedules()` | `data/nflverse/schedules_2026.csv` | `1999-present` | `2190568` | Game results, spreads, totals, roof, surface, temp, wind, coaching & referee names |
| `load_rosters()` | `data/nflverse/roster_2026.parquet` | `1920-present` | `566971` | Season-level 53-man/practice-squad roster snapshots, positions, college, status |
| `load_rosters_weekly()` | `data/nflverse/roster_weekly_2026_w1_w10.parquet` | `2002-present` | `824410` | Week-by-week active/inactive/IR roster state snapshots |
| `load_players()` | `data/nflverse/players_master.parquet` | `current` | `3396361` | Canonical ID crosswalk: gsis_id <-> pfr_id <-> espn_id <-> pff_id <-> otc_id <-> nfl_id |
| `load_nextgen_stats()` | `data/nflverse/ngs_receiving_2016_2026.csv.gz` | `2016-present` | `1036636` | NGS separation, cushion, time_to_throw, CPOE, RYOE |
| `load_pfr_advstats()` | `data/nflverse/advstats_week_pass_2025.parquet` | `2018-present` | `28520` | Pressures, hurries, knockdowns, drops, broken/missed tackles, pocket time |
| `load_ftn_charting()` | `data/nflverse/ftn_charting_2024.parquet` | `2022-present` | `563180` | is_motion, is_play_action, is_screen_pass, is_rpo, is_no_huddle, is_qb_out_of_pocket |
| `load_participation()` | `data/nflverse/pbp_participation_2024.parquet` | `2016-present` | `4644767` | 22-player on-field GSIS IDs, offense_personnel, defense_personnel, defenders_in_box |
| `load_snap_counts()` | `data/nflverse/snap_counts_2025.parquet` | `2012-present` | `242046` | Offensive, defensive, and special-teams snap counts and snap shares |
| `load_combine()` | `data/nflverse/combine_2000_2026.parquet` | `2000-present` | `376941` | 40-yd dash, bench, vertical, broad_jump, 3-cone, 20-yd shuttle, height, weight |
| `load_draft_picks()` | `data/nflverse/draft_picks_1980_2026.parquet` | `1980-present` | `708730` | Draft round, pick, CarAV, DrAV, Pro Bowls, All-Pro honors |
| `load_contracts()` | `data/nflverse/historical_contracts.csv.gz` | `historical-present` | `1186370` | OverTheCap contract value, APY, guaranteed, apy_cap_pct, inflated_apy, otc_id |
| `load_injuries()` | `data/nflverse/injuries_2025.csv` | `2009-present` | `696006` | Official Wednesday-Friday practice participation & game injury designations |
| `load_depth_charts()` | `data/nflverse/depth_charts_2026_w1_w10.parquet` | `2001-present` | `3045464` | Weekly positional depth-chart rank (WR1/WR2/WR3, RB1/RB2, LT/LG/C/RG/RT) |
| `load_officials()` | `data/nflverse/officials_through_2026_w10.parquet` | `2015-present` | `151074` | 7-official game assignments (Referee R, U, DJ, LJ, FJ, SJ, BJ) with official_id |
| `load_trades()` | `data/nflverse/trades_through_2026_w10.parquet` | `1999-present` | `109167` | Player & draft-pick trade ledger with trade_date, gave, received, pfr_id |
| `load_espn_qbr()` | `data/nflverse/espn_qbr_week_through_2026_w10.parquet` | `2006-present` | `309983` | Weekly & seasonal ESPN Total QBR, EPA splits (pts_added, qb_plays, pass, run, sack) |

## 2. 67-Source Provenance, HEAD Reachability & Clearance Ledger

| ID | Category | URL | License | Comm Blocked | Learn Only | Status | HTTP |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | ---: |
| `S01` | `nflverse_core` | https://github.com/nflverse/nflverse-data | `CC-BY-4.0 / MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S02` | `nflverse_core` | https://github.com/nflverse/nflreadr | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S03` | `nflverse_core` | https://github.com/nflverse/nflfastR | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S04` | `nflverse_core` | https://github.com/nflverse/nfl4th | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S05` | `nflverse_core` | https://github.com/nflverse/nflseedR | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S06` | `nflverse_core` | https://github.com/nflverse/nflplotR | `MIT` | `False` | `False` | `EVALUATED_REFERENCE` | `200` |
| `S07` | `nflverse_core` | https://github.com/nflverse/gsisdecoder | `MIT` | `False` | `False` | `EVALUATED_REFERENCE` | `200` |
| `S08` | `nflverse_core` | https://github.com/nflverse/nfl_data_py | `MIT` | `False` | `False` | `EVALUATED_REFERENCE` | `200` |
| `S09` | `nflverse_core` | https://github.com/nflverse/nfldata | `CC0-1.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S10` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/pbp | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S11` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/player_stats | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S12` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/stats_team | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S13` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/schedules | `CC0-1.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S14` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/rosters | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S15` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S16` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/players | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S17` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/nextgen_stats | `LEARN_ONLY_NGS` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S18` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/pfr_advstats | `LEARN_ONLY_SR` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S19` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/ftn_charting | `CC-BY-SA-4.0` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S20` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/pbp_participation | `CC-BY-4.0` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S21` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/snap_counts | `LEARN_ONLY_SR` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S22` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/combine | `LEARN_ONLY_SR` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S23` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/draft_picks | `LEARN_ONLY_SR` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S24` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/contracts | `LEARN_ONLY_OTC` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S25` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/injuries | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S26` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/depth_charts | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S27` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/officials | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S28` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/trades | `CC0-1.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S29` | `nflverse_release` | https://github.com/nflverse/nflverse-data/releases/tag/espn_data | `LEARN_ONLY_ESPN` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S30` | `tracking_spatial` | https://github.com/guga31bb/ngscleanR | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S31` | `tracking_spatial` | https://github.com/Friends-of-Tracking-Data-FoTD/LaurieOnTracking | `MIT` | `False` | `True` | `WIRED_ACTIVE` | `200` |
| `S32` | `tracking_spatial` | https://github.com/metrica-sports/sample-data | `OPEN_SAMPLE` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S33` | `tracking_spatial` | https://github.com/statsbomb/open-data | `NON_COMMERCIAL_OPEN_DATA` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S34` | `tracking_spatial` | https://www.kaggle.com/competitions/nfl-big-data-bowl-2025 | `KAGGLE_COMPETITION_RULES` | `True` | `True` | `WIRED_ACTIVE` | `404` |
| `S35` | `tracking_spatial` | https://www.kaggle.com/competitions/nfl-big-data-bowl-2024 | `KAGGLE_COMPETITION_RULES` | `True` | `True` | `WIRED_ACTIVE` | `404` |
| `S36` | `tracking_spatial` | https://www.kaggle.com/competitions/nfl-big-data-bowl-2023 | `KAGGLE_COMPETITION_RULES` | `True` | `True` | `WIRED_ACTIVE` | `404` |
| `S37` | `tracking_spatial` | https://www.kaggle.com/competitions/nfl-big-data-bowl-2022 | `KAGGLE_COMPETITION_RULES` | `True` | `True` | `EVALUATED_REFERENCE` | `404` |
| `S38` | `tracking_spatial` | https://www.kaggle.com/competitions/nfl-big-data-bowl-2021 | `KAGGLE_COMPETITION_RULES` | `True` | `True` | `EVALUATED_REFERENCE` | `404` |
| `S39` | `tracking_spatial` | https://nextgenstats.nfl.com | `PROPRIETARY_NFL` | `True` | `True` | `WIRED_LEARN_ONLY` | `200` |
| `S40` | `tracking_spatial` | https://github.com/SkillCorner/opendata | `NON_COMMERCIAL_RESEARCH` | `True` | `True` | `UNTESTED - QUEUED FOR EVALUATION` | `200` |
| `S41` | `charting_grades` | https://ftnfantasy.com/nfl/stats | `COMMERCIAL_FTN` | `True` | `True` | `UNTESTED - QUEUED FOR EVALUATION` | `403` |
| `S42` | `charting_grades` | https://www.pro-football-reference.com | `PROPRIETARY_SR` | `True` | `True` | `WIRED_LEARN_ONLY` | `403` |
| `S43` | `charting_grades` | https://www.pff.com | `COMMERCIAL_PFF` | `True` | `True` | `UNTESTED - QUEUED FOR EVALUATION` | `200` |
| `S44` | `charting_grades` | https://www.sportsinfosolutions.com | `COMMERCIAL_SIS` | `True` | `True` | `UNTESTED - QUEUED FOR EVALUATION` | `200` |
| `S45` | `charting_grades` | https://rbsdm.com/stats/stats/ | `PUBLIC_ANALYTICS` | `True` | `True` | `EVALUATED_REFERENCE` | `200` |
| `S46` | `charting_grades` | https://sumersports.com | `PUBLIC_ANALYTICS` | `True` | `True` | `WIRED_LEARN_ONLY` | `200` |
| `S47` | `charting_grades` | https://www.espn.com/nfl/qbr | `PROPRIETARY_ESPN` | `True` | `True` | `WIRED_LEARN_ONLY` | `202` |
| `S48` | `contracts_rosters` | https://overthecap.com | `PROPRIETARY_OTC` | `True` | `True` | `WIRED_LEARN_ONLY` | `200` |
| `S49` | `contracts_rosters` | https://www.spotrac.com/nfl | `COMMERCIAL_SPOTRAC` | `True` | `True` | `UNTESTED - QUEUED FOR EVALUATION` | `403` |
| `S50` | `contracts_rosters` | https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard | `UNAUTH_PUBLIC_FEED` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S51` | `contracts_rosters` | https://sports.core.api.espn.com/v2/sports/football/leagues/nfl | `UNAUTH_PUBLIC_FEED` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S52` | `contracts_rosters` | https://operations.nfl.com | `PUBLIC_NFL_OPS` | `True` | `True` | `EVALUATED_REFERENCE` | `200` |
| `S53` | `weather_officiating` | https://archive-api.open-meteo.com/v1/archive | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S54` | `weather_officiating` | https://api.open-meteo.com/v1/forecast | `CC-BY-4.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S55` | `weather_officiating` | https://github.com/meteostat/meteostat-python | `MIT` | `False` | `False` | `EVALUATED_REFERENCE` | `200` |
| `S56` | `weather_officiating` | https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily | `US_PUBLIC_DOMAIN` | `False` | `False` | `EVALUATED_REFERENCE` | `200` |
| `S57` | `weather_officiating` | https://www.footballzebras.com | `PROPRIETARY_EDITORIAL` | `True` | `True` | `UNTESTED - QUEUED FOR EVALUATION` | `200` |
| `S58` | `markets_odds` | https://the-odds-api.com | `COMMERCIAL_API` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S59` | `markets_odds` | https://partner-api.prizepicks.com/projections | `UNAUTH_PARTNER_FEED` | `True` | `True` | `WIRED_ACTIVE` | `200` |
| `S60` | `markets_odds` | https://api.underdogfantasy.com/v2/over_under_lines | `UNAUTH_PUBLIC_FEED` | `True` | `True` | `WIRED_ACTIVE` | `400` |
| `S61` | `markets_odds` | https://sportsbook.draftkings.com | `OPERATOR_PUBLIC_BOARD` | `True` | `True` | `WIRED_LEARN_ONLY` | `200` |
| `S62` | `markets_odds` | https://www.pinnacle.com/en/football/nfl/matchups | `SHARP_BENCHMARK` | `True` | `True` | `WIRED_LEARN_ONLY` | `200` |
| `S63` | `conformal_ml_vision` | https://github.com/aangelopoulos/conformal-prediction | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S64` | `conformal_ml_vision` | https://github.com/zillow/quantile-forest | `Apache-2.0` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S65` | `conformal_ml_vision` | https://github.com/roboflow/supervision | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S66` | `conformal_ml_vision` | https://github.com/ifzhang/ByteTrack | `MIT` | `False` | `False` | `WIRED_ACTIVE` | `200` |
| `S67` | `conformal_ml_vision` | https://api.alphaxiv.org/mcp/v1 | `STREAMABLE_HTTP_MCP` | `True` | `True` | `WIRED_ACTIVE` | `401` |
