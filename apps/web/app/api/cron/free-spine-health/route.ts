/**
 * Free multi-source spine health — AI-first, no Odds key.
 * Probes free score chains + freeCoverage matrix without inventing data.
 * Auth: CRON_SECRET. Schedule: every 2h (vercel.json) so SUCCESS stays under REFRESH_STALE 240m.
 *
 * Also records an honest IngestionRun SUCCESS when the probe completes so
 * /api/health recovers under free mode (no paid THE_ODDS_API_KEY required).
 *
 * I3/I8: writes process-local free-spine-cache + Neon durable snapshot
 * (JarvisMemoryEvent) so cold isolates still score multi-source probes.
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
import { ALL_SPORTS, freeCoverageMatrix, redundancyGaps } from "@/lib/data-sources/source-router";
import { fetchScoresMultiSource, scoreSourceChain } from "@/lib/data-sources/multi-source-scores";
import { buildWorldClassReadiness } from "@/lib/platform/world-class-readiness";
import { writeFreeSpineCache } from "@/lib/data-sources/free-spine-cache";
import { persistFreeSpineSnapshot } from "@/lib/data-sources/free-spine-durable";
import { recordFreeIngestionRun } from "@/lib/data-sources/free-ingestion-run";
import { probeNflverseSourceCurrency } from "@sports/data-ingestion";
import { captureError } from "@/lib/observability/sentry";
import { resolveOddsApiKey, resolveRundownApiKey } from "@sports/data-ingestion";
import { runBoardFillPipeline } from "@sports/ingestion-pipeline";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const maxDuration = 300;

export async function GET(request: Request): Promise<NextResponse> {
  const denied = cronAuthError(request);
  if (denied) return denied;

  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(new Date(), extractForceParam(request))) {
    return neonSleepSkipResponse("free-spine-health");
  }

  const started = Date.now();
  // Probe each sport once (network), in parallel — free path, no Odds key.
  // Failures are reported, not fatal. Parallel keeps wall-clock under maxDuration.
  const live = await Promise.all(
    ALL_SPORTS.map(async (sport) => {
      try {
        const r = await Promise.race([
          fetchScoresMultiSource(sport),
          new Promise<never>((_, reject) =>
            setTimeout(() => reject(new Error(`probe timeout 25s: ${sport}`)), 25_000),
          ),
        ]);
        return {
          sport,
          chain: [...scoreSourceChain(sport)],
          used: r.used,
          games: r.games.length,
          failover: r.failover,
          errors: [...r.errors],
        };
      } catch (e) {
        return {
          sport,
          chain: [...scoreSourceChain(sport)],
          used: null as string | null,
          games: 0,
          failover: true,
          errors: [e instanceof Error ? e.message : String(e)],
        };
      }
    }),
  );


  const matrix = freeCoverageMatrix();
  const gaps = redundancyGaps(2).filter((g) =>
    ["scores", "results", "odds", "player_stats", "weather"].includes(g.need),
  );
  const readiness = buildWorldClassReadiness();

  const freeCovered = matrix.filter((r) => r.freeCovers).length;
  const requireSpend = matrix.filter((r) => r.mustSpend).length;
  const sportsWithGames = live.filter((s) => s.games > 0).length;
  const hardFailures = live.filter((s) => s.used === null && s.errors.length > 0).length;
  const probeFailed = live.length > 0 && sportsWithGames === 0 && hardFailures === live.length;

  const snap = {
    probedAt: new Date().toISOString(),
    sportsProbed: live.length,
    sportsWithGames,
    criticalGaps: gaps.length,
    requireSpend,
    freeCovered,
    live: live.map((s) => ({
      sport: s.sport,
      used: s.used,
      games: s.games,
      failover: s.failover,
    })),
  };

  writeFreeSpineCache(snap);

  // I3: Neon-backed so cold cockpit isolates do not see empty RAM as Critical.
  const durableWrite = await persistFreeSpineSnapshot(snap);
  if (durableWrite === "error") {
    captureError(new Error("free-spine durable persist failed"), {
      path: "free-spine-health",
      stage: "persistFreeSpineSnapshot",
    });
  }

  // Durable evidence for /api/health — free mode must not leave lastSuccess frozen.
  const ingestionRun = await recordFreeIngestionRun({
    sport: "free-spine",
    gamesUpserted: sportsWithGames,
    oddsInserted: 0,
    failed: probeFailed,
    // Keep the per-sport errors (HTTP status / timeout text) so a 403 from the
    // deployment's egress is distinguishable from a timeout in the durable row.
    errorMessage: probeFailed
      ? `free-spine probe: all ${live.length} sports failed to return games; ` +
        live
          .slice(0, 7)
          .map((s) => `${s.sport}: ${s.errors[0] ?? "no error text"}`)
          .join(" | ")
          .slice(0, 900)
      : null,
  });

  // Lightweight nflverse currency (catalog HEAD) — evidence for operators +
  // free-spine response. Health route also probes independently; this stamps
  // the same season floor so logs stay aligned. Never invents currency.
  let nflverseCurrency: Awaited<ReturnType<typeof probeNflverseSourceCurrency>> | null = null;
  try {
    nflverseCurrency = await probeNflverseSourceCurrency({ timeoutMs: 4000 });
  } catch (err) {
    captureError(err, { path: "free-spine-health", stage: "nflverse-currency" });
    console.warn(
      `[free-spine-health] nflverse currency probe failed: ${
        err instanceof Error ? err.message : String(err)
      }`,
    );
  }

  if (probeFailed) {
    captureError(new Error("free-spine probe: all sports failed"), {
      path: "free-spine-health",
      hardFailures,
      sportsProbed: live.length,
    });
  }

  if (!ingestionRun) {
    captureError(new Error("free-spine failed to record IngestionRun"), {
      path: "free-spine-health",
      stage: "recordFreeIngestionRun",
      probeFailed,
    });
  }

  const mintGate = canMintSignalPicksNow(request);
  // Autonomous board fill when quote keys exist (no founder click; same process).
  let boardFill: Awaited<ReturnType<typeof runBoardFillPipeline>> | null = null;
  try {
    const hasOdds = Boolean(resolveOddsApiKey()) || Boolean(resolveRundownApiKey());
    if (hasOdds || true /* always attempt signal path */) {
      // Always attempt board fill; signal minting stays gated to canonical Noon/T-90m cadence.
      boardFill = await runBoardFillPipeline({
        logPrefix: "[cron:free-spine:board-fill]",
        skipSignals: !mintGate.allowed,
        skipSignalsReason: mintGate.reason,
      });
    }
  } catch (bfErr) {
    captureError(bfErr, { path: "free-spine-health", stage: "board-fill" });
    console.warn(
      `[free-spine-health] board-fill failed: ${bfErr instanceof Error ? bfErr.message : bfErr}`,
    );
  }

  // The probe's success IS the cron's success. A total probe failure (every
  // sport empty + hard-failed) is the exact "silent no-op" failure class P15-07
  // targets: returning 200 + ok:true here would make the platform scheduler
  // and any Sentry-less local deploy believe the run succeeded. Surface a real
  // 503 so failure is observable even without alerting infra wired. boardFill
  // failure above stays best-effort (it has captureError).
  if (probeFailed) {
    return NextResponse.json(
      {
        ok: false,
        path: "free-spine-health",
        status: "probe_failed",
        probeFailed: true,
        error: `free-spine probe: all ${live.length} sports failed to return games`,
        oddsApiRequired: false as const,
        elapsedMs: Date.now() - started,
        live,
        summary: {
          freeCovered,
          requireSpend,
          criticalGaps: gaps.length,
          sportsProbed: live.length,
          sportsWithGames,
        },
      },
      { status: 503 },
    );
  }

  return NextResponse.json({
    boardFill,

    ok: true,
    path: "free-spine-health",
    oddsApiRequired: false as const,
    elapsedMs: Date.now() - started,
    live,
    summary: {
      freeCovered,
      requireSpend,
      criticalGaps: gaps.length,
      sportsProbed: live.length,
      sportsWithGames,
    },
    gaps: gaps.slice(0, 20),
    readinessLanes: readiness.lanes.map((l) => ({
      lane: l.lane,
      status: l.status,
      summary: l.summary,
    })),
    agentPrime: readiness.agentPrime,
    ingestionRun,
    durableWrite,
    nflverseCurrency,
  });
}
