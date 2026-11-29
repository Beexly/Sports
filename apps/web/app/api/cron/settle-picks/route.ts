/**
 * Vercel cron — settle completed games. Hourly (`20 * * * *`).
 *
 * Law (apps/web/lib/settlement/path-select.ts, since 2026-09-02): the FREE
 * grader runs first on every cycle — ESPN finals plus registered consensus
 * sources, team+date matching, DISPUTED/AMBIGUOUS holds — followed by the
 * stale backfill. When THE_ODDS_API_KEY is present the paid `settleSport`
 * pass runs afterwards as a SUPPLEMENT for anything still PENDING; when it
 * fails (dead key, provider outage) the cycle is still `ok` because the free
 * pass already graded, and the failure is reported in `paidSupplement` and
 * captured to Sentry. `?path=free` skips the supplement. oddsApiRequired is
 * false forever.
 *
 * Zero-sit lane (WP-29, C-106; founder policy 2026-09-05: no pick ever sits):
 * after every grader has run, apps/web/lib/settlement/zero-sit-lane.ts
 * unpublishes stale published PENDING picks on unstarted games and VOIDs, with
 * an RCA code on the outbox event, any PENDING pick more than 24h past kickoff
 * that no grader can settle (no final, fixture absent, ambiguous names, or a
 * cross-path score conflict). Its counts ride on this response as `zeroSit`.
 *
 * Why free-first: from 2026-08-24 to 2026-09-02 a deactivated key made the
 * paid branch run alone and throw every hour, so nothing graded for 9 days
 * while ESPN had every final. Ordering the graders by cost-to-fail instead of
 * by key presence removes that failure mode structurally.
 *
 * Auth: Bearer CRON_SECRET. runtime=nodejs · force-dynamic.
 */

import { NextResponse } from "next/server";
import { createHash } from "node:crypto";
import { cronAuthError } from "@/lib/cron/authorize";
import {
  extractForceParam,
  isNeonSleepWindow,
  neonSleepSkipResponse,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { captureError } from "@/lib/observability/sentry";
import { db } from "@sports/db";
import {
  extractTrueProb,
  extractMarketFairProb,
} from "@sports/types";

function extractRankingP(p: { rankingP?: number | null; factorBreakdown?: unknown }): number | null {
  if (typeof p.rankingP === "number" && Number.isFinite(p.rankingP)) return p.rankingP;
  if (p.factorBreakdown && typeof p.factorBreakdown === "object") {
    const fb = p.factorBreakdown as Record<string, unknown>;
    if (typeof fb.rankingP === "number" && Number.isFinite(fb.rankingP)) return fb.rankingP;
  }
  return null;
}
import { SUPPORTED_SPORTS, isSportInSeason } from "@sports/data-ingestion";
import {
  settleSport,
  freezeSlateCommitments,
  computeScheduledWindow,
  drainPendingTeamGameLogs,
  markClosingSnapshotsIfEnabled,
  runSettlementLearningLoop,
  type SlateFreezeResult,
} from "@sports/ingestion-pipeline";
import { getReadinessGates } from "@sports/prediction-engine";
import {
  drainSettlementOutbox,
  type OutboxDrainSummary,
} from "@/lib/settlement-outbox/worker";
import { runFreePathSettlement } from "@/lib/data-sources/free-settlement-runner";
import { persistFreeScores } from "@/lib/data-sources/free-score-persist";
import { backfillStaleSettlement, type BackfillResult } from "@/lib/data-sources/settle-backfill";
import { hasOddsApiKey, selectSettlementPlan } from "@/lib/settlement/path-select";
import { loadSettlementHealth, SETTLEMENT_DEFAULT_GRACE_HOURS } from "@/lib/performance/settlement-health";
import { drainPendingClvGrades } from "@/lib/settlement/free-path-clv";
import { drainPendingSnapshotOutcomes } from "@/lib/settlement/free-path-snapshot";
import { paidScoresJustifiedSports } from "@/lib/odds/paid-scores-justification";
import { runZeroSitLane, zeroSitDeadline, type ZeroSitLaneResult } from "@/lib/settlement/zero-sit-lane";
import {
  lineIntegrityDeadline,
  runLineIntegrityLane,
  type LineIntegrityLaneResult,
} from "@/lib/settlement/line-integrity-lane";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const fetchCache = "force-no-store";
export const maxDuration = 300;

/** Per-sport outcome of the paid supplement pass. */
export interface PaidSupplementSportResult {
  readonly sport: string;
  readonly ok: boolean;
  readonly gamesSettled: number;
  readonly picksSettled: number;
  readonly observationsRecorded: number;
  readonly anomaliesOpened: number;
  readonly anomaliesPromoted: number;
  readonly anomaliesResolved: number;
  readonly outboxAppended: number;
  readonly error?: string;
  /** C-109: "spend_guard" or "credit_governor: ..." when no paid call was made. */
  readonly note?: string;
}

export interface PaidSupplementSummary {
  readonly ok: boolean;
  readonly okCount: number;
  readonly totalCount: number;
  readonly failedSports: readonly string[];
  readonly picksSettled: number;
  readonly gamesSettled: number;
  readonly results: readonly PaidSupplementSportResult[];
  readonly clvRepair: { attempted: number; graded: number; noClose: number; failed: number } | null;
  readonly snapshotRepair: { attempted: number; done: number; failed: number } | null;
  readonly teamGameLogRepair: { attempted: number; done: number; failed: number } | null;
  /**
   * C-109: sports whose free pass left overdue PENDING picks with no final
   * this cycle. Only these may spend a paid scores call (settleSport refuses
   * the rest under the spend guard and reports note "spend_guard").
   */
  readonly justifiedSports: readonly string[];
}

export async function GET(request: Request) {
  const denied = cronAuthError(request);
  if (denied) return denied;

  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(new Date(), extractForceParam(request))) {
    return neonSleepSkipResponse("settle-picks");
  }

  const apiKey = process.env["THE_ODDS_API_KEY"]?.trim();
  const url = new URL(request.url);
  const requestedSport = url.searchParams.get("sport");
  // Owner drain: ?path=free skips the paid supplement even when a key is set.
  const forceFree = url.searchParams.get("path") === "free";
  const startedAt = Date.now();
  const gates = getReadinessGates();
  const plan = selectSettlementPlan(apiKey, { forceFree });

  // Settlement is backward-looking (grading games already played) and free —
  // unlike refresh (forward-looking, billed), it must NEVER season-gate.
  // workers/data-refresh/src/index.ts and settle-sport.ts make this contract
  // explicit: refresh uses getInSeasonSports(), settlement always uses
  // SUPPORTED_SPORTS (an MLB World Series game in November must still settle).
  const sportsToProcess = requestedSport
    ? SUPPORTED_SPORTS.filter((sport) => sport.key === requestedSport)
    : SUPPORTED_SPORTS;
  if (requestedSport && sportsToProcess.length === 0) {
    return NextResponse.json(
      {
        error: "Unsupported sport",
        sport: requestedSport,
        supportedSports: SUPPORTED_SPORTS.map((sport) => sport.key),
      },
      { status: 400 },
    );
  }

  // ── 1. Free pass (always first) ────────────────────────────────────────────
  // Snapshot overdue before STP so burn-rate can tell whether this cycle drained the band.
  let priorOverdueCount: number | undefined;
  try {
    // Same scope as the three settlement lanes: a `?sport=` cycle must not be
    // called starved because another sport is overdue.
    const healthBefore = await loadSettlementHealth(db, {
      graceHours: SETTLEMENT_DEFAULT_GRACE_HOURS,
      sportKey: requestedSport,
    });
    priorOverdueCount = healthBefore.overduePending;
  } catch (healthErr) {
    console.warn(
      `[cron:settle-picks] pre-cycle settlement health snapshot failed: ` +
        `${healthErr instanceof Error ? healthErr.message : healthErr}`,
    );
    captureError(healthErr, { path: "settle-picks", stage: "free:health-snapshot" });
  }
  // ── 1. Stale backfill FIRST (published PENDING picks past the 6h grace) ────
  // This lane drains the overdue tail and is the only thing that can grade a
  // pick whose game is older than the free pass's date window. It used to run
  // AFTER the free pass, and the free pass (up to 1,500 rows per sport, up to
  // 21 date-targeted scoreboard fetches per sport, one transaction per pick)
  // routinely consumed the whole 300s maxDuration — so the backfill never
  // executed and `pick_settlement_events` carried ZERO `free-backfill` rows
  // for 14 days while 857 published picks sat overdue. Running it first gives
  // the drain lane a guaranteed budget; it is PENDING-scoped and idempotent,
  // so the free pass that follows simply grades whatever is left.
  const staleBackfill = await runStaleBackfillSafe("[cron:settle-picks]", requestedSport);

  // Heartbeat + fault isolation (settlement-stall RCA 2026-11-12). These used
  // to be bare awaits: one throw killed the whole cycle with nothing recorded.
  const step1StartedMs = Date.now();
  console.info(`[cron:settle-picks] HEARTBEAT step=free:persist-scores start sport=${requestedSport ?? "all"}`);
  let freeScores: Awaited<ReturnType<typeof persistFreeScores>>;
  try {
    freeScores = await persistFreeScores({ sportKey: requestedSport });
  } catch (persistErr) {
    const message = persistErr instanceof Error ? persistErr.message : String(persistErr);
    console.error(`[cron:settle-picks] free:persist-scores threw — continuing to free settlement: ${message}`);
    captureError(persistErr, { path: "settle-picks", stage: "free:persist-scores" });
    // The score-persist pass is optional: runFreePathSettlement fetches and
    // writes finals inside its own transaction, so grading continues.
    freeScores = {
      path: "free-score-persist",
      oddsApiRequired: false,
      elapsedMs: Date.now() - step1StartedMs,
      sports: [],
      gamesUpdated: 0,
      ingestionRunId: null,
    };
  }
  console.info(
    `[cron:settle-picks] HEARTBEAT step=free:settle start elapsedMs=${Date.now() - step1StartedMs} ` +
      `scoresUpdated=${freeScores.gamesUpdated}`,
  );
  let free: Awaited<ReturnType<typeof runFreePathSettlement>>;
  try {
    free = await runFreePathSettlement({
      sportKey: requestedSport,
      graceHours: SETTLEMENT_DEFAULT_GRACE_HOURS,
      ...(priorOverdueCount !== undefined ? { priorOverdueCount } : {}),
    });
  } catch (settleErr) {
    // No honest fallback exists for the RCA/STP payload, so record and rethrow.
    // The failure is no longer silent.
    console.error(
      `[cron:settle-picks] free:settle threw after ${Date.now() - step1StartedMs}ms: ` +
        `${settleErr instanceof Error ? settleErr.message : settleErr}`,
    );
    captureError(settleErr, { path: "settle-picks", stage: "free:settle" });
    throw settleErr;
  }
  console.info(
    `[cron:settle-picks] HEARTBEAT step=free:settle done elapsedMs=${Date.now() - step1StartedMs} ` +
      `settled=${free.picksSettled} held=${free.picksHeld}`,
  );

  // ── 2. Paid supplement (key present, not forced free) ─────────────────────
  // PENDING-scoped like the free pass; grades only what the free pass left.
  let paidSupplement: PaidSupplementSummary | null = null;
  if (plan.paidSupplement && hasOddsApiKey(apiKey)) {
    // C-109: the paid scores call is justified only for sports whose free
    // pass left overdue picks with no final; settleSport enforces the guard
    // and the once-per-sport-per-hour cap across every caller.
    paidSupplement = await runPaidSupplement(
      apiKey,
      sportsToProcess,
      gates,
      paidScoresJustifiedSports(free.rca),
    );
  }

  // ── 3. (stale backfill already ran as step 1, before the free pass) ────────

  // ── 3b. Zero-sit lane: every grader has run; unpublish stale unstarted
  // picks and VOID (with an RCA code on the outbox event) what still sits
  // more than 24h past kickoff. Runs before the outbox drain in step 5 so the
  // VOID receipts it appends are closed in the same cycle. The lane stops at a
  // deadline derived from this route's start and maxDuration, leaving
  // ZERO_SIT_ROUTE_TAIL_RESERVE_MS for steps 4-6 (what it did not reach is
  // next cycle's; the lane is idempotent).
  const zeroSit = await runZeroSitLaneSafe(
    "[cron:settle-picks]",
    requestedSport,
    zeroSitDeadline(startedAt, maxDuration),
  );

  // ── 3c. Line-integrity lane (C-282; ledger C-197/C-281): unpublish, and
  // VOID through the same outbox, published picks whose stored `line` was
  // never quoted by any bookmaker for that game and market at or before
  // generatedAt. Gated by LINE_INTEGRITY_VOID_ENABLED, default OFF — with the
  // flag unset it reads nothing and writes nothing. Runs after zero-sit so a
  // pick the graders could still settle this cycle is not withdrawn out from
  // under them, and before the outbox drain in step 5 so its VOID receipts
  // close in the same cycle.
  // Shares zero-sit's absolute deadline: both lanes stop at the same wall
  // clock so steps 4-6 (slate freeze, outbox drain) keep their tail reserve.
  const lineIntegrity = await runLineIntegrityLaneSafe(
    "[cron:settle-picks]",
    requestedSport,
    lineIntegrityDeadline(startedAt, maxDuration),
  );

  // ── 4. Slate commitment freeze (hash-chained receipts; no odds key needed) ─
  let freeze: SlateFreezeResult[] = [];
  try {
    freeze = await freezeSlateCommitments(
      sportsToProcess.map((sport) => sport.key),
      new Date(),
      (input: string) => createHash("sha256").update(input, "utf8").digest("hex"),
      "[cron:settle-picks]",
    );
  } catch (freezeErr) {
    console.warn(
      `[cron:settle-picks] slate commitment freeze pass failed: ` +
        `${freezeErr instanceof Error ? freezeErr.message : freezeErr}`,
    );
    captureError(freezeErr, { path: "settle-picks", stage: "slate-freeze" });
  }

  // ── 5. Alert outbox drain ─────────────────────────────────────────────────
  let alertDrain: OutboxDrainSummary | null = null;
  try {
    alertDrain = await drainSettlementOutbox(db);
  } catch (drainErr) {
    console.warn(
      `[cron:settle-picks] outbox drain failed: ` +
        `${drainErr instanceof Error ? drainErr.message : drainErr}`,
    );
    captureError(drainErr, { path: "settle-picks", stage: "outbox-drain" });
  }

  // ── 5b. Continual Learning & Recalibration Loop (GAP-08) ──────────────────
  let continualLearning = null;
  try {
    const recentSettled = await db.pick.findMany({
      where: {
        result: { in: ["WIN", "LOSS"] },
        settledAt: { gte: new Date(Date.now() - 24 * 3600 * 1000) },
      },
      select: {
        id: true,
        gameId: true,
        pickType: true,
        selection: true,
        // RankingCandidateRow requires confidence; the extractors read it off
        // the row, so the column must be in the projection.
        confidence: true,
        factorBreakdown: true,
        result: true,
        settledAt: true,
        clvLockPrice: true,
        game: { select: { commenceTime: true, sport: { select: { key: true } } } },
      },
      take: 200,
      orderBy: { settledAt: "desc" },
    });
    if (process.env["LINE_ARCHIVE_ENABLED"] === "true") {
      const seenClosingGames = new Map<string, Date>();
      for (const row of recentSettled) {
        if (row.game?.commenceTime && !seenClosingGames.has(row.gameId)) {
          seenClosingGames.set(row.gameId, row.game.commenceTime);
        }
      }
      for (const [gameId, commenceTime] of seenClosingGames) {
        try {
          const closeRes = await markClosingSnapshotsIfEnabled(db, gameId, commenceTime);
          if (closeRes.enabled && closeRes.error) {
            console.warn(
              `[cron:settle-picks] markClosingSnapshots failed for ${gameId}: ${closeRes.error}`,
            );
          }
        } catch (closeErr) {
          console.warn(
            `[cron:settle-picks] markClosingSnapshots failed for ${gameId}: ` +
              `${closeErr instanceof Error ? closeErr.message : closeErr}`,
          );
        }
      }
    }
    // The model probability lives in the pick's factorBreakdown, not a column
    // (independentEdge.trueProb). Rows without one carry nothing the loop can
    // learn from and are skipped rather than fabricated.
    const observations = recentSettled.flatMap((p) => {
      const trueProb = extractTrueProb(p);
      if (trueProb === null) return [];
      return [
        {
          pickId: p.id,
          gameId: p.gameId,
          sport: p.game.sport.key,
          pickType: p.pickType,
          selection: p.selection,
          // RankingCandidateRow's confidence field, read straight from the row.
          confidence: p.confidence,
          trueProb,
          rankingP: extractRankingP(p) ?? undefined,
          marketFairProb: extractMarketFairProb(p) ?? undefined,
          result: p.result as "WIN" | "LOSS",
          settledAt: p.settledAt ? p.settledAt.toISOString() : new Date().toISOString(),
          clvLockPrice: p.clvLockPrice ?? null,
        },
      ];
    });
    if (observations.length > 0) {
      continualLearning = await runSettlementLearningLoop(observations);
    }
  } catch (loopErr) {
    console.warn(
      `[cron:settle-picks] continual learning loop failed: ${
        loopErr instanceof Error ? loopErr.message : loopErr
      }`,
    );
  }

  const advisories: string[] = [];
  if (paidSupplement && paidSupplement.failedSports.length > 0) {
    advisories.push(
      `Paid supplement failed for ${paidSupplement.failedSports.length}/${paidSupplement.totalCount} sport(s) ` +
        `(${paidSupplement.failedSports.join(", ")}). The free pass already graded this cycle; ` +
        `if this repeats every hour THE_ODDS_API_KEY is dead — remove or renew it.`,
    );
  }

  // A cycle that ran without throwing is not the same as a cycle that graded.
  // If picks were overdue going in and neither pass graded or held anything,
  // no usable finals were obtained: report the cycle red so the watchdog sees
  // the outage instead of an "ok" that masks it. Holds count as work (they are
  // recorded with a reason); a cycle with nothing overdue is a healthy no-op.
  // The stale backfill grades exactly the overdue population, so what it
  // settled is work this cycle did; a cycle where only the backfill graded is
  // not starved. An error-shaped backfill result contributes nothing.
  const backfillSettled = "error" in staleBackfill ? 0 : staleBackfill.settled;
  const totalSettled = free.picksSettled + (paidSupplement?.picksSettled ?? 0) + backfillSettled;
  // A VOID with an RCA code clears an overdue pick as surely as a grade does
  // (that is the zero-sit policy), so a cycle that only voided is not starved.
  // Counts are per-lane, never pooled: `picksVoided` has always meant "voided
  // by the zero-sit lane" and folding a second lane's voids into it would make
  // the label stop describing what it counts (the C-241/C-246/C-250 defect
  // class). The line-integrity lane reports its own counts under
  // `lineIntegrity`, and its voids do NOT clear the starvation check below —
  // withdrawing a published result is not the same as grading an overdue pick.
  const picksVoided = "error" in zeroSit ? 0 : zeroSit.voids.voided;
  const picksUnpublished = "error" in zeroSit ? 0 : zeroSit.stale.unpublished;
  const starved =
    (priorOverdueCount ?? 0) > 0 && totalSettled === 0 && free.picksHeld === 0 && picksVoided === 0;
  if (starved) {
    advisories.push(
      `${priorOverdueCount} pick(s) were overdue past the ${SETTLEMENT_DEFAULT_GRACE_HOURS}h grace and this cycle graded ` +
        `and held nothing: no usable finals were obtained. Check the free score spine (/api/cron/free-spine-health) and the RCA.`,
    );
    captureError(new Error("settle-picks cycle starved: overdue picks, no finals obtained"), {
      path: "settle-picks",
      stage: "starved-cycle",
      priorOverdueCount,
    });
  }

  const freeOk = free.sports.every((s) => s.ok) && !starved;
  // Top-level clvRepair / snapshotRepair / scoreDates / rca for ops
  // (same values also under free.* for the full free-path payload).
  return NextResponse.json({
    ok: freeOk,
    starved,
    path: plan.label,
    plan,
    oddsApiRequired: false as const,
    elapsedMs: Date.now() - startedAt,
    picksSettled: totalSettled,
    picksHeld: free.picksHeld,
    picksVoided,
    picksUnpublished,
    priorOverdueCount: priorOverdueCount ?? null,
    clvRepair: free.clvRepair,
    snapshotRepair: free.snapshotRepair,
    teamGameLogRepair: free.teamGameLogRepair,
    scoreDates: free.scoreDates,
    rca: free.rca,
    staleBackfill,
    zeroSit,
    lineIntegrity,
    bootstrapMode: gates.isBootstrapMode,
    free,
    freeScores,
    paidSupplement,
    advisories,
    freeze,
    alertDrain,
    continualLearning,
    requestedSport: requestedSport ?? null,
  });
}

async function runPaidSupplement(
  apiKey: string,
  sportsToProcess: ReadonlyArray<(typeof SUPPORTED_SPORTS)[number]>,
  gates: ReturnType<typeof getReadinessGates>,
  justifiedSports: ReadonlySet<string>,
): Promise<PaidSupplementSummary> {
  const results: PaidSupplementSportResult[] = [];
  const scheduledWindow = computeScheduledWindow();

  for (const sport of sportsToProcess) {
    // Paid getScores only: free path above still settles every SUPPORTED_SPORT.
    // Out-of-season paid pulls burn Odds API quota with no settlement value.
    if (!isSportInSeason(sport.key)) {
      results.push({
        sport: sport.key,
        ok: true,
        gamesSettled: 0,
        picksSettled: 0,
        observationsRecorded: 0,
        anomaliesOpened: 0,
        anomaliesPromoted: 0,
        anomaliesResolved: 0,
        outboxAppended: 0,
        note: "out_of_season: paid getScores skipped",
      });
      continue;
    }
    try {
      const result = await settleSport(sport, apiKey, gates, "[cron:settle-picks:paid]", {
        scheduledWindow,
        paidScoresJustifiedSports: justifiedSports,
      });
      results.push({
        sport: result.sport,
        ok: result.status === "success",
        gamesSettled: result.gamesSettled,
        picksSettled: result.picksSettled,
        observationsRecorded: result.observationsRecorded,
        anomaliesOpened: result.anomaliesOpened,
        anomaliesPromoted: result.anomaliesPromoted,
        anomaliesResolved: result.anomaliesResolved,
        outboxAppended: result.outboxAppended,
        ...(result.error ? { error: result.error } : {}),
        ...(result.note ? { note: result.note } : {}),
      });
    } catch (err) {
      // settleSport catches internally and returns status: failed; this guard
      // exists so an unexpected throw in one sport never aborts the others.
      const message = err instanceof Error ? err.message : String(err);
      captureError(err, { path: "settle-picks", stage: "paid:settle-sport", sport: sport.key });
      results.push({
        sport: sport.key,
        ok: false,
        gamesSettled: 0,
        picksSettled: 0,
        observationsRecorded: 0,
        anomaliesOpened: 0,
        anomaliesPromoted: 0,
        anomaliesResolved: 0,
        outboxAppended: 0,
        error: message,
      });
    }
    await new Promise((r) => setTimeout(r, 750));
  }

  const failedSports = results.filter((r) => !r.ok).map((r) => r.sport);
  if (failedSports.length > 0) {
    captureError(new Error(`settle-picks paid supplement failed: ${failedSports.join(", ")}`), {
      path: "settle-picks",
      stage: "paid:supplement-failed",
      failedSports,
    });
  }

  // Repair: complete any PENDING PostSettlementWork rows left by a crash
  // between settleSport()'s enqueue and its inline write (hardening 6.10).
  // The free pass drains these every cycle; the paid pass repeats it so a
  // mid-cycle crash inside the supplement never leaves rows PENDING forever.
  let clvRepair: PaidSupplementSummary["clvRepair"] = null;
  try {
    clvRepair = await drainPendingClvGrades(db as never, { take: 100 });
  } catch (err) {
    console.warn(
      `[cron:settle-picks:paid] CLV repair drain failed: ${err instanceof Error ? err.message : err}`,
    );
    captureError(err, { path: "settle-picks", stage: "paid:clv-repair" });
  }

  let snapshotRepair: PaidSupplementSummary["snapshotRepair"] = null;
  try {
    snapshotRepair = await drainPendingSnapshotOutcomes(db as never, { take: 100 });
  } catch (err) {
    console.warn(
      `[cron:settle-picks:paid] SNAPSHOT repair drain failed: ${err instanceof Error ? err.message : err}`,
    );
    captureError(err, { path: "settle-picks", stage: "paid:snapshot-repair" });
  }

  let teamGameLogRepair: PaidSupplementSummary["teamGameLogRepair"] = null;
  try {
    teamGameLogRepair = await drainPendingTeamGameLogs(db as never, gates, { take: 100 });
  } catch (err) {
    console.warn(
      `[cron:settle-picks:paid] TEAM_GAME_LOG repair drain failed: ${err instanceof Error ? err.message : err}`,
    );
    captureError(err, { path: "settle-picks", stage: "paid:team-game-log-repair" });
  }

  const okCount = results.filter((r) => r.ok).length;
  return {
    ok: okCount === results.length,
    okCount,
    totalCount: results.length,
    failedSports,
    picksSettled: results.reduce((sum, r) => sum + r.picksSettled, 0),
    gamesSettled: results.reduce((sum, r) => sum + r.gamesSettled, 0),
    results,
    clvRepair,
    snapshotRepair,
    teamGameLogRepair,
    justifiedSports: [...justifiedSports].sort(),
  };
}

async function runStaleBackfillSafe(
  logPrefix: string,
  sportKey: string | null,
): Promise<BackfillResult | { error: string }> {
  try {
    // Same scope as the free and paid passes: a `?sport=` cycle backfills,
    // counts and reports only that sport.
    return await backfillStaleSettlement({ db: db as never, sportKey });
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    console.warn(`${logPrefix} stale backfill failed: ${message}`);
    captureError(err, { path: "settle-picks", stage: "stale-backfill" });
    return { error: message };
  }
}

async function runLineIntegrityLaneSafe(
  logPrefix: string,
  sportKey: string | null,
  deadlineAtMs: number,
): Promise<LineIntegrityLaneResult | { error: string }> {
  try {
    // Same `?sport=` scope as the other lanes.
    return await runLineIntegrityLane({ db: db as never, sportKey, deadlineAtMs });
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    console.warn(`${logPrefix} line-integrity lane failed: ${message}`);
    captureError(err, { path: "settle-picks", stage: "line-integrity" });
    return { error: message };
  }
}

async function runZeroSitLaneSafe(
  logPrefix: string,
  sportKey: string | null,
  deadlineAtMs: number,
): Promise<ZeroSitLaneResult | { error: string }> {
  try {
    // Same `?sport=` scope as the other lanes.
    return await runZeroSitLane({ db: db as never, sportKey, deadlineAtMs });
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    console.warn(`${logPrefix} zero-sit lane failed: ${message}`);
    captureError(err, { path: "settle-picks", stage: "zero-sit" });
    return { error: message };
  }
}
