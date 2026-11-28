import { describe, expect, it } from "vitest";
import type { CoachGameWriteup } from "@/lib/writeups/coach-writeup-engine";
import { formatWindowSlotLabel } from "@/lib/writeups/coach-writeup-engine";
import { upcomingOnly } from "@/components/packages/storefront-order";

const SLOTS = [
  "TNF",
  "THANKSGIVING_SLATE",
  "SUN_EARLY",
  "SUN_LATE",
  "SUN_MAIN",
  "SNF",
  "MNF",
  "WEEKLY_PASS",
  "WEEKEND_PASS",
];

describe("formatWindowSlotLabel", () => {
  it("never prints a hardcoded week number", () => {
    for (const slot of SLOTS) {
      expect(formatWindowSlotLabel(slot)).not.toMatch(/Week\s+\d+/i);
      expect(formatWindowSlotLabel(slot, "New England Patriots @ Detroit Lions")).not.toMatch(
        /Week\s+\d+/i,
      );
    }
  });

  it("renders the fixture's own ET date and kickoff time", () => {
    const label = formatWindowSlotLabel(
      "SUN_EARLY",
      "New York Jets @ Miami Dolphins",
      "2026-11-29T18:00:00Z",
    );
    expect(label).toContain("Nov 29");
    expect(label).toContain("1:00 PM ET");
    expect(label).toContain("Sunday Early Window");
  });

  it("keeps a late window on its real Sunday afternoon kickoff", () => {
    const label = formatWindowSlotLabel(
      "SUN_LATE",
      "Seattle Seahawks @ San Francisco 49ers",
      "2026-11-29T21:25:00Z",
    );
    expect(label).toContain("Nov 29");
    expect(label).toContain("4:25 PM ET");
  });

  it("does not claim a week for an archived settled matchup", () => {
    const label = formatWindowSlotLabel(
      "MNF",
      "Cincinnati Bengals @ Washington Commanders",
    );
    expect(label).toContain("settled");
    expect(label).not.toMatch(/Week\s+\d+/i);
  });
});

describe("upcomingOnly", () => {
  const fixture = (kickoff: string) => ({ kickoff }) as CoachGameWriteup;
  const now = new Date("2026-11-28T04:00:00Z");

  it("drops fixtures that have kicked off", () => {
    const kept = upcomingOnly(
      [fixture("2026-11-15T14:30Z"), fixture("2026-11-27T20:00Z")],
      now,
    );
    expect(kept).toEqual([]);
  });

  it("never falls back to the expired slate when nothing is upcoming", () => {
    const allPast = [fixture("2026-11-15T14:30Z"), fixture("2026-11-16T01:20Z")];
    expect(upcomingOnly(allPast, now)).toHaveLength(0);
  });

  it("keeps upcoming fixtures in order", () => {
    const kept = upcomingOnly(
      [fixture("2026-11-15T14:30Z"), fixture("2026-11-29T18:00Z"), fixture("2026-11-29T21:25Z")],
      now,
    );
    expect(kept.map((w) => w.kickoff)).toEqual([
      "2026-11-29T18:00Z",
      "2026-11-29T21:25Z",
    ]);
  });

  it("drops an unparseable kickoff rather than treating it as upcoming", () => {
    expect(upcomingOnly([fixture("not-a-date")], now)).toEqual([]);
  });
});