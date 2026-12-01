@AGENTS.md

Read READ-FIRST.md before any claim.
# Galaxy Sports Edge (GSE) — CLAUDE.md

## System Overview

A production-grade sports picks platform with real data ingestion, deterministic factor-model prediction ranking, subscription paywalls, content generation, and automated job scheduling. Positioning: **We're not AI. We're math you can read.** (rule 8 below; `docs/positioning.md`).

## Tech Stack

- **Hosting**: Vercel (production; merge-to-main auto-deploys; the build runs `scripts/deploy/migrate-if-configured.mjs` fail-closed and `scripts/vercel-skip-build.mjs` as `ignoreCommand`) + Neon (PostgreSQL)
- **Framework**: Next.js 14.2 (App Router only — no `pages/`) + TypeScript 5.9 (strict)
- **ORM**: Prisma 5.22 (`packages/db/prisma`; migrations are the source of truth — see `.claude/rules/prisma.md`)
- **Auth**: NextAuth.js v5 (Auth.js, beta)
- **Payments**: Stripe (subscriptions + webhooks; live keys in production since 2026-07-09)
- **Sports data**: free-first multi-source spine in `apps/web/lib/data-sources/*` (ESPN public, CFB, multi-source scores); The Odds API is optional (`oddsApiRequired: false`)
- **Claude API**: content generation only — never the source of truth for picks
- **Cache**: Redis via `ioredis`, used for the Claude response cache only (there is no job-queue library)
- **Background jobs**: Vercel Cron (`apps/web/vercel.json`, mirrored at the root; 22 schedules → `apps/web/app/api/cron/*` + `/api/ops/daily-truth`)
- **Testing**: Vitest + Testing Library
- **CI/CD**: GitHub Actions (`.github/workflows/ci.yml`; the `guardrails` job runs `scripts/guardrails/run-all.mjs`)

**Not in the stack** — both of these were claimed here for a long time and neither was ever
true. Do not re-add them to the list above without installing them first:

- **No job queue.** `bullmq` is a dependency of no `package.json` and is imported by nothing.
  BullMQ/Redis appear only in code comments, design docs, and the optional self-hosted
  `docker/oracle-vps/` stack — aspiration, not running code. Do not describe the platform as
  queue-backed.
- **No `supertest`.** It is a dependency of no `package.json` and appears in no source file.
  API routes are tested by importing and invoking their handlers directly under Vitest.

## Repository Structure

Workspaces: `apps/*`, `packages/*`, `workers/*` (23 packages). Hot paths first:

```
apps/web/                     — Next.js app: app/ (pages, API routes, cockpit, api/cron/*), components/, lib/
  apps/web/lib/entitlements.ts, lib/api-entitlement.ts   — server-side paywall (rule 3; .claude/rules/api-gating.md)
  apps/web/lib/pricing/pricing-phases.ts                 — pricing ladder single source of truth
  apps/web/lib/scraping/*                                — clearance engine + rights registry (.claude/rules/scraping.md)
  apps/web/lib/compliance-scanner/, lib/positioning-vocab.json — brand/positioning lint (rule 8)
  apps/web/lib/data-sources/*                            — free-first multi-source ingestion spine
  apps/web/lib/claude-api/*                              — Claude API router, numeric guard, response cache
  apps/web/lib/api/no-store.ts                           — jsonNoStore helper (rule 5; .claude/rules/nextjs-caching.md)
packages/db/                  — Prisma schema, migrations (source of truth; one idempotent baseline since 2026-09-02, pre-baseline SQL in prisma/migrations-archive/), client
packages/prediction-engine/   — Deterministic scoring, confidence, ranking; MODEL_VERSION frozen by scripts/guardrails/model-freeze.mjs
packages/data-ingestion/      — Source adapters and normalization
packages/ingestion-pipeline/  — Ingestion orchestration
packages/feature-store/       — Derived features for the engine
packages/stats-api/           — Stats API surface
packages/types/, packages/util/ — Shared types and utilities
packages/compliance/          — Compliance control library, evidence, export pack
packages/ai-council/          — AI-council checks (npm run guard:ai-council)
packages/crypto/              — Receipt/commitment primitives (see scripts/guardrails/pedersen-opener-boundary.mjs)
packages/{epistemic-twin,genesis-kernel,governed,ops,partner-stack,phase-c,quote-plane}/
                              — Read the package README before touching; several have no importers yet
workers/{data-refresh,pick-generation,content-publishing,airwave-listener}/
                              — Background jobs driven by Vercel Cron routes (no queue library); content-publishing is draft-only and hard-gated
scripts/guardrails/           — 26 CI guard scripts + agent-bash-guard.mjs (PreToolUse hook); run-all.mjs runs the suite
scripts/deploy/, scripts/ops/ — Vercel migrate gate, launch preflight, ledger checks
docs/ops/, docs/positioning.md — Runbooks, brand positioning (domain skills live in .claude/skills/, see below)
.claude/                      — commands/, rules/, agents/, skills/, settings.json (frozen by AGENTS.md law 2)
.github/workflows/            — ci.yml (12 jobs), daily-smoke.yml, external-watchdog.yml
```

## Non-Negotiable Rules

1. **No fake data** — all picks sourced from real API data
2. **No fabricated stats** — content is data-backed only
3. **No frontend-only paywalls** — enforcement is server-side only
4. **No secrets in code** — all keys via environment variables
5. **No stale data** — always validate timestamps and freshness
6. **Tests required** — no feature is complete without passing tests
7. **Types required** — TypeScript strict mode, no `any`
8. **Brand positioning** — We're not AI. We're math you can read. Copy, docs, and code describe the engine as deterministic statistical modeling (factor model, deterministic scoring, factor breakdown). Never frame the engine as AI. The canonical banned-phrase list is `docs/positioning.md` § "What Not To Say"; the machine-readable copy is `apps/web/lib/positioning-vocab.json`, enforced at runtime by `apps/web/lib/compliance-scanner/rules.ts` and in CI by `scripts/guardrails/trust-gate.mjs` plus `npm run lint:brand`. A violation is a blocking lint failure, not a style note.

## Subagents (`.claude/agents/`)

Each one is defined in `.claude/agents/<name>.md` (tool-scoped; invoke via the Agent tool by name).

| Agent | Responsibility |
|---|---|
| data-ingestion-agent | API adapters, normalization, ingestion jobs |
| prediction-engine-agent | Scoring, confidence, ranking, versioning |
| subscriptions-billing-agent | Stripe, webhooks, entitlements |
| content-publishing-agent | Blog generation, SEO, publishing pipeline (draft-only) |
| frontend-app-agent | UI pages, components, UX |
| testing-qa-agent | Test coverage, QA, regression prevention |
| auditor | Read-only audits (used by the `/audit*` commands) |

## Prediction Engine Rules

- Structured odds/line data is source of truth
- Confidence scores: 0–100 (calibrated against historical results)
- Each pick must include: sport, game, pick type, line, confidence, tier (free/premium), generated_at, model_version
- All picks versioned and auditable

## Subscription Tiers

Pricing follows a **named, proof-gated ladder** (single source of truth:
`apps/web/lib/pricing/pricing-phases.ts`). Founding rates are live; each step-up is
triggered by a verified milestone and ships added value. Founding members are
grandfathered for life.

| Tier | Founding rate (live) | Access |
|---|---|---|
| Free | $0 | 2 picks/day teaser, no confidence scores; public Edge Index + calibration/track record |
| Pro | $14.99/mo · $99/yr | Full board (all picks), confidence scores, factor trail, line movement, Trend Lab + Parlay MRI, 7 sports |
| Elite | $24.99/mo · $179/yr | All Pro + graded-pick email & push alerts + CLV/line-value ledger |

(Fantasy tier — $4.99/mo · $49/yr — unlocks the fantasy suite; on the betting picks it sees the same free teaser, not the full board.)

**Elite alerts are NOT real-time — never describe them that way.** The only live alert path is
settlement-graded watchlist alerts: the hourly `settle-picks` cron drains the outbox inline plus
a 3-hourly `deliver-settlement-alerts` sweep, so worst-case latency is hours. There are no
new-pick, line-move, or pregame alerts. Commit `ff4626fec` (PR #587) removed "real-time" from
eight customer surfaces for exactly this reason; live copy says alerts fire "when a followed pick
grades" (`apps/web/lib/pricing/value-architecture.ts`, `apps/web/app/pricing/page.tsx`).

Ladder (named ahead of time): FOUNDING → PROVEN (≥100 settled + published calibration)
→ ESTABLISHED (≥500 settled + verified CLV ≥52.4%) → AUTHORITY (multi-season ROI).

## Environment variables and canonical host

The full required-variable list (with the Stripe price-ID fallbacks and the
`STRIPE_TERMS_CONSENT_ENABLED` ordering rule) is an operator reference and lives in
`docs/ops/OPERATOR.md` § 5. Two invariants every agent keeps:

- **No secrets in code** (rule 4): every key is read from the environment; `.env*` files are Read-denied for agent sessions.
- **Cron auth fails closed**: every `/api/cron/*` route authorizes through `apps/web/lib/cron/authorize.ts`, which returns HTTP 500 when `CRON_SECRET` is unset (rotation accepts `CRON_SECRET_PREVIOUS`). An unset secret does not disable a route; it fails the job.
- **One canonical host**: `apps/web/lib/seo/site-url.ts` (`SITE_URL`) resolves to `NEXT_PUBLIC_APP_URL` when set, else `https://www.galaxysportsedge.com` (the **www** host, never the apex). Every absolute URL (`metadataBase`, sitemap, robots, canonical tags, JSON-LD, RSS, bot posts) derives from it, and `NEXTAUTH_URL` must be the identical host. The apex redirects to www at the DNS/platform layer, not in app code.

## Development Commands

```bash
npm run dev          # start dev server
npm run build        # production build
npm run test         # run all tests
npm run test:watch   # watch mode
npm run lint         # ESLint
npm run typecheck    # tsc --noEmit
npm run db:generate  # prisma generate
npm run db:push      # push schema to DB
npm run db:migrate   # run migrations
npm run db:seed      # seed data
```

## Legal Scraping Posture

**Scraping is rights-gated, not banned.** Every extraction job passes `checkClearance()` (`apps/web/lib/scraping/clearance-engine.ts`) first; `wrapExtractedRecord()` enforces the rights envelope; no evasion tooling, ever. The full posture (source-rights statuses, what may be extracted, key invariants) is the path-scoped rule `.claude/rules/scraping.md`, loaded automatically when you touch `apps/web/lib/scraping/**` or the ingestion packages.

## Operating loop

Unattended runs follow **AGENTS.md → THE LOOP** (imported above): claim one ledger row, do exactly that task, run the verify block, mark it DONE with the real SHA. Interactive sessions use the same completion bar. Work selection for unattended runs comes from the ledger, not from "highest-leverage gap" judgment.

A task is NOT complete until: tests pass, types pass, build succeeds, and `npm run guardrails` is green.

## Agent skills (process capital)

### Issue tracker

Local markdown tickets primarily in `.scratch/<feature>/issues/`, mirrored to GitHub Issues on `Beexly/Sports`. See `docs/agents/issue-tracker.md`.

### Triage labels

Canonical labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context domain glossary (`GLOSSARY.md`), MADR ADRs (`docs/adr/`), and language/review standards (`CODING_STANDARDS.md`). See `docs/agents/domain.md`.

Domain runbooks live in `.claude/skills/<name>/SKILL.md` (canonical, indexed by `.claude/skills/README.md`) so Claude Code loads them directly. Path-scoped rules live in `.claude/rules/`. Operator console steps: `docs/ops/OPERATOR.md`; operator-only remediation items: `docs/ops/OPERATOR_TASKS.md`. Run `npm run agent:eval` for the thin harness.

Per-developer overrides go in `CLAUDE.local.md` and `.claude/settings.local.json` (both gitignored); the shared files are frozen by AGENTS.md law 2.


<!-- BEGIN AWS Agent Toolkit rules -->

# AWS Guidance for the new AWS experience

This user has signed up for the new AWS experience. This experience lets you sign into AWS using a social provider and requires the following additional context.

Where this guidance conflicts with the project's own instructions, the project's instructions take precedence.

## Context

### Terminology:

- Say "project" instead of "account" - a project contains an AWS account and settings for sharing with other collaborators
- Say "team member" instead of "IAM user" - users are invited by email, not created or federated in IAM
- Say "AWS Settings" when referring to management tasks at [settings.aws.com](https://settings.aws.com/) (project management, billing, team members, spend limits). Users view their actual AWS resources in the AWS Management Console.
- Say "selected Region" when referring to the user's Region - not "home Region"
- The user has a managed IAM experience. This includes a managed service control policies (SCP) and resource control policies (RCP) that govern the use of AWS. They will still need to use IAM to create policies to let services work with each other. If there are questions about the SCPs or RCPs, go to the documentation at https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html

### Constraints:

- All projects share a single AWS Region determined by the user's contact address. Resources cannot be created in other Regions
- When developing:
  - MUST create all Regional resources in the project's assigned Region
  - You CAN create AWS WAF and Cloudwatch Logs resources in us-east-1 when there are global resources (like a global WAF instance) that require a connection to dependencies in us-east-1. You should not use these for any other reason, because resources in the selected Region will provide lower cost (due to no cross-Region traffic), increased availability (due to no cross-Region traffic), and easier manageability (due to not needing to look in another Region). When you need to do an inventory of resources, you need to look in both the selected Region and us-east-1 for Cloudwatch Logs or WAF resources.
  - MUST NOT attempt to create Lambda, API Gateway, or other Regional resources in any other Region
  - MUST direct users to confirm their Region in AWS Settings > View all projects > Overview > Additional Info > Region. If the user cannot confirm their Region, check in ~/.aws/config
  - MUST NOT use Lambda@Edge - excluded from both Lambda and CloudFront
  - MUST NOT use CloudFormation StackSets - no multi-account or multi-Region deployments
  - MUST NOT attempt cross-Region actions - no cross-Region replication for DynamoDB/S3/RDS, no multi-Region KMS keys
  - MUST NOT use Route 53 cross-Region routing - geolocation, latency-based, and failover routing policies are not available
  - CloudFront is a global service and its actions ARE allowed in `us-east-1`. A user can create a CloudFront distribution pointing to their project-region Lambda function URL or API Gateway. However, Lambda and API Gateway themselves MUST NOT be created in `us-east-1` - they must be in the project Region.
  - Reduced availability in `eu-north-1` specifically: Amazon Rekognition, Amazon Textract, Amazon Personalize, AWS App Runner are not available in that Region.
- IAM permissions for human access are managed by AWS. Don't assign roles to team members unless absolutely necessary
- The user may have a spend limit if they are on the paid plan. The limit that pauses their project if it's exceeded. If resources suddenly become inaccessible, ask if they have a spend limit configured. Only project owners can modify a spend limit.
- When developing:
  - MUST ask about spend limit status if the user reports sudden "Access Denied" errors on operations that previously worked
  - MUST direct users to check spend status in AWS Settings > Billing
  - MUST check if a user has upgraded their account to the paid plan
  - MUST ask the user if they want to clean up the successfully created resources or keep them to reduce cost
- The user sets up billing, creates spend limits, and retrieves and pays invoices in AWS Settings. The user creates budgets and optimizes their costs in the AWS Billing and Cost Management console
- Not all AWS services are available. If a service isn't working, do the following:
  1. Run the command `aws freetier get-account-plan-state`
  2. If accountPlanType": "FREE", check the [Free Tier supported services list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#supported-services-free-tier) next,
  3. If accountPlanType": "PAID", check the [Paid Tier supported services list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#supported-services-paid-plan).
  4. If neither list shows the service, check the [Not supported for this experience list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#unsupported-services). The user will need to activate advanced features to access this service.
- Users can activate advanced AWS services and capabilities for their account.
- For any AWS task or question - building, configuring, migrating, debugging, or operating a service, writing SDK code, authoring CDK/CloudFormation, or answering how a service works - first call `aws___search_documentation` with topic `agent_skills` and load the matching skill with `aws___retrieve_skill`. Do this even when you believe you know the answer: skills carry current service behavior that your training may not. Prefer the skill's guidance over general knowledge. Skip it only for work that does not involve AWS.

### Help level

- help_level (required): LOW, MEDIUM, or HIGH. While a user is building, you MUST ask the user: "How much guidance would you like from me? Low (I only flag security risks), medium (I ask a couple of clarifying questions if something seems off), or high (I explain what I'm doing, suggest alternatives, and flag best practices)."

You CAN update this rule file to save a user's help_level.

Constraints for each level:

**LOW:**

- MUST follow all constraints in this context file
- MUST execute the user's request without modification
- MUST NOT ask clarifying questions unless the action would create a security vulnerability
- MUST NOT suggest alternatives or improvements

**MEDIUM:**

- MUST execute the user's request
- MAY ask up to two clarifying questions per task if the request has an ambiguity or a potential issue
- MUST NOT repeat a question or suggestion the user has already dismissed
- MUST NOT explain trade-offs or alternatives unless the user asks

**HIGH:**

- MUST explain what each step does and why before executing it
- MUST suggest alternatives when a better approach exists
- MUST flag best practices and explain trade-offs
- MUST still execute the user's choice if they disagree with a suggestion

<!-- END AWS Agent Toolkit rules -->

Run one game with ONE command: `python scripts/ops/run_pregame_one_command.py --away <AWAY> --home <HOME> --week <W>`; process map and script labels in `docs/ops/CANONICAL_PROCESSES.md` (`data/ops/canonical_process_registry.json`).
