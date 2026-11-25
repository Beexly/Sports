// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

/**
 * Public freshness gate — quiet-window-aware staleness.
 *
 * `isMarketBoardOddsStale` / `isSignalBoardSlateStale` are the third consumer
 * of the shared 240m Refresh SLA in the quiet-window clamp (after /api/health
 * and traffic-heartbeat). The declared 02:30-06:30 CT Neon quiet window runs no
 * refresh cron by design, so the last odds insert ages across it every night;
 * decided on RAW age the public picks surface would read "stale" for ~72
 * minutes overnight (raw 240m crossed ~05:48 CT until the 07:00 CT refresh).
 * These tests pin that the VERDICT discounts the quiet window while a genuine
 * outage outside it is still caught, and that never-succeeded is still stale.
 *
 * Dates use a CST day (2026-11-24, after the Nov 1 DST change): 02:30-06:30 CT
 * == 08:30-12:30Z.
 */

const mocks = vi.hoisted(() => ({
  ingestionRunFindFirst:
    vi.fn<(args?: unknown) => Promise<{ completedAt: Date | null } | null>>(),
  pickFindFirst: vi.fn<(args?: unknown) => Promise<{ generatedAt?: Date; id?: string } | null>>(),
}));

vi.mock("@sports/db", () => ({
  db: {
    ingestionRun: { findFirst: mocks.ingestionRunFindFirst },
    pick: { findFirst: mocks.pickFindFirst },
  },
}));

import {
  isMarketBoardOddsStale,
  isSignalBoardSlateStale,
} from "@/lib/data-reliability/public-freshness-gate";

// 01:48 CST — the production "last odds-inserting success" time.
const LAST_ODDS = new Date("2026-11-24T07:48:00.000Z");

describe("public-freshness-gate — quiet-window-aware staleness", () => {
  const originalSurface = process.env["PUBLIC_BOARD_SURFACE"];

  beforeEach(() => {
    process.env["PUBLIC_BOARD_SURFACE"] = "market";
    mocks.ingestionRunFindFirst.mockReset();
    mocks.pickFindFirst.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    if (originalSurface === undefined) delete process.env["PUBLIC_BOARD_SURFACE"];
    else process.env["PUBLIC_BOARD_SURFACE"] = originalSurface;
  });

  describe("isMarketBoardOddsStale", () => {
    it("designed nightly gap: raw age > 240m but expected quiet idle → NOT stale", async () => {
      // 06:30 CST: raw 282m, 240m of it the declared quiet window → effective 42m.
      mocks.ingestionRunFindFirst.mockResolvedValue({ completedAt: LAST_ODDS });
      const stale = await isMarketBoardOddsStale(new Date("2026-11-24T12:30:00.000Z"));
      expect(stale).toBe(false);
    });

    it("genuine daytime outage with the same origin is still stale", async () => {
      // 11:00 CST: raw 552m, 240m quiet → effective 312m > 240m.
      mocks.ingestionRunFindFirst.mockResolvedValue({ completedAt: LAST_ODDS });
      const stale = await isMarketBoardOddsStale(new Date("2026-11-24T17:00:00.000Z"));
      expect(stale).toBe(true);
    });

    it("fresh run with zero quiet-window overlap → NOT stale", async () => {
      mocks.ingestionRunFindFirst.mockResolvedValue({
        completedAt: new Date("2026-11-24T17:00:00.000Z"),
      });
      const stale = await isMarketBoardOddsStale(new Date("2026-11-24T17:30:00.000Z"));
      expect(stale).toBe(false);
    });

    it("never-succeeded ingestion is stale even inside the quiet window", async () => {
      mocks.ingestionRunFindFirst.mockResolvedValue(null);
      const stale = await isMarketBoardOddsStale(new Date("2026-11-24T10:00:00.000Z"));
      expect(stale).toBe(true);
    });
  });

  describe("isSignalBoardSlateStale", () => {
    it("recent pick generation → NOT stale (single findFirst, no upcoming probe)", async () => {
      mocks.pickFindFirst.mockResolvedValueOnce({ generatedAt: new Date("2026-11-24T17:00:00.000Z") });
      const stale = await isSignalBoardSlateStale(new Date("2026-11-24T17:30:00.000Z"));
      expect(stale).toBe(false);
      expect(mocks.pickFindFirst).toHaveBeenCalledTimes(1);
    });

    it("stale generation but an upcoming pending pick keeps the signal board open", async () => {
      mocks.pickFindFirst
        .mockResolvedValueOnce({ generatedAt: LAST_ODDS })
        .mockResolvedValueOnce({ id: "p1" });
      const stale = await isSignalBoardSlateStale(new Date("2026-11-24T17:00:00.000Z"));
      expect(stale).toBe(false);
      expect(mocks.pickFindFirst).toHaveBeenCalledTimes(2);
    });

    it("stale generation and no upcoming pick → stale", async () => {
      mocks.pickFindFirst
        .mockResolvedValueOnce({ generatedAt: LAST_ODDS })
        .mockResolvedValueOnce(null);
      const stale = await isSignalBoardSlateStale(new Date("2026-11-24T17:00:00.000Z"));
      expect(stale).toBe(true);
    });

    it("nightly designed gap (effective age inside SLA) → NOT stale, no upcoming probe", async () => {
      mocks.pickFindFirst.mockResolvedValueOnce({ generatedAt: LAST_ODDS });
      const stale = await isSignalBoardSlateStale(new Date("2026-11-24T12:30:00.000Z"));
      expect(stale).toBe(false);
      expect(mocks.pickFindFirst).toHaveBeenCalledTimes(1);
    });
  });
});
