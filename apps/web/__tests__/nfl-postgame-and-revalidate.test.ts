import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const cacheMocks = vi.hoisted(() => ({
  revalidateTag: vi.fn<(tag: string) => void>(),
  revalidatePath: vi.fn<(path: string) => void>(),
}));

vi.mock("next/cache", () => ({
  revalidateTag: cacheMocks.revalidateTag,
  revalidatePath: cacheMocks.revalidatePath,
}));

import {
  BLACK_FRIDAY_FINAL_UTC_MS,
  inNeonSleepWindow,
  loadPublicNflPostgameFeed,
  normaliseWeek11Games,
  resolveActiveNflSlateBanner,
  WEEK12_FINAL_RESULTS,
  WEEK12_HOLIDAY_SCHEDULE,
  WEEK12_SUNDAY_ONLY_GAMES,
  WEEK12_SUNDAY_SCHEDULE,
} from "@/lib/nfl-postgame/public-feed";
import { POST as revalidatePost } from "@/app/api/revalidate/route";

describe("inNeonSleepWindow (02:30-06:30 America/Chicago)", () => {
  // November 23, 2026 is CST (UTC-6).
  it("returns false at 02:29 CST", () => {
    const dt = new Date("2026-11-23T08:29:00Z");
    expect(inNeonSleepWindow(dt)).toBe(false);
  });

  it("returns true at 02:30 CST", () => {
    const dt = new Date("2026-11-23T08:30:00Z");
    expect(inNeonSleepWindow(dt)).toBe(true);
  });

  it("returns true at 06:29 CST", () => {
    const dt = new Date("2026-11-23T12:29:00Z");
    expect(inNeonSleepWindow(dt)).toBe(true);
  });

  it("returns false at 06:30 CST", () => {
    const dt = new Date("2026-11-23T12:30:00Z");
    expect(inNeonSleepWindow(dt)).toBe(false);
  });
});

describe("resolveActiveNflSlateBanner", () => {
  it("shows Week 11 MNF before 2026-11-24T05:00:00Z when mnfFinal is false", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-23T23:00:00Z"), false);
    expect(banner.phase).toBe("WEEK_11_MNF");
    expect(banner.week).toBe(11);
    expect(banner.headline).toContain("Cincinnati Bengals @ Washington Commanders");
    expect(banner.games).toHaveLength(1);
    expect(banner.games[0]?.matchup).toBe("CIN @ WAS");
  });

  it("advances to Week 12 Thanksgiving & Holiday slate when mnfFinal is true", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-24T04:15:00Z"), true);
    expect(banner.phase).toBe("WEEK_12_THANKSGIVING");
    expect(banner.week).toBe(12);
    expect(banner.games.map((g) => g.matchup)).toEqual([
      "GB @ LAR",
      "CHI @ DET",
      "PHI @ DAL",
      "KC @ BUF",
      "DEN @ PIT",
    ]);
  });

  it("auto-advances to Week 12 Thanksgiving & Holiday slate at/after 2026-11-24T05:00:00Z", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-24T05:00:00Z"), false);
    expect(banner.phase).toBe("WEEK_12_THANKSGIVING");
    expect(banner.week).toBe(12);
    expect(banner.games).toHaveLength(5);
  });

  it("stops calling the Black Friday game Today once it kicks off", () => {
    const pregame = resolveActiveNflSlateBanner(new Date("2026-11-27T19:00:00Z"), false);
    expect(pregame.headline).toContain("Today");

    const live = resolveActiveNflSlateBanner(new Date("2026-11-27T20:40:00Z"), false);
    expect(live.headline).toBe("Black Friday Live: Denver Broncos @ Pittsburgh Steelers");
    expect(live.summary).not.toContain("Today 3:00 PM ET");

    const finished = resolveActiveNflSlateBanner(new Date("2026-11-28T02:00:00Z"), false);
    expect(finished.headline).toBe("Black Friday Final: DEN 5 @ PIT 27");
    expect(finished.summary).toContain("Black Friday final: DEN 5 @ PIT 27");
    expect(finished.summary).toContain("Sunday");
  });

  it("never calls a finished holiday game Today or Live, and always reports its final score", () => {
    const finished = resolveActiveNflSlateBanner(new Date("2026-11-28T02:00:00Z"), false);
    expect(finished.headline).not.toContain("Today");
    expect(finished.headline).not.toContain("Live");
    expect(finished.summary).not.toContain("Today 3:00 PM ET");
  });
});

describe("Week 12 holiday finals integrity", () => {
  it("records a real final score for DEN @ PIT (Pittsburgh 27, Denver 5)", () => {
    expect(WEEK12_FINAL_RESULTS["DEN @ PIT"]).toEqual({
      scoreLine: "DEN 5 @ PIT 27",
      margin: "Pittsburgh Steelers +22",
    });
  });

  it("has a final for every holiday game once the Black Friday window closes", () => {
    // Invariant: a game whose kickoff has passed must never render as upcoming.
    const now = new Date("2026-11-28T02:00:00Z");
    expect(now.getTime()).toBeGreaterThanOrEqual(BLACK_FRIDAY_FINAL_UTC_MS);
    for (const game of WEEK12_HOLIDAY_SCHEDULE) {
      expect(WEEK12_FINAL_RESULTS[game.matchup], `${game.matchup} missing a final`).toBeDefined();
    }
    expect(Object.keys(WEEK12_FINAL_RESULTS)).toHaveLength(WEEK12_HOLIDAY_SCHEDULE.length);
  });

  it("keeps the Week 12 Sunday slate complete: 10 Sunday games plus MNF", () => {
    const sunday = WEEK12_SUNDAY_SCHEDULE.filter((g) => g.day === "Sun");
    const monday = WEEK12_SUNDAY_SCHEDULE.filter((g) => g.day === "Mon");
    expect(sunday).toHaveLength(10);
    expect(monday).toHaveLength(1);
    expect(monday[0]?.matchup).toBe("CAR @ TB");
    expect(monday[0]?.date).toBe("2026-11-30");
    // Sunday games are not yet played, so they must never carry a final score.
    for (const game of WEEK12_SUNDAY_SCHEDULE) {
      expect(WEEK12_FINAL_RESULTS[game.matchup]).toBeUndefined();
    }
  });

  it("exposes the Sunday slate on the feed and renders it on /matchups", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("offline"));
    const feed = await loadPublicNflPostgameFeed({ now: new Date("2026-11-27T23:00:00Z") });
    expect(feed.week12SundayGames).toHaveLength(11);
    vi.restoreAllMocks();
    const src = readFileSync(join(__dirname, "..", "app", "matchups", "page.tsx"), "utf8");
    expect(src).toContain("feed.week12SundayGames");
    expect(src).toContain("WEEK12_FINAL_RESULTS");
  });

  it("counts Sunday games and MNF separately on the header", () => {
    // The header once said "Week 12 Sunday: 11 games" because it counted the
    // Monday game, while the summary line below said 10. Both numbers now
    // derive from WEEK12_SUNDAY_ONLY_GAMES.
    expect(WEEK12_SUNDAY_ONLY_GAMES).toHaveLength(10);
    expect(WEEK12_SUNDAY_SCHEDULE).toHaveLength(11);
    expect(WEEK12_SUNDAY_ONLY_GAMES.every((game) => game.day === "Sun")).toBe(true);
    const src = readFileSync(join(__dirname, "..", "app", "matchups", "page.tsx"), "utf8");
    expect(src).toContain("WEEK12_SUNDAY_ONLY_GAMES.length");
    expect(src).not.toContain("Week 12 Sunday: ${feed.week12SundayGames.length} games");
  });
});

describe("loadPublicNflPostgameFeed", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns verified static standings during Neon sleep window without fetching", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const feed = await loadPublicNflPostgameFeed({
      now: new Date("2026-11-23T09:00:00Z"), // 03:00 CST
    });
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(feed.sourceMode).toBe("sleep-window-fallback");
    expect(feed.afcStandings).toHaveLength(16);
    expect(feed.nfcStandings).toHaveLength(16);
    expect(feed.week11Games).toHaveLength(13);
    expect(feed.afcStandings[0]?.team).toBe("Buffalo Bills");
    expect(feed.nfcStandings[0]?.team).toBe("San Francisco 49ers");
  });

  it("exposes only factual standings columns (no proprietary rating keys, no markers)", async () => {
    const feed = await loadPublicNflPostgameFeed({ now: new Date("2026-11-23T09:00:00Z") });
    const factualKeys = [
      "conference",
      "division",
      "losses",
      "pa",
      "pd",
      "pf",
      "team",
      "ties",
      "winPct",
      "winPctNum",
      "wins",
    ];
    for (const row of [...feed.afcStandings, ...feed.nfcStandings]) {
      expect(Object.keys(row).sort()).toEqual(factualKeys);
      for (const banned of ["srs", "mov", "sos", "osrs", "dsrs"]) {
        expect(row).not.toHaveProperty(banned);
      }
      expect(row.team).not.toMatch(/[*+]/);
    }
  });

  it("sorts standings by win pct, then point differential, then team name", async () => {
    const feed = await loadPublicNflPostgameFeed({ now: new Date("2026-11-23T09:00:00Z") });
    for (const rows of [feed.afcStandings, feed.nfcStandings]) {
      for (let i = 1; i < rows.length; i += 1) {
        const prev = rows[i - 1];
        const cur = rows[i];
        if (!prev || !cur) throw new Error("missing standings row");
        if (prev.winPctNum === cur.winPctNum) {
          if (prev.pd === cur.pd) {
            expect(prev.team.localeCompare(cur.team)).toBeLessThanOrEqual(0);
          } else {
            expect(prev.pd).toBeGreaterThan(cur.pd);
          }
        } else {
          expect(prev.winPctNum).toBeGreaterThan(cur.winPctNum);
        }
      }
    }
  });

  it("normalises a lingering MNF_TONIGHT status after the Week 12 transition", async () => {
    const before = await loadPublicNflPostgameFeed({ now: new Date("2026-11-23T09:00:00Z") });
    expect(before.week11Games.some((g) => g.status === "MNF_TONIGHT")).toBe(true);
    expect(before.activeSlate.phase).toBe("WEEK_11_MNF");

    const after = await loadPublicNflPostgameFeed({ now: new Date("2026-11-24T10:00:00Z") });
    expect(after.activeSlate.phase).toBe("WEEK_12_THANKSGIVING");
    expect(after.week11Games.some((g) => g.status === "MNF_TONIGHT")).toBe(false);
    expect(after.week11Games.find((g) => g.day === "Mon")?.status).toBe("COMPLETED_WINDOW");

    expect(normaliseWeek11Games(before.week11Games, new Date("2026-11-23T23:00:00Z"), false)).toEqual(
      before.week11Games,
    );
    const finalFlag = normaliseWeek11Games(before.week11Games, new Date("2026-11-23T23:00:00Z"), true);
    expect(finalFlag.some((g) => g.status === "MNF_TONIGHT")).toBe(false);
  });

  it("prefers factual_nfl_postgame and drops proprietary columns from legacy tables", async () => {
    const teams = (conf: string, prefix: string) =>
      Array.from({ length: 16 }, (_, i) => ({
        team: `${prefix} Team ${i}*`,
        division: `${conf} East`,
        conference: conf,
        wins: 10 - (i % 10),
        losses: i % 10,
        ties: 0,
        win_pct: (10 - (i % 10)) / 10,
        pf: 200 + i,
        pa: 180 + i,
        pd: 20,
      }));
    const body = {
      factual_nfl_postgame: {
        standings: [...teams("AFC", "A"), ...teams("NFC", "N")],
        week11_scores: [
          {
            day: "Mon",
            date: "2026-11-23",
            time_et: "8:15PM",
            status: "MNF_TONIGHT",
            visitor: "Cincinnati Bengals",
            home: "Washington Commanders",
          },
        ],
      },
    };
    vi.spyOn(globalThis, "fetch").mockImplementation(async () => new Response(JSON.stringify(body), { status: 200 }));
    const feed = await loadPublicNflPostgameFeed({ now: new Date("2026-11-23T18:00:00Z") });
    expect(feed.sourceMode).toBe("remote-feed");
    expect(feed.afcStandings).toHaveLength(16);
    expect(feed.afcStandings[0]?.team).toMatch(/^A Team/);
    expect(feed.afcStandings[0]?.team).not.toMatch(/[*+]/);
    expect(feed.week11Games[0]?.status).toBe("MNF_TONIGHT");
    expect(feed.week12HolidayGames).toHaveLength(5);

    const afterTransition = await loadPublicNflPostgameFeed({
      now: new Date("2026-11-24T18:00:00Z"),
    });
    expect(afterTransition.week11Games[0]?.status).toBe("COMPLETED_WINDOW");
  });

  it("falls back to the legacy table rows using factual columns only", async () => {
    const legacyRows = (conf: string) =>
      Array.from({ length: 16 }, (_, i) => [
        `${conf} Club ${i}+`,
        `${conf} North`,
        "8",
        "2",
        "0",
        ".800",
        "250",
        "200",
        "50",
        "9.9",
        "1.0",
        "8.9",
        "4.0",
        "4.9",
      ]);
    const body = {
      tables: {
        pfr_2026_afc_standings_post_wk11_sun: { as_of: "x", rows: legacyRows("AFC") },
        pfr_2026_nfc_standings_post_wk11_sun: { rows: legacyRows("NFC") },
        pfr_2026_week11_scores_and_mnf: {
          rows: [
            ["11", "Mon", "2026-11-23", "8:15PM", "MNF_TONIGHT", "Cincinnati Bengals", "", "Washington Commanders", "", "x"],
          ],
        },
      },
    };
    vi.spyOn(globalThis, "fetch").mockImplementation(async () => new Response(JSON.stringify(body), { status: 200 }));
    const feed = await loadPublicNflPostgameFeed({ now: new Date("2026-11-23T18:00:00Z") });
    expect(feed.sourceMode).toBe("remote-feed");
    const row = feed.nfcStandings[0];
    expect(row).toBeDefined();
    expect(row?.team).not.toMatch(/[*+]/);
    expect(row).not.toHaveProperty("srs");
    expect(row?.pd).toBe(50);
  });

  it("uses phase-driven page copy with no SRS wording", () => {
    const pageDir = join(__dirname, "..", "app");
    const standings = readFileSync(join(pageDir, "standings", "page.tsx"), "utf8");
    const matchups = readFileSync(join(pageDir, "matchups", "page.tsx"), "utf8");
    for (const src of [standings, matchups]) {
      expect(src).not.toMatch(/\bSRS\b|Simple Rating|Pro-Football-Reference|\bPFR\b/i);
    }
    expect(standings).not.toContain("Post-Week 11 Sunday Update");
    expect(standings).toContain("2026 NFL division and conference standings");
    expect(standings).toContain("2026 NFL standings entering Week 11 Monday Night Football");
    expect(standings).toContain("Win-loss records and points are factual game results.");
    expect(matchups).not.toContain("tonight&apos;s Monday Night Football spotlight");
    expect(matchups).toContain('feed.activeSlate.phase === "WEEK_11_MNF"');
    expect(matchups).toContain('statusUpper === "MNF_TONIGHT"');
  });

  it("falls back cleanly to verified static snapshot if remote fetch fails", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("network down"));
    const feed = await loadPublicNflPostgameFeed({
      now: new Date("2026-11-23T18:00:00Z"), // 12:00 CST
    });
    expect(feed.sourceMode).toBe("static-fallback");
    expect(feed.afcStandings.find((t) => t.team.startsWith("Denver Broncos"))?.wins).toBe(8);
    expect(feed.nfcStandings.find((t) => t.team.startsWith("New York Giants"))?.ties).toBe(1);
  });
});

describe("POST /api/revalidate", () => {
  const originalSecret = process.env["GSE_REVALIDATE_SECRET"];

  beforeEach(() => {
    cacheMocks.revalidateTag.mockReset();
    cacheMocks.revalidatePath.mockReset();
    delete process.env["GSE_REVALIDATE_SECRET"];
  });

  afterEach(() => {
    if (originalSecret === undefined) {
      delete process.env["GSE_REVALIDATE_SECRET"];
    } else {
      process.env["GSE_REVALIDATE_SECRET"] = originalSecret;
    }
  });

  it("fails closed with 503 when GSE_REVALIDATE_SECRET is unset", async () => {
    const req = new NextRequest("https://www.galaxysportsedge.com/api/revalidate", {
      method: "POST",
      headers: { authorization: "Bearer anything" },
    });
    const res = await revalidatePost(req);
    expect(res.status).toBe(503);
    expect(res.headers.get("cache-control")).toContain("no-store");
    expect(cacheMocks.revalidateTag).not.toHaveBeenCalled();
    expect(cacheMocks.revalidatePath).not.toHaveBeenCalled();
  });

  it("returns 401 when bearer token is missing or incorrect", async () => {
    process.env["GSE_REVALIDATE_SECRET"] = "super-secret-revalidate-token";

    const missingReq = new NextRequest("https://www.galaxysportsedge.com/api/revalidate", {
      method: "POST",
    });
    const missingRes = await revalidatePost(missingReq);
    expect(missingRes.status).toBe(401);

    const wrongReq = new NextRequest("https://www.galaxysportsedge.com/api/revalidate", {
      method: "POST",
      headers: { authorization: "Bearer wrong-token" },
    });
    const wrongRes = await revalidatePost(wrongReq);
    expect(wrongRes.status).toBe(401);
    expect(cacheMocks.revalidateTag).not.toHaveBeenCalled();
    expect(cacheMocks.revalidatePath).not.toHaveBeenCalled();
  });

  it("returns 200 and revalidates all NFL tags and storefront paths when authorized", async () => {
    process.env["GSE_REVALIDATE_SECRET"] = "super-secret-revalidate-token";

    const req = new NextRequest("https://www.galaxysportsedge.com/api/revalidate", {
      method: "POST",
      headers: {
        authorization: "Bearer super-secret-revalidate-token",
        "content-type": "application/json",
      },
      body: JSON.stringify({ tags: ["nfl-week-11"] }),
    });
    const res = await revalidatePost(req);
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toContain("no-store");

    const json = (await res.json()) as {
      ok: boolean;
      revalidated: boolean;
      tags: string[];
      paths: string[];
    };
    expect(json.ok).toBe(true);
    expect(json.revalidated).toBe(true);
    expect(cacheMocks.revalidateTag).toHaveBeenCalledWith("nfl-stats");
    expect(cacheMocks.revalidateTag).toHaveBeenCalledWith("nfl-standings");
    expect(cacheMocks.revalidateTag).toHaveBeenCalledWith("nfl-active-slate");
    expect(cacheMocks.revalidateTag).toHaveBeenCalledWith("nfl-week-11");

    for (const p of ["/", "/stats", "/standings", "/matchups", "/record", "/packages"]) {
      expect(cacheMocks.revalidatePath).toHaveBeenCalledWith(p);
    }
  });
});
