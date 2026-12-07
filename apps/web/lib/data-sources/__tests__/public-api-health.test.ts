import { describe, expect, it } from "vitest";
import {
  PUBLIC_API_ADAPTER_IDS,
  PUBLIC_API_HEALTH_DESCRIPTORS,
  assertPublicApiClearanceParity,
  evaluatePublicApiClearance,
  getPublicApiHealthDescriptor,
  getPublicApiHealthSummary,
} from "../public-api-health";
import {
  SOURCE_RIGHTS_REGISTRY,
  getSourceRightsEntry,
} from "@/lib/scraping/source-rights-registry";
import { PLATFORM_SOURCES } from "../source-router";

const EXPECTED_ADAPTER_IDS = [
  "espn_nfl_scoreboard_summary",
  "espn_multi_sport_scoreboard",
  "nflverse_github_releases",
  "pinnacle_arcadia_guest",
  "draftkings_nash_public",
  "prizepicks_partner_projections",
  "underdog_v2_over_under",
  "open_meteo_stadium_weather",
  "nws_api_weather_gov",
  "nhl_web_api_v1",
  "mlb_statsapi_v1",
  "nba_cdn_live_data",
  "polymarket_gamma_readonly_research",
] as const;

const CLEARED_STATUSES = new Set([
  "approved_public_logged_off",
  "approved_api",
  "approved_open_license",
  "approved_written_permission",
]);

describe("public-api-health: fail-closed parity with source-rights-registry", () => {
  it("covers all 13 Python spine adapter IDs deterministically", () => {
    expect([...PUBLIC_API_ADAPTER_IDS]).toEqual([...EXPECTED_ADAPTER_IDS]);
    expect(PUBLIC_API_HEALTH_DESCRIPTORS).toHaveLength(13);
    for (const adapterId of EXPECTED_ADAPTER_IDS) {
      const desc = getPublicApiHealthDescriptor(adapterId);
      expect(desc, adapterId).toBeDefined();
      expect(desc?.requiresApiKey).toBe(false);
      expect(desc?.wafBypassPermitted).toBe(false);
      expect(desc?.executionEnabled).toBe(false);
    }
  });

  it("derives cleared and storefrontAllowed strictly from source-rights-registry posture", () => {
    for (const desc of PUBLIC_API_HEALTH_DESCRIPTORS) {
      const entry = desc.registrySourceId ? getSourceRightsEntry(desc.registrySourceId) : undefined;
      const expectedCleared = Boolean(
        entry &&
          entry.automation_allowed &&
          !entry.technical_controls_detected &&
          !entry.cease_and_desist_received &&
          CLEARED_STATUSES.has(entry.status),
      );
      expect(desc.cleared, desc.adapterId).toBe(expectedCleared);

      if (desc.routerSourceId) {
        const routerEntry = PLATFORM_SOURCES.find((row) => row.id === desc.routerSourceId);
        expect(routerEntry, desc.routerSourceId).toBeDefined();
        expect(desc.cleared, desc.adapterId).toBe(routerEntry!.cleared);
      }
    }

    expect(assertPublicApiClearanceParity()).toEqual({ ok: true, mismatches: [] });
  });

  it("keeps nflverse and open-meteo cleared while espn-public-api stays analytics-only", () => {
    const nflverse = getPublicApiHealthDescriptor("nflverse_github_releases");
    expect(nflverse?.cleared).toBe(true);
    expect(nflverse?.storefrontAllowed).toBe(true);

    const openMeteo = getPublicApiHealthDescriptor("open_meteo_stadium_weather");
    expect(openMeteo?.cleared).toBe(true);
    expect(openMeteo?.storefrontAllowed).toBe(true);

    const espnNfl = getPublicApiHealthDescriptor("espn_nfl_scoreboard_summary");
    expect(espnNfl?.cleared).toBe(true);
    expect(espnNfl?.derivedAnalyticsAllowed).toBe(true);
    expect(espnNfl?.storefrontAllowed).toBe(false);
  });

  it("locks Polymarket to read-only research with cleared=false and storefrontAllowed=false", () => {
    const poly = getPublicApiHealthDescriptor("polymarket_gamma_readonly_research");
    expect(poly).toBeDefined();
    expect(poly?.registrySourceId).toBe("polymarket-gamma");
    expect(poly?.cleared).toBe(false);
    expect(poly?.storefrontAllowed).toBe(false);
    expect(poly?.readOnlyResearch).toBe(true);
    expect(poly?.executionEnabled).toBe(false);
    expect(poly?.failClosedReason).toBeTruthy();

    // Even if a synthetic registry row existed as permission_required, Polymarket remains blocked
    const withPermReq = [
      ...SOURCE_RIGHTS_REGISTRY,
      {
        source_id: "polymarket-gamma",
        source_name: "Polymarket Gamma",
        source_url: "https://gamma-api.polymarket.com",
        terms_url: null,
        robots_url: null,
        jurisdiction: "US",
        source_type: "odds_provider" as const,
        status: "permission_required" as const,
        automation_allowed: false,
        public_logged_off_allowed: true,
        commercial_display_allowed: false,
        storage_allowed: false,
        derived_analytics_allowed: false,
        model_training_allowed: false,
        attribution_required: false,
        attribution_text: null,
        personal_data_risk: "none" as const,
        copyright_expression_risk: "none" as const,
        database_right_risk: "low" as const,
        technical_controls_detected: false,
        cease_and_desist_received: false,
        reviewed_at: "2026-12-07",
        reviewed_by: "internal",
        evidence_urls: [],
        unlock_condition: "Written counsel clearance",
        vendor_contact: null,
        notes: "Compliance hold",
      },
    ];
    const polyCheck = evaluatePublicApiClearance("polymarket_gamma_readonly_research", withPermReq);
    expect(polyCheck.cleared).toBe(false);
    expect(polyCheck.storefrontAllowed).toBe(false);
  });

  it("fails closed for unknown sources and permission_required registry rows", () => {
    const unknown = evaluatePublicApiClearance("unknown_unregistered_feed");
    expect(unknown.cleared).toBe(false);
    expect(unknown.storefrontAllowed).toBe(false);
    expect(unknown.derivedAnalyticsAllowed).toBe(false);
    expect(unknown.registryStatus).toBe("unregistered");
    expect(unknown.failClosedReason).toBe("SOURCE_NOT_REGISTERED");

    const mlb = getPublicApiHealthDescriptor("mlb_statsapi_v1");
    expect(mlb?.cleared).toBe(false);
    expect(mlb?.storefrontAllowed).toBe(false);
    expect(mlb?.registryStatus).toBe("permission_required");
    expect(mlb?.failClosedReason).toBe("STATUS_PERMISSION_REQUIRED");

    const pfrCarveOut = evaluatePublicApiClearance("pfr-advstats-via-nflverse");
    expect(pfrCarveOut.cleared).toBe(false);
    expect(pfrCarveOut.storefrontAllowed).toBe(false);
    expect(pfrCarveOut.registryStatus).toBe("permission_required");

    const nhl = getPublicApiHealthDescriptor("nhl_web_api_v1");
    expect(nhl?.cleared).toBe(false);
    expect(nhl?.storefrontAllowed).toBe(false);
  });

  it("summarizes cleared vs fail-closed counts accurately", () => {
    const summary = getPublicApiHealthSummary();
    expect(summary.totalAdapters).toBe(13);
    expect(summary.clearedCount + summary.failClosedCount).toBe(13);
    expect(summary.clearedCount).toBe(4);
    expect(summary.failClosedCount).toBe(9);
    expect(summary.storefrontAllowedCount).toBe(2);
  });
});
