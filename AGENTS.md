# AGENTS.md — Galaxy Sports Edge (GSE) Sovereign Operating Contract

Auto-loaded by Gemini, Codex, Grok, and Claude Code (`@AGENTS.md` in `CLAUDE.md`).
Full historical session logs (pre-2026-11-23) are archived in `docs/archive/AGENTS_HISTORY_2026_11.md`.

---

## 1. Repository & Bucket Map

- **Docs filing law:** New research goes strictly into dated bucket inboxes (`<bucket>/research/<YYYY-MM-DD>/`, pure 7-bit ASCII, standard `-` not em-dash):
  - `docs/dfs/` (DK DFS slates, lineups, pick'em)
  - `docs/predictions/` (NFL spreads, totals, MLs, game audits)
  - `docs/props/` (player props, 360-degree boards, consensus)
  - `docs/fantasy/` (season-long projections, rankings)
  - `docs/engine/` (calibration, HMNN, JEV, architecture, cept)
  - `docs/data-sources/` (nflverse, FTN, ESPN, Odds API, charters)
  - `docs/arxiv-program/` (paper evaluations)
- **Sacred files (NEVER edit or stage):** `data/nflverse/pbp_2026_w1_w10.parquet`, `data/nflverse/pbp_2026_w1_w11.parquet`, `brain/mind.jsonl` (single-writer Windows trainer owns it), frozen `2026_11_21` Cycle 16 artifacts, `Beexly/gse-gsi`, and `gsi-research`.
- **Visibility law:** `Beexly/Sports` stays strictly **PRIVATE**. Only clean-room public NFL post-game tables live in public `Beexly/gse-public-nfl-feed` (MIT).

---

## 2. Standing Core Doctrines (Non-Negotiable)

1. **Direct-to-Mind & Repo:** Land verified code, tests, and trainer feeds (`brain/feeds/<YYYY-MM-DD>/`) directly on remote branch/`origin/main` same day. Zero local hoarding.
2. **Wire-First Sequencing:** `research -> wire -> weight -> calibrate -> test -> polish`. Never judge old history as model progress; evaluate calibration strictly walk-forward after full wiring.
3. **Mind-First & Ingest-and-Learn:** Never dismiss untested sources as dead; default to `UNTESTED - QUEUED FOR EVALUATION`. Commercial feeds are learn-only unless explicitly licensed for redistribution.
4. **Reasoning Doctrine & The Stack:** Layer 1 is the live market consensus (respected foundation, never rebuilt from zero). Layer 2 is situational, coaching, injury, and Bayesian sequential reasoning on top (`base + reasoning`). Measure success via walk-forward CLV, calibration (ECE/Brier), and disciplined `PASS` selection — never by spraying volume.
5. **Uncompressed Zero-Waste Cost Doctrine:**
   - Route workhorse parsing/checks to free Gemini / OpenRouter / NVIDIA NIM / local fast endpoints; reserve frontier reasoning for hard synthesis.
   - Preserve Sentry grant (`tracesSampleRate: 0.1`), Neon PostgreSQL health, and Odds API daily credit caps.
   - Run vectorized NumPy/DuckDB/Sinkhorn math locally or on credited GCP `galaxysportsedge` Cloud Run Jobs (`$110.47` + `$70.70/mo` GEAR credits) — never Oracle Cloud (permanently excluded) and never permanent jobs on Google Jules (sunsets `2026-12-31`).
   - Fish Audio requests MUST carry header `model: s2.1-pro-free` through `2026-11-30`.
6. **Neon Sleep Window (`02:30-06:30 America/Chicago` / `08:30-12:30 UTC`):** Zero DB queries or cron wakeups during the sleep window. Public reads hit Vercel ISR + Cloudflare R2 / public feed CDN.
7. **GSE vs GSI Separation & 30-Day Project Freeze:** GSE (`galaxysportsedge.com`) is the daily multi-sport `+EV` software + Sniper 5 cash business; GSI (`21 CFR 866.5830(b)(2)` TBI IP) is ring-fenced for clinical/grant compliance (`Dec 10` TX-SOS, `Dec 16` DOE SBIR). Do not mix clinical/academic copy into consumer GSE pages.

---

## 3. Dual Profit Engine & Stage-5 Release Law

### Engine A — Multi-Sport Soft-Book & Pick'em `+EV` Scanner (`/ev`)
- Compares live unauthenticated **PrizePicks** (`partner-api.prizepicks.com`, NFL/NBA/NHL/CFB) and **Underdog v2** (`api.underdogfantasy.com/v2/over_under_lines`) lines against de-vigged sharp Pinnacle consensus (`>= +3.0%` EV vs 5/6-flex breakeven, `< 15 min` fresh).

### Engine B — "Sniper 5" Bottom-Up Card (`/picks`) + JEV 5-Stage Gate
1. **Stage 1 (Real Fresh Context):** Live ESPN inactives/depth charts (`RosterFreshnessError` if stale), coaching tendencies (`PROE`, motion, blitz/pressure-to-sack), real `player_gp`, weather, rest/elevation. Never read stale October CSVs.
2. **Stage 2 (Situational Firewall First):** Run situational aggregator, 80-rule misleading-stat check, and cognitive router priors BEFORE any simulation.
3. **Stage 3 (Score-State Conditioned JEV + Vectorized Sim):** Sequential snap simulation via `jevkit.client.ask` (`~typesafe/jev-latest`) conditioned on live `score_diff` (`leading_7plus`, `neutral_within_6`, `trailing_7plus`) + Sinkhorn-Knopp optimal transport. Never unconditioned `rng.normal` shortcuts.
4. **Stage 4 (Compact HMNN Filter & Dome/Outdoor Calibration):** Sequential causal Bayesian updates across Weeks `1..W-1` (`hmnn_sequential_filter.py`) with DropConnect 90% credible interval `[p_low_90, p_high_90]` and separate `indoor_dome` vs `outdoor` calibration heads.
5. **Stage 5 (Sniper 5 Hard Conjunction Gate):**
   - **Volume cap:** `3-8` max official NFL plays/week, strictly `<= 1` play per game.
   - **Banned until multi-week OOS proof:** `1Q` periods, parlays/SGPs, MLs worse than `-175`, `FG Made`, `Pass Yds`, `Pass Att`, un-catalyzed `Totals UNDER`.
   - **`>12%` Edge Quarantine:** Any claimed edge `> 12.0%` vs Pinnacle auto-quarantines (`PASS_MODEL_DIVERGENCE_AUDIT`); eligible band is `+3.5%` to `+12.0%`.
   - **Credible Interval Gate:** `p_low_90 >= market_breakeven + 0.015`, else auto-`PASS`. Zero fake CLV floors.

---

## 4. Customer Surface, Security & Deployment Laws

- **Human Football Copy Only:** Zero internal jargon (`JEV`, `Sinkhorn`, `Cholesky`, `HMNN`, `DropConnect`, `tau_hat`, `Romano CQR`, `10,000 worlds`) or banned hype words on public UI. Always display conviction as integer `XX/100` (never `%` win-probability badges before calibrated gate clearance).
- **Zero Fake Data or Unwired Claims:** Zero hardcoded Week strings (`ACTIVE_SLATE_META` resolves dynamically from calendar/DB), zero synthetic Stage-5 placeholder picks, zero false `"FanDuel"` claims until FD salaries exist, zero leaked paid picks before kickoff.
- **Affiliate-Free Site:** Honor `apps/web/lib/pledge/affiliate-free.ts` — zero sportsbook or DFS operator affiliate links on `galaxysportsedge.com`.
- **Single-Checkout & Ledger Consistency:** `/pricing` and `/packages` share one Whop two-door offer ladder (`GSE Pro $29/mo` + `Auto-Rotating Single-Slate Pack $9/$14`) with durable Neon webhook fulfillment. `/record` separates transparent Pre-Turnaround Archive from the Sniper 5 Era; never cite the voided Nov 5 `62-23-1` batch.
- **Autonomy Kernel Safety:** Never flip `LIVE_BOARD`, `PUBLISH_LEDGER`, `PUBLIC_PICKS_ENABLED`, or `PERFORMANCE_STATS` from automation crons; `planAutonomyCycle()` stays 100% pure/deterministic.
- **Pre-Push Verification Gate:** Before pushing to `origin/main`, pass:
  1. `node scripts/trust-gate.mjs`
  2. `node apps/mobile/scripts/lint-rules.js`
  3. `python scripts/guardrails/connected-workflow-dossier-guard.py`
  4. `npm run guardrails` and relevant Vitest / pytest suites
  5. Live verification on `https://www.galaxysportsedge.com/api/health` after Vercel build completes.

---

## 5. Cross-Agent Truth, Social Safety & Game-Day Lessons (2026-11-25 - HARD)

1. **Social & X Spam-Label Protection (Cancelled DM / Reply Rules):**
   - Affiliate / micro-creator cold DM waves were explicitly cancelled by Garrett on Nov 20 and remain banned unless directly re-authorized.
   - NEVER recommend or execute promo links, `$0` Proof Room pitches, or sales funnels inside X replies or slip-audit replies to strangers (keeps clean account reputation ahead of spam-label retests). Keep conversion CTAs strictly on own timeline posts or owned channels.
   - NEVER hardcode volatile live counts (e.g. `/ev` edge count or live player totals) in social prompts or web banners; fetch live at render or phrase evergreen (`open preview edges`).
2. **External State vs Repo Config Law:**
   - Static repo files (`apps/web/lib/integrations/whop-live-catalog.json`, offline fallback JSONs) NEVER prove live third-party SaaS state (promo codes, affiliate `%`, Whop storefront titles/prices). Always tag repo-only values as unverified unless confirmed against the live platform/API, and include the exact `file://` or URL provenance whenever reconciling across agents (e.g. nflverse `snap_counts_2026.parquet` for snap %, `stats_player_week_2026.parquet` for game logs, ESPN odds endpoint for live open/current line moves).
3. **Stage-0 & 360-Board Integrity (Jacobs / Parsons / `1Q-4Q` / Kicker / IDP Rules):**
   - **Book-Pulled Star Gate (`detect_book_pulled_stars`):** Any #1 depth-chart offensive skill starter missing from an active team prop board (`0` DK/PrizePicks props) is flagged `BOOK_PULLED_LIKELY_OUT` and never simulated as a healthy bellcow.
   - **Active/Questionable Returner Guard (`guard_questionable_active_returners`):** Never exclude a live `Questionable` / `Active` player purely for `0` prior-week snaps (`Micah Parsons`, `Zaire Franklin` rule).
   - **Recent-Snap & Role-Log Firewall (`audit_prop_candidate_traps`):** Audit actual W6-W10 game logs and `snap_counts` before carding any prop (`<35%` WR/TE snaps, high-snap 13-personnel blocking TE `<18y` L2 avg, co-starter `>=45%` RB hitting OVER in `>=3/4` L4, or `>=1.0` adverse line movement).
   - **Real 360-Degree Capture & Calibrated Ceiling:** Never synthesize fake `0.55x`/`0.50x` halves (`build_game_boards_360.py` + `refresh_live_dk_odds_and_props.py` capture real `1Q-4Q`, `1H`, Kicker, and IDP markets with `open_line` / `line_move`), and NEVER publish unshrunk raw `>78/100` simulation confidence onto tracked cards (`verify_official_confidence_cards`).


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

## Run one game: ONE command (canonical processes)
`python scripts/ops/run_pregame_one_command.py --away <AWAY> --home <HOME> --week <W> [--dfs] [--strict-gates]`
(`npm run gse:pregame -- ...`). Process IDs PROC-00..PROC-08, owners, gates and the label of every
`scripts/ops` file (CANONICAL / SUPPORTING / LEGACY_DEPRECATED / ONE_OFF_ARCHIVE): `docs/ops/CANONICAL_PROCESSES.md`,
`data/ops/canonical_process_registry.json`. Never run a LEGACY_DEPRECATED or ONE_OFF_ARCHIVE script for a new game.
