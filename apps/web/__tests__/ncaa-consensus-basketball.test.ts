import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { parseEspnScoreboard } from "@/lib/data-sources/free-adapters/espn-scores";
import { parseHenrygdScoreboard } from "@/lib/data-sources/free-adapters/henrygd-ncaa";
import {
  crossCheckNcaaScores,
  toComparableFromEspn,
  toComparableFromHenrygd,
  type ComparableGame,
} from "@/lib/data-sources/ncaa-consensus";

const FIX = resolve(__dirname, "fixtures");
const read = (f: string) => JSON.parse(readFileSync(resolve(FIX, f), "utf8"));

// The same consensus that confirms football also confirms basketball (March Madness),
// because it joins on stable team abbreviations and is sport-agnostic.
const espn = parseEspnScoreboard(read("espn-ncaab-scoreboard.json"), "ncaab")
  .map(toComparableFromEspn)
  .filter((g): g is ComparableGame => g !== null);
const henry = parseHenrygdScoreboard(read("henrygd-basketball-scoreboard.json")).map(toComparableFromHenrygd);

describe("NCAA basketball cross-source consensus", () => {
  it("confirms men's basketball finals agreed by ESPN and henrygd", () => {
    const report = crossCheckNcaaScores(espn, henry);
    expect(report.summary.confirmed).toBeGreaterThanOrEqual(2);
    expect(report.summary.conflicts).toBe(0);
  });

  it("matches the Houston game across both sources with identical scores", () => {
    const report = crossCheckNcaaScores(espn, henry);
    const hou = report.agreements.find((a) => a.matchupKey.includes("HOU"));
    expect(hou).toBeDefined();
    expect(hou!.a.home).toBe(hou!.b.home);
    expect(hou!.a.away).toBe(hou!.b.away);
  });

  it("still flags a tampered basketball score as a conflict", () => {
    const tampered = henry.map((g) => ({ ...g, home: { ...g.home, score: 200 } }));
    const report = crossCheckNcaaScores(espn, tampered);
    expect(report.summary.confirmed).toBe(0);
    expect(report.summary.conflicts).toBeGreaterThanOrEqual(2);
  });

  it("confirms mismatched-abbreviation finals via school-name fallback and still catches score conflicts", () => {
    const espnGames: ComparableGame[] = [
      {
        source: "espn-public-api",
        date: "2026-11-28",
        completed: true,
        home: { abbr: "NCSU", name: "NC State Wolfpack", score: 96 },
        away: { abbr: "ELON", name: "Elon Phoenix", score: 72 },
      },
      {
        source: "espn-public-api",
        date: "2026-11-28",
        completed: true,
        home: { abbr: "HALL", name: "Seton Hall Pirates", score: 92 },
        away: { abbr: "SIE", name: "Siena Saints", score: 89 },
      },
      {
        source: "espn-public-api",
        date: "2026-11-28",
        completed: true,
        home: { abbr: "INST", name: "Indiana State Sycamores", score: 91 },
        away: { abbr: "IUC", name: "IU Columbus Crimson Pride", score: 41 },
      },
    ];
    const henryGames: ComparableGame[] = [
      {
        source: "henrygd-ncaa",
        date: "2026-11-28",
        completed: true,
        home: { abbr: "NCST", name: "NC State", score: 96 },
        away: { abbr: "ELON", name: "Elon", score: 72 },
      },
      {
        source: "henrygd-ncaa",
        date: "2026-11-28",
        completed: true,
        home: { abbr: "SETON", name: "Seton Hall", score: 92 },
        away: { abbr: "SIENA", name: "Siena", score: 89 },
      },
      {
        source: "henrygd-ncaa",
        date: "2026-11-28",
        completed: true,
        home: { abbr: "INDST", name: "Indiana St.", score: 91 },
        away: { abbr: "", name: "IU Columbus", score: 41 },
      },
    ];

    const report = crossCheckNcaaScores(espnGames, henryGames);
    expect(report.summary.confirmed).toBe(3);
    expect(report.summary.conflicts).toBe(0);

    const tamperedHenry = henryGames.map((g, i) =>
      i === 1 ? { ...g, away: { ...g.away, score: 80 } } : g,
    );
    const conflictReport = crossCheckNcaaScores(espnGames, tamperedHenry);
    expect(conflictReport.summary.confirmed).toBe(2);
    expect(conflictReport.summary.conflicts).toBe(1);
  });
});
