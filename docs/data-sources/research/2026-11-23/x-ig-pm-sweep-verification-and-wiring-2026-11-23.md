# Muse / Motif `2026-11-22 PM` X & IG Sweep Verification and Engine Wiring (`2026-11-23`)

> **Rights & Data Discipline:** Live NFL play-by-play checks run strictly on CC-BY-4.0 `nflverse` (`data/nflverse/pbp_2026_w1_w11.parquet`), leaving frozen Cycle 16/17 walk-forward inputs (`pbp_2026_w1_w10.parquet`) untouched. Unlicensed external archives (`neilball-archive-nfl-tracking-172`, `gameonpaper-nfl`) are registered fail-closed (`cleared: false`) in [source-router.ts](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/apps/web/lib/data-sources/source-router.ts) and [source-rights-registry.ts](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/apps/web/lib/scraping/source-rights-registry.ts).

---

## 1. `@neilmjohnson` 172-Game NFL Player Tracking Index (`TEST` -> Verified Metadata & Fail-Closed Registry)

- **Source Article:** `https://www.neilball.org/p/free-nfl-player-tracking-data-for-172-games-including-two-super-bowls` (`2026-11-22T15:53:22Z`)
- **Archive Metadata:** `https://archive.org/details/american-football-player-tracking-data` (`publicdate: 2024-04-02 19:20:47`, **`169` `.7z` archives totaling `2.275 GB`**, **`archive_licenseurl: NONE_STATED`**)
- **Schedule Join Verification ([neilball_172_tracking_index.py](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/intelligence/tracking/neilball_172_tracking_index.py)):**
  - `173` index rows / `172` unique completed games (`2021-09-23` through `2024-02-11` Super Bowl LVIII), all `32` teams, `32` postseason games, `median_gap_ms = 200.0` (`~5.0 Hz`).
  - Matched **`172` games (`100%` of played games)** onto canonical `nflverse_game_id` in [neilball_172_games_index_2026_11_23.csv](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/data/tracking/neilball_172_games_index_2026_11_23.csv) (only unmatched row: `82.7z`, `2023-01-02 BUF @ CIN` canceled MNF).
  - **Compliance Posture:** `RESEARCH_LEARN_ONLY_UNCLEARED` (`cleared: false`, `permission_required`, zero `.7z` bulk downloads in git).

## 2. Provenance & Live Surface Verification

| Item | Claimed Source / Target | HTTP Check | Outcome |
|---|---|---:|---|
| MCP Code-Mode Claim (`@0xwhrrari` F1) | `https://github.com/anthropics/mcp-adapter` | `404` | **Refuted** (repo does not exist) |
| Corrected MCP Provenance | `https://www.anthropic.com/engineering/code-execution-with-mcp` | `200` | **Confirmed** |
| Game on Paper NFL (`@gameonpaper` F2) | `https://gameonpaper.com/nfl` (+ `401873073` TEN@DAL, `401873068` BAL@CAR) | `200` | **Confirmed live** (`cleared: false` QA mirror) |
| NFL Clinching What-If (`@mrcaseb` F6) | `https://nfl-what-if.mrcaseb.com` | `200` | **Confirmed live** |
| IG PM 5-Repo Bundle (`@lasthumannode` `DgDUFVyIDM9`) | `GoogleChrome/modern-web-guidance-src` (`10,441★`, Apache-2.0), `alibaba/open-code-review` (`55,618★`, Apache-2.0), `backnotprop/plannotator` (`14,614★`, Apache-2.0), `google-labs-code/stitch-skills` (`12,157★`, Apache-2.0), `mvanhorn/last30days-skill` (`73,234★`, MIT) | `gh api` `200` | **All `5/5` verified** |

## 3. Closed Sweep Gaps

1. **Gap #1 Closed — `@sfdata9ers` Unread Week 11 Early-Window + TNF QB EPA/Play Table:**
   Reproduced cleanly from `pbp_2026_w1_w11.parquet` into [sfdata9ers_w11_qb_epa_reconstructed.csv](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/docs/data-sources/research/2026-11-23/sfdata9ers_w11_qb_epa_reconstructed.csv):
   - `#1` Early+TNF (`#1` Overall): **D.Prescott (DAL)** — `37` QB plays, **`0.6639` EPA/play**, `78.38%` success, `+15.89` CPOE
   - `#2` Overall (`SNF`): **B.Purdy (SF)** — `27` QB plays, `0.6438` EPA/play, `70.37%` success, `+16.86` CPOE
   - `#2` Early+TNF (`#4` Overall): **P.Mahomes (KC)** — `39` QB plays, `0.4938` EPA/play, `58.97%` success
   - `#3` Early+TNF (`#5` Overall): **J.Goff (DET)** — `32` QB plays, `0.3389` EPA/play, `59.38%` success
   - Followed by `B.Mayfield` (`0.1506`), `C.Stroud` (`0.1479`), `J.Brissett` (`0.1387`), `B.Young` (`0.0937`).
2. **Gap #2 Closed — `@The_Coach_A` Commanders Cross-Dog Blitz vs Spread Sets (MNF `CIN @ WAS`):**
   - Fetched MatchQuarters (`commanders-cross-dog-blitz-spread-sets`): DC Daronte Jones brings Flores-tree utility Cross-Dog double-ILB A-gap pressure (~20% lower blitz rate than Minnesota) against multi-TE spread sets.
   - `pbp_2026_w1_w11.parquet` check: `WAS` defense `4.83%` sack rate / `13.67%` QB hit rate / `+0.0735` EPA/dropback allowed vs `CIN` offense `4.37%` sack rate allowed / `16.39%` QB hit rate allowed.

## 4. Joint Game Claims, `@yim0e` Sign-Flip Correction & Week 12 Wiring

- **`TEN @ DAL` (`30–51`) Joint Verification (`TEST` #16 + #26):**
  - Dak Prescott: **`0.6639` EPA/play** across `37` QB plays (34 pass dropbacks + 3 scrambles) — matches `@sfdata9ers`'s `0.66` to the hundredth and is confirmed **`#1` across `53` `2023–2026 W11` games** (`0.5890` in `2023 W10` was prior high).
  - `@yim0e` 1,000-trial sign-flip correction ([extremum_selection_correction.py](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/intelligence/audit/extremum_selection_correction.py)): `null_expected_max = 0.5141`, `selection_adjusted_excess = +0.1498`, `p_true_rank_1 = 0.185` (`#1` among 2026 QBs, while explicitly tempering single-game extremum confidence).
  - Cowboys OL: `0` sacks on `37` dropbacks (`2.70%` QB hit rate), `+0.2447` rush EPA/att, `55.17%` rush success (`3.45%` stuff rate), ranking **`#3` of `322` `2026 W1–11` team-games (`99.4`th percentile)**.
- **`@nfl_simulator` Week 11 Deserve-to-Win Batch (`BAL @ CAR` Headline Luck Game):**
  - `BAL @ CAR` (`33–35`): Non-turnover EPA bootstrap yields **`BAL 60.28% / CAR 39.72%`** (`+11.41` BAL vs `+8.42` CAR excluding `BAL`'s `2` lost fumbles + `1` INT), matching `@nfl_simulator`'s `60% / 40%` within **`0.0028` (`0.28%`)** (`home_luck_residual = +0.6028`). Flagged in [week12_situational_and_luck_overlay_2026_11_23.json](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/data/engine/week12_situational_and_luck_overlay_2026_11_23.json) for Week 12 `BAL @ HOU` and `CAR @ TB`.
  - `MIA @ BUF` (`93.61%` vs `94%`), `TEN @ DAL` (`96.70%` vs `98%`), `PIT @ PHI` (`55.41%` vs `54%`) all align cleanly.
- **`Game on Paper` `LV @ DEN` (`24–38`) & `@SumerSports` Verifications:**
  - `DEN`: `+0.0697` EPA/play (`48.53%` success, `8.82%` explosive, `21.21%` def havoc); `LV`: `-0.0221` EPA/play (`33.33%` success, `10.29%` def havoc) — confirms the numbers and flags a column-label swap in the original chart-read summary.
  - `Jonah Coleman (DEN)`: `24` carries, `111` rush yards, `3` TDs, `+0.1960` EPA/carry (`66.67%` success).
  - `Brock Purdy (SF)` vs `MIN`: final SNF box `21/27`, `255` yards, `3` TDs, `0` INT, `1` sack (`0.6438` EPA/db).
- **Live Health Alert (`Justin Herbert` Concussion Protocol):**
  - Verified directly from `site.api.espn.com/apis/site/v2/sports/football/nfl/injuries` (`status: Questionable`, `Concussion`, `2026-11-23T00:32Z`, return target `2026-11-29`). Wired as `JUSTIN_HERBERT_CONCUSSION_PROTOCOL_MONITOR` on `2026_12_NE_LAC`.
