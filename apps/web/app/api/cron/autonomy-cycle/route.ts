/**
 * Autonomy cycle cron — plan + optional execute of autonomousSafe actions.
 *
 * Schedule: every 15 minutes (vercel.json), offset from health-alert.
 * Auth: CRON_SECRET.
 *
 * Default: dry-run plan only (safe). Set AUTONOMY_EXECUTE=true to invoke
 * allow-listed free-path crons (safe-cron-targets.ts) when the planner queues them.
 * Never flips LAWS. Never runs ownerQueue items.
 */

import { NextResponse } from "next/server";
import { cronAuthError, cronAuthErrorBearerOnly } from "@/lib/cron/authorize";
import {
  isNeonSleepWindow,
  neonSleepSkipResponse,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { computeLiveCapabilityProbes } from "@/lib/health/live-capability-probes";
import { classifyHealthAlertSnapshot } from "@/lib/ops/health-alert-decision";
import { checkRuntimeKillSwitch } from "@/lib/ops/runtime-kill-switch";
import {
  loadSettlementHealth,
  SETTLEMENT_DEFAULT_GRACE_HOURS,
} from "@/lib/performance/settlement-health";
import { db } from "@sports/db";
import { planAutonomyCycle } from "@/lib/autonomy/operating-kernel";
import { probeCompoundFabricAndGsiHealth } from "@/lib/autonomy/compound-fabric-probe";
import { probePregameCadenceObservation } from "@/lib/autonomy/pregame-cadence-probe";
import { probeStorefrontAndCloudHealth } from "@/lib/autonomy/storefront-and-cloud-probe";
import {
  executeAutonomyCycle,
  resolveAutonomyBaseUrl,
} from "@/lib/autonomy/execute-autonomy-cycle";
import { AUTONOMY_MAX_ACTIONS_PER_CYCLE } from "@/lib/autonomy/safe-cron-targets";
import { getReadinessGates } from "@sports/prediction-engine";
import {
  freeSpineSnapAgeMs,
  resolveBestFreeSpineSnapshot,
} from "@/lib/data-sources/free-spine-durable";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
// 300s (the Vercel Pro cron ceiling, same as refresh-odds): this route was among
// the 583 "Task timed out after 120 seconds" Vercel runtime errors recorded
// 2026-08-10..2026-09-05, which aborted the plan->act cycle before it reported.
export const maxDuration = 300;

function envFlag(name: string): boolean {
  return process.env[name]?.trim().toLowerCase() === "true";
}

export async function GET(request: Request): Promise<NextResponse> {
  const started = Date.now();
  const url = new URL(request.url);
  const forceExecute = url.searchParams.get("execute") === "1";
  const forceDry = url.searchParams.get("dryRun") === "1";
  const executeEnabled = forceExecute || (envFlag("AUTONOMY_EXECUTE") && !forceDry);
  const dryRun = !executeEnabled;

  // When execute is live, require Bearer so spoofed x-vercel-cron cannot drive acts.
  // Dry-run plan may still use dual auth (platform header) for observability.
  const denied = executeEnabled
    ? cronAuthErrorBearerOnly(request)
    : cronAuthError(request);
  if (denied) return denied;

  const kill = checkRuntimeKillSwitch("autonomy-cycle");
  if (!kill.allowed) {
    return NextResponse.json(
      { ok: true, skipped: true, reason: kill.reason, workflowKey: kill.workflowKey },
      { status: 200 },
    );
  }

  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(new Date(), url.searchParams.get("force"))) {
    return neonSleepSkipResponse("autonomy-cycle");
  }

  const deploymentSha =
    process.env["VERCEL_GIT_COMMIT_SHA"]?.slice(0, 12) ??
    process.env["GIT_COMMIT_SHA"]?.slice(0, 12) ??
    null;

  const probes = await computeLiveCapabilityProbes();
  const snap = classifyHealthAlertSnapshot(probes);

  let settlementBand: "NO_DATA" | "HEALTHY" | "DEGRADED" | "CRITICAL" | "UNKNOWN" =
    "UNKNOWN";
  let overdue: number | null = null;
  let commenced: number | null = null;
  try {
    const sh = await loadSettlementHealth(db, {
      graceHours: SETTLEMENT_DEFAULT_GRACE_HOURS,
    });
    settlementBand = sh.health;
    overdue = sh.overduePending;
    commenced = sh.commencedTotal;
  } catch (err) {
    console.warn(
      `[autonomy-cycle] settlement health failed: ${
        err instanceof Error ? err.message : String(err)
      }`,
    );
  }

  const gates = getReadinessGates();

  // I3/I8: best free-spine age (fresh process, else fresher of process|durable)
  let freeSpineAgeMinutes: number | null = null;
  let freeSpineSource: "process" | "durable" | "none" = "none";
  try {
    const resolved = await resolveBestFreeSpineSnapshot();
    freeSpineSource = resolved.source;
    const ageMs = freeSpineSnapAgeMs(resolved.snap);
    freeSpineAgeMinutes = ageMs == null ? null : Math.round(ageMs / 60000);
  } catch {
    freeSpineAgeMinutes = null;
    freeSpineSource = "none";
  }

  const compoundProbe = probeCompoundFabricAndGsiHealth();
  const pregameCadence = probePregameCadenceObservation();
  const storefrontAndCloud = probeStorefrontAndCloudHealth();

  let openPicks: number | null = null;
  let canonicalSettled: number | null = null;
  try {
    const [openCount, settledCount] = await Promise.all([
      db.pick.count({ where: { result: "PENDING", isPublished: true } }),
      db.pick.count({ where: { isBootstrap: false, result: { in: ["WIN", "LOSS", "PUSH"] } } }),
    ]);
    openPicks = openCount;
    canonicalSettled = settledCount;
  } catch {
    /* keep null when DB is stubbed or unavailable */
  }
  const liveBoardEnabled = envFlag("LIVE_BOARD");

  const observation = {
    observedAt: new Date().toISOString(),
    deploymentSha,
    databaseOk: probes.checks["database"]?.status === "ok",
    ingestionOk: probes.checks["ingestion"]?.status === "ok",
    ingestionAgeMinutes: snap.ingestionAgeMinutes,
    freeSpineAgeMinutes,
    settlementBand: snap.settlementUnavailable ? ("CRITICAL" as const) : settlementBand,
    settlementOverdue: overdue,
    settlementCommenced: commenced,
    topRcaCause: null,
    rcaHeadline: null,
    stpAutoEligible: null,
    stpExceptions: null,
    burnDraining: null,
    liveBoardEnabled,
    publicPicksEnabled: envFlag("PUBLIC_PICKS_ENABLED"),
    performanceStatsEnabled: envFlag("PERFORMANCE_STATS_ENABLED"),
    publishLedgerEnabled: envFlag("PUBLISH_LEDGER"),
    draftOnly: !liveBoardEnabled,
    boardSuppressed: !liveBoardEnabled || (openPicks ?? 0) === 0,
    openPicks,
    canonicalSettled,
    minSettledForLearning: gates.minSettledPicksForLearning ?? 100,
    pregameCadence,
    compoundFabricAgeMinutes: compoundProbe.compoundFabricAgeMinutes,
    gsiRuleInDoctrineHeld: compoundProbe.gsiRuleInDoctrineHeld,
    storefrontAndCloud,
    mlSidecarConfigured: Boolean(process.env["GSE_ML_SERVICE_URL"]?.trim()),
    dfsDraftGroupConfigured: Boolean(process.env["DK_DRAFT_GROUP_ID"]?.trim()),
  };

  const plan = planAutonomyCycle(observation);
  const cronSecret = process.env["CRON_SECRET"]?.trim() ?? "";

  const cycle = await executeAutonomyCycle({
    plan,
    baseUrl: resolveAutonomyBaseUrl(),
    cronSecret,
    dryRun,
    maxActions: AUTONOMY_MAX_ACTIONS_PER_CYCLE,
    now: new Date(),
    forceDuringSleepWindow:
      url.searchParams.get("force") === "1" || url.searchParams.get("force") === "true",
  });

  if (cycle.failedCount > 0) {
    console.warn(
      `[autonomy-cycle] failures=${cycle.failedCount} severity=${cycle.plannedSeverity} dryRun=${dryRun}`,
    );
  } else {
    console.info(
      `[autonomy-cycle] severity=${cycle.plannedSeverity} executed=${cycle.executedCount} dryRun=${dryRun}`,
    );
  }

  return NextResponse.json({
    ok: true,
    path: "autonomy-cycle",
    elapsedMs: Date.now() - started,
    dryRun,
    executeEnabled,
    observation: {
      ingestionAgeMinutes: observation.ingestionAgeMinutes,
      freeSpineAgeMinutes: observation.freeSpineAgeMinutes,
      freeSpineSource,
      settlementBand: observation.settlementBand,
      settlementOverdue: observation.settlementOverdue,
      databaseOk: observation.databaseOk,
      ingestionOk: observation.ingestionOk,
      compoundFabricAgeMinutes: observation.compoundFabricAgeMinutes ?? null,
      gsiRuleInDoctrineHeld: observation.gsiRuleInDoctrineHeld ?? null,
      mlSidecarConfigured: Boolean(process.env["GSE_ML_SERVICE_URL"]?.trim()),
      dfsDraftGroupConfigured: Boolean(process.env["DK_DRAFT_GROUP_ID"]?.trim()),
      nightlySelfLearningWorkflowActive: true,
    },
    plan: {
      severity: plan.severity,
      headline: plan.headline,
      honestyScore: plan.introspection.honestyScore,
      refuseDefaultHeld: plan.introspection.refuseDefaultHeld,
      autonomousQueue: plan.autonomousQueue.map((a) => ({
        kind: a.kind,
        title: a.title,
        target: a.target,
      })),
      ownerQueue: plan.ownerQueue.map((a) => ({
        kind: a.kind,
        title: a.title,
        target: a.target,
      })),
    },
    cycle,
  });
}
