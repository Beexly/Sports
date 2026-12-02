// Tests for NBA Sovereign V1 cron schedule safety, zero collisions,
// Neon sleep-window enforcement (02:30-06:30 America/Chicago = 08:30-12:30 UTC CST),
// and cronAuthError bearer-only authentication on /api/cron/refresh-nba-slate.

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const dbSpies = vi.hoisted(() => ({
  sealedPacketFindFirst: vi.fn(async () => null),
  lineupAuditFindFirst: vi.fn(async () => null),
}));

vi.mock("@sports/db", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@sports/db")>();
  return {
    ...actual,
    isStubMode: vi.fn(() => false),
    db: {
      nbaSealedSlatePacket: { findFirst: dbSpies.sealedPacketFindFirst },
      nbaLineupSheafAudit: { findFirst: dbSpies.lineupAuditFindFirst },
    },
  };
});

import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";
import { GET } from "@/app/api/cron/refresh-nba-slate/route";

const APP_WEB_ROOT = resolve(__dirname, "..");

interface VercelCronSpec {
  readonly path: string;
  readonly schedule: string;
}

function readVercelCrons(): ReadonlyArray<VercelCronSpec> {
  const raw = readFileSync(resolve(APP_WEB_ROOT, "vercel.json"), "utf8");
  const parsed = JSON.parse(raw) as { crons: ReadonlyArray<VercelCronSpec> };
  return parsed.crons;
}

function expandCronField(field: string, min: number, max: number): number[] {
  const values = new Set<number>();
  for (const part of field.split(",")) {
    const token = part.trim();
    const [rangePart, stepPart] = token.split("/", 2) as [string, string | undefined];
    const step = stepPart ? Number(stepPart) : 1;
    let start: number;
    let end: number;
    if (rangePart === "*") {
      start = min;
      end = max;
    } else if (rangePart.includes("-")) {
      const [a, b] = rangePart.split("-", 2) as [string, string];
      start = Number(a);
      end = Number(b);
    } else {
      start = Number(rangePart);
      end = stepPart ? max : start;
    }
    for (let v = start; v <= end; v += step) {
      values.add(v);
    }
  }
  return [...values].sort((a, b) => a - b);
}

function expandDailySlotsUtc(schedule: string): Array<{ hour: number; minute: number }> {
  const [minField, hourField] = schedule.trim().split(/\s+/) as [string, string];
  const minutes = expandCronField(minField, 0, 59);
  const hours = expandCronField(hourField, 0, 23);
  const slots: Array<{ hour: number; minute: number }> = [];
  for (const hour of hours) {
    for (const minute of minutes) {
      slots.push({ hour, minute });
    }
  }
  return slots;
}

describe("NBA cron schedules in vercel.json: zero collisions & sleep-window safe", () => {
  it("keeps every vercel.json cron firing completely outside 08:30-12:30 UTC", () => {
    const crons = readVercelCrons();
    expect(crons.length).toBeGreaterThanOrEqual(19);

    for (const entry of crons) {
      const slots = expandDailySlotsUtc(entry.schedule);
      expect(slots.length, `${entry.path} must expand to >= 1 UTC slot`).toBeGreaterThan(0);
      for (const { hour, minute } of slots) {
        const minuteOfDayUtc = hour * 60 + minute;
        const inUtcSleepWindow = minuteOfDayUtc >= 8 * 60 + 30 && minuteOfDayUtc < 12 * 60 + 30;
        expect(
          inUtcSleepWindow,
          `${entry.path} (${entry.schedule}) fires inside 08:30-12:30 UTC at ${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}Z`,
        ).toBe(false);
      }
    }
  });

  it("keeps all 3 NBA crons outside 02:30-06:30 America/Chicago across both CST and CDT", () => {
    const nbaCrons = readVercelCrons().filter((c) =>
      c.path.startsWith("/api/cron/refresh-nba-slate"),
    );
    expect(nbaCrons.map((c) => c.path)).toEqual([
      "/api/cron/refresh-nba-slate?phase=midday",
      "/api/cron/refresh-nba-slate?phase=live",
      "/api/cron/refresh-nba-slate?phase=settle",
    ]);

    for (const entry of nbaCrons) {
      for (const { hour, minute } of expandDailySlotsUtc(entry.schedule)) {
        const hh = String(hour).padStart(2, "0");
        const mm = String(minute).padStart(2, "0");
        const cstInstant = new Date(`2026-12-02T${hh}:${mm}:00Z`);
        const cdtInstant = new Date(`2026-07-15T${hh}:${mm}:00Z`);
        expect(
          isNeonSleepWindow(cstInstant),
          `${entry.path} fires during CST sleep window at ${hh}:${mm}Z`,
        ).toBe(false);
        expect(
          isNeonSleepWindow(cdtInstant),
          `${entry.path} fires during CDT sleep window at ${hh}:${mm}Z`,
        ).toBe(false);
      }
    }
  });

  it("has zero (hour, minute) collisions between NBA crons and existing crons or among NBA crons", () => {
    const crons = readVercelCrons();
    const existingSlots = new Map<string, string[]>();
    const nbaCrons: VercelCronSpec[] = [];

    for (const entry of crons) {
      if (entry.path.startsWith("/api/cron/refresh-nba-slate")) {
        nbaCrons.push(entry);
        continue;
      }
      for (const { hour, minute } of expandDailySlotsUtc(entry.schedule)) {
        const key = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
        const list = existingSlots.get(key) ?? [];
        list.push(entry.path);
        existingSlots.set(key, list);
      }
    }

    const nbaSeen = new Map<string, string>();
    for (const nba of nbaCrons) {
      for (const { hour, minute } of expandDailySlotsUtc(nba.schedule)) {
        const key = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
        expect(
          existingSlots.get(key) ?? [],
          `NBA cron ${nba.path} collides at ${key} UTC with existing crons`,
        ).toEqual([]);
        expect(
          nbaSeen.has(key),
          `NBA cron ${nba.path} collides at ${key} UTC with ${nbaSeen.get(key)}`,
        ).toBe(false);
        nbaSeen.set(key, nba.path);
      }
    }
  });
});

describe("/api/cron/refresh-nba-slate auth & Neon sleep-window runtime behavior", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.unstubAllEnvs();
    vi.useRealTimers();
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.useRealTimers();
  });

  it("enforces cronAuthError fail-closed (500 unset, 401 missing/wrong/spoofed x-vercel-cron)", async () => {
    delete process.env["CRON_SECRET"];
    delete process.env["CRON_SECRET_PREVIOUS"];

    const unsetRes = await GET(
      new Request("https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=midday", {
        headers: { authorization: "Bearer anything" },
      }),
    );
    expect(unsetRes.status).toBe(500);

    vi.stubEnv("CRON_SECRET", "nba-cron-secret");
    vi.stubEnv("VERCEL", "1");

    const noAuthRes = await GET(
      new Request("https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=midday"),
    );
    expect(noAuthRes.status).toBe(401);

    const wrongAuthRes = await GET(
      new Request("https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=midday", {
        headers: { authorization: "Bearer wrong-secret" },
      }),
    );
    expect(wrongAuthRes.status).toBe(401);

    const spoofedRes = await GET(
      new Request("https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=midday", {
        headers: { "x-vercel-cron": "1" },
      }),
    );
    expect(spoofedRes.status).toBe(401);
    expect(dbSpies.sealedPacketFindFirst).not.toHaveBeenCalled();
    expect(dbSpies.lineupAuditFindFirst).not.toHaveBeenCalled();
  });

  it("skips all ?phase=midday|live|settle during 02:30-06:30 CT when ENFORCE_NEON_SLEEP_IN_TESTS=true with zero DB queries", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    // 2026-12-02T09:15:00Z == 03:15 CST (inside Neon sleep window)
    vi.setSystemTime(new Date("2026-12-02T09:15:00Z"));
    vi.stubEnv("CRON_SECRET", "nba-sleep-secret");
    vi.stubEnv("ENFORCE_NEON_SLEEP_IN_TESTS", "true");

    for (const phase of ["midday", "live", "settle"] as const) {
      const unauthRes = await GET(
        new Request(`https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=${phase}`),
      );
      expect(unauthRes.status).toBe(401);

      const res = await GET(
        new Request(`https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=${phase}`, {
          headers: { authorization: "Bearer nba-sleep-secret" },
        }),
      );
      expect(res.status).toBe(200);
      const body = (await res.json()) as {
        ok: boolean;
        skipped: boolean;
        reason: string;
        cron: string;
      };
      expect(body).toEqual({
        ok: true,
        skipped: true,
        reason: "neon_sleep_window_0230_0630_ct",
        cron: "refresh-nba-slate",
      });
    }

    expect(dbSpies.sealedPacketFindFirst).not.toHaveBeenCalled();
    expect(dbSpies.lineupAuditFindFirst).not.toHaveBeenCalled();
  });

  it("summarizes Stage-0, workflow readiness, and fail-closed TIER_B status when awake for each phase", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    // 2026-12-02T15:33:00Z == 09:33 CST (awake midday slot)
    vi.setSystemTime(new Date("2026-12-02T15:33:00Z"));
    vi.stubEnv("CRON_SECRET", "nba-awake-secret");
    vi.stubEnv("ENFORCE_NEON_SLEEP_IN_TESTS", "true");

    for (const phase of ["midday", "live", "settle"] as const) {
      const res = await GET(
        new Request(`https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=${phase}`, {
          headers: { authorization: "Bearer nba-awake-secret" },
        }),
      );
      expect(res.status).toBe(200);
      const body = (await res.json()) as {
        ok: boolean;
        cron: string;
        phase: string;
        oddsApiRequired: boolean;
        mutatedPublicGates: boolean;
        tierBGate: {
          readinessTier: string;
          publishOfficialPicksAllowed: boolean;
          paperLedgerOnly: boolean;
          failClosed: boolean;
        };
      };
      expect(body.ok).toBe(true);
      expect(body.cron).toBe("refresh-nba-slate");
      expect(body.phase).toBe(phase);
      expect(body.oddsApiRequired).toBe(false);
      expect(body.mutatedPublicGates).toBe(false);
      expect(body.tierBGate.readinessTier).toBe("TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING");
      expect(body.tierBGate.publishOfficialPicksAllowed).toBe(false);
      expect(body.tierBGate.paperLedgerOnly).toBe(true);
      expect(body.tierBGate.failClosed).toBe(true);
    }

    const badPhaseRes = await GET(
      new Request("https://www.galaxysportsedge.com/api/cron/refresh-nba-slate?phase=invalid", {
        headers: { authorization: "Bearer nba-awake-secret" },
      }),
    );
    expect(badPhaseRes.status).toBe(400);
  });
});
