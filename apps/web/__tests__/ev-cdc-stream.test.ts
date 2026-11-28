import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import type { EvOpportunityRow } from "@/app/api/ev/route";
import {
  computeOddsCdcDeltas,
  formatDynamoDbEmulatorPutRequests,
  resetOddsCdcStreamBaseline,
} from "@/lib/ev/odds-cdc-stream";

const mockEntitlements = vi.hoisted(() => ({
  value: {
    canSeePremiumPicks: false,
    canUseFantasyFull: false,
  },
}));

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => mockEntitlements.value),
}));

import { GET } from "@/app/api/ev/stream/route";

function makeEdge(overrides: Partial<EvOpportunityRow>): EvOpportunityRow {
  return {
    id: overrides.id ?? "edge-1",
    edge_type: "CROSS_BOOK_LINE_GAP",
    sport: overrides.sport ?? "NFL",
    book: overrides.book ?? "PrizePicks",
    compare_book: "Underdog",
    player_name: overrides.player_name ?? "Jayden Daniels",
    team: overrides.team ?? "WAS",
    stat_display: overrides.stat_display ?? "Passing Yards",
    stat_key: overrides.stat_key ?? "pass_yds",
    direction: "OVER",
    soft_line: overrides.soft_line ?? 235.5,
    sharp_line: overrides.sharp_line ?? 243.5,
    line_gap: 8,
    fair_prob: 0.58,
    conviction_score: 58,
    ev_5flex_pct: overrides.ev_5flex_pct ?? 6.7,
    ev_6flex_pct: 6.9,
    kelly_units: 0.54,
    snapshot_age_minutes: 0,
  };
}

describe("Wave H4: Zero-Cost Sports Odds CDC Stream (/api/ev/stream)", () => {
  beforeEach(() => {
    mockEntitlements.value = { canSeePremiumPicks: false, canUseFantasyFull: false };
    resetOddsCdcStreamBaseline();
  });

  it("computes INSERT and MODIFY deltas with DynamoDB PK/SK keys, 1-year TTL, and emulator PutRequest shape", () => {
    const prev = [makeEdge({ id: "edge-1", soft_line: 235.5, ev_5flex_pct: 6.7 })];
    const curr = [
      makeEdge({ id: "edge-1", soft_line: 234.5, ev_5flex_pct: 7.2 }),
      makeEdge({ id: "edge-2", player_name: "Terry McLaurin", stat_key: "rec_yds", stat_display: "Receiving Yards", soft_line: 67.5, ev_5flex_pct: 6.4 }),
    ];

    const cdc = computeOddsCdcDeltas(prev, curr, "2026-11-23T23:30:00.000Z");
    expect(cdc.counts.totalEvents).toBe(2);
    expect(cdc.counts.modifies).toBe(1);
    expect(cdc.counts.inserts).toBe(1);
    expect(cdc.events[0]?.eventType).toBe("MODIFY");
    expect(cdc.events[0]?.lineDelta).toBe(-1);
    expect(cdc.events[0]?.pk).toBe("NFL#WAS#jayden_daniels");
    expect(cdc.events[0]?.sk).toContain("ODDS#");

    const epochSec = Math.floor(Date.parse("2026-11-23T23:30:00.000Z") / 1000);
    expect(cdc.events[0]?.ttlEpochSec).toBe(epochSec + 365 * 24 * 60 * 60);

    const ddb = formatDynamoDbEmulatorPutRequests(cdc.events);
    expect(ddb).toHaveLength(2);
    expect(ddb[0]?.PutRequest.Item.PK.S).toBe("NFL#WAS#jayden_daniels");
    expect(ddb[0]?.PutRequest.Item.EV_5FLEX_PCT.N).toBe("7.2");
  });

  it("enforces fail-closed Pro redaction on GET /api/ev/stream and emits valid SSE with ?format=sse", async () => {
    const reqFree = new NextRequest("https://www.galaxysportsedge.com/api/ev/stream");
    const resFree = await GET(reqFree);
    expect(resFree.status).toBe(200);
    const bodyFree = (await resFree.json()) as {
      ok: boolean;
      unlocked: boolean;
      events: unknown[];
      counts: { totalEvents: number };
    };
    expect(bodyFree.ok).toBe(true);
    expect(bodyFree.unlocked).toBe(false);
    expect(bodyFree.events).toEqual([]);
    expect(typeof bodyFree.counts.totalEvents).toBe("number");

    mockEntitlements.value = { canSeePremiumPicks: true, canUseFantasyFull: true };
    const reqSse = new NextRequest("https://www.galaxysportsedge.com/api/ev/stream?format=sse");
    const resSse = await GET(reqSse);
    expect(resSse.status).toBe(200);
    expect(resSse.headers.get("content-type")).toContain("text/event-stream");
    const textSse = await resSse.text();
    expect(textSse.startsWith("event: odds_cdc\ndata: ")).toBe(true);
  });
});
