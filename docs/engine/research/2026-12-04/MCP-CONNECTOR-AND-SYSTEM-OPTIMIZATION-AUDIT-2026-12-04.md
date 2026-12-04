# MCP Connector & Full-System Optimization Audit (2026-12-04)

## Executive Summary

- **Session Connector Registry:** **56 active MCP servers** declared in the current runtime `<mcp_servers>` list, backed by **68 MCP schema directories** (**2,843** `.json` tool schemas total), **74 installed plugins**, and **10 direct `mcpServers` entries** in user settings (`GitKraken`, `alphaxiv`, `aws-mcp`, `cloudflare`, `firecrawl`, `firecrawl-agent`, `neon`, `omniroute`, `playwright`, `sqlite-gse-agentdb`).
- **Windows Host Block Root Cause:** Every `call_mcp_tool` call currently fails on Windows because the sacred hook configuration at `<GEMINI_CONFIG_DIR>/plugins/soc/hooks.json` registers a `PreToolUse` command starting with POSIX shell syntax (`_in=$(cat); ...`), which Windows `cmd.exe` rejects (`exit status 255: '_in' is not recognized`). Per policy, that hook file is left untouched, and every un-invocable MCP connector is classified honestly as **`UNTESTED - QUEUED FOR EVALUATION`**.
- **Direct CLI, Cloud & CI Verification (Freshly Checked 2026-12-04):**
  - **Vercel (`pick-pilot-s-projects/sports-web`):** `Ready` in Production after `PR #1347` (`e6472ea8`) and `PR #1349` (`a72bc425`), `/api/health` returning HTTP `200`, headless Chrome audit `20/20` checks (`10` routes Desktop + Mobile, `0` failures), `19/19` scheduled cron routes synchronized (`DRIFT: none`). Legacy `gse-ml-service` Vercel alias returns `404 DEPLOYMENT_NOT_FOUND` (compute runs on GCP Cloud Run Jobs).
  - **Neon PostgreSQL (`summer-brook-99380762` / `gse-postgres`):** Cleared `4` stale closed-PR preview branches (`br-odd-credit-apit7s3g`, `br-fragrant-cell-aptidnwl`, `br-dark-cake-ap15n8qb`, `br-shy-salad-ap5mlvy8`); **`3`** active branches remain (`main`, `bridge-test`, `preview/pr-1314`). `08:30-12:30 UTC` sleep window respected.
  - **GCP (`galaxysportsedge`, `us-central1`):** `4/4` Cloud Scheduler jobs `ENABLED` (`gse-ev-scanner-30m`, `gse-live-context-sync-4h`, `gse-pregame-sniper-3x`, `gse-postgame-grader-3x`); `4/4` Cloud Run Jobs healthy (`12/12` latest executions `EXECUTION_SUCCEEDED`).
  - **GitHub Actions:** Fixed recurring `NBA Daily Slate Refresh` ESPN date-rollover failure in `PR #1349` (`a72bc425`) and verified live manual dispatch run `47357424858` completed `conclusion=success`. Non-blocking `epistemic-gate` fails on PR runners because untracked `data/nflverse/pbp/w11_w12_live/` lives locally rather than in git.
  - **Local CLI Auth State:** `gh`, `vercel`, `neonctl`, `gcloud`, `kaggle` authenticated; `aws` session expired (`aws login` required); `stripe` CLI requires interactive `stripe login`.
  - **Clean-Room Engines Shipped (`PR #1341` + P1/P2):** 20-table DuckDB warehouse, symmetric 6-factor composite prop scorer, devigged quarter-Kelly calculator, D-vine copula / empirical prop quantile estimator (`quantiles.py`), 7-rule DFS DSL validator (`dfs_rules.py`), and explainable draft recommender + reciprocal trade evaluator (`draft_recommender.py`).

---

## 1. Windows `call_mcp_tool` Remediation Guide (1-Step Founder Action)

Because `<GEMINI_CONFIG_DIR>/plugins/soc/hooks.json` invokes `_in=$(cat); ...` inside `PreToolUse` and `PostToolUse` without invoking a POSIX shell, Windows `cmd.exe` blocks all `call_mcp_tool` executions before any MCP server runs. Two clean fixes exist once you decide to unblock Windows MCP calls:

1. **Recommended (POSIX/WSL Host Execution):** Launch agent sessions from WSL or configure the hook runner shell to `bash` so `cat`, `printf`, `grep`, and `python3` resolve cleanly without altering hook logic.
2. **Native Windows Wrapper (Non-Bypass):** Replace the raw POSIX one-liner inside the plugin `hooks.json` command field with a cross-platform Python launcher calling the same `hooks/gate.py --antigravity` evaluator while preserving exact fail-closed denial behavior.

---

## 2. Full 56-Server Session MCP Connector Matrix (+12 Disk-Only Directories & 4 Extra Direct Settings Entries = 72 Listed Entries)

All connectors currently unreachable through `call_mcp_tool` on Windows are recorded as `UNTESTED - QUEUED FOR EVALUATION` (zero fabricated live calls).

### Tier 1 - High-Leverage Core Engineering, Telemetry, Search & Inter-Agent Coordination (14)

| Connector | Schemas | GSE Value | GSI Value | Current Status | Next Wiring Move Once Unblocked |
|---|---:|---|---|---|---|
| `github` | 49 | PR/CI/release orchestration on `Beexly/Sports` | Repo automation for `Beexly/gse-gsi` | `UNTESTED - QUEUED FOR EVALUATION` (handled via `gh` CLI) | Automate post-merge checks & issue triage |
| `neon` | 143 | Direct SQL/branch inspections on `gse-postgres` | Separate clinical schema audits | `UNTESTED - QUEUED FOR EVALUATION` (handled via `neonctl`) | Read-only slate/ledger parity SQL outside `08:30-12:30 UTC` |
| `vercel-plugin_vercel` | 296 | Live deployment logs, env diffs, ISR checks | Clinical preview deployment inspection | `UNTESTED - QUEUED FOR EVALUATION` (handled via `vercel` CLI) | Stream runtime error traces on `/api/cron/*` |
| `sentry_sentry` | 78 | Next.js + Python error aggregation (keep `0.1` trace rate) | Clinical runtime crash monitoring | `UNTESTED - QUEUED FOR EVALUATION` | Triage unresolved prod issues weekly |
| `posthog` | 1 | Customer funnel, `/packages` checkout drop-off analytics | Onboarding friction telemetry | `UNTESTED - QUEUED FOR EVALUATION` | Track simplified Codex -> `/ev` funnel conversion |
| `stripe_stripe` | 12 | Checkout webhook & subscription reconciliation | Future SaaS billing parity | `UNTESTED - QUEUED FOR EVALUATION` (`stripe login` pending) | Reconcile Whop + Stripe backup checkout events |
| `duckdb` | 4 | Direct queries over P0/P1 Parquet & DuckDB warehouse | Biomedical cohort Parquet queries | `UNTESTED - QUEUED FOR EVALUATION` (verified via Python `duckdb`) | Wire interactive SQL query checks for `dim_*`/`fact_*` |
| `arxiv` | 19 | Conformal, OT, & sports calibration paper ingestion | TBI/EEG/neuro-biomarker literature intake | `UNTESTED - QUEUED FOR EVALUATION` | Replace manual HTTP Atom polling once hook fixed |
| `google-deep-research` | 7 | Long-horizon multi-source strategy & competitor syntheses | NIH/DOE/DOD grant evidence synthesis | `UNTESTED - QUEUED FOR EVALUATION` | Run weekly deep-review checks ahead of Dec 16 DOE SBIR |
| `firecrawl` | 34 | Structured public sports data & docs extraction | Grant agency portal / clinical standards scraping | `UNTESTED - QUEUED FOR EVALUATION` | Scrape public injury/news tables cleanly |
| `parallel_parallel-search` | 3 | Fast multi-query web discovery for beat news & lines | Literature & FDA predicate device discovery | `UNTESTED - QUEUED FOR EVALUATION` | Wire as backup public news search |
| `playwright` | 25 | Browser verification & UI regression checks | Accessible UI & report verification | `UNTESTED - QUEUED FOR EVALUATION` (verified via Python Chrome) | Keep local headless Chrome script in parity |
| `hermes-agy-bridge` | 7 | Async cross-agent memory sync & task handoff | Shared clinical/engineering state sync | `UNTESTED - QUEUED FOR EVALUATION` (file outbox synced) | Replay backlog summaries onto live bridge queue |
| `agent-bus` | 7 | Multi-repo claim/release task board | Coordinated grant/code task board | `UNTESTED - QUEUED FOR EVALUATION` (file outbox synced) | Resume `bus_poll` / `bus_post` task tracking |

### Tier 2 - Cloud Data Infrastructure, AI Evals & Knowledge Graph (20)

| Connector | Schemas | GSE + GSI Role | Current Status | Next Wiring Move Once Unblocked |
|---|---:|---|---|---|
| `arize-skills_ax` | 99 | Prompt/evaluator tracing & drift monitoring across LLM picks & clinical explanations | `UNTESTED - QUEUED FOR EVALUATION` | Benchmark explanation readability scores |
| `aws-billing` | 50 | Cost explorer, budgets, free-tier audit (`aws login` expired) | `UNTESTED - QUEUED FOR EVALUATION` | Re-auth AWS CLI and verify zero unexpected spend |
| `aws-docs` | 5 | Up-to-date AWS architecture & compliance guidance | `UNTESTED - QUEUED FOR EVALUATION` | Cross-check S3/IAM compliance patterns |
| `cloudflare_cloudflare` | 5 | Public feed R2 CDN caching & Workers routing | `UNTESTED - QUEUED FOR EVALUATION` | Audit public NFL JSON feed edge cache hit rate |
| `context7_context7` | 2 | Version-exact Next.js, Prisma, DuckDB, PyTorch docs | `UNTESTED - QUEUED FOR EVALUATION` | Prevent framework API drift during upgrades |
| `gemini-api_gemini-api-docs` | 2 | Official Gemini structured outputs & interactions docs | `UNTESTED - QUEUED FOR EVALUATION` | Align JEV/gemini worker schemas with current APIs |
| `google-cloud-developer_developer-knowledge` | 3 | Official Cloud Run / BigQuery / IAM implementation docs | `UNTESTED - QUEUED FOR EVALUATION` | Tune `galaxysportsedge` Cloud Run Job concurrency |
| `google-developer-knowledge_google-developer-knowledge` | 3 | Cross-product Google Cloud & Firebase docs | `UNTESTED - QUEUED FOR EVALUATION` | Support GCP/Firebase reference lookups |
| `data-agent-kit-plugin_dak-alloydb` | 17 | Managed Postgres analytics exploration (`galaxysportsedge`) | `UNTESTED - QUEUED FOR EVALUATION` | Optional managed Postgres analytics tier |
| `data-agent-kit-plugin_dak-bigquery` | 9 | Large-scale historical pbp/odds & clinical cohort SQL | `UNTESTED - QUEUED FOR EVALUATION` | Evaluate BigQuery sandbox for >100M row backtests |
| `data-agent-kit-plugin_dak-bigtable` | 14 | High-throughput time-series schema management | `UNTESTED - QUEUED FOR EVALUATION` | Keep dormant unless tick-level odds ingest needs HBase |
| `data-agent-kit-plugin_dak-bigtable-data` | 1 | Read/write queries on Bigtable time series | `UNTESTED - QUEUED FOR EVALUATION` | Dormant pending tick-level store need |
| `data-agent-kit-plugin_dak-cloudsql` | 15 | Cloud SQL Postgres provisioning & diagnostics | `UNTESTED - QUEUED FOR EVALUATION` | Dormant (Neon handles Postgres today) |
| `data-agent-kit-plugin_dak-data-agent-kit` | 0 | Umbrella GCP Data Agent Kit plugin bundle | `UNTESTED - QUEUED FOR EVALUATION` | Bundle metadata only |
| `data-agent-kit-plugin_dak-firestore` | 23 | Document store queries & security rules checks | `UNTESTED - QUEUED FOR EVALUATION` | Optional mobile real-time sync backend |
| `data-agent-kit-plugin_dak-gcs` | 10 | GCS bucket/object artifacts for Cloud Run Jobs | `UNTESTED - QUEUED FOR EVALUATION` | Store intermediate Cloud Run Job artifacts |
| `data-agent-kit-plugin_dak-kc` | 15 | GCP Knowledge Catalog dataset lineage & governance | `UNTESTED - QUEUED FOR EVALUATION` | Track clean-room vs clinical provenance tags |
| `data-agent-kit-plugin_dak-notebook` | 11 | Reproducible Colab/Jupyter notebook cell execution | `UNTESTED - QUEUED FOR EVALUATION` | Run calibration audit notebooks cleanly |
| `data-agent-kit-plugin_dak-spanner` | 16 | Globally distributed SQL (not needed at current scale) | `UNTESTED - QUEUED FOR EVALUATION` | Keep dormant (`$0` discipline) |
| `data-agent-kit-plugin_dak-spark` | 17 | Serverless Spark batch runs on GCP | `UNTESTED - QUEUED FOR EVALUATION` | Use only if parquet sweeps outgrow DuckDB |

### Tier 3 - Operations, QA, Design, Documents & Security (14)

| Connector | Schemas | GSE + GSI Role | Current Status | Next Wiring Move Once Unblocked |
|---|---:|---|---|---|
| `leapwork-play_play` | 8 | Trigger/inspect checkout & storefront E2E workflows | `UNTESTED - QUEUED FOR EVALUATION` | Keep aligned with `Leapwork Checkout & Unlock E2E` CI job |
| `harness-antigravity_harness` | 14 | Feature flags (FME) & deployment pipeline governance | `UNTESTED - QUEUED FOR EVALUATION` | Gate high-risk UI toggles cleanly |
| `postman_postman` | 223 | OpenAPI collections, contract mocks, API monitoring | `UNTESTED - QUEUED FOR EVALUATION` | Sync `/api/health` and public feed contract monitors |
| `figma_figma` | 52 | Design token & UI hierarchy alignment | `UNTESTED - QUEUED FOR EVALUATION` | Enforce 2-font / `#08090C` field-theme tokens |
| `mobbin_mobbin` | 8 | Consumer fintech/sportsbook plain-English UX benchmarks | `UNTESTED - QUEUED FOR EVALUATION` | Audit onboarding friction & card hierarchy |
| `linear_linear` | 76 | Engineering sprint & bug backlog tracking | `UNTESTED - QUEUED FOR EVALUATION` | Auto-sync CI/ops incidents |
| `notion_notion` | 77 | Executive wiki, GSI Dec 10/Dec 16 filing checklists | `UNTESTED - QUEUED FOR EVALUATION` | Separate GSI compliance SOPs from consumer docs |
| `monday_mcp` | 122 | Work management boards & action item sync | `UNTESTED - QUEUED FOR EVALUATION` | Optional founder roadmap dashboard |
| `google-drive` | 1 | Search grant PDFs, LLC docs, research archives | `UNTESTED - QUEUED FOR EVALUATION` | Pull TX-SOS / DOE SBIR draft references cleanly |
| `dropbox_dropbox` | 18 | Asset archive management | `UNTESTED - QUEUED FOR EVALUATION` | Keep dormant unless external partner assets use Dropbox |
| `virustotal_virustotal` | 11 | URL/file reputation scan for third-party downloads & feeds | `UNTESTED - QUEUED FOR EVALUATION` | Scan unknown third-party scripts/archives before opening |
| `wispr-flow_wispr-flow` | 25 | Voice-note / founder brain-dump & meeting search | `UNTESTED - QUEUED FOR EVALUATION` | Index voice notes directly into backlog items |
| `wordpress_mcp` | 4 | External editorial blog / SEO publishing | `UNTESTED - QUEUED FOR EVALUATION` | Dormant unless SEO satellite blog launches |
| `spacefast_spacefast` | 533 | Rapid prototype / site hosting & edge workspace tools | `UNTESTED - QUEUED FOR EVALUATION` | Dormant (`sports-web` deploys on Vercel) |

### Tier 4 - Auxiliary Platform Hosts (8 Session-Active), 12 Disk-Only Directories & 4 Direct Settings Entries

(Note: the other 6 entries in `settings.json` - `alphaxiv`, `cloudflare`, `firecrawl`, `neon`, `omniroute`, and `playwright` - map to their identically named or prefixed directory rows above and in Tiers 1-2.)

| Connector | Schemas | Classification | Current Status | Recommendation |
|---|---:|---|---|---|
| `keenable-select_keenable-select` | 3 | Session-active search/report builder | `UNTESTED - QUEUED FOR EVALUATION` | Optional web synthesis helper |
| `keenable_keenable` | 3 | Session-active web search/fetch | `UNTESTED - QUEUED FOR EVALUATION` | Backup search helper |
| `mongodb-atlas_mongodb-atlas` | 44 | Session-active NoSQL cloud cluster | `UNTESTED - QUEUED FOR EVALUATION` | Keep dormant (Neon/DuckDB are primary) |
| `netlify_netlify` | 13 | Session-active static/edge deploy host | `UNTESTED - QUEUED FOR EVALUATION` | Dormant (Vercel hosts `sports-web`) |
| `pandadoc_pandadoc` | 52 | Session-active agreements/quotes workflow | `UNTESTED - QUEUED FOR EVALUATION` | Useful for B2B / research licensing contracts |
| `railway_mcp` | 130 | Session-active container/cron app host | `UNTESTED - QUEUED FOR EVALUATION` | Dormant (GCP Cloud Run runs batch jobs) |
| `supabase_mcp` | 36 | Session-active Postgres + Edge Functions host | `UNTESTED - QUEUED FOR EVALUATION` | Dormant (Neon hosts production Postgres) |
| `zoho-bigin_api` | 5 | Session-active lightweight CRM | `UNTESTED - QUEUED FOR EVALUATION` | Optional GSI grant/institutional outreach CRM |
| `alphaxiv` | 14 | Disk-only schema dir + `settings.json` entry | `UNTESTED - QUEUED FOR EVALUATION` | Revoke/rotate exposed `Jsjsjs` key from phone screenshot before enabling |
| `chrome_devtools` | 33 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | Complement Playwright network profiling |
| `cloudrun` | 8 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | Overlaps `gcloud` CLI; helpful once hook fixed |
| `kaggle-mcp` | 0 | Disk-only empty dir | `UNTESTED - QUEUED FOR EVALUATION` | Direct Kaggle HTTPS API already automated in Python |
| `nature-academic-search` | 0 | Disk-only empty dir | `UNTESTED - QUEUED FOR EVALUATION` | GSI neuroscience paper discovery |
| `omniroute` | 12 | Disk-only schema dir + `settings.json` entry | `UNTESTED - QUEUED FOR EVALUATION` | Keep disabled per cost doctrine unless explicitly needed |
| `orx` | 11 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | Auxiliary OpenRouter utilities |
| `rea` | 207 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | Evaluate/prune if unused to reduce surface area |
| `semrush_mcp` | 19 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | SEO keyword gap checks for `/codex` & `/ev` |
| `shopify-dev` | 5 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | Prune unless merch store opens (Whop + Stripe handle software) |
| `wix_mcp` | 32 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | Prune if unused |
| `zapier_zapier` | 42 | Disk-only schema dir | `UNTESTED - QUEUED FOR EVALUATION` | Prefer native webhooks/GCP/Vercel crons to stay `$0` |
| `GitKraken` | 0 | Direct `settings.json` entry (local IDE Git UI) | `UNTESTED - QUEUED FOR EVALUATION` | Keep local git workflow centered on `git` + `gh` CLI |
| `aws-mcp` | 0 | Direct `settings.json` entry (paired with `aws-billing` / `aws-docs`) | `UNTESTED - QUEUED FOR EVALUATION` | Re-auth `aws login` before evaluating |
| `firecrawl-agent` | 0 | Direct `settings.json` entry (sub-endpoint of `firecrawl`) | `UNTESTED - QUEUED FOR EVALUATION` | Consolidate under primary `firecrawl` connector |
| `sqlite-gse-agentdb` | 0 | Direct `settings.json` entry (local SQLite memory store) | `UNTESTED - QUEUED FOR EVALUATION` | Inspect local agent DB state separately from DuckDB P0 |

---

## 3. External URL & Media Intake Notes

- **TAAFT Newsletter Link (`url9953.theresanaiforthat.com`):** Returned `301` redirect to HTTPS followed by `HTTP 403` anti-bot block on automated non-browser clients. Left un-bypassed per security and anti-bot policy; open manually in signed-in desktop Chrome if still desired.
- **User Camera Roll Review (14 Images):** Security audit flagged **2 urgent credential/session items** (`alphaxiv.org -> Settings -> MCP/API` key labeled `Jsjsjs` visible on screenshot - revoke/rotate immediately without storing or echoing secret; Telegram `Websites` logged into `freeaiapikey.com` - log out immediately), **2 UX references** (`@madfreeman1` clean card readability patterns; `WagerTalk Flex` tier layout), **2 aggressive hype-tout emails** rejected (`Isellwinners`), and **8 AI/systems items** ingested (`DiSKO`, `Organ-Agents`, `WikiSkill`, `Evolving Infra`, `Unlimited-OCR`, `MiniCPM-OCR`, Armstrong forecasting tree, microtask inference/training architecture).
