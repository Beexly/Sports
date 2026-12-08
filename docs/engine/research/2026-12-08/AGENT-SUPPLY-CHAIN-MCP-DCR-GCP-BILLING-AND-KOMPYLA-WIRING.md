# Agent Supply-Chain, MCP DCR, GCP Billing Watchdog & Kompyla Corpus Wiring

**Date:** `2026-12-08`
**Boundary:** GSE internal engineering / security & cost hardening only (zero exposure on consumer sportsbook/picks UI per `AGENTS.md` Doctrine #7).

---

## 1. Guardrail & AI-BOM Architecture (`D1`, `D2`, `D3`, `D11`)

- [agent-supply-chain-and-mcp-audit.mjs](file:///home/antigravity/Beexly/Sports/scripts/guardrails/agent-supply-chain-and-mcp-audit.mjs) runs on every `npm run guardrails` invocation via [run-all.mjs](file:///home/antigravity/Beexly/Sports/scripts/guardrails/run-all.mjs).
- Enforces:
  1. `Piton` 4-class settings firewall (`enableAllProjectMcpServers`, blanket `Bash`/`Bash(*)` and `Bash(curl|wget)` allowlist nullifiers, `bypassPermissions` / missing `disableBypassPermissionsMode`, committed `settings.local.json`, and remote shell pipe hooks).
  2. `.mcp.json` version pinning (`@x.y.z` for `npx`) and SSRF/HTTPS enforcement on remote HTTP MCP servers.
  3. `SkillTotal` static capability taxonomy (`49` repo components: network, shell, filesystem, AST02 install exec, AST03 over-privilege).
  4. `Lockward` CycloneDX-style SHA-256 split-hash verification against [agent_supply_chain_lockward_bom_2026_12_08.json](file:///home/antigravity/Beexly/Sports/data/ops/agent_supply_chain_lockward_bom_2026_12_08.json) with CRLF-to-LF normalization.

---

## 2. Python Runtime & Pre-Simulation Layer-4 Checks (`D4`, `D5`, `D6`, `D9`, `D10`, `D11`)

- Module: [reddit_90d_agent_security_billing_and_kompyla_engine.py](file:///home/antigravity/Beexly/Sports/intelligence/ops/reddit_90d_agent_security_billing_and_kompyla_engine.py)
- Pre-simulation Layer-4 gate: [verify_and_wire_all_layers_before_sim.py](file:///home/antigravity/Beexly/Sports/scripts/ops/verify_and_wire_all_layers_before_sim.py) (`reddit_90d_security_billing_kompyla_verified = True`).
- Key invariants:
  - `audit_mcp_oauth_dcr_and_transport_security`: blocks open DCR, unregistered/dangerous redirects, missing per-client consent/CSRF state, session ID reuse or short tokens (`<16` chars), non-loopback DNS rebinding `Host`/`Origin`, and RFC1918/link-local/metadata SSRF URLs (`169.254.169.254`, decimal/hex loopback IP forms).
  - `audit_python_sandbox_ast_and_dunder_escape`: blocks `ast.Match` / `ast.MatchClass`, `__match_args__`, `chr()` string construction gadgets, forbidden dunders (`__subclasses__`, `__globals__`, etc.), and non-allowlisted imports while passing clean numeric code.
  - `generate_and_check_honeyrun_canary_env`: emits secret-scanner-safe `gse_canary_<slot>_<16hex>` synthetic environment tripwires and detects raw, URL-encoded, base64-encoded, and hex-encoded egress leaks.
  - `evaluate_gcp_hourly_billing_and_vertex_refund_anomalies`: flags hourly/daily spend cap breaches, `NEXT_PUBLIC_`/`VITE_` AI key exposure, Vertex HTTP `200` empty-output billing loops, and KV-cache silent refund mismatches.
  - `compile_and_lint_research_corpus`: indexes `docs/*/research/<YYYY-MM-DD>/*.md`, isolates historical Windows workstation links (`legacy_windows_links`) and pre-`2026-12-08` archive links (`legacy_broken_links`), and enforces zero `active_recent_broken_links` + zero non-ASCII bytes on `2026-12-08+` docs.

---

## 3. PRISM Least-Privilege Parity (`D12`) & Billing Kill-Switch (`D10`)

- Synchronized `query_bib35_bibliography` and `query_bib122_bibliography` across TypeScript PRISM [code-mode-gateway.ts](file:///home/antigravity/Beexly/Sports/packages/mcp-equations-server/src/code-mode-gateway.ts) and Python PRISM [mcp_v70_code_mode_epistemic_gateway.py](file:///home/antigravity/Beexly/Sports/intelligence/mcp/mcp_v70_code_mode_epistemic_gateway.py).
- Deployed BigQuery SQL audit [bigquery_hourly_api_spend_and_vertex_anomaly.sql](file:///home/antigravity/Beexly/Sports/infra/gcp/billing-guard/bigquery_hourly_api_spend_and_vertex_anomaly.sql) and fail-closed `--dry-run` default kill-switch script [enforce-gcp-key-and-budget-killswitch.sh](file:///home/antigravity/Beexly/Sports/infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh).
