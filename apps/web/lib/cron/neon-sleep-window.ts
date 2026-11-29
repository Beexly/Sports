import { NextResponse } from "next/server";
import {
  getQuietZoneMinuteOfDay,
  REFRESH_QUIET_END_MINUTES_CT,
  REFRESH_QUIET_START_MINUTES_CT,
} from "@/lib/data-reliability/refresh-sla";

/**
 * Neon database sleep window enforcement:
 * 02:30 - 06:30 America/Chicago (CT) = [150, 390) minutes after midnight.
 * Keeps scheduled crons off Neon during the overnight sleep window so compute stays minimal.
 *
 * The bounds live in lib/data-reliability/refresh-sla.ts because the freshness
 * SLA has to discount the same window (no refresh cron runs inside it, so the
 * last odds insert always ages across it). One definition, two consumers.
 */
export function getChicagoMinuteOfDay(now: Date = new Date()): number {
  return getQuietZoneMinuteOfDay(now);
}

export function isNeonSleepWindow(
  now: Date = new Date(),
  forceParam?: string | null,
): boolean {
  if (forceParam === "1" || forceParam === "true") {
    return false;
  }
  const minuteOfDay = getChicagoMinuteOfDay(now);
  return (
    minuteOfDay >= REFRESH_QUIET_START_MINUTES_CT &&
    minuteOfDay < REFRESH_QUIET_END_MINUTES_CT
  );
}

/**
 * Enforces wall-clock Neon sleep-window skips in production and when explicitly
 * enabled in tests (`ENFORCE_NEON_SLEEP_IN_TESTS="true"`), so arbitrary-clock
 * unit tests in Vitest never flake at 02:30-06:30 CT unless testing sleep guards.
 */
export function shouldEnforceNeonSleepWindow(
  env: Record<string, string | undefined> = process.env,
): boolean {
  return (
    env["ENFORCE_NEON_SLEEP_IN_TESTS"] === "true" ||
    env["NODE_ENV"] === "production"
  );
}

export function extractForceParam(request?: Request | null): string | null {
  if (!request) return null;
  try {
    return new URL(request.url).searchParams.get("force");
  } catch {
    return null;
  }
}

export function neonSleepSkipResponse(cronName: string) {
  return NextResponse.json(
    {
      ok: true,
      skipped: true,
      reason: "neon_sleep_window_0230_0630_ct",
      cron: cronName,
    },
    { status: 200 },
  );
}
