# Galaxy Sports Edge (GSE) Team Handbook & Request Desk Blueprint

**Date:** 2026-11-26  
**Skill Executed:** `/notion:notion-create-my-team-handbook` (Strict compliance with `reference/design.md` & `reference/handbook-layout.md`)  
**Workspace Execution Status Notice:** Live Notion MCP write calls (`notion-create-pages`, `notion-create-database`, `notion-search`) are currently blocked in this Windows host environment by a local `PreToolUse` MCP hook (`'_in' is not recognized as an internal or external command`). Per handbook skill rules, this complete architecture + import-ready draft is preserved in chat-linked repo documentation rather than pretending a Notion page was saved; once Notion MCP is unblocked, create the three linked databases cleanly in one batch using these exact properties and views.  
**Filing Bucket Note:** Filed in `docs/engine/research/2026-11-26/` (closest existing governed operations bucket per `AGENTS.md`).

---

## 1. Handbook Home Composition ("GSE Operations Handbook")

- **Identity & Visual Direction:** Dark slate/gold cover (matching GSE chrome brand), page icon `[Compass]`, crisp 2-line purpose statement: *"Find step-by-step runbooks to lock weekly NFL slates, run live pre-kickoff updates, and keep production healthy -- or open an operational request without guessing who owns what."*
- **Home Page Layout (Clean Intent-Grouped Routes + Shared Views):**
  - **Callout Banner (1x only):** *"Draft vs. Approved Policy is clearly tagged inside every procedure. Pending human review fields remain unmarked until signed off by the Founder."*
  - **Intent Section 1 -- Shipping Weekly Slates:** `Locking Thursday, Sunday & Monday master slates` -> links to Procedures view (`Three-Noon Master Lock`, `Stage-5 Card Compilation`).
  - **Intent Section 2 -- Game-Day Operations:** `Checking inactive lists & T-90m adjustments` -> links to `T-90m Pre-Kickoff Adjustment` + `Emergency Game-Day Rollback`.
  - **Intent Section 3 -- Platform Health & Revenue:** `Investigating cron alerts, Stripe webhooks & Sentry` -> links to `Production Release & Health Check`, `Startup Credits & Cost Controls`.
  - **Working Page Tabs (Inline Views Sharing Three Underlying Databases):**
    1. **Procedures** (Gallery view grouped by reader intent; compact cards displaying `Procedure`, `Area`, `Review status`, and `When to use`)
    2. **Owners & reviews** (Table view showing `Procedure`, `Area`, `Procedure owner`, `Review status`, `Last reviewed` -- separated from employee browsing so maintenance audits do not clutter first-screen navigation)
    3. **Requests** (Table/List view with tabs for `Open & Unassigned`, `In Progress`, and `Completed`, linked via native Relation to `Procedures`)

---

## 2. Database Schemas (Exact Notion Property Types & Views)

### Database A: `Procedures` (Guidance Library + Maintenance View)
| Property | Notion Type | Options / Configuration |
|---|---|---|
| `Procedure` | Title | Concise plain-English title |
| `Area` | Select | `Slate Operations`, `Game-Day Live`, `Platform & Releases`, `Billing & Credits` |
| `Reader Route` | Select | `Locking a weekly slate`, `Pre-kickoff & live ops`, `Production & billing health`, `Credits & onboarding` |
| `Review status` | Status | `Proposed Draft` (amber) / `Approved Policy` (green) / `Needs Review` (red) |
| `Procedure owner` | Person | Left `Unassigned` until confirmed in live Notion (never invented) |
| `Last reviewed` | Date | Left empty (`Pending first review`) -- never backfilled without evidence |
| `Requests` | Relation | Two-way native relation to Database B (`Requests`) |

### Database B: `Requests` (Operator Request Desk)
| Property | Notion Type | Options / Configuration |
|---|---|---|
| `Request` | Title | Actionable request summary |
| `Status` | Status | `Open`, `In Progress`, `Blocked`, `Completed` |
| `Coordinator` | Person | Operator handling the request (preserved even when empty) |
| `Due date` | Date | Target completion date (preserved even when undated) |
| `Related procedure` | Relation | Native relation to `Procedures` |
| `Next action or blocker` | Rich text | Specific concrete next step or human approval blocker |

- **Views Configured:**
  - `Open requests` (`Status is not Completed`; sorts open/unassigned/undated work prominently at the top so zero requests silently vanish)
  - `Completed requests` (`Status is Completed`)

---

## 3. Complete Procedure Records (Grounded in Verified GSE Repo Rules)

### Procedure 1: Compile & Verify a Stage-5 Confidence Card
- **Area:** `Slate Operations` | **Review status:** `Approved Policy` (grounded in `scripts/ops/compile_official_confidence_card.py` & `AGENTS.md`) | **Procedure owner:** `Unassigned (confirm on import)` | **Last reviewed:** *Blank -- pending owner confirmation*
- **When to use:** Whenever generating an official weekly tracked confidence card from a finished game dossier.
- **Required inputs:** Verified `connected_workflow_dossier_*.json` path with a 64-character `master_bundle_sha256` and `execution_receipt.gates_1_to_5_pass == true`.
- **Ordered steps:**
  1. Confirm Stage-0 active injuries and QB1/starter status are refreshed.
  2. Run `python scripts/ops/compile_official_confidence_card.py --dossier <path>` (never hand-edit output JSON).
  3. Inspect printed singles count, parlays count, and `compiler_card_sha256` receipt.
  4. Verify `python scripts/guardrails/connected-workflow-dossier-guard.py` exits `0` (`PASS`).
- **Expected result:** Deterministic v2 confidence card emitted with `<= 1.50u` team offensive-volume OVER cap and cryptographically valid checksum.
- **Exceptions & Escalation:** If `gates_1_to_5_pass != True` or guard fails, do NOT publish to web/Whop; stop and escalate an issue on the Request Desk linked to this procedure.
- **Open questions:** Confirm threshold tightening date for Cross-Venn-Abers width gate promotion into production.

### Procedure 2: Three-Noon Master Lock Schedule (`TNF / Sun / MNF`)
- **Area:** `Slate Operations` | **Review status:** `Approved Policy` (`docs/adr/0010`) | **Procedure owner:** `Unassigned` | **Last reviewed:** *Blank*
- **When to use:** Weekly content-ready locks ahead of public storefront publishing.
- **Required inputs:** Complete 360-degree game evaluation packets and live Whop pack pricing configuration.
- **Ordered steps:**
  1. Lock Thursday Night Football packet by **Wednesday 12:00 PM CT**.
  2. Lock Sunday main slate packets by **Friday 12:00 PM CT**.
  3. Lock Monday Night Football packet by **Sunday 12:00 PM CT**.
  4. Confirm public pages show environment breakdowns only (zero leaked picks or internal math terms).
- **Completion check:** Storefront checkout tiers match active slate and `/record` remains accurate with zero retracted legacy counts.

### Procedure 3: T-90m Pre-Kickoff Differential Update
- **Area:** `Game-Day Live` | **Review status:** `Approved Policy` (`docs/adr/0010`) | **Procedure owner:** `Unassigned` | **Last reviewed:** *Blank*
- **When to use:** Ninety minutes before kickoff when official NFL inactive lists release.
- **Required inputs:** Official NFL inactive report, updated stadium weather, and active dossier.
- **Ordered steps:**
  1. Pull live inactive announcements (skill starters and key defensive starters such as inside linebackers).
  2. Run differential Stage-0 update + re-compile the affected game card ONLY (never full-slate rebuild at T-90m).
  3. Re-run `connected-workflow-dossier-guard.py` and redeploy/refresh slate state.
- **Exceptions & Escalation:** If a listed Questionable player flips Out after lock, veto dependent OVER legs immediately via compiler re-run.

### Procedure 4: Production Deploy, Sentry Triage & Cron Health Check
- **Area:** `Platform & Releases` | **Review status:** `Proposed Draft` | **Procedure owner:** `Unassigned` | **Last reviewed:** *Blank*
- **When to use:** After pushing changes affecting `apps/web` or investigating failed scheduled jobs.
- **Required inputs:** Clean `origin/main` push, Vercel production deployment URL, Sentry org `galaxy-sports-edge`.
- **Ordered steps:**
  1. Run pre-ship checks (`node scripts/trust-gate.mjs`, mobile lint rules if mobile touched, dossier guard).
  2. Confirm Vercel production status reaches `READY` on `https://www.galaxysportsedge.com`.
  3. Verify Sentry error inbox for new regressions while confirming health pings stay filtered from tracing quota.
- **Exceptions & Escalation:** Roll back bad Vercel deploy from dashboard and open a P0 Request Desk ticket.

### Procedure 5: Non-Dilutive Startup Cloud Credits & Zero-Waste Budget Audit
- **Area:** `Billing & Credits` | **Review status:** `Proposed Draft` | **Procedure owner:** `Unassigned` | **Last reviewed:** *Blank*
- **When to use:** Monthly infrastructure review or onboarding new startup credit grants.
- **Required inputs:** Access to GCP (`galaxysportsedge`), Cloudflare, Vercel, AWS Activate, and Modal billing tabs.
- **Ordered steps:**
  1. Confirm GCP BigQuery stays inside `1 TiB/mo` query scan and `10 GB` storage free tier; verify budget alerts exist.
  2. Offload >5 MB archival data dumps from git history to zero-egress Cloudflare R2 storage.
  3. Confirm serverless compute scales to zero (`min-instances=0`) between game slates.
- **Open questions:** Owner confirmation required before submitting institutional verification forms on funded credit tiers.

---

## 4. Seed Request Desk Queue (Preserving Undated & Unassigned Visibility)

| Request | Status | Coordinator | Due date | Related procedure | Next action or blocker |
|---|---|---|---|---|---|
| Enable GCP `developerknowledge.googleapis.com` API on `galaxysportsedge` | `Open` | *Unassigned* | *Undated* | Startup Credits & Cost Controls | Run `gcloud services enable developerknowledge.googleapis.com --project=galaxysportsedge` |
| Configure Sentry `SENTRY_AUTH_TOKEN` (`alerts:write`) & cron outage alert | `Open` | *Unassigned* | *Undated* | Production Deploy, Sentry Triage & Cron Health Check | Provide region (`us`) + target Slack/email + token via env |
| Promote Stage-5 Venn-Abers + SmoothECE compiler gate from TDD-Red to Green | `In Progress` | *Unassigned* | *Undated* | Compile & Verify a Stage-5 Confidence Card | Implement WP-C & verify all 45 Red tests pass |
| Remove duplicate `/pricing` & `/picks` rows in `apps/web/app/sitemap.ts` | `Open` | *Unassigned* | *Undated* | Production Deploy, Sentry Triage & Cron Health Check | Deduplicate `ROUTES` and add uniqueness Vitest check |
