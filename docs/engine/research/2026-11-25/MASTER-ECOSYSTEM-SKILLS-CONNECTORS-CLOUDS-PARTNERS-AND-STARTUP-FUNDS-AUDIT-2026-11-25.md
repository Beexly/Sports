# Master 360-Degree Ecosystem, Skills, Connectors, Clouds, Partners & Startup Funds Audit (2026-11-25)

- **Generated (UTC):** `2026-11-26T05:10:52.758621+00:00`
- **Entity:** `GALAXY SPORTS NETWORK LLC` (`100% bootstrapped`, `$0 raised`, `0% dilution`)
- **Financing Rules Check:** `{'rules_checked': ['zero_loans', 'zero_equity_dilution', 'clock_protection', 'fee_trap_guard'], 'all_rules_respected': True, 'violations': []}`

## 1. Critical Findings Requiring Founder Action (Immediate)

1. **Windows MCP Hook Blocker (BLOCKS ALL 21 MCP SERVERS):**
   - Hook file `C:\Users\Garrett\.gemini\config\plugins\soc\hooks.json` (`jsonhook__soc-gate_PreToolUse_0_0`) runs POSIX `_in=$(cat)` under Windows `cmd.exe`, failing with exit 255 (`'_in' is not recognized`) on every `call_mcp_tool` invocation.
2. **Vercel Production Security & Missing Grant Keys (`pick-pilot-s-projects/sports-web`, 168 env vars):**
   - `TOGETHER_API_KEY` is stored UNENCRYPTED in Preview and Production -> rotate & re-encrypt.
   - `NEXT_PUBLIC_POSTHOG_KEY` is MISSING in Vercel Production despite `$50,000` PostHog grant live & key present locally.
   - `RESEND_API_KEY`, `CLOUDFLARE_R2_BUCKET`, `CLOUDFLARE_API_TOKEN`, `ELEVENLABS_API_KEY` are MISSING in Vercel Production.
   - Local `C:\Users\Garrett\Sports\.env.local` has a stale Neon `neondb_owner` password vs Vercel Production -> refresh via `vercel env pull` when needed.
3. **Skills Registry Overlap & Drift:** `1741` total `SKILL.md` manifests (`1427` unique, `208` duplicated names across registries). `.claude/skills` differs between main repo (`17`) and worktree (`19`): extra `['neon', 'neon-postgres']`.

## 2. Imminent Credit Deadlines, Expirations & Cost Guards

| Date | Days | Program / Gate | Type | Action / Detail |
|---|---:|---|---|---|
| 2026-11-26 | 1 | Scaleway Startup Program | SUBMITTED | 21-day decision window (EUR 1k-36k tiered) |
| 2026-11-27 | 2 | Pinecone Standard Trial ($300) | EXPIRING_CREDIT | 21-day $300 trial credit expires; verify Pinecone for Startups decision |
| 2026-11-28 | 3 | Coach K Legacy Grant ($1,000) | DECISION_WATCH | Winner announced 7:30 PM EST |
| 2026-11-30 | 5 | EDDIE Awards 2027 ($10,000) | SUBMITTED_CUTOFF | Techpreneur entry cutoff (judged Jan 2027) |
| 2026-11-30 | 5 | Fish Audio s2.1-pro-free TTS | EXPIRING_FREE_LANE | Free gse-nova-s21 TTS tier expires |
| 2026-11-30 | 5 | Shophand Round 2 ($5,000) & Freed Fellowship ($3,000) | HARD_DEADLINE | Shophand needs founder social follows; Freed needs $19 fee decision |
| 2026-12-01 | 6 | Latitude Prompt Eval (19,997 credits) | QUOTA_RESET | Monthly free quota resets |
| 2026-12-05 | 10 | NVIDIA Inception DLI Course Codes (14 remaining) | EXPIRING_PERK | 14 remaining NVIDIA DLI course codes expire |
| 2026-12-07 | 12 | Anthropic AI for Science ($50k) & Ext Researcher ($1k) | DECISION_WATCH | Monthly review window |
| 2026-12-14 | 19 | Google Skills Pro Subscription Cancel Guard | COST_GUARD | Cancel before renewal charge on 2026-12-14 |
| 2026-12-21 | 26 | Metaculus Market Pulse 26Q4 ($58,500 pool) | HARD_DEADLINE | Blocked on setting account password via Secure Vault |
| 2027-01-06 | 42 | NFL Big Data Bowl 2027 Open Track ($45,000) | SUBMISSION_DEADLINE | Draft scaffolded in research/nfl_big_data_bowl_2027/ |

## 3. Startup Funds, Credits & Grants Portfolio Summary

- **Total Inventoried Programs:** `129`
- **Approved & Live Face Value (incl. AWS $199.94 live credit):** `$55,856.25`
- **GSI 501(c)(3) TechSoup Chain Face Value:** `$488,000.00`

| Bucket | Count | Stated USD |
|---|---:|---:|
| `APPROVED_LIVE` | 10 | $55,656.31 |
| `BLOCKED` | 9 | $81,500.00 |
| `DEAD` | 40 | $15,000.00 |
| `DRAFTED_READY` | 26 | $1,440,000.00 |
| `HELD` | 4 | $65,000.00 |
| `HOLD_CLOCK_PROTECTION` | 2 | $205,000.00 |
| `PARKED_NO_EQUITY` | 3 | $770,000.00 |
| `STORE_PARTNER` | 8 | $0.00 |
| `SUBMITTED` | 26 | $612,000.00 |
| `VC_GATED_INELIGIBLE_BOOTSTRAPPED` | 1 | $0.00 |

## 4. Skills, CLIs & MCP Connectors Inventory

- **Installed CLIs (15/27):** `aws, gcloud, vercel, gh, stripe, docker, katana, uv, hermes, node, python, pnpm, cloudflared, tailscale, qodo`
- **Missing CLIs (12):** `wrangler, railway, supabase, ollama, nvidia-smi, psql, duckdb, bun, flyctl, modal, ngrok, coderabbit`
- **Active Session MCP Servers:** `31` | **Total Schema Dirs:** `51` | **Dormant High-Value:** `cloudflare_cloudflare, vercel-plugin_vercel, mongodb-atlas_mongodb-atlas, kaggle-mcp, alphaxiv, omniroute, postman_postman, zapier_zapier, virustotal_virustotal, semrush_mcp, pandadoc_pandadoc, cloudrun`

| Skill Registry | Exists | SKILL.md Count | Unique Names |
|---|---|---:|---:|
| `agents_skills` | True | 345 | 341 |
| `gemini_skills` | True | 186 | 186 |
| `gemini_plugins` | True | 1167 | 1042 |
| `main_claude_skills` | True | 17 | 17 |
| `worktree_claude_skills` | True | 19 | 19 |
| `hermes_root` | True | 7 | 7 |

## 5. Clouds, Databases & Partner Storefronts Snapshot

- **AWS (`034220092205`):** `$199.94` credits (exp `2027-05-10`), monthly budget `$0.069 / $20.00`, `0` S3 buckets, SCP blocks `lambda:ListFunctions`.
- **GCP (`galaxysportsedge` / `401722503155`):** `$118.33` credits active, Case `00318218` resubmitted Nov 20, cancel `Google Skills Pro` by `2026-12-14`.
- **Neon PG17:** `ep-summer-moon-apv5ccys-pooler.c-7.us-east-1.aws.neon.tech` (`neondb`), Prod updated in Vercel; local `.env.local` needs refresh.
- **Env Key Hygiene Audit Scope:** `26` tracked keys across 4 `.env*` files (zero secret values logged).

| Partner / Storefront | Status | Commercial Terms / Notes |
|---|---|---|
| Own Storefront (/packages + /fantasy/dfs) | `LIVE` | Stripe + Paywall |
| Whop Storefront (biz_jzvuDvevsatKWi) | `LIVE` | 3 recurring ($39/$79/$149) + 9 packs; 30%/40% affiliates |
| CapperTek | `LIVE` | 1-Day $39 / 7-Day $49, 0% commission |
| Impact.com Publisher (8111208) | `ACTIVE` | Affiliate network |
| OddsJam Affiliate | `ACTIVE` | 50% lifetime rev-share (ref=zwniodg) |
| Dabble Affiliate | `CREATED` | GalaxySportsEdge partner |
| Betr Partner | `SUBMITTED` | Application pending |
| PrizePicks Partner | `SUBMITTED` | Application pending |
