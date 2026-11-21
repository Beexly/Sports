# Pro-Football-Reference 39-Export `.xls` Deduplication, Player/Team Coverage & Penalty Ingestion (`2026-11-21`)

All `39` `sportsref_download*.xls` HTML-table exports in user `Downloads` were SHA-256 inventoried, grouped into season-totals vs per-game pairs, and normalized into clean UTF-8 CSVs under `data/engine/sources/` via [`scripts/data/extract_pfr_2026_player_and_team_xls.py`](file:///data/engine/sources/) (`TEAM_CANON` 32 canonical NFL abbreviations: `LA -> LAR`, `LVR -> LV`, `GNB -> GB`, `KAN -> KC`, `NWE -> NE`, `NOR -> NO`, `SFO -> SF`, `TAM -> TB`, `ARZ -> ARI`, `BLT -> BAL`, `CLV -> CLE`, `HST -> HOU`, `WSH -> WAS`, `JAC -> JAX`; stripped repeated `Rk`/`Player`/`Tm`/`Avg Team`/`League Total` summary rows).

> **Strict Temporal Causality Rule:** Every extracted PFR 2026 CSV contains season-to-date aggregate tables as of `2026-11-19/20`. These files may ONLY inform matchups with `target_week >= 11` (`causal_eligible = (target_week >= 11)`) and NEVER leak into Weeks `1..10` walk-forward evaluation.

---

## 1. Extracted Canonical CSV Datasets (`data/engine/sources/`)
| Output CSV | Primary PFR Source | Scale | Rows | Cols | Key Signal Fields |
|---|---|---|---:|---:|---|
| `data/engine/sources/pfr_2026_player_defense_coverage_rush_tackles.csv` | `sportsref_download (38).xls` | Per-Game / Rate | `499` | `29` | `def_int`, `def_targets`, `def_cmp_pct`, `def_yds_per_target`, `def_cmp_td`, `def_pass_rating`, `def_yac`, `blitzes`, `qb_hurry`, `qb_knockdown`, `def_batted_passes`, `sacks`, `pressures`, `tackles_combined`, `tackles_missed_pct` |
| `data/engine/sources/pfr_2026_player_penalties.csv` | `sportsref_download (35).xls` | Season Totals | `204` | `9` | `player`, `pos`, `team`, `g`, `gs`, `holding`, `false_start`, `penalties`, `declined` |
| `data/engine/sources/pfr_2026_player_receiving_advanced.csv` | `sportsref_download (28).xls` | Per-Game / Rate | `465` | `23` | `targets`, `rec`, `rec_yds`, `rec_first_down`, `rec_air_yds_per_rec`, `rec_yac_per_rec`, `rec_adot`, `rec_broken_tackles`, `rec_drop_pct`, `rec_pass_rating` |
| `data/engine/sources/pfr_2026_player_rushing_advanced.csv` | `sportsref_download (25).xls` | Season Totals | `291` | `17` | `rush_att`, `rush_yds`, `rush_first_down`, `rush_yds_before_contact`, `rush_yds_bc_per_rush`, `rush_yac`, `rush_yac_per_rush`, `rush_broken_tackles`, `rush_broken_tackles_per_rush` |
| `data/engine/sources/pfr_2026_qb_passing_advanced.csv` | `sportsref_download (23).xls` | Season Totals | `83` | `42` | `pass_target_yds`, `pass_air_yds`, `pass_yac`, `pass_batted_passes`, `pass_throwaways`, `pass_drop_pct`, `pass_poor_throw_pct`, `pass_on_target_pct`, `pocket_time`, `pass_pressured_pct`, `pass_rpo`, `pass_play_action` |
| `data/engine/sources/pfr_2026_team_rpo_play_action_and_returns.csv` | `(34).xls` + `(8).xls` | Season Totals (`32/32`) | `32` | `24` | `pass_rpo`, `pass_rpo_yds`, `pass_rpo_pass_att`, `pass_rpo_rush_att`, `pass_play_action`, `pass_play_action_pass_yds`, `punt_ret`, `punt_ret_yds_per_ret`, `kick_ret`, `kick_ret_yds_per_ret`, `all_purpose_yds` |

*(Plus `data/engine/sources/pfr_2026_punting.csv` extracted earlier in Wave 1 across all 32 teams.)*

---

## 2. Full 39-File SHA-256 & Variant Map (`Downloads/sportsref_download*.xls`)
All 39 files have distinct byte hashes because paired exports capture **Totals vs Per-Game** or **Offense vs Defense-Allowed** slices:

1. **Player Fantasy / Scrimmage Overview (1 file):** `(1)` (501 rows, totals, 902 KB).
2. **Team & Opponent Drives (`Average Drive`, 4 files):** `(0)` / `(4)` / `(13)` (35 rows, totals, 27-31 KB); `(14)` (35 rows, per-game averages, 49 KB).
3. **Team / Opponent Downs & Red Zone (2 files):** `(12)` (35 rows, totals, 32 KB); `(15)` (35 rows, per-game, 38 KB).
4. **Team / Opponent Scoring TDs & Kicking / Returns / Punting (10 files):**
   - TD Scoring: `(11)` totals vs `(16)` per-game.
   - Punting: `(10)` totals vs `(17)` per-game.
   - Kicking / Kickoffs: `(9)` totals vs `(18)` per-game.
   - Returns: **`(8)` totals -> merged into `pfr_2026_team_rpo_play_action_and_returns.csv`** vs `(19)` per-game.
5. **Team / Opponent Offense & Defense Splits (11 files):**
   - Team Total Offense (`exp_pts_tot`): `(5)` / `(22)` (totals vs per-game).
   - Team Defense Allowed (`exp_pts_def_tot`): `(36)` totals vs `(37)` per-game.
   - Team Passing / Rushing / Fantasy Splits: `(6)`/`(21)` passing; `(7)`/`(20)` rushing; `(2)` team passing/rushing fantasy vs `(3)` team receiving fantasy.
6. **Team Advanced Passing Sub-Tables (4 files):**
   - `(31)` Team Air Yards & YAC (`pass_target_yds`, `pass_yac_per_cmp`).
   - `(32)` Team Accuracy & Drops (`pass_batted_passes`, `pass_poor_throw_pct`, `pass_on_target_pct`).
   - `(33)` Team Pressure & Pocket Time (`pass_sacked`, `pocket_time`, `pass_pressured_pct`, `rush_scrambles`).
   - **`(34)` Team RPO & Play-Action -> merged into `pfr_2026_team_rpo_play_action_and_returns.csv`**.
7. **Player Penalties & Advanced Player Micro Tables (7 files):**
   - **`(35)` Player Penalties (`205` raw / `204` clean rows) -> `pfr_2026_player_penalties.csv`**.
   - **`(23)` QB Passing Adv totals -> `pfr_2026_qb_passing_advanced.csv`** (`(24)` = per-game sibling).
   - **`(25)` RB/Player Rushing Adv totals -> `pfr_2026_player_rushing_advanced.csv`** (`(26)` = per-game sibling).
   - **`(28)` Player Receiving Adv per-game -> `pfr_2026_player_receiving_advanced.csv`** (`(27)` = totals sibling).
   - **`(38)` Defender Coverage / Rush / Tackles per-game -> `pfr_2026_player_defense_coverage_rush_tackles.csv`** (`(29)` = totals, `(30)` = per-game earlier save).
