# Workflow and Harness migration audit (2026-11-27)

## Scope and Harness MCP status

Per the [Harness AGENTS rule](file:///C:/Users/Garrett/.gemini/config/plugins/harness-antigravity/rules/AGENTS.md), I checked the registered MCP servers in this session before proposing or calling any Harness operation. The `harness-antigravity-harness` server is not loaded in `<mcp_servers>`, so no live account, organization, or project scope could be queried, no live Harness API calls were made, and no Claude-only hook was installed into Antigravity.

## Repository GitHub Actions inventory (17 workflows)

Every workflow under `.github/workflows` currently keeps cron triggers paused to respect the 3,000-minute cap on the private `Beexly/Sports` repository while local Windows Task Scheduler (`scripts/ops/register_gameday_cadence_tasks.ps1`) and manual `workflow_dispatch` drive gameday checks.

| Workflow file | Workflow name | Scheduled crons | Primary role |
|---|---|---|---|
| `ci.yml` | CI | None | TypeScript typecheck, ESLint, Vitest, trust gate |
| `codeql.yml` | CodeQL | Paused | Static security scanning |
| `daily-smoke.yml` | Daily Smoke Test | Paused | Synthetic route smoke check |
| `epistemic_gate.yml` | Epistemic Calibration & Sanity Gate | None | Calibration regression check |
| `external-cron.yml` | External Cron (Galaxy Sports Edge) | Paused | External trigger bridge |
| `external-watchdog.yml` | External Watchdog (Galaxy Sports Edge) | Paused | Cron liveness monitor |
| `fable-evidence.yml` | FABLE Evidence | None | Research claim evidence check |
| `gse-connected-5stage-gameday-orchestrator.yml` | GSE Connected 5-Stage Gameday & Overnight Orchestrator | Paused (`workflow_dispatch` active) | Week 12+ 7-gate pipeline, 2H simulator, 14-invariant pre-game gate |
| `gse-nightly-self-learning.yml` | GSE Nightly Self-Learning Loop & Challenger Gate | Paused | Nightly OOS evaluation |
| `gse-security-and-dns-guard.yml` | GSE Defensive Audit & DNS Guardrail | Paused | Security and DNS check |
| `gse-site-wide-autonomous-fabric.yml` | GSE Site-Wide Autonomous Fabric | Paused | Site-wide link and surface check |
| `gsi-frontier-bounds.yml` | GSI Frontier Bounds & Hardware Telemetry Verification | None | GSI bounds CI |
| `gsi-matrix-ci.yml` | GSI Conformal-OT Matrix CI | None | Matrix conformance check |
| `neon_workflow.yml` | Create/Delete Branch for Pull Request | None | Neon preview DB branching |
| `nova-convergence-inventory.yml` | NOVA convergence inventory | None | NOVA asset convergence check |
| `python-tests.yml` | Python tests (`gse-ml-service` + root spine) | None | Pytest suites for `gse-ml-service`, `intel-plus`, Rules 103-105, SEO audit |
| `weekly-comparison.yml` | Weekly Shadow vs Live Comparison | Paused | Weekly shadow ledger diff |

## Migration steps applied in this commit

1. Updated `gse-connected-5stage-gameday-orchestrator.yml` from Week 11 / 10-invariant references to dynamic Week 12+ inputs and the 14-invariant pre-game gate (`run_pregame_consistency_gate.py`).
2. Expanded `python-tests.yml` with a separate `root-intelligence-tests` job while keeping the `gse-ml-service` `--no-deps` lock isolated in its own job.
3. Left all scheduled crons paused on `Beexly/Sports` so Windows cadence (`register_gameday_cadence_tasks.ps1`) remains the single active gameday trigger until Harness or GitHub Action quotas are explicitly provisioned.
