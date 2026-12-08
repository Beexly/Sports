# Cloud credit launch map — AWS · Azure Foundry · Google · NVIDIA Inception · RunPod · Scaleway

**Updated 2026-11-05** (Originally 2026-08-06) · One team. One stack. Cash AI → 0.

You already have (or can claim) **NVIDIA Inception / NIM**, **RunPod Serverless FlashBoot GPU**, **Scaleway Generative APIs (`€100`)**, **Google for Startups Cloud (`Case #00318218`)**, **AWS**, and **Azure/Foundry** capacity.  
Code is aligned to **burn credits and free tiers first**. Applications and portal model maps remain **founder-only**.

---

## 2026-11-05 Approved Startup Cloud & Partner Accounts

| Program / Provider | Status | Account / Case Identifier | Engine Integration Path |
|--------------------|--------|---------------------------|-------------------------|
| **NVIDIA Inception Program** | **NVIDIA Inception Approved** | Organization: `Galaxy Sports Edge LLC` | Unlock downloadable **NVIDIA NIM™** containers (`nvcr.io/nim/*`, `nvcr.io/nvidia/cuopt/*`), GPU cloud partner credits, & Inception capital/co-marketing |
| **NVIDIA Cloud / NGC / NIM** | **Active (`40-RPM` Governed)** | **NVIDIA Cloud Account `#1086418431979798`** | `intelligence/routing/zero_waste_model_router.py` (`https://integrate.api.nvidia.com/v1`, `min_interval_ms=1500`) |
| **RunPod GPU Cloud & Serverless** | **RunPod Live API Configured** | Account `user_3LigrJ4v7NkkBnPiyvzI3sh2ICU` (`.env.local` `RUNPOD_API_KEY` masked) | `intelligence/routing/runpod_gpu_orchestrator.py` + `scripts/ops/runpod_serverless_sim_handler.py` (`FlashBoot`, `workersMin: 0`, automatic local NumPy fallback when `$0` balance) |
| **Scaleway Generative APIs** | **Scaleway €100 Credit** | `€100` Free Generative API Credit Pool | `intelligence/routing/zero_waste_model_router.py` (`https://api.scaleway.ai/v1`, `TIER_1C_SCALEWAY_CREDIT_POOL`) |
| **Google for Startups Cloud** | **Active Support Thread** | **Google for Startups Cloud Case `#00318218`** (`ref:!00D1U0118G1.!500Ki0ELii1:ref`) | `providers/vertex.ts` + `TIER_3B_GOOGLE_VERTEX_STARTUP_CREDITS` (Vertex AI & Gemini Enterprise Agent Platform) |
| **impact.com Partnership Network** | **Active Account** | **impact.com Account `#8111208`** | Affiliate & commercial attribution tracking ledger |

---

## Truth table (code vs env)

| Cloud | What rewards you | Code path | CLAUDE_PROVIDER | Ready when |
|-------|------------------|-----------|-----------------|------------|
| **AWS** | Activate / GenAI credits | `providers/bedrock.ts` via `callClaude` | `bedrock` | IAM + region + `BEDROCK_MODEL_MAP` |
| **Google** | Cloud / Vertex partner credits | `providers/vertex.ts` via `callClaude` | `vertex` | Project + region + SA JSON + `VERTEX_MODEL_MAP` |
| **Azure** | Founders Hub / Azure credits | `providers/azure-foundry.ts` via `callClaude` | `azure` or `azure-foundry` | Resource or base URL + API key + `AZURE_FOUNDRY_MODEL_MAP` |
| **Cerebras** | Free tier | `free-lane.ts` → content generator | *(flag, not CLAUDE_PROVIDER)* | `CONTENT_FREE_LANE_ENABLED` + key |
| **Anthropic cash** | Claude for Startups (if claimed) | `messages.ts` fallback | unset / fallback | Always last resort |

**Only one** `CLAUDE_PROVIDER` at a time. Free-lane stacks **on top** for allow-listed content.

Ops visibility: `/api/ops/public-surface-truth` → `creditStack` (booleans, no secrets).

---

## Recommended launch order (maximize reward, minimize cash)

### Phase 0 — zero cash content (today)
```bash
CONTENT_FREE_LANE_ENABLED=true
CEREBRAS_API_KEY=...
# keep ANTHROPIC_API_KEY for emergency fallback
```
Smoke: `node scripts/ops/smoke-free-lane.mjs`  
Ledger: `modelName` starts with `gpt-oss` → pool `cerebras_free`.

### Phase 1 — Jynx auto (preferred) or one forced cloud

**Preferred:** configure every cloud you own, then:
```bash
CLAUDE_PROVIDER=auto
# JYNX_CLOUD_ORDER=bedrock,azure,vertex
```
Jynx failovers across configured clouds before cash.

### Phase 1b — force **one** Claude cloud

| If strongest credit is… | Set |
|-------------------------|-----|
| **AWS Activate GenAI** | `CLAUDE_PROVIDER=bedrock` + AWS env + map |
| **Google / Vertex partner** | `CLAUDE_PROVIDER=vertex` + GCP env + map |
| **Azure / Foundry** | `CLAUDE_PROVIDER=azure` + Foundry env + map |

Redeploy → generate one studio/journal/content (non–free-lane) call → ledger `modelName` must be Bedrock id / Vertex `@` id / `azure-foundry/…` — **not** plain `claude-*`.

### Phase 2 — Google dev credits (non-Claude)
- Vertex AI non-Claude models, Cloud Run, BigQuery, etc. if product needs them  
- Do **not** double-bill Claude on Google **and** Azure at once

### Phase 3 — Azure GPU / non-Claude infra
- Founders Hub GPU, storage, queues — separate from Claude Foundry  
- Older docs said “Azure sponsorship excludes Anthropic” — **verify your SKU** before assuming $0 Claude

---

## Env cheat-sheets

### AWS Bedrock
```bash
CLAUDE_PROVIDER=bedrock
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_BEDROCK_REGION=us-east-1
BEDROCK_MODEL_MAP={"claude-sonnet-4-6":"<console-verified-id>","claude-haiku-4-5-20251001":"<id>"}
```
Eligibility: **InvokeModel** only. Not Marketplace Claude-Platform.

### Google Vertex
```bash
CLAUDE_PROVIDER=vertex
GOOGLE_VERTEX_PROJECT=...
GOOGLE_VERTEX_REGION=us-east5
GOOGLE_APPLICATION_CREDENTIALS_JSON={...single-line SA...}
VERTEX_MODEL_MAP={"claude-sonnet-4-6":"claude-…@…"}
```

### Azure AI Foundry (Claude Messages API)
```bash
CLAUDE_PROVIDER=azure
AZURE_FOUNDRY_RESOURCE=<resource-name>   # OR AZURE_FOUNDRY_BASE_URL=https://….services.ai.azure.com/anthropic
AZURE_FOUNDRY_API_KEY=...
AZURE_FOUNDRY_MODEL_MAP={"claude-sonnet-4-6":"<foundry-model-or-deployment>","claude-haiku-4-5-20251001":"<id>"}
```
Endpoint shape: `https://{resource}.services.ai.azure.com/anthropic/v1/messages`  
**Founder check:** does *your* Azure credit line item cover Claude Foundry inference? If no → use Bedrock/Vertex for Claude; burn Azure on GPU/infra.

---

## Calibration / launch readiness

| Signal | Pass |
|--------|------|
| `creditStack.anyCreditLaneReady` | true |
| Free-lane smoke | Cerebras model id |
| Claude call after provider flip | Non-cash model id in ledger |
| Fallback | Anthropic only on provider error (visible in modelName) |
| Product gates | LIVE_BOARD / PUBLIC_PICKS / STATS still dark until proof bar |

### Verify the env actually landed

`smoke-free-lane.mjs` proves the Cerebras transport works from wherever you run
it. It does **not** prove production is armed — that is the "set the var, forgot
to redeploy" gap. After redeploying, run:

```bash
node scripts/ops/verify-credit-stack.mjs
# or pin the deploy you expect:
node scripts/ops/verify-credit-stack.mjs --expect-sha <git-sha>
```

Exit 0 only when the free lane is armed **and** a credit cloud is in the attempt
order. It reads the same `/api/ops/public-surface-truth` payload the founder
queue does, so it cannot disagree with ops truth.

Note on `attemptOrder`: a cloud appears there only when creds **and** its model
map are both set. `configuredClouds: []` with `CLAUDE_PROVIDER=auto` means Claude
is still billing cash — auto has nothing to route to.

---

## Founder portal checklist (15–40 min each)

1. **AWS:** Bedrock → Model access → copy exact model IDs → IAM `bedrock:InvokeModel`  
2. **Azure:** Foundry project → deploy Claude → copy resource name + key + deployment model ids → confirm billing meter  
3. **Google:** enable Vertex + Anthropic Model Garden → SA with `aiplatform.user` → region with Claude → model ids  
4. Paste env on **Vercel Production** → redeploy → one smoke generation  
5. Paste ops `creditStack` JSON into founder notes (no secrets)

---

## Anti-patterns

- Setting all three `CLAUDE_PROVIDER` values (only one allowed)  
- Claiming “on Azure credits” while ledger shows `claude-sonnet-*`  
- Guessing model maps (code **throws**, then falls back to cash)  
- Paying Odds API while free settle is healthy  
- Flipping LIVE_BOARD to “demo” for investors  

---

## 2026-12-07 Infrastructure, Deprecation & Vendor Triage Updates

- **Kiro for Startups Credits Approved:** 1-year startup credits active (`kiroStartupCreditsApproved: true` in `credit-stack-posture.ts`). **Mandatory Double-Billing Guard:** connect Kiro Startup Credits to the organization's billing via AWS IAM Identity Center, cancel any paid individual Kiro subscriptions, sign out completely, and sign back in using organization identity before team usage.
- **Google WeatherNext Data Access Accepted (`2026-12-07`):** Accepted for Earth Engine, BigQuery (`weathernext_3_0_0_0p1deg`, `weathernext_3_0_0_0p05deg`), and Google Cloud Storage Zarr buckets (`gs://weathernext3_spatial/weathernext_3_0_0/zarr/`, `gs://weathernext3_statistics_spatial/weathernext_3_0_0_statistics/zarr/`). Historic data (`>= 1h` old) carries CC BY 4.0 attribution; real-time/future forecasts (`< 1h` old and future) carry GDM Real-Time Weather Forecasting Experimental Data Terms of Use (`scripts/ops/pull_weathernext_bigquery_ensemble.py` + `apps/web/lib/weather/weathernext-signal.ts`).
- **AWS Bedrock Deprecation Guard (`anthropic.claude-sonnet-4-5-20250929-v1:0`):** Legacy state active (quota increases frozen; Extended Access `2027-01-08`; EOL `2027-04-08`) on Account `034220092205` (`us-east-1`). `DEPRECATED_BEDROCK_MODEL_REPLACEMENTS` in `apps/web/lib/claude-api/providers/bedrock.ts` automatically upgrades any legacy Sonnet 4.5 map entry to verified `us.anthropic.claude-sonnet-4-6` (`6,000,000 TPM / 50 RPM`) or `global.anthropic.claude-sonnet-4-6`.
- **Snowflake Inbound Sales (`krysta.schwab@snowflake.com`):** **DECLINED** under Standing Core Doctrine #5 (Uncompressed Zero-Waste Cost Doctrine). Neon PostgreSQL (`gse-postgres`) + DuckDB/Polars + credited GCP BigQuery/Cloud Run + PostHog Cloud cover 100% of OLTP, lake, meteorology, and product telemetry at ~$0 incremental cash.

---

## 2026-12-08 GCP `galaxysportsedge` Gemini/Vertex Billing Hardening (Reddit D10 Guard)

1. **Free Trial Exclusion (`1xswrho`):** GCP Free Trial credits exclude the entire Gemini/Vertex platform; budget accordingly and enforce API + IP/referrer key restrictions so legacy keys (e.g., old Maps keys, `1xw6ku2`) cannot silently call `generativelanguage.googleapis.com` or `aiplatform.googleapis.com`.
2. **Budget Alerts Lag vs Hard Kill-Switch (`1yazk1p`):** GCP billing notifications can lag up to 10 hours. Monitor hourly net burn via [bigquery_hourly_api_spend_and_vertex_anomaly.sql](file:///home/antigravity/Beexly/Sports/infra/gcp/billing-guard/bigquery_hourly_api_spend_and_vertex_anomaly.sql) and enforce key-restriction audit + emergency `generativelanguage` / `aiplatform` API disablement via [enforce-gcp-key-and-budget-killswitch.sh](file:///home/antigravity/Beexly/Sports/infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh).
3. **Platform Billing Anomaly Refunds (`1xolxf7`, `1y1mdq2`):** Track HTTP `200` empty-output Vertex crashes (`output_tokens = 0` with `billed_usd > 0`) and sudden KV-cache hit-ratio drops (`>= 50%` -> `< 15%`) in Query 2 for support refund claims.

**Index:** Action Pack v3 | FUNDING_PARTNERSHIP_ALIGNMENT_MASTER | JYNX_COST_STACK | BEDROCK_CREDIT_INTEGRATION | CREDIT_ENV_ACTIVATION_CHECKLIST

