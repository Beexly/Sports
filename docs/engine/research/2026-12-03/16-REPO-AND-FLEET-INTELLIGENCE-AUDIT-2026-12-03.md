# 16-Repo Intelligence, HF Agent Stack Synthesis & 5-Repo Fleet Optimization Audit (2026-12-03)

**Scope:** Read-only GitHub API audit of all 16 user-submitted repositories, cross-referenced with `REPO-DISSECTION-2026-12-03-HF-AGENT-STACK.md` (25 repos across Clusters A-D) and a structural audit of the 5-repo local GSE/GSI fleet (`Beexly/Sports`, `gse-ml-service`, `gsi-research`, `galaxy-math-core`, `agent-bus`).

---

## 1. Master Verdict Matrix (All 16 User-Submitted GitHub Repos)

| Repo | Stars | Lang | License | Last Push | GSE Verdict | GSI Verdict | Concrete Value & Integration Decision |
|---|---|---|---|---|---|---|---|
| `colbymchenry/codegraph` | 79,496 | TS / Rust | MIT | 2026-12-03 | **WIRE-NOW** | LEARN-ONLY | Local Rust semantic code knowledge graph natively targeting Claude Code, Antigravity, Gemini, and Hermes Agent; cuts token burn and search latency on the 81k-file monorepo. |
| `microsoft/markitdown` | 199,661 | Python | MIT | 2026-12-03 | **WIRE-NOW** | **WIRE-NOW** | Lightweight MIT utility converting PDF, DOCX, PPTX, XLSX, HTML to clean Markdown; directly replaces ad-hoc extractors for ingestion pipelines into `brain/feeds/`. |
| `louislam/uptime-kuma` | 95,164 | JS | MIT | 2026-12-03 | **WIRE-NOW** | none | Self-hosted zero-subscription monitor for `galaxysportsedge.com/api/health`, Whop endpoints, cron jobs, and local Studio `:8787` without burning cloud monitoring credits. |
| `off-grid-ai/OGAM` | 3,745 | TS / RN | MIT (+paid Pro) | 2026-12-03 | **WIRE-NOW** (user phone install) | none | Zero-build mobile install for offline GGUF/Whisper/vision and LAN remote server mode; Pro submodule adds Kokoro voice and tap-to-approve MCP UX. |
| `felladrin/awesome-ai-web-search` | 1,534 | HTML | CC0-1.0 | 2026-12-03 | **LEARN-ONLY** (wire picks) | LEARN-ONLY | Directory pointing to the zero-key `MiniSearch` (SearXNG + local rerank) and Jina Reader stack ahead of paid search APIs (Exa/Tavily/Parallel). |
| `synchopate/llama-modchip` | 1,457 | Python / C++ | Apache-2.0 | 2026-12-03 | **WIRE-LATER** (bake-off first) | LEARN-ONLY | Demand-paged PLE/MaxQ CPU inference (14.34 GiB Monza-RS Inkling-2-Mini) + HARP-Cache + `./modchip claude`; benchmark on local PC vs stock `llama.cpp` first. |
| `adventists-ai/sophon-realtime` | 698 | Python | Apache-2.0 | 2026-12-03 | **WIRE-LATER** | LEARN-ONLY | Open full-duplex voice agent delegating tasks to a backend brain; trial hosted API first before dedicating 80 GB-class GPU serving. |
| `parca-dev/parca-agent` | 751 | Go / eBPF | Apache-2.0 | 2026-12-03 | **WIRE-LATER** (on wake trigger) | none | Linux eBPF 19 Hz continuous CPU/GPU profiler with OTLP export; install only on Linux fleet hosts when diagnosing a real CPU/thread incident. |
| `langgenius/dify` | 162,374 | Python | NOASSERTION | 2026-12-03 | **LEARN-ONLY** | none | Production workflow/RAG workspace reference; GSE already uses n8n + custom TypeScript/Python pipelines (`agent-bus` + MCP), so avoid duplicating orchestration runtimes. |
| `langflow-ai/langflow` | 157,086 | Python | MIT | 2026-12-03 | **LEARN-ONLY** | none | Visual multi-agent builder; study visual DAG state/UX patterns only -- no need to adopt LangChain runtime. |
| `Lightning-AI/pytorch-lightning` | 31,489 | Python | Apache-2.0 | 2026-12-03 | **LEARN-ONLY** | none | Pointer to `LitGPT` / `LitServe` if GSE later LoRA-tunes an open model on graded pick history; Statistical/GBDT + conformal stack stays lighter today. |
| `vinta/awesome-python` | 338,773 | Python | NOASSERTION | 2026-11-28 | **LEARN-ONLY** | LEARN-ONLY | Reference index for vetted Python libraries; keep as lookup index only. |
| `trimstray/the-book-of-secret-knowledge` | 263,353 | Docs | MIT | 2024-11-19 | **LEARN-ONLY** | none | Linux/networking/security CLI cheatsheet archive; reference handbook only. |
| `spaceandtimefdn/blitzar` | 4,859 | C++/CUDA | Apache-2.0 | 2026-07-16 | **PARK** | **WIRE-LATER** | Strongest ZK candidate for GSI: GPU/C++/Rust MSM + IPA commitments (`blitzar-rs`) for provable SQL / verifiable engine outputs (`163` releases, living sponsor). |
| `eval-exec/neomacs` | 1,849 | Rust | GPL-3.0 | 2026-02-03..12-03 | **PARK** | none | WIP GPU-rendered GNU Emacs rewrite; solves no GSE workflow bottleneck and GPL-3.0 blocks customer-facing embedding. |
| `kroma-network/tachyon` | 7,641 | C++ | MIT | 2024-11-29 | **KILL** | LEARN-ONLY | Sponsor Kroma shut down its L2 (June 2025), repo frozen since Nov 2024. Read-only cautionary tale against single-sponsor backends. |

---

## 2. Cross-Synthesis with HF Agent Stack Dissection (`REPO-DISSECTION-2026-12-03-HF-AGENT-STACK.md`)

- **Critical Identity Warning:** GitHub's `zerogpu` org is **NOT** Hugging Face ZeroGPU (`@spaces.GPU`); it is a commercial inference vendor (`zerogpu.ai`) that rebranded to `HeroGPU` (`herogpu.com`) on 2026-12-03. Keep `zerogpu/litellm` and `zerogpu/huggingface.js` **KILLED** (unadapted mirrors), evaluate `zerogpu/cli` + `router` + `n8n-nodes-zerogpu` only via one measured cost trial vs existing OpenRouter/Gemini free routes, and never confuse them with HF ZeroGPU (`huggingface/aokit`, `evalstate/mcp-hfspace`).
- **Complete Ranked `WIRE-NOW` Upgrade Path (Post-Launch, Non-Blocking Tonight):**
  1. `colbymchenry/codegraph` on `Beexly/Sports` + `agent-bus` (local Rust semantic graph cutting context/token spend across Antigravity and Hermes).
  2. `microsoft/markitdown` in ingestion workers for zero-cost PDF/office research conversion to trainer-ready Markdown.
  3. `louislam/uptime-kuma` monitoring `https://www.galaxysportsedge.com/api/health`, `/ev`, `/packages`, Whop webhook, and cron freshness.
  4. `evalstate/mcp-hfspace` + `felladrin/MiniSearch` + `hexgrad/kokoro` + `mw00/project-maya` + `off-grid-ai/OGAM` for the sovereign HF/local Hermes-class agent + $0 Airwave voice lane.
  5. **Honest Missing Tile Identified:** Upstream PyPI `BerriAI/litellm` (NOT the empty `zerogpu/litellm` fork) as the unified local proxy/budget gateway across OpenRouter, Gemini, Grok, and local GGUF nodes.

---

## 3. Five-Repo Local Fleet Structural Audit & Optimization Plan

1. **`Beexly/Sports` (`Sports_WT`, `feat/antigravity-overnight-deep-extraction-2026-12-02`):**
   - *Verified fix:* `workers/data-refresh/src/worker.proof-export.test.ts:60-61` had two `TS2532` (`Object is possibly 'undefined'`) errors blocking `PR #1319`'s `Test, type-check, lint, Prisma` CI job -- fixed via optional chaining `captured[0]?.metadata?.status` / `sha256`.
   - *Next structural wins:* Wire `codegraph` local index over `apps/web`, `packages/`, `intelligence/`, and `scripts/ops/`; wire `markitdown` into research PDF ingestion pipelines; add `uptime-kuma` synthetic checks on prod health and cron lag.
2. **`gse-ml-service` (`74` tracked files, Python/FastAPI/Docker):**
   - Houses `/health`, `/predict/etkf`, `/predict/tda` and `verification/`. Keep probability contract strictly isolated (`tda` returns zero probability) and benchmark `LitServe` / PyTorch Lightning checkpointing only if future neural models replace closed-form GBDT + Sinkhorn pipelines.
3. **`gsi-research` (`68` tracked files, `gsi_research/`, `firmware/`, `docs/`):**
   - Primary home for `spaceandtimefdn/blitzar` (`blitzar-rs`) provable-query prototypes paired with `parca-dev/parca-agent` OTLP profiling on Linux benchmark runs and `microsoft/markitdown` paper conversion.
4. **`galaxy-math-core` (`31` tracked files, Rust `Cargo.toml` + Python bindings):**
   - Shares Rust toolchain (`Cargo.toml`); prime candidate for zero-copy mathematical verification bindings (`blitzar-rs` IPA/MSM) and high-throughput Sinkhorn kernels without touching AGPL/GPL-3.0 dependencies (`neomacs` stays out).
5. **`agent-bus` (shared fleet coordination hub):**
   - Clean cross-repo protocol (`outbox/from-*`, `scripts/fleet_consistency_doctor.py`). Pair with `uptime-kuma` webhook alerts and `codegraph` cross-repo indexing for lower token cost per handoff.
