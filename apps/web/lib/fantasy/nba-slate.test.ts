import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import {
  NBA_LINEUP_SIZE,
  NBA_SALARY_CAP,
  NBA_SLOTS,
  loadRealNbaDfsSlate,
  validateNbaLineup,
  type NbaPlayer,
} from "./nba-slate";

const tempDirs: string[] = [];

function makeTempDir(): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gse-nba-slate-"));
  tempDirs.push(dir);
  return dir;
}

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir && fs.existsSync(dir)) {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  }
});

const CLEAN_FIXTURE_LINEUP: NbaPlayer[] = [
  { id: "p1", name: "Jalen Brunson", team: "NYK", positions: ["PG"], salary: 9000, projection: 44.2 },
  { id: "p2", name: "Derrick White", team: "BOS", positions: ["PG", "SG"], salary: 7400, projection: 36.1 },
  { id: "p3", name: "Mikal Bridges", team: "NYK", positions: ["SG", "SF"], salary: 6800, projection: 33.4 },
  { id: "p4", name: "Aaron Gordon", team: "DEN", positions: ["PF"], salary: 6200, projection: 30.8 },
  { id: "p5", name: "Nikola Jokic", team: "DEN", positions: ["C"], salary: 11200, projection: 58.6 },
  { id: "p6", name: "Payton Pritchard", team: "BOS", positions: ["PG"], salary: 5200, projection: 25.0 },
  { id: "p7", name: "Harrison Barnes", team: "SAS", positions: ["SF", "PF"], salary: 4200, projection: 20.1 },
  { id: "p8", name: "Luke Kornet", team: "SAS", positions: ["C"], salary: 3800, projection: 17.5 },
];
// Note: total salary = 9000+7400+6800+6200+11200+5200+4200+3800 = 53800; build under-cap variant below.
const UNDER_CAP_LINEUP: NbaPlayer[] = [
  { id: "u1", name: "Jalen Brunson", team: "NYK", positions: ["PG"], salary: 8500, projection: 44.2 },
  { id: "u2", name: "Derrick White", team: "BOS", positions: ["PG", "SG"], salary: 7000, projection: 36.1 },
  { id: "u3", name: "Mikal Bridges", team: "NYK", positions: ["SG", "SF"], salary: 6400, projection: 33.4 },
  { id: "u4", name: "Aaron Gordon", team: "DEN", positions: ["PF"], salary: 5800, projection: 30.8 },
  { id: "u5", name: "Luke Kornet", team: "SAS", positions: ["C"], salary: 4300, projection: 19.5 },
  { id: "u6", name: "Payton Pritchard", team: "BOS", positions: ["PG"], salary: 5400, projection: 25.0 },
  { id: "u7", name: "Harrison Barnes", team: "SAS", positions: ["SF", "PF"], salary: 4600, projection: 21.1 },
  { id: "u8", name: "Miles McBride", team: "NYK", positions: ["SG"], salary: 4400, projection: 20.4 },
];

describe("nba-slate", () => {
  it("exposes an 8-slot DK Classic structure under a 50000 cap", () => {
    expect(NBA_SALARY_CAP).toBe(50000);
    expect(NBA_SLOTS).toHaveLength(8);
    expect(NBA_LINEUP_SIZE).toBe(8);
  });

  it("loads real DraftKings NBA Lobby and Stage-0/3 projections with zero fictional players", () => {
    const slate = loadRealNbaDfsSlate();
    expect(slate.status).toBe("LIVE");
    expect(slate.players.length).toBeGreaterThanOrEqual(10);
    expect(slate.stage3Projections.length).toBeGreaterThanOrEqual(50);
    expect(slate.games.length).toBeGreaterThanOrEqual(1);
    expect(slate.lobby?.contestsCount ?? 0).toBeGreaterThan(0);

    const fictionalNames = [
      "Marcus Bell",
      "DeAndre Cole",
      "Tyrone Webb",
      "Julian Frost",
      "Aaron Steele",
      "Jonah Pierce",
    ];
    const allNames = new Set([
      ...slate.players.map((p) => p.name),
      ...slate.stage3Projections.map((p) => p.name),
    ]);
    for (const fakeName of fictionalNames) {
      expect(allNames.has(fakeName)).toBe(false);
    }

    for (const p of slate.players) {
      expect(p.id).toBeTruthy();
      expect(p.salary).toBeGreaterThan(0);
      expect(p.positions.length).toBeGreaterThan(0);
      expect(p.team).toMatch(/^[A-Z]{2,3}$/);
    }
    expect(new Set(slate.players.map((p) => p.id)).size).toBe(slate.players.length);
  });

  it("fails closed with OFF_DAY_OR_UNAVAILABLE when no real slate artifacts exist", () => {
    const emptyRoot = makeTempDir();
    const slate = loadRealNbaDfsSlate({ repoRoots: [emptyRoot] });
    expect(slate.status).toBe("OFF_DAY_OR_UNAVAILABLE");
    expect(slate.players).toEqual([]);
    expect(slate.stage3Projections).toEqual([]);
    expect(slate.topLineups).toEqual([]);
  });

  it("excludes Stage-0 scratched, doubtful, and book-pulled players from pool and top lineups", () => {
    const root = makeTempDir();
    fs.mkdirSync(path.join(root, "data", "nba"), { recursive: true });
    fs.mkdirSync(path.join(root, "data", "engine", "nba"), { recursive: true });

    fs.writeFileSync(
      path.join(root, "data", "nba", "stage0_truth_latest.json"),
      JSON.stringify({
        slate_date: "2026-12-02",
        scratched_players: ["Anthony Edwards"],
        doubtful_players: ["LeBron James"],
        book_pulled_star_names: ["Stephen Curry"],
      }),
      "utf-8",
    );

    fs.writeFileSync(
      path.join(root, "data", "nba", "nba_dk_dfs_verification_receipt.json"),
      JSON.stringify({
        generated_at_utc: "2026-12-02T20:38:54Z",
        live_dk_lobby: {
          source: "draftkings_nba_lobby",
          fetched_at_utc: "2026-12-02T20:38:10Z",
          contests_count: 100,
          draft_groups_count: 4,
          featured_contests_sample: [],
        },
        classic_portfolio_summary: {
          top_lineups: [
            {
              lineup_id: "CLASSIC_DIRTY",
              slots: {
                PG: { player: "Stephen Curry", team: "GSW", game_id: "g1", eligible_positions: "PG", salary: 9500, eb_projection: 45.0 },
                SG: { player: "Anthony Edwards", team: "MIN", game_id: "g1", eligible_positions: "SG", salary: 9200, eb_projection: 43.0 },
                SF: { player: "LeBron James", team: "LAL", game_id: "g1", eligible_positions: "SF/PF", salary: 9000, eb_projection: 44.0 },
                PF: { player: "Aaron Gordon", team: "DEN", game_id: "g1", eligible_positions: "PF", salary: 5800, eb_projection: 30.8 },
                C: { player: "Luke Kornet", team: "SAS", game_id: "g1", eligible_positions: "C", salary: 4300, eb_projection: 19.5 },
                G: { player: "Payton Pritchard", team: "BOS", game_id: "g1", eligible_positions: "PG", salary: 5400, eb_projection: 25.0 },
                F: { player: "Harrison Barnes", team: "SAS", game_id: "g1", eligible_positions: "SF/PF", salary: 4600, eb_projection: 21.1 },
                UTIL: { player: "Miles McBride", team: "NYK", game_id: "g1", eligible_positions: "SG", salary: 4400, eb_projection: 20.4 },
              },
            },
            {
              lineup_id: "CLASSIC_CLEAN",
              slots: {
                PG: { player: "Jalen Brunson", team: "NYK", game_id: "g1", eligible_positions: "PG", salary: 8500, eb_projection: 44.2 },
                SG: { player: "Derrick White", team: "BOS", game_id: "g1", eligible_positions: "PG/SG", salary: 7000, eb_projection: 36.1 },
                SF: { player: "Mikal Bridges", team: "NYK", game_id: "g1", eligible_positions: "SG/SF", salary: 6400, eb_projection: 33.4 },
                PF: { player: "Aaron Gordon", team: "DEN", game_id: "g1", eligible_positions: "PF", salary: 5800, eb_projection: 30.8 },
                C: { player: "Luke Kornet", team: "SAS", game_id: "g1", eligible_positions: "C", salary: 4300, eb_projection: 19.5 },
                G: { player: "Payton Pritchard", team: "BOS", game_id: "g1", eligible_positions: "PG", salary: 5400, eb_projection: 25.0 },
                F: { player: "Harrison Barnes", team: "SAS", game_id: "g1", eligible_positions: "SF/PF", salary: 4600, eb_projection: 21.1 },
                UTIL: { player: "Miles McBride", team: "NYK", game_id: "g1", eligible_positions: "SG", salary: 4400, eb_projection: 20.4 },
              },
            },
          ],
        },
      }),
      "utf-8",
    );

    const slate = loadRealNbaDfsSlate({ repoRoots: [root] });
    expect(slate.status).toBe("LIVE");
    const names = new Set(slate.players.map((p) => p.name));
    expect(names.has("Anthony Edwards")).toBe(false);
    expect(names.has("LeBron James")).toBe(false);
    expect(names.has("Stephen Curry")).toBe(false);
    expect(names.has("Jalen Brunson")).toBe(true);
    expect(slate.topLineups).toHaveLength(1);
    expect(slate.topLineups[0]?.lineupId).toBe("CLASSIC_CLEAN");
  });

  it("accepts a valid lineup and totals salary/projection", () => {
    const result = validateNbaLineup(UNDER_CAP_LINEUP);
    expect(result.valid).toBe(true);
    expect(result.errors).toEqual([]);
    expect(result.totalSalary).toBe(46400);
    expect(result.totalSalary).toBeLessThanOrEqual(NBA_SALARY_CAP);
  });

  it("rejects a lineup with the wrong size", () => {
    const result = validateNbaLineup(UNDER_CAP_LINEUP.slice(0, 7));
    expect(result.valid).toBe(false);
    expect(result.errors.some((e) => e.includes("7"))).toBe(true);
  });

  it("rejects duplicate players", () => {
    const lineup = [...UNDER_CAP_LINEUP];
    lineup[7] = lineup[0]!;
    const result = validateNbaLineup(lineup);
    expect(result.valid).toBe(false);
    expect(result.errors.some((e) => e.includes("duplicate"))).toBe(true);
  });

  it("rejects a lineup over the salary cap", () => {
    const result = validateNbaLineup(CLEAN_FIXTURE_LINEUP);
    expect(result.totalSalary).toBeGreaterThan(NBA_SALARY_CAP);
    expect(result.valid).toBe(false);
    expect(result.errors.some((e) => e.includes("exceeds cap"))).toBe(true);
  });

  it("rejects a lineup that cannot fill all slots (8 centers)", () => {
    const centers: NbaPlayer[] = Array.from({ length: 8 }, (_, i) => ({
      id: `c${i}`,
      name: `Center ${i}`,
      team: "BOS",
      positions: ["C"],
      salary: 4000,
      projection: 10,
    }));
    const result = validateNbaLineup(centers);
    expect(result.valid).toBe(false);
    expect(result.errors.some((e) => e.includes("roster slots"))).toBe(true);
  });

  it("quarantines unverified 1800 + mu*210 formula salaries and normalizes ESPN team abbreviations", () => {
    const slate = loadRealNbaDfsSlate();
    expect(slate.status).toBe("LIVE");
    expect(slate.salaryVerified).toBe(false);
    for (const p of slate.players) {
      expect(["GS", "NY", "NO", "SA", "UTAH", "WSH"]).not.toContain(p.team);
    }
  });

  it("unifies dk_draftables_verified false from Python receipt as salaryVerified=false", () => {
    const root = makeTempDir();
    fs.mkdirSync(path.join(root, "data", "nba"), { recursive: true });
    fs.mkdirSync(path.join(root, "data", "engine", "nba"), { recursive: true });
    fs.writeFileSync(
      path.join(root, "data", "nba", "nba_dk_dfs_verification_receipt.json"),
      JSON.stringify({
        generated_at_utc: "2026-12-04T15:00:00Z",
        dk_draftables_verified: false,
        live_dk_lobby: {
          source: "draftkings_nba_lobby",
          fetched_at_utc: "2026-12-04T15:00:00Z",
          contests_count: 10,
          draft_groups_count: 2,
          featured_contests_sample: [],
        },
        classic_portfolio_summary: {
          dk_draftables_verified: false,
          top_lineups: [
            {
              lineup_id: "CLASSIC_1",
              slots: {
                PG: { player: "Jalen Brunson", team: "NYK", game_id: "g1", eligible_positions: "PG", salary: 9000, eb_projection: 44.2 },
                SG: { player: "Derrick White", team: "BOS", game_id: "g1", eligible_positions: "PG/SG", salary: 7400, eb_projection: 36.1 },
                SF: { player: "Mikal Bridges", team: "NYK", game_id: "g1", eligible_positions: "SG/SF", salary: 6800, eb_projection: 33.4 },
                PF: { player: "Aaron Gordon", team: "DEN", game_id: "g2", eligible_positions: "PF", salary: 6200, eb_projection: 30.8 },
                C: { player: "Luke Kornet", team: "SAS", game_id: "g2", eligible_positions: "C", salary: 4300, eb_projection: 19.5 },
                G: { player: "Payton Pritchard", team: "BOS", game_id: "g1", eligible_positions: "PG", salary: 5200, eb_projection: 25.0 },
                F: { player: "Harrison Barnes", team: "SAS", game_id: "g2", eligible_positions: "SF/PF", salary: 4600, eb_projection: 21.1 },
                UTIL: { player: "Miles McBride", team: "NYK", game_id: "g1", eligible_positions: "SG", salary: 4400, eb_projection: 20.4 },
              },
            },
          ],
        },
      }),
      "utf-8",
    );
    const slate = loadRealNbaDfsSlate({ repoRoots: [root] });
    expect(slate.status).toBe("LIVE");
    expect(slate.salaryVerified).toBe(false);
  });
});
