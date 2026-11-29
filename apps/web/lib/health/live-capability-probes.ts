/**
 * Shared leaf-capability probes for /api/health and the epistemic-twin
 * consumer guard (`capability-graph.ts`'s `fetchLiveCapabilityGraph`).
 *
 * Extracted verbatim from the health route so both callers share one probe
 * implementation instead of two that could silently drift apart. This module
 * performs only read-only Prisma queries the health route already ran; it
 * adds no new persistence (no Prisma `CapabilityObservation` table).
 *
 * Money-path leaf (checkout / revenue): env-only — never calls Stripe network
 * from the public health surface (no secrets leaked, no side effects).
 */

import { db } from "@sports/db";
import { classifyRefreshFreshnessQuietWindowAware } from "@/lib/data-reliability/refresh-sla";
import {
  loadSettlementHealth,
  type SettlementHealthBand,
} from "@/lib/performance/settlement-health";
import { nflverseTableCacheStats, probeNflverseSourceCurrency } from "@sports/data-ingestion";
import {
  fromHealthCheck,
  fromSettlementBand,
  unknownCapability,
  type CapabilityState,
} from "./capability-state";
import { loadBillingMoneyPosture } from "@/lib/ops/billing-money-posture";
import {
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";

export type HealthCheck = {
  status: "ok" | "error";
  detail?: string;
  lastSuccessAt?: string;
  ageMinutes?: number;
  /**
   * Age with the declared Neon quiet window discounted. Present on the
   * ingestion check only; the SLA verdict is computed from this, while
   * `ageMinutes` stays the raw age for display.
   */
  effectiveAgeMinutes?: number;
};

export interface LiveCapabilityProbeResult {
  readonly checks: Record<string, HealthCheck>;
  readonly capabilities: CapabilityState[];
}

let lastWarmHealthyProbes: LiveCapabilityProbeResult | null = null;

/** Env-only money-path leaf — maps to route:/checkout + revenue:checkout. */
export function probeCheckoutMoneyPath(
  env: Record<string, string | undefined> = process.env,
  now = new Date(),
): { checkout: CapabilityState; revenue: CapabilityState } {
  const money = loadBillingMoneyPosture(env);
  const observedAt = now.toISOString();

  let checkout: CapabilityState;
  if (!money.stripeSecretConfigured) {
    checkout = {
      capabilityId: "checkout",
      status: "unavailable",
      reason: "STRIPE_SECRET_KEY not configured — checkout cannot create sessions",
      observedAt,
      evidence: "probe",
    };
  } else if (money.envPriceSlotsConfigured === 0) {
    checkout = {
      capabilityId: "checkout",
      status: "degraded",
      reason:
        "Stripe secret present; no STRIPE_*_PRICE_ID envs — checkout depends on lookup_key resolution",
      observedAt,
      evidence: "probe",
    };
  } else {
    checkout = {
      capabilityId: "checkout",
      status: "healthy",
      reason: `Stripe secret + ${money.envPriceSlotsConfigured}/6 env price slots configured`,
      observedAt,
      evidence: "probe",
    };
  }

  let revenue: CapabilityState;
  if (!money.stripeSecretConfigured) {
    revenue = {
      capabilityId: "revenue-checkout",
      status: "unavailable",
      reason: "Stripe secret missing — revenue path cannot charge or entitle",
      observedAt,
      evidence: "probe",
    };
  } else if (!money.webhookSecretConfigured) {
    revenue = {
      capabilityId: "revenue-checkout",
      status: "degraded",
      reason:
        "Stripe secret present but webhook secret missing — sessions may create without entitlements",
      observedAt,
      evidence: "probe",
    };
  } else {
    revenue = {
      capabilityId: "revenue-checkout",
      status: "healthy",
      reason: "Stripe secret + webhook secret configured for entitlement handoff",
      observedAt,
      evidence: "probe",
    };
  }

  return { checkout, revenue };
}

export async function computeLiveCapabilityProbes(
  now: Date = new Date(),
): Promise<LiveCapabilityProbeResult> {
  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(now)) {
    if (lastWarmHealthyProbes) {
      return lastWarmHealthyProbes;
    }
    const observedAt = now.toISOString();
    const money = probeCheckoutMoneyPath(process.env, now);
    const checks: Record<string, HealthCheck> = {
      database: {
        status: "ok",
        detail: "Neon sleep window active (02:30-06:30 CT) - zero-DB autosuspend fallback",
      },
      ingestion: {
        status: "ok",
        detail: "Neon sleep window active (02:30-06:30 CT) - scheduled refresh paused",
        ageMinutes: 0,
        effectiveAgeMinutes: 0,
      },
    };
    const capabilities: CapabilityState[] = [
      {
        capabilityId: "database",
        status: "healthy",
        reason: "Neon sleep window active (02:30-06:30 CT) - autosuspend preserved",
        observedAt,
        evidence: "derived",
      },
      {
        capabilityId: "ingestion",
        status: "healthy",
        reason: "Neon sleep window active (02:30-06:30 CT) - refresh SLA paused",
        observedAt,
        evidence: "derived",
      },
      fromSettlementBand("HEALTHY"),
      {
        capabilityId: "nflverse-reports",
        status: "healthy",
        reason: "Neon sleep window active (02:30-06:30 CT) - cached nflverse posture",
        observedAt,
        evidence: "derived",
      },
      money.checkout,
      money.revenue,
    ];
    return { checks, capabilities };
  }

  const checks: Record<string, HealthCheck> = {};

  // Database check
  try {
    await db.$queryRaw`SELECT 1`;
    checks["database"] = { status: "ok" };
  } catch {
    // Do not serialize the raw DB error to this public, unauthenticated response —
    // its message discloses the internal database host/port. Static detail only;
    // the real error stays in server logs.
    checks["database"] = { status: "error", detail: "database unreachable" };
  }

  // Last ingestion run check — must be an ODDS-INSERTING SUCCESS run, not any
  // run and not merely any SUCCESS run.
  //
  // WHY `oddsInserted: { gt: 0 }` IS LOAD-BEARING. `status: "SUCCESS"` on its
  // own is a forgeable liveness signal: three writers legitimately stamp SUCCESS
  // with `oddsInserted: 0` —
  //   • ingestion-pipeline/process-sport.ts, quiet-board skip (nothing to price)
  //   • ingestion-pipeline/process-sport.ts, main path when no odds came back
  //   • data-sources/free-ingestion-run.ts, called every 2h by
  //     /api/cron/free-spine-health with `oddsInserted: 0` HARDCODED and gated
  //     only on a free ESPN score probe.
  // So a total paid-odds outage still produced a minutes-old SUCCESS row; this
  // probe computed an ingestion age near zero; `classifyHealthAlertSnapshot`
  // escalates only above 90m, so the only pager stayed silent — while stored
  // odds aged past MAX_CANDIDATE_ODDS_AGE_MS (6h) and the board emptied for
  // every paying subscriber.
  //
  // The predicate below is now identical to every other IngestionRun freshness
  // consumer, so the pager cannot disagree with the public surfaces:
  //   • lib/data-reliability/public-freshness-gate.ts  isMarketBoardOddsStale
  //   • lib/engine/load-engine-story.ts                lastSuccess
  //   • lib/statking/king-standard-loader.ts           lastIngestionRun
  //   • app/api/ops/public-surface-truth/route.ts      oddsInserting
  //
  // KNOWN CONSEQUENCE, stated rather than hidden: under free mode (no paid
  // THE_ODDS_API_KEY) there is no odds-inserting run by construction, so this
  // check reports error. That is honest — the market board is already dark in
  // free mode via isMarketBoardOddsStale. If free mode should be able to signal
  // "the free spine is alive", that belongs on its OWN capability key; never by
  // relaxing this paid-odds freshness predicate back to bare SUCCESS.
  try {
    const lastSuccessRun = await db.ingestionRun.findFirst({
      where: { status: "SUCCESS", oddsInserted: { gt: 0 } },
      orderBy: { completedAt: "desc" },
      select: { completedAt: true },
    });

    if (!lastSuccessRun || !lastSuccessRun.completedAt) {
      checks["ingestion"] = {
        status: "error",
        detail: "No odds-inserting successful runs recorded",
      };
    } else {
      // Use the shared Refresh SLA instead of a hard-coded 2h. The old 2h
      // magic number caused false 503s (the deployed fallback cron is daily,
      // schedulers jitter) and disagreed with Jarvis. See refresh-sla.ts.
      //
      // Quiet-window aware: no refresh cron is scheduled inside the declared
      // 02:30-06:30 CT Neon window, so the last success ALWAYS ages across it.
      // Counting that idle time produced a 503 for ~75 minutes every night.
      // `ageMinutes` stays raw for display; the verdict uses the effective age.
      const freshness = classifyRefreshFreshnessQuietWindowAware(
        lastSuccessRun.completedAt,
        new Date(),
      );
      const quietNote =
        freshness.quietWindowMinutes > 0
          ? `; ${freshness.effectiveAgeMinutes}m effective outside the 02:30-06:30 CT quiet window`
          : "";
      checks["ingestion"] = {
        status: freshness.status === "stale" ? "error" : "ok",
        detail: `Last success: ${lastSuccessRun.completedAt.toISOString()} (${freshness.ageMinutes}m ago${quietNote})`,
        lastSuccessAt: lastSuccessRun.completedAt.toISOString(),
        ageMinutes: freshness.ageMinutes ?? undefined,
        effectiveAgeMinutes: freshness.effectiveAgeMinutes ?? undefined,
      };
    }
  } catch {
    checks["ingestion"] = { status: "error", detail: "Failed to query" };
  }

  let settlementBand: SettlementHealthBand | null = null;
  try {
    // Same loader as ops/cron/jarvis — one grace + count definition (no drift).
    settlementBand = (await loadSettlementHealth(db, {})).health;
  } catch {
    // No evidence either way — do not guess a band.
    settlementBand = null;
  }

  // Prefer process-local OP-002 cache counters when this runtime has already
  // touched nflverse. On cold serverless isolates those counters are zero —
  // fall through to a lightweight catalog HEAD probe (completed REG floor)
  // so source:nflverse is never a static "unknown" with no evidence.
  const nflverseStats = nflverseTableCacheStats();
  let nflverseCapability: CapabilityState;
  if (nflverseStats.entries === 0 && nflverseStats.misses === 0 && nflverseStats.failures === 0) {
    try {
      const currency = await probeNflverseSourceCurrency({ timeoutMs: 4000 });
      nflverseCapability = {
        capabilityId: "nflverse-reports",
        status: currency.ok ? "healthy" : "unavailable",
        reason: currency.reason,
        observedAt: currency.probedAt,
        evidence: "probe",
      };
    } catch (err) {
      nflverseCapability = unknownCapability(
        "nflverse-reports",
        `currency probe threw: ${err instanceof Error ? err.message : String(err)}`,
      );
    }
  } else if (nflverseStats.failures > 0 && nflverseStats.entries === 0) {
    nflverseCapability = {
      capabilityId: "nflverse-reports",
      status: "unavailable",
      reason: "nflverse table fetches have failed in this runtime with no cached data",
      observedAt: new Date().toISOString(),
      evidence: "derived",
    };
  } else if (nflverseStats.failures > 0 && nflverseStats.entries > 0) {
    nflverseCapability = {
      capabilityId: "nflverse-reports",
      status: "degraded",
      reason: "some nflverse table fetches have failed in this runtime alongside cached data",
      observedAt: new Date().toISOString(),
      evidence: "derived",
    };
  } else {
    nflverseCapability = {
      capabilityId: "nflverse-reports",
      status: "healthy",
      reason: "nflverse table fetches have succeeded in this runtime",
      observedAt: new Date().toISOString(),
      evidence: "derived",
    };
  }

  const money = probeCheckoutMoneyPath();

  const capabilities: CapabilityState[] = [
    fromHealthCheck(
      "database",
      checks["database"]?.status ?? "error",
      checks["database"]?.status === "ok" ? "database ping succeeded" : "database ping failed"
    ),
    fromHealthCheck(
      "ingestion",
      checks["ingestion"]?.status ?? "error",
      checks["ingestion"]?.status === "ok"
        ? "last successful ingestion run is within the freshness SLA"
        : "last successful ingestion run is missing or stale"
    ),
    settlementBand !== null
      ? fromSettlementBand(settlementBand)
      : unknownCapability("settlement", "settlement health could not be determined"),
    nflverseCapability,
    money.checkout,
    money.revenue,
  ];

  const result: LiveCapabilityProbeResult = { checks, capabilities };
  if (Object.values(checks).every((c) => c.status === "ok")) {
    lastWarmHealthyProbes = result;
  }
  return result;
}
