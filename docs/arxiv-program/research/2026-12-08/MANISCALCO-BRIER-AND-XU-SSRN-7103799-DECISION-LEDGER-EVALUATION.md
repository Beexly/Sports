# Corpus Evaluation: Maniscalco (2025) Brier Study & Lingxiao Xu (2026) SSRN 7103799 Decision Ledger Quartet

Date: 2026-12-08 (UTC)
Classification: `INGEST-AND-LEARN` (`COMMERCIAL_USE_BLOCKED: true`, `LEARN_AND_REASON_ONLY: true`)

## 1. Sources & Retrieval Provenance

### Source A - Medium MMA Betting Odds Brier Study (Full Text Verified)
- URL: https://medium.com/@dmanis13/how-accurate-are-betting-odds-a-brier-score-study-bf2f5547d118
- Author / Date: Dominic Maniscalco (2025-02-17)
- Dataset analyzed in article: Kaggle `martj42/mma-fight-predictions-by-professional-fighters` (`predictions.csv`, deduplicated fights)
- Reported figure in article: mean Brier score `~0.201` computed via `(P_Winner - 1)^2` on raw winner American odds (`100 / (odds + 100)` or `-odds / (-odds + 100)`) compared against a `0.250` uniform `p = 0.5` coin-flip baseline.

### Source B - Xu (2026) SSRN 7103799 & Companion Quartet (Crossref / OpenAlex Authoritative Records + JATS Abstracts)
- Primary Requested URL: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7103799
- Primary DOI / OpenAlex: `10.2139/ssrn.7103799` | OpenAlex `W7171531632` | Author ORCID `0009-0004-0911-3690` (Lingxiao Xu, created `2026-07-28T13:24:59Z`)
- Title: *AI-driven Forecasting and Execution in Soccer Prediction Markets: A Production System with a Decision Ledger, Model-aware Cash-out, and Event-gated In-play Entry*
- Provenance Disclosure: Direct `papers.ssrn.com` HTML/PDF delivery is gated by SSRN/Cloudflare edge protection (never bypassed per workspace security policy). Full structured JATS abstracts, DOIs, authorship, dates, and external audit URL (`https://someopark.web.app`, client-rendered landing shell) were retrieved via Crossref (`https://api.crossref.org/works/10.2139%2Fssrn.7103799` and `filter=orcid:0009-0004-0911-3690`) and OpenAlex (`https://api.openalex.org/works/doi:10.2139/ssrn.7103799`), plus companion records:
  - `10.2139/ssrn.7012278` (2026-07-29): *A Local-Volatility Theory of Prediction Markets: Absorbed Martingales on the Simplex and an Identification Law for Transient Mispricing*
  - `10.2139/ssrn.7098039` (2026-07-28): *Someopark-football-agentic-simulator: A Multi-agent LLM System for Football Simulation with Low-rank Team Identity and Stabilised Emergent Possession*
  - `10.2139/ssrn.7109358` (2026-07-29): *Diffusion Factor Models for Agentic Football Simulation: Amplifying Small Simulation Ensembles into Calibrated Match Distributions*
  - `10.2139/ssrn.7015638` (2026-07-06): *A Transparent, Set-Identified Framework for Cross-Era NBA Player Ranking: Possession-Clock Deflation, Skill-Environment Attribution, and Multi-Layer Validation*

## 2. Mathematical Critique of Maniscalco (2025)

1. **Raw-Vig Winner-Conditioned Optimism Bias:**
   Let raw bookmaker implied probabilities satisfy sum over outcomes `v = sum_k p_tilde_k - 1 > 0` (`p_tilde_k > q_k` for every outcome `k` on standard positive overround). Computing `(p_tilde_winner - 1)^2` without projecting onto the probability simplex Delta^{K-1} systematically depresses reported Brier error. On a pure 50/50 `-110 / -110` coin flip (`p_tilde = [110/210, 110/210]`), `(p_tilde_winner - 1)^2 = (100/210)^2 = 0.226757`, manufacturing an illusion of `+9.3%` Brier Skill over `0.250000` purely from vig. Winner-only `(q_winner - 1)^2` coincides with exact binary Brier **if and only if** `q_0 + q_1 = 1`.
2. **Aleatoric Floor / Uniform Baseline Fallacy:**
   Scoring `0.201` against `0.250` treats sports outcomes as if reducible error went all the way to `0.0`. A well-calibrated bookmaker predicting fair probability `q_i` incurs an irreducible aleatoric Bayes floor `(1/N) sum_i q_i (1 - q_i)` (typically `0.185 - 0.225` in sports). True forecasting evaluation requires Market-Relative Brier Skill Score `BSS_vs_devig_mkt = 1 - BS_model / BS_devig_mkt` and market resolution capture relative to the irreducible floor.

## 3. Five Mathematical Kernels Synthesized from Xu (2026) SSRN Quartet

1. **Measure-Theoretic F_{t^-}-Adapted Append-Only Decision Ledger (`SSRN 7103799`):**
   Reapplying an expanding-window calibration map `C_T` fitted through terminal time `T` back onto historical decisions `t < T` violates adaptation (future-outcome peeking). Our frozen ledger fits simplex inverse-temperature `beta_{<e_t}` strictly on settled epochs `epoch < e_t`, locks each pre-kickoff decision into a canonical SHA-256 hash chain prior to outcome revelation, and audits `non_adapted_optimism_drift = BS_PIT - BS_retro`.
2. **Simplex De-Vigging, Longshot Friction Thresholds & Bounded Confidence-Blended Kelly (`SSRN 7103799`):**
   Power de-vig (`sum_k p_tilde_k^alpha = 1`) and multiplicative normalization map venue quotes to fair simplex `q_devig`. Posterior forecasts blend conservatively with sharp consensus `p_blend = (1 - w_c) q_devig + w_c p_pit` (`w_c <= w_max`) and must clear `tau_req = base_threshold + longshot_coeff * max(0, 0.50 - q_devig)^2 + market_friction` plus `<= 12%` divergence quarantine before fractional Kelly sizing.
3. **Event-Gated In-Play Entry Innovation Law (`SSRN 7103799`):**
   Live market prices retain a decaying pre-event residual `sqrt(R_t / R_0) * (p_pre - q_pre)`. Without a material game event (turnover, goal, injury, fourth-down swing), claiming an in-play edge merely re-observes pre-match disagreement (SSRN 7103799 reports removal cuts hit rate from `65.5%` to `52.1%` and profit `3.6x`). Entries require both an observed material event and net innovation edge `Delta_innov >= tau_innov`.
4. **Absorbed-Martingale Information-Clock Local Volatility (`SSRN 7012278`):**
   Because prediction contracts absorb at `{0, 1}` at finite settlement time, efficient dynamics follow boundary-degenerate Brownian threshold local volatility `Sigma_t(p) = phi(Phi^{-1}(p)) * sqrt(nu_t / R_t)`, vanishing smoothly as `p -> 0` or `p -> 1` and peaking symmetrically at `p = 0.5`.
5. **Model-Aware First-Crossing Cash-Out (`SSRN 7103799`):**
   When live exit bid overshoots conditional fair value beyond `max(min_margin, half_spread + z_buffer * Sigma_t(p_live))`, early first-crossing exit harvests transient overreaction (in Xu 2026: elevating `+15c` hold-to-settlement pre-match stream to `+1,597c` with cash-out across `100` settled World Cup fixtures).

## 4. GSE Implementation & Wiring Summary
- Core module: `intelligence/calibration/pit_decision_ledger_and_devig_brier.py`
- Wired gates: `scripts/ops/gse_sniper_card.py` (`pit_ledger_adapted` + `opposite_american_odds` power de-vig consistency quarantine) and `scripts/ops/verify_and_wire_all_layers_before_sim.py` (`verify_layer_4_equations_and_operators`)
- Unit & gate tests: `tests/unit/test_pit_decision_ledger_and_devig_brier.py`
