# NBA 2026 Frontier arXiv & Conference Literature Extraction (w0-s01)

- **Date:** 2026-12-02
- **Branch:** `feat/nba-sovereign-v1-build`
- **Owner:** Builder H-0A (Skill Librarian step `w0-s01`)
- **JSON Artifact:** `intelligence/nba/corpus_slices/arxiv_2026_equations.json`
- **Primary Drive MD Folder:** `1B9hguNExvL-o67UVZ_4OhNbc2zkAoP8D` (69 Markdown extractions)
- **Primary Drive PDF Folder:** `1Szchg_jQB9qBrMK1uzV9YcLt1lJOuTJB` (68 PDFs)
- **License & Provenance Posture:** `commercial_use_blocked: true`, `learn_and_reason_only: true`, `provenance_class: PUBLISHED_LITERATURE_PRIOR`

---

## 1. Corpus Discovery & Stub-Rule Audit

All Google Drive inspections were performed strictly read-only (`gdrive readonly`). In addition to the 69 Markdown summaries in `1B9hguNExvL-o67UVZ_4OhNbc2zkAoP8D` and 68 PDFs in `1Szchg_jQB9qBrMK1uzV9YcLt1lJOuTJB`, seven foundational NBA/betting papers from NESSIS (2017, 2023, 2025), Wharton Sports Analytics Journal (2025), SFU (Chu & Swartz), and companion folders (`1M3TDfcuCLcg4oOORlRbAWtTurJy2N4Yu`, `1SJio76TQ1XPclchHfaZnLi_23iCjJ-XC`, `1y9-JrcednP9tq0SC7HOwej_WoHsw0wG7`, `1gSSVVAsw6ZdpcO_yzml0Gd-KWzDEAyzX`, `1FNORS6ogGqMMnYtMZBFdZ4qz73pEncnP`) were downloaded and mined.

### Stub Rule Enforcement (`< 5 KB` MD -> Full PDF via `fitz` / PyMuPDF)
1. **HoopMind (Gong, Guo & Ding 2026, arXiv:2608.29563)**
   - MD `1Y1lNJY1edFcn3646kH_Sa-tB7A7IBGv2` was `1,940 B` (`< 5 KB`).
   - Located matching PDF `1cMGEGoQlz51xW6nJlxJ_X3yoVTnSm3cI` (`806,804 B`) in `1Szchg_jQB9qBrMK1uzV9YcLt1lJOuTJB`.
   - Extracted 5 pages (`26,357 chars`) via `/home/antigravity/.venvs/gse-intel/bin/python3` (`fitz`). Recovered exact Eq. (1) pruned expectimax value, turnover rates (`lambda_dr=0.06`, `lambda_ps=0.035`), Table I pruning trade-offs, and Table II ShotNet benchmarks (`AUC=0.646`, `ECE=0.016`).
2. **Towards Comprehensive Basketball Understanding (Hu et al. 2026, arXiv:2608.23435)**
   - MD `1fLosDZdzqwVzIlHo7g5dc-Y3WqrZ84aj` was `1,512 B` (`< 5 KB`).
   - Located matching PDF `1uUzb7MNZG9RrXcuw94KSegLuiuJMYCeA` (`2,407,360 B`) in `1Szchg_jQB9qBrMK1uzV9YcLt1lJOuTJB`.
   - Extracted 26 pages (`114,971 chars`) via `fitz`. Recovered exact Table B.2 class-rebalanced 6-zone cross-entropy weighting (`w_c = clip(N/(6*n_c), 0.2, 5.0)`), `70.71%` top-1 / `97.39%` top-3 shot-zone classification, and `RF-DETR` detection `0.3882 mAP@50:95`.
3. **Davila (NESSIS 2025) - Evaluating NBA Player Consistency through GARCH**
   - MD `17Tl7CikSWCzX8f_04II9jSNGhzolYHl6` (`4,601 B` in `1gSSVVAsw6ZdpcO_yzml0Gd-KWzDEAyzX`) is a complete 1-page NESSIS poster/extended-abstract extraction (no sibling PDF in `2025` folder); all volatility constants and player rankings were extracted directly.

---

## 2. Summary of Extracted Papers & 45 Equations (`NBA-ARXIV-EQ-001` .. `NBA-ARXIV-EQ-045`)

| Eq IDs | Paper & Year | Drive ID | Target Layer(s) | Core Contribution |
| :--- | :--- | :--- | :--- | :--- |
| `EQ-001..003` | Duma et al. (2026) RIM | `1qZP1kKJRD-da3lhFXjOdv6KpyJ5PLnRN` | `L07` | Win-probability foul leverage `l_eg`, signed disparity `s_ig`, additive ref-team residual `x_ij`, FE robustness `rho` |
| `EQ-004..005` | Chu & Swartz (2019/2020) | `1qLkQyTOwnb9F3x4_lCK1qi-cXyAU4WeB` | `L16` | Gamma fouling-time failure model (`alpha_in >= 1.0`), monotone foul-level mean constraint, foul-out survival quantiles |
| `EQ-006..007` | Petridis & Pelechrinis (2026) L-RAPM | `1vMdMFC7bOyPul0JCqMbQyYP4ZCEdqCgH` | `L14` | Asymmetric player RAPM (`lambda_off=4000`, `lambda_def=6000`), player-sum-prior lineup ridge (`delta ~ 5%` unseen RMSE gain) |
| `EQ-008` | Gurijala (2025) DMI | `1gYTBBMjGLYJtiCAs3zwvLeN-y_j-HdUj` | `L22` | 5-factor hustle composite per 100 def possessions (`0.30*DFL + 0.20*LBR + 0.20*CS + 0.15*TDE + 0.15*(STL+BLK)`) |
| `EQ-009..010` | Wang (2025) Injury Risk | `1QnnDAeLhvMROPqbJqaTQ0iuk18jgWU1b` | `L09` | 500-tree RF (`mtry=16`, `tau=0.02`, 69% sens / 62% spec), expected salary injury cost (`r=0.955`) |
| `EQ-011..012` | Kiriazis, Genest & Leblanc (NESSIS 2023) | `1vDu3mcsbFJn-G3F2sArzeSuBQkEa1B0o` | `L12` | Two-stage rebounding factorization: 6-way multinomial allocation + lineup-opposed logistic `beta_D - beta_O` |
| `EQ-013` | Davila (NESSIS 2025) GARCH | `17Tl7CikSWCzX8f_04II9jSNGhzolYHl6` | `L20` | GARCH(1,1) conditional Game Score variance `omega` ranking across `>=10 mpg` / `>=65 GP` NBA players |
| `EQ-014..016` | Post, Stefanski & Osborne (NESSIS 2017) | `1WMQAvQlHW2xABbcOTTCGpQaIvrAoZn28` | `L08`, `L02`, `L26` | Additive B2B fatigue MOV (`H_idle/V_played = +3.8` vs `H_played/V_idle = +0.6`), OT-debiased O/U filter (`54.3%`, `p=0.01`) |
| `EQ-017..018` | Zhou et al. (2026, arXiv:2609.27245) | `13D26Y8j3vSZlY71DOEz0q64IMu_qwodV` | `L25`, `L14` | 6 decision-readiness gates constrained EU objective + coupled player-state `(A, R, S, H)` vector |
| `EQ-019..022` | Dmochowski (2026) Profit-Bias | `1Sf8xwFVY2xkpu1ayrPtDXdpLUcmAHcth` | `L26` | `E[pi]=(1+phi)Q-phi`, shading/lean/covariance anatomy, Simpson's paradox on favorite bias, Goldilocks Zone tails |
| `EQ-023..026` | Mishra (2026, arXiv:2608.14696) | `1vM7IOehWzqrG9yUFZzqbiNNI2y6ACpoI` | `L25`, `L23` | Exact martingale `V(s)`, era half-life `h=0.75` (`Brier 0.1637->0.1489`), de-drifted WPA, dual-surface separation |
| `EQ-027..029` | Peng et al. (2026, arXiv:2610.35473) | `1UJFm-fkQobD0nB7f3HKGidpdKzKJ_CdE` | `L10` | Lognormal AFT latent peak-age model + asymmetric quadratic trajectory + joint longitudinal likelihood |
| `EQ-030..032` | Brahme et al. (2026) Concave GP | `18kgtMBD4uXVcdv2CByqQBWIqXk0b7f_J` | `L10` | Exact HSGP concave aging process (`+0.25 to +0.46 ELPPD` over GP), multi-task latent embedding, bounded `tanh` peak + AR(1) |
| `EQ-033..034` | Jacobs (2026, arXiv:2605.24056) | `1BiGV4CTZghkO-esr7qu7fxu1ytctn3I-` | `L03` | Separated ORAPM/DRAPM weighted ridge, coverage-scaled `lambda_CS = (G_logged/G_season)*5000`, analytical 95% CI |
| `EQ-035..036` | Watts et al. (2026) Dummy RAPM | `1BUxT--TqMxr1LZTst95YNZstRWZ61o1s` | `L14` | Side-specific excluded-player count dummies (`tau_min=10 mpg`, `rho=2.2`, `RMSE 12.897->12.856`, `p=0.0068`) |
| `EQ-037..039` | Duma et al. (2026) Shot Frontier | `1eoZWr_fXF8CAANHbEpn_cN0ObLxug_KU` | `L17`, `L15` | Absorbing MRP `V_T(pi)` (`39.1%` rim-miss ORB), timeout ridge penalty `||B*s(pi)||_2`, hybrid frontier (`43.1%` rim) |
| `EQ-040..041` | Gong, Guo & Ding (2026) HoopMind | `1cMGEGoQlz51xW6nJlxJ_X3yoVTnSm3cI` | `L21`, `L17` | Pruned depth-2 expectimax (`lambda_dr=0.06`, `lambda_ps=0.035`), ShotNet 4-embedding MLP (`AUC=0.646`, `ECE=0.016`) |
| `EQ-042..043` | Calvo et al. (2026) Dynamic LBN | `1d72ZSAhaaNjOk4ED5ovFYRglxTnOFLHY` | `L20` | Log-linear AR minutes (`WAIC 21194.13` vs `21274.69`), ZIP attempts, ordered Cold/Hot HMM shot logits |
| `EQ-044` | Hu et al. (2026) BasketballBench | `1uUzb7MNZG9RrXcuw94KSegLuiuJMYCeA` | `L17` | Bounded inverse-frequency 6-zone shot loss weights (`70.71%` top-1, `97.39%` top-3, `0.6935` macro-F1) |
| `EQ-045` | Tian et al. (2026) Shot Grad-CAM | `18YgN0qN9JTDL1KnvyMdIadROVsUaDric` | `L25` | Spatiotemporal perturbation audit (`-25.6 pp` targeted vs `-18.4 pp` random blur; crowd shortcut risk) |

---

## 3. High-Leverage Engine & Layer Takeaways for NBA Sovereign v1

1. **Pre-Sim Causal & Availability Stack (`L02`, `L03`, `L07`, `L08`, `L09`, `L10`, `L12`, `L14`):**
   - **L02 (Totals/OT Debiasing):** Never fit team scoring/defending baselines on raw box-score totals without an overtime indicator (`I(OT)` set to `0` at forecast time). NESSIS 2017 (`EQ-015`) proves un-debiased forecasts inflate expected totals and drop O/U hit rate from `54.3%` (`p=0.01`) to `45.4%`.
   - **L03 & L14 (RAPM / L-RAPM / Dummy RAPM):** Use separated `+1/-1` offensive/defensive ridge with stronger defensive shrinkage (`lambda_def = 6000` vs `lambda_off = 4000`, `EQ-006`), retain low-minute stint composition via side-specific count dummies (`tau_min=10 mpg`, `rho=2.2`, `EQ-035..036`), and shrink sparse 5-man lineups toward the sum of player RAPMs rather than zero (`EQ-007`).
   - **L07 (Referee Crew Leverage):** Score crews via win-probability-weighted RIM (`EQ-001`) and additive team-referee excess residuals (`EQ-002`) conditioned on team/opponent/season/playoff fixed effects (`EQ-003`) rather than raw foul counts.
   - **L08 (Rest & B2B Asymmetry):** Visiting teams play back-to-backs more than twice as often as home teams (`30%` vs `14%`), and fatigue shifts MOV additively (`+3.8` home-rested vs tired visitor; `+0.6` tired home vs rested visitor; true rested HCA `~2.3-2.6 pts`, `EQ-014`).
   - **L09 (Workload-Spike Injury Risk):** Prior-game minute jumps, 5-game rolling minutes, days since last injury, and rest days dominate age/height (`EQ-009`), linking directly to load-management sit probabilities for high-salaried stars (`EQ-010`).
   - **L10 (Concave Aging & Peak Ages):** Replace symmetric quadratic aging with HSGP concave multi-task processes (`EQ-030..032`, `+0.25 to +0.46 ELPPD`) or lognormal AFT + asymmetric quadratic models (`EQ-027..029`).
   - **L12 (Lineup-Independent Rebounding):** Separate individual rebound allocation (`gamma`-level 6-way multinomial, `EQ-011`) from team defensive rebounding probability (`beta`-level logistic `beta_D - beta_O`, `EQ-012`), correcting box-score funneling inflation on guards.

2. **Minutes, Usage, Foul Trouble & Shot Selection (`L15`, `L16`, `L17`, `L20`, `L21`, `L22`):**
   - **L16 (Foul-Out Survival):** Model inter-foul durations as non-memoryless `Gamma(alpha_in, beta_in)` with `alpha_in >= 1.0` and decreasing mean time across foul levels `1..6` (`EQ-004..005`), replacing `Q+1` heuristic benching.
   - **L20 (Minutes Autoregression & Prop Volatility):** Propagate dynamic minutes via log-linear Poisson AR (`EQ-042`, `-80.56 WAIC`), pair with GARCH(1,1) conditional variance (`EQ-013`) to distinguish low-variance role players from high-variance stars, and enforce ordered Cold/Hot Markov logits (`EQ-043`).
   - **L17 & L21 (Shot Portfolio & Possession Planning):** Value shot distributions via absorbing MRP transient value (`EQ-037`, capturing `39.1%` rim-miss ORB continuation), penalize post-timeout defensive reversion (`EQ-038`) and game variance (`EQ-039`), and use calibrated embedded shot probabilities (`ShotNet ECE=0.016`, `EQ-041`) inside pruned depth-2 expectimax (`EQ-040`).

3. **Calibration, Attribution & Market Microstructure (`L23`, `L25`, `L26`):**
   - **L23 & L25 (Dual-Surface Separation):** Never post-hoc recalibrate an exact martingale WP model (`EQ-023`) used for leverage (`LI`) and de-drifted WPA attribution (`EQ-025`); instead maintain a separate directly calibrated probability surface for betting (`EQ-026`) and handle era drift inside the transition estimator (`h=0.75 seasons`, `EQ-024`). Enforce Zhou et al.'s 6 decision-readiness gates (`EQ-017`).
   - **L26 (Profit-Bias & Goldilocks Zone):** Decompose market efficiency via `Q(s) = 0.5 + 2*theta*lambda + 2*Cov(B_h, 1{M<s})` (`EQ-019..020`), guard against Simpson's paradox when pooling favorite/underdog handle splits, and require true tail probability `F_m(s) < phi/(1+phi)` or `> 1/(1+phi)` (`EQ-022`) before clearing vig.

---

## 4. Verification Receipt

- **Owned files written:**
  1. `intelligence/nba/corpus_slices/arxiv_2026_equations.json`
  2. `docs/engine/research/2026-12-02/nba-arxiv-2026-extraction.md`
- **ASCII & JSON checks:** Verified pure 7-bit ASCII (`all(b < 128)`) across both files and `len(equations) == 45 >= 35`.
- **Temporary workspace:** Downloaded MDs/PDFs staged under `/tmp/w0_s01/` via `gdrive readonly` only; no repository files outside the two exclusive owned files were created or modified.
