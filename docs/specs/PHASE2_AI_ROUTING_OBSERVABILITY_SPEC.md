---
doc_role: spec
owner: gse-platform
last_verified: 2026-12-01
---

> VERIFICATION STATUS (2026-12-01): external provider facts below were not individually verified; see SEWER-PASS-OVERNIGHT-REPORT section 3b.

# Phase 2: AI Routing, Structured Outputs, Neon Serverless, Tooling & Observability

## 1. Unified AI Gateway (`src/gse_engine/ai_gateway.py`)
- Consolidates Fireworks AI (`llama-3.3-70b-instruct`), DeepInfra (`Qwen/Qwen2.5-72B-Instruct`), Parallel.ai (`speed`), APIMart (`deepseek-v3`), ModelScope (`qwen2.5-72b`), OrcaRouter (`auto`), Meta Model Cookbook (`vendor/meta-model-cookbook/router_cookbook.json`), and verified live FreeLLM (`https://freellm.net/v1`, HTTP 200 on `/v1/models`).
- Exports LiteLLM-compatible `model_list` with clean `custom_llm_provider` tags (`deepinfra` conflict fixed in `scripts/ops/deepinfra_batch.py`) and 60s per-provider rate-limit circuit breaker.

## 2. Structured Outputs & Concurrency (`src/gse_engine/structured_scheduler.py`)
- **Grammar-constrained JSON:** `llguidance` / `XGrammar-2` compatible schema validator (`validate_constrained_json`) for deterministic agent/model responses.
- **Concurrency:** `jayluxferro/hivemind` pattern (`run_bounded_concurrent` asyncio semaphore scheduler) to prevent burst 429s across workers.

## 3. Neon Serverless & Codebase Intelligence
- **Neon Driver:** `apps/web/lib/db/neon-serverless.ts` uses `@neondatabase/serverless` HTTP/WebSocket pooling (`neon(DATABASE_URL)`) following `neon-for-agent-platforms` for edge/serverless routes.
- **Codebase Tooling:**
  - `codebase-memory-mcp`: installed locally at `C:/Users/Garrett/AppData/Local/Microsoft/WinGet/Links/codebase-memory-mcp` (`v1.0.0`) and configured in `~/.hermes/config.yaml`.
  - `abhigyanpatwari/GitNexus`: active TypeScript repo (15,960 stars, pushed 2026-11-30) — strong candidate for client-side/MCP graph indexing alongside `codebase-memory-mcp`.
  - `NVIDIA/skillspector`: returned GitHub HTTP 404 (not publicly reachable / requires private or alternate URL).
  - `vendor/muse-code-sdk` (`@muse-code/sdk`): UNVERIFIED. No `vendor/` directory exists in the repo as of 2026-12-01; version and behavior in earlier drafts were not observed.

## 4. OCR & Observability
- **Image-Only PDF Extraction (`scripts/ops/extract_book_reads_ocr.py`):** All 5 PDFs in `book-reads-2026-11-28/links-2026-11-28/` confirmed `0` embedded text chars (`pypdf` first 5 pages). Recommend `docling` + `datalab-to/chandra` (or `PaddleOCR`) for full-book markdown/LaTeX math extraction; `pypdfium2` + `rapidocr_onnxruntime` verified locally via `uv`.
- **Observability (`SigNoz` + `Langfuse`):** Pair `Langfuse` (LLM prompt/cost/eval spans) with self-hosted/cloud `SigNoz` OTLP collector (`OTEL_EXPORTER_OTLP_ENDPOINT`) for infrastructure latency, Postgres/Neon pool metrics, and worker queue depth.
