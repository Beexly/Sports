# Wave AD Synthesis & Benchmarks: alphaXiv MCP v1 Connector & Private Library Kernels (2026-11-24)

- **Stateless MCP Connector**: `https://api.alphaxiv.org/mcp/v1` (`MCP-Protocol-Version: 2025-11-25`, `25` registered tools, `allow_writes=False` fail-closed guard, credentials read exclusively from local `.env.local` / env / home MCP configs and never committed).
- **Live Private Library Papers Verified**: `6` (`for_you_feed=30`, `hot_feed=31`, `discover_status=ok`).
- **Additive LanceDB Mind Index**: `20361` docs (`native_lancedb=True`)
- **Equation Matrix Sync**: `10083` equations (`EQ-WAD-001`..`EQ-WAD-006`, `matrix_sha256=eead541e24d8b2e2...`)

## 1. Benchmark 1: Szekely Combine Matriculation Hurdle (2016-2022 Train, 2023-2025 Test)
- **Sample**: `n_train=2456`, `n_test=969` (`matriculation_rate=0.81321`, `matriculated_n=788`)
- **Stage 1 (NFL Matriculation)**: `ROC-AUC=0.86863`, `Accuracy=0.81321`, `Brier=0.11079`
- **Stage 2 (Matriculated Snap Volume)**: `RMSE=1725.8`, `R^2=-2.35978`

## 2. Benchmark 2: NFL Ghosts RFCDE Conditional YAC Density on Real NGS Receiving (2023-2024 Train, 2025-2026 OOS)
- **Sample**: `n_train=2656`, `n_oos=2021` WR/TE weeks (`targets >= 4`)
- **RFCDE vs Gaussian OLS**: `RFCDE CRPS=1.57948` vs `OLS CRPS=1.62617` (**`+2.87%` CRPS improvement**); `MAE=2.2350` vs `2.2385`; `80% coverage=0.8857` vs `0.8817`.

## 3. Benchmark 3: SuperMimic Differentiable Survival SHAC & Hanin IZOF
- **SuperMimic Analytic vs Central Finite-Diff Max Grad Error**: `2.36e-10`
- **2D Ghost Spatial Delta-EPV Demo**: `-0.2575`
- **Hanin IZOF Profiles**: In-Zone `0.065` vs Over-Aroused `-0.0355` vs Under-Aroused `-0.04316`.

## 4. Live Private Papers Harvested (folder: Private Papers)
1. `dcf4a4f9-f7bd-4c68-8e13-d1a7e267b4e6` | `2026-11-20` | Master Data Compendium: 2026 NFL Analytics, Research, Coaching & GCP Architecture
2. `d4920977-ab47-4cd3-a81d-b46de3e51bad` | `2026-11-20` | SuperMimic: Scaling Humanoid Whole-Body Control With One Differentiable World Model
3. `25840493-2758-4dd6-a762-31aa30bb8941` | `2026-11-20` | Opponent-Adjusted Evaluation of NFL Pass Protection and Pass Rush
4. `543faa03-a5ed-4463-b625-e503c79ccd43` | `2026-11-20` | NFL Ghosts: A Framework for Evaluating Defender Positioning With Conditional Density Estimation
5. `020297e0-42f5-408f-91ad-3a06f4e56929` | `2026-11-20` | NFL Step-and-Turn: A Generative Framework for Evaluating Player Movement in American Football
6. `f0377783-5179-4a4b-818b-9413e295e199` | `2026-11-20` | NFL Career Success as Predicted by NFL Scouting Combine
