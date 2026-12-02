# Downloads 125-File Corpus, Situational Physics & Skills Verification Report (2026-12-02)

Date: `2026-12-02`
Skill Run ID: `downloads-125-nvidia-corpus-2026-12-02`
Authoring Contract: `ethos-write` (pure ASCII, zero em-dashes, clean-room sports-only isolation, `XX/100` scale honesty)

---

## 1. Standing Ledger & Truth Policy (`apps/web/lib/ledger/public-record.ts`)

All public record references follow `apps/web/lib/ledger/public-record.ts` exclusively:
- `PUBLIC_RECORD_LINE`: `79-46-0 +81.47u verified - win rate locked until 200 CLV-backed settled plays (53/200) - as of 2026-11-13`
- `PUBLIC_RECORD_NORMALIZED_BANNER`: `79-46-0 (+81.47u actual - +25.82u 1u-normalized flat -110 - 3.16x weighted)`
- No win-rate percentage is published prior to `200` CLV-backed settled plays, confidence is formatted strictly on an integer `XX/100` scale, and all voided historical batches remain excluded.

---

## 2. Wave 1: 125-Path SHA-256 Deduplication & Compliance Triage (`ethos-explore`)

Manifest: `docs/data-sources/research/2026-12-02/downloads_125_dedup_and_archive_manifest_2026_12_02.json`

| Metric | Measured Value |
|---|---:|
| Total Downloads input paths audited | `125` |
| Missing files | `0` |
| Unique SHA-256 artifacts (`1,169.9 MB` total input) | `104` |
| Exact SHA-256 duplicates detected | `21` |
| `rosters_2026.csv` rows | `4,538` |
| `injuries_2026.csv` rows | `3,784` |

### Compliance & Stage Classification Breakdown (`104` unique artifacts)
- `MIND_CORPUS_DEEP_EXTRACT` (**88**): Forecasting classics (Armstrong 2001), statistical/ML textbooks (Rizzo 2019, Montgomery & Runger 2018, Chen 2010), sports-modeling books (Buchdahl, Mack, Ed Miller, Skiena, Mathletics, Trading Bases, Sharp Sports Betting, Data Analysis in Sport, Papageorgiou Dissertation), DFS papers (`DFL-Opt`, `DFS_IJCSS`, `fantasy2019`), 7 arXiv PDFs (`1710.02824v2`..`2605.03789v1`), Pinnacle 2026 `.ipynb`, `AWS Leverage Map` HTML, and notes.
- `ALREADY_WIRED_CONFIG_OR_GATE` (**7**): `gse_box.toml`, `gse_model_router_config.yaml`, `gse_instagram_dm_mcp.py`, `gse_slack_hitl_gate.py`, `gse_valen_qa_gates.py`, `gsi_gse_funding_and_owner_taps_dec2026.md`, `gse-gsi-master-inventory-4970-disposition.csv`.
- `PRIVATE_EXPORT_PII_REDACT_NO_RAW_GIT` (**4**): `Google AI Studio-*.zip`, `meta-*.zip`, `takeout-*-1-001.zip`, `takeout-*-2-001.zip` (excluded from raw git & raw mind JSONL).
- `PRE_STAGE5_EMPIRICAL_SITUATIONAL_AND_CALIBRATION` (**2**): `archive (2).zip` (NFL situational physics CSVs) and `archive (5).zip` (VAKYR `38,241`-match calibration tables).
- `STAGE_5_EVAL_ONLY_NO_PRE_STAGE5_FEATURE` (**2**): `archive.zip` (`public_betting_splits.csv`) and `archive (4).zip` (`nfl_2026_odds.csv`) - strictly prohibited pre-Stage-5 (`bookmaker_features_count = 0`).
- `RESEARCH_LEARN_ONLY_POLYMARKET_HOLD` (**1**): `archive (3).zip` (`kalshi-polymarket-price-gaps-nov2026.csv`) - under strict compliance hold; zero market enablement or ticket creation permitted.

---

## 3. Wave 2: Deep Mind-Feed Extraction & Vectorized Situational Physics (`ethos-orchestrate` + `dgx-spark-skills`)

1. **Deep Trainer Feed (`brain/feeds/2026-12-02/downloads_125_deep_books_and_archives_2026_12_02.jsonl`):**
   - Extracted **`148`** pure-ASCII, clean-room JSONL records across unique textbooks, multi-chapter mathematical laws/equations, arXiv preprints, DFS optimization papers, and Pinnacle notebook analytics (`4` private exports skipped, `0` parse errors).
   - Verified `git diff -- brain/mind.jsonl` is empty (single-writer trainer doctrine preserved).

2. **Empirical Weather Validation (`archive (2).zip` vs `computeOpenMeteoEnvironmentalPhysics`):**

| Wind Band | `n_games` | Avg Total Pts | Pass Rate | Under Rate | Empirical Delta vs Calm | Model Delta (Rep MPH) | Direction Match |
|---|---:|---:|---:|---:|---:|---:|---|
| `0 to 5 mph` | `1,252` | `45.4` | `0.58` | `0.47` | `0.0` | `0.0` | `True` |
| `6 to 10 mph` | `2,151` | `43.9` | `0.58` | `0.50` | `-1.5` | `0.0` | `True` |
| `11 to 15 mph` | `1,283` | `42.1` | `0.57` | `0.56` | `-3.3` | `-0.26` | `True` |
| `16 to 20 mph` | `353` | `41.9` | `0.56` | `0.53` | `-3.5` | `-1.785` | `True` |
| `Over 20 mph` | `131` | `37.9` | `0.54` | `0.60` | `-7.5` | `-4.02` | `True` |

- **Sky Condition Reality Check:** `Dry` (`n=4,383`, avg `44.0` pts) drops to **`40.2` pts** in `Rain` (`n=618`, `-3.8` pts, `60%` Under) and **`36.0` pts** in `Heavy rain (0.25 in+)` (`n=63`, `-8.0` pts, `68%` Under), confirming precipitation acts alongside wind rather than solely via linear wind gusts.
- **Cold Floor (`20 F or colder`, `n=92`):** Avg total drops to `40.4` pts (`56%` Under, `61%` home win).

3. **Stadium Acoustics, Coaching Clock IQ, Cap Exposure & Referee Variance (`archive (2).zip`):**
   - **Roofs (`loud-roofs.csv`):** Closed dome (`n=1,677`, `noise=0.11`) nearly doubles open-air (`n=5,111`, `noise=0.06`).
   - **Loudest Open-Air / Acoustic Venues (`n >= 25`):** `Lumen Field` (`SEA`, `z=2.22`, `noise=0.44`), `Acrisure Stadium` (`PIT`, `z=2.07`, `noise=0.41`), `Hard Rock Stadium` (`MIA`, `z=1.62`), `Huntington Bank Field` (`CLE`, `z=1.52`).
   - **Clock IQ Extremes (`clock-teams.csv`):** Top `LAR / Sean McVay` (`iq=80`, `drill_poe=+16.3`), `LV / Klint Kubiak` (`iq=73`, `+9.8`), `NO / Kellen Moore` (`iq=70`, `+8.1`); bottom `TB / Todd Bowles` (`iq=19`), `TEN / Robert Saleh` (`iq=22`).
   - **On-Field Cap Exposure (`paid-teams.csv`):** High active deployment `KC / SEA / TB / TEN` (`88%` on-field) vs IR-burdened `GB` (`57%`, `$53.3M` IR) and `NYG` (`64%`, `$65.8M` IR).
   - **Referee Variance (`refhistory-refs.csv`, active `games >= 40`):** `Bill Vinovich` (`278` G, `over_z=-1.6`, `45%` over), `Shawn Hochuli` (`135` G, `13.1` flags/G, `over_z=-1.4`, `43%` over), `John Hussey` (`185` G, `home_win_z=+2.6`), `Land Clark` (`100` G, `home_win_z=-2.9`).
   - **TS Integration:** Exported zero-bookmaker module `packages/prediction-engine/src/nfl/archive2-nfl-situational-priors.ts` in `index.ts` (`A_WIRED_ACTIVE: 953`, `B_HIGH_SIGNAL_ORPHAN: 465`, `10/10` `tsx --test` passing).

4. **VAKYR Pre-Match Calibration Benchmark (`archive (5).zip`):**
   - Period: `2026-09-01..2026-11-18` across `38,241` matches (`267,529` bin observations across `48` overall bins).
   - Sample-weighted ECE: **`0.035692`**, Reflected-Gaussian kernel `smECE` (`bw=0.05`): **`0.024858`**, worst single bin calibration gap: `0.3811`.
