/**
 * Pure read-only America/Chicago pregame cadence probe for operating-kernel.ts.
 * Zero DB writes, zero network calls, zero public-gate mutations.
 */

import type { PregameCadenceObservation } from "@/lib/autonomy/operating-kernel";
import { resolveActiveNflSlate } from "@/lib/packages/current-slate-meta";

export interface ChicagoClockParts {
  readonly weekday: string;
  readonly hour: number;
  readonly minute: number;
}

export function getChicagoClockParts(now: Date = new Date()): ChicagoClockParts {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Chicago",
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(now);

  const byType = new Map(parts.map((p) => [p.type, p.value]));
  const hourRaw = Number.parseInt(byType.get("hour") ?? "0", 10);
  return {
    weekday: byType.get("weekday") ?? "Thu",
    hour: hourRaw === 24 ? 0 : hourRaw,
    minute: Number.parseInt(byType.get("minute") ?? "0", 10),
  };
}

export function probePregameCadenceObservation(params: {
  readonly now?: Date;
  readonly env?: Record<string, string | undefined>;
} = {}): PregameCadenceObservation {
  const now = params.now ?? new Date();
  const env = params.env ?? process.env;
  const clock = getChicagoClockParts(now);

  // Wednesday 12:00 CT TNF master cutoff window (11:30..13:30 CT)
  const wedNoonTnfLockDue =
    clock.weekday === "Wed" &&
    ((clock.hour === 11 && clock.minute >= 30) || clock.hour === 12 || (clock.hour === 13 && clock.minute <= 30));

  // Friday 12:00 CT Sunday master cutoff window (11:30..16:45 CT before Fri video/content)
  const friNoonSundayLockDue =
    clock.weekday === "Fri" &&
    ((clock.hour === 11 && clock.minute >= 30) || (clock.hour >= 12 && clock.hour < 17));

  // Sunday 12:00 CT MNF cutoff window
  const sunNoonMnfLockDue =
    clock.weekday === "Sun" &&
    clock.hour === 12 &&
    clock.minute <= 45;

  const minuteOfDay = clock.hour * 60 + clock.minute;

  // T-90m inactives adjustment windows:
  // - Thu / Mon: 17:45..19:14 CT
  // - Sun Early: 10:30..11:59 CT
  // - Sun Late (15:05 & 15:25 kickoffs): 13:35..15:24 CT
  // - Sun SNF (19:20 kickoff): 17:50..19:19 CT
  const thuOrMonT90 =
    (clock.weekday === "Thu" || clock.weekday === "Mon") &&
    minuteOfDay >= 17 * 60 + 45 &&
    minuteOfDay <= 19 * 60 + 14;
  const sunEarlyT90 =
    clock.weekday === "Sun" && minuteOfDay >= 10 * 60 + 30 && minuteOfDay <= 11 * 60 + 59;
  const sunLateT90 =
    clock.weekday === "Sun" && minuteOfDay >= 13 * 60 + 35 && minuteOfDay <= 15 * 60 + 24;
  const sunSnfT90 =
    clock.weekday === "Sun" && minuteOfDay >= 17 * 60 + 50 && minuteOfDay <= 19 * 60 + 19;

  const t90mInactivesAdjustmentDue = thuOrMonT90 || sunEarlyT90 || sunLateT90 || sunSnfT90;

  const slate = resolveActiveNflSlate(now);
  const activeSlot =
    clock.weekday === "Thu"
      ? "TNF"
      : clock.weekday === "Mon"
        ? "MNF"
        : clock.weekday === "Sun"
          ? "SUN_MAIN"
          : `WEEK${slate.week}_SLATE`;

  const leakFlag = env["GSE_ENGINE_INTEGRITY_LEAK_DETECTED"]?.trim().toLowerCase() === "true";

  return {
    wedNoonTnfLockDue,
    friNoonSundayLockDue,
    sunNoonMnfLockDue,
    t90mInactivesAdjustmentDue,
    lateSwapPacketsStale: false,
    engineIntegrityLeakDetected: leakFlag,
    integrityLeakDetail: leakFlag ? env["GSE_ENGINE_INTEGRITY_LEAK_DETAIL"] ?? null : null,
    activeSlot,
  };
}
