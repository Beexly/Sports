# Founder-Only Action List (Non-Automatable Items Only)

Last Updated: 2026-12-08

Everything AI agents can fix, test, deploy, schedule, and monitor is handled autonomously. This list contains ONLY items that require your personal login, billing dashboard, or human approval.

---

## Priority 1 -- Do This Week (~5-10 Minutes Total)

- [ ] **Lock Down `galaxysportsedge` GCP API Keys & Wire Hard Budget Auto-Disable (D10)**
  - Project `galaxysportsedge` (`401722503155`) currently has `API key 4` (`b06d698f-...`) exposing `92` APIs (`secretmanager`, `iam`, `cloudaicompanion`, `compute`, `gmail`, etc.) with zero IP/referrer restriction, duplicate `aiplatform` keys (`API key 1` `baf0ed1e-...` + `API key 2`), and no IP locks on any of the `4` keys.
  - Restrict or retire `API key 4` and duplicate `API key 1`, add IP (`serverKeyRestrictions`) / domain-referrer (`browserKeyRestrictions`) restrictions on active keys (`infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh`), enable BigQuery Cloud Billing Export (`infra/gcp/billing-guard/bigquery_hourly_api_spend_and_vertex_anomaly.sql`), and attach the `2` existing billing budgets to a Pub/Sub auto-disable Cloud Function (alerts alone lag by hours).
- [ ] **Connect Kiro for Startups Org Billing (AWS Account `034220092205`)**
  - Configure organization billing through AWS IAM Identity Center and cancel any individual paid Kiro seat so your startup credits apply instead of double-billing (credits expire 1 year from issuance).
- [ ] **Confirm No External Bedrock Callers Use Retired Sonnet 4.5**
  - Quick check inside AWS Bedrock / Console (`US-EAST-1`, account `034220092205`) that no personal workflow or external script still calls `anthropic.claude-sonnet-4-5-20250929-v1:0`. (Repo guard is already live on `main`.)

---

## Priority 2 -- Free Data Keys (~5 Minutes, Optional Extra Coverage)

- [ ] **CFBD Free API Key** (`collegefootballdata.com`) -- unlocks college football depth beyond NFL/NBA.
- [ ] **The Odds API Free Key** (`the-odds-api.com`) -- optional backup key for Odds API governor quota headroom.
- [ ] **Reddit PRAW "Script" App** (`reddit.com/prefs/apps`) -- creates a `client_id` + `secret` for authenticated live Reddit scores alongside our working free Arctic Shift and Redlib lanes.

---

## Priority 3 -- Later / Optional (Zero Urgency Today)

- [ ] **Firecrawl Credit Renewal (Automatic Dec 22, 2026)**
  - Current cycle is `-2 / 1,000`; credits reset automatically on Dec 22, 2026. Only act earlier if you want an out-of-cycle top-up.
- [ ] **Hermes Conduit iOS App (Escalation-Only Mobile Supervision)**
  - Install `kaishi00/hermes-conduit` on iPhone + `hermes-conduit-notifier` plugin over Tailscale/LAN if you want phone notifications and tap-to-approve queues (keep desktop computer-control OFF by default).
- [ ] **Paid Data Upgrades (Only After Paying Member Revenue Covers Them)**
  - 1) OpticOdds live/historical push feed -> 2) SportsDatabase `$25/mo` API (after free SDQL bake-off passes) -> 3) BettingPros Plus. *(Note: Karmane Gumroad full table is no longer needed -- free in-house `14,852`-row nflverse parity table supersedes it; StatMuse is ToS Section 9 commercial-barred regardless of price.)*
- [ ] **Dec 8 Close-Out Explicit Security / Repo Approval Gates (`G8`-`G14`, Pending Your Go-Ahead)**
  - `G9`/`G10`: Approve cloning/running `monomem`, `hermes-genui`, `adebench`, `agent-cost-bench`, `MirrorDimensions` (requires `>= 16 GB` RAM host `G12`), and a vetted `Agent-Reach` installer after runtime execution-risk notice.
  - `G11`: Approve staged `Airlock D5a` live wiring on 1 agent after sandbox `576` suite + `6/6` payload proof.
  - `G13`: Confirm D13 checklist host decisions (`1b` local Ollama/vLLM runtime choice, `2a` non-root runtime, `4` honeyrun canary token placement, and `0.0.0.0:8899` scratch listener).
  - `G14`: Stathead free-month signup test (3-query protocol) + `G8` capped OpenRouter key if running `agent-cost-bench` live instead of zero-cost fixture salvage.

---

## Already Handled Autonomously (Do NOT Spend Time On)

- Fixed `apps/web/__tests__/picks-mobile-tap-targets.test.ts` (`TrackedCheckoutLink` selector) and resolved `workers/twitter-bot` draft-only guardrail failure for `/api/cron/bot-outbox`.
- Shipped Pinnacle `+4.0%` drift quarantine (`QUARANTINE_PINNACLE_DRIFT`) in `scripts/ops/gse_sniper_card.py` and W9-W13 + Dec 7 MNF hard guardrails (`<= 2-leg` core cap, contradictory script combo block, post-surgery snap-cap block) in `intelligence/gates/learning_loop_w9_w13_guardrails.py` and `scripts/ops/dfs_stochastic_milp_optimizer.py`.
- Shipped free 32-team Layer 4/5 situational computer (`intelligence/situational/layer4_5_situational_features.py`) and 2026 market-relative audit (`scripts/ops/build_layer4_5_situational_table.py`).
- Added `/waitlist` lead-capture link inside paused Door-2 Single-Slate cards and created fail-closed `POST /api/cron/bot-outbox`.
- Repaired local Hermes cost/reliability sentinel (`all_ok=True`), pruned `18` dead cron jobs (`31 -> 13` active), pointed pregame automation at live `origin/main` worktree, and updated GCP Cloud Run container image & job revisions.
- **Verified 34 BibTeX + Master Data Compendium**: Verified all `34` BibTeX arXiv PDFs (`retracted=0`) plus `galaxy-sports-edge-2026` Master Data Compendium, emitted trainer-ready Mind feed (`brain/feeds/2026-12-08/bib35_arxiv_and_compendium_2026_12_08.jsonl`), fixed mismatched `2609-07617v1-score-model.ts`, registered all `35` sources in `@sports/mcp-equations-server`, and wired `2401.14483v4`, `2602.09982v1`, `2503.21790v1`, `2505.22332v2`, `2112.07002v1`, and `2604.13796v1` into `gse_sniper_card.py`, `dfs_stochastic_milp_optimizer.py`, and `verify_and_wire_all_layers_before_sim.py`.
- **Hardened Agent Configs, GCP Audit, & Expansion Triage (`2026-12-08`)**: Audited repo + workstation configs (`0` HIGH/CRITICAL in repo; removed `8` secret-print/wildcard/curl rules in `~/.claude/settings.local.json` and pinned `3` Hermes MCP packages), pinned D1/D2 CycloneDX-AI-Lite BOM (`data/ops/agent_supply_chain_lockward_bom_2026_12_08.json` + `scripts/guardrails/agent-supply-chain-and-mcp-audit.mjs`), audited `galaxysportsedge` API keys/billing (`infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh`), ran owned-target Next.js/Vercel Nuclei scans against `https://www.galaxysportsedge.com` (`0` exposures; added `infra/security/nuclei-gse-nextjs-self-audit.yaml`), compiled D1-D11 guards (`intelligence/ops/reddit_90d_agent_security_billing_and_kompyla_engine.py`), and documented live findings in `docs/data-sources/research/2026-12-08/REDDIT-90D-STACK-EXPANSION-SWEEP-VERIFICATION-AND-WIRING.md`.
- **Operationalized Dec 8 Execution Close-Out WS1-WS5 (`2026-12-08`)**: Excluded `statmuse` (ToS Section 9 commercial ban) and registered `karmane-nfl-situational` (`CC-BY-4.0`), `sportsdatabase-sdql`, `killersports-sdql` (`$24/$49/$99/mo`), and `bet-labs` (`$24.99/mo`) plus `clubelo` Nov 3 2026 CSV-active update across all 3 TS source registries; built free `14,852`-row in-house Karmane parity table (`0.0` identity error), `23`-crew NFL ref baseline, and `11,080`-game NBA lake rest splits in `layer4_5_situational_features.py`; wired WS1 recon (`www`, `c<=3`), sandbox Airlock D5a (`6/6` payloads), fail-closed `hermes-genui` zero-drift scorecard gate, and D13 defense posture guards in `intelligence/ops/execution_closeout_2026_12_08_guards.py` + `verify_and_wire_all_layers_before_sim.py`.
