# Sovereign V62: Clean-Room Bayesian TAN Trap/Anomaly Engine & 20-Repository Intake Audit (2026-11-25)

## 1. Executive Summary

This dossier documents **Sovereign V62** (`BK-557..BK-562`, Surface 22 on `GSESovereignMasterEngine`), covering the 20-unique-repository intake wave submitted on `2026-11-25` (21 URLs total, with `aarsaputra/MasqOverflow-Suite` listed twice) and prioritizing the centerpiece mathematical architecture observed in `KirHash/Bayesian-Network-based-Intrusion-Detection-System`.

Under **AGENTS.md Section 2.3 (`INGEST-AND-LEARN`)** and **Section 1 (`Visibility & License Law`)**:
- `KirHash/Bayesian-Network-based-Intrusion-Detection-System` carries **no open-source license** (`NONE_ALL_RIGHTS_RESERVED`) -> tagged `COMMERCIAL_USE_BLOCKED: true`, `LEARN_AND_REASON_ONLY: true`, **zero bytes of vendor code copied**.
- All mathematical kernels (`BK-557..BK-561`) are synthesized 100% from clean-room classical first principles: Friedman, Geiger & Goldszmidt (1997) Tree-Augmented Naive Bayes (`TAN`), Chow & Liu (1968) Maximum-Weight Spanning Trees (`MWST`), Cox/Platt monotone log-odds calibration, asymmetric orthogonal second-opinion confirmation, generative coarse-bin surprise tails, and Population Stability Index (`PSI`) drift monitoring.
- All **9** offensive/pentest/WiFi-firmware/OSINT/recon repositories (`MasqOverflow-Suite`, `Evil-M5Project`, `artex`, `scopeweaver`, `www-project-torbot`, `MailAccess`, `scan4all`, `rea`, `Argus`) plus **3** AGPL/GPL copyleft repositories (`artex`, `scopeweaver`, `SonalPi`) are strictly quarantined (`0` bytes imported, vendored, linked, or executed).

---

## 2. Clean-Room Mathematical Kernels (`BK-557..BK-562`)

### `BK-557`: Tree-Augmented Naive Bayes (`TAN`) via Class-Conditional Mutual Information (`CMI`)
Naive Bayes assumes conditional independence among correlated prop/market telemetry features (`snap_pct`, `route_share`, `open_to_current_line_move`, `injury_practice_load`), double-counting redundant signals and producing overconfident posteriors. Following Friedman, Geiger & Goldszmidt (1997):
1. Continuous features are discretized strictly on the chronological training window (`n_bins = 16` equal-frequency quantiles, zero test-set peek).
2. Pairwise class-conditional mutual information is computed with Dirichlet/Laplace smoothing:
   `I(X_i; X_j | C) = sum_c P(C = c) sum_{u,v} P(x_i = u, x_j = v | c) log( P(x_i = u, x_j = v | c) / (P(x_i = u | c) P(x_j = v | c)) )`
3. Prim's algorithm extracts the Maximum-Weight Spanning Tree (`MWST`) oriented from root feature `0`, yielding exact vectorized `O(d)` log-CPD scoring per candidate and exact binary trap log-odds `l_raw(x) = logsumexp_{c >= 1} log P(C = c, x) - log P(C = 0, x)`.

### `BK-558`: Chronological 2-Parameter Monotone Log-Odds Recalibrator (`<= 78/100` Ceiling)
Even after tree augmentation, generative Bayesian networks push log-odds toward `0` or `1` when correlated features fire together. Fitting `l_cal = a * l_raw + b` with strictly positive slope `a = exp(log_a) > 0` on a chronological validation split (`56% train / 14% val / 30% test`):
- Preserves **100.0%** of candidate rank ordering (`Spearman rho == 1.0000` between raw and recalibrated log-odds);
- Shrinks out-of-sample Brier error on the held-out `30%` chronological test split;
- Enforces the hard `<= 78/100` integer conviction ceiling (`shrunk_confidence_int`).

### `BK-559`: Asymmetric Orthogonal Second-Opinion Confirmation Gate
A primary generative `TAN` alert (`trap_prob >= tau_primary`) is checked against an orthogonal axis-aligned interaction auditor (`forest_second_opinion_prob`):
- **Asymmetry invariant:** The secondary auditor **never** creates traps/alerts when the primary `TAN` detector is calm (`primaryFired == false => confirmedTrap == false`).
- **False-alarm suppression:** Primary alerts vetoed by the secondary auditor are marked `CLEARED_SECOND_OPINION_OVERRULED_FALSE_ALARM`, slashing benign false-positive rates without blind averaging.

### `BK-560`: Coarse 4-Bin Generative Benign-Surprise (`99.5th` Percentile) Novelty Tail
Supervised classifiers only recognize failure modes present in historical training labels. `BK-560` fits a coarse `4`-bin marginal model strictly on clean training candidates and scores `S_coarse(x) = -sum_j log P_coarse(b_j(x) | CLEAN)`. Any candidate exceeding the `99.5th` percentile of clean training surprise (`0.5%` nominal tail rate) routes to `PASS_NOVEL_MARKET_ANOMALY` even if supervised classifiers predict clean.

### `BK-561`: Per-Source `PSI` Drift Watcher & Spherical Stadium Solar-Glare Penalty
Computes `PSI = sum_b (q_b - p_b) log(q_b / p_b)` paired with the observed-to-calibrated `0.5%` anomaly tail ratio (`STABLE` `< 0.10`, `WARNING` `[0.10, 0.25)`, `DRIFT_QUARANTINE` `>= 0.25` or `>= 6x` tail spike), plus a clean-room 3D spherical solar-elevation/azimuth catch-glare penalty (`0.0` indoors or closed roof; active when `2 deg < elev < 42 deg` aligned with open west-axis stadium sightlines).

### `BK-562`: 20-Repository Provenance, Copyleft & Offensive Quarantine Gate
Codifies deterministic governance across all 20 unique repositories in Python (`intelligence/kernels/sovereign_v62_tan_ids_second_opinion_and_drift_firewall.py`), TypeScript (`packages/prediction-engine/src/sovereign-v62-tan-second-opinion-drift.ts`), and JSON (`docs/data-sources/research/2026-11-25/twenty_repo_wave_provenance_and_quarantine_2026_11_25.json`), including the defensive container lesson from `failsafe-security/artex` (blocking unverified prebuilt Docker images in favor of SHA-pinned source builds after the Nov 2026 upstream `tomicdd/artex` image backdoor).

---

## 3. End-to-End Wiring Verification

1. **Python Kernel Spine:** `intelligence/kernels/sovereign_v62_tan_ids_second_opinion_and_drift_firewall.py` (`BK-557..BK-562`).
2. **Stage-0/Stage-2 Prop Trap Firewall:** `intelligence/kernels/recent_snap_role_trap_firewall.py` (`audit_prop_candidate_traps` + `audit_board_tan_second_opinion_and_psi_drift`).
3. **Unified Sovereign Master Engine:** `intelligence/gse_unified_sovereign_engine.py` (`system_readiness_snapshot_v62` -> `562` active kernels, `Surface 22` `evaluate_v62_tan_ids_second_opinion_and_drift`, preserving `V59 = 540` and `V61 = 556` backwards compatibility).
4. **MCP Server:** `intelligence/mcp/gse_intelligence_mcp_server.py` (`gse_evaluate_v62_tan_ids_second_opinion_and_drift`).
5. **Client-Safe TypeScript Parity (`< 1e-9`):** `packages/prediction-engine/src/sovereign-v62-tan-second-opinion-drift.ts` exported via `packages/prediction-engine/src/index.ts` (zero Node builtins).
