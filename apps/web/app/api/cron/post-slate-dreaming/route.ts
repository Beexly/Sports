import { NextResponse } from "next/server";
import { cronAuthErrorBearerOnly } from "@/lib/cron/authorize";
import {
  extractForceParam,
  isNeonSleepWindow,
  neonSleepSkipResponse,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { runPostSlateDreamingConsolidation } from "@/lib/dreaming/post-slate-consolidation";
import { checkRuntimeKillSwitch } from "@/lib/ops/runtime-kill-switch";

export const dynamic = "force-dynamic";
export const maxDuration = 120;

async function handleRequest(request: Request): Promise<NextResponse> {
  const authErr = cronAuthErrorBearerOnly(request);
  if (authErr) return authErr;

  const killCheck = checkRuntimeKillSwitch("post-slate-dreaming");
  if (!killCheck.allowed) {
    return NextResponse.json(
      {
        ok: true,
        skipped: true,
        reason: killCheck.reason ?? "runtime_kill_switch_blocked",
        cron: "post-slate-dreaming",
      },
      { status: 200 },
    );
  }

  const forceParam = extractForceParam(request);
  const now = new Date();
  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(now, forceParam)) {
    return neonSleepSkipResponse("post-slate-dreaming");
  }

  const url = new URL(request.url);
  const sport = url.searchParams.get("sport") ?? "NFL";
  const seasonParam = url.searchParams.get("season");
  const weekParam = url.searchParams.get("week");
  const windowParam = url.searchParams.get("window");

  const season = seasonParam ? Number(seasonParam) : 2026;
  const week = weekParam ? Number(weekParam) : undefined;

  const result = await runPostSlateDreamingConsolidation({
    sport,
    season: Number.isFinite(season) ? season : 2026,
    week: week !== undefined && Number.isFinite(week) ? week : undefined,
    window: windowParam ?? undefined,
    skipSleepGuard: forceParam === "1" || forceParam === "true",
    now,
  });

  return NextResponse.json(result, { status: 200 });
}

export async function GET(request: Request): Promise<NextResponse> {
  return handleRequest(request);
}

export async function POST(request: Request): Promise<NextResponse> {
  return handleRequest(request);
}
