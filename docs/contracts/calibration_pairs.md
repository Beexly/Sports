# Contract: prop calibration pairs

**Producer:** `scripts/ops/build_prop_calibration_pairs.py`
**Consumers:** `sovereign_v66_props_fwl_venn_abers_bivariate_engine.calibrate_v66_prop_projection`, `corpus_derived_prop_gates.py`
**Cadence:** rebuilt after each slate settles

Required fields
- `schema` = `gse_prop_calibration_pairs_v1`
- `temperature`, `n_pairs`, `base_rate`, `raw_brier`, `temperature_brier`
- `pairs[]` each with `game`, `player`, `stat`, `line`, `mean`, `sd`, `actual`, `p_raw`, `y`

Guarantees
- `y` is 1 only when `actual > line`, 0 otherwise
- every pair traces to a box score cached under `data/engine/prop_calibration_boxscores/`
- folds group by `game`, never by row

Failure mode this prevents: the synthetic 12-point calibration fixture that made published prop probabilities meaningless.
