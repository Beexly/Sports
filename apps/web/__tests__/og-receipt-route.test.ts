import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  findFirst: vi.fn<(...args: unknown[]) => Promise<unknown>>(),
}));

vi.mock("@sports/db", () => ({
  db: {
    pick: {
      findFirst: mocks.findFirst,
    },
  },
}));

import { loadVerifiedFinalReceipt, isStatusFinalGame } from "@/lib/og/receipt-card-data";
import { GET } from "@/app/api/og/receipt/route";

function baseRow(overrides: Record<string, unknown> = {}) {
  return {
    id: "pick-final-1",
    gameId: "game-final-1",
    pickType: "SPREAD",
    selection: "Kansas City Chiefs -3.5",
    line: -3.5,
    confidence: 74,
    result: "WIN",
    settledAt: new Date("2026-11-23T04:00:00.000Z"),
    isPublished: true,
    isBootstrap: false,
    game: {
      status: "FINAL",
      homeTeamName: "Kansas City Chiefs",
      awayTeamName: "Buffalo Bills",
      homeScore: 27,
      awayScore: 20,
      sport: { name: "NFL" },
    },
    proofReceipt: {
      contentHash: "abcdef1234567890deadbeef",
    },
    ...overrides,
  };
}

describe("GET /api/og/receipt — Post-Game Verified Receipt Card", () => {
  beforeEach(() => {
    mocks.findFirst.mockReset();
  });

  it("recognizes FINAL and STATUS_FINAL strictly", () => {
    expect(isStatusFinalGame("FINAL")).toBe(true);
    expect(isStatusFinalGame("STATUS_FINAL")).toBe(true);
    expect(isStatusFinalGame("SCHEDULED")).toBe(false);
    expect(isStatusFinalGame("LIVE")).toBe(false);
    expect(isStatusFinalGame(null)).toBe(false);
  });

  it("returns 400 when neither pickId nor gameId is provided", async () => {
    const res = await GET(new Request("https://www.galaxysportsedge.com/api/og/receipt"));
    expect(res.status).toBe(400);
    expect(res.headers.get("Cache-Control")).toBe("no-store");
  });

  it("returns 404 when no matching pick exists", async () => {
    mocks.findFirst.mockResolvedValue(null);
    const res = await GET(
      new Request("https://www.galaxysportsedge.com/api/og/receipt?pickId=missing"),
    );
    expect(res.status).toBe(404);
  });

  it("fails closed with 403 for SCHEDULED, LIVE, PENDING, unpublished, or bootstrap picks", async () => {
    const blockedCases = [
      baseRow({ game: { ...baseRow().game, status: "SCHEDULED" } }),
      baseRow({ game: { ...baseRow().game, status: "LIVE" } }),
      baseRow({ result: "PENDING", settledAt: null }),
      baseRow({ isPublished: false }),
      baseRow({ isBootstrap: true }),
      baseRow({ game: { ...baseRow().game, homeScore: null } }),
    ];

    for (const row of blockedCases) {
      mocks.findFirst.mockResolvedValueOnce(row);
      const res = await GET(
        new Request("https://www.galaxysportsedge.com/api/og/receipt?pickId=pick-final-1"),
      );
      expect(res.status).toBe(403);
      expect(res.headers.get("Cache-Control")).toBe("no-store");
    }
  });

  it("returns a verified STATUS_FINAL PNG receipt image and honest WIN/LOSS metadata with XX/100 confidence", async () => {
    for (const outcome of ["WIN", "LOSS"] as const) {
      mocks.findFirst.mockResolvedValueOnce(baseRow({ result: outcome }));
      const lookup = await loadVerifiedFinalReceipt({ pickId: "pick-final-1" });
      expect(lookup.ok).toBe(true);
      if (lookup.ok) {
        expect(lookup.data.statusLabel).toBe("STATUS_FINAL");
        expect(lookup.data.result).toBe(outcome);
        expect(lookup.data.confidenceLabel).toBe("74/100");
        expect(lookup.data.confidenceLabel).not.toContain("%");
        expect(lookup.data.receiptHashShort).toBe("abcdef123456");
      }

      mocks.findFirst.mockResolvedValueOnce(baseRow({ result: outcome }));
      const res = await GET(
        new Request("https://www.galaxysportsedge.com/api/og/receipt?pickId=pick-final-1"),
      );
      expect(res.status).toBe(200);
      expect(res.headers.get("content-type")).toContain("image/png");
      expect(res.headers.get("Cache-Control")).toContain("public");
    }
  });
});
