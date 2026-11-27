# Cloud Quad Infrastructure & Pre-Cliff Resilience Audit (2026-11-26)

Date: 2026-11-26 (Audited 17:24 CST - 18:10 CST / 23:24Z - 00:10Z)
Commit Base: `origin/main` `741a35b69` (Whop Nov 26 Plans & Storefront Production Fix, live READY on `galaxysportsedge.com`)

---

## Executive Summary

A read-only multi-cloud sweep across **Pinecone**, **NVIDIA**, **MongoDB Atlas**, and **AWS (`034220092205`)** plus supporting API/console verification across **GCP**, **PostHog**, **Whop**, **Vercel**, **Runpod**, **Google Business Profile**, and **Google Ads** surfaced one active trial-expiry transition and one dead-model-registry drift issue, both mitigated in code prior to or during expiry:

1. **Pinecone Standard Trial Expired at `2026-11-27T00:00:00Z` (18:00 CST) -- Full 748/748 Backup Secured 36 Minutes Earlier:**
   - At `2026-11-26T23:24:29Z` (17:24:29 CST), all **748 vectors** across all **8 namespaces** in `gse-200-book-hybrid-index` (`gse-200-book-hybrid-index-r8g25gd.svc.aped-4627-b74a.pinecone.io`) were exported locally to an archival JSONL (`11,689,475` bytes, SHA-256 `4a5b67bddf5d83008a445b99b7fa70ffa70c63feea5c5007fe27f28dbaf09bbe`, kept outside git per >2 MB blob hygiene) and summarized in `data/engine/pinecone_pre_cliff_snapshot_manifest_2026_11_26.json`.
   - At `00:05Z`, `app.pinecone.io/organizations/-P5mCZkicwnFwEEOTi08/projects/4f8711b5-0389-4fad-adc5-879541457808` displayed: `"Standard Trial expired. Your Pinecone account is on pause. To resume usage, upgrade now. Or, downgrade to the Starter plan."`
   - Control plane confirmed `0` cloud backups and `0` cloud collections. Starter Free plan offers `10M embedding tokens/month` through Dec 31 (2x the standard 5M allowance).
   - Hardened `intelligence/retrieval/pinecone_hybrid_corpus_index.py` with `PineconeHTTPStatusError`, `is_pinecone_paused_or_billing_error()`, safe `402/403/429` degradation in `ensure_serverless_index()` and `list_or_create_backup()`, and offline manifest/JSONL hydration via `load_local_snapshot_corpus()`.

2. **NVIDIA NIM Live Catalog Alignment (30 Live Models Verified):**
   - Live query against `https://integrate.api.nvidia.com/v1/models` returned **30 active models** (`data/engine/nvidia_nim_live_models_2026_11_26.json`), including `nvidia/nemotron-3-ultra-550b-a55b`, `nvidia/nemotron-3.5-lightning-30b-a3b`, `nvidia/ising-calibration-1.5-31b`, `moonshotai/kimi-k3.1-pro` (`1,048,576` context window VLM with tools/thinking/structured output), and `nvidia/nemotron-3.5-embed-8b`.
   - Five legacy model IDs previously hardcoded in repo routers (`meta/llama-3.1-70b-instruct`, `meta/llama-3.3-70b-instruct`, `nvidia/llama-3.1-nemotron-70b-instruct`, `deepseek-ai/deepseek-r1`, `nvidia/nv-embedqa-e5-v5`) were absent from the live catalog and replaced across `zero_waste_model_router.py`, `enterprise_ecosystem_and_cloud_router.py`, and `opencode_research_subagent_runner.py`.
   - Browser checks: `programs.nvidia.com/inception` raised Chrome `NET::ERR_CERT_AUTHORITY_INVALID`, `build.nvidia.com/settings` rendered signed-out `Login`, and `org.ngc.nvidia.com/overview` timed out at 5s evaluate. Note: earlier mail/ledger records flagged Dec 5 DLI promo code deadline for NVIDIA Inception.

3. **MongoDB Atlas (`org 6af23c6a4b0ddc92393b827f`, `project 6af23d2bfdbda62efc136f07`):**
   - Chrome session redirected to `account.mongodb.com/account/login?...&signedOut=true` (`UNAUTHENTICATED`).
   - `.env.local` presence check confirmed `MONGODB_URI: false`, `MONGODB_ATLAS_PUBLIC_KEY: false`, `MONGODB_ATLAS_PRIVATE_KEY: false`.
   - `MongoDBDossierArchiveAdapter` continues operating safely in `local_memory_mirror` mode until credentials are provisioned.

4. **AWS Account `034220092205` (`034220092205-tbmztwgq.*.console.aws.amazon.com`):**
   - Console authenticated; `Activate for Startups | Global` rendered live migration banner (`Startups.aws`, up to `$200,000` AWS Activate Credits).
   - Billing/Credits, Budgets, and Cost Explorer SPAs were unhydrated shell frames within the 7s capture window (`credits: null`, `budgets: null`, `mtd_spend: null`).
   - Local `.env.local` IAM keys returned `STS InvalidClientTokenId` (`AWS_ACCESS_KEY_ID` invalid/revoked), and local `aws` CLI SSO session is expired (`aws login` required for Bedrock / Budgets / Cost Explorer API telemetry).

---

## Same-Day Supporting Infrastructure Snapshot (`2026-11-26`)

| Platform | Directly Observed State |
|---|---|
| Production Storefront (`galaxysportsedge.com`) | `READY` at commit `741a35b69` (`/api/health` verified `ok: true`, Whop Nov 26 plans mapped, `$149` one-time ROS checkout fixed, Wed `GB @ LAR` closed in `/products.json`) |
| PostHog Billing (`Galaxy Sports Network`, Project `516325`) | `Startup` paid tier, `$50,000.00` credits remaining, expires `2027-07-31T04:04:39Z` (no Nov 29 cliff) |
| GCP (`galaxysportsedge` `#401722503155`, Billing `0189D2-25EC7A-569654`) | `$58.12` / `$100.00` remaining (exp `2027-11-06`), all 10 core APIs `ENABLED`, Cloud Run `gse-ml-service` + 4 Cloud Run jobs healthy |
| Whop (`biz_jzvuDvevsatKWi`) | Balance `$0.00`, 15 products, 21 checkout links, 7 promo codes (`DAD100` 3/5), 30% default recurring affiliate rate (0 affiliates), webhook `hook_In6zdUMHCOps3` `Active` (last 8 Nov 19 deliveries `200 OK`) |
| Vercel (`pick-pilot-s-projects/sports-web`) | `READY` at `741a35b69`, 39 crons in `apps/web/vercel.json`, `AI_GATEWAY_API_KEY` & `DK_DRAFT_GROUP_ID` unset (`false`) |
| Runpod | GraphQL API `$0.00` balance, `$80` spend limit, `0` volumes; Chrome UI signed out |
| Google Business Profile & Ads (`hq@galaxysportsedge.com`) | GBP `0 businesses` / `0% verified`; Google Ads `891-702-5558` on signup onboarding (`spend $500, get $500` offer pending) |

---

## Prioritized Founder-Only Console Action Queue

1. **[HIGH / IMMEDIATE] Pinecone Starter Free Downgrade:** Open `https://app.pinecone.io/organizations/-P5mCZkicwnFwEEOTi08/settings/billing/plans` and click **Downgrade** to Starter Free (`10M` embedding tokens/mo promo through Dec 31) unless upgrading to Builder (`$20/mo`) or Standard (`$50/mo`). Local `748/748` vector backup and manifest keep offline BM25+/hybrid retrieval operational at `$0`.
2. **[HIGH] AWS Credentials & Activate Application (`034220092205`):** Re-authenticate local CLI (`aws login`), rotate stale `.env.local` `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`, verify Activate credit balance on `https://aws.amazon.com/startups`, and confirm IAM Bedrock access.
3. **[MEDIUM] NVIDIA Inception & DLI Promo Codes (Dec 5 Deadline):** Sign in at `build.nvidia.com` / `org.ngc.nvidia.com` and redeem DLI training/credit codes before Dec 5; accept cert prompt in interactive browser if checking `programs.nvidia.com/inception`.
4. **[MEDIUM] MongoDB Atlas Sign-In & URI Provisioning:** Log in to `cloud.mongodb.com` (`org 6af23c6a4b0ddc92393b827f`), inspect Inspire credits/cluster state, and supply `MONGODB_URI` if activating remote dossier archival.
5. **[MEDIUM] Whop Storefront Hygiene:** Hide/archive stale Nov 3 & Nov 19 checkout links (`Week 11 TNF IND @ HOU` $9/$19), decide on 30% default affiliate commission rate, and refresh `galaxy-sports-edge.whop.site/packages`.
6. **[MEDIUM] Vercel Env Verification:** Add `NEXT_PUBLIC_POSTHOG_KEY` for frontend funnel analytics and rotate `TOGETHER_API_KEY` if still active.
