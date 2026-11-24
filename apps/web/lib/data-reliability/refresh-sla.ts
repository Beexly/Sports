/**
 * Shared Refresh SLA — single source of truth for "how stale is the odds
 * refresh allowed to get before we warn / alarm?"
 *
 * Why these numbers:
 *   The target refresh cadence is ~30 minutes (the long-running worker's
 *   `REFRESH_INTERVAL_MS`). The DEPLOYED Vercel fallback cron, however, runs
 *   DAILY, and schedulers jitter. A previous `/api/health` check flipped to a
 *   503 after just 2 HOURS — a hard-coded magic number that was both
 *   inconsistent with Jarvis (6h warn / 24h red) and a source of FALSE 503s
 *   whenever the cadence relaxed or a single cycle slipped.
 *
 *   These constants split the difference and give one honest answer:
 *     - WARN  at 120 min (2h): a couple of missed 30-min cycles. Operator
 *       should glance, but this is not yet an outage.
 *     - STALE at 240 min (4h): genuinely behind. This mirrors the existing 4h
 *       precedent in `stale-data-detector.ts` (its default `thresholdHours`),
 *       so the platform speaks with one voice about staleness. Generous enough
 *       to absorb scheduler jitter and avoid false 503s, tight enough to catch
 *       a truly stuck pipeline.
 *
 * Consumers: `/api/health` (uses STALE for its error/503 trigger) and Jarvis's
 * ingestion classifier (uses WARN→AMBER, STALE→RED).
 */

/** Below this age the refresh is healthy; at/above it Jarvis goes AMBER. */
export const REFRESH_WARN_AFTER_MINUTES = 120;

/** At/above this age the refresh is stale: Jarvis RED, /api/health 503. */
export const REFRESH_STALE_AFTER_MINUTES = 240;

/**
 * The declared Neon quiet window, as minutes after midnight in
 * America/Chicago: [150, 390) = 02:30-06:30 CT.
 *
 * These two constants are the SINGLE definition of the window. The cron
 * routes skip inside it (lib/cron/neon-sleep-window.ts imports them) and the
 * freshness math below discounts it, so a schedule change in one place cannot
 * leave the other asserting a different window.
 *
 * Why freshness has to know about it at all: no odds-refresh cron is scheduled
 * inside the window (vercel.json schedules the refresh crons every 15 minutes
 * outside UTC hours 08-12), so the last
 * successful odds insert is guaranteed to age across it every single night.
 * Counting that idle time against the 240m SLA made /api/health return 503 for
 * ~75 minutes every night for a pipeline that was behaving exactly as designed,
 * which is the same false-503 class the original 2h magic number produced.
 */
export const REFRESH_QUIET_START_MINUTES_CT = 150;
export const REFRESH_QUIET_END_MINUTES_CT = 390;

/** Timezone the quiet window is declared in. */
export const REFRESH_QUIET_TIME_ZONE = "America/Chicago";

type ZonedParts = {
  readonly year: number;
  readonly month: number;
  readonly day: number;
  readonly hour: number;
  readonly minute: number;
  readonly second: number;
};

function zonedParts(d: Date, timeZone: string): ZonedParts {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).formatToParts(d);
  const get = (type: string): number =>
    Number.parseInt(parts.find((p) => p.type === type)?.value ?? "0", 10);
  // Some ICU builds report midnight as hour 24 under hour12:false.
  return {
    year: get("year"),
    month: get("month"),
    day: get("day"),
    hour: get("hour") % 24,
    minute: get("minute"),
    second: get("second"),
  };
}

/** Minute of day (0..1439) for `d` in the quiet-window timezone. */
export function getQuietZoneMinuteOfDay(d: Date): number {
  const p = zonedParts(d, REFRESH_QUIET_TIME_ZONE);
  return p.hour * 60 + p.minute;
}

/** True when `d` falls inside the declared 02:30-06:30 CT quiet window. */
export function isRefreshQuietWindow(d: Date = new Date()): boolean {
  const minuteOfDay = getQuietZoneMinuteOfDay(d);
  return (
    minuteOfDay >= REFRESH_QUIET_START_MINUTES_CT &&
    minuteOfDay < REFRESH_QUIET_END_MINUTES_CT
  );
}

/**
 * Offset of the quiet-window timezone at instant `d`, in milliseconds
 * (local wall clock minus UTC; negative for US zones).
 */
function quietZoneOffsetMs(d: Date): number {
  const p = zonedParts(d, REFRESH_QUIET_TIME_ZONE);
  const asIfUtc = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
  return asIfUtc - Math.floor(d.getTime() / 1000) * 1000;
}

/**
 * Whole minutes of the interval [from, to] that fall inside the declared
 * daily quiet window. Zero when the interval is empty or the window is
 * disabled (end <= start).
 *
 * DST note, stated rather than hidden: the window bounds for each local day
 * are resolved with the UTC offset measured at that day's local noon, so on
 * the two transition days a bound that crosses the 02:00 local rule is off by
 * at most 60 minutes. That moves the effective age by at most an hour twice a
 * year and never invents freshness, because the result is clamped to the
 * interval and the SLA threshold has a multi-hour margin.
 */
export function quietWindowOverlapMinutes(
  from: Date,
  to: Date,
  options: {
    readonly startMinuteCt?: number;
    readonly endMinuteCt?: number;
  } = {},
): number {
  const fromMs = from.getTime();
  const toMs = to.getTime();
  if (!(toMs > fromMs)) return 0;

  const startMinute = options.startMinuteCt ?? REFRESH_QUIET_START_MINUTES_CT;
  const endMinute = options.endMinuteCt ?? REFRESH_QUIET_END_MINUTES_CT;
  if (endMinute <= startMinute) return 0;

  const fromLocal = zonedParts(new Date(fromMs), REFRESH_QUIET_TIME_ZONE);
  const toLocal = zonedParts(new Date(toMs), REFRESH_QUIET_TIME_ZONE);

  let totalMs = 0;
  // Walk each calendar date the interval touches, by date key (UTC arithmetic
  // on the local Y/M/D components, so DST does not skip or repeat a date).
  const lastKey = Date.UTC(toLocal.year, toLocal.month - 1, toLocal.day);
  for (
    let key = Date.UTC(fromLocal.year, fromLocal.month - 1, fromLocal.day);
    key <= lastKey;
    key += 24 * 60 * 60 * 1000
  ) {
    const kd = new Date(key);
    const year = kd.getUTCFullYear();
    const month = kd.getUTCMonth();
    const day = kd.getUTCDate();
    // Offset at local noon of that date — after any 02:00 DST transition.
    const offsetMs = quietZoneOffsetMs(new Date(Date.UTC(year, month, day, 12)));
    const windowStartMs = Date.UTC(year, month, day, 0, startMinute) - offsetMs;
    const windowEndMs = Date.UTC(year, month, day, 0, endMinute) - offsetMs;
    const overlapMs =
      Math.min(toMs, windowEndMs) - Math.max(fromMs, windowStartMs);
    if (overlapMs > 0) totalMs += overlapMs;
  }

  return Math.round(totalMs / (60 * 1000));
}

export type RefreshFreshnessStatus = "ok" | "warn" | "stale";

export interface RefreshFreshness {
  /** Age of the last success in whole minutes, or null if never succeeded. */
  readonly ageMinutes: number | null;
  readonly status: RefreshFreshnessStatus;
}

/**
 * Classifies the freshness of the last successful refresh against the shared
 * SLA thresholds. Pure and I/O-free for easy unit testing.
 *
 * Boundary semantics (consistent with the existing detectStaleSource `>` rule):
 *   - ageMinutes >  STALE → "stale"
 *   - ageMinutes >  WARN  → "warn"
 *   - otherwise           → "ok"
 *   - lastSuccessAt null  → status "stale" (never succeeded is not "ok"),
 *     ageMinutes null.
 */
export function classifyRefreshFreshness(
  lastSuccessAt: Date | null,
  now: Date = new Date(),
): RefreshFreshness {
  if (lastSuccessAt === null) {
    return { ageMinutes: null, status: "stale" };
  }

  const ageMs = now.getTime() - lastSuccessAt.getTime();
  const ageMinutes = Math.round(ageMs / (1000 * 60));
  const ageMinutesExact = ageMs / (1000 * 60);

  let status: RefreshFreshnessStatus;
  if (ageMinutesExact > REFRESH_STALE_AFTER_MINUTES) {
    status = "stale";
  } else if (ageMinutesExact > REFRESH_WARN_AFTER_MINUTES) {
    status = "warn";
  } else {
    status = "ok";
  }

  return { ageMinutes, status };
}

export interface QuietAwareRefreshFreshness extends RefreshFreshness {
  /**
   * Age after subtracting the part of the interval that fell inside the
   * declared quiet window, in whole minutes. Null only when nothing has ever
   * succeeded. This is the number the SLA is applied to.
   */
  readonly effectiveAgeMinutes: number | null;
  /** Minutes of the interval that were discounted as quiet-window time. */
  readonly quietWindowMinutes: number;
}

/**
 * Freshness classifier that does not count the declared quiet window as
 * staleness. `ageMinutes` stays the RAW age so every display keeps showing the
 * truth; only the verdict moves.
 *
 * The nightly gap this exists for, in production numbers: last odds-inserting
 * success 07:48Z (01:48 CT), next scheduled run 13:00Z (07:00 CT). At 12:45Z
 * the raw age is 297m — past the 240m SLA — but 08:30-12:30Z was the quiet
 * window, so the effective age is 57m and the pipeline is exactly on schedule.
 * Conversely a paid-odds outage that starts mid-day is still caught: with no
 * quiet-window overlap the effective age equals the raw age, and a failure
 * that persists after the window ends crosses 240m normally.
 *
 * Passing `null` for `lastSuccessAt` is still "stale" — never-succeeded is not
 * made healthy by a quiet window.
 */
export function classifyRefreshFreshnessQuietWindowAware(
  lastSuccessAt: Date | null,
  now: Date = new Date(),
  options: {
    readonly startMinuteCt?: number;
    readonly endMinuteCt?: number;
  } = {},
): QuietAwareRefreshFreshness {
  if (lastSuccessAt === null) {
    return {
      ageMinutes: null,
      effectiveAgeMinutes: null,
      quietWindowMinutes: 0,
      status: "stale",
    };
  }

  const ageMs = now.getTime() - lastSuccessAt.getTime();
  const ageMinutes = Math.round(ageMs / (1000 * 60));
  const quietWindowMinutes = quietWindowOverlapMinutes(
    lastSuccessAt,
    now,
    options,
  );
  const effectiveAgeMinutes = Math.max(
    0,
    Math.round(ageMs / (1000 * 60)) - quietWindowMinutes,
  );

  let status: RefreshFreshnessStatus;
  if (effectiveAgeMinutes > REFRESH_STALE_AFTER_MINUTES) {
    status = "stale";
  } else if (effectiveAgeMinutes > REFRESH_WARN_AFTER_MINUTES) {
    status = "warn";
  } else {
    status = "ok";
  }

  return { ageMinutes, effectiveAgeMinutes, quietWindowMinutes, status };
}
