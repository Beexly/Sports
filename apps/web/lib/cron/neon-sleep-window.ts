import { NextResponse } from "next/server";

/**
 * Neon database sleep window enforcement:
 * 02:30 - 06:30 America/Chicago (CT) = [150, 390) minutes after midnight.
 * Keeps scheduled crons off Neon during the overnight sleep window so compute stays minimal.
 */
export function getChicagoMinuteOfDay(now: Date = new Date()): number {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Chicago",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(now);

  const byType = new Map(parts.map((p) => [p.type, p.value]));
  const rawHour = Number.parseInt(byType.get("hour") ?? "0", 10);
  const hour = rawHour === 24 ? 0 : rawHour;
  const minute = Number.parseInt(byType.get("minute") ?? "0", 10);
  return hour * 60 + minute;
}

export function isNeonSleepWindow(
  now: Date = new Date(),
  forceParam?: string | null,
): boolean {
  if (forceParam === "1" || forceParam === "true") {
    return false;
  }
  const minuteOfDay = getChicagoMinuteOfDay(now);
  return minuteOfDay >= 150 && minuteOfDay < 390;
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
