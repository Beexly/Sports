import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const repoRoot = resolve(__dirname, "..", "..", "..");

function read(path: string): string {
  return readFileSync(resolve(repoRoot, path), "utf8");
}

describe("data-first public surfaces", () => {
  it("homepage is data-first — every number from a real loader, no fabricated rows", () => {
    const page = read("apps/web/app/page.tsx");
    const labDoor = read("apps/web/components/landing/nflverse-lab-door.tsx");
    // The Redline storefront rebuild (deliberate, on main): the homepage renders
    // the live package catalog and the coach-writeup engine, with the trust
    // destinations in TRUST_LINKS and RiskDisclosure. The old pins
    // (loadBoardState / loadPublicCalibrationReport / calibration.sampleSize)
    // describe the pre-rebuild homepage; what must still hold is that every
    // number rides a real loader, never a fabricated row.
    // 2026-12-04: the homepage pack surface is the Whop two-door offers; the
    // legacy Stripe LIVE_PACKAGE_CATALOG no longer feeds the front door.
    expect(page).toMatch(/TWO_DOOR_PACK_OFFERS/);
    expect(page).not.toMatch(/LIVE_PACKAGE_CATALOG/);
    expect(page).toMatch(/getActiveUpcomingWriteups/);
    expect(page).toMatch(/orderPacksForStorefront/);
    expect(page).toMatch(/TRUST_LINKS/);
    expect(page).toMatch(/RiskDisclosure/);
    expect(labDoor).toMatch(/loadNflverseUsagePulse/);
    expect(page).not.toMatch(/AnnotatedSampleSignal/);
    expect(page).not.toMatch(/sample-data-banner-home/);
    expect(page).not.toMatch(/FALLBACK_PICKS/);
  });

  it("Trend Lab is a real route wired to the trend workbench and source catalog", () => {
    const page = read("apps/web/app/trends/page.tsx");
    const workbench = read("apps/web/lib/trends/workbench.ts");
    expect(page).toMatch(/loadTrendWorkbench/);
    expect(page).toMatch(/PUBLIC_DATA_SOURCES/);
    expect(page).toMatch(/CONTEXT_INTELLIGENCE_SOURCES/);
    expect(page).toMatch(/Context feeds/);
    expect(page).toMatch(/No synthetic p-values/);
    expect(page).toMatch(/loadQbAgeRbTrendReport/);
    expect(page).toMatch(/loadBirthdayUsageTrendReport/);
    expect(page).toMatch(/Read-only research result/);
    expect(page).toMatch(/QB age 34\+ increases RB target share/);
    expect(page).toMatch(/Rejected narrative/);
    expect(page).toMatch(/Birthday and milestone boosts are not publishable/);
    expect(workbench).toMatch(/discoverCohortTrends/);
    expect(workbench).toMatch(/loadLiveObservations/);
    expect(workbench).toMatch(/return \[\]/);
  });

  it("NFLverse Usage Pulse renders real source rows without publishing trends", () => {
    const page = read("apps/web/app/nflverse/page.tsx");
    const loader = read("apps/web/lib/nflverse/usage-pulse.ts");
    const route = read("apps/web/app/api/nflverse/usage-pulse/route.ts");
    expect(page).toMatch(/Real NFL rows before real claims/);
    expect(page).toMatch(/Top opportunity rows/);
    expect(page).toMatch(/QB age context/);
    expect(page).toMatch(/Historical cohort result/);
    expect(page).toMatch(/QB age 34\+ to RB target share/);
    expect(page).toMatch(/Birthday usage myth check/);
    expect(page).toMatch(/loadBirthdayUsageTrendReport/);
    expect(loader).toMatch(/player_stats_week/);
    expect(loader).toMatch(/canPublishTrends: false/);
    expect(loader).toMatch(/nflverseUrl\("player_stats_week"/);
    expect(route).toMatch(/loadNflverseUsagePulse/);
  });

  it("context source catalog respects owned, licensed, and permission-required boundaries", () => {
    const catalog = read("apps/web/lib/data-sources/catalog.ts");
    expect(catalog).toMatch(/Airwave transcript spreadsheet/);
    expect(catalog).toMatch(/Galaxy Studio asset engine/);
    expect(catalog).toMatch(/Scores24 reference feed/);
    expect(catalog).toMatch(/permission-required/);
    expect(catalog).toMatch(/No scraper or automated interaction is wired/);
    expect(catalog).toMatch(/Satellite-radio capture requires explicit legal acknowledgement/);
  });

  it("integrations page is the public source-control ledger, not an env-only list", () => {
    const page = read("apps/web/app/integrations/page.tsx");
    expect(page).toMatch(/DATA_SOURCE_STACK/);
    expect(page).toMatch(/TREND_BACKLOG/);
    expect(page).toMatch(/providerStatuses/);
    expect(page).toMatch(/loadSourceLiveEvidence/);
    expect(page).toMatch(/Source control for the engine/);
    expect(page).toMatch(/Live source proof/);
    expect(page).toMatch(/Row counts are evidence, not permission to score/);
    expect(page).toMatch(/Usage Pulse JSON/);
    expect(page).toMatch(/Narrative myth JSON/);
    expect(page).toMatch(/Permission is part of the architecture/);
    expect(page).toMatch(/permission-required/);
    expect(page).not.toMatch(/Atmosphere/);
    expect(page).not.toMatch(/Reveal/);
  });

  it("fantasy tool routes resolve directly — no middleware bounce — and stay honest at page level", () => {
    const middleware = read("apps/web/middleware.ts");
    const fantasy = read("apps/web/app/fantasy/page.tsx");
    expect(middleware).not.toMatch(/PUBLIC_FANTASY_GATED_ROUTES/);
    expect(middleware).not.toMatch(/searchParams\.set\("tool"/);
    // LEGACY_TOOL_ROUTES retired with the GALAXY-PICKS+DFS hub rebuild: no code
    // links to /fantasy?tool= any more, so the legacy redirect defends only
    // hypothetical external links. The hub's honesty contract is what remains.
    expect(fantasy).toMatch(/Real roster first/);
    expect(fantasy).toMatch(/No fake projections/);
    expect(fantasy).toMatch(/Connect your league/);
    const dfs = read("apps/web/app/fantasy/dfs/page.tsx");
    expect(dfs).toMatch(/activeDkPoolData/);
    expect(dfs).toMatch(/Modeled field ownership uses calibrated salary\/value bands/i);
    const trade = read("apps/web/app/fantasy/trade/page.tsx");
    expect(trade).toMatch(/ILLUSTRATIVE_NOTE|LIVE_NOTE/);
  });
});
