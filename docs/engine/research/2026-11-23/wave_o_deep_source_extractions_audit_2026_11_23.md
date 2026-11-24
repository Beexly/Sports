# Wave O: Deep Source-Code Algorithmic Extractions & Re-Benchmark Audit (2026-11-23)

- **Equation Matrix:** `total_equations = 9976` (`EQ-WO-H2O-TE-001` .. `EQ-WO-DSBOT-STEWARD-005`)
- **Real Trench Bug Fixed:** `f4_trench_mismatch_diff` now computes `(hm_lag_pg_qa * aw_lag_sack_allowed) - (aw_lag_pg_qa * hm_lag_sack_allowed)` instead of subtracting `hm_lag_pg_qa` against itself.

## 1. H2O-3 Target Encoding (`ref`, `coach`, `stadium`) & Logit-Space SuperLearner OOS (`2018-2026`)
- **Spread ATS SuperLearner (`none`):** `{'n': 2231, 'wins': 1108, 'losses': 1123, 'accuracy': 0.4966, 'brier': 0.25002, 'log_loss': 0.69319}` | Dome: `{'n': 678, 'wins': 337, 'losses': 341, 'accuracy': 0.4971, 'brier': 0.25, 'log_loss': 0.69314}` | 2026: `{'n': 156, 'wins': 80, 'losses': 76, 'accuracy': 0.5128, 'brier': 0.24714, 'log_loss': 0.68741}`
- **Spread ATS SuperLearner (`logit`):** `{'n': 2231, 'wins': 1107, 'losses': 1124, 'accuracy': 0.4962, 'brier': 0.25002, 'log_loss': 0.69318}` | Dome: `{'n': 678, 'wins': 336, 'losses': 342, 'accuracy': 0.4956, 'brier': 0.24999, 'log_loss': 0.69313}` | 2026: `{'n': 156, 'wins': 80, 'losses': 76, 'accuracy': 0.5128, 'brier': 0.24713, 'log_loss': 0.68739}`
- **Totals O/U SuperLearner (`none`):** `{'n': 2269, 'wins': 1179, 'losses': 1090, 'accuracy': 0.5196, 'brier': 0.24925, 'log_loss': 0.69165}` | Outdoor: `{'n': 1584, 'wins': 817, 'losses': 767, 'accuracy': 0.5158, 'brier': 0.24915, 'log_loss': 0.69144}`
- **Totals O/U SuperLearner (`logit`):** `{'n': 2269, 'wins': 1179, 'losses': 1090, 'accuracy': 0.5196, 'brier': 0.24925, 'log_loss': 0.69165}` | Outdoor: `{'n': 1584, 'wins': 817, 'losses': 767, 'accuracy': 0.5158, 'brier': 0.24915, 'log_loss': 0.69144}`

## 2. Empirical Proofs on Local Datasets
- **Splink EM + Term Frequency (`ff_playerids` n=12542):** EM converged=`True` in `25` iters; `'williams'` TF=`0.017861` (log2 adj `-1.8440`) vs `'tagovailoa'` TF=`0.000159` (log2 adj `+2.5808`), delta `+4.4248` bits.
- **UnravelSports 20-Dim Node + 9-Dim Edge + BDB25/26:** Node shape `[23, 20]`, Edge shape `[179, 9]`, Delaunay+Ball density `0.3384`, BDB25 plays=`16124`, BDB26 cov rows=`173150`.
- **OCRFlux + DeepSeek-OCR-2 + ColPali + OmniDocBench + LanceDB:** Cross-page merge header dedup=`True`, TEDS-lite roundtrip=`1.0`, DeepSeek loop tokens removed=`2`, Live 13,170-doc LanceDB top hit=`{'doc_id': 'EQ-AERO-001', 'rrf_score': 0.048223}`.
