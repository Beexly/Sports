/**
 * Pure read-only storefront, AI gateway, cloud budget, and filing deadline probe.
 * Feeds owner-gated advisories into planAutonomyCycle(); never executes actions.
 */

import { LIVE_PACKAGE_CATALOG, type PickPackageOffering } from "@/lib/packages/catalog";
import { isPackWindowOpen } from "@/lib/packages/current-slate-meta";

export interface StorefrontAndCloudObservation {
  readonly whopApiKeyPresent: boolean;
  readonly whopPaidCheckoutGapCount: number;
  readonly settledPackStillForSaleCount?: number;
  readonly evScannerFresh?: boolean;
  readonly aiGatewayKeyPresent: boolean;
  readonly nousFreePromoExpiringOrExpired: boolean;
  readonly cloudOrCronDriftDetected: boolean;
  readonly cloudDriftDetail: string | null;
  readonly imminentFilingDeadlines: readonly string[];
  /** Pure read-only GCP Gemini Agent Platform (ACT / AgentGateway / UAP V2 / Model Armor) drift probe. */
  readonly agentPlatformGovernanceDriftDetected?: boolean;
  readonly agentPlatformGovernanceDriftDetail?: string | null;
  /** Active MCP connector count loaded into workspace/agent context (budget <= 12). */
  readonly activeMcpConnectorCount?: number | null;
}

const TRACKED_DEADLINES: ReadonlyArray<{
  readonly id: string;
  readonly isoDate: string;
  readonly warnDays?: number;
}> = [
  { id: "Mozilla-Human-Scale-AI-2026-11-20", isoDate: "2026-11-21T07:59:00Z", warnDays: 10 },
  { id: "PostHog-Startup-50k-Credits-Expiry-2026-11-29", isoDate: "2026-11-29T23:59:00Z", warnDays: 10 },
  { id: "Nova-Higgsfield-218-Credits-Expiry-2026-12-06", isoDate: "2026-12-06T23:59:00Z", warnDays: 14 },
  { id: "TX-SOS-GSI-Cure-15043440630001-2026-12-10", isoDate: "2026-12-10T23:59:00Z", warnDays: 10 },
  { id: "DOE-SBIR-2026-12-16", isoDate: "2026-12-16T23:59:00Z", warnDays: 10 },
  { id: "Snowflake-400-Credits-Trial-Expiry-2026-12-26", isoDate: "2026-12-26T23:59:00Z", warnDays: 10 },
];

const NOUS_FREE_PROMO_CUTOFF_MS = Date.parse("2026-11-23T15:00:00Z");

export function probeStorefrontAndCloudHealth(params: {
  readonly now?: Date;
  readonly env?: Record<string, string | undefined>;
  readonly catalog?: readonly PickPackageOffering[];
} = {}): StorefrontAndCloudObservation {
  const now = params.now ?? new Date();
  const nowMs = now.getTime();
  const env = params.env ?? process.env;
  const catalog = params.catalog ?? LIVE_PACKAGE_CATALOG;

  const whopApiKeyPresent = Boolean((env["WHOP_API_KEY"] ?? "").trim());
  const whopEnvKeys = [
    "WHOP_CHECKOUT_PRIMETIME_STANDARD",
    "WHOP_CHECKOUT_SUNDAY_STANDARD",
    "WHOP_CHECKOUT_MEMBERSHIP_FOUNDING",
  ];
  const missingWhopUrls = whopEnvKeys.filter((k) => !(env[k] ?? "").trim()).length;
  const settledPackStillForSaleCount = catalog.filter((p) => {
    const expiredByBadge = /^FINAL\b/i.test(p.badge ?? "");
    const maybeWindowEndsUtc = (p as { readonly windowEndsUtc?: string }).windowEndsUtc;
    const expiredByWindow = maybeWindowEndsUtc
      ? nowMs >= Date.parse(maybeWindowEndsUtc)
      : Boolean(expiredByBadge && !isPackWindowOpen(p.windowSlot, now));
    return (expiredByBadge || expiredByWindow) && p.forSale !== false;
  }).length;

  const aiGatewayKeyPresent = Boolean(
    (env["AI_GATEWAY_API_KEY"] ?? env["VERCEL_AI_GATEWAY_API_KEY"] ?? "").trim(),
  );

  // Warn 96 hours (4 days) before Nous qwen4-max:free expires or after expiry without AI Gateway
  const nousFreePromoExpiringOrExpired =
    nowMs >= NOUS_FREE_PROMO_CUTOFF_MS - 96 * 3600 * 1000 && !aiGatewayKeyPresent;

  const cloudOrCronDriftDetected = env["GSE_CLOUD_CRON_DRIFT"]?.trim().toLowerCase() === "true";
  const cloudDriftDetail = cloudOrCronDriftDetected
    ? env["GSE_CLOUD_CRON_DRIFT_DETAIL"] ?? "Cloud or Hermes cron drift reported by env probe."
    : null;

  const agentPlatformGovernanceDriftDetected =
    env["GSE_AGENT_PLATFORM_DRIFT"]?.trim().toLowerCase() === "true";
  const agentPlatformGovernanceDriftDetail = agentPlatformGovernanceDriftDetected
    ? env["GSE_AGENT_PLATFORM_DRIFT_DETAIL"] ??
      "GCP Gemini Agent Platform governance drift detected (ACT/AgentGateway/UAP V2/Model Armor fail-closed check)."
    : null;

  const rawMcpCount = (env["GSE_ACTIVE_MCP_CONNECTORS"] ?? "").trim();
  const parsedMcpCount = rawMcpCount ? Number.parseInt(rawMcpCount, 10) : NaN;
  const activeMcpConnectorCount = Number.isFinite(parsedMcpCount) ? parsedMcpCount : null;

  const imminentFilingDeadlines: string[] = [];
  for (const d of TRACKED_DEADLINES) {
    const msLeft = Date.parse(d.isoDate) - nowMs;
    const warnDays = d.warnDays ?? 10;
    if (msLeft > -6 * 3600 * 1000 && msLeft <= warnDays * 24 * 3600 * 1000) {
      imminentFilingDeadlines.push(d.id);
    }
  }

  return {
    whopApiKeyPresent,
    whopPaidCheckoutGapCount: missingWhopUrls,
    settledPackStillForSaleCount,
    aiGatewayKeyPresent,
    nousFreePromoExpiringOrExpired,
    cloudOrCronDriftDetected,
    cloudDriftDetail,
    imminentFilingDeadlines,
    agentPlatformGovernanceDriftDetected,
    agentPlatformGovernanceDriftDetail,
    activeMcpConnectorCount,
  };
}
