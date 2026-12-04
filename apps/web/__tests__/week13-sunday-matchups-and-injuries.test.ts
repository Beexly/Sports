import { describe, expect, it } from "vitest";
import { WEEK13_SUNDAY_COACH_WRITEUPS } from "../lib/writeups/week13-sunday-writeups";
import { getActiveUpcomingWriteups } from "../lib/writeups/coach-writeup-engine";
import { loadPublicWeek13Board } from "../lib/slate/week13-public-board-loader";
import { WEEK13_FINAL_RESULTS, resolveActiveNflSlateBanner } from "../lib/nfl-postgame/public-feed";

const BANNED_PUBLIC_TERMS = [
  "sinkhorn",
  "jev",
  "cholesky",
  "hmnn",
  "dropconnect",
  "tau_hat",
  "romano cqr",
  "10,000 worlds",
  "62-23-1",
  "31-11",
  "16-5",
  "14-6",
];

function collectStrings(node: unknown): string[] {
  if (typeof node === "string") return [node];
  if (Array.isArray(node)) return node.flatMap(collectStrings);
  if (node && typeof node === "object") {
    return Object.values(node).flatMap(collectStrings);
  }
  return [];
}

describe("Week 13 Sunday, SNF & MNF public matchups and injuries wiring", () => {
  it("loads all 13 upcoming Week 13 coach writeups with clean public copy", () => {
    expect(WEEK13_SUNDAY_COACH_WRITEUPS).toHaveLength(13);

    const serialized = JSON.stringify(WEEK13_SUNDAY_COACH_WRITEUPS).toLowerCase();
    for (const term of BANNED_PUBLIC_TERMS) {
      expect(serialized).not.toContain(term);
    }

    for (const w of WEEK13_SUNDAY_COACH_WRITEUPS) {
      expect(w.windowSlot).toMatch(/^(SUN_EARLY|SUN_LATE|SNF|MNF)$/);
      expect(w.sideTotalCall.sideDecision).toBe("PASS");
      expect(w.sideTotalCall.totalDecision).toBe("PASS");
      expect(w.sideTotalCall.sideConfidence).toMatch(/^(?:5\d|6\d|7[0-2])\/100$/);
      expect(w.sideTotalCall.totalConfidence).toMatch(/^(?:5\d|6\d|7[0-2])\/100$/);
      for (const s of collectStrings(w)) {
        // Confidence strings must use XX/100 rather than percentage badges
        expect(s).not.toMatch(/\b(?:confidence|conviction)\s*[:=]?\s*\d+(?:\.\d+)?%/i);
      }
    }

    const active = getActiveUpcomingWriteups(new Date("2026-12-04T12:00:00Z"));
    expect(active.length).toBeGreaterThanOrEqual(13);
    expect(active.some((w) => w.gameId.includes("HOU_PIT"))).toBe(true);
    expect(active.some((w) => w.gameId.includes("DAL_SEA"))).toBe(true);
  });

  it("loads the static Week 13 public injury and venue board across all 13 matchups", () => {
    const board = loadPublicWeek13Board();
    expect(board.games).toHaveLength(13);
    expect(board.generatedAtUtc).toBeTruthy();

    for (const g of board.games) {
      expect(g.awayTeam.length).toBeGreaterThanOrEqual(2);
      expect(g.homeTeam.length).toBeGreaterThanOrEqual(2);
      expect(g.matchup).toContain("@");
      expect(["indoor_dome", "outdoor"]).toContain(g.environment);
      expect(g.injuries).toBeTypeOf("object");
    }
  });

  it("resolves Week 13 TNF KC 17 @ LAR 10 final settlement and Week 13 banner cleanly", () => {
    expect(WEEK13_FINAL_RESULTS["KC @ LAR"]?.scoreLine).toBe("KC 17 @ LAR 10");
    expect(WEEK13_FINAL_RESULTS["KC @ LA"]?.scoreLine).toBe("KC 17 @ LAR 10");
    const banner = resolveActiveNflSlateBanner(new Date("2026-12-04T12:00:00Z"));
    expect(banner.week).toBe(13);
    expect(banner.headline).toContain("Week 13");
  });
});
