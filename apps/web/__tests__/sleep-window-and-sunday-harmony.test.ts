import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const dbSpies = vi.hoisted(() => ({
  queryRaw: vi.fn(async () => [{ "?column?": 1 }]),
  ingestionRunFindFirst: vi.fn(async () => null),
  pickFindMany: vi.fn(async () => []),
  sourceSnapshotFindFirst: vi.fn(async () => null),
  jarvisMemoryFindFirst: vi.fn(async () => null),
}));

vi.mock("@sports/db", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@sports/db")>();
  return {
    ...actual,
    isStubMode: vi.fn(() => false),
    db: {
      $queryRaw: dbSpies.queryRaw,
      ingestionRun: { findFirst: dbSpies.ingestionRunFindFirst },
      pick: { findMany: dbSpies.pickFindMany, count: vi.fn(async () => 0) },
      sourceSnapshot: { findFirst: dbSpies.sourceSnapshotFindFirst },
      jarvisMemoryEvent: { findFirst: dbSpies.jarvisMemoryFindFirst },
    },
  };
});

import {
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { canMintSignalPicksNow } from "@/lib/cron/noon-window-guard";
import { probePregameCadenceObservation } from "@/lib/autonomy/pregame-cadence-probe";
import { computeLiveCapabilityProbes } from "@/lib/health/live-capability-probes";
import {
  decideSatelliteRun,
  SATELLITE_DAILY_HOUR_UTC,
} from "@/lib/ingestion/satellite-window";
import {
  isPackWindowOpen,
  NFL_2026_SCHEDULE_WINDOWS,
} from "@/lib/packages/current-slate-meta";
import { getStage5GateStatus, prismaStage5PickSource } from "@/lib/packages/stage5-gate";
import { getSingleSlateOffer } from "@/lib/packages/two-door-offers";
import { loadActiveSealedSlate } from "@/lib/slate/sealed-slate-store";
import { ACTIVE_WEEK12_SUNDAY_ENVIRONMENT_ANALYTICS } from "@/lib/engine/engine-live-bridge";
import { runJarvisJynxAutonomousBrain } from "@/lib/jarvis/stealth-skeleton-brain";
import RecordPage from "@/app/record/page";

const WEB_ROOT = resolve(__dirname, "..");

const SCHEDULED_16_CRON_ROUTES: ReadonlyArray<{
  readonly path: string;
  readonly cronName: string;
  readonly modulePath: string;
}> = [
  { path: "/api/cron/refresh-odds", cronName: "refresh-odds", modulePath: "../app/api/cron/refresh-odds/route" },
  { path: "/api/cron/board-fill", cronName: "board-fill", modulePath: "../app/api/cron/board-fill/route" },
  { path: "/api/cron/settle-picks", cronName: "settle-picks", modulePath: "../app/api/cron/settle-picks/route" },
  {
    path: "/api/cron/deliver-settlement-alerts",
    cronName: "deliver-settlement-alerts",
    modulePath: "../app/api/cron/deliver-settlement-alerts/route",
  },
  {
    path: "/api/cron/generate-signal-slate",
    cronName: "generate-signal-slate",
    modulePath: "../app/api/cron/generate-signal-slate/route",
  },
  {
    path: "/api/cron/reconcile-entitlements",
    cronName: "reconcile-entitlements",
    modulePath: "../app/api/cron/reconcile-entitlements/route",
  },
  {
    path: "/api/cron/prune-rate-limits",
    cronName: "prune-rate-limits",
    modulePath: "../app/api/cron/prune-rate-limits/route",
  },
  {
    path: "/api/cron/repair-checkout-attempts",
    cronName: "repair-checkout-attempts",
    modulePath: "../app/api/cron/repair-checkout-attempts/route",
  },
  {
    path: "/api/cron/free-spine-health",
    cronName: "free-spine-health",
    modulePath: "../app/api/cron/free-spine-health/route",
  },
  { path: "/api/cron/health-alert", cronName: "health-alert", modulePath: "../app/api/cron/health-alert/route" },
  {
    path: "/api/cron/autonomy-cycle",
    cronName: "autonomy-cycle",
    modulePath: "../app/api/cron/autonomy-cycle/route",
  },
  {
    path: "/api/cron/calibration-metrics",
    cronName: "calibration-metrics",
    modulePath: "../app/api/cron/calibration-metrics/route",
  },
  {
    path: "/api/cron/refresh-player-stats",
    cronName: "refresh-player-stats",
    modulePath: "../app/api/cron/refresh-player-stats/route",
  },
  { path: "/api/ops/daily-truth", cronName: "daily-truth", modulePath: "../app/api/ops/daily-truth/route" },
  {
    path: "/api/cron/arbiter-adjudication",
    cronName: "arbiter-adjudication",
    modulePath: "../app/api/cron/arbiter-adjudication/route",
  },
  {
    path: "/api/cron/site-wide-workflows",
    cronName: "site-wide-workflows",
    modulePath: "../app/api/cron/site-wide-workflows/route",
  },
];

describe("Neon sleep-window guards & Week 12 Sunday Nov 29 surface harmony", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.unstubAllEnvs();
    vi.useRealTimers();
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.useRealTimers();
  });

  it("enforces DST-aware 02:30-06:30 America/Chicago Neon sleep window across CST and CDT", () => {
    // CST (UTC-6): 02:30..06:30 CST == 08:30..12:30 UTC
    expect(isNeonSleepWindow(new Date("2026-11-29T08:29:00Z"))).toBe(false);
    expect(isNeonSleepWindow(new Date("2026-11-29T08:30:00Z"))).toBe(true);
    expect(isNeonSleepWindow(new Date("2026-11-29T10:15:00Z"))).toBe(true);
    expect(isNeonSleepWindow(new Date("2026-11-29T12:29:00Z"))).toBe(true);
    expect(isNeonSleepWindow(new Date("2026-11-29T12:30:00Z"))).toBe(false);

    // CDT (UTC-5): 02:30..06:30 CDT == 07:30..11:30 UTC
    expect(isNeonSleepWindow(new Date("2026-07-15T07:29:00Z"))).toBe(false);
    expect(isNeonSleepWindow(new Date("2026-07-15T07:30:00Z"))).toBe(true);
    expect(isNeonSleepWindow(new Date("2026-07-15T11:29:00Z"))).toBe(true);
    expect(isNeonSleepWindow(new Date("2026-07-15T11:30:00Z"))).toBe(false);

    // Explicit force=1 overrides sleep skip when operator forces execution
    expect(isNeonSleepWindow(new Date("2026-11-29T09:30:00Z"), "1")).toBe(false);
    expect(shouldEnforceNeonSleepWindow({ NODE_ENV: "test" })).toBe(false);
    expect(shouldEnforceNeonSleepWindow({ NODE_ENV: "production" })).toBe(true);
    expect(
      shouldEnforceNeonSleepWindow({ NODE_ENV: "test", ENFORCE_NEON_SLEEP_IN_TESTS: "true" }),
    ).toBe(true);
  });

  it("skips all 16 scheduled cron/ops routes during 02:30-06:30 CT AFTER auth (preserving 401 on unauthenticated probes)", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    // 2026-11-29T09:15:00Z == 03:15 CST (inside sleep window)
    vi.setSystemTime(new Date("2026-11-29T09:15:00Z"));
    vi.stubEnv("CRON_SECRET", "sleep-test-secret");
    vi.stubEnv("ENFORCE_NEON_SLEEP_IN_TESTS", "true");

    for (const entry of SCHEDULED_16_CRON_ROUTES) {
      const mod = (await import(/* @vite-ignore */ entry.modulePath)) as {
        GET: (req: Request) => Promise<Response>;
      };

      const unauthRes = await mod.GET(new Request(`https://www.galaxysportsedge.com${entry.path}`));
      expect(unauthRes.status, `${entry.path} must still 401 unauthenticated`).toBe(401);

      const authRes = await mod.GET(
        new Request(`https://www.galaxysportsedge.com${entry.path}`, {
          headers: { authorization: "Bearer sleep-test-secret" },
        }),
      );
      expect(authRes.status, `${entry.path} must return 200 sleep skip`).toBe(200);
      const body = (await authRes.json()) as {
        ok: boolean;
        skipped: boolean;
        reason: string;
        cron: string;
      };
      expect(body).toEqual({
        ok: true,
        skipped: true,
        reason: "neon_sleep_window_0230_0630_ct",
        cron: entry.cronName,
      });
    }

    expect(dbSpies.queryRaw).not.toHaveBeenCalled();
    expect(dbSpies.pickFindMany).not.toHaveBeenCalled();
  });

  it("serves zero-DB sleep-window fallbacks in /api/health, stage5-gate, and sealed-slate-store", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    const sleepNow = new Date("2026-11-29T09:45:00Z"); // 03:45 CST
    vi.setSystemTime(sleepNow);
    vi.stubEnv("CRON_SECRET", "sleep-test-secret");
    vi.stubEnv("ENFORCE_NEON_SLEEP_IN_TESTS", "true");

    const probes = await computeLiveCapabilityProbes(sleepNow);
    expect(probes.checks["database"]?.status).toBe("ok");
    expect(probes.checks["ingestion"]?.status).toBe("ok");

    const { GET: healthGet } = await import("@/app/api/health/route");
    const healthRes = await healthGet(
      new Request("https://www.galaxysportsedge.com/api/health", {
        headers: { authorization: "Bearer sleep-test-secret" },
      }),
    );
    expect(healthRes.status).toBe(200);
    const healthBody = (await healthRes.json()) as { ok: boolean; status: string };
    expect(healthBody.ok).toBe(true);
    expect(healthBody.status).toBe("healthy");

    const gateStatus = await getStage5GateStatus(prismaStage5PickSource, sleepNow);
    expect(typeof gateStatus.checkoutEnabled).toBe("boolean");

    const sealed = await loadActiveSealedSlate(sleepNow);
    expect(sealed.source).toBe("bundled_slate");

    expect(dbSpies.queryRaw).not.toHaveBeenCalled();
    expect(dbSpies.ingestionRunFindFirst).not.toHaveBeenCalled();
    expect(dbSpies.pickFindMany).not.toHaveBeenCalled();
    expect(dbSpies.sourceSnapshotFindFirst).not.toHaveBeenCalled();
  });

  it("pins SATELLITE_DAILY_HOUR_UTC === 13 (07:00 CST right after sleep window)", () => {
    expect(SATELLITE_DAILY_HOUR_UTC).toBe(13);
    expect(
      decideSatelliteRun(new URLSearchParams(""), new Date("2026-11-29T13:00:00Z")),
    ).toEqual({
      runFull: true,
      reason: "daily-window",
    });
    expect(
      decideSatelliteRun(new URLSearchParams(""), new Date("2026-11-29T10:00:00Z")).runFull,
    ).toBe(false);
  });

  it("activates Sunday Early, Late, and SNF T-90m windows in pregame-cadence-probe", () => {
    // Sunday Early 10:30..11:59 CST == 16:30..17:59 UTC
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-29T16:35:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(true);
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-29T18:05:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(false);

    // Sunday Late 13:35..15:24 CST == 19:35..21:24 UTC (covers 15:05 NE@LAC & 15:25 WAS@ARI/SEA@SF)
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-29T19:40:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(true);
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-29T20:00:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(true);
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-29T21:24:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(true);
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-29T21:26:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(false);

    // Sunday SNF 17:50..19:19 CST == 23:50..01:19 UTC
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-29T23:55:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(true);
    expect(
      probePregameCadenceObservation({ now: new Date("2026-11-30T01:19:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(true);

    // Monday MNF extended through 19:14 CST == 01:14 UTC
    expect(
      probePregameCadenceObservation({ now: new Date("2026-12-01T01:14:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(true);
    expect(
      probePregameCadenceObservation({ now: new Date("2026-12-01T01:16:00Z"), env: {} })
        .t90mInactivesAdjustmentDue,
    ).toBe(false);
  });

  it("clamps noon-window-guard before 12:00 PM CT Early kickoff and keeps Sunday Late open through 15:24 CT (blocking >= 15:25 CT)", () => {
    const prodEnv = { NODE_ENV: "production" } as unknown as NodeJS.ProcessEnv;
    const req = new Request("https://www.galaxysportsedge.com/api/cron/generate-signal-slate");

    // 11:45 AM CST Sunday == 17:45 UTC -> allowed before kickoff
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T17:45:00Z"), prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    // 12:00 PM CST (18:00Z) & 12:05 PM CST (18:05Z) Sunday -> blocked after Early kickoff!
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T18:00:00Z"), prodEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T18:05:00Z"), prodEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });

    // Sunday Late T-90m adjustments: 14:45 CST (20:45Z) & 15:15 CST (21:15Z) -> allowed!
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T20:45:00Z"), prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T21:15:00Z"), prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T21:24:00Z"), prodEnv)).toEqual({
      allowed: true,
      reason: "within_canonical_seal_window",
    });

    // Sunday Late kickoff clamp: 15:25 CST (21:25Z) & 15:30 CST (21:30Z) -> strictly false!
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T21:25:00Z"), prodEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });
    expect(canMintSignalPicksNow(req, new Date("2026-11-29T21:30:00Z"), prodEnv)).toEqual({
      allowed: false,
      reason: "outside_canonical_noon_or_t90_window",
    });
  });

  it("keeps SUNDAY_FULL open at 1:30 PM CT Sunday (19:30Z) for Late/SNF/MNF while SUN_EARLY closes at 12:00 PM CT", () => {
    const sun1150Ct = new Date("2026-11-29T17:50:00Z"); // 11:50 AM CST
    const sun1200Ct = new Date("2026-11-29T18:00:00Z"); // 12:00 PM CST
    const sun1330Ct = new Date("2026-11-29T19:30:00Z"); // 1:30 PM CST

    expect(isPackWindowOpen("SUN_EARLY", sun1150Ct)).toBe(true);
    expect(isPackWindowOpen("SUN_EARLY", sun1200Ct)).toBe(false);
    expect(isPackWindowOpen("SUN_EARLY", sun1330Ct)).toBe(false);

    expect(isPackWindowOpen("THANKSGIVING_SLATE", sun1330Ct)).toBe(false);
    expect(isPackWindowOpen("PRIMETIME", sun1330Ct)).toBe(false);
    expect(isPackWindowOpen("SUNDAY_FULL", sun1330Ct)).toBe(true);
    expect(isPackWindowOpen("SUNDAY_FULL", new Date("2026-12-01T01:00:00Z"))).toBe(true);
    expect(isPackWindowOpen("SUNDAY_FULL", new Date("2026-12-01T04:29:00Z"))).toBe(true);

    // Updated per ad9b2d710: Week 13 Sunday 12-game main slate + MNF DAL @ SEA = 13 games.
    const sundayOffer = getSingleSlateOffer("sunday-full-slate-pack");
    expect(sundayOffer?.gamesCount).toBe(13);

    const w13 = NFL_2026_SCHEDULE_WINDOWS.find((w) => w.week === 13);
    expect(w13?.tnfMatchup).toBe("KC @ LA");
    expect(w13?.mnfMatchup).toBe("DAL @ SEA");
    for (const wk of [13, 14, 15, 16, 17, 18]) {
      const entry = NFL_2026_SCHEDULE_WINDOWS.find((w) => w.week === wk);
      expect(entry?.sundayKickoffIso, `Week ${wk} missing sundayKickoffIso`).toBeTruthy();
    }
  });

  it("enforces zero FanDuel in stealth-skeleton-brain.ts, settled 3-0-0 (+1.32u) plain-English Week 12 breakdown on /record, and Week 12 Sunday mobile bootstrap analytics", () => {
    const brainSrc = readFileSync(
      resolve(WEB_ROOT, "lib/jarvis/stealth-skeleton-brain.ts"),
      "utf-8",
    );
    expect(brainSrc).not.toMatch(/fanduel/i);
    const dfsBrain = runJarvisJynxAutonomousBrain({ prompt: "Build DraftKings DFS core", mode: "dfs_picking" });
    expect(dfsBrain.answer).toContain("2 optimal DraftKings lineups");
    expect(dfsBrain.answer).not.toMatch(/fanduel/i);

    const recordHtml = renderToStaticMarkup(createElement(RecordPage));
    expect(recordHtml).toContain("View Week Breakdown");
    expect(recordHtml).toContain("Pre-committed Week 12 Holiday plays settled 3-0-0 (+1.32u)");
    expect(recordHtml).not.toContain("Holiday Merkle Sniper");
    expect(recordHtml).toContain("Sunday Slate Closed");
    expect(recordHtml).toContain("39-35");
    expect(recordHtml).toContain("39-38");
    expect(recordHtml).toContain("Under 37.5");
    expect(recordHtml).toContain("5-27");
    // Week 12 closed with Monday Night Football CAR @ TB final (Carolina 38 @
    // Tampa Bay 20). /record must name the result, never call it pending.
    expect(recordHtml).toContain("MNF final CAR 38 @ TB 20.");
    expect(recordHtml).not.toContain("MNF Pending");
    expect(recordHtml).not.toContain("MNF CAR @ TB pending");
    expect(recordHtml).not.toContain("Black Friday DEN @ PIT Live");

    expect(ACTIVE_WEEK12_SUNDAY_ENVIRONMENT_ANALYTICS.week).toBe(12);
    for (const m of ["NE @ LAC", "NO @ CIN", "SEA @ SF", "LV @ CLE", "CAR @ TB"]) {
      expect(ACTIVE_WEEK12_SUNDAY_ENVIRONMENT_ANALYTICS.environmentNote).toContain(m);
    }
    expect(ACTIVE_WEEK12_SUNDAY_ENVIRONMENT_ANALYTICS.environmentNote).not.toContain("%");

    const bootstrapSrc = readFileSync(
      resolve(WEB_ROOT, "app/api/mobile/v1/bootstrap/route.ts"),
      "utf-8",
    );
    expect(bootstrapSrc).toContain("ACTIVE_WEEK12_SUNDAY_ENVIRONMENT_ANALYTICS");
    expect(bootstrapSrc).not.toContain("FREE_TNF_GAME_ENVIRONMENT_ANALYTICS");
  });
});
