# Live Cloud, Storefront, Cloudflare R2, PostHog & Week 12 DraftKings Reconciliation (2026-11-26)

## 1. Executive Summary

Following the remote browser-agent snapshot (`2026-11-26T20:51:00Z`), which confirmed Cloudflare R2 (`46f1c1d1c65d19f3f983713b3a8ab67c` / bucket `gse-proof-exports`) while hitting isolated-browser OAuth blocks on interactive SaaS logins, we executed a zero-bypass autonomous reconciliation using connected VM plugins (`gh`, `gmail`) and read-only public HTTP probes, and remediated three concrete production defects uncovered in the process:

1. **PostHog SPA Conversion Funnel Blindness Fixed (`apps/web/lib/analytics/posthog-config.ts`):**
   - **Incident (`9c4a8d93-7876-54dc-b5e8-d44bb86aae9d`, PostHog Project `516325`):** Production telemetry recorded autocapture clicks and `$pageleave` events on `/pricing` and `/auth/signin`, but `0` `$pageview` events on client-side Next.js App Router `<Link>` transitions.
   - **Root Cause:** `buildPostHogZeroWasteInitOptions()` set `capture_pageview: true`, whereas `posthog-js` `HistoryAutocapture.isEnabled` checks `this._instance.config.capture_pageview === 'history_change'`.
   - **Fix:** Updated `capture_pageview` to `"history_change"` (`posthog-core.js` still fires the initial load `$pageview`, and `HistoryAutocapture` now captures `pushState` / `replaceState` / `popstate` transitions across `/pricing`, `/packages`, and `/auth/signin`) and pinned it in `apps/web/__tests__/posthog-config.test.ts`.
2. **DraftKings CSV UTF-8 BOM & Showdown `CPT` `1.5x` Base-Salary Normalization Fixed (`apps/web/lib/fantasy/engine-slate.ts`):**
   - **Root Cause:** Live DraftKings CSV exports prepend a UTF-8 BOM (`\uFEFFPosition,...`) and emit two rows per player in Showdown (`CPT` at `1.5x` salary and `FLEX` at `1.0x` salary). Depending on row order, `CPT` rows could overwrite `1.0x` base salaries in `byName`.
   - **Fix:** `parseDraftKingsSalaryCsv()` now strips leading `\uFEFF`, preserves exact draftable IDs in `byId`, and ensures `byName` always resolves the `1.0x` `FLEX` base salary (`sal` on non-`CPT` rows, or `Math.round(sal / 1.5)` fallback when only a `CPT` row is present). Public `/fantasy/dfs` remains strictly fail-closed on licensed providers (`SPORTSDATAIO_API_KEY`, `FANTASYDATA_API_KEY`) per source-rights clearance law.
3. **Evergreen Web Banner Guardrail (`apps/web/components/conversion/TonightPrimetimeFastDoors.tsx`):**
   - Replaced `"3 Open Rows"` with `"Open Preview Edges"` on the `/ev` CTA button per `AGENTS.md` Section 5.1.

---

## 2. Reconciled Infrastructure Matrix (Provenance-Tagged per AGENTS.md Section 5.2)

| Surface | Reconciled State | Provenance |
| :--- | :--- | :--- |
| **Vercel + Neon Production** | `healthy`, commit `24dfd43896f7806f90ae291e7006234b59b6551c`, Neon `summer-brook-99380762`, `database`/`ingestion`/`settlement`/`checkout` all `healthy` | `https://www.galaxysportsedge.com/api/health` + `gh variable list` |
| **Cloudflare R2** | Account `46f1c1d1c65d19f3f983713b3a8ab67c`, bucket `gse-proof-exports` (`0 GB`, custom public domain not yet attached) | Browser snapshot `2026-11-26T20:51:00Z` |
| **Google Cloud (GCP)** | Two active projects: `galaxysportsedge` and `sports-494203`; Workspace MCP access requirement effective `2027-02-01` | Google Cloud platform notice (`2026-11-24`) + `file:///home/antigravity/Beexly/Sports/infra/gcp-agent-platform/` |
| **Snowflake `$400` Trial** | Account `suwqeou-ug17964` (`$400.00`, `ACCOUNTADMIN`, expires `2026-12-26`); RSA-2048 keypair (`SHA256:cjVgwvV4B8etGqOWt4GIhWS1Hl6Wz8IWdxicnTUy3DE=`) + Cortex/SQL bridge wired | Screenshot `image.png` + `https://suwqeou-ug17964.snowflakecomputing.com/session/authenticator-request` + `file:///home/antigravity/Beexly/Sports/infra/snowflake/setup_gse_snowflake_400_guardrails.sql` |
| **Whop Storefront & Gate** | `https://galaxy-sports-edge.whop.site` and checkout routes `plan_vrJX4trKVp9Qs`, `plan_0hpAyNY6P0kCg`, `plan_7PAdKsKwd0I4e`, `plan_38ybjdK4BU88I` return `HTTP 200`; `primetime-showdown-pack` (`GB @ LAR`) is closed (`isPackWindowOpen('PRIMETIME') === false`); dashboard promo/affiliate settings remain `UNVERIFIED_REPO_ONLY` without `WHOP_API_KEY` | Live HTTP probe + `file:///home/antigravity/Beexly/Sports/apps/web/lib/integrations/whop-live-catalog.json` |
| **Week 12 DK Reference IDs** | `157074` (`PHI @ DAL` SD), `157075` (`KC @ BUF` SD), `157076` (`DEN @ PIT` Black Friday SD), `157066` (Sun Nov 29 `9`-game Main Classic) | Recorded in `file:///home/antigravity/Beexly/Sports/data/ops/cloud_storefront_r2_and_dk_reconciliation_2026_11_26.json` for founder `DK_DRAFT_GROUP_ID` use |
