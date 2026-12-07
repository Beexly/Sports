# Constraints

Last reviewed: 2026-12-07

## Floor (always enforced, no setup required)

- Zero new suppression comments (`@ts-ignore`, `eslint-disable`, `# noqa`, `# type: ignore`) to pass a failing check
- Zero unimplemented stubs (`throw new Error("Not implemented")`, empty `catch {}`, `pass` placeholders) on changed paths
- Zero skipped or deleted tests (`it.skip`, `@pytest.mark.skip`) without explicit reason in commit
- Zero secrets committed (`scripts/guardrails/secret-scan.mjs --all`)
- Zero edits to sacred files (`data/nflverse/pbp_2026_w1_w10.parquet`, `data/nflverse/pbp_2026_w1_w11.parquet`, `brain/mind.jsonl`) or public feature flags (`LIVE_BOARD`, `PUBLISH_LEDGER`, `PUBLIC_PICKS_ENABLED`, `PERFORMANCE_STATS`, `CALIBRATION_ADJUSTMENTS_ENABLED`, `MODEL_VERSION`)
- Pure 7-bit ASCII (zero em-dashes, zero curly quotes, zero banned tout hype phrases) on public copy and operational docs

## Enforced with numbers

| Dimension | Rule | Checked by | Runs at |
|---|---|---|---|
| Types (TS monorepo) | Zero TypeScript errors across all workspaces | `npm run typecheck` | task end, CI |
| Repo Guardrails | 42/42 repository safety & copy guards pass | `npm run guardrails` | pre-push, CI |
| Skill Integrity | Zero stale ledger/path/parity defects in `.claude/skills` and `.agents/skills` | `node scripts/guardrails/verify-skills-integrity.mjs` | every skill edit, CI |
| Brand & Em-Dash Safety | Zero brand/hype/em-dash violations in web UI (`5386` assertions) | `npm run lint:brand` | web UI edits |
| Agent & DSPy Eval | `53/53` agent evals and DSPy/GEPA `gse_metric` pass | `npm run agent:eval && npm run dspy:gse` | skill/router edits |
| Security (Secrets) | Zero leaked secrets across tracked files | `node scripts/guardrails/secret-scan.mjs --all` | pre-commit, CI |
| Security (Deps - external) | Zero unmitigated critical/high CVEs / OSV drift | `node scripts/guardrails/dependency-audit.mjs && node scripts/ops/osv-polyglot-audit.mjs --offline-manifest-check` | pre-push, CI |
| Calibration Integrity | Zero leaked holdout or unauthorized `MODEL_VERSION` bump | `npm run guard:model-freeze && npm run calibration:offline` | model edits |
| Ledger & Contracts | `35` eval contracts valid; agent ledger reconciled | `npm run evals:contracts && npm run check:ledger` | task end |
| Production Build | Clean `apps/web` Next.js production bundle (`312` routes) | `npm --workspace=apps/web run build` | pre-push, Vercel |

## Measured, not yet hard-capped

| Metric | Measured baseline (2026-12-07) | Direction |
|---|---|---|
| `/` First Load JS | 363 kB (`87.7 kB` shared) | must not grow unexpectedly |
| `/rewards` First Load JS | 453 kB | reduce when client bundle touched |
| Installed skill index parse errors | 0 (`175` unique on-disk skills) | must stay 0 |

## Exceptions

| ID | Rule | Path | Reason | Owner | Expires |
|---|---|---|---|---|---|
| E1 | Static JS/TS suppressions in legacy pre-2026-11 modules | `intelligence/**`, pre-existing `apps/web/**` | Tracked incrementally; zero new suppressions allowed | @beexly | 2027-03-07 |
