# Systems, Memory, Cloud & Execution Efficiency Deep Research Dossier (2026-12-06)

**Scope:** Multi-source engineering & systems deep research covering `arXiv`, `OpenAlex`, `DeepSeek`, `DeepMind`, `alphaXiv`, `Hugging Face Daily Papers`, `Kaggle`, `GitHub`, and `OpenResearch`, mapped against verified Galaxy Sports Edge (GSE) telemetry and prioritized around a 30-day revenue-first operating discipline.

---

## Executive Summary (Plain English)

GSE does not suffer from a shortage of equations, research papers, or agent frameworks -- GSE currently tracks **81,335 files** in git (with a ~15:1 R&D-to-product file ratio) and **26 git worktrees**, while live `git status` and `git push` operations take **4-5 minutes** per push. Meanwhile, across 21 GitHub Actions workflows, **9 scheduled workflows are paused** while **5 cron workflows remain active** (~125+ Ubuntu jobs/day), 3 of 4 Windows Scheduled Tasks point at a stale Nov 21 worktree (`b2b7b4c04`), and AWS Bedrock (`034220092205`) is on verification hold while the Cloudflare Workers Paid (`$5/mo`) governance runbook is authored (`docs/ops/cloudflare-workers-paid-plan-governance.md`) but Workflows/R2 consolidation has not yet replaced the active GitHub/Windows scheduled loops.

Across all 9 research ecosystems, the sharpest 2025-2026 consensus is unified:
1. **Separate static/episodic facts (`Engram` / `LongMemOS`) from expensive LLM reasoning (`LLMDP-U`)**: Stop putting live LLM calls inside per-tick/per-cron loops when deterministic SQL/DuckDB/statistical rules can run in milliseconds for `$0`.
2. **Adopt deterministic verification gates & test-time scaling (`MEDSWE-BENCH`, `AlphaEvolve`, `VeriMig`)**: Passing unit tests does not catch silent semantic/data bugs (which is why our Sprint 1 Reality Gates R1-R8 and Conjunction Gate matter).
3. **Shrink repo friction before adding cloud complexity**: Enable Git `untrackedCache` / `fsmonitor` / `Scalar`, prune stale worktrees from `26 -> 3`, and move large static `data/` parquet/JSON stores out of git onto Cloudflare R2 + DuckDB.
4. **Keep recurring Door 1 Pro tools (`$39/mo`) visible everywhere (`Plate A` + `/packages`), while keeping Door 2 single-slate packs Stage-5 gated.**

---

## 1. Verified GSE Baseline Telemetry (2026-12-06)

| Subsystem | Verified Measurement | Current Bottleneck / Risk |
| :--- | :--- | :--- |
| Git Monorepo Size | `81,335` tracked files (`data`: `38,777` [47.7%], `docs`: `13,188` [16.2%], `foundry`: `12,630` [15.5%], `packages`: `6,168`, `apps`: `3,920`, `intelligence`: `1,638`, `scripts`: `1,258`, `artifacts`: `656`, `tests`: `510`, `handoff`: `421`, `.agents`: `308`, `brain`: `213`) | Slow `lstat()` scans on every `git status`/`push` (`4-5 min` pushes); large non-code `data/` inflates packfiles. |
| Git Performance Flags | `core.untrackedCache = true` already set in shared repo config (`C:/Users/Garrett/Sports/.git/config`); `core.fsmonitor` and `feature.manyFiles` unset | `untrackedCache` helps directory scans, but un-monitored `81k`-file walks across Windows NTFS still slow operations without `fsmonitor` / `Scalar`. |
| Git Worktrees | `26` worktrees active | Stale Nov/early-Dec worktrees pin file locks and scatter scripts (`overnight-goal-2026-11-21` at `b2b7b4c04`). |
| Repo Visibility & CI | `Beexly/Sports` is currently public (`private: false`); `21` workflows (`5` active cron workflows, `9` paused, remaining non-cron CI/deploy/manual) | **5 active cron workflows** (`ev-live-snapshot-publisher.yml` ~75/day, `nba-pinnacle-487-paper-loop.yml` ~43/day, `nba-daily-slate-refresh.yml` 4/day, `nfl-nba-hands-off-automation.yml` 4-5/day, `self-site-security-audit.yml` 1/week) run `125+` Ubuntu jobs/day (`3,800+`/mo). Hardcoded `'12'` week fallback in `.github/workflows/gse-connected-5stage-gameday-orchestrator.yml` was fixed to dynamic week computation in commit `554316919`; flipping private still requires pausing/migrating the 5 active crons first or risking blowing the `3,000`-min/mo private Actions cap. |
| Windows Scheduled Tasks | `4` tasks total: `GSE feed runner` (`C:\Users\Garrett\nfl-farm\gse\run_feeds.py`, `RC=0`, legacy JSONs `2026-10-23`), plus `GSE-Foundry-ShardA-4to7-Worker`, `GSE-Master-Connector-Control-Plane`, `GSE-SiteWide-Autonomous-Fabric` | 3 hourly tasks still execute inside stale `overnight-goal-2026-11-21` (`b2b7b4c04`); `C:\Users\Garrett\Sports` itself is on `feat/hermes-research-wiring-2026-11-11` (`5d846d8a0`), NOT `main`. |
| Multi-Cloud & Credits | Cloudflare Workers Paid (`$5/mo` runbook documented at `docs/ops/cloudflare-workers-paid-plan-governance.md` for `gse-immortal-orchestrator` DO SQLite + `gse-stealth-skeleton-provider` Queues, plus Workflows/R2/Hyperdrive -> Neon); Neon Postgres 17 (sleep `02:30-06:30 CT`); NVIDIA Inception (`40-RPM` NIM); RunPod serverless (`workersMin: 0`); Scaleway (`EUR 100` GenAI credit); Google for Startups Cloud (`Case #00318218`); AWS Bedrock `034220092205` (verification hold, `0.0 TPM` Opus in `us-east-1`) | AWS Bedrock hold leaves zero Opus TPM; Cloudflare Workers Paid runbook covers worker limits/DOs/Queues (`5000ms`/`2000ms` CPU ceilings), while scheduled feed/cron jobs remain split across GitHub Actions (`5` active workflows) and Windows tasks instead of consolidated onto Workflows + R2. |
| Storefront Conversion | Door 1 memberships (`$39/mo` Pro / `$79/mo` Elite / `$149` ROS) are already unlocked in `route.ts:764` (`requireStage5Play: false`) and `two-door-checkout.tsx:364`; `apps/web/app/page.tsx:80` renders `<RedlineWorld ... initialStage={2} />` (`Plate C`) directly on load, which shows `$39/mo` Pro Founding (`Plate C` + updated `Plate A` in `554316919`) | Follow-up needed post-PR #1382 on entitlement mapping (`$39/mo` Pro plan `plan_38ybjdK4BU88I` currently maps to `ELITE` via `global-multisport-pro` -- Beta Defect #3); `Plate C` `Purchase` drawer and `DFS` panel also needed `checkoutEnabled` and Pro routing fixes. |

---

## 2. Multi-Source Synthesis (9 Research Ecosystems)

### 2.1 arXiv (Live Preprints, Dec 2026)
- **`2612.04831v1` -- LongMemOS: Zero-LLM-Write Deterministic Long-Term Memory for Enterprise AI Agents:** Eliminates LLM calls during memory ingestion/write paths using deterministic schema extraction and indexing. **GSE fit:** Directly validates keeping JEV/LLM calls OUT of routine feed ingestion, injury caching, and market board polling.
- **`2612.05082v1` -- LLMDP-U: Compiling LLM Reasoning into Persistent Time-Series Anomaly Detectors:** Compiles natural-language/LLM domain priors into persistent statistical detectors rather than running an LLM at every time step. **GSE fit:** Compile coaching/weather/matchup rules into deterministic Python/NumPy detectors (`empirical_football_reality_gate.py`) and reserve `jevkit` for pre-slate synthesis.
- **`2612.01540v1` -- MEDSWE-BENCH:** Demonstrates how silent semantic and state bugs routinely pass synthetic unit-test CI without crashing. **GSE fit:** Confirms why pure code tests were not enough and why domain-reality invariants (R1-R8: roof/weather plausibility, snap floors, extreme `|model - market|` quarantine) are mandatory.
- **`2612.04978v1` -- Agent Memory Scaling Laws (Verified Kernel Generation) & `2612.01681v1` -- Self-Context (Graph-Based Context Self-Management):** Shows unstructured prompt accumulation hits diminishing returns; structured graph/episodic indexing beats brute-force context stuffing.
- **`2612.03803v1` -- STEM (Spatio-Temporal Episodic Memory) & `2612.02741v1` -- CogArch:** Human-inspired episodic/temporal separation improves long-horizon state tracking when environments shift week-to-week (e.g., Week 13 QB swaps & active injury waves).
- **`2612.05071v1` -- Are They Really Multi-Agent? (LangGraph Architectures Audit) & `2612.02273v1` -- Training-Free Delegation Cost Efficiency:** Many claimed "multi-agent" loops add container/handoff overhead without accuracy gain over a single deterministic pipeline + targeted verifier. **GSE fit:** Reject spawning multi-agent frameworks like `OpenDots` for simple cron jobs.
- **`2612.04670v1` -- VeriMig (Verification-Gated Migration) & `2612.01577v1` -- Engression:** Verification-gated transformations prevent silent schema regressions; engression offers distributional tail estimation alongside quantile/copula methods.
- **Inference & Cache Systems (`2612.06276v1` Not Every Token Deserves Softmax; `2612.05921v1` XPool; `2612.05370v1` Layer-first Prefix KV Cache Loading; `2612.05145v1` xInfer):** Prefix KV sharing and elastic batching dramatically reduce offline simulation/inference cost once self-hosted GPU clusters (`RunPod` / `Scaleway` / `NVIDIA NIM`) run high-volume jobs.

### 2.2 OpenAlex (Peer-Reviewed Citation Anchors)
- **AI Agents vs. Agentic AI (2025, 982 citations, `doi:10.1016/j.inffus.2025.103599`):** Distinguishes bounded tool-calling agents (deterministic loops) from multi-goal agentic orchestrators, warning against over-allocating agentic autonomy where transactional determinism is safer.
- **Zep: A Temporal Knowledge Graph Architecture for Agent Memory (2025, 712 citations, `doi:10.48550/arxiv.2501.13956`):** Bi-temporal fact validity (`valid_at` / `invalid_at`) prevents stale week-11 injuries or retired roster states from corrupting Week 13 picks.
- **From RAG to Memory: Non-Parametric Continual Learning for LLMs (2025, 597 citations, `doi:10.48550/arxiv.2502.14802`) & ReasoningBank (2026, 582 citations, `doi:10.48550/arxiv.2509.25140`):** Storing verified post-mortem lessons (what caused an error + rule fix, as in our Week 13 forensic postmortem) yields compounding gains without fine-tuning weights.
- **Locally Coherent, Globally Incoherent (2026, 4 citations, `doi:10.48550/arxiv.2605.30335`):** Individual sub-modules can each look calibrated locally while composing into extreme joint incoherence -- exact reason GSE needs end-to-end team conservation + R8 extreme-edge quarantine.
- **Uncertainty-Aware ML for NBA Forecasting in Digital Betting Markets (2026, 3 citations, `doi:10.3390/info17010056`):** Reinforces conformal/uncertainty-gated staking (`PASS` discipline) over raw point-estimate thresholds.

### 2.3 DeepSeek Engineering Architecture
- **`Engram` (O(1) Static Conditional Memory vs Neural Reasoning):** Proves a U-shaped sparsity allocation law -- static lookup facts (team rosters, stadium roofs/coords, historical splits) belong in O(1) deterministic tables/DuckDB, freeing model FLOPs/tokens strictly for dynamic reasoning.
- **`mHC` (Manifold-Constrained Hyper-Connections):** Uses doubly-stochastic Sinkhorn-Knopp projection to keep multi-stream residual updates stable without norm explosion -- directly validating GSE's Sinkhorn weight reallocation (`sinkhorn_reallocate_weights`), provided real vacated player roles (not empty `[]`) are passed!
- **Systems Stack (`FlashMLA`, `DeepEP`, `DeepGEMM`, `3FS`, `TileLang`, `DualPipe`, `EPLB`):** Relevant ONLY later if GSE self-hosts large open-weights MoE/reasoning inference across multi-GPU nodes; overkill today compared to vectorized NumPy/DuckDB + free/low-cost API tiers.

### 2.4 DeepMind Research
- **`Titans` & `MIRAS`:** Pairs short-term attention with long-term memory gated by a **"surprise" metric** -- only genuinely unexpected deltas (e.g., surprise QB benching, sudden wind jump >= 15 mph, >20% `|model - market|` divergence) trigger expensive re-simulation or memory promotion.
- **`AlphaEvolve`:** Small/fast generators (`Flash`-class) + frontier evaluators paired with **deterministic automated scoring suites** discover stronger algorithms than unverified giant prompts.
- **Test-Time Scaling:** A cheaper fast model + deterministic verifier/simulator consistently beats blind frontier calls on cost-adjusted accuracy.

### 2.5 alphaXiv Memory Architecture Tradeoffs
- **`Mem0` (vector+graph) vs `Letta/MemGPT` (OS RAM/disk/archival paging) vs `A-MEM` (Zettelkasten dynamic linking) vs `MemoryTax`:**
  - `MemoryTax` shows heavy upfront LLM summarization during logging adds latency and token tax with minimal win over lightweight indexing + on-demand targeted search across raw JSONL logs.
  - **Procedural memory** (reusable verified scripts like `live_sharp_pickem_scanner.py` and `sync_sharp_dfs_projections.py`) outperforms passive markdown notes.

### 2.6 Hugging Face Daily Papers (Live 2026-12-06)
- **`arXiv:2612.04936` -- Copanion:** Trustworthy autonomous research workflows require auditable provenance trails.
- **`arXiv:2612.04874` -- TMin (Post-Training Terminal Agents & Reward Hacking, 10 upvotes):** Agents optimize whatever metric rewards them; synthetic accuracy or bypassed gates create silent reward hacking unless adversarial verification is externalized.
- **`arXiv:2612.06318` -- LiteCa (12 upvotes):** Memory-efficient feature caching avoids recomputing unchanged upstream features every run.

### 2.7 Kaggle Grandmaster Tabular & Sports Forecasting Stack
- **Data Engine:** `DuckDB` out-of-core SQL joins over Parquet -> zero-copy Apache Arrow -> `Polars` LazyFrames + EWMA rolling team/player efficiency features.
- **Validation:** Strict **purged group time-series cross-validation grouped by NFL matchweek** (NEVER random K-Fold, which leaks future week form backward).
- **Modeling & Calibration:** `LightGBM` + `CatBoost` (ordered target encoding) -> stacking in **logit space** (`log(p/(1-p))`) -> **Platt scaling** for small OOF samples (like GSE's NFL book sample) vs **Isotonic regression** only when OOF `N` is large -> **Nelder-Mead / SLSQP** constrained ensemble blending optimizing OOF log-loss.

### 2.8 GitHub Active Memory & Durable Execution Ecosystem
- **Top Active Agent Memory Repos (star counts observed 2026-12-06):** `bytedance/deer-flow` (`86,184`), `mem0ai/mem0` (`70,130`), `hindsightai/hindsight` (`65,239`), `zhayujie/CowAgent` (`48,258`), `volcengine/OpenViking` (`43,269`), `topoteretes/cognee` (`33,869`). Verdict: useful for inspiration, NOT needed as heavyweight dependencies before revenue; our plain-file `SHARED_BRAIN` + DuckDB + deterministic Python modules cover 95% of need at `$0`.
- **Durable Workflow Engines (Crontabs vs Workflows):**
  - **Cloudflare Workflows (`$5/mo` Workers Paid plan -- ALREADY OWNED):** Scale-to-zero durable step retries, native timers/sleep, zero external DB cluster required, Direct Hyperdrive connection to Neon. **Best fit for lightweight ingestion/alerting/storefront webhooks.**
  - **Windmill / Hatchet / Trigger.dev:** Strong code-first engines (`Windmill` auto-UI over Python/TS, `Hatchet` Postgres DAGs, `Trigger.dev` long TS jobs), but adding new control-plane infrastructure now creates operational distraction before hitting initial subscriber revenue.

### 2.9 OpenResearch, OpenDots & Git Monorepo Scaling
- **Autonomous ML Research (`AI Scientist` / `AI Scientist-v2` / OpenResearch):** Tree-search hypothesis generation + automated review scales idea volume, but independent audits show two recurring failure modes: (a) brittle runtime failures, and (b) "reinventing" known ideas or hallucinating statistical significance without grounding. Strict grounded evaluators + human/revenue gates solve this.
- **Why NOT `CopilotKit/OpenDots` on Cron Jobs:** `OpenDots` is a CopilotKit UI/agentic workspace (`:5173/:4310/:7070`). Running scheduled market polls inside an interactive UI/LLM bot wastes memory and adds fragility. Use **Cloudflare Workflows + pure Python scripts** for deterministic scheduled feeds, and reserve Windows/cloud VMs strictly for vectorized Monte Carlo (`10,000+` worlds), gradient-boosted calibration training, and real-time DFS optimization.
- **Git Monorepo & Windows OS Scaling (`81,335` files):**
  - **`core.untrackedCache = true` + `index.threads = true`:** Safe zero-risk local index cache (`git update-index --test-untracked-cache` verified).
  - **`core.fsmonitor = true` (Windows built-in IOCP daemon) & `Scalar` (`blob:none` partial clone + cone sparse-checkout):** Eliminates full `81k`-file tree walks on status/switch.
  - **Asset Externalization:** Moving historical `data/` (`38,777` files) and large blobs out of git into **Cloudflare R2** (queried directly via `DuckDB` `httpfs`/Parquet) drops git push times from `4-5 min` down to seconds.

---

## 3. Master Decision Matrix (`ADOPT NOW` / `ADOPT AFTER REVENUE` / `REJECT (BLOAT)`)

| Item | Source | Category | Verdict | Cost | Expected Impact | Owner / Target |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Keep Door 1 (`$39/mo` Pro) checkout CTA live on Homepage (`Plate C` default `initialStage={2}` + `Plate A`) even on `PASS` days, and pass `checkoutEnabled` into `Plate C` purchase/DFS panels | Storefront Audit | Revenue | **ADOPTED (SPRINT 2)** | `$0` | Stops blocking ready buyers on disciplined `PASS` slates while keeping Door 2 single-slate checkout paused | `apps/web/components/redline/redline-world.tsx` (`554316919` + PR #1382 follow-ups) |
| Sharp 2-sided Pinnacle/Underdog DFS projection + live ESPN inactive sync | Quant Audit + LongMemOS | Edge & DFS | **ADOPT NOW** | `$0` | Eliminates stale `pool` heuristic projections & manual DST double-count | `scripts/ops/sync_sharp_dfs_projections.py` (Sprint 2) |
| Guardrail-clean Draft-Only daily public X receipt generator | ReasoningBank + Brand Safety | Funnel | **ADOPT NOW** | `$0` | Daily transparent proof posts with zero leaked picks or banned jargon | `scripts/ops/build_daily_public_receipt_post.py` (Sprint 2) |
| Stage 4 real `MONEYLINE` market-anchor + real Sinkhorn scratched roles | DeepSeek `mHC` + Audit | Engine Accuracy | **ADOPT NOW** | `$0` | Fixes dummy `0.5`/`[]` bugs while keeping Stage 3 pure coach-first | `scripts/ops/run_week13_gameday_all_hands_5stage.py` (Sprint 2) |
| Dynamic 2026 NFL week fallback in orchestrator workflow | CI Audit | Reliability | **ADOPTED (`554316919`)** | `$0` | Replaced hardcoded `'12'` fallbacks with dynamic UTC week calculation | `.github/workflows/gse-connected-5stage-gameday-orchestrator.yml` |
| Verify Git `core.untrackedCache` (already `true` in `.git/config`) + test `index.threads` / `core.fsmonitor` locally | Git Monorepo Scaling | OS Speed | **ADOPT NOW** | `$0` | Reduces `git status` tree scans on 81k files (`core.untrackedCache=true` already set; `core.fsmonitor` remains unset) | Local git config |
| Surprise-gated trigger (`Titans`/`MIRAS`) + `Zero-LLM-Write` feed ingestion (`LongMemOS`/`Engram`) | DeepMind + arXiv + DeepSeek | Architecture | **ADOPT NOW** | `$0` | Only call JEV/frontier LLM on confirmed starter/weather/line surprises | Python ops runners (ongoing) |
| Move lightweight scheduled line/inactive polls to **Cloudflare Workflows** + R2 cache | Cloudflare Paid + Cron Audit | Cloud Ops | **ADOPT AFTER REVENUE** | Included in `$5/mo` | Always-on scheduled market polling independent of laptop sleep | `workers/` after first recurring subscribers |
| Externalize `data/` (`38,777` files) to Cloudflare R2 + DuckDB Parquet, prune worktrees `26 -> 3`, enable `Scalar` | Git Scaling + Kaggle | Repo Speed | **ADOPT AFTER REVENUE** | `~$0-$2/mo` R2 | Cuts `git push` from `4-5 min` to `<10s`; removes stale worktree drift | Repo hygiene weekend after Week 13 |
| Bi-temporal SQLite/DuckDB fact table (`Zep`) + purged matchweek `LightGBM`/`CatBoost` logit calibration | OpenAlex + Kaggle | Calibration | **ADOPT AFTER REVENUE** | `$0` | Prevents stale injury leakage; sharpens small-sample Platt/Isotonic heads | Post-Week-14 calibration cycle |
| AWS Bedrock unblock (`034220092205`) / Scaleway `EUR 100` / RunPod GPU burst | Cloud Inventory | Compute | **ADOPT AFTER REVENUE** | Credits | Unlocks zero-cash frontier & batch GPU compute once workload justifies it | Founder billing ticket when needed |
| `CopilotKit/OpenDots` bot container on scheduled crons | Cron Proposal | Automation | **REJECT (BLOAT)** | High RAM/CPU | Adds UI/LLM container fragility for simple deterministic HTTP polling | Do not deploy for crons |
| Installing `mem0`, `deer-flow`, `cognee`, `Letta`, `Windmill`, or `Hatchet` clusters pre-revenue | GitHub Ecosystem | Dependencies | **REJECT (BLOAT)** | Ops Complexity | Distracts from sales & adds daemon maintenance on 81k-file repo | Re-evaluate only at scale |
| Self-hosted `DeepEP`/`3FS`/`DualPipe` multi-GPU inference stack | DeepSeek Infra | GPU Cluster | **REJECT (BLOAT)** | High GPU Cost | Zero ROI for tabular/PBP NFL volume (`DuckDB + NumPy` runs `<1s`) | Not needed |
| Flipping `Beexly/Sports` private blindly BEFORE moving paid artifacts & checking Actions minutes | Security Review | Risk Gate | **DEFER TO CHECKLIST** | Quota Risk | Premature switch risks blowing 3,000-min/mo CI cap or breaking deploys | Run checklist in Section 4 first |

---

## 4. Safe Operator Checklists (Documented Only -- Verify Before Running)

### 4.1 Checklist Before Flipping `Beexly/Sports` Private
Do NOT flip visibility blindly. Complete in order:
1. **Redact or remove paid/unhashed member pick artifacts from public git:** Move `data/published/active_member_360_bundle.json` and `week13_*` proprietary pick outputs (`data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json`, `data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json`, `data/engine/week13_sunday_snf_mnf_5stage_jev_*.json`) out of tracked git paths into Neon DB or private Cloudflare R2 buckets. Also salt/redact `canonicalPayload` inside Merkle commitment artifacts (`data/engine/sniper_merkle_commitment_latest.json`, `data/engine/week13_sunday_merkle_commitment_2026_12_06.json`, `data/engine/week13_tnf_merkle_commitment.json`) so pre-kickoff leaves commit salted hashes (`SHA-256(salt || canonicalPayload)`) without exposing plaintext selections in public git (`PUBLIC_PICKS_ENABLED` & `sealed` artifacts verified).
2. **Pause or migrate the 5 active GitHub Actions cron workflows BEFORE flipping private:** Currently **5 active cron workflows** (`ev-live-snapshot-publisher.yml` ~75/day, `nba-pinnacle-487-paper-loop.yml` ~43/day, `nba-daily-slate-refresh.yml` 4/day, `nfl-nba-hands-off-automation.yml` 4-5/day, and `self-site-security-audit.yml` 1/week) fire **`125+` Ubuntu jobs/day** (`3,800+`/month). Private-repo free quota is only **3,000 Linux minutes/mo** (vs unlimited on public repos), so switching visibility before pausing or migrating those 5 workflows onto Cloudflare Workflows / Cloud Run Jobs will immediately exhaust Actions minutes. Keep heavy test matrices on PR/`workflow_dispatch` only.
3. Confirm Vercel Git integration still builds `Beexly/Sports` as a private repo under team billing and commit author `Beexly <274342140+Beexly@users.noreply.github.com>`.
4. Switch command (only after 1-3 clear):
   ```powershell
   gh repo edit Beexly/Sports --visibility private --accept-visibility-change-consequences
   ```

### 4.2 Checklist Before Repointing the 3 Stale Windows Scheduled Tasks
Currently `GSE-Foundry-ShardA-4to7-Worker`, `GSE-Master-Connector-Control-Plane`, and `GSE-SiteWide-Autonomous-Fabric` point to `C:\Users\Garrett\Sports-worktrees\overnight-goal-2026-11-21` (`b2b7b4c04`), while `C:\Users\Garrett\Sports` is on `feat/hermes-research-wiring-2026-11-11` (`5d846d8a0`, NOT `main`).
1. First verify/checkout a clean `main` worktree (e.g., `git -C C:\Users\Garrett\Sports checkout main; git -C C:\Users\Garrett\Sports pull --ff-only origin main` once all changes on `feat/hermes-research-wiring-2026-11-11` are confirmed pushed).
2. Verify target entrypoint scripts exist on `main` (`Test-Path ...`).
3. Update or disable the 3 tasks via `schtasks /Change` or PowerShell `Set-ScheduledTask` once `main` is verified.

### 4.3 Safe Worktree Pruning Plan (`26 -> 3`)
Inspect unlocked, merged worktrees first (`git worktree list --porcelain`), confirm `git status` inside each candidate shows zero unpushed/untracked work, and prune ONLY unlocked obsolete directories (`git worktree remove <path>`). Never force-remove locked worktrees or delete `node_modules` junctions relied on by sibling builds.

---

## 5. Crisp 30-Day Revenue-First Cadence

1. **Days 1-7 (This Week -- Ship & Convert):** Merge & deploy `PR #1382` (Reality Gates R1-R8 + Door 1 Hero CTA + Stage 4 anchor fix), run `sync_sharp_dfs_projections.py` + `live_sharp_pickem_scanner.py` ahead of SNF/MNF/TNF/Sun locks, and post daily guardrail-clean drafts from `build_daily_public_receipt_post.py` routing traffic to `/packages` and `$0` Free War Room.
2. **Days 8-15 (Edge & Retention):** Wire weekly settled outcomes into Week 14 Platt/Isotonic calibration (`purged group time-series CV` by week, `test_empirical_football_reality_gate.py` expanded), and migrate read-only feed polling into a single Cloudflare Workflow cron on the existing `$5/mo` Workers Paid plan.
3. **Days 16-30 (Speed & Hygiene):** Archive historical `data/` blobs to Cloudflare R2 + DuckDB, prune worktrees from `26 -> 3`, complete privacy checklist in Section 4.1, and prepare clean `main` scheduled automation.
