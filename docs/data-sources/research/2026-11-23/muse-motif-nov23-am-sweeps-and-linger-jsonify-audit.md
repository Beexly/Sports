# Muse / Motif 2026-11-23 AM Sweeps, External Audits (linger / jsonify.com), and Innovation Kernels

> **Rights & Data Discipline:** Live NFL play-by-play checks run strictly on read-only CC-BY-4.0 `nflverse` (`data/nflverse/pbp_2026_w1_w11.parquet`), Next Gen Stats (`ngs_passing_2025_2026_w1_w10.parquet`, `ngs_receiving_2025_2026_w1_w10.parquet`), and internal CC-BY-SA-4.0 `ftn_charting_2026.parquet`. Frozen Cycle 16/17 walk-forward parquet (`pbp_2026_w1_w10.parquet`) and `brain/mind.jsonl` are untouched. External feeds (`neilball-archive-nfl-tracking-172`, `gameonpaper-nfl`, and `jsonify-nfl-2026`) remain fail-closed (`cleared: false`).

---

## 1. Full-Table CSV Ingestion & PBP Cross-Verification (`18` CSVs Parsed)

All CSVs under `docs/research/2026-11-23/full-tables/` (`18` files total) were parsed by [verify_and_wire_nov23_am_sweeps.py](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/scripts/ops/verify_and_wire_nov23_am_sweeps.py) and wired additively into [week12_situational_and_luck_overlay_2026_11_23.json](file:///C:/Users/Garrett/Sports-worktrees/overnight-goal-2026-11-21/data/engine/week12_situational_and_luck_overlay_2026_11_23.json) under `nov23_am_analytics_verified`:

- **`@sfdata9ers` 32-Team QB EPA/Play Allowed by Week (`sfdata9ers-qb-epa-play-allowed-by-week-2124718658823782539.csv`):**
  - `#1 MIN (-0.14)`, `#2 LA (-0.05)`, `#3 TB (-0.04)`, `#4 SEA (-0.04)`, `#5 KC (-0.03)` through `#31 TEN (+0.25)`, `#32 ARI (+0.29)`.
  - `pbp_2026_w1_w11.parquet` agrees on `#1 MIN` overall (`-0.0815` through W11; `-0.1338` EPA/dropback W1-10 before W11 SNF at SF) and bottom-two `#31 TEN (+0.2253)` and `#32 ARI (+0.2737)`.
- **`@sfdata9ers` Early-Window 16 QBs (`sfdata9ers-early-window-qb-epa-play-2124615172107190443.csv`):**
  - `#1 Dak Prescott (0.66)`, `#2 Patrick Mahomes (0.49)`, `#3 Jared Goff (0.34)`, `#4 Baker Mayfield (0.20)`, `#5 Jacoby Brissett (0.19)`, `#6 CJ Stroud (0.17)`, `#7 Bryce Young (0.12)`, `#8 Cam Ward (0.12)`, ..., `#16 Kyle McCord (-0.29)`.
- **`@GridironInfo_` W11 Penalty Yards & Points per Drive:**
  - **Penalty Yards (`24` teams):** `24/24` exact matches against `pbp_2026_w1_w11.parquet` (`#1 DAL 128`, `#2 JAX 107`, `#3 DET 72`, `#4 LV 63`, `#5 TEN 60`, ..., `#24 DEN 10`).
  - **Points per Drive (`24` teams):** `#1 DAL 6.38`, `#2 NYJ 4.50`, `#3 LAC 4.00`, `#4 DET 3.88`, `#5 KC 3.78`, `#6 SF 3.50`, ..., `#24 IND 0.30`.
- **`@GridironInfo_` `MIN @ SF` & `JAX @ NYG` Recaps / Boxscores:**
  - `MIN @ SF`: `SF` `+16.58` total EPA (`+16.6` in CSV), `MIN` `-7.50` total EPA (`-7.5` in CSV). Cross-verification caught a sign typo in `gridironinfo-game-recap-min-vs-sf-team-totals-2124838041218949403.csv`: `SF EPA/Play` is printed as `-0.33`, whereas `16.58 / 50` plays in `pbp_2026_w1_w11.parquet` is **`+0.3316` (`+0.33`)**.
  - `JAX @ NYG`: `JAX` `-7.45` total EPA (`-7.5` in CSV, `-0.11` EPA/play), `NYG` `-8.50` total EPA (`-8.5` in CSV, `-0.14` EPA/play).
- **`@GridironInfo_` MNF `CIN @ WAS` Matchup Card (`gridironinfo-matchup-card-cin-vs-was-2124627766460944811.csv`):**
  - `CIN` offense (`#3` Points `30.9`, `#1` Pass Yards `310.6`, `#1` WR Rec Yards `225.8`, `#25` RB Rush Yards `72.4`) vs `WAS` defense (`#29` Points allowed `24.8`, `#29` Pass Yards allowed `260.1`, `#30` TE Rec Yards allowed `76.1`).
  - `WAS` offense (`#21` Points `21.8`, `#20` Pass Yards `225.0`, `#1` QB Rush Yards `38.3`) vs `CIN` defense (`#10` Points allowed `21.4`, `#16` Pass Yards allowed `237.1`, `#31` QB Rush Yards allowed `28.2`, `#30` TE Rec Yards allowed `76.1`).
  - `pbp_2026_w1_w11.parquet` exact-matches `CIN` pass yds/game (`310.6`), `WAS` pass yds allowed/game (`260.1`), `WAS` pass yds/game (`225.0`), and `CIN` pass yds allowed/game (`237.1`).
- **`@GridironInfo_` Historical Thanksgiving Fewest Points (`gridironinfo-fewest-points-thanksgiving-2124865620382454202.csv`):**
  - All `10` lowest-scoring Thanksgiving games occurred between `1920-11-25` and `1929-11-28` (`0` to `3` combined points; five `0-0` ties). Recorded as `thanksgiving_historical_scoring_context` so modern Week 12 indoor/spread totals do not anchor on leather-helmet outliers.
- **`@SumerSports` SumerStar Cards & `@cmain7` Survivor Grid:**
  - `Dak Prescott` (W11 vs TEN): `325` pass yds (`87th`), `5` total TDs (`99th`), `0.85` EPA/db (`99th`), `80.6%` SR (`99th`).
  - `Jonah Coleman` (W11 vs LV): `24` carries (`93rd`), `111` rush yds (`88th`), `3` rush TDs (`99th`), `66.7%` Rush SR (`97th`).
  - `cmain7` survivor grid (`4` entries through Week 11) parsed into `parsed_tables_summary`.
- **`Justin Herbert` Concussion Protocol (reported, unconfirmed by a primary source):**
  - Recorded as `status: reported_monitor` (`status_basis: reported_unconfirmed_by_primary_team_injury_report`) under `nov23_am_analytics_verified.justin_herbert_concussion_protocol`, synchronized with `week12_game_flags["2026_12_NE_LAC"]` (reported designation `Questionable`, `Concussion`, `CONCUSSION_PROTOCOL_MONITOR_BLOCK_LAC_PASSING_UNTIL_CLEARED`).
  - Sources are labelled, not asserted: The Athletic via the ESPN injuries feed note already in the overlay, and a Muse/Motif X PM sweep note (Schefter sighting after the inventory closed; not independently verified here). No return date is claimed because no source text in this sweep states one. The record stays a monitor flag until the team injury report confirms it.

---

## 2. Four Innovation Kernels Wired into Week 12 Overlay

1. **`vikings_blitz_pressure_gap`:**
   - `FTN 2026 W1-7`: `MIN` defense blitzed on **`71.36%`** of dropbacks vs **`30.67%`** league average excluding `MIN` (`+40.69 pp` gap).
   - `PBP 2026 W1-10` (`308` dropbacks): `MIN` allowed **`-0.1338` QB EPA/dropback**, **`12.01%` sack rate**, **`25.65%` QB hit rate**, and **`-6.16` CPOE** (vs `6.33%` league non-MIN sack rate).
   - `PBP 2026 W11 vs SF` (`28` dropbacks): cracked for **`+0.6096` QB EPA/dropback**, **`3.57%` sack rate**, and **`+16.73` CPOE**.
2. **`purdy_splits_and_flores_answer`:**
   - `PFF` passer rating vs Vikings (`pff-best-passer-rating-vs-vikings-noid.csv`): `#1 Brock Purdy 146.0` (verified exact **`146.0`** on `21/26` non-sack attempts, `255` yds, `3` TDs, `0` INTs, `1` sack), `+57.9` ahead of `#2 Jared Goff (88.1)`.
   - `Flores Answer` (`W11 vs MIN` vs `W1-10` baseline): Purdy compressed `aDOT / air_yards` by **`-2.18` yds** (`8.11` W1-10 -> `5.92` W11 vs MIN), raising `EPA/dropback` from **`+0.3021`** to **`+0.6438`** and `CPOE` from **`+5.43`** to **`+16.86`** while holding sack rate to **`3.70%`**. Contrast with `sfdata9ers-sf-vs-flores-defenses-quoted.csv` prior SF losses (`2020 W5 MIA L 17-43`, `2023 W7 MIN L 17-22`, `2024 W2 MIN L 17-23`).
3. **`cam_ward_ttt_delta`:**
   - `NGS Passing 2026 W1-10`: Cam Ward cut `avg_time_to_throw` by **`-0.372s`** from **`2.973s` (W1-5)** to **`2.601s` (W6-10)** (overall W1-10 mean `2.808s` vs `2.843s` league avg; fastest `2.478s` in W6).
   - In `W11` at `DAL`, `air_yards` rose to a season-high **`8.24` yds** and Ward took **`5` sacks** (`+0.0462` QB EPA/play full game vs `+0.12` early window `#8/16`).
4. **`chris_godwin_separation_96_4`:**
   - `PFF` route separation (`pff-highest-route-separation-rates-nov20-repost.csv`): `#1 Chris Godwin 96.4%` (`#2 Rashee Rice 95.7%`, `#3 Kalif Raymond 94.1%`, `#4 Makai Lemon 93.6%`, `#5 Jerry Jeudy 92.9%`).
   - `NGS Receiving` (`Chris Godwin Jr.`): qualified 2026 weeks (`W4: 4.221 yds`, `W6: 3.889 yds`, `W7: 6.219 yds`) average **`4.776` yds separation** vs **`2.769` yds** across his 2025 NGS weeks.
   - `PBP 2026 W1-11`: `41` targets, `32` catches (`78.0%`), `272` yds, **`+0.1841` EPA/target**, `3.85` yds `air_yards` + `6.28` yds `YAC`.

---

## 3. External Source Audits & Quarantined Gaps

| Entity / Feed | Observed Posture | Verdict | Wiring / Action |
|---|---|---|---|
| `jsonify-nfl-2026` (`https://jsonify.com`) | `@Jsonify` Nov 23 AM 2026 NFL EPA/CPOE/target-share weekly dataset lacks verified full endpoint URL and terms of service | `permission_required` (`cleared: false`) | Registered in `source-rights-registry.ts` (all 7 boolean permission flags `false`) and `source-router.ts` (`cleared: false`); asserted in `source-router.test.ts` |
| `simplexai-labs/linger` (`https://github.com/simplexai-labs/linger`) | GitHub API reports `4,131` stars at sweep (`4,132` live), `license.spdx_id = NOASSERTION` (non-OSI license) | `NOASSERTION_RESEARCH_ONLY` (`RESEARCH_ONLY_BLOCKED_WITHOUT_OSI_LICENSE`) | Blocked from production integration; `5` unverified NVIDIA / Jensen Huang IG claims remain `QUARANTINED_UNVERIFIED` |
| `@FTNData` (protected X account) | Login-gated / protected feed | `UNRETRIEVED_GAP` | Zero scraping attempted; internal CC-BY-SA-4.0 `ftn_charting_2026.parquet` (W1-7) covers blitz/box charting |
| Boundary Sweep Items (`16` items) | Non-football or protected-account boundary posts | `UNVERIFIED_BOUNDARY_GAP` | Logged explicitly as unverified boundary gaps; excluded from production weights |
