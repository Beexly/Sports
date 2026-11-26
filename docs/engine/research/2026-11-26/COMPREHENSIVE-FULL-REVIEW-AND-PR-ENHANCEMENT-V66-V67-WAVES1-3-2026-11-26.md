# Comprehensive Full Review & PR Enhancement Dossier: Sovereign V66/V67, Waves 1-3 & SGP/Stage-5 Money Path

**Date:** 2026-11-26  
**Review Skills Executed:** `/antigravity-skills:comprehensive-review-full-review` (4-Phase Assessment) & `/antigravity-skills:comprehensive-review-pr-enhance`  
**Scope Inspected:**  
- **Git Commit Window (`ff13e50b6..5a38bb8ca`):** `5` commits, `47` files changed (`+192,949 / -45` lines) covering OpenAlex 12-capability client, Wave 1-2 harvests (`5,753` works), Sovereign V67 kernels (`BK-587..BK-592`), Batch 10 hard-quarantine ledger (`92/92`), and Wave 3 authenticated Kaggle / 100% SportRxiv (`908`) / IEEE TechRxiv (`252`) / OpenReview API v2 (`419`) + `12` MCP tools.  
- **Money-Path & Calibration Interfaces Audited Line-by-Line:** `apps/web/lib/tools/sgp-frechet-hoeffding.ts` (L1-71), `packages/prediction-engine/src/nfl/sgp-copula.ts` (L1-326), `apps/web/lib/data-sources/neon-odds-devig-loader.ts` (L1-220), `scripts/ops/compile_official_confidence_card.py` (L1-420), `intelligence/kernels/sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet.py` (L1-515), `intelligence/mcp/gse_intelligence_mcp_server.py` (L750-1600), and `docs/engine/research/2026-11-26/batch10_malware_osint_drm_quarantine_and_benign_collisions_2026_11_26.json` (L1-160).

---

## PART I: 4-Phase Comprehensive Full Review (`/antigravity-skills:comprehensive-review-full-review`)

### Phase 1: Code Quality & Architecture Review

#### 1A. Code Quality & Correctness Findings
1. **[P1] Un-devigged Inputs + Linear Blend in Public SGP Tool (`apps/web/lib/tools/sgp-frechet-hoeffding.ts` L46-59):**  
   `computeFrechetHoeffdingSgp` passes raw vig-inflated `americanToImpliedProb` into `independentJointProb`, `frechetLowerBound`, and `frechetUpperBound`, then uses a linear convex combination `independent + correlationLambda * (upper - independent)` rather than a true copula. For balanced `-110/-110` legs (`0.5238` raw instead of `0.50` fair), `independentJointProb` reads `0.2744` instead of `0.25` (+2.44pp inflated fair baseline), silently understating the sportsbook's `hiddenVigTaxPct`.
2. **[P1] Artificial `0.28` Ceiling Clips Heavy-Favorite 3-Leg Parlays (`packages/prediction-engine/src/nfl/sgp-copula.ts` L90):**  
   `jointThreeLegExceedance` returns `Math.min(0.28, upperBound, Math.max(frechetLower, joint))`. For three `-300` anchor/edge legs (`p = 0.75` each), true independence is `0.4219` and even the exact Frechet lower bound (`max(0, 2.25 - 2)`) is `0.25`; capping at `0.28` corrupts Stage-5 EV computation on chalky SGP scripts. Furthermore, `evaluateFiveRegimeRVineSgp` (L293-307) mixes a linear heuristic offset (`pj + 0.18 * rotSign * load * (v0 - 0.5)`) rather than exact copula conditional CDFs `dC/dv`.
3. **[P1] Falsy-Zero Bug & Unwired V66 Epistemic Gate (`scripts/ops/compile_official_confidence_card.py` L207, L221-222):**  
   - Line 207: `float(rc.get("book_line") or rc.get("line") or 0.0)` and L221-222 (`rc.get("devig_market_prob") or 0.5`, `rc.get("edge_vs_devig") or (wp - devig_p)`) treat valid `0.0` floats (e.g., exact pick'em spread `line = 0.0` or zero-edge `0.0`) as falsy and fall back to unintended defaults. Use explicit `val if val is not None else ...`.  
   - Compiler emits `antigrift_passed == True` without yet enforcing `BK-579` Cross-Venn-Abers interval width (`p1 - p0 <= 0.10`), `p0_lower > devig_market_prob`, or `BK-583` SmoothECE thresholds (actively pinned by 45 local TDD-Red tests).
4. **[P2] Narrow Shin Upper Bracket Diverges Across Languages (`apps/web/lib/data-sources/neon-odds-devig-loader.ts` L65, L207 vs `sovereign_v67_...py` L218):**  
   TS `shinFromImplied` (L65) and `estimateZ` (L207) bracket insider share `z` in `[0, 0.5]`, whereas Python `bk589_shin_insider_devig` (L218) uses `[0, 1 - 1e-9]`. On high-overround multi-way markets (e.g., 10-way First TD Scorer or Anytime TD pools where `z_hat > 0.5`), the TS bisection saturates at `0.5` and fails to solve exact equality before post-hoc normalization absorbs the residual.
5. **[P2] Duplicate Edge Overwrite in `bk587_hodgerank_pairwise_intransitivity` (`sovereign_v67_...py` L97-100):**  
   While the normal equations (L68-77) treat repeated `(i, j)` matchups additively weighted by `w_ij`, the triangle curl extractor (L97-100) overwrites `edge_map[(i, j)] = y_ij` with the last occurrence instead of taking a weighted average of repeated season/home-away matchups.

#### 1B. Architecture & Modularity Review
1. **[P2] Cross-Runtime Engine Duplication (3 SGP Engines, 2 Shin Solvers):**  
   SGP logic is split across `sgp-frechet-hoeffding.ts` (linear Frechet UI tool), `sgp-copula.ts` (K13 Higham + 5-regime R-Vine + 2-leg Clayton), and Python `bk591_frechet_hoeffding_clayton_sgp_bounds` (8,000-draw antithetic Gaussian + Marshall-Olkin Clayton), without a shared golden vector fixture verifying cross-runtime parity.
2. **[P2] Monolithic MCP Registry Flags (`intelligence/mcp/gse_intelligence_mcp_server.py` L1214-1515):**  
   The file is now `3,559` lines with 8 stacked opt-in boolean flags (`include_v61_extensions` through `include_v68_research_extensions`) inside `list_tools()`. Future domains should mount modular sub-registries instead of appending inline schemas into one file.

---

### Phase 2: Security & Performance Review

#### 2A. Security Audit Summary
- **Verified Passes (`ff13e50b6..5a38bb8ca` + Money Path):**
  - **0 Secret Leaks:** Verified clean across `79,453` tracked files; 5 legacy hardcoded OpenAlex keys scrubbed in `68a9bf964`; `.env.local` and `~/.kaggle/access_token` remain strictly untracked/gitignored.
  - **Fail-Closed Supply-Chain Quarantine (`bd0da23df`):** `92/92` Batch 10 nation-state malware/C2/DRM/exploit/doxxing targets hard-blocked with `zero_bytes_cloned_from_quarantined: true` (`24` nation-state malware/C2, `6` DRM, `26` offensive pentest, `36` breach/doxxing OSINT). Benign MIT name collisions (`fla-org/flame`, `caiuswang/regin`, `pawelmalak/flame`, `tesseract-ocr/tesseract`, `Ciphey/Ciphey`) were AST-verified separately.
  - **DB Hygiene (`neon-odds-devig-loader.ts` L22-24):** Strict read-only queries + `sanitizeDbError` preventing connection-string leakage.
  - **Supermartingale Bounds (`sovereign_v67_...py` L432-440):** `bk592_anytime_valid_grow_eprocess_drift_guard` clamps predictable `lam_t` inside `[-0.95/(1-p_t), 0.95/p_t]`, guaranteeing strictly positive wealth multipliers and preventing lookahead leaks via `idx == 0 -> lam_t = 0.0`.
- **Reliability / Input-Validation Defect:**
  - **[P1] Unchecked `np.linalg.cholesky(R)` Crash Risk (`sovereign_v67_...py` L343, L351):** Adding `1e-8 * np.eye(k)` does NOT make a non-PSD empirical correlation matrix positive definite (`min_eig < -1e-8`), causing `np.linalg.cholesky(R)` to raise `LinAlgError` on noisy multi-leg prop empirical correlations. Must route through Higham PSD eigenvalue clipping (`max(eig, 1e-5)`) before Cholesky.

#### 2B. Performance & Scalability Findings
1. **[P2] Scalar Python `math.erf` Loop Inside `bk591` Monte Carlo (`sovereign_v67_...py` L358):**  
   `np.vectorize(math.erf)(g / math.sqrt(2.0))` executes an `O(n_mc * k)` Python object-loop (`32,000` scalar Python callbacks per `8,000`-world 4-leg SGP call). Replacing `np.vectorize(math.erf)` with pure NumPy Abramowitz-Stegun vectorized polynomial `erf` (max error `< 1.5e-7`) or `scipy.special.erf` eliminates the GIL/callback bottleneck (~20x faster).
2. **[P2] Double Bisection Solve per Bookmaker (`neon-odds-devig-loader.ts` L180, L184, L203-216):**  
   `consensusDevig` runs 80 bisection iterations inside `shinFromImplied` (L67) AND immediately re-runs 60 bisection iterations inside `estimateZ` (L209) over the exact same `implied` array. Returning `{ probs, z }` from one shared solver eliminates 43% of de-vig CPU work.
3. **[P2] Repository Pack Bloat from Pretty-Printed Corpus JSON (`ff13e50b6..5a38bb8ca`):**  
   `OPENALEX_LIVING_SLR_CORPUS_2026_11_26.json` spans **`172,044` lines** in one pretty-printed JSON file alongside `openalex_v66_cli_harvest_2026_11_26.json` (`2,283` lines) and `omni_harvester_12lane_wave2_2026_11_26.json` (`4,967` lines). Heavy research dumps >5 MB should be compacted or offloaded to Cloudflare R2 (`0` egress) with SHA-256 index manifests in git.

---

### Phase 3: Testing & Documentation Review

#### 3A. Test Coverage & Gaps
- **Verified Passing Baselines (Post-`5a38bb8ca`):** `29 passed` across 6 Wave 1-3 & Sovereign V67 pytest suites + `6 passed` existing compiler tests. `45` tests in `tests/test_stage5_v66_venn_abers_and_smoothece_card_compiler_red.py` remain intentionally failing (Red phase, untracked locally).
- **Specific Untested Edge Cases to Add:**
  1. `bk591_frechet_hoeffding_clayton_sgp_bounds` with an indefinite/non-PSD empirical correlation matrix (`diag=1`, `rho_12=0.9, rho_13=0.9, rho_23=-0.9`).
  2. `jointThreeLegExceedance(0.75, 0.75, 0.75)` heavy-favorite 3-leg SGP regression test (`>= 0.42`).
  3. `compile_official_confidence_card` regression test with `line=0.0` pick'em spread and `edge_vs_devig=0.0`.
  4. `shinFromImplied` high-overround (`booksum = 1.65`, 10-way prop pool) probability sum `== 1.0` + parity against `bk589_shin_insider_devig`.

#### 3B. Documentation Drift & Naming Audit
1. **[P3] Docstring vs. Implementation Drift (`neon-odds-devig-loader.ts` L17-20 vs L146-150):**  
   Header comment states every family is picked up if rows exist, yet `PRICE_COLUMNS` only defines `H2H`, `SPREADS`, and `TOTALS`; unknown families return `null` on L171 without warning telemetry.
2. **[P3] Asymmetric Naming Convention in `gse_intelligence_mcp_server.py` (L1281, L1294):**  
   `gse_evaluate_v63_openjev2_gpm_firth_glicko2_imm_cascade` is gated under `include_v64_extensions`, and `gse_evaluate_v64_survival_murphy_dc_bt_ukf` is gated under `include_v65_extensions` (1-version offset in tool names vs flags). Preserve aliases if referenced by downstream callers; standardize new names cleanly.
3. **[P3] Compact Test Mock Boundary:** Keep OpenAlex/SportRxiv/OpenReview integration mocks isolated per test module with no shared test-harness leakage.

---

### Phase 4: Best Practices, Pure ASCII & CI/CD DevOps Compliance

- **Compliant:** Pure 7-bit ASCII enforcement in Wave 1-3 scripts and JSONL feeds, `brain/mind.jsonl` single-writer boundary preserved, deterministic SHA-256 checksums (`compiler_card_sha256`, `ledger_sha256`, `content_sha256`), and Windows signal-handler fallbacks implemented in `gse_openalex_client.py`.
- **Recommended CI Guardrail Upgrades:**
  1. Add a git staged-blob size warning/gate (`> 5 MB` JSON -> compact JSONL or R2 pointer);
  2. Add cross-runtime TypeScript <-> Python numerical parity test (Shin + Frechet-Hoeffding + Clayton) in CI;
  3. Split MCP extension registries into plugin modules loaded by `gse_intelligence_mcp_server.py`.

---

### Consolidated Remediation Matrix (0 P0 | 5 P1 | 6 P2 | 3 P3)

| ID | Sev | Location | Issue | Fix |
|---|---|---|---|---|
| **REV-01** | **P1** | `apps/web/lib/tools/sgp-frechet-hoeffding.ts` L46-59 | Raw vig-inflated odds fed to Frechet bounds + linear interpolation | Wire `shinDevig` prior to joint bounds + align to Clayton/Gumbel bounds |
| **REV-02** | **P1** | `packages/prediction-engine/src/nfl/sgp-copula.ts` L90, L293-307 | Hard `0.28` cap breaks favorite 3-leg SGPs; linear heuristic R-Vine offset | Remove `0.28` cap; enforce exact `[fLo, fHi]` & exact copula partial `dC/dv` |
| **REV-03** | **P1** | `scripts/ops/compile_official_confidence_card.py` L207, L221-222 | Falsy-zero `or` fallback corrupts `0.0` lines/edges; V66 Venn-Abers/SmoothECE unwired | Use `is not None`; promote 45 TDD-Red tests to Green with `BK-579`/`BK-583` gates |
| **REV-04** | **P1** | `intelligence/kernels/sovereign_v67_...py` L343, L351 | `np.linalg.cholesky` crashes (`LinAlgError`) on non-PSD empirical matrices | Project `R` via eigenvalue clipping (`>= 1e-5`) & unit diagonal renormalization |
| **REV-05** | **P1** | `apps/web/lib/data-sources/neon-odds-devig-loader.ts` L65, L207 | Bisection bracket `hi = 0.5` fails exact Shin solve on `>50%` multi-way overround | Set `hi = 1 - 1e-9` matching `BK-589` & validate with multi-way parity test |
| **REV-06** | **P2** | `intelligence/kernels/sovereign_v67_...py` L358 | `np.vectorize(math.erf)` scalar Python loop in Monte Carlo | Replace with vectorized pure-NumPy Abramowitz-Stegun `erf` |
| **REV-07** | **P2** | `apps/web/lib/data-sources/neon-odds-devig-loader.ts` L180-216 | Duplicate 80-iter + 60-iter bisection per bookmaker | Return `{fairProbs, z}` from one solver call |
| **REV-08** | **P2** | `intelligence/kernels/sovereign_v67_...py` L97-100 | `edge_map` overwrites repeated `(i, j)` edges instead of weight-averaging | Accumulate weighted sum per directed pair before triangle curl check |
| **REV-09** | **P2** | `sgp-copula.ts` vs `sovereign_v67_...py` | 3 SGP & 2 Shin implementations lack cross-language golden parity check | Add shared JSON golden parity fixture tested in Vitest + Pytest |
| **REV-10** | **P2** | `intelligence/mcp/gse_intelligence_mcp_server.py` L1214-1515 | `3,559`-line server with 8 inline extension flag blocks | Extract tool schemas/dispatchers into versioned domain modules |
| **REV-11** | **P2** | `docs/arxiv-program/research/2026-11-26/OPENALEX_LIVING_SLR_CORPUS_2026_11_26.json` | `172,044`-line pretty-printed JSON committed in git pack | Offload multi-MB archives to Cloudflare R2 + keep SHA-256 index in git |
| **REV-12** | **P3** | `apps/web/lib/data-sources/neon-odds-devig-loader.ts` L17-20, L146-150 | Docstring implies all market families supported; `PRICE_COLUMNS` lacks props/halves | Document supported families + log telemetry when unknown families skipped |
| **REV-13** | **P3** | `intelligence/mcp/gse_intelligence_mcp_server.py` L1281, L1294 | Tool name prefixes `v63`/`v64` lag flag names `v64`/`v65` by 1 | Add clean aliases while preserving backward compatibility |
| **REV-14** | **P3** | Repo CI guardrails | No automated check preventing >5 MB JSON commits | Add blob-size warning check to repo audit script |

---

## PART II: Pull Request Enhancement Package (`/antigravity-skills:comprehensive-review-pr-enhance`)

### Proposed PR Title
`feat(research-engine): integrate 5,753-work OpenAlex & Wave 3 corpora, Sovereign V67 kernels (BK-587..BK-592), and 92-target quarantine firewall`

### Summary & Scope (`ff13e50b6..5a38bb8ca`)
This wave delivers the autonomous multi-index scholarly harvest, Sovereign V67 mathematical frontier kernels, fail-closed offensive/malware quarantine boundary, and MCP tool expansion across `5` commits (`47` files, `+192,949 / -45` lines):
- **`ff13e50b6` & `7943a21b2` (OpenAlex Power Client + Wave 1):** Built full 12-capability `scripts/ops/gse_openalex_client.py` (with Windows signal fallback), wired `7` MCP tools, and harvested `2,160` works across `24` domains into trainer-ready feeds.
- **`68a9bf964` (Security & CLI/MCP Harvest):** Scrubbed `5` legacy hardcoded OpenAlex keys, added `9` OpenAlex MCP tools, and enforced strict credential hygiene.
- **`bd0da23df` (Wave 2 + Sovereign V67 + Quarantine):** Added `3,593` net-new OpenAlex works across `36` domains (`5,753` total), implemented `BK-587` HodgeRank, `BK-588` Black-Litterman Stack, `BK-589` Shin de-vig, `BK-590` Tweedie shrinkage, `BK-591` Frechet-Hoeffding + Clayton SGP copula, and `BK-592` anytime-valid GROW e-process, plus hard-quarantined `92/92` Batch 10 security targets (`zero_bytes_cloned_from_quarantined: true`).
- **`5a38bb8ca` (Wave 3 Multi-Platform Corpus):** Added `908` SportRxiv preprints (`100%` of `prefix:10.51224`), `252` IEEE TechRxiv preprints, `419` OpenReview API v2 papers, and authenticated Kaggle discovery (`nfl-big-data-bowl-2027` + `10` NFL competitions, `21` datasets), wired behind `include_v68_research_extensions`.

### Tests Performed & Verification Results
- **Pytest (6 suites across OpenAlex client, Wave 1-3 harvesters, secret hygiene, V67 kernels):** **`29 passed`**.
- **Existing Card Compiler Suite (`scripts/ops/compile_official_confidence_card.py`):** **`6 passed`**. (Note: `45` newly staged TDD-Red tests in `tests/test_stage5_v66_venn_abers_and_smoothece_card_compiler_red.py` remain intentionally untracked locally until WP-C Green implementation).
- **Guardrails & Security:** `wiring-integrity-guard.py`, `audit_structure_and_consistency.py`, `connected-workflow-dossier-guard.py` all **PASS**; `0` leaked credentials across `79,453` tracked files.

### Risks, Breaking Changes & Rollback Plan
- **Breaking Changes:** None. New MCP endpoints require explicit `include_v67_extensions` / `include_v68_research_extensions` flags; core production Stage-5 money-path behavior is unchanged pending follow-up PRs WP-A..WP-D.
- **Residual Risks Tracked in Review Matrix:** Non-PSD Cholesky exception risk in `BK-591` (REV-04) and large pretty-printed JSON footprint in git history (REV-11).
- **Rollback:** Safe single-range revert via `git revert --no-commit 5a38bb8ca^..ff13e50b6` (preserving `68a9bf964` secret scrubs!) or disable runtime flags `include_v67_extensions=False`, `include_v68_research_extensions=False`.

### Reviewer Checklist & Recommended Follow-Up Slicing
- [ ] Confirm `.env.local` and `~/.kaggle/access_token` remain untracked and zero secret tokens appear in diffs.
- [ ] Verify Batch 10 quarantine manifest (`92/92` blocked, zero network fetches on blocked domains/repos).
- [ ] Approve follow-up micro-PRs (<300 LOC each): **PR-A** (`REV-01` + `REV-02` + `REV-05` TS de-vig/SGP math), **PR-B** (`REV-03` Stage-5 Venn-Abers/SmoothECE Green compiler), **PR-C** (`REV-04` + `REV-06` + `REV-08` V67 Cholesky/NumPy speedups).
