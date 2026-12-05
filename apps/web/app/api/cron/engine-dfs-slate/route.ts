/**
 * GET /api/cron/engine-dfs-slate
 *
 * The end-to-end receipt for the total-signal wiring: build the DFS slate from
 * MEASURED engine data and report what it actually produced. This is the call
 * site `registerDfsSlateProvider` never had.
 *
 * READ-ONLY. It writes nothing and flips nothing. Two reasons, both from this
 * repo's own history:
 *   - `gate_decisions` had three readers and no writer for 94 days, which is
 *     the standing lesson: a write path deserves its own review, not a side
 *     effect of a reporting job.
 *   - DFS_PROVIDER is a founder-only env flag (law 3). This route REPORTS
 *     whether the live path would be reachable; it does not set it.
 *
 * The report states plainly which parts of the slate are measured and which
 * are not, because three of the optimizer's inputs are not yet real:
 * salary (no licensed feed), ownership (not derivable), and the adjustment
 * magnitudes (uncalibrated until a backtest replaces them).
 */
import { NextRequest, NextResponse } from "next/server";
import { cronAuthError } from "@/lib/cron/authorize";
import { captureError } from "@/lib/observability/sentry";
import { checkRuntimeKillSwitch } from "@/lib/ops/runtime-kill-switch";
import { isLiveDfs, resolveDfsSlateProvider } from "@/lib/integrations/dfs";
import { isConfigured } from "@/lib/integrations/providers";
import {
  buildEngineSlate,
  fetchLiveDraftKingsSalaryMap,
  registerEngineDfsProvider,
  type EngineSlateReport,
} from "@/lib/fantasy/engine-slate";
import { fetchDfsOptimizePortfolio } from "@sports/prediction-engine/src/ensemble/remote-model-client";

export const dynamic = "force-dynamic";
export const maxDuration = 60;
const MAX_TAKE = 20;

export async function GET(request: NextRequest): Promise<NextResponse> {
  const auth = cronAuthError(request);
  if (auth) return auth;

  const kill = checkRuntimeKillSwitch("engine-dfs-slate");
  if (!kill.allowed) {
    return NextResponse.json(
      { ok: true, skipped: true, reason: kill.reason, workflowKey: kill.workflowKey },
      { status: 200 },
    );
  }

  const now = new Date().toISOString();
  const draftGroupId =
    request.nextUrl.searchParams.get("draftGroupId")?.trim() ||
    process.env["DK_DRAFT_GROUP_ID"]?.trim() ||
    undefined;

  // Read-only: count what IS available so the report can say "0 projections"
  // honestly rather than because a query failed.
  let season = new Date().getUTCFullYear();
  let week = 0;
  try {
    const { db } = await import("@sports/db");
    const latest = await db.playerGameStat.findFirst({
      orderBy: [{ season: "desc" }, { week: "desc" }],
      select: { season: true, week: true },
    });
    if (latest) {
      season = latest.season;
      week = latest.week;
    }
  } catch (err) {
    captureError(err, { route: "cron/engine-dfs-slate" });
  }

  const liveSalaries = draftGroupId ? await fetchLiveDraftKingsSalaryMap(draftGroupId) : null;

  let report: EngineSlateReport;
  try {
    report = await buildEngineSlate({
      season,
      week,
      now,
      draftGroupId,
      salaryByPlayerName: liveSalaries?.ok ? liveSalaries.byName : undefined,
      salaryByPlayerId: liveSalaries?.ok ? liveSalaries.byId : undefined,
    });
  } catch (err) {
    captureError(err, { route: "cron/engine-dfs-slate" });
    return NextResponse.json(
      {
        success: false,
        error: "slate build failed",
        season,
        week,
        note: "An empty slate is the honest failure; the sample slate is never substituted here.",
      },
      { status: 200 },
    );
  }

  let optimized50ManLineups: unknown = null;
  const mlUrl = process.env["GSE_ML_SERVICE_URL"]?.trim();
  if (mlUrl && report.salaryIsReal && report.players.length >= 9) {
    const res = await fetchDfsOptimizePortfolio(mlUrl, {
      contest_mode: "50man",
      num_lineups: 3,
      players: report.players.slice(0, 180).map((p) => ({
        player_id: p.id,
        name: p.name,
        team: p.team,
        opponent: p.opp,
        positions: [p.pos],
        salary: p.salary,
        projected_points: p.proj,
        projected_ownership: p.own,
        ceiling_points: p.ceiling,
      })),
    });
    if (res.ok) {
      optimized50ManLineups = res.data.lineups;
    }
  }

  if (isConfigured("dfs", process.env)) {
    const handle = registerEngineDfsProvider({ season, week, now });
    handle.cache = report;
  }

  const provider = resolveDfsSlateProvider();
  return NextResponse.json({
    success: true,
    generatedAt: now,
    season,
    week,
    draftGroupId: draftGroupId ?? null,
    players: report.players.length,
    dropped: report.dropped.length,
    optimized50ManLineups,
    sample: report.players.slice(0, MAX_TAKE).map((p) => ({
      name: p.name,
      pos: p.pos,
      team: p.team,
      proj: p.proj,
      floor: p.floor,
      ceiling: p.ceiling,
      salary: p.salary,
    })),
    // THE HONESTY BLOCK: what is measured and what is not.
    provenance: {
      projection: `MEASURED mean fantasyPointsPpr over the last ${report.window} real games`,
      floorCeiling: `MEASURED observed min/max in the same ${report.window}-game window`,
      salary: report.salaryIsReal
        ? "live DraftKings public draftgroup salary feed"
        : "UNAVAILABLE - no draftGroupId salary feed loaded; empty slate returned fail-closed",
      ownership: report.ownershipIsAssumed
        ? "ASSUMED neutral 0.5 - not derivable from any repo source, the tournament edge depends on it"
        : "projected",
      adjustments: report.adjustmentsCalibrated
        ? "calibrated magnitudes supplied"
        : `UNCALIBRATED defaults - ${report.adjustmentCount} adjustment(s) computed and reported but NOT applied to any projection`,
    },
    gate: {
      // Law 3: reported, never set.
      dfsProviderEnvSet: Boolean(process.env["DFS_PROVIDER"]?.trim()),
      isLiveDfsNow: isLiveDfs(),
      activeProvider: provider.name,
      note: "DFS_PROVIDER is founder-only. Until it is set, activeDfsSlate() returns the illustrative slate by design.",
    },
    droppedSample: report.dropped.slice(0, MAX_TAKE),
  });
}
