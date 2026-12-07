/**
 * Public API Health & Rights Alignment Registry.
 *
 * Aligns the 13 lawful zero-key Python public API spine adapters in
 * `intelligence/data_sources/unified_public_api_spine.py` fail-closed with
 * `apps/web/lib/scraping/source-rights-registry.ts` and
 * `apps/web/lib/data-sources/source-router.ts`.
 *
 * Fail-closed laws:
 * - Unknown / unregistered sources always resolve `cleared: false` and `storefrontAllowed: false`.
 * - `permission_required`, `vendor_candidate`, `manual_research_only`, `blocked_technical_controls`,
 *   and `excluded` sources always resolve `cleared: false` and `storefrontAllowed: false`.
 * - `polymarket_gamma_readonly_research` stays locked to `readOnlyResearch: true`,
 *   `cleared: false`, `storefrontAllowed: false`, `executionEnabled: false`.
 */

import {
  SOURCE_RIGHTS_REGISTRY,
  type SourceRightsEntry,
  type SourceRightsStatus,
} from "@/lib/scraping/source-rights-registry";
import { PLATFORM_SOURCES, type PlatformSource } from "./source-router";

export const PUBLIC_API_ADAPTER_IDS = [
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

export type PublicApiAdapterId = (typeof PUBLIC_API_ADAPTER_IDS)[number];

/** Allow-list matching scripts/guardrails/ingestion-source-clearance.mjs. */
const CLEARED_REGISTRY_STATUSES: ReadonlySet<SourceRightsStatus> = new Set([
  "approved_public_logged_off",
  "approved_api",
  "approved_open_license",
  "approved_written_permission",
]);

export interface PublicApiAdapterCatalogSpec {
  readonly adapterId: PublicApiAdapterId;
  readonly displayName: string;
  readonly registrySourceId: string | null;
  readonly routerSourceId: string | null;
  readonly baseUrl: string;
  readonly sports: readonly string[];
  readonly readOnlyResearch: boolean;
  readonly complianceHold: boolean;
}

export const PUBLIC_API_ADAPTER_CATALOG: readonly PublicApiAdapterCatalogSpec[] = [
  {
    adapterId: "espn_nfl_scoreboard_summary",
    displayName: "ESPN NFL Scoreboard & Summary",
    registrySourceId: "espn-public-api",
    routerSourceId: "espn-public-api",
    baseUrl: "https://site.api.espn.com/apis/site/v2/sports/football/nfl",
    sports: ["nfl"],
    readOnlyResearch: false,
    complianceHold: false,
  },
  {
    adapterId: "espn_multi_sport_scoreboard",
    displayName: "ESPN Multi-Sport Scoreboard",
    registrySourceId: "espn-public-api",
    routerSourceId: "espn-public-api",
    baseUrl: "https://site.api.espn.com/apis/site/v2/sports",
    sports: ["nfl", "ncaaf", "nba", "ncaab", "mlb", "nhl", "mls"],
    readOnlyResearch: false,
    complianceHold: false,
  },
  {
    adapterId: "nflverse_github_releases",
    displayName: "nflverse GitHub Releases",
    registrySourceId: "nflverse",
    routerSourceId: "nflverse",
    baseUrl: "https://api.github.com/repos/nflverse/nflverse-data/releases",
    sports: ["nfl"],
    readOnlyResearch: false,
    complianceHold: false,
  },
  {
    adapterId: "pinnacle_arcadia_guest",
    displayName: "Pinnacle Arcadia Guest Straight Markets",
    registrySourceId: "pinnacle-arcadia-guest",
    routerSourceId: null,
    baseUrl: "https://guest.api.arcadia.pinnacle.com/0.1",
    sports: ["nfl", "nba", "nhl", "mlb", "ncaaf", "ncaab"],
    readOnlyResearch: true,
    complianceHold: false,
  },
  {
    adapterId: "draftkings_nash_public",
    displayName: "DraftKings Nash Sportscontent Public Feed",
    registrySourceId: "draftkings-nash-public",
    routerSourceId: null,
    baseUrl: "https://sportsbook-nash.draftkings.com/api/sportscontent/dkusnj/v1",
    sports: ["nfl", "nba", "nhl", "mlb", "ncaaf", "ncaab"],
    readOnlyResearch: true,
    complianceHold: false,
  },
  {
    adapterId: "prizepicks_partner_projections",
    displayName: "PrizePicks Partner Projections",
    registrySourceId: "prizepicks-partner-projections",
    routerSourceId: null,
    baseUrl: "https://partner-api.prizepicks.com/projections",
    sports: ["nfl", "nba", "nhl", "ncaaf", "mlb"],
    readOnlyResearch: true,
    complianceHold: false,
  },
  {
    adapterId: "underdog_v2_over_under",
    displayName: "Underdog Fantasy v2 Over/Under Lines",
    registrySourceId: "underdog-v2-over-under",
    routerSourceId: null,
    baseUrl: "https://api.underdogfantasy.com/v2/over_under_lines",
    sports: ["nfl", "nba", "nhl", "ncaaf", "mlb"],
    readOnlyResearch: true,
    complianceHold: false,
  },
  {
    adapterId: "open_meteo_stadium_weather",
    displayName: "Open-Meteo Stadium Forecast",
    registrySourceId: "open-meteo",
    routerSourceId: "open-meteo",
    baseUrl: "https://api.open-meteo.com/v1/forecast",
    sports: ["nfl", "ncaaf", "mlb", "mls"],
    readOnlyResearch: false,
    complianceHold: false,
  },
  {
    adapterId: "nws_api_weather_gov",
    displayName: "NOAA / NWS Weather API",
    registrySourceId: "nws-weather",
    routerSourceId: null,
    baseUrl: "https://api.weather.gov",
    sports: ["nfl", "ncaaf", "mlb", "mls"],
    readOnlyResearch: false,
    complianceHold: false,
  },
  {
    adapterId: "nhl_web_api_v1",
    displayName: "NHL Web API v1",
    registrySourceId: "nhl-web-api",
    routerSourceId: "nhl-web-api",
    baseUrl: "https://api-web.nhle.com/v1",
    sports: ["nhl"],
    readOnlyResearch: true,
    complianceHold: false,
  },
  {
    adapterId: "mlb_statsapi_v1",
    displayName: "MLB Stats API v1",
    registrySourceId: "mlb-statsapi",
    routerSourceId: "mlb-statsapi",
    baseUrl: "https://statsapi.mlb.com/api/v1",
    sports: ["mlb"],
    readOnlyResearch: true,
    complianceHold: false,
  },
  {
    adapterId: "nba_cdn_live_data",
    displayName: "NBA CDN LiveData Feed",
    registrySourceId: "nba-cdn-live-data",
    routerSourceId: null,
    baseUrl: "https://cdn.nba.com/static/json/liveData",
    sports: ["nba"],
    readOnlyResearch: true,
    complianceHold: false,
  },
  {
    adapterId: "polymarket_gamma_readonly_research",
    displayName: "Polymarket Gamma (Read-Only Research)",
    registrySourceId: "polymarket-gamma",
    routerSourceId: "polymarket-gamma",
    baseUrl: "https://gamma-api.polymarket.com",
    sports: ["nfl", "ncaaf", "nba", "ncaab", "mlb", "nhl", "mls"],
    readOnlyResearch: true,
    complianceHold: true,
  },
] as const;

export interface PublicApiHealthDescriptor {
  readonly adapterId: string;
  readonly displayName: string;
  readonly registrySourceId: string | null;
  readonly routerSourceId: string | null;
  readonly registryStatus: SourceRightsStatus | "unregistered";
  readonly cleared: boolean;
  readonly storefrontAllowed: boolean;
  readonly derivedAnalyticsAllowed: boolean;
  readonly storageAllowed: boolean;
  readonly attributionRequired: boolean;
  readonly attributionText: string | null;
  readonly readOnlyResearch: boolean;
  readonly executionEnabled: false;
  readonly requiresApiKey: false;
  readonly wafBypassPermitted: false;
  readonly failClosedReason: string | null;
  readonly sports: readonly string[];
}

export function isRegistryEntryCleared(entry: SourceRightsEntry | undefined): boolean {
  if (!entry) return false;
  if (!entry.automation_allowed) return false;
  if (entry.technical_controls_detected || entry.cease_and_desist_received) return false;
  return CLEARED_REGISTRY_STATUSES.has(entry.status);
}

function failClosedReasonFor(
  entry: SourceRightsEntry | undefined,
  complianceHold: boolean,
): string | null {
  if (complianceHold && !isRegistryEntryCleared(entry)) {
    return "COMPLIANCE_HOLD_UNREGISTERED_SOURCE";
  }
  if (!entry) return "SOURCE_NOT_REGISTERED";
  if (entry.status === "excluded") return "SOURCE_EXCLUDED";
  if (entry.status === "permission_required") return "STATUS_PERMISSION_REQUIRED";
  if (entry.status === "vendor_candidate") return "STATUS_VENDOR_CANDIDATE";
  if (entry.status === "manual_research_only") return "STATUS_MANUAL_RESEARCH_ONLY";
  if (entry.status === "blocked_technical_controls" || entry.technical_controls_detected) {
    return "TECHNICAL_CONTROLS_ACTIVE";
  }
  if (entry.cease_and_desist_received) return "CEASE_AND_DESIST";
  if (!entry.automation_allowed) return "AUTOMATION_NOT_ALLOWED";
  if (!CLEARED_REGISTRY_STATUSES.has(entry.status)) return `STATUS_${entry.status.toUpperCase()}`;
  return null;
}

function buildDescriptorFromSpec(
  spec: PublicApiAdapterCatalogSpec,
  registry: readonly SourceRightsEntry[],
): PublicApiHealthDescriptor {
  const entry = spec.registrySourceId
    ? registry.find((row) => row.source_id === spec.registrySourceId)
    : undefined;

  const entryCleared = isRegistryEntryCleared(entry);
  // Defense in depth: compliance-hold Polymarket adapter stays locked off for storefront & execution.
  const isPolymarket = spec.adapterId === "polymarket_gamma_readonly_research";
  const cleared = isPolymarket ? false : entryCleared;
  const storefrontAllowed = isPolymarket
    ? false
    : Boolean(cleared && entry?.commercial_display_allowed);
  const derivedAnalyticsAllowed = isPolymarket
    ? false
    : Boolean(cleared && entry?.derived_analytics_allowed);
  const storageAllowed = isPolymarket ? false : Boolean(cleared && entry?.storage_allowed);

  return {
    adapterId: spec.adapterId,
    displayName: spec.displayName,
    registrySourceId: spec.registrySourceId,
    routerSourceId: spec.routerSourceId,
    registryStatus: entry ? entry.status : "unregistered",
    cleared,
    storefrontAllowed,
    derivedAnalyticsAllowed,
    storageAllowed,
    attributionRequired: entry?.attribution_required ?? false,
    attributionText: entry?.attribution_text ?? null,
    readOnlyResearch: spec.readOnlyResearch,
    executionEnabled: false,
    requiresApiKey: false,
    wafBypassPermitted: false,
    failClosedReason: cleared
      ? null
      : failClosedReasonFor(entry, spec.complianceHold) ?? "COMPLIANCE_HOLD",
    sports: spec.sports,
  };
}

export function evaluatePublicApiClearance(
  adapterOrSourceId: string,
  registry: readonly SourceRightsEntry[] = SOURCE_RIGHTS_REGISTRY,
): PublicApiHealthDescriptor {
  const spec = PUBLIC_API_ADAPTER_CATALOG.find(
    (item) =>
      item.adapterId === adapterOrSourceId || item.registrySourceId === adapterOrSourceId,
  );
  if (spec) {
    return buildDescriptorFromSpec(spec, registry);
  }

  const directEntry = registry.find((row) => row.source_id === adapterOrSourceId);
  const cleared = isRegistryEntryCleared(directEntry);
  return {
    adapterId: adapterOrSourceId,
    displayName: directEntry?.source_name ?? adapterOrSourceId,
    registrySourceId: directEntry?.source_id ?? null,
    routerSourceId: null,
    registryStatus: directEntry ? directEntry.status : "unregistered",
    cleared,
    storefrontAllowed: Boolean(cleared && directEntry?.commercial_display_allowed),
    derivedAnalyticsAllowed: Boolean(cleared && directEntry?.derived_analytics_allowed),
    storageAllowed: Boolean(cleared && directEntry?.storage_allowed),
    attributionRequired: directEntry?.attribution_required ?? false,
    attributionText: directEntry?.attribution_text ?? null,
    readOnlyResearch: !cleared,
    executionEnabled: false,
    requiresApiKey: false,
    wafBypassPermitted: false,
    failClosedReason: cleared ? null : failClosedReasonFor(directEntry, false),
    sports: [],
  };
}

export function resolvePublicApiHealthDescriptors(
  registry: readonly SourceRightsEntry[] = SOURCE_RIGHTS_REGISTRY,
): readonly PublicApiHealthDescriptor[] {
  return PUBLIC_API_ADAPTER_CATALOG.map((spec) => buildDescriptorFromSpec(spec, registry));
}

export const PUBLIC_API_HEALTH_DESCRIPTORS: readonly PublicApiHealthDescriptor[] =
  resolvePublicApiHealthDescriptors(SOURCE_RIGHTS_REGISTRY);

export function getPublicApiHealthDescriptor(
  adapterId: string,
): PublicApiHealthDescriptor | undefined {
  return PUBLIC_API_HEALTH_DESCRIPTORS.find((item) => item.adapterId === adapterId);
}

export function assertPublicApiClearanceParity(
  registry: readonly SourceRightsEntry[] = SOURCE_RIGHTS_REGISTRY,
  routerSources: readonly PlatformSource[] = PLATFORM_SOURCES,
): { readonly ok: boolean; readonly mismatches: readonly string[] } {
  const descriptors = resolvePublicApiHealthDescriptors(registry);
  const mismatches: string[] = [];

  for (const desc of descriptors) {
    if (desc.adapterId === "polymarket_gamma_readonly_research") {
      if (desc.cleared || desc.storefrontAllowed || !desc.readOnlyResearch || desc.executionEnabled) {
        mismatches.push("polymarket_gamma_readonly_research violated read-only compliance hold");
      }
    }
    if (desc.routerSourceId) {
      const routerEntry = routerSources.find((row) => row.id === desc.routerSourceId);
      if (!routerEntry) {
        mismatches.push(`${desc.adapterId}: missing router entry ${desc.routerSourceId}`);
      } else if (routerEntry.cleared !== desc.cleared) {
        mismatches.push(
          `${desc.adapterId}: cleared=${String(desc.cleared)} != router(${desc.routerSourceId}).cleared=${String(routerEntry.cleared)}`,
        );
      }
    }
  }

  return { ok: mismatches.length === 0, mismatches };
}

export function getPublicApiHealthSummary(
  registry: readonly SourceRightsEntry[] = SOURCE_RIGHTS_REGISTRY,
): {
  readonly totalAdapters: number;
  readonly clearedCount: number;
  readonly failClosedCount: number;
  readonly storefrontAllowedCount: number;
  readonly researchOnlyCount: number;
  readonly adapters: readonly PublicApiHealthDescriptor[];
} {
  const adapters = resolvePublicApiHealthDescriptors(registry);
  const clearedCount = adapters.filter((a) => a.cleared).length;
  const storefrontAllowedCount = adapters.filter((a) => a.storefrontAllowed).length;
  const researchOnlyCount = adapters.filter((a) => a.readOnlyResearch).length;
  return {
    totalAdapters: adapters.length,
    clearedCount,
    failClosedCount: adapters.length - clearedCount,
    storefrontAllowedCount,
    researchOnlyCount,
    adapters,
  };
}
