# Corpus Ingestion & Wiring Closure: 35-Entry BibTeX ArXiv Stack & 2026 Master Compendium

Date: 2026-12-08 (UTC)
Classification: `INGEST-AND-LEARN` (Primary arXiv PDFs SHA-256 verified, `retracted_count: 0`)
Machine Receipt: `docs/arxiv-program/research/2026-12-08/bib35_arxiv_compendium_verified_receipt.json`
Trainer Mind Feed: `brain/feeds/2026-12-08/bib35_arxiv_and_compendium_2026_12_08.jsonl`

## 1. Honest Pre-Fix Audit Findings (Why Prior Intelligence Sat Disconnected)

A full audit across the 35 BibTeX records (34 arXiv papers + internal `galaxy-sports-edge-2026` Master Data Compendium) revealed five concrete failure modes prior to this wave:

1. **Completely Missing Core Calibration Theory (`2401.14483v4`):** Derr & Williamson (*Evaluation Metrics as Averaged Outcomes of Fair Gambles*) had 0 hits across docs, scripts, Python kernels, equation registries, and Mind feeds.
2. **Unwired Tournament Model (`2503.21790v1`):** McIver, Avalos & Nayak (*March Madness Tournament Predictions Model*) had only 1 pending-rationale entry, 0 Python/TS implementations, and 0 Mind feeds.
3. **Alias Disconnect (`2610.28480v3`):** *SuperMimic* was referenced only via `supermimic.github.io`, missing its canonical arXiv ID `2610.28480v3` and PDF provenance.
4. **Placeholder Mismatch in TypeScript (`2609.07617v1`):** `packages/data-ingestion/src/2609-07617v1-score-model.ts` contained copy-pasted soccer Poisson / Dixon-Coles goal formulas instead of Xie & Muppidi's actual hierarchical point-game-tiebreak-set Markov recursion and Trace conjugate serve-shrink formula `pa = (n1*r1 + kappa*pi1)/(n1+kappa)`.
5. **Runtime Disconnection Across Live Gates:**
   - `2602.09982v1` (Michael Beuoy, *Kelly Betting as Bayesian Model Evaluation*) was only a string tag in `intelligence/jev/jev_curate.py` rather than an executable market-clearing equilibrium consensus and win-share Kelly credibility updater.
   - `2505.22332v2` & `2503.16395v4` (Relative-Likelihood Credal Sets & Imprecise Forecasts) and `galaxy-sports-edge-2026` (`gse_master_compendium_2026_loader.py`) were missing from `scripts/ops/gse_sniper_card.py` and `scripts/ops/verify_and_wire_all_layers_before_sim.py`.
   - `2112.07002v1` (Clark exact correlated Gaussian maximum) and `2604.13796v1` (urgency-aware DFS contest overlay ranking) in `wave_af_thread2_39papers_sports_optimization_kernels.py` were uncalled by `scripts/ops/dfs_stochastic_milp_optimizer.py` and `intelligence/dfs/dfs_and_fantasy_accuracy_engine.py`.
   - Zero of the 35 entries were queryable via `packages/mcp-equations-server`.

## 2. Primary Verification & Closure

All 34 PDFs were fetched from `arxiv.org/pdf/<id>`, verified for `%PDF` binary headers, SHA-256 checksummed, scanned for retraction/withdrawal markers (`retracted = 0`), and reconciled against live `export.arxiv.org` API metadata alongside `data/nflverse/gse_master_compendium_2026_11_20.json` (`teams_count: 32`, `causal_valid_from_week: 11`). All 35 normalized lessons and equations now feed the trainer cleanly via `brain/feeds/2026-12-08/bib35_arxiv_and_compendium_2026_12_08.jsonl` and expose queryable metadata in `@gse/mcp-equations-server`.

## 3. Closure Wave: Stream 16C Live Wiring, TypeScript Paper Repairs & NFKD Author Restoration (2026-12-08)

- **Stream `16c` Live Engine Closure (`16b -> 16c -> 16d`):** Wired `spatial_ghosts_and_step_turn_evaluator.py` into `scripts/ops/gse_coach_mind_simulator.py` (adding 9 swap-symmetric conditioner keys including strict `0.0` null holds), `scripts/ops/gse_connected_game_workflow.py` (`stream_16c_spatial_ghosts_step_turn_and_shac`), and `scripts/ops/verify_and_wire_all_layers_before_sim.py` (`verify_layer_4` deterministic checks for `2603.17866v3` scaled-arcsine invertibility, `2604.01491v2` Table 5 multinomial trench BT weights, `2303.05774v1` `<4`-game combine decay, and `2610.28480v3` SuperMimic SHAC + IZOF; `verify_layer_6` 160-key & swap-antisymmetry gate).
- **Authentic TypeScript Paper Repairs:** Replaced off-topic/generic implementations while preserving every `inventory.json` exported symbol in:
  - `packages/data-ingestion/src/2604-01491v1-tracklet-association.ts`
  - `packages/data-ingestion/src/1602-08754v2-tracking.ts`
  - `packages/data-ingestion/src/2501-05873v1-market-feed.ts`
  - `packages/prediction-engine/src/2409-09884v1-dynamic-quantification-of-player-value.ts`
- **NFKD Pure-ASCII Author Restoration:** Restored all 14 stripped-vowel author names across `bib35_arxiv_compendium_verified_receipt.json` and `bib35_arxiv_and_compendium_2026_12_08.jsonl` via NFKD Latin transliteration (`Velez Jimenez`, `Roman Alberto`, `Jose Manuel`, `Matej Uhrin`, `Gustav Sourek`, `Ondrej Hubacek`, `Filip Zelezny`, `Jil Klunder`, `Jonathan Stalberg`, `Timo Lohr`, `Eyke Hullermeier`, `Luis Meireles`, `Joao Mendes-Moreira`, `Jonathan Pipping-Gamon`).
