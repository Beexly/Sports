import { describe, expect, it } from "vitest";
import { canMintSignalPicksNow, chicagoWallClock } from "@/lib/cron/noon-window-guard";

describe("noon-window-guard cadence, Neon sleep window, and conjunction event-alert overrides", () => {
  const prodEnv = { NODE_ENV: "production" } as unknown as NodeJS.ProcessEnv;
  const eventAlertEnabledEnv = {
    NODE_ENV: "production",
    GSE_ENABLE_EVENT_DRIVEN_ALERTS: "true",
  } as unknown as NodeJS.ProcessEnv;
  const baseReq = new Request("https://www.galaxysportsedge.com/api/cron/generate-signal-slate");
  const eventAlertReq = new Request(
    "https://www.galaxysportsedge.com/api/cron/generate-signal-slate?eventAlert=1",
  );

  it("permits Saturday NCAAF canonical windows (09:00, 11:00, 14:00 America/Chicago)", () => {
    const satEarly = new Date("2026-11-28T15:00:00.000Z");
    expect(chicagoWallClock(satEarly)).toEqual({ weekday: "Sat", hour: 9, minute: 0 });
    expect(canMintSignalPicksNow(baseReq, satEarly, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    const satNoon = new Date("2026-11-28T17:00:00.000Z");
    expect(chicagoWallClock(satNoon)).toEqual({ weekday: "Sat", hour: 11, minute: 0 });
    expect(canMintSignalPicksNow(baseReq, satNoon, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    const satAfternoon = new Date("2026-11-28T20:00:00.000Z");
    expect(chicagoWallClock(satAfternoon)).toEqual({ weekday: "Sat", hour: 14, minute: 0 });
    expect(canMintSignalPicksNow(baseReq, satAfternoon, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });
  });

  it("permits Sunday NCAAF opener (18:30 CT) and Monday NFL opener (08:30 CT)", () => {
    const sunOpener = new Date("2026-11-30T00:30:00.000Z");
    expect(chicagoWallClock(sunOpener)).toEqual({ weekday: "Sun", hour: 18, minute: 30 });
    expect(canMintSignalPicksNow(baseReq, sunOpener, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    const monOpener = new Date("2026-11-30T14:30:00.000Z");
    expect(chicagoWallClock(monOpener)).toEqual({ weekday: "Mon", hour: 8, minute: 30 });
    expect(canMintSignalPicksNow(baseReq, monOpener, prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });
  });

  it("blocks 02:30-06:30 CT Neon Sleep Window across standard runs and automated overrides while requiring BOTH GSE_ENABLE_EVENT_DRIVEN_ALERTS=true AND ?eventAlert=1 outside sleep hours", () => {
    // 1. Tuesday 03:15 CT == 09:15Z (inside 02:30-06:30 CT Neon Sleep Window): blocked across standard runs & automated overrides (GSE_ALLOW_OFF_CADENCE_MINT, ?sealWindow=1, ?eventAlert=1)
    const tueSleepWindow = new Date("2026-11-17T09:15:00.000Z");
    expect(chicagoWallClock(tueSleepWindow)).toEqual({ weekday: "Tue", hour: 3, minute: 15 });
    expect(canMintSignalPicksNow(baseReq, tueSleepWindow, prodEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });
    expect(
      canMintSignalPicksNow(
        baseReq,
        tueSleepWindow,
        { NODE_ENV: "production", GSE_ALLOW_OFF_CADENCE_MINT: "true" } as unknown as NodeJS.ProcessEnv,
      ),
    ).toEqual({
      allowed: false,
      reason: "neon_sleep_window_active",
    });
    expect(
      canMintSignalPicksNow(
        new Request("https://www.galaxysportsedge.com/api/cron/generate-signal-slate?sealWindow=1"),
        tueSleepWindow,
        prodEnv,
      ),
    ).toEqual({
      allowed: false,
      reason: "neon_sleep_window_active",
    });
    expect(canMintSignalPicksNow(eventAlertReq, tueSleepWindow, eventAlertEnabledEnv)).toEqual({
      allowed: false,
      reason: "neon_sleep_window_active",
    });

    // 2. Tuesday 15:15 CT == 21:15Z (awake hours, outside canonical seal windows):
    const tueAwakeOffCadence = new Date("2026-11-17T21:15:00.000Z");
    expect(chicagoWallClock(tueAwakeOffCadence)).toEqual({ weekday: "Tue", hour: 15, minute: 15 });

    // Standard cron tick stays blocked even when GSE_ENABLE_EVENT_DRIVEN_ALERTS=true (no 24/7 bypass!)
    expect(canMintSignalPicksNow(baseReq, tueAwakeOffCadence, eventAlertEnabledEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });

    // ?eventAlert=1 alone stays blocked when GSE_ENABLE_EVENT_DRIVEN_ALERTS is unset
    expect(canMintSignalPicksNow(eventAlertReq, tueAwakeOffCadence, prodEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });

    // Conjunction (GSE_ENABLE_EVENT_DRIVEN_ALERTS="true" + ?eventAlert=1) permits awake event alert
    expect(canMintSignalPicksNow(eventAlertReq, tueAwakeOffCadence, eventAlertEnabledEnv)).toEqual({
      allowed: true,
      reason: "event_driven_alert_override",
    });
  });
});
