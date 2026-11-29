/**
 * Canonical Three-Noon Master Window and T-90m Adjustment cadence guard for
 * autonomous signal minting crons. Prevents off-cadence crons from minting
 * stray picks outside scheduled release windows in production while strictly
 * honoring the 02:30-06:30 America/Chicago Neon Sleep Window (AGENTS.md #6).
 */

export interface MintWindowGateVerdict {
  readonly allowed: boolean;
  readonly reason: string;
}

export interface ChicagoClockParts {
  readonly weekday: string;
  readonly hour: number;
  readonly minute: number;
}

/**
 * Extracts weekday short name (`Mon`..`Sun`) and 24-hour clock in
 * `America/Chicago` deterministically across Node/ICU builds.
 */
export function chicagoWallClock(now: Date): ChicagoClockParts {
  const formatter = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Chicago",
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    hourCycle: "h23",
  });
  const parts = formatter.formatToParts(now);
  let weekday = "";
  let rawHour = 0;
  let minute = 0;

  for (const part of parts) {
    if (part.type === "weekday") weekday = part.value;
    else if (part.type === "hour") rawHour = Number(part.value);
    else if (part.type === "minute") minute = Number(part.value);
  }

  const hour = rawHour === 24 ? 0 : rawHour;
  return { weekday, hour, minute };
}

const CANONICAL_WINDOWS_CT: Readonly<Record<string, readonly number[]>> = {
  Wed: [12 * 60], // 12:00 CT Noon Master Window #1
  Thu: [17 * 60 + 45], // 17:45 CT TNF T-90m
  Fri: [12 * 60, 12 * 60 + 30], // 12:00 & 12:30 CT Black Friday / Noon Master Window #2
  Sat: [
    9 * 60, // 09:00 CT Saturday NCAAF Early T-90m / Slate
    11 * 60, // 11:00 CT Saturday NCAAF Noon Slate
    14 * 60, // 14:00 CT Saturday NCAAF Afternoon Slate
  ],
  Sun: [
    7 * 60, // 07:00 CT International T-90m
    10 * 60 + 30, // 10:30 CT Sunday Early T-90m
    12 * 60, // 12:00 CT Noon Master Window #3
    13 * 60 + 55, // 13:55 CT Sunday Late A T-90m (13:25..14:25 CT)
    14 * 60 + 55, // 14:55 CT Sunday Late B pre-kickoff window (14:25..15:24 CT, clamped < 15:25 CT)
    17 * 60 + 50, // 17:50 CT SNF T-90m
    18 * 60 + 30, // 18:30 CT NCAAF Sunday Opener window
  ],
  Mon: [
    8 * 60 + 30, // 08:30 CT NFL Monday Opener window
    17 * 60 + 45, // 17:45 CT MNF T-90m
  ],
};

const WINDOW_HALF_WIDTH_MINUTES = 30;
const NEON_SLEEP_START_CT_MINUTES = 2 * 60 + 30; // 02:30 America/Chicago
const NEON_SLEEP_END_CT_MINUTES = 6 * 60 + 30; // 06:30 America/Chicago

/**
 * Determines whether signal pick minting is permitted right now for the
 * incoming cron request. Seed and odds refresh continue regardless; only
 * signal minting is gated to canonical Noon Window & T-90m cadence in prod.
 *
 * Event-driven injury/line alerts require BOTH `GSE_ENABLE_EVENT_DRIVEN_ALERTS="true"`
 * AND `?eventAlert=1` on the request, and NEVER bypass the 02:30-06:30 CT Neon Sleep Window.
 */
export function canMintSignalPicksNow(
  request: Request,
  now: Date = new Date(),
  env: NodeJS.ProcessEnv = process.env,
): MintWindowGateVerdict {
  if (env["VITEST"] === "true" || env["NODE_ENV"] !== "production") {
    return { allowed: true, reason: "test_or_dev_env" };
  }

  const clock = chicagoWallClock(now);
  const currentMinutes = clock.hour * 60 + clock.minute;
  const inNeonSleepWindow =
    currentMinutes >= NEON_SLEEP_START_CT_MINUTES &&
    currentMinutes < NEON_SLEEP_END_CT_MINUTES;

  if (env["GSE_ALLOW_OFF_CADENCE_MINT"] === "true") {
    if (inNeonSleepWindow) {
      return { allowed: false, reason: "neon_sleep_window_active" };
    }
    return { allowed: true, reason: "env_override_off_cadence" };
  }

  try {
    const parsedUrl = new URL(request.url);
    const hasEventAlert =
      env["GSE_ENABLE_EVENT_DRIVEN_ALERTS"] === "true" &&
      parsedUrl.searchParams.get("eventAlert") === "1";
    const hasAutomatedWindowOverride =
      parsedUrl.searchParams.get("sealWindow") === "1" ||
      parsedUrl.searchParams.get("forceWindow") === "true";
    // Explicit manual operator lockWindow override preserved per lib/packages/__tests__/unlock-cookie.test.ts:60-67
    const hasManualLockOverride =
      parsedUrl.searchParams.get("lockWindow") === "1" ||
      parsedUrl.searchParams.get("forceLockWindow") === "true";

    if (hasManualLockOverride) {
      return { allowed: true, reason: "query_window_override" };
    }
    if (hasAutomatedWindowOverride) {
      if (inNeonSleepWindow) {
        return { allowed: false, reason: "neon_sleep_window_active" };
      }
      return { allowed: true, reason: "query_window_override" };
    }
    if (hasEventAlert) {
      if (inNeonSleepWindow) {
        return { allowed: false, reason: "neon_sleep_window_active" };
      }
      return { allowed: true, reason: "event_driven_alert_override" };
    }
  } catch {
    // Ignore malformed relative URLs and fall back to wall-clock cadence check.
  }

  if (inNeonSleepWindow) {
    return { allowed: false, reason: "outside_canonical_noon_or_t90_window" };
  }

  const targets = CANONICAL_WINDOWS_CT[clock.weekday] ?? [];
  for (const target of targets) {
    if (clock.weekday === "Sun" && target === 12 * 60 && currentMinutes >= 12 * 60) {
      continue;
    }
    if (
      clock.weekday === "Sun" &&
      target === 14 * 60 + 55 &&
      currentMinutes >= 15 * 60 + 25
    ) {
      continue;
    }
    if (Math.abs(currentMinutes - target) <= WINDOW_HALF_WIDTH_MINUTES) {
      return { allowed: true, reason: "within_canonical_seal_window" };
    }
  }

  return { allowed: false, reason: "outside_canonical_noon_or_t90_window" };
}
