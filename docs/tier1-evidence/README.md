# Tier-1 Phase 2 evidence (2026-12-01)

Produced by gse-ml-service `verification/gse_calibration_and_reapo_gate.py` (Beexly/gse-ml-service, branch feat/gse-tier1-rollout-2026-12-01, 8/8 tests pass) on `data/engine/phase54_v21_oos_games.parquet`.

- `report_v21.json`: grouping-loss segments (roof, wind, rest diff, TNF/primetime, fav/dog) and risk-coverage curve 100 -> 20 coverage.
- `gate_phase55_v22.json`, `gate_phase71_v32.json`, `gate_phase72_v33.json`: 5-run 95 CI paired-bootstrap Brier gate vs base. All three FAIL_REVERT (CI crosses 0), so none is promoted.

BASELINE DISCREPANCY: this log reproduces Brier 0.21788 (n=2751, 2016-2025) and 0.21861 (n=1136, 2022-2025). The brief's 0.21642 / 0.21631 were NOT reproduced from this artifact. Do not cite the brief numbers as measured here.
