# GCP Gemini Agent Platform + Autonomy Kernel Reference Architecture (2026-11-26)

## 1. Executive Topology & Sovereign Boundaries (`us-central1` `galaxysportsedge`)

This architecture binds the deterministic Galaxy Sports Edge (GSE) Autonomy Kernel (`apps/web/lib/autonomy/operating-kernel.ts` and `execute-autonomy-cycle.ts`) to Google Cloud's **Gemini platform** (`reasoningEngines`, **Agent Gateway**, **Agent Connectivity Template**, **Agent Registry**, **Unified Access Policy V2**, and fail-closed **Model Armor**) in `us-central1` using credited GCP `galaxysportsedge` capacity (`$110.47` + `$70.70/mo` GEAR credits) with zero live mutations until explicit founder approval.

```mermaid
graph TD
    subgraph Vercel_Control_Plane ["Vercel Control Plane (Deterministic Autonomy Kernel)"]
        Planner["planAutonomyCycle() (0 LLM, Pure)<br/>operating-kernel.ts"]
        Executor["executeAutonomyCycle()<br/>autonomousSafe && !requiresOwner<br/>Neon Sleep Guard (02:30-06:30 CT)"]
        Planner --> Executor
    end

    subgraph GCP_GalaxySportsEdge ["GCP Project: galaxysportsedge (us-central1)"]
        RE["Agent Runtime (reasoningEngines)<br/>identityType: AGENT_IDENTITY (SPIFFE)<br/>GOOGLE_GENAI_API_TRANSPORT: rest"]
        AGW["Agent Gateway (240.0.0.2:443)<br/>Dual Registry: global + us-central1<br/>IAP V2 REQUEST_AUTHZ + Model Armor CONTENT_AUTHZ"]
        ACT["Agent Connectivity Template (ACT)<br/>vpcEgress: ALL_TRAFFIC<br/>additionalRoots: PUBLICLY_TRUSTED_ROOTS"]
        PSCI["PSC-I Subnet 10.20.1.0/26 (PRIVATE + PGA)<br/>Cloud NAT: ENDPOINT_TYPE_VM,ENDPOINT_TYPE_SWG"]
        ILB["Regional INTERNAL_MANAGED ALB + Serverless NEG<br/>defaultService + wildcard '*' hostRule + IAP/mTLS"]
        MCP["Cloud Run: gse-intelligence-mcp (/mcp)<br/>128 Sovereign Tools (V21-V69, JSONRPC)"]
    end

    RE -->|"100% Egress via VIP 240.0.0.2:443"| AGW
    AGW --> ACT --> PSCI
    PSCI -->|"Private Cloud DNS: mcp.internal.galaxysportsedge.com"| ILB --> MCP
    Planner -.->|"Owner-Only Drift & MCP Budget Probes"| AGW
```

### Non-Negotiable GSE Doctrines Enforced Across All Planes
1. **Zero Public Gate Mutation**: `LIVE_BOARD`, `PUBLISH_LEDGER`, `PUBLIC_PICKS`, and `PERFORMANCE_STATS` are pinned to `"false"` in `infra/gcp-agent-platform/reasoning-engine-spec.json` and blocked in `guard_adk_tool_invocation()`.
2. **GSE vs GSI Ring-Fence (`AGENTS.md` Rule 7)**: Clinical `21 CFR 866.5830(b)(2)` TBI workflows stay isolated in `Beexly/gse-gsi`; `normalize_and_verify_prompt_fail_closed()` short-circuits clinical copy on consumer GSE surfaces, even across nested Base64 or `0x`-hex encodings (`max_depth = 3`).
3. **Neon Sleep Window (`02:30-06:30 America/Chicago` / `08:30-12:30 UTC`)**: Enforced across three independent layers: (a) HTTP cron route `autonomy-cycle/route.ts`, (b) actuator `executeAutonomyCycle()` (`skipped_sleep_window`), and (c) ADK `guard_adk_tool_invocation()` + exclusion of `neon`/`postgres` from ambient `.mcp.json` autoload.
4. **Zero-Waste Cost Doctrine**: Tier-1 UAP Policy V2 explicitly denies unapproved external paid LLM hosts (`api.openai.com`, `api.anthropic.com`, `api.cohere.ai`), keeping workhorse workloads on free/credited Gemini and local vectorized Python/NumPy kernels.

---

## 2. Canonical Gemini Agent Platform Invariants (`infra/gcp-agent-platform/`)

| Artifact | Architectural Invariants Enforced |
| :--- | :--- |
| `act-all-traffic.yaml` | `vpcEgress: ALL_TRAFFIC`, `/26` `PRIVATE` PSC-I subnet `10.20.1.0/26` (avoids reserved `10.0.0.0/24..10.0.2.0/24`), Private Google Access enabled, `tlsConfig.additionalRoots: PUBLICLY_TRUSTED_ROOTS` so WebPKI roots for `aiplatform.googleapis.com` are preserved. |
| `agent-gateway.yaml` | `governedAccessPath: AGENT_TO_ANYWHERE`; obeys the Dual-Registry Cap (`2` registries max: `locations/global` + `locations/us-central1` using numeric `PROJECT_NUMBER`; zero `us`/`eu` multi-region entries). |
| `authz-extensions-and-policies.yaml` | Omits `loadBalancingScheme` and `iamEnforcementMode` on `AgentGateway`; `2 <= 4` `CUSTOM` policies (`REQUEST_AUTHZ` via `iap.googleapis.com` `iapPolicyVersion: "V2"` + `CONTENT_AUTHZ` via regional `modelarmor.us-central1.rep.googleapis.com:443` referencing `us-central1` template `ignorePartialInvocationFailures = false`); strips trailing dots; excludes `application/grpc` in `when` CEL. |
| `uap-policy-v2-rules.json` | Uses exact permission FQDN `"iap.googleapis.com/resources.egressViaIAP"` (never `"egress.connect"`); allows startup mTLS telemetry; includes both `mcp_server.method == 'tools'` null-deref guard and `mcp_server.tool.name == ''` discovery guard; enforces exact path + query boundary normalization on PrizePicks, Underdog v2, ESPN, OpenAlex, and alphaXiv. |
| `reasoning-engine-spec.json` | `identityType: "AGENT_IDENTITY"`, `GOOGLE_GENAI_API_TRANSPORT: "rest"` (prevents gRPC bypass of JSON `CONTENT_AUTHZ`), `ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS: "false"`. |
| `cloud-run-mcp-spoke-and-bootstrap.sh` | Defaults strictly to `APPLY_MODE="false"` (`[DRY-RUN]`); configures Cloud NAT with `--endpoint-types=ENDPOINT_TYPE_VM,ENDPOINT_TYPE_SWG`; registers consolidated 20-interface `googleapis` service + `JSONRPC` `/mcp` `gse-intelligence-mcp` spoke. |

---

## 3. 51+4 MCP Connector Governance & Prompt-Token Partitioning

Reconciling the attached 51-server directory (`mcp.json`, `vscode-mcp.json`, `claude-desktop-config.json`, `mcp_setup_guide.md`) with GSE's sovereign connectors in `data/ops/mcp_51_connector_governance_manifest_2026.json` (`55` unique connectors):

- **Unpartitioned Schema Cost**: `21,060` upfront prompt tokens/turn across all `55` connectors.
- **Active Workspace Core (`.mcp.json`, `8/12` budget)**: `gse-intelligence-mcp` (`128` tools over stdio), `github`, `context7`, `vercel`, `sentry`, `posthog`, `openalex`, and `cloudflare` -> **`3,920` tokens/turn (`17,140` tokens saved/turn, `-81.39%` reduction)**.
- **Sleep-Window & Safety Isolation**: `neon` and `postgres` are classified `RESTRICTED_READONLY_SLEEP_GUARDED` and kept out of `.mcp.json` autoload; `apple-notes` (`macos_only_applescript`) and unprovisioned paid SaaS connectors remain `DEFAULT_DENY_UNPROVISIONED`.
- **Autonomy Kernel Wire-In**: `probeStorefrontAndCloudHealth()` and `planAutonomyCycle()` deterministically route `REVIEW_AGENT_PLATFORM_GOVERNANCE_DRIFT` (`P1`, `requiresOwner: true`, `autonomousSafe: false`) and `TRIM_MCP_CONNECTOR_TOKEN_BLOAT` (`P2`, `requiresOwner: true`, `autonomousSafe: false` whenever `activeMcpConnectorCount > 12`) strictly to `ownerQueue`.

---

## 4. Post-Deployment Verification & Cloud Audit Log Checklist (When Approved)

1. Verify Policy V2 evaluations in Cloud Audit Logs:
   `resource.type="audited_resource" AND resource.labels.service="iap.googleapis.com" AND protoPayload.metadata.iapPolicyVersion="V2"`
2. Verify `act-${TEMPLATE_ID}` `addressGroup` grants `roles/compute.networkUser` to `service-${PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com` and `.registryResource` UUID grants `roles/iap.egressor` (never friendly service name or `roles/iap.tunnelResourceAccessor`).
3. On Day-2 teardown of `ReasoningEngine` instances with active sessions, always pass `?force=true` (`DELETE .../reasoningEngines/${RE_ID}?force=true`) and poll the LRO to completion before detaching `AgentGateway` or `AgentConnectivityTemplate`.
