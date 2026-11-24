import { describe, it, expect } from "vitest";
import {
  classifyRefreshFreshness,
  classifyRefreshFreshnessQuietWindowAware,
  quietWindowOverlapMinutes,
  isRefreshQuietWindow,
  REFRESH_WARN_AFTER_MINUTES,
  REFRESH_STALE_AFTER_MINUTES,
  REFRESH_QUIET_START_MINUTES_CT,
  REFRESH_QUIET_END_MINUTES_CT,
} from "@/lib/data-reliability/refresh-sla";

/**
 * Boundary tests for the shared Refresh SLA classifier. These pin the exact
 * cutoffs /api/health and Jarvis now share, so a future tweak to one threshold
 * can't silently change "healthy vs 503" without a failing test.
 */

const NOW = new Date("2026-06-17T12:00:00.000Z");

function minutesAgo(m: number): Date {
  return new Date(NOW.getTime() - m * 60 * 1000);
}

describe("classifyRefreshFreshness", () => {
  it("documents the expected thresholds (120m warn / 240m stale)", () => {
    expect(REFRESH_WARN_AFTER_MINUTES).toBe(120);
    expect(REFRESH_STALE_AFTER_MINUTES).toBe(240);
  });

  it("just under the warn threshold is ok", () => {
    const r = classifyRefreshFreshness(minutesAgo(REFRESH_WARN_AFTER_MINUTES - 1), NOW);
    expect(r.status).toBe("ok");
    expect(r.ageMinutes).toBe(119);
  });

  it("exactly at the warn threshold is still ok (boundary uses strict >)", () => {
    const r = classifyRefreshFreshness(minutesAgo(REFRESH_WARN_AFTER_MINUTES), NOW);
    expect(r.status).toBe("ok");
    expect(r.ageMinutes).toBe(120);
  });

  it("between warn and stale is warn", () => {
    const r = classifyRefreshFreshness(minutesAgo(180), NOW);
    expect(r.status).toBe("warn");
    expect(r.ageMinutes).toBe(180);
  });

  it("exactly at the stale threshold is still warn (boundary uses strict >)", () => {
    const r = classifyRefreshFreshness(minutesAgo(REFRESH_STALE_AFTER_MINUTES), NOW);
    expect(r.status).toBe("warn");
  });

  it("over the stale threshold is stale", () => {
    const r = classifyRefreshFreshness(minutesAgo(REFRESH_STALE_AFTER_MINUTES + 1), NOW);
    expect(r.status).toBe("stale");
    expect(r.ageMinutes).toBe(241);
  });

  it("null last-success is stale with null age (never-succeeded is never ok)", () => {
    const r = classifyRefreshFreshness(null, NOW);
    expect(r.status).toBe("stale");
    expect(r.ageMinutes).toBeNull();
  });
});

/**
 * The nightly gap this pins, in production numbers from 2026-11-24:
 *   last odds-inserting success 07:48Z (01:48 CT)
 *   next scheduled refresh cron 13:00Z (07:00 CT) — vercel.json schedules the
 *   refresh crons every 15 minutes outside UTC hours 08-12, so none fire then.
 * The raw age crosses the 240m SLA at 11:48Z, which used to hold /api/health
 * at 503 until the 13:00Z run completed. The quiet window (02:30-06:30 CT =
 * 08:30-12:30Z in CST) is idle BY DESIGN and must not be counted as staleness.
 */
describe("quiet-window aware freshness", () => {
  const LAST_SUCCESS = new Date("2026-11-24T07:48:00.000Z");

  it("declares the same 02:30-06:30 CT window the cron routes skip", () => {
    expect(REFRESH_QUIET_START_MINUTES_CT).toBe(150);
    expect(REFRESH_QUIET_END_MINUTES_CT).toBe(390);
  });

  it("reports the nightly gap as healthy at 12:45Z instead of stale", () => {
    const now = new Date("2026-11-24T12:45:00.000Z");
    const raw = classifyRefreshFreshness(LAST_SUCCESS, now);
    expect(raw.status).toBe("stale");

    const r = classifyRefreshFreshnessQuietWindowAware(LAST_SUCCESS, now);
    expect(r.ageMinutes).toBe(297); // raw age is still reported
    expect(r.quietWindowMinutes).toBe(240);
    expect(r.effectiveAgeMinutes).toBe(57);
    expect(r.status).toBe("ok");
  });

  it("stays healthy in the 13:00Z race, before the first post-window run lands", () => {
    const r = classifyRefreshFreshnessQuietWindowAware(
      LAST_SUCCESS,
      new Date("2026-11-24T13:00:00.000Z"),
    );
    expect(r.effectiveAgeMinutes).toBe(72);
    expect(r.status).toBe("ok");
  });

  it("still catches a failure that persists after the window ends", () => {
    // The 13:00Z run never landed; 2.5h of genuine silence since 12:30Z.
    const r = classifyRefreshFreshnessQuietWindowAware(
      LAST_SUCCESS,
      new Date("2026-11-24T15:30:00.000Z"),
    );
    expect(r.quietWindowMinutes).toBe(240);
    expect(r.effectiveAgeMinutes).toBe(222);
    expect(r.status).toBe("warn");
    expect(r.effectiveAgeMinutes! > 90).toBe(true); // the pager's threshold
  });

  it("catches a daytime outage with no quiet-window overlap", () => {
    const r = classifyRefreshFreshnessQuietWindowAware(
      new Date("2026-11-24T14:00:00.000Z"),
      new Date("2026-11-24T18:10:00.000Z"),
    );
    expect(r.quietWindowMinutes).toBe(0);
    expect(r.effectiveAgeMinutes).toBe(250);
    expect(r.status).toBe("stale");
  });

  it("does not make never-succeeded healthy", () => {
    const r = classifyRefreshFreshnessQuietWindowAware(null, NOW);
    expect(r.status).toBe("stale");
    expect(r.ageMinutes).toBeNull();
    expect(r.effectiveAgeMinutes).toBeNull();
  });

  it("overlap is the intersection only, clamped to the interval", () => {
    // 08:00Z-08:15Z is before the 08:30Z window start (CST).
    expect(
      quietWindowOverlapMinutes(
        new Date("2026-11-24T08:00:00.000Z"),
        new Date("2026-11-24T08:15:00.000Z"),
      ),
    ).toBe(0);
    // 08:45Z-09:45Z sits entirely inside the window.
    expect(
      quietWindowOverlapMinutes(
        new Date("2026-11-24T08:45:00.000Z"),
        new Date("2026-11-24T09:45:00.000Z"),
      ),
    ).toBe(60);
    // Reversed intervals are empty, not negative.
    expect(
      quietWindowOverlapMinutes(
        new Date("2026-11-24T09:00:00.000Z"),
        new Date("2026-11-24T08:00:00.000Z"),
      ),
    ).toBe(0);
  });

  it("boundary flags match the window on both edges", () => {
    expect(isRefreshQuietWindow(new Date("2026-11-24T08:29:00.000Z"))).toBe(false);
    expect(isRefreshQuietWindow(new Date("2026-11-24T08:30:00.000Z"))).toBe(true);
    expect(isRefreshQuietWindow(new Date("2026-11-24T12:29:00.000Z"))).toBe(true);
    expect(isRefreshQuietWindow(new Date("2026-11-24T12:30:00.000Z"))).toBe(false);
  });

  it("survives both DST transition days without absurd overlap", () => {
    // Fall back (US DST ends 2026-11-01): window still ~4h.
    expect(
      quietWindowOverlapMinutes(
        new Date("2026-11-01T00:00:00.000Z"),
        new Date("2026-11-01T18:00:00.000Z"),
      ),
    ).toBe(240);
    // Spring forward (US DST starts 2026-03-08).
    expect(
      quietWindowOverlapMinutes(
        new Date("2026-03-08T00:00:00.000Z"),
        new Date("2026-03-08T18:00:00.000Z"),
      ),
    ).toBe(240);
  });
});
