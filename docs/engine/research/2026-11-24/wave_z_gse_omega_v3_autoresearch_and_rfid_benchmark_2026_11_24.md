# Wave Z Audit: GSE-Omega v3.0 Zero-Peek Line-Free Autoresearch & Non-Stationary RFID Benchmark

- **Source Reference**: `https://gemini.google.com/share/a309ead6a1cd` (implemented clean-room and measured strictly from real local warehouse data)
- **Additive LanceDB Mind Index**: `20252` docs (`native_lancedb=True`)
- **Total Matrix Equations**: `10051` (`EQ-WZ-001`..`EQ-WZ-008`, `matrix_sha256` updated)
- **Quarantined Non-Predictive Repos (`weight=0.0`)**: `5`

## Real Local Zero-Peek Line-Free Benchmark (Tuned 2016-2021 Only -> Blind OOS 2022-2026)
- **Pruned Spine Features**: `10` (down from 15), `use_orthogonal_synergy=True`, `frozen_base_l2=95.0`
- **Inner Dev Brier (2017-2021, N_tuning only)**: `v2_baseline=0.22195` -> `pruned=0.22141` -> `spliced=0.22050`
- **OOS 2017-2025 (n=2375)**: `v2=0.6438 / brier=0.22149` vs `v3_master=0.6430 / brier=0.22033` (`DM z=-1.661`, `p_one=0.0484`, `cox_slope=1.114`, `ece=0.0413`)
- **Blind Unseen 2022-2025 (n=1084)**: `v2=0.6504 / brier=0.22094` vs `v3_master=0.6448 / brier=0.22004`
- **Holdout 2026 W1-W11 (n=161)**: `v2=0.6398 / brier=0.21775` vs `v3_master=0.6646 / brier=0.21617`

## Real Local NGS RFID Receiving Benchmark (2018-2026 OOS)
- **Evaluated Player-Weeks**: `10257` (`half_life=4.5 seasons`)
- **MAE (yds)**: `naive=27.2257`, `ols=26.8241`, `v3_rfid=26.5104` (`DM z vs OLS=-9.584`, `DM z vs naive=-9.499`)
- **Online ACI Coverage**: `80% realized=0.7999` (`width=40.876` yds), `90% realized=0.8999` (`width=53.866` yds)

## Governance, RSPL/SEPL Lineage & ARA Seal
- **RSPL Active SEPL Commit**: `sepl-003-spliced-master` (`rolled_back=1`)
- **ARA 6-Dim Mean / ResearchClawBench**: `96.85` / `97.71` (`New-Discovery`)
