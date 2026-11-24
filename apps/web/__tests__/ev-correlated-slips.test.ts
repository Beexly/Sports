import { describe, expect, it, vi, beforeEach } from "vitest";
import type { EvOpportunityRow } from "@/app/api/ev/route";

const mockEntitlements = vi.hoisted(() => ({
  value: {
    canSeePremiumPicks: false,
    canUseFantasyFull: false,
  },
}));

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => mockEntitlements.value),
}));

import {
  buildCorrelatedSlips,
  GET,
  isExcludedCrossBookStat,
  SAME_TEAM_CORRELATIONS,
} from "@/app/api/ev/route";

function makeEdge(overrides: Partial<EvOpportunityRow>): EvOpportunityRow {
  return {
    id: overrides.id ?? "edge-1",
    edge_type: "CROSS_BOOK_LINE_GAP",
    sport: overrides.sport ?? "NFL",
    book: overrides.book ?? "PrizePicks",
    compare_book: "Underdog",
    player_name: overrides.player_name ?? "Player One",
    team: overrides.team ?? "WAS",
    stat_display: overrides.stat_display ?? "Passing Yards",
    stat_key: overrides.stat_key ?? "pass_yds",
    direction: overrides.direction ?? "OVER",
    soft_line: overrides.soft_line ?? 240.5,
    sharp_line: overrides.sharp_line ?? 248.5,
    line_gap: 8,
    fair_prob: 0.57,
    conviction_score: 57,
    ev_5flex_pct: overrides.ev_5flex_pct ?? 5.5,
    ev_6flex_pct: 5.7,
    kelly_units: 0.44,
    snapshot_age_minutes: 0,
  };
}

describe("Wave G1: buildCorrelatedSlips and /api/ev paywall boundary", () => {
  beforeEach(() => {
    mockEntitlements.value = { canSeePremiumPicks: false, canUseFantasyFull: false };
  });

  it("pairs same-team positively correlated legs on same book & direction and skips mismatched pairs", () => {
    expect(SAME_TEAM_CORRELATIONS["pass_yds|rec_yds"]).toBe(0.48);

    const edges: EvOpportunityRow[] = [
      makeEdge({ id: "qb-yds", player_name: "Jayden Daniels", team: "WAS", book: "PrizePicks", stat_key: "pass_yds", stat_display: "Passing Yards", soft_line: 235.5, ev_5flex_pct: 6.2 }),
      makeEdge({ id: "wr-yds", player_name: "Terry McLaurin", team: "WAS", book: "PrizePicks", stat_key: "rec_yds", stat_display: "Receiving Yards", soft_line: 68.5, ev_5flex_pct: 7.4 }),
      makeEdge({ id: "wr-rec", player_name: "Terry McLaurin", team: "WAS", book: "PrizePicks", stat_key: "receptions", stat_display: "Receptions", soft_line: 5.5, ev_5flex_pct: 4.1 }),
      makeEdge({ id: "wr-other-book", player_name: "Noah Brown", team: "WAS", book: "Underdog", stat_key: "rec_yds", stat_display: "Receiving Yards", soft_line: 42.5, ev_5flex_pct: 9.0 }),
      makeEdge({ id: "wr-under", player_name: "Dyami Brown", team: "WAS", book: "PrizePicks", stat_key: "rec_yds", stat_display: "Receiving Yards", direction: "UNDER", soft_line: 30.5, ev_5flex_pct: 8.5 }),
      makeEdge({ id: "nba-pts", sport: "NBA", player_name: "Nikola Jokic", team: "DEN", book: "Underdog", stat_key: "pts", stat_display: "Points", soft_line: 27.5, ev_5flex_pct: 8.1 }),
      makeEdge({ id: "nba-ast", sport: "NBA", player_name: "Jamal Murray", team: "DEN", book: "Underdog", stat_key: "ast", stat_display: "Assists", soft_line: 6.5, ev_5flex_pct: 6.9 }),
    ];

    const slips = buildCorrelatedSlips(edges, 8);
    expect(slips).toHaveLength(2);

    const nflSlip = slips.find((s) => s.sport === "NFL");
    expect(nflSlip).toBeDefined();
    expect(nflSlip?.team).toBe("WAS");
    expect(nflSlip?.correlation_rho).toBe(0.48);
    // Average (6.2 + 7.4)/2 = 6.8 + 0.48*8 = 10.64 (beats pass_yds+receptions lower score on same pair)
    expect(nflSlip?.combined_ev_score).toBe(10.64);
    expect(nflSlip?.legs[0]).toContain("Jayden Daniels");
    expect(nflSlip?.legs[1]).toContain("Terry McLaurin OVER 68.5 Receiving Yards");

    expect(slips[0]?.combined_ev_score).toBeGreaterThanOrEqual(slips[1]?.combined_ev_score ?? 0);
  });

  it("enforces Pro redaction on GET /api/ev while preserving macro correlated_slips count", async () => {
    const resFree = await GET();
    expect(resFree.status).toBe(200);
    const bodyFree = (await resFree.json()) as {
      unlocked: boolean;
      counts: { correlated_slips: number; total_edges: number };
      edges: unknown[];
      correlatedSlips: unknown[];
    };
    expect(bodyFree.unlocked).toBe(false);
    expect(bodyFree.edges.length).toBeLessThanOrEqual(3);
    expect(bodyFree.correlatedSlips).toEqual([]);
    expect(typeof bodyFree.counts.correlated_slips).toBe("number");

    mockEntitlements.value = { canSeePremiumPicks: true, canUseFantasyFull: true };
    const resPro = await GET();
    expect(resPro.status).toBe(200);
    const bodyPro = (await resPro.json()) as {
      unlocked: boolean;
      counts: { correlated_slips: number };
      correlatedSlips: unknown[];
    };
    expect(bodyPro.unlocked).toBe(true);
    expect(bodyPro.correlatedSlips.length).toBe(bodyPro.counts.correlated_slips);
  });

  it("excludes incompatible Fantasy Score / Fantasy Points PPR formats from cross-book comparisons", () => {
    expect(isExcludedCrossBookStat("Fantasy Score")).toBe(true);
    expect(isExcludedCrossBookStat("Fantasy Points")).toBe(true);
    expect(isExcludedCrossBookStat("fp")).toBe(true);
    expect(isExcludedCrossBookStat("Passing Yards")).toBe(false);
    expect(isExcludedCrossBookStat("Receiving Yards")).toBe(false);
  });
});
