# Frontier Google Deep Research & Systems Audit Digest (2026-12-02)

**Source Interaction & Disclosure:**
- **Interaction ID:** `ChAxMTVkM2ZiNmNkZTM3OWM0EAgaAjljKgRtYWlu`
- **Agent:** `deep-research-preview-04-2026` (executed asynchronously via GCP project `galaxysportsedge`, `status: completed`, `22,554` chars raw output)
- **SDK Compliance Notice:** Google Deep Research and Gemini Enterprise inference operate exclusively through the unified **`google-genai >= 2.3.0`** SDK Interactions API (`google-genai 2.25.0` verified), strictly banning legacy `google-cloud-aiplatform` / `google-generativeai` packages and deprecated `gemini-2.5`, `gemini-2.0`, and `gemini-1.5` models.
- **Note on Clean-Room Separation:** Physical biomechanics / PDE surrogate / tracking / federal research-grant sections returned by Deep Research are isolated cleanly into `Beexly/gsi-research/docs/research/2026-12-02/GOOGLE-DEEP-RESEARCH-GSI-TRACKB-2026-12-02.md` with zero Track A overlap.

---

## 1. Critical GSE Architectural Assessment of Deep Research Findings

We evaluated each Deep Research recommendation against our verified `2026-12-02` codebase, hardware (`Windows` workstation + `Cloudflare Workers` + `Vercel` + `Neon Postgres`), and standing engineering doctrines:

| Recommendation | Track | Verdict Under GSE Doctrine | Rationale & Concrete Action |
| :--- | :---: | :--- | :--- |
| **Next.js RSC Payload Redaction Gate (`Pillar 9`)** | Track A | **ADOPT NOW** | Never pass unredacted picks/odds to client bundles; block `'use client'` files from importing server `@sports/db` or secrets via `hybrid_code_review_gate.mjs` and server-side redaction. |
| **`pyvinecopulib` + `MAPIE` + `DoWhy` (`Pillars 2 & 5`)** | Track A / GSI | **PROTOTYPE / WIRE** | Strong alignment with `sgp_correlated_kelly_audit.py` and `AdaptiveCPTC`; evaluate OOS Brier/CRPS uplift against `shadow4_logit_equal` (`0.216947`) before weighting. |
| **`Satori` Edge SVG + `Typst` / `AutoClip` (`Pillars 8 & 11`)** | Track A | **PHASED EVALUATE** | Keep our battle-tested `generate_gse_redline_briefing_pdf.py` pooled Playwright pipeline (`14/14` exact 1-page Letter + `1632x2112` + `1200x675` X PNGs in ~12s) while testing `Satori` for on-demand dynamic Edge OG previews and using our 4-beat `autoclip` storyboard manifest in `social_manifest.json`. |
| **`WatermelonDB` + `SQLCipher` Reminder (`Pillar 9`)** | Track A Mobile | **ADOPT SECURITY RULE** | Any future offline SQLite cache in `apps/mobile` (`Expo SDK 57`) MUST store server-redacted public previews only or encrypt via `SQLCipher`; never cache raw member-gated data unencrypted. |
| **`Badger` WiscKey LSM + `MiniMind` RoPE/MoE + `SpacetimeDB` `dst/` + `Duckling` + `sport.db` + `pg_duckdb` + `OpenMausBot` + `nod` + `plannotator`** | Fleet | **BUILT & WIRED TODAY** | Extracted clean-room lightweight primitives across all 5 repos in Wave 2 (`lsm_wal_bloom.py`, `moe_spectral_router.py`, `dst_entity_normalizer.py`, `kinematics_dst_benchmark.py`, `plannotator_nod_bridge.py`, `redline-echarts-specs.ts`). |
| **`npx knip` Hard-Deletion of Orphans (`Pillar 1`)** | Track A | **MODIFY (USE WIRED CENSUS)** | Per Wire-First Doctrine, do not blindly delete quantitative modules; wire pure-TS math into `index.ts` (reduced `B_HIGH_SIGNAL_ORPHAN` `465 -> 382` today) and use `knip` strictly for dead dependency/stub pruning. |
| **`TabPFN` Apple Silicon MPS / `llama.cpp` Mac notes** | Infra | **ADAPT TO HOST** | Host workstation runs Windows (`x64`) without macOS MPS or local Ollama; execute local simulations via vectorized NumPy/DuckDB (`10,000` worlds) and free/cheap cloud routing. |

---

## 2. Pillar Highlights & Primary Citations Captured

- **Quantitative & Conformal Stack (`Pillars 2 & 5`):** `automl/TabPFN` (`[RESEARCH-ONLY]` license check required before any commercial weighting), `vinecopulib/pyvinecopulib` (MIT, multivariate/vine copulas for discrete NFL markets), `scikit-learn-contrib/MAPIE` (BSD-3 conformal intervals), `Nixtla/statsforecast` (Apache-2.0), `py-why/dowhy` (MIT causal GCM), `nflverse/nflreadpy` (MIT / CC-BY 4.0), `sportdb/sport.db` (CC0-1.0), `facebook/duckling` (BSD-3), `open-meteo.com` (Permissive Open).
- **Security & Paywall Integrity (`Pillar 9`):** RSC JSON payload leakage defense (fetch & redact server-side before JSX serialization), `Cache-Control: private, no-store` on authenticated routes, Stripe idempotency keys (`stripeEventId`), `casbin` fail-closed PERM gates, and mobile local storage discipline (`SQLCipher` / public-only offline cache).
- **Zero-Waste Infra & Startups (`Pillar 6`):** Cloudflare for Startups, Google Cloud for Startups, AWS Activate (compute research only -- strict zero-Bedrock guardrail on active routers), Neon auto-suspend free replicas, and `dgraph-io/badger` WiscKey key/value separation concepts.
- **Consumer Visualization & Video (`Pillar 8 & 11`):** `vercel/satori` (MPL), `typst/typst` (Apache-2.0), `apache/echarts` (Apache-2.0 -- wired into `redline-echarts-specs.ts`), `zhouxiaoka/autoclip` (MIT), `google-labs-code/stitch-skills` (Apache-2.0).

*(Unverified upstream claims from Google Deep Research such as future 2027 agency calendar windows are explicitly tagged `[UNVERIFIED]` and excluded from operational commitments.)*
