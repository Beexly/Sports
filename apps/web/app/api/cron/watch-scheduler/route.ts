/**
 * Vercel cron — watch-loop game-window scheduler (every 10 min, see vercel.json).
 *
 * Each tick:
 *   1. Fetch today + tomorrow's NFL windows from ESPN.
 *   2. Upsert watch.games rows (window state survives restarts).
 *   3. Record a watch.scheduler_runs heartbeat.
 *   4. If any window is active now (or arms within 15 min), warm-ping the
 *      HF Space so ZeroGPU doesn't cold-start mid-drive.
 *
 * The loop runs during every NFL game, not just when Garrett watches — the
 * Windows watcher auto-tunes per window with no human in the loop.
 */

import { NextResponse } from "next/server";
import { cronAuthError } from "@/lib/cron/authorize";
import { isNeonQuietWindow } from "@/lib/cron/neon-quiet-window";
import { db } from "@sports/db";
import {
  fetchUpcomingWindows,
  getActiveWindows,
  nextWindow,
} from "@sports/prediction-engine";
import { pingWatchSpace } from "@/lib/ops/watch-space";
import { checkRuntimeKillSwitch } from "@/lib/ops/runtime-kill-switch";
import { captureError } from "@/lib/observability/sentry";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const maxDuration = 60;

export async function GET(request: Request) {
  const denied = cronAuthError(request);
  if (denied) return denied;

  const kill = checkRuntimeKillSwitch("watch-scheduler");
  if (!kill.allowed) {
    return NextResponse.json(
      { ok: true, skipped: true, reason: kill.reason, workflowKey: kill.workflowKey },
      { status: 200 },
    );
  }

  let windows;
  try {
    windows = await fetchUpcomingWindows();
  } catch (e) {
    captureError(e, { tags: { surface: "watch-scheduler" } });
    return NextResponse.json(
      { error: e instanceof Error ? e.message : "scoreboard fetch failed" },
      { status: 502 },
    );
  }

  const nowMs = Date.now();
  const active = getActiveWindows(windows, nowMs);
  const upcoming = nextWindow(windows, nowMs);

  // Neon quiet window (2026-11-13): 02:30–06:30 CT with zero live games =>
  // skip every watch.* write so gse-postgres can autosuspend. Window state
  // upserts resume on the next tick; nothing live is happening in this window.
  if (active.length === 0 && isNeonQuietWindow(new Date(nowMs))) {
    return NextResponse.json({ ok: true, skipped: "neon-quiet-window", windows: windows.length, active: [] });
  }

  // Every DB write below is guarded. The watch.* schema is applied by a
  // founder (see watch-schema.sql); until then these statements fail, and an
  // unguarded throw would 500 with no Sentry trail and no structured body.
  // A DB fault is a loud 500 with the reason attached, never a bare crash.
  try {
    // Upsert window state.
    for (const w of windows) {
      await (db as never as { $executeRawUnsafe: (q: string, ...p: unknown[]) => Promise<number> })
        .$executeRawUnsafe(
          `INSERT INTO watch.games (game_id, season, week, away, home, kickoff_ts, window_start, window_end, status)
           VALUES ($1, $2, $3, $4, $5, to_timestamp($6 / 1000.0), to_timestamp($7 / 1000.0), to_timestamp($8 / 1000.0), $9)
           ON CONFLICT (game_id) DO UPDATE SET
             window_start = EXCLUDED.window_start,
             window_end = EXCLUDED.window_end,
             status = EXCLUDED.status,
             updated_at = now()`,
          w.gameId, w.season, w.week, w.away, w.home,
          w.kickoffTs, w.windowStart, w.windowEnd, w.status,
        );
    }

    // Warm the Space when a window is active or arming within 15 min.
    const armingSoon = upcoming != null && upcoming.windowStart - nowMs <= 15 * 60 * 1000;
    let spaceWarmed = false;
    if (active.length > 0 || armingSoon) {
      spaceWarmed = await pingWatchSpace();
    }

    await (db as never as { $executeRawUnsafe: (q: string, ...p: unknown[]) => Promise<number> })
      .$executeRawUnsafe(
        `INSERT INTO watch.scheduler_runs (active_games, next_game_id, next_kickoff, space_warmed)
         VALUES ($1, $2, $3, $4)`,
        active.map((w) => w.gameId),
        upcoming?.gameId ?? null,
        upcoming ? new Date(upcoming.kickoffTs) : null,
        spaceWarmed,
      );

    return NextResponse.json({
      ok: true,
      windows: windows.length,
      active: active.map((w) => `${w.away}@${w.home}`),
      next: upcoming ? `${upcoming.away}@${upcoming.home} @ ${new Date(upcoming.kickoffTs).toISOString()}` : null,
      spaceWarmed,
    });
  } catch (e) {
    captureError(e, { tags: { surface: "watch-scheduler" } });
    return NextResponse.json(
      {
        error: "watch DB write failed",
        detail: e instanceof Error ? e.message : "unknown",
        note: "The watch.* schema may not be applied yet — see packages/prediction-engine/src/watch/watch-schema.sql.",
      },
      { status: 500 },
    );
  }
}
