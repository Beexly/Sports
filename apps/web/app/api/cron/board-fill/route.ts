/**
 * Autonomous board fill — ESPN seed + odds (Odds API + Rundown free) + signal slate.
 * In-process; no founder click. Auth: CRON_SECRET or Vercel platform cron.
 */
import { NextResponse } from "next/server";
import { cronAuthError } from "@/lib/cron/authorize";
import {
  extractForceParam,
  isNeonSleepWindow,
  neonSleepSkipResponse,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { canMintSignalPicksNow } from "@/lib/cron/noon-window-guard";
import { captureError } from "@/lib/observability/sentry";
import { runBoardFillPipeline } from "@sports/ingestion-pipeline";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const maxDuration = 300;
export const fetchCache = "force-no-store";

export async function GET(request: Request): Promise<NextResponse> {
  const denied = cronAuthError(request);
  if (denied) return denied;

  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(new Date(), extractForceParam(request))) {
    return neonSleepSkipResponse("board-fill");
  }

  const mintGate = canMintSignalPicksNow(request);

  try {
    const result = await runBoardFillPipeline({
      logPrefix: "[cron:board-fill]",
      skipSignals: !mintGate.allowed,
      skipSignalsReason: mintGate.reason,
    });
    return NextResponse.json({
      ok: result.ok,
      note: result.note,
      mintWindow: mintGate,
      quoteKeys: result.quoteKeys,
      seed: {
        ok: result.seed.ok,
        fetched: result.seed.fetched,
        upcoming: result.seed.upcoming,
        upserted: result.seed.upserted,
        skippedPast: result.seed.skippedPast,
        errors: result.seed.errors.slice(0, 8),
        note: result.seed.note,
      },
      odds: {
        ok: result.odds.ok,
        okCount: result.odds.okCount,
        totalCount: result.odds.totalCount,
        elapsedMs: result.odds.elapsedMs,
        results: result.odds.results,
      },
      signals: result.signals,
    });
  } catch (err) {
    console.error(`[cron:board-fill] ${err instanceof Error ? err.message : err}`);
    captureError(err, { path: "board-fill" });
    return NextResponse.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      { status: 500 },
    );
  }
}
