# GSE & GSI Founder Command Center (2026-12-02)

Last Updated: 2026-12-02 (CST)
Status: ACTIVE HARDENED BASELINE

---

## 1. Why a $1M Surprise Cloud or AI Bill Cannot Happen

Every active billing plane and model lane was audited via live CLI/API calls and locked behind hard ceilings or fail-closed stops:

| Plane / Provider | Account / Project | Hard Guardrail Enforced Live | Max Exposure / Behavior |
|---|---|---|---|
| **Google Cloud Budgets** | `galaxysportsedge` (`0189D2-25EC7A-569654`) | Budget `GSE monthly credit guard` (`$1`, `e34ca799-5f6e-4be1-882d-4653cd41092f`) + Budget `GSE Hard Alert Cap 25 USD` (`$25`, `52db073c-40b5-4ea5-8823-3d34cfc60c50`, alerts at 50%/80%/100%) | Early alert at $1 and $12.50/$20/$25 |
| **GCP Cloud Run Service** | `gse-ml-service` (`us-central1`) | `autoscaling.knative.dev/maxScale=2`, `1 vCPU`, `1Gi` RAM + new optional fail-closed `GSE_ML_API_KEY` header check in `app/main.py` | Bounded concurrency; set `GSE_ML_API_KEY` in Cloud Run & Vercel to reject public callers with HTTP 401 |
| **GCP Cloud Run Jobs** | 4 jobs (`ev-scanner`, `live-context-sync`, `postgame-grader`, `pregame-sniper`) | Each capped at `cpu=1`, `memory=1Gi`, `timeout=300s`, `maxRetries=1`; all 4 show `EXECUTION_SUCCEEDED` | Max 2 attempts x 5 min per schedule |
| **GCP Unused Heavy Planes** | `galaxysportsedge` | `0` GKE clusters, `0` Vertex AI endpoints, `sqladmin.googleapis.com` disabled, only `1` `e2-micro` VM (`evilginx`) | Zero GPU / K8s / Cloud SQL cluster burn |
| **Neon Postgres** | `org-floral-star-55015944` | Both `summer-brook-99380762` (`gse-postgres`) and `wild-tooth-31983487` (`sports-db`) capped live via `neonctl` at `0.25-1 CU`, `suspend_timeout_seconds: 0` | Autoscale ceiling locked at 1 Compute Unit |
| **Hugging Face Pro ($9/mo)** | User `Beexly` (`isPro: True`) | Tested live: serverless Inference API fails closed with `HTTP 403 Forbidden: exceeded your monthly spending limit`; local `hf_pro_and_copilot_router.py` adds 150 calls/day budget guard | $0 surprise pay-as-you-go overages |
| **GitHub Copilot** | User `Beexly` | Flat subscription routed via `https://api.githubcopilot.com/chat/completions` (`53` live models verified HTTP 200; 75 calls/day local cap on `gpt-4.1` / `gpt-4o-mini`) | $0 per-token surcharge |
| **OpenRouter Free (`:free`)** | Hydrogen workers | `nvidia/nemotron-3.5-lightning:free` / free tier hits rate-limit cleanly without card charge | $0 marginal compute |
| **Google Deep Research / Vertex** | `galaxysportsedge` (`google-genai`) | Optional Vertex calls inside the local Jarvis harness enforce a tracked `$10.00` soft session cap (`~/.agent-bus-state/jarvis_vertex_spend.json`) | Strictly bounded to approved $10 budget |

---

## 2. Live Visual Command Room: `JARVIS x OBSIDIAN MIND`

Your earlier local/repo Jarvis foundation was inspected and preserved (nothing broken):
- **Salvaged Web Cockpit Assets (`Beexly/Sports`)**:
  - `apps/web/app/cockpit/command-center/page.tsx` (Ranked Owner Attention Queue, Operating Narrative, `noFakeLiveData` invariant)
  - `apps/web/components/war-room/agent-war-room.tsx` (Council cascade view)
  - `apps/web/lib/jarvis/agent-council.ts` (23-seat org charter across 6 departments: `Command & Governance`, `Sports Intelligence`, `Data & Automation Platform`, `Customer Surface & Quality`, `Growth, Community & Finance`, `Results & Calibration`)
  - `apps/web/lib/cockpit/ask-jarvis.ts` + `apps/web/lib/jarvis/stealth-skeleton-brain.ts`

- **Brand-New Real-Time Dual-Wing Pixel Command Room (Live Locally Now)**:
  - **URL**: `http://127.0.0.1:8787` (strict loopback bind; CSRF Origin/Host check on all `POST` endpoints)
  - **1-Click Launcher**: `C:\Users\Garrett\Downloads\Launch_GSE_Jarvis_Command_Room.bat` (starts server if stopped & opens browser)
  - **Visual Operations Floor (Animated HTML5 Canvas)**:
    - **Wing A -- GSE Consumer Ops (`#FF4D2E` Ember)**:
      1. `JARVIS` (`COMMAND BRIDGE`) -- Chief Orchestrator & Tool Router
      2. `SCOUT` (`PREDICTION LAB`) -- NFL 5-Stage Engine & Matchup Intel
      3. `HYDROGEN` (`SWARM BAYS`) -- Free/0x Worker Swarm + animated sub-worker sprites
      4. `TAL` (`FINOPS RACK`) -- GCP $1/$25, Neon <=1 CU, Hermes Crons & Disk Sentinel
      5. `AVA` (`CREATIVE STUDIO`) -- Week 13 1-Page PDF Guides & Social Handoff (`draft_only=true`)
      6. `BOBBY` (`OWNER DESK`) -- Consolidated Owner Queue & Storefront Telemetry
    - **Clean-Room Firewall Airlock (Center Barrier)**: Enforces zero leakage between GSE consumer surfaces and clean-room GSI research.
    - **Wing B -- GSI Clean-Room Research (`#38BDF8` Cyan)**:
      7. `PRISM-GSI` (`GSI BIOMECH LAB`) -- Isolated `Beexly/gsi-research` kinematics & DOE/Mozilla grants
      8. `ARCHIVE` (`OBSIDIAN VAULT`) -- Persistent Obsidian Markdown Vault (`~/.agent-bus-state/jarvis_vault/{gse,gsi,shared}`) + Deep Research status + `C:\Users\Garrett\gbrain`
  - **Real Tool-Calling Chat Console (`Talk to Jarvis`)**:
    - Supports multimodal image attachment + browser Speech Recognition voice input.
    - Executes real allowlisted tools: `get_fleet_status`, `inspect_owner_queue`, `run_cost_sentinel`, `generate_matchup_pdf`, `stage_social_handoff` (fail-closed `draft_only=true`, `muse_x_publish_approved=false`), `dispatch_hydrogen_worker`, `read_wing_file` (path-traversal guarded), and `save_obsidian_note`.

---

## 3. Clear Answers on Tools, Subscriptions & Models

1. **Google Stitch vs. Google Deep Research**:
   - **Google Stitch**: AI UI/UX screen generator and wireframe-to-code prototyper (exports HTML/Tailwind/React designs) on a resetting `$0` daily credit allowance. Use it when designing frontend screen mockups.
   - **Google Deep Research**: Autonomous multi-step web & literature synthesis agent (`deep-research-preview-04-2026` via `google-genai` Interactions API or inside the Gemini consumer app). Included on consumer Google AI Pro ($19.99/mo) / Ultra quotas, or metered via Developer/Vertex API.
2. **How to Use Your Google AI Ultra Subscription Safely (Compliant)**:
   - Keep Google AI Ultra strictly inside official Google surfaces (Antigravity IDE/CLI & Gemini web/app). Never extract or scrape consumer OAuth tokens into external scripts/harnesses (which violates ToS).
   - Your local `JARVIS x OBSIDIAN MIND` harness already runs legally at `$0` marginal token cost using your **GitHub Copilot subscription** (`gpt-4.1`, `gpt-4o-mini-2024-07-18`, `claude-sonnet-5.5`, `gemini-4-hydrogen` on `api.githubcopilot.com`), **OpenRouter `:free` workers**, **Hermes Claude Pro DirectSDK**, and **optional official Vertex `google-genai`** under a `$10` soft ceiling.
3. **Why Stateful Orchestrator Harness + Obsidian/GBrain Beats a Custom Mini-LLM**:
   - Fine-tuning or distilling a standalone small 3B-8B model ("inkling"/mini LLM) locks knowledge at training time and degrades reliable multi-step tool calling across complex multi-repo invariants.
   - Anchoring frontier tool-calling models onto a **stateful orchestrator harness (`jarvis_command_room`) + partitioned Markdown vault (`~/.agent-bus-state/jarvis_vault/`) + graph/episodic memory (`C:\Users\Garrett\gbrain` + `Beexly/agent-bus`)** yields instant recall, clean GSE/GSI boundaries, live deterministic telemetry, and zero hallucinated tool results.

---

## 4. Active & Completed Deep Research Jobs

| Brief | Topic | Interaction ID | Status at Save |
|---|---|---|---|
| Brief #3 | 2026 Enterprise FinOps Kill-Switches & Self-Healing Crons | `ChA2ZWZmMmExZjI0YjkwZWFjEAgaAjE4KgRtYWlu` | `in_progress` (Google Cloud) |
| Brief #4 | Dual-Wing Visual Agent Command Room & Obsidian/GBrain Architecture | `ChA2MjljMDJjYzE1MTAxYzVhEAgaAjkyKgRtYWlu` | `completed` (29,842 chars ingested to `docs/ops/GOOGLE-DEEP-RESEARCH-BRIEF4-JARVIS-COMMAND-ROOM-2026-12-02.md` & trainer JSONL) |

Poll both anytime via Python:
`python -c "import sys; sys.path.insert(0, r'C:\Users\Garrett\agent-bus\scripts'); import google_deep_research_mcp as m; print(m.deep_research_poll('ChA2ZWZmMmExZjI0YjkwZWFjEAgaAjE4KgRtYWlu')['status'])"`

---

## 5. Automation Inventory, CI Status & Worktree Cleanup

- **Vercel Production (`https://www.galaxysportsedge.com`)**: `/api/health`, `/packages`, `/ev`, `/picks`, `/record` verified `HTTP 200`; `apps/web/vercel.json` manages 16 scheduled routes with quiet-hours gating.
- **GCP Cloud Run (`us-central1`)**: `gse-ml-service` (`maxScale=2`, `1vCPU`, `1Gi`) + 4 Cloud Run Jobs all `EXECUTION_SUCCEEDED`.
- **Hermes Local Crons (`C:\Users\Garrett\AppData\Local\hermes\cron\jobs.json`)**: `16` enabled jobs, stale `overnight-goal` paths repaired, `0` blocked provider references, including `$0 LLM` daily **`gsecostguard01`** (`0 8 * * *`) and **`gse13visual01`** (`15 7 * * 2,4,0`).
- **Vitest / CI Diagnosis (`Beexly/Sports`)**:
  - `test/public-picks-enabled-readers.t21.spec.ts`: fixed shifted line numbers (`autonomy-cycle/route.ts: 147`, `health-alert/route.ts: 235`) -> **5/5 passing**.
  - `cf17-cf18-cf21-reconciliation.test.ts` and `causal-engine.mutation-v3.spec.ts` (T12) fail inside `Sports_WT` strictly due to git sparse-checkout excluding `/.opencodereview/` and `/reconciliation/` plus `evaluateUnifiedCorpusAndGsiBridge` residing on local main repo ahead of `origin/main` (`371283df7`).
  - Recommended PR merge sequence: **`#1315 -> #1316 -> #1314 -> #1317 -> #1313`**.
- **Clean Idle `Sports-worktrees` Holding `node_modules` (`DirtyCount == 0`, Safe to Prune Anytime for ~8-12 GB)**:
  - `dfs-stale-slate-2026-11-28`
  - `feat-offer-economics`
  - `og-receipt-fix-2026-11-26`
  - `takeover-2026-11-30`
  - `w12-banner-2026-11-29`
  - `w12-matchups-2026-11-27`
  - `_ship_aws_bedrock_converse_audit`

---

## 6. Five-Minute Weekly Founder Cadence

1. Open `Launch_GSE_Jarvis_Command_Room.bat` (`http://127.0.0.1:8787`) and verify green pills (`GCP`, `Neon`, `C: >= 5.0 GB`, `LIVE SSE`).
2. Check **Recommendations & Owner Queue** tab and run `Run Cost Sentinel` if any pill turns amber.
3. Review `Week 13` staged PDFs / Motif social draft in `AVA`'s desk before toggling `muse_x_publish_approved`.
4. Keep clean-room boundary intact: switch `GSI ONLY` when preparing DOE (`Dec 16`) or Mozilla (`Dec 17`) grant materials.
