import { describe, expect, it } from "vitest";
import { canMintSignalPicksNow, chicagoWallClock } from "@/lib/cron/noon-window-guard";

describe("noon-window-guard cadence and event-driven overrides", () => {
  const prodEnv = { NODE_ENV: "production" } as unknown as NodeJS.ProcessEnv;
  const baseReq = new Request("https://www.galaxysportsedge.com/api/cron/generate-signal-slate");

  it("permits Saturday NCAAF canonical windows (09:00, 11:00, 14:00 America/Chicago)", () => {
    // Saturday 2026-11-28 09:00 CT == 15:00Z (CST is UTC-6)
    const satEarly = new Date("2026-11-28T15:00:00.000Z");
    expect(chicagoWallClock(satEarly)).toEqual({ weekday: "Sat", hour: 9, minute: 0 });
    expect(canMintSignalPicksNow(baseReq, satEarly, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    // Saturday 2026-11-28 11:00 CT == 17:00Z
    const satNoon = new Date("2026-11-28T17:00:00.000Z");
    expect(chicagoWallClock(satNoon)).toEqual({ weekday: "Sat", hour: 11, minute: 0 });
    expect(canMintSignalPicksNow(baseReq, satNoon, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    // Saturday 2026-11-28 14:00 CT == 20:00Z
    const satAfternoon = new Date("2026-11-28T20:00:00.000Z");
    expect(chicagoWallClock(satAfternoon)).toEqual({ weekday: "Sat", hour: 14, minute: 0 });
    expect(canMintSignalPicksNow(baseReq, satAfternoon, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });
  });

  it("permits Sunday NCAAF opener (18:30 CT) and Monday NFL opener (08:30 CT)", () => {
    // Sunday 2026-11-29 18:30 CT == 2026-11-30 00:30Z
    const sunOpener = new Date("2026-11-30T00:30:00.000Z");
    expect(chicagoWallClock(sunOpener)).toEqual({ weekday: "Sun", hour: 18, minute: 30 });
    expect(canMintSignalPicksNow(baseReq, sunOpener, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    // Monday 2026-11-30 08:30 CT == 2026-11-30 14:30Z
    const monOpener = new Date("2026-11-30T14:30:00.000Z");
    expect(chicagoWallClock(monOpener)).toEqual({ weekday: "Mon", hour: 8, minute: 30 });
    expect(canMintSignalPicksNow(baseReq, monOpener, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });
  });

  it("keeps standard Tuesday 03:15 CT off-hours blocked while allowing event-driven alert overrides", () => {
    // Tuesday 2026-11-17 03:15 CT == 09:15Z
    const tueOffHours = new Date("2026-11-17T09:15:00.000Z");
    expect(chicagoWallClock(tueOffHours)).toEqual({ weekday: "Tue", hour: 3, minute: 15 });

    // Standard Tuesday off-hours remains strictly blocked
    expect(canMintSignalPicksNow(baseReq, tueOffHours, prodEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });

    // Query param eventAlert=1 permits execution on Tuesday off-hours
    const eventAlertReq = new Request(
      "https://www.galaxysportsedge.com/api/cron/generate-signal-slate?eventAlert=1",
    );
    expect(canMintSignalPicksNow(eventAlertReq, tueOffHours, prodEnv)).toEqual({
      allowed: true,
      reason: "event_driven_alert_override",
    });

    // Env override GSE_ENABLE_EVENT_DRIVEN_ALERTS="true" permits execution on Tuesday off-hours
    const eventAlertEnv = {
      NODE_ENV: "production",
      GSE_ENABLE_EVENT_DRIVEN_ALERTS: "true",
    } as unknown as NodeJS.ProcessEnv;
    expect(canMintSignalPicksNow(baseReq, tueOffHours, eventAlertEnv)).toEqual({
      allowed: true,
      reason: "event_driven_alert_override",
    });
  });
});
