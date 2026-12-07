import { afterEach, describe, expect, it, vi } from "vitest";
import { WEEK13_SUNDAY_COACH_WRITEUPS } from "../lib/writeups/week13-sunday-writeups";
import { getActiveUpcomingWriteups } from "../lib/writeups/coach-writeup-engine";
import { loadPublicWeek13Board } from "../lib/slate/week13-public-board-loader";
import {
  loadPublicNflPostgameFeed,
  POST_WEEK13_SUNDAY_STANDINGS_AS_OF,
  WEEK13_FINAL_RESULTS,
  resolveActiveNflSlateBanner,
} from "../lib/nfl-postgame/public-feed";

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
  afterEach(() => {
    vi.restoreAllMocks();
  });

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

  it("resolves all 13 completed Week 13 finals (1 TNF + 12 Sunday) while leaving MNF DAL @ SEA unplayed", () => {
    const completedMatchups = [
      "KC @ LAR",
      "DET @ ATL",
      "JAX @ CHI",
      "CIN @ CLE",
      "WAS @ TEN",
      "GB @ NO",
      "SF @ NYG",
      "LAC @ TB",
      "MIA @ DEN",
      "PHI @ ARI",
      "CAR @ MIN",
      "BUF @ NE",
      "HOU @ PIT",
    ];
    for (const m of completedMatchups) {
      expect(WEEK13_FINAL_RESULTS[m], `Missing final score for ${m}`).toBeDefined();
    }
    expect(WEEK13_FINAL_RESULTS["KC @ LAR"]?.scoreLine).toBe("KC 17 @ LAR 10");
    expect(WEEK13_FINAL_RESULTS["KC @ LA"]?.scoreLine).toBe("KC 17 @ LAR 10");
    expect(WEEK13_FINAL_RESULTS["CIN @ CLE"]?.scoreLine).toBe("CIN 10 @ CLE 27");
    expect(WEEK13_FINAL_RESULTS["BUF @ NE"]?.scoreLine).toBe("BUF 24 @ NE 26");
    expect(WEEK13_FINAL_RESULTS["HOU @ PIT"]?.scoreLine).toBe("HOU 10 @ PIT 13");
    expect(WEEK13_FINAL_RESULTS["DAL @ SEA"]).toBeUndefined();

    const banner = resolveActiveNflSlateBanner(new Date("2026-12-04T12:00:00Z"));
    expect(banner.week).toBe(13);
    expect(banner.headline).toContain("Week 13");
  });

  it("upgrades stale 2026-11-28 remote feed standings to the verified post-Sunday Week 13 snapshot", async () => {
    const staleTeams = (conf: string) =>
      Array.from({ length: 16 }, (_, i) => ({
        team: `${conf} Legacy Team ${i}`,
        division: `${conf} East`,
        conference: conf,
        wins: 8,
        losses: 2,
        ties: 0,
        win_pct: 0.8,
        pf: 200,
        pa: 180,
        pd: 20,
      }));
    const stalePayload = {
      schema_version: "2026.11.28-stale",
      generated_at_utc: "2026-11-28T01:20:00Z",
      nfl_season: 2026,
      factual_nfl_postgame: {
        as_of: "2026-11-28T01:20:00Z",
        standings: [...staleTeams("AFC"), ...staleTeams("NFC")],
        week11_scores: [
          {
            day: "Mon",
            date: "2026-11-23",
            time_et: "8:15PM",
            status: "COMPLETED_WINDOW",
            visitor: "Cincinnati Bengals",
            home: "Washington Commanders",
          },
        ],
      },
    };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(stalePayload), { status: 200 }),
    );
    const feed = await loadPublicNflPostgameFeed({ now: new Date("2026-12-07T22:00:00Z") });
    expect(feed.asOf).toBe(POST_WEEK13_SUNDAY_STANDINGS_AS_OF);
    expect(feed.nfcStandings[0]?.team).toBe("San Francisco 49ers");
    expect(feed.nfcStandings[0]?.wins).toBe(11);
    expect(feed.nfcStandings[0]?.losses).toBe(1);
    expect(feed.afcStandings[0]?.team).toBe("Buffalo Bills");
    expect(feed.afcStandings[0]?.wins).toBe(10);
    expect(feed.afcStandings[0]?.losses).toBe(2);
    expect(feed.nfcStandings.find((r) => r.team === "Chicago Bears")?.wins).toBe(10);
    expect(feed.afcStandings.find((r) => r.team === "Denver Broncos")?.wins).toBe(9);
    expect(feed.afcStandings.find((r) => r.team === "Kansas City Chiefs")?.wins).toBe(9);
  });
});
