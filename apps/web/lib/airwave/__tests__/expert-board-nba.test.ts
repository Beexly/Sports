import { describe, it, expect } from "vitest";
import { leaderboard } from "../grade";
import { DEMO_PUNDITS, DEMO_CLAIMS } from "../demo-ledger";
import {
  GATE_NOTE,
  MIN_DECIDED_FOR_PUBLISHED_RATE,
} from "../expert-ingestion";
import {
  loadRealNbaDfsSlate,
  NBA_SALARY_CAP,
  NBA_LINEUP_SIZE,
  validateNbaLineup,
  type NbaPlayer,
} from "../../fantasy/nba-slate";

const SAMPLE_TEST_LINEUP: NbaPlayer[] = [
  { id: "p1", name: "Guard One", team: "BOS", positions: ["PG"], salary: 6400, projection: 34.0 },
  { id: "p2", name: "Wing Two", team: "BOS", positions: ["SG"], salary: 5800, projection: 29.0 },
  { id: "p3", name: "Wing Three", team: "DEN", positions: ["SF"], salary: 6100, projection: 31.0 },
  { id: "p4", name: "Forward Four", team: "DEN", positions: ["PF"], salary: 5900, projection: 30.0 },
  { id: "p5", name: "Center Five", team: "PHI", positions: ["C"], salary: 6700, projection: 36.0 },
  { id: "p6", name: "Combo Six", team: "PHI", positions: ["PG", "SG"], salary: 5500, projection: 28.0 },
  { id: "p7", name: "Combo Seven", team: "DAL", positions: ["SF", "PF"], salary: 5400, projection: 27.5 },
  { id: "p8", name: "Util Eight", team: "DAL", positions: ["PF", "C"], salary: 5300, projection: 26.5 },
];

describe("expert board demo data (#796)", () => {
  it("scores only the fictional demo pundits, sorted most-accountable first", () => {
    const board = leaderboard(DEMO_PUNDITS, DEMO_CLAIMS);
    expect(board).toHaveLength(DEMO_PUNDITS.length);
    const demoIds = new Set(DEMO_PUNDITS.map((p) => p.id));
    for (const card of board) {
      expect(demoIds.has(card.punditId)).toBe(true);
    }
    for (let i = 1; i < board.length; i += 1) {
      expect(board[i - 1]!.accountabilityIndex).toBeGreaterThanOrEqual(
        board[i]!.accountabilityIndex,
      );
    }
  });

  it("gates real records and discloses the decided-call floor", () => {
    expect(GATE_NOTE).toContain("founder gate");
    expect(GATE_NOTE).toContain(String(MIN_DECED_FOR_PUBLISHED_RATE_SAFE()));
    // Every demo scorecard sits below the floor, so no headline rate publishes.
    for (const card of leaderboard(DEMO_PUNDITS, DEMO_CLAIMS)) {
      expect(card.hits + card.misses).toBeLessThan(
        MIN_DECIDED_FOR_PUBLISHED_RATE,
      );
      expect(card.hitRate).toBeNull();
    }
  });
});

function MIN_DECED_FOR_PUBLISHED_RATE_SAFE(): number {
  return MIN_DECIDED_FOR_PUBLISHED_RATE;
}

describe("NBA slate validator (#800)", () => {
  it("accepts a valid 8-man lineup under the cap and loads real wired slate cleanly", () => {
    const slate = loadRealNbaDfsSlate();
    expect(["LIVE", "OFF_DAY_OR_UNAVAILABLE"]).toContain(slate.status);
    const verdict = validateNbaLineup(SAMPLE_TEST_LINEUP);
    expect(verdict.errors).toEqual([]);
    expect(verdict.valid).toBe(true);
    expect(verdict.totalSalary).toBeLessThanOrEqual(NBA_SALARY_CAP);
    expect(SAMPLE_TEST_LINEUP).toHaveLength(NBA_LINEUP_SIZE);
  });

  it("rejects duplicates and over-cap stacks", () => {
    const star = SAMPLE_TEST_LINEUP[0]!;
    const dupes = Array.from({ length: NBA_LINEUP_SIZE }, () => star);
    const dupVerdict = validateNbaLineup(dupes);
    expect(dupVerdict.valid).toBe(false);
    expect(
      dupVerdict.errors.some((e) => e.includes("duplicate")),
    ).toBe(true);

    const pricey = SAMPLE_TEST_LINEUP.map((p) => ({ ...p, salary: 7500 }));
    const capVerdict = validateNbaLineup(pricey);
    expect(capVerdict.valid).toBe(false);
    expect(
      capVerdict.errors.some((e) => e.includes("exceeds cap")),
    ).toBe(true);
  });
});
