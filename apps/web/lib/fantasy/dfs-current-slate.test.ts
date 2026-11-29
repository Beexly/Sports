import { describe, expect, it, vi } from "vitest";

vi.mock("@sports/db", () => ({ db: {} }));

import { isOutStatus, trimToNextNflWeek } from "./dfs-current-slate";

const g = (iso: string) => ({ commenceTime: new Date(iso), id: iso });

describe("trimToNextNflWeek", () => {
  it("keeps Sunday + MNF and drops next week's TNF/Sunday games", () => {
    const games = [
      g("2026-11-29T18:00:00Z"), // Sun early
      g("2026-11-29T21:25:00Z"), // Sun late
      g("2026-11-30T01:20:00Z"), // SNF
      g("2026-12-01T01:15:00Z"), // MNF (Mon 8:15 PM ET)
      g("2026-12-04T01:15:00Z"), // next TNF
      g("2026-12-06T18:00:00Z"), // next Sunday
    ];
    expect(trimToNextNflWeek(games).map((x) => x.id)).toEqual(games.slice(0, 4).map((x) => x.id));
  });

  it("an MNF-only slate does not reach into next week", () => {
    const games = [g("2026-12-01T01:15:00Z"), g("2026-12-04T01:15:00Z")];
    expect(trimToNextNflWeek(games).map((x) => x.id)).toEqual(["2026-12-01T01:15:00Z"]);
  });

  it("from a TNF kickoff keeps the full Thursday-Monday week", () => {
    const games = [
      g("2026-12-04T01:15:00Z"),
      g("2026-12-06T18:00:00Z"),
      g("2026-12-08T01:15:00Z"),
      g("2026-12-11T01:15:00Z"),
    ];
    expect(trimToNextNflWeek(games)).toHaveLength(3);
  });

  it("returns empty for no games", () => {
    expect(trimToNextNflWeek([])).toEqual([]);
  });
});

describe("isOutStatus", () => {
  it("treats Out and IR as unavailable", () => {
    for (const s of ["Out", "OUT", " out ", "Out (IR)", "IR", "Injured Reserve"]) {
      expect(isOutStatus(s)).toBe(true);
    }
  });
  it("keeps Questionable, Doubtful, and empty statuses on the board", () => {
    for (const s of ["Questionable", "Doubtful", "", null, undefined, "Outside linebacker note"]) {
      expect(isOutStatus(s)).toBe(false);
    }
  });
});
