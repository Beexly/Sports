import { describe, expect, it } from "vitest";
import {
  auditAndRepairDfsLineup,
  loadActiveStage0AndDfsPool,
  redactLineupDoctorForFreeViewer,
  type LineupDoctorPoolPlayer,
  type Stage0TruthSnapshot,
} from "../lineup-doctor";

const STAGE0_FIXTURE: Stage0TruthSnapshot = {
  season: 2026,
  week: 13,
  confirmedQb1: {
    HOU: "C.J. Stroud",
    BAL: "Jacoby Brissett",
    CIN: "Joe Burrow",
  },
  excludedPlayers: [
    { name: "Tee Higgins", team: "CIN", position: "WR", reason: "OUT - Hamstring" },
    { name: "Lamar Jackson", team: "BAL", position: "QB", reason: "IR - Thumb" },
  ],
  kickoffByTeam: {
    HOU: "2026-12-07T01:20:00Z",
    BUF: "2026-12-06T21:25:00Z",
    SF: "2026-12-06T18:00:00Z",
    GB: "2026-12-06T18:00:00Z",
    LV: "2026-12-06T21:25:00Z",
    MIN: "2026-12-06T21:25:00Z",
    CIN: "2026-12-06T18:00:00Z",
    BAL: "2026-12-06T18:00:00Z",
  },
};

const POOL_FIXTURE: readonly LineupDoctorPoolPlayer[] = [
  { id: "qb1", name: "C.J. Stroud", pos: "QB", team: "HOU", opp: "PIT", salary: 6200, projectedPoints: 22.2, kickoffUtc: "2026-12-07T01:20:00Z", status: "S" },
  { id: "qb2", name: "Lamar Jackson", pos: "QB", team: "BAL", opp: "BYE", salary: 7600, projectedPoints: 0, kickoffUtc: "", status: "BYE" },
  { id: "rb1", name: "James Cook III", pos: "RB", team: "BUF", opp: "NE", salary: 7700, projectedPoints: 20.3, kickoffUtc: "2026-12-06T21:25:00Z", status: "Q" },
  { id: "rb2", name: "Christian McCaffrey", pos: "RB", team: "SF", opp: "NYG", salary: 8800, projectedPoints: 24.3, kickoffUtc: "2026-12-06T18:00:00Z", status: "S" },
  { id: "rb3", name: "Ashton Jeanty", pos: "RB", team: "LV", opp: "BYE", salary: 5400, projectedPoints: 16.6, kickoffUtc: "2026-12-06T21:25:00Z", status: "S" },
  { id: "wr1", name: "Matthew Golden", pos: "WR", team: "GB", opp: "NO", salary: 7000, projectedPoints: 13.9, kickoffUtc: "2026-12-06T18:00:00Z", status: "Q" },
  { id: "wr2", name: "Khalil Shakir", pos: "WR", team: "BUF", opp: "NE", salary: 4600, projectedPoints: 10.9, kickoffUtc: "2026-12-06T21:25:00Z", status: "S" },
  { id: "wr3", name: "Xavier Hutchinson", pos: "WR", team: "HOU", opp: "PIT", salary: 3900, projectedPoints: 7.3, kickoffUtc: "2026-12-07T01:20:00Z", status: "S" },
  { id: "wr4", name: "Tee Higgins", pos: "WR", team: "CIN", opp: "CLE", salary: 6400, projectedPoints: 0, kickoffUtc: "2026-12-06T18:00:00Z", status: "O" },
  { id: "wr5", name: "Jerry Jeudy", pos: "WR", team: "CLE", opp: "CIN", salary: 3200, projectedPoints: 7.5, kickoffUtc: "2026-12-06T18:00:00Z", status: "S" },
  { id: "te1", name: "Dalton Schultz", pos: "TE", team: "HOU", opp: "PIT", salary: 3500, projectedPoints: 8.0, kickoffUtc: "2026-12-07T01:20:00Z", status: "S" },
  { id: "te2", name: "Dalton Kincaid", pos: "TE", team: "BUF", opp: "NE", salary: 4400, projectedPoints: 8.7, kickoffUtc: "2026-12-06T21:25:00Z", status: "S" },
  { id: "dst1", name: "Vikings", pos: "DST", team: "MIN", opp: "CAR", salary: 3300, projectedPoints: 7.6, kickoffUtc: "2026-12-06T21:25:00Z", status: "S" },
];

describe("Stage-0 DraftKings Lineup Doctor", () => {
  it("validates legal 2-TE Classic roster and assigns latest-kickoff TE2 to FLEX", () => {
    const report = auditAndRepairDfsLineup(
      {
        contestType: "classic",
        players: [
          "C.J. Stroud",
          "James Cook III",
          "Christian McCaffrey",
          "Matthew Golden",
          "Khalil Shakir",
          "Jerry Jeudy",
          "Dalton Kincaid",
          "Dalton Schultz",
          "Vikings DST",
        ],
      },
      STAGE0_FIXTURE,
      POOL_FIXTURE,
    );

    expect(report.ok).toBe(true);
    expect(report.totalSalary).toBe(48_700);
    expect(report.recommendedFlexPlayer).toBe("Dalton Schultz");
    expect(report.slots.find((s) => s.resolvedName === "Dalton Schultz")?.assignedSlot).toBe("FLEX");
  });

  it("flags Stage-0 excluded players, recommends salary-legal 1-swap repair, and redacts FREE view", () => {
    const report = auditAndRepairDfsLineup(
      {
        contestType: "classic",
        players: [
          "C.J. Stroud",
          "James Cook III",
          "Christian McCaffrey",
          "Tee Higgins",
          "Khalil Shakir",
          "Xavier Hutchinson",
          "Dalton Schultz",
          "Ashton Jeanty",
          "Vikings DST",
        ],
      },
      STAGE0_FIXTURE,
      POOL_FIXTURE,
    );

    expect(report.ok).toBe(false);
    expect(report.issues.some((i) => i.includes("Tee Higgins") && i.includes("Stage-0 excluded"))).toBe(true);
    expect(report.suggestedSwaps).toHaveLength(1);
    expect(report.suggestedSwaps?.[0]?.addName).toBe("Jerry Jeudy");
    expect(report.repairedLineup?.some((s) => s.resolvedName === "Jerry Jeudy")).toBe(true);

    const freeView = redactLineupDoctorForFreeViewer(report, false);
    expect(freeView.ok).toBe(false);
    expect(freeView.issues.length).toBeGreaterThan(0);
    expect(freeView.projectedPoints).toBeNull();
    expect(freeView.suggestedSwaps).toBeNull();
    expect(freeView.repairedLineup).toBeNull();
    expect(freeView.requiresUpgradeForRepairs).toBe(true);
  });

  it("enforces 1.5x Captain multiplier in Showdown mode", () => {
    const report = auditAndRepairDfsLineup(
      {
        contestType: "showdown",
        players: [
          { name: "Christian McCaffrey", slot: "CPT" },
          "C.J. Stroud",
          "James Cook III",
          "Matthew Golden",
          "Khalil Shakir",
          "Dalton Schultz",
        ],
      },
      STAGE0_FIXTURE,
      POOL_FIXTURE,
    );

    expect(report.totalSalary).toBe(Math.round(8800 * 1.5) + 6200 + 7700 + 7000 + 4600 + 3500);
    expect(report.ok).toBe(true);
  });

  it("loads live Week 13 pool, validates active sample, and repairs UNRESOLVED and BYE/TNF slots", () => {
    const { stage0, pool } = loadActiveStage0AndDfsPool();
    expect(stage0.season).toBe(2026);
    expect(stage0.week).toBe(13);
    expect(pool.length).toBeGreaterThan(600);

    // 1. Active Week 13 sample passes cleanly
    const clean = auditAndRepairDfsLineup(
      {
        contestType: "classic",
        players: [
          "Josh Allen",
          "Christian McCaffrey",
          "James Cook III",
          "Matthew Golden",
          "Khalil Shakir",
          "Jerry Jeudy",
          "Dalton Kincaid",
          "Juwan Johnson",
          "Vikings DST",
        ],
      },
      stage0,
      pool,
    );
    expect(clean.ok).toBe(true);
    expect(clean.totalSalary).toBeLessThanOrEqual(50_000);

    // 2. P0 Bug Fix: UNRESOLVED slot still runs shape checks AND produces a cap-legal repair
    const withUnresolved = auditAndRepairDfsLineup(
      {
        contestType: "classic",
        players: [
          "Josh Allen",
          "Christian McCaffrey",
          "James Cook III",
          "Unknown Ghost Player",
          "Khalil Shakir",
          "Jerry Jeudy",
          "Dalton Kincaid",
          "Juwan Johnson",
          "Vikings DST",
        ],
      },
      stage0,
      pool,
    );
    expect(withUnresolved.ok).toBe(false);
    expect(withUnresolved.issues.some((i) => i.includes("Classic requires"))).toBe(true);
    expect(withUnresolved.suggestedSwaps).not.toBeNull();
    expect(withUnresolved.suggestedSwaps?.length).toBe(1);
    expect(withUnresolved.suggestedSwaps?.[0]?.addPos).toBe("WR");
    expect(withUnresolved.repairedLineup?.every((s) => s.status === "OK")).toBe(true);

    // 3. BYE DST (Ravens DST) and OUT WR (Stefon Diggs) both flag EXCLUDED and repair cleanly
    const withByeAndOut = auditAndRepairDfsLineup(
      {
        contestType: "classic",
        players: [
          "Josh Allen",
          "Christian McCaffrey",
          "James Cook III",
          "Stefon Diggs",
          "Khalil Shakir",
          "Jerry Jeudy",
          "Dalton Kincaid",
          "Juwan Johnson",
          "Ravens DST",
        ],
      },
      stage0,
      pool,
    );
    expect(withByeAndOut.ok).toBe(false);
    expect(withByeAndOut.issues.some((i) => i.includes("Ravens DST") && i.includes("BYE"))).toBe(true);
    expect(withByeAndOut.suggestedSwaps?.length).toBe(2);
    const repairedSal = (withByeAndOut.repairedLineup ?? []).reduce((s, x) => s + x.salary, 0);
    expect(repairedSal).toBeLessThanOrEqual(50_000);
  });
});
