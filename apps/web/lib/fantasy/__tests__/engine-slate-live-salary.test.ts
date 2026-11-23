import { describe, it, expect } from "vitest";
import { buildEngineSlate, parseDraftKingsSalaryCsv } from "../engine-slate";

describe("web DFS live salary contract", () => {
  it("parses DraftKings public salary CSV rows without zero-salary placeholders", () => {
    const sampleCsv = [
      "Position,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev,AvgPointsPerGame",
      'QB,Dak Prescott (1001),Dak Prescott,1001,QB,6800,TEN@DAL 11/22/2026 01:00PM ET,DAL,21.5',
      'WR,CeeDee Lamb (1002),CeeDee Lamb,1002,WR/FLEX,7800,TEN@DAL 11/22/2026 01:00PM ET,DAL,19.8',
    ].join("\n");
    const parsed = parseDraftKingsSalaryCsv(sampleCsv);
    expect(parsed.byName["ceedeelamb"]).toBe(7800);
    expect(parsed.byName["dakprescott"]).toBe(6800);
    expect(parsed.byId["1001"]).toBe(6800);
  });

  it("test_web_dfs_never_serves_zero_salary_fiction", async () => {
    const report = await buildEngineSlate({
      season: 2026,
      week: 11,
      now: "2026-11-22T17:00:00Z",
      salaryByPlayerId: { p1: 7500, p2: 6000 },
    });
    expect(report.salaryIsReal).toBe(true);
    for (const p of report.players) {
      expect(p.salary).toBeGreaterThan(0);
    }
  });
});
