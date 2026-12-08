# Reddit 90-Day Stack-Expansion Sweep Verification and Wiring (Sep 8 - Dec 7, 2026)

**Verification Date:** `2026-12-08 UTC`
**Doctrine Alignment:** `INGEST-AND-LEARN` + `WIRE-FIRST` (`research -> wire -> weight -> calibrate -> test -> polish`), Standing Core Doctrines #1, #3, #5, #6, #7
**Archive Tool & Window:** Arctic Shift API (`epoch 1788825600..1796687999`, Sep 8 00:00 UTC - Dec 7 23:59 UTC)

---

## 1. Corpus Completeness & Archive Count Verification

- **Part A (10 Subreddits):** `59,766` captured posts with `20/20` mid-window archive slice checks matching (`0` diff).
- **Part B (Keyword Scan + Archive Targeted Queries):** `5,621` sweep-1 + `59,766` Part A = `65,387` scanned posts plus `2` `r/meteorology` WeatherNext hits = `65,389` total seen-index IDs.
- **Verified Part A Subreddit Breakdown (verbatim prompt rows):**
  - `r/ClaudeAI`: `1,321,054` subscribers | `29,729` captured | `148` `[deleted]`-author | slices `648=648`, `695=695`
  - `r/opensource`: `403,606` subscribers | `9,364` captured | `118` `[deleted]`-author | slices `179=179`, `220=220`
  - `r/LocalLLaMA`: `887,128` subscribers | `8,652` captured | `45` `[deleted]`-author | slices `135=135`, `170=170`
  - `r/selfhosted`: `875,198` subscribers | `6,850` captured | `38` `[deleted]`-author | slices `167=167`, `136=136`
  - `r/aws`: `400,162` subscribers | `1,914` captured | `6` `[deleted]`-author | slices `26=26`, `36=36`
  - `r/netsec`: `579,010` subscribers | `852` captured | `6` `[deleted]`-author | slices `14=14`, `24=24`
  - `r/OSINT`: `256,793` subscribers | `763` captured | `7` `[deleted]`-author | slices `14=14`, `18=18`
  - `r/reverseengineering`: `186,917` subscribers | `685` captured | `5` `[deleted]`-author | slices `10=10`, `19=19`
  - `r/googlecloud`: `101,384` subscribers | `649` captured | `2` `[deleted]`-author | slices `13=13`, `12=12`
  - `r/PostgreSQL`: `90,776` subscribers | `308` captured | `3` `[deleted]`-author | slices `1=1`, `5=5` (sums cleanly: `59,458 + 308 = 59,766`)

---

## 2. Live `gh api` Repository Verification (`7/7` D1-D9 GitHub Targets)

| Dossier | Repository | Stars | License | Language | Created (UTC) | Pushed (UTC) | Disposition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | `pezhik/skilltotal` | 16 | `Apache-2.0` | Python | `2026-06-07T12:56:16Z` | `2026-12-07T22:06:06Z` | Wired (`AST02`/`AST03` capability taxonomy) |
| D2 | `Breaktroughf1/lockward` | 7 | `Apache-2.0` | Go | `2026-11-23T17:19:24Z` | `2026-12-07T11:47:48Z` | Wired (`CycloneDX-AI-BOM-GSE-Lockward` BOM pins) |
| D3 | `gaussian-labs/piton` | 4 | `MIT` | Python | `2026-09-03T19:25:51Z` | `2026-12-06T23:56:09Z` | Wired (4-class config firewall + 9-repo scan) |
| D4 | `m4xkushnir/honeyrun` | 1 | `MIT` | Python | `2026-11-03T17:35:21Z` | `2026-11-05T13:17:34Z` | Wired (`gse_canary_<slot>_<16hex>` tripwires) |
| D7 | `ARPSyndicate/vedas-signatures` | 46 | `MIT` | Python | `2025-12-22T16:28:46Z` | `2026-12-08T09:20:19Z` | `UNTESTED - QUEUED FOR EVALUATION` (learn-only) |
| D8 | `crissyfield/super-trouper` | 72 | `MIT` | Go | `2026-09-01T14:47:56Z` | `2026-11-18T09:48:35Z` | `UNTESTED - QUEUED FOR EVALUATION` (learn-only) |
| D9 | `damien220/kompyla` | 1 | `MIT` | Python | `2026-05-02T17:55:10Z` | `2026-09-24T17:19:15Z` | Wired (`compile_and_lint_research_corpus`) |

---

## 3. Executed Outcomes Across `D1..D12`

1. **D1 / D2 / D3 / D11 (Agent Supply-Chain Firewall & BOM):** Implemented [agent-supply-chain-and-mcp-audit.mjs](file:///home/antigravity/Beexly/Sports/scripts/guardrails/agent-supply-chain-and-mcp-audit.mjs) + [agent-supply-chain-and-mcp-audit.test.mjs](file:///home/antigravity/Beexly/Sports/scripts/guardrails/agent-supply-chain-and-mcp-audit.test.mjs) + pinned BOM [agent_supply_chain_lockward_bom_2026_12_08.json](file:///home/antigravity/Beexly/Sports/data/ops/agent_supply_chain_lockward_bom_2026_12_08.json), registered in [run-all.mjs](file:///home/antigravity/Beexly/Sports/scripts/guardrails/run-all.mjs). Self-scanned all `9` mounted `Beexly/*` git repos with `0` HIGH/CRITICAL findings.
2. **D4 / D5 / D6 / D9 / D10 / D11 (Python Hardening & Kompyla Linter):** Implemented [reddit_90d_agent_security_billing_and_kompyla_engine.py](file:///home/antigravity/Beexly/Sports/intelligence/ops/reddit_90d_agent_security_billing_and_kompyla_engine.py) and wired deterministic Layer-4 pre-sim smoke assertions into [verify_and_wire_all_layers_before_sim.py](file:///home/antigravity/Beexly/Sports/scripts/ops/verify_and_wire_all_layers_before_sim.py). Kept all D6/D11 research strictly isolated from public consumer pages (`AGENTS.md` Doctrine #7).
3. **D10 (GCP `galaxysportsedge` Gemini/Vertex Billing Guard):** Added [bigquery_hourly_api_spend_and_vertex_anomaly.sql](file:///home/antigravity/Beexly/Sports/infra/gcp/billing-guard/bigquery_hourly_api_spend_and_vertex_anomaly.sql), [enforce-gcp-key-and-budget-killswitch.sh](file:///home/antigravity/Beexly/Sports/infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh), and updated [CLOUD_CREDIT_LAUNCH_MAP.md](file:///home/antigravity/Beexly/Sports/docs/ops/CLOUD_CREDIT_LAUNCH_MAP.md).
4. **D12 (PRISM Role Allowlist Sync & `r/meteorology` Signal Disposition):** Synchronized `query_bib35_bibliography` and `query_bib122_bibliography` across [code-mode-gateway.ts](file:///home/antigravity/Beexly/Sports/packages/mcp-equations-server/src/code-mode-gateway.ts) and [mcp_v70_code_mode_epistemic_gateway.py](file:///home/antigravity/Beexly/Sports/intelligence/mcp/mcp_v70_code_mode_epistemic_gateway.py).

---

## 4. Inventory Triage (`19` Secondary Items) & `5` Known Gaps

- **Policy Fact Adopted (`inv_01`):** `gcp-free-trial-excludes-gemini` (`1xswrho`, `ADOPTED_POLICY_FACT`, `production_weight: 0.0`).
- **Context Parked (`inv_02`):** `DiceBot` (`CONTEXT_ONLY_PARKED` per Dec 3 disposition, `production_weight: 0.0`).
- **Queued Untested (`inv_03..inv_19`, 17 items):** Defaulted cleanly to `UNTESTED - QUEUED FOR EVALUATION` with `production_weight: 0.0` and `redistribution: "LEARN_AND_REASON_ONLY"` in [reddit_90d_stack_expansion_verified_receipt.json](file:///home/antigravity/Beexly/Sports/docs/data-sources/research/2026-12-08/reddit_90d_stack_expansion_verified_receipt.json) and [reddit_90d_stack_expansion_2026_12_08.jsonl](file:///home/antigravity/Beexly/Sports/brain/feeds/2026-12-08/reddit_90d_stack_expansion_2026_12_08.jsonl).
- **5 Documented Gaps & Closures:**
  1. `GAP-01`: PRISM role allowlist omitted `query_bib122_bibliography` -> Closed via TS & Python PRISM sync.
  2. `GAP-02`: Lack of continuous CycloneDX-style AI-BOM pinning on `.mcp.json` / `.claude/settings.json` / `CORE_17` skills -> Closed via `agent-supply-chain-and-mcp-audit.mjs` + `run-all.mjs` CI gate.
  3. `GAP-03`: 10-hour GCP budget-alert notification lag and client-exposed `NEXT_PUBLIC_`/`VITE_` AI key risk -> Closed in code & SQL/shell guardrails; live `gcloud --apply` requires operator project auth.
  4. `GAP-04`: Legacy pre-`2026-12-08` Windows `file://` links inside older archive files -> Separated diagnostically into `legacy_windows_links` while strictly failing `active_recent_broken_links` from `2026-12-08` forward.
  5. `GAP-05`: Individual post IDs for `inv_03..inv_19` beyond compacted context -> Marked explicitly as compacted residual provenance (`0.0` weight, learn-only) without fabricating IDs (`r/PostgreSQL` Part A row restored verbatim from sweep capture).

---

## 5. Live Workstation, GCP & Nuclei Verification Addendum (2026-12-08)

- **Host Config Remediation (`D3`, `D1`, VERIFIED)**: Repo `.claude/settings.json`, `.mcp.json`, and `.zed/settings.json` passed with `0` HIGH/CRITICAL findings. Audited host workstation files and remediated `8` HIGH/CRITICAL rules in user global `~/.claude/settings.local.json` (`printenv DATABASE_URL`, `printenv DIRECT_URL`, `Bash(node *)`, `PowerShell(git *)`, one-off `curl` allows) plus pinned `3` Hermes MCP entries in `~/.hermes/config.yaml` (`chrome-devtools-mcp@1.15.0`, `@playwright/mcp@0.0.86`, `arxiv-mcp-server==0.8.2`). Post-fix workstation+repo audit across all `8` files returned `0` HIGH/CRITICAL findings.
- **Live GCP Key & Billing Audit (`galaxysportsedge` / `401722503155`, `D10`, VERIFIED)**: `gcloud services api-keys list` flagged `6` CRITICAL/HIGH issues across `4` active keys (`API key 4` `b06d698f-...` exposing `92` APIs incl. `secretmanager`, `iam`, `cloudaicompanion`, `compute`, `container`, `gmail`, `drive` with zero IP/referrer lock; `Gemini API Key`, `API key 2`, and duplicate `API key 1` all lacking IP/referrer restrictions) plus `117` enabled APIs (`container.googleapis.com` active while `gke_clusters=0`). Queued non-automatable key/billing actions cleanly in `docs/ops/FOUNDER_ONLY_ACTION_LIST.md`.
- **Live Owned-Target Nuclei Self-Audit (`https://www.galaxysportsedge.com`, `D7`, VERIFIED)**: Executed WSL `nuclei v3.11.1` (`nuclei-templates v10.5.3`) across `infra/security/nuclei-gse-self-audit.yaml` (`2` info matches), `10` curated Next.js/Vercel/security-header templates (`4.14s`, `0` Next.js RSC/middleware/cache/env exposures; only `3` expected `info` COEP/CORP/cross-domain notices compatible with Google/Stripe popups), and new `infra/security/nuclei-gse-nextjs-self-audit.yaml` (`856ms`, `5/5` safe checks passing on `/api/health` no-store and non-200 secret/ops probes).
- **Container & Dynamic Tooling Bounds (`D4`, `D8`)**: Docker Desktop Linux pipe (`dockerDesktopLinuxEngine`) was inactive on the Windows host during this run, so `honeyrun` dynamic execution and Frida host attachment (`Super Trouper`) remain deferred inside containment bounds.
- **Portable CI Path Fix (`D9`)**: Fixed `_resolve_file_link` in `intelligence/ops/reddit_90d_agent_security_billing_and_kompyla_engine.py` to skip Windows SMB UNC paths (`//`/`\\`) and map remote checkout `/Beexly/Sports/` link prefixes against active `REPO_ROOT`, resolving GitHub Actions CI run `48051860086` (`test_d9_kompyla_research_corpus_real_and_sandbox`) cleanly across Linux CI and Windows.
